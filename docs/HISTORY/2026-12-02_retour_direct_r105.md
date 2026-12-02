# Retour direct KiCad vers Fusion — R105, 2 décembre 2026

Accord utilisateur : intégrer sur `november` l’envoi direct depuis KiCad, avec
confirmation du PCB cible, protection contre les doubles envois et validation
sur copie avant déploiement. Réalisé et installé : **R105**, commit
`2af015809820109069a999f4ebe3650258ba5ee4` (première intégration `3e24ae3`).
Les installations R99 des deux compléments sont sauvegardées ; R76 est conservé.

## Fonctionnement livré

Dans la fenêtre KiCad : choisir la source Fusion pour la session, cliquer sur
« 3. Préparer depuis KiCad », puis « 4. Envoyer le retour vers Fusion ».
Dans Fusion : le PCB cible doit être actif ; confirmer son nom dans le dialogue.
Le résultat est affiché dans KiCad, sans sélection manuelle de retour_fusion.json.
Le document Fusion n’est pas sauvegardé automatiquement. Contrôler le DRC avant
enregistrement. La mémorisation de la source reste limitée à la session KiCad.

PasserelleNovember fonctionne désormais comme récepteur en arrière-plan ; son
démarrage automatique a été activé dans le gestionnaire Fusion. Il est actif
dans la session courante. Aucun redémarrage complet de Fusion n’a été effectué.
Le lancement du complément ne présente plus le sélecteur manuel de R99.
Le RUN de secours reste disponible dans KiCad.

Le canal local est dans `%LOCALAPPDATA%/PasserelleNovemberDirect`. Une session
porte un identifiant et un jeton aléatoires. La demande contient le chemin du
manifeste, son SHA256 et une échéance de 180 secondes. Les opérations CAO sont
exécutées sur le thread principal via CustomEvent. Sessions absentes ou multiples,
données modifiées, cible changée, commande active et demandes expirées sont refusées.
Le mode de sélection normal `Electron::Group`, observé dans Fusion 2707.1.23,
est autorisé ; le premier prototype le refusait à tort.

La fenêtre KiCad bloque les actions pendant l’attente. Le récepteur prend une
demande avant d’afficher le dialogue, vérifie à nouveau la cible après confirmation,
puis crée exclusivement `envoi_fusion_claim.json` dans le dossier du retour.
Ce marqueur persiste après succès, erreur ou interruption : pas de rejeu automatique
d’un résultat incertain. Une annulation avant application ne crée pas ce marqueur.
Préparer un nouveau retour crée un nouveau dossier et constitue une nouvelle demande.
Le moteur R99 de reçu ULP, SCRIPT transactionnel et relecture géométrique est inchangé.

## Validation avant déploiement

Versions : KiCad 10.99.0-7102-g4677421e92 et Fusion 2707.1.23.
Copies locales dans `.local/direct_validation_20261202` : source.brd et route_ui.kicad_pcb.
Complément KiCad isolé `validationnovember`, complément Fusion isolé
`PasserelleNovemberDirectTest`, chargé par le vrai gestionnaire des compléments.

- 14 tests ciblés passent : canal, annulation, double prise en charge, changement
  de cible, expiration, fichier modifié, réponse illisible et contrôles du moteur.
- Annulation dans le dialogue Fusion : relecture native identique du cuivre et des
  composants/contacts/nets à l’état initial.
- Depuis le vrai bouton KiCad : préparation de 608 segments et 117 vias ; envoi,
  confirmation Fusion, 1175 commandes via un SCRIPT unique ; résultat vérifié
  renvoyé dans la fenêtre KiCad. Durée totale moteur : **9,933 s**, SCRIPT : 9,808 s.
- Relecture supplémentaire indépendante : 755 fils natifs (segmentation Fusion
  différente mais couverture géométrique identique), 117 vias, identité inchangée.
- Second clic sur Envoyer : refus « Ce retour a déjà été pris en charge » ; pas
  de seconde application. Pendant la fenêtre modale, une autre soumission a été
  refusée comme session indisponible : le heartbeat était temporairement suspendu.
- Délai réel de 180 secondes vérifié : fenêtre KiCad libérée, aucune relance.
- Copies fermées sans sauvegarde. Document utilisateur Untitled mécanique conservé,
  `isModified=False`. Aucun DRC Fusion exécuté dans cette tâche.

Preuves : `.local/direct_validation_20261202/verification.json` et
`fusion_5c3c7f570fe3/resultat/application_november.json` dans ce même dossier.
Le rollback n’a pas été provoqué de nouveau dans le parcours graphique ; le moteur
inchangé bénéficie des validations natives antérieures documentées pour R99.

## Limites des tests et diagnostic

Le premier chargement du récepteur via un script MCP produisait un événement valide
mais `fireCustomEvent=False` ; la demande restait en attente. Le chargement par
le gestionnaire natif fonctionne. Ne pas utiliser le lancement MCP comme preuve du
fonctionnement d’un complément persistant. Le helper conserve seulement les relevés
et permet la relecture/fermeture de sa propre copie.

Suite élargie : 113 tests lancés avec D:/KiCad/bin/python.exe, 112 réussis ; le test
IPC headless ne disposait pas de kipy. Relance des 5 tests IPC dans le venv du plugin :
4 réussis, le roundtrip headless expire sur get_footprints après snapshot avec cette
nightly. Ce test n’est pas déclaré réussi ; le parcours graphique réel est validé.
Les premières erreurs sous Python312 externe venaient de pcbnew/wx absents et d’un
GIT_CONFIG_COUNT hérité incohérent ; elles ne sont pas assimilées à des régressions.
Journal de suite : `.local/direct_validation_20261202/tests.log`.

Source documentaire consultée avant conception : collection RAG Fusion, article
complet officiel CustomEventSample (instantané du 1 décembre 2026), puis contrats
natifs Application.registerCustomEvent/fireCustomEvent lus dans Fusion installé.
Référence : https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/CustomEventSample_Sample.htm

## Installation et retour arrière

Paquet assemblé depuis une archive Git propre : `.local/direct-package-v2`.
28 fichiers KiCad et 6 fichiers Fusion comparés octet pour octet après installation,
preuve `.local/installation_direct_20261202/verification_installation.json`.

- KiCad : `C:/Users/frant/Documents/KiCad/10.99/plugins/passerelle_fusion`.
- Fusion : `C:/Users/frant/AppData/Roaming/Autodesk/Autodesk Fusion 360/API/AddIns/PasserelleNovember`.
- Sauvegardes R99 : `.local/installation_direct_20261202/sauvegarde_R99_KiCad`
  et `sauvegarde_R99_Fusion` dans le dépôt script_krt_fusion.
- R76 inchangé : `.local/installation_R99_20261202/sauvegarde_R76` et
  `.local/kicad_update_20261202/backup/passerelle_fusion-R76`.

Après installation : récepteur chargé depuis le chemin installé et R105 confirmé
par API ; requête sans PCB actif refusée avant application. Le complément isolé
Fusion est arrêté, démarrage automatique décoché ; son entrée de test reste inscrite.
Le plugin KiCad isolé a été déplacé hors des plugins ; aucun doublon actif.

Pour revenir à R99 : fermer KiCad, arrêter PasserelleNovember et décocher son
démarrage automatique ; déplacer les deux installations R105 hors des répertoires
de compléments, puis recopier les deux sauvegardes R99 aux chemins ci-dessus.
Relancer les compléments. Ce retour arrière n’a pas été exécuté.
