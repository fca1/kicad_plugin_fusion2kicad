# 28 octobre 2026 — Correction boardshape et classe unique, R69

Autorisation utilisateur : corriger boardshape, tester ihm_pcb1.fbrd et installer.
Autorisation complémentaire explicite : prendre en charge class=2 après le second
blocage constaté durant l'essai complet.

Cause initiale : translate() de la R68 d280289 rejetait boardshape avant l'import
KiCad, car absent des objets autorisés. Fichier testé :
C:/Users/frant/Downloads/ihm_pcb1.fbrd, SHA256
1993b11e250e9e78e0614f811544e16774541941d0b1bca6ffe3702be8e1c425.
La copie ESTELEC/ihm_pcb1 est identique.

Correction : validation des contours segmentés boardshape contre les boucles
Dimension et les trous hole de plain/empreintes. Rotations et miroirs appliqués
pour la comparaison. Tolérance 0,003 mm pour le cache segmenté ; aucune primitive
source déplacée ou reconstruite. L'objet redondant est omis dans la copie traduite
uniquement après concordance, avec rapport. Contour non fermé, invalide, inconnu,
non représenté ou divergent refusé. Cas sans équivalent et arcs Dimension non
couverts restent explicitement refusés. Détection aussi dans les BRD XML non zippés.

Second blocage reproduit : onescope="class=2" refusé par modern_widths(), qui ne
reconnaissait que classes=... . Extension limitée à class=<numéro unique existant> ;
priorités inchangées, inventaire XML conservé. IHM définit 2=POWER, 0,4 mm, sans signal
actuellement affecté. Documentation RAG Fusion Custom rules lue intégralement :
https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CUSTOM-RULES-CPT.htm
(instantané 16 octobre) confirme sélection par classe et priorité de première
correspondance ; la syntaxe XML singulière est constatée dans le FBRD réel.

Validation avant commit : suite générale 84 tests, OK, 1 ignoré (avant extension
class=) ; ensuite 30 tests ciblés traducteur source/règles, tous OK, dont la nouvelle
régression class= et refus des expressions non prises en charge.
Préparation complète via workflow.prepare_board et CLI KiCad 10.0.7 réussie :
.local/boardshape_r69_test2/result.json. Import sans erreur. Trois classes,36 nets.
POWER minimum/préférence 0,4 mm ; autres classes 0,1524 mm.
Vérification indépendante du fichier KiCad : 75 composants source,78 empreintes
(3 trous plain deviennent des empreintes),12 NPTH retrouvés chacun une seule fois,
centres et diamètres concordants à 0,00001 mm,4 segments Edge.Cuts identiques après
inversion Y. Rapport .local/boardshape_r69_test2/geometry_verification.json.
FBRD source inchangé (SHA256 vérifié). Règles modernes non traduites signalées dans
le rapport existant ; aucun DRC de fabrication ni routage déclaré validé.

Tentative auxiliaire de lecture SWIG sans contexte applicatif : assertion wxWidgets ;
processus de diagnostic seul arrêté. Aucun processus KiCad utilisateur interrompu.
Vérification géométrique achevée par lecture indépendante du S-expression KiCad.

Installation prévue depuis archive exacte du commit, avec sauvegarde du paquet R68
et vérification SHA256. État final de livraison consigné dans STATUS.md après contrôle.
