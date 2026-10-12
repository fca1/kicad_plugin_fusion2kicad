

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
