import { ConcordeMark } from './brand'
import LinkSignals from './LinkSignals'
import NoteCard, { HiddenNotes } from './NoteCard'
import { useConcorde } from './store'

// Desktop: what the extension puts under a post. It receives the post URL and nothing else, and
// matches it against the list it already downloaded. Nothing is requested per post.
export default function PostLayer({ url }) {
  const { enabled, index, meta, myNotes } = useConcorde()
  if (!enabled || !index || !meta) return null

  const entry = index.get(url)
  const mine = myNotes[url] ?? []
  const shown = entry?.notes.filter((n) => n.shown) ?? []
  const hidden = [...(entry?.notes.filter((n) => !n.shown) ?? []), ...mine]
  const hasSignals = (entry?.link?.signals?.length ?? 0) > 0
  if (!shown.length && !hidden.length && !hasSignals) return null

  return (
    <section
      className="animate-layer-in overflow-hidden rounded-xl border-2 border-indigo-600 bg-indigo-50 shadow-[0_6px_20px_-6px_rgba(67,56,202,0.55)]"
      data-concorde-slot
      aria-label="Concorde notes"
    >
      <header className="flex items-center gap-2 bg-indigo-700 px-3 py-1.5 text-white">
        <ConcordeMark size={18} />
        <span className="text-sm font-extrabold tracking-tight">Concorde</span>
        <span className="ml-auto text-[11px] text-indigo-100">added by your extension, not by Pictora</span>
      </header>
      <div className="space-y-2 p-2.5">
        <LinkSignals link={entry?.link} />
        {shown.map((n) => <NoteCard key={n.id} note={n} meta={meta} />)}
        <HiddenNotes notes={hidden} meta={meta} />
      </div>
    </section>
  )
}
