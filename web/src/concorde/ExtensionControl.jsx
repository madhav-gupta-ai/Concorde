import { useState } from 'react'
import { ConcordeMark, Switch, scrollToPost } from './brand'
import { useConcorde } from './store'

// The extension's icon in the browser toolbar, with its on/off switch and its popup.
// It is simulated inside this page: there is no real browser extension.
export default function ExtensionControl() {
  const { enabled, setEnabled, index } = useConcorde()
  const [open, setOpen] = useState(false)
  const count = index?.size ?? 0

  // Like a content script: find the posts on the page by URL and go to the next one the list knows.
  const nextNoted = () => {
    const scroller = document.querySelector('[data-host-scroll]')
    if (!scroller || !index) return
    const edge = scroller.getBoundingClientRect().top
    const noted = [...scroller.querySelectorAll('article[data-post-url]')].filter((a) => index.has(a.dataset.postUrl))
    const next = noted.find((a) => a.getBoundingClientRect().top - edge > 8) ?? noted[0]
    if (next) scrollToPost(next.dataset.postUrl, 0.5)
  }

  return (
    <div className="relative flex items-center gap-2" data-concorde-extension>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        aria-label="Concorde extension"
        className={`flex items-center gap-1.5 rounded-md px-1.5 py-1 text-xs font-semibold ${
          enabled ? 'bg-indigo-100 text-indigo-900' : 'text-neutral-600 hover:bg-neutral-300'
        }`}
      >
        <ConcordeMark size={20} muted={!enabled} />
        <span className="hidden sm:inline">Concorde</span>
        {enabled && count > 0 && (
          <span className="rounded-full bg-indigo-700 px-1.5 text-[10px] font-bold leading-4 text-white">{count}</span>
        )}
      </button>
      <Switch checked={enabled} onChange={setEnabled} label="Concorde extension on or off" />
      <span className={`w-6 text-[11px] font-bold ${enabled ? 'text-indigo-800' : 'text-neutral-500'}`}>{enabled ? 'ON' : 'OFF'}</span>

      {open && (
        <div
          className="absolute right-0 top-full z-30 mt-2 w-72 animate-fade-in rounded-xl border border-indigo-200 bg-white p-3 text-left shadow-xl"
          role="dialog"
          aria-label="Concorde extension"
        >
          <div className="flex items-center gap-2">
            <ConcordeMark size={22} />
            <span className="text-sm font-extrabold tracking-tight text-indigo-900">Concorde</span>
            <button type="button" onClick={() => setOpen(false)} className="ml-auto text-xs text-stone-500 hover:text-stone-800">
              Close
            </button>
          </div>
          <p className="mt-2 text-xs leading-snug text-stone-700">
            {enabled
              ? `On. Community notes appear under the posts of this page. ${count} of its posts are in the list.`
              : 'Off. Pictora is shown untouched.'}
          </p>
          {enabled && (
            <button
              type="button"
              onClick={nextNoted}
              className="mt-2 w-full rounded-md bg-indigo-700 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-800"
            >
              Go to the next noted post ↓
            </button>
          )}
          <p className="mt-2.5 border-t border-indigo-100 pt-2 text-[11px] leading-snug text-stone-600">
            <b className="text-indigo-900">Privacy:</b> the list of noted posts is downloaded in one go and the
            matching happens on your machine. No request says which post you are looking at.
          </p>
          <p className="mt-1.5 text-[11px] leading-snug text-stone-400">
            Simulated inside this page. It is not a real browser extension.
          </p>
        </div>
      )}
    </div>
  )
}
