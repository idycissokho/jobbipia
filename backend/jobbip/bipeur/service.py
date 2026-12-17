"""Qui biper, pour quelle offre, par quel canal."""

import logging
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from jobbip.domaine.bips import SEUIL_MINIMUM, Bip, Destinataire, NonEnvoyable
from jobbip.domaine.contacts import Canal
from jobbip.domaine.ports import CanalBip, DepotEnvois, DestinataireRefuse, EnvoiImpossible, EnvoiIncertain
from jobbip.recherche import Recherche

PANNE = 5  # échecs de suite avant de laisser un canal tranquille jusqu'au prochain passage
journal = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class BilanBips:
    envoyes: int
    sans_offre: int
    echecs: int
    injoignables: int = 0  # compte sans mail quand WhatsApp n'est pas configuré


class Bipeur:
    def __init__(
        self,
        envois: DepotEnvois,
        recherche: Recherche,
        canaux: Mapping[Canal, CanalBip],
        horloge: Callable[[], datetime] = lambda: datetime.now(UTC),  # Dakar est à l'heure UTC
    ) -> None:
        self._envois = envois
        self._recherche = recherche
        self._canaux = canaux
        self._horloge = horloge

    def biper(self) -> BilanBips:
        """Peut être relancé sans risque : une personne déjà bipée aujourd'hui n'est plus dans la liste."""
        maintenant = self._horloge()
        jour = maintenant.date()
        envoyes = sans_offre = echecs = injoignables = 0
        de_suite: Counter[Canal] = Counter()
        for personne in self._envois.destinataires(jour, maintenant.hour):
            canal = self._canal(personne)
            if canal is None:
                injoignables += 1
                continue
            if de_suite[canal] >= PANNE:
                echecs += 1
                continue
            bip = self._meilleure_offre(personne)
            if bip is None:
                sans_offre += 1
                continue
            echec = self._envoyer(bip, canal)
            if echec is None:
                envoyes += 1
                de_suite[canal] = 0
                continue
            echecs += 1
            if isinstance(echec, DestinataireRefuse):
                continue  # le canal marche, c'est cette adresse ou ce numéro qui ne va pas
            de_suite[canal] += 1
            if de_suite[canal] == PANNE:
                journal.error("%s : %d échecs de suite, on réessaiera au prochain passage", canal, PANNE)
        if injoignables:
            journal.warning("%d compte(s) sans mail non bipé(s) : WhatsApp n'est pas configuré", injoignables)
        return BilanBips(envoyes, sans_offre, echecs, injoignables)

    def envoyer_une(self, utilisateur: int, offre: int, canal: Canal) -> None:
        """« Me l'envoyer » : demandé par la personne, donc hors du message quotidien."""
        personne, trouvee = self._envois.destinataire(utilisateur), self._recherche.offre(utilisateur, offre)
        if personne is None or trouvee is None:
            raise NonEnvoyable("Cette offre n'est plus disponible.")
        if trouvee.comparaison is None:
            raise NonEnvoyable("Cette offre est hors de tes critères.")
        if canal == "whatsapp" and "whatsapp" not in self._canaux:
            raise NonEnvoyable("WhatsApp n'est pas disponible pour le moment.")
        if canal == "whatsapp" and not personne.telephone:
            raise NonEnvoyable("Confirme d'abord ton numéro WhatsApp dans ton profil.")
        if canal == "email" and not personne.email:
            raise NonEnvoyable("Ce compte n'a pas d'adresse mail : choisis WhatsApp.")
        self._canaux[canal].envoyer(Bip(personne, trouvee.offre, trouvee.comparaison))

    def _canal(self, personne: Destinataire) -> Canal | None:
        """Le mail prend le relais tant que le numéro n'est pas confirmé ou que WhatsApp n'est pas configuré.

        None : compte sans mail alors que WhatsApp n'est pas configuré ; personne ne peut le joindre.
        """
        whatsapp = bool(personne.telephone) and "whatsapp" in self._canaux
        if whatsapp and (personne.canal == "whatsapp" or not personne.email):
            return "whatsapp"
        return "email" if personne.email else None

    def _meilleure_offre(self, personne: Destinataire) -> Bip | None:
        exclues = self._envois.a_eviter(personne.id)
        seuil = max(SEUIL_MINIMUM, personne.seuil)
        page = self._recherche.offres(personne.id, score_min=seuil, nombre=len(exclues) + 1)
        for trouvee in page.offres:
            if trouvee.offre.id not in exclues and trouvee.comparaison:
                return Bip(personne, trouvee.offre, trouvee.comparaison)
        return None

    def _envoyer(self, bip: Bip, canal: Canal) -> Exception | None:
        """Renvoie l'échec, ou None si c'est parti."""
        qui, jour = bip.destinataire.id, self._horloge().date()
        if not self._envois.reserver(qui, bip.offre.id, jour, canal, bip.comparaison.score):
            return None  # un autre passage, lancé en même temps, s'en occupe
        try:
            self._canaux[canal].envoyer(bip)
        except EnvoiImpossible as e:
            self._envois.annuler(qui, jour)
            journal.error("%s : bip non envoyé (%s)", canal, e)
            return e
        except EnvoiIncertain as e:  # la réservation reste : mieux vaut un bip perdu que deux
            journal.error("%s : bip peut-être envoyé (%s)", canal, e)
            return e
        self._envois.confirmer(qui, jour, self._horloge())
        return None
