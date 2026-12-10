"""Garde-fou : aucune clé ni aucun fichier sensible dans les fichiers suivis par git."""

import re
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).parents[3]
SECRETS = re.compile(
    r"gsk_[A-Za-z0-9]{20,}"  # Groq
    r"|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}"  # GitHub
    r"|AKIA[A-Z0-9]{16}"  # AWS
    r"|xkeysib-[a-f0-9]{30,}|\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{16,}"  # Brevo, Resend
    r"|eyJ[\w-]{15,}\.eyJ[\w-]{15,}\.[\w-]{15,}"  # JWT (Supabase)
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
INTERDITS = re.compile(r"(^|/)\.env(?!\.example$)(\.|$)|^backend/donnees/|\.(db|pem|key)$")


def fichiers_suivis() -> list[str]:
    sortie = subprocess.run(
        ["git", "ls-files", "-z"],  # noqa: S607
        cwd=RACINE,
        capture_output=True,
        check=True,
        text=True,
    ).stdout
    return [f for f in sortie.split("\0") if f]


def test_aucun_secret_dans_les_fichiers_suivis() -> None:
    # .env.example est contrôlé par la CI : en local, les fichiers .env* ne sont pas lus
    chemins = [f for f in fichiers_suivis() if not Path(f).name.startswith(".env")]
    assert chemins
    trouves = [
        f for f in chemins if (RACINE / f).is_file() and SECRETS.search((RACINE / f).read_text("utf-8", "ignore"))
    ]
    assert trouves == []


def test_aucun_fichier_sensible_suivi() -> None:
    assert [f for f in fichiers_suivis() if INTERDITS.search(f)] == []


# clés fabriquées ici par morceaux, pour que ce fichier ne se signale pas lui-même
@pytest.mark.parametrize(
    "cle", ["gsk_" + "a1" * 15, "ghp_" + "b2" * 18, "AKIA" + "Z9" * 8, "-----BEGIN " + "PRIVATE KEY-----"]
)
def test_le_controle_reconnait_une_fausse_cle(cle: str) -> None:
    assert SECRETS.search(f"CLE = '{cle}'")


@pytest.mark.parametrize(
    ("chemin", "interdit"),
    [
        (".env", True),
        ("backend/.env.local", True),
        ("backend/donnees/offres.csv", True),
        (".env.example", False),
        ("README.md", False),
    ],
)
def test_le_controle_reconnait_un_fichier_sensible(chemin: str, interdit: bool) -> None:
    assert bool(INTERDITS.search(chemin)) is interdit
