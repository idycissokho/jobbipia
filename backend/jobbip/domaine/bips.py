"""Le bip : une offre envoyée à une personne, par WhatsApp ou par mail."""

from dataclasses import dataclass
from uuid import UUID

from jobbip.domaine.comparaison import Comparaison
from jobbip.domaine.contacts import Canal
from jobbip.domaine.offres import OffreActive

SEUIL_MINIMUM = 70


class NonEnvoyable(Exception):
    """Cette offre ne peut pas être envoyée à cette personne ; le message lui est montré."""


@dataclass(frozen=True, slots=True)
class Destinataire:
    """Une personne à biper : compte confirmé, bips non arrêtés, rien reçu aujourd'hui."""

    id: int
    prenom: str
    email: str | None  # None : compte créé avec le seul numéro WhatsApp
    canal: Canal
    telephone: str | None  # seulement s'il est confirmé
    seuil: int
    cle_arret: UUID
    heure_bip: int = 7  # heure de Dakar à partir de laquelle on peut la biper aujourd'hui


@dataclass(frozen=True, slots=True)
class Bip:
    destinataire: Destinataire
    offre: OffreActive
    comparaison: Comparaison
