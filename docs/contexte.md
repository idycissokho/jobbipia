# Contexte des discussions avec Claude

Ce fichier garde ce qui s'est dit avec Claude et n'est écrit nulle part ailleurs. Il permet de reprendre le travail sur une autre machine. Les décisions elles-mêmes sont dans `CLAUDE.md`, `docs/decisions/` et `docs/08-roadmap.md` : ce fichier raconte comment on y est arrivé et où on en est.

À mettre à jour à la fin de chaque séance importante.

## Où on en est (17/12/2026, fin de F29)

- **F26 fait** : maquette des étapes validée par Idy (https://claude.ai/artifact/Q8Yvmm42e15CCYUDyW1Y8Q), sources dans `design/maquettes/etapes/`.
- **F27 fait** et fusionné dans `main` : `/commencer` remplace `/aida` ; décisions d'Idy : CV caché jusqu'à F29, `/aida` supprimée, 7 h par défaut pour les comptes existants.
- **F29 fait** (branche `feat/F29-lecture-cv`, pas encore poussée) : lire le CV. Choix d'Idy : Gemini gratuit, même en production pour le moment (Claude a prévenu : Google peut garder et faire relire ce qu'on envoie ; seul le parcours anonymisé part, et la personne en est prévenue avant), fichier gardé chiffré jusqu'à la suppression du compte (pour le relire et le télécharger), PDF tapés seulement. python-multipart écarté (il écrit les gros fichiers sur le disque) : le PDF arrive brut. cryptography 48 seulement sur le Mac Intel d'Idy (pas de paquet après), 51 ailleurs. Textes de Claude à faire valider : messages de refus et de panne, textes de Mon CV, « PDF. Aïda remplit ton profil. », la note si le CV n'a pas pu être gardé. La ligne « LIEN » du pied de la maquette n'a pas été reprise. Prochaine étape : F08 (mise en ligne).
- **F28 fait** et fusionné dans `main` : `/mission`, « Relancer Aïda », bip à l'heure choisie. Choix d'Idy : relance une fois par jour calendaire (remise à zéro à minuit, heure de Dakar) ; lancement manqué : le bip part au lancement suivant du même jour ; relance sans nouveauté : « Rien de nouveau depuis ce matin. Voici toujours tes meilleures offres. » ; « pour toi » = offres au-dessus du seuil. Texte de Claude repris de Mes offres pour la liste vide. Prochaine étape : F29 (🔒, questions à poser à Idy avant de coder).

- **F25 fait** sur la branche `feat/F25-discussion-aida` (pas encore poussée) : la discussion avec Aïda. Choix d'Idy : 6 métiers courants + « Autre métier », villes Dakar, Thiès, Saint-Louis, Partout + « Autre ville », expérience au bas de la tranche, vrais chiffres dans la phrase des résultats, accord explicite avant le numéro, pas de faux écran WhatsApp, `/aida` ouvre la discussion directement, colonne de 640 px sur ordinateur. Textes écrits par Claude à faire valider : « Reviens quand tu veux, je serai là », « Rien de ce que l’annonce demande. », « Voir mes offres », les avis d'Aïda.
- Aperçu local sans `.env` sur le Mac : base `jobbip_apercu` dans le conteneur de test (port 5433, mot de passe « test »), API avec `DATABASE_URL=postgresql://jobbip:test@127.0.0.1:5433/jobbip_apercu`.
- **F24 fait** et fusionné dans `main` (16/12) : nouvel accueil d'Aïda et flux du matin. Choix d'Idy : « Pas pour moi » retiré (rien ne le fait marcher), avec la phrase qui l'annonçait ; « chaque matin à 7 h » gardé même si ce n'est vrai qu'après F08 ; boutons vers `/aida`, qui fait 404 jusqu'à F25. La relecture a fait corriger les chiffres : « nouvelles » = lues ce matin, « vérifiées » = tout le stock ; sans passage, le flux dit « Exemple ». Plus de lien vers `/connexion` ni `/offres` sur l'accueil (la maquette n'en a pas) : à décider avec Idy.
- **F23 fait** et fusionné dans `main` (16/12). Choix d'Idy : « le dernier qui prouve garde le numéro », l'ancien compte sans mail est effacé. Après la relecture de sécurité, Idy a choisi de fermer le risque du code envoyé par une personne trompée : si le numéro est déjà relié à un autre compte, il faut répondre OUI. Texte du message proposé par Claude, à valider par Idy.
- **Prochaine étape : F08** (mise en ligne), qui attend les accès d'Idy (Meta, mail, hébergement, accords des sites).

Avant :

- **F20 et F03 fusionnées dans `main`** et poussées le 15/12.
- **F21 fait** : `POST /recherche`, fusionné dans `main` et poussé le 15/12. Choix d'Idy : limite de 20 recherches par 10 minutes et par adresse. La relecture a fait aligner les contrats sur ceux d'un nouveau compte (pas de stage montré à une personne expérimentée).
- **F22 fait** : passages et `GET /activite`, sur la branche `feat/F22-flux-du-matin`. Choix d'Idy : « gardées » = prêtes, une raison par écartée, liste blanche des raisons, 204 sans passage.

## Marketing (16/12/2026)

- Cibles choisies par Idy : les jeunes diplômés d'abord, puis les recruteurs et les sites d'emploi.
- Vidéo pub verticale de 25 s (WhatsApp Status, TikTok, Reels) : https://claude.ai/artifact/AQg1VKhEXS8vXyYYnTwbog. L'étoile du logo se lève comme le soleil de 7 h et finit dans le logo. Export MP4 depuis la page.
- Affiches A4 (diplômés, recruteurs et sites) : https://claude.ai/artifact/NfdRv8kMgiq31ctNNZJFsC.
- Pas de code QR pour l'instant (choix d'Idy) : le site n'a pas d'adresse. `[ADRESSE DU SITE]` et `[TON CONTACT]` sont à remplacer après F08.
- Les offres montrées (Exemple SARL, 82 %, Awa) sont celles de la maquette, fictives.
- Deuxième version de la vidéo (choix d'Idy) : elle s'ouvre en wolof (« Dangay wut liggéey ? », à faire vérifier par Idy), le métier montré est Comptabilité et finance (Comptable junior), la fin reste « Cherche avec Aïda ».

## Comment on est arrivés à Aïda

1. **11/12/2026.** Le site codé (F13 à F16, formulaire « Créer mon alerte ») marche, mais Idy dit qu'il ne reflète pas son idée : c'est un site d'annonces avec des formulaires. Il veut que la personne **voie et sente un agent** qui cherche pour elle et lui écrit sur WhatsApp.
2. Première maquette « agent » (https://claude.ai/artifact/4PZc6LLTy1EbZEfbrJcrg3) : **refusée**, pas assez professionnelle.
3. **12/12/2026.** Ce qu'Idy a demandé :
   - que la personne ait l'impression de parler à un humain ;
   - une page d'accueil avec un bouton pour chercher un emploi avec l'agent ;
   - un flux animé façon n8n : les sources, l'agent, ses outils, les allers-retours ;
   - **pas d'inscription forcée**, car beaucoup de gens ne sauraient pas s'inscrire ;
   - la commande vocale, plus tard ;
   - un design « ouf », professionnel.
4. Deuxième maquette, **Aïda** (https://claude.ai/artifact/P4wVnJ5Rk7kdbUwFQzw1Fe) : **validée** par Idy (« c'est bien, prépare le plan »).
5. Idy a répondu aux questions :
   - on garde le nom Aïda ;
   - le CV viendra « après » ;
   - le mail devient facultatif, et on revient sur un autre téléphone avec « LIEN » sur WhatsApp ;
   - rien n'est enregistré avant le numéro.

## Choix faits par Claude et acceptés avec la maquette

- « Agent IA » reste toujours visible à côté d'Aïda. La personne peut sentir une présence, mais on ne lui fait jamais croire que c'est une vraie personne.
- Réponses écrites d'avance, choisies avec des boutons. Pas d'IA générative dans la discussion, à cause du coût et des données personnelles.
- « Postuler » ouvre l'annonce sur le site d'origine.
- Le modèle WhatsApp `bip_offre` déjà prévu pour Meta ne change pas.
- Huit couleurs en plus pour les cartes du flux (liste dans `docs/06-design-frontend.md`).
- Les chiffres de la maquette (128 annonces lues, 82 %…) et les entreprises « Exemple » sont fictifs. Le site montrera les vrais chiffres (F22).

## Remarque gardée pour plus tard

- Lors d'un essai, une personne en comptabilité à Dakar n'avait aucune offre : les 2 offres de comptabilité étaient des stages, et « Stage » n'est pas coché par défaut. À revoir dans la discussion avec Aïda (F25), pour ne pas montrer une liste vide sans explication.

## La maquette

- Fichiers lus par le site : `design/maquettes/aida/*.dc.html`.
- Sources pour la modifier : `design/maquettes/aida/sources/`. Les fichiers `*.src.html` contiennent des marqueurs (`@HEAD@`, `@LOGO:…@`, `@I:…@`, `@NOEUD:…@`, `@AIDA:…@`, `@DONNEES@`). `python3 assembler.py`, lancé dans ce dossier, les remplace et réécrit les `.dc.html` du dossier parent.
- Après un changement, republier sur le même lien de maquette, sans écraser l'ancienne version (https://claude.ai/artifact/AYRiZrEr4xsvaEVWHjF93Z, celle du site actuel).

## Faire tourner le projet sur une nouvelle machine

Le README explique tout. Points qui ont bloqué la dernière fois :

- Windows (15/12/2026) : Git pour Windows met les fichiers en CRLF, ce qui casse Prettier et un test du site. Dans le dépôt : `git config core.autocrlf input` et `git config core.eol lf`, puis ressortir les fichiers.

- `.env` n'est pas dans git. Le recréer à partir de `.env.example` ; Claude ne doit jamais le lire.
- `backend/.venv` peut exister sans ses paquets : `pip install -r requirements-dev.txt` dans `backend/`.
- Docker Desktop doit être ouvert. Sans `.env`, on peut tout essayer sur la base de test (`docker compose -f compose.test.yaml up -d`, port 5433, mot de passe `test`) avec Mailpit lancé à part.
- `python -m jobbip.pipeline --sans-collecte --sans-bips` remplit la base avec les offres déjà collectées (`backend/donnees/`, hors git : sur une nouvelle machine, il faudra relancer une collecte de test).
- Le site doit s'ouvrir sur `http://localhost:3000`, pas `127.0.0.1`.

## Façon de travailler avec Idy

- En français, court et simple, en le tutoyant.
- Très exigeant sur le design : montrer des captures avant de dire « fini ».
- Ne jamais pousser ni fusionner sans sa demande.
