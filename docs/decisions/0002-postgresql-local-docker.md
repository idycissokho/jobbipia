# 0002. PostgreSQL en local avec Docker
Date : 2026-12-11 · Statut : acceptée

## Contexte
Les sites n'ont pas encore donné leur autorisation : les annonces doivent rester sur l'ordinateur d'Idy. Supabase, envisagé au départ, est aussi du PostgreSQL.

## Décision
- PostgreSQL 17 dans Docker (`compose.yaml`), visible de cet ordinateur seulement, port 5434.
- SQLAlchemy 2 et psycopg en mode synchrone, migrations Alembic dans `backend/migrations/`.
- Les offres sont synchronisées en une transaction : ajout, mise à jour, ou `active = false`. Une offre n'est jamais supprimée, car un bip peut y faire référence.
- `date_limite` vide veut dire « non précisée ». `retrait_prevu_le` garde la date du site et ne doit jamais être montrée.
- Seules les offres « prête » entrent en base. Les annonces incomplètes restent dans le JSON.

## Conséquences
- Passer à Supabase demandera de changer `DATABASE_URL`, de lancer les migrations et **d'activer la sécurité par ligne (RLS)** : Supabase expose les tables du schéma `public` par son API.
- À revoir en F07 : `groq_lus` pointe vers `offres`, mais les annonces à faire lire par Groq sont surtout des annonces incomplètes, absentes de cette table.
