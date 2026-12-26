"""Verify existing negative company reviews without relying on the row marker."""
import re
import time
from collections import Counter, defaultdict
from datetime import date, datetime

from negative_reviews import get_client, normalize_name, load_active_shops
from negative_hanging import _direct_review, _switch

BOOK_ID = "16BqyyMUyTNiQaibRVyd-qXzo_XdAzxCvURPfBtGoiJg"


def _review_date(value):
    raw = str(value or "").strip()
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d", "%d.%m"):
        try:
            parsed = datetime.strptime(raw, fmt).date()
            return parsed.replace(year=date.today().year) if fmt == "%d.%m" else parsed
        except ValueError:
            continue
    return None


def _rating(value):
    match = re.search(r"(?:⭐|★|☆)\s*([1-5])\s*/\s*5", str(value or ""))
    return int(match.group(1)) if match else None


def _rows(since, until):
    book = get_client().open_by_key(BOOK_ID)
    result = []
    skipped_filled = 0
    for sheet in book.worksheets():
        if not normalize_name(sheet.title).startswith("каталог пром"):
            continue
        for row_number, values in enumerate(sheet.get("A:R"), 1):
            row = (values + [""] * 18)[:18]
            review_day = _review_date(row[6])
            if not review_day or review_day < since or review_day > until:
                continue
            # Column R is user-owned once populated. Never inspect or change it further.
            if str(row[17] or "").strip():
                skipped_filled += 1
                continue
            order_match = re.search(r"\b\d{6,15}\b", str(row[3] or ""))
            rating = _rating(row[8])
            shop = str(row[7] or "").strip()
            if not order_match or rating is None or not shop:
                continue
            result.append({
                "tab": sheet.title,
                "row": row_number,
                "shop": shop,
                "order_id": order_match.group(0),
                "original_rating": rating,
                "review_date": review_day,
                "link": str(row[11] or "").strip(),
            })
    return result, skipped_filled


def run_existing_review_check(since_raw, until_raw, login_map, shop_book, progress_callback=None):
    since = datetime.strptime(since_raw, "%Y-%m-%d").date()
    until = datetime.strptime(until_raw, "%Y-%m-%d").date()
    if since > until:
        raise ValueError("Дата початку не може бути пізнішою за дату завершення.")

    rows, skipped_filled = _rows(since, until)
    shops = load_active_shops(shop_book, "Негативні відгуки")
    directory = {normalize_name(shop.name): shop for shop in shops}
    grouped = defaultdict(list)
    for row in rows:
        grouped[normalize_name(row["shop"])].append(row)

    book = get_client().open_by_key(BOOK_ID)
    marks = defaultdict(dict)
    stats = Counter()
    errors = []
    total_groups = len(grouped)

    for group_index, (shop_key, items) in enumerate(grouped.items(), 1):
        shop = directory.get(shop_key)
        if not shop:
            stats["unavailable"] += len(items)
            errors.append(items[0]["shop"] + " (немає в активному списку)")
            continue
        accounts = login_map.get(str(shop.id)) or []
        if not accounts:
            stats["unavailable"] += len(items)
            errors.append(shop.name + " (немає sign-to ID)")
            continue

        openers = []
        for account in accounts:
            try:
                opener, _ = _switch(account)
                openers.append(opener)
            except Exception:
                continue
        if not openers:
            stats["unavailable"] += len(items)
            errors.append(shop.name + " (не вдалося перемкнути магазин)")
            continue

        for row_index, item in enumerate(items, 1):
            if progress_callback:
                progress_callback(
                    group_index, total_groups,
                    f"{shop.name}: відгук {row_index}/{len(items)}"
                )
            hit = None
            last_error = None
            for opener in openers:
                try:
                    candidate = _direct_review(opener, item["order_id"], item["link"])
                    if candidate and candidate.get("company_id") and str(candidate["company_id"]) != str(shop.id):
                        continue
                    if candidate:
                        hit = candidate
                        break
                except Exception as exc:
                    last_error = exc
            if not hit:
                stats["unresolved"] += 1
                if last_error:
                    print(
                        "[negative-existing] shop=%s order=%s error=%s" %
                        (shop.name, item["order_id"], type(last_error).__name__),
                        flush=True,
                    )
                continue
            if hit.get("deleted"):
                marks[item["tab"]][item["row"]] = "видалений"
                stats["deleted"] += 1
            elif hit.get("rating") in (1, 2, 3, 4, 5):
                current = int(hit["rating"])
                if current != item["original_rating"]:
                    suffix = "зірку" if current == 1 else "зірки" if current in (2, 3, 4) else "зірок"
                    marks[item["tab"]][item["row"]] = f"редагували на {current} {suffix}"
                    stats["edited"] += 1
                else:
                    stats["unchanged"] += 1
            else:
                stats["unresolved"] += 1
            time.sleep(0.12)

    # Re-read column R immediately before writing. Only still-empty cells qualify.
    written = 0
    for tab, tab_marks in marks.items():
        sheet = book.worksheet(tab)
        current_r = sheet.get(f"R1:R{max(tab_marks)}")
        updates = []
        for row_number, label in sorted(tab_marks.items()):
            current = current_r[row_number - 1][0] if row_number <= len(current_r) and current_r[row_number - 1] else ""
            if str(current or "").strip():
                stats["became_filled"] += 1
                continue
            updates.append({"range": f"R{row_number}", "values": [[label]]})
        if updates:
            sheet.batch_update(updates, value_input_option="RAW")
            written += len(updates)

    return {
        "checked": len(rows),
        "written": written,
        "deleted": stats["deleted"],
        "edited": stats["edited"],
        "unchanged": stats["unchanged"],
        "unresolved": stats["unresolved"],
        "unavailable": stats["unavailable"],
        "skipped_filled": skipped_filled + stats["became_filled"],
        "errors": errors,
    }
