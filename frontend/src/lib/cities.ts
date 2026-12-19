/**
 * Ciudades que se pueden elegir en el buscador: con ellas, las webs de anuncios entre particulares (Wallapop,
 * Milanuncios, Facebook Marketplace, Coches.net y AutoScout24) buscan alrededor de la ciudad. Las claves son las de backend/app/cities.py, que guarda el
 * identificador de Facebook de cada una: si se añade o quita una ciudad allí, hay que reflejarlo también aquí
 * (hay un test que lo comprueba). `facebook: false` marca las que Facebook no tiene (su identificador es None):
 * se pueden elegir, pero no se busca en Facebook, y el buscador lo avisa.
 * Los nombres son los que usa cada ciudad y no se traducen. Van en orden alfabético.
 */
export type City = { key: string; name: string; facebook?: false };

export const CITIES: City[] = [
  { key: "a-coruna", name: "A Coruña" },
  { key: "albacete", name: "Albacete", facebook: false },
  { key: "alicante", name: "Alicante" },
  { key: "almeria", name: "Almería", facebook: false },
  { key: "avila", name: "Ávila" },
  { key: "badajoz", name: "Badajoz" },
  { key: "barcelona", name: "Barcelona" },
  { key: "bilbao", name: "Bilbao" },
  { key: "burgos", name: "Burgos" },
  { key: "caceres", name: "Cáceres", facebook: false },
  { key: "cadiz", name: "Cádiz" },
  { key: "cartagena", name: "Cartagena" },
  { key: "castellon", name: "Castellón de la Plana" },
  { key: "ceuta", name: "Ceuta", facebook: false },
  { key: "ciudad-real", name: "Ciudad Real", facebook: false },
  { key: "cordoba", name: "Córdoba" },
  { key: "cuenca", name: "Cuenca", facebook: false },
  { key: "elche", name: "Elche" },
  { key: "gijon", name: "Gijón" },
  { key: "girona", name: "Girona" },
  { key: "granada", name: "Granada" },
  { key: "guadalajara", name: "Guadalajara" },
  { key: "huelva", name: "Huelva" },
  { key: "huesca", name: "Huesca" },
  { key: "jaen", name: "Jaén", facebook: false },
  { key: "jerez", name: "Jerez de la Frontera" },
  { key: "las-palmas", name: "Las Palmas de Gran Canaria" },
  { key: "leon", name: "León" },
  { key: "lleida", name: "Lleida" },
  { key: "logrono", name: "Logroño" },
  { key: "lugo", name: "Lugo", facebook: false },
  { key: "madrid", name: "Madrid" },
  { key: "malaga", name: "Málaga" },
  { key: "marbella", name: "Marbella" },
  { key: "melilla", name: "Melilla", facebook: false },
  { key: "murcia", name: "Murcia" },
  { key: "ourense", name: "Ourense", facebook: false },
  { key: "oviedo", name: "Oviedo" },
  { key: "palencia", name: "Palencia" },
  { key: "palma", name: "Palma" },
  { key: "pamplona", name: "Pamplona" },
  { key: "pontevedra", name: "Pontevedra" },
  { key: "salamanca", name: "Salamanca", facebook: false },
  { key: "san-sebastian", name: "San Sebastián" },
  { key: "santa-cruz-de-tenerife", name: "Santa Cruz de Tenerife" },
  { key: "santander", name: "Santander" },
  { key: "santiago-de-compostela", name: "Santiago de Compostela" },
  { key: "segovia", name: "Segovia" },
  { key: "sevilla", name: "Sevilla" },
  { key: "soria", name: "Soria", facebook: false },
  { key: "tarragona", name: "Tarragona" },
  { key: "teruel", name: "Teruel" },
  { key: "toledo", name: "Toledo" },
  { key: "valencia", name: "Valencia" },
  { key: "valladolid", name: "Valladolid" },
  { key: "vigo", name: "Vigo" },
  { key: "vitoria", name: "Vitoria-Gasteiz" },
  { key: "zamora", name: "Zamora", facebook: false },
  { key: "zaragoza", name: "Zaragoza" },
];

/** Clave del navegador donde se recuerda la ciudad elegida (no sale del navegador salvo en cada búsqueda). */
export const CITY_STORAGE_KEY = "alter-ciudad";

/** Texto sin tildes ni mayúsculas, para buscar «avila» o «LOGRONO» y encontrar Ávila y Logroño. */
function plain(text: string): string {
  return text
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .trim();
}

/** Ciudades que encajan con lo escrito: primero las que empiezan así y después las que lo contienen en otra palabra. */
export function searchCities(query: string): City[] {
  const q = plain(query);
  if (!q) return CITIES;
  const starts: City[] = [];
  const contains: City[] = [];
  for (const city of CITIES) {
    const name = plain(city.name);
    if (name.startsWith(q)) starts.push(city);
    else if (name.includes(q)) contains.push(city);
  }
  return [...starts, ...contains];
}
