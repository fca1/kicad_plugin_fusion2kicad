# Décisions et corrections

## 11 octobre 2026 — Choix de la passerelle

- Demande utilisateur : conserver le schéma Fusion, utiliser le PCB seul pour
  l'autoroutage. KiCad Routing Tools est ensuite précisé comme moteur utilisé.
- Étude initiale : import BRD EAGLE dans KiCad puis conversion du routage de
  retour. Le DSN ne constitue pas à lui seul un retour directement importable
  dans Fusion. Le développement d'une passerelle était une proposition à ce stade.
- Autorisation ensuite reçue : création du script pistes/vias à partir du KiCad
  fourni, complété par son BRD original. Réalisé : convertisseur et ULP généré.
- Choix d'implémentation : remplacer le routage des 47 nets concernés pour
  éviter de superposer les branches existantes au nouveau routage.
- Adaptations établies : inversion du repère Y et translation ; correspondance
  `~{CMD_RESET}` / `!CMD_RESET` prouvée par les contacts ; trous NPTH importés
  comme empreintes dans KiCad ; numérotation des couches résolue par constantes ULP.
- Limites conservées : remplissage et métallisation de surface de deux vias
  non transférés ; aucun DRC ou essai réel Fusion réalisé.

## 11 octobre 2026 — Dépôt autonome et mémoire

- Demande explicite : « met ce projet de script sous git avec le nom script_krt_fusion ».
- Compétence `epi-git` explicitement invoquée ensuite.
- Réalisé : dépôt local autonome voisin d'Autodesk, copie ciblée des scripts,
  livrables et sources du cas de validation ; documentation de reprise.
- Le code Python et le livrable ULP sont conservés sans changement fonctionnel.
  Les rapports sont régénérés depuis les copies locales au nouveau dépôt.
- Mise sous Git et premier commit autorisés par la demande ; aucune destination
  distante demandée, aucun dépôt distant créé et aucune publication réalisée.

Les notes historiques et extraits verbatim sont inventoriés dans SOURCES.md.
