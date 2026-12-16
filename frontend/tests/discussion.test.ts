import assert from "node:assert/strict";
import { test } from "node:test";

import type { Offre } from "../lib/api.ts";
import {
  annees,
  avancer,
  avis,
  choix,
  codeDuLien,
  DEBUT,
  type Etat,
  manque,
  mission,
  recherche,
} from "../lib/discussion.ts";

const OFFRE: Offre = {
  id: 1,
  titre: "Commercial terrain",
  entreprise: "Exemple SARL",
  ville: "Dakar",
  contrat: "cdd",
  date_limite: "2026-12-24",
  jours_restants: 8,
  site: "Expat-Dakar",
  lien: "https://www.expat-dakar.com/annonce/1",
  score: 82,
  tu_as: ["Ton métier", "Dakar"],
  il_manque: ["Permis B"],
  a_verifier: [],
};

/** Joue une suite de réponses depuis le début. */
function jouer(...reponses: Parameters<typeof avancer>[1][]): Etat {
  return reponses.reduce(avancer, DEBUT);
}
const textes = (e: Etat) => e.journal.map((m) => (m.de === "offres" ? "[offres]" : `${m.de}: ${m.texte}`));
const jusquAuxResultats = (): Etat =>
  jouer(
    { type: "prenom", texte: " awa " },
    { type: "choix", valeur: "commercial" },
    { type: "choix", valeur: "Dakar" },
    { type: "choix", valeur: "Je débute" },
    { type: "choix", valeur: "Oui, montre-moi" },
    { type: "resultats", total: 16, offres: [OFFRE, OFFRE, OFFRE] },
  );

test("Aïda se présente et demande le prénom, avec les mots de la maquette", () => {
  assert.deepEqual(textes(DEBUT), [
    "aida: Salut ! Moi c’est Aïda, ton agent emploi.",
    "aida: Chaque matin, je lis les offres des sites du Sénégal et je garde celles qui te vont. Comment tu t’appelles ?",
  ]);
  assert.equal(DEBUT.etape, "prenom");
});

test("les questions se suivent : prénom, métier, ville, expérience", () => {
  const e = jouer(
    { type: "prenom", texte: " awa " },
    { type: "choix", valeur: "commercial" },
    { type: "choix", valeur: "Dakar" },
    { type: "choix", valeur: "1 à 2 ans" },
  );
  assert.deepEqual(textes(e).slice(2), [
    "moi: Awa",
    "aida: Enchantée, Awa ! Tu cherches quel travail ?",
    "moi: Commerce et vente",
    "aida: Commerce et vente, c’est noté. Tu veux travailler où ?",
    "moi: Dakar",
    "aida: D’accord. Tu as combien d’années d’expérience ?",
    "moi: 1 à 2 ans",
    "aida: Parfait, j’ai ce qu’il me faut.",
    "aida: Je lance ma recherche maintenant. Tu veux me regarder travailler ?",
  ]);
  assert.equal(e.etape, "lancer");
  assert.deepEqual(recherche(e), { metier: "commercial", ville: "Dakar", annees_experience: 1 });
});

test("un prénom refusé par l'API est redemandé, sans avancer", () => {
  for (const faux of ["", "   ", "<a href>", "x".repeat(41), "1Awa"]) {
    const e = avancer(DEBUT, { type: "prenom", texte: faux });
    assert.equal(e.etape, "prenom", faux);
    assert.ok(textes(e).at(-1)?.endsWith("Écris ton prénom."), faux);
  }
  assert.equal(avancer(DEBUT, { type: "prenom", texte: "ndèye fatou" }).prenom, "Ndèye fatou");
});

test("6 métiers courants, puis la liste complète ; 4 villes, puis les autres", () => {
  const metier = jouer({ type: "prenom", texte: "Awa" });
  assert.deepEqual(
    choix(metier).map((c) => c.texte),
    [
      "Commerce et vente",
      "Transport et livraison",
      "Communication et marketing",
      "Nettoyage",
      "Administration et secrétariat",
      "Personnel de maison",
      "Autre métier",
    ],
  );
  const autres = avancer(metier, { type: "choix", valeur: "autre" });
  assert.equal(autres.journal.length, metier.journal.length); // rien n'est dit, la liste s'ouvre
  assert.equal(choix(autres).length, 22 - 6);
  assert.ok(choix(autres).some((c) => c.texte === "Santé"));

  const ville = avancer(metier, { type: "choix", valeur: "commercial" });
  assert.deepEqual(
    choix(ville).map((c) => c.texte),
    ["Dakar", "Thiès", "Saint-Louis", "Partout au Sénégal", "Autre ville"],
  );
  const partout = avancer(ville, { type: "choix", valeur: "partout" });
  assert.equal(partout.ville, null);
  assert.equal(textes(partout).at(-2), "moi: Partout au Sénégal");
  assert.equal(choix(avancer(ville, { type: "choix", valeur: "autre" })).length, 25 - 3);
});

test("l'expérience compte le bas de chaque tranche", () => {
  assert.deepEqual(["Je débute", "1 à 2 ans", "3 à 5 ans", "Plus de 5 ans"].map(annees), [0, 1, 3, 6]);
});

test("une valeur qui n'est pas proposée est ignorée", () => {
  const metier = jouer({ type: "prenom", texte: "Awa" });
  assert.equal(avancer(metier, { type: "choix", valeur: "pirate" }), metier);
  assert.equal(avancer(DEBUT, { type: "choix", valeur: "Dakar" }), DEBUT);
});

test("les résultats disent le vrai total, puis proposent WhatsApp", () => {
  const e = jusquAuxResultats();
  assert.deepEqual(textes(e).slice(-4), [
    "moi: Oui, montre-moi",
    "aida: Voilà, Awa. J’ai trouvé 16 offres pour toi. Voici les 3 qui te vont le mieux :",
    "[offres]",
    "aida: Tu veux que je te prévienne sur WhatsApp quand j’en trouve une nouvelle ? Pas de compte à créer, juste ton numéro.",
  ]);
  assert.equal(e.etape, "prevenir");
  assert.deepEqual(
    choix(e).map((c) => c.texte),
    ["Oui, préviens-moi", "Pas maintenant"],
  );
});

test("une, deux ou aucune offre : la phrase suit le nombre", () => {
  const base = jouer(
    { type: "prenom", texte: "Awa" },
    { type: "choix", valeur: "commercial" },
    { type: "choix", valeur: "Dakar" },
    { type: "choix", valeur: "Je débute" },
    { type: "choix", valeur: "Oui, montre-moi" },
  );
  const dit = (total: number, offres: Offre[]) =>
    textes(avancer(base, { type: "resultats", total, offres })).filter((t) => t !== "[offres]");
  assert.ok(dit(1, [OFFRE]).includes("aida: Voilà, Awa. J’ai trouvé 1 offre pour toi :"));
  assert.ok(dit(2, [OFFRE, OFFRE]).includes("aida: Voilà, Awa. J’ai trouvé 2 offres pour toi :"));
  const rien = dit(0, []);
  assert.ok(
    rien.includes(
      "aida: Je n’ai rien trouvé pour toi aujourd’hui. Je peux te prévenir dès qu’une offre arrive.",
    ),
  );
  assert.ok(!textes(avancer(base, { type: "resultats", total: 0, offres: [] })).includes("[offres]"));
});

test("une recherche en échec le dit et propose de réessayer", () => {
  const base = jouer(
    { type: "prenom", texte: "Awa" },
    { type: "choix", valeur: "commercial" },
    { type: "choix", valeur: "Dakar" },
    { type: "choix", valeur: "Je débute" },
    { type: "choix", valeur: "Oui, montre-moi" },
  );
  const e = avancer(base, { type: "echec", message: "Réessaie dans quelques minutes." });
  assert.equal(e.etape, "lancer");
  assert.equal(textes(e).at(-1), "aida: Réessaie dans quelques minutes.");
  assert.deepEqual(
    choix(e).map((c) => c.texte),
    ["Réessayer"],
  );
});

test("l'accord est demandé avant le numéro, et dit ce qui est gardé", () => {
  const accord = avancer(jusquAuxResultats(), { type: "choix", valeur: "Oui, préviens-moi" });
  assert.equal(accord.etape, "accord");
  assert.equal(
    textes(accord).at(-1),
    "aida: Pour ça, je garde ton prénom, ton métier, ta ville, ton expérience et ton numéro. Rien d’autre. Tu pourras tout effacer quand tu veux. D’accord ?",
  );
  assert.deepEqual(
    choix(accord).map((c) => c.texte),
    ["Oui, d’accord", "Pas maintenant"],
  );
  const numero = avancer(accord, { type: "choix", valeur: "Oui, d’accord" });
  assert.equal(numero.etape, "numero");
  assert.equal(textes(numero).at(-1), "aida: Super. Quel est ton numéro WhatsApp ?");
});

test("« Pas maintenant » ne garde rien et laisse changer d'avis", () => {
  for (const chemin of [["Pas maintenant"], ["Oui, préviens-moi", "Pas maintenant"]]) {
    const e = chemin.reduce((x, valeur) => avancer(x, { type: "choix", valeur }), jusquAuxResultats());
    assert.equal(e.etape, "plusTard");
    assert.equal(textes(e).at(-1), "aida: D’accord. Reviens quand tu veux, je serai là.");
    assert.equal(mission(e), null);
    assert.deepEqual(
      choix(e).map((c) => c.texte),
      ["Oui, préviens-moi"],
    );
  }
});

test("le numéro est vérifié avant l'envoi, puis la mission part avec l'accord", () => {
  const numero = ["Oui, préviens-moi", "Oui, d’accord"].reduce(
    (x, valeur) => avancer(x, { type: "choix", valeur }),
    jusquAuxResultats(),
  );
  const faux = avancer(numero, { type: "numero", texte: "12" });
  assert.equal(faux.etape, "numero");
  assert.equal(textes(faux).at(-1), "aida: Écris un numéro à 9 chiffres, comme 77 000 00 00.");
  assert.equal(mission(numero), null);

  const envoi = avancer(numero, { type: "numero", texte: "77 000 00 00" });
  assert.equal(envoi.etape, "envoi");
  assert.deepEqual(mission(envoi), {
    prenom: "Awa",
    metier: "commercial",
    ville: "Dakar",
    annees_experience: 0,
    telephone: "77 000 00 00",
    accord: true,
  });

  const lien = "https://wa.me/221770000001?text=JobBip%201a2b3c4d";
  const fini = avancer(envoi, { type: "confirme", lien });
  assert.equal(fini.etape, "confirme");
  assert.deepEqual(textes(fini).slice(-2), [
    "aida: Pour être sûre que c’est bien toi, envoie-moi le code JobBip 1a2b3c4d sur WhatsApp.",
    "aida: Ensuite, je t’écris au plus une fois par jour. Tu pourras répondre STOP quand tu veux.",
  ]);
  assert.deepEqual(
    choix(fini).map((c) => [c.texte, c.lien]),
    [
      ["Ouvrir WhatsApp", lien],
      ["Voir mes offres", "/offres"],
    ],
  );

  // compte créé, mais sans lien lisible (réponse coupée) : jamais renvoyé au numéro, pour ne pas créer un second compte
  const sansLien = avancer(envoi, { type: "confirme", lien: null });
  assert.equal(sansLien.etape, "confirme");
  assert.equal(
    textes(sansLien).at(-2),
    "aida: Pour être sûre que c’est bien toi, envoie-moi le code sur WhatsApp.",
  );
  assert.deepEqual(
    choix(sansLien).map((c) => c.texte),
    ["Voir mes offres"],
  );

  const refus = avancer(envoi, { type: "echec", message: "WhatsApp n'est pas disponible pour le moment." });
  assert.equal(refus.etape, "numero");
  assert.equal(textes(refus).at(-1), "aida: WhatsApp n'est pas disponible pour le moment.");
});

test("le code est lu dans le lien WhatsApp", () => {
  assert.equal(codeDuLien("https://wa.me/221770000001?text=JobBip%20ab12"), "JobBip ab12");
  assert.equal(codeDuLien("pas un lien"), null);
});

test("ce qui manque, sur la carte", () => {
  assert.equal(manque(OFFRE), "Il te manque : Permis B");
  assert.equal(
    manque({ ...OFFRE, il_manque: [], a_verifier: ["Bac+2 demandé"] }),
    "À vérifier : Bac+2 demandé",
  );
  assert.equal(manque({ ...OFFRE, il_manque: [], a_verifier: [] }), null);
});

test("l'avis d'Aïda suit ce qui manque et la date", () => {
  assert.equal(
    avis(OFFRE),
    "Il ne te manque qu’un point : Permis B. Je te conseille de postuler, il reste 8 jours.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: [], jours_restants: null }),
    "Tout ce que l’annonce demande est dans ton profil. Je te conseille de postuler.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: [], jours_restants: 0 }),
    "Tout ce que l’annonce demande est dans ton profil. Je te conseille de postuler, c’est le dernier jour.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: ["Permis B", "Anglais"] }),
    "Il te manque plusieurs points. Lis bien l’annonce avant de postuler.",
  );
  assert.equal(
    avis({ ...OFFRE, il_manque: [], a_verifier: ["Diplôme : non précisé"] }),
    "L’annonce ne dit pas tout. Lis-la bien avant de postuler.",
  );
});
