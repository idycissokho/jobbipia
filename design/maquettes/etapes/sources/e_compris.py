from f26gen import *


def ligne(etiquette, valeur, manque=False, premier=False):
    bord = "" if premier else "border-top: 1px solid #E4DCD3; "
    if manque:
        v = f'<span style="font-size: 15px; color: #A33B22; font-weight: 500">{valeur}</span>'
        action = '<a href="#ville" style="font-size: 14px; font-weight: 600">Choisir</a>'
    else:
        v = f'<span style="font-size: 15px">{valeur}</span>'
        action = f'<a href="#modifier" aria-label="Modifier : {etiquette}" style="flex: none; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center">{i("crayon", 18, "#85561C")}</a>'
    return (f'<li style="{bord}padding: 8px 4px 8px 14px; display: flex; align-items: center; gap: 10px">'
            f'<span style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px"><span style="font-size: 12.5px; color: #66564A">{etiquette}</span>{v}</span>{action}</li>')


def faire():
    corps = etapes(1, "Lecture.dc.html") + f'''
<main style="flex: 1; min-height: 0; padding: 20px; display: flex; flex-direction: column; gap: 16px">
{dit("Voici ce que j’ai compris. Corrige si je me trompe : rien n’est gardé sans ton accord.", 36)}
<h1 style="margin: 0; font-size: 22px; line-height: 1.25; font-weight: 600">Ton profil</h1>
<ul style="list-style: none; margin: 0; padding: 0; border: 1.5px solid #E4DCD3; border-radius: 16px">
{ligne("Métier", "Commerce et vente · « Commercial terrain »", premier=True)}
{ligne("Expérience", "2 ans")}
{ligne("Diplôme", "Bac")}
{ligne("Compétences", "Prospection, suivi des clients, Excel")}
{ligne("Langues", "Français, wolof")}
{ligne("Ville", "Pas dans ton CV : choisis-la", manque=True)}
</ul>
<section style="background: #FBEFD9; border-radius: 16px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
<h2 style="margin: 0; display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 600">{i("idee", 18, "#85561C")}2 conseils pour ton CV</h2>
<ul style="margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 6px; font-size: 14px; line-height: 1.45">
<li>Donne un résultat en chiffres, comme « 40 clients suivis par mois ».</li>
<li>Ton niveau d’anglais n’est pas écrit. Beaucoup d’offres le demandent.</li>
</ul>
</section>
</main>
''' + bas(bouton("C’est bon, continuer", "Mission.dc.html"))
    ecrire("Compris.dc.html", page("Voici ce qu'Aïda a compris", corps, hauteur=980))
