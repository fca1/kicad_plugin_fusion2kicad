# Instructions — script_krt_fusion

## Règle durable Milling — 28 octobre 2026

- L'utilisateur confirme la conversion des contours `Milling` Fusion vers
  `Edge.Cuts` KiCad. Ne pas les réaffecter à `User.Comments` ni les supprimer.
- Conserver la géométrie et les transformations des empreintes. Toute primitive
  non prise en charge doit être signalée, sans conversion silencieuse.
- Regrouper les incompatibilités détectables avant import ; contrôler les couches
  du fichier KiCad produit indépendamment du statut et du rapport de la CLI.
- Ne jamais déclarer une ouverture validée sur le seul succès de l'import CLI.

- Lire `docs/PROJECT_CONTEXT.md`, `docs/DECISIONS.md` et `docs/STATUS.md` pour
  reprendre le travail. L'inventaire des sources est `docs/SOURCES.md`.
- À la fin de chaque tâche liée à ce projet, actualiser les fichiers pertinents
  de `docs/PROJECT_CONTEXT.md`, `docs/DECISIONS.md`, `docs/STATUS.md` et
  `docs/HISTORY/` à partir des sources effectivement disponibles ; consigner les
  corrections et distinguer demandes et réalisations.
- Avant toute création, modification ou suppression de code, tests, scripts ou
  configuration exécutable, décrire les changements envisagés et obtenir
  l'accord explicite préalable de l'utilisateur pour ces changements. Une
  demande d'analyse ou de documentation ne donne pas cet accord. Tenir compte
  des autorisations déjà données dans la session.
- Avant une correction de bug, établir la cause à partir du code et du
  comportement observé ; présenter les preuves, limites et hypothèses. Ne pas
  corriger sur la seule base d'un symptôme non expliqué.
- Avant chaque déploiement, créer un commit Git contenant les changements à
  déployer et vérifier que le déploiement porte sur ce commit. Ne pas déployer
  de changements non committés. L'application d'un ULP/SCR dans Fusion est un
  déploiement ; sa génération locale n'en est pas un.
- Commenter les parties non triviales du code en expliquant le raisonnement
  utile à leur maintenance. Rédiger la documentation en français.
- Conserver les sources utilisateur intactes. Le périmètre est pistes/vias ;
  ne pas modifier le schéma, les composants, les pads ou les nets logiques.
- Ne pas supposer que les numéros de couches EAGLE exportés sont ceux de Fusion.
  Ne pas confondre la relecture hors Fusion avec une compilation ULP ou un DRC.
- Vérification : commandes de génération et de contrôle indiquées dans README.md.
- Ne pas publier les cartes sources ni l'historique sans destination et périmètre
  de partage explicitement autorisés.
