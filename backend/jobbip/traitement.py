"""JobBip IA - nettoyage : annonces brutes (JSON) -> tableau clair (CSV), avant l'ajout à la base.

    python -m jobbip.traitement

Une ligne = une offre. Le texte complet reste dans offres.json, retrouvé par le lien.
"""
import csv, hashlib, re
from collections import Counter
from datetime import date
from pathlib import Path

from jobbip.collecte import FICHIER, charger, vers_offre
from jobbip.matching import annees, cle, contrat_offre, diplome, metiers, norm

TABLEAU = FICHIER.with_suffix(".csv")
COLONNES = ["id", "statut", "titre", "metiers", "entreprise", "ville", "contrat", "experience_ans",
            "diplome", "date_limite", "a_verifier", "site", "lien", "lue_le"]
STATUTS = ["prête", "à compléter", "doublon", "expirée"]  # seules les « prête » iront dans la base
DIPLOMES = {-1: "BFEM", 0: "Bac"}
VILLES = {norm(v): v for v in (
    "Dakar|Thiès|Saint-Louis|Ziguinchor|Kaolack|Mbour|Rufisque|Diamniadio|Touba|Diourbel|Louga|Fatick|Kolda|Matam|"
    "Tambacounda|Kédougou|Sédhiou|Kaffrine|Pikine|Guédiawaye|Saly|Richard-Toll|Tivaouane|Podor|Bakel").split("|")}


def propre(t):
    """Espaces en trop retirés ; un début « = + - @ » serait pris pour une formule par Excel."""
    return re.sub(r"\s+", " ", t or "").strip().lstrip("=+-@ ")


def ligne(d, aujourd_hui):
    o = vers_offre(d)
    ms, c, a, dip = metiers(o.titre), contrat_offre(o), annees(o.texte), diplome(o.texte)
    ville = VILLES.get(norm(o.ville), propre(o.ville))
    manque = [nom for nom, v in (("métier", ms), ("entreprise", o.entreprise), ("ville", ville), ("contrat", c),
                                 ("date limite", o.limite)) if not v]
    return dict(
        id=hashlib.sha256(o.lien.encode()).hexdigest()[:12],  # stable : même lien, même id
        statut="expirée" if o.limite and o.limite < aujourd_hui else "prête" if ms else "à compléter",
        titre=propre(o.titre), metiers=",".join(ms), entreprise=propre(o.entreprise), ville=ville,
        contrat=c or "", experience_ans="" if a is None else a,
        diplome="" if dip is None else DIPLOMES.get(dip, f"Bac+{dip}"),
        date_limite=o.limite.isoformat() if o.limite else "", a_verifier=", ".join(manque),
        site=d["site"], lien=o.lien, lue_le=d["lue_le"])


def traiter(annonces, aujourd_hui):
    """Nettoie, marque les doublons, trie par statut puis par date limite."""
    lignes, cles, titres = [], set(), {}
    # l'entreprise connue d'abord : c'est la version la plus complète qu'on garde
    for d in sorted(annonces, key=lambda d: not d["entreprise"]):
        l = ligne(d, aujourd_hui)
        if l["statut"] != "expirée":
            k, t = cle(vers_offre(d)), (norm(l["titre"]), l["ville"])
            if k and k in cles: l["statut"] = "doublon"
            elif not k and t in titres:  # entreprise inconnue : on signale, on ne supprime pas
                l["a_verifier"] += f", doublon possible de {titres[t]}"
            cles.add(k); titres.setdefault(t, l["id"])
        lignes.append(l)
    return sorted(lignes, key=lambda l: (STATUTS.index(l["statut"]), l["date_limite"] or "9999", l["titre"]))


def ecrire(lignes, fichier=TABLEAU):
    # utf-8-sig et « ; » : Excel en français l'ouvre directement, avec les accents et les colonnes
    with open(fichier, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLONNES, delimiter=";")
        w.writeheader(); w.writerows(lignes)


if __name__ == "__main__":
    lignes = traiter(charger(), date.today())
    if not lignes: raise SystemExit("Aucune annonce : lance d'abord python -m jobbip.collecte")
    ecrire(lignes)
    n = Counter(l["statut"] for l in lignes)
    print(len(lignes), "annonces :", ", ".join(f"{n[s]} {s}" for s in STATUTS if n[s]))
    print("Tableau :", TABLEAU)
