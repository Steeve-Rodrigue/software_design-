import pytest
from datetime import date
from src.business_object.candidate_profile import CandidateProfile
from src.dao.profile_dao import ProfileDao
from src.dao.db_connection import DBConnection

@pytest.fixture
def dao():
    return ProfileDao()

@pytest.fixture
def test_user_id():
    """Crée un utilisateur de test pour satisfaire la contrainte de clé étrangère."""
    with DBConnection().connection as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO app.utilisateurs (email, pseudo, nom, prenom, mdp_hash)
                VALUES ('test_profile@ensai.fr', 'test_profile', 'Ahmed', 'Test', 'hash123')
                ON CONFLICT (email) DO UPDATE SET email = EXCLUDED.email
                RETURNING id_utilisateur;
                """
            )
            res = cursor.fetchone()
            connection.commit()
            return res["id_utilisateur"]

def test_creer_profil_succes(dao, test_user_id):
    """Vérifie la création d'un profil lié à un utilisateur existant."""
    # GIVEN
    nouveau_profil = CandidateProfile(
        id_utilisateur=test_user_id,
        titre_professionnel="Data Scientist Junior",
        annees_experience=1,
        date_disponibilite=date(2026, 3, 1),
        type_contrat_recherche="Stage",
        salaire_min_souhaite=35000,
        linkedin_url="https://linkedin.com/in/test"
    )

    # WHEN
    resultat = dao.creer_profil(nouveau_profil)

    # THEN
    assert resultat is True
    assert nouveau_profil.id_profil is not None

def test_obtenir_profil_par_utilisateur(dao, test_user_id):
    """Vérifie qu'on peut récupérer le profil via l'ID utilisateur."""
    # WHEN
    profil = dao.obtenir_profil_par_utilisateur(test_user_id)

    # THEN
    assert profil is not None
    assert profil.id_utilisateur == test_user_id
    assert profil.titre_professionnel == "Data Scientist Junior"

def test_mettre_a_jour_profil(dao, test_user_id):
    """Vérifie la modification des données d'un profil."""
    # GIVEN
    profil = dao.obtenir_profil_par_utilisateur(test_user_id)
    profil.titre_professionnel = "Ingénieur IA"
    profil.annees_experience = 2

    # WHEN
    success = dao.mettre_a_jour_profil(profil)
    profil_maj = dao.obtenir_profil_par_utilisateur(test_user_id)

    # THEN
    assert success is True
    assert profil_maj.titre_professionnel == "Ingénieur IA"
    assert profil_maj.annees_experience == 2