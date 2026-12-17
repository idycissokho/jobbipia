/** Ce qu'Aïda dit d'une offre, par règles et sans IA : la carte et le détail (F25, repris par Ma mission). */
import type { Offre } from "./api.ts";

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
