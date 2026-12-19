# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Alter (alter2mano.es) busca de segunda mano lo que el usuario iba a comprar nuevo: a partir de un enlace de tienda,
una foto o una descripción, Claude identifica el producto y se buscan anuncios en webs de segunda mano vía Apify.
Todo el proyecto (código, comentarios, textos, commits) está en castellano. Los mensajes de commit usan infinitivo
y frase corta: «Añadir …», «Quitar …», «Buscar coches en …».

## Comandos

```bash
./run.sh                 # backend (8000) + frontend (3000) juntos; en Windows, desde Git Bash
./run.sh --prod          # frontend compilado en modo producción
./run.sh --install       # reinstala dependencias antes de arrancar
```

Backend (`backend/`, Python 3.10+, entorno en `backend/.venv`):

```bash
uvicorn app.main:app --reload --port 8000
python -m pytest                                   # todos los tests (desde backend/)
python -m pytest tests/test_core.py::test_parse_price   # un solo test
```

Frontend (`frontend/`): `npm run dev`, `npm run build`, `npm run lint`. No hay tests de frontend; `npm run build`
es la comprobación de tipos.

`.claude/launch.json` define las configuraciones `backend` y `frontend` para arrancarlos desde Claude Code.

Subagentes en `.claude/agents/` (explorador, planificador, programador, revisor, disenador-web, linguista,
marketing, experiencia-usuario). La guía visual y de tono está en la skill `.claude/skills/estilo-web/`: úsala al
tocar componentes o textos visibles.

## Next.js 16

`frontend/AGENTS.md`: esta versión de Next.js tiene cambios incompatibles con lo que conoces. Antes de escribir
código de Next.js, lee la guía correspondiente en `frontend/node_modules/next/dist/docs/` y respeta los avisos de
obsolescencia. Ejemplos ya usados aquí: el middleware se llama `src/proxy.ts` (función `proxy`), y el idioma se lee
con `lang()` de `next/root-params`.

## Arquitectura

### Backend (FastAPI, `backend/app/`)

Flujo de una búsqueda (`POST /api/search/url | text | image` en `main.py`):

1. `product_page.py` descarga la página de la tienda (con `assert_safe_url` contra SSRF) y extrae título, precio,
   JSON-LD e imagen.
2. `ai.py` llama a Claude para obtener un `ProductProfile` estructurado (nombre, marca, precio nuevo, grupo/categoría,
   2-4 búsquedas de más específica a más general). Usa salida estructurada estricta: el esquema de `schemas.py`
   debe seguir siendo compatible (hay un test para ello).
3. `platforms.py` lanza los actores de Apify que encajan con el grupo del producto, con concurrencia limitada por
   `ALTER_APIFY_MAX_CONCURRENCY`, y normaliza cada respuesta a `Listing`. Si la búsqueda específica da pocos
   resultados, prueba la siguiente. En foto y texto el usuario puede poner un precio máximo (`max_price_eur`, no se
   le pasa a Claude): cada actor lo recibe como campo (`MAX_PRICE_FIELDS`) o en su URL (`MAX_PRICE_URL_PARAMS`), y
   `search.py` descarta después lo que lo pasa (`within_budget`). El precio máximo nunca se usa como precio nuevo.
4. `ai.py` vuelve a llamar a Claude para clasificar cada anuncio (igual / similar / descartado).
   Si el perfil no trae precio nuevo (y no es un vehículo), `ai.find_new_price` lo busca con Claude a la vez que el
   paso 3 (`ALTER_PRICE_SEARCH`, `CLAUDE_PRICE_MODEL`): en la búsqueda por enlace abre antes la página de la tienda
   (`web_fetch`) y si no busca en otras (`web_search`); con foto o texto, solo si hay marca y modelo. Sale en
   `SearchResponse.estimated_new_price`, viaja en el cursor de «Ver más» y solo da el ahorro
   (`apply_estimated_savings`): nunca descarta anuncios, porque puede estar mal.
5. `search.py` calcula el ahorro y ordena: coincidencias exactas → prioridad de plataforma → parecido → precio.
6. Las webs sin scraper se devuelven como enlaces de búsqueda (`build_links`), filtradas por `categories`.
7. La respuesta trae `next_cursor` para el botón «Ver más» (`POST /api/search/more`, `load_more` en `search.py`):
   un cursor firmado con HMAC (`cursor.py`) que lleva la ficha, el precio máximo, la búsqueda y el punto de cada web y los anuncios
   ya vistos, porque el backend no guarda estado. Solo Refurbed deja empezar en una página (`NATIVE_PAGING`): a las
   demás se les vuelven a pedir los anuncios anteriores y se saltan (`Batch.offset`), así que cada tanda cuesta
   más que la anterior. `ALTER_MAX_LOAD_MORE` limita las tandas por búsqueda. «Ver más» no cuenta como búsqueda
   en `usage.py` ni en las estadísticas.

`backend/platforms.json` es la fuente de verdad de cada plataforma: actor de Apify, `categories` (grupos a los que
aplica; `general` = siempre), `priority`, `max_results` y `sponsored`. Los patrocinios se gestionan solo cambiando
esos valores; los anuncios patrocinados deben llevar la etiqueta «Patrocinado» y `rel="sponsored"` (normativa UE).
Añadir una plataforma (ver el commit «Buscar coches en Coches.net y AutoScout24») suele tocar: `platforms.json`,
la normalización en `platforms.py` (y cómo recibe el precio máximo), `demo.py`, tests en `test_core.py`, `frontend/src/lib/platforms.ts`,
`frontend/src/lib/api.ts`, sus textos en todos los diccionarios y el logo en `frontend/public/logos/<clave>.svg`.

Modos degradados que hay que conservar:
- Sin `APIFY_TOKEN` (o `ALTER_DEMO_MODE=1`): modo demo con anuncios de `demo.py`.
- Sin `ANTHROPIC_API_KEY`: heurísticas simples en lugar de Claude.

Panel de gastos: `admin.py` (`GET /api/admin/stats`, protegido por `ALTER_ADMIN_TOKEN`) consulta en vivo la Admin API
de Anthropic y Apify, sin almacenamiento propio. `usage.py` cuenta usuarios únicos al mes con un hash de
IP + navegador + sal mensual, guardado en el key-value store de Apify `alter-usage` (el hosting no tiene disco).
Nunca guardar IPs ni usar cookies para esto.

Panel de estadísticas (`/stats`, hermano de `/admin` y con la misma contraseña): `insights.py` acumula contadores
anónimos por mes de cada búsqueda hecha con IA (grupo, categoría, marca y modelo de Claude y precios de los
anuncios, salvo en búsquedas con precio máximo) y los vuelca, como `usage.py`, al store de Apify `alter-insights`; `stats.py` arma el informe de
`GET /api/admin/insights` (y `.csv`) con un umbral de anonimato (`min`, nunca menos de 5). Nunca guardar ahí texto
del usuario, enlaces, fotos, URLs de anuncios, IPs ni hashes. `ALTER_STATS_ENABLED=0` (preproducción, que comparte
`APIFY_TOKEN` con producción) hace que ni `usage` ni `insights` cuenten nada; los paneles siguen leyendo. En el
frontend, la contraseña y las piezas comunes de los dos paneles están en `components/panel/` y `lib/panel.ts`.

Toda la configuración se lee de variables de entorno en `config.py` (ver `backend/.env.example`). Ojo con el
modelo: el valor por defecto de `CLAUDE_MODEL` en `config.py` es `claude-opus-5-5`, pero `.env.example` (que
`run.sh` copia como `.env`) trae `claude-haiku-5-5`.

Vehículos: `vehicle_kind()` en `platforms.py` distingue coche / moto / otra cosa dentro del grupo `motor`. En
`platforms.json`, `vehicles` limita una web a ese tipo de vehículo (Coches.net, AutoScout24: solo coches),
`skip_vehicles` excluye una web general de los vehículos (Vinted) y `max_charge_usd` pone un tope de gasto por
búsqueda.

Ciudad del usuario (opcional; campo `city` de las tres búsquedas, viaja en el cursor de «Ver más»): es una clave de
`app/cities.py`. Wallapop, Milanuncios (provincia), Coches.net y AutoScout24 buscan alrededor de ella
(`with_location`, `LOCATION_INPUTS` y `LOCATION_URL_PARAMS` en `platforms.py`, como el precio máximo); eBay,
Vinted y las tiendas de reacondicionados (`NATIONWIDE`) se buscan en toda España. Facebook Marketplace
(`needs_city` en `platforms.json`) solo se consulta con ciudad, por el identificador numérico que guarda
`cities.py`; como Facebook rellena con anuncios lejanos cuando hay pocos cerca, `facebook_is_near` descarta los que
pasan de `FACEBOOK_MAX_KM`, situando su municipio con `geo.py` (municipios de GeoNames en `app/data/places.json.gz`,
regenerables con `backend/scripts/build_places.py`). Nunca poner en la URL de Facebook algo que escriba el usuario, y comprobar con el scraper cada ciudad nueva (con
un nombre que no conoce, Facebook busca en otra ciudad sin avisar). Las capitales sin identificador conocido llevan
`None`: se pueden elegir, pero no se busca en Facebook y el buscador lo avisa. El selector
(`components/CityPicker.tsx`) es un combobox que filtra por texto sin tener en cuenta las tildes; su lista está en
`frontend/src/lib/cities.ts` (un test comprueba que coincide con el backend). La ciudad se recuerda en
`localStorage`; a la analítica solo va si hay ciudad, nunca cuál.

### Frontend (Next.js App Router, `frontend/src/`)

- **Idiomas**: todas las páginas cuelgan de `app/[lang]/`. `proxy.ts` reescribe las URL sin prefijo a `/es/…` y
  redirige `/es/…` a la URL sin prefijo (el castellano nunca lleva prefijo). Los idiomas están en
  `i18n/locales.ts`; cada uno tiene un diccionario en `i18n/dictionaries/` tipado con `Dictionary` de `es.ts`, así
  que una clave nueva en `es.ts` hay que añadirla en todos los diccionarios. Los componentes de servidor obtienen
  los textos con `i18n/server.ts`. Guías y páginas legales solo existen en castellano (en otros idiomas se muestra
  `SpanishOnlyNotice` y la canónica apunta al castellano).
- **SEO**: metadatos por página desde `meta` de cada diccionario vía `pageMetadata()` en `lib/site.ts`; datos
  estructurados en `lib/structured-data.ts`; `sitemap.ts`, `robots.ts` y `opengraph-image.tsx`. Solo el dominio
  de producción se deja indexar. El plan y el estado del SEO están en `docs/SEO.md`.
- **Guías**: contenido en `content/guides.tsx`; opiniones de la portada en `content/valoraciones.json`.
- **Resultados**: `Results.tsx` enseña 30 anuncios cada vez (`PAGE_SIZE`). Guarda los que sobran de cada tanda y
  solo pide más al backend (`loadMore`) cuando no quedan 30 guardados.
- **API**: `lib/api.ts` llama al backend en `NEXT_PUBLIC_API_URL`. `BackendWarmup` despierta el backend (hosting
  gratuito que se duerme).
- **Analítica**: Umami (`lib/analytics.ts`), sin cookies; solo se activa con `NEXT_PUBLIC_UMAMI_WEBSITE_ID` y no
  cuenta búsquedas en local. Nunca enviar URLs completas, textos del usuario ni fotos.
- **Legal**: datos del titular desde `ALTER_LEGAL_*` (no van en el repo).
- `lib/adsense-error-protection.ts` es código copiado tal cual de AdSense: no editarlo, solo sustituirlo entero.
- Ilustraciones de unDraw en `public/illustrations/` se descargan a mano (la licencia prohíbe automatizarlo); ver
  `lib/illustrations.ts` y el README.

Las variables `NEXT_PUBLIC_*` se fijan al compilar: cambiarlas requiere `npm run build`.
