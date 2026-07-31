# Playbook générique — SSH Brute Force Attempt

**Règle associée :** SSH Brute Force Attempt (règle *threshold*)
**MITRE ATT&CK :** T1110 — Brute Force
**Sévérité type :** Moyenne à Élevée selon le nombre de tentatives et la criticité de l'hôte

## 1. Détection et Signalement

- L'alerte se déclenche quand un seuil de tentatives d'authentification SSH échouées
  est dépassé sur une fenêtre de temps courte, depuis une même source vers un même hôte.
- Collecte initiale à prioriser :
  - Journaux d'authentification de l'hôte ciblé (`/var/log/auth.log` ou équivalent)
    sur la période de l'alerte.
  - Adresse(s) IP source des tentatives.
  - Compte(s) utilisateur ciblé(s) (souvent des comptes génériques : `root`, `admin`,
    `ubuntu`...).
  - Nombre exact de tentatives et intervalle de temps.
  - Vérifier si une tentative a fini par réussir (voir playbook "Successful SSH Login
    After Multiple Failures").

## 2. Évaluation et Priorisation

- Criticité **Moyenne** par défaut : une attaque par force brute automatisée est
  fréquente et souvent non ciblée (scan de masse sur Internet).
- Passer en criticité **Élevée** si :
  - L'hôte ciblé est exposé sur Internet (pas seulement en réseau interne).
  - Le compte ciblé est un compte à privilèges (root, service account).
  - Une connexion a fini par réussir après les échecs.
  - La même source IP cible plusieurs hôtes du SI (signe de reconnaissance active).

## 3. Contention

- Bloquer l'adresse IP source au niveau du pare-feu / de l'IPS si elle est identifiée
  et illégitime.
- Si le volume de tentatives est élevé et généralisé, envisager une limitation de débit
  (rate limiting) sur le service SSH plutôt qu'un blocage IP unitaire.
- Vérifier qu'aucune connexion originaire de cette IP n'est actuellement active sur
  l'hôte ciblé ou d'autres hôtes du SI.

## 4. Éradication

- Si le compte ciblé existe réellement et utilise un mot de passe faible, forcer son
  renouvellement.
- Vérifier la configuration SSH de l'hôte : authentification par mot de passe activée
  alors qu'elle devrait être désactivée au profit de clés, absence de `fail2ban` ou
  équivalent, exposition SSH non nécessaire sur Internet.
- Vérifier l'absence de comptes locaux créés récemment sans justification.

## 5. Rétablissement

- Aucune interruption de service n'est généralement nécessaire si aucune connexion
  n'a réussi — la contention (blocage IP) suffit à clore l'incident.
- Si des mesures de durcissement ont été appliquées (désactivation de l'auth par mot
  de passe, mise en place de `fail2ban`, changement de port SSH), documenter le
  changement et informer l'équipe infrastructure concernée.

## 6. Leçons Tirées (pistes indicatives)

- Passer les hôtes exposés en authentification par clé SSH uniquement.
- Mettre en place un mécanisme de blocage automatique après N échecs (`fail2ban` ou
  équivalent) si ce n'est pas déjà fait.
- Envisager une authentification à deux facteurs (2FA) pour les accès SSH sensibles.
- Revoir l'exposition réseau des hôtes concernés (SSH doit-il vraiment être accessible
  depuis cette source ?).
