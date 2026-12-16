import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("la page s'affiche dans la police et les couleurs de la maquette", async ({ page }) => {
  const erreurs: string[] = [];
  page.on("console", (m) => m.type() === "error" && erreurs.push(m.text()));
  page.on("pageerror", (e) => erreurs.push(e.message));
  const ailleurs: string[] = [];
  page.on("request", (r) => !r.url().startsWith("http://localhost:3100/") && ailleurs.push(r.url()));

  await page.goto("/");
  await expect(page).toHaveTitle("JobBip IA");
  await expect(page.locator("html")).toHaveAttribute("lang", "fr");
  const titre = page.getByRole("heading", { level: 1 });
  await expect(titre).toHaveText(/Ne cherche plus seul\.\s*Aïda cherche un emploi pour toi\./);
  expect(await titre.evaluate((e) => getComputedStyle(e).fontFamily)).toContain("Lexend");
  expect(
    await page.evaluate(() => document.fonts.ready.then((f) => [...f].some((x) => x.status === "loaded"))),
  ).toBe(true);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(ailleurs, "rien n'est chargé depuis un autre site").toEqual([]);
  expect(erreurs).toEqual([]);
});

test("accessible", async ({ page }) => {
  await page.goto("/");
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => `${v.id} : ${v.help}`)).toEqual([]);
});

test("installable sur téléphone", async ({ page, request }) => {
  await page.goto("/");
  const lien = await page.locator('link[rel="manifest"]').getAttribute("href");
  const manifeste = await (await request.get(lien!)).json();
  expect(manifeste).toMatchObject({ name: "JobBip IA", display: "standalone", lang: "fr" });
  const icones = [
    ...manifeste.icons.map((i: { src: string }) => i.src),
    "/favicon.svg",
    "/apple-touch-icon.png",
  ];
  for (const icone of icones) expect((await request.get(icone)).ok(), icone).toBe(true);
  await expect(page.locator('meta[name="theme-color"]')).toHaveAttribute("content", "#E3AE55");
});

test("le site transmet les demandes à l'API, avec l'origine et le cookie", async ({ page }) => {
  await page.goto("/");
  const appeler = () =>
    page.evaluate(async () => {
      const r = await fetch("/api/inscription?a=1", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: '{"prenom":"Ndèye"}',
      });
      return r.json();
    });
  expect(await appeler()).toMatchObject({
    methode: "POST",
    chemin: "/inscription?a=1",
    corps: '{"prenom":"Ndèye"}',
    origin: "http://localhost:3100",
    taille: "19", // l'API refuse un message dont la taille est inconnue
  });
  expect(await appeler()).toMatchObject({ cookie: "session=essai" });
  expect(await page.evaluate(() => document.cookie)).toBe("");
});

test("en-têtes de sécurité", async ({ request }) => {
  const entetes = (await request.get("/")).headers();
  expect(entetes["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(entetes["x-content-type-options"]).toBe("nosniff");
  expect(entetes["strict-transport-security"]).toContain("max-age=");
  expect(entetes["x-powered-by"]).toBeUndefined();
});
