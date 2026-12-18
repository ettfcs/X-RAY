const router = require("express").Router();
const db = require("../lib/db");

// Admin tools. Mounted behind requireUser in server.js.
router.get("/users", async (req, res) => res.json(await db.listUsers()));
router.delete("/users/:id", async (req, res) => {
  await db.deleteUser(req.params.id);
  res.status(204).end();
});

module.exports = router;
