"""A14 — Page replacement simulator (FIFO, LRU, OPT, Clock — giao kèo JSON)"""
import json
import os
import random
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report, run  # noqa: E402


def simulate(spec):
    alg, n, refs = spec["algorithm"], spec["frames"], spec["refs"]
    faults, evicted = 0, []
    if alg == "clock":
        frames, ref, hand = [], [], 0
        for p in refs:
            if p in frames:
                ref[frames.index(p)] = 1
                continue
            faults += 1
            if len(frames) < n:
                frames.append(p)
                ref.append(1)
                continue
            while ref[hand]:
                ref[hand] = 0
                hand = (hand + 1) % n
            evicted.append(frames[hand])
            frames[hand], ref[hand] = p, 1
            hand = (hand + 1) % n
        return {"faults": faults, "evicted": evicted}
    mem, loaded, last = [], {}, {}
    for i, p in enumerate(refs):
        if p in mem:
            last[p] = i
            continue
        faults += 1
        if len(mem) == n:
            if alg == "fifo":
                v = min(mem, key=lambda y: loaded[y])
            elif alg == "lru":
                v = min(mem, key=lambda y: last[y])
            else:
                rest = refs[i + 1:]
                v = max(mem, key=lambda y: (rest.index(y) if y in rest else 10 ** 9, -loaded[y]))
            mem.remove(v)
            evicted.append(v)
        mem.append(p)
        loaded[p] = last[p] = i
    return {"faults": faults, "evicted": evicted}


def cases():
    out = []
    s = list("ABCABDADBCB")
    for a in ("fifo", "lru", "opt", "clock"):
        out.append((f"đề bài ({a})", {"algorithm": a, "frames": 3, "refs": s}))
    b = [str(x) for x in [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]]
    out.append(("Bélády 3 frame", {"algorithm": "fifo", "frames": 3, "refs": b}))
    out.append(("Bélády 4 frame", {"algorithm": "fifo", "frames": 4, "refs": b}))
    rnd = random.Random(7)
    for k in range(12):
        a = ("fifo", "lru", "opt", "clock")[k % 4]
        refs = [str(rnd.choice("ABCDEFGH" if k % 2 else "ABCDEF")) for _ in range(rnd.randint(10, 40))]
        out.append((f"ngẫu nhiên #{k + 1} ({a})", {"algorithm": a, "frames": rnd.randint(2, 5), "refs": refs}))
    return out


def grade():
    rep = Report("OS A14 — Page replacement simulator")
    with open(os.path.join(HERE, "cmd.txt"), encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    if not lines:
        rep.skip("toàn bộ", 18, "chưa ghi lệnh chạy vào os/a14_pagersim/cmd.txt")
        return rep.total()
    for name, spec in cases():
        exp = simulate(spec)
        code, out, err = run(shlex.split(lines[0]), cwd=HERE, input=json.dumps(spec), timeout=20)
        try:
            got = json.loads(out)
        except ValueError:
            rep.add(name, False, 1, f"không đọc được JSON (exit {code}): {(err or out).strip()[:200]}")
            continue
        ok = got.get("faults") == exp["faults"] and [str(x) for x in got.get("evicted", [])] == exp["evicted"]
        rep.add(name, ok, 1, "" if ok else f"mong đợi {exp}, nhận {got}\n input: {json.dumps(spec)}")
    return rep.total()
