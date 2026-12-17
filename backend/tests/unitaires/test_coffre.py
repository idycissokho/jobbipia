"""F29 : le fichier du CV est chiffré, et lié à la personne : la ligne d'une autre ne se déchiffre pas."""

import base64
import os

import pytest

from jobbip.cv.coffre import Coffre, CoffreFerme, cle_valable

CLE = base64.urlsafe_b64encode(os.urandom(32)).decode()


def test_chiffrer_puis_dechiffrer() -> None:
    coffre = Coffre(CLE)
    chiffre = coffre.chiffrer(b"%PDF-1.4 mon cv", 7)
    assert b"mon cv" not in chiffre
    assert coffre.dechiffrer(chiffre, 7) == b"%PDF-1.4 mon cv"
    assert coffre.chiffrer(b"%PDF-1.4 mon cv", 7) != chiffre  # un nonce neuf à chaque fois


def test_le_fichier_dune_autre_personne_ne_se_dechiffre_pas() -> None:
    coffre = Coffre(CLE)
    with pytest.raises(CoffreFerme):
        coffre.dechiffrer(coffre.chiffrer(b"cv", 7), 8)


def test_une_autre_cle_ou_un_fichier_abime() -> None:
    chiffre = Coffre(CLE).chiffrer(b"cv", 7)
    with pytest.raises(CoffreFerme):
        Coffre(base64.urlsafe_b64encode(os.urandom(32)).decode()).dechiffrer(chiffre, 7)
    with pytest.raises(CoffreFerme):
        Coffre(CLE).dechiffrer(chiffre[:-1] + bytes([chiffre[-1] ^ 1]), 7)


@pytest.mark.parametrize("cle", ["trop-courte", base64.urlsafe_b64encode(os.urandom(16)).decode(), "@@@@"])
def test_une_cle_refusee(cle: str) -> None:
    assert not cle_valable(cle)
    with pytest.raises(ValueError):
        Coffre(cle)


def test_une_cle_valable() -> None:
    assert cle_valable(CLE)
