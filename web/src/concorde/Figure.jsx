import { useState } from 'react'
import results from '../../../sim/results/experiment.json'

// The figure of piece 4, drawn from sim/results/experiment.json (written by `python sim/experiment.py`).
// Plain SVG, no chart library: the demo must run offline.
const SERIES = [
  ['central', 'Central DP', 'trust the operator', '#257de0'],
  ['network', 'Network DP (ours)', 'trust nobody; protects against other participants', '#f47230'],
  ['local', 'Local DP', 'trust nobody; protects against everyone', '#00b894'],
]
const W = 640, H = 340, L = 44, R = 150, T = 16, B = 40
const Y0 = 0.6, Y1 = 1.0

export default function Figure() {
  const epss = [...new Set(results.users.map((r) => r.eps))].sort((a, b) => a - b)
  const [eps, setEps] = useState(epss[epss.length - 1])
  const [hover, setHover] = useState(null)
  const rows = results.users.filter((r) => r.eps === eps)
  const ns = [...new Set(rows.map((r) => r.n))].sort((a, b) => a - b)
  const x = (n) => L + ((Math.log(n) - Math.log(ns[0])) / (Math.log(ns[ns.length - 1]) - Math.log(ns[0]))) * (W - L - R)
  const y = (v) => T + ((Y1 - Math.max(v, Y0)) / (Y1 - Y0)) * (H - T - B)
  const get = (variant, n) => rows.find((r) => r.variant === variant && r.n === n)
  const chance = ns.map((n) => get('network', n).chance)
  const pct = (v) => `${Math.round(v * 100)}%`
  const s = results.settings

  return (
    <div className="space-y-4">
      <section className="rounded-xl border border-stone-200 bg-white p-4">
        <h2 className="font-bold text-stone-900">What privacy costs</h2>
        <p className="mt-1 text-sm text-stone-600">
          Share of notes where the private model makes the same shown / not shown decision as the model
          without noise. All three private variants are given the same privacy budget.
        </p>

        <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
          <span className="text-stone-600">Privacy budget:</span>
          {epss.map((e) => (
            <button
              key={e}
              onClick={() => setEps(e)}
              aria-pressed={eps === e}
              className={`rounded-full border px-3 py-1 font-medium ${
                eps === e ? 'border-indigo-700 bg-indigo-700 text-white' : 'border-stone-300 text-stone-700 hover:border-stone-500'
              }`}
            >
              ε = {e} {e === epss[0] ? '(stricter)' : '(looser)'}
            </button>
          ))}
        </div>

        <svg viewBox={`0 0 ${W} ${H}`} className="mt-3 w-full" role="img"
             aria-label={`Agreement with the noise-free decisions against the number of users, at epsilon ${eps}`}
             onMouseLeave={() => setHover(null)}>
          {[0.6, 0.7, 0.8, 0.9, 1.0].map((v) => (
            <g key={v}>
              <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke="#e7e5e4" />
              <text x={L - 8} y={y(v) + 4} textAnchor="end" fontSize="12" fill="#78716c">{pct(v)}</text>
            </g>
          ))}
          {ns.map((n) => (
            <text key={n} x={x(n)} y={H - B + 18} textAnchor="middle" fontSize="12" fill="#78716c">
              {n.toLocaleString('en')}
            </text>
          ))}
          <text x={(L + W - R) / 2} y={H - 4} textAnchor="middle" fontSize="12" fill="#78716c">simulated users</text>

          <polyline fill="none" stroke="#a8a29e" strokeWidth="1.5" strokeDasharray="4 4"
                    points={ns.map((n, i) => `${x(n)},${y(chance[i])}`).join(' ')} />
          <text x={W - R + 10} y={y(chance[chance.length - 1]) - 8} fontSize="12" fill="#78716c">if no note were shown</text>

          {hover !== null && <line x1={x(hover)} x2={x(hover)} y1={T} y2={H - B} stroke="#a8a29e" />}

          {SERIES.map(([key, label, , color]) => {
            const last = get(key, ns[ns.length - 1]).agreement
            return (
              <g key={key}>
                <polyline fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round"
                          points={ns.map((n) => `${x(n)},${y(get(key, n).agreement)}`).join(' ')} />
                {ns.map((n) => (
                  <circle key={n} cx={x(n)} cy={y(get(key, n).agreement)} r={hover === n ? 5 : 4}
                          fill={color} stroke="#fff" strokeWidth="2" />
                ))}
                <text x={W - R + 10} y={y(last) + (key === 'central' ? -4 : key === 'network' ? 12 : 4)}
                      fontSize="12" fontWeight="600" fill="#1c1917">
                  {label} · {pct(last)}
                </text>
              </g>
            )
          })}

          {ns.map((n, i) => {
            const left = i === 0 ? L : (x(ns[i - 1]) + x(n)) / 2
            const right = i === ns.length - 1 ? W - R : (x(n) + x(ns[i + 1])) / 2
            return <rect key={n} x={left} y={T} width={right - left} height={H - T - B} fill="transparent"
                         onMouseEnter={() => setHover(n)} />
          })}
        </svg>

        <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-stone-600">
          {SERIES.map(([key, label, trust, color]) => (
            <span key={key}>
              <i className="mr-1.5 inline-block h-2.5 w-2.5 rounded-full align-middle" style={{ background: color }} />
              <b className="text-stone-800">{label}</b>: {trust}
              {hover !== null && <b className="text-stone-900"> · {pct(get(key, hover).agreement)}</b>}
            </span>
          ))}
        </div>
        <p className="mt-1 h-4 text-xs text-stone-500">
          {hover !== null ? `${hover.toLocaleString('en')} users` : 'Hover the chart to read the values.'}
        </p>

        <details className="mt-3 text-sm">
          <summary className="cursor-pointer font-medium text-indigo-700">Show the numbers</summary>
          <table className="mt-2 w-full text-left text-xs tabular-nums">
            <thead>
              <tr className="border-b border-stone-200 text-stone-500">
                <th className="py-1">Users</th>
                {SERIES.map(([key, label]) => <th key={key}>{label}</th>)}
                <th>No note shown</th>
              </tr>
            </thead>
            <tbody>
              {ns.map((n, i) => (
                <tr key={n} className="border-b border-stone-100">
                  <td className="py-1">{n.toLocaleString('en')}</td>
                  {SERIES.map(([key]) => (
                    <td key={key}>{pct(get(key, n).agreement)} <span className="text-stone-400">σ {get(key, n).sigma}</span></td>
                  ))}
                  <td>{pct(chance[i])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      </section>

      <section className="rounded-xl border border-stone-200 bg-white p-4 text-sm text-stone-700">
        <h2 className="font-bold text-stone-900">How to read it</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>Local DP never leaves the dashed line: with that much noise the model shows almost nothing.</li>
          <li>Network DP needs about twice as many users as a trusted operator to reach the same agreement, and trusts nobody.</li>
          <li>The feed in this demo has 2,000 simulated raters. At that size a strict budget and good agreement do not hold together.</li>
          <li>
            Measured by simulation, not proven: {s.K} rounds, clipping {s.C}, δ = {s.delta}, replacing one user,
            average of {s.noise_seeds.length} noise seeds. Each note here gets about 500 ratings; with sparser
            ratings more users are needed.
          </li>
        </ul>
      </section>
    </div>
  )
}
