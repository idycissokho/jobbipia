import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

import type { Reconnaissance } from "../lib/api.ts";
import { CONNECTEE, PROFIL, REGLAGES, simuler } from "./donnees.ts";

const INCONNUE = { "GET /connexion": { statut: 401, corps: { message: "Connecte-toi." } } };

/** Ce que le dictionnaire répondrait, selon le texte écrit. */
const DICTIONNAIRE: Record<string, Reconnaissance> = {
  "agent de": {
    metier: null,
    propositions: [
      { expression: "agent de quai", metier: "logistique" },
      { expression: "agent de securite", metier: "securite" },
    ],
  },
  chauffeur: { metier: "transport", propositions: [{ expression: "chauffeur", metier: "transport" }] },
};

async function dictionnaire(page: Page, statut = 200) {
  await page.route("**/api/metiers/reconnaitre", (route) => {
    const { texte } = route.request().postDataJSON() as { texte: string };
    if (statut !== 200) return route.fulfill({ status: statut, json: { message: "panne" } });
    return route.fulfill({ json: DICTIONNAIRE[texte] ?? { metier: null, propositions: [] } });
  });
}

async function verifierAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => `${v.id} : ${v.nodes[0]?.html}`)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
}

const choisir = (page: Page, texte: string) =>
  page
    .locator("label")
    .filter({ hasText: new RegExp(`^${texte}`) })
    .click();
const continuer = (page: Page) => page.getByRole("button", { name: "Continuer" }).click();

async function remplirLeProfil(page: Page) {
  await page.getByLabel("Ton métier").fill("agent de");
  await page
    .getByRole("list", { name: "Métiers proposés" })
    .getByRole("button", { name: /Agent de quai/ })
    .click();
  await page.getByLabel("Ta ville").selectOption("Dakar");
  await choisir(page, "1 à 2 ans");
  await choisir(page, "Bac$");
}

test("profil, mission, compte : rien ne part avant l'accord, puis tout ce qui a été choisi", async ({
  page,
}) => {
  const demandes = await simuler(page, {
    ...INCONNUE,
    "POST /mission": { statut: 201, corps: REGLAGES },
  });
  await dictionnaire(page);
  await page.goto("/commencer");
  await expect(page.getByText("Étape 1 sur 3")).toBeVisible();
  await expect(page.getByText("Agent IA", { exact: true })).toBeVisible();
  await expect(page.getByText("Dis-moi ce que tu cherches, avec tes mots")).toBeVisible();
  await expect(page.getByText("Importer mon CV")).toHaveCount(0); // sans Gemini configuré, pas de choix du CV

  await page.getByLabel("Ton métier").fill("agent de");
  const proposes = page.getByRole("list", { name: "Métiers proposés" });
  await expect(proposes.getByRole("button")).toHaveText([
    "Agent de quai · Logistique et achats",
    "Agent de securite · Sécurité et gardiennage",
  ]);
  await verifierAccessible(page);
  await proposes.getByRole("button", { name: /Agent de quai/ }).click();
  await expect(page.getByLabel("Ton métier")).toHaveValue("Agent de quai");
  await expect(page.getByText("Logistique et achats")).toBeVisible();
  await expect(proposes).toHaveCount(0);
  await page.getByLabel("Ta ville").selectOption("Dakar");
  await choisir(page, "1 à 2 ans");
  await choisir(page, "Bac$");
  await continuer(page);

  await expect(page.getByText("Étape 2 sur 3")).toBeVisible();
  // moins de 2 ans d'expérience : tous les contrats au départ, comme la recherche sans compte
  for (const contrat of ["CDI", "CDD", "Stage", "Intérim", "Freelance", "Alternance"])
    await expect(page.getByRole("checkbox", { name: contrat })).toBeChecked();
  await expect(page.getByRole("radio", { name: "70 %" })).toBeChecked();
  await expect(page.getByRole("radio", { name: /^7 h/ })).toBeChecked();
  for (const contrat of ["CDI", "Intérim", "Freelance", "Alternance"]) await choisir(page, contrat);
  await choisir(page, "90 %");
  await choisir(page, "18 h");
  await verifierAccessible(page);
  await continuer(page);

  await expect(page.getByText("Étape 3 sur 3")).toBeVisible();
  await page.getByLabel("Ton prénom").fill(" awa ");
  await page.getByLabel("Ton numéro WhatsApp").fill("77 123 45 67");
  await page.getByRole("button", { name: "Créer mon compte" }).click();
  await expect(page.getByText("Coche cette case pour continuer.")).toBeVisible();
  await expect(page.getByRole("checkbox", { name: /J’accepte que JobBip IA garde/ })).toBeFocused();
  // avant l'accord, seul le texte du métier est parti, pour le reconnaître
  // (GET /cv/lecture demande seulement si Aïda peut lire un CV : rien de la personne n'y part)
  expect(demandes.filter((d) => !["GET /connexion", "GET /cv/lecture"].includes(d.cle))).toEqual([]);
  await verifierAccessible(page);

  await page.getByRole("checkbox", { name: /J’accepte que JobBip IA garde/ }).check();
  await page.getByRole("button", { name: "Créer mon compte" }).click();
  await expect(page.getByRole("heading", { name: "Envoie ce code sur WhatsApp, Awa." })).toBeVisible();
  await expect(page.getByText("JobBip ab12cd34")).toBeVisible();
  expect(demandes.find((d) => d.cle === "POST /mission")?.corps).toEqual({
    prenom: "Awa",
    metier: "logistique",
    ville: "Dakar",
    annees_experience: 1,
    diplome: "bac",
    contrats: ["cdd", "stage"],
    seuil: 90,
    heure_bip: 18,
    telephone: "77 123 45 67",
    accord: true,
  });
  await expect(page.getByRole("link", { name: "Ouvrir WhatsApp" })).toHaveAttribute(
    "href",
    REGLAGES.lien_confirmation!,
  );
  await expect(page.getByRole("link", { name: "Voir Ma mission" })).toHaveAttribute("href", "/mission");
  await expect(page.getByRole("button", { name: "Étape précédente" })).toHaveCount(0);
  await verifierAccessible(page);
});

test("un métier reconnu tout de suite, sans rien choisir", async ({ page }) => {
  await simuler(page, INCONNUE);
  await dictionnaire(page);
  await page.goto("/commencer");
  await page.getByLabel("Ton métier").fill("chauffeur");
  await expect(page.getByText("Transport et livraison")).toBeVisible();
  await expect(page.getByRole("list", { name: "Métiers proposés" })).toHaveCount(0);
  await page.getByLabel("Ton métier").fill("chauffeur poids");
  await expect(page.getByText("Transport et livraison")).toHaveCount(0); // le texte a changé : plus reconnu
});

test("profil incomplet : chaque champ le dit ; un métier inconnu ouvre la liste des domaines", async ({
  page,
}) => {
  await simuler(page, INCONNUE);
  await dictionnaire(page);
  await page.goto("/commencer");
  await page.getByLabel("Ton métier").fill("xqzw");
  await continuer(page);
  await expect(page.getByText("Choisis ton métier dans les propositions ou dans la liste.")).toBeVisible();
  await expect(page.getByText("Choisis ta ville.")).toBeVisible();
  await expect(page.getByText("Choisis ton expérience.")).toBeVisible();
  await expect(page.getByText("Choisis ton diplôme.")).toBeVisible();
  await expect(page.getByLabel("Ton métier")).toBeFocused();
  const domaines = page.getByRole("list", { name: "Domaines" });
  await expect(domaines.getByRole("button")).toHaveCount(22);
  await verifierAccessible(page);
  await page.getByRole("button", { name: "Voir les 22 domaines" }).click();
  await expect(domaines).toHaveCount(0); // la personne peut la refermer
  await page.getByRole("button", { name: "Voir les 22 domaines" }).click();
  await domaines.getByRole("button", { name: "Santé" }).click();
  await expect(page.getByText("Choisis ton métier dans les propositions ou dans la liste.")).toHaveCount(0);
  await expect(page.getByLabel("Ton métier")).toHaveValue("Santé");
  await page.getByLabel("Ta ville").selectOption({ label: "Tout le Sénégal" });
  await choisir(page, "Je débute");
  await choisir(page, "Aucun");
  await continuer(page);
  await expect(page.getByText("Étape 2 sur 3")).toBeVisible();
});

test("dictionnaire en panne : la liste des domaines suffit", async ({ page }) => {
  await simuler(page, INCONNUE);
  await dictionnaire(page, 503);
  await page.goto("/commencer");
  await page.getByLabel("Ton métier").fill("agent de");
  await page.getByRole("button", { name: "Voir les 22 domaines" }).click();
  await page
    .getByRole("list", { name: "Domaines" })
    .getByRole("button", { name: "Logistique et achats" })
    .click();
  await expect(page.getByText("Logistique et achats")).toHaveCount(1);
});

test("revenir en arrière garde tout ce qui a été choisi", async ({ page }) => {
  await simuler(page, INCONNUE);
  await dictionnaire(page);
  await page.goto("/commencer");
  await remplirLeProfil(page);
  await continuer(page);
  await choisir(page, "80 %");
  await page.getByRole("button", { name: "Étape précédente" }).click();
  await expect(page.getByText("Étape 1 sur 3")).toBeVisible();
  await expect(page.getByLabel("Ton métier")).toHaveValue("Agent de quai");
  await expect(page.getByRole("radio", { name: "1 à 2 ans" })).toBeChecked();
  await continuer(page);
  await expect(page.getByRole("radio", { name: "80 %" })).toBeChecked();
  await continuer(page);
  await expect(page.getByText("Étape 3 sur 3")).toBeVisible();
  await page.goBack(); // le bouton retour du téléphone
  await expect(page.getByText("Étape 2 sur 3")).toBeVisible();
  await expect(page).toHaveURL(/\/commencer$/);
});

test("WhatsApp indisponible : le message s'affiche et rien n'est perdu", async ({ page }) => {
  await simuler(page, {
    ...INCONNUE,
    "POST /mission": { statut: 503, corps: { message: "WhatsApp n'est pas disponible pour le moment." } },
  });
  await dictionnaire(page);
  await page.goto("/commencer");
  await remplirLeProfil(page);
  await continuer(page);
  await continuer(page);
  await page.getByLabel("Ton prénom").fill("Awa");
  await page.getByLabel("Ton numéro WhatsApp").fill("77 123 45 67");
  await page.getByRole("checkbox", { name: /J’accepte/ }).check();
  await page.getByRole("button", { name: "Créer mon compte" }).click();
  await expect(page.locator("form").getByRole("alert")).toHaveText(
    "WhatsApp n'est pas disponible pour le moment.",
  );
  await expect(page.getByLabel("Ton numéro WhatsApp")).toHaveValue("77 123 45 67");
});

test("un champ d'une étape d'avant refusé par l'API : on y retourne pour le corriger", async ({ page }) => {
  await simuler(page, {
    ...INCONNUE,
    "POST /mission": { statut: 422, corps: { erreurs: { metier: "Choisis un métier dans la liste." } } },
  });
  await dictionnaire(page);
  await page.goto("/commencer");
  await remplirLeProfil(page);
  await continuer(page);
  await continuer(page);
  await page.getByLabel("Ton prénom").fill("Awa");
  await page.getByLabel("Ton numéro WhatsApp").fill("77 123 45 67");
  await page.getByRole("checkbox", { name: /J’accepte/ }).check();
  await page.getByRole("button", { name: "Créer mon compte" }).click();
  await expect(page.getByText("Étape 1 sur 3")).toBeVisible();
  await expect(page.locator("#metier-erreur")).toHaveText("Choisis un métier dans la liste.");
  await expect(page.getByLabel("Ton métier")).toBeFocused();
});

test("une personne déjà connectée retrouve sa mission", async ({ page }) => {
  await simuler(page, CONNECTEE);
  await page.goto("/commencer");
  await expect(page).toHaveURL(/\/mission$/);
});

test("l'ancienne adresse /aida mène aux étapes", async ({ page }) => {
  await simuler(page, INCONNUE);
  await page.goto("/aida");
  await expect(page).toHaveURL(/\/commencer$/);
});

test("l'heure du bip se change dans le profil", async ({ page }) => {
  const demandes = await simuler(page, {
    ...CONNECTEE,
    "PUT /profil": { corps: { ...PROFIL, heure_bip: 13 } },
    "PUT /bips": { corps: REGLAGES },
  });
  await page.goto("/profil");
  await expect(page.getByRole("button", { name: "7 h", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.getByRole("button", { name: "13 h", exact: true }).click();
  await page.getByRole("button", { name: "Enregistrer" }).click();
  await expect(page.getByRole("button", { name: "13 h", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  expect(
    (demandes.find((d) => d.cle === "PUT /profil")?.corps as { heure_bip: number } | undefined)?.heure_bip,
  ).toBe(13);
});
