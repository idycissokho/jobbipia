# 01. Architecture

Référence visuelle : `docs/architecture.drawio` (modèle C4). Ce fichier en est la version texte et **fait foi pour le code**. Si le code et ce fichier divergent, on corrige l'un ou l'autre dans la même PR, jamais « plus tard ».

## 1. Vue d'ensemble

```
Sites publics (Senjob, Liggeybi, ReliefWeb…)
        │  HTTP poli (robots.txt, délai, lien d'origine)
        ▼
┌──────────────── Backend Python · FastAPI (un seul monolithe) ────────────────┐
│ Planificateur quotidien ─► Collecteur ─► Normalisation + dédoublonnage       │
│                                              │                               │
│                     Dictionnaire de métiers ◄┤► Enrichisseur Groq (quotas)   │
│                                              ▼                               │
│                                   Moteur de matching (sans IA)               │
│                                              ▼                               │
│                              Bipeur (≥ 70 %, 1 message/jour) ─► mail, WhatsApp│
│ API REST (inscription, profil, offres)                                       │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
                    PostgreSQL (Supabase envisagé)
                                ▲  HTTPS / JSON
                    Site Next.js (PWA) ◄── chercheur d'emploi
```

## 2. Contraintes non négociables (décisions déjà prises)

| Règle | Conséquence dans le code |
|---|---|
| Monolithe Python/FastAPI | Un seul paquet `jobbip`, un seul déploiement backend. Pas de microservices, Redis, Kubernetes, Celery, Kafka, n8n. |
| Matching sans IA | `matching.py` reste du Python pur, déterministe, testable sans réseau. |
| Groq seulement pour les annonces non comprises | Groq est un **adaptateur optionnel**. Tout le pipeline fonctionne si Groq est absent, en panne ou à court de quota. |
| Jamais de donnée personnelle vers Groq | Le module Groq ne reçoit que des objets `Offre` publics. Il n'importe **jamais** `Profil`, ni le dépôt des utilisateurs. Un test le vérifie. |
| Collecte une fois pour tous | Collecte et enrichissement indépendants du nombre d'utilisateurs. Seul le matching boucle sur les profils. |
| Bip ≥ 70 %, 1 message par jour max | Règle métier dans le bipeur, garantie aussi par une contrainte en base (un envoi par utilisateur et par jour). |
| WhatsApp et mail | Canal = interface ; WhatsApp par l'API officielle de Meta, le mail prend le relais (ADR 0005). |
| Coût minimal | Offres gratuites d'abord (Supabase free tier, Groq gratuit, hébergement modeste). Toute dépendance payante demande l'accord d'Idy. |

## 3. Arborescence cible

À créer **au fur et à mesure des fonctionnalités**, pas d'un coup. Ne pas créer de dossier vide « pour plus tard ».

```
backend/
  jobbip/
    matching.py            # EXISTANT : domaine pur (Offre, Profil, score). Ne pas déplacer sans raison.
    config.py              # pydantic-settings, lit .env, une seule instance
    domaine/               # (si besoin) nouveaux objets métier purs, ports (Protocol)
      ports.py             # interfaces : SourceOffres, DepotOffres, Canal, Enrichisseur…
    collecte/
      http.py              # client HTTP poli : robots.txt, délai, User-Agent, timeouts, retries
      senjob.py            # une classe par source, implémente SourceOffres
      liggeybi.py
      expat_dakar.py
      lecture.py           # texte d'une page, dates en français, JSON-LD, liens sûrs
      normalisation.py     # nettoyage, dédoublonnage (réutilise norm() et cle())
      fraude.py            # écarte les annonces qui demandent de l'argent
    enrichissement/
      groq.py              # adaptateur Groq (httpx), ne voit que des offres
      quota.py             # compteur de quota, lecture x-ratelimit-*, retry-after
    bipeur/
      service.py           # choisit quoi envoyer à qui (seuil, 1/jour)
      messages.py          # texte du message (poste, ville, date limite, score, ce qui manque)
      canaux/email.py      # implémente Canal
      canaux/whatsapp.py
    persistance/
      db.py                # moteur SQLAlchemy, sessions
      tables.py            # modèles SQLAlchemy
      depots.py            # implémentations des ports Depot*
    api/
      main.py              # app FastAPI, middlewares, CORS, en-têtes
      dependances.py       # injection (Depends)
      schemas.py           # modèles Pydantic d'entrée/sortie (jamais les tables)
      routes/              # inscription.py, profil.py, offres.py
    pipeline.py            # point d'entrée quotidien : collecte → enrichissement → matching → bips
  migrations/              # Alembic
  tests/
    unitaires/  integration/  fixtures/   (annonces.csv existe déjà dans tests/)
frontend/                  # Next.js (App Router, TypeScript), voir 06-design-frontend.md
```

## 4. Règle de dépendance (le cœur de l'architecture)

Les flèches vont **vers le domaine**, jamais l'inverse.

```
api/  pipeline.py  ──►  services (collecte, bipeur, enrichissement)  ──►  domaine (matching.py, ports.py)
                                         ▲
persistance/, canaux/, groq.py, http.py ─┘  (adaptateurs : implémentent les ports)
```

- `matching.py` et `domaine/` n'importent **rien** de FastAPI, SQLAlchemy, httpx, ni de `os.environ`.
- Les services reçoivent leurs dépendances **par le constructeur** (des `Protocol`), jamais en les créant eux-mêmes. C'est ce qui permet de tester avec des faux.
- Les routes FastAPI sont fines : valider l'entrée (Pydantic), appeler un service, traduire le résultat en schéma de sortie. Aucune règle métier dans une route.
- Les tables SQLAlchemy ne sortent jamais de `persistance/`. On convertit en objets du domaine.

## 5. Le pipeline quotidien

- Une commande unique et **idempotente** : `python -m jobbip.pipeline`. La relancer deux fois le même jour ne crée ni doublon d'offre ni deuxième bip.
- Déclenchée par un planificateur externe simple (cron de l'hébergeur, GitHub Actions `schedule`, ou cron Supabase). Pas de file de messages.
- Étapes isolées : si une source plante, les autres continuent ; si Groq plante, le matching tourne quand même ; si l'e-mail plante, l'envoi est retenté au prochain passage, sans double envoi.
- Chaque étape écrit un résumé dans les logs : offres lues par source, nouvelles, doublons, écartées (fraude, expirées), envoyées à Groq, bips envoyés, erreurs.

## 6. Données (PostgreSQL)

Tables minimales de la v1 (à affiner dans F05) :

| Table | Rôle | Points clés |
|---|---|---|
| `offres` | annonces uniques | `lien` unique, `cle_doublon` indexée, `source`, `limite`, `metiers` (lus), `vue_le` |
| `utilisateurs` | compte | e-mail ou téléphone, `consentement_le`, `confirme_le` (vide = aucun bip), `supprime_le` ; aucune donnée inutile |
| `liens_connexion`, `sessions` | connexion (ADR 0003) | empreintes SHA-256 seulement, jamais le jeton |
| `profils` | critères de recherche | métiers, ville, contrats, années, diplôme, seuil, canal |
| `envois` | bips envoyés | contrainte unique `(utilisateur_id, jour)` = 1 message/jour garanti par la base |
| `groq_lus` | annonces déjà envoyées à Groq | `offre_id` unique : une annonce n'est jamais renvoyée |
| `groq_quota` | consommation du jour | requêtes, dernier `x-ratelimit-*` lu |
| `expressions` | dictionnaire de métiers | `expression` unique, `metier`, `origine` (code, groq, manuel), `validee` |

Migrations avec Alembic, une migration par changement, jamais de modification manuelle du schéma en production.

## 7. Décisions encore ouvertes

À trancher **avec Idy** avant la fonctionnalité concernée. Ne pas choisir seul.

| Sujet | Avant | Piste recommandée |
|---|---|---|
| Fournisseur e-mail | F11 | Un fournisseur avec offre gratuite et SPF/DKIM simples (Brevo, Resend…). |
| Hébergement backend | F08 | Le moins cher qui accepte un cron quotidien. |
| CV et candidatures | après la v1 | La maquette montre « Ajouter mon CV », « Préparer ma candidature », « Mes candidatures » : **hors v1**, ne pas coder. |

## 8. Enregistrer une décision (ADR)

Toute décision d'architecture nouvelle s'écrit dans `docs/decisions/NNNN-titre.md` :

```markdown
# NNNN. Titre court
Date : AAAA-MM-JJ · Statut : proposée | acceptée | remplacée par NNNN
## Contexte      (le problème, les contraintes)
## Décision      (ce qu'on fait)
## Conséquences  (ce que ça coûte, ce que ça ferme)
```
