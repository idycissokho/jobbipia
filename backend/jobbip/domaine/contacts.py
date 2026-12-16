"""Où joindre une personne."""

import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

Canal = Literal["email", "whatsapp"]
DELAI_POUR_OUI = timedelta(minutes=15)  # après « numéro déjà relié à un autre compte »
NUMERO_SENEGAL = re.compile(r"(?:(?:\+|00)?221)?(7\d{8})")


def numero_senegalais(texte: str) -> str | None:
    """« 77 000 00 00 » -> « +221770000000 » (format E.164) ; None si ce n'est pas un mobile du Sénégal."""
    trouve = NUMERO_SENEGAL.fullmatch(re.sub(r"[\s.\-()]", "", texte))
    return f"+221{trouve[1]}" if trouve else None


@dataclass(frozen=True, slots=True)
class NumeroConfirme:
    """Le numéro a envoyé son code : on peut remercier la personne dans la conversation qu'elle a ouverte."""

    prenom: str | None
    a_remercier: bool = False  # première confirmation, bips par WhatsApp et non arrêtés


@dataclass(frozen=True, slots=True)
class DejaRelie:
    """Le numéro est confirmé sur un autre compte : la personne doit répondre OUI depuis ce numéro.

    Sans cela, quelqu'un qui ferait envoyer son code à une autre personne lui prendrait son numéro.
    """


@dataclass(frozen=True, slots=True)
class Reglages:
    """Où et si on bipe la personne."""

    canal: Canal
    telephone: str | None
    actifs: bool = True
    telephone_confirme: bool = False
    code: str | None = None  # à nous envoyer par WhatsApp pour prouver que le numéro est le sien
    a_un_mail: bool = True  # sans mail, le numéro confirmé est le seul moyen de joindre et de connecter
