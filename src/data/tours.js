import raw from './mockTours.json'

const asText = (v) => (typeof v === 'string' ? v : '')

// 소개글에 섞여 올 수 있는 <br> 같은 태그와 여러 칸 공백을 정리해요.
export function cleanText(v) {
  return asText(v)
    .replace(/<br\s*\/?>/gi, ' ')
    .replace(/<[^>]*>/g, '')
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ')
    .trim()
}

// http 이미지는 https 사이트(Cloudflare)에서 막힐 수 있어서 https로 바꿔요.
export function safeImageUrl(v) {
  return asText(v).trim().replace(/^http:\/\//i, 'https://')
}

// API 응답이든 샘플이든 같은 모양으로 맞춰요. 값이 비어 있어도 항상 문자열이에요.
export function normalizeTour(t) {
  return {
    ...t,
    contentid: String(t.contentid ?? ''),
    contenttypeid: String(t.contenttypeid ?? ''),
    areacode: String(t.areacode ?? ''),
    title: cleanText(t.title),
    addr1: cleanText(t.addr1),
    tel: cleanText(t.tel),
    overview: cleanText(t.overview),
    firstimage: safeImageUrl(t.firstimage),
  }
}

// 내일 한국관광공사 TourAPI(KorService2)로 바꿀 때는 이 부분만 API 응답으로 교체하면 돼요.
export const TOURS = raw.items.map(normalizeTour)

export const REGIONS = [
  { label: '전체', code: '' },
  { label: '서울', code: '1' },
  { label: '경기', code: '31' },
  { label: '강원', code: '32' },
  { label: '경북', code: '35' },
  { label: '전북', code: '37' },
  { label: '부산', code: '6' },
  { label: '제주', code: '39' },
]

export const TYPES = [
  { label: '전체', code: '' },
  { label: '관광지', code: '12' },
  { label: '문화시설', code: '14' },
  { label: '축제공연행사', code: '15' },
  { label: '음식점', code: '39' },
]

const nameOf = (list, code) => list.find((x) => x.code === code)?.label ?? ''
export const regionName = (code) => nameOf(REGIONS, code)
export const typeName = (code) => nameOf(TYPES, code)

export function findTour(id) {
  return TOURS.find((t) => t.contentid === id)
}

// 지역·분류·검색어로 거르기. 검색은 이름, 주소, 소개글을 함께 봐요.
export function filterTours({ region, type, q }) {
  const word = q.trim().toLowerCase()
  return TOURS.filter(
    (t) =>
      (!region || t.areacode === region) &&
      (!type || t.contenttypeid === type) &&
      (!word || `${t.title} ${t.addr1} ${t.overview}`.toLowerCase().includes(word)),
  )
}

// 같은 지역을 먼저, 모자라면 같은 분류로 채워요.
export function relatedTours(tour, count) {
  const others = TOURS.filter((t) => t.contentid !== tour.contentid)
  const sameArea = others.filter((t) => t.areacode === tour.areacode)
  const sameType = others.filter(
    (t) => t.areacode !== tour.areacode && t.contenttypeid === tour.contenttypeid,
  )
  return sameArea.concat(sameType).slice(0, count)
}
