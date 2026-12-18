-- Role management for the admin screen.

create or replace function set_user_role(target uuid, new_role text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if new_role not in ('customer', 'owner', 'admin') then
    raise exception 'unknown role: %', new_role;
  end if;
  update profiles set role = new_role where id = target;
end;
$$;

grant execute on function set_user_role(uuid, text) to authenticated;
