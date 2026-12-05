import { useState } from 'react'

const TONE = {
  positive: ['border-emerald-300 bg-emerald-50 text-emerald-900', '✓'],
  neutral: ['border-stone-300 bg-stone-50 text-stone-700', 'i'],
  caution: ['border-amber-400 bg-amber-50 text-amber-900', '!'],
}

// Credibility of the source a post links to: explained signals with an appeal option, never one score.
export default function LinkSignals({ link }) {
  const signals = link?.signals ?? []
  const [openId, setOpenId] = useState(null)
  const [appealed, setAppealed] = useState({})
  const open = signals.find((s) => s.id === openId)
  if (!signals.length) return null

  return (
    <div className="rounded-lg border border-indigo-200 bg-white p-3" data-concorde-signals>
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1.5">
        <span className="text-[11px] font-bold uppercase tracking-wide text-indigo-700">Link check</span>
        <span className="truncate text-xs text-stone-600">{link.domain}</span>
        {signals.map((s) => {
          const [tone, glyph] = TONE[s.tone] ?? TONE.neutral
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => setOpenId(openId === s.id ? null : s.id)}
              aria-expanded={openId === s.id}
              className={`flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-semibold ${tone} ${openId === s.id ? 'ring-2 ring-indigo-300' : ''}`}
            >
              <span className="flex h-3.5 w-3.5 items-center justify-center rounded-full bg-current/15 text-[10px] font-bold" aria-hidden="true">{glyph}</span>
              {s.label}
              <span className="text-[10px] opacity-70" aria-hidden="true">{openId === s.id ? '▴' : '▾'}</span>
            </button>
          )
        })}
      </div>
      {open && (
        <div className="mt-2 border-t border-indigo-100 pt-2 text-sm">
          <p className="leading-snug text-stone-800">{open.explanation}</p>
          <p className="mt-1 text-xs text-stone-500">Based on: {open.basis}</p>
          <p className="mt-1 text-xs text-stone-500">A signal describes the source. It does not say the post is false.</p>
          {open.appealable &&
            (appealed[open.id] ? (
              <p className="mt-2 text-xs font-medium text-emerald-700">Appeal noted. In this demo nothing is sent.</p>
            ) : (
              <button
                type="button"
                onClick={() => setAppealed({ ...appealed, [open.id]: true })}
                className="mt-2 rounded-md border border-indigo-300 bg-white px-2.5 py-1 text-xs font-semibold text-indigo-800 hover:bg-indigo-50"
              >
                Think this is wrong? Appeal this signal
              </button>
            ))}
        </div>
      )}
    </div>
  )
}
