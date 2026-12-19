"""Distancias entre la ciudad del usuario y el municipio de un anuncio.

Facebook Marketplace busca alrededor de la ciudad elegida, pero si encuentra pocos anuncios rellena con otros de
cualquier distancia (buscando un coche en Barcelona salían Zaragoza y Mallorca). Sus anuncios no traen
coordenadas, solo el municipio y la comunidad autónoma, así que se sitúan con los municipios de GeoNames
(data/places.json.gz, generado con scripts/build_places.py) y se descartan los que están lejos.
"""

from __future__ import annotations

import gzip
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data" / "places.json.gz"
# Lugares con el mismo nombre más cerca que esto se toman por el mismo.
SAME_PLACE_KM = 20

# Comunidad autónoma de Facebook (reverse_geocode.state) → código de región de GeoNames.
FACEBOOK_REGIONS = {
    "AN": "51", "AR": "52", "AS": "34", "IB": "07", "PM": "07", "CN": "53", "CB": "39", "CL": "55", "CM": "54",
    "CT": "56", "EX": "57", "GA": "58", "MD": "29", "MC": "31", "NC": "32", "PV": "59", "RI": "27", "VC": "60",
    "CE": "CE", "ML": "ML",
}


def place_key(name: str) -> str:
    """Nombre de lugar sin tildes, mayúsculas ni signos: «Cornellà de Llobregat» → «cornella de llobregat»."""
    text = unicodedata.normalize("NFD", name.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


@lru_cache
def _data() -> tuple[list[list], dict[str, int | list[int]]]:
    with gzip.open(DATA, "rt", encoding="utf-8") as f:
        data = json.load(f)
    return data["places"], data["names"]


def locate(name: str | None, region: str | None = None) -> tuple[float, float] | None:
    """Coordenadas de un municipio de España por su nombre (en cualquiera de sus lenguas). Si hay varios con ese
    nombre, el de la región indicada (código de GeoNames). Si en esa región no hay ninguno, o hay varios lejos entre
    sí (dos pueblos que se llaman igual), None: mejor no situarlo que situarlo mal."""
    if not name:
        return None
    places, names = _data()
    found = names.get(place_key(name))
    if found is None:
        return None
    candidates = [places[i] for i in ([found] if isinstance(found, int) else found)]
    if region:
        candidates = [p for p in candidates if p[2] == region]
    if not candidates:
        return None
    first = (candidates[0][0], candidates[0][1])
    # El municipio y su núcleo principal salen por separado, a pocos km: son el mismo sitio.
    if any(distance_km(first, (p[0], p[1])) > SAME_PLACE_KM for p in candidates[1:]):
        return None
    return first


def distance_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distancia en línea recta (fórmula del haversino)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))
