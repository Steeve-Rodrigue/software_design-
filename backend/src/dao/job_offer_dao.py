"""DAO pour la gestion des offres d'emploi."""

from typing import Optional, List

from src.business_object.job_offer import JobOffer
from src.dao.db_connection import DBConnection
from src.utils.singleton import Singleton
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class JobOfferDao(metaclass=Singleton):
    """DAO pour la gestion des offres d'emploi (Schéma Relationnel)."""

    def creer_offre(self, offer: JobOffer) -> bool:
        """Crée une offre et lie les compétences via la table pivot."""
        try:
            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO app.job_offer (
                            external_id, titre, entreprise, description, localisation,
                            type_contrat, salaire, url_origine, source, est_active,
                            date_publication
                        ) VALUES (
                            %(external_id)s, %(titre)s, %(entreprise)s, %(description)s,
                            %(localisation)s, %(type_contrat)s, %(salaire)s,
                            %(url_origine)s, %(source)s, %(est_active)s,
                            %(date_publication)s
                        )
                        ON CONFLICT (external_id) DO UPDATE SET
                            titre = EXCLUDED.titre,
                            entreprise = EXCLUDED.entreprise,
                            description = EXCLUDED.description,
                            localisation = EXCLUDED.localisation,
                            type_contrat = EXCLUDED.type_contrat,
                            date_maj = CURRENT_TIMESTAMP
                        RETURNING id_offre;
                        """,
                        {
                            "external_id": offer.external_id,
                            "titre": offer.titre,
                            "entreprise": offer.entreprise,
                            "description": offer.description,
                            "localisation": offer.localisation,
                            "type_contrat": offer.type_contrat,
                            "salaire": offer.salaire,
                            "url_origine": offer.url_origine,
                            "source": offer.source,
                            "est_active": offer.est_active,
                            "date_publication": offer.date_publication,  # <-- L'ajout vital
                        },
                    )
                    res = cursor.fetchone()
                    if not res:
                        return False

                    id_offre = res["id_offre"]
                    offer.id_offre = id_offre

                    if offer.competences_requises:
                        for nom_skill in offer.competences_requises:
                            cursor.execute(
                                "INSERT INTO app.skills (nom) VALUES (%(nom)s) "
                                "ON CONFLICT (nom) DO UPDATE SET nom = EXCLUDED.nom "
                                "RETURNING id_skill;",
                                {"nom": nom_skill},
                            )
                            id_s = cursor.fetchone()["id_skill"]
                            cursor.execute(
                                "INSERT INTO app.job_offer_skills (id_offre, id_skill) "
                                "VALUES (%s, %s) ON CONFLICT DO NOTHING;",
                                (id_offre, id_s),
                            )
                    return True
        except Exception as e:
            # En développement, il vaut mieux laisser l'erreur remonter ou utiliser un log très explicite
            logger.error(
                "Erreur CRITIQUE lors de la création de l'offre %s : %s",
                offer.external_id,
                e,
            )
            return False

    def rechercher_offres(
        self,
        mots_cles: Optional[str] = None,
        localisation: Optional[str] = None,
        type_contrat: Optional[str] = None,
        competences: Optional[List[str]] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[JobOffer]:
        """Recherche optimisée avec agrégation JSON des compétences."""
        try:
            params = {"limit": limit, "offset": offset}
            filters = ["j.est_active = TRUE"]

            if mots_cles:
                filters.append(
                    "(j.titre ILIKE %(mots)s"
                    " OR j.description ILIKE %(mots)s"
                    " OR j.type_contrat ILIKE %(mots)s"
                    " OR j.entreprise ILIKE %(mots)s)"
                )
                params["mots"] = f"%{mots_cles}%"

            if localisation:
                filters.append("j.localisation ILIKE %(loc)s")
                params["loc"] = f"%{localisation}%"

            if type_contrat:
                filters.append("j.type_contrat ILIKE %(type)s")
                params["type"] = f"%{type_contrat}%"

            if competences:
                filters.append("s.nom = ANY(%(competences)s)")
                params["competences"] = competences

            query = """
                SELECT j.*,
                    JSON_AGG(s.nom) FILTER (WHERE s.nom IS NOT NULL) as competences_list
                FROM app.job_offer j
                LEFT JOIN app.job_offer_skills jos ON j.id_offre = jos.id_offre
                LEFT JOIN app.skills s ON jos.id_skill = s.id_skill
            """
            query += " WHERE " + " AND ".join(filters)
            query += " GROUP BY j.id_offre"
            query += (
                " ORDER BY j.date_publication DESC LIMIT %(limit)s OFFSET %(offset)s"
            )

            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(query, params)
                    return [self._row_to_offer(row) for row in cursor.fetchall()]
        except Exception as e:  # pylint: disable=broad-except
            logger.error("Erreur recherche optimisée: %s", e)
        return []

    def trouver_par_id(self, id_offre: int) -> Optional[JobOffer]:
        """Trouve une offre par son ID avec ses compétences agrégées."""
        try:
            query = """
                SELECT j.*,
                       (SELECT JSON_AGG(s.nom)
                        FROM app.job_offer_skills jos
                        JOIN app.skills s ON jos.id_skill = s.id_skill
                        WHERE jos.id_offre = j.id_offre) as competences_list
                FROM app.job_offer j
                WHERE j.id_offre = %(id_offre)s;
            """
            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(query, {"id_offre": id_offre})
                    res = cursor.fetchone()
                    if res:
                        return self._row_to_offer(res)
            return None

        except Exception as e:
            logger.error("Erreur CRITIQUE recherche offre ID %s: %s", id_offre, e)
            raise e

    def compter_offres(
        self,
        mots_cles: Optional[str] = None,
        localisation: Optional[str] = None,
        type_contrat: Optional[str] = None,
        competences: Optional[List[str]] = None,
    ) -> int:
        """Compte le total avec jointures pour les filtres de compétences."""
        try:
            query = """
                SELECT COUNT(DISTINCT j.id_offre) AS total
                FROM app.job_offer j
                LEFT JOIN app.job_offer_skills jos ON j.id_offre = jos.id_offre
                LEFT JOIN app.skills s ON jos.id_skill = s.id_skill
                WHERE j.est_active = TRUE
            """
            params = {}

            if mots_cles:
                query += (
                    " AND (j.titre ILIKE %(mots_cles)s"
                    " OR j.description ILIKE %(mots_cles)s"
                    " OR j.type_contrat ILIKE %(mots_cles)s"
                    " OR j.entreprise ILIKE %(mots_cles)s)"
                )
                params["mots_cles"] = f"%{mots_cles}%"

            if localisation:
                query += " AND j.localisation ILIKE %(localisation)s"
                params["localisation"] = f"%{localisation}%"

            if type_contrat:
                query += " AND j.type_contrat ILIKE %(type_contrat)s"
                params["type_contrat"] = f"%{type_contrat}%"

            if competences:
                query += " AND s.nom = ANY(%(competences)s)"
                params["competences"] = competences

            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(query, params)
                    res = cursor.fetchone()
                    return res["total"] if res else 0
        except Exception as e:  # pylint: disable=broad-except
            logger.error("Erreur comptage offres: %s", e)
        return 0

    def desactiver_anciennes_offres(self, jours: int = 30) -> int:
        """Désactive les offres de plus de X jours."""
        try:
            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE app.job_offer
                        SET est_active = FALSE
                        WHERE date_publication < NOW() - INTERVAL '%s days'
                        AND est_active = TRUE;
                        """,
                        (jours,),
                    )
                    return cursor.rowcount
        except Exception as e:  # pylint: disable=broad-except
            logger.error("Erreur désactivation: %s", e)
        return 0

    @staticmethod
    def _row_to_offer(row: dict) -> JobOffer:
        """Convertit une ligne SQL en JobOffer."""
        return JobOffer(
            id_offre=row["id_offre"],
            external_id=row["external_id"],
            titre=row["titre"],
            entreprise=row["entreprise"],
            description=row["description"],
            localisation=row["localisation"],
            type_contrat=row["type_contrat"],
            salaire=row.get("salaire"),
            competences_requises=row.get("competences_list") or [],
            date_publication=row["date_publication"],
            url_origine=row.get("url_origine"),
            source=row["source"],
            est_active=row["est_active"],
            date_maj=row["date_maj"],
        )
