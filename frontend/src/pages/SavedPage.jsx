import { Link } from 'react-router-dom'
import { EmptyState, LoadError, Loading, TourCard } from '../components/Parts'
import { useSaved } from '../context/useSaved'
import { useApi } from '../hooks/useApi'
import { useTitle } from '../hooks/useTitle'

export default function SavedPage() {
  useTitle('찜한 곳')
  const { saved } = useSaved()
  const { data, error, retry } = useApi(`/api/tours?ids=${encodeURIComponent(saved.join(','))}`)
  const items = (data?.items ?? []).filter((t) => saved.includes(t.contentid))

  return (
    <main className="main">
      <div className="list-head">
        <h1 className="h1">내가 찜한 여행지</h1>
        <div className="count">{items.length}곳</div>
      </div>
      {error ? (
        <LoadError error={error} onRetry={retry} />
      ) : !data ? (
        <Loading />
      ) : items.length > 0 ? (
        <>
          <div className="grid">
            {items.map((t) => (
              <TourCard key={t.contentid} tour={t} />
            ))}
          </div>
          <p className="note">찜한 곳은 이 브라우저에 저장돼요. 다른 기기나 브라우저에서는 보이지 않아요.</p>
        </>
      ) : (
        <EmptyState title="아직 찜한 곳이 없어요" text="마음에 드는 여행지의 하트를 눌러 담아 보세요.">
          <Link to="/" className="btn-teal">전체 여행지 보기</Link>
        </EmptyState>
      )}
    </main>
  )
}
