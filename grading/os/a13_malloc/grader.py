"""A13 — Tự viết malloc/free/realloc trên mem_sbrk (C)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = os.path.join(HERE, "student")
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report, need, run  # noqa: E402

TESTS = [
    ("basic", "malloc nhiều cỡ: căn lề 16, nằm trong heap, không chồng nhau", 2),
    ("edge", "malloc(0), free(NULL), realloc giữ dữ liệu", 2),
    ("reuse", "tái dùng khối đã free (heap không phình)", 2),
    ("coalesce", "gộp khối trống liền kề", 2),
    ("trace", "trace ngẫu nhiên 100k thao tác: dữ liệu toàn vẹn", 3),
    ("util50", "utilization >= 50%", 2),
    ("util65", "utilization >= 65% (tách khối + gộp khối tốt, hoặc best fit / segregated list)", 1),
    ("speed", "200k thao tác dưới 8 giây", 1),
]


def grade():
    rep = Report("OS A13 — malloc")
    if not need("gcc", "Cài gcc (Linux/WSL)."):
        rep.skip("toàn bộ", 16, "thiếu gcc")
        return rep.total()
    b = os.path.join(HERE, "build")
    os.makedirs(b, exist_ok=True)
    exe, obj = os.path.join(b, "test_mm"), os.path.join(b, "mm.o")
    inc = ["-I", STUDENT, "-I", os.path.join(HERE, "harness")]
    code, _, err = run(["gcc", "-std=c11", "-O2", "-g", "-Wall", "-Wextra", "-Werror", "-c", os.path.join(STUDENT, "mm.c"), "-o", obj] + inc, timeout=120)
    if code == 0:
        code, _, err = run(["gcc", "-std=c11", "-O2", "-g", os.path.join(HERE, "harness", "test_mm.c"), os.path.join(HERE, "harness", "memlib.c"), obj, "-o", exe] + inc, timeout=120)
    if not rep.add("biên dịch", code == 0, 1, err.strip()[-1000:]):
        return rep.total()
    code, out, err = run(["nm", "-u", obj], timeout=30)
    banned = [s for s in ("malloc", "calloc", "realloc", "sbrk", "mmap", "brk") if any(l.split()[-1] == s for l in out.splitlines() if l.strip())]
    for arg, name, pts in TESTS:
        code, out, err = run([exe, arg], timeout=60)
        rep.add(name, code == 0, pts, "quá 60s" if code is None else ((out + err).strip()[-300:] or f"crash (exit {code})"))
    rep.add("chỉ lấy bộ nhớ qua mem_sbrk (không gọi malloc/sbrk/mmap)", not banned and rep.rows[1][1] > 0, 1,
            "đang gọi: " + ", ".join(banned) if banned else "chưa qua test cơ bản")
    code, out, _ = run([exe, "util"], timeout=60)
    if code == 0:
        print(f"  (utilization đo được: {out.strip()})")
    return rep.total()
