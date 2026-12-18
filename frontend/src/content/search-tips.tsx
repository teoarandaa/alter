/**
 * Consejos de la página /buscar: cómo buscar mejor con cada modo y cómo leer los resultados.
 * Es texto propio y útil en la página principal de la herramienta, que sin él apenas tenía contenido
 * (AdSense lo considera «contenido de poco valor»). Solo en castellano, como las guías.
 */
import { Camera, Link2, PenLine } from "lucide-react";
import Link from "next/link";

const MODES = [
  {
    icon: Link2,
    title: "Con un enlace",
    text: (
      <>
        Pega el enlace de la ficha del producto en la tienda donde ibas a comprarlo: la web de la marca, Amazon, El Corte
        Inglés… Alter lee el nombre, la marca, el modelo y el precio, y busca lo mismo de segunda mano. Si la tienda no deja
        leer su página, escribe la marca y el modelo en «Detalles».
      </>
    ),
  },
  {
    icon: Camera,
    title: "Con una foto",
    text: (
      <>
        Haz la foto con buena luz y con el objeto entero. Si se ven la marca o el modelo, mejor. Puedes añadir unas
        palabras para afinar («de piel», «talla M») y lo máximo que quieres gastar: solo verás anuncios hasta ese precio.
      </>
    ),
  },
  {
    icon: PenLine,
    title: "Con unas palabras",
    text: (
      <>
        Escribe qué es y, si lo sabes, la marca, el modelo, la talla o las medidas: «sofá de tres plazas gris», «Nintendo
        Switch OLED», «bicicleta de montaña talla M». Cuanto más concreto, más se parecerán los resultados a lo que buscas.
        Si tienes un tope, ponlo en «Precio máximo».
      </>
    ),
  },
];

export default function SearchTips() {
  return (
    <section aria-labelledby="consejos" className="mx-auto mt-24 max-w-[1024px]">
      <h2 id="consejos" className="headline text-center text-[32px] sm:text-[44px]">
        Cómo sacarle partido
      </h2>
      <ul className="mt-10 grid gap-5 md:grid-cols-3">
        {MODES.map((m) => (
          <li key={m.title} className="rounded-[28px] bg-white p-7 sm:p-8">
            <m.icon className="size-7 text-alter-500" strokeWidth={1.5} aria-hidden="true" />
            <h3 className="mt-4 text-[19px] font-semibold tracking-[-0.01em] text-ink">{m.title}</h3>
            <p className="mt-2 text-[15px] leading-relaxed text-ink-2">{m.text}</p>
          </li>
        ))}
      </ul>

      <div className="mx-auto mt-16 grid max-w-[880px] gap-10 text-[15px] leading-relaxed text-ink-2 md:grid-cols-2 [&_a]:text-alter-500 [&_a]:hover:underline [&_strong]:font-semibold [&_strong]:text-ink">
        <div>
          <h3 className="text-[19px] font-semibold tracking-[-0.01em] text-ink">Cómo leer los resultados</h3>
          <ul className="mt-3 list-disc space-y-2 pl-5">
            <li>
              <strong>Iguales</strong> son anuncios del mismo producto (misma marca y modelo); <strong>similares</strong>,
              alternativas parecidas que también te pueden servir.
            </li>
            <li>
              El <strong>ahorro</strong> se calcula frente al precio nuevo. Si no lo sabemos, lo buscamos en tiendas
              online y lo verás con «≈» y el nombre de la tienda. Si no lo encontramos, el ahorro sale como «—».
            </li>
            <li>
              Descartamos los anuncios que cuestan más que el producto nuevo o que tu precio máximo, y los que son tan
              baratos que no suelen ser de fiar.
            </li>
            <li>
              Los resultados marcados como <strong>«Patrocinado»</strong> aparecen destacados por un acuerdo con esa
              plataforma.
            </li>
          </ul>
        </div>
        <div>
          <h3 className="text-[19px] font-semibold tracking-[-0.01em] text-ink">Antes de comprar</h3>
          <p className="mt-3">
            Cada resultado te lleva al anuncio en su web, y la compra y el pago se hacen allí. Paga siempre dentro de la
            plataforma o en mano después de ver el producto, nunca por adelantado a un desconocido. Tienes todos los
            consejos en{" "}
            <Link href="/guias/comprar-segunda-mano-sin-riesgos">cómo comprar de segunda mano sin que te estafen</Link>.
          </p>
          <p className="mt-3">
            No necesitas cuenta para buscar y las fotos no se guardan: se usan solo para esa búsqueda. Más detalles en la{" "}
            <Link href="/privacidad">política de privacidad</Link>.
          </p>
        </div>
      </div>
    </section>
  );
}
