# 0003. Connexion par lien magique
Date : 2026-12-11 · Statut : acceptée, mail facultatif depuis l'ADR 0006

## Contexte
Il faut reconnaître une personne pour lui montrer ses offres et la laisser corriger ou supprimer ses données. Un mot de passe serait un secret de plus à protéger, et à oublier.

## Décision
- **Lien magique par mail** : 256 bits aléatoires, 15 minutes, une seule utilisation. Session de 30 jours dans un cookie `HttpOnly`. La base ne garde que l'empreinte SHA-256 du lien et du cookie.
- Le jeton est placé après `#` dans l'adresse, pour ne pas finir dans les journaux des serveurs. C'est la page du site qui l'envoie par `POST /connexion` : un antivirus qui ouvre le lien ne l'utilise pas à la place de la personne.
- *(remplacé par l'ADR 0006 : le compte peut se créer avec le seul numéro WhatsApp)* **Adresse mail obligatoire pour tous.** Le numéro WhatsApp est ajouté et vérifié depuis l'ADR 0005.
- `confirme_le` vide : le compte n'a jamais été confirmé, il ne doit recevoir aucun bip. Il est effacé après 7 jours.
- Le formulaire public ne modifie jamais un compte confirmé : il envoie seulement un lien.
- Chaque lien garde l'inscription qu'il confirme. Réinscrire l'adresse de quelqu'un d'autre ne change donc pas ce que son premier lien valide. Ces données sont effacées dès qu'un lien est utilisé, sinon au ménage suivant.
- Expérience obligatoire, diplôme et ville facultatifs, choisis dans une liste. Sans ville : tout le Sénégal. Tous les contrats sont acceptés au départ.
- Envoi par SMTP standard (`smtplib`), donc sans dépendre d'un fournisseur. En local, Mailpit reçoit les mails.
- Limites : 3 mails par heure et par adresse (en base), 30 demandes par 10 minutes et par IP (en mémoire). La seconde est large, car beaucoup de téléphones partagent la même IP.

## Conséquences
- Sans adresse mail, on ne peut pas s'inscrire.
- La limite par IP suppose un seul processus. Derrière un proxy, il faudra lui indiquer la vraie IP (`forwarded_allow_ips` d'uvicorn), sinon tout le monde partage la même limite.
- *(remplacé par l'ADR 0004)* Le site et l'API doivent partager le même domaine (`jobbip.sn` et `api.jobbip.sn`, par exemple), sinon le navigateur n'enverra pas le cookie.
