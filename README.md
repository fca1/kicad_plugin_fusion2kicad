# script_krt_fusion

## Raccords recouverts et neck-down du translator

Le retour peut ajouter un court raccord au centre d'un pad/via, avec réduction
locale de largeur. Une largeur sous le minimum est admise uniquement si la
capsule complète est déjà contenue dans le cuivre commun KiCad/Fusion : le
cuivre réel et la largeur des pistes source sont conservés. Le normaliseur
cherche la plus grande largeur au point de raccordement choisi, arrondie vers
le bas ; il ne reroute pas les pistes et ne crée pas de cuivre extérieur.

Les minima modernes et leurs priorités sont résolus par signal. Les exceptions
recouvertes sont détaillées dans `covered_neckdowns` du rapport : largeur source,
largeur livrée, minimum et longueur. Des erreurs Copper Width peuvent subsister
dans Fusion sur ces objets ; aucun DRC n'est automatiquement approuvé.

Le vérificateur contrôle indépendamment la conservation des axes source par
net/couche/largeur, les capsules ajoutées et les empreintes des fichiers source.
Les contacts piste/piste non explicités sont aussi signalés, sans bloquer l'ULP.
Le dialogue permet d'ouvrir le dossier technique après un échec de préparation.

Le RUN revalide les anciennes classes et les formes des pads. L'ULP ne dispose
pas des règles modernes : si elles ont changé, repréparer le retour et vérifier
le DRC. Le parcours compagnon conserve son contrôle intégral de l'empreinte BRD
avant application. La revalidation complète des règles modernes au RUN manuel
reste une limite ; elle n'est pas annoncée comme réalisée.

Validation locale : suite de tests avec `D:/kicad/bin/python.exe -B -m unittest
discover -s tests -v`. La compilation et le DRC dans Fusion sont des contrôles
distincts de cette suite.

Retour des pistes et vias calculés avec **KiCad Routing Tools** vers le PCB
d'origine dans **Fusion Electronics**, sans modifier le schéma ou l'implantation.

Projet autonome extrait du dépôt Autodesk le **11 octobre 2026**, à la demande
de l'utilisateur. Le dépôt est local ; aucune publication distante effectuée.

## Plugin KiCad — interface principale

Le plugin autonome **Passerelle Fusion ↔ KiCad** est installé dans KiCad 10.
Accès : bouton **F orange / Ki bleu dans la barre supérieure**,
ou **Tools → External Plugins → Passerelle Fusion ↔ KiCad**.
La préparation KRT importe une carte Fusion, même si la carte KiCad ouverte
est vide. Le retour capture la carte KiCad ouverte, y compris ses
modifications non enregistrées.

Deux opérations sont disponibles :

1. **Préparer la carte et ouvrir le dialogue KRT** : sélectionner un BRD/FBRD,
   ou laisser le champ vide pour lire le PCB actif via le compagnon Fusion.
   Le projet importé s’ouvre avec ses règles dans un nouvel éditeur KiCad,
   puis le dialogue KRT permet de choisir le routage et ses paramètres.
2. **Préparer le retour des pistes et vias vers Fusion** : depuis la carte
   KiCad routée, sélectionner le BRD/FBRD source et préparer le livrable.
   Copier la commande RUN dans le PCB cible ouvert dans Fusion. L’ULP vérifie
   la cible puis applique le routage ; contrôler le remplissage et le DRC.

Les anciens choix séparés d’application automatique, de création de projet
et de transfert des règles ont été retirés de l’interface. L’import et les
règles nécessaires à la préparation KRT restent intégrés à ce parcours.

L'import direct utilise `kicad-cli` de KiCad 10 installé avec l'éditeur, dans un
processus séparé. Le rapport de l'importeur est conservé dans `rapport_import.json`
et son journal dans `sources/import.log`. Les erreurs bloquent la préparation ;
les avertissements et les limites du transfert des règles restent affichés.
Référence : [import PCB KiCad 10](https://docs.kicad.org/10.0/en/cli/cli.html).

Chaque opération crée un dossier neuf `fusion_<identifiant>` avec sources,
résultats et rapport. Le projet initial n'est pas enregistré ou écrasé.
La préparation KRT ouvre la copie du projet portant les règles importées.
Fermer les réglages de carte après les avoir validés avant de lancer la passerelle.

Paquet : `output/plugin_kicad/passerelle_fusion.zip`. Installation manuelle :
extraire le dossier `passerelle_fusion` dans le répertoire des plugins de KiCad
10, puis **Refresh Plugins** (ou redémarrer KiCad). Assemblage depuis les sources :
`python tools/build_plugin.py <dossier_neuf>`.

Compatible et testé avec KiCad 10.0.7 et lecteur KRT 0.23.0. PCB 2/4/6 couches,
vias traversants exclusivement ; retour réel 4/6 couches encore non validé.
Les règles personnalisées existantes non vides sont refusées. Les règles Fusion
non transposées et les majorations conservatrices sont détaillées dans le rapport.
Les arcs de pistes restent refusés. Les zones cuivre pleines, au plus une par
couche cuivre, avec contour
droit sans trou, connexions directes et suppression des îlots toujours/jamais,
disposent d'une conversion en polygones électriques Fusion. Sans concurrence
sur une même couche, la priorité KiCad est normalisée au rang Fusion 1.
Plusieurs zones sur une même couche restent refusées. Les autres options sont refusées
explicitement. Le contour, le net, la couche et les paramètres sont transmis ;
Fusion recalcule le remplissage selon ses règles, sans recopier le cuivre en cache
de KiCad. Contrôler ensuite le DRC et la connectivité. Les polygones source
rectangulaires sans arc peuvent être remplacés si chaque net/couche possède une
zone de destination. L'ULP vérifie les contours, largeurs, nets, couches et nombres
sur la cible avant de grouper exclusivement ces polygones pour suppression.
Le SCR public relance l'ULP et ses contrôles au moment de l'application ; le
fichier `.body.scr` est interne et ne doit jamais être lancé directement.
Tout polygone absent, supplémentaire ou de contour différent est refusé.
Essai réel sur la copie `diagnostic_zone` : ULP compilé et exécuté, contour et
paramètres GND concordants, 164/164 vias, couverture des pistes conservée, aucun
chevelu GND. Le DRC conserve 47 erreurs (dont 3 chevelus CHARGE-) et 39 warnings :
ce n'est pas une validation de fabrication. Une seconde exécution est refusée
avant modification. Voir `docs/HISTORY/2026-10-12_zone_gnd_validation.md`.

**Sens Fusion → KiCad : import partiel.** Essai réel via l'importeur EAGLE de
KiCad 10 : contour, net GND, Bottom, isolation et connexions directes conservés,
mais largeur minimale de remplissage 0,1 → 0,05 mm. La zone arrive non remplie,
avec priorité 6. La passerelle de règles ne corrige pas ces paramètres. Le retour
accepte désormais le remplacement contrôlé des rectangles source. Les autres
formes source restent refusées ; les paramètres de remplissage KiCad sont
transmis et Fusion recalcule son cuivre.

Validation réelle cube_pcb1 : 117/117 vias, chevelus Fusion **143 → 31**, tous
les 31 restants sur GND comme dans KiCad. Couverture des pistes contrôlée dans les
deux sens ; composants, contacts et objets non électriques inchangés. Le DRC
final conserve 29 alertes de largeur, 8 de clearance, 14 de bord, 7 de perçage
et 28 avertissements Wire Stub. Les raccordements explicites restent dans le
cuivre existant ; ce contrôle de transfert ne vaut pas validation de fabrication.
Preuves : `output/jonctions_cube_pcb1_final/verification_retour.json`.

Tests : `D:/kicad/bin/python.exe -m unittest discover -s tests -v` (21 tests,
dont capture réelle d'une modification en mémoire et conservation des originaux).

## Ancienne interface web locale

Démarrer avec `python -X utf8 server.py`, puis ouvrir http://127.0.0.1:8765.
Python 3 et Git suffisent ; aucune dépendance Python externe.

Sélectionner le PCB KiCad routé et l'export BRD original, ou charger l'exemple
cube_pcb1. Choisir le nom, la génération seule ou l'application par l'ULP,
le traitement des options capping/filling et la conservation du masque des vias.
Télécharger le ZIP avec ULP, rapports et notice. Le navigateur n'applique rien
à Fusion. Les conversions sont conservées dans `.local/jobs/`, ignoré par Git.
Le serveur écoute uniquement sur cet ordinateur ; arrêter avec Ctrl+C.

Tests : `python -m unittest discover -s tests -v`.

## Transfert des règles Fusion vers KiCad — 12 octobre 2026

### Règles modernes et priorités

Le transfert inventorie désormais toutes les entrées `designrules/rules` du
BRD fourni, avec leurs attributs et leur statut. Il traduit les règles actives
`Minimum Copper Width` globales ou limitées à des classes entières (`classes=...`),
sans contrôle de largeur des polygones. La priorité numérique la plus basse
l'emporte : première règle applicable, et non maximum des valeurs.

Le minimum est écrit dans le DRC KiCad ; la valeur préférée devient la largeur
de routage de la classe et la valeur `opt`. Les règles masquées ou désactivées
restent visibles dans le rapport. Un scope de largeur non pris en charge, des
priorités égales qui se recouvrent ou des valeurs incohérentes arrêtent le
transfert avant de produire le projet. Les autres catégories modernes sont
signalées comme non traduites : leur présence ne constitue pas un transfert
exhaustif des règles Fusion. Les paramètres historiques continuent à alimenter
ces autres dimensions selon les limites déjà documentées.

Sur les règles modernes relevées lors de l'audit, la priorité 0 visant les
classes 1 et 2 impose 0,5 mm minimum / 0,7 mm préféré à POWER et BIG_POWER.
La règle BIG_POWER de priorité 1 (0,8 / 2 mm) est masquée. L'ancien export
d'exemple, sans ce sous-arbre moderne, conserve ses valeurs historiques
BIG_POWER 0,8 mm / POWER 0,5 mm. Utiliser un BRD courant contenant les règles ;
le plugin ne peut pas retrouver les données perdues lors d'un export.

Le retour pistes/vias, la gestion d'empilement et l'acquisition depuis Fusion
ne sont pas étendus par cette évolution. Validation du transfert sur copies :
26 tests réussis, lecture KiCad 10.0.7 et KRT 0.23.0 (51 × 4 valeurs), DRC
KiCad avec seuil moderne de 0,5 mm confirmé. Le DRC de l'échantillon conserve
185 violations et 31 éléments non connectés : aucune validation de fabrication.

Références : [priorités et scopes Autodesk](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CUSTOM-RULES-CPT.htm),
[valeurs préférées Fusion](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-DESIGN-RULES.htm),
[contraintes KiCad 10](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html#custom_design_rules).

La première section de l'interface reçoit le BRD, le PCB importé et son projet
`.kicad_pro`. Fournir aussi le `.kicad_dru` existant, ou confirmer son absence.
Les règles personnalisées non vides sont refusées pour éviter une fusion ambiguë.
Le ZIP contient une copie inchangée du PCB, un projet complété, les contraintes
de classes, un rapport avant/après et la notice. Extraire le ZIP puis ouvrir
son `.kicad_pro` dans KiCad. Conserver les trois fichiers KiCad ensemble.

Les nets sont appariés par tous leurs contacts composant/pad. Les règles
transférées couvrent les largeurs, clearances, vias traversants, minima de
fabrication, cuivre–bord et distance entre perçages. Les valeurs de classe nulles
sont résolues avec les minima globaux. La largeur minimale effective Fusion
sert de largeur de routage ; ce choix figure dans le rapport.

**Limites explicites :** les clearances distinctes par type d'objet ou paire
de classes sont majorées, pas reproduites à l'identique. Les règles non
transférées sont inventoriées. Les paramètres différentiels restent ceux de
KiCad, sans validation Fusion. Le diamètre de via est calculé avec les anneaux
Fusion pour le perçage de classe ; changer ensuite ce perçage demande un
nouveau contrôle. La géométrie existante n'est pas redimensionnée.

Dans KRT, utiliser les paramètres des classes, désactiver **Clearance ceiling**,
choisir **Escalation off** et vérifier le résumé des dimensions. Ne pas réutiliser
une valeur manuelle du précédent routage sans la contrôler.

Validation disponible : `output/regles_cube_pcb1/`. KiCad 10.0.7 et le lecteur
KRT 0.23.0 retrouvent les quatre paramètres sur les 51 nets. DRC : 185 violations
et 31 éléments non connectés (avant transfert : 195 et 31) ; les 22 erreurs
de largeur deviennent visibles grâce aux minima de classes. Ce n'est pas une
carte validée pour fabrication. Le rapport détaille les catégories, notamment
les bibliothèques externes manquantes. Aucun nouveau routage exécuté.

```powershell
python -X utf8 tools/regles_fusion_kicad.py inputs/cube_pcb1/original.brd inputs/cube_pcb1/route.kicad_pcb inputs/cube_pcb1/source.kicad_pro --output .local/nouvelle_copie --name cube_pcb1
```

La sortie doit être vide. Le vérificateur facultatif
`tools/verifier_regles_kicad.py` s'exécute avec le Python de KiCad et l'option
`--krt CHEMIN_DU_PLUGIN` ; il contrôle la lecture réelle sans router.

## Empilements 2, 4 et 6 couches

Le transfert de règles accepte les empilements ordinaires de 2/4/6 couches et
refuse les vias borgnes/enterrés. Le retour associe les couches par ordre physique
déclaré dans `layerSetup`, avec contrôle du nombre et des noms. Les commandes
des couches internes emploient leur nom source, dont l'ULP vérifie l'existence.
**Retour 4/6 couches : préparation uniquement**, jusqu'à validation dans Fusion.
Les tests 4/6 couches sont synthétiques ; ils ne constituent pas un essai réel.
La génération des VIA reste inchangée en attendant le diagnostic causal.

## État actuel — problème de vias ouvert

Le cas cube_pcb1 attend **606 segments et 117 vias, 47 nets** ; 88 composants
et 288 pads concordent. L'utilisateur a exécuté l'ULP : son export contient
**599 segments cuivre et aucun via**. Aucun message d'erreur n'a été remarqué.
La relecture hors Fusion réussissait, mais elle ne simule pas son interpréteur.
La cause exacte de l'absence des vias reste à établir ; ne pas considérer
la génération réussie comme une validation de l'import.

Un [test d'un seul via sur une copie](output/diagnostic_via/README.md) est préparé.
Les preuves et limites sont dans [le diagnostic](docs/DIAGNOSTIC_VIAS.md).
Le générateur de vias n'a pas été corrigé sur une hypothèse non vérifiée.

## Contenu

- `tools/` : convertisseur et vérificateur Python, bibliothèque standard uniquement.
- `inputs/cube_pcb1/` : copies des deux sources fournies par l'utilisateur.
- `output/routage_cube_pcb1/` : ULP, commandes d'audit et rapports de contrôle.
- `docs/` : contexte, décisions, état réel, inventaire des sources et historique.
- `AGENTS.md` : règles pour les futures tâches.

## Reproduire les livrables

Depuis la racine du dépôt, avec Python 3 :

```powershell
python tools/kicad_routage_vers_fusion.py inputs/cube_pcb1/route.kicad_pcb inputs/cube_pcb1/original.brd --output output/routage_cube_pcb1
python tools/verifier_script_routage.py output/routage_cube_pcb1
```

Ces commandes écrivent uniquement les livrables locaux et leurs rapports.
Le générateur enregistre les chemins absolus et les SHA-256 des sources. Après
déplacement du dépôt, régénérer le rapport avant d'exécuter le vérificateur.

Pour reprendre le projet, lire [PROJECT_CONTEXT](docs/PROJECT_CONTEXT.md),
[DECISIONS](docs/DECISIONS.md), puis [STATUS](docs/STATUS.md).

## Parcours automatique Fusion ↔ KiCad

Le plugin propose « Préparer la carte et ouvrir le dialogue KRT » : laisser le
BRD vide pour exporter le PCB actif de Fusion, ou sélectionner un BRD existant.
Il crée une copie, transfère les règles, puis ouvre sa carte dans un nouvel
éditeur et affiche la boîte de dialogue native KiCad Routing Tools. Choisir
les nets, le routage et les paramètres dans KRT, puis démarrer le routage.
La passerelle ne lance aucun routage à cette étape et n'impose pas les options
CLI du précédent parcours. Fermer KRT permet aussi d'inspecter la carte d'abord.
Les contrôles avant retour Fusion restent actifs, quels que soient les choix KRT.
L'éditeur initial et ses modifications restent ouverts. Le plugin KiCad Routing
Tools complet doit être installé. Si un dialogue KiCad de démarrage retarde le
chargement plus d'une minute, ouvrir KRT avec son bouton après l'avoir fermé.

« Appliquer la carte ouverte dans Fusion » capture les modifications KiCad,
relit la cible Fusion, contrôle les dimensions et le DRC KiCad, puis prépare
l'ULP. Le compagnon conserve un BRD avant application, contrôle l'identité et
l'empreinte du contenu, exécute le retour et le DRC Fusion, et conserve un BRD
après application et le rapport. Il n'enregistre pas le document cloud Fusion.
Les erreurs DRC, connexions restantes et dimensions insuffisantes bloquent
l'application automatique. Un délai dépassé exige de vérifier l'état de Fusion
avant une nouvelle tentative. Les modes manuels restent disponibles.

Installer le dossier `PasserelleKiCad` produit par `tools/build_plugin.py` dans
`%APPDATA%/Autodesk/Autodesk Fusion 360/API/AddIns/`, puis démarrer ce complément
via Scripts et compléments. Les échanges utilisent des fichiers locaux sous
`%LOCALAPPDATA%/PasserelleFusion`, sans serveur réseau. Le PCB cible doit rester
actif pendant l'opération. Retour automatique limité aux deux couches et aux
restrictions du convertisseur (zones, arcs, correspondance des contacts).

Validation du 12 octobre 2026 : 43 tests réussis et routage réel sur copie de
cube_pcb1_unrouted.brd : 635 segments, 124 vias, zéro non-connecté. Toutes les
largeurs de pistes passent ; six vias KRT sont trop petits pour leur classe.
37 erreurs DRC subsistent. Le résultat est destiné au diagnostic, son retour
automatique est refusé. Ceci ne constitue pas une validation de fabrication.
La recette native du compagnon a réussi sur une copie dédiée (ULP, SCRIPT,
exports avant/après, DRC terminé). Elle relève 86 erreurs, dont 8 Air Wire :
ce résultat valide l’enchaînement, pas la conformité. Le parcours utilisateur
refuse cette carte avant écriture. Voir docs/HISTORY/2026-10-12_automatisation.md.


## Import de fichiers BRD et FBRD

Le sélecteur du plugin accepte les deux formats. Un seul fichier suffit : les
règles modernes sont lues lorsqu'elles y figurent. Un export EAGLE qui les a
supprimées ne permet pas de retrouver le minimum et la préférence distincts.
Le parcours automatique depuis Fusion utilise toujours cet export EAGLE.

`tools/fusion_source.py` constitue le module traducteur séparé. Il produit un
BRD normalisé pour l'importeur, conserve le fichier original et le XML embarqué,
et écrit `rapport_source.json`. Le module `regles_fusion_kicad.py` interprète
ensuite les règles : largeurs modernes globales, par classe ou signal exact,
avec minimum et préférence distincts. Les catégories non traduites sont
inventoriées dans `rapport_regles.json` et signalées dans le dialogue.

Périmètre FBRD validé : quatre exemples en 2/4 couches, vias traversants,
numérotation ancienne ou étendue, arcs de pistes. Les cas non reconnus sont
refusés. Les caches de cuivre sont omis : recalculer et contrôler les zones.
Les graphismes complexes peuvent différer de l'export Autodesk ; le masque
local à décalage explicite et l'empilement physique détaillé ne sont pas
transférés. Ces limites sont affichées ; l'import n'est pas une validation de
fabrication. Voir `docs/HISTORY/2026-10-12_largeurs_min_preferred.md`.

Validation : `D:/kicad/bin/python.exe -B -m unittest discover -s tests -q`.
Le traducteur peut également être exécuté avec ce Python :
`python tools/fusion_source.py carte.fbrd dossier_neuf`.

Les minima d'anneau sont transférés dans des règles KiCad distinctes par couche pour les pastilles traversantes métallisées et les vias. Le minimum global prend la plus petite valeur applicable ; les contraintes spécifiques figurent dans le .kicad_dru, à conserver avec le projet. Le rapport annular_minima détaille leur portée. Le calcul des diamètres de vias reste inchangé ; les pourcentages/maxima des anneaux de pads ne sont pas traduits et la géométrie existante reste inchangée.


### Avertissements au retour vers Fusion

Les contacts cuivre sans jonction explicite ne bloquent pas la production de
l'ULP. Ils restent sans raccord supplémentaire ; le plugin affiche un
avertissement et conserve le détail dans `diagnostic_jonctions.json` et
`rapport_conversion.json`. Le vérificateur contrôle le contenu du livrable,
sans certifier la connectivité ni le DRC Fusion. Les erreurs empêchant une
conversion valide restent bloquantes.

## Version du plugin

Le titre affiche `Passerelle Fusion ↔ KiCad — r<numéro> · <hash>`.
Le numéro est le nombre de commits accessibles depuis le commit source ; le hash
identifie ce commit sans ambiguïté entre branches. Chaque nouvel assemblage prend
la version du commit utilisé. Un plugin déjà installé conserve sa version jusqu'à
sa mise à jour. Une source executable modifiée affiche aussi `modifié`.

Pour assembler un `git archive`, utiliser :
`python tools/build_plugin.py <dossier_neuf> --version-repo <dépôt_source>`.
Le hash exporté dans l'archive détermine la révision ; le HEAD actuel du dépôt
source n'est pas utilisé à sa place. `_version.json` est embarqué dans le ZIP ;
Git n'est pas nécessaire sur le poste KiCad. Hors paquet, le titre indique
`développement (non assemblé)`.

## Source Fusion pendant la session

Le dialogue conserve la source sélectionnée tant que le même éditeur PCB reste
ouvert, y compris si vous fermez puis rouvrez le plugin. Effacer le champ est
également mémorisé. Un nouvel éditeur PCB repart avec un champ vide ; aucune
sélection n’est enregistrée sur disque.

Le retour présente un résumé et les contacts non résolus éventuels. Le bouton
**Détails** ouvre la notice contenant les avertissements complets du transfert.
