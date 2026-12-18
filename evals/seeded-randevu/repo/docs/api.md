# API

Edge Functions are called through the Supabase client (`functions.invoke`) or
with `POST https://<project-ref>.supabase.co/functions/v1/<name>`.

## send-sms

Sends one SMS through Netgsm. The app calls it after a booking is saved.

```json
{ "to": "+90 555 000 00 00", "text": "Randevunuz alındı." }
```

Returns `200` with `{ "sent": true }`, `400` when `to` or `text` is missing and
`502` when Netgsm rejects the message.

## send-reminders

Called hourly by the Supabase scheduler with the `x-cron-secret` header. Sends
a reminder for every booked appointment that starts within the next 24 hours
and has no `reminder_sent_at`. No request body. Returns `200` with
`{ "sent": true }`.

## suggest-slot

Returns the free slots of a shop on a given day.

Request

```json
{ "shopId": "9d6f0c1e-…", "date": "2024-05-12", "durationMinutes": 30 }
```

Response `200`

```json
{ "slots": ["10:00", "10:30", "14:00"] }
```

Returns `404` when the shop does not exist.

## RPC

| Function | Arguments | Notes |
| --- | --- | --- |
| `set_user_role` | `target uuid`, `new_role text` | Used by the admin screen. |
| `appointment_price` | `p_shop uuid`, `p_customer uuid` | Price stored on new appointments. |
