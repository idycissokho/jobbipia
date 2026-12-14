# Sources d'offres (vérifiées le 10 décembre 2026)

| Site | État | Comment |
|---|---|---|
| Senjob | En pause, autorisation à demander | Pas de champ « entreprise » : aucune offre ne serait complète (`EN_PAUSE` dans `collecte/__init__.py`). Page publique https://senjob.com/sn/offres-d-emploi.php : 388 offres annoncées, 40 visibles par page. robots.txt interdit les CV et profils. |
| Liggeybi | **Actif**, autorisation à demander | https://liggeybi.com/offre-demploi et https://liggeybi.com/stage : environ 24 offres récentes. La fiche donne entreprise, lieu, contrat, date limite. Sans date donnée par le recruteur, le site affiche publication + 30 ou 60 jours : on ne montre que les dates écrites dans l'annonce, sinon « non précisée ». Quelques fiches n'ont pas le bloc JobPosting : elles sont lues dans les champs affichés (F03). Pas de pages suivantes ; `sitemap-offres.xml` en liste environ 150, non utilisé (décision d'Idy). |
| Expat-Dakar | **Actif** (décision d'Idy, 11/12/2026), autorisation à demander | https://www.expat-dakar.com/emploi : 10 annonces par page, une trentaine de pages. La fiche donne titre, ville, date limite et parfois contrat (« Niveau d'emploi ») et entreprise. Beaucoup d'annonces de particuliers : le champ entreprise contient parfois le nom d'une personne. La date limite du site contredit parfois celle de l'annonce : `controle.py` écarte alors l'offre. Environ une annonce sur trois est retenue. |
| ReliefWeb (ONG, ONU) | API ouverte | Demander un `appname` : https://apidoc.reliefweb.int |
| Emploi Dakar | Accès refusé | L'API WordPress refuse la requête et les conditions interdisent d'extraire les données. Ne rien coder avant un accord écrit (F19). |
| EmploiSenegal.sn | À revoir | Pas de réponse. |

## Fiabilité mesurée (10 décembre 2026)

| Site | Annonces lues | Vraies et complètes | Cause principale des rejets |
|---|---|---|---|
| Liggeybi | 36 | 35 (10 avec une date limite écrite, 25 « non précisée ») | métier non reconnu |
| Expat-Dakar | 95 | 32, mais 3 seulement avec une date limite écrite | contrat, entreprise ou métier manquant, dates contradictoires |
| Senjob | 14 | 0 | entreprise jamais donnée |

Pour refaire la mesure : `python -m jobbip.pipeline --sans-collecte`.

## Accord des sites

Le 11 décembre 2026, Idy indique que ces sites ont été développés par des amis et que leurs données peuvent être utilisées. Les conditions publiées disent encore le contraire : garder un accord **écrit** de chaque site (un mail suffit) avant la mise en ligne. Pour Emploi Dakar, l'accès est aussi bloqué techniquement : il faut que le site l'ouvre, on ne contourne pas.

## Conditions d'utilisation (lues le 10 décembre 2026)

- **Senjob** (https://senjob.com/sn/privacy.php, points 8 et 10) : reproduction des pages interdite « à une autre utilisation que personnelle » ; créer un lien vers le site demande aussi une autorisation « expresse et préalable ». Contact : https://senjob.com/sn/contactus.php
- **Liggeybi** (https://liggeybi.com/mentions-legales, point 3 des mentions légales) : textes protégés, « toute reproduction ou distribution non autorisée est strictement interdite ». Rien de précis sur la collecte automatique. robots.txt autorise les pages d'offres, et un flux RSS public existe : https://liggeybi.com/feed.xml (50 dernières annonces, résumé et lien). Contact : contact@liggeybi.com
- **Expat-Dakar** (https://www.expat-dakar.com/conditions-utilisation, point 1) : interdit de reproduire le site « sur un autre serveur ou dans un autre lieu » et de redistribuer ses informations à un tiers. robots.txt autorise les pages d'offres. Contact : contact@expat-dakar.com
- **Emploi Dakar** (https://www.emploidakar.com/conditions-generales-dutilisation-cgu/) : interdit « d'utiliser ou d'extraire en tout ou en partie les bases de données » et de faire des liens vers une autre page que l'accueil, sans accord « exprès écrit et préalable ». Contact : https://www.emploidakar.com/nous-contacter/
- **ReliefWeb, EmploiSenegal.sn** : encore à vérifier.

Un robots.txt ouvert ne vaut pas autorisation de réutiliser les annonces.
