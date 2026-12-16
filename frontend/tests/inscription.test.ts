import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import type { Offre } from "../lib/api.ts";
import { SITES_LUS } from "../lib/choix.ts";
import { MESSAGES, numeroValable } from "../lib/inscription.ts";
import { aujourdhui } from "../lib/session.ts";
import { combien, limite, numero, reste } from "../lib/textes.ts";

test("numéros", () => {
  for (const bon of ["770000000", "+221 77 000 00 00", "00221770000000"]) assert.ok(numeroValable(bon), bon);
  for (const faux of ["", "338000000", "77 000 00", "+33612345678"]) assert.ok(!numeroValable(faux), faux);
  assert.equal(numero("+221770000000"), "77 000 00 00");
});

test("les messages sont ceux de l'API", () => {
  const api = readFileSync("../backend/jobbip/api/schemas.py", "utf8");
  for (const [champ, message] of Object.entries(MESSAGES))
    if (champ !== "annees_experience") assert.ok(api.includes(`"${champ}": "${message}"`), champ);
});

test("les sites annoncés sont ceux qu'on lit vraiment", () => {
  const collecte = readFileSync("../backend/jobbip/collecte/__init__.py", "utf8");
  // Le dictionnaire SITES, avec ou sans type, sur une ou plusieurs lignes.
  const actifs = /^SITES(?::[^=\n]*)? = \{([\s\S]*?)\}/m.exec(collecte)?.[1] ?? "";
  assert.deepEqual(
    [...actifs.matchAll(/"([^"]+)"\s*:/g)].map((m) => m[1]),
    SITES_LUS,
  );
});

test("la liste gardée est remise à jour, sans les offres fermées", () => {
  const offres = ["2026-12-13", "2026-12-15", "2026-12-20", null].map((date_limite, id) => ({
    ...({} as Offre),
    id,
    date_limite,
    jours_restants: 3,
  }));
  const { total, offres: restantes } = aujourdhui({ total: 4, offres }, new Date("2026-12-15T09:00:00Z"));
  assert.equal(total, 3);
  assert.deepEqual(
    restantes.map((o) => [o.id, o.jours_restants]),
    [
      [1, 0],
      [2, 5],
      [3, null],
    ],
  );
});

test("dates et nombres", () => {
  assert.equal(limite("2026-12-20", 10), "Jusqu’au 20 décembre, encore 10 jours");
  assert.equal(limite("2027-01-01", 1), "Jusqu’au 1er janvier, encore 1 jour");
  assert.equal(limite(null, null), "Date limite : non précisée");
  assert.equal(reste(0), "Dernier jour");
  assert.deepEqual([0, 1, 2].map(combien), [
    "Pas d’offre aujourd’hui",
    "1 offre pour toi",
    "2 offres pour toi",
  ]);
});
