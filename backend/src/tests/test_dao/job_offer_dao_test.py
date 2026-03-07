import pytest
import uuid
from datetime import datetime
from src.business_object.job_offer import JobOffer
from src.dao.job_offer_dao import JobOfferDao


@pytest.fixture
def dao():
    """Fixture pour injecter le DAO dans les tests."""
    return JobOfferDao()


def test_creer_offre_succes(dao):
    """Vérifie l'insertion dans app.job_offer et la récupération de l'ID."""
    # GIVEN : On génère un ID unique pour garantir l'isolation du test
    id_unique = f"TEST-{uuid.uuid4()}"
    nouvelle_offre = JobOffer(
        external_id=id_unique,
        titre="Ingénieur Conception Logicielle",
        entreprise="Test Corp",
        description="Maîtrise de Python et des tests unitaires",
        localisation="Rennes",
        type_contrat="CDI",
        date_publication=datetime.now(),
        source="france_travail",
        est_active=True,
    )

    # WHEN
    resultat = dao.creer_offre(nouvelle_offre)

    # THEN
    assert resultat is True, "Le DAO a retourné False : l'insertion SQL a échoué."
    assert nouvelle_offre.id_offre is not None, (
        "L'ID de l'offre n'a pas été retourné par la base."
    )


def test_trouver_par_id(dao):
    """Vérifie la récupération d'une offre via son ID."""
    # GIVEN
    offre_temp = JobOffer(
        external_id=f"FIND-{uuid.uuid4()}",
        titre="Test Fetch",
        entreprise="Ensai",
        description="D",
        localisation="L",
        type_contrat="CDI",
        date_publication=datetime.now(),
        source="S",
        est_active=True,
    )
    insertion_reussie = dao.creer_offre(offre_temp)
    assert insertion_reussie is True, (
        "Précondition échouée : impossible de créer l'offre de test."
    )

    # WHEN
    offre_recuperee = dao.trouver_par_id(offre_temp.id_offre)

    # THEN
    assert offre_recuperee is not None, "Le DAO n'a pas trouvé l'offre via son ID."
    assert offre_recuperee.id_offre == offre_temp.id_offre


def test_on_conflict_update(dao):
    """Vérifie que l'ID est conservé lors d'une mise à jour (ON CONFLICT)."""
    # GIVEN
    ext_id = f"DUPLICATE-{uuid.uuid4()}"
    offre1 = JobOffer(
        external_id=ext_id,
        titre="Titre Original",
        entreprise="E",
        description="D",
        localisation="L",
        type_contrat="CDI",
        date_publication=datetime.now(),
        source="S",
        est_active=True,
    )

    insertion_initiale = dao.creer_offre(offre1)
    assert insertion_initiale is True, "Précondition échouée."
    id_initial = offre1.id_offre

    # WHEN : Réinsertion du même external_id avec titre modifié
    offre1.titre = "Titre Modifié"
    mise_a_jour = dao.creer_offre(offre1)

    # THEN
    assert mise_a_jour is True, "La mise à jour (ON CONFLICT) a échoué dans le DAO."
    assert offre1.id_offre == id_initial, (
        "L'ID a changé lors de l'update, ce qui viole l'unicité."
    )

    offre_maj = dao.trouver_par_id(id_initial)
    assert offre_maj is not None
    assert offre_maj.titre == "Titre Modifié", (
        "Le titre n'a pas été mis à jour en base de données."
    )
