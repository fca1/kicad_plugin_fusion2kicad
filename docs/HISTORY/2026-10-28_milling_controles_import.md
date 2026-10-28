# 28 octobre 2026 — Règle Milling durable et contrôles d'import

L'utilisateur confirme la règle durable Milling puis demande les deux contrôles
systématiques précédemment proposés. Accord appliqué à la passerelle et inscrit
dans AGENTS.md des dépôts script_krt_fusion et autodesk.

Cause établie précédemment : l'importeur CLI produit quatre fp_line UNDEFINED pour
les wire Milling46 de U1 (W6100-EVB-PICO2-SMD-EDGE), malgré zéro erreur/avertissement.
L'éditeur affiche alors Undefined Layers Warning. Le succès CLI seul était donc
insuffisant pour qualifier l'ouverture. Source Fusion conservée intacte.

Correction : identifier la couche par son nom Milling ; transférer les wire
(lignes/arcs) et circle sur BoardOutline20 dans la copie de traduction, que la CLI
convertit en Edge.Cuts. Garder toutes les coordonnées, courbes et transformations.
Les primitives Milling non prises en charge restent refusées explicitement.
Rapport source : couches source, nombre de primitives et destination Edge.Cuts.
BRD XML et FBRD bénéficient de cette règle ; aucune modification de l'original.

Avant import : rapport_preflight.json regroupe les diagnostics indépendants de
traduction et les erreurs de chaque règle de largeur, puis les conflits globaux
que le résolveur peut détecter. La traduction liste tous les tags XML inconnus
rencontrés dans sa passe finale. Ce n'est pas une garantie de diagnostiquer toute
incompatibilité possible, ni un DRC ; une erreur structurelle peut empêcher
l'analyse d'autres structures dépendantes.
Après import : parcours du S-expression, contrôle de chaque affectation contre
les couches déclarées, y compris sélecteurs de pads. Diagnostic groupé par
référence ; ouverture refusée avant publication du projet si couche inconnue.
Résultat enregistré dans rapport_import.json indépendamment du succès CLI.

Essai IHM .local/milling_r70_test/result.json : préparation réussie, quatre traits
U1 sur Edge.Cuts, mêmes coordonnées locales après inversion Y, rectangle fermé
11×8,5mm. Aucune couche UNDEFINED. SHA256 source inchangé :
1993b11e250e9e78e0614f811544e16774541941d0b1bca6ffe3702be8e1c425.
Tests ciblés source/contrôle couches/workflow :18 tests, OK,1 ignoré (sans SWIG).
Suite générale et installation depuis commit : résultat final dans STATUS.md.
Les limites de transfert des autres catégories de règles restent signalées.

Suite générale :88 tests OK,1 ignoré. DRC CLI IHM :87 violations et95 éléments non connectés. Dont invalid_outline : fraisage U1 croise le bord extérieur (source U1 x=-97,1,y=72,5 ; fraisage local Y=-3..5,5, donc dépassement jusqu'à78mm pour bord77mm). Géométrie fidèlement conservée ; aucune correction de conception ni validation de fabrication. Rapport .local/milling_r70_test/drc.json.
