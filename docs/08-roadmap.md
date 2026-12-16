# 08. Roadmap : fonctionnalité par fonctionnalité

Règles :
- On fait **une fonctionnalité à la fois, dans l'ordre**. On ne commence pas F(n+1) avant que F(n) soit finie (voir la définition de « fini » dans `07-git-workflow.md`).
- Chaque critère d'acceptation devient au moins un test, écrit **avant** le code (`05-tests.md`).
- Cocher la case quand c'est fini et mettre à jour « État actuel » dans `CLAUDE.md`.
- Une fonctionnalité marquée 🔒 attend une décision ou un accès d'Idy : demander avant de commencer.
- Périmètre v1 : parler à Aïda, voir les offres (sans compte), recevoir une offre par WhatsApp ou mail. Rien d'autre.

---

## Phase 0. Socle

### [x] F00. Socle backend et qualité
Structure de `backend/` selon `01-architecture.md`, outillage.
- `backend/pyproject.toml` configure `ruff`, `mypy`, `pytest`, couverture ; `requirements.txt` épinglé (+ `requirements-dev.txt`).
- `jobbip/config.py` (pydantic-settings) lit `.env` ; `.env.example` sans valeurs ; `.gitignore` couvre `.env`, `.venv`, `__pycache__`, `node_modules`, `.next`.
- GitHub Actions : lint, types, tests, `pip-audit` sur chaque PR.
- **Critères** : `pytest` passe (tests existants inchangés) ; `ruff check` et `mypy` passent sur le nouveau code ; une variable obligatoire absente de `.env` fait échouer le démarrage avec un message clair ; aucun secret dans le dépôt.

---

## Phase 1. Collecte (prochaine étape prévue dans CLAUDE.md)

### [x] F01. Client HTTP poli
`collecte/http.py`.
- **Critères** : lit et respecte `robots.txt` (une URL interdite n'est jamais demandée, testé) ; délai minimum configurable entre deux requêtes au même site (défaut 3 s) ; User-Agent identifiant JobBip IA ; timeouts ; 3 retries max avec backoff sur erreurs réseau et 5xx ; sur 403/429 : arrêt de la source, log clair, **aucun contournement** ; tests avec `httpx.MockTransport`, aucun appel réel.

### [ ] F02. Collecteur Senjob
**En pause** : Senjob ne donne pas l'entreprise dans ses champs, donc aucune offre ne serait complète (`EN_PAUSE` dans `collecte/__init__.py`). `collecte/senjob.py` existe depuis F03, mais les critères ci-dessous ne sont pas remplis (pas de fixture Senjob, pagination non testée).

`collecte/senjob.py` implémente `SourceOffres`.
- Liste publique `https://senjob.com/sn/offres-d-emploi.php` (40 offres par page), puis la fiche complète de chaque offre nouvelle.
- **Critères** : sur une fixture HTML enregistrée, extrait titre, entreprise, ville, date limite, type de contrat, lien absolu, texte complet ; pagination gérée avec un plafond ; une offre déjà connue (même lien) n'est pas rechargée ; jamais d'URL de CV ou de profil ; une fiche mal formée est ignorée et loggée sans arrêter la source ; test de contrat `SourceOffres` vert.

### [x] F03. Collecteur Liggeybi
Fait : port `SourceOffres` (`domaine/ports.py`), une classe par site (`liggeybi.py`, `expat_dakar.py`, `senjob.py`), copies réduites des pages dans `tests/fixtures/liggeybi/`. Choix d'Idy : le site n'a pas de pages suivantes, on lit seulement les deux listes (pas le sitemap) ; une fiche sans bloc JobPosting est lue dans les champs affichés. Une offre rangée en stage dont la fiche annonce un autre contrat est écartée.

`collecte/liggeybi.py`, pages `https://liggeybi.com/offre-demploi` et `https://liggeybi.com/stage`.
- **Critères** : mêmes critères que F02 ; les offres de la page stage ont le contrat « stage ».

### [ ] F04. Normalisation, dédoublonnage, fraude
`collecte/normalisation.py`, `collecte/fraude.py`.
- **Déjà fait** : contrôle de vérité (`controle.py`), annonces qui demandent de l'argent (`collecte/fraude.py`), expirées marquées, première version de `pipeline.py` (sites -> JSON -> contrôle -> CSV). **Reste** : garder les deux liens d'un doublon, entrer dans l'architecture cible (`SourceOffres`). Depuis F22, le contrôle tourne trois fois par lancement (`executer`, `mettre_en_base`, `relever`) : en reprenant la chaîne, faire rendre son relevé à `executer` pour revenir à un seul passage (environ 13 tests de `test_pipeline*.py` à adapter, sans changer ce qu'ils vérifient).
- **Critères** : réutilise `norm()` et `cle()` ; la même offre vue sur deux sites (même `cle`) n'est gardée qu'une fois, avec les deux liens ; une offre sans entreprise n'est jamais fusionnée ; texte HTML nettoyé (aucune balise, aucun script ne survit) ; les annonces qui demandent de l'argent (frais de dossier, de formation, dépôt…) sont écartées et comptées, testé sur au moins 10 exemples positifs et 10 négatifs ; offres expirées écartées.

### [ ] F04b. Validation sur de vraies annonces complètes
Point resté ouvert dans `CLAUDE.md` : tester `annees()` et `diplome()` sur de vraies annonces complètes.
- **Critères** : au moins 30 annonces réelles complètes ajoutées en fixtures (sans donnée personnelle) avec les valeurs attendues ; taux d'erreur mesuré et noté ; corrections de `matching.py` faites sous tests, sans casser `test_matching.py`.

---

## Phase 2. Données

### [x] F05. Base de données et dépôts (PostgreSQL local, ADR 0002)
`persistance/`, `migrations/` (Alembic).
- **Critères** : tables de `01-architecture.md` §6 créées par migration ; contraintes uniques : `offres.lien`, `envois(utilisateur_id, jour)`, `groq_lus.offre_id`, `expressions.expression` ; index de `04-performance.md` ; dépôts testés sur une vraie base PostgreSQL de test ; les tables ne sortent pas de `persistance/` ; migration descendante (`downgrade`) qui fonctionne.

### [x] F06. Dictionnaire de métiers en base
- **Critères** : `METIERS` est chargé en base au premier démarrage (origine « code ») ; `metiers()` peut recevoir un dictionnaire injecté, le comportement par défaut ne change pas (`test_matching.py` vert, ≤ 5 % d'échec sur `annonces.csv`) ; les regex sont compilées une seule fois par chargement ; une expression ajoutée en base est reconnue au prochain passage.

---

## Phase 3. Enrichissement Groq

### [ ] F07. Enrichisseur Groq avec quotas 🔒 (clé Groq dans `.env` par Idy)
**Repoussée le 11/12/2026 (décision d'Idy)** : sur Liggeybi, 1 annonce sur 36 seulement n'a pas de métier reconnu ; `python -m jobbip.expressions ajouter` suffit. À reprendre quand d'autres sites seront actifs. F09 et F10 passent avant, F08 attend le choix de l'hébergement.

`enrichissement/groq.py`, `enrichissement/quota.py`.
- **Critères** :
  - seules les offres dont `metiers()` ne trouve rien sont envoyées ;
  - 5 annonces maximum par requête, 20 requêtes maximum par jour ;
  - lit `x-ratelimit-*` et s'arrête à 80 % du quota ; sur 429, respecte `retry-after` puis s'arrête pour la journée si besoin ;
  - une annonce déjà lue (`groq_lus`) n'est **jamais** renvoyée ;
  - **aucune donnée personnelle** dans la requête : test qui intercepte le corps et échoue si un champ de profil, un e-mail ou un téléphone y figure ; le module n'importe pas `Profil` ni le dépôt des utilisateurs ;
  - réponse Groq validée par un schéma Pydantic strict ; réponse invalide = ignorée et loggée ;
  - les expressions trouvées sont enregistrées dans `expressions` (origine « groq », `validee = false`) : elles ne servent qu'après validation par Idy (décidé en F06) ;
  - Groq indisponible, clé absente ou quota atteint : le pipeline continue sans lui (testé) ;
  - modèle configurable dans `.env`.

---

## Phase 4. Pipeline et bips

### [ ] F08. Pipeline quotidien 🔒 (hébergement et planificateur : confirmer)
**Le code est prêt** : collecte, base, bips et ménage en une commande. Reste le choix d'Idy : `docs/mise-en-ligne.md`.

`jobbip/pipeline.py`, lancé par `python -m jobbip.pipeline`.
- **Critères** : enchaîne collecte → normalisation → enrichissement → matching → bips ; **idempotent** (deux lancements le même jour = mêmes offres, aucun bip en double) ; une source en erreur n'arrête pas les autres ; résumé chiffré dans les logs ; code de sortie non nul si tout a échoué ; le planificateur externe est documenté dans le README ; appelle `DepotComptes.purger()` chaque jour (aujourd'hui, le ménage ne se fait qu'à chaque demande d'inscription ou de lien) ; règle l'IP réelle derrière le proxy et donne `API_URL` à la construction du site (ADR 0004).

### [x] F09. API : inscription, consentement, connexion
Choix d'Idy (ADR 0003) : lien magique, adresse mail obligatoire (WhatsApp en F17), années d'expérience demandées, diplôme et ville dans une liste.
- **Critères** : inscription avec prénom, métier choisi dans la liste, e-mail, années d'expérience, diplôme et ville ; validation Pydantic stricte (`03-securite.md` §3) ; consentement obligatoire et horodaté ; connexion par lien magique (si retenu) : usage unique, 15 min ; limitation de débit ; message identique que l'e-mail existe ou non ; cookies `HttpOnly`/`Secure`/`SameSite` ; aucune donnée personnelle dans les logs.

### [x] F10. API : profil (voir, modifier, supprimer) et offres
Choix d'Idy : « il manque » (demandé par l'annonce) séparé de « à vérifier » (non précisé) ; stage et alternance non cochés au départ à partir de 2 ans d'expérience ; `score()` reçoit les faits déjà lus (`Faits`). Le texte complet de l'annonce n'est jamais renvoyé, seulement le lien.
- **Critères** : `GET/PUT /profil` ne touche que le profil de l'utilisateur connecté (test A ≠ B → 404) ; `DELETE /profil` efface les données personnelles (test) ; `GET /offres` renvoie les offres non expirées triées par score, avec score, raisons (« Ce que tu as ») et points à vérifier (« Ce qui te manque »), lien d'origine, pagination bornée ; filtre par contrat et score minimum (comme l'écran « Mes offres ») ; p95 < 300 ms sur 1 000 offres ; schéma OpenAPI propre.

### [x] F11. Bipeur e-mail
ADR 0005. Essayé avec Mailpit. Reste à Idy : choisir le fournisseur et remplir `SMTP_*`.

`bipeur/service.py`, `bipeur/messages.py`, `bipeur/canaux/email.py`.
- **Critères** : seulement aux comptes confirmés (`confirme_le`) ; bip seulement si score ≥ 70 % et ≥ seuil de l'utilisateur ; **un message par jour maximum** (contrainte en base + test du double lancement) ; s'il n'y a rien, on n'écrit pas ; le message contient poste, entreprise, ville, date limite, score et ce qui manque, au format de l'exemple de la landing (« Bip ! Bonjour Awa, une offre te correspond à 82 % … Il te manque : … Voir l'offre ») ; lien de désinscription dans chaque e-mail ; plusieurs offres le même jour : on envoie la meilleure (ou une liste courte dans le même message) ; échec d'envoi = retenté au prochain passage, sans doublon.

---

## Phase 5. Site web (PWA)

### [x] F12. Socle frontend
Choix d'Idy (ADR 0004) : l'API passe par le site (`/api`), CSS Modules sans Tailwind, la maquette l'emporte sur nos règles (graisse 700, couleurs et tailles en plus). Lecture hors ligne en F14.
- **Critères** : Next.js App Router + TypeScript strict dans `frontend/` ; tokens de `06-design-frontend.md` §2 dans `globals.css`, aucune couleur en dur ailleurs (vérifié par une règle de lint ou un test) ; Lexend via `next/font` ; manifest et icônes depuis `design/logo/` ; `lib/api.ts` typé ; ESLint, Prettier, Playwright configurés ; CI frontend verte.

### [x] F13. Page d'accueil et inscription (`Landing.dc.html`)
**Reste à mesurer** : Lighthouse mobile (pas encore lancé). L'accessibilité est vérifiée par axe dans les tests Playwright.

- **Critères** : reproduction fidèle de la landing (sections, textes mot pour mot, couleurs, animations avec `prefers-reduced-motion`) ; formulaire « Créer mon alerte » branché sur F09 avec les mêmes messages d'erreur que la maquette ; écarts décidés en F09, à montrer à Idy : WhatsApp et mail proposés ensemble, question « années d'expérience » ajoutée, métier, diplôme et ville en listes ; page `/connexion` qui lit le jeton après `#` et l'envoie par `POST /connexion`, puis montre le profil à vérifier après la première connexion (quelqu'un d'autre a pu remplir le formulaire avec cette adresse) ; case de consentement non cochée par défaut ; liste « Les sites lus » qui reflète les sources réellement actives ; Lighthouse mobile ≥ 90 / 95 / 95 ; capture 390 × 844 comparée à la maquette.

### [x] F14. Mes offres et détail d'une offre (`Main.dc.html`, `AppWeb.dc.html`)
- **Critères** : liste avec score, titre, ligne entreprise/ville, filtres de contrat, état vide (« Aucune offre avec ces critères… ») ; détail avec « Ce que tu as / Ce qui te manque » et une section « À vérifier » à ajouter à la maquette (F10, à montrer à Idy), date limite et jours restants, lien vers l'annonce d'origine ; « Reçois cette offre » par mail (WhatsApp quand F17 est fait) ; **pas** de bouton « Préparer ma candidature » ni d'onglet « Candidatures » ; version bureau d'après `AppWeb` ; dernière liste lisible hors ligne ; tests Playwright mobile.

### [x] F15. Écran profil
- **Critères** : modifier métier, ville, contrats, diplôme, seuil (« Me biper à partir de … % »), canal ; bouton « Tout supprimer » avec confirmation, branché sur `DELETE /profil` ; textes et style de la maquette.

### [x] F16. Signaler une offre louche
- **Critères** : bouton sur le détail d'une offre ; un signalement par utilisateur et par offre ; au-delà de N signalements (configurable), l'offre n'est plus envoyée en attendant une vérification ; aucun texte libre non borné stocké.

---

## Phase 6. Après la première mise en ligne

### [x] F17. Bipeur WhatsApp
Avancée par Idy le 11/12/2026 (« c'est l'innovation »). ADR 0005. Essayé contre un faux serveur Meta. 🔒 Reste à Idy : compte WhatsApp Business, modèle validé et valeurs de `.env` (`docs/whatsapp.md`).

- **Critères** : nouvelle implémentation de `Canal`, sans changer le bipeur (principe ouvert/fermé) ; API officielle WhatsApp Cloud uniquement ; message validé (template) au même contenu que l'exemple de la landing ; webhook avec vérification de signature ; « STOP » arrête les envois ; numéros au format E.164.

### [ ] F18. Source ReliefWeb 🔒 (`appname` à demander)
- **Critères** : nouvelle `SourceOffres` via l'API officielle ; filtrée sur le Sénégal ; test de contrat vert ; aucun autre code modifié que l'enregistrement de la source.

### [ ] F19. Sources bloquées
Emploi Dakar (accès refusé), EmploiSenegal.sn (pas de réponse) : **ne rien coder** tant que l'accès n'est pas accordé par écrit. Mettre à jour `docs/sources.md`.

---

## Phase 7. Aïda (ADR 0006, maquette `design/maquettes/aida/`)
Avancée par Idy le 12/12/2026, avant F08 : c'est ce site-là qui sera mis en ligne.

### [x] F20. Décisions et documents
- **Critères** : ADR 0006 ; ADR 0003 et 0005 marquées en partie remplacées ; maquette copiée dans `design/maquettes/aida/` ; liens de la maquette à jour dans `CLAUDE.md`, `06-design-frontend.md` et `design/maquettes/README.md` ; F21 à F25 dans cette roadmap. Aucun code.

### [x] F21. API : recherche sans compte
Fait : `jobbip/api/routes/recherche.py`, `Recherche.sans_compte()` (même tri que `GET /offres`, `_classer`). Contrats : ceux d'un nouveau compte (`contrats_au_depart()`, stage et alternance seulement sous 2 ans d'expérience) ; diplôme non demandé, donc « à vérifier ». Limite à part : 20 recherches par 10 minutes et par adresse (`RECHERCHES`). Ni prénom ni contact dans la demande.

- **Critères** : `POST /recherche` avec métier (dans la liste), ville et années d'expérience, validation Pydantic stricte ; renvoie les 3 meilleures offres avec score, raisons, « à vérifier » et lien d'origine, calculés comme `GET /offres` (`recherche.py`, `comparaison.py`), sans texte complet ni `retrait_prevu_le` ; **aucune ligne créée en base, aucun cookie, rien de la demande dans les journaux** (tests) ; limite par IP (429 au-delà, test) ; schéma OpenAPI et types du site régénérés.

### [x] F22. API : le vrai flux du matin
Fait : table `passages` (migration 0005), `pipeline.relever()` compte comme le journal, sur le CSV du même lancement ; `GET /activite` (204 sans passage). « Gardées » = offres « prête » ; chaque écartée est comptée une fois, avec sa première raison ; seules les raisons de `RAISONS_PUBLIQUES` sortent, les autres deviennent « autre raison ». Base en panne : passage non noté, la commande rend 1. Tous les passages sont gardés ; l'API montre le dernier, gardé 60 secondes en mémoire (`DernierPassage`), sans limite par adresse : chaque visiteur de l'accueil l'appelle.

- **Critères** : table `passages` (migration Alembic) remplie à chaque `python -m jobbip.pipeline` : début, fin, annonces lues par site, écartées par raison, gardées ; `GET /activite` renvoie le dernier passage, sans donnée personnelle ; chiffres égaux à ceux du CSV du même lancement (test) ; un passage sans collecte (`--sans-collecte`) est noté comme tel ; sans passage, réponse vide et pas de chiffres inventés.

### [x] F23. API : compte créé avec le numéro WhatsApp
Fait : `POST /mission` (`api/routes/mission.py`, `Comptes.creer_mission`, `DepotComptesSQL.creer_avec_numero`), réponse = réglages avec le lien « Ouvrir WhatsApp ». Le webhook répond après le 200 (`Reception` rend des `Reponse`, envoyées par `Messagerie.envoyer_texte`) : merci à la première confirmation (texte de la maquette), lien de connexion pour « LIEN ». Choix d'Idy : le dernier qui prouve garde le numéro, l'ancien compte sans mail est effacé. Corrections de la relecture : sans mail, canal et numéro figés dans `PUT /bips` (422) ; mission refusée sans WhatsApp configuré ; base en panne pendant un lot : les réponses prêtes partent, 503 pour que Meta renvoie. Choix d'Idy après la relecture de sécurité : si le numéro est déjà confirmé sur un autre compte, le code ne suffit plus, il faut répondre OUI depuis ce numéro dans les 15 minutes (`transfert_demande_le`, migration 0006, `DepotContacts.transferer`).

- **Critères** : `POST /mission` avec prénom, profil, numéro (E.164) et accord horodaté, mail facultatif ; crée un compte **non confirmé** et une session, renvoie le code à envoyer sur WhatsApp ; le webhook existant pose `confirme_le` à la réception du code ; « LIEN » envoyé depuis un numéro confirmé renvoie un lien de connexion (15 min, usage unique, empreinte seule en base) et ne fait rien depuis un autre numéro ; **un numéro déjà confirmé ne change jamais de compte**, réponse identique qu'il existe ou non ; aucun bip à un compte non confirmé ; non confirmé effacé après 7 jours ; limites de débit ; `/security-review`.

### [x] F24. Site : page d'accueil et flux (`Accueil.dc.html`, `Flux.dc.html`)
- **Critères** : composants `Aida` (portrait, « Agent IA », « en ligne », « écrit… »), `Bulle` et `Flux` (nœuds, liens animés, journal ; en largeur sur ordinateur, en hauteur sur téléphone ; sans animation avec `prefers-reduced-motion`) ; la nouvelle page d'accueil remplace l'ancienne et son formulaire ; le flux lit `/api/activite` ; nouvelles couleurs dans `globals.css` et test des couleurs étendu à `design/maquettes/aida/` ; textes mot pour mot ; capture 390 × 844 et 1280 de large comparées à la maquette ; axe sans erreur.

### [x] F25. Site : la discussion avec Aïda (`Main.dc.html`)
- **Critères** : page `/aida` : questions avec boutons de réponse, recherche en direct (flux), 3 offres dans la discussion via `POST /recherche`, accord puis numéro WhatsApp via `POST /mission`, code à envoyer avec « Ouvrir WhatsApp » ; micro affiché avec « Bientôt », sans rien enregistrer ; ensuite menu du bas « Mes offres » et « Ma mission » ; détail d'une offre au style de la maquette avec « Postuler sur le site » (lien d'origine) ; tests e2e du parcours réécrits avec l'accord d'Idy ; tout reste utilisable au clavier et au lecteur d'écran (`aria-live` pour les messages d'Aïda).

---

## Phase 8. L'application en étapes (ADR 0007, proposée)
Demandée par Idy le 16/12/2026 : plus de discussion, la personne reste dans l'application. 🔒 Attend la validation de l'ADR 0007 et de la maquette.

### [ ] F26. Maquette des étapes 🔒
- **Critères** : Profil (CV ou saisie), « Voici ce qu'Aïda a compris », Mission (contrats, seuil, heure), Compte (numéro), Ma mission (flux, offres du jour, Relancer Aïda) ; téléphone et ordinateur ; validée par Idy avant tout code.

### [ ] F27. Profil et mission en étapes
- **Critères** : métier en texte libre reconnu par le dictionnaire (`expressions`, sans IA), sinon les métiers proches ; heure du bip parmi 7 h, 10 h, 13 h, 18 h ; le compte se crée à l'étape 3 comme en F23 ; rien n'est gardé avant l'accord ; la discussion de F25 quitte le parcours principal.

### [ ] F28. Ma mission et « Relancer Aïda »
- **Critères** : une relance par 24 h et par personne, imposée par la base (test du double clic et de deux onglets) ; la relance refait le tri sur les dernières offres sans lire les sites ; le bip part à l'heure choisie, toujours un par jour au plus.

### [ ] F29. Lire le CV avec l'IA 🔒 (modèle, conservation du fichier, images)
- **Critères** : anonymisation sur le serveur avant tout envoi, testée sur des CV d'exemple (le test échoue si un nom, un numéro, un mail, une adresse ou une date de naissance part) ; réponse validée par un schéma strict ; l'écran « Voici ce qu'Aïda a compris » est obligatoire ; conseils sur le CV affichés ; modèle en panne : la saisie à la main reste possible ; `/security-review`.

## Hors v1 (ne pas coder sans décision d'Idy)
Lecture de CV, préparation et envoi de candidatures, suivi des candidatures, application mobile native, paiement, tableau de bord recruteur. Ces écrans existent dans la maquette mais ne font pas partie de la première version.
