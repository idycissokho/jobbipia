"""Le texte d'un CV en PDF tapé, lu en mémoire : le fichier n'est jamais écrit sur le disque."""

import logging
from io import BytesIO

from pypdf import PdfReader

from jobbip.domaine.cv import LETTRES_MIN, PAGES_MAX, TAILLE_MAX, CVRefuse

logging.getLogger("pypdf").setLevel(logging.ERROR)  # ses avertissements décrivent le fichier, rien d'utile


def texte_du_pdf(octets: bytes) -> str:
    if not octets.startswith(b"%PDF-"):
        raise CVRefuse("pas_pdf")
    if len(octets) > TAILLE_MAX:
        raise CVRefuse("trop_lourd")
    try:
        lecteur = PdfReader(BytesIO(octets))
        if lecteur.is_encrypted:
            raise CVRefuse("illisible")
        if len(lecteur.pages) > PAGES_MAX:
            raise CVRefuse("trop_lourd")
        texte = "\n".join(page.extract_text() or "" for page in lecteur.pages)
    except CVRefuse:
        raise
    except Exception as erreur:  # pypdf lève bien des erreurs différentes sur un fichier abîmé
        raise CVRefuse("illisible") from erreur
    if sum(c.isalpha() for c in texte) < LETTRES_MIN:
        raise CVRefuse("scan")
    return texte
