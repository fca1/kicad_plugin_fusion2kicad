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

## Transfert des règles Fusion vers KiCad — 12 octobre 2026

La première section de l'interface reçoit le BRD, le PCB importé et son projet
`.kicad_pro`. Fournir aussi le `.kicad_dru` existant, ou confirmer son absence.
Les règles personnalisées non vides sont refusées pour éviter une fusion ambiguë.
Le ZIP contient une copie inchangée du PCB, un projet complété, les contraintes
de classes, un rapport avant/après et la notice. Extraire le ZIP puis ouvrir
son `.kicad_pro` dans KiCad. Conserver les trois fichiers KiCad ensemble.

Les nets sont appariés par tous leurs contacts composant/pad. Les règles
transférées couvrent les largeurs, clearances, vias traversants, minima de
fabrication, cuivre–bord et distance entre perçages. Les valeurs de classe nulles
sont résolues avec les minima globaux. La largeur minimale effective Fusion
sert de largeur de routage ; ce choix figure dans le rapport.

**Limites explicites :** les clearances distinctes par type d'objet ou paire
de classes sont majorées, pas reproduites à l'identique. Les règles non
transférées sont inventoriées. Les paramètres différentiels restent ceux de
KiCad, sans validation Fusion. Le diamètre de via est calculé avec les anneaux
Fusion pour le perçage de classe ; changer ensuite ce perçage demande un
nouveau contrôle. La géométrie existante n'est pas redimensionnée.

Dans KRT, utiliser les paramètres des classes, désactiver **Clearance ceiling**,
choisir **Escalation off** et vérifier le résumé des dimensions. Ne pas réutiliser
une valeur manuelle du précédent routage sans la contrôler.

Validation disponible : `output/regles_cube_pcb1/`. KiCad 10.0.7 et le lecteur
KRT 0.23.0 retrouvent les quatre paramètres sur les 51 nets. DRC : 185 violations
et 31 éléments non connectés (avant transfert : 195 et 31) ; les 22 erreurs
de largeur deviennent visibles grâce aux minima de classes. Ce n'est pas une
carte validée pour fabrication. Le rapport détaille les catégories, notamment
les bibliothèques externes manquantes. Aucun nouveau routage exécuté.

```powershell
python -X utf8 tools/regles_fusion_kicad.py inputs/cube_pcb1/original.brd inputs/cube_pcb1/route.kicad_pcb inputs/cube_pcb1/source.kicad_pro --output .local/nouvelle_copie --name cube_pcb1
```

La sortie doit être vide. Le vérificateur facultatif
`tools/verifier_regles_kicad.py` s'exécute avec le Python de KiCad et l'option
`--krt CHEMIN_DU_PLUGIN` ; il contrôle la lecture réelle sans router.

## Empilements 2, 4 et 6 couches

Le transfert de règles accepte les empilements ordinaires de 2/4/6 couches et
refuse les vias borgnes/enterrés. Le retour associe les couches par ordre physique
déclaré dans `layerSetup`, avec contrôle du nombre et des noms. Les commandes
des couches internes emploient leur nom source, dont l'ULP vérifie l'existence.
**Retour 4/6 couches : préparation uniquement**, jusqu'à validation dans Fusion.
Les tests 4/6 couches sont synthétiques ; ils ne constituent pas un essai réel.
La génération des VIA reste inchangée en attendant le diagnostic causal.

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
