"use client";

import { AlertCircle, LogOut, RefreshCw } from "lucide-react";

/** Piezas comunes de los paneles privados (/admin y /stats). */

export function statusText(status: string): string {
  return status === "not_configured" ? "Sin configurar" : "Error al consultar";
}

/** Hora de los datos, botón de actualizar y botón de salir. */
export function PanelToolbar({
  generatedAt,
  loading,
  onRefresh,
  onLogout,
}: {
  generatedAt: string;
  loading: boolean;
  onRefresh: () => void;
  onLogout: () => void;
}) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-[13px] text-ink-3">
        Actualizado a las{" "}
        {new Intl.DateTimeFormat("es-ES", { hour: "2-digit", minute: "2-digit" }).format(new Date(generatedAt))}
      </span>
      <button
        type="button"
        onClick={onRefresh}
        disabled={loading}
        className="inline-flex items-center gap-1.5 rounded-full bg-white px-4 py-2 text-[14px] text-ink shadow-[0_1px_8px_rgba(0,0,0,0.05)] hover:text-alter-500 disabled:opacity-60"
      >
        <RefreshCw className={`size-4 ${loading ? "animate-spin" : ""}`} strokeWidth={1.8} />
        Actualizar
      </button>
      <button
        type="button"
        onClick={onLogout}
        aria-label="Salir"
        className="rounded-full bg-white p-2 text-ink-2 shadow-[0_1px_8px_rgba(0,0,0,0.05)] hover:text-ink"
      >
        <LogOut className="size-4" strokeWidth={1.8} />
      </button>
    </div>
  );
}

export function Tile({
  label,
  value,
  note,
  meter,
  className = "",
  children,
}: {
  label: string;
  value?: string;
  note?: React.ReactNode;
  meter?: number;
  className?: string;
  children?: React.ReactNode;
}) {
  return (
    <div className={`flex flex-col rounded-[22px] bg-white p-5 sm:p-6 ${className}`}>
      <p className="text-[13px] font-semibold text-ink-3">{label}</p>
      {value !== undefined && <p className="headline mt-3 text-[28px] tabular-nums sm:text-[34px]">{value}</p>}
      {meter !== undefined && (
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-paper" role="presentation">
          <div
            className={`h-full rounded-full ${meter >= 0.8 ? "bg-red-500" : "bg-alter-500"}`}
            style={{ width: `${Math.min(100, Math.max(2, meter * 100))}%` }}
          />
        </div>
      )}
      {children}
      {note && <p className="mt-2 text-[13px] text-ink-2">{note}</p>}
    </div>
  );
}

export function Card({
  title,
  children,
  aside,
  className = "",
}: {
  title: string;
  children: React.ReactNode;
  /** Algo pequeño a la derecha del título (una nota o un botón). */
  aside?: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`rounded-[22px] bg-white p-5 sm:p-6 ${className}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h2 className="text-[17px] font-semibold text-ink">{title}</h2>
        {aside}
      </div>
      <div className="mt-4">{children}</div>
    </section>
  );
}

/** Aviso dentro de un bloque que no ha podido cargar: el resto del panel sigue funcionando. */
export function Notice({ block }: { block: { status: string; message?: string } }) {
  return (
    <p className="flex gap-2 text-[15px] text-ink-2">
      <AlertCircle className={`mt-0.5 size-4 shrink-0 ${block.status === "error" ? "text-red-500" : "text-ink-3"}`} />
      <span>
        <span className="font-medium text-ink">{statusText(block.status)}.</span> {block.message}
      </span>
    </p>
  );
}
