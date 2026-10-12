## 12 octobre 2026 — Commande à copier et diagnostic des couches Fusion V2

Demande utilisateur : revenir à SCRIPT manuel avec ligne affichée et bouton presse-papiers. Réalisé : champ dédié après préparation du retour, bouton « Copier la commande SCRIPT », mode --prepare-only. L’ULP doit être lancé d’abord pour produire le SCR. Le clic copie uniquement sur demande, les échecs et nouvelles préparations effacent l’ancienne commande.

Cause du nouvel échec établie AVANT correction : carte active cube_pcb1, UI c16 Route16 distinct de cb Bottom ; diagnostic lecture seule exécuté après commit a6c2078 : constante LAYER_BOTTOM=16 mais UL_LAYER Bottom=304. Le fichier de la carte exposé par B.name contient designrules V2_ExtendedLayers, layerSetup=(1*64), couche Bottom 304 et viadef « Thru 1:64 ». Le générateur utilisait la constante 16 pour les pistes et pour VIA, conduisant à Route16 et à une étendue refusée. Tests de syntaxe sans coordonnées, committés avant exécution : ct-cb, 1-48 et 1-304 refusés ; LAYER cb puis VIA 1-64 acceptés. Aucun via placé et aucune carte sauvegardée pendant ces essais.

Correction : détection de Bottom dans les couches de la cible à l’exécution ULP. Variante historique 16 conservée. Variante 304 : commandes de couches ct/cb/cp/cv, VIA 1-64. Refus d’une couche Bottom absente, ambiguë ou de numérotation inconnue avant génération du SCR. Les tests relisent les deux variantes ; 21 tests réussis avec Python KiCad 10. Les pistes déjà importées par l’ancien script sur Route16 nécessitent de réappliquer le retour complet corrigé (les nets concernés sont reroutés par le script), puis DRC. Ne pas considérer la carte actuellement ouverte comme réparée.

Références consultées : https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-CLI-L.htm et ECD-CLI-V.htm. Les essais locaux priment sur les anciennes indications de numérotation. Validation complète par placement et DRC encore à faire ; le retour 4/6 reste préparation seulement.


Déploiement : commit 162ca4284614014326e27192b3960c3c2c9305c5, paquet output/plugin_couches_v2_162ca42. Dix fichiers installés et comparés par SHA256. Nouveau livrable préparé depuis le dernier instantané connu dans Downloads/cube_pcb1/cube_pcb1_output/fusion_76a347603098/resultat_couches_v2. Le RUN de validation a été saisi dans Fusion, mais son exécution a été interrompue par une interaction utilisateur et la minimisation de la fenêtre. Aucun SCR de ce nouveau dossier constaté ; compilation ULP finale et application complète restent non vérifiées. Ne pas confondre les essais de syntaxe sans coordonnées réussis avec une validation géométrique réelle. Rechargement KiCad requis pour l’IHM mise à jour.


## 12 octobre 2026 — Vérification du champ SCRIPT dans l’IHM

Champ vide signalé : lecture de l’interface confirme le mode import des règles sélectionné. Sélection du retour vers Fusion puis Préparer effectués dans le dialogue : succès, 536 segments source et 117 vias, commande SCRIPT affichée et bouton de copie actif, avant exécution ULP. Résultat : C:/Users/frant/Downloads/cube_pcb1/cube_pcb1/fusion_1672126354c2/resultat. Aucun changement de code, aucune application dans Fusion. L’utilisateur confirme ensuite une erreur de manipulation.


## 12 octobre 2026 — Chemin SCRIPT natif

Demande explicite : séparateurs Windows et Linux adaptés à l’OS. Cause du format établi : script_command utilisait resolve().as_posix(), imposant / sous Windows. Remplacement par str(resolve()), qui utilise automatiquement WindowsPath ou PosixPath. Cela corrige le format ; aucun message de refus Fusion ne permet de conclure que les slashs étaient la cause d’un échec. Test d’intégration réel KiCad réussi sous Windows, y compris commande native et chemins avec apostrophe. Pas d’essai sous Linux. Déploiement après commit.


Chemins natifs déployés : commit 4c05cac6055cd8a49817c9e79f21affe83a6d38c, 10 fichiers installés comparés par SHA256. Paquet output/plugin_chemins_4c05cac. Rechargement KiCad requis ; aucun SCR appliqué dans Fusion.


## 12 octobre 2026 — Une seule commande RUN pour appliquer le retour

Clarification utilisateur et accord explicite « go » : une seule ligne copiée dans Fusion doit effectuer le travail sans lancer l’ULP séparément ni copier ensuite SCRIPT. Le mode --prepare-only imposé par le plugin expliquait les deux étapes ; le générateur dispose déjà d’un exit(SCRIPT...) automatique. Modification : activation de ce mode existant, commande RUN pointant vers le fichier ULP déjà généré, libellé et bouton « Copier la commande RUN », notice correspondante. Chemins natifs conservés. Les contrôles cible et les erreurs d’écriture restent avant l’application. Le générateur refuse toujours l’application 4/6 couches non validée ; préparation CLI conservée. 21 tests réussis sous Python KiCad, dont fichier ULP présent, commande native, absence de confirmation supplémentaire et ordre des contrôles avant SCRIPT. Aucune exécution complète dans Fusion ni nouveau DRC effectués pendant cette tâche.


Commande unique déployée après commit b0f7bf1560ef308533eb191122c953e13f1e0daf : 10 fichiers installés et comparés par SHA256, paquet output/plugin_run_b0f7bf1. Rechargement KiCad puis nouvelle préparation nécessaires : les anciens ULP restent en préparation seule. Aucune carte appliquée ni sauvegardée pendant le déploiement.
