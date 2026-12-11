/** Ce que le téléphone garde : la dernière liste d'offres, lisible sans connexion, et rien d'autre. */
import type { Offres } from "./api.ts";

const OFFRES = "jobbip-offres";
const VERIFIE = "jobbip-profil-verifie";

function essayer<T>(action: () => T): T | null {
  try {
    return action(); // refusé en navigation privée, ou plein
  } catch {
    return null;
  }
}

export const garderLesOffres = (offres: Offres) =>
  essayer(() => localStorage.setItem(OFFRES, JSON.stringify(offres)));
export const offresGardees = () =>
  essayer(() => {
    const gardees = JSON.parse(localStorage.getItem(OFFRES) ?? "null") as Offres | null;
    return gardees && aujourdhui(gardees);
  });

/** La liste date peut-être de plusieurs jours : on recompte, et on retire ce qui est fermé. */
export function aujourdhui(gardees: Offres, maintenant = new Date()): Offres {
  const jour = Date.parse(maintenant.toISOString().slice(0, 10)); // Dakar est à l'heure UTC
  const offres = gardees.offres
    .map((o) => ({
      ...o,
      jours_restants: o.date_limite === null ? null : (Date.parse(o.date_limite) - jour) / 86_400_000,
    }))
    .filter((o) => o.jours_restants === null || o.jours_restants >= 0);
  return { total: offres.length, offres };
}

export const profilVerifie = () => essayer(() => localStorage.getItem(VERIFIE)) !== null;
export const noterProfilVerifie = () => essayer(() => localStorage.setItem(VERIFIE, "oui"));

/** Dès que la session finit ou change : le téléphone est peut-être partagé. */
export const toutOublier = () =>
  essayer(() => {
    localStorage.removeItem(OFFRES);
    localStorage.removeItem(VERIFIE);
  });
