"""Panel privado de estadísticas (/stats): uso de Alter y datos de mercado de segunda mano.

Hermano del panel de gastos (admin.py), con la misma contraseña y la misma caché, pero aparte: /admin es para
lo que cuesta Alter y /stats para cómo se usa y qué se busca.

De momento lee las estadísticas anónimas de búsquedas (insights.py). Cada bloque del informe (totales,
plataformas, productos, categorías, marcas) se calcula por separado: si uno falla, el resto sigue funcionando.
Más adelante se añadirán aquí otros bloques independientes (Umami, Search Console, afiliados).

Anonimato: solo se muestran productos, categorías y marcas buscados al menos `min` veces en el mes (10 por
defecto y nunca menos de 5).
"""

from __future__ import annotations

import csv
import io
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Callable

from . import insights
from .admin import cached
from .config import settings
from .platforms import load_platforms

log = logging.getLogger("alter.stats")

MIN_ANONYMITY = 5  # nunca se muestra nada buscado menos veces
DEFAULT_MIN = 10
TOP_PRODUCTS = 100
TOP_GROUPS = 50  # categorías y marcas


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def current_month(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).strftime("%Y-%m")


def previous_month(month: str) -> str:
    first = datetime.strptime(f"{month}-01", "%Y-%m-%d")
    return (first - timedelta(days=1)).strftime("%Y-%m")


def effective_min(min_searches: int | None) -> int:
    return max(MIN_ANONYMITY, min_searches if min_searches is not None else DEFAULT_MIN)


def _pct(part: int, total: int) -> float | None:
    return round(part / total * 100, 1) if total else None


def _avg(total: float, n: int) -> float | None:
    return round(total / n, 2) if n else None


def estimate_median(prices: dict) -> float | None:
    """Mediana aproximada a partir de los tramos: interpola dentro del tramo donde cae la mitad de los precios
    (ajustando sus extremos al mínimo y al máximo reales)."""
    n = prices.get("n", 0)
    buckets = prices.get("buckets", {})
    if not n:
        return None
    half, seen = n / 2, 0
    for i, label in enumerate(insights.BUCKETS):
        count = buckets.get(label, 0)
        if count and seen + count >= half:
            low = insights.BUCKET_EDGES[i]
            high = insights.BUCKET_EDGES[i + 1] if i + 1 < len(insights.BUCKET_EDGES) else None
            if prices.get("min") is not None:
                low = max(low, prices["min"])
            if prices.get("max") is not None:
                high = prices["max"] if high is None else min(high, prices["max"])
            high = max(low, high if high is not None else low)
            return round(low + (half - seen) / count * (high - low), 2)
        seen += count
    return None


def _price_summary(product: dict) -> dict:
    prices = product.get("prices") or {}
    new_price = product.get("new_price") or {}
    return {
        "price_samples": prices.get("n", 0),
        "avg_price": _avg(prices.get("sum", 0.0), prices.get("n", 0)),
        "median_price": estimate_median(prices),
        "min_price": prices.get("min"),
        "max_price": prices.get("max"),
        "avg_new_price": _avg(new_price.get("sum", 0.0), new_price.get("n", 0)),
    }


def _part(value: str) -> str | None:
    return None if value == "-" else value


# ---------------------------------------------------------------------------
# Bloques del informe
# ---------------------------------------------------------------------------

def _totals(month: str, current: dict, previous: dict, min_searches: int) -> dict:
    searches = current.get("searches", 0)
    with_results = sum(p.get("with_results", 0) for p in current.get("products", {}).values())
    by_group = current.get("by_group", {})
    since = current.get("since")
    previous_searches = None if previous.get("read_error") else previous.get("searches", 0)
    return {
        "searches": searches,
        "with_results": with_results,
        "with_results_pct": _pct(with_results, searches),
        "by_mode": {mode: current.get("by_mode", {}).get(mode, 0) for mode in insights.MODES},
        "by_group": sorted(
            ({"group": g, "searches": n, "pct": _pct(n, searches)} for g, n in by_group.items()),
            key=lambda x: (-x["searches"], x["group"]),
        ),
        "previous_searches": previous_searches,
        "change_pct": (
            round((searches - previous_searches) / previous_searches * 100, 1) if previous_searches else None
        ),
        "since": since,
        # El recuento empezó a mitad de mes: la comparación con el mes anterior no es justa.
        "partial": bool(since) and since[:10] > f"{month}-01",
    }


def _platforms(month: str, current: dict, previous: dict, min_searches: int) -> dict:
    names = {key: p.name for key, p in load_platforms().items()}
    rows = [
        {
            "key": key,
            "name": names.get(key, key),
            "searches": c.get("searches", 0),
            "with_results_pct": _pct(c.get("with_results", 0), c.get("searches", 0)),
            "avg_listings": round(c.get("listings", 0) / c["searches"], 1) if c.get("searches") else None,
        }
        for key, c in current.get("by_platform", {}).items()
    ]
    return {"rows": sorted(rows, key=lambda r: (-r["searches"], r["key"]))}


def _products(month: str, current: dict, previous: dict, min_searches: int) -> dict:
    rows, below = [], 0
    for key, product in current.get("products", {}).items():
        if insights.is_others(key):
            continue
        if product.get("searches", 0) < min_searches:
            below += 1
            continue
        group, category, brand, model = (key.split("|") + ["-"] * 4)[:4]
        rows.append(
            {
                "key": key,
                "group": group,
                "category": _part(category),
                "brand": _part(brand),
                "model": _part(model),
                "searches": product.get("searches", 0),
                "with_results_pct": _pct(product.get("with_results", 0), product.get("searches", 0)),
                **_price_summary(product),
            }
        )
    rows.sort(key=lambda r: (-r["searches"], r["key"]))
    return {"rows": rows[:TOP_PRODUCTS], "total": len(rows), "below_threshold": below}


def _aggregate(current: dict, key_of: Callable[[list[str]], str | None]) -> dict[str, dict]:
    """Suma los productos que comparten clave (categoría o marca), incluidos los que no llegan al umbral."""
    groups: dict[str, dict] = defaultdict(lambda: {**insights.empty_product(), "products": 0})
    for key, product in current.get("products", {}).items():
        if insights.is_others(key):
            continue
        group_key = key_of(key.split("|"))
        if group_key:
            insights.merge_product(groups[group_key], product)
            groups[group_key]["products"] += 1
    return groups


def _categories(month: str, current: dict, previous: dict, min_searches: int) -> dict:
    groups = _aggregate(current, lambda parts: f"{parts[0]}|{parts[1]}" if parts[1] != "-" else None)
    rows = [
        {
            "key": key,
            "group": key.split("|")[0],
            "category": key.split("|")[1],
            "searches": g["searches"],
            "products": g["products"],
            "with_results_pct": _pct(g["with_results"], g["searches"]),
            **_price_summary(g),
        }
        for key, g in groups.items()
        if g["searches"] >= min_searches
    ]
    rows.sort(key=lambda r: (-r["searches"], r["key"]))
    return {"rows": rows[:TOP_GROUPS]}


def _brands(month: str, current: dict, previous: dict, min_searches: int) -> dict:
    # Sin precio: la media de toda una marca (un móvil y unos auriculares) no dice nada.
    groups = _aggregate(current, lambda parts: parts[2] if parts[2] != "-" else None)
    rows = [
        {
            "brand": brand,
            "searches": g["searches"],
            "products": g["products"],
            "with_results_pct": _pct(g["with_results"], g["searches"]),
        }
        for brand, g in groups.items()
        if g["searches"] >= min_searches
    ]
    rows.sort(key=lambda r: (-r["searches"], r["brand"]))
    return {"rows": rows[:TOP_GROUPS]}


BLOCKS = {
    "totals": _totals,
    "platforms": _platforms,
    "products": _products,
    "categories": _categories,
    "brands": _brands,
}


def build_report(month: str, current: dict, previous: dict, min_searches: int, now: datetime | None = None) -> dict:
    min_searches = effective_min(min_searches)
    report: dict = {
        "generated_at": _iso(now or datetime.now(timezone.utc)),
        "month": month,
        "previous_month": previous_month(month),
        "min": min_searches,
        # "memory" sin APIFY_TOKEN: solo lo contado desde el último arranque del backend.
        "storage": "apify" if settings.apify_token else "memory",
        # False en preproducción (ALTER_STATS_ENABLED=0): el panel muestra los datos de producción.
        "stats_enabled": settings.stats_enabled,
    }
    for name, build in BLOCKS.items():
        if current.get("read_error"):
            report[name] = {"status": "error", "message": current["read_error"]}
            continue
        try:
            report[name] = {"status": "ok", **build(month, current, previous, min_searches)}
        except Exception as exc:  # noqa: BLE001 - un bloque roto no debe tumbar el panel
            log.warning("Panel de estadísticas: fallo calculando %s: %s", name, exc)
            report[name] = {"status": "error", "message": "No se pudieron calcular estos datos."}
    return report


async def build_insights(month: str, min_searches: int) -> dict:
    prev = previous_month(month)
    records = await insights.monthly([month, prev])
    return build_report(month, records[month], records[prev], min_searches)


async def get_insights(month: str, min_searches: int, refresh: bool = False) -> dict:
    min_searches = effective_min(min_searches)
    data, from_cache = await cached(
        f"insights:{month}:{min_searches}", refresh, lambda: build_insights(month, min_searches)
    )
    return {**data, "cached": from_cache}


# ---------------------------------------------------------------------------
# CSV para informes
# ---------------------------------------------------------------------------

CSV_COLUMNS = [
    "seccion", "clave", "grupo", "categoria", "marca", "modelo", "busquedas", "productos", "pct_con_resultados",
    "anuncios_medios", "precio_medio", "precio_mediana", "precio_min", "precio_max", "precio_nuevo_medio",
    "precios_contados",
]


def to_csv(report: dict) -> str:
    """Todo el informe en una sola tabla: la columna «seccion» dice de qué bloque es cada fila."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=CSV_COLUMNS, restval="", extrasaction="ignore", lineterminator="\n")
    writer.writeheader()

    def prices(r: dict) -> dict:
        return {
            "precio_medio": r.get("avg_price"),
            "precio_mediana": r.get("median_price"),
            "precio_min": r.get("min_price"),
            "precio_max": r.get("max_price"),
            "precio_nuevo_medio": r.get("avg_new_price"),
            "precios_contados": r.get("price_samples"),
        }

    for name in BLOCKS:
        block = report.get(name, {})
        if block.get("status") != "ok":
            writer.writerow({"seccion": "error", "clave": name, "grupo": block.get("message", "")})
    totals = report.get("totals", {})
    if totals.get("status") == "ok":
        writer.writerow(
            {
                "seccion": "total",
                "clave": report["month"],
                "busquedas": totals["searches"],
                "pct_con_resultados": totals["with_results_pct"],
            }
        )
        for mode, n in totals["by_mode"].items():
            writer.writerow({"seccion": "modo", "clave": mode, "busquedas": n})
        for g in totals["by_group"]:
            writer.writerow({"seccion": "grupo", "clave": g["group"], "grupo": g["group"], "busquedas": g["searches"]})
    for r in report.get("platforms", {}).get("rows", []):
        writer.writerow(
            {
                "seccion": "plataforma",
                "clave": r["key"],
                "busquedas": r["searches"],
                "pct_con_resultados": r["with_results_pct"],
                "anuncios_medios": r["avg_listings"],
            }
        )
    for r in report.get("products", {}).get("rows", []):
        writer.writerow(
            {
                "seccion": "producto",
                "clave": r["key"],
                "grupo": r["group"],
                "categoria": r["category"],
                "marca": r["brand"],
                "modelo": r["model"],
                "busquedas": r["searches"],
                "pct_con_resultados": r["with_results_pct"],
                **prices(r),
            }
        )
    for r in report.get("categories", {}).get("rows", []):
        writer.writerow(
            {
                "seccion": "categoria",
                "clave": r["key"],
                "grupo": r["group"],
                "categoria": r["category"],
                "busquedas": r["searches"],
                "productos": r["products"],
                "pct_con_resultados": r["with_results_pct"],
                **prices(r),
            }
        )
    for r in report.get("brands", {}).get("rows", []):
        writer.writerow(
            {
                "seccion": "marca",
                "clave": r["brand"],
                "marca": r["brand"],
                "busquedas": r["searches"],
                "productos": r["products"],
                "pct_con_resultados": r["with_results_pct"],
            }
        )
    return out.getvalue()
