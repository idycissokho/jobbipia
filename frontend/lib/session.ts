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
  essayer(() => JSON.parse(localStorage.getItem(OFFRES) ?? "null") as Offres | null);

export const profilVerifie = () => essayer(() => localStorage.getItem(VERIFIE)) !== null;
export const noterProfilVerifie = () => essayer(() => localStorage.setItem(VERIFIE, "oui"));

/** À la déconnexion et à la suppression : le téléphone est peut-être partagé. */
export const toutOublier = () =>
  essayer(() => {
    localStorage.removeItem(OFFRES);
    localStorage.removeItem(VERIFIE);
  });
