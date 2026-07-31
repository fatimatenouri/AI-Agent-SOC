"""
Génération d'un playbook de réponse à incident à partir d'une alerte,
via un modèle LLM open-weight (Groq).
"""

from config import MODELE_LLM

PROMPT_SYSTEME = """Tu es un assistant SOC (Security Operations Center) qui rédige des playbooks \
de réponse à incident en français, à partir du contexte d'une alerte de sécurité.

Structure ta réponse en exactement ces 6 sections, avec ces titres :

1. Détection et Signalement
   - Comment l'alerte a été déclenchée
   - Collecte initiale : quels IOCs et informations collecter en priorité

2. Évaluation et Priorisation
   - Criticité de l'incident (Critique / Élevée / Moyenne / Faible) et justification
   - Conditions spécifiques à ce type d'incident

3. Contention
   - Actions d'isolation immédiates
   - Blocages techniques (IP, compte, port...) si pertinent
   - Périmètre potentiellement impacté

4. Éradication
   - Nettoyage nécessaire (processus, artefacts, accès compromis)
   - Vérifications à effectuer

5. Rétablissement
   - Conditions de retour à la normale
   - Communication aux utilisateurs/équipes concernées

6. Leçons Tirées (pistes indicatives)
   - Ce ne sont que des pistes génériques, pas une analyse de cause racine réelle \
(celle-ci nécessite une investigation humaine après incident)

Consignes strictes :
- Ne mentionne AUCUN outil, rôle ou personne qui n'est pas explicitement fourni dans le contexte.
- Reste factuel et directement lié aux informations fournies. Si une information manque \
(ex: IP source inconnue), dis-le explicitement plutôt que d'inventer une valeur.
- Sois concis et actionnable, pas de remplissage générique inutile."""


_LIBELLES_CHAMPS = {
    "rule_name": "Nom de la règle déclenchée",
    "severity": "Sévérité",
    "risk_score": "Score de risque",
    "reason": "Résumé de l'alerte",
    "timestamp": "Horodatage",
    "host": "Hôte concerné",
    "source_ip": "IP source",
    "user": "Utilisateur concerné",
    "process_command": "Commande/processus impliqué",
}


def construire_prompt(alerte: dict) -> str:
    """
    Construit le message utilisateur envoyé au LLM à partir d'une alerte parsée.

    Seuls les champs non vides (différents de None) sont inclus, pour ne pas
    gaspiller de tokens et éviter d'induire le LLM en erreur avec des valeurs vides.
    """
    lignes = ["Voici le contexte de l'alerte à traiter :\n"]
    for champ, libelle in _LIBELLES_CHAMPS.items():
        valeur = alerte.get(champ)
        if valeur is not None:
            lignes.append(f"- {libelle} : {valeur}")
    return "\n".join(lignes)


def appeler_llm(client, prompt: str) -> str:
    """Envoie le prompt au LLM et retourne le texte généré."""
    try:
        reponse = client.chat.completions.create(
            model=MODELE_LLM,
            messages=[
                {"role": "system", "content": PROMPT_SYSTEME},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=1500,
        )
    except Exception as erreur:
        raise RuntimeError(f"Échec de l'appel au LLM ({MODELE_LLM}) : {erreur}") from erreur

    return reponse.choices[0].message.content


def generer_playbook(client, alerte: dict) -> str:
    """Génère un playbook de réponse à incident pour une alerte donnée."""
    prompt = construire_prompt(alerte)
    return appeler_llm(client, prompt)


if __name__ == "__main__":
    from config import get_es_client, get_groq_client
    from alert_collector import collecter_alertes

    es_client = get_es_client()
    groq_client = get_groq_client()

    alertes = collecter_alertes(es_client, taille=5)
    if not alertes:
        print("Aucune alerte trouvée.")
    else:
        alerte = alertes[0]
        print(f"Génération du playbook pour : {alerte['rule_name']}\n")
        print(generer_playbook(groq_client, alerte))
