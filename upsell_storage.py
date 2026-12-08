"""Durable storage and API for the curated complementary-products catalogue."""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

from flask import jsonify, request

SHEET_TITLE = "Тех.Відділ — Супутні товари"
TAB_TITLE = "Повні пари"
HEADERS = [
    "Артикул основного", "Артикул супутнього", "Черга пропозиції",
    "Порядок у клітинці", "Основний товар", "Супутній товар",
    "URL фото супутнього", "URL супутнього",
    "Собівартість супутнього, грн", "Наявність супутнього",
    "URL фото основного", "URL основного",
    "Собівартість основного, грн",
]
FIELDS = [
    "primary_sku", "related_sku", "offer_queue", "cell_order",
    "primary_title", "related_title", "related_photo", "related_url",
    "related_cost", "related_stock", "primary_photo", "primary_url",
    "primary_cost",
]
MAX_ROWS = 25000
_lock = threading.RLock()
_staging: dict[str, dict[str, Any]] = {}
_cache: dict[str, Any] = {"at": 0.0, "rows": None}
_worksheet = None


def _clean(value):
    if value is None:
        return ""
    return str(value).strip()


def _sheet(get_client):
    global _worksheet
    if _worksheet is not None:
        return _worksheet
    client = get_client()
    try:
        spreadsheet = client.open(SHEET_TITLE)
    except Exception as exc:
        if "SpreadsheetNotFound" not in type(exc).__name__ and "not found" not in str(exc).lower():
            raise
        spreadsheet = client.create(SHEET_TITLE)
    try:
        ws = spreadsheet.worksheet(TAB_TITLE)
    except Exception:
        ws = spreadsheet.add_worksheet(title=TAB_TITLE, rows=1000, cols=len(HEADERS))
    existing = ws.row_values(1)
    if existing != HEADERS:
        ws.update(range_name="A1:M1", values=[HEADERS], value_input_option="RAW")
    _worksheet = ws
    return ws


def _read_rows(get_client, force=False):
    with _lock:
        if not force and _cache["rows"] is not None and time.time() - _cache["at"] < 30:
            return _cache["rows"]
        try:
            ws = _sheet(get_client)
        except Exception as exc:
            if "SpreadsheetNotFound" in type(exc).__name__ or "not found" in str(exc).lower():
                _cache.update(at=time.time(), rows=[])
                return []
            raise
        values = ws.get_all_values()
        rows = []
        for cells in values[1:]:
            cells = (cells + [""] * len(HEADERS))[:len(HEADERS)]
            if not any(_clean(v) for v in cells):
                continue
            row = dict(zip(FIELDS, cells))
            for key in ("related_cost", "primary_cost"):
                raw = _clean(row.get(key))
                try:
                    row[key] = float(raw) if raw else None
                except ValueError:
                    row[key] = None
            rows.append(row)
        _cache.update(at=time.time(), rows=rows)
        return rows


def _as_sheet_row(row):
    result = []
    for field in FIELDS:
        value = row.get(field, "")
        if value is None:
            value = ""
        result.append(value)
    return result


def register_upsell_routes(app, get_client: Callable):
    @app.get("/upsell/stats")
    def upsell_stats():
        try:
            rows = _read_rows(get_client)
            return jsonify({"products": len({r["primary_sku"] for r in rows}), "pairs": len(rows)})
        except Exception as exc:
            return jsonify({"message": "Не вдалося прочитати каталог: " + str(exc)[:220]}), 503

    @app.get("/upsell/search")
    def upsell_search():
        query = _clean(request.args.get("q")).casefold()
        if len(query) < 2:
            return jsonify({"items": []})
        try:
            rows = _read_rows(get_client)
            products = {}
            for row in rows:
                sku = _clean(row.get("primary_sku"))
                title = _clean(row.get("primary_title"))
                if query not in sku.casefold() and query not in title.casefold():
                    continue
                item = products.setdefault(sku, {
                    "sku": sku, "title": title, "photo": _clean(row.get("primary_photo")),
                    "related_count": 0,
                })
                item["related_count"] += 1
            items = sorted(products.values(), key=lambda x: (x["title"].casefold(), x["sku"]))[:50]
            return jsonify({"items": items})
        except Exception as exc:
            return jsonify({"message": "Не вдалося виконати пошук: " + str(exc)[:220]}), 503

    @app.get("/upsell/item")
    def upsell_item():
        sku = _clean(request.args.get("sku"))
        if not sku:
            return jsonify({"message": "Не вказано артикул основного товару."}), 400
        try:
            rows = [r for r in _read_rows(get_client) if _clean(r.get("primary_sku")) == sku]
            if not rows:
                return jsonify({"message": "Основний товар не знайдено."}), 404
            first = rows[0]
            primary = {
                "sku": sku, "title": first.get("primary_title"),
                "photo": first.get("primary_photo"), "url": first.get("primary_url"),
                "cost": first.get("primary_cost"),
            }
            related = [{
                "sku": r.get("related_sku"), "title": r.get("related_title"),
                "photo": r.get("related_photo"), "url": r.get("related_url"),
                "cost": r.get("related_cost"), "stock": r.get("related_stock"),
                "queue": r.get("offer_queue"), "cell_order": r.get("cell_order"),
            } for r in rows]
            return jsonify({"primary": primary, "related": related})
        except Exception as exc:
            return jsonify({"message": "Не вдалося відкрити товар: " + str(exc)[:220]}), 503

    @app.post("/upsell/import/chunk")
    def upsell_import_chunk():
        body = request.get_json(silent=True) or {}
        upload_id = _clean(body.get("upload_id"))
        start = body.get("start_index")
        rows = body.get("rows")
        if not upload_id or len(upload_id) > 100 or not isinstance(start, int) or start < 0:
            return jsonify({"message": "Некоректні дані імпорту."}), 400
        if not isinstance(rows, list) or not rows or len(rows) > 100:
            return jsonify({"message": "Пакет має містити від 1 до 100 пар."}), 400
        cleaned = []
        for offset, row in enumerate(rows):
            if not isinstance(row, dict):
                return jsonify({"message": "Некоректний рядок у пакеті."}), 400
            item = {field: row.get(field, "") for field in FIELDS}
            item["primary_sku"] = _clean(item["primary_sku"])
            item["related_sku"] = _clean(item["related_sku"])
            if not item["primary_sku"] or not item["related_sku"]:
                return jsonify({"message": "Відсутній артикул у парі №" + str(start + offset + 1) + "."}), 400
            for key in ("related_cost", "primary_cost"):
                value = item[key]
                if value in ("", None):
                    item[key] = ""
                else:
                    try:
                        item[key] = float(value)
                    except (TypeError, ValueError):
                        return jsonify({"message": "Некоректна собівартість у парі №" + str(start + offset + 1) + "."}), 400
            cleaned.append(item)
        with _lock:
            now = time.time()
            for key in list(_staging):
                if now - _staging[key]["at"] > 3600:
                    _staging.pop(key, None)
            stage = _staging.setdefault(upload_id, {"at": now, "rows": {}})
            if start + len(cleaned) > MAX_ROWS:
                return jsonify({"message": "Перевищено допустиму кількість пар (" + str(MAX_ROWS) + ")."}), 413
            for offset, item in enumerate(cleaned):
                stage["rows"][start + offset] = item
            stage["at"] = now
            count = len(stage["rows"])
        return jsonify({"status": "ok", "received": count})

    @app.post("/upsell/import/commit")
    def upsell_import_commit():
        body = request.get_json(silent=True) or {}
        upload_id = _clean(body.get("upload_id"))
        expected = body.get("expected_rows")
        if not upload_id or not isinstance(expected, int) or expected < 1 or expected > MAX_ROWS:
            return jsonify({"message": "Некоректні параметри підтвердження."}), 400
        with _lock:
            stage = _staging.get(upload_id)
            if not stage:
                return jsonify({"message": "Дані імпорту не знайдено. Завантажте файл ще раз."}), 409
            staged = stage["rows"]
            if len(staged) != expected or any(i not in staged for i in range(expected)):
                return jsonify({"message": "Не всі пари передані на сервер. Старий каталог не змінено."}), 409
            rows = [staged[i] for i in range(expected)]
            products = len({r["primary_sku"] for r in rows})
            try:
                ws = _sheet(get_client)
                needed = len(rows) + 1
                if ws.row_count < needed:
                    ws.add_rows(needed - ws.row_count)
                # Write the complete new data first. A failed update leaves the
                # previous catalogue intact; only after success remove any old tail.
                previous_values = ws.get_all_values()
                previous_last_row = len(previous_values)
                ws.update(
                    range_name=f"A1:M{needed}",
                    values=[HEADERS] + [_as_sheet_row(row) for row in rows],
                    value_input_option="RAW",
                )
                if previous_last_row > needed:
                    ws.batch_clear([f"A{needed + 1}:M{previous_last_row}"])
                _cache.update(at=0.0, rows=None)
                _staging.pop(upload_id, None)
            except Exception as exc:
                return jsonify({"message": "Не вдалося зберегти новий каталог. Попередні дані не підтверджено: " + str(exc)[:220]}), 503
        return jsonify({"status": "success", "message": "Каталог супутніх товарів повністю оновлено.", "products": products, "pairs": len(rows)})
