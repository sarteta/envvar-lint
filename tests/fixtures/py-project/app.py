import os


def get_db():
    return os.environ["DATABASE_URL"]


def get_cache():
    return os.environ.get("REDIS_URL", "redis://localhost:6379")


def charge():
    key = os.getenv("STRIPE_SECRET_KEY")
    # Referenced in code but not declared — linter should flag as missing.
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    return key, webhook_secret
