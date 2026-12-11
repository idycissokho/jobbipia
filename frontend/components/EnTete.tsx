import Link from "next/link";

import communs from "./commun.module.css";
import styles from "./EnTete.module.css";
import { Logo } from "./Logo";

/** Sur l'accueil, le menu de la page ; ailleurs, les écrans de la personne connectée. */
export function EnTete({ accueil = false, connecte = false }: { accueil?: boolean; connecte?: boolean }) {
  return (
    <header className={styles.entete}>
      <div className={`${styles.contenu} ${connecte ? styles.large : ""}`}>
        <Link href="/" className={styles.marque}>
          <Logo taille={40} />
          JobBip IA
        </Link>
        {accueil && (
          <>
            <nav aria-label="Menu" className={styles.menu}>
              <a href="#comparer">Comment il choisit</a>
              <a href="#sites">Les sites</a>
              <a href="#questions">Questions</a>
            </nav>
            <a href="#alerte" className={`${communs.bouton} ${styles.action}`}>
              Créer mon alerte
            </a>
          </>
        )}
        {connecte && (
          <nav aria-label="Menu" className={styles.menu}>
            <Link href="/offres">Mes offres</Link>
            <Link href="/profil">Mon alerte</Link>
          </nav>
        )}
      </div>
    </header>
  );
}
