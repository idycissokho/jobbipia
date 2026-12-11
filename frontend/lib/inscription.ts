/** Vérifie le formulaire avant l'envoi. L'API refait toutes ces vérifications : elle seule fait foi. */
import type { Canal, Inscription } from "./api.ts";

export type Erreurs = Record<string, string>;

export const MESSAGES = {
  prenom: "Écris ton prénom.",
  metier: "Choisis un métier dans la liste.",
  annees_experience: "Écris un nombre d’années, comme 3.",
  telephone: "Écris un numéro à 9 chiffres, comme 77 000 00 00.",
  email: "Écris une adresse complète, comme awa@exemple.sn.",
  consentement: "Coche cette case pour continuer.",
};

export const numeroValable = (texte: string) => /^((\+|00)?221)?7\d{8}$/.test(texte.replace(/[\s.()-]/g, ""));

export function valider(donnees: FormData, canal: Canal): { corps?: Inscription; erreurs: Erreurs } {
  const lire = (nom: string) => String(donnees.get(nom) ?? "").trim();
  const annees = lire("annees_experience");
  const valable: Record<keyof typeof MESSAGES, boolean> = {
    prenom: lire("prenom") !== "",
    metier: lire("metier") !== "",
    annees_experience: /^\d{1,2}$/.test(annees) && Number(annees) <= 60,
    telephone: canal === "email" || numeroValable(lire("telephone")),
    email: /^\S+@\S+\.\S+$/.test(lire("email")),
    consentement: donnees.has("consentement"),
  };
  const erreurs = Object.fromEntries(
    Object.entries(MESSAGES).filter(([champ]) => !valable[champ as keyof typeof MESSAGES]),
  );
  if (Object.keys(erreurs).length) return { erreurs };
  return {
    erreurs,
    corps: {
      prenom: lire("prenom"),
      metier: lire("metier") as Inscription["metier"],
      email: lire("email"),
      annees_experience: Number(annees),
      diplome: (lire("diplome") || null) as Inscription["diplome"],
      ville: (lire("ville") || null) as Inscription["ville"],
      canal,
      telephone: canal === "whatsapp" ? lire("telephone") : null,
      consentement: true,
    },
  };
}
