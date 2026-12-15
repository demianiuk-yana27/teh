"""Read-only Prom promo-code usage analytics across active shops."""
import html
import re
import threading
import uuid
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, parse_qs

from flask import jsonify, request
from negative_review_api import _switch

_lock = threading.Lock()
_state = {"status": "idle", "failed": [], "results": []}
_BASE = "https://my.prom.ua/cms/special_offer?page={page}&per_page=100"
_MAX_PAGES = 1000


def _clean(value):
    return re.sub(r"\\s+", " ", html.unescape(str(value or ""))).strip()


def _date(value):
    value = _clean(value)
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d"):
        try:
            return date.fromisoformat(value) if fmt == "%Y-%m-%d" else date.strptime(value, fmt)
        except (ValueError, TypeError):
            pass
    return None


class _OffersParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.links = []
        self.row = None
        self.cell = None
        self.anchor = None
        self.headers = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "tr":
            self.row = []
        elif self.row is not None and tag in ("td", "th"):
            self.cell = {"text": "", "anchors": []}
            self.row.append(self.cell)
        elif tag == "a":
            href = attrs.get("href", "")
            if href:
                self.links.append(href)
            if self.cell is not None:
                self.anchor = {"text": "", "href": href}
                self.cell["anchors"].append(self.anchor)

    def handle_endtag(self, tag):
        if tag == "a":
            self.anchor = None
        elif tag in ("td", "th"):
            self.cell = None
        elif tag == "tr":
            if self.row:
                values = [_clean(c["text"]) for c in self.row]
                if any(values):
                    if any("назва акц" in v.casefold() for v in values):
                        self.headers = values
                    else:
                        self.rows.append(self.row)
            self.row = None
            self.cell = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell["text"] += data
            if self.anchor is not None:
                self.anchor["text"] += data


def _offer_rows(raw, shop_id, since, until):
    parser = _OffersParser()
    parser.feed(raw)
    headers = [x.casefold() for x in parser.headers]
    def col(needle, fallback):
        return next((i for i, value in enumerate(headers) if needle in value), fallback)
    name_i = col("назва акц", 1)
    type_i = col("тип акц", 2)
    usage_i = col("використ", 4)
    start_i = col("дата старт", 5)
    output = []
    for cells in parser.rows:
        if len(cells) <= max(name_i, type_i, usage_i, start_i):
            continue
        title_cell = cells[name_i]
        title = _clean(" ".join(a["text"] for a in title_cell["anchors"] if _clean(a["text"])))
        if not title:
            continue
        offer_type = _clean(cells[type_i]["text"])
        if "промокод" not in offer_type.casefold():
            continue
        start_text = _clean(cells[start_i]["text"])
        # The date column can contain the date and a remaining-days caption.
        match_date = re.search(r"(\\d{1,2}\\.\\d{1,2}\\.\\d{4}|\\d{4}-\\d{2}-\\d{2})", start_text)
        created = _date(match_date.group(1)) if match_date else _date(start_text)
        if not created or not since <= created <= until:
            continue
        usage_text = _clean(cells[usage_i]["text"])
        usage_match = re.search(r"\\d+", usage_text)
        if not usage_match:
            raise ValueError("Не вдалося прочитати колонку «Використання» для акції «" + title[:80] + "».")
        used_count = int(usage_match.group())
        description = _clean(title_cell["text"])
        description = description.replace(title, " ", 1).strip()
        discount_text = description + " " + " ".join(_clean(c["text"]) for c in cells)
        amount_match = re.search(
            r"(?:знижк[а-яіїєґ]*\\s*:?\\s*)([0-9][0-9\\s]*(?:[.,][0-9]{1,2})?)\\s*(?:₴|грн\\.?|uah)",
            discount_text, re.IGNORECASE)
        if not amount_match:
            # Some Prom layouts show the discount amount without a currency suffix.
            amount_match = re.search(r"знижк[а-яіїєґ]*\\s*:?\\s*([0-9][0-9\\s]*(?:[.,][0-9]{1,2})?)", discount_text, re.IGNORECASE)
        amount = None
        if amount_match:
            amount = float(amount_match.group(1).replace(" ", "").replace(",", "."))
        normalized = re.sub(r"[^a-zа-яіїєґ0-9]", "", title.casefold())
        if normalized.startswith("негативні"):
            category = "negative"
        elif "техвідділ" in normalized:
            category = "tech"
        else:
            category = "other"
        output.append({
            "shop_id": str(shop_id), "title": title, "category": category,
            "date": created.isoformat(), "used": used_count > 0,
            "usage": used_count, "amount": amount,
        })
    return output, parser.links, len(parser.rows)


def _fetch_page(opener, page):
    import urllib.request
    url = _BASE.format(page=page)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/html,application/xhtml+xml",
        "Referer": "https://my.prom.ua/cms/special_offer?page=1&per_page=100",
    })
    with opener.open(req, timeout=25) as response:
        if response.status != 200:
            raise ValueError("Prom повернув HTTP " + str(response.status))
        raw = response.read(2_500_001)
        if len(raw) > 2_500_000:
            raise ValueError("Сторінка Prom завелика")
    text = raw.decode("utf-8", errors="replace")
    lowered = text.casefold()
    if "sign-in" in lowered and ("вхід" in lowered or "login" in lowered):
        raise ValueError("Сесія Prom завершилася — потрібно оновити cookies.")
    return text


def _shop_offers(shop, accounts, since, until):
    errors = []
    for account in accounts:
        try:
            opener, _ = _switch(account, complete=True)
            all_rows = []
            page = 1
            while page <= _MAX_PAGES:
                raw = _fetch_page(opener, page)
                rows, links, row_count = _offer_rows(raw, shop.id, since, until)
                all_rows.extend(rows)
                max_link_page = page
                for link in links:
                    parsed = urlsplit(urljoin("https://my.prom.ua", link))
                    if parsed.netloc != "my.prom.ua" or not parsed.path.startswith("/cms/special_offer"):
                        continue
                    try:
                        candidate = int(parse_qs(parsed.query).get("page", ["1"])[0])
                        max_link_page = max(max_link_page, candidate)
                    except (ValueError, TypeError):
                        pass
                if page >= max_link_page and row_count < 100:
                    break
                if row_count == 0:
                    break
                page += 1
            else:
                raise ValueError("Перевищено ліміт сторінок Prom.")
            return all_rows
        except Exception as exc:
            errors.append(type(exc).__name__ + ": " + str(exc)[:180])
    raise RuntimeError("; ".join(errors) or "Не вдалося відкрити магазин Prom.")


def _aggregate(rows):
    result = {"negative": {}, "tech": {}, "totals": {}}
    for category in ("negative", "tech"):
        for row in rows:
            if row["category"] != category:
                continue
            item = result[category].setdefault(row["shop_id"], {
                "offered": 0, "used": 0, "offered_amount": 0.0,
                "used_amount": 0.0, "amount_missing": 0,
            })
            item["offered"] += 1
            if row["used"]:
                item["used"] += 1
            if row["amount"] is None:
                item["amount_missing"] += 1
            else:
                item["offered_amount"] += row["amount"]
                if row["used"]:
                    item["used_amount"] += row["amount"]
    for category, shops in (("negative", result["negative"]), ("tech", result["tech"])):
        total = {"offered": 0, "used": 0, "offered_amount": 0.0,
                 "used_amount": 0.0, "amount_missing": 0}
        for item in shops.values():
            for key in total:
                total[key] += item[key]
        total["offered_amount"] = round(total["offered_amount"], 2)
        total["used_amount"] = round(total["used_amount"], 2)
        result["totals"][category] = total
        for item in shops.values():
            item["offered_amount"] = round(item["offered_amount"], 2)
            item["used_amount"] = round(item["used_amount"], 2)
    return result


def register(app, shops_fn, mapping_fn):
    def worker(start, end, run_id):
        global _state
        failed = []
        all_rows = []
        try:
            shops = shops_fn()
            mapping = mapping_fn()
            for index, shop in enumerate(shops, 1):
                with _lock:
                    _state.update({
                        "status": "running",
                        "message": f"{index}/{len(shops)} — {shop.name}: збираємо промокоди…",
                        "current": index, "total": len(shops), "failed": failed[:],
                    })
                accounts = mapping.get(str(shop.id), [])
                if not accounts:
                    failed.append({"id": str(shop.id), "name": shop.name,
                                   "error": "Немає підтвердженого sign-to ID."})
                    continue
                try:
                    rows = _shop_offers(shop, accounts, start, end)
                    for row in rows:
                        row["shop_name"] = shop.name
                    all_rows.extend(rows)
                except Exception as exc:
                    failed.append({"id": str(shop.id), "name": shop.name,
                                   "error": str(exc)[:240]})
            aggregate = _aggregate(all_rows)
            unknown = [r for r in all_rows if r["category"] == "other"]
            _state = {
                "status": "partial" if failed else "success",
                "run_id": run_id, "since": start.isoformat(), "until": end.isoformat(),
                "message": (f"Завершено. Магазинів: {len(shops)}; промокодів у категоріях: "
                            f"{sum(aggregate['totals'][k]['offered'] for k in ('negative','tech'))}; "
                            f"невдалих магазинів: {len(failed)}."),
                "current": len(shops), "total": len(shops), "failed": failed,
                "aggregate": aggregate, "unknown_count": len(unknown),
                "unknown_examples": [{"shop": r["shop_name"], "title": r["title"]} for r in unknown[:30]],
                "shops": [{"id": str(s.id), "name": s.name} for s in shops],
                "amount_missing": sum(1 for r in all_rows if r["category"] in ("negative","tech") and r["amount"] is None),
                "rows": all_rows,
            }
        except Exception as exc:
            _state = {"status": "error", "run_id": run_id,
                      "message": type(exc).__name__ + ": " + str(exc)[:240],
                      "failed": failed, "results": []}
        finally:
            _lock.release()

    @app.post("/temporary/promo-usage/start")
    def promo_usage_start():
        global _state
        body = request.get_json(silent=True) or {}
        try:
            start = date.fromisoformat(body.get("since", ""))
            end = date.fromisoformat(body.get("until", ""))
            if start > end or end > date.today() or (end - start).days > 730:
                raise ValueError()
        except (ValueError, TypeError):
            return jsonify({"status": "error", "message": "Оберіть коректний період дат (до 731 дня, не пізніше сьогодні)."}), 400
        if not _lock.acquire(False):
            return jsonify({"status": "busy", "message": "Підрахунок промокодів уже виконується."}), 409
        run_id = uuid.uuid4().hex
        _state = {"status": "running", "run_id": run_id, "since": start.isoformat(),
                  "until": end.isoformat(), "current": 0, "total": 0,
                  "failed": [], "message": "Запускаємо перевірку магазинів…"}
        threading.Thread(target=worker, args=(start, end, run_id), daemon=True).start()
        return jsonify({"status": "started", "run_id": run_id})

    @app.get("/temporary/promo-usage/status")
    def promo_usage_status():
        response = jsonify(_state)
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
