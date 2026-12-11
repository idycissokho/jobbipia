"""Limite de débit en mémoire : suffit tant que l'API tourne dans un seul processus."""

import ipaddress
import math
import time
from collections.abc import Callable
from threading import Lock


def reseau(adresse: str) -> str:
    """Une connexion IPv6 dispose de tout un réseau /64 : il compte pour une seule adresse."""
    try:
        ip = ipaddress.ip_address(adresse)
    except ValueError:
        return adresse
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ipaddress.ip_network((ip, 64), strict=False))
    return str(ip)


class LimiteDebit:
    """`maximum` demandes par fenêtre et par clé. Les clés ne sont gardées que le temps de la fenêtre."""

    def __init__(self, maximum: int, fenetre: float, horloge: Callable[[], float] = time.monotonic) -> None:
        self._maximum = maximum
        self._fenetre = fenetre
        self._horloge = horloge
        self._debut = horloge()
        self._compteurs: dict[str, int] = {}
        self._verrou = Lock()

    def attente(self, cle: str) -> int:
        """Compte une demande : 0 si elle passe, sinon les secondes à attendre."""
        with self._verrou:
            maintenant = self._horloge()
            if maintenant - self._debut >= self._fenetre:
                self._debut = maintenant
                self._compteurs.clear()
            faites = self._compteurs.get(cle, 0)
            if faites >= self._maximum:
                return max(1, math.ceil(self._debut + self._fenetre - maintenant))
            self._compteurs[cle] = faites + 1
            return 0

    @property
    def suivies(self) -> int:
        return len(self._compteurs)
