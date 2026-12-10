# 06. Design et frontend : rester fidèle à la maquette

Idy est très exigeant sur le design et aime la version mobile **telle quelle**. La maquette est la spécification : on la reproduit, on ne la réinterprète pas.

## 1. Sources de vérité

| Quoi | Où |
|---|---|
| Maquette en ligne (cliquable) | https://claude.ai/artifact/AYRiZrEr4xsvaEVWHjF93Z |
| Sources des écrans | `design/maquettes/*.dc.html` (format interne : ouverts seuls dans un navigateur, ils ne s'affichent pas ; lire le HTML et les styles inline) |
| Logos et icônes | `design/logo/*.svg` (12 fichiers) |

Écrans dans les sources :

| Fichier | Contenu | v1 ? |
|---|---|---|
| `Landing.dc.html` | page d'accueil : accroche, « Comment il choisit », exemple de bip mail/WhatsApp, sites lus, formulaire « Créer mon alerte », FAQ | oui |
| `Main.dc.html` | parcours mobile cliquable : accueil, « Parle-nous de toi », animation de l'agent, mes offres, détail, profil | oui, **sauf** CV et candidatures |
| `AppWeb.dc.html` | version bureau : mes offres + détail + « Reçois cette offre » (WhatsApp / mail) | oui |
| `Offres`, `Detail`, `Profil`, `Agent` | points d'entrée vers un écran de `Main` | oui |
| `Candidatures.dc.html` + « Préparer ma candidature », « Ajouter mon CV » | | **non, hors v1** |

Si un écran nécessaire n'existe pas dans la maquette (erreur, chargement, e-mail de connexion…), le construire avec les mêmes tokens et composants, puis **le montrer à Idy** avant de continuer.

## 2. Tokens de design

À définir **une seule fois** dans `frontend/app/globals.css` (variables CSS) et à utiliser partout. Aucune couleur en dur dans un composant.

```css
:root {
  /* Marque */
  --brun: #2E1F14;          /* fond sombre, texte principal */
  --brun-2: #4A3626;        /* surfaces sur fond brun */
  --or: #E3AE55;            /* accent : sur fond brun uniquement */
  --or-clair: #F0C67E;
  --bronze: #A8732F;        /* décor uniquement */
  --bronze-texte: #85561C;  /* texte et liens sur fond blanc */
  /* Neutres */
  --blanc: #FFFFFF;
  --creme: #FBF1DE;
  --sable: #E4DCD3;
  --sable-clair: #E2D3C2;   /* texte clair sur fond brun */
  --texte-2: #5C4C40;       /* texte secondaire sur blanc */
  --texte-3: #66564A;
  /* États */
  --succes: #1F6B52;  --succes-fond: #E6F1EC;
  --erreur: #A33B22;
  /* Forme */
  --rayon-carte: 16px; --rayon-moyen: 12px; --rayon-petit: 8px;
  --police: "Lexend", Verdana, sans-serif;
}
```

Règles absolues :
- **Jamais de texte or (#E3AE55, #F0C67E) sur fond blanc** : contraste insuffisant. Sur blanc, le texte d'accent est `--bronze-texte` (#85561C).
- Police **Lexend** uniquement (400, 500, 600).
- Focus visible comme dans la maquette : `outline: 3px solid #2E1F14; outline-offset: 2px; box-shadow: 0 0 0 3px #FFFFFF`.
- Liens : `#85561C`, survol `#2E1F14`.
- Animations (`jb-dot`, `jb-ping`, `jb-puls`) reprises telles quelles, désactivées avec `prefers-reduced-motion`.
- Tailles de texte de la maquette : 13, 14, 15, 16 (corps), 17, 18, 20, 24, 27 px. Ne pas en inventer d'autres.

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
