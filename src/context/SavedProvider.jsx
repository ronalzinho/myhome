import { useCallback, useEffect, useMemo, useState } from 'react'
import { findTour } from '../data/tours'
import { SavedContext } from './useSaved'

const KEY = 'myhome.saved'

function read() {
  try {
    const value = JSON.parse(localStorage.getItem(KEY))
    return Array.isArray(value) ? value : []
  } catch {
    return []
  }
}

// 찜한 여행지의 contentid 목록을 브라우저(localStorage)에 저장해요.
export function SavedProvider({ children }) {
  const [stored, setStored] = useState(read)

  useEffect(() => {
    localStorage.setItem(KEY, JSON.stringify(stored))
  }, [stored])

  const toggle = useCallback((id) => {
    setStored((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]))
  }, [])

  // 데이터에 없는 번호(예: 데이터가 바뀐 뒤 남은 옛 번호)는 개수에서 빼요.
  const saved = useMemo(() => stored.filter((id) => findTour(id)), [stored])

  const value = useMemo(() => ({ saved, toggle }), [saved, toggle])
  return <SavedContext.Provider value={value}>{children}</SavedContext.Provider>
}
