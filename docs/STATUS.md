# État réel — 11 octobre 2026

## Réalisé

- Dépôt autonome script_krt_fusion, branche master, aucun remote.
- Serveur local Python et interface française : fichiers, options et ZIP.
- Six tests HTTP réussis : génération et géométrie, préparation/application,
  masque, mode strict, refus de pads déplacés, erreurs et accès locaux.
- Preuves de l'échec utilisateur conservées avec empreintes SHA-256.
- Test d'un via préparé sur copie distincte, autorisé par l'utilisateur.

## Problème ouvert

Le PCB scripté contient **0 via au lieu de 117**. Cause exacte non déterminée.
Le générateur de vias n'a pas été corrigé. La relecture locale ne simule pas
Fusion et les simulations des numéros de couches ne prouvent pas leur validité.
Voir DIAGNOSTIC_VIAS.md. Les anciens livrables ne sont pas validés pour import.
Deux vias portent aussi des options capping/filling non transférées.

## Prochaine action

Exécuter `output/diagnostic_via/test_un_via.ulp` dans la copie
`diagnostic_via.brd`, obtenir les rapports avant/après et le message éventuel.
L'ULP de diagnostic n'est pas encore compilé/exécuté ; aucun DRC effectué.
Serveur démarré sur http://127.0.0.1:8765 depuis le commit 0f22524.
La route health confirme cette révision. Parcours navigateur vérifié :
chargement exemple, génération en mode préparation, résultats et liens visibles.
Processus Windows 1676 ; PID et journaux dans .local/. Lancement avec
`python -X utf8 server.py` pour les journaux Windows redirigés.

## Mémoire

Contexte, décisions, sources et extraits disponibles actualisés. Pas d'export
intégral du chat ni d'accès supposé à d'autres conversations. État Git exact :
`git status --short` et `git log -1`. Aucune publication distante.
