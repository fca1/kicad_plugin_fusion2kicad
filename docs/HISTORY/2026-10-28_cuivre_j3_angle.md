# Correction du contrôle d’orientation du cuivre J3

Suite de la correction J3 autorisée par « go ». Le RUN utilisateur dans
fusion_1b189dddfa06 exige encore 90 degrés pour J3/20, rond, tandis que la
lecture Fusion du diagnostic précédent donne 270 degrés. La R75 inverse
l’angle miroir pour comparer les géométries, mais le contrôle ULP exigeait
une représentation angulaire exacte. Il provoque donc un faux rejet.

Le contrôle conserve forme, diamètre par couche, dimensions SMD, arrondi,
couche, positions et nets. Il ignore l’orientation d’un cercle et accepte
les symétries des carrés (90 degrés), octogones (45) et SMD (180).
La valeur brute diamètre=0 de l’API ne démontre pas le diamètre effectif
par couche ; ce dernier reste contrôlé par l’ULP dans Fusion.
Documentation consultée lors du diagnostic : RAG Fusion UL_PAD,
https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-PAD.htm
et code local tools/cuivre_jonctions.py. Ne pas confondre génération et
vérification hors Fusion avec compilation ULP ou DRC natif.

Tests et installation : voir le complément de livraison. Le correctif
de mémoire de source pendant la session IPC reste distinct et non réalisé.
