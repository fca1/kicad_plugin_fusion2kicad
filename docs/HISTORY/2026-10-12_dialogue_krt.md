# Étape 1 : choix du routage dans KRT

Demande utilisateur et accord « go » : conserver la boîte KRT pour choisir puis
démarrer le routage. Cause confirmée : le parcours précédent appelait directement
route.py avec options fixes et une case de routage automatique cochée.

L'étape utilisateur appelle désormais prepare_for_krt, qui importe les règles
sans routage CLI. L'éditeur enfant reçoit une demande limitée au chemin de la
copie ; le plugin attend le chargement de cette carte et l'absence de modal,
puis appelle le point d'entrée natif KiCadRoutingToolsPlugin.Run(). Demande
consommée une seule fois, non transmise aux sous-processus. Pas de modification
du plugin KRT tiers. Les contrôles de l'étape 2 sont conservés.

46 tests réussis, dont import réel avec conservation du cuivre source, absence
de lancement de routage, attente de la bonne carte et refus après expiration.
Installation et essai graphique à consigner après commit.
