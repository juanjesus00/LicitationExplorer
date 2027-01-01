import { Link } from 'react-router-dom'

function Icon({ d, className = 'h-6 w-6' }: { d: string; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d={d} />
    </svg>
  )
}

const ICONS = {
  radar: 'M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0M12 12V3M12 12l6.4 6.4M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
  doc: 'M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5M9 13h6M9 17h6',
  spark: 'M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M18 6l-2.5 2.5M8.5 15.5 6 18',
  folder: 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z',
  bell: 'M18 8a6 6 0 1 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0',
  check: 'M20 6 9 17l-5-5',
  user: 'M12 12a4 4 0 1 0 0-8a4 4 0 1 0 0 8M4 21a8 8 0 0 1 16 0',
  building: 'M4 21V5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v16M15 9h3a2 2 0 0 1 2 2v10M8 7h3M8 11h3M8 15h3M2 21h20',
  arrow: 'M5 12h14M13 6l6 6-6 6',
}

const FEATURES = [
  { icon: ICONS.radar, title: 'Radar adaptativo', text: 'Cada licitación recibe una puntuación según su sector, CPV, territorio y presupuesto. El sistema le explica por qué encaja o no.' },
  { icon: ICONS.doc, title: 'Análisis del pliego con IA', text: 'Extrae requisitos y criterios, y crea una matriz de cumplimiento clara para decidir si vale la pena presentarse.' },
  { icon: ICONS.spark, title: 'Memoria técnica con IA', text: 'La IA redacta un borrador de la memoria técnica y la documentación para presentarse a la licitación.' },
  { icon: ICONS.folder, title: 'Documentos de empresa', text: 'Suba certificados, fichas y memorias anteriores. La IA los revisa y los usa como contexto en sus análisis.' },
  { icon: ICONS.bell, title: 'Alertas y calendario', text: 'Reciba avisos de las licitaciones que le encajan y no pierda ningún plazo de presentación.' },
  { icon: ICONS.check, title: 'Datos reales de PLACSP', text: 'Las licitaciones se importan de la Plataforma de Contratación del Sector Público. Sin datos de relleno.' },
]

const STEPS = [
  { title: 'Cree su cuenta', text: 'Elija persona física o empresa. El alta tarda menos de un minuto.' },
  { title: 'Describa su actividad', text: 'Indique sector, territorio, CPV y presupuesto. El radar aprende lo que le interesa.' },
  { title: 'Revise y prepárese', text: 'Vea las licitaciones recomendadas, guarde las mejores y analice el pliego.' },
]

const FAQS = [
  { q: '¿Necesito cuenta para buscar licitaciones?', a: 'No. La búsqueda pública muestra los datos básicos. Para guardar, recibir alertas, analizar pliegos y usar la IA necesita una cuenta.' },
  { q: '¿Qué diferencia hay entre persona física y empresa?', a: 'La cuenta de persona física solo muestra las licitaciones y su acceso directo a la hora de presentarse. La cuenta de empresa incluye el radar, el análisis de pliegos, la memoria técnica y los documentos.' },
  { q: '¿De dónde salen las licitaciones?', a: 'Se importan del feed Atom de la Plataforma de Contratación del Sector Público (PLACSP), y también se pueden cargar por archivos CSV o JSON.' },
  { q: '¿Mis documentos son públicos?', a: 'No. Los documentos de su empresa solo los ven los miembros de la empresa.' },
]

// Página pública de inicio. Da la bienvenida y anima a crear una cuenta.
export function LandingPage() {
  return (
    <div className="min-h-screen bg-white text-slate-800">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/85 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link to="/" className="flex items-center gap-2 text-lg font-bold tracking-tight text-emerald-800">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-800 text-white">
              <Icon d={ICONS.radar} className="h-5 w-5" />
            </span>
            LicitaRadar
          </Link>
          <nav aria-label="Público" className="hidden items-center gap-1 text-sm sm:flex">
            <a href="#funciones" className="rounded-md px-3 py-1.5 text-slate-600 transition hover:bg-slate-100">Funciones</a>
            <a href="#como-funciona" className="rounded-md px-3 py-1.5 text-slate-600 transition hover:bg-slate-100">Cómo funciona</a>
            <Link to="/licitaciones" className="rounded-md px-3 py-1.5 text-slate-600 transition hover:bg-slate-100">Licitaciones</Link>
            <Link to="/planes" className="rounded-md px-3 py-1.5 text-slate-600 transition hover:bg-slate-100">Planes</Link>
          </nav>
          <div className="flex items-center gap-2 text-sm">
            <Link to="/login" className="rounded-md px-3 py-2 font-medium text-emerald-800 transition hover:bg-emerald-50">Entrar</Link>
            <Link to="/registro" className="rounded-md bg-emerald-800 px-4 py-2 font-medium text-white shadow-sm transition hover:bg-emerald-900">
              Crear cuenta
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Portada */}
        <section className="relative overflow-hidden bg-gradient-to-b from-emerald-50 via-emerald-50/40 to-white">
          <div aria-hidden="true" className="pointer-events-none absolute -top-32 right-[-10%] h-96 w-96 rounded-full bg-emerald-200/50 blur-3xl" />
          <div aria-hidden="true" className="pointer-events-none absolute -left-24 top-40 h-72 w-72 rounded-full bg-teal-200/40 blur-3xl" />
          <div className="relative mx-auto max-w-6xl px-5 pb-20 pt-16 sm:pt-24">
            <div className="mx-auto max-w-3xl text-center">
              <p className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-white px-3 py-1 text-xs font-medium text-emerald-800 shadow-sm">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                Licitaciones reales de PLACSP
              </p>
              <h1 className="mt-6 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
                Encuentre licitaciones públicas que{' '}
                <span className="bg-gradient-to-r from-emerald-700 to-teal-600 bg-clip-text text-transparent">encajan con su empresa</span>
              </h1>
              <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-600">
                LicitaRadar busca por usted, le explica por qué cada licitación le interesa y
                le ayuda a preparar el pliego, la memoria técnica y la documentación para presentarse.
              </p>
              <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
                <Link to="/registro"
                  className="inline-flex w-full items-center justify-center gap-2 rounded-md bg-emerald-800 px-6 py-3 font-medium text-white shadow-sm transition hover:bg-emerald-900 sm:w-auto">
                  Crear cuenta gratis
                  <Icon d={ICONS.arrow} className="h-4 w-4" />
                </Link>
                <Link to="/licitaciones"
                  className="inline-flex w-full items-center justify-center rounded-md border border-slate-300 bg-white px-6 py-3 font-medium text-slate-700 transition hover:bg-slate-50 sm:w-auto">
                  Buscar licitaciones
                </Link>
              </div>
              <p className="mt-4 text-sm text-slate-500">
                Sin tarjeta de crédito · ¿Ya tiene cuenta? <Link to="/login" className="font-medium text-emerald-800 underline">Entre aquí</Link>
              </p>
            </div>

            <dl className="mx-auto mt-14 grid max-w-4xl grid-cols-1 gap-4 sm:grid-cols-3">
              {[
                ['Datos de PLACSP', 'Licitaciones reales, actualizadas a diario.'],
                ['IA integrada', 'Análisis del pliego y memoria técnica en minutos.'],
                ['Para empresas y profesionales', 'Cuenta de empresa completa o cuenta de persona física.'],
              ].map(([title, text]) => (
                <div key={title} className="rounded-xl border border-slate-200 bg-white/80 p-5 shadow-sm">
                  <dt className="font-semibold text-slate-900">{title}</dt>
                  <dd className="mt-1 text-sm text-slate-600">{text}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        {/* Funciones */}
        <section id="funciones" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-20">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">Funciones</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">Todo lo necesario para ganar licitaciones</h2>
            <p className="mt-3 text-slate-600">Desde la búsqueda hasta la documentación final, en un mismo lugar.</p>
          </div>
          <div className="mt-12 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <article key={f.title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:border-emerald-200 hover:shadow-md">
                <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                  <Icon d={f.icon} />
                </span>
                <h3 className="mt-4 font-semibold text-slate-900">{f.title}</h3>
                <p className="mt-2 text-sm text-slate-600">{f.text}</p>
              </article>
            ))}
          </div>
        </section>

        {/* Cómo funciona */}
        <section id="como-funciona" className="scroll-mt-20 border-y border-slate-200 bg-slate-50">
          <div className="mx-auto max-w-6xl px-5 py-20">
            <div className="mx-auto max-w-2xl text-center">
              <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">Cómo funciona</p>
              <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">Empiece en tres pasos</h2>
            </div>
            <ol className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-3">
              {STEPS.map((s, i) => (
                <li key={s.title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                  <span className="flex h-9 w-9 items-center justify-center rounded-full bg-emerald-800 font-semibold text-white">{i + 1}</span>
                  <h3 className="mt-4 font-semibold text-slate-900">{s.title}</h3>
                  <p className="mt-2 text-sm text-slate-600">{s.text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* Tipos de cuenta */}
        <section className="mx-auto max-w-6xl px-5 py-20">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">Elija su perfil</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">Dos formas de usar LicitaRadar</h2>
          </div>
          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-2">
            <article className="flex flex-col rounded-xl border border-slate-200 bg-white p-7 shadow-sm">
              <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-slate-100 text-slate-700">
                <Icon d={ICONS.user} />
              </span>
              <h3 className="mt-4 text-xl font-semibold text-slate-900">Persona física</h3>
              <p className="mt-2 flex-1 text-sm text-slate-600">
                Para profesionales que trabajan por su cuenta. Vea las licitaciones y entre directamente a cada una.
                Sin configuraciones.
              </p>
              <ul className="mt-4 space-y-2 text-sm text-slate-700">
                {['Listado de licitaciones', 'Acceso directo a cada licitación', 'Búsqueda pública y filtros'].map((t) => (
                  <li key={t} className="flex items-center gap-2"><span className="text-emerald-700">✔</span>{t}</li>
                ))}
              </ul>
              <Link to="/registro?tipo=individual"
                className="mt-6 inline-flex items-center justify-center rounded-md border border-emerald-800 px-4 py-2.5 font-medium text-emerald-800 transition hover:bg-emerald-50">
                Crear cuenta de persona física
              </Link>
            </article>
            <article className="flex flex-col rounded-xl border-2 border-emerald-700 bg-white p-7 shadow-sm">
              <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                <Icon d={ICONS.building} />
              </span>
              <h3 className="mt-4 text-xl font-semibold text-slate-900">Empresa</h3>
              <p className="mt-2 flex-1 text-sm text-slate-600">
                Para empresas que quieren encontrar y preparar licitaciones con ayuda de la IA.
              </p>
              <ul className="mt-4 space-y-2 text-sm text-slate-700">
                {['Radar con puntuación explicada', 'Análisis del pliego y matriz de cumplimiento', 'Memoria técnica y documentación con IA', 'Documentos de empresa y equipo'].map((t) => (
                  <li key={t} className="flex items-center gap-2"><span className="text-emerald-700">✔</span>{t}</li>
                ))}
              </ul>
              <Link to="/registro?tipo=company"
                className="mt-6 inline-flex items-center justify-center rounded-md bg-emerald-800 px-4 py-2.5 font-medium text-white transition hover:bg-emerald-900">
                Crear cuenta de empresa
              </Link>
            </article>
          </div>
        </section>

        {/* Llamada final */}
        <section className="mx-auto max-w-6xl px-5 pb-20">
          <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-emerald-800 to-teal-700 px-6 py-12 text-center shadow-lg sm:px-12">
            <div aria-hidden="true" className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-white/10 blur-2xl" />
            <h2 className="relative text-3xl font-bold tracking-tight text-white">Empiece hoy a encontrar su próxima licitación</h2>
            <p className="relative mx-auto mt-3 max-w-xl text-emerald-50">
              Cree su cuenta en menos de un minuto. Puede empezar como persona física y ampliar después.
            </p>
            <div className="relative mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link to="/registro"
                className="inline-flex w-full items-center justify-center rounded-md bg-white px-6 py-3 font-medium text-emerald-900 shadow-sm transition hover:bg-emerald-50 sm:w-auto">
                Crear cuenta gratis
              </Link>
              <Link to="/como-funciona"
                className="inline-flex w-full items-center justify-center rounded-md border border-white/40 px-6 py-3 font-medium text-white transition hover:bg-white/10 sm:w-auto">
                Ver cómo funciona
              </Link>
            </div>
          </div>
        </section>

        {/* Preguntas frecuentes */}
        <section className="border-t border-slate-200 bg-slate-50">
          <div className="mx-auto max-w-3xl px-5 py-20">
            <h2 className="text-center text-3xl font-bold tracking-tight text-slate-900">Preguntas frecuentes</h2>
            <div className="mt-8 space-y-3">
              {FAQS.map((f) => (
                <details key={f.q} className="group rounded-xl border border-slate-200 bg-white p-4 shadow-sm open:shadow-md">
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-3 font-medium text-slate-900">
                    {f.q}
                    <span className="text-emerald-700 transition group-open:rotate-45">+</span>
                  </summary>
                  <p className="mt-3 text-sm text-slate-600">{f.a}</p>
                </details>
              ))}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-5 py-8 text-sm text-slate-500 sm:flex-row">
          <span className="flex items-center gap-2 font-semibold text-emerald-800">
            <Icon d={ICONS.radar} className="h-4 w-4" />
            LicitaRadar
          </span>
          <nav className="flex flex-wrap items-center justify-center gap-4">
            <Link to="/licitaciones" className="hover:text-slate-800">Licitaciones</Link>
            <Link to="/planes" className="hover:text-slate-800">Planes</Link>
            <Link to="/como-funciona" className="hover:text-slate-800">Cómo funciona</Link>
            <Link to="/login" className="hover:text-slate-800">Entrar</Link>
          </nav>
          <span>© {new Date().getFullYear()} LicitaRadar</span>
        </div>
      </footer>
    </div>
  )
}
