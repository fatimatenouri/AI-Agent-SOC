"""
Collecte des alertes de sécurité depuis Elasticsearch (index des alertes Elastic Security)
et extraction des champs clés utiles pour la génération de playbook.
"""

INDEX_ALERTES = ".alerts-security.alerts-default"


def _extraire_host(source: dict):
    """Récupère le nom de l'hôte, qu'il soit stocké en objet imbriqué ou en clé plate."""
    host = source.get("host")
    if isinstance(host, dict):
        return host.get("name") or host.get("hostname")
    # Cas des règles "threshold" (ex: SSH Brute Force) où le champ est une clé plate
    return source.get("host.name")


def _extraire_source_ip(source: dict):
    """Récupère l'IP source si présente (absente sur certaines règles, ex: threshold)."""
    src_field = source.get("source")
    if isinstance(src_field, dict):
        return src_field.get("ip")
    return None


def _extraire_user(source: dict):
    """Récupère le nom d'utilisateur si présent."""
    user = source.get("user")
    if isinstance(user, dict) and user.get("name"):
        return user["name"].strip()
    return None


def _extraire_commande_processus(source: dict):
    """Reconstruit la commande exécutée à partir de command_line, ou à défaut executable + args."""
    process = source.get("process")
    if not isinstance(process, dict):
        return None
    if process.get("command_line"):
        return process["command_line"]
    executable = process.get("executable")
    args = process.get("args")
    if executable and args:
        return " ".join(args)
    return executable


def _parser_alerte(hit: dict) -> dict:
    """Extrait les champs clés d'une alerte brute Elasticsearch."""
    source = hit.get("_source", {})
    return {
        "id": hit.get("_id"),
        "timestamp": source.get("@timestamp"),
        "rule_name": source.get("kibana.alert.rule.name"),
        "severity": source.get("kibana.alert.severity"),
        "risk_score": source.get("kibana.alert.risk_score"),
        "reason": source.get("kibana.alert.reason"),
        "host": _extraire_host(source),
        "source_ip": _extraire_source_ip(source),
        "user": _extraire_user(source),
        "process_command": _extraire_commande_processus(source),
    }


def collecter_alertes(client, taille: int = 100, depuis_heures: int | None = None) -> list[dict]:
    """
    Récupère les alertes les plus récentes depuis Elasticsearch et retourne
    une liste de dictionnaires avec les champs clés déjà extraits.

    Le client Elasticsearch est passé en paramètre (voir config.get_es_client())
    pour permettre de tester cette fonction indépendamment avec un client factice.

    Si `depuis_heures` est fourni, seules les alertes des N dernières heures sont
    récupérées (ex: pour aligner l'affichage sur la fenêtre par défaut de Kibana).
    """
    requete = None
    if depuis_heures is not None:
        requete = {"range": {"@timestamp": {"gte": f"now-{depuis_heures}h"}}}

    try:
        resultat = client.search(
            index=INDEX_ALERTES,
            size=taille,
            sort=[{"@timestamp": "desc"}],
            query=requete,
        )
    except Exception as erreur:
        raise ConnectionError(
            f"Échec de la récupération des alertes depuis '{INDEX_ALERTES}' : {erreur}"
        ) from erreur

    hits = resultat["hits"]["hits"]
    return [_parser_alerte(hit) for hit in hits]


if __name__ == "__main__":
    from config import get_es_client

    client = get_es_client()
    alertes = collecter_alertes(client, taille=20)
    print(f"{len(alertes)} alerte(s) récupérée(s) :\n")
    for alerte in alertes:
        print(alerte)
