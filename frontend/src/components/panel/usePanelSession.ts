"use client";

import { useEffect, useState } from "react";

import { AuthError, readToken, saveToken } from "@/lib/panel";

type Fetcher<T> = (token: string) => Promise<T>;

/**
 * Sesión de un panel privado: contraseña, datos, error y carga.
 *
 * Al abrir la página, si la pestaña ya tiene la contraseña (de este panel o del otro), carga directamente con
 * `initialFetch`. Si la contraseña deja de valer, se borra y se vuelve a la pantalla de contraseña.
 */
export function usePanelSession<T>(initialFetch: Fetcher<T>) {
  const [token, setToken] = useState<string | null>(null);
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  /** Pide los datos con la contraseña de la sesión (o con la que se acaba de escribir). */
  async function load(fetcher: Fetcher<T>, withToken: string | null = token) {
    if (!withToken) return;
    setLoading(true);
    try {
      const result = await fetcher(withToken);
      saveToken(withToken);
      setToken(withToken);
      setData(result);
      setError(null);
    } catch (err) {
      if (err instanceof AuthError) {
        saveToken(null);
        setToken(null);
        setData(null);
      }
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    saveToken(null);
    setToken(null);
    setData(null);
    setError(null);
  }

  useEffect(() => {
    const saved = readToken();
    if (!saved) return;
    initialFetch(saved)
      .then((result) => {
        setToken(saved);
        setData(result);
      })
      .catch((err) => {
        if (err instanceof AuthError) saveToken(null);
        else setError((err as Error).message);
      });
    // Solo al abrir la página.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { token, data, error, loading, load, logout };
}
