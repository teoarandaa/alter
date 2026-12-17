import type { Metadata } from "next";

import { notFound } from "next/navigation";

import Nav from "@/components/Nav";
import StatsDashboard from "@/components/stats/StatsDashboard";
import { DEFAULT_LOCALE } from "@/i18n/locales";
import { getLocale } from "@/i18n/server";

export const metadata: Metadata = {
  title: "Estadísticas",
  robots: { index: false, follow: false },
};

export default async function StatsPage() {
  // El panel solo existe en /stats, sin versiones en otros idiomas.
  if ((await getLocale()) !== DEFAULT_LOCALE) notFound();
  return (
    <>
      <Nav />
      <main className="flex-1 bg-paper px-4 pb-24 pt-12 sm:px-6 sm:pt-16">
        <StatsDashboard />
      </main>
    </>
  );
}
