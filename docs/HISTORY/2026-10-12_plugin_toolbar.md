

## 12 octobre 2026 — Bouton dans la barre supérieure

Demande utilisateur : afficher le plugin dans la barre supérieure et préciser son logo. Cause confirmée : show_toolbar_button=False et aucun icon_file_name dans ActionPlugin. Activation du bouton et icône propre à la passerelle : deux flèches bleue et orange, fond transparent, PNG 32 px avec source SVG. Paquet mis à jour ; installation après commit prévue.

Déployé après commit 36d3d92 ; 10 fichiers installés comparés par SHA256. GetShowToolbarButton=True et icône PNG valide contrôlés. Le rechargement de la fenêtre KiCad ouverte n’a pas pu être confirmé : les actions UI n’ouvrent pas le menu Tools dans cette session. Demander Refresh Plugins ou redémarrage ; ne pas prétendre que le bouton est déjà visible à l’écran.

## 12 octobre 2026 — Proposition de logo avec symboles Fusion et KiCad

L'utilisateur juge les flèches seules insuffisantes pour identifier le plugin et fournit deux captures : F blanc sur orange (Fusion), Ki blanc sur bleu (KiCad). Proposition visuelle générée à partir de ces références : deux badges disposés en diagonale, reliés par des flèches d'échange. Fichier : C:/Users/frant/.codex/generated_images/01a12b8b-b617-7693-87d8-55fb03e971f0/exec-d5c34300-3d35-4ac5-b8ea-ddb756c2c27f.png. Une première génération sans références, affichée tardivement, n'est pas la proposition retenue. Proposition seulement : aucun remplacement de l'icône installée, aucune validation utilisateur reçue. Vérification de lisibilité à 32 px à effectuer lors de l'intégration.
