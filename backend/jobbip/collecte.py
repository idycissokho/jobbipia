"""JobBip IA - collecte de test des annonces complètes de Liggeybi et Expat-Dakar (Senjob en pause).

    python -m jobbip.collecte --max 10

Usage local seulement : ces sites demandent une autorisation avant toute
republication (voir docs/sources.md). Rien n'est envoyé ni publié ici.
"""
import argparse, html, json, re, time
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from jobbip.matching import Offre, norm

FICHIER = Path(__file__).parent.parent / "donnees" / "offres.json"
AGENT = "collecte-offres/0.1"
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
VILLES = {norm(v): v for v in (
    "Dakar|Thiès|Saint-Louis|Ziguinchor|Kaolack|Mbour|Rufisque|Diamniadio|Touba|Diourbel|Louga|Fatick|Kolda|Matam|"
    "Tambacounda|Kédougou|Sédhiou|Kaffrine|Pikine|Guédiawaye|Saly|Richard-Toll|Tivaouane|Podor|Bakel").split("|")}
PAUSE = 3  # secondes entre deux requêtes


class AccesRefuse(Exception):
    """Le site refuse ou demande de ralentir : on s'arrête, on ne contourne pas."""


class Site:
    """Lit les pages d'un site en respectant robots.txt et une pause entre les requêtes."""
    def __init__(self, racine):
        self.robots = RobotFileParser()
        self.robots.parse(self._lire(racine + "/robots.txt").splitlines())

    def _lire(self, url):
        time.sleep(PAUSE)
        try:
            with urlopen(Request(quote(url, safe=":/?&=#%"), headers={"User-Agent": AGENT}), timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except HTTPError as e:
            if e.code in (401, 403, 429): raise AccesRefuse(f"{e.code} sur {url}") from e
            raise

    def page(self, url):
        if not self.robots.can_fetch(AGENT, quote(url, safe=":/?&=#%")):
            raise AccesRefuse(f"robots.txt interdit {url}")
        return self._lire(url)


def texte(h):
    """HTML -> texte, une ligne par paragraphe ou puce."""
    h = re.sub(r"(?s)<!--.*?-->|<(script|style)\b.*?</\1>", "", h)
    h = re.sub(r"(?i)<br\s*/?>|</(?:p|li|h\d|div|tr|ul|ol)>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")
    return "\n".join(x for x in (re.sub(r"\s+", " ", l).strip() for l in t.split("\n")) if x)


def liste_senjob(h):
    """Lignes de la liste : titre, ville, date limite, lien. Les offres sponsorisées y sont deux fois."""
    vues = {}
    for m in re.finditer(r'(?s)<a href="([^"]+_e_\d+\.html)"[^>]*>(.*?)</a>(.*?)</tr>', h):
        lien, titre, reste = m[1], texte(m[2]).replace("\n", " "), m[3]
        ville = re.search(r"(?s)glyphicon-map-marker.*?</span>(.*?)</span>", reste)
        fin = re.search(r"(?s)glyphicon-time.*?(\d{4}-\d\d-\d\d)", reste)
        if titre and lien not in vues:
            vues[lien] = dict(site="Senjob", titre=titre, entreprise="", ville=texte(ville[1]) if ville else "",
                              limite=fin[1] if fin else None, type=None, lien=lien)
    return list(vues.values())


def fiche_senjob(h):
    """Ville et date limite sont relues ici : la liste coupe les villes et n'a pas toujours la date."""
    m = re.search(r'(?s)<div id="articlebi".*?<div class="view">(.*?)</div>\s*</p>', h)
    if not m: return None
    d = {"texte": texte(m[1])}
    champ = lambda nom: re.search(rf"(?s)>{nom}</span>\s*</td>\s*<td[^>]*>(.*?)</td>", h)
    if v := champ("Localisation"):
        ville = re.split(r"[/(]", texte(v[1]).replace("\n", " "))[0].strip()
        if ville: d["ville"] = ville
    if (f := champ("Expiration")) and (x := re.match(r"(\d{1,2}) (\w+) (\d{4})", texte(f[1]))) and x[2].lower() in MOIS:
        d["limite"] = date(int(x[3]), MOIS.index(x[2].lower()) + 1, int(x[1])).isoformat()
    return d


def liste_liggeybi(h):
    chemins = dict.fromkeys(re.findall(r'href="(/offre/[^"]+)"', h))
    return [dict(site="Liggeybi", lien="https://liggeybi.com" + c) for c in chemins]


def fiche_liggeybi(h):
    """La fiche contient un bloc JobPosting (schema.org) ; le type de contrat n'est clair que dans la page."""
    for bloc in re.findall(r'(?s)<script[^>]*ld\+json[^>]*>(.*?)</script>', h):
        try: d = json.loads(bloc)
        except ValueError: continue
        if not isinstance(d, dict) or d.get("@type") != "JobPosting": continue
        lieu = d.get("jobLocation") or {}
        if isinstance(lieu, list): lieu = lieu[0] if lieu else {}
        c = re.search(r"<strong>Type de contrat :</strong>(.*?)</li>", h)
        return dict(titre=d["title"], entreprise=(d.get("hiringOrganization") or {}).get("name", ""),
                    ville=(lieu.get("address") or {}).get("addressLocality") or "",
                    limite=(d.get("validThrough") or "")[:10] or None,
                    type=texte(c[1]) if c else None, texte=texte(d.get("description", "")))
    return None


def liste_expat(h):
    """Lieu écrit « quartier, région » ; on garde la ville si on la connaît (« Mbour, Thiès » -> Mbour)."""
    vues = {}
    for a in re.findall(r"(?s)<article.*?</article>", h):
        lien = re.search(r'href="(https://www\.expat-dakar\.com/annonce/[^"]+)"', a)
        titre = re.search(r'data-t-listing_title="([^"]*)"', a)
        lieu = re.search(r"(?s)card__location.*?<span>(.*?)</span>", a)
        if not lien or not titre: continue
        parts = [x.strip() for x in texte(lieu[1]).split(",")] if lieu else []
        ville = next((VILLES[norm(x)] for x in parts if norm(x) in VILLES), "")
        vues[lien[1]] = dict(site="Expat-Dakar", titre=html.unescape(titre[1]).strip(), ville=ville, lien=lien[1])
    return list(vues.values())


def fiche_expat(h):
    """L'annonceur peut être un particulier : on ne garde que le nom d'entreprise déclaré, jamais son mail."""
    for bloc in re.findall(r'(?s)<script[^>]*ld\+json[^>]*>(.*?)</script>', h):
        try: graphe = json.loads(bloc).get("@graph", [])
        except (ValueError, AttributeError): continue
        for d in (x.get("mainEntity") or {} for x in graphe):
            if d.get("@type") != "JobPosting": continue
            # « Type de contrat » y vaut « Temps plein » ; CDD ou CDI est dans « Niveau d'emploi »
            c = re.search(r"(?s)Niveau d(?:'|&#0?39;)emploi\s*</dt>\s*<dd[^>]*>(.*?)</dd>", h)
            return dict(entreprise=(d.get("hiringOrganization") or {}).get("name") or "",
                        limite=(d.get("validThrough") or "")[:10] or None,
                        type=texte(c[1]) if c else None, texte=texte(d.get("description", "")))
    return None


# Non collecté : Senjob ne donne pas l'entreprise dans ses champs, donc aucune offre ne serait complète.
# Pour le reprendre, déplacer la ligne dans SITES.
EN_PAUSE = {
    "Senjob": ("https://senjob.com", ["/sn/offres-d-emploi.php"], liste_senjob, fiche_senjob),
}
SITES = {
    "Liggeybi": ("https://liggeybi.com", ["/offre-demploi", "/stage"], liste_liggeybi, fiche_liggeybi),
    "Expat-Dakar": ("https://www.expat-dakar.com", ["/emploi"] + [f"/emploi?page={n}" for n in range(2, 11)], liste_expat, fiche_expat),
}


def charger(fichier=FICHIER):
    return json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else []


def vers_offre(d):
    return Offre(d["titre"], d["entreprise"], d["ville"], date.fromisoformat(d["limite"]) if d["limite"] else None,
                 d["type"], d["lien"], d["texte"])


def collecter(maximum, fichier=FICHIER, seulement=None):
    """Ajoute au plus `maximum` nouvelles annonces par site. Une annonce déjà lue n'est pas redemandée."""
    offres = charger(fichier)
    connues = {o["lien"] for o in offres}
    fichier.parent.mkdir(exist_ok=True)
    for nom, (racine, pages, liste, fiche) in SITES.items():
        if seulement and nom != seulement: continue
        n = 0
        try:
            site = Site(racine)
            nouvelles = {}
            for p in pages:
                if len(nouvelles) >= maximum: break  # assez d'annonces : inutile de charger la page suivante
                annonces = liste(site.page(racine + p))
                if not annonces: print(f"{nom} : aucune annonce sur {p}, la page a peut-être changé"); break
                nouvelles |= {a["lien"]: a for a in annonces if a["lien"] not in connues}
            for a in list(nouvelles.values())[:maximum]:
                try: detail = fiche(site.page(a["lien"]))
                except HTTPError as e: print(f"{nom} : {e.code}, ignorée : {a['lien']}"); continue
                if not detail or not detail["texte"]: print(f"{nom} : fiche illisible : {a['lien']}"); continue
                offres.append({**a, **detail, "lue_le": date.today().isoformat()}); n += 1
                fichier.write_text(json.dumps(offres, ensure_ascii=False, indent=1), encoding="utf-8")
        except AccesRefuse as e: print(f"{nom} : arrêt, {e}")
        except (HTTPError, URLError, TimeoutError) as e: print(f"{nom} : site injoignable, {e}")
        print(f"{nom} : {n} nouvelle(s) annonce(s)")
    return offres


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Collecte de test, en local")
    p.add_argument("--max", type=int, default=10, help="nouvelles annonces par site (10 par défaut)")
    p.add_argument("--site", choices=SITES, help="un seul site (tous par défaut)")
    a = p.parse_args()
    print(len(collecter(a.max, seulement=a.site)), "annonces dans", FICHIER)
