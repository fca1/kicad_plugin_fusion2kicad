

## 12 octobre 2026 — Bouton dans la barre supérieure

Demande utilisateur : afficher le plugin dans la barre supérieure et préciser son logo. Cause confirmée : show_toolbar_button=False et aucun icon_file_name dans ActionPlugin. Activation du bouton et icône propre à la passerelle : deux flèches bleue et orange, fond transparent, PNG 32 px avec source SVG. Paquet mis à jour ; installation après commit prévue.

Déployé après commit 36d3d92 ; 10 fichiers installés comparés par SHA256. GetShowToolbarButton=True et icône PNG valide contrôlés. Le rechargement de la fenêtre KiCad ouverte n’a pas pu être confirmé : les actions UI n’ouvrent pas le menu Tools dans cette session. Demander Refresh Plugins ou redémarrage ; ne pas prétendre que le bouton est déjà visible à l’écran.
