from f26gen import *
from e_tableau import OFFRES, carte, resume_flux, relance, GRILLE


def entete(milieu, droite):
    return f'''<header style="background: #2E1F14; color: #FFFFFF">
<div style="max-width: 1200px; margin: 0 auto; padding: 0 24px; min-height: 76px; display: flex; align-items: center; gap: 24px; flex-wrap: wrap">
<span style="display: flex; align-items: center; gap: 10px">{logo(30)}<strong style="font-size: 18px; font-weight: 600">JobBip IA</strong></span>
<div style="flex: 1; min-width: 280px">{milieu}</div>{droite}
</div></header>'''


def pas(n, nom, etat):
    if etat == "fait":
        rond = f'<span style="width: 26px; height: 26px; border-radius: 50%; background: #A8732F; display: flex; align-items: center; justify-content: center">{i("check", 14, "#FFFFFF")}</span>'
        couleur = "#E2D3C2"
    elif etat == "actif":
        rond = f'<span style="width: 26px; height: 26px; border-radius: 50%; background: #E3AE55; color: #2E1F14; font-size: 13px; font-weight: 600; display: flex; align-items: center; justify-content: center">{n}</span>'
        couleur = "#F0C67E"
    else:
        rond = f'<span style="width: 26px; height: 26px; border-radius: 50%; border: 1.5px solid #5A4532; box-sizing: border-box; color: #E2D3C2; font-size: 13px; display: flex; align-items: center; justify-content: center">{n}</span>'
        couleur = "#E2D3C2"
    cur = ' aria-current="step"' if etat == "actif" else ""
    return f'<li{cur} style="display: flex; align-items: center; gap: 8px; font-size: 14px; color: {couleur}; font-weight: {600 if etat == "actif" else 500}">{rond}{nom}</li>'


def faire():
    etapes_h = ('<ol aria-label="Étapes" style="list-style: none; margin: 0; padding: 0; display: flex; align-items: center; gap: 14px; flex-wrap: wrap; justify-content: center">'
                + pas(1, "Profil", "actif") + '<li aria-hidden="true" style="width: 32px; height: 2px; background: #47341F"></li>'
                + pas(2, "Mission", "") + '<li aria-hidden="true" style="width: 32px; height: 2px; background: #47341F"></li>'
                + pas(3, "Compte", "") + '</ol>')
    profil = entete(etapes_h, '<span style="font-size: 14px; color: #E2D3C2">Étape 1 sur 3</span>') + f'''
<main style="max-width: 1200px; width: 100%; box-sizing: border-box; margin: 0 auto; padding: 40px 24px 56px; display: flex; flex-wrap: wrap; gap: 32px; align-items: flex-start">
<aside style="flex: 1 1 320px; max-width: 400px; border-radius: 24px; padding: 28px; display: flex; flex-direction: column; gap: 18px; color: #FFFFFF; {GRILLE}">
<span style="position: relative; width: 88px; height: 88px">{aida(88)}<span style="position: absolute; right: 4px; bottom: 4px; width: 16px; height: 16px; border-radius: 50%; background: #F0C67E; border: 3px solid #2E1F14"></span></span>
<span style="display: flex; align-items: center; gap: 8px"><strong style="font-size: 20px; font-weight: 600">Aïda</strong><span style="font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 6px; background: #E3AE55; color: #2E1F14">Agent IA</span></span>
<p style="margin: 0; font-size: 17px; line-height: 1.5">Pour chercher à ta place, je dois connaître ton profil. Le plus rapide : donne-moi ton CV, je remplis tout.</p>
<p style="margin: 0; display: flex; gap: 10px; font-size: 14px; line-height: 1.5; color: #E2D3C2">{i("bouclier", 20, "#F0C67E", ' style="flex: none"')}Avant de le lire, je retire ton nom, ton numéro, ton mail et ton adresse. Le fichier est effacé juste après.</p>
</aside>
<section style="flex: 999 1 560px; min-width: 0; display: flex; flex-direction: column; gap: 24px">
<h1 style="margin: 0; font-size: 34px; line-height: 1.15; font-weight: 600; letter-spacing: -0.02em">Comment veux-tu commencer ?</h1>
<a href="Lecture.dc.html" style="text-decoration: none; color: #2E1F14; border: 2px dashed #8C7B6C; border-radius: 20px; padding: 28px; background: #F3ECE4; display: flex; align-items: center; gap: 20px; flex-wrap: wrap">
<span style="flex: none; width: 64px; height: 64px; border-radius: 18px; background: #2E1F14; display: flex; align-items: center; justify-content: center">{i("doc", 30)}</span>
<span style="flex: 1 1 260px; display: flex; flex-direction: column; gap: 4px"><strong style="font-size: 20px; font-weight: 600">Glisse ton CV ici</strong><span style="font-size: 15px; color: #66564A">PDF ou photo. Aïda remplit ton profil.</span></span>
<span style="height: 50px; padding: 0 22px; border-radius: 14px; background: #2E1F14; color: #FFFFFF; font-size: 15.5px; font-weight: 600; display: flex; align-items: center">Choisir un fichier</span>
</a>
<div style="display: flex; align-items: center; gap: 14px; font-size: 14px; color: #66564A"><span style="flex: 1; height: 1px; background: #E4DCD3"></span>ou remplis toi-même<span style="flex: 1; height: 1px; background: #E4DCD3"></span></div>
<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px">
{champ("Ton métier", "Écris-le avec tes mots", "recherche", "Comme « chauffeur » ou « agent de quai ».", vide=True)}
{champ("Ta ville", "Choisis ta ville", "pin", vide=True)}
<div style="display: flex; flex-direction: column; gap: 8px"><span style="font-size: 14px; font-weight: 600">Ton expérience</span><div style="display: flex; flex-wrap: wrap; gap: 8px">{puce("Je débute")}{puce("1 à 2 ans")}{puce("3 à 5 ans")}{puce("Plus de 5 ans")}</div></div>
<div style="display: flex; flex-direction: column; gap: 8px"><span style="font-size: 14px; font-weight: 600">Ton plus haut diplôme</span><div style="display: flex; flex-wrap: wrap; gap: 8px">{puce("Aucun")}{puce("BFEM")}{puce("Bac")}{puce("Bac+2")}{puce("Licence")}{puce("Master et plus")}</div></div>
</div>
<div style="display: flex; justify-content: flex-end"><a href="Mission.dc.html" style="height: 56px; padding: 0 28px; border-radius: 16px; background: #2E1F14; color: #FFFFFF; font-size: 16.5px; font-weight: 600; text-decoration: none; display: flex; align-items: center; gap: 10px">Continuer {i("fleche", 20, "#FFFFFF")}</a></div>
</section>
</main>'''
    ecrire("ProfilBureau.dc.html", page("Profil, sur ordinateur", profil, largeur=1280, hauteur=820, fond="#FFFFFF", fluide=True))

    nav = ('<nav aria-label="Menu principal" style="display: flex; gap: 6px; flex-wrap: wrap">'
           '<a href="TableauBureau.dc.html" aria-current="page" style="padding: 10px 14px; border-radius: 12px; background: #47341F; color: #F0C67E; font-size: 15px; font-weight: 600; text-decoration: none">Ma mission</a>'
           '<a href="#offres" style="padding: 10px 14px; border-radius: 12px; color: #E2D3C2; font-size: 15px; text-decoration: none">Mes offres</a>'
           '<a href="#profil" style="padding: 10px 14px; border-radius: 12px; color: #E2D3C2; font-size: 15px; text-decoration: none">Mon profil</a></nav>')
    tableau = entete(nav, f'<span style="position: relative; width: 40px; height: 40px">{aida(40)}<span style="position: absolute; right: 0; bottom: 0; width: 11px; height: 11px; border-radius: 50%; background: #F0C67E; border: 2px solid #2E1F14"></span></span>') + f'''
<main style="flex: 1; background: #F3ECE4">
<div style="max-width: 1200px; margin: 0 auto; padding: 32px 24px 56px; display: flex; flex-direction: column; gap: 24px">
<div style="display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 12px">
<div style="display: flex; flex-direction: column; gap: 6px"><h1 style="margin: 0; font-size: 32px; line-height: 1.15; font-weight: 600; letter-spacing: -0.02em">Bonjour Awa. Voici ta mission.</h1>
<p style="margin: 0; font-size: 15px; color: #66564A">Commerce et vente · Dakar · CDI, CDD · bip à 7 h · <a href="Mission.dc.html" style="font-weight: 600">Modifier</a></p></div>
</div>
<div style="display: flex; flex-wrap: wrap; gap: 24px; align-items: flex-start">
<section style="flex: 999 1 560px; min-width: 0; display: flex; flex-direction: column; gap: 14px">
<h2 style="margin: 0; font-size: 20px; font-weight: 600">Tes offres du jour</h2>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px">{carte(OFFRES[0])}{carte(OFFRES[1])}{carte(OFFRES[2])}</div>
<a href="#offres" style="align-self: flex-start; font-size: 15px; font-weight: 600">Voir toutes mes offres</a>
</section>
<aside style="flex: 1 1 320px; max-width: 400px; display: flex; flex-direction: column; gap: 14px">
{resume_flux()}
<div style="background: #FFFFFF; border-radius: 18px; padding: 16px">{relance()}</div>
</aside>
</div>
</div>
</main>'''
    ecrire("TableauBureau.dc.html", page("Ma mission, sur ordinateur", tableau, largeur=1280, hauteur=900, fond="#F3ECE4", fluide=True))
