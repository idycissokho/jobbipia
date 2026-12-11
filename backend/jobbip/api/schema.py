"""Écrit la description de l'API pour le site : python -m jobbip.api.schema

Le site en tire ses types (`npm run types`). Un test échoue si ce fichier n'est plus à jour.
"""

import json
from pathlib import Path
from typing import cast

from pydantic import SecretStr

from jobbip.api.dependances import Services
from jobbip.api.main import creer_application
from jobbip.config import Configuration

FICHIER = Path(__file__).parents[3] / "frontend" / "openapi.json"


def schema() -> str:
    """Ni base ni `.env` : décrire les routes ne les exécute pas."""
    config = Configuration.model_construct(database_url=SecretStr(""), url_site="http://localhost")
    application = creer_application(config, cast(Services, None))
    return json.dumps(application.openapi(), ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    FICHIER.write_text(schema(), encoding="utf-8")
