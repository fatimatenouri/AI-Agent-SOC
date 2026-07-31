"""
Configuration du projet : chargement des variables d'environnement
et fabrique du client Elasticsearch.
"""

import os
import warnings

from dotenv import load_dotenv
from elasticsearch import Elasticsearch
from groq import Groq

load_dotenv()

ELASTIC_HOST = os.getenv("ELASTIC_HOST")
ELASTIC_USER = os.getenv("ELASTIC_USER")
ELASTIC_PASSWORD = os.getenv("ELASTIC_PASSWORD")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Modèle LLM utilisé pour la génération de playbook (un seul endroit à modifier)
MODELE_LLM = "llama-3.3-70b-versatile"

_VARIABLES_REQUISES = {
    "ELASTIC_HOST": ELASTIC_HOST,
    "ELASTIC_USER": ELASTIC_USER,
    "ELASTIC_PASSWORD": ELASTIC_PASSWORD,
    "GROQ_API_KEY": GROQ_API_KEY,
}


def _verifier_variables_requises() -> None:
    """Vérifie que toutes les variables d'environnement obligatoires sont définies."""
    manquantes = [nom for nom, valeur in _VARIABLES_REQUISES.items() if not valeur]
    if manquantes:
        raise EnvironmentError(
            f"Variables d'environnement manquantes dans .env : {', '.join(manquantes)}"
        )


_verifier_variables_requises()


def get_es_client() -> Elasticsearch:
    """
    Crée et retourne un client Elasticsearch connecté au lab.

    Le certificat étant auto-signé (lab), la vérification SSL est désactivée.
    """
    # Le lab utilise un certificat auto-signé : on désactive les warnings liés
    warnings.filterwarnings("ignore", category=Warning, module="elastic_transport")

    client = Elasticsearch(
        ELASTIC_HOST,
        basic_auth=(ELASTIC_USER, ELASTIC_PASSWORD),
        verify_certs=False,
    )

    try:
        if not client.ping():
            raise ConnectionError("Ping vers Elasticsearch échoué (réponse négative).")
    except Exception as erreur:
        raise ConnectionError(
            f"Impossible de se connecter à Elasticsearch ({ELASTIC_HOST}) : {erreur}"
        ) from erreur

    return client


def get_groq_client() -> Groq:
    """Crée et retourne un client Groq (API LLM open-weight) prêt à l'emploi."""
    return Groq(api_key=GROQ_API_KEY)
