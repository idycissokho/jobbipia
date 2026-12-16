"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type SyntheticEvent, useEffect, useRef, useState } from "react";

import { Champ } from "@/components/Champ";
import communs from "@/components/commun.module.css";
import styles from "@/components/ecran.module.css";
import { EnTete } from "@/components/EnTete";
import { api, ErreurApi } from "@/lib/api";
import { MESSAGES } from "@/lib/inscription";
import { profilVerifie, toutOublier } from "@/lib/session";

/** Ouvre le lien reçu par mail. Sans lien, ou s'il ne marche plus, on en demande un autre. */
export default function Connexion() {
  const routeur = useRouter();
  const lance = useRef(false);
  const [etat, setEtat] = useState<"ouverture" | "formulaire" | "envoye">("ouverture");
  const [erreur, setErreur] = useState<string>();

  useEffect(() => {
    if (lance.current) return; // le lien ne sert qu'une fois : React peut rejouer cet effet
    lance.current = true;
    const jeton = new URLSearchParams(location.hash.slice(1)).get("jeton");
    history.replaceState(null, "", location.pathname); // le jeton ne reste pas dans l'historique
    const entrer = async () => {
      try {
        if (jeton) {
          await api.seConnecter(jeton);
          toutOublier(); // c'est peut-être quelqu'un d'autre qu'avant
        } else if (!(await api.estConnecte())) return setEtat("formulaire");
        routeur.replace(profilVerifie() ? "/offres" : "/profil?bienvenue");
      } catch (e) {
        setErreur(e instanceof ErreurApi ? e.message : undefined);
        setEtat("formulaire");
      }
    };
    void entrer();
  }, [routeur]);

  async function demander(evenement: SyntheticEvent<HTMLFormElement>) {
    evenement.preventDefault();
    const email = String(new FormData(evenement.currentTarget).get("email")).trim();
    if (!/^\S+@\S+\.\S+$/.test(email)) return setErreur(MESSAGES.email);
    try {
      await api.demanderLien(email);
      setEtat("envoye");
    } catch (e) {
      setErreur(e instanceof ErreurApi ? (e.champs.email ?? e.message) : "Réessaie dans quelques minutes.");
    }
  }

  return (
    <>
      <EnTete />
      <main className={styles.page}>
        {etat === "ouverture" && (
          <p role="status" className={styles.texte}>
            On t’ouvre la porte…
          </p>
        )}
        {etat === "formulaire" && (
          <>
            <h1 className={styles.titre}>Entre sur JobBip IA</h1>
            <p className={styles.texte}>
              Écris ton adresse mail. On t’envoie un lien pour entrer, sans mot de passe.
            </p>
            <form
              onSubmit={demander}
              onChange={() => setErreur(undefined)}
              noValidate
              className={styles.formulaire}
            >
              <Champ
                id="email"
                name="email"
                nom="Ton adresse mail"
                type="email"
                autoComplete="email"
                erreur={erreur}
              />
              <button type="submit" className={`${communs.or} ${styles.large}`}>
                Recevoir mon lien
              </button>
            </form>
            <Link href="/aida" prefetch={false}>
              Chercher avec Aïda
            </Link>
          </>
        )}
        {etat === "envoye" && (
          <div role="status" className={styles.formulaire}>
            <h1 className={styles.titre}>Regarde tes mails</h1>
            <p className={styles.texte}>
              Si cette adresse est bonne, un lien de connexion vient d’y être envoyé. Il marche pendant 15
              minutes.
            </p>
          </div>
        )}
      </main>
    </>
  );
}
