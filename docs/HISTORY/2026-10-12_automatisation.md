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
