import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

import { OFFRES, REGLAGES, simuler } from "./donnees.ts";

const INCONNUE = { "GET /connexion": { statut: 401, corps: { message: "Connecte-toi." } } };
const TROUVEES = { ...OFFRES, total: 16 };

async function verifierAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => `${v.id} : ${v.nodes[0]?.html}`)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
}

const bouton = (page: Page, nom: string | RegExp) => page.getByRole("button", { name: nom, exact: true });
const log = (page: Page) => page.getByRole("log");

/** Répond aux questions d'Aïda jusqu'à sa recherche. */
async function repondre(page: Page, { metier = "Commerce et vente", ville = "Dakar" } = {}) {
  await page.goto("/aida");
  await expect(page.getByLabel("Ton prénom")).toBeFocused();
  await page.getByLabel("Ton prénom").fill("awa");
  await page.keyboard.press("Enter");
  await expect(log(page)).toContainText("Enchantée, Awa ! Tu cherches quel travail ?");
  if (metier !== "Commerce et vente") await bouton(page, "Autre métier").click();
  await bouton(page, metier).click();
  if (ville === "Ziguinchor") await bouton(page, "Autre ville").click();
  await bouton(page, ville).click();
  await bouton(page, "Je débute").click();
  await bouton(page, "Oui, montre-moi").click();
}

test.beforeEach(async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" }); // le flux va directement à sa fin
});

test("de la première question au numéro WhatsApp, rien n'est gardé avant l'accord", async ({ page }) => {
  const demandes = await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: TROUVEES },
    "POST /mission": { statut: 201, corps: REGLAGES },
  });
  await repondre(page);
  await expect(page.getByText("Aïda cherche pour toi")).toBeAttached();
  await bouton(page, "Voir ce que j’ai trouvé").click();
  await expect(log(page)).toContainText(
    "Voilà, Awa. J’ai trouvé 16 offres pour toi. Voici les 3 qui te vont le mieux :",
  );
  await expect(page.getByRole("list", { name: "Offres trouvées" }).getByRole("article")).toHaveCount(3);
  await expect(log(page)).toContainText("Il te manque : 1 an d'expérience demandé");
  // seules les réponses qui servent au calcul sont parties : ni prénom ni contact
  expect(demandes.filter((d) => d.cle !== "GET /connexion" && d.cle !== "GET /activite")).toEqual([
    { cle: "POST /recherche", corps: { metier: "commercial", ville: "Dakar", annees_experience: 0 } },
  ]);
  await verifierAccessible(page);

  await bouton(page, "Oui, préviens-moi").click();
  await expect(log(page)).toContainText(
    "je garde ton prénom, ton métier, ta ville, ton expérience et ton numéro",
  );
  await bouton(page, "Oui, d’accord").click();
  await expect(page.getByLabel("Ton numéro WhatsApp")).toBeFocused();
  await page.getByLabel("Ton numéro WhatsApp").fill("12");
  await page.keyboard.press("Enter");
  await expect(log(page)).toContainText("Écris un numéro à 9 chiffres, comme 77 000 00 00.");
  expect(demandes.some((d) => d.cle === "POST /mission")).toBe(false);

  await page.getByLabel("Ton numéro WhatsApp").fill("77 000 00 00");
  await bouton(page, "Envoyer").click();
  await expect(log(page)).toContainText("envoie-moi le code JobBip ab12cd34 sur WhatsApp.");
  expect(demandes.find((d) => d.cle === "POST /mission")?.corps).toEqual({
    prenom: "Awa",
    metier: "commercial",
    ville: "Dakar",
    annees_experience: 0,
    telephone: "77 000 00 00",
    accord: true,
  });
  await expect(page.getByRole("link", { name: "Ouvrir WhatsApp" })).toHaveAttribute(
    "href",
    REGLAGES.lien_confirmation!,
  );
  await expect(page.getByRole("link", { name: "Voir mes offres" })).toHaveAttribute("href", "/offres");
  await verifierAccessible(page);
});

test("le détail d'une offre garde le lien d'origine et ramène à Aïda", async ({ page }) => {
  await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: TROUVEES },
  });
  await repondre(page);
  await bouton(page, "Voir ce que j’ai trouvé").click();
  await page.getByRole("button", { name: /^Voir l’offre : Comptable$/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Comptable" })).toBeVisible();
  await expect(page.getByText("Date limite : non précisée")).toBeVisible();
  await expect(page.getByText("Il ne te manque qu’un point : 1 an d'expérience demandé.")).toBeVisible();
  const postuler = page.getByRole("link", { name: "Postuler sur Liggeybi" });
  await expect(postuler).toHaveAttribute("href", "https://exemple.sn/1");
  await expect(postuler).toHaveAttribute("target", "_blank");
  await verifierAccessible(page);
  await bouton(page, "Retour à Aïda").click();
  await expect(bouton(page, "Oui, préviens-moi")).toBeVisible();
});

test("« Pas maintenant » n'envoie rien et laisse changer d'avis", async ({ page }) => {
  const demandes = await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: TROUVEES },
  });
  await repondre(page);
  await bouton(page, "Voir ce que j’ai trouvé").click();
  await bouton(page, "Pas maintenant").click();
  await expect(log(page)).toContainText("D’accord. Reviens quand tu veux, je serai là.");
  await expect(bouton(page, "Oui, préviens-moi")).toBeVisible();
  expect(demandes.some((d) => d.cle === "POST /mission")).toBe(false);
});

test("un autre métier, une autre ville ; aucune offre : Aïda le dit", async ({ page }) => {
  const demandes = await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: { total: 0, offres: [] } },
  });
  await repondre(page, { metier: "Santé", ville: "Ziguinchor" });
  await bouton(page, "Voir ce que j’ai trouvé").click();
  await expect(log(page)).toContainText("Je n’ai rien trouvé pour toi aujourd’hui.");
  expect(demandes.find((d) => d.cle === "POST /recherche")?.corps).toEqual({
    metier: "sante",
    ville: "Ziguinchor",
    annees_experience: 0,
  });
});

test("une recherche refusée le dit, et on peut réessayer", async ({ page }) => {
  await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { statut: 429, corps: { message: "Trop de recherches. Réessaie dans 10 minutes." } },
  });
  await repondre(page);
  await bouton(page, "Voir ce que j’ai trouvé").click();
  await expect(log(page)).toContainText("Trop de recherches. Réessaie dans 10 minutes.");
  await expect(bouton(page, "Réessayer")).toBeVisible();
});

test("WhatsApp indisponible : Aïda le dit et garde le champ du numéro", async ({ page }) => {
  await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: TROUVEES },
    "POST /mission": { statut: 503, corps: { message: "WhatsApp n'est pas disponible pour le moment." } },
  });
  await repondre(page);
  await bouton(page, "Voir ce que j’ai trouvé").click();
  await bouton(page, "Oui, préviens-moi").click();
  await bouton(page, "Oui, d’accord").click();
  await page.getByLabel("Ton numéro WhatsApp").fill("77 000 00 00");
  await page.keyboard.press("Enter");
  await expect(log(page)).toContainText("WhatsApp n'est pas disponible pour le moment.");
  await expect(page.getByLabel("Ton numéro WhatsApp")).toBeEnabled();
});

test("le micro annonce « Bientôt » sans rien enregistrer ; la recherche se regarde, accessible", async ({
  page,
}) => {
  await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: TROUVEES },
  });
  await page.goto("/aida");
  await page.getByRole("button", { name: "Parler à Aïda, bientôt" }).click();
  await expect(page.getByRole("status")).toHaveText(
    "Bientôt, tu pourras parler à Aïda à voix haute, en français ou en wolof.",
  );
  await expect(page.getByText("Agent IA", { exact: true })).toBeVisible();
  await verifierAccessible(page);
  await repondre(page);
  await expect(bouton(page, "Voir ce que j’ai trouvé")).toBeVisible();
  await expect(page.getByText("a fini sa recherche")).toBeVisible();
  await verifierAccessible(page);
});

test("une personne déjà connectée retrouve ses offres", async ({ page }) => {
  await simuler(page, {
    "GET /connexion": {},
    "GET /profil": { corps: { prenom: "Awa" } },
    "GET /offres": { corps: OFFRES },
    "GET /bips": { corps: REGLAGES },
  });
  await page.goto("/aida");
  await expect(page).toHaveURL(/\/offres$/);
});

test("l'accueil mène à Aïda", async ({ page }) => {
  await simuler(page, { ...INCONNUE, "GET /activite": { statut: 204 } });
  await page.goto("/");
  await page
    .getByRole("link", { name: /Chercher un emploi avec Aïda/ })
    .first()
    .click();
  await expect(page).toHaveURL(/\/aida$/);
  await expect(log(page)).toContainText("Salut ! Moi c’est Aïda, ton agent emploi.");
});

test("revenir pendant la recherche montre ce qu'Aïda a trouvé, sans bloquer la discussion", async ({
  page,
}) => {
  await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: TROUVEES },
  });
  await repondre(page);
  await page.getByRole("button", { name: "Retour à la discussion" }).click();
  await expect(log(page)).toContainText("J’ai trouvé 16 offres pour toi.");
  await expect(bouton(page, "Oui, préviens-moi")).toBeVisible();
});

test("sur téléphone, le flux de la recherche tient dans l'écran", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await simuler(page, {
    ...INCONNUE,
    "GET /activite": { statut: 204 },
    "POST /recherche": { corps: TROUVEES },
  });
  await repondre(page);
  const boite = (await page.locator("[data-flux]").boundingBox())!;
  expect(boite.x).toBeGreaterThanOrEqual(0);
  expect(boite.x + boite.width).toBeLessThanOrEqual(360);
});
