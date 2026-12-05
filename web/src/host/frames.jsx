// Device chrome for the two views. Both are plain boxes: the host feed scrolls inside them.

// `toolbar` is drawn at the right end of the browser's bar, where extension icons live.
export function BrowserFrame({ address, toolbar, children }) {
  return (
    <div className="overflow-hidden rounded-xl border border-neutral-300 bg-white shadow-lg">
      <div className="relative z-20 flex items-center gap-3 border-b border-neutral-300 bg-neutral-200 px-3 py-2">
        <span className="flex gap-1.5" aria-hidden="true">
          <span className="h-3 w-3 rounded-full bg-neutral-400" />
          <span className="h-3 w-3 rounded-full bg-neutral-400" />
          <span className="h-3 w-3 rounded-full bg-neutral-400" />
        </span>
        <span className="flex-1 truncate rounded-md bg-white px-3 py-1 text-xs text-neutral-600">{address}</span>
        {toolbar}
      </div>
      <div className="h-[min(48rem,calc(100vh-15rem))] min-h-96 overflow-y-auto bg-neutral-50" data-host-scroll>
        {children}
      </div>
    </div>
  )
}

// `overlay` is drawn over the whole screen (share sheet, or a sheet another app opens).
export function PhoneFrame({ children, overlay }) {
  return (
    <div className="mx-auto w-[24.5rem] max-w-full rounded-[3rem] bg-neutral-900 p-3 shadow-2xl">
      <div className="relative flex h-[min(49rem,calc(100vh-14rem))] min-h-[30rem] flex-col overflow-hidden rounded-[2.3rem] bg-white">
        <div className="flex shrink-0 items-center justify-between bg-white px-7 pb-1 pt-2.5 text-xs font-semibold text-neutral-900" aria-hidden="true">
          <span>9:41</span>
          <span className="h-5 w-24 rounded-full bg-neutral-900" />
          <span className="flex items-center gap-1">
            <span className="h-2.5 w-4 rounded-sm border border-neutral-900"><span className="block h-full w-3/4 bg-neutral-900" /></span>
          </span>
        </div>
        {children}
        {overlay}
      </div>
    </div>
  )
}
