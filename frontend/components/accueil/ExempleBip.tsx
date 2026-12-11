"use client";

import { useState } from "react";

import type { Canal } from "@/lib/api";

import { Icone } from "../Icones";
import { Logo } from "../Logo";
import styles from "./accueil.module.css";

export function ExempleBip() {
  const [canal, setCanal] = useState<Canal>("whatsapp");
  return (
    <section className={styles.exemple}>
      <div className={styles.serre}>
        <div className={styles.gauche}>
          <h2 className={styles.h2}>Tu choisis où on te bipe.</h2>
          <p className={styles.texte}>
            Le message dit l’essentiel : le poste, la ville, la date limite, ton score et ce qui te manque.
            S’il n’y a rien pour toi, on ne t’écrit pas.
          </p>
          <div role="group" aria-label="Voir le message" className={styles.actions}>
            <button
              type="button"
              className={styles.canal}
              aria-pressed={canal === "whatsapp"}
              onClick={() => setCanal("whatsapp")}
            >
              <Icone nom="whatsapp" />
              WhatsApp
            </button>
            <button
              type="button"
              className={styles.canal}
              aria-pressed={canal === "email"}
              onClick={() => setCanal("email")}
            >
              <Icone nom="mail" />
              Mail
            </button>
          </div>
        </div>
        <div className={styles.apercu}>{canal === "whatsapp" ? <SurWhatsApp /> : <ParMail />}</div>
      </div>
    </section>
  );
}

function SurWhatsApp() {
  return (
    <div className={styles.bulle}>
      <p>
        Bip ! Bonjour Awa, une offre te correspond à <strong>82&nbsp;%</strong>.
      </p>
      <p>
        <strong className={styles.poste}>Stage, assistant comptable</strong>
        Cabinet Exemple Audit, Dakar
        <br />
        Jusqu’au 20 décembre
      </p>
      <p>Il te manque : logiciel Sage.</p>
      <span className={styles.voir}>Voir l’offre</span>
    </div>
  );
}

function ParMail() {
  return (
    <div className={styles.courrier}>
      <div className={styles.objet}>
        <Logo taille={52} fond="brun" />
        <span>
          <strong>JobBip IA</strong>
          <span>Pour toi : stage comptable à Dakar, 82 %</span>
        </span>
      </div>
      <div className={styles.corps}>
        <p>Bonjour Awa,</p>
        <p>
          J’ai trouvé une offre qui te correspond à <strong>82&nbsp;%</strong> : stage, assistant comptable,
          au Cabinet Exemple Audit. Tu as jusqu’au 20 décembre.
        </p>
        <p>Il te manque : logiciel Sage.</p>
        <span className={styles.voir}>Voir l’offre</span>
      </div>
    </div>
  );
}
