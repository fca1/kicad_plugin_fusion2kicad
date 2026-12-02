# Branche november — retour Fusion par Python

Développement local pour Fusion 2707.1.23, Python natif 3.14.7. Les méthodes Electronics de novembre
sont en préversion ; cette branche ne constitue pas une version de production.
Le plugin R76 installé n'est pas remplacé par ce travail.

## Parcours intégré — R96

1. Assembler le dépôt avec `tools/build_plugin.py` : le paquet KiCad et le
   complément Fusion `PasserelleNovember` sont produits ensemble.
2. Préparer le retour depuis la carte KiCad : `retour_fusion.json` et
   `controle_november.ulp` accompagnent le rapport et le RUN de secours.
3. Dans le PCB cible de Fusion, lancer le complément `PasserelleNovember`,
   choisir `retour_fusion.json` et confirmer la cible affichée.
4. Le complément exige le reçu ULP OK, génère un SCR temporaire puis le lance
   par un seul `SCRIPT` dans un lot API avec arrêt/rollback activés. Il relit
   ensuite la géométrie et écrit `application_november.json`, sans sauvegarder.
   Après une erreur avec rollback annoncé, il relit également le cuivre et
   les contacts initiaux avant de confirmer leur restauration.
5. Vérifier le DRC natif ; la relecture géométrique ne le remplace pas.

La lecture du cuivre effectif par couche reste faite par l'ULP : les propriétés
Python de Pad/Smd consultées ne remplacent pas toutes les valeurs dépendant des
règles. L'utilisateur n'a plus de commande RUN à copier dans le parcours Python.
Le complément vérifie un reçu dans un répertoire temporaire neuf et le détruit
après usage. Un reçu absent, altéré ou non OK interdit toute application.

## Intégration du 2 décembre 2026

Le moteur du complément utilise maintenant le SCR automatique par défaut.
Commit code `d3de45a`, paquet R96 construit depuis son archive Git (dirty=false).
Le SCR n'est créé qu'après le reçu ULP OK dans un répertoire temporaire neuf ;
il est supprimé après retour de l'appel natif. Aucun repli automatique vers le
lot API détaillé lent. Le journal conserve mode, nombre de commandes, empreinte
SHA-256 du SCR, durée d'application et verdict de relecture ; l'interface ne
l'écrase plus avec un résultat incomplet.

Validation réelle du moteur intégré sur copies : refus ULP sans mutation,
application et rollback sur petit cas avec remplacement de zone, application
complète en **8,603 s** (9,421 s avec garde et relecture), puis rollback complet
provoqué et relu en **8,287 s**. Composants, contacts et nets intacts. Le contrôle
postérieur à une application réussie ne prétend pas annuler rétroactivement
celle-ci ; un écart donne un résultat non validé.

Paquet local : `.local/november-scr-d3de45a-package/november_scr_bundle.zip`.
Il contient `passerelle_fusion` (KiCad) et `PasserelleNovember` (Fusion).
L'installation R76 n'a pas été remplacée. La fenêtre du complément et le DRC
restent distincts des essais automatisés du moteur. Suite générale : 105 tests
en 146,125 s, 104 réussis et un ignoré ; six tests ciblés novembre réussis.

## Historique des validations précédentes

Sur une copie importée avec `createElectronicsImportOptions`, Fusion 2707.1.23
retourne `success=false`, `rolledBack=true` pour une commande inconnue au milieu
d'un lot. En revanche, `RUN` d'un ULP contenant `exit(1)` retourne `success=true`
et `rolledBack=false`. Le code de sortie ULP n'est donc jamais traité comme un
certificat de validation du lot. Les sondes committées sont dans `tests/fusion/`.

Les essais natifs sur copies minimales ont validé deux pistes et un via
(14 commandes), puis une zone ajoutée (22 commandes), avec relecture des objets
réels. Une commande volontairement inconnue en fin de lot provoque un rollback ;
le relevé du cuivre après annulation est identique au relevé initial.

La suite automatisée avant le dernier ajustement compte 103 tests : 102 réussis
et un ignoré. Les cinq contrôles propres à novembre ont ensuite été relancés avec
succès, dont la précision native, l'absence de reçu et le cycle de vie réel de la
mémoire interprocessus. Le remplacement d'une zone existante a réussi avec 23
commandes et relecture native après le dernier changement.

Le fixture complet cube_pcb1 contient 608 segments et 117 vias. L'essai en lot
unique a été interrompu après une longue attente, sans résultat final. Le mode
diagnostic commande par commande a terminé les 1 174 commandes générées, plus la
confirmation initiale, en 1 944 secondes environ. Toutes les commandes ont réussi,
mais la relecture a refusé la largeur 1,388001 mm du raccord N$18. Une sonde isolée
sur copie a établi que Fusion la représente par 1,388 mm : `Units.u2mm(1)` vaut
0,000003125 mm et `Units.mm2u(1.388001)` vaut 444160. La comparaison décimale à six
chiffres était donc incorrecte. Les clés de largeur utilisent désormais les unités
natives. Le rejeu du net N$18 avec ses 16 pistes résultantes passe ; le test
unitaire refuse toujours un écart d'une unité native.

Le parcours complet n'a pas été rejoué après cet ajustement : la carte complète
n'est pas déclarée validée. Le diagnostic utilise des transactions séparées ; il
ne valide pas l'atomicité du lot complet et n'est jamais utilisé par le complément
produit. La lenteur de l'application native est observée, sa cause interne reste
indéterminée. Ne pas répéter automatiquement un appel après délai MCP dépassé :
il peut continuer dans Fusion. Les copies de test ont été fermées sans sauvegarde ;
le document vide initial a été réactivé.

Un paquet local est assemblé depuis l'archive Git du commit `bc4781a`, dans
`.local/november-bc4781a-package`. Il contient le plugin KiCad et le complément
Fusion. Aucun remplacement du plugin installé ni publication n'a été effectué.
La fenêtre du complément et le parcours complet via le bouton KiCad ne sont pas
validés par ces essais du moteur. La branche reste expérimentale.

## Vérification et limites

Les erreurs natives du lot demandent arrêt et rollback. La relecture Python est
postérieure au lot : un écart de géométrie est signalé, sans prétendre que le lot
déjà réussi a été annulé. Elle compare la couverture des axes de pistes dans les
deux sens, les vias, les contours/réglages de zones et l'intégrité des composants,
contacts et nets. Les PCB autres que deux couches sont refusés.

La mémoire du champ source KiCad est conservée uniquement en RAM par un petit
processus auxiliaire Windows, lié au PID et à la date de création de l'éditeur.
Le canal local est authentifié avec une clé dérivée du jeton IPC. La fermeture
de l'éditeur termine l'auxiliaire ; aucune préférence de source n'est écrite sur
disque. Les éditeurs simultanés et les redémarrages restent isolés. Les tests
exercent réouverture, effacement volontaire, isolation et fin du processus.

## Sources consultées

- RAG Fusion actualisé au 1er décembre 2026, puis documentation officielle :
  https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/ElectronicsCommands_UM.htm
- Introduction API Electronics :
  https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/ElectronicsIntro_UM.htm
- ImportManager et signatures `adsk.electron` lus dans les bibliothèques
  de Fusion 2707.1.23 réellement installé, session native confirmée par MCP.
- UL_VIA, diamètre effectif et brut :
  https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-VIA.htm


## Comparatif préalable du 2 décembre 2026

Le SCR automatique a validé la carte complète en 8–9 secondes sur deux copies.
Le lot API complet a été interrompu avec fermeture de Fusion après non-réponse.
Le rollback provoqué est vérifié dans les deux modes. Voir
[le comparatif détaillé](COMPARATIF_NOVEMBER.md). Le complément était encore inchangé à l'issue de ce comparatif ;
l'intégration R96 décrite plus haut est postérieure.

## Validation graphique du 2 décembre 2026

R96 nécessitait une correction de l’identifiant de commande. Le paquet R99 (5652319)
a validé le retour complet via les fenêtres KiCad 10.99.0-7102 et Fusion 2707.1.23
sur copies, avec reçu ULP et relecture conforme en 9,572 s. Source mémorisée dans
la même session, effacée après redémarrage de KiCad. R76 reste installé.
Voir [le compte rendu](HISTORY/2026-12-02_validation_ui_november.md).

