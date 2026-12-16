import assert from "node:assert/strict";
import { globSync, readFileSync } from "node:fs";
import { test } from "node:test";

import * as marque from "../lib/marque.ts";

const TOKENS = "app/globals.css";
const COULEUR =
  /#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})\b|\b(?:rgb|hsl|hwb|lab|lch|oklab|oklch|color)a?\(/gi;
const jetons = readFileSync(TOKENS, "utf8");

test("une couleur ne s'écrit que dans globals.css", () => {
  // Sous Windows, globSync rend des « \ » : on les remet en « / » pour comparer.
  const fichiers = globSync("{app,components,lib}/**/*.{css,ts,tsx}")
    .map((f) => f.replaceAll("\\", "/"))
    .filter((f) => f !== TOKENS && f !== "lib/marque.ts" && f !== "lib/api-types.ts");
  assert.ok(fichiers.length > 5);
  const fautes = fichiers.flatMap((f) =>
    (readFileSync(f, "utf8").match(COULEUR) ?? []).map((c) => `${f} : ${c}`),
  );
  assert.deepEqual(fautes, []);
});

test("les couleurs données au téléphone sont celles de globals.css", () => {
  for (const [nom, valeur] of Object.entries(marque)) {
    assert.match(jetons, new RegExp(`--${nom.toLowerCase()}: ${valeur};`, "i"));
  }
});

test("chaque couleur existe dans la maquette", () => {
  const maquettes = globSync("../design/{maquettes,maquettes/aida,logo}/*.{html,svg}").map((f) =>
    readFileSync(f, "utf8"),
  );
  const connues = new Set(
    maquettes
      .join("")
      .toLowerCase()
      .match(/#[0-9a-f]{6}\b/g),
  );
  assert.deepEqual(
    (jetons.match(/#[0-9a-f]{6}\b/g) ?? []).filter((c) => !connues.has(c)),
    [],
  );
});

test("chaque var(--…) utilisée est définie", () => {
  const definies = new Set([...jetons.matchAll(/(--[\w-]+):/g)].map((m) => m[1]).concat("--police"));
  for (const f of globSync("{app,components}/**/*.{css,tsx}")) {
    for (const [, nom] of readFileSync(f, "utf8").matchAll(/var\((--[\w-]+)/g))
      assert.ok(definies.has(nom), `${f} : ${nom}`);
  }
});
