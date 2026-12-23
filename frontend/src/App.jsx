import { useEffect } from 'react'
import { Route, Routes, useLocation } from 'react-router-dom'
import { Header, TabBar } from './components/Parts'
import DetailPage from './pages/DetailPage'
import ExplorePage from './pages/ExplorePage'
import SavedPage from './pages/SavedPage'

function App() {
  const { pathname } = useLocation()
  const isDetail = pathname.startsWith('/tour/')

  // 다른 화면으로 이동하면 맨 위에서 시작해요. (필터만 바뀔 때는 그대로)
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  return (
    <div className={isDetail ? 'app is-detail' : 'app'}>
      <Header />
      <Routes>
        <Route path="/" element={<ExplorePage />} />
        <Route path="/tour/:id" element={<DetailPage />} />
        <Route path="/saved" element={<SavedPage />} />
        <Route path="*" element={<ExplorePage />} />
      </Routes>
      <TabBar />
    </div>
  )
}

export default App
