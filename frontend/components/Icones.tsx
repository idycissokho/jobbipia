import type { ReactNode } from "react";

/** Les dessins de la maquette : un trait de 2, sur une grille de 24. */
const TRACES = {
  pause: "M9 6v12M15 6v12",
  lecture: "M8 5l11 7-11 7z",
  oui: "M5 12.5l4.5 4.5L19 7.5",
  non: "M7 7l10 10M17 7L7 17",
  whatsapp: "M4 5h16v11H10l-5 4v-4H4z",
  mail: "M3 6h18v12H3zM3 7l9 6 9-6",
  bas: "M6 9l6 6 6-6",
  retour: "M15 5l-7 7 7 7",
  offres: "M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.4 6.7 19.4l1.2-6L3.4 9.3l6-.7z",
  profil: "M12 12a4 4 0 1 0 0-8a4 4 0 0 0 0 8M4.5 20c1-4 4-5.5 7.5-5.5s6.5 1.5 7.5 5.5",
} as const;

export function Icone({ nom, taille = 22 }: { nom: keyof typeof TRACES; taille?: number }): ReactNode {
  return (
    <svg
      width={taille}
      height={taille}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={TRACES[nom]} />
    </svg>
  );
}
