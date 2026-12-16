import type { Metadata } from "next";

import { Discussion } from "@/components/aida/Discussion";

export const metadata: Metadata = { title: "Aïda · JobBip IA" };

/** La discussion avec Aïda (F25) : rien n'est gardé avant l'accord et le numéro WhatsApp (ADR 0006). */
export default function PageAida() {
  return <Discussion />;
}
