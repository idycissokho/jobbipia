from f26gen import *

GRILLE = "background-color: #2E1F14; background-image: radial-gradient(#4A3727 1.2px, transparent 1.2px); background-size: 22px 22px"


def etape(texte, etat):
    if etat == "fait":
        marque = f'<span style="flex: none; width: 24px; height: 24px; border-radius: 50%; background: #E3AE55; display: flex; align-items: center; justify-content: center">{i("check", 14, "#2E1F14")}</span>'
        style = "background: #3A2A1D; border: 1.5px solid #A8732F; color: #FFFFFF"
    elif etat == "actif":
        marque = ('<svg class="jb-tourne" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" style="flex: none"><circle cx="12" cy="12" r="9" fill="none" stroke="#5A4532" stroke-width="3"></circle>'
                  '<path d="M12 3a9 9 0 0 1 9 9" fill="none" stroke="#E3AE55" stroke-width="3" stroke-linecap="round"></path></svg>')
        style = "background: rgba(227,174,85,.12); border: 1.5px solid #E3AE55; color: #FFFFFF; box-shadow: 0 0 0 5px rgba(227,174,85,.16)"
    else:
        marque = '<span style="flex: none; width: 24px; height: 24px; border-radius: 50%; border: 2px solid #5A4532; box-sizing: border-box"></span>'
        style = "background: #33251A; border: 1.5px solid #5A4532; color: #A8977F"
    return f'<li style="display: flex; align-items: center; gap: 12px; padding: 14px; border-radius: 14px; font-size: 14.5px; line-height: 1.4; {style}">{marque}<span>{texte}</span></li>'


def faire():
    corps = etapes(1, "Main.dc.html") + f'''
<main style="flex: 1; min-height: 0; padding: 22px 20px; display: flex; flex-direction: column; gap: 18px; color: #FFFFFF; {GRILLE}">
<div style="display: flex; align-items: center; gap: 14px">
<span style="position: relative; flex: none; width: 56px; height: 56px">{aida(56)}<span style="position: absolute; right: 0; bottom: 0; width: 14px; height: 14px; border-radius: 50%; background: #F0C67E; border: 2px solid #2E1F14"></span></span>
<div style="display: flex; flex-direction: column; gap: 4px">
<span style="display: flex; align-items: center; gap: 8px"><strong style="font-size: 17px; font-weight: 600">Aïda</strong><span style="font-size: 11px; font-weight: 600; padding: 2px 7px; border-radius: 6px; background: #E3AE55; color: #2E1F14">Agent IA</span></span>
<span role="status" style="font-size: 14px; color: #E2D3C2">lit ton CV…</span>
</div>
</div>
<h1 style="margin: 0; font-size: 24px; line-height: 1.25; font-weight: 600">Je lis ton CV. Ça prend quelques secondes.</h1>
<span style="align-self: flex-start; display: flex; align-items: center; gap: 8px; font-size: 13.5px; padding: 8px 12px; border-radius: 12px; background: #47341F; color: #E2D3C2">{i("doc", 18)}mon-cv.pdf · 2 pages</span>
<ol style="list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 10px">
{etape("Je retire ton nom, ton numéro, ton mail et ton adresse", "fait")}
{etape("Je lis tes expériences, tes diplômes et tes langues", "actif")}
{etape("Je prépare ton profil et quelques conseils", "attente")}
</ol>
<div style="display: flex; flex-direction: column; gap: 8px; padding: 14px; border-radius: 14px; border: 1px dashed #5A4532">
<span style="display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 600; color: #F0C67E">{i("cadenas", 16)}Ce que l’IA reçoit vraiment</span>
<p style="margin: 0; font-size: 13px; line-height: 1.55; color: #E2D3C2"><span style="background: #47341F; padding: 0 4px; border-radius: 4px">[nom retiré]</span> · <span style="background: #47341F; padding: 0 4px; border-radius: 4px">[numéro retiré]</span><br>Commercial terrain, 2023 à 2025. Prospection, suivi des clients, Excel. Bac G, 2021. Français, wolof.</p>
</div>
<a href="Saisie.dc.html" style="margin-top: auto; align-self: center; font-size: 14px; font-weight: 600; color: #F0C67E">Annuler et remplir moi-même</a>
</main>
'''
    ecrire("Lecture.dc.html", page("Aïda lit ton CV", corps))
