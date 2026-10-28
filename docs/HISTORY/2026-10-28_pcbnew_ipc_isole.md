# 28 octobre 2026 — Rétablir pcbnew avec IPC isolé

Autorisation explicite « go » après clarification : le lancement pcbnew convient ;
le blocage concerne la réouverture du plugin. La collision Windows documentée
dans le diagnostic précédent est le défaut ciblé. Ne pas prétendre expliquer
tout futur refus sans son erreur et son contexte.

La préparation ouvre de nouveau le résultat dans pcbnew de la même installation.
Chaque lancement reçoit TEMP/TMP/TMPDIR uniques et n'hérite pas de
KICAD_API_SOCKET/KICAD_API_TOKEN. Le répertoire n'est pas supprimé avec le dialogue,
car le serveur IPC de l'éditeur doit rester disponible. Le contrôle propriétaire
et jeton reste actif. Chaque action du plugin créait déjà un nouveau Runtime ;
ce fonctionnement est conservé. La carte source en mémoire n'est pas remplacée.

Tests ciblés : 9 réussis. Suite complète et validation graphique : voir STATUS.md
et le complément de validation après installation. Aucun résultat graphique
ne doit être déduit des seuls tests simulés. Aucun push ni modification Fusion.
