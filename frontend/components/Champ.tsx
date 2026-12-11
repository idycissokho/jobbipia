import type { InputHTMLAttributes, SelectHTMLAttributes } from "react";

import styles from "./commun.module.css";
import { Icone } from "./Icones";

type Commun = { id: string; nom: string; erreur?: string; aide?: string };

const liens = ({ id, erreur, aide }: Commun) => ({
  id,
  "aria-invalid": !!erreur,
  "aria-describedby": [erreur && `${id}-erreur`, aide && `${id}-aide`].filter(Boolean).join(" ") || undefined,
});

function Autour({ id, nom, erreur, aide, children }: Commun & { children: React.ReactNode }) {
  return (
    <div className={styles.champ}>
      <label htmlFor={id} className={styles.etiquette}>
        {nom}
      </label>
      {children}
      {aide && (
        <p id={`${id}-aide`} className={styles.aide}>
          {aide}
        </p>
      )}
      <Erreur id={id} texte={erreur} />
    </div>
  );
}

/** Annoncée dès qu'elle apparaît. */
export function Erreur({ id, texte }: { id: string; texte?: string }) {
  return (
    <div aria-live="polite">
      {texte && (
        <p id={`${id}-erreur`} className={styles.erreur}>
          {texte}
        </p>
      )}
    </div>
  );
}

export function Champ({ id, nom, erreur, aide, ...saisie }: Commun & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <Autour {...{ id, nom, erreur, aide }}>
      <input {...saisie} {...liens({ id, nom, erreur, aide })} className={styles.saisie} />
    </Autour>
  );
}

export function Liste({
  id,
  nom,
  erreur,
  aide,
  vide,
  choix,
  ...saisie
}: Commun & SelectHTMLAttributes<HTMLSelectElement> & { vide?: string; choix: Record<string, string> }) {
  return (
    <Autour {...{ id, nom, erreur, aide }}>
      <div className={styles.liste}>
        <select {...saisie} {...liens({ id, nom, erreur, aide })} className={styles.saisie}>
          {vide !== undefined && <option value="">{vide}</option>}
          {Object.entries(choix).map(([code, texte]) => (
            <option key={code} value={code}>
              {texte}
            </option>
          ))}
        </select>
        <Icone nom="bas" />
      </div>
    </Autour>
  );
}
