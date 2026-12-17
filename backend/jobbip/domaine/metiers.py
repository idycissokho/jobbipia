"""Le métier écrit avec ses mots, reconnu par le dictionnaire, sans IA (F27).

Reconnu : le dictionnaire y trouve un seul métier, comme dans le titre d'une offre.
Sinon, les expressions proches : celles qui commencent par le texte, celles qu'il contient, puis les fautes de frappe.
La personne choisit toujours elle-même ; on ne devine jamais à sa place.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from difflib import SequenceMatcher

from jobbip.matching import Lexique, metiers, norm

LONGUEUR_MAX = 80
PROPOSITIONS = 5
PROCHE = 0.8  # ressemblance minimale pour une faute de frappe
MOT_PROCHE = 0.85  # pour un mot du texte comparé à un mot d'une expression
MOT_LONG = 4  # les mots plus courts (« de », « la », « it ») ne sont pas comparés un à un


@dataclass(frozen=True)
class Proposition:
    expression: str
    metier: str


@dataclass(frozen=True)
class Reconnaissance:
    metier: str | None  # None : pas reconnu avec certitude
    propositions: tuple[Proposition, ...]


RIEN = Reconnaissance(None, ())


def _ressemblance(a: str, b: str, minimum: float) -> float:
    """Le ratio de difflib, avec ses deux estimations rapides d'abord : la plupart des paires s'arrêtent là."""
    m = SequenceMatcher(None, a, b)
    if m.real_quick_ratio() < minimum or m.quick_ratio() < minimum:
        return 0.0
    r = m.ratio()
    return r if r >= minimum else 0.0


class Dictionnaire:
    """Expressions prêtes à chercher : le lexique n'est compilé qu'une fois."""

    def __init__(self, expressions: Mapping[str, str]) -> None:
        self._expressions = dict(expressions)
        self._lexique = Lexique(self._expressions)
        self._mots = {e: [m for m in e.split() if len(m) >= MOT_LONG] for e in self._expressions}

    def reconnaitre(self, texte: str) -> Reconnaissance:
        t = norm(texte[:LONGUEUR_MAX])
        if len(t.replace(" ", "")) < 2:
            return RIEN
        trouves = metiers(t, self._lexique)
        notes = {e: n for e in self._expressions if (n := self._note(t, e))}
        rangees = sorted(notes, key=lambda e: (-notes[e], len(e), e))
        retenues: list[Proposition] = []
        vues: set[str] = set()
        for e in rangees:
            forme = e.rstrip("s")  # « caissier » et « caissiers » : une seule proposition
            if forme not in vues:
                vues.add(forme)
                retenues.append(Proposition(e, self._expressions[e]))
            if len(retenues) == PROPOSITIONS:
                break
        return Reconnaissance(trouves[0] if len(trouves) == 1 else None, tuple(retenues))

    def _note(self, t: str, e: str) -> float:
        if e == t:
            return 4.0
        if e.startswith(t):
            return 3.0
        if f" {t}" in f" {e}":  # le début d'un des mots de l'expression
            return 2.5
        if f" {e} " in f" {t} " or f" {e}s " in f" {t} ":  # l'expression dans une phrase
            return 2.0
        entier = _ressemblance(t, e, PROCHE)
        if entier:
            return entier
        mots = [m for m in t.split() if len(m) >= MOT_LONG]
        par_mot = [_ressemblance(a, b, MOT_PROCHE) for a in mots for b in self._mots[e] if abs(len(a) - len(b)) <= 2]
        return 0.9 * max(par_mot, default=0.0)
