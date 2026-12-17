"use client";

import { ChevronDown, ChevronUp } from "lucide-react";
import { useMemo, useState } from "react";

import { formatEur, formatInt, formatPct, groupLabel, ProductRow } from "@/lib/stats";

type SortKey =
  | "product"
  | "searches"
  | "with_results_pct"
  | "avg_price"
  | "median_price"
  | "min_price"
  | "avg_new_price";

const COLUMNS: { key: SortKey; label: string; className?: string }[] = [
  { key: "product", label: "Producto" },
  { key: "searches", label: "Búsquedas" },
  { key: "with_results_pct", label: "Con resultados", className: "hidden md:table-cell" },
  { key: "avg_price", label: "Precio medio" },
  { key: "median_price", label: "Mediana" },
  { key: "min_price", label: "Rango", className: "hidden sm:table-cell" },
  { key: "avg_new_price", label: "Nuevo", className: "hidden md:table-cell" },
];

export function productName(row: ProductRow): string {
  return [row.brand, row.model].filter(Boolean).join(" ") || row.category || row.key;
}

/** Productos más buscados del mes, ordenables por cualquier columna. */
export default function ProductsTable({ rows }: { rows: ProductRow[] }) {
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({ key: "searches", desc: true });

  const sorted = useMemo(() => {
    const value = (r: ProductRow) => (sort.key === "product" ? productName(r) : r[sort.key]);
    return [...rows].sort((a, b) => {
      const va = value(a);
      const vb = value(b);
      // Los huecos (sin precio) siempre al final.
      if (va == null || vb == null) return va == null ? (vb == null ? 0 : 1) : -1;
      const cmp = typeof va === "string" ? va.localeCompare(String(vb), "es") : va - (vb as number);
      return sort.desc ? -cmp : cmp;
    });
  }, [rows, sort]);

  return (
    <div className="-mx-5 overflow-x-auto px-5 sm:-mx-6 sm:px-6">
      <table className="w-full text-[15px]">
        <thead>
          <tr className="text-left text-[12px] text-ink-3">
            {COLUMNS.map((c, i) => {
              const active = sort.key === c.key;
              const Icon = active && !sort.desc ? ChevronUp : ChevronDown;
              return (
                <th
                  key={c.key}
                  aria-sort={active ? (sort.desc ? "descending" : "ascending") : "none"}
                  className={`pb-2 font-medium ${i === 0 ? "" : "pl-3 text-right"} ${c.className ?? ""}`}
                >
                  <button
                    type="button"
                    onClick={() =>
                      setSort((s) => ({ key: c.key, desc: s.key === c.key ? !s.desc : c.key !== "product" }))
                    }
                    className={`inline-flex items-center gap-0.5 whitespace-nowrap transition-colors hover:text-ink ${
                      active ? "text-ink" : ""
                    }`}
                  >
                    {c.label}
                    <Icon
                      className={`size-3.5 ${active ? "opacity-100" : "opacity-0"}`}
                      strokeWidth={2}
                      aria-hidden="true"
                    />
                  </button>
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {sorted.map((r) => (
            <tr key={r.key}>
              <td className="min-w-[170px] py-2.5 pr-3">
                <span className="block text-ink">{productName(r)}</span>
                <span className="block text-[12px] text-ink-3">
                  {r.category ?? "—"} · {groupLabel(r.group)}
                </span>
              </td>
              <td className="py-2.5 pl-3 text-right tabular-nums text-ink">{formatInt(r.searches)}</td>
              <td className="hidden py-2.5 pl-3 text-right tabular-nums text-ink-2 md:table-cell">
                {formatPct(r.with_results_pct)}
              </td>
              <td className="whitespace-nowrap py-2.5 pl-3 text-right tabular-nums text-ink">
                {formatEur(r.avg_price)}
              </td>
              <td className="whitespace-nowrap py-2.5 pl-3 text-right tabular-nums text-ink-2">
                {formatEur(r.median_price)}
              </td>
              <td className="hidden whitespace-nowrap py-2.5 pl-3 text-right tabular-nums text-ink-2 sm:table-cell">
                {r.min_price == null ? "—" : `${formatEur(r.min_price)} – ${formatEur(r.max_price)}`}
              </td>
              <td className="hidden whitespace-nowrap py-2.5 pl-3 text-right tabular-nums text-ink-2 md:table-cell">
                {formatEur(r.avg_new_price)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
