-- Slot suggestion quota, SMS log and shop photo storage.

create table ai_quota (
  user_id uuid not null references profiles (id) on delete cascade,
  day date not null default current_date,
  used integer not null default 0,
  primary key (user_id, day)
);

create table sms_log (
  id bigint generated always as identity primary key,
  appointment_id uuid references appointments (id) on delete set null,
  kind text not null,
  created_at timestamptz not null default now()
);

alter table ai_quota enable row level security;
alter table sms_log enable row level security;

-- Users may read their own quota. sms_log has no policies: only the Edge
-- Functions (service role) read and write it.
create policy "ai_quota_select_own" on ai_quota for select to authenticated
  using (user_id = auth.uid());

-- Counts one suggestion against today's quota in a single statement.
-- Returns the new count, or null when the user is already at the limit.
create or replace function consume_ai_quota(p_user uuid, p_limit integer) returns integer
language plpgsql security definer set search_path = public as $$
declare
  v_used integer;
begin
  insert into ai_quota (user_id, day, used) values (p_user, current_date, 1)
  on conflict (user_id, day) do update set used = ai_quota.used + 1
  where ai_quota.used < p_limit
  returning used into v_used;
  return v_used;
end;
$$;

revoke execute on function consume_ai_quota(uuid, integer) from public, anon, authenticated;
grant execute on function consume_ai_quota(uuid, integer) to service_role;

-- Shop photos
insert into storage.buckets (id, name, public) values ('shop-photos', 'shop-photos', true);

create policy "shop_photos_read" on storage.objects for select
  using (bucket_id = 'shop-photos');
create policy "shop_photos_insert_owner" on storage.objects for insert to authenticated
  with check (bucket_id = 'shop-photos' and exists (
    select 1 from public.shops s
    where s.id::text = (storage.foldername(name))[1] and s.owner_id = auth.uid()
  ));
