import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import Footer from "@/components/Footer";
import Nav from "@/components/Nav";
import Reveal from "@/components/Reveal";
import SearchPanel from "@/components/SearchPanel";
import SearchPanelFromUrl from "@/components/SearchPanelFromUrl";
import SearchTips from "@/content/search-tips";
import { fill } from "@/i18n/format";
import { DEFAULT_LOCALE, isLocale, localizedPath } from "@/i18n/locales";
import { getDictionary, getI18n } from "@/i18n/server";
import { illustration } from "@/lib/illustrations";
import { availableLogos } from "@/lib/logos";
import { PLATFORM_SECTIONS, PLATFORMS } from "@/lib/platforms";
import { pageMetadata } from "@/lib/site";

export async function generateMetadata({ params }: PageProps<"/[lang]/buscar">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const { meta } = getDictionary(lang);
  return pageMetadata({ title: meta.searchTitle, description: meta.searchDescription, path: "/buscar", locale: lang });
}

export default async function BuscarPage() {
  const { locale, t } = await getI18n();
  const panelProps = {
    locale,
    t: { search: t.search, results: t.results },
    emptyIllustration: illustration("sin-resultados.svg"),
    logos: availableLogos(PLATFORM_SECTIONS.flatMap((s) => s.platforms.map((p) => p.key))),
  };

  return (
    <>
      <Nav />

      <main className="flex-1 bg-paper px-4 pb-24 pt-16 sm:px-6 sm:pb-32 sm:pt-24">
        <Reveal fade={false} className="mx-auto max-w-[680px] text-center">
          <h1 className="headline text-[36px] sm:text-[56px]">{t.searchPage.title}</h1>
          <p className="mt-3 text-[19px] text-ink-2 sm:text-[21px]">{t.searchPage.subtitle}</p>
        </Reveal>
        <Reveal delay={0.1} className="mt-12">
          {/* Sin ?q= (o mientras se lee la URL) se muestra el buscador vacío */}
          <Suspense fallback={<SearchPanel {...panelProps} />}>
            <SearchPanelFromUrl {...panelProps} />
          </Suspense>
        </Reveal>
        <Reveal delay={0.2} className="mx-auto mt-12 max-w-[680px] text-center text-xs leading-relaxed text-ink-3">
          {fill(t.searchPage.platforms, { n: PLATFORMS.length })}{" "}
          <Link href={localizedPath(locale, "/plataformas")} className="text-alter-500 hover:underline">
            {t.searchPage.seeWhich}
          </Link>
          {" · "}
          <Link href={localizedPath(locale, "/guias")} className="text-alter-500 hover:underline">
            {t.searchPage.guides}
          </Link>
        </Reveal>
        {/* Consejos para buscar mejor (solo en castellano, como las guías) */}
        {locale === DEFAULT_LOCALE && <SearchTips />}
      </main>

      <Footer />
    </>
  );
}
