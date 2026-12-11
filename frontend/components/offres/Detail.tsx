"use client";

import Link from "next/link";
import { useState } from "react";

import { api, type Canal, ErreurApi, type Offre } from "@/lib/api";
import { nomContrat } from "@/lib/choix";
import { limite } from "@/lib/textes";

import communs from "../commun.module.css";
import { Icone } from "../Icones";
import styles from "./offres.module.css";

export function Detail({ offre }: { offre: Offre }) {
  return (
    <article className={styles.detail}>
      <Link href="/offres" className={styles.retour}>
        <Icone nom="retour" />
        Mes offres
      </Link>
      <div className={styles.haut}>
        <div className={styles.tete}>
          <h2 className={styles.titre}>{offre.titre}</h2>
          <p className={styles.texte}>
            {offre.entreprise}, {offre.ville}. {nomContrat(offre.contrat)}.
          </p>
          <p className={styles.date}>{limite(offre.date_limite, offre.jours_restants)}</p>
        </div>
        {offre.score !== null && (
          <div className={styles.score}>
            <strong>{offre.score}&nbsp;%</strong>
            <span>de ce que l’offre demande est dans ton profil</span>
          </div>
        )}
      </div>
      <a href={offre.lien} target="_blank" rel="noreferrer" className={communs.bouton}>
        Voir l’annonce sur {offre.site}
      </a>
      <div className={styles.raisons}>
        <Raisons titre="Ce que tu as" raisons={offre.tu_as} genre="oui" />
        <Raisons titre="Ce qui te manque" raisons={offre.il_manque} genre="non" />
        <Raisons titre="À vérifier" raisons={offre.a_verifier} genre="doute" />
      </div>
      {offre.score !== null && <Recevoir id={offre.id} />}
      <Signaler id={offre.id} />
    </article>
  );
}

function Raisons({
  titre,
  raisons,
  genre,
}: {
  titre: string;
  raisons: string[];
  genre: "oui" | "non" | "doute";
}) {
  if (!raisons.length) return null;
  return (
    <section>
      <h3>{titre}</h3>
      <ul>
        {raisons.map((r) => (
          <li key={r}>
            <span className={styles[genre]}>
              {genre === "doute" ? <strong aria-hidden="true">?</strong> : <Icone nom={genre} taille={20} />}
            </span>
            {r}
          </li>
        ))}
      </ul>
    </section>
  );
}

function Recevoir({ id }: { id: number }) {
  const [envoyes, setEnvoyes] = useState<Canal[]>([]);
  const [enCours, setEnCours] = useState(false);
  const [echec, setEchec] = useState("");

  async function envoyer(canal: Canal) {
    setEnCours(true);
    setEchec("");
    try {
      await api.meLEnvoyer(id, canal);
      setEnvoyes((deja) => [...deja, canal]);
    } catch (e) {
      setEchec(e instanceof ErreurApi ? e.message : "Réessaie dans quelques minutes.");
    } finally {
      setEnCours(false);
    }
  }

  const ou = [
    envoyes.includes("whatsapp") && "sur ton WhatsApp",
    envoyes.includes("email") && "dans ta boîte mail",
  ]
    .filter(Boolean)
    .join(" et ");
  return (
    <section className={styles.recevoir}>
      <h3>Reçois cette offre</h3>
      <div className={styles.boutons}>
        <button
          type="button"
          className={communs.or}
          disabled={enCours || envoyes.includes("whatsapp")}
          onClick={() => envoyer("whatsapp")}
        >
          <Icone nom={envoyes.includes("whatsapp") ? "oui" : "whatsapp"} />
          {envoyes.includes("whatsapp") ? "Envoyée sur WhatsApp" : "Me l’envoyer sur WhatsApp"}
        </button>
        <button
          type="button"
          className={communs.bouton}
          disabled={enCours || envoyes.includes("email")}
          onClick={() => envoyer("email")}
        >
          <Icone nom={envoyes.includes("email") ? "oui" : "mail"} />
          {envoyes.includes("email") ? "Envoyée par mail" : "Me l’envoyer par mail"}
        </button>
      </div>
      <p role="status" data-echec={!!echec}>
        {echec || (ou ? `C’est parti, l’offre est ${ou}.` : "Tu recevras le résumé et le lien de l’annonce.")}
      </p>
    </section>
  );
}

function Signaler({ id }: { id: number }) {
  const [etat, setEtat] = useState<"" | "fait" | "echec">("");
  return (
    <div role="status">
      {etat === "fait" ? (
        <p className={styles.texte}>Merci, on va vérifier cette offre.</p>
      ) : (
        <button
          type="button"
          className={styles.signaler}
          onClick={() =>
            api.signaler(id).then(
              () => setEtat("fait"),
              () => setEtat("echec"),
            )
          }
        >
          {etat === "echec" ? "Ça n’a pas marché. Réessayer" : "Signaler une offre louche"}
        </button>
      )}
    </div>
  );
}
