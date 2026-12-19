import os
import re
import time
from datetime import datetime

from selenium.webdriver.common.by import By

from negative_reviews import COMPANY_REVIEWS_URL, PRODUCT_REVIEWS_URL, PromBrowser, get_client, load_active_shops, normalize_name, parse_date


REVIEW_URLS = {
    "company": COMPANY_REVIEWS_URL,
    "product": PRODUCT_REVIEWS_URL,
}


def _date_number(value):
    parsed = parse_date(value)
    return parsed.toordinal() if parsed else 0


def _sheet_name(book, review_type):
    env_name = os.environ.get("PROM_COMPANY_REVIEWS_SHEET" if review_type == "company" else "PROM_PRODUCT_REVIEWS_SHEET", "").strip()
    if env_name:
        book.worksheet(env_name)
        return env_name

    titles = [ws.title for ws in book.worksheets()]
    blocked = ("аналітик", "показник", "список магазин", "замовлен")
    if review_type == "company":
        preferred = ["Відгуки про компанію", "Відгуки компанії", "Компанія"]
        keywords = ("компан",)
    else:
        preferred = ["Відгуки про товари", "Відгуки товарів", "Товари"]
        keywords = ("товар", "продукт")

    by_norm = {normalize_name(title): title for title in titles}
    for candidate in preferred:
        if normalize_name(candidate) in by_norm:
            return by_norm[normalize_name(candidate)]
    for title in titles:
        low = normalize_name(title)
        if "відгу" in low and any(key in low for key in keywords) and not any(key in low for key in blocked):
            return title
    raise RuntimeError(
        f"Не вдалося визначити аркуш для {'відгуків про компанію' if review_type == 'company' else 'відгуків про товари'}. "
        "За потреби задайте PROM_COMPANY_REVIEWS_SHEET / PROM_PRODUCT_REVIEWS_SHEET у Render."
    )


def _existing_keys(sheet, dates):
    keys = set()
    for row in sheet.get("A:Y")[2:]:
        padded = row + [""] * (25 - len(row))
        date_value = parse_date(padded[6])
        shop = str(padded[7]).strip()
        order = re.search(r"\d+", str(padded[3] or ""))
        if date_value and shop and order:
            date_text = date_value.strftime("%d.%m.%Y")
            if date_text in dates:
                keys.add((date_text, normalize_name(shop), order.group(0)))
    return keys


def _extract_candidates(driver, review_type):
    if review_type == "company":
        script = r'''
        const rows = Array.from(document.querySelectorAll('[data-qaid="opinion_row"]'));
        return rows.map(row => {
          const order = row.querySelector('[data-qaid="order"]');
          const dateEl = row.querySelector('[data-qaid="date_created"]');
          const legacy = row.querySelector('[data-qaid="rating_bar"] .b-rating__bg');
          const svg = row.querySelector('[data-qaid="opinion_rating"]');
          const comment = row.querySelector('[data-qaid="opinion_comment"]');
          const orderId = ((order?.textContent || '').match(/№\s*(\d+)/) || [])[1] || ((order?.getAttribute('href') || '').match(/\/order\/edit\/(\d+)/) || [])[1];
          const dm = (dateEl?.innerText || '').match(/(\d{1,2})\.(\d{1,2})\.(\d{2})(?!\d)/);
          const legacyPct = parseFloat(legacy?.style?.width || '0');
          const svgPct = Math.max(0, ...Array.from(svg?.querySelectorAll('stop[offset]') || []).map(x => parseFloat(x.getAttribute('offset') || '0')).filter(Number.isFinite));
          const pct = legacyPct || svgPct;
          if (!orderId || !dm || !pct) return null;
          const year = 2000 + Number(dm[3]);
          const date = dm[1].padStart(2,'0') + '.' + dm[2].padStart(2,'0') + '.' + year;
          const tags = Array.from(row.querySelectorAll('[data-qaid="edited_tags_item"]')).map(x => (x.textContent || '').trim()).filter(Boolean);
          const text = [(comment?.textContent || '').trim(), ...tags].filter(Boolean).join('\n');
          return {orderId, date, rating: Math.max(1, Math.min(5, Math.round(pct / 20))), text};
        }).filter(Boolean);
        '''
    else:
        script = r'''
        const rows = Array.from(document.querySelectorAll('[data-qaid="opinion_item"]'));
        return rows.map(row => {
          const order = row.querySelector('[data-qaid="order"]');
          const dateEl = row.querySelector('[data-qaid="date"]');
          const ratingEl = row.querySelector('[data-qaid="rating"]');
          const title = row.querySelector('[data-qaid="opinion_title"]');
          const orderId = ((order?.getAttribute('href') || '').match(/\/order\/edit\/(\d+)/) || [])[1] || ((order?.textContent || '').match(/№\s*(\d+)/) || [])[1];
          const dm = (dateEl?.innerText || '').match(/(\d{1,2})\.(\d{1,2})\.(\d{2})(?!\d)/);
          const rating = Number(ratingEl?.getAttribute('data-rating') || 0);
          if (!orderId || !dm || !rating) return null;
          const year = 2000 + Number(dm[3]);
          const date = dm[1].padStart(2,'0') + '.' + dm[2].padStart(2,'0') + '.' + year;
          const titleText = (title?.textContent || '').trim();
          const text = titleText;
          return {orderId, date, rating: Math.max(1, Math.min(5, rating)), text};
        }).filter(Boolean);
        '''
    return driver.execute_script(script) or []


def _wait_reviews(driver, review_type, timeout=30):
    selector = '[data-qaid="opinion_row"]' if review_type == "company" else '[data-qaid="opinion_item"]'
    deadline = time.time() + timeout
    while time.time() < deadline:
        if driver.find_elements(By.CSS_SELECTOR, selector):
            return
        body = driver.find_element(By.TAG_NAME, "body").text.lower()
        if "немає відгуків" in body or "відгуків ще немає" in body or "нет отзывов" in body:
            return
        if "щось пішло не так" in body or "что-то пошло не так" in body:
            driver.refresh()
        time.sleep(0.5)
    raise RuntimeError(f"Prom не завантажив сторінку відгуків ({review_type}).")


def _collect(browser, review_type, shop, since, until):
    driver = browser.driver
    since_num = _date_number(since)
    until_num = _date_number(until) if until else None
    collected = {}
    seen = set()

    for page in range(1, 201):
        url = REVIEW_URLS[review_type] + f"?page={page}" + ("&per_page=20" if review_type == "company" else "")
        driver.get(url)
        _wait_reviews(driver, review_type)
        candidates = _extract_candidates(driver, review_type)
        body = driver.find_element(By.TAG_NAME, "body").text
        mentions = len(re.findall(r"№\s*\d+", body))
        if mentions and not candidates:
            raise RuntimeError(f"Prom показує замовлення на сторінці {page}, але картки відгуків не розпізнані.")
        if not candidates:
            break
        fingerprint = ",".join(sorted(str(x.get("orderId", "")) for x in candidates))
        if fingerprint in seen:
            raise RuntimeError(f"Prom повторив сторінку відгуків {page}; зупинено для безпеки.")
        seen.add(fingerprint)

        dates = []
        for item in candidates:
            date_num = _date_number(item.get("date"))
            if date_num:
                dates.append(date_num)
            rating = int(item.get("rating") or 0)
            if rating < 1 or rating > 3 or date_num < since_num or (until_num and date_num > until_num):
                continue
            order_id = str(item.get("orderId") or "").strip()
            collected[order_id] = {
                "type": review_type,
                "orderId": order_id,
                "date": item["date"],
                "rating": rating,
                "text": str(item.get("text") or "").strip(),
                "shopName": shop.name,
                "shopUrl": shop.url,
                "editUrl": "",
            }
        if dates and min(dates) < since_num:
            break
    return list(collected.values())


def _last_data_row(values):
    last = 2
    for idx, row in enumerate(values[2:], start=3):
        padded = row + [""] * (12 - len(row))
        if any(str(padded[col]).strip() for col in (3, 4, 6, 7, 8, 11)):
            last = idx
    return last


def _sheet_review_date(value, expected_year):
    """Sheets may display DD.MM without a year, even for full dates."""
    parsed = parse_date(value)
    if parsed:
        return parsed.strftime("%d.%m.%Y")
    text = str(value or "").strip()
    match = re.fullmatch(r"(\d{1,2})[.](\d{1,2})[.]?", text)
    if match:
        try:
            return datetime(int(expected_year), int(match.group(2)), int(match.group(1))).strftime("%d.%m.%Y")
        except ValueError:
            return ""
    return ""


def _write_reviews(book, sheet_name, reviews, separated_sheets=None):
    """Append only genuinely new reviews; never modify previously exported rows."""
    if not reviews:
        return 0
    sheet = book.worksheet(sheet_name)
    existing_rows = sheet.get("A:L")
    by_review = set()
    by_order = set()
    year_hint = int(reviews[0]["date"].split(".")[-1])
    for row in existing_rows[2:]:
        padded = row + [""] * (12 - len(row))
        date = _sheet_review_date(padded[6], year_hint)
        shop = normalize_name(padded[7])
        if not date or not shop:
            continue
        key = (date, shop)
        marker = str(padded[3] or "").strip()
        review_match = re.fullmatch(r"Відгук\s+(\d+)", marker, re.I)
        if review_match:
            by_review.add(key + (review_match.group(1),))
        # D is the Prom identifier; E is a phone number, never an order ID.
        order_match = None
        if not review_match:
            order_match = re.search(r"(?:order/edit/|(?:замовлення|№)\s*№?\s*)(\d{6,12})", marker, re.I)
            if not order_match:
                order_match = re.search(r"\b\d{6,12}\b", marker)
        if order_match:
            by_order.add(key + (order_match.group(1) if order_match.lastindex else order_match.group(0),))

    fresh = []
    for review in sorted(reviews, key=lambda x: (_date_number(x["date"]), normalize_name(x["shopName"]), str(x["reviewId"]))):
        key = (review["date"], normalize_name(review["shopName"]))
        rid = str(review["reviewId"])
        order = str(review.get("orderId") or "").strip()
        if not order:
            # D must contain a real Prom order ID; never create a placeholder.
            print(f"[negative-reviews] skip review {rid}: missing order ID", flush=True)
            continue
        if key + (rid,) in by_review or key + (order,) in by_order:
            continue
        by_review.add(key + (rid,))
        if order:
            by_order.add(key + (order,))
        fresh.append(review)

    if not fresh:
        print(f"[negative-reviews] sheet={sheet_name}: collected={len(reviews)}, new=0, existing={len(reviews)}", flush=True)
        return 0

    row = _last_data_row(existing_rows) + 1
    requests = []
    format_requests = []
    peach = {"red": 252 / 255, "green": 228 / 255, "blue": 214 / 255}
    needs_separator = separated_sheets is not None and sheet_name not in separated_sheets
    for review in fresh:
        if needs_separator:
            format_requests.append({
                "repeatCell": {
                    "range": {"sheetId": sheet.id, "startRowIndex": row - 1,
                              "endRowIndex": row, "startColumnIndex": 0, "endColumnIndex": 12},
                    "cell": {"userEnteredFormat": {"backgroundColor": peach}},
                    "fields": "userEnteredFormat.backgroundColor",
                }
            })
            row += 1
            needs_separator = False
        order = str(review.get("orderId") or "").strip()
        rid = str(review["reviewId"])
        body = f"⭐ {review['rating']}/5" + (f"\n{review['text']}" if review["text"] else "")
        requests.extend([
            {"range": f"'{sheet_name}'!D{row}", "values": [[order]]},
            {"range": f"'{sheet_name}'!G{row}", "values": [[review["date"]]]},
            {"range": f"'{sheet_name}'!H{row}", "values": [[review["shopName"]]]},
            {"range": f"'{sheet_name}'!I{row}", "values": [[body]]},
        ])
        if order:
            format_requests.append({
                "repeatCell": {
                    "range": {"sheetId": sheet.id, "startRowIndex": row - 1,
                              "endRowIndex": row, "startColumnIndex": 3, "endColumnIndex": 4},
                    "cell": {"userEnteredFormat": {"textFormat": {"link": {
                        "uri": f"https://my.prom.ua/cms/order/edit/{order}"}}}},
                    "fields": "userEnteredFormat.textFormat.link",
                }
            })
        if review["type"] == "company" and review["shopUrl"]:
            requests.append({"range": f"'{sheet_name}'!Y{row}", "values": [[review["shopUrl"]]]})
        # Column L edit links are temporarily not populated; Prom's edit-link flow is unreliable.
        row += 1

    if sheet.row_count < row - 1:
        sheet.add_rows(row - 1 - sheet.row_count)
    book.values_batch_update({"valueInputOption": "USER_ENTERED", "data": requests})
    book.batch_update({"requests": format_requests})
    if separated_sheets is not None:
        separated_sheets.add(sheet_name)
    print(f"[negative-reviews] sheet={sheet_name}: collected={len(reviews)}, new={len(fresh)}, existing={len(reviews)-len(fresh)}", flush=True)
    return len(fresh)


def _repair_links(book, sheet_name, reviews):
    """Fill blank edit-link cells using a safe order/date/shop match.

    Review text is used to disambiguate duplicate order/date/shop groups, but
    harmless differences in emoji, punctuation and whitespace do not block a
    unique match.
    """
    sheet = book.worksheet(sheet_name)
    if not reviews:
        return 0

    rows = sheet.get("A:L", value_render_option="FORMULA")
    year = int(reviews[0]["date"].split(".")[-1])

    def order_number(value):
        match = re.search(r"\\d{6,12}", str(value or ""))
        return match.group(0) if match else ""

    def base_key(date_value, shop_value, order_value):
        date = _sheet_review_date(date_value, year)
        shop = normalize_name(shop_value)
        order = order_number(order_value)
        return (date, shop, order) if date and shop and order else None

    def body_signature(value):
        # Keep letters and digits only: ignore rating decorations, emoji,
        # punctuation, line breaks and spacing differences.
        return tuple(re.findall(r"[^\\W_]+", str(value or "").casefold(), flags=re.UNICODE))

    sheet_groups = {}
    for idx, row in enumerate(rows[2:], 3):
        padded = list(row) + [""] * (12 - len(row))
        if str(padded[11] or "").strip():
            continue
        key = base_key(padded[6], padded[7], padded[3])
        if key:
            sheet_groups.setdefault(key, []).append({
                "row": idx,
                "signature": body_signature(padded[8]),
            })

    review_groups = {}
    for review in reviews:
        key = base_key(review.get("date"), review.get("shopName"), review.get("orderId"))
        if not key:
            continue
        body = f"⭐ {review['rating']}/5" + (f"\\n{review['text']}" if review.get("text") else "")
        review_groups.setdefault(key, []).append({
            "review": review,
            "signature": body_signature(body),
        })

    matches_to_write = []
    ambiguous = 0
    for key, sheet_items in sheet_groups.items():
        candidates = review_groups.get(key, [])
        if not candidates:
            continue

        # A single row and a single API review are unambiguous by order/date/shop.
        if len(sheet_items) == 1 and len(candidates) == 1:
            pairs = [(sheet_items[0], candidates[0])]
        else:
            # For duplicates, require a unique normalized text match on both sides.
            rows_by_text = {}
            reviews_by_text = {}
            for item in sheet_items:
                rows_by_text.setdefault(item["signature"], []).append(item)
            for item in candidates:
                reviews_by_text.setdefault(item["signature"], []).append(item)
            pairs = []
            for signature, matching_rows in rows_by_text.items():
                matching_reviews = reviews_by_text.get(signature, [])
                if len(matching_rows) == 1 and len(matching_reviews) == 1:
                    pairs.append((matching_rows[0], matching_reviews[0]))
            if not pairs and (len(sheet_items) > 1 or len(candidates) > 1):
                ambiguous += 1

        for sheet_item, candidate_item in pairs:
            review = candidate_item["review"]
            if review.get("deletedByBuyer") or not str(review.get("editUrl") or "").startswith("https://"):
                continue
            matches_to_write.append((sheet_item["row"], key, review["editUrl"]))

    count = 0
    for row_number, expected_key, edit_url in matches_to_write:
        current = sheet.get(f"A{row_number}:L{row_number}", value_render_option="FORMULA")
        if not current:
            continue
        padded = list(current[0]) + [""] * (12 - len(current[0]))
        current_key = base_key(padded[6], padded[7], padded[3])
        if current_key != expected_key or str(padded[11] or "").strip():
            continue
        sheet.update(range_name=f"L{row_number}", values=[[edit_url]], value_input_option="RAW")
        count += 1

    print(
        f"[negative-reviews] link repair sheet={sheet_name}: "
        f"blank_rows={sum(len(items) for items in sheet_groups.values())}, "
        f"unique_matches={len(matches_to_write)}, written={count}, ambiguous_groups={ambiguous}",
        flush=True,
    )
    return count

def run_review_export(spreadsheet_id, since, until="", destination_spreadsheet_id=None, login_map=None, progress_callback=None, shop_worksheet="Список магазинів", retry_shop_ids=None, links_only=False, excluded_shop_names=None):
    if not parse_date(since):
        raise ValueError("Некоректна дата початку вигрузки відгуків.")
    if until and not parse_date(until):
        raise ValueError("Некоректна дата завершення вигрузки відгуків.")

    client = get_client()
    # Keep the live shop roster as the source of truth; only write to the
    # isolated destination workbook while testing negative review exports.
    book = client.open_by_key(destination_spreadsheet_id or spreadsheet_id)
    sheet_names = {kind: _sheet_name(book, kind) for kind in REVIEW_URLS}
    shops = load_active_shops(spreadsheet_id, shop_worksheet)
    excluded_names = {normalize_name(name) for name in (excluded_shop_names or [])}
    if excluded_names:
        shops = [shop for shop in shops if normalize_name(shop.name) not in excluded_names]
    if retry_shop_ids is not None:
        allowed = {str(value) for value in retry_shop_ids}
        shops = [shop for shop in shops if str(shop.id) in allowed]
        if len(shops) != len(allowed):
            raise ValueError("Список магазинів змінився. Запустіть повну вигрузку.")
    from negative_review_api import collect_shop
    if not login_map:
        raise RuntimeError("Немає підтвердженої карти sign-to для магазинів.")
    separated_sheets = set()
    written = {"company": 0, "product": 0}
    collected_count = {"company": 0, "product": 0}
    missing_links = repaired = 0
    skipped = 0
    incomplete = 0
    incomplete_shops = []
    failed_shop_ids = []
    errors = []
    total_shops = len(shops)
    for shop_number, shop in enumerate(shops, 1):
        if progress_callback:
            progress_callback(shop_number, total_shops, shop.name)
        accounts = login_map.get(str(shop.id)) or []
        if not accounts:
            failed_shop_ids.append(str(shop.id))
            skipped += 1
            errors.append(f"{shop.name}: немає sign-to ID")
            print(f"[{shop.name}] Немає sign-to ID; магазин пропущено.")
            continue
        reviews_by_type = None
        for account in accounts:
            try:
                reviews_by_type = collect_shop(shop, account, since, until)
                break
            except Exception as exc:
                errors.append(f"{shop.name}: {type(exc).__name__}: {str(exc)[:160]}")
                print(f"[{shop.name}] API sign-to {account}: {type(exc).__name__}: {exc}")
        if reviews_by_type is None:
            failed_shop_ids.append(str(shop.id))
            incomplete += 1
            incomplete_shops.append(shop.name)
            continue
        # Do not write anything from a shop unless BOTH review categories
        # were collected successfully and company identity was checked.
        for kind in ("company", "product"):
            reviews = reviews_by_type[kind]
            collected_count[kind] += len(reviews)
            try:
                missing_links += sum(not x.get("editUrl") and not x.get("deletedByBuyer") for x in reviews)
                if links_only:
                    repaired += _repair_links(book, sheet_names[kind], reviews)
                else:
                    written[kind] += _write_reviews(book, sheet_names[kind], reviews, separated_sheets)
                    repaired += _repair_links(book, sheet_names[kind], reviews)
            except Exception as exc:
                failed_shop_ids.append(str(shop.id))
                incomplete += 1
                if shop.name not in incomplete_shops:
                    incomplete_shops.append(shop.name)
                errors.append(f"{shop.name}, {kind}, запис: {type(exc).__name__}: {str(exc)[:160]}")
                print(f"[{shop.name}] Не вдалося записати {kind}: {exc}")

    # A clean repeat run with zero new reviews is a successful no-op.
    # Keep collection failures visible rather than reporting a false success.
    if not written["company"] and not written["product"] and (incomplete or skipped) and retry_shop_ids is None:
        # Report the failed shops to the caller so they can be retried selectively.
        print("[negative-reviews] incomplete export: " + "; ".join(errors[:4]), flush=True)
    return {
        "missing_links": missing_links,
        "repaired_links": repaired,
        "active": len(shops),
        "skipped": skipped,
        "incomplete": incomplete,
        "incomplete_shops": incomplete_shops,
        "failed_shop_ids": sorted(set(failed_shop_ids)),
        "errors": errors[:20],
        "collected_company": collected_count["company"],
        "collected_product": collected_count["product"],
        "written_company": written["company"],
        "written_product": written["product"],
        "written": written["company"] + written["product"],
    }
