"""Le fichier du CV chiffré (AES-256-GCM), avec la clé `CV_CLE` de `.env`.

Le numéro de la personne est lié au chiffrement : la ligne d'une autre personne, recopiée, ne se
déchiffre pas. Pour créer une clé :
    python -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
"""

import base64
import binascii
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE = 12  # octets


class CoffreFerme(Exception):
    """Mauvaise clé, fichier abîmé ou fichier d'une autre personne."""


def _octets(cle: str) -> bytes:
    try:
        octets = base64.urlsafe_b64decode(cle.encode())
    except (binascii.Error, ValueError) as erreur:
        raise ValueError("CV_CLE illisible") from erreur
    if len(octets) != 32:
        raise ValueError("CV_CLE doit faire 32 octets")
    return octets


def cle_valable(cle: str) -> bool:
    try:
        _octets(cle)
    except ValueError:
        return False
    return True


class Coffre:
    def __init__(self, cle: str) -> None:
        self._aes = AESGCM(_octets(cle))

    def chiffrer(self, octets: bytes, utilisateur: int) -> bytes:
        nonce = os.urandom(NONCE)
        return nonce + self._aes.encrypt(nonce, octets, _lien(utilisateur))

    def dechiffrer(self, chiffre: bytes, utilisateur: int) -> bytes:
        try:
            return self._aes.decrypt(chiffre[:NONCE], chiffre[NONCE:], _lien(utilisateur))
        except (InvalidTag, ValueError) as erreur:
            raise CoffreFerme from erreur


def _lien(utilisateur: int) -> bytes:
    return f"jobbip-cv:{utilisateur}".encode()
