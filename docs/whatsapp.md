# Les bips par WhatsApp

Quand une offre correspond à 70 % ou plus au profil d'une personne, elle reçoit un message WhatsApp toute seule : la meilleure offre du jour, une fois par jour au maximum, jamais deux fois la même. Tant que WhatsApp n'est pas configuré, ou que le numéro n'est pas confirmé, le bip part par mail.

## 1. Ce qu'Idy doit créer chez Meta

Seule l'API officielle (WhatsApp Cloud API) est utilisée.

1. Sur https://developers.facebook.com, créer une application de type « Business » et y ajouter **WhatsApp**.
2. Ajouter le numéro de JobBip IA. Il ne doit pas déjà servir dans l'application WhatsApp d'un téléphone.
3. Créer un **utilisateur système** avec un jeton permanent (droits `whatsapp_business_messaging` et `whatsapp_business_management`). Le jeton affiché par défaut expire vite : il ne sert qu'aux essais.
4. Ajouter un moyen de paiement (voir « Coût »).

## 2. Le modèle de message

Meta doit valider le texte d'avance. Dans le gestionnaire WhatsApp, créer un modèle **`bip_offre`**, langue **français (`fr`)**, d'après l'exemple de la page d'accueil :

```
Bip ! Bonjour {{1}}, une offre te correspond à *{{2}} %*.

*{{3}}*
{{4}}
{{5}}

Il te manque : {{6}}.
```

- Pied de page : `Réponds STOP pour ne plus recevoir de bips`
- Bouton « Accéder au site web » : texte `Voir l’offre`, adresse dynamique `https://ADRESSE-DU-SITE/offres/{{1}}`

| Variable | Contenu | Exemple à donner à Meta |
|---|---|---|
| 1 | prénom | Awa |
| 2 | score | 82 |
| 3 | poste | Stage, assistant comptable |
| 4 | entreprise et ville | Cabinet Exemple Audit, Dakar |
| 5 | date limite | Jusqu’au 20 décembre |
| 6 | ce qui manque, et ce qui reste à vérifier | logiciel Sage |

L'ordre des variables est fixé dans `bipeur/messages.py` : changer l'un oblige à changer l'autre.

## 3. Les valeurs dans `.env`

```
WHATSAPP_JETON=          # jeton permanent de l'utilisateur système
WHATSAPP_SECRET=         # « clé secrète » de l'application (Paramètres, Général)
WHATSAPP_VERIFICATION=   # un mot de passe inventé, par exemple : openssl rand -hex 24
WHATSAPP_NUMERO_ID=      # « identifiant du numéro de téléphone », pas le numéro
WHATSAPP_NUMERO=         # le numéro de JobBip IA, 221 compris, sans + ni espace
```

Les cinq sont nécessaires : s'il en manque une, tout part par mail. Facultatif : `WHATSAPP_MODELE` (`bip_offre`) et `WHATSAPP_VERSION` (`v26.0`).

## 4. Recevoir les réponses (webhook)

Il faut que le site soit en ligne, en https. Dans l'application Meta, WhatsApp, Configuration :

- adresse de rappel : `https://ADRESSE-DU-SITE/api/whatsapp/webhook` ;
- jeton de vérification : la valeur de `WHATSAPP_VERIFICATION` ;
- s'abonner au champ **`messages`**.

Ce webhook sert à trois choses :

- **Confirmer un numéro.** À la fin de la discussion avec Aïda, ou sur son profil, la personne ouvre WhatsApp avec un message déjà écrit (« JobBip ab12cd34 ») et l'envoie. Personne ne peut donc inscrire le numéro d'un autre. Un compte sans mail est confirmé par là (ADR 0006), et Aïda remercie la personne une fois.
- **Arrêter.** Répondre « STOP » coupe tous les bips du compte.
- **Changer de compte.** Si le numéro est déjà confirmé sur un autre compte, le code ne suffit pas : Aïda le dit, et il faut répondre « OUI » depuis ce numéro dans les 15 minutes.
- **Se connecter.** « LIEN », depuis un numéro confirmé, renvoie un lien de connexion (15 minutes, une seule fois, 3 par heure). Depuis un autre numéro : aucune réponse.

Le merci et le lien sont des messages libres, permis sans modèle parce que la personne a écrit en premier (fenêtre de service de 24 heures). Ils partent après le 200 renvoyé à Meta.

Chaque appel est vérifié avec la signature de Meta. Les numéros et les textes reçus ne sont jamais écrits dans les journaux.

## 5. Coût

Meta facture chaque message de modèle **remis** ; les messages que les gens nous envoient sont gratuits. Le Sénégal est dans la zone « Reste de l'Afrique ». Ordre de grandeur trouvé sur un calculateur tiers le 11 décembre 2026, **à vérifier sur la grille de Meta avant de payer** : 0,004 $ par message « utilitaire », 0,0225 $ par message « marketing ». C'est Meta qui choisit la catégorie : proposer « utilitaire », car la personne a demandé cette alerte.

Au pire, 1 000 personnes bipées chaque jour coûteraient environ 120 $ par mois en « utilitaire » et 675 $ en « marketing ».

Sources : [tarifs de Meta](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing.md), [calculateur tiers](https://www.useinvent.com/fr/whatsapp-pricing/senegal).

## 6. Essayer

1. `python -m jobbip.api` et le site, puis s'inscrire avec WhatsApp et confirmer le numéro.
2. `python -m jobbip.pipeline --sans-collecte` envoie les bips du jour.
3. Le relancer : rien ne repart, chaque personne a déjà eu son bip.

Le code a été essayé contre un faux serveur Meta seulement. Le premier vrai envoi reste à faire avec le compte d'Idy.
