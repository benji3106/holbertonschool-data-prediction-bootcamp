const GAUGE_MAX = 120 // minutes représentées par une jauge pleine

function formatMinutes(minutes) {
  const rounded = Math.round(minutes)
  if (rounded < 1) return '< 1 min'
  if (rounded < 60) return `${rounded} min`
  const h = Math.floor(rounded / 60)
  const m = rounded % 60
  return `${h} h ${String(m).padStart(2, '0')}`
}

function levelOf(minutes) {
  if (minutes < 15) return { label: 'Attente faible', text: 'text-emerald-300', bar: 'bg-emerald-400' }
  if (minutes < 45) return { label: 'Attente modérée', text: 'text-amber-300', bar: 'bg-amber-glow' }
  return { label: 'Attente élevée', text: 'text-rose-300', bar: 'bg-rose-500' }
}

export default function ResultCard({ attraction, minutes, isShortest }) {
  const level = levelOf(minutes)
  const fill = Math.min(100, Math.max(3, (minutes / GAUGE_MAX) * 100))
  return (
    <article className={`relative rounded-xl border bg-jungle-900 p-4 sm:p-5
      ${isShortest ? 'border-amber-glow shadow-lg shadow-amber-glow/10' : 'border-jungle-700'}`}>
      {isShortest && (
        <span className="absolute -top-3 left-4 whitespace-nowrap rounded bg-amber-glow px-2.5 py-0.5 font-display
          text-xs font-semibold uppercase tracking-wider text-jungle-950">
          Attente la plus courte
        </span>
      )}
      <div className="flex items-center gap-3">
        <span aria-hidden="true" className="text-3xl">{attraction.emoji}</span>
        <div className="min-w-0 flex-1">
          <h3 className="font-display text-lg font-semibold uppercase tracking-wide text-stone-100">{attraction.name}</h3>
          <p className={`text-xs font-semibold ${level.text}`}>{level.label}</p>
        </div>
        <p className="text-right">
          <span className="block text-xs uppercase tracking-wider text-stone-500">environ</span>
          <span className="whitespace-nowrap font-mono text-2xl font-bold text-amber-glow sm:text-3xl">
            {formatMinutes(minutes)}
          </span>
        </p>
      </div>
      <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-jungle-950" aria-hidden="true">
        <div className={`h-full rounded-full ${level.bar}`} style={{ width: `${fill}%` }} />
      </div>
      {Math.round(minutes) < 1 && (
        <p className="mt-3 text-xs text-stone-400">
          Attente quasi nulle : dans ces conditions, l’attraction peut aussi être fermée.
        </p>
      )}
    </article>
  )
}
