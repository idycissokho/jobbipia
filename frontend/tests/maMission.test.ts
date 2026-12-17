import assert from "node:assert/strict";
import { test } from "node:test";

import type { Tableau } from "../lib/api.ts";
import { apresRelance, resume } from "../lib/maMission.ts";

const TABLEAU: Tableau = {
  prenom: "Awa",
  metier: "commercial",
  ville: "Dakar",
  contrats: ["cdi", "cdd"],
  seuil: 70,
  heure_bip: 7,
  pour_toi: 3,
  nouvelles: 1,
  relance_possible: true,
  offres: [],
};

test("la mission en une ligne, comme dans la maquette", () => {
  assert.equal(resume(TABLEAU), "Commerce et vente · Dakar · CDI, CDD · bip à 7 h");
  assert.equal(
    resume({ ...TABLEAU, ville: null, contrats: ["stage"], heure_bip: 18 }),
    "Commerce et vente · Tout le Sénégal · Stage · bip à 18 h",
  );
});

test("après une relance sans rien de nouveau, Aïda le dit franchement", () => {
  assert.equal(
    apresRelance({ ...TABLEAU, nouvelles: 0 }),
    "Rien de nouveau depuis ce matin. Voici toujours tes meilleures offres.",
  );
  assert.equal(apresRelance(TABLEAU), null);
});
