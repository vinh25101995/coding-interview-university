"""P1 — Pintos User Programs (đọc kết quả make check)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from pintos import grade_pintos  # noqa: E402

GROUPS = [
    ("argument passing", ["args-*"], 10),
    ("kiểm tra con trỏ người dùng", ["sc-*", "bad-*"], 15),
    ("halt / exit / exec / wait", ["halt", "exit", "exec-*", "wait-*", "multi-recurse"], 25),
    ("file syscalls", ["create-*", "open-*", "close-*", "read-*", "write-*", "multi-child-fd"], 25),
    ("chặn ghi file thực thi", ["rox-*"], 10),
    ("không rò tài nguyên", ["multi-oom"], 15),
]


def grade():
    return grade_pintos("OS P1 — Pintos User Programs", "userprog", GROUPS)
