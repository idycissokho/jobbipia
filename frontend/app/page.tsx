import { EnTete } from "@/components/EnTete";

import styles from "./page.module.css";

/** Page provisoire : la page d'accueil de la maquette arrive en F13. */
export default function Accueil() {
  return (
    <div className={styles.page}>
      <EnTete />
      <main className={styles.accroche}>
        <h1 className={styles.titre}>
          Une offre pour toi&nbsp;?
          <br />
          On te bipe.
        </h1>
        <p className={styles.texte}>JobBip IA n’est pas encore en ligne.</p>
      </main>
    </div>
  );
}
