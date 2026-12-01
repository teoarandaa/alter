/** Página de Trustpilot para escribir una opinión sobre Alter (desde ella se llega también al perfil). */
export const TRUSTPILOT_REVIEW_URL = "https://es.trustpilot.com/evaluate/alter2mano.es";

/**
 * Botón para escribir una reseña de Alter en Trustpilot, con el aspecto del TrustBox «Review
 * Collector» pero con nuestro propio texto, traducido. Es un enlace normal: no carga ningún script
 * ni iframe de Trustpilot.
 *
 * `text` lleva el hueco {brand} donde va la estrella y la palabra «Trustpilot», para que cada idioma
 * lo coloque donde le corresponda («Escribe una reseña en {brand}», «Idatzi iritzi bat {brand}-en»).
 */
export default function TrustpilotButton({ text }: { text: string }) {
  const [before, after = ""] = text.split("{brand}");
  return (
    <a
      href={TRUSTPILOT_REVIEW_URL}
      target="_blank"
      rel="noopener"
      // El texto va repartido en piezas separadas por el «gap»: el nombre accesible lo junta con espacios.
      aria-label={text.replace("{brand}", "Trustpilot")}
      className="inline-flex h-[52px] items-center gap-1.5 rounded-[28px] border border-[#04382c] bg-white px-4 text-[16px] tracking-normal text-[#191919] transition-colors duration-300 hover:bg-[#f5faf8]"
    >
      {before.trim() && <span>{before.trim()}</span>}
      <span className="inline-flex items-center gap-1 font-semibold tracking-[-0.02em]">
        <TrustpilotStar />
        Trustpilot
      </span>
      {after.trim() && <span className={after.startsWith("-") ? "-ml-1.5" : ""}>{after.trim()}</span>}
    </a>
  );
}

/** Estrella verde de Trustpilot. */
function TrustpilotStar() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="size-[22px] shrink-0 fill-[#00b67a]">
      <path d="M12 1.5l2.47 7.6h7.99l-6.46 4.7 2.47 7.6L12 16.7l-6.47 4.7 2.47-7.6-6.46-4.7h7.99z" />
    </svg>
  );
}
