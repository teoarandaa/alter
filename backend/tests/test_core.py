import asyncio

import pytest

from app import ai
from app.platforms import build_links, load_platforms, normalize_items
from app.product_page import UnsafeUrlError, assert_safe_url, extract_page_info, parse_price
from app.schemas import Listing, ProductProfile
from app.search import apply_savings, rank


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("1.299,99 €", 1299.99),
        ("1,299.99", 1299.99),
        ("49,90", 49.9),
        ("1.299", 1299.0),
        (49, 49.0),
        ("12.5", 12.5),
        ("", None),
        (None, None),
    ],
)
def test_parse_price(raw, expected):
    assert parse_price(raw) == expected


def test_extract_page_info_reads_jsonld():
    html = """
    <html><head><title>Silla | Tienda</title>
    <meta property="og:image" content="/img/silla.jpg">
    <script type="application/ld+json">
      {"@context":"https://schema.org","@type":"Product","name":"Silla Nórdica",
       "brand":{"@type":"Brand","name":"Ikea"},"offers":{"price":"89.99","priceCurrency":"EUR"}}
    </script></head><body><p>Silla de madera de haya</p></body></html>
    """
    info = extract_page_info("https://shop.example.com/p/1", html)
    assert info.title == "Silla | Tienda"
    assert info.brand == "Ikea"
    assert info.price_eur == 89.99
    assert info.image == "https://shop.example.com/img/silla.jpg"
    assert "madera de haya" in info.text


@pytest.mark.parametrize("url", ["http://127.0.0.1/admin", "http://localhost:8000", "ftp://example.com", "http://10.0.0.5/"])
def test_unsafe_urls_rejected(url):
    with pytest.raises(UnsafeUrlError):
        asyncio.run(assert_safe_url(url))


def test_normalize_platform_items():
    wallapop = normalize_items(
        "wallapop",
        [
            {"id": "a1", "title": "iPhone 15", "price": 500, "url": "https://es.wallapop.com/item/a1",
             "image": "https://cdn.wallapop.com/a1.jpg", "location": {"city": "Madrid"}},
            {"id": "a1", "title": "duplicado", "price": 1, "url": "https://es.wallapop.com/item/a1"},
            {"id": "a2", "title": "", "url": "https://x"},
        ],
        10,
    )
    assert [l.id for l in wallapop] == ["wallapop-a1"]
    assert wallapop[0].location == "Madrid"

    vinted = normalize_items(
        "vinted",
        [{"id": 7, "title": "Chaqueta", "brand_title": "Zara", "price": {"amount": "15.0", "currency_code": "EUR"},
          "url": "https://www.vinted.es/items/7", "photo": {"url": "https://img/7.jpg"}, "status": "Muy bueno"}],
        10,
    )
    assert vinted[0].price_eur == 15.0 and vinted[0].image == "https://img/7.jpg" and "Zara" in vinted[0].title

    ebay = normalize_items(
        "ebay",
        [{"_analytics": True}, {"itemId": "1", "title": "Lamp", "priceValue": 20, "currency": "USD", "url": "https://ebay.com/itm/1"},
         {"itemId": "2", "title": "Lámpara", "priceValue": 25, "currency": "EUR", "url": "https://ebay.es/itm/2"}],
        10,
    )
    assert [l.id for l in ebay] == ["ebay-2"]


def _listing(id, platform, price, similarity=80, match="similar"):
    return Listing(id=id, platform=platform, title=id, price_eur=price, url="https://x", similarity=similarity, match_type=match)


def test_savings_and_ranking():
    items = [
        _listing("caro", "wallapop", 120),
        _listing("vinted-similar", "vinted", 50, 90),
        _listing("ebay-exact", "ebay", 70, 95, "exact"),
        _listing("wallapop-similar", "wallapop", 60, 70),
    ]
    kept = apply_savings(items, 100)
    assert "caro" not in [i.id for i in kept]
    assert next(i for i in kept if i.id == "vinted-similar").savings_pct == 50.0

    ranked = rank(kept, load_platforms())
    # Exacto primero; después la plataforma con más prioridad (Wallapop) aunque sea menos parecida.
    assert [i.id for i in ranked] == ["ebay-exact", "wallapop-similar", "vinted-similar"]


def test_links_for_platforms_without_api():
    general = {"cashconverters", "secondbest", "todocoleccion"}
    links = build_links("silla nórdica")
    assert {l.platform for l in links} == general
    assert all("silla+n%C3%B3rdica" in l.url for l in links)
    assert next(l for l in links if l.platform == "secondbest").url == (
        "https://secondbest.es/?s=silla+n%C3%B3rdica&post_type=product"
    )

    electronics = [l.platform for l in build_links("iphone 13", "electronica")]
    # Primero las especializadas en electrónica que solo se enlazan, después las generales.
    # Back Market, Refurbed y CeX no salen como enlace: Alter muestra sus anuncios.
    assert electronics[0] == "rebuy"
    assert set(electronics[1:]) == general
    assert not {"backmarket", "refurbed", "cex", "percentil", "iberlibro"} & set(electronics)

    fashion = {l.platform for l in build_links("abrigo", "moda")}
    assert {"vestiaire", "percentil", "etsyvintage"} <= fashion and "backmarket" not in fashion


def test_guess_group_without_ai():
    assert ai.guess_group("Compra un iPhone 16") == "electronica"
    assert ai.guess_group("Abrigo de lana") == "moda"
    assert ai.guess_group("Guitarra eléctrica Fender") == "musica"
    assert ai.guess_group("Algo raro") == "general"
    assert ai.heuristic_profile("Sofá de tres plazas", None, None).category_group == "hogar"


def test_heuristics():
    profile = ai.heuristic_profile("Auriculares Sony WH-1000XM5 | MediaMarkt", None, 299.0)
    assert profile.new_price_eur == 299.0
    assert profile.search_queries[0].startswith("Auriculares Sony")

    scored = ai.heuristic_scores(
        profile,
        [
            Listing(id="1", platform="wallapop", title="Sony WH-1000XM5 auriculares", url="https://x"),
            Listing(id="2", platform="wallapop", title="Funda para auriculares Sony", url="https://x"),
            Listing(id="3", platform="wallapop", title="Bicicleta de montaña", url="https://x"),
        ],
    )
    assert [l.id for l in scored] == ["1"]


def test_product_profile_schema_is_strict_compatible():
    """El SDK debe poder convertir los modelos a un esquema JSON para salidas estructuradas."""
    from anthropic.lib._parse._transform import transform_schema  # noqa: PLC0415

    for model in (ProductProfile, ai.ScoreResult):
        schema = transform_schema(model)
        assert schema["type"] == "object"
        assert schema.get("additionalProperties") is False


def test_redirected_page_falls_back_to_url_words():
    from app.product_page import PageInfo

    page = PageInfo(url="https://www.ikea.com/es/es/cat/productos-products/", title="Todos los productos")
    page.requested_url = "https://www.ikea.com/es/es/p/poang-sillon-abedul-chapa-s29305931/"
    assert page.redirected_away
    assert "URL pedida" in page.as_prompt()
    assert ai._slug_words(page.requested_url) == "poang sillon abedul chapa"


def test_image_search_endpoint_demo(monkeypatch):
    """Recorrido completo de la API sin claves: heurística + modo demo."""
    from fastapi.testclient import TestClient

    from app import config, main, search

    no_keys = config.Settings(anthropic_api_key=None, apify_token=None)
    for module in (config, ai, search, main):
        monkeypatch.setattr(module, "settings", no_keys, raising=False)

    client = TestClient(main.app)
    res = client.post(
        "/api/search/image",
        files={"image": ("silla.png", b"\x89PNG fake", "image/png")},
        data={"description": "Silla nórdica de madera", "max_price_eur": "120"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["demo_mode"] and not body["ai_enabled"]
    # El precio máximo filtra los anuncios; no es el precio nuevo.
    assert body["max_price_eur"] == 120
    assert body["product"]["new_price_eur"] is None
    assert body["listings"], "debería haber anuncios de ejemplo"
    assert all(l["price_eur"] is None or l["price_eur"] <= 120 for l in body["listings"])
    assert body["product"]["category_group"] == "hogar"
    assert {l["platform"] for l in body["links"]} == {"etsyvintage", "cashconverters", "secondbest", "todocoleccion"}

    bad = client.post("/api/search/image", files={"image": ("x.txt", b"hola", "text/plain")}, data={"description": "x"})
    assert bad.status_code == 415
    png = {"image": ("silla.png", b"\x89PNG fake", "image/png")}
    for value in ("inf", "nan", "-5"):
        assert client.post("/api/search/image", files=png, data={"description": "Silla", "max_price_eur": value}).status_code == 422


def test_search_survives_claude_failure(monkeypatch):
    """Si Claude falla (sin crédito, caída…), la búsqueda sigue con el análisis sin IA."""
    from fastapi.testclient import TestClient

    from app import config, main, search

    keys = config.Settings(anthropic_api_key="sk-ant-test", apify_token=None)
    for module in (config, ai, search, main):
        monkeypatch.setattr(module, "settings", keys, raising=False)

    async def boom(*args, **kwargs):
        raise RuntimeError("sin crédito")

    async def no_page(url):
        raise main.httpx.ConnectError("bloqueado")

    monkeypatch.setattr(ai, "analyze_page", boom)
    monkeypatch.setattr(ai, "analyze_image", boom)
    monkeypatch.setattr(ai, "_score_with_claude", boom)
    monkeypatch.setattr(main, "fetch_product_page", no_page)
    monkeypatch.setattr(main, "assert_safe_url", lambda url: __import__("asyncio").sleep(0))

    client = TestClient(main.app)
    res = client.post("/api/search/url", json={"url": "https://www.tienda.es/p/silla-nordica-madera-123"})
    assert res.status_code == 200, res.text
    assert res.json()["ai_enabled"] is False
    assert res.json()["product"]["search_queries"][0] == "silla nordica madera"

    photo = client.post("/api/search/image", files={"image": ("a.png", b"x", "image/png")}, data={"description": ""})
    assert photo.status_code == 503


def test_heuristic_cleans_shop_words_and_free_prices():
    profile = ai.heuristic_profile("Compra un iPhone\xa016", None, 1009.0)
    assert profile.name == "iPhone 16"
    assert profile.search_queries == ["iPhone 16"]

    items = normalize_items(
        "milanuncios",
        [{"id": 1, "title": "iPhone 16", "price": 0, "url": "https://www.milanuncios.com/a-1.htm"}],
        10,
    )
    assert items[0].price_eur is None
    assert apply_savings(items, 1009.0)[0].savings_pct is None


def test_heuristic_requires_model_numbers_and_skips_broken():
    profile = ai.heuristic_profile("iPhone 16", None, 1009.0)
    titles = {
        "a": "iPhone 16 128GB Azul",
        "b": "iPhone 16e 256GB",
        "c": "Apple iPhone SE de 2016",
        "d": "Iphone 8 plus 64gb",
        "e": "iPhone 16 (No enciende)",
        "f": "iPhone 16 DIY=XR modificación",
    }
    listings = [Listing(id=k, platform="wallapop", title=v, url="https://x") for k, v in titles.items()]
    assert [l.id for l in ai.heuristic_scores(profile, listings)] == ["a", "b"]


def test_suspiciously_cheap_listings_dropped():
    items = [_listing("estafa", "milanuncios", 30), _listing("bueno", "wallapop", 370)]
    assert [i.id for i in apply_savings(items, 1009.0)] == ["bueno"]


def test_milanuncios_image_gets_size_rule():
    items = normalize_items(
        "milanuncios",
        [{"id": 1, "title": "Bici", "price": 100, "url": "https://www.milanuncios.com/a-1.htm",
          "images": ["https://images.milanuncios.com/api/v1/ma-ad-media-pro/images/abc"]}],
        10,
    )
    assert items[0].image == "https://images.milanuncios.com/api/v1/ma-ad-media-pro/images/abc?rule=detail_640x480"


def test_scrapers_chosen_by_product_group():
    platforms = load_platforms()
    def scrapers(group):
        return {p.key for p in platforms.values() if p.searchable and p.applies_to(group)}
    general = {"wallapop", "milanuncios", "vinted", "ebay", "facebook"}
    assert scrapers("general") == general
    assert scrapers("moda") == general
    assert scrapers("electronica") == general | {"backmarket", "refurbed", "cex"}
    assert scrapers("libros_ocio") == general | {"cex"}


def test_normalize_new_electronics_scrapers():
    bm = normalize_items("backmarket", [{
        "id": "ef56", "url": "https://www.backmarket.es/es-es/p/iphone-13/ef56", "title": "iPhone 13", "model": "iPhone 13",
        "price": 263, "currency": "EUR", "condition": "Correcto", "imageUrl": "https://img/bm.jpg", "warrantyMonths": 24,
    }, {"id": "usd", "url": "https://x", "title": "iPhone", "price": 1, "currency": "USD"}], 10)
    assert [l.id for l in bm] == ["backmarket-ef56"]
    assert bm[0].price_eur == 263 and bm[0].condition == "Correcto · 24 meses de garantía"

    rf = normalize_items("refurbed", [{
        "title": "iPhone 13", "price": 255, "currency": "EUR", "condition": "B",
        "variant": "128 GB | Dual-SIM | Medianoche | Grade B (14162)", "url": "https://www.refurbed.es/p/iphone-13/14162b/",
        "imageUrl": "https://files.refurbed.com/pi/iphone-13.jpg",
    }], 10)
    assert rf[0].id == "refurbed-14162b" and rf[0].title == "iPhone 13 · 128 GB | Dual-SIM | Medianoche"
    assert rf[0].condition == "Reacondicionado · Muy bueno"

    cex = normalize_items("cex", [{
        "boxId": "SAPPI13128GALIBB", "title": "Apple iPhone 13 128GB Azul, Libre B", "sellPrice": 320, "in_stock": True,
        "image_medium": "https://es.static.webuy.com/product_images/Móviles/Moviles - iPhone/SAPPI13128GALIBB_m.jpg",
    }, {"boxId": "AGOTADO", "title": "x", "sellPrice": 1, "in_stock": False}], 10)
    assert [l.id for l in cex] == ["cex-SAPPI13128GALIBB"]
    assert cex[0].url == "https://es.webuy.com/product-detail/?id=SAPPI13128GALIBB"
    assert cex[0].image == "https://es.static.webuy.com/product_images/M%C3%B3viles/Moviles%20-%20iPhone/SAPPI13128GALIBB_m.jpg"


def test_text_search_endpoint(monkeypatch):
    """Búsqueda por descripción: sin claves (modo demo y heurística) y con fallo de Claude."""
    from fastapi.testclient import TestClient

    from app import config, main, search

    no_keys = config.Settings(anthropic_api_key=None, apify_token=None)
    for module in (config, ai, search, main):
        monkeypatch.setattr(module, "settings", no_keys, raising=False)
    client = TestClient(main.app)

    res = client.post("/api/search/text", json={"description": "Bicicleta de montaña Orbea talla M", "max_price_eur": 450})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["product"]["category_group"] == "deporte"
    assert body["product"]["search_queries"][0].lower().startswith("bicicleta")
    assert body["max_price_eur"] == 450
    assert body["product"]["new_price_eur"] is None
    assert body["listings"]
    assert all(l["price_eur"] is None or l["price_eur"] <= 450 for l in body["listings"])
    sin_tope = client.post("/api/search/text", json={"description": "Bicicleta de montaña Orbea talla M"}).json()
    assert sin_tope["max_price_eur"] is None
    assert client.post("/api/search/text", json={"description": "Bicicleta", "max_price_eur": 0}).status_code == 422
    assert client.post("/api/search/text", json={"description": "Bicicleta", "max_price_eur": 1e12}).status_code == 422

    assert client.post("/api/search/text", json={"description": "  "}).status_code in (400, 422)
    assert client.post("/api/search/text", json={"description": "x" * 1001}).status_code == 422

    keys = config.Settings(anthropic_api_key="sk-ant-test", apify_token=None)
    for module in (config, ai, search, main):
        monkeypatch.setattr(module, "settings", keys, raising=False)

    async def boom(*args, **kwargs):
        raise RuntimeError("sin crédito")

    monkeypatch.setattr(ai, "analyze_text", boom)
    monkeypatch.setattr(ai, "_score_with_claude", boom)
    res = client.post("/api/search/text", json={"description": "Sofá de tres plazas gris"})
    assert res.status_code == 200 and res.json()["ai_enabled"] is False


def test_admin_stats_requires_token(monkeypatch):
    """El panel de gastos no existe sin ALTER_ADMIN_TOKEN y exige la contraseña correcta."""
    import dataclasses

    from fastapi.testclient import TestClient

    from app import admin, config, main

    client = TestClient(main.app)
    monkeypatch.setattr(main, "settings", dataclasses.replace(config.settings, admin_token=None))
    assert client.get("/api/admin/stats").status_code == 404

    async def fake_stats(range_key="cycle", refresh=False):
        return {"totals": {"usd": 1.5}}

    async def no_sleep(_):
        return None

    monkeypatch.setattr(main, "settings", dataclasses.replace(config.settings, admin_token="secreto"))
    monkeypatch.setattr(admin, "get_stats", fake_stats)
    monkeypatch.setattr(main.asyncio, "sleep", no_sleep)
    assert client.get("/api/admin/stats").status_code == 401
    assert client.get("/api/admin/stats", headers={"Authorization": "Bearer otro"}).status_code == 401
    res = client.get("/api/admin/stats", headers={"Authorization": "Bearer secreto"})
    assert res.status_code == 200 and res.json()["totals"]["usd"] == 1.5


def test_admin_ranges():
    """Las franjas de N días terminan hoy (incluido) y «todo» empieza en el alta de Apify."""
    from datetime import datetime, timezone

    from app import admin

    now = datetime(2026, 11, 21, 15, 30, tzinfo=timezone.utc)
    account = {
        "status": "ok",
        "created_at": datetime(2026, 11, 19, 13, 44, tzinfo=timezone.utc),
        "cycle_start": datetime(2026, 11, 21, tzinfo=timezone.utc),
        "cycle_end": datetime(2026, 12, 21, tzinfo=timezone.utc),
    }
    assert admin._resolve_range("1d", now, account) == (
        datetime(2026, 11, 21, tzinfo=timezone.utc),
        datetime(2026, 11, 22, tzinfo=timezone.utc),
    )
    assert admin._resolve_range("7d", now, account)[0] == datetime(2026, 11, 15, tzinfo=timezone.utc)
    assert admin._resolve_range("all", now, account)[0] == datetime(2026, 11, 19, tzinfo=timezone.utc)
    assert admin._resolve_range("cycle", now, account) == (account["cycle_start"], account["cycle_end"])
    assert admin._resolve_range("cycle", now, {"status": "error"})[0] == datetime(2026, 11, 1, tzinfo=timezone.utc)


def test_usage_counts_unique_searchers(monkeypatch):
    """El recuento distingue personas (IP + navegador) sin guardar la IP, y cuenta todas las búsquedas."""
    import asyncio
    import dataclasses

    from starlette.requests import Request

    from app import config, usage

    monkeypatch.setattr(usage, "settings", dataclasses.replace(config.settings, apify_token=None, usage_salt="sal"))
    monkeypatch.setattr(usage, "_pending_users", {})
    monkeypatch.setattr(usage, "_pending_searches", {})
    monkeypatch.setattr(usage, "_first_seen", {})

    def req(ip, ua="Firefox"):
        headers = [(b"x-forwarded-for", f"{ip}, 10.0.0.1".encode()), (b"user-agent", ua.encode())]
        return Request({"type": "http", "headers": headers, "client": ("10.0.0.1", 1)})

    for r in (req("1.1.1.1"), req("1.1.1.1"), req("2.2.2.2"), req("1.1.1.1", "Chrome")):
        usage.record_search(r)
    # Las búsquedas en local (sin proxy, desde 127.0.0.1) no cuentan.
    usage.record_search(Request({"type": "http", "headers": [(b"user-agent", b"Firefox")], "client": ("127.0.0.1", 1)}))
    month = usage._month()
    counts = asyncio.run(usage.monthly_counts([month]))[month]
    assert counts["users"] == 3 and counts["searches"] == 4 and counts["since"]
    assert all("1.1.1.1" not in h for h in usage._pending_users[month])
    # El hash cambia de un mes a otro: no se puede seguir a nadie entre meses.
    assert usage.visitor_hash("1.1.1.1", "Firefox", "2026-11") != usage.visitor_hash("1.1.1.1", "Firefox", "2026-12")


def _vehicle(name, category="coches", brand=None, model=None, group="motor", queries=None):
    return ProductProfile(
        name=name, brand=brand, model=model, category=category, category_group=group,
        search_queries=queries or [name],
    )


def test_vehicle_kind():
    from app.platforms import vehicle_kind

    assert vehicle_kind(_vehicle("Volkswagen Golf GTI", brand="Volkswagen", model="Golf GTI")) == "car"
    assert vehicle_kind(_vehicle("Yamaha MT-07", category="motos", brand="Yamaha", model="MT-07")) == "moto"
    # La marca delata la moto aunque la categoría sea genérica.
    assert vehicle_kind(_vehicle("Ducati Monster", category="motor", brand="Ducati", model="Monster")) == "moto"
    # Recambios y equipamiento no son vehículos.
    assert vehicle_kind(_vehicle("Neumáticos Michelin 205/55 R16", category="neumáticos", brand="Michelin")) is None
    assert vehicle_kind(_vehicle("Casco de moto Shoei", category="cascos", brand="Shoei")) is None
    # Fuera del grupo motor, nunca.
    assert vehicle_kind(_vehicle("Coche teledirigido", category="juguetes", group="infantil")) is None


def test_vehicle_scrapers_only_for_vehicles():
    platforms = load_platforms()

    def scrapers(profile):
        return {p.key for p in platforms.values() if p.searchable and p.applies_to_profile(profile)}

    general = {"wallapop", "milanuncios", "vinted", "ebay", "facebook"}
    car = _vehicle("SEAT León", brand="SEAT", model="León")
    moto = _vehicle("Kawasaki Z900", category="motos", brand="Kawasaki", model="Z900")
    tyres = _vehicle("Neumáticos de invierno", category="neumáticos")
    # Vinted no vende vehículos: fuera para coches y motos, pero sí para recambios y equipamiento.
    assert scrapers(car) == {"wallapop", "milanuncios", "ebay", "facebook", "cochesnet", "autoscout24"}
    # El actor de AutoScout24 solo entiende coches: las motos van a Wallapop, Milanuncios, eBay y Facebook.
    assert scrapers(moto) == {"wallapop", "milanuncios", "ebay", "facebook"}
    assert scrapers(tyres) == general
    assert platforms["cochesnet"].uses_profile and not platforms["wallapop"].uses_profile


def test_autoscout_model_slugs():
    from app.platforms import _model_slugs

    assert _model_slugs("Clase A")[:2] == ["clase-a", "a-class"]
    assert "z-900" in _model_slugs("Z900")
    assert _model_slugs("Golf GTI Performance")[-1] == "golf"
    assert _model_slugs("ID.3")[0] == "id-3"


def test_vehicle_inputs():
    import httpx

    from app.platforms import _input_autoscout24, _input_cochesnet

    def handler(request: httpx.Request) -> httpx.Response:
        # «clase-a» no existe; «a-class» sí. Algunos modelos desconocidos redirigen a la marca.
        if request.url.path.endswith("/clase-a"):
            return httpx.Response(404)
        if request.url.path.startswith("/lst/honda/"):
            return httpx.Response(301, headers={"Location": "https://www.autoscout24.es/lst/honda"})
        return httpx.Response(200)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            car = await _input_autoscout24(_vehicle("Mercedes Clase A", brand="Mercedes-Benz", model="Clase A"), 8, client)
            unknown = await _input_autoscout24(_vehicle("Honda Civic Type R", brand="Honda", model="Civic Type R"), 8, client)
            nobrand = await _input_autoscout24(_vehicle("Coche familiar"), 8, client)
            cn = await _input_cochesnet(_vehicle("BMW Serie 3", brand="BMW", model="Serie 3"), 8, client)
            return car, unknown, nobrand, cn

    car, unknown, nobrand, cn = asyncio.run(run())
    assert car["startUrls"][0].startswith("https://www.autoscout24.es/lst/mercedes-benz/a-class?")
    assert "cy=E" in car["startUrls"][0] and "ustate=U" in car["startUrls"][0]
    # Modelo desconocido en AutoScout24: la marca entera, como hace Coches.net.
    assert unknown["startUrls"][0].startswith("https://www.autoscout24.es/lst/honda?atype=C")
    assert nobrand is None
    assert cn == {"make": "BMW", "model": "Serie 3", "maxItems": 8, "maxPages": 1, "stripSellerPII": True}


def test_normalize_vehicle_scrapers():
    cn = normalize_items("cochesnet", [{
        "id": "71132036", "title": "BMW Serie 3 320d EfficientDynamics", "make": "BMW", "model": "Serie 3",
        "year": 2014, "km": 192000, "price": 11800, "fuel_type": "Diésel", "has_warranty": False,
        "province": "Madrid", "city": "Villanueva de Perales",
        "img_url": "https://a.ccdn.es/cnet/2026/07/21/71132036/2119172402_g.jpg/359x269cut/",
        "url": "https://www.coches.net/bmw-serie-3-320d-efficientdynamics-4p-diesel-2014-en-madrid-71132036-covo.aspx",
    }], 10)
    assert cn[0].id == "cochesnet-71132036" and cn[0].price_eur == 11800
    assert cn[0].condition == "2014 · 192.000 km · Diésel"
    assert cn[0].location == "Villanueva de Perales, Madrid"

    as24 = normalize_items("autoscout24", [{
        "id": "28296ddb", "title": "Ford Fiesta 1.4 TDCi", "brand": "Ford", "model": "Fiesta",
        "url": "https://www.autoscout24.es/anuncios/ford-fiesta-28296ddb",
        "previewImage": "https://prod.pictures.autoscout24.net/listing-images/28296ddb.jpg",
        "price": {"total": {"amount": 2800, "currency": "EUR"}},
        "attributes": {"Mileage": "167,000 km", "First Registration": "01/2009", "Fuel": "Diesel"},
    }, {"id": "chf", "title": "Coche suizo", "url": "https://x.ch", "price": {"total": {"amount": 1, "currency": "CHF"}}}], 10)
    assert [l.id for l in as24] == ["autoscout24-28296ddb"]
    assert as24[0].price_eur == 2800 and as24[0].condition == "2009 · 167.000 km · Diésel"


def test_autoscout_city_and_vehicle_filters():
    from app.platforms import vehicle_filters

    as24 = normalize_items("autoscout24", [{
        "id": "x1", "title": "VW Golf GTI", "url": "https://www.autoscout24.es/anuncios/x1",
        "price": {"total": {"amount": 23990, "currency": "EUR"}},
        "attributes": {"Fuel": "Gasoline", "Mileage": "38,700 km", "First Registration": "05/2020"},
        "dealerDetails": {"addressStructured": {"street": "C/ Acacias, 28", "city": "TORREJON DE ARDOZ", "zip": "28850"}},
    }], 10)
    assert as24[0].location == "Torrejon De Ardoz" and as24[0].condition == "2020 · 38.700 km · Gasolina"

    golf = _vehicle("Volkswagen Golf GTI", brand="Volkswagen", model="Golf GTI",
                    queries=["VW Golf GTI 2019 gasolina", "Golf GTI"])
    assert vehicle_filters(golf) == ("gasolina", 2019)
    # Si se mencionan dos combustibles no se filtra por ninguno.
    assert vehicle_filters(_vehicle("Golf GTD o GTI", queries=["golf gtd", "golf gasolina"]))[0] is None


def test_cursor_is_signed_and_expires():
    from app import cursor

    token = cursor.encode({"round": 0, "seen": ["abc"]}, now=1000)
    assert cursor.decode(token, now=1001)["seen"] == ["abc"]
    body, _, signature = token.partition(".")
    # Cambiar el contenido (p. ej. para pedir miles de anuncios) invalida la firma.
    other = cursor.encode({"round": 0, "seen": ["xyz"]}, now=1000).partition(".")[0]
    for bad in (f"{other}.{signature}", f"{body}.firma", "", "sin-punto", f"{body}.ñ"):
        with pytest.raises(cursor.CursorError):
            cursor.decode(bad, now=1001)
    with pytest.raises(cursor.CursorExpired):
        cursor.decode(token, now=1000 + cursor.TTL_S + 1)


def test_search_apify_continues_where_it_left(monkeypatch):
    """Las webs sin paginación propia vuelven a pedir lo ya visto y lo saltan; Refurbed sigue por su página."""
    import json

    import httpx

    from app import platforms as plat

    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":  # Refurbed (actor en modo API)
            params = dict(request.url.params)
            calls.append(params)
            page = int(params.get("page", 1))
            data = [{"title": f"iPhone {page}-{i}", "price": 300, "currency": "EUR",
                     "url": f"https://www.refurbed.es/p/iphone-{page}-{i}/"} for i in range(int(params["maxResults"]))]
            return httpx.Response(200, json={"ok": True, "data": data, "nextPage": page + 1, "hasMore": page < 2})
        payload = json.loads(request.content)
        calls.append(payload)
        if "maxItems" in payload:  # Milanuncios: 15 anuncios en total, el 2.º en otra moneda no cuenta
            items = [{"id": f"m{i}", "title": f"Silla {i}", "price": 20, "url": f"https://www.milanuncios.com/{i}.htm"}
                     for i in range(min(payload["maxItems"], 15))]
            return httpx.Response(200, json=items)
        # Wallapop: siempre páginas enteras de 40
        items = [{"id": f"w{i}", "title": f"Silla {i}", "price": 20, "url": f"https://es.wallapop.com/item/w{i}"}
                 for i in range(40 * payload["max_pages"])]
        return httpx.Response(200, json=items)

    platforms = load_platforms()
    profile = ProductProfile(name="Silla", category="muebles", search_queries=["silla"])

    async def run(key, **kwargs):
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await plat.search_apify(platforms[key], "silla", client, profile, **kwargs)

    mil = platforms["milanuncios"]
    first = asyncio.run(run("milanuncios"))
    assert [l.id for l in first.listings] == [f"milanuncios-m{i}" for i in range(mil.max_results)]
    assert first.offset == mil.max_results and not first.exhausted
    second = asyncio.run(run("milanuncios", offset=first.offset))
    assert calls[-1]["maxItems"] == 2 * mil.max_results
    assert [l.id for l in second.listings] == [f"milanuncios-m{i}" for i in range(mil.max_results, 15)]
    assert second.exhausted

    wall = platforms["wallapop"]
    first = asyncio.run(run("wallapop"))
    assert calls[-1]["max_pages"] == 1 and len(first.listings) == wall.max_results
    deep = asyncio.run(run("wallapop", offset=36))
    assert calls[-1]["max_pages"] == 2 and deep.listings[0].id == "wallapop-w36" and not deep.exhausted

    ref = asyncio.run(run("refurbed"))
    assert "page" not in calls[-1] and ref.page == 2 and not ref.exhausted
    ref2 = asyncio.run(run("refurbed", page=ref.page))
    assert calls[-1]["page"] == "2" and ref2.exhausted
    assert {l.id for l in ref.listings}.isdisjoint(l.id for l in ref2.listings)


def test_load_more_endpoint(monkeypatch):
    """«Ver más» en modo demo: anuncios nuevos en cada tanda, nunca repetidos, hasta el máximo de tandas."""
    import dataclasses

    from fastapi.testclient import TestClient

    from app import config, cursor, main, search

    no_keys = config.Settings(anthropic_api_key=None, apify_token=None)
    no_keys = dataclasses.replace(no_keys, max_load_more=2)
    for module in (config, ai, search, main, cursor):
        monkeypatch.setattr(module, "settings", no_keys, raising=False)
    client = TestClient(main.app)

    # Con precio máximo: las tandas de «Ver más» tampoco lo pasan (el cursor lo lleva).
    res = client.post("/api/search/text", json={"description": "Silla nórdica de madera", "max_price_eur": 120})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["max_price_eur"] == 120
    ids = {l["id"] for l in body["listings"]}
    token, rounds = body["next_cursor"], 0
    assert token
    while token:
        more = client.post("/api/search/more", json={"cursor": token})
        assert more.status_code == 200, more.text
        page = more.json()
        new_ids = {l["id"] for l in page["listings"]}
        assert not ids & new_ids, "«Ver más» no debe repetir anuncios"
        assert all(l["price_eur"] is None or l["price_eur"] <= 120 for l in page["listings"])
        ids |= new_ids
        token, rounds = page["next_cursor"], rounds + 1
    assert rounds <= 2

    assert client.post("/api/search/more", json={"cursor": "inventado.firma"}).status_code == 400
    assert client.post("/api/search/more", json={"cursor": ""}).status_code == 422


def test_max_price_reaches_each_scraper():
    """El precio máximo va a cada web a su manera (en euros enteros, hacia arriba); CeX no lo admite."""
    from app.platforms import ADAPTERS, MAX_PRICE_FIELDS, MAX_PRICE_URL_PARAMS, with_max_price

    assert with_max_price("wallapop", {"keyword": "silla"}, None) == {"keyword": "silla"}
    assert with_max_price("wallapop", {"keyword": "silla"}, 99.5) == {"keyword": "silla", "max_price": 100}
    assert with_max_price("milanuncios", {}, 120)["maxPrice"] == 120
    assert with_max_price("ebay", {}, 120)["maxPrice"] == 120
    assert with_max_price("backmarket", {}, 120)["priceTo"] == 120
    assert with_max_price("refurbed", {}, 120)["maxPrice"] == 120
    assert with_max_price("cochesnet", {"make": "Seat"}, 9000.01)["maxPrice"] == 9001

    vinted_input, _ = ADAPTERS["vinted"]
    vinted = with_max_price("vinted", vinted_input("silla nórdica", 20), 80)
    assert vinted["startUrls"][0]["url"].endswith("search_text=silla+n%C3%B3rdica&price_to=80&currency=EUR")
    facebook = with_max_price("facebook", {"startUrls": [{"url": "https://www.facebook.com/marketplace/1/search/?query=silla"}]}, 80)
    assert facebook["startUrls"][0]["url"].endswith("?query=silla&maxPrice=80")
    autoscout = with_max_price("autoscout24", {"startUrls": ["https://www.autoscout24.es/lst/seat/ibiza?atype=C"]}, 9000)
    assert autoscout["startUrls"] == ["https://www.autoscout24.es/lst/seat/ibiza?atype=C&priceto=9000"]

    for key in ("cex",):
        build_input, _ = ADAPTERS[key]
        assert build_input is not None
        payload = build_input("iphone 13", 10)
        assert with_max_price(key, payload, 300) == payload
    # Toda web con scraper está en una de las tres listas: si se añade una, hay que decidir qué hacer con el precio.
    assert set(ADAPTERS) == set(MAX_PRICE_FIELDS) | set(MAX_PRICE_URL_PARAMS) | {"cex"}


def test_search_respects_max_price(monkeypatch):
    """Lo que pasa del precio máximo no cuenta y, si quedan pocos anuncios, se prueba la siguiente búsqueda."""
    import httpx

    from app import config, search
    from app.platforms import Batch
    from app.search import within_budget

    item = lambda i, price: Listing(id=str(i), platform="wallapop", title="Silla", price_eur=price, url=f"https://x/{i}")
    assert [l.id for l in within_budget([item(1, 50), item(2, 101), item(3, None), item(4, 100)], 100)] == ["1", "3", "4"]
    assert len(within_budget([item(1, 50), item(2, 101)], None)) == 2

    calls = []

    async def fake_apify(platform, query, client, profile=None, offset=0, page=None, max_price=None, city=None):
        calls.append((query, max_price))
        prices = [50, 200, 300] if query == "silla nordica" else [60, 70]
        return Batch([item(f"{query}-{n}", price) for n, price in enumerate(prices)], offset=len(prices))

    monkeypatch.setattr(search, "search_apify", fake_apify)
    monkeypatch.setattr(search, "settings", config.Settings(apify_token="x", force_demo=False))
    platform = load_platforms()["wallapop"]
    profile = ProductProfile(name="Silla", category="muebles", search_queries=["silla nordica", "silla madera"])

    async def go():
        async with httpx.AsyncClient() as client:
            return await search._search_platform(platform, profile, client, 100)

    listings, status, state = asyncio.run(go())
    assert calls == [("silla nordica", 100), ("silla madera", 100)]
    assert sorted(l.price_eur for l in listings) == [50, 60, 70]
    assert status.count == 3
    # «Ver más» seguirá por la última búsqueda probada, donde se quedó (el precio máximo va en el cursor).
    assert state == {"key": "wallapop", "query": "silla madera", "offset": 2, "page": None}



# ---------------------------------------------------------------------------
# Precio nuevo buscado en internet
# ---------------------------------------------------------------------------


def test_parse_price_answer():
    seen = {"amazon.es", "pccomponentes.com"}
    texto = "He mirado varias tiendas.\nPRECIO: 1.299,00 € | https://www.amazon.es/dp/B0TEST?th=1"
    price = ai.parse_price_answer(texto, seen)
    assert price is not None
    assert price.price_eur == 1299.0
    assert price.source_url == "https://www.amazon.es/dp/B0TEST?th=1"
    assert price.source_name == "amazon.es"
    # Vale la última línea, y el punto final no es parte de la URL.
    assert ai.parse_price_answer("PRECIO: 10 | https://amazon.es/a\nPRECIO: 349.99 | https://pccomponentes.com/x.", seen).price_eur == 349.99
    assert ai.parse_price_answer("PRECIO: ninguno", seen) is None
    assert ai.parse_price_answer("No lo he encontrado.", seen) is None
    # Una fuente que no salió en la búsqueda (inventada) no vale.
    assert ai.parse_price_answer("PRECIO: 299 | https://tienda-inventada.es/p", seen) is None
    assert ai.parse_price_answer("PRECIO: 0 | https://amazon.es/p", seen) is None


def test_wants_price_search(monkeypatch):
    from app import config

    monkeypatch.setattr(ai, "settings", config.Settings(anthropic_api_key="sk-ant-test"))
    phone = ProductProfile(name="iPhone 13", brand="Apple", model="iPhone 13", category="móviles", search_queries=["iphone 13"])
    assert ai.wants_price_search(phone)
    assert not ai.wants_price_search(phone.model_copy(update={"new_price_eur": 699.0}))
    assert not ai.wants_price_search(phone.model_copy(update={"model": None}))
    # Con enlace de tienda el producto ya es concreto: se busca aunque falten la marca o el modelo.
    assert ai.wants_price_search(phone.model_copy(update={"brand": None, "model": None}), "https://tienda.es/p/1")
    assert not ai.wants_price_search(phone.model_copy(update={"category_group": "motor"}), "https://tienda.es/p/1")
    assert not ai.wants_price_search(phone.model_copy(update={"category_group": "motor"}))
    monkeypatch.setattr(ai, "settings", config.Settings(anthropic_api_key="sk-ant-test", price_search_enabled=False))
    assert not ai.wants_price_search(phone)
    monkeypatch.setattr(ai, "settings", config.Settings(anthropic_api_key=None))
    assert not ai.wants_price_search(phone)


def test_estimated_price_does_not_discard():
    from app.search import apply_estimated_savings

    item = lambda i, price: Listing(id=str(i), platform="wallapop", title="Móvil", price_eur=price, url=f"https://x/{i}")
    listings = apply_estimated_savings([item(1, 300), item(2, 500), item(3, 20), item(4, None)], 400)
    assert [l.id for l in listings] == ["1", "2", "3", "4"], "un precio estimado no descarta anuncios"
    assert listings[0].savings_eur == 100 and listings[0].savings_pct == 25
    assert all(l.savings_pct is None for l in listings[1:])
    assert apply_estimated_savings([item(1, 300)], None)[0].savings_pct is None


class _Block:
    def __init__(self, type, text="", citations=None, data=None):
        self.type, self.text, self.citations, self._data = type, text, citations, data or {}

    def model_dump(self, mode="python"):
        return {"type": self.type, **self._data}


class _Response:
    def __init__(self, content, stop_reason, container=None):
        self.content, self.stop_reason = content, stop_reason
        self.container = type("C", (), {"id": container})() if container else None


def test_find_new_price_resumes_paused_turn(monkeypatch):
    """La búsqueda web puede pausarse (pause_turn): se retoma con el mismo contenedor y se lee el precio."""
    from app import config

    monkeypatch.setattr(ai, "settings", config.Settings(anthropic_api_key="sk-ant-test", claude_model="claude-haiku-5-5"))
    responses = [
        _Response(
            [_Block("web_search_tool_result", data={"content": [{"url": "https://www.mediamarkt.es/es/product/x.html"}]})],
            "pause_turn",
            container="cont_1",
        ),
        _Response([_Block("text", "Lo venden en MediaMarkt.\nPRECIO: 329,00 € | https://www.mediamarkt.es/es/product/x.html")], "end_turn"),
    ]
    calls = []

    class FakeMessages:
        async def create(self, **kwargs):
            calls.append(kwargs)
            return responses[len(calls) - 1]

    fake = type("Client", (), {"beta": type("Beta", (), {"messages": FakeMessages()})()})()
    monkeypatch.setattr(ai, "_get_client", lambda: fake)
    profile = ProductProfile(
        name="Nintendo Switch OLED", brand="Nintendo", model="Switch OLED", category="consolas", search_queries=["switch oled"]
    )
    price = asyncio.run(ai.find_new_price(profile))
    assert price is not None and price.price_eur == 329.0 and price.source_name == "mediamarkt.es"
    assert len(calls) == 2
    assert calls[0]["tools"][0]["type"] == "web_search_20260318"
    assert "container" not in calls[0] and calls[1]["container"] == "cont_1"
    assert calls[1]["messages"][-1]["role"] == "assistant"

    async def boom(**kwargs):
        raise RuntimeError("sin crédito")

    FakeMessages.create = lambda self, **kwargs: boom()
    assert asyncio.run(ai.find_new_price(profile)) is None, "si falla, no hay precio (sin error)"


def test_search_uses_estimated_price(monkeypatch):
    """Con precio encontrado en internet: sale en la respuesta, da el ahorro y «Ver más» lo sigue usando."""
    from fastapi.testclient import TestClient

    from app import config, cursor, main, search
    from app.schemas import EstimatedPrice

    keys = config.Settings(anthropic_api_key="sk-ant-test", apify_token=None)
    for module in (config, ai, search, main, cursor):
        monkeypatch.setattr(module, "settings", keys, raising=False)

    async def fake_analyze(description):
        return ProductProfile(
            name="Nintendo Switch OLED", brand="Nintendo", model="Switch OLED", category="consolas",
            category_group="electronica", search_queries=["nintendo switch oled", "nintendo switch"],
        )

    async def fake_price(profile, source_url=None):
        return EstimatedPrice(price_eur=estimated, source_url="https://www.amazon.es/dp/X", source_name="amazon.es")

    async def boom(*args, **kwargs):
        raise RuntimeError("sin crédito")

    monkeypatch.setattr(ai, "analyze_text", fake_analyze)
    monkeypatch.setattr(ai, "find_new_price", fake_price)
    monkeypatch.setattr(ai, "_score_with_claude", boom)
    client = TestClient(main.app)

    def has_savings_if_in_range(listing):
        price = listing["price_eur"]
        in_range = price is not None and estimated * 0.1 <= price <= estimated
        return (listing["savings_pct"] is not None) == in_range

    # Los anuncios de la demo van de unos 20 € a unos 400 €: unos entran en el rango y otros no.
    estimated = 500.0
    body = client.post("/api/search/text", json={"description": "Nintendo Switch OLED"}).json()
    assert body["product"]["new_price_eur"] is None
    assert body["estimated_new_price"]["source_name"] == "amazon.es"
    assert body["listings"] and all(has_savings_if_in_range(l) for l in body["listings"])
    assert any(l["savings_pct"] is not None for l in body["listings"])
    assert body["best_savings_pct"] == max(l["savings_pct"] for l in body["listings"] if l["savings_pct"] is not None)
    assert body["next_cursor"]
    more = client.post("/api/search/more", json={"cursor": body["next_cursor"]}).json()
    assert all(has_savings_if_in_range(l) for l in more["listings"])


def test_find_new_price_opens_store_page_first(monkeypatch):
    """En la búsqueda por enlace, Claude puede abrir la página de la tienda (web_fetch) y usarla como fuente."""
    from app import config

    monkeypatch.setattr(ai, "settings", config.Settings(anthropic_api_key="sk-ant-test", claude_model="claude-haiku-5-5"))
    url = "https://www.zara.com/es/es/abrigo-lana-p0123.html"
    calls = []

    class FakeMessages:
        async def create(self, **kwargs):
            calls.append(kwargs)
            return _Response(
                [
                    _Block("web_fetch_tool_result", data={"content": {"url": url}}),
                    _Block("text", f"Precio en la tienda.\nPRECIO: 89,95 € | {url}"),
                ],
                "end_turn",
            )

    monkeypatch.setattr(ai, "_get_client", lambda: type("C", (), {"beta": type("B", (), {"messages": FakeMessages()})()})())
    profile = ProductProfile(name="Abrigo de lana", category="ropa", category_group="moda", search_queries=["abrigo lana"])
    price = asyncio.run(ai.find_new_price(profile, url))
    assert price is not None and price.price_eur == 89.95 and price.source_name == "zara.com"
    assert [t["name"] for t in calls[0]["tools"]] == ["web_fetch", "web_search"]
    assert url in calls[0]["messages"][0]["content"]
    # Sin enlace ni marca y modelo, no se busca (ni se llama a Claude).
    assert asyncio.run(ai.find_new_price(profile)) is None and len(calls) == 1


def test_facebook_needs_a_known_city(monkeypatch):
    """Facebook Marketplace busca alrededor de la ciudad elegida, por su identificador; sin ciudad no se consulta."""
    import json

    import httpx

    from app import platforms as plat
    from app.cities import CITIES, facebook_city_id
    from app.search import _wanted

    assert facebook_city_id("sevilla") == "111812165504902"
    # Solo claves de la lista: nada que el usuario escriba llega a la URL de Facebook.
    assert facebook_city_id(None) is None and facebook_city_id("") is None
    assert facebook_city_id("../../evil") is None and facebook_city_id("Sevilla") is None
    assert all(c.facebook_id is None or c.facebook_id.isdigit() for c in CITIES.values())
    # Ciudad que se puede elegir pero que Facebook no tiene (sin identificador): no se busca en Facebook.
    assert "soria" in CITIES and facebook_city_id("soria") is None

    platforms = load_platforms()
    fb = platforms["facebook"]
    profile = ProductProfile(name="Silla", category="muebles", search_queries=["silla"])
    assert fb.needs_city and fb.memory_mb
    assert _wanted(fb, profile, "madrid") and not _wanted(fb, profile, None) and not _wanted(fb, profile, "atlantis")
    assert not _wanted(fb, profile, "soria")
    assert _wanted(platforms["wallapop"], profile, None)

    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        calls.append((request.url, payload))
        return httpx.Response(200, json=[])

    async def run(city, max_price=None):
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await plat.search_apify(fb, "silla nórdica", client, profile, max_price=max_price, city=city)

    assert asyncio.run(run(None)).exhausted and not calls  # sin ciudad, ni se llama a Apify
    assert asyncio.run(run("soria")).exhausted and not calls  # ni con una ciudad que Facebook no tiene
    asyncio.run(run("valencia", max_price=59.9))
    url, payload = calls[-1]
    assert "memory=1024" in str(url)
    assert payload["startUrls"] == [{
        "url": "https://www.facebook.com/marketplace/271963079548530/search/?query=silla+n%C3%B3rdica&maxPrice=60"
    }]
    assert payload["resultsLimit"] == fb.max_results and payload["includeListingDetails"] is False


def test_normalize_facebook():
    def item(**extra):
        return {
            "id": "123", "listingUrl": "https://www.facebook.com/marketplace/item/123",
            "marketplace_listing_title": "Silla nórdica",
            "listing_price": {"amount": "45.00", "formatted_amount": "45 €"},
            "primary_listing_photo": {"photo_image_url": "https://scontent.xx.fbcdn.net/silla.jpg"},
            "location": {"reverse_geocode": {"city": "Getafe", "state": "MD"}},
            "marketplace_listing_seller": {"name": "Nombre Apellido"},
            "is_sold": False, "is_pending": False, **extra,
        }

    items = [
        item(),
        item(id="sold", is_sold=True),
        item(id="pending", is_pending=True),
        item(id="usd", listing_price={"amount": "215.00", "formatted_amount": "$215"}),
        item(id="free", listing_price={"amount": "0.00", "formatted_amount": "GRATIS"}),
    ]
    listings = normalize_items("facebook", items, 10)
    assert [l.id for l in listings] == ["facebook-123", "facebook-free"]
    assert listings[1].price_eur is None  # sin precio, como los demás anuncios gratis
    fb = listings[0]
    assert fb.title == "Silla nórdica" and fb.price_eur == 45 and fb.location == "Getafe"
    assert fb.url == "https://www.facebook.com/marketplace/item/123"
    assert fb.image == "https://scontent.xx.fbcdn.net/silla.jpg"
    assert "Apellido" not in fb.model_dump_json()  # el vendedor no se guarda


def test_cursor_keeps_city(monkeypatch):
    """La ciudad viaja en el cursor: «Ver más» sigue buscando en Facebook alrededor de ella."""
    import dataclasses

    from fastapi.testclient import TestClient

    from app import config, cursor, main, search

    no_keys = dataclasses.replace(config.Settings(anthropic_api_key=None, apify_token=None), max_load_more=3)
    for module in (config, ai, search, main, cursor):
        monkeypatch.setattr(module, "settings", no_keys, raising=False)
    client = TestClient(main.app)

    without = client.post("/api/search/text", json={"description": "Silla nórdica de madera"}).json()
    assert "facebook" not in {l["platform"] for l in without["listings"]}

    body = client.post("/api/search/text", json={"description": "Silla nórdica de madera", "city": "bilbao"}).json()
    assert "facebook" in {l["platform"] for l in body["listings"]}
    assert cursor.decode(body["next_cursor"])["city"] == "bilbao"
    unknown = client.post("/api/search/text", json={"description": "Silla nórdica de madera", "city": "atlantis"})
    assert unknown.status_code == 200 and "facebook" not in {l["platform"] for l in unknown.json()["listings"]}
    no_facebook = client.post("/api/search/text", json={"description": "Silla nórdica de madera", "city": "soria"})
    assert no_facebook.status_code == 200 and "facebook" not in {l["platform"] for l in no_facebook.json()["listings"]}
    assert no_facebook.json()["listings"], "las demás webs se buscan igual"
    assert client.post("/api/search/text", json={"description": "Silla", "city": "x" * 41}).status_code == 422


def test_frontend_cities_match_backend():
    """El selector de ciudad del frontend ofrece las mismas ciudades que el backend, y marca igual las que no tienen
    Facebook Marketplace (para avisar al usuario)."""
    import re
    from pathlib import Path

    from app.cities import CITIES

    source = Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "cities.ts"
    if not source.exists():  # el backend se puede desplegar sin el frontend al lado
        pytest.skip("No está el frontend")
    entries = re.findall(r'\{ key: "([^"]+)", name: "[^"]+"(, facebook: false)? \}',
                         source.read_text(encoding="utf-8"))
    assert entries and sorted(key for key, _ in entries) == sorted(CITIES)
    without = {key for key, flag in entries if flag}
    assert without == {key for key, city in CITIES.items() if city.facebook_id is None}


def test_city_reaches_local_platforms():
    """Con ciudad, las webs de anuncios entre particulares buscan alrededor de ella, cada una a su manera; las que
    envían a toda España se buscan igual. Sin ciudad (o con una que no está en la lista), nada cambia."""
    import re

    from app.cities import CITIES, LOCAL_RADIUS_KM
    from app.platforms import ADAPTERS, CITY_INPUTS, LOCATION_INPUTS, LOCATION_URL_PARAMS, NATIONWIDE, with_location

    assert with_location("wallapop", {"keyword": "silla"}, None) == {"keyword": "silla"}
    assert with_location("wallapop", {"keyword": "silla"}, "atlantis") == {"keyword": "silla"}
    assert with_location("wallapop", {"keyword": "silla"}, "sevilla") == {
        "keyword": "silla", "latitude": "37.3891", "longitude": "-5.9845", "distance_in_km": LOCAL_RADIUS_KM,
    }
    assert with_location("milanuncios", {}, "bilbao") == {"province": "vizcaya"}
    # Una ciudad sin Facebook busca igual alrededor de ella en las demás webs.
    assert with_location("milanuncios", {}, "soria") == {"province": "soria"}
    assert with_location("cochesnet", {"make": "Seat"}, "madrid") == {
        "make": "Seat", "postalCode": "28013", "radiusKm": LOCAL_RADIUS_KM,
    }
    autoscout = with_location("autoscout24", {"startUrls": ["https://www.autoscout24.es/lst/seat/ibiza?atype=C"]}, "vigo")
    assert autoscout["startUrls"] == [f"https://www.autoscout24.es/lst/seat/ibiza?atype=C&zip=36201&zipr={LOCAL_RADIUS_KM}"]
    for key in NATIONWIDE:
        assert with_location(key, {"q": "x"}, "madrid") == {"q": "x"}
    # Toda web con scraper está decidida: busca por ciudad o en toda España.
    assert set(ADAPTERS) == set(LOCATION_INPUTS) | set(LOCATION_URL_PARAMS) | set(CITY_INPUTS) | NATIONWIDE

    for key, city in CITIES.items():
        assert re.fullmatch(r"\d{5}", city.postal_code), key
        assert re.fullmatch(r"[a-z_]+", city.province), key
        assert 27 < city.lat < 44 and -19 < city.lon < 5, key  # en España, Canarias incluidas


def test_locate_spanish_places():
    """Los municipios se encuentran en cualquiera de sus lenguas y sin tildes; si el nombre es ambiguo, no se sitúan."""
    from app.geo import distance_km, locate, place_key

    assert place_key("Cornellà de Llobregat") == "cornella de llobregat"
    assert locate("Borriana") == locate("Burriana") is not None
    assert locate("Eivissa") == locate("Ibiza") is not None
    assert locate("Donostia", "59") == locate("San Sebastián", "59") is not None
    assert locate("Getafe", "29") is not None  # municipio y núcleo a pocos km: el mismo sitio
    assert locate("Las Arenas", "59") is None  # barrio de Getxo; la Las Arenas que hay es de Cantabria
    assert locate("Atlántida") is None and locate(None) is None
    madrid, barcelona = locate("Madrid", "29"), locate("Barcelona", "56")
    assert 490 < distance_km(madrid, barcelona) < 520


def test_facebook_far_listings_dropped():
    """Facebook rellena con anuncios lejanos cuando hay pocos cerca: se descartan los que pasan de FACEBOOK_MAX_KM,
    pero cuentan como leídos (para «Ver más»). Los que no se pueden situar se quedan."""
    import json

    import httpx

    from app import platforms as plat

    def item(i, city, state, page=""):
        return {
            "id": str(i), "listingUrl": f"https://www.facebook.com/marketplace/item/{i}", "marketplace_listing_title": "Mazda 3",
            "listing_price": {"amount": "4000.00", "formatted_amount": "4000 €"},
            "location": {"reverse_geocode": {"city": city, "state": state, "city_page": {"display_name": page}}},
        }

    raw = [
        item(1, "Barcelona", "CT", "Barcelona, Spain"),
        item(2, "Zaragoza", "AR", "Zaragoza, Spain"),
        item(3, "Calvià", "IB", "SANTA PONÇA"),
        item(4, "Viladecans", "CT", "Viladecáns, Cataluna, Spain"),
        item(5, "Un pueblo inventado", "CT"),  # no se sabe dónde está: se queda
        item(6, "Lleida", "CT", "Lleida"),
        item(7, "Blanes", "CT", "Blanes"),
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=raw[: json.loads(request.content)["resultsLimit"]])

    profile = ProductProfile(name="Mazda 3", category="coches", category_group="motor", search_queries=["mazda 3"])
    fb = load_platforms()["facebook"]

    async def run(city, offset=0):
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await plat.search_apify(fb, "mazda 3", client, profile, offset=offset, city=city)

    batch = asyncio.run(run("barcelona"))
    assert [l.id for l in batch.listings] == ["facebook-1", "facebook-4", "facebook-5", "facebook-7"]
    assert batch.offset == 7  # los descartados también cuentan como leídos
    # Con Zaragoza, al revés: solo el de Zaragoza (y el que no se puede situar).
    assert [l.id for l in asyncio.run(run("zaragoza")).listings] == ["facebook-2", "facebook-5"]
