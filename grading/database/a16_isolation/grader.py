"""A16 — Isolation anomaly: dự đoán rồi đối chiếu với PostgreSQL thật"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report, load_answers, norm  # noqa: E402
import pg  # noqa: E402

LEVELS = {"read_committed": "READ COMMITTED", "repeatable_read": "REPEATABLE READ", "serializable": "SERIALIZABLE"}
SCHEMA = "grade_a16"


def setup(c):
    cur = c.cursor()
    cur.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
    cur.execute(f"CREATE SCHEMA {SCHEMA}")
    cur.execute(f"""
        CREATE TABLE {SCHEMA}.acct(id int PRIMARY KEY, bal int);
        INSERT INTO {SCHEMA}.acct VALUES (1, 100);
        CREATE TABLE {SCHEMA}.emp(id serial PRIMARY KEY, dept int);
        INSERT INTO {SCHEMA}.emp(dept) VALUES (1), (1), (2);
        CREATE TABLE {SCHEMA}.product(id int PRIMARY KEY, stock int);
        INSERT INTO {SCHEMA}.product VALUES (1, 10);
        CREATE TABLE {SCHEMA}.doctor(name text PRIMARY KEY, on_call bool);
        INSERT INTO {SCHEMA}.doctor VALUES ('alice', true), ('bob', true);
    """)


class Session:
    def __init__(self, level):
        self.c = pg.connect(autocommit=True)
        self.cur = self.c.cursor()
        self.cur.execute(f"SET search_path TO {SCHEMA}")
        self.cur.execute("SET statement_timeout = '5s'")
        self.cur.execute(f"BEGIN ISOLATION LEVEL {level}")

    def q(self, sql):
        self.cur.execute(sql)
        return self.cur.fetchone()[0] if self.cur.description else None

    def close(self):
        self.c.close()


def scenario(name, level):
    """Trả 'occurs' | 'prevented' | 'error'."""
    admin = pg.connect()
    setup(admin)
    t1, t2 = Session(level), Session(level)
    try:
        if name == "dirty_read":
            t1.q("UPDATE acct SET bal = 0 WHERE id = 1")
            seen = t2.q("SELECT bal FROM acct WHERE id = 1")
            t1.q("ROLLBACK"); t2.q("COMMIT")
            return "occurs" if seen == 0 else "prevented"
        if name == "nonrepeatable_read":
            r1 = t2.q("SELECT bal FROM acct WHERE id = 1")
            t1.q("UPDATE acct SET bal = bal + 50 WHERE id = 1"); t1.q("COMMIT")
            r2 = t2.q("SELECT bal FROM acct WHERE id = 1"); t2.q("COMMIT")
            return "occurs" if r1 != r2 else "prevented"
        if name == "phantom":
            c1 = t2.q("SELECT count(*) FROM emp WHERE dept = 1")
            t1.q("INSERT INTO emp(dept) VALUES (1)"); t1.q("COMMIT")
            c2 = t2.q("SELECT count(*) FROM emp WHERE dept = 1"); t2.q("COMMIT")
            return "occurs" if c1 != c2 else "prevented"
        if name == "lost_update":
            s1 = t1.q("SELECT stock FROM product WHERE id = 1")
            s2 = t2.q("SELECT stock FROM product WHERE id = 1")
            t1.q(f"UPDATE product SET stock = {s1 - 1} WHERE id = 1"); t1.q("COMMIT")
            t2.q(f"UPDATE product SET stock = {s2 - 1} WHERE id = 1"); t2.q("COMMIT")
            final = _one(admin, f"SELECT stock FROM {SCHEMA}.product")
            return "occurs" if final == 9 else "prevented"
        if name == "write_skew":
            n1 = t1.q("SELECT count(*) FROM doctor WHERE on_call")
            n2 = t2.q("SELECT count(*) FROM doctor WHERE on_call")
            if n1 >= 2:
                t1.q("UPDATE doctor SET on_call = false WHERE name = 'alice'")
            if n2 >= 2:
                t2.q("UPDATE doctor SET on_call = false WHERE name = 'bob'")
            t1.q("COMMIT"); t2.q("COMMIT")
            left = _one(admin, f"SELECT count(*) FROM {SCHEMA}.doctor WHERE on_call")
            return "occurs" if left == 0 else "prevented"
        raise ValueError(name)
    except Exception as e:  # noqa: BLE001
        if pg.is_serialization_error(e):
            return "error"
        raise
    finally:
        t1.close(); t2.close()
        admin.cursor().execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
        admin.close()


def _one(conn, sql):
    cur = conn.cursor()
    cur.execute(sql)
    return cur.fetchone()[0]


ANOMALIES = ["dirty_read", "nonrepeatable_read", "phantom", "lost_update", "write_skew"]
THEORY = {"theory.snapshot_isolation_prevents_lost_update": "yes",
          "theory.snapshot_isolation_prevents_write_skew": "no",
          "theory.postgres_allows_dirty_read": "no"}


def grade():
    rep = Report("Database A16 — Isolation anomaly (dự đoán vs thực tế)")
    ans = load_answers(os.path.join(HERE, "predictions.txt"))
    ok, why = pg.available()
    if not ok:
        rep.skip("chạy kịch bản", 15, why)
    else:
        table = []
        for a in ANOMALIES:
            row = []
            for lv, lvsql in LEVELS.items():
                actual = scenario(a, lvsql)
                row.append(actual)
                key = f"{a}.{lv}"
                pred = ans.get(key)
                rep.add(key, pred is not None and norm(pred) == actual, 1,
                        f"bạn dự đoán: {pred or '(trống)'} — thực tế: {actual}")
            table.append((a, row))
        print("\n  Kết quả thực tế trên PostgreSQL:")
        print("  {:<20}{:<16}{:<16}{:<16}".format("", *LEVELS))
        for a, row in table:
            print("  {:<20}{:<16}{:<16}{:<16}".format(a, *row))
    for k, v in THEORY.items():
        rep.add(k, norm(ans.get(k, "")) == v, 1, f"bạn trả lời: {ans.get(k, '(trống)')}")
    return rep.total()


if __name__ == "__main__":
    grade()
