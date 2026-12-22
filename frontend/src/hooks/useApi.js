import { useCallback, useEffect, useState } from 'react'

async function read(res) {
  const body = await res.json().catch(() => null)
  if (!res.ok || !body) {
    const error = new Error(body?.message ?? '서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.')
    error.status = res.status
    throw error
  }
  return body
}

export async function getJson(url, signal) {
  return read(await fetch(url, { signal }))
}

export async function sendJson(url, method, body) {
  const init = { method }
  if (body) Object.assign(init, { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  return read(await fetch(url, init))
}

// url이 바뀌면 다시 불러와요. 새 응답이 오기 전까지 data는 이전 값이고 loading이 true예요.
export function useApi(url) {
  const [state, setState] = useState({ key: '', data: null, error: null })
  const [attempt, setAttempt] = useState(0)
  const key = `${attempt} ${url}`

  useEffect(() => {
    const controller = new AbortController()
    getJson(url, controller.signal).then(
      (data) => setState({ key, data, error: null }),
      (error) => {
        if (!controller.signal.aborted) setState({ key, data: null, error })
      },
    )
    return () => controller.abort()
  }, [url, key])

  const retry = useCallback(() => setAttempt((n) => n + 1), [])
  const loading = state.key !== key
  return { data: state.data, error: loading ? null : state.error, loading, retry }
}
