// The one request the extension makes: it downloads the whole list of noted posts from the Concorde
// server (GET /v1/noted-posts) and keeps it in the browser's storage. The request is the same for
// everyone and names no post, so the server never learns which post is being read; matching happens
// in the page (src/content.js). No token, no cookie.
//
// The server is the public one on Vercel by default (the popup can switch to a laptop, e.g.
// http://localhost:8100). When it does not answer, the last downloaded list stays; with none, the list
// that ships with the extension is used.
const DEFAULT_SERVER = 'https://concorde-app.vercel.app'
const MIN_GAP = 5000 // ms between two downloads, unless one is asked for by hand
let last = 0

async function refresh(force) {
  if (!force && Date.now() - last < MIN_GAP) return
  last = Date.now()
  const { serverUrl = DEFAULT_SERVER, server } = await chrome.storage.local.get(['serverUrl', 'server'])
  const url = serverUrl.trim().replace(/\/+$/, '')
  if (!url) { // switched off in the popup
    if (server) await chrome.storage.local.set({ server: null })
    await chrome.storage.local.set({ serverStatus: { ok: false, off: true, at: Date.now() } })
    return
  }
  try {
    const res = await fetch(`${url}/v1/noted-posts`, { cache: 'no-store', credentials: 'omit' })
    if (!res.ok) throw new Error(`the server answered ${res.status}`)
    const seen = new Set()
    // One story comes once per post address; its notes are kept on the first one only.
    const posts = (await res.json()).map((e) => {
      const first = !seen.has(e.story_id)
      seen.add(e.story_id)
      return first ? { url: e.url, story_id: e.story_id, notes: e.notes ?? [] } : { url: e.url, story_id: e.story_id }
    })
    // Written only when something changed, so open panels are not redrawn for nothing.
    if (server?.url !== url || JSON.stringify(server.posts) !== JSON.stringify(posts)) {
      await chrome.storage.local.set({ server: { url, posts } })
    }
    await chrome.storage.local.set({ serverStatus: { ok: true, url, at: Date.now(), stories: seen.size, addresses: posts.length } })
  } catch (err) {
    const kept = server?.url === url
    if (server && !kept) await chrome.storage.local.set({ server: null }) // a list from another server is not shown
    await chrome.storage.local.set({ serverStatus: { ok: false, url, at: Date.now(), error: String(err?.message ?? err), kept } })
  }
}

chrome.runtime.onInstalled.addListener(() => refresh(true))
chrome.runtime.onStartup.addListener(() => refresh(true))
chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (msg?.concorde !== 'refresh') return
  refresh(Boolean(msg.force)).then(() => reply({ done: true }))
  return true // the answer comes later
})
chrome.storage.onChanged.addListener((changes) => {
  if (changes.serverUrl) refresh(true)
})
