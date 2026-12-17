"""Le CV avant l'IA (F29, ADR 0007) : seul le parcours part, jamais ce qui identifie la personne.

On garde les sections Expérience, Formation, Compétences et Langues, et rien d'autre : l'en-tête (nom,
contacts, adresse, photo), le profil, les références et les centres d'intérêt sont retirés en entier.
Dans ce qui reste, on efface mails, liens, numéros, dates de naissance, adresses, le nom de la personne
et ceux qui suivent « M. », « Mme »… Sans section reconnue, rien ne part : la personne remplit elle-même.
"""

import re
import unicodedata
from dataclasses import dataclass

LONGUEUR_MAX = 6000  # caractères envoyés au plus : un CV, pas un livre
NOM = "[nom retiré]"
NUMERO = "[numéro retiré]"
MAIL = "[mail retiré]"
LIEN = "[lien retiré]"

_GARDEES = {
    "experience": r"(experiences?|parcours|emplois?|stages?)( professionnel(le)?s?| et stages?| et experiences?)?",
    "formation": r"(formations?|diplomes?|etudes|education|cursus)"
    r"( academiques?| scolaires?| et (diplomes?|formations?))?",
    "competences": r"(competences?|informatique|outils|savoir faire|aptitudes|qualifications)"
    r"( techniques?| professionnelles?| informatiques?| et langues)?",
    "langues": r"langues?( parlees?| et informatique)?",
}
_RETIREES = (
    r"(profil|a propos( de moi)?|objectifs?( professionnels?)?|resume|references?|centres? d ?interets?|loisirs|hobbies"
    r"|informations? personnelles|etat civil|contacts?|coordonnees|divers|qualites|atouts|curriculum vitae|cv)"
)
_TITRE_GARDE = {k: re.compile(rf"{v}") for k, v in _GARDEES.items()}
_TITRE_RETIRE = re.compile(_RETIREES)

# Une ligne qui porte une de ces étiquettes est retirée en entier.
_ETIQUETTES = re.compile(
    r"\b(nom|prenoms?|ne|nee|ne\(e\)|naissance|age|agee?|situation (matrimoniale|familiale)|marie|mariee|celibataire"
    r"|nationalite|sexe|religion|adresse|domicile|domicilie|bp|boite postale|rue|avenue|villa|quartier|tel|telephone"
    r"|mobile|portable|cel|e ?mail|courriel|whatsapp|linkedin|facebook|instagram|twitter|contact|contacts)\b"
)
_MAILS = re.compile(r"\S+@\S+")
_LIENS = re.compile(r"(https?://\S+|www\.\S+|\b[\w.-]+\.(com|sn|org|net|fr|io|me|info)(/\S*)?)", re.IGNORECASE)
_NUMEROS = re.compile(r"(?:\+|00)?\d(?:[\s.\-/()]{0,2}\d){7,14}")
_ANNEE = re.compile(r"(19|20)\d\d")
_LETTRES = r"[^\W\d_]"
_CIVILITE = re.compile(
    rf"\b(M\.|Mr\.?|Mme\.?|Mlle\.?|Monsieur|Madame|Mademoiselle|Dr\.?|Pr\.?)\s+[A-ZÀ-Ý]{_LETTRES}+(?:[\s-]+[A-ZÀ-Ý]{_LETTRES}+)?"
)
_MOT_NOM = re.compile(rf"[A-ZÀ-Ý]{_LETTRES}+(?:[-'’][A-ZÀ-Ý]?{_LETTRES}+)*")
_PAS_DES_NOMS = {"curriculum", "vitae", "cv", "nom", "prenom", "prenoms"}


def norm(texte: str) -> str:
    """Minuscules, sans accents ni ponctuation : « EXPÉRIENCES : » devient « experiences »."""
    sans = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9()]+", " ", sans).split())


def _titre(ligne: str) -> str | None:
    """« garder », « retirer » ou None si la ligne n'est pas un titre de section."""
    n = norm(ligne).replace("(", "").replace(")", "")
    if not n or len(n) > 40:
        return None
    if any(m.fullmatch(n) for m in _TITRE_GARDE.values()):
        return "garder"
    return "retirer" if _TITRE_RETIRE.fullmatch(n) else None


def _noms(lignes: list[str]) -> set[str]:
    """Les mots du nom, lus dans l'en-tête : une ligne de 2 à 4 mots à majuscule, ou après « Nom : »."""
    trouves: set[str] = set()
    for ligne in lignes:
        valeur = re.sub(r"(?i)^\s*(nom|pr[ée]noms?)( et pr[ée]noms?)?\s*:\s*", "", ligne)
        etiquetee = valeur != ligne
        mots = valeur.split()
        if (etiquetee and mots) or (2 <= len(mots) <= 4 and all(_MOT_NOM.fullmatch(m) for m in mots)):
            trouves |= {m for m in mots if len(m) >= 2 and norm(m) not in _PAS_DES_NOMS and _MOT_NOM.fullmatch(m)}
    return trouves


def _numeros(ligne: str) -> str:
    def remplacer(m: re.Match[str]) -> str:
        groupes = re.findall(r"\d+", m.group())
        if all(_ANNEE.fullmatch(g) for g in groupes):  # « 2019 - 2021 » : des années, pas un numéro
            return m.group()
        return NUMERO

    return _NUMEROS.sub(remplacer, ligne)


def _nettoyer(ligne: str, noms: set[str]) -> str | None:
    if _ETIQUETTES.search(norm(ligne)):
        return None
    ligne = _MAILS.sub(MAIL, ligne)
    ligne = _LIENS.sub(LIEN, ligne)
    ligne = _numeros(ligne)
    ligne = _CIVILITE.sub(NOM, ligne)
    for mot in noms:
        ligne = re.sub(rf"(?i)(?<!{_LETTRES}){re.escape(mot)}(?!{_LETTRES})", NOM, ligne)
    return ligne.strip()


def anonymiser(texte: str) -> str | None:
    """Le parcours, sans rien qui identifie la personne ; None si aucune section n'est reconnue."""
    lignes = [ligne.strip() for ligne in texte.splitlines()]
    entete: list[str] = []
    gardees: list[str] = []
    section: str | None = None
    for ligne in lignes:
        titre = _titre(ligne)
        if titre:
            section = titre
            if titre == "garder":
                gardees.append(ligne)
            continue
        if section is None:
            entete.append(ligne)
        elif section == "retirer":
            entete.append(ligne)  # « Informations personnelles » : ses noms sont aussi à effacer ailleurs
        elif ligne:
            gardees.append(ligne)
    if not gardees:
        return None
    noms = _noms(entete)
    propres = [p for ligne in gardees if (p := _nettoyer(ligne, noms))]
    sortie = "\n".join(propres)[:LONGUEUR_MAX]
    if len(propres) <= sum(1 for g in gardees if _titre(g)) or _MAILS.search(sortie):
        return None
    return sortie


TAILLE_MAX = 2_000_000  # octets : un CV tapé pèse bien moins
PAGES_MAX = 6
LETTRES_MIN = 80  # en dessous, c'est un scan ou une photo : il n'y a rien à lire


class CVRefuse(Exception):
    """Le fichier ne peut pas être lu ; `raison` : pas_pdf, trop_lourd, illisible, scan ou sections."""

    def __init__(self, raison: str) -> None:
        super().__init__(raison)
        self.raison = raison


class LectureIndisponible(Exception):
    """L'IA ne répond pas, refuse, ou répond hors du schéma : la personne remplit elle-même."""


@dataclass(frozen=True, slots=True)
class ProfilLu:
    """Ce que l'IA a compris du parcours ; la personne le corrige avant que rien ne soit gardé."""

    metier: str  # avec les mots du CV, reconnu ensuite par le dictionnaire
    annees: int
    diplome: str | None  # une clé de DIPLOMES, None si le CV ne le dit pas
    competences: tuple[str, ...]
    langues: tuple[str, ...]
    conseils: tuple[str, ...]
