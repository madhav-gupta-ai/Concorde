// Icons of the fictional host app, drawn for this demo. None is taken from a real platform.
function Icon({ children, size = 24, filled = false, className = '' }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill={filled ? 'currentColor' : 'none'}
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={className}
    >
      {children}
    </svg>
  )
}

export const HeartIcon = (p) => (
  <Icon {...p}><path d="M12 20.5s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7.6a4.3 4.3 0 0 1 7.5 2.7c0 5.6-7.5 10.2-7.5 10.2z" /></Icon>
)
export const CommentIcon = (p) => (
  <Icon {...p}><path d="M4.5 5.5h15v10.5h-8l-4.5 3.5v-3.5h-2.500z" /></Icon>
)
export const ShareIcon = (p) => (
  <Icon {...p}>
    <path d="M12 15V3.500" /><path d="M7.500 7.500 12 3l4.500 4.500" /><path d="M5 12v7.500h14V12" />
  </Icon>
)
export const BookmarkIcon = (p) => (
  <Icon {...p}><path d="M6.500 4h11v16.500l-5.500-4.500-5.500 4.500z" /></Icon>
)
export const MoreIcon = (p) => (
  <Icon {...p} filled>
    <circle cx="5.500" cy="12" r="1.300" /><circle cx="12" cy="12" r="1.300" /><circle cx="18.500" cy="12" r="1.300" />
  </Icon>
)
export const HomeIcon = (p) => (
  <Icon {...p}><path d="M4 11 12 4l8 7v9h-5.500v-5.500h-5V20H4z" /></Icon>
)
export const SearchIcon = (p) => (
  <Icon {...p}><circle cx="10.500" cy="10.500" r="6" /><path d="m15 15 5 5" /></Icon>
)
export const PlusIcon = (p) => (
  <Icon {...p}><rect x="4" y="4" width="16" height="16" rx="4" /><path d="M12 8.500v7M8.500 12h7" /></Icon>
)
export const UserIcon = (p) => (
  <Icon {...p}><circle cx="12" cy="8.500" r="3.700" /><path d="M4.500 20c1-3.700 4-5.500 7.500-5.500s6.500 1.800 7.500 5.500" /></Icon>
)
export const LinkIcon = (p) => (
  <Icon {...p}>
    <path d="M10 14a4 4 0 0 0 5.700 0l3-3a4 4 0 0 0-5.700-5.700l-1 1" />
    <path d="M14 10a4 4 0 0 0-5.700 0l-3 3a4 4 0 0 0 5.700 5.700l1-1" />
  </Icon>
)
export const MessageIcon = (p) => (
  <Icon {...p}><path d="M4 6.500h16v11H4z" /><path d="m4 7.500 8 6 8-6" /></Icon>
)
export const CopyIcon = (p) => (
  <Icon {...p}><rect x="8.500" y="8.500" width="11" height="11" rx="2" /><path d="M15.500 5h-9A1.500 1.500 0 0 0 5 6.500v9" /></Icon>
)
export const NoteIcon = (p) => (
  <Icon {...p}><path d="M6 4h8l4 4v12H6z" /><path d="M9.500 12h5M9.500 15.500h5" /></Icon>
)
export const DesktopIcon = (p) => (
  <Icon {...p}><rect x="3" y="4.500" width="18" height="12" rx="1.500" /><path d="M9 20h6M12 16.500V20" /></Icon>
)
export const PhoneIcon = (p) => (
  <Icon {...p}><rect x="7" y="3" width="10" height="18" rx="2.500" /><path d="M11 18h2" /></Icon>
)

// Invented wordmark: a sun over a horizon inside a ring, next to the name.
export function PictoraMark({ size = 26 }) {
  return (
    <svg viewBox="0 0 32 32" width={size} height={size} aria-hidden="true">
      <circle cx="16" cy="16" r="14" fill="#fb7185" />
      <path d="M2.500 19.500a14 14 0 0 0 27 0z" fill="#7c3aed" />
      <circle cx="16" cy="14" r="5" fill="#fef3c7" />
      <path d="M2.500 19.500h27" stroke="#fff" strokeWidth="1.500" />
    </svg>
  )
}

export function PictoraWordmark({ size = 26 }) {
  return (
    <span className="flex items-center gap-2">
      <PictoraMark size={size} />
      <span className="font-serif text-2xl font-semibold italic tracking-tight text-neutral-900">Pictora</span>
    </span>
  )
}
