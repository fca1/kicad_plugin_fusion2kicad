# 3 décembre 2026 — refus MP2/1, couches Bottom homonymes

Accord utilisateur : diagnostic détaillé sur copie, puis correction ciblée sur november
après preuve de la cause. Aucun déploiement dans les compléments installés.

## Cause démontrée

Dans Fusion 2707.1.23, la copie native de source.fbrd du transfert
fusion_cc75016bda7c expose Top:1, Bottom:16 et Bottom:304.
La lecture API confirme 16/code c16/used=False et 304/code cb/used=True.
MP1/1 et MP2/1 sont des SMD sur 304, dx=dy=7,4 mm, roundness=100, angle=0.
Le garde R105 parcourt les deux noms Bottom : la comparaison avec 16 échoue.
La matrice native reproduit exactement « Cuivre du pad different : MP2/1 »
avec l'ancien garde et aucun écart avec le garde corrigé sur la même copie.
L'angle n'est donc pas la cause du refus constaté.
Le contrôle global ULP et layer_tokens du compagnon refusaient aussi ce doublon.

## Correction

- tools/cuivre_jonctions.py : lire le cuivre SMD uniquement sur sa couche physique,
  avec contrôle du nom de face attendu ; refuser une face absente ou différente.
  Les dimensions, arrondi et angles restent contrôlés ; diagnostic chiffré.
- tools/kicad_routage_vers_fusion.py : accepter exclusivement le couple 16/304
  lorsque 16 est vide ; autres ambiguïtés toujours refusées.
- fusion/PasserelleNovember/engine.py : même sélection, vérifiée par codes cb/c16.
- Commits de correction : 9e72474 et 69099da. Banc natif : 64f439e.
  Sondes ULP et matrice committées avant leur application, exécutées sur copies.

## Validation

Matrice ULP native : ancien refus reproduit, nouveau contrôle accepté,
6 altérations refusées (largeur, hauteur, arrondi, angle, face, couche absente).
Retour complet via SCR : success=True, verified=True, identity_preserved=True ;
application 2,443 s. 323 segments KiCad normalisés en 413 segments émis, 57 vias.
Erreur volontaire après une création de piste : rolled_back=True,
rollback_verified=True, copper_restored=True, identity_preserved=True ; 2,509 s.
Relecture hors Fusion réussie pour les numérotations 16 et 304.
Rapports privés : .local/mp2_20261203/{native_result,rollback_result,native_copper}.json,
retour/verification_script.json et tests/fusion/smd_guard_matrix.result.txt.

Limites existantes conservées : zones KiCad non transférées (connexions thermiques
non prises en charge), zones Fusion conservées ; 17 raccords recouverts sous le
minimum peuvent encore produire des erreurs Copper Width. Aucun DRC natif exécuté.
Les SHA256 des trois fichiers sources correspondent aux rapports initiaux.
Les copies sont fermées sans enregistrement ; prog_usure_bertin réactivé,
isModified=False. Le complément installé demeure R105, non modifié.

Documentation lue : RAG Fusion UL_SMD et UL_LAYER, instantané du 1 décembre 2026,
https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-SMD.htm
https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-LAYER.htm
ainsi que la définition Layer.code du Python installé 2707.1.23.
L'ancienne correction J3 (docs/HISTORY/2026-10-28_cuivre_j3_angle.md,
instantané d81f0f3) concernait une autre cause et ne suffit pas à expliquer MP2.

Tests automatisés ciblés : 30 réussites en 30,580 s dans le venv du plugin KiCad
10.0 (test_junctions, test_november, test_plugin_integration). Le Python général
avait un conflit de namespace tests avec un paquet installé ; relance dans le
runtime du plugin réussie. Les avertissements wx de handlers dupliqués ne sont
pas des échecs. Aucun changement de dépendance effectué.
