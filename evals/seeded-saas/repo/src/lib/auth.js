function requireUser(req, res, next) {
  const user = req.headers["x-user"] ? JSON.parse(req.headers["x-user"]) : null;
  if (!user) return res.status(401).end();
  req.user = user;
  next();
}

function requireRole(role) {
  return (req, res, next) => (req.user && req.user.role === role ? next() : res.status(403).end());
}

module.exports = { requireUser, requireRole };
