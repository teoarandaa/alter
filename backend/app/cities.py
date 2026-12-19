"""Ciudades que el usuario puede elegir en el buscador, para ver anuncios cerca de él.

Cada web recibe la ciudad a su manera (platforms.py: LOCATION_INPUTS y LOCATION_URL_PARAMS):
- Wallapop: coordenadas del centro y un radio de LOCAL_RADIUS_KM. Sin ciudad, su scraper busca en toda España
  pero centrado en Madrid.
- Milanuncios: la provincia, como la escribe Milanuncios (`vizcaya`, `las_palmas`…). Un nombre que no reconoce
  hace fallar la búsqueda en esa web: todas se comprobaron con su scraper en diciembre de 2026.
- Coches.net y AutoScout24: el código postal del centro y el mismo radio.
- Facebook Marketplace: su identificador numérico de ciudad, porque con un nombre que no reconoce se va a otra
  ciudad sin avisar (con «sevilla» salían anuncios de Carolina del Norte). Los identificadores salen de Wikidata
  (propiedad P1997) o de la ficha de ciudad (`city_page`) que trae cada anuncio del scraper (diciembre de 2026).
  Las de Wikidata se comprobaron una a una; las de `city_page` no todas, pero ese identificador sirve igual en la
  URL (se comprobó con Zaragoza). None = Facebook no la tiene: no se busca en Facebook en esa ciudad. Para
  conseguir uno, lo más barato es mirar la `city_page` de los anuncios de una ciudad cercana buscando sin palabra
  clave (/marketplace/<id>/), que abarca unos 90 km.
eBay, Vinted y las tiendas de reacondicionados envían a toda España: se buscan igual, con o sin ciudad.

La lista que ve el usuario está en frontend/src/lib/cities.ts, con las mismas claves (hay un test que lo comprueba).
"""

from __future__ import annotations

from dataclasses import dataclass

# Radio de búsqueda alrededor de la ciudad en las webs que lo permiten (Facebook usa el suyo, de unos 60 km).
LOCAL_RADIUS_KM = 50
# Facebook no deja fijar el radio y, si hay pocos anuncios cerca, rellena con otros de cualquier distancia: se
# descartan los que están más lejos que esto (los 50 km y un margen, porque cada anuncio se sitúa en el centro
# de su municipio). Ver geo.py.
FACEBOOK_MAX_KM = 65


@dataclass(frozen=True)
class City:
    lat: float
    lon: float
    postal_code: str  # del centro de la ciudad
    province: str  # como la escribe Milanuncios
    facebook_id: str | None


CITIES: dict[str, City] = {
    "a-coruna": City(43.3623, -8.4115, "15001", "a_coruna", "106559359380512"),
    "albacete": City(38.9943, -1.8585, "02001", "albacete", None),
    "alicante": City(38.3452, -0.4810, "03001", "alicante", "110390408990276"),
    "almeria": City(36.8340, -2.4637, "04001", "almeria", None),
    "avila": City(40.6565, -4.6818, "05001", "avila", "113972385284243"),
    "badajoz": City(38.8794, -6.9707, "06001", "badajoz", "106076002765760"),
    "barcelona": City(41.3874, 2.1686, "08001", "barcelona", "106287062743373"),
    "bilbao": City(43.2630, -2.9350, "48001", "vizcaya", "110875455606568"),
    "burgos": City(42.3439, -3.6969, "09001", "burgos", "108603409170401"),
    "caceres": City(39.4753, -6.3724, "10001", "caceres", None),
    "cadiz": City(36.5271, -6.2886, "11001", "cadiz", "107993639228077"),
    "cartagena": City(37.6257, -0.9966, "30201", "murcia", "101473771390374"),
    "castellon": City(39.9864, -0.0513, "12001", "castellon", "111016872255648"),
    "ceuta": City(35.8894, -5.3213, "51001", "ceuta", None),
    "ciudad-real": City(38.9848, -3.9274, "13001", "ciudad_real", None),
    "cordoba": City(37.8882, -4.7794, "14001", "cordoba", "108957072462073"),
    "cuenca": City(40.0704, -2.1374, "16001", "cuenca", None),
    "elche": City(38.2669, -0.6983, "03201", "alicante", "107482062615172"),
    "gijon": City(43.5322, -5.6611, "33201", "asturias", "106445742726598"),
    "girona": City(41.9794, 2.8214, "17001", "girona", "108078479225703"),
    "granada": City(37.1773, -3.5986, "18001", "granada", "110664458955950"),
    "guadalajara": City(40.6333, -3.1667, "19001", "guadalajara", "108571192503523"),
    "huelva": City(37.2614, -6.9447, "21001", "huelva", "106275389411940"),
    "huesca": City(42.1401, -0.4089, "22001", "huesca", "106139696083086"),
    "jaen": City(37.7796, -3.7849, "23001", "jaen", None),
    "jerez": City(36.6850, -6.1261, "11401", "cadiz", "115110601837918"),
    "las-palmas": City(28.1235, -15.4363, "35001", "las_palmas", "111529002197764"),
    "leon": City(42.5987, -5.5671, "24001", "leon", "112984052045516"),
    "lleida": City(41.6176, 0.6200, "25001", "lleida", "101904699851226"),
    "logrono": City(42.4627, -2.4450, "26001", "la_rioja", "107498645946265"),
    "lugo": City(43.0097, -7.5560, "27001", "lugo", None),
    "madrid": City(40.4168, -3.7038, "28013", "madrid", "106504859386230"),
    "malaga": City(36.7213, -4.4214, "29001", "malaga", "114807985198048"),
    "marbella": City(36.5101, -4.8825, "29601", "malaga", "108331215864513"),
    "melilla": City(35.2923, -2.9381, "52001", "melilla", None),
    "murcia": City(37.9922, -1.1307, "30001", "murcia", "110546248974344"),
    "ourense": City(42.3358, -7.8639, "32001", "ourense", None),
    "oviedo": City(43.3614, -5.8593, "33001", "asturias", "115252891819656"),
    "palencia": City(42.0095, -4.5288, "34001", "palencia", "108242455870341"),
    "palma": City(39.5696, 2.6502, "07001", "baleares", "106466316056863"),
    "pamplona": City(42.8125, -1.6458, "31001", "navarra", "114830741863254"),
    "pontevedra": City(42.4310, -8.6444, "36001", "pontevedra", "114625211883488"),
    "salamanca": City(40.9701, -5.6635, "37001", "salamanca", None),
    "san-sebastian": City(43.3183, -1.9812, "20001", "guipuzcoa", "110201509003204"),
    "santa-cruz-de-tenerife": City(28.4636, -16.2518, "38001", "santa_cruz_de_tenerife", "105691122798030"),
    "santander": City(43.4623, -3.8100, "39001", "cantabria", "104002292969382"),
    "santiago-de-compostela": City(42.8782, -8.5448, "15701", "a_coruna", "106316556073266"),
    "segovia": City(40.9429, -4.1088, "40001", "segovia", "112408052112026"),
    "sevilla": City(37.3891, -5.9845, "41001", "sevilla", "111812165504902"),
    "soria": City(41.7666, -2.4790, "42001", "soria", None),
    "tarragona": City(41.1189, 1.2445, "43001", "tarragona", "110474335646794"),
    "teruel": City(40.3456, -1.1065, "44001", "teruel", "104091056293831"),
    "toledo": City(39.8628, -4.0273, "45001", "toledo", "108439919176942"),
    "valencia": City(39.4699, -0.3763, "46001", "valencia", "271963079548530"),
    "valladolid": City(41.6523, -4.7245, "47001", "valladolid", "108236755863231"),
    "vigo": City(42.2406, -8.7207, "36201", "pontevedra", "111561865529958"),
    "vitoria": City(42.8467, -2.6716, "01001", "alava", "109067125788555"),
    "zamora": City(41.5034, -5.7467, "49001", "zamora", None),
    "zaragoza": City(41.6488, -0.8891, "50001", "zaragoza", "106252896078918"),
}


def get_city(key: str | None) -> City | None:
    """La ciudad elegida, o None si no hay o no está en la lista (entonces se busca en toda España)."""
    return CITIES.get(key) if key else None


def facebook_city_id(key: str | None) -> str | None:
    """Identificador de Facebook de la ciudad elegida, o None si no hay ciudad, no está en la lista o Facebook no
    la tiene: en esos casos no se busca en Facebook Marketplace."""
    city = get_city(key)
    return city.facebook_id if city else None
