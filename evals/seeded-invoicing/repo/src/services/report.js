const db = require('../db');
const { addVat } = require('./tax');

async function buildReport(businessId) {
  const invoices = await db.query('SELECT * FROM invoices WHERE business_id = $1', [businessId]);
  const lines = [];
  for (const inv of invoices.rows) {
    const customer = await db.query('SELECT name, tax_no FROM customers WHERE id = $1', [inv.customer_id]);
    const payments = await db.query('SELECT sum(amount) AS paid FROM payments WHERE invoice_id = $1', [inv.id]);
    lines.push({
      number: inv.number,
      customer: customer.rows[0] && customer.rows[0].name,
      gross: addVat(inv.net),
      paid: Number(payments.rows[0].paid || 0),
    });
  }
  return { count: lines.length, lines };
}

module.exports = { buildReport };
