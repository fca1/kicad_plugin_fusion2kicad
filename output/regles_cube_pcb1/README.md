# Transfert des règles Fusion → KiCad

Ouvrir cube_pcb1.kicad_pro depuis ce dossier extrait. Garder les trois fichiers KiCad ensemble.
La carte est copiée octet pour octet ; les règles du projet sont remplacées par les valeurs Fusion documentées.
Les bibliothèques externes et modèles 3D ne sont pas inclus ; les empreintes sont embarquées dans le PCB.

| Classe | Largeur mm | Clearance mm | Via / perçage mm |
| --- | ---: | ---: | ---: |
| Default | 0.1524 | 0.1524 | 0.5 / 0.3 |
| BIG_POWER | 0.8 | 0.1524 | 0.5 / 0.3 |
| POWER | 0.5 | 0.1524 | 0.5 / 0.3 |
| FSIGNAL | 0.1524 | 0.1524 | 0.5 / 0.3 |

- Clearances par type d’objet différentes : majoration conservatrice à leur maximum 0.1524 mm ; certaines distances seront plus grandes que dans Fusion.
- Largeur de routage choisie = minimum effectif Fusion de chaque classe ; aucune préférence de largeur supérieure n’est déduite.
- Anneaux calculés pour les perçages de classe. Le cuivre existant est inchangé ; des vias redimensionnés nécessitent un nouveau contrôle.
- Dans KRT : utiliser les valeurs des classes, désactiver Clearance ceiling et choisir Escalation off ; vérifier le résumé des dimensions.
- Les règles non transférées sont inventoriées dans le rapport. Validation DRC et essai de routage requis.
- Paramètres différentiels conservés du projet KiCad, non traduits depuis Fusion : ne pas les considérer comme validés. Microvias interdits par la règle dédiée.

54 paramètres Fusion non transférés : voir rapport_regles.json.

Sélectionner une classe dans KRT et vérifier ses valeurs avant de router. La copie ne constitue pas une validation de fabrication.
