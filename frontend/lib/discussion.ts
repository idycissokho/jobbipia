/**
 * La discussion avec Aïda (maquette `design/maquettes/aida/Main.dc.html`) : des réponses écrites d'avance,
 * sans IA générative (ADR 0006). Rien n'est gardé avant l'accord : cet état vit seulement dans la page.
 */
import type { Mission, Offre, Recherche } from "./api.ts";
import { type Metier, METIERS, type Ville, VILLES } from "./choix.ts";
import { MESSAGES, numeroValable } from "./inscription.ts";

export type Etape =
  | "prenom"
  | "metier"
  | "metierAutre"
  | "ville"
  | "villeAutre"
  | "experience"
  | "lancer"
  | "recherche"
  | "prevenir"
  | "accord"
  | "numero"
  | "envoi"
  | "confirme"
  | "plusTard";

export type Message = { de: "aida" | "moi"; texte: string } | { de: "offres"; offres: Offre[] };

export interface Etat {
  etape: Etape;
  journal: Message[];
  prenom: string;
  metier: Metier | null;
  /** null : partout au Sénégal ; undefined : pas encore répondu. */
  ville: Ville | null | undefined;
  annees: number | null;
  telephone: string;
  lien: string | null;
  echec: boolean;
}

export type Action =
  | { type: "prenom"; texte: string }
  | { type: "choix"; valeur: string }
  | { type: "numero"; texte: string }
  | { type: "resultats"; total: number; offres: Offre[] }
  /** Compte créé ; lien null si la réponse n'en donne pas (coupée en route). */
  | { type: "confirme"; lien: string | null }
  | { type: "echec"; message: string };

export interface Choix {
  valeur: string;
  texte: string;
  fort?: boolean;
  /** Un lien plutôt qu'une réponse. */
  lien?: string;
}

/** Les métiers les plus fréquents dans les offres (comptés le 16/12/2026). */
export const METIERS_COURANTS: Metier[] = [
  "commercial",
  "transport",
  "communication",
  "nettoyage",
  "administratif",
  "personnel_maison",
];
const VILLES_COURANTES: Ville[] = ["Dakar", "Thiès", "Saint-Louis"];
const PARTOUT = "Partout au Sénégal";
const TRANCHES = { "Je débute": 0, "1 à 2 ans": 1, "3 à 5 ans": 3, "Plus de 5 ans": 6 } as const;
type Tranche = keyof typeof TRANCHES;

const MONTRE_MOI = "Oui, montre-moi";
const PREVIENS_MOI = "Oui, préviens-moi";
const PLUS_TARD = "Pas maintenant";
const D_ACCORD = "Oui, d’accord";

// Le même motif que l'API : le prénom est recopié dans un message, il ne doit pas y glisser un lien.
const PRENOM = /^\p{L}[\p{L}\p{M}'’ -]*$/u;

/** Le bas de chaque tranche : on ne prête jamais plus d'expérience que la personne n'en a. */
export const annees = (tranche: string): number | null =>
  tranche in TRANCHES ? TRANCHES[tranche as Tranche] : null;

const aida = (...textes: string[]): Message[] => textes.map((texte) => ({ de: "aida", texte }));
const moi = (texte: string): Message => ({ de: "moi", texte });

export const DEBUT: Etat = {
  etape: "prenom",
  journal: aida(
    "Salut ! Moi c’est Aïda, ton agent emploi.",
    "Chaque matin, je lis les offres des sites du Sénégal et je garde celles qui te vont. Comment tu t’appelles ?",
  ),
  prenom: "",
  metier: null,
  ville: undefined,
  annees: null,
  telephone: "",
  lien: null,
  echec: false,
};

/** Les boutons de réponse de l'étape. */
export function choix(e: Etat): Choix[] {
  const simple = (texte: string, fort = false): Choix => ({ valeur: texte, texte, fort });
  switch (e.etape) {
    case "metier":
      return [
        ...METIERS_COURANTS.map((m) => ({ valeur: m, texte: METIERS[m] })),
        { valeur: "autre", texte: "Autre métier" },
      ];
    case "metierAutre":
      return (Object.keys(METIERS) as Metier[])
        .filter((m) => !METIERS_COURANTS.includes(m))
        .map((m) => ({ valeur: m, texte: METIERS[m] }));
    case "ville":
      return [
        ...VILLES_COURANTES.map((v) => ({ valeur: v, texte: v })),
        { valeur: "partout", texte: PARTOUT },
        { valeur: "autre", texte: "Autre ville" },
      ];
    case "villeAutre":
      return (Object.keys(VILLES) as Ville[])
        .filter((v) => !VILLES_COURANTES.includes(v))
        .map((v) => ({ valeur: v, texte: VILLES[v] }));
    case "experience":
      return Object.keys(TRANCHES).map((t) => simple(t));
    case "lancer":
      return [{ valeur: MONTRE_MOI, texte: e.echec ? "Réessayer" : MONTRE_MOI, fort: true }];
    case "prevenir":
      return [simple(PREVIENS_MOI, true), simple(PLUS_TARD)];
    case "accord":
      return [simple(D_ACCORD, true), simple(PLUS_TARD)];
    case "plusTard":
      return [simple(PREVIENS_MOI, true)];
    case "confirme":
      return [
        ...(e.lien ? [{ valeur: "whatsapp", texte: "Ouvrir WhatsApp", fort: true, lien: e.lien }] : []),
        { valeur: "offres", texte: "Voir mes offres", lien: "/offres" },
      ];
    default:
      return [];
  }
}

/** Le champ de texte ouvert à cette étape, ou null. */
export const champ = (e: Etat): "prenom" | "numero" | null =>
  e.etape === "prenom" ? "prenom" : e.etape === "numero" ? "numero" : null;

const dire = (e: Etat, etape: Etape, ...messages: Message[]): Etat => ({
  ...e,
  etape,
  journal: [...e.journal, ...messages],
});

/** La réponse suivante d'Aïda. Une réponse qui n'est pas proposée ne change rien. */
export function avancer(e: Etat, action: Action): Etat {
  if (action.type === "prenom") {
    if (e.etape !== "prenom") return e;
    const texte = action.texte.trim();
    if (!texte || texte.length > 40 || !PRENOM.test(texte))
      return dire(e, "prenom", ...aida(MESSAGES.prenom));
    const prenom = texte.charAt(0).toUpperCase() + texte.slice(1);
    return {
      ...dire(e, "metier", moi(prenom), ...aida(`Enchantée, ${prenom} ! Tu cherches quel travail ?`)),
      prenom,
    };
  }
  if (action.type === "numero") {
    if (e.etape !== "numero") return e;
    const texte = action.texte.trim();
    if (!numeroValable(texte)) return dire(e, "numero", ...aida(MESSAGES.telephone));
    return { ...dire(e, "envoi", moi(texte)), telephone: texte };
  }
  if (action.type === "resultats") {
    if (e.etape !== "recherche") return e;
    const { total, offres } = action;
    if (!offres.length)
      return dire(
        e,
        "prevenir",
        ...aida("Je n’ai rien trouvé pour toi aujourd’hui. Je peux te prévenir dès qu’une offre arrive."),
      );
    const phrase =
      total > offres.length
        ? `J’ai trouvé ${total} offres pour toi. Voici les ${offres.length} qui te vont le mieux :`
        : `J’ai trouvé ${total} offre${total > 1 ? "s" : ""} pour toi :`;
    return dire(
      e,
      "prevenir",
      ...aida(`Voilà, ${e.prenom}. ${phrase}`),
      { de: "offres", offres },
      ...aida(
        "Tu veux que je te prévienne sur WhatsApp quand j’en trouve une nouvelle ? Pas de compte à créer, juste ton numéro.",
      ),
    );
  }
  if (action.type === "confirme") {
    if (e.etape !== "envoi") return e;
    const code = action.lien && codeDuLien(action.lien);
    return {
      ...dire(
        e,
        "confirme",
        ...aida(
          code
            ? `Pour être sûre que c’est bien toi, envoie-moi le code ${code} sur WhatsApp.`
            : "Pour être sûre que c’est bien toi, envoie-moi le code sur WhatsApp.",
          "Ensuite, je t’écris au plus une fois par jour. Tu pourras répondre STOP quand tu veux.",
        ),
      ),
      lien: action.lien,
    };
  }
  if (action.type === "echec") {
    if (e.etape === "recherche") return { ...dire(e, "lancer", ...aida(action.message)), echec: true };
    if (e.etape === "envoi") return dire(e, "numero", ...aida(action.message));
    return e;
  }

  const propose = choix(e).find((c) => c.valeur === action.valeur && !c.lien);
  if (!propose) return e;
  const v = propose.valeur;
  switch (e.etape) {
    case "metier":
    case "metierAutre": {
      if (v === "autre") return { ...e, etape: "metierAutre" };
      const metier = v as Metier;
      return {
        ...dire(
          e,
          "ville",
          moi(METIERS[metier]),
          ...aida(`${METIERS[metier]}, c’est noté. Tu veux travailler où ?`),
        ),
        metier,
      };
    }
    case "ville":
    case "villeAutre": {
      if (v === "autre") return { ...e, etape: "villeAutre" };
      const ville = v === "partout" ? null : (v as Ville);
      return {
        ...dire(
          e,
          "experience",
          moi(propose.texte),
          ...aida("D’accord. Tu as combien d’années d’expérience ?"),
        ),
        ville,
      };
    }
    case "experience":
      return {
        ...dire(
          e,
          "lancer",
          moi(v),
          ...aida(
            "Parfait, j’ai ce qu’il me faut.",
            "Je lance ma recherche maintenant. Tu veux me regarder travailler ?",
          ),
        ),
        annees: annees(v),
      };
    case "lancer":
      return { ...dire(e, "recherche", moi(MONTRE_MOI)), echec: false };
    case "prevenir":
    case "plusTard":
      if (v === PLUS_TARD) return plusTard(e);
      return dire(
        e,
        "accord",
        moi(PREVIENS_MOI),
        ...aida(
          "Pour ça, je garde ton prénom, ton métier, ta ville, ton expérience et ton numéro. Rien d’autre. Tu pourras tout effacer quand tu veux. D’accord ?",
        ),
      );
    case "accord":
      if (v === PLUS_TARD) return plusTard(e);
      return dire(e, "numero", moi(D_ACCORD), ...aida("Super. Quel est ton numéro WhatsApp ?"));
    default:
      return e;
  }
}

const plusTard = (e: Etat) =>
  dire(e, "plusTard", moi(PLUS_TARD), ...aida("D’accord. Reviens quand tu veux, je serai là."));

/** Les critères de `POST /recherche` : ni prénom ni contact. */
export function recherche(e: Etat): Recherche | null {
  if (!e.metier || e.ville === undefined || e.annees === null) return null;
  return { metier: e.metier, ville: e.ville, annees_experience: e.annees };
}

/** Le corps de `POST /mission`, seulement après l'accord et un numéro valable. */
export function mission(e: Etat): Mission | null {
  const criteres = recherche(e);
  if (e.etape !== "envoi" || !criteres || !e.telephone) return null;
  return { prenom: e.prenom, ...criteres, telephone: e.telephone, accord: true };
}

/** « https://wa.me/…?text=JobBip%20ab12 » -> « JobBip ab12 » */
export function codeDuLien(lien: string): string | null {
  try {
    return new URL(lien).searchParams.get("text");
  } catch {
    return null;
  }
}

/** La ligne rouge de la carte : ce que l'annonce demande et qui manque, sinon ce qui reste à vérifier. */
export function manque(o: Offre): string | null {
  if (o.il_manque.length) return `Il te manque : ${o.il_manque.join(", ")}`;
  if (o.a_verifier.length) return `À vérifier : ${o.a_verifier.join(", ")}`;
  return null;
}

function delai(jours: number | null): string {
  if (jours === null) return ".";
  if (jours <= 0) return ", c’est le dernier jour.";
  return `, il reste ${jours} jour${jours > 1 ? "s" : ""}.`;
}

/** L'avis d'Aïda sur une offre, par règles : ce qui manque, ce qui n'est pas dit, et le temps qui reste. */
export function avis(o: Offre): string {
  if (o.il_manque.length > 1) return "Il te manque plusieurs points. Lis bien l’annonce avant de postuler.";
  if (o.il_manque.length === 1)
    return `Il ne te manque qu’un point : ${o.il_manque[0]}. Je te conseille de postuler${delai(o.jours_restants)}`;
  if (o.a_verifier.length) return "L’annonce ne dit pas tout. Lis-la bien avant de postuler.";
  return `Tout ce que l’annonce demande est dans ton profil. Je te conseille de postuler${delai(o.jours_restants)}`;
}
