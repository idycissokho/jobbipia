import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

import { CONNECTEE, simuler, TABLEAU } from "./donnees.ts";

const SITE = { nouvelles: 4, doublons: 1, expirees: 2, en_panne: false };
const PASSAGE = {
  debut: "2026-12-17T07:00:12Z",
  fin: "2026-12-17T07:03:40Z",
  avec_collecte: true,
  sites: [
    { ...SITE, site: "Liggeybi", lues: 24, pretes: 9, ecartees: 12 },
    { ...SITE, site: "Expat-Dakar", lues: 71, pretes: 20, ecartees: 45 },
  ],
  raisons: [],
};
const DEJA = "Tu as déjà relancé Aïda aujourd’hui. Reviens demain.";

async function verifierAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => `${v.id} : ${v.nodes[0]?.html}`)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
}

test.beforeEach(async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" }); // le flux va droit à sa fin
});

test("Ma mission montre la mission, la recherche du matin et les offres du jour", async ({ page }) => {
  await simuler(page, { ...CONNECTEE, "GET /activite": { corps: PASSAGE } });
  await page.goto("/mission");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Bonjour Awa. Voici ta mission.");
  await expect(page.getByText("Comptabilité et finance · Dakar · CDI, CDD · bip à 7 h")).toBeVisible();
  await expect(page.getByRole("link", { name: "Modifier" })).toHaveAttribute("href", "/profil");

  const recherche = page.getByRole("region", { name: "Recherche de ce matin" });
  await expect(recherche).toContainText("Terminé · 07:03");
  await expect(recherche).toContainText("95vérifiées");
  await expect(recherche).toContainText("57écartées");
  await expect(recherche).toContainText("2pour toi");

  const offres = page.getByRole("list", { name: "Offres du jour" }).getByRole("listitem");
  await expect(offres).toHaveCount(3);
  await expect(offres.nth(0)).toContainText("Nouvelle");
  await expect(offres.nth(1)).not.toContainText("Nouvelle");
  await expect(page.getByRole("link", { name: "Voir toutes mes offres" })).toHaveAttribute("href", "/offres");
  await expect(page.getByText("Une fois par jour, sur les offres les plus récentes.")).toBeVisible();
  await verifierAccessible(page);
});

test("sans passage, seul « pour toi » est montré : aucun chiffre inventé", async ({ page }) => {
  await simuler(page, CONNECTEE);
  await page.goto("/mission");
  const recherche = page.getByRole("region", { name: "Recherche de ce matin" });
  await expect(recherche).toContainText("2pour toi");
  await expect(recherche).not.toContainText("vérifiées");
  await expect(recherche).not.toContainText("Terminé");
});

test("Relancer Aïda joue le flux puis dit honnêtement qu'il n'y a rien de nouveau", async ({ page }) => {
  const demandes = await simuler(page, {
    ...CONNECTEE,
    "POST /relance": { corps: { ...TABLEAU, nouvelles: 0, relance_possible: false } },
  });
  await page.goto("/mission");
  await page.getByRole("button", { name: "Relancer Aïda" }).click();
  await expect(page.getByText("cherche pour toi…").or(page.getByText("a fini sa recherche"))).toBeVisible();
  await page.getByRole("button", { name: "Voir ce que j’ai trouvé" }).click();
  await expect(
    page.getByText("Rien de nouveau depuis ce matin. Voici toujours tes meilleures offres."),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Relancer Aïda" })).toBeDisabled();
  await expect(page.getByText(DEJA)).toBeVisible();
  expect(demandes.filter((d) => d.cle === "POST /relance")).toHaveLength(1);
  await verifierAccessible(page);
});

test("une relance qui trouve du nouveau ne dit rien de plus", async ({ page }) => {
  await simuler(page, { ...CONNECTEE, "POST /relance": { corps: { ...TABLEAU, relance_possible: false } } });
  await page.goto("/mission");
  await page.getByRole("button", { name: "Relancer Aïda" }).click();
  await page.getByRole("button", { name: "Voir ce que j’ai trouvé" }).click();
  await expect(page.getByRole("heading", { name: "Tes offres du jour" })).toBeVisible();
  await expect(page.getByText("Rien de nouveau")).toHaveCount(0);
});

test("relance déjà faite aujourd'hui : le bouton est éteint et le dit", async ({ page }) => {
  await simuler(page, {
    ...CONNECTEE,
    "GET /ma-mission": { corps: { ...TABLEAU, relance_possible: false } },
  });
  await page.goto("/mission");
  await expect(page.getByRole("button", { name: "Relancer Aïda" })).toBeDisabled();
  await expect(page.getByText(DEJA)).toBeVisible();
});

test("un 429 de l'API éteint le bouton (deux onglets)", async ({ page }) => {
  await simuler(page, { ...CONNECTEE, "POST /relance": { statut: 429, corps: { message: DEJA } } });
  await page.goto("/mission");
  await page.getByRole("button", { name: "Relancer Aïda" }).click();
  await page.getByRole("button", { name: "Voir ce que j’ai trouvé" }).click();
  await expect(page.getByRole("button", { name: "Relancer Aïda" })).toBeDisabled();
  await expect(page.getByText(DEJA)).toHaveCount(1);
});

test("le détail d'une offre s'ouvre dans la page, avec « Postuler sur … »", async ({ page }) => {
  await simuler(page, CONNECTEE);
  await page.goto("/mission");
  await page
    .getByRole("list", { name: "Offres du jour" })
    .getByRole("listitem")
    .first()
    .getByRole("button")
    .click();
  await expect(page.getByRole("link", { name: /Postuler sur Liggeybi/ })).toHaveAttribute(
    "href",
    "https://exemple.sn/1",
  );
  await verifierAccessible(page);
  await page.getByRole("button", { name: "Retour à Ma mission" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Bonjour Awa. Voici ta mission.");
});

test("le menu a trois onglets, Ma mission est actif", async ({ page }, info) => {
  await simuler(page, CONNECTEE);
  await page.goto("/mission");
  const nom = info.project.name === "mobile" ? "Menu principal" : "Menu";
  const menu = page.getByRole("navigation", { name: nom, exact: true });
  await expect(menu.getByRole("link")).toHaveText(["Ma mission", "Mes offres", "Mon profil"]);
  await expect(menu.getByRole("link", { name: "Ma mission" })).toHaveAttribute("aria-current", "page");
});

test("sans session, Ma mission mène à la connexion", async ({ page }) => {
  await simuler(page, { "GET /ma-mission": { statut: 401, corps: { message: "Connecte-toi." } } });
  await page.goto("/mission");
  await expect(page).toHaveURL(/\/connexion/);
});

test("revenir pendant la relance : le bouton reste éteint et le résultat arrive quand même", async ({
  page,
}) => {
  await simuler(page, CONNECTEE);
  let repondre = () => {};
  const reponse = new Promise<void>((r) => (repondre = r));
  await page.route("**/api/relance", async (route) => {
    await reponse;
    await route.fulfill({ json: { ...TABLEAU, nouvelles: 0, relance_possible: false } });
  });
  await page.goto("/mission");
  await page.getByRole("button", { name: "Relancer Aïda" }).click();
  await page.getByRole("button", { name: "Retour à Ma mission" }).click();
  await expect(page.getByRole("button", { name: "Relancer Aïda" })).toBeDisabled();
  await page.getByRole("button", { name: "Voir Aïda travailler" }).click();
  await page.getByRole("button", { name: "Retour à Ma mission" }).click();
  repondre();
  await expect(
    page.getByText("Rien de nouveau depuis ce matin. Voici toujours tes meilleures offres."),
  ).toHaveCount(1);
  await expect(page.getByText(DEJA)).toBeVisible();
});
