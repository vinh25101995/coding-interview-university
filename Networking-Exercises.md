# Bài tập thực hành — Networking

Bài tập đi kèm [`Networking.md`](Networking.md). Quy ước chung (🎯 📝 ✅ 💡 🧠 🚀, độ khó ⭐) xem [`Labs-OrderLab.md`](Labs-OrderLab.md#-quy-ước-chung-cho-mọi-bài).

- **Phần A** — mini project theo chương: 🔬 **bắt gói tin & đo** (thấy tận mắt handshake, TIME_WAIT, DNS cache…), 🛠 **tự viết** server/client ở tầng socket, ✍️ **bài tính** (subnet).
- **Phần B** — mốc M10–M11 của [`order-lab`](Labs-OrderLab.md).

**Môi trường chung:** Linux (WSL2 / VM / container `nicolaka/netshoot` — có sẵn `tcpdump`, `ss`, `dig`, `curl`, `iperf3`, `tc`, `iptables`, `mtr`, `openssl`). Wireshark trên máy host để mở file `.pcap`.

```bash
docker run -it --rm --cap-add NET_ADMIN --name lab nicolaka/netshoot
# Bắt gói tin ra file để mở bằng Wireshark:
tcpdump -i any -w /tmp/cap.pcap 'port 8080'
```

### Bảng tiến độ

| # | Bài | Chương | Loại | Độ khó | Xong |
|---|---|---|---|---|---|
| A1 | Đi xuyên 4 tầng với một request | §1 | 🔬 | ⭐ | ☐ |
| A2 | 12 bài subnet + tool tính CIDR | §2.1 | ✍️🛠 | ⭐ | ☐ |
| A3 | NAT & routing bằng network namespace | §2.2–2.3 | 🔬 | ⭐⭐ | ☐ |
| A4 | Handshake, close, TIME_WAIT, CLOSE_WAIT | §3.2–3.3 | 🔬 | ⭐⭐ | ☐ |
| A5 | Mất gói, độ trễ, Nagle, backlog | §3.4–3.6 | 🔬 | ⭐⭐ | ☐ |
| A6 | UDP reliable mini-protocol | §4 | 🛠 | ⭐⭐ | ☐ |
| A7 | DNS: `dig +trace` và bẫy cache của JVM | §5 | 🔬 | ⭐⭐ | ☐ |
| A8 | Tự viết HTTP/1.1 server bằng socket | §6.1–6.3 | 🛠 | ⭐⭐⭐ | ☐ |
| A9 | HTTP caching & CORS | §6.4–6.5 | 🔬 | ⭐ | ☐ |
| A10 | Tự làm CA, mTLS, lỗi PKIX | §7 | 🔬 | ⭐⭐ | ☐ |
| A11 | C10K: thread-per-connection vs NIO vs virtual thread | §8 | 🛠🔬 | ⭐⭐⭐ | ☐ |
| A12 | L4 vs L7 load balancer | §9 | 🔬 | ⭐ | ☐ |
| A13 | WebSocket chat, SSE, gRPC deadline | §10 | 🛠 | ⭐⭐ | ☐ |
| A14 | Bốn loại timeout & stale keep-alive trong Java | §13 | 🔬 | ⭐⭐ | ☐ |
| A15 | 8 sự cố bí ẩn (troubleshooting drill) | §14 | 🔬 | ⭐⭐ | ☐ |
| M10–M11 | Mốc `order-lab` | §6–9, 13–14 | | | ☐ |

---

# Phần A — Bài tập theo chương

## A1 — Đi xuyên 4 tầng với một request ⭐

🎯 §1. Thấy encapsulation bằng mắt.

📝 **Đề bài:** `tcpdump -w` trong khi chạy `curl http://example.com`. Mở Wireshark, với **một** gói chứa `GET /`:

- Ghi lại: MAC nguồn/đích (của ai? vì sao MAC đích không phải của example.com?), IP nguồn/đích, TTL, port nguồn/đích, seq/ack, độ dài từng header.
- Đếm tổng số gói từ lúc DNS đến lúc đóng kết nối, gom theo tầng.

✅ **Tiêu chí đạt:** bảng 4 tầng × trường quan trọng; vẽ lại khung gói tin với kích thước byte từng header (Ethernet 14, IP 20, TCP 20–60…).

🧠 Router thay đổi trường nào khi chuyển gói? Trường nào không bao giờ đổi trên đường đi (khi không có NAT)?

---

## A2 — 12 bài subnet + tool tính CIDR ✍️🛠 ⭐

🎯 §2.1. Làm tay trước, viết tool sau.

📝 **Đề bài (không dùng máy tính):**

1. `10.0.0.0/16` có bao nhiêu địa chỉ? Bao nhiêu host dùng được?
2. `192.168.10.77/26`: network, broadcast, dải host?
3. `172.16.5.130/25` và `172.16.5.120/25` cùng subnet không?
4. Chia `10.20.0.0/16` thành 4 subnet bằng nhau — liệt kê.
5. Prefix nhỏ nhất chứa được 500 host?
6. AWS dành riêng bao nhiêu IP trong mỗi subnet? `/28` còn dùng được bao nhiêu?
7. Gộp (summarize) `10.1.0.0/24` … `10.1.3.0/24`.
8. `100.64.0.0/10` là dải gì? Vì sao không nên dùng cho VPC nếu đã có CGNAT?
9. VPC `10.0.0.0/16`: thiết kế 3 tầng (public / app / db) × 3 AZ, mỗi app subnet ≥ 4000 IP (cho pod K8s), chừa chỗ mở rộng.
10. Pod CIDR mặc định của kind/K8s và Docker bridge có thể đụng VPN công ty không? Kiểm tra trên máy bạn.
11. IPv6 `/64` có bao nhiêu địa chỉ? (dạng 2^n)
12. `0.0.0.0/0` và `::/0` nghĩa là gì trong bảng route?

Sau đó viết `cidr` CLI (Java/Python): nhập CIDR → network, broadcast, range, số host; `cidr split 10.20.0.0/16 4`; `cidr contains A B`.

✅ **Tiêu chí đạt:** đối chiếu đáp án ≥ 10/12; tool có unit test với chính 12 bài trên.

<details>
<summary>💡 Đáp án</summary>

1. 65 536; 65 534. 2. Network .64, broadcast .127, host .65–.126. 3. Không (.128–.255 vs .0–.127). 4. 10.20.0.0/18, .64.0/18, .128.0/18, .192.0/18. 5. /23 (510 host). 6. 5 IP; /28 → 11. 7. 10.1.0.0/22. 8. Shared Address Space cho CGNAT (RFC 6598) — dễ trùng với mạng nhà mạng/VPN. 9. Ví dụ: app /20 mỗi AZ (4091 IP sau khi trừ 5), public /24, db /24 — còn dư hơn nửa VPC. 11. 2⁶⁴. 12. Route mặc định (mọi đích).
</details>

---

## A3 — NAT & routing bằng network namespace ⭐⭐

🎯 §2.2–2.3. Tự dựng "mạng nhà" gồm client – router – server trên 1 máy.

📝 **Đề bài:** dùng `ip netns` tạo 3 namespace `client`, `router`, `server`, nối bằng `veth`. Client ở `192.168.1.0/24`, server ở `203.0.113.0/24`. Router bật `net.ipv4.ip_forward=1` và `iptables -t nat -A POSTROUTING -o <if> -j MASQUERADE`.

✅ **Tiêu chí đạt:**

- `curl` từ client tới server thành công; `tcpdump` trên server thấy IP nguồn là IP của router (không phải 192.168.1.x).
- `conntrack -L` trong router thấy bảng NAT.
- Tắt MASQUERADE → giải thích vì sao gói đi được mà không về được.
- Đặt MTU 1400 ở một đoạn, `ping -M do -s 1472` → quan sát ICMP "Fragmentation needed".

🧠 Đây chính là cách Docker bridge và NAT Gateway trên cloud hoạt động — chỉ ra thành phần tương ứng.

---

## A4 — Handshake, close, TIME_WAIT, CLOSE_WAIT ⭐⭐

🎯 §3.2–3.3.

📝 **Đề bài:**

1. Bắt gói `curl` một server: chỉ ra SYN, SYN-ACK, ACK, FIN, ACK, và ai là bên đóng trước.
2. Viết client Java mở-đóng 20.000 kết nối ngắn liên tiếp tới 1 server → `ss -tan state time-wait | wc -l`. Ai giữ TIME_WAIT: client hay server? Đổi để server đóng trước → giữ ở đâu?
3. Viết server **quên `close()`** socket sau khi client đóng → `ss -tan state close-wait` tăng dần → cuối cùng `Too many open files`. Sửa bằng try-with-resources.
4. Gửi tới port không có ai nghe → thấy gói `RST`. Gửi tới IP bị firewall `DROP` → thấy SYN retransmit (đếm số lần, khoảng cách) → client báo lỗi sau bao lâu?

✅ **Tiêu chí đạt:** file pcap + ảnh chụp cho từng bước; giải thích được vì sao CLOSE_WAIT **luôn** là bug ứng dụng còn TIME_WAIT thì thường không.

🧠 `connection refused` vs `connect timed out` cho bạn biết gì về đầu bên kia?

---

## A5 — Mất gói, độ trễ, Nagle, backlog ⭐⭐

🎯 §3.4–3.6. Dùng `tc netem` để mô phỏng mạng xấu.

📝 **Đề bài:**

1. `iperf3` giữa 2 container. Thêm lần lượt `tc qdisc add dev eth0 root netem delay 50ms`, `loss 1%`, `loss 5%` → bảng throughput. Giải thích bằng congestion control (thử `cubic` vs `bbr` nếu kernel có).
2. Nagle + delayed ACK: client gửi request thành 2 lần `write()` nhỏ (header rồi body). Đo latency có/không `TCP_NODELAY` (Java `socket.setTcpNoDelay(true)`) — thấy độ trễ ~40ms kinh điển.
3. Backlog: server `ServerSocket(port, backlog=5)` nhưng không bao giờ `accept()`; client mở 50 kết nối → quan sát `ss -lnt` (Recv-Q/Send-Q), và client nào bị treo.
4. Keepalive: tắt mạng 1 phía (`iptables DROP`) khi kết nối idle → bao lâu bên kia phát hiện, có/không `SO_KEEPALIVE`?

✅ **Tiêu chí đạt:** 4 bảng số đo + 1 câu giải thích mỗi bảng.

---

## A6 — UDP reliable mini-protocol ⭐⭐

🎯 §4. Hiểu vì sao TCP/QUIC phải làm những gì chúng làm.

📝 **Đề bài:** truyền file 10MB qua UDP với `tc netem loss 5% reorder 10% duplicate 1%`. Tự cài: sequence number, ACK, retransmit theo timeout, cửa sổ trượt (stop-and-wait trước, sau đó window 64), checksum.

✅ **Tiêu chí đạt:** file nhận có SHA-256 trùng file gốc; bảng thời gian stop-and-wait vs window 64; giải thích head-of-line blocking và vì sao QUIC chạy nhiều stream trên UDP.

---

## A7 — DNS: `dig +trace` và bẫy cache của JVM ⭐⭐

🎯 §5.

📝 **Đề bài:**

1. `dig +trace www.google.com`: chỉ ra root → TLD → authoritative. `dig` các bản ghi A, AAAA, CNAME, MX, TXT, NS của một domain thật; đọc TTL giảm dần qua các lần hỏi resolver.
2. **Bẫy JVM:** compose gồm `coredns` (file zone tự sửa được), `server-v1`, `server-v2`, và một app Java gọi `http://api.lab` mỗi giây. Đổi bản ghi A từ v1 sang v2 (TTL 5s). App có chuyển sang v2 không, sau bao lâu? Thử với `-Dsun.net.inetaddr.ttl=…` / `networkaddress.cache.ttl` trong `java.security` và với connection pool giữ kết nối cũ.
3. Cấu hình `ndots:5` trong K8s: dùng `tcpdump port 53` khi pod resolve `google.com` → đếm số truy vấn bị "thử" thêm hậu tố.

✅ **Tiêu chí đạt:** bảng thời gian chuyển sang v2 với 3 cấu hình; giải thích vì sao đổi DNS **chưa đủ** khi có connection pool (kết nối cũ vẫn tới IP cũ).

🧠 Vì sao blue/green bằng DNS thường chậm và khó đoán hơn bằng load balancer?

---

## A8 — Tự viết HTTP/1.1 server bằng socket ⭐⭐⭐

🎯 §6.1–6.3. HTTP chỉ là text trên TCP.

📝 **Đề bài:** chỉ dùng `ServerSocket` (không framework):

- Parse request line, header, body theo `Content-Length`; hỗ trợ `Transfer-Encoding: chunked` khi trả response.
- Keep-alive: nhiều request trên 1 kết nối; đóng khi `Connection: close` hoặc idle 5s.
- Trả `400` khi header sai, `413` khi body > 1MB, `408` khi client gửi chậm (chống Slowloris cơ bản).
- Phục vụ file tĩnh, chặn path traversal (`/../`).

✅ **Tiêu chí đạt:** `curl -v`, `curl --http1.1 -H 'Connection: keep-alive'` gọi 2 URL trên 1 kết nối (thấy "Re-using existing connection"); `ab -k -n 10000 -c 50` không lỗi; test tự động cho 400/413/408 và traversal.

🚀 So sánh với HTTP/2: chạy `nghttp -nv https://…` xem frame, stream id, HPACK.

---

## A9 — HTTP caching & CORS ⭐

🎯 §6.4–6.5.

📝 **Đề bài:**

1. Spring Boot endpoint trả `ETag` (`ShallowEtagHeaderFilter`) và `Cache-Control: max-age=60`. Dùng `curl -H 'If-None-Match: …'` → `304`. Đặt nginx cache phía trước, chứng minh request thứ 2 không tới app.
2. Trang HTML ở `http://localhost:3000` gọi `fetch` tới API `:8080` với header `Authorization` → quan sát preflight `OPTIONS` trong DevTools. Cấu hình CORS đúng (origin cụ thể, không `*` khi có credentials). Thử cookie `SameSite=Lax` vs `None; Secure`.

✅ **Tiêu chí đạt:** ảnh DevTools cho preflight thành công/thất bại; giải thích được: CORS bảo vệ **ai** (trình duyệt người dùng), không bảo vệ server khỏi `curl`.

---

## A10 — Tự làm CA, mTLS, lỗi PKIX ⭐⭐

🎯 §7.

📝 **Đề bài:**

1. `openssl` tạo Root CA → Intermediate CA → cert server cho `api.lab` (có SAN). Cấu hình Spring Boot dùng cert (SSL bundle `spring.ssl.bundle.pem`).
2. `openssl s_client -connect api.lab:8443 -showcerts` → đọc chuỗi; thử thiếu intermediate → client nào lỗi, client nào không?
3. Client Java gọi server → `PKIXPathBuilderFailedException`. Sửa **đúng** bằng truststore chứa Root CA — **không** dùng TrustAll. Đổi SAN sai → lỗi hostname verification.
4. Bật mTLS: server yêu cầu cert client; client không có cert → handshake fail.
5. Bắt gói TLS 1.2 vs 1.3: đếm round-trip trước khi gửi được dữ liệu.

✅ **Tiêu chí đạt:** script `make-certs.sh` chạy lại từ đầu được; test Java cho 4 trường hợp: OK, thiếu CA, sai hostname, thiếu client cert — mỗi cái ra đúng exception.

🧠 Vì sao TrustAll trong code "tạm thời" là lỗ hổng nghiêm trọng (MITM)?

---

## A11 — C10K: thread-per-connection vs NIO vs virtual thread ⭐⭐⭐

🎯 §8.2–8.3.

📝 **Đề bài:** viết echo server có delay 100ms mỗi message theo 3 cách: (a) `ServerSocket` + 1 platform thread/kết nối, (b) NIO `Selector` 1 thread, (c) `ServerSocket` + virtual thread (Java 21). Client mở 1k → 10k → 20k kết nối đồng thời.

✅ **Tiêu chí đạt:**

- Bảng: số kết nối tối đa, RSS bộ nhớ, throughput, p99 cho 3 cách.
- Gặp và sửa các giới hạn hệ thống: `ulimit -n`, `net.ipv4.ip_local_port_range` (phía client), `somaxconn`. Ghi lại lỗi nào gặp trước.

🧠 Virtual thread giải quyết được vấn đề gì của (a), và **không** giải quyết vấn đề gì (gợi ý: pinning, giới hạn fd, DB pool)?

---

## A12 — L4 vs L7 load balancer ⭐

🎯 §9.

📝 **Đề bài:** HAProxy (hoặc nginx `stream` + `http`) trước 3 backend. So sánh chế độ L4 (TCP) và L7 (HTTP): routing theo path, header `X-Forwarded-For`, health check HTTP, sticky cookie. Kill 1 backend khi k6 đang chạy → bao lâu LB ngừng gửi tới nó?

✅ **Tiêu chí đạt:** bảng tính năng L4/L7 tự kiểm chứng; số request lỗi khi kill backend với health check interval 1s vs 10s; với kết nối HTTP/2 hoặc gRPC dài hạn, chứng minh L4 LB phân tải **không đều**.

---

## A13 — WebSocket chat, SSE, gRPC deadline ⭐⭐

🎯 §10.

📝 **Đề bài:**

1. Chat room bằng WebSocket (Spring `WebSocketHandler`), chạy 2 instance sau nginx — tin nhắn giữa 2 user ở 2 instance khác nhau phải tới được (Redis pub/sub). Heartbeat ping/pong, client tự kết nối lại.
2. SSE stream giá sản phẩm; client ngắt rồi nối lại với `Last-Event-ID` → không mất sự kiện.
3. gRPC service `GetQuote` server cố tình chậm 3s; client đặt deadline 1s → `DEADLINE_EXCEEDED`; chứng minh deadline **lan truyền** sang service thứ 3.

✅ **Tiêu chí đạt:** test tích hợp cho cả 3; nginx config có `proxy_http_version 1.1`, `Upgrade`, `proxy_read_timeout` phù hợp — giải thích vì sao thiếu thì WebSocket rớt sau 60s.

---

## A14 — Bốn loại timeout & stale keep-alive trong Java ⭐⭐

🎯 §13.1–13.4.

📝 **Đề bài:** WireMock làm server lỗi theo từng kiểu; client dùng `RestClient` + Apache HttpClient 5 (hoặc JDK `HttpClient`).

| Kịch bản | Cách tạo | Exception mong đợi |
| :--- | :--- | :--- |
| Không ai nghe port | port đóng | `ConnectException: Connection refused` |
| Host bị DROP | `iptables -j DROP` / IP không route được | connect timeout |
| Server nhận nhưng trả chậm | `fixedDelayMilliseconds` | read (socket) timeout |
| Pool cạn | 50 request đồng thời, pool max 10 | connection request timeout |
| Server đóng giữa chừng | `fault: CONNECTION_RESET_BY_PEER` | `SocketException: Connection reset` |
| Stale keep-alive | Server idle timeout 5s, client giữ kết nối 30s, gửi sau 10s | `NoHttpResponseException` |

Sau đó sửa stale keep-alive: `evictIdleConnections` < idle timeout của server, `validateAfterInactivity`, retry **chỉ** cho request idempotent.

✅ **Tiêu chí đạt:** 6 test, mỗi test assert đúng loại exception và thời gian thất bại ≈ timeout đã đặt (±20%); bảng "lỗi → nguyên nhân → cách sửa" của riêng bạn.

---

## A15 — 8 sự cố bí ẩn (troubleshooting drill) ⭐⭐

🎯 §14. Luyện quy trình chẩn đoán §14.2 dưới áp lực thời gian.

📝 **Đề bài:** viết `break.sh N` (hoặc nhờ bạn bè chạy để bạn không biết trước) gây 1 trong 8 lỗi trên compose `client → nginx → app → postgres`:

1. DNS trả sai IP cho `app`. 2. `iptables DROP` cổng 5432. 3. `tc netem delay 2000ms` trên app. 4. `tc netem loss 30%`. 5. nginx `proxy_read_timeout 1s`. 6. App hết file descriptor (`ulimit -n 64`). 7. MTU 1200 trên một đoạn (request nhỏ OK, response lớn treo). 8. Cert TLS của nginx hết hạn.

Với mỗi lỗi: bấm giờ, dùng **chỉ** công cụ (`curl -v`, `dig`, `ss`, `tcpdump`, `mtr`, log) để tìm ra nguyên nhân.

✅ **Tiêu chí đạt:** bảng 8 dòng: triệu chứng quan sát được → lệnh đã dùng → nguyên nhân → thời gian tìm ra. Lần 2 (sau 1 tuần, thứ tự ngẫu nhiên) mỗi sự cố < 10 phút.

---

# Phần B — Mốc `order-lab`

## M10 — Nginx reverse proxy, TLS, HTTP client đúng chuẩn ⭐⭐

🎯 §6, §7, §9, §13. Tiếp từ M8.

📝 **Đề bài:**

- nginx trước 3 instance `order-service`: TLS (cert từ A10 hoặc `mkcert`), HTTP/2, redirect 80 → 443, HSTS, `X-Forwarded-For`/`X-Forwarded-Proto` + `server.forward-headers-strategy=framework`.
- Upstream keepalive (`keepalive 32`, `proxy_http_version 1.1`, `proxy_set_header Connection ""`); health check thụ động (`max_fails`, `fail_timeout`).
- Client gọi `payment-mock`: đủ 4 loại timeout, pool có giới hạn, evict idle < keep-alive server (A14), metric pool lên Prometheus.

✅ **Tiêu chí đạt:** `curl -v https://order.lab` thấy HTTP/2 + chuỗi cert hợp lệ (không `-k`); log app ghi IP thật của client; kill 1 instance → ≤ 1% lỗi; test tích hợp stale keep-alive **không** còn `NoHttpResponseException`; bảng so sánh p99 có/không upstream keepalive.

## M11 — Game "phá mạng" trên `order-lab` ⭐⭐

🎯 §14. Áp dụng A15 cho hệ thống của mình.

📝 **Đề bài:** mở rộng `break.sh` cho `order-lab` (nginx, app ×3, Postgres, Redis, Kafka, payment-mock) với ít nhất 10 lỗi mạng, trong đó có: Redis chậm 500ms, Kafka broker không resolve được, payment-mock reset kết nối, DNS đổi IP Postgres (failover giả).

✅ **Tiêu chí đạt:** với mỗi lỗi: (1) dashboard M9 có **báo** không (nếu không → thêm metric/alert), (2) runbook ngắn trong `docs/runbook.md` ("triệu chứng → kiểm tra → khắc phục"). Ít nhất 8/10 lỗi được phát hiện bởi alert, không phải bởi bạn tự nhìn.
