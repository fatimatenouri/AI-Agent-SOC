# 🛡️ Agent IA SOC — Assistant de triage d'alertes de sécurité

POC (preuve de concept) : un agent qui surveille en direct les alertes de sécurité
remontées par un SIEM (ELK Stack), détecte automatiquement les nouvelles alertes, et
génère un playbook de réponse à incident adapté à chaque alerte via un LLM — affiché
dans une interface web qui conserve l'historique des incidents traités.

## Fonctionnalités

- **Surveillance en direct** des alertes Elastic Security (auto-refresh, pas de
  rechargement manuel nécessaire).
- **Génération automatique** d'un playbook de réponse structuré (6 sections :
  détection, évaluation, contention, éradication, rétablissement, leçons tirées) dès
  qu'une nouvelle alerte est détectée.
- **Déduplication intelligente** : les alertes quasi identiques (même règle, même
  hôte, même IP source, même utilisateur, même commande) sont regroupées en un seul
  incident plutôt que de générer un playbook par occurrence.
- **Historique persistant** des incidents traités — survit aux redémarrages de
  l'application.
- **Génération manuelle** disponible pour les alertes historiques non encore traitées.
- **Onglet pédagogique "Comment ça marche"** : présente le pipeline complet (alerte
  brute → prompt envoyé au LLM → playbook obtenu) sur un exemple réel déjà traité.

## Architecture

```
Alertes ELK (.alerts-security.alerts-default)
    → Collecte (elasticsearch-py)
    → Parsing des champs clés (règle, sévérité, hôte, IP source, utilisateur, commande...)
    → Déduplication par signature d'incident
    → Génération du playbook via LLM (API open-weight)
    → Persistance sur disque (historique des incidents)
    → Interface web (surveillance en direct)
```

## Stack technique

| Composant       | Choix                                                   |
|-----------------|----------------------------------------------------------|
| SIEM            | ELK Stack (Elasticsearch + Kibana)                       |
| LLM             | Groq API (open-weight), modèle `llama-3.3-70b-versatile` |
| Interface       | Streamlit + `streamlit-autorefresh`                      |
| Langage         | Python 3.13                                              |
| Persistance     | Fichier JSON local (historique des incidents)            |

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
├── data/                          # Historique des incidents (généré à l'exécution, non versionné)
└── requirements.txt
```

## Règles de détection couvertes

1. Suspicious PowerShell Execution
2. SSH Brute Force Attempt
3. Successful SSH Login After Multiple Failures
4. Suspicious Command Execution (netcat/curl/wget)

## Points de conception

- **Aucune donnée inventée** : quand un champ est absent de l'alerte brute (ex : IP
  source non capturée par certains formats de logs), l'agent l'omet explicitement du
  prompt plutôt que de le deviner ou de laisser le LLM halluciner une valeur.
- **Architecture modulaire pensée pour évoluer** : la génération de playbook est
  découpée en fonctions pures indépendantes (construction du prompt, appel au LLM,
  orchestration), pour permettre de faire évoluer la logique de génération sans
  toucher au reste du pipeline (collecte, déduplication, interface).

## Roadmap

- **RAG** : remplacer la génération pure par une recherche dans une base de playbooks
  réels de l'entreprise, avec enrichissement contextuel de l'alerte plutôt qu'une
  rédaction complète à chaque fois.
- **Section "Rôles / Outils"** : à ajouter une fois les rôles et outils du SOC
  formalisés.
