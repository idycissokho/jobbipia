"""JobBip IA - annonces qu'on refuse d'envoyer : elles exigent une situation de famille ou un physique."""
import re

from jobbip.matching import norm, phrases

# « sans distinction de… » annonce l'inverse d'une exigence
NEUTRE = re.compile(r"sans (?:aucune )?(?:distinction|discrimination)|quel(?:le)?s? que soi|independamment|egalite|"
                    r"maries? (?:ou|et) celibataires?|celibataires? (?:ou|et|comme) maries?")
INTERDITS = {
    # « homme célibataire cherche… » décrit l'employeur, pas le candidat
    "situation de famille": re.compile(r"\b(?:non|pas) mariee?s?\b|\bsans enfants? a charge\b|"
                                       r"\bcelibataires?\b(?! (?:re)?cherche| recrute)"),
    # « condition physique » et « aptitude physique » restent permises
    "physique": re.compile(r"\bbeaute physique\b|\bapparence physique\b|\bbeau physique\b|"
                           r"\bphysique (?:agreable|avantageux|attrayant|attractif)\b|"
                           r"\b(?:belles?|jolies?) (?:jeunes? )?(?:femmes?|filles?|dames?)\b"),
}


def critere_interdit(texte: str) -> str | None:
    """Motif du refus, ou None si l'annonce est acceptable."""
    for phrase in phrases(texte):
        t = norm(phrase)
        if NEUTRE.search(t): continue
        for motif, forme in INTERDITS.items():
            if forme.search(t): return motif
    return None
