"""Часть II. Нереляционная БД Redis и кэширование (лабораторная №11).

Redis используется как кэш для часто запрашиваемых данных (состояние заказа,
данные автомобиля). Реализованы основные операции SET, GET, DELETE, EXPIRE,
INCR и паттерн Cache-Aside с TTL.
"""

import json


class RedisCache:
    """Простая обёртка над Redis-клиентом.

    В учебных условиях позволяет запускать программу даже без запущенного
    сервера Redis: если redis-py недоступен или подключение не установлено,
    используется встроенный словарь (fallback). При этом сохраняется тот же
    интерфейс, что у redis.Redis.
    """

    def __init__(self, host="localhost", port=6379, use_real=True, ttl=60):
        self.default_ttl = ttl
        self._real = None
        if use_real:
            try:
                import redis  # noqa: F401
                self._real = redis.Redis(host=host, port=port, decode_responses=True)
                self._real.ping()
            except Exception:
                self._real = None
        if self._real is None:
            # fallback хранилище в памяти
            self._fallback = {}
            self._fallback_ttl = {}

    @property
    def active(self):
        return self._real is not None

    def set(self, key, value, ex=None, mapping=None):
        ttl = ex if ex is not None else self.default_ttl
        if self._real is not None:
            if mapping is not None:
                self._real.hset(key, mapping=mapping)
            else:
                self._real.set(key, value, ex=ttl)
        else:
            if mapping is not None:
                self._fallback[key] = mapping
            else:
                self._fallback[key] = value
            self._fallback_ttl[key] = ttl

    def get(self, key):
        if self._real is not None:
            value = self._real.get(key)
            return value
        if key in self._fallback:
            return self._fallback[key]
        return None

    def delete(self, key):
        if self._real is not None:
            return self._real.delete(key)
        self._fallback.pop(key, None)

    def incr(self, key):
        if self._real is not None:
            return self._real.incr(key)
        self._fallback[key] = self._fallback.get(key, 0) + 1
        return self._fallback[key]

    def expire(self, key, seconds):
        if self._real is not None:
            return self._real.expire(key, seconds)
        return True

    def ttl(self, key):
        if self._real is not None:
            return self._real.ttl(key)
        ttl = self._fallback_ttl.get(key)
        return ttl if ttl is not None else -2


class CacheService:
    """Сервис кэширования с паттерном Cache-Aside.

    Запрос -> проверить кэш -> (если есть) вернуть
           -> (если нет) загрузить из источника -> записать в кэш с TTL
           -> вернуть.
    При изменении данных кэш инвалидируется (delete).
    """

    def __init__(self, cache: RedisCache):
        self.cache = cache

    def get_or_load(self, key, loader, ttl=None):
        """Возвращает данные из кэша или загружает через loader()."""
        cached = self.cache.get(key)
        if cached is not None:
            return cached, True  # cache hit
        data = loader()
        self.cache.set(key, data, ex=ttl)
        return data, False  # cache miss

    def invalidate(self, key):
        self.cache.delete(key)

    def get_cached_state(self, order_id: int):
        key = f"order:{order_id}:state"
        cached = self.cache.get(key)
        if cached is not None:
            return json.loads(cached), True
        return None, False

    def store_state(self, order_id: int, state: dict, ttl=None):
        self.cache.set(f"order:{order_id}:state", json.dumps(state, ensure_ascii=False), ex=ttl)


# --- Демонстрация 5 операций Redis ---
def demo_redis(cache: RedisCache):
    print("\n=== Redis операции ===")
    cache.set("car:1", "Lada Vesta")
    print("SET car:1, GET =", cache.get("car:1"))

    cache.expire("car:1", 60)
    print("EXPIRE car:1 (60с), TTL =", cache.ttl("car:1"))

    for _ in range(3):
        cache.incr("requests_count")
    print("INCR requests_count x3 =", cache.get("requests_count"))

    cache.set("greeting", "hello", ex=10)
    cache.delete("greeting")
    print("DELETE greeting, GET =", cache.get("greeting"))