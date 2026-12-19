"""Эмуляция Redis (лабораторная №13, вариант 7).

Реализует подмножество интерфейса redis-py: String, Hash, List, Set, ZSet
(сортированное множество), операции SET/GET/HSET/HGET/INCR/SADD/SMEMBERS/
ZADD/ZREVRANGE/RPUSH/LRANGE, TTL/EXPIRE, кэширование Cache-Aside и
инвалидацию. Позволяет запускать программу без внешнего сервера Redis.
"""

import time
from typing import Any, Dict, List, Optional


class _TTLEntry:
    __slots__ = ("data", "expires_at")

    def __init__(self, data, ttl):
        self.data = data
        self.expires_at = time.time() + ttl if ttl is not None else None

    def expired(self) -> bool:
        return self.expires_at is not None and time.time() > self.expires_at


class RedisEmulator:
    """Простая key-value обёртка, имитирующая redis.Redis."""

    def __init__(self):
        self._store: Dict[str, _TTLEntry] = {}

    @property
    def active(self) -> bool:
        return True

    def _get_entry(self, key: str):
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.expired():
            del self._store[key]
            return None
        return entry

    def _set(self, key: str, value, ttl: Optional[int]):
        if ttl is not None and ttl <= 0:
            # TTL 0 или меньше -> ключ истекает сразу
            self._store[key] = _TTLEntry(value, 0)
            self._store[key].expires_at = time.time() - 1
            return
        self._store[key] = _TTLEntry(value, ttl)

    # --- String / базовые операции ---
    def set(self, key, value, ex=None, nx=False, px=None, mapping=None):
        if mapping is not None:
            for k, v in mapping.items():
                self._set(k, v, ex)
            return True
        if nx and self._get_entry(key) is not None:
            return None
        self._set(key, value, ex if ex is not None else (px / 1000 if px else None))
        return True

    def get(self, key):
        entry = self._get_entry(key)
        if entry is None:
            return None
        return entry.data

    def getset(self, key, value):
        old = self.get(key)
        self._set(key, value, None)
        return old

    def delete(self, *keys) -> int:
        count = 0
        for k in keys:
            if k in self._store:
                del self._store[k]
                count += 1
        return count

    def exists(self, *keys) -> int:
        return sum(1 for k in keys if self._get_entry(k) is not None)

    def incr(self, key, amount=1) -> int:
        val = int(self.get(key) or 0) + amount
        self._set(key, val, None)
        return val

    def expire(self, key, seconds) -> int:
        entry = self._get_entry(key)
        if entry is None:
            return 0
        entry.expires_at = time.time() + seconds
        return 1

    def ttl(self, key) -> int:
        entry = self._store.get(key)
        if entry is None:
            return -2
        if entry.expires_at is None:
            return -1
        return max(0, int(entry.expires_at - time.time()))

    def keys(self, pattern="*") -> list:
        import fnmatch
        return [k for k in self._store if fnmatch.fnmatch(k, pattern)]

    def flushdb(self) -> bool:
        self._store.clear()
        return True

    # --- Hash ---
    def hset(self, key, field=None, value=None, mapping=None) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            entry = _TTLEntry({}, None)
            self._store[key] = entry
        h = entry.data
        count = 0
        if mapping:
            for f, v in mapping.items():
                if f not in h:
                    count += 1
                h[f] = v
        else:
            if field not in h:
                count += 1
            h[field] = value
        return count

    def hget(self, key, field):
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            return None
        return entry.data.get(field)

    def hgetall(self, key) -> dict:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            return {}
        return dict(entry.data)

    def hdel(self, key, *fields) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            return 0
        count = 0
        for f in fields:
            if f in entry.data:
                del entry.data[f]
                count += 1
        return count

    def hincrby(self, key, field, amount=1) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            entry = _TTLEntry({}, None)
            self._store[key] = entry
        val = int(entry.data.get(field, 0)) + amount
        entry.data[field] = val
        return val

    # --- List ---
    def rpush(self, key, *values) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, list):
            entry = _TTLEntry([], None)
            self._store[key] = entry
        entry.data.extend(values)
        return len(entry.data)

    def lpush(self, key, *values) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, list):
            entry = _TTLEntry([], None)
            self._store[key] = entry
        entry.data = list(values) + entry.data
        return len(entry.data)

    def lrange(self, key, start, end) -> list:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, list):
            return []
        lst = entry.data
        if end == -1:
            end = len(lst) - 1
        return lst[start:end + 1]

    def llen(self, key) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, list):
            return 0
        return len(entry.data)

    # --- Set ---
    def sadd(self, key, *values) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, set):
            entry = _TTLEntry(set(), None)
            self._store[key] = entry
        before = len(entry.data)
        entry.data.update(values)
        return len(entry.data) - before

    def smembers(self, key) -> set:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, set):
            return set()
        return set(entry.data)

    def srem(self, key, *values) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, set):
            return 0
        before = len(entry.data)
        for v in values:
            entry.data.discard(v)
        return before - len(entry.data)

    def scard(self, key) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, set):
            return 0
        return len(entry.data)

    # --- Sorted Set (ZSet) ---
    def zadd(self, key, mapping: Dict[str, float]) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            entry = _TTLEntry({}, None)
            self._store[key] = entry
        added = 0
        for member, score in mapping.items():
            if member not in entry.data:
                added += 1
            entry.data[member] = score
        return added

    def zscore(self, key, member):
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            return None
        return entry.data.get(member)

    def zrevrange(self, key, start, end, withscores=False) -> list:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            return []
        items = sorted(entry.data.items(), key=lambda kv: kv[1], reverse=True)
        if end == -1:
            end = len(items) - 1
        result = []
        for member, score in items[start:end + 1]:
            result.append((member, score) if withscores else member)
        return result

    def zrange(self, key, start, end) -> list:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            return []
        items = sorted(entry.data.items(), key=lambda kv: kv[1])
        if end == -1:
            end = len(items) - 1
        return [m for m, _ in items[start:end + 1]]

    def zcard(self, key) -> int:
        entry = self._get_entry(key)
        if entry is None or not isinstance(entry.data, dict):
            return 0
        return len(entry.data)