import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

import { simuler } from "./donnees.ts";

const SITE = { nouvelles: 4, doublons: 1, expirees: 2, en_panne: false };
const PASSAGE = {
  debut: "2026-12-16T07:00:12Z",
  fin: "2026-12-16T07:03:40Z",
  avec_collecte: true,
  sites: [
    { ...SITE, site: "Liggeybi", lues: 24, pretes: 9, ecartees: 12 },
    { ...SITE, site: "Expat-Dakar", lues: 71, pretes: 20, ecartees: 45 },
  ],
  raisons: [{ raison: "demande d'argent", nombre: 3 }],
};

/** Le flux visible à cette largeur : le grand à partir de 1200 px, celui en hauteur en dessous. */
const fluxVisible = (page: Page) => page.locator("[data-flux]").filter({ visible: true });

test.beforeEach(async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" }); // le flux s'arrête sur sa fin, sans animation
});

test("le flux montre les vrais chiffres du dernier passage", async ({ page }) => {
  const demandes = await simuler(page, { "GET /activite": { corps: PASSAGE } });
  await page.goto("/");
  const flux = fluxVisible(page);
  await expect(flux).toHaveCount(1);
  await expect(flux).toContainText("95 vérifiées, 57 écartées, 29 gardées.");
  await expect(flux).toContainText("4 nouvelles annonces");
  await expect(flux).toContainText("Terminé");
  await expect(flux).toContainText("29 offres gardées, prêtes à comparer");
  await expect(flux).toContainText("07:03");
  // pour un lecteur d'écran, les chiffres sont dits une fois, sans l'animation
  await expect(
    page
      .locator("#flux")
      .getByText(/Recherche du matin d’Aïda\..*29 offres gardées/)
      .first(),
  ).toBeAttached();
  expect(demandes.map((d) => d.cle)).toEqual(["GET /activite"]);
});

test("sans passage, aucun chiffre n'est inventé", async ({ page }) => {
  await simuler(page, { "GET /activite": { statut: 204 } });
  await page.goto("/");
  const flux = fluxVisible(page);
  await expect(flux).toContainText("Exemple : aucune recherche n’a encore eu lieu.");
  const texte = (await flux.innerText()).replace(/70 %|7 h/g, "");
  expect(texte).not.toMatch(/\d/);
});

test("une panne de l'API laisse le flux sans chiffres", async ({ page }) => {
  await simuler(page, { "GET /activite": { statut: 503, corps: { message: "panne" } } });
  await page.goto("/");
  await expect(fluxVisible(page)).toContainText("Exemple : aucune recherche n’a encore eu lieu.");
});

test("les boutons mènent aux étapes, l'étiquette Agent IA est visible", async ({ page }) => {
  await simuler(page, { "GET /activite": { statut: 204 } });
  await page.goto("/");
  const versAida = page.getByRole("link", { name: /Chercher (un emploi )?avec Aïda/ });
  expect(await versAida.count()).toBeGreaterThanOrEqual(3);
  for (const lien of await versAida.all()) await expect(lien).toHaveAttribute("href", "/commencer");
  await expect(page.getByRole("link", { name: "Voir l’offre" })).toHaveAttribute("href", "/commencer");
  await expect(page.getByText("Pas pour moi")).toHaveCount(0);
  await expect(page.getByText("Agent IA · gratuit · sans inscription")).toBeVisible();
  await expect(fluxVisible(page).getByText("Agent IA", { exact: true })).toBeVisible();
});

test("la mise en page suit la largeur de l'écran, sans défilement de côté", async ({ page }) => {
  await simuler(page, { "GET /activite": { corps: PASSAGE } });
  await page.goto("/");
  const largeur = page.viewportSize()!.width;
  const flux = fluxVisible(page);
  const boite = (await flux.locator(":scope > div").boundingBox())!;
  if (largeur > 1200) {
    expect(boite.width).toBe(1128);
    await expect(page.getByRole("navigation", { name: "Sections" })).toBeVisible();
  } else {
    expect(boite.width).toBeLessThanOrEqual(largeur);
    await expect(page.getByRole("navigation", { name: "Sections" })).toBeHidden();
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("un petit téléphone voit tout le flux, réduit", async ({ page }) => {
  await page.setViewportSize({ width: 340, height: 740 });
  await simuler(page, { "GET /activite": { corps: PASSAGE } });
  await page.goto("/");
  const plan = fluxVisible(page);
  await expect(plan).toContainText("Terminé");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("l'animation avance quand on la regarde, et attend hors de l'écran", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.setViewportSize({ width: 390, height: 600 });
  await simuler(page, { "GET /activite": { corps: PASSAGE } });
  await page.goto("/");
  const flux = fluxVisible(page);
  await page.waitForTimeout(1500);
  await expect(flux).toContainText("Prête"); // hors de l'écran : en pause
  await flux.scrollIntoViewIfNeeded();
  await expect(flux).toContainText("En cours", { timeout: 3000 });
});

test("l'accueil est accessible", async ({ page }) => {
  await simuler(page, { "GET /activite": { corps: PASSAGE } });
  await page.goto("/");
  await expect(fluxVisible(page)).toContainText("Terminé");
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => `${v.id} : ${v.nodes[0]?.html}`)).toEqual([]);
});
