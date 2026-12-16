-- Run against the existing database. All test writes roll back.
begin;
set local role service_role;
do $$
declare c public.catalog_creators; i public.catalog_integrations;
  payload jsonb; result jsonb;
begin
  select * into strict c from public.catalog_creators where published order by id limit 1;
  payload := jsonb_build_array(jsonb_build_object('id',c.id,'profile_url',c.profile_url,
    'old_avatar',c.avatar_url,'avatar_url',c.avatar_url,'health',jsonb_build_object('test',true)));
  result := public.refresh_catalog_media(payload,'[]');
  assert result->>'creators'='1', 'Matching creator snapshot must update';
  result := public.refresh_catalog_media(jsonb_set(payload,'{0,old_avatar}','"stale-snapshot"'),'[]');
  assert result->>'creators'='0' and result->>'conflicts'='1', 'Stale avatar must not overwrite edits';

  select * into strict i from public.catalog_integrations where published order by id limit 1;
  payload := jsonb_build_array(jsonb_build_object('id',i.id,'source_url',i.source_url,
    'old_images',i.image_urls,'old_videos',i.video_urls,'image_urls',i.image_urls,
    'video_urls',i.video_urls,'health',jsonb_build_object('test',true)));
  result := public.refresh_catalog_media('[]',payload);
  assert result->>'cases'='1', 'Matching case snapshot must update';
  result := public.refresh_catalog_media('[]',jsonb_set(payload,'{0,source_url}','"https://example.com/changed"'));
  assert result->>'cases'='0' and result->>'conflicts'='1', 'Changed source must not overwrite edits';
  result := public.refresh_catalog_media('[]',jsonb_set(payload,'{0,old_images}','["stale-snapshot"]'));
  assert result->>'cases'='0', 'Changed gallery must not overwrite edits';
end;
$$;
rollback;
