import { Link } from 'react-router-dom'
import { regionName, typeName } from '../data/tours'

// [필드 이름, 화면 이름] — 분류(contenttypeid)마다 필드 이름이 달라요.
const INTRO = {
  12: [['usetime', '이용 시간'], ['useseason', '이용 시기'], ['restdate', '쉬는 날'], ['parking', '주차'], ['infocenter', '문의'], ['chkcreditcard', '신용카드'], ['chkbabycarriage', '유모차 대여'], ['chkpet', '반려동물'], ['heritage1', '세계문화유산'], ['heritage2', '세계자연유산'], ['heritage3', '세계기록유산'], ['expguide', '체험 안내'], ['expagerange', '체험 연령'], ['opendate', '개장일']],
  14: [['usetimeculture', '이용 시간'], ['restdateculture', '쉬는 날'], ['usefee', '이용 요금'], ['discountinfo', '할인'], ['parkingculture', '주차'], ['parkingfee', '주차 요금'], ['infocenterculture', '문의'], ['chkcreditcardculture', '신용카드'], ['chkbabycarriageculture', '유모차 대여'], ['chkpetculture', '반려동물'], ['spendtime', '관람 시간'], ['accomcountculture', '수용 인원'], ['scale', '규모']],
  15: [['eventstartdate', '시작일'], ['eventenddate', '종료일'], ['playtime', '공연 시간'], ['eventplace', '행사 장소'], ['program', '프로그램'], ['agelimit', '관람 연령'], ['bookingplace', '예매처'], ['usetimefestival', '이용 요금'], ['discountinfofestival', '할인'], ['sponsor1tel', '주최 연락처'], ['sponsor2tel', '주관 연락처']],
  39: [['opentimefood', '영업 시간'], ['restdatefood', '쉬는 날'], ['firstmenu', '대표 메뉴'], ['treatmenu', '취급 메뉴'], ['discountinfofood', '할인'], ['parkingfood', '주차'], ['infocenterfood', '문의'], ['chkcreditcardfood', '신용카드'], ['packing', '포장'], ['reservationfood', '예약'], ['seat', '좌석 수']],
}

const PET = [['acmpyTypeCd', '동반 구분'], ['acmpyPsblCpam', '가능 동물'], ['acmpyNeedMtr', '필요 사항'], ['etcAcmpyInfo', '기타'], ['relaPosesFclty', '구비 시설'], ['relaFrnshPrdlst', '비치 품목'], ['relaPurcPrdlst', '구매 품목'], ['relaRntlPrdlst', '렌탈 품목'], ['relaAcdntRiskMtr', '사고 대비']]

const BARRIER = [['parking', '장애인 주차'], ['parkingLocation', '주차 위치'], ['publicTransport', '대중교통'], ['publicTransportRoute', '대중교통 경로'], ['route', '접근로'], ['wheelchair', '휠체어 대여'], ['wheelchairLocation', '휠체어 대여 위치'], ['exit', '출입 통로'], ['elevator', '엘리베이터'], ['restroom', '장애인 화장실'], ['restroomLocation', '화장실 위치'], ['auditorium', '장애인 관람석'], ['room', '장애인 객실'], ['audioGuide', '오디오 가이드'], ['bigPrint', '큰 활자 홍보물'], ['braillePromotion', '점자 홍보물'], ['stroller', '유모차 대여'], ['strollerRentalLocation', '유모차 대여 위치'], ['lactationRoom', '수유실'], ['babySpareChair', '유아용 의자']]

const FLAGS = new Set(['parking', 'publicTransport', 'route', 'wheelchair', 'exit', 'elevator', 'restroom', 'auditorium', 'room', 'audioGuide', 'bigPrint', 'braillePromotion', 'stroller', 'lactationRoom', 'babySpareChair'])

// 20261231 또는 20261231000000 -> 2026.12.31
const date = (v) => (/^\d{8}/.test(v ?? '') ? `${v.slice(0, 4)}.${v.slice(4, 6)}.${v.slice(6, 8)}` : (v ?? ''))

// 값이 있는 항목만 보여 줘요.
function Rows({ rows }) {
  const shown = rows.filter(([, value]) => value)
  if (shown.length === 0) return <p className="info-empty">제공된 정보가 없어요.</p>
  return (
    <dl className="info-rows">
      {shown.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function Box({ title, children }) {
  return (
    <section>
      <h2 className="h2">{title}</h2>
      <div className="info-box">{children}</div>
    </section>
  )
}

// tour는 GET /api/tours/{contentid} 응답이에요.
export default function DetailInfo({ tour }) {
  const d = tour
  const type = tour.contenttypeid
  const introRows = (INTRO[type] ?? []).map(([key, label]) => {
    const v = d.intro?.[key]
    if (key.startsWith('heritage')) return [label, v === '1' ? '해당' : '']
    return [label, key.startsWith('event') ? date(v) : v]
  })
  const { nearby, festivals } = tour

  return (
    <>
      {d.source === 'sample' && <p className="sample-note">아래 상세 정보는 화면 확인용 예시 데이터예요. 실제 운영 시간·요금 등과 다를 수 있어요.</p>}
      {d.source === 'pending' && <p className="sample-note">상세 정보를 아직 모두 가져오지 못했어요. 잠시 뒤 다시 확인해 주세요.</p>}
      {d.source === 'tourapi' && <p className="sample-note">정보 출처: 한국관광공사. 방문 전에 운영 시간·요금을 확인해 주세요.</p>}

      <Box title="이용 안내">
        <Rows rows={introRows} />
      </Box>

      <Box title="기본 정보">
        <Rows
          rows={[
            ['주소', [tour.addr1, d.addr2].filter(Boolean).join(' ')],
            ['우편번호', d.zipcode],
            ['전화', tour.tel],
            ['홈페이지', d.homepage && <a className="info-link" href={d.homepage} target="_blank" rel="noreferrer">{d.homepage}</a>],
          ]}
        />
        <details className="info-more">
          <summary>등록 정보 보기</summary>
          <Rows
            rows={[
              ['콘텐츠 ID', tour.contentid],
              ['분류', `${typeName(type)} (${type})`],
              ['지역', regionName(tour.areacode)],
              ['좌표', tour.mapx && tour.mapy && `${tour.mapy}, ${tour.mapx}`],
              ['지역 코드', [d.lDongRegnCd, d.lDongSignguCd].filter(Boolean).join(' / ')],
              ['세부 분류', [d.lclsSystm1, d.lclsSystm2, d.lclsSystm3].filter(Boolean).join(' / ')],
              ['사진 저작권', d.cpyrhtDivCd],
              ['등록일', date(d.createdtime)],
              ['수정일', date(d.modifiedtime)],
            ]}
          />
        </details>
      </Box>

      <Box title="사진">
        {d.images?.length ? (
          <div className="gallery">
            {d.images.map((img) => (
              <figure key={img.originimgurl || img.imgname}>
                <div className="gallery-img">
                  {img.originimgurl ? (
                    <img src={img.originimgurl} alt={img.imgname} loading="lazy" />
                  ) : (
                    <div className="img-default">이미지 준비 중</div>
                  )}
                </div>
                <figcaption>{img.imgname}</figcaption>
              </figure>
            ))}
          </div>
        ) : (
          <p className="info-empty">제공된 정보가 없어요.</p>
        )}
      </Box>

      {d.info?.length > 0 && (
        <Box title="추가 안내">
          <Rows rows={d.info.map((i) => [i.infoname, i.infotext])} />
        </Box>
      )}

      <Box title="반려동물 동반">
        <Rows rows={PET.map(([key, label]) => [label, d.pet?.[key]])} />
      </Box>

      <Box title="무장애 편의">
        <Rows
          rows={BARRIER.map(([key, label]) => {
            const v = d.barrierFree?.[key]
            return [label, FLAGS.has(key) && (v === '1' || v === '0') ? (v === '1' ? '있음' : '없음') : v]
          })}
        />
      </Box>

      <Box title="내 주변 여행지 (20km)">
        {nearby.length ? (
          <ul className="info-list">
            {nearby.map((t) => (
              <li key={t.contentid}>
                <Link to={`/tour/${t.contentid}`}>
                  <span>{t.title}</span>
                  <span className="muted">{t.dist.toFixed(1)}km</span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="info-empty">20km 안에 다른 여행지가 없어요.</p>
        )}
      </Box>

      <Box title={`${regionName(tour.areacode)} 축제 일정`}>
        {festivals.length ? (
          <ul className="info-list">
            {festivals.map((t) => (
              <li key={t.contentid}>
                <Link to={`/tour/${t.contentid}`}>
                  <span>{t.title}</span>
                  <span className="muted">{date(t.eventstartdate)} ~ {date(t.eventenddate)}</span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="info-empty">예정된 축제 정보가 없어요.</p>
        )}
      </Box>
    </>
  )
}
