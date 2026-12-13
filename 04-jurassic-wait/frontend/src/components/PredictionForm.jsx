import { DAYS, HOURS, WEATHERS } from '../constants'

const fieldClass =
  'w-full rounded-lg border border-jungle-700 bg-jungle-950 px-3 py-2.5 text-base text-stone-100 ' +
  'focus:border-amber-glow focus:outline-none focus:ring-2 focus:ring-amber-glow/30 disabled:opacity-60'

const chipClass = (checked) =>
  `flex cursor-pointer items-center justify-center gap-2 rounded-lg border px-3 py-2.5 text-sm font-semibold transition
   has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-amber-glow/50
   ${checked
     ? 'border-amber-glow bg-amber-glow/15 text-amber-200'
     : 'border-jungle-700 bg-jungle-950 text-stone-300 hover:border-stone-500'}`

const labelClass = 'mb-1.5 block font-display text-xs uppercase tracking-[0.18em] text-stone-400'

export default function PredictionForm({ values, onChange, onSubmit, loading }) {
  const update = (field, value) => onChange({ ...values, [field]: value })

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        onSubmit()
      }}
      className="overflow-hidden rounded-2xl border border-jungle-700 bg-jungle-900 shadow-2xl shadow-black/40"
      aria-describedby="form-help"
    >
      <div className="hazard-stripes h-2" aria-hidden="true" />
      <div className="p-5 sm:p-6">
        <h2 className="font-display text-xl font-semibold uppercase tracking-wider text-stone-100">
          Conditions de visite
        </h2>
        <p id="form-help" className="mt-1 text-sm text-stone-400">
          Indiquez quand vous venez : nous estimons l'attente des trois attractions.
        </p>

        <fieldset disabled={loading} className="mt-5 grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="day" className={labelClass}>Jour</label>
            <select id="day" className={fieldClass} value={values.day_of_week}
              onChange={(e) => update('day_of_week', e.target.value)}>
              {DAYS.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
            </select>
          </div>

          <div>
            <label htmlFor="hour" className={labelClass}>Heure</label>
            <select id="hour" className={fieldClass} value={values.hour}
              onChange={(e) => update('hour', Number(e.target.value))}>
              {HOURS.map((h) => <option key={h} value={h}>{h} h</option>)}
            </select>
          </div>

          <div className="sm:col-span-2">
            <span id="weather-label" className={labelClass}>Météo</span>
            <div role="radiogroup" aria-labelledby="weather-label" className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-2">
              {WEATHERS.map((w) => (
                <label key={w.value} className={chipClass(values.weather === w.value)}>
                  <input type="radio" name="weather" value={w.value} checked={values.weather === w.value}
                    className="sr-only" onChange={() => update('weather', w.value)} />
                  <span aria-hidden="true">{w.icon}</span>{w.label}
                </label>
              ))}
            </div>
          </div>

          <div className="sm:col-span-2">
            <span id="holiday-label" className={labelClass}>Vacances scolaires</span>
            <div role="radiogroup" aria-labelledby="holiday-label" className="grid grid-cols-2 gap-2">
              {[{ value: 1, label: 'Oui' }, { value: 0, label: 'Non' }].map((o) => (
                <label key={o.value} className={chipClass(values.is_school_holiday === o.value)}>
                  <input type="radio" name="holiday" value={o.value} checked={values.is_school_holiday === o.value}
                    className="sr-only" onChange={() => update('is_school_holiday', o.value)} />
                  {o.label}
                </label>
              ))}
            </div>
          </div>
        </fieldset>

        <button type="submit" disabled={loading} aria-busy={loading}
          className="mt-6 flex w-full items-center justify-center gap-2 rounded-lg bg-amber-glow px-4 py-3 font-display
            text-base font-semibold uppercase tracking-widest text-jungle-950 shadow-lg shadow-amber-glow/20 transition
            hover:bg-amber-300 focus:outline-none focus-visible:ring-4 focus-visible:ring-amber-glow/40
            disabled:cursor-not-allowed disabled:opacity-60">
          {loading && (
            <span aria-hidden="true" className="size-4 animate-spin rounded-full border-2 border-jungle-950/30 border-t-jungle-950" />
          )}
          {loading ? 'Calcul des estimations…' : 'Estimer les temps d’attente'}
        </button>
      </div>
    </form>
  )
}
