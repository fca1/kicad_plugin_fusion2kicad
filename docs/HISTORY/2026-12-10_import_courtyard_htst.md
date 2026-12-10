# Import du contour de placement HTST — 10 décembre 2026

Pour HTST-105-01-XX-DV-A, la passerelle copie les quatre côtés du rectangle extérieur tDocu (22,72 × 14,50 mm) dans un BRD intermédiaire réservé à l’import KiCad. La copie utilise la couche d’échange 39. L’importeur natif applique la transformation du composant et place le contour sur F.CrtYd ou B.CrtYd. Les deux rectangles Fab sont conservés. Une définition de placement préexistante sur la couche 39 est prioritaire.

Vérification avec la carte Bertin et une copie dont J7 a été retourné et tourné de 37°. Les quatre segments du courtyard coïncident avec les segments Fab extérieurs. Après Beautify Labels, les polygones des traits du texte J7 sont à 0,269 mm du contour sur Top et à 2,598 mm sur Bottom. Les 14 tests d’intégration du plugin et des labels ont réussi. Preuves locales dans .local/courtyard_htst_20261210.
