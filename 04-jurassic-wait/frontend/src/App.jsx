import { useEffect, useRef, useState } from 'react'
import { ApiError, fetchHealth, fetchPredictions } from './api'
import JungleLeaves from './components/JungleLeaves'
import PredictionForm from './components/PredictionForm'
import ResultCard from './components/ResultCard'
import { ATTRACTIONS, DAYS, WEATHERS, labelOf } from './constants'

// Valeurs initiales : aujourd'hui, à l'heure actuelle ramenée dans les horaires d'ouverture
function initialConditions() {
  const now = new Date()
  const day = DAYS[(now.getDay() + 6) % 7].value // getDay() : 0 = dimanche
  return {
    day_of_week: day,
    hour: Math.min(20, Math.max(9, now.getHours())),
    weather: 'Sunny',
    is_school_holiday: 0,
  }
}

function describe(conditions) {
  return [
    labelOf(DAYS, conditions.day_of_week),
    `${conditions.hour} h`,
    labelOf(WEATHERS, conditions.weather).toLowerCase(),
    conditions.is_school_holiday ? 'vacances scolaires' : 'hors vacances',
  ].join(' · ')
}

const SERVICE_STATUS = {
  checking: { label: 'Vérification du service…', dot: 'bg-stone-400' },
  online: { label: 'Service de prévision en ligne', dot: 'bg-emerald-400 animate-pulse' },
  offline: { label: 'Service de prévision injoignable', dot: 'bg-rose-500' },
}

export default function App() {
  const [conditions, setConditions] = useState(initialConditions)
  const [status, setStatus] = useState('idle') // idle | loading | success | error
  const [result, setResult] = useState(null)    // { byAttraction, conditions }
  const [error, setError] = useState(null)      // { message, retryable }
  const [service, setService] = useState('checking')
  const inFlight = useRef(null)

  // État réel du service au chargement (GET /health), et annulation des requêtes au démontage
  useEffect(() => {
    const controller = new AbortController()
    fetchHealth(controller.signal).then((state) => {
      if (!controller.signal.aborted) setService(state)
    })
    return () => {
      controller.abort()
      inFlight.current?.abort()
    }
  }, [])

  async function predict() {
    if (inFlight.current) return // pas d'envoi multiple pendant une requête
    const controller = new AbortController()
    inFlight.current = controller
    const sent = { ...conditions }

    setStatus('loading')
    setResult(null) // les anciennes estimations ne doivent pas passer pour des résultats frais
    setError(null)
    try {
      const { byAttraction } = await fetchPredictions(sent, controller.signal)
      setResult({ byAttraction, conditions: sent })
      setStatus('success')
      setService('online')
    } catch (err) {
      if (controller.signal.aborted && !(err instanceof ApiError)) return
      setError({
        message: err instanceof ApiError ? err.message : 'Une erreur inattendue est survenue. Réessayez.',
        retryable: err instanceof ApiError ? err.retryable : true,
      })
      setStatus('error')
      fetchHealth().then(setService) // met à jour le voyant avec l'état réel du service
    } finally {
      inFlight.current = null
    }
  }

  const loading = status === 'loading'
  const shortest = result ? Math.min(...ATTRACTIONS.map((a) => result.byAttraction.get(a.id))) : null
  const changedSinceResult = result && JSON.stringify(result.conditions) !== JSON.stringify(conditions)
  const serviceInfo = SERVICE_STATUS[service]

  return (
    <div className="min-h-screen bg-jungle-950 text-stone-200">
      <header className="relative overflow-hidden bg-[radial-gradient(ellipse_at_top,_#2d4a32_0%,_#142218_55%,_#0b120d_100%)]">
        <div className="scanlines absolute inset-0" aria-hidden="true" />
        <JungleLeaves className="absolute inset-x-0 bottom-0 h-40 w-full sm:h-56" />
        <div className="relative mx-auto max-w-5xl px-4 pb-32 pt-8 sm:px-6 sm:pt-12">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="font-display text-sm uppercase tracking-[0.35em] text-amber-glow">Parc d’aventure préhistorique</p>
            <p role="status" className="flex items-center gap-2 rounded-full border border-jungle-700 bg-jungle-950/70
              px-3 py-1 font-mono text-xs text-stone-300">
              <span className={`size-2 rounded-full ${serviceInfo.dot}`} aria-hidden="true" />
              {serviceInfo.label}
            </p>
          </div>
          <h1 className="mt-4 font-display text-5xl font-bold uppercase leading-none tracking-wide text-stone-50
            drop-shadow-[0_4px_12px_rgba(0,0,0,0.6)] sm:text-7xl">
            Jurassic <span className="text-amber-glow">Wait</span>
          </h1>
          <p className="mt-3 max-w-2xl text-base text-stone-300 sm:text-lg">
            Centre de prévision des files d’attente. Choisissez votre jour, votre heure et la météo :
            nous estimons l’attente des trois attractions pour organiser votre expédition.
          </p>
        </div>
      </header>

      <main className="relative mx-auto -mt-24 max-w-5xl px-4 pb-16 sm:px-6">
        <div className="grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <PredictionForm values={conditions} onChange={setConditions} onSubmit={predict} loading={loading} />

          <section aria-labelledby="results-title" aria-live="polite" aria-busy={loading}
            className="rounded-2xl border border-jungle-700 bg-jungle-800/80 p-5 shadow-2xl shadow-black/40 backdrop-blur sm:p-6">
            <h2 id="results-title" className="font-display text-xl font-semibold uppercase tracking-wider text-stone-100">
              Temps d’attente estimés
            </h2>

            {status === 'idle' && (
              <div className="mt-4 rounded-xl border-2 border-dashed border-jungle-700 p-6 text-center text-stone-400">
                <p className="text-4xl" aria-hidden="true">🦕</p>
                <p className="mt-2">Renseignez vos conditions de visite puis lancez l’estimation.</p>
              </div>
            )}

            {loading && (
              <div className="mt-4 grid gap-4">
                <p className="font-mono text-sm text-amber-glow">&gt; Calcul des estimations…</p>
                {ATTRACTIONS.map((a) => (
                  <div key={a.id} className="h-24 animate-pulse rounded-xl bg-jungle-700/60" />
                ))}
              </div>
            )}

            {status === 'error' && error && (
              <div role="alert" className="mt-4 overflow-hidden rounded-xl border border-rose-500/60 bg-rose-950/40">
                <div className="h-1.5 bg-[repeating-linear-gradient(-45deg,#f43f5e_0_10px,#1c0a0f_10px_20px)]" aria-hidden="true" />
                <div className="p-5">
                  <p className="font-display text-lg font-semibold uppercase tracking-wide text-rose-200">
                    Impossible d’obtenir les estimations
                  </p>
                  <p className="mt-1 text-sm text-rose-100/90">{error.message}</p>
                  {error.retryable && (
                    <button type="button" onClick={predict}
                      className="mt-4 rounded-lg bg-rose-600 px-4 py-2 font-display text-sm font-semibold uppercase
                        tracking-wider text-white hover:bg-rose-500 focus:outline-none focus-visible:ring-4 focus-visible:ring-rose-500/40">
                      Réessayer
                    </button>
                  )}
                </div>
              </div>
            )}

            {status === 'success' && result && (
              <>
                <p className="mt-2 font-mono text-xs text-stone-400">
                  &gt; Pour : <span className="text-stone-200">{describe(result.conditions)}</span>
                </p>
                {changedSinceResult && (
                  <p className="mt-3 rounded-lg border border-amber-glow/40 bg-amber-glow/10 px-3 py-2 text-sm text-amber-200">
                    Vous avez modifié les conditions : relancez l’estimation pour mettre à jour les résultats.
                  </p>
                )}
                <div className="mt-6 grid gap-6">
                  {ATTRACTIONS.map((a) => {
                    const minutes = result.byAttraction.get(a.id)
                    return <ResultCard key={a.id} attraction={a} minutes={minutes} isShortest={minutes === shortest} />
                  })}
                </div>
              </>
            )}

            <p className="mt-6 text-xs text-stone-400">
              ⚠️ Estimations calculées à partir de données <strong className="text-stone-200">fictives</strong> par un
              modèle statistique. Les durées réelles peuvent varier.
            </p>
          </section>
        </div>

        <section aria-labelledby="attractions-title" className="mt-12">
          <h2 id="attractions-title" className="font-display text-2xl font-semibold uppercase tracking-wider text-stone-100">
            Les attractions du parc
          </h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            {ATTRACTIONS.map((a) => (
              <article key={a.id} className="overflow-hidden rounded-xl border border-jungle-700 bg-jungle-900">
                <div className="hazard-stripes h-1.5" aria-hidden="true" />
                <div className="p-5">
                  <p className="text-3xl" aria-hidden="true">{a.emoji}</p>
                  <h3 className="mt-2 font-display text-lg font-semibold uppercase tracking-wide text-stone-100">{a.name}</h3>
                  <p className="mt-1 text-sm text-stone-400">{a.description}</p>
                </div>
              </article>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-jungle-800 py-6 text-center text-xs text-stone-500">
        Jurassic Wait · Parc et données fictifs · Projet pédagogique Holberton School
      </footer>
    </div>
  )
}
