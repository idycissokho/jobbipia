import assert from "node:assert/strict";
import { test } from "node:test";

import { CONTRATS } from "../lib/choix.ts";
import {
  type Brouillon,
  codeDuLien,
  avecExperience,
  contratsChoisis,
  DEBUT,
  etapeAReprendre,
  DIPLOMES_SIMPLES,
  erreurs,
  HEURES,
  LISTE_CONTRATS,
  mission,
  precedente,
  SEUILS,
  suivante,
  TRANCHES,
} from "../lib/etapes.ts";

const PROFIL: Brouillon = {
  ...DEBUT,
  metierTexte: "Agent de quai",
  metier: "logistique",
  ville: "Dakar",
  annees: 1,
  diplome: "bac",
};
const COMPLET: Brouillon = { ...PROFIL, prenom: " awa ", telephone: "77 123 45 67", accord: true };

test("on commence au profil, sans rien de choisi sauf les réglages de la maquette", () => {
  assert.equal(DEBUT.etape, "profil");
  assert.equal(DEBUT.metier, null);
  assert.equal(DEBUT.ville, undefined);
  assert.deepEqual(DEBUT.contrats, ["cdi", "cdd"]);
  assert.equal(DEBUT.seuil, 70);
  assert.equal(DEBUT.heure, 7);
  assert.equal(DEBUT.accord, false);
});

test("les choix de la maquette : 4 tranches, 6 diplômes, 3 seuils, 4 heures", () => {
  assert.deepEqual(
    TRANCHES.map((t) => [t.texte, t.annees]),
    [
      ["Je débute", 0],
      ["1 à 2 ans", 1],
      ["3 à 5 ans", 3],
      ["Plus de 5 ans", 6],
    ],
  );
  assert.deepEqual(
    DIPLOMES_SIMPLES.map((d) => [d.texte, d.code]),
    [
      ["Aucun", "aucun"],
      ["BFEM", "bfem"],
      ["Bac", "bac"],
      ["Bac+2", "bac+2"],
      ["Licence", "bac+3"],
      ["Master et plus", "bac+5"],
    ],
  );
  assert.deepEqual(SEUILS, [70, 80, 90]);
  assert.deepEqual(
    HEURES.map((h) => h.heure),
    [7, 10, 13, 18],
  );
});

test("le profil demande un métier reconnu, une ville, l'expérience et le diplôme", () => {
  assert.deepEqual(Object.keys(erreurs(DEBUT)), ["metier", "ville", "experience", "diplome"]);
  assert.deepEqual(erreurs({ ...PROFIL, metier: null }), {
    metier: "Choisis ton métier dans les propositions ou dans la liste.",
  });
  assert.deepEqual(erreurs(PROFIL), {});
  assert.deepEqual(erreurs({ ...PROFIL, ville: null }), {}); // tout le Sénégal
});

test("on n'avance qu'avec une étape complète, et on peut revenir", () => {
  assert.equal(suivante(DEBUT).etape, "profil");
  const mission1 = suivante(PROFIL);
  assert.equal(mission1.etape, "mission");
  assert.equal(precedente(mission1).etape, "profil");
  assert.equal(suivante({ ...mission1, contrats: [] }).etape, "mission");
  assert.deepEqual(erreurs({ ...mission1, contrats: [] }), { contrats: "Choisis au moins un contrat." });
  const compte = suivante(mission1);
  assert.equal(compte.etape, "compte");
  assert.equal(precedente(compte).etape, "mission");
  assert.equal(precedente(DEBUT).etape, "profil");
});

test("le compte demande un prénom, un numéro du Sénégal et l'accord", () => {
  const compte: Brouillon = { ...PROFIL, etape: "compte" };
  assert.deepEqual(erreurs(compte), {
    prenom: "Écris ton prénom.",
    telephone: "Écris un numéro à 9 chiffres, comme 77 000 00 00.",
    accord: "Coche cette case pour continuer.",
  });
  assert.deepEqual(Object.keys(erreurs({ ...compte, prenom: "<a href=x>" })), [
    "prenom",
    "telephone",
    "accord",
  ]);
  assert.deepEqual(erreurs({ ...COMPLET, etape: "compte" }), {});
});

test("rien ne part sans l'accord, puis la mission contient tout ce qui a été choisi", () => {
  assert.equal(mission({ ...COMPLET, etape: "compte", accord: false }), null);
  assert.equal(mission({ ...COMPLET, etape: "mission" }), null);
  assert.deepEqual(
    mission({ ...COMPLET, etape: "compte", contrats: ["stage", "cdd"], seuil: 90, heure: 18 }),
    {
      prenom: "Awa",
      metier: "logistique",
      ville: "Dakar",
      annees_experience: 1,
      diplome: "bac",
      contrats: ["stage", "cdd"],
      seuil: 90,
      heure_bip: 18,
      telephone: "77 123 45 67",
      accord: true,
    },
  );
});

test("le compte créé, on passe au code et on ne revient plus en arrière", () => {
  const code = suivante({ ...COMPLET, etape: "compte" });
  assert.equal(code.etape, "code");
  assert.equal(precedente(code).etape, "code");
});

test("tous les contrats de l'API, dans l'ordre de la maquette", () => {
  assert.deepEqual(LISTE_CONTRATS, ["cdi", "cdd", "stage", "interim", "freelance", "alternance"]);
  assert.deepEqual([...LISTE_CONTRATS].sort(), Object.keys(CONTRATS).sort());
});

test("un contrat se coche et se décoche, dans l'ordre de la liste", () => {
  assert.deepEqual(contratsChoisis(["cdi", "cdd"], "stage"), ["cdi", "cdd", "stage"]);
  assert.deepEqual(contratsChoisis(["cdi", "cdd"], "cdi"), ["cdd"]);
});

test("le code est lu dans le lien WhatsApp", () => {
  assert.equal(codeDuLien("https://wa.me/221770000001?text=JobBip%20ab12"), "JobBip ab12");
  assert.equal(codeDuLien("pas un lien"), null);
});

test("les contrats suivent l'expérience, tant que la personne n'y a pas touché", () => {
  assert.deepEqual(avecExperience(DEBUT, 0).contrats, [
    "cdi",
    "cdd",
    "stage",
    "interim",
    "freelance",
    "alternance",
  ]);
  assert.deepEqual(avecExperience(DEBUT, 3).contrats, ["cdi", "cdd", "interim", "freelance"]);
  const touches: Brouillon = { ...DEBUT, contrats: ["stage"], contratsTouches: true };
  assert.deepEqual(avecExperience(touches, 6), { annees: 6 });
});

test("un champ refusé par l'API ramène à l'étape où le corriger", () => {
  assert.equal(etapeAReprendre(["telephone"]), "compte");
  assert.equal(etapeAReprendre(["heure_bip", "telephone"]), "mission");
  assert.equal(etapeAReprendre(["telephone", "contrats", "metier"]), "profil");
  assert.equal(etapeAReprendre(["annees_experience"]), "profil");
});
