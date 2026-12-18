"use client";

import { ChevronDown, Download, Info } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import PanelLogin from "@/components/panel/PanelLogin";
import { Card, Notice, PanelToolbar, Tile } from "@/components/panel/ui";
import { usePanelSession } from "@/components/panel/usePanelSession";
import Segmented from "@/components/Segmented";
import {
  downloadInsightsCsv,
  fetchInsights,
  formatEur,
  formatInt,
  formatPct,
  groupLabel,
  Insights,
  lastMonths,
  Mode,
  MODE_LABELS,
  monthName,
  Threshold,
  THRESHOLDS,
} from "@/lib/stats";

import ProductsTable from "./ProductsTable";

/**
 * Panel privado de estadísticas: uso de Alter y datos de mercado (qué se busca y a qué precio aparece).
 *
 * Cada sección recibe solo su bloque y, si no ha llegado, avisa por su cuenta: el resto sigue funcionando.
 * Aquí se irán añadiendo más secciones independientes (Umami, Search Console, afiliados).
 */
export default function StatsDashboard() {
  // null = el mes en curso, que decide el backend (la fecha no se puede calcular al prerenderizar la página).
  const [month, setMonth] = useState<string | null>(null);
  const [min, setMin] = useState<Threshold>("10");
  const { token, data, error, loading, load, logout } = usePanelSession<Insights>((t) => fetchInsights(t, month, min));
  const [csvError, setCsvError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);

  if (!token || !data) {
    return (
      <PanelLogin
        loading={loading}
        error={error}
        onSubmit={(password) => void load((t) => fetchInsights(t, month, min), password)}
      />
    );
  }

  async function downloadCsv() {
    if (!token || !data) return;
    setDownloading(true);
    setCsvError(null);
    try {
      await downloadInsightsCsv(token, data.month, min);
    } catch (err) {
      setCsvError((err as Error).message);
    } finally {
      setDownloading(false);
    }
  }

  return (
    <div className="mx-auto max-w-[1024px]">
      {/* Cabecera */}
      <Link href="/admin" className="text-[14px] text-alter-500 transition-colors duration-300 hover:text-alter-600">
        ← Gastos
      </Link>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="headline text-[36px] sm:text-[48px]">Estadísticas</h1>
          <p className="mt-1 text-[15px] text-ink-2">Búsquedas de {monthName(data.month)}</p>
        </div>
        <PanelToolbar
          generatedAt={data.generated_at}
          loading={loading}
          onRefresh={() => void load((t) => fetchInsights(t, month, min, true))}
          onLogout={logout}
        />
      </div>
      {error && <p className="mt-4 text-[14px] text-red-600">{error}</p>}

      {/* Mes, umbral y CSV */}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <div className="relative">
          <label htmlFor="stats-month" className="sr-only">
            Mes
          </label>
          <select
            id="stats-month"
            value={month ?? data.month}
            onChange={(e) => {
              setMonth(e.target.value);
              void load((t) => fetchInsights(t, e.target.value, min));
            }}
            className="appearance-none rounded-full bg-white py-2 pl-4 pr-9 text-[14px] text-ink shadow-[0_1px_8px_rgba(0,0,0,0.05)] outline-none ring-alter-500/40 focus-visible:ring-2"
          >
            {lastMonths(new Date(data.generated_at)).map((m) => (
              <option key={m} value={m}>
                {capitalize(monthName(m))}
              </option>
            ))}
          </select>
          <ChevronDown className="pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 text-ink-3" />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[13px] text-ink-3">Mínimo de búsquedas</span>
          <Segmented
            label="Mínimo de búsquedas"
            value={min}
            onChange={(m) => {
              setMin(m);
              void load((t) => fetchInsights(t, month, m));
            }}
            options={THRESHOLDS}
          />
        </div>
        <button
          type="button"
          onClick={() => void downloadCsv()}
          disabled={downloading}
          className="inline-flex items-center gap-1.5 rounded-full bg-white px-4 py-2 text-[14px] text-ink shadow-[0_1px_8px_rgba(0,0,0,0.05)] hover:text-alter-500 disabled:opacity-60 sm:ml-auto"
        >
          <Download className="size-4" strokeWidth={1.8} />
          {downloading ? "Descargando…" : "Descargar CSV"}
        </button>
      </div>
      {csvError && <p className="mt-3 text-[14px] text-red-600">No se pudo descargar el CSV: {csvError}</p>}

      <EnvironmentNotes data={data} />

      <div className={`transition-opacity duration-300 ${loading ? "opacity-50" : ""}`}>
        <SearchesSection data={data} />
        <ProductsSection data={data} />
        <div className="mt-3 grid grid-cols-[minmax(0,1fr)] items-start gap-3 lg:grid-cols-2">
          <GroupsSection data={data} />
          <PlatformsSection data={data} />
        </div>
        <div className="mt-3 grid grid-cols-[minmax(0,1fr)] items-start gap-3 lg:grid-cols-2">
          <CategoriesSection data={data} />
          <BrandsSection data={data} />
        </div>
      </div>

      <p className="mt-6 text-[13px] text-ink-3">
        Solo se muestran productos, categorías y marcas buscados al menos {data.min} veces en el mes. Los precios son
        los de los anuncios del mismo producto (o muy parecidos, si no hay) que encontró Alter; la mediana es
        aproximada. Las búsquedas con precio máximo no aportan precios: solo traen los anuncios más baratos.
        {data.cached && " Datos en caché (5 min)."}
      </p>
    </div>
  );
}

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Avisos sobre el backend que responde (preproducción o sin Apify). */
function EnvironmentNotes({ data }: { data: Insights }) {
  const notes = [
    !data.stats_enabled &&
      "Este backend no apunta búsquedas (ALTER_STATS_ENABLED=0): ves las estadísticas que guarda producción.",
    data.storage === "memory" && "Sin APIFY_TOKEN en el backend: solo se ven las búsquedas contadas desde que arrancó.",
  ].filter(Boolean);
  if (notes.length === 0) return null;
  return (
    <div className="mt-4 grid gap-1">
      {notes.map((note) => (
        <p key={String(note)} className="flex gap-2 text-[13px] text-ink-2">
          <Info className="mt-0.5 size-4 shrink-0 text-ink-3" strokeWidth={1.8} />
          {note}
        </p>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Secciones: cada una con su bloque del informe
// ---------------------------------------------------------------------------

function SearchesSection({ data }: { data: Insights }) {
  const totals = data.totals;
  if (totals.status !== "ok") {
    return (
      <Card title="Búsquedas" className="mt-8">
        <Notice block={totals} />
      </Card>
    );
  }
  const searches = totals.searches ?? 0;
  const previous = monthName(data.previous_month, false);
  let change: React.ReactNode;
  if (totals.previous_searches == null) change = "No se pudo leer el mes anterior";
  else if (totals.change_pct == null) change = `Sin búsquedas en ${previous}`;
  else
    change = (
      <span className={totals.change_pct > 0 ? "text-emerald-700" : undefined}>
        {totals.change_pct > 0 ? "+" : ""}
        {formatPct(totals.change_pct)} frente a {previous}
      </span>
    );

  return (
    <div className="mt-8 grid grid-cols-2 gap-3 lg:grid-cols-4">
      <Tile
        label="Búsquedas del mes"
        value={formatInt(searches)}
        note={
          <>
            {change}
            {totals.partial && totals.since && (
              <span className="block text-ink-3">
                Contando desde el{" "}
                {new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short", timeZone: "UTC" }).format(
                  new Date(totals.since),
                )}
              </span>
            )}
          </>
        }
      />
      <Tile
        label="Con resultados"
        value={formatPct(totals.with_results_pct)}
        note={`${formatInt(totals.with_results)} de ${formatInt(searches)} búsquedas`}
      />
      <Tile label="Por modo" className="col-span-2">
        <ModeSplit byMode={totals.by_mode} total={searches} />
      </Tile>
    </div>
  );
}

const MODE_COLORS: Record<Mode, string> = { url: "bg-alter-500", text: "bg-alter-300", image: "bg-alter-100" };

function ModeSplit({ byMode, total }: { byMode?: Record<Mode, number>; total: number }) {
  const modes = (Object.keys(MODE_LABELS) as Mode[]).map((m) => ({ mode: m, n: byMode?.[m] ?? 0 }));
  return (
    <>
      <div className="mt-4 flex h-2 overflow-hidden rounded-full bg-paper" role="presentation">
        {total > 0 &&
          modes.map(({ mode, n }) => (
            <div key={mode} className={MODE_COLORS[mode]} style={{ width: `${(n / total) * 100}%` }} />
          ))}
      </div>
      <ul className="mt-4 grid grid-cols-3 gap-2">
        {modes.map(({ mode, n }) => (
          <li key={mode}>
            <span className="flex items-center gap-1.5 text-[13px] text-ink-2">
              <span className={`size-2 rounded-full ${MODE_COLORS[mode]}`} aria-hidden="true" />
              {MODE_LABELS[mode]}
            </span>
            <span className="mt-1 block text-[22px] font-semibold tabular-nums text-ink">{formatInt(n)}</span>
            <span className="block text-[13px] tabular-nums text-ink-3">
              {formatPct(total ? (n / total) * 100 : null)}
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}

function ProductsSection({ data }: { data: Insights }) {
  const block = data.products;
  const rows = block.rows ?? [];
  return (
    <Card
      title="Productos más buscados"
      className="mt-3"
      aside={
        block.status === "ok" && (block.total ?? 0) > rows.length ? (
          <span className="text-[13px] text-ink-3">
            {rows.length} de {block.total}
          </span>
        ) : undefined
      }
    >
      {block.status !== "ok" ? (
        <Notice block={block} />
      ) : rows.length === 0 ? (
        <p className="text-[15px] text-ink-2">Ningún producto llega a {data.min} búsquedas este mes.</p>
      ) : (
        <ProductsTable rows={rows} />
      )}
      {block.status === "ok" && (block.below_threshold ?? 0) > 0 && (
        <p className="mt-3 text-[12px] text-ink-3">
          {formatInt(block.below_threshold)} productos no llegan a {data.min} búsquedas y no se muestran.
        </p>
      )}
    </Card>
  );
}

function GroupsSection({ data }: { data: Insights }) {
  const totals = data.totals;
  const rows = totals.by_group ?? [];
  return (
    <Card title="Por grupo">
      {totals.status !== "ok" ? (
        <Notice block={totals} />
      ) : rows.length === 0 ? (
        <p className="text-[15px] text-ink-2">No hay búsquedas este mes.</p>
      ) : (
        <BarList
          rows={rows.map((g) => ({
            key: g.group,
            label: groupLabel(g.group),
            value: g.searches,
            detail: formatPct(g.pct),
          }))}
        />
      )}
    </Card>
  );
}

function PlatformsSection({ data }: { data: Insights }) {
  const block = data.platforms;
  const rows = block.rows ?? [];
  return (
    <Card title="Por web">
      {block.status !== "ok" ? (
        <Notice block={block} />
      ) : rows.length === 0 ? (
        <p className="text-[15px] text-ink-2">No hay búsquedas este mes.</p>
      ) : (
        <div className="-mx-5 overflow-x-auto px-5 sm:-mx-6 sm:px-6">
          <table className="w-full text-[15px]">
            <thead>
              <tr className="text-left text-[12px] text-ink-3">
                <th className="pb-2 font-medium">Web</th>
                <th className="pb-2 pl-3 text-right font-medium">Búsquedas</th>
                <th className="pb-2 pl-3 text-right font-medium">Con resultados</th>
                <th className="pb-2 pl-3 text-right font-medium">Anuncios</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((r) => (
                <tr key={r.key}>
                  <td className="py-2.5 pr-3 text-ink">{r.name}</td>
                  <td className="py-2.5 pl-3 text-right tabular-nums text-ink-2">{formatInt(r.searches)}</td>
                  <td className="py-2.5 pl-3 text-right tabular-nums text-ink-2">{formatPct(r.with_results_pct)}</td>
                  <td className="py-2.5 pl-3 text-right tabular-nums text-ink" title="Anuncios medios por búsqueda">
                    {r.avg_listings == null ? "—" : r.avg_listings.toLocaleString("es-ES")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

function CategoriesSection({ data }: { data: Insights }) {
  const block = data.categories;
  const rows = block.rows ?? [];
  return (
    <Card title="Categorías más buscadas">
      {block.status !== "ok" ? (
        <Notice block={block} />
      ) : rows.length === 0 ? (
        <p className="text-[15px] text-ink-2">Ninguna categoría llega a {data.min} búsquedas este mes.</p>
      ) : (
        <BarList
          rows={rows.map((c) => ({
            key: c.key,
            label: c.category,
            sublabel: groupLabel(c.group),
            value: c.searches,
            detail: c.median_price == null ? undefined : `mediana ${formatEur(c.median_price)}`,
          }))}
        />
      )}
    </Card>
  );
}

function BrandsSection({ data }: { data: Insights }) {
  const block = data.brands;
  const rows = block.rows ?? [];
  return (
    <Card title="Marcas más buscadas">
      {block.status !== "ok" ? (
        <Notice block={block} />
      ) : rows.length === 0 ? (
        <p className="text-[15px] text-ink-2">Ninguna marca llega a {data.min} búsquedas este mes.</p>
      ) : (
        <BarList
          rows={rows.map((b) => ({
            key: b.brand,
            label: b.brand,
            value: b.searches,
            detail: `${b.products} ${b.products === 1 ? "producto" : "productos"}`,
          }))}
        />
      )}
    </Card>
  );
}

/** Lista con barra proporcional a las búsquedas (como el gasto por web de /admin). */
function BarList({
  rows,
}: {
  rows: { key: string; label: string; sublabel?: string; value: number; detail?: string }[];
}) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (
    <ul className="divide-y divide-line">
      {rows.map((r) => (
        <li key={r.key} className="py-2.5">
          <div className="flex items-baseline justify-between gap-4 text-[15px]">
            <span className="min-w-0 truncate text-ink">
              {r.label}
              {r.sublabel && <span className="text-[12px] text-ink-3"> · {r.sublabel}</span>}
            </span>
            <span className="shrink-0 tabular-nums text-ink">
              {formatInt(r.value)}
              {r.detail && <span className="text-ink-3"> · {r.detail}</span>}
            </span>
          </div>
          <span
            className="mt-1 block h-1 rounded-full bg-alter-500/80"
            style={{ width: `${(r.value / max) * 100}%` }}
          />
        </li>
      ))}
    </ul>
  );
}
