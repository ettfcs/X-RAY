const logger = require('../logger');

module.exports = function requestLog(req, res, next) {
  logger.debug('request', {
    method: req.method,
    path: req.originalUrl,
    headers: req.headers,
    body: req.body,
  });
  next();
};
