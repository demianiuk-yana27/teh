"""Read-only count of customers who agreed to leave a review after a call."""
import threading
import time
import uuid
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from collections import defaultdict

from flask import jsonify, request
from negative_reviews import parse_date
from call_review_analytics import _orders, _reviews, SHOP_ALIASES, SVIY_COMPANY_ID, BORNIATCO_COMPANY_ID, TOYVO_COMPANY_ID, BOTREBA_COMPANY_ID
from call_review_preview import _shops
from negative_reviews import Shop

_lock = threading.Lock()
_state = {"status": "idle", "message": "Готово до запуску."}
_context = None

_FALLBACK = {
    "свій": ("Свій інтернет магазин", SVIY_COMPANY_ID),
    "borniatco": ("Borniatco", BORNIATCO_COMPANY_ID),
    "borniatco🥇": ("Borniatco", BORNIATCO_COMPANY_ID),
    "toyvo - дроп": ("ToyVo", TOYVO_COMPANY_ID),
    "botreba -дроп": ("BoTreba", BOTREBA_COMPANY_ID),
    "botreba дроп": ("BoTreba", BOTREBA_COMPANY_ID),
}


def _reason(exc):
    if isinstance(exc, HTTPError):
        return "Prom HTTP " + str(exc.code)
    if isinstance(exc, TimeoutError):
        return "перевищено час очікування Prom"
    if isinstance(exc, URLError):
        return "помилка з'єднання з Prom"
    message = str(exc)
    if message.startswith(("Не підтверджено перемикання", "Відсутній CSRF", "Prom повернув", "Некоректна", "Повторний", "Перевищено")):
        return message[:180]
    return type(exc).__name__


def _match_counts(orders, reviewed, since, until):
    per_day = defaultdict(lambda: {"agreed": set(), "left": set()})
    for (shop, order_key), entries in orders.items():
        agreed_entries = [item for item in entries if item["label"] == "так"]
        if not agreed_entries:
            continue
        identifiers = {str(value) for item in agreed_entries for value in (item.get("order"), item.get("external_id")) if value}
        if not identifiers:
            continue
        published = {published_date for identifier in identifiers for published_date in reviewed.get(shop, {}).get(identifier, [])}
        for item in agreed_entries:
            key = (shop, order_key)
            day = item["created"]
            if not since <= day <= until:
                continue
            per_day[day]["agreed"].add(key)
            if any(day <= published_date <= date.today() for published_date in published):
                per_day[day]["left"].add(key)
    rows = []
    day = since
    while day <= until:
        counts = per_day[day]
        rows.append({
            "date": day.isoformat(),
            "agreed": len(counts["agreed"]),
            "left": len(counts["left"]),
        })
        day += timedelta(days=1)
    return rows


def _run(login_map, run_id, retry=False):
    global _state, _context
    try:
        context = _context
        if not context:
            raise RuntimeError("Немає активного періоду для перевірки.")
        since, until, orders = context["since"], context["until"], context["orders"]
        if not retry:
            _state = {"status": "running", "run_id": run_id, "message": "Збираємо замовлення з таблиці «Відгуки 2026»…"}
            orders, source_stats, _ = _orders(since, until, False)
            context["orders"] = orders
            context["source_stats"] = dict(source_stats)
            context["reviewed"] = {}
            context["failed"] = {}
            context["unknown"] = {}
        shops = _shops()
        selected = sorted({shop for (shop, _), entries in orders.items() if any(x["label"] == "так" for x in entries)})
        pending = sorted(context["failed"] if retry else set(selected) - set(context["reviewed"]) - set(context["failed"]) - set(context["unknown"]))
        if retry:
            pending = sorted(set(context["failed"]) | set(context["unknown"]))
        cutoff = date.today()
        for index, shop_name in enumerate(pending, 1):
            _state = {
                "status": "running", "run_id": run_id,
                "message": f"Перевіряємо магазини в Prom: {index}/{len(pending)} — {shop_name}",
            }
            directory_name = SHOP_ALIASES.get(shop_name, shop_name)
            info = shops.get(directory_name) or shops.get(shop_name)
            if not info and shop_name in _FALLBACK:
                info = Shop(*_FALLBACK[shop_name])
            if not info:
                context["unknown"][shop_name] = "немає в довіднику магазинів"
                continue
            accounts = login_map.get(str(info.id)) or login_map.get(info.id) or []
            if not accounts:
                context["unknown"][shop_name] = "немає доступного акаунта Prom"
                continue
            reasons = []
            success = None
            for account in accounts:
                for attempt in range(2):
                    try:
                        success = _reviews(info, account, since, cutoff, False)
                        break
                    except Exception as exc:
                        reason = _reason(exc)
                        if reason not in reasons:
                            reasons.append(reason)
                        if isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                            break
                        if isinstance(exc, ValueError):
                            break
                        if attempt == 0:
                            time.sleep(1.5)
                if success is not None:
                    break
            if success is None:
                context["failed"][shop_name] = "; ".join(reasons) or "невідома помилка Prom"
            else:
                found, inspected, missing_ids = success
                context["reviewed"][shop_name] = found
                context["failed"].pop(shop_name, None)
                context["unknown"].pop(shop_name, None)
                context.setdefault("shop_stats", {})[shop_name] = {
                    "reviews_seen": inspected,
                    "reviews_without_order_id": missing_ids,
                }

        rows = _match_counts(orders, context["reviewed"], since, until)
        source_stats = context.get("source_stats", {})
        labels = {key[6:]: value for key, value in source_stats.items() if key.startswith("label:")}
        column_labels = {key[13:]: value for key, value in source_stats.items() if key.startswith("column_label:")}
        column_nonempty = {key[16:]: value for key, value in source_stats.items() if key.startswith("column_nonempty:")}
        column_other = {key[13:]: value for key, value in source_stats.items() if key.startswith("column_other:")}
        tabs = {key[4:-10]: value for key, value in source_stats.items() if key.startswith("tab:") and key.endswith(":in_period")}
        shop_source = {}
        for (source_shop, _), entries in orders.items():
            item_count = len(entries)
            agreed_count = sum(1 for item in entries if item["label"] == "так")
            bucket = shop_source.setdefault(source_shop, {"rows": 0, "agreed": 0})
            bucket["rows"] += item_count
            bucket["agreed"] += agreed_count
        diagnostics = {
            "source": {
                "rows_seen": source_stats.get("rows_seen", 0),
                "in_period": source_stats.get("in_period", 0),
                "invalid_date": source_stats.get("invalid_date", 0),
                "outside_period": source_stats.get("outside_period", 0),
                "selected_rows": source_stats.get("selected", 0),
                "missing_identity": source_stats.get("missing_identity", 0),
                "excluded_shop_rows": source_stats.get("excluded_shop_rows", 0),
                "labels": labels, "tabs": tabs,
                "column_labels": column_labels, "column_nonempty": column_nonempty,
                "column_other": column_other,
                "shops": [{"name": name, **values} for name, values in sorted(shop_source.items())],
            },
            "prom_by_shop": context.get("shop_stats", {}),
        }
        total_agreed = sum(row["agreed"] for row in rows)
        total_left = sum(row["left"] for row in rows)
        failed = [{"name": name, "error": error} for name, error in sorted(context["failed"].items())]
        unknown = [{"name": name, "error": error} for name, error in sorted(context["unknown"].items())]
        problems = failed + unknown
        if not selected:
            status = "success"
            message = "За вибраний період немає замовлень із міткою «так»."
        elif problems:
            status = "partial"
            message = f"Частково перевірено: погодились — {total_agreed}, залишили відгук — {total_left}. Не вдалося перевірити {len(problems)} магазинів. Можна повторити невдалі."
        else:
            status = "success"
            message = f"Перевірку завершено: погодились залишити відгук — {total_agreed}, справді залишили — {total_left}."
        _state = {
            "status": status, "run_id": run_id, "since": since.isoformat(), "until": until.isoformat(),
            "message": message, "rows": rows, "agreed": total_agreed, "left": total_left,
            "checked_shops": len(context["reviewed"]), "total_shops": len(selected),
            "failed": failed, "unknown": unknown,
            "shop_stats": context.get("shop_stats", {}),
            "diagnostics": diagnostics,
        }
    except Exception as exc:
        _state = {"status": "error", "run_id": run_id, "message": str(exc)[:300]}
    finally:
        _lock.release()


def register(app, login_map_fn):
    @app.route("/call-reviews/after-call/start", methods=["POST"])
    def call_reviews_after_call_start():
        global _state, _context
        body = request.get_json(silent=True) or {}
        since, until = parse_date(body.get("since")), parse_date(body.get("until"))
        if not since or not until or since > until:
            return jsonify({"error": "Невірний діапазон дат"}), 400
        if until > date.today():
            return jsonify({"error": "Майбутні дати не підтримуються"}), 400
        if (until - since).days > 90:
            return jsonify({"error": "Максимальний діапазон — 90 днів"}), 400
        if not _lock.acquire(False):
            return jsonify({"error": "Перевірка вже виконується"}), 409
        run_id = uuid.uuid4().hex
        _context = {"since": since, "until": until, "orders": {}, "reviewed": {}, "failed": {}, "unknown": {}, "shop_stats": {}}
        _state = {"status": "running", "run_id": run_id, "message": "Запускаємо перевірку…"}
        try:
            threading.Thread(target=_run, args=(login_map_fn(), run_id, False), daemon=True).start()
        except Exception:
            _lock.release()
            raise
        return jsonify({"status": "started", "run_id": run_id})

    @app.route("/call-reviews/after-call/retry", methods=["POST"])
    def call_reviews_after_call_retry():
        global _state
        if not _context:
            return jsonify({"error": "Спочатку запустіть перевірку за період."}), 400
        if not (_context.get("failed") or _context.get("unknown")):
            return jsonify({"error": "Немає магазинів для повторної перевірки."}), 400
        if not _lock.acquire(False):
            return jsonify({"error": "Перевірка вже виконується"}), 409
        run_id = uuid.uuid4().hex
        _state = {"status": "running", "run_id": run_id, "message": "Повторно перевіряємо магазини…"}
        try:
            threading.Thread(target=_run, args=(login_map_fn(), run_id, True), daemon=True).start()
        except Exception:
            _lock.release()
            raise
        return jsonify({"status": "started", "run_id": run_id})

    @app.route("/call-reviews/after-call/status", methods=["GET"])
    def call_reviews_after_call_status():
        return jsonify(_state)
