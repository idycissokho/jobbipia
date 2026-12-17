"use client";

import { useRouter } from "next/navigation";
import { type SyntheticEvent, useCallback, useEffect, useState } from "react";

import { Champ, Erreur, Liste } from "@/components/Champ";
import { ChoixCanal } from "@/components/ChoixCanal";
import communs from "@/components/commun.module.css";
import styles from "@/components/ecran.module.css";
import { EnTete } from "@/components/EnTete";
import { Icone } from "@/components/Icones";
import { MenuBas } from "@/components/MenuBas";
import { useErreurs } from "@/components/useErreurs";
import { api, ErreurApi, LIEN_DU_CV, type Profil, type ProfilModifie, type Reglages } from "@/lib/api";
import { type Contrat, CONTRATS, DIPLOMES, METIERS, PARTOUT, VILLES } from "@/lib/choix";
import { HEURES } from "@/lib/etapes";
import { MESSAGES, numeroValable } from "@/lib/inscription";
import { noterProfilVerifie, toutOublier } from "@/lib/session";
import { numero } from "@/lib/textes";

export default function MonProfil() {
  const { erreurs, setErreurs, attraper } = useErreurs();
  const [profil, setProfil] = useState<Profil>();
  const [reglages, setReglages] = useState<Reglages>();
  const [bienvenue, setBienvenue] = useState(false);
  const [enregistre, setEnregistre] = useState(false);
  const [envoi, setEnvoi] = useState(false);

  const charger = useCallback(async () => {
    try {
      const [p, r] = await Promise.all([api.profil(), api.reglages()]);
      setProfil(p);
      setReglages(r);
    } catch (e) {
      attraper(e);
    }
  }, [attraper]);

  useEffect(() => {
    const ouvrir = async () => {
      setBienvenue(new URLSearchParams(location.search).has("bienvenue"));
      await charger();
    };
    void ouvrir();
    // au retour de WhatsApp, le numéro vient peut-être d'être confirmé
    const revenir = () => {
      if (document.visibilityState !== "visible") return;
      void api.reglages().then(
        ({ telephone, telephone_confirme, lien_confirmation }) =>
          // le reste n'est peut-être pas encore enregistré : on n'y touche pas
          setReglages((r) =>
            r?.telephone === telephone ? { ...r, telephone_confirme, lien_confirmation } : r,
          ),
        () => undefined,
      );
    };
    document.addEventListener("visibilitychange", revenir);
    return () => document.removeEventListener("visibilitychange", revenir);
  }, [charger]);

  if (!profil || !reglages)
    return (
      <Cadre>
        <p role="status" className={styles.texte}>
          {erreurs.general ?? "On ouvre ton profil…"}
        </p>
      </Cadre>
    );

  const changer = (champs: Partial<Profil>) => {
    setProfil({ ...profil, ...champs });
    setErreurs({});
    setEnregistre(false);
  };
  const regler = (champs: Partial<Reglages>) => {
    setReglages({ ...reglages, ...champs });
    setErreurs({});
    setEnregistre(false);
  };

  async function enregistrer(evenement: SyntheticEvent<HTMLFormElement>) {
    evenement.preventDefault();
    if (!profil || !reglages) return;
    const { canal, telephone, actifs } = reglages;
    const trouvees: Record<string, string> = {};
    if (!profil.prenom.trim()) trouvees.prenom = MESSAGES.prenom;
    if (!Number.isInteger(profil.annees_experience) || profil.annees_experience < 0)
      trouvees.annees_experience = MESSAGES.annees_experience;
    if (canal === "whatsapp" && !numeroValable(telephone ?? "")) trouvees.telephone = MESSAGES.telephone;
    setErreurs(trouvees);
    if (Object.keys(trouvees).length) return;
    setEnvoi(true);
    try {
      const { prenom, metier, ville, contrats, annees_experience, diplome, seuil, heure_bip } = profil;
      const criteres = { prenom, metier, ville, contrats, annees_experience, diplome, seuil, heure_bip };
      setProfil(await api.modifierProfil(criteres as ProfilModifie));
      const garde = telephone && numeroValable(telephone) ? telephone : null; // caché avec le choix « Mail »
      setReglages(await api.modifierReglages({ canal, telephone: garde, actifs }));
      noterProfilVerifie();
      setBienvenue(false);
      setEnregistre(true);
    } catch (e) {
      attraper(e);
    } finally {
      setEnvoi(false);
    }
  }

  return (
    <Cadre>
      <h1 className={styles.titre}>{bienvenue ? "C’est bien toi ?" : "Parle-nous de toi"}</h1>
      <p className={styles.texte}>
        {bienvenue
          ? "Vérifie ce qu’on a noté, corrige si besoin, puis enregistre."
          : "Tu le fais une seule fois. Ensuite, on cherche à ta place."}
      </p>
      {reglages.lien_confirmation && reglages.telephone && (
        <section className={styles.encadre}>
          <h2>Confirme ton numéro WhatsApp</h2>
          <p>
            Envoie-nous le message déjà écrit depuis le {numero(reglages.telephone)}.
            {profil.email && " En attendant, on te bipe par mail."}
          </p>
          <a href={reglages.lien_confirmation} target="_blank" rel="noreferrer" className={communs.or}>
            <Icone nom="whatsapp" />
            Ouvrir WhatsApp
          </a>
        </section>
      )}
      <form onSubmit={enregistrer} noValidate className={styles.formulaire}>
        <Champ
          id="prenom"
          nom="Ton prénom"
          autoComplete="given-name"
          maxLength={40}
          value={profil.prenom}
          onChange={(e) => changer({ prenom: e.target.value })}
          erreur={erreurs.prenom}
        />
        <Liste
          id="metier"
          nom="Métier ou domaine"
          choix={METIERS}
          value={profil.metier}
          onChange={(e) => changer({ metier: e.target.value })}
          erreur={erreurs.metier}
        />
        <Liste
          id="diplome"
          nom="Diplôme ou formation"
          vide="Je ne précise pas"
          choix={DIPLOMES}
          value={profil.diplome ?? ""}
          onChange={(e) => changer({ diplome: e.target.value || null })}
          erreur={erreurs.diplome}
        />
        <Champ
          id="annees_experience"
          nom="Tes années d’expérience"
          type="number"
          inputMode="numeric"
          min={0}
          max={60}
          value={Number.isNaN(profil.annees_experience) ? "" : profil.annees_experience}
          onChange={(e) => changer({ annees_experience: e.target.valueAsNumber })}
          erreur={erreurs.annees_experience}
        />
        <Liste
          id="ville"
          nom="Ville"
          vide={PARTOUT}
          choix={VILLES}
          value={profil.ville ?? ""}
          onChange={(e) => changer({ ville: e.target.value || null })}
          erreur={erreurs.ville}
        />
        <fieldset className={communs.groupe}>
          <legend>Je cherche</legend>
          <div className={communs.choix}>
            {(Object.keys(CONTRATS) as Contrat[]).map((c) => {
              const choisi = profil.contrats.includes(c);
              const suite = choisi ? profil.contrats.filter((x) => x !== c) : [...profil.contrats, c];
              return (
                <button
                  key={c}
                  type="button"
                  className={communs.option}
                  aria-pressed={choisi}
                  onClick={() => suite.length > 0 && changer({ contrats: suite })}
                >
                  {CONTRATS[c]}
                </button>
              );
            })}
          </div>
        </fieldset>
        <div className={styles.seuil}>
          <label htmlFor="seuil">Me biper à partir de {profil.seuil} %</label>
          <input
            id="seuil"
            type="range"
            min={70}
            max={100}
            step={5}
            value={profil.seuil}
            onChange={(e) => changer({ seuil: Number(e.target.value) })}
          />
        </div>
        <fieldset className={communs.groupe}>
          <legend>À quelle heure je t’écris ?</legend>
          <div className={communs.choix}>
            {HEURES.map(({ heure }) => (
              <button
                key={heure}
                type="button"
                className={communs.option}
                aria-pressed={profil.heure_bip === heure}
                onClick={() => changer({ heure_bip: heure })}
              >
                {heure} h
              </button>
            ))}
          </div>
        </fieldset>
        {/* sans mail, WhatsApp est le seul canal (ADR 0006) */}
        {profil.email && <ChoixCanal canal={reglages.canal} choisir={(canal) => regler({ canal })} />}
        {reglages.canal === "whatsapp" && (
          <Champ
            id="telephone"
            nom="Ton numéro WhatsApp"
            type="tel"
            autoComplete="tel"
            maxLength={30}
            value={numero(reglages.telephone ?? "")}
            onChange={(e) =>
              // le code et la confirmation étaient pour l'ancien numéro
              regler({ telephone: e.target.value, telephone_confirme: false, lien_confirmation: null })
            }
            aide={reglages.telephone_confirme ? "Numéro confirmé." : undefined}
            erreur={erreurs.telephone}
          />
        )}
        <label className={styles.bascule}>
          <input
            type="checkbox"
            checked={reglages.actifs}
            onChange={(e) => regler({ actifs: e.target.checked })}
          />
          Recevoir des bips
        </label>
        <button type="submit" disabled={envoi} className={`${communs.or} ${styles.large}`}>
          Enregistrer
        </button>
        <div role="status">
          {enregistre && (
            <p className={styles.succes}>
              <Icone nom="oui" />
              C’est enregistré.
            </p>
          )}
        </div>
        <Erreur id="general" texte={erreurs.general} />
      </form>
      <MonCv garde={profil.cv ?? false} attraper={attraper} />
      <MonCompte email={profil.email} attraper={attraper} />
    </Cadre>
  );
}

function Cadre({ children }: { children: React.ReactNode }) {
  return (
    <>
      <EnTete connecte />
      <main className={styles.page}>{children}</main>
      <MenuBas />
    </>
  );
}

/** Le CV gardé, chiffré (F29) : le télécharger, le remplacer ou le supprimer. Rien d'autre n'en est fait. */
function MonCv({ garde, attraper }: { garde: boolean; attraper: (e: unknown) => void }) {
  const [cv, setCv] = useState(garde);
  const [possible, setPossible] = useState(false);
  const [demande, setDemande] = useState(false);
  const [message, setMessage] = useState("");
  const [refus, setRefus] = useState("");

  useEffect(() => {
    api
      .lectureCv()
      .then(({ disponible }) => setPossible(disponible))
      .catch(() => undefined);
  }, []);

  async function faire(action: () => Promise<void>, ensuite: boolean, texte: string) {
    setMessage("");
    setRefus("");
    try {
      await action();
      setCv(ensuite);
      setDemande(false);
      setMessage(texte);
    } catch (e) {
      attraper(e);
      setRefus(e instanceof ErreurApi ? (e.champs.fichier ?? e.message) : "Réessaie dans quelques minutes.");
    }
  }

  const envoyer = (fichier: File | undefined) =>
    fichier && void faire(() => api.garderCv(fichier), true, "Ton CV est gardé.");

  if (!cv && !possible) return null;
  return (
    <section className={styles.encadre} aria-labelledby="mon-cv">
      <h2 id="mon-cv">Mon CV</h2>
      <p>{cv ? "Gardé chez nous, chiffré : toi seul peux le télécharger." : "Aucun CV gardé."}</p>
      {cv && (
        <a href={LIEN_DU_CV} download="mon-cv.pdf" className={communs.or}>
          Télécharger mon CV
        </a>
      )}
      <label className={styles.lien}>
        {cv ? "Remplacer mon CV" : "Ajouter mon CV (PDF)"}
        <input
          type="file"
          accept="application/pdf,.pdf"
          className={communs.cache}
          onChange={(e) => {
            envoyer(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
      </label>
      {cv &&
        (demande ? (
          <div role="alertdialog" aria-labelledby="supprimer-cv">
            <p id="supprimer-cv">Supprimer ton CV ? Il sera effacé pour toujours.</p>
            <button
              type="button"
              className={communs.bouton}
              onClick={() => void faire(api.supprimerCv, false, "Ton CV est supprimé.")}
            >
              Oui, supprimer mon CV
            </button>
            <button type="button" autoFocus className={styles.lien} onClick={() => setDemande(false)}>
              Non, le garder
            </button>
          </div>
        ) : (
          <button type="button" className={styles.supprimer} onClick={() => setDemande(true)}>
            Supprimer mon CV
          </button>
        ))}
      <div role="status">{message && <p className={styles.succes}>{message}</p>}</div>
      <p role="alert" className={refus ? styles.texte : communs.cache}>
        {refus}
      </p>
    </section>
  );
}

// email null : compte créé avec le seul numéro WhatsApp (ADR 0006)
function MonCompte({ email, attraper }: { email: string | null; attraper: (e: unknown) => void }) {
  const routeur = useRouter();
  const [demande, setDemande] = useState(false);

  async function partir(action: () => Promise<void>) {
    try {
      await action();
      toutOublier();
      routeur.replace("/");
    } catch (e) {
      attraper(e);
    }
  }

  return (
    <section className={styles.danger}>
      {email && <p className={styles.texte}>Connecté avec {email}</p>}
      <button type="button" className={styles.lien} onClick={() => partir(api.seDeconnecter)}>
        Me déconnecter
      </button>
      {demande ? (
        <div className={styles.encadre} role="alertdialog" aria-labelledby="supprimer">
          <h2 id="supprimer">Tout supprimer ?</h2>
          <p>Ton compte, ton profil, ton CV et tes alertes seront effacés pour toujours.</p>
          <button type="button" className={communs.bouton} onClick={() => partir(api.toutSupprimer)}>
            Oui, tout supprimer
          </button>
          <button type="button" autoFocus className={styles.lien} onClick={() => setDemande(false)}>
            Non, garder mon compte
          </button>
        </div>
      ) : (
        <button type="button" className={styles.supprimer} onClick={() => setDemande(true)}>
          Tout supprimer
        </button>
      )}
    </section>
  );
}
