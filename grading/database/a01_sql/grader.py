"""A1 — 10 bài SQL kinh điển (PostgreSQL, 3 bộ dữ liệu, 1 công khai + 2 ẩn)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report  # noqa: E402
import pg  # noqa: E402

ANSWERS = os.path.join(HERE, "answers")
DATA = os.path.join(HERE, "data")
DATASETS = ["a", "b", "c"]
QUERIES = [f"q{i:02d}" for i in range(1, 11)]
POINTS = {q: 3 for q in QUERIES}          # mỗi câu 3 điểm = 1 điểm / bộ dữ liệu
SCHEMA = "grade_a01"


def _read(path):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def _strip_comments(sql):
    return "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--")).strip()


def _fresh(conn, dataset):
    cur = conn.cursor()
    cur.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
    cur.execute(f"CREATE SCHEMA {SCHEMA}")
    cur.execute(f"SET search_path TO {SCHEMA}")
    cur.execute(_read(os.path.join(DATA, "schema.sql")))
    cur.execute(_read(os.path.join(DATA, dataset + ".sql")))


def _run_query(conn, q, sql, dataset):
    """Trả về list các dòng đã chuẩn hoá, hoặc ném lỗi."""
    _fresh(conn, dataset)
    cur = conn.cursor()
    if q == "q09":
        # tạo bản trùng: nhân đôi mọi dòng, nhân ba dòng đầu tiên của mỗi user
        cur.execute("INSERT INTO login SELECT * FROM login")
        cur.execute("INSERT INTO login SELECT DISTINCT ON (user_id) * FROM login ORDER BY user_id, day")
        cur.execute(sql)
        cur.execute("SELECT user_id, day, count(*) FROM login GROUP BY 1, 2")
        return pg.norm_rows(cur.fetchall())
    cur.execute(sql)
    if cur.description is None:
        raise RuntimeError("câu lệnh không trả về kết quả (thiếu SELECT?)")
    return pg.norm_rows(cur.fetchall())


def _diff(expected, got, limit=6):
    exp, gt = list(map(list, expected)), list(map(list, got))
    missing = [r for r in exp if r not in gt][:limit]
    extra = [r for r in gt if r not in exp][:limit]
    msg = []
    if len(exp) != len(gt):
        msg.append(f"số dòng: mong đợi {len(exp)}, nhận {len(gt)}")
    if missing:
        msg.append(f"thiếu: {missing}")
    if extra:
        msg.append(f"thừa/sai: {extra}")
    return "; ".join(msg) or "khác thứ tự cột hoặc kiểu dữ liệu"


def grade():
    rep = Report("Database A1 — SQL kinh điển")
    ok, why = pg.available()
    if not ok:
        for q in QUERIES:
            rep.skip(q, POINTS[q], why)
        return rep.total()
    with open(os.path.join(HERE, "expected.json"), encoding="utf-8") as f:
        expected = json.load(f)
    conn = pg.connect()
    try:
        for q in QUERIES:
            sql = _strip_comments(_read(os.path.join(ANSWERS, q + ".sql")))
            if not sql:
                rep.add(q, False, POINTS[q], f"chưa có lời giải trong answers/{q}.sql")
                continue
            got_pts, notes = 0, []
            for ds in DATASETS:
                exp = [tuple(r) for r in expected[q][ds]]
                try:
                    got = _run_query(conn, q, sql, ds)
                except Exception as e:  # noqa: BLE001
                    notes.append(f"[bộ {ds}] lỗi SQL: {str(e).strip().splitlines()[0]}")
                    conn.rollback() if not conn.autocommit else None
                    continue
                if got == exp:
                    got_pts += POINTS[q] / len(DATASETS)
                else:
                    label = "công khai" if ds == "a" else "ẩn"
                    notes.append(f"[bộ {ds} — {label}] " + (_diff(exp, got) if ds == "a" else "kết quả sai (bộ ẩn, kiểm tra trường hợp biên: đồng hạng, NULL, phòng rỗng, nhiều cấp quản lý)"))
            rep.partial(q, round(got_pts, 2), POINTS[q], "\n".join(notes))
    finally:
        conn.cursor().execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
        conn.close()
    return rep.total()


def generate(refdir):
    """Dành cho người soạn bài: sinh expected.json từ lời giải tham chiếu."""
    conn = pg.connect()
    out = {}
    for q in QUERIES:
        sql = _strip_comments(_read(os.path.join(refdir, q + ".sql")))
        out[q] = {ds: [list(r) for r in _run_query(conn, q, sql, ds)] for ds in DATASETS}
    conn.cursor().execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
    with open(os.path.join(HERE, "expected.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("đã ghi expected.json")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--generate":
        generate(sys.argv[2])
    else:
        grade()
