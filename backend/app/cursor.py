"""Cursor del botón «Ver más»: por dónde va una búsqueda en cada web.

El backend no guarda nada entre peticiones (el hosting no tiene disco), así que el estado de la búsqueda
viaja en el propio cursor: la ficha del producto, la búsqueda y el punto de cada web, y los anuncios ya
vistos. Va firmado (HMAC) para que nadie pueda cambiarlo: si se pudieran tocar el punto de partida o el
número de tandas, una sola petición podría disparar el gasto en Apify.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import zlib

from .config import settings

VERSION = 1
TTL_S = 6 * 3600  # pasado este tiempo, el cursor caduca y hay que volver a buscar
MAX_SEEN = 3000  # anuncios ya vistos que se recuerdan como mucho

# Sin ninguna clave configurada (en local), una al azar: los cursores caducan al reiniciar.
_LOCAL_SECRET = secrets.token_bytes(32)


class CursorError(ValueError):
    """Cursor mal formado o con una firma que no cuadra."""


class CursorExpired(CursorError):
    """Cursor caducado."""


def _secret() -> bytes:
    base = settings.usage_salt or settings.apify_token or settings.anthropic_api_key
    if not base:
        return _LOCAL_SECRET
    return hashlib.sha256(f"alter-cursor:{base}".encode()).digest()


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def seen_key(listing_id: str) -> str:
    """Huella corta de un anuncio: basta para no repetirlo y ocupa poco en el cursor."""
    return hashlib.blake2b(listing_id.encode(), digest_size=5).hexdigest()


def encode(data: dict, now: float | None = None) -> str:
    payload = {**data, "v": VERSION, "exp": int((now or time.time()) + TTL_S)}
    payload["seen"] = list(payload.get("seen", []))[-MAX_SEEN:]
    body = _b64(zlib.compress(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()))
    signature = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{signature}"


def decode(token: str, now: float | None = None) -> dict:
    body, _, signature = token.partition(".")
    expected = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
    if not body or not hmac.compare_digest(signature.encode(), expected.encode()):
        raise CursorError("Firma no válida")
    try:
        data = json.loads(zlib.decompress(_unb64(body)))
    except (ValueError, zlib.error) as exc:
        raise CursorError("Cursor ilegible") from exc
    if not isinstance(data, dict) or data.get("v") != VERSION:
        raise CursorError("Versión de cursor desconocida")
    if data.get("exp", 0) < (now or time.time()):
        raise CursorExpired("Cursor caducado")
    return data
