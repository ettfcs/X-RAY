# Data model

Reference for the tables in the `public` schema.

## shops

| Column | Type | Notes |
| --- | --- | --- |
| id | uuid | primary key |
| name | text | |
| city | text | |
| rating | numeric | average of customer reviews |

## barbers

| Column | Type | Notes |
| --- | --- | --- |
| id | uuid | primary key |
| shop_id | uuid | references `shops.id` |
| display_name | text | |

## slots

| Column | Type | Notes |
| --- | --- | --- |
| id | uuid | primary key |
| barber_id | uuid | references `barbers.id` |
| starts_at | timestamptz | |
| is_free | boolean | |

## appointments

| Column | Type | Notes |
| --- | --- | --- |
| id | uuid | primary key |
| slot_id | uuid | references `slots.id` |
| customer_id | uuid | the signed-in user |
| status | text | `pending`, `confirmed` or `cancelled` |

A shop has many barbers, a barber has many slots, and a slot has at most one appointment.
