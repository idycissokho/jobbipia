"use client";

import { useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import { type Releve, releve } from "@/lib/flux";

import { Flux } from "./Flux";
import styles from "./fluxEnDirect.module.css";
import { useTemps } from "./useTemps";

const LARGEUR_ETROITE = 390;

/**
 * Le flux avec les chiffres du dernier passage (`GET /activite`). Sans passage ou en panne : aucun chiffre.
 * Grand à partir de 1200 px, en hauteur en dessous ; réduit sur les téléphones de moins de 390 px.
 */
export function FluxEnDirect({ mission }: { mission?: string }) {
  const [donnees, setDonnees] = useState<Releve | null>(null);
  const [echelle, setEchelle] = useState(1);
  const cadre = useRef<HTMLDivElement>(null);
  const tout = useRef<HTMLDivElement>(null);
  const t = useTemps(tout); // un seul temps pour les deux flux : ils restent d'accord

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
      <div className={styles.large} data-flux="horizontal">
        <Flux t={t} releve={donnees} sens="horizontal" mission={mission} />
      </div>
      <div className={styles.etroit} ref={cadre} data-flux="vertical">
        <div style={{ zoom: echelle }}>
          <Flux t={t} releve={donnees} sens="vertical" mission={mission} />
        </div>
      </div>
    </div>
  );
}
