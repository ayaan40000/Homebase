import type { Home } from './types'

export type SortKey =
  | 'composite'
  | 'deal'
  | 'book'
  | 'price-asc'
  | 'price-desc'
  | 'ppsf'
  | 'dom'
  | 'year'

export interface Filters {
  query: string
  areas: string[]
  sort: SortKey
  underAnchor: boolean
  score70: boolean
  isNew: boolean
  priceCuts: boolean
  schools8: boolean
}

export const DEFAULT_FILTERS: Filters = {
  query: '',
  areas: [],
  sort: 'composite',
  underAnchor: false,
  score70: false,
  isNew: false,
  priceCuts: false,
  schools8: false,
}

export const ANCHOR = 301000

export function sortHomes(list: Home[], sort: SortKey): Home[] {
  const arr = [...list]
  const by = (fn: (h: Home) => number, dir: 1 | -1 = -1) =>
    arr.sort((a, b) => dir * (fn(a) - fn(b)))
  switch (sort) {
    case 'deal':
      return by((h) => h.scores.deal_score ?? -1)
    case 'book':
      return by((h) => h.bookMatch?.score ?? -1)
    case 'price-asc':
      return by((h) => h.price, 1)
    case 'price-desc':
      return by((h) => h.price)
    case 'ppsf':
      return by((h) => h.ppsf ?? Number.MAX_SAFE_INTEGER, 1)
    case 'dom':
      return by((h) => h.dom ?? -1)
    case 'year':
      return by((h) => h.year ?? -1)
    default:
      return by((h) => h.scores.composite_home_score ?? -1)
  }
}

export function matchesFilters(h: Home, filters: Filters, generated: string): boolean {
  const q = filters.query.trim().toLowerCase()
  if (filters.areas.length && !filters.areas.includes(h.area)) return false
  if (q && !`${h.address} ${h.subdivision}`.toLowerCase().includes(q)) return false
  if (filters.underAnchor && h.price > ANCHOR) return false
  if (filters.score70 && (h.scores.deal_score ?? 0) < 70 && (h.scores.composite_home_score ?? 0) < 70)
    return false
  // "New this run" reads the Phase 1 firstSeen field — a home is new in
  // the run whose date it was first seen in — not the sticky 'new' flag.
  if (filters.isNew && h.firstSeen !== generated) return false
  if (filters.priceCuts && !h.flags.includes('price-cut')) return false
  if (filters.schools8 && h.scores.school_access_0_10 < 8) return false
  return true
}
