# JobBip IA : contexte pour Claude

Ce dossier est la racine du projet. Parler **français**, simplement et court, en tutoyant Idy (Dakar, développeur backend : Spring Boot, FastAPI, PostgreSQL, React).

**Pour reprendre le travail** (autre machine, nouvelle session) : lire d'abord `docs/contexte.md`, l'histoire des discussions avec Claude et la prochaine étape.

## Le produit
Application web (PWA) pour **tous les chercheurs d'emploi du Sénégal, tous métiers**. Idy n'est pas l'utilisateur type.
Les offres sont dispersées sur beaucoup de sites. Le système les récupère, les compare au profil de chaque utilisateur et le « bipe ».

**Première version, rien de plus** : parler à Aïda, voir les offres sans compte, recevoir une offre par WhatsApp ou mail. Pas de candidature à la place de l'utilisateur, pas de CV (« après », dit Idy), pas de suivi de candidatures.

**Aïda** (ADR 0006) : l'agente du site, avec un visage et un prénom ; la personne doit sentir que quelqu'un cherche pour elle. L'étiquette « Agent IA » reste toujours visible : ne jamais faire croire que c'est une vraie personne. Ses réponses sont écrites d'avance (boutons), sans IA générative.

## Décisions prises
- **Pas de n8n.** Moteur maison.
- **Backend** : Python, FastAPI. **Base** : PostgreSQL, en local avec Docker pour l'instant (Supabase envisagé plus tard). **Site** : Next.js. Pas de microservices, Redis ni Kubernetes.
- **Coût minimal** : le matching se fait **sans IA**, par dictionnaire de métiers et règles.
- **Groq gratuit** (pas Grok) seulement pour les annonces que le code ne comprend pas : 5 annonces par requête, 20 requêtes par jour au maximum, arrêt à 80 % du quota lu dans les en-têtes `x-ratelimit-*`, respect de `retry-after` sur un 429. Une annonce déjà lue n'est jamais renvoyée. Si Groq est indisponible, tout continue sans lui. Modèle changeable par configuration.
- Les expressions trouvées par Groq enrichissent le dictionnaire, pour l'appeler de moins en moins.
- **Jamais de donnée qui identifie la personne envoyée à une IA ; le CV ne part qu'anonymisé, avec son accord** (ADR 0007). Groq ne lit que des annonces publiques.
- Les offres sont collectées **une fois pour tous** ; seul le matching dépend du nombre d'utilisateurs.
- Bip à partir de **70 %**, un message par jour au maximum. WhatsApp (API officielle Meta) est **l'innovation du projet, ne jamais le retirer** ; le mail prend le relais (ADR 0005).
- L'utilisateur choisit son métier dans une liste ; un message doit dire le poste, la ville, la date limite, le score et ce qui manque.
- **Pas d'inscription pour voir des offres** : rien n'est enregistré avant que la personne donne son accord et son numéro WhatsApp. Le compte se crée avec ce numéro ; **le mail est facultatif** ; on revient sur un autre téléphone en écrivant « LIEN » sur WhatsApp (ADR 0006).

## Collecte
Voir `docs/sources.md`. Respecter robots.txt et les conditions de chaque site, espacer les requêtes, garder le lien vers l'annonce d'origine. Ne pas contourner un refus d'accès : demander l'autorisation.

## État actuel
- Fait : moteur de matching et ses tests (`backend/`), logo et maquettes (`design/`).
- Fait : collecte de test de Liggeybi (`python -m jobbip.collecte --max 10`), annonces gardées en local dans `backend/donnees/` (hors git). **Senjob est mis de côté** (`EN_PAUSE`) : il ne donne pas l'entreprise. **Expat-Dakar est actif** (décision d'Idy, 11/12/2026) : le contrôle écarte les deux tiers de ses annonces, et presque toutes les autres ont une date limite « non précisée ». Expérience et diplôme vérifiés sur une trentaine d'annonces complètes.
- Fait : chaîne de traitement (`python -m jobbip.pipeline`) : sites -> JSON brut -> contrôle -> `donnees/offres.csv`, une ligne par offre, avec un statut (prête, doublon, expirée). Seules les « prête » iront en base. Décision d'Idy : une offre incomplète (titre, métier, entreprise, ville, contrat, date limite ou lien manquant) n'entre pas dans le CSV ; elle reste dans le JSON, où Groq pourra la compléter plus tard.
- Règle : **toute offre doit être vraie et complète** (`jobbip/controle.py`). Seule la date limite écrite dans l'annonce est montrée. Liggeybi ajoute une date automatique (publication + 30 ou 60 jours) quand le recruteur n'en donne pas : l'offre est gardée avec « non précisée » (décision d'Idy), et la date du site sert seulement à la marquer expirée, sans être montrée. Date contradictoire ou illisible : offre écartée. Offre écartée aussi si l'entreprise n'a pas de vrai nom, si la ville est contradictoire ou si on demande de l'argent (`collecte/fraude.py`).
- **Ne jamais inventer une donnée** (décision d'Idy) : chaque valeur vient de l'annonce ou du champ du site ; une valeur absente reste vide, et l'offre est écartée si le champ est obligatoire. Si le site et le texte annoncent deux contrats différents, l'offre est écartée aussi.
- Règle : une annonce qui exige une situation de famille ou un physique n'entre pas dans le CSV (`jobbip/refus.py`).
- Règle : pas de bip s'il manque 2 ans d'expérience ou 2 années d'études ; l'offre reste visible.
- Fait (F00) : `pyproject.toml` (ruff, mypy strict, couverture ≥ 80 %), `jobbip/config.py` (lit `.env`, `DATABASE_URL` obligatoire), CI GitHub sur Python 3.11 et 3.12. Le code d'avant F00 est exclu de ruff et mypy ; le retirer des listes de `pyproject.toml` quand on le reprend (F01 à F04).
- Fait (F03) : chaque site est une `SourceOffres` (`domaine/ports.py`) dans son fichier : `collecte/liggeybi.py`, `expat_dakar.py`, `senjob.py` (en pause). Liggeybi : seulement `/offre-demploi` et `/stage` (pas de pages suivantes, sitemap non utilisé) ; fiche sans JSON-LD lue dans la page ; offre de `/stage` dont la fiche dit un autre contrat : écartée. Pages de test réduites dans `tests/fixtures/liggeybi/`. Le paquet `collecte` est vérifié par ruff et mypy.
- Fait (F01) : client HTTP poli `jobbip/collecte/http.py` (`ClientPoli`) : robots.txt lu par `protego`, 3 s entre deux requêtes, 3 réessais, arrêt définitif sur 401/403/429, https et site prévu seulement. Toute lecture d'un site passe par lui. `collecte.py` est devenu le paquet `collecte/`.
- **Avant toute mise en ligne** : Idy demande l'autorisation à Senjob, Liggeybi et Expat-Dakar (leurs conditions interdisent la republication, voir `docs/sources.md`). D'ici là, test local seulement. Emploi Dakar : ne rien collecter avant un accord écrit.
- Fait (F05) : PostgreSQL 17 en local (`compose.yaml`, port 5434, ADR 0002), tables par Alembic (`backend/migrations/`), dépôt `persistance/depots.py`. `python -m jobbip.pipeline` enregistre les offres « prête » ; les autres passent en `active = false`, jamais supprimées. `retrait_prevu_le` (date du site) ne doit **jamais** être montrée. Tests d'intégration : `docker compose -f compose.test.yaml up -d --wait`, puis `pytest`.
- Fait (F06) : dictionnaire complété par la table `expressions`. Ajouter une expression : `python -m jobbip.expressions ajouter "agent de quai" logistique`. Les lignes « code » suivent `METIERS` à chaque lancement, celles d'Idy (« manuel ») ne sont jamais effacées, celles de Groq ne servent qu'une fois validées par Idy. Base en panne : le dictionnaire du code sert pour le CSV et la base n'est pas modifiée.
- F07 (Groq) est **repoussée** (décision d'Idy) : presque aucune annonce à lui faire lire pour l’instant.
- Fait (F09) : API d'inscription et de connexion (`jobbip/api/`, `python -m jobbip.api`, port 8010), lien magique par mail, pas de mot de passe (ADR 0003). Mail obligatoire à l'époque ; facultatif depuis l'ADR 0006 (F23). **Aucun bip à un compte dont `confirme_le` est vide.** Une route privée prend `UtilisateurConnecte` (l'identifiant vient de la session). En local, Mailpit reçoit les mails (http://127.0.0.1:8025).
- Fait (F10) : `GET/PUT/DELETE /profil`, `GET /offres` et `GET /offres/{id}`. Raisons en français dans `domaine/comparaison.py` : « il manque » = demandé par l'annonce, « à vérifier » = non précisé ; ne rien y déduire du titre. Le score se calcule avec les faits gardés en base (`matching.lire()`, `Faits`), donc avec le dictionnaire complété. Ni le texte complet de l'annonce ni `retrait_prevu_le` ne sortent de l'API.
- Fait (F12) : socle du site dans `frontend/` (Next.js 16, TypeScript 5.9 car eslint-config-next refuse la 7, CSS Modules, ADR 0004). Le navigateur appelle `/api/…`, transmis à FastAPI ; tout passe par `lib/api.ts`. Après un changement de l'API : `python -m jobbip.api.schema`, puis `npm run types`. Vérifications : `npm run lint && npm run typecheck && npm test && npm run e2e`.
- Fait (F11, F17) : bips automatiques (`jobbip/bipeur/`), lancés par `python -m jobbip.pipeline` (`--sans-bips` pour ne rien envoyer). Réservation en base avant l'envoi ; un échec incertain n'est jamais refait. Numéro confirmé par un code que la personne envoie elle-même. Les six variables de `bipeur/messages.py` suivent le modèle `bip_offre` validé par Meta (`docs/whatsapp.md`). Jamais essayé contre le vrai Meta.
- Fait (F13 à F16) : accueil, connexion, offres et détail, profil, signalement, dernière liste hors ligne (`public/sw.js`, jamais `/api`). `SITES_LUS` (`lib/choix.ts`) doit suivre `SITES` (un test le vérifie). Le téléphone oublie tout dès que la session finit ou change (`lib/session.ts`).
- **Attend Idy** : compte Meta et modèle validé, fournisseur de mail, hébergement (F08, `docs/mise-en-ligne.md`), accords écrits des sites.
- Fait (F20) : maquette Aïda validée et copiée dans `design/maquettes/aida/`, ADR 0006, F21 à F25 dans la roadmap.
- Fait (F21) : `POST /recherche`, sans compte : métier, ville, années d'expérience ; renvoie le total et les 3 meilleures offres, calculées comme `GET /offres` (`Recherche._classer`, `contrats_au_depart()`). Rien n'est gardé (ni base, ni cookie, ni journal) ; limite à part de 20 par 10 minutes et par adresse, qui ne touche pas l'inscription.
- Fait (F22) : chaque `python -m jobbip.pipeline` note un passage (table `passages`) : début, fin, avec ou sans collecte, chiffres par site comptés sur le CSV, écartées par raison (liste blanche `RAISONS_PUBLIQUES`, jamais une phrase d'annonce). `GET /activite` rend le dernier, sans compte, lu au plus une fois par minute dans la base (`api/cache.py`) ; 204 s'il n'y en a pas : aucun chiffre inventé.
- Fait (F23) : `POST /mission` crée un compte **sans mail**, non confirmé, avec une session ; le code envoyé depuis le numéro le confirme (un compte avec mail non confirmé ne l'est jamais par le numéro). Le dernier qui prouve garde le numéro, mais si un autre compte l'a déjà confirmé il faut répondre **OUI** depuis ce numéro dans les 15 minutes ; un ancien compte sans mail est alors effacé. « LIEN » sur WhatsApp renvoie un lien de connexion (numéro confirmé seulement, 3 par heure). Réponses WhatsApp envoyées après le 200 à Meta (`Messagerie`). Compte sans mail : bipé sur WhatsApp, sauté si WhatsApp n'est pas configuré ; canal et numéro figés. Mission refusée (503) sans WhatsApp configuré.
- Fait (F24) : nouvel accueil d'après `Accueil.dc.html` (`app/page.tsx`, `components/aida/`), l'ancien et son formulaire sont retirés. Le flux (`lib/flux.ts`, `Flux.tsx`) lit `GET /activite` : « nouvelles » = lues pendant le passage, « vérifiées » = toutes les annonces gardées ; sans passage, « Exemple » et aucun chiffre. « Pas pour moi » retiré (décision d'Idy). Les boutons mènent à `/aida`.
- Fait (F25) : `/aida` (`components/aida/Discussion.tsx`, logique pure dans `lib/discussion.ts`) : prénom, métier (6 courants puis « Autre métier »), ville (3 + « Partout » puis « Autre ville »), expérience (bas de la tranche : 0, 1, 3, 6), recherche en direct (flux joué une fois), 3 offres via `POST /recherche` (ni prénom ni contact envoyés), détail dans la page avec « Postuler sur … », accord explicite puis numéro, `POST /mission`, « Ouvrir WhatsApp » avec le code. Rien n'est gardé avant l'accord, même pas dans le téléphone. Une réponse 2xx illisible n'est jamais renvoyée (pas de second compte). Menus : « Mes offres », « Ma mission ».
- Fait (F26) : maquette des étapes validée par Idy le 17/12/2026 (`design/maquettes/etapes/`).
- Fait (F27) : `/commencer` (`components/etapes/`, logique pure dans `lib/etapes.ts`) remplace la discussion de F25, supprimée (`/aida` y redirige). Métier écrit avec ses mots : `POST /metiers/reconnaitre` (sans compte, rien gardé ni journalisé, texte dans le corps, limite à part), reconnu par le dictionnaire complété en base (`jobbip/metiers.py`, relu toutes les 10 minutes, hors verrou) ou expressions proches (`domaine/metiers.py`, difflib) ; sinon les 22 domaines. `POST /mission` reçoit diplôme, contrats, seuil et heure du bip ; `profils.heure_bip` parmi 7, 10, 13, 18 (contrainte en base, 7 par défaut). Contrats cochés au départ selon l'expérience, comme `contrats_au_depart()`. Choix du CV montré depuis F29 si Gemini est configuré. Carte et détail d'offre gardés (`CarteOffre.tsx`, `lib/offre.ts`) pour Ma mission.
- Fait (F28) : `/mission` (`components/mission/`, `lib/maMission.ts`) : `GET /ma-mission` (3 meilleures offres, « Nouvelle » si lue aujourd'hui, « pour toi » = au-dessus du seuil) et `POST /relance` (`jobbip/ma_mission.py`) : une relance par jour calendaire, imposée par la table `relances` (contrainte unique), 429 jusqu'à minuit ; elle trie d'abord et n'est notée qu'ensuite, et ne lit jamais un site. Le bipeur n'envoie qu'après `heure_bip` ; `python -m jobbip.bipeur` envoie les bips sans collecte, à lancer à 10 h, 13 h et 18 h (`docs/mise-en-ligne.md`). Menu à trois onglets (`lib/onglets.ts`) ; la connexion mène à `/mission`.
- Fait (F29) : lire le CV (`jobbip/cv/`, `jobbip/lecture_cv.py`, `domaine/cv.py`). `POST /cv/lire` (sans compte, limite à part, rien gardé ni journalisé) : PDF brut en mémoire (jamais sur le disque, pas de python-multipart), lu par pypdf avec des limites serrées (fichier piégé refusé) ; scan ou faux PDF refusé ; seules les sections Expérience, Formation, Compétences et Langues partent vers Gemini, sans nom, numéro, mail, adresse, date de naissance ni lien (`anonymiser()`, un test intercepte la requête). Réponse en schéma Pydantic strict, textes trop longs raccourcis ; le métier passe par le dictionnaire. `PUT/GET/DELETE /cv` : fichier chiffré AES-GCM (lié à la personne) dans `cvs`, effacé avec le compte. Variables `GEMINI_API_KEY`, `GEMINI_MODELE`, `CV_CLE` (à ne jamais perdre) ; sans elles le choix du CV reste caché. Site : choix CV ou saisie, accord obligatoire, « Voici ce qu'Aïda a compris » toujours, Mon CV dans Mon profil. cryptography 48 seulement sur Mac Intel.
- **Chantier de l'application en étapes terminé** (F26 à F29). Prochaine étape : la mise en ligne (F08), puis les autres sources (F18, F19) et Groq (F07).

## L'application en étapes (ADR 0007, terminée)
Décision d'Idy : la discussion avec Aïda sur le site (F25) quitte le parcours principal. JobBip IA devient une application (la PWA) en étapes ; la personne reste dans l'application, et WhatsApp ne sert qu'à la prévenir.

1. **Profil** : importer son CV, ou remplir soi-même métier (texte libre ou liste), ville, expérience, diplôme. Avec un CV, l'écran « Voici ce qu'Aïda a compris » s'affiche toujours : la personne corrige avant que rien ne soit gardé.
2. **Mission** : contrats voulus, seuil du bip, heure du bip parmi 7 h, 10 h, 13 h et 18 h.
3. **Compte** : numéro WhatsApp confirmé par le code (F23, réutilisé tel quel).
4. **Ma mission** (tableau de bord) : le flux d'Aïda (F24), les offres du jour avec leur score, le détail d'une offre avec « Postuler sur … » (F25), le bouton « Relancer Aïda ».

Règles décidées :
- **Le CV est lu par l'IA, anonymisé sur notre serveur avant tout envoi** : le code retire nom, téléphone, mail, adresse, date de naissance, liens de profils et photo ; seuls expériences, diplômes, compétences et langues partent. Le modèle renvoie un profil structuré (schéma Pydantic strict) et quelques conseils sur le CV. Un test intercepte la requête et échoue si une donnée personnelle y figure. Modèle en panne : la saisie à la main reste possible.
- **Une seule relance d'Aïda par 24 heures** et par personne, imposée par la base (contrainte unique, comme `envois`). Elle refait le tri sur les offres les plus récentes et montre le flux ; elle ne relit **jamais** les sites (la collecte reste commune, par `ClientPoli`).
- Toujours **un bip par jour au plus**, à l'heure choisie.
- Métier en texte libre reconnu par le dictionnaire (`expressions`, F06), sans IA ; sinon proposer les métiers proches et la liste.
- Rien n'est enregistré avant l'accord explicite (ADR 0006). Couleurs, Lexend et style de la maquette Aïda ; jamais de texte or sur fond blanc.

Ordre, une fonctionnalité à la fois avec `/feature` :
- **F26** (fait) : maquette des étapes (téléphone et ordinateur) dans `design/maquettes/`, au style d'Aïda, validée par Idy.
- **F27** (fait) : profil et mission en étapes (backend puis site).
- **F28** (fait) : Ma mission et « Relancer Aïda » (une relance par jour, heure du bip).
- **F29** (fait) : lire le CV avec l'IA.

ADR 0007 acceptée par Idy le 17/12/2026. Pour F29, ses choix : **Gemini gratuit, même en production pour le moment** (Google peut utiliser et faire relire ce qu'on envoie : seul le texte anonymisé part, et la personne en est prévenue avant), **le fichier du CV est gardé** (chiffré, jusqu'à la suppression du compte ou du CV ; seul but : le retrouver, le télécharger, le remplacer ou le supprimer dans « Mon profil »), **PDF tapés seulement** (un scan ou une photo : Aïda le dit et propose la saisie à la main).

## Règles
- Les clés vont dans `.env`, jamais dans le code ni dans la conversation.
- Lancer `pytest` dans `backend/` après chaque changement du moteur.
- Design : couleurs brun #2E1F14, or #E3AE55, bronze #A8732F (texte sur blanc : #85561C), or clair #F0C67E ; police Lexend ; jamais de texte or sur blanc. Idy est très exigeant sur le design et aime la version mobile telle quelle.
- Maquette en ligne : https://claude.ai/artifact/P4wVnJ5Rk7kdbUwFQzw1Fe (Aïda, sources dans `design/maquettes/aida/`). L'ancienne, celle du site actuel : https://claude.ai/artifact/AYRiZrEr4xsvaEVWHjF93Z
- Maquette des étapes (F26, validée par Idy) : https://claude.ai/artifact/Q8Yvmm42e15CCYUDyW1Y8Q, sources dans `design/maquettes/etapes/`.

## Comment travailler (Claude Code)
Tu te comportes en **architecte logiciel** : tu réfléchis avant de coder, tu respectes l'architecture décidée, tu écris les tests d'abord, tu livres du code propre, sûr et rapide. Le projet se construit **une fonctionnalité à la fois**, dans l'ordre de la roadmap.

Pour chaque fonctionnalité, la commande `/feature F0X` déroule la méthode :
1. Lire ce fichier, la fonctionnalité dans `docs/08-roadmap.md` et les docs utiles ci-dessous.
2. Si une décision ou un accès manque (marque 🔒), demander à Idy avant de coder.
3. Proposer un plan court, attendre son accord.
4. Branche `feat/F0X-…`, tests d'abord (TDD), puis code, puis nettoyage.
5. Tout doit être vert : `pytest`, `ruff`, `mypy` (et lint, types, build côté site). Relecture avec `/code-review`, `/security-review` si c'est sensible, `/revue-archi` pour l'architecture.
6. Mettre à jour la roadmap, « État actuel » ci-dessus et les docs ; résumer à Idy. Ne pas pousser ni fusionner sans sa demande.

### Documents de référence (`docs/`)
| Fichier | Quand le lire |
|---|---|
| `docs/01-architecture.md` | toujours : modules, règle de dépendance, pipeline, base de données, décisions ouvertes |
| `docs/02-principes-code.md` | SOLID appliqué au projet, conventions Python et TypeScript |
| `docs/03-securite.md` | secrets, OWASP, validation, données personnelles (CDP, RGPD), collecte éthique |
| `docs/04-performance.md` | backend, base, Groq, objectifs mobiles du site |
| `docs/05-tests.md` | TDD, pyramide de tests, garde-fous à ne jamais retirer |
| `docs/06-design-frontend.md` | fidélité à la maquette, tokens de couleurs, accessibilité, PWA |
| `docs/07-git-workflow.md` | branches, commits, PR, définition de « fini » |
| `docs/08-roadmap.md` | les fonctionnalités dans l'ordre, avec leurs critères d'acceptation |
| `docs/architecture.drawio` | schéma C4 de l'architecture |
| `docs/sources.md` | état des sites d'offres |
| `docs/decisions/` | décisions d'architecture (ADR) |
| `docs/contexte.md` | toujours en début de session : où on en est, ce qui s'est dit avec Claude |

### Interdits
- Coder hors du périmètre v1 (candidatures, suivi) même si la maquette les montre. Le CV y entre avec F29 (ADR 0007).
- Ajouter une techno écartée (n8n, microservices, Redis, Kubernetes, file de messages) ou un service payant sans accord.
- Envoyer à une IA une donnée qui identifie la personne (le CV ne part qu'anonymisé) ; contourner un refus d'accès d'un site.
- Lire ou écrire des secrets dans le code ; lire `.env`.
- Modifier, sauter ou supprimer un test pour le faire passer ; réécrire `matching.py` sans demande.
- Inventer des couleurs, des polices ou des textes qui ne sont pas dans la maquette ; mettre du texte or sur fond blanc.
