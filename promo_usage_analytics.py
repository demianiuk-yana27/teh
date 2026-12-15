"""Read-only Prom promo-code usage analytics across active shops."""
import html, re, threading, uuid
from datetime import date, datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, parse_qs
from flask import jsonify, request
from negative_review_api import _switch

_run_lock = threading.Lock()
_state_lock = threading.Lock()
_state = {"status": "idle", "failed": [], "results": []}
_BASE = "https://my.prom.ua/cms/special_offer?page={page}&per_page=100"
_MAX_PAGES = 1000


def _clean(value):
    return re.sub(r"\s+", " ", html.unescape(str(value or ""))).strip()


def _date(value):
    value = _clean(value)
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except (ValueError, TypeError):
            pass
    return None


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.links, self.row, self.cell, self.anchor = [], [], None, None, None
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
                if any("назва акц" in v.casefold() for v in values):
                    self.headers = values
                elif any(values):
                    self.rows.append(self.row)
            self.row = self.cell = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell["text"] += data
            if self.anchor is not None:
                self.anchor["text"] += data


def _offer_rows(raw, shop_id, since, until):
    parser = _Parser()
    parser.feed(raw)
    headers = [x.casefold() for x in parser.headers]
    def col(needle, fallback):
        return next((i for i, v in enumerate(headers) if needle in v), fallback)
    name_i, type_i = col("назва акц", 1), col("тип акц", 2)
    usage_i, start_i = col("використ", 4), col("дата старт", 5)
    output = []
    for cells in parser.rows:
        if len(cells) <= max(name_i, type_i, usage_i, start_i):
            continue
        title_cell = cells[name_i]
        title = _clean(" ".join(a["text"] for a in title_cell["anchors"] if _clean(a["text"])))
        if not title or "промокод" not in _clean(cells[type_i]["text"]).casefold():
            continue
        start_text = _clean(cells[start_i]["text"])
        mdate = re.search(r"(\d{1,2}\.\d{1,2}\.\d{4}|\d{4}-\d{2}-\d{2})", start_text)
        created = _date(mdate.group(1)) if mdate else _date(start_text)
        if not created or not since <= created <= until:
            continue
        use_match = re.search(r"\d+", _clean(cells[usage_i]["text"]))
        if not use_match:
            raise ValueError("Не вдалося прочитати «Використання» для акції «" + title[:80] + "».")
        usage = int(use_match.group())
        description = _clean(title_cell["text"]).replace(title, " ", 1).strip()
        details = description + " " + " ".join(_clean(c["text"]) for c in cells)
        amount_match = re.search(r"знижк[а-яіїєґ]*\s*:?\s*([0-9][0-9\s]*(?:[.,][0-9]{1,2})?)\s*(?:₴|грн\.?|uah)", details, re.I)
        if not amount_match:
            amount_match = re.search(r"знижк[а-яіїєґ]*\s*:?\s*([0-9][0-9\s]*(?:[.,][0-9]{1,2})?)", details, re.I)
        amount = float(amount_match.group(1).replace(" ", "").replace(",", ".")) if amount_match else None
        normalized = re.sub(r"[^a-zа-яіїєґ0-9]", "", title.casefold())
        category = "negative" if normalized.startswith("негативні") else ("tech" if "техвідділ" in normalized else "other")
        output.append({"shop_id": str(shop_id), "title": title, "category": category,
                       "date": created.isoformat(), "used": usage > 0, "usage": usage, "amount": amount})
    return output, parser.links, len(parser.rows)


def _fetch_page(opener, page):
    import time, random, urllib.request, urllib.error
    req = urllib.request.Request(_BASE.format(page=page), headers={
        "User-Agent": "Mozilla/5.0", "Accept": "text/html,application/xhtml+xml",
        "Referer": "https://my.prom.ua/cms/special_offer?page=1&per_page=100"})
    for attempt in range(4):
        try:
            with opener.open(req, timeout=25) as response:
                if response.status != 200:
                    raise ValueError("Prom HTTP " + str(response.status))
                final_url = urlsplit(response.geturl())
                if final_url.netloc != "my.prom.ua" or not final_url.path.startswith("/cms/special_offer"):
                    raise ValueError("Prom перенаправив на сторінку входу — оновіть cookies.")
                raw = response.read(2500001)
            if len(raw) > 2500000:
                raise ValueError("Сторінка Prom завелика.")
            text = raw.decode("utf-8", errors="replace")
            if "sign-in" in text.casefold() and ("вхід" in text.casefold() or "login" in text.casefold()):
                raise ValueError("Сесія Prom завершилася — оновіть cookies.")
            return text
        except urllib.error.HTTPError as exc:
            if attempt == 3 or exc.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(min(2 ** attempt, 8) + random.uniform(0, .4))
    raise RuntimeError("Prom тимчасово недоступний.")


def _shop_offers(shop, accounts, since, until):
    errors = []
    for account in accounts:
        try:
            opener, _ = _switch(account, complete=True)
            output, page = [], 1
            while page <= _MAX_PAGES:
                raw = _fetch_page(opener, page)
                rows, links, count = _offer_rows(raw, shop.id, since, until)
                output.extend(rows)
                max_page = page
                for link in links:
                    parsed = urlsplit(urljoin("https://my.prom.ua", link))
                    if parsed.netloc == "my.prom.ua" and parsed.path.startswith("/cms/special_offer"):
                        try:
                            max_page = max(max_page, int(parse_qs(parsed.query).get("page", ["1"])[0]))
                        except (ValueError, TypeError):
                            pass
                if count == 0 or (count < 100 and page >= max_page):
                    break
                page += 1
            else:
                raise ValueError("Перевищено ліміт сторінок Prom.")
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
            if start > end or end > date.today() or (end-start).days > 730:
                raise ValueError()
        except (ValueError, TypeError):
            return jsonify({"status": "error", "message": "Оберіть коректний період (до 731 дня, не пізніше сьогодні)."}), 400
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
