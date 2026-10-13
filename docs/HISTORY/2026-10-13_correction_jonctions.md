# 13 octobre 2026 — Correction des jonctions, candidat non déployé

## Demande et autorisation

Dans le chat de comparaison ODB++, l'utilisateur demande de corriger le point 4 (sept Air Wire), confirme que les raccords locaux ne sont pas soumis à l'orthogonalité/45 degrés, puis répond « go ». Accord pour le traitement des jonctions dans le cuivre existant et la validation sur copie. La proposition acceptée prévoit de présenter séparément tout ajout hors cuivre. Les corrections NPTH/messages sont traitées dans un autre travail ; ne pas les attribuer à cette correction.

## Cause et modification

Le traitement précédent reposait sur des disques inscrits : il sous-estimait les pads redimensionnés par les anneaux et les coins des pads rectangulaires. Un cuivre physiquement continu peut donc rester sans sommets explicitement raccordés dans Fusion. Le candidat utilise les formes réelles source/cible et leur intersection par couche, avec un contrôle de containment des capsules de pistes. Il essaie aussi une arrivée décalée le long de la piste lorsque la projection la plus proche ne convient pas. Aucune restriction d'angle ; positions, nets et pistes source conservés. Les raccords nouveaux respectent le minimum du net. Un audit des contacts pad/via-piste et pad/via-pad/via refuse de produire l'ULP si un contact attendu reste non résolu. Cette recherche locale n'est pas une preuve exhaustive qu'aucun autre chemin ne serait possible.

Un contrôle ULP des tailles/formes/angles effectifs des pads est généré avant les commandes de modification ; noms des couches utilisés pour lire leurs numéros courants. Compilation de ces nouveaux contrôles encore à valider dans Fusion. Nouvelle dépendance : Shapely 2, présent dans le Python KiCad testé (2.2.0). Pas d'installation automatique de dépendance.

## Résultat géométrique sur l'instantané exact

Source KiCad : fusion_931a9ee8676a/sources/carte.kicad_pcb sous Downloads/work_catspower/kicad_pcb1/automatisation_b3f7936cdd02/fusion_2425f3237c92/resultat.
SHA256 KiCad b6e397f320184a770f83ee10159ae34f4ed58163dd8088ce35d2fa8f971a57fc.
BRD frais archivé : autodesk/output/diagnostic_odb_20261013/apres_reglage_actif.brd.
SHA256 BRD dc1c3406976a0c4667961add356a25e57c5e2ef04c1458d2416fba966bb48d5b.

Cinq des sept contacts ont une liaison prouvée contenue dans le cuivre commun : MEAS_CAN1, PWM_FAN-, N$20, et les deux MEAS_GND_FILT. Pour le second MEAS_GND_FILT Bottom, arriver à (132,200707 ; 39,599293) au lieu de l'extrémité (132,2 ; 39,6) résout le petit débordement initial. Deux contacts restent bloquants. Aucune prétention à un DRC Fusion final réussi.

## Deux propositions locales non appliquées

Toutes les coordonnées sont en mm, Top, largeur 0,60 mm.

| Net | Départ | Arrivée | Longueur | Clearance au net voisin calculée |
| --- | --- | --- | --- | --- |
| +24V | (46,99 ; 60,1726), C1.2 | (46,99 ; 60,2) | 0,0274 | 0,36924, CTCT_CHARGE1 |
| N$19 | (20,8 ; 47,8), via | (20,7 ; 47,8) | 0,1000 | 0,38995, N$15 |

Calcul sur l'union complète des pads/vias/pistes de l'instantané, sans nouveau DRC : +24V ajouterait environ 0,00461948 mm² hors cuivre source et cible ; N$19 environ 0,000139497 mm² hors cuivre KiCad, mais aucun ajout significatif hors cuivre Fusion actuel (via élargi par anneau). Ces distances dépassent le minimum cuivre de 0,20 mm de l'instantané. Accord distinct nécessaire avant d'autoriser ces extensions ; aucune baisse de largeur envisagée. Les données récentes affichées en direct ont évolué : revalider sur un export frais avant toute application.

## Vérification et limites

68 tests passent sous D:/kicad/bin/python.exe, suite complète. Les cinq cas résolus, les deux refus, les nets/couches différents, l'absence de contact, la largeur minimale et les contrôles de sortie sont couverts. Le fixture historique avait deux contacts +24V nécessitant auparavant des raccords de 0,418 mm pour un minimum 0,8 mm : il est désormais explicitement testé comme refus. Les tests positifs ZIP/zones/couches emploient une variante temporaire déjà raccordée dans la source ; l'archive est intacte et cette variante n'est pas déclarée conforme au DRC.

Génération réelle : deux contacts bloquants, diagnostic_jonctions.json produit, aucun ULP utilisable généré. Rapports locaux dans script_krt_fusion/.local/jonctions_20261013/diagnostic_v2, propositions.json et tests_final.log.

Validation sur copie Fusion non effectuée : Translator.Open a refusé le BRD local (« Opening of local files is not supported! ») ; tentative via File/Open puis contrôle Windows interrompue par « failed to activate captured window », répétée après rafraîchissement. Aucun ULP/SCR exécuté, aucun document Fusion sauvegardé ou modifié par cette correction. La boîte d'ouverture peut être restée affichée. Aucun déploiement du candidat dans le plugin installé par ce chat. Le candidat reste soumis à validation ULP et DRC sur copie après résolution des deux cas.


## Second go — deux raccords autorisés et préparés

L'utilisateur autorise explicitement les deux raccords proposés. Réalisation : copie KiCad output/jonctions_autorisees_20261013/carte_jonctions.kicad_pcb, exactement deux segments ajoutés (+24V, longueur 0,0274 mm ; N$19, 0,1000 mm ; largeur 0,60 mm, Top). Tous les autres nœuds source et les 576 segments initiaux sont inchangés, SHA256 de la source inchangé. Lecture pcbnew et comparaison structurelle réussies. Retour complet généré : 781 segments, 116 vias, une zone, zéro contact non résolu détecté ; vérificateur réussi pour Bottom 16 et 304. Aucun changement supplémentaire du générateur depuis caa562d ; les deux ajouts sont portés par la copie de cette carte, pas par une autorisation globale d'extension de cuivre dans le plugin.

Limite persistante : validation dans Fusion non exécutée. Lecture MCP sans réponse, activation Windows refusée deux fois après sélection fraîche de la fenêtre ; export par compagnon tenté avec délai de 15 secondes. Ne pas fermer/redémarrer Fusion automatiquement : documents utilisateur non sauvegardés. Aucun ULP/SCR exécuté, aucun déploiement du plugin, aucune modification du PCB actif. Préparation terminée ; compilation ULP et DRC sur copie nécessitent de rétablir l'accès à Fusion. Livrables et notice dans output/jonctions_autorisees_20261013 du dépôt script_krt_fusion.

### Reprise après « ok » — accès rétabli, boîte Ouvrir non pilotable

MCP et export natif par le compagnon répondent à nouveau. Export frais fusion_reprise.brd, SHA256 4236abce99e6568e06ef1a081472211c5519ff8e5b35675d322f0195a058263c. Comparaison avec l'instantané précédent : éléments, bibliothèques, règles, classes, objets plain, vias et polygone identiques ; aucune piste cuivre ajoutée/supprimée. Seuls des fils airwire GND layer 19 sont ajoutés par recalcul. L'ouverture File/Open fonctionne, mais l'action suivante dans la boîte modale échoue avec « failed to activate captured window ». Cette boîte n'est pas exposée séparément dans list_windows ni dans l'arbre accessible de la fenêtre principale. Le blocage est donc l'automatisation de cette boîte, pas une preuve de panne générale de Fusion. Aucun script appliqué. Demander l'ouverture manuelle de l'export frais comme copie indépendante, puis reprendre les contrôles par API sur cette copie.


### Validation effective sur copie — 13 octobre 2026

Après ouverture manuelle, la copie locale fusion_reprise est active (creationId 6cf9532c-e1ea-4dda-b788-a79c8f3d9600), non sauvegardée. Les quatre documents originaux restent ouverts. Nouveau contrôle ULP --validate : compilation réussie, fichier jonctions_pistes_vias.validation.txt créé vide. ULP identique au commit 27798d6, vérifié avant exécution. Commande CLI Electron.run : citer l'intégralité de la commande EAGLE ; DRC; avec point-virgule dans cette citation exécute le contrôle, tandis que DRC seul ouvre les règles. Le premier appel RUN non enveloppé a été refusé sans application. Le mode de sélection actif peut nécessiter Escape avant un appel MCP d'écriture ; ce refus n'est pas une erreur de compilation ULP.

DRC de référence explicitement exécuté sur copie, checked=true : 7 Air Wire, 15 Copper Clearance actives, 11 Board Outline Clearance actives, 33 avertissements Wire Stub ; 15 erreurs approuvées (7 Drill Clearance, 7 Board Outline Clearance, 1 Copper Width). Application du RUN --apply committé sur cette copie uniquement, puis nouveau DRC checked=true : zéro Air Wire, mêmes nombres d'erreurs de clearance actives et approuvées, 39 Wire Stub. Donc sept chevelus corrigés et pas d'augmentation du nombre d'erreurs de clearance ; six avertissements Wire Stub supplémentaires restent à examiner. Ne pas annoncer absence totale de nouveaux avertissements ou conformité globale du PCB.

Relecture de fusion_apres_validation.brd : 759 segments après regroupement Fusion pour 781 commandes ; 80 groupes net/couche/largeur, distance de Hausdorff maximale 7,1054e-15 mm par rapport aux unions attendues. 116 vias mêmes positions/diamètres/trous/formes/étendues. Éléments, bibliothèques, règles, classes et plain identiques avant/après. Export après application SHA256 882da87984a098b3c7baf94300132f9959df477dd630cce0d15cfb937ce10499. Preuves : drc_avant_apres.json, drc_final_detail.json, verification_fusion.json dans output/jonctions_autorisees_20261013 du dépôt script_krt_fusion.

La copie Fusion reste ouverte, corrigée et non sauvegardée dans le cloud ; l'export BRD corrigé est conservé. Aucun RUN sur l'original et aucune installation du nouveau plugin dans cette étape. Les deux ajouts exceptionnels sont dans la copie KiCad de cette carte ; la généralisation à d'autres dépassements de cuivre n'est pas autorisée automatiquement.
