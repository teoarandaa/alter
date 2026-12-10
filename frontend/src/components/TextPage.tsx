import type { ReactNode } from "react";

import Footer from "@/components/Footer";
import Nav from "@/components/Nav";
import SpanishOnlyNotice from "@/components/SpanishOnlyNotice";
import { DEFAULT_LOCALE } from "@/i18n/locales";
import { getI18n } from "@/i18n/server";

/**
 * Plantilla de las páginas de texto que solo están en castellano (legales, «Sobre Alter», «Contacto»):
 * cabecera, fecha de actualización opcional y texto con estilo. En los demás idiomas, el aviso
 * `notice` (ya traducido) va antes del texto, y el texto se marca como castellano.
 */
export default async function TextPage({
  title,
  intro,
  updated,
  notice,
  children,
}: {
  title: string;
  intro?: ReactNode;
  /** Fecha de la última revisión, ya escrita («26 de noviembre de 2026»). */
  updated?: string;
  /** Aviso de «solo en castellano» en el idioma de la página; vacío en castellano. */
  notice: string;
  children: ReactNode;
}) {
  const { locale } = await getI18n();
  return (
    <>
      <Nav />
      <main className="flex-1 bg-white px-4 pb-24 pt-16 sm:px-6 sm:pt-24">
        <SpanishOnlyNotice text={notice} className="mx-auto mb-10 max-w-[720px]" />
        <article className="mx-auto max-w-[720px]" lang={locale === DEFAULT_LOCALE ? undefined : "es"}>
          <h1 className="headline text-[36px] sm:text-[52px]">{title}</h1>
          {updated && <p className="mt-3 text-sm text-ink-3">Última actualización: {updated}</p>}
          {intro && <div className="mt-6 text-[17px] leading-relaxed text-ink-2 sm:text-[19px]">{intro}</div>}

          <div
            className={[
              "mt-12 text-[15px] leading-relaxed text-ink-2 sm:text-base",
              "[&_h2]:mt-12 [&_h2]:text-[22px] [&_h2]:font-semibold [&_h2]:tracking-[-0.02em] [&_h2]:text-ink sm:[&_h2]:text-[26px]",
              "[&_h3]:mt-8 [&_h3]:text-[17px] [&_h3]:font-semibold [&_h3]:text-ink",
              "[&_p]:mt-4 [&_ul]:mt-4 [&_ul]:list-disc [&_ul]:space-y-2 [&_ul]:pl-5",
              "[&_ol]:mt-4 [&_ol]:list-decimal [&_ol]:space-y-2 [&_ol]:pl-5",
              "[&_strong]:font-semibold [&_strong]:text-ink",
              "[&_a]:text-alter-500 [&_a]:underline-offset-2 hover:[&_a]:underline",
              "[&_table]:mt-5 [&_table]:w-full [&_table]:text-left [&_table]:text-sm",
              "[&_th]:border-b [&_th]:border-line [&_th]:py-2 [&_th]:pr-4 [&_th]:font-semibold [&_th]:text-ink",
              "[&_td]:border-b [&_td]:border-line [&_td]:py-2.5 [&_td]:pr-4 [&_td]:align-top",
            ].join(" ")}
          >
            {children}
          </div>
        </article>
      </main>
      <Footer />
    </>
  );
}
