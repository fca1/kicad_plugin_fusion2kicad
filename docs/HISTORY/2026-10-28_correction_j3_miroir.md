# 28 octobre 2026 — Correction J3 : ordre rotation/miroir

Accord « go » après diagnostic sur fusion_f022ee9cbe8e. La transformation
locale Fusion doit effectuer rotation, miroir X éventuel, puis translation.
L'ordre inverse causait les20 faux rejets J3 MR270. Preuves du diagnostic dans
2026-10-28_diagnostic_j3_miroir.md. Le module fusion_geometry est commun aux
centres de pastilles et aux trous d'empreinte du contrôle boardshape. Les
orientations cuivre miroir inversent l'angle total (élément+pastille), modulo
la symétrie180° des formes prises en charge. Les nets et seuils sont inchangés.

16 tests ciblés réussis. Oracle natif : import CLI KiCad10 de10 empreintes
asymétriques Top/Bottom R0/90/180/270/37, positions SMD/pads/trous et angle SMD17°.
Le fixture boardshape précédent encodait le même ordre incorrect : MR90 du trou
(2;3) à l'origine(10;10) doit donner(13;12), pas(7;8).
Test utilisateur :299 contacts,20 J3,écart max2,5e-7 mm ;636 segments,162 vias,
1zone transférée,aucun contact non résolu. Vérification du script réussie.
4 raccords sous minimum entièrement recouverts signalés, contrôle DRC nécessaire.
Aucune exécution dans Fusion. Suite complète et installation : voir complément.
