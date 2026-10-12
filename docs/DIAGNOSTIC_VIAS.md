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

## 12 octobre 2026 — Essais réels Fusion après ouverture de la copie

Après confirmation utilisateur « ok », la copie diagnostic_via a été vérifiée active. ULP minimal inchangé depuis 0f22524 : 0 puis 1 via DRIVE_IRQ, (64,0989 ; 27,2036), diamètre 0,6, perçage 0,3, étendue 1-16. Le lanceur complet inchangé depuis 0051803 a ensuite créé 117/117 vias. Comparaison exhaustive nets/positions/diamètres/perçages/étendues concordante. L’API de cette copie rapporte Top=1 et Bottom=16. L’absence historique de vias n’est pas reproduite, sa cause reste indéterminée ; aucune correction arbitraire des numéros de couches.

Export de contrôle retour_complet.brd : 599 segments pour 606 en entrée. Couverture des axes vérifiée dans les deux sens, par net/couche/largeur, tolérance 0,000002 mm : aucun manque ou ajout. L’écart de compte provient des fusions de segments colinéaires. Éléments, contacts et objets plain inchangés. Preuves dans output/diagnostic_via : comparaison_vias.json, verification_retour.json, rapports ULP et export BRD.

DRC Fusion explicitement exécuté, checked=true : 196 erreurs, dont 143 Air Wire, 24 Copper Width, 8 Copper Clearance, 14 Board Outline Clearance et 7 Drill Clearance. La géométrie retrouvée ne suffit donc pas à valider la connectivité. Cas établi DRIVE_IRQ : centre via (132,8989 ; 30,0036), rayon 0,3 mm ; piste Top commençant en (132,9989 ; 30,0036), soit 0,1 mm du centre mais dans le cuivre. Ajout diagnostique d’une ligne de largeur 0,2 mm entre ces points, entièrement contenue dans le disque cuivre : DRC 195 erreurs dont 142 Air Wire, autres catégories inchangées. Cela prouve une connexion par recouvrement non reconnue dans ce cas, pas la cause de tous les chevelus. Source Autodesk : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-S.htm (connexion au centre) et ECD-CLI-L.htm (LINE avec nom de signal sans contrôles automatiques).

Le test test_connexion_centre.scr a d’abord été interrompu par « Unknown layer: Top » ; l’interface nomme cette couche ct Top, malgré l’API/ULP Top. La version committée be77566 emploie 1, déjà validé par le script complet, et réussit. Ceci limite aussi la confiance dans les noms de couches internes : retour 4/6 reste préparation seulement.

Aucun document Fusion sauvegardé ; copie active laissée modifiée avec les 117 vias et la liaison diagnostique supplémentaire. Export distinct apres_connexion_centre.brd conservé. Aucun générateur de connexion automatique ajouté : une normalisation des jonctions pistes/pads/vias, sans cuivre supplémentaire hors cuivre existant, reste à concevoir et à tester avant validation électrique du retour. Notice web et README des livrables actualisés ; 14 tests réussis. L’ancien échec 0/117 reste un fait historique, plus le résultat courant.
