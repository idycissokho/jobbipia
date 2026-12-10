import json

from jobbip.collecte import fiche_liggeybi, fiche_senjob, liste_liggeybi, liste_senjob, texte, vers_offre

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
    a = liste_liggeybi('<a href="/offre/logisticien">x</a><a href="/offre/logisticien">y</a><a href="/stage">z</a>')
    assert [x["lien"] for x in a] == ["https://liggeybi.com/offre/logisticien"]
    o = vers_offre({**a[0], **fiche_liggeybi(h)})
    assert (o.titre, o.entreprise, o.ville, str(o.limite), o.type, o.texte) == (
        "Logisticien", "Exemple", "Dakar", "2026-12-15", "CDD", "Bac+3\nExcel")


def test_texte_sans_script_ni_balise():
    assert texte("<p>Un&nbsp;&amp;  deux</p><script>x()</script><!-- c --><b>trois</b>") == "Un & deux\ntrois"
