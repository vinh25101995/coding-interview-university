"""Chấm các bài tính / câu hỏi điền đáp án (file answers.txt dạng key = value)."""
import os

from core import Report, close, load_answers, norm


def as_int(x):
    """Nhận 10, '10', '0x1F', '0b101'."""
    if isinstance(x, int):
        return x
    try:
        return int(str(x).strip(), 0)
    except ValueError:
        return None


def NUM(v, tol=0.01):
    return ("num", v, tol)


def HEX(v):
    return ("int", v)


def SET(*v):
    return ("set", v)


def SEQ(*v):
    return ("seq", v)


def ONE_OF(*v):
    return ("oneof", v)


def CHECK(fn, hint=""):
    return ("fn", fn, hint)


def _ok(spec, got):
    kind = spec[0]
    if kind == "num":
        return close(got, spec[1], spec[2])
    if kind == "int":
        return as_int(got) == spec[1]
    if kind == "set":
        g = got if isinstance(got, list) else [got]
        return set(map(str, norm(g))) == set(map(str, norm(list(spec[1]))))
    if kind == "seq":
        g = got if isinstance(got, list) else [got]
        return list(map(str, norm(g))) == list(map(str, norm(list(spec[1]))))
    if kind == "oneof":
        return norm(str(got)) in [norm(str(x)) for x in spec[1]]
    if kind == "fn":
        try:
            return bool(spec[1](got))
        except Exception:  # noqa: BLE001
            return False
    raise ValueError(kind)


def grade_quiz(title, folder, key):
    """key: list (tên, spec, điểm). spec tạo bằng NUM/HEX/SET/SEQ/ONE_OF/CHECK."""
    rep = Report(title)
    ans = load_answers(os.path.join(folder, "answers.txt"))
    if not ans:
        print("  (chưa điền answers.txt — mở file, điền đáp án sau dấu '=')")
    for name, spec, pts in key:
        if name not in ans:
            rep.add(name, False, pts, "chưa trả lời")
            continue
        ok = _ok(spec, ans[name])
        rep.add(name, ok, pts, "" if ok else f"bạn trả lời: {ans[name]}")
    return rep.total()
