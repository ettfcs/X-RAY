const router = require('express').Router();
const db = require('../db');
const { withVat } = require('../utils/money');
const { buildReport } = require('../services/report');
const { renderInvoice } = require('../services/pdf');

router.get('/', async (req, res) => {
  const rows = await db.query(
    'SELECT id, number, total, status FROM invoices WHERE business_id = $1 ORDER BY issued_at DESC',
    [req.user.businessId]
  );
  res.json(rows.rows);
});

router.post('/', async (req, res) => {
  const { customerId, net } = req.body;
  const total = withVat(net);
  const row = await db.query(
    'INSERT INTO invoices (business_id, customer_id, net, total, status) VALUES ($1, $2, $3, $4, $5) RETURNING *',
    [req.user.businessId, customerId, net, total, 'open']
  );
  res.status(201).json(row.rows[0]);
});

router.get('/report', async (req, res) => {
  res.json(await buildReport(req.user.businessId));
});

router.get('/:id', async (req, res) => {
  const row = await db.query('SELECT * FROM invoices WHERE id = $1', [req.params.id]);
  if (!row.rows.length) return res.status(404).json({ error: 'not found' });
  res.json(row.rows[0]);
});

router.get('/:id/pdf', async (req, res) => {
  const row = await db.query('SELECT * FROM invoices WHERE id = $1 AND business_id = $2', [
    req.params.id,
    req.user.businessId,
  ]);
  if (!row.rows.length) return res.status(404).json({ error: 'not found' });
  res.type('html').send(renderInvoice(row.rows[0]));
});

module.exports = router;
