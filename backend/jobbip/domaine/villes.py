"""Villes du Sénégal proposées au choix et reconnues dans les annonces."""

from jobbip.matching import norm

NOMS = [
    "Dakar",
    "Thiès",
    "Saint-Louis",
    "Ziguinchor",
    "Kaolack",
    "Mbour",
    "Rufisque",
    "Diamniadio",
    "Touba",
    "Diourbel",
    "Louga",
    "Fatick",
    "Kolda",
    "Matam",
    "Tambacounda",
    "Kédougou",
    "Sédhiou",
    "Kaffrine",
    "Pikine",
    "Guédiawaye",
    "Saly",
    "Richard-Toll",
    "Tivaouane",
    "Podor",
    "Bakel",
]
VILLES = {norm(v): v for v in NOMS}
