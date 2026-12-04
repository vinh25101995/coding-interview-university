"""A8 — Banker's algorithm (bài tính)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import CHECK, ONE_OF, SEQ, grade_quiz  # noqa: E402

TOTAL = [9, 6, 5]
ALLOC = {"T0": [1, 1, 0], "T1": [2, 0, 1], "T2": [3, 1, 1], "T3": [0, 2, 1], "T4": [1, 0, 1]}
MAX = {"T0": [4, 3, 2], "T1": [3, 2, 2], "T2": [6, 2, 3], "T3": [2, 4, 2], "T4": [2, 1, 3]}
AVAIL = [t - sum(a[i] for a in ALLOC.values()) for i, t in enumerate(TOTAL)]
NEED = {k: [MAX[k][i] - ALLOC[k][i] for i in range(3)] for k in ALLOC}


def is_safe_sequence(seq):
    if not isinstance(seq, list) or sorted(str(x).upper() for x in seq) != sorted(ALLOC):
        return False
    work = AVAIL[:]
    for t in (str(x).upper() for x in seq):
        if any(NEED[t][i] > work[i] for i in range(3)):
            return False
        work = [work[i] + ALLOC[t][i] for i in range(3)]
    return True


def safe_after(req_t, req):
    avail = [AVAIL[i] - req[i] for i in range(3)]
    alloc = {k: v[:] for k, v in ALLOC.items()}
    need = {k: v[:] for k, v in NEED.items()}
    alloc[req_t] = [alloc[req_t][i] + req[i] for i in range(3)]
    need[req_t] = [need[req_t][i] - req[i] for i in range(3)]
    if min(avail) < 0 or min(need[req_t]) < 0:
        return False
    done, work = set(), avail
    while len(done) < len(alloc):
        nxt = [t for t in alloc if t not in done and all(need[t][i] <= work[i] for i in range(3))]
        if not nxt:
            return False
        done.add(nxt[0])
        work = [work[i] + alloc[nxt[0]][i] for i in range(3)]
    return True


KEY = [("available", SEQ(*AVAIL), 1)] + [(f"need.{t}", SEQ(*NEED[t]), 1) for t in sorted(NEED)] + [
    ("initial_state_safe", ONE_OF("yes", "có", "safe"), 1),
    ("safe_sequence", CHECK(is_safe_sequence), 2),
    ("t4_request_101", ONE_OF("grant" if safe_after("T4", [1, 0, 1]) else "deny"), 2),
    ("t1_request_100", ONE_OF("grant" if safe_after("T1", [1, 0, 0]) else "deny"), 2),
]


def grade():
    return grade_quiz("OS A8 — Banker's algorithm", os.path.dirname(os.path.abspath(__file__)), KEY)
