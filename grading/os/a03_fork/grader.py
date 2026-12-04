"""A3 — fork/exec/wait: đoán output (bài ✍️)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import NUM, ONE_OF, grade_quiz  # noqa: E402

KEY = [
    ("a.child_prints_x", NUM(2, 0), 1), ("a.parent_prints_x", NUM(1, 0), 1), ("b.hi_lines", NUM(8, 0), 1),
    ("c.terminal_A_count", NUM(2, 0), 1), ("c.file_A_count", NUM(2, 0), 1),
    ("c2.terminal_A_count", NUM(1, 0), 1), ("c2.file_A_count", NUM(2, 0), 1),
    ("d.first_line", ONE_OF("child"), 1), ("d.line_count", NUM(2, 0), 1),
    ("e.after_exec_printed", ONE_OF("no", "không"), 1), ("e.done_lines", NUM(1, 0), 1),
    ("zombie_ps_state", ONE_OF("Z"), 1), ("timeout_exit_code", NUM(124, 0), 1),
    ("not_found_exit_code", NUM(127, 0), 1), ("sigkill_exit_code", NUM(137, 0), 1),
]


def grade():
    return grade_quiz("OS A3 — fork/exec/wait (đoán output)", os.path.dirname(os.path.abspath(__file__)), KEY)
