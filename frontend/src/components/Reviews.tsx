"use client";

import { motion, type Variants } from "motion/react";
import { ChevronLeft, ChevronRight, Star } from "lucide-react";
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type PointerEvent,
  type ReactNode,
} from "react";

import type { Dictionary } from "@/i18n/dictionaries/es";
import { fill } from "@/i18n/format";
import type { Review } from "@/lib/reviews";
import { APPLE_EASE } from "./Reveal";
import TrustpilotButton from "./TrustpilotButton";

/**
 * Opiniones de quien ya usa Alter.
 *
 * Escritorio (lg): cuadrícula de 12 columnas con tarjetas de distinto ancho (ver lib/reviews.ts).
 * Móvil y tableta en vertical: la misma lista se convierte en un carrusel con desplazamiento nativo
 * (scroll-snap), que es lo más fluido al deslizar con el dedo. También se arrastra con el ratón, y
 * tiene flechas a los lados y puntos debajo para moverse.
 *
 * El titular aparece como el del hero; las tarjetas, rápido y en un orden desordenado.
 */
export default function Reviews({ reviews, t }: { reviews: Review[]; t: Dictionary["reviews"] }) {
  const listRef = useRef<HTMLUListElement>(null);
  const [active, setActive] = useState(0);
  const [edges, setEdges] = useState({ start: true, end: false });
  /** Mientras se arrastra con el ratón (y hasta que la tarjeta se coloca) se quita el «snap». */
  const [dragging, setDragging] = useState(false);
  const drag = useRef<{ x: number; left: number; from: number } | null>(null);

  // Tarjeta más cercana al borde izquierdo del carrusel, para los puntos y las flechas.
  const update = useCallback(() => {
    const list = listRef.current;
    if (!list) return;
    const end = list.scrollLeft + list.clientWidth >= list.scrollWidth - 4;
    setActive(end ? list.children.length - 1 : nearestIndex(list));
    setEdges({ start: list.scrollLeft <= 4, end });
  }, []);

  useEffect(() => {
    const list = listRef.current;
    if (!list) return;
    let frame = 0;
    const onScroll = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(update);
    };
    update();
    list.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(frame);
      list.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [update]);

  /** Lleva el carrusel hasta una tarjeta; `done` se llama cuando termina de moverse. */
  const goTo = (index: number, done?: () => void) => {
    const list = listRef.current;
    const item = list?.children[Math.max(0, Math.min(reviews.length - 1, index))] as HTMLElement | undefined;
    if (!list || !item) return done?.();
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    list.scrollTo({ left: item.offsetLeft, behavior: reduce ? "auto" : "smooth" });
    if (!done) return;
    // «scrollend» no llega si no había que moverse (ni en navegadores antiguos): por eso el plazo.
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      list.removeEventListener("scrollend", finish);
      done();
    };
    list.addEventListener("scrollend", finish);
    setTimeout(finish, 700);
  };

  // Arrastrar con el ratón. Con el dedo no hace falta: el desplazamiento nativo ya lo hace.
  const onPointerDown = (e: PointerEvent<HTMLUListElement>) => {
    const list = listRef.current;
    if (e.pointerType !== "mouse" || e.button !== 0 || !list || list.scrollWidth <= list.clientWidth) return;
    e.preventDefault(); // que no se seleccione texto al arrastrar
    list.setPointerCapture(e.pointerId);
    drag.current = { x: e.clientX, left: list.scrollLeft, from: nearestIndex(list) };
    setDragging(true);
  };

  const onPointerMove = (e: PointerEvent<HTMLUListElement>) => {
    const list = listRef.current;
    if (list && drag.current) list.scrollLeft = drag.current.left - (e.clientX - drag.current.x);
  };

  const onPointerUp = (e: PointerEvent<HTMLUListElement>) => {
    const list = listRef.current;
    const start = drag.current;
    if (!list || !start) return;
    drag.current = null;
    // Al soltar, se coloca en la tarjeta más cercana; si el gesto ha sido corto pero claro,
    // pasa igualmente a la siguiente (o a la anterior) en la dirección del arrastre.
    const dx = e.clientX - start.x;
    let target = nearestIndex(list);
    if (target === start.from && Math.abs(dx) > 40) target += dx < 0 ? 1 : -1;
    goTo(target, () => setDragging(false));
  };

  if (!reviews.length) return null;

  // Igual que el hero: sube 24 px mientras aparece, con la misma curva y duración.
  const heading = (delay: number) => ({
    initial: { opacity: 0, y: 24 },
    whileInView: { opacity: 1, y: 0 },
    viewport: { once: true, margin: "-80px" },
    transition: { duration: 1.1, delay, ease: APPLE_EASE },
  });

  return (
    <section id="opiniones" aria-labelledby="opiniones-titulo" className="scroll-mt-12 overflow-hidden bg-white px-4 py-24 sm:px-6 sm:py-32">
      <div className="mx-auto max-w-[1024px]">
        <motion.h2 id="opiniones-titulo" {...heading(0)} className="headline text-[40px] sm:text-[64px]">
          {t.title}
        </motion.h2>
        <motion.p {...heading(0.15)} className="mt-4 max-w-[640px] text-[19px] text-ink-2 sm:text-[21px]">
          {t.intro}
        </motion.p>

        {/* Carrusel con una flecha a cada lado, en el margen de la sección. El margen inferior de las
            flechas compensa el relleno de la lista, para que queden centradas en las tarjetas. */}
        <div className="-mx-4 mt-12 flex items-center sm:-mx-6 sm:mt-14 lg:mx-0">
          {reviews.length > 1 && (
            <ArrowButton label={t.previous} disabled={edges.start} onClick={() => goTo(active - 1)}>
              <ChevronLeft className="size-7" strokeWidth={1.75} />
            </ArrowButton>
          )}

          <motion.ul
            ref={listRef}
            aria-label={t.carousel}
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.2 }}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={onPointerUp}
            onPointerCancel={onPointerUp}
            style={dragging ? { scrollSnapType: "none" } : undefined}
            className={`relative flex min-w-0 flex-1 snap-x snap-mandatory gap-4 overflow-x-auto pb-8 [scrollbar-width:none] lg:grid lg:cursor-auto lg:select-auto lg:grid-cols-12 lg:gap-5 lg:overflow-visible lg:pb-0 [&::-webkit-scrollbar]:hidden ${
              dragging ? "cursor-grabbing select-none" : "cursor-grab"
            }`}
          >
            {reviews.map((r, i) => (
              <ReviewCard key={`${r.name}-${i}`} review={r} delay={cardDelay(i, reviews.length)} starsLabel={fill(t.stars, { n: String(r.stars).replace(".", ",") })} />
            ))}
          </motion.ul>

          {reviews.length > 1 && (
            <ArrowButton label={t.next} disabled={edges.end} onClick={() => goTo(active + 1)}>
              <ChevronRight className="size-7" strokeWidth={1.75} />
            </ArrowButton>
          )}
        </div>

        {/* Puntos: dónde estás en el carrusel */}
        {reviews.length > 1 && (
          <div className="flex justify-center gap-2 lg:hidden">
            {reviews.map((r, i) => (
              <button
                key={`${r.name}-${i}`}
                type="button"
                aria-label={fill(t.goTo, { n: i + 1 })}
                aria-current={i === active ? "true" : undefined}
                onClick={() => goTo(i)}
                className="group flex h-6 items-center"
              >
                <span
                  className={`block h-1.5 rounded-full transition-all duration-300 ease-apple ${
                    i === active ? "w-5 bg-alter-500" : "w-1.5 bg-line group-hover:bg-ink-3"
                  }`}
                />
              </button>
            ))}
          </div>
        )}

        {/* Al final, el botón para escribir una reseña de Alter en Trustpilot */}
        <motion.div {...heading(0.2)} className="mt-10 text-center lg:mt-14">
          <TrustpilotButton text={t.trustpilot} />
        </motion.div>
      </div>
    </section>
  );
}

/** Tarjeta más cercana al borde izquierdo del carrusel (la lista es «relative» y sin relleno lateral). */
function nearestIndex(list: HTMLElement): number {
  const items = Array.from(list.children) as HTMLElement[];
  let nearest = 0;
  items.forEach((item, i) => {
    if (Math.abs(item.offsetLeft - list.scrollLeft) < Math.abs(items[nearest].offsetLeft - list.scrollLeft)) nearest = i;
  });
  return nearest;
}

/**
 * Retraso de cada tarjeta: empiezan cuando el titular ya está en marcha y aparecen en un orden
 * desordenado (pero siempre el mismo), repartidas en menos de medio segundo.
 */
function cardDelay(i: number, total: number): number {
  const random = (Math.sin((i + 1) * 12.9898) * 43758.5453) % 1;
  const spread = Math.min(0.5, 0.07 * total);
  return 0.2 + Math.abs(random) * spread;
}

const cardVariants: Variants = {
  hidden: { opacity: 0, y: 28, scale: 0.96 },
  show: (delay: number) => ({
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      default: { type: "spring", visualDuration: 0.55, bounce: 0.12, delay },
      opacity: { duration: 0.35, ease: "easeOut", delay },
    },
  }),
};

const TEXT_SIZE = {
  sm: "text-[17px] lg:text-[16px]",
  md: "text-[17px]",
  lg: "text-[17px] lg:text-[20px] lg:leading-snug",
  quote: "headline text-[22px] leading-[1.2] lg:text-[24px]",
} as const;

function ReviewCard({ review, delay, starsLabel }: { review: Review; delay: number; starsLabel: string }) {
  return (
    <motion.li
      variants={cardVariants}
      custom={delay}
      style={{ "--span": review.span } as CSSProperties}
      className={`flex w-full shrink-0 snap-start flex-col rounded-[28px] p-7 sm:w-[calc(50%-8px)] sm:p-8 lg:w-auto lg:[grid-column:span_var(--span)/span_var(--span)] ${
        review.featured ? "bg-alter-50" : "bg-paper"
      }`}
    >
      <figure className="flex h-full flex-col">
        <Stars value={review.stars} label={starsLabel} />
        <blockquote lang={review.lang} className={`mt-5 flex-1 text-ink ${TEXT_SIZE[review.size]}`}>
          <p>{review.text}</p>
        </blockquote>
        <figcaption className="mt-7 flex items-center gap-3">
          <span
            aria-hidden="true"
            className="flex size-9 shrink-0 items-center justify-center rounded-full bg-alter-100 text-[15px] font-semibold text-alter-700"
          >
            {review.name.charAt(0).toUpperCase()}
          </span>
          <span className="text-[15px] font-semibold text-ink-2">{review.name}</span>
        </figcaption>
      </figure>
    </motion.li>
  );
}

/** Cinco estrellas; admite medias rellenando solo una parte de la última. */
function Stars({ value, label }: { value: number; label: string }) {
  return (
    <div role="img" aria-label={label} className="flex gap-0.5">
      {[0, 1, 2, 3, 4].map((i) => {
        const filled = Math.min(1, Math.max(0, value - i));
        return (
          <span key={i} className="relative size-[18px]">
            <Star className="absolute inset-0 size-full fill-line text-line" strokeWidth={0} />
            {filled > 0 && (
              <span className="absolute inset-0 overflow-hidden" style={{ width: `${filled * 100}%` }}>
                <Star className="size-[18px] fill-alter-500 text-alter-500" strokeWidth={0} />
              </span>
            )}
          </span>
        );
      })}
    </div>
  );
}

function ArrowButton({
  label,
  disabled,
  onClick,
  children,
}: {
  label: string;
  disabled: boolean;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
      className="mb-8 flex h-16 w-10 shrink-0 items-center justify-center text-ink-3 transition-colors duration-300 hover:text-alter-500 disabled:pointer-events-none disabled:opacity-30 sm:w-12 lg:hidden"
    >
      {children}
    </button>
  );
}
