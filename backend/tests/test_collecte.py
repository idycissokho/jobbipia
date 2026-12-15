import json

from jobbip import collecte
from jobbip.collecte import (
    EN_PAUSE, SITES, fiche_expat, fiche_senjob, liste_expat, liste_senjob, texte, vers_offre)
from jobbip.collecte.liggeybi import Liggeybi

LIGNE = '''<tr><td><a href="https://senjob.com/sn/jobseekers/aide-comptable_e_1.html" style="x">
 Aide comptable <!-- ico --><img src="b.gif"></a></td>
<td><span class="v"><span class="glyphicon glyphicon-map-marker"></span>  Dakar </span></td>
<td><span class="glyphicon glyphicon-calendar"></span><span style="display:none;">2026-12-09</span>09&nbsp;D&eacute;c.</td>
<td><span class="glyphicon glyphicon-time"></span><span style="display:none;">
 2026-12-24</span> Expire</td></tr>'''


def test_liste_senjob_sans_doublon():
    assert liste_senjob(LIGNE * 2) == [dict(
        site="Senjob", titre="Aide comptable", entreprise="", ville="Dakar", limite="2026-12-24", type=None,
        lien="https://senjob.com/sn/jobseekers/aide-comptable_e_1.html")]


def test_fiche_senjob():
    h = '<div id="articlebi" style="x">\n<p>\n<div class="view">\nProfil<br />\n3 ans d&#039;exp&eacute;rience<br /></div>\n\n</p></div><p>Autre</p>'
    assert fiche_senjob(h) == {"texte": "Profil\n3 ans d'expérience"}
    infos = '''<td><span style="x">Localisation</span></td>\n<td align="left">Dakar (Sénégal) /\n Sénégal </td>
        <td><span>Expiration</span></td>\n<td>24&nbsp;D&eacute;cembre&nbsp;2026</td>'''
    assert fiche_senjob(infos + h) == {"texte": "Profil\n3 ans d'expérience", "ville": "Dakar", "limite": "2026-12-24"}
    assert fiche_senjob("<p>page changée</p>") is None


def test_liggeybi_et_conversion_en_offre():
    d = {"@type": "JobPosting", "title": "Logisticien", "description": "<ul><li>Bac+3</li><li>Excel</li></ul>",
         "validThrough": "2026-12-15T23:59:59.000Z", "hiringOrganization": {"name": "Exemple"},
         "jobLocation": {"address": {"addressLocality": "Dakar"}}}
    h = f'<script type="application/ld+json">{json.dumps(d)}</script><li><strong>Type de contrat :</strong> CDD</li>'
    a = Liggeybi().liste("/offre-demploi", '<a href="/offre/logisticien">x</a><a href="/offre/logisticien">y</a><a href="/stage">z</a>')
    assert [x["lien"] for x in a] == ["https://liggeybi.com/offre/logisticien"]
    o = vers_offre({**a[0], **Liggeybi().fiche(h)})
    assert (o.titre, o.entreprise, o.ville, str(o.limite), o.type, o.texte) == (
        "Logisticien", "Exemple", "Dakar", "2026-12-15", "CDD", "Bac+3\nExcel")


def test_texte_sans_script_ni_balise():
    assert texte("<p>Un&nbsp;&amp;  deux</p><script>x()</script><!-- c --><b>trois</b>") == "Un & deux\ntrois"


CARTE = '''<article class="tw-sr-card"><a href="https://www.expat-dakar.com/annonce/{0}" data-t-listing_title="{1}">x</a>
<p class="tw-sr-card__location"><svg></svg><span>{2}</span></p></article>'''


def test_liste_expat_lieu_et_titre():
    r = liste_expat(CARTE.format("chauffeur-1", "Chauffeur d&#039;agence", "VDN, Dakar")
                    + CARTE.format("vendeur-2", "Vendeur", "Mbour, Thiès") + CARTE.format("menage-3", "Ménage", "Autres, Autres")
                    + CARTE.format("chauffeur-1", "Chauffeur d&#039;agence", "VDN, Dakar"))
    assert [(a["titre"], a["ville"]) for a in r] == [("Chauffeur d'agence", "Dakar"), ("Vendeur", "Mbour"), ("Ménage", "")]
    assert r[0]["lien"] == "https://www.expat-dakar.com/annonce/chauffeur-1" and r[0]["site"] == "Expat-Dakar"


def fiche_html(organisation, niveau="<dt class=\"listing-item__properties__title\"> Niveau d&#039;emploi </dt><dd class=\"x\"> CDD </dd>"):
    d = {"@graph": [{"@type": "WebSite"}, {"@type": "ItemPage", "mainEntity": {
        "@type": "JobPosting", "description": "Missions :\r\nConduire", "validThrough": "2027-04-09",
        "hiringOrganization": organisation}}]}
    return f'<script type="application/ld+json">{json.dumps(d)}</script><dl>{niveau}</dl>'


def test_fiche_expat():
    assert fiche_expat(fiche_html({"name": "Exemple SARL"})) == dict(
        entreprise="Exemple SARL", limite="2027-04-09", type="CDD", texte="Missions :\nConduire")
    assert fiche_expat("<p>page changée</p>") is None


def test_fiche_expat_ne_garde_pas_le_mail_de_l_annonceur():
    f = fiche_expat(fiche_html({"sameAs": "awa@exemple.sn"}, niveau=""))
    assert f["entreprise"] == "" and f["type"] is None and "awa@" not in json.dumps(f)


def test_senjob_est_en_pause():
    assert "Senjob" in EN_PAUSE and "Senjob" not in SITES


def test_emploi_dakar_n_est_pas_collecte_sans_autorisation():
    assert not any("emploidakar" in s.racine for s in SITES.values())


def test_collecte_s_arrete_des_qu_il_y_a_assez_d_annonces(tmp_path, monkeypatch):
    demandees = []

    class FauxSite:
        def __init__(self, racine): pass
        def page(self, url): demandees.append(url); return url

    liste = lambda h: [dict(site="X", titre="Chauffeur", ville="", lien=f"{h}/{i}") for i in range(2)]
    fiche = lambda h: dict(entreprise="", limite=None, type=None, texte="texte")
    monkeypatch.setattr(collecte, "Site", FauxSite)
    class Source:
        def __init__(self, racine, pages): self.nom, self.racine, self.pages = racine, racine, pages
        def liste(self, chemin, h): return liste(h)
        def fiche(self, h): return fiche(h)

    monkeypatch.setattr(collecte, "SITES", {"X": Source("x", ["/1", "/2", "/3"]), "Y": Source("y", ["/1"])})
    f = tmp_path / "d" / "offres.json"
    assert len(collecte.collecter(3, f, seulement="X")) == 3
    assert demandees == ["x/1", "x/2", "x/1/0", "x/1/1", "x/2/0"]
    demandees.clear()
    assert len(collecte.collecter(1, f, seulement="X")) == 4
    assert demandees == ["x/1", "x/2", "x/2/1"]  # les annonces déjà lues ne sont pas redemandées
