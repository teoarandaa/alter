/**
 * Lo común a los paneles privados (/admin y /stats): dirección del backend, contraseña y peticiones.
 *
 * Los dos paneles usan la misma contraseña (ALTER_ADMIN_TOKEN) y la guardan con la misma clave en
 * sessionStorage: si ya has entrado en uno, el otro no vuelve a pedirla. Se borra al cerrar la pestaña.
 */

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

const TOKEN_KEY = "alter-admin-token";

export class AuthError extends Error {}

export function readToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function saveToken(token: string | null) {
  try {
    if (token) sessionStorage.setItem(TOKEN_KEY, token);
    else sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    /* sin almacenamiento: habrá que volver a escribir la contraseña */
  }
}

/** GET a un endpoint privado del backend. Lanza AuthError si la contraseña no vale. */
export async function panelGet(path: string, token: string, params?: URLSearchParams): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}${params?.size ? `?${params}` : ""}`, {
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    });
  } catch {
    throw new Error("No hay conexión con el backend de Alter.");
  }
  if (res.status === 401) throw new AuthError("Contraseña incorrecta.");
  if (res.status === 404) throw new Error("El panel está desactivado: falta ALTER_ADMIN_TOKEN en el backend.");
  if (!res.ok) throw new Error(`El backend respondió con error ${res.status}.`);
  return res;
}
