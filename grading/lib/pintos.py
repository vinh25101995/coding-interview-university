"""Chấm project Pintos bằng bộ test có sẵn của Pintos (make check), gom điểm theo nhóm test.

Đặt đường dẫn tới thư mục pintos/src vào file grading/os/pintos_path.txt (hoặc biến PINTOS_SRC).
Grader đọc các file build/tests/**/*.result. Thêm tham số --run (PINTOS_RUN=1) để grader tự chạy make check (lâu).
"""
import fnmatch
import glob
import os

from core import ROOT, Report, run


def pintos_src():
    env = os.environ.get("PINTOS_SRC")
    if env:
        return env
    p = os.path.join(ROOT, "os", "pintos_path.txt")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    return os.path.expanduser(line)
    return None


def results(build_dir):
    out = {}
    for path in glob.glob(os.path.join(build_dir, "tests", "**", "*.result"), recursive=True):
        name = os.path.splitext(os.path.basename(path))[0]
        with open(path, errors="replace") as f:
            first = f.readline().strip()
        out[name] = first.startswith("PASS")
    return out


def grade_pintos(title, project, groups):
    """groups: list (tên nhóm, [mẫu tên test kiểu glob], điểm)."""
    rep = Report(title)
    src = pintos_src()
    total = sum(g[2] for g in groups)
    if not src or not os.path.isdir(os.path.join(src, project)):
        rep.skip("toàn bộ", total, "chưa cấu hình đường dẫn pintos/src trong grading/os/pintos_path.txt")
        return rep.total()
    pdir = os.path.join(src, project)
    if os.environ.get("PINTOS_RUN") == "1":
        print(f"  chạy make check trong {pdir} (có thể mất 10–30 phút)…")
        run(["make", "-C", pdir, "check"], timeout=3 * 3600)
    res = results(os.path.join(pdir, "build"))
    if not res:
        rep.skip("toàn bộ", total, f"chưa có kết quả trong {pdir}/build/tests — chạy 'make check' trước (hoặc PINTOS_RUN=1)")
        return rep.total()
    for name, patterns, pts in groups:
        tests = sorted(t for t in res if any(fnmatch.fnmatch(t, p) for p in patterns))
        if not tests:
            rep.skip(name, pts, "không tìm thấy test nào khớp (phiên bản Pintos khác?)")
            continue
        passed = [t for t in tests if res[t]]
        failed = [t for t in tests if not res[t]]
        rep.partial(f"{name} ({len(passed)}/{len(tests)} test)", round(pts * len(passed) / len(tests), 2), pts,
                    "FAIL: " + ", ".join(failed[:12]) + (" …" if len(failed) > 12 else ""))
    return rep.total()
