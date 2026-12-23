import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import DetailInfo from '../components/DetailInfo'
import Reviews from '../components/Reviews'
import { EmptyState, HeartIcon, LoadError, Loading, Pills, TourCard, TourImage } from '../components/Parts'
import { useSaved } from '../context/useSaved'
import { useApi } from '../hooks/useApi'
import { useTitle } from '../hooks/useTitle'

export default function DetailPage() {
  const { id } = useParams()
  const { saved, toggle } = useSaved()
  const url = `/api/tours/${encodeURIComponent(id)}`
  const { data, error, loading, retry } = useApi(url)
  const { data: related } = useApi(`${url}/related?count=3`)
  // 다른 여행지로 넘어가는 중에는 이전 여행지를 보여 주지 않아요.
  const tour = data?.contentid === id ? data : null
  useTitle(tour?.title ?? '')
  const navigate = useNavigate()
  const { key } = useLocation()
  // 목록에서 왔으면 이전 화면(필터 유지)으로, 주소로 바로 들어왔으면 첫 화면으로 가요.
  const goBack = () => (key === 'default' ? navigate('/') : navigate(-1))

  if (!tour) {
    if (loading) return <main className="main"><Loading /></main>
    if (error && error.status !== 404) {
      return <main className="main"><LoadError error={error} onRetry={retry} /></main>
    }
    return (
      <main className="main">
        <EmptyState title="여행지를 찾을 수 없어요" text="목록으로 돌아가 다른 여행지를 골라 보세요.">
          <Link to="/" className="btn-teal">목록으로</Link>
        </EmptyState>
      </main>
    )
  }

  const on = saved.includes(tour.contentid)

  return (
    <main className="main detail">
      <button type="button" className="back" onClick={goBack}>
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        목록으로
      </button>

      <div className="detail-top">
        <div className="detail-img">
          <TourImage tour={tour} />
        </div>
        <div className="detail-info">
          <Pills tour={tour} />
          <h1 className="detail-title">{tour.title}</h1>
          <p className="detail-text">{tour.overview}</p>
          <dl className="facts">
            <dt>위치</dt>
            <dd>{tour.addr1}</dd>
            <dt>전화</dt>
            <dd>{tour.tel || <span className="muted">전화번호 정보 없음</span>}</dd>
          </dl>
          <button type="button" className={on ? 'btn-save on' : 'btn-save'} aria-pressed={on} onClick={() => toggle(tour.contentid)}>
            <HeartIcon on={on} size={20} />
            {on ? '찜 해제' : '찜하기'}
          </button>
        </div>
      </div>

      <DetailInfo key={tour.contentid} tour={tour} />

      <Reviews key={`reviews-${tour.contentid}`} contentid={tour.contentid} />

      <section>
        <h2 className="h2">함께 둘러볼 만한 곳</h2>
        <div className="grid related">
          {(related?.items ?? []).map((t) => (
            <TourCard key={t.contentid} tour={t} />
          ))}
        </div>
      </section>
    </main>
  )
}
