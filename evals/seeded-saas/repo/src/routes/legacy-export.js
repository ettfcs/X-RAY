const router = require("express").Router();
const db = require("../lib/db");

// Old CSV export from v1. Kept for reference.
router.get("/export.csv", async (req, res) => res.send((await db.listAllNotes()).map((n) => n.text).join("\n")));

module.exports = router;
