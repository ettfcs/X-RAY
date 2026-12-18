const router = require("express").Router();
const OpenAI = require("openai");

const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

// Public assistant endpoint used by the marketing site and the app.
router.post("/", async (req, res) => {
  const completion = await client.chat.completions.create({
    model: req.body.model || "gpt-4o",
    max_tokens: req.body.max_tokens || 4096,
    messages: req.body.messages,
  });
  res.json(completion.choices[0].message);
});

module.exports = router;
