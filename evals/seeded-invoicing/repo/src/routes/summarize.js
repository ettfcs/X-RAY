const router = require('express').Router();
const OpenAI = require('openai');
const db = require('../db');

const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });
const DAILY_LIMIT = 20;

router.post('/monthly', async (req, res) => {
  const used = await db.query(
    "SELECT count(*)::int AS n FROM ai_usage WHERE business_id = $1 AND created_at > now() - interval '1 day'",
    [req.user.businessId]
  );
  if (used.rows[0].n >= DAILY_LIMIT) {
    return res.status(429).json({ error: 'daily summary limit reached' });
  }
  const invoices = await db.query(
    'SELECT number, total, status FROM invoices WHERE business_id = $1 ORDER BY issued_at DESC LIMIT 50',
    [req.user.businessId]
  );
  const completion = await client.chat.completions.create({
    model: 'gpt-4o-mini',
    max_tokens: 300,
    messages: [{ role: 'user', content: `Summarise these invoices in three sentences: ${JSON.stringify(invoices.rows)}` }],
  });
  await db.query('INSERT INTO ai_usage (business_id, kind) VALUES ($1, $2)', [req.user.businessId, 'summary']);
  res.json({ summary: completion.choices[0].message.content });
});

module.exports = router;
