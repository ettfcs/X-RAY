// Stopaj and KDV rules used by the 2022 export format.
const RATES = { standard: 0.18, reduced: 0.08, books: 0.01 };

function legacyVat(net, kind = 'standard') {
  const rate = RATES[kind];
  return Number((net * rate).toFixed(2));
}

function legacyWithholding(gross) {
  return Number((gross * 0.2).toFixed(2));
}

function exportRow(invoice) {
  return [invoice.number, invoice.net, legacyVat(invoice.net), legacyWithholding(invoice.total)].join(';');
}

module.exports = { legacyVat, legacyWithholding, exportRow };
