import { useCallback, useEffect, useMemo, useState } from 'react'
import { useApi } from '../hooks/useApi'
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
  // 서버에 확인하지 못하면 저장된 번호를 그대로 써요.
  const { data, loading } = useApi(`/api/tours?ids=${encodeURIComponent(stored.join(','))}`)
  const saved = useMemo(() => {
    if (loading || !data) return stored
    const known = new Set(data.items.map((t) => t.contentid))
    return stored.filter((id) => known.has(id))
  }, [stored, data, loading])

  const value = useMemo(() => ({ saved, toggle }), [saved, toggle])
  return <SavedContext.Provider value={value}>{children}</SavedContext.Provider>
}
