"""Le site connaît l'API actuelle."""

import json

from jobbip.api.schema import FICHIER, schema


def test_la_description_de_l_api_est_a_jour() -> None:
    assert FICHIER.read_text(encoding="utf-8") == schema(), (
        "à refaire : python -m jobbip.api.schema, puis npm run types"
    )


def test_les_erreurs_decrites_sont_celles_de_l_api() -> None:
    inscription = json.loads(schema())["paths"]["/inscription"]["post"]["responses"]
    assert inscription["422"]["content"]["application/json"]["schema"]["$ref"].endswith("/ErreursSortie")
    assert inscription["default"]["content"]["application/json"]["schema"]["$ref"].endswith("/MessageSortie")
