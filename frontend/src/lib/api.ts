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

export interface SearchResponse {
  product: ProductProfile;
  source_image: string | null;
  listings: Listing[];
  links: PlatformLink[];
  platforms: PlatformStatus[];
  best_savings_pct: number | null;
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

export async function searchByUrl(url: string, notes?: string, signal?: AbortSignal): Promise<SearchResponse> {
  const res = await fetch(`${API_URL}/api/search/url`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, notes: notes || null }),
    signal,
  }).catch((e) => {
    if (e?.name === "AbortError") throw e;
    throw networkError();
  });
  return handle(res);
}

export async function searchByText(description: string, newPrice?: number, signal?: AbortSignal): Promise<SearchResponse> {
  const res = await fetch(`${API_URL}/api/search/text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ description, new_price_eur: newPrice && newPrice > 0 ? newPrice : null }),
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
  newPrice?: number,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  const form = new FormData();
  form.append("image", image);
  form.append("description", description);
  if (newPrice && newPrice > 0) form.append("new_price_eur", String(newPrice));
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
  backmarket: "#000000",
  refurbed: "#1A1A1A",
  amazonrenewed: "#FF9900",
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
  backmarket: "Back Market",
  refurbed: "Refurbed",
  amazonrenewed: "Amazon Reacondicionados",
  cex: "CeX",
  cashconverters: "Cash Converters",
  secondbest: "Secondbest",
  todocoleccion: "Todocolección",
  cochesnet: "Coches.net",
  autoscout24: "AutoScout24",
};

const eur = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: 2 });
export const formatEur = (value: number | null | undefined) => (value == null ? "—" : eur.format(value));
