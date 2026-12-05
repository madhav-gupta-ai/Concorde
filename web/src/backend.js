// One place that decides whether the backend is used. The backend is probed once; if it is not
// running (or VITE_USE_FIXTURES=1), every caller falls back to the files in contracts/fixtures.
const fixturesOnly = import.meta.env.VITE_USE_FIXTURES === '1'

const backendUp = fixturesOnly
  ? Promise.resolve(false)
  : fetch('/api/health').then((r) => r.ok).catch(() => false)

// Returns the parsed JSON, or null when the backend is not available.
export async function apiGet(path) {
  if (!(await backendUp)) return null
  try {
    const res = await fetch(path)
    return res.ok ? await res.json() : null
  } catch {
    return null
  }
}
