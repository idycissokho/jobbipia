import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

import type { Lecture } from "../lib/api.ts";
import { CONNECTEE, PROFIL, REGLAGES, simuler } from "./donnees.ts";

const INCONNUE = { "GET /connexion": { statut: 401, corps: { message: "Connecte-toi." } } };
const LECTURE = { "GET /cv/lecture": { corps: { disponible: true } } };
const LU: Lecture = {
  envoye: "EXPÉRIENCES\n2023 - 2025 : Commerciale terrain, Exemple SARL\ncompte rendu à [nom retiré]",
  metier_texte: "commercial terrain",
  metier: "commercial",
  propositions: [],
  annees_experience: 4,
  diplome: "bac",
  competences: ["Prospection", "Excel"],
  langues: ["Français", "wolof"],
  conseils: ["Donne un résultat en chiffres.", "Ajoute ton niveau d’anglais."],
};
const FICHIER = { name: "CV-Awa-Diop.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4 cv") };
const ACCORD = /Le reste est lu par Gemini, l’IA de Google/;

async function verifierAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(violations.map((v) => `${v.id} : ${v.nodes[0]?.html}`)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
}

const choisirLeFichier = (page: Page) => page.locator("input[type=file]").setInputFiles(FICHIER);

test("le CV : rien ne part sans l'accord, puis Aïda montre ce qu'elle a compris", async ({ page }) => {
  const demandes = await simuler(page, {
    ...INCONNUE,
    ...LECTURE,
    "POST /cv/lire": { corps: LU },
    "POST /mission": { statut: 201, corps: REGLAGES },
    "PUT /cv": {},
  });
  await page.goto("/commencer");
  await expect(page.getByRole("heading", { name: "Comment veux-tu commencer ?" })).toBeVisible();
  await expect(page.getByText("Le plus rapide : donne-moi ton CV, je remplis tout.")).toBeVisible();
  await verifierAccessible(page);

  await choisirLeFichier(page);
  await expect(page.getByText("Coche cette case pour continuer.")).toBeVisible();
  await expect(page.getByRole("checkbox", { name: ACCORD })).toBeFocused();
  expect(demandes.map((d) => d.cle)).not.toContain("POST /cv/lire");

  await page.getByRole("checkbox", { name: ACCORD }).check();
  await choisirLeFichier(page);
  await expect(page.getByRole("heading", { name: "Ton profil" })).toBeVisible();
  expect(demandes.find((d) => d.cle === "POST /cv/lire")?.corps).toEqual({
    type: "application/pdf",
    taille: 11,
  });
  await expect(page.getByText("Voici ce que j’ai compris. Corrige si je me trompe")).toBeVisible();
  await expect(page.getByText("Commerce et vente · « commercial terrain »")).toBeVisible();
  await expect(page.getByText("3 à 5 ans")).toBeVisible(); // 4 ans : jamais plus que le CV
  await expect(page.getByText("Prospection, Excel")).toBeVisible();
  await expect(page.getByRole("heading", { name: "2 conseils pour ton CV" })).toBeVisible();
  await page.getByText("Ce que l’IA reçoit vraiment").click();
  await expect(page.getByText("compte rendu à [nom retiré]")).toBeVisible();
  await verifierAccessible(page);

  await page.getByRole("button", { name: "C’est bon, continuer" }).click();
  await expect(page.getByText("Pas dans ton CV : choisis-la.")).toBeVisible(); // la ville n'est jamais devinée
  await expect(page.getByLabel("Ta ville")).toBeFocused();
  await page.getByLabel("Ta ville").selectOption("Dakar");
  await page.getByRole("button", { name: "C’est bon, continuer" }).click();

  await expect(page.getByText("Étape 2 sur 3")).toBeVisible();
  await page.getByRole("button", { name: "Continuer" }).click();
  await page.getByLabel("Ton prénom").fill("Awa");
  await page.getByLabel("Ton numéro WhatsApp").fill("77 123 45 67");
  await page.getByRole("checkbox", { name: /J’accepte que JobBip IA garde/ }).check();
  expect(demandes.map((d) => d.cle)).not.toContain("PUT /cv"); // pas de fichier gardé avant le compte
  await page.getByRole("button", { name: "Créer mon compte" }).click();
  await expect(page.getByText("JobBip ab12cd34")).toBeVisible();

  await expect.poll(() => demandes.map((d) => d.cle)).toContain("PUT /cv");
  const cles = demandes.map((d) => d.cle);
  expect(cles.indexOf("PUT /cv")).toBeGreaterThan(cles.indexOf("POST /mission"));
  expect(demandes.find((d) => d.cle === "PUT /cv")?.corps).toEqual({ type: "application/pdf", taille: 11 });
  expect(demandes.find((d) => d.cle === "POST /mission")?.corps).toMatchObject({
    metier: "commercial",
    ville: "Dakar",
    annees_experience: 3,
    diplome: "bac",
    contrats: ["cdi", "cdd", "interim", "freelance"],
  });
});

test("corriger ce qu'Aïda a compris : la saisie s'ouvre, déjà remplie", async ({ page }) => {
  await simuler(page, { ...INCONNUE, ...LECTURE, "POST /cv/lire": { corps: LU } });
  await page.goto("/commencer");
  await page.getByRole("checkbox", { name: ACCORD }).check();
  await choisirLeFichier(page);
  await page.getByRole("button", { name: "Modifier : Expérience" }).click();
  await expect(page.getByLabel("Ton métier")).toHaveValue("commercial terrain");
  await expect(page.getByRole("radio", { name: "3 à 5 ans" })).toBeChecked();
  await expect(page.getByRole("radio", { name: "Bac", exact: true })).toBeChecked();
  await page.goBack();
  await expect(page.getByRole("heading", { name: "Comment veux-tu commencer ?" })).toBeVisible();
});

for (const [statut, corps, message] of [
  [422, { erreurs: { fichier: "Ce PDF est une photo ou un scan." } }, "Ce PDF est une photo ou un scan."],
  [
    503,
    { message: "Je ne peux pas lire ton CV pour l’instant." },
    "Je ne peux pas lire ton CV pour l’instant.",
  ],
] as const)
  test(`un CV qui ne se lit pas (${statut}) : Aïda le dit, la saisie reste possible`, async ({ page }) => {
    await simuler(page, { ...INCONNUE, ...LECTURE, "POST /cv/lire": { statut, corps } });
    await page.goto("/commencer");
    await page.getByRole("checkbox", { name: ACCORD }).check();
    await choisirLeFichier(page);
    await expect(page.getByRole("alert").filter({ hasText: message })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Comment veux-tu commencer ?" })).toBeVisible();
    await verifierAccessible(page);
  });

test("annuler pendant la lecture : on remplit soi-même", async ({ page }) => {
  await simuler(page, { ...INCONNUE, ...LECTURE });
  await page.route("**/api/cv/lire", () => undefined); // Gemini ne répond pas
  await page.goto("/commencer");
  await page.getByRole("checkbox", { name: ACCORD }).check();
  await choisirLeFichier(page);
  await expect(
    page.getByRole("heading", { name: "Je lis ton CV. Ça prend quelques secondes." }),
  ).toBeVisible();
  await expect(page.getByText("CV-Awa-Diop.pdf")).toBeVisible();
  await verifierAccessible(page);
  await page.getByRole("button", { name: "Annuler et remplir moi-même" }).click();
  await expect(page.getByLabel("Ton métier")).toBeVisible();
});

test("sur téléphone, « Remplir moi-même » ouvre la saisie", async ({ page }, info) => {
  test.skip(info.project.name !== "mobile", "sur ordinateur, la saisie est déjà sous le CV");
  await simuler(page, { ...INCONNUE, ...LECTURE });
  await page.goto("/commencer");
  await expect(page.getByLabel("Ton métier")).toBeHidden();
  await page.getByRole("button", { name: /Remplir moi-même/ }).click();
  await expect(page.getByLabel("Ton métier")).toBeVisible();
});

test("sur ordinateur, on glisse son CV ou on remplit dessous", async ({ page }, info) => {
  test.skip(info.project.name !== "bureau", "la maquette ProfilBureau");
  await simuler(page, { ...INCONNUE, ...LECTURE });
  await page.goto("/commencer");
  await expect(page.getByText("Glisse ton CV ici")).toBeVisible();
  await expect(page.getByLabel("Ton métier")).toBeVisible();
  await expect(page.getByRole("button", { name: "Continuer" })).toBeVisible();
});

const CV_GARDE = {
  ...CONNECTEE,
  ...LECTURE,
  "GET /profil": { corps: { ...PROFIL, cv: true } },
  "PUT /cv": {},
  "DELETE /cv": {},
};

test("Mon CV : le télécharger ou le remplacer", async ({ page }) => {
  const demandes = await simuler(page, CV_GARDE);
  await page.goto("/profil");
  const section = page.getByRole("region", { name: "Mon CV" });
  await expect(section.getByRole("link", { name: "Télécharger mon CV" })).toHaveAttribute("href", "/api/cv");
  await section.locator("input[type=file]").setInputFiles(FICHIER);
  await expect(section.getByText("Ton CV est gardé.")).toBeVisible();
  expect(demandes.find((d) => d.cle === "PUT /cv")?.corps).toEqual({ type: "application/pdf", taille: 11 });
  await verifierAccessible(page);
});

test("Mon CV : le supprimer, après confirmation", async ({ page }) => {
  const demandes = await simuler(page, CV_GARDE);
  await page.goto("/profil");
  const section = page.getByRole("region", { name: "Mon CV" });
  await section.getByRole("button", { name: "Supprimer mon CV" }).click();
  await expect(section.getByRole("button", { name: "Non, le garder" })).toBeFocused();
  await section.getByRole("button", { name: "Oui, supprimer mon CV" }).click();
  await expect(section.getByText("Ton CV est supprimé.")).toBeVisible();
  await expect(section.getByText("Aucun CV gardé.")).toBeVisible();
  expect(demandes.map((d) => d.cle)).toContain("DELETE /cv");
});

test("Mon CV n'apparaît pas si Aïda ne peut pas lire de CV et qu'aucun n'est gardé", async ({ page }) => {
  await simuler(page, CONNECTEE);
  await page.goto("/profil");
  await expect(page.getByRole("heading", { name: "Parle-nous de toi" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Mon CV" })).toHaveCount(0);
});
