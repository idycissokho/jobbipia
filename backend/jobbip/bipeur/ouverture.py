"""Assemble le bipeur avec la vraie base et les vrais canaux."""

import logging

from jobbip.bipeur.canaux.email import CanalEmail
from jobbip.bipeur.canaux.whatsapp import CanalWhatsApp
from jobbip.bipeur.service import Bipeur
from jobbip.config import ConfigurationInvalide, configuration
from jobbip.courriel import courrier_configure
from jobbip.domaine.contacts import Canal
from jobbip.domaine.ports import CanalBip, DepotIndisponible
from jobbip.persistance.ouverture import ouvrir_envois, ouvrir_profils, ouvrir_vitrine
from jobbip.recherche import Recherche

journal = logging.getLogger(__name__)


def ouvrir_bipeur() -> Bipeur:
    try:
        config = configuration()
    except ConfigurationInvalide as e:
        raise DepotIndisponible(str(e)) from None
    canaux: dict[Canal, CanalBip] = {"email": CanalEmail(courrier_configure(config), config.url_site)}
    if config.whatsapp:
        canaux["whatsapp"] = CanalWhatsApp(config.whatsapp)
    else:
        journal.warning("WhatsApp n'est pas configuré (docs/whatsapp.md) : les bips partent par mail")
    return Bipeur(ouvrir_envois(), Recherche(ouvrir_profils(), ouvrir_vitrine()), canaux)
