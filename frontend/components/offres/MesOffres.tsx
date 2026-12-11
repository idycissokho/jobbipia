"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { api, ErreurApi, type Offre, type Offres } from "@/lib/api";
import { nomContrat } from "@/lib/choix";
import { garderLesOffres, offresGardees } from "@/lib/session";
import { combien, reste } from "@/lib/textes";

import communs from "../commun.module.css";
import { EnTete } from "../EnTete";
import { MenuBas } from "../MenuBas";
import { useErreurs } from "../useErreurs";
import { Detail } from "./Detail";
import styles from "./offres.module.css";

const FILTRES = [
  ["", "Toutes"],
  ["stage", "Stage"],
  ["cdd", "CDD"],
  ["cdi", "CDI"],
] as const;
const PAGE = 50;
const SEUIL = 70;

/** La liste et le détail : côte à côte sur grand écran, l'un après l'autre sur téléphone. */
export function MesOffres() {
  const { id } = useParams<{ id?: string }>();
  const { erreurs, attraper } = useErreurs();
  const [filtre, setFiltre] = useState<(typeof FILTRES)[number][0]>("");
  const [liste, setListe] = useState<Offres>();
  const [horsLigne, setHorsLigne] = useState(false);
  const [ouverte, setOuverte] = useState<Offre | { message: string }>();

  useEffect(() => {
    let actif = true; // un filtre choisi entre-temps rend cette réponse inutile
    const charger = async () => {
      try {
        const recues = await api.offres({ contrat: filtre || undefined, nombre: PAGE });
        if (!actif) return;
        setListe(recues);
        setHorsLigne(false);
        if (!filtre) garderLesOffres(recues);
      } catch (e) {
        if (!actif) return;
        const gardees = e instanceof ErreurApi && e.statut !== 401 ? offresGardees() : null;
        if (!gardees) return attraper(e);
        setListe({ ...gardees, offres: gardees.offres.filter((o) => !filtre || o.contrat === filtre) });
        setHorsLigne(true);
      }
    };
    void charger();
    return () => {
      actif = false;
    };
  }, [filtre, attraper]);

  const dansLaListe = liste?.offres.find((o) => String(o.id) === id);
  useEffect(() => {
    if (!id || dansLaListe || !liste) return;
    let actif = true;
    // lien d'un ancien bip, ou offre au-delà de la première page
    api.offre(Number(id)).then(
      (o) => actif && setOuverte(o),
      (e: unknown) => {
        if (!actif) return;
        if (e instanceof ErreurApi && e.statut === 401) return attraper(e);
        const partie = e instanceof ErreurApi && [404, 422].includes(e.statut);
        const message = e instanceof ErreurApi ? e.message : "Réessaie dans quelques minutes.";
        setOuverte({ message: partie ? "Cette offre n’est plus disponible." : message });
      },
    );
    return () => {
      actif = false;
    };
  }, [id, dansLaListe, liste, attraper]);

  useEffect(() => {
    if (id && innerWidth < 860) scrollTo(0, 0); // le détail remplace la liste
  }, [id]);

  async function plus() {
    if (!liste) return;
    try {
      const suite = await api.offres({
        contrat: filtre || undefined,
        nombre: PAGE,
        debut: liste.offres.length,
      });
      // si la liste a changé entre-temps (autre filtre), cette suite n'est plus la sienne
      setListe((l) => (l === liste ? { total: suite.total, offres: [...l.offres, ...suite.offres] } : l));
    } catch (e) {
      attraper(e);
    }
  }

  const bonnes = liste?.offres.filter((o) => (o.score ?? 0) >= SEUIL) ?? [];
  const autres = liste?.offres.filter((o) => (o.score ?? 0) < SEUIL) ?? [];
  const trouvee = ouverte && "id" in ouverte && String(ouverte.id) === id ? ouverte : undefined;
  const demandee = dansLaListe ?? trouvee;
  const montree = id ? demandee : liste?.offres[0];
  return (
    <>
      <EnTete connecte />
      <main className={`${styles.page} ${id ? styles.avecDetail : styles.sansDetail}`}>
        <div className={styles.volets}>
          <section className={styles.colonne}>
            <h1 className={styles.titre}>{liste ? combien(bonnes.length) : "Mes offres"}</h1>
            {horsLigne && (
              <p role="status" className={styles.texte}>
                Pas de connexion : voici ta dernière liste.
              </p>
            )}
            <div role="group" aria-label="Filtrer par contrat" className={styles.filtres}>
              {FILTRES.map(([code, nom]) => (
                <button
                  key={nom}
                  type="button"
                  className={styles.filtre}
                  aria-pressed={filtre === code}
                  onClick={() => setFiltre(code)}
                >
                  {nom}
                </button>
              ))}
            </div>
            {erreurs.general && (
              <p role="alert" className={styles.texte}>
                {erreurs.general}
              </p>
            )}
            {!liste && !erreurs.general && (
              <p role="status" className={styles.texte}>
                On regarde tes offres…
              </p>
            )}
            {liste && liste.offres.length === 0 && (
              <>
                <p className={styles.texte}>
                  Aucune offre avec ces critères. Choisis un autre contrat ou change tes critères.
                </p>
                <Link href="/profil" className={communs.bouton}>
                  Modifier mes critères
                </Link>
              </>
            )}
            <Lignes offres={bonnes} ouverte={montree?.id} />
            {autres.length > 0 && (
              <>
                <h2 className={styles.autres}>Moins proches de ton profil</h2>
                <Lignes offres={autres} ouverte={montree?.id} />
              </>
            )}
            {liste && !horsLigne && liste.offres.length < liste.total && (
              <button type="button" className={communs.bouton} onClick={plus}>
                Voir plus d’offres
              </button>
            )}
          </section>
          {montree ? (
            <Detail key={montree.id} offre={montree} />
          ) : (
            id &&
            ouverte &&
            "message" in ouverte && (
              <div className={styles.detail} role="status">
                <h2 className={styles.titre}>{ouverte.message}</h2>
                <Link href="/offres" className={communs.bouton}>
                  Voir mes offres
                </Link>
              </div>
            )
          )}
        </div>
      </main>
      <MenuBas />
    </>
  );
}

function Lignes({ offres, ouverte }: { offres: Offre[]; ouverte?: number }) {
  if (!offres.length) return null;
  return (
    <ul className={styles.liste}>
      {offres.map((o) => (
        <li key={o.id}>
          <Link
            href={`/offres/${o.id}`}
            scroll={false}
            className={styles.offre}
            aria-current={o.id === ouverte ? "page" : undefined}
          >
            <span className={styles.points}>
              {o.score}&nbsp;%
              <span className={styles.jauge}>
                <span style={{ width: `${o.score}%` }} />
              </span>
            </span>
            <span className={styles.resume}>
              <strong>{o.titre}</strong>
              <span className={styles.ligne}>
                {nomContrat(o.contrat)}, {o.ville}
              </span>
              <span className={styles.info}>{reste(o.jours_restants)}</span>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
