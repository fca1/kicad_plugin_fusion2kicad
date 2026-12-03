# Déploiement MP2 R117 — 3 décembre 2026

Accord explicite : « deploie commit et push ».
Paquet assemblé par git archive du commit 2fc326437f7196633296914c87cc49eadda25061,
branche november, révision 117, dirty=false. Aucun fichier local non committé
n'est embarqué. Correction précédemment validée : 30 tests, matrice ULP native,
retour complet sur copie, relecture cuivre et rollback provoqué vérifié.

Installations vérifiées par SHA256 :
- Documents/KiCad/10.0/plugins/passerelle_fusion : 28 fichiers.
- Documents/KiCad/10.99/plugins/passerelle_fusion : 28 fichiers.
- AppData/Roaming/Autodesk/Autodesk Fusion 360/API/AddIns/PasserelleNovember : 6 fichiers.

Sauvegardes R105, archive source, paquet et vérification conservés dans
.local/deploiement_mp2_20261203/{sauvegarde,source,paquet}.
Le récepteur Fusion a été arrêté hors transfert, ses modules engine/receiver
rechargés, puis redémarré et vérifié actif. importlib.reload du module principal
Fusion n'est pas supporté par son chargeur ; ce module inchangé a simplement
été redémarré après rechargement de ses dépendances. Vérification du binding
receiver.apply_return vers le moteur chargé réussie.
layer_tokens sur la carte utilisateur donne ct/cb/cp/cv et VIA_BOTTOM=64.
prog_usure_bertin reste isModified=False ; aucun routage utilisateur appliqué.

Les fenêtres KiCad déjà ouvertes restent des processus R105 en mémoire : les
fermer et rouvrir le complément pour charger R117, puis régénérer le retour.
Les anciens ULP et retour_fusion.json ne sont pas réécrits par cette installation.
Les limites zones/DRC décrites dans 2026-12-03_mp2_couches_bottom.md demeurent.
La branche november est publiée sur origin ; le commit de déploiement documentaire
peut être postérieur au commit 2fc3264 réellement installé.
