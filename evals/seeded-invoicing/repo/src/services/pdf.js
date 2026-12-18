const fs = require('fs');
const path = require('path');
const Handlebars = require('handlebars');
const { formatTry } = require('../utils/money');

function renderInvoice(invoice) {
  const source = fs.readFileSync(path.join(__dirname, '../../templates/invoice.hbs'), 'utf8');
  const logo = fs.readFileSync(path.join(__dirname, '../../templates/logo.b64'), 'utf8');
  const template = Handlebars.compile(source);
  return template({ ...invoice, logo, totalText: formatTry(invoice.total) });
}

module.exports = { renderInvoice };
