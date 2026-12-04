"""A16 — Queueing theory & thời gian truy cập đĩa (bài tính)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import NUM, grade_quiz  # noqa: E402

rot = 0.5 * 60 / 7200 * 1000          # ms
xfer4k = 4 / (200 * 1024) * 1000       # 4KB ở 200MB/s
rand = 5 + rot + xfer4k
KEY = [
    ("q1.random_4k_read_ms", NUM(rand, 0.03), 1), ("q1.max_iops", NUM(1000 / rand, 0.04), 1),
    ("q1.sequential_1mb_ms", NUM(5 + rot + 1 / 200 * 1000, 0.03), 1), ("q1.random_256x4k_s", NUM(256 * rand / 1000, 0.04), 1),
    ("q2.utilization", NUM(0.8), 1), ("q2.tq_ms", NUM(32), 1), ("q2.time_in_system_ms", NUM(40), 1),
    ("q2.avg_requests_in_system", NUM(4), 1), ("q2.tq_ms_at_120_per_s", NUM(192), 1),
    ("q3.busy_connections", NUM(6), 1), ("q3.min_pool_for_70pct", NUM(9, 0), 1),
]


def grade():
    return grade_quiz("OS A16 — Queueing & I/O", os.path.dirname(os.path.abspath(__file__)), KEY)
