> État actualisé le 11 octobre 2026 : l’utilisateur a exécuté ce lanceur.
> Son export contient **0 via sur les 117 attendus**. Le diagnostic reste ouvert.
> Les indications ci-dessous décrivent la génération initiale ; elles ne
> constituent pas une validation de l’import. Voir `docs/DIAGNOSTIC_VIAS.md`.

# Retour du routage KiCad vers Fusion — cube_pcb1

Créé le 11 octobre 2026 à la demande de l'utilisateur. **Généré et vérifié hors
Fusion ; non exécuté dans Fusion, compilation ULP et DRC non effectués.**

## Utilisation

1. Conserver une copie du PCB original, puis ouvrir le **PCB 2D `cube_pcb1`**
   correspondant au BRD fourni. Ne pas lancer dans le schéma.
2. Dans **Automatiser → Exécuter ULP**, choisir `cube_pcb1_pistes_vias.ulp`.
3. Le lanceur contrôle les références, implantations, empreintes, centres des
   pads et affectations de nets. Il s'arrête si ces données diffèrent.
4. Il génère `cube_pcb1_pistes_vias.scr` à côté du fichier ULP, avec les numéros
   de couches du moteur Fusion, puis exécute ce script. Le dossier doit être
   accessible en écriture. Les exécutions suivantes remplacent ce SCR généré.
5. Après import, contrôler le résultat de `RATSNEST`, lancer le DRC Fusion et
   examiner ses résultats avant de sauvegarder ou de fabriquer.

Le lanceur remplace les pistes et vias des **47 nets listés dans le rapport**.
Il recrée **606 segments et 117 vias**, y compris les portions conservées du
routage original. Il ne faut donc pas ajouter ces objets par-dessus les anciens.
L'original contient 112 segments cuivre et un via ; 38 segments n'ont pas
d'équivalent géométrique strict dans le KiCad fourni (ils ont pu être découpés,
déplacés ou reroutés). Les 84 fils de couche Unrouted sont des liaisons de
chevelu, pas des pistes à recopier.

Aucun composant, pad, attribut TP, contour, trou mécanique ou net logique n'est
créé ou déplacé. Le schéma reste inchangé. Le script modifie aussi les réglages
d'édition nécessaires : unité mm, couches cuivre visibles, tracé rectiligne,
style continu, couche active et réglages de diamètre/perçage des vias.

## Correspondances vérifiées

- **88 composants, 288 pads** : mêmes affectations électriques et mêmes centres
  après changement de repère, à l'arrondi numérique près (< 0,000002 mm).
- `X_Fusion = X_KiCad - 38,5011 mm`.
- `Y_Fusion = 136,0036 mm - Y_KiCad`.
- Aucun miroir supplémentaire PCB0/PCB1 : le fichier fourni est déjà PCB1.
- `F.Cu` → Top ; `B.Cu` → Bottom ; vias traversants Top–Bottom.
- `~{CMD_RESET}` dans KiCad → `!CMD_RESET` dans Fusion. Correspondance prouvée
  par les contacts `TP404.1` et `U$4.RLYX3C` et par la bijection de tous les nets.
- Les quatre empreintes `UNK_HOLE_*` sont les quatre trous NPTH Ø2 mm de
  l'original. Leurs positions et perçages correspondent ; elles ne sont pas
  recréées par le script.
- Largeurs : 0,1524 / 0,2 / 0,418 / 0,6 / 1 / 1,4 mm.
- Vias : 116 × diamètre 0,6 mm/perçage 0,3 mm et 1 × diamètre 0,55 mm/perçage 0,35 mm.

Les numéros des couches de l'export EAGLE ne sont pas supposés identiques à ceux
du moteur Fusion courant. Le lanceur utilise ses constantes `LAYER_TOP`,
`LAYER_BOTTOM`, `LAYER_PADS` et `LAYER_VIAS` pour le SCR. Les couches Top, Bottom,
Pads et Vias sont rendues visibles avant `RIPUP`, car cette commande ne traite
que les couches visibles.

## Limites

La vérification hors Fusion relit les commandes réellement embarquées dans
l'ULP et reconstitue le routage, puis le compare aux objets KiCad : segments,
vias, noms, couches, dimensions et coordonnées. Trois numérotations Bottom
sont simulées (16, 64, 304). Ce n'est pas une compilation ULP ni une simulation
du moteur Fusion, et cela ne prouve ni l'absence de courts-circuits ni la
complétude électrique du routage reçu.

Les règles de fabrication et les paramètres du masque restent ceux de Fusion.
L'ouverture forcée du masque sur le via original CHARGE+ est conservée. Les
options KiCad `capping=yes` et `filling=yes` de deux vias ne sont pas transférées :

| Net | X Fusion (mm) | Y Fusion (mm) | Diamètre / perçage (mm) |
| --- | --- | --- | --- |
| DRIVE_IRQ | 64,0989 | 27,2036 | 0,6 / 0,3 |
| MEAS_MOT+ | 14,6989 | 22,2036 | 0,6 / 0,3 |

Il n'y a ni zone cuivre ni arc de piste dans le KiCad fourni, ni polygone cuivre
dans le BRD original. Le convertisseur refuse les cas non pris en charge au
lieu de les omettre. Les sources utilisateur ne sont pas modifiées.

## Sources et traçabilité

Depuis l'isolement dans le dépôt `script_krt_fusion`, les copies autonomes sont
`inputs/cube_pcb1/route.kicad_pcb` et `inputs/cube_pcb1/original.brd`. Les chemins
ci-dessous indiquent la provenance utilisateur. Les rapports de ce dépôt sont
régénérés à partir des copies autonomes.

- KiCad : `C:/Users/frant/Downloads/cube_pcb1/cube_pcb1/cube_pcb1.kicad_pcb`.
- Original : `C:/Users/frant/Downloads/cube_pcb1.brd`.
- Empreintes SHA-256, détail des pads et géométries : `rapport_conversion.json`.
- Résultat de relecture des commandes : `verification_script.json`.
- `commandes_audit.txt` est une copie lisible avec marqueurs de couches :
  **ce n'est pas un script exécutable**.
- Générateur : `tools/kicad_routage_vers_fusion.py` dans le dépôt.
- Vérificateur : `tools/verifier_script_routage.py` dans le dépôt.

Références de syntaxe Autodesk :
[LINE](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-L.htm),
[VIA](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-V.htm),
[RIPUP](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-R.htm),
[UL_LAYER](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-LAYER.htm),
[UL_CONTACT](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-CONTACT.htm).
