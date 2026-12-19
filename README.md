# Alter — Alternativas que ayudan al planeta

Alter busca de segunda mano lo que ibas a comprar nuevo. Pegas el enlace de la tienda, subes una foto o
simplemente lo describes; la IA entiende qué es el objeto y lo busca en las principales webs de segunda mano.
Recibes enlaces directos a los anuncios, el precio de cada uno y el % de ahorro frente al precio nuevo.

## Estructura

```
backend/    API en Python (FastAPI) + Claude API + Apify
frontend/   Web en Next.js 16 + TypeScript + Tailwind + Motion
```

### Cómo funciona una búsqueda

1. **Entrada**: enlace de la tienda (`POST /api/search/url`), foto + descripción (`POST /api/search/image`) o solo
   una descripción escrita (`POST /api/search/text`). En foto y texto se puede indicar además un **precio máximo**
   (`max_price_eur`): lo más que el usuario quiere gastar.
2. **Análisis** (`backend/app/ai.py`): Claude lee la página del producto (título, precio, JSON-LD, imagen) o la foto
   y devuelve una ficha estructurada: nombre, marca, modelo, materiales, precio nuevo y 2-4 búsquedas. Si no hay
   precio nuevo, Claude lo busca en internet (`find_new_price`, a la vez que el paso 3): en la búsqueda por enlace
   abre antes la página de la tienda con su lector web (`web_fetch`), que entra en muchas tiendas que bloquean
   nuestra descarga, y si no, busca en otras tiendas (`web_search`); con foto o texto, solo si hay marca y modelo. Ese precio aproximado sale en la ficha con «≈» y la tienda, y solo sirve para calcular el ahorro: no
   descarta anuncios. Se desactiva con `ALTER_PRICE_SEARCH=0`.
3. **Búsqueda** (`backend/app/platforms.py`): se lanzan los scrapers de Apify que encajan con el producto:
   Wallapop, Milanuncios, Vinted y eBay siempre (y Facebook Marketplace si el usuario elige su ciudad), y además
   Back Market, Refurbed y CeX si es electrónica (CeX también para videojuegos y películas). Si el producto es un coche (no recambios, motos ni
   equipamiento), se buscan también Coches.net y AutoScout24, por marca y modelo porque no admiten texto libre.
   Vinted no se consulta para coches ni motos, porque no vende vehículos; las motos se buscan en Wallapop,
   Milanuncios, eBay y Facebook Marketplace. El usuario puede elegir su ciudad en el buscador (opcional, la
   recuerda el navegador): Wallapop, Coches.net y AutoScout24 buscan entonces a unos 50 km
   (`LOCAL_RADIUS_KM`), Milanuncios en su provincia y Facebook Marketplace alrededor de ella; eBay, Vinted y las
   tiendas de reacondicionados, que envían, en toda España. Sin ciudad no se busca en Facebook, que solo enseña
   anuncios alrededor de una. Facebook no deja fijar el radio y, si encuentra pocos anuncios cerca, rellena con
   otros de cualquier distancia: `backend/app/geo.py` sitúa el municipio de cada anuncio con los datos de
   GeoNames (`backend/app/data/places.json.gz`) y descarta los que están a más de 65 km (`FACEBOOK_MAX_KM`). `backend/app/cities.py` guarda los datos de cada ciudad (coordenadas, código
   postal, provincia de Milanuncios e identificador numérico de Facebook, porque con un nombre que no reconoce
   busca en otra ciudad sin avisar). Están todas las capitales de provincia, Ceuta, Melilla y algunas ciudades grandes; las que Facebook
   no tiene (sin identificador conocido) se pueden elegir, pero no se busca en Facebook. La lista del buscador,
   que se filtra escribiendo, está en `frontend/src/lib/cities.ts`. Si la búsqueda más específica da pocos resultados, se prueba la siguiente más general.
   Con precio máximo, cada web busca solo hasta ese precio (`MAX_PRICE_FIELDS` y `MAX_PRICE_URL_PARAMS`; CeX no lo
   admite) y después se descartan los anuncios que lo pasan, antes de puntuarlos con Claude.
4. **Comparación**: Claude puntúa cada anuncio (mismo producto / similar / descartado) y se calcula el ahorro.
5. **Orden** (`backend/app/search.py`): primero coincidencias exactas; dentro, las plataformas con más
   prioridad; después las más parecidas y las más baratas.
6. Otras webs sin API se muestran como enlaces directos a su búsqueda, **solo las que encajan con el producto**:
   Claude clasifica el producto en un grupo (electrónica, moda, hogar, libros y ocio, música…) y cada web de
   `backend/platforms.json` indica sus grupos en `categories`. Las de grupo `general` salen siempre.

   | Grupo | Webs enlazadas |
   | --- | --- |
   | Siempre | Cash Converters, Secondbest, Todocolección |
   | Electrónica | Rebuy (Back Market, Refurbed y CeX dan anuncios dentro de Alter) |
   | Moda | Vestiaire Collective, Percentil, Etsy (vintage) |
   | Hogar y coleccionismo | Etsy (vintage) |
   | Libros y ocio | Iberlibro, Rebuy |
   | Música | Reverb |
   | Infantil | Percentil |

### Patrocinios (estrategia de negocio)

`backend/platforms.json` controla, por plataforma, `priority` (sale antes), `max_results` (cuántos anuncios
pide en cada tanda) y `sponsored`. Al cerrar un acuerdo con una plataforma, basta con subir esos valores. Los anuncios
patrocinados llevan la etiqueta «Patrocinado» y `rel="sponsored"`: la normativa de consumo de la UE obliga a
indicar cuándo un resultado aparece destacado por pago.

## Puesta en marcha

### Todo de una vez

```bash
./run.sh
```

Necesita Python 3.10+ y Node.js. La primera vez crea el entorno virtual, instala las dependencias y copia los
`.env` de ejemplo; después arranca backend y frontend juntos (Ctrl+C para los dos). En Windows, ejecútalo desde
Git Bash.

| Opción | Qué hace |
| --- | --- |
| `./run.sh --prod` | Compila el frontend y lo sirve en modo producción |
| `./run.sh --install` | Reinstala las dependencias antes de arrancar |
| `BACKEND_PORT=8001 FRONTEND_PORT=3001 ./run.sh` | Usa otros puertos |

### Por separado

#### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # en Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # y rellena ANTHROPIC_API_KEY y APIFY_TOKEN
uvicorn app.main:app --reload --port 8000
```

Sin `APIFY_TOKEN` funciona en **modo demo** (anuncios de ejemplo que enlazan a la búsqueda real de cada web).
Sin `ANTHROPIC_API_KEY` el análisis usa heurísticas simples. Con ambas claves, todo es real.

Tests: `python -m pytest`

#### Frontend

```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Abre http://localhost:3000.

## Costes a tener en cuenta

- **Claude API**: 2 llamadas por búsqueda (análisis + comparación), y una tercera con búsqueda web (~1 céntimo
  más) cuando falta el precio nuevo, con el modelo de `CLAUDE_MODEL` en `.env`.
  `.env.example` trae `claude-haiku-5-5`; si la variable no existe, se usa `claude-opus-5-5` (`config.py`).
- **Apify**: cada scraper cobra por resultado. Precios aproximados por resultado (plan gratuito, noviembre de 2026):
  Back Market 0,0025 $, Refurbed 0,00225 $ y CeX 0,001 $; con 8 resultados cada uno, una búsqueda de electrónica
  cuesta unos 0,05 $ más que una normal. `max_results` en `platforms.json` limita cuántos anuncios
  se piden por plataforma. Coches.net y AutoScout24 tienen además un tope de 0,05 $ por búsqueda
  (`max_charge_usd`). Facebook Marketplace es el más caro: unos 0,005 $ por anuncio (0,04 $ por búsqueda con 8),
  solo cuando el usuario elige ciudad.
- **«Ver más»**: la web enseña los anuncios de 30 en 30 y solo vuelve a consultar los scrapers cuando no le quedan
  30 guardados. Salvo Refurbed, ninguno deja empezar en la página 2, así que cada tanda vuelve a pedir (y pagar)
  los anuncios anteriores: en un producto general, el primer «Ver más» cuesta unos 0,17 $ y el quinto unos 0,45 $
  (en electrónica, más o menos el doble). `ALTER_MAX_LOAD_MORE` (5 por defecto) limita las tandas por búsqueda.
- **Límites del plan gratuito de Apify**: 5 scrapers a la vez y 16 GB de memoria en total. Alter lanza como mucho
  `ALTER_APIFY_MAX_CONCURRENCY` (4 por defecto) a la vez dentro de cada búsqueda, pero con varios usuarios buscando
  al mismo tiempo se superaría el límite: al publicar hace falta un plan de pago.
- **Vestiaire Collective, Reverb y Etsy** tienen scraper en Apify, pero devuelven anuncios de EE. UU. en dólares
  (y Etsy tarda más de un minuto), así que de momento solo se enlazan.

## Panel de gastos (`/admin`)

Página privada que junta en un sitio lo que cuesta Alter: gasto en Claude y en Apify, gasto por día (o por
semana o mes), gasto por web (qué scraper sale más caro) y **coste por búsqueda**. Se puede ver el ciclo de
facturación actual de Apify, 1 día, 1 semana, 1, 3 o 6 meses, 1 año o todo el histórico. Claude solo da datos del
último año (y desde 2026). No guarda nada:
cada vez que se abre consulta los servicios (con 5 minutos de caché). No aparece en el menú ni en el sitemap y
pide a los buscadores que no la indexen.

Se configura en el **backend** (`backend/.env` o las variables de entorno del hosting):

| Variable | Para qué | Dónde se consigue |
| --- | --- | --- |
| `ALTER_ADMIN_TOKEN` | Contraseña del panel. Sin ella, el panel no existe | Inventa una larga y aleatoria |
| `ANTHROPIC_ADMIN_KEY` | Gasto en Claude (llega con 4-24 h de retraso) | Claude Console → Settings → Admin keys (`sk-ant-admin…`). No es la `ANTHROPIC_API_KEY` |

Apify usa el `APIFY_TOKEN` de siempre. Cada bloque funciona por separado: si falta una clave, ese bloque dice
qué falta y el resto se muestra igual. Las búsquedas se estiman con las ejecuciones de los scrapers generalistas
(Wallapop, Milanuncios…), que se consultan en todas; las cifras exactas de uso están en Umami.

**Coste por usuario al mes.** El panel divide el gasto de cada mes natural entre las personas distintas que han
buscado ese mes, y muestra su evolución (últimos 12 meses) para ver si el coste por usuario sube o baja. Para
contarlas, el backend convierte cada búsqueda en un hash irreversible de IP + navegador + una sal secreta que cambia
cada mes: no se guardan IPs, no se usan cookies ni nada en el dispositivo, y no se puede seguir a nadie de un mes a
otro. Los recuentos se guardan en un almacén clave-valor de Apify llamado `alter-usage` (Render gratuito no tiene
disco). La sal sale de `ALTER_USAGE_SALT` o, si no existe, del `APIFY_TOKEN`; si cambia, el mes en curso empieza a
contar de cero. El primer mes sale inflado porque los usuarios solo se cuentan desde que se activó el recuento.

El panel **solo informa**: para no llevarte sustos, pon también un límite de gasto mensual en Claude Console
(Settings → Limits) y en Apify (Settings → Usage & billing).

## Panel de estadísticas (`/stats`)

Página privada hermana de `/admin` (misma contraseña: si ya has entrado en uno, el otro no la pide) para ver
**cómo se usa Alter y qué se busca**: búsquedas del mes y variación con el anterior, porcentaje con resultados,
reparto por modo (enlace, texto o foto) y por grupo, productos más buscados con su precio medio, mediana
aproximada, rango y precio nuevo medio, categorías y marcas más buscadas y resultados por web. Se puede elegir el
mes y descargar todo en CSV para preparar informes de mercado. Cada bloque funciona por separado; más adelante
se añadirán ahí Umami, Search Console y afiliados.

**Privacidad.** El backend (`insights.py`) solo guarda contadores sumados por mes a partir de lo que identifica
Claude (grupo, categoría, marca y modelo) y de los precios de los anuncios encontrados (no los de búsquedas con
precio máximo, que solo traen los baratos): nunca la IP, ningún hash
del usuario, su texto, sus enlaces, sus fotos ni las URLs de los anuncios. No cuenta las búsquedas en local, en
modo demo ni las hechas sin IA. El panel solo muestra productos, categorías y marcas buscados al menos 10 veces
en el mes (se puede bajar a 5, nunca menos). Se guarda en el almacén de Apify `alter-insights`, un registro por
mes con 5.000 productos como mucho (los menos buscados se juntan en «otros»).

**Preproducción.** Producción y preproducción comparten `APIFY_TOKEN`, así que sus búsquedas irían a los mismos
almacenes. En el backend de preproducción hay que poner `ALTER_STATS_ENABLED=0`: así no cuenta nada (ni en
`alter-usage` ni en `alter-insights`), aunque `/admin` y `/stats` siguen mostrando los datos de producción. En
producción no hace falta ponerla: por defecto está activa.

## Despliegue

- Backend: cualquier instancia barata (Hetzner, Railway, Fly.io…) con
  `uvicorn app.main:app --host 0.0.0.0 --port 8000`. Pon la URL del frontend en `ALTER_ALLOWED_ORIGINS`.
- Frontend: Vercel o la misma instancia (`npm run build && npm start`). Configura `NEXT_PUBLIC_API_URL` y
  `NEXT_PUBLIC_SITE_URL`.
- Páginas legales (`/aviso-legal`, `/privacidad`, `/cookies`): los datos del titular que exige la LSSI se leen
  de `ALTER_LEGAL_OWNER`, `ALTER_LEGAL_TAX_ID` y `ALTER_LEGAL_ADDRESS`, para que no queden en el repositorio.
  Ponlas en las variables de entorno del frontend; si falta alguna, la página muestra un hueco «[…]» en amarillo.

## Ilustraciones

Las ilustraciones son de [unDraw](https://undraw.co): gratis, para uso comercial y sin atribución. Su licencia
**no permite descargarlas de forma automática ni enlazarlas desde su web**, así que se descargan a mano y se
guardan en `frontend/public/illustrations/`.

1. En unDraw, elige el color **#6C3CE1** (selector de color de arriba).
2. Busca cada ilustración, descárgala en **SVG** y guárdala con este nombre:

| Archivo | Ilustración en unDraw | Dónde aparece |
| --- | --- | --- |
| `hero.svg` | Happy Customer | Portada, a la derecha del titular |
| `paso-1-enlace.svg` | Online shopping | Cómo funciona · paso 1 |
| `paso-2-busqueda.svg` | Searching Everywhere | Cómo funciona · paso 2 |
| `paso-3-ahorro.svg` | Price Drop Alert | Cómo funciona · paso 3 |
| `impacto.svg` | Eco conscious | Sección de impacto |
| `sin-resultados.svg` | Empty cart | Búsqueda sin resultados |
| `final.svg` | Window shopping | Llamada final |

Las que falten no se muestran (los pasos usan un icono), así que se pueden añadir poco a poco. La lista está
también en `frontend/src/lib/illustrations.ts`.

Si una ilustración se descarga con el violeta por defecto de unDraw (`#6C63FF`), se pasa al de Alter con:

```bash
sed -i 's/#6[cC]63[fF][fF]/#6C3CE1/g' frontend/public/illustrations/*.svg
```

## Estadísticas (Umami)

La web está preparada para [Umami](https://umami.is): analítica **sin cookies y sin datos personales**, así que
no necesita banner de consentimiento. Mientras no se configure, no se carga ningún script ni se mide nada.

**Al publicar la web:**

1. Crea una cuenta gratuita en Umami Cloud y añade la web con su dominio.
2. Copia el *Website ID* en `NEXT_PUBLIC_UMAMI_WEBSITE_ID` (en `frontend/.env.local` o en las variables de
   entorno del hosting) y el dominio en `NEXT_PUBLIC_UMAMI_DOMAINS`.
3. Vuelve a compilar el frontend (`npm run build`): las variables `NEXT_PUBLIC_*` se fijan al compilar.

Además de las visitas, se envían estos eventos (se ven en *Events* dentro de Umami):

| Evento | Cuándo | Datos |
| --- | --- | --- |
| `busqueda` | Una búsqueda termina bien | modo (enlace/foto/texto), tienda (solo el dominio), producto, marca, categoría, resultados, iguales, mejor ahorro, si se conocía el precio nuevo, si se encontró en internet, si puso precio máximo (sí/no), si eligió ciudad (sí/no, nunca cuál), si se usó IA |
| `clic_fuente_precio` | Se abre la tienda de donde sale el precio nuevo aproximado | — |
| `busqueda_error` | Una búsqueda falla | modo |
| `clic_anuncio` | Se abre un anuncio | plataforma, posición, orden, precio, % de ahorro, igual/similar, patrocinado |
| `clic_web_externa` | Se abre Cash Converters, Secondbest o Todocolección | plataforma |

Nunca se envían enlaces completos, textos escritos por el usuario ni fotos. Se respeta la opción «No rastrear»
del navegador. Cuando la web sea pública, conviene mencionarlo en una página de política de privacidad.

## Datos geográficos

`backend/app/data/places.json.gz` tiene los municipios de España con sus coordenadas, de
[GeoNames](https://www.geonames.org) (licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Se
regenera con `backend/scripts/build_places.py` (las instrucciones están en el propio script).

## Logos de las plataformas

Cada web tiene su logo en `frontend/public/logos/<clave>.svg` (o `.png`/`.webp` si la marca no publica SVG). Se
muestran en `/plataformas` y en las tarjetas de resultados; si falta el archivo, se usa un punto de color y el nombre.

| Archivo | Origen |
| --- | --- |
| `wallapop.svg`, `backmarket.svg`, `cex.svg`, `rebuy.svg`, `vinted.svg`, `vestiaire.svg`, `todocoleccion.svg` | SVG oficial de la cabecera de su web |
| `milanuncios.svg`, `ebay.svg`, `refurbed.svg`, `reverb.svg` | SVG incrustado en su web, con los colores fijados |
| `percentil.svg` | SVG de su web, pasado a su verde de marca (`#022F11`) porque el original es claro, para fondo oscuro |
| `cashconverters.svg` | Logotipo de Cash Converters (web de Australia/Reino Unido) en el magenta de la web española |
| `etsyvintage.svg` | Wikimedia Commons (dominio público) |
| `facebook.svg` | Icono de Facebook de 2023 de Wikimedia Commons (sin los metadatos de Inkscape); el texto «Marketplace» lo añade `PlatformMark.tsx` |
| `cochesnet.svg` | Logo que usa su propia web |
| `autoscout24.svg` | Logo horizontal de Wikimedia Commons |
| `secondbest.webp`, `iberlibro.png` | Imagen oficial de su web: estas marcas no publican el logo en SVG |

Los logos son marcas registradas de sus dueños y se usan solo para identificar cada web. Si se cierra un acuerdo
con alguna plataforma, conviene pedirle su kit de marca y sustituir el archivo.
