"""Orquesta una búsqueda: plataformas en paralelo, puntuación con IA, ahorro y orden."""

from __future__ import annotations

import asyncio
import logging

import httpx

from . import ai, cursor
from .cities import facebook_city_id
from .config import settings
from .demo import demo_batch
from .platforms import Batch, Platform, build_links, load_platforms, search_apify
from .schemas import EstimatedPrice, Listing, PlatformStatus, ProductProfile, SearchMoreResponse, SearchResponse

log = logging.getLogger("alter.search")

MIN_RESULTS_BEFORE_FALLBACK = 3


async def _fetch(
    platform: Platform,
    profile: ProductProfile,
    query: str,
    client: httpx.AsyncClient,
    offset: int = 0,
    page: int | None = None,
    max_price: float | None = None,
    city: str | None = None,
) -> Batch:
    if settings.demo_mode:
        return demo_batch(platform, profile, query, offset, max_price)
    return await search_apify(
        platform, query, client, profile, offset=offset, page=page, max_price=max_price, city=city
    )


def _error_text(exc: httpx.HTTPError) -> str:
    return f"HTTP {exc.response.status_code}" if isinstance(exc, httpx.HTTPStatusError) else type(exc).__name__


def within_budget(listings: list[Listing], max_price: float | None) -> list[Listing]:
    """Quita los anuncios que pasan del precio máximo del usuario. Casi todas las webs ya lo filtran al buscar,
    pero no todas (CeX) y algunas redondean. Los anuncios sin precio («a convenir») se quedan."""
    if not max_price:
        return listings
    return [item for item in listings if item.price_eur is None or item.price_eur <= max_price]


def _next_state(platform: Platform, query: str, batch: Batch) -> dict | None:
    """Por dónde seguir en esta web con «Ver más»; None si ya no tiene más anuncios."""
    if batch.exhausted:
        return None
    return {"key": platform.key, "query": query, "offset": batch.offset, "page": batch.page}


def _wanted(platform: Platform, profile: ProductProfile, city: str | None) -> bool:
    """Si hay que consultar esta web: encaja con el producto y, si busca alrededor de una ciudad, hay ciudad."""
    if not platform.searchable or not platform.applies_to_profile(profile):
        return False
    return not platform.needs_city or facebook_city_id(city) is not None


async def _search_platform(
    platform: Platform,
    profile: ProductProfile,
    client: httpx.AsyncClient,
    max_price: float | None = None,
    city: str | None = None,
) -> tuple[list[Listing], PlatformStatus, dict | None]:
    """Prueba las búsquedas de la más específica a la más general hasta tener suficientes anuncios.
    Las webs que buscan por marca y modelo (vehículos) hacen una sola búsqueda: las demás serían iguales.
    Con precio máximo, solo cuentan los anuncios que no lo pasan. «Ver más» sigue por la última búsqueda probada."""
    found: dict[str, Listing] = {}
    error: str | None = None
    state: dict | None = None
    queries = profile.search_queries[:1] if platform.uses_profile else profile.search_queries[:3]
    for query in queries:
        try:
            batch = await _fetch(platform, profile, query, client, max_price=max_price, city=city)
        except httpx.HTTPError as exc:
            error = _error_text(exc)
            log.warning("%s falló (%s) con '%s'", platform.name, error, query)
            break
        for item in within_budget(batch.listings, max_price):
            found.setdefault(item.id, item)
        state = _next_state(platform, query, batch)
        if len(found) >= MIN_RESULTS_BEFORE_FALLBACK:
            break
    listings = list(found.values())
    for item in listings:
        item.sponsored = platform.sponsored
    status = PlatformStatus(
        platform=platform.key, name=platform.name, ok=error is None or bool(listings), count=len(listings), error=error
    )
    return listings, status, state


async def _continue_platform(
    platform: Platform,
    profile: ProductProfile,
    state: dict,
    client: httpx.AsyncClient,
    max_price: float | None = None,
    city: str | None = None,
) -> tuple[list[Listing], PlatformStatus, dict | None]:
    """Siguiente tanda de una web. Si falla, se deja de pedir a esa web en esta búsqueda."""
    try:
        batch = await _fetch(
            platform,
            profile,
            state["query"],
            client,
            offset=state["offset"],
            page=state["page"],
            max_price=max_price,
            city=city,
        )
    except httpx.HTTPError as exc:
        error = _error_text(exc)
        log.warning("%s falló (%s) al pedir más de '%s'", platform.name, error, state["query"])
        return [], PlatformStatus(platform=platform.key, name=platform.name, ok=False, error=error), None
    listings = within_budget(batch.listings, max_price)
    for item in listings:
        item.sponsored = platform.sponsored
    status = PlatformStatus(platform=platform.key, name=platform.name, ok=True, count=len(listings))
    return listings, status, _next_state(platform, state["query"], batch)


# Un anuncio por menos del 10 % del precio nuevo casi nunca es el producto: estafa, accesorio o precio de relleno.
MIN_PRICE_RATIO = 0.10


def apply_savings(listings: list[Listing], new_price: float | None) -> list[Listing]:
    """Calcula el ahorro frente al precio nuevo y descarta lo que sale más caro o sospechosamente barato."""
    kept = []
    for item in listings:
        if new_price and item.price_eur is not None:
            if item.price_eur < new_price * MIN_PRICE_RATIO:
                continue
            item.savings_eur = round(new_price - item.price_eur, 2)
            item.savings_pct = round((new_price - item.price_eur) / new_price * 100, 1)
            if item.savings_eur < 0:
                continue
        kept.append(item)
    return kept


def apply_estimated_savings(listings: list[Listing], estimated_price: float | None) -> list[Listing]:
    """Ahorro frente a un precio nuevo buscado en internet. Puede estar mal (otra versión, una oferta…), así que
    no descarta nada: solo pone el ahorro a los anuncios entre el 10 % y el 100 % de ese precio."""
    if not estimated_price:
        return listings
    for item in listings:
        price = item.price_eur
        if price is not None and estimated_price * MIN_PRICE_RATIO <= price <= estimated_price:
            item.savings_eur = round(estimated_price - price, 2)
            item.savings_pct = round((estimated_price - price) / estimated_price * 100, 1)
    return listings


async def _wait_price(task: asyncio.Task[EstimatedPrice | None] | None) -> EstimatedPrice | None:
    """Espera al precio nuevo buscado en internet, sin retrasar demasiado los resultados."""
    if task is None:
        return None
    try:
        return await asyncio.wait_for(task, settings.price_search_timeout_s)
    except asyncio.TimeoutError:
        log.info("La búsqueda del precio nuevo ha tardado demasiado; se sigue sin él")
        return None


def rank(listings: list[Listing], platforms: dict[str, Platform]) -> list[Listing]:
    """Orden: coincidencias exactas primero; dentro, plataformas con más prioridad (patrocinio),
    después las más parecidas y, a igualdad, las más baratas."""

    def key(item: Listing):
        platform = platforms.get(item.platform)
        return (
            0 if item.match_type == "exact" else 1,
            -(platform.priority if platform else 0),
            -(item.similarity or 0),
            item.price_eur if item.price_eur is not None else float("inf"),
        )

    return sorted(listings, key=key)


async def _score(
    profile: ProductProfile,
    listings: list[Listing],
    use_ai: bool,
    platforms: dict[str, Platform],
    price_task: asyncio.Task[EstimatedPrice | None] | None = None,
) -> tuple[list[Listing], EstimatedPrice | None]:
    """Puntuación con IA, ahorro y orden. Si se está buscando el precio nuevo en internet, se espera a que
    termine después de puntuar (las dos cosas van a la vez)."""
    listings = await ai.score_listings(profile, listings, use_ai=use_ai)
    estimated = await _wait_price(price_task)
    listings = apply_savings(listings, profile.new_price_eur)
    listings = apply_estimated_savings(listings, estimated.price_eur if estimated else None)
    return rank(listings, platforms), estimated


def _next_cursor(
    profile: ProductProfile,
    ai_used: bool,
    round_: int,
    states: list[dict | None],
    seen: list[str],
    max_price: float | None,
    estimated_price: float | None = None,
    city: str | None = None,
) -> str | None:
    """Cursor para «Ver más»; None si no quedan webs con anuncios o se ha llegado al máximo de tandas.
    Lleva el precio máximo y el precio nuevo encontrado en internet: las tandas siguientes se piden, se filtran
    y calculan el ahorro igual que la primera (sin volver a buscar el precio)."""
    states = [s for s in states if s]
    if not states or round_ >= settings.max_load_more:
        return None
    return cursor.encode(
        {
            "round": round_,
            "ai": ai_used,
            "product": profile.model_dump(mode="json"),
            "platforms": states,
            "seen": seen,
            "max_price": max_price,
            "est_price": estimated_price,
            "city": city,
        }
    )


async def run_search(
    profile: ProductProfile,
    source_image: str | None = None,
    ai_used: bool = True,
    max_price_eur: float | None = None,
    source_url: str | None = None,
    city: str | None = None,
) -> SearchResponse:
    """ai_used=False si el análisis tuvo que hacerse sin Claude: tampoco se usa para puntuar.
    max_price_eur es lo más que el usuario quiere gastar: cada web busca solo hasta ese precio.
    source_url es el enlace de la tienda (búsqueda por enlace): si falta el precio nuevo, se mira ahí primero.
    city es la ciudad que eligió el usuario (clave de cities.py): sin ella no se busca en Facebook Marketplace."""
    ai_used = ai_used and settings.ai_enabled
    platforms = load_platforms()
    # Los generales siempre; los especializados (p. ej. electrónica o coches) solo si encajan con el producto.
    apify_platforms = [p for p in platforms.values() if _wanted(p, profile, city)]

    # Si no se sabe el precio nuevo, se busca en internet mientras las webs de segunda mano responden.
    price_task = (
        asyncio.create_task(ai.find_new_price(profile, source_url))
        if ai_used and ai.wants_price_search(profile, source_url)
        else None
    )
    try:
        async with httpx.AsyncClient() as client:
            results = await asyncio.gather(
                *(_search_platform(p, profile, client, max_price_eur, city) for p in apify_platforms)
            )

        found = [item for listings, _, _ in results for item in listings]
        statuses = [status for _, status, _ in results]
        seen = [cursor.seen_key(item.id) for item in found]
        listings, estimated = await _score(profile, found, ai_used, platforms, price_task)
    finally:
        if price_task is not None and not price_task.done():
            price_task.cancel()

    savings = [i.savings_pct for i in listings if i.savings_pct is not None]
    estimated_price = estimated.price_eur if estimated else None
    return SearchResponse(
        product=profile,
        source_image=source_image,
        estimated_new_price=estimated,
        listings=listings,
        links=build_links(profile.search_queries[0], profile.category_group),
        platforms=statuses,
        best_savings_pct=max(savings) if savings else None,
        max_price_eur=max_price_eur,
        demo_mode=settings.demo_mode,
        ai_enabled=ai_used,
        next_cursor=_next_cursor(
            profile, ai_used, 0, [state for _, _, state in results], seen, max_price_eur, estimated_price, city
        ),
    )


async def load_more(token: str) -> SearchMoreResponse:
    """Siguiente tanda de anuncios de una búsqueda («Ver más»). Lanza cursor.CursorError si el cursor no vale."""
    data = cursor.decode(token)
    try:
        profile = ProductProfile.model_validate(data["product"])
        round_ = int(data["round"]) + 1
        ai_used = bool(data["ai"]) and settings.ai_enabled
        seen = [str(key) for key in data["seen"]]
        # Los cursores de antes del precio máximo no lo llevan.
        max_price = float(data["max_price"]) if data.get("max_price") is not None else None
        estimated_price = float(data["est_price"]) if data.get("est_price") is not None else None
        city = str(data["city"]) if data.get("city") else None
        states = [
            {"key": str(s["key"]), "query": str(s["query"]), "offset": int(s["offset"]), "page": s.get("page")}
            for s in data["platforms"]
        ]
    except (KeyError, TypeError, ValueError) as exc:
        raise cursor.CursorError("Cursor incompleto") from exc
    if round_ > settings.max_load_more:
        raise cursor.CursorError("No se pueden pedir más tandas")

    platforms = load_platforms()
    jobs = [
        (platforms[s["key"]], s)
        for s in states
        if s["key"] in platforms and _wanted(platforms[s["key"]], profile, city)
    ]
    async with httpx.AsyncClient() as client:
        results = await asyncio.gather(
            *(_continue_platform(p, profile, s, client, max_price, city) for p, s in jobs)
        )

    # Fuera lo que ya salió en tandas anteriores (la web puede haber cambiado el orden entre una y otra).
    known = set(seen)
    fresh: list[Listing] = []
    for listings, _, _ in results:
        for item in listings:
            key = cursor.seen_key(item.id)
            if key not in known:
                known.add(key)
                seen.append(key)
                fresh.append(item)
    statuses = [status for _, status, _ in results]
    for status in statuses:
        status.count = sum(1 for item in fresh if item.platform == status.platform)
    listings, _ = await _score(profile, fresh, ai_used, platforms)
    listings = apply_estimated_savings(listings, estimated_price)
    return SearchMoreResponse(
        listings=listings,
        platforms=statuses,
        next_cursor=_next_cursor(
            profile, ai_used, round_, [state for _, _, state in results], seen, max_price, estimated_price, city
        ),
    )
