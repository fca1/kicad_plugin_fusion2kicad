# Contexte du projet

La règle HTST est remplacée par une détection géométrique des contours sur les deux faces. Voir [la validation des courtyards et du repère de broche 1](HISTORY/2026-12-10_courtyards_generaux.md).

Import Fusion vers KiCad du connecteur HTST sur Top et Bottom : [règle du courtyard et validation KRT](HISTORY/2026-12-10_import_courtyard_htst.md).

Le 10 décembre 2026, R124 a été installé dans KiCad 10.0, KiCad 10.99 et Fusion pour le retour des références et valeurs. Voir [le relevé du déploiement](HISTORY/2026-12-10_deploiement_labels_r124.md).

Mise à jour : 11 octobre 2026.

## Objet et exigences

Créer une passerelle locale depuis un PCB routé par KiCad Routing Tools vers
le PCB Fusion d'origine. L'utilisateur conserve son schéma et souhaite retrouver
les pistes et vias, sans changer les composants, leurs pads ou leur placement.
KiCad Routing Tools est le moteur utilisé ; Freerouting n'est pas le moteur
retenu. Aucun aller-retour DSN natif dans Fusion n'a été établi.

Le projet a été créé dans le contexte Autodesk puis isolé sous le nom demandé
`script_krt_fusion`. L'utilisateur a demandé l'application de la compétence
`epi-git` pour sa mémoire durable. Les fichiers du dépôt Autodesk restent en place.

## Architecture constatée

- `tools/kicad_routage_vers_fusion.py` analyse le format texte KiCad 10 à nets
  nommés et le BRD XML EAGLE ; compare composants et contacts ; calcule le repère ;
  génère un ULP et des données d'audit.
- L'ULP vérifie la cible puis génère/exécute les commandes `RIPUP`, `LINE`,
  `VIA` et `RATSNEST`, avec les constantes de couches de Fusion.
- `tools/verifier_script_routage.py` relit le corps `printf` du livrable ULP,
  reconstitue les commandes et compare leurs géométries à KiCad.
- `inputs/cube_pcb1/` contient les copies du BRD et du KiCad fournis pour ce cas.

## Cas cube_pcb1

88 composants, 288 pads comparés ; quatre trous NPTH Ø2 mm concordants.
Transformation : X Fusion = X KiCad − 38,5011 mm ; Y Fusion = 136,0036 − Y KiCad.
Aucun miroir de carte supplémentaire. La notation `~{CMD_RESET}` est associée
à `!CMD_RESET` grâce à la bijection des contacts, sans renommer le net Fusion.

Original : 112 segments cuivre, un via et 84 airwires. Résultat à importer :
606 segments, 117 vias, 47 nets. Le routage de ces nets est remplacé en totalité.
Les options KiCad `capping`/`filling` de deux vias ne sont pas transférées.

## Périmètre et limites

Convertisseur initial spécialisé : carte double face, segments droits, vias
traversants ; les cas non pris en charge sont refusés. Pas de zone/arc dans le
fichier reçu. Pas de modification fonctionnelle du code lors de l'isolement Git.
Le résultat n'est pas encore validé par compilation/exécution ULP ni par DRC Fusion.

Sources : [SOURCES.md](SOURCES.md). État réel : [STATUS.md](STATUS.md).
Décisions : [DECISIONS.md](DECISIONS.md).

## Évolution : interface locale et diagnostic des vias

`server.py` et `web/` fournissent une interface française sur 127.0.0.1:8765 :
choix des deux fichiers, options, conversion, relecture et téléchargement ZIP.
Les données restent dans `.local/jobs/`. Six tests HTTP réels couvrent génération,
options et refus. L'essai utilisateur a révélé l'absence de tous les vias :
les mentions précédentes d'absence d'essai sont dépassées. La cause exacte
reste ouverte ; voir DIAGNOSTIC_VIAS.md et la copie de test préparée.

## 11 octobre 2026 — Faisabilité BRD vers routage CLI depuis le serveur

Demande : déposer le BRD Fusion avec classes/règles dans le serveur web et lancer KiCad Routing Tools sans ouvrir KiCad ni effectuer d'import manuel.
Étude documentaire et lecture du serveur réalisées ; aucune modification de code, installation, conversion ou exécution du routeur.
La documentation KiCad 10 confirme `kicad-cli pcb import --format eagle -o carte.kicad_pcb carte.brd`. KRT documente `python py_router/route.py entree.kicad_pcb sortie.kicad_pcb`. La conversion reste nécessaire mais peut être automatique et sans interface graphique ; conserver les outils KiCad côté serveur pour import et DRC.
Architecture proposée, non réalisée : BRD → import CLI → traduction/contrôle des classes et règles dans .kicad_pro/.kicad_dru ou paramètres KRT → routage CLI → DRC/connectivité → retour Fusion. La fidélité des règles après import reste à tester. KRT documente une politique par défaut permettant des réductions de dimensions ; étudier --escalation off et --strict-sizes et refuser les règles non représentables plutôt que les ignorer.
Copie existante script_krt_fusion/inputs/cube_pcb1/original.brd : BIG_POWER width=0.8, POWER width=0.5 ; default et FSIGNAL width=0 (héritage à résoudre). Il ne s'agit pas d'une validation du dernier BRD utilisateur.
Serveur actuel : exige BRD + KiCad déjà routé, sous-processus de conversion limité à 60 s ; orchestration de routage à développer. Défaut connu de retour vias (0/117) toujours ouvert, non corrigé par cette étude.
Sources consultées : https://docs.kicad.org/10.0/en/cli/cli.html#pcb-import ; https://github.com/drandyhaas/KiCadRoutingTools ; https://github.com/drandyhaas/KiCadRoutingTools/blob/main/docs/configuration.md . Versions installées et fonctionnement local de ces commandes non vérifiés.
La question de faisabilité ne constitue pas un accord préalable pour modifier le code selon AGENTS.md.

## 11 octobre 2026 — Précision utilisateur sur les règles Fusion/KRT

L'utilisateur précise avoir réglé les valeurs une à une dans la boîte de dialogue KiCad Routing Tools, car les règles et dimensions venant de Fusion n'avaient pas été importées lors de son essai. Le routage obtenu ne démontre donc pas un transfert automatique des règles. La présence de BIG_POWER width=0.8 et POWER width=0.5 dans le BRD archivé est une observation distincte ; elle ne prouve pas leur reprise par KiCad/KRT. Étape exacte de perte (import, sauvegarde du projet, lecture KRT) non diagnostiquée.
Exigence pour l'évolution envisagée : extraire les classes, affectations de nets et règles du BRD Fusion, résoudre les valeurs héritées, puis les transmettre explicitement au routeur et contrôler les valeurs effectivement utilisées, pour supprimer la ressaisie manuelle. Refuser ou signaler les règles non traduisibles. Aucun code modifié ni nouvelle conversion réalisée ; aucune autorisation de développement déduite de cette précision.

## 11 octobre 2026 — Priorité recentrée : passerelle de règles Fusion vers KiCad

L'utilisateur accepte l'import manuel dans KiCad et souhaite conserver le suivi visuel dans KRT. La priorité est d'éviter la ressaisie des règles ; l'automatisation du routage et le CLI ne sont plus l'objectif de cette évolution.
Lecture des deux projets disponibles dans Downloads/cube_pcb1 (racine et sous-dossier cube_pcb1) : classes Default, BIG_POWER, FSIGNAL, POWER présentes, 16 affectations explicites. BIG_POWER et POWER track_width=1.4 mm dans les deux .kicad_pro, contre 0.8/0.5 dans le BRD archivé ; bord cuivre min_copper_edge_clearance=0.2 contre mdCopperDimension=0.3 mm. Minimum piste=0.1524 et perçage=0.3 concordants. Les fichiers ont déjà été travaillés : écarts confirmés, origine exacte/importeur non établie.
BRD : 8 nets BIG_POWER, 4 POWER, 4 FSIGNAL, 35 sans classe explicite ; msWidth=6mil, msDrill=0.3mm. Distinguer minimum de fabrication et largeur de routage choisie ; les valeurs nulles de classe ne doivent pas être écrites comme dimensions nulles. Clearances différenciées par type d'objet et calcul des anneaux de vias nécessitent une traduction sémantique.
Installations trouvées : KRT standard VERSION 0.23.0 et copie KRT dans kicadkrtgloss VERSION 0.22.0 sous Documents/KiCad/10.0/3rdparty/plugins. Plugin réellement utilisé dans l'essai non établi.
Proposition à autoriser : fonction de transfert des règles dans script_krt_fusion, prenant BRD source + PCB/projet KiCad importé, produisant une copie du projet avec .kicad_pro complété et .kicad_dru si nécessaire, ainsi qu'un rapport Fusion → KiCad et des règles non traduites. Vérifier ensuite les valeurs affichées et utilisées par le plugin choisi. Ne pas écraser les valeurs existantes sans rapport des écarts ni modifier la géométrie. Aucune création/modification de code, test, configuration KiCad ou CAO à ce stade.
Source KRT consultée : https://github.com/drandyhaas/KiCadRoutingTools/blob/main/docs/configuration.md . Les capacités documentées de la branche courante ne prouvent pas celles des versions locales.

## 12 octobre 2026 — Explication VIA et couches

Question utilisateur : pourquoi les couches interviennent alors que l'ULP demande un VIA ? Relecture : l'ULP génère un SCR ; une commande réelle est VIA 'DRIVE_IRQ' 0.6 ROUND 1-16 (64.0989 27.2036), précédée de CHANGE DRILL 0.3. 1-16 désigne l'étendue du via entre couches cuivre, pas une couche de dessin. Le paramètre layers est facultatif dans la syntaxe officielle ; l'omettre est une variante de diagnostic à envisager, pas une correction validée (il faut contrôler l'étendue créée).
La cause des 0/117 vias reste indéterminée. Incohérences anciennes/nouvelles numérotations constituent une hypothèse, pas la preuve d'un échec de 1-16 ici ; une interruption avant VIA reste possible. Test unitaire sur copie déjà préparé, toujours sans résultat d'exécution disponible dans cette conversation. Aucun code ou PCB modifié.
Sources relues : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-V.htm ; https://forums.autodesk.com/t5/fusion-electronics-forum/bug-via-commands-broken-with-new-internal-layer-counts/m-p/14262315/highlight/true . Le signalement porte notamment sur 1-304 et ne démontre pas la cause du cas présent.

## 12 octobre 2026 — Périmètre multicouche et vias

Précision utilisateur : les PCB peuvent avoir 4 ou 6 couches ; aucun via enterré dans leur cas d'usage. Ne plus limiter le besoin métier aux PCB double face. L'exclusion des vias borgnes n'a pas été explicitement confirmée : ne pas la déduire de l'absence de vias enterrés. Si tous les vias sont traversants, leur étendue doit relier les deux faces externes, indépendamment du nombre de couches internes ; cela reste à confirmer pour les vias borgnes.
Le convertisseur actuel reste limité à deux couches : cette précision n'est pas une réalisation du support 4/6 couches ni une autorisation de modifier le code. Le diagnostic de l'échec des vias demeure ouvert ; omettre l'étendue de VIA n'est pas encore une correction validée. Aucun code ou fichier CAO modifié.

## 12 octobre 2026 — Synthèse du périmètre de la passerelle

Confirmation utilisateur : uniquement des vias traversants, les autres technologies étant trop coûteuses. PCB 2, 4 ou 6 couches ; aucun via borgne ou enterré. Demande présente : synthétiser le travail restant, pas développer.
Travaux à réaliser : (1) établir la cause des vias absents par le test minimal sur copie déjà préparé, puis corriger sur preuve et contrôler nets, positions, diamètres, perçages et liaison des deux faces externes ; (2) étendre le convertisseur retour, actuellement double face, aux empilements 4/6 couches avec correspondance explicite des couches cuivre et sans déduire leurs identifiants du nombre de couches ; (3) développer le transfert BRD Fusion → règles du projet KiCad, classes et affectations de nets, largeurs de routage/minima, clearances, vias traversants/anneaux et contraintes cuivre-bord/perçages, avec résolution des unités/héritages et rapport des règles non transposables ; (4) intégrer le transfert de règles au serveur local existant en produisant des copies et un comparatif ; (5) vérifier la reprise effective par le plugin KRT utilisé, puis le retour et le DRC/connectivité sur cas représentatifs 2/4/6 couches.
Flux cible : import géométrique manuel dans KiCad accepté → complément des règles par la passerelle → routage visuel KRT → retour pistes/vias vers Fusion par ULP/SCR. Automatisation CLI/import/routage non prioritaire. Schéma, composants, pads, placements et nets logiques conservés. La gestion des arcs/zones reste une limite existante à expliciter, sans extension automatique du périmètre ; les objets non pris en charge doivent être signalés/refusés.
État : serveur et génération du retour existants ; retour non validé (0/117 vias dans l'essai), transfert des règles et support 4/6 couches non réalisés. Autorisation explicite de développement de ces évolutions non reçue dans cette conversation. Avant déploiement, commit et vérification de la révision requis. Documentation seule actualisée.

## 12 octobre 2026 — Développement autorisé et réalisé

Le « go » utilisateur autorise la synthèse de développement précédente ; « vas y pour fusion » confirme la poursuite du diagnostic dans Fusion sur copie. Transfert des règles ajouté au serveur (/api/rules), copie KiCad et rapport avant/après, appariement par contacts et refus de règles personnalisées en conflit. Contrôles d'empilement 2/4/6 couches ; retour 4/6 limité à la préparation jusqu'à validation réelle. Vias traversants exclusivement. Générateur VIA inchangé, cause de l'échec encore non établie.
14 tests réussis. Lecture KiCad 10.0.7 et KRT 0.23.0 : 51 nets × 4 valeurs concordantes. Livrable output/regles_cube_pcb1 ; DRC 185 violations/31 non-connectés (avant 195/31), géométrie identique. Aucun nouveau routage effectué. Détails, limites et autorisations : docs/HISTORY/2026-10-12_passerelle.md et README.md. Mise en service après commit à effectuer. Diagnostic Fusion : connexion rétablie mais dialogue d'ouverture bloquant, ouverture de la copie demandée à l'utilisateur.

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


## 12 octobre 2026 — Plugin et connexions corrigées

Le flux principal est maintenant le plugin natif KiCad 10, sans serveur. Il capture la carte ouverte et produit une copie des règles ou un ULP/SCR de retour. Installation e986fd7 vérifiée ; dialogue des deux actions testé. Sur cube_pcb1, correction des chevelus de 143 à 31 GND (31 déjà dans KiCad), 117 vias exacts, conservation des composants/contacts et couverture des pistes vérifiée. DRC non vierge : 29 largeurs, 8 clearances, 14 bords, 7 perçages et 28 Wire Stub. Retour 4/6 couches non validé réellement. Détails et preuves : docs/HISTORY/2026-10-12_plugin_connexions.md.


## 12 octobre 2026 — Bouton dans la barre supérieure

Demande utilisateur : afficher le plugin dans la barre supérieure et préciser son logo. Cause confirmée : show_toolbar_button=False et aucun icon_file_name dans ActionPlugin. Activation du bouton et icône propre à la passerelle : deux flèches bleue et orange, fond transparent, PNG 32 px avec source SVG. Paquet mis à jour ; installation après commit prévue.

Déployé après commit 36d3d92 ; 10 fichiers installés comparés par SHA256. GetShowToolbarButton=True et icône PNG valide contrôlés. Le rechargement de la fenêtre KiCad ouverte n’a pas pu être confirmé : les actions UI n’ouvrent pas le menu Tools dans cette session. Demander Refresh Plugins ou redémarrage ; ne pas prétendre que le bouton est déjà visible à l’écran.

## 12 octobre 2026 — Proposition de logo avec symboles Fusion et KiCad

L'utilisateur juge les flèches seules insuffisantes pour identifier le plugin et fournit deux captures : F blanc sur orange (Fusion), Ki blanc sur bleu (KiCad). Proposition visuelle générée à partir de ces références : deux badges disposés en diagonale, reliés par des flèches d'échange. Fichier : C:/Users/frant/.codex/generated_images/01a12b8b-b617-7693-87d8-55fb03e971f0/exec-d5c34300-3d35-4ac5-b8ea-ddb756c2c27f.png. Une première génération sans références, affichée tardivement, n'est pas la proposition retenue. Proposition seulement : aucun remplacement de l'icône installée, aucune validation utilisateur reçue. Vérification de lisibilité à 32 px à effectuer lors de l'intégration.


## 12 octobre 2026 — Confirmation d’application dans l’ULP

Demande utilisateur et accord « go » : remplacer l’arrêt après génération par une proposition explicite d’application. Cause confirmée dans le code installé et le livrable utilisateur : service.py impose --prepare-only ; le lanceur affiche « Script genere sans application » puis exit(0). Aucun échec de génération observé.

Ajout de --confirm-apply, exclusif de --prepare-only. Pour 2 couches, après tous les contrôles et la création du SCR, l’ULP propose « Appliquer les pistes et vias » ou « Conserver sans appliquer ». Fermer, Échap et Entrée ne modifient pas la carte. Le premier bouton appelle la commande SCRIPT existante. Le mode historique préparation seule est conservé ; 4/6 couches restent préparation seule. Notice plugin mise à jour. Les 21 tests passent avec D:/kicad/bin/python.exe, dont intégration des deux opérations, contrôle du dialogue généré, ordre des vérifications et sources inchangées. Compilation/exécution du nouveau dialogue dans Fusion non vérifiée à ce stade ; aucune application au PCB par l’agent.

Référence de syntaxe : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-DIALOGS-REF.htm (dlgMessageBox, index 0, bouton par défaut et annulation).

Suivi distinct : le logo proposé a été accepté et la publication publique GitHub du code sans cartes ni rapports privés a été autorisée. Ces deux demandes restent à terminer ; aucune publication confirmée à ce stade.


Déploiement terminé : commit 4ae9cdfd1727612d28b1847d1795b7fec96d49bb, paquet output/plugin_confirmation_4ae9cdf ; 10 fichiers installés dans le plugin KiCad et comparés par SHA256. Rechargement de l’interface non effectué. Nouveau livrable généré à partir des instantanés du dernier essai utilisateur : C:/Users/frant/Downloads/cube_pcb1/cube_pcb1_output/fusion_76a347603098/resultat_confirmation/carte_fusion_pistes_vias.ulp. Relecture géométrique réussie ; ancien résultat conservé. Aucun lancement dans Fusion, aucune carte modifiée.

## 12 octobre 2026 — Clarification de l’erreur KRT rappelée

L’utilisateur parlait de la variable `_per_net_via` utilisée avant initialisation
dans `py_router/route.py`, et non des vias absents après import Fusion. Référence
retrouvée : chat « Diagnostic bug KiCad », id 6acb97bd-0cf0-83eb-860d-99c8286dbdf5,
message assistant du 11 octobre consulté via read_thread. Le message historique
proposait l’initialisation `_per_net, _per_layer, _per_net_via = {}, {}, {}` avant
la lecture conditionnelle du projet, ou le renseignement explicite de Via Size
et Via Drill comme contournement. Il s’agit du rappel d’un diagnostic antérieur ;
aucune nouvelle vérification du code KRT ni correction effectuée dans ce tour.


## 12 octobre 2026 — Commande à copier et diagnostic des couches Fusion V2

Demande utilisateur : revenir à SCRIPT manuel avec ligne affichée et bouton presse-papiers. Réalisé : champ dédié après préparation du retour, bouton « Copier la commande SCRIPT », mode --prepare-only. L’ULP doit être lancé d’abord pour produire le SCR. Le clic copie uniquement sur demande, les échecs et nouvelles préparations effacent l’ancienne commande.

Cause du nouvel échec établie AVANT correction : carte active cube_pcb1, UI c16 Route16 distinct de cb Bottom ; diagnostic lecture seule exécuté après commit a6c2078 : constante LAYER_BOTTOM=16 mais UL_LAYER Bottom=304. Le fichier de la carte exposé par B.name contient designrules V2_ExtendedLayers, layerSetup=(1*64), couche Bottom 304 et viadef « Thru 1:64 ». Le générateur utilisait la constante 16 pour les pistes et pour VIA, conduisant à Route16 et à une étendue refusée. Tests de syntaxe sans coordonnées, committés avant exécution : ct-cb, 1-48 et 1-304 refusés ; LAYER cb puis VIA 1-64 acceptés. Aucun via placé et aucune carte sauvegardée pendant ces essais.

Correction : détection de Bottom dans les couches de la cible à l’exécution ULP. Variante historique 16 conservée. Variante 304 : commandes de couches ct/cb/cp/cv, VIA 1-64. Refus d’une couche Bottom absente, ambiguë ou de numérotation inconnue avant génération du SCR. Les tests relisent les deux variantes ; 21 tests réussis avec Python KiCad 10. Les pistes déjà importées par l’ancien script sur Route16 nécessitent de réappliquer le retour complet corrigé (les nets concernés sont reroutés par le script), puis DRC. Ne pas considérer la carte actuellement ouverte comme réparée.

Références consultées : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-L.htm et ECD-CLI-V.htm. Les essais locaux priment sur les anciennes indications de numérotation. Validation complète par placement et DRC encore à faire ; le retour 4/6 reste préparation seulement.


Déploiement : commit 162ca4284614014326e27192b3960c3c2c9305c5, paquet output/plugin_couches_v2_162ca42. Dix fichiers installés et comparés par SHA256. Nouveau livrable préparé depuis le dernier instantané connu dans Downloads/cube_pcb1/cube_pcb1_output/fusion_76a347603098/resultat_couches_v2. Le RUN de validation a été saisi dans Fusion, mais son exécution a été interrompue par une interaction utilisateur et la minimisation de la fenêtre. Aucun SCR de ce nouveau dossier constaté ; compilation ULP finale et application complète restent non vérifiées. Ne pas confondre les essais de syntaxe sans coordonnées réussis avec une validation géométrique réelle. Rechargement KiCad requis pour l’IHM mise à jour.


## 12 octobre 2026 — Vérification du champ SCRIPT dans l’IHM

Champ vide signalé : lecture de l’interface confirme le mode import des règles sélectionné. Sélection du retour vers Fusion puis Préparer effectués dans le dialogue : succès, 536 segments source et 117 vias, commande SCRIPT affichée et bouton de copie actif, avant exécution ULP. Résultat : C:/Users/frant/Downloads/cube_pcb1/cube_pcb1/fusion_1672126354c2/resultat. Aucun changement de code, aucune application dans Fusion. L’utilisateur confirme ensuite une erreur de manipulation.


## 12 octobre 2026 — Chemin SCRIPT natif

Demande explicite : séparateurs Windows et Linux adaptés à l’OS. Cause du format établi : script_command utilisait resolve().as_posix(), imposant / sous Windows. Remplacement par str(resolve()), qui utilise automatiquement WindowsPath ou PosixPath. Cela corrige le format ; aucun message de refus Fusion ne permet de conclure que les slashs étaient la cause d’un échec. Test d’intégration réel KiCad réussi sous Windows, y compris commande native et chemins avec apostrophe. Pas d’essai sous Linux. Déploiement après commit.


Chemins natifs déployés : commit 4c05cac6055cd8a49817c9e79f21affe83a6d38c, 10 fichiers installés comparés par SHA256. Paquet output/plugin_chemins_4c05cac. Rechargement KiCad requis ; aucun SCR appliqué dans Fusion.


## 12 octobre 2026 — Une seule commande RUN pour appliquer le retour

Clarification utilisateur et accord explicite « go » : une seule ligne copiée dans Fusion doit effectuer le travail sans lancer l’ULP séparément ni copier ensuite SCRIPT. Le mode --prepare-only imposé par le plugin expliquait les deux étapes ; le générateur dispose déjà d’un exit(SCRIPT...) automatique. Modification : activation de ce mode existant, commande RUN pointant vers le fichier ULP déjà généré, libellé et bouton « Copier la commande RUN », notice correspondante. Chemins natifs conservés. Les contrôles cible et les erreurs d’écriture restent avant l’application. Le générateur refuse toujours l’application 4/6 couches non validée ; préparation CLI conservée. 21 tests réussis sous Python KiCad, dont fichier ULP présent, commande native, absence de confirmation supplémentaire et ordre des contrôles avant SCRIPT. Aucune exécution complète dans Fusion ni nouveau DRC effectués pendant cette tâche.


Commande unique déployée après commit b0f7bf1560ef308533eb191122c953e13f1e0daf : 10 fichiers installés et comparés par SHA256, paquet output/plugin_run_b0f7bf1. Rechargement KiCad puis nouvelle préparation nécessaires : les anciens ULP restent en préparation seule. Aucune carte appliquée ni sauvegardée pendant le déploiement.

## 12 octobre 2026 — Audit complet API Electronics et suppression du BRD

Audit réalisé sur Fusion 2705.1.30 et la passerelle script_krt_fusion (HEAD observé 07b9d938793a65ffaac13a8307d1c23dac643f70). Verdict : API publique adsk.electron seule insuffisante pour supprimer intégralement le BRD au périmètre actuel. Géométrie/connectivité largement exposées ; règles globales, matrice de clearances et empilement physique non exposés dans la surface examinée. 141 pastilles retournent un diamètre automatique nul, non résoluble sans les règles. Classes avec largeur/perçage nuls à résoudre par héritage. Bottom=304 et étendue des vias=1-64 : espaces de numérotation distincts.
Lectures réelles via MCP, comparaison au BRD temporaire existant : 88 composants, 288 pads/SMD, 156 références de contacts, 671 segments cuivre + 31 chevelus, 117 vias et 4 trous libres concordants selon les champs détaillés au rapport. Aucun add-in Python créé/exécuté ; bindings installés et documentation API audités. Aucune carte modifiée/sauvegardée.
Découverte connexe confirmée : 28 règles modernes dans designrules/rules/rule avec scopes/priorités/valeurs préférées, non lues par le convertisseur actuel, qui ne lit que les paramètres et anciennes classes. Effet exact sur le routage non établi, aucune correction réalisée. Un BRD seul ne garantit donc pas leur transfert par notre code actuel.
L’import initial KiCad dépend aussi du BRD : zéro BRD nécessite un importeur dédié et une autre source complète de règles/empilement. Export automatisé documenté, non exécuté, à distinguer de suppression du BRD. API + ULP + EDRU/DRU reste une piste non validée.
Rapport : C:/Users/frant/Documents/ChatGPT/autodesk/docs/AUDIT_API_ELECTRONICS_SANS_BRD.md ; lectures et comparaison dans docs/HISTORY/2026-10-12_api_electronics_lectures.json et 2026-10-12_api_electronics_comparaison.json du dépôt Autodesk. Données privées locales, non publiées.
Demande complémentaire réalisée : préférence globale durable enregistrée dans C:/Users/frant/.codex/AGENTS.md pour envisager l’API Python native comme alternative à MCP dans tous les projets Fusion ; conserver ULP/SCR pour l’écriture Electronics pendant la preview et réévaluer les capacités selon la version. Documentation seule actualisée, aucun code de passerelle modifié ni déploiement.

## 12 octobre 2026 — Traduction des largeurs modernes autorisée et réalisée

Accord explicite « go » après proposition de compléter la lecture des règles modernes, la traduction démontrée et les signalements. Cause établie avant modification : seuls designrules/param et classes étaient lus, le sous-arbre rules était omis. Documentation Autodesk confirmée : priorité numérique croissante, première règle correspondante même si moins stricte ; valeur préférée utilisée en routage.
Réalisation : inventaire de chaque règle moderne et des catégories/contenus inconnus ; traduction Minimum Copper Width pour scope global ou classes entières, minimum DRC distinct de largeur préférée (classe KiCad + opt). Règles actives de largeur ambiguës/non prises en charge refusées avant création du projet. Autres catégories non traduites explicitement rapportées, traitements historiques conservés. Géométrie copiée inchangée ; aucun PCB original sauvegardé.
Validation : 26 tests réussis sous Python KiCad ; cas de recouvrement, ordre XML inversé, priorité égale, valeur invalide, scope inconnu, catégorie désactivée, minimum global abaissé pour une exception. Copie de validation combinant la géométrie de l’ancien export et les 28 règles modernes de l’audit (ne pas présenter cette copie comme un nouvel export complet) : 2 traduites, 1 masquée, 2 désactivées, 23 non traduites. POWER et BIG_POWER : minimum 0,5 mm, préférence 0,7 mm ; la règle BIG_POWER 0,8/2 mm priorité 1 est masquée par priorité 0 sur classes 1,2. KiCad 10.0.7 et lecteur du KRT installé com_github_fca1_kicadkrtgloss/KRT 0.23.0 : 51 × 4 valeurs concordantes. DRC réel sur cette copie confirme Fusion BIG_POWER min width 0.5000 mm ; 185 violations/31 non-connectés, aucune validation fabrication. Aucun routage lancé.
Preuves locales : script_krt_fusion/.local/modern_rules_audit/resultat (rapport, projet, DRC et vérification de lecture). README explicite le périmètre. L’ancien export sans règles modernes conserve ses résultats historiques. Retour ULP/SCR, couches V2 et connexion Python Fusion non modifiés. Commit préalable puis installation prévus ; rechargement KiCad à effectuer après installation.
Sources : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CUSTOM-RULES-CPT.htm ; ECD-DESIGN-RULES.htm ; https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html .

Déploiement terminé : commit ded1a3538442b074a555ed38d4ae2bbff62de9c3, paquet .local/plugin_modern_ded1a35 ; 10 fichiers installés et comparés SHA256. Sauvegarde de l’ancien plugin : .local/backup_plugin_before_ded1a35. Aucun rechargement de la fenêtre KiCad ; Refresh Plugins ou redémarrage requis. Aucune carte modifiée par le déploiement.


## 12 octobre 2026 — Refus de conversion : zone GND KiCad

Signalement utilisateur « Arcs/zones KiCad : conversion non prévue ». Diagnostic sans modification : dernier instantané trouvé, Downloads/cube_pcb1/cube_pcb1/fusion_0da66486c67d/sources/carte.kicad_pcb (12/10, 14:16:27), contient 572 segments, 164 vias, zéro arc et une zone cuivre GND sur B.Cu, non keepout. Contour rectangulaire à 4 sommets, un filled_polygon de 19 617 points. BRD associé : aucun polygon. Instantané précédent fusion_2f4823d69305 : zéro arc/zone, 536 segments.
Cause confirmée : garde explicite tools/kicad_routage_vers_fusion.py:94, également présente dans le plugin installé, qui refuse tout arc OU zone. Refus reproduit en appelant le convertisseur sans --output ; aucune sortie ni application Fusion. Cette garde préexistait au changement des règles modernes. Le dernier essai ne contient que les sources, sans livrable de retour.
La zone n’est pas un simple graphisme : l’ignorer pourrait supprimer des connexions GND assurées par le cuivre rempli. Origine exacte de la création de la zone non établie. Aucun code/PCB modifié. Extension de la prise en charge des zones à proposer avec conservation des paramètres et validation des connexions ; nécessite l’accord préalable propre au projet, le précédent « go » concernait les règles modernes.

## 12 octobre 2026 — Extension zones autorisée, validation Fusion en attente

Le « go » après le diagnostic du refus autorise cette extension. Code ajouté dans script_krt_fusion : zone cuivre pleine unique, contour droit simple sans trou, connexion directe, îlots supprimés toujours ou jamais. Options complexes refusées explicitement ; arcs de pistes toujours refusés. Polygone électrique POLYGON avec net/couche, largeur, isolation, THERMALS OFF, ORPHANS selon KiCad et RATSNEST. La cible est contrôlée par S.polypours avant toute commande : un polygone existant entraîne un refus, notamment lors d'une seconde application. Aucune suppression arbitraire de polygone cible.

Attention à la sémantique des îlots : KiCad ISLAND_REMOVAL_MODE_ALWAYS=0 et NEVER=1, confirmé par pcbnew installé et la documentation ; la zone réelle utilise 0, donc ORPHANS OFF. Le remplissage sera recalculé selon les règles Fusion ; le cuivre en cache KiCad n'est pas recopié et l'identité géométrique du remplissage n'est pas promise.

31 tests passent sous Python KiCad, dont les refus d'options non prises en charge, intersections, trous, altérations de net/isolation/thermiques/îlots dans le livrable et validation sémantique par pcbnew. Cas réel fusion_0da66486c67d : 88 composants et 288 pads concordants, 572 segments source, 164 vias, 1 zone GND Bottom, 778 lignes après normalisation des jonctions. Relecture des commandes pour Bottom=16 et Bottom=304 réussie. Livrable candidat : output/diagnostic_zone dans le dépôt script_krt_fusion.

Essai Fusion non réalisé : le dialogue Open ne peut être activé par l'outil computer-use (deux échecs). Copie intacte préparée : C:/Users/frant/Documents/ChatGPT/script_krt_fusion/.local/zone_validation/diagnostic_zone.brd. Ouverture manuelle demandée à l'utilisateur pendant la poursuite des tests. Ne pas assimiler les tests hors Fusion à une compilation ULP, à un remplissage ou à un DRC. Extension non installée à ce stade ; plugin installé toujours ded1a35. Aucun PCB original modifié ou sauvegardé. Reste : ouvrir la copie, appliquer le livrable committé, vérifier paramètres du polygone, remplissage, connectivité et DRC, puis installer le paquet issu du commit validé.

Sources : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-P.htm ; https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-C.htm ; https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-POLYPOUR.htm ; https://dev-docs.kicad.org/en/file-formats/sexpr-intro/index.html .

Candidat committé : 639fd76778f2fd8b5e6ecad23c3f68e01515b93a ; paquet assemblé .local/plugin_zones_639fd76, non installé. Le livrable ULP de test est inclus dans ce commit.

12 octobre 2026 — L'utilisateur ne retrouve pas zone_validation. Existence du fichier sous .local vérifiée ; copie identique SHA256 placée dans output/diagnostic_zone/diagnostic_zone.brd, chemin accessible sans .local. Aucun script exécuté ni PCB modifié. Ouverture dans Fusion toujours attendue.

## 12 octobre 2026 — Validation Fusion des zones et vérification du sens inverse

Après ouverture manuelle confirmée de diagnostic_zone.brd, la copie active a été identifiée par MCP. Le candidat 639fd76 échouait à la compilation, ligne 401, sans modification : la boucle ULP exige polyPours (casse confirmée par les exemples Autodesk installés), contrairement à polypours affiché dans la documentation Web. Correction committée 4a5c4cb avant nouvel essai, puis exécution réussie du livrable de ce commit.

Paramètres natifs lus : zone GND Bottom, largeur 0,1 mm, isolation 0,2 mm, thermals=0, orphans=0, rank=1, hatched=0. Les quatre sommets natifs sont exactement (0,2 ; 61,8), (219,8 ; 61,8), (219,8 ; 0,2), (0,2 ; 0,2). Le BRD EAGLE exporté décale ses sommets de 0,05 mm vers l'intérieur ; son import KiCad rétablit les limites natives. Ne pas comparer naïvement centres des bords EAGLE et contour Fusion moderne.

Export de contrôle effectué par API Python native, outil de diagnostic committé b821199. Aucun enregistrement du document Fusion ; original intact. 164/164 vias concordants (nets, positions, diamètres, perçages, étendue 1-16 de cette copie). 572 segments source, 778 après normalisation, 768 après fusion des segments par Fusion ; couverture bidirectionnelle par net/couche/largeur identique, tolérance 0,000002 mm. Attributs des 88 composants et références de contacts inchangés. Protection anti-doublon testée en relançant l'ULP : refus avant modification.

DRC explicitement exécuté dans Fusion, checked=1 : 47 erreurs (7 Drill Clearance, 6 Copper Width, 10 Copper Clearance, 21 Board Outline Clearance, 3 Air Wire), 39 Wire Stub. Aucun chevelu GND. Les trois Air Wire sont CHARGE-, à des raccords Top/Bottom décalés de 0,1 ou 0,1414 mm ; absence de perte géométrique démontrée mais connectivité non entièrement conservée. DRC KiCad de l'instantané source : 183 violations, zéro non-connecté. Ne pas attribuer les trois CHARGE- à la zone GND ni prétendre valider le PCB complet. Une amélioration distincte des jonctions autour des vias reste à diagnostiquer/corriger, non réalisée ici.

À la demande utilisateur, test réel Fusion → KiCad : kicad-cli pcb import --format eagle sur retour_fusion.brd, copie .local/zone_validation/retour_importe.kicad_pcb. Une zone GND B.Cu, contour, isolation 0,2, connexions directes et suppression des îlots conservés. Largeur minimale importée 0,05 mm contre 0,1 dans Fusion ; priorité 6, zone non remplie. Le champ texte layer et le LayerSet de la zone doivent être utilisés : GetLayerName() hérité a retourné F.Cu alors que le fichier contient B.Cu. L'import est donc partiel. Le plugin de règles ne corrige pas les paramètres de zones ; le retour refuse les polygones préexistants dans le BRD/la cible. Aller-retour complet non réalisé ; une extension pour reprise des paramètres et remplacement contrôlé des zones existantes reste à autoriser.

31 tests réussis après la correction de casse. Preuves : output/diagnostic_zone/verification_retour.json, verification_sens_inverse.json, live_*.json, drc_fusion.json, retour_fusion.brd. L'extension actuelle permet la création d'une zone simple sur une cible sans polygone, sans certification de fabrication ni généralisation aux zones multiples, thermiques, trous ou arcs. Installation du paquet issu du commit à terminer ; aucun rechargement KiCad automatique.

Installation effectuée depuis b2ddcb4 (code de correction 4a5c4cb), paquet .local/plugin_zones_b2ddcb4 : 10 fichiers comparés SHA256 avec la destination KiCad. Sauvegarde .local/backup_plugin_before_b2ddcb4 ; manifeste .local/deploiement_zones.json. Rechargement/redémarrage KiCad encore nécessaire. Copie Fusion diagnostic_zone laissée modifiée, non sauvegardée ; carte originale intacte.

## 12 octobre 2026 — Diagnostic du refus sur kicad_puissance

Demande : tester la dernière version du plugin ; capture du message « Certains nets Fusion ne sont pas retrouvés dans KiCad. » en mode import des règles.
Cause confirmée : Downloads/work_catspower/kicad_puissance/kicad_puissance.kicad_pcb est vide (79 octets, aucune empreinte). Les deux instantanés fusion_ff9de6c2aa42 et fusion_d9a1d4dd7221 contiennent également zéro empreinte et zéro net connecté ; le BRD cube_pcb1_unrouted.brd contient 88 composants et 51 signaux. Lecture indépendante pcbnew confirme zéro empreinte/piste, seul le net nul existe. contact_mapping reproduit exactement le refus : aucun des 51 signaux ne trouve de contacts KiCad. Le mode import des règles attend une géométrie déjà importée, il ne convertit pas le BRD en carte KiCad.
Les 10 fichiers installés correspondent par SHA256 au manifeste du déploiement b2ddcb4. La version effectivement chargée en mémoire dans KiCad n'a pas été inspectée. Aucun défaut de correspondance sur une carte peuplée n'est démontré par cet essai.
Suite : importer d'abord la carte EAGLE BRD dans KiCad, enregistrer la carte et son projet associé, puis relancer l'import des règles avec le même BRD. Aucun code ni fichier CAO modifié, aucun déploiement. Le message pourrait être amélioré pour expliquer explicitement le cas d'une carte vide ; changement non réalisé ni autorisé à ce stade.


## 12 octobre 2026 — Import direct BRD autorisé

Accord utilisateur « go » pour ajouter le parcours, tester puis installer après commit.
Nouveau mode « Créer un projet KiCad depuis le BRD Fusion », choisi par défaut
pour une carte vide. Import EAGLE par kicad-cli 10 séparé, création native du
projet par SETTINGS_MANAGER indépendant, puis transfert existant des règles.
Rapport d'import et journal conservés ; erreurs et expiration bloquantes.
Aucune dépendance à une carte ouverte enregistrée, aucun schéma converti.
Les deux anciens modes sont conservés. Le refus sur carte vide indique le nouveau mode.

Validation : 34 tests réussis sous Python KiCad, dont import réel sans carte
ouverte, chemins accentués/espaces, répétition en dossiers distincts, préservation
source, échec/timeout/CLI absent et régression des deux anciens modes.
Sur Downloads/work_catspower/cube_pcb1_unrouted.brd : 88 composants et 288 pads
concordants, quatre trous libres importés en empreintes (92 empreintes au total),
51 nets et quatre classes. Erreur maximale des positions de pads 2,87e-14 mm.
BRD inchangé par SHA256. Preuves : .local/import_direct_validation/verification.json
et .local/import_direct_tests.log. Ni routage ni DRC ni retour Fusion exécuté.
Le BRD testé contient les largeurs historiques : BIG_POWER 0,8 mm, POWER 0,5 mm ;
ne pas lui attribuer les règles modernes d'un autre export.

Question unités/origines/axes : coordonnées de fichier en mm indépendantes des
unités d'affichage et des origines auxiliaires KiCad. Retour : translation globale
et inversion Y d'import, contrôle des composants/pads ; rotation ou miroir global
réel non pris en charge. Cible Fusion contrôlée contre le BRD, non déplacée.

Signalement concomitant des pistes trop fines : fenêtre active identifiée
*kicad_puissance — PCB Editor (routage non sauvegardé). Projet enregistré
kicad_puissance.kicad_pro : toutes les classes à 0,2 mm. Copie générée
fusion_b6a7a31d3dd8/resultat/carte_fusion.kicad_pro : BIG_POWER 0,8 mm,
POWER 0,5 mm, Default/FSIGNAL 0,1524 mm et 51 affectations. L'historique
.history/kicad_puissance.kicad_pcb contient des segments tous à 0,2 mm.
Lecture MCP de Fusion actif cube_pcb1 : classes BIG_POWER 0,8 mm, POWER 0,5 mm.
Cause étayée : routage dans le projet initial, sans les règles de la copie générée.
Limite : la table des classes en mémoire n'a pas pu être lue dans le dialogue
Board Setup (contrôle UI du modal refusé par l'outil). Dialogue fermé sans valider.
Ne pas affirmer un audit exhaustif des paramètres KRT en mémoire.
Texte de résultat clarifié : ouvrir le nouveau projet et sa carte avant KRT.
Aucun réglage ou routage utilisateur modifié, aucune correction KRT engagée.

Installation terminée depuis le commit fae99e5f56b95baea35849a297b2d2df4b6a2274.
Paquet assemblé depuis git archive de ce commit : .local/plugin_import_fae99e5.
11 fichiers installés et vérifiés SHA256 ; sauvegarde .local/backup_plugin_before_fae99e5,
manifeste .local/deploiement_import_direct.json. Essai du paquet installé dans un
processus Python KiCad indépendant réussi sur le BRD utilisateur. L'éditeur ouvert
n'a pas été rechargé/redémarré et conserve son routage non enregistré ; redémarrage
après sauvegarde requis pour charger avec certitude tous les modules du plugin.
Projet déjà prêt pour reprendre avec les règles : Downloads/work_catspower/kicad_puissance/
fusion_b6a7a31d3dd8/resultat/carte_fusion.kicad_pro. Aucun lancement du routeur.


## 12 octobre 2026 — Automatisation installée et recette sur copie

Accord « go » : préparation/routage KiCad et retour Fusion automatisés. Code
committé abd708f98161a7dd7875f253bc501dca639324f8 avant installation. 16 fichiers
installés et vérifiés SHA256, compagnon compris. Paquet, sauvegarde du plugin et
manifeste : script_krt_fusion/.local/automation_abd708f/.

43 tests réussis ; dialogue natif instancié avec cinq modes. Fusion : compagnon
chargé avec APIDebug.loadScript du gestionnaire natif (le chargement importlib
par le script temporaire MCP ne permettait pas de recevoir les événements).
Deux exports successifs identiques ; mauvaise identité de cible refusée. Export
actif → import KiCad → règles → ouverture dans un nouvel éditeur réussi sur
51 nets et 4 classes. Les éditeurs utilisateur n'ont été ni fermés ni sauvegardés.

Premier routage depuis l'ancien BRD : 635 segments, 124 vias, zéro non-connecté,
37 erreurs DRC. Six vias trop petits (.5/.3 contre .6/.4 mm), largeurs de pistes
conformes. Le contrôle géométrique a ensuite détecté R8 décalé de 1,1866 mm entre
l'ancien BRD et la cible actuelle. Second routage depuis l'export actuel :
633 segments, 124 vias, zéro non-connecté, 34 erreurs DRC ; dimensions de vias
encore non conformes. Cause interne KRT non diagnostiquée, aucun patch KRT ici.

Recette du compagnon seul sur une nouvelle copie locale Fusion non enregistrée
« Untitled », créée par Electron.importSchAndBrd à partir d'exports SCH/BRD.
Livrable committé 3ad55dd avant RUN. Test natif volontairement indépendant du
contrôle DRC bloquant du parcours utilisateur : ULP compilé/exécuté, SCR appliqué,
marqueur de fin reçu, exports avant/après présents, DRC checked=true, 86 erreurs
(8 Air Wire, 52 Copper Clearance, 14 Board Outline Clearance, 7 Drill Clearance,
3 Drill Size, 2 Copper Width). Ce test démontre l'enchaînement, pas la conformité.

Après retour : composants, bibliothèques, classes, plain et contacts identiques
par comparaison XML, 865 fils et 124 vias. Les fils supplémentaires résultent
du traitement des raccords du convertisseur. Les 8 Air Wire restent une limite
à analyser ; aucune correction des raccords ou des dimensions KRT dans cette tâche.
Le parcours utilisateur normal a été testé sur cette carte et refuse le retour
avant écriture pour dimensions insuffisantes. Aucun contournement ajouté au plugin.

La carte originale cube_pcb1 a été relue isModified=false, ainsi que son schéma
et document Electronics. La copie de test est laissée non enregistrée ; ne pas
la confondre avec l'original. L'activation finale de l'original par MCP a été
refusée (« command dialog is open ») ; aucune fermeture forcée. Le compagnon
reste installé ; au prochain lancement il est configuré Run on Startup.

Preuves : script_krt_fusion/output/diagnostic_automatisation/retour/,
.local/automation_abd708f/native/exports.json, copy_routing/ et guard_validation/.
Recharger/redémarrer KiCad après sauvegarde des travaux pour charger la nouvelle
interface dans les éditeurs déjà ouverts. La nouvelle carte a été ouverte par
un processus indépendant. Ne pas présenter les cartes de recette comme bonnes
pour fabrication ni le parcours complet comme ayant passé un DRC sans erreur.

## 12 octobre 2026 — Choix du routage par le dialogue KRT

Correction utilisateur : l'étape 1 doit laisser choisir le routage dans la boîte
KRT. Cause confirmée dans workflow.py : appel direct de py_router/route.py avec
options fixées, checkbox automatique cochée par défaut ; le dialogue natif est
court-circuité. KRT dispose de KiCadRoutingToolsPlugin.Run(), qui lit la carte
courante avec pcbnew.GetBoard() puis affiche dlg.ShowModal(). L'intégration doit
lancer ce dialogue dans l'éditeur de la copie préparée, avec ses règles, sans
lancer le routage avant le choix utilisateur. Les contrôles avant retour Fusion
restent nécessaires. Changement proposé, non implémenté ni déployé à ce stade.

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

## 12 octobre 2026 — Cause établie de la perte minimum/préférence

Demande utilisateur : « etablie le pourquoi ». Le job automatisation_96933e1ef45e/request.json contient operation=prepare et un BRD explicite Downloads/work_catspower/cube_pcb1.brd. workflow.py prepare_and_route ne consulte donc pas le compagnon (export_source uniquement sans BRD fourni). Original et copie sources/original.brd ont SHA256 ee5d2461c84c20a19ab9326554fab4fa6bf10ce710fd56b12ac3e99103b32dde.

Preuve courante : MCP Board.name désigne C:/Users/frant/AppData/Local/Temp/Neutron/ElectronFileOutput/32144/brd-716e33f4-c5c4-4470-bb20-ae81c41fbbbe/cube_pcb1.brd. Ce BRD interne contient 28 règles modernes dont Copper Width power (classes 1,2, priorité 0, min 0,5 / préféré 0,7 mm) et Copper width big big_power (classe 1, priorité 1, min 0,8 / préféré 2 mm). Export neuf du même document via le compagnon installé, opération export : identité nia4vSFvQRuOPXphDqdD9Q, nom cube_pcb1, zéro règle moderne ; SHA256 exactement égal au BRD utilisateur. Le compagnon appelle ElectronicsExportManager.createEagleBrdExportOptions ; bindings installés documentent une sortie EAGLE 9.6.2 (en-tête effectif 9.7.0). L'export EAGLE omet donc le sous-arbre moderne avant la traduction KiCad. Ce n'est pas une hypothèse d'ancien fichier : reproduction sur le document courant.

Le plugin retombe ensuite sur les classes historiques : POWER min/opt 0,5/0,5 et BIG_POWER 0,8/0,8. Appel direct en lecture du résolveur modern_widths installé sur le BRD interne : POWER et BIG_POWER effectifs 0,5/0,7 ; Default/FSIGNAL 0,1524/0,1524. BIG_POWER 0,8/2 est masquée par la règle priorité 0 couvrant les deux classes (première correspondance, priorité numérique croissante). Référence Autodesk : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-DESIGN-RULES-PRIORITIES-CPT.htm .

Cause confirmée pour Fusion installé et ces fichiers : export EAGLE dégradant les règles, repli historique de la passerelle qui laisse continuer le flux. Pas une incapacité de KiCad/KRT à représenter min/opt. Proposition documentaire : récupérer séparément les règles modernes courantes, vérifier leur identité/fraîcheur et les associer à la géométrie EAGLE, ou utiliser un export Fusion complet validé ; bloquer/expliciter un transfert incomplet. Ne pas recopier un ancien BRD temporaire sans contrôle. Aucune correction de code autorisée ou réalisée dans cette tâche, aucun déploiement ni routage. Document Fusion toujours isModified=false après export ; les quatre documents ouverts sont non modifiés. Navigation UI seulement, lecture des valeurs établie par XML courant plutôt que par dialogue graphique.

Preuves conservées dans C:/Users/frant/Documents/ChatGPT/autodesk/output/diagnostic_largeurs_20261012/ : source_interne_fusion.brd, export_api_eagle.brd, comparaison.json (hashes, règles et résolution). L'export prouve l'omission ; la raison interne Autodesk (choix de compatibilité ou défaut) n'est pas établie.

## 12 octobre 2026 — Règles modernes présentes dans un FBRD réel

Question : « Et est ce que dans le fbrd, il y a ces regles ? ». Lecture sans extraction ni modification de C:/Users/frant/Downloads/pcb0_prog_bertin (~recovered).fbrd : archive ZIP contenant PCB Document Asset[Active]/electron.BlobParts/ExtFile.9a0de266-b22e-4450-b9dc-6f347d54d5de.brd. XML embarqué : 28 règles modernes ; Minimum Copper Width inclut value et preferredvalue, scopes, priorités. Exemple Copper Width power classes=2 priorité 0 value=0.3mm preferredvalue=0.3mm. Preuve directe que le FBRD conserve ces règles dans ce fichier réel. Ce fichier concerne pcb0_prog_bertin, pas cube_pcb1 ; aucun FBRD cube_pcb1 trouvé dans les emplacements parcourus. Un seul FBRD pourrait fournir géométrie et règles à la passerelle ; import KiCad du BRD interne ou conversion géométrique reste à valider avant de changer le plan. Aucun code ni CAO modifié. Documentation Autodesk des formats : https://help.autodesk.com/view/fusion360/ENU/?guid=TPD-SUPPORTED-FILE-FORMATS .

## 12 octobre 2026 — FBRD cube_pcb1 fourni et vérifié

Fichier utilisateur C:/Users/frant/Downloads/work_catspower/cube_pcb1.fbrd, SHA256 a02e46ea9599397622c3f3e93321682a1bb997e4ef0eebd8753f963a5a7847b5. Archive ZIP lue sans modification : un BRD embarqué PCB Document Asset[Active]/electron.BlobParts/ExtFile.45653e52-879a-467d-83ae-9f464320b7ab.brd, 88 composants, 51 signaux, 29 règles modernes. Bloc designrules/rules identique à celui de la copie source_interne_fusion.brd du diagnostic précédent. Correction du décompte annoncé précédemment pour cube_pcb1 : 29, non 28. Largeurs conservées : POWER classes=1,2 priorité 0 min 0,5/preferred 0,7 ; BIG_POWER classe=1 priorité 1 min 0,8/preferred 2 ; globale priorité 2 6mil/6mil. Résolveur installé exécuté en lecture : effectif POWER et BIG_POWER 0,5/0,7, Default/FSIGNAL 0,1524/0,1524 mm. Le FBRD fourni contient donc bien géométrie et règles, source unique envisageable. Import géométrique KiCad à valider ; aucun changement de code, aucune installation ni modification du circuit.

## 12 octobre 2026 — Essai réel d'import du BRD embarqué FBRD

Demande « verifie » : extraction du seul BRD de cube_pcb1.fbrd dans output/verification_fbrd_20261012/cube_pcb1_interne.brd puis appel du create_from_brd installé, processus Python KiCad indépendant. KiCad CLI 10.0.7 refuse l'import EAGLE avant production de carte : « XML parser failed - The required attribute color is missing at line 47. @ eagle.drawing.layers ». Preuve : output/verification_fbrd_20261012/fusion_42af32c2793a/sources/import.log du dépôt Autodesk. Les layers internes utilisent blackcolor/whitecolor/coloredcolor plutôt que color. Autre incompatibilité de format à prendre en compte, non testée au-delà du premier refus : Bottom=304 et layerSetup=(1*64). Il ne suffit donc pas d'extraire le BRD interne et de le donner tel quel à KiCad. Géométrie/connexions dans KiCad non validées car aucun PCB n'a été créé ; transfert des règles non atteint. Les règles restent lisibles dans le FBRD comme démontré au tour précédent.

Conclusion corrigée : un seul FBRD contient les données, mais une conversion géométrique supplémentaire est nécessaire ; prise en charge directe par le plugin non acquise. Parcours démontré disponible : géométrie exportée EAGLE et règles issues du FBRD/interne, avec contrôles d'identité. Aucun correctif de format improvisé ni modification de code/tests/scripts/configuration. Le fichier FBRD utilisateur reste identique SHA256 a02e46ea9599397622c3f3e93321682a1bb997e4ef0eebd8753f963a5a7847b5 ; éditeurs et routages non touchés. Copies et journal d'échec conservés. Aucun déploiement.

## 12 octobre 2026 — Périmètre proposé pour un traducteur FBRD vers BRD

Utilisateur : « et tu peux faire le translator pour récupérer .brd ? ». Diagnostic complémentaire sans code modifié : comparaison XML du BRD interne fourni et de l'export EAGLE du même PCB. Écarts au-delà de color : couches utilisées 304 contre 16, layerSetup étendu, polygonpour/polygonshape contre polygon, solderPaste contre cream sur SMD, layerstackup/layerdef/material/viadef et règles modernes propres à Fusion. Aucun via dans ces deux cartes ; leur conversion ne pourra pas être déclarée validée sur ce cas seul. 88 composants dans chaque source.

Proposition à approuver avant code : traducteur local FBRD vers BRD EAGLE pour le périmètre démontré de cube_pcb1, extraction contrôlée, traduction des couches/couleurs/empilement et attributs de pads/polygones, conservation des règles modernes pour la passerelle, refus explicite des éléments non pris en charge. Validation par import KiCad réel et comparaison géométrie/connectivité avec l'export EAGLE natif, puis lecture KRT des règles min/opt. Aucun déploiement à ce stade ; périmètre général toutes cartes/toutes couches non promis. Accord explicite sur ces modifications attendu selon AGENTS.md.

## 12 octobre 2026 — Paire actblue fournie comme exemple complémentaire

Fichiers C:/Users/frant/Downloads/work_catspower/actblue_pcb1.fbrd et actblue_pcb1.brd lus sans modification. Inventaire et hashes : autodesk/output/diagnostic_actblue_20261012/inventaire.json. 127 composants, 66 signaux, 985 segments de signaux, 51 vias traversants, 83 composants miroir. 4 couches : layerSetup Fusion (1+2*63+64) contre EAGLE (1+2*15+16) ; cuivre physique représenté Top=1/Route2=2/Route63=303/Bottom=304 contre 1/2/15/16. Étendue vias 1-64 vers 1-16. Contacts par net identiques. Attributs éléments identiques sauf package3d_urn (103) et override_package3d_urn (1), positions/rotations conservées.

Cinq polygonshape couche 39 et un polygonpour couche 2 deviennent six polygon EAGLE. 176 wires courbes au total dans le contenu du board, mais zéro arc dans les pistes de signaux : ne pas revendiquer une couverture des arcs de routage. Les 478 tags pad internes comprennent 189 définitions de pads de packages (identiques en nombre dans EAGLE) et 289 données par instance element/pad absentes de l'export ; ce ne sont pas 289 contacts perdus démontrés.

30 règles modernes dans FBRD, zéro dans EAGLE. Nouveau cas important : Copper Width GND scope signal=GND priorité 0 min/préféré 0,5/0,5 ; power classe1 priorité1 1,5/1,5 ; midpower classe2 priorité2 1/1 ; global 6mil. Exécution du résolveur installé modern_widths en lecture : refus explicite de signal=GND car seuls global/classes supportés. Cette paire élargit donc la couverture nécessaire tant pour le traducteur géométrique que pour la traduction des règles. Aucun code/test/script/configuration modifié, aucun import/routage/déploiement réalisé dans cette tâche. L'envoi est un exemple à analyser, pas un accord explicite sur un nouveau développement.

## 12 octobre 2026 — Paire AU2025 MultiMeasure, nouvel exemple analysé

Sources utilisateur AU2025_MultiMeasure_MainPCB.fbrd/.brd sous Downloads/work_catspower. Inventaire/hashes : autodesk/output/diagnostic_multimeasure_20261012/inventaire.json. 82 composants (59 miroir), 61 nets, deux couches, 788 segments dont 8 arcs de routage, 100 vias traversants (1-64 vers 1-16). Connexions par net identiques ; attributs composants identiques sauf package3d_urn pour 71. Après correspondance couche 304->16, tous les attributs des pistes/arcs par net concordent. Vias : mêmes positions, nets, dimensions ; différences d'attributs limitées à extent et solderMask=auto (Fusion) remplacé par alwaysstop=yes (EAGLE), sur les 100 vias.

Polygones : 14 polygonshape et 2 polygonpour dans le XML interne ne signifient pas 16 objets de premier niveau. Onze polygonshape de packages deviennent 11 polygon EAGLE ; les autres polygonshape sont imbriqués. Deux zones signaux GND Top et +3.3V Bottom deviennent 2 polygon de 62 vertex chacune. Données de remplissage internes : 58 et 93 polygonholesegments (151 total) sous polygonfilldetails ; ce sont des contours de vides de remplissage, pas 151 découpes utilisateur démontrées. Le logo ADSK comporte notamment des contours EAGLE de plusieurs milliers de vertex (jusqu'à 9505), cas complexe utile.

29 règles modernes internes contre zéro en EAGLE. Résolveur de largeur installé accepte ce fichier : USB 0,8/0,8 mm, power 0,254/0,254 mm, default 0,1524/0,1524 mm. Nouveaux cas pour le traducteur : arcs réels de pistes, masque des vias, remplissages à vides et formes graphiques complexes. Toujours aucun via borgne/enterré dans les exemples analysés. Aucun code ou configuration modifié, aucun import KiCad ni routage lancé pour cet exemple. Fichiers source lus seulement.

## 12 octobre 2026 — Dernière paire Tubescreamer et synthèse du corpus

Sources : Downloads/work_catspower/Tubescreamer D Electronics Design.fbrd et Tubescreamer_D_Electronics_Design.brd, lues sans modification. Inventaire/hashes dans autodesk/output/diagnostic_tubescreamer_20261012/inventaire.json. 62 composants (42 miroir), 39 nets, 314 segments sans arc de routage, 13 vias traversants, deux couches. Cas nouveau majeur : BRD interne FBRD déjà numéroté 1/16, layerSetup=(1*16), vias 1-16 ; ne pas supposer tous les FBRD en couches étendues 1/304 ou vias 1-64. Les polygones restent au format moderne : deux polygonpour GND Bottom et +9V Top ; données de remplissage avec 142 polygonholesegments. 27 règles modernes contre zéro dans EAGLE. Résolveur existant accepte Power min/opt 0,3048 et default 0,2032 mm. Contacts par net et attributs de pistes identiques ; éléments identiques sauf package3d_urn pour 62.

Corpus disponible : cube_pcb1 (2 couches, min différent du préféré et priorité recouvrante), actblue (4 couches, 51 vias, règle signal=GND actuellement refusée), MultiMeasure (2 couches, 100 vias, 8 arcs routage, graphismes complexes et masque vias), Tubescreamer (2 couches, 13 vias, numérotation historique avec XML moderne). Ce corpus étaye un périmètre initial 2/4 couches, vias traversants et variantes observées ; ne prouve pas la couverture des vias borgnes/enterrés, flex-rigide ou autres structures non observées. Aucun traducteur implémenté, import KiCad/routage/déploiement non réalisés dans cette analyse. Accord de développement toujours non reçu.

## 12 octobre 2026 — Traducteur BRD/FBRD séparé, développement autorisé

Accord utilisateur : « separe bien le module traducteur du reste du code. On accepte les .brd et les .fbrd qui selon le fichier permettra de renseigner ou non les regles modernes. go ».

Implémentation : `tools/fusion_source.py`, empaqueté dans `core`, distinct du service, de l'importeur KiCad et du transfert de règles. Extraction en mémoire du seul BRD embarqué ; conservation source/raw XML, hashes et rapport_source.json. BRD EAGLE inchangé ; FBRD normalisé. Empilements démontrés 2/4 couches, numérotation historique/étendue, vias traversants, polygones et attributs masque/pâte. Refus des empilements, surcharges et objets non couverts. Aucun routage ni écriture dans Fusion effectués pour cette validation.

Règles : conservation du XML moderne ; traduction des largeurs globales, par classe et par signal exact, priorité croissante première correspondance, min DRC distinct du preferred/opt. Absence de règles modernes explicitement signalée ; pas de reconstruction depuis les largeurs historiques. Les autres catégories modernes restent inventoriées non traduites. L'export automatique du compagnon reste un export EAGLE et ne récupère pas les règles absentes.

Diagnostics supplémentaires établis : KiCad ajoute 0 aux références alphabétiques G/L/O/I du Tubescreamer ; restauration uniquement après preuve du nom et de la position. MultiMeasure a trois déclarations de nets sans aucun contact ni cuivre ; elles sont signalées et omises du PCB, contrairement aux nets sans contacts contenant du cuivre, toujours refusés. Les polygones Fusion expriment leur bord extérieur : décalage intérieur d'une demi-largeur pour EAGLE. Le masque off doit devenir stop=no.

Validation : 54 tests réussis sous Python KiCad 10.0.7. Import réel des quatre FBRD et des quatre BRD correspondants, sources intactes. Lecture KRT réelle des min/opt sur 51+66+58+39=214 nets : concordante. Comparaison des objets KiCad après retrait des UUID : segments/arcs/vias et pads identiques aux imports EAGLE de référence. Zones identiques sauf arrondi 1 nm sur MultiMeasure. Corpus et projets privés sous `.local/fbrd_integration_v3` et `v4`, non versionnés.

Limites prouvées : quatre pads Tubescreamer ont solderMaskOffset=0,05 mm, perdu également par l'export EAGLE ; perte explicitement signalée. La conversion du logo ADSK MultiMeasure n'est pas strictement équivalente (borne de certains contours différente jusqu'à 0,13033 mm, aire jusqu'à 0,08844 mm²) ; avertissement sur les graphismes complexes. Le contrôle des zones concerne les contours, pas les remplissages recalculés. L'empilement physique détaillé, les couleurs modernes et caches ne sont pas transférés. Ce corpus ne valide pas les vias borgnes/enterrés, le flex-rigide, tous les scopes modernes ni une carte prête à fabriquer.

Installation prévue après commit depuis son archive Git ; le complément Fusion n'est pas modifié.

Installation réalisée depuis le commit `493dcba`, assemblé exclusivement depuis son archive Git. Les 16 fichiers installés ont les mêmes SHA-256 que le paquet. Sauvegarde de l'ancienne installation et manifeste : `script_krt_fusion/.local/deploy_translator_493dcba/`. Vérification après installation avec le plugin installé : les quatre FBRD sont importés et les min/opt des 214 nets sont lus correctement par KRT ; hashes des sources inchangés. Aucun éditeur existant fermé, aucun routage démarré, aucune application Fusion. Recharger les plugins ou relancer l'éditeur KiCad pour activer le code dans les sessions déjà ouvertes.


## 3 décembre 2026 — test IPC sans interface corrigé sur november

Le test héritait des préférences KiCad utilisateur : le chargement des compléments
activé par api.enable_server=true provoquait ici une expiration, même sur des ping.
Correction limitée au banc de test : KICAD_CONFIG_HOME temporaire partagé par ses
processus CLI, environnement restauré à la fin ; délais et assertions conservés.
Les 5 tests IPC passent ; trois parcours réels supplémentaires réussissent avec
contrôle de restauration de l'environnement. Aucun déploiement : R105 inchangé.
Le point de blocage interne KiCad reste non démontré. Détails et sources :
docs/HISTORY/2026-12-03_test_ipc_sans_interface.md.

Suite générale : 112 réussites et 1 test IPC ignoré dans cet environnement ;
ce test IPC réel a réussi séparément sous KiCad 10.99.


## 3 décembre 2026 — KiCad stable 10.0.8 et R105 installés

Accord utilisateur explicite. KiCad stable mis à jour vers 10.0.8 ; KiCad 10.99
conservé. Paquet IPC R105 (2af015809820109069a999f4ebe3650258ba5ee4) installé
à la place de R76 dans Documents/KiCad/10.0/plugins, 28 fichiers vérifiés.
Sauvegardes application 10.0.7, préférences et R76 conservées dans
.local/kicad_stable_20261203/backup du dépôt script_krt_fusion.
Validation native sur copie : capture non enregistrée, 608 segments/117 vias,
import 4 classes/51 nets ; sources inchangées. Pilotage UI sans effet observable :
le bouton et l'envoi direct complet ne sont pas déclarés validés sur 10.0.8.
Compagnon Fusion R105 conservé, document utilisateur intact. Détails :
docs/HISTORY/2026-12-03_kicad_stable_1008_r105.md.

Bilan de tests combiné : 112 tests applicables réussis ; oracle de géométrie
relancé avec le Python natif, test sans interface réservé à 10.99.


## 3 décembre 2026 — correction MP2/1 sur november

Cause reproduite dans Fusion 2707.1.23 : deux noms Bottom (16 vide et 304 physique)
faussaient le garde SMD et bloquaient les contrôles globaux. Correction 9e72474 /
69099da : sélectionner la couche SMD réelle ; tolérer seulement l'homonyme 16 vide.
Retour SCR validé sur copie en 2,443 s, cuivre relu et identité conservée ; rollback
provoqué vérifié par égalité avant/après. Six altérations du garde restent refusées.
Compléments installés inchangés (R105) ; pas de déploiement de cette correction.
Détails, preuves et limites : docs/HISTORY/2026-12-03_mp2_couches_bottom.md.


## Déploiement R117 — 3 décembre 2026

Sur accord explicite, R117 du commit 2fc326437f7196633296914c87cc49eadda25061
installé dans KiCad 10.0, 10.99 et Fusion ; 28/28/6 fichiers vérifiés par SHA256.
Sauvegardes R105 dans .local/deploiement_mp2_20261203/sauvegarde.
Récepteur Fusion rechargé et actif, carte utilisateur non modifiée. Fermer puis
rouvrir les fenêtres du plugin KiCad et régénérer les anciens retours.
Publication de november sur origin autorisée. Détails :
docs/HISTORY/2026-12-03_deploiement_mp2_r117.md.


## 8 décembre 2026 — contrôle traversant corrigé sur november

Cause U$10/P$1 reproduite : 3,00 mm sur Bottom:16 inactive contre 3,81 mm sur
Bottom:304 physique. Correctif 7e7ed97 committé, matrice native validée ; retour
complet sur copie accepté et relu (281 segments, 52 vias, 2,088 s), identité
conservée. 30 tests ciblés réussis. Aucun déploiement des compléments ni push.
64 contacts sans raccord explicite sûr restent à contrôler ; DRC non exécuté.
Détails : docs/HISTORY/2026-12-08_cuivre_traversant.md.


## Déploiement R121 — 8 décembre 2026

Sur accord explicite, correctif traversant installé dans KiCad 10.0, 10.99 et
Fusion depuis 5c5c2aae9d10bb5b5f406600464a9c0e893e5612 (R121). 28/28/6 fichiers
vérifiés, sauvegardes R117 conservées dans
.local/deploiement_traversants_20261208/sauvegarde_R117. Récepteur Fusion actif,
carte utilisateur non modifiée. Rouvrir les fenêtres du plugin KiCad avant
régénération. Commit et push november autorisés.
Détails : docs/HISTORY/2026-12-08_deploiement_traversants_r121.md.
