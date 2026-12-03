# Passerelle Fusion ↔ KiCad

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
Le résultat indique le chemin des rapports après un échec de préparation.

Le RUN revalide les anciennes classes et les formes des pads. L'ULP ne dispose
pas des règles modernes : si elles ont changé, repréparer le retour et vérifier
le DRC. La revalidation complète des règles modernes au RUN manuel
reste une limite ; elle n'est pas annoncée comme réalisée.

Validation locale : suite de tests avec `D:/kicad/bin/python.exe -B -m unittest
discover -s tests -v`. La compilation et le DRC dans Fusion sont des contrôles
distincts de cette suite.

Retour des pistes et vias routés dans **KiCad**, manuellement ou avec l’autorouteur de votre choix, vers le PCB
d'origine dans **Fusion Electronics**, sans modifier le schéma ou l'implantation.

Projet autonome extrait du dépôt Autodesk le **11 octobre 2026**, à la demande
de l'utilisateur. Le développement local conserve les corrections r67 ; le dépôt public est https://github.com/fca1/kicad_plugin_fusion2kicad.

## Plugin KiCad — interface principale

Le plugin autonome **Passerelle Fusion ↔ KiCad** utilise désormais l’API IPC de KiCad 10/11. KRT est facultatif et indépendant.
Accès : bouton **F orange / Ki bleu dans la barre supérieure**,
ou **Tools → External Plugins → Passerelle Fusion ↔ KiCad**.
La préparation importe une carte Fusion, même si la carte KiCad ouverte
est vide. Le retour capture la carte KiCad ouverte, y compris ses
modifications non enregistrées.

Les étapes sont disposées dans l’ordre du travail :

1. **Source Fusion** : choisir un fichier `.brd` ou `.fbrd` obligatoire et le
   dossier des résultats.
2. **Préparer vers KiCad** : importer la source et ses règles dans une copie.
   Cliquer sur **Copier le chemin du PCB**, fermer le dialogue, puis utiliser
   **Fichier > Ouvrir** dans l’éditeur courant lorsque cette commande est disponible.
   Répondre à la demande native d’enregistrement si la carte courante est modifiée.
   La passerelle ne lance plus de second éditeur. Router ensuite avec l’outil choisi.
3. **Préparer depuis KiCad — générer le retour Fusion** : depuis l’éditeur de
   la carte routée, sélectionner la même source et préparer l’ULP.
4. **Copier la commande RUN** : coller puis exécuter cette commande dans le PCB
   cible Fusion. L’ULP vérifie la cible puis applique le routage ; contrôler le
   remplissage et le DRC.

La zone **Résultat** est en bas du dialogue, avec **Copier le résultat** pour
copier son texte complet. Le bouton Détails a été supprimé ; les notices et
rapports restent dans le dossier indiqué dans le résultat. Aucun accès au PCB
actif de Fusion ni aucune application automatique par un complément n’est fourni.

L'import direct utilise `kicad-cli` de la même installation que l’éditeur, identifié par IPC, dans un
processus séparé. Le rapport de l'importeur est conservé dans `rapport_import.json`
et son journal dans `sources/import.log`. Les erreurs bloquent la préparation ;
les avertissements et les limites du transfert des règles restent affichés.
Référence : [import PCB KiCad 10](https://docs.kicad.org/10.0/en/cli/cli.html).

Chaque opération crée un dossier neuf `fusion_<identifiant>` avec sources,
résultats et rapport. Le projet initial n'est pas enregistré ou écrasé.
La préparation ouvre la copie du projet portant les règles importées.
Fermer les réglages de carte après les avoir validés avant de lancer la passerelle.

Les fichiers Fusion contenant `boardshape` sont acceptés lorsque ses contours
segmentés correspondent aux boucles de segments de la couche Dimension et à ses
découpes ou aux perçages `hole` de la carte/des empreintes (rotation et miroir
compris). Le contrôle utilise une tolérance de 0,003 mm pour la discrétisation
du cache Fusion ; les primitives exactes restent inchangées. La représentation
redondante est omise uniquement après ce contrôle, consigné dans
`rapport_source.json`. Un contour non représenté ailleurs, invalide ou une
représentation non couverte reste bloquant. Le BRD interne et le FBRD source sont
conservés intégralement. Les règles de largeur acceptent également la sélection
unique `class=<numéro>`, en complément de `classes=<numéros>`.

Règle durable : les contours de la couche nommée `Milling` sont transférés sur
`Edge.Cuts`, y compris dans les empreintes. Les lignes/arcs (`wire`) et cercles
sont conservés géométriquement ; les autres primitives restent refusées.
La source Fusion reste intacte et la correspondance est consignée dans le rapport.

Avant l'import, `rapport_preflight.json` regroupe les incompatibilités détectées
par la traduction source et les contrôles indépendants des règles de largeur.
Les objets XML inconnus sont listés ensemble. Ce contrôle ne remplace ni les
vérifications de l'importeur ni le DRC. Après import, chaque affectation de couche
est vérifiée contre les couches déclarées, même lorsque la CLI annonce un succès.
Une couche `UNDEFINED` ou inconnue bloque l'ouverture avec un diagnostic groupé
par composant dans `rapport_import.json`, sans déplacement vers `User.Comments`.

Assemblage : `python tools/build_plugin.py <dossier_neuf>`.
Installer le dossier produit `passerelle_fusion` dans
`Documents/KiCad/<version>/plugins/`, **pas** dans `3rdparty/plugins`.
Le manifeste `plugin.json` enregistre le bouton IPC ; activer l’API dans les
préférences KiCad. KiCad crée son environnement Python et installe
`requirements.txt` (kicad-python, wxPython, Shapely). Archiver l’ancien paquet
SWIG `3rdparty/plugins/passerelle_fusion` hors des dossiers de plugins pour
éviter deux boutons. Ne pas mélanger les fichiers de deux versions.

Validation de migration : KiCad 10.0.7 pour l’import et les tests historiques ;
serveur IPC réel KiCad 10.99.0 pour capture et retour. Cela ne qualifie pas
une future version finale de KiCad 11. PCB 2/4/6 couches,
vias traversants exclusivement ; retour réel 4/6 couches encore non validé.
Les règles personnalisées existantes non vides sont refusées. Les règles Fusion
non transposées et les majorations conservatrices sont détaillées dans le rapport.
Les arcs de pistes restent refusés. Les zones cuivre pleines, au plus une par
couche cuivre, avec contour
droit sans trou, connexions directes et suppression des îlots toujours/jamais,
disposent d'une conversion en polygones électriques Fusion. Sans concurrence
sur une même couche, la priorité KiCad est normalisée au rang Fusion 1.
Si une zone ou le remplacement des polygones source dépasse cette couverture
(zones multiples sur une couche, thermiques, trous, contour source complexe…),
l'ULP des pistes et vias est fourni avec un avertissement : **aucune zone KiCad
n'est transférée et les zones Fusion sont conservées**. Le résultat du plugin
indique cette limite ; le rapport précise son motif et les nombres de zones
source et transférées. Aucun transfert partiel de zones n'est effectué.
Pour les zones prises en charge, le contour, le net, la couche et les paramètres sont transmis ;
Fusion recalcule le remplissage selon ses règles, sans recopier le cuivre en cache
de KiCad. Contrôler ensuite le DRC et la connectivité. Les polygones source
rectangulaires sans arc peuvent être remplacés si chaque net/couche possède une
zone de destination. L'ULP vérifie les contours, largeurs, nets, couches et nombres
sur la cible avant de grouper exclusivement ces polygones pour suppression.
Le SCR public relance l'ULP et ses contrôles au moment de l'application ; le
fichier `.body.scr` est interne et ne doit jamais être lancé directement.
Lors d'un remplacement pris en charge, tout polygone cible absent,
supplémentaire ou de contour différent arrête l'application avant modification.
En conservation des zones, RIPUP laisse leurs contours et paramètres en place ;
RATSNEST recalcule leur remplissage après le retour du routage. Voir la
[référence Autodesk RIPUP/RATSNEST](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-R.htm).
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
`--socket ADRESSE_IPC` après ouverture de la copie préparée ; il contrôle les classes effectives par IPC sans router ni dépendre de KRT.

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

## Préparation indépendante et retour manuel

La passerelle prépare la carte et les règles, puis ouvre un nouvel éditeur.
Elle ne cherche, n’importe et ne lance aucun autorouteur. Lancer séparément
KRT ou un autre outil, puis ouvrir la passerelle depuis l’éditeur de la carte
routée pour préparer le retour. Le RUN ULP reste exécuté manuellement dans Fusion.

## Import de fichiers BRD et FBRD

Le sélecteur du plugin accepte les deux formats. Un seul fichier suffit : les
règles modernes sont lues lorsqu'elles y figurent. Un export EAGLE qui les a
supprimées ne permet pas de retrouver le minimum et la préférence distincts.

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

Le dialogue conserve la sélection pendant son ouverture. Le lancement IPC crée
un processus indépendant : fermer puis relancer la passerelle remet les champs
à zéro. Aucune sélection n’est enregistrée sur disque.

Le retour présente un résumé et les contacts non résolus éventuels. Les notices et rapports contenant les avertissements complets se trouvent dans
le dossier indiqué dans le résultat.

Sans source BRD/FBRD valide, les préparations sont grisées et le dossier des
résultats est vide au départ. Choisir la source propose son dossier parent ;
une destination choisie manuellement est conservée pendant la session. Le
champ Dossier des résultats est juste au-dessus de Résultat et de sa copie.

## Migration IPC depuis r67

- IPC : identité de l’éditeur, version, chemin de ses exécutables, carte courante,
  inventaire des empreintes et copie native incluant les changements non enregistrés.
- CLI : import BRD traduit ; ouverture du résultat dans un éditeur séparé pour
  ne jamais remplacer la carte courante. Le Python du plugin est indépendant
  du Python embarqué SWIG. Aucun import `pcbnew` dans le paquet distribué.
- Fichiers : transfert des règles vers une copie `.kicad_pro` / `.kicad_dru`,
  conversion et relecture de l’ULP. Modèle de projet vierge explicitement issu
  de KiCad 10.0.7 ; les règles Fusion prises en charge remplacent ses valeurs.
- Géométrie : retrait des contours par Shapely, sans `SHAPE_POLY_SET` SWIG.
- KiCad 10.99 : lecture TRS des empreintes à échelle unité. `flip yes` et
  changements d’échelle refusés ; aucune transformation de cuivre implicite.
- `tools/verifier_regles_kicad.py` relit par IPC les quatre valeurs effectives
  de classe par net ; ce contrôle ne remplace pas le DRC personnalisé.

Les anciens contrôles de zones, classes ULP nommées et conservation du cuivre
restent en place. Les exports utilisateur et les cartes ouvertes ne sont pas
modifiés par l’installation. Tests : environnement Python avec les dépendances,
`python -m unittest discover -s tests -v`. Les tests historiques utilisant SWIG
sont des oracles réservés à KiCad 10, jamais des dépendances distribuées.
Pour le test IPC réel isolé, définir `KICAD_TEST_CLI` vers le `kicad-cli` 11/10.99
puis lancer `python -m unittest tests.test_ipc -v` ; seul son serveur temporaire
est arrêté après le test. Le parcours utilise un `KICAD_CONFIG_HOME` temporaire
pour ne pas hériter des préférences et du chargement des compléments de la session
utilisateur ; la variable d'environnement précédente est restaurée à la fin.

Références : [migration SWIG](https://dev-docs.kicad.org/en/apis-and-binding/pcbnew/),
[plugins IPC](https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/),
[format TRS](https://gitlab.com/kicad/code/kicad/-/merge_requests/2614).

Sous Windows (KiCad 10.0.7), l'installation réserve TEMP/kicad/api.sock pour forcer des canaux IPC distincts par processus. Le plugin vérifie que le canal appartient à son éditeur et conserve le contrôle du jeton. Une instance déjà en collision doit être rouverte une fois après sauvegarde. Le témoin est recréé au lancement du plugin si le dossier temporaire a été nettoyé.
Le résultat de préparation affiche seulement l'état, le chemin du PCB et le nombre d'avertissements ; leur détail reste dans la notice README.txt du résultat.
