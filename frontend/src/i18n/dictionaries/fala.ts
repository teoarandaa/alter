/**
 * Textos de la web en fala (A Fala de Xálima, variedad valverdeira). Mismas claves que es.ts.
 * No tiene una ortografía oficial asentada: es la traducción que más conviene que revise un hablante.
 */
import type { Dictionary } from "./es";

const fala: Dictionary = {
  meta: {
    homeTitle: "Alter · Buscador de segunda mau: Wallapop, Vinted, eBay i máis",
    homeDescription:
      "Pega un enlaci, subi una fotu ou describi-lu: Alter busca esi produtu de segunda mau en Wallapop, Vinted, Milanuncios, eBay i máis webs, i ti di cantu aforras. De baldi.",
    tagline: "Segunda mau. Primeira opción.",
    searchTitle: "Buscal de segunda mau por enlaci, fotu ou testu",
    searchDescription:
      "Pega o enlaci du que ibas compral novu, subi una fotu ou describi-lu i encontra alternativas de segunda mau en Wallapop, Vinted, Milanuncios, eBay i máis.",
    platformsTitle: "{n} webs de segunda mau en España",
    platformsDescription:
      "As {n} webs de segunda mau ondi busca Alter: Wallapop, Vinted, Milanuncios, eBay, Back Market, Vestiaire Collective i máis, i o que vas encontral en cada una.",
    guidesTitle: "Guías pa compral de segunda mau",
    guidesDescription:
      "Guías prácticas, en castellanu, pa compral de segunda mau sin sustus: cómu evital estafas i qué revisal en móvilis, consolas, electrodomésticus, roupa, cousas de nenus i máis.",
    ogSubtitle:
      "Pega un enlaci, subi una fotu ou describi-lu: buscamu-lu en {n} webs de segunda mau i ti dicimus cantu aforras.",
    organization:
      "Buscador de baldi de segunda mau: a partil dun enlaci, una fotu ou una descripción, encontra o produtu en {n} webs comu Wallapop, Vinted, Milanuncios ou eBay i calcula cantu aforras frenti a compral-lu novu.",
  },

  and: "i",

  nav: {
    label: "Principal",
    home: "Alter, iniciu",
    search: "Buscal",
    how: "Cómu funciona",
    guides: "Guías",
    coffee: "Convida-nus a un café",
  },

  language: {
    label: "Idioma",
    change: "Cambial o idioma",
  },

  hero: {
    eyebrow: "O buscador de segunda mau",
    title: "Segunda mau.",
    highlight: "Primeira opción.",
    text: "Pega o enlaci du que ibas compral novu, subi una fotu ou simplementi describi-lu. Alter encontra-lu de segunda mau i ti di cantu aforras.",
    cta: "Buscal alternativas",
    how: "Cómu funciona",
  },

  home: {
    stepsTitle: "Asín de fácil.",
    steps: [
      {
        title: "Pega un enlaci,",
        altTitle: "una fotu ou describi-lu.",
        text: "O enlaci da tenda ondi ibas compral-lu novu, una fotu ou unas pocas palabras: «butaca de peli marrón», «iPhone 13 128 GB»…",
      },
      {
        title: "A IA entendi-lu.",
        text: "Reconoci o produtu i as suas características, i busca-lu nas principalis webs de segunda mau.",
      },
      {
        title: "Tu aforras.",
        text: "Enlacis diretus a cada anunciu, o seu preciu i cantu aforras frenti a compral-lu novu.",
      },
    ],
    impact:
      "Cada cousa que compras de segunda mau é una que non hai que fabrical, empaquetal nin transportal. Reutilizal tenía que sel tan fácil comu compral novu. Agora xa o é.",
    figures: [
      { eyebrow: "Plataformas", unit: "webs", label: "de segunda mau nuna sola busca." },
      { eyebrow: "Preciu", unit: "€", label: "Usal Alter é de baldi." },
      { eyebrow: "O que necesitas", unit: "enlaci", label: "ou una fotu, ou unas palabras. Nada máis." },
    ],
    guidesTitle: "Compra usau sin sustus.",
    guidesIntro: "Qué revisal antis de pagal, en guías curtas i prácticas (en castellanu).",
    readGuide: "Leel a guía",
    allGuides: "Vel todas as guías",
    finalTitle: "A tua próxima compra xa esisti.",
    finalText: "Só hai que encontral-la.",
    finalCta: "Empezal a buscal",
  },

  reviews: {
    title: "Palabra de quen ya aforra.",
    intro: "Opiniós de personas que ya atoparon de segunda mau o que iban compral novu.",
    stars: "{n} de 5 estrelas",
    carousel: "Opiniós",
    previous: "Opinión anterior",
    next: "Opinión siguienti",
    goTo: "Il a opinión {n}",
    /** {brand} es la estrella y la palabra «Trustpilot». */
    trustpilot: "Escribi una reseña en {brand}",
  },

  faq: {
    title: "Preguntas frecuentis",
    items: [
      {
        question: "Qué é Alter?",
        answer:
          "Un buscador de segunda mau de baldi. Dis-li o que ibas compral novu, con un enlaci, una fotu ou unas palabras, i busca-lu au mesmu tempu en {n} webs comu Wallapop, Vinted, Milanuncios ou eBay. Despós amostra-ti os anuncius i cantu aforras frenti au preciu novu.",
      },
      {
        question: "Cantu custa usal Alter?",
        answer:
          "Nada: é de baldi i non fai falta rexistral-si. A web financia-si con publicidá i con acordus con algunas plataformas, i os seus resultaus marcan-si comu «Patrocinau».",
      },
      {
        question: "En qué webs de segunda mau busca?",
        answer:
          "En {n}: {platforms}. Según o que busquis, amostra-ti os seus anuncius ou leva-ti diretamenti á sua busca. Tes o detalli de cada una en [ondi buscamus](/plataformas).",
      },
      {
        question: "Alter vendi os produtus?",
        answer:
          "Non. Cada resultau leva-ti au anunciu na web ondi está publicau, i a compra fai-si alí, con as suas condicionis i a sua protección au compradol. Antis de pagal, mira [cómu compral de segunda mau sin que ti estafin](/guias/comprar-segunda-mano-sin-riesgos) (en castellanu).",
      },
      {
        question: "Cómu funciona a busca por fotu?",
        answer:
          "Una inteligencia artificial reconoci a cousa da fotu (qué é i, si si ve, a marca i o modelu) i busca-la nas webs de segunda mau. A fotu só si usa pa esa busca i non si garda. Máis detallis na [política de privacidá](/privacidad) (en castellanu).",
      },
      {
        question: "Por qué compral de segunda mau?",
        answer:
          "Porque sueli pagal-si bastanti menus polu mesmu i porque cada cousa reutilizada é una que non hai que fabrical, empaquetal nin transportal. Con as comprobacionis adecuadas, comu as das nosas [guías](/guias) (en castellanu), é igual de seguru que compral novu.",
      },
    ],
  },

  searchPage: {
    title: "Qué ibas compral?",
    subtitle: "Buscamu-lu de segunda mau por ti.",
    platforms: "Buscamus en {n} webs de segunda mau.",
    seeWhich: "Vel cualis",
    guides: "Guías pa compral sin sustus",
  },

  search: {
    modesLabel: "Cómu querís buscal",
    modes: { url: "Enlaci", image: "Fotu", text: "Testu" },
    steps: [
      "Analizandu o produtu…",
      "Buscandu en Wallapop, Milanuncios, Vinted i eBay…",
      "Comparandu cada anunciu con o orixinal…",
      "Calculandu cantu aforras…",
    ],
    urlLabel: "Enlaci du produtu novu",
    urlPlaceholder: "Enlaci du produtu na tenda",
    notesLabel: "Detallis opcionalis",
    notesPlaceholder: "Detallis opcionalis: talla, colol, presupuestu…",
    photoAlt: "Fotu subida",
    removePhoto: "Quital a fotu",
    dropPhoto: "Arrastra una fotu ou escolli una",
    photoFormats: "JPG, PNG ou WEBP · hasta 5 MB",
    descriptionLabel: "Descripción da cousa",
    descriptionPlaceholder: "Describi-la si querís: marca, materialis, medidas…",
    maxPriceLabel: "Preciu máximu en eurus",
    maxPricePlaceholder: "Preciu máximu en € (opcional)",
    maxPriceSuffix: "€ como máximu",
    cityLabel: "A tua ciudá",
    cityNone: "A tua ciudá (opcional)",
    cityHint: "Escolli a tua ciudá i verás anuncius cerca de ti en Wallapop, Milanuncios i Facebook Marketplace.",
    cityNearHint: "Wallapop i Facebook Marketplace, a unus 50 km de {city}; Milanuncios, na sua provincia. As webs con enviu, en toa España.",
    citySearch: "Escribi a tua ciudá…",
    cityClear: "Quital a ciudá",
    cityNoResults: "Nun temus esa ciudá. Proba con a mais cercana.",
    cityWithoutFacebook: "sin Facebook",
    cityNoFacebook: "Wallapop, a unus 50 km de {city}; Milanuncios, na sua provincia. Facebook Marketplace inda nun está disponibri aquí. As webs con enviu, en toa España.",
    textLabel: "Describi o que buscas",
    textPlaceholder: "Describi o que buscas: qué é i, si o sabis, marca, modelu, talla, colol, materialis…",
    textExample: "Por exemplu: «butaca de lel de peli marrón, estilu nórdicu» ou «patinete eléctricu Xiaomi Pro 2».",
    submit: "Buscal alternativas",
    searching: "Buscandu…",
    errors: {
      invalidUrl: "Pega un enlaci válidu (empeza por http:// ou https://).",
      noPhoto: "Subi una fotu da cousa.",
      shortText: "Describi un pocu máis o que buscas.",
      badLink: "Non podemus abril esi enlaci. Mira que esté ben copiau.",
      imageFormat: "Esi formatu d'imaxi non vali. Usa JPG, PNG, WEBP ou GIF.",
      imageTooBig: "A imaxi é mui grandi (5 MB comu muitu).",
      describeObject: "Describi a cousa pa podel buscal-la.",
      photosUnavailable: "Agora mesmu non podemus analizal fotus. Describi a cousa i volvi a buscal.",
      invalid: "Revisa os datus: o enlaci ou a imaxi non son válidus.",
      network: "Non hai conexión con o servidol d'Alter. Volvi a probal en unus segundus.",
      generic: "Algu fallóu. Volvi a probal.",
    },
  },

  results: {
    label: "Resultaus",
    newPrice: "{price} novu",
    maxPrice: "Anuncius de hasta {price}",
    demo: "Modu demo: anuncius d'exemplu que levan á busca de verdá de cada web.",
    noAi: "Busca feita sin IA: o análisis du produtu é aprosimau.",
    maxSavings: "d'aforru másimu",
    alternatives: { one: "alternativa", other: "alternativas" },
    lowestPrice: "o preciu máis baixu",
    filterLabel: "Filtral resultaus",
    filterAll: "Todus",
    filterExact: "Iguais ({n})",
    filterSimilar: "Paecidus ({n})",
    sortLabel: "Ordenal por",
    sortRecommended: "Recomendaus",
    sortCheapest: "Preciu máis baixu",
    sortExpensive: "Preciu máis altu",
    empty: "Non hai anuncius que encaxin. Proba nas webs d'abaixu ou con outra descripción.",
    emptyMaxPrice: "Non hai anuncius que encaxin por {price} ou menus. Proba a subil o preciu máximu ou busca nas webs d'abaixu.",
    alsoSearch: "Busca tamén «{query}» en",
    resultsFrom: { one: "Resultaus de una plataforma", other: "Resultaus de {n} plataformas" },
    unavailable: ". Non puidemus consultal {list}",
    sponsored: "Patrocinau",
    youSave: "Aforras {amount}",
    exact: "O mesmu produtu",
    similar: "Alternativa paecida",
    loadMore: "Vel máis",
    loadingMore: "Buscandu máis anuncius…",
    moreLoaded: { one: "{n} anunciu máis", other: "{n} anuncius máis" },
    moreError: "Non puidemus cargal máis anuncius. Volvi a probal.",
    moreExpired: "Esta busca caducóu. Volvi a buscal pa vel máis anuncius.",
  },

  platformsPage: {
    title: "{n} webs.",
    highlight: "Una sola busca.",
    intro:
      "Alter busca nas principalis webs de segunda mau con mercau en España. Según o que busquis, amostramu-ti os seus anuncius ou levamu-ti diretamenti á sua busca.",
    inline: "Anuncius en Alter, con preciu i aforru",
    linked: "Damu-ti o enlaci á sua busca",
    whatYouFind: "O que vas encontral",
    productsIn: "Produtus en {name}",
    visit: "Visital {name}",
    finalTitle: "Non tes que miral-las una a una.",
    finalText: "Pega un enlaci, subi una fotu ou describi-lu, i buscamus por ti.",
    finalCta: "Buscal alternativas",
  },

  platformSections: {
    generalistas: {
      title: "Mercaus xeneralistas",
      intro:
        "Webs ondi si vendi de todu: tecnoloxía, casa, roupa, motol, coleccionismu… Consultamu-las sempri, busquis o que busquis.",
    },
    electronica: {
      title: "Electrónica i reacondicionaus",
      intro:
        "Si buscas un móvil, un portátil ou una consola, amostramu-ti tamén os anuncius de Back Market, Refurbed i CeX, i damu-ti o enlaci de Rebuy.",
    },
    moda: {
      title: "Moda",
      intro: "Pa roupa, calzau i complementus. Vinted consultamu-la sempri; as outras, cuandu buscas moda.",
    },
    "libros-musica": { title: "Librus i música", intro: "Pa lectoris i músicus." },
    vintage: { title: "Vintage i decoración", intro: "Pa mueblis, decoración i pezas con historia." },
    motor: {
      title: "Cochis",
      intro:
        "Si buscas un cochi, amostramu-ti tamén os anuncius de Coches.net i AutoScout24, buscandu por marca i modelu. As motos buscamu-las en Wallapop, Milanuncios i eBay.",
    },
  },

  platforms: {
    wallapop: {
      description: "A app de compraventa entri particularis máis usada en España.",
      products: ["Móvilis", "Mueblis", "Roupa", "Bicis", "Motol", "De todu"],
    },
    milanuncios: {
      description: "Anuncius clasificaus de particularis i profesionalis de toda España.",
      products: ["Motol", "Casa", "Ferramentas", "Electrónica", "De todu"],
    },
    ebay: {
      description: "Mercau internacional con muitus vendedoris en España. Só buscamus artículus usaus.",
      products: ["Electrónica", "Coleccionismu", "Recambius", "De todu"],
    },
    facebook: {
      description: "Os anuncius de compraventa de Facebook, entre vecinus. Buscamus cerca da ciudá que escollas.",
      products: ["Mueblis", "Casa", "Nenus", "Motol", "De todu"],
    },
    cashconverters: {
      description: "Tendas de segunda mau con venda en línea i garantía nus seus produtus.",
      products: ["Electrónica", "Xoyas i relós", "Ferramentas", "Instrumentus"],
    },
    secondbest: {
      description: "Tenda en línea con artículus de segunda mau i d'ocasión de muitas categorías.",
      products: ["Casa", "Electrónica", "Variu"],
    },
    todocoleccion: {
      description: "O gran mercau español de coleccionismu, antigüedadis i cousas d'época.",
      products: ["Antigüedadis", "Coleccionismu", "Librus antigus", "Arti", "Vintage"],
    },
    backmarket: {
      description: "Electrónica reacondicionada por profesionalis i con garantía.",
      products: ["Móvilis", "Portátilis", "Tabletas", "Consolas"],
    },
    refurbed: {
      description: "Electrónica reacondicionada, revisada i con garantía.",
      products: ["Móvilis", "Portátilis", "Tabletas", "Relós intelixentis"],
    },
    cex: {
      description: "Compraventa de tecnoloxía i entretenimentu usaus, con tendas físicas en España.",
      products: ["Móvilis", "Consolas", "Videoxogus", "Películas"],
    },
    rebuy: {
      description: "Electrónica i ociu de segunda mau revisaus antis da venda.",
      products: ["Móvilis", "Tabletas", "Videoxogus", "Librus"],
    },
    vinted: {
      description: "Compraventa de roupa i complementus de segunda mau entri particularis.",
      products: ["Roupa", "Calzau", "Bolsus", "Nenus", "Casa"],
    },
    vestiaire: {
      description: "Moda de luxu i de diseñadol de segunda mau, con verificación d'autenticidá.",
      products: ["Bolsus", "Roupa de diseñadol", "Calzau", "Xoyas"],
    },
    percentil: {
      description: "Tenda en línea española de roupa de segunda mau revisada, tamén pa nenus.",
      products: ["Roupa", "Complementus", "Roupa de nenus"],
    },
    iberlibro: {
      description: "Librus usaus, antigus i descatalogaus de librerías d'España i de todu o mundu.",
      products: ["Librus usaus", "Primeiras edicionis", "Descatalogaus"],
    },
    reverb: {
      description: "Mercau d'instrumentus musicalis i equipus de son novus i usaus.",
      products: ["Guitarras", "Teclaus", "Amplificadoris", "Efectus"],
    },
    etsyvintage: {
      description: "Artículus vintage de vendedoris independentis, muitus d'elis en España.",
      products: ["Decoración", "Roupa vintage", "Xoyas", "Cousas de colección"],
    },
    cochesnet: {
      description: "O portal máis grandi de cochis de segunda mau d'España, con anuncius de particularis i concesionarius.",
      products: ["Cochis", "SUV i 4x4", "Eléctricus i híbridus"],
    },
    autoscout24: {
      description: "Mercau européu de cochis. Só buscamus cochis usaus en venda en España.",
      products: ["Cochis", "SUV i 4x4", "De concesionariu"],
    },
  },

  footer: {
    tagline: "O buscador de segunda mau: Wallapop, Vinted, eBay i {n} webs máis nuna sola busca.",
    label: "Pé de páxina",
    links: {
      home: "Iniciu",
      search: "Buscal",
      how: "Cómu funciona",
      impact: "Impactu",
      faq: "Preguntas frecuentis",
      about: "Sobre Alter",
      contact: "Contactu",
    },
    guides: "Guías",
    platforms: "Buscamus en",
    platformsLabel: "Webs ondi buscamus",
    allPlatforms: "Vel as {n} webs ›",
    disclaimer:
      "Os anuncius son de cada plataforma i os seus precius podin cambial. Os resultaus marcaus comu «Patrocinau» salin destacaus por un acordu comercial con esa plataforma.",
    legalLabel: "Información legal",
    legal: { "aviso-legal": "Avisu legal", privacidad: "Privacidá", cookies: "Cookies" },
  },

  breadcrumbs: {
    label: "Caminu de navegación",
    home: "Iniciu",
  },

  guides: {
    title: "Guías pa compral de segunda mau",
    intro: "O que convén revisal antis de pagal: compral usau podi sel igual de fácil i seguru que compral novu.",
    readGuide: "Leel a guía · {n} min",
    whereToSearch: "Ondi buscal",
    moreDetails: "Máis detallis de cada una en [as {n} webs ondi busca Alter](/plataformas).",
    ctaTitle: "Encontra-lu en {n} webs au mesmu tempu",
    ctaText:
      "Pega o enlaci du que ibas compral novu, subi una fotu ou describi-lu. Alter busca-lu de segunda mau i ti di cantu aforras. De baldi.",
    ctaButton: "Buscal de segunda mau",
    related: "Outras guías",
  },

  spanishOnly: {
    guide: "Esta guía só está en castellanu.",
    legal: "Esti testu legal só está en castellanu, que é a versión que vali.",
    page: "Esta páxina só está en castellanu.",
  },
};

export default fala;
