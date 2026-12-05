// Small pieces of Concorde's own look, shared by the extension, the share sheet and the outer frame.

export function ConcordeMark({ size = 20, muted = false }) {
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center rounded-[28%] font-extrabold leading-none text-white ${
        muted ? 'bg-neutral-400' : 'bg-indigo-700'
      }`}
      style={{ width: size, height: size, fontSize: size * 0.62 }}
    >
      C
    </span>
  )
}

export function Switch({ checked, onChange, label }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={`relative h-5 w-9 shrink-0 rounded-full transition-colors ${checked ? 'bg-indigo-600' : 'bg-neutral-400'}`}
    >
      <span
        className={`absolute left-0.5 top-0.5 h-4 w-4 rounded-full bg-white shadow transition-transform ${
          checked ? 'translate-x-4' : ''
        }`}
      />
    </button>
  )
}

// Scrolls the host page to a post, the way a content script would: by finding it in the DOM.
export function scrollToPost(url, offsetInPost = 0) {
  const scroller = document.querySelector('[data-host-scroll]')
  const article = [...(scroller?.querySelectorAll('article[data-post-url]') ?? [])].find(
    (a) => a.dataset.postUrl === url,
  )
  if (!article) return
  const top = article.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop
  scroller.scrollTop = top + offsetInPost * (article.querySelector('img')?.offsetHeight ?? 0)
}
