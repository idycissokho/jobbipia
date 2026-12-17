# Mise en ligne (proposition, à décider par Idy)

Rien n'est encore choisi ni payé. Le plus simple pour ce projet est **un seul petit serveur Linux** : le site, l'API, PostgreSQL et le lancement quotidien au même endroit, sans rien changer au code.

## Ce qui tourne

| Quoi | Comment |
|---|---|
| Entrée https | Caddy (certificat automatique), qui envoie tout vers le site, port 3000 |
| Site | `npm ci && npm run build && npm start` dans `frontend/` |
| API | `python -m jobbip.api`, port 8010, visible du serveur seulement |
| Base | `docker compose up -d --wait base`, puis `alembic upgrade head` |
| Bips | `cron` : la collecte à 7 h, puis les bips à 10 h, 13 h et 18 h |

Les lancements quotidiens (Dakar est à l'heure UTC) :

```
0 7 * * * cd /CHEMIN/backend && .venv/bin/python -m jobbip.pipeline >> /var/log/jobbip.log 2>&1
0 10,13,18 * * * cd /CHEMIN/backend && .venv/bin/python -m jobbip.bipeur >> /var/log/jobbip.log 2>&1
```

À 7 h, le pipeline lit les sites, met la base à jour, envoie les bips de 7 h et efface les comptes jamais confirmés. À 10 h, 13 h et 18 h, `jobbip.bipeur` envoie seulement les bips des personnes qui ont choisi cette heure (ou une heure déjà passée, si un lancement a été manqué), sans relire les sites. **Sans les trois lignes de 10 h, 13 h et 18 h, les personnes qui ont choisi ces heures ne reçoivent jamais de bip.** Relancer le même jour n'envoie rien deux fois : un bip par jour au plus. Les deux commandes renvoient un code d'erreur si une étape a échoué.

## À régler dans `.env`

- `URL_SITE` : l'adresse du site, en https.
- `SMTP_HOTE`, `SMTP_PORT`, `SMTP_UTILISATEUR`, `SMTP_MOT_DE_PASSE`, `SMTP_EXPEDITEUR` : le fournisseur de mail. Sans lui, personne ne peut se connecter.
- Les valeurs de WhatsApp : `docs/whatsapp.md`.
- `GEMINI_API_KEY` (Google AI Studio) et `GEMINI_MODELE` (vérifier le nom du modèle dans AI Studio) : sans eux, le choix du CV reste caché.
- `CV_CLE` : chiffre les CV gardés. **À créer une seule fois et à ne jamais perdre ni changer** : sans elle, aucun CV gardé ne se relit. La sauvegarder à part de la base (commande dans `.env.example`).

## À vérifier avant d'ouvrir

- [ ] Accord écrit des sites lus (`docs/sources.md`).
- [ ] Déclaration à la CDP (`docs/03-securite.md`), en citant le CV gardé chiffré et l'envoi du parcours anonymisé à Gemini (Google, hors du Sénégal).
- [ ] SPF, DKIM et DMARC du domaine, sinon les mails finissent en indésirables.
- [ ] Sauvegarde quotidienne de la base, et un essai de restauration.
- [ ] L'API voit la vraie adresse IP des visiteurs (ADR 0004) : sinon tout le monde partage la même limite de demandes.
- [ ] Si l'API est sur une autre machine que le site : `API_URL` avant `npm run build`, et l'adresse d'écoute de `jobbip/api/__main__.py` à changer.
