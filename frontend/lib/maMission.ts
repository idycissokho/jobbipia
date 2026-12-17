/** Ma mission (F28, maquette `design/maquettes/etapes/Tableau.dc.html`) : ce qui s'écrit, sans IA. */
import type { Tableau } from "./api.ts";
import { type Contrat, CONTRATS, type Metier, METIERS, PARTOUT } from "./choix.ts";

/** « Commerce et vente · Dakar · CDI, CDD · bip à 7 h » */
export function resume(t: Tableau): string {
  const contrats = t.contrats.map((c) => CONTRATS[c as Contrat] ?? c).join(", ");
  const metier = METIERS[t.metier as Metier] ?? t.metier;
  return `${metier} · ${t.ville ?? PARTOUT} · ${contrats} · bip à ${t.heure_bip} h`;
}

/** Ce qu'Aïda dit après une relance : rien quand il y a du nouveau, les cartes le montrent. */
export const apresRelance = (t: Tableau): string | null =>
  t.nouvelles ? null : "Rien de nouveau depuis ce matin. Voici toujours tes meilleures offres.";
