// The popup: the on/off switch, where the notes come from, and the demo setup that ties a real post to a noted one.
const DEFAULT_SERVER = 'https://concorde-app.vercel.app' // as in background.js
let posts = globalThis.CONCORDE_NOTED_POSTS.posts
let fileBindings = globalThis.CONCORDE_BINDINGS ?? {} // bindings.js, plus the post addresses in the server's list
const SHIPPED_BINDINGS = { ...(globalThis.CONCORDE_BINDINGS ?? {}) }
const $ = (id) => document.getElementById(id)
const el = (tag, text, props = {}) => Object.assign(document.createElement(tag), { textContent: text }, props)

async function draw() {
  const { enabled, bindings, server, serverStatus, serverUrl } =
    await chrome.storage.local.get({ enabled: true, bindings: {}, server: null, serverStatus: null, serverUrl: DEFAULT_SERVER })
  $('enabled').checked = enabled
  globalThis.concordeUseServer(server?.posts ?? null)
  posts = globalThis.CONCORDE_NOTED_POSTS.posts
  fileBindings = globalThis.CONCORDE_BINDINGS
  if (document.activeElement !== $('server')) $('server').value = serverUrl
  const at = serverStatus?.at ? new Date(serverStatus.at).toLocaleTimeString('en-GB') : ''
  $('server-status').textContent = !serverStatus
    ? 'Not downloaded yet.'
    : serverStatus.off
      ? 'No server: the list that ships with the extension is used.'
      : serverStatus.ok
        ? `${serverStatus.stories} noted stories under ${serverStatus.addresses} post addresses, downloaded at ${at}.`
        : `No answer at ${at} (${serverStatus.error}). ${serverStatus.kept ? 'The last downloaded list is still used.' : 'The list that ships with the extension is used.'}`

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true })
  // On a post's own page: that post. In a feed: the post in view, as the content script sees it.
  let key = globalThis.concordePostKey(tab?.url ?? '')
  if (!key && tab?.id != null) {
    const keys = (await chrome.tabs.sendMessage(tab.id, { concorde: 'in-view' }).catch(() => null))?.keys ?? []
    key = keys.find((k) => bindings[k] ?? fileBindings[k]) ?? keys[0] ?? null
  }
  const here = $('here')
  here.replaceChildren()
  if (!key) {
    here.append(el('p', "Open a post's own page on Instagram or Facebook, or scroll a post into view in a Facebook feed, to bind it.", { className: 'dim' }))
  } else {
    const current = bindings[key] ?? fileBindings[key] ?? ''
    const select = el('select')
    select.append(el('option', '— no notes —', { value: '' }))
    for (const p of posts) {
      const first = p.notes[0]?.text ?? p.link?.signals?.[0]?.label ?? ''
      select.append(el('option', `${p.id} · ${p.notes.length} notes · ${first.slice(0, 50)}`, { value: p.id }))
    }
    select.value = current
    select.onchange = async () => {
      const next = { ...bindings }
      if (select.value) next[key] = select.value
      else delete next[key]
      await chrome.storage.local.set({ bindings: next })
      draw()
    }
    here.append(el('code', key), select)
  }

  const all = { ...fileBindings, ...bindings }
  $('list').replaceChildren(
    ...Object.entries(all).map(([k, id]) => {
      const li = el('li', '')
      li.append(el('code', `'${k}': '${id}'`), el('span', k in bindings ? 'popup' : k in SHIPPED_BINDINGS ? 'bindings.js' : 'server', { className: 'dim' }))
      return li
    }),
  )
  if (!Object.keys(all).length) $('list').append(el('li', 'None yet.', { className: 'dim' }))
}

$('enabled').onchange = (e) => chrome.storage.local.set({ enabled: e.target.checked })
$('reset').onclick = () => chrome.storage.local.set({ ratings: {}, myNotes: {} })
$('server-form').onsubmit = async (e) => {
  e.preventDefault()
  $('server-status').textContent = 'Downloading…'
  const { serverUrl = DEFAULT_SERVER } = await chrome.storage.local.get('serverUrl')
  const next = $('server').value.trim()
  // A new address starts a download by itself (background.js watches it); the same one is asked for by hand.
  if (next !== serverUrl) await chrome.storage.local.set({ serverUrl: next })
  else await chrome.runtime.sendMessage({ concorde: 'refresh', force: true }).catch(() => {})
}
chrome.storage.onChanged.addListener((changes) => {
  if (changes.server || changes.serverStatus) draw()
})
draw()
