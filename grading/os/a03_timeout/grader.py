"""A3 — mytimeout: fork/exec/wait/signal (C)"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = os.path.join(HERE, "student")
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from cbuild import make  # noqa: E402
from core import Report, run  # noqa: E402


def timed(cmd, limit=15):
    t = time.time()
    code, out, err = run(cmd, timeout=limit)
    return code, out, err, time.time() - t


def exit_time(cmd, limit=15):
    """Đo thời điểm chính mytimeout thoát (không chờ cháu còn giữ pipe)."""
    t = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        code = p.wait(timeout=limit)
    except subprocess.TimeoutExpired:
        p.kill()
        code = None
    return code, time.time() - t


def grade():
    rep = Report("OS A3 — mytimeout")
    if not make(STUDENT, rep):
        return rep.total()
    b = os.path.join(STUDENT, "mytimeout")
    code, out, _, dt = timed([b, "5", "echo", "xin", "chào"])
    rep.add("chạy lệnh theo PATH, giữ stdout", code == 0 and out == "xin chào\n" and dt < 2, 1, f"exit {code}, out {out!r}, {dt:.1f}s")
    code, _, _, _ = timed([b, "5", "sh", "-c", "exit 7"])
    rep.add("trả đúng exit code của lệnh (7)", code == 7, 1, f"exit {code}")
    code, _, _, _ = timed([b, "5", "sh", "-c", "kill -USR1 $$"])
    rep.add("lệnh bị signal giết → 128 + signo", code == 128 + 10, 1, f"exit {code} (mong đợi 138 cho SIGUSR1 trên Linux x86)")
    code, dt = exit_time([b, "1", "sleep", "10"])
    rep.add("hết giờ → SIGTERM → 124, khoảng 1s", code == 124 and 0.9 <= dt < 2.5, 2, f"exit {code}, {dt:.1f}s")
    code, dt = exit_time([b, "1", "sh", "-c", "trap '' TERM; while :; do sleep 0.1; done"])
    rep.add("lệnh bỏ qua SIGTERM → SIGKILL sau 2s → 137", code == 137 and 2.8 <= dt < 4.5, 2, f"exit {code}, {dt:.1f}s")
    code, _, err, _ = timed([b, "5", "lenh-khong-ton-tai-xyz"])
    rep.add("lệnh không tồn tại → 127 + thông báo stderr", code == 127 and err.strip() != "", 1, f"exit {code}")
    code, _, _, dt = timed([b, "3", "sleep", "0.2"])
    rep.add("lệnh xong sớm thì thoát ngay (không chờ đủ N giây)", code == 0 and dt < 1.2, 1, f"{dt:.1f}s")
    t0 = os.times()
    code, _, _ = run([b, "2", "sleep", "10"], timeout=10)
    t1 = os.times()
    cpu = (t1.children_user - t0.children_user) + (t1.children_system - t0.children_system)
    rep.add("không busy-wait (CPU < 0.5s trong 2s chờ)", cpu < 0.5 and code == 124, 1, f"CPU tiêu tốn {cpu:.2f}s, exit {code}")
    return rep.total()
