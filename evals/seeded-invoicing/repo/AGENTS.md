# Agent instructions

- Plain JavaScript (CommonJS) only, no build step, no TypeScript.
- Database access is raw SQL through `src/db.js`. Do not introduce an ORM.
- Use npm. Do not add a lockfile for another package manager.
- There is no test suite yet; verify changes by running the server locally.
