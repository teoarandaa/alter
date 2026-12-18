"""Estadísticas anónimas de lo que se busca en Alter y a qué precios aparece (para el panel /stats).

Privacidad: solo se guardan contadores sumados por mes, a partir de lo que identifica Claude (grupo, categoría,
marca y modelo del producto) y de los precios de los anuncios encontrados (salvo si el usuario ha puesto un precio
máximo: entonces solo aparecen los baratos y no dicen cuánto vale el producto). Nunca se guarda la IP, el hash del
usuario, el texto que escribe, el enlace que pega, sus fotos ni las URLs de los anuncios. Todo pasa en el
servidor: ni cookies ni nada en el navegador.

No se cuentan las búsquedas hechas en local, en modo demo, sin IA (los perfiles heurísticos se hacen con las
palabras del usuario) ni con ALTER_STATS_ENABLED=0 (preproducción, que comparte el almacén con producción).

Persistencia: igual que usage.py. Se acumula en memoria y se vuelca cada pocos minutos y al apagar a un almacén
clave-valor de Apify («alter-insights»), un registro por mes («month-AAAA-MM»). Sin token de Apify, todo vive solo
en memoria. Para que el registro no se acerque al límite de tamaño de Apify, se guardan como mucho 5.000
productos por mes: los menos buscados se juntan en una clave «otros» de su grupo.

Formato del registro de un mes:

    {
      "since": "2026-12-18T10:00:00+00:00",          # primera búsqueda contada ese mes
      "searches": 1234,
      "by_mode": {"url": 400, "text": 700, "image": 134},
      "by_group": {"electronica": 600, "moda": 300},
      "by_platform": {"wallapop": {"searches": 1200, "with_results": 1100, "listings": 9800}},
      "products": {
        "electronica|moviles|apple|iphone 13": {
          "searches": 52, "with_results": 50,
          "new_price": {"n": 30, "sum": 21000.0},
          "prices": {"n": 410, "sum": 168000.0, "min": 120.0, "max": 690.0, "buckets": {"0-25": 0, ...}}
        },
        "moda|otros": {...}                          # productos poco buscados fusionados
      }
    }
"""

from __future__ import annotations

import asyncio
import copy
import json
import logging
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from typing import Literal

import httpx
from fastapi import Request

from .config import settings
from .schemas import Listing, ProductProfile, SearchResponse
from .usage import is_local_request

log = logging.getLogger("alter.insights")

APIFY_API = "https://api.apify.com/v2"
STORE_NAME = "alter-insights"
FLUSH_EVERY_S = 120
MAX_PRODUCTS = 5000  # productos distintos por mes como mucho
MAX_PART = 60  # caracteres de cada parte de la clave de producto
MIN_SIMILARITY = 70  # anuncios «similar» cuyo precio cuenta cuando no hay ninguno exacto
MAX_PRICE = 1_000_000
OTHERS = "otros"

Mode = Literal["url", "text", "image"]
MODES: tuple[Mode, ...] = ("url", "text", "image")

# Tramos fijos de precio (euros): permiten estimar la mediana sin guardar cada precio.
BUCKET_EDGES = [0, 25, 50, 100, 200, 400, 800, 1600, 3200, 6400, 12800]
BUCKETS = [f"{a}-{b}" for a, b in zip(BUCKET_EDGES, BUCKET_EDGES[1:])] + [f"{BUCKET_EDGES[-1]}+"]

_pending: dict[str, dict] = {}  # mes -> lo aún no guardado (mismo formato que el registro)
_flushing: dict[str, dict] = {}  # mes -> lo que se está guardando en este momento
_saved: dict[str, dict] = {}  # mes -> último registro leído/escrito
_store_id: str | None = None
_lock = asyncio.Lock()


def _month(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).strftime("%Y-%m")


# ---------------------------------------------------------------------------
# Clave de producto
# ---------------------------------------------------------------------------

_KEEP = {"ñ", "ç"}  # letras, no acentos: se conservan


def normalize(value: str | None) -> str:
    """Minúsculas, sin acentos, sin espacios repetidos ni «|» (separa las partes de la clave), hasta 60 caracteres."""
    if not value:
        return ""
    text = unicodedata.normalize("NFC", str(value).replace("|", " ").lower())
    text = "".join(
        c if c in _KEEP else "".join(d for d in unicodedata.normalize("NFD", c) if not unicodedata.combining(d))
        for c in text
    )
    return " ".join(text.split())[:MAX_PART].strip()


def product_key(profile: ProductProfile) -> str:
    """«grupo|categoría|marca|modelo». Sin marca ni modelo, el nombre que da Claude hace de modelo."""
    brand, model = normalize(profile.brand), normalize(profile.model)
    if not brand and not model:
        model = normalize(profile.name)
    return "|".join(
        [normalize(profile.category_group) or "general", normalize(profile.category) or "-", brand or "-", model or "-"]
    )


def others_key(group: str) -> str:
    return f"{group}|{OTHERS}"


def is_others(key: str) -> bool:
    """Las claves «otros» solo tienen dos partes (grupo|otros): no chocan con ningún producto real."""
    return key.count("|") == 1


# ---------------------------------------------------------------------------
# Registros: crear y sumar
# ---------------------------------------------------------------------------

def empty_prices() -> dict:
    return {"n": 0, "sum": 0.0, "min": None, "max": None, "buckets": {b: 0 for b in BUCKETS}}


def empty_product() -> dict:
    return {"searches": 0, "with_results": 0, "new_price": {"n": 0, "sum": 0.0}, "prices": empty_prices()}


def empty_record() -> dict:
    return {"since": None, "searches": 0, "by_mode": {}, "by_group": {}, "by_platform": {}, "products": {}}


def _add_counts(target: dict, source: dict) -> None:
    for key, value in source.items():
        target[key] = target.get(key, 0) + value


def merge_prices(target: dict, source: dict) -> dict:
    target["n"] = target.get("n", 0) + source.get("n", 0)
    target["sum"] = round(target.get("sum", 0.0) + source.get("sum", 0.0), 2)
    for key, pick in (("min", min), ("max", max)):
        values = [v for v in (target.get(key), source.get(key)) if v is not None]
        target[key] = pick(values) if values else None
    _add_counts(target.setdefault("buckets", {}), source.get("buckets", {}))
    return target


def merge_product(target: dict, source: dict) -> dict:
    target["searches"] = target.get("searches", 0) + source.get("searches", 0)
    target["with_results"] = target.get("with_results", 0) + source.get("with_results", 0)
    new_price, other = target.setdefault("new_price", {"n": 0, "sum": 0.0}), source.get("new_price", {})
    new_price["n"] = new_price.get("n", 0) + other.get("n", 0)
    new_price["sum"] = round(new_price.get("sum", 0.0) + other.get("sum", 0.0), 2)
    merge_prices(target.setdefault("prices", empty_prices()), source.get("prices", {}))
    return target


def merge(target: dict, source: dict) -> dict:
    """Suma el registro source al registro target (lo modifica) y lo devuelve."""
    target["since"] = min(filter(None, (target.get("since"), source.get("since"))), default=None)
    target["searches"] = target.get("searches", 0) + source.get("searches", 0)
    for key in ("by_mode", "by_group"):
        _add_counts(target.setdefault(key, {}), source.get(key, {}))
    platforms = target.setdefault("by_platform", {})
    for key, counts in source.get("by_platform", {}).items():
        _add_counts(platforms.setdefault(key, {}), counts)
    products = target.setdefault("products", {})
    for key, stats in source.get("products", {}).items():
        merge_product(products.setdefault(key, empty_product()), stats)
    return target


def cap_products(record: dict, limit: int | None = None) -> dict:
    """Si hay más de MAX_PRODUCTS productos, los menos buscados se fusionan en «otros» de su grupo."""
    limit = MAX_PRODUCTS if limit is None else limit
    products = record.get("products", {})
    if len(products) <= limit:
        return record
    groups = {key.split("|")[0] for key in products}
    real = [key for key in products if not is_others(key)]
    # Se deja sitio para una clave «otros» por grupo.
    room = max(0, limit - len(groups))
    keep = set(sorted(real, key=lambda k: (-products[k].get("searches", 0), k))[:room])
    for key in real:
        if key not in keep:
            merge_product(products.setdefault(others_key(key.split("|")[0]), empty_product()), products.pop(key))
    return record


# ---------------------------------------------------------------------------
# Apuntar una búsqueda
# ---------------------------------------------------------------------------

def _valid_price(value: float | None) -> bool:
    return value is not None and 0 < value <= MAX_PRICE


def bucket(price: float) -> str:
    for label, upper in zip(BUCKETS, BUCKET_EDGES[1:]):
        if price < upper:
            return label
    return BUCKETS[-1]


def market_prices(listings: list[Listing]) -> list[float]:
    """Precios que dicen cuánto vale el producto de segunda mano: los anuncios del mismo producto o, si no hay
    ninguno, los muy parecidos."""
    exact = [i.price_eur for i in listings if i.match_type == "exact" and _valid_price(i.price_eur)]
    if exact:
        return exact
    return [
        i.price_eur
        for i in listings
        if i.match_type == "similar" and (i.similarity or 0) >= MIN_SIMILARITY and _valid_price(i.price_eur)
    ]


def search_record(response: SearchResponse, mode: Mode, now: datetime | None = None) -> dict:
    """Registro de una sola búsqueda (se suma al del mes). Solo usa lo que ha generado Claude y los precios."""
    profile = response.product
    key = product_key(profile)
    per_platform = Counter(item.platform for item in response.listings)

    prices = empty_prices()
    # Con precio máximo, las webs solo devuelven lo que cuesta menos: esos precios no dicen cuánto vale el producto.
    for price in market_prices(response.listings) if response.max_price_eur is None else []:
        merge_prices(prices, {"n": 1, "sum": price, "min": price, "max": price, "buckets": {bucket(price): 1}})
    product = {
        "searches": 1,
        "with_results": int(bool(response.listings)),
        "new_price": (
            {"n": 1, "sum": float(profile.new_price_eur)}
            if _valid_price(profile.new_price_eur)
            else {"n": 0, "sum": 0.0}
        ),
        "prices": prices,
    }
    return {
        "since": (now or datetime.now(timezone.utc)).isoformat(),
        "searches": 1,
        "by_mode": {mode: 1},
        "by_group": {key.split("|")[0]: 1},
        # Anuncios que ha visto el usuario de cada web consultada (tras descartar los que no encajan).
        "by_platform": {
            s.platform: {
                "searches": 1,
                "with_results": int(per_platform[s.platform] > 0),
                "listings": per_platform[s.platform],
            }
            for s in response.platforms
        },
        "products": {key: product},
    }


def record(response: SearchResponse, mode: Mode, request: Request, ai_used: bool) -> None:
    """Suma una búsqueda a las estadísticas del mes. Síncrona y sin red: el volcado va aparte.
    `request` solo sirve para no contar las búsquedas hechas en local: no se guarda nada de ella."""
    if not settings.stats_enabled or settings.demo_mode or response.demo_mode:
        return
    # Solo perfiles hechos por Claude: los heurísticos se construyen con el texto del usuario.
    if not ai_used or not response.ai_enabled or is_local_request(request):
        return
    try:
        now = datetime.now(timezone.utc)
        month = _month(now)
        pending = merge(_pending.setdefault(month, empty_record()), search_record(response, mode, now))
        if len(pending["products"]) > MAX_PRODUCTS:  # solo pasa sin Apify, con todo en memoria
            cap_products(pending)
    except Exception:  # noqa: BLE001 - las estadísticas nunca deben romper una búsqueda
        log.exception("No se pudo apuntar la búsqueda en las estadísticas")


# ---------------------------------------------------------------------------
# Almacén en Apify
# ---------------------------------------------------------------------------

def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=20)


def _headers() -> dict:
    return {"Authorization": f"Bearer {settings.apify_token}"}


async def _store(client: httpx.AsyncClient) -> str:
    global _store_id
    if _store_id is None:
        r = await client.post(f"{APIFY_API}/key-value-stores", params={"name": STORE_NAME}, headers=_headers())
        r.raise_for_status()
        _store_id = r.json()["data"]["id"]
    return _store_id


async def _read(client: httpx.AsyncClient, month: str) -> dict:
    store = await _store(client)
    r = await client.get(f"{APIFY_API}/key-value-stores/{store}/records/month-{month}", headers=_headers())
    if r.status_code == 404:
        return empty_record()
    r.raise_for_status()
    data = r.json()
    return data if isinstance(data, dict) else empty_record()


async def _write(client: httpx.AsyncClient, month: str, data: dict) -> None:
    store = await _store(client)
    r = await client.put(
        f"{APIFY_API}/key-value-stores/{store}/records/month-{month}",
        headers={**_headers(), "Content-Type": "application/json"},
        content=json.dumps(data, ensure_ascii=False).encode(),
    )
    r.raise_for_status()


async def flush() -> None:
    """Vuelca lo acumulado en memoria al almacén, sumándolo a lo que ya hubiera guardado ese mes."""
    if not settings.stats_enabled or not settings.apify_token or not _pending:
        return
    async with _lock:
        try:
            async with _client() as client:
                for month in sorted(_pending):
                    # Se aparta lo que se va a guardar: lo que llegue mientras tanto sigue pendiente para el
                    # siguiente volcado (solo se descuenta lo guardado, como en usage.flush).
                    batch = _flushing[month] = _pending.pop(month)
                    current = await _read(client, month)
                    data = cap_products(merge(current, batch))
                    await _write(client, month, data)
                    _saved[month] = data
                    del _flushing[month]
        except Exception as exc:  # noqa: BLE001 - se reintentará en el siguiente volcado
            log.warning("No se pudieron guardar las estadísticas de búsquedas: %s", exc)
        finally:
            # Lo que no se llegó a guardar vuelve a pendientes.
            for month, batch in _flushing.items():
                _pending[month] = merge(batch, _pending.get(month, empty_record()))
            _flushing.clear()


async def flush_periodically() -> None:
    while True:
        await asyncio.sleep(FLUSH_EVERY_S)
        await flush()


async def monthly(months: list[str]) -> dict[str, dict]:
    """Registro de cada mes: lo guardado más lo pendiente de guardar.

    Si el almacén no responde, se usa la última copia leída; si no la hay, el registro lleva `read_error`
    (y solo incluye lo pendiente de este proceso)."""
    stored: dict[str, dict] = {}
    errors: dict[str, str] = {}
    if settings.apify_token:
        async with _client() as client:
            results = await asyncio.gather(*(_read(client, m) for m in months), return_exceptions=True)
        for m, res in zip(months, results):
            if isinstance(res, BaseException):
                log.warning("No se pudieron leer las estadísticas de %s: %s", m, res)
                if m in _saved:
                    stored[m] = _saved[m]
                else:
                    errors[m] = "No se pudo leer el almacén de estadísticas de Apify."
            else:
                stored[m] = _saved[m] = res
    result = {}
    for m in months:
        data = copy.deepcopy(stored.get(m) or empty_record())
        for extra in (_flushing.get(m), _pending.get(m)):
            if extra:
                merge(data, extra)
        if m in errors:
            data["read_error"] = errors[m]
        result[m] = data
    return result
