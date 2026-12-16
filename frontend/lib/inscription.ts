/** Les messages des champs, les mêmes que ceux de l'API ; elle seule fait foi. */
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
