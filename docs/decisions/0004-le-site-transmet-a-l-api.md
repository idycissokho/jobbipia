# 0004. Le site transmet les demandes à l'API
Date : 2026-12-11 · Statut : acceptée

## Contexte
Le cookie de connexion est `SameSite=Lax` : le navigateur ne l'envoie pas d'un site à un autre. Or le site et l'API ont deux adresses, en local comme chez la plupart des hébergeurs.

## Décision
- Le navigateur n'appelle que `/api/…` sur l'adresse du site. Next.js transmet à FastAPI (`rewrites` dans `next.config.ts`, adresse dans `API_URL`).
- `lib/api.ts` est le seul fichier qui appelle l'API. Ses types viennent de `frontend/openapi.json`, écrit par `python -m jobbip.api.schema`. Un test Python et un contrôle npm échouent si l'un des deux n'est plus à jour.
- CSS Modules et variables CSS, sans Tailwind : la maquette a des mesures précises à recopier.
- Les pages restent statiques, donc la CSP autorise les scripts écrits dans la page (`unsafe-inline`). Pour compenser, ne jamais utiliser `dangerouslySetInnerHTML`.

## Conséquences
- Le site et l'API peuvent être hébergés à deux endroits différents. La dernière conséquence de l'ADR 0003 (même domaine obligatoire) ne s'applique plus.
- `API_URL` est lue **à la construction** du site : la changer demande de le reconstruire.
- L'API voit l'adresse IP du site, pas celle du visiteur. En local, uvicorn lit `X-Forwarded-For`. En ligne (F08), il faudra l'autoriser pour le serveur du site seulement, sinon la limite de demandes par IP serait partagée par tout le monde, ou contournable.
