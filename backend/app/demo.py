"""Anuncios de ejemplo para probar Alter sin token de Apify.

Los enlaces llevan a la búsqueda real de cada plataforma, no a anuncios inventados.
"""

from __future__ import annotations

import hashlib
import random
from urllib.parse import quote_plus

from .platforms import Batch, Platform
from .schemas import Listing, ProductProfile

SEARCH_URLS = {
    "wallapop": "https://es.wallapop.com/app/search?keywords={q}",
    "milanuncios": "https://www.milanuncios.com/anuncios/?s={q}",
    "vinted": "https://www.vinted.es/catalog?search_text={q}",
    "ebay": "https://www.ebay.es/sch/i.html?_nkw={q}&LH_ItemCondition=3000",
    "facebook": "https://www.facebook.com/marketplace/search/?query={q}",
    "backmarket": "https://www.backmarket.es/es-es/search?q={q}",
    "refurbed": "https://www.refurbed.es/search/?query={q}",
    "cex": "https://es.webuy.com/search?stext={q}",
    "cochesnet": "https://www.coches.net/segunda-mano/",
    "autoscout24": "https://www.autoscout24.es/lst?atype=C&cy=E&ustate=U",
}
CONDITIONS = ["Como nuevo", "En buen estado", "Nuevo con etiquetas", "Usado", "En su caja"]
CITIES = ["Madrid", "Barcelona", "Valencia", "Sevilla", "Bilbao", "Zaragoza", "Málaga"]
SUFFIXES = ["", " - poco uso", " (como nuevo)", " + accesorios", " con factura", " impecable"]


def demo_batch(
    platform: Platform, profile: ProductProfile, query: str, offset: int = 0, max_price: float | None = None
) -> Batch:
    """Tanda de anuncios de ejemplo a partir de `offset`. Cada web tiene entre una y tres tandas por búsqueda,
    para poder probar el botón «Ver más» sin Apify. Con precio máximo y sin precio nuevo, los precios rondan el
    máximo y algunos lo pasan, como en las webs que no filtran por precio (CeX): así se ve el corte de
    search.py."""
    seed = int(hashlib.sha256(f"{platform.key}:{query}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    base_price = profile.new_price_eur or (max_price * 1.4 if max_price else rng.choice([60, 120, 250, 480]))
    total = rng.randint(2, 3 * platform.max_results)
    listings = []
    for i in range(total):
        price = round(base_price * rng.uniform(0.35, 0.85), 0)
        title = f"{profile.name}{rng.choice(SUFFIXES)}"
        location, condition = rng.choice(CITIES), rng.choice(CONDITIONS)
        if offset <= i < offset + platform.max_results:
            listings.append(
                Listing(
                    id=f"demo-{platform.key}-{i}",
                    platform=platform.key,
                    title=title,
                    price_eur=price,
                    url=SEARCH_URLS[platform.key].format(q=quote_plus(query)),
                    location=location,
                    condition=condition,
                )
            )
    end = min(total, offset + platform.max_results)
    return Batch(listings, offset=end, exhausted=end >= total)
