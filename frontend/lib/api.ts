/** Le seul fichier qui parle à l'API. Les types viennent de FastAPI (`npm run types`). */
import type { components, paths } from "./api-types.ts";

type Schemas = components["schemas"];
export type Inscription = Schemas["InscriptionEntree"];
export type Profil = Schemas["ProfilSortie"];
export type ProfilModifie = Schemas["ProfilEntree"];
export type Offre = Schemas["OffreSortie"];
export type Offres = Schemas["OffresSortie"];
export type Reglages = Schemas["ReglagesSortie"];
export type ReglagesModifies = Schemas["ReglagesEntree"];
export type Canal = Reglages["canal"];
export type Activite = Schemas["ActiviteSortie"];
export type Recherche = Schemas["RechercheEntree"];
export type Mission = Schemas["MissionEntree"];
export type Reconnaissance = Schemas["ReconnaissanceSortie"];
export type Tableau = Schemas["TableauSortie"];
export type FiltresOffres = NonNullable<paths["/offres"]["get"]["parameters"]["query"]>;
type Message = Schemas["MessageSortie"];

type Methode = "GET" | "POST" | "PUT" | "DELETE";

export class ErreurApi extends Error {
  /** 0 : le serveur n'a pas répondu. */
  readonly statut: number;
  /** Un message par champ refusé du formulaire. */
  readonly champs: Record<string, string>;

  constructor(statut: number, message: string, champs: Record<string, string> = {}) {
    super(message);
    this.name = "ErreurApi";
    this.statut = statut;
    this.champs = champs;
  }
}

const REESSAYER = "Réessaie dans quelques minutes.";

async function appeler<T>(methode: Methode, chemin: string, corps?: unknown): Promise<T> {
  let reponse: Response;
  try {
    reponse = await fetch(`/api${chemin}`, {
      method: methode,
      headers: corps === undefined ? undefined : { "Content-Type": "application/json" },
      body: corps === undefined ? undefined : JSON.stringify(corps),
    });
  } catch {
    throw new ErreurApi(0, "Pas de connexion. Réessaie.");
  }
  if (!reponse.ok) throw await lireErreur(reponse);
  if (reponse.status === 204) return undefined as T;
  try {
    return (await reponse.json()) as T;
  } catch {
    throw new ErreurApi(reponse.status, REESSAYER); // réponse coupée en route
  }
}

async function lireErreur(reponse: Response): Promise<ErreurApi> {
  // une panne du serveur peut répondre autre chose que du JSON
  const corps = (await reponse.json().catch(() => ({}))) as Partial<
    Message & Schemas["ErreursSortie"]
  > | null;
  return new ErreurApi(reponse.status, corps?.message ?? REESSAYER, corps?.erreurs);
}

function parametres(filtres: FiltresOffres): string {
  const choisis = Object.entries(filtres).filter(([, valeur]) => valeur !== undefined && valeur !== null);
  const texte = new URLSearchParams(choisis.map(([nom, valeur]) => [nom, String(valeur)])).toString();
  return texte && `?${texte}`;
}

export const api = {
  inscrire: (corps: Inscription) => appeler<Message>("POST", "/inscription", corps),
  demanderLien: (email: string) => appeler<Message>("POST", "/connexion/lien", { email }),
  seConnecter: (jeton: string) => appeler<void>("POST", "/connexion", { jeton }),
  seDeconnecter: () => appeler<void>("POST", "/deconnexion"),
  async estConnecte(): Promise<boolean> {
    try {
      await appeler<void>("GET", "/connexion");
      return true;
    } catch (erreur) {
      if (erreur instanceof ErreurApi && erreur.statut === 401) return false;
      throw erreur;
    }
  },
  profil: () => appeler<Profil>("GET", "/profil"),
  modifierProfil: (corps: ProfilModifie) => appeler<Profil>("PUT", "/profil", corps),
  toutSupprimer: () => appeler<void>("DELETE", "/profil"),
  offres: (filtres: FiltresOffres = {}) => appeler<Offres>("GET", `/offres${parametres(filtres)}`),
  offre: (id: number) => appeler<Offre>("GET", `/offres/${id}`),
  meLEnvoyer: (id: number, canal: Canal) => appeler<void>("POST", `/offres/${id}/envoi`, { canal }),
  signaler: (id: number) => appeler<void>("POST", `/offres/${id}/signalement`),
  reglages: () => appeler<Reglages>("GET", "/bips"),
  modifierReglages: (corps: ReglagesModifies) => appeler<Reglages>("PUT", "/bips", corps),
  arreterLesBips: (cle: string) => appeler<void>("POST", `/arret/${encodeURIComponent(cle)}`),
  /** Le dernier passage de la chaîne ; undefined (204) s'il n'y en a jamais eu. */
  activite: () => appeler<Activite | undefined>("GET", "/activite"),
  /** Sans compte : le total et les 3 meilleures offres. Rien n'est gardé. */
  rechercher: (corps: Recherche) => appeler<Offres>("POST", "/recherche", corps),
  /** Ma mission : la mission en bref, les meilleures offres du jour, la relance possible. */
  maMission: () => appeler<Tableau>("GET", "/ma-mission"),
  /** « Relancer Aïda » : une fois par jour (429 ensuite) ; refait le tri sans lire les sites. */
  relancer: () => appeler<Tableau>("POST", "/relance"),
  /** Le métier écrit avec ses mots, reconnu par le dictionnaire ; le texte part dans le corps, jamais dans l'adresse. */
  reconnaitreMetier: (texte: string) => appeler<Reconnaissance>("POST", "/metiers/reconnaitre", { texte }),
  /** Crée le compte avec le numéro WhatsApp, après l'accord ; renvoie le lien qui confirme le numéro. */
  confierMission: (corps: Mission) => appeler<Reglages>("POST", "/mission", corps),
};
