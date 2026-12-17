from f26gen import *

GRILLE = "background-color: #2E1F14; background-image: radial-gradient(#4A3727 1.2px, transparent 1.2px); background-size: 22px 22px"


def faire():
    corps = etapes(3, "Mission.dc.html") + f'''
<main style="flex: 1; min-height: 0; padding: 20px; display: flex; flex-direction: column; gap: 18px">
{dit("Dernière étape. Ton numéro WhatsApp suffit : pas de mot de passe, pas de mail.", 36)}
{champ("Ton prénom", "Awa", "user", "Aïda l’utilise pour te saluer.")}
<div style="display: flex; flex-direction: column; gap: 6px">
<label style="font-size: 14px; font-weight: 600">Ton numéro WhatsApp</label>
<span style="height: 50px; box-sizing: border-box; border-radius: 14px; border: 1.5px solid #8C7B6C; display: flex; align-items: center; overflow: hidden; font-size: 15.5px"><span style="height: 100%; padding: 0 12px; background: #F3ECE4; border-right: 1.5px solid #8C7B6C; display: flex; align-items: center; font-weight: 600">+221</span><span style="padding: 0 14px">77 123 45 67</span></span>
</div>
<label style="display: flex; align-items: flex-start; gap: 12px; padding: 14px; border-radius: 14px; background: #F3ECE4; font-size: 14px; line-height: 1.5">
<span style="flex: none; width: 24px; height: 24px; border-radius: 6px; background: #2E1F14; display: flex; align-items: center; justify-content: center; margin-top: 1px">{i("check", 16, "#FFFFFF")}</span>
<span>J’accepte que JobBip IA garde mon profil et mon numéro pour m’envoyer des offres. Je peux tout effacer quand je veux.</span>
</label>
<p style="margin: 0; display: flex; align-items: flex-start; gap: 10px; font-size: 13px; line-height: 1.45; color: #66564A">{i("cadenas", 18, "#85561C", ' style="flex: none"')}Ton numéro ne sert qu’à t’envoyer tes offres. Il n’est jamais donné à un recruteur ni à un site.</p>
</main>
''' + bas(bouton("Créer mon compte", "Code.dc.html"))
    ecrire("Compte.dc.html", page("Compte", corps))

    code = etapes(3, "Compte.dc.html") + f'''
<main style="flex: 1; min-height: 0; padding: 24px 20px; display: flex; flex-direction: column; gap: 20px; color: #FFFFFF; {GRILLE}">
<span style="flex: none; width: 64px; height: 64px; border-radius: 50%; background: #47341F; display: flex; align-items: center; justify-content: center">{i("bulle", 30)}</span>
<h1 style="margin: 0; font-size: 26px; line-height: 1.2; font-weight: 600">Envoie ce code sur WhatsApp, Awa.</h1>
<p style="margin: 0; font-size: 15.5px; line-height: 1.5; color: #E2D3C2">C’est ce qui prouve que le numéro est bien le tien. Le bouton ouvre WhatsApp avec le message déjà écrit : tu n’as qu’à l’envoyer.</p>
<span style="align-self: flex-start; font-size: 24px; font-weight: 600; letter-spacing: 0.04em; padding: 14px 18px; border-radius: 14px; background: #47341F; color: #F0C67E">JobBip ab12cd34</span>
<ol style="margin: 0; padding-left: 20px; display: flex; flex-direction: column; gap: 8px; font-size: 14.5px; line-height: 1.45; color: #E2D3C2">
<li>Ouvre WhatsApp avec le bouton.</li>
<li>Envoie le message tel quel.</li>
<li>Aïda te répond « ton numéro est confirmé ».</li>
</ol>
<p style="margin: auto 0 0; font-size: 13px; line-height: 1.5; color: #E2D3C2">Ta mission commence tout de suite : tes offres t’attendent dans Ma mission.</p>
</main>
<div style="flex: none; padding: 12px 20px 20px; background: #2E1F14; border-top: 1px solid #47341F; display: flex; flex-direction: column; gap: 8px">
{bouton("Ouvrir WhatsApp", "#whatsapp", "#E3AE55", "#2E1F14")}
<a href="Tableau.dc.html" style="height: 44px; display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: 600; color: #F0C67E">Voir Ma mission</a>
</div>
'''
    ecrire("Code.dc.html", page("Confirmer le numéro", code))
