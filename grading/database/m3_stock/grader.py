"""M3 — order-lab: chống bán vượt tồn kho & deadlock (kiểm thử hộp đen qua HTTP + DB)"""
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report  # noqa: E402
import pg  # noqa: E402

BASE = os.environ.get("ORDER_LAB_URL", "http://localhost:8080")


def post_order(customer, items):
    body = json.dumps({"customerId": customer, "items": [{"productId": p, "qty": q} for p, q in items]}).encode()
    req = urllib.request.Request(BASE + "/orders", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "Idempotency-Key": str(uuid.uuid4())})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # noqa: BLE001
        return None


def one(conn, sql, *args):
    cur = conn.cursor()
    cur.execute(sql, args)
    return cur.fetchone()[0]


def grade():
    rep = Report("Database M3 — order-lab: chống bán vượt tồn kho")
    ok, why = pg.available()
    if not ok:
        rep.skip("toàn bộ", 10, why)
        return rep.total()
    try:
        urllib.request.urlopen(BASE + "/actuator/health", timeout=5)
    except Exception as e:  # noqa: BLE001
        if not isinstance(e, urllib.error.HTTPError):
            rep.skip("toàn bộ", 10, f"không gọi được {BASE} (đặt ORDER_LAB_URL nếu khác)")
            return rep.total()
    conn = pg.connect()
    tag = uuid.uuid4().hex[:8]
    try:
        cust = one(conn, "INSERT INTO customers(email, name) VALUES (%s, %s) RETURNING id", f"grader-{tag}@lab.local", "Grader")
        hot = one(conn, "INSERT INTO products(sku, name, price_cents, stock) VALUES (%s, 'grader hot', 1000, 10) RETURNING id", f"GR-HOT-{tag}")
        pa = one(conn, "INSERT INTO products(sku, name, price_cents, stock) VALUES (%s, 'grader A', 100, 1000) RETURNING id", f"GR-A-{tag}")
        pb = one(conn, "INSERT INTO products(sku, name, price_cents, stock) VALUES (%s, 'grader B', 100, 1000) RETURNING id", f"GR-B-{tag}")
    except Exception as e:  # noqa: BLE001
        rep.add("tạo dữ liệu test theo schema M0/M1", False, 10,
                f"không INSERT được vào customers/products (schema khác M0?): {' '.join(str(e).split())[:200]}")
        return rep.total()

    with ThreadPoolExecutor(64) as ex:
        codes = list(ex.map(lambda _: post_order(cust, [(hot, 1)]), range(200)))
    ok2xx = sum(1 for c in codes if c and 200 <= c < 300)
    rej = sum(1 for c in codes if c in (400, 409, 422))
    stock = one(conn, "SELECT stock FROM products WHERE id = %s", hot)
    items = one(conn, "SELECT coalesce(sum(qty), 0) FROM order_items WHERE product_id = %s", hot)
    rep.add("200 request mua sản phẩm còn 10: đúng 10 thành công", ok2xx == 10, 3, f"{ok2xx} request 2xx")
    rep.add("tồn kho cuối = 0, không âm", stock == 0, 2, f"stock = {stock}")
    rep.add("tổng qty trong order_items = 10", items == 10, 2, f"order_items = {items}")
    rep.add("request hết hàng trả 4xx rõ ràng (409/422/400), không 5xx", rej == 190 and not any(c and c >= 500 for c in codes), 1,
            f"mã trả về: { {c: codes.count(c) for c in set(codes)} }")

    jobs = [[(pa, 1), (pb, 1)] if i % 2 == 0 else [(pb, 1), (pa, 1)] for i in range(200)]
    with ThreadPoolExecutor(64) as ex:
        codes = list(ex.map(lambda it: post_order(cust, it), jobs))
    sa = one(conn, "SELECT stock FROM products WHERE id = %s", pa)
    sb = one(conn, "SELECT stock FROM products WHERE id = %s", pb)
    good = sum(1 for c in codes if c and 200 <= c < 300)
    rep.add("200 đơn [A,B] và [B,A] song song: không deadlock/5xx, kho trừ đúng", good == 200 and sa == 800 and sb == 800, 2,
            f"{good}/200 thành công, stock A={sa}, B={sb} — khoá theo thứ tự product_id hoặc retry khi deadlock")
    conn.close()
    return rep.total()
