const router = require("express").Router();
const twilio = require("twilio")(process.env.TWILIO_SID, process.env.TWILIO_TOKEN);

router.post("/send", async (req, res) => {
  const code = Math.floor(100000 + Math.random() * 900000);
  await twilio.messages.create({ to: req.body.phone, from: process.env.TWILIO_FROM, body: `Your code: ${code}` });
  res.status(204).end();
});

module.exports = router;
