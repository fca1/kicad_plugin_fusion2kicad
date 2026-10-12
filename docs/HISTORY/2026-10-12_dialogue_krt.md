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

## 12 octobre 2026 — Dialogue KRT installé après accord

Accord utilisateur « go ». Code installé depuis le commit
9153e8c4b99e90971dbd09062b8e47594c07a4a3 : 15 fichiers du plugin vérifiés SHA256,
sauvegarde et manifeste sous .local/dialogue_krt_9153e8c/. Compagnon Fusion inchangé.
L'étape 1 prépare les règles, ouvre la copie dans un nouvel éditeur puis ouvre
KiCadRoutingToolsPlugin.Run() ; aucun lancement CLI depuis cette étape.
Le choix des nets, du routage et des paramètres, puis le bouton Route, restent
à l'utilisateur. L'ancienne case de routage automatique est supprimée.
La demande d'ouverture est consommée une fois et n'agit que sur le PCB ciblé.

46 tests réussis. Recette depuis le paquet installé : import de l'export Fusion
conservé .local/automation_abd708f/native/first.brd ; l'ancien chemin Downloads
cube_pcb1_unrouted.brd n'existe plus au moment de cet essai. Projet de test :
.local/dialogue_krt_9153e8c/recette/fusion_2fdc60eb1172/resultat/carte_fusion.kicad_pro.
Dialogue KRT observé avec onglets Route, Advanced options, Differential, Fanout,
Planes et bouton Route. État initial Ready, 0 nets sélectionnés, progression 0.
SHA256 du PCB inchangé après ouverture. Aucun clic Route effectué par l'agent.
Échap n'a pas fermé KRT ; dernier état observé ensuite : 47 nets sélectionnés,
toujours Ready. Le dialogue est laissé ouvert. Ne pas attribuer ces sélections
à une automatisation de la passerelle. Les contrôles avant retour restent actifs.
Les autres éditeurs utilisateur n'ont pas été fermés ni sauvegardés. Recharger
les plugins ou redémarrer KiCad après sauvegarde pour les éditeurs déjà ouverts.
