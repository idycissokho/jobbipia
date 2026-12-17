import { redirect } from "next/navigation";

/** L'ancienne discussion avec Aïda (F25) est remplacée par les étapes (F27) : un ancien lien y mène. */
export default function PageAida() {
  redirect("/commencer");
}
