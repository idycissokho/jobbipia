import assert from "node:assert/strict";
import { test } from "node:test";

import type { Activite } from "../lib/api.ts";
import { FIN, flux, releve } from "../lib/flux.ts";

const SITE = { nouvelles: 4, doublons: 1, expirees: 2, en_panne: false };
const PASSAGE: Activite = {
  debut: "2026-12-16T07:00:12Z",
  fin: "2026-12-16T07:03:40Z",
  avec_collecte: true,
  sites: [
    { ...SITE, site: "Liggeybi", lues: 24, pretes: 9, ecartees: 12 },
    { ...SITE, site: "Expat-Dakar", lues: 71, pretes: 20, ecartees: 45 },
  ],
  raisons: [
    { raison: "champ manquant : entreprise", nombre: 30 },
    { raison: "demande d'argent", nombre: 3 },
  ],
};

/** Tous les textes montrés à un moment donné, en une seule chaîne. */
function textes(t: number, activite: Activite | null): string {
  const f = flux(t, releve(activite));
  return [
    f.aida.sous,
    ...f.noeuds.map((n) => `${n.titre} ${n.sous}`),
    ...f.journal.map((j) => `${j.heure} ${j.texte}`),
    f.pastille.texte,
    f.heure,
  ].join("\n");
}

test("les chiffres montrés sont ceux du dernier passage, sommés sur les sites", () => {
  const r = releve(PASSAGE);
  assert.ok(r);
  assert.deepEqual(
    { lues: r.lues, nouvelles: r.nouvelles, ecartees: r.ecartees, gardees: r.gardees },
    { lues: 95, nouvelles: 8, ecartees: 57, gardees: 29 },
  );
  const fin = flux(FIN, r);
  assert.equal(fin.aida.sous, "95 vérifiées, 57 écartées, 29 gardées.");
  assert.deepEqual(
    fin.noeuds.filter((n) => n.cle.startsWith("site")).map((n) => [n.titre, n.sous]),
    [
      ["Liggeybi", "4 nouvelles annonces"],
      ["Expat-Dakar", "4 nouvelles annonces"],
    ],
  );
  assert.deepEqual(
    fin.journal.map((j) => [j.heure, j.texte]),
    [
      ["07:00", "J’ouvre liggeybi.com"],
      ["07:00", "J’ouvre expat-dakar.com"],
      ["07:00", "8 nouvelles annonces, 95 vérifiées en tout"],
      ["07:03", "57 écartées (surtout : champ manquant : entreprise)"],
      ["07:03", "29 offres gardées, prêtes à comparer"],
    ],
  );
  assert.equal(fin.pastille.texte, "Terminé");
  assert.equal(fin.heure, "07:03");
});

test("aucun chiffre n'est inventé : sans passage, aucun nombre nulle part", () => {
  for (const t of [0, 1, 3, 5, 7, 9, FIN]) {
    for (const vide of [null, { message: "?" } as unknown as Activite]) {
      assert.doesNotMatch(textes(t, vide).replaceAll("70 %", "").replaceAll("7 h", ""), /\d/, `t = ${t}`);
    }
  }
});

test("un passage sans collecte le dit, et ne prétend pas avoir ouvert les sites", () => {
  const journal = flux(FIN, releve({ ...PASSAGE, avec_collecte: false })).journal.map((j) => j.texte);
  assert.equal(journal[0], "Aucun site lu : les annonces déjà lues ont été revérifiées");
  assert.ok(!journal.some((j) => j.startsWith("J’ouvre")));
  assert.equal(journal[1], "95 annonces revérifiées");
  const sites = (t: number) =>
    flux(t, releve({ ...PASSAGE, avec_collecte: false }))
      .noeuds.slice(0, 2)
      .map((n) => n.sous);
  assert.deepEqual(sites(1), ["Je revérifie…", "Je revérifie…"]);
  assert.deepEqual(sites(FIN), ["24 annonces revérifiées", "71 annonces revérifiées"]);
});

test("sans passage, le flux est présenté comme un exemple, jamais comme une recherche faite", () => {
  for (const t of [0, 1, 5, FIN]) assert.equal(flux(t, null).pastille.texte, "Exemple");
  assert.equal(flux(FIN, null).aida.sous, "Exemple : aucune recherche n’a encore eu lieu.");
});

test("un site en panne le dit au lieu d'un nombre", () => {
  const [liggeybi, expat] = PASSAGE.sites;
  assert.ok(liggeybi && expat);
  const panne = { ...PASSAGE, sites: [{ ...liggeybi, en_panne: true }, expat] };
  const site = flux(FIN, releve(panne)).noeuds.find((n) => n.titre === "Liggeybi");
  assert.equal(site?.sous, "Site injoignable ce matin");
  assert.equal(flux(1, releve(panne)).noeuds[0]?.sous, "J’essaie de l’ouvrir…"); // aucun compte qui monte
  const journal = flux(FIN, releve(panne)).journal.map((j) => j.texte);
  assert.ok(journal.includes("liggeybi.com ne répond pas"));
  assert.ok(!journal.includes("J’ouvre liggeybi.com"));
});

test("les étapes s'allument dans l'ordre, puis tout est fait", () => {
  const etat = (t: number, cle: string) => flux(t, releve(PASSAGE)).noeuds.find((n) => n.cle === cle)?.etat;
  assert.equal(etat(0, "site1"), "attend");
  assert.equal(etat(1, "site1"), "actif");
  assert.equal(etat(1, "seuil"), "attend");
  assert.equal(etat(7, "seuil"), "actif");
  for (const n of flux(FIN, releve(PASSAGE)).noeuds) assert.equal(n.etat, "fait", n.cle);
  assert.equal(flux(0, releve(PASSAGE)).pastille.texte, "Prête");
});

test("pendant la lecture, le compte monte jusqu'au vrai nombre sans le dépasser", () => {
  const sous = (t: number) => flux(t, releve(PASSAGE)).noeuds[0]?.sous ?? "";
  const vus = [0.5, 1, 2, 3].map((t) => Number(sous(t).match(/\d+/)?.[0] ?? 0));
  assert.deepEqual(
    [...vus].sort((a, b) => a - b),
    vus,
  );
  assert.ok(vus.every((n) => n <= 4)); // les nouvelles de Liggeybi
});
