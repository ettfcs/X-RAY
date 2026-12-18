const router = require('express').Router();
const multer = require('multer');
const OpenAI = require('openai');

const upload = multer({ storage: multer.memoryStorage() });
const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

router.post('/scan', upload.array('images', 20), async (req, res) => {
  const results = [];
  for (const file of req.files || []) {
    const completion = await client.chat.completions.create({
      model: 'gpt-4o',
      max_tokens: 4000,
      messages: [
        {
          role: 'user',
          content: [
            { type: 'text', text: 'Extract vendor, date, total and VAT from this receipt as JSON.' },
            { type: 'image_url', image_url: { url: `data:${file.mimetype};base64,${file.buffer.toString('base64')}`, detail: 'high' } },
          ],
        },
      ],
    });
    results.push(completion.choices[0].message.content);
  }
  res.json({ results });
});

module.exports = router;
