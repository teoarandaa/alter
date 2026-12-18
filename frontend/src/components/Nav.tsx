import Link from "next/link";

import { localizedPath } from "@/i18n/locales";
import { getI18n } from "@/i18n/server";

import LanguageSwitcher from "./LanguageSwitcher";
import { LogoMark } from "./Logo";

/** Menú fijo y translúcido: deja ver el contenido difuminado debajo. */
export default async function Nav() {
  const { locale, t } = await getI18n();
  const links = [
    { href: "/buscar", label: t.nav.search },
    { href: "/#como-funciona", label: t.nav.how },
    { href: "/guias", label: t.nav.guides },
  ];

  return (
    <header className="sticky top-0 z-50 border-b border-black/[0.06] bg-white/75 backdrop-blur-xl backdrop-saturate-150">
      {/* Tres columnas: logo a la izquierda, enlaces centrados en la página y café e idioma a la derecha. */}
      <nav
        className="mx-auto grid h-12 max-w-[1024px] grid-cols-[1fr_auto_1fr] items-center gap-3 px-4 sm:px-6"
        aria-label={t.nav.label}
      >
        <Link
          href={localizedPath(locale, "/")}
          aria-label={t.nav.home}
          className="justify-self-start opacity-90 transition-opacity hover:opacity-100"
        >
          <LogoMark className="size-8" />
        </Link>
        <ul className="flex items-center gap-4 text-xs text-ink/80 sm:gap-8">
          {links.map((l) => (
            <li key={l.href}>
              <Link href={localizedPath(locale, l.href)} className="whitespace-nowrap transition-colors hover:text-ink">
                {l.label}
              </Link>
            </li>
          ))}
        </ul>
        <ul className="flex items-center justify-self-end gap-4 text-xs text-ink/80 sm:gap-8">
          <li>
            <a
              href="https://buymeacoffee.com/alter2mano"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 whitespace-nowrap rounded-full bg-alter-500 px-2 py-1 font-medium text-white transition-colors duration-300 hover:bg-alter-600 sm:px-3"
            >
              <span aria-hidden="true">☕</span>
              {/* En móvil no cabe el texto: solo se ve la taza, pero el enlace conserva su nombre. */}
              <span className="sr-only sm:not-sr-only">{t.nav.coffee}</span>
            </a>
          </li>
          <li>
            <LanguageSwitcher current={locale} label={t.language.label} changeLabel={t.language.change} />
          </li>
        </ul>
      </nav>
    </header>
  );
}
