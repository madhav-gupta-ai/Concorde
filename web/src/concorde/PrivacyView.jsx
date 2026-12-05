// Static for now: the numbers are illustrative, not computed. Piece 3 will feed this view.
export default function PrivacyView() {
  return (
    <div className="space-y-4">
      <section className="rounded-xl border border-stone-200 bg-white p-4">
        <h2 className="font-bold text-stone-900">What can be seen about one person</h2>
        <p className="mt-1 text-sm text-stone-600">
          To know which notes bridge camps, the model needs a rough sense of where each rater stands. That
          number is a political profile. In Concorde it stays on the rater's device.
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
            <p className="text-xs font-semibold text-emerald-900">What a participant sees of the token</p>
            <code className="mt-2 block rounded bg-white px-2 py-1.5 text-sm">[ 3.71, −0.42, 1.18, −2.06, … ]</code>
            <p className="mt-2 text-xs text-stone-600">A noisy sum of many people's contributions.</p>
          </div>
          <div className="rounded-lg border border-red-200 bg-red-50 p-3">
            <p className="text-xs font-semibold text-red-900">What anyone can compute where ratings are public</p>
            <code className="mt-2 block rounded bg-white px-2 py-1.5 text-sm">@anna_k: f = −0.91</code>
            <p className="mt-2 text-xs text-stone-600">One person's viewpoint number.</p>
          </div>
        </div>
        <p className="mt-3 text-xs text-stone-400">Illustrative values, not computed by this demo.</p>
      </section>

      <section className="rounded-xl border border-stone-200 bg-white p-4 text-sm text-stone-700">
        <h2 className="font-bold text-stone-900">What this demo does not claim</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>The feed runs on a few thousand simulated users. At that size it has no strong privacy guarantee.</li>
          <li>There is no real network here. The token is simulated inside one program.</li>
          <li>The guarantee covers the viewpoint model only. Credibility signals and the campaign alert use public behaviour.</li>
        </ul>
      </section>
    </div>
  )
}
