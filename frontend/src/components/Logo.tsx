/** Logo de Alter: la palabra en el violeta de la marca. */
export default function Logo({ className = "" }: { className?: string }) {
  return (
    <span className={`text-[21px] font-semibold tracking-[-0.02em] text-alter-500 ${className}`}>Alter</span>
  );
}

/** Trazos de la «A» con flecha (el palo de la «A» y la flecha que vuelve hacia atrás). */
function LogoStrokes() {
  return (
    <>
      <path d="M120 391 L256 124 L390 391" strokeWidth="56" />
      <path d="M356 326 H238 M276 286 L238 326 L276 366" strokeWidth="44" />
    </>
  );
}

/**
 * Símbolo de Alter: la «A» con flecha en blanco, con sombra oscura, sobre el cuadrado violeta.
 * Es el mismo dibujo que app/icon.svg y que la imagen para redes de lib/og.tsx.
 */
export function LogoMark({ className = "size-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 512 512" aria-hidden="true" className={className}>
      <rect width="512" height="512" rx="148" fill="#6C3CE1" />
      <g fill="none" strokeLinecap="round" strokeLinejoin="round">
        <g stroke="#121212" transform="translate(16 16)">
          <LogoStrokes />
        </g>
        <g stroke="#FFFFFF">
          <LogoStrokes />
        </g>
      </g>
    </svg>
  );
}
