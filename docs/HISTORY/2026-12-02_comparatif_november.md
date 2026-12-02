# Comparatif lot API / SCR — 2 décembre 2026

## Périmètre autorisé

« Go pour l’essai comparatif sur la branche november : lot API unique contre SCR
lancé automatiquement, sur une copie, avec mesure du temps et vérification de
l’annulation et du cuivre obtenu. »

Essais dans Fusion 2707.1.23, Python natif 3.14.7. Banc d'essai committé :
`5442058`, `tests/fusion/november_comparison.py`. Moteur comparé inchangé,
issu de `bc4781a`. Aucun changement du plugin installé.

## Méthode

- Chaque essai importe une nouvelle copie locale du même BRD, puis la ferme
  sans sauvegarde. Les documents utilisateur déjà ouverts sont conservés.
- Même reçu ULP préalable, mêmes commandes développées et même moteur de
  vérification. Les empreintes SHA-256 de la source et des commandes sont comparées.
- Mode API : une seule soumission `addRange`, puis un seul `executeCommands`.
- Mode SCR : les mêmes commandes sont écrites dans un fichier SCR ; un seul
  `executeCommands` contenant `SCRIPT 'chemin';` le lance automatiquement.
- Dans les deux modes, `stopOnError=True` et `rollbackOnError=True`.
- Le temps d'application inclut la soumission et la lecture du résultat du lot ;
  il exclut l'import de la copie, le garde préalable et la relecture géométrique.
  Le temps total est également enregistré.
- Le cas normal contrôle la couverture des pistes dans les deux sens, leurs
  largeurs en unités natives, les vias, les zones et l'identité des composants,
  contacts et nets. Les relevés réels avant/après sont conservés.
- L'erreur volontaire est une commande inconnue placée après la première `LINE`.
  Elle survient après le retrait du cuivre concerné, et après la suppression de
  la zone sur le petit cas. La suite des commandes reste présente : aucune
  restauration manuelle n'est exécutée. Le contrôle exige un relevé avant/après
  identique pour constater l'annulation réelle.

Le petit cas comporte deux pistes, un via et le remplacement d'une zone.
La carte complète passe de 112 pistes et un via à un routage attendu de 608
segments avant découpes natives et 117 vias. Le SCR donne 755 segments natifs ;
la couverture géométrique est conforme malgré les découpes/fusions de segments.

## Résultats

| Cas | Lot API unique | SCR automatique |
| --- | --- | --- |
| Petit cas, application | 1,532 s ; cuivre conforme | 0,312 s ; cuivre conforme |
| Petit cas, erreur injectée | 0,373 s ; rollback confirmé | 0,272 s ; rollback confirmé |
| Carte complète, application | Interrompue, résultat non validé | 8,139 s, puis 9,007 s après redémarrage ; cuivre conforme |
| Carte complète, erreur injectée | 2,533 s ; rollback confirmé | 8,832 s ; rollback confirmé |

Le cuivre du petit cas est identique entre API et SCR. Les deux applications
complètes par SCR produisent des relevés identiques (755 segments, 117 vias).
Les erreurs injectées restituent exactement les relevés initiaux dans les deux
modes. Les composants, contacts et nets restent identiques dans les huit essais
terminés. Les sources BRD originales et les copies sont inchangées sur disque.

### Lot API complet interrompu

Début de l'application : 17:43:58, heure de Paris. Windows a enregistré à
17:52:01–17:52:02 les événements 1001/AppHangB1 et 1002/Application Hang pour
Fusion360.exe 2707.1.23.0, indiquant que l'application ne répondait plus et a été
fermée. Aucun `batch_result.json` ni relevé après application n'a été produit.
On ne dispose donc ni d'une durée d'achèvement ni d'un verdict cuivre pour ce lot.
Le journal ne permet pas de distinguer avec certitude la cause interne de la
non-réponse et l'origine de la fermeture. L'agent n'a pas terminé le processus.

Les premiers contrôles après dépassement MCP surveillaient uniquement le fichier
local : son absence de mise à jour ne prouvait plus que le processus tournait.
Les commentaires de progression ultérieurs ont été rectifiés après consultation
du journal Windows. Ne pas utiliser leur durée d'attente comme temps d'exécution.

Fusion a été relancé par son lanceur installé. La liste des récupérations a été
fermée sans supprimer d'entrée ; une récupération `prog_usure_bertin.f3d` datée
17:14 était affichée. Les quatre onglets initiaux, tous annoncés non modifiés par
l'API au début des essais, n'ont pas été réouverts. Le second SCR a été exécuté
sur une nouvelle copie, fermée sans sauvegarde ; Fusion est laissé sur Untitled.

### Conclusion

Le SCR piloté par un seul appel API est la voie favorable sur ce cas : application
complète en 8–9 s, géométrie conforme et annulation réelle sur l'erreur injectée.
Le lot API détaillé reste non validé sur la carte complète. Aucun facteur général
d'accélération n'est calculé à partir d'une exécution qui n'a pas terminé.
La suite logique est de conserver le reçu ULP préalable, de soumettre un SCR
unique avec rollback activé, puis de relire le cuivre. Ce changement du moteur
produit n'est pas réalisé dans le périmètre de cet essai.
Les preuves locales se trouvent dans `.local/comparatif_20261202/` : par essai,
`measurement.json`, `commands.json`, `batch_result.json`, `before.json`,
`after.json` et les relevés d'identité.

## Limites d'interprétation

Ces mesures concernent cette carte et cette version. Elles ne constituent pas
un benchmark général de Python. La durée du mode API comprend aussi l'extraction
des résultats individuels ; elle ne permet pas de localiser seule le coût dans
l'implémentation interne de Fusion. Le rollback est vérifié sur l'erreur injectée ;
aucune garantie universelle sur toutes les erreurs n'est déduite.

La relecture géométrique ne remplace pas le DRC. L'échec ULP `exit(1)` n'étant pas
une preuve d'échec API, le reçu préalable reste nécessaire dans les deux modes.
Le test ne déploie pas le mode SCR dans le complément produit.

## Sources consultées

RAG `fusion`, instantané du 1er décembre 2026 : article API complet et section
SCRIPT du manuel de commandes, puis vérification dans la session native :

- https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/ElectronicsCommands_UM.htm
- https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-S.htm
