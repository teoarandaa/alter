"use client";

import { AnimatePresence, motion } from "motion/react";
import { Check, ChevronDown, MapPin, X } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";

import type { Dictionary } from "@/i18n/dictionaries/es";
import { fill } from "@/i18n/format";
import { CITIES, type City, searchCities } from "@/lib/cities";
import { APPLE_EASE } from "./Reveal";

/**
 * Ciudad del usuario, opcional y para todos los modos: con ella, Wallapop, Milanuncios, Facebook Marketplace,
 * Coches.net y AutoScout24 buscan anuncios cerca (backend/app/cities.py); las webs con envío, en toda España. Es un combobox: se escribe para filtrar (sin importar tildes ni
 * mayúsculas) y se elige con el ratón o con flechas e Intro. La lista se abre dentro del formulario, no flotando,
 * porque el panel del buscador recorta lo que se sale de él.
 */
export default function CityPicker({
  t,
  value,
  onChange,
  fieldClass,
}: {
  t: Dictionary["search"];
  /** Clave de la ciudad elegida (lib/cities.ts) o "" si no hay. */
  value: string;
  onChange: (value: string) => void;
  /** Clases de los campos del buscador, para que se vea igual que los demás. */
  fieldClass: string;
}) {
  const id = useId();
  const listId = `${id}-lista`;
  const hintId = `${id}-aviso`;
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  const selected = CITIES.find((c) => c.key === value) ?? null;
  const results = searchCities(query);

  // La opción activa siempre a la vista, moviendo solo la lista (no la página).
  useEffect(() => {
    const list = listRef.current;
    const item = list?.children[active] as HTMLElement | undefined;
    if (!open || !list || !item) return;
    if (item.offsetTop < list.scrollTop) list.scrollTop = item.offsetTop;
    else if (item.offsetTop + item.offsetHeight > list.scrollTop + list.clientHeight)
      list.scrollTop = item.offsetTop + item.offsetHeight - list.clientHeight;
  }, [active, open]);

  function openList() {
    setQuery("");
    setActive(selected ? CITIES.indexOf(selected) : 0);
    setOpen(true);
  }

  function choose(city: City) {
    onChange(city.key);
    setQuery("");
    setOpen(false);
  }

  function clear() {
    onChange("");
    setQuery("");
    inputRef.current?.focus();
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!open) return openList();
      const step = e.key === "ArrowDown" ? 1 : -1;
      setActive((i) => Math.min(Math.max(i + step, 0), Math.max(results.length - 1, 0)));
    } else if (e.key === "Enter" && open) {
      // Con la lista abierta, Intro elige la ciudad; con ella cerrada, lanza la búsqueda como siempre.
      e.preventDefault();
      if (results[active]) choose(results[active]);
    } else if (e.key === "Escape" && open) {
      e.preventDefault();
      setQuery("");
      setOpen(false);
    }
  }

  const activeOption = open ? results[active] : undefined;

  return (
    <div className="mt-3">
      <div className="relative">
        <MapPin
          aria-hidden="true"
          className={`pointer-events-none absolute left-4 top-1/2 size-4 -translate-y-1/2 ${selected ? "text-alter-500" : "text-ink-3"}`}
        />
        <input
          ref={inputRef}
          type="text"
          role="combobox"
          aria-label={t.cityLabel}
          aria-describedby={hintId}
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={activeOption ? `${id}-${activeOption.key}` : undefined}
          autoComplete="off"
          spellCheck={false}
          maxLength={40}
          value={open ? query : (selected?.name ?? "")}
          placeholder={open ? (selected?.name ?? t.citySearch) : t.cityNone}
          onFocus={openList}
          onClick={() => !open && openList()}
          onBlur={() => setOpen(false)}
          onChange={(e) => {
            setQuery(e.target.value);
            setActive(0);
            setOpen(true);
          }}
          onKeyDown={onKeyDown}
          className={`${fieldClass} h-12 pl-10 pr-11 text-[15px]`}
        />
        {selected && !open ? (
          <button
            type="button"
            onClick={clear}
            aria-label={t.cityClear}
            className="absolute right-2 top-1/2 grid size-8 -translate-y-1/2 place-items-center rounded-full text-ink-3 transition duration-300 hover:bg-black/5 hover:text-ink-2"
          >
            <X className="size-4" />
          </button>
        ) : (
          <ChevronDown
            aria-hidden="true"
            className={`pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-ink-3 transition-transform duration-300 ${open ? "rotate-180" : ""}`}
          />
        )}
      </div>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.35, ease: APPLE_EASE }}
            className="overflow-hidden"
          >
            {results.length > 0 ? (
              <ul
                ref={listRef}
                id={listId}
                role="listbox"
                aria-label={t.cityLabel}
                className="relative mt-2 max-h-56 overflow-y-auto overscroll-contain rounded-xl border border-line/60 bg-white py-1"
              >
                {results.map((city, i) => (
                  <li
                    key={city.key}
                    id={`${id}-${city.key}`}
                    role="option"
                    aria-selected={city.key === value}
                    // Sin esto, el clic quita el foco al campo y la lista se cierra antes de elegir.
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => choose(city)}
                    onMouseMove={() => i !== active && setActive(i)}
                    className={`flex cursor-pointer items-center justify-between gap-3 px-4 py-2 text-[15px] ${
                      i === active ? "bg-paper" : ""
                    } ${city.key === value ? "text-alter-500" : "text-ink"}`}
                  >
                    <span>{city.name}</span>
                    {city.key === value ? (
                      <Check aria-hidden="true" className="size-4 shrink-0" />
                    ) : (
                      city.facebook === false && <span className="shrink-0 text-xs text-ink-3">{t.cityWithoutFacebook}</span>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <p id={listId} className="mt-2 rounded-xl bg-paper px-4 py-3 text-[15px] text-ink-3">
                {t.cityNoResults}
              </p>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      <p id={hintId} className="mt-1.5 px-1 text-xs text-ink-3">
        {!selected
          ? t.cityHint
          : fill(selected.facebook === false ? t.cityNoFacebook : t.cityNearHint, { city: selected.name })}
      </p>
    </div>
  );
}
