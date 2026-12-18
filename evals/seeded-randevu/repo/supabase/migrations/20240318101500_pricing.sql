-- Appointment pricing and the loyalty counter.

-- Price stored on the appointment row.
-- Customers with five or more completed visits get 15% off, rounded down to whole lira.
create or replace function appointment_price(p_shop uuid, p_customer uuid) returns numeric
language plpgsql stable as $$
declare
  v_base numeric;
  v_visits integer;
begin
  select haircut_price into v_base from shops where id = p_shop;
  select loyalty_visits into v_visits from profiles where id = p_customer;
  if coalesce(v_visits, 0) >= 5 then
    return floor(v_base * 0.85);
  end if;
  return floor(v_base);
end;
$$;

create or replace function set_appointment_price() returns trigger
language plpgsql as $$
begin
  new.price := appointment_price(new.shop_id, new.customer_id);
  return new;
end;
$$;

create trigger appointments_set_price before insert on appointments
  for each row execute function set_appointment_price();

-- A visit counts once the shop marks the appointment as done.
create or replace function bump_loyalty() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'done' and old.status = 'booked' then
    update profiles set loyalty_visits = loyalty_visits + 1 where id = new.customer_id;
  end if;
  return new;
end;
$$;

create trigger appointments_bump_loyalty after update of status on appointments
  for each row execute function bump_loyalty();
