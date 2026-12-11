"use client";

import Link from "next/link";
import { type SyntheticEvent, useRef, useState } from "react";

import { api, type Canal, ErreurApi, type Inscription } from "@/lib/api";
import { DIPLOMES, METIERS, PARTOUT, VILLES } from "@/lib/choix";
import { type Erreurs, valider } from "@/lib/inscription";

import { Champ, Erreur, Liste } from "../Champ";
import { ChoixCanal } from "../ChoixCanal";
import communs from "../commun.module.css";
import { Logo } from "../Logo";
import styles from "./accueil.module.css";

export function FormulaireAlerte() {
  const formulaire = useRef<HTMLFormElement>(null);
  const [canal, setCanal] = useState<Canal>("whatsapp");
  const [erreurs, setErreurs] = useState<Erreurs>({});
  const [envoi, setEnvoi] = useState(false);
  const [fini, setFini] = useState<Inscription | null>(null);

  function montrer(nouvelles: Erreurs) {
    setErreurs(nouvelles);
    // le premier champ à corriger, dans l'ordre de la page
    const champ = [...(formulaire.current?.elements ?? [])].find((e) => e.id in nouvelles);
    if (champ instanceof HTMLElement) champ.focus();
  }

  async function creer(evenement: SyntheticEvent<HTMLFormElement>) {
    evenement.preventDefault();
    const { corps, erreurs: trouvees } = valider(new FormData(evenement.currentTarget), canal);
    montrer(trouvees);
    if (!corps) return;
    setEnvoi(true);
    try {
      await api.inscrire(corps);
      setFini(corps);
    } catch (e) {
      const { champs, message } =
        e instanceof ErreurApi ? e : { champs: {}, message: "Réessaie dans quelques minutes." };
      montrer(Object.keys(champs).length ? champs : { envoi: message });
    } finally {
      setEnvoi(false);
    }
  }

  if (fini) return <Merci {...fini} />;
  return (
    <form
      ref={formulaire}
      onSubmit={creer}
      onChange={() => setErreurs({})}
      noValidate
      className={styles.formulaire}
    >
      <div className={communs.duo}>
        <Champ
          id="prenom"
          name="prenom"
          nom="Ton prénom"
          autoComplete="given-name"
          maxLength={40}
          erreur={erreurs.prenom}
        />
        <Liste
          id="metier"
          name="metier"
          nom="Métier ou domaine"
          vide="Choisis"
          choix={METIERS}
          erreur={erreurs.metier}
        />
      </div>
      <div className={communs.duo}>
        <Liste
          id="diplome"
          name="diplome"
          nom="Ton diplôme"
          vide="Je ne précise pas"
          choix={DIPLOMES}
          erreur={erreurs.diplome}
        />
        <Liste id="ville" name="ville" nom="Ta ville" vide={PARTOUT} choix={VILLES} erreur={erreurs.ville} />
      </div>
      <Champ
        id="annees_experience"
        name="annees_experience"
        nom="Tes années d’expérience"
        type="number"
        inputMode="numeric"
        min={0}
        max={60}
        aide="Écris 0 si tu débutes."
        erreur={erreurs.annees_experience}
      />
      <ChoixCanal
        canal={canal}
        choisir={(c) => {
          setCanal(c);
          setErreurs({});
        }}
      />
      {canal === "whatsapp" && (
        <Champ
          id="telephone"
          name="telephone"
          nom="Ton numéro WhatsApp"
          type="tel"
          autoComplete="tel"
          maxLength={30}
          erreur={erreurs.telephone}
        />
      )}
      <Champ
        id="email"
        name="email"
        nom="Ton adresse mail"
        type="email"
        autoComplete="email"
        aide={canal === "whatsapp" ? "Pour confirmer ton inscription et te connecter." : undefined}
        erreur={erreurs.email}
      />
      <div>
        <label className={styles.accord}>
          <input
            id="consentement"
            name="consentement"
            type="checkbox"
            aria-invalid={!!erreurs.consentement}
            aria-describedby={erreurs.consentement && "consentement-erreur"}
          />
          J’accepte que JobBip IA utilise ces informations pour me chercher des offres.
        </label>
        <Erreur id="consentement" texte={erreurs.consentement} />
      </div>
      <button type="submit" disabled={envoi} className={`${communs.or} ${styles.envoyer}`}>
        Créer mon alerte
      </button>
      <Erreur id="envoi" texte={erreurs.envoi} />
      <Link href="/connexion">J’ai déjà un compte</Link>
    </form>
  );
}

function Merci({ prenom, email, canal }: Inscription) {
  return (
    <div className={styles.merci} role="status">
      <span className={styles.pastille}>
        <Logo taille={60} />
      </span>
      <p className={styles.note2}>C’est noté, {prenom}.</p>
      <p className={styles.gris}>
        Ouvre le mail envoyé à <strong>{email}</strong> pour confirmer. Dès qu’une offre te correspond, on te
        bipe {canal === "whatsapp" ? "sur WhatsApp" : "par mail"}.
      </p>
    </div>
  );
}
