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
    """Teste l'enchaînement logique : Ajout -> Liste -> Suppression."""

    # 1. AJOUT (Si Python existe déjà, le DAO mettra à jour la catégorie grâce au correctif)
    skill = UserSkill(
        id_profil=test_profil_id,
        nom_competence="Python",
        niveau="Expert",
        categorie="Langage",
    )
    assert dao.ajouter_competence(skill) is True

    # 2. LISTER
    liste = dao.lister_competences_utilisateur(test_profil_id)

    # On cherche notre compétence
    python_skill = next((s for s in liste if s.nom_competence == "Python"), None)

    assert python_skill is not None, (
        "La compétence n'a pas pu être instanciée (problème de catégorie ?)"
    )
    assert python_skill.categorie == "Langage"

    # 3. SUPPRESSION
    assert dao.supprimer_competence(skill.id_user_skill) is True
