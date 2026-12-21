import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { EmptyState, HeartIcon, Pills, TourCard, TourImage } from '../components/Parts'
import { useSaved } from '../context/useSaved'
import { findTour, relatedTours } from '../data/tours'
import { useTitle } from '../hooks/useTitle'

export default function DetailPage() {
  const { id } = useParams()
  const { saved, toggle } = useSaved()
  const tour = findTour(id)
  useTitle(tour ? tour.title : '여행지를 찾을 수 없어요')
  const navigate = useNavigate()
  const { key } = useLocation()
  // 목록에서 왔으면 이전 화면(필터 유지)으로, 주소로 바로 들어왔으면 첫 화면으로 가요.
  const goBack = () => (key === 'default' ? navigate('/') : navigate(-1))

  if (!tour) {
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

      <section>
        <h2 className="h2">함께 둘러볼 만한 곳</h2>
        <div className="grid related">
          {relatedTours(tour, 3).map((t) => (
            <TourCard key={t.contentid} tour={t} />
          ))}
        </div>
      </section>
    </main>
  )
}
