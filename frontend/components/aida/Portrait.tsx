/** Le visage d'Aïda, dessiné : une agente, jamais présentée comme une vraie personne (ADR 0006). */
export function Portrait({ taille }: { taille: number }) {
  return (
    <svg
      width={taille}
      height={taille}
      viewBox="0 0 64 64"
      aria-hidden="true"
      style={{ display: "block", borderRadius: "50%" }}
    >
      <circle cx="32" cy="32" r="32" fill="var(--or-clair)" />
      <path d="M10 66c2-13 11-19.5 22-19.5S52 53 54 66z" fill="var(--brun)" />
      <path d="M26 47.5l6 7 6-7z" fill="var(--or)" />
      <rect x="27.5" y="38" width="9" height="10" rx="4" fill="var(--bronze-texte)" />
      <ellipse cx="32" cy="31" rx="10.5" ry="12.5" fill="var(--bronze)" />
      <path
        d="M20.5 30c-1.5-11 4.5-18.5 11.5-18.5S45 19 43.5 30c-2.5-5.5-6.5-8-11.5-8s-9 2.5-11.5 8z"
        fill="var(--brun)"
      />
      <path d="M24 14.5c5-6.5 15-6.5 19.5-.5-5.5-1.5-13-1.8-19.5.5z" fill="var(--or)" />
      <circle cx="42.5" cy="13.5" r="3.6" fill="var(--or)" />
      <ellipse cx="28" cy="32" rx="1.3" ry="1.6" fill="var(--brun)" />
      <ellipse cx="36" cy="32" rx="1.3" ry="1.6" fill="var(--brun)" />
      <path
        d="M28.6 37.2Q32 40.2 35.4 37.2"
        fill="none"
        stroke="var(--brun)"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
      <circle cx="21.6" cy="35.5" r="1.7" fill="var(--or)" />
      <circle cx="42.4" cy="35.5" r="1.7" fill="var(--or)" />
    </svg>
  );
}
