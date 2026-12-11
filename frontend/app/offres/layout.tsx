import type { ReactNode } from "react";

import { MesOffres } from "@/components/offres/MesOffres";

/** L'écran est ici pour rester en place, avec sa liste, quand on passe d'une offre à l'autre. */
export default function Offres({ children }: { children: ReactNode }) {
  return (
    <>
      <MesOffres />
      {children}
    </>
  );
}
