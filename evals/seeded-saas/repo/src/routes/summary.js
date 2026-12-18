const router = require("express").Router();
const OpenAI = require("openai");
const db = require("../lib/db");

const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });
const DAILY_LIMIT = 20;

// Mounted behind requireUser in server.js.
router.post("/", async (req, res) => {
  if ((await db.countSummariesToday(req.user.id)) >= DAILY_LIMIT) return res.status(429).end();
  const notes = await db.listNotes(req.user.id, 50);
  const completion = await client.chat.completions.create({
    model: "gpt-4o-mini",
    max_tokens: 300,
    messages: [{ role: "user", content: "Summarise:\n" + notes.map((n) => n.text.slice(0, 500)).join("\n") }],
  });
  await db.recordSummary(req.user.id);
  res.json(completion.choices[0].message);
});

module.exports = router;
