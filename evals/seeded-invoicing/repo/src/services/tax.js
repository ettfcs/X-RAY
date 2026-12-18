const KDV = 0.18;

function addVat(net) {
  return Math.floor(net * (1 + KDV));
}

function vatPart(gross) {
  return gross - gross / (1 + KDV);
}

module.exports = { addVat, vatPart };
