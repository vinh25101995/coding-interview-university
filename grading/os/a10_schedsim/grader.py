"""A10 — Scheduler simulator (FCFS/SJF/SRTF/RR, giao kèo JSON qua stdin/stdout)"""
import json
import os
import random
import shlex
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report, close, run  # noqa: E402


def simulate(spec):
    jobs = spec["jobs"]
    order = {j["id"]: i for i, j in enumerate(jobs)}
    arr = {j["id"]: j["arrival"] for j in jobs}
    rem = {j["id"]: j["burst"] for j in jobs}
    pol, q = spec["policy"], spec.get("quantum", 1)
    t, slices, first, fin = 0, [], {}, {}
    byarr = sorted(jobs, key=lambda j: (j["arrival"], order[j["id"]]))

    def push(jid, a, b):
        if a == b:
            return
        if slices and slices[-1][0] == jid and slices[-1][2] == a:
            slices[-1][2] = b
        else:
            slices.append([jid, a, b])

    if pol in ("fcfs", "sjf", "srtf"):
        left = [j["id"] for j in jobs]
        while left:
            ready = [x for x in left if arr[x] <= t]
            if not ready:
                nt = min(arr[x] for x in left)
                push("IDLE", t, nt)
                t = nt
                continue
            if pol == "fcfs":
                key = lambda x: (arr[x], order[x])
            else:
                key = lambda x: (rem[x], arr[x], order[x])
            x = min(ready, key=key)
            first.setdefault(x, t)
            step = 1 if pol == "srtf" else rem[x]
            push(x, t, t + step)
            t += step
            rem[x] -= step
            if rem[x] == 0:
                fin[x] = t
                left.remove(x)
    elif pol == "rr":
        Q, i = deque(), 0

        def admit(upto):
            nonlocal i
            while i < len(byarr) and byarr[i]["arrival"] <= upto:
                Q.append(byarr[i]["id"])
                i += 1
        admit(t)
        while Q or i < len(byarr):
            if not Q:
                nt = byarr[i]["arrival"]
                push("IDLE", t, nt)
                t = nt
                admit(t)
                continue
            x = Q.popleft()
            first.setdefault(x, t)
            r = min(q, rem[x])
            push(x, t, t + r)
            t += r
            rem[x] -= r
            admit(t)
            if rem[x]:
                Q.append(x)
            else:
                fin[x] = t
    n = len(jobs)
    bursts = {j["id"]: j["burst"] for j in jobs}
    return {"gantt": slices,
            "avg_waiting": sum(fin[x] - arr[x] - bursts[x] for x in fin) / n,
            "avg_turnaround": sum(fin[x] - arr[x] for x in fin) / n,
            "avg_response": sum(first[x] - arr[x] for x in first) / n}


A9 = [{"id": "P1", "arrival": 0, "burst": 8}, {"id": "P2", "arrival": 1, "burst": 4},
      {"id": "P3", "arrival": 2, "burst": 9}, {"id": "P4", "arrival": 3, "burst": 5}]


def cases():
    out = [("A9 " + p, {"policy": p, "jobs": A9, **({"quantum": 4} if p == "rr" else {})}) for p in ("fcfs", "sjf", "srtf", "rr")]
    out.append(("idle gap rr", {"policy": "rr", "quantum": 2, "jobs": [{"id": "A", "arrival": 0, "burst": 3}, {"id": "B", "arrival": 10, "burst": 2}]}))
    out.append(("simultaneous arrivals srtf", {"policy": "srtf", "jobs": [{"id": "X", "arrival": 0, "burst": 3}, {"id": "Y", "arrival": 0, "burst": 3}, {"id": "Z", "arrival": 1, "burst": 1}]}))
    rnd = random.Random(162)
    for k in range(16):
        jobs = [{"id": f"J{i}", "arrival": rnd.randint(0, 30), "burst": rnd.randint(1, 12)} for i in range(rnd.randint(3, 9))]
        p = ("fcfs", "sjf", "srtf", "rr")[k % 4]
        spec = {"policy": p, "jobs": jobs}
        if p == "rr":
            spec["quantum"] = rnd.randint(1, 5)
        out.append((f"ngẫu nhiên #{k + 1} ({p})", spec))
    return out


def student_cmd():
    with open(os.path.join(HERE, "cmd.txt"), encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    return lines[0] if lines else None


def grade():
    rep = Report("OS A10 — Scheduler simulator")
    cmd = student_cmd()
    if not cmd:
        rep.skip("toàn bộ", 22, "chưa ghi lệnh chạy simulator vào os/a10_schedsim/cmd.txt")
        return rep.total()
    for name, spec in cases():
        exp = simulate(spec)
        code, out, err = run(shlex.split(cmd), cwd=HERE, input=json.dumps(spec), timeout=20)
        try:
            got = json.loads(out)
        except ValueError:
            rep.add(name, False, 1, f"không đọc được JSON (exit {code}): {(err or out).strip()[:200]}")
            continue
        problems = []
        if [list(map(str, s)) for s in got.get("gantt", [])] != [list(map(str, s)) for s in exp["gantt"]]:
            problems.append(f"gantt mong đợi {exp['gantt']}\n nhận {got.get('gantt')}")
        for k in ("avg_waiting", "avg_turnaround", "avg_response"):
            if not close(got.get(k), exp[k], 0.001):
                problems.append(f"{k}: mong đợi {exp[k]:.4g}, nhận {got.get(k)}")
        rep.add(name, not problems, 1, "\n".join(problems) + f"\n input: {json.dumps(spec)}" if problems else "")
    return rep.total()
