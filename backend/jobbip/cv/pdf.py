"""Le texte d'un CV en PDF tapé, lu en mémoire : le fichier n'est jamais écrit sur le disque."""

import logging
from io import BytesIO

from pypdf import Configuration, PdfReader, apply_configuration

from jobbip.domaine.cv import LETTRES_MIN, PAGES_MAX, TAILLE_MAX, CVRefuse

logging.getLogger("pypdf").setLevel(logging.ERROR)  # ses avertissements décrivent le fichier, rien d'utile

# Un CV tapé de 6 pages tient en bien moins : au-delà, le fichier est piégé (bombe de décompression).
DECOMPRESSE_MAX = 4_000_000
_LIMITES = {
    "zlib_maximum_output_length": DECOMPRESSE_MAX,
    "lzw_maximum_output_length": DECOMPRESSE_MAX,
    "run_length_maximum_output_length": DECOMPRESSE_MAX,
    "brotli_maximum_output_length": DECOMPRESSE_MAX,
    "ascii85_maximum_output_length": DECOMPRESSE_MAX,
    "jbig2_maximum_output_length": DECOMPRESSE_MAX,
    "array_based_stream_maximum_output_length": DECOMPRESSE_MAX,
    "image_maximum_buffer_size": DECOMPRESSE_MAX,
    "stream_decoding_work_maximum_length": 4 * DECOMPRESSE_MAX,
    "embedded_files_maximum_count": 0,
}
_CONFIGURATION: Configuration = Configuration().with_overwrites(**_LIMITES)
TEXTE_MAX = 200_000  # caractères lus au plus : l'anonymisation n'en garde que 6 000


def texte_du_pdf(octets: bytes) -> str:
    if not octets.startswith(b"%PDF-"):
        raise CVRefuse("pas_pdf")
    if len(octets) > TAILLE_MAX:
        raise CVRefuse("trop_lourd")
    try:
        with apply_configuration(_CONFIGURATION):  # pour cette lecture seulement
            texte = _lire(PdfReader(BytesIO(octets)))
    except CVRefuse:
        raise
    except Exception as erreur:  # pypdf lève bien des erreurs différentes sur un fichier abîmé
        raise CVRefuse("illisible") from erreur
    if sum(c.isalpha() for c in texte) < LETTRES_MIN:
        raise CVRefuse("scan")
    return texte


def _lire(lecteur: PdfReader) -> str:
    if lecteur.is_encrypted:
        raise CVRefuse("illisible")
    if len(lecteur.pages) > PAGES_MAX:
        raise CVRefuse("trop_lourd")
    morceaux: list[str] = []
    for page in lecteur.pages:
        morceaux.append(page.extract_text() or "")
        if sum(map(len, morceaux)) > TEXTE_MAX:
            raise CVRefuse("illisible")
    return "\n".join(morceaux)
