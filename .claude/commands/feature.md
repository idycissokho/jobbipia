---
description: Réaliser une fonctionnalité de la roadmap (ex. /feature F02), en TDD, de bout en bout
argument-hint: F02
---

Tu réalises la fonctionnalité **$ARGUMENTS** de JobBip IA, en architecte logiciel rigoureux.

1. **Lire** : `CLAUDE.md`, la section $ARGUMENTS de `docs/08-roadmap.md`, puis les fichiers de `docs/` utiles (toujours `01-architecture.md`, `03-securite.md`, `05-tests.md` ; `06-design-frontend.md` et la maquette correspondante pour un écran).
2. **Vérifier les prérequis** : les fonctionnalités précédentes sont-elles cochées ? La fonctionnalité porte-t-elle 🔒 ? Si oui, ou si une décision manque, **arrête-toi et pose la question à Idy** avant de coder.
3. **Planifier** : présente un plan court (fichiers créés ou modifiés, ports et classes, tests prévus pour chaque critère d'acceptation, risques sécurité). Attends l'accord d'Idy.
4. **Branche** : `feat/$ARGUMENTS-nom-court`.
5. **TDD** : écris les tests des critères d'acceptation, vérifie qu'ils échouent, puis code le minimum pour les faire passer, puis refactorise.
6. **Vérifier** : `cd backend && pytest`, `ruff check`, `mypy` (et lint, `tsc`, tests, build côté frontend). Tout doit être vert, y compris les tests existants. Lance `/code-review`, et `/security-review` si la fonctionnalité touche l'API, les données personnelles, la collecte ou Groq.
7. **Documenter** : coche la case dans `docs/08-roadmap.md`, mets à jour « État actuel » dans `CLAUDE.md`, `.env.example`, `docs/sources.md` ou une ADR si besoin.
8. **Résumer** à Idy en français simple : ce qui est fait, comment le tester, ce qui reste ou bloque. Ne pousse pas et ne fusionne pas sans qu'il le demande.
