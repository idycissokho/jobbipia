"""Liggeybi : listes `/offre-demploi` et `/stage`, puis la fiche de chaque offre nouvelle.

Le site n'a pas de pages suivantes : chaque liste montre ses dernières offres, ce qui suffit à un passage
par jour. La fiche porte un bloc JobPosting (schema.org) ; quand il manque, on lit les champs affichés.
"""

import re
from collections.abc import Sequence
from typing import Any

from jobbip.collecte.lecture import blocs_json_ld, date_fr, lien_du_site, texte
from jobbip.domaine.annonces import Annonce, Fiche

STAGE = "/stage"


class Liggeybi:
    nom = "Liggeybi"
    racine = "https://liggeybi.com"
    pages: Sequence[str] = ("/offre-demploi", STAGE)

    def liste(self, chemin: str, html: str) -> list[Annonce]:
        """Seulement les fiches `/offre/…` : jamais un CV, un profil de candidat ou de recruteur."""
        liens = (lien_du_site(self.racine, href, "/offre/") for href in re.findall(r'href="([^"]+)"', html))
        annonces = []
        for lien in dict.fromkeys(x for x in liens if x):
            annonce: Annonce = {"site": self.nom, "lien": lien}
            if chemin == STAGE:  # le site range l'offre dans ses stages : c'est son champ, pas une déduction
                annonce["type"] = "Stage"
            annonces.append(annonce)
        return annonces

    def fiche(self, html: str) -> Fiche | None:
        for bloc in blocs_json_ld(html):
            if isinstance(bloc, dict) and bloc.get("@type") == "JobPosting":
                return _depuis_json_ld(bloc, html)
        return _depuis_la_page(html)


def _champ(html: str, nom: str) -> str | None:
    """Valeur d'une ligne « <strong>Nom :</strong> valeur » de la fiche ; None si la ligne manque."""
    m = re.search(rf"(?s)<strong>\s*{nom}\s*:\s*</strong>(.*?)</li>", html)
    return texte(m[1]).replace("\n", " ") if m else None


def _depuis_json_ld(d: dict[str, Any], html: str) -> Fiche:
    """Le type de contrat n'est clair que dans la page (le JSON-LD dit seulement « INTERN », « FULL_TIME »…)."""
    lieu = d.get("jobLocation") or {}
    if isinstance(lieu, list):
        lieu = lieu[0] if lieu else {}
    return {
        "titre": d["title"],
        "entreprise": (d.get("hiringOrganization") or {}).get("name", ""),
        "ville": (lieu.get("address") or {}).get("addressLocality") or "",
        "limite": (d.get("validThrough") or "")[:10] or None,
        "type": _champ(html, "Type de contrat") or None,
        "texte": texte(d.get("description", "")),
    }


def _depuis_la_page(html: str) -> Fiche | None:
    """Mêmes valeurs que le JSON-LD, lues dans ce que la page affiche. Sans titre ou sans texte : None."""
    titre = re.search(r"(?s)<h1[^>]*>(.*?)</h1>", html)
    article = re.search(r"(?s)<article[^>]*>(.*?)</article>", html)
    if not titre or not article or not texte(titre[1]) or not texte(article[1]):
        return None
    lieu = _champ(html, "Lieu") or ""
    return {
        "titre": texte(titre[1]).replace("\n", " "),
        "entreprise": _champ(html, "Entreprise") or "",
        "ville": lieu.split(",")[0].strip(),
        "limite": date_fr(_champ(html, "Date limite") or ""),
        "type": _champ(html, "Type de contrat") or None,
        "texte": texte(article[1]),
    }
