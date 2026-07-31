# 🛡️ Agent IA SOC — Investigation et réponse aux incidents

Un agent IA qui, face à une alerte remontée par un SIEM, **investigue activement le
contexte de l'incident** (dans le SIEM et via des sources externes de threat
intelligence), puis **rédige un playbook de réponse unique et précis pour cet
incident exact**, structuré selon la norme internationale ISO/IEC 27035 — plutôt que
de produire un texte générique par type d'alerte.

## Vision

L'objectif est de dépasser la simple génération de texte : au lieu de se contenter
des champs déjà résumés dans une alerte, l'agent doit être capable de **mener sa
propre investigation** (récupérer la règle de détection exacte, remonter aux
événements bruts, effectuer des recherches contextuelles ciblées, interroger des
sources de threat intelligence externes), puis de s'appuyer sur une base de
connaissance de playbooks de référence (RAG) pour produire une réponse ancrée dans
des procédures réelles, jamais inventée.

L'architecture cible repose sur deux rôles complémentaires, orchestrés comme un
state graph (LangGraph) :

- **Agent Investigateur** — rassemble tout le contexte nécessaire (règle
  déclenchée, événements associés, recherches SIEM ciblées, enrichissement externe),
  avec des boucles tant que le contexte est jugé insuffisant.
- **Agent Rédacteur** — s'appuie sur cette investigation et sur le playbook de
  référence le plus pertinent (retrouvé par RAG) pour produire le playbook final,
  conforme à ISO/IEC 27035.

## Fonctionnalités actuelles

L'implémentation actuelle constitue la fondation du projet (collecte, déduplication,
persistance, interface) sur laquelle l'investigation et le multi-agent viennent se
greffer progressivement.

- **Surveillance en direct** des alertes Elastic Security (auto-refresh, pas de
  rechargement manuel nécessaire).
- **Génération automatique** d'un playbook de réponse structuré dès qu'une nouvelle
  alerte est détectée.
- **Déduplication intelligente** : les alertes quasi identiques (même règle, même
  hôte, même IP source, même utilisateur, même commande) sont regroupées en un seul
  incident plutôt que de générer un playbook par occurrence.
- **Historique persistant** des incidents traités — survit aux redémarrages de
  l'application.
- **Génération manuelle** disponible pour les alertes historiques non encore traitées.
- **Onglet pédagogique "Comment ça marche"** : présente le pipeline complet (alerte
  brute → prompt envoyé au LLM → playbook obtenu) sur un exemple réel déjà traité.

## Architecture

### Pipeline actuellement implémenté

```
Alertes ELK (.alerts-security.alerts-default)
    → Collecte (elasticsearch-py)
    → Parsing des champs clés (règle, sévérité, hôte, IP source, utilisateur, commande...)
    → Déduplication par signature d'incident
    → Génération du playbook via LLM
    → Persistance sur disque (historique des incidents)
    → Interface web (surveillance en direct)
```

### Architecture cible

```
Alerte SIEM
    → Agent Investigateur (recherches SIEM + threat intel, en boucle jusqu'à
      contexte suffisant : syntaxe de la règle, événements bruts, recherches
      contextuelles ciblées)
    → Agent Rédacteur (RAG sur une base de playbooks de référence + rédaction
      finale conforme ISO/IEC 27035, unique et précise pour l'alerte)
    → Persistance + Interface
```

L'investigation (y compris ses boucles internes) est orchestrée comme un state
graph avec LangGraph dès la première étape de la feuille de route ci-dessous — ce
qui permet des décisions conditionnelles ("le contexte est-il suffisant ?") plutôt
qu'un simple enchaînement linéaire de fonctions. La séparation formelle en deux
agents distincts (Investigateur / Rédacteur) est une évolution plus tardive.

## Stack technique

| Composant                | Choix                                                     |
|---------------------------|------------------------------------------------------------|
| SIEM                      | ELK Stack (Elasticsearch + Kibana)                         |
| LLM                       | modèle open-weight (architecture agnostique au fournisseur)|
| Interface                 | Streamlit + `streamlit-autorefresh`                        |
| Langage                   | Python 3.13                                                 |
| Persistance                | Fichier JSON local (historique des incidents)              |
| Orchestration agentique   | LangGraph (state graph)                                     |
| RAG / threat intelligence | à définir                                                   |

## Installation

1. Créer et activer un environnement virtuel, puis installer les dépendances :

   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   pip install -r requirements.txt
   ```

2. Créer un fichier `.env` à la racine du projet (non fourni, à créer soi-même) :

   ```
   ELASTIC_HOST=http://localhost:9200
   ELASTIC_USER=elastic
   ELASTIC_PASSWORD=votre_mot_de_passe
   GROQ_API_KEY=votre_cle_api
   ```

3. Lancer l'application :

   ```bash
   streamlit run app.py
   ```

   Puis ouvrir `http://localhost:8501`.

## Structure du projet

```
SOC_ai_agent/
├── app.py                        # Interface Streamlit (surveillance, dédup, persistance)
├── src/
│   ├── config.py                  # Configuration : clients ES/LLM, variables d'environnement
│   ├── alert_collector.py         # Collecte et parsing des alertes Elasticsearch
│   ├── playbook_generator.py      # Construction du prompt et génération du playbook via LLM
│   └── historique_store.py        # Persistance de l'historique des incidents (JSON)
├── playbooks/                     # Playbooks génériques de référence, un par règle de détection
│                                   # (base de départ de la future recherche RAG)
├── data/                          # Historique des incidents (généré à l'exécution, non versionné)
└── requirements.txt
```

## Règles de détection couvertes

1. Suspicious PowerShell Execution
2. SSH Brute Force Attempt
3. Successful SSH Login After Multiple Failures
4. Suspicious Command Execution (netcat/curl/wget)

## RoadMap

Le projet avance étape par étape, chaque brique venant s'ajouter aux précédentes
sans réécriture :

1. **Investigation SIEM orchestrée avec LangGraph** *(prochaine étape)* — récupérer
   la syntaxe de la règle déclenchée, remonter aux événements bruts associés,
   effectuer des recherches contextuelles ciblées selon le cas, avec des boucles/
   décisions ("contexte suffisant ?") modélisées comme un state graph dès cette
   étape.
2. **RAG** — ancrer la génération du playbook sur la base de playbooks de référence
   plutôt que de générer un texte de zéro à chaque fois.
3. **Enrichissement par threat intelligence externe.**
4. **Séparation formelle en agents distincts** (Investigateur / Rédacteur), en
   sous-graphes composés ensemble.
5. **Structure du playbook conforme à la norme ISO/IEC 27035.**

## Points de conception

- **Aucune donnée inventée** : quand un champ est absent de l'alerte brute (ex : IP
  source non capturée par certains formats de logs), l'agent l'omet explicitement du
  prompt plutôt que de le deviner ou de laisser le LLM halluciner une valeur — un
  principe qui s'applique et s'appliquera à chaque étape d'investigation ajoutée.
- **Architecture modulaire pensée pour évoluer** : la génération de playbook est
  découpée en fonctions pures indépendantes (construction du prompt, appel au LLM,
  orchestration), pour permettre de faire évoluer la logique de génération sans
  toucher au reste du pipeline (collecte, déduplication, interface).
- **Précision et unicité par alerte** : l'objectif de chaque brique ajoutée est de
  rapprocher le playbook généré d'une réponse réellement spécifique à l'incident,
  plutôt que d'un texte générique par type de règle.
