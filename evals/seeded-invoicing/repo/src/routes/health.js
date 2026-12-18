const router = require('express').Router();

router.get('/', (req, res) => {
  res.json({ status: 'ok', version: require('../../package.json').version });
});

module.exports = router;
