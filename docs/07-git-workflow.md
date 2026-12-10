# 07. Git, revue et définition de « fini »

## 1. Branches

- `main` est toujours stable : tests verts, déployable.
- Une branche par fonctionnalité de la roadmap : `feat/F02-collecteur-senjob`, `fix/score-ville-vide`, `docs/…`, `chore/…`.
- Une branche = une fonctionnalité. Ne pas mélanger deux fonctionnalités ni un gros reformatage avec du fonctionnel.

## 2. Commits (Conventional Commits, en français)

```
feat(collecte): lire les annonces de Senjob
fix(matching): ne plus éliminer une offre sans ville
test(bipeur): un seul bip par jour même si le pipeline tourne deux fois
refactor(api): extraire la validation du profil
docs: mettre à jour la roadmap après F02
chore(ci): ajouter pip-audit
```

- Petits commits qui compilent et passent les tests.
- Jamais de secret, de `.env`, de données personnelles réelles, de dumps de base dans un commit.
- Ne pas pousser ni fusionner sans qu'Idy l'ait demandé. Ne jamais réécrire l'historique de `main`.

## 3. Pull request

Titre = message de commit principal. Corps :

```markdown
## Fonctionnalité
F0X : nom (lien vers docs/08-roadmap.md)
## Ce qui change
## Critères d'acceptation
- [x] critère 1 (test : tests/…::test_…)
## Sécurité et données personnelles
(ce qui touche aux entrées, à l'accès, aux données ; « rien » si rien)
## Comment tester
## Captures (si écran) : maquette vs implémentation, à 390 × 844
```

## 4. Revue

Avant de proposer une PR, Claude Code se relit avec `/code-review`, et `/security-review` si la PR touche l'API, l'authentification, les données personnelles, la collecte ou Groq.

## 5. Définition de « fini » (Definition of Done)

Une fonctionnalité est finie quand **tout** est vrai :

- [ ] Tous ses critères d'acceptation (`08-roadmap.md`) sont couverts par des tests qui passent.
- [ ] Toute la suite passe : `pytest`, `ruff`, `mypy` (et côté frontend : lint, `tsc`, tests, build).
- [ ] Les garde-fous de `05-tests.md` §4 sont toujours verts.
- [ ] Aucune règle de `03-securite.md` n'est violée ; pas de secret dans le code.
- [ ] Pour un écran : fidèle à la maquette, accessible, vérifié en mobile 390 × 844.
- [ ] La doc est à jour : `CLAUDE.md` (« État actuel »), la case cochée dans `08-roadmap.md`, `docs/sources.md` si une source change, une ADR si une décision a été prise, `.env.example` si une variable a été ajoutée.
- [ ] Résumé à Idy : ce qui est fait, comment tester, ce qui reste ou bloque.
