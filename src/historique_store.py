"""
Persistance sur disque de l'historique des incidents (alerte + playbook générés),
pour que rien ne soit perdu entre deux lancements de l'application.
"""

import json
from pathlib import Path

FICHIER_HISTORIQUE = Path(__file__).parent.parent / "data" / "incidents.json"


def charger_incidents() -> dict:
    """Charge l'historique des incidents depuis le disque (dict vide si aucun fichier)."""
    if not FICHIER_HISTORIQUE.exists():
        return {}
    with open(FICHIER_HISTORIQUE, "r", encoding="utf-8") as fichier:
        return json.load(fichier)


def sauvegarder_incidents(incidents: dict) -> None:
    """Sauvegarde l'historique des incidents sur disque."""
    FICHIER_HISTORIQUE.parent.mkdir(parents=True, exist_ok=True)
    with open(FICHIER_HISTORIQUE, "w", encoding="utf-8") as fichier:
        json.dump(incidents, fichier, ensure_ascii=False, indent=2)
