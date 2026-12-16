"""Les mots du bip, d'après l'exemple de la page d'accueil (Landing.dc.html)."""

from datetime import date
from html import escape

from jobbip.domaine.bips import Bip
from jobbip.domaine.comparaison import CONTRATS
from jobbip.domaine.comptes import Message
from jobbip.domaine.ports import EnvoiImpossible

MOIS = [  # pas de réglage de langue à installer sur le serveur
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
LONGUEUR = 200  # une valeur plus longue ferait refuser le message par Meta


def en_clair(jour: date) -> str:
    return f"{'1er' if jour.day == 1 else jour.day} {MOIS[jour.month - 1]}"


def une_ligne(texte: str) -> str:
    """Le titre vient d'un site : ni retour à la ligne, ni texte sans fin."""
    propre = " ".join(texte.split())
    return propre if len(propre) <= LONGUEUR else propre[: LONGUEUR - 1] + "…"


def date_limite(bip: Bip) -> str:
    limite = bip.offre.date_limite
    return f"Jusqu’au {en_clair(limite)}" if limite else "Date limite : non précisée"


def manques(bip: Bip) -> str:
    """Ce que l'annonce ou le profil ne dit pas est annoncé aussi : « rien » seul serait une promesse."""
    manque = ", ".join(bip.comparaison.il_manque)
    doutes = ", ".join(_dans_la_phrase(d) for d in bip.comparaison.a_verifier)
    if not doutes:
        return une_ligne(manque or "rien")
    return une_ligne(f"{manque}. À vérifier : {doutes}" if manque else f"rien, mais à vérifier : {doutes}")


def _dans_la_phrase(doute: str) -> str:
    """« Diplôme : non précisé » -> « diplôme non précisé » ; « Bac+3 demandé » ne change pas."""
    sujet, deux_points, reste = doute.partition(" : ")
    return f"{sujet.lower()} {reste}" if deux_points else doute


def valeurs_whatsapp(bip: Bip) -> list[str]:
    """Les six variables du modèle validé par Meta (docs/whatsapp.md), dans l'ordre."""
    return [
        une_ligne(bip.destinataire.prenom),
        str(bip.comparaison.score),
        une_ligne(bip.offre.titre),
        une_ligne(f"{bip.offre.entreprise}, {bip.offre.ville}"),
        date_limite(bip),
        manques(bip),
    ]


def mail(bip: Bip, url_site: str) -> Message:
    qui, o, score = bip.destinataire, bip.offre, bip.comparaison.score
    if qui.email is None:
        raise EnvoiImpossible("compte sans adresse mail")
    titre = une_ligne(o.titre)
    annonce = f"{titre} ({CONTRATS.get(o.contrat, o.contrat)}), {une_ligne(o.entreprise)}, {o.ville}."
    limite = f"Tu as jusqu’au {en_clair(o.date_limite)}." if o.date_limite else "Date limite : non précisée."
    manque = f"Il te manque : {manques(bip)}."
    voir = f"{url_site}/offres/{o.id}"
    arret = f"{url_site}/arret#cle={qui.cle_arret}"
    texte = (
        f"Bonjour {qui.prenom},\n\nJ’ai trouvé une offre qui te correspond à {score} % : {annonce} {limite}\n\n"
        f"{manque}\n\nVoir l’offre : {voir}\n\nNe plus recevoir de bips : {arret}\n"
    )
    html = HTML.format(
        prenom=escape(qui.prenom),
        score=score,
        annonce=escape(annonce),
        limite=limite,
        manque=escape(manque),
        voir=escape(voir),
        arret=escape(arret),
    )
    return Message(
        destinataire=qui.email,
        objet=f"Pour toi : {titre} à {o.ville}, {score} %",
        texte=texte,
        html=html,
        arret=f"{url_site}/api/arret/{qui.cle_arret}",
    )


HTML = """<!doctype html><html lang="fr"><body style="margin:0;background:#FFFFFF">
<div style="max-width:600px;margin:0 auto;font:18px/1.5 Lexend,Verdana,sans-serif;color:#2E1F14">
<p style="margin:0;background:#2E1F14;color:#FFFFFF;padding:24px;font-weight:600">JobBip IA</p>
<div style="padding:24px">
<p style="margin:0 0 18px">Bonjour {prenom},</p>
<p style="margin:0 0 18px">J’ai trouvé une offre qui te correspond à <strong>{score} %</strong> : {annonce} {limite}</p>
<p style="margin:0 0 18px">{manque}</p>
<p style="margin:0 0 32px"><a href="{voir}" style="display:inline-block;padding:14px 28px;border-radius:16px;
background:#2E1F14;color:#FFFFFF;font-weight:600;text-decoration:none">Voir l’offre</a></p>
<p style="margin:0;font-size:14px"><a href="{arret}" style="color:#85561C">Ne plus recevoir de bips</a></p>
</div></div></body></html>"""
