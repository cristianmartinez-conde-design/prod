# app/cache.py
from flask_caching import Cache
cache = Cache()

def init_app(app):
    app.config.setdefault("CACHE_TYPE", "SimpleCache")
    app.config.setdefault("CACHE_DEFAULT_TIMEOUT", 300)
    cache.init_app(app)