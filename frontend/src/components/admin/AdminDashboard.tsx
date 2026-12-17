"use client";

import Link from "next/link";
import { useState } from "react";

import PanelLogin from "@/components/panel/PanelLogin";
import { Card, Notice, PanelToolbar, statusText, Tile } from "@/components/panel/ui";
import { usePanelSession } from "@/components/panel/usePanelSession";
import Segmented from "@/components/Segmented";
import { AdminStats, fetchAdminStats, formatDay, formatUsd, Range, RANGES } from "@/lib/admin";

import DailyCostChart, { granularityFor } from "./DailyCostChart";
import MonthlyUserCost from "./MonthlyUserCost";

/** Panel privado: gasto en Claude y Apify, búsquedas y coste por búsqueda. */
export default function AdminDashboard() {
  const { token, data: stats, error, loading, load, logout } = usePanelSession<AdminStats>((t) => fetchAdminStats(t));
  const [range, setRange] = useState<Range>("cycle");

  if (!token || !stats) {
    return (
      <PanelLogin
        loading={loading}
        error={error}
        onSubmit={(password) => void load((t) => fetchAdminStats(t, range), password)}
      />
    );
  }

  const { totals, claude, apify, period, backend } = stats;
  const periodEnd = new Date(new Date(period.end).getTime() - 1).toISOString();
  const rangeLabel = RANGES.find((r) => r.value === period.range)?.label ?? "";
  const granularity = granularityFor(period.start, period.end);
  const crossesYear = period.start.slice(0, 4) !== periodEnd.slice(0, 4);

  return (
    <div className="mx-auto max-w-[1024px]">
      {/* Cabecera */}
      <Link href="/stats" className="text-[14px] text-alter-500 transition-colors duration-300 hover:text-alter-600">
        Estadísticas →
      </Link>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="headline text-[36px] sm:text-[48px]">Gastos</h1>
          <p className="mt-1 text-[15px] text-ink-2">
            {period.range === "cycle"
              ? period.source === "apify"
                ? "Ciclo de facturación de Apify"
                : "Mes en curso"
              : rangeLabel}
            : {formatDay(period.start, crossesYear)}
            {periodEnd.slice(0, 10) !== period.start.slice(0, 10) && <> – {formatDay(periodEnd, crossesYear)}</>}
          </p>
        </div>
        <PanelToolbar
          generatedAt={stats.generated_at}
          loading={loading}
          onRefresh={() => void load((t) => fetchAdminStats(t, range, true))}
          onLogout={logout}
        />
      </div>
      {error && <p className="mt-4 text-[14px] text-red-600">{error}</p>}

      {/* Franja de tiempo */}
      <div className="-mx-4 mt-6 overflow-x-auto px-4 sm:mx-0 sm:px-0">
        <Segmented
          label="Franja de tiempo"
          value={range}
          onChange={(r) => {
            setRange(r);
            void load((t) => fetchAdminStats(t, r));
          }}
          options={RANGES}
        />
      </div>

      <div className={`transition-opacity duration-300 ${loading ? "opacity-50" : ""}`}>

      {/* Cifras principales */}
      <div className="mt-8 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Tile
          label="Total gastado"
          value={formatUsd(totals.usd)}
          note={totals.complete ? "Claude + Apify" : "Incompleto: falta algún servicio"}
        />
        <Tile
          label="Claude"
          value={claude.status === "ok" ? formatUsd(claude.usd) : "—"}
          note={
            claude.status !== "ok"
              ? statusText(claude.status)
              : claude.partial
                ? "Solo el último año (y desde 2026)"
                : `${(claude.requests ?? 0).toLocaleString("es-ES")} llamadas · llega con retraso`
          }
        />
        <Tile
          label="Apify"
          value={apify.status === "ok" ? formatUsd(apify.usd) : "—"}
          note={
            apify.status === "ok" && apify.included_usd
              ? `Ciclo actual: ${formatUsd(apify.cycle_usd)} de ${formatUsd(apify.included_usd, 0)} del plan`
              : statusText(apify.status)
          }
          meter={apify.status === "ok" && apify.included_usd ? (apify.cycle_usd ?? 0) / apify.included_usd : undefined}
        />
        <Tile
          label="Coste por búsqueda"
          value={formatUsd(totals.usd_per_search, 3)}
          note={
            totals.searches == null
              ? "Sin datos de búsquedas"
              : `${totals.searches.toLocaleString("es-ES")} búsquedas (estimadas)`
          }
        />
      </div>

      {/* Gasto por día */}
      <Card title={`Gasto por ${granularity === "day" ? "día" : granularity === "week" ? "semana" : "mes"}`} className="mt-3">
        <DailyCostChart
          start={period.start}
          end={period.end}
          now={stats.generated_at}
          claude={claude.status === "ok" ? (claude.daily ?? []) : []}
          apify={apify.status === "ok" ? (apify.daily ?? []) : []}
        />
      </Card>

      {/* Coste por usuario: va por meses naturales, no depende de la franja elegida */}
      <Card title="Coste por usuario al mes" className="mt-3">
        <MonthlyUserCost data={stats.per_user} />
      </Card>

      <div className="mt-3 grid gap-3 lg:grid-cols-2">
        {/* Gasto por web */}
        <Card title="Apify: gasto por web">
          {apify.status !== "ok" ? (
            <Notice block={apify} />
          ) : (apify.by_platform ?? []).length === 0 ? (
            <p className="text-[15px] text-ink-2">No hay búsquedas en esta franja.</p>
          ) : (
            <PlatformTable rows={apify.by_platform ?? []} />
          )}
        </Card>

        <div className="grid content-start gap-3">
          {/* Claude por modelo */}
          <Card title="Claude: gasto por modelo">
            {claude.status !== "ok" ? (
              <Notice block={claude} />
            ) : (claude.by_model ?? []).length === 0 ? (
              <p className="text-[15px] text-ink-2">No hay datos en esta franja (pueden tardar hasta 24 h en llegar).</p>
            ) : (
              <ul className="divide-y divide-line">
                {(claude.by_model ?? []).map((m) => (
                  <li key={m.model} className="flex items-baseline justify-between gap-4 py-2.5 text-[15px]">
                    <span className="font-mono text-[13px] text-ink-2">{m.model}</span>
                    <span className="tabular-nums text-ink">
                      {formatUsd(m.usd, 3)} <span className="text-ink-3">· {m.requests.toLocaleString("es-ES")} llamadas</span>
                    </span>
                  </li>
                ))}
              </ul>
            )}
            {claude.status === "ok" && claude.data_refreshed_at && (
              <p className="mt-3 text-[12px] text-ink-3">
                Datos completos hasta el{" "}
                {new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }).format(
                  new Date(claude.data_refreshed_at),
                )}
                .
              </p>
            )}
          </Card>

        </div>
      </div>

      </div>

      <p className="mt-6 text-[13px] text-ink-3">
        Backend: modelo <span className="font-mono">{backend.model}</span> · IA {backend.ai_enabled ? "activada" : "desactivada"}
        {backend.demo_mode && " · modo demo"}
        {stats.cached && " · datos en caché (5 min)"}
      </p>
    </div>
  );
}

function PlatformTable({ rows }: { rows: NonNullable<AdminStats["apify"]["by_platform"]> }) {
  const max = Math.max(...rows.map((r) => r.usd), 0.0001);
  return (
    <table className="w-full text-[15px]">
      <thead>
        <tr className="text-left text-[12px] text-ink-3">
          <th className="pb-2 font-medium">Web</th>
          <th className="pb-2 pl-3 text-right font-medium">Ejecuciones</th>
          <th className="hidden pb-2 pl-3 text-right font-medium sm:table-cell">Por ejecución</th>
          <th className="pb-2 pl-3 text-right font-medium">Total</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line">
        {rows.map((r) => (
          <tr key={r.key}>
            <td className="py-2.5 pr-3">
              <span className="text-ink">{r.name}</span>
              <span className="mt-1 block h-1 rounded-full bg-alter-500/80" style={{ width: `${(r.usd / max) * 100}%` }} />
            </td>
            <td className="py-2.5 pl-3 text-right tabular-nums text-ink-2">{r.runs}</td>
            <td className="hidden py-2.5 pl-3 text-right tabular-nums text-ink-2 sm:table-cell">{formatUsd(r.usd_per_run, 3)}</td>
            <td className="whitespace-nowrap py-2.5 pl-3 text-right tabular-nums text-ink">{formatUsd(r.usd)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
