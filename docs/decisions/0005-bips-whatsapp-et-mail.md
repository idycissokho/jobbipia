# 0005. Les bips : WhatsApp confirmé par son propriétaire, mail en relais
Date : 2026-12-11 · Statut : acceptée (complète l'ADR 0003)

## Contexte
WhatsApp est l'innovation du projet (décision d'Idy) : une offre qui correspond doit arriver toute seule. Mais un numéro tapé dans un formulaire peut être celui d'un autre, Meta facture chaque message, et un doublon agace.

## Décision
- L'inscription demande WhatsApp ou mail. *(remplacé par l'ADR 0006 : l'adresse mail est facultative, on se reconnecte en écrivant « LIEN » sur WhatsApp)* L'adresse mail reste obligatoire : elle sert à se connecter.
- **Le numéro est confirmé par la personne elle-même** : elle nous envoie un code depuis son WhatsApp. C'est gratuit, et aucun message ne part vers un numéro non confirmé.
- **Le mail prend le relais** tant que le numéro n'est pas confirmé ou que WhatsApp n'est pas configuré.
- Une offre par jour : la meilleure, à partir de 70 % ou du seuil choisi, jamais deux fois la même. La base l'impose (`envois`), même si deux lancements se croisent.
- L'envoi est réservé en base **avant** de partir. Échec sûr : réservation annulée, retenté au prochain passage. Échec incertain (coupure pendant l'envoi) : pas retenté, mieux vaut un bip perdu que deux.
- Cinq pannes de suite : on laisse ce canal jusqu'au prochain passage. Un numéro ou une adresse refusé ne compte pas comme une panne.
- « STOP » sur WhatsApp et le lien de chaque mail arrêtent **tous** les bips. Le lien ouvre une page avec un bouton : un antivirus qui visite l'adresse n'arrête rien.
- Le bip annonce aussi ce qui reste « à vérifier » : écrire seulement « il te manque : rien » serait inventer.
- « Me l'envoyer », sur une offre, est une demande de la personne : il ne compte pas dans le message du jour (5 par heure au plus).

## Conséquences
- Il faut un compte WhatsApp Business et un modèle validé par Meta (`docs/whatsapp.md`), et chaque message remis se paie.
- Le webhook doit être joignable en https : un numéro ne peut pas être confirmé avant la mise en ligne.
