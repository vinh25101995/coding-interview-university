"""Kết nối PostgreSQL cho các grader Database.

Chuỗi kết nối lấy từ biến môi trường DATABASE_URL, mặc định khớp lệnh docker trong đề:
    docker run -d --name pg -e POSTGRES_PASSWORD=pg -p 5432:5432 postgres:16
Cần driver: pip install "psycopg[binary]"   (hoặc psycopg2-binary)
"""
import datetime
import decimal
import os

DEFAULT_URL = "postgresql://postgres:pg@localhost:5432/postgres"

try:
    import psycopg  # v3
    DRIVER = "psycopg"
except ImportError:  # pragma: no cover
    psycopg = None
    try:
        import psycopg2 as psycopg  # noqa: F811
        DRIVER = "psycopg2"
    except ImportError:
        DRIVER = None


def url():
    return os.environ.get("DATABASE_URL", DEFAULT_URL)


def available():
    if DRIVER is None:
        return False, 'chưa cài driver: pip install "psycopg[binary]"'
    try:
        c = connect()
        c.close()
        return True, ""
    except Exception as e:  # noqa: BLE001
        return False, f"không kết nối được {url()} ({e.__class__.__name__}: {' '.join(str(e).split())[:140]})"


def connect(autocommit=True):
    c = psycopg.connect(url())
    c.autocommit = autocommit
    return c


def is_serialization_error(e):
    code = getattr(e, "sqlstate", None) or getattr(e, "pgcode", None)
    return code in ("40001", "40P01")


def norm_value(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, (int,)):
        return str(v)
    if isinstance(v, (float, decimal.Decimal)):
        d = decimal.Decimal(str(v)).quantize(decimal.Decimal("0.001"))
        s = format(d.normalize(), "f")
        return "0" if s in ("-0", "") else s
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    return str(v).strip()


def norm_rows(rows):
    return sorted([tuple(norm_value(v) for v in r) for r in rows], key=lambda r: tuple("" if x is None else x for x in r))
