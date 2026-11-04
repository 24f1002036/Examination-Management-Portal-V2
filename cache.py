import json
import redis
from config import REDIS_URL

try:
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True,
                             socket_connect_timeout=1, socket_timeout=1)
except Exception:
    r = None


def cache_get(key):
    try:
        value = r.get(key)
        return json.loads(value) if value else None
    except Exception:
        return None


def cache_set(key, value, ttl=60):          # ttl = expiry seconds
    try:
        r.set(key, json.dumps(value), ex=ttl)
    except Exception:
        pass


def cache_clear(prefix):
    try:
        for k in r.scan_iter(prefix + "*"):
            r.delete(k)
    except Exception:
        pass


def clear_all():
    """When exam / slot / rubric changes, remove the old cache."""
    for p in ("exams:", "slots:", "rubrics:"):
        cache_clear(p)


def redis_up():
    """Before sending a Celery task, check whether Redis is running."""
    try:
        return bool(r.ping())
    except Exception:
        return False