# Bài tập thực hành — Cloud (AWS & Google Cloud)

Bài tập đi kèm [`Cloud.md`](Cloud.md). Quy ước chung (🎯 📝 ✅ 💡 🧠 🚀, độ khó ⭐) xem [`Labs-OrderLab.md`](Labs-OrderLab.md#-quy-ước-chung-cho-mọi-bài).

- **Phần A** — mini project theo chương. Bảng lab ở `Cloud.md` §21.1 được chi tiết hoá ở đây (ghi chú "↔ lab §21.1 #n").
- **Phần B** — mốc M19–M20 của [`order-lab`](Labs-OrderLab.md).

Mỗi bài có nhãn chi phí:

| Nhãn | Ý nghĩa |
| :--- | :--- |
| 🏠 **Local** | Chạy hoàn toàn trên máy: DynamoDB Local, MinIO (S3 API), ElasticMQ (SQS API), `gcloud` emulator (Pub/Sub, Firestore), `fake-gcs-server`, LocalStack (kiểm tra điều khoản bản miễn phí hiện hành trước khi dùng). **0 đồng.** |
| ☁️ **Free tier** | Cần tài khoản cloud, nằm trong free tier/credit nếu xoá ngay sau bài. |
| 💸 **Có phí nhỏ** | Vài nghìn – vài chục nghìn đồng nếu xoá trong ngày (NAT Gateway, RDS Multi-AZ, Load Balancer…). |

> ⚠️ **Trước bài đầu tiên:** tạo account/project riêng cho lab, bật MFA, **đặt budget alert** (vd. 5 USD) và kiểm tra email cảnh báo thật sự tới. Mọi tài nguyên tạo bằng Terraform để `terraform destroy` được. Cuối mỗi bài chạy script kiểm tra "còn gì đang chạy không".

### Bảng tiến độ

| # | Bài | Chương | Chi phí | Độ khó | Xong |
|---|---|---|---|---|---|
| A1 | Phân loại trách nhiệm & phạm vi tài nguyên | §1–2 | ✍️ | ⭐ | ☐ |
| A2 | Account lab an toàn + budget alert | §3.1 | ☁️ | ⭐ | ☐ |
| A3 | IAM tối thiểu cho một bucket + workload identity | §3.2–3.3 | ☁️ | ⭐⭐ | ☐ |
| A4 | Metadata endpoint & SSRF: IMDSv1 vs IMDSv2 | §3.4 | ☁️ | ⭐ | ☐ |
| A5 | VM tự phục hồi: launch template + autoscaling group | §4 | ☁️💸 | ⭐⭐ | ☐ |
| A6 | Cùng app trên Cloud Run, Lambda, ECS Fargate | §5 | ☁️💸 | ⭐⭐⭐ | ☐ |
| A7 | Object storage: presigned URL, lifecycle, chặn public | §6 | 🏠☁️ | ⭐⭐ | ☐ |
| A8 | DynamoDB single-table cho `order-lab` | §7.3 | 🏠 | ⭐⭐ | ☐ |
| A9 | DB managed: failover dưới tải | §7.2 | 💸 | ⭐⭐ | ☐ |
| A10 | VPC 3 tầng bằng Terraform trên 2 cloud | §8.1, §13 | ☁️💸 | ⭐⭐⭐ | ☐ |
| A11 | Load balancer + CDN + WAF | §8.2–8.3 | 💸 | ⭐⭐ | ☐ |
| A12 | Fan-out sự kiện SNS→SQS và Pub/Sub có DLQ | §9 | 🏠☁️ | ⭐⭐ | ☐ |
| A13 | Observability: log JSON + trace lên cloud | §11 | ☁️ | ⭐⭐ | ☐ |
| A14 | KMS envelope encryption & Secret Manager | §12 | ☁️ | ⭐⭐ | ☐ |
| A15 | Terraform: module, remote state, plan trong PR, drift | §13 | ☁️ | ⭐⭐ | ☐ |
| A16 | CI/CD bằng OIDC, không secret dài hạn | §14 | ☁️ | ⭐⭐ | ☐ |
| A17 | Tính tiền trước khi xây | §16 | ✍️ | ⭐ | ☐ |
| A18 | ADR chọn nhà cung cấp | §18 | ✍️ | ⭐ | ☐ |
| M19–M20 | Mốc `order-lab` | §13–16, 19 | | | ☐ |

---

# Phần A — Bài tập theo chương

## A1 — Phân loại trách nhiệm & phạm vi tài nguyên ✍️ ⭐

🎯 §1.2, §2.2.

📝 **Đề bài:**

1. Với 8 sự cố sau, ai chịu trách nhiệm (bạn / nhà cung cấp) khi chạy trên EC2, trên ECS Fargate, trên Lambda: OS chưa vá CVE; bucket để public; JVM có CVE; ổ cứng vật lý hỏng; IAM role quá rộng; mất điện DC; DB không bật backup; TLS cert hết hạn trên ALB do bạn import.
2. Phân loại **zonal / regional / global** trên cả AWS và GCP: VM, persistent disk/EBS, subnet, VPC, bucket, load balancer HTTP(S), IAM role, Cloud SQL/RDS instance, image/AMI.

✅ **Tiêu chí đạt:** 2 bảng; với mỗi ô khác nhau giữa AWS và GCP, ghi một hệ quả thiết kế (vd. subnet AWS là zonal → mỗi AZ một subnet; VPC GCP là global → một VPC nhiều region).

<details>
<summary>💡 Gợi ý phần 2</summary>

VPC: AWS regional / GCP global. Subnet: AWS zonal / GCP regional. EBS & persistent disk: zonal (GCP có regional PD). Bucket: regional/multi-region ở cả hai. LB HTTP(S): ALB regional / GCP external Application LB global. IAM: global ở cả hai.
</details>

---

## A2 — Account lab an toàn + budget alert ☁️ ⭐

🎯 §3.1. ↔ lab §21.1 #1.

📝 **Đề bài:** AWS: tạo account riêng (hoặc qua Organizations), khoá root (MFA, không access key), dùng IAM Identity Center để login CLI (`aws sso login`). GCP: project `lab-<tên>`, billing budget + alert 50/90/100%. Cả hai: script `nuke-check.sh` liệt kê tài nguyên đang chạy có tính phí (EC2, NAT GW, ELB, RDS, EIP chưa gắn / Compute, Cloud SQL, LB, IP tĩnh).

✅ **Tiêu chí đạt:** không có access key dài hạn nào trên máy (`~/.aws/credentials` trống); email budget alert test đã nhận; `nuke-check.sh` chạy cuối mỗi bài in ra "0 tài nguyên".

---

## A3 — IAM tối thiểu cho một bucket + workload identity ☁️ ⭐⭐

🎯 §3.2–3.3. ↔ lab §21.1 #4.

📝 **Đề bài:**

1. Policy chỉ cho `s3:GetObject`, `s3:PutObject` trên `arn:aws:s3:::lab-bucket/uploads/*` và `s3:ListBucket` có `Condition` prefix `uploads/`. Dùng **IAM Policy Simulator** hoặc `aws iam simulate-principal-policy` kiểm tra 6 hành động (3 được, 3 bị từ chối).
2. GCP: bind `roles/storage.objectUser` cho service account **tại bucket**, không phải tại project (§3.2 có ví dụ). Dùng `gcloud storage` với impersonation để thử.
3. App Spring Boot chạy trên EC2 (instance profile) / Cloud Run (service account gắn sẵn) đọc ghi bucket **không có key** trong code hay env.

✅ **Tiêu chí đạt:** bảng 6 hành động × kết quả mong đợi/thực tế; `grep -rE 'AKIA|private_key' .` trên repo không ra gì; thử ghi ra ngoài prefix `uploads/` → `AccessDenied`.

🧠 Vì sao `"Resource": "*"` trong policy là cờ đỏ khi review? Explicit deny thắng allow trong trường hợp nào?

---

## A4 — Metadata endpoint & SSRF: IMDSv1 vs IMDSv2 ☁️ ⭐

🎯 §3.4. Nối với [Security A8 #6](Security-Exercises.md).

📝 **Đề bài:** EC2 t3.micro chạy app có endpoint SSRF cố ý (từ Security A8, profile `lab`, chỉ mở cho IP của bạn qua security group). Lần 1 bật IMDSv1: gọi endpoint SSRF tới `http://169.254.169.254/latest/meta-data/iam/security-credentials/` → thấy được tên role (dừng ở đây, không cần lấy credential). Lần 2 bắt buộc IMDSv2 (`HttpTokens=required`, `HttpPutResponseHopLimit=1`) → cùng request thất bại vì thiếu token `PUT`.

✅ **Tiêu chí đạt:** ảnh/log 2 lần; giải thích vì sao IMDSv2 chặn được SSRF dạng GET đơn giản; bật cấu hình bắt buộc IMDSv2 ở mức account (`ec2 modify-instance-metadata-defaults`) hoặc trong Terraform. Xoá instance ngay sau bài.

---

## A5 — VM tự phục hồi: launch template + autoscaling group ☁️💸 ⭐⭐

🎯 §4.

📝 **Đề bài:** launch template với user data cài JRE + chạy app (hoặc chạy container), ASG min 2 / max 4 trải 2 AZ, health check của ALB. Terminate tay 1 instance → ASG tạo lại. Target tracking CPU 50% → k6 tăng tải → scale out. GCP: managed instance group + autohealing tương đương.

✅ **Tiêu chí đạt:** thời gian từ khi terminate đến khi instance mới healthy (ghi số); số instance theo thời gian khi tải tăng/giảm. Giải thích vì sao VM phải **stateless** để làm được điều này (nối SystemDesign A1).

🚀 Thử Spot instance trong ASG mixed instances; bắt tín hiệu spot interruption 2 phút.

---

## A6 — Cùng app trên Cloud Run, Lambda, ECS Fargate ☁️💸 ⭐⭐⭐

🎯 §5. ↔ lab §21.1 #3.

📝 **Đề bài:** deploy **cùng một** service Spring Boot (1 endpoint đọc Postgres/hoặc trả JSON tĩnh) lên:

1. Cloud Run (container, `--concurrency 80`, min instance 0 rồi 1).
2. Lambda (container image hoặc `aws-serverless-java-container`), bật **SnapStart**.
3. ECS Fargate + ALB.

Đo: cold start (request đầu sau khi idle 15 phút), p99 warm dưới k6 50 VU, số dòng IaC, thời gian setup, chi phí ước tính cho 1 triệu request/tháng.

✅ **Tiêu chí đạt:** bảng 3 nền tảng × 5 chỉ số; giải thích khác biệt mô hình đồng thời §5.3 (1 request/instance của Lambda vs nhiều request/instance của Cloud Run) **bằng số liệu**: số instance/environment đồng thời khi 50 VU; tác động tới DB connection pool.

🧠 Khi nào bạn chọn Fargate thay vì Cloud Run/Lambda cho service Spring Boot?

---

## A7 — Object storage: presigned URL, lifecycle, chặn public 🏠☁️ ⭐⭐

🎯 §6. ↔ lab §21.1 #5.

📝 **Đề bài:**

1. 🏠 MinIO (S3 API): app sinh **presigned PUT URL** hết hạn 5 phút; client upload file 1GB thẳng lên bucket (multipart). App chỉ nhận callback/đọc metadata.
2. ☁️ Trên S3 và GCS thật: bật Block Public Access / Public Access Prevention, versioning, lifecycle (sau 30 ngày → lớp rẻ hơn, sau 365 ngày xoá; xoá phiên bản cũ sau 7 ngày). Thử đặt object public → bị chặn.
3. Upload trùng tên khi bật versioning, khôi phục phiên bản cũ.

✅ **Tiêu chí đạt:** heap của app không tăng khi upload 1GB (đo bằng metric JVM); URL hết hạn → `403`; policy public bị từ chối; lifecycle rule hiển thị đúng trong console/CLI.

---

## A8 — DynamoDB single-table cho `order-lab` 🏠 ⭐⭐

🎯 §7.3. Thiết kế từ access pattern, không từ entity.

📝 **Đề bài:** dùng **DynamoDB Local** (`amazon/dynamodb-local`). Access pattern của `order-lab`:

1. Lấy đơn theo `orderId`. 2. Lấy các đơn của 1 khách, mới nhất trước, phân trang. 3. Lấy các món trong 1 đơn. 4. Lấy đơn `PENDING` quá 15 phút (cho job quét). 5. Lấy sản phẩm theo `sku`.

Thiết kế 1 bảng (`PK`, `SK`, GSI1, GSI2…), viết dữ liệu mẫu, viết query cho từng pattern **không dùng Scan**. Trừ tồn kho bằng `UpdateItem` với `ConditionExpression stock >= :q`; tạo đơn nhiều món bằng `TransactWriteItems`.

✅ **Tiêu chí đạt:** bảng access pattern → key/index → câu lệnh; test tích hợp (Testcontainers `GenericContainer` DynamoDB Local) cho 5 pattern + test bán vượt tồn kho như [Database M3](Database-Exercises.md) (200 thread, stock 10 → đúng 10 thành công). Đoạn so sánh: điều gì dễ hơn / khó hơn so với Postgres.

🧠 Hot partition xảy ra khi nào với pattern 4 (`status = PENDING`)? Sửa bằng write sharding thế nào?

---

## A9 — DB managed: failover dưới tải 💸 ⭐⭐

🎯 §7.2. ↔ lab §21.1 #8.

📝 **Đề bài:** RDS PostgreSQL Multi-AZ (class nhỏ nhất) hoặc Cloud SQL HA. App chạy trên VM cùng VPC, k6 ghi liên tục. Kích hoạt failover (`aws rds reboot-db-instance --force-failover` / `gcloud sql instances failover`). Đo thời gian lỗi. Sau đó chỉnh: HikariCP `connectionTimeout`, `maxLifetime`, validation; JVM DNS TTL (Networking A7); retry cho thao tác idempotent → đo lại.

✅ **Tiêu chí đạt:** biểu đồ lỗi theo giây lần 1 và lần 2; thời gian lỗi lần 2 ngắn hơn rõ rệt; ghi RTO/RPO đo được so với cam kết của nhà cung cấp. **Xoá instance trong ngày.**

---

## A10 — VPC 3 tầng bằng Terraform trên 2 cloud ☁️💸 ⭐⭐⭐

🎯 §8.1, §13. ↔ lab §21.1 #2. Dùng bài tính CIDR ở [Networking A2](Networking-Exercises.md).

📝 **Đề bài:** Terraform module `network` cho AWS (VPC, 2 AZ × public/app/db subnet, IGW, 1 NAT GW, route table, security group app → db 5432 theo **SG reference**, VPC endpoint gateway cho S3) và GCP (VPC custom mode, subnet theo region, Cloud NAT, firewall rule theo service account/tag, Private Google Access).

✅ **Tiêu chí đạt:** `terraform destroy && terraform apply` ra hạ tầng giống hệt (plan sau apply = "No changes"); DB/VM tầng app không có IP public nhưng ra internet được qua NAT; VM ở public subnet không kết nối được DB (kiểm tra bằng `nc -zv`); bảng đối chiếu tài nguyên AWS ↔ GCP do bạn tự điền. Tính chi phí NAT Gateway/tháng nếu quên xoá.

---

## A11 — Load balancer + CDN + WAF 💸 ⭐⭐

🎯 §8.2–8.3.

📝 **Đề bài:** ALB (hoặc GCP Application LB) trước 2 instance: path routing `/api/*` → app, `/static/*` → bucket qua CloudFront/Cloud CDN. Header `Cache-Control` đúng; đo cache hit ratio. WAF (AWS WAF / Cloud Armor): rate-based rule 100 req/5 phút/IP, managed rule set SQLi; thử bằng payload của Security A8 #1 **vào chính app của bạn**.

✅ **Tiêu chí đạt:** `curl -I` thấy header cache HIT ở lần 2; WAF chặn (403) payload SQLi và chặn khi vượt rate; log WAF ghi lại rule đã khớp. Xoá LB/CDN cuối bài.

---

## A12 — Fan-out sự kiện SNS→SQS và Pub/Sub có DLQ 🏠☁️ ⭐⭐

🎯 §9. ↔ lab §21.1 #6.

📝 **Đề bài:** 🏠 trước với ElasticMQ/LocalStack và Pub/Sub emulator, ☁️ sau trên thật:

- AWS: SNS topic `order-events` → 2 SQS queue (`email`, `analytics`), mỗi queue có DLQ `maxReceiveCount=3`, visibility timeout > thời gian xử lý.
- GCP: topic → 2 subscription (pull), dead-letter topic `max_delivery_attempts=5`, thử `enable_message_ordering` với ordering key.
- Consumer idempotent (bảng `processed_message`), gửi trùng message cố ý.

✅ **Tiêu chí đạt:** message lỗi vĩnh viễn vào DLQ sau đúng số lần; gửi trùng 100 message → 0 bản ghi trùng; bảng so sánh mô hình: SQS (pull, visibility timeout) vs Pub/Sub (ack deadline, push/pull) vs Kafka (offset) — nối SystemDesign A4.

---

## A13 — Observability: log JSON + trace lên cloud ☁️ ⭐⭐

🎯 §11. ↔ lab §21.1 #9.

📝 **Đề bài:** app chạy trên Cloud Run (hoặc ECS) với OpenTelemetry Java agent → Cloud Trace / X-Ray; log JSON (structured logging của Boot 3.4+) có trường trace id đúng format mà Cloud Logging / CloudWatch nhận ra để liên kết với trace. Tạo metric từ log (log-based metric) đếm lỗi `5xx` và alert.

✅ **Tiêu chí đạt:** từ 1 trace chậm trên console → click ra đúng log của request đó; alert email khi tạo 20 lỗi 5xx; ghi chi phí ingest log ước tính cho 10GB/ngày (một khoản "chi phí ẩn" §16.2).

---

## A14 — KMS envelope encryption & Secret Manager ☁️ ⭐⭐

🎯 §12. Phiên bản cloud của [Security A7](Security-Exercises.md).

📝 **Đề bài:** (1) Dùng KMS `GenerateDataKey` (AWS) / Cloud KMS để mã hoá trường dữ liệu theo envelope: lưu `encrypted_data_key` cạnh ciphertext. Bật rotation key; giải mã dữ liệu cũ sau rotation vẫn được. (2) Mật khẩu DB lưu ở Secrets Manager / Secret Manager, app đọc lúc khởi động qua Spring Cloud AWS/GCP; quyền IAM chỉ đọc **đúng** secret đó. (3) CloudTrail / Cloud Audit Logs: tìm sự kiện app đọc secret.

✅ **Tiêu chí đạt:** test giải mã sau rotation; không có mật khẩu DB trong env/manifest/repo; query audit log ra được dòng `GetSecretValue`/`AccessSecretVersion` của app.

---

## A15 — Terraform: module, remote state, plan trong PR, drift ☁️ ⭐⭐

🎯 §13.

📝 **Đề bài:** cấu trúc `terraform/modules/{network,service,db}` + `envs/{dev,prod}`. Remote state: S3 + khoá (DynamoDB, hoặc S3 native locking `use_lockfile = true` ở Terraform bản mới) / GCS backend. PR chạy `terraform fmt -check`, `validate`, `tflint`, `checkov`/`trivy config`, `plan` và comment plan vào PR; chỉ `main` mới `apply`. Tạo **drift**: sửa tay security group trên console → job hằng ngày `plan -detailed-exitcode` phát hiện.

✅ **Tiêu chí đạt:** 2 người (hoặc 2 terminal) `apply` cùng lúc → 1 bị khoá chờ; PR thêm bucket public bị `checkov` chặn; job drift báo exit code 2 kèm diff.

---

## A16 — CI/CD bằng OIDC, không secret dài hạn ☁️ ⭐⭐

🎯 §14, §3.3. ↔ lab §21.1 #7.

📝 **Đề bài:** GitHub Actions → AWS bằng OIDC (`aws-actions/configure-aws-credentials`, role có trust policy giới hạn `sub` = `repo:<you>/order-lab:ref:refs/heads/main`) và → GCP bằng Workload Identity Federation (`google-github-actions/auth`, attribute condition theo repo/branch).

✅ **Tiêu chí đạt:** repo không có secret cloud nào; workflow trên nhánh khác `main` thử assume role → bị từ chối (ghi lại thông báo lỗi); quyền role chỉ đủ deploy (push image + update service), không tạo được IAM.

---

## A17 — Tính tiền trước khi xây ✍️ ⭐

🎯 §16.

📝 **Đề bài:** dùng AWS Pricing Calculator và Google Cloud Pricing Calculator ước tính chi phí/tháng cho kiến trúc §19 với tải: 50 request/s trung bình, 2 instance app, Postgres 2 vCPU HA, 100GB object storage, 1TB egress, log 5GB/ngày. Sau đó trả lời:

1. Khoản nào lớn nhất? Có khoản "ẩn" nào bạn không nghĩ tới (NAT data processing, cross-AZ traffic, log ingest, IP public IPv4)?
2. Đổi sang Savings Plan/CUD 1 năm tiết kiệm bao nhiêu?
3. Thay NAT Gateway bằng VPC endpoint cho S3/ECR giảm được bao nhiêu nếu 80% traffic ra là tới S3/ECR?

✅ **Tiêu chí đạt:** bảng chi phí 2 cloud (link ước tính đính kèm); 3 câu trả lời có số; 3 đề xuất FinOps theo §16.3 xếp theo tiền tiết kiệm/công sức.

---

## A18 — ADR chọn nhà cung cấp ✍️ ⭐

🎯 §18.

📝 **Đề bài:** viết `docs/adr/00X-cloud-provider.md` cho một bối cảnh giả định (vd. startup 8 người ở Việt Nam, khách chủ yếu Đông Nam Á, team quen Spring Boot + Postgres, cần Kafka, ngân sách hạ tầng 1.500 USD/tháng). Theo quy trình §18.3: tiêu chí có trọng số → chấm điểm AWS/GCP/Azure → quyết định → hệ quả → điều kiện để xem xét lại. Có mục "Multi-cloud: không — vì sao" hoặc "có — cho phần nào".

✅ **Tiêu chí đạt:** ADR ≤ 2 trang; mỗi điểm số có dẫn chứng (latency đo được từ HN tới region, giá dịch vụ, dịch vụ managed có sẵn). **Kiểm tra lại giá và region tại thời điểm viết** — đừng dùng số liệu nhớ.

---

# Phần B — Mốc `order-lab`

## M19 — IaC + deploy lên cloud (AWS **hoặc** GCP) ☁️💸 ⭐⭐⭐

🎯 §13, §14, §19. Tiếp từ DevOps M14. Chọn **một** cloud cho mốc này, cloud còn lại làm 🚀.

📝 **Đề bài:** dựng kiến trúc tham chiếu §19.1 (AWS) hoặc §19.2 (GCP) cho `order-lab` bằng Terraform (module ở A15):

- Network (A10), DB managed HA (Postgres), Redis managed (ElastiCache / Memorystore — hoặc chạy tạm trong container nếu muốn tiết kiệm), Kafka → thay bằng dịch vụ queue của cloud **hoặc** giữ Kafka managed (MSK Serverless / Managed Kafka) — viết ADR cho lựa chọn.
- Compute: ECS Fargate/EKS hoặc Cloud Run/GKE Autopilot. Ảnh lấy từ ECR/Artifact Registry, đã ký (Security M18).
- Secret: Secrets Manager/Secret Manager (A14). Deploy từ GitHub Actions bằng OIDC (A16).
- Domain + TLS do cloud quản lý; WAF rate limit cơ bản (A11).

✅ **Tiêu chí đạt:** từ repo sạch: `terraform apply` + merge một PR → hệ thống chạy, k6 smoke xanh qua domain HTTPS; không secret dài hạn nào tồn tại; `terraform destroy` xoá sạch (chạy `nuke-check.sh` của A2); ghi lại tổng chi phí thực tế của mốc này từ billing.

## M20 — DR drill + FinOps 💸 ⭐⭐

🎯 §15, §16. Tiếp từ M19.

📝 **Đề bài:**

1. Đặt mục tiêu RTO/RPO cho `order-lab` (dùng SystemDesign A15). Chiến lược: backup & restore sang region khác (hoặc pilot light).
2. **Diễn tập:** giả sử region chính mất. Restore DB từ snapshot/PITR sang region phụ, dựng lại compute bằng cùng Terraform với biến region khác, chuyển DNS. Bấm giờ từng bước.
3. **FinOps:** bật tag bắt buộc (`project`, `env`, `owner`) bằng policy; đọc billing export (Cost and Usage Report / BigQuery billing export), tìm 3 khoản tốn nhất (↔ lab §21.1 #10); áp dụng ít nhất 1 tối ưu và đo lại.

✅ **Tiêu chí đạt:** `docs/dr-drill.md` với timeline thực tế; RTO/RPO đo được so với mục tiêu (nếu trượt, ghi nguyên nhân + action item như một postmortem); dữ liệu sau restore khớp `verify.sql` của M21 tại thời điểm snapshot; báo cáo chi phí trước/sau tối ưu.
