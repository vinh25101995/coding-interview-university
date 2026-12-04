"""A7 — Monitor: bounded buffer, readers/writers ưu tiên writer, barrier (C)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = os.path.join(HERE, "student")
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from core import Report, need, run  # noqa: E402

TESTS = [
    ("bbuf", "bounded buffer: 4 producer × 4 consumer, không mất/trùng", 3),
    ("bbuf_close", "bounded buffer: FIFO, close đánh thức consumer", 2),
    ("bbuf_mesa", "bounded buffer: chịu được spurious wakeup / Mesa semantics", 2),
    ("bbuf_blocks", "bounded buffer: producer chờ bằng cond var, không busy-wait", 1),
    ("rw", "readers/writers: writer độc quyền, reader chạy song song", 2),
    ("rw_pref", "readers/writers: ưu tiên writer đang chờ", 2),
    ("barrier", "barrier dùng lại được (6 thread × 2000 vòng, có spurious wakeup)", 3),
]


def build(rep, extra=None, name="build"):
    out_dir = os.path.join(HERE, "build")
    os.makedirs(out_dir, exist_ok=True)
    exe = os.path.join(out_dir, name)
    obj = os.path.join(out_dir, name + ".o")
    flags = extra or []
    code, _, err = run(["gcc", "-std=c11", "-O2", "-g", "-Wall", "-Wextra", "-Werror", "-pthread", "-c", "-I", STUDENT,
                        os.path.join(STUDENT, "monitor.c"), "-o", obj] + flags, timeout=120)
    if code == 0:
        code, _, err = run(["gcc", "-std=c11", "-O2", "-g", "-pthread", "-I", STUDENT,
                            os.path.join(HERE, "harness", "test_monitor.c"), os.path.join(HERE, "harness", "spurious.c"),
                            obj, "-o", exe, "-Wl,--wrap=pthread_cond_wait"] + flags, timeout=120)
    return (exe if code == 0 else None), err


def grade():
    rep = Report("OS A7 — Monitor")
    if not need("gcc", "Cài gcc (Linux/WSL)."):
        rep.skip("toàn bộ", 14, "thiếu gcc")
        return rep.total()
    exe, err = build(rep)
    if not rep.add("biên dịch", exe is not None, 1, err.strip()[-1000:]):
        return rep.total()
    for arg, name, pts in TESTS:
        code, out, err = run([exe, arg], timeout=30)
        rep.add(name, code == 0, pts, "quá 30s — deadlock / lost wakeup?" if code is None else (out + err).strip()[-300:] or f"exit {code}")
    functional_ok = all(r[1] == r[2] for r in rep.rows)
    tsan, err = build(rep, ["-fsanitize=thread"], "build_tsan") if functional_ok else (None, "")
    if not functional_ok:
        rep.skip("ThreadSanitizer", 2, "chỉ chấm khi các test chức năng đã đúng")
    elif tsan is None:
        rep.skip("ThreadSanitizer", 2, "compiler không hỗ trợ -fsanitize=thread")
    else:
        bad = []
        for arg in ("bbuf_close", "rw_pref", "barrier", "bbuf"):
            code, out, err = run([tsan, arg], timeout=120, env=dict(os.environ, TSAN_OPTIONS="halt_on_error=1 exitcode=66"))
            if code == 66 or "WARNING: ThreadSanitizer" in err:
                bad.append(arg)
        rep.add("ThreadSanitizer không báo data race", not bad, 2, "race trong: " + ", ".join(bad))
    return rep.total()
