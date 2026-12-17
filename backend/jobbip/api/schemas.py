"""Ce que l'API accepte. Les messages d'erreur sont ceux de la maquette (Landing.dc.html)."""

from collections.abc import Iterable
from datetime import date, datetime
from typing import Annotated, Any, Literal, Self
from urllib.parse import quote

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    GetCoreSchemaHandler,
    StringConstraints,
    ValidationInfo,
    field_validator,
)
from pydantic_core import CoreSchema, core_schema

from jobbip.domaine.comptes import CONTRATS, DIPLOMES, Compte, Criteres, Inscription, Mission, contrats_au_depart
from jobbip.domaine.contacts import Canal, Reglages, numero_senegalais
from jobbip.domaine.metiers import LONGUEUR_MAX, Reconnaissance
from jobbip.domaine.passages import BilanSite, Passage
from jobbip.domaine.villes import VILLES
from jobbip.lecture_cv import LectureFaite
from jobbip.ma_mission import Tableau
from jobbip.matching import METIERS
from jobbip.recherche import OffreTrouvee, Page

MESSAGES = {
    "prenom": "Écris ton prénom.",
    "metier": "Choisis un métier dans la liste.",
    "email": "Écris une adresse complète, comme awa@exemple.sn.",
    "telephone": "Écris un numéro à 9 chiffres, comme 77 000 00 00.",
    "consentement": "Coche cette case pour continuer.",
    "accord": "Donne ton accord pour continuer.",
    "contrats": "Choisis au moins un contrat.",
    "heure_bip": "Choisis une heure : 7 h, 10 h, 13 h ou 18 h.",
    "texte": "Écris ton métier en quelques mots.",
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
Contrat = Annotated[str, Parmi(CONTRATS)]
Prenom = Annotated[str, StringConstraints(max_length=40, pattern=PRENOM)]
Annees = Annotated[int, Field(ge=0, le=60)]
Contrats = Annotated[list[Contrat], Field(min_length=1, max_length=20)]
Seuil = Annotated[int, Field(ge=70, le=100, description="Score à partir duquel on te bipe")]
HeureBip = Annotated[Literal[7, 10, 13, 18], Field(description="Heure de Dakar du bip du jour")]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class Entree(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AvecCanal(Entree):
    """WhatsApp demande un numéro ; sans lui, le choix n'a pas de sens."""

    canal: Canal = Field(default="email", examples=["whatsapp"])
    telephone: Annotated[str, Field(max_length=30)] | None = Field(
        default=None, validate_default=True, examples=["77 000 00 00"], description="Mobile du Sénégal"
    )

    @field_validator("telephone")
    @classmethod
    def _numero(cls, valeur: str | None, info: ValidationInfo) -> str | None:
        if not valeur:
            if info.data.get("canal") == "whatsapp":
                raise ValueError("numéro attendu")
            return None
        numero = numero_senegalais(valeur)
        if numero is None:
            raise ValueError("numéro refusé")
        return numero


class InscriptionEntree(AvecCanal):
    prenom: Prenom = Field(examples=["Awa"])
    metier: Metier = Field(examples=["comptabilite"])
    email: Email = Field(examples=["awa@exemple.sn"])
    annees_experience: Annees = Field(examples=[3])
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
            canal=self.canal,
            telephone=self.telephone,
        )


class MissionEntree(Entree):
    """Les trois étapes d'un coup : rien n'est enregistré avant cet accord (ADR 0006, 0007). Pas d'adresse mail."""

    prenom: Prenom = Field(examples=["Awa"])
    metier: Metier = Field(examples=["comptabilite"])
    ville: Ville | None = Field(default=None, examples=["Dakar"], description="Vide : tout le Sénégal")
    annees_experience: Annees = Field(examples=[3])
    diplome: Diplome | None = Field(examples=["bac+3"])
    contrats: Contrats = Field(examples=[["cdi", "cdd"]])
    seuil: Seuil = Field(examples=[70])
    heure_bip: HeureBip = Field(examples=[7])
    telephone: Annotated[str, Field(max_length=30)] = Field(examples=["77 000 00 00"], description="Mobile du Sénégal")
    accord: Literal[True] = Field(description="La personne accepte qu'on garde ces réponses et son numéro")

    @field_validator("telephone")
    @classmethod
    def _numero(cls, valeur: str) -> str:
        numero = numero_senegalais(valeur)
        if numero is None:
            raise ValueError("numéro refusé")
        return numero

    def mission(self, maintenant: datetime) -> Mission:
        return Mission(
            prenom=self.prenom,
            telephone=self.telephone,
            metiers=(self.metier,),
            ville=self.ville,
            annees=self.annees_experience,
            diplome=DIPLOMES[self.diplome] if self.diplome else None,
            contrats=tuple(dict.fromkeys(self.contrats)),
            seuil=self.seuil,
            heure_bip=self.heure_bip,
            consentement_le=maintenant,
        )


class LienEntree(Entree):
    email: Email = Field(examples=["awa@exemple.sn"])


class ConnexionEntree(Entree):
    jeton: str = Field(min_length=1, max_length=100, description="Dans le lien reçu par mail, après « jeton= »")


class MessageSortie(BaseModel):
    message: str


class ErreursSortie(BaseModel):
    """Un message par champ refusé."""

    erreurs: dict[str, str]


NIVEAUX = {niveau: nom for nom, niveau in DIPLOMES.items()}


class ProfilEntree(Entree):
    """Tous les champs sont attendus ; `null` pour une ville ou un diplôme non précisé."""

    prenom: Prenom = Field(examples=["Awa"])
    metier: Metier = Field(examples=["comptabilite"])
    ville: Ville | None = Field(examples=["Dakar"], description="null : tout le Sénégal")
    contrats: Contrats = Field(examples=[["cdi", "cdd"]])
    annees_experience: Annees = Field(examples=[3])
    diplome: Diplome | None = Field(examples=["bac+3"])
    seuil: Seuil = Field(examples=[70])
    heure_bip: HeureBip = Field(examples=[7])

    def criteres(self) -> Criteres:
        return Criteres(
            prenom=self.prenom,
            metiers=(self.metier,),
            ville=self.ville,
            contrats=tuple(dict.fromkeys(self.contrats)),
            annees=self.annees_experience,
            diplome=DIPLOMES[self.diplome] if self.diplome else None,
            seuil=self.seuil,
            heure_bip=self.heure_bip,
        )


class ProfilSortie(BaseModel):
    prenom: str
    email: str | None = Field(description="null : compte créé avec le seul numéro WhatsApp")
    metier: str
    ville: str | None
    contrats: list[str]
    annees_experience: int
    diplome: str | None
    seuil: int
    heure_bip: int
    cv: bool = Field(default=False, description="Vrai si son CV est gardé (chiffré) : le télécharger ou le supprimer")

    @classmethod
    def depuis(cls, compte: Compte, cv: bool = False) -> Self:
        c = compte.criteres
        return cls(
            cv=cv,
            prenom=c.prenom,
            email=compte.email,
            metier=c.metiers[0],
            ville=c.ville,
            contrats=list(c.contrats),
            annees_experience=c.annees,
            diplome=None if c.diplome is None else NIVEAUX[c.diplome],
            seuil=c.seuil,
            heure_bip=c.heure_bip,
        )


class ReglagesEntree(AvecCanal):
    actifs: bool = Field(default=True, description="Faux : ne plus recevoir de bips")


class EnvoiEntree(Entree):
    canal: Canal


class ReglagesSortie(BaseModel):
    canal: Canal
    telephone: str | None
    telephone_confirme: bool
    actifs: bool
    lien_confirmation: str | None = Field(
        description="Ouvre WhatsApp avec le message qui confirme le numéro ; null s'il n'y a rien à confirmer"
    )

    @classmethod
    def depuis(cls, r: Reglages, notre_numero: str | None) -> Self:
        a_confirmer = r.canal == "whatsapp" and r.telephone and not r.telephone_confirme
        return cls(
            canal=r.canal,
            telephone=r.telephone,
            telephone_confirme=r.telephone_confirme,
            actifs=r.actifs,
            lien_confirmation=f"https://wa.me/{notre_numero}?text={quote(f'JobBip {r.code}')}"
            if a_confirmer and notre_numero
            else None,
        )


class RechercheEntree(Entree):
    """Ce qu'Aïda demande avant toute inscription. Ni prénom ni contact : ils ne servent pas au calcul."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    metier: Metier = Field(examples=["comptabilite"])
    ville: Ville | None = Field(examples=["Dakar"], description="null : tout le Sénégal")
    annees_experience: Annees = Field(examples=[3])

    def criteres(self) -> Criteres:
        """Les contrats d'un nouveau compte, et un diplôme non précisé : il reste « à vérifier »."""
        return Criteres(
            prenom="",
            metiers=(self.metier,),
            ville=self.ville,
            contrats=contrats_au_depart(self.annees_experience),
            annees=self.annees_experience,
            diplome=None,
            seuil=70,
        )


class FiltresOffres(Entree):
    contrat: Contrat | None = None
    score_min: int = Field(default=0, ge=0, le=100)
    debut: int = Field(default=0, ge=0, le=10_000, description="Nombre d'offres à passer")
    nombre: int = Field(default=20, ge=1, le=50)


class OffreSortie(BaseModel):
    id: int
    titre: str
    entreprise: str
    ville: str
    contrat: str
    date_limite: date | None = Field(description="null : non précisée dans l'annonce")
    jours_restants: int | None
    site: str
    lien: str = Field(description="L'annonce d'origine")
    score: int | None = Field(description="null : hors de tes critères")
    tu_as: list[str]
    il_manque: list[str] = Field(description="Demandé par l'annonce")
    a_verifier: list[str] = Field(description="Non précisé dans l'annonce ou dans ton profil")
    nouvelle: bool = Field(description="Lue aujourd'hui")

    @classmethod
    def depuis(cls, trouvee: OffreTrouvee, aujourd_hui: date) -> Self:
        o, c = trouvee.offre, trouvee.comparaison
        return cls(
            id=o.id,
            titre=o.titre,
            entreprise=o.entreprise,
            ville=o.ville,
            contrat=o.contrat,
            date_limite=o.date_limite,
            jours_restants=(o.date_limite - aujourd_hui).days if o.date_limite else None,
            site=o.source,
            lien=o.lien,
            score=c.score if c else None,
            tu_as=list(c.tu_as) if c else [],
            il_manque=list(c.il_manque) if c else [],
            a_verifier=list(c.a_verifier) if c else [],
            nouvelle=o.vue_le == aujourd_hui,
        )


class OffresSortie(BaseModel):
    total: int
    offres: list[OffreSortie]

    @classmethod
    def depuis(cls, page: Page) -> Self:
        return cls(total=page.total, offres=[OffreSortie.depuis(x, page.jour) for x in page.offres])


class SiteSortie(BaseModel):
    site: str
    lues: int = Field(description="Annonces de ce site gardées dans le JSON")
    nouvelles: int = Field(description="Lues pendant ce passage ; 0 sans collecte")
    pretes: int = Field(description="Gardées : elles vont en base")
    doublons: int
    expirees: int
    ecartees: int = Field(description="Fausses ou incomplètes")
    en_panne: bool

    @classmethod
    def depuis(cls, bilan: BilanSite) -> Self:
        return cls(
            site=bilan.site,
            lues=bilan.lues,
            nouvelles=bilan.nouvelles,
            pretes=bilan.pretes,
            doublons=bilan.doublons,
            expirees=bilan.expirees,
            ecartees=bilan.ecartees,
            en_panne=bilan.en_panne,
        )


class RaisonSortie(BaseModel):
    raison: str
    nombre: int


class ActiviteSortie(BaseModel):
    """Le dernier passage de la chaîne : des chiffres sur les annonces, rien sur les personnes."""

    debut: datetime
    fin: datetime
    avec_collecte: bool = Field(description="Faux : les annonces déjà lues ont été recontrôlées, aucun site contacté")
    sites: list[SiteSortie]
    raisons: list[RaisonSortie] = Field(description="Annonces écartées par raison, la plus fréquente d'abord")

    @classmethod
    def depuis(cls, passage: Passage) -> Self:
        return cls(
            debut=passage.debut,
            fin=passage.fin,
            avec_collecte=passage.avec_collecte,
            sites=[SiteSortie.depuis(s) for s in passage.sites],
            raisons=[RaisonSortie(raison=r, nombre=n) for r, n in passage.raisons],
        )


class MetierEntree(Entree):
    """Le métier écrit avec ses mots. Dans le corps, jamais dans l'adresse : il ne doit pas finir dans un journal."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)

    texte: str = Field(max_length=LONGUEUR_MAX, examples=["agent de quai"])


class PropositionSortie(BaseModel):
    expression: str = Field(description="Comme dans le dictionnaire : minuscules, sans accent")
    metier: str


class ReconnaissanceSortie(BaseModel):
    metier: str | None = Field(description="null : pas reconnu avec certitude, choisir parmi les propositions")
    propositions: list[PropositionSortie] = Field(description="5 au plus, la plus proche d'abord")

    @classmethod
    def depuis(cls, r: Reconnaissance) -> Self:
        return cls(
            metier=r.metier,
            propositions=[PropositionSortie(expression=p.expression, metier=p.metier) for p in r.propositions],
        )


class TableauSortie(BaseModel):
    """Ma mission : la mission en bref, les meilleures offres du jour, et si Aïda peut être relancée."""

    prenom: str
    metier: str
    ville: str | None = Field(description="null : tout le Sénégal")
    contrats: list[str]
    seuil: int
    heure_bip: int
    pour_toi: int = Field(description="Offres au-dessus de ton seuil")
    nouvelles: int = Field(description="Offres pour toi lues aujourd'hui")
    relance_possible: bool = Field(description="Faux : déjà relancée aujourd'hui")
    offres: list[OffreSortie] = Field(description="Les 3 meilleures, dans tes critères")

    @classmethod
    def depuis(cls, t: Tableau) -> Self:
        c = t.criteres
        return cls(
            prenom=c.prenom,
            metier=c.metiers[0],
            ville=c.ville,
            contrats=list(c.contrats),
            seuil=c.seuil,
            heure_bip=c.heure_bip,
            pour_toi=t.pour_toi,
            nouvelles=t.nouvelles,
            relance_possible=t.relance_possible,
            offres=[OffreSortie.depuis(o, t.jour) for o in t.offres],
        )


class LectureDisponibleSortie(BaseModel):
    disponible: bool = Field(description="Faux : Gemini ou la clé des fichiers manque ; remplir à la main")


class LectureSortie(BaseModel):
    """Ce qu'Aïda a compris du CV : rien n'est gardé, la personne corrige avant de continuer."""

    envoye: str = Field(description="Le texte exact parti vers l'IA, déjà anonymisé")
    metier_texte: str = Field(description="Le métier avec les mots du CV")
    metier: str | None = Field(description="Reconnu par le dictionnaire ; null : choisir parmi les propositions")
    propositions: list[PropositionSortie]
    annees_experience: int
    diplome: str | None = Field(description="null : le CV ne le dit pas")
    competences: list[str]
    langues: list[str]
    conseils: list[str] = Field(description="3 au plus")

    @classmethod
    def depuis(cls, lu: LectureFaite) -> Self:
        p, r = lu.profil, lu.reconnaissance
        return cls(
            envoye=lu.envoye,
            metier_texte=p.metier,
            metier=r.metier,
            propositions=[PropositionSortie(expression=x.expression, metier=x.metier) for x in r.propositions],
            annees_experience=p.annees,
            diplome=p.diplome,
            competences=list(p.competences),
            langues=list(p.langues),
            conseils=list(p.conseils),
        )
