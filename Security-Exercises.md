# Bài tập thực hành — Security Architecture

Bài tập đi kèm [`security-architecture-vi.md`](security-architecture-vi.md). Quy ước chung (🎯 📝 ✅ 💡 🧠 🚀, độ khó ⭐) xem [`Labs-OrderLab.md`](Labs-OrderLab.md#-quy-ước-chung-cho-mọi-bài).

> ⚠️ **Chỉ thực hành trên hệ thống của bạn** (app lab tự viết, `order-lab`) hoặc lab hợp pháp: [PortSwigger Web Security Academy](https://portswigger.net/web-security), [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/), DVWA. Không quét/thử lên hệ thống của công ty hay người khác khi chưa có văn bản cho phép.

- **Phần A** — mini project theo chương. Phần lớn theo vòng lặp **"viết bản lỗi → viết test chứng minh lỗi → sửa → test xanh → test được giữ lại làm regression"**. Mục tiêu là trở thành người **viết code không có lỗ hổng và review ra lỗ hổng**, không phải pentester.
- **Phần B** — mốc M16–M18 của [`order-lab`](Labs-OrderLab.md).

**Môi trường chung:** project Spring Boot `vuln-lab` (Java 21, Boot 3.3+, `web`, `security`, `data-jpa`, `oauth2-resource-server`, `validation`; test: `spring-security-test`, Testcontainers); Keycloak (`quay.io/keycloak/keycloak` chế độ `start-dev`); OWASP ZAP; `trivy`, `gitleaks`, `semgrep`.

### Bảng tiến độ

| # | Bài | Chương | Độ khó | Xong |
|---|---|---|---|---|
| A1 | Áp nguyên tắc thiết kế vào một code review | §1 | ⭐ | ☐ |
| A2 | Threat model STRIDE cho một hệ thống nhỏ | §2 | ⭐⭐ | ☐ |
| A3 | Defense in depth: vẽ các lớp và thử gỡ từng lớp | §3 | ⭐ | ☐ |
| A4 | Lưu mật khẩu đúng: bcrypt/argon2, đo cost, nâng cấp hash | §4 | ⭐⭐ | ☐ |
| A5 | JWT: 8 test server phải từ chối | §4 | ⭐⭐ | ☐ |
| A6 | OAuth2/OIDC với Keycloak: Authorization Code + PKCE | §4 | ⭐⭐ | ☐ |
| A7 | Mật mã ứng dụng: AES-GCM, nonce reuse, HMAC webhook | §5 | ⭐⭐ | ☐ |
| A8 | Phòng thí nghiệm OWASP: 8 lỗ hổng, viết–phá–sửa | §6–7, §15.1–15.11 | ⭐⭐⭐ | ☐ |
| A9 | Security header & cookie | §7.8, §15.4 | ⭐ | ☐ |
| A10 | Lỗi bộ nhớ bằng C + AddressSanitizer | §8 | ⭐⭐ | ☐ |
| A11 | Kiểm tra cấu hình TLS & chống brute force | §9, §15.5 | ⭐ | ☐ |
| A12 | Supply chain: dependency, secret, action pin | §10, §15.15 | ⭐⭐ | ☐ |
| A13 | Audit log, phát hiện & diễn tập sự cố | §11, §15.12 | ⭐⭐ | ☐ |
| A14 | Race condition: dùng mã giảm giá hai lần | §15.14 | ⭐⭐ | ☐ |
| A15 | Actuator & cấu hình production | §15.7 | ⭐ | ☐ |
| A16 | Bảo mật trong bài System Design | §12 | ✍️ ⭐ | ☐ |
| M16–M18 | Mốc `order-lab` | §2, 4, 10, 15 | | ☐ |

---

# Phần A — Bài tập theo chương

## A1 — Áp nguyên tắc thiết kế vào một code review ⭐

🎯 §1. CIA, least privilege, fail-safe defaults, complete mediation, economy of mechanism.

📝 **Đề bài:** review đoạn code sau, liệt kê **mọi** vấn đề, mỗi vấn đề gắn với một nguyên tắc ở §1:

```java
@RestController
public class AdminController {
    @Value("${admin.password:admin123}") String adminPassword;

    @GetMapping("/admin/export")
    public ResponseEntity<?> export(@RequestParam String pwd, @RequestParam String table) {
        try {
            if (!pwd.equals(adminPassword)) return ResponseEntity.status(401).build();
            var rows = jdbc.queryForList("SELECT * FROM " + table);
            log.info("export by pwd={} rows={}", pwd, rows.size());
            return ResponseEntity.ok(rows);
        } catch (Exception e) {
            return ResponseEntity.ok(Map.of("error", e.toString()));   // trả 200 kèm stacktrace
        }
    }
}
```

✅ **Tiêu chí đạt:** ≥ 8 vấn đề (gợi ý: mật khẩu mặc định, mật khẩu trong query string → log/proxy, so sánh không constant-time, SQL injection qua tên bảng, log secret, lộ lỗi nội bộ, fail-open 200, không rate limit, không audit, quyền DB quá rộng…). Viết lại phiên bản an toàn.

---

## A2 — Threat model STRIDE cho một hệ thống nhỏ ⭐⭐

🎯 §2.

📝 **Đề bài:** hệ thống "upload hoá đơn": mobile app → API Gateway → `upload-service` (lưu S3) → Kafka → `ocr-service` → Postgres; admin xem trên web dashboard.

1. Vẽ Data Flow Diagram có **trust boundary** (internet / DMZ / nội bộ / bên thứ ba).
2. Với mỗi phần tử & luồng cắt qua boundary: liệt kê mối đe doạ theo STRIDE.
3. Chấm điểm (likelihood × impact), chọn 5 cái cao nhất, đề xuất kiểm soát + cách **kiểm chứng** kiểm soát đó.

✅ **Tiêu chí đạt:** `docs/threat-model-upload.md` có DFD, bảng ≥ 15 mối đe doạ, top 5 kèm biện pháp; ít nhất 1 mối đe doạ cho mỗi chữ cái STRIDE. Có mục "rủi ro chấp nhận" ghi rõ lý do.

🧠 File upload là PDF do người dùng gửi, `ocr-service` dùng thư viện native để parse — mối đe doạ nào nghiêm trọng nhất và lớp phòng thủ nào giảm thiệt hại (sandbox, quyền tối thiểu, mạng)?

---

## A3 — Defense in depth: vẽ các lớp và thử gỡ từng lớp ⭐

🎯 §3.

📝 **Đề bài:** với endpoint `GET /orders/{id}` của `vuln-lab`, liệt kê mọi lớp bảo vệ từ ngoài vào trong (WAF/rate limit → TLS → authN → authZ mức URL → authZ mức đối tượng → validation → query tham số hoá → quyền DB → mã hoá at rest → audit log). Lần lượt **tắt một lớp** và trả lời: còn lớp nào chặn được tấn công tương ứng?

✅ **Tiêu chí đạt:** bảng "lớp bị tắt → tấn công nào lọt → lớp nào còn đỡ". Chỉ ra ít nhất 1 chỗ hệ thống chỉ có **một** lớp duy nhất (single point of failure về bảo mật) và đề xuất thêm lớp.

---

## A4 — Lưu mật khẩu đúng ⭐⭐

🎯 §4 "Lưu mật khẩu", §15.5.

📝 **Đề bài:**

1. Benchmark `BCryptPasswordEncoder` strength 10–14 và `Argon2PasswordEncoder` với vài cấu hình; chọn tham số để 1 lần hash ≈ 250ms trên máy bạn.
2. Tính: với hash ≈ 250ms, kẻ tấn công có GPU nhanh hơn 1000× thử được bao nhiêu mật khẩu/ngày? So với SHA-256 không salt.
3. Hệ thống cũ lưu `md5(password)`. Viết migration **không bắt user đổi mật khẩu**: dùng `DelegatingPasswordEncoder` (`{md5}`, `{bcrypt}`) + nâng cấp hash khi user đăng nhập thành công (`UserDetailsPasswordService`). Với user không đăng nhập: wrap `bcrypt(md5(pw))`.

✅ **Tiêu chí đạt:** bảng benchmark; test: user hash md5 đăng nhập → DB chuyển thành `{bcrypt}…`; đăng nhập lần 2 vẫn OK; sai mật khẩu → thời gian phản hồi tương đương (không lộ user tồn tại qua timing — tham khảo cách Spring xử lý user không tồn tại).

---

## A5 — JWT: 8 test server phải từ chối ⭐⭐

🎯 §4 "Session vs Token", "Tấn công vào xác thực".

📝 **Đề bài:** `vuln-lab` làm resource server xác thực JWT (`spring-boot-starter-oauth2-resource-server`, khoá RS256 tự tạo). Viết test MockMvc gửi các token **tự ký** sau — server phải trả `401` cho tất cả:

1. `alg: none`, không chữ ký. 2. Đổi `alg` sang HS256 và ký bằng **public key** (key confusion). 3. Hết hạn (`exp` quá khứ, vượt clock skew). 4. `nbf` tương lai. 5. Sai `iss`. 6. Sai `aud`. 7. Ký bằng key khác (`kid` lạ). 8. Payload bị sửa (đổi `sub`) giữ chữ ký cũ.

Sau đó: thiết kế thu hồi token (access token ngắn 5–15 phút + refresh token rotation + phát hiện refresh token bị dùng lại).

✅ **Tiêu chí đạt:** 8 test xanh; `JwtDecoder` cấu hình rõ `JwtValidators.createDefaultWithIssuer` + validator `aud`; test refresh-token-reuse: dùng refresh token cũ lần 2 → cả chuỗi token bị thu hồi.

🧠 Vì sao lưu JWT trong `localStorage` rủi ro hơn cookie `HttpOnly`? Cookie thì phải thêm gì (A9)?

---

## A6 — OAuth2/OIDC với Keycloak: Authorization Code + PKCE ⭐⭐

🎯 §4 "OAuth 2.0 / OpenID Connect".

📝 **Đề bài:** Keycloak realm `lab`, 2 client: `web-app` (public, PKCE) và `vuln-lab` (resource server). Thực hiện flow bằng **curl từng bước** (tự sinh `code_verifier`/`code_challenge`, gọi `/auth`, lấy `code` từ redirect, đổi `/token`). Decode ID token vs access token, chỉ ra khác biệt. Map role Keycloak → `GrantedAuthority` trong Spring (`JwtAuthenticationConverter`).

✅ **Tiêu chí đạt:** script `pkce-flow.sh` chạy được; thử đổi `code_verifier` sai → Keycloak từ chối; endpoint `@PreAuthorize("hasRole('ADMIN')")` trả 403 cho user thường, 200 cho admin (test tích hợp với Testcontainers Keycloak hoặc `jwt()` post-processor).

🧠 PKCE chống lại tấn công nào? Vì sao implicit flow bị loại bỏ?

---

## A7 — Mật mã ứng dụng: AES-GCM, nonce reuse, HMAC webhook ⭐⭐

🎯 §5, §15.6.

📝 **Đề bài:**

1. Mã hoá trường `phone` bằng AES-256-GCM, nonce 96-bit ngẫu nhiên mỗi lần, lưu `nonce || ciphertext || tag`. Test: sửa 1 bit ciphertext → giải mã **ném lỗi** (tính toàn vẹn).
2. **Thí nghiệm nonce reuse:** mã hoá 2 plaintext cùng key + cùng nonce → chứng minh `C1 XOR C2 = P1 XOR P2` (biết P1 suy ra P2). Kết luận vì sao nonce không bao giờ được lặp.
3. Envelope encryption: data key mã hoá dữ liệu, master key (giả lập KMS bằng một service riêng) mã hoá data key; xoay vòng master key mà không giải mã lại toàn bộ dữ liệu.
4. Webhook: nhận `X-Signature: sha256=<hex>` = HMAC-SHA256(secret, timestamp + "." + body). Verify bằng `MessageDigest.isEqual` (constant-time), từ chối timestamp lệch > 5 phút (chống replay).

✅ **Tiêu chí đạt:** test cho cả 4 phần; không có dòng nào dùng `AES/ECB`, `Random` (thay vì `SecureRandom`), hay `String.equals` để so chữ ký (thêm rule `semgrep` để kiểm tự động).

---

## A8 — Phòng thí nghiệm OWASP: 8 lỗ hổng, viết–phá–sửa ⭐⭐⭐

🎯 §6–7, §15.1–15.11. Bài trọng tâm của file.

📝 **Đề bài:** trong `vuln-lab`, với mỗi lỗ hổng: (1) viết endpoint **có lỗi** (đặt trong package `vulnerable`, chỉ bật bằng profile `lab`), (2) viết test tái hiện, (3) viết bản sửa trong package `fixed`, (4) **cùng test đó** chạy trên bản sửa phải pass.

| # | Lỗ hổng | Endpoint có lỗi | Test tái hiện (ý tưởng) | Cách sửa |
| :--- | :--- | :--- | :--- | :--- |
| 1 | SQL injection | `GET /products?sort=` nối chuỗi vào `ORDER BY`; `?name=` nối vào `WHERE` | `name=' OR '1'='1` trả về mọi sản phẩm | Tham số hoá; `sort` dùng **allowlist** cột |
| 2 | Stored XSS | lưu `review.comment`, render Thymeleaf `th:utext` | comment `<img src=x onerror=…>` xuất hiện nguyên văn trong HTML | `th:text`, CSP (A9), sanitize nếu cần HTML |
| 3 | CSRF | `POST /account/email` dùng session cookie, tắt CSRF | form từ origin khác đổi được email | Bật CSRF token / `SameSite`, hoặc dùng bearer token |
| 4 | IDOR | `GET /orders/{id}` không kiểm tra chủ sở hữu | user A đọc đơn của B → 200 | Truy vấn theo `(id, ownerId)`; trả 404 thay 403 |
| 5 | Mass assignment | `PUT /users/me` bind thẳng vào entity có `role` | body `{"role":"ADMIN"}` nâng quyền | DTO riêng chỉ có trường cho phép |
| 6 | SSRF | `POST /fetch-avatar {url}` tải URL bất kỳ | `http://169.254.169.254/…`, `http://localhost:8080/actuator` | Allowlist host, chặn IP private/link-local **sau khi resolve**, không theo redirect |
| 7 | Path traversal | `GET /files?name=` đọc `baseDir + name` | `name=../../etc/passwd` | `normalize()` + kiểm tra `startsWith(baseDir)`; tên file do server sinh |
| 8 | XXE | upload XML parse bằng `DocumentBuilderFactory` mặc định | entity ngoài đọc file cục bộ | Tắt DTD/external entity (`disallow-doctype-decl`) |

✅ **Tiêu chí đạt:**

- 8 cặp test: cùng một test, đỏ ở `vulnerable`, xanh ở `fixed` (tham số hoá theo implementation bằng `@ParameterizedTest` hoặc hai `@Nested` class).
- Chạy OWASP ZAP baseline/active scan vào profile `lab` → ZAP tìm ra ít nhất 4/8; vào bản `fixed` → không còn cảnh báo High.
- Bảng tổng kết: lỗ hổng → mục OWASP Top 10 (2025) tương ứng → dòng code sửa.

<details>
<summary>💡 Gợi ý</summary>

- SSRF: chặn bằng regex trên chuỗi URL **không đủ** (`http://2130706433/`, DNS rebinding). Resolve ra `InetAddress` rồi kiểm tra `isLoopbackAddress()`, `isSiteLocalAddress()`, `isLinkLocalAddress()`, `isAnyLocalAddress()`, và kết nối tới **chính IP đã kiểm tra**.
- IDOR: viết test dùng hai user thật (`@WithMockUser` hoặc `jwt().jwt(j -> j.subject("A"))`).
</details>

🚀 Làm 10 lab PortSwigger tương ứng (SQLi, XSS, CSRF, SSRF, access control) — so sánh lỗi trong lab với bản bạn viết.

---

## A9 — Security header & cookie ⭐

🎯 §7.8 "Security Headers nên có", §15.4.

📝 **Đề bài:** cấu hình trong `SecurityFilterChain`: CSP chặt (`default-src 'self'`, không `unsafe-inline` — dùng nonce), HSTS, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `frame-ancestors 'none'`. Cookie session: `HttpOnly`, `Secure`, `SameSite=Lax`, tên prefix `__Host-`.

✅ **Tiêu chí đạt:** test MockMvc assert từng header; payload XSS ở A8#2 trên bản **vulnerable** nhưng có CSP → trình duyệt chặn thực thi (chụp console DevTools báo vi phạm CSP); điểm A trên một scanner header chạy local (vd. ZAP passive).

---

## A10 — Lỗi bộ nhớ bằng C + AddressSanitizer ⭐⭐

🎯 §8. Hiểu vì sao lỗi an toàn bộ nhớ nguy hiểm và các lớp giảm thiểu của compiler/OS.

📝 **Đề bài:** viết 4 chương trình C nhỏ có lỗi: stack buffer overflow (`strcpy` vào mảng 16 byte), heap overflow, use-after-free, format string (`printf(user_input)`). Biên dịch với `-fsanitize=address -g` → đọc báo cáo ASan. Biên dịch lại với `-fstack-protector-strong`, kiểm tra ASLR (`cat /proc/sys/kernel/randomize_va_space`, chạy nhiều lần in địa chỉ biến), NX (`checksec` hoặc `readelf -l`).

✅ **Tiêu chí đạt:** 4 báo cáo ASan đã chú thích dòng lỗi; bảng "biện pháp giảm thiểu → chặn được loại lỗi nào → không chặn được gì"; viết lại 4 chương trình an toàn (`strncpy`/`snprintf`, kiểm tra biên, gán `NULL` sau `free`, `printf("%s", s)`). Đoạn ngắn: vì sao Java/Rust tránh được phần lớn lớp lỗi này.

---

## A11 — Kiểm tra cấu hình TLS & chống brute force ⭐

🎯 §9, §15.5.

📝 **Đề bài:**

1. Chạy [`testssl.sh`](https://testssl.sh) vào nginx của bạn (Networking M10). Sửa đến khi: chỉ TLS 1.2/1.3, cipher suite có forward secrecy, HSTS, OCSP stapling (nếu dùng cert thật).
2. `POST /login`: rate limit theo username **và** theo IP; khoá mềm (backoff tăng dần) thay vì khoá cứng vĩnh viễn (tránh bị lợi dụng để DoS tài khoản người khác); thông báo lỗi giống nhau cho "sai user" và "sai mật khẩu".

✅ **Tiêu chí đạt:** báo cáo testssl trước/sau; test: 20 lần sai liên tiếp → bị chặn tạm thời, đăng nhập đúng của user khác từ IP khác vẫn được.

---

## A12 — Supply chain: dependency, secret, action pin ⭐⭐

🎯 §10, §15.15.

📝 **Đề bài:**

1. Thêm cố ý một dependency cũ có CVE nổi tiếng (vd. `log4j-core:2.14.1` trong project **lab**). Chạy `trivy fs .` và OWASP Dependency-Check → thấy CVE; nâng cấp → hết.
2. Commit một chuỗi giả dạng AWS access key vào nhánh thử → `gitleaks` pre-commit hook chặn; giải thích nếu secret **đã** lên remote thì phải làm gì (rotate trước, xoá lịch sử sau).
3. Workflow GitHub Actions: pin action theo SHA, `permissions:` tối thiểu ở mức job, không dùng `pull_request_target` với checkout code PR; Dependabot/Renovate tự mở PR.
4. `semgrep --config p/java` + 3 rule tự viết cho codebase của bạn (vd. cấm `th:utext`, cấm nối chuỗi trong `createQuery`, cấm `new Random()` trong package `security`).

✅ **Tiêu chí đạt:** CI fail ở mỗi trường hợp xấu và pass sau khi sửa; README mục "supply chain" liệt kê các kiểm soát đã có.

---

## A13 — Audit log, phát hiện & diễn tập sự cố ⭐⭐

🎯 §11, §15.12.

📝 **Đề bài:**

1. Audit log (JSON, tách riêng log ứng dụng) cho: đăng nhập thành công/thất bại, đổi mật khẩu, đổi quyền, truy cập dữ liệu nhạy cảm, lỗi phân quyền 403. Không ghi mật khẩu/token/PII thừa (masking).
2. Rule phát hiện (Prometheus alert hoặc Loki/ELK query): > 50 lần đăng nhập thất bại/5 phút từ 1 IP; 1 user nhận > 20 lỗi 403 liên tiếp (dấu hiệu dò IDOR).
3. Tabletop: kịch bản "access token admin bị lộ trên GitHub". Viết runbook: phát hiện → ngăn chặn (thu hồi, rotate) → điều tra (audit log cho biết token đã làm gì?) → khôi phục → postmortem.

✅ **Tiêu chí đạt:** test log không chứa chuỗi mật khẩu dùng trong test; chạy script giả lập tấn công → 2 alert fire; `docs/runbook-token-leak.md` trả lời được "token đó đã truy cập những gì trong 24h qua" bằng một query thật.

---

## A14 — Race condition: dùng mã giảm giá hai lần ⭐⭐

🎯 §15.14 (TOCTOU). Lỗ hổng logic không scanner nào tìm ra.

📝 **Đề bài:** `POST /coupons/{code}/redeem`: bản lỗi `if (!coupon.used) { apply(); coupon.used = true; save(); }`. Viết test 50 thread cùng redeem 1 mã → đếm số lần áp dụng thành công (> 1). Sửa bằng `UPDATE coupon SET used = true WHERE code = ? AND used = false` (kiểm tra số dòng) hoặc unique constraint trên `redemption(coupon_id)`. Áp dụng tương tự cho "rút tiền 2 lần", "mời bạn nhận thưởng".

✅ **Tiêu chí đạt:** test 50 thread chạy 100 lần, luôn đúng 1 lần thành công; liên hệ với M3 (bán vượt tồn kho) — cùng một lớp lỗi.

---

## A15 — Actuator & cấu hình production ⭐

🎯 §15.7.

📝 **Đề bài:** bật cố ý `management.endpoints.web.exposure.include=*` → thử `/actuator/env`, `/actuator/heapdump` (heap dump chứa secret dạng plaintext — tìm thử bằng `strings | grep`), `/actuator/loggers` (POST đổi log level). Sửa: chỉ expose `health,info,prometheus`, actuator chạy port riêng (`management.server.port`) không đi qua Ingress, `health` không `show-details` cho anonymous, tắt `server.error.include-stacktrace`.

✅ **Tiêu chí đạt:** test: `/actuator/env` → 404 trên port public; `/actuator/health` chỉ trả `{"status":"UP"}` cho anonymous; trang lỗi không lộ stacktrace hay tên class.

---

## A16 — Bảo mật trong bài System Design ✍️ ⭐

🎯 §12.

📝 **Đề bài:** lấy 3 design doc bạn đã viết ở [SystemDesign A20](SystemDesign-Exercises.md) (vd. Payment, Chat, Notification). Thêm mục "Security" mỗi bài ≤ 10 dòng: authN/authZ giữa các service (mTLS / JWT nội bộ), dữ liệu nhạy cảm & mã hoá, rate limit/chống lạm dụng, audit, mối đe doạ lớn nhất theo STRIDE.

✅ **Tiêu chí đạt:** đọc to mỗi mục trong < 2 phút (như trong phỏng vấn); mỗi mục có ít nhất 1 trade-off cụ thể (vd. mTLS service mesh vs JWT: chi phí vận hành vs độ chi tiết phân quyền).

---

# Phần B — Mốc `order-lab`

## M16 — Threat model + AuthN/AuthZ ⭐⭐

🎯 §2, §4, §15.2. Nên làm ngay sau M9 (trước khi hệ thống phình to).

📝 **Đề bài:**

- `docs/threat-model.md` cho `order-lab` theo A2 (DFD, STRIDE, top 5 + biện pháp + cách kiểm chứng). Cập nhật lại sau mỗi mốc lớn.
- `order-service` là OAuth2 resource server (Keycloak, A6). Role: `CUSTOMER`, `STAFF`, `ADMIN`.
- Phân quyền mức đối tượng: khách chỉ đọc/huỷ đơn của mình; `STAFF` đọc mọi đơn nhưng không đổi giá; `ADMIN` đổi giá. Service-to-service (`order` → `payment-mock`) dùng client credentials.

✅ **Tiêu chí đạt:** ma trận test **role × endpoint × (của mình / của người khác)** tự động, mọi ô đúng kỳ vọng (dùng `@ParameterizedTest`); 8 test JWT ở A5 chạy trên `order-service`; IDOR `GET /orders/{id}` trả 404 cho đơn người khác.

## M17 — Test lỗ hổng & hardening ⭐⭐

🎯 §7, §15. Tiếp từ M16.

📝 **Đề bài:** áp dụng A8, A9, A14, A15 vào `order-lab`: kiểm tra từng endpoint với 8 lỗ hổng (endpoint nào không áp dụng thì ghi lý do), mass assignment ở `PUT /customers/me`, race condition ở Idempotency-Key và stock (liên hệ M3, M6), header bảo mật, actuator.

✅ **Tiêu chí đạt:** ZAP active scan vào `order-lab` (môi trường của bạn) không còn High/Medium chưa xử lý (hoặc có ghi chú chấp nhận rủi ro); checklist §15.18 tự chấm từng dòng kèm bằng chứng (link test / config).

## M18 — DevSecOps trong pipeline ⭐⭐

🎯 §10. Ghép với DevOps M14 và A20 của DevOps.

📝 **Đề bài:** pipeline của `order-lab` thêm: `gitleaks`, `semgrep` (rule ở A12), `trivy` (fs + image), SBOM, `cosign sign`, ZAP baseline scan vào staging sau mỗi deploy. Cluster chỉ chạy image đã ký. Secret lấy từ Vault/External Secrets — không có trong repo gitops.

✅ **Tiêu chí đạt:** 4 PR "xấu" (secret giả, dependency có CVE critical, code có `th:utext`, image không ký) đều bị chặn ở đúng bước; thời gian pipeline tăng thêm < 3 phút; báo cáo ZAP staging lưu làm artifact.
