
## 11 octobre 2026 — Échange PCB Fusion / KiCad / autorouteur

Demande : conserver le schéma Fusion sans modification et transférer nets, empreintes, pads et placement pour améliorer le routage. Étude documentaire uniquement ; aucune conversion ni installation réalisée, aucune supériorité du résultat d'autoroutage démontrée.

Voie proposée : exporter le PCB Fusion au format EAGLE 9.x .brd XML, importer le PCB seul dans KiCad, puis utiliser si souhaité l'échange Specctra .dsn vers Freerouting et .ses pour le retour dans KiCad. KiCad fournit un routeur interactif ; Freerouting est un autorouteur externe. Le format BRD contient la conception PCB ; DSN est destiné à l'échange de données de routage. Contrôler pads/nets, placement, couches, contour et règles après import. Ne pas promettre un aller-retour natif KiCad vers Fusion.

Alternative documentée : liaison EAGLE/Fusion vers Freerouting avec ULP DSN et retour par script EAGLE ; compatibilité avec la version Fusion locale à tester sur copie avant application. Aucun choix de migration décidé par l'utilisateur.

Preuve locale limitée : l'en-tête de output/IHM/verification/interface_rgb666_apres_X2.brd est XML EAGLE version 9.7.0 ; import KiCad non essayé.

Sources :
- https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/How-to-open-Fusion-PCB-project-in-EAGLE.html
- https://dev-docs.kicad.org/en/import-formats/eagle/
- https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html
- https://www.freerouting.org/freerouting/using-with-eagle
- https://github.com/freerouting/freerouting/blob/master/docs/integrations.md

## 11 octobre 2026 — Précision : KiCad Routing Tools

L'utilisateur utilise KiCad Routing Tools et demande un aller-retour comparable à Freerouting. Projet identifié : https://github.com/drandyhaas/KiCadRoutingTools ; README consulté : https://raw.githubusercontent.com/drandyhaas/KiCadRoutingTools/main/README.md . Fonctionnement documenté sur fichiers .kicad_pcb, en plugin et CLI. Aucun retour Fusion/EAGLE ou export SES prêt à l'emploi identifié dans la documentation consultée (pas preuve exhaustive d'absence).

Proposition de faisabilité, non réalisée : importer le BRD Fusion dans KiCad, router avec KiCad Routing Tools en conservant les empreintes/pads/placements, puis développer une passerelle ramenant pistes et vias vers une copie du BRD d'origine ou un script Fusion. Vérifier correspondance nets par noms et contacts composant/pad, repères/transformations et couches ; gérer explicitement routage existant et reroutage, trous/dimensions des vias, arcs et zones. Commencer par pistes et vias simples, conserver les polygones Fusion et les recalculer. Contrôle de connectivité et DRC après retour. Le schéma reste inchangé. Aucun développement, installation ou import effectué ; accord explicite requis avant création du convertisseur selon AGENTS.md.

11 octobre 2026 — L'utilisateur indique avoir exporté un DSN et demande si Fusion le comprend. Réponse documentaire : pas d'import natif Specctra DSN répertorié dans les formats Fusion ; le plugin Freerouting Fusion exporte DSN puis réimporte un script de pistes/vias, pas le DSN directement. Conserver le .kicad_pcb routé pour le retour depuis KiCad Routing Tools. Origine, chemin et contenu du DSN utilisateur inconnus, fichier non examiné. Aucun import ni modification CAO réalisé.
Sources : https://help.autodesk.com/view/fusion360/ENU/?guid=TPD-SUPPORTED-FILE-FORMATS ; https://raw.githubusercontent.com/freerouting/freerouting/master/docs/integrations.md .

## 11 octobre 2026 — Script de retour du routage cube_pcb1 généré

Autorisation utilisateur explicite : « voici le fichier pour faire le script concernant les pistes et les vias », puis fourniture du BRD original. Sources : C:/Users/frant/Downloads/cube_pcb1/cube_pcb1/cube_pcb1.kicad_pcb et C:/Users/frant/Downloads/cube_pcb1.brd.

Réalisé : générateur tools/kicad_routage_vers_fusion.py, vérificateur tools/verifier_script_routage.py et livrables output/routage_cube_pcb1/. Le lanceur cube_pcb1_pistes_vias.ulp contrôle la carte cible, génère un .scr adapté aux constantes de couches du moteur Fusion et l'exécute lorsque l'utilisateur lance l'ULP. Rien n'a été appliqué dans Fusion pendant cette tâche ; aucun commit de déploiement. Avant une future application par l'agent, respecter la règle de commit préalable.

Contrôles : 88 composants et 288 centres de pads/netlist concordants ; quatre trous NPTH Ø2 concordants. Transformation X_Fusion=X_KiCad-38,5011 ; Y_Fusion=136,0036-Y_KiCad. Bijection des nets par tous les contacts ; notation ~{CMD_RESET} convertie en !CMD_RESET sans renommer le net Fusion. Original : 112 segments cuivre, un via, 84 airwires. KiCad : 606 segments, 117 vias, 47 nets routés ; 38 segments originaux ne sont plus présents à l'identique. Le script remplace le routage de ces 47 nets, sans composants, schéma ou attributs modifiés.

Relecture du corps des commandes de l'ULP : tous les segments/vias correspondent aux objets KiCad pour nets, coordonnées, couches, largeurs et perçages ; simulations de numérotation Bottom 16/64/304 réussies. Ce contrôle ne compile pas l'ULP et ne remplace pas le DRC Fusion. ULP non exécuté, DRC non exécuté. Aucun fichier source utilisateur modifié.

Limites documentées : les options de fabrication KiCad capping/filling de deux vias (DRIVE_IRQ à 64,0989/27,2036 mm ; MEAS_MOT+ à 14,6989/22,2036 mm dans Fusion) ne sont pas transférées. L'ouverture forcée du masque du via original CHARGE+ est conservée ; autres règles/masques restent ceux de Fusion. Empreintes SHA-256 et géométries dans rapport_conversion.json ; contrôles dans verification_script.json ; instructions dans README.md du livrable.
