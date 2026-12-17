"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useRef, useState } from "react";

import { Picto } from "@/components/aida/Picto";
import { Portrait } from "@/components/aida/Portrait";
import { Logo } from "@/components/Logo";
import { api, ErreurApi } from "@/lib/api";
import { CONTRATS } from "@/lib/choix";
import {
  apresLecture,
  avecExperience,
  type Brouillon,
  codeDuLien,
  contratsChoisis,
  DEBUT,
  DIPLOMES_SIMPLES,
  type Etape,
  erreurs as erreursDe,
  etapeAReprendre,
  HEURES,
  LISTE_CONTRATS,
  mission,
  precedente,
  remplirSoiMeme,
  sansAccord,
  SEUILS,
  suivante,
  TRANCHES,
} from "@/lib/etapes";
import { type Erreurs, MESSAGES } from "@/lib/inscription";

import { ChampMetier } from "./ChampMetier";
import { ChampVille } from "./ChampVille";
import { Compris, Debut, LectureEnCours } from "./Cv";
import styles from "./etapes.module.css";

const REESSAYER = "Réessaie dans quelques minutes.";
const NOMS: [Etape, string][] = [
  ["profil", "Profil"],
  ["mission", "Mission"],
  ["compte", "Compte"],
];
const PAROLE_CV = {
  choix:
    "Pour chercher à ta place, je dois connaître ton profil. Le plus rapide : donne-moi ton CV, je remplis tout.",
  compris: "Voici ce que j’ai compris. Corrige si je me trompe : rien n’est gardé sans ton accord.",
};
const PAROLE: Record<Exclude<Etape, "code">, string> = {
  profil: "Dis-moi ce que tu cherches, avec tes mots : « chauffeur », « caissière »…",
  mission: "Maintenant, ta mission : ce que je cherche pour toi, et quand je t’écris.",
  compte: "Dernière étape. Ton numéro WhatsApp suffit : pas de mot de passe, pas de mail.",
};

/** La page /commencer : Profil, Mission, Compte, puis le code à envoyer sur WhatsApp (ADR 0007). */
export function Etapes() {
  const router = useRouter();
  const [b, setB] = useState<Brouillon>(DEBUT);
  const [refus, setRefus] = useState<Erreurs>({});
  const [probleme, setProbleme] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [lien, setLien] = useState<string | null>(null);
  const [aFocaliser, setAFocaliser] = useState(0);
  const [cvPerdu, setCvPerdu] = useState(false);
  const [nomDuCv, setNomDuCv] = useState("");
  const formulaire = useRef<HTMLFormElement>(null);
  const lecture = useRef<AbortController | null>(null);

  // Une personne déjà connectée retrouve ses offres.
  useEffect(() => {
    api
      .estConnecte()
      .then((oui) => oui && router.replace("/mission"))
      .catch(() => undefined);
  }, [router]);

  // Le choix du CV ne s'affiche que si Aïda peut le lire (Gemini et la clé des fichiers configurés).
  useEffect(() => {
    api
      .lectureCv()
      .then(({ disponible }) => {
        if (!disponible) return;
        setB((avant) => {
          const intact = avant.etape === "profil" && !avant.metierTexte && avant.ville === undefined;
          return {
            ...avant,
            cvPossible: true,
            ...(intact && avant.annees === null ? { ecran: "choix" } : {}),
          };
        });
      })
      .catch(() => undefined); // sans réponse, on remplit à la main
  }, []);

  // Le bouton retour du téléphone ramène à l'étape d'avant, sans quitter la page.
  useEffect(() => {
    const revenir = () => {
      lecture.current?.abort();
      setRefus({});
      setProbleme("");
      setB((avant) => precedente(avant));
    };
    window.addEventListener("popstate", revenir);
    return () => window.removeEventListener("popstate", revenir);
  }, []);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [b.etape, b.ecran]);

  const changer = (change: Partial<Brouillon>) => {
    setB((avant) => {
      const apres = { ...avant, ...change };
      return change.accordCv === false ? sansAccord(apres) : apres;
    });
    setRefus((avant) => {
      const reste = { ...avant };
      for (const champ of Object.keys(change)) delete reste[champ === "annees" ? "experience" : champ];
      if ("metierTexte" in change) delete reste.metier;
      if ("heure" in change) delete reste.heure_bip;
      return reste;
    });
  };

  function avancer(suite: Brouillon) {
    window.history.pushState(null, "");
    setRefus({});
    setProbleme("");
    setB(suite);
  }

  function montrer(champs: Erreurs) {
    setRefus(champs);
    setAFocaliser((n) => n + 1);
  }

  // le premier champ à corriger reçoit le focus, une fois l'écran à jour (l'étape a pu changer)
  useEffect(() => {
    if (!aFocaliser) return;
    formulaire.current
      ?.querySelector<HTMLElement>("[aria-invalid='true'], [data-refuse='true'] input")
      ?.focus();
  }, [aFocaliser]);

  /** Le CV part seulement avec l'accord ; pendant la lecture, rien n'est gardé, même pas dans le téléphone. */
  function lire(fichier: File) {
    if (!b.accordCv) return montrer({ accordCv: MESSAGES.consentement });
    const controle = new AbortController();
    lecture.current = controle;
    setNomDuCv(fichier.name);
    avancer({ ...b, ecran: "lecture" });
    api
      .lireCv(fichier, controle.signal)
      .then((lu) => setB((avant) => (avant.ecran === "lecture" ? apresLecture(avant, lu, fichier) : avant)))
      .catch((erreur: unknown) => {
        if (controle.signal.aborted) return;
        setB((avant) => (avant.ecran === "lecture" ? { ...avant, ecran: "choix" } : avant));
        setProbleme(erreur instanceof ErreurApi ? (erreur.champs.fichier ?? erreur.message) : REESSAYER);
      });
  }

  function annulerLaLecture() {
    lecture.current?.abort();
    setProbleme("");
    setB((avant) => ({ ...avant, ecran: "saisie" }));
  }

  function soumettre(evenement: FormEvent) {
    evenement.preventDefault();
    if (envoi) return;
    const champs = erreursDe(b);
    if (Object.keys(champs).length) {
      // ce qu'Aïda a compris se corrige dans la saisie ; la ville se choisit sur place
      const ailleurs = b.ecran === "compris" && Object.keys(champs).some((c) => c !== "ville");
      if (ailleurs) setB((avant) => ({ ...avant, ecran: "saisie" }));
      return montrer(champs);
    }
    if (b.etape !== "compte") return avancer(suivante(b));
    const corps = mission(b);
    if (!corps) return;
    setEnvoi(true);
    setProbleme("");
    api
      .confierMission(corps)
      .then((reglages) => {
        setLien(reglages.lien_confirmation);
        if (b.cv) api.garderCv(b.cv).catch(() => setCvPerdu(true));
        avancer(suivante(b));
      })
      .catch((erreur: unknown) => {
        if (erreur instanceof ErreurApi && erreur.statut >= 200 && erreur.statut < 300) {
          avancer(suivante(b)); // le compte existe, sa réponse est illisible : ne jamais le recréer
        } else if (erreur instanceof ErreurApi && Object.keys(erreur.champs).length) {
          // un champ d'une étape d'avant : on y retourne pour le corriger
          const etape = etapeAReprendre(Object.keys(erreur.champs));
          const { annees_experience, ...autres } = erreur.champs;
          if (etape !== "compte") setB((avant) => ({ ...avant, etape }));
          montrer(annees_experience ? { ...autres, experience: annees_experience } : autres);
          setProbleme(Object.values(erreur.champs)[0] ?? REESSAYER);
        } else {
          setProbleme(erreur instanceof ErreurApi ? erreur.message : REESSAYER);
        }
      })
      .finally(() => setEnvoi(false));
  }

  if (b.etape === "code")
    return <Code prenom={mission({ ...b, etape: "compte" })?.prenom ?? ""} lien={lien} cvPerdu={cvPerdu} />;

  const rang = NOMS.findIndex(([e]) => e === b.etape);
  return (
    <div className={styles.page}>
      <header className={styles.entete}>
        <div className={styles.barre}>
          {b.etape === "profil" && (!b.cvPossible || b.ecran === "choix") ? (
            <Link href="/" className={styles.retour} aria-label="Retour à l’accueil">
              <Picto nom="retour" taille={22} />
            </Link>
          ) : (
            <button
              type="button"
              className={styles.retour}
              aria-label="Étape précédente"
              onClick={() => window.history.back()}
            >
              <Picto nom="retour" taille={22} />
            </button>
          )}
          <span className={styles.marque}>
            <Logo taille={26} fond="nuit" />
            <strong>JobBip IA</strong>
          </span>
          <ol aria-label="Étapes" className={styles.pas}>
            {NOMS.map(([etape, nom], i) => (
              <li
                key={etape}
                aria-current={i === rang ? "step" : undefined}
                className={i < rang ? styles.fait : i === rang ? styles.actif : undefined}
              >
                <span className={styles.trait} />
                <span className={styles.rond}>{i < rang ? <Picto nom="check" taille={14} /> : i + 1}</span>
                {nom}
                {i < rang && <span className={styles.cache}> (fait)</span>}
              </li>
            ))}
          </ol>
          <span className={styles.compteur}>Étape {rang + 1} sur 3</span>
        </div>
      </header>

      <main
        className={`${styles.corps} ${b.etape === "profil" && b.ecran === "lecture" ? styles.corpsLecture : ""}`}
      >
        <aside className={styles.aida}>
          <span className={styles.visage}>
            <Portrait taille={88} />
          </span>
          <span className={styles.bulle}>
            <span className={styles.nom}>
              <strong>Aïda</strong>
              <span className={styles.agent}>Agent IA</span>
            </span>
            <p>
              {b.etape === "profil" && b.cvPossible && (b.ecran === "choix" || b.ecran === "compris")
                ? PAROLE_CV[b.ecran]
                : PAROLE[b.etape]}
            </p>
          </span>
        </aside>

        {b.etape === "profil" && b.ecran === "lecture" ? (
          <LectureEnCours nom={nomDuCv} annuler={annulerLaLecture} />
        ) : (
          <form
            ref={formulaire}
            className={`${styles.formulaire} ${b.etape === "profil" && b.ecran === "choix" ? styles.auChoix : ""}`}
            onSubmit={soumettre}
            noValidate
          >
            {!(b.etape === "profil" && b.ecran === "choix") && (
              <h1 className={styles.cache}>
                {b.ecran === "compris" && b.etape === "profil" ? "Ce qu’Aïda a compris" : NOMS[rang]?.[1]}
              </h1>
            )}
            {b.etape === "profil" && b.ecran === "choix" && (
              <Debut
                b={b}
                refus={refus}
                changer={changer}
                lire={lire}
                aLaMain={() => avancer(remplirSoiMeme(b))}
              />
            )}
            {b.etape === "profil" && b.ecran === "compris" && (
              <Compris
                b={b}
                refus={refus}
                changer={changer}
                corriger={() => avancer({ ...b, ecran: "saisie" })}
              />
            )}
            {b.etape === "profil" && (b.ecran === "saisie" || b.ecran === "choix") && (
              <div className={b.ecran === "choix" ? styles.saisieBureau : undefined}>
                <Profil b={b} refus={refus} changer={changer} />
              </div>
            )}
            {b.etape === "mission" && <Mission b={b} refus={refus} changer={changer} />}
            {b.etape === "compte" && <Compte b={b} refus={refus} changer={changer} />}
            <div className={styles.bas}>
              <p role="alert" className={probleme ? styles.probleme : styles.cache}>
                {probleme}
              </p>
              <button type="submit" className={styles.bouton} disabled={envoi}>
                {b.etape === "compte"
                  ? envoi
                    ? "Création…"
                    : "Créer mon compte"
                  : b.etape === "profil" && b.ecran === "compris"
                    ? "C’est bon, continuer"
                    : "Continuer"}
                <Picto nom="fleche" taille={20} />
              </button>
            </div>
          </form>
        )}
      </main>
    </div>
  );
}

type Partie = { b: Brouillon; refus: Erreurs; changer: (change: Partial<Brouillon>) => void };

function Profil({ b, refus, changer }: Partie) {
  return (
    <div className={styles.grille}>
      <ChampMetier
        texte={b.metierTexte}
        metier={b.metier}
        erreur={refus.metier}
        ecrire={(texte) => changer({ metierTexte: texte, metier: null })}
        choisir={(texte, metier) => changer({ metierTexte: texte, metier })}
      />
      <ChampVille ville={b.ville} erreur={refus.ville} choisir={(ville) => changer({ ville })} />
      <Choix
        nom="experience"
        titre="Ton expérience"
        erreur={refus.experience}
        options={TRANCHES.map((t) => ({ valeur: String(t.annees), texte: t.texte }))}
        choisie={b.annees === null ? null : String(b.annees)}
        choisir={(v) => changer(avecExperience(b, Number(v)))}
      />
      <Choix
        nom="diplome"
        titre="Ton plus haut diplôme"
        erreur={refus.diplome}
        options={DIPLOMES_SIMPLES.map((d) => ({ valeur: d.code, texte: d.texte }))}
        choisie={b.diplome}
        choisir={(v) => changer({ diplome: v as Brouillon["diplome"] })}
      />
    </div>
  );
}

function Mission({ b, refus, changer }: Partie) {
  return (
    <div className={styles.pile}>
      <fieldset className={styles.groupe} aria-describedby={refus.contrats ? "contrats-erreur" : undefined}>
        <legend>Quels contrats ?</legend>
        <div className={styles.puces}>
          {LISTE_CONTRATS.map((c) => {
            const oui = b.contrats.includes(c);
            return (
              <label key={c} className={`${styles.puce} ${oui ? styles.choisie : ""}`}>
                <input
                  type="checkbox"
                  className={styles.cache}
                  checked={oui}
                  onChange={() =>
                    changer({ contrats: contratsChoisis(b.contrats, c), contratsTouches: true })
                  }
                  aria-invalid={refus.contrats ? true : undefined}
                />
                {oui && <Picto nom="check" taille={16} />}
                {CONTRATS[c]}
              </label>
            );
          })}
        </div>
        <Erreur id="contrats-erreur" texte={refus.contrats} />
      </fieldset>
      <fieldset className={styles.groupe}>
        <legend>Bipe-moi à partir de</legend>
        <div className={styles.seuils}>
          {SEUILS.map((s) => (
            <label key={s} className={`${styles.case} ${b.seuil === s ? styles.choisie : ""}`}>
              <input
                type="radio"
                name="seuil"
                className={styles.cache}
                checked={b.seuil === s}
                onChange={() => changer({ seuil: s })}
              />
              {s} %
            </label>
          ))}
        </div>
        <p className={styles.note}>
          Plus c’est haut, moins je t’écris, mais pour des offres qui te vont mieux. Les autres restent dans
          Ma mission.
        </p>
      </fieldset>
      <fieldset className={styles.groupe} aria-describedby={refus.heure_bip ? "heure-erreur" : undefined}>
        <legend>À quelle heure je t’écris ?</legend>
        <div className={styles.heures}>
          {HEURES.map((h) => (
            <label key={h.heure} className={`${styles.case} ${b.heure === h.heure ? styles.choisie : ""}`}>
              <input
                type="radio"
                name="heure"
                className={styles.cache}
                checked={b.heure === h.heure}
                onChange={() => changer({ heure: h.heure })}
              />
              <strong>{h.heure} h</strong>
              <span>{h.legende}</span>
            </label>
          ))}
        </div>
        <Erreur id="heure-erreur" texte={refus.heure_bip} />
        <p className={styles.note}>
          <Picto nom="bulle" taille={16} />
          Un message par jour au plus, sur WhatsApp.
        </p>
      </fieldset>
    </div>
  );
}

function Compte({ b, refus, changer }: Partie) {
  return (
    <div className={styles.pile}>
      <div className={styles.champ}>
        <label htmlFor="prenom">Ton prénom</label>
        <span className={`${styles.boite} ${refus.prenom ? styles.refuse : ""}`}>
          <Picto nom="user" taille={18} />
          <input
            id="prenom"
            value={b.prenom}
            onChange={(e) => changer({ prenom: e.target.value })}
            autoComplete="given-name"
            maxLength={40}
            aria-invalid={refus.prenom ? true : undefined}
            aria-describedby={refus.prenom ? "prenom-erreur" : "prenom-aide"}
          />
        </span>
        <span id="prenom-aide" className={styles.aide}>
          Aïda l’utilise pour te saluer.
        </span>
        <Erreur id="prenom-erreur" texte={refus.prenom} />
      </div>
      <div className={styles.champ}>
        <label htmlFor="telephone">Ton numéro WhatsApp</label>
        <span className={`${styles.boite} ${styles.numero} ${refus.telephone ? styles.refuse : ""}`}>
          <span className={styles.indicatif}>+221</span>
          <input
            id="telephone"
            type="tel"
            inputMode="tel"
            autoComplete="tel-national"
            placeholder="77 123 45 67"
            value={b.telephone}
            onChange={(e) => changer({ telephone: e.target.value })}
            maxLength={30}
            aria-invalid={refus.telephone ? true : undefined}
            aria-describedby={refus.telephone ? "telephone-erreur" : undefined}
          />
        </span>
        <Erreur id="telephone-erreur" texte={refus.telephone} />
      </div>
      <div className={styles.champ}>
        <label className={`${styles.accord} ${refus.accord ? styles.refuse : ""}`}>
          <input
            type="checkbox"
            checked={b.accord}
            onChange={(e) => changer({ accord: e.target.checked })}
            aria-invalid={refus.accord ? true : undefined}
            aria-describedby={refus.accord ? "accord-erreur" : undefined}
          />
          <span className={styles.coche} aria-hidden="true">
            {b.accord && <Picto nom="check" taille={16} />}
          </span>
          <span>
            J’accepte que JobBip IA garde mon profil et mon numéro pour m’envoyer des offres. Je peux tout
            effacer quand je veux.
          </span>
        </label>
        <Erreur id="accord-erreur" texte={refus.accord} />
      </div>
      <p className={styles.note}>
        <Picto nom="cadenas" taille={18} />
        Ton numéro ne sert qu’à t’envoyer tes offres. Il n’est jamais donné à un recruteur ni à un site.
      </p>
    </div>
  );
}

function Choix({
  nom,
  titre,
  erreur,
  options,
  choisie,
  choisir,
}: {
  nom: string;
  titre: string;
  erreur?: string;
  options: { valeur: string; texte: string }[];
  choisie: string | null;
  choisir: (valeur: string) => void;
}) {
  return (
    <fieldset
      className={styles.groupe}
      aria-describedby={erreur ? `${nom}-erreur` : undefined}
      data-refuse={erreur ? true : undefined}
    >
      <legend>{titre}</legend>
      <div className={styles.puces}>
        {options.map((o) => (
          <label key={o.valeur} className={`${styles.puce} ${choisie === o.valeur ? styles.choisie : ""}`}>
            <input
              type="radio"
              name={nom}
              className={styles.cache}
              checked={choisie === o.valeur}
              onChange={() => choisir(o.valeur)}
            />
            {choisie === o.valeur && <Picto nom="check" taille={16} />}
            {o.texte}
          </label>
        ))}
      </div>
      <Erreur id={`${nom}-erreur`} texte={erreur} />
    </fieldset>
  );
}

function Erreur({ id, texte }: { id: string; texte?: string }) {
  if (!texte) return null;
  return (
    <p id={id} className={styles.erreur}>
      {texte}
    </p>
  );
}

/** Le code à envoyer depuis le numéro : c'est lui qui confirme le compte (F23). */
function Code({ prenom, lien, cvPerdu }: { prenom: string; lien: string | null; cvPerdu: boolean }) {
  const code = lien && codeDuLien(lien);
  return (
    <div className={`${styles.page} ${styles.nuit}`}>
      <main className={styles.code}>
        <span className={styles.icone}>
          <Picto nom="bulle" taille={30} />
        </span>
        <h1>Envoie ce code sur WhatsApp, {prenom}.</h1>
        <p>
          C’est ce qui prouve que le numéro est bien le tien. Le bouton ouvre WhatsApp avec le message déjà
          écrit : tu n’as qu’à l’envoyer.
        </p>
        {code && <span className={styles.leCode}>{code}</span>}
        <ol>
          <li>Ouvre WhatsApp avec le bouton.</li>
          <li>Envoie le message tel quel.</li>
          <li>Aïda te répond « ton numéro est confirmé ».</li>
        </ol>
        <p className={styles.fin}>
          Ta mission commence tout de suite : tes offres t’attendent dans Ma mission.
        </p>
        {cvPerdu && (
          <p role="alert" className={styles.fin}>
            Ton CV n’a pas pu être gardé. Tu peux l’envoyer de nouveau dans Mon profil.
          </p>
        )}
      </main>
      <div className={styles.basNuit}>
        {lien && (
          <a href={lien} target="_blank" rel="noreferrer" className={styles.boutonOr}>
            Ouvrir WhatsApp
            <Picto nom="fleche" taille={20} />
          </a>
        )}
        <Link href="/mission" className={styles.lienOr}>
          Voir Ma mission
        </Link>
      </div>
    </div>
  );
}
