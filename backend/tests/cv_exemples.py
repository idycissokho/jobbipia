"""Des CV inventés pour F29, avec la liste de ce qui ne doit jamais partir vers l'IA, et un PDF minimal."""

CV_CLASSIQUE = """Awa Diop
Commerciale terrain
Tél : +221 77 123 45 67
Email : awa.diop@exemple.sn
Adresse : Cité Keur Gorgui, Villa 12, Dakar
Née le 12/03/1998 à Thiès
linkedin.com/in/awa-diop

EXPÉRIENCES PROFESSIONNELLES
2023 - 2025 : Commerciale terrain, Exemple SARL, Dakar
Prospection, suivi de 40 clients par mois, compte rendu à Mme Ndiaye
2021 - 2023 : Vendeuse, Boutique Exemple. Awa était chargée de la caisse.

FORMATION
2021 : Bac G, Lycée Exemple

COMPÉTENCES
Excel, négociation, permis B

LANGUES
Français, wolof, anglais (notions)

RÉFÉRENCES
M. Moussa Fall, directeur, 76 987 65 43
"""

PERSONNEL_CLASSIQUE = [
    "Awa",
    "Diop",
    "77 123 45 67",
    "221",
    "awa.diop",
    "exemple.sn",
    "Keur Gorgui",
    "Villa 12",
    "12/03/1998",
    "1998",
    "linkedin",
    "Moussa",
    "Fall",
    "76 987 65 43",
    "Ndiaye",
]

CV_ETIQUETTES = """CURRICULUM VITAE
Nom : SARR
Prénom : Ibrahima
Date de naissance : 04 juin 1995
Situation matrimoniale : marié
Contact : 70 555 44 33 / ibou.sarr95@gmail.com
Adresse : Rue 10 x 15, Médina
Whatsapp : 00221 78 444 33 22

Formations et diplômes
2016 Licence en logistique, Université Exemple
Expérience
Depuis 2019 Agent de quai au port, Exemple Logistique. Ibrahima encadre 6 dockers.
Contact du chef d'équipe : chef.quai@exemple.com ou +33 6 12 34 56 78
Informatique
Word, Excel, SAP
Langues parlées
Français, wolof, pulaar
Centres d'intérêt
Football, lecture du Coran
"""

PERSONNEL_ETIQUETTES = [
    "SARR",
    "Sarr",
    "Ibrahima",
    "04 juin 1995",
    "1995",
    "marié",
    "70 555 44 33",
    "ibou",
    "gmail",
    "Rue 10",
    "Médina",
    "78 444 33 22",
    "chef.quai",
    "12 34 56 78",
    "Coran",
]

CV_SANS_SECTIONS = """Fatou Ba
Dakar, 77 000 00 00
J'ai travaillé trois ans comme caissière chez Exemple Market.
"""


def pdf(texte: str) -> bytes:
    """Un PDF tapé, une page, police Helvetica : ce que pypdf lit comme un vrai CV."""
    lignes = []
    for ligne in texte.splitlines():
        echappee = ligne.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        lignes.append(f"({echappee}) Tj T*")
    flux = ("BT /F1 10 Tf 14 TL 40 800 Td " + " ".join(lignes) + " ET").encode("cp1252")
    return _document(flux)


def pdf_sans_texte() -> bytes:
    """Un scan : une page qui ne contient qu'un dessin, aucun texte."""
    return _document(b"0 0 0 rg 40 40 500 700 re f")


def pdf_bombe() -> bytes:
    """Quelques kilo-octets qui se décompressent en 20 Mo : un fichier piégé."""
    import zlib

    return _document(zlib.compress(b" " * 20_000_000, 9), filtre=b" /Filter /FlateDecode")


def _document(flux: bytes, filtre: bytes = b"") -> bytes:
    objets = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d%s >>\nstream\n" % (len(flux), filtre) + flux + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    sortie = bytearray(b"%PDF-1.4\n")
    positions = []
    for numero, objet in enumerate(objets, 1):
        positions.append(len(sortie))
        sortie += b"%d 0 obj\n" % numero + objet + b"\nendobj\n"
    debut_xref = len(sortie)
    sortie += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objets) + 1)
    sortie += b"".join(b"%010d 00000 n \n" % p for p in positions)
    sortie += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objets) + 1, debut_xref)
    return bytes(sortie)


# Un CV sur deux colonnes : pypdf lit d'abord la colonne principale, puis celle de côté (nom, contacts).
CV_DEUX_COLONNES = """EXPÉRIENCE PROFESSIONNELLE
Comptable, Exemple Audit, 01/09/2018 – 30/06/2023
Saisie, rapprochements bancaires, ASP.NET pour les états
FORMATION
Licence en comptabilité, 2018
LANGUES
Français
Wolof
AMINATA DIOP
Dakar, 77 111 22 33
aminata.diop@gmail.com
"""

PERSONNEL_DEUX_COLONNES = ["Aminata", "Diop", "77 111 22 33", "gmail"]
