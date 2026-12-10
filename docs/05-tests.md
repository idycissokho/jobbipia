# 05. Tests et TDD

## 1. Méthode : TDD, pour chaque fonctionnalité

1. **Rouge** : écrire d'abord les tests qui traduisent les critères d'acceptation de la fonctionnalité (`08-roadmap.md`). Les lancer, vérifier qu'ils échouent pour la bonne raison.
2. **Vert** : écrire le code le plus simple qui les fait passer.
3. **Refactoriser** : nettoyer en gardant les tests verts.
4. Lancer **toute** la suite backend (`cd backend && pytest`) avant de déclarer la fonctionnalité finie. Les tests existants de `test_matching.py` doivent rester verts.

Ne jamais modifier un test existant pour le faire passer sans l'accord d'Idy. Ne jamais désactiver, sauter (`skip`) ou supprimer un test qui échoue.

## 2. Pyramide

| Niveau | Où | Ce qu'on teste | Règles |
|---|---|---|---|
| Unitaire | `tests/unitaires/` | matching, normalisation, fraude, messages, quota Groq, règle 1 bip/jour | Rapides (< 1 s au total par module), sans réseau ni base. Faux objets pour les ports. |
| Contrat | `tests/unitaires/test_contrat_*.py` | toutes les `SourceOffres`, tous les `Canal` respectent le même contrat | Un test paramétré sur toutes les implémentations. |
| Intégration | `tests/integration/` | dépôts SQL, routes API, adaptateurs HTTP | PostgreSQL de test (conteneur ou base dédiée), `httpx.MockTransport` ou `respx` pour simuler Senjob, Liggeybi, Groq. **Jamais** d'appel réel à un site ou à Groq dans les tests. |
| Bout en bout | `frontend/e2e/` | inscription, liste des offres, détail, suppression du compte | Playwright, viewport mobile 390 × 844 (taille de la maquette). |

## 3. Données de test

- `backend/tests/annonces.csv` : vraies annonces, sert de référence pour la reconnaissance des métiers (≤ 5 % d'échec). L'enrichir quand on trouve un cas mal lu.
- Pages HTML de Senjob et Liggeybi : enregistrer **une copie** dans `tests/fixtures/` (sans donnée personnelle) et parser cette copie. Si le site change, on met la fixture à jour et le test montre ce qui casse.
- Profils de test fictifs (Awa, comme dans la maquette). Jamais de vraie personne.

## 4. Tests obligatoires (garde-fous du projet)

Ces tests doivent exister dès que la partie concernée existe, et ne jamais être retirés :

- Aucune donnée de profil n'est envoyée à Groq (on intercepte la requête et on vérifie son contenu).
- Une annonce déjà lue par Groq n'est jamais renvoyée.
- Groq indisponible ou à 80 % de quota : le pipeline termine quand même.
- Un utilisateur ne reçoit jamais plus d'un bip par jour, même si le pipeline tourne deux fois.
- Pas de bip sous 70 % (ni sous le seuil choisi par l'utilisateur).
- Une offre expirée n'est jamais envoyée.
- L'utilisateur A ne peut pas lire, modifier ou supprimer les données de B.
- La suppression du compte efface les données personnelles.
- Une source qui lève une erreur n'empêche pas les autres d'être collectées.
- Le robots.txt est respecté (une URL interdite n'est jamais demandée).

## 5. Couverture et CI

- Couverture visée : ≥ 90 % sur `matching.py`, `bipeur/`, `enrichissement/` ; ≥ 80 % globalement. La couverture est un indicateur, pas un but : un test doit vérifier un comportement.
- La CI (GitHub Actions) lance à chaque PR : `ruff`, `mypy`, `pytest` avec couverture, `pip-audit` ; côté frontend `lint`, `tsc`, tests, `npm audit`, build. Une PR rouge ne se fusionne pas.
