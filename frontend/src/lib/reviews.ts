/**
 * Valoraciones de la portada.
 *
 * Se escriben en src/content/valoraciones.json, una por objeto:
 *   { "Nombre": "Lucía M.", "Estrellas": 5, "valoracion": "Texto de la opinión" }
 * Las estrellas van de 0 a 5 y admiten medias (4.5). Opcionalmente, "idioma" con el código del idioma
 * en que está escrita ("ca", "gl"…); si falta, se da por hecho que es castellano.
 *
 * El tamaño de cada tarjeta en escritorio sale solo de la longitud del texto, y se reparten en filas
 * de 12 columnas que siempre quedan completas, así que se pueden añadir o quitar sin tocar nada más.
 */
import data from "@/content/valoraciones.json";

type RawReview = { Nombre: string; Estrellas: number; valoracion: string; idioma?: string };

export type Review = {
  name: string;
  stars: number;
  text: string;
  lang: string;
  /** Columnas que ocupa en la cuadrícula de 12 del escritorio. */
  span: number;
  /**
   * Tamaño del texto: «quote» para las opiniones cortas (titular grande), «lg» para las tarjetas
   * anchas, «md» y «sm» para el resto.
   */
  size: "sm" | "md" | "lg" | "quote";
  /** Las opiniones largas se destacan con fondo violeta claro. */
  featured: boolean;
};

const COLUMNS = 12;
const MIN_SPAN = 3;

/** Ancho preferido según lo largo que sea el texto. */
function preferredSpan(text: string): number {
  if (text.length > 190) return 6;
  if (text.length > 90) return 4;
  return 3;
}

/** Reparte las columnas sobrantes de una fila entre sus tarjetas, empezando por la primera. */
function fillRow(row: number[], spans: number[], free: number) {
  for (let k = 0; free > 0; k = (k + 1) % row.length, free--) spans[row[k]]++;
}

/** Coloca las tarjetas en filas de 12 columnas sin dejar huecos. */
function layout(preferred: number[]): number[] {
  const spans: number[] = [];
  let row: number[] = [];
  let free = COLUMNS;

  preferred.forEach((wanted, i) => {
    let span = wanted;
    if (span > free) {
      // Si casi cabe, se estrecha un poco; si no, la fila se completa y la tarjeta pasa a la siguiente.
      if (free >= MIN_SPAN && span - free <= 1) {
        span = free;
      } else {
        fillRow(row, spans, free);
        row = [];
        free = COLUMNS;
      }
    }
    spans[i] = span;
    row.push(i);
    free -= span;
    if (free === 0) {
      row = [];
      free = COLUMNS;
    }
  });
  if (row.length && free < COLUMNS) fillRow(row, spans, free);
  return spans;
}

export function getReviews(): Review[] {
  const clean = (data as RawReview[])
    .map((r) => ({
      name: String(r.Nombre ?? "").trim(),
      stars: Math.min(5, Math.max(0, Number(r.Estrellas) || 0)),
      text: String(r.valoracion ?? "").trim(),
      lang: r.idioma?.trim() || "es",
    }))
    .filter((r) => r.name && r.text);

  const preferred = clean.map((r) => preferredSpan(r.text));
  const spans = layout(preferred);
  return clean.map((r, i) => ({
    ...r,
    span: spans[i],
    size: r.text.length <= 60 ? "quote" : spans[i] >= 6 ? "lg" : spans[i] >= 4 ? "md" : "sm",
    featured: preferred[i] >= 6,
  }));
}
