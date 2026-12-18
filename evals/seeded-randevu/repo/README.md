# Randevu

Appointment booking for barber shops. Customers pick a shop, choose a time and
get an SMS confirmation; shop owners see the day's bookings on their phone.

The pilot runs with about 40 shops in Arvale and Vellmoor.

## Architecture

- `lib/` – Flutter client (Android first, iOS later).
- `supabase/migrations/` – Postgres schema, row level security policies and SQL functions.
- `supabase/functions/` – Deno Edge Functions (SMS, reminders, slot suggestions).
- `jobs/` – nightly export script, run by cron on a VM.
- `infra/` – Terraform for that VM and the exports bucket (Google Cloud).

`android/` and `ios/` are not committed. They are generated with
`flutter create --platforms=android --org com.randevu .` locally and in CI.

Row level security is enabled on every table. The shop directory is public by
design: anyone can browse shops (name, district, address, price, opening hours,
photo) before booking, so the `shops` table is readable by everyone. It holds no
personal data.

SMS confirmations and reminders go through Netgsm, which bills per message.

## Setup

1. Install Flutter 3.19 or newer and the Firebase CLI (`npm install -g firebase-tools`).
2. Run `firebase login`, then `flutterfire configure` to generate `lib/firebase_options.dart`.
3. Deploy the backend with `firebase deploy --only firestore:rules,functions`.
4. Firestore security rules live in `firestore.rules`; update them whenever you add a collection.
5. Copy `.env.example` to `.env` and start the app with `make run`.

## Testing

The app is fully covered by widget and integration tests. Run them with
`make test` before opening a pull request.

## Operations

- **Nightly export** – `jobs/nightly_export.py` runs at 02:15 on the export VM
  and uploads per-shop daily totals to the exports bucket. A run takes about
  two minutes.
- **Reminders** – the `send-reminders` function is called hourly by the Supabase scheduler.
- **Releases** – `.github/workflows/release.yml` builds the Android app bundle
  and uploads it to Google Play.

See `docs/api.md` for the Edge Functions and RPCs and
`docs/reference/data-model.md` for tables and columns.
