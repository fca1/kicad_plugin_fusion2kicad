# 13 octobre 2026 — Version du titre du plugin

Accord utilisateur « go » reçu après proposition r<numéro> et hash. Implémentation : module version lisant _version.json embarqué ; titre du dialogue enrichi ; build_plugin calcule la révision Git et le hash, marque les sources exécutables modifiées. Archives : export-subst du hash, --version-repo pour compter les ancêtres du commit exact. Aucun changement de routage, aucun déploiement ou push autorisé dans cette étape.

Validation initiale : assemblage réel dans un dossier temporaire, chargement du module version et égalité des métadonnées du dossier et du ZIP ; r58 / 8729b073 / modifié avant commit. git diff --check réussi. Vérification depuis archive committée prévue après commit ciblé. Les modifications documentaires antérieures restent hors commit.
