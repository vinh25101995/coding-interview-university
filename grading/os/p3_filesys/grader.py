"""P3 — Pintos File Systems (đọc kết quả make check)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from pintos import grade_pintos  # noqa: E402

GROUPS = [
    ("vẫn qua test userprog", ["args-*", "sc-*", "exec-*", "wait-*", "create-*", "open-*", "read-*", "write-*", "rox-*", "multi-*"], 25),
    ("extensible files", ["grow-*"], 25),
    ("subdirectories", ["dir-*"], 25),
    ("đồng bộ hoá", ["syn-*"], 10),
    ("persistence", ["*-persistence"], 15),
]


def grade():
    return grade_pintos("OS P3 — Pintos File Systems", "filesys", GROUPS)
