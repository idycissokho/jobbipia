import type { MetadataRoute } from "next";

import { BRUN, OR } from "@/lib/marque";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "JobBip IA",
    short_name: "JobBip IA",
    description: "Une offre pour toi ? On te bipe.",
    lang: "fr",
    start_url: "/",
    display: "standalone",
    background_color: BRUN,
    theme_color: OR,
    icons: [
      { src: "/icone-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icone-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icone-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
