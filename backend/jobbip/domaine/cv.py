"""Le CV avant l'IA (F29, ADR 0007) : seul le parcours part, jamais ce qui identifie la personne.

On garde les sections Expérience, Formation, Compétences et Langues, et rien d'autre : l'en-tête (nom,
contacts, adresse, photo), le profil, les références et les centres d'intérêt sont retirés en entier.
Dans ce qui reste, on efface mails, liens, numéros, dates de naissance, adresses, le nom de la personne
et ceux qui suivent « M. », « Mme »… Sans section reconnue, rien ne part : la personne remplit elle-même.
"""

import re
import unicodedata
from dataclasses import dataclass

from jobbip.matching import EXPRESSIONS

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

# En début de ligne, ces mots disent toujours la personne : la ligne est retirée en entier.
_PERSONNELLES = re.compile(
    r"^(nom|prenoms?|ne|nee|ne\(e\)|date de naissance|naissance|age|agee?|situation (matrimoniale|familiale)"
    r"|marie|mariee|celibataire|nationalite|sexe|religion)\b"
)
# Ces étiquettes ne retirent la ligne que suivies de « : » ou d'un tiret : « centre de contact » reste.
_CONTACTS = re.compile(
    r"(?i)^\W*(adresse|domicile|domicili[ée]e?|bp|bo[iî]te postale|rue|avenue|villa|quartier|t[ée]l(?:[ée]phone)?\.?"
    r"|mobile|portable|cel|e-? ?mail|courriel|whats ?app|linkedin|facebook|instagram|twitter|contacts?)\s*[:\-–]"
)
# Une adresse sans étiquette : un de ces mots suivi d'un numéro (« Villa 1234 », « Cité Keur Gorgui, lot 12 »).
_ADRESSE = re.compile(
    r"\b(villa|lot|cite|sicap|hlm|parcelles assainies|immeuble|appartement|appt|residence|batiment|bp)\b.*\d"
    r"|\d.*\b(villa|lot)\b"
)
_MAILS = re.compile(r"\S+@\S+")
# Un domaine sans « www » ni « https » n'est un lien qu'en minuscules : « ASP.NET » reste.
_LIENS = re.compile(r"((?i:https?://|www\.)\S+|\b[\w.-]+\.(com|sn|org|net|fr|io|me|info)\b(/\S*)?)")
_NUMEROS = re.compile(r"(?:\+|00)?\d(?:[\s.\-/()]{0,2}\d){7,14}")
_ANNEE = re.compile(r"(19|20)\d\d")
# « 01/09/2018 » ou « 09/2018 » : une date du parcours, pas un numéro.
_DATES = re.compile(r"(?<![\d/.-])(?:\d{1,2}[/.-]){1,2}(?:19|20)\d\d(?![\d/.-])")
_DATE_SEULE = re.compile(r"\W*(?:\d{1,2}[/.-]){2}(?:19|20)\d\d\W*")  # une date de naissance, sans rien autour
_LETTRES = r"[^\W\d_]"
_CIVILITE = re.compile(
    rf"\b(M\.|Mr\.?|Mme\.?|Mlle\.?|Monsieur|Madame|Mademoiselle|Dr\.?|Pr\.?)\s+[A-ZÀ-Ý]{_LETTRES}+(?:[\s-]+[A-ZÀ-Ý]{_LETTRES}+)?"
)
_MOT_NOM = re.compile(rf"[A-ZÀ-Ý]{_LETTRES}+(?:[-'’][A-ZÀ-Ý]?{_LETTRES}+)*")
_PAS_DES_NOMS = {"curriculum", "vitae", "cv", "nom", "prenom", "prenoms"}
# Les mots d'un métier, d'un diplôme ou d'un outil : une ligne qui en porte un n'est pas un nom.
_VOCABULAIRE = frozenset(
    {m for expression in EXPRESSIONS for m in expression.split() if len(m) >= 3}
    | {
        "licence",
        "master",
        "bac",
        "bts",
        "dut",
        "doctorat",
        "certificat",
        "diplome",
        "baccalaureat",
        "bfem",
        "cap",
        "brevet",
        "universite",
        "ecole",
        "institut",
        "lycee",
        "college",
        "professionnel",
        "professionnelle",
        "confirme",
        "confirmee",
        "junior",
        "senior",
        "stagiaire",
        "assistant",
        "assistante",
        "responsable",
        "agent",
        "chef",
        "directeur",
        "directrice",
        "gestionnaire",
        "charge",
        "chargee",
        "technicien",
        "technicienne",
        "ingenieur",
        "ingenieure",
        "developpeur",
        "developpeuse",
        "microsoft",
        "office",
        "excel",
        "word",
        "powerpoint",
        "pack",
        "google",
        "anglais",
        "francais",
        "wolof",
        "arabe",
        "espagnol",
        "permis",
        "terrain",
        "gestion",
        "comptabilite",
        "informatique",
        "marketing",
        "communication",
        "logistique",
        "sarl",
        "sas",
        "suarl",
        "groupe",
        "societe",
        "entreprise",
        "banque",
        "senegal",
        "dakar",
    }
)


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


def _forme_de_nom(ligne: str) -> list[str] | None:
    """Les mots d'une ligne de 2 à 4 mots à majuscule, sans mot de métier ni de diplôme ; sinon None."""
    mots = ligne.split()
    if not 2 <= len(mots) <= 4 or not all(_MOT_NOM.fullmatch(m) for m in mots):
        return None
    if any(norm(m) in _VOCABULAIRE or norm(m) in _PAS_DES_NOMS for m in mots):
        return None
    return mots


def _mot_seul(ligne: str) -> list[str]:
    """Un nom écrit sur deux lignes d'un mot (« FATOU » puis « DIOP ») : un mot à majuscule, hors métier."""
    mots = ligne.split()
    if len(mots) == 1 and _MOT_NOM.fullmatch(mots[0]) and norm(mots[0]) not in _VOCABULAIRE:
        return mots
    return []


def _noms(entete: list[str], tout: list[str]) -> set[str]:
    """Les mots du nom : ligne en forme de nom de l'en-tête, valeur de « Nom : », début d'un mail."""
    trouves: set[str] = set()
    for ligne in entete:
        valeur = re.sub(r"(?i)^\s*(nom|pr[ée]noms?)( et pr[ée]noms?)?\s*:\s*", "", ligne)
        if valeur != ligne:
            mots = valeur.split()
        else:
            debut = re.split(r"\s+[–—|•·-]\s+|\s*[|•·,]\s*", ligne, maxsplit=1)[0]  # « Fatou Diop – Comptable »
            mots = _forme_de_nom(debut) or _mot_seul(debut)
        trouves |= {m for m in mots if len(m) >= 2 and norm(m) not in _PAS_DES_NOMS and _MOT_NOM.fullmatch(m)}
    for ligne in tout:
        if (majuscules := _forme_de_nom(ligne)) and ligne.isupper():  # colonne de côté lue après le parcours
            trouves |= set(majuscules)
        # le mail de la personne : dans l'en-tête, ou seul sur sa ligne ; pas celui d'un chef cité dans le parcours
        if ligne not in entete and not _MAILS.fullmatch(ligne.strip()):
            continue
        for local in re.findall(r"([\w.+-]+)@", ligne):
            trouves |= {m for m in re.split(r"[._+\-\d]+", local) if len(m) >= 3 and norm(m) not in _VOCABULAIRE}
    return trouves


def _numeros(ligne: str) -> str:
    dates: list[str] = []

    def garder(m: re.Match[str]) -> str:
        dates.append(m.group())
        return f"\x00{len(dates) - 1}\x00"

    def remplacer(m: re.Match[str]) -> str:
        groupes = re.findall(r"\d+", m.group())
        if all(_ANNEE.fullmatch(g) for g in groupes):  # « 2019 - 2021 » : des années, pas un numéro
            return m.group()
        return NUMERO

    ligne = _NUMEROS.sub(remplacer, _DATES.sub(garder, ligne))
    return re.sub(r"\x00(\d+)\x00", lambda m: dates[int(m.group(1))], ligne)


def _nettoyer(ligne: str, noms: set[str]) -> str | None:
    n = norm(ligne)
    if _PERSONNELLES.search(n) or _CONTACTS.search(ligne) or _DATE_SEULE.fullmatch(ligne) or _ADRESSE.search(n):
        return None
    if _forme_de_nom(ligne):  # un nom seul sur sa ligne, même dans une section gardée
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
    noms = _noms(entete, lignes)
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
