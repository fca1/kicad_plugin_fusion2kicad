# 3 décembre 2026 — expiration du test IPC sans interface

## Périmètre autorisé

« Go pour diagnostiquer et corriger le test IPC sans interface qui expire sur KiCad
10.99, sur la branche november. » Correction du test et documentation seulement ;
aucun déploiement des compléments KiCad/Fusion. R105 installé reste la référence.

## Diagnostic établi avant correction

Installation vérifiée : `D:/KiCad/10.99/bin/kicad-cli.exe`, version
`10.99.0-7102-g4677421e92`. Test concerné :
`tests.test_ipc.IpcTests.test_real_headless_roundtrip_and_unsaved_snapshot`.

Le test créait un socket privé mais héritait des préférences KiCad utilisateur.
Le fichier local `AppData/Roaming/kicad/10.99/kicad_common.json` avait
`api.enable_server=true`. Le code KiCad du même commit appelle
`m_plugin_manager->ReloadPlugins()` lorsque cette option est active ; la valeur
par défaut est false. Le serveur demandé explicitement par `api-server` démarre
indépendamment de cette préférence.

Avant correction : expiration reproductible de 10 secondes à des étapes variables
(GetOpenDocuments, GetItems ou SaveCopyOfDocument), test en échec vers 13 secondes.
Un diagnostic limité à des lectures échoue également : un seul client suffit,
et de simples ping cessent de recevoir une réponse après quelques échanges.
Fermer le client de sondage ou augmenter son délai ne suffit pas. La taille des
réponses (92 empreintes, environ 272 ko) ne cause pas ce défaut : les ping échouent
aussi et le client n'impose pas de limite de réception.

Comparaison avec copies de configuration, même serveur et même PCB de diagnostic :

| Configuration | Résultat de 30 ping consécutifs après démarrage |
| --- | --- |
| Profil vierge | Réussi, 0,328 s |
| Section api utilisateur seule, enable_server=true | Expiration, index 7 |
| kicad_common utilisateur copié intégralement | Expiration, index 7 |
| Même copie, section api remplacée par enable_server=false | Réussi, 0,313 s |

Le défaut du banc de test est donc son absence d'isolation des préférences.
Le déclencheur local et le chemin de chargement des compléments sont établis ;
le point de blocage interne de KiCad/du chargement Python n'a pas été démontré.
Ce diagnostic ne prouve ni un défaut du cuivre, ni une panne générale de l'IPC,
ni un défaut de tous les profils ayant l'option activée.

## Correction

Le test crée `kicad-config` dans son répertoire temporaire puis remplace
`KICAD_CONFIG_HOME` uniquement pendant son exécution. Tous ses enfants CLI
héritent de ce profil vierge, notamment les deux serveurs IPC. `addCleanup`
restaure l'environnement même en cas d'échec, avant la suppression du répertoire.
Aucun délai augmenté, aucune requête d'écriture réémise, aucune assertion supprimée.
Le runtime distribué et les préférences utilisateur ne sont pas modifiés par la
correction. Le README décrit cette isolation.

## Validation ciblée

- Parcours complet avant modification du code mais sous profil isolé : succès,
  6,686 s, confirmant expérimentalement la correction envisagée.
- Après modification : les 5 tests de `tests.test_ipc` passent en 7,497 s, même
  lorsque le processus de test hérite du profil activateur du défaut.
- Trois nouvelles exécutions du parcours réel : environnement utilisateur normal
  (6,721 s), profil externe enable_server=true (6,773 s), profil externe désactivé
  (7,819 s). Toutes réussissent ; comparaison complète de `os.environ` avant/après
  confirmant sa restauration à chaque exécution.
- Assertions existantes conservées : ajout non enregistré retrouvé dans la capture
  et le retour, ULP produit, identité du document inchangée, SHA-256 du PCB et du
  projet sources inchangés, import Fusion et 51 affectations de classes relues
  par le second serveur IPC.
- Ce test génère le retour mais ne l'applique pas dans Fusion ; il ne remplace pas
  la validation UI/SCR/cuivre R105 déjà documentée le 2 décembre.

## Sources consultées

RAG `documentation_locale`, collection `kicad`, article complet
`be/be7aeb62c90b66a73ae39816dd7159abacb4b84e94db2e953d96bbea05702fbc-002.html`,
instantané du 1er décembre 2026 : syntaxe de la commande api-server, insuffisante
pour expliquer le défaut local. Complément par inspection locale et code officiel
correspondant au commit installé, sans supposer que le RAG reflète la session :

- https://docs.kicad.org/master/en/cli/cli.html#api-server
- https://github.com/KiCad/kicad-source-mirror/blob/4677421e92/common/pgm_base.cpp#L693
- https://github.com/KiCad/kicad-source-mirror/blob/4677421e92/common/settings/common_settings.cpp#L583
- https://github.com/KiCad/kicad-source-mirror/blob/4677421e92/common/paths.cpp#L621
- https://github.com/KiCad/kicad-source-mirror/blob/4677421e92/kicad/cli/command_api_server.cpp
- https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/index.html

Les expériences et copies de diagnostic sont dans `.local/ipc_diagnostic_20261203/`
(non versionné). Aucun changement du code de KiCad ni mise à jour de son installation.

## Résultat de la suite générale

`D:/KiCad/bin/python.exe -B -m unittest discover -s tests -q` : 113 tests en
137,283 s, OK, dont 1 ignoré (le test IPC réel sans KICAD_TEST_CLI dans cet
environnement). Ce test a été exécuté et réussi séparément avec kipy et le
serveur KiCad 10.99 ; il n'est donc pas laissé non vérifié. `git diff --check`
réussi sur le code et le README. Aucun serveur CLI de test restant après les essais.
