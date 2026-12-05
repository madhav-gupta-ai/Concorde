// Concorde content script: puts the notes under the posts of the host page.
//
// It knows a post only by its address. Matching happens here, against a list of noted posts, so no
// request ever says which post is being read. The list is the one the Concorde server publishes,
// downloaded in one go by src/background.js; when there is none, the list that ships with the
// extension (data/noted-posts.js) is used. src/server.js puts the two together.
//
// Demo only: the notes come from the simulated world, and a real post is tied to a seeded one by a
// binding (bindings.js, the popup, or the post's address in the server's list). Ratings and written
// notes stay in this browser's storage.
(() => {
  const NOTED = globalThis.CONCORDE_NOTED_POSTS
  const postKey = globalThis.concordePostKey
  if (!NOTED || !postKey || globalThis.__concordeLoaded) return
  globalThis.__concordeLoaded = true

  const meta = NOTED.meta
  let byId = new Map()
  let allNotes = [] // every note of the list, for the writers' pages
  function reindex() {
    byId = new Map(NOTED.posts.map((p) => [p.id, p]))
    allNotes = NOTED.posts.flatMap((p) => p.notes)
  }
  reindex()
  // The server's list, as kept in storage by src/background.js; null goes back to the shipped list.
  function useServer(server) {
    globalThis.concordeUseServer?.(server?.posts ?? null)
    reindex()
  }
  const state = { enabled: true, bindings: {}, ratings: {}, myNotes: {} }
  const ui = new Map() // per post key: what is open in its panel
  let dockMin = false // the docked panel is minimised; kept while it moves from post to post
  const uiOf = (key) => {
    if (!ui.has(key)) ui.set(key, { full: new Set(), more: false, draft: '', files: [], error: '', info: false, writer: null })
    return ui.get(key)
  }
  // Where the docked panel sits (distance from the right and bottom edges) and its size. It is moved
  // by its header, or by the icon when minimised, and resized by any edge or corner of its frame. Kept in the
  // browser's storage, so it is in the same place on the next page.
  let dock = { right: 16, bottom: 16, width: 384, height: null }
  let dragged = false // a drag has just ended: the click that follows it is not a click
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))
  function place(el) {
    dock.right = clamp(dock.right, 0, Math.max(0, innerWidth - 48))
    dock.bottom = clamp(dock.bottom, 0, Math.max(0, innerHeight - 48))
    dock.width = clamp(dock.width, 280, 720)
    el.style.right = `${dock.right}px`
    el.style.bottom = `${dock.bottom}px`
    el.style.width = dockMin ? '' : `${dock.width}px`
    // The notes area never grows past the top of the window.
    el.style.setProperty('--avail', `${Math.max(120, innerHeight - dock.bottom - 52)}px`)
    if (dock.height) el.style.setProperty('--h', `${dock.height}px`)
    else el.style.removeProperty('--h')
    el.toggleAttribute('data-sized', Boolean(dock.height))
  }
  function drag(e, mode) {
    if (e.button !== 0 || (mode === 'move' && e.target.closest?.('header button'))) return
    const el = e.currentTarget.getRootNode().host
    if (!('concordeDock' in el.dataset)) return
    e.preventDefault() // no text selection while dragging
    const from = { x: e.clientX, y: e.clientY, ...dock, height: dock.height ?? el.shadowRoot.querySelector('.body')?.clientHeight ?? 300 }
    let moved = false
    const move = (ev) => {
      const dx = ev.clientX - from.x
      const dy = ev.clientY - from.y
      if (!moved && Math.hypot(dx, dy) < 4) return
      moved = true
      if (mode === 'move') {
        dock.right = from.right - dx
        dock.bottom = from.bottom - dy
      } else {
        // An edge or a corner of the frame: mode names the sides being pulled (n, s, e, w).
        const width = clamp(from.width + (mode.includes('w') ? -dx : mode.includes('e') ? dx : 0), 280, 720)
        const height = clamp(from.height + (mode.includes('n') ? -dy : mode.includes('s') ? dy : 0), 120, innerHeight)
        dock.width = width
        if (mode.includes('e')) dock.right = from.right - (width - from.width)
        if (mode.includes('n') || mode.includes('s')) dock.height = height
        if (mode.includes('s')) dock.bottom = from.bottom - (height - from.height)
      }
      place(el)
    }
    const up = () => {
      removeEventListener('pointermove', move, true)
      removeEventListener('pointerup', up, true)
      removeEventListener('pointercancel', up, true)
      if (!moved) return
      dragged = true
      setTimeout(() => { dragged = false })
      chrome.storage.local.set({ dock })
    }
    addEventListener('pointermove', move, true)
    addEventListener('pointerup', up, true)
    addEventListener('pointercancel', up, true)
  }

  const bindings = () => ({ ...(globalThis.CONCORDE_BINDINGS ?? {}), ...state.bindings })
  const pageUrl = () => globalThis.CONCORDE_PAGE_URL ?? location.href // the override is for test/mock.html
  const save = (patch) => {
    Object.assign(state, patch)
    chrome.storage.local.set(patch)
    renderAll()
  }

  // ---------- small DOM helper ----------
  function h(tag, props, ...kids) {
    const el = document.createElement(tag)
    for (const [k, v] of Object.entries(props ?? {})) {
      if (v == null || v === false) continue
      if (k.startsWith('on')) el.addEventListener(k.slice(2), v)
      else if (k === 'style') el.style.cssText = v // through the CSSOM, so the host page's CSP does not block it
      else el.setAttribute(k, v === true ? '' : v)
    }
    el.append(...kids.flat(2).filter((k) => k != null && k !== false))
    return el
  }
  const num = (v) => v.toFixed(2).replace('-', '−')
  const pct = (v) => `${Math.round(v * 100)}%`

  // ---------- the panel ----------
  // The Concorde symbol (brand/concorde-symbol-on-light.svg), built node by node: no innerHTML on the host page.
  function symbol(cls = 'mark') {
    const NS = 'http://www.w3.org/2000/svg'
    const svg = document.createElementNS(NS, 'svg')
    svg.setAttribute('viewBox', '-10 5 120 90')
    svg.setAttribute('class', cls)
    svg.setAttribute('aria-hidden', 'true')
    for (const [d, stroke, width] of [
      ['M34.38 38.53 A20 20 0 1 0 34.38 61.47', '#ff3b2f', 11],
      ['M65.62 38.53 A20 20 0 1 1 65.62 61.47', '#0c0b14', 11],
      ['M50 12 L50 88', '#9a97ae', 5],
    ]) {
      const path = document.createElementNS(NS, 'path')
      path.setAttribute('d', d)
      path.setAttribute('fill', 'none')
      path.setAttribute('stroke', stroke)
      path.setAttribute('stroke-width', width)
      svg.append(path)
    }
    return svg
  }

  // The wordmark (brand/concorde-wordmark-on-light.svg): outlined letters, so no font is needed and the
  // name looks the same everywhere. Coordinates are rounded to one decimal.
  const WORDMARK = 'M29.1 76.8Q22.2 76.8 16.6 74Q10.9 71.1 7.7 65.6Q4.4 60.1 4.4 52.4V51Q4.4 43.2 7.7 37.8Q10.9 32.3 16.6 29.4Q22.2 26.5 29.1 26.5Q35.9 26.5 40.8 28.9Q45.7 31.3 48.7 35.5Q51.7 39.7 52.7 45L41 47.5Q40.6 44.6 39.3 42.3Q37.9 40 35.5 38.6Q33 37.3 29.4 37.3Q25.7 37.3 22.8 38.9Q19.9 40.5 18.2 43.6Q16.5 46.7 16.5 51.2V52.2Q16.5 56.7 18.2 59.8Q19.9 62.9 22.8 64.5Q25.7 66.1 29.4 66.1Q34.8 66.1 37.7 63.3Q40.5 60.4 41.3 55.8L53 58.6Q51.7 63.7 48.7 67.9Q45.7 72 40.8 74.4Q35.9 76.8 29.1 76.8Z M81.8 76.8Q74.7 76.8 69 74Q63.4 71.1 60.1 65.6Q56.8 60.1 56.8 52.5V50.9Q56.8 43.2 60.1 37.8Q63.4 32.3 69 29.4Q74.7 26.5 81.8 26.5Q88.9 26.5 94.6 29.4Q100.2 32.3 103.5 37.8Q106.8 43.2 106.8 50.9V52.5Q106.8 60.1 103.5 65.6Q100.2 71.1 94.6 74Q88.9 76.8 81.8 76.8ZM81.8 66.1Q87.4 66.1 91 62.5Q94.7 58.9 94.7 52.2V51.2Q94.7 44.5 91.1 40.9Q87.5 37.3 81.8 37.3Q76.2 37.3 72.6 40.9Q68.9 44.5 68.9 51.2V52.2Q68.9 58.9 72.6 62.5Q76.2 66.1 81.8 66.1Z M114 75.5V27.9H126V34.1H127.7Q128.8 31.6 132 29.4Q135.2 27.1 141.6 27.1Q147.2 27.1 151.3 29.7Q155.5 32.2 157.8 36.7Q160.1 41.1 160.1 47.1V75.5H148V48Q148 42.7 145.4 40Q142.8 37.3 137.9 37.3Q132.3 37.3 129.2 41Q126.1 44.7 126.1 51.3V75.5Z M191.7 76.8Q184.8 76.8 179.2 74Q173.6 71.1 170.3 65.6Q167 60.1 167 52.4V51Q167 43.2 170.3 37.8Q173.6 32.3 179.2 29.4Q184.8 26.5 191.7 26.5Q198.5 26.5 203.4 28.9Q208.3 31.3 211.3 35.5Q214.4 39.7 215.3 45L203.6 47.5Q203.2 44.6 201.9 42.3Q200.5 40 198.1 38.6Q195.6 37.3 192 37.3Q188.4 37.3 185.4 38.9Q182.5 40.5 180.8 43.6Q179.1 46.7 179.1 51.2V52.2Q179.1 56.7 180.8 59.8Q182.5 62.9 185.4 64.5Q188.4 66.1 192 66.1Q197.5 66.1 200.3 63.3Q203.1 60.4 203.9 55.8L215.6 58.6Q214.4 63.7 211.3 67.9Q208.3 72 203.4 74.4Q198.5 76.8 191.7 76.8Z M244.4 76.8Q237.3 76.8 231.6 74Q226 71.1 222.7 65.6Q219.5 60.1 219.5 52.5V50.9Q219.5 43.2 222.7 37.8Q226 32.3 231.6 29.4Q237.3 26.5 244.4 26.5Q251.5 26.5 257.2 29.4Q262.8 32.3 266.1 37.8Q269.4 43.2 269.4 50.9V52.5Q269.4 60.1 266.1 65.6Q262.8 71.1 257.2 74Q251.5 76.8 244.4 76.8ZM244.4 66.1Q250 66.1 253.6 62.5Q257.3 58.9 257.3 52.2V51.2Q257.3 44.5 253.7 40.9Q250.1 37.3 244.4 37.3Q238.8 37.3 235.2 40.9Q231.6 44.5 231.6 51.2V52.2Q231.6 58.9 235.2 62.5Q238.8 66.1 244.4 66.1Z M276.7 75.5V27.9H288.6V33.3H290.3Q291.4 30.4 293.8 29Q296.3 27.7 299.5 27.7H305.3V38.4H299.3Q294.7 38.4 291.7 40.9Q288.8 43.3 288.8 48.4V75.5Z M330 76.8Q324.4 76.8 319.4 74Q314.5 71.2 311.5 65.7Q308.5 60.2 308.5 52.5V50.9Q308.5 43.1 311.5 37.7Q314.5 32.2 319.4 29.4Q324.3 26.5 330 26.5Q334.4 26.5 337.3 27.5Q340.2 28.6 342 30.1Q343.9 31.6 344.8 33.4H346.6V8.3H358.7V75.5H346.8V69.7H345Q343.4 72.4 340 74.6Q336.6 76.8 330 76.8ZM333.7 66.3Q339.3 66.3 343 62.7Q346.8 59.1 346.8 52.2V51.2Q346.8 44.3 343.1 40.7Q339.4 37.1 333.7 37.1Q328.1 37.1 324.4 40.7Q320.6 44.3 320.6 51.2V52.2Q320.6 59.1 324.4 62.7Q328.1 66.3 333.7 66.3Z M390 76.8Q382.8 76.8 377.4 73.8Q372 70.8 369 65.3Q366 59.8 366 52.3V51.1Q366 43.6 368.9 38.1Q371.9 32.6 377.3 29.6Q382.7 26.5 389.8 26.5Q396.8 26.5 402 29.7Q407.1 32.8 410 38.3Q412.9 43.8 412.9 51.1V55.2H378.2Q378.4 60.1 381.9 63.2Q385.3 66.3 390.3 66.3Q395.4 66.3 397.8 64.1Q400.2 61.9 401.5 59.2L411.4 64.4Q410 66.9 407.5 69.8Q404.9 72.7 400.7 74.8Q396.5 76.8 390 76.8ZM378.3 46.2H400.6Q400.2 42.1 397.3 39.6Q394.4 37.1 389.7 37.1Q384.8 37.1 381.9 39.6Q379 42.1 378.3 46.2Z'
  function wordmark() {
    const NS = 'http://www.w3.org/2000/svg'
    const svg = document.createElementNS(NS, 'svg')
    svg.setAttribute('viewBox', '-6 5 428.9 90')
    svg.setAttribute('class', 'word')
    svg.setAttribute('role', 'img')
    svg.setAttribute('aria-label', 'Concorde')
    const path = document.createElementNS(NS, 'path')
    path.setAttribute('d', WORDMARK)
    path.setAttribute('fill', '#0c0b14')
    svg.append(path)
    return svg
  }

  // A stand-in for a profile picture: the alias's first letter on one of eight hues. The hue is picked
  // from the letters of the alias and says nothing about the writer.
  function avatar(alias) {
    let x = 0
    for (const ch of alias) x = (x * 31 + ch.charCodeAt(0)) >>> 0
    return h('span', { class: `ava t${x % 8}`, 'aria-hidden': 'true' }, alias.slice(0, 1).toUpperCase())
  }

  // Small drawn icons, one stroke weight. Built node by node like the symbol.
  const ICONS = { down: 'M3 6 L8 11 L13 6', up: 'M3 10 L8 5 L13 10', check: 'M3 8.5 L6.5 12 L13 4.5', cross: 'M4 4 L12 12 M12 4 L4 12', bar: 'M3 8 L13 8', info: 'M8 7.25 L8 11.75 M8 4.25 L8 4.3' }
  function icon(name) {
    const NS = 'http://www.w3.org/2000/svg'
    const svg = document.createElementNS(NS, 'svg')
    svg.setAttribute('viewBox', '0 0 16 16')
    svg.setAttribute('class', 'icon')
    svg.setAttribute('aria-hidden', 'true')
    const path = document.createElementNS(NS, 'path')
    path.setAttribute('d', ICONS[name])
    path.setAttribute('fill', 'none')
    path.setAttribute('stroke', 'currentColor')
    path.setAttribute('stroke-width', '1.75')
    path.setAttribute('stroke-linecap', 'round')
    svg.append(path)
    return svg
  }

  const TOP = 10 // notes open under a post: the best-scoring ones that pass the publication rule
  const MORE = 3 // notes behind "Show more": a fixed-size random sample of the others
  const MIN_RATINGS = 20 // below this a note gets no number yet

  // One number per note, 0-100, for display only. It is read off the model's two public numbers and
  // changes no decision: 50 is the publication threshold (i_n = 0.40), 100 is i_n = 0.60, and a note
  // that belongs to one side (|f_n| >= 0.5) stays under 50. So "50 or more" is the publication rule.
  // The number of ratings is not added to the score; too few ratings means no number at all.
  function score(note) {
    if (note.i_n == null) return null // a note the server decided by its ballot cells: no model numbers
    const ratings = note.camp_helpful_share.reduce((sum, c) => sum + c.ratings, 0)
    if (ratings < MIN_RATINGS) return null
    const { i_n_min, f_n_abs_max } = meta.thresholds
    const raw = note.i_n <= i_n_min ? (note.i_n / i_n_min) * 50 : 50 + ((note.i_n - i_n_min) / 0.2) * 50
    const value = Math.round(Math.min(100, Math.max(0, raw)))
    const passes = note.i_n >= i_n_min && Math.abs(note.f_n) < f_n_abs_max
    return passes ? value : Math.min(value, 49) // rounding must not lift a note over the threshold
  }

  // A fixed-size sample that looks random but is the same on every run, so the pitch matches the rehearsal.
  function sample(notes, size, key) {
    const rank = (n) => {
      let x = 2166136261
      for (const ch of `${key}|${n.id}`) x = Math.imul(x ^ ch.charCodeAt(0), 16777619)
      return x >>> 0
    }
    return [...notes].sort((a, b) => rank(a) - rank(b)).slice(0, size)
  }
  const byScore = (a, b) => (score(b) ?? -1) - (score(a) ?? -1)

  const when = (iso) => iso
    ? new Date(iso).toLocaleString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'UTC' })
    : ''
  // The writer's alias opens that writer's page in the panel, when the caller says how (open).
  const byline = (author, iso, open) => h('p', { class: 'by' },
    avatar(author),
    open ? h('button', { class: 'who', 'data-writer': author, onclick: open }, author) : h('b', {}, author),
    iso && h('time', { datetime: iso }, when(iso)))

  // A writer's page: what the public list of noted posts says about one alias, and nothing else.
  function writerPage(alias, key) {
    const u = uiOf(key)
    const notes = allNotes.filter((n) => n.author === alias).sort((a, b) => b.created_at.localeCompare(a.created_at))
    const shown = notes.filter((n) => n.shown).length
    const first = notes.map((n) => n.created_at).sort()[0]
    return [
      h('div', { class: 'profile', 'data-profile': alias },
        h('button', { class: 'link back', 'data-back': true, onclick: () => { u.writer = null; renderAll() } }, 'Back to this post'),
        h('h2', {}, alias),
        h('p', { class: 'dim' }, 'Note writer. An alias, not a name.'),
        h('dl', {},
          h('div', {}, h('dt', {}, 'Notes written'), h('dd', {}, String(notes.length))),
          h('div', {}, h('dt', {}, 'Scored 50 or above'), h('dd', {}, String(shown))),
          h('div', {}, h('dt', {}, 'First note'), h('dd', {}, first ? when(first).split(',')[0] : 'none')))),
      notes.map((n) => noteCard(n, key, false)),
    ]
  }

  // A file attached in this browser is kept as a data: address. Pages may not open those in a tab,
  // so it is turned into a blob: address once and reused.
  const blobs = new Map()
  function blobUrl(file) {
    if (!blobs.has(file.data)) {
      const bytes = Uint8Array.from(atob(file.data.split(',')[1]), (c) => c.charCodeAt(0))
      blobs.set(file.data, URL.createObjectURL(new Blob([bytes], { type: file.type })))
    }
    return blobs.get(file.data)
  }

  // What a note cites: links open, documents and photos can be viewed or downloaded.
  function sourceList(sources) {
    if (!sources?.length) return null
    const KIND = { link: 'Link', pdf: 'PDF', image: 'Photo' }
    return h('ul', { class: 'sources', 'data-sources': true },
      sources.map((src) => {
        const href = src.url ?? (src.data ? blobUrl(src) : chrome.runtime.getURL(`data/sources/${src.file}`))
        const name = src.file ?? src.name ?? src.title
        return h('li', {},
          h('span', { class: 'kind' }, KIND[src.kind] ?? 'File'),
          h('span', { class: 'src-title', title: src.title }, src.title),
          h('a', { href, target: '_blank', rel: 'noopener noreferrer', 'aria-label': `${src.kind === 'link' ? 'Open' : 'View'} ${src.title}` }, src.kind === 'link' ? 'Open' : 'View'),
          src.kind !== 'link' && h('a', { href, download: name, 'aria-label': `Download ${src.title}` }, 'Download'))
      }))
  }

  function noteCard(note, key, linkWriter = true) {
    const u = uiOf(key)
    const s = score(note)
    // No number: too few ratings, or a note with no model numbers that the server's raters agreed on.
    const word = note.i_n == null && note.shown ? 'agreed' : 'new'
    const full = u.full.has(note.id)
    const mine = state.ratings[note.id]
    const n = note.sources.length
    // In words, next to the number: what the score means for this note.
    const agreed = s != null ? s >= 50 : word === 'agreed'
    const verdict = agreed ? (s != null ? 'Helpful to both sides' : 'Agreed by both sides') : s != null ? 'Not agreed yet' : 'Needs more ratings'
    const rateBtn = (value, text, sign) =>
      h('button', {
        class: 'btn',
        'aria-pressed': String(mine === value),
        'data-rate': value,
        onclick: () => {
          const ratings = { ...state.ratings }
          if (mine === value) delete ratings[note.id]
          else ratings[note.id] = value
          save({ ratings })
        },
      }, icon(sign), text)
    return h('article', { class: 'note', 'data-id': note.id, 'data-note': note.shown ? 'shown' : 'hidden', 'data-score': s ?? 'new' },
      h('div', {
        class: 'score',
        role: 'img',
        'aria-label': s != null ? `Concorde score ${s} out of 100`
          : word === 'agreed' ? 'Agreed by raters from both sides; no Concorde score' : 'Concorde score: not enough ratings yet',
      },
        (s != null || !agreed) && h('b', { class: s == null ? 'new' : s >= 50 ? 'hi' : null }, s == null ? 'New' : String(s)),
        s != null && h('span', { class: 'scale' },
          h('span', { class: `scale-fill ${s >= 50 ? 'hi' : ''}`, style: `width:${s}%` })),
        h('span', { class: `verdict ${agreed ? 'yes' : ''}` }, agreed && icon('check'), verdict)),
      byline(note.author, note.created_at, linkWriter && (() => { u.writer = note.author; renderAll() })),
      h('p', { class: `text ${full ? '' : 'clamp'}` }, linked(note.text)),
      full && sourceList(note.sources),
      // Without sources it stays hidden until render() finds that the clamped text is cut off.
      h('button', {
        class: 'link',
        hidden: !full && !n,
        'data-full-toggle': true,
        onclick: () => {
          full ? u.full.delete(note.id) : u.full.add(note.id)
          renderAll()
        },
      }, full ? 'Show less' : n ? `Show more · ${n} ${n === 1 ? 'source' : 'sources'}` : 'Show more'),
      h('div', { class: 'rate' },
        h('span', { class: 'dim' }, 'Is this helpful?'),
        rateBtn('helpful', 'Helpful', 'check'),
        rateBtn('not', 'Not helpful', 'cross')))
  }

  // A note written here. Older ones were stored as plain text.
  function myNoteCard(mine) {
    const note = typeof mine === 'string' ? { text: mine, files: [] } : mine
    return h('article', { class: 'note mine', 'data-note': 'mine' },
      h('div', { class: 'score' },
        h('b', { class: 'own' }, 'Your note'),
        h('span', { class: 'status' }, 'Needs more ratings')),
      byline('You', note.at),
      h('p', { class: 'text' }, linked(note.text)),
      sourceList(note.files))
  }

  const MAX_FILE = 3 * 1024 * 1024 // per attached photo or PDF; they live in the browser's storage

  // Always there: an empty box to start typing in. A source (photo or PDF) can be attached, links go
  // in the text; neither is required. The Post button shows once there is text (CSS).
  function writer(key) {
    const u = uiOf(key)
    const box = h('textarea', {
      rows: '3',
      placeholder: 'Know more about this post? Write a note and link your source.',
      'aria-label': 'Write a note on this post',
      'data-write': true,
      oninput: (e) => { u.draft = e.target.value },
    })
    box.value = u.draft
    const picker = h('input', {
      type: 'file',
      accept: 'image/*,application/pdf',
      multiple: true,
      hidden: true,
      'data-attach': true,
      onchange: async (e) => {
        u.error = ''
        for (const file of e.target.files) {
          if (file.size > MAX_FILE) {
            u.error = `${file.name} is larger than 3 MB.`
            continue
          }
          const data = await new Promise((done) => {
            const reader = new FileReader()
            reader.onload = () => done(reader.result)
            reader.readAsDataURL(file)
          })
          u.files.push({ kind: file.type === 'application/pdf' ? 'pdf' : 'image', title: file.name, name: file.name, type: file.type, data })
        }
        renderAll()
      },
    })
    return h('div', { class: 'writer' },
      box,
      u.files.length > 0 && h('ul', { class: 'sources' },
        u.files.map((file, i) =>
          h('li', {},
            h('span', { class: 'kind' }, file.kind === 'pdf' ? 'PDF' : 'Photo'),
            h('span', { class: 'src-title' }, file.title),
            h('button', { class: 'link', 'aria-label': `Remove ${file.title}`, onclick: () => { u.files.splice(i, 1); renderAll() } }, 'Remove')))),
      u.error && h('p', { class: 'error', role: 'alert' }, u.error, ' Choose a smaller file.'),
      h('div', { class: 'actions' },
        h('label', { class: 'btn', role: 'button', tabindex: '0', onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); picker.click() } } }, 'Add photo or PDF', picker),
        h('button', {
          class: 'btn primary',
          'data-submit': true,
          onclick: () => {
            const text = u.draft.trim()
            if (!text) return
            const note = { text, at: new Date().toISOString(), files: u.files }
            u.draft = ''
            u.files = []
            u.error = ''
            save({ myNotes: { ...state.myNotes, [key]: [...(state.myNotes[key] ?? []), note] } })
          },
        }, 'Post note')))
  }

  // Note text with its web addresses turned into links. Text only: no images, no markup.
  function linked(text) {
    return text.split(/(https?:\/\/[^\s<>"]+)/).map((part, i) =>
      i % 2 ? h('a', { href: part, target: '_blank', rel: 'noopener noreferrer' }, part) : part)
  }

  function panel(key, docked) {
    const post = byId.get(bindings()[key])
    if (!post) return null
    const u = uiOf(key)
    // Open: the best notes that pass the publication rule. Behind the button: a sample of the rest,
    // so new and disputed notes still get raters without being put in front of everyone.
    const top = post.notes.filter((n) => n.shown).sort(byScore).slice(0, TOP)
    const rest = sample(post.notes.filter((n) => !top.includes(n)), MORE, key).sort(byScore)
    const mine = state.myNotes[key] ?? []
    // Minimised, the docked panel is only the logo.
    if (docked && dockMin) {
      return h('button', {
        class: 'fab',
        'aria-label': 'Open Concorde notes',
        title: 'Click to open, drag to move',
        'data-open': true,
        onpointerdown: (e) => drag(e, 'move'),
        onclick: () => { if (!dragged) { dockMin = false; renderAll() } },
      }, symbol())
    }
    return h('section', { class: 'panel', 'aria-label': 'Concorde notes' },
      docked && ['n', 's', 'e', 'w', 'nw', 'ne', 'sw', 'se'].map((side) =>
        h('div', { class: `edge ${side}`, 'data-edge': side, onpointerdown: (e) => drag(e, side) })),
      h('header', { onpointerdown: docked && ((e) => drag(e, 'move')) },
        symbol(),
        wordmark(),
        h('button', {
          class: 'info',
          'aria-label': 'What the score shows',
          'aria-expanded': String(u.info),
          'data-info': true,
          onclick: () => { u.info = !u.info; renderAll() },
        }, 'About the score'),
        docked && h('button', {
          class: 'min',
          'aria-label': 'Minimise',
          'data-min': true,
          onclick: () => { dockMin = true; renderAll() },
        }, icon('bar'))),
      h('div', { class: 'body' },
        u.info && h('div', { class: 'about', 'data-info-text': true },
          h('p', {},
            'The number next to each note is its Concorde score, from 0 to 100. It shows how far people who usually disagree both found the note helpful.'),
          h('p', {},
            'Notes at 50 or above are shown first. A note that only one side finds helpful stays below 50, however many people rate it. The mark on each bar is 50.')),
        u.writer ? writerPage(u.writer, key) : [
        h('h2', { class: 'lead' }, top.length ? 'Context both sides found helpful' : 'No agreed note on this post yet'),
        top.map((n) => noteCard(n, key)),
        mine.map(myNoteCard),
        u.more && rest.map((n) => noteCard(n, key)),
        rest.length > 0 && h('button', {
          class: 'more',
          'aria-expanded': String(u.more),
          'data-more-toggle': true,
          onclick: () => { u.more = !u.more; renderAll() },
        }, h('span', {}, u.more
          ? 'Show fewer notes'
          : top.length
            ? `Show ${rest.length} more ${rest.length === 1 ? 'note' : 'notes'}`
            : `Show ${rest.length} ${rest.length === 1 ? 'note that needs' : 'notes that need'} more ratings`),
        icon(u.more ? 'up' : 'down')),
        writer(key)]))
  }

  // The panel: pale paper with a hairline frame, the notes one under the other and divided by hairlines, the way
  // comments sit under a post. Ink text and neutral greys; everything in the reader's own system font, so
  // nothing is loaded. The mark of an agreed note is a mustard yellow disc. Con Red is kept for the score bar that passed 50. The round pictures of the writers take one of eight hues (the site uses the same eight,
  // backend/v1/static/site.css).
  const CSS = `
    :host { all: initial; display: block; margin: 10px 0; text-align: left; color-scheme: light;
      --ink: #0c0b14; --ink2: #33323b; --red: #ff3b2f; --error: #a3231b;
      --t0: #b5613c; --t1: #a87412; --t2: #5f7f3a; --t3: #1f7a78; --t4: #2f66b3; --t5: #7a4a8c; --t6: #b84a6b; --t7: #55627a;
      --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
      --bg: #fbfaf6; --card: #fff; --accent: #0c0b14; --accent2: #2b2a36; --mustard: #dfa822; --select: #f0dfa8; --fill: #f2efe8; --fill2: #e7e3da; --muted: #676570; --line: #e9e5dc; --lowfill: #9b99a3;
      --r-panel: 14px; --pad: 16px;
      font: 14px/1.45 var(--sans); color: var(--ink); -webkit-font-smoothing: antialiased; }
    :host([data-concorde-dock]) { position: fixed; right: 16px; bottom: 16px; width: 384px; max-width: calc(100vw - 32px); margin: 0; z-index: 2147483647; }
    :host([data-concorde-dock][data-min]) { width: auto; }
    :host([data-concorde-dock]) .panel, .fab { border-color: transparent; box-shadow: 0 0 0 1px rgba(12,11,20,.08), 0 18px 40px -12px rgba(12,11,20,.32), 0 4px 10px -4px rgba(12,11,20,.16); }
    :host([data-concorde-dock]) .body { max-height: min(70vh, 640px, var(--avail, 100vh)); overflow-y: auto; overscroll-behavior: contain; scrollbar-width: thin; scrollbar-color: #c9c8c4 transparent; }
    :host([data-concorde-dock][data-sized]) .body { height: min(var(--h), var(--avail, 100vh)); max-height: none; }
    :host([data-concorde-dock]) header { cursor: move; touch-action: none; user-select: none; }
    .edge { position: absolute; touch-action: none; }
    .edge.n, .edge.s { left: 8px; right: 8px; height: 7px; cursor: ns-resize; }
    .edge.e, .edge.w { top: 8px; bottom: 8px; width: 7px; cursor: ew-resize; }
    .edge.n, .edge.nw, .edge.ne { top: -4px; } .edge.s, .edge.sw, .edge.se { bottom: -4px; }
    .edge.w, .edge.nw, .edge.sw { left: -4px; } .edge.e, .edge.ne, .edge.se { right: -4px; }
    .edge.nw, .edge.ne, .edge.sw, .edge.se { width: 12px; height: 12px; }
    .edge.nw, .edge.se { cursor: nwse-resize; } .edge.ne, .edge.sw { cursor: nesw-resize; }
    .fab { touch-action: none; }
    * { box-sizing: border-box; }
    ::selection { background: var(--select); color: var(--ink); }
    p, h2 { margin: 0; }
    button { font: inherit; color: inherit; cursor: pointer; }
    a { color: inherit; }
    :focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
    .icon { width: 14px; height: 14px; flex: none; }
    .icon path { stroke-linecap: round; stroke-linejoin: round; }

    .panel { position: relative; background: var(--bg); border: 1px solid var(--line); border-radius: var(--r-panel); }
    header { display: flex; align-items: center; gap: 7px; padding: 8px 8px 8px var(--pad); border-radius: calc(var(--r-panel) - 1px) calc(var(--r-panel) - 1px) 0 0; border-bottom: 1px solid var(--line); }
    .mark { width: 26px; height: 20px; flex: none; }
    .word { width: 70px; height: 15px; flex: none; margin-right: auto; }
    .info, .min { display: grid; place-items: center; height: 30px; flex: none; padding: 0; border: 0; border-radius: 999px; background: none; color: var(--ink2); transition: background-color .15s ease-out, color .15s ease-out; }
    .info { padding: 0 10px; font-size: 13px; font-weight: 500; white-space: nowrap; } .min { width: 30px; }
    .min .icon { width: 16px; height: 16px; }
    .info:hover, .min:hover, .info[aria-expanded="true"] { background: var(--fill); color: var(--ink); }
    .fab { display: grid; place-items: center; width: 52px; height: 52px; padding: 0; border: 0; border-radius: 50%; background: var(--bg); }
    .fab .mark { width: 32px; height: 24px; }

    .body { display: flex; flex-direction: column; padding: 0 var(--pad); }
    .about { display: grid; gap: 6px; margin: 12px 0 0; padding: 12px 14px; border-radius: 12px; background: var(--fill); font-size: 13px; line-height: 1.5; color: var(--ink2); }
    .lead { padding: 12px 0 0; font: 700 15px/1.3 var(--sans); letter-spacing: -.005em; }

    .note { display: flex; flex-direction: column; align-items: stretch; padding: 14px 0; border-bottom: 1px solid var(--line); }
    .score { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; }
    .score b { flex: none; min-width: 26px; font: 800 20px/1 var(--sans); letter-spacing: -.02em; font-variant-numeric: lining-nums tabular-nums; }
    .score b.new, .score b.own { font: 700 14px/1 var(--sans); letter-spacing: 0; }
    .scale { position: relative; flex: 1; min-width: 72px; height: 6px; border-radius: 999px; background: var(--fill2); }
    .scale::after { content: ""; position: absolute; left: 50%; top: -3px; bottom: -3px; width: 2px; margin-left: -1px; border-radius: 1px; background: var(--ink); }
    .scale-fill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: inherit; background: var(--lowfill); }
    .scale-fill.hi { background: var(--red); }
    .verdict, .status { display: inline-flex; align-items: center; gap: 5px; flex: none; font-size: 13px; font-weight: 500; line-height: 1.3; color: var(--muted); white-space: nowrap; }
    .verdict.yes { color: var(--ink); font-weight: 700; }
    .verdict.yes .icon { width: 16px; height: 16px; padding: 3px; border-radius: 50%; background: var(--mustard); color: var(--ink); }
    .verdict.yes .icon path { stroke-width: 2.6; }
    .status { margin-left: auto; }

    .by { display: flex; align-items: center; gap: 8px; margin-top: 12px; font-size: 13px; color: var(--muted); }
    .by b { color: var(--ink); font-weight: 700; font-size: 14px; }
    .ava { display: grid; place-items: center; width: 26px; height: 26px; flex: none; border-radius: 50%; font: 700 12px/1 var(--sans); color: #fff; }
    .t0 { background: var(--t0); } .t1 { background: var(--t1); } .t2 { background: var(--t2); } .t3 { background: var(--t3); }
    .t4 { background: var(--t4); } .t5 { background: var(--t5); } .t6 { background: var(--t6); } .t7 { background: var(--t7); }
    .who { padding: 0; border: 0; background: none; color: var(--ink); font-size: 14px; font-weight: 700; text-decoration: underline; text-decoration-color: transparent; text-decoration-thickness: 1px; text-underline-offset: 3px; }
    .who:hover { text-decoration-color: currentColor; }
    .by time::before { content: "· "; }
    .text { margin-top: 6px; font: 15px/1.45 var(--sans); overflow-wrap: anywhere; text-wrap: pretty; }
    .text a { text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 3px; }
    .clamp { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
    .link { align-self: flex-start; margin-top: 6px; padding: 2px 0; border: 0; background: none; font-size: 13px; font-weight: 600; color: var(--muted); }
    .link[hidden] { display: none; }
    .link:hover { color: var(--ink); text-decoration: underline; text-underline-offset: 3px; }
    .text a:hover, .sources a:hover { text-decoration-thickness: 2px; }

    .sources { margin: 10px 0 0; padding: 0; list-style: none; font-size: 13px; }
    .sources li { display: flex; align-items: baseline; gap: 10px; padding: 7px 0; border-top: 1px solid var(--line); }
    .kind { flex: none; width: 40px; font-size: 12px; font-weight: 600; color: var(--muted); }
    .src-title { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .sources a, .sources .link { flex: none; margin: 0; padding: 0; font-size: 13px; font-weight: 600; color: var(--ink); text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 3px; }

    .rate { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 12px; }
    .dim { margin-right: auto; font-size: 13px; color: var(--muted); }
    .btn { display: inline-flex; align-items: center; gap: 6px; min-height: 32px; padding: 5px 14px; border: 0; border-radius: 999px; background: var(--fill); color: var(--ink); font-size: 13px; font-weight: 600; line-height: 1.2; cursor: pointer; transition: background-color .15s ease-out, color .15s ease-out; }
    .btn:hover { background: var(--fill2); }
    .btn[aria-pressed="true"], .btn.primary { background: var(--accent); color: #fff; }
    .btn[aria-pressed="true"]:hover, .btn.primary:hover { background: var(--accent2); }
    .more { display: flex; align-items: center; justify-content: space-between; gap: 8px; width: calc(100% + 2 * var(--pad)); margin: 0 calc(-1 * var(--pad)); padding: 13px var(--pad); border: 0; border-bottom: 1px solid var(--line); background: none; text-align: left; font-size: 14px; font-weight: 600; transition: background-color .15s ease-out; }
    .more:hover { background: var(--fill); }

    .profile { padding: 12px 0 14px; border-bottom: 1px solid var(--line); }
    .profile h2 { margin: 10px 0 2px; font: 800 20px/1.2 var(--sans); letter-spacing: -.01em; }
    .profile .back { margin: 0; }
    .profile .dim { margin: 0; }
    .profile dl { display: flex; gap: 20px; margin: 12px 0 0; }
    .profile dl div { display: flex; flex-direction: column-reverse; }
    .profile dt { font-size: 12px; color: var(--muted); }
    .profile dd { margin: 0; font: 700 17px/1.2 var(--sans); font-variant-numeric: lining-nums tabular-nums; }

    .writer { display: flex; flex-direction: column; gap: 8px; padding: 12px 0; }
    textarea { display: block; width: 100%; min-height: 44px; padding: 11px 16px; border: 1px solid transparent; border-radius: 22px; background: var(--fill); color: var(--ink); font: 15px/1.4 var(--sans); caret-color: var(--red); resize: none; field-sizing: content; max-height: 200px; transition: background-color .15s ease-out; }
    textarea::placeholder { color: var(--muted); opacity: 1; }
    textarea:hover { background: var(--fill2); }
    textarea:focus-visible { background: var(--card); border-color: var(--ink); outline: 0; }
    .writer .sources { margin: 0; }
    .actions { display: flex; flex-wrap: wrap; gap: 8px; }
    .actions .primary { margin-left: auto; }
    .writer textarea:placeholder-shown ~ .actions { display: none; }
    .writer:focus-within textarea:placeholder-shown ~ .actions { display: flex; }
    .writer textarea:placeholder-shown ~ .actions [data-submit] { display: none; }
    .error { font-size: 13px; color: var(--error); }
    .swap { animation: swap .28s cubic-bezier(.2,.7,.2,1); }
    @keyframes swap { from { opacity: 0; transform: translateY(10px); } }
    @media (prefers-reduced-motion: reduce) { .btn, .more, .info, .min, textarea { transition: none; } .swap { animation: none; } }
  `


  // ---------- mounting ----------
  // A constructed sheet is not a <style> element, so the host page's CSP does not block it.
  // Some browsers refuse constructed sheets in content scripts; then a <style> element is used.
  let sheet = null
  try {
    sheet = new CSSStyleSheet()
    sheet.replaceSync(CSS)
  } catch (err) {
    sheet = null
  }
  function addStyle(root) {
    if (sheet) {
      try {
        root.adoptedStyleSheets = [sheet]
        return
      } catch (err) {
        sheet = null
      }
    }
    root.prepend(h('style', {}, CSS))
  }
  const mounted = () => [...document.querySelectorAll('[data-concorde-key]')]

  const FOCUS = ['data-rate', 'data-full-toggle', 'data-more-toggle', 'data-info', 'data-min', 'data-open', 'data-write']
  function render(el) {
    // Redrawing replaces every control, so the one that had keyboard focus is found again afterwards.
    const had = el.shadowRoot.activeElement
    const attr = had && FOCUS.find((a) => had.hasAttribute(a))
    const noteId = had?.closest('[data-id]')?.dataset.id
    const content = panel(el.dataset.concordeKey, 'concordeDock' in el.dataset)
    el.toggleAttribute('data-min', 'concordeDock' in el.dataset && dockMin)
    if ('concordeDock' in el.dataset) place(el)
    // Set when the docked panel has just moved to another post: the new content slides in once.
    if ('swap' in el.dataset) {
      delete el.dataset.swap
      content?.classList.add('swap')
    }
    el.shadowRoot.replaceChildren(...(content ? [content] : []))
    if (!sheet) addStyle(el.shadowRoot)
    if (attr) {
      const within = (noteId && [...el.shadowRoot.querySelectorAll('[data-id]')].find((n) => n.dataset.id === noteId)) || el.shadowRoot
      const value = had.getAttribute(attr)
      const again = [...within.querySelectorAll(`[${attr}]`)].find((c) => c.getAttribute(attr) === value)
      ;(again ?? el.shadowRoot.querySelector(attr === 'data-min' ? '[data-open]' : attr === 'data-open' ? '[data-min]' : '[data-write]'))?.focus()
    }
    // "Show more" on a note appears only where the three-line clamp really cuts the text.
    for (const text of el.shadowRoot.querySelectorAll('.text.clamp')) {
      if (text.scrollHeight > text.clientHeight + 1) text.parentElement.querySelector('[data-full-toggle]').hidden = false
    }
  }
  function renderAll() {
    mounted().forEach(render)
  }

  function mount(container, key, dock, follows) {
    const el = document.createElement('div')
    el.dataset.concordeKey = key
    if (dock) el.dataset.concordeDock = ''
    if (follows) el.dataset.concordeFollow = el.dataset.swap = ''
    addStyle(el.attachShadow({ mode: 'open' }))
    container.append(el)
    render(el)
    return el
  }

  // The element that holds one post. Instagram: <article>. Facebook: the feed unit, which carries
  // aria-posinset (seen on a live profile on 3 December 2026, with no role="article" at all), or the
  // outermost role="article" (comments are articles nested in the post's one).
  const POST = 'article, [role="article"], [aria-posinset]'
  function containerOf(a) {
    let box = a.closest(POST)
    for (let up = box; up; up = up.parentElement?.closest(POST)) box = up
    return box
  }
  // A post laid out as side-by-side columns: adding a panel there would become a third column.
  function isRow(box) {
    const cs = getComputedStyle(box)
    return cs.display.includes('flex') && cs.flexDirection.startsWith('row')
  }

  // Every post found on the page, by its element, with the keys of the addresses it links to
  // (Facebook gives one post several). The popup asks for the one in view, to bind it from a feed.
  let found = new Map()
  // Facebook feed: the bound posts on the page. They share one docked panel, which shows the notes
  // of the post in view and moves to the next one as the page scrolls.
  let follow = []
  let marked = null // the post the docked panel is about, outlined

  // The post in view: the one with the largest share of itself (or of the window, if it is taller)
  // on screen, at least a third. Between equals, the one that covers more of the window.
  function inView(boxes) {
    let best = null
    let top = [0.3, 0]
    for (const box of boxes) {
      if (!box.isConnected) continue
      const r = box.getBoundingClientRect()
      const seen = Math.min(r.bottom, innerHeight) - Math.max(r.top, 0)
      const share = Math.round((seen / Math.min(r.height, innerHeight)) * 10) / 10
      if (share > top[0] || (share === top[0] && seen > top[1])) {
        best = box
        top = [share, seen]
      }
    }
    return best
  }

  function followDock() {
    let dock = document.querySelector('[data-concorde-follow]')
    const box = state.enabled ? inView(follow.map((f) => f.box)) : null
    if (marked && marked !== box) {
      marked.style.outline = marked.style.outlineOffset = ''
      marked = null
    }
    if (!box) {
      dock?.remove()
      return null
    }
    if (marked !== box) {
      marked = box
      box.style.outline = '2px solid #0c0b14'
      box.style.outlineOffset = '-2px'
    }
    const { key } = follow.find((f) => f.box === box)
    if (!dock) return mount(document.body, key, true, true)
    if (dock.dataset.concordeKey !== key) {
      dock.dataset.concordeKey = key
      dock.dataset.swap = ''
      render(dock)
    }
    return dock
  }

  // Facebook leaves a placeholder address in a post's own link (the date) and writes the real one
  // when the link gets focus or the pointer. A post with no address yet is sent a focus event, so
  // that the page fills it in; the href change then triggers a new scan. Nothing leaves the browser.
  const woken = new WeakMap()
  function wake(box) {
    for (const a of box.querySelectorAll('a[href*="__cft__"]')) {
      const times = woken.get(a) ?? 0
      if (times >= 3 || postKey(a.href)) continue
      woken.set(a, times + 1)
      a.dispatchEvent(new FocusEvent('focusin', { bubbles: true }))
    }
  }

  function scan() {
    const before = mounted()
    found = new Map()
    follow = []
    if (!state.enabled) {
      followDock()
      return before.forEach((el) => el.remove())
    }
    const bound = bindings()
    const keep = new Set()

    // On a post's own page the panel is docked in the corner, whatever the page layout is.
    const pageKey = postKey(pageUrl())
    const docked = Boolean(pageKey && bound[pageKey])
    if (docked) {
      const dock = before.find((el) => 'concordeDock' in el.dataset && !('concordeFollow' in el.dataset) && el.dataset.concordeKey === pageKey)
      keep.add(dock ?? mount(document.body, pageKey, true))
    }

    // In a feed a post is found through its own links to itself.
    for (const a of document.querySelectorAll('a[href]')) {
      const key = postKey(a.href)
      if (!key || key === pageKey) continue
      const box = containerOf(a)
      if (!box) continue
      if (!found.has(box)) found.set(box, [])
      if (!found.get(box).includes(key)) found.get(box).push(key)
    }
    for (const box of document.querySelectorAll('[aria-posinset]')) if (!found.has(box)) wake(box)
    for (const [box, keys] of found) {
      const key = keys.find((k) => bound[k])
      if (!key) continue
      // Facebook: one docked panel that follows the scroll. Instagram: the panel goes under the post.
      if (key.startsWith('facebook:')) {
        if (!docked) follow.push({ box, key })
        continue
      }
      const have = [...box.children].find((c) => c.dataset?.concordeKey)
      if (have) keep.add(have)
      else if (!isRow(box)) keep.add(mount(box, key, false))
    }
    const dock = followDock()
    if (dock) keep.add(dock)
    before.forEach((el) => keep.has(el) || el.remove())
  }

  let timer = null
  const safeScan = () => {
    try {
      scan()
    } catch (err) {
      console.error('[Concorde] scan failed', err)
    }
  }
  const scanSoon = () => {
    clearTimeout(timer)
    timer = setTimeout(safeScan, 250)
  }

  // Ask the background script for a fresh list. It throttles; pages without one (test/mock.html) have no sendMessage.
  const askRefresh = () => {
    try {
      chrome.runtime?.sendMessage?.({ concorde: 'refresh' })?.catch?.(() => {})
    } catch {} // the extension was reloaded under this page
  }

  chrome.storage.local.get({ enabled: true, bindings: {}, ratings: {}, myNotes: {}, dock, server: null }).then(({ dock: placed, server, ...stored }) => {
    Object.assign(state, stored)
    useServer(server)
    askRefresh()
    setInterval(() => { if (!document.hidden) askRefresh() }, 20000) // a note agreed on the server shows up without a reload
    dock = { ...dock, ...placed }
    console.info('[Concorde] running', { enabled: state.enabled, bindings: Object.keys(bindings()), page: postKey(pageUrl()) })
    safeScan()
    // Facebook fills in a post's link only when the pointer reaches it, so href changes count too.
    new MutationObserver(scanSoon).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['href'] })
    // Scrolling changes which post is in view.
    let frame = 0
    const onScroll = () => {
      if (!follow.length && !marked) return
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        try {
          followDock()
        } catch (err) {
          console.error('[Concorde] follow failed', err)
        }
      })
    }
    addEventListener('scroll', onScroll, { passive: true, capture: true })
    addEventListener('resize', onScroll, { passive: true })
    addEventListener('resize', () => document.querySelectorAll('[data-concorde-dock]').forEach(place), { passive: true })
    // The popup asks which post is in view, so a post can be bound from a feed.
    chrome.runtime.onMessage?.addListener((msg, sender, reply) => {
      if (msg?.concorde !== 'in-view') return
      safeScan()
      reply({ keys: found.get(inView([...found.keys()])) ?? [] })
    })
    chrome.storage.onChanged.addListener((changes) => {
      if (!changes.server && !Object.keys(changes).some((k) => k in state)) return // e.g. the download's status line
      for (const [k, c] of Object.entries(changes)) if (k in state) state[k] = c.newValue ?? (k === 'enabled' ? true : {})
      if (changes.server) useServer(changes.server.newValue)
      safeScan()
      renderAll()
    })
  })
})()
