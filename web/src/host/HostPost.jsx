import { Children, useState } from 'react'
import { BookmarkIcon, CommentIcon, HeartIcon, LinkIcon, MoreIcon, ShareIcon } from './icons'

const AVATAR_COLORS = ['#0f766e', '#b45309', '#7c3aed', '#be123c', '#1d4ed8', '#4d7c0f', '#a21caf', '#334155']

function avatarColor(id) {
  let h = 0
  for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) % 997
  return AVATAR_COLORS[h % AVATAR_COLORS.length]
}

function initials(name) {
  return name.split(/\s+/).slice(0, 2).map((w) => w[0]).join('').toUpperCase()
}

export function relativeTime(iso, nowIso) {
  const minutes = Math.max(0, Math.round((new Date(nowIso) - new Date(iso)) / 60000))
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  return `${Math.floor(hours / 24)} d ago`
}

// A post of the host platform. It knows nothing about notes: whatever a layer wants to put
// under the post arrives as `children`.
export default function HostPost({ post, now, onShare, children }) {
  const [liked, setLiked] = useState(false)
  const [saved, setSaved] = useState(false)
  const username = post.author.handle.replace(/^@/, '')
  // A reel (a short looping animation that stands in for a video) is taller than a picture.
  const reel = post.image?.startsWith('/reels/')

  return (
    <article className="border-b border-neutral-200 bg-white pb-3" data-post-url={post.url}>
      <header className="flex items-center gap-3 px-3 py-2.5">
        <span
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-xs font-semibold text-white"
          style={{ backgroundColor: avatarColor(post.author.id) }}
          aria-hidden="true"
        >
          {initials(post.author.display_name)}
        </span>
        <div className="min-w-0 flex-1 leading-tight">
          <p className="truncate text-sm font-semibold text-neutral-900">{username}</p>
          <p className="truncate text-xs text-neutral-500">{post.author.display_name}</p>
        </div>
        <span className="text-neutral-500"><MoreIcon size={20} /></span>
      </header>

      {post.image ? (
        <img
          src={post.image}
          alt={`${reel ? 'Reel' : 'Image'} posted by ${username}`}
          className={`block w-full bg-neutral-100 object-cover ${reel ? 'aspect-[4/5]' : 'aspect-square'}`}
          loading="lazy"
        />
      ) : (
        <div className="aspect-square w-full bg-neutral-100" />
      )}

      <div className="flex items-center gap-4 px-3 pt-2.5 text-neutral-800">
        <button
          type="button"
          onClick={() => setLiked(!liked)}
          aria-label="Like"
          aria-pressed={liked}
          className={liked ? 'text-rose-600' : 'hover:text-neutral-500'}
        >
          <HeartIcon filled={liked} />
        </button>
        <button type="button" aria-label="Comment" className="hover:text-neutral-500"><CommentIcon /></button>
        <button type="button" onClick={() => onShare?.(post)} aria-label="Share" className="hover:text-neutral-500">
          <ShareIcon />
        </button>
        <button
          type="button"
          onClick={() => setSaved(!saved)}
          aria-label="Save"
          aria-pressed={saved}
          className="ml-auto hover:text-neutral-500"
        >
          <BookmarkIcon filled={saved} />
        </button>
      </div>

      <p className="px-3 pt-2 text-sm leading-snug text-neutral-900">
        <span className="font-semibold">{username}</span> {post.text}
      </p>

      {post.link && (
        <div className="mx-3 mt-2 flex items-center gap-2.5 rounded-lg border border-neutral-200 bg-neutral-50 px-3 py-2">
          <span className="shrink-0 text-neutral-500"><LinkIcon size={18} /></span>
          <div className="min-w-0 leading-tight">
            <p className="truncate text-sm font-medium text-neutral-900">{post.link.title}</p>
            <p className="truncate text-xs text-neutral-500">{post.link.domain}</p>
          </div>
        </div>
      )}

      <p className="px-3 pt-2 text-[11px] uppercase tracking-wide text-neutral-400">
        <time dateTime={post.created_at}>{relativeTime(post.created_at, now)}</time>
        {post.machine_written && <span className="normal-case"> · machine-written</span>}
      </p>

      {Children.toArray(children).length > 0 && <div className="px-3 pt-3">{children}</div>}
    </article>
  )
}
