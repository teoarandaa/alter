"use client";

import { useState } from "react";

/** Pantalla de contraseña de los paneles privados (/admin y /stats). */
export default function PanelLogin({
  loading,
  error,
  onSubmit,
}: {
  loading: boolean;
  error: string | null;
  onSubmit: (password: string) => void;
}) {
  const [password, setPassword] = useState("");
  return (
    <form
      className="mx-auto mt-10 max-w-[380px] rounded-[28px] bg-white p-8 shadow-[0_2px_24px_rgba(0,0,0,0.04)]"
      onSubmit={(e) => {
        e.preventDefault();
        if (password.trim()) onSubmit(password.trim());
      }}
    >
      <label className="mt-6 block text-[13px] font-medium text-ink-2" htmlFor="admin-password">
        Contraseña
      </label>
      <input
        id="admin-password"
        type="password"
        autoComplete="current-password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        className="mt-2 w-full rounded-xl bg-paper px-4 py-3 text-[17px] outline-none ring-alter-500/40 focus:ring-2"
      />
      {error && <p className="mt-3 text-[14px] text-red-600">{error}</p>}
      <button
        type="submit"
        disabled={loading}
        className="mt-6 w-full rounded-full bg-alter-500 px-6 py-3 text-[17px] text-white transition-colors hover:bg-alter-600 disabled:opacity-60"
      >
        {loading ? "Cargando…" : "Entrar"}
      </button>
    </form>
  );
}
