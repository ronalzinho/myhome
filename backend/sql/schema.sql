-- Supabase SQL Editor에서 한 번 실행합니다. 설명: docs/DB_SCHEMA.md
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
