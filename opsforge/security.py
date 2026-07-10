import hmac
import os
from functools import wraps
from flask import request, jsonify


def api_key() -> str:
    return os.environ.get('OPSFORGE_API_KEY', 'dev-secret-key')


def require_api_key(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        provided = request.headers.get('X-API-Key', '')
        expected = api_key()
        if not provided or not hmac.compare_digest(provided, expected):
            return jsonify({'error': 'unauthorized'}), 401
        return fn(*args, **kwargs)
    return wrapper
