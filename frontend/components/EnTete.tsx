import styles from "./EnTete.module.css";
import { Logo } from "./Logo";

export function EnTete() {
  return (
    <header className={styles.entete}>
      <div className={styles.contenu}>
        <span className={styles.marque}>
          <Logo taille={40} />
          JobBip IA
        </span>
      </div>
    </header>
  );
}
