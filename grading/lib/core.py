"""Khung chấm điểm dùng chung. Chỉ dùng thư viện chuẩn của Python ≥ 3.8."""
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # thư mục grading/

_COLOR = sys.stdout.isatty() and os.name != "nt"
def _c(code, s):
    return f"\033[{code}m{s}\033[0m" if _COLOR else s
GREEN, RED, YELLOW, BOLD = (lambda s: _c(32, s)), (lambda s: _c(31, s)), (lambda s: _c(33, s)), (lambda s: _c(1, s))


class Report:
    """Gom kết quả từng test: tên, điểm đạt, điểm tối đa, ghi chú."""

    def __init__(self, title):
        self.title = title
        self.rows = []
        print(BOLD(f"\n=== {title} ==="))

    def add(self, name, ok, points=1, note=""):
        got = points if ok else 0
        self.rows.append((name, got, points, note))
        mark = GREEN("PASS") if ok else RED("FAIL")
        line = f"  [{mark}] {name} ({got}/{points})"
        if note and not ok:
            line += "\n         " + note.replace("\n", "\n         ")
        print(line)
        return ok

    def partial(self, name, got, points, note=""):
        self.rows.append((name, got, points, note))
        mark = GREEN("PASS") if got == points else (YELLOW("PART") if got > 0 else RED("FAIL"))
        line = f"  [{mark}] {name} ({got:g}/{points})"
        if note and got < points:
            line += "\n         " + note.replace("\n", "\n         ")
        print(line)

    def skip(self, name, points, why):
        self.rows.append((name, 0, points, "SKIP: " + why))
        print(f"  [{YELLOW('SKIP')}] {name} (0/{points}) — {why}")

    def total(self):
        got = sum(r[1] for r in self.rows)
        mx = sum(r[2] for r in self.rows)
        pct = 100.0 * got / mx if mx else 0
        print(BOLD(f"  → Tổng: {got:g}/{mx} điểm ({pct:.0f}%)"))
        return got, mx


def run(cmd, cwd=None, timeout=60, input=None, env=None, shell=False):
    """Chạy lệnh, trả (returncode, stdout, stderr). returncode = None nếu quá giờ."""
    try:
        p = subprocess.run(cmd, cwd=cwd, timeout=timeout, input=input, env=env, shell=shell,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        return None, out, "TIMEOUT"
    except FileNotFoundError as e:
        return 127, "", str(e)


def need(tool, hint):
    if shutil.which(tool) is None:
        print(RED(f"Thiếu công cụ '{tool}'. {hint}"))
        return False
    return True


# ---------------------------------------------------------------------------
# Định dạng file trả lời "key = value" (không cần thư viện TOML/YAML)
#   # chú thích
#   fcfs.avg_waiting = 8.75
#   safe_sequence = [T1, T3, T0, T2, T4]
#   verdict = grant
# Giá trị bỏ trống (key = ) được coi là chưa trả lời.
# ---------------------------------------------------------------------------
def load_answers(path):
    ans = {}
    if not os.path.exists(path):
        return ans
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.split("#", 1)[0].strip()
            if not line or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip()
            if v == "":
                continue
            ans[k] = parse_value(v)
    return ans


def parse_value(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [parse_value(x) for x in inner.split(",")] if inner else []
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        pass
    return v


def norm(x):
    """Chuẩn hoá để so sánh: chữ thường, bỏ khoảng trắng thừa."""
    if isinstance(x, str):
        return re.sub(r"\s+", " ", x.strip().lower())
    if isinstance(x, list):
        return [norm(i) for i in x]
    return x


def close(a, b, tol=0.01):
    try:
        return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))
    except (TypeError, ValueError):
        return False


def check_answer(rep, ans, key, expected, points=1, tol=0.01, label=None):
    """So một câu trả lời với đáp án. Số: sai số tương đối tol. Chuỗi/list: so sau chuẩn hoá."""
    label = label or key
    if key not in ans:
        return rep.add(label, False, points, f"chưa trả lời ({key})")
    got = ans[key]
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        ok = close(got, expected, tol)
    elif isinstance(expected, set):
        ok = isinstance(got, list) and set(norm(got)) == set(norm(list(expected)))
    elif callable(expected):
        ok = bool(expected(got))
    else:
        ok = norm(got) == norm(expected)
    return rep.add(label, ok, points, "" if ok else f"bạn trả lời: {got}")


class Timer:
    def __enter__(self):
        self.t = time.time()
        return self

    def __exit__(self, *a):
        self.elapsed = time.time() - self.t
