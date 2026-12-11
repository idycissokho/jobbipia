# Mise en ligne (proposition, à décider par Idy)

Rien n'est encore choisi ni payé. Le plus simple pour ce projet est **un seul petit serveur Linux** : le site, l'API, PostgreSQL et le lancement quotidien au même endroit, sans rien changer au code.

## Ce qui tourne

| Quoi | Comment |
|---|---|
| Entrée https | Caddy (certificat automatique), qui envoie tout vers le site, port 3000 |
| Site | `npm ci && npm run build && npm start` dans `frontend/` |
| API | `python -m jobbip.api`, port 8010, visible du serveur seulement |
| Base | `docker compose up -d --wait base`, puis `alembic upgrade head` |
| Bips | une ligne de `cron`, une fois par jour |

Le lancement quotidien, à 7 h (Dakar est à l'heure UTC) :

```
0 7 * * * cd /CHEMIN/backend && .venv/bin/python -m jobbip.pipeline >> /var/log/jobbip.log 2>&1
```

Il lit les sites, met la base à jour, envoie les bips et efface les comptes jamais confirmés. Le relancer le même jour n'envoie rien deux fois. Il renvoie un code d'erreur si une étape a échoué.

## À régler dans `.env`

- `URL_SITE` : l'adresse du site, en https.
- `SMTP_HOTE`, `SMTP_PORT`, `SMTP_UTILISATEUR`, `SMTP_MOT_DE_PASSE`, `SMTP_EXPEDITEUR` : le fournisseur de mail. Sans lui, personne ne peut se connecter.
- Les valeurs de WhatsApp : `docs/whatsapp.md`.

## À vérifier avant d'ouvrir

- [ ] Accord écrit des sites lus (`docs/sources.md`).
- [ ] Déclaration à la CDP (`docs/03-securite.md`).
- [ ] SPF, DKIM et DMARC du domaine, sinon les mails finissent en indésirables.
- [ ] Sauvegarde quotidienne de la base, et un essai de restauration.
- [ ] L'API voit la vraie adresse IP des visiteurs (ADR 0004) : sinon tout le monde partage la même limite de demandes.
- [ ] Si l'API est sur une autre machine que le site : `API_URL` avant `npm run build`, et l'adresse d'écoute de `jobbip/api/__main__.py` à changer.
