"""Chaîne de traitement : sites -> JSON -> contrôle -> CSV.

    python -m jobbip.pipeline                  # collecte puis contrôle
    python -m jobbip.pipeline --sans-collecte  # refait le CSV avec les annonces déjà lues

Seules les offres vraies et complètes arrivent dans le CSV. Les autres restent dans le JSON, sans être corrigées.
"""

import argparse
import logging
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

from jobbip import collecte
from jobbip.controle import anomalies, limite_confirmee
from jobbip.traitement import OBLIGATOIRES, STATUTS, ecrire, traiter

journal = logging.getLogger(__name__)
Annonce = dict[str, Any]
SANS_DATE = "non précisée"


def recolter(maximum: int, fichier: Path) -> tuple[Counter[str], list[str]]:
    """Collecte site par site : (nouvelles annonces par site, sites en panne)."""
    nouvelles: Counter[str] = Counter()
    pannes: list[str] = []
    for site in collecte.SITES:
        avant = len(collecte.charger(fichier))
        try:
            collecte.collecter(maximum, fichier, seulement=site, injoignables=pannes)
        except Exception:  # noqa: BLE001 - une page qui change de forme ne doit pas bloquer les autres sites
            journal.exception("%s : collecte interrompue", site)
            pannes.append(site)
        nouvelles[site] = len(collecte.charger(fichier)) - avant
    return nouvelles, pannes


def raisons(annonce: Annonce, aujourd_hui: date) -> list[str]:
    """Pourquoi cette annonce ne peut pas entrer dans le CSV ; liste vide si elle est vraie et complète."""
    _, ecartees = traiter([annonce], aujourd_hui)
    manques = [f"champ manquant : {m}" if m in OBLIGATOIRES else m for _, motifs in ecartees for m in motifs]
    return manques + anomalies(collecte.vers_offre(annonce))


def tableau_fiable(fiables: list[Annonce], aujourd_hui: date) -> list[dict[str, Any]]:
    """Lignes du CSV. Une date limite absente de l'annonce devient « non précisée ».

    La date du site n'est alors jamais montrée : elle sert seulement à savoir quand l'annonce est retirée.
    """
    sans_date = {a["lien"] for a in fiables if not limite_confirmee(collecte.vers_offre(a))}
    # les offres datées d'abord : entre deux doublons, on garde la plus précise
    lignes, _ = traiter(sorted(fiables, key=lambda a: a["lien"] in sans_date), aujourd_hui)
    for ligne in lignes:
        if ligne["lien"] in sans_date:
            ligne["date_limite"] = SANS_DATE
    return sorted(lignes, key=lambda x: (STATUTS.index(x["statut"]), x["date_limite"], x["titre"]))


def executer(maximum: int, aujourd_hui: date, fichier: Path = collecte.FICHIER) -> list[str]:
    """Déroule la chaîne et renvoie les sites en panne. Avec maximum=0, aucun site n'est contacté."""
    nouvelles, pannes = recolter(maximum, fichier) if maximum else (Counter[str](), [])
    annonces = collecte.charger(fichier)
    motifs = {a["lien"]: raisons(a, aujourd_hui) for a in annonces if a["site"] in collecte.SITES}
    lignes = tableau_fiable([a for a in annonces if motifs.get(a["lien"]) == []], aujourd_hui)
    tableau = fichier.with_suffix(".csv")
    ecrire(lignes, tableau)

    for site in collecte.SITES:
        statuts = Counter(ligne["statut"] for ligne in lignes if ligne["site"] == site)
        ecartees = [a for a in annonces if a["site"] == site and motifs[a["lien"]]]
        journal.info(
            "%s : %d lues, %d nouvelles, %d prêtes, %d doublons, %d expirées, %d écartées",
            site,
            sum(a["site"] == site for a in annonces),
            nouvelles[site],
            statuts["prête"],
            statuts["doublon"],
            statuts["expirée"],
            len(ecartees),
        )
        for a in ecartees:
            journal.info("  écartée : %s (%s)", a["titre"], ", ".join(motifs[a["lien"]]))
    mises_de_cote = Counter(a["site"] for a in annonces if a["site"] not in collecte.SITES)
    for site, nombre in mises_de_cote.items():
        journal.info("%s : site mis de côté, %d annonces ignorées", site, nombre)
    journal.info("Tableau : %s", tableau)
    return pannes


def main(arguments: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m jobbip.pipeline", description="Sites, JSON, contrôle, CSV")
    p.add_argument("--max", type=int, default=50, help="nouvelles annonces par site (50 par défaut)")
    p.add_argument("--sans-collecte", action="store_true", help="ne contacte aucun site")
    a = p.parse_args(arguments)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    return 1 if executer(0 if a.sans_collecte else a.max, date.today()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
