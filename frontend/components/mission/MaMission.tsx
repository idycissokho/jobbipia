"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { CarteOffre, OffreAida } from "@/components/aida/CarteOffre";
import { FluxEnDirect } from "@/components/aida/FluxEnDirect";
import { Picto } from "@/components/aida/Picto";
import { Portrait } from "@/components/aida/Portrait";
import { Logo } from "@/components/Logo";
import { MenuBas } from "@/components/MenuBas";
import { useErreurs } from "@/components/useErreurs";
import { api, ErreurApi, type Offre, type Tableau } from "@/lib/api";
import { type Metier, METIERS, PARTOUT } from "@/lib/choix";
import { type Releve, releve } from "@/lib/flux";
import { apresRelance, resume } from "@/lib/maMission";
import { ONGLETS } from "@/lib/onglets";

import styles from "./maMission.module.css";

const REESSAYER = "Réessaie dans quelques minutes.";
const DEJA = "Tu as déjà relancé Aïda aujourd’hui. Reviens demain.";
type Vue = "tableau" | "travail" | "offre";
type Relance = { tableau: Tableau } | { erreur: unknown };

/** La page /mission : la mission en bref, la recherche du matin, « Relancer Aïda », les offres du jour (F28). */
export function MaMission() {
  const { attraper } = useErreurs();
  const [tableau, setTableau] = useState<Tableau>();
  const [passage, setPassage] = useState<Releve | null>(null);
  const [probleme, setProbleme] = useState("");
  const [vue, setVue] = useState<Vue>("tableau");
  const [offre, setOffre] = useState<Offre | null>(null);
  const [fini, setFini] = useState(false);
  const [parole, setParole] = useState<string | null>(null);
  const [refus, setRefus] = useState("");
  const [enCours, setEnCours] = useState(false);
  const relance = useRef<Promise<Relance> | null>(null);

  useEffect(() => {
    api
      .maMission()
      .then(setTableau)
      .catch((e: unknown) => {
        attraper(e);
        setProbleme(e instanceof ErreurApi ? e.message : REESSAYER);
      });
    api
      .activite()
      .then((a) => setPassage(releve(a)))
      .catch(() => setPassage(null)); // sans chiffres, rien n'est inventé
  }, [attraper]);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [vue]);

  function regarder(avecRelance: boolean) {
    setRefus("");
    setParole(null);
    setFini(false);
    // « Voir Aïda travailler » ne remplace jamais une relance qui attend sa réponse.
    if (avecRelance) {
      setEnCours(true);
      relance.current = api.relancer().then(
        (t): Relance => ({ tableau: t }),
        (erreur: unknown): Relance => ({ erreur }),
      );
    }
    setVue("travail");
  }

  /** Pendant le travail, revenir montre ce qu'Aïda a trouvé : jamais un écran bloqué. */
  async function voirResultats() {
    setVue("tableau");
    const attendue = relance.current;
    if (!attendue) return;
    const resultat = await attendue;
    if (relance.current !== attendue) return; // déjà montrée par un autre retour
    relance.current = null;
    setEnCours(false);
    if ("tableau" in resultat) {
      setTableau(resultat.tableau);
      setParole(apresRelance(resultat.tableau));
      return;
    }
    const e = resultat.erreur;
    if (e instanceof ErreurApi && e.statut === 401) return attraper(e);
    if (e instanceof ErreurApi && e.statut === 429) setTableau((t) => t && { ...t, relance_possible: false });
    setRefus(e instanceof ErreurApi ? e.message : REESSAYER);
  }

  const finir = useCallback(() => setFini(true), []);

  if (vue === "offre" && offre)
    return (
      <div className={styles.detail}>
        <OffreAida offre={offre} retour={() => setVue("tableau")} texteRetour="Retour à Ma mission" />
      </div>
    );

  if (vue === "travail" && tableau)
    return (
      <div className={styles.travail}>
        <header className={styles.barreTravail}>
          <button
            type="button"
            className={styles.retour}
            aria-label="Retour à Ma mission"
            onClick={() => void voirResultats()}
          >
            <Picto nom="retour" taille={22} />
          </button>
          <Portrait taille={36} />
          <span className={styles.qui}>
            <span className={styles.nom}>
              <strong>Aïda</strong>
              <span className={styles.agent}>Agent IA</span>
            </span>
            <span className={styles.statut}>{fini ? "a fini sa recherche" : "cherche pour toi…"}</span>
          </span>
        </header>
        <main className={styles.flux}>
          <h1 className={styles.cache}>Aïda cherche pour toi</h1>
          <FluxEnDirect
            surFin={finir}
            mission={`${METIERS[tableau.metier as Metier] ?? tableau.metier} · ${tableau.ville ?? PARTOUT} · pour ${tableau.prenom}`}
          />
          {fini && (
            <div className={styles.suite}>
              <button type="button" className={styles.boutonOr} onClick={() => void voirResultats()}>
                Voir ce que j’ai trouvé <Picto nom="fleche" taille={20} />
              </button>
            </div>
          )}
        </main>
      </div>
    );

  return (
    <div className={styles.page}>
      <header className={styles.entete}>
        <div className={styles.barre}>
          <Link href="/mission" className={styles.marque}>
            <Logo taille={26} fond="nuit" />
            <strong>JobBip IA</strong>
          </Link>
          <nav aria-label="Menu" className={styles.menu}>
            {ONGLETS.map((o) => (
              <Link
                key={o.chemin}
                href={o.chemin}
                aria-current={o.chemin === "/mission" ? "page" : undefined}
              >
                {o.nom}
              </Link>
            ))}
          </nav>
          <span className={styles.visage}>
            <Portrait taille={40} />
            <span className={styles.enLigne} />
          </span>
        </div>
      </header>

      <main className={styles.corps}>
        {!tableau ? (
          <p role={probleme ? "alert" : "status"} className={styles.chargement}>
            {probleme || "Chargement…"}
          </p>
        ) : (
          <>
            <div className={styles.intro}>
              <h1>Bonjour {tableau.prenom}. Voici ta mission.</h1>
              <p>
                <span>{resume(tableau)}</span>
                <span className={styles.point} aria-hidden="true">
                  {" · "}
                </span>
                <Link href="/profil" className={styles.modifier}>
                  Modifier
                </Link>
              </p>
            </div>
            <div className={styles.colonnes}>
              <aside className={styles.cote}>
                <section className={styles.recherche} aria-labelledby="recherche-titre">
                  <div className={styles.rechercheHaut}>
                    <Picto nom="eclair" taille={18} />
                    <h2 id="recherche-titre">Recherche de ce matin</h2>
                    {passage && <span className={styles.pastille}>Terminé · {passage.fin}</span>}
                  </div>
                  <div className={styles.chiffres}>
                    {passage && (
                      <>
                        <span>
                          <strong>{passage.lues}</strong>vérifiées
                        </span>
                        <span>
                          <strong>{passage.ecartees}</strong>écartées
                        </span>
                      </>
                    )}
                    <span>
                      <strong className={styles.pourToi}>{tableau.pour_toi}</strong>pour toi
                    </span>
                  </div>
                  <button type="button" className={styles.lienOr} onClick={() => regarder(false)}>
                    Voir Aïda travailler
                  </button>
                </section>
                <div className={styles.relance}>
                  <button
                    type="button"
                    className={styles.relancer}
                    disabled={!tableau.relance_possible || enCours}
                    onClick={() => regarder(true)}
                    aria-describedby="relance-note"
                  >
                    <Picto nom="relance" taille={20} />
                    Relancer Aïda
                  </button>
                  <span id="relance-note" className={styles.note}>
                    {tableau.relance_possible ? "Une fois par jour, sur les offres les plus récentes." : DEJA}
                  </span>
                  <p role="alert" className={refus && refus !== DEJA ? styles.refus : styles.cache}>
                    {refus !== DEJA && refus}
                  </p>
                </div>
              </aside>

              <section className={styles.offres} aria-labelledby="offres-titre">
                <h2 id="offres-titre">Tes offres du jour</h2>
                <div role="status" className={parole ? styles.parole : styles.cache}>
                  {parole && (
                    <>
                      <Portrait taille={32} />
                      <span>
                        <span className={styles.nom}>
                          <strong>Aïda</strong>
                          <span className={styles.agent}>Agent IA</span>
                        </span>
                        <span className={styles.bulle}>{parole}</span>
                      </span>
                    </>
                  )}
                </div>
                {tableau.offres.length ? (
                  <ul className={styles.grille} aria-label="Offres du jour">
                    {tableau.offres.map((o) => (
                      <li key={o.id}>
                        <CarteOffre
                          offre={o}
                          voir={() => {
                            setOffre(o);
                            setVue("offre");
                          }}
                        />
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className={styles.vide}>
                    Aucune offre avec ces critères. Choisis un autre contrat ou change tes critères.
                  </p>
                )}
                <Link href="/offres" className={styles.toutes}>
                  Voir toutes mes offres
                </Link>
              </section>
            </div>
          </>
        )}
      </main>
      <MenuBas />
    </div>
  );
}
