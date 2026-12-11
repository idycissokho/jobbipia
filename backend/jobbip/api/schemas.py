"""Ce que l'API accepte. Les messages d'erreur sont ceux de la maquette (Landing.dc.html)."""

from collections.abc import Iterable
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, GetCoreSchemaHandler, StringConstraints
from pydantic_core import CoreSchema, core_schema

from jobbip.domaine.comptes import DIPLOMES, Inscription
from jobbip.domaine.villes import VILLES
from jobbip.matching import METIERS

MESSAGES = {
    "prenom": "Écris ton prénom.",
    "metier": "Choisis un métier dans la liste.",
    "email": "Écris une adresse complète, comme awa@exemple.sn.",
    "consentement": "Coche cette case pour continuer.",
}
MESSAGE_PAR_DEFAUT = "Valeur refusée."
# Lettres, espaces, tirets et apostrophes : le prénom est recopié dans un mail, il ne doit pas y glisser un lien.
PRENOM = r"^\p{L}[\p{L}\p{M}'’ \-]*$"


class Parmi:
    """Une valeur de la liste, et la liste elle-même dans la documentation."""

    def __init__(self, choix: Iterable[str]) -> None:
        self._choix = list(choix)

    def __get_pydantic_core_schema__(self, source: Any, suite: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.literal_schema(self._choix)


Metier = Annotated[str, Parmi(sorted(METIERS))]
Ville = Annotated[str, Parmi(sorted(VILLES.values()))]
Diplome = Annotated[str, Parmi(DIPLOMES)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class Entree(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class InscriptionEntree(Entree):
    prenom: Annotated[str, StringConstraints(max_length=40, pattern=PRENOM)] = Field(examples=["Awa"])
    metier: Metier = Field(examples=["comptabilite"])
    email: Email = Field(examples=["awa@exemple.sn"])
    annees_experience: int = Field(ge=0, le=60, examples=[3])
    diplome: Diplome | None = Field(default=None, examples=["bac+3"])
    ville: Ville | None = Field(default=None, examples=["Dakar"], description="Vide : tout le Sénégal")
    consentement: Literal[True]

    def inscription(self, maintenant: datetime) -> Inscription:
        return Inscription(
            prenom=self.prenom,
            email=self.email,
            metiers=(self.metier,),
            ville=self.ville,
            annees=self.annees_experience,
            diplome=DIPLOMES[self.diplome] if self.diplome else None,
            consentement_le=maintenant,
        )


class LienEntree(Entree):
    email: Email = Field(examples=["awa@exemple.sn"])


class ConnexionEntree(Entree):
    jeton: str = Field(min_length=1, max_length=100, description="Dans le lien reçu par mail, après « jeton= »")


class MessageSortie(BaseModel):
    message: str
