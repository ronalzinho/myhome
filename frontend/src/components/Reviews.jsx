import { useCallback, useEffect, useState } from 'react'
import { getJson, sendJson, useApi } from '../hooks/useApi'

const MAX = 200
const length = (text) => [...text.trim()].length
const when = (iso) => new Date(iso).toLocaleString('ko-KR', { dateStyle: 'medium', timeStyle: 'short' })

// 후기와 댓글을 함께 쓰는 입력 폼. 저장과 검사는 백엔드가 하고, 여기서는 안내만 해요.
function PostForm({ label, onSubmit }) {
  const [nickname, setNickname] = useState('')
  const [password, setPassword] = useState('')
  const [content, setContent] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const count = length(content)

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await onSubmit({ nickname, password, content })
      setContent('')
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <form className="post-form" onSubmit={submit}>
      <div className="post-who">
        <input aria-label="닉네임" placeholder="닉네임 (선택)" maxLength={10} value={nickname} onChange={(e) => setNickname(e.target.value)} />
        <input aria-label="비밀번호" type="password" placeholder="비밀번호 4~20자" minLength={4} maxLength={20} required autoComplete="off" value={password} onChange={(e) => setPassword(e.target.value)} />
      </div>
      <textarea aria-label={`${label} 내용`} placeholder={`${label}를 남겨 주세요`} rows={3} value={content} onChange={(e) => setContent(e.target.value)} />
      <div className="post-foot">
        <span className={count > MAX ? 'over' : 'muted'}>{count}/{MAX}</span>
        <button type="submit" className="btn-teal" disabled={busy || count === 0 || count > MAX}>{label} 올리기</button>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
    </form>
  )
}

// 후기·댓글 한 개: 수정, 삭제, 신고
function Post({ kind, post, onChanged, actions, children }) {
  const [mode, setMode] = useState('')
  const [password, setPassword] = useState('')
  const [text, setText] = useState('')
  const [message, setMessage] = useState('')

  const open = (next) => {
    setMode(mode === next ? '' : next)
    setPassword('')
    setText(next === 'edit' ? post.content : '')
    setMessage('')
  }

  const submit = async (e) => {
    e.preventDefault()
    const url = `/api/${kind}/${post.id}`
    try {
      if (mode === 'edit') await sendJson(url, 'PATCH', { password, content: text })
      if (mode === 'delete') await sendJson(`${url}/delete`, 'POST', { password })
      if (mode === 'report') await sendJson(`${url}/report`, 'POST', { reason: text })
      setMode('')
      if (mode === 'report') setMessage('신고했어요.')
      onChanged()
    } catch (err) {
      setMessage(err.message)
    }
  }

  return (
    <li className="post">
      <div className="post-head">
        <strong>{post.nickname}</strong>
        <span className="muted">{when(post.created_at)}{post.updated_at && ' (수정됨)'}</span>
      </div>
      <p className="post-text">{post.content}</p>
      <div className="post-actions">
        {actions}
        <button type="button" onClick={() => open('edit')}>수정</button>
        <button type="button" onClick={() => open('delete')}>삭제</button>
        <button type="button" onClick={() => open('report')}>신고</button>
      </div>
      {mode && (
        <form className="post-form" onSubmit={submit}>
          {mode === 'edit' && <textarea aria-label="수정할 내용" rows={3} value={text} onChange={(e) => setText(e.target.value)} />}
          {mode === 'report' && <input aria-label="신고 사유" placeholder="신고 사유" maxLength={100} required value={text} onChange={(e) => setText(e.target.value)} />}
          {mode === 'delete' && <p className="muted">삭제한 글은 화면에서 숨겨지고 서버에는 보관돼요.</p>}
          <div className="post-foot">
            {mode !== 'report' && <input aria-label="글 비밀번호" type="password" placeholder="글 비밀번호" required autoComplete="off" value={password} onChange={(e) => setPassword(e.target.value)} />}
            <button type="submit" className="btn-teal">{{ edit: '저장', delete: '삭제하기', report: '신고하기' }[mode]}</button>
          </div>
        </form>
      )}
      {message && <p className="form-error" role="status">{message}</p>}
      {children}
    </li>
  )
}

function Comments({ reviewId, onChanged }) {
  const url = `/api/reviews/${reviewId}/comments`
  const { data, error, retry } = useApi(url)
  const changed = () => {
    retry()
    onChanged()
  }
  const add = async (body) => {
    await sendJson(url, 'POST', body)
    changed()
  }

  return (
    <div className="comments">
      {error && <p className="form-error" role="alert">{error.message}</p>}
      <ul className="post-list">
        {(data?.items ?? []).map((c) => (
          <Post key={c.id} kind="comments" post={c} onChanged={changed} />
        ))}
      </ul>
      <PostForm label="댓글" onSubmit={add} />
    </div>
  )
}

export default function Reviews({ contentid }) {
  const base = `/api/tours/${encodeURIComponent(contentid)}/reviews`
  const [sort, setSort] = useState('latest')
  const [pages, setPages] = useState(1)
  const [version, setVersion] = useState(0)
  const [list, setList] = useState({ items: null, total: 0, error: '' })
  const [opened, setOpened] = useState(null)
  const { data: status } = useApi('/api/status')
  const reload = useCallback(() => setVersion((v) => v + 1), [])

  // 보고 있는 쪽까지 다시 읽어요. (쓰기·삭제·좋아요 뒤에도 같은 위치를 유지해요)
  useEffect(() => {
    const controller = new AbortController()
    const requests = Array.from({ length: pages }, (_, i) =>
      getJson(`${base}?sort=${sort}&page=${i + 1}`, controller.signal),
    )
    Promise.all(requests).then(
      (results) => {
        const unique = new Map(results.flatMap((r) => r.items).map((r) => [r.id, r]))
        setList({ items: [...unique.values()], total: results[0].total, error: '' })
      },
      (error) => {
        if (!controller.signal.aborted) setList((cur) => ({ ...cur, error: error.message }))
      },
    )
    return () => controller.abort()
  }, [base, sort, pages, version])

  const add = async (body) => {
    await sendJson(base, 'POST', body)
    setSort('latest')
    reload()
  }

  const like = async (id) => {
    try {
      await sendJson(`/api/reviews/${id}/like`, 'POST')
      reload()
    } catch (error) {
      setList((cur) => ({ ...cur, error: error.message }))
    }
  }

  const items = list.items ?? []

  return (
    <section>
      <h2 className="h2">후기 {list.items && list.total}</h2>
      {status?.storage === 'memory' && (
        <p className="sample-note review-note">지금은 임시 저장소라서 서버를 다시 켜면 후기가 사라져요.</p>
      )}
      <div className="info-box">
        <PostForm label="후기" onSubmit={add} />
        <div className="chips sort">
          {[['latest', '최신순'], ['likes', '좋아요순']].map(([value, label]) => (
            <button key={value} type="button" className="sort-btn" aria-pressed={sort === value} onClick={() => { setSort(value); setPages(1) }}>
              {label}
            </button>
          ))}
        </div>
        {list.error && <p className="form-error" role="alert">{list.error}</p>}
        {list.items && items.length === 0 && <p className="info-empty">아직 후기가 없어요. 첫 후기를 남겨 보세요.</p>}
        <ul className="post-list">
          {items.map((r) => (
            <Post
              key={r.id}
              kind="reviews"
              post={r}
              onChanged={reload}
              actions={
                <>
                  <button type="button" aria-pressed={r.liked} onClick={() => like(r.id)}>좋아요 {r.like_count}</button>
                  <button type="button" aria-expanded={opened === r.id} onClick={() => setOpened(opened === r.id ? null : r.id)}>댓글 {r.comment_count}</button>
                </>
              }
            >
              {opened === r.id && <Comments reviewId={r.id} onChanged={reload} />}
            </Post>
          ))}
        </ul>
        {items.length < list.total && (
          <button type="button" className="btn-teal" onClick={() => setPages((p) => p + 1)}>더 보기</button>
        )}
      </div>
    </section>
  )
}
