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

## Récupérer et nettoyer les offres (test local)

```bash
python -m jobbip.pipeline                   # sites -> JSON -> contrôle -> donnees/offres.csv (s'ouvre dans Excel)
python -m jobbip.pipeline --sans-collecte   # refait le CSV avec les annonces déjà lues
```

Une offre incomplète n'entre pas dans le CSV : elle reste dans le JSON et le programme affiche ce qui manque. Le CSV est refait à chaque fois à partir du JSON : ne pas le corriger à la main. Seules les lignes « prête » iront dans la base.

## Dossiers

| Dossier | Contenu |
|---|---|
| `backend/` | moteur de matching, puis collecte et API |
| `frontend/` | site web, à venir |
| `design/` | logo et maquettes |
| `docs/` | décisions prises et sources d'offres |

`CLAUDE.md` contient tout le contexte pour que Claude reprenne le projet.
