// The Concorde layer's data path. The layer knows a post only by its URL.
//
//   Desktop (extension): loadNoteIndex() downloads the list of noted posts once; matching a post
//   on the page to its notes then happens locally, so no request says which post is being viewed.
//   Phone (share): lookupNotes(url) asks about the one URL the user explicitly shared.
//
// Without a backend both fall back to the fixtures in contracts/fixtures.
import { apiGet } from '../backend'

const feedFixture = () => import('../../../contracts/fixtures/feed.example.json').then((m) => m.default)

// There is no dedicated "noted posts" endpoint yet, so the list is cut out of /api/feed here:
// only url, link and notes are kept, and posts with nothing on them are dropped.
export async function loadNoteIndex() {
  const live = await apiGet('/api/feed')
  const feed = live ?? (await feedFixture())
  const index = new Map()
  for (const p of feed.posts) {
    if (p.notes.length || p.link?.signals?.length) index.set(p.url, { link: p.link, notes: p.notes })
  }
  return { index, meta: feed.meta, source: live ? 'api' : 'fixtures' }
}

export async function lookupNotes(url) {
  const live = await apiGet(`/api/notes?url=${encodeURIComponent(url)}`)
  if (live) return { ...live, source: 'api' }

  const example = (await import('../../../contracts/fixtures/notes.example.json')).default
  if (example.url === url) return { ...example, source: 'fixtures' }
  const feed = await feedFixture()
  const post = feed.posts.find((p) => p.url === url)
  return { meta: feed.meta, url, link: post?.link ?? null, notes: post?.notes ?? [], source: 'fixtures' }
}

export async function loadAlerts() {
  const live = await apiGet('/api/alerts')
  if (live) return live.alerts
  return (await import('../../../contracts/fixtures/alerts.example.json')).default.alerts
}
