import { useEffect, useRef, useState } from 'react'
import { ConcordeMark } from './brand'
import { lookupNotes } from './data'
import LinkSignals from './LinkSignals'
import NoteCard, { HiddenNotes } from './NoteCard'
import { useConcorde } from './store'

const MIN = 20
const MAX = 400

function WriteNote({ onSubmit, onCancel }) {
  const [text, setText] = useState('')
  const ok = text.trim().length >= MIN
  return (
    <form
      onSubmit={(e) => { e.preventDefault(); if (ok) onSubmit(text.trim()) }}
      data-concorde-write
    >
      <label className="text-xs font-bold uppercase tracking-wide text-indigo-800" htmlFor="concorde-note-text">
        Write a note
      </label>
      <textarea
        id="concorde-note-text"
        autoFocus
        rows={4}
        maxLength={MAX}
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Add the context a reader is missing, and say where it can be checked."
        className="mt-1 w-full resize-none rounded-lg border border-indigo-300 bg-white p-2.5 text-sm text-stone-900 outline-none placeholder:text-stone-400 focus:border-indigo-600 focus:ring-2 focus:ring-indigo-200"
      />
      <p className="mt-1 text-[11px] leading-snug text-stone-500">
        A note is shown to others only once people who usually disagree both rate it helpful. In this
        demo your note stays in this browser.
      </p>
      <div className="mt-2 flex items-center gap-2">
        <button
          type="submit"
          disabled={!ok}
          className="rounded-lg bg-indigo-700 px-4 py-2 text-sm font-semibold text-white enabled:hover:bg-indigo-800 disabled:opacity-40"
        >
          Add note
        </button>
        <button type="button" onClick={onCancel} className="rounded-lg px-3 py-2 text-sm font-medium text-indigo-800 hover:bg-indigo-100">
          Cancel
        </button>
        <span className="ml-auto text-[11px] tabular-nums text-stone-400">
          {text.trim().length < MIN ? `at least ${MIN} characters` : `${text.length}/${MAX}`}
        </span>
      </div>
    </form>
  )
}

// Phone: the sheet Concorde opens after share -> Concorde. It receives the shared URL and nothing
// else, and asks about that one URL.
export default function ShareSheet({ url, onClose }) {
  const { myNotes, addNote } = useConcorde()
  const [result, setResult] = useState(null)
  const [failed, setFailed] = useState(false)
  const [writing, setWriting] = useState(false)
  const [hiddenOpen, setHiddenOpen] = useState(false)
  const bodyRef = useRef(null)

  useEffect(() => {
    let live = true
    setResult(null)
    setFailed(false)
    lookupNotes(url).then((r) => live && setResult(r)).catch(() => live && setFailed(true))
    return () => { live = false }
  }, [url])

  const mine = myNotes[url] ?? []
  const shown = result?.notes.filter((n) => n.shown) ?? []
  const hidden = [...(result?.notes.filter((n) => !n.shown) ?? []), ...mine]
  const empty = result && shown.length === 0 && hidden.length === 0

  const submit = (text) => {
    addNote(url, text)
    setWriting(false)
    setHiddenOpen(true)
    requestAnimationFrame(() => bodyRef.current?.scrollTo({ top: bodyRef.current.scrollHeight }))
  }

  return (
    <div className="absolute inset-0 z-30 flex flex-col justify-end" role="dialog" aria-label="Concorde" data-concorde-sheet>
      <button type="button" aria-label="Close Concorde" onClick={onClose} className="absolute inset-0 animate-fade-in bg-indigo-950/50" />
      <div className="relative flex max-h-[90%] min-h-[55%] animate-sheet-up flex-col overflow-hidden rounded-t-3xl bg-indigo-50 shadow-2xl">
        <header className="shrink-0 bg-indigo-700 px-4 pb-3 pt-2 text-white">
          <div className="mx-auto mb-2 h-1 w-10 rounded-full bg-indigo-300" />
          <div className="flex items-center gap-2">
            <span className="rounded-[28%] ring-2 ring-white/70"><ConcordeMark size={24} /></span>
            <h2 className="text-lg font-extrabold tracking-tight">Concorde</h2>
            <button type="button" onClick={onClose} className="ml-auto rounded-full bg-white/15 px-3 py-1 text-xs font-semibold hover:bg-white/25">
              Close
            </button>
          </div>
          <p className="mt-2 truncate rounded-md bg-indigo-900/60 px-2 py-1 font-mono text-[11px] text-indigo-100" data-concorde-url>
            {url.replace(/^https?:\/\//, '')}
          </p>
          <p className="mt-1 text-[11px] leading-snug text-indigo-100">
            You shared this link. It is all Concorde knows about the post.
          </p>
        </header>

        <div ref={bodyRef} className="flex-1 space-y-2 overflow-y-auto p-3">
          {failed && <p className="py-8 text-center text-sm text-red-700">Could not look up this link.</p>}
          {!result && !failed && <p className="py-8 text-center text-sm text-indigo-800">Looking up notes on this link…</p>}
          {result && (
            <>
              <LinkSignals link={result.link} />
              {shown.map((n) => <NoteCard key={n.id} note={n} meta={result.meta} />)}
              <HiddenNotes notes={hidden} meta={result.meta} open={hiddenOpen} onToggle={() => setHiddenOpen(!hiddenOpen)} />
              {empty && (
                <div className="rounded-lg border border-dashed border-indigo-300 bg-white/70 px-4 py-8 text-center" data-concorde-empty>
                  <p className="text-sm font-semibold text-indigo-950">No notes on this post yet.</p>
                  <p className="mt-0.5 text-sm text-stone-600">Write the first one.</p>
                </div>
              )}
              <p className="pt-1 text-center text-[11px] text-stone-400">
                One lookup for this link · {result.source === 'api' ? 'live from backend' : 'fixture data'} · seeded
                notes are machine-written
              </p>
            </>
          )}
        </div>

        {result && (
          <footer className="shrink-0 border-t border-indigo-200 bg-white px-3 py-3">
            {writing ? (
              <WriteNote onSubmit={submit} onCancel={() => setWriting(false)} />
            ) : (
              <button
                type="button"
                onClick={() => setWriting(true)}
                data-concorde-write-open
                className="w-full rounded-xl bg-indigo-700 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800"
              >
                {empty ? 'Write the first note' : 'Write a note'}
              </button>
            )}
          </footer>
        )}
      </div>
    </div>
  )
}
