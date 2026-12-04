"""A11 — HTTP server: file, thư mục, thread pool, proxy (C)"""
import http.server
import os
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
STUDENT = os.path.join(HERE, "student")
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from cbuild import make  # noqa: E402
from core import Report  # noqa: E402


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def raw_get(port, path, timeout=5, raw=None):
    """Gửi request thô, trả (status, headers dict, body bytes)."""
    s = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    s.sendall(raw if raw is not None else f"GET {path} HTTP/1.0\r\nHost: localhost\r\n\r\n".encode())
    data = b""
    while True:
        try:
            chunk = s.recv(65536)
        except socket.timeout:
            break
        if not chunk:
            break
        data += chunk
    s.close()
    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.decode(errors="replace").split("\r\n")
    try:
        status = int(lines[0].split()[1])
    except (IndexError, ValueError):
        status = None
    headers = {}
    for l in lines[1:]:
        if ":" in l:
            k, v = l.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return status, headers, body


def start(args, port):
    p = subprocess.Popen([os.path.join(STUDENT, "httpserver")] + args + ["--port", str(port)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            return p
        except OSError:
            if p.poll() is not None:
                return p
            time.sleep(0.1)
    return p


def site():
    d = tempfile.mkdtemp(prefix="www")
    with open(os.path.join(d, "hello.txt"), "w") as f:
        f.write("xin chào từ httpserver\n")
    with open(os.path.join(d, "index.html"), "w") as f:
        f.write("<h1>trang chu</h1>\n")
    with open(os.path.join(d, "pic.png"), "wb") as f:
        f.write(bytes(range(256)) * 40)
    with open(os.path.join(d, "big.bin"), "wb") as f:
        f.write(os.urandom(1 << 20))
    with open(os.path.join(d, "huge.bin"), "wb") as f:
        f.write(b"x" * (16 << 20))
    os.makedirs(os.path.join(d, "docs"))
    for n in ("a.txt", "b.css"):
        with open(os.path.join(d, "docs", n), "w") as f:
            f.write(n)
    with open(os.path.join(os.path.dirname(d), "secret-outside.txt"), "w") as f:
        f.write("KHONG DUOC DOC")
    return d


def grade():
    rep = Report("OS A11 — httpserver")
    if not make(STUDENT, rep):
        return rep.total()
    www = site()
    port = free_port()
    srv = start(["--files", www, "--num-threads", "4"], port)
    try:
        if srv.poll() is not None:
            rep.add("server khởi động", False, 1, f"server thoát ngay (exit {srv.returncode})")
            return rep.total()
        st, h, b = raw_get(port, "/hello.txt")
        exp = "xin chào từ httpserver\n".encode()
        rep.add("GET file text: 200, Content-Type, Content-Length, nội dung", st == 200 and h.get("content-type", "").startswith("text/plain")
                and h.get("content-length") == str(len(exp)) and b == exp, 2, f"status {st}, headers {h}, body {b[:60]!r}")
        st, h, b = raw_get(port, "/pic.png")
        rep.add("GET file nhị phân (png) đúng từng byte", st == 200 and h.get("content-type") == "image/png" and b == bytes(range(256)) * 40, 1, f"status {st}, {len(b)} byte")
        st, h, b = raw_get(port, "/")
        rep.add("thư mục có index.html → trả index.html", st == 200 and b == b"<h1>trang chu</h1>\n", 1, f"status {st}, body {b[:60]!r}")
        st, h, b = raw_get(port, "/docs/")
        rep.add("thư mục không có index → trang liệt kê có link", st == 200 and b'href="a.txt"' in b and b'href="b.css"' in b, 1, f"status {st}, body {b[:200]!r}")
        st, _, _ = raw_get(port, "/khong-co.txt")
        rep.add("404 khi không có file", st == 404, 1, f"status {st}")
        st, _, b = raw_get(port, "/../secret-outside.txt")
        st2, _, b2 = raw_get(port, "/docs/../../secret-outside.txt")
        rep.add("chặn path traversal (..)", st in (400, 403, 404) and st2 in (400, 403, 404) and b"KHONG DUOC" not in b + b2, 2, f"status {st}/{st2}")
        with open(os.path.join(www, "big.bin"), "rb") as f:
            big = f.read()
        with ThreadPoolExecutor(40) as ex:
            res = list(ex.map(lambda _: raw_get(port, "/big.bin", timeout=20), range(40)))
        rep.add("40 client đồng thời tải file 1MB đều đúng", all(r[0] == 200 and r[2] == big for r in res), 2,
                f"{sum(r[2] == big for r in res)}/40 đúng")
        idle = [socket.create_connection(("127.0.0.1", port)) for _ in range(3)]
        t = time.time()
        st, _, _ = raw_get(port, "/hello.txt", timeout=5)
        dt = time.time() - t
        rep.add("3 client treo không chặn client khác (pool 4 thread)", st == 200 and dt < 2, 2, f"status {st}, {dt:.1f}s")
        for s in idle:
            s.close()
        raw_get(port, "", raw=b"\x00\x01rac rac\r\n\r\n")
        import struct
        for _ in range(3):
            c = socket.create_connection(("127.0.0.1", port))
            c.sendall(b"GET /huge.bin HTTP/1.0\r\n\r\n")
            c.recv(1000)                              # server đang gửi dở
            c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            c.close()                                 # RST: lần write tiếp theo của server gặp EPIPE/SIGPIPE
        time.sleep(0.3)
        st, _, _ = raw_get(port, "/hello.txt")
        rep.add("request rác / client đóng sớm không làm sập server", srv.poll() is None and st == 200, 1, f"server {'đã chết' if srv.poll() is not None else 'sống'}, status {st}")
        try:
            before = len(os.listdir(f"/proc/{srv.pid}/fd"))
            for _ in range(300):
                raw_get(port, "/hello.txt")
            time.sleep(0.3)
            after = len(os.listdir(f"/proc/{srv.pid}/fd"))
            rep.add("không rò fd sau 300 request", after <= before + 2, 1, f"fd: {before} → {after}")
        except OSError:
            rep.skip("không rò fd", 1, "không đọc được /proc (không phải Linux?)")
    finally:
        srv.kill()
        srv.wait()
    # proxy
    up_port, px_port = free_port(), free_port()

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=www, **kw)

        def log_message(self, *a):
            pass
    socketserver.TCPServer.allow_reuse_address = True
    up = socketserver.ThreadingTCPServer(("127.0.0.1", up_port), H)
    threading.Thread(target=up.serve_forever, daemon=True).start()
    px = start(["--proxy", f"127.0.0.1:{up_port}", "--num-threads", "4"], px_port)
    try:
        st, _, b = raw_get(px_port, "/hello.txt", timeout=10)
        st2, _, b2 = raw_get(px_port, "/big.bin", timeout=20)
        rep.add("proxy: chuyển tiếp request/response hai chiều", st == 200 and b == "xin chào từ httpserver\n".encode() and b2 == big, 2, f"status {st}/{st2}")
    finally:
        px.kill()
        px.wait()
        up.shutdown()
    return rep.total()
