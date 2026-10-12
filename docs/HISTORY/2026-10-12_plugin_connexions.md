# 12 octobre 2026 — Plugin KiCad et correction des connexions

## Autorisation et cause

L’utilisateur demande de remplacer le serveur web par un plugin KiCad puis « il faut également le corriger en même temps, go ». Cela autorise le plugin et la correction des connexions du retour. La cause confirmée est la topologie des pistes LINE importées : des cuivres superposés ne donnent pas toujours une connexion reconnue par Fusion sans raccordement explicite des axes/centres. Le cas DRIVE_IRQ a d’abord été prouvé par un segment de 0,1 mm entièrement dans le via. L’ancien échec 0/117 vias n’est pas reproduit et reste sans cause établie.

## Réalisation

Plugin Python pcbnew/wx autonome pour KiCad 10, menu Tools → External Plugins → Passerelle Fusion ↔ KiCad. Capture de la carte en mémoire par PCB_IO_MGR.Save sans enregistrer le fichier source ni changer son nom. SaveProjectCopy capture les paramètres courants pour la copie de projet. Deux actions : transfert des règles dans une copie à ouvrir ensuite dans KRT ; préparation d’un ULP/SCR de retour. Aucun serveur requis. Le serveur historique b6eff20 reste en place ; aucun nouveau redémarrage tenté.

La normalisation découpe les pistes aux intersections, raccorde les centres de pads/vias et les extrémités décalées de pistes de même net/couche. Chaque nouvelle capsule est prouvée contenue dans des disques cuivre inscrits, leur union, ou une piste source. Diamètres de pads automatiques calculés avec les anneaux Fusion. Les pistes source sont conservées. Une forêt de connexions supprime 56 raccordements redondants ; 116 raccordements restent sur cube_pcb1. Aucun routage de liaison manquante à travers l’air. Les composants, pads, schéma et nets logiques ne sont pas modifiés.

## Validation réelle

Essais sur la copie Fusion diagnostic_via uniquement, non sauvegardée. Chevelus : 143 initialement, 92 première correction, 60 deuxième, 39 diagonales, 31 union du cuivre. Version finale e986fd7 : 31 Air Wire, tous GND, comme les 31 non-connectés de la source KiCad. 765 segments générés deviennent 752 après fusion de segments colinéaires dans Fusion ; couverture des axes dans les deux sens, par net/couche/largeur, tolérance 0,000002 mm. 117 vias exacts (nets, positions, diamètre, perçage, étendue 1-16). Éléments, contacts et objets plain identiques au retour de référence.

DRC final checked=true : 31 Air Wire, 29 Copper Width (28 BIG_POWER, 1 POWER), 8 Copper Clearance, 14 Board Outline Clearance, 7 Drill Clearance et 28 Wire Stub. Avant normalisation : 24 Copper Width et aucun Wire Stub. La segmentation et les raccordements augmentent certains marqueurs ; la suppression des liens redondants ne supprime pas les avertissements Wire Stub. Ne pas annoncer un DRC vierge ou un PCB prêt à fabriquer. Les preuves de confinement du cuivre ne remplacent pas une validation de fabrication.

21 tests passent avec le Python KiCad 10.0.7, dont intégration réelle du paquet : modification volontaire d’une largeur en mémoire capturée, originaux PCB/projet inchangés par SHA256, deux modes réussis. Interface réelle : transfert 4 classes/51 nets sur carte ouverte modifiée, puis retour 606 segments/117 vias/116 jonctions après rechargement. Le retour généré depuis l’interface a exactement les mêmes segments/vias/jonctions que la géométrie validée dans Fusion. Lecture KiCad et KRT 0.23.0 : 51 nets × 4 paramètres concordants.

## Déploiement et livrables

Code installé après commit e986fd7 dans C:/Users/frant/Documents/KiCad/10.0/3rdparty/plugins/passerelle_fusion. Huit fichiers comparés par SHA256 avec le paquet assemblé ; Refresh Plugins effectué, action retour vérifiée dans le dialogue. ZIP output/plugin_kicad/passerelle_fusion.zip ; manifeste installation.json et preuves d’interface dans ce dossier. Retour réel et DRC dans output/jonctions_cube_pcb1_final. Copie générée par le plugin : output/plugin_ui_final/fusion_2351aa7af629/resultat. Carte utilisateur KiCad toujours ouverte, modifiée (*), non enregistrée par la passerelle.

Limites : retour 4/6 couches seulement préparé/testé hors Fusion ; validation réelle limitée à cette carte 2 couches. Vias traversants exclusivement. Arcs/zones non pris en charge dans le retour. Règles personnalisées KiCad non vides refusées ; 54 paramètres Fusion non transférés sur cet exemple et majorations conservatrices détaillées dans le rapport. Largeur effective Fusion utilisée comme largeur de routage, pas de préférence supplémentaire inventée. KRT doit utiliser les classes avec les réglages indiqués dans la notice. Compatibilité annoncée uniquement KiCad 10.
