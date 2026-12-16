"use client";

import { type RefObject, useEffect, useState } from "react";

import { BOUCLE, FIN } from "@/lib/flux";

/**
 * Le temps de l'animation du flux, en secondes, qui recommence à `BOUCLE`.
 * Directement la fin si la personne a coupé les animations ; en pause quand l'onglet est caché
 * ou que `cadre` est hors de l'écran, pour ne pas user la batterie.
 */
export function useTemps(cadre: RefObject<HTMLElement | null>): number {
  const [t, setT] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const fin = setTimeout(() => setT(FIN), 0);
      return () => clearTimeout(fin);
    }
    let visible = true;
    const observateur =
      typeof IntersectionObserver === "undefined"
        ? null
        : new IntersectionObserver(([entree]) => {
            visible = entree?.isIntersecting ?? true;
          });
    if (cadre.current) observateur?.observe(cadre.current);
    const minuteur = setInterval(() => {
      if (visible && !document.hidden) setT((x) => (x + 0.1 >= BOUCLE ? 0 : x + 0.1));
    }, 100);
    return () => {
      clearInterval(minuteur);
      observateur?.disconnect();
    };
  }, [cadre]);
  return t;
}
