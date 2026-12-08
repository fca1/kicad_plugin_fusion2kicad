# Déploiement du contrôle traversant R121 — 8 décembre 2026

Accord explicite : déployer le correctif dans les plugins, conserver R117,
committer et pousser november.

Paquet R121 assemblé depuis git archive du commit
5c5c2aae9d10bb5b5f406600464a9c0e893e5612, dirty=false.
Le correctif 7e7ed97 a été validé avant déploiement : matrice ULP native,
retour complet sur copie, relecture cuivre conforme et 30 tests réussis.

Installation et SHA256 :
- Documents/KiCad/10.0/plugins/passerelle_fusion : 28 fichiers conformes.
- Documents/KiCad/10.99/plugins/passerelle_fusion : 28 fichiers conformes.
- AppData/Roaming/Autodesk/Autodesk Fusion 360/API/AddIns/PasserelleNovember :
  6 fichiers conformes.

Seuls core/cuivre_jonctions.py et _version.json changent côté KiCad.
Seul _version.json change côté Fusion ; pas de rechargement du moteur nécessaire.
Récepteur Fusion vérifié actif, thread vivant, hors transfert. Document utilisateur
isModified=False. Aucun retour appliqué sur la carte utilisateur.

Sauvegardes complètes R117, vérifiées fichier par fichier avant remplacement :
.local/deploiement_traversants_20261208/sauvegarde_R117/{kicad_10,kicad_1099,fusion}.
Archive source, paquet et verification_installation.json dans le même dossier privé.
Les changements documentaires locaux antérieurs ne sont pas inclus dans le paquet.

Fermer et rouvrir les fenêtres du plugin KiCad déjà ouvertes, puis régénérer les
anciens retours. Le retour corrigé déjà validé reste disponible sous
work_bertin/retour_traversants_20261208/resultat.
Les limites des 64 contacts sans raccord explicite sûr et du DRC restent celles
décrites dans 2026-12-08_cuivre_traversant.md.
Publication de novembre sur origin demandée ; le commit de suivi du déploiement
est postérieur au commit 5c5c2aa du paquet installé.
