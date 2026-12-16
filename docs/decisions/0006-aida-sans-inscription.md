# 0006. Aïda : voir des offres sans compte, compte créé avec le numéro WhatsApp
Date : 2026-12-12 · Statut : acceptée (remplace en partie les ADR 0003 et 0005)

## Contexte
Le site livré (F13 à F16) ressemble à un site d'annonces avec un formulaire. Pour Idy, ce n'est pas l'idée du produit : la personne doit sentir que quelqu'un cherche pour elle. Et un formulaire d'inscription obligatoire fait partir beaucoup de gens, surtout ceux qui n'ont pas d'adresse mail ou ne s'en servent pas.

Idy a validé la maquette Aïda le 12/12/2026 (`design/maquettes/aida/`, https://claude.ai/artifact/P4wVnJ5Rk7kdbUwFQzw1Fe).

## Décision
- **Aïda** est l'agente de JobBip IA. Elle a un visage dessiné et un prénom, tutoie et pose des questions courtes. L'étiquette **« Agent IA »** est toujours visible : on ne fait jamais croire que c'est une vraie personne.
- **Ses réponses sont écrites d'avance**, choisies par des boutons. Pas d'IA qui discute librement : rien ne coûte et rien de personnel ne part vers Groq ni ailleurs.
- **Voir des offres sans compte.** Aïda demande le prénom, le métier, la ville et l'expérience, puis montre les 3 meilleures offres. Le calcul est celui de `GET /offres`. **Rien n'est enregistré** à ce moment-là : pas de ligne en base, pas de cookie, pas de journal avec ces réponses. Les demandes sont limitées par IP.
- **Le compte est créé avec le numéro WhatsApp.** À la fin de la discussion, Aïda demande l'accord, puis le numéro. Le compte est créé **non confirmé** et une session est ouverte. La personne envoie ensuite le code sur WhatsApp, comme le prévoit l'ADR 0005, ce qui pose `confirme_le`.
- **L'adresse mail devient facultative.** Si la personne la donne, la connexion par lien magique de l'ADR 0003 marche comme avant.
- **Revenir sur un autre téléphone** : la personne écrit « LIEN » à JobBip sur WhatsApp. Si le numéro est confirmé, le webhook répond avec un lien de connexion (mêmes règles que le lien par mail : 15 minutes, une seule utilisation, empreinte seulement en base). C'est elle qui écrit en premier, donc la réponse se fait dans la fenêtre de service de Meta, sans modèle à faire valider.
- Les règles de l'ADR 0003 restent : **aucun bip sans `confirme_le`**, un compte non confirmé est effacé après 7 jours, la session ne montre que ce que la personne a elle-même tapé.
- **Un numéro ne donne jamais accès à un autre compte.** Le redonner dans la discussion crée un nouveau compte, sans rien montrer de l'ancien ; la réponse de l'API est la même que le numéro ait déjà un compte ou non. Pour retrouver l'ancien, la personne écrit « LIEN ».
- **Le dernier qui prouve garde le numéro** (choix d'Idy, 16/12/2026, à la place de « un numéro confirmé ne change jamais de compte ») : si le code d'un nouveau compte arrive depuis ce numéro, Aïda prévient que le numéro est déjà relié à un autre compte, et la personne doit **répondre OUI** depuis ce numéro dans les 15 minutes ; alors seulement le numéro passe au nouveau compte (sinon, quelqu'un qui ferait envoyer son code à une autre personne lui prendrait son numéro). L'ancien compte le perd ; s'il n'a pas de mail, il n'est plus joignable et il est effacé. Cela couvre le nouveau téléphone et le numéro recyclé par l'opérateur.
- Sans mail, le numéro confirmé est le seul moyen de joindre et de connecter la personne : il ne change pas depuis le profil (refaire la discussion depuis le nouveau numéro), et WhatsApp reste le canal.
- Si WhatsApp n'est pas configuré, la mission est refusée (503) : le numéro ne pourrait jamais être confirmé, donc rien n'est gardé.
- **Le flux du matin montre les vrais chiffres** du dernier passage (annonces lues par site, écartées avec leur raison, gardées). Sans passage enregistré, il montre les étapes sans chiffres : on n'invente pas de données.
- **« Postuler »** ouvre l'annonce sur le site d'origine. Le CV et les candidatures restent hors v1 (Idy : « après »).
- La voix (français, wolof) est une perspective : un bouton « Bientôt », rien de plus.
- Le message WhatsApp `bip_offre` validé par Meta ne change pas : il ne parle pas d'Aïda.

## Conséquences
- Les ADR 0003 (« adresse mail obligatoire ») et 0005 (« l'adresse mail reste obligatoire ») ne s'appliquent plus sur ce point.
- Sans WhatsApp ni mail, on peut voir des offres mais pas recevoir de bips.
- Une personne qui perd son numéro et n'a pas donné de mail doit refaire un compte.
- Le webhook doit être joignable en https : la confirmation du numéro et « LIEN » ne marchent qu'après la mise en ligne (F08). En local, on les essaie contre un faux serveur Meta.
- Prénom, métier, ville et numéro sont des données personnelles : l'accord est demandé dans la discussion, avant l'enregistrement, et horodaté comme aujourd'hui.
- Le formulaire « Créer mon alerte » et la page d'accueil actuelle disparaissent (F24). Les tests e2e du parcours sont réécrits en F25, avec l'accord d'Idy.
