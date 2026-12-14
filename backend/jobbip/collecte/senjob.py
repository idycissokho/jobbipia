"""Senjob, en pause : ses champs ne donnent pas l'entreprise, donc aucune offre ne serait complète (F02)."""

import re
from collections.abc import Sequence
from datetime import date
from urllib.parse import urlsplit

from jobbip.collecte.lecture import MOIS, texte
from jobbip.domaine.annonces import Annonce, Fiche


def liste_senjob(h: str) -> list[Annonce]:
    """Lignes de la liste : titre, ville, date limite, lien. Les offres sponsorisées y sont deux fois."""
    vues: dict[str, Annonce] = {}
    for m in re.finditer(r'(?s)<a href="([^"]+_e_\d+\.html)"[^>]*>(.*?)</a>(.*?)</tr>', h):
        lien, titre, reste = m[1], texte(m[2]).replace("\n", " "), m[3]
        if urlsplit(lien).scheme != "https" or urlsplit(lien).hostname != "senjob.com":
            continue
        ville = re.search(r"(?s)glyphicon-map-marker.*?</span>(.*?)</span>", reste)
        fin = re.search(r"(?s)glyphicon-time.*?(\d{4}-\d\d-\d\d)", reste)
        if titre and lien not in vues:
            vues[lien] = Annonce(
                site="Senjob",
                titre=titre,
                entreprise="",
                ville=texte(ville[1]) if ville else "",
                limite=fin[1] if fin else None,
                type=None,
                lien=lien,
            )
    return list(vues.values())


def fiche_senjob(h: str) -> Fiche | None:
    """Ville et date limite sont relues ici : la liste coupe les villes et n'a pas toujours la date."""
    m = re.search(r'(?s)<div id="articlebi".*?<div class="view">(.*?)</div>\s*</p>', h)
    if not m:
        return None
    d: Fiche = {"texte": texte(m[1])}

    def champ(nom: str) -> re.Match[str] | None:
        return re.search(rf"(?s)>{nom}</span>\s*</td>\s*<td[^>]*>(.*?)</td>", h)

    if v := champ("Localisation"):
        ville = re.split(r"[/(]", texte(v[1]).replace("\n", " "))[0].strip()
        if ville:
            d["ville"] = ville
    f = champ("Expiration")
    if f and (x := re.match(r"(\d{1,2}) (\w+) (\d{4})", texte(f[1]))) and x[2].lower() in MOIS:
        d["limite"] = date(int(x[3]), MOIS.index(x[2].lower()) + 1, int(x[1])).isoformat()
    return d


class Senjob:
    nom = "Senjob"
    racine = "https://senjob.com"
    pages: Sequence[str] = ("/sn/offres-d-emploi.php",)

    def liste(self, chemin: str, html: str) -> list[Annonce]:
        return liste_senjob(html)

    def fiche(self, html: str) -> Fiche | None:
        return fiche_senjob(html)
