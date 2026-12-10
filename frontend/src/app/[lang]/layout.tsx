import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import { notFound } from "next/navigation";
import Script from "next/script";

import BackendWarmup from "@/components/BackendWarmup";
import MotionProvider from "@/components/MotionProvider";
import { isLocale, LOCALE_INFO, LOCALES } from "@/i18n/locales";
import { getDictionary } from "@/i18n/server";
import { ADSENSE_ERROR_PROTECTION } from "@/lib/adsense-error-protection";
import { UMAMI_DOMAINS, UMAMI_SCRIPT_URL, UMAMI_WEBSITE_ID } from "@/lib/analytics";
import { INDEXABLE, SITE_NAME, SITE_URL } from "@/lib/site";
import "../globals.css";

/** Etiqueta de AdSense que avisa a Google de que la página ha cargado su mensaje de recuperación. */
const GOOGLEFC_PRESENT = `(function() {function signalGooglefcPresent() {if (!window.frames['googlefcPresent']) {if (document.body) {const iframe = document.createElement('iframe'); iframe.style = 'width: 0; height: 0; border: none; z-index: -1000; left: -1000px; top: -1000px;'; iframe.style.display = 'none'; iframe.name = 'googlefcPresent'; document.body.appendChild(iframe);} else {setTimeout(signalGooglefcPresent, 0);}}}signalGooglefcPresent();})();`;

const inter = Inter({ variable: "--font-inter", subsets: ["latin"] });

/** Todas las páginas se generan al compilar, una vez por idioma. */
export function generateStaticParams() {
  return LOCALES.map((lang) => ({ lang }));
}

/**
 * Metadatos comunes. Cada página define los suyos (título, descripción, canónica y tarjetas sociales)
 * con pageMetadata() de lib/site.ts; aquí solo va lo que comparten todas.
 */
export async function generateMetadata({ params }: LayoutProps<"/[lang]">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const t = getDictionary(lang);
  return {
    metadataBase: new URL(SITE_URL),
    title: {
      default: t.meta.homeTitle,
      template: `%s · ${SITE_NAME}`,
    },
    description: t.meta.homeDescription,
    applicationName: SITE_NAME,
    creator: SITE_NAME,
    publisher: SITE_NAME,
    formatDetection: { telephone: false, address: false, email: false },
    // Solo se indexa el dominio de producción; preproducción y local quedan fuera de Google.
    robots: INDEXABLE
      ? {
          index: true,
          follow: true,
          googleBot: { index: true, follow: true, "max-image-preview": "large", "max-snippet": -1, "max-video-preview": -1 },
        }
      : { index: false, follow: false },
    // Verificación de Google Search Console por meta etiqueta (opcional; mejor verificar por DNS).
    ...(process.env.GOOGLE_SITE_VERIFICATION ? { verification: { google: process.env.GOOGLE_SITE_VERIFICATION } } : {}),
    openGraph: { type: "website", locale: LOCALE_INFO[lang].ogLocale, siteName: SITE_NAME },
    twitter: { card: "summary_large_image" },
  };
}

export const viewport: Viewport = { themeColor: "#ffffff" };

export default async function RootLayout({ children, params }: LayoutProps<"/[lang]">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();

  return (
    <html lang={LOCALE_INFO[lang].htmlLang} className={`${inter.variable} h-full`}>
      <head>
        {/* Google AdSense: anuncios automáticos en todas las páginas */}
        <script
          async
          src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-7383693727799001"
          crossOrigin="anonymous"
        />
        {/* AdSense: mensaje para contrarrestar el bloqueo de anuncios (Privacidad y mensajes) */}
        <script async src="https://fundingchoicesmessages.google.com/i/pub-7383693727799001?ers=1" />
        <script suppressHydrationWarning dangerouslySetInnerHTML={{ __html: GOOGLEFC_PRESENT }} />
        {/* …y su «protección de errores», por si el bloqueador impide cargar ese mensaje */}
        <script suppressHydrationWarning dangerouslySetInnerHTML={{ __html: ADSENSE_ERROR_PROTECTION }} />
        {/* Las animaciones de aparición (Reveal) pintan el texto con opacity:0 hasta que se ejecuta JavaScript.
            Sin JavaScript (algunos robots, como el de AdSense) todo tiene que verse igualmente. */}
        <noscript>
          <style>{`[style*="opacity:0"]{opacity:1!important;transform:none!important}`}</style>
        </noscript>
      </head>
      <body className="flex min-h-full flex-col font-sans">
        <MotionProvider>{children}</MotionProvider>
        {/* Despierta el backend (plan gratuito de Render) mientras el usuario prepara su búsqueda */}
        <BackendWarmup />
        {/* Umami: solo se carga si hay ID configurado; respeta «No rastrear» del navegador */}
        {UMAMI_WEBSITE_ID && (
          <Script
            src={UMAMI_SCRIPT_URL}
            data-website-id={UMAMI_WEBSITE_ID}
            data-do-not-track="true"
            {...(UMAMI_DOMAINS ? { "data-domains": UMAMI_DOMAINS } : {})}
            strategy="afterInteractive"
          />
        )}
      </body>
    </html>
  );
}
