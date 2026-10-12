# 12 octobre 2026 — Automatisation du parcours

Accord utilisateur « go » pour les deux actions préparer/router et appliquer.
Import/export BRD, règles, lecteur KRT, dimensions, DRC, ouverture de la carte
associée au bon projet et compagnon Fusion local ajoutés. L'original n'est pas
sauvegardé automatiquement. L'ULP automatique prépare sans dialogue de succès ;
les contrôles et les modes manuels sont conservés.

43 tests passent. Essai réel de préparation/routage sur copie : 635 segments,
124 vias, zéro non-connecté ; six vias sur +24V et GND_24V mesurent 0,5/0,3 mm
au lieu de 0,6/0,4 mm. Aucune largeur de piste insuffisante. Ces vias étaient
absents de la source importée : produits par KRT malgré les options strictes.
Cause interne KRT non établie, aucun changement du routeur tiers. DRC final :
37 erreurs. Le contrôle bloque le retour de cette carte. Rapports locaux :
.local/workflow_validation/. Ne pas qualifier ce PCB de conforme.

Compagnon : identité cible, SHA256 du livrable et du nouvel export comparés,
export avant écriture, marqueur après SCRIPT et DRC, absence de relance automatique.
Validation native et installation à consigner après commit. Le simple passage
des tests simulés ne valide ni la compilation ULP ni le DRC Fusion.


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
