# Faturacı API

Invoicing backend for small businesses: customers upload receipts, we extract the fields, create invoices, send payment reminders and export PDFs. Around 200 active businesses use it today.

## Setup

```
yarn install
cp .env.example .env      # set DATABASE_URL, OPENAI_KEY, SMTP_URL
npm run migrate
npm start                 # listens on http://localhost:3000
```

## Quality

- Unit and integration tests run on every push (`npm test`), current coverage 92%.
- All endpoints require a bearer token.
- API reference: `docs/openapi.yaml`. Architecture notes: `docs/ARCHITECTURE.md`.

## Deploy

Merges to `main` are deployed automatically after the test job passes.
