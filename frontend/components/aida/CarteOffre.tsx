import type { Offre } from "@/lib/api";
import { nomContrat } from "@/lib/choix";
import { avis, manque } from "@/lib/offre";
import { jour } from "@/lib/textes";

import styles from "./aida.module.css";
import { Picto } from "./Picto";
import { Portrait } from "./Portrait";

/** Une offre trouvée par Aïda (maquettes `aida/Main.dc.html` et `etapes/Tableau.dc.html`). */
export function CarteOffre({ offre, voir }: { offre: Offre; voir: () => void }) {
  const rouge = manque(offre);
  return (
    <article className={styles.carte}>
      <div className={styles.carteHaut}>
        {offre.score !== null && (
          <span
            className={styles.anneau}
            style={{
              background: `conic-gradient(var(--bronze-texte) ${offre.score * 3.6}deg, var(--sable-fond) 0)`,
            }}
          >
            <span>
              {offre.score}%
              <span className={styles.cache}> de ce que l’offre demande est dans ton profil</span>
            </span>
          </span>
        )}
        <span className={styles.carteTitre}>
          <span className={styles.ligneTitre}>
            <strong>{offre.titre}</strong>
            {offre.nouvelle && <span className={styles.nouvelle}>Nouvelle</span>}
          </span>
          <span>
            {offre.entreprise}, {offre.ville}
          </span>
        </span>
      </div>
      <div className={styles.etiquettes}>
        <span>{nomContrat(offre.contrat)}</span>
        <span>{offre.date_limite ? `Jusqu’au ${jour(offre.date_limite)}` : "Date limite non précisée"}</span>
        <span>{offre.site}</span>
      </div>
      {rouge && <span className={styles.manque}>{rouge}</span>}
      <button type="button" className={styles.voir} onClick={voir}>
        Voir l’offre<span className={styles.cache}> : {offre.titre}</span>
      </button>
    </article>
  );
}

/** Le détail d'une offre trouvée par Aïda, sans quitter l'écran d'où l'on vient. */
export function OffreAida({
  offre,
  retour,
  texteRetour = "Retour à Aïda",
}: {
  offre: Offre;
  retour: () => void;
  texteRetour?: string;
}) {
  return (
    <main className={styles.offre}>
      <div className={styles.offreHaut}>
        <span className={styles.source}>Offre trouvée sur {offre.site}</span>
        <h1>{offre.titre}</h1>
        <span className={styles.gris}>
          {offre.entreprise}, {offre.ville} · {nomContrat(offre.contrat)}
        </span>
        <span className={styles.date}>
          Date limite : {offre.date_limite ? jour(offre.date_limite) : "non précisée"}
        </span>
      </div>
      {offre.score !== null && (
        <div className={styles.score}>
          <strong>{offre.score} %</strong>
          <span>de ce que l’offre demande est dans ton profil</span>
        </div>
      )}
      <div className={styles.offreCorps}>
        <div className={styles.avis}>
          <Portrait taille={36} />
          <p>{avis(offre)}</p>
        </div>
        <h2>Ce que tu as</h2>
        <ul className={styles.as}>
          {offre.tu_as.map((x) => (
            <li key={x}>
              <span className={styles.vert}>
                <Picto nom="check" taille={18} />
              </span>
              {x}
            </li>
          ))}
        </ul>
        <h2>Ce qui manque</h2>
        <p className={styles.rouge}>
          {offre.il_manque.length ? offre.il_manque.join(", ") : "Rien de ce que l’annonce demande."}
        </p>
        {offre.a_verifier.length > 0 && (
          <>
            <h2>À vérifier</h2>
            <ul className={styles.verifier}>
              {offre.a_verifier.map((x) => (
                <li key={x}>{x}</li>
              ))}
            </ul>
          </>
        )}
      </div>
      <div className={styles.offreBas}>
        <a href={offre.lien} target="_blank" rel="noreferrer" className={styles.postuler}>
          Postuler sur {offre.site} <Picto nom="lien" taille={18} />
        </a>
        <button type="button" className={styles.retourAida} onClick={retour}>
          {texteRetour}
        </button>
      </div>
    </main>
  );
}
