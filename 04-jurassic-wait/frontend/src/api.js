import { ATTRACTIONS } from './constants'

// URL publique de l'API (variable Vite, intégrée au build : aucun secret ici)
export const API_URL = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/+$/, '')

const TIMEOUT_MS = 10_000
const KNOWN_IDS = new Set(ATTRACTIONS.map((a) => a.id))

export class ApiError extends Error {
  constructor(message, { retryable = true } = {}) {
    super(message)
    this.name = 'ApiError'
    this.retryable = retryable
  }
}

/** Vérifie que la réponse respecte le contrat avant de l'afficher comme un succès. */
function parsePredictions(body) {
  if (!body || !Array.isArray(body.predictions)) {
    throw new ApiError('Réponse inattendue du service. Réessayez dans quelques instants.')
  }
  const byAttraction = new Map()
  for (const item of body.predictions) {
    const minutes = item?.predicted_wait_time
    if (!KNOWN_IDS.has(item?.attraction_id) || typeof minutes !== 'number' || !Number.isFinite(minutes)) {
      throw new ApiError('Réponse inattendue du service. Réessayez dans quelques instants.')
    }
    byAttraction.set(item.attraction_id, minutes)
  }
  if (byAttraction.size !== KNOWN_IDS.size) {
    throw new ApiError('Réponse incomplète du service. Réessayez dans quelques instants.')
  }
  return { byAttraction, modelName: body.model_name, modelVersion: body.model_version }
}

/** Envoie les 4 conditions à POST /predict et renvoie les estimations indexées par attraction_id. */
export async function fetchPredictions(conditions, externalSignal) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort('timeout'), TIMEOUT_MS)
  externalSignal?.addEventListener('abort', () => controller.abort('cancelled'))

  let response
  try {
    response = await fetch(`${API_URL}/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(conditions),
      signal: controller.signal,
    })
  } catch (error) {
    if (controller.signal.reason === 'cancelled') throw error
    if (controller.signal.reason === 'timeout') {
      throw new ApiError('Le service met trop de temps à répondre. Réessayez dans quelques instants.')
    }
    throw new ApiError('Le service est momentanément indisponible. Vérifiez votre connexion puis réessayez.')
  } finally {
    clearTimeout(timer)
  }

  if (response.status === 422) {
    throw new ApiError(
      'Les conditions envoyées ne sont pas acceptées par le service. Vérifiez le formulaire puis réessayez.',
      { retryable: false },
    )
  }
  if (response.status === 503) {
    throw new ApiError('Le service de prédiction est momentanément indisponible. Réessayez dans quelques instants.')
  }
  if (!response.ok) {
    throw new ApiError(`Le service a rencontré une erreur (code ${response.status}). Réessayez dans quelques instants.`)
  }

  let body
  try {
    body = await response.json()
  } catch {
    throw new ApiError('Réponse illisible du service. Réessayez dans quelques instants.')
  }
  return parsePredictions(body)
}

/** Interroge GET /health pour afficher l'état réel du service (sans bloquer l'interface). */
export async function fetchHealth(signal) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 5_000)
  signal?.addEventListener('abort', () => controller.abort())
  try {
    const response = await fetch(`${API_URL}/health`, { signal: controller.signal })
    const body = await response.json().catch(() => ({}))
    return response.ok && body.status === 'ok' ? 'online' : 'offline'
  } catch {
    return 'offline'
  } finally {
    clearTimeout(timer)
  }
}
