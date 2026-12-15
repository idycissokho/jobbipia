"""Expat-Dakar : beaucoup d'annonces incomplètes, et des dates ajoutées par le site.

`controle.py` écarte les premières et marque les autres « non précisée ».
"""

import html as html_
import re
from collections.abc import Sequence

from jobbip.collecte.lecture import blocs_json_ld, texte
from jobbip.domaine.annonces import Annonce, Fiche
from jobbip.domaine.villes import VILLES
from jobbip.matching import norm


def liste_expat(h: str) -> list[Annonce]:
    """Lieu écrit « quartier, région » ; on garde la ville si on la connaît (« Mbour, Thiès » -> Mbour)."""
    vues: dict[str, Annonce] = {}
    for a in re.findall(r"(?s)<article.*?</article>", h):
        lien = re.search(r'href="(https://www\.expat-dakar\.com/annonce/[^"]+)"', a)
        titre = re.search(r'data-t-listing_title="([^"]*)"', a)
        lieu = re.search(r"(?s)card__location.*?<span>(.*?)</span>", a)
        if not lien or not titre:
            continue
        parts = [x.strip() for x in texte(lieu[1]).split(",")] if lieu else []
        ville = next((VILLES[norm(x)] for x in parts if norm(x) in VILLES), "")
        vues[lien[1]] = Annonce(site="Expat-Dakar", titre=html_.unescape(titre[1]).strip(), ville=ville, lien=lien[1])
    return list(vues.values())


def fiche_expat(h: str) -> Fiche | None:
    """L'annonceur peut être un particulier : on ne garde que le nom d'entreprise déclaré, jamais son mail."""
    for bloc in blocs_json_ld(h):
        graphe = bloc.get("@graph", []) if isinstance(bloc, dict) else []
        for d in (x.get("mainEntity") or {} for x in graphe if isinstance(x, dict)):
            if d.get("@type") != "JobPosting":
                continue
            # « Type de contrat » y vaut « Temps plein » ; CDD ou CDI est dans « Niveau d'emploi »
            c = re.search(r"(?s)Niveau d(?:'|&#0?39;)emploi\s*</dt>\s*<dd[^>]*>(.*?)</dd>", h)
            return Fiche(
                entreprise=(d.get("hiringOrganization") or {}).get("name") or "",
                limite=(d.get("validThrough") or "")[:10] or None,
                type=texte(c[1]) if c else None,
                texte=texte(d.get("description", "")),
            )
    return None


class ExpatDakar:
    nom = "Expat-Dakar"
    racine = "https://www.expat-dakar.com"
    pages: Sequence[str] = ("/emploi", *(f"/emploi?page={n}" for n in range(2, 11)))

    def liste(self, chemin: str, html: str) -> list[Annonce]:
        return liste_expat(html)

    def fiche(self, html: str) -> Fiche | None:
        return fiche_expat(html)
