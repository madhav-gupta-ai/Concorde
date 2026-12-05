import { scrollToPost } from './brand'
import { useConcorde } from './store'

// Presenter's shortcuts, part of the demo frame and of neither product: they scroll the host feed
// to the posts worth showing.
export default function DemoShortcuts({ view }) {
  const { index } = useConcorde()
  if (!index) return null
  const entries = [...index.entries()]
  const firstShown = entries.find(([, e]) => e.notes.some((n) => n.shown))?.[0]
  // The richest example: a flagged link with the most notes on it.
  const flagged = entries
    .filter(([, e]) => e.link?.signals?.some((s) => s.tone === 'caution'))
    .sort((a, b) => b[1].notes.length - a[1].notes.length)[0]?.[0]
  const offset = view === 'desktop' ? 0.5 : 0

  const item = (label, onClick) => (
    <button type="button" onClick={onClick} className="rounded-full border border-stone-300 bg-white px-2.5 py-0.5 font-medium text-stone-700 hover:bg-stone-50">
      {label}
    </button>
  )

  return (
    <p className="mt-2 flex flex-wrap items-center justify-center gap-1.5 text-xs text-stone-500" data-demo-shortcuts>
      Presenter shortcuts:
      {item('top of feed', () => { document.querySelector('[data-host-scroll]').scrollTop = 0 })}
      {firstShown && item('a post with a note', () => scrollToPost(firstShown, offset))}
      {flagged && item('the campaign post', () => scrollToPost(flagged, offset))}
    </p>
  )
}
