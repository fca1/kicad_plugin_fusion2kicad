# Déploiement R124 des références et valeurs — 10 décembre 2026

Les compléments KiCad 10.0, KiCad 10.99 et Fusion ont été mis à jour depuis une archive Git du commit 4b0c0166302d32070bf8b9ce393bc1290c48feac. Les métadonnées indiquent R124 et dirty=false.

Les empreintes SHA-256 des deux installations KiCad (29 fichiers chacune) et de Fusion (7 fichiers) correspondent au paquet. Les sauvegardes R121 et le relevé fichier par fichier sont conservés localement dans .local/deploiement_labels_20261210. Le moteur du récepteur Fusion a été rechargé dans la session active, hors transfert. Les fenêtres KiCad du complément déjà ouvertes doivent être rouvertes pour préparer un nouveau retour avec R124.

Validation avant installation sur une copie de la carte Bertin dans Fusion 2707.1.23. Les quatre textes de J1 (Top) et C1 (Bottom) ont été relus après application, avec contrôle de la position, de la taille, de la rotation, du miroir et de l’alignement. Les quinze autres textes sont identiques. Retour direct et RUN de secours validés. Les 34 tests de régression ont réussi.
