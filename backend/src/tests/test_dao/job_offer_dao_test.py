import pytest
from datetime import datetime
from src.business_object.job_offer import JobOffer
from src.dao.job_offer_dao import JobOfferDao


@pytest.fixture
def dao():
    """Fixture pour injecter le DAO dans les tests."""
    return JobOfferDao()


def test_creer_offre_succes(dao):
    """Vérifie l'insertion dans app.job_offer et la récupération de l'ID."""
    # GIVEN
    nouvelle_offre = JobOffer(
        external_id="UNIT-TEST-001",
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
    assert resultat is True, (
        "L'insertion a échoué. Vérifiez que la table app.job_offer existe."
    )
    assert nouvelle_offre.id_offre is not None


def test_trouver_par_id(dao):
    """Vérifie la récupération d'une offre via son ID."""
    # GIVEN : On crée d'abord une offre pour être sûr qu'elle existe
    offre_temp = JobOffer(
        external_id="FIND-BY-ID-TEST",
        titre="Test",
        entreprise="E",
        description="D",
        localisation="L",
        type_contrat="CDI",
        date_publication=datetime.now(),
        source="S",
        est_active=True,
    )
    dao.creer_offre(offre_temp)

    # WHEN
    offre_recuperee = dao.trouver_par_id(offre_temp.id_offre)

    # THEN
    assert offre_recuperee is not None
    assert offre_recuperee.id_offre == offre_temp.id_offre


def test_rechercher_offres_filtres(dao):
    """Vérifie la validité des clauses WHERE sur le schéma app."""
    # WHEN
    resultats = dao.rechercher_offres(localisation="Rennes", limit=5)

    # THEN
    assert isinstance(resultats, list)
    # Si la base est peuplée par pop_db.sql, on vérifie la cohérence
    for offre in resultats:
        assert "Rennes" in offre.localisation or "Rennes" in (offre.localisation or "")


def test_on_conflict_update(dao):
    """Vérifie que l'ID est conservé lors d'une mise à jour (ON CONFLICT)."""
    # GIVEN
    ext_id = "DUPLICATE-001"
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

    dao.creer_offre(offre1)
    id_initial = offre1.id_offre

    # WHEN : Réinsertion du même external_id avec titre modifié
    offre1.titre = "Titre Modifié"
    dao.creer_offre(offre1)

    # THEN
    assert offre1.id_offre == id_initial
    offre_maj = dao.trouver_par_id(id_initial)
    assert offre_maj is not None
    assert offre_maj.titre == "Titre Modifié"
