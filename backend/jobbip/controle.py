"""Contrôle de vérité : chaque information du site doit être confirmée par l'annonce.

Rien n'est corrigé ni deviné : une offre douteuse est écartée, avec la raison.
"""

import re
from datetime import date

from jobbip.collecte import MOIS
from jobbip.collecte.fraude import demande_argent
from jobbip.domaine.villes import VILLES
from jobbip.matching import Offre, norm, phrases

NUMERO_MOIS = {norm(m): n for n, m in enumerate(MOIS, 1)}
# « 23 décembre 2026 », « 23 décembre », « 23/12/2026 », « 23/12/26 » (après norm)
DATE = rf"\b(\d{{1,2}})(?:er)? (?:({'|'.join(NUMERO_MOIS)})\b(?: (\d{{4}})\b)?|(\d{{1,2}}) (\d{{4}}|\d{{2}})\b)"
LIMITE = re.compile(rf"\b(?:date limite|cloture|deadline)\b.{{0,60}}?{DATE}")
# « avant le » ne parle de la candidature que si la phrase dit comment postuler
AVANT = re.compile(rf"\b(?:avant le|jusqu'au|au plus tard(?: le)?) (?:[a-z]+di |dimanche )?{DATE}")
# Une date est annoncée, mais dans un format que DATE ne lit pas
ANNONCEE = re.compile(r"\b(?:date limite|cloture|deadline|closing date)\b.{0,40}?\d")
AVANT_ANNONCE = re.compile(r"\b(?:avant|jusqu'au|au plus tard|before|until)\b.{0,20}?\d")
POSTULER = re.compile(r"\b(?:candidatures?|cv|postuler|postulez|dossiers?)\b")

LIEU = re.compile(r"(?im)^\W*(?:lieu(?: de travail| du poste| d['’]affectation)?|localisation|ville)\s*:(.*)$")
SANS_NOM = {
    norm(n)
    for n in (
        "Particulier",
        "Un particulier",
        "Confidentiel",
        "Anonyme",
        "Entreprise",
        "Société",
        "Recruteur",
        "Employeur",
        "Directeur général",
        "Le directeur général",
        "Groupe entrepreneurial",
        "Non précisé",
        "Non renseigné",
        "N/A",
        "NC",
    )
}


def dates_limites(texte: str) -> set[tuple[int, int, int | None]]:
    """Dates limites de candidature écrites dans l'annonce : (jour, mois, année ou None)."""
    dates = set()
    for phrase in map(norm, phrases(texte)):
        formes = [LIMITE, AVANT] if POSTULER.search(phrase) else [LIMITE]
        for trouvee in (m for forme in formes for m in forme.finditer(phrase)):
            jour, lettres, annee, chiffres, annee_chiffres = trouvee.groups()
            mois = NUMERO_MOIS[lettres] if lettres else int(chiffres)
            an = annee or annee_chiffres
            dates.add((int(jour), mois, int(an) % 100 if an else None))
    return dates


def date_illisible(texte: str) -> bool:
    """L'annonce donne une date limite, mais pas sous une forme connue."""
    return any(
        ANNONCEE.search(phrase) or (POSTULER.search(phrase) and AVANT_ANNONCE.search(phrase))
        for phrase in map(norm, phrases(texte))
    )


def limite_confirmee(offre: Offre) -> bool:
    """Les sites ajoutent une date automatique quand le recruteur n'en donne pas : seule l'annonce fait foi."""
    return bool(dates_limites(offre.texte))


def anomalie_date(limite: date | None, texte: str) -> str | None:
    """La date du site ne doit pas contredire celle de l'annonce."""
    if limite is None:
        return None
    dates = dates_limites(texte)
    if not dates:
        return "date limite illisible" if date_illisible(texte) else None
    attendues = {(limite.day, limite.month, limite.year % 100), (limite.day, limite.month, None)}
    return None if dates <= attendues else "date limite contradictoire"


def ville_contradictoire(ville: str, texte: str) -> bool:
    """L'annonce nomme d'autres villes connues que celle du site. Un quartier ne prouve rien."""
    if norm(ville) not in VILLES:
        return False
    citees = {v for m in LIEU.finditer(texte) for v in VILLES if re.search(rf"\b{re.escape(v)}\b", norm(m[1]))}
    return bool(citees) and norm(ville) not in citees


def anomalies(offre: Offre) -> list[str]:
    """Raisons de ne pas croire cette offre ; liste vide si tout est confirmé."""
    raisons = [anomalie_date(offre.limite, offre.texte)]
    if norm(offre.entreprise) in SANS_NOM:
        raisons.append("entreprise sans vrai nom")
    if ville_contradictoire(offre.ville or "", offre.texte):
        raisons.append("ville contradictoire")
    if demande_argent(offre.texte):
        raisons.append("demande d'argent")
    return [r for r in raisons if r]
