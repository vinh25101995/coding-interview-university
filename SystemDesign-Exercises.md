# Bài tập thực hành — System Design

Bài tập đi kèm [`SystemDesign.md`](SystemDesign.md). Quy ước chung (🎯 📝 ✅ 💡 🧠 🚀, độ khó ⭐) xem [`Labs-OrderLab.md`](Labs-OrderLab.md#-quy-ước-chung-cho-mọi-bài).

- **Phần A** — mini project theo chương. Ba loại: 🛠 **xây** một thành phần (rate limiter, ID generator…), 🔬 **thí nghiệm** gây sự cố rồi đo, ✍️ **thiết kế trên giấy** (design doc + tính toán).
- **Phần B** — mốc M5–M9 của [`order-lab`](Labs-OrderLab.md).

**Môi trường chung:** Docker Compose với `redis:7`, `apache/kafka:3.7.0`, `rabbitmq:3-management`, `nginx`, `wiremock/wiremock`, `prom/prometheus`, `grafana/grafana`; load test bằng [k6](https://k6.io). Mỗi thí nghiệm 🔬 phải có **số đo trước/sau** (throughput, p50/p99, error rate).

### Bảng tiến độ

| # | Bài | Chương | Loại | Độ khó | Xong |
|---|---|---|---|---|---|
| A1 | Stateful → stateless sau load balancer | §1.2–1.3 | 🔬 | ⭐ | ☐ |
| A2 | Mô phỏng thuật toán load balancing | §1.3 | 🛠 | ⭐⭐ | ☐ |
| A3 | Cache pitfalls: stampede, penetration, avalanche | §2.1, 2.4 | 🔬 | ⭐⭐ | ☐ |
| A4 | Kafka: partition, consumer group, rebalance, ordering | §3.2, 3.7 | 🔬 | ⭐⭐ | ☐ |
| A5 | RabbitMQ: 4 loại exchange + DLX | §3.3 | 🔬 | ⭐ | ☐ |
| A6 | Event sourcing + CQRS cho tài khoản ngân hàng | §3.5 | 🛠 | ⭐⭐⭐ | ☐ |
| A7 | 4 thuật toán rate limiting trên Redis | §4.2 | 🛠 | ⭐⭐ | ☐ |
| A8 | Resilience: timeout, retry, circuit breaker, bulkhead | §5.2 | 🔬 | ⭐⭐ | ☐ |
| A9 | Saga orchestration có bù trừ | §5.3 | 🛠 | ⭐⭐⭐ | ☐ |
| A10 | Consistent hashing + virtual nodes | §11.1 | 🛠 | ⭐ | ☐ |
| A11 | Snowflake ID generator | §11.5 | 🛠 | ⭐ | ☐ |
| A12 | Distributed lock + fencing token | §11.4, 11.6 | 🛠🔬 | ⭐⭐ | ☐ |
| A13 | Raft leader election (mini) | §11.7, 11.11 | 🛠 | ⭐⭐⭐ | ☐ |
| A14 | Vector clock & cấu trúc dữ liệu xác suất | §11.10, 11.12 | 🛠 | ⭐⭐ | ☐ |
| A15 | SLO, error budget, RTO/RPO | §8 | ✍️ | ⭐ | ☐ |
| A16 | Back-of-envelope: 10 bài tính nhanh | §12.2 | ✍️ | ⭐ | ☐ |
| A17 | Build URL shortener end-to-end | §13 Case 1 | 🛠 | ⭐⭐⭐ | ☐ |
| A18 | Leaderboard realtime bằng Redis ZSET | §13 Case 12 | 🛠 | ⭐⭐ | ☐ |
| A19 | Delayed job scheduler | §13 Case 15 | 🛠 | ⭐⭐⭐ | ☐ |
| A20 | 6 design doc theo khung 4 bước | §12.1, §13 | ✍️ | ⭐⭐ | ☐ |
| M5–M9 | Mốc `order-lab` | §2–5, 8–9 | | | ☐ |

---

# Phần A — Bài tập theo chương

## A1 — Stateful → stateless sau load balancer ⭐

🎯 §1.2–1.3. Vì sao session trong RAM làm hỏng scale-out.

📝 **Đề bài:**

1. App Spring Boot có `POST /login` (lưu user vào `HttpSession`) và `GET /me`. Chạy **3 instance** sau nginx `upstream` round-robin.
2. k6: login rồi gọi `/me` 100 lần → đếm số lần trả 401.
3. Sửa bằng 3 cách và so sánh: sticky session (`ip_hash`), Spring Session + Redis, JWT (không session).
4. Với mỗi cách: kill 1 instance giữa chừng → đếm user bị "đá" ra.

✅ **Tiêu chí đạt:** bảng 4 cấu hình × (tỉ lệ 401 bình thường, tỉ lệ 401 khi kill instance). Kết luận bằng 3 câu: cách nào bạn chọn cho `order-lab` và vì sao.

🧠 Sticky session giải quyết vấn đề gì và để lại vấn đề gì?

---

## A2 — Mô phỏng thuật toán load balancing ⭐⭐

🎯 §1.3. Round robin, weighted, least connections, power of two choices, consistent hash.

📝 **Đề bài:** mô phỏng (không cần mạng) 10 backend, trong đó 2 backend **chậm gấp 5 lần**; request đến theo Poisson, thời gian xử lý theo phân phối mũ. Cài 5 thuật toán, đo p50/p99 độ trễ toàn hệ thống.

✅ **Tiêu chí đạt:** biểu đồ p99 của 5 thuật toán; chứng minh round robin bị kéo xuống bởi backend chậm còn least-connections/P2C thì không; giải thích vì sao P2C gần tốt bằng least-connections mà rẻ hơn nhiều.

---

## A3 — Cache pitfalls: stampede, penetration, avalanche ⭐⭐

🎯 §2.1, §2.4.

📝 **Đề bài:** API `GET /item/{id}` đọc từ Postgres (cố tình thêm `pg_sleep(0.05)`), cache-aside với Redis TTL 30s.

| Thí nghiệm | Cách tái hiện | Cách sửa phải cài |
| :--- | :--- | :--- |
| Stampede (hot key) | 500 VU cùng gọi 1 key ngay lúc hết hạn | Single-flight (lock `SET NX PX`) **hoặc** refresh sớm có xác suất (XFetch) |
| Penetration | Gọi id không tồn tại ngẫu nhiên | Cache giá trị rỗng TTL ngắn + Bloom filter |
| Avalanche | 10k key cùng TTL, nạp cùng lúc | TTL + jitter ngẫu nhiên ±20% |
| Inconsistency | Update DB rồi xoá cache, có read chen giữa | Delete-after-write + TTL; thử delayed double delete |

✅ **Tiêu chí đạt:** với mỗi thí nghiệm: biểu đồ **số query vào DB/giây** trước/sau (đếm bằng `pg_stat_statements.calls` hoặc counter Micrometer). Stampede sau sửa: ≤ 1 query DB cho mỗi lần key hết hạn.

🧠 Write-through vs write-behind: cái nào có thể mất dữ liệu? Khi nào chọn Memcached thay Redis?

---

## A4 — Kafka: partition, consumer group, rebalance, ordering ⭐⭐

🎯 §3.2, §3.7. Partition = đơn vị song song và thứ tự; offset commit = ranh giới at-least-once.

📝 **Đề bài:** topic `events` 6 partition.

1. Producer gửi 100k message `key = userId` (100 user), value có số thứ tự tăng theo từng user.
2. Consumer group chạy 1 → 3 → 6 → 8 instance. Ghi lại phân chia partition (`kafka-consumer-groups.sh --describe`) và throughput. Instance thứ 7, 8 làm gì?
3. Kiểm tra: mỗi user nhận message **đúng thứ tự** không? Gửi lại với `key = null` → còn đúng thứ tự không?
4. Kill consumer **sau khi xử lý, trước khi commit** offset → đếm message xử lý trùng. Sửa bằng consumer idempotent (bảng `processed_message(id PK)` trong cùng transaction).
5. Producer: so sánh `acks=0/1/all` + `enable.idempotence` về throughput; kill broker (cluster 3 broker) khi `acks=1` và đếm mất message.

✅ **Tiêu chí đạt:** bảng số đo cho bước 2, 4, 5; test tự động cho bước 3 (checker đọc lại toàn bộ và xác minh thứ tự per-key).

🧠 Vì sao không thể có nhiều consumer hơn partition trong một group mà vẫn tăng tốc? "Exactly-once" của Kafka đúng trong phạm vi nào?

---

## A5 — RabbitMQ: 4 loại exchange + DLX ⭐

🎯 §3.3–3.4.

📝 **Đề bài:** dựng 4 kịch bản: `direct` (log theo level), `fanout` (broadcast), `topic` (`order.*.vn`, `order.#`), `headers`. Thêm queue có `x-dead-letter-exchange` + `x-message-ttl`; consumer `nack(requeue=false)` message lỗi → đi vào DLQ. Làm retry có backoff bằng chuỗi queue TTL 1s → 5s → 30s.

✅ **Tiêu chí đạt:** script tự động gửi message và assert queue nào nhận được; message lỗi đi đúng đường retry rồi DLQ sau 3 lần. Bảng so sánh với Kafka cho cùng bài toán (thứ tự, replay, routing).

---

## A6 — Event sourcing + CQRS cho tài khoản ngân hàng ⭐⭐⭐

🎯 §3.5.

📝 **Đề bài:** aggregate `Account` với lệnh `Open`, `Deposit`, `Withdraw` (không âm), `Close`. Lưu **chỉ event** vào bảng `events(stream_id, version, type, payload, PRIMARY KEY(stream_id, version))`. Read model `account_balance` cập nhật bằng projector bất đồng bộ.

- Optimistic concurrency bằng `version` (2 lệnh rút cùng lúc → 1 cái thất bại).
- Snapshot mỗi 100 event.
- Rebuild read model từ đầu.
- Upcasting: đổi schema event `Deposited{amount}` → `Deposited{amount, currency}`.

✅ **Tiêu chí đạt:** test: replay toàn bộ event ra đúng số dư; 2 lệnh `Withdraw` song song khi số dư chỉ đủ 1 → đúng 1 thành công; rebuild read model 1 triệu event, ghi thời gian có/không snapshot; demo read model trễ (eventual consistency) bằng test.

🧠 Event sourcing trả lời được câu hỏi gì mà CRUD không trả lời được? Cái giá phải trả?

---

## A7 — 4 thuật toán rate limiting trên Redis ⭐⭐

🎯 §4.2.

📝 **Đề bài:** cài trên Redis bằng **Lua script** (để atomic): fixed window, sliding window log (ZSET), sliding window counter, token bucket. Interface chung `boolean tryAcquire(String key)`. Thêm filter Spring trả `429` + header `Retry-After`, `RateLimit-Remaining`.

✅ **Tiêu chí đạt:**

- Test chính xác: limit 100/phút; bắn 200 request trong 1s quanh ranh giới phút → fixed window cho qua ~200 (chứng minh lỗi biên), 3 thuật toán còn lại ≤ 100 (+ sai số counter ghi rõ).
- Test đồng thời: 3 instance app, 50 thread mỗi instance → tổng request được chấp nhận không vượt limit.
- Bảng bộ nhớ Redis mỗi key (`MEMORY USAGE`) của từng thuật toán khi limit 10.000/phút.

🧠 Rate limit khi Redis chết: fail-open hay fail-closed? Với API đăng nhập và API đọc sản phẩm bạn chọn khác nhau thế nào?

---

## A8 — Resilience: timeout, retry, circuit breaker, bulkhead ⭐⭐

🎯 §5.2. Cascading failure và cách chặn.

📝 **Đề bài:** `service-a` gọi `service-b` (WireMock) và `service-c` (WireMock). Bật lỗi ở `b` bằng WireMock: delay cố định 10s, rồi 50% lỗi 500, rồi `CONNECTION_RESET_BY_PEER`.

1. Bản **không** bảo vệ: k6 50 VU vào endpoint gọi `c` (không liên quan `b`) — quan sát nó cũng chết vì Tomcat hết thread.
2. Thêm lần lượt (Resilience4j), mỗi bước đo lại: timeout (connect 1s, read 2s) → retry 3 lần exponential backoff + jitter (chỉ với lỗi retry được) → circuit breaker (50% lỗi trong 20 call → OPEN 10s) → bulkhead (tối đa 10 call đồng thời tới `b`) → fallback.
3. Tạo **retry storm**: 3 tầng service, mỗi tầng retry 3 lần → `b` nhận bao nhiêu request cho 1 request gốc? Sửa bằng retry budget / chỉ retry ở 1 tầng.

✅ **Tiêu chí đạt:** biểu đồ Grafana (metric `resilience4j_circuitbreaker_state`) thấy CB chuyển CLOSED → OPEN → HALF_OPEN → CLOSED; endpoint gọi `c` giữ p99 không đổi khi `b` chết; bảng khuếch đại retry trước/sau.

🧠 Vì sao retry không có jitter còn tệ hơn không retry? Request nào **không** được retry?

---

## A9 — Saga orchestration có bù trừ ⭐⭐⭐

🎯 §5.3.

📝 **Đề bài:** đặt tour = `ReserveFlight` → `ReserveHotel` → `ChargeCard`. Mỗi bước có lệnh bù (`CancelFlight`, `CancelHotel`, `Refund`). Orchestrator lưu state machine vào DB (`saga(id, state, step, updated_at)`), giao tiếp qua Kafka.

- Mỗi bước và mỗi lệnh bù phải **idempotent**.
- Orchestrator chết giữa chừng → khởi động lại tiếp tục đúng bước.
- Lệnh bù cũng có thể lỗi → retry vô hạn có backoff + alert.

✅ **Tiêu chí đạt:** test 4 kịch bản: thành công; lỗi ở hotel (flight được huỷ); lỗi ở charge (hotel + flight được huỷ); kill orchestrator sau bước 2 → hoàn tất đúng. Không kịch bản nào để lại "flight đã giữ mà không có booking".

🚀 Viết lại bằng choreography (mỗi service tự nghe event). So sánh độ khó debug.

---

## A10 — Consistent hashing + virtual nodes ⭐

🎯 §11.1.

📝 **Đề bài:** `ConsistentHashRing` (`TreeMap<Long, Node>`, hash MurmurHash3/xxHash). 1 triệu key, 10 node.

✅ **Tiêu chí đạt:** bảng độ lệch tải (max/avg) với vnode = 1, 10, 100, 500; thêm node thứ 11 → % key di chuyển (≈ 1/11) so với `hash mod N` (≈ 90%+); test xoá node chỉ làm key của node đó đổi chủ.

---

## A11 — Snowflake ID generator ⭐

🎯 §11.5.

📝 **Đề bài:** 64 bit = 1 bit dấu + 41 bit timestamp ms (epoch tuỳ chọn) + 10 bit machine + 12 bit sequence. Xử lý: hết sequence trong 1 ms (chờ ms sau), **đồng hồ lùi** (chờ hoặc ném lỗi — chọn và giải thích).

✅ **Tiêu chí đạt:** 8 thread × 1 triệu ID → không trùng, tăng đơn điệu trên từng thread; test giả lập clock lùi 5ms (inject `Clock`); tính hệ thống dùng được bao nhiêu năm với epoch của bạn. So sánh với UUIDv7 và độ phân mảnh B+Tree khi làm khoá chính (insert 1 triệu dòng, so `pg_relation_size` của index UUIDv4 vs UUIDv7 vs Snowflake).

---

## A12 — Distributed lock + fencing token ⭐⭐

🎯 §11.4, §11.6.

📝 **Đề bài:**

1. Lock Redis `SET key token NX PX 10000`, unlock bằng Lua so sánh token.
2. Tái hiện lỗi kinh điển: client A lấy lock, **GC pause** 15s (giả lập `Thread.sleep`), lock hết hạn, B lấy lock, A tỉnh dậy ghi đè dữ liệu của B.
3. Sửa bằng fencing token: lock trả về số tăng dần (`INCR`), storage từ chối ghi với token nhỏ hơn token lớn nhất đã thấy.

✅ **Tiêu chí đạt:** test bước 2 đỏ (dữ liệu sai), sau bước 3 xanh. Viết 1 đoạn: khi nào dùng lock DB (`SELECT … FOR UPDATE`, advisory lock) là đủ và không cần Redis.

---

## A13 — Raft leader election (mini) ⭐⭐⭐

🎯 §11.7, §11.11. Term, vote, heartbeat, election timeout ngẫu nhiên.

📝 **Đề bài:** 5 node chạy trong 1 process, giao tiếp qua "mạng giả" có thể làm rớt/trễ message và chia partition. Cài phần **leader election + heartbeat** (log replication là mở rộng).

✅ **Tiêu chí đạt (test tự động, chạy 100 seed ngẫu nhiên):**

- Luôn bầu được leader trong < 2s khi ≥ 3 node thông nhau.
- **Không bao giờ** có 2 leader cùng term.
- Partition 2|3 → phía 3 có leader, phía 2 không; nối lại → leader cũ (nếu ở phía 2) tự lùi về follower khi thấy term lớn hơn.

🚀 Thêm log replication và commit index; hoặc làm [MIT 6.5840 Lab 3](https://pdos.csail.mit.edu/6.824/).

---

## A14 — Vector clock & cấu trúc dữ liệu xác suất ⭐⭐

🎯 §11.10, §11.12.

📝 **Đề bài:**

1. Vector clock cho KV 3 replica: phát hiện ghi **đồng thời** (conflict) vs ghi có quan hệ nhân quả; trả cả hai "sibling" khi conflict.
2. HyperLogLog (tự cài, 2^14 register) đếm user khác nhau trong 10 triệu event → sai số so với `HashSet`; so với `PFCOUNT` của Redis.
3. Count-Min Sketch tìm top-10 URL trong luồng Zipf 10 triệu phần tử → so với đếm chính xác.

✅ **Tiêu chí đạt:** test cho 1; bảng sai số + bộ nhớ cho 2, 3.

---

## A15 — SLO, error budget, RTO/RPO ✍️ ⭐

🎯 §8.

📝 **Đề bài:**

1. SLO 99.9% / 30 ngày → được phép down bao nhiêu phút? 3 dependency nối tiếp mỗi cái 99.9% → availability tối đa? 2 replica song song mỗi cái 99% → ?
2. Viết SLI cho `POST /orders` theo dạng `good events / valid events` (cái gì là "good"? 4xx có tính không?).
3. Burn rate: error budget 30 ngày, 1 giờ qua lỗi 1.44% → burn rate bao nhiêu, cạn budget sau bao lâu? Viết rule cảnh báo multi-window (1h & 5m, 6h & 30m).
4. Chọn chiến lược DR (backup-restore / pilot light / warm standby / active-active) cho 3 hệ thống: blog nội bộ, `order-lab`, hệ thống thanh toán. Ghi RTO/RPO và chi phí tương đối.

<details>
<summary>💡 Đáp án phần 1, 3</summary>

1. 43.2 phút; 0.999³ ≈ 99.7%; 1 − 0.01² = 99.99%.
3. Burn rate = 1.44% / 0.1% = 14.4 → cạn budget 30 ngày sau 30/14.4 ≈ 2.08 ngày (~50 giờ). 14.4 chính là ngưỡng cảnh báo trang (page) chuẩn trong Google SRE Workbook (dùng 2% budget trong 1 giờ).
</details>

---

## A16 — Back-of-envelope: 10 bài tính nhanh ✍️ ⭐

🎯 §12.2. Đặt hẹn giờ **2 phút/bài**, không dùng máy tính.

1. 100 triệu DAU, mỗi người 10 request/ngày → QPS trung bình? Peak (×3)?
2. 500 triệu tweet/ngày, mỗi tweet 300 byte + 20% có ảnh 500KB → dung lượng/năm?
3. Đọc 1GB tuần tự từ SSD vs RAM vs mạng 1Gbps trong cùng DC → thời gian mỗi cái?
4. Một Redis node ~100k ops/s. Cần bao nhiêu node cho 2 triệu ops/s, có replica ×2?
5. 1 tỷ URL rút gọn, mỗi bản ghi 500 byte → bao nhiêu GB? Vừa RAM 1 máy không?
6. Băng thông egress của video 1080p (5 Mbps) với 1 triệu người xem đồng thời?
7. Postgres 1 máy ~5k TPS ghi. Hệ thống cần 40k ghi/s → bao nhiêu shard, dư 50%?
8. Kafka: 1 triệu event/s × 1KB, giữ 7 ngày, replication 3 → dung lượng đĩa?
9. Khoá base62 độ dài 7 → bao nhiêu tổ hợp? Đủ cho 1000 URL/s trong bao nhiêu năm?
10. Round-trip HN ↔ Singapore ~40ms. Một trang cần 6 request tuần tự tới DB ở Singapore → tối thiểu bao lâu?

✅ **Tiêu chí đạt:** sai < 2 lần (order of magnitude) so với đáp án; làm lại sau 1 tuần nhanh hơn.

<details>
<summary>💡 Đáp án</summary>

1. 10⁹/86 400 ≈ 11.6k QPS; peak ≈ 35k.
2. Text: 150GB/ngày; ảnh: 10⁸ × 0.5MB = 50TB/ngày → ≈ 18PB/năm (text ≈ 55TB/năm — không đáng kể).
3. SSD ~2–3 GB/s → ~0.4s; RAM ~10+ GB/s → ~0.1s; mạng 1Gbps = 125MB/s → ~8s.
4. 20 node primary × 3 (1 primary + 2 replica) = 60, nếu replica không phục vụ đọc.
5. 500GB → không vừa thoải mái trong RAM 1 máy thông thường; vừa SSD 1 máy.
6. 5 Tbps.
7. 40k/5k = 8 → ×1.5 = 12 shard.
8. 10⁶ × 1KB = 1GB/s × 604 800s ≈ 605TB × 3 ≈ 1.8PB.
9. 62⁷ ≈ 3.5 × 10¹²; 1000/s × 3.15 × 10⁷ s/năm ≈ 3.15 × 10¹⁰/năm → ~110 năm.
10. 6 × 40ms = 240ms (chưa tính xử lý) → lý do nên đặt app cạnh DB hoặc gộp request.
</details>

---

## A17 — Build URL shortener end-to-end ⭐⭐⭐

🎯 §13 Case 1. Biến một bài phỏng vấn thành hệ thống chạy thật.

📝 **Đề bài:**

- `POST /api/links {url, customAlias?, ttlDays?}` → `{short}`; `GET /{code}` → redirect.
- Sinh code bằng 2 cách và so sánh: base62(Snowflake từ A11) vs Key Generation Service (pre-generate pool trong DB, mỗi instance lấy lô 1000 key).
- Cache Redis cho redirect (dùng lại A3 chống stampede), rate limit tạo link (A7).
- Đếm click bất đồng bộ qua Kafka (không làm chậm redirect).
- 301 vs 302: chọn và giải thích ảnh hưởng tới analytics.

✅ **Tiêu chí đạt:** k6 1000 VU redirect: p99 < 20ms local, cache hit > 95%; tạo 1 triệu link không trùng code khi chạy 3 instance; số click trong DB = số redirect k6 đã gọi (sai số = 0 sau khi consumer bắt kịp); design doc 1 trang kèm back-of-envelope.

---

## A18 — Leaderboard realtime bằng Redis ZSET ⭐⭐

🎯 §13 Case 12.

📝 **Đề bài:** `POST /score {userId, delta}`, `GET /top?n=10`, `GET /rank/{userId}` (kèm 5 người trên/dưới). Đồng điểm: ai đạt trước xếp trên (encode `score * 10^13 + (MAX_TS - ts)` hoặc cách khác — giải thích độ chính xác double). Leaderboard theo ngày/tuần với `ZUNIONSTORE`.

✅ **Tiêu chí đạt:** 10 triệu user, `ZREVRANK` p99 < 2ms; test tie-breaking; đề xuất cách scale khi 1 ZSET không đủ (phân mảnh theo khoảng điểm) và chứng minh truy vấn rank vẫn đúng.

---

## A19 — Delayed job scheduler ⭐⭐⭐

🎯 §13 Case 15. Exactly-once **hiệu dụng**, lease, worker chết.

📝 **Đề bài:** `POST /jobs {runAt, payload}`. Worker ×3 lấy job đến hạn bằng `SELECT … FOR UPDATE SKIP LOCKED LIMIT 100`, đặt `lease_until`; xử lý xong đánh dấu `DONE`. Worker chết → hết lease → worker khác nhận. Handler phải idempotent.

✅ **Tiêu chí đạt:** 100k job hẹn trong 5 phút tới; kill ngẫu nhiên worker 10 lần; cuối cùng mọi job `DONE`, hiệu ứng phụ (ghi vào bảng `effects` có unique key) đúng 100k dòng; độ trễ (thực chạy − runAt) p99 < 2s.

🚀 Cài bản Redis ZSET (`ZRANGEBYSCORE` + Lua chuyển sang list xử lý) và so sánh.

---

## A20 — 6 design doc theo khung 4 bước ✍️ ⭐⭐

🎯 §12.1, §12.3, §13.

📝 **Đề bài:** chọn 6 case ở §13 (gợi ý: Chat, News Feed, Notification, Payment, Flash Sale, Ride-sharing). Mỗi case **45 phút, không mở tài liệu**:

1. Yêu cầu chức năng / phi chức năng (5 phút), 2. back-of-envelope (5 phút), 3. sơ đồ high-level (15 phút, vẽ Excalidraw), 4. deep dive 2 điểm khó + trade-off (20 phút).

Sau đó mới mở §13 đối chiếu, ghi lại **những gì bỏ sót** bằng màu đỏ.

✅ **Tiêu chí đạt:** 6 file `docs/sd/<case>.md` + ảnh; danh sách "điểm hay quên" tổng hợp (vd. idempotency, hot partition, backpressure) — dùng làm checklist cho lần sau.

---

# Phần B — Mốc `order-lab`

## M5 — Cache Redis, chống stampede ⭐⭐

🎯 §2. Tiếp từ M2.

📝 **Đề bài:** cache-aside cho `GET /products/{id}` (TTL 60s + jitter), xoá cache khi đổi giá/tồn kho. Dùng single-flight cho sản phẩm hot. Tồn kho hiển thị lấy từ cache — chấp nhận lệch tối đa bao lâu? Ghi vào ADR.

✅ **Tiêu chí đạt:** k6 Zipf: QPS vào Postgres giảm ≥ 10× so với baseline M0; test: đổi giá → lần đọc tiếp theo thấy giá mới; flush Redis khi đang tải → QPS DB tăng < 3× rồi ổn định (đây là 1 dòng của M21).

## M6 — Rate limit + Idempotency-Key ⭐⭐

🎯 §4.2, §3.7, §4.4.

📝 **Đề bài:**

- Rate limit token bucket (A7) theo `customerId` cho `POST /orders` (10/phút) và theo IP cho API công khai.
- `Idempotency-Key` cho `POST /orders`: lưu `(key, request_hash, status, response)` — cùng key + cùng body → trả lại response cũ; cùng key + body khác → `422`; request trùng khi request đầu **đang chạy** → `409`.

✅ **Tiêu chí đạt:** test: gửi cùng key 50 lần song song → đúng 1 đơn, 1 lần trừ kho; k6 retry 5% request → `SELECT count(*)` đơn = số key khác nhau; `429` có `Retry-After`.

## M7 — Outbox → Kafka → notification-service ⭐⭐⭐

🎯 §3.6–3.7.

📝 **Đề bài:**

- Trong **cùng transaction** tạo đơn: insert `outbox(id, aggregate_id, type, payload, created_at, published_at)`.
- Relay: poll `FOR UPDATE SKIP LOCKED` → gửi Kafka (`key = orderId`, `acks=all`, idempotent producer) → đánh dấu `published_at`. (Mở rộng: Debezium CDC thay polling.)
- `notification-service` ×2: consumer idempotent (bảng `processed_event`), lỗi không retry được → `.DLT`.

✅ **Tiêu chí đạt:** dừng Kafka 60s khi đang tạo đơn → không request nào lỗi, outbox lag tăng rồi về 0; kill relay giữa chừng → không mất event, consumer không xử lý trùng; gửi 10 message hỏng → 10 message trong DLT. Metric `outbox_lag_seconds` lên Grafana.

## M8 — Payment-mock: timeout, circuit breaker, Saga ⭐⭐⭐

🎯 §5.2, §5.3.

📝 **Đề bài:** tạo `payment-mock` có endpoint bật lỗi (`/admin/fault?latencyMs=&errorRate=`). Luồng: `PENDING` → gọi payment → `PAID` hoặc huỷ đơn + **hoàn kho** (bù trừ). Áp dụng A8 (timeout, CB, bulkhead) và A9 (state machine bền vững). Gọi payment với idempotency key = orderId.

✅ **Tiêu chí đạt:** payment chậm 5s → CB mở, `GET /products` p99 không đổi; payment lỗi 30% → mọi đơn cuối cùng ở `PAID` hoặc `CANCELLED` (không kẹt `PENDING` > 5 phút — có job quét), `sum(stock)` + số món đã bán = tồn ban đầu.

## M9 — Observability: RED dashboard, SLO, error budget ⭐⭐

🎯 §9, §8.1.

📝 **Đề bài:**

- Log JSON có `traceId`; OpenTelemetry Java agent → trace xuyên `order-service` → Kafka → `notification-service`.
- Dashboard RED (rate, errors, duration p50/p95/p99) cho mỗi endpoint + USE cho DB pool (HikariCP active/pending), Kafka consumer lag, outbox lag.
- SLO: `POST /orders` 99.5% thành công & p99 < 500ms; alert multi-window burn rate (A15) bằng Prometheus rule.

✅ **Tiêu chí đạt:** bật lỗi payment 30% → alert fire trong < 5 phút, tắt lỗi → alert resolve; từ 1 request chậm trên Grafana → mở được trace → tìm log cùng `traceId`; `docs/slo.md` ghi SLI/SLO/alert.
