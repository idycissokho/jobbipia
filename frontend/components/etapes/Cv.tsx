"use client";

import { type DragEvent, useRef } from "react";

import { Picto } from "@/components/aida/Picto";
import { Portrait } from "@/components/aida/Portrait";
import { METIERS, type Metier } from "@/lib/choix";
import { type Brouillon, DIPLOMES_SIMPLES, TRANCHES } from "@/lib/etapes";
import type { Erreurs } from "@/lib/inscription";

import { ChampVille } from "./ChampVille";
import styles from "./etapes.module.css";

/** Le texte validé par Idy (F29) : ce que la personne accepte avant que son CV parte. */
export const ACCORD_CV =
  "Avant de le lire, je retire ton nom, ton numéro, ton mail et ton adresse. Le reste est lu par Gemini, " +
  "l’IA de Google, qui peut le garder et le faire relire pour améliorer ses services. Ton CV est gardé chez " +
  "nous, chiffré : tu peux le télécharger ou le supprimer quand tu veux.";

type Change = (change: Partial<Brouillon>) => void;

/** « Comment veux-tu commencer ? » (maquettes `Main` et `ProfilBureau`) : le CV, ou remplir soi-même. */
export function Debut({
  b,
  refus,
  changer,
  lire,
  aLaMain,
}: {
  b: Brouillon;
  refus: Erreurs;
  changer: Change;
  lire: (fichier: File) => void;
  aLaMain: () => void;
}) {
  const fichier = useRef<HTMLInputElement>(null);
  const deposer = (e: DragEvent) => {
    e.preventDefault();
    const depose = e.dataTransfer.files[0];
    if (depose) lire(depose);
  };
  return (
    <div className={styles.debut}>
      <h1 className={styles.titreDebut}>Comment veux-tu commencer ?</h1>
      <div className={styles.carteCv} onDragOver={(e) => e.preventDefault()} onDrop={deposer}>
        <label className={styles.importer}>
          <input
            ref={fichier}
            type="file"
            accept="application/pdf,.pdf"
            className={styles.cache}
            onChange={(e) => {
              const choisi = e.target.files?.[0];
              e.target.value = ""; // le même fichier, choisi deux fois, est relu
              if (choisi) lire(choisi);
            }}
          />
          <span className={styles.iconeCv}>
            <Picto nom="doc" taille={26} />
          </span>
          <span className={styles.texteCv}>
            <strong>
              <span className={styles.telephone}>Importer mon CV</span>
              <span className={styles.bureau}>Glisse ton CV ici</span>
            </strong>
            <span>PDF. Aïda remplit ton profil.</span>
          </span>
          <span className={styles.choisirFichier}>Choisir un fichier</span>
          <span className={styles.flecheCv}>
            <Picto nom="fleche" taille={20} />
          </span>
        </label>
        <label className={`${styles.accordCv} ${refus.accordCv ? styles.refuse : ""}`}>
          <input
            type="checkbox"
            checked={b.accordCv}
            onChange={(e) => changer({ accordCv: e.target.checked })}
            aria-invalid={refus.accordCv ? true : undefined}
            aria-describedby={refus.accordCv ? "accordCv-erreur" : undefined}
          />
          <span className={styles.coche} aria-hidden="true">
            {b.accordCv && <Picto nom="check" taille={16} />}
          </span>
          <span>{ACCORD_CV}</span>
        </label>
        {refus.accordCv && (
          <p id="accordCv-erreur" className={styles.erreurNuit}>
            {refus.accordCv}
          </p>
        )}
      </div>
      <button type="button" className={styles.carteMain} onClick={aLaMain}>
        <span className={styles.iconeMain}>
          <Picto nom="crayon" taille={24} />
        </span>
        <span className={styles.texteCv}>
          <strong>Remplir moi-même</strong>
          <span>Pas de CV ? 4 questions suffisent.</span>
        </span>
        <Picto nom="fleche" taille={20} />
      </button>
      <div className={styles.ou} aria-hidden="true">
        ou remplis toi-même
      </div>
    </div>
  );
}

const ETAPES_LECTURE = [
  "Je retire ton nom, ton numéro, ton mail et ton adresse",
  "Je lis tes expériences, tes diplômes et tes langues",
  "Je prépare ton profil et quelques conseils",
];

/** « Je lis ton CV » (maquette `Lecture`) : le texte anonymisé est montré ensuite, avec ce qu'Aïda a compris. */
export function LectureEnCours({ nom, annuler }: { nom: string; annuler: () => void }) {
  return (
    <div className={styles.lecture}>
      <div className={styles.quiLit}>
        <span className={styles.visageNuit}>
          <Portrait taille={56} />
        </span>
        <span className={styles.nom}>
          <strong>Aïda</strong>
          <span className={styles.agent}>Agent IA</span>
          <span role="status" className={styles.statutNuit}>
            lit ton CV…
          </span>
        </span>
      </div>
      <h1>Je lis ton CV. Ça prend quelques secondes.</h1>
      <span className={styles.fichierLu}>
        <Picto nom="doc" taille={18} />
        {nom}
      </span>
      <ol className={styles.etapesLecture}>
        {ETAPES_LECTURE.map((texte, i) => (
          <li
            key={texte}
            className={i === 0 ? styles.lectureFaite : i === 1 ? styles.lectureActive : undefined}
          >
            {i === 0 ? (
              <span className={styles.marqueFaite}>
                <Picto nom="check" taille={14} />
              </span>
            ) : (
              <span className={i === 1 ? styles.tourne : styles.marqueAttente} aria-hidden="true" />
            )}
            <span>{texte}</span>
          </li>
        ))}
      </ol>
      <button type="button" className={styles.lienOr} onClick={annuler}>
        Annuler et remplir moi-même
      </button>
    </div>
  );
}

const nomDiplome = (code: string | null) => DIPLOMES_SIMPLES.find((d) => d.code === code)?.texte;
const nomTranche = (annees: number | null) => TRANCHES.find((t) => t.annees === annees)?.texte;

/** « Voici ce qu'Aïda a compris » (maquette `Compris`) : toujours montré, rien n'est gardé avant l'accord. */
export function Compris({
  b,
  refus,
  changer,
  corriger,
}: {
  b: Brouillon;
  refus: Erreurs;
  changer: Change;
  corriger: () => void;
}) {
  const lu = b.lecture;
  if (!lu) return null;
  const metier = b.metier ? METIERS[b.metier as Metier] : undefined;
  const conseils = lu.conseils;
  return (
    <div className={styles.compris}>
      <h2 className={styles.titreCompris}>Ton profil</h2>
      <ul className={styles.lignes}>
        <Ligne
          etiquette="Métier"
          valeur={metier ? `${metier} · « ${lu.metier_texte} »` : undefined}
          manque="Choisis ton métier dans la liste"
          erreur={refus.metier}
          corriger={corriger}
        />
        <Ligne etiquette="Expérience" valeur={nomTranche(b.annees)} manque="" corriger={corriger} />
        <Ligne
          etiquette="Diplôme"
          valeur={nomDiplome(b.diplome)}
          manque="Pas dans ton CV : choisis-le"
          erreur={refus.diplome}
          corriger={corriger}
        />
        {lu.competences.length > 0 && <Ligne etiquette="Compétences" valeur={lu.competences.join(", ")} />}
        {lu.langues.length > 0 && <Ligne etiquette="Langues" valeur={lu.langues.join(", ")} />}
        <li className={styles.ligneVille}>
          <ChampVille
            ville={b.ville}
            erreur={refus.ville ? "Pas dans ton CV : choisis-la." : undefined}
            choisir={(ville) => changer({ ville })}
          />
        </li>
      </ul>
      {conseils.length > 0 && (
        <section className={styles.conseils}>
          <h2>
            <Picto nom="idee" taille={18} />
            {conseils.length === 1 ? "1 conseil pour ton CV" : `${conseils.length} conseils pour ton CV`}
          </h2>
          <ul>
            {conseils.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </section>
      )}
      <details className={styles.envoye}>
        <summary>
          <Picto nom="cadenas" taille={16} />
          Ce que l’IA reçoit vraiment
        </summary>
        <p>{lu.envoye}</p>
      </details>
    </div>
  );
}

function Ligne({
  etiquette,
  valeur,
  manque,
  erreur,
  corriger,
}: {
  etiquette: string;
  valeur?: string;
  manque?: string;
  erreur?: string;
  corriger?: () => void;
}) {
  return (
    <li className={styles.ligne}>
      <span className={styles.contenuLigne}>
        <span className={styles.etiquette}>{etiquette}</span>
        {valeur ? <span>{valeur}</span> : <span className={styles.manque}>{erreur ?? manque}</span>}
      </span>
      {corriger &&
        (valeur ? (
          <button
            type="button"
            className={styles.crayon}
            aria-label={`Modifier : ${etiquette}`}
            onClick={corriger}
          >
            <Picto nom="crayon" taille={18} />
          </button>
        ) : (
          <button type="button" className={styles.lienBouton} onClick={corriger}>
            Choisir
          </button>
        ))}
    </li>
  );
}
