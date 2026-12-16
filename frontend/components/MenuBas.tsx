"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { Icone } from "./Icones";
import styles from "./MenuBas.module.css";

/** Le menu du téléphone. Sur grand écran, celui de l'en-tête le remplace. */
export function MenuBas() {
  const chemin = usePathname();
  return (
    <nav aria-label="Menu principal" className={styles.menu}>
      <Link href="/offres" aria-current={chemin.startsWith("/offres") ? "page" : undefined}>
        <Icone nom="offres" taille={24} />
        Mes offres
      </Link>
      <Link href="/profil" aria-current={chemin === "/profil" ? "page" : undefined}>
        <Icone nom="profil" taille={24} />
        Ma mission
      </Link>
    </nav>
  );
}
