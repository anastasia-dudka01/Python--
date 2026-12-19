"""Эмуляция документного хранилища MongoDB (лабораторная №13, вариант 7).

Реализует подмножество интерфейса pymongo поверх встроенной коллекции:
CRUD, поиск по условию, операторы сравнения, обновление $set, удаление,
вложенные документы, массивы, индексы и агрегацию (aggregation pipeline).
Это позволяет запускать программу без внешнего сервера MongoDB.

Основная сущность варианта 7 - автомобиль (car).
"""

import time
from typing import Any, Callable, Dict, List, Optional


class Collection:
    """Коллекция документов, имитирующая pymongo Collection."""

    def __init__(self, name: str, index_fields: List[str] | None = None):
        self.name = name
        self._docs: Dict[Any, dict] = {}
        self._indexes: Dict[str, Dict[Any, list]] = {}
        if index_fields:
            for f in index_fields:
                self.create_index([(f, 1)])

    def _oid(self):
        return f"{int(time.time()*1000)}-{len(self._docs)+1}"

    # --- CRUD ---
    def insert_one(self, doc: dict) -> dict:
        doc = dict(doc)
        _id = doc.pop("_id", self._oid())
        doc["_id"] = _id
        self._docs[_id] = doc
        self._reindex(doc)
        return {"inserted_id": _id}

    def insert_many(self, docs: List[dict]) -> dict:
        for d in docs:
            self.insert_one(d)
        return {"inserted_count": len(docs)}

    def find_one(self, query: Optional[Dict[str, Any]] = None,
                 projection: Optional[Dict[str, Any]] = None) -> Optional[dict]:
        for d in self._docs.values():
            if _match(d, query or {}):
                return _project(d, projection or {})
        return None

    def find(self, query: Optional[Dict[str, Any]] = None,
             projection: Optional[Dict[str, Any]] = None,
             sort: Optional[List[tuple]] = None) -> "Cursor":
        return Cursor(list(self._docs.values()), query or {}, projection, sort)

    def update_one(self, query: Dict[str, Any],
                   update: Optional[Dict[str, Any]] = None) -> dict:
        for _id, d in list(self._docs.items()):
            if _match(d, query):
                if update and "$set" in update:
                    _apply_set(d, update["$set"])
                elif update:
                    d.update(update)
                self._reindex(d)
                return {"matched_count": 1, "modified_count": 1}
        return {"matched_count": 0, "modified_count": 0}

    def update_many(self, query: Dict[str, Any], update: Dict[str, Any]) -> dict:
        count = 0
        for _id, d in list(self._docs.items()):
            if _match(d, query):
                if "$set" in update:
                    _apply_set(d, update["$set"])
                count += 1
        self._rebuild_index()
        return {"matched_count": count, "modified_count": count}

    def delete_one(self, query: Dict[str, Any]) -> dict:
        for _id in list(self._docs.keys()):
            if _match(self._docs[_id], query):
                del self._docs[_id]
                self._rebuild_index()
                return {"deleted_count": 1}
        return {"deleted_count": 0}

    def delete_many(self, query: Dict[str, Any]) -> dict:
        to_delete = [i for i, d in self._docs.items() if _match(d, query)]
        for _id in to_delete:
            del self._docs[_id]
        self._rebuild_index()
        return {"deleted_count": len(to_delete)}

    def count_documents(self, query: Optional[Dict[str, Any]] = None) -> int:
        return sum(1 for d in self._docs.values() if _match(d, query or {}))

    # --- Индексы ---
    def create_index(self, keys: List[tuple]) -> str:
        """Создаёт простой индекс по полям (учитывается первое поле)."""
        field = keys[0][0]
        self._indexes[field] = {}
        for d in self._docs.values():
            val = _get_path(d, field)
            self._indexes[field].setdefault(_hashable(val), []).append(d["_id"])
        return f"{field}_1"

    def _reindex(self, doc: dict) -> None:
        for field, idx in self._indexes.items():
            val = _hashable(_get_path(doc, field))
            idx.setdefault(val, []).append(doc["_id"])

    def _rebuild_index(self) -> None:
        for field in list(self._indexes):
            self._indexes[field] = {}
        for d in self._docs.values():
            self._reindex(d)

    def explain_indexes(self) -> list:
        return [{"name": f"{f}_1", "key": {f: 1}, "documents": len(v)}
                for f, v in self._indexes.items()]

    # --- Агрегация ---
    def aggregate(self, pipeline: List[Dict[str, Any]]) -> List[dict]:
        """Выполняет упрощённый aggregation pipeline: $match, $group, $sort, $unwind."""
        data = [dict(d) for d in self._docs.values()]
        for stage in pipeline:
            if "$match" in stage:
                data = [d for d in data if _match(d, stage["$match"])]
            elif "$unwind" in stage:
                out = []
                field = stage["$unwind"]
                key = field[1:] if field.startswith("$") else field
                for d in data:
                    arr = d.get(key, [])
                    for item in arr:
                        copy = dict(d)
                        copy[key] = item
                        out.append(copy)
                data = out
            elif "$group" in stage:
                group = stage["$group"]
                _id_expr = group["_id"]
                groups = {}
                for d in data:
                    key = _group_key(d, _id_expr)
                    acc = groups.setdefault(_hashable(key), {"_id": key})
                    for out_field, expr in group.items():
                        if out_field == "_id":
                            continue
                        groups[_hashable(key)][out_field] = _aggregate(acc, expr, d)
                data = list(groups.values())
                data_array = [_dictify_acc(x) for x in data]
                data = data_array
            elif "$sort" in stage:
                for field, direction in stage["$sort"].items():
                    data.sort(key=lambda d: _get_path(d, field), reverse=(direction == -1))
        return data


class Cursor:
    """Ленивый курсор, повторяющий основные методы pymongo Cursor."""

    def __init__(self, docs: List[dict], query: dict, projection: dict,
                 sort: Optional[List[tuple]]):
        self._docs = [d for d in docs if _match(d, query)]
        self._projection = projection
        if sort:
            for field, direction in sort:
                self._docs.sort(key=lambda d: _get_path(d, field),
                                reverse=(direction == -1))

    def sort(self, field, direction=1):
        self._docs.sort(key=lambda d: _get_path(d, field),
                        reverse=(direction == -1))
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def to_list(self, length: Optional[int] = None) -> list:
        docs = self._docs[:length] if length else self._docs
        return [_project(d, self._projection) for d in docs]

    def __len__(self):
        return len(self._docs)

    def __iter__(self):
        for d in self._docs:
            yield _project(d, self._projection)


class MongoEmulator:
    """Точка входа: возвращает коллекции по имени (аналог db.collection)."""

    def __init__(self, **kwargs):
        self._collections: Dict[str, Collection] = {}

    def __getitem__(self, name: str) -> Collection:
        return self.get_collection(name)

    def get_collection(self, name: str) -> Collection:
        if name not in self._collections:
            self._collections[name] = Collection(name)
        return self._collections[name]

    def list_collection_names(self) -> list:
        return list(self._collections.keys())


# --- Вспомогательные функции ---

def _hashable(value):
    if isinstance(value, (list, dict)):
        import json
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return value


def _get_path(doc: dict, path: str):
    parts = [p for p in str(path).split(".") if p]
    cur = doc
    for p in parts:
        key = p[1:] if p.startswith("$") else p
        if isinstance(cur, dict):
            cur = cur.get(key)
        else:
            return None
    return cur


def _apply_op(value, op: dict) -> bool:
    """Проверяет значение поля документа против оператора запроса ($gte, $in...).

    Каждая ветка возвращает результат ровно для своего оператора; при
    совпадении оператора проверяется условие, иначе переходим дальше.
    """
    op = dict(op)
    for operator, operand in op.items():
        if operator == "$gte":
            if value is None or value < operand:
                return False
        elif operator == "$gt":
            if value is None or value <= operand:
                return False
        elif operator == "$lte":
            if value is None or value > operand:
                return False
        elif operator == "$lt":
            if value is None or value >= operand:
                return False
        elif operator == "$ne":
            if value == operand:
                return False
        elif operator == "$in":
            if value not in operand:
                return False
        elif operator == "$nin":
            if value in operand:
                return False
        elif operator == "$exists":
            present = value is not None
            if present != bool(operand):
                return False
        elif operator == "$regex":
            import re
            if value is None or re.search(operand, str(value)) is None:
                return False
        else:
            return False
    return True


def _match(doc: dict, query: Dict[str, Any]) -> bool:
    for key, cond in query.items():
        value = _get_path(doc, key)
        if isinstance(value, list) and not (isinstance(cond, dict)
                                            and any(k.startswith("$") for k in cond)):
            # поиск по элементу массива: документ подходит, если элемент в списке
            if cond not in value:
                return False
            continue
        if isinstance(cond, dict) and any(k.startswith("$") for k in cond):
            if isinstance(value, list):
                if any(_apply_op(item, cond) for item in value):
                    continue
                return False
            if not _apply_op(value, cond):
                return False
        else:
            if value != cond:
                return False
    return True


def _apply_set(doc: dict, update: Dict[str, Any]) -> None:
    for key, value in update.items():
        parts = key.split(".")
        cur = doc
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        if parts[-1] == "$":
            if isinstance(cur, list):
                cur.append(value)
        else:
            if isinstance(cur, list):
                cur[int(parts[-1])] = value
            else:
                cur[parts[-1]] = value


def _project(doc: dict, projection: dict) -> dict:
    if not projection:
        return doc
    if "_id" in projection and not projection["_id"]:
        result = dict(doc)
        result.pop("_id", None)
        return result
    result = {}
    for f in projection:
        result[f] = doc.get(f)
    return result


def _group_key(doc: dict, id_expr) -> Any:
    if id_expr is None:
        return None
    if isinstance(id_expr, str):
        return _get_path(doc, id_expr[1:] if id_expr.startswith("$") else id_expr)
    if isinstance(id_expr, dict):
        return {k: _get_path(doc, v) if isinstance(v, str) and v.startswith("$") else v
                for k, v in id_expr.items()}
    return id_expr


def _aggregate(acc: dict, expr: Any, doc: dict):
    if not isinstance(expr, dict):
        return expr
    if "$sum" in expr:
        val = expr["$sum"]
        if val == 1:
            acc["__sum"] = acc.get("__sum", 0) + 1
        else:
            acc["__sum"] = acc.get("__sum", 0) + (_get_path(doc, val)
                                                  if isinstance(val, str) else val)
        return acc["__sum"]
    if "$avg" in expr:
        vals = acc.setdefault("__vals", [])
        val = _get_path(doc, expr["$avg"]) if isinstance(expr["$avg"], str) else expr["$avg"]
        vals.append(val)
        return sum(vals) / len(vals)
    if "$count" in expr:
        acc["__count"] = acc.get("__count", 0) + 1
        return acc["__count"]
    if "$max" in expr:
        val = _get_path(doc, expr["$max"])
        cur = acc.get("__max")
        acc["__max"] = val if cur is None else max(cur, val)
        return acc["__max"]
    if "$min" in expr:
        val = _get_path(doc, expr["$min"])
        cur = acc.get("__min")
        acc["__min"] = val if cur is None else min(cur, val)
        return acc["__min"]
    return expr


def _dictify_acc(doc: dict) -> dict:
    return {k: v for k, v in doc.items()
            if not k.startswith("__")}