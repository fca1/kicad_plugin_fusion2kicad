# Validation graphique november et mise à jour KiCad — 2 décembre 2026

## Verdict

Le retour complet a réussi sur copies, depuis le bouton du plugin KiCad jusqu’à
la fenêtre du complément Fusion, avec reçu ULP, SCRIPT automatique et relecture
native conforme. R96 avait un défaut d’ouverture ; le paquet effectivement validé
est **R99, commit 56523196517bab38bb3f39efa144011f4c735b98**, assemblé proprement.
R76 reste installé dans KiCad ; aucun remplacement ni push.

## Correction établie avant essai

Dans Fusion 2707.1.23, addButtonDefinition refuse l’identifiant
`epi.passerelle.november.import` avec « RuntimeError: 3: invalid id ».
La même création avec `epi_passerelle_november_import` réussit. La correction est
limitée à cet identifiant et son commentaire. Le banc de validation est committé
(1462bb7 puis 5652319) avant exécution. Le moteur SCR de R96 est inchangé.
Le déclenchement de la commande depuis MCP ne prouvait pas son ouverture réelle :
le gestionnaire Scripts and Add-Ins de Fusion a donc servi pour tous les essais UI.
Aucun défaut général des événements Python Fusion n’est établi.

## Essais réels

- Premier retour complet depuis Scripts and Add-Ins : 1 175 commandes, un seul
  SCRIPT natif, 9,723 s d’application, 9,857 s avec garde/relecture. Succès vérifié.
- Arrêt/relance du complément dans le gestionnaire : sélecteur réouvert ; annulation
  du sélecteur sans application ; relecture indépendante du cuivre conforme.
- Après mise à jour KiCad, R99 testé par une entrée IPC temporaire distincte :
  `com.github.fca1.fusion2kicad.validationnovember`. Le code est celui du paquet R99 ;
  seuls le manifeste de découverte, le nom affiché et les chemins d’entrée/icônes
  distinguent cette installation de test. Manifeste committé f42b4b5 puis d63b7dd.
- Génération réelle du retour depuis le bouton : 608 segments et 117 vias en entrée,
  zéro zone transférée. Capture de la carte ouverte par IPC puis conversion réussie.
- Fermeture/réouverture de la fenêtre dans la même session KiCad : source et dossier
  conservés. Fermeture de l’éditeur puis nouvelle session : les deux champs sont vides.
- Ce nouveau retour est appliqué depuis la fenêtre Fusion à une nouvelle copie :
  1 175 commandes, 9,443 s d’application, **9,572 s garde et relecture incluses**.
  Verdict `verified=true`, 755 pistes natives et 117 vias relus, aucune zone.
  Les découpages/fusions de pistes sont contrôlés par leur couverture géométrique.
- Une deuxième relecture indépendante par le banc a réussi. Les copies Fusion ont
  été fermées sans sauvegarde ; seul le document vide initial non modifié reste ouvert.
  Les copies KiCad ont été fermées. Les empreintes SHA256 des fichiers BRD et PCB
  de test sont identiques aux sources de référence après les essais.

Le lancement externe isolé de R99 a été refusé par le contrôle d’ascendance IPC,
comme prévu ; le test valide utilise ensuite le vrai bouton de KiCad. Le réglage
Windows d’inversion des boutons de souris a été respecté, sans le modifier.

## Mise à jour KiCad 10.99

Ancienne nightly : 10.99.0.5583.g6a6fb7561d. Nouvelle nightly officielle x86_64 :
**10.99.0-7102-g4677421e92**, installée dans D:/KiCad/10.99, contrôlée dans le registre,
par `kicad-cli version --format about` et par l’ouverture réelle du PCB.
Installateur signé KICAD SERVICES CORPORATION, Authenticode valide ; SHA256 :
`3F73A06C6CD07280D146E2F2C4DA9D533B32C36656CC4854825B016EC6BBBC23`.
La tentative sans élévation a échoué (666661) ; l’installation élevée a terminé
avec code 0. KiCad stable 10.0.7 n’a pas été mis à jour. API IPC toujours activée.
Configuration 10.99 et plugin R76 sauvegardés dans .local/kicad_update_20261202/backup.
Le plugin temporaire a été retiré du dossier KiCad et archivé après essais.
Le complément Fusion R99 reste disponible localement, sans démarrage automatique.

## Preuves et limites

Preuves principales :
- .local/validation_ui_r96/application_november.json et after_ui.json ;
- .local/validation_ui_r96/fusion_7454c9acd774/resultat/application_november.json ;
- même dossier : retour_fusion.json, verification_script.json et after_ui.json ;
- paquet propre : .local/november-ui-package/ ;
- installation : .local/kicad_update_20261202/installer-elevated.exit.

Le rollback provoqué et le refus ULP restent couverts par les cinq essais moteur
R96 précédents (.local/integration_scr_20261202/), pas par une nouvelle injection
d’erreur dans la fenêtre. Le DRC Fusion n’a pas été exécuté. La validation concerne
le parcours de retour de cette carte deux couches ; elle ne prouve pas tous les
cas possibles ni un gain de vitesse sur R76. Aucun export aller Fusion vers KiCad
supplémentaire n’a été testé dans cette séance.

Sources de mise à jour : RAG KiCad (instantané du 1er décembre 2026, article Getting
Started lu), puis https://www.kicad.org/download/windows/ et index officiel
https://downloads.kicad.org/kicad/windows/explore/nightlies/ . L’état installé est
celui constaté localement, pas une déduction de l’index documentaire.
