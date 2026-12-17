"""Lance l'API sur cette machine : python -m jobbip.api"""

import logging

import uvicorn

from jobbip.api.dependances import Services
from jobbip.api.main import creer_application
from jobbip.bipeur.canaux.whatsapp import CanalWhatsApp
from jobbip.bipeur.ouverture import ouvrir_bipeur
from jobbip.comptes import Comptes
from jobbip.config import ConfigurationInvalide, configuration
from jobbip.courriel import courrier_configure
from jobbip.cv.coffre import Coffre
from jobbip.cv.gemini import LecteurGemini
from jobbip.lecture_cv import CVs, LectureCV
from jobbip.metiers import Metiers
from jobbip.persistance.ouverture import (
    ouvrir_comptes,
    ouvrir_contacts,
    ouvrir_cvs,
    ouvrir_expressions_lues,
    ouvrir_passages,
    ouvrir_profils,
    ouvrir_relances,
    ouvrir_signalements,
    ouvrir_vitrine,
)
from jobbip.recherche import Recherche

PORT = 8010  # 8000 est souvent pris par un autre projet


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        config = configuration()
    except ConfigurationInvalide as e:
        logging.error("%s", e)
        return 1
    profils = ouvrir_profils()
    metiers = Metiers(ouvrir_expressions_lues())
    cv = config.cv  # sans les deux clés, le choix du CV reste caché et rien n'est gardé
    services = Services(
        comptes=Comptes(ouvrir_comptes(), courrier_configure(config), config.url_site),
        profils=profils,
        recherche=Recherche(profils, ouvrir_vitrine()),
        contacts=ouvrir_contacts(),
        signalements=ouvrir_signalements(),
        bipeur=ouvrir_bipeur(),
        passages=ouvrir_passages(),
        messagerie=CanalWhatsApp(config.whatsapp) if config.whatsapp else None,
        metiers=metiers,
        relances=ouvrir_relances(),
        lecture_cv=LectureCV(LecteurGemini(cv.gemini.get_secret_value(), cv.modele), metiers) if cv else None,
        cvs=CVs(ouvrir_cvs(), Coffre(cv.cle.get_secret_value())) if cv else None,
    )
    # sans journal d'accès : il contiendrait les adresses IP
    uvicorn.run(creer_application(config, services), host="127.0.0.1", port=PORT, access_log=False, server_header=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
