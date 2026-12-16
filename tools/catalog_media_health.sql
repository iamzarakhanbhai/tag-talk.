-- Applied to the existing hosted project; editorial data and RLS are unchanged.
alter table public.catalog_creators
  add column if not exists media_checked_at timestamptz,
  add column if not exists media_health jsonb;
alter table public.catalog_integrations
  add column if not exists media_checked_at timestamptz,
  add column if not exists media_health jsonb;

-- Batch updates compare the original media and source before writing. A concurrent
-- importer or editor wins; skipped rows can be retried on the next scheduled run.
create or replace function public.refresh_catalog_media(p_creators jsonb, p_integrations jsonb)
returns jsonb language plpgsql security invoker set search_path = '' as $$
declare creators_count integer; cases_count integer;
begin
  update public.catalog_creators c
  set avatar_url=x.avatar_url, media_health=x.health, media_checked_at=now()
  from jsonb_to_recordset(p_creators) as x(
    id uuid, profile_url text, old_avatar text, avatar_url text, health jsonb)
  where c.id=x.id and c.published and c.profile_url=x.profile_url
    and c.avatar_url is not distinct from x.old_avatar;
  get diagnostics creators_count = row_count;

  update public.catalog_integrations c
  set image_urls=x.image_urls, video_urls=x.video_urls,
      media_health=x.health, media_checked_at=now()
  from jsonb_to_recordset(p_integrations) as x(
    id uuid, source_url text, old_images text[], old_videos text[],
    image_urls text[], video_urls text[], health jsonb)
  where c.id=x.id and c.published and c.source_url=x.source_url
    and c.image_urls is not distinct from x.old_images
    and c.video_urls is not distinct from x.old_videos;
  get diagnostics cases_count = row_count;
  return jsonb_build_object('creators',creators_count,'cases',cases_count,
    'conflicts',jsonb_array_length(p_creators)+jsonb_array_length(p_integrations)
      -creators_count-cases_count);
end;
$$;
revoke all on function public.refresh_catalog_media(jsonb,jsonb) from public, anon, authenticated;
grant execute on function public.refresh_catalog_media(jsonb,jsonb) to service_role;
