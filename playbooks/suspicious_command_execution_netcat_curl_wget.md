# Playbook générique — Suspicious Command Execution (netcat/curl/wget)

**Règle associée :** Suspicious Command Execution (netcat/curl/wget)
**MITRE ATT&CK :** T1059 — Command and Scripting Interpreter (exécution) /
T1105 — Ingress Tool Transfer (si téléchargement d'outil distant)
**Sévérité type :** Moyenne à Élevée selon le contexte

## 1. Détection et Signalement

- L'alerte se déclenche sur l'exécution d'outils réseau en ligne de commande
  (`netcat`/`nc`, `curl`, `wget`) dans un contexte jugé suspect (arguments inhabituels,
  contexte d'exécution atypique, utilisateur/processus parent non habituel).
- Collecte initiale à prioriser :
  - Ligne de commande complète et arguments (URL/IP cible, port, options utilisées —
    ex : `nc -e` pour un reverse shell, `curl | bash` pour une exécution directe).
  - Utilisateur et hôte à l'origine de l'exécution.
  - Processus parent ayant lancé la commande.
  - Destination réseau contactée (IP/domaine, port).

## 2. Évaluation et Priorisation

- Criticité **Moyenne** par défaut : ces outils sont aussi utilisés à des fins
  légitimes d'administration système.
- Passer en criticité **Élevée** si :
  - La commande établit une connexion sortante vers une IP/port inhabituel
    (potentiel reverse shell ou C2).
  - Le contenu téléchargé est directement exécuté (`curl ... | bash`,
    `wget ... && chmod +x ... && ./...`).
  - L'utilisateur/l'hôte n'a pas de raison légitime connue d'utiliser cet outil de
    cette manière.
- Vérifier auprès de l'équipe infra/dev si cette commande correspond à un usage
  légitime documenté (script de déploiement, monitoring...).

## 3. Contention

- Bloquer la destination réseau contactée (IP/domaine) si elle est identifiée et
  jugée illégitime.
- Isoler l'hôte du réseau si une connexion active vers l'extérieur (reverse shell,
  C2) est suspectée.
- Tuer le processus concerné s'il est encore en cours d'exécution.

## 4. Éradication

- Identifier et supprimer tout fichier téléchargé ou déposé par la commande.
- Rechercher une éventuelle persistance mise en place après l'exécution (tâche cron,
  service, script de démarrage).
- Vérifier l'historique des commandes de l'utilisateur/session concernée pour
  identifier d'autres actions liées.

## 5. Rétablissement

- Ne réintégrer l'hôte au réseau qu'après confirmation de l'absence de compromission
  persistante ou après remédiation complète.
- Documenter la commande et son contexte si elle s'avère finalement légitime, pour
  réduire les faux positifs futurs (règle de suppression ciblée plutôt que
  désactivation de la détection).

## 6. Leçons Tirées (pistes indicatives)

- Restreindre l'usage de `netcat`/`curl`/`wget` aux comptes et contextes qui en ont
  réellement besoin si possible.
- Surveiller spécifiquement les motifs à risque (`| bash`, `| sh`, `-e` sur `netcat`)
  qui indiquent une exécution directe de contenu distant.
- Mettre en place un filtrage sortant (proxy/firewall) limitant les connexions non
  nécessaires vers Internet depuis les serveurs.
