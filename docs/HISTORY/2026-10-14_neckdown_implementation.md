# Neck-down recouvert et corrections de la revue — 14 octobre 2026

## Autorisation et correction de l'analyse

Après la revue, l'utilisateur précise qu'une largeur sous le minimum ne constitue pas un étranglement lorsque le raccord est entièrement recouvert de cuivre du même net. Cette distinction est retenue : largeur de l'objet et section réelle du cuivre sont différentes. L'utilisateur autorise ensuite explicitement : « on fait le neck down, et le reste ».

Le minimum de règle n'est pas abaissé. Une exception de raccord explicitant la topologie Fusion est autorisée sous ce minimum uniquement lorsque la capsule complète est contenue dans le cuivre commun KiCad/Fusion. Les erreurs Copper Width éventuelles ne sont pas approuvées automatiquement. Aucune modification extérieure du cuivre, des pads, composants, nets ou schémas.

## Réalisation

- Recherche dichotomique de largeur au point de raccordement choisi, à partir de la largeur source/minimum effectif, avec preuve géométrique et arrondi vers le bas. Le seuil numérique de recherche de 0,001 mm n'est pas un minimum de fabrication. Les pistes source gardent leurs largeurs.
- Exceptions sous minimum identifiées dans covered_neckdowns : géométrie, preuve, net/couche, largeur source et livrée, minimum, longueur. Avertissement visible dans le plugin et les notices HTTP.
- Le retour utilise le même résolveur modern_widths que l'aller, par net et priorité ; le vérificateur relit indépendamment les minima et les empreintes des sources.
- Conservation indépendante des unions d'axes source par net/couche/largeur, plus les seules liaisons prouvées. Une perte corrélée dans rapport normalisé et ULP est désormais rejetée.
- Audit des contacts cuivre piste/piste sans connexion explicite ; avertissements conservés et non bloquants.
- Accès au dossier de diagnostic après échec, sans réactiver une ancienne commande RUN ni un résultat périmé. Diagnostics également ajoutés au ZIP HTTP lorsqu'ils existent.
- Garde ULP des noms, numéros et largeurs des anciennes classes, vérifié aussi par la relecture du livrable.

## Limite de revalidation avant RUN

La documentation UL_BOARD/UL_CLASS expose les anciennes classes, pas les règles modernes. Le contrôle complet des règles modernes dans le RUN manuel n'est donc pas réalisé : avertissement explicite et nécessité de repréparer si elles changent. Le parcours compagnon conserve son contrôle du SHA256 de l'export BRD courant, incluant les règles, avant application. Aucune fonction ULP fictive n'a été ajoutée et aucune règle n'a été changée.

Références consultées : [UL_BOARD](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-BOARD.htm), [UL_CLASS](https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-CLASS.htm). Vérification native en lecture seule : Fusion 2705.1.30, aucun PCB actif. Aucun RUN ni DRC exécuté.

## Validation locale

77 tests réussis en 100,257 s avec D:/kicad/bin/python.exe -B -m unittest discover -s tests -v. Le dernier ajustement retire la dépendance d'un nouveau test à un rapport utilisateur non suivi dans Git ; ce test est rejoué avec succès. Couverture ajoutée : trois géométries historiques, absence de pont entre nets/couches et à travers un vide, minima modernes par net, perte corrélée, découpage/conservation des axes, garde des classes et dossier d'échec.

Le nouveau traitement est aussi exécuté sur les sources historiques réellement disponibles référencées par output/avertissements_non_bloquants_20261013/rapport_conversion.json. Sortie dans output/neckdown_20261014 : 809 segments après normalisation, 121 vias, une zone, zéro contact non résolu, trois raccords sous minimum entièrement recouverts. C1.2 : 0,545203 mm ; CHARGE- et N$18 : 0,529154 mm. Vérification indépendante réussie ; sources inchangées. Ce résultat n'est pas une compilation ULP ni une validation DRC Fusion.

Les essais intermédiaires ont révélé et corrigé une erreur de syntaxe dans la factorisation du garde des classes et une erreur d'import du vérificateur CLI. La suite finale ci-dessus concerne les versions corrigées. Les assertions historiques attendues ont été adaptées à la nouvelle politique utilisateur ; les refus du mode sans exception sont toujours testés.

## Livraison

Corrections locales, documentation et tests. Préparation d'un paquet depuis archive Git prévue après commit ciblé ; aucune installation, publication ou application PCB dans cette tâche. Les changements documentaires antérieurs restent préservés et hors du commit ciblé. Les sources CAO et résultats privés ne sont pas ajoutés au commit de correction.
