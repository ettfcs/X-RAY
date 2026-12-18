.PHONY: run analyze test db-push functions

run:
	flutter run --dart-define-from-file=.env

analyze:
	flutter analyze

test:
	flutter test

db-push:
	supabase db push

functions:
	supabase functions deploy
