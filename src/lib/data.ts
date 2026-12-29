import top5Data from '../data/top5.json'
import coverageData from '../data/coverage.json'
import {
  parseCoverage,
  parseDeltaHistory,
  parseScoredData,
  parseTopPicks,
  type BoardData,
} from './validate'

export type { BoardData }

/**
 * The scored listings (~1.1MB) and delta history load as their own chunk
 * after first paint instead of inflating the main bundle; top5/coverage
 * are a few KB and stay static. Everything is runtime-validated so a
 * malformed publish surfaces as a readable error, not a blank page.
 */
export async function loadBoardData(): Promise<BoardData> {
  const [scoredMod, deltaMod] = await Promise.all([
    import('../data/scored.json'),
    import('../data/delta.json'),
  ])
  const { generated, homes } = parseScoredData(scoredMod.default)
  return {
    generated,
    homes,
    picks: parseTopPicks(top5Data),
    coverage: parseCoverage(coverageData),
    deltaHistory: parseDeltaHistory(deltaMod.default),
  }
}
