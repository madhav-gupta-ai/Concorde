import { useState } from 'react'
import { useConcorde } from './store'

const num = (v) => v.toFixed(2).replace('-', '−')
const pct = (v) => `${Math.round(v * 100)}%`

function Gauge({ min, max, value, okFrom, okTo, ok }) {
  const pos = (v) => `${Math.min(100, Math.max(0, ((v - min) / (max - min)) * 100))}%`
  return (
    <div className="relative mt-1.5 h-2.5 rounded-full bg-stone-200" aria-hidden="true">
      <span
        className="absolute inset-y-0 rounded-full bg-emerald-200"
        style={{ left: pos(okFrom), right: `calc(100% - ${pos(okTo)})` }}
      />
      <span
        className={`absolute -top-1 h-[1.125rem] w-1.5 -translate-x-1/2 rounded-sm ring-2 ring-white ${ok ? 'bg-emerald-700' : 'bg-red-600'}`}
        style={{ left: pos(value) }}
      />
    </div>
  )
}

function Verdict({ ok }) {
  return (
    <span className={`shrink-0 rounded-full px-1.5 py-0.5 text-[11px] font-bold ${ok ? 'bg-emerald-100 text-emerald-800' : 'bg-red-100 text-red-800'}`}>
      {ok ? '✓ passes' : '✗ fails'}
    </span>
  )
}

// The "why is this note shown / not shown" view: the two camps' ratings, the two public numbers
// and the thresholds, in plain words.
export function WhyNote({ note, meta }) {
  const { i_n_min, f_n_abs_max } = meta.thresholds
  const campLabel = Object.fromEntries(meta.camps.map((c) => [c.id, c.label]))
  const scoreOk = note.i_n >= i_n_min
  const sideOk = Math.abs(note.f_n) < f_n_abs_max

  return (
    <div className="mt-2 rounded-lg border border-indigo-200 bg-white p-3 text-stone-800" data-concorde-why>
      <p className="text-sm font-semibold text-indigo-950">{note.reason}</p>

      <p className="mt-3 text-[11px] font-bold uppercase tracking-wide text-indigo-700">1 · Who found it helpful</p>
      <div className="mt-1.5 space-y-1.5">
        {note.camp_helpful_share.map((c) => (
          <div key={c.camp}>
            <div className="flex items-baseline justify-between text-xs">
              <span className="font-medium">{campLabel[c.camp] ?? c.camp}</span>
              <span className="tabular-nums text-stone-600">
                <b className="text-stone-900">{pct(c.share)}</b> of {c.ratings} raters
              </span>
            </div>
            <div className="mt-0.5 h-2 overflow-hidden rounded-full bg-stone-200">
              <div className={`h-full rounded-full ${c.share >= 0.5 ? 'bg-indigo-600' : 'bg-stone-400'}`} style={{ width: pct(c.share) }} />
            </div>
          </div>
        ))}
      </div>
      <p className="mt-1.5 text-[11px] leading-snug text-stone-500">
        The camps are groups of users who usually disagree. These totals exist because the demo's raters are
        simulated; nobody holds a list of who is in which camp.
      </p>

      <p className="mt-3 text-[11px] font-bold uppercase tracking-wide text-indigo-700">2 · The two public numbers</p>
      <div className="mt-1.5 space-y-3 text-xs">
        <div>
          <div className="flex items-center justify-between gap-2">
            <span>
              <b>Note score</b> <span className="tabular-nums">{num(note.i_n)}</span>
              <span className="text-stone-500"> · needs at least {num(i_n_min)}</span>
            </span>
            <Verdict ok={scoreOk} />
          </div>
          <Gauge min={-0.4} max={0.8} value={note.i_n} okFrom={i_n_min} okTo={0.8} ok={scoreOk} />
          <p className="mt-1 leading-snug text-stone-500">
            How helpful raters found it once their viewpoint is taken out (<code>i_n</code>).
          </p>
        </div>
        <div>
          <div className="flex items-center justify-between gap-2">
            <span>
              <b>Note side</b> <span className="tabular-nums">{num(note.f_n)}</span>
              <span className="text-stone-500"> · must stay between {num(-f_n_abs_max)} and +{num(f_n_abs_max)}</span>
            </span>
            <Verdict ok={sideOk} />
          </div>
          <Gauge min={-1} max={1} value={note.f_n} okFrom={-f_n_abs_max} okTo={f_n_abs_max} ok={sideOk} />
          <p className="mt-1 leading-snug text-stone-500">
            How much the note belongs to one side (<code>f_n</code>). Near zero means no camp owns it.
          </p>
        </div>
      </div>

      <p className={`mt-3 rounded-md px-2.5 py-1.5 text-xs font-medium ${note.shown ? 'bg-emerald-50 text-emerald-900' : 'bg-stone-100 text-stone-700'}`}>
        {note.shown
          ? 'Both checks pass, so the note is shown.'
          : 'A note is shown only when both checks pass, so this one stays hidden for now.'}
      </p>
      <p className="mt-1.5 text-[11px] leading-snug text-stone-500">
        The rule and both numbers are public. Who rated what, and where each rater stands, are not.
        {note.scores_source === 'mock' && ' These scores are placeholders until the bridging model is connected.'}
      </p>
    </div>
  )
}

function Rating({ note }) {
  const { ratings, rate } = useConcorde()
  const mine = ratings[note.id]
  const btn = (value, label) => (
    <button
      type="button"
      onClick={() => rate(note.id, mine === value ? undefined : value)}
      aria-pressed={mine === value}
      data-concorde-rate={value}
      className={`rounded-full border px-2.5 py-1 text-xs font-semibold ${
        mine === value
          ? 'border-indigo-700 bg-indigo-700 text-white'
          : 'border-indigo-300 bg-white text-indigo-800 hover:bg-indigo-100'
      }`}
    >
      {label}
    </button>
  )
  return (
    <div className="mt-2.5 border-t border-indigo-100 pt-2.5">
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="mr-1 text-xs text-stone-600">Rate this note:</span>
        {btn('helpful', 'Helpful')}
        {btn('not', 'Not helpful')}
      </div>
      {mine && (
        <p className="mt-1.5 text-[11px] leading-snug text-stone-500">
          Your rating is kept in this browser only. In this demo it does not change the scores.
        </p>
      )}
    </div>
  )
}

export default function NoteCard({ note, meta }) {
  const [why, setWhy] = useState(false)

  if (note.mine) {
    return (
      <div className="rounded-lg border border-dashed border-indigo-400 bg-white p-3" data-concorde-note="mine">
        <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide">
          <span className="rounded-full bg-indigo-700 px-2 py-0.5 text-white">Your note</span>
          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-amber-900">Needs more ratings</span>
        </div>
        <p className="mt-2 text-sm leading-snug text-stone-900">{note.text}</p>
        <p className="mt-2 text-[11px] leading-snug text-stone-500">
          Nobody has rated it yet, so it is not shown to others. It is kept in this browser only: in this
          demo it is not sent anywhere and does not change any score.
        </p>
      </div>
    )
  }

  return (
    <div
      className={`rounded-lg border bg-white p-3 ${note.shown ? 'border-indigo-200 shadow-sm' : 'border-stone-200'}`}
      data-concorde-note={note.shown ? 'shown' : 'hidden'}
    >
      <div className="flex items-start justify-between gap-2 text-[11px]">
        {note.shown ? (
          <span className="font-bold uppercase tracking-wide text-emerald-800">
            ✓ Readers who usually disagree both found this helpful
          </span>
        ) : (
          <span className="font-bold uppercase tracking-wide text-stone-500">Not shown · {note.reason}</span>
        )}
        {note.machine_written && <span className="shrink-0 text-stone-400">machine-written</span>}
      </div>
      <p className={`mt-1.5 text-sm leading-snug ${note.shown ? 'text-stone-900' : 'text-stone-600'}`}>{note.text}</p>

      <button
        type="button"
        onClick={() => setWhy(!why)}
        aria-expanded={why}
        data-concorde-why-toggle
        className="mt-2 text-xs font-semibold text-indigo-700 underline decoration-indigo-300 underline-offset-2 hover:decoration-indigo-700"
      >
        {why ? 'Hide explanation' : note.shown ? 'Why is this note shown?' : 'Why is this note not shown?'}
      </button>
      {why && <WhyNote note={note} meta={meta} />}

      <Rating note={note} />
    </div>
  )
}

// Notes that are not published: collapsed to one line, opened they show each note with its reason.
export function HiddenNotes({ notes, meta, open, onToggle }) {
  const [own, setOwn] = useState(false)
  const isOpen = open ?? own
  const toggle = onToggle ?? (() => setOwn(!own))
  if (!notes.length) return null
  const n = notes.length

  return (
    <div data-concorde-hidden>
      <button
        type="button"
        onClick={toggle}
        aria-expanded={isOpen}
        className="flex w-full items-center gap-2 rounded-lg border border-dashed border-indigo-300 bg-white/60 px-3 py-2 text-left text-xs font-medium text-indigo-900 hover:bg-white"
      >
        <span className={`text-indigo-500 transition-transform ${isOpen ? 'rotate-90' : ''}`} aria-hidden="true">▸</span>
        {n} {n === 1 ? 'note has' : 'notes have'} not yet received enough agreeing ratings
      </button>
      {isOpen && (
        <div className="mt-2 space-y-2">
          {notes.map((note) => <NoteCard key={note.id} note={note} meta={meta} />)}
        </div>
      )}
    </div>
  )
}
