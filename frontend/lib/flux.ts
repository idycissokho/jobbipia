/**
 * Le flux d'Aïda (maquette `design/maquettes/aida/Flux.dc.html`) : ce qu'on montre à l'instant `t` de l'animation.
 * Les chiffres viennent du dernier passage (`GET /activite`) ; sans passage, aucun chiffre n'est montré.
 */
import type { Activite } from "./api.ts";
import { SITES_LUS } from "./choix.ts";

export type Etat = "attend" | "actif" | "fait";
/** Secondes : tout est fait à `FIN`, l'animation recommence à `BOUCLE`. */
export const FIN = 11.2;
export const BOUCLE = 14;

const DOMAINES: Record<string, string> = { Liggeybi: "liggeybi.com", "Expat-Dakar": "expat-dakar.com" };

export interface Releve {
  /** `lues` : toutes les annonces gardées, revérifiées à chaque passage ; `nouvelles` : lues ce matin. */
  sites: { nom: string; lues: number; nouvelles: number; enPanne: boolean }[];
  lues: number;
  nouvelles: number;
  ecartees: number;
  gardees: number;
  raison: { raison: string; nombre: number } | null;
  debut: string;
  fin: string;
  avecCollecte: boolean;
}

export interface Noeud {
  cle: "site1" | "site2" | "seuil" | "whatsapp" | "liste";
  titre: string;
  etat: Etat;
  sous: string;
}

export interface Flux {
  pastille: { texte: string; ton: "pret" | "cours" | "fini" };
  heure: string;
  aida: { etat: Etat; sous: string; progres: number };
  outils: { nom: string; picto: "user" | "livre" | "bouclier"; etat: Etat }[];
  noeuds: Noeud[];
  aretes: Record<"site1" | "site2" | "seuil" | "whatsapp" | "liste" | "outils", Etat>;
  journal: { heure: string; texte: string }[];
}

/** HH:MM à Dakar (heure UTC toute l'année). */
function heure(iso: string): string {
  const d = new Date(iso);
  return `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
}

/** Les chiffres du passage, ou null si l'API n'en a pas (204, panne, réponse inattendue). */
export function releve(activite: Activite | null | undefined): Releve | null {
  if (!activite || !Array.isArray(activite.sites) || !Array.isArray(activite.raisons)) return null;
  if (typeof activite.debut !== "string" || typeof activite.fin !== "string") return null;
  const somme = (cle: "lues" | "nouvelles" | "ecartees" | "pretes") =>
    activite.sites.reduce((s, x) => s + x[cle], 0);
  const sites = SITES_LUS.map((nom) => {
    const site = activite.sites.find((x) => x.site === nom);
    return { nom, lues: site?.lues ?? 0, nouvelles: site?.nouvelles ?? 0, enPanne: site?.en_panne ?? false };
  });
  return {
    sites,
    lues: somme("lues"),
    nouvelles: somme("nouvelles"),
    ecartees: somme("ecartees"),
    gardees: somme("pretes"),
    raison: activite.raisons.find((r) => r.nombre > 0) ?? null,
    debut: heure(activite.debut),
    fin: heure(activite.fin),
    avecCollecte: activite.avec_collecte,
  };
}

const borne = (x: number) => Math.max(0, Math.min(1, x));

export function flux(t: number, r: Releve | null): Flux {
  const etat = (debut: number, fin: number): Etat => (t < debut ? "attend" : t < fin ? "actif" : "fait");
  const compte = (total: number, debut: number, duree: number) =>
    Math.round(total * borne((t - debut) / duree));

  const ea = etat(2.2, 6.6);
  const sites = r?.sites ?? SITES_LUS.map((nom) => ({ nom, lues: 0, nouvelles: 0, enPanne: false }));
  const lecture = SITES_LUS.length === 2 ? "des deux sites" : "des sites";
  let sousAida: string;
  if (ea === "attend") sousAida = "Prête pour la recherche de 7 h.";
  else if (ea === "fait")
    sousAida = r
      ? `${r.lues} vérifiées, ${r.ecartees} écartées, ${r.gardees} gardées.`
      : "Exemple : aucune recherche n’a encore eu lieu.";
  else if (t < 3.4) sousAida = `Je reçois les annonces ${lecture}…`;
  else if (t < 5.2)
    sousAida =
      "J’écarte les mauvais métiers et les fausses offres." +
      (r ? ` ${compte(r.ecartees, 3.4, 3.2)} écartées.` : "");
  else sousAida = "Je compare avec ton profil, point par point.";

  const noeudSite = (i: 0 | 1, debut: number): Noeud => {
    const site = sites[i] ?? { nom: "", lues: 0, nouvelles: 0, enPanne: false };
    const e = etat(debut, debut + 3);
    let sous = "En attente";
    if (e === "actif")
      sous = !r
        ? "Je lis…"
        : !r.avecCollecte
          ? "Je revérifie…"
          : site.enPanne
            ? "J’essaie de l’ouvrir…"
            : `Je lis… ${compte(site.nouvelles, debut, 3)} nouvelles`;
    if (e === "fait")
      sous = !r
        ? "Annonces lues"
        : !r.avecCollecte
          ? `${site.lues} annonces revérifiées`
          : site.enPanne
            ? "Site injoignable ce matin"
            : `${site.nouvelles} nouvelles annonces`;
    return { cle: i === 0 ? "site1" : "site2", titre: site.nom, etat: e, sous };
  };
  const es = etat(6.2, 8.2);
  const el = etat(8.2, 9.6);
  const site1 = noeudSite(0, 0.2);
  const site2 = noeudSite(1, 0.6);
  const whatsapp: Noeud = {
    cle: "whatsapp",
    titre: "WhatsApp",
    etat: etat(8.2, 10.2),
    sous: "Un message par jour",
  };
  const noeuds: Noeud[] = [
    site1,
    site2,
    {
      cle: "seuil",
      titre: "Seuil de 70 %",
      etat: es,
      sous: es === "actif" ? "Je trie les offres…" : "Garde le meilleur",
    },
    whatsapp,
    {
      cle: "liste",
      titre: "Ta liste",
      etat: el,
      sous: el === "actif" ? "Je range les autres…" : "Sous 70 % : sans bip",
    },
  ];

  const eo = etat(3.4, 6.6);
  const lignes: [number, string, string][] = [];
  if (!r) {
    lignes.push(
      ...sites.map((s, i): [number, string, string] => [
        i ? 0.6 : 0.2,
        "",
        `J’ouvre ${DOMAINES[s.nom] ?? s.nom}`,
      ]),
      [4.6, "", "J’écarte les fausses offres"],
      [7.4, "", "Je garde les offres complètes"],
    );
  } else {
    if (r.avecCollecte)
      lignes.push(
        ...sites.map((s, i): [number, string, string] => [
          i ? 0.6 : 0.2,
          r.debut,
          s.enPanne ? `${DOMAINES[s.nom] ?? s.nom} ne répond pas` : `J’ouvre ${DOMAINES[s.nom] ?? s.nom}`,
        ]),
      );
    else lignes.push([0.2, r.debut, "Aucun site lu : les annonces déjà lues ont été revérifiées"]);
    lignes.push([
      3.6,
      r.debut,
      r.avecCollecte
        ? `${r.nouvelles} nouvelles annonces, ${r.lues} vérifiées en tout`
        : `${r.lues} annonces revérifiées`,
    ]);
    if (r.raison) lignes.push([4.6, r.fin, `${r.ecartees} écartées (surtout : ${r.raison.raison})`]);
    lignes.push([7.4, r.fin, `${r.gardees} offres gardées, prêtes à comparer`]);
  }
  const journal = lignes.filter(([debut]) => debut <= t).map(([, h, texte]) => ({ heure: h, texte }));

  const fini = t >= 10.2;
  return {
    pastille: !r
      ? { texte: "Exemple", ton: "pret" } // aucune recherche n'a eu lieu : rien n'est présenté comme fait
      : fini
        ? { texte: "Terminé", ton: "fini" }
        : t < 0.2
          ? { texte: "Prête", ton: "pret" }
          : { texte: "En cours", ton: "cours" },
    heure: journal.at(-1)?.heure ?? "",
    aida: { etat: ea, sous: sousAida, progres: borne((t - 2.2) / 4.4) },
    outils: [
      { nom: "Ton profil", picto: "user", etat: eo },
      { nom: "Métiers", picto: "livre", etat: eo },
      { nom: "Anti-arnaque", picto: "bouclier", etat: eo },
    ],
    noeuds,
    aretes: {
      site1: site1.etat,
      site2: site2.etat,
      outils: eo,
      seuil: es,
      whatsapp: whatsapp.etat,
      liste: el,
    },
    journal,
  };
}
