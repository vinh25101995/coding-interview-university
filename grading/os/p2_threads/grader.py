"""P2 — Pintos Threads (đọc kết quả make check)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from pintos import grade_pintos  # noqa: E402

GROUPS = [
    ("alarm clock", ["alarm-*"], 25),
    ("priority scheduler", ["priority-change", "priority-preempt", "priority-fifo", "priority-sema", "priority-condvar"], 30),
    ("priority donation", ["priority-donate-*"], 45),
    ]


def grade():
    return grade_pintos("OS P2 — Pintos Threads", "threads", GROUPS)
