# 0007. Une application en étapes, avec le CV lu par l'IA
Date : 2026-12-16 · Statut : acceptée par Idy le 2026-12-17 (remplace en partie l'ADR 0006 et la règle « jamais de CV envoyé à Groq »)

## Contexte
La discussion avec Aïda sur le site (F25) est un formulaire déguisé en WhatsApp : elle retarde le moment où la personne voit une offre, et elle ne donne pas envie de revenir. Idy veut que la personne **reste dans JobBip IA** : une application (la PWA installée sur le téléphone) où elle crée son profil une fois, puis Aïda travaille pour elle. WhatsApp ne sert qu'à la prévenir.

## Décision
- **Le parcours devient des étapes**, plus de discussion :
  1. **Profil** : la personne importe son CV, ou remplit elle-même métier (texte libre ou liste), ville, expérience, diplôme. Avec un CV, l'écran « Voici ce qu'Aïda a compris » s'affiche toujours avant l'enregistrement : la personne corrige, rien n'est gardé sans son accord.
  2. **Mission** : contrats voulus, seuil du bip, heure du bip.
  3. **Compte** : numéro WhatsApp confirmé par le code (F23, inchangé).
  4. **Ma mission** (tableau de bord) : le flux d'Aïda, les offres du jour avec leur score, « Relancer Aïda », le détail d'une offre et « Postuler sur … ».
- **Le CV est lu par l'IA, après anonymisation sur notre serveur** (choix d'Idy, 16/12/2026). Avant tout envoi, le code retire le nom, le téléphone, le mail, l'adresse, la date de naissance, les liens de profils et la photo. Seul le reste (expériences, diplômes, compétences, langues) part vers le modèle, qui renvoie un profil structuré, validé par un schéma strict, et **quelques conseils pour améliorer le CV**. Un test intercepte la requête et échoue si une donnée personnelle y figure.
- **Une seule relance d'Aïda par 24 heures** et par personne (choix d'Idy), contrôlée en base comme les bips. « Relancer Aïda » refait le tri sur les offres les plus récentes et montre le flux ; elle ne relit pas les sites. Les sites restent lus pour tout le monde, quelques fois par jour, par le client poli (F01).
- **Toujours un bip par jour au plus**, à l'heure choisie parmi 7 h, 10 h, 13 h ou 18 h.
- La discussion de F25 disparaît du parcours principal ; ses morceaux (détail d'une offre, flux, `POST /recherche`, `POST /mission`) sont repris par les étapes.

## Questions ouvertes (réponses d'Idy le 2026-12-17)
- Modèle : **Gemini, offre gratuite, même en production pour le moment** (choix d'Idy, maintenu après avoir lu le risque). Les conditions de Google pour l'offre gratuite disent que les textes envoyés servent à améliorer ses produits, peuvent être relus par des humains, et demandent de ne pas y envoyer de données personnelles. En conséquence : seul le texte anonymisé part ; la personne en est prévenue clairement avant d'envoyer son CV, et l'accepte ; la déclaration à la CDP le mentionne ; passer à l'offre payante ne change que la clé dans `.env`.
- Fichier : **gardé, chiffré, jusqu'à la suppression du compte ou du CV**. Seul but : la personne le retrouve dans « Mon profil », le télécharge, le remplace ou le supprime. Aucun autre usage.
- Formats : **PDF tapés seulement** dans la première version.

Questions d'origine :
- Quel modèle pour lire le CV, et ses conditions sur les données (le Groq gratuit peut garder les requêtes) ?
- Le fichier du CV : effacé juste après la lecture (proposé) ou gardé ?
- Une photo ou un scan de CV demande un modèle qui lit les images : dans la première version, ou seulement les PDF tapés à l'ordinateur ?
- Déclaration à la CDP : le traitement du CV doit y figurer.

## Conséquences
- La règle « jamais de CV ni de donnée personnelle envoyés à Groq » de `CLAUDE.md` devient : « jamais de donnée qui identifie la personne ; le CV ne part qu'anonymisé, avec son accord ».
- Le CV sort de la liste « Hors v1 » ; les candidatures et leur suivi y restent.
- Plus de travail avant la mise en ligne : quatre fonctionnalités (F26 à F29).
