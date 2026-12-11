const SOURIRE = "M139 133A25 25 0 0 1 189 133V171A71 71 0 0 1 47 171A25 25 0 0 1 97 171A21 21 0 0 0 139 171Z";
const ETOILE =
  "M159.02 11.14Q164 2 168.98 11.14L177.33 26.45Q179.58 30.56 184.18 31.42L201.32 34.63Q211.55 36.55 204.4 44.11L192.42 56.78Q189.2 60.19 189.81 64.83L192.05 82.13Q193.39 92.45 183.98 87.99L168.23 80.51Q164 78.5 159.77 80.51L144.02 87.99Q134.61 92.45 135.95 82.13L138.19 64.83Q138.8 60.19 135.58 56.78L123.6 44.11Q116.45 36.55 126.68 34.63L143.82 31.42Q148.42 30.56 150.67 26.45Z";

/** Le logo de `design/logo/` : J brun et étoile blanche sur or, J blanc et étoile or sur brun. */
export function Logo({ taille, fond = "or" }: { taille: number; fond?: "or" | "brun" }) {
  return (
    <svg width={taille} height={taille} viewBox="0 0 256 256" aria-hidden="true">
      <path d={SOURIRE} fill={fond === "or" ? "var(--brun)" : "var(--blanc)"} />
      <path d={ETOILE} fill={fond === "or" ? "var(--blanc)" : "var(--or)"} />
    </svg>
  );
}
