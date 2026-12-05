import { useState } from 'react'
import HostPost from './HostPost'
import ShareSheet from './ShareSheet'
import { BrowserFrame, PhoneFrame } from './frames'
import { HeartIcon, HomeIcon, MessageIcon, PictoraWordmark, PlusIcon, SearchIcon, UserIcon } from './icons'

// Pictora: the fictional host platform, a photo feed. It knows nothing about Concorde notes.
// Nothing in this folder imports note code or reads post.notes / link.signals.
//
// Connection points for a layer on top:
//   renderBelowPost(url)    -> React node drawn under the post with that URL (desktop extension)
//   onShareToConcorde(url)  -> called when the user picks "Concorde" in the phone share sheet
//   overlay                 -> React node drawn over the phone screen (the sheet Concorde opens)
//   browserToolbar          -> React node in the desktop browser's toolbar (an extension's icon)
export default function Pictora({ posts, now, view = 'desktop', renderBelowPost, onShareToConcorde, overlay, browserToolbar }) {
  const [sharing, setSharing] = useState(null) // post whose share sheet is open (phone)
  const [copied, setCopied] = useState(null) // post id that shows "link copied" (desktop)

  const list = (onShare, withSlot) =>
    posts.map((p) => (
      <HostPost key={p.id} post={p} now={now} onShare={onShare}>
        {copied === p.id && <p className="pb-1 text-xs text-neutral-500">Link copied (nothing leaves this demo).</p>}
        {withSlot && renderBelowPost ? renderBelowPost(p.url) : null}
      </HostPost>
    ))

  if (view === 'phone') {
    return (
      <PhoneFrame
        overlay={
          <>
            {sharing && (
              <ShareSheet
                post={sharing}
                onClose={() => setSharing(null)}
                onShareToConcorde={(url) => { setSharing(null); onShareToConcorde?.(url) }}
              />
            )}
            {overlay}
          </>
        }
      >
        <div className="flex shrink-0 items-center justify-between border-b border-neutral-200 px-4 py-2">
          <PictoraWordmark size={22} />
          <span className="flex gap-4 text-neutral-800"><HeartIcon size={22} /><MessageIcon size={22} /></span>
        </div>
        <div className="flex-1 overflow-y-auto" data-host-scroll>{list(setSharing, false)}</div>
        <nav className="flex shrink-0 items-center justify-around border-t border-neutral-200 bg-white py-2.5 text-neutral-800" aria-label="Pictora">
          <HomeIcon filled /><SearchIcon /><PlusIcon /><UserIcon />
        </nav>
      </PhoneFrame>
    )
  }

  const copy = (p) => {
    setCopied(p.id)
    setTimeout(() => setCopied((id) => (id === p.id ? null : id)), 2000)
  }

  return (
    <BrowserFrame address="https://pictora.example/" toolbar={browserToolbar}>
      <div className="sticky top-0 z-10 border-b border-neutral-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center gap-4 px-4 py-2">
          <PictoraWordmark />
          <span className="ml-auto hidden w-56 items-center gap-2 rounded-lg bg-neutral-100 px-3 py-1.5 text-sm text-neutral-400 sm:flex">
            <SearchIcon size={16} /> Search
          </span>
          <span className="flex gap-4 text-neutral-800"><HomeIcon filled /><PlusIcon /><HeartIcon /><UserIcon /></span>
        </div>
      </div>
      <div className="mx-auto max-w-[29.5rem] border-x border-neutral-200 bg-white">{list(copy, true)}</div>
    </BrowserFrame>
  )
}
