"""Limite de débit en mémoire."""

from jobbip.api.limites import LimiteDebit, reseau


class Temps:
    secondes = 0.0

    def __call__(self) -> float:
        return self.secondes


def test_au_dela_du_maximum_on_attend_la_fin_de_la_fenetre() -> None:
    temps = Temps()
    limite = LimiteDebit(2, 60, temps)
    assert [limite.attente("a"), limite.attente("a")] == [0, 0]
    temps.secondes = 45.5
    assert limite.attente("a") == 15  # arrondi au-dessus
    assert limite.attente("b") == 0
    temps.secondes = 60
    assert limite.attente("a") == 0


def test_les_anciennes_adresses_sont_oubliees() -> None:
    temps = Temps()
    limite = LimiteDebit(2, 60, temps)
    for i in range(100):
        limite.attente(str(i))
    temps.secondes = 61
    limite.attente("z")
    assert limite.suivies == 1


def test_une_connexion_ipv6_compte_pour_tout_son_reseau() -> None:
    assert reseau("2001:db8:1:2::1") == reseau("2001:db8:1:2:ffff::9") != reseau("2001:db8:1:3::1")
    assert reseau("41.82.0.1") != reseau("41.82.0.2")
    assert reseau("::ffff:41.82.0.1") == reseau("41.82.0.1")
    assert reseau("testclient") == "testclient"
