import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

import { CONNECTEE, OFFRES, PROFIL, REGLAGES, simuler } from "./donnees.ts";

async function verifierAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => `${v.id} : ${v.nodes[0]?.html}`)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
}

async function remplir(page: Page) {
  await page.getByLabel("Ton prénom").fill("Awa");
  await page.getByLabel("Métier ou domaine").selectOption("comptabilite");
  await page.getByLabel("Ta ville").selectOption("Dakar");
  await page.getByLabel("Tes années d’expérience").fill("3");
  await page.getByLabel("Ton numéro WhatsApp").fill("77 000 00 00");
  await page.getByLabel("Ton adresse mail").fill("awa@exemple.sn");
  await page.getByLabel(/J’accepte/).check();
}
const creer = (page: Page) => page.getByRole("button", { name: "Créer mon alerte" }).click();

test("s'inscrire avec WhatsApp", async ({ page }) => {
  const demandes = await simuler(page, { "POST /inscription": { statut: 202, corps: { message: "ok" } } });
  await page.goto("/#alerte");
  await expect(page.getByLabel(/J’accepte/)).not.toBeChecked();
  await remplir(page);
  await creer(page);
  await expect(page.getByText("C’est noté, Awa.")).toBeVisible();
  await expect(page.getByText(/on te bipe\s+sur WhatsApp/)).toBeVisible();
  expect(demandes).toEqual([
    {
      cle: "POST /inscription",
      corps: {
        prenom: "Awa",
        metier: "comptabilite",
        email: "awa@exemple.sn",
        annees_experience: 3,
        diplome: null,
        ville: "Dakar",
        canal: "whatsapp",
        telephone: "77 000 00 00",
        consentement: true,
      },
    },
  ]);
});

test("les oublis sont montrés, puis l'erreur de l'API", async ({ page }) => {
  const demandes = await simuler(page, {
    "POST /inscription": { statut: 422, corps: { erreurs: { prenom: "Écris ton prénom." } } },
  });
  await page.goto("/#alerte");
  await creer(page);
  for (const message of [
    "Écris ton prénom.",
    "Choisis un métier dans la liste.",
    "Écris un numéro à 9 chiffres, comme 77 000 00 00.",
    "Écris une adresse complète, comme awa@exemple.sn.",
    "Coche cette case pour continuer.",
  ])
    await expect(page.getByText(message)).toBeVisible();
  await expect(page.getByLabel("Ton prénom")).toBeFocused();
  expect(demandes).toEqual([]);
  await verifierAccessible(page);
  await remplir(page);
  await creer(page);
  await expect(page.getByText("Écris ton prénom.")).toBeVisible();
});

test("le lien du mail ouvre le compte et fait vérifier le profil une fois", async ({ page }) => {
  const demandes = await simuler(page, {
    ...CONNECTEE,
    "POST /connexion": {},
    "PUT /profil": { corps: PROFIL },
    "PUT /bips": { corps: REGLAGES },
  });
  await page.goto("/connexion#jeton=abc");
  await expect(page.getByRole("heading", { name: "C’est bien toi ?" })).toBeVisible();
  expect(demandes.filter((d) => d.cle === "POST /connexion")).toEqual([
    { cle: "POST /connexion", corps: { jeton: "abc" } },
  ]);
  expect(page.url()).not.toContain("abc");
  await expect(page.getByRole("link", { name: "Ouvrir WhatsApp" })).toHaveAttribute(
    "href",
    /^https:\/\/wa\.me\//,
  );
  await verifierAccessible(page);
  await page.getByRole("button", { name: "Enregistrer" }).click();
  await expect(page.getByText("C’est enregistré.")).toBeVisible();
  expect(demandes.find((d) => d.cle === "PUT /bips")?.corps).toEqual({
    canal: "whatsapp",
    telephone: "+221770000000",
    actifs: true,
  });
  await page.goto("/connexion");
  await expect(page).toHaveURL(/\/offres$/);
});

test("changer de numéro ou de canal ne perd rien et ne trompe pas", async ({ page }) => {
  const demandes = await simuler(page, {
    ...CONNECTEE,
    "PUT /profil": { corps: PROFIL },
    "PUT /bips": { corps: { ...REGLAGES, canal: "email", telephone: null, lien_confirmation: null } },
  });
  await page.goto("/profil");
  const whatsapp = page.getByRole("link", { name: "Ouvrir WhatsApp" });
  await expect(whatsapp).toBeVisible();
  await page.getByLabel("Ton numéro WhatsApp").fill("77");
  await expect(whatsapp).toBeHidden(); // son code était pour l'ancien numéro
  await page.getByLabel("Recevoir des bips").uncheck();
  const relu = page.waitForResponse("**/api/bips");
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await relu;
  await expect(page.getByLabel("Recevoir des bips")).not.toBeChecked();
  await expect(page.getByLabel("Ton numéro WhatsApp")).toHaveValue("77");
  await page.getByRole("button", { name: "Mail", exact: true }).click();
  await page.getByRole("button", { name: "Enregistrer" }).click();
  await expect(page.getByText("C’est enregistré.")).toBeVisible();
  expect(demandes.find((d) => d.cle === "PUT /bips")?.corps).toEqual({
    canal: "email",
    telephone: null,
    actifs: false,
  });
});

test("un lien usé : on en demande un autre", async ({ page }) => {
  await simuler(page, {
    "POST /connexion": { statut: 400, corps: { message: "Ce lien ne marche plus. Demandes-en un nouveau." } },
    "POST /connexion/lien": { statut: 202, corps: { message: "ok" } },
  });
  await page.goto("/connexion#jeton=vieux");
  await expect(page.getByText("Ce lien ne marche plus. Demandes-en un nouveau.")).toBeVisible();
  await verifierAccessible(page);
  await page.getByLabel("Ton adresse mail").fill("awa@exemple.sn");
  await page.getByRole("button", { name: "Recevoir mon lien" }).click();
  await expect(page.getByRole("heading", { name: "Regarde tes mails" })).toBeVisible();
});

test("sans connexion, les écrans privés renvoient à l'entrée", async ({ page }) => {
  await simuler(page, {
    "GET /offres": { statut: 401, corps: { message: "Connecte-toi pour continuer." } },
    "GET /connexion": { statut: 401, corps: { message: "Connecte-toi pour continuer." } },
  });
  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("jobbip-profil-verifie", "oui"));
  await page.goto("/offres");
  await expect(page.getByRole("heading", { name: "Entre sur JobBip IA" })).toBeVisible();
  expect(await page.evaluate(() => localStorage.length)).toBe(0); // téléphone peut-être partagé
});

test("voir ses offres, en ouvrir une et la recevoir", async ({ page }) => {
  const demandes = await simuler(page, {
    ...CONNECTEE,
    "POST /offres/1/envoi": {},
    "POST /offres/1/signalement": {},
  });
  await page.goto("/offres");
  await expect(page.getByRole("heading", { name: "2 offres pour toi" })).toBeVisible();
  await expect(page.getByText("Moins proches de ton profil")).toBeVisible();
  await verifierAccessible(page);
  await page.getByRole("link", { name: /Stage, assistant comptable/ }).click();
  await expect(page).toHaveURL(/\/offres\/1$/);
  await expect(page.getByText("Jusqu’au 20 décembre, encore 10 jours")).toBeVisible();
  for (const titre of ["Ce que tu as", "Ce qui te manque", "À vérifier"])
    await expect(page.getByRole("heading", { name: titre })).toBeVisible();
  await expect(page.getByRole("link", { name: /Voir l’annonce/ })).toHaveAttribute(
    "href",
    "https://exemple.sn/1",
  );
  await verifierAccessible(page);
  await page.getByRole("button", { name: "Me l’envoyer sur WhatsApp" }).click();
  await expect(page.getByText("C’est parti, l’offre est sur ton WhatsApp.")).toBeVisible();
  await page.getByRole("button", { name: "Signaler une offre louche" }).click();
  await expect(page.getByText("Merci, on va vérifier cette offre.")).toBeVisible();
  expect(demandes.find((d) => d.cle === "POST /offres/1/envoi")?.corps).toEqual({ canal: "whatsapp" });
});

test("une offre disparue et une liste vide le disent", async ({ page }) => {
  await simuler(page, { ...CONNECTEE, "GET /offres": { corps: { total: 0, offres: [] } } });
  await page.goto("/offres/99");
  await expect(page.getByText("Cette offre n’est plus disponible.")).toBeVisible();
  await page.goto("/offres");
  await expect(page.getByRole("heading", { name: "Pas d’offre aujourd’hui" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Modifier mes critères" })).toBeVisible();
});

test("une panne n'est pas une offre disparue", async ({ page }) => {
  await simuler(page, { ...CONNECTEE, "GET /offres/99": { statut: 503, corps: { message: "Réessaie." } } });
  await page.goto("/offres/99");
  await expect(page.getByRole("heading", { name: "Réessaie." })).toBeVisible();
  await expect(page.getByText("Cette offre n’est plus disponible.")).toBeHidden();
});

test("un autre filtre choisi pendant « Voir plus » garde sa liste", async ({ page }) => {
  await simuler(page, CONNECTEE);
  let liberer = () => {};
  const attente = new Promise<void>((r) => (liberer = r));
  await page.route("**/api/offres?**", async (route) => {
    const url = new URL(route.request().url());
    const [premiere] = OFFRES.offres;
    if (url.searchParams.get("debut")) {
      await attente;
      return route.fulfill({ json: { total: 60, offres: [{ ...premiere, id: 9, titre: "En retard" }] } });
    }
    if (url.searchParams.get("contrat"))
      return route.fulfill({ json: { total: 1, offres: [{ ...premiere, id: 8, titre: "Contrat CDI" }] } });
    return route.fulfill({ json: { ...OFFRES, total: 60 } });
  });
  await page.goto("/offres");
  await page.getByRole("button", { name: "Voir plus d’offres" }).click();
  await page.getByRole("button", { name: "CDI" }).click();
  await expect(page.getByRole("link", { name: /Contrat CDI/ })).toBeVisible();
  const tardive = page.waitForResponse(/debut=/);
  liberer();
  await tardive;
  await expect(page.getByRole("link", { name: /En retard/ })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /Contrat CDI/ })).toBeVisible();
});

test("tout supprimer demande une confirmation et vide le téléphone", async ({ page }) => {
  const demandes = await simuler(page, { ...CONNECTEE, "DELETE /profil": {} });
  await page.goto("/offres");
  await expect(page.getByRole("heading", { name: "2 offres pour toi" })).toBeVisible();
  expect(await page.evaluate(() => localStorage.length)).toBe(1);
  await page.goto("/profil");
  await page.getByRole("button", { name: "Tout supprimer" }).click();
  expect(demandes.some((d) => d.cle === "DELETE /profil")).toBe(false);
  await verifierAccessible(page);
  await page.getByRole("button", { name: "Oui, tout supprimer" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /On te bipe/ })).toBeVisible();
  expect(await page.evaluate(() => localStorage.length)).toBe(0);
});

test("ne plus recevoir de bips depuis un mail", async ({ page }) => {
  const demandes = await simuler(page, { "POST /arret/cle-1": {} });
  await page.goto("/arret#cle=cle-1");
  expect(demandes).toEqual([]); // ouvrir le lien ne suffit pas
  await page.getByRole("button", { name: "Arrêter les bips" }).click();
  await expect(page.getByText("C’est fait, on ne te bipe plus.")).toBeVisible();
  await verifierAccessible(page);
});

test.describe("hors ligne", () => {
  test.use({ serviceWorkers: "allow" });
  test("la dernière liste reste lisible", async ({ page, context }) => {
    await page.clock.setFixedTime("2026-12-10T09:00:00Z");
    await context.route("**/api/**", (route) => route.fulfill({ json: OFFRES }));
    await page.goto("/offres");
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.reload(); // le site est maintenant gardé
    await expect(page.getByRole("heading", { name: "2 offres pour toi" })).toBeVisible();
    await context.unroute("**/api/**");
    await context.setOffline(true);
    await page.reload();
    await expect(page.getByText("Pas de connexion : voici ta dernière liste.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "2 offres pour toi" })).toBeVisible();
  });
});
