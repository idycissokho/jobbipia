"use client";

import type { CSSProperties } from "react";

import { type Etat, FIN, flux, type Noeud, type Releve } from "@/lib/flux";

import styles from "./flux.module.css";
import { type NomPicto, Picto } from "./Picto";
import { Portrait } from "./Portrait";

type Sens = "horizontal" | "vertical";
type Cadre = [number, number, number, number]; // gauche, haut, largeur, hauteur

/** Les places de la maquette (`Flux.dc.html`), au pixel près. */
const PLANS: Record<
  Sens,
  {
    largeur: number;
    hauteur: number;
    cadres: Record<Noeud["cle"] | "aida", Cadre>;
    liens: Record<string, string>;
  }
> = {
  horizontal: {
    largeur: 1080,
    hauteur: 420,
    cadres: {
      site1: [0, 50, 220, 78],
      site2: [0, 190, 220, 78],
      aida: [280, 92, 260, 140],
      seuil: [610, 122, 190, 80],
      whatsapp: [870, 40, 210, 78],
      liste: [870, 210, 210, 78],
    },
    liens: {
      site1: "M220 89 C250 89 250 145 280 145",
      site2: "M220 229 C250 229 250 179 280 179",
      seuil: "M540 162 L610 162",
      whatsapp: "M800 150 C835 150 835 79 870 79",
      liste: "M800 174 C835 174 835 249 870 249",
      outil1: "M320 232 L320 302",
      outil2: "M410 232 L410 302",
      outil3: "M500 232 L500 302",
    },
  },
  vertical: {
    largeur: 358,
    hauteur: 508,
    cadres: {
      site1: [0, 0, 170, 70],
      site2: [188, 0, 170, 70],
      aida: [14, 112, 330, 150],
      seuil: [94, 300, 170, 70],
      whatsapp: [0, 430, 170, 78],
      liste: [188, 430, 170, 78],
    },
    liens: {
      site1: "M85 70 C85 91 150 91 150 112",
      site2: "M273 70 C273 91 208 91 208 112",
      seuil: "M179 262 L179 300",
      whatsapp: "M150 370 C150 400 85 400 85 430",
      liste: "M208 370 C208 400 273 400 273 430",
    },
  },
};
const PICTOS: Record<Noeud["cle"], NomPicto> = {
  site1: "globe",
  site2: "globe",
  seuil: "filtre",
  whatsapp: "bulle",
  liste: "liste",
};
const OUTILS_X = [320, 410, 500];

const place = ([gauche, haut, largeur, hauteur]: Cadre): CSSProperties => ({
  left: gauche,
  top: haut,
  width: largeur,
  height: hauteur,
});

/** Ce que dit le flux, une seule fois, pour qui ne le voit pas : l'animation, elle, recommence sans fin. */
function resume(releve: Releve | null): string {
  const fin = flux(FIN, releve);
  const lignes = fin.journal.map((j) => (j.heure ? `${j.heure} : ${j.texte}.` : `${j.texte}.`));
  return ["Recherche du matin d’Aïda.", ...lignes, releve ? fin.aida.sous : ""].filter(Boolean).join(" ");
}

/** Les étapes d'une recherche d'Aïda, animées comme dans n8n. `mission` : la ligne du haut, pour une personne. */
export function Flux({
  t,
  releve,
  sens,
  mission,
}: {
  t: number;
  releve: Releve | null;
  sens: Sens;
  mission?: string;
}) {
  const f = flux(t, releve);
  const plan = PLANS[sens];
  const horizontal = sens === "horizontal";
  const etats: Record<string, Etat> = {
    ...f.aretes,
    outil1: f.aretes.outils,
    outil2: f.aretes.outils,
    outil3: f.aretes.outils,
  };
  const nombreLignes = horizontal ? 3 : 2;

  return (
    <div className={`${styles.flux} ${horizontal ? styles.large : styles.etroit}`}>
      <p className={styles.cache}>{resume(releve)}</p>
      <div className={styles.haut} aria-hidden="true">
        <span className={styles.recherche}>
          <span className={styles.or}>
            <Picto nom="eclair" taille={18} />
          </span>
          Recherche du matin
        </span>
        <span className={styles.mission}>{horizontal ? mission : null}</span>
        <span className={`${styles.pastille} ${styles[f.pastille.ton]}`}>
          <span className={styles.point} />
          {f.pastille.texte}
        </span>
        <span className={styles.heure}>{f.heure}</span>
      </div>
      <div className={styles.plan} aria-hidden="true" style={{ width: plan.largeur, height: plan.hauteur }}>
        <svg
          width={plan.largeur}
          height={plan.hauteur}
          viewBox={`0 0 ${plan.largeur} ${plan.hauteur}`}
          className={styles.liens}
          aria-hidden="true"
        >
          {Object.entries(plan.liens).map(([cle, d]) => (
            <path
              key={cle}
              d={d}
              className={`${styles.lien} ${styles[`lien_${etats[cle]}`]} ${cle.startsWith("outil") ? styles.pointille : ""}`}
            />
          ))}
        </svg>
        {Object.entries(plan.liens)
          .filter(([cle]) => etats[cle] === "actif" && !cle.startsWith("outil"))
          .map(([cle, d]) => (
            <span key={cle}>
              <span className={styles.paquet} style={{ offsetPath: `path('${d}')` }} />
              <span className={`${styles.paquet} ${styles.paquet2}`} style={{ offsetPath: `path('${d}')` }} />
            </span>
          ))}
        {f.noeuds.map((n) => (
          <div key={n.cle} className={`${styles.noeud} ${styles[n.etat]}`} style={place(plan.cadres[n.cle])}>
            <span className={styles.case}>
              <Picto nom={PICTOS[n.cle]} taille={20} />
            </span>
            <span className={styles.textes}>
              <span className={styles.titre}>{n.titre}</span>
              <span className={styles.sous}>{n.sous}</span>
            </span>
            {n.etat === "actif" && (
              <span className={styles.badge}>
                <svg className={styles.tourne} width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="12" r="9" fill="none" className={styles.anneau} strokeWidth="3" />
                  <path
                    d="M12 3a9 9 0 0 1 9 9"
                    fill="none"
                    className={styles.arc}
                    strokeWidth="3"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
            )}
            {n.etat === "fait" && (
              <span className={styles.fait_badge}>
                <Picto nom="check" taille={13} />
              </span>
            )}
          </div>
        ))}
        <div className={`${styles.aida} ${styles[f.aida.etat]}`} style={place(plan.cadres.aida)}>
          <div className={styles.ligne}>
            <span className={styles.visage}>
              {f.aida.etat === "actif" && <span className={styles.onde} />}
              <Portrait taille={48} />
              <span className={styles.enLigne} />
            </span>
            <span className={styles.textes}>
              <span className={styles.nom}>
                <strong>Aïda</strong>
                <span className={styles.agent}>Agent IA</span>
              </span>
              <span className={styles.sous}>{f.aida.sous}</span>
            </span>
          </div>
          <div className={styles.barre}>
            <div className={styles.progres} style={{ width: `${Math.round(f.aida.progres * 100)}%` }} />
          </div>
          {!horizontal && (
            <div className={styles.puces}>
              {f.outils.map((o) => (
                <span key={o.nom} className={`${styles.puce} ${styles[`outil_${o.etat}`]}`}>
                  {o.nom}
                </span>
              ))}
            </div>
          )}
        </div>
        {horizontal &&
          f.outils.map((o, i) => (
            <div key={o.nom} className={styles.outil} style={{ left: OUTILS_X[i] }}>
              <span className={`${styles.rond} ${styles[`outil_${o.etat}`]}`}>
                <Picto nom={o.picto} taille={22} />
              </span>
              <span className={styles[`outilNom_${o.etat}`]}>{o.nom}</span>
            </div>
          ))}
      </div>
      <ol className={styles.journal} aria-hidden="true" style={{ minHeight: nombreLignes * 24 }}>
        {f.journal.slice(-nombreLignes).map((j, i, liste) => (
          <li key={`${j.heure}${j.texte}`} className={i === liste.length - 1 ? styles.dernier : undefined}>
            <span className={styles.h}>{j.heure}</span>
            <span>{j.texte}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}
