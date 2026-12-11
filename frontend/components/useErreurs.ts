import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";

import { ErreurApi } from "@/lib/api";
import { toutOublier } from "@/lib/session";

/** Traduit une erreur de l'API en messages ; si la session est finie, retour à la connexion. */
export function useErreurs() {
  const routeur = useRouter();
  const [erreurs, setErreurs] = useState<Record<string, string>>({});
  const attraper = useCallback(
    (e: unknown) => {
      if (e instanceof ErreurApi && e.statut === 401) {
        toutOublier();
        return routeur.replace("/connexion");
      }
      if (!(e instanceof ErreurApi)) return setErreurs({ general: "Réessaie dans quelques minutes." });
      setErreurs(Object.keys(e.champs).length ? e.champs : { general: e.message });
    },
    [routeur],
  );
  return { erreurs, setErreurs, attraper };
}
