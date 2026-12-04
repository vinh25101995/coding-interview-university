"""Biên dịch và chạy test Java của toydb (chỉ cần JDK 17+, không cần Maven/Gradle)."""
import glob
import os
import shutil

from core import Report, need, run

TOYDB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database", "toydb")


def build(pkg):
    """Biên dịch minitest + toydb.<pkg> (main + test). Trả (classpath, lỗi)."""
    out = os.path.join(TOYDB, "build", pkg)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    src = glob.glob(os.path.join(TOYDB, "src", "test", "java", "minitest", "*.java"))
    src += glob.glob(os.path.join(TOYDB, "src", "main", "java", "toydb", pkg, "*.java"))
    src += glob.glob(os.path.join(TOYDB, "src", "test", "java", "toydb", pkg, "*.java"))
    code, so, se = run(["javac", "-encoding", "UTF-8", "-nowarn", "-d", out] + src, timeout=180)
    if code != 0:
        return None, (so + se).strip()
    return out, ""


def run_tests(rep, cp, classes, jvm_args=None, timeout=300):
    cmd = ["java", "-Dstdout.encoding=UTF-8", "-Dfile.encoding=UTF-8"] + (jvm_args or ["-Xmx512m"]) + ["-cp", cp, "minitest.Runner"] + classes
    code, so, se = run(cmd, timeout=timeout)
    seen = 0
    for line in so.splitlines():
        if line.startswith("RESULT\t"):
            _, name, pts, status, msg = (line.split("\t") + [""])[:5]
            rep.add(name, status == "PASS", int(pts), msg)
            seen += 1
    if code is None:
        rep.add("(toàn bộ lượt chạy)", False, 0, "quá thời gian khi chạy test")
    elif seen == 0:
        rep.add("(chạy test)", False, 1, (se or so).strip()[-800:])


def grade_java(title, pkg, classes, extra=None):
    rep = Report(title)
    if not need("javac", "Cài JDK 17 trở lên (vd. Temurin 21)."):
        rep.skip("biên dịch", 1, "thiếu javac")
        return rep.total()
    cp, err = build(pkg)
    if cp is None:
        lines = [l for l in err.splitlines() if "error" in l.lower()][:8]
        rep.add("biên dịch toydb." + pkg, False, 1, "\n".join(lines) or err[-800:])
        return rep.total()
    run_tests(rep, cp, classes)
    if extra:
        extra(rep, cp)
    return rep.total()
