"use client";

import { type CSSProperties, useState } from "react";

import communs from "../commun.module.css";
import { Icone } from "../Icones";
import { Logo } from "../Logo";
import styles from "./accueil.module.css";

// rail, vers l'agent, position de repos, durée, avance, gardée, visible sur grand écran seulement
const OFFRES = [
  ["Chauffeur livreur, Thiès", 18, 128, 3, 13, 0, false, false],
  ["Stage, assistant comptable", 18, 128, 24, 13, 6.5, true, true],
  ["Développeur web, Dakar", 104, 42, 9, 15, 2, false, false],
  ["Agent de sécurité, Mbour", 104, 42, 27, 15, 9.5, false, true],
  ["Assistant administratif, Thiès", 188, -42, 5, 12, 4, true, false],
  ["Infirmier d’État, Kolda", 188, -42, 29, 12, 10, false, true],
  ["Gestionnaire de stock, Dakar", 274, -128, 2, 14, 1, true, false],
  ["Téléconseiller, Dakar", 274, -128, 22, 14, 8, false, true],
] as const;

export function Tri() {
  const [pause, setPause] = useState(false);
  return (
    <section aria-label="L’agent trie les offres" className={`${styles.tri} ${pause ? styles.arretee : ""}`}>
      <div aria-hidden="true">
        {[42, 128, 212, 298].map((top) => (
          <div key={top} className={styles.rail} style={{ top }} />
        ))}
        <div className={styles.sortie} />
        {OFFRES.map(([nom, top, dy, x, duree, avance, gardee, grand]) => (
          <div
            key={nom}
            className={`${gardee ? styles.claire : styles.offre} ${grand ? styles.grand : ""}`}
            style={
              {
                top,
                "--dy": `${dy}px`,
                "--x": `${x}cqw`,
                animationDuration: `${duree}s`,
                animationDelay: `-${avance}s`,
              } as CSSProperties
            }
          >
            {nom}
          </div>
        ))}
        <div className={styles.bip} style={{ "--x": "58cqw" } as CSSProperties}>
          <strong>82 %</strong>
          <span className={styles.grand}>Stage comptable</span>
        </div>
        <div
          className={`${styles.bip} ${styles.grand}`}
          style={{ "--x": "80cqw", animationDelay: "-7s" } as CSSProperties}
        >
          <strong>76 %</strong>
          <span>Assistant administratif</span>
        </div>
        <div className={styles.onde} />
        <div className={styles.agent}>
          <Logo taille={82} />
        </div>
      </div>
      <p className={communs.cache}>
        Les offres arrivent de gauche. L’agent les trie. À droite ne sortent que celles qui te correspondent.
      </p>
      <button
        type="button"
        className={styles.pause}
        onClick={() => setPause(!pause)}
        aria-label={pause ? "Relancer l’animation" : "Mettre l’animation en pause"}
      >
        <Icone nom={pause ? "lecture" : "pause"} />
      </button>
    </section>
  );
}
