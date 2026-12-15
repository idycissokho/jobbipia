"""JobBip IA - collecte de test des annonces complètes de Liggeybi et Expat-Dakar (Senjob en pause).

    python -m jobbip.collecte --max 10

Usage local seulement : ces sites demandent une autorisation avant toute
republication (voir docs/sources.md). Rien n'est envoyé ni publié ici.
"""

import json
import logging
import os
from datetime import date
from pathlib import Path
from typing import Any

from jobbip.collecte.expat_dakar import ExpatDakar, fiche_expat, liste_expat
from jobbip.collecte.http import AccesRefuse, PageIndisponible, SourceIndisponible
from jobbip.collecte.http import ClientPoli as Site
from jobbip.collecte.lecture import MOIS, texte
from jobbip.collecte.liggeybi import Liggeybi
from jobbip.collecte.senjob import Senjob, fiche_senjob, liste_senjob
from jobbip.domaine.annonces import Annonce, Fiche
from jobbip.domaine.ports import SourceOffres
from jobbip.matching import Offre, contrat

__all__ = [
    "EN_PAUSE", "FICHIER", "MOIS", "SITES", "charger", "collecter", "enregistrer", "fiche_expat", "fiche_senjob",
    "liste_expat", "liste_senjob", "texte", "vers_offre",
]  # fmt: skip

journal = logging.getLogger(__name__)
FICHIER = Path(__file__).parents[2] / "donnees" / "offres.json"

# Senjob ne donne pas l'entreprise dans ses champs, donc aucune offre ne serait complète.
# Pour le reprendre, le déplacer dans SITES.
EN_PAUSE: dict[str, SourceOffres] = {"Senjob": Senjob()}
SITES: dict[str, SourceOffres] = {"Liggeybi": Liggeybi(), "Expat-Dakar": ExpatDakar()}


def charger(fichier: Path = FICHIER) -> list[dict[str, Any]]:
    return json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else []


def enregistrer(offres: list[dict[str, Any]], fichier: Path = FICHIER) -> None:
    """Écrit à côté puis remplace : une coupure ne détruit pas les annonces déjà collectées."""
    provisoire = fichier.with_suffix(".tmp")
    provisoire.write_text(json.dumps(offres, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(provisoire, fichier)


def vers_offre(d: dict[str, Any]) -> Offre:
    return Offre(d["titre"], d["entreprise"], d["ville"], date.fromisoformat(d["limite"]) if d["limite"] else None,
                 d["type"], d["lien"], d["texte"])  # fmt: skip


def fusionner(annonce: Annonce, fiche: Fiche) -> dict[str, Any]:
    """La fiche complète la liste ; une valeur None de la fiche n'efface pas celle de la liste.

    Si la liste et la fiche annoncent deux contrats différents (ex. rangée en stage, fiche en CDD), l'offre
    le note dans ses anomalies : gardée dans le JSON pour ne pas être relue, mais écartée du CSV.
    """
    complements = {k: v for k, v in fiche.items() if v is not None or k not in annonce}
    offre: dict[str, Any] = {**annonce, **complements}
    de_la_liste, de_la_fiche = annonce.get("type") or "", fiche.get("type") or ""
    lus = contrat(de_la_liste), contrat(de_la_fiche)  # None : contrat non reconnu, pas une contradiction
    if None not in lus and lus[0] != lus[1]:
        anomalie = f"contrats différents : « {de_la_liste} » dans la liste, « {de_la_fiche} » dans la fiche"
        offre["anomalies"] = [*fiche.get("anomalies", []), anomalie]
    return offre


def _lire_listes(nom: str, source: SourceOffres, site: Site, connues: set[str], maximum: int) -> list[Annonce]:
    nouvelles: dict[str, Annonce] = {}
    for p in source.pages:
        if len(nouvelles) >= maximum:
            break  # assez d'annonces : inutile de charger la page suivante
        try:
            annonces = source.liste(p, site.page(source.racine + p))
        except PageIndisponible as e:
            if not nouvelles:
                raise
            journal.warning("%s : liste incomplète, %s", nom, e)
            break
        if not annonces:
            journal.warning("%s : aucune annonce sur %s, la page a peut-être changé", nom, p)
            break
        nouvelles |= {a["lien"]: a for a in annonces if a["lien"] not in connues}
    return list(nouvelles.values())[:maximum]


def collecter(maximum: int, fichier: Path = FICHIER, seulement: str | None = None,
              injoignables: list[str] | None = None) -> list[dict[str, Any]]:  # fmt: skip
    """Ajoute au plus `maximum` nouvelles annonces par site. Une annonce déjà lue n'est pas redemandée.

    Les sites qui refusent l'accès ou ne répondent pas sont ajoutés à `injoignables`.
    """
    injoignables = [] if injoignables is None else injoignables
    offres = charger(fichier)
    connues = {o["lien"] for o in offres}
    fichier.parent.mkdir(exist_ok=True)
    for nom, source in SITES.items():
        if seulement and nom != seulement:
            continue
        n = pannes = 0
        try:
            site = Site(source.racine)
            for a in _lire_listes(nom, source, site, connues, maximum):
                try:
                    detail = source.fiche(site.page(a["lien"]))
                    pannes = 0
                except PageIndisponible as e:
                    if e.statut:
                        pannes = 0  # le site a répondu
                    journal.warning("%s : ignorée, %s", nom, e)
                    continue
                except (KeyError, TypeError, AttributeError, ValueError):
                    journal.warning("%s : fiche mal formée : %s", nom, a["lien"])
                    continue
                except SourceIndisponible as e:
                    pannes += 1
                    if pannes == 2:
                        raise  # deux de suite : c'est le site qui est en panne, pas la fiche
                    journal.warning("%s : ignorée, %s", nom, e)
                    continue
                if not detail or not detail.get("texte"):
                    journal.warning("%s : fiche illisible : %s", nom, a["lien"])
                    continue
                offre = fusionner(a, detail)
                for anomalie in offre.get("anomalies", []):
                    journal.warning("%s : %s : %s", nom, anomalie, a["lien"])
                offres.append({**offre, "lue_le": date.today().isoformat()})
                n += 1
                enregistrer(offres, fichier)
        except AccesRefuse as e:
            journal.warning("%s : arrêt, %s", nom, e)
            injoignables.append(nom)
        except (SourceIndisponible, PageIndisponible) as e:
            journal.warning("%s : site injoignable, %s", nom, e)
            injoignables.append(nom)
        journal.info("%s : %d nouvelle(s) annonce(s)", nom, n)
    return offres
