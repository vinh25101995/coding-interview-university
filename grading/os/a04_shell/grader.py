"""A4 — mysh: shell với PATH, redirect, pipe, signal (C)"""
import os
import select
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = os.path.join(HERE, "student")
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from cbuild import make  # noqa: E402
from core import Report, run  # noqa: E402


def sh(script, cwd, env=None, timeout=20):
    return run([os.path.join(STUDENT, "mysh")], cwd=cwd, input=script, env=env, timeout=timeout)


def bash(script, cwd, env=None):
    return run(["bash", "-c", script], cwd=cwd, env=env, timeout=20)


def pty_sigint_test():
    """Chạy mysh trong pseudo-terminal, Ctrl+C khi đang chạy sleep, rồi kiểm tra shell còn sống."""
    import pty
    pid, fd = pty.fork()
    if pid == 0:
        os.execv(os.path.join(STUDENT, "mysh"), ["mysh"])
    buf = b""

    def read_for(sec):
        nonlocal buf
        end = time.time() + sec
        while time.time() < end:
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                try:
                    buf += os.read(fd, 4096)
                except OSError:
                    break
    try:
        read_for(0.5)
        os.write(fd, b"sleep 30\n")
        read_for(0.7)
        os.write(fd, b"\x03")
        read_for(0.7)
        os.write(fd, b"echo still-alive\n")
        read_for(1.5)
        alive = os.waitpid(pid, os.WNOHANG) == (0, 0)
        ok = alive and buf.count(b"still-alive") >= 2   # 1 lần do terminal echo, 1 lần do lệnh echo
        return ok, buf.decode(errors="replace")[-300:]
    finally:
        try:
            os.write(fd, b"exit\n")
            time.sleep(0.2)
            os.kill(pid, 9)
            os.waitpid(pid, 0)
        except OSError:
            pass


def grade():
    rep = Report("OS A4 — mysh")
    if not make(STUDENT, rep):
        return rep.total()
    tmp = tempfile.mkdtemp(prefix="mysh")
    tmp = os.path.realpath(tmp)
    with open(os.path.join(tmp, "in.txt"), "w") as f:
        f.write("banana\napple\ncherry\napple\n")
    with open(os.path.join(tmp, "big.txt"), "w") as f:
        for i in range(5000):
            f.write(f"line {i % 97} xyz{i % 13}\n")

    def same(name, script, pts=1, cwd=tmp):
        code, out, err = sh(script, cwd)
        _, exp, _ = bash(script, cwd)
        rep.add(name, out == exp, pts, f"script: {script!r}\nmong đợi: {exp[:200]!r}\nnhận: {out[:200]!r} {err[:200]}")

    same("built-in pwd", "pwd\n")
    code, out, _ = sh("cd /\npwd\ncd\npwd\n", tmp)
    rep.add("built-in cd (cả cd không tham số → $HOME)", out == f"/\n{os.path.realpath(os.path.expanduser('~'))}\n", 1, f"nhận: {out!r}")
    same("chạy theo đường dẫn tuyệt đối", "/bin/echo absolute path\n")
    same("tìm lệnh trong PATH", "echo hello world\nls in.txt\n")
    bind = os.path.join(tmp, "bin")
    os.makedirs(bind, exist_ok=True)
    with open(os.path.join(bind, "chaoban"), "w") as f:
        f.write("#!/bin/sh\necho xin-chao-tu-PATH\n")
    os.chmod(os.path.join(bind, "chaoban"), 0o755)
    env = dict(os.environ, PATH=bind + ":" + os.environ.get("PATH", ""))
    code, out, _ = sh("chaoban\n", tmp, env=env)
    rep.add("dùng đúng biến PATH của môi trường", out == "xin-chao-tu-PATH\n", 1, f"nhận: {out!r}")
    code, out, err = sh("lenh-khong-co-that\necho after\n", tmp)
    rep.add("lệnh không tồn tại: báo lỗi stderr, chạy tiếp", out == "after\n" and err.strip() != "", 1, f"out={out!r} err={err!r}")
    same("redirect > và đọc lại", "echo ghi-ra-file > out1.txt\ncat out1.txt\n")
    same("redirect <", "sort < in.txt\n")
    same("redirect >>", "echo a > out2.txt\necho b >> out2.txt\ncat out2.txt\n")
    same("redirect 2>", "ls /khong/ton/tai 2> err.txt\nwc -l err.txt\n")
    same("pipe 2 tầng", "cat in.txt | sort\n")
    same("pipe 3 tầng", "cat in.txt | sort | uniq -c\n", 2)
    same("pipe 6 tầng", "cat big.txt | tr a-z A-Z | grep XYZ1 | sort | uniq -c | wc -l\n", 2)
    same("pipe + redirect", "sort < in.txt | uniq > out3.txt\ncat out3.txt\n")
    same("con không thấy fd rò rỉ (ls /proc/self/fd)", "ls /proc/self/fd\nls /proc/self/fd | cat\ncat in.txt | ls /proc/self/fd | cat\n", 2)
    code, out, _ = sh("echo truoc\nexit\necho sau\n", tmp)
    rep.add("exit dừng shell", out == "truoc\n" and code == 0, 1, f"out={out!r} exit={code}")
    # shell không giữ fd thừa sau nhiều pipeline
    p = subprocess.Popen([os.path.join(STUDENT, "mysh")], cwd=tmp, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        p.stdin.write(b"echo x | cat | cat\n" * 200 + b"sleep 2\n")
        p.stdin.flush()
    except BrokenPipeError:
        pass
    time.sleep(1.2)
    try:
        nfd = len(os.listdir(f"/proc/{p.pid}/fd"))
    except OSError:
        nfd = -1
    try:
        p.stdin.close()
        p.wait(timeout=10)
    except (subprocess.TimeoutExpired, BrokenPipeError):
        p.kill()
    rep.add("shell không rò fd sau 200 pipeline", 0 < nfd <= 4, 2, f"shell đang mở {nfd} fd")
    if sys.platform.startswith("linux"):
        ok, tail = pty_sigint_test()
        rep.add("Ctrl+C giết job tiền cảnh, shell sống (pseudo-terminal)", ok, 3, "output cuối:\n" + tail)
    else:
        rep.skip("Ctrl+C trong terminal", 3, "chỉ chạy trên Linux")
    return rep.total()
