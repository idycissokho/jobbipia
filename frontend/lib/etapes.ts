/**
 * Profil, Mission, Compte (ADR 0007, maquette `design/maquettes/etapes/`).
 * Rien n'est gardé avant l'accord : ce brouillon vit seulement dans la page, jamais dans le téléphone.
 */
import type { Lecture, Mission } from "./api.ts";
import { type Contrat, type Metier, METIERS, type Ville } from "./choix.ts";
import { type Erreurs, MESSAGES, numeroValable } from "./inscription.ts";

export type Etape = "profil" | "mission" | "compte" | "code";
export type Diplome = NonNullable<Mission["diplome"]>;
export type Heure = Mission["heure_bip"];
/** Les écrans du profil : le choix (CV ou à la main), la saisie, la lecture du CV, ce qu'Aïda a compris. */
export type Ecran = "choix" | "saisie" | "lecture" | "compris";

export interface Brouillon {
  etape: Etape;
  /** Ce que la personne a écrit ; seul `metier` part vers l'API. */
  metierTexte: string;
  metier: Metier | null;
  /** null : tout le Sénégal ; undefined : pas encore choisie. */
  ville: Ville | null | undefined;
  annees: number | null;
  diplome: Diplome | null;
  contrats: Contrat[];
  /** Faux tant que la personne n'a touché à aucun contrat : ils suivent alors son expérience. */
  contratsTouches: boolean;
  seuil: number;
  heure: Heure;
  prenom: string;
  telephone: string;
  accord: boolean;
  /** Vrai si Aïda peut lire un CV (API configurée). */
  cvPossible: boolean;
  ecran: Ecran;
  /** Accord pour que le parcours anonymisé parte vers Gemini. */
  accordCv: boolean;
  /** Le fichier, gardé dans la page jusqu'à la création du compte, puis envoyé chiffré. */
  cv: Blob | null;
  lecture: Lecture | null;
}

/** Le bas de chaque tranche : on ne prête jamais plus d'expérience que la personne n'en a. */
export const TRANCHES = [
  { texte: "Je débute", annees: 0 },
  { texte: "1 à 2 ans", annees: 1 },
  { texte: "3 à 5 ans", annees: 3 },
  { texte: "Plus de 5 ans", annees: 6 },
] as const;

/** 6 choix dans la maquette ; l'API en connaît 9. */
export const DIPLOMES_SIMPLES: readonly { texte: string; code: Diplome }[] = [
  { texte: "Aucun", code: "aucun" },
  { texte: "BFEM", code: "bfem" },
  { texte: "Bac", code: "bac" },
  { texte: "Bac+2", code: "bac+2" },
  { texte: "Licence", code: "bac+3" },
  { texte: "Master et plus", code: "bac+5" },
];

export const SEUILS = [70, 80, 90];

export const HEURES: readonly { heure: Heure; legende: string }[] = [
  { heure: 7, legende: "le matin" },
  { heure: 10, legende: "matinée" },
  { heure: 13, legende: "midi" },
  { heure: 18, legende: "le soir" },
];

export const DEBUT: Brouillon = {
  etape: "profil",
  metierTexte: "",
  metier: null,
  ville: undefined,
  annees: null,
  diplome: null,
  contrats: ["cdi", "cdd"],
  contratsTouches: false,
  seuil: 70,
  heure: 7,
  prenom: "",
  telephone: "",
  accord: false,
  cvPossible: false,
  ecran: "saisie",
  accordCv: false,
  cv: null,
  lecture: null,
};

// Le même motif que l'API : le prénom est recopié dans un message, il ne doit pas y glisser un lien.
const PRENOM = /^\p{L}[\p{L}\p{M}'’ -]*$/u;
const ORDRE: Etape[] = ["profil", "mission", "compte", "code"];

/** Les champs à corriger avant de quitter l'étape, dans l'ordre de l'écran. */
export function erreurs(b: Brouillon): Erreurs {
  const e: Erreurs = {};
  if (b.etape === "profil") {
    if (!b.metier) e.metier = "Choisis ton métier dans les propositions ou dans la liste.";
    if (b.ville === undefined) e.ville = "Choisis ta ville.";
    if (b.annees === null) e.experience = "Choisis ton expérience.";
    if (!b.diplome) e.diplome = "Choisis ton diplôme.";
  }
  if (b.etape === "mission" && !b.contrats.length) e.contrats = "Choisis au moins un contrat.";
  if (b.etape === "compte") {
    const prenom = b.prenom.trim();
    if (!prenom || prenom.length > 40 || !PRENOM.test(prenom)) e.prenom = MESSAGES.prenom;
    if (!numeroValable(b.telephone)) e.telephone = MESSAGES.telephone;
    if (!b.accord) e.accord = MESSAGES.consentement;
  }
  return e;
}

/** L'étape suivante si celle-ci est complète. */
export function suivante(b: Brouillon): Brouillon {
  if (Object.keys(erreurs(b)).length) return b;
  const i = ORDRE.indexOf(b.etape);
  return { ...b, etape: ORDRE[Math.min(i + 1, ORDRE.length - 1)] ?? b.etape };
}

/** Le fichier et sa lecture oubliés : un profil rempli à la main ne garde jamais un CV choisi avant. */
const SANS_CV = { cv: null, lecture: null } as const;

/** « Remplir moi-même » : la saisie, sans le CV lu avant. */
export const remplirSoiMeme = (b: Brouillon): Brouillon => ({ ...b, ...SANS_CV, ecran: "saisie" });

/** L'accord retiré : le fichier lu avec cet accord est oublié aussi. */
export const sansAccord = (b: Brouillon): Brouillon => ({ ...b, ...SANS_CV, accordCv: false });

/** L'étape d'avant ; une fois le compte créé, on ne revient plus au formulaire. */
export function precedente(b: Brouillon): Brouillon {
  if (b.etape === "code") return b;
  if (b.etape === "profil" && b.cvPossible && b.ecran !== "choix")
    return { ...b, ...SANS_CV, ecran: "choix" };
  const i = ORDRE.indexOf(b.etape);
  return { ...b, etape: ORDRE[Math.max(i - 1, 0)] ?? b.etape };
}

/** Coche ou décoche un contrat ; la liste garde l'ordre de l'écran. */
export function contratsChoisis(choisis: Contrat[], contrat: Contrat): Contrat[] {
  if (choisis.includes(contrat)) return choisis.filter((c) => c !== contrat);
  return [...choisis, contrat];
}

/** L'ordre de la maquette `Mission.dc.html`. */
export const LISTE_CONTRATS: Contrat[] = ["cdi", "cdd", "stage", "interim", "freelance", "alternance"];
const ANNEES_EXPERIMENTE = 2; // comme `contrats_au_depart()` de l'API
const RESERVES_AUX_DEBUTANTS: Contrat[] = ["stage", "alternance"];

/** Les contrats cochés au départ, comme pour la recherche sans compte : pas de stage après 2 ans d'expérience. */
export const contratsAuDepart = (annees: number): Contrat[] =>
  annees < ANNEES_EXPERIMENTE
    ? LISTE_CONTRATS
    : LISTE_CONTRATS.filter((c) => !RESERVES_AUX_DEBUTANTS.includes(c));

/** L'expérience choisie ; les contrats la suivent tant que la personne n'y a pas touché. */
export const avecExperience = (b: Brouillon, annees: number): Partial<Brouillon> =>
  b.contratsTouches ? { annees } : { annees, contrats: contratsAuDepart(annees) };

const ETAPE_DU_CHAMP: Record<string, Etape> = {
  metier: "profil",
  ville: "profil",
  annees_experience: "profil",
  diplome: "profil",
  contrats: "mission",
  seuil: "mission",
  heure_bip: "mission",
};

/** L'étape où corriger les champs refusés par l'API : la plus tôt dans le parcours. */
export function etapeAReprendre(champs: string[]): Etape {
  const etapes = champs.map((c) => ETAPE_DU_CHAMP[c] ?? "compte");
  return ORDRE.find((e) => etapes.includes(e)) ?? "compte";
}

/** Le corps de `POST /mission`, seulement à l'étape du compte, complète et avec l'accord. */
export function mission(b: Brouillon): Mission | null {
  if (b.etape !== "compte" || Object.keys(erreurs(b)).length) return null;
  if (!b.metier || b.ville === undefined || b.annees === null || !b.diplome) return null;
  const prenom = b.prenom.trim();
  return {
    prenom: prenom.charAt(0).toUpperCase() + prenom.slice(1),
    metier: b.metier,
    ville: b.ville,
    annees_experience: b.annees,
    diplome: b.diplome,
    contrats: b.contrats,
    seuil: b.seuil,
    heure_bip: b.heure,
    telephone: b.telephone.trim(),
    accord: true,
  };
}

/** « https://wa.me/…?text=JobBip%20ab12 » -> « JobBip ab12 » */
export function codeDuLien(lien: string): string | null {
  try {
    return new URL(lien).searchParams.get("text");
  } catch {
    return null;
  }
}

/** Le bas de la tranche où tombent ces années : on ne prête jamais plus d'expérience que le CV. */
export function tranche(annees: number): number {
  return [...TRANCHES].reverse().find((t) => annees >= t.annees)?.annees ?? 0;
}

const RANG: Record<string, number> = {
  aucun: -2,
  bfem: -1,
  bac: 0,
  "bac+1": 1,
  "bac+2": 2,
  "bac+3": 3,
  "bac+4": 4,
  "bac+5": 5,
  "bac+8": 8,
};

/** Le diplôme proposé à l'écran qui ne dépasse pas celui du CV (bac+4 : Licence, jamais Master). */
export function diplomeSimple(code: string | null): Diplome | null {
  const rang = code === null ? undefined : RANG[code];
  if (rang === undefined) return null;
  const proposes = DIPLOMES_SIMPLES.filter((d) => (RANG[d.code] ?? Infinity) <= rang);
  return proposes.at(-1)?.code ?? null;
}

/** Ce qu'Aïda a compris remplit le profil ; la ville n'est jamais devinée (l'adresse est retirée avant). */
export function apresLecture(b: Brouillon, lu: Lecture, cv: Blob): Brouillon {
  const annees = tranche(lu.annees_experience);
  return {
    ...b,
    ...avecExperience(b, annees),
    metierTexte: lu.metier_texte,
    metier: lu.metier !== null && Object.hasOwn(METIERS, lu.metier) ? (lu.metier as Metier) : null,
    diplome: diplomeSimple(lu.diplome),
    ecran: "compris",
    cv,
    lecture: lu,
  };
}
