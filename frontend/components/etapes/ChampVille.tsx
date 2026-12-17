import { Picto } from "@/components/aida/Picto";
import { PARTOUT, type Ville, VILLES } from "@/lib/choix";

import styles from "./etapes.module.css";

const PARTOUT_VALEUR = "partout";

/** Ta ville : une ville de la liste, ou tout le Sénégal (null). Jamais devinée depuis le CV. */
export function ChampVille({
  ville,
  erreur,
  choisir,
}: {
  ville: Ville | null | undefined;
  erreur?: string;
  choisir: (ville: Ville | null) => void;
}) {
  const valeur = ville === undefined ? "" : ville === null ? PARTOUT_VALEUR : ville;
  return (
    <div className={styles.champ}>
      <label htmlFor="ville">Ta ville</label>
      <span className={`${styles.boite} ${erreur ? styles.refuse : ""}`}>
        <Picto nom="pin" taille={18} />
        <select
          id="ville"
          value={valeur}
          onChange={(e) => choisir(e.target.value === PARTOUT_VALEUR ? null : (e.target.value as Ville))}
          aria-invalid={erreur ? true : undefined}
          aria-describedby={erreur ? "ville-erreur" : undefined}
        >
          <option value="" disabled>
            Choisis ta ville
          </option>
          <option value={PARTOUT_VALEUR}>{PARTOUT}</option>
          {(Object.entries(VILLES) as [Ville, string][]).map(([code, nom]) => (
            <option key={code} value={code}>
              {nom}
            </option>
          ))}
        </select>
      </span>
      {erreur && (
        <p id="ville-erreur" className={styles.erreur}>
          {erreur}
        </p>
      )}
    </div>
  );
}
