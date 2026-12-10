# 04. Performance et coût

Le public est au Sénégal, souvent sur mobile, parfois en 3G, avec des forfaits data limités. Le budget est minimal. La performance, c'est aussi **économiser** : moins de requêtes, moins d'octets, moins de quota.

## 1. Backend

- **Collecter une fois, matcher beaucoup** : la collecte ne dépend pas du nombre d'utilisateurs. Le matching est en mémoire, en Python pur.
- **Matching efficace** : précalculer pour chaque offre ce qui ne dépend pas du profil (`metiers()`, `contrat()`, `niveau()`, `annees()`, `diplome()`) une seule fois à l'enregistrement, et le stocker. Pour un profil, ne scorer que les offres dont un métier correspond (filtre SQL sur `metiers`), non expirées.
- Expressions régulières compilées une fois (au chargement du dictionnaire), pas à chaque appel. Les optimisations de `matching.py` se font **sous tests** et avec une mesure avant/après.
- **Base de données** : index sur `offres(lien)` unique, `offres(cle_doublon)`, `offres(limite)`, GIN sur `offres(metiers)`, `envois(utilisateur_id, jour)` unique. Pas de requête dans une boucle (N+1) : charger par lot. Pagination par curseur ou `LIMIT/OFFSET` borné (max 50).
- **HTTP sortant** : un client `httpx` réutilisé (pool de connexions), timeouts explicites (connexion 5 s, lecture 15 s), retries avec backoff exponentiel limités à 3. Requêtes conditionnelles (`If-Modified-Since`, `ETag`) quand le site les gère. Ne pas recharger une annonce déjà connue.
- **Groq** : 5 annonces par requête, 20 requêtes par jour au maximum, arrêt à 80 % du quota lu dans `x-ratelimit-*`, respect de `retry-after` sur 429. Chaque expression trouvée enrichit le dictionnaire, pour appeler Groq de moins en moins. Mesurer : le nombre d'annonces non comprises doit baisser de semaine en semaine.
- **API** : réponses JSON compactes (seulement les champs affichés), compression gzip, `async` pour les I/O. Objectif : p95 < 300 ms pour la liste des offres.
- **Pipeline** : objectif < 15 min pour la collecte complète, < 1 min pour le matching de 10 000 profils sur 1 000 offres. Le mesurer et l'écrire dans les logs.

## 2. Frontend (PWA)

- Objectifs Lighthouse mobile : Performance ≥ 90, Accessibilité ≥ 95, Bonnes pratiques ≥ 95. LCP < 2,5 s en 4G simulée, CLS < 0,1, INP < 200 ms.
- JavaScript minimal : Server Components par défaut, pas de grosse bibliothèque d'interface, pas de bibliothèque d'animation (les animations de la maquette sont en CSS). Budget : < 150 Ko de JS compressé sur la première page.
- Police Lexend via `next/font` (auto-hébergée, `display: swap`, seulement les graisses 400, 500, 600).
- Logos en SVG (déjà dans `design/logo/`), images avec `next/image`.
- Pages publiques (landing) statiques. Liste des offres mise en cache côté client et service worker : dernière liste lisible hors ligne.
- Respecter `prefers-reduced-motion` (déjà prévu dans la maquette).

## 3. Règle d'or

Pas d'optimisation sans mesure. Si une PR dit « plus rapide », elle montre le chiffre avant et après.
