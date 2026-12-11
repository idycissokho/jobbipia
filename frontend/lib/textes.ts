/** Dates et nombres en français. */

/** « 2026-12-20 » -> « 20 décembre » ; l'heure de midi évite un décalage d'un jour. */
export function jour(date: string): string {
  const texte = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", timeZone: "UTC" }).format(
    new Date(`${date}T12:00:00Z`),
  );
  return texte.replace(/^1 /, "1er ");
}

export function reste(jours: number | null): string {
  if (jours === null) return "Date limite : non précisée";
  if (jours <= 0) return "Dernier jour";
  return `Encore ${jours} jour${jours > 1 ? "s" : ""}`;
}

export function limite(date: string | null, jours: number | null): string {
  if (date === null) return "Date limite : non précisée";
  const suite = reste(jours);
  return `Jusqu’au ${jour(date)}, ${suite.charAt(0).toLowerCase()}${suite.slice(1)}`;
}

export const combien = (nombre: number) =>
  nombre === 0 ? "Pas d’offre aujourd’hui" : `${nombre} offre${nombre > 1 ? "s" : ""} pour toi`;

/** « +221770000000 » -> « 77 000 00 00 » */
export const numero = (e164: string) => e164.replace(/^\+221(\d{2})(\d{3})(\d{2})(\d{2})$/, "$1 $2 $3 $4");
