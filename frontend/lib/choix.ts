/** Les listes de choix. Les codes viennent de l'API : en oublier un est une erreur de type. */
import type { Inscription, Offre, ProfilModifie } from "./api.ts";

export type Metier = Inscription["metier"];
export type Ville = NonNullable<Inscription["ville"]>;
type Diplome = NonNullable<Inscription["diplome"]>;
export type Contrat = ProfilModifie["contrats"][number];

export const METIERS: Record<Metier, string> = {
  administratif: "Administration et secrétariat",
  agriculture: "Agriculture et élevage",
  batiment: "Bâtiment et génie civil",
  commercial: "Commerce et vente",
  communication: "Communication et marketing",
  comptabilite: "Comptabilité et finance",
  economie: "Économie et statistiques",
  enseignement: "Enseignement et formation",
  informatique: "Informatique",
  juridique: "Juridique",
  logistique: "Logistique et achats",
  maintenance: "Maintenance et mécanique",
  nettoyage: "Nettoyage",
  personnel_maison: "Personnel de maison",
  projet_ong: "Projets et ONG",
  relation_client: "Relation client et accueil",
  restauration: "Restauration",
  rh: "Ressources humaines",
  sante: "Santé",
  securite: "Sécurité et gardiennage",
  station_service: "Station-service",
  transport: "Transport et livraison",
};

export const DIPLOMES: Record<Diplome, string> = {
  aucun: "Aucun diplôme",
  bfem: "BFEM",
  bac: "Bac",
  "bac+1": "Bac+1",
  "bac+2": "Bac+2 (BTS, DUT)",
  "bac+3": "Bac+3 (licence)",
  "bac+4": "Bac+4",
  "bac+5": "Bac+5 (master, ingénieur)",
  "bac+8": "Bac+8 (doctorat)",
};

export const VILLES: Record<Ville, string> = {
  Bakel: "Bakel",
  Dakar: "Dakar",
  Diamniadio: "Diamniadio",
  Diourbel: "Diourbel",
  Fatick: "Fatick",
  Guédiawaye: "Guédiawaye",
  Kaffrine: "Kaffrine",
  Kaolack: "Kaolack",
  Kolda: "Kolda",
  Kédougou: "Kédougou",
  Louga: "Louga",
  Matam: "Matam",
  Mbour: "Mbour",
  Pikine: "Pikine",
  Podor: "Podor",
  "Richard-Toll": "Richard-Toll",
  Rufisque: "Rufisque",
  "Saint-Louis": "Saint-Louis",
  Saly: "Saly",
  Sédhiou: "Sédhiou",
  Tambacounda: "Tambacounda",
  Thiès: "Thiès",
  Tivaouane: "Tivaouane",
  Touba: "Touba",
  Ziguinchor: "Ziguinchor",
};
export const PARTOUT = "Tout le Sénégal";

export const CONTRATS: Record<Contrat, string> = {
  stage: "Stage",
  cdd: "CDD",
  cdi: "CDI",
  freelance: "Freelance",
  interim: "Intérim",
  alternance: "Alternance",
};
export const nomContrat = (contrat: Offre["contrat"]) => CONTRATS[contrat as Contrat] ?? contrat;

/** Les sites vraiment lus. Un test les compare à ceux de la collecte (`SITES`). */
export const SITES_LUS = ["Liggeybi", "Expat-Dakar"];
