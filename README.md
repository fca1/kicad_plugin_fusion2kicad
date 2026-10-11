# script_krt_fusion

Retour des pistes et vias calculés avec **KiCad Routing Tools** vers le PCB
d'origine dans **Fusion Electronics**, sans modifier le schéma ou l'implantation.

Projet autonome extrait du dépôt Autodesk le **11 octobre 2026**, à la demande
de l'utilisateur. Le dépôt est local ; aucune publication distante effectuée.

## État actuel

Le cas `cube_pcb1` est préparé : **606 segments et 117 vias, 47 nets**.
Les 88 composants et les 288 pads ont été comparés au BRD original.
Le contrôle hors Fusion est réussi. **L'ULP n'a pas été exécuté/compilé dans
Fusion et aucun DRC n'a été réalisé.** Il ne s'agit pas d'un convertisseur
universel de toutes les cartes KiCad.

Le lanceur à utiliser dans le PCB 2D Fusion est
[cube_pcb1_pistes_vias.ulp](output/routage_cube_pcb1/cube_pcb1_pistes_vias.ulp).
Il contrôle la carte cible, génère le `.scr` avec les constantes de couches
du moteur Fusion puis l'exécute. Consulter la
[notice d'application et ses limites](output/routage_cube_pcb1/README.md),
notamment les options de fabrication de deux vias non transférées.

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
