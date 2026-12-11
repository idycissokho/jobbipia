# JobBip IA

« Une offre pour toi ? On te bipe. »

Chaque jour, JobBip IA lit les offres d'emploi publiées au Sénégal, les compare au profil de chaque utilisateur et lui envoie celles qui lui correspondent, par mail ou WhatsApp.

## Tester le matching

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Avant chaque commit, lancer aussi les autres vérifications (GitHub les refait sur chaque PR) :

```bash
ruff check . && ruff format --check . && mypy && pytest --cov
```

## Configuration

Copier `.env.example` en `.env` à la racine et le remplir. `DATABASE_URL` est obligatoire dès que la base est utilisée (F05) ; la collecte et le matching marchent sans. La clé Groq est facultative.

Il faut Python 3.11 ou plus récent (`python3 --version`).

## Base de données (locale, avec Docker)

Choisir un mot de passe sans caractère spécial (`openssl rand -hex 24`) et ajouter dans `.env`, à la racine :

```
POSTGRES_PASSWORD=le-mot-de-passe
DATABASE_URL=postgresql://jobbip:le-mot-de-passe@127.0.0.1:5434/jobbip
```

Puis, Docker étant ouvert :

```bash
docker compose up -d --wait                  # démarre PostgreSQL et Mailpit
cd backend && alembic upgrade head           # crée ou met à jour les tables
```

`docker compose stop` l'arrête sans rien perdre. `docker compose down -v` **efface toutes les données**.

Les tests de la base utilisent une autre base, vide et jetable : `docker compose -f compose.test.yaml up -d --wait`. Sans elle, ils sont sautés en local, mais jamais dans la CI.

## API (inscription et connexion)

La base étant démarrée et à jour (`alembic upgrade head`) :

```bash
python -m jobbip.api
```

1. Ouvrir http://127.0.0.1:8010/docs et essayer `POST /inscription`.
2. Lire le mail sur http://127.0.0.1:8025 (Mailpit : rien ne part sur Internet) et copier ce qui suit `jeton=` dans le lien.
3. Le coller dans `POST /connexion`, puis vérifier avec `GET /connexion` : 204 si connecté, 401 sinon.
4. Essayer `GET /offres` (il faut des offres en base : `python -m jobbip.pipeline`) et `GET /profil`.

Rien à ajouter dans `.env` en local. En ligne, il faudra `URL_SITE` (en https), `SMTP_HOTE`, `SMTP_PORT`, `SMTP_UTILISATEUR`, `SMTP_MOT_DE_PASSE` et `SMTP_EXPEDITEUR`.

## Site

Il faut Node 24 ou plus récent. L'API doit tourner à côté pour s'inscrire et se connecter.

```bash
cd frontend
npm ci
npm run dev        # http://localhost:3000 (et pas 127.0.0.1 : l'API refuserait les demandes)
```

Vérifications, refaites par GitHub :

```bash
npm run lint && npm run typecheck && npm test
npx playwright install chromium   # une seule fois
npm run e2e                       # ouvre le site dans un navigateur
```

Après un changement de l'API : `python -m jobbip.api.schema` dans `backend/`, puis `npm run types` dans `frontend/`.

## Bips par WhatsApp et par mail

`python -m jobbip.pipeline` envoie aussi les bips du jour : la meilleure offre de chaque personne, une seule fois. Avec `--sans-bips`, aucun message ne part. En local, les mails arrivent dans Mailpit.

Pour WhatsApp : `docs/whatsapp.md`. Pour mettre en ligne : `docs/mise-en-ligne.md`.

Vérifier les offres signalées comme louches :

```bash
python -m jobbip.signalements               # la liste
python -m jobbip.signalements blanchir 12   # l'offre 12 est bonne, on peut la renvoyer
```

## Récupérer et nettoyer les offres (test local)

```bash
python -m jobbip.pipeline                   # sites -> JSON -> contrôle -> CSV (s'ouvre dans Excel) et base
python -m jobbip.pipeline --sans-collecte   # refait le CSV et la base avec les annonces déjà lues
```

Une offre incomplète n'entre pas dans le CSV : elle reste dans le JSON et le programme affiche ce qui manque. Le CSV est refait à chaque fois à partir du JSON : ne pas le corriger à la main. Seules les lignes « prête » vont dans la base. Si la base est arrêtée, le JSON et le CSV sont quand même faits et la commande le signale.

## Ajouter un mot au dictionnaire de métiers

```bash
python -m jobbip.expressions ajouter "agent de quai" logistique
```

L'expression est reconnue au prochain `python -m jobbip.pipeline`. La base doit être démarrée.

## Dossiers

| Dossier | Contenu |
|---|---|
| `backend/` | moteur de matching, puis collecte et API |
| `frontend/` | site web (Next.js) |
| `design/` | logo et maquettes |
| `docs/` | décisions prises et sources d'offres |

`CLAUDE.md` contient tout le contexte pour que Claude reprenne le projet.
