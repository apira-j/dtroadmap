"""Disk cache for LLM calls: same task + model + prompt -> reuse the stored answer (saves credits)."""
import hashlib
import json

import config


def _path(key_parts):
    key = hashlib.sha256("||".join(key_parts).encode()).hexdigest()[:32]
    return config.CACHE_DIR / f"{key}.json"


def get(*key_parts):
    if not config.USE_CACHE:
        return None
    p = _path(key_parts)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def put(value: dict, *key_parts):
    if config.USE_CACHE:
        _path(key_parts).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def clear() -> int:
    files = list(config.CACHE_DIR.glob("*.json"))
    for f in files:
        f.unlink()
    return len(files)
