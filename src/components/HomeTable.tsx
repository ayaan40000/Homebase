import type { Home } from '../lib/types'
import { money, num } from '../lib/types'
import ScoreRing from './ScoreRing'

export default function HomeTable({
  homes,
  onOpen,
}: {
  homes: Home[]
  onOpen: (home: Home) => void
}) {
  return (
    <div className="table-wrap">
      <table className="home-table">
        <caption className="sr-only">Scored homes. Activate an address to open its detail.</caption>
        <thead>
          <tr>
            <th scope="col">Address</th>
            <th scope="col">Area</th>
            <th scope="col">Price</th>
            <th scope="col">$/sqft</th>
            <th scope="col">Beds/Baths</th>
            <th scope="col">Sqft</th>
            <th scope="col">Year</th>
            <th scope="col">DOM</th>
            <th scope="col">Deal</th>
            <th scope="col">Composite</th>
            <th scope="col">Book</th>
            <th scope="col">PITI %</th>
            <th scope="col">Schools</th>
          </tr>
        </thead>
        <tbody>
          {homes.map((h) => (
            <tr key={h.url}>
              <td>
                <button
                  type="button"
                  className="table-address"
                  onClick={() => onOpen(h)}
                  aria-label={`Open detail for ${h.address}`}
                >
                  {h.address}
                </button>{' '}
                <a
                  href={h.url}
                  target="_blank"
                  rel="noreferrer"
                  aria-label={`Open listing for ${h.address} in a new tab`}
                >
                  ↗
                </a>
              </td>
              <td>{h.area}</td>
              <td className="mono">{money(h.price)}</td>
              <td className="mono">{h.ppsf == null ? '—' : `$${h.ppsf}`}</td>
              <td>
                {num(h.beds)}/{num(h.baths)}
              </td>
              <td className="mono">{num(h.sqft)}</td>
              <td className="mono">{num(h.year)}</td>
              <td className="mono">{h.dom == null ? '—' : h.dom}</td>
              <td>
                <ScoreRing score={h.scores.deal_score} size={56} />
              </td>
              <td className="mono">{h.scores.composite_home_score?.toFixed(1) ?? '—'}</td>
              <td className="mono">
                {Math.round(h.bookMatch.score)}
                {h.bookMatch.sizeFlag === 'small'
                  ? ' · S'
                  : h.bookMatch.sizeFlag === 'large'
                    ? ' · L'
                    : ''}
              </td>
              <td className="mono">{h.ratios.front_end_ratio_pct.toFixed(1)}%</td>
              <td className="mono">{h.scores.school_access_0_10.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
