const router = require("express").Router();
const db = require("../lib/db");

router.get("/", async (req, res) => res.json(await db.listNotes(req.user.id, Number(req.query.limit) || 50)));

module.exports = router;
