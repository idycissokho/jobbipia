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
  recherche: (
    <>
      <circle cx="11" cy="11" r="6.5" />
      <path d="M16 16l4.5 4.5" />
    </>
  ),
  pin: (
    <>
      <path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z" />
      <circle cx="12" cy="10" r="2.3" />
    </>
  ),
  relance: <path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6" />,
  doc: <path d="M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h6" />,
  crayon: <path d="M4 20l4-1 11-11-3-3L5 16zM14 6l3 3" />,
  idee: (
    <path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z" />
  ),
  cadenas: (
    <>
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V8a4 4 0 0 1 8 0v3" />
    </>
  ),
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
