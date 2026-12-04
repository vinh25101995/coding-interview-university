"""A17 — Bài tính file system (inode, FAT, link, crash)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import NUM, ONE_OF, grade_quiz  # noqa: E402

P = 1024 // 4
KEY = [
    ("q1.max_file_kb", NUM(10 + P + P * P, 0), 2), ("q2.disk_reads", NUM(4, 0), 1), ("q3.disk_reads", NUM(7, 0), 1),
    ("q4.fat_lookups", NUM(90, 0.012), 1),
    ("q5.hard_link_data_survives", ONE_OF("yes", "có"), 1), ("q5.cat_dangling_symlink", ONE_OF("error", "lỗi"), 1),
    ("q5.open_fd_still_readable", ONE_OF("yes", "có"), 1),
    ("q6.only_directory_block_written", ONE_OF("dangling"), 1), ("q6.only_bitmap_written", ONE_OF("leak"), 1),
]


def grade():
    return grade_quiz("OS A17 — File system", os.path.dirname(os.path.abspath(__file__)), KEY)
