import type { Metadata } from "next";
import Link from "next/link";

import JsonLd from "@/components/JsonLd";
import TextPage from "@/components/TextPage";
import { DEFAULT_LOCALE, isLocale } from "@/i18n/locales";
import { getI18n } from "@/i18n/server";
import { CONTACT_EMAIL, pageMetadata } from "@/lib/site";
import { infoPageData } from "@/lib/structured-data";

const DESCRIPTION =
  "Cómo contactar con Alter: errores en las búsquedas, webs de segunda mano que te gustaría que incluyéramos, privacidad, prensa y colaboraciones.";

export async function generateMetadata({ params }: PageProps<"/[lang]/contacto">): Promise<Metadata> {
  const { lang } = await params;
  // Solo en castellano: en los demás idiomas la canónica es la versión en castellano.
  return pageMetadata({
    title: "Contacto: dudas, errores y sugerencias",
    description: DESCRIPTION,
    path: "/contacto",
    locale: isLocale(lang) ? lang : DEFAULT_LOCALE,
    translated: false,
  });
}

export default async function ContactoPage() {
  const { t } = await getI18n();
  const mail = <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>;
  return (
    <TextPage
      title="Contacto"
      notice={t.spanishOnly.page}
      intro={
        <p>
          ¿Tienes una duda, una idea o has encontrado algo que no funciona? Escríbenos a {mail}. Leemos todos los correos.
        </p>
      }
    >
      <JsonLd data={infoPageData({ type: "ContactPage", name: "Contacto", description: DESCRIPTION, path: "/contacto" })} />
      <h2>Sobre qué puedes escribirnos</h2>
      <ul>
        <li>
          <strong>Un error en una búsqueda.</strong> Cuéntanos qué buscaste (el enlace, la descripción o, si quieres, la
          foto) y qué esperabas encontrar. Nos ayuda mucho a mejorar los resultados.
        </li>
        <li>
          <strong>Una web de segunda mano que falta.</strong> Si usas una que no está entre{" "}
          <Link href="/plataformas">las webs en las que buscamos</Link>, dinos cuál.
        </li>
        <li>
          <strong>Ideas y sugerencias</strong> para que Alter te sea más útil.
        </li>
        <li>
          <strong>Privacidad y tus datos.</strong> Para ejercer tus derechos sobre los datos personales, consulta antes la{" "}
          <Link href="/privacidad">política de privacidad</Link>: ahí se explica qué tratamos y cómo pedirlo.
        </li>
        <li>
          <strong>Plataformas, prensa y colaboraciones.</strong> Si gestionas una web de segunda mano o quieres hablar de
          Alter, escríbenos con el asunto «Colaboración» o «Prensa».
        </li>
      </ul>

      <h2>Antes de escribir</h2>
      <p>
        Puede que tu duda ya tenga respuesta en las <Link href="/#preguntas">preguntas frecuentes</Link> o en las{" "}
        <Link href="/guias">guías para comprar de segunda mano</Link>, donde explicamos cómo pagar de forma segura y qué
        revisar en cada tipo de producto.
      </p>

      <h2>Problemas con una compra</h2>
      <p>
        Alter no vende ni cobra nada: cada resultado te lleva al anuncio en su web, y la compra se hace allí. Si tienes un
        problema con un pedido, un pago o un vendedor, contacta con el servicio de ayuda de la plataforma donde compraste
        (Wallapop, Vinted, eBay…). Ellas son las que pueden abrir una reclamación y, si pagaste a través de su sistema,
        devolverte el dinero.
      </p>

      <h2>Datos del titular</h2>
      <p>
        El nombre, el NIF y la dirección del titular de la web están en el <Link href="/aviso-legal">aviso legal</Link>.
      </p>
    </TextPage>
  );
}
