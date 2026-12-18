-- Core schema: profiles, shops, appointments.

create table profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  full_name text not null default '',
  phone text,
  role text not null default 'customer' check (role in ('customer', 'owner', 'admin')),
  loyalty_visits integer not null default 0,
  created_at timestamptz not null default now()
);

create table shops (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references profiles (id),
  name text not null,
  city text not null,
  district text not null,
  address text not null,
  photo_path text,
  haircut_price numeric(8, 2) not null check (haircut_price > 0),
  opens_at time not null default '09:00',
  closes_at time not null default '20:00',
  created_at timestamptz not null default now()
);

create table appointments (
  id uuid primary key default gen_random_uuid(),
  shop_id uuid not null references shops (id) on delete cascade,
  customer_id uuid not null references profiles (id),
  customer_name text not null,
  customer_phone text not null,
  starts_at timestamptz not null,
  service text not null default 'Saç kesimi',
  price numeric(8, 2),
  status text not null default 'booked' check (status in ('booked', 'done', 'cancelled')),
  reminder_sent_at timestamptz,
  created_at timestamptz not null default now()
);

-- One active booking per shop and start time.
create unique index appointments_shop_start_idx on appointments (shop_id, starts_at)
  where status <> 'cancelled';

-- Every new auth user gets a profile row with the default role.
create function handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into profiles (id, full_name, phone)
  values (new.id, coalesce(new.raw_user_meta_data ->> 'full_name', ''), new.raw_user_meta_data ->> 'phone');
  return new;
end;
$$;

create trigger on_auth_user_created after insert on auth.users
  for each row execute function handle_new_user();

alter table profiles enable row level security;
alter table shops enable row level security;
alter table appointments enable row level security;

-- profiles: users see and edit their own row; shop owners see their customers.
create policy "profiles_select_own" on profiles for select to authenticated
  using (id = auth.uid());
create policy "profiles_select_shop_customers" on profiles for select to authenticated
  using (exists (
    select 1 from appointments a join shops s on s.id = a.shop_id
    where a.customer_id = profiles.id and s.owner_id = auth.uid()
  ));
create policy "profiles_update_own" on profiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid());
revoke update on profiles from anon, authenticated;
grant update (full_name, phone) on profiles to authenticated;

-- shops: public directory, managed by the owner.
create policy "shops_select_public" on shops for select
  using (true);
create policy "shops_insert_owner" on shops for insert to authenticated
  with check (owner_id = auth.uid() and exists (
    select 1 from profiles p where p.id = auth.uid() and p.role in ('owner', 'admin')
  ));
create policy "shops_update_owner" on shops for update to authenticated
  using (owner_id = auth.uid()) with check (owner_id = auth.uid());

-- appointments
create policy "appointments_select" on appointments for select to authenticated
  using (true);
create policy "appointments_insert_own" on appointments for insert to authenticated
  with check (customer_id = auth.uid());
create policy "appointments_update_shop_owner" on appointments for update to authenticated
  using (exists (select 1 from shops s where s.id = appointments.shop_id and s.owner_id = auth.uid()));
create policy "appointments_cancel_own" on appointments for update to authenticated
  using (customer_id = auth.uid()) with check (customer_id = auth.uid() and status = 'cancelled');
revoke update on appointments from anon, authenticated;
grant update (status) on appointments to authenticated;
