/** Cliente del panel privado de estadísticas (GET /api/admin/insights del backend). */

import { panelGet } from "./panel";

interface Block {
  status: "ok" | "error";
  message?: string;
}

export type Mode = "url" | "text" | "image";

export interface PriceSummary {
  /** Precios de anuncios que se han contado (exactos o, si no había, muy parecidos). */
  price_samples: number;
  avg_price: number | null;
  /** Aproximada: se calcula con tramos de precio, sin guardar cada precio. */
  median_price: number | null;
  min_price: number | null;
  max_price: number | null;
  avg_new_price: number | null;
}

export interface TotalsBlock extends Block {
  searches?: number;
  with_results?: number;
  with_results_pct?: number | null;
  by_mode?: Record<Mode, number>;
  by_group?: { group: string; searches: number; pct: number | null }[];
  previous_searches?: number | null;
  /** Variación de búsquedas frente al mes anterior, en %. */
  change_pct?: number | null;
  since?: string | null;
  /** El recuento empezó a mitad de mes. */
  partial?: boolean;
}

export interface PlatformRow {
  key: string;
  name: string;
  searches: number;
  with_results_pct: number | null;
  avg_listings: number | null;
}

export interface ProductRow extends PriceSummary {
  key: string;
  group: string;
  category: string | null;
  brand: string | null;
  model: string | null;
  searches: number;
  with_results_pct: number | null;
}

export interface CategoryRow extends PriceSummary {
  key: string;
  group: string;
  category: string;
  searches: number;
  products: number;
  with_results_pct: number | null;
}

export interface BrandRow {
  brand: string;
  searches: number;
  products: number;
  with_results_pct: number | null;
}

export interface Insights {
  generated_at: string;
  cached: boolean;
  month: string; // AAAA-MM
  previous_month: string;
  /** Umbral de anonimato aplicado (nunca menos de 5). */
  min: number;
  /** "memory": el backend no tiene APIFY_TOKEN y solo ve lo contado desde que arrancó. */
  storage: "apify" | "memory";
  /** false con ALTER_STATS_ENABLED=0 (preproducción): no cuenta, pero lee los datos de producción. */
  stats_enabled: boolean;
  totals: TotalsBlock;
  platforms: Block & { rows?: PlatformRow[] };
  products: Block & { rows?: ProductRow[]; total?: number; below_threshold?: number };
  categories: Block & { rows?: CategoryRow[] };
  brands: Block & { rows?: BrandRow[] };
}

export type Threshold = "5" | "10" | "20";

export const THRESHOLDS: { value: Threshold; label: string }[] = [
  { value: "5", label: "5" },
  { value: "10", label: "10" },
  { value: "20", label: "20" },
];

export const MODE_LABELS: Record<Mode, string> = { url: "Enlace", text: "Texto", image: "Foto" };

const GROUP_LABELS: Record<string, string> = {
  general: "General",
  electronica: "Electrónica",
  moda: "Moda",
  hogar: "Hogar",
  deporte: "Deporte",
  libros_ocio: "Libros y ocio",
  musica: "Música",
  infantil: "Infantil",
  motor: "Motor",
  coleccionismo: "Coleccionismo",
};

export function groupLabel(group: string): string {
  return GROUP_LABELS[group] ?? group;
}

/** month null = el mes en curso (lo decide el backend). */
function params(month: string | null, min: Threshold, refresh = false): URLSearchParams {
  const p = new URLSearchParams({ min });
  if (month) p.set("month", month);
  if (refresh) p.set("refresh", "true");
  return p;
}

export async function fetchInsights(
  token: string,
  month: string | null,
  min: Threshold,
  refresh = false,
): Promise<Insights> {
  const res = await panelGet("/api/admin/insights", token, params(month, min, refresh));
  return res.json();
}

/** Descarga el informe del mes en CSV (la petición lleva la contraseña, así que no vale un enlace normal). */
export async function downloadInsightsCsv(token: string, month: string, min: Threshold): Promise<void> {
  const res = await panelGet("/api/admin/insights.csv", token, params(month, min));
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = `alter-estadisticas-${month}-min${min}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

/** Los últimos `count` meses (AAAA-MM, en UTC) hasta el de `now`, de más reciente a más antiguo. */
export function lastMonths(now: Date, count = 12): string[] {
  const months: string[] = [];
  for (let i = 0; i < count; i++) {
    const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - i, 1));
    months.push(d.toISOString().slice(0, 7));
  }
  return months;
}

/** «diciembre de 2026». */
export function monthName(month: string, withYear = true): string {
  return new Intl.DateTimeFormat("es-ES", {
    month: "long",
    ...(withYear ? { year: "numeric" } : {}),
    timeZone: "UTC",
  }).format(new Date(`${month}-01T00:00:00Z`));
}

export function formatEur(value: number | null | undefined): string {
  if (value == null) return "—";
  return new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR",
    // Euros enteros: para un informe de mercado los céntimos sobran (salvo en precios muy bajos).
    minimumFractionDigits: 0,
    maximumFractionDigits: value >= 10 ? 0 : 2,
  }).format(value);
}

export function formatPct(value: number | null | undefined): string {
  if (value == null) return "—";
  return `${value.toLocaleString("es-ES", { maximumFractionDigits: 1 })} %`;
}

export function formatInt(value: number | null | undefined): string {
  return value == null ? "—" : value.toLocaleString("es-ES");
}
