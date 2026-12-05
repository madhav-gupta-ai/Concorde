// The host platform's own data: Pictora's feed. The Concorde layer does not use this file,
// it has its own data path in concorde/data.js.
import { apiGet } from './backend'

export async function loadFeed() {
  const feed = await apiGet('/api/feed')
  if (feed) return { feed, source: 'api' }
  const fixture = await import('../../contracts/fixtures/feed.example.json')
  return { feed: fixture.default, source: 'fixtures' }
}
