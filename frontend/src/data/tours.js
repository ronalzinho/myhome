// 여행지 데이터는 백엔드(/api/tours)에서 받아요. 여기에는 화면에 쓰는 코드와 이름만 둬요.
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
