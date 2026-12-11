import type { Canal } from "@/lib/api";

import styles from "./commun.module.css";
import { Icone } from "./Icones";

export function ChoixCanal({ canal, choisir }: { canal: Canal; choisir: (canal: Canal) => void }) {
  return (
    <fieldset className={styles.groupe}>
      <legend>Où te biper ?</legend>
      <div className={styles.choix}>
        {(["whatsapp", "email"] as const).map((c) => (
          <button
            key={c}
            type="button"
            className={styles.option}
            aria-pressed={canal === c}
            onClick={() => choisir(c)}
          >
            <Icone nom={c === "whatsapp" ? "whatsapp" : "mail"} />
            {c === "whatsapp" ? "WhatsApp" : "Mail"}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
