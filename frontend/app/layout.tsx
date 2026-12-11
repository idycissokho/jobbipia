import type { Metadata, Viewport } from "next";
import { Lexend } from "next/font/google";
import type { ReactNode } from "react";

import { HorsLigne } from "@/components/HorsLigne";
import { OR } from "@/lib/marque";

import "./globals.css";

// Téléchargée à la construction puis servie par le site : rien n'est demandé à Google par le visiteur.
const lexend = Lexend({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
  variable: "--police",
});

export const metadata: Metadata = {
  title: "JobBip IA",
  description: "Une offre pour toi ? On te bipe.",
  icons: { icon: "/favicon.svg", apple: "/apple-touch-icon.png" },
};

export const viewport: Viewport = { themeColor: OR };

export default function Racine({ children }: { children: ReactNode }) {
  return (
    <html lang="fr" className={lexend.variable}>
      <body>
        {children}
        <HorsLigne />
      </body>
    </html>
  );
}
