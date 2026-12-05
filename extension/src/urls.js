// Turns a post's address on Instagram or Facebook into a short key, e.g. "instagram:DAbc123".
// The key is all the layer knows about a post. An address that is not a post gives null.
//
// Facebook shows one post under several addresses with different ids (pfbid…, story_fbid, fbid).
// They give different keys, so bind each address the demo uses.
globalThis.concordePostKey = function concordePostKey(href) {
  let u
  try {
    u = new URL(href, globalThis.location?.href)
  } catch {
    return null
  }
  const host = u.hostname.replace(/^(www|m|web|mbasic)\./, '')
  const path = u.pathname
  const q = u.searchParams
  let m

  if (host === 'instagram.com') {
    // /p/<code>/, /reel/<code>/, /<user>/p/<code>/ are the same post.
    m = path.match(/^\/(?:[\w.]+\/)?(?:p|reel|reels|tv)\/([\w-]+)/)
    return m ? `instagram:${m[1]}` : null
  }

  if (host === 'facebook.com') {
    if (q.has('comment_id')) return null // a link to a comment, not to the post
    const id =
      ((m = path.match(/\/posts\/([\w.-]+)/)) && m[1]) ||
      ((m = path.match(/\/groups\/[\w.-]+\/permalink\/(\d+)/)) && m[1]) ||
      (/\/(permalink|story)\.php$/.test(path) && q.get('story_fbid')) ||
      (/\/photo(\.php|\/)?$/.test(path) && q.get('fbid')) ||
      ((m = path.match(/\/(?:reel|videos)\/(\d+)/)) && m[1]) ||
      (/\/watch\/?$/.test(path) && q.get('v')) ||
      ((m = path.match(/\/share\/(?:[prv]\/)?([\w-]+)/)) && m[1])
    return id ? `facebook:${id}` : null
  }

  return null
}
