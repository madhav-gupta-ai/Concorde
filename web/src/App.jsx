import { useEffect, useState } from 'react'
import { loadFeed } from './api'
import Pictora from './host/Pictora'
import { DesktopIcon, PhoneIcon } from './host/icons'
import { ConcordeProvider } from './concorde/store'
import { ConcordeMark } from './concorde/brand'
import PostLayer from './concorde/PostLayer'
import ExtensionControl from './concorde/ExtensionControl'
import ShareSheet from './concorde/ShareSheet'
import AlertPanel from './concorde/AlertPanel'
import DemoShortcuts from './concorde/DemoShortcuts'
import PrivacyView from './concorde/PrivacyView'
import Figure from './concorde/Figure'

// The demo frame. It holds two separate things side by side:
//   host/      Pictora, the invented host platform. It knows nothing about notes.
//   concorde/  the Concorde layer. It knows a post only by its URL.
// They meet in three places, all below: renderBelowPost(url), onShareToConcorde(url), overlay.

const TABS = [
  ['feed', 'Layer demo'],
  ['privacy', 'Privacy'],
  ['figure', 'Cost of privacy'],
]

const VIEWS = [
  ['desktop', 'Desktop', DesktopIcon],
  ['phone', 'Phone', PhoneIcon],
]

export default function App() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [tab, setTab] = useState('feed')
  const [view, setView] = useState('desktop')
  const [sharedUrl, setSharedUrl] = useState(null) // URL the phone shared to Concorde

  useEffect(() => {
    loadFeed().then(setData).catch((e) => setError(String(e)))
  }, [])

  if (error) return <p className="p-8 text-red-700">Could not load the feed: {error}</p>
  if (!data) return <p className="p-8 text-stone-500">Loading…</p>

  const { feed, source } = data

  return (
    <ConcordeProvider>
      <div className={`mx-auto px-4 pb-16 ${tab === 'feed' ? 'max-w-6xl' : 'max-w-2xl'}`}>
        <header className="sticky top-0 z-40 -mx-4 mb-4 border-b border-stone-200 bg-stone-100/90 px-4 pt-4 backdrop-blur">
          <div className="flex items-center justify-between gap-3">
            <h1 className="flex items-center gap-2 text-2xl font-extrabold tracking-tight text-indigo-800">
              <ConcordeMark size={28} /> Concorde
              <span className="hidden text-sm font-medium tracking-normal text-stone-500 sm:inline">
                community notes as a layer over existing platforms
              </span>
            </h1>
            <span className="rounded-full bg-stone-200 px-2.5 py-0.5 text-xs text-stone-600">
              {source === 'api' ? 'live from backend' : 'fixture data, backend not connected'}
            </span>
          </div>
          <div className="mt-3 flex flex-wrap items-end justify-between gap-x-4">
            <nav className="flex gap-1">
              {TABS.map(([id, label]) => (
                <button
                  key={id}
                  onClick={() => { setTab(id); setSharedUrl(null) }}
                  className={`rounded-t-lg border-b-2 px-3 py-2 text-sm font-medium ${
                    tab === id ? 'border-indigo-700 text-indigo-800' : 'border-transparent text-stone-500 hover:text-stone-800'
                  }`}
                >
                  {label}
                </button>
              ))}
            </nav>
            {tab === 'feed' && (
              <div className="mb-1.5 flex rounded-lg bg-stone-300/70 p-1" role="group" aria-label="View">
                {VIEWS.map(([id, label, ViewIcon]) => (
                  <button
                    key={id}
                    onClick={() => { setView(id); setSharedUrl(null) }}
                    aria-pressed={view === id}
                    className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-semibold ${
                      view === id ? 'bg-white text-indigo-800 shadow' : 'text-stone-600 hover:text-stone-900'
                    }`}
                  >
                    <ViewIcon size={18} /> {label}
                  </button>
                ))}
              </div>
            )}
          </div>
        </header>

        <p className="mb-3 rounded-lg border border-stone-200 bg-white px-3 py-2 text-xs text-stone-600">
          Demo with simulated users. Every person, party and outlet is fictional, and all posts and seeded
          notes were written by a language model. Pictora is an invented host platform.
        </p>

        {tab === 'feed' && (
          <>
            <div className="mb-3 flex flex-wrap gap-x-6 gap-y-1 text-xs text-stone-700" data-demo-legend>
              <span className="flex items-center gap-2">
                <span className="h-3.5 w-3.5 rounded border border-neutral-400 bg-white" aria-hidden="true" />
                <span><b>Pictora</b> · the host platform. It knows nothing about notes.</span>
              </span>
              <span className="flex items-center gap-2">
                <span className="h-3.5 w-3.5 rounded bg-indigo-700" aria-hidden="true" />
                <span><b>Concorde</b> · the layer. Everything in indigo is added by Concorde, from the post's URL alone.</span>
              </span>
            </div>

            <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_20rem]">
              <div className="min-w-0">
                <Pictora
                  posts={feed.posts}
                  now={feed.meta.demo_now}
                  view={view}
                  /* The three connection points. Each hands Concorde a post URL and nothing else. */
                  browserToolbar={<ExtensionControl />}
                  renderBelowPost={(url) => <PostLayer url={url} />}
                  onShareToConcorde={setSharedUrl}
                  overlay={sharedUrl && <ShareSheet key={sharedUrl} url={sharedUrl} onClose={() => setSharedUrl(null)} />}
                />
                <p className="mt-3 text-center text-xs text-stone-600">
                  {view === 'desktop'
                    ? 'Desktop: switch the Concorde extension on in the browser toolbar, top right.'
                    : 'Phone: tap the share icon under a post, then choose Concorde.'}
                </p>
                <DemoShortcuts view={view} />
              </div>
              <aside className="order-first lg:sticky lg:top-32 lg:order-none">
                <AlertPanel />
              </aside>
            </div>
          </>
        )}

        {tab === 'privacy' && <PrivacyView />}

        {tab === 'figure' && <Figure />}
      </div>
    </ConcordeProvider>
  )
}
