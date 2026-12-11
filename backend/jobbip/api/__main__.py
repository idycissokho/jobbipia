"""Lance l'API sur cette machine : python -m jobbip.api"""

import logging

import uvicorn

from jobbip.api.main import creer_application
from jobbip.comptes import Comptes
from jobbip.config import ConfigurationInvalide, configuration
from jobbip.courriel import courrier_configure
from jobbip.persistance.ouverture import ouvrir_comptes

PORT = 8010  # 8000 est souvent pris par un autre projet


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        config = configuration()
    except ConfigurationInvalide as e:
        logging.error("%s", e)
        return 1
    comptes = Comptes(ouvrir_comptes(), courrier_configure(config), config.url_site)
    # sans journal d'accès : il contiendrait les adresses IP
    uvicorn.run(creer_application(config, comptes), host="127.0.0.1", port=PORT, access_log=False, server_header=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
