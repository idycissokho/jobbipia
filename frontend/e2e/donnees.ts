/** Fausses réponses de l'API, typées comme les vraies. */
import type { Page } from "@playwright/test";

import type { Offre, Offres, Profil, Reglages, Tableau } from "../lib/api.ts";

export const PROFIL: Profil = {
  prenom: "Awa",
  email: "awa@exemple.sn",
  metier: "comptabilite",
  ville: "Dakar",
  contrats: ["cdi", "cdd"],
  annees_experience: 3,
  diplome: "bac+3",
  seuil: 70,
  heure_bip: 7,
};
export const REGLAGES: Reglages = {
  canal: "whatsapp",
  telephone: "+221770000000",
  telephone_confirme: false,
  actifs: true,
  lien_confirmation: "https://wa.me/221330000000?text=JobBip%20ab12cd34",
};
const offre = (id: number, change: Partial<Offre> = {}): Offre => ({
  id,
  titre: "Stage, assistant comptable",
  entreprise: "Cabinet Exemple Audit",
  ville: "Dakar",
  contrat: "stage",
  date_limite: "2026-12-20",
  jours_restants: 10,
  site: "Liggeybi",
  lien: "https://exemple.sn/1",
  score: 82,
  tu_as: ["Ton métier", "Dakar", "Stage"],
  il_manque: ["1 an d'expérience demandé"],
  a_verifier: ["Diplôme : non précisé"],
  nouvelle: false,
  ...change,
});
export const OFFRES: Offres = {
  total: 3,
  offres: [
    offre(1),
    offre(2, { titre: "Comptable", contrat: "cdi", score: 76, date_limite: null, jours_restants: null }),
    offre(3, { titre: "Auditeur senior", contrat: "cdi", score: 48 }),
  ],
};

export const TABLEAU: Tableau = {
  prenom: "Awa",
  metier: "comptabilite",
  ville: "Dakar",
  contrats: ["cdi", "cdd"],
  seuil: 70,
  heure_bip: 7,
  pour_toi: 2,
  nouvelles: 1,
  relance_possible: true,
  offres: OFFRES.offres.map((o, i) => ({ ...o, nouvelle: i === 0 })),
};

type Reponse = { statut?: number; corps?: unknown };
/** Répond à la place de l'API ; renvoie ce que le site a demandé. */
export async function simuler(page: Page, reponses: Record<string, Reponse>) {
  const demandes: { cle: string; corps: unknown }[] = [];
  await page.route("**/api/**", (route) => {
    const demande = route.request();
    const cle = `${demande.method()} ${new URL(demande.url()).pathname.slice(4)}`;
    let envoye: unknown;
    try {
      envoye = demande.postDataJSON() as unknown;
    } catch {
      envoye = { type: demande.headers()["content-type"], taille: demande.postDataBuffer()?.length ?? 0 }; // un PDF
    }
    demandes.push({ cle, corps: envoye });
    const { statut = 200, corps } = reponses[cle] ?? { statut: 404, corps: { message: "?" } };
    return corps === undefined
      ? route.fulfill({ status: statut === 200 ? 204 : statut })
      : route.fulfill({ status: statut, json: corps });
  });
  return demandes;
}

export const CONNECTEE: Record<string, Reponse> = {
  "GET /connexion": {},
  "GET /profil": { corps: PROFIL },
  "GET /bips": { corps: REGLAGES },
  "GET /offres": { corps: OFFRES },
  "GET /ma-mission": { corps: TABLEAU },
  "GET /activite": { statut: 204 },
};
