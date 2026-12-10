"""JobBip IA - nettoyage : annonces brutes (JSON) -> tableau clair (CSV), avant l'ajout à la base.

    python -m jobbip.traitement

Une ligne = une offre complète. Une offre à qui il manque un champ obligatoire n'entre pas dans
le tableau : elle reste dans offres.json et le programme affiche ce qui manque. Le texte complet reste dans offres.json, retrouvé par le lien.
"""
import csv, hashlib, re
from collections import Counter
from datetime import date
from pathlib import Path

from jobbip.collecte import FICHIER, VILLES, charger, vers_offre
from jobbip.matching import annees, cle, contrat, contrat_declare, contrat_offre, diplome, metiers, norm, phrases
from jobbip.refus import critere_interdit

TABLEAU = FICHIER.with_suffix(".csv")
COLONNES = ["id", "statut", "titre", "metiers", "entreprise", "ville", "contrat", "experience_ans",
            "diplome", "date_limite", "site", "lien", "lue_le"]
OBLIGATOIRES = ["titre", "metiers", "entreprise", "ville", "contrat", "date_limite", "lien"]
STATUTS = ["prête", "doublon", "expirée"]  # seules les « prête » iront dans la base
DIPLOMES = {-1: "BFEM", 0: "Bac"}


def propre(t):
    """Espaces en trop retirés ; un début « = + - @ » serait pris pour une formule par Excel."""
    return re.sub(r"\s+", " ", t or "").strip().lstrip("=+-@ ")


def contrat_contradictoire(o):
    """Le champ du site et le texte annoncent deux contrats différents : on ne sait pas lequel est vrai."""
    champ, declare = contrat(o.type or ""), contrat_declare(o.texte)
    if not champ: return False
    if declare: return contrat(declare) not in (champ, None) or champ != "freelance" and "prestation" in norm(declare)
    if re.search(r"\bcontrat (?:doit|reste)\b.* confirme", norm(o.texte)): return True
    autre = {"cdd": "cdi", "cdi": "cdd"}.get(champ)
    # « recrute en CDI » engage ; « possibilité d'embauche en CDI » parle de la suite
    return any(autre and re.search(rf"\ben {autre}\b", t) and not re.search(r"possib|pouvant|evolu|embauche|terme|apres|fin", t)
               for t in map(norm, phrases(o.texte)))


def ligne(d, aujourd_hui):
    o = vers_offre(d)
    ms, c, a, dip = metiers(o.titre), contrat_offre(o), annees(o.texte), diplome(o.texte)
    ville = VILLES.get(norm(o.ville), propre(o.ville))
    return dict(
        id=hashlib.sha256(o.lien.encode()).hexdigest()[:12],  # stable : même lien, même id
        statut="expirée" if o.limite and o.limite < aujourd_hui else "prête",
        titre=propre(o.titre), metiers=",".join(ms), entreprise=propre(o.entreprise), ville=ville,
        contrat=c or "", experience_ans="" if a is None else a,
        diplome="" if dip is None else DIPLOMES.get(dip, f"Bac+{dip}"),
        date_limite=o.limite.isoformat() if o.limite else "",
        site=d["site"], lien=o.lien, lue_le=d["lue_le"])


def traiter(annonces, aujourd_hui):
    """Renvoie (lignes complètes, offres écartées avec la raison)."""
    lignes, ecartees, cles = [], [], set()
    for d in annonces:
        l = ligne(d, aujourd_hui)
        motif = critere_interdit(d["titre"] + "\n" + d["texte"])
        if motif: ecartees.append((l, [f"critère interdit ({motif})"])); continue
        if contrat_contradictoire(vers_offre(d)): ecartees.append((l, ["contrat contradictoire"])); continue
        manque = [c for c in OBLIGATOIRES if not l[c]]
        if manque: ecartees.append((l, manque)); continue
        if l["statut"] != "expirée":
            k = cle(vers_offre(d))
            if k in cles: l["statut"] = "doublon"
            cles.add(k)
        lignes.append(l)
    return sorted(lignes, key=lambda l: (STATUTS.index(l["statut"]), l["date_limite"], l["titre"])), ecartees


def ecrire(lignes, fichier=TABLEAU):
    # utf-8-sig et « ; » : Excel en français l'ouvre directement, avec les accents et les colonnes
    with open(fichier, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLONNES, delimiter=";")
        w.writeheader(); w.writerows(lignes)


if __name__ == "__main__":
    annonces = charger()
    if not annonces: raise SystemExit("Aucune annonce : lance d'abord python -m jobbip.collecte")
    lignes, ecartees = traiter(annonces, date.today())
    ecrire(lignes)
    n = Counter(l["statut"] for l in lignes)
    print(f"{len(annonces)} annonces lues, {len(lignes)} dans le tableau", dict(n))
    print(f"{len(ecartees)} non ajoutées (champs manquants, critère interdit ou contrat contradictoire) :")
    for l, manque in ecartees: print(f"  - {l['site']} | {l['titre'][:60]} | {', '.join(manque)}")
    print("Tableau :", TABLEAU)
