import { useRef, useState } from 'react'
import type { DragEvent, KeyboardEvent } from 'react'

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function UploadIcon({ className = 'h-6 w-6' }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M12 16V4" />
      <path d="m7 9 5-5 5 5" />
      <path d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" />
    </svg>
  )
}

function FileIcon({ className = 'h-5 w-5' }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" />
      <path d="M14 3v5h5" />
    </svg>
  )
}

type FileDropProps = {
  file: File | null
  onChange: (file: File | null) => void
  accept?: string
  label?: string
  hint?: string
  disabled?: boolean
  compact?: boolean
  ariaLabel?: string
  className?: string
}

// Zona para subir un archivo: pulsar para elegir o arrastrar y soltar.
export function FileDrop({
  file, onChange, accept, label = 'Arrastra un archivo aquí o pulsa para elegirlo',
  hint, disabled = false, compact = false, ariaLabel, className = '',
}: FileDropProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  const pick = () => { if (!disabled) inputRef.current?.click() }
  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick() }
  }
  const onDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    if (!disabled && !dragging) setDragging(true)
  }
  const onDragLeave = (e: DragEvent<HTMLDivElement>) => {
    if (e.currentTarget.contains(e.relatedTarget as Node | null)) return
    setDragging(false)
  }
  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setDragging(false)
    if (disabled) return
    const dropped = e.dataTransfer.files?.[0]
    if (dropped) onChange(dropped)
  }

  const base = compact ? 'rounded-lg px-3 py-2' : 'rounded-xl px-5 py-6'
  const state = disabled
    ? 'cursor-not-allowed border-slate-200 bg-slate-50 text-slate-400'
    : dragging
      ? 'cursor-pointer border-emerald-500 bg-emerald-50 ring-4 ring-emerald-100'
      : 'cursor-pointer border-slate-300 bg-slate-50/60 text-slate-600 hover:border-emerald-400 hover:bg-emerald-50/40'

  return (
    <div className={className}>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        aria-label={ariaLabel ?? label}
        disabled={disabled}
        onChange={(e) => { onChange(e.target.files?.[0] ?? null); e.target.value = '' }}
      />
      {file ? (
        <div className={`flex items-center gap-3 border border-emerald-200 bg-emerald-50/70 ${compact ? 'rounded-lg px-3 py-2' : 'rounded-xl px-4 py-3'}`}>
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-emerald-600/10 text-emerald-700">
            <FileIcon />
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-slate-900" title={file.name}>{file.name}</p>
            <p className="text-xs text-slate-500">{formatSize(file.size)} · listo para subir</p>
          </div>
          {!disabled && (
            <div className="flex shrink-0 items-center gap-1">
              <button type="button" onClick={pick} className="rounded-md px-2 py-1 text-xs font-medium text-emerald-800 hover:bg-emerald-100">
                Cambiar
              </button>
              <button type="button" onClick={() => onChange(null)} aria-label="Quitar archivo"
                className="rounded-md p-1 text-slate-500 hover:bg-white hover:text-red-600">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" className="h-4 w-4" aria-hidden="true">
                  <path d="M6 6l12 12M18 6 6 18" />
                </svg>
              </button>
            </div>
          )}
        </div>
      ) : (
        <div
          role="button"
          tabIndex={disabled ? -1 : 0}
          aria-label={ariaLabel ?? label}
          aria-disabled={disabled}
          onClick={pick}
          onKeyDown={onKey}
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onDrop={onDrop}
          className={`flex border border-dashed transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 ${base} ${state} ${compact ? 'items-center gap-3' : 'flex-col items-center justify-center gap-2 text-center'}`}
        >
          <span className={`flex shrink-0 items-center justify-center rounded-full ${compact ? 'h-8 w-8' : 'h-11 w-11'} ${dragging ? 'bg-emerald-600 text-white' : 'bg-white text-emerald-700 shadow-sm'}`}>
            <UploadIcon className={compact ? 'h-4 w-4' : 'h-5 w-5'} />
          </span>
          <div className={compact ? 'min-w-0' : ''}>
            <p className={`font-medium ${compact ? 'text-sm text-slate-700' : 'text-sm text-slate-800'}`}>{label}</p>
            {hint && <p className="mt-0.5 text-xs text-slate-500">{hint}</p>}
          </div>
        </div>
      )}
    </div>
  )
}
