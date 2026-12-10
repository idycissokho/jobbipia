# 02. Principes de code et conventions

## 1. SOLID, appliqué à JobBip IA

| Principe | Ce que ça veut dire ici | Exemple concret |
|---|---|---|
| **S** Responsabilité unique | Un module, une raison de changer. | `senjob.py` sait lire Senjob, rien d'autre. Le dédoublonnage est dans `normalisation.py`. Le texte du bip est dans `messages.py`, pas dans le canal e-mail. |
| **O** Ouvert/fermé | Ajouter une source ou un canal **sans modifier** le pipeline. | Nouvelle source = nouvelle classe qui implémente `SourceOffres` + une ligne d'enregistrement. Le pipeline ne connaît que l'interface. |
| **L** Substitution de Liskov | Toute implémentation d'un port respecte le même contrat. | Toutes les `SourceOffres.lire()` renvoient des `Offre` avec un `lien` absolu ; aucune ne lève d'exception non prévue. Testé par un test de contrat commun. |
| **I** Ségrégation des interfaces | Des petites interfaces. | `DepotOffres` et `DepotProfils` séparés. Le module Groq ne reçoit que `DepotOffres` : il ne peut matériellement pas lire un profil. |
| **D** Inversion des dépendances | Les services dépendent d'abstractions. | `Bipeur(depot, canal, horloge)` reçoit ses dépendances ; en test on passe un faux canal et une fausse horloge. |

Exemple de port :

```python
# jobbip/domaine/ports.py
from typing import Protocol, Iterable
from jobbip.matching import Offre

class SourceOffres(Protocol):
    nom: str
    def lire(self) -> Iterable[Offre]: ...

class Canal(Protocol):
    nom: str
    def envoyer(self, destinataire: str, sujet: str, texte: str) -> None: ...
```

## 2. Autres principes

- **KISS et YAGNI** : la solution la plus simple qui passe les critères d'acceptation. Pas d'abstraction pour un deuxième cas qui n'existe pas encore (exception : les ports listés dans `01-architecture.md`, qui existent pour les tests).
- **DRY raisonnable** : réutiliser `norm()`, `cle()`, `metiers()` de `matching.py` plutôt que réécrire. Ne pas factoriser deux bouts de code qui se ressemblent par hasard.
- **Fonctions pures d'abord** : calcul (score, normalisation, message) séparé des effets (HTTP, base, envoi).
- **Échouer tôt et clairement** : valider aux frontières (entrée API, réponse d'un site, réponse Groq), faire confiance à l'intérieur.
- **Pas de magie** : pas de métaclasses, pas de monkey-patching, pas de variables globales modifiables. La config est lue une fois dans `config.py`.
- **Le style du code existant fait référence.** `matching.py` est volontairement compact ; ne pas le reformater ni le réécrire sans demande. Le nouveau code suit les conventions ci-dessous.

## 3. Conventions Python (backend)

- Python 3.11+ (3.10 n'est plus maintenu depuis octobre 2026), annotations de type partout sur le nouveau code.
- Outils : `ruff` (lint + format), `mypy` (mode strict sur les nouveaux modules), `pytest`. Configurés dans `backend/pyproject.toml` (F00).
- Noms **en français** comme le code existant (`offres`, `profil`, `score`, `limite`), `snake_case` pour fonctions et variables, `PascalCase` pour les classes, `MAJUSCULES` pour les constantes.
- Dépendances : `httpx` (HTTP), `FastAPI` + `Pydantic v2`, `pydantic-settings`, `SQLAlchemy 2` + `Alembic`, `psycopg`. Toute nouvelle dépendance doit être justifiée dans la PR. Versions épinglées dans `requirements.txt`.
- Pas de `print` : module `logging`, logs structurés (clé=valeur), **jamais** d'e-mail, de téléphone ni de jeton dans un log.
- Exceptions : classes métier explicites (`SourceIndisponible`, `QuotaGroqAtteint`), jamais de `except:` nu, jamais d'exception avalée sans log.
- Dates : `datetime` avec fuseau (`Africa/Dakar` pour « aujourd'hui » métier, UTC en base). L'horloge est injectable pour les tests.
- Docstrings courtes en français pour toute fonction publique : ce qu'elle fait, pas comment.

## 4. Conventions TypeScript (frontend)

- Next.js App Router, TypeScript strict, ESLint + Prettier.
- Composants React en `PascalCase`, fichiers de composants `PascalCase.tsx`, hooks `useQuelqueChose`.
- Server Components par défaut ; `"use client"` seulement quand il faut de l'interaction.
- Les appels à l'API passent par un seul module `lib/api.ts` typé (types générés depuis l'OpenAPI de FastAPI si possible).
- Avant d'écrire du code Next.js, lire la doc livrée dans `node_modules/next/dist/docs/` : les API changent vite.
- Textes de l'interface en français, simples, au tutoiement, comme dans les maquettes.

## 5. Taille et lisibilité

- Une fonction tient sur un écran (environ 40 lignes). Au-delà, découper.
- Un fichier dépasse rarement 300 lignes.
- Un nom dit ce que fait la chose ; si un commentaire explique *quoi*, renommer. Les commentaires expliquent *pourquoi*.
- Pas de code mort, pas de code commenté, pas de `TODO` sans ticket ou ligne dans la roadmap.
