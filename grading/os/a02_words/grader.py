"""A2 — Word count với intrusive list (C, ./words và ./words_mt)"""
import collections
import os
import random
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = os.path.join(HERE, "student")
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from cbuild import have, make  # noqa: E402
from core import Report, run  # noqa: E402


def expected(texts):
    c = collections.Counter()
    for t in texts:
        c.update(w.lower() for w in re.findall(rb"[A-Za-z]+", t))
    return "".join(f"{n} {w.decode()}\n" for w, n in sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))


def corpus():
    rnd = random.Random(162)
    vocab = ["the", "kernel", "Thread", "lock", "PAGE", "fork", "exec", "wait", "pipe", "inode", "a", "an", "x"]
    vocab += ["".join(rnd.choice("abcdefghij") for _ in range(rnd.randint(1, 7))) for _ in range(400)]
    seps = [" ", "  ", "\n", ", ", ". ", "-", "_", "1", "\t", "'", "Đ", "\xe9", "!?"]

    def text(n):
        return "".join(rnd.choice(vocab) + rnd.choice(seps) for _ in range(n)).encode("utf-8")
    cases = [
        ("1 file đơn giản", [b"Hello, hello WORLD! a-b a\n"]),
        ("không có ký tự kết thúc", [b"tail"]),
        ("dấu câu, số, UTF-8", [("Xin chào, thế giới! C3PO r2d2 can't don't\n").encode("utf-8")]),
        ("nhiều file (kèm một file rỗng)", [text(300), b"", text(500), text(50)]),
        ("đồng hạng sắp theo chữ cái", [b"b a c b a c d"]),
    ]
    return cases, text


def write(tmp, texts):
    paths = []
    for i, t in enumerate(texts):
        p = os.path.join(tmp, f"f{i}.txt")
        with open(p, "wb") as f:
            f.write(t)
        paths.append(p)
    return paths


def grade():
    rep = Report("OS A2 — words (intrusive list)")
    if not make(STUDENT, rep, "words"):
        return rep.total()
    words = os.path.join(STUDENT, "words")
    cases, text = corpus()
    tmp = tempfile.mkdtemp(prefix="words")
    for name, texts in cases:
        paths = write(tmp, texts)
        code, out, err = run([words] + paths, timeout=20)
        rep.add(name, code == 0 and out == expected(texts), 1,
                f"exit {code}; mong đợi:\n{expected(texts)[:300]}\nnhận:\n{out[:300]}{err[:200]}")
    code, out, _ = run([words], input="stdin Stdin works\n", timeout=10)
    rep.add("đọc stdin khi không có tham số", out == "2 stdin\n1 works\n", 1, f"nhận: {out!r}")
    code, _, err = run([words, os.path.join(tmp, "khong-ton-tai.txt")], timeout=10)
    rep.add("file không tồn tại → stderr + exit khác 0", code not in (0, None) and err.strip() != "", 1, f"exit {code}")
    big = [text(200_000), text(200_000)]
    paths = write(tmp, big)
    code, out, err = run([words] + paths, timeout=30)
    rep.add("2 file ~1.2MB trong 30s", code == 0 and out == expected(big), 2, "sai kết quả hoặc quá chậm" if code is not None else "quá 30s")
    base_ok = all(r[1] for r in rep.rows[1:])
    if not base_ok:
        rep.skip("valgrind", 2, "chỉ chấm khi các test chức năng đã đúng")
    elif have("valgrind"):
        code, out, err = run(["valgrind", "--leak-check=full", "--errors-for-leak-kinds=definite", "--error-exitcode=99", "-q", words] + write(tmp, [text(2000)]), timeout=120)
        rep.add("valgrind: không rò bộ nhớ, không truy cập sai", code == 0, 2, err.strip()[-600:])
    else:
        rep.skip("valgrind", 2, "chưa cài valgrind")
    # bản đa luồng (tuỳ chọn)
    code, _, _ = run(["make", "-C", STUDENT, "words_mt"], timeout=120)
    if code != 0:
        rep.skip("words_mt (đa luồng)", 2, "chưa có target words_mt")
    else:
        mt_texts = [text(30_000) for _ in range(8)]
        paths = write(tmp, mt_texts)
        exp = expected(mt_texts)
        ok = True
        for _ in range(5):
            code, out, _ = run([os.path.join(STUDENT, "words_mt")] + paths, timeout=60)
            ok = ok and out == exp
        rep.add("words_mt: 8 file, 5 lần chạy đều đúng", ok, 2, "kết quả sai/không ổn định — thiếu khoá?")
    return rep.total()
