import Link from "next/link";

import styles from "./EnTete.module.css";
import { Logo } from "./Logo";

/** L'en-tête des écrans ; avec `connecte`, le menu de la personne connectée. */
export function EnTete({ connecte = false }: { connecte?: boolean }) {
  return (
    <header className={styles.entete}>
      <div className={`${styles.contenu} ${connecte ? styles.large : ""}`}>
        <Link href="/" className={styles.marque}>
          <Logo taille={40} />
          JobBip IA
        </Link>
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
