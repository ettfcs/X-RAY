const VAT_RATE = 0.2;

function withVat(net) {
  return Math.round(net * (1 + VAT_RATE) * 100) / 100;
}

function formatTry(amount) {
  return new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(amount);
}

module.exports = { withVat, formatTry, VAT_RATE };
