export type MatchType = "exact" | "similar";

export interface ProductProfile {
  name: string;
  brand: string | null;
  model: string | null;
  category: string;
  materials: string[];
  key_features: string[];
  new_price_eur: number | null;
  search_queries: string[];
}

export interface Listing {
  id: string;
  platform: string;
  title: string;
  price_eur: number | null;
  url: string;
  image: string | null;
  location: string | null;
  condition: string | null;
  similarity: number | null;
  match_type: MatchType | null;
  savings_eur: number | null;
  savings_pct: number | null;
  sponsored: boolean;
}

export interface PlatformLink {
  platform: string;
  name: string;
  url: string;
}

export interface PlatformStatus {
  platform: string;
  name: string;
  ok: boolean;
  count: number;
  error: string | null;
}

/** Precio nuevo encontrado buscando el producto en internet (solo da el ahorro; no descarta anuncios). */
export interface EstimatedPrice {
  price_eur: number;
  source_url: string;
  /** Dominio de la tienda, p. ej. «mediamarkt.es». */
  source_name: string;
}

export interface SearchResponse {
  product: ProductProfile;
  source_image: string | null;
  /** Solo si product.new_price_eur es null y se ha encontrado el precio en internet. */
  estimated_new_price: EstimatedPrice | null;
  listings: Listing[];
  links: PlatformLink[];
  platforms: PlatformStatus[];
  best_savings_pct: number | null;
  /** Precio máximo que puso el usuario (búsqueda por foto o por texto): ningún anuncio lo pasa. */
  max_price_eur: number | null;
  demo_mode: boolean;
  ai_enabled: boolean;
  /** Para pedir la siguiente tanda con «Ver más»; null si no quedan más anuncios. */
  next_cursor: string | null;
}

/** Siguiente tanda de anuncios de una búsqueda (botón «Ver más»). */
export interface MoreResponse {
  listings: Listing[];
  platforms: PlatformStatus[];
  next_cursor: string | null;
}

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

/**
 * Error de una búsqueda. El buscador elige el mensaje en el idioma de la página a partir del
 * código HTTP (`status`, 0 si no hubo conexión); `detail` es el texto del backend, en castellano.
 */
export class SearchError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string | null = null,
  ) {
    super(detail ?? (status ? `HTTP ${status}` : "Sin conexión"));
    this.name = "SearchError";
  }
}

async function handle<T = SearchResponse>(res: Response): Promise<T> {
  if (res.ok) return res.json();
  let detail: string | null = null;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") detail = body.detail;
  } catch {
    /* respuesta sin JSON */
  }
  throw new SearchError(res.status, detail);
}

/**
 * Despierta el backend sin esperar respuesta. En el plan gratuito de Render se apaga tras 15 minutos
 * sin uso y tarda casi un minuto en arrancar: avisándole al abrir la web, ya está listo (o casi)
 * cuando el usuario pulsa buscar. `no-cors` porque no hace falta leer la respuesta.
 */
export function wakeBackend(): void {
  fetch(`${API_URL}/api/health`, { mode: "no-cors", cache: "no-store" }).catch(() => {
    /* si falla, la búsqueda lo volverá a intentar */
  });
}

function networkError(): Error {
  return new SearchError(0);
}

export async function searchByUrl(
  url: string,
  notes?: string,
  city?: string,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  const res = await fetch(`${API_URL}/api/search/url`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, notes: notes || null, city: city || null }),
    signal,
  }).catch((e) => {
    if (e?.name === "AbortError") throw e;
    throw networkError();
  });
  return handle(res);
}

export async function searchByText(
  description: string,
  maxPrice?: number,
  city?: string,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  const res = await fetch(`${API_URL}/api/search/text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ description, max_price_eur: maxPrice && maxPrice > 0 ? maxPrice : null, city: city || null }),
    signal,
  }).catch((e) => {
    if (e?.name === "AbortError") throw e;
    throw networkError();
  });
  return handle(res);
}

export async function searchByImage(
  image: File,
  description: string,
  maxPrice?: number,
  city?: string,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  const form = new FormData();
  form.append("image", image);
  form.append("description", description);
  if (maxPrice && maxPrice > 0) form.append("max_price_eur", String(maxPrice));
  if (city) form.append("city", city);
  const res = await fetch(`${API_URL}/api/search/image`, { method: "POST", body: form, signal }).catch((e) => {
    if (e?.name === "AbortError") throw e;
    throw networkError();
  });
  return handle(res);
}

/**
 * Siguiente tanda de anuncios. Cada llamada vuelve a consultar las webs (y cuesta dinero), así que solo se
 * hace cuando el usuario pulsa «Ver más» y no quedan anuncios guardados que enseñar.
 */
export async function loadMore(cursor: string, signal?: AbortSignal): Promise<MoreResponse> {
  const res = await fetch(`${API_URL}/api/search/more`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ cursor }),
    signal,
  }).catch((e) => {
    if (e?.name === "AbortError") throw e;
    throw networkError();
  });
  return handle<MoreResponse>(res);
}

export const PLATFORM_COLORS: Record<string, string> = {
  wallapop: "#13C1AC",
  milanuncios: "#F15A24",
  vinted: "#09B1BA",
  ebay: "#E53238",
  facebook: "#0866FF",
  backmarket: "#000000",
  refurbed: "#1A1A1A",
  cex: "#E3001B",
  cashconverters: "#0B3D91",
  secondbest: "#222222",
  todocoleccion: "#C8102E",
  cochesnet: "#E60E27",
  autoscout24: "#333333",
};

export const PLATFORM_NAMES: Record<string, string> = {
  wallapop: "Wallapop",
  milanuncios: "Milanuncios",
  vinted: "Vinted",
  ebay: "eBay",
  facebook: "Facebook Marketplace",
  backmarket: "Back Market",
  refurbed: "Refurbed",
  cex: "CeX",
  cashconverters: "Cash Converters",
  secondbest: "Secondbest",
  todocoleccion: "Todocolección",
  cochesnet: "Coches.net",
  autoscout24: "AutoScout24",
};

const eur = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: 2 });
export const formatEur = (value: number | null | undefined) => (value == null ? "—" : eur.format(value));

/**
 * Lee un precio escrito a mano, con los separadores a la española o a la inglesa: «1.500» y «1,500» son mil
 * quinientos; «99,90» y «99.90», noventa y nueve con noventa. El último separador es decimal solo si le siguen una
 * o dos cifras. Devuelve null si no hay un precio válido.
 */
export function parseEur(text: string): number | null {
  const clean = text.replace(/[^\d.,]/g, "");
  const last = Math.max(clean.lastIndexOf(","), clean.lastIndexOf("."));
  const decimals = clean.length - last - 1;
  const normalized =
    last >= 0 && decimals >= 1 && decimals <= 2
      ? `${clean.slice(0, last).replace(/[.,]/g, "")}.${clean.slice(last + 1)}`
      : clean.replace(/[.,]/g, "");
  const value = Number(normalized);
  return normalized && Number.isFinite(value) && value > 0 ? value : null;
}
