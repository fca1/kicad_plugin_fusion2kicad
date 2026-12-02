# Intégration du retour SCR automatique


## 2 décembre 2026 — retour SCR intégré sur november, R96

Accord explicite utilisateur pour intégrer le retour SCR automatique avec reçu
ULP, rollback et relecture. Code committé d3de45a. Le complément génère le SCR
uniquement après un reçu OK frais et le lance par un seul SCRIPT dans un lot
natif stopOnError/rollbackOnError. Aucun repli vers le lot API détaillé.
Après succès, contrôle du cuivre et des identités ; après rollback annoncé,
comparaison au relevé initial avant confirmation de restauration. Le journal
conserve le mode SCR, l'empreinte, la durée et les deux verdicts distincts.

Cinq essais natifs sur copies réussis : refus ULP sans mutation ; petit cas avec
zone remplacée, succès et erreur/rollback ; carte complète, succès en 8,603 s
(9,421 s garde et relecture incluses), erreur/rollback en 8,287 s, cuivre initial
restauré. Composants/contacts/nets intacts. Suite générale : 105 tests, 104 réussis,
1 ignoré, 146,125 s. Six tests ciblés réussis. Aucune sauvegarde de carte.

Paquet R96 issu d'une archive Git propre de d3de45a :
C:/Users/frant/Documents/ChatGPT/script_krt_fusion/.local/november-scr-d3de45a-package/november_scr_bundle.zip
Deux dossiers : passerelle_fusion (KiCad) et PasserelleNovember (Fusion).
Installation R76 non remplacée, aucun push. La mémoire source RAM reste limitée
à la session KiCad. Fenêtre du complément et DRC non couverts par ces essais moteur.
Preuves : .local/integration_scr_20261202/ et .local/integration_scr_tests.log.

Voir docs/NOVEMBER.md du dépôt script_krt_fusion pour le parcours.
