const base = process.env.API_BASE_URL;
const secret = process.env["JWT_SECRET"];
const dsn = process.env.SENTRY_DSN;
// Missing from .env.example — linter should report it.
const flag = process.env.FEATURE_FLAG_NEW_CHECKOUT;

module.exports = { base, secret, dsn, flag };
