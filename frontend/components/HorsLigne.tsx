"use client";

import { useEffect } from "react";

/** Installe la lecture hors ligne. Pas pendant le développement : les pages gardées y seraient vieilles. */
export function HorsLigne() {
  useEffect(() => {
    if (process.env.NODE_ENV === "production")
      navigator.serviceWorker?.register("/sw.js").catch(() => undefined);
  }, []);
  return null;
}
