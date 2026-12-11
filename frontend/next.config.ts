import type { NextConfig } from "next";

const developpement = process.env.NODE_ENV === "development";
const api = process.env.API_URL ?? "http://127.0.0.1:8010";

// « unsafe-inline » : les pages sont statiques, Next.js y écrit ses scripts sans pouvoir les signer.
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${developpement ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const config: NextConfig = {
  poweredByHeader: false,
  // Le navigateur ne parle qu'au site : le cookie de connexion suit, sans CORS (ADR 0004).
  rewrites: async () => [{ source: "/api/:chemin*", destination: `${api}/:chemin*` }],
  headers: async () => [
    {
      source: "/((?!api/).*)",
      headers: [
        { key: "Content-Security-Policy", value: csp },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        { key: "Strict-Transport-Security", value: "max-age=31536000" },
      ],
    },
  ],
};

export default config;
