import { CopyIcon, LinkIcon, MessageIcon, NoteIcon, UserIcon } from './icons'

// The phone's share sheet. "Concorde" is one target among others, the way any installed app
// shows up in a share menu. It receives the post URL and nothing else.
export default function ShareSheet({ post, onClose, onShareToConcorde }) {
  const targets = [
    { id: 'message', label: 'Message', icon: <MessageIcon />, tone: 'bg-emerald-500 text-white' },
    { id: 'copy', label: 'Copy link', icon: <CopyIcon />, tone: 'bg-neutral-200 text-neutral-800' },
    { id: 'contact', label: 'Contacts', icon: <UserIcon />, tone: 'bg-sky-500 text-white' },
    { id: 'notes', label: 'Notepad', icon: <NoteIcon />, tone: 'bg-amber-400 text-neutral-900' },
  ]

  return (
    <div className="absolute inset-0 z-20 flex flex-col justify-end" role="dialog" aria-label="Share">
      <button type="button" aria-label="Close share sheet" onClick={onClose} className="absolute inset-0 animate-fade-in bg-black/40" />
      <div className="relative animate-sheet-up rounded-t-2xl bg-white px-4 pb-6 pt-2 shadow-2xl">
        <div className="mx-auto mb-3 h-1 w-10 rounded-full bg-neutral-300" />
        <p className="text-center text-sm font-semibold text-neutral-900">Share</p>
        <p className="mt-1 flex items-center justify-center gap-1.5 text-xs text-neutral-500">
          <LinkIcon size={14} />
          <span className="truncate">{post.url.replace(/^https?:\/\//, '')}</span>
        </p>

        <div className="mt-4 grid grid-cols-5 gap-1 text-center">
          <button
            type="button"
            data-share-target="concorde"
            onClick={() => onShareToConcorde(post.url)}
            className="flex flex-col items-center gap-1.5 rounded-lg py-1 hover:bg-neutral-100"
          >
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-700 text-xl font-extrabold text-white">C</span>
            <span className="text-[11px] font-medium text-neutral-800">Concorde</span>
          </button>
          {targets.map((t) => (
            <button
              key={t.id}
              type="button"
              data-share-target={t.id}
              onClick={onClose}
              className="flex flex-col items-center gap-1.5 rounded-lg py-1 hover:bg-neutral-100"
            >
              <span className={`flex h-12 w-12 items-center justify-center rounded-2xl ${t.tone}`}>{t.icon}</span>
              <span className="text-[11px] text-neutral-700">{t.label}</span>
            </button>
          ))}
        </div>

        <button type="button" onClick={onClose} className="mt-4 w-full rounded-xl bg-neutral-100 py-2.5 text-sm font-medium text-neutral-800 hover:bg-neutral-200">
          Cancel
        </button>
      </div>
    </div>
  )
}
