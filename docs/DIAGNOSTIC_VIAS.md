# Diagnostic des vias — 11 octobre 2026

## Constats établis

- Source KiCad : 117 vias ; ULP et SCR produit : 117 commandes VIA.
- Export utilisateur `cube_pcb1_scripted.brd` : 0 via, 599 segments cuivre
  (472 couche 1, 127 couche 16), 141 airwires. L'absence est aussi constatée
  par lecture de la carte ouverte via l'API Fusion.
- L'utilisateur n'a pas remarqué de message d'erreur pendant l'exécution.
- Le SCR présent à côté de l'ULP contient `VIA … ROUND 1-16 (…)`, après
  `CHANGE STOP OFF` et `CHANGE DRILL`. Il se termine bien par RATSNEST.
- Les paramètres designrules des deux BRD XML sont identiques ; layerSetup
  reste `(1*16)`. Les fils lus par l'API utilisent également 1 et 16.
- La table des couches lue par l'API présente Route16=16, Bottom=304 ;
  la constante ULP utilisée a pourtant produit Bottom=16 dans le SCR.

## Cause et limites

**La cause exacte de l'absence des 117 vias n'est pas encore établie.**
L'hypothèse d'une incompatibilité de numérotation reste plausible, mais la
coexistence des données historiques et de la table étendue interdit de
conclure automatiquement que remplacer 16 par 64 suffit.
Une interruption avant le bloc VIA reste également possible.
Les 599 segments ne prouvent pas seuls une perte de cuivre : une fusion de
segments colinéaires peut changer le nombre d'objets ; équivalence non vérifiée.

Le vérificateur Python compare les commandes générées avec la géométrie source.
Ses simulations Bottom=16/64/304 ne reproduisent pas l'interpréteur Fusion et
n'établissent pas que ces identifiants sont acceptés par VIA. La présentation
initiale des constantes comme adaptation suffisante était trop affirmative.
Aucune correction de la génération des couches/vias n'a été appliquée.

## Prochain essai autorisé

L'utilisateur a autorisé la préparation d'un test sur copie. Le dossier
`output/diagnostic_via/` contient une copie distincte du BRD défaillant et un
ULP qui reproduit un seul bloc VIA, avec lecture avant/après, refus sur le
nom de carte original et aucun RIPUP. Cet ULP n'a pas encore été exécuté.
Le résultat déterminera la prochaine expérience et la correction justifiée.

## Preuves conservées

- `inputs/diagnostic_vias/scripted_sans_vias.brd` : copie intégrale de
  `C:/Users/frant/Downloads/cube_pcb1/cube_pcb1_scripted.brd`.
- `inputs/diagnostic_vias/script_execute.scr` : copie intégrale du SCR trouvé
  dans `output/routage_cube_pcb1/`, sans régénération ni modification.
- Empreintes des deux fichiers : `inputs/diagnostic_vias/sha256.json`.

## Documentation consultée (ne prouve pas la cause de ce cas)

- [Syntaxe VIA Autodesk](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-V.htm).
- [Support Autodesk : vias traversants 1–64](https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Unrouted-Airwire-DRC-Message-for-Ground-Polygon-Connected-Signals-in-Fusion.html).
- [Signalement communautaire des numéros ULP et CLI incompatibles](https://forums.autodesk.com/t5/fusion-electronics-forum/bug-via-commands-broken-with-new-internal-layer-counts/m-p/14262315/highlight/true).
