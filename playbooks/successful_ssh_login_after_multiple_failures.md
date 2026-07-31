# Playbook générique — Successful SSH Login After Multiple Failures

**Règle associée :** Successful SSH Login After Multiple Failures (règle de corrélation
de séquence — EQL)
**MITRE ATT&CK :** T1110 — Brute Force (tentative aboutie)
**Sévérité type :** Élevée

## 1. Détection et Signalement

- L'alerte se déclenche quand plusieurs échecs d'authentification SSH sur un même hôte
  sont suivis d'une connexion réussie dans la même séquence — signe possible d'une
  attaque par force brute ayant abouti.
- Collecte initiale à prioriser :
  - Horodatage exact de la connexion réussie et des échecs précédents.
  - Adresse IP source de la connexion (si disponible dans les journaux — ce champ
    n'est pas toujours capturé selon le format exact de la ligne de log
    d'authentification).
  - Compte utilisateur concerné.
  - Actions effectuées par ce compte immédiatement après la connexion (commandes,
    processus lancés, fichiers accédés).

## 2. Évaluation et Priorisation

- Criticité **Élevée** par défaut : contrairement à une simple tentative de force
  brute, ici l'attaquant potentiel dispose désormais d'un accès actif au système.
- Facteurs aggravants à vérifier :
  - Le compte compromis a-t-il des privilèges élevés ?
  - La connexion provient-elle d'une IP inhabituelle pour cet utilisateur (nouvelle
    géolocalisation, horaire atypique) ?
  - Y a-t-il une activité suspecte après la connexion (élévation de privilèges,
    exfiltration, mouvement latéral) ?
- Si aucune IP source n'est disponible dans l'alerte, ne pas présumer d'une IP —
  s'appuyer sur les journaux bruts de l'hôte pour investigation complémentaire.

## 3. Contention

- Envisager la suspension immédiate du compte utilisateur concerné le temps de
  l'investigation, si le contexte le justifie (accès à privilèges, activité suspecte
  confirmée).
- Si l'IP source est connue et illégitime, la bloquer au niveau du pare-feu.
- Isoler l'hôte du réseau si des signes de compromission active sont constatés
  (processus suspects, connexions sortantes anormales).

## 4. Éradication

- Forcer le changement de mot de passe du compte concerné (et de tout compte
  partageant potentiellement le même mot de passe).
- Vérifier la présence de portes dérobées (clés SSH ajoutées dans
  `~/.ssh/authorized_keys`, tâches planifiées (cron) créées, comptes locaux ajoutés).
- Vérifier l'historique des commandes exécutées depuis la connexion pour identifier
  toute action malveillante.

## 5. Rétablissement

- Ne réactiver le compte / reconnecter l'hôte au réseau qu'après confirmation qu'aucune
  action malveillante n'a été menée, ou après remédiation complète si compromission
  confirmée.
- Informer l'utilisateur légitime du compte de l'incident et du changement de mot de
  passe requis.

## 6. Leçons Tirées (pistes indicatives)

- Renforcer la politique de mots de passe (complexité, rotation) pour les comptes SSH.
- Mettre en place une authentification à deux facteurs (2FA) sur les accès SSH.
- Vérifier que les journaux d'authentification capturent systématiquement l'adresse IP
  source (paramétrage du service SSH / de la collecte de logs) pour fiabiliser les
  investigations futures.
