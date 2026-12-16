from f26gen import *


def heure(h, legende, choisi=False):
    if choisi:
        return (f'<span style="padding: 12px 6px; border-radius: 14px; border: 2px solid #2E1F14; background: #2E1F14; color: #FFFFFF; display: flex; flex-direction: column; align-items: center; gap: 2px">'
                f'<strong style="font-size: 17px; font-weight: 600">{h}</strong><span style="font-size: 11.5px; color: #E2D3C2">{legende}</span></span>')
    return (f'<span style="padding: 12px 6px; border-radius: 14px; border: 1.5px solid #8C7B6C; display: flex; flex-direction: column; align-items: center; gap: 2px">'
            f'<strong style="font-size: 17px; font-weight: 600">{h}</strong><span style="font-size: 11.5px; color: #66564A">{legende}</span></span>')


def faire():
    corps = etapes(2, "Compris.dc.html") + f'''
<main style="flex: 1; min-height: 0; padding: 20px; display: flex; flex-direction: column; gap: 20px">
{dit("Maintenant, ta mission : ce que je cherche pour toi, et quand je t’écris.", 36)}
<section style="display: flex; flex-direction: column; gap: 10px">
<h2 style="margin: 0; font-size: 16px; font-weight: 600">Quels contrats ?</h2>
<div style="display: flex; flex-wrap: wrap; gap: 8px">{puce("CDI", True)}{puce("CDD", True)}{puce("Stage")}{puce("Intérim")}{puce("Freelance")}{puce("Alternance")}</div>
</section>
<section style="display: flex; flex-direction: column; gap: 10px">
<h2 style="margin: 0; font-size: 16px; font-weight: 600">Bipe-moi à partir de</h2>
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px">
<span style="height: 48px; border-radius: 14px; border: 2px solid #2E1F14; background: #2E1F14; color: #FFFFFF; font-size: 16px; font-weight: 600; display: flex; align-items: center; justify-content: center">70 %</span>
<span style="height: 48px; border-radius: 14px; border: 1.5px solid #8C7B6C; font-size: 16px; font-weight: 600; display: flex; align-items: center; justify-content: center">80 %</span>
<span style="height: 48px; border-radius: 14px; border: 1.5px solid #8C7B6C; font-size: 16px; font-weight: 600; display: flex; align-items: center; justify-content: center">90 %</span>
</div>
<p style="margin: 0; font-size: 13px; line-height: 1.45; color: #66564A">Plus c’est haut, moins je t’écris, mais pour des offres qui te vont mieux. Les autres restent dans Ma mission.</p>
</section>
<section style="display: flex; flex-direction: column; gap: 10px">
<h2 style="margin: 0; font-size: 16px; font-weight: 600">À quelle heure je t’écris ?</h2>
<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px">{heure("7 h", "le matin", True)}{heure("10 h", "matinée")}{heure("13 h", "midi")}{heure("18 h", "le soir")}</div>
<p style="margin: 0; display: flex; align-items: center; gap: 8px; font-size: 13px; color: #66564A">{i("bulle", 16, "#85561C")}Un message par jour au plus, sur WhatsApp.</p>
</section>
</main>
''' + bas(bouton("Continuer", "Compte.dc.html"))
    ecrire("Mission.dc.html", page("Mission", corps))
