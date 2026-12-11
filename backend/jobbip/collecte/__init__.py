"""JobBip IA - collecte de test des annonces complètes de Liggeybi et Expat-Dakar (Senjob en pause).

    python -m jobbip.collecte --max 10

Usage local seulement : ces sites demandent une autorisation avant toute
republication (voir docs/sources.md). Rien n'est envoyé ni publié ici.
"""
import html, json, os, re
from datetime import date
from pathlib import Path

from jobbip.collecte.http import AccesRefuse, ClientPoli as Site, PageIndisponible, SourceIndisponible
from jobbip.matching import Offre, norm

FICHIER = Path(__file__).parents[2] / "donnees" / "offres.json"
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
VILLES = {norm(v): v for v in (
    "Dakar|Thiès|Saint-Louis|Ziguinchor|Kaolack|Mbour|Rufisque|Diamniadio|Touba|Diourbel|Louga|Fatick|Kolda|Matam|"
    "Tambacounda|Kédougou|Sédhiou|Kaffrine|Pikine|Guédiawaye|Saly|Richard-Toll|Tivaouane|Podor|Bakel").split("|")}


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
    # dates limites ajoutées par le site, parfois contraires à l'annonce ; entreprise souvent absente ou fausse
    "Expat-Dakar": ("https://www.expat-dakar.com", ["/emploi"] + [f"/emploi?page={n}" for n in range(2, 11)], liste_expat, fiche_expat),
}
SITES = {
    "Liggeybi": ("https://liggeybi.com", ["/offre-demploi", "/stage"], liste_liggeybi, fiche_liggeybi),
}


def charger(fichier: Path = FICHIER) -> list[dict]:
    return json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else []


def enregistrer(offres: list[dict], fichier: Path = FICHIER) -> None:
    """Écrit à côté puis remplace : une coupure ne détruit pas les annonces déjà collectées."""
    provisoire = fichier.with_suffix(".tmp")
    provisoire.write_text(json.dumps(offres, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(provisoire, fichier)


def vers_offre(d):
    return Offre(d["titre"], d["entreprise"], d["ville"], date.fromisoformat(d["limite"]) if d["limite"] else None,
                 d["type"], d["lien"], d["texte"])


def collecter(maximum: int, fichier: Path = FICHIER, seulement: str | None = None,
              injoignables: list[str] | None = None) -> list[dict]:
    """Ajoute au plus `maximum` nouvelles annonces par site. Une annonce déjà lue n'est pas redemandée.

    Les sites qui refusent l'accès ou ne répondent pas sont ajoutés à `injoignables`.
    """
    injoignables = [] if injoignables is None else injoignables
    offres = charger(fichier)
    connues = {o["lien"] for o in offres}
    fichier.parent.mkdir(exist_ok=True)
    for nom, (racine, pages, liste, fiche) in SITES.items():
        if seulement and nom != seulement: continue
        n = pannes = 0
        try:
            site = Site(racine)
            nouvelles = {}
            for p in pages:
                if len(nouvelles) >= maximum: break  # assez d'annonces : inutile de charger la page suivante
                try: annonces = liste(site.page(racine + p))
                except PageIndisponible as e:
                    if not nouvelles: raise
                    print(f"{nom} : liste incomplète, {e}"); break
                if not annonces: print(f"{nom} : aucune annonce sur {p}, la page a peut-être changé"); break
                nouvelles |= {a["lien"]: a for a in annonces if a["lien"] not in connues}
            for a in list(nouvelles.values())[:maximum]:
                try: detail = fiche(site.page(a["lien"])); pannes = 0
                except PageIndisponible as e:
                    if e.statut: pannes = 0  # le site a répondu
                    print(f"{nom} : ignorée, {e}"); continue
                except (KeyError, TypeError, AttributeError, ValueError): print(f"{nom} : fiche mal formée : {a['lien']}"); continue
                except SourceIndisponible as e:
                    pannes += 1
                    if pannes == 2: raise  # deux de suite : c'est le site qui est en panne, pas la fiche
                    print(f"{nom} : ignorée, {e}"); continue
                if not detail or not detail["texte"]: print(f"{nom} : fiche illisible : {a['lien']}"); continue
                offres.append({**a, **detail, "lue_le": date.today().isoformat()}); n += 1
                enregistrer(offres, fichier)
        except AccesRefuse as e: print(f"{nom} : arrêt, {e}"); injoignables.append(nom)
        except (SourceIndisponible, PageIndisponible) as e: print(f"{nom} : site injoignable, {e}"); injoignables.append(nom)
        print(f"{nom} : {n} nouvelle(s) annonce(s)")
    return offres
