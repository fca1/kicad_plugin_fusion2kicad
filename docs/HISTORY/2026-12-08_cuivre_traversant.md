# Contrôle des pastilles traversantes — 8 décembre 2026

Accord utilisateur : diagnostic sur copie, correction sur november et validation
complète du retour. Installation et publication non réalisées dans cette tâche.

## Cause native démontrée

Source : work_bertin/prog_usure_bertin.fbrd, SHA256
ab03d007798dc1766d7a3d3c1ff9e7ca5edfd74e66e7596e4bc260850674ad1d.
Capture KiCad : fusion_cc20a32f37c6 (KiCad 10.0.8, modifications non enregistrées
incluses à la capture). La sonde committée 38e4bbf relève pour U$10/P$1 :
- Top:1, used=1 : diamètre 3,81 mm, rond, perçage 2 mm.
- Bottom:16, used=0 : diamètre 3,00 mm, rond, perçage 2 mm.
- Bottom:304, used=1 : diamètre 3,81 mm, rond, perçage 2 mm.

L'ancien contrôle traversant compare les deux homonymes Bottom à 3,81 mm et
refuse donc la valeur 3,00 mm de la couche historique inactive. La correction
R117 des SMD ne concernait pas cette branche du code. La matrice native reproduit
le refus ancien et accepte le nouveau contrôle sur la même copie.

## Correction et preuves

Commit 7e7ed97103b72c9e91430e17715b296a50bccb52 : tools/cuivre_jonctions.py
exclut seulement Bottom:16 vide lorsqu'une Bottom:304 existe. Le contrôle compte
les autres candidats et exige une couche unique ; diamètre, forme et orientation
restent contrôlés. Les contrôles Top passent ; diamètre altéré, forme altérée et
couche absente restent refusés. Sondes et code committés avant exécution Fusion.

Retour régénéré dans work_bertin/retour_traversants_20261208/resultat.
Application SCR sur copie : success=True, verified=True, identity_preserved=True ;
465 commandes, 2,088 s. Relecture hors Fusion : 281 segments, 52 vias, 20 nets,
numérotations simulées 16 et 304. Les trois sources sont inchangées par SHA256.
La copie est fermée sans enregistrement ; état isModified du document utilisateur
False avant et après. Rapports validation_fusion.json et cuivre_avant/apres.json
à la racine du dossier de retour ; verification_script.json dans resultat.
30 tests ciblés réussis en 27,345 s dans le venv du plugin (junctions, november,
plugin_integration). Aucun changement des compléments installés R117.

## Limites

64 contacts cuivre sans jonction explicite sûre : contacts conservés sans raccord
ajouté, chevelus à contrôler. Deux raccords sous le minimum entièrement recouverts
peuvent encore produire des erreurs Copper Width. Pas de DRC natif exécuté.
Le succès de relecture valide le routage transféré, pas l'absence de chevelus.

Source documentaire consultée au diagnostic : RAG Fusion UL_PAD, instantané du
1 décembre 2026, lu intégralement :
https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-PAD.htm
La cause précise repose sur la sonde native, pas sur les seuls extraits du RAG.
