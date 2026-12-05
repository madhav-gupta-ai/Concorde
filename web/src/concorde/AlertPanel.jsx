import { useEffect, useState } from 'react'
import { ConcordeMark } from './brand'
import { loadAlerts } from './data'

const time = (iso) => iso.slice(11, 16)

// A campaign alert is what the authority receives from Concorde. It describes a pattern and
// never names accounts.
function Alert({ alert }) {
  return (
    <article className="rounded-lg border border-amber-300 bg-amber-50 p-3" data-concorde-alert>
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-xs font-bold uppercase tracking-wide text-amber-900">Campaign alert</h3>
        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] text-amber-800">
          {alert.source === 'mock' ? 'mocked detector' : 'simple rule: same text, same minutes'}
        </span>
      </div>
      <p className="mt-1.5 font-semibold leading-snug text-stone-900">“{alert.narrative}”</p>
      <p className="mt-1 text-sm leading-snug text-stone-700">{alert.summary}</p>
      <dl className="mt-3 space-y-1 text-xs text-stone-700">
        <div><dt className="inline font-semibold">When: </dt><dd className="inline">{time(alert.window_start)}–{time(alert.window_end)} UTC</dd></div>
        <div><dt className="inline font-semibold">Seen by Concorde: </dt><dd className="inline">{alert.account_count} accounts, {alert.post_count} posts</dd></div>
        {alert.shared_domain && (
          <div><dt className="inline font-semibold">Shared link: </dt><dd className="inline">{alert.shared_domain}</dd></div>
        )}
        <div><dt className="inline font-semibold">Accounts named: </dt><dd className="inline font-semibold text-emerald-800">none</dd></div>
      </dl>
    </article>
  )
}

export default function AlertPanel() {
  const [alerts, setAlerts] = useState(null)
  useEffect(() => {
    loadAlerts().then(setAlerts).catch(() => setAlerts([]))
  }, [])

  return (
    <section className="overflow-hidden rounded-xl border-2 border-indigo-600 bg-white" aria-label="Alerts for the authority">
      <header className="bg-indigo-700 px-3 py-2 text-white">
        <div className="flex items-center gap-2">
          <ConcordeMark size={18} />
          <h2 className="text-sm font-extrabold tracking-tight">Concorde · for the authority</h2>
        </div>
        <p className="mt-0.5 text-[11px] leading-snug text-indigo-100">
          What the election authority receives. Users of Pictora do not see this panel.
        </p>
      </header>
      <div className="space-y-2 p-2.5">
        {alerts === null && <p className="text-xs text-stone-500">Loading…</p>}
        {alerts?.length === 0 && <p className="text-xs text-stone-500">No campaign pattern detected.</p>}
        {alerts?.map((a) => <Alert key={a.id} alert={a} />)}
        <p className="text-[11px] leading-snug text-stone-600">
          An alert describes a <b>pattern</b>, not accounts: it lists no individuals and does not judge intent.
          Concorde sees only the posts its own users shared, so the real size may be larger.
        </p>
      </div>
    </section>
  )
}
