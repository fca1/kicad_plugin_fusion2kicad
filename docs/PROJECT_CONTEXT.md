# Contexte du projet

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
