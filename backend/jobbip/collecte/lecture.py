"""Outils communs aux sources : texte d'une page, dates écrites en français, blocs JSON-LD, liens sûrs."""

import html
import json
import re
from datetime import date
from typing import Any
from urllib.parse import urljoin, urlsplit

from jobbip.matching import norm

MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]  # fmt: skip


def texte(h: str) -> str:
    """HTML -> texte, une ligne par paragraphe ou puce. Aucun script ni aucune balise ne survit."""
    h = re.sub(r"(?s)<!--.*?-->|<(script|style)\b.*?</\1>", "", h)
    h = re.sub(r"(?i)<br\s*/?>|</(?:p|li|h\d|div|tr|ul|ol)>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")
    lignes = (re.sub(r"\s+", " ", ligne).strip() for ligne in t.split("\n"))
    return "\n".join(ligne for ligne in lignes if ligne)


NUMERO_MOIS = {norm(m): n for n, m in enumerate(MOIS, 1)}


def date_fr(t: str) -> str | None:
    """« 1er décembre 2026 », « 1 decembre 2026 », « 01/12/2026 » -> « 2026-12-01 ».

    None si la date est illisible ou impossible.
    """
    m = re.search(r"\b(\d{1,2})(?:er)? ([a-z]+|\d{1,2}) (\d{4})\b", norm(t))
    if not m:
        return None
    mois = int(m[2]) if m[2].isdigit() else NUMERO_MOIS.get(m[2])
    try:
        return date(int(m[3]), mois, int(m[1])).isoformat() if mois else None
    except ValueError:
        return None


def blocs_json_ld(h: str) -> list[Any]:
    """Les blocs `application/ld+json` lisibles ; un bloc cassé est ignoré."""
    blocs = []
    for bloc in re.findall(r"(?s)<script[^>]*ld\+json[^>]*>(.*?)</script>", h):
        try:
            blocs.append(json.loads(bloc))
        except ValueError:
            continue
    return blocs


def lien_du_site(racine: str, href: str, chemin: str) -> str | None:
    """Lien absolu d'une fiche, sans paramètres, seulement sur ce site et sous ce chemin (ex. `/offre/`)."""
    url = urlsplit(urljoin(racine + "/", html.unescape(href)))
    if url.scheme != "https" or url.hostname != urlsplit(racine).hostname:
        return None
    if not re.fullmatch(re.escape(chemin) + r"[^/]+", url.path):
        return None
    return f"https://{url.hostname}{url.path}"
