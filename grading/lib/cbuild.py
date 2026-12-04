"""Tiện ích cho các bài C: build bằng make trong thư mục student/ của bài."""
import os
import shutil

from core import need, run


def make(student_dir, rep, target=None, points=1):
    """Chạy make; trả True nếu thành công. Ghi một dòng kết quả 'biên dịch'."""
    if not (need("make", "Cài build-essential (Linux/WSL).") and need("gcc", "Cài gcc (Linux/WSL).")):
        rep.skip("biên dịch", points, "thiếu make/gcc")
        return False
    if not os.path.exists(os.path.join(student_dir, "Makefile")):
        rep.add("biên dịch", False, points, f"không có Makefile trong {student_dir}")
        return False
    run(["make", "-C", student_dir, "clean"], timeout=60)
    code, out, err = run(["make", "-C", student_dir] + ([target] if target else []), timeout=300)
    ok = code == 0
    rep.add("biên dịch (make, -Wall -Werror)", ok, points, "" if ok else (err or out).strip()[-1200:])
    return ok


def have(tool):
    return shutil.which(tool) is not None
