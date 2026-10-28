# 28 octobre 2026 — Préparer sans lancer un second éditeur

Autorisation utilisateur : « go » après proposition comprenant le repli explicite
préparation et chemin à ouvrir si l'ouverture GUI dans la même instance n'est pas
fiable. Cause établie : workflow.open_board lançait systématiquement pcbnew.exe ;
collision IPC Windows constatée dans le diagnostic précédent.

Vérification : client kipy0.8.0 installé sans open_document, référence officielle
RAG (article complet déjà lu) réserve open_document au headless. Protocole officiel
KiCad tag10.0.7 base_commands.proto inspecté : aucune commande OpenDocument.
Aucune ouverture automatique GUI fiable validée. Repli autorisé retenu.

Changements : suppression de open_board et de tout lancement d'éditeur à la fin
de préparation et depuis le bouton résultat. Target devient le fichier kicad_pcb
absolu. Bouton « Préparer vers KiCad », puis « Copier le chemin du PCB ». Copie
uniquement sur clic. Instructions dans le résultat et sa notice : fermer le
dialogue et ouvrir le PCB par le menu natif lorsque disponible, avec décision
d'enregistrement laissée à KiCad/utilisateur. Les anciens résultats kicad_pro
sont aussi traités comme chemins à copier. Retour Fusion inchangé.

Validation ciblée :12 tests réussis avec Python KiCad10.0.7. Test wx réel avec
runtime simulé pour trois états : carte vide, carte enregistrée et ajout graphique
non enregistré. Fin de worker et clic ne lancent ni Popen ni application associée,
le document reste inchangé. Ancien drapeau open_board=True ignoré. Il ne s'agit
pas d'un test d'ouverture automatique dans les trois états, cette fonction étant
explicitement retirée. Contrôles d'import, couches et Milling conservés.

Limites : les instances déjà ouvertes avec collision IPC ne sont pas réparées
rétroactivement. Aucun jeton neutralisé, aucune fermeture/sauvegarde utilisateur.
La commande Fichier > Ouvrir peut dépendre du mode de lancement de l'éditeur ;
le chemin reste fourni sans promettre une commande GUI indisponible.
Sources : https://docs.kicad.org/kicad-python/kicad.html ;
https://github.com/KiCad/kicad-source-mirror/blob/10.0.7/api/proto/common/commands/base_commands.proto .

Intégration réelle IHM : préparation complète CLI10.0.7 réussie depuis le paquet de travail, cible .kicad_pcb existante, aucun drapeau d'ouverture ; SHA256 source inchangé. Rapport privé .local/preparation_sans_editeur/integration_result.json.
Suite générale : 88 tests exécutés, succès, 1 ignoré (136,3s).
