from f26gen import *

GRILLE = "background-color: #2E1F14; background-image: radial-gradient(#4A3727 1.2px, transparent 1.2px); background-size: 22px 22px"

OFFRES = [
    (82, "Commercial terrain", "Exemple SARL, Dakar", "CDD", "Jusqu’au 20 décembre", "Expat-Dakar", "Il te manque : permis B", True),
    (76, "Vendeur en boutique", "Exemple Distribution, Dakar", "CDI", "Jusqu’au 28 décembre", "Liggeybi", "Il te manque : 1 an d’expérience", True),
    (71, "Téléconseiller", "Exemple Services, Dakar", "CDD", "Date limite non précisée", "Liggeybi", "À vérifier : diplôme non précisé", False),
]


def carte(o, large=False):
    score, titre, ligne, contrat, date, site, manque, nouveau = o
    tag = ('<span style="font-size: 11.5px; font-weight: 600; padding: 2px 8px; border-radius: 999px; background: #E3AE55; color: #2E1F14">Nouvelle</span>'
           if nouveau else "")
    return f'''<article style="background: #FFFFFF; border-radius: 16px; padding: 14px; display: flex; flex-direction: column; gap: 10px; border: 1px solid #E4DCD3">
<div style="display: flex; align-items: center; gap: 12px"><span style="flex: none; width: 52px; height: 52px; border-radius: 50%; background: conic-gradient(#85561C {score * 3.6}deg, #F3ECE4 0); display: flex; align-items: center; justify-content: center"><span style="width: 42px; height: 42px; border-radius: 50%; background: #FFFFFF; display: flex; align-items: center; justify-content: center; font-size: 14px; font-weight: 600">{score}%</span></span>
<span style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px"><span style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap"><strong style="font-size: 15.5px; font-weight: 600; line-height: 1.3">{titre}</strong>{tag}</span><span style="font-size: 13px; color: #66564A">{ligne}</span></span></div>
<div style="display: flex; flex-wrap: wrap; gap: 6px; font-size: 12.5px"><span style="padding: 3px 9px; border-radius: 999px; background: #F3ECE4">{contrat}</span><span style="padding: 3px 9px; border-radius: 999px; background: #F3ECE4">{date}</span><span style="padding: 3px 9px; border-radius: 999px; background: #F3ECE4">{site}</span></div>
<span style="font-size: 13.5px; color: #A33B22">{manque}</span>
</article>'''


def resume_flux(large=False):
    return f'''<section style="border-radius: 18px; padding: 16px; display: flex; flex-direction: column; gap: 12px; color: #FFFFFF; {GRILLE}">
<div style="display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600">{i("eclair", 18, "#E3AE55")}<span style="flex: 1">Recherche de ce matin</span><span style="font-size: 12.5px; font-weight: 600; padding: 4px 10px; border-radius: 999px; background: #E3AE55; color: #2E1F14">Terminé · 07:03</span></div>
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; text-align: center">
<span style="padding: 10px 4px; border-radius: 12px; background: #3A2A1D; display: flex; flex-direction: column; gap: 2px"><strong style="font-size: 22px; font-weight: 600">131</strong><span style="font-size: 12px; color: #E2D3C2">vérifiées</span></span>
<span style="padding: 10px 4px; border-radius: 12px; background: #3A2A1D; display: flex; flex-direction: column; gap: 2px"><strong style="font-size: 22px; font-weight: 600">64</strong><span style="font-size: 12px; color: #E2D3C2">écartées</span></span>
<span style="padding: 10px 4px; border-radius: 12px; background: #3A2A1D; display: flex; flex-direction: column; gap: 2px"><strong style="font-size: 22px; font-weight: 600; color: #F0C67E">3</strong><span style="font-size: 12px; color: #E2D3C2">pour toi</span></span>
</div>
<a href="#flux" style="align-self: flex-start; font-size: 13.5px; font-weight: 600; color: #F0C67E">Voir Aïda travailler</a>
</section>'''


def relance():
    return f'''<div style="display: flex; flex-direction: column; gap: 6px">
<a href="#relancer" style="height: 52px; border-radius: 14px; border: 1.5px solid #2E1F14; color: #2E1F14; font-size: 15.5px; font-weight: 600; text-decoration: none; display: flex; align-items: center; justify-content: center; gap: 10px">{i("relance", 20, "#2E1F14")}Relancer Aïda</a>
<span style="font-size: 12.5px; line-height: 1.4; color: #66564A; text-align: center">Une fois par jour, sur les offres les plus récentes.</span>
</div>'''


def nav(actif):
    def item(nom, icone, href):
        couleur = "#2E1F14" if nom == actif else "#66564A"
        poids = "600" if nom == actif else "500"
        trait = "background: #E3AE55" if nom == actif else "background: transparent"
        cur = ' aria-current="page"' if nom == actif else ""
        return (f'<a href="{href}"{cur} style="flex: 1; min-height: 56px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; '
                f'color: {couleur}; font-size: 12px; font-weight: {poids}; text-decoration: none"><span style="width: 28px; height: 3px; border-radius: 2px; {trait}"></span>{i(icone, 22, couleur)}{nom}</a>')
    return ('<nav aria-label="Menu principal" style="flex: none; display: flex; border-top: 1px solid #E4DCD3; background: #FFFFFF">'
            + item("Ma mission", "eclair", "Tableau.dc.html") + item("Mes offres", "liste_", "#offres") + item("Mon profil", "user", "#profil") + '</nav>')


ICONES["liste_"] = '<path d="M9 6h11M9 12h11M9 18h11"></path><path d="M4.5 6h.01M4.5 12h.01M4.5 18h.01"></path>'


def faire():
    corps = f'''<header style="flex: none; background: #2E1F14; color: #FFFFFF; padding: 16px 20px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; align-items: center; gap: 10px">{logo(26)}<strong style="font-size: 16px; font-weight: 600; flex: 1">JobBip IA</strong><span style="position: relative; width: 36px; height: 36px">{aida(36)}<span style="position: absolute; right: 0; bottom: 0; width: 10px; height: 10px; border-radius: 50%; background: #F0C67E; border: 2px solid #2E1F14"></span></span></div>
<h1 style="margin: 0; font-size: 22px; line-height: 1.25; font-weight: 600">Bonjour Awa. Voici ta mission.</h1>
<p style="margin: 0; display: flex; align-items: center; gap: 8px; font-size: 13px; color: #E2D3C2"><span style="flex: 1">Commerce et vente · Dakar · CDI, CDD · bip à 7 h</span><a href="Mission.dc.html" style="color: #F0C67E; font-weight: 600">Modifier</a></p>
</header>
<main style="flex: 1; min-height: 0; overflow: hidden; padding: 16px; display: flex; flex-direction: column; gap: 12px; background: #F3ECE4">
{resume_flux()}
{relance()}
<h2 style="margin: 4px 0 0; font-size: 17px; font-weight: 600">Tes offres du jour</h2>
{carte(OFFRES[0])}
{carte(OFFRES[1])}
</main>
{nav("Ma mission")}'''
    ecrire("Tableau.dc.html", page("Ma mission", corps))
