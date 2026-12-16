# 06. Design et frontend : rester fidèle à la maquette

Idy est très exigeant sur le design et aime la version mobile **telle quelle**. La maquette est la spécification : on la reproduit, on ne la réinterprète pas.

## 1. Sources de vérité

| Quoi | Où |
|---|---|
| Maquette Aïda (en cours, ADR 0006) | https://claude.ai/artifact/P4wVnJ5Rk7kdbUwFQzw1Fe, sources dans `design/maquettes/aida/` |
| Ancienne maquette (site actuel) | https://claude.ai/artifact/AYRiZrEr4xsvaEVWHjF93Z |
| Sources des écrans | `design/maquettes/*.dc.html` et `design/maquettes/aida/*.dc.html` (format interne : ouverts seuls dans un navigateur, ils ne s'affichent pas ; lire le HTML et les styles inline) |
| Logos et icônes | `design/logo/*.svg` (12 fichiers) |

Écrans dans les sources :

| Fichier | Contenu | v1 ? |
|---|---|---|
| `Landing.dc.html` | page d'accueil : accroche, « Comment il choisit », exemple de bip mail/WhatsApp, sites lus, formulaire « Créer mon alerte », FAQ | oui |
| `Main.dc.html` | parcours mobile cliquable : accueil, « Parle-nous de toi », animation de l'agent, mes offres, détail, profil | oui, **sauf** CV et candidatures |
| `AppWeb.dc.html` | version bureau : mes offres + détail + « Reçois cette offre » (WhatsApp / mail) | oui |
| `Offres`, `Detail`, `Profil`, `Agent` | points d'entrée vers un écran de `Main` | oui |
| `Candidatures.dc.html` + « Préparer ma candidature », « Ajouter mon CV » | | **non, hors v1** |

Écrans de la maquette Aïda (`design/maquettes/aida/`) :

| Fichier | Contenu | v1 ? |
|---|---|---|
| `Accueil.dc.html` | page d'accueil du site : « Ne cherche plus seul », flux en direct, message WhatsApp, règles d'Aïda | oui (F24) |
| `Flux.dc.html` | le flux façon n8n : sources, Aïda et ses outils, seuil, sorties, journal ; en largeur ou en hauteur | oui (F24) |
| `Main.dc.html` | parcours mobile complet : accueil, discussion, recherche en direct, résultats, numéro WhatsApp | oui (F25) |
| `Discussion`, `Travail`, `Resultats`, `Offre`, `Whatsapp` | points d'entrée vers un écran de `Main` | oui (F25) |

Les cartes du flux ajoutent des bruns (#47341F, #5A4532, #4A3727, #3A2A1D, #33251A), un gris chaud (#A8977F) et deux fonds clairs (#F3ECE4, #FBEFD9), validés avec la maquette. Ils sont dans `globals.css` depuis F24 (`--nuit-*`, `--sable-fond`, voiles et ombres en rgba). Composants Aïda : `components/aida/` (`Portrait`, `Picto`, `Flux`, `FluxEnDirect`, `useTemps`). Le flux suit la maquette au pixel (positions dans `PLANS`) ; ses textes et chiffres viennent de `lib/flux.ts`. Sans passage, il porte « Exemple » et ne montre aucun chiffre ; animation en pause hors de l'écran ; partie animée cachée aux lecteurs d'écran, qui lisent un résumé.

Si un écran nécessaire n'existe pas dans la maquette (erreur, chargement, e-mail de connexion…), le construire avec les mêmes tokens et composants, puis **le montrer à Idy** avant de continuer.

## 2. Tokens de design

À définir **une seule fois** dans `frontend/app/globals.css` (variables CSS) et à utiliser partout. Aucune couleur en dur dans un composant.

La liste à jour est dans [`frontend/app/globals.css`](../frontend/app/globals.css), avec l'usage de chaque couleur. Un test échoue si une couleur est écrite ailleurs, ou si elle n'existe pas dans la maquette.


Règles absolues :
- **Jamais de texte or (#E3AE55, #F0C67E) sur fond blanc** : contraste insuffisant. Sur blanc, le texte d'accent est `--bronze-texte` (#85561C).
- Police **Lexend** uniquement (400, 500, 600, et 700 pour les grands titres de la landing).
- Focus visible comme dans la maquette : `outline: 3px solid #2E1F14; outline-offset: 2px; box-shadow: 0 0 0 3px #FFFFFF`.
- Liens : `#85561C`, survol `#2E1F14`.
- Animations (`jb-dot`, `jb-ping`, `jb-puls`) reprises telles quelles, désactivées avec `prefers-reduced-motion`.
- Tailles de texte : celles de la maquette, recopiées telles quelles (13 à 27 px dans l'application ; plus grandes et souvent en `clamp()` sur la landing). Ne pas en inventer d'autres.
- Les mesures en `cqw` de la landing se calculent sur la largeur de la page (`container-type` sur `body`).

## 3. Méthode pour chaque écran

1. Lire le `.dc.html` correspondant : structure, textes exacts, styles inline, états (`{{ ... }}` = données dynamiques).
2. Découper en composants réutilisables (`CarteOffre`, `BadgeScore`, `ListeAtouts` « Ce que tu as / Ce qui te manque », `BoutonPrincipal`, `ChampFormulaire`, `EnTete`…). Un composant de la maquette = un composant React.
3. Reprendre **les textes mot pour mot** (tutoiement, ton simple). Ne pas réécrire les phrases.
4. Mobile d'abord, à 390 × 844 comme la maquette ; puis la version bureau d'après `AppWeb.dc.html`.
5. Comparer côte à côte avec la maquette (capture Playwright à 390 × 844 contre la maquette en ligne). Écarts acceptés : aucun visible à l'œil sur les couleurs, typos, espacements, rayons.
6. Retirer les mentions « Maquette : … fictifs » et brancher les vraies données.

## 4. Accessibilité (WCAG 2.1 AA)

- Contraste ≥ 4,5:1 pour le texte (d'où la règle de l'or).
- Cibles tactiles ≥ 44 × 44 px.
- Tout est utilisable au clavier, ordre de focus logique.
- Champs de formulaire avec `<label>`, erreurs annoncées (`aria-live`) avec la couleur `--erreur` **et** un texte.
- Le score n'est pas transmis que par la couleur : toujours écrit « 82 % ».
- `lang="fr"` sur `<html>`.

## 5. PWA

- `manifest.webmanifest` : nom « JobBip IA », couleurs `--brun` / `--or`, icônes depuis `design/logo/icone-app.svg` et `icone-maskable.svg`, favicon `favicon.svg`.
- Service worker : coquille de l'app et dernière liste d'offres disponibles hors ligne.
- Installable sur Android (critère Lighthouse PWA).
