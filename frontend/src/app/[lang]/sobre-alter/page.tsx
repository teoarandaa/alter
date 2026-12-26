import type { Metadata } from "next";
import Link from "next/link";

import JsonLd from "@/components/JsonLd";
import TextPage from "@/components/TextPage";
import { DEFAULT_LOCALE, isLocale } from "@/i18n/locales";
import { getI18n } from "@/i18n/server";
import { PLATFORMS } from "@/lib/platforms";
import { CONTACT_EMAIL, pageMetadata } from "@/lib/site";
import { infoPageData } from "@/lib/structured-data";

const DESCRIPTION = `Qué es Alter, por qué existe y cómo funciona: un buscador gratuito que encuentra en ${PLATFORMS.length} webs de segunda mano lo que ibas a comprar nuevo.`;

export async function generateMetadata({ params }: PageProps<"/[lang]/sobre-alter">): Promise<Metadata> {
  const { lang } = await params;
  // Solo en castellano: en los demás idiomas la canónica es la versión en castellano.
  return pageMetadata({
    title: "Qué es Alter y cómo funciona",
    description: DESCRIPTION,
    path: "/sobre-alter",
    locale: isLocale(lang) ? lang : DEFAULT_LOCALE,
    translated: false,
  });
}

export default async function SobreAlterPage() {
  const { t } = await getI18n();
  return (
    <TextPage
      title="Sobre Alter"
      notice={t.spanishOnly.page}
      intro={
        <p>
          Alter es un buscador de segunda mano. Le dices qué ibas a comprar nuevo, con un enlace, una foto o unas palabras,
          y lo busca a la vez en {PLATFORMS.length} webs de segunda mano para que veas qué hay, a qué precio y cuánto te
          ahorras.
        </p>
      }
    >
      <JsonLd data={infoPageData({ type: "AboutPage", name: "Sobre Alter", description: DESCRIPTION, path: "/sobre-alter" })} />
      <h2>Por qué existe</h2>
      <p>
        Comprar de segunda mano tiene dos ventajas claras: sueles pagar bastante menos y cada objeto reutilizado es uno que
        no hay que fabricar, empaquetar ni transportar. Pero encontrar lo mismo que ibas a comprar nuevo cuesta: hay que
        buscarlo en Wallapop, en Vinted, en Milanuncios, en eBay y en las tiendas de reacondicionados, cada una con su
        buscador, sus filtros y su forma de llamar a las cosas.
      </p>
      <p>
        Alter nace para quitar ese trabajo: una sola búsqueda, todas las webs a la vez y los resultados ordenados para que
        decidas rápido. La idea es que reutilizar sea tan fácil como comprar nuevo.
      </p>

      <h2>Cómo funciona</h2>
      <ol>
        <li>
          <strong>Entiende el producto.</strong> Una inteligencia artificial (Claude, de Anthropic) lee el enlace, la foto o
          la descripción y saca qué es, la marca, el modelo, sus características y, si aparece, el precio nuevo. Si no
          aparece, vuelve a mirar en la página de la tienda y, si hace falta, busca en otras tiendas online cuánto cuesta
          nuevo (con una foto o una descripción, solo si sabe la marca y el modelo).
        </li>
        <li>
          <strong>Lo busca en las webs de segunda mano.</strong> Consulta a la vez los anuncios de webs como Wallapop,
          Milanuncios, Vinted, eBay, Back Market o, si es un coche, Coches.net y AutoScout24. De las que no tienen forma de
          consultarse, te deja un enlace directo a su búsqueda. Tienes la lista completa en{" "}
          <Link href="/plataformas">las {PLATFORMS.length} webs en las que buscamos</Link>.
        </li>
        <li>
          <strong>Compara cada anuncio con el original.</strong> Separa los que son el mismo producto de las alternativas
          parecidas, calcula cuánto te ahorras frente al precio nuevo y descarta los que salen más caros que comprarlo nuevo
          o que el precio máximo que hayas puesto, y los que son tan baratos que no suelen ser de fiar. Si el precio nuevo
          lo ha buscado en internet, solo lo usa para calcular el ahorro: no descarta ningún anuncio por él.
        </li>
      </ol>

      <h2>Lo que Alter no hace</h2>
      <ul>
        <li>
          <strong>No vende nada.</strong> Cada resultado te lleva al anuncio original, y la compra y el pago se hacen en esa
          web, con sus condiciones y su protección al comprador.
        </li>
        <li>
          <strong>No te pide cuenta.</strong> No hace falta registrarse ni dar tu correo para buscar.
        </li>
        <li>
          <strong>No guarda tus fotos.</strong> Se usan solo para esa búsqueda y se descartan al terminar. Los detalles
          están en la <Link href="/privacidad">política de privacidad</Link>.
        </li>
      </ul>

      <h2>Cómo se financia</h2>
      <p>
        Usar Alter es gratis. La web se mantiene con publicidad y con acuerdos con algunas plataformas de segunda mano: los
        resultados que aparecen destacados por uno de esos acuerdos llevan siempre la etiqueta «Patrocinado», para que
        sepas por qué están ahí.
      </p>

      <h2>Guías para comprar sin sustos</h2>
      <p>
        Además del buscador, escribimos <Link href="/guias">guías prácticas</Link> con lo que conviene revisar antes de
        pagar: cómo evitar estafas, qué mirar en un móvil, un portátil, una consola o una bicicleta usados, o cómo acertar
        con la talla al comprar ropa de segunda mano.
      </p>

      <h2>Quién está detrás</h2>
      <p>
        Alter es un proyecto independiente hecho en España. Los datos del titular de la web están en el{" "}
        <Link href="/aviso-legal">aviso legal</Link>. Si tienes una idea, has encontrado un error o quieres proponernos una
        web de segunda mano, escríbenos a <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> o mira las otras formas
        de <Link href="/contacto">contactar con nosotros</Link>.
      </p>
    </TextPage>
  );
}
