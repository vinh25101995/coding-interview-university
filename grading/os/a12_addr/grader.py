"""A12 — Dịch địa chỉ, page table nhiều tầng, TLB"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import HEX, NUM, ONE_OF, grade_quiz  # noqa: E402

VA = 0x00403ABC
KEY = [
    ("q1.level1_index", HEX(VA >> 22), 1), ("q1.level2_index", HEX((VA >> 12) & 0x3FF), 1),
    ("q1.offset", HEX(VA & 0xFFF), 1), ("q1.physical", HEX((0x2F << 12) | (VA & 0xFFF)), 2),
    ("q2.entries_per_table", NUM(512, 0), 1), ("q2.levels", NUM(4, 0), 1), ("q2.flat_table_bytes", NUM(2 ** 36 * 8, 0), 1),
    ("q3.reach_4k_kb", NUM(256, 0), 1), ("q3.reach_2m_mb", NUM(128, 0), 1),
    ("q4.eat_ns", NUM(0.98 * 80.5 + 0.02 * 400.5, 0.01), 2),
    ("q5.eat_ns", NUM(0.999 * 100 + 0.001 * 10_000_000, 0.01), 1), ("q5.slowdown_x", NUM(101, 0.03), 1),
    ("q6.va_0x1A00", HEX(0x5A00), 1), ("q6.va_0x2100", ONE_OF("fault", "exception", "segfault", "lỗi"), 1),
]


def grade():
    return grade_quiz("OS A12 — Address translation & TLB", os.path.dirname(os.path.abspath(__file__)), KEY)
