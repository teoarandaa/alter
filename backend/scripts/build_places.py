"""Genera app/data/places.json.gz: los municipios de España con sus coordenadas, para medir a qué distancia está
un anuncio de la ciudad del usuario (geo.py). Hace falta porque Facebook Marketplace, cuando encuentra pocos
anuncios cerca, rellena con otros de cualquier distancia, y sus anuncios solo traen el nombre del municipio.

Datos de GeoNames (https://www.geonames.org), licencia CC BY 4.0. Para regenerarlos:

    curl -O https://download.geonames.org/export/dump/ES.zip && unzip ES.zip
    python scripts/build_places.py ES.txt app/data/places.json.gz

Se guardan los municipios (ADM3) y las capitales (PPLA…), con todos sus nombres en alfabeto latino (castellano,
catalán, gallego, euskera…), sin tildes ni mayúsculas: {"places": [[lat, lon, región]], "names": {nombre: índice o
[índices]}}. La región es el código de comunidad autónoma de GeoNames.
"""

from __future__ import annotations

import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.geo import place_key  # noqa: E402 - misma normalización al generar y al buscar

KINDS = {"ADM3", "PPLC", "PPLA", "PPLA2", "PPLA3", "PPLA4"}


def main(source: str, target: str) -> None:
    places: list[list] = []
    names: dict[str, list[int]] = {}
    grid: dict[tuple, list[int]] = {}
    for line in open(source, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) < 15 or f[7] not in KINDS:
            continue
        lat, lon, region = round(float(f[4]), 3), round(float(f[5]), 3), f[10]
        # El mismo sitio repetido (municipio y su capital, a menos de ~3 km): una sola vez. Cuadrícula de 0,03°.
        cell = (region, int(lat / 0.03), int(lon / 0.03))
        same = [
            i
            for dy in (-1, 0, 1)
            for dx in (-1, 0, 1)
            for i in grid.get((region, cell[1] + dy, cell[2] + dx), [])
            if abs(places[i][0] - lat) < 0.03 and abs(places[i][1] - lon) < 0.03
        ]
        variants = {f[1], f[2]} | {
            alt for alt in f[3].split(",") if len(alt) >= 3 and not alt.isupper() and re.fullmatch(r"[^\W\d_][\w' .·\-]*", alt)
        }
        keys = {place_key(v) for v in variants} - {""}
        if not keys:
            continue
        if same and any(same[0] in names.get(k, []) for k in keys):
            idx = same[0]
        else:
            idx = len(places)
            places.append([lat, lon, region])
            grid.setdefault(cell, []).append(idx)
        for k in keys:
            if idx not in names.setdefault(k, []):
                names[k].append(idx)
    data = {
        "_fuente": "GeoNames (https://www.geonames.org), CC BY 4.0. Generado con scripts/build_places.py",
        "places": places,
        "names": {k: v[0] if len(v) == 1 else v for k, v in sorted(names.items())},
    }
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    with open(target, "wb") as out, gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as gz:
        gz.write(raw)
    print(f"{len(places)} lugares, {len(names)} nombres, {Path(target).stat().st_size // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
