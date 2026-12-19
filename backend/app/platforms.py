"""Búsqueda en las plataformas de segunda mano (Apify) y enlaces directos para las demás."""

from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Awaitable, Callable, Literal
from urllib.parse import quote, quote_plus, urlsplit

import httpx

from .config import settings
from .product_page import parse_price
from .cities import FACEBOOK_MAX_KM, LOCAL_RADIUS_KM, City, facebook_city_id, get_city
from .geo import FACEBOOK_REGIONS, distance_km, locate
from .schemas import Listing, PlatformLink, ProductProfile

log = logging.getLogger("alter.platforms")

APIFY_RUN_URL = "https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items"


@dataclass(frozen=True)
class Platform:
    key: str
    name: str
    type: str  # "apify" (actor normal) | "apify_standby" (actor que funciona como API) | "link"
    priority: int
    sponsored: bool
    color: str
    actor: str | None = None
    max_results: int = 10
    search_url: str | None = None
    categories: tuple[str, ...] = ("general",)
    standby_url: str | None = None
    memory_mb: int | None = None
    # Webs de vehículos: solo se consultan si el producto es uno de estos («car», «moto»).
    vehicles: tuple[str, ...] = ()
    # Webs generales que no venden vehículos (Vinted): no se consultan si el producto es un coche o una moto.
    skip_vehicles: bool = False
    # Tope de gasto por búsqueda en los actores que cobran por resultado (dólares).
    max_charge_usd: float | None = None
    # Webs que buscan alrededor de una ciudad (Facebook Marketplace): solo se consultan si el usuario la elige.
    needs_city: bool = False

    @property
    def searchable(self) -> bool:
        """True si Alter descarga sus anuncios (y no solo enlaza su búsqueda)."""
        return self.type in ("apify", "apify_standby")

    @property
    def uses_profile(self) -> bool:
        """True si su búsqueda se arma con la ficha del producto (marca y modelo) y no con el texto."""
        return self.key in PROFILE_INPUTS

    def applies_to(self, category_group: str) -> bool:
        return "general" in self.categories or category_group in self.categories

    def applies_to_profile(self, profile: ProductProfile) -> bool:
        """Si hay que consultarla para este producto."""
        if self.vehicles:
            return vehicle_kind(profile) in self.vehicles
        if self.skip_vehicles and vehicle_kind(profile) is not None:
            return False
        return self.applies_to(profile.category_group)


@lru_cache
def load_platforms() -> dict[str, Platform]:
    data = json.loads(settings.platforms_file.read_text(encoding="utf-8"))
    platforms = {}
    for key, cfg in data["platforms"].items():
        platforms[key] = Platform(
            key=key,
            name=cfg["name"],
            type=cfg["type"],
            priority=int(cfg.get("priority", 0)),
            sponsored=bool(cfg.get("sponsored", False)),
            color=cfg.get("color", "#6C3CE1"),
            actor=cfg.get("actor"),
            max_results=int(cfg.get("max_results", settings.max_results_per_platform)),
            search_url=cfg.get("search_url"),
            categories=tuple(cfg.get("categories", ["general"])),
            standby_url=cfg.get("standby_url"),
            memory_mb=cfg.get("memory_mb"),
            vehicles=tuple(cfg.get("vehicles", [])),
            skip_vehicles=bool(cfg.get("skip_vehicles", False)),
            max_charge_usd=cfg.get("max_charge_usd"),
            needs_city=bool(cfg.get("needs_city", False)),
        )
    return platforms


# ---------------------------------------------------------------------------
# Vehículos: si el producto es un coche o una moto (y no un recambio)
# ---------------------------------------------------------------------------

def _plain(text: str) -> str:
    """Minúsculas y sin tildes, para comparar palabras."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


_PARTS = re.compile(
    r"\b(neumatic\w*|llantas?|recambios?|piezas?|cascos?|accesorios?|baterias?|aceites?|guantes|chaquetas?|"
    r"maletas?|baul\w*|cadenas?|escapes?|faros?|retrovisor\w*|alfombrill\w*|fundas?|portabicis|cofres?|bacas?)\b"
)
_MOTO = re.compile(r"\b(motos?|motocicletas?|scooters?|maxiscooters?|ciclomotor\w*|quads?|motocross)\b")
_CAR = re.compile(
    r"\b(coches?|automovil\w*|turismos?|todoterrenos?|suv|furgonet\w*|monovolumen\w*|berlinas?|utilitarios?|"
    r"vehiculos?|4x4|pick-?ups?|descapotables?|autocaravan\w*|camper\w*)\b"
)
# Marcas que solo hacen motos: si la IA no dice «moto», la marca lo delata.
_MOTO_BRANDS = {
    "yamaha", "kawasaki", "ducati", "ktm", "harley-davidson", "harley davidson", "triumph", "aprilia", "vespa",
    "piaggio", "royal enfield", "mv agusta", "moto guzzi", "benelli", "kymco", "sym", "derbi", "rieju", "bultaco",
    "zontes", "voge", "cfmoto", "husqvarna", "gasgas", "bmw motorrad",
}


def vehicle_kind(profile: ProductProfile) -> Literal["car", "moto"] | None:
    """«car» o «moto» si el producto es un vehículo; None si es otra cosa (recambios, ropa de moto…)."""
    if profile.category_group != "motor":
        return None
    text = _plain(" ".join([profile.category, profile.name, *profile.search_queries]))
    if _PARTS.search(text):
        return None
    brand = _plain(profile.brand or "")
    if _MOTO.search(text) or brand in _MOTO_BRANDS:
        return "moto"
    if _CAR.search(text) or (brand and profile.model):
        return "car"
    return None


# ---------------------------------------------------------------------------
# Entrada de cada actor de Apify
# ---------------------------------------------------------------------------

def _pages(limit: int, per_page: int, most: int = 10) -> int:
    """Páginas de la web que hay que recorrer para llegar a `limit` anuncios."""
    return max(1, min(most, math.ceil(limit / per_page)))


def _input_wallapop(query: str, limit: int) -> dict:
    # El actor no tiene tope de anuncios: devuelve páginas enteras de 40 (y se cobran todas).
    return {"keyword": query, "order_by": "most_relevance", "max_pages": _pages(limit, 40)}


def _input_milanuncios(query: str, limit: int) -> dict:
    return {
        "keywords": query,
        "maxItems": limit,
        "maxPages": _pages(limit, 40),
        "fetchDetails": False,
        "stripSellerPII": True,
    }


def _input_vinted(query: str, limit: int) -> dict:
    # Con la URL de vinted.es los resultados son de España; con "keywords" a veces llegaban de otros países.
    url = f"https://www.vinted.es/catalog?search_text={quote_plus(query)}"
    return {"startUrls": [{"url": url}], "maxProducts": limit}


def _input_ebay(query: str, limit: int) -> dict:
    return {
        "searchQuery": query,
        "marketplace": "ebay.es",
        "mode": "active",
        "condition": "used",
        "maxItems": limit,
        "detailedItems": False,
        "includeLegacyFields": False,
        "includeSummary": False,
    }


def _input_backmarket(query: str, limit: int) -> dict:
    return {"searchText": query, "country": "es", "maxItems": limit}


def _input_facebook(query: str, limit: int, city_id: str) -> dict:
    # La ciudad va por su identificador numérico (cities.py): con un nombre que Facebook no reconoce, busca en
    # otra ciudad sin avisar. Los detalles de cada anuncio (estado, descripción) duplican el precio: no se piden.
    return {
        "startUrls": [{"url": f"https://www.facebook.com/marketplace/{city_id}/search/?query={quote_plus(query)}"}],
        "resultsLimit": limit,
        "includeListingDetails": False,
    }


def _input_cex(query: str, limit: int) -> dict:
    return {
        "country_code": "es",
        "search_input": query,
        "max_items": limit,
        "include_trade_values": False,
        "include_stock_status": True,
    }


def _params_refurbed(query: str, limit: int) -> dict:
    return {"query": query, "country": "es", "maxResults": limit}


# Webs de vehículos: buscan por marca y modelo (de la ficha del producto), no por texto libre.

_FUELS = {
    "gasolina": r"gasolina",
    "diesel": r"diesel|tdi|gtd|hdi|dci|crdi|jtd",
    "electrico": r"electric[oa]s?",
    "hibrido": r"hibrid[oa]s?",
    "glp": r"glp",
}
_YEAR = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")


def vehicle_filters(profile: ProductProfile) -> tuple[str | None, int | None]:
    """Combustible y año mínimo si la ficha los menciona («gasolina», «2019 o más nuevo»).
    Sirven para afinar Coches.net y AutoScout24, que no buscan por texto libre (p. ej. la versión «GTI»)."""
    text = _plain(" ".join([profile.name, *profile.key_features, *profile.search_queries]))
    fuels = [fuel for fuel, pattern in _FUELS.items() if re.search(rf"\b({pattern})\b", text)]
    years = [int(y) for y in _YEAR.findall(text)]
    return (fuels[0] if len(fuels) == 1 else None), (min(years) if years else None)


async def _input_cochesnet(profile: ProductProfile, limit: int, client: httpx.AsyncClient) -> dict | None:
    """Coches.net filtra por marca y modelo con sus nombres en español; si no reconoce el modelo, busca en
    toda la marca, y si es una versión («Golf GTI») se queda con el modelo («Golf»). Sin marca no se busca:
    saldría todo el catálogo."""
    if not profile.brand:
        return None
    data: dict = {
        "make": profile.brand.strip(),
        "maxItems": limit,
        # Coches.net pide a los scrapers no pasar de la página 6 (unos 35 anuncios por página).
        "maxPages": _pages(limit, 35, most=6),
        "stripSellerPII": True,
    }
    if profile.model:
        data["model"] = profile.model.strip()
    fuel, min_year = vehicle_filters(profile)
    if fuel:
        data["fuel"] = fuel
    if min_year:
        data["minYear"] = min_year
    return data


AUTOSCOUT_BASE = "https://www.autoscout24.es"
_BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _plain(text)).strip("-")


def _model_slugs(model: str) -> list[str]:
    """Formas en que AutoScout24 puede llamar a un modelo: «Clase A» → «a-class», «Z900» → «z-900»…"""
    base = _slug(model)
    candidates = [base]
    if m := re.fullmatch(r"clase-([a-z0-9]+)(?:-.*)?", base):
        candidates.append(f"{m.group(1)}-class")
    if m := re.fullmatch(r"serie-([a-z0-9]+)(?:-.*)?", base):
        candidates.append(f"{m.group(1)}-series")
    candidates.append(re.sub(r"([a-z])(\d)", r"\1-\2", base))
    if "-" in base:
        candidates.append(base.split("-")[0])  # «golf-gti-performance» → «golf»
    return [c for i, c in enumerate(candidates) if c and c not in candidates[:i]]


async def _autoscout_page(url: str, client: httpx.AsyncClient) -> str | None:
    """La URL final si la búsqueda existe en AutoScout24 y sigue siendo de ese modelo; None si no.
    Si la web no responde, se da por buena: mejor intentarlo que perder la web."""
    try:
        resp = await client.get(url, headers={"User-Agent": _BROWSER_UA}, follow_redirects=True, timeout=8)
    except httpx.HTTPError:
        return url
    if resp.status_code == 404:
        return None
    if resp.status_code != 200:
        return url
    # Con algunos modelos que no conoce, AutoScout24 redirige a la marca entera (/lst/marca).
    parts = [p for p in urlsplit(str(resp.url)).path.split("/") if p]
    return str(resp.url) if len(parts) >= 3 else None


async def _input_autoscout24(profile: ProductProfile, limit: int, client: httpx.AsyncClient) -> dict | None:
    """AutoScout24 busca por URL (/lst/marca/modelo). Solo coches (atype=C) de España (cy=E) y usados
    (ustate=U): el actor no entiende las URL de motos (/lst-moto/…) y no devuelve nada con ellas."""
    if not profile.brand:
        return None
    prefix = "lst"
    query = "atype=C&cy=E&ustate=U&sort=standard&desc=0"
    _, min_year = vehicle_filters(profile)
    if min_year:
        query += f"&fregfrom={min_year}"
    make = _slug(profile.brand)
    url = None
    for model in _model_slugs(profile.model) if profile.model else []:
        url = await _autoscout_page(f"{AUTOSCOUT_BASE}/{prefix}/{make}/{model}?{query}", client)
        if url:
            break
    # Sin modelo (o si AutoScout24 no lo conoce), la marca entera; como hace Coches.net.
    url = url or f"{AUTOSCOUT_BASE}/{prefix}/{make}?{query}"
    return {"startUrls": [url], "resultLimitPerThread": limit, "reviewLimit": 0, "lightningMode": True}


# ---------------------------------------------------------------------------
# Normalización de la salida de cada actor
# ---------------------------------------------------------------------------

def _first(value: Any) -> Any:
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _image(value: Any) -> str | None:
    value = _first(value)
    if isinstance(value, dict):
        value = value.get("url") or value.get("full_size_url") or value.get("src")
    return value if isinstance(value, str) and value.startswith("http") else None


def _norm_wallapop(item: dict) -> Listing | None:
    loc = item.get("location") or {}
    return Listing(
        id=f"wallapop-{item.get('id')}",
        platform="wallapop",
        title=item.get("title") or "",
        price_eur=parse_price(item.get("price")),
        url=item.get("url") or "",
        image=_image(item.get("image") or item.get("images")),
        location=", ".join(filter(None, [loc.get("city"), loc.get("region")])) or None,
    )


def _norm_facebook(item: dict) -> Listing | None:
    # Fuera lo vendido o reservado. Los datos del vendedor (nombre, perfil) no se leen.
    if item.get("is_sold") or item.get("is_pending") or item.get("is_hidden"):
        return None
    price = item.get("listing_price") or {}
    amount = price.get("formatted_amount") or ""
    # Algún vendedor pone el precio en otra moneda («$215»): no se puede comparar. «Gratis» no lleva cifra.
    if any(c.isdigit() for c in amount) and "€" not in amount and "EUR" not in amount:
        return None
    photo = item.get("primary_listing_photo") or {}
    city = ((item.get("location") or {}).get("reverse_geocode") or {}).get("city")
    return Listing(
        id=f"facebook-{item.get('id')}",
        platform="facebook",
        title=item.get("marketplace_listing_title") or item.get("custom_title") or "",
        price_eur=parse_price(price.get("amount")),
        url=item.get("listingUrl") or "",
        image=_image(photo.get("photo_image_url") or (photo.get("image") or {}).get("uri")),
        location=city or None,
    )


def facebook_is_near(item: dict, city: City) -> bool:
    """Si un anuncio de Facebook está a menos de FACEBOOK_MAX_KM de la ciudad elegida. Facebook rellena con
    anuncios lejanos cuando hay pocos cerca. Si no se sabe dónde está, se queda: mejor un anuncio de más que
    perder uno cercano."""
    geo = (item.get("location") or {}).get("reverse_geocode") or {}
    state = geo.get("state") or ""
    if state and state not in FACEBOOK_REGIONS:
        return True  # fuera de España (Portugal, junto a Galicia): no se puede situar
    region = FACEBOOK_REGIONS.get(state)
    page = ((geo.get("city_page") or {}).get("display_name") or "").split(",")[0]
    where = locate(geo.get("city"), region) or locate(page, region)
    return where is None or distance_km(where, (city.lat, city.lon)) <= FACEBOOK_MAX_KM


def _milanuncios_image(url: str | None) -> str | None:
    """El scraper da la URL sin tamaño y Milanuncios responde 404: hay que pedir un 'rule'."""
    if url and "images.milanuncios.com" in url and "rule=" not in url:
        return f"{url}{'&' if '?' in url else '?'}rule=detail_640x480"
    return url


def _norm_milanuncios(item: dict) -> Listing | None:
    return Listing(
        id=f"milanuncios-{item.get('id')}",
        platform="milanuncios",
        title=item.get("title") or "",
        price_eur=parse_price(item.get("price")),
        url=item.get("url") or "",
        image=_milanuncios_image(_image(item.get("images"))),
        location=", ".join(filter(None, [item.get("cityName"), item.get("provinceName")])) or None,
    )


def _norm_vinted(item: dict) -> Listing | None:
    price = item.get("price")
    if isinstance(price, dict):
        price = price.get("amount")
    return Listing(
        id=f"vinted-{item.get('id')}",
        platform="vinted",
        title=" · ".join(filter(None, [item.get("title"), item.get("brand_title")])),
        price_eur=parse_price(price),
        url=item.get("url") or "",
        image=_image(item.get("photo") or item.get("photos")),
        condition=item.get("status"),
    )


def _norm_ebay(item: dict) -> Listing | None:
    if item.get("_analytics") or item.get("_searchMeta"):
        return None
    currency = (item.get("currency") or "EUR").upper()
    if currency not in {"EUR", "€"}:
        return None  # evitamos comparar precios en otra moneda
    return Listing(
        id=f"ebay-{item.get('itemId')}",
        platform="ebay",
        title=item.get("title") or "",
        price_eur=parse_price(item.get("priceValue") if item.get("priceValue") is not None else item.get("price")),
        url=item.get("url") or "",
        image=_image(item.get("image") or item.get("images")),
        location=item.get("itemLocation"),
        condition=item.get("condition"),
    )


_GRADES = {"A": "Excelente", "B": "Muy bueno", "C": "Bueno"}


def _norm_backmarket(item: dict) -> Listing | None:
    if (item.get("currency") or "EUR").upper() != "EUR":
        return None
    condition = item.get("condition") or "Reacondicionado"
    if item.get("warrantyMonths"):
        condition = f"{condition} · {item['warrantyMonths']} meses de garantía"
    return Listing(
        id=f"backmarket-{item.get('id')}",
        platform="backmarket",
        title=item.get("title") or item.get("model") or "",
        price_eur=parse_price(item.get("price")),
        url=item.get("url") or "",
        image=_image(item.get("imageUrl")),
        condition=condition,
    )


def _norm_refurbed(item: dict) -> Listing | None:
    if (item.get("currency") or "EUR").upper() != "EUR":
        return None
    grade = (item.get("condition") or "").upper()
    variant = (item.get("variant") or "").split(" | Grade")[0]
    grade_text = _GRADES.get(grade, f"grado {grade}")
    return Listing(
        id=f"refurbed-{(item.get('url') or '').rstrip('/').rsplit('/', 1)[-1]}",
        platform="refurbed",
        title=" · ".join(filter(None, [item.get("title"), variant])),
        price_eur=parse_price(item.get("price")),
        url=item.get("url") or "",
        image=_image(item.get("imageUrl")),
        condition=f"Reacondicionado · {grade_text}" if grade else "Reacondicionado",
    )


def _cex_image(url: str | None) -> str | None:
    """CeX da la ruta de la imagen con espacios y acentos sin codificar."""
    if not url or not url.startswith("http"):
        return None
    scheme, _, rest = url.partition("://")
    host, _, path = rest.partition("/")
    return f"{scheme}://{host}/{quote(path)}"


def _norm_cex(item: dict) -> Listing | None:
    box = item.get("boxId")
    if not box or item.get("in_stock") is False:
        return None
    return Listing(
        id=f"cex-{box}",
        platform="cex",
        title=item.get("title") or "",
        price_eur=parse_price(item.get("sellPrice")),
        url=f"https://es.webuy.com/product-detail/?id={quote_plus(box)}",
        image=_cex_image(item.get("image_medium") or item.get("image")),
        condition="Usado · con garantía de CeX",
    )


def _km(value: Any) -> str | None:
    """«192000» o «192,000 km» → «192.000 km»."""
    digits = re.sub(r"\D", "", str(value or ""))
    return f"{int(digits):,} km".replace(",", ".") if digits else None


def _norm_cochesnet(item: dict) -> Listing | None:
    if not item.get("id"):
        return None
    condition = " · ".join(
        filter(None, [str(item["year"]) if item.get("year") else None, _km(item.get("km")), item.get("fuel_type")])
    )
    if item.get("has_warranty"):
        condition = f"{condition} · con garantía" if condition else "Con garantía"
    return Listing(
        id=f"cochesnet-{item['id']}",
        platform="cochesnet",
        title=item.get("title") or " ".join(filter(None, [item.get("make"), item.get("model")])),
        price_eur=parse_price(item.get("price")),
        url=item.get("url") or "",
        image=_image(item.get("img_url") or item.get("photos")),
        location=", ".join(filter(None, [item.get("city"), item.get("province")])) or None,
        condition=condition or None,
    )


# AutoScout24 da el combustible en inglés aunque se busque en la web española.
_AUTOSCOUT_FUELS = {
    "gasoline": "Gasolina", "diesel": "Diésel", "electric": "Eléctrico", "electric/gasoline": "Híbrido",
    "electric/diesel": "Híbrido diésel", "lpg": "GLP", "cng": "Gas natural", "hydrogen": "Hidrógeno",
    "ethanol": "Etanol",
}


def _norm_autoscout24(item: dict) -> Listing | None:
    price = item.get("price")
    if isinstance(price, dict):
        total = price.get("total") or price
        if (total.get("currency") or "EUR").upper() != "EUR":
            return None
        price = total.get("amount")
    attrs = item.get("attributes") or {}
    registration = str(attrs.get("First Registration") or "")
    year = registration.rsplit("/", 1)[-1] if registration else None
    # Solo la ciudad del vendedor: la calle no hace falta para decidir.
    address = (item.get("dealerDetails") or {}).get("addressStructured") or {}
    city = (address.get("city") or "").strip()
    location = city.title() if city.isupper() else city
    fuel = attrs.get("Fuel")
    fuel = _AUTOSCOUT_FUELS.get(str(fuel).lower(), fuel) if fuel and str(fuel).lower() != "others" else None
    return Listing(
        id=f"autoscout24-{item.get('id')}",
        platform="autoscout24",
        title=item.get("title") or " ".join(filter(None, [item.get("brand"), item.get("model"), item.get("modelVersion")])),
        price_eur=parse_price(price),
        url=item.get("url") or "",
        image=_image(item.get("previewImage") or item.get("images")),
        location=location or None,
        condition=" · ".join(filter(None, [year, _km(attrs.get("Mileage")), fuel])) or None,
    )


ADAPTERS: dict[str, tuple[Callable[[str, int], dict] | None, Callable[[dict], Listing | None]]] = {
    "wallapop": (_input_wallapop, _norm_wallapop),
    "milanuncios": (_input_milanuncios, _norm_milanuncios),
    "vinted": (_input_vinted, _norm_vinted),
    "ebay": (_input_ebay, _norm_ebay),
    "backmarket": (_input_backmarket, _norm_backmarket),
    "cex": (_input_cex, _norm_cex),
    "refurbed": (_params_refurbed, _norm_refurbed),
    # Las de vehículos arman su búsqueda con la ficha del producto (PROFILE_INPUTS).
    "cochesnet": (None, _norm_cochesnet),
    "autoscout24": (None, _norm_autoscout24),
    # Facebook busca alrededor de la ciudad que elige el usuario (CITY_INPUTS).
    "facebook": (None, _norm_facebook),
}

# Webs cuya búsqueda necesita la ciudad del usuario (su identificador de Facebook, de cities.py).
CITY_INPUTS: dict[str, Callable[[str, int, str], dict]] = {
    "facebook": _input_facebook,
}

# Webs cuya búsqueda se arma con la ficha del producto. Devuelven None si no hay con qué buscar.
PROFILE_INPUTS: dict[str, Callable[[ProductProfile, int, httpx.AsyncClient], Awaitable[dict | None]]] = {
    "cochesnet": _input_cochesnet,
    "autoscout24": _input_autoscout24,
}

# Precio máximo del usuario. Cada web lo recibe a su manera: un campo de la entrada del actor o, en las que
# buscan por URL, un parámetro de la URL. CeX no lo admite (lo pide en libras): a esa, como
# a todas, las filtra después search.py.
MAX_PRICE_FIELDS = {
    "wallapop": "max_price",
    "milanuncios": "maxPrice",
    "ebay": "maxPrice",
    "backmarket": "priceTo",
    "refurbed": "maxPrice",
    "cochesnet": "maxPrice",
}
MAX_PRICE_URL_PARAMS = {
    "vinted": "price_to={price}&currency=EUR",
    "autoscout24": "priceto={price}",
    "facebook": "maxPrice={price}",
}


def with_max_price(platform_key: str, payload: dict, max_price: float | None) -> dict:
    """La entrada del actor con el precio máximo, en euros enteros y redondeado hacia arriba para no perder
    anuncios: el corte exacto se hace después."""
    if not max_price:
        return payload
    price = math.ceil(max_price)
    if field := MAX_PRICE_FIELDS.get(platform_key):
        return {**payload, field: price}
    if param := MAX_PRICE_URL_PARAMS.get(platform_key):
        return _with_url_params(payload, param.format(price=price))
    return payload


def _with_url_params(payload: dict, extra: str) -> dict:
    """La entrada de un actor que busca por URL, con `extra` añadido a cada URL de búsqueda."""

    def add(url: str) -> str:
        return f"{url}{'&' if '?' in url else '?'}{extra}"

    urls = [{**u, "url": add(u["url"])} if isinstance(u, dict) else add(u) for u in payload.get("startUrls", [])]
    return {**payload, "startUrls": urls}


# Ciudad del usuario (cities.py). Las webs de anuncios entre particulares buscan alrededor de ella: cada una la
# recibe a su manera, como el precio máximo. Facebook la lleva en la URL desde el principio (CITY_INPUTS).
LOCATION_INPUTS: dict[str, Callable[[City], dict]] = {
    # Sin coordenadas, el scraper de Wallapop busca en toda España centrado en Madrid.
    "wallapop": lambda c: {"latitude": str(c.lat), "longitude": str(c.lon), "distance_in_km": LOCAL_RADIUS_KM},
    "milanuncios": lambda c: {"province": c.province},  # solo admite la provincia entera
    "cochesnet": lambda c: {"postalCode": c.postal_code, "radiusKm": LOCAL_RADIUS_KM},
}
LOCATION_URL_PARAMS = {
    "autoscout24": "zip={postal_code}&zipr={radius}",
}
# Webs que envían a toda España (o no admiten ubicación): con ciudad se buscan igual.
NATIONWIDE = {"vinted", "ebay", "backmarket", "refurbed", "cex"}


def with_location(platform_key: str, payload: dict, city_key: str | None) -> dict:
    """La entrada del actor buscando alrededor de la ciudad del usuario, si la eligió y la web lo admite."""
    city = get_city(city_key)
    if city is None:
        return payload
    if build := LOCATION_INPUTS.get(platform_key):
        return {**payload, **build(city)}
    if param := LOCATION_URL_PARAMS.get(platform_key):
        return _with_url_params(payload, param.format(postal_code=city.postal_code, radius=LOCAL_RADIUS_KM))
    return payload


# Límite de scrapers ejecutándose a la vez (un semáforo por bucle de eventos).
_slots: dict[int, asyncio.Semaphore] = {}


def _apify_slot() -> asyncio.Semaphore:
    loop_id = id(asyncio.get_running_loop())
    if loop_id not in _slots:
        _slots[loop_id] = asyncio.Semaphore(max(1, settings.apify_max_concurrency))
    return _slots[loop_id]


def normalize_items(platform_key: str, items: list[dict], limit: int) -> list[Listing]:
    return _normalize(platform_key, items, limit)[0]


def _normalize(
    platform_key: str, items: list[dict], limit: int, keep: Callable[[dict], bool] | None = None
) -> tuple[list[Listing], int]:
    """Anuncios normalizados (como mucho `limit`) y cuántos elementos de `items` se han leído para sacarlos.
    `keep` descarta anuncios en bruto (cuentan como leídos, para que «Ver más» no los vuelva a mirar)."""
    _, normalizer = ADAPTERS[platform_key]
    listings: list[Listing] = []
    seen: set[str] = set()
    read = 0
    for raw in items:
        if len(listings) >= limit:
            break
        read += 1
        if not isinstance(raw, dict) or (keep is not None and not keep(raw)):
            continue
        try:
            listing = normalizer(raw)
        except Exception:  # noqa: BLE001 - un anuncio raro no debe tumbar la búsqueda
            log.debug("Anuncio de %s ignorado: %r", platform_key, raw)
            continue
        if not listing or not listing.title or not listing.url.startswith("http") or listing.id in seen:
            continue
        if listing.price_eur is not None and listing.price_eur <= 1:
            listing.price_eur = None  # 0 € o 1 € suele ser «a convenir», no un precio real
        seen.add(listing.id)
        listings.append(listing)
    return listings, read


# Webs que pueden empezar en una página concreta: devuelven en qué página seguir.
NATIVE_PAGING = {"refurbed"}


@dataclass
class Batch:
    """Una tanda de anuncios de una web y por dónde seguir para pedir la siguiente."""

    listings: list[Listing]
    # Anuncios en bruto ya leídos de esta búsqueda (contando las tandas anteriores). Las webs sin
    # paginación propia empiezan siempre por el primero, así que la tanda siguiente vuelve a pedirlos y los salta.
    offset: int = 0
    # Página donde sigue la búsqueda, en las webs de NATIVE_PAGING.
    page: int | None = None
    # La web no tiene más anuncios para esta búsqueda.
    exhausted: bool = False


async def search_apify(
    platform: Platform,
    query: str,
    client: httpx.AsyncClient,
    profile: ProductProfile | None = None,
    offset: int = 0,
    page: int | None = None,
    max_price: float | None = None,
    city: str | None = None,
) -> Batch:
    """Pide a Apify la tanda de anuncios que empieza en `offset` (o en `page`, si la web pagina sola).
    Con precio máximo, cada tanda se pide con él: así el orden de la web, y con él `offset`, es el mismo en todas.
    `city` es la ciudad que eligió el usuario (clave de cities.py): las webs que lo admiten buscan alrededor de ella."""
    build_input, _ = ADAPTERS[platform.key]
    native = platform.key in NATIVE_PAGING
    skip = 0 if native else offset
    want = skip + platform.max_results
    if platform.uses_profile:
        if profile is None:
            return Batch([], exhausted=True)
        payload = await PROFILE_INPUTS[platform.key](profile, want, client)
        if payload is None:
            return Batch([], exhausted=True)  # sin marca no hay búsqueda posible
    elif platform.key in CITY_INPUTS:
        city_id = facebook_city_id(city)
        if city_id is None:
            return Batch([], exhausted=True)  # sin ciudad no se sabe dónde buscar
        payload = CITY_INPUTS[platform.key](query, want, city_id)
    else:
        assert build_input is not None
        payload = build_input(query, want)
    if native and page:
        payload["page"] = page
    payload = with_max_price(platform.key, payload, max_price)
    payload = with_location(platform.key, payload, city)
    headers = {"Authorization": f"Bearer {settings.apify_token}"}
    next_page: int | None = None
    has_more = False
    async with _apify_slot():
        if platform.type == "apify_standby":
            # Actor que funciona como API: GET /search; responde {"ok": true, "data": [...], "nextPage", "hasMore"}.
            resp = await client.get(
                f"{(platform.standby_url or '').rstrip('/')}/search",
                params=payload,
                headers=headers,
                timeout=settings.apify_timeout_s,
            )
            resp.raise_for_status()
            body = resp.json()
            ok = isinstance(body, dict) and body.get("ok")
            items = body.get("data") if ok else []
            if ok and isinstance(body.get("nextPage"), int):
                next_page, has_more = body["nextPage"], bool(body.get("hasMore"))
        else:
            params: dict = {"timeout": int(settings.apify_timeout_s), "clean": "true"}
            if platform.memory_mb:
                params["memory"] = platform.memory_mb
            if platform.max_charge_usd:
                params["maxTotalChargeUsd"] = platform.max_charge_usd
            resp = await client.post(
                APIFY_RUN_URL.format(actor=platform.actor),
                params=params,
                headers=headers,
                json=payload,
                timeout=settings.apify_timeout_s + 15,
            )
            resp.raise_for_status()
            items = resp.json()
    items = items if isinstance(items, list) else []
    keep = None
    if platform.key in CITY_INPUTS and (chosen := get_city(city)):
        keep = lambda raw: facebook_is_near(raw, chosen)  # noqa: E731
    listings, read = _normalize(platform.key, items[skip:], platform.max_results, keep)
    if native:
        return Batch(listings, page=next_page, exhausted=not has_more or next_page is None)
    # Si la web ha dado menos de lo pedido y ya se ha leído todo, no tiene más.
    exhausted = len(items) < want and skip + read >= len(items)
    return Batch(listings, offset=skip + read, exhausted=exhausted)


def build_links(query: str, category_group: str = "general") -> list[PlatformLink]:
    """Enlaces a webs sin API: primero las especializadas en el grupo del producto, después las generales."""
    candidates = [
        p
        for p in load_platforms().values()
        if p.type == "link" and p.search_url and ("general" in p.categories or category_group in p.categories)
    ]
    candidates.sort(key=lambda p: (0 if category_group in p.categories and category_group != "general" else 1, -p.priority))
    return [
        PlatformLink(platform=p.key, name=p.name, url=p.search_url.format(query=quote_plus(query))) for p in candidates
    ]
