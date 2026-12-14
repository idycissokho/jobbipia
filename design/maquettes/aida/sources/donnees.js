const bas = x => /^(Excel|JavaScript|Permis)/.test(x) ? x : x.charAt(0).toLowerCase() + x.slice(1);
const METIERS = {
  'Comptabilité': { hors: 'Chauffeur livreur', chef: 'Directeur financier', bon: 'Assistant comptable', second: 'Aide-comptable', louche: 'Comptable, dossier à 15 000 F', ok: ['Licence en comptabilité', 'Excel'], ko: 'Logiciel Sage', nom: 'en comptabilité' },
  'Commerce': { hors: 'Aide-soignant', chef: 'Directeur commercial', bon: 'Commercial terrain', second: 'Vendeur en boutique', louche: 'Vendeur, dossier à 15 000 F', ok: ['Niveau Bac', 'Bon contact client'], ko: 'Permis B', nom: 'dans le commerce' },
  'Transport': { hors: 'Aide-comptable', chef: 'Responsable de flotte', bon: 'Chauffeur livreur', second: 'Chauffeur de bus', louche: 'Chauffeur, dossier à 15 000 F', ok: ['Permis B', 'Bonne connaissance des routes'], ko: 'Permis C', nom: 'dans le transport' },
  'Informatique': { hors: 'Serveur en salle', chef: 'Directeur informatique', bon: 'Développeur web', second: 'Technicien support', louche: 'Webmaster, dossier à 15 000 F', ok: ['Licence en informatique', 'JavaScript'], ko: 'Anglais courant', nom: 'en informatique' }
};
