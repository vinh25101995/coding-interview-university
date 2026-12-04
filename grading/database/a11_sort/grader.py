"""A11 — External merge sort (Java, toydb.sort) + chạy thật với heap 32MB"""
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from core import run  # noqa: E402
from javarun import grade_java  # noqa: E402

N = 6_000_000          # ~48MB nếu giữ hết dưới dạng long[] → không vừa heap 32MB
MEM = 200_000


def memory_bound(rep, cp):
    d = tempfile.mkdtemp(prefix="extsort")
    src, dst = os.path.join(d, "in.txt"), os.path.join(d, "out.txt")
    rnd = random.Random(2024)
    total, xor = 0, 0
    with open(src, "w") as f:
        chunk = []
        for _ in range(N):
            x = rnd.randint(-10**12, 10**12)
            total += x
            xor ^= x & 0xFFFFFFFFFFFF
            chunk.append(str(x))
            if len(chunk) == 100_000:
                f.write("\n".join(chunk) + "\n")
                chunk = []
    code, out, err = run(["java", "-Xmx32m", "-cp", cp, "toydb.sort.SortMain", src, dst, str(MEM)], timeout=300)
    if code != 0:
        rep.add("6 triệu số với -Xmx32m", False, 3, ("quá thời gian" if code is None else (err or out).strip()[-400:]))
        return
    prev, n, s, xx, ok = None, 0, 0, 0, True
    with open(dst) as f:
        for line in f:
            if not line.strip():
                continue
            v = int(line)
            if prev is not None and v < prev:
                ok = False
                break
            prev, n, s, xx = v, n + 1, s + v, xx ^ (v & 0xFFFFFFFFFFFF)
    good = ok and n == N and s == total and xx == xor
    rep.add("6 triệu số với -Xmx32m (thật sự sort ngoài)", good, 3,
            "" if good else f"sai: đã sắp={ok}, số dòng={n}/{N}, checksum {'khớp' if s == total else 'lệch'}")
    for p in (src, dst):
        os.remove(p)


def grade():
    return grade_java("Database A11 — External merge sort", "sort", ["toydb.sort.ExternalSorterTest"], extra=memory_bound)
