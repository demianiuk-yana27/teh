"""Read-only Prom promo-code usage analytics via Prom GraphQL."""
import json, re, threading, uuid, urllib.request, urllib.error, time, random
from datetime import date, datetime
from urllib.parse import urlsplit
from flask import jsonify, request
from negative_review_api import _switch

_run_lock = threading.Lock()
_state_lock = threading.Lock()
_state = {"status": "idle", "failed": [], "results": []}
_GRAPHQL_URL = "https://accio.prom.ua/graphql"
_MAX_PAGES = 1000
_QUERY = """query specialOffersListQuery($companyId: Int!, $filters: SpecialOfferFilters, $page: Int!, $perPage: Int!) {
  specialOffers(companyId: $companyId, filters: $filters, page: $page, perPage: $perPage) {
    total
    pages
    specialOffers {
      id
      name
      type
      status
      promocode
      discountAmount
      discountType
      dateStart
      dateEnd
      applyMinOrderTotal
      applyWithDiscount
      applyForWholesale
      maxUseAmount
      currentUseAmount
      productIds
      groupIds
    }
  }
}"""


def _date(value):
    value = str(value or "").strip()
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value[:19], fmt).date()
        except ValueError:
            pass
    return None


def _category(name):
    normalized = re.sub(r"[^a-zа-яіїєґ0-9]", "", str(name or "").casefold())
    # Менеджери іноді помиляються в написанні слова «Негативні»:
    # Негативний, Негатиивні, Негатативні тощо.
    if normalized.startswith("негат"):
        return "negative"
    if "техвідділ" in normalized:
        return "tech"
    return "other"


def _graphql_page(opener, csrf, company_id, page):
    payload = {
        "operationName": "specialOffersListQuery",
        "query": _QUERY,
        "variables": {
            "companyId": int(company_id),
            "filters": {"status": ["pending", "active", "finished"]},
            "page": int(page),
            "perPage": 100,
        },
    }
    req = urllib.request.Request(
        _GRAPHQL_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "Origin": "https://my.prom.ua",
            "Referer": "https://my.prom.ua/cms/special_offer?page=1&per_page=100",
            "X-CSRFToken": csrf,
            "X-Requested-With": "XMLHttpRequest",
        },
        method="POST",
    )
    for attempt in range(4):
        try:
            with opener.open(req, timeout=35) as response:
                if response.status != 200:
                    raise ValueError("Prom GraphQL HTTP " + str(response.status))
                raw = response.read(5_000_001)
            if len(raw) > 5_000_000:
                raise ValueError("Відповідь Prom GraphQL завелика.")
            data = json.loads(raw.decode("utf-8"))
            if data.get("errors"):
                messages = "; ".join(str(e.get("message") or e) for e in data["errors"][:3])
                raise ValueError("Prom GraphQL: " + messages[:220])
            result = (data.get("data") or {}).get("specialOffers")
            if not isinstance(result, dict):
                raise ValueError("Prom GraphQL не повернув data.specialOffers.")
            offers = result.get("specialOffers")
            if not isinstance(offers, list):
                raise ValueError("Prom GraphQL не повернув список specialOffers.")
            return result
        except urllib.error.HTTPError as exc:
            if attempt == 3 or exc.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(min(2 ** attempt, 8) + random.uniform(0, .4))
    raise RuntimeError("Prom GraphQL тимчасово недоступний.")


def _shop_offers(shop, accounts, since, until):
    errors = []
    for account in accounts:
        try:
            opener, csrf = _switch(account, complete=True)
            output, page = [], 1
            while page <= _MAX_PAGES:
                result = _graphql_page(opener, csrf, shop.id, page)
                offers = result["specialOffers"]
                pages = int(result.get("pages") or 1)
                for offer in offers:
                    # Prom returns the complete special-offer list; only promo-code offers
                    # are relevant to this report.
                    offer_type = str(offer.get("type") or "").casefold()
                    promo = str(offer.get("promocode") or "").strip()
                    if "promo" not in offer_type and not promo:
                        continue
                    started = _date(offer.get("dateStart"))
                    if not started or not since <= started <= until:
                        continue
                    amount_raw = offer.get("discountAmount")
                    try:
                        amount = float(str(amount_raw).replace(",", ".")) if amount_raw is not None else None
                    except (TypeError, ValueError):
                        amount = None
                    try:
                        usage = int(offer.get("currentUseAmount") or 0)
                    except (TypeError, ValueError):
                        raise ValueError("Некоректне currentUseAmount в акції " + str(offer.get("id")))
                    name = str(offer.get("name") or "").strip()
                    output.append({
                        "shop_id": str(shop.id),
                        "title": name or str(offer.get("promocode") or offer.get("id") or "Без назви"),
                        "category": _category(name),
                        "date": started.isoformat(),
                        "used": usage > 0,
                        "usage": usage,
                        "amount": amount,
                        "discount_type": offer.get("discountType"),
                        "promocode": promo,
                        "offer_id": str(offer.get("id") or ""),
                    })
                if not offers or page >= pages:
                    break
                page += 1
            else:
                raise ValueError("Перевищено ліміт сторінок Prom GraphQL.")
            return output
        except Exception as exc:
            errors.append(type(exc).__name__ + ": " + str(exc)[:180])
    raise RuntimeError("; ".join(errors) or "Не вдалося відкрити магазин.")


def _aggregate(rows):
    result = {"negative": {}, "tech": {}, "totals": {}}
    for category in ("negative", "tech"):
        for row in rows:
            if row["category"] != category:
                continue
            item = result[category].setdefault(row["shop_id"], {
                "offered": 0, "used": 0, "offered_amount": 0.0, "used_amount": 0.0, "amount_missing": 0})
            item["offered"] += 1
            item["used"] += int(row["used"])
            if row["amount"] is None:
                item["amount_missing"] += 1
            else:
                item["offered_amount"] += row["amount"]
                if row["used"]:
                    item["used_amount"] += row["amount"]
        total = {k: 0 for k in ("offered", "used", "offered_amount", "used_amount", "amount_missing")}
        for item in result[category].values():
            for key in total:
                total[key] += item[key]
        result["totals"][category] = total
    for group in (result["negative"], result["tech"]):
        for item in group.values():
            item["offered_amount"] = round(item["offered_amount"], 2)
            item["used_amount"] = round(item["used_amount"], 2)
    for item in result["totals"].values():
        item["offered_amount"] = round(item["offered_amount"], 2)
        item["used_amount"] = round(item["used_amount"], 2)
    return result


def register(app, shops_fn, mapping_fn):
    def worker(start, end, run_id):
        global _state
        failed, rows = [], []
        try:
            shops, mapping = shops_fn(), mapping_fn()
            for index, shop in enumerate(shops, 1):
                with _state_lock:
                    _state.update({"status": "running", "message": f"{index}/{len(shops)} — {shop.name}: збираємо промокоди…",
                                   "current": index, "total": len(shops), "failed": failed[:]})
                accounts = mapping.get(str(shop.id), [])
                if not accounts:
                    failed.append({"id": str(shop.id), "name": shop.name, "error": "Немає підтвердженого sign-to ID."})
                    continue
                try:
                    found = _shop_offers(shop, accounts, start, end)
                    for item in found:
                        item["shop_name"] = shop.name
                    rows.extend(found)
                except Exception as exc:
                    failed.append({"id": str(shop.id), "name": shop.name, "error": str(exc)[:240]})
            aggregate = _aggregate(rows)
            unknown = [r for r in rows if r["category"] == "other"]
            _state = {"status": "partial" if failed else "success", "run_id": run_id,
                      "since": start.isoformat(), "until": end.isoformat(),
                      "message": f"Завершено. Магазинів: {len(shops)}; промокодів: {sum(aggregate['totals'][k]['offered'] for k in ('negative','tech'))}; невдалих магазинів: {len(failed)}.",
                      "current": len(shops), "total": len(shops), "failed": failed,
                      "aggregate": aggregate, "unknown_count": len(unknown),
                      "unknown_examples": [{"shop": r["shop_name"], "title": r["title"]} for r in unknown[:30]],
                      "shops": [{"id": str(s.id), "name": s.name} for s in shops],
                      "amount_missing": sum(1 for r in rows if r["category"] in ("negative","tech") and r["amount"] is None),
                      "rows": rows}
        except Exception as exc:
            _state = {"status": "error", "run_id": run_id, "message": type(exc).__name__ + ": " + str(exc)[:240], "failed": failed}
        finally:
            _run_lock.release()

    @app.post("/temporary/promo-usage/start")
    def promo_usage_start():
        global _state
        body = request.get_json(silent=True) or {}
        try:
            start, end = date.fromisoformat(body.get("since", "")), date.fromisoformat(body.get("until", ""))
            if start > end:
                raise ValueError()
        except (ValueError, TypeError):
            return jsonify({"status": "error", "message": "Оберіть коректний період дат."}), 400
        if not _run_lock.acquire(False):
            return jsonify({"status": "busy", "message": "Підрахунок промокодів уже виконується."}), 409
        run_id = uuid.uuid4().hex
        _state = {"status": "running", "run_id": run_id, "since": start.isoformat(), "until": end.isoformat(),
                  "current": 0, "total": 0, "failed": [], "message": "Запускаємо перевірку магазинів…"}
        threading.Thread(target=worker, args=(start, end, run_id), daemon=True).start()
        return jsonify({"status": "started", "run_id": run_id})

    @app.get("/temporary/promo-usage/status")
    def promo_usage_status():
        response = jsonify(_state)
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
