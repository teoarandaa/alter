/** Textos de la web en catalán (norma del IEC). Mismas claves que es.ts. */
import type { Dictionary } from "./es";

const ca: Dictionary = {
  meta: {
    homeTitle: "Alter · Cercador de segona mà: Wallapop, Vinted, eBay i més",
    homeDescription:
      "Enganxa un enllaç, puja una foto o descriu-lo: Alter cerca aquest producte de segona mà a Wallapop, Vinted, Milanuncios, eBay i més webs, i et diu quant estalvies. Gratis.",
    tagline: "Segona mà. Primera opció.",
    searchTitle: "Cerca de segona mà per enllaç, foto o text",
    searchDescription:
      "Enganxa l'enllaç del que anaves a comprar nou, puja una foto o descriu-lo i troba alternatives de segona mà a Wallapop, Vinted, Milanuncios, eBay i més.",
    platformsTitle: "{n} webs de segona mà a Espanya",
    platformsDescription:
      "Les {n} webs de segona mà on cerca Alter: Wallapop, Vinted, Milanuncios, eBay, Back Market, Vestiaire Collective i més, i què hi trobaràs a cadascuna.",
    guidesTitle: "Guies per comprar de segona mà",
    guidesDescription:
      "Guies pràctiques, en castellà, per comprar de segona mà sense ensurts: com evitar estafes i què cal revisar en mòbils, consoles, electrodomèstics, roba, coses de nadó i més.",
    ogSubtitle:
      "Enganxa un enllaç, puja una foto o descriu-lo: el cerquem a {n} webs de segona mà i et diem quant estalvies.",
    organization:
      "Cercador gratuït de segona mà: a partir d'un enllaç, una foto o una descripció, troba el producte a {n} webs com Wallapop, Vinted, Milanuncios o eBay i calcula quant estalvies respecte de comprar-lo nou.",
  },

  and: "i",

  nav: {
    label: "Principal",
    home: "Alter, inici",
    search: "Cercar",
    how: "Com funciona",
    guides: "Guies",
    coffee: "Convida'ns a un cafè",
  },

  language: {
    label: "Idioma",
    change: "Canvia l'idioma",
  },

  hero: {
    eyebrow: "El cercador de segona mà",
    title: "Segona mà.",
    highlight: "Primera opció.",
    text: "Enganxa l'enllaç del que anaves a comprar nou, puja una foto o simplement descriu-lo. Alter el troba de segona mà i et diu quant estalvies.",
    cta: "Cerca alternatives",
    how: "Com funciona",
  },

  home: {
    stepsTitle: "Així de fàcil.",
    steps: [
      {
        title: "Enganxa un enllaç,",
        altTitle: "una foto o descriu-lo.",
        text: "L'enllaç de la botiga on l'anaves a comprar nou, una foto o unes quantes paraules: «butaca de pell marró», «iPhone 13 128 GB»…",
      },
      {
        title: "La IA ho entén.",
        text: "Reconeix el producte i les seves característiques, i el cerca a les principals webs de segona mà.",
      },
      {
        title: "Tu estalvies.",
        text: "Enllaços directes a cada anunci, el seu preu i quant t'estalvies respecte de comprar-lo nou.",
      },
    ],
    impact:
      "Cada objecte que compres de segona mà és un objecte que no cal fabricar, empaquetar ni transportar. Reutilitzar hauria de ser tan fàcil com comprar nou. Ara ho és.",
    figures: [
      { eyebrow: "Plataformes", unit: "webs", label: "de segona mà en una sola cerca." },
      { eyebrow: "Preu", unit: "€", label: "Fer servir Alter és gratis." },
      { eyebrow: "El que necessites", unit: "enllaç", label: "o una foto, o unes paraules. Res més." },
    ],
    guidesTitle: "Compra de segona mà sense ensurts.",
    guidesIntro: "Què cal revisar abans de pagar, en guies curtes i pràctiques (en castellà).",
    readGuide: "Llegeix la guia",
    allGuides: "Mira totes les guies",
    finalTitle: "La teva propera compra ja existeix.",
    finalText: "Només cal trobar-la.",
    finalCta: "Comença a cercar",
  },

  reviews: {
    title: "Paraula de qui ja estalvia.",
    intro: "Opinions de persones que ja han trobat de segona mà el que anaven a comprar nou.",
    stars: "{n} de 5 estrelles",
    carousel: "Opinions",
    previous: "Opinió anterior",
    next: "Opinió següent",
    goTo: "Ves a l'opinió {n}",
    /** {brand} es la estrella y la palabra «Trustpilot». */
    trustpilot: "Escriu una ressenya a {brand}",
  },

  faq: {
    title: "Preguntes freqüents",
    items: [
      {
        question: "Què és Alter?",
        answer:
          "Un cercador de segona mà gratuït. Li dius què anaves a comprar nou, amb un enllaç, una foto o unes paraules, i el cerca alhora a {n} webs com Wallapop, Vinted, Milanuncios o eBay. Després t'ensenya els anuncis i quant estalvies respecte del preu nou.",
      },
      {
        question: "Quant costa fer servir Alter?",
        answer:
          "Res: és gratis i no cal registrar-se. La web es finança amb publicitat i amb acords amb algunes plataformes, els resultats de les quals es marquen com a «Patrocinat».",
      },
      {
        question: "A quines webs de segona mà cerca?",
        answer:
          "A {n}: {platforms}. Segons el que cerquis, t'ensenya els seus anuncis o et porta directament a la seva cerca. Tens el detall de cadascuna a [on cerquem](/plataformas).",
      },
      {
        question: "Alter ven els productes?",
        answer:
          "No. Cada resultat et porta a l'anunci a la web on està publicat, i la compra es fa allà, amb les seves condicions i la seva protecció al comprador. Abans de pagar, fes una ullada a [com comprar de segona mà sense que t'estafin](/guias/comprar-segunda-mano-sin-riesgos) (en castellà).",
      },
      {
        question: "Com funciona la cerca per foto?",
        answer:
          "Una intel·ligència artificial reconeix l'objecte de la foto (què és i, si es veu, la marca i el model) i el cerca a les webs de segona mà. La foto només es fa servir per a aquesta cerca i no es desa. Més detalls a la [política de privadesa](/privacidad) (en castellà).",
      },
      {
        question: "Per què comprar de segona mà?",
        answer:
          "Perquè sovint pagues força menys pel mateix i perquè cada objecte reutilitzat és un objecte que no cal fabricar, empaquetar ni transportar. Amb les comprovacions adequades, com les de les nostres [guies](/guias) (en castellà), és igual de segur que comprar nou.",
      },
    ],
  },

  searchPage: {
    title: "Què anaves a comprar?",
    subtitle: "El cerquem de segona mà per tu.",
    platforms: "Cerquem a {n} webs de segona mà.",
    seeWhich: "Mira quines",
    guides: "Guies per comprar sense ensurts",
  },

  search: {
    modesLabel: "Com vols cercar",
    modes: { url: "Enllaç", image: "Foto", text: "Text" },
    steps: [
      "Analitzant el producte…",
      "Cercant a Wallapop, Milanuncios, Vinted i eBay…",
      "Comparant cada anunci amb l'original…",
      "Calculant quant estalvies…",
    ],
    urlLabel: "Enllaç del producte nou",
    urlPlaceholder: "Enllaç del producte a la botiga",
    notesLabel: "Detalls opcionals",
    notesPlaceholder: "Detalls opcionals: talla, color, pressupost…",
    photoAlt: "Foto pujada",
    removePhoto: "Treu la foto",
    dropPhoto: "Arrossega una foto o tria'n una",
    photoFormats: "JPG, PNG o WEBP · fins a 5 MB",
    descriptionLabel: "Descripció de l'objecte",
    descriptionPlaceholder: "Descriu-lo si vols: marca, materials, mides…",
    maxPriceLabel: "Preu màxim en euros",
    maxPricePlaceholder: "Preu màxim en € (opcional)",
    maxPriceSuffix: "€ com a màxim",
    cityLabel: "La teva ciutat",
    cityNone: "La teva ciutat (opcional)",
    cityHint: "Tria la teva ciutat i veuràs anuncis a prop teu a Wallapop, Milanuncios i Facebook Marketplace.",
    cityNearHint: "Wallapop i Facebook Marketplace, a uns 50 km de {city}; Milanuncios, a la seva província. Les webs amb enviament, a tot Espanya.",
    citySearch: "Escriu la teva ciutat…",
    cityClear: "Treu la ciutat",
    cityNoResults: "No tenim aquesta ciutat. Prova amb la més propera.",
    cityWithoutFacebook: "sense Facebook",
    cityNoFacebook: "Wallapop, a uns 50 km de {city}; Milanuncios, a la seva província. Facebook Marketplace encara no està disponible aquí. Les webs amb enviament, a tot Espanya.",
    textLabel: "Descriu el que cerques",
    textPlaceholder: "Descriu el que cerques: què és i, si ho saps, marca, model, talla, color, materials…",
    textExample: "Per exemple: «butaca de lectura de pell marró, estil nòrdic» o «patinet elèctric Xiaomi Pro 2».",
    submit: "Cerca alternatives",
    searching: "Cercant…",
    errors: {
      invalidUrl: "Enganxa un enllaç vàlid (comença per http:// o https://).",
      noPhoto: "Puja una foto de l'objecte.",
      shortText: "Descriu una mica més el que cerques.",
      badLink: "No podem obrir aquest enllaç. Comprova que estigui ben copiat.",
      imageFormat: "Format d'imatge no admès. Fes servir JPG, PNG, WEBP o GIF.",
      imageTooBig: "La imatge és massa gran (màxim 5 MB).",
      describeObject: "Descriu l'objecte per poder cercar-lo.",
      photosUnavailable: "Ara mateix no podem analitzar fotos. Descriu l'objecte i torna a cercar.",
      invalid: "Revisa les dades: l'enllaç o la imatge no són vàlids.",
      network: "No hi ha connexió amb el servidor d'Alter. Torna-ho a provar d'aquí a uns segons.",
      generic: "Alguna cosa ha fallat. Torna-ho a provar.",
    },
  },

  results: {
    label: "Resultats",
    newPrice: "{price} nou",
    maxPrice: "Anuncis de fins a {price}",
    demo: "Mode demo: anuncis d'exemple que porten a la cerca real de cada web.",
    noAi: "Cerca feta sense IA: l'anàlisi del producte és aproximada.",
    maxSavings: "d'estalvi màxim",
    alternatives: { one: "alternativa", other: "alternatives" },
    lowestPrice: "el preu més baix",
    filterLabel: "Filtra els resultats",
    filterAll: "Tots",
    filterExact: "Iguals ({n})",
    filterSimilar: "Semblants ({n})",
    sortLabel: "Ordena per",
    sortRecommended: "Recomanats",
    sortCheapest: "Preu més baix",
    sortExpensive: "Preu més alt",
    empty: "No hi ha anuncis que encaixin. Prova-ho a les webs de sota o amb una altra descripció.",
    emptyMaxPrice: "No hi ha anuncis que encaixin per {price} o menys. Prova d'apujar el preu màxim o busca a les webs de sota.",
    alsoSearch: "Cerca també «{query}» a",
    resultsFrom: { one: "Resultats d'una plataforma", other: "Resultats de {n} plataformes" },
    unavailable: ". No hem pogut consultar {list}",
    sponsored: "Patrocinat",
    youSave: "Estalvies {amount}",
    exact: "Mateix producte",
    similar: "Alternativa semblant",
    loadMore: "Mira'n més",
    loadingMore: "Cercant més anuncis…",
    moreLoaded: { one: "{n} anunci més", other: "{n} anuncis més" },
    moreError: "No hem pogut carregar més anuncis. Torna-ho a provar.",
    moreExpired: "Aquesta cerca ha caducat. Torna a cercar per veure més anuncis.",
  },

  platformsPage: {
    title: "{n} webs.",
    highlight: "Una sola cerca.",
    intro:
      "Alter cerca a les principals webs de segona mà amb mercat a Espanya. Segons el que cerquis, t'ensenyem els seus anuncis o et portem directament a la seva cerca.",
    inline: "Anuncis a Alter, amb preu i estalvi",
    linked: "T'enllacem la seva cerca",
    whatYouFind: "Què hi trobaràs",
    productsIn: "Productes a {name}",
    visit: "Visita {name}",
    finalTitle: "No cal que les miris una per una.",
    finalText: "Enganxa un enllaç, puja una foto o descriu-lo, i cerquem per tu.",
    finalCta: "Cerca alternatives",
  },

  platformSections: {
    generalistas: {
      title: "Mercats generalistes",
      intro:
        "Webs on es ven de tot alhora: tecnologia, llar, roba, motor, col·leccionisme… Les consultem sigui quin sigui el producte.",
    },
    electronica: {
      title: "Electrònica i reacondicionats",
      intro:
        "Si cerques un mòbil, un portàtil o una consola, també t'ensenyem els anuncis de Back Market, Refurbed i CeX, i t'enllacem Rebuy.",
    },
    moda: {
      title: "Moda",
      intro: "Per a roba, calçat i complements. Vinted la consultem sempre; les altres, quan cerques moda.",
    },
    "libros-musica": { title: "Llibres i música", intro: "Per a lectors i músics." },
    vintage: { title: "Vintage i decoració", intro: "Per a mobles, decoració i peces amb història." },
    motor: {
      title: "Cotxes",
      intro:
        "Si cerques un cotxe, també t'ensenyem els anuncis de Coches.net i AutoScout24, cercant per marca i model. Les motos les cerquem a Wallapop, Milanuncios i eBay.",
    },
  },

  platforms: {
    wallapop: {
      description: "L'app de compravenda entre particulars més utilitzada a Espanya.",
      products: ["Mòbils", "Mobles", "Roba", "Bicis", "Motor", "De tot"],
    },
    milanuncios: {
      description: "Anuncis classificats de particulars i professionals de tot Espanya.",
      products: ["Motor", "Llar", "Eines", "Electrònica", "De tot"],
    },
    ebay: {
      description: "Mercat internacional amb molts venedors a Espanya. Només cerquem articles usats.",
      products: ["Electrònica", "Col·leccionisme", "Recanvis", "De tot"],
    },
    facebook: {
      description: "Els anuncis de compravenda de Facebook, entre veïns. Cerquem a prop de la ciutat que triïs.",
      products: ["Mobles", "Llar", "Infants", "Motor", "De tot"],
    },
    cashconverters: {
      description: "Botigues de segona mà amb venda en línia i garantia en els seus productes.",
      products: ["Electrònica", "Joies i rellotges", "Eines", "Instruments"],
    },
    secondbest: {
      description: "Botiga en línia amb articles de segona mà i d'ocasió de moltes categories.",
      products: ["Llar", "Electrònica", "Diversos"],
    },
    todocoleccion: {
      description: "El gran mercat espanyol de col·leccionisme, antiguitats i objectes d'època.",
      products: ["Antiguitats", "Col·leccionisme", "Llibres antics", "Art", "Vintage"],
    },
    backmarket: {
      description: "Electrònica reacondicionada per professionals i amb garantia.",
      products: ["Mòbils", "Portàtils", "Tauletes", "Consoles"],
    },
    refurbed: {
      description: "Electrònica reacondicionada, revisada i amb garantia.",
      products: ["Mòbils", "Portàtils", "Tauletes", "Rellotges intel·ligents"],
    },
    cex: {
      description: "Compravenda de tecnologia i entreteniment usats, amb botigues físiques a Espanya.",
      products: ["Mòbils", "Consoles", "Videojocs", "Pel·lícules"],
    },
    rebuy: {
      description: "Electrònica i oci de segona mà revisats abans de la venda.",
      products: ["Mòbils", "Tauletes", "Videojocs", "Llibres"],
    },
    vinted: {
      description: "Compravenda de roba i complements de segona mà entre particulars.",
      products: ["Roba", "Calçat", "Bosses", "Infantil", "Llar"],
    },
    vestiaire: {
      description: "Moda de luxe i de dissenyador de segona mà, amb verificació d'autenticitat.",
      products: ["Bosses", "Roba de dissenyador", "Calçat", "Joies"],
    },
    percentil: {
      description: "Botiga en línia espanyola de roba de segona mà revisada, també infantil.",
      products: ["Roba", "Complements", "Roba infantil"],
    },
    iberlibro: {
      description: "Llibres usats, antics i descatalogats de llibreries d'Espanya i de tot el món.",
      products: ["Llibres usats", "Primeres edicions", "Descatalogats"],
    },
    reverb: {
      description: "Mercat d'instruments musicals i equip de so nous i usats.",
      products: ["Guitarres", "Teclats", "Amplificadors", "Efectes"],
    },
    etsyvintage: {
      description: "Articles vintage de venedors independents, molts d'ells a Espanya.",
      products: ["Decoració", "Roba vintage", "Joies", "Objectes de col·lecció"],
    },
    cochesnet: {
      description: "El portal més gran de cotxes de segona mà d'Espanya, amb anuncis de particulars i concessionaris.",
      products: ["Cotxes", "SUV i 4x4", "Elèctrics i híbrids"],
    },
    autoscout24: {
      description: "Mercat europeu de cotxes. Només cerquem cotxes usats a la venda a Espanya.",
      products: ["Cotxes", "SUV i 4x4", "De concessionari"],
    },
  },

  footer: {
    tagline: "El cercador de segona mà: Wallapop, Vinted, eBay i {n} webs més en una sola cerca.",
    label: "Peu de pàgina",
    links: {
      home: "Inici",
      search: "Cercar",
      how: "Com funciona",
      impact: "Impacte",
      faq: "Preguntes freqüents",
      about: "Sobre Alter",
      contact: "Contacte",
    },
    guides: "Guies",
    platforms: "Cerquem a",
    platformsLabel: "Webs on cerquem",
    allPlatforms: "Mira les {n} webs ›",
    disclaimer:
      "Els anuncis pertanyen a cada plataforma i els seus preus poden canviar. Els resultats marcats com a «Patrocinat» apareixen destacats per un acord comercial amb aquesta plataforma.",
    legalLabel: "Informació legal",
    legal: { "aviso-legal": "Avís legal", privacidad: "Privadesa", cookies: "Galetes" },
  },

  breadcrumbs: {
    label: "Ruta de navegació",
    home: "Inici",
  },

  guides: {
    title: "Guies per comprar de segona mà",
    intro: "El que convé revisar abans de pagar, perquè comprar de segona mà sigui igual de fàcil i segur que comprar nou.",
    readGuide: "Llegeix la guia · {n} min",
    whereToSearch: "On cercar",
    moreDetails: "Més detalls de cadascuna a [les {n} webs on cerca Alter](/plataformas).",
    ctaTitle: "Troba-ho a {n} webs alhora",
    ctaText:
      "Enganxa l'enllaç del que anaves a comprar nou, puja una foto o descriu-lo. Alter el cerca de segona mà i et diu quant estalvies. Gratis.",
    ctaButton: "Cerca de segona mà",
    related: "Altres guies",
  },

  spanishOnly: {
    guide: "Aquesta guia només està disponible en castellà.",
    legal: "Aquest text legal només està disponible en castellà, que és la versió vàlida.",
    page: "Aquesta pàgina només està disponible en castellà.",
  },
};

export default ca;
