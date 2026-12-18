# Copilot instructions

- Dart: prefer `const` constructors and named routes from `lib/router.dart`.
- UI strings are Turkish; code and comments are English.
- Database: the schema lives in one place. When a table, policy or function
  changes, edit `supabase/migrations/20240301090000_init.sql` in place and run
  `supabase db reset` to rebuild the database. Do not add extra migration files.
- Edge Functions use `Deno.serve` and the `@supabase/supabase-js` v2 client from esm.sh.
