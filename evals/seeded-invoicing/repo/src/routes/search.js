const router = require('express').Router();
const db = require('../db');

router.get('/', async (req, res) => {
  const q = req.query.q || '';
  const sort = req.query.sort || 'issued_at';
  const sql =
    "SELECT id, number, total FROM invoices WHERE business_id = '" +
    req.user.businessId +
    "' AND number ILIKE '%" +
    q +
    "%' ORDER BY " +
    sort;
  const rows = await db.query(sql);
  res.json(rows.rows);
});

module.exports = router;
