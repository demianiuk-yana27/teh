"""Temporary export of positive buyer-written Prom reviews."""
import threading
import uuid
from datetime import date
from flask import request, jsonify
from negative_reviews import get_client, parse_date
from negative_review_api import _switch, _read, _order_id, _date, _large_shop_first_page, _LARGE_REVIEW_SHOP_IDS

BOOK="1oTIkbR8PHpoK-SW3Dxa6T2MhWSYqkb_tuXgV9fw51VU"
lock=threading.Lock()
state={"status":"idle","failed":[]}
def collect(shop,account,start,end,deleted):
    try:
        return _collect(shop,account,start,end,deleted,100)
    except Exception:
        return _collect(shop,account,start,end,deleted,20)

def _collect(shop,account,start,end,deleted,page_size):
    opener,csrf=_switch(account,complete=True)
    rows={"company":[],"product":[]}
    missing=0
    for kind in ("company","product"):
        seen=set()
        previous=None
        ordered=True
        for page in range(1,1001):
            def fetch(o,c):
                if kind=="company":
                    d=_read(o,"https://my.prom.ua/cms/opinions/company/list",{"filters":[],"page":page,"pageType":"portal","perPage":page_size,"searchQuery":"","sortingQuery":"default"},c)
                    return d,d.get("opinions"),d.get("pagination")
                d=_read(o,"https://my.prom.ua/cms/opinions/product/prom/context?page=%d&perPage=%d&sortingQuery=-date_created&pageType=portal"%(page,page_size))
                ctx=d.get("context") or {}
                return d,ctx.get("opinions"),ctx.get("pagination")
            if page==1 and str(shop.id) in _LARGE_REVIEW_SHOP_IDS:
                opener,csrf,_,items,pagination=_large_shop_first_page(opener,csrf,account,shop,kind,fetch)
            else:
                _,items,pagination=fetch(opener,csrf)
            if not isinstance(items,list) or not isinstance(pagination,dict):
                raise ValueError("Некоректна структура Prom")
            total=int(pagination.get("num_pages") or 1)
            if not items and page<total:
                raise ValueError("Порожня проміжна сторінка")
            dates=[]
            for item in items:
                if not isinstance(item,dict) or str(item.get("company_id" if kind=="company" else "companyId"))!=str(shop.id):
                    raise ValueError("Prom повернув інший магазин")
                rid=str(item.get("id") or "")
                if not rid.isdigit() or rid in seen:
                    raise ValueError("Повтор або відсутній ID відгуку")
                seen.add(rid)
                dt=_date(item.get("date_created" if kind=="company" else "dateCreated"))
                if not dt:
                    raise ValueError("Нерозпізнана дата відгуку")
                dates.append(dt)
                if previous and dt>previous:ordered=False
                previous=dt
                if not start<=dt<=end or item.get("rating") not in (4,5) or deleted(item) or str(item.get("status"))=="11":continue
                fields=("comment_work",) if kind=="company" else ("title","text","pros","cons")
                parts=list(dict.fromkeys(item[k].strip() for k in fields if isinstance(item.get(k),str) and item[k].strip()))
                if not parts:continue
                order=_order_id(item)
                if not order:missing+=1
                rows[kind].append([dt.strftime("%d.%m.%Y"),shop.name,order,"\n".join(parts)])
            if page>=total or not items or (ordered and dates and max(dates)<start):break
        else:raise ValueError("Ліміт 1000 сторінок")
    return rows,missing

def key(row):
    a,b,c,d=(list(row)+[""]*4)[:4]
    dt=parse_date(str(a))
    return (dt.isoformat() if dt else str(a).strip(),str(b).strip().casefold(),str(c).strip(),str(d).strip())

def destination():
    book=get_client().open_by_key(BOOK)
    sheets={kind:book.worksheet(title) for kind,title in (("company","Про компанію"),("product","Про товар"))}
    for sheet in sheets.values():
        validate_headers(sheet)
    return sheets

def validate_headers(sheet):
    h=sheet.get("A1:D1")
    expected=["Дата","Магазин","Номер замовлення","Текст відгуку"]
    if not h or not any(h[0]):
        if any(any(r) for r in sheet.get("A2:D")):raise ValueError("Є дані без заголовків")
        sheet.update(range_name="A1:D1",values=[expected],value_input_option="RAW")
    elif [str(x).strip().casefold() for x in h[0]]!=[x.casefold() for x in expected]:
        raise ValueError("Перевірте заголовки A1:D1: "+", ".join(expected))

def register(app,shops_fn,mapping_fn,deleted):
    def worker(start,end,run,ids):
        global state
        failed=[]
        written=found=missing=0
        try:
            sheets=destination()
            by_kind={"company":0,"product":0}
            known={kind:{key(r) for r in sheet.get("A2:D")} for kind,sheet in sheets.items()}
            shops=shops_fn()
            if ids is not None:
                shops=[s for s in shops if str(s.id) in ids]
                if {str(s.id) for s in shops}!=set(ids):raise ValueError("Список магазинів змінився; запустіть повний експорт")
            mapping=mapping_fn()
            for i,shop in enumerate(shops,1):
                state={**state,"message":f"{i}/{len(shops)} — {shop.name}; записано {written}","failed":failed[:]}
                rows=None
                for account in mapping.get(str(shop.id),[]):
                    try:
                        rows,m=collect(shop,account,start,end,deleted)
                        break
                    except Exception:
                        continue
                if rows is None:
                    failed.append({"id":str(shop.id),"name":shop.name,"error":"Не вдалося зібрати відгуки або немає доступу"})
                    continue
                found+=sum(len(items) for items in rows.values());missing+=m
                errors=[]
                for kind,sheet in sheets.items():
                    try:
                        if not rows[kind]:continue
                        if known[kind] is None:
                            known[kind]={key(r) for r in sheet.get("A2:D")}
                        existing=known[kind].copy()
                        fresh=[]
                        for r in rows[kind]:
                            k=key(r)
                            if k not in existing:
                                existing.add(k);fresh.append(r)
                        if fresh:sheet.append_rows(fresh,value_input_option="RAW",table_range="A1:D")
                        known[kind]=existing
                        written+=len(fresh);by_kind[kind]+=len(fresh)
                    except Exception:
                        known[kind]=None  # Refresh after an ambiguous write failure.
                        errors.append(sheet.title)
                if errors:
                    failed.append({"id":str(shop.id),"name":shop.name,"error":"Помилка запису: "+", ".join(errors)})
            state={**state,"status":"partial" if failed else "success","failed":failed,"message":f"Завершено. Магазинів: {len(shops)}; знайдено: {found}; записано: {written} (компанія: {by_kind['company']}, товар: {by_kind['product']}); без номера: {missing}; невдалих: {len(failed)}."}
        except Exception as exc:
            state={**state,"status":"error","message":str(exc)[:250],"failed":failed}
        finally:lock.release()
    @app.route("/temporary/positive-export/start",methods=["POST"])
    def temporary_positive_start():
        global state
        body=request.get_json(silent=True) or {}
        if not lock.acquire(False):return jsonify({"message":"Експорт вже виконується"}),409
        try:
            ids=None
            if body.get("retry") is True:
                if not state.get("failed"):raise ValueError("Немає невдалих магазинів")
                ids=[x["id"] for x in state["failed"]]
                start=date.fromisoformat(state["since"]);end=date.fromisoformat(state["until"])
            else:
                start=date.fromisoformat(body.get("since",""));end=date.fromisoformat(body.get("until",""))
            if start>end or end>date.today():raise ValueError("Некоректний діапазон дат")
            run=uuid.uuid4().hex
            state={"status":"running","run_id":run,"since":start.isoformat(),"until":end.isoformat(),"failed":[],"message":"Запускаємо експорт…"}
            threading.Thread(target=worker,args=(start,end,run,ids),daemon=True).start()
            return jsonify(state)
        except Exception as exc:
            lock.release()
            return jsonify({"message":str(exc)}),400
    @app.route("/temporary/positive-export/status")
    def temporary_positive_status():
        return jsonify(state)
