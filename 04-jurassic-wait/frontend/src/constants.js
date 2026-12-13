// Métadonnées d'affichage. Les identifiants correspondent exactement à attraction_id renvoyé par l'API.
export const ATTRACTIONS = [
  {
    id: 't_rex_escape',
    name: 'T-Rex Escape',
    emoji: '🦖',
    description: 'Montagnes russes à sensations fortes au milieu des enclos de tyrannosaures.',
  },
  {
    id: 'raptor_river',
    name: 'Raptor River',
    emoji: '🌊',
    description: 'Descente aquatique à travers une jungle peuplée de vélociraptors.',
  },
  {
    id: 'jurassic_safari',
    name: 'Jurassic Safari',
    emoji: '🦕',
    description: 'Expédition familiale en véhicule à la rencontre des grands herbivores.',
  },
]

// Libellés en français, valeurs envoyées = contrat exact de POST /predict
export const DAYS = [
  { value: 'Monday', label: 'Lundi' },
  { value: 'Tuesday', label: 'Mardi' },
  { value: 'Wednesday', label: 'Mercredi' },
  { value: 'Thursday', label: 'Jeudi' },
  { value: 'Friday', label: 'Vendredi' },
  { value: 'Saturday', label: 'Samedi' },
  { value: 'Sunday', label: 'Dimanche' },
]

export const WEATHERS = [
  { value: 'Sunny', label: 'Ensoleillé', icon: '☀️' },
  { value: 'Cloudy', label: 'Nuageux', icon: '☁️' },
  { value: 'Rainy', label: 'Pluvieux', icon: '🌧️' },
  { value: 'Storm', label: 'Orageux', icon: '⛈️' },
]

export const HOURS = Array.from({ length: 12 }, (_, i) => 9 + i) // 9 → 20

export const labelOf = (options, value) => options.find((o) => o.value === value)?.label ?? value
