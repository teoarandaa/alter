import { ImageResponse } from "next/og";

/** Tamaño estándar de las imágenes para redes sociales (Open Graph). */
export const OG_SIZE = { width: 1200, height: 630 };
export const OG_CONTENT_TYPE = "image/png";

/** La «A» con flecha de Alter, en blanco con sombra oscura sobre el violeta de la marca (igual que app/icon.svg). */
const STROKES = `<path d="M120 391 L256 124 L390 391" stroke-width="56"/><path d="M356 326 H238 M276 286 L238 326 L276 366" stroke-width="44"/>`;
const LOGO = `data:image/svg+xml;utf8,${encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="148" fill="#6C3CE1"/><g fill="none" stroke-linecap="round" stroke-linejoin="round"><g stroke="#121212" transform="translate(16 16)">${STROKES}</g><g stroke="#FFFFFF">${STROKES}</g></g></svg>`,
)}`;

/**
 * Imagen para compartir en redes: logo, una etiqueta pequeña, el título grande y el dominio.
 * Se genera al compilar (es estática) con la tipografía que trae Next.js.
 */
export function ogImage({ eyebrow, title, subtitle }: { eyebrow: string; title: string; subtitle?: string }) {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px 80px",
          background: "linear-gradient(135deg, #ffffff 0%, #ffffff 55%, #f5f1fe 100%)",
          color: "#1d1d1f",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={LOGO} width={72} height={72} alt="" />
          <span style={{ fontSize: 30, color: "#6C3CE1" }}>{eyebrow}</span>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          <div style={{ fontSize: title.length > 48 ? 64 : 76, lineHeight: 1.08, letterSpacing: -2, maxWidth: 1000 }}>{title}</div>
          {subtitle && <div style={{ fontSize: 30, lineHeight: 1.35, color: "#6e6e73", maxWidth: 960 }}>{subtitle}</div>}
        </div>
        <div style={{ display: "flex", fontSize: 28, color: "#6C3CE1" }}>alter2mano.es</div>
      </div>
    ),
    OG_SIZE,
  );
}
