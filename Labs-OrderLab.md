# 🧪 Lab xuyên suốt `order-lab` — học bằng cách xây một hệ thống thật

File này nối **6 bộ bài tập** lại thành **một project duy nhất lớn dần**. Mỗi file `*-Exercises.md` có hai phần:

| Phần | Nội dung | Khi nào làm |
| :--- | :--- | :--- |
| **A — Bài tập theo chương** | Mini project / kata **độc lập**, mỗi bài gắn đúng 1 chương lý thuyết. Làm xong là hiểu chương đó. | Ngay sau khi đọc chương |
| **B — Mốc `order-lab`** | Thêm một tính năng vào **cùng một codebase** `order-lab`. Các mốc nối nhau: mốc sau dùng kết quả mốc trước. | Sau khi xong phần A của file tương ứng |

| Bộ bài tập | Lý thuyết | Mốc `order-lab` |
| :--- | :--- | :--- |
| [Database-Exercises.md](Database-Exercises.md) | [Database.md](Database.md) | M1 – M4 |
| [SystemDesign-Exercises.md](SystemDesign-Exercises.md) | [SystemDesign.md](SystemDesign.md) | M5 – M9 |
| [Networking-Exercises.md](Networking-Exercises.md) | [Networking.md](Networking.md) | M10 – M11 |
| [DevOps-Exercises.md](DevOps-Exercises.md) | [DevOps.md](DevOps.md) | M12 – M15 |
| [Security-Exercises.md](Security-Exercises.md) | [security-architecture-vi.md](security-architecture-vi.md) | M16 – M18 |
| [Cloud-Exercises.md](Cloud-Exercises.md) | [Cloud.md](Cloud.md) | M19 – M20 |
| [OS-Exercises.md](OS-Exercises.md) | [OS.md](OS.md) (theo CS162) | M22 – M24 |
| (file này) | tất cả | M0, M21 (capstone) |

> 💡 **Vì sao học kiểu này nhớ lâu hơn?** Đọc lý thuyết chỉ tạo "cảm giác hiểu". Nhớ lâu đến từ (1) **tự truy xuất** — phải nghĩ ra lời giải chứ không đọc lại, (2) **thấy hậu quả thật** — tự tay làm hỏng hệ thống rồi sửa, (3) **lặp lại có giãn cách** — cùng một khái niệm (vd. idempotency) quay lại ở DB, Kafka, HTTP, K8s. Lab xuyên suốt cho cả ba.

---

## 📖 Quy ước chung cho mọi bài

Mỗi bài có cấu trúc:

| Mục | Ý nghĩa |
| :--- | :--- |
| 🎯 **Mục tiêu** | Kỹ năng luyện + mục lý thuyết tương ứng (§) |
| 📝 **Đề bài** | Việc phải làm |
| ✅ **Tiêu chí đạt** | Điều kiện **kiểm chứng được** (test tự động, số đo, output lệnh). "Chạy thử thấy được" không tính. |
| 💡 **Gợi ý** | Bấm mở khi bí — cố tự làm ≥ 30 phút trước |
| 🧠 **Câu hỏi sau bài** | Trả lời bằng lời của mình, viết vào `NOTES.md` — đây là bước giúp nhớ |
| 🚀 **Mở rộng** | Cho ai làm xong sớm |

Độ khó: ⭐ (1–2 giờ) · ⭐⭐ (nửa ngày) · ⭐⭐⭐ (1–2 ngày)

**Quy tắc:**

1. **Đoán trước, đo sau.** Trước mỗi thí nghiệm, ghi dự đoán vào `NOTES.md` ("tôi nghĩ p99 sẽ tăng ~2×"). Sau khi đo, so sánh. Chỗ đoán sai chính là chỗ đáng học nhất.
2. Bug/hiện tượng phải được **tái hiện trước** (test đỏ / số đo xấu), rồi mới sửa (test xanh / số đo tốt). Commit hai bước riêng.
3. Mỗi bài một nhánh, commit theo Conventional Commits, tự review diff trước khi merge.
4. Cuối mỗi bài viết 3–5 dòng **"Bài học"**: đã sai ở đâu, giờ hiểu gì, sẽ dùng ở công việc thế nào.
5. Chỉ thực hành bảo mật trên **hệ thống của mình** (lab này) hoặc lab hợp pháp. Cloud: **đặt budget alert trước**, xoá tài nguyên sau mỗi bài.

**Ôn tập giãn cách (10 phút/ngày):** sau mỗi bài, chép 2–3 câu 🧠 thành flashcard (Anki hoặc file `flashcards.md`), ôn lại sau 1 ngày → 3 ngày → 1 tuần → 1 tháng.

---

## M0 — Khởi tạo `order-lab` ⭐

🎯 Có một service backend "đủ thật" để các mốc sau gắn vào.

📝 **Đề bài:** tạo repo `order-lab` (monorepo):

```
order-lab/
├── order-service/          # Java 21, Spring Boot 3.3+, Maven
├── notification-service/   # (tạo ở M7) consumer Kafka
├── payment-mock/           # (tạo ở M8) WireMock hoặc Spring Boot nhỏ, có thể bật lỗi/chậm
├── infra/
│   ├── docker-compose.yml  # postgres:16, redis:7, apache/kafka:3.7 (KRaft), prometheus, grafana
│   ├── k8s/                # (M13)
│   └── terraform/          # (M19)
├── load/                   # script k6
├── docs/                   # design doc, ADR, threat model, postmortem
└── NOTES.md                # dự đoán, số đo, bài học
```

- Dependency `order-service`: `web`, `data-jpa`, `validation`, `actuator`, `flyway-core` + `flyway-database-postgresql`, `postgresql`, `micrometer-registry-prometheus`; test: `testcontainers` (`postgresql`, `junit-jupiter`), `spring-boot-testcontainers`.
- Domain tối thiểu (bảng tạo ở M1):

```
customers(id, email, name, created_at)
products(id, sku UNIQUE, name, price_cents, stock, version, updated_at)
orders(id, customer_id, status, total_cents, created_at)       -- status: PENDING|PAID|CANCELLED
order_items(order_id, product_id, qty, price_cents)
```

- API:

| Method | Path | Ghi chú |
| :--- | :--- | :--- |
| `GET` | `/products/{id}` | đọc nhiều → cache ở M5 |
| `POST` | `/orders` | body `{customerId, items:[{productId, qty}]}`; trừ tồn kho (M3), header `Idempotency-Key` (M6) |
| `GET` | `/orders/{id}` | IDOR ở M17 |
| `GET` | `/customers/{id}/orders?cursor=&limit=` | phân trang keyset ở M4 |

✅ **Tiêu chí đạt:**

- `docker compose -f infra/docker-compose.yml up -d` → `/actuator/health` = `UP`.
- `mvn verify` chạy 1 integration test dùng `PostgreSQLContainer` + `@ServiceConnection`.
- `load/smoke.js` (k6): 10 VU × 30s gọi `GET /products/{id}` không lỗi; ghi p50/p95/p99 **baseline** vào `NOTES.md`. Mọi mốc sau so với baseline này.

<details>
<summary>💡 Gợi ý</summary>

- Dùng `@TestConfiguration` + bean `PostgreSQLContainer<?>` có `@ServiceConnection` để dùng chung cho cả `mvn spring-boot:test-run` lẫn test.
- Kafka KRaft 1 node: image `apache/kafka:3.7.0` chạy được không cần cấu hình thêm cho dev; expose `9092`.
- k6: `k6 run --summary-trend-stats="p(50),p(95),p(99)" load/smoke.js`.
</details>

---

## 🗺 Bản đồ mốc

| Mốc | Tên | File | Độ khó | Dùng lại từ | Xong |
| :--- | :--- | :--- | :--- | :--- | :--- |
| M0 | Khởi tạo | file này | ⭐ | — | ☐ |
| M1 | Schema, Flyway, seed 1 triệu dòng | Database | ⭐⭐ | M0 | ☐ |
| M2 | Index & EXPLAIN cho query nóng | Database | ⭐⭐ | M1 | ☐ |
| M3 | Chống bán vượt tồn kho (concurrency) | Database | ⭐⭐⭐ | M1 | ☐ |
| M4 | Phân trang keyset + migration không downtime | Database | ⭐⭐ | M2 | ☐ |
| M5 | Cache Redis, chống stampede | SystemDesign | ⭐⭐ | M2 | ☐ |
| M6 | Rate limit + Idempotency-Key | SystemDesign | ⭐⭐ | M3, M5 | ☐ |
| M7 | Outbox → Kafka → notification-service | SystemDesign | ⭐⭐⭐ | M3 | ☐ |
| M8 | Payment-mock: timeout, circuit breaker, Saga | SystemDesign | ⭐⭐⭐ | M7 | ☐ |
| M9 | Observability: RED dashboard, SLO, error budget | SystemDesign | ⭐⭐ | M8 | ☐ |
| M10 | Nginx reverse proxy, TLS, HTTP client đúng chuẩn | Networking | ⭐⭐ | M8 | ☐ |
| M11 | Game "phá mạng" — chẩn đoán sự cố | Networking | ⭐⭐ | M10 | ☐ |
| M12 | Image production-ready + compose đầy đủ | DevOps | ⭐⭐ | M10 | ☐ |
| M13 | Chạy trên Kubernetes (kind) | DevOps | ⭐⭐⭐ | M12 | ☐ |
| M14 | CI + GitOps (GitHub Actions + Argo CD) | DevOps | ⭐⭐⭐ | M13 | ☐ |
| M15 | Canary + migration expand/contract khi đang tải | DevOps | ⭐⭐⭐ | M4, M14 | ☐ |
| M16 | Threat model + AuthN/AuthZ (OAuth2 resource server) | Security | ⭐⭐ | M0 | ☐ |
| M17 | Test lỗ hổng & hardening | Security | ⭐⭐ | M16 | ☐ |
| M18 | DevSecOps trong pipeline | Security | ⭐⭐ | M14, M17 | ☐ |
| M19 | IaC + deploy lên cloud (AWS **hoặc** GCP) | Cloud | ⭐⭐⭐ | M14 | ☐ |
| M20 | DR drill + FinOps | Cloud | ⭐⭐ | M19 | ☐ |
| M21 | Capstone: Game day | file này | ⭐⭐⭐ | tất cả | ☐ |
| M22 | CPU, syscall, lock dưới kính hiển vi OS | OS | ⭐⭐ | M9 | ☐ |
| M23 | Bộ nhớ: RSS, page cache, OOM | OS | ⭐⭐ | M9 | ☐ |
| M24 | I/O & durability: `fsync`, queueing, pool sizing | OS | ⭐⭐ | M7, M9 | ☐ |

**Thứ tự khuyến nghị:** M0 → M1–M4 → M5–M9 → M16 (bảo mật sớm, trước khi có nhiều endpoint) → M22–M24 (OS) → M10–M11 → M12–M15 → M17–M18 → M19–M20 → M21.

Không muốn đụng cloud (chi phí)? Bỏ M19–M20, làm bản local của Cloud-Exercises (LocalStack / emulator) — vẫn đạt M21.

---

## M21 — Capstone: Game day ⭐⭐⭐

🎯 Ghép tất cả. Đây là bài dùng để tự đánh giá và làm portfolio.

```
k6 (200 VU) ─► nginx (TLS) ─► order-service ×3 ──► Postgres (primary + replica)
                                   │  │                 
                                   │  └─► Redis (cache, rate limit, idempotency)
                                   └─► outbox ─► Kafka ─► notification-service ×2 ─► .DLT
                                   └─► payment-mock (có thể bật chậm/lỗi)
Prometheus + Grafana + (tuỳ chọn) Tempo/Loki
```

📝 **Đề bài:**

1. Viết `docs/design.md` (1–2 trang) **trước** khi chạy: SLO, các trade-off, điểm yếu đã biết.
2. Viết script `chaos.sh` gây lần lượt các sự cố dưới đây trong khi k6 chạy 15 phút.
3. Sau mỗi sự cố, chạy `verify.sql` đối chiếu dữ liệu.

✅ **Tiêu chí đạt:**

| Sự cố | Kỳ vọng |
| :--- | :--- |
| Kill 1 pod/instance `order-service` | Lỗi < 0.5% trong 30s; không đơn nào mất hoặc trùng |
| Payment-mock chậm 5s trong 2 phút | Circuit breaker mở; p99 các API **không liên quan payment** không đổi |
| Dừng Kafka 60s | Outbox lag tăng rồi về 0; số notification = số đơn PAID |
| Client gửi lại 5% request (cùng `Idempotency-Key`) | Không đơn trùng, không trừ kho hai lần |
| 500 request đồng thời mua sản phẩm còn 10 cái | Đúng 10 đơn thành công, `stock = 0`, không âm |
| Flush Redis | Không stampede: QPS vào Postgres tăng < 3× rồi ổn định |
| Deploy bản lỗi (trả 500 cho 10% request) | Canary tự abort, quay về bản cũ |
| Failover Postgres | Ứng dụng tự kết nối lại; ghi lại thời gian lỗi thực đo |

- Dashboard Grafana chụp lại từng sự cố, giải thích biểu đồ trong `docs/gameday.md`.
- Viết **1 postmortem** (blameless) cho sự cố tệ nhất: timeline, nguyên nhân gốc, action item.
- README có mục "Trade-off đã chọn và vì sao" và "Nếu có thêm 1 tuần tôi sẽ sửa gì".
