"""P4 — Pintos Virtual Memory (Stanford, đọc kết quả make check)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from pintos import grade_pintos  # noqa: E402

GROUPS = [
    ("stack growth", ["pt-*"], 20),
    ("paging & swap", ["page-*"], 45),
    ("mmap", ["mmap-*"], 35),
]


def grade():
    return grade_pintos("OS P4 — Pintos VM", "vm", GROUPS)
