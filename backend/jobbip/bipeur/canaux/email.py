"""Le bip par mail."""

from jobbip.bipeur.messages import mail
from jobbip.domaine.bips import Bip
from jobbip.domaine.ports import Courrier


class CanalEmail:
    def __init__(self, courrier: Courrier, url_site: str) -> None:
        self._courrier = courrier
        self._url_site = url_site

    def envoyer(self, bip: Bip) -> None:
        self._courrier.envoyer(mail(bip, self._url_site))
