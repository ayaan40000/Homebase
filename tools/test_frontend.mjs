// Frontend unit tests: pure lib logic only (validation, filter/sort,
// formatting). Node's built-in runner + type stripping, no new deps.
// Run: node --test tools/test_frontend.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  parseCoverage,
  parseDeltaHistory,
  parseScoredData,
  parseTopPicks,
} from '../src/lib/validate.ts'
import { DEFAULT_FILTERS, matchesFilters, sortHomes } from '../src/lib/filter.ts'
import { bandFor, daysBetween, fmtDate, median, money } from '../src/lib/types.ts'

function home(overrides = {}) {
  return {
    url: 'https://example.com/1',
    address: '1 Alpha St',
    area: 'Katy',
    subdivision: 'Alpha Lakes',
    price: 280000,
    beds: 4,
    baths: 2,
    sqft: 2000,
    year: 2010,
    dom: 30,
    flood: 3,
    ppsf: 140,
    flags: [],
    highlights: [],
    firstSeen: '2026-12-27',
    scores: {
      deal_score: 72,
      composite_home_score: 70,
      school_access_0_10: 8.25,
      components_0_100: {},
      estimated_components: [],
    },
    ratios: { front_end_ratio_pct: 26.1, est_monthly_piti_usd: 2175 },
    bookMatch: { score: 55, notes: [] },
    ...overrides,
  }
}

test('parseScoredData accepts a well-formed payload', () => {
  const out = parseScoredData({ generated: '2026-12-27', listings: [home()] })
  assert.equal(out.generated, '2026-12-27')
  assert.equal(out.homes.length, 1)
})

test('parseScoredData rejects malformed payloads with a path', () => {
  assert.throws(() => parseScoredData(null), /scored/)
  assert.throws(() => parseScoredData({ generated: 'x', listings: [] }), /listings/)
  assert.throws(
    () => parseScoredData({ generated: 'x', listings: [home({ price: 0 })] }),
    /listings\[0\]\.price/,
  )
  assert.throws(
    () => parseScoredData({ generated: 'x', listings: [home({ scores: null })] }),
    /scores/,
  )
  assert.throws(
    () =>
      parseScoredData({
        generated: 'x',
        listings: [home(), home({ address: '2 Beta St' })],
      }),
    /unique url/,
  )
  assert.throws(
    () => parseScoredData({ generated: 'x', listings: [home({ flags: 'new' })] }),
    /flags/,
  )
})

test('parseTopPicks / parseCoverage / parseDeltaHistory validate shape', () => {
  assert.equal(
    parseTopPicks({ top5: [{ address: 'a', url: 'u', rank: 1, price: 1 }] }).length,
    1,
  )
  assert.throws(() => parseTopPicks({ top5: [{ address: 'a' }] }), /top5\[0\]/)
  assert.deepEqual(parseCoverage({ runDate: '2026-12-27' }), {
    runDate: '2026-12-27',
    summary: '',
  })
  assert.throws(() => parseCoverage({}), /coverage\.runDate/)
  assert.equal(parseDeltaHistory({ generated: 'x', runs: [] }).runs.length, 0)
  assert.throws(
    () => parseDeltaHistory({ runs: [{ generated: 'x', added: [] }] }),
    /removed/,
  )
})

test('matchesFilters: query, anchor, new, cuts, schools', () => {
  const gen = '2026-12-27'
  assert.equal(matchesFilters(home(), DEFAULT_FILTERS, gen), true)
  assert.equal(
    matchesFilters(home(), { ...DEFAULT_FILTERS, query: 'alpha lakes' }, gen),
    true,
  )
  assert.equal(
    matchesFilters(home(), { ...DEFAULT_FILTERS, query: 'zeta' }, gen),
    false,
  )
  assert.equal(
    matchesFilters(home({ price: 301001 }), { ...DEFAULT_FILTERS, underAnchor: true }, gen),
    false,
  )
  assert.equal(matchesFilters(home(), { ...DEFAULT_FILTERS, isNew: true }, gen), true)
  assert.equal(
    matchesFilters(home({ firstSeen: '2026-12-20' }), { ...DEFAULT_FILTERS, isNew: true }, gen),
    false,
  )
  assert.equal(
    matchesFilters(home(), { ...DEFAULT_FILTERS, priceCuts: true }, gen),
    false,
  )
  assert.equal(
    matchesFilters(
      home({ flags: ['price-cut'] }),
      { ...DEFAULT_FILTERS, priceCuts: true },
      gen,
    ),
    true,
  )
  assert.equal(matchesFilters(home(), { ...DEFAULT_FILTERS, schools8: true }, gen), true)
})

test('sortHomes: nulls sink, directions hold, input untouched', () => {
  const a = home({ url: 'a', price: 300000, ppsf: null, dom: null })
  const b = home({ url: 'b', price: 260000, ppsf: 120, dom: 90 })
  const list = [a, b]
  assert.deepEqual(sortHomes(list, 'price-asc').map((h) => h.url), ['b', 'a'])
  assert.deepEqual(sortHomes(list, 'ppsf').map((h) => h.url), ['b', 'a'])
  assert.deepEqual(sortHomes(list, 'dom').map((h) => h.url), ['b', 'a'])
  assert.deepEqual(list.map((h) => h.url), ['a', 'b'])
})

test('formatting helpers edge cases', () => {
  assert.equal(median([]), null)
  assert.equal(median([3, 1, 2]), 2)
  assert.equal(median([1, 2, 3, 4]), 2.5)
  assert.equal(money(null), 'Not listed')
  assert.equal(money(259900.4), '$259,900')
  assert.equal(fmtDate('not-a-date'), 'not-a-date')
  assert.equal(daysBetween('2026-12-27', '2026-12-30'), 3)
  assert.equal(daysBetween('junk', '2026-12-30'), 0)
  assert.equal(bandFor(null).label, 'Not scored')
  assert.equal(bandFor(80).label, 'Elite')
  assert.equal(bandFor(49.9).label, 'Weak')
})
