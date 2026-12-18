const db = require('../db');

module.exports = {
  schedule: '30 3 * * *',
  run: async () => {
    await db.query("DELETE FROM sessions WHERE expires_at < now() - interval '7 days'");
  },
};
