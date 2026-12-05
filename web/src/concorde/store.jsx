import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { loadNoteIndex } from './data'

// State of the Concorde layer. The extension switch, the user's own ratings and the notes they
// wrote live here, in memory only: nothing is sent anywhere and a reload clears it.
const Ctx = createContext(null)

export function ConcordeProvider({ children }) {
  const [enabled, setEnabled] = useState(false) // desktop extension on/off
  const [list, setList] = useState(null) // { index: Map(url -> { link, notes }), meta, source }
  const [ratings, setRatings] = useState({}) // note id -> 'helpful' | 'not'
  const [myNotes, setMyNotes] = useState({}) // post url -> notes written in this browser

  useEffect(() => {
    loadNoteIndex().then(setList).catch(() => setList({ index: new Map(), meta: null, source: 'error' }))
  }, [])

  const value = useMemo(
    () => ({
      enabled,
      setEnabled,
      index: list?.index ?? null,
      meta: list?.meta ?? null,
      ratings,
      rate: (id, value) => setRatings((r) => ({ ...r, [id]: value })),
      myNotes,
      addNote: (url, text) =>
        setMyNotes((m) => {
          const mine = m[url] ?? []
          return { ...m, [url]: [...mine, { id: `mine-${url}-${mine.length + 1}`, text, mine: true }] }
        }),
    }),
    [enabled, list, ratings, myNotes],
  )

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export const useConcorde = () => useContext(Ctx)
