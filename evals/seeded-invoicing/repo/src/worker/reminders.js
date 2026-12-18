const nodemailer = require('nodemailer');
const db = require('../db');

const transport = nodemailer.createTransport(process.env.SMTP_URL);

async function sendReminders() {
  const due = await db.query(
    "SELECT i.id, i.number, c.email FROM invoices i JOIN customers c ON c.id = i.customer_id WHERE i.status = 'open' AND i.due_at < now()"
  );
  for (const row of due.rows) {
    try {
      await transport.sendMail({
        to: row.email,
        subject: `Hatırlatma: ${row.number}`,
        text: 'Faturanızın vadesi geçti.',
      });
      await db.query('UPDATE invoices SET reminded_at = now() WHERE id = $1', [row.id]);
    } catch (e) {}
  }
  if (process.env.ENABLE_LEDGER_SYNC === '1') {
    const { syncLedger } = require('../services/syncLedger');
    await syncLedger(due.rows);
  }
}

module.exports = { sendReminders };
