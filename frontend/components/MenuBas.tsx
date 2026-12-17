"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { ONGLETS } from "@/lib/onglets";

import { Picto } from "./aida/Picto";
import styles from "./MenuBas.module.css";

/** Le menu du téléphone. Sur grand écran, celui de l'en-tête le remplace. */
export function MenuBas() {
  const chemin = usePathname();
  return (
    <nav aria-label="Menu principal" className={styles.menu}>
      {ONGLETS.map((o) => (
        <Link key={o.chemin} href={o.chemin} aria-current={chemin.startsWith(o.chemin) ? "page" : undefined}>
          <span className={styles.trait} />
          <Picto nom={o.picto} taille={22} />
          {o.nom}
        </Link>
      ))}
    </nav>
  );
}
