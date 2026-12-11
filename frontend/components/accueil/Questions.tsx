import { Icone } from "../Icones";
import styles from "./accueil.module.css";

const QUESTIONS = [
  [
    "D’où viennent les offres ?",
    "De sites d’emploi et de sites officiels du Sénégal. Chaque offre garde le lien vers l’annonce d’origine, pour que tu puisses la vérifier.",
  ],
  [
    "Est-ce que JobBip IA postule à ma place ?",
    "Non. On t’envoie l’offre, et c’est toi qui décides de postuler, sur le site ou à l’adresse indiqués dans l’annonce.",
  ],
  [
    "Combien de messages vais-je recevoir ?",
    "Un seul par jour au maximum, et seulement s’il y a une offre pour toi.",
  ],
  [
    "Comment repérer une fausse offre ?",
    "Un vrai recruteur ne te demande jamais d’argent. L’agent écarte les annonces qui en demandent, et tu peux signaler celles qui te semblent louches.",
  ],
  [
    "Que deviennent mes informations ?",
    "Elles servent à chercher tes offres. Tu peux les corriger ou tout supprimer quand tu veux.",
  ],
];

export function Questions() {
  return (
    <section id="questions">
      <div className={`${styles.largeur} ${styles.questions}`}>
        <h2 className={styles.h2}>Tu te demandes peut-être</h2>
        <div>
          {QUESTIONS.map(([question, reponse]) => (
            <details key={question}>
              <summary>
                {question}
                <span>
                  <Icone nom="bas" taille={24} />
                </span>
              </summary>
              <p className={styles.gris}>{reponse}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
