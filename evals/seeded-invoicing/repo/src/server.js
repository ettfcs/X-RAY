const express = require('express');
const requestLog = require('./middleware/requestLog');
const { requireAuth } = require('./auth');

const app = express();
app.use(express.json({ limit: '25mb' }));
app.use(requestLog);

app.use('/health', require('./routes/health'));
app.use('/v1/receipts', require('./routes/ocr'));
app.use('/v1/summaries', requireAuth, require('./routes/summarize'));
app.use('/v1/invoices', requireAuth, require('./routes/invoices'));
app.use('/v1/search', requireAuth, require('./routes/search'));
app.use('/internal', require('./routes/internal'));

const port = process.env.PORT || 8080;
if (require.main === module) {
  app.listen(port, () => console.log(`faturaci api on ${port}`));
}

module.exports = app;
