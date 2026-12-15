"""Chaîne de traitement : sites -> JSON -> contrôle -> CSV et base de données -> bips.

    python -m jobbip.pipeline                  # collecte puis contrôle
    python -m jobbip.pipeline --sans-collecte  # refait le CSV avec les annonces déjà lues
    python -m jobbip.pipeline --sans-bips      # n'envoie aucun message

Seules les offres vraies et complètes arrivent dans le CSV, et seules les « prête » vont en base.
Les autres restent dans le JSON, sans être corrigées.
"""

import argparse
import logging
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from jobbip import collecte
from jobbip.bipeur.ouverture import ouvrir_bipeur
from jobbip.bipeur.service import Bipeur
from jobbip.controle import anomalies, limite_confirmee
from jobbip.domaine.offres import OffreVerifiee
from jobbip.domaine.passages import BilanSite, Passage
from jobbip.domaine.ports import DepotComptes, DepotExpressions, DepotIndisponible, DepotOffres, DepotPassages
from jobbip.matching import EXPRESSIONS, LEXIQUE, Lexique, annees, cle, diplome
from jobbip.persistance.ouverture import ouvrir_comptes, ouvrir_expressions, ouvrir_offres, ouvrir_passages
from jobbip.refus import INTERDITS
from jobbip.traitement import OBLIGATOIRES, STATUTS, ecrire, traiter

journal = logging.getLogger(__name__)
Annonce = dict[str, Any]
SANS_DATE = "non précisée"
AIDE_BASE = "À essayer : docker compose up -d, puis alembic upgrade head"
# Les seules raisons montrées dans le flux du matin : jamais une phrase recopiée d'une annonce.
RAISONS_PUBLIQUES = {
    "entreprise sans vrai nom",
    "ville contradictoire",
    "demande d'argent",
    "date limite illisible",
    "date limite contradictoire",
    "contrat contradictoire",
    *(f"champ manquant : {champ}" for champ in OBLIGATOIRES),
    *(f"critère interdit ({motif})" for motif in INTERDITS),
}
AUTRE_RAISON = "autre raison"


@dataclass(frozen=True, slots=True)
class Releve:
    """Ce qu'un lancement a vu : les sites en panne et les chiffres du CSV, site par site, pour le flux du matin."""

    pannes: list[str]
    sites: tuple[BilanSite, ...] = ()
    raisons: tuple[tuple[str, int], ...] = ()


def raison_publique(motif: str) -> str:
    """Une raison de la liste, ou « autre raison » : le texte d'une annonce ne sort jamais."""
    if motif.startswith("contrats différents :"):  # la collecte y recopie les contrats lus sur le site
        return "contrat contradictoire"
    return motif if motif in RAISONS_PUBLIQUES else AUTRE_RAISON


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


def raisons(annonce: Annonce, aujourd_hui: date, lexique: Lexique = LEXIQUE) -> list[str]:
    """Pourquoi cette annonce ne peut pas entrer dans le CSV ; liste vide si elle est vraie et complète."""
    _, ecartees = traiter([annonce], aujourd_hui, lexique)
    manques = [f"champ manquant : {m}" if m in OBLIGATOIRES else m for _, motifs in ecartees for m in motifs]
    # `anomalies` : ce que la collecte a vu (date illisible, contrats différents entre liste et fiche)
    return manques + anomalies(collecte.vers_offre(annonce)) + list(annonce.get("anomalies", []))


def tableau_fiable(fiables: list[Annonce], aujourd_hui: date, lexique: Lexique = LEXIQUE) -> list[dict[str, Any]]:
    """Lignes du CSV. Une date limite absente de l'annonce devient « non précisée ».

    La date du site n'est alors jamais montrée : elle sert seulement à savoir quand l'annonce est retirée.
    """
    sans_date = {a["lien"] for a in fiables if not limite_confirmee(collecte.vers_offre(a))}
    # les offres datées d'abord : entre deux doublons, on garde la plus précise
    lignes, _ = traiter(sorted(fiables, key=lambda a: a["lien"] in sans_date), aujourd_hui, lexique)
    for ligne in lignes:
        if ligne["lien"] in sans_date:
            ligne["date_limite"] = SANS_DATE
    return sorted(lignes, key=lambda x: (STATUTS.index(x["statut"]), x["date_limite"], x["titre"]))


def selectionner(
    annonces: list[Annonce], aujourd_hui: date, lexique: Lexique = LEXIQUE
) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    """Contrôle les annonces des sites actifs : (lignes du CSV, raisons de rejet par lien)."""
    motifs = {a["lien"]: raisons(a, aujourd_hui, lexique) for a in annonces if a["site"] in collecte.SITES}
    return tableau_fiable([a for a in annonces if motifs.get(a["lien"]) == []], aujourd_hui, lexique), motifs


def _releve(
    annonces: list[Annonce],
    lignes: list[dict[str, Any]],
    motifs: dict[str, list[str]],
    nouvelles: Counter[str],
    pannes: list[str],
) -> Releve:
    """Les chiffres de chaque site actif, comptés sur les lignes du CSV et les raisons du contrôle."""
    bilans: list[BilanSite] = []
    raisons_publiques: Counter[str] = Counter()
    for site in collecte.SITES:
        statuts = Counter(ligne["statut"] for ligne in lignes if ligne["site"] == site)
        ecartees = [a for a in annonces if a["site"] == site and motifs[a["lien"]]]
        raisons_publiques.update(raison_publique(motifs[a["lien"]][0]) for a in ecartees)  # une par annonce
        bilans.append(
            BilanSite(
                site=site,
                lues=sum(a["site"] == site for a in annonces),
                nouvelles=nouvelles[site],
                pretes=statuts["prête"],
                doublons=statuts["doublon"],
                expirees=statuts["expirée"],
                ecartees=len(ecartees),
                en_panne=site in pannes,
            )
        )
    return Releve(pannes, tuple(bilans), tuple(raisons_publiques.most_common()))


def executer(
    maximum: int, aujourd_hui: date, fichier: Path = collecte.FICHIER, lexique: Lexique = LEXIQUE
) -> list[str]:
    """Déroule la chaîne et renvoie les sites en panne. Avec maximum=0, aucun site n'est contacté."""
    nouvelles, pannes = recolter(maximum, fichier) if maximum else (Counter[str](), [])
    annonces = collecte.charger(fichier)
    lignes, motifs = selectionner(annonces, aujourd_hui, lexique)
    tableau = fichier.with_suffix(".csv")
    ecrire(lignes, tableau)

    for b in _releve(annonces, lignes, motifs, nouvelles, pannes).sites:
        journal.info(
            "%s : %d lues, %d nouvelles, %d prêtes, %d doublons, %d expirées, %d écartées",
            b.site,
            b.lues,
            b.nouvelles,
            b.pretes,
            b.doublons,
            b.expirees,
            b.ecartees,
        )
        for a in annonces:
            if a["site"] == b.site and motifs[a["lien"]]:
                journal.info("  écartée : %s (%s)", a["titre"], ", ".join(motifs[a["lien"]]))
    mises_de_cote = Counter(a["site"] for a in annonces if a["site"] not in collecte.SITES)
    for site, nombre in mises_de_cote.items():
        journal.info("%s : site mis de côté, %d annonces ignorées", site, nombre)
    journal.info("Tableau : %s", tableau)
    return pannes


def compter(fichier: Path = collecte.FICHIER) -> Counter[str]:
    """Annonces de chaque site dans le JSON."""
    return Counter(a["site"] for a in collecte.charger(fichier))


def relever(
    aujourd_hui: date,
    avant: Counter[str],
    pannes: list[str],
    fichier: Path = collecte.FICHIER,
    lexique: Lexique = LEXIQUE,
) -> Releve:
    """Les chiffres du CSV que `executer` vient d'écrire : même JSON, même contrôle, même comptage.

    `avant` : les annonces de chaque site avant la collecte ; la différence donne les nouvelles.
    """
    annonces = collecte.charger(fichier)
    lignes, motifs = selectionner(annonces, aujourd_hui, lexique)
    return _releve(annonces, lignes, motifs, compter(fichier) - avant, pannes)


def offre_verifiee(annonce: Annonce, ligne: dict[str, Any]) -> OffreVerifiee:
    """Réunit la ligne contrôlée du CSV et ce qu'il ne contient pas : texte complet, date du site."""
    offre = collecte.vers_offre(annonce)
    return OffreVerifiee(
        lien=offre.lien,
        source=annonce["site"],
        titre=ligne["titre"],
        entreprise=ligne["entreprise"],
        ville=ligne["ville"],
        contrat=ligne["contrat"],
        metiers=tuple(ligne["metiers"].split(",")),
        annees=annees(offre.texte),
        diplome=diplome(offre.texte),
        date_limite=offre.limite if limite_confirmee(offre) else None,
        retrait_prevu_le=offre.limite,
        texte=offre.texte,
        cle_doublon="|".join(cle(offre)),
        vue_le=date.fromisoformat(annonce["lue_le"]),
    )


def mettre_en_base(
    aujourd_hui: date, ouvrir: Callable[[], DepotOffres], fichier: Path = collecte.FICHIER, lexique: Lexique = LEXIQUE
) -> bool:
    """Enregistre les offres prêtes. Faux si rien n'a pu être enregistré ; le JSON et le CSV sont déjà faits."""
    annonces = {a["lien"]: a for a in collecte.charger(fichier)}
    if not annonces:
        journal.error("Base : aucune annonce dans le JSON, rien n'est changé")
        return False
    lignes, _ = selectionner(list(annonces.values()), aujourd_hui, lexique)
    offres = [offre_verifiee(annonces[x["lien"]], x) for x in lignes if x["statut"] == "prête"]
    try:
        bilan = ouvrir().synchroniser(offres)
    except DepotIndisponible as e:
        journal.error("Base : rien n'est enregistré. %s\n%s", e, AIDE_BASE)
        return False
    journal.info("Base : %d ajoutées, %d modifiées, %d désactivées", bilan.ajoutees, bilan.modifiees, bilan.desactivees)
    return True


def charger_lexique(ouvrir: Callable[[], DepotExpressions]) -> Lexique | None:
    """Dictionnaire du code complété par la base. None si la base ne répond pas."""
    try:
        return Lexique(ouvrir().completer(EXPRESSIONS))
    except DepotIndisponible as e:
        journal.error("Dictionnaire : celui du code est utilisé, et la base ne sera pas modifiée. %s\n%s", e, AIDE_BASE)
        return None


def biper(ouvrir: Callable[[], Bipeur]) -> bool:
    """Envoie les bips du jour. Faux si certains n'ont pas pu partir."""
    try:
        bilan = ouvrir().biper()
    except DepotIndisponible as e:
        journal.error("Bips : arrêtés, la base ne répond pas. %s", e)
        return False
    journal.info("Bips : %d envoyés, %d personnes sans offre, %d échecs", bilan.envoyes, bilan.sans_offre, bilan.echecs)
    return bilan.echecs == 0


def faire_le_menage(ouvrir: Callable[[], DepotComptes]) -> bool:
    """Efface chaque jour les liens et sessions périmés et les comptes jamais confirmés."""
    try:
        ouvrir().purger(datetime.now(UTC))
    except DepotIndisponible as e:
        journal.error("Ménage : reporté, la base ne répond pas. %s", e)
        return False
    return True


def noter(ouvrir: Callable[[], DepotPassages], passage: Passage) -> bool:
    """Garde le passage pour le flux du matin. Faux si la base ne répond pas : rien d'autre n'en dépend."""
    try:
        ouvrir().enregistrer(passage)
    except DepotIndisponible as e:
        journal.error("Passage : non noté, le flux du matin montrera le précédent. %s", e)
        return False
    return True


def main(
    arguments: Sequence[str] | None = None,
    ouvrir: Callable[[], DepotOffres] | None = None,
    ouvrir_dictionnaire: Callable[[], DepotExpressions] | None = None,
    ouvrir_les_bips: Callable[[], Bipeur] | None = None,
    ouvrir_les_comptes: Callable[[], DepotComptes] | None = None,
    ouvrir_passages: Callable[[], DepotPassages] | None = None,
) -> int:
    """Sans `ouvrir`, la chaîne s'arrête au CSV ; sans `ouvrir_dictionnaire`, seul le dictionnaire du code sert."""
    p = argparse.ArgumentParser(prog="python -m jobbip.pipeline", description="Sites, JSON, contrôle, CSV")
    p.add_argument("--max", type=int, default=50, help="nouvelles annonces par site (50 par défaut)")
    p.add_argument("--sans-collecte", action="store_true", help="ne contacte aucun site")
    p.add_argument("--sans-bips", action="store_true", help="n'envoie aucun message")
    a = p.parse_args(arguments)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    debut = datetime.now(UTC)
    aujourd_hui = date.today()
    lexique = charger_lexique(ouvrir_dictionnaire) if ouvrir_dictionnaire else LEXIQUE
    avant = compter() if ouvrir_passages else Counter[str]()
    pannes = executer(0 if a.sans_collecte else a.max, aujourd_hui, lexique=lexique or LEXIQUE)
    # sans le dictionnaire complet, des offres valables seraient désactivées à tort
    enregistre = ouvrir is None or (lexique is not None and mettre_en_base(aujourd_hui, ouvrir, lexique=lexique))
    # des offres périmées en base feraient biper à tort
    bipe = ouvrir_les_bips is None or a.sans_bips or (enregistre and biper(ouvrir_les_bips))
    propre = ouvrir_les_comptes is None or faire_le_menage(ouvrir_les_comptes)
    note = True
    if ouvrir_passages:
        releve = relever(aujourd_hui, avant, pannes, lexique=lexique or LEXIQUE)
        passage = Passage(debut, datetime.now(UTC), not a.sans_collecte, releve.sites, releve.raisons)
        note = noter(ouvrir_passages, passage)
    return 1 if pannes or not enregistre or not bipe or not propre or not note else 0


if __name__ == "__main__":
    raise SystemExit(
        main(
            ouvrir=ouvrir_offres,
            ouvrir_dictionnaire=ouvrir_expressions,
            ouvrir_les_bips=ouvrir_bipeur,
            ouvrir_les_comptes=ouvrir_comptes,
            ouvrir_passages=ouvrir_passages,
        )
    )
