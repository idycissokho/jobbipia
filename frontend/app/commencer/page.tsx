import type { Metadata } from "next";

import { Etapes } from "@/components/etapes/Etapes";

export const metadata: Metadata = { title: "Commencer · JobBip IA" };

/** Profil, Mission, Compte (F27, ADR 0007) : rien n'est gardé avant l'accord et le numéro WhatsApp. */
export default function PageCommencer() {
  return <Etapes />;
}
