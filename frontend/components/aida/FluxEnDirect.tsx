"use client";

import { useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import { FIN, type Releve, releve } from "@/lib/flux";

import { Flux } from "./Flux";
import styles from "./fluxEnDirect.module.css";
import { useTemps } from "./useTemps";

const LARGEUR_ETROITE = 390;

/**
 * Le flux avec les chiffres du dernier passage (`GET /activite`). Sans passage ou en panne : aucun chiffre.
 * Grand à partir de 1200 px, en hauteur en dessous ; réduit sur les téléphones de moins de 390 px.
 * Avec `surFin` (la recherche d'Aïda, F25) : toujours en hauteur, joué une fois, puis `surFin` est appelé.
 */
export function FluxEnDirect({ mission, surFin }: { mission?: string; surFin?: () => void }) {
  const [donnees, setDonnees] = useState<Releve | null>(null);
  const [echelle, setEchelle] = useState(1);
  const cadre = useRef<HTMLDivElement>(null);
  const tout = useRef<HTMLDivElement>(null);
  const t = useTemps(tout, surFin !== undefined); // un seul temps pour les deux flux : ils restent d'accord
  const fini = useRef(false);

  useEffect(() => {
    if (t >= FIN && surFin && !fini.current) {
      fini.current = true;
      surFin();
    }
  }, [t, surFin]);

  useEffect(() => {
    let actif = true;
    api
      .activite()
      .then((a) => actif && setDonnees(releve(a)))
      .catch(() => undefined); // sans chiffres, le flux se montre quand même
    return () => {
      actif = false;
    };
  }, []);

  useEffect(() => {
    const element = cadre.current;
    if (!element || typeof ResizeObserver === "undefined") return;
    const observateur = new ResizeObserver(([entree]) => {
      const largeur = entree?.contentRect.width ?? 0;
      if (largeur > 0) setEchelle(Math.min(1, largeur / LARGEUR_ETROITE)); // 0 : caché, sur grand écran
    });
    observateur.observe(element);
    return () => observateur.disconnect();
  }, []);

  return (
    <div ref={tout}>
      {!surFin && (
        <div className={styles.large} data-flux="horizontal">
          <Flux t={t} releve={donnees} sens="horizontal" mission={mission} />
        </div>
      )}
      <div className={`${styles.etroit} ${surFin ? styles.toujours : ""}`} ref={cadre} data-flux="vertical">
        <div style={{ zoom: echelle }}>
          <Flux t={t} releve={donnees} sens="vertical" mission={mission} />
        </div>
      </div>
    </div>
  );
}
