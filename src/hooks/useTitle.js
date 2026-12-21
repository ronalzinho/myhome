import { useEffect } from 'react'

// 화면마다 브라우저 탭 제목을 바꿔요.
export function useTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} · 주말여행` : '주말여행'
  }, [title])
}
