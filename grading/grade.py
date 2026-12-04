#!/usr/bin/env python3
"""Chấm điểm bài tập.

    python grading/grade.py                 # liệt kê các bài có grader
    python grading/grade.py db a01          # chấm một bài
    python grading/grade.py os              # chấm mọi bài của một module
    python grading/grade.py all             # chấm tất cả

Kết quả mỗi lần chấm được ghi thêm vào grading/scores.csv để theo dõi tiến độ.
"""
import csv
import datetime
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
from core import BOLD  # noqa: E402

MODULES = {"db": "database", "os": "os"}


def discover():
    found = []
    for short, folder in MODULES.items():
        base = os.path.join(HERE, folder)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            g = os.path.join(base, name, "grader.py")
            if os.path.isfile(g):
                found.append((short, name.split("_")[0], name, g))
    return found


def load(path):
    spec = importlib.util.spec_from_file_location("grader_" + str(abs(hash(path))), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    items = discover()
    if not argv:
        print("Các bài có grader:\n")
        for short, ex, name, path in items:
            doc = (load(path).__doc__ or "").strip().splitlines()
            print(f"  {short} {ex:<5} {doc[0] if doc else name}")
        print("\nVí dụ: python grading/grade.py db a01")
        return 0
    if argv[0] == "all":
        sel = items
    else:
        sel = [i for i in items if i[0] == argv[0] and (len(argv) < 2 or i[1] == argv[1].lower())]
    if not sel:
        print("Không tìm thấy bài. Chạy không tham số để xem danh sách.")
        return 2
    results = []
    for short, ex, name, path in sel:
        mod = load(path)
        try:
            got, mx = mod.grade()
        except KeyboardInterrupt:
            raise
        except Exception as e:  # grader không được làm sập cả lượt chấm
            print(f"  Grader {short} {ex} lỗi: {e!r}")
            got, mx = 0, 1
        results.append((short, ex, got, mx))
    if len(results) > 1:
        print(BOLD("\n=== Tổng hợp ==="))
        for short, ex, got, mx in results:
            print(f"  {short} {ex:<5} {got:>6g}/{mx:<4} ({100.0 * got / mx if mx else 0:.0f}%)")
    with open(os.path.join(HERE, "scores.csv"), "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        now = datetime.datetime.now().isoformat(timespec="seconds")
        for short, ex, got, mx in results:
            w.writerow([now, short, ex, got, mx])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
