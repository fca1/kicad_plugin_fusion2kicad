# Passerelle Fusion ↔ KiCad

Plugin IPC pour importer une carte Autodesk Fusion Electronics BRD/FBRD dans
KiCad, la router avec l’outil de votre choix, puis rapporter les pistes, vias
et zones prises en charge vers Fusion. KRT est facultatif et indépendant :
la passerelle ne le recherche, ne l’importe et ne le lance pas.

## Installation

Prérequis : KiCad avec API IPC activée, sa CLI et un interpréteur Python.
Validation sur KiCad 10.0.7 et serveur IPC réel 10.99.0 ; la version finale de
KiCad 11 restera à vérifier. Le plugin ne dépend plus de `pcbnew`/SWIG.
Les dépendances `kicad-python`, `wxPython` et `Shapely` sont déclarées dans
`requirements.txt` et installées par KiCad dans son environnement de plugin.

Depuis un clone Git :

```text
python tools/build_plugin.py dist
```

Choisir une destination neuve. L’assemblage produit `dist/passerelle_fusion`
et une archive ZIP. Copier ce dossier sous `Documents/KiCad/<version>/plugins/`
sous Windows, **pas** dans `3rdparty/plugins` (ancien système SWIG).
Archiver l’ancien paquet `3rdparty/plugins/passerelle_fusion` hors des dossiers
de plugins pour éviter deux boutons. Activer l’API dans les préférences,
sauvegarder les cartes et redémarrer l’éditeur. Le bouton apparaît après
préparation de l’environnement Python par KiCad.

## Utilisation

1. **Source Fusion** : sélectionner le fichier `.brd` ou `.fbrd`.
2. **Préparer vers KiCad — ouvrir la carte** : importer la source et ses règles
   dans une copie ouverte dans un nouvel éditeur. Router séparément avec
   l’outil de votre choix.
3. **Préparer depuis KiCad — générer le retour Fusion** : ouvrir la passerelle
   dans l’éditeur de la carte routée, sélectionner la même source et préparer l’ULP.
4. **Copier la commande RUN** : coller puis exécuter cette commande dans le PCB
   cible Fusion. L’ULP vérifie la cible puis applique le routage pris en charge.
   Contrôler le remplissage, les chevelus et le DRC dans Fusion.

Sans source valide, les préparations sont grisées. La source propose son dossier
parent pour les résultats ; une destination choisie manuellement est conservée.
Les sélections restent en mémoire pendant l’ouverture du dialogue. Fermer puis
relancer le plugin IPC remet les champs à zéro ; aucune sélection n’est stockée
sur disque. **Copier le résultat** copie le texte du résumé.

Chaque opération crée un dossier neuf avec instantanés et rapports. Le retour
capture les modifications non enregistrées par IPC, sans sauvegarder ni renommer
l’original. Le RUN remplace le routage des nets concernés, sans modifier les
composants, les pastilles ou les nets logiques. Aucun complément Fusion n’est
requis ; aucune exécution automatique dans Fusion n’est fournie.

## Avertissements et limites

- Les contacts cuivre sans jonction sûre produisent un avertissement non bloquant.
  L’ULP est fourni et les contacts restent sans raccord supplémentaire. Voir
  `diagnostic_jonctions.json` et `rapport_conversion.json`.
- Un raccord sous le minimum est admis seulement si tout son cuivre est recouvert
  par les cuivres source et cible. Les exceptions figurent dans `covered_neckdowns`.
  Des erreurs Copper Width peuvent subsister dans Fusion : vérifier le DRC.
- Vias traversants uniquement ; arcs de pistes non pris en charge. Retour réel
  4/6 couches non validé : mode préparation seulement.
- Zones pleines : au plus une par couche, contour droit sans trou, connexions
  directes et paramètres pris en charge. Si la couverture est dépassée, l’ULP
  des pistes/vias est fourni avec avertissement, sans transfert des zones ; les
  zones Fusion restent conservées. Fusion recalcule le remplissage.
- Le RUN revalide les anciennes classes nommées et les formes de cuivre ; les
  emplacements de classe sans nom sont ignorés. Les règles modernes ne sont pas
  accessibles par ULP : repréparer le retour si elles changent, puis vérifier le DRC.
- Les règles non traduites et les majorations conservatrices sont consignées.
  Les options de fabrication capping/filling des vias ne sont pas transférées.
- Format TRS KiCad 10.99 : échelle unité seulement ; `flip yes` et les changements
  d’échelle sont refusés. Aucune transformation de cuivre implicite.

La relecture indépendante de l’ULP contrôle les objets et la conservation des
axes source par net, couche et largeur ; elle ne remplace pas la compilation,
l’application et le DRC dans Fusion. Les erreurs empêchant une conversion valide
restent bloquantes.

## Migration IPC et validation

Cette publication reprend le code de la version locale r68, commit
`d280289bcf45295826c078e3490bd6f5389999ae`, incluant les corrections r67.

IPC : identification de l’éditeur et de ses exécutables, carte courante, capture
native des modifications non enregistrées. CLI : import BRD avec la même
installation KiCad. Fichiers : transfert des règles vers les copies PRO/DRU et
conversion/relecture ULP. Le projet vierge reprend les valeurs de KiCad 10.0.7 ;
les paramètres Fusion pris en charge les remplacent. Shapely remplace le retrait
géométrique SWIG. Aucun import `pcbnew` dans le code distribué.

`tools/verifier_regles_kicad.py DOSSIER --name NOM --socket ADRESSE_IPC`
contrôle les quatre valeurs effectives de classe par net dans la copie ouverte.
Ce contrôle ne remplace pas les règles DRC personnalisées ni le DRC complet.

Validation locale : 81 tests réussis ; environnement neuf sans `pcbnew` :
16 tests réussis et un oracle SWIG volontairement ignoré. Le test IPC réel sur
10.99 couvre une modification non enregistrée, la copie native, l’ULP généré
et relu, l’import et les 51 × 4 valeurs effectives de classes. Les originaux
restent inchangés. Les cartes et jeux d’essai privés ne sont pas distribués.

Références : [remplacement de SWIG](https://dev-docs.kicad.org/en/apis-and-binding/pcbnew/),
[plugins IPC](https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/).

## Organisation et version

- `plugin/passerelle_fusion` : interface, manifeste IPC et orchestration.
- `tools` : assemblage, conversion, règles et vérifications.

Le titre affiche `r<numéro> · <hash>` : compteur des commits et révision exacte.
Les historiques local et public étant distincts, leurs numéros diffèrent malgré
un code identique. Les modifications locales ajoutent la mention `modifié`.
Pour assembler une archive Git :
`python tools/build_plugin.py <dossier_neuf> --version-repo <clone_source>`.
La version est embarquée ; Git n’est pas requis dans KiCad.

Le bouton utilise le logo F blanc sur orange / Ki blanc sur bleu ; sources
`logo-source.png` et `icon.png` dans le dossier du plugin.
Ce dépôt distribue uniquement le code et sa documentation, sans cartes utilisateur,
exports de diagnostic ni historiques privés.

## Licence

[MIT](LICENSE).
