from typing import List
from src.business_object.user_skill import UserSkill
from src.dao.db_connection import DBConnection
from src.utils.singleton import Singleton
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class SkillDao(metaclass=Singleton):
    """
    DAO pour la gestion des compétences utilisateur avec référentiel partagé.
    """

    def ajouter_competence(self, skill: UserSkill) -> bool:
        """Ajoute une compétence à un profil en utilisant le schéma 'app'."""
        try:
            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    # 1. On assure l'existence de la compétence dans le dictionnaire central
                    cursor.execute(
                        """
                    INSERT INTO app.skills (nom, categorie)
                    VALUES (%(nom)s, %(cat)s)
                    ON CONFLICT (nom) DO UPDATE SET categorie = EXCLUDED.categorie -- <--- CHANGE ICI
                    RETURNING id_skill;
                    """,
                        {"nom": skill.nom_competence, "cat": skill.categorie},
                    )
                    id_skill = cursor.fetchone()["id_skill"]

                    # 2. On lie cette compétence au profil du candidat
                    cursor.execute(
                        """
                        INSERT INTO app.user_skill (
                            id_profil, id_skill, niveau
                        ) VALUES (
                            %(id_profil)s, %(id_skill)s, %(niveau)s
                        ) ON CONFLICT (id_profil, id_skill) DO UPDATE SET niveau = EXCLUDED.niveau
                        RETURNING id_user_skill;
                        """,
                        {
                            "id_profil": skill.id_profil,
                            "id_skill": id_skill,
                            "niveau": skill.niveau,
                        },
                    )
                    res = cursor.fetchone()
                    if res:
                        skill.id_user_skill = res["id_user_skill"]
                        return True
        except Exception as e:
            logger.error(f"Erreur ajout compétence utilisateur: {e}")
        return False

    def lister_competences_utilisateur(self, id_profil: int) -> List[UserSkill]:
        """Liste les compétences d'un profil via une jointure SQL."""
        competences = []
        try:
            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT us.id_user_skill, us.id_profil, s.nom as nom_competence, 
                               us.niveau, s.categorie
                        FROM app.user_skill us
                        JOIN app.skills s ON us.id_skill = s.id_skill
                        WHERE us.id_profil = %(id)s
                        ORDER BY s.nom;
                        """,
                        {"id": id_profil},
                    )
                    rows = cursor.fetchall()
                    for row in rows:
                        competences.append(self._row_to_skill(row))
        except Exception as e:
            logger.error(f"Erreur liste compétences: {e}")
            print(" -----------------------LOg de mon DAO-------------------")
            print(competences)
        return competences

    def modifier_niveau_competence(
        self, id_user_skill: int, nouveau_niveau: str
    ) -> bool:
        """Modifie uniquement le niveau (simple et efficace)."""
        try:
            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE app.user_skill SET niveau = %(niv)s WHERE id_user_skill = %(id)s;",
                        {"niv": nouveau_niveau, "id": id_user_skill},
                    )
                    return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Erreur modification niveau: {e}")
            return False

    def supprimer_competence(self, id_user_skill: int) -> bool:
        """Supprime le lien entre l'utilisateur et la compétence."""
        try:
            with DBConnection().connection as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM app.user_skill WHERE id_user_skill = %(id)s;",
                        {"id": id_user_skill},
                    )
                    return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Erreur suppression compétence: {e}")
        return False

    def _row_to_skill(self, row):
        return UserSkill(
            id_user_skill=row["id_user_skill"],
            id_profil=row["id_profil"],
            nom_competence=row["nom_competence"],
            niveau=row["niveau"],
            categorie=row["categorie"],
        )
