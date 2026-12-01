# Branche november — retour Fusion par Python

Développement local pour Fusion 2707.1.23. Les méthodes Electronics de novembre
sont en préversion ; cette branche ne constitue pas une version de production.
Le plugin R76 installé n'est pas remplacé par ce travail.

## Parcours prévu

1. Assembler le dépôt avec `tools/build_plugin.py` : le paquet KiCad et le
   complément Fusion `PasserelleNovember` sont produits ensemble.
2. Préparer le retour depuis la carte KiCad : `retour_fusion.json` et
   `controle_november.ulp` accompagnent le rapport et le RUN de secours.
3. Dans le PCB cible de Fusion, lancer le complément `PasserelleNovember`,
   choisir `retour_fusion.json` et confirmer la cible affichée.
4. Le complément contrôle la carte, applique le lot, relit la géométrie et
   écrit `application_november.json`. Il ne sauvegarde pas le document.
5. Vérifier le DRC natif ; la relecture géométrique ne le remplace pas.

La lecture du cuivre effectif par couche reste faite par l'ULP : les propriétés
Python de Pad/Smd consultées ne remplacent pas toutes les valeurs dépendant des
règles. L'utilisateur n'a plus de commande RUN à copier dans le parcours Python.
Le complément vérifie un reçu dans un répertoire temporaire neuf et le détruit
après usage. Un reçu absent, altéré ou non OK interdit toute application.

## Résultats réellement constatés

Sur une copie importée avec `createElectronicsImportOptions`, Fusion 2707.1.23
retourne `success=false`, `rolledBack=true` pour une commande inconnue au milieu
d'un lot. En revanche, `RUN` d'un ULP contenant `exit(1)` retourne `success=true`
et `rolledBack=false`. Le code de sortie ULP n'est donc jamais traité comme un
certificat de validation du lot. Les sondes committées sont dans `tests/fusion/`.

L'essai complet du fixture cube_pcb1 a produit le reçu OK, puis dépassé le délai
MCP de 300 secondes. Fusion est resté occupé, avec consommation CPU, sans rapport
final disponible au moment de ce relevé. La phase exacte du ralentissement n'est
pas encore établie : application native ou collecte/relecture après application.
Une journalisation par phase a été ajoutée pour le prochain essai.
Ne pas répéter automatiquement un appel après délai dépassé : il peut continuer
dans Fusion. Ne pas utiliser cette branche sur une carte de travail avant levée
de ce blocage et validation des zones sur copie.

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
