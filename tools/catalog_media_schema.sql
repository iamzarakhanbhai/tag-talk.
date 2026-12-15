alter table public.catalog_creators add column if not exists avatar_url text;
alter table public.profiles add column if not exists open_to_collaboration boolean not null default false;
alter table public.catalog_integrations add column if not exists image_urls text[] not null default '{}', add column if not exists video_urls text[] not null default '{}', add column if not exists additional_sources text[] not null default '{}', add column if not exists editorial_featured boolean not null default false;
alter table public.catalog_integrations alter column creator_id drop not null;
drop policy if exists catalog_public_read on public.catalog_integrations;
create policy catalog_public_read on public.catalog_integrations for select to anon, authenticated using (published and (creator_id is null or exists(select 1 from public.catalog_creators c where c.id=creator_id and c.published)) and exists(select 1 from public.catalog_brands b where b.id=brand_id and b.published));
create unique index if not exists catalog_integrations_source_unique on public.catalog_integrations(source_url);
create index if not exists portfolio_user_created_idx on public.portfolio(user_id,created_at desc);
