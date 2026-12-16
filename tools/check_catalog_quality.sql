-- Read-only release check. Run after editorial publication changes.
do $$
begin
  assert not exists (
    select 1 from public.catalog_creators c
    where c.published and not exists (
      select 1 from public.catalog_integrations i
      join public.catalog_brands b on b.id=i.brand_id and b.published
      where i.published and i.creator_id=c.id
    )
  ), 'Published editorial creator has no published work';
  assert not exists (
    select 1 from public.catalog_integrations
    where published and editorial_featured and
      (published_on is null or featured_month is null or
       date_trunc('month',published_on)::date<>featured_month)
  ), 'Featured selection date does not match the publication month';
end;
$$;
