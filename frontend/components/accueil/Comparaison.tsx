"use client";

import { useEffect, useRef, useState } from "react";

import communs from "../commun.module.css";
import { Icone } from "../Icones";
import styles from "./accueil.module.css";

const LIGNES = [
  ["Licence en comptabilité ou gestion", "Licence en comptabilité", true],
  ["Bonne maîtrise d’Excel", "Excel, niveau avancé", true],
  ["Résider à Dakar", "Dakar, Liberté 6", true],
  ["Français courant", "Français courant", true],
  ["Connaître le logiciel Sage", "Pas encore", false],
] as const;
const SCORES = [0, 25, 45, 62, 82, 82];
const RYTHME = 850;

export function Comparaison() {
  const zone = useRef<HTMLElement>(null);
  const [vues, setVues] = useState<number>(LIGNES.length);
  const enCours = vues < LIGNES.length;

  useEffect(() => {
    if (!enCours) return;
    const minuterie = setTimeout(() => setVues(vues + 1), RYTHME);
    return () => clearTimeout(minuterie);
  }, [vues, enCours]);

  // l'animation part une fois, quand la section arrive à l'écran
  useEffect(() => {
    if (!zone.current || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const regard = new IntersectionObserver(
      ([vue]) => {
        if (!vue?.isIntersecting) return;
        regard.disconnect();
        setVues(0);
      },
      { threshold: 0.35 },
    );
    regard.observe(zone.current);
    return () => regard.disconnect();
  }, []);

  return (
    <section id="comparer" ref={zone}>
      <div className={`${styles.largeur} ${styles.comparaison}`}>
        <div className={styles.tete}>
          <h2 className={styles.h2}>Il lit toute l’annonce. Toi, tu lis le résultat.</h2>
          <button type="button" className={communs.bouton} onClick={() => setVues(0)}>
            {enCours ? "Il compare…" : "Revoir la comparaison"}
          </button>
        </div>
        <div>
          <div className={styles.entetes}>
            <span>L’offre demande</span>
            <span />
            <span>Awa a</span>
          </div>
          {LIGNES.map(([demande, profil, oui], i) => {
            const vu = i < vues;
            return (
              <div
                key={demande}
                className={`${styles.ligne} ${vu ? (oui ? "" : styles.manque) : styles.attente}`}
              >
                <span>{demande}</span>
                <span className={styles.trait}>
                  {vu && (
                    <>
                      <span className={styles.trace} />
                      <span className={styles.rond}>
                        <Icone nom={oui ? "oui" : "non"} taille={oui ? 18 : 16} />
                      </span>
                    </>
                  )}
                </span>
                <span>{vu ? profil : "…"}</span>
              </div>
            );
          })}
        </div>
        <div className={styles.resultat}>
          <span role="status" className={styles.score}>
            {SCORES[vues]}&nbsp;%
          </span>
          <p className={styles.gris}>
            {enCours
              ? "L’agent vérifie chaque demande de l’offre, l’une après l’autre."
              : "Awa veut être bipée à partir de 70\u00a0%. Cette offre passe, donc elle reçoit un message."}
          </p>
        </div>
        <p className={styles.note}>Exemple : l’offre et Awa sont fictives.</p>
      </div>
    </section>
  );
}
