import Link from "next/link";

import styles from "@/components/accueil/accueil.module.css";
import { Comparaison } from "@/components/accueil/Comparaison";
import { ExempleBip } from "@/components/accueil/ExempleBip";
import { FormulaireAlerte } from "@/components/accueil/FormulaireAlerte";
import { Questions } from "@/components/accueil/Questions";
import { Tri } from "@/components/accueil/Tri";
import communs from "@/components/commun.module.css";
import { EnTete } from "@/components/EnTete";
import { Logo } from "@/components/Logo";
import { SITES_LUS } from "@/lib/choix";

export default function Accueil() {
  return (
    <>
      <EnTete accueil />
      <main>
        <section className={styles.accroche}>
          <div>
            <h1 className={styles.titre}>
              Une offre pour toi&nbsp;?
              <br />
              On te bipe.
            </h1>
            <div className={styles.bas}>
              <p className={styles.texte}>
                JobBip IA lit chaque jour les offres d’emploi publiées au Sénégal. Il t’envoie seulement
                celles qui te correspondent, sur WhatsApp ou par mail.
              </p>
              <div className={styles.actions}>
                <a href="#alerte" className={communs.bouton}>
                  Créer mon alerte
                </a>
                <Link href="/offres" className={communs.discret}>
                  Voir des offres
                </Link>
              </div>
            </div>
          </div>
        </section>
        <Tri />
        <Comparaison />
        <ExempleBip />
        <section id="sites">
          <div className={`${styles.largeur} ${styles.sites}`}>
            <p className={styles.gris}>L’agent les lit, pour que tu n’aies plus à les ouvrir.</p>
            <h2 className={communs.cache}>Les sites lus</h2>
            <ul>
              {SITES_LUS.map((site) => (
                <li key={site}>{site}</li>
              ))}
            </ul>
          </div>
        </section>
        <section id="alerte" className={styles.alerte}>
          <div className={styles.serre}>
            <div>
              <h2 className={styles.h2}>Dis-nous ce que tu cherches.</h2>
              <p className={styles.texte}>
                Tu réponds une seule fois. Ensuite, l’agent cherche chaque jour à ta place.
              </p>
            </div>
            <div className={styles.carte}>
              <FormulaireAlerte />
            </div>
          </div>
        </section>
        <Questions />
      </main>
      <footer className={styles.pied}>
        <div>
          <span className={styles.marque}>
            <Logo taille={40} />
            JobBip IA
          </span>
          <p>JobBip IA n’est pas encore en ligne.</p>
          <a href="#alerte" className={communs.bouton}>
            Créer mon alerte
          </a>
        </div>
      </footer>
    </>
  );
}
