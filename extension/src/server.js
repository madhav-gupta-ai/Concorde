// Takes the list the Concorde server publishes (GET /v1/noted-posts) into the extension's own list.
//
// The list that ships with the extension (data/noted-posts.js, bindings.js) stays the base, so the
// extension works with no server. A post the server knows replaces the shipped post of the same id,
// and a post address in the server's list binds itself: no entry in bindings.js is needed for it.
// Nothing here makes a request: src/background.js downloads the list, this file only reads it.
(() => {
  const shipped = globalThis.CONCORDE_NOTED_POSTS
  if (!shipped) return
  const shippedPosts = shipped.posts
  const shippedBindings = { ...(globalThis.CONCORDE_BINDINGS ?? {}) }

  // A note as the server gives it, in the shape the panel draws. A note scored by the bridging model
  // carries its numbers in "extra"; another note has none, and its camp shares come from its released tally.
  function toNote(n, postId) {
    const x = n.extra ?? {}
    const cells = n.released?.cells ?? {}
    const side = (camp, s) => {
      const yes = cells[`${s}_yes`] ?? 0
      const all = yes + (cells[`${s}_no`] ?? 0)
      return { camp, share: all ? yes / all : 0, ratings: all }
    }
    return {
      id: n.note_id,
      post_id: postId,
      text: n.text,
      author: n.author || 'citizen',
      created_at: x.created_at ?? '',
      sources: x.sources_full ?? (n.sources ?? []).map((s) => ({ kind: 'link', ...s })),
      machine_written: x.machine_written ?? false,
      i_n: x.i_n ?? null,
      f_n: x.f_n ?? null,
      shown: n.status === 'agreed',
      status: n.status,
      reason: x.reason ?? null,
      scores_source: x.scores_source ?? 'server',
      camp_helpful_share: x.camp_helpful_share ?? [side('camp_a', 'A'), side('camp_b', 'B')],
    }
  }

  // list: the server's answer, or null to go back to the shipped list. Returns how many posts came from the server.
  globalThis.concordeUseServer = function concordeUseServer(list) {
    const posts = new Map(shippedPosts.map((p) => [p.id, p]))
    const bound = {}
    for (const entry of Array.isArray(list) ? list : []) {
      if (!entry?.story_id) continue
      if (entry.notes) {
        const old = posts.get(entry.story_id)
        posts.set(entry.story_id, {
          id: entry.story_id,
          url: entry.url,
          link: old?.link ?? null,
          notes: entry.notes.map((n) => toNote(n, entry.story_id)),
          from_server: true,
        })
      }
      const key = globalThis.concordePostKey?.(entry.url)
      if (key) bound[key] = entry.story_id
    }
    shipped.posts = [...posts.values()]
    globalThis.CONCORDE_BINDINGS = { ...bound, ...shippedBindings } // bindings.js wins over an address from the server
    return shipped.posts.filter((p) => p.from_server).length
  }
})()
