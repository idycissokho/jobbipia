"""Profils dans PostgreSQL."""

from sqlalchemy import Engine, delete, select, update

from jobbip.domaine.comptes import Compte, Criteres
from jobbip.persistance.contacts import PROFILS, UTILISATEURS
from jobbip.persistance.depots import pannes_traduites


class DepotProfilsSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def lire(self, utilisateur: int) -> Compte | None:
        u, p = UTILISATEURS.c, PROFILS.c
        requete = (
            select(
                u.email, u.prenom, p.metiers, p.ville, p.partout, p.contrats, p.annees, p.diplome, p.seuil, p.heure_bip
            )
            .join_from(UTILISATEURS, PROFILS, p.utilisateur_id == u.id)
            .where(u.id == utilisateur)
        )
        with pannes_traduites(), self._moteur.connect() as connexion:
            ligne = connexion.execute(requete).first()
        if ligne is None:
            return None
        criteres = Criteres(
            prenom=ligne.prenom,
            metiers=tuple(ligne.metiers),
            ville=None if ligne.partout else ligne.ville,
            contrats=tuple(ligne.contrats),
            annees=ligne.annees,
            diplome=ligne.diplome,
            seuil=ligne.seuil,
            heure_bip=ligne.heure_bip,
        )
        return Compte(ligne.email, criteres)

    def modifier(self, utilisateur: int, criteres: Criteres) -> None:
        profil = {
            "metiers": list(criteres.metiers),
            "ville": criteres.ville,
            "partout": criteres.ville is None,
            "contrats": list(criteres.contrats),
            "annees": criteres.annees,
            "diplome": criteres.diplome,
            "seuil": criteres.seuil,
            "heure_bip": criteres.heure_bip,
        }
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(
                update(UTILISATEURS).where(UTILISATEURS.c.id == utilisateur).values(prenom=criteres.prenom)
            )
            connexion.execute(update(PROFILS).where(PROFILS.c.utilisateur_id == utilisateur).values(profil))

    def supprimer(self, utilisateur: int) -> None:
        """Les autres tables suivent par `ON DELETE CASCADE`."""
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(delete(UTILISATEURS).where(UTILISATEURS.c.id == utilisateur))
