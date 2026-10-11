# script_krt_fusion

Retour des pistes et vias calculés avec **KiCad Routing Tools** vers le PCB
d'origine dans **Fusion Electronics**, sans modifier le schéma ou l'implantation.

Projet autonome extrait du dépôt Autodesk le **11 octobre 2026**, à la demande
de l'utilisateur. Le dépôt est local ; aucune publication distante effectuée.

## Interface web locale

Démarrer avec `python -X utf8 server.py`, puis ouvrir http://127.0.0.1:8765.
Python 3 et Git suffisent ; aucune dépendance Python externe.

Sélectionner le PCB KiCad routé et l'export BRD original, ou charger l'exemple
cube_pcb1. Choisir le nom, la génération seule ou l'application par l'ULP,
le traitement des options capping/filling et la conservation du masque des vias.
Télécharger le ZIP avec ULP, rapports et notice. Le navigateur n'applique rien
à Fusion. Les conversions sont conservées dans `.local/jobs/`, ignoré par Git.
Le serveur écoute uniquement sur cet ordinateur ; arrêter avec Ctrl+C.

Tests : `python -m unittest discover -s tests -v`.

## État actuel — problème de vias ouvert

Le cas cube_pcb1 attend **606 segments et 117 vias, 47 nets** ; 88 composants
et 288 pads concordent. L'utilisateur a exécuté l'ULP : son export contient
**599 segments cuivre et aucun via**. Aucun message d'erreur n'a été remarqué.
La relecture hors Fusion réussissait, mais elle ne simule pas son interpréteur.
La cause exacte de l'absence des vias reste à établir ; ne pas considérer
la génération réussie comme une validation de l'import.

Un [test d'un seul via sur une copie](output/diagnostic_via/README.md) est préparé.
Les preuves et limites sont dans [le diagnostic](docs/DIAGNOSTIC_VIAS.md).
Le générateur de vias n'a pas été corrigé sur une hypothèse non vérifiée.

## Contenu

- `tools/` : convertisseur et vérificateur Python, bibliothèque standard uniquement.
- `inputs/cube_pcb1/` : copies des deux sources fournies par l'utilisateur.
- `output/routage_cube_pcb1/` : ULP, commandes d'audit et rapports de contrôle.
- `docs/` : contexte, décisions, état réel, inventaire des sources et historique.
- `AGENTS.md` : règles pour les futures tâches.

## Reproduire les livrables

Depuis la racine du dépôt, avec Python 3 :

```powershell
python tools/kicad_routage_vers_fusion.py inputs/cube_pcb1/route.kicad_pcb inputs/cube_pcb1/original.brd --output output/routage_cube_pcb1
python tools/verifier_script_routage.py output/routage_cube_pcb1
```

Ces commandes écrivent uniquement les livrables locaux et leurs rapports.
Le générateur enregistre les chemins absolus et les SHA-256 des sources. Après
déplacement du dépôt, régénérer le rapport avant d'exécuter le vérificateur.

Pour reprendre le projet, lire [PROJECT_CONTEXT](docs/PROJECT_CONTEXT.md),
[DECISIONS](docs/DECISIONS.md), puis [STATUS](docs/STATUS.md).
