"""JobBip IA - matching sans modèle : dictionnaire de métiers + règles + barème."""
import re, unicodedata
from dataclasses import dataclass, field
from datetime import date

def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").replace("œ", "oe").replace("’", "'")
    t = re.sub(r"\(\s*(?:e|ne|trice|se|h/f|f/h|e\)s)\s*\)|\.e\b|/se\b", "", t)
    return re.sub(r"[^a-z0-9+#'&]+", " ", t).strip()

# métier -> expressions ; l'ordre ne compte pas, la plus longue expression trouvée gagne
METIERS = {
 "comptabilite": "comptable|comptabilite|aide comptable|fiscaliste|auditeur|controleur de gestion|daf|finance officer|tresorier|financier|finance|agence bancaire|gestionnaire de valeurs|gestionnaires de valeurs|grants|analyste credit|charge de clientele banque",
 "sante": "infirmier|infirmiere|sage femme|medecin|aide soignant|pharmacien|laborantin|delegue medical|sante|biologiste|kinesitherapeute",
 "commercial": "commercial|commerciale|vendeur|vendeuse|televendeur|televendeurs|ventes|sales|technico commercial|grands comptes|business developer|gerants de boutique|rayonniste|rayonnistes|prospecteur|ambassadeur|agents commerciaux|conseillers commerciaux|gerante de boutique|gerant de boutique",
 "relation_client": "service client|service a la clientele|call center|suivi client|centre d'appels|teleconseiller|customer|conseiller clientele|receptionniste|hotesse",
 "transport": "chauffeur|conducteur|livreur|coursier",
 "logistique": "logistique|logisticien|magasinier|approvisionnement|d'approvisionnement|achats|acheteur|gestionnaire de stock|entrepot|transitaire|supply chain|manutentionnaire",
 "informatique": "developpeur|developpeuse|logiciel|informatique|informaticien|java|python|php|backend|back end|full stack|fullstack|devops|data|reseaux et systemes|administrateur systeme|cybersecurite|voip|it|web|webmaster",
 "administratif": "assistant administratif|assistante administrative|secretaire|assistant de direction|assistante de direction|office manager|bureautique|archivage|archiviste",
 "rh": "rh|ressources humaines|charge de recrutement|chargee de recrutement|responsable recrutement|responsable du recrutement|paie",
 "communication": "communication|marketing|community manager|digitale|multimedia|infographe|graphiste|designer|createur de contenu|creatrice de contenu|tiktok|journaliste",
 "projet_ong": "charge de projets|charge de projet|chef de projet|charge de mission|suivi evaluation|suivi & evaluation|referent thematique|representant multi pays|programme officer|coordinateur de programme",
 "economie": "economiste|statisticien|demographe",
 "maintenance": "maintenance|electricien|mecanicien|plombier|technicien|frigoriste|soudeur|service technique",
 "batiment": "btp|genie civil|topographe|conducteur de travaux|architecte|macon|chef de chantier",
 "securite": "agent de securite|vigile|gardien|surveillant",
 "nettoyage": "technicien de surface|techniciens de surface|menage|nettoyage|femme de chambre|agent d'entretien|agents d'entretien|menagere",
 "restauration": "cuisinier|cuisiniere|serveur|serveuse|patissier|barman|commis|restaurant",
 "station_service": "pompiste|pompistes|gerants de piste|chefs de piste|caissier|caissiere|caissiers|caissieres",
 "enseignement": "enseignant|professeur|formateur|educateur|instituteur|institutrice|maitresse de maternelle",
 "personnel_maison": "nounou|garde d'enfant|gouvernante|personnel de maison",
 "agriculture": "agronome|agricole|elevage|veterinaire|agriculture",
 "juridique": "juriste|avocat|juridique|notaire",
}
EXPRESSIONS = {e: m for m, s in METIERS.items() for e in s.split("|")}

class Lexique:
    """Dictionnaire prêt à chercher : expressions compilées une seule fois, la plus longue d'abord."""
    def __init__(self, expressions):
        self.formes = [(re.compile(rf"(?<= ){re.escape(e)}{'s?' if len(e) > 3 else ''}(?= )"), m)  # « its » n'est pas « it »
                       for e, m in sorted(expressions.items(), key=lambda x: -len(x[0]))]

LEXIQUE = Lexique(EXPRESSIONS)

def metiers(titre, lexique=LEXIQUE):
    """Tous les métiers lus dans le titre. Une expression déjà utilisée n'est pas recomptée."""
    t, out = f" {norm(titre)} ", []
    for p, m in lexique.formes:
        if p.search(t):
            t = p.sub("_", t)
            if m not in out: out.append(m)
    return out

def contrat(t):
    t = norm(t)
    if re.search(r"\bstag(e|iaire)", t): return "stage"
    for c in ("cdi", "cdd", "freelance", "interim", "alternance"):
        if re.search(rf"\b{c}\b", t): return c
    if "duree indeterminee" in t: return "cdi"
    if "duree determinee" in t: return "cdd"
    if re.search(r"\bindependant", t): return "freelance"
    return None

def contrat_declare(texte):
    """Ce que dit la ligne « Type de contrat : » de l'annonce."""
    m = re.search(r"(?im)^\W*(?:type|nature) (?:de |du )?contrat\s*:(.*)$", texte)
    return m[1].strip() if m else ""

def contrat_offre(o):
    """Le champ du site, sinon le titre, sinon la ligne « Type de contrat : » de l'annonce."""
    return contrat(o.type or "") or contrat(o.titre) or contrat(contrat_declare(o.texte))

def niveau(t):
    t = norm(t)
    if contrat(t) == "stage" or re.search(r"\b(junior|debutant|etudiant)\b", t): return 0
    if re.search(r"\b(senior|directeur|directrice|responsable|manager|chef|principal|superviseur)\b", t): return 2
    return None

MOTS = dict(un=1, une=1, deux=2, trois=3, quatre=4, cinq=5, six=6, sept=7, huit=8, neuf=9, dix=10)

def phrases(texte):
    """Une phrase, une ligne ou une puce à la fois ; un titre qui finit par « : » reste avec la ligne suivante."""
    texte = re.sub(r"(?i)\b(min|max)\.", r"\1", texte)
    return re.split(r"[.;!?](?:\s|$)|(?<!:)\s*\n", texte)

def annees(texte):
    """Années d'expérience exigées. La plus longue durée compte : « 7 ans, dont 3 en coordination » -> 7."""
    m = "|".join(MOTS)
    n = rf"(?<![\w+])(?:(\d{{1,2}})(?: (?:{m}))?|({m})(?: \d{{1,2}})?)"  # « 3 », « trois (3) », « 3 (trois) »
    duree = rf"{n}(?: (?:a|et|ou) {n})? (?:ans?|annees?)\b"  # « 3 à 5 ans » : on garde 3
    formes = (
        rf"{duree} (?:\w+ ){{0,3}}?(?:d )?experience",  # « 5 ans minimum d'expérience »
        rf"experience (?:(?!agee?s? |age )\w+ ){{0,7}}?{duree}",  # « expérience d'au moins 5 ans », jamais un âge
    )
    r, debutant = [], False
    # phrase par phrase, pour ne pas lier « expérience exigée » à la durée du contrat qui suit
    for phrase in phrases(texte):
        t = norm(phrase).replace("'", " ")
        if re.search(r"\bfort(e|s|es)? (de|d)\b.*\b(notre|nous|societe|entreprise|cabinet|groupe|agence)\b", t):
            continue  # l'expérience de l'entreprise, pas celle du candidat
        for f in formes:
            for x in re.finditer(f, t): r.append(int(x[1] or MOTS[x[2]]))
        if re.search(r"\baucune experience (?:\w+ ){0,3}(?:exigee|requise|demandee|necessaire)\b|\bdebutants? acceptes?\b", t):
            debutant = True
    return max(r) if r else 0 if debutant else None

def diplome(texte):
    # les pièces à fournir ne sont pas une exigence : « liste des diplômes, y compris le Baccalauréat »
    pieces = r"\b(?:listes?|copies?|photocopies?)\b.*\bdiplomes\b"
    t = " ".join(x for x in map(norm, phrases(texte)) if not re.search(pieces, x)); r = []
    for p, v in ((r"bac ?\+ ?(\d)", None), (r"\b(doctorat|phd)\b", 8), (r"\b(master|ingenieur|dess|mba)\b", 5), (r"\blicence\b", 3), (r"\b(bts|dut|dts)\b", 2), (r"\bbac(calaureat)?\b(?! ?\+)", 0), (r"\bbfem\b", -1)):
        for m in re.finditer(p, t): r.append(int(m[1]) if v is None else v)
    return min(r) if r else None

SEUIL = 70  # score à partir duquel on bipe
ECART = 2   # années d'expérience ou d'études manquantes à partir desquelles on ne bipe plus

@dataclass
class Offre:
    titre: str; entreprise: str = ""; ville: str = ""; limite: date | None = None; type: str | None = None; lien: str = ""; texte: str = ""
@dataclass
class Profil:
    nom: str; metiers: list; ville: str; contrats: list; annees: int = 0; diplome: int | None = None; partout: bool = False

def cle(o):
    """Même titre, même entreprise, même ville = même offre vue sur deux sites. None si l'entreprise est inconnue."""
    if not o.entreprise: return None
    return " ".join(sorted(w.rstrip("es") for w in norm(o.titre).split() if len(w) > 2)), norm(o.entreprise), norm(o.ville or "dakar")

@dataclass
class Faits:
    """Ce que dit une annonce : ne dépend pas du profil, donc lu une seule fois et gardé en base."""
    metiers: list; contrat: str | None; annees: int | None; niveau: int | None; diplome: int | None

def lire(o, lexique=LEXIQUE):
    return Faits(metiers(o.titre, lexique), contrat_offre(o), annees(o.texte), niveau(o.titre), diplome(o.texte))

def score(p, o, aujourd_hui, faits=None):
    """Renvoie (score, raisons, à vérifier) ; score None = éliminée. `faits` évite de relire l'annonce."""
    if o.limite and o.limite < aujourd_hui: return None, ["offre expirée"], []
    f = faits or lire(o)
    ms = f.metiers; commun = [m for m in ms if m in p.metiers]
    if not commun: return None, ["autre métier"], []
    c = f.contrat
    if c == "stage" and "stage" not in p.contrats: return None, ["stage non souhaité"], []
    if c and c not in p.contrats: return None, [f"{c} non souhaité"], []
    if c is None and p.contrats == ["stage"]: return None, ["pas un stage"], []
    if o.ville and not p.partout and norm(o.ville) != norm(p.ville): return None, [f"à {o.ville}"], []
    pts, pour, flou = 0, [], []
    pts += 50 if ms[0] in p.metiers else 35; pour.append("métier")
    if o.ville: pts += 15; pour.append("ville")
    else: pts += 8; flou.append("ville")
    if c: pts += 10; pour.append("contrat")
    else: pts += 6; flou.append("contrat")
    a, n = f.annees, f.niveau
    if a is not None:
        if p.annees >= a: pts += 25; pour.append("expérience")
        else: pts += max(-30, 25 - 15 * (a - p.annees)); flou.append(f"{a} ans demandés")
    elif n == 2 and p.annees < 3: pts -= 5; flou.append("poste senior")
    elif n == 0: pts += 25; pour.append("débutant accepté")
    else: pts += 12; flou.append("expérience")
    d = f.diplome
    if d is not None and p.diplome is not None and p.diplome < d: pts -= 20; flou.append("diplôme")
    # trop loin de ce qui est demandé : l'offre reste visible, mais ne bipe pas
    trop_loin = a is not None and a - p.annees >= ECART or d is not None and p.diplome is not None and d - p.diplome >= ECART
    return max(0, min(SEUIL - 1 if trop_loin else 100, pts)), pour, flou
