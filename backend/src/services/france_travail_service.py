"""Service France Travail - Version Finale, Propre et Robuste"""

import os
import re
import requests
import time
from datetime import datetime
from dotenv import load_dotenv

from src.business_object.job_offer import JobOffer
from src.utils.logger import setup_logger
from src.utils.tech_keywords import TECH_KEYWORDS

load_dotenv()
logger = setup_logger(__name__)


class FranceTravailService:
    """Service de connexion à l'API France Travail avec gestion des incohérences de données"""

    def __init__(self):
        self.client_id = os.getenv("CLIENT_ID_FRANCE_TRAVAIL")
        self.client_secret = os.getenv("CLIENT_SECRET_FRANCE_TRAVAIL")

        if not self.client_id or not self.client_secret:
            logger.warning(" Credentials France Travail manquants dans le fichier .env")

        self.url_auth = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=/partenaire"
        self.url_search = (
            "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
        )
        self.token = None

    def _obtenir_token(self):
        """Récupère le token OAuth2"""
        if self.token:
            return self.token

        donnees = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "api_offresdemploiv2 o2dsoffre",
        }

        try:
            response = requests.post(self.url_auth, data=donnees, timeout=10)
            response.raise_for_status()
            self.token = response.json().get("access_token")
            logger.info(" Token OAuth2 obtenu")
            return self.token
        except Exception as e:
            logger.error(f" Erreur authentification: {e}")
            return None

    def rechercher_offres(
        self,
        mots_cles: str = "data scientist",
        departement: str = None,
        limit: int = 150,
    ):
        """Recherche des offres avec pagination automatique"""
        toutes_offres = []
        batch_size = 150
        offset = 0

        while offset < limit:
            offres_batch = self._rechercher_batch(
                mots_cles, departement, offset, batch_size
            )

            if not offres_batch:
                break

            toutes_offres.extend(offres_batch)
            offset += len(offres_batch)

            if len(offres_batch) < batch_size:
                break

            if offset >= 1000:
                logger.warning("⚠️ Limite API France Travail (1000) atteinte")
                break

            time.sleep(0.5)

        return toutes_offres

    def _rechercher_batch(
        self, mots_cles: str, departement: str, offset: int, limit: int
    ):
        """Recherche un batch d'offres et gère le format de réponse"""
        token = self._obtenir_token()
        if not token:
            return []

        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        params = {"motsCles": mots_cles, "range": f"{offset}-{offset + limit - 1}"}

        if departement:
            params["departement"] = departement

        try:
            response = requests.get(
                self.url_search, headers=headers, params=params, timeout=15
            )

            if response.status_code in [204, 416]:
                return []

            if response.status_code not in [200, 206]:
                logger.error(f" Status {response.status_code}: {response.text[:200]}")
                return []

            data = response.json()
            offres_json = data.get("resultats", []) if isinstance(data, dict) else data

            return [self._parse_offre(offre) for offre in offres_json]

        except Exception as e:
            logger.error(f" Erreur lors de la récupération du batch: {e}")
            return []

    def _parse_offre(self, data: dict) -> JobOffer:
        """Parse une offre JSON vers l'objet JobOffer avec nettoyage des incohérences"""

        description = data.get("description", "") or ""

        competences_brutes = data.get("competences", [])
        competences = [
            comp.get("libelle")
            for comp in competences_brutes
            if isinstance(comp, dict) and comp.get("libelle")
        ]

        if not competences:
            desc_lower = description.lower()
            competences_detectees = []
            for mot in TECH_KEYWORDS:
                pattern = r"\b" + re.escape(mot.lower()) + r"\b"
                if re.search(pattern, desc_lower):
                    competences_detectees.append(mot)
            competences = list(set(competences_detectees))

        ent_data = data.get("entreprise", {})
        nom_entreprise = (
            ent_data.get("nom") or ent_data.get("enseigne") or "Non renseigné"
        )

        origine = data.get("origineOffre", {})
        url_finale = origine.get("urlOrigine")
        if (
            not url_finale
            and isinstance(origine.get("partenaires"), list)
            and origine["partenaires"]
        ):
            url_finale = origine["partenaires"][0].get("url")

        salaire_data = data.get("salaire", {})
        salaire = "Non renseigné"
        if isinstance(salaire_data, dict):
            salaire = salaire_data.get("libelle", "Non renseigné")

        return JobOffer(
            external_id=str(data.get("id")),
            titre=data.get("intitule", "Sans titre"),
            entreprise=nom_entreprise,
            description=description,
            localisation=data.get("lieuTravail", {}).get("libelle", "France"),
            type_contrat=data.get("typeContratLibelle", data.get("typeContrat", "NC")),
            salaire=salaire,
            competences_requises=competences,
            date_publication=self._parse_date(data.get("dateCreation")),
            date_maj=self._parse_date(data.get("dateActualisation")),
            url_origine=url_finale,
            source="france_travail",
        )

    @staticmethod
    def _parse_date(date_str: str) -> datetime:
        """Parse une date ISO 8601 en gérant le suffixe Z"""
        if not date_str:
            return datetime.now()

        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except Exception:
            return datetime.now()
