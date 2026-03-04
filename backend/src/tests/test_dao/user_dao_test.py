import pytest
from datetime import datetime
from src.business_object.user import User
from src.dao.user_dao import UserDao


@pytest.fixture
def dao():
    """Fixture pour injecter le UserDao."""
    return UserDao()


def test_creer_compte_succes(dao):
    """Vérifie la création d'un utilisateur et la récupération de son ID."""
    # GIVEN
    nouvel_user = User(
        email="test_user@ensai.fr",
        pseudo="testeur_fou",
        mdp_hash="hash_secure_123",
        nom="Dupont",
        prenom="Jean",
        date_creation=datetime.now(),
    )

    # WHEN
    resultat = dao.creer_compte(nouvel_user)

    # THEN
    assert resultat is True
    assert nouvel_user.id_utilisateur is not None


def test_trouver_par_email(dao):
    """Vérifie la recherche par email."""
    # WHEN
    user = dao.trouver_par_email("test_user@ensai.fr")

    # THEN
    assert user is not None
    assert user.pseudo == "testeur_fou"


def test_trouver_par_pseudo(dao):
    """Vérifie la recherche par pseudo."""
    # WHEN
    user = dao.trouver_par_pseudo("testeur_fou")

    # THEN
    assert user is not None
    assert user.email == "test_user@ensai.fr"


def test_modifier_utilisateur(dao):
    """Vérifie la modification des informations d'un utilisateur."""
    # GIVEN
    user = dao.trouver_par_email("test_user@ensai.fr")
    user.nom = "Martin"
    user.prenom = "Paul"

    # WHEN
    success = dao.modifier(user)
    user_maj = dao.trouver_par_id(user.id_utilisateur)

    # THEN
    assert success is True
    assert user_maj.nom == "Martin"
    assert user_maj.prenom == "Paul"


def test_mettre_a_jour_connexion(dao):
    """Vérifie la mise à jour du timestamp de dernière connexion."""
    # GIVEN
    user = dao.trouver_par_email("test_user@ensai.fr")

    # WHEN
    success = dao.mettre_a_jour_derniere_connexion(user.id_utilisateur)
    user_maj = dao.trouver_par_id(user.id_utilisateur)

    # THEN
    assert success is True
    assert user_maj.date_derniere_connexion is not None


def test_supprimer_utilisateur(dao):
    """Vérifie la suppression d'un utilisateur."""
    # GIVEN
    user = dao.trouver_par_email("test_user@ensai.fr")

    # WHEN
    success = dao.supprimer(user.id_utilisateur)
    user_absent = dao.trouver_par_id(user.id_utilisateur)

    # THEN
    assert success is True
    assert user_absent is None
