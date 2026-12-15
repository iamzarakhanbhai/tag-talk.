-- Run with database administrator access against a database containing two profiles.
-- All writes are transaction-local and rolled back. Any failed assertion aborts the transaction.
begin;
select set_config('qa.owner_a',(select user_id::text from public.profiles order by user_id limit 1),true);
select set_config('qa.owner_b',(select user_id::text from public.profiles order by user_id offset 1 limit 1),true);
select set_config('qa.portfolio',gen_random_uuid()::text,true);
select set_config('qa.case',(select id::text from public.catalog_integrations where published limit 1),true);
set local role authenticated;
select set_config('request.jwt.claim.sub',current_setting('qa.owner_a'),true);
do $$
declare affected integer; original_status boolean; inserted_id uuid;
begin
 if current_setting('qa.owner_b')='' then raise exception 'Two existing profiles required'; end if;
 select open_to_collaboration into original_status from public.profiles where user_id=auth.uid();
 update public.profiles set open_to_collaboration=not original_status where user_id=auth.uid();
 get diagnostics affected=row_count;
 if affected<>1 then raise exception 'Owner cannot update collaboration status'; end if;
 insert into public.portfolio(id,user_id,title) values(current_setting('qa.portfolio')::uuid,auth.uid(),'QA rollback-only portfolio');
 insert into public.case_comments(case_id,author_id,body) values(current_setting('qa.case'),auth.uid(),'QA rollback-only comment') returning id into inserted_id;
 perform set_config('qa.comment',inserted_id::text,true);
 insert into public.direct_messages(sender_id,recipient_id,body) values(auth.uid(),current_setting('qa.owner_b')::uuid,'QA rollback-only message') returning id into inserted_id;
 perform set_config('qa.message',inserted_id::text,true);
 insert into public.favorites(user_id,case_id) values(auth.uid(),'qa-'||current_setting('qa.portfolio'));
 begin
  insert into public.favorites(user_id,case_id) values(current_setting('qa.owner_b')::uuid,'qa-forged-'||current_setting('qa.portfolio'));
  raise exception 'Forged favorite accepted';
 exception when insufficient_privilege then null;
 end;
end $$;
select set_config('request.jwt.claim.sub',current_setting('qa.owner_b'),true);
do $$
declare affected integer;
begin
 update public.portfolio set title='Unauthorized edit' where id=current_setting('qa.portfolio')::uuid;
 get diagnostics affected=row_count;
 if affected<>0 then raise exception 'Foreign portfolio is editable'; end if;
 update public.case_comments set body='Unauthorized edit' where id=current_setting('qa.comment')::uuid;
 get diagnostics affected=row_count;
 if affected<>0 then raise exception 'Foreign comment is editable'; end if;
 if exists(select 1 from public.favorites where case_id='qa-'||current_setting('qa.portfolio')) then raise exception 'Foreign favorites visible'; end if;
 if not exists(select 1 from public.direct_messages where id=current_setting('qa.message')::uuid) then raise exception 'Recipient cannot read message'; end if;
 update public.direct_messages set read_at=now() where id=current_setting('qa.message')::uuid;
 get diagnostics affected=row_count;
 if affected<>1 then raise exception 'Recipient cannot mark message read'; end if;
end $$;
select set_config('request.jwt.claim.sub',gen_random_uuid()::text,true);
do $$ begin
 if exists(select 1 from public.direct_messages where id=current_setting('qa.message')::uuid) then raise exception 'Outsider can read message'; end if;
end $$;
reset role;
rollback;
select 'Passed owner profile/portfolio/comment writes, recipient message access, cross-owner restrictions and outsider isolation; all test changes rolled back' as result;