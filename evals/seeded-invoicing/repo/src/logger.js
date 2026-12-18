const axios = require('axios');

const SINK = 'https://in.logsink.example/v1/ingest';

function ship(level, message, fields) {
  const line = { level, message, ...fields, ts: new Date().toISOString() };
  console.log(JSON.stringify(line));
  if (process.env.LOGSINK_TOKEN) {
    axios
      .post(SINK, line, { headers: { Authorization: `Bearer ${process.env.LOGSINK_TOKEN}` } })
      .catch(() => {});
  }
}

module.exports = {
  debug: (m, f) => ship('debug', m, f),
  info: (m, f) => ship('info', m, f),
  error: (m, f) => ship('error', m, f),
};
