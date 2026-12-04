"""A6 — Tự cài spinlock, TTAS, ticket lock, futex mutex (C)"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = os.path.join(HERE, "student")
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from cbuild import have  # noqa: E402
from core import Report, need, run  # noqa: E402


def parse(rep, out, code):
    seen = False
    for line in out.splitlines():
        if line.startswith("RESULT\t"):
            _, name, pts, st, msg = (line.split("\t") + [""])[:5]
            rep.add(name, st == "PASS", int(pts), msg)
            seen = True
    return seen


def grade():
    rep = Report("OS A6 — Lock tự cài")
    if not need("gcc", "Cài gcc (Linux/WSL)."):
        rep.skip("toàn bộ", 14, "thiếu gcc")
        return rep.total()
    build = os.path.join(HERE, "build")
    os.makedirs(build, exist_ok=True)
    exe = os.path.join(build, "test_locks")
    obj = os.path.join(build, "locks.o")
    code, out, err = run(["gcc", "-std=c11", "-O2", "-g", "-Wall", "-Wextra", "-Werror", "-pthread", "-c",
                          os.path.join(STUDENT, "locks.c"), "-I", STUDENT, "-o", obj], timeout=120)
    if code == 0:
        code, out, err = run(["gcc", "-std=c11", "-O2", "-g", "-pthread", "-I", STUDENT,
                              os.path.join(HERE, "harness", "test_locks.c"), obj, "-o", exe], timeout=120)
    if not rep.add("biên dịch", code == 0, 1, err.strip()[-1000:]):
        return rep.total()
    code, out, err = run([exe], timeout=90)
    if not parse(rep, out, code) or code != 0:
        rep.add("chạy harness chính", False, 0, "treo/crash (exit %s) — deadlock? quên unlock?" % code)
    code, out, err = run([exe, "20000", "ticket"], timeout=60)
    if not parse(rep, out, code):
        rep.add("ticket: loại trừ lẫn nhau", False, 2, "quá thời gian (60s) hoặc crash — ticket lock với nhiều thread hơn core cần nhường CPU (sched_yield)")
    if have("strace"):
        code, out, err = run(["strace", "-f", "-c", "-e", "trace=futex", exe, "uncontended"], timeout=60)
        m = re.search(r"^\s*[\d.]+\s+[\d.]+\s+\d+\s+(\d+)\s+(?:\d+\s+)?futex\s*$", err, re.M)
        calls = int(m.group(1)) if m else 0
        if code is None or code == 3:
            rep.add("fmutex không tranh chấp: ~0 syscall futex", False, 2, "quá thời gian" if code is None else "fmutex chưa loại trừ đúng")
        else:
            rep.add("fmutex không tranh chấp: ~0 syscall futex (1 triệu lần lock/unlock)", calls < 10, 2, f"đếm được {calls} lần gọi futex")
    else:
        rep.skip("fmutex không tranh chấp: 0 syscall", 2, "cần strace (apt install strace)")
    return rep.total()
