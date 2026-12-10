---
name: estilo-web
description: Guía de estilo de la web de Alter. Paleta de colores, tipografía, tamaños, radios, sombras, animaciones con Motion, iconos y voz de los textos (persona, tiempo verbal, tono, puntuación). Úsala siempre que crees o cambies componentes, páginas o textos visibles del frontend, o revises si algo encaja con la marca.
---

# Estilo de la web de Alter

Estética sobria inspirada en las webs de producto de Apple: fondo blanco, grises neutros, mucho aire, titulares
grandes con interletrado apretado y el violeta de marca **solo como acento**. Las fuentes de verdad son
`frontend/src/app/globals.css` (tokens) y `frontend/src/i18n/dictionaries/es.ts` (voz). Si algo de aquí
contradice el código, manda el código: avisa de la diferencia.

## Colores

Usa siempre los tokens de Tailwind definidos en `globals.css`, no hexadecimales sueltos.

| Token | Valor | Uso |
| --- | --- | --- |
| `ink` | `#1d1d1f` | Texto principal y titulares |
| `ink-2` | `#6e6e73` | Texto secundario, párrafos de apoyo |
| `ink-3` | `#86868b` | Texto terciario, placeholders, iconos discretos |
| `line` | `#d2d2d7` | Bordes y separadores |
| `paper` | `#fafafc` | Fondos de sección y de campos de formulario |
| `background` | `#ffffff` | Fondo de la página |
| `alter-500` | `#6c3ce1` | Violeta de marca: botones principales, enlaces, foco, cifras destacadas |
| `alter-600` | `#5a2bcb` | Hover de los botones violetas |
| `alter-400` | `#9372ea` | Botón deshabilitado o cargando |
| `alter-50`–`alter-200` | `#f5f1fe`–`#d5c6f8` | Fondos suaves de acento, selección de texto (`alter-100`) |

- El violeta no se usa para fondos grandes ni para bloques de texto.
- Errores: `#d70015` (rojo de Apple) en el buscador; `text-red-600` en el panel de administración.
- Valores positivos (bajada de coste, ahorro) en `text-emerald-700`.
- Solo tema claro (`color-scheme: light`). No hay modo oscuro.
- Las ilustraciones de unDraw van en `#6C3CE1`.

## Tipografía

- Fuente del sistema: SF Pro en Apple e Inter (cargada con `next/font`) en el resto. Clases `font-sans` para el
  texto y `font-display` para titulares.
- Cuerpo: 17 px, interlineado 1.47, interletrado `-0.022em`.
- Titulares: clase `.headline` (peso 600, interletrado `-0.028em`, interlineado 1.05).
- Tamaños en píxeles exactos con `text-[Npx]`. Escala habitual:
  - 13–14 px: etiquetas, notas, pies.
  - 15 px: texto de tarjetas y de apoyo.
  - 17 px: cuerpo y botones.
  - 19–21 px: entradillas e intros de sección.
  - 28 px: títulos de tarjeta o subsección.
  - 40–48 px: títulos de sección.
  - 44 → 72 → 88 px (móvil → `sm` → `lg`): titular de la portada.
- Cifras que cambian (precios, contadores): `tabular-nums`.

## Forma y espacio

- Radios: `rounded-full` en botones, pastillas y controles segmentados; `rounded-[28px]` en tarjetas y paneles
  grandes; `rounded-[22px]` en tarjetas medianas; `rounded-xl`/`rounded-2xl` en campos e imágenes pequeñas.
- Sombras muy suaves y difusas, nunca duras: `shadow-[0_1px_8px_rgba(0,0,0,0.05)]` en tarjetas y
  `shadow-[0_2px_40px_rgba(0,0,0,0.06)]` en paneles destacados.
- Ancho máximo: `max-w-[1024px]` para secciones; `max-w-[640px]`–`max-w-[720px]` para texto y formularios.
- Mucho espacio vertical entre secciones. Si dudas, más aire y menos elementos.
- Menú fijo de 48 px (`scroll-padding-top: 48px`).

## Componentes habituales

- **Botón principal**: `rounded-full bg-alter-500 px-6 py-3 text-[17px] text-white transition-colors
  duration-300 hover:bg-alter-600`. Sin sombra.
- **Enlace con flecha**: texto en `alter-500` + `ChevronRight` (`size-4`) que se desplaza
  `group-hover:translate-x-0.5`.
- **Campo de formulario**: `rounded-xl border border-transparent bg-paper px-4 text-[17px]`; al enfocar,
  `focus:border-alter-500 focus:bg-white focus:ring-4 focus:ring-alter-500/15`.
- **Selector de modo**: `Segmented.tsx` (pastilla con fondo que se desliza con un muelle).
- **Iconos**: `lucide-react`, finos y pequeños (`size-4`/`size-5`), normalmente en `ink-3` o heredando el color.
- **Logos de plataformas**: `PlatformMark.tsx`; si falta el archivo, punto de color de la marca y nombre.
- Lo patrocinado siempre lleva la etiqueta «Patrocinado» y `rel="sponsored"`.

## Animaciones

Librería `motion` (`motion/react`). Movimiento lento, suave y discreto: acompaña, nunca distrae.

- Curva de marca: `APPLE_EASE = [0.28, 0.11, 0.32, 1]` (exportada en `components/Reveal.tsx`), y en CSS
  `ease-[var(--ease-apple)]` / `--ease-apple`.
- **Entrada al hacer scroll**: componente `Reveal`: aparece subiendo 28 px, `duration: 1`, una sola vez
  (`viewport once`, margen `-80px`). Para lo que se ve al cargar (titulares), `fade={false}`: solo sube 16 px y no
  empieza invisible, para no empeorar el LCP.
- **Listas**: escalonado de `0.05 s` por elemento, con tope de `0.6 s`; duración `0.8 s`.
- **Cambios de estado dentro de un panel** (pestañas, mensajes): `0.35 s` con `APPLE_EASE`.
- **Muelles**: `type: "spring"` con `bounce` bajo (0.12–0.15), nunca rebotes exagerados.
- **Hover y transiciones CSS**: `duration-300` en colores y flechas; `duration-700` y `scale-[1.04]` para
  imágenes dentro de tarjetas.
- **Contadores**: `CountUp` (1.4 s, se anima al entrar en pantalla).
- Todo respeta «reducir movimiento» gracias a `MotionProvider` (`reducedMotion="user"`). No lo saltes.

## Voz y textos

Todos los textos visibles viven en los diccionarios de `frontend/src/i18n/dictionaries/`, nunca en el componente.

- **Persona**: se trata al usuario de **tú** («Pega el enlace», «te dice cuánto ahorras»). Alter habla de sí
  mismo en tercera persona («Alter lo encuentra») o, cuando suena más cercano, en primera del plural («lo
  buscamos en {n} webs», «dónde buscamos»).
- **Tiempo verbal**: presente de indicativo para describir lo que hace Alter («Reconoce el producto», «busca a la
  vez»). Imperativo con tú en instrucciones y textos de apoyo («Pega un enlace, sube una foto o descríbelo»).
- **Botones y llamadas a la acción**: infinitivo, cortos («Buscar alternativas», «Empezar a buscar», «Leer la
  guía», «Ver todas las guías»).
- **Titulares**: frases muy cortas, rotundas y **con punto final** («Así de fácil.», «Tu próxima compra ya
  existe.», «Compra usado sin sustos.»). Juegos de contraste en dos tiempos («Segunda mano. Primera opción.»).
  Los títulos de SEO, de páginas y las preguntas frecuentes van sin punto.
- **Tono**: cercano, claro y optimista, sin tecnicismos ni exageraciones. Beneficio concreto (ahorro, rapidez,
  planeta) antes que características. Nada de urgencia falsa ni de culpabilizar.
- **Puntuación**: comillas latinas «», puntos suspensivos al final de ejemplos («iPhone 13 128 GB»…), dos puntos
  para explicar («Nada: es gratis»). Euros con el símbolo detrás y espacio («49,90 €»), coma decimal.
- **Marcas**: se escriben como las escribe cada marca (Wallapop, Back Market, AutoScout24) y no se traducen.
- Sostenibilidad como motivo de fondo, sin sermonear: «Cada objeto que compras de segunda mano es uno que no hay
  que fabricar».
