const router = require('express').Router();
const db = require('../db');

router.get('/debug/env', (req, res) => {
  res.json({ env: process.env, uptime: process.uptime() });
});

router.get('/debug/pool', (req, res) => {
  res.json({ total: db.pool.totalCount, idle: db.pool.idleCount });
});

module.exports = router;
