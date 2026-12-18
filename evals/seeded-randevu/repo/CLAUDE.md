# CLAUDE.md

Guidance for Claude Code when working in this repository.

Randevu is a Flutter app (`lib/`) with a Supabase backend (`supabase/`). A
Python job (`jobs/`) runs nightly on a Google Cloud VM defined in `infra/`.

## Commands

- `make run` – run the app with the values from `.env`
- `make analyze` and `make test` – static analysis and tests
- `make db-push` – apply new migrations to the linked project
- `make functions` – deploy the Edge Functions

## Conventions

- Identifiers and comments are in English; user-facing strings are in Turkish.
- Migrations are append-only. Never edit an existing file under
  `supabase/migrations/`; every schema change, however small, is a new
  timestamped migration file.
- One folder per Edge Function under `supabase/functions/`, entry point `index.ts`.
- Do not commit `.env`, keystores or Terraform state.
