import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useSaved } from '../context/useSaved'
import { regionName, typeName } from '../data/tours'

export function HeartIcon({ on, size = 22 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M12 21s-8-5.2-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.8-8 11-8 11z"
        fill={on ? 'var(--red)' : 'none'}
        stroke={on ? 'var(--red)' : 'currentColor'}
        strokeWidth="2"
        strokeLinejoin="round"
      />
    </svg>
  )
}

// 이미지가 없거나 불러오지 못할 때 모든 곳에서 똑같이 쓰는 기본 이미지
export function TourImage({ tour }) {
  const [failedSrc, setFailedSrc] = useState('')
  if (tour.firstimage && tour.firstimage !== failedSrc) {
    return (
      <img
        className={tour.cpyrhtDivCd === 'Type3' ? 'img-fill img-whole' : 'img-fill'}
        src={tour.firstimage}
        alt=""
        loading="lazy"
        onError={() => setFailedSrc(tour.firstimage)}
      />
    )
  }
  return (
    <div className="img-default">
      <svg width="30" height="30" viewBox="0 0 24 24" aria-hidden="true">
        <rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke="currentColor" strokeWidth="1.8" />
        <circle cx="9" cy="10" r="1.8" fill="currentColor" />
        <path d="M4 18l5-5 4 4 3-3 4 4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      </svg>
      <span>이미지 준비 중</span>
    </div>
  )
}

export function Pills({ tour }) {
  return (
    <div className="pills">
      <span className="pill">{regionName(tour.areacode)}</span>
      <span className="pill pill-dark">{typeName(tour.contenttypeid)}</span>
    </div>
  )
}

export function TourCard({ tour }) {
  const { saved, toggle } = useSaved()
  const on = saved.includes(tour.contentid)
  return (
    <article className="card">
      <Link to={`/tour/${tour.contentid}`} className="card-link">
        <div className="card-img">
          <TourImage tour={tour} />
        </div>
        <div className="card-body">
          <Pills tour={tour} />
          <div className="card-title">{tour.title}</div>
        </div>
      </Link>
      <button
        type="button"
        className="heart-btn"
        aria-pressed={on}
        aria-label={`${tour.title} ${on ? '찜 해제' : '찜하기'}`}
        onClick={() => toggle(tour.contentid)}
      >
        <HeartIcon on={on} />
      </button>
    </article>
  )
}

export function Loading() {
  return <p className="muted" role="status">불러오는 중이에요…</p>
}

export function LoadError({ error, onRetry }) {
  return (
    <EmptyState title="정보를 불러오지 못했어요" text={error.message}>
      <button type="button" className="btn-teal" onClick={onRetry}>
        다시 시도
      </button>
    </EmptyState>
  )
}

export function EmptyState({ title, text, children }) {
  return (
    <div className="empty">
      <div className="empty-title">{title}</div>
      <p>{text}</p>
      {children}
    </div>
  )
}

export function Header() {
  const { saved } = useSaved()
  return (
    <header className="header">
      <Link to="/" className="logo">주말여행</Link>
      <nav className="header-nav" aria-label="주요 메뉴">
        <NavLink to="/" end className="nav-pill">탐색</NavLink>
        <NavLink
          to="/saved"
          className="nav-pill nav-heart"
          aria-label={saved.length > 0 ? `찜한 곳 ${saved.length}곳` : '찜한 곳'}
        >
          <HeartIcon on={saved.length > 0} size={22} />
          {saved.length > 0 && <span className="nav-count">{saved.length}</span>}
        </NavLink>
      </nav>
    </header>
  )
}

export function TabBar() {
  const { saved } = useSaved()
  return (
    <nav className="tabbar" aria-label="주요 메뉴">
      <NavLink to="/" end className="tab">
        <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeWidth="2" />
          <path d="M15.5 8.5l-2 5-5 2 2-5z" fill="currentColor" />
        </svg>
        <span>탐색</span>
      </NavLink>
      <NavLink
        to="/saved"
        className="tab tab-heart"
        aria-label={saved.length > 0 ? `찜한 곳 ${saved.length}곳` : '찜한 곳'}
      >
        <HeartIcon on={saved.length > 0} size={28} />
        {saved.length > 0 && <span className="nav-count">{saved.length}</span>}
      </NavLink>
    </nav>
  )
}
