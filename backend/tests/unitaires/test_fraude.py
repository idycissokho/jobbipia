"""Annonces qui demandent de l'argent au candidat."""

import pytest

from jobbip.collecte.fraude import demande_argent


@pytest.mark.parametrize(
    "texte",
    [
        "Frais de dossier : 5 000 FCFA",
        "Les frais de formation sont de 25.000 F CFA",
        "Le candidat doit payer les frais d'inscription avant l'entretien",
        "Une caution de 10 000 FCFA est demandée",
        "Verser 15000 FCFA par Wave pour valider votre candidature",
        "Frais de visa à la charge du candidat",
        "Merci de régler les frais de traitement par Orange Money",
        "Dépôt de garantie de 20 000 F exigé",
        "Prévoir 3 000 FCFA pour les frais de dossier",
        "Frais d'adhésion obligatoires : 2000 francs",
        "Envoyez 5000 F par Orange Money au 77 000 00 00 pour réserver votre place",
        "Frais de dossier : 5000 FCFA, non remboursés",
        "Frais de dossier non remboursables : 5000 FCFA",
        "Versez 5000 FCFA par Wave sans délai",
        "Aucune expérience exigée, frais de formation de 10 000 FCFA à payer",
    ],
)
def test_argent_demande(texte: str) -> None:
    assert demande_argent(texte)


@pytest.mark.parametrize(
    "texte",
    [
        "Aucuns frais de dossier ni aucune contrepartie financière ne sont exigés pour le dépôt de votre candidature",
        "Frais de transport pris en charge pour tous les déplacements professionnels",
        "Traitement des notes de frais et des demandes de paiement",
        "Inscription gratuite",
        "L'organisation ne rembourse pas les éventuels frais de transport liés aux entretiens",
        "Salaire : 150 000 FCFA par mois",
        "Encaisser les frais d'inscription des élèves et tenir la caisse",
        "Accompagner les agriculteurs dans l'usage du paiement mobile et de WhatsApp",
        "Nous ne demandons jamais de payer des frais de dossier",
        "Formation offerte, sans frais de formation",
        "Prime de 30 000 F CFA versée par Orange Money chaque mois",
        "Gérer la caution des locataires et les loyers",
    ],
)
def test_argent_non_demande(texte: str) -> None:
    assert not demande_argent(texte)
