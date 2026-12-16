"""Génère les écrans de la maquette F26 (étapes) : cd sources && python3 f26gen.py e_saisie e_lecture …
Main.dc.html est écrit à la main."""
import pathlib, sys

OUT = pathlib.Path(__file__).parent.parent  # design/maquettes/etapes/

J = "M139 133A25 25 0 0 1 189 133V171A71 71 0 0 1 47 171A25 25 0 0 1 97 171A21 21 0 0 0 139 171Z"
E = "M159.02 11.14Q164 2 168.98 11.14L177.33 26.45Q179.58 30.56 184.18 31.42L201.32 34.63Q211.55 36.55 204.4 44.11L192.42 56.78Q189.2 60.19 189.81 64.83L192.05 82.13Q193.39 92.45 183.98 87.99L168.23 80.51Q164 78.5 159.77 80.51L144.02 87.99Q134.61 92.45 135.95 82.13L138.19 64.83Q138.8 60.19 135.58 56.78L123.6 44.11Q116.45 36.55 126.68 34.63L143.82 31.42Q148.42 30.56 150.67 26.45Z"
ICONES = {
    "globe": '<circle cx="12" cy="12" r="9"></circle><path d="M3 12h18M12 3c3.2 3.6 3.2 14.4 0 18M12 3c-3.2 3.6-3.2 14.4 0 18"></path>',
    "user": '<circle cx="12" cy="8" r="4"></circle><path d="M4 21c1-4 4-6 8-6s7 2 8 6"></path>',
    "livre": '<path d="M5 4h13v15H7a2 2 0 0 0-2 2z"></path><path d="M5 21V4"></path><path d="M9 8h5"></path>',
    "bouclier": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"></path><path d="M9 12l2 2 4-4"></path>',
    "filtre": '<path d="M4 5h16l-6 7.5V19l-4 2v-8.5z"></path>',
    "bulle": '<path d="M5 19l1.3-3.6A7.5 7.5 0 1 1 9 18.2z"></path><path d="M9 11h6"></path>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7"></path>',
    "fleche": '<path d="M5 12h14M13 6l6 6-6 6"></path>',
    "retour": '<path d="M15 5l-7 7 7 7"></path>',
    "horloge": '<circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path>',
    "lien": '<path d="M14 4h6v6M20 4l-9 9"></path><path d="M18 14v5H5V6h5"></path>',
    "eclair": '<path d="M13 3L5 14h6l-1 7 8-11h-6z"></path>',
    "doc": '<path d="M7 3h7l5 5v13H7z"></path><path d="M14 3v5h5M10 13h6M10 17h6"></path>',
    "crayon": '<path d="M4 20l4-1 11-11-3-3L5 16z"></path><path d="M14 6l3 3"></path>',
    "recherche": '<circle cx="11" cy="11" r="6.5"></circle><path d="M16 16l4.5 4.5"></path>',
    "pin": '<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z"></path><circle cx="12" cy="10" r="2.3"></circle>',
    "relance": '<path d="M20 11a8 8 0 1 0-2.3 5.7"></path><path d="M20 5v6h-6"></path>',
    "idee": '<path d="M9 18h6M10 21h4"></path><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"></path>',
    "cadenas": '<rect x="5" y="11" width="14" height="10" rx="2"></rect><path d="M8 11V8a4 4 0 0 1 8 0v3"></path>',
}


def i(nom, taille=20, couleur="#F0C67E", extra=""):
    return (f'<svg width="{taille}" height="{taille}" viewBox="0 0 24 24" fill="none" stroke="{couleur}" '
            f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"{extra}>{ICONES[nom]}</svg>')


def logo(t=28, j="#E3AE55", e="#FFFFFF"):
    return f'<svg width="{t}" height="{t}" viewBox="0 0 256 256" aria-hidden="true"><path d="{J}" fill="{j}"></path><path d="{E}" fill="{e}"></path></svg>'


def aida(t=40):
    return (f'<svg width="{t}" height="{t}" viewBox="0 0 64 64" aria-hidden="true" style="flex: none; display: block; border-radius: 50%">'
            '<circle cx="32" cy="32" r="32" fill="#F0C67E"></circle><path d="M10 66c2-13 11-19.5 22-19.5S52 53 54 66z" fill="#2E1F14"></path>'
            '<path d="M26 47.5l6 7 6-7z" fill="#E3AE55"></path><rect x="27.5" y="38" width="9" height="10" rx="4" fill="#85561C"></rect>'
            '<ellipse cx="32" cy="31" rx="10.5" ry="12.5" fill="#A8732F"></ellipse>'
            '<path d="M20.5 30c-1.5-11 4.5-18.5 11.5-18.5S45 19 43.5 30c-2.5-5.5-6.5-8-11.5-8s-9 2.5-11.5 8z" fill="#2E1F14"></path>'
            '<path d="M24 14.5c5-6.5 15-6.5 19.5-.5-5.5-1.5-13-1.8-19.5.5z" fill="#E3AE55"></path><circle cx="42.5" cy="13.5" r="3.6" fill="#E3AE55"></circle>'
            '<ellipse cx="28" cy="32" rx="1.3" ry="1.6" fill="#2E1F14"></ellipse><ellipse cx="36" cy="32" rx="1.3" ry="1.6" fill="#2E1F14"></ellipse>'
            '<path d="M28.6 37.2Q32 40.2 35.4 37.2" fill="none" stroke="#2E1F14" stroke-width="1.4" stroke-linecap="round"></path></svg>')


def dit(texte, t=40):
    """Aïda parle : portrait, étiquette Agent IA, bulle."""
    return (f'<div style="display: flex; align-items: flex-start; gap: 10px">{aida(t)}'
            '<div style="display: flex; flex-direction: column; gap: 6px; min-width: 0">'
            '<span style="display: flex; align-items: center; gap: 8px; font-size: 13px"><strong style="font-weight: 600">Aïda</strong>'
            '<span style="font-size: 11px; font-weight: 600; padding: 2px 7px; border-radius: 6px; background: #E3AE55; color: #2E1F14">Agent IA</span></span>'
            f'<p style="margin: 0; background: #F3ECE4; padding: 12px 14px; border-radius: 6px 18px 18px 18px; font-size: 15px; line-height: 1.45">{texte}</p>'
            '</div></div>')


def etapes(n, retour):
    def li(k, nom):
        if k < n:
            return (f'<li style="display: flex; flex-direction: column; gap: 6px; color: #E2D3C2"><span style="height: 4px; border-radius: 2px; background: #A8732F"></span>{nom}</li>')
        if k == n:
            return (f'<li aria-current="step" style="display: flex; flex-direction: column; gap: 6px; color: #F0C67E; font-weight: 600"><span style="height: 4px; border-radius: 2px; background: #E3AE55"></span>{nom}</li>')
        return (f'<li style="display: flex; flex-direction: column; gap: 6px; color: #E2D3C2"><span style="height: 4px; border-radius: 2px; background: #47341F"></span>{nom}</li>')
    return ('<header style="flex: none; background: #2E1F14; color: #FFFFFF; padding: 14px 20px 16px; display: flex; flex-direction: column; gap: 12px">'
            '<div style="display: flex; align-items: center; gap: 8px">'
            f'<a href="{retour}" aria-label="Retour" style="flex: none; width: 36px; height: 44px; margin-left: -8px; display: flex; align-items: center; justify-content: center">{i("retour", 22, "#FFFFFF")}</a>'
            f'{logo(26)}<strong style="font-size: 16px; font-weight: 600; flex: 1">JobBip IA</strong>'
            f'<span style="font-size: 13px; color: #E2D3C2">Étape {n} sur 3</span></div>'
            '<ol aria-label="Étapes" style="list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; font-size: 12px">'
            + li(1, "Profil") + li(2, "Mission") + li(3, "Compte") + '</ol></header>')


def bouton(texte, href, fond="#2E1F14", encre="#FFFFFF", fleche=True):
    f = i("fleche", 20, encre) if fleche else ""
    return (f'<a href="{href}" style="height: 56px; border-radius: 16px; background: {fond}; color: {encre}; font-size: 16.5px; font-weight: 600; '
            f'text-decoration: none; display: flex; align-items: center; justify-content: center; gap: 10px">{texte} {f}</a>')


def bas(*contenu):
    return ('<div style="flex: none; padding: 12px 20px 20px; border-top: 1px solid #E4DCD3; background: #FFFFFF; display: flex; flex-direction: column; gap: 8px">'
            + "".join(contenu) + '</div>')


def puce(texte, choisi=False):
    if choisi:
        return (f'<span style="min-height: 42px; padding: 0 14px; border-radius: 999px; border: 1.5px solid #2E1F14; background: #2E1F14; color: #FFFFFF; '
                f'font-size: 14.5px; display: inline-flex; align-items: center; gap: 6px">{i("check", 16, "#F0C67E")}{texte}</span>')
    return (f'<span style="min-height: 42px; padding: 0 14px; border-radius: 999px; border: 1.5px solid #8C7B6C; background: #FFFFFF; color: #2E1F14; '
            f'font-size: 14.5px; display: inline-flex; align-items: center">{texte}</span>')


def champ(etiquette, valeur, icone=None, aide=None, vide=False, id_=None):
    ic = f'<span style="display: flex">{i(icone, 18, "#85561C")}</span>' if icone else ""
    couleur = "#66564A" if vide else "#2E1F14"
    a = f'<span style="font-size: 12.5px; color: #66564A">{aide}</span>' if aide else ""
    return (f'<div style="display: flex; flex-direction: column; gap: 6px"><label style="font-size: 14px; font-weight: 600">{etiquette}</label>'
            f'<span style="height: 50px; box-sizing: border-box; padding: 0 14px; border-radius: 14px; border: 1.5px solid #8C7B6C; background: #FFFFFF; '
            f'display: flex; align-items: center; gap: 10px; font-size: 15.5px; color: {couleur}">{ic}<span style="flex: 1">{valeur}</span></span>{a}</div>')


def page(titre, corps, largeur=390, hauteur=844, fond="#FFFFFF", fluide=False):
    racine = ("width: 100%; min-height: 100vh" if fluide else f"width: {largeur}px; height: {hauteur}px")
    return f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>{titre}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link href="https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
a{{color:#85561C}}a:hover{{color:#2E1F14}}
@keyframes jb-tourne{{to{{transform:rotate(360deg)}}}}
.jb-tourne{{animation:jb-tourne .9s linear infinite}}
@media (prefers-reduced-motion:reduce){{.jb-tourne{{animation:none}}}}
</style>
</helmet>
<div style="{racine}; box-sizing: border-box; display: flex; flex-direction: column; font-family: Lexend, Verdana, sans-serif; color: #2E1F14; background: {fond}">
{corps}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{largeur},"height":{hauteur}}}}}'>
class Component extends DCLogic {{
  renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
'''


def ecrire(nom, contenu):
    (OUT / nom).write_text(contenu)
    print(nom, len(contenu))


if __name__ == "__main__":
    import importlib
    for nom in sys.argv[1:]:
        module = importlib.import_module(nom)
        module.faire()
