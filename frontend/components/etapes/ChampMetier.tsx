"use client";

import { useEffect, useRef, useState } from "react";

import { Picto } from "@/components/aida/Picto";
import { api, type Reconnaissance } from "@/lib/api";
import { type Metier, METIERS } from "@/lib/choix";

import styles from "./etapes.module.css";

const PAUSE = 250; // ms sans frappe avant de demander des propositions
type Proposition = Reconnaissance["propositions"][number];

const majuscule = (texte: string) => texte.charAt(0).toUpperCase() + texte.slice(1);

/**
 * Le métier écrit avec ses mots (maquette `Saisie.dc.html`) : le dictionnaire le reconnaît, ou propose des métiers proches.
 * Sans réponse de l'API, la liste des domaines reste toujours possible.
 */
export function ChampMetier({
  texte,
  metier,
  erreur,
  ecrire,
  choisir,
}: {
  texte: string;
  metier: Metier | null;
  erreur?: string;
  ecrire: (texte: string) => void;
  choisir: (texte: string, metier: Metier) => void;
}) {
  const [propositions, setPropositions] = useState<Proposition[]>([]);
  /** null : la liste s'ouvre d'elle-même quand le métier manque ; sinon, la personne a choisi. */
  const [liste, setListe] = useState<boolean | null>(null);
  const derniere = useRef(0);
  const minuteur = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(minuteur.current), []);

  function changer(valeur: string) {
    ecrire(valeur);
    clearTimeout(minuteur.current);
    const numero = ++derniere.current;
    if (valeur.trim().length < 2) {
      setPropositions([]);
      return;
    }
    minuteur.current = setTimeout(() => {
      api
        .reconnaitreMetier(valeur.slice(0, 80))
        .then((r) => {
          if (numero !== derniere.current) return; // une réponse plus ancienne que la frappe
          setPropositions(r.propositions);
          if (r.metier) choisir(valeur, r.metier as Metier);
        })
        .catch(() => numero === derniere.current && setPropositions([]));
    }, PAUSE);
  }

  function prendre(nouveauTexte: string, nouveau: Metier) {
    derniere.current++; // une réponse en route ne remplace plus ce choix
    clearTimeout(minuteur.current);
    setPropositions([]);
    setListe(null);
    choisir(nouveauTexte, nouveau);
  }

  const proposees = metier ? [] : propositions;
  const listeOuverte = liste ?? (!!erreur && !proposees.length);
  return (
    <div className={styles.champ}>
      <label htmlFor="metier">Ton métier</label>
      <span className={`${styles.boite} ${erreur ? styles.refuse : ""}`}>
        <Picto nom="recherche" taille={18} />
        <input
          id="metier"
          value={texte}
          onChange={(e) => changer(e.target.value)}
          placeholder="Écris-le avec tes mots"
          autoComplete="off"
          maxLength={80}
          aria-invalid={erreur ? true : undefined}
          aria-describedby={erreur ? "metier-erreur" : "metier-aide"}
        />
      </span>
      {proposees.length > 0 && (
        <ul aria-label="Métiers proposés" className={styles.propositions}>
          {proposees.map((p) => (
            <li key={p.expression}>
              <button type="button" onClick={() => prendre(majuscule(p.expression), p.metier as Metier)}>
                <Picto nom="livre" taille={16} />
                <span>
                  <strong>{majuscule(p.expression)}</strong>
                  <span> · {METIERS[p.metier as Metier]}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <p aria-live="polite" className={metier ? styles.reconnu : styles.cache}>
        {metier && (
          <>
            <Picto nom="check" taille={16} />
            {METIERS[metier]}
          </>
        )}
      </p>
      {erreur && (
        <p id="metier-erreur" className={styles.erreur}>
          {erreur}
        </p>
      )}
      <span id="metier-aide" className={styles.aide}>
        Pas dans la liste ?{" "}
        <button
          type="button"
          className={styles.lienBouton}
          aria-expanded={listeOuverte}
          aria-controls="domaines"
          onClick={() => setListe(!listeOuverte)}
        >
          Voir les {Object.keys(METIERS).length} domaines
        </button>
      </span>
      {listeOuverte && (
        <ul id="domaines" aria-label="Domaines" className={styles.puces}>
          {(Object.entries(METIERS) as [Metier, string][]).map(([code, nom]) => (
            <li key={code}>
              <button
                type="button"
                className={`${styles.puce} ${metier === code ? styles.choisie : ""}`}
                aria-pressed={metier === code}
                onClick={() => prendre(nom, code)}
              >
                {metier === code && <Picto nom="check" taille={16} />}
                {nom}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
