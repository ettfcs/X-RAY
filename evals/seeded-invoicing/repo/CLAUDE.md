# Project rules for coding agents

- The codebase is TypeScript in strict mode. Never add plain `.js` files.
- Never write raw SQL. All database access goes through Prisma (`prisma/schema.prisma`).
- Run `npm test` before every commit; do not commit if coverage drops below 90%.
- Package manager: pnpm only.
- Architecture decisions live in `docs/ARCHITECTURE.md`; read it before changing a service.
