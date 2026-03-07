"""Tests unitaires pour JobAggregationService"""

from unittest.mock import MagicMock

from src.services.job_aggregation_service import JobAggregationService
from src.business_object.job_offer import JobOffer


def creer_offre_test(external_id: str, titre: str) -> JobOffer:
    """Crée une offre de test"""
    return JobOffer(
        external_id=external_id,
        titre=titre,
        entreprise="Test Entreprise",
        description="Description test",
        localisation="Paris",
        type_contrat="CDI",
        source="france_travail",
    )


def test_synchroniser_offres_ok():
    """Synchronisation réussie avec plusieurs termes"""
    # GIVEN
    service = JobAggregationService()

    call_count = [0]

    def mock_recherche(*args, **kwargs):
        call_count[0] += 1
        return [
            creer_offre_test(f"{call_count[0]}_1", "Data Scientist"),
            creer_offre_test(f"{call_count[0]}_2", "ML Engineer"),
        ]

    service.france_travail.rechercher_offres = MagicMock(side_effect=mock_recherche)
    service.job_offer_dao.creer_offre = MagicMock(return_value=True)

    # WHEN
    count = service.synchroniser_offres(["data scientist", "machine learning"])

    # THEN
    # 2 termes * 5 types de contrats = 10 appels API. 10 appels * 2 offres = 20 offres.
    assert count == 20


def test_synchroniser_offres_avec_doublons():
    """Synchronisation avec déduplication entre termes"""
    # GIVEN
    service = JobAggregationService()

    # Même offre retournée systématiquement
    service.france_travail.rechercher_offres = MagicMock(
        return_value=[
            creer_offre_test("123", "Data Scientist"),
            creer_offre_test("456", "ML Engineer"),
        ]
    )

    service.job_offer_dao.creer_offre = MagicMock(return_value=True)

    # WHEN
    count = service.synchroniser_offres(["data", "data scientist"])

    # THEN
    # L'algorithme déduplique via 'external_id'. Il ne gardera que 2 offres au final.
    assert count == 2
    assert service.job_offer_dao.creer_offre.call_count == 2


def test_synchroniser_offres_aucun_resultat():
    """Synchronisation sans résultats"""
    # GIVEN
    service = JobAggregationService()
    service.france_travail.rechercher_offres = MagicMock(return_value=[])

    # WHEN
    count = service.synchroniser_offres(["inexistant"])

    # THEN
    assert count == 0


def test_synchroniser_offres_echec_dao():
    """Synchronisation avec échec DAO"""
    # GIVEN
    service = JobAggregationService()

    service.france_travail.rechercher_offres = MagicMock(
        return_value=[creer_offre_test("1", "Test")]
    )
    service.job_offer_dao.creer_offre = MagicMock(return_value=False)

    # WHEN
    count = service.synchroniser_offres(["data"])

    # THEN
    assert count == 0


def test_synchroniser_offres_avec_departement():
    """Synchronisation avec département"""
    # GIVEN
    service = JobAggregationService()

    service.france_travail.rechercher_offres = MagicMock(
        return_value=[creer_offre_test("1", "Test")]
    )
    service.job_offer_dao.creer_offre = MagicMock(return_value=True)

    # WHEN
    # On met un mock de DAO qui accepte tout, mais on ne retourne qu'une offre unique (id "1")
    count = service.synchroniser_offres(["data"], departement="35")

    # THEN
    # Grâce à la déduplication, même si l'API est appelée 5 fois (5 contrats),
    # l'offre avec l'id "1" n'est comptée et insérée qu'une seule fois.
    assert count == 1

    # On vérifie que le mock a bien été appelé au moins une fois avec le département 35.
    # On utilise assert_any_call car il y a eu 5 appels au total (un pour chaque type de contrat).
    service.france_travail.rechercher_offres.assert_any_call(
        mots_cles="data", departement="35", type_contrat=None
    )


def test_synchroniser_offres_liste_vide():
    """Synchronisation avec liste de termes vide"""
    # GIVEN
    service = JobAggregationService()

    # WHEN
    count = service.synchroniser_offres([])

    # THEN
    assert count == 0


def test_synchroniser_offres_plusieurs_termes():
    """Synchronisation avec 3 termes différents"""
    # GIVEN
    service = JobAggregationService()

    call_count = [0]

    def mock_recherche(*args, **kwargs):
        call_count[0] += 1
        return [
            creer_offre_test(f"{call_count[0]}_1", "Offre 1"),
            creer_offre_test(f"{call_count[0]}_2", "Offre 2"),
        ]

    service.france_travail.rechercher_offres = MagicMock(side_effect=mock_recherche)
    service.job_offer_dao.creer_offre = MagicMock(return_value=True)

    # WHEN
    count = service.synchroniser_offres(["data", "ML", "IA"])

    # THEN
    # 3 termes * 5 contrats = 15 appels. 15 appels * 2 offres = 30 offres.
    assert count == 30
    assert service.france_travail.rechercher_offres.call_count == 15


def test_rechercher_offres_locales_ok():
    """Recherche locale réussie"""
    service = JobAggregationService()
    offres_mock = [
        creer_offre_test("1", "Data Scientist"),
        creer_offre_test("2", "ML Engineer"),
    ]
    service.job_offer_dao.rechercher_offres = MagicMock(return_value=offres_mock)
    offres = service.rechercher_offres_locales(mots_cles="data")
    assert len(offres) == 2
    assert offres[0].titre == "Data Scientist"


def test_rechercher_offres_locales_aucun_resultat():
    """Recherche locale sans résultats"""
    service = JobAggregationService()
    service.job_offer_dao.rechercher_offres = MagicMock(return_value=[])
    offres = service.rechercher_offres_locales(mots_cles="inexistant")
    assert offres == []


def test_rechercher_offres_locales_tous_parametres():
    """Recherche locale avec tous les paramètres"""
    service = JobAggregationService()
    service.job_offer_dao.rechercher_offres = MagicMock(return_value=[])
    service.rechercher_offres_locales(
        mots_cles="data",
        localisation="Paris",
        type_contrat="CDI",
        competences=["Python", "SQL"],
        limit=50,
        offset=10,
    )
    service.job_offer_dao.rechercher_offres.assert_called_once_with(
        mots_cles="data",
        localisation="Paris",
        type_contrat="CDI",
        competences=["Python", "SQL"],
        limit=50,
        offset=10,
    )


def test_rechercher_offres_locales_sans_parametres():
    """Recherche locale sans paramètres (toutes les offres)"""
    service = JobAggregationService()
    offres_mock = [creer_offre_test(str(i), f"Offre {i}") for i in range(100)]
    service.job_offer_dao.rechercher_offres = MagicMock(return_value=offres_mock)
    offres = service.rechercher_offres_locales()
    assert len(offres) == 100


def test_rechercher_offres_locales_avec_localisation():
    """Recherche locale filtrée par localisation"""
    service = JobAggregationService()
    service.job_offer_dao.rechercher_offres = MagicMock(
        return_value=[creer_offre_test("1", "Offre Paris")]
    )
    offres = service.rechercher_offres_locales(localisation="Paris")
    assert len(offres) == 1


def test_rechercher_offres_locales_avec_type_contrat():
    """Recherche locale filtrée par type de contrat"""
    service = JobAggregationService()
    service.job_offer_dao.rechercher_offres = MagicMock(
        return_value=[creer_offre_test("1", "CDI Offre")]
    )
    offres = service.rechercher_offres_locales(type_contrat="CDI")
    assert len(offres) == 1


def test_rechercher_offres_locales_avec_competences():
    """Recherche locale filtrée par compétences"""
    service = JobAggregationService()
    service.job_offer_dao.rechercher_offres = MagicMock(
        return_value=[creer_offre_test("1", "Python Developer")]
    )
    offres = service.rechercher_offres_locales(competences=["Python"])
    assert len(offres) == 1


def test_rechercher_offres_locales_limit_offset():
    """Recherche locale avec pagination"""
    service = JobAggregationService()
    offres_mock = [creer_offre_test(str(i), f"Offre {i}") for i in range(20)]
    service.job_offer_dao.rechercher_offres = MagicMock(return_value=offres_mock)
    offres = service.rechercher_offres_locales(limit=20, offset=0)
    assert len(offres) == 20
    service.job_offer_dao.rechercher_offres.assert_called_with(
        mots_cles=None,
        localisation=None,
        type_contrat=None,
        competences=None,
        limit=20,
        offset=0,
    )


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
