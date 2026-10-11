# État réel

Mise à jour : 11 octobre 2026. Dépôt local :
`C:/Users/frant/Documents/ChatGPT/script_krt_fusion`. Branche : `master`.

## Réalisé et vérifié

- Projet autonome constitué à partir des seuls fichiers de la passerelle.
- Deux sources CAO copiées dans `inputs/cube_pcb1/` ; SHA-256 contrôlés.
- Génération et relecture du livrable depuis ce dépôt : 606 segments, 117 vias,
  47 nets ; mêmes nets, coordonnées, couches, largeurs et perçages après relecture.
- Simulations du numéro de couche Bottom : 16, 64 et 304.
- Mémoire de projet et instructions de mise à jour créées selon `epi-git`.

Preuves : `output/routage_cube_pcb1/rapport_conversion.json` et
`output/routage_cube_pcb1/verification_script.json`.

## Non vérifié et limites

- ULP non compilé/exécuté dans Fusion ; DRC non réalisé. La relecture locale
  ne prouve pas l'absence de courts-circuits ni la complétude du routage source.
- Deux vias ont des options `capping`/`filling` non transférées ; positions et
  nets documentés dans la notice des livrables.
- Le code actuel prend en charge ce cas de carte, pas tout PCB KiCad.
- Les rapports contiennent des chemins absolus : les régénérer après déplacement.
- Aucun remote et aucune publication. Cette mémoire accompagne le commit initial
  du projet ; `git log -1` et `git status --short` donnent son identifiant et
  l'état courant sans enregistrer un identifiant autoréférentiel dans ce fichier.

## Prochaine action

Lors d'une demande d'application, vérifier la carte cible et le commit, exécuter
l'ULP, contrôler le PCB obtenu puis lancer le DRC. L'actuelle demande de mise
sous Git n'autorise pas une application dans Fusion.

## Couverture des échanges

Notes de la conversation Autodesk copiées et identifiées comme synthèse ;
extrait verbatim des demandes récentes conservé. Pas d'export intégral de chat
disponible dans le dépôt. Aucune autre conversation précise nécessaire au
convertisseur n'est identifiée ; la liste exhaustive des autres chats n'est
pas établie. Les exports seront à fournir si une couverture historique intégrale
est souhaitée. Voir `docs/SOURCES.md`.
