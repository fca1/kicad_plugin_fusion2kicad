# Migration IPC — 19 octobre 2026


## 19 octobre 2026 — Migration IPC de la passerelle depuis r67

Base explicitement choisie par l’utilisateur : master local efc49ddb (r67),
C:/Users/frant/Documents/ChatGPT/script_krt_fusion. Le remote main 329b5b0 est
plus ancien et n’est pas la base de cette modification. Autorisation explicite
« pars de la version locale r67 et bascule au maximum sur IPC pour préparer
KiCad 11 ». Clarification suivante : aucun lien obligatoire avec KRT ;
l’autoroutage doit rester une opération indépendante.

Implémentation : manifeste IPC/plugin.json, processus externe wx, kicad-python
0.8.0, identité de l’éditeur et chemin CLI obtenus par IPC, capture par
SaveCopyOfDocument (save_as), copie sans écraser l’original. Aucun import
pcbnew dans plugin/ ou tools/. Oracle SWIG seulement dans les tests historiques.
KRT : suppression de la détection obligatoire, du lancement/dialogue, des
imports directs et du parcours d’autoroutage intégré. L’utilisateur route
séparément puis reprend la carte avec la passerelle.

Import BRD via CLI de la même installation ; règles écrites dans des copies
PRO/DRU à partir d’un modèle vierge KiCad 10.0.7. Retrait des contours avec
Shapely à la place de SHAPE_POLY_SET. Contrôle indépendant des classes par IPC
(verifier_regles_kicad.py, socket explicite), sans KRT. Le convertisseur et les
contrôles r67 des zones/classes ULP sont conservés.

Test réel KiCad 10.99.0 : le format 20260728 écrit les empreintes avec TRS au
lieu de at. Échec reproduit avant adaptation ; comparaison des 92 empreintes
avec la source et documentation KiCad MR2614. Lecture translate/rotate/scale
unitaire ajoutée ; scale différent de 1 et flip yes refusés explicitement.
Pas de prétention de compatibilité totale avec la future version finale 11.

Le test IPC isolé couvre un ajout non enregistré sur une copie, snapshot,
retour ULP vérifié, identité et SHA256 des sources inchangés, import CLI et
lecture de 51 × 4 valeurs de classes par IPC. Serveurs de test temporaires
uniquement arrêtés ; aucune carte utilisateur ouverte modifiée. Manifestes
valides selon les schémas installés 10 et 10.99. Test géométrique concave
comparé à l’oracle natif (<2,1 µm), contours dégénérés refusés.

Différence de session documentée : le processus IPC est recréé à chaque
lancement ; les champs sont remis à zéro à la réouverture, sans mémorisation
sur disque. L’interface est conservée pendant chaque ouverture.
Aucun push demandé. Installation et résultat final des tests à confirmer dans
l’historique détaillé de cette tâche.

Sources officielles :
- https://dev-docs.kicad.org/en/apis-and-binding/pcbnew/
- https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/
- https://gitlab.com/kicad/code/kicad/-/merge_requests/2614

## Validation avant livraison

Suite complète finale : 81 tests réussis en 146,974 s ; journal privé
.local/tests_ipc_final.log. Environnement neuf sans pcbnew : 17 tests exécutés,
16 réussis et un oracle SWIG ignoré volontairement, en 10,593 s. Le test IPC
réel, la génération/relecture ULP et les 51 × 4 valeurs de classes y passent.
Dépendances réellement installées : kicad-python 0.8.0, wxPython 4.3.2,
Shapely 2.2.0. Schéma plugin.json validé avec les schémas fournis par les deux
installations KiCad 10.0.7 et 10.99.0. git diff --check propre.

Installation prévue depuis git archive du commit de migration, dossier IPC
Documents/KiCad/10.0/plugins/passerelle_fusion. Ancien paquet r67 conservé
hors du dossier des plugins. Pas de redémarrage ni rechargement global des
éditeurs actifs : une autre carte de test IPC est déjà ouverte sur ce poste.
Le bouton et l’environnement géré par KiCad devront être chargés au prochain
démarrage de l’éditeur ; aucun lancement automatique de routage ou RUN Fusion.
