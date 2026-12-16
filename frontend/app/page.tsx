import Link from "next/link";

import styles from "@/components/aida/accueil.module.css";
import { FluxEnDirect } from "@/components/aida/FluxEnDirect";
import { type NomPicto, Picto } from "@/components/aida/Picto";
import { Portrait } from "@/components/aida/Portrait";
import { Logo } from "@/components/Logo";
import { SITES_LUS } from "@/lib/choix";

/** Pour l'instant `SITES_LUS` en compte deux : « Liggeybi et Expat-Dakar ». */
const SITES =
  SITES_LUS.length > 1 ? `${SITES_LUS.slice(0, -1).join(", ")} et ${SITES_LUS.at(-1)}` : SITES_LUS[0];

const CARTES: { picto: NomPicto; titre: string; texte: string }[] = [
  {
    picto: "globe",
    titre: "Elle lit les sites",
    texte: `${SITES}, chaque matin. Toi, tu n’ouvres plus dix onglets.`,
  },
  {
    picto: "bouclier",
    titre: "Elle trie pour toi",
    texte: "Mauvais métier, trop loin, argent demandé : écarté. Il ne reste que ce qui te ressemble.",
  },
  {
    picto: "bulle",
    titre: "Elle t’écrit sur WhatsApp",
    texte: "Le poste, la ville, la date limite, ton score et ce qui manque. Tu décides en un regard.",
  },
];

const REGLES: { picto: NomPicto; titre: string; texte: string }[] = [
  {
    picto: "globe",
    titre: "Annonces publiques",
    texte: "Elle ne lit que ce que les sites publient, et garde le lien vers l’annonce.",
  },
  {
    picto: "bouclier",
    titre: "Jamais d’argent",
    texte: "Une offre qui demande de payer un dossier ne t’arrive jamais.",
  },
  {
    picto: "horloge",
    titre: "Une fois par jour",
    texte: "Au plus un message par jour. Réponds STOP et elle arrête.",
  },
  {
    picto: "user",
    titre: "C’est toi qui décides",
    texte: "Elle ne postule jamais à ta place. Elle te montre, tu choisis.",
  },
];

/**
 * L'accueil d'Aïda (maquette `design/maquettes/aida/Accueil.dc.html`). Les boutons mènent à /aida (F25) ;
 * sans préchargement tant que cette page n'existe pas (sinon une 404 dans la console).
 */
export default function Accueil() {
  return (
    <>
      <div className={styles.nuit}>
        <header className={styles.entete}>
          <a href="#haut" className={styles.marque}>
            <Logo taille={34} fond="nuit" classeEtoile={styles.etoile} />
            <strong>JobBip IA</strong>
          </a>
          <nav aria-label="Sections" className={styles.nav}>
            <a href="#flux">Comment elle travaille</a>
            <a href="#regles">Ses règles</a>
          </nav>
          <Link href="/aida" prefetch={false} className={styles.boutonEntete}>
            Chercher avec Aïda
          </Link>
        </header>
      </div>

      <main>
        <div className={styles.nuit}>
          <section id="haut" className={styles.heros}>
            <div className={styles.accroche}>
              <span className={styles.etiquette}>
                <span className={styles.puce} />
                Agent IA · gratuit · sans inscription
              </span>
              <h1 className={styles.titre}>
                Ne cherche plus seul.
                <br />
                Aïda cherche un emploi pour toi.
              </h1>
              <p className={styles.chapeau}>
                Chaque matin, Aïda lit les offres des sites d’emploi du Sénégal, écarte les fausses, compare
                les autres à ton profil et t’écrit sur WhatsApp quand une offre te va. Tu n’as qu’à lui
                parler.
              </p>
              <div className={styles.actions}>
                <Link href="/aida" prefetch={false} className={styles.boutonOr}>
                  Chercher un emploi avec Aïda <Picto nom="fleche" taille={20} />
                </Link>
                <a href="#flux" className={styles.boutonCreux}>
                  La regarder travailler
                </a>
              </div>
            </div>
            <div className={styles.discussion} aria-label="Exemple de discussion avec Aïda" role="group">
              <div className={styles.qui}>
                <span className={styles.visage}>
                  <Portrait taille={48} />
                  <span className={styles.enLigne} />
                </span>
                <span className={styles.nom}>
                  <strong>Aïda</strong>
                  <span>Agent IA · en ligne</span>
                </span>
              </div>
              <p className={styles.elle}>Salut ! Moi c’est Aïda. Tu cherches quel travail ?</p>
              <p className={styles.toi}>Commercial, à Dakar</p>
              <p className={styles.elle}>
                C’est noté. Je lis les sites demain à 7 h et je t’écris dès qu’une offre te va.
              </p>
              <p className={`${styles.elle} ${styles.ecrit}`}>
                <span className={styles.cache}>Aïda écrit</span>
                <span className={styles.pt} />
                <span className={styles.pt} />
                <span className={styles.pt} />
              </p>
            </div>
          </section>

          <section id="flux" className={styles.flux}>
            <div className={styles.fluxTete}>
              <div className={styles.pile}>
                <span className={styles.surtitreNuit}>En direct, chaque matin à 7 h</span>
                <h2 className={styles.h2}>Regarde-la travailler.</h2>
              </div>
              <p className={styles.fluxTexte}>
                Chaque annonce passe par les mêmes étapes. Rien n’est caché : tu vois d’où vient l’offre et
                pourquoi Aïda la garde.
              </p>
            </div>
            <FluxEnDirect />
          </section>
        </div>

        <section className={styles.bloc}>
          <h2 className={`${styles.h2} ${styles.etroitTitre}`}>
            Le travail que tu faisais seul, Aïda le fait pour toi.
          </h2>
          <div className={styles.cartes}>
            {CARTES.map((c) => (
              <article key={c.titre} className={styles.carte}>
                <span className={styles.icone}>
                  <Picto nom={c.picto} taille={24} />
                </span>
                <h3>{c.titre}</h3>
                <p>{c.texte}</p>
              </article>
            ))}
          </div>
        </section>

        <section className={styles.sable}>
          <div className={styles.message}>
            <div className={styles.messageTexte}>
              <span className={styles.surtitre}>Son message, le matin</span>
              <h2 className={styles.h2}>Elle t’écrit comme une amie qui t’a trouvé une piste.</h2>
              <p>Un seul message par jour au plus, avec tout ce qu’il faut pour décider.</p>
            </div>
            <div className={styles.bip} role="group" aria-label="Exemple de message d’Aïda">
              <div className={styles.bipCorps}>
                <span className={styles.bipQui}>
                  <Portrait taille={32} />
                  <strong>JobBip IA · Aïda</strong>
                </span>
                <span className={styles.gras}>Bip ! Une offre pour toi, Awa.</span>
                <strong className={styles.poste}>Commercial terrain</strong>
                <span>
                  Exemple SARL, Dakar
                  <br />
                  Date limite : 20 décembre
                </span>
                <span>
                  Elle te correspond à <strong>82 %</strong>.
                  <br />
                  Il te manque : permis B.
                </span>
              </div>
              <div className={styles.bipBas}>
                <Link href="/aida" prefetch={false}>
                  Voir l’offre
                </Link>
              </div>
            </div>
          </div>
        </section>

        <section id="regles" className={styles.bloc}>
          <h2 className={styles.h2}>Ses règles. Elle ne les casse jamais.</h2>
          <div className={styles.regles}>
            {REGLES.map((r) => (
              <div key={r.titre} className={styles.regle}>
                <span className={styles.bronze}>
                  <Picto nom={r.picto} taille={24} />
                </span>
                <strong>{r.titre}</strong>
                <span>{r.texte}</span>
              </div>
            ))}
          </div>
        </section>

        <section className={styles.voixBloc}>
          <div className={styles.voix}>
            <span className={styles.micro}>
              <Picto nom="micro" taille={26} />
            </span>
            <div className={styles.voixTexte}>
              <strong>Bientôt : parle-lui à voix haute</strong>
              <span>
                Pas besoin d’écrire. Tu dis ce que tu cherches, en français ou en wolof, et Aïda s’en occupe.
              </span>
            </div>
            <span className={styles.bientot}>Bientôt</span>
          </div>
        </section>

        <section className={styles.appel}>
          <div className={styles.appelContenu}>
            <div className={styles.appelTexte}>
              <Portrait taille={72} />
              <h2 className={styles.h2Appel}>
                Aïda commence demain à 7 h.
                <br />
                Tu lui donnes ta mission ?
              </h2>
            </div>
            <Link href="/aida" prefetch={false} className={styles.boutonBrun}>
              Chercher un emploi avec Aïda <Picto nom="fleche" taille={20} />
            </Link>
          </div>
        </section>
      </main>

      <footer className={styles.pied}>
        <div>
          <span className={styles.marquePied}>
            <Logo taille={28} fond="nuit" classeEtoile={styles.etoile} />
            <strong>JobBip IA</strong>
          </span>
          <span>Les offres viennent de {SITES}. Chaque offre garde le lien vers son annonce.</span>
        </div>
      </footer>
    </>
  );
}
