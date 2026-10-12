# Passerelle — 12 octobre 2026

## Autorisations et périmètre

Extraits utilisateur visibles, pas un export intégral :

> Que des vias traversants, car le reste coute trop cher. synthetise tous ce que tu dois faire pour la passerelle

Après la synthèse transfert des règles, retour pistes/vias et PCB 2/4/6 couches :

> go

Après signalement de la connexion Fusion indisponible :

> vas y pour fusion

Le développement proposé est autorisé. L'import manuel dans KiCad et le routage
visuel avec KRT restent le parcours retenu. Pas de publication distante.

## Réalisations et preuves

- Transfert BRD → copie KiCad, endpoint `/api/rules`, formulaire et téléchargements.
- Bijection des 51 nets par contacts, quatre classes, conversion des unités,
  minima effectifs, vias et anneaux, cuivre–bord et distance entre perçages.
- Majoration des clearances hétérogènes documentée ; paramètres non transférés
  inventoriés ; règles personnalisées existantes refusées plutôt qu'écrasées.
- Contrôles 2/4/6 couches, vias traversants seulement. Retour 4/6 couches limité
  à la préparation tant que Fusion n'a pas validé ses couches internes.
- Quatorze tests réussis (dont sept HTTP et deux empilements synthétiques).
- Lecture des 51 × 4 paramètres validée avec KiCad 10.0.7 et KRT 0.23.0.
- `output/regles_cube_pcb1/` contient la copie et les preuves de lecture/DRC.
  PCB identique octet pour octet à la source. 185 violations DRC / 31 éléments
  non connectés, contre 195 / 31 avant. 22 erreurs de largeur nouvellement
  contrôlées par les règles de classe, 14 clearances contre 46 avant.

## Diagnostic Fusion en cours

Connexion du connecteur initialement refusée, puis rétablie après intervention
utilisateur. Fusion ouvert sur Untitled, pas sur la carte originale. Tentative
d'ouverture de la copie via Ctrl+O ; échec d'activation de fenêtre par Computer
Use. Demande à l'utilisateur de fermer le dialogue et ouvrir la copie
`output/diagnostic_via/diagnostic_via.brd`. Le test d'un via, déjà committé dans
0f22524 et vérifié inchangé, n'a pas encore été exécuté à ce stade.

Ne pas présenter les couches comme cause prouvée de l'absence de vias.
Le générateur VIA n'a pas été corrigé sur cette hypothèse.

## 12 octobre 2026 — Mise en service et contrôle de l’interface

Serveur local mis en service après commit sur la révision b6eff20 (PID 20992, http://127.0.0.1:8765). Contrôle navigateur réalisé avec les trois sources cube_pcb1 : formulaire accepté, 4 classes et 51 nets affichés, BIG_POWER 0,8 mm et POWER 0,5 mm, liens des cinq fichiers et du ZIP présents. Capture locale : .local/verification-interface-regles.png. Les 54 paramètres Fusion non transférés sont signalés ; les clearances hétérogènes sont majorées, pas reproduites exactement.

Le diagnostic des vias n’a toujours pas été exécuté dans Fusion : dialogue d’ouverture bloquant et dernière fenêtre intitulée Untitled. L’ouverture manuelle de output/diagnostic_via/diagnostic_via.brd a été demandée. Ne pas confondre le transfert des règles vérifié avec une correction du retour des 117 vias. Aucun changement spéculatif de leur étendue ni sauvegarde du PCB original.

## 12 octobre 2026 — Essais réels Fusion après ouverture de la copie

Après confirmation utilisateur « ok », la copie diagnostic_via a été vérifiée active. ULP minimal inchangé depuis 0f22524 : 0 puis 1 via DRIVE_IRQ, (64,0989 ; 27,2036), diamètre 0,6, perçage 0,3, étendue 1-16. Le lanceur complet inchangé depuis 0051803 a ensuite créé 117/117 vias. Comparaison exhaustive nets/positions/diamètres/perçages/étendues concordante. L’API de cette copie rapporte Top=1 et Bottom=16. L’absence historique de vias n’est pas reproduite, sa cause reste indéterminée ; aucune correction arbitraire des numéros de couches.

Export de contrôle retour_complet.brd : 599 segments pour 606 en entrée. Couverture des axes vérifiée dans les deux sens, par net/couche/largeur, tolérance 0,000002 mm : aucun manque ou ajout. L’écart de compte provient des fusions de segments colinéaires. Éléments, contacts et objets plain inchangés. Preuves dans output/diagnostic_via : comparaison_vias.json, verification_retour.json, rapports ULP et export BRD.

DRC Fusion explicitement exécuté, checked=true : 196 erreurs, dont 143 Air Wire, 24 Copper Width, 8 Copper Clearance, 14 Board Outline Clearance et 7 Drill Clearance. La géométrie retrouvée ne suffit donc pas à valider la connectivité. Cas établi DRIVE_IRQ : centre via (132,8989 ; 30,0036), rayon 0,3 mm ; piste Top commençant en (132,9989 ; 30,0036), soit 0,1 mm du centre mais dans le cuivre. Ajout diagnostique d’une ligne de largeur 0,2 mm entre ces points, entièrement contenue dans le disque cuivre : DRC 195 erreurs dont 142 Air Wire, autres catégories inchangées. Cela prouve une connexion par recouvrement non reconnue dans ce cas, pas la cause de tous les chevelus. Source Autodesk : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-S.htm (connexion au centre) et ECD-CLI-L.htm (LINE avec nom de signal sans contrôles automatiques).

Le test test_connexion_centre.scr a d’abord été interrompu par « Unknown layer: Top » ; l’interface nomme cette couche ct Top, malgré l’API/ULP Top. La version committée be77566 emploie 1, déjà validé par le script complet, et réussit. Ceci limite aussi la confiance dans les noms de couches internes : retour 4/6 reste préparation seulement.

Aucun document Fusion sauvegardé ; copie active laissée modifiée avec les 117 vias et la liaison diagnostique supplémentaire. Export distinct apres_connexion_centre.brd conservé. Aucun générateur de connexion automatique ajouté : une normalisation des jonctions pistes/pads/vias, sans cuivre supplémentaire hors cuivre existant, reste à concevoir et à tester avant validation électrique du retour. Notice web et README des livrables actualisés ; 14 tests réussis. L’ancien échec 0/117 reste un fait historique, plus le résultat courant.

Déploiement de la notice : commit 54b5370 créé, 14 tests passés. Le redémarrage du serveur a été refusé par le contrôle automatique (« blocked by policy », sans motif détaillé) avant exécution. Ne pas considérer cette révision comme déployée : processus précédent b6eff20 conservé ; les fichiers statiques sur disque peuvent refléter la notice récente. Aucun contournement tenté.
