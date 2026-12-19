"""Modelos de datos compartidos por la API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

# Grupos de producto: deciden qué webs de segunda mano especializadas se enlazan (ver platforms.json).
CategoryGroup = Literal[
    "general", "electronica", "moda", "hogar", "deporte", "libros_ocio", "musica", "infantil", "motor", "coleccionismo"
]


class ProductProfile(BaseModel):
    """Lo que la IA entiende del objeto nuevo que el usuario quiere comprar."""

    name: str = Field(description="Nombre corto y claro del producto, en español")
    brand: str | None = Field(default=None, description="Marca, si se conoce")
    model: str | None = Field(default=None, description="Modelo o referencia, si se conoce")
    category: str = Field(
        description="Categoría general (p. ej. 'móviles', 'muebles', 'ropa'). En vehículos: 'coches', 'motos', "
        "'furgonetas' o 'recambios'"
    )
    category_group: CategoryGroup = Field(
        default="general",
        description="Grupo del producto: electronica (móviles, ordenadores, consolas, electrodomésticos pequeños), "
        "moda (ropa, calzado, bolsos, joyas), hogar (muebles, decoración, cocina), deporte (bicis, material "
        "deportivo), libros_ocio (libros, videojuegos, películas, juegos de mesa), musica (instrumentos y equipo "
        "de sonido), infantil (bebés y niños), motor (coches, motos y recambios), coleccionismo (antigüedades, "
        "monedas, arte) o general si no encaja en ninguno",
    )
    materials: list[str] = Field(default_factory=list, description="Materiales principales")
    key_features: list[str] = Field(default_factory=list, description="3-6 características clave")
    new_price_eur: float | None = Field(default=None, description="Precio nuevo en euros, si aparece")
    search_queries: list[str] = Field(
        description="2-4 búsquedas cortas (2-5 palabras) para encontrar este objeto o similares de segunda mano, "
        "de la más específica a la más general"
    )


class SearchByUrlRequest(BaseModel):
    url: HttpUrl
    notes: str | None = Field(default=None, max_length=1000)
    # Ciudad del usuario (clave de cities.py) para Facebook Marketplace. Si no está en la lista, no se usa.
    city: str | None = Field(default=None, max_length=40)


# Tope del precio máximo que se admite (de sobra para un coche); también evita valores como «inf».
MAX_PRICE_LIMIT_EUR = 10_000_000


class SearchByTextRequest(BaseModel):
    """Búsqueda describiendo el objeto con palabras, sin enlace ni foto."""

    description: str = Field(min_length=3, max_length=1000)
    # Lo más que el usuario quiere gastar: se descartan los anuncios más caros.
    max_price_eur: float | None = Field(default=None, gt=0, le=MAX_PRICE_LIMIT_EUR)
    # Ciudad del usuario (clave de cities.py) para Facebook Marketplace. Si no está en la lista, no se usa.
    city: str | None = Field(default=None, max_length=40)


class Listing(BaseModel):
    """Un anuncio de segunda mano normalizado, venga de la plataforma que venga."""

    id: str
    platform: str
    title: str
    price_eur: float | None = None
    url: str
    image: str | None = None
    location: str | None = None
    condition: str | None = None
    similarity: int | None = Field(default=None, ge=0, le=100)
    match_type: Literal["exact", "similar"] | None = None
    savings_eur: float | None = None
    savings_pct: float | None = None
    sponsored: bool = False


class PlatformLink(BaseModel):
    """Plataformas sin API: enlazamos directamente a su búsqueda."""

    platform: str
    name: str
    url: str


class PlatformStatus(BaseModel):
    platform: str
    name: str
    ok: bool
    count: int = 0
    error: str | None = None


class EstimatedPrice(BaseModel):
    """Precio nuevo encontrado buscando el producto en internet, cuando la tienda o el análisis no lo dan.
    Solo sirve para calcular el ahorro: no se usa para descartar anuncios."""

    price_eur: float
    source_url: str
    source_name: str


class SearchResponse(BaseModel):
    product: ProductProfile
    source_image: str | None = None
    # Precio nuevo aproximado (búsqueda web) si product.new_price_eur es None.
    estimated_new_price: EstimatedPrice | None = None
    listings: list[Listing]
    links: list[PlatformLink]
    platforms: list[PlatformStatus]
    best_savings_pct: float | None = None
    max_price_eur: float | None = None
    demo_mode: bool = False
    ai_enabled: bool = True
    # Para pedir más anuncios con POST /api/search/more; None si no quedan más.
    next_cursor: str | None = None


class SearchMoreRequest(BaseModel):
    """Siguiente tanda de anuncios de una búsqueda (botón «Ver más»)."""

    cursor: str = Field(min_length=1, max_length=60_000)


class SearchMoreResponse(BaseModel):
    listings: list[Listing]
    platforms: list[PlatformStatus]
    next_cursor: str | None = None
