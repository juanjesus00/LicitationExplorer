const WINDOW = 8

// Devuelve las páginas visibles: una ventana de hasta 8 páginas alrededor de la actual,
// más la primera y la última con puntos suspensivos si quedan fuera.
function pageItems(page: number, totalPages: number): (number | '…')[] {
  if (totalPages <= WINDOW) return Array.from({ length: totalPages }, (_, i) => i + 1)
  let start = page - Math.floor(WINDOW / 2)
  start = Math.max(1, Math.min(start, totalPages - WINDOW + 1))
  const end = start + WINDOW - 1
  const items: (number | '…')[] = []
  if (start > 1) {
    items.push(1)
    if (start > 2) items.push('…')
  }
  for (let p = start; p <= end; p++) items.push(p)
  if (end < totalPages) {
    if (end < totalPages - 1) items.push('…')
    items.push(totalPages)
  }
  return items
}

export function Pagination({ page, count, pageSize = 20, onChange }: {
  page: number
  count: number
  pageSize?: number
  onChange: (page: number) => void
}) {
  const totalPages = Math.max(1, Math.ceil(count / pageSize))
  if (totalPages <= 1) return null
  const btn = 'rounded-md bg-emerald-800 px-3 py-1.5 text-sm font-medium text-white transition hover:bg-emerald-900 disabled:cursor-not-allowed disabled:opacity-50'
  const num = 'rounded-md border px-2.5 py-1.5 text-sm transition hover:bg-emerald-50 disabled:cursor-not-allowed'
  return (
    <nav aria-label="Paginación" className="mt-4 flex flex-col items-center gap-2">
      <span className="text-sm text-slate-600">Página {page} de {totalPages} ({count} licitaciones)</span>
      <div className="flex flex-wrap items-center justify-center gap-2">
        <button className={btn} onClick={() => onChange(page - 1)} disabled={page <= 1}>Anterior</button>
        <span className="flex flex-wrap items-center gap-1">
          {pageItems(page, totalPages).map((item, i) => item === '…'
            ? <span key={`gap-${i}`} className="px-1 text-slate-500">…</span>
            : (
              <button key={item} aria-label={`Página ${item}`} aria-current={item === page ? 'page' : undefined}
                className={item === page
                  ? num + ' border-emerald-800 bg-emerald-800 font-semibold text-white'
                  : num + ' border-slate-300 bg-white text-slate-800'}
                onClick={() => onChange(item)} disabled={item === page}>
                {item}
              </button>
            ))}
        </span>
        <button className={btn} onClick={() => onChange(page + 1)} disabled={page >= totalPages}>Siguiente</button>
      </div>
    </nav>
  )
}
