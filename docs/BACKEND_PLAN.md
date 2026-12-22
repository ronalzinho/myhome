# [기획서] 주말여행 백엔드 (FastAPI + Supabase)

작성일: 2026-12-22 · 상태: 여행지·후기·댓글·신고·관리자 API와 화면 구현. Supabase 적용, TourAPI 동기화, CORS 완료. 배포는 남음

## 1. 목표
- 지금 프론트엔드의 샘플 데이터(`mockTours.json`)를 **FastAPI 백엔드 API**로 바꾼다.
- 여행지마다 **로그인 없는 익명 후기 게시판**을 붙인다.
- 응답 필드 이름과 코드는 프론트가 지금 쓰는 모양에 맞춘다.

## 2. 결정한 것

| 항목 | 결정 |
|---|---|
| 게시판 | 여행지 후기만 (별도 자유 게시판 없음) |
| 부가 기능 | 댓글, 좋아요, 신고·관리자 삭제, 도배 방지 |
| 수정·삭제 | 작성할 때 정한 글 비밀번호 |
| DB | Supabase (PostgreSQL) |
| 서버 | Python FastAPI |

**후기 규칙:** 빈 후기 거절(공백만 있어도 빈 것), 200자 초과 거절, 저장은 백엔드에서만.

## 3. 구조

```
React (Cloudflare) ──/api──> FastAPI ──> Supabase (tours, reviews, comments ...)
                                   └───> 한국관광공사 TourAPI (동기화할 때만)
```

- 프론트는 Supabase에 직접 접속하지 않는다. Supabase 키도 프론트에 두지 않는다.
- 모든 테이블에 RLS를 켜고 **정책은 만들지 않는다**. 공개 키로는 읽기·쓰기가 안 되고, 백엔드의 secret key(service_role)만 접근한다.
- 찜하기는 지금처럼 브라우저(localStorage)에 둔다.

## 4. 여행지 데이터

### 4.1 프론트에 맞춘 응답 모양

| 필드 | 타입 | 화면에서 쓰는 곳 |
|---|---|---|
| `contentid` | 문자열 | 상세 주소, 찜 |
| `contenttypeid` | 문자열 (12, 14, 15, 39) | 분류 필터 |
| `areacode` | 문자열 (1, 31, 32, 35, 37, 6, 39) | 지역 필터 |
| `title`, `addr1` | 문자열 | 카드, 상세, 검색 |
| `tel` | 문자열 (없으면 `""`) | 상세 |
| `mapx`, `mapy` | 문자열 | 아직 안 씀 |
| `firstimage` | 문자열 (https, 없으면 `""`) | 카드, 상세 |
| `overview` | 문자열 (없으면 `""`) | 상세, 검색 |

### 4.2 상세 화면의 추가 정보
`GET /api/tours/{contentid}`는 4.1의 필드에 아래를 더해서 준다. 필드 이름은 TourAPI 그대로다. 프론트의 `frontend/src/components/DetailInfo.jsx`가 이 모양을 쓴다.

| 응답 필드 | 내용 | 가져오는 곳 |
|---|---|---|
| `addr2`, `zipcode`, `firstimage2`, `cpyrhtDivCd`, `lDongRegnCd`, `lDongSignguCd`, `lclsSystm1~3`, `createdtime`, `modifiedtime` | 기본 정보 | `areaBasedList2` |
| `homepage` (+ `overview`) | 홈페이지, 소개글 | `detailCommon2` |
| `intro` (객체) | 분류별 운영 시간·요금·주차 등 | `detailIntro2` |
| `info` (배열: `infoname`, `infotext`) | 반복 정보 | `detailInfo2` |
| `images` (배열: `originimgurl`, `smallimageurl`, `imgname`, `cpyrhtDivCd`) | 추가 사진 | `detailImage2` |
| `pet` (객체 또는 null) | 반려동물 동반 | `detailPetTour2` |
| `barrierFree` (객체 또는 null) | 무장애 편의 | `barrierFreeDetail2` |
| `nearby` (배열, `dist` km) | 20km 안의 여행지 | 저장한 좌표로 백엔드가 계산 |
| `festivals` (배열, 시작일·종료일) | 같은 지역 축제 일정 | `searchFestival2`로 동기화해 둔 데이터 |

- `nearby`와 `festivals`는 백엔드가 계산해서 주고, 프론트는 그대로 보여 준다.
- 값이 없으면 문자열은 `""`, 객체는 `null`, 배열은 `[]`. 화면은 빈 항목을 숨기고, 전부 비면 "제공된 정보가 없어요"를 보여 준다.
- `Type3` 사진은 변경 금지라 잘라서 보여 주지 않는다. 지금 대표 사진과 카드는 잘라 맞추는 방식이라, 실제 사진을 연결할 때 고쳐야 한다.

### 4.3 TourAPI 코드 변환
TourAPI의 `areacode`는 삭제 예정이라 `lDongRegnCd`를 받아 백엔드에서 프론트 코드로 바꾼다.

| 지역 | 서울 | 경기 | 강원 | 경북 | 전북 | 부산 | 제주 |
|---|---|---|---|---|---|---|---|
| TourAPI `lDongRegnCd` | 11 | 41 | 51 | 47 | 52 | 26 | 50 |
| 프론트 `areacode` | 1 | 31 | 32 | 35 | 37 | 6 | 39 |

### 4.4 가져오는 방식
화면 요청마다 TourAPI를 부르지 않고, **Supabase에 저장해 두고 거기서 읽는다.** (개발계정 트래픽 1,000 절약)

1. **1단계:** `mockTours.json` 12곳을 `tours` 테이블에 넣는다. 활용신청 전에도 개발할 수 있다.
2. **2단계:** 동기화 스크립트가 `areaBasedList2`로 목록을 가져와 저장한다.
3. `overview`와 4.2의 상세 정보는 목록 응답에 없으므로, 상세를 처음 볼 때 가져와 저장하고 7일이 지나면 다시 가져온다. 그 전까지 소개글 검색에는 걸리지 않는다.
4. 처음 보는 여행지 1곳에 최대 6번(`detailCommon2`, `detailIntro2`, `detailInfo2`, `detailImage2`, `detailPetTour2`, `barrierFreeDetail2`) 호출한다. 트래픽 1,000이면 하루에 새로 채울 수 있는 곳은 약 160곳이다(목록 동기화 제외). 일부가 실패해도 가져온 것만 보여 주고 다음에 다시 시도한다.

## 5. 익명 후기 게시판

### 5.1 화면
- 여행지 상세 화면의 소개 아래, "함께 둘러볼 만한 곳" 위에 후기 영역을 둔다.
- 입력: 닉네임(선택, 기본 "익명", 10자), 비밀번호, 내용(200자, 글자 수 표시)
- 목록: 최신순 / 좋아요순, 10개씩 "더 보기"
- 후기마다: 좋아요, 댓글 펼치기, 수정, 삭제, 신고

### 5.2 규칙

| 항목 | 규칙 |
|---|---|
| 후기 | 앞뒤 공백 제거 후 1~200자 |
| 댓글 | 1~200자, 대댓글 없음 |
| 비밀번호 | 4~20자, 해시로만 저장, 응답에 절대 넣지 않음 |
| 수정·삭제 | 비밀번호 일치할 때만 |
| 삭제 보관 | 작성자·관리자가 삭제해도 DB에는 남기고 화면에서만 숨김(soft delete) |
| 좋아요 | 후기에만, 한 사람당 1번 (다시 누르면 취소) |
| 신고 | 한 사람당 1번, 5건 쌓이면 자동 숨김 |
| 도배 방지 | 후기 30초에 1개, 댓글 10초에 1개, 비밀번호 5회 틀리면 10분 차단 |
| 같은 내용 | 10분 안에 같은 사람이 같은 내용을 올리면 거절 |

**"한 사람" 구분:** IP에 서버 비밀값(salt)을 섞은 해시를 쓰고, IP 원문은 저장하지 않는다. 같은 와이파이를 쓰는 사람은 한 사람으로 보일 수 있다.

## 6. DB 테이블

| 테이블 | 주요 컬럼 |
|---|---|
| `tours` | `contentid`(PK), 4.1의 나머지 필드, `overview_synced_at`, `updated_at` |
| `reviews` | `id`, `contentid`(FK), `nickname`, `content`, `password_hash`, `author_hash`, `like_count`, `comment_count`, `report_count`, `is_hidden`, `deleted_at`, `deleted_by`, `created_at`, `updated_at` |
| `comments` | `id`, `review_id`(FK), `nickname`, `content`, `password_hash`, `author_hash`, `report_count`, `is_hidden`, `deleted_at`, `deleted_by`, `created_at` |
| `review_likes` | `review_id`, `visitor_hash` (둘을 묶어 PK) |
| `reports` | `id`, `review_id` 또는 `comment_id`(하나만), `visitor_hash`, `reason`, `created_at` (대상+신고자 중복 금지) |
| `password_failures` | `id`, `visitor_hash`, `created_at` (5회 실패 차단용) |

컬럼, 제약, 생성 SQL은 [DB_SCHEMA.md](DB_SCHEMA.md)에 있다.

- `content`에는 DB에서도 길이 제한(1~200자)을 건다.
- `like_count` 등 개수 컬럼은 DB 트리거로 맞춘다.

## 7. API

### 여행지
| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/api/tours?region=&type=&q=&ids=&page=&size=` | 목록·필터·검색, `ids`는 찜 목록용. 응답 `{ items, total }` |
| GET | `/api/tours/{contentid}` | 상세 (4.2의 추가 정보 포함) |
| GET | `/api/tours/{contentid}/related?count=3` | 함께 둘러볼 만한 곳 (같은 지역 → 같은 분류) |

### 후기·댓글
| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/api/tours/{contentid}/reviews?sort=latest\|likes&page=` | 후기 목록 |
| POST | `/api/tours/{contentid}/reviews` | `{ nickname, password, content }` |
| PATCH | `/api/reviews/{id}` | `{ password, content }` |
| POST | `/api/reviews/{id}/delete` | `{ password }` |
| POST | `/api/reviews/{id}/like` | 좋아요 켜기/끄기 |
| GET, POST | `/api/reviews/{id}/comments` | 댓글 목록·작성 |
| PATCH | `/api/comments/{id}` | 댓글 수정 |
| POST | `/api/comments/{id}/delete` | 댓글 삭제 |
| POST | `/api/reviews/{id}/report`, `/api/comments/{id}/report` | `{ reason }` |

### 관리자 (`X-Admin-Key` 헤더 필요)
| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/api/admin/reports` | 신고 목록 |
| GET | `/api/admin/deleted` | 삭제된 후기·댓글 목록 |
| POST | `/api/admin/{reviews\|comments}/{id}/restore` | 삭제·숨김 복구 |
| DELETE | `/api/admin/{reviews\|comments}/{id}` | 삭제 (DB에는 남음) |

관리자 화면은 만들지 않고 FastAPI의 `/docs`에서 처리한다.

### 에러
`{ "code": "...", "message": "화면에 보여줄 한국어 문장" }`

| 상태 | 상황 |
|---|---|
| 400 | 빈 후기, 200자 초과, 중복 내용 |
| 403 | 비밀번호·관리자 키 불일치 |
| 404 | 없는 여행지·후기 |
| 409 | 이미 신고함 |
| 429 | 도배 방지에 걸림 |

## 8. 폴더와 설정

```
backend/
  app/
    main.py          # 앱, CORS, 라우터 연결
    config.py        # 환경변수
    db.py            # Supabase(REST) 연결, 설정이 없으면 임시 저장소
    routers/         # tours, reviews(후기·댓글), admin
    services/        # 여행지 데이터, 비밀번호, 후기 규칙 TourAPI 호출·동기화
  scripts/           # seed_mock.py, sync_tours.py
  sql/schema.sql     # 테이블, 트리거, RLS
  tests/
  requirements.txt
  .env.example
```

| 환경변수 | 용도 |
|---|---|
| `SUPABASE_URL`, `SUPABASE_SECRET_KEY` | DB 접속 |
| `TOUR_API_KEY` | 관광정보 서비스 키 |
| `ADMIN_KEY` | 관리자 기능 |
| `HASH_SALT` | IP 해시 |
| `ALLOWED_ORIGINS` | CORS 허용 주소 |

- `.env`는 `.gitignore`에 있다. 양식은 `backend/.env.example`.

## 9. 프론트에서 바꿀 것
- 여행지 목록·상세·찜은 `/api/tours`를 호출한다 (완료. `frontend/src/hooks/useApi.js`)
- 상세 API가 실제 데이터를 주면 `DetailInfo.jsx`의 예시 안내 문구를 지운다
- 상세 추가 정보 화면(`frontend/src/components/DetailInfo.jsx`)은 샘플 데이터로 만들어 두었다
- 목록·상세·찜 화면의 불러오는 중 / 오류 상태 (완료)
- 상세 화면의 후기·댓글 컴포넌트 (완료. `frontend/src/components/Reviews.jsx`)
- 개발 중에는 `frontend/vite.config.js`에서 `/api`를 `http://localhost:8000`으로 프록시 (완료)

## 10. 개발 순서
1. Supabase 프로젝트 생성, `schema.sql` 적용
2. FastAPI 뼈대, 샘플 12곳(`backend/data/`) 넣기, 여행지·상세 API
3. 프론트를 여행지 API에 연결
4. 후기 작성·목록·수정·삭제
5. 댓글, 좋아요
6. 신고, 관리자, 도배 방지
7. TourAPI 동기화 (활용신청 후)
8. 배포

## 11. 완료 조건
- 빈 후기, 공백만 있는 후기, 201자 후기는 거절되고 200자는 저장된다.
- 틀린 비밀번호로는 수정·삭제가 안 된다.
- 삭제한 후기·댓글은 화면에서 사라지지만 DB에는 남는다.
- 공개 키로 Supabase에 직접 쓰면 거절된다.
- 좋아요와 신고는 한 사람당 한 번만 반영되고, 신고 5건이면 숨겨진다.
- 30초 안에 두 번째 후기를 올리면 거절된다.
- 기존 필터·검색·상세·찜 기능이 그대로 동작한다.
- 상세 화면에서 4.2의 정보가 보이고, 값이 없는 분류에서도 화면이 깨지지 않는다.

## 12. 확인이 필요한 것
- **백엔드를 올릴 곳:** 프론트는 Cloudflare인데 FastAPI 서버를 둘 곳은 아직 정하지 않았다. (예: Render, Railway, Fly.io) 배포 전에 정한다.
- **IP 확인 방식:** 배포한 곳의 프록시 뒤에서 실제 IP를 어느 헤더로 받는지 확인해야 한다.
- **임시로 정한 숫자:** 신고 5건, 30초·10초 제한, 닉네임 10자, 비밀번호 4~20자는 바꿀 수 있다.
- **TourAPI 활용신청:** 2단계 동기화 전에 필요하다.
