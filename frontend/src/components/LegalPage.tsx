import type { ReactNode } from "react";

import TextPage from "@/components/TextPage";
import { getI18n } from "@/i18n/server";
import { LEGAL } from "@/lib/legal";

/**
 * Plantilla común de las páginas legales: cabecera, fecha de actualización y texto con estilo.
 * Los textos legales solo están en castellano; en los demás idiomas se avisa antes del texto.
 */
export default async function LegalPage({ title, intro, children }: { title: string; intro?: ReactNode; children: ReactNode }) {
  const { t } = await getI18n();
  return (
    <TextPage title={title} intro={intro} updated={LEGAL.updated} notice={t.spanishOnly.legal}>
      {children}
    </TextPage>
  );
}

/** Muestra un dato del titular; si aún es un hueco «[…]», lo resalta para rellenarlo. */
export function Field({ value }: { value: string }) {
  if (!value.startsWith("[")) return <>{value}</>;
  return <mark className="rounded bg-yellow-100 px-1 text-ink">{value}</mark>;
}

/** Enlace externo que se abre en otra pestaña. */
export function Ext({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  );
}
