"""A18 — ARIES bằng tay (chấm file answers.txt)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report, check_answer, load_answers  # noqa: E402

KEY = [
    ("analysis.att", {"T1"}, 2), ("analysis.t1_last_lsn", 80, 1),
    ("analysis.dpt.P1", 20, 1), ("analysis.dpt.P2", 60, 1), ("analysis.dpt.P3", 80, 1),
    ("redo.start_lsn", 20, 1), ("redo.applied", {60, 80}, 2), ("redo.skipped", {20, 40}, 2),
    ("undo.order", [80, 60, 20], 2), ("undo.clr_count", 3, 1),
    ("final.A", 1, 1), ("final.B", 6, 1), ("final.C", 0, 1),
]


def grade():
    rep = Report("Database A18 — ARIES")
    ans = load_answers(os.path.join(HERE, "answers.txt"))
    for key, exp, pts in KEY:
        if isinstance(exp, set) and all(isinstance(x, int) for x in exp):
            check_answer(rep, ans, key, lambda g, e=exp: isinstance(g, list) and set(g) == e, pts)
        else:
            check_answer(rep, ans, key, exp, pts)
    return rep.total()


if __name__ == "__main__":
    grade()
