# Passerelle — 12 octobre 2026

## Autorisations et périmètre

Extraits utilisateur visibles, pas un export intégral :

> Que des vias traversants, car le reste coute trop cher. synthetise tous ce que tu dois faire pour la passerelle

Après la synthèse transfert des règles, retour pistes/vias et PCB 2/4/6 couches :

> go

Après signalement de la connexion Fusion indisponible :

> vas y pour fusion

Le développement proposé est autorisé. L'import manuel dans KiCad et le routage
visuel avec KRT restent le parcours retenu. Pas de publication distante.

## Réalisations et preuves

- Transfert BRD → copie KiCad, endpoint `/api/rules`, formulaire et téléchargements.
- Bijection des 51 nets par contacts, quatre classes, conversion des unités,
  minima effectifs, vias et anneaux, cuivre–bord et distance entre perçages.
- Majoration des clearances hétérogènes documentée ; paramètres non transférés
  inventoriés ; règles personnalisées existantes refusées plutôt qu'écrasées.
- Contrôles 2/4/6 couches, vias traversants seulement. Retour 4/6 couches limité
  à la préparation tant que Fusion n'a pas validé ses couches internes.
- Quatorze tests réussis (dont sept HTTP et deux empilements synthétiques).
- Lecture des 51 × 4 paramètres validée avec KiCad 10.0.7 et KRT 0.23.0.
- `output/regles_cube_pcb1/` contient la copie et les preuves de lecture/DRC.
  PCB identique octet pour octet à la source. 185 violations DRC / 31 éléments
  non connectés, contre 195 / 31 avant. 22 erreurs de largeur nouvellement
  contrôlées par les règles de classe, 14 clearances contre 46 avant.

## Diagnostic Fusion en cours

Connexion du connecteur initialement refusée, puis rétablie après intervention
utilisateur. Fusion ouvert sur Untitled, pas sur la carte originale. Tentative
d'ouverture de la copie via Ctrl+O ; échec d'activation de fenêtre par Computer
Use. Demande à l'utilisateur de fermer le dialogue et ouvrir la copie
`output/diagnostic_via/diagnostic_via.brd`. Le test d'un via, déjà committé dans
0f22524 et vérifié inchangé, n'a pas encore été exécuté à ce stade.

Ne pas présenter les couches comme cause prouvée de l'absence de vias.
Le générateur VIA n'a pas été corrigé sur cette hypothèse.
