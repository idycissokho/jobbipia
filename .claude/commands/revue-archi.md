---
description: Vérifier que le code respecte l'architecture, la sécurité et la maquette de JobBip IA
---

Fais une revue d'architecte du code modifié (ou de `$ARGUMENTS` si précisé), sans rien modifier :

1. Règle de dépendance (`docs/01-architecture.md` §4) : le domaine n'importe ni FastAPI, ni SQLAlchemy, ni httpx ; les services reçoivent leurs dépendances par le constructeur ; aucune règle métier dans les routes.
2. SOLID et conventions (`docs/02-principes-code.md`).
3. Sécurité (`docs/03-securite.md`) : secrets, validation, contrôle d'accès, données personnelles, **aucune donnée personnelle vers Groq**, collecte respectueuse.
4. Performance (`docs/04-performance.md`) : N+1, regex recompilées, appels réseau inutiles, quota Groq.
5. Tests (`docs/05-tests.md`) : chaque critère d'acceptation est testé, garde-fous présents.
6. Pour un écran : fidélité à la maquette et aux tokens (`docs/06-design-frontend.md`), jamais de texte or sur blanc.

Rends une liste courte, classée par gravité (bloquant, à corriger, suggestion), avec fichier:ligne et la correction proposée.
