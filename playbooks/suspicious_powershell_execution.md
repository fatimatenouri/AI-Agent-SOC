# Playbook générique — Suspicious PowerShell Execution

**Règle associée :** Suspicious PowerShell Execution
**MITRE ATT&CK :** T1059.001 — Command and Scripting Interpreter: PowerShell
**Sévérité type :** Élevée à Critique selon la commande observée

## 1. Détection et Signalement

- L'alerte se déclenche sur l'exécution d'une commande PowerShell présentant des
  caractéristiques suspectes (téléchargement/exécution de contenu distant, encodage
  Base64, invocation dynamique de code, désactivation de mécanismes de sécurité...).
- Collecte initiale à prioriser :
  - Ligne de commande complète exécutée (`process.command_line`).
  - Utilisateur et poste à l'origine de l'exécution.
  - Processus parent ayant lancé PowerShell (navigateur, client mail, document
    bureautique... souvent révélateur d'un vecteur d'infection initial).
  - Horodatage précis pour corréler avec d'autres événements sur le même poste.

## 2. Évaluation et Priorisation

- Criticité **Élevée** par défaut : PowerShell est un vecteur d'exécution très utilisé
  en post-exploitation (living-off-the-land).
- Passer en criticité **Critique** si :
  - La commande télécharge et exécute du contenu depuis une IP/URL externe
    (`DownloadString`, `Invoke-Expression`, `IEX`).
  - Le processus parent est inhabituel (ex : document Office, client mail) laissant
    penser à un phishing réussi.
  - Le poste concerné est un serveur ou un poste à privilèges.
- Criticité potentiellement plus faible si la commande correspond à un usage
  administratif légitime connu (à confirmer auprès de l'équipe IT/infra).

## 3. Contention

- Isoler le poste du réseau si l'exécution semble malveillante et non justifiée par
  une activité légitime connue.
- Tuer le processus PowerShell en cours si l'exécution est encore active.
- Bloquer, si identifiée, l'IP/le domaine distant contacté par la commande.

## 4. Éradication

- Analyser le poste pour rechercher une persistance (tâches planifiées, clés de
  registre `Run`/`RunOnce`, services créés, scripts de démarrage).
- Vérifier la présence d'autres artefacts liés à l'outil/payload téléchargé
  (fichiers déposés, processus enfants créés).
- Rechercher la présence de la même commande ou du même hash de fichier sur d'autres
  postes du parc (recherche de propagation).

## 5. Rétablissement

- Ne réintégrer le poste au réseau qu'après confirmation de l'absence de compromission
  persistante (ou après remédiation complète : nettoyage, réinstallation si nécessaire).
- Informer l'utilisateur du poste concerné, en particulier si un vecteur de phishing
  est identifié, pour sensibilisation.

## 6. Leçons Tirées (pistes indicatives)

- Envisager une politique d'exécution PowerShell plus restrictive (Constrained
  Language Mode, journalisation renforcée `ScriptBlockLogging`) si non déjà en place.
- Renforcer la détection sur les processus parents inhabituels lançant PowerShell.
- Sensibiliser les utilisateurs si un vecteur de phishing/ingénierie sociale est
  identifié comme point d'entrée.
