"""Annonces qui demandent de l'argent au candidat : un vrai recruteur ne le fait pas."""

import re

from jobbip.matching import norm, phrases

# Montants et frais demandés pour postuler ou être formé
FRAIS = (
    r"(?:frais (?:de |d')(?:dossier|formation|inscription|candidature|visa|traitement|entretien|recrutement|adhesion)"
    r"|caution|depot de garantie)"
)
MONTANT = r"\b\d[\d ]*(?:f|fcfa|cfa|francs)\b"
EXIGENCE = r"\b(?:payer|verser|regler|prevoir|exigee?s?|demandee?s?|obligatoires?|a la charge)\b"
DEMANDE = re.compile(
    rf"\b{FRAIS}\b.*(?:{MONTANT}|{EXIGENCE})|(?:{MONTANT}|{EXIGENCE}).*\b{FRAIS}\b"
    rf"|\b(?:versez|verser|envoyez|envoyer|payez|payer)\b.*{MONTANT}.*\b(?:wave|orange money|candidature|place)\b"
)
# La phrase rassure le candidat, ou décrit le travail (tenir une caisse, gérer des loyers)
NEUTRE = re.compile(
    rf"\b(?:aucune?s?|sans|pas de) {FRAIS}\b"
    r"|\b(?:jamais|ne rembourse|pris en charge|encaisser|collecter|recouvrer|gerer|gestion"
    r"|clients?|eleves|locataires)\b"
)


def demande_argent(texte: str) -> bool:
    """Vrai si une phrase de l'annonce réclame de l'argent au candidat."""
    return any(DEMANDE.search(t) and not NEUTRE.search(t) for t in map(norm, phrases(texte)))
