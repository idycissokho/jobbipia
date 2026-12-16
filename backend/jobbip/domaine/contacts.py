"""Où joindre une personne."""

import re
from dataclasses import dataclass
from typing import Literal

Canal = Literal["email", "whatsapp"]
NUMERO_SENEGAL = re.compile(r"(?:(?:\+|00)?221)?(7\d{8})")


def numero_senegalais(texte: str) -> str | None:
    """« 77 000 00 00 » -> « +221770000000 » (format E.164) ; None si ce n'est pas un mobile du Sénégal."""
    trouve = NUMERO_SENEGAL.fullmatch(re.sub(r"[\s.\-()]", "", texte))
    return f"+221{trouve[1]}" if trouve else None


@dataclass(frozen=True, slots=True)
class NumeroConfirme:
    """Le numéro a envoyé son code : on peut remercier la personne dans la conversation qu'elle a ouverte."""

    prenom: str | None


@dataclass(frozen=True, slots=True)
class Reglages:
    """Où et si on bipe la personne."""

    canal: Canal
    telephone: str | None
    actifs: bool = True
    telephone_confirme: bool = False
    code: str | None = None  # à nous envoyer par WhatsApp pour prouver que le numéro est le sien
