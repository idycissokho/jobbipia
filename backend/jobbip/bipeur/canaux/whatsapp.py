"""Le bip par WhatsApp, avec l'API officielle de Meta (Cloud API)."""

import httpx

from jobbip.bipeur.messages import valeurs_whatsapp
from jobbip.config import AccesWhatsApp
from jobbip.domaine.bips import Bip
from jobbip.domaine.ports import DestinataireRefuse, EnvoiImpossible, EnvoiIncertain

API = "https://graph.facebook.com"
ATTENTE = 15.0  # secondes
# numéro injoignable, hors de la liste de test, qui a refusé ces messages ou en a trop reçu
PROPRES_A_LA_PERSONNE = {130472, 131021, 131026, 131030, 131049, 131050, 131056}


class CanalWhatsApp:
    def __init__(self, acces: AccesWhatsApp, transport: httpx.BaseTransport | None = None) -> None:
        self._acces = acces
        self._client = httpx.Client(
            base_url=f"{API}/{acces.version}",
            headers={"Authorization": f"Bearer {acces.jeton.get_secret_value()}"},
            timeout=ATTENTE,
            transport=transport,
        )

    def envoyer(self, bip: Bip) -> None:
        """Hors d'une conversation ouverte, Meta n'accepte qu'un modèle validé d'avance."""
        if not bip.destinataire.telephone:
            raise EnvoiImpossible("numéro non confirmé")
        corps: dict[str, object] = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": bip.destinataire.telephone,
            "type": "template",
            "template": {
                "name": self._acces.modele,
                "language": {"code": "fr"},
                "components": [
                    {"type": "body", "parameters": [{"type": "text", "text": v} for v in valeurs_whatsapp(bip)]},
                    {
                        "type": "button",
                        "sub_type": "url",
                        "index": "0",
                        "parameters": [{"type": "text", "text": str(bip.offre.id)}],
                    },
                ],
            },
        }
        self._poster(corps)

    def envoyer_texte(self, telephone: str, texte: str) -> None:
        """Permis sans modèle seulement en réponse à la personne, dans les 24 heures (fenêtre de service)."""
        self._poster(
            {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": telephone,
                "type": "text",
                "text": {"body": texte, "preview_url": False},  # Meta n'ouvre pas le lien de connexion
            }
        )

    def _poster(self, corps: dict[str, object]) -> None:
        try:
            reponse = self._client.post(f"/{self._acces.numero_id}/messages", json=corps)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise EnvoiImpossible(type(e).__name__) from None
        except httpx.HTTPError as e:
            raise EnvoiIncertain(type(e).__name__) from None
        if reponse.is_success:
            return
        code = _code(reponse)
        if code is None and reponse.status_code >= 500:  # panne en route, pas un refus de Meta
            raise EnvoiIncertain(f"Meta répond {reponse.status_code}")
        erreur = DestinataireRefuse if code in PROPRES_A_LA_PERSONNE else EnvoiImpossible
        raise erreur(f"Meta répond {reponse.status_code}, code {code}")


def _code(reponse: httpx.Response) -> int | None:
    """Le code d'erreur de Meta, sans son texte, qui peut citer le numéro."""
    try:
        return int(reponse.json()["error"]["code"])
    except (ValueError, KeyError, TypeError):
        return None
