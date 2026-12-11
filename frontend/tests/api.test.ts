import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

import { api, ErreurApi, type Inscription } from "../lib/api.ts";

const vraiFetch = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = vraiFetch;
});

/** Remplace le réseau et garde les demandes envoyées. */
function repondre(reponse: () => Response | Promise<Response>) {
  const demandes: { adresse: string; options: RequestInit }[] = [];
  globalThis.fetch = async (adresse, options = {}) => {
    demandes.push({ adresse: String(adresse), options });
    return reponse();
  };
  return demandes;
}

const AWA: Inscription = {
  prenom: "Awa",
  metier: "comptabilite",
  email: "awa@exemple.sn",
  annees_experience: 3,
  consentement: true,
};

test("l'inscription passe par le site, en JSON", async () => {
  const demandes = repondre(() => Response.json({ message: "ok" }, { status: 202 }));
  assert.deepEqual(await api.inscrire(AWA), { message: "ok" });
  const [demande] = demandes;
  assert.equal(demande?.adresse, "/api/inscription");
  assert.equal(demande?.options.method, "POST");
  assert.deepEqual(demande?.options.headers, { "Content-Type": "application/json" });
  assert.deepEqual(JSON.parse(String(demande?.options.body)), AWA);
});

test("les champs refusés gardent leur message", async () => {
  repondre(() => Response.json({ erreurs: { prenom: "Écris ton prénom." } }, { status: 422 }));
  await assert.rejects(api.inscrire(AWA), (e: ErreurApi) => {
    assert.equal(e.statut, 422);
    assert.deepEqual(e.champs, { prenom: "Écris ton prénom." });
    return true;
  });
});

test("un refus donne le message de l'API", async () => {
  repondre(() => Response.json({ message: "Ce lien ne marche plus." }, { status: 400 }));
  await assert.rejects(api.seConnecter("x"), { statut: 400, message: "Ce lien ne marche plus.", champs: {} });
});

for (const corps of ["Internal Server Error", "null"]) {
  test(`une panne illisible reste une erreur claire (${corps})`, async () => {
    repondre(() => new Response(corps, { status: 500 }));
    await assert.rejects(api.profil(), { statut: 500, message: "Réessaie dans quelques minutes." });
  });
}

test("une réponse coupée en route est une erreur claire", async () => {
  repondre(() => new Response('{"total": 1, "off', { status: 200 }));
  await assert.rejects(api.offres(), { name: "ErreurApi", message: "Réessaie dans quelques minutes." });
});

test("sans réseau", async () => {
  repondre(() => Promise.reject(new TypeError("fetch failed")));
  await assert.rejects(api.profil(), { name: "ErreurApi", statut: 0 });
});

test("être connecté ou non n'est pas une erreur, une panne si", async () => {
  repondre(() => new Response(null, { status: 204 }));
  assert.equal(await api.estConnecte(), true);
  repondre(() => Response.json({ message: "Connecte-toi pour continuer." }, { status: 401 }));
  assert.equal(await api.estConnecte(), false);
  repondre(() => Response.json({ message: "panne" }, { status: 503 }));
  await assert.rejects(api.estConnecte(), { statut: 503 });
});

test("les filtres vides ne sont pas envoyés", async () => {
  const demandes = repondre(() => Response.json({ total: 0, offres: [] }));
  await api.offres();
  await api.offres({ contrat: "cdi", score_min: 0, debut: undefined });
  assert.deepEqual(
    demandes.map((d) => d.adresse),
    ["/api/offres", "/api/offres?contrat=cdi&score_min=0"],
  );
});
