# 28 octobre 2026 — Connexion multi-instance Windows et résultat concis

Accord utilisateur « go » après récidive multi-instance et demande de résultat
moins bavard. R71 retirait seulement le lancement du second éditeur : insuffisant.
Cause documentée : KiCad10.0.7 common/api/api_server.cpp choisit api-PID.sock
uniquement si un fichier api.sock existe ; les pipes Windows n'apparaissent pas
comme fichiers. La passerelle recevait le socket d'une autre instance et le jeton
de son lanceur, d'où rejet. Aucun contrôle d'identité ne doit être supprimé.

Contournement Windows : réserver sans écrasement le fichier TEMP/kicad/api.sock.
KiCad choisit alors son canal api-PID.sock pour les prochains éditeurs. Le témoin
est créé à l'installation et vérifié à chaque lancement du plugin. Aucun pipe
actif n'est supprimé. Les instances déjà démarrées en collision nécessitent une
réouverture unique après sauvegarde par l'utilisateur. Si TEMP est nettoyé, le
prochain lancement du plugin recrée le témoin ; une collision déjà présente exige
également une réouverture. Ce contournement cible le comportement10.0.7 Windows.

Garde de connexion : remonter les parents du processus Python jusqu'au premier
pcbnew.exe/kicad.exe et comparer à GetNamedPipeServerProcessId. Refuser une autre
instance avant le premier appel IPC. Le jeton transmis par KiCad reste utilisé
par kipy, sans remplacement ni effacement. Les connexions explicites des outils
de test conservent leur socket fourni. Pas de sélection arbitraire d'un éditeur.

Preuves réelles : deux éditeurs10.0.7 ouverts simultanément sur deux cartes de
test avec un répertoire TEMP commun et témoin. Chaque pipe a le PID attendu et
chaque connexion renvoie sa propre carte (IPC_TEST_5 / IPC_TEST_6). Essai négatif :
un mauvais jeton est refusé sur chacun. Rapport privé .local/ipc_multi_probe/result.json.
Essais initialement cachés : canaux créés mais serveur not ready ; essais interactifs
réussis. Seuls les éditeurs de test créés par l'agent sont fermés en fin d'essai.

Résultat préparation réduit à PCB prêt, chemin et nombre d'avertissements avec
lien texte de la notice. Détails intégralement conservés README et rapports JSON.
Le log d'exécution ne remplit plus la zone résultat pendant le travail.
Le retour Fusion, déjà concis avec avertissements de zones/contacts, est conservé.
Aucune modification de source Fusion, carte utilisateur ou règle de fabrication.

Tests ciblés :11 exécutés,1 ignoré, sans échec. Suite complète :92 exécutés,1 ignoré, sans échec (160,1s).
