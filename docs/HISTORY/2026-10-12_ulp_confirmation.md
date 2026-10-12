## 12 octobre 2026 — Confirmation d’application dans l’ULP

Demande utilisateur et accord « go » : remplacer l’arrêt après génération par une proposition explicite d’application. Cause confirmée dans le code installé et le livrable utilisateur : service.py impose --prepare-only ; le lanceur affiche « Script genere sans application » puis exit(0). Aucun échec de génération observé.

Ajout de --confirm-apply, exclusif de --prepare-only. Pour 2 couches, après tous les contrôles et la création du SCR, l’ULP propose « Appliquer les pistes et vias » ou « Conserver sans appliquer ». Fermer, Échap et Entrée ne modifient pas la carte. Le premier bouton appelle la commande SCRIPT existante. Le mode historique préparation seule est conservé ; 4/6 couches restent préparation seule. Notice plugin mise à jour. Les 21 tests passent avec D:/kicad/bin/python.exe, dont intégration des deux opérations, contrôle du dialogue généré, ordre des vérifications et sources inchangées. Compilation/exécution du nouveau dialogue dans Fusion non vérifiée à ce stade ; aucune application au PCB par l’agent.

Référence de syntaxe : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-DIALOGS-REF.htm (dlgMessageBox, index 0, bouton par défaut et annulation).

Suivi distinct : le logo proposé a été accepté et la publication publique GitHub du code sans cartes ni rapports privés a été autorisée. Ces deux demandes restent à terminer ; aucune publication confirmée à ce stade.


Déploiement terminé : commit 4ae9cdfd1727612d28b1847d1795b7fec96d49bb, paquet output/plugin_confirmation_4ae9cdf ; 10 fichiers installés dans le plugin KiCad et comparés par SHA256. Rechargement de l’interface non effectué. Nouveau livrable généré à partir des instantanés du dernier essai utilisateur : C:/Users/frant/Downloads/cube_pcb1/cube_pcb1_output/fusion_76a347603098/resultat_confirmation/carte_fusion_pistes_vias.ulp. Relecture géométrique réussie ; ancien résultat conservé. Aucun lancement dans Fusion, aucune carte modifiée.
