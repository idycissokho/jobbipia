# JobBip IA

« Une offre pour toi ? On te bipe. »

Chaque jour, JobBip IA lit les offres d'emploi publiées au Sénégal, les compare au profil de chaque utilisateur et lui envoie celles qui lui correspondent, par mail ou WhatsApp.

## Tester le matching

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Il faut Python 3.10 ou plus récent (`python3 --version`).

## Récupérer et nettoyer les offres (test local)

```bash
python -m jobbip.collecte --max 10   # annonces brutes  -> donnees/offres.json
python -m jobbip.traitement          # tableau nettoyé  -> donnees/offres.csv (s'ouvre dans Excel)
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
