# [설계서] 데이터베이스 테이블 (Supabase / PostgreSQL)

작성일: 2026-12-22 · 상태: Supabase에 적용 완료 (`backend/sql/schema.sql`) · 기준: [BACKEND_PLAN.md](BACKEND_PLAN.md)

## 1. 전체 관계

```mermaid
erDiagram
    tours ||--o{ reviews : "후기"
    reviews ||--o{ comments : "댓글"
    reviews ||--o{ review_likes : "좋아요"
    reviews |o--o{ reports : "후기 신고"
    comments |o--o{ reports : "댓글 신고"
```

`password_failures`는 비밀번호 틀린 기록만 담는 독립 테이블이다.

| 테이블 | 담는 것 |
|---|---|
| `tours` | 여행지 정보 (샘플 또는 TourAPI에서 저장) |
| `reviews` | 익명 후기 |
| `comments` | 후기의 댓글 |
| `review_likes` | 누가 어느 후기에 좋아요를 눌렀는지 |
| `reports` | 후기·댓글 신고 |
| `password_failures` | 비밀번호 5회 실패 차단용 기록 |

## 2. 테이블 상세

### 2.1 `tours` 여행지
| 컬럼 | 타입 | 필수 | 기본값 | 설명 |
|---|---|---|---|---|
| `contentid` | text | PK | | TourAPI 콘텐츠 번호 |
| `contenttypeid` | text | O | | 12 관광지, 14 문화시설, 15 축제, 39 음식점 |
| `areacode` | text | O | | 프론트 지역 코드 (1, 31, 32, 35, 37, 6, 39) |
| `title` | text | O | | 이름 |
| `addr1` | text | O | `''` | 주소 |
| `tel` | text | O | `''` | 전화번호 |
| `mapx`, `mapy` | text | O | `''` | 경도, 위도 |
| `firstimage` | text | O | `''` | 대표 사진 (https) |
| `overview` | text | O | `''` | 소개글 (태그 제거 후 저장) |
| `overview_synced_at` | timestamptz | | | 소개글을 가져온 시각. 비어 있으면 아직 안 가져옴 |
| `updated_at` | timestamptz | O | `now()` | |
| `addr2`, `zipcode`, `firstimage2`, `cpyrht_div_cd`, `homepage` | text | O | `''` | 상세주소, 우편번호, 썸네일, 사진 저작권, 홈페이지 |
| `ldong_regn_cd`, `ldong_signgu_cd` | text | O | `''` | TourAPI 지역 코드 |
| `lcls_systm1`, `lcls_systm2`, `lcls_systm3` | text | O | `''` | 세부 분류 코드 |
| `createdtime`, `modifiedtime` | text | O | `''` | TourAPI 등록일, 수정일 |
| `intro` | jsonb | O | `{}` | 분류별 소개정보. 분류마다 항목이 달라 JSON으로 둔다 |
| `info`, `images` | jsonb | O | `[]` | 반복 정보, 추가 사진 |
| `pet`, `barrier_free` | jsonb | | | 반려동물, 무장애 정보. 없으면 `null` |
| `detail_synced_at` | timestamptz | | | 상세 정보를 가져온 시각 |

주변 여행지와 축제 일정은 따로 저장하지 않고 `mapx`, `mapy`, `intro`의 행사 날짜로 조회할 때 만든다.

빈 값은 `null` 대신 `''`로 둔다. 프론트가 항상 문자열을 기대한다.

### 2.2 `reviews` 후기
| 컬럼 | 타입 | 필수 | 기본값 | 설명 |
|---|---|---|---|---|
| `id` | bigint | PK | 자동 증가 | |
| `contentid` | text | O | | FK → `tours` |
| `nickname` | text | O | `'익명'` | 1~10자 |
| `content` | text | O | | 공백 제거 후 1~200자 |
| `password_hash` | text | O | | 비밀번호 해시 |
| `author_hash` | text | O | | 작성자 IP 해시 (도배 방지) |
| `like_count` | int | O | 0 | 트리거가 관리 |
| `comment_count` | int | O | 0 | 보이는 댓글 수, 트리거가 관리 |
| `report_count` | int | O | 0 | 트리거가 관리 |
| `is_hidden` | boolean | O | false | 신고 5건이면 true |
| `created_at` | timestamptz | O | `now()` | |
| `updated_at` | timestamptz | | | 내용을 수정한 시각 (백엔드가 기록) |
| `deleted_at` | timestamptz | | | 값이 있으면 삭제된 글 (행은 남는다) |
| `deleted_by` | text | | | `author`(작성자) 또는 `admin`. `deleted_at`과 함께 채운다 |

### 2.3 `comments` 댓글
`id`, `review_id`(FK → `reviews`), `nickname`, `content`, `password_hash`, `author_hash`, `report_count`, `is_hidden`, `created_at`, `updated_at`, `deleted_at`, `deleted_by`. 타입과 규칙은 `reviews`와 같다.

### 2.4 `review_likes` 좋아요
| 컬럼 | 타입 | 설명 |
|---|---|---|
| `review_id` | bigint | FK → `reviews` |
| `visitor_hash` | text | 누른 사람 |
| `created_at` | timestamptz | |

PK는 (`review_id`, `visitor_hash`)라서 같은 사람이 두 번 누를 수 없다.

### 2.5 `reports` 신고
| 컬럼 | 타입 | 설명 |
|---|---|---|
| `id` | bigint | PK |
| `review_id` | bigint | 후기 신고일 때만 |
| `comment_id` | bigint | 댓글 신고일 때만 |
| `visitor_hash` | text | 신고한 사람 |
| `reason` | text | 1~100자 |
| `created_at` | timestamptz | |

`review_id`와 `comment_id` 중 **정확히 하나**만 채운다. 같은 사람은 같은 대상을 한 번만 신고할 수 있다.

### 2.6 `password_failures` 비밀번호 실패
`id`, `visitor_hash`, `created_at`. 최근 10분 안에 5건이면 차단한다. 지난 기록은 백엔드가 지운다.

### 2.7 삭제해도 남기기 (soft delete)
후기와 댓글은 **어떤 경우에도 행을 지우지 않는다.**

| 동작 | DB에서 하는 일 | 화면 |
|---|---|---|
| 작성자 삭제 | `deleted_at = now()`, `deleted_by = 'author'` | 안 보임 |
| 관리자 삭제 | `deleted_at = now()`, `deleted_by = 'admin'` | 안 보임 |
| 관리자 복구 | `deleted_at`, `deleted_by`를 비우고 `is_hidden = false`, `report_count = 0` | 다시 보임 |

- 삭제된 후기의 댓글, 좋아요, 신고 기록도 그대로 남는다.
- 백엔드 계정(`service_role`)에서 `reviews`, `comments`, `reports`의 삭제 권한을 뺀다. 코드에 실수가 있어도 지워지지 않는다.
- Supabase 대시보드(관리자 계정)에서는 직접 지울 수 있다. 다만 댓글·좋아요·신고가 달린 글은 외래 키 때문에 바로 지워지지 않는다.
- 좋아요 취소(`review_likes`)와 오래된 `password_failures`는 지금처럼 실제로 지운다.

## 3. 생성 SQL (`backend/sql/schema.sql`)

```sql
create table tours (
  contentid          text primary key,
  contenttypeid      text not null check (contenttypeid in ('12','14','15','39')),
  areacode           text not null check (areacode in ('1','31','32','35','37','6','39')),
  title              text not null,
  addr1              text not null default '',
  tel                text not null default '',
  mapx               text not null default '',
  mapy               text not null default '',
  firstimage         text not null default '',
  overview           text not null default '',
  overview_synced_at timestamptz,
  updated_at         timestamptz not null default now(),
  addr2              text not null default '',
  zipcode            text not null default '',
  firstimage2        text not null default '',
  cpyrht_div_cd      text not null default '',
  homepage           text not null default '',
  ldong_regn_cd      text not null default '',
  ldong_signgu_cd    text not null default '',
  lcls_systm1        text not null default '',
  lcls_systm2        text not null default '',
  lcls_systm3        text not null default '',
  createdtime        text not null default '',
  modifiedtime       text not null default '',
  intro              jsonb not null default '{}',
  info               jsonb not null default '[]',
  images             jsonb not null default '[]',
  pet                jsonb,
  barrier_free       jsonb,
  detail_synced_at   timestamptz
);

create table reviews (
  id            bigint generated always as identity primary key,
  contentid     text not null references tours (contentid),
  nickname      text not null default '익명' check (char_length(nickname) between 1 and 10),
  content       text not null check (char_length(content) <= 200 and content ~ '\S'),
  password_hash text not null,
  author_hash   text not null,
  like_count    int not null default 0,
  comment_count int not null default 0,
  report_count  int not null default 0,
  is_hidden     boolean not null default false,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz,
  deleted_at    timestamptz,
  deleted_by    text check (deleted_by in ('author','admin')),
  check ((deleted_at is null) = (deleted_by is null))
);

create table comments (
  id            bigint generated always as identity primary key,
  review_id     bigint not null references reviews (id),
  nickname      text not null default '익명' check (char_length(nickname) between 1 and 10),
  content       text not null check (char_length(content) <= 200 and content ~ '\S'),
  password_hash text not null,
  author_hash   text not null,
  report_count  int not null default 0,
  is_hidden     boolean not null default false,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz,
  deleted_at    timestamptz,
  deleted_by    text check (deleted_by in ('author','admin')),
  check ((deleted_at is null) = (deleted_by is null))
);

create table review_likes (
  review_id    bigint not null references reviews (id),
  visitor_hash text not null,
  created_at   timestamptz not null default now(),
  primary key (review_id, visitor_hash)
);

create table reports (
  id           bigint generated always as identity primary key,
  review_id    bigint references reviews (id),
  comment_id   bigint references comments (id),
  visitor_hash text not null,
  reason       text not null check (char_length(reason) between 1 and 100),
  created_at   timestamptz not null default now(),
  check (num_nonnulls(review_id, comment_id) = 1),
  unique (review_id, visitor_hash),
  unique (comment_id, visitor_hash)
);

create table password_failures (
  id           bigint generated always as identity primary key,
  visitor_hash text not null,
  created_at   timestamptz not null default now()
);

-- 인덱스
create index on tours (areacode, contenttypeid);
create index on reviews (contentid, created_at desc) where deleted_at is null and not is_hidden;
create index on reviews (contentid, like_count desc, created_at desc) where deleted_at is null and not is_hidden;
create index on reviews (author_hash, created_at desc);
create index on comments (review_id, created_at);
create index on comments (author_hash, created_at desc);
create index on password_failures (visitor_hash, created_at);

-- 좋아요 수
create function sync_like_count() returns trigger language plpgsql as $$
begin
  if tg_op = 'INSERT' then
    update reviews set like_count = like_count + 1 where id = new.review_id;
  else
    update reviews set like_count = like_count - 1 where id = old.review_id;
  end if;
  return null;
end $$;

create trigger trg_like_count after insert or delete on review_likes
for each row execute function sync_like_count();

-- 보이는 댓글 수 (삭제·숨김은 빼기)
create function sync_comment_count() returns trigger language plpgsql as $$
declare
  delta int := 0;
  target bigint;
begin
  target := new.review_id;
  if tg_op = 'UPDATE' then
    if old.deleted_at is null and not old.is_hidden then delta := delta - 1; end if;
  end if;
  if new.deleted_at is null and not new.is_hidden then delta := delta + 1; end if;
  if delta <> 0 then
    update reviews set comment_count = comment_count + delta where id = target;
  end if;
  return null;
end $$;

create trigger trg_comment_count after insert or update on comments
for each row execute function sync_comment_count();

-- 신고 수와 자동 숨김 (5건)
create function apply_report() returns trigger language plpgsql as $$
begin
  if new.review_id is not null then
    update reviews set report_count = report_count + 1,
      is_hidden = is_hidden or report_count + 1 >= 5
    where id = new.review_id;
  else
    update comments set report_count = report_count + 1,
      is_hidden = is_hidden or report_count + 1 >= 5
    where id = new.comment_id;
  end if;
  return null;
end $$;

create trigger trg_report after insert on reports
for each row execute function apply_report();

-- 접근 제한: RLS를 켜고 정책은 만들지 않는다. 백엔드(service_role)만 접근한다.
alter table tours             enable row level security;
alter table reviews           enable row level security;
alter table comments          enable row level security;
alter table review_likes      enable row level security;
alter table reports           enable row level security;
alter table password_failures enable row level security;

revoke all on tours, reviews, comments, review_likes, reports, password_failures
  from anon, authenticated;
grant all on tours, reviews, comments, review_likes, reports, password_failures
  to service_role;

-- 후기·댓글·신고는 백엔드에서도 지울 수 없게 한다.
revoke delete, truncate on reviews, comments, reports from service_role;
```

## 4. 백엔드가 지켜야 할 것
- 후기·댓글은 저장 전에 앞뒤 공백을 지우고, 빈 값과 200자 초과를 거절한다. DB 제약은 두 번째 안전장치다.
- 목록을 읽을 때는 항상 `deleted_at is null and not is_hidden` 조건을 건다. 숨겨지거나 삭제된 후기의 댓글도 보여 주지 않는다.
- 응답에 `password_hash`, `author_hash`는 넣지 않는다.
- 삭제는 `update`로만 한다. 이미 삭제된 글의 수정·삭제·좋아요·신고·댓글 작성 요청은 404로 거절한다.
- 관리자가 복구할 때는 `report_count`를 0으로 되돌린다. 안 그러면 신고 1건에 다시 숨겨진다. 신고 기록은 남긴다.
- 30초·10초 작성 제한과 같은 내용 검사는 `author_hash`, `created_at`으로 조회해서 판단한다. 동시에 온 요청까지 막아야 하면 DB 함수로 옮긴다.
- 여행지를 삭제하는 기능은 없다. 후기가 있는 여행지는 DB에서도 지워지지 않는다.
