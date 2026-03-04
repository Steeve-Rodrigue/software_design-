import pytest
from datetime import date
from src.business_object.user_skill import UserSkill
from src.dao.skill_dao import SkillDao
from src.dao.db_connection import DBConnection


@pytest.fixture
def dao():
    """Fixture pour le DAO des compétences."""
    return SkillDao()


@pytest.fixture
def test_profil_id():
    """Fixture qui crée les dépendances dans le schéma 'app' avec un nettoyage strict."""
    with DBConnection().connection as connection:
        with connection.cursor() as cursor:
            # 1. NETTOYAGE STRICT (Karcher) : Supprime les traces des anciens tests
            # Le CASCADE de PostgreSQL supprimera automatiquement les profils et compétences liés.
            cursor.execute(
                "DELETE FROM app.utilisateurs WHERE email = 'final_skill_test@ensai.fr';"
            )

            # 2. Création de l'utilisateur (Schéma app)
            cursor.execute(
                """
                INSERT INTO app.utilisateurs (email, pseudo, nom, prenom, mdp_hash)
                VALUES ('final_skill_test@ensai.fr', 'final_user', 'Ahmed', 'Test', 'hash')
                RETURNING id_utilisateur;
                """
            )
            u_id = cursor.fetchone()["id_utilisateur"]

            # 3. Création du profil lié
            cursor.execute(
                """
                INSERT INTO app.candidate_profile (id_utilisateur, titre_professionnel, date_disponibilite)
                VALUES (%(u_id)s, 'Expert Testeur', %(date)s)
                RETURNING id_profil;
                """,
                {"u_id": u_id, "date": date.today()},
            )
            p_id = cursor.fetchone()["id_profil"]

            # Validation de l'état propre en base
            connection.commit()
            return p_id


def test_cycle_de_vie_competence(dao, test_profil_id):
    """Teste l'enchaînement logique : Ajout -> Vérification -> Liste -> Suppression."""

    # --- 1. TEST AJOUT ---
    # Note : Utilisation de "Expert" pour respecter la validation métier (ValueError)
    skill = UserSkill(
        id_profil=test_profil_id,
        nom_competence="Python",
        niveau="Expert",
        categorie="Langage",
    )
    resultat_ajout = dao.ajouter_competence(skill)
    assert resultat_ajout is True
    assert skill.id_user_skill is not None

    # --- 2. TEST EXISTENCE ---
    existe = dao.competence_existe(test_profil_id, "Python")
    assert existe is True

    # --- 3. TEST LISTER ---
    liste = dao.lister_competences_utilisateur(test_profil_id)
    assert isinstance(liste, list)
    assert len(liste) > 0
    assert liste[0].nom_competence == "Python"

    # --- 4. TEST SUPPRESSION ---
    id_a_supprimer = liste[0].id_user_skill
    resultat_suppression = dao.supprimer_competence(id_a_supprimer)
    assert resultat_suppression is True

    # --- 5. VERIFICATION FINALE ---
    # La liste doit être redevenue vide après la suppression
    assert len(dao.lister_competences_utilisateur(test_profil_id)) == 0
