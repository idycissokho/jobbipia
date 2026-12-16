import type { ReactNode } from "react";

/** Les pictogrammes de la maquette Aïda : trait de 1,9 sur une grille de 24, couleur du texte. */
const DESSINS = {
  globe: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c3.2 3.6 3.2 14.4 0 18M12 3c-3.2 3.6-3.2 14.4 0 18" />
    </>
  ),
  user: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c1-4 4-6 8-6s7 2 8 6" />
    </>
  ),
  livre: <path d="M5 4h13v15H7a2 2 0 0 0-2 2zM5 21V4M9 8h5" />,
  bouclier: <path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4" />,
  filtre: <path d="M4 5h16l-6 7.5V19l-4 2v-8.5z" />,
  bulle: <path d="M5 19l1.3-3.6A7.5 7.5 0 1 1 9 18.2zM9 11h6" />,
  liste: <path d="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01" />,
  check: <path d="M5 12.5l4.5 4.5L19 7" />,
  micro: (
    <>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" />
    </>
  ),
  fleche: <path d="M5 12h14M13 6l6 6-6 6" />,
  retour: <path d="M15 5l-7 7 7 7" />,
  envoi: <path d="M4 12l16-8-6 16-3-7z" />,
  lien: <path d="M14 4h6v6M20 4l-9 9M18 14v5H5V6h5" />,
  horloge: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  eclair: <path d="M13 3L5 14h6l-1 7 8-11h-6z" />,
} as const;

export type NomPicto = keyof typeof DESSINS;

export function Picto({ nom, taille = 24 }: { nom: NomPicto; taille?: number }): ReactNode {
  return (
    <svg
      width={taille}
      height={taille}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {DESSINS[nom]}
    </svg>
  );
}
