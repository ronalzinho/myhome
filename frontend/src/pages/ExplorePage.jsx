import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { EmptyState, LoadError, Loading, TourCard } from '../components/Parts'
import { REGIONS, TYPES } from '../data/tours'
import { useApi } from '../hooks/useApi'
import { useTitle } from '../hooks/useTitle'

function Chips({ list, value, onPick }) {
  return list.map((c) => (
    <button
      key={c.code}
      type="button"
      className="chip"
      aria-pressed={value === c.code}
      onClick={() => onPick(c.code)}
    >
      {c.label}
    </button>
  ))
}

export default function ExplorePage() {
  useTitle('')
  // 필터와 검색어를 주소에 담아 두면, 상세에서 돌아와도 그대로 유지돼요.
  const [params, setParams] = useSearchParams()
  const region = params.get('region') ?? ''
  const type = params.get('type') ?? ''
  // 입력칸은 자기 상태로 바로 반응하고, 주소에는 잠깐 쉬었다가 반영해요. (한글 입력이 끊기지 않게)
  const [text, setText] = useState(params.get('q') ?? '')

  const update = (key, value) => {
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev)
        if (value) next.set(key, value)
        else next.delete(key)
        // 조건이 바뀌면 처음 개수부터 다시 보여 줘요.
        if (key !== 'n' && next.get(key) !== prev.get(key)) next.delete('n')
        return next
      },
      { replace: true },
    )
  }

  useEffect(() => {
    // 검색어가 그대로면 주소를 다시 쓰지 않아요. (그사이 누른 '더 보기'가 지워지지 않게)
    if (text.trim() === (params.get('q') ?? '')) return undefined
    const timer = setTimeout(() => update('q', text.trim()), 250)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text])

  const size = Number(params.get('n')) || 24
  const query = new URLSearchParams({ region, type, q: params.get('q') ?? '', size })
  const { data, error, retry } = useApi(`/api/tours?${query}`)
  const shown = data?.items ?? []

  const reset = () => {
    setText('')
    setParams({}, { replace: true })
  }

  // 검색 버튼이나 엔터를 누르면 키보드를 닫아요. (이미 입력하는 동안 바로 걸러져요)
  const submit = (e) => {
    e.preventDefault()
    document.activeElement?.blur()
  }

  return (
    <>
      <section className="hero">
        <h1 className="display">
          이번 주말,<br />어디 갈까요?
        </h1>
        <p className="hero-text">
          정부가 지원하는 국내 여행 정보를 한곳에 모았어요. 둘이 갈 만한 곳을 골라 하트로 담아 두세요.
        </p>
        <form className="search" onSubmit={submit}>
          <label htmlFor="q" className="sr-only">여행지 검색</label>
          <input
            id="q"
            type="search"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="여행지 이름이나 키워드"
          />
          <button type="submit" className="btn-dark">검색</button>
        </form>
        <div className="hills" aria-hidden="true" />
      </section>

      <section className="filters" aria-label="필터">
        <div className="filter-row">
          <span className="filter-label">지역</span>
          <div className="chips swipe">
            <Chips list={REGIONS} value={region} onPick={(c) => update('region', c)} />
          </div>
        </div>
        <div className="filter-row">
          <span className="filter-label">분류</span>
          <div className="chips swipe">
            <Chips list={TYPES} value={type} onPick={(c) => update('type', c)} />
          </div>
        </div>
      </section>

      <main className="main">
        <div className="list-head">
          <h2 className="h2">주말 여행지</h2>
          <div className="count" aria-live="polite">{data ? `${data.total}곳` : ''}</div>
        </div>
        {error ? (
          <LoadError error={error} onRetry={retry} />
        ) : !data ? (
          <Loading />
        ) : shown.length > 0 ? (
          <div className="grid">
            {shown.map((t) => (
              <TourCard key={t.contentid} tour={t} />
            ))}
          </div>
        ) : (
          <EmptyState title="조건에 맞는 여행지가 없어요" text="검색어를 줄이거나 다른 지역·분류를 골라 보세요.">
            <button type="button" className="btn-teal" onClick={reset}>
              필터 초기화
            </button>
          </EmptyState>
        )}
        {!error && data && shown.length < data.total && (
          <button type="button" className="btn-teal" onClick={() => update('n', String(size + 24))}>
            더 보기
          </button>
        )}
      </main>
    </>
  )
}
