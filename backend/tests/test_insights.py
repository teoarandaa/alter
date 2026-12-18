"""Estadísticas anónimas de búsquedas (insights.py) y panel privado /stats (stats.py)."""

import asyncio
import dataclasses
import json

import httpx
import pytest
from starlette.requests import Request

from app import admin, config, insights, stats, usage
from app.schemas import Listing, PlatformStatus, ProductProfile, SearchResponse

USER_TEXT = "quiero el iphone de mi primo Juan, el de la funda roja"
USER_IP = "83.45.67.89"
LISTING_URL = "https://es.wallapop.com/item/anuncio-secreto-123"


def _profile(**kw) -> ProductProfile:
    data = dict(
        name="iPhone 13", brand="Apple", model="iPhone 13", category="Móviles", category_group="electronica",
        new_price_eur=699.0, search_queries=["iphone 13"],
    )
    data.update(kw)
    return ProductProfile(**data)


def _listing(i, price, match="exact", similarity=95, platform="wallapop") -> Listing:
    return Listing(
        id=str(i), platform=platform, title=f"Anuncio {i}", price_eur=price, url=f"{LISTING_URL}-{i}",
        match_type=match, similarity=similarity,
    )


def _response(listings=None, demo=False, ai_enabled=True, **profile) -> SearchResponse:
    if listings is None:
        listings = [_listing(1, 400), _listing(2, 450, platform="vinted"), _listing(3, 300, "similar", 80)]
    return SearchResponse(
        product=_profile(**profile),
        listings=listings,
        links=[],
        platforms=[
            PlatformStatus(platform="wallapop", name="Wallapop", ok=True, count=2),
            PlatformStatus(platform="vinted", name="Vinted", ok=True, count=1),
            PlatformStatus(platform="milanuncios", name="Milanuncios", ok=True, count=0),
        ],
        demo_mode=demo,
        ai_enabled=ai_enabled,
    )


def _request(local=False) -> Request:
    if local:
        return Request({"type": "http", "headers": [(b"user-agent", b"Firefox")], "client": ("127.0.0.1", 1)})
    headers = [(b"x-forwarded-for", f"{USER_IP}, 10.0.0.1".encode()), (b"user-agent", b"Firefox")]
    return Request({"type": "http", "headers": headers, "client": ("10.0.0.1", 1)})


@pytest.fixture
def fresh(monkeypatch):
    """Estado vacío y ajustes de producción (con Apify, con IA, estadísticas activas)."""
    for name, value in (("_pending", {}), ("_flushing", {}), ("_saved", {}), ("_store_id", None)):
        monkeypatch.setattr(insights, name, value)
    monkeypatch.setattr(insights, "_lock", asyncio.Lock())

    def use(**kw):
        base = dict(apify_token="apify-test", anthropic_api_key="sk-ant-test", force_demo=False, stats_enabled=True)
        s = dataclasses.replace(config.settings, **{**base, **kw})
        monkeypatch.setattr(insights, "settings", s)
        monkeypatch.setattr(stats, "settings", s)
        monkeypatch.setattr(usage, "settings", s)
        return s

    use()
    return use


class FakeApify:
    """Almacén clave-valor de Apify en memoria."""

    def __init__(self, records=None):
        self.records = dict(records or {})
        self.fail_put = False
        self.on_put = None

    def handler(self, request: httpx.Request) -> httpx.Response:
        key = request.url.path.rsplit("/", 1)[-1]
        if request.method == "POST":
            return httpx.Response(201, json={"data": {"id": "store-1"}})
        if request.method == "GET":
            return httpx.Response(200, json=self.records[key]) if key in self.records else httpx.Response(404)
        if self.fail_put:
            return httpx.Response(500)
        if self.on_put:
            self.on_put()
        self.records[key] = json.loads(request.content)
        return httpx.Response(200)


def _use_apify(monkeypatch, fake: FakeApify):
    monkeypatch.setattr(insights, "_client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)))


# ---------------------------------------------------------------------------
# Clave de producto
# ---------------------------------------------------------------------------

def test_product_key_normalization():
    key = insights.product_key(_profile(brand="  ÁPPLE ", model="iPhone   13 | Pro", category="Móviles y Teléfonos"))
    assert key == "electronica|moviles y telefonos|apple|iphone 13 pro"
    # La ñ es una letra, no un acento.
    assert insights.normalize("Muñeca Ñandú") == "muñeca ñandu"
    # Cada parte se recorta a 60 caracteres.
    long_model = insights.product_key(_profile(model="x" * 80)).split("|")[3]
    assert len(long_model) == 60
    # Sin marca ni modelo, el nombre de Claude hace de modelo; sin uno de los dos, «-».
    assert insights.product_key(_profile(brand=None, model=None, name="Silla Nórdica de MADERA", category="Sillas",
                                         category_group="hogar")) == "hogar|sillas|-|silla nordica de madera"
    assert insights.product_key(_profile(model=None)) == "electronica|moviles|apple|-"
    assert insights.product_key(_profile(brand=None)) == "electronica|moviles|-|iphone 13"
    assert insights.product_key(_profile(brand=None, model=None, name="")) == "electronica|moviles|-|-"


# ---------------------------------------------------------------------------
# Qué se apunta y qué no
# ---------------------------------------------------------------------------

def test_record_counts_only_what_claude_generated(fresh):
    insights.record(_response(), "text", _request(), ai_used=True)
    month = insights._month()
    rec = insights._pending[month]
    assert rec["searches"] == 1 and rec["by_mode"] == {"text": 1} and rec["by_group"] == {"electronica": 1}
    assert rec["by_platform"] == {
        "wallapop": {"searches": 1, "with_results": 1, "listings": 2},
        "vinted": {"searches": 1, "with_results": 1, "listings": 1},
        "milanuncios": {"searches": 1, "with_results": 0, "listings": 0},
    }
    product = rec["products"]["electronica|moviles|apple|iphone 13"]
    # Solo los precios de los anuncios exactos (el «similar» de 300 € no cuenta).
    assert product["prices"]["n"] == 2 and product["prices"]["sum"] == 850
    assert product["prices"]["min"] == 400 and product["prices"]["max"] == 450
    assert product["prices"]["buckets"]["400-800"] == 2
    assert product["new_price"] == {"n": 1, "sum": 699.0}
    assert product["with_results"] == 1
    # Nada que identifique a nadie: ni IP, ni texto del usuario, ni URLs de anuncios.
    dump = json.dumps(insights._pending, ensure_ascii=False)
    for secret in (USER_IP, USER_TEXT, "anuncio-secreto", "Firefox", "http"):
        assert secret not in dump


def test_record_similar_prices_when_no_exact(fresh):
    listings = [
        _listing(1, 300, "similar", 80),
        _listing(2, 250, "similar", 60),  # poco parecido: no cuenta
        _listing(3, 0, "similar", 90),  # precio no válido
        _listing(4, 2_000_000, "similar", 90),  # precio no válido
        _listing(5, None, "exact", 99),  # exacto sin precio: no impide usar los similares
    ]
    insights.record(_response(listings=listings), "url", _request(), ai_used=True)
    prices = insights._pending[insights._month()]["products"]["electronica|moviles|apple|iphone 13"]["prices"]
    assert prices["n"] == 1 and prices["sum"] == 300 and prices["buckets"]["200-400"] == 1


def test_record_skips_prices_with_max_price(fresh):
    """Con precio máximo solo llegan los anuncios baratos: la búsqueda cuenta, pero sus precios no."""
    response = _response().model_copy(update={"max_price_eur": 350.0})
    insights.record(response, "text", _request(), ai_used=True)
    product = insights._pending[insights._month()]["products"]["electronica|moviles|apple|iphone 13"]
    assert product["searches"] == 1 and product["with_results"] == 1
    assert product["prices"]["n"] == 0


@pytest.mark.parametrize(
    "case",
    ["demo_setting", "demo_response", "heuristic", "no_ai_response", "local", "disabled"],
)
def test_record_skips(fresh, case):
    if case == "demo_setting":
        fresh(force_demo=True)
    if case == "disabled":
        fresh(stats_enabled=False)
    insights.record(
        _response(demo=case == "demo_response", ai_enabled=case != "no_ai_response"),
        "image",
        _request(local=case == "local"),
        ai_used=case != "heuristic",
    )
    assert insights._pending == {}


def test_stats_disabled_counts_nothing(fresh, monkeypatch):
    """ALTER_STATS_ENABLED=0 (preproducción): ni usuarios únicos ni estadísticas de búsquedas."""
    monkeypatch.setattr(usage, "_pending_users", {})
    monkeypatch.setattr(usage, "_pending_searches", {})
    monkeypatch.setattr(usage, "_first_seen", {})
    fresh(stats_enabled=False)
    usage.record_search(_request())
    insights.record(_response(), "text", _request(), ai_used=True)
    assert usage._pending_users == {} and usage._pending_searches == {}
    assert insights._pending == {}
    # Y el volcado no escribe nada.
    asyncio.run(insights.flush())
    assert insights._store_id is None


def test_text_search_endpoint_records_insights(fresh, monkeypatch):
    """Recorrido por la API: la búsqueda por texto se apunta sin guardar lo que escribe el usuario."""
    from fastapi.testclient import TestClient

    from app import ai, main

    monkeypatch.setattr(usage, "_pending_users", {})
    monkeypatch.setattr(usage, "_pending_searches", {})
    monkeypatch.setattr(usage, "_first_seen", {})

    async def fake_analyze(description):
        return _profile()

    async def fake_search(profile, ai_used=True, **kw):
        return _response()

    monkeypatch.setattr(ai, "analyze_text", fake_analyze)
    monkeypatch.setattr(main, "run_search", fake_search)
    res = TestClient(main.app).post("/api/search/text", json={"description": USER_TEXT})
    assert res.status_code == 200, res.text
    rec = insights._pending[insights._month()]
    assert rec["by_mode"] == {"text": 1}
    assert USER_TEXT not in json.dumps(insights._pending, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Volcado al almacén
# ---------------------------------------------------------------------------

def test_flush_merges_and_discounts_pending(fresh, monkeypatch):
    month = insights._month()
    key = "electronica|moviles|apple|iphone 13"
    stored = {
        "since": f"{month}-01T00:00:00+00:00",
        "searches": 10,
        "by_mode": {"url": 10},
        "by_group": {"electronica": 10},
        "by_platform": {"wallapop": {"searches": 10, "with_results": 9, "listings": 50}},
        "products": {
            key: {
                "searches": 10, "with_results": 9, "new_price": {"n": 2, "sum": 1398.0},
                "prices": {"n": 5, "sum": 2000.0, "min": 350.0, "max": 500.0,
                           "buckets": {**insights.empty_prices()["buckets"], "200-400": 1, "400-800": 4}},
            }
        },
    }
    fake = FakeApify({f"month-{month}": stored})
    _use_apify(monkeypatch, fake)

    insights.record(_response(), "text", _request(), ai_used=True)  # 400 y 450
    insights.record(_response(listings=[_listing(1, 20), _listing(2, 900)]), "image", _request(), ai_used=True)
    # Una búsqueda que llega mientras se guarda: no se descuenta, queda para el siguiente volcado.
    fake.on_put = lambda: insights.record(_response(), "url", _request(), ai_used=True)
    asyncio.run(insights.flush())
    fake.on_put = None

    saved = fake.records[f"month-{month}"]
    assert saved["since"] == stored["since"]
    assert saved["searches"] == 12
    assert saved["by_mode"] == {"url": 10, "text": 1, "image": 1}
    assert saved["by_platform"]["wallapop"] == {"searches": 12, "with_results": 11, "listings": 54}
    prices = saved["products"][key]["prices"]
    assert prices["n"] == 9 and prices["sum"] == 3770.0
    assert prices["min"] == 20 and prices["max"] == 900
    assert prices["buckets"]["0-25"] == 1 and prices["buckets"]["200-400"] == 1
    assert prices["buckets"]["400-800"] == 6 and prices["buckets"]["800-1600"] == 1
    assert saved["products"][key]["new_price"] == {"n": 4, "sum": 2796.0}
    assert insights._pending[month]["searches"] == 1 and insights._flushing == {}

    # Si Apify falla, no se pierde nada: se reintenta en el siguiente volcado.
    insights.record(_response(), "text", _request(), ai_used=True)
    fake.fail_put = True
    asyncio.run(insights.flush())
    assert insights._pending[month]["searches"] == 2 and fake.records[f"month-{month}"]["searches"] == 12
    fake.fail_put = False
    asyncio.run(insights.flush())
    assert fake.records[f"month-{month}"]["searches"] == 14 and month not in insights._pending

    # El panel lee lo guardado más lo pendiente.
    insights.record(_response(), "text", _request(), ai_used=True)
    assert asyncio.run(insights.monthly([month]))[month]["searches"] == 15


def test_cap_products_merges_least_searched_into_others():
    record = insights.empty_record()
    for i in range(3):
        record["products"][f"moda|zapatillas|marca{i}|-"] = {**insights.empty_product(), "searches": 100}
    for i in range(insights.MAX_PRODUCTS + 10):
        group = "electronica" if i % 2 else "hogar"
        prices = {"n": 1, "sum": float(i + 1), "min": float(i + 1), "max": float(i + 1),
                  "buckets": {insights.bucket(i + 1): 1}}
        record["products"][f"{group}|cosas|-|cosa {i}"] = {
            "searches": 1, "with_results": 1, "new_price": {"n": 0, "sum": 0.0}, "prices": prices,
        }
    total = sum(p["searches"] for p in record["products"].values())
    insights.cap_products(record)
    products = record["products"]
    assert len(products) <= insights.MAX_PRODUCTS
    assert all(f"moda|zapatillas|marca{i}|-" in products for i in range(3))
    # A igualdad de búsquedas se desempata por la clave: salen los últimos productos de «hogar».
    assert {k for k in products if insights.is_others(k)} == {"hogar|otros"}
    assert sum(p["searches"] for p in products.values()) == total
    others = products["hogar|otros"]["prices"]
    assert others["min"] >= 1 and others["max"] <= insights.MAX_PRODUCTS + 10
    assert sum(others["buckets"].values()) == others["n"]


def test_flush_applies_product_limit(fresh, monkeypatch):
    fake = FakeApify()
    _use_apify(monkeypatch, fake)
    monkeypatch.setattr(insights, "MAX_PRODUCTS", 3)
    for i in range(6):
        insights.record(_response(model=f"iPhone {i}"), "text", _request(), ai_used=True)
    asyncio.run(insights.flush())
    saved = fake.records[f"month-{insights._month()}"]
    assert len(saved["products"]) <= 3 and "electronica|otros" in saved["products"]
    assert sum(p["searches"] for p in saved["products"].values()) == 6


# ---------------------------------------------------------------------------
# Informe del panel /stats
# ---------------------------------------------------------------------------

def test_estimate_median():
    prices = {"n": 4, "min": 110.0, "max": 190.0, "buckets": {"100-200": 4}}
    assert stats.estimate_median(prices) == 150.0
    prices = {"n": 3, "min": 10.0, "max": 500.0, "buckets": {"0-25": 1, "200-400": 1, "400-800": 1}}
    assert 200 <= stats.estimate_median(prices) <= 400
    assert stats.estimate_median({"n": 0, "buckets": {}}) is None


def _product(searches, prices=(), with_results=None):
    p = insights.empty_product()
    p["searches"], p["with_results"] = searches, searches if with_results is None else with_results
    for price in prices:
        insights.merge_prices(p["prices"], {"n": 1, "sum": price, "min": price, "max": price,
                                            "buckets": {insights.bucket(price): 1}})
    return p


FAKE_MONTHS = {
    "2026-12": {
        **insights.empty_record(),
        "since": "2026-12-01T08:00:00+00:00",
        "searches": 60,
        "by_mode": {"url": 20, "text": 30, "image": 10},
        "by_group": {"electronica": 22, "hogar": 4, "moda": 34},
        "by_platform": {"wallapop": {"searches": 60, "with_results": 45, "listings": 300}},
        "products": {
            "electronica|moviles|apple|iphone 13": _product(12, [400, 450, 500]),
            "electronica|moviles|samsung|galaxy s21": _product(6, [250], with_results=5),
            "hogar|sillas|-|silla nordica": _product(4, [60]),
            "moda|otros": _product(30),
            "moda|zapatillas|nike|air max": _product(4),
        },
    },
    "2026-11": {**insights.empty_record(), "searches": 50},
}


@pytest.fixture
def panel(fresh, monkeypatch):
    from fastapi.testclient import TestClient

    from app import main

    async def fake_monthly(months):
        return {m: FAKE_MONTHS.get(m, insights.empty_record()) for m in months}

    async def no_sleep(_):
        return None

    monkeypatch.setattr(insights, "monthly", fake_monthly)
    monkeypatch.setattr(admin, "_cache", {})
    monkeypatch.setattr(main, "settings", dataclasses.replace(config.settings, admin_token="secreto"))
    monkeypatch.setattr(main.asyncio, "sleep", no_sleep)
    return TestClient(main.app)


AUTH = {"Authorization": "Bearer secreto"}


def test_insights_endpoint_requires_token(panel, monkeypatch):
    from app import main

    for path in ("/api/admin/insights", "/api/admin/insights.csv"):
        assert panel.get(path).status_code == 401
        assert panel.get(path, headers={"Authorization": "Bearer otro"}).status_code == 401
        assert panel.get(f"{path}?month=2026-12", headers=AUTH).status_code == 200
    assert panel.get("/api/admin/insights?month=2026-13", headers=AUTH).status_code == 400
    monkeypatch.setattr(main, "settings", dataclasses.replace(config.settings, admin_token=None))
    assert panel.get("/api/admin/insights").status_code == 404


def test_insights_endpoint_applies_threshold(panel):
    def products(min_value=None):
        query = "" if min_value is None else f"&min={min_value}"
        body = panel.get(f"/api/admin/insights?month=2026-12{query}", headers=AUTH).json()
        return body, [r["key"] for r in body["products"]["rows"]]

    # Por defecto, 10 búsquedas.
    body, keys = products()
    assert body["min"] == 10 and keys == ["electronica|moviles|apple|iphone 13"]
    # Nunca menos de 5, aunque se pida menos.
    body, keys = products(1)
    assert body["min"] == 5
    assert keys == ["electronica|moviles|apple|iphone 13", "electronica|moviles|samsung|galaxy s21"]
    assert body["products"]["below_threshold"] == 2  # silla y zapatillas; «otros» no es un producto
    body, keys = products(20)
    assert keys == []

    body, _ = products(5)
    iphone = body["products"]["rows"][0]
    assert iphone["avg_price"] == 450 and iphone["min_price"] == 400 and iphone["max_price"] == 500
    assert iphone["median_price"] is not None and iphone["with_results_pct"] == 100
    totals = body["totals"]
    assert totals["searches"] == 60 and totals["previous_searches"] == 50 and totals["change_pct"] == 20
    assert totals["by_mode"] == {"url": 20, "text": 30, "image": 10}
    # Categorías y marcas también respetan el umbral (la de las sillas tiene 4 búsquedas).
    assert [r["key"] for r in body["categories"]["rows"]] == ["electronica|moviles"]
    assert [r["brand"] for r in body["brands"]["rows"]] == ["apple", "samsung"]
    assert body["platforms"]["rows"][0]["avg_listings"] == 5.0

    csv_res = panel.get("/api/admin/insights.csv?month=2026-12&min=5", headers=AUTH)
    assert csv_res.headers["content-type"].startswith("text/csv")
    assert "alter-estadisticas-2026-12-min5.csv" in csv_res.headers["content-disposition"]
    text = csv_res.text
    assert "producto,electronica|moviles|apple|iphone 13" in text
    assert "silla" not in text and "nike" not in text


def test_insights_blocks_fail_separately(monkeypatch):
    def broken(*args):
        raise RuntimeError("roto")

    monkeypatch.setitem(stats.BLOCKS, "brands", broken)
    report = stats.build_report("2026-12", FAKE_MONTHS["2026-12"], FAKE_MONTHS["2026-11"], 5)
    assert report["brands"]["status"] == "error"
    assert report["products"]["status"] == "ok" and report["totals"]["status"] == "ok"
    # Si no se puede leer el mes, todos sus bloques avisan del error.
    report = stats.build_report("2026-12", {**insights.empty_record(), "read_error": "Sin Apify"}, {}, 5)
    assert all(report[name]["status"] == "error" for name in stats.BLOCKS)
