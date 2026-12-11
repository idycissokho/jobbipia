"use client";

import Link from "next/link";
import { useState } from "react";

import { Erreur } from "@/components/Champ";
import communs from "@/components/commun.module.css";
import styles from "@/components/ecran.module.css";
import { EnTete } from "@/components/EnTete";
import { api, ErreurApi } from "@/lib/api";

/** Depuis un mail, sans connexion. Un bouton, et pas l'ouverture du lien : un antivirus ouvre les liens. */
export default function Arret() {
  const [fait, setFait] = useState(false);
  const [erreur, setErreur] = useState<string>();

  async function arreter() {
    const cle = new URLSearchParams(location.hash.slice(1)).get("cle");
    try {
      if (!cle) throw new ErreurApi(422, "");
      await api.arreterLesBips(cle);
      setFait(true);
    } catch (e) {
      const casse = e instanceof ErreurApi && e.statut === 422;
      setErreur(
        casse
          ? "Ce lien est incomplet. Tu peux arrêter les bips dans ton profil."
          : "Réessaie dans quelques minutes.",
      );
    }
  }

  return (
    <>
      <EnTete />
      <main className={styles.page}>
        {fait ? (
          <div role="status" className={styles.formulaire}>
            <h1 className={styles.titre}>C’est fait, on ne te bipe plus.</h1>
            <p className={styles.texte}>Tu peux reprendre quand tu veux, dans ton profil.</p>
          </div>
        ) : (
          <>
            <h1 className={styles.titre}>Ne plus recevoir de bips ?</h1>
            <p className={styles.texte}>Ton compte reste ouvert et tu peux toujours voir tes offres.</p>
            <button type="button" className={communs.bouton} onClick={arreter}>
              Arrêter les bips
            </button>
            <Erreur id="arret" texte={erreur} />
          </>
        )}
        <Link href="/profil">Mon profil</Link>
      </main>
    </>
  );
}
