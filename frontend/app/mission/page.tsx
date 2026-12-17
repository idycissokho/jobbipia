import type { Metadata } from "next";

import { MaMission } from "@/components/mission/MaMission";

export const metadata: Metadata = { title: "Ma mission · JobBip IA" };

/** Ma mission (F28, maquettes `etapes/Tableau` et `TableauBureau`). */
export default function PageMission() {
  return <MaMission />;
}
