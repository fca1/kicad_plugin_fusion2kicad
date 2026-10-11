# Test isolé d'un via

Autorisé le 11 octobre 2026 par l'utilisateur : « Oui, préparer le test sur une copie ».

1. Ouvrir dans Fusion le fichier **diagnostic_via.brd** de ce dossier, comme
   document distinct. Il s'agit d'une copie de l'export fourni, sans aucun via.
2. Vérifier que l'onglet actif porte le nom **diagnostic_via**, puis lancer
   **test_un_via.ulp** avec Exécuter ULP. Ne pas lancer le convertisseur complet.
3. Le test reproduit un seul bloc `VIA … 1-16` du script en échec, sans RIPUP.
   Il écrit `test_un_via.avant.txt`, puis `test_un_via.apres.txt` et affiche le
   nombre de vias réellement présents. Il refuse une copie contenant déjà un via.
4. Transmettre les deux rapports et tout éventuel message Fusion. Si le rapport
   après n'existe pas, cela indique que le script n'a pas atteint la relecture.

La copie est réservée au diagnostic. Le test ne sauvegarde pas de carte et ne
touche pas au schéma. ULP préparé, mais pas encore compilé/exécuté dans Fusion.
Un échec peut encore être une erreur du test lui-même : conserver son message exact.
