"""Commande `python -m jobbip.collecte`."""

import argparse
import logging

from jobbip.collecte import FICHIER, SITES, collecter

if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="python -m jobbip.collecte", description="Collecte de test, en local")
    p.add_argument("--max", type=int, default=10, help="nouvelles annonces par site (10 par défaut)")
    p.add_argument("--site", choices=SITES, help="un seul site (tous par défaut)")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(len(collecter(a.max, seulement=a.site)), "annonces dans", FICHIER)
