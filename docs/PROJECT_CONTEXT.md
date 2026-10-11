# Contexte du projet

Mise à jour : 11 octobre 2026.

## Objet et exigences

Créer une passerelle locale depuis un PCB routé par KiCad Routing Tools vers
le PCB Fusion d'origine. L'utilisateur conserve son schéma et souhaite retrouver
les pistes et vias, sans changer les composants, leurs pads ou leur placement.
KiCad Routing Tools est le moteur utilisé ; Freerouting n'est pas le moteur
retenu. Aucun aller-retour DSN natif dans Fusion n'a été établi.

Le projet a été créé dans le contexte Autodesk puis isolé sous le nom demandé
`script_krt_fusion`. L'utilisateur a demandé l'application de la compétence
`epi-git` pour sa mémoire durable. Les fichiers du dépôt Autodesk restent en place.

## Architecture constatée

- `tools/kicad_routage_vers_fusion.py` analyse le format texte KiCad 10 à nets
  nommés et le BRD XML EAGLE ; compare composants et contacts ; calcule le repère ;
  génère un ULP et des données d'audit.
- L'ULP vérifie la cible puis génère/exécute les commandes `RIPUP`, `LINE`,
  `VIA` et `RATSNEST`, avec les constantes de couches de Fusion.
- `tools/verifier_script_routage.py` relit le corps `printf` du livrable ULP,
  reconstitue les commandes et compare leurs géométries à KiCad.
- `inputs/cube_pcb1/` contient les copies du BRD et du KiCad fournis pour ce cas.

## Cas cube_pcb1

88 composants, 288 pads comparés ; quatre trous NPTH Ø2 mm concordants.
Transformation : X Fusion = X KiCad − 38,5011 mm ; Y Fusion = 136,0036 − Y KiCad.
Aucun miroir de carte supplémentaire. La notation `~{CMD_RESET}` est associée
à `!CMD_RESET` grâce à la bijection des contacts, sans renommer le net Fusion.

Original : 112 segments cuivre, un via et 84 airwires. Résultat à importer :
606 segments, 117 vias, 47 nets. Le routage de ces nets est remplacé en totalité.
Les options KiCad `capping`/`filling` de deux vias ne sont pas transférées.

## Périmètre et limites

Convertisseur initial spécialisé : carte double face, segments droits, vias
traversants ; les cas non pris en charge sont refusés. Pas de zone/arc dans le
fichier reçu. Pas de modification fonctionnelle du code lors de l'isolement Git.
Le résultat n'est pas encore validé par compilation/exécution ULP ni par DRC Fusion.

Sources : [SOURCES.md](SOURCES.md). État réel : [STATUS.md](STATUS.md).
Décisions : [DECISIONS.md](DECISIONS.md).

## Évolution : interface locale et diagnostic des vias

`server.py` et `web/` fournissent une interface française sur 127.0.0.1:8765 :
choix des deux fichiers, options, conversion, relecture et téléchargement ZIP.
Les données restent dans `.local/jobs/`. Six tests HTTP réels couvrent génération,
options et refus. L'essai utilisateur a révélé l'absence de tous les vias :
les mentions précédentes d'absence d'essai sont dépassées. La cause exacte
reste ouverte ; voir DIAGNOSTIC_VIAS.md et la copie de test préparée.
