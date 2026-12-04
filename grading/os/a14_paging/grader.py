"""A14 — Thay trang tính tay (FIFO, LRU, OPT, Bélády)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import NUM, ONE_OF, grade_quiz  # noqa: E402


def faults(seq, n, alg):
    mem, f, last = [], 0, {}
    for i, x in enumerate(seq):
        if x in mem:
            last[x] = i
            continue
        f += 1
        if len(mem) == n:
            if alg == "fifo":
                v = mem[0]
            elif alg == "lru":
                v = min(mem, key=lambda y: last[y])
            else:
                rest = seq[i + 1:]
                v = max(mem, key=lambda y: rest.index(y) if y in rest else 10 ** 9)
            mem.remove(v)
        mem.append(x)
        last[x] = i
    return f


S = list("ABCABDADBCB")
B = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
KEY = [("fifo.faults", NUM(faults(S, 3, "fifo"), 0), 1), ("lru.faults", NUM(faults(S, 3, "lru"), 0), 1),
       ("opt.faults", NUM(faults(S, 3, "opt"), 0), 1),
       ("belady.fifo_3_frames", NUM(faults(B, 3, "fifo"), 0), 1), ("belady.fifo_4_frames", NUM(faults(B, 4, "fifo"), 0), 1),
       ("lru_has_belady_anomaly", ONE_OF("no", "không"), 1)]


def grade():
    return grade_quiz("OS A14 — Thay trang (tính tay)", os.path.dirname(os.path.abspath(__file__)), KEY)
