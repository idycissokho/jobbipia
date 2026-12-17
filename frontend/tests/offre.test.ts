import assert from "node:assert/strict";
import { test } from "node:test";

import type { Offre } from "../lib/api.ts";
import { avis, manque } from "../lib/offre.ts";

const OFFRE: Offre = {
  id: 1,
  titre: "Commercial terrain",
  entreprise: "Exemple SARL",
  ville: "Dakar",
  contrat: "cdd",
  date_limite: "2026-12-24",
  jours_restants: 8,
  site: "Expat-Dakar",
  lien: "https://www.expat-dakar.com/annonce/1",
  score: 82,
  tu_as: ["Ton métier", "Dakar"],
  il_manque: ["Permis B"],
  a_verifier: [],
  nouvelle: false,
};

test("ce qui manque, sur la carte", () => {
  assert.equal(manque(OFFRE), "Il te manque : Permis B");
  assert.equal(
    manque({ ...OFFRE, il_manque: [], a_verifier: ["Bac+2 demandé"] }),
    "À vérifier : Bac+2 demandé",
  );
  assert.equal(manque({ ...OFFRE, il_manque: [], a_verifier: [] }), null);
});

test("l'avis d'Aïda suit ce qui manque et la date", () => {
  assert.equal(
    avis(OFFRE),
    "Il ne te manque qu’un point : Permis B. Je te conseille de postuler, il reste 8 jours.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: [], jours_restants: null }),
    "Tout ce que l’annonce demande est dans ton profil. Je te conseille de postuler.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: [], jours_restants: 0 }),
    "Tout ce que l’annonce demande est dans ton profil. Je te conseille de postuler, c’est le dernier jour.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: ["Permis B", "Anglais"] }),
    "Il te manque plusieurs points. Lis bien l’annonce avant de postuler.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: [], a_verifier: ["Diplôme : non précisé"] }),
    "L’annonce ne dit pas tout. Lis-la bien avant de postuler.",
  );
});
