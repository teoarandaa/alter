"""API de Alter.

Arranque en local:  uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import asyncio
import hmac
import logging
import re
from contextlib import asynccontextmanager

import anthropic
import httpx
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware

from . import admin, ai, cursor, insights, stats, usage
from .config import settings
from .product_page import UnsafeUrlError, assert_safe_url, fetch_product_page
from .schemas import (
    MAX_PRICE_LIMIT_EUR,
    SearchByTextRequest,
    SearchByUrlRequest,
    SearchMoreRequest,
    SearchMoreResponse,
    SearchResponse,
)
from .search import load_more, run_search

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("alter")

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

@asynccontextmanager
async def lifespan(_: FastAPI):
    # Los recuentos de usuarios y las estadísticas de búsquedas se guardan cada pocos minutos y al apagar.
    tasks = [asyncio.create_task(usage.flush_periodically()), asyncio.create_task(insights.flush_periodically())]
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(usage.flush(), insights.flush())


app = FastAPI(
    title="Alter API",
    version="0.1.0",
    description="Alternativas de segunda mano que ayudan al planeta",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "ai_enabled": settings.ai_enabled, "demo_mode": settings.demo_mode}


async def require_admin(authorization: str | None = Header(default=None)) -> None:
    """Paneles privados (/admin y /stats), con la misma contraseña. Sin ALTER_ADMIN_TOKEN configurado, no existen."""
    if not settings.admin_token:
        raise HTTPException(404, "Not Found")
    token = (authorization or "").removeprefix("Bearer ").strip()
    if not hmac.compare_digest(token.encode(), settings.admin_token.encode()):
        await asyncio.sleep(1)  # frena los intentos de adivinar la contraseña
        raise HTTPException(401, "Contraseña incorrecta.")


@app.get("/api/admin/stats", include_in_schema=False, dependencies=[Depends(require_admin)])
async def admin_stats(
    range: admin.Range = "cycle",  # noqa: A002 - es el nombre del parámetro en la URL
    refresh: bool = False,
) -> dict:
    """Panel privado de gastos."""
    return await admin.get_stats(range, refresh=refresh)


MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _insights_month(month: str | None) -> str:
    if month is None:
        return stats.current_month()
    if not MONTH_RE.match(month):
        raise HTTPException(400, "El mes tiene que ir como AAAA-MM.")
    return month


@app.get("/api/admin/insights", include_in_schema=False, dependencies=[Depends(require_admin)])
async def admin_insights(
    month: str | None = None,
    min_searches: int = Query(stats.DEFAULT_MIN, alias="min"),
    refresh: bool = False,
) -> dict:
    """Panel privado de estadísticas: búsquedas del mes y datos de mercado (umbral mínimo de 5 búsquedas)."""
    return await stats.get_insights(_insights_month(month), min_searches, refresh=refresh)


@app.get("/api/admin/insights.csv", include_in_schema=False, dependencies=[Depends(require_admin)])
async def admin_insights_csv(
    month: str | None = None,
    min_searches: int = Query(stats.DEFAULT_MIN, alias="min"),
) -> Response:
    """Lo mismo que /api/admin/insights, en CSV para preparar informes."""
    report = await stats.get_insights(_insights_month(month), min_searches)
    filename = f"alter-estadisticas-{report['month']}-min{report['min']}.csv"
    return Response(
        stats.to_csv(report),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _log_ai_failure(exc: Exception, what: str) -> None:
    """Claude ha fallado: se registra el motivo y la búsqueda sigue sin IA."""
    if isinstance(exc, anthropic.APIStatusError):
        log.error("Claude falló analizando %s (HTTP %s): %s", what, exc.status_code, exc.message)
    else:
        log.exception("Claude falló analizando %s", what)


@app.post("/api/search/url", response_model=SearchResponse)
async def search_by_url(body: SearchByUrlRequest, request: Request) -> SearchResponse:
    url = str(body.url)
    try:
        await assert_safe_url(url)
    except UnsafeUrlError as exc:
        raise HTTPException(400, str(exc)) from exc

    page = None
    try:
        page = await fetch_product_page(url)
    except UnsafeUrlError as exc:
        raise HTTPException(400, str(exc)) from exc
    except httpx.HTTPError as exc:
        # Muchas tiendas bloquean descargas automáticas: seguimos solo con el enlace.
        log.info("No se pudo descargar %s: %s", url, exc)

    ai_used = True
    try:
        profile = await ai.analyze_page(page, url, body.notes)
    except Exception as exc:  # noqa: BLE001 - sin IA la búsqueda sigue funcionando
        _log_ai_failure(exc, url)
        profile, ai_used = ai.heuristic_page_profile(page, url, body.notes), False
    usage.record_search(request)
    resp = await run_search(
        profile, source_image=page.image if page else None, ai_used=ai_used, source_url=url, city=body.city
    )
    insights.record(resp, "url", request, ai_used)
    return resp


@app.post("/api/search/text", response_model=SearchResponse)
async def search_by_text(body: SearchByTextRequest, request: Request) -> SearchResponse:
    description = body.description.strip()
    if len(description) < 3:
        raise HTTPException(400, "Describe un poco más lo que buscas.")
    ai_used = True
    try:
        profile = await ai.analyze_text(description)
    except Exception as exc:  # noqa: BLE001 - sin IA se busca con las palabras de la descripción
        _log_ai_failure(exc, "una descripción")
        profile, ai_used = ai.heuristic_profile(description, None, None), False
    usage.record_search(request)
    resp = await run_search(profile, ai_used=ai_used, max_price_eur=body.max_price_eur, city=body.city)
    insights.record(resp, "text", request, ai_used)
    return resp


@app.post("/api/search/image", response_model=SearchResponse)
async def search_by_image(
    request: Request,
    image: UploadFile = File(...),
    description: str = Form("", max_length=1000),
    max_price_eur: float | None = Form(None, gt=0, le=MAX_PRICE_LIMIT_EUR),
    city: str | None = Form(None, max_length=40),
) -> SearchResponse:
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(415, "Formato de imagen no admitido. Usa JPG, PNG, WEBP o GIF.")
    data = await image.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "La imagen es demasiado grande (máximo 5 MB).")
    if not data:
        raise HTTPException(400, "La imagen está vacía.")
    if not settings.ai_enabled and not description.strip():
        raise HTTPException(400, "Describe el objeto para poder buscarlo.")

    ai_used = True
    try:
        profile = await ai.analyze_image(data, image.content_type, description.strip())
    except Exception as exc:  # noqa: BLE001 - sin IA solo podemos usar la descripción
        _log_ai_failure(exc, "una imagen")
        if not description.strip():
            raise HTTPException(503, "Ahora mismo no podemos analizar fotos. Describe el objeto y vuelve a buscar.") from exc
        profile, ai_used = ai.heuristic_profile(description.strip(), None, None), False
    usage.record_search(request)
    resp = await run_search(profile, ai_used=ai_used, max_price_eur=max_price_eur, city=city)
    insights.record(resp, "image", request, ai_used)
    return resp


@app.post("/api/search/more", response_model=SearchMoreResponse)
async def search_more(body: SearchMoreRequest) -> SearchMoreResponse:
    """Siguiente tanda de anuncios de una búsqueda (botón «Ver más»). No cuenta como búsqueda nueva."""
    try:
        return await load_more(body.cursor)
    except cursor.CursorExpired as exc:
        raise HTTPException(410, "La búsqueda ha caducado. Vuelve a buscar para ver más anuncios.") from exc
    except cursor.CursorError as exc:
        raise HTTPException(400, "No se pueden cargar más anuncios de esta búsqueda.") from exc
