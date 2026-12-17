# 03. Sécurité et données personnelles

JobBip IA manipule des données de personnes qui cherchent du travail (nom, ville, téléphone, e-mail, diplôme). Une fuite les expose à des arnaques à l'emploi. La sécurité fait partie de chaque fonctionnalité, pas d'une étape finale.

## 1. Secrets

- Toutes les clés (Groq, base, e-mail, WhatsApp, secret de session) vont dans `.env`, lues par `config.py`. **Jamais** dans le code, les tests, les logs, les commits ni la conversation.
- `.env` est dans `.gitignore`. Un fichier `.env.example` liste les variables **sans valeur**.
- Claude Code ne lit pas `.env` (bloqué dans `.claude/settings.json`). S'il manque une valeur, demander à Idy de la remplir.
- En CI et en production : secrets de la plateforme (GitHub Secrets, variables d'environnement de l'hébergeur).
- Si un secret est commité par erreur : le considérer comme compromis, le révoquer, en générer un nouveau. Réécrire l'historique ne suffit pas.

## 2. OWASP Top 10 (édition 2025) : règles pour ce projet

| Risque | Règle JobBip IA |
|---|---|
| A01 Contrôle d'accès défaillant | Chaque route qui touche un profil vérifie que l'utilisateur connecté en est le propriétaire, côté serveur. L'identifiant vient de la session, jamais d'un paramètre d'URL ou du corps. Test : l'utilisateur A ne peut ni lire ni modifier ni supprimer le profil de B (attendu : 404). |
| A02 Mauvaise configuration | `DEBUG` désactivé en production, pas de trace d'erreur renvoyée au client, docs OpenAPI (`/docs`) désactivées ou protégées en production, CORS limité au domaine du site, en-têtes de sécurité (HSTS, CSP, `X-Content-Type-Options`, `Referrer-Policy`). |
| A03 Chaîne d'approvisionnement | Dépendances épinglées, peu nombreuses, connues. `pip-audit` et `npm audit` en CI. Dependabot activé. Pas de paquet obscur pour trois lignes de code. |
| A04 Défaillances cryptographiques | HTTPS partout. Pas de mot de passe stocké si possible (lien magique) ; sinon Argon2id. Jetons aléatoires avec `secrets`, durée de vie courte, usage unique. |
| A05 Injection | SQL uniquement via SQLAlchemy avec paramètres liés, jamais de f-string dans une requête. HTML des annonces collectées traité comme **hostile** : extraire le texte, ne jamais le réinjecter brut dans le site (pas de `dangerouslySetInnerHTML`). Pas de `eval`, pas de `pickle` sur des données externes, pas de `subprocess` avec entrée utilisateur. |
| A06 Conception non sécurisée | Limitation de débit sur inscription et connexion. Messages d'erreur qui ne révèlent pas si un e-mail existe. Le consentement est obligatoire et horodaté. |
| A07 Authentification | Liens magiques à usage unique, expiration 15 min, cookies `HttpOnly`, `Secure`, `SameSite=Lax`. Protection CSRF sur les requêtes qui modifient. |
| A08 Intégrité des données | Webhooks WhatsApp : vérifier la signature Meta (`X-Hub-Signature-256`). Ne jamais désérialiser des données non fiables en objets. |
| A09 Journalisation et alertes | Logger les événements de sécurité (connexion, suppression de compte, échec d'accès) **sans** donnée personnelle en clair. Alerte si le pipeline échoue. |
| A10 Mauvaise gestion des cas exceptionnels | Toute erreur d'un site, de Groq, de la base ou du canal est attrapée, loggée, et le système continue dans un état sûr. Pas d'échec silencieux, pas d'échec ouvert (en cas de doute, on refuse l'accès). |

## 3. Validation des entrées

- **Toute** entrée passe par un modèle Pydantic avec contraintes : longueurs max, formats (`EmailStr`, téléphone au format E.164 avec indicatif +221 par défaut), énumérations pour métier, contrat, ville, canal.
- Le métier est choisi dans la liste (`METIERS`), jamais en texte libre côté API.
- Seuil de bip : entier entre 70 et 100.
- Les données collectées sur les sites sont aussi des entrées : valider, tronquer, rejeter ce qui est incohérent (date limite invalide, lien non `https`).
- Côté frontend, la validation sert le confort ; seule la validation serveur compte.

## 4. Données personnelles (loi sénégalaise et RGPD)

Cadre : loi sénégalaise n° 2008-12 sur la protection des données à caractère personnel, contrôlée par la **CDP** (Commission de Protection des Données Personnelles). Une réforme est en discussion : vérifier le texte en vigueur avant la mise en ligne. Le RGPD européen sert de référence de bonnes pratiques.

| Principe | Application |
|---|---|
| Minimisation | Ne collecter que prénom, métier(s), ville, contrats, expérience, diplôme, canal et son adresse (e-mail ou numéro). Pas de date de naissance, pas de photo, pas d'adresse postale. Le CV (F29, ADR 0007) : seul le parcours anonymisé part vers Gemini, avec l'accord de la personne ; le fichier est gardé chiffré (AES-GCM, `CV_CLE`) jusqu'à sa suppression ou celle du compte, pour être téléchargé, remplacé ou supprimé ; compétences et langues lues ne sont pas gardées. |
| Consentement | Case non cochée par défaut : « J'accepte que JobBip IA utilise ces informations pour me chercher des offres. » (texte de la maquette). Date du consentement enregistrée. |
| Finalité | Les données servent uniquement à chercher et envoyer des offres. Aucune revente, aucune publicité, aucun envoi à un tiers non nécessaire. |
| **Jamais vers Groq** | Le module Groq ne reçoit que le texte public des annonces. Test automatique qui échoue si un champ de profil apparaît dans une requête vers Groq. |
| Droits | L'utilisateur peut voir, corriger et **tout supprimer** depuis son profil (promis dans la FAQ). La suppression efface vraiment les données personnelles (pas un simple drapeau), garde seulement des statistiques anonymes. |
| Désinscription | Chaque bip contient un lien pour arrêter les messages. WhatsApp : répondre STOP arrête les envois. |
| Conservation | Comptes inactifs depuis 12 mois : prévenir puis supprimer. Logs sans donnée personnelle, conservés 30 jours. |
| Sous-traitants | Lister dans `docs/donnees-personnelles.md` qui reçoit quoi (hébergeur, base, fournisseur e-mail, Meta). Déclarer le traitement à la CDP avant l'ouverture publique. |

## 5. Collecte éthique des offres

- Respecter `robots.txt` (le vérifier automatiquement avant chaque source) et les conditions d'utilisation, notées dans `docs/sources.md`.
- User-Agent honnête qui identifie JobBip IA, une requête toutes les quelques secondes par site, horaires creux.
- Ne jamais collecter sur un site de CV ni de profil de candidat (Senjob l'interdit dans son robots.txt). Seul le CV que la personne importe elle-même est lu (F29).
- Un site refuse (403, blocage, CGU) : arrêter et demander l'autorisation. **Ne jamais contourner** (pas de changement d'IP, de faux navigateur, de contournement de captcha).
- Toujours garder et afficher le lien vers l'annonce d'origine.

## 6. Protection contre les fausses offres

- Écarter les annonces qui demandent de l'argent (frais de dossier, de formation, de visa, dépôt…) : règle dans `collecte/fraude.py`, testée sur des exemples.
- L'utilisateur peut signaler une offre louche (F16).

## 7. Avant chaque PR qui touche la sécurité

Lancer `/security-review` dans Claude Code, plus `pip-audit` et `npm audit`.
