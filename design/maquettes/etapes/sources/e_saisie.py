from f26gen import *


def faire():
    suggestions = "".join(
        f'<li style="padding: 11px 14px; display: flex; align-items: center; gap: 10px; font-size: 14.5px{bord}">{i("livre", 16, "#85561C")}<span style="flex: 1"><strong style="font-weight: 600">{a}</strong><span style="color: #66564A"> · {b}</span></span></li>'
        for a, b, bord in [
            ("Agent de quai", "Logistique et achats", "; background: #F3ECE4"),
            ("Agent d’accueil", "Relation client et accueil", "; border-top: 1px solid #E4DCD3"),
            ("Agent de sécurité", "Sécurité et gardiennage", "; border-top: 1px solid #E4DCD3"),
        ]
    )
    corps = etapes(1, "Main.dc.html") + f'''
<main style="flex: 1; min-height: 0; padding: 20px; display: flex; flex-direction: column; gap: 16px">
{dit("Dis-moi ce que tu cherches, avec tes mots : « chauffeur », « caissière »…", 36)}
<div style="display: flex; flex-direction: column; gap: 6px">
<label style="font-size: 14px; font-weight: 600">Ton métier</label>
<span style="height: 50px; box-sizing: border-box; padding: 0 14px; border-radius: 14px; border: 2px solid #2E1F14; background: #FFFFFF; display: flex; align-items: center; gap: 10px; font-size: 15.5px">{i("recherche", 18, "#85561C")}<span style="flex: 1">agent de</span></span>
<ul aria-label="Métiers proposés" style="list-style: none; margin: 0; padding: 0; border: 1.5px solid #E4DCD3; border-radius: 14px; overflow: hidden">{suggestions}</ul>
<span style="font-size: 12.5px; color: #66564A">Pas dans la liste ? <a href="#liste" style="font-weight: 600">Voir les 22 domaines</a></span>
</div>
{champ("Ta ville", "Dakar", "pin")}
<div style="display: flex; flex-direction: column; gap: 8px">
<span style="font-size: 14px; font-weight: 600">Ton expérience</span>
<div style="display: flex; flex-wrap: wrap; gap: 8px">{puce("Je débute")}{puce("1 à 2 ans", True)}{puce("3 à 5 ans")}{puce("Plus de 5 ans")}</div>
</div>
<div style="display: flex; flex-direction: column; gap: 8px">
<span style="font-size: 14px; font-weight: 600">Ton plus haut diplôme</span>
<div style="display: flex; flex-wrap: wrap; gap: 8px">{puce("Aucun")}{puce("BFEM")}{puce("Bac", True)}{puce("Bac+2")}{puce("Licence")}{puce("Master et plus")}</div>
</div>
</main>
''' + bas(bouton("Continuer", "Mission.dc.html"))
    ecrire("Saisie.dc.html", page("Profil à la main", corps, hauteur=960))
