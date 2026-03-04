import pytest
from datetime import date, timedelta
from src.business_object.candidate_profile import CandidateProfile
from src.dao.profile_dao import ProfileDao
from src.dao.db_connection import DBConnection


@pytest.fixture
def dao():
    """Fixture pour injecter le ProfileDao."""
    return ProfileDao()


@pytest.fixture
def test_user_id():
    """Crée un utilisateur de test avec une base strictement nettoyée avant l'exécution."""
    with DBConnection().connection as connection:
        with connection.cursor() as cursor:
            # 1. NETTOYAGE STRICT : On supprime l'utilisateur des tests précédents.
            # Grâce au ON DELETE CASCADE de ton schéma, cela efface aussi les anciens profils !
            cursor.execute(
                "DELETE FROM app.utilisateurs WHERE email = 'test_profile@ensai.fr';"
            )

            # 2. CREATION D'UN ENVIRONNEMENT VIERGE
            cursor.execute(
                """
                INSERT INTO app.utilisateurs (email, pseudo, nom, prenom, mdp_hash)
                VALUES ('test_profile@ensai.fr', 'test_profile', 'Ahmed', 'Test', 'hash123')
                RETURNING id_utilisateur;
                """
            )
            res = cursor.fetchone()
            connection.commit()  # On valide cet état propre dans la base
            return res["id_utilisateur"]


def test_cycle_de_vie_profil(dao, test_user_id):
    """Teste l'enchaînement complet pour garantir l'isolation des données et respecter les règles métier."""

    # Générer une date toujours valide : Aujourd'hui + 30 jours
    date_future = date.today() + timedelta(days=30)

    # --- 1. CREATION ---
    nouveau_profil = CandidateProfile(
        id_utilisateur=test_user_id,
        titre_professionnel="Data Scientist Junior",
        annees_experience=1,
        date_disponibilite=date_future,  # <--- Date générée dynamiquement
        type_contrat_recherche="CDI",  # <--- Valeur métier standard
        salaire_min_souhaite=35000,
        linkedin_url="https://linkedin.com/in/test",
    )

    assert dao.creer_profil(nouveau_profil) is True
    assert nouveau_profil.id_profil is not None

    # --- 2. LECTURE ---
    profil = dao.obtenir_profil_par_utilisateur(test_user_id)
    assert profil is not None
    assert profil.titre_professionnel == "Data Scientist Junior"

    # --- 3. MISE À JOUR ---
    profil.titre_professionnel = "Ingénieur IA"
    profil.annees_experience = 2
    assert dao.mettre_a_jour_profil(profil) is True

    # --- 4. VERIFICATION FINALE ---
    profil_maj = dao.obtenir_profil_par_utilisateur(test_user_id)
    assert profil_maj is not None
    assert profil_maj.titre_professionnel == "Ingénieur IA"
    assert profil_maj.annees_experience == 2
