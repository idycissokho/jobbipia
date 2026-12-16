"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useCallback, useEffect, useReducer, useRef, useState } from "react";

import { api, ErreurApi, type Offre, type Offres } from "@/lib/api";
import { METIERS } from "@/lib/choix";
import {
  type Action,
  avancer,
  champ,
  type Choix,
  choix,
  DEBUT,
  type Message,
  mission,
  recherche,
} from "@/lib/discussion";

import styles from "./aida.module.css";
import { CarteOffre, OffreAida } from "./CarteOffre";
import { FluxEnDirect } from "./FluxEnDirect";
import { Picto } from "./Picto";
import { Portrait } from "./Portrait";

const ECRIT = 1100; // ms : le temps qu'Aïda « écrit » avant de répondre
const REESSAYER = "Réessaie dans quelques minutes.";
type Vue = "discussion" | "travail" | "offre";
type Trouve = { offres: Offres } | { erreur: string };

/** Le message d'un champ refusé s'il y en a un, sinon celui de l'API. */
const message = (erreur: unknown) =>
  erreur instanceof ErreurApi ? (Object.values(erreur.champs)[0] ?? erreur.message) : REESSAYER;

/** La page /aida : Aïda pose ses questions, cherche en direct, montre 3 offres et propose WhatsApp. */
export function Discussion() {
  const router = useRouter();
  const [etat, dispatch] = useReducer(avancer, DEBUT);
  const [vus, setVus] = useState(DEBUT.journal.length);
  const [attente, setAttente] = useState(false);
  const [vue, setVue] = useState<Vue>("discussion");
  const [offre, setOffre] = useState<Offre | null>(null);
  const [travailFini, setTravailFini] = useState(false);
  const [texte, setTexte] = useState("");
  const [toast, setToast] = useState(false);
  const trouve = useRef<Promise<Trouve> | null>(null);
  const saisie = useRef<HTMLInputElement>(null);
  const minuteurToast = useRef<ReturnType<typeof setTimeout>>(undefined);

  // Une personne déjà connectée retrouve ses offres.
  useEffect(() => {
    api
      .estConnecte()
      .then((oui) => oui && router.replace("/offres"))
      .catch(() => undefined);
  }, [router]);

  // Les réponses de la personne s'affichent tout de suite, celles d'Aïda après un temps d'écriture.
  useEffect(() => {
    const total = etat.journal.length;
    if (vus >= total) return;
    let n = vus;
    while (n < total && etat.journal[n]?.de === "moi") n++;
    const id = setTimeout(() => setVus(n > vus ? n : total), n > vus ? 0 : ECRIT);
    return () => clearTimeout(id);
  }, [vus, etat.journal]);

  const ecrit = attente || vus < etat.journal.length;
  const ouvert = ecrit ? null : champ(etat);
  useEffect(() => {
    if (ouvert && vue === "discussion") saisie.current?.focus();
  }, [ouvert, vue]);
  useEffect(() => () => clearTimeout(minuteurToast.current), []);

  function jouer(action: Action) {
    const suite = avancer(etat, action);
    dispatch(action);
    if (suite.etape === "recherche" && etat.etape !== "recherche") lancer(suite);
    if (suite.etape === "envoi" && etat.etape !== "envoi") envoyer(suite);
  }

  function lancer(suite: typeof etat) {
    const criteres = recherche(suite);
    if (!criteres) return;
    trouve.current = api.rechercher(criteres).then(
      (offres): Trouve => ({ offres }),
      (erreur: unknown): Trouve => ({ erreur: message(erreur) }),
    );
    setTravailFini(false);
    setVue("travail");
  }

  function envoyer(suite: typeof etat) {
    const corps = mission(suite);
    if (!corps) return;
    setAttente(true);
    api
      .confierMission(corps)
      .then((reglages) => dispatch({ type: "confirme", lien: reglages.lien_confirmation }))
      .catch((erreur: unknown) =>
        // 2xx dont la réponse est illisible : le compte existe, ne jamais le recréer
        dispatch(
          erreur instanceof ErreurApi && erreur.statut >= 200 && erreur.statut < 300
            ? { type: "confirme", lien: null }
            : { type: "echec", message: message(erreur) },
        ),
      )
      .finally(() => setAttente(false));
  }

  async function voirResultats() {
    setVue("discussion");
    setAttente(true);
    const resultat = await trouve.current;
    setAttente(false);
    if (!resultat) return;
    dispatch(
      "offres" in resultat
        ? { type: "resultats", total: resultat.offres.total, offres: resultat.offres.offres }
        : { type: "echec", message: resultat.erreur },
    );
  }

  function soumettre(evenement: FormEvent) {
    evenement.preventDefault();
    if (!ouvert) return;
    jouer({ type: ouvert, texte });
    setTexte("");
  }

  function bientot() {
    setToast(true);
    clearTimeout(minuteurToast.current);
    minuteurToast.current = setTimeout(() => setToast(false), 2600);
  }

  /** Pendant la recherche, revenir à la discussion montre ce qu'Aïda a trouvé : jamais une discussion bloquée. */
  function revenir() {
    if (vue === "travail" && etat.etape === "recherche") void voirResultats();
    else setVue("discussion");
  }

  const finir = useCallback(() => setTravailFini(true), []);
  const affiches = etat.journal.slice(0, vus);
  const boutons = ecrit ? [] : choix(etat);
  const statut =
    vue === "travail"
      ? travailFini
        ? "a fini sa recherche"
        : "cherche pour toi…"
      : ecrit
        ? "écrit…"
        : "en ligne";

  return (
    <div className={styles.page}>
      <div className={styles.colonne}>
        <header className={styles.entete}>
          {vue === "discussion" ? (
            <Link href="/" className={styles.retour} aria-label="Retour à l’accueil">
              <Picto nom="retour" taille={22} />
            </Link>
          ) : (
            <button
              type="button"
              className={styles.retour}
              aria-label="Retour à la discussion"
              onClick={revenir}
            >
              <Picto nom="retour" taille={22} />
            </button>
          )}
          <span className={styles.visage}>
            <Portrait taille={44} />
            <span className={styles.enLigne} />
          </span>
          <span className={styles.qui}>
            <span className={styles.nom}>
              <strong>Aïda</strong>
              <span className={styles.agent}>Agent IA</span>
            </span>
            <span className={styles.statut}>{statut}</span>
          </span>
        </header>

        {vue === "travail" && (
          <main className={styles.travail}>
            <h1 className={styles.cache}>Aïda cherche pour toi</h1>
            <FluxEnDirect
              surFin={finir}
              mission={`${etat.metier ? METIERS[etat.metier] : ""} · ${etat.ville ?? "Partout au Sénégal"} · pour ${etat.prenom}`}
            />
            {travailFini && (
              <div className={styles.suite}>
                <button type="button" className={styles.boutonOr} onClick={() => void voirResultats()}>
                  Voir ce que j’ai trouvé <Picto nom="fleche" taille={20} />
                </button>
              </div>
            )}
          </main>
        )}

        {vue === "offre" && offre && <OffreAida offre={offre} retour={() => setVue("discussion")} />}

        {vue === "discussion" && (
          <>
            <main className={styles.fil}>
              <h1 className={styles.cache}>Discussion avec Aïda</h1>
              <div className={styles.messages} role="log" aria-live="polite" aria-label="Messages">
                <p className={styles.jour}>Aujourd’hui</p>
                {affiches.map((m, i) => (
                  <Bulle
                    key={i}
                    message={m}
                    avatar={m.de === "aida" && affiches[i + 1]?.de !== "aida"}
                    voir={(o) => {
                      setOffre(o);
                      setVue("offre");
                    }}
                  />
                ))}
                {ecrit && (
                  <div className={styles.ligneAida}>
                    <span className={styles.avatar}>
                      <Portrait taille={28} />
                    </span>
                    <p className={`${styles.aida} ${styles.ecrit}`}>
                      <span className={styles.cache}>Aïda écrit</span>
                      <span className={styles.pt} />
                      <span className={styles.pt} />
                      <span className={styles.pt} />
                    </p>
                  </div>
                )}
              </div>
            </main>
            <div className={styles.bas}>
              {boutons.length > 0 && (
                <div className={`${styles.choix} ${boutons.length > 8 ? styles.longue : ""}`}>
                  {boutons.map((c) => (
                    <Bouton
                      key={c.valeur}
                      choix={c}
                      choisir={() => jouer({ type: "choix", valeur: c.valeur })}
                    />
                  ))}
                </div>
              )}
              <form className={styles.saisie} onSubmit={soumettre}>
                <label htmlFor="reponse" className={styles.cache}>
                  {ouvert === "numero" ? "Ton numéro WhatsApp" : "Ton prénom"}
                </label>
                <input
                  id="reponse"
                  ref={saisie}
                  type={ouvert === "numero" ? "tel" : "text"}
                  inputMode={ouvert === "numero" ? "tel" : "text"}
                  autoComplete={ouvert === "numero" ? "tel-national" : "given-name"}
                  value={texte}
                  onChange={(e) => setTexte(e.target.value)}
                  placeholder={
                    ouvert === "prenom"
                      ? "Écris ton prénom…"
                      : ouvert === "numero"
                        ? "77 123 45 67"
                        : boutons.length
                          ? "Choisis une réponse"
                          : "Aïda écrit…"
                  }
                  disabled={!ouvert}
                  maxLength={40}
                />
                <button
                  type="button"
                  className={styles.micro}
                  aria-label="Parler à Aïda, bientôt"
                  onClick={bientot}
                >
                  <Picto nom="micro" taille={20} />
                </button>
                <button type="submit" className={styles.envoyer} aria-label="Envoyer" disabled={!ouvert}>
                  <Picto nom="envoi" taille={20} />
                </button>
              </form>
            </div>
          </>
        )}

        {/* toujours présent : un lecteur d'écran n'annonce que ce qui change dans une zone déjà là */}
        <div role="status" className={toast ? styles.toast : styles.cache}>
          {toast && (
            <>
              <Picto nom="micro" taille={22} />
              <span>Bientôt, tu pourras parler à Aïda à voix haute, en français ou en wolof.</span>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Bulle({ message, avatar, voir }: { message: Message; avatar: boolean; voir: (o: Offre) => void }) {
  if (message.de === "moi") return <p className={styles.moi}>{message.texte}</p>;
  if (message.de === "offres")
    return (
      <ul className={styles.offres} aria-label="Offres trouvées">
        {message.offres.map((o) => (
          <li key={o.id}>
            <CarteOffre offre={o} voir={() => voir(o)} />
          </li>
        ))}
      </ul>
    );
  return (
    <div className={styles.ligneAida}>
      <span className={styles.avatar} style={{ visibility: avatar ? "visible" : "hidden" }}>
        <Portrait taille={28} />
      </span>
      <p className={styles.aida}>{message.texte}</p>
    </div>
  );
}

function Bouton({ choix: c, choisir }: { choix: Choix; choisir: () => void }) {
  const classe = `${styles.puce} ${c.fort ? styles.fort : ""}`;
  if (c.lien?.startsWith("/"))
    return (
      <Link href={c.lien} className={classe}>
        {c.texte}
      </Link>
    );
  if (c.lien)
    return (
      <a href={c.lien} target="_blank" rel="noreferrer" className={classe}>
        {c.texte}
      </a>
    );
  return (
    <button type="button" className={classe} onClick={choisir}>
      {c.texte}
    </button>
  );
}
