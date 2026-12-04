# Cloud cho Backend Engineer — AWS, Google Cloud & so sánh các nhà cung cấp

> 🏋️ **Bài tập thực hành:** [`Cloud-Exercises.md`](Cloud-Exercises.md) — mini project theo từng chương + mốc lab xuyên suốt [`order-lab`](Labs-OrderLab.md). Đọc xong chương nào, làm bài của chương đó ngay.

Tài liệu ôn tập **điện toán đám mây** dành cho Backend/Java engineer: từ khái niệm nền (mô hình dịch vụ, trách nhiệm chia sẻ, region/zone, IAM) → các nhóm dịch vụ cốt lõi (compute, container/serverless, storage, database, mạng, messaging, observability, bảo mật) trình bày **song song AWS và Google Cloud** → vận hành (IaC, CI/CD, độ tin cậy & DR, chi phí) → **bảng so sánh AWS / Google Cloud / Azure**, kiến trúc tham chiếu, câu hỏi phỏng vấn và lộ trình thực hành.

> 💡 **Tài liệu liên quan**:
> - [`Networking.md`](Networking.md): mục 11.1 — VPC trên AWS (subnet, Security Group, NACL, NAT, VPC Endpoint). Tài liệu này mở rộng sang **VPC của Google Cloud** và so sánh.
> - [`DevOps.md`](DevOps.md): Docker, Kubernetes, CI/CD, GitOps — tài liệu này chỉ nói phần **dịch vụ managed của cloud** (EKS/GKE, ECR/Artifact Registry, OIDC từ CI).
> - [`SystemDesign.md`](SystemDesign.md): load balancing, cache, message queue, database NoSQL, observability — các khái niệm nền mà dịch vụ cloud hiện thực hoá.
> - [`Database.md`](Database.md): replication, isolation, sharding — nền tảng để hiểu Aurora, Spanner, DynamoDB.
> - [`security-architecture-vi.md`](security-architecture-vi.md): least privilege, SSRF tới metadata endpoint, quản lý secret.

> ⏳ **Lưu ý về thời điểm**: thông tin dịch vụ cập nhật tới **11/2026**. Cloud thay đổi rất nhanh (dịch vụ đổi tên, ngừng nhận khách mới, giá thay đổi). Mọi **con số giá** trong tài liệu chỉ để minh hoạ bậc độ lớn — luôn kiểm tra trang giá chính thức trước khi ra quyết định.

## 📖 Cách đọc tài liệu này

Mỗi chương viết theo mạch **Bài toán → Cách giải → Áp dụng**, giống `DevOps.md`:

| Ký hiệu | Ý nghĩa |
| :--- | :--- |
| 🎯 **Bài toán** | Vấn đề thực tế cần giải quyết — vì sao dịch vụ này tồn tại |
| ❌ **Cách ngây thơ** | Cách làm "tự nhiên nhất" và lý do nó không đủ |
| 💡 **Ý tưởng giải** | Nguyên lý cốt lõi |
| ⚖️ **AWS vs Google Cloud** | Bảng đối chiếu dịch vụ tương đương và khác biệt quan trọng |
| ✅ **Vì sao chọn** | Chọn phương án nào, trong điều kiện nào |
| 🛠 **Áp dụng** | Dùng vào công việc / thiết kế / debug thế nào |
| 🧠 **Tự kiểm tra** | Câu hỏi "tại sao" để tự đánh giá (bấm để xem đáp án) |

### 🗺 Chuỗi bài toán: từ "thuê một cái máy" đến hệ thống production trên cloud

```
 Không muốn mua server, chờ 3 tháng, trả tiền cả khi không dùng               → cloud, mô hình dịch vụ, trách nhiệm chia sẻ (1)
 Người dùng ở nhiều nơi, một datacenter cháy là sập                            → region, zone, edge (2)
 Hàng chục team, hàng trăm tài nguyên: ai được làm gì, tiền ai trả             → account/project, IAM, workload identity (3)
 Chạy code                                                                       → VM (4) → container / serverless (5)
 Lưu file, đĩa, dữ liệu có cấu trúc                                             → object/block/file storage (6), database managed (7)
 Các thành phần nói chuyện riêng tư, an toàn, nhận traffic toàn cầu            → VPC, firewall, load balancer, CDN, DNS (8)
 Tách rời service, xử lý bất đồng bộ, điều phối luồng                          → queue, pub/sub, event bus, workflow (9)
 Phân tích dữ liệu lớn, dùng AI                                                 → warehouse, pipeline, nền tảng AI (10)
 Biết hệ thống đang khoẻ hay ốm                                                 → logging, metrics, tracing (11)
 Khoá, secret, tấn công từ Internet, cấu hình sai                               → KMS, secret manager, WAF, phát hiện mối đe doạ (12)
 Hạ tầng phải tái tạo được, review được như code                               → IaC: Terraform, CloudFormation/CDK, Infra Manager (13)
 Build, đóng gói, deploy tự động không cầm key dài hạn                          → CI/CD trên cloud, OIDC (14)
 Một zone/region sập, xoá nhầm dữ liệu                                          → HA, DR, RPO/RTO, Well-Architected (15)
 Hoá đơn cuối tháng gấp 3 dự kiến                                              → FinOps (16)
 Chọn AWS, Google Cloud hay Azure? Có nên multi-cloud?                         → so sánh & quyết định (17, 18)
```

---

## Mục lục

**Phần I — Nền tảng**

1. [Cloud là gì: mô hình dịch vụ & trách nhiệm chia sẻ](#1-cloud-là-gì-mô-hình-dịch-vụ--trách-nhiệm-chia-sẻ)
2. [Hạ tầng toàn cầu: Region, Zone, Edge](#2-hạ-tầng-toàn-cầu-region-zone-edge)
3. [Tổ chức tài nguyên & IAM](#3-tổ-chức-tài-nguyên--iam)

**Phần II — Dịch vụ cốt lõi (AWS song song Google Cloud)**

4. [Compute: máy ảo](#4-compute-máy-ảo)
5. [Container & Serverless](#5-container--serverless)
6. [Storage: object, block, file](#6-storage-object-block-file)
7. [Database managed](#7-database-managed)
8. [Networking trên cloud: VPC, firewall, load balancer, CDN, DNS](#8-networking-trên-cloud-vpc-firewall-load-balancer-cdn-dns)
9. [Messaging, sự kiện & điều phối](#9-messaging-sự-kiện--điều-phối)
10. [Dữ liệu lớn, phân tích & AI](#10-dữ-liệu-lớn-phân-tích--ai)
11. [Observability](#11-observability)
12. [Bảo mật trên cloud](#12-bảo-mật-trên-cloud)

**Phần III — Vận hành**

13. [Infrastructure as Code (IaC)](#13-infrastructure-as-code-iac)
14. [CI/CD trên cloud](#14-cicd-trên-cloud)
15. [Độ tin cậy, High Availability & Disaster Recovery](#15-độ-tin-cậy-high-availability--disaster-recovery)
16. [Chi phí & FinOps](#16-chi-phí--finops)

**Phần IV — So sánh & tổng hợp**

17. [Bảng ánh xạ dịch vụ AWS ↔ Google Cloud ↔ Azure](#17-bảng-ánh-xạ-dịch-vụ-aws--google-cloud--azure)
18. [So sánh tổng thể & cách lựa chọn](#18-so-sánh-tổng-thể--cách-lựa-chọn)
19. [Kiến trúc tham chiếu: một service Spring Boot trên AWS và trên Google Cloud](#19-kiến-trúc-tham-chiếu-một-service-spring-boot-trên-aws-và-trên-google-cloud)
20. [Câu hỏi phỏng vấn](#20-câu-hỏi-phỏng-vấn)
21. [Lộ trình thực hành, chứng chỉ & tài nguyên](#21-lộ-trình-thực-hành-chứng-chỉ--tài-nguyên)

---

# Phần I — Nền tảng

## 1. Cloud là gì: mô hình dịch vụ & trách nhiệm chia sẻ

> 🎯 **Bài toán:** Tự vận hành datacenter nghĩa là mua phần cứng trước (CapEx), dự đoán tải cho 3 năm, chờ hàng tuần để có server mới, và trả tiền cho máy chạy không tải lúc 3h sáng.
>
> 💡 **Ý tưởng:** Thuê tài nguyên tính toán **theo nhu cầu, qua API, trả theo mức dùng** (OpEx). Năm đặc tính theo định nghĩa NIST: **on-demand self-service**, **truy cập qua mạng**, **gộp tài nguyên (multi-tenant)**, **co giãn nhanh (elasticity)**, **đo lường theo mức dùng (measured service)**.

### 1.1. Mô hình dịch vụ: IaaS → PaaS → Serverless → SaaS

```
               Bạn quản lý ▓▓▓   Nhà cung cấp quản lý ░░░

                On-prem   IaaS (EC2/   CaaS (EKS/GKE,  PaaS / Serverless      SaaS
                          Compute Eng) ECS, Fargate)   (Cloud Run, Lambda)   (Gmail, Salesforce)
 Ứng dụng        ▓▓▓        ▓▓▓          ▓▓▓              ▓▓▓                   ░░░
 Dữ liệu         ▓▓▓        ▓▓▓          ▓▓▓              ▓▓▓                   ░░░
 Runtime         ▓▓▓        ▓▓▓          ▓▓▓ (image)      ░░░ (hoặc image)      ░░░
 Container orch. ▓▓▓        ▓▓▓          ░░░/▓▓▓          ░░░                   ░░░
 OS              ▓▓▓        ▓▓▓          ░░░ (Fargate)    ░░░                   ░░░
 Ảo hoá, server  ▓▓▓        ░░░          ░░░              ░░░                   ░░░
 Mạng, DC vật lý ▓▓▓        ░░░          ░░░              ░░░                   ░░░
```

| Mô hình | Bạn nhận được | Đổi lại mất gì | Ví dụ AWS | Ví dụ Google Cloud |
|---|---|---|---|---|
| **IaaS** | Toàn quyền OS, mọi phần mềm | Tự vá OS, tự scale, tự HA | EC2, EBS, VPC | Compute Engine, Persistent Disk, VPC |
| **CaaS** | Chạy container, orchestration managed | Vẫn phải hiểu K8s/ECS | ECS, EKS, Fargate | GKE (Standard/Autopilot) |
| **PaaS / Serverless** | Chỉ đưa code/image, tự scale (kể cả về 0), trả theo request | Giới hạn runtime, cold start, lock-in API | Lambda, Elastic Beanstalk | Cloud Run, Cloud Run functions, App Engine |
| **Managed service (BaaS)** | DB, queue, cache... không phải vận hành | Ít tuỳ biến, giá cao hơn tự dựng | RDS, DynamoDB, SQS | Cloud SQL, Firestore, Pub/Sub |

✅ **Nguyên tắc chung cho backend**: đi **càng lên cao càng tốt** cho đến khi gặp giới hạn thật sự (chi phí ở quy mô lớn, yêu cầu runtime đặc biệt, cần kiểm soát mạng/OS). Thời gian kỹ sư đắt hơn giờ máy.

### 1.2. Mô hình trách nhiệm chia sẻ (Shared Responsibility Model)

- **Nhà cung cấp** chịu trách nhiệm bảo mật **"của" cloud**: datacenter vật lý, phần cứng, hypervisor, mạng lõi, và phần managed của dịch vụ.
- **Khách hàng** chịu trách nhiệm bảo mật **"trong" cloud**: dữ liệu, IAM, cấu hình (bucket public?, security group mở 0.0.0.0/0?), mã hoá, vá OS (với IaaS), code.
- Ranh giới **dịch chuyển theo mô hình dịch vụ**: với EC2 bạn vá kernel; với Lambda/Cloud Run thì không; nhưng **IAM và dữ liệu luôn là của bạn**.
- Google gọi thêm là **"shared fate"**: nhà cung cấp chủ động đưa ra blueprint, cấu hình mặc định an toàn, chứ không chỉ "vạch ranh giới".

> 🛠 **Thực tế:** đa số sự cố bảo mật trên cloud là **cấu hình sai của khách hàng** (bucket public, access key lộ trên GitHub, IAM quá rộng), không phải nhà cung cấp bị hack.

### 1.3. Các mô hình triển khai

| Mô hình | Mô tả | Khi nào |
|---|---|---|
| Public cloud | Dùng chung hạ tầng của AWS/GCP/Azure | Mặc định |
| Private cloud | Hạ tầng riêng (OpenStack, VMware) | Quy định pháp lý chặt, tải rất ổn định và rất lớn |
| Hybrid | On-prem + public cloud kết nối riêng (VPN/Direct Connect/Interconnect) | Di chuyển dần, dữ liệu phải ở on-prem |
| Multi-cloud | Nhiều public cloud | Xem mục 18.4 — thường **không nên** chỉ vì "tránh lock-in" |

<details>
<summary>🧠 Tự kiểm tra: Dùng Cloud Run thì có còn phải lo bảo mật không?</summary>

Có. Nhà cung cấp lo OS, runtime sandbox, hạ tầng. Bạn vẫn chịu trách nhiệm: service account của Cloud Run có quyền gì (least privilege), service có cho phép gọi không xác thực (`allUsers`) không, secret để ở đâu, dependency có lỗ hổng không, dữ liệu có mã hoá/phân quyền không, và lỗi trong code (SQL injection, SSRF).
</details>

---

## 2. Hạ tầng toàn cầu: Region, Zone, Edge

> 🎯 **Bài toán:** Người dùng ở Việt Nam bị chậm khi server đặt ở Mỹ; một datacenter mất điện làm sập toàn bộ dịch vụ; luật yêu cầu dữ liệu công dân nằm trong nước/khu vực.
>
> 💡 **Ý tưởng:** Phân cấp vị trí: **Region** (khu vực địa lý, độc lập nhau) → **Zone / Availability Zone** (một hoặc nhiều datacenter tách biệt về điện, làm mát, mạng; nối với nhau bằng đường truyền độ trễ thấp, thường < 2ms) → **Edge / PoP** (điểm hiện diện gần người dùng cho CDN, DNS, LB toàn cầu).

### 2.1. Khái niệm

| Khái niệm | AWS | Google Cloud | Ý nghĩa thiết kế |
|---|---|---|---|
| Khu vực | Region (`ap-southeast-1` Singapore) | Region (`asia-southeast1` Singapore) | Đơn vị cô lập lỗi lớn nhất; chọn theo độ trễ, luật, giá, dịch vụ có sẵn |
| Vùng sẵn sàng | Availability Zone (`ap-southeast-1a`) — thường 3+ AZ/region | Zone (`asia-southeast1-a`) — thường 3 zone/region | **Triển khai ≥ 2–3 zone** để chịu lỗi một zone |
| Gần người dùng hơn | Local Zones, Wavelength (5G), Outposts (tại DC khách) | Google Distributed Cloud (edge/air-gapped) | Độ trễ cực thấp, dữ liệu tại chỗ |
| Edge | CloudFront PoP, Route 53, Global Accelerator | Cloud CDN / Media CDN PoP, mạng backbone riêng của Google | Cache, TLS termination, anycast |

> ⚠️ **Tên AZ trên AWS là theo từng tài khoản**: `us-east-1a` của account A có thể là datacenter khác `us-east-1a` của account B. Khi phối hợp giữa nhiều account dùng **AZ ID** (`use1-az1`).

### 2.2. Phạm vi tài nguyên: zonal / regional / global — khác biệt quan trọng nhất giữa AWS và GCP

| Tài nguyên | AWS | Google Cloud |
|---|---|---|
| VM, đĩa block | Zonal (EC2, EBS) | Zonal (Compute Engine, PD); có **Regional PD** nhân bản đồng bộ 2 zone |
| VPC | **Regional** — subnet gắn với **1 AZ** | **Global** — subnet gắn với **1 region** (trải mọi zone trong region) |
| Load balancer | ALB/NLB **regional**; toàn cầu cần CloudFront hoặc Global Accelerator | Có **Global external Application LB**: một IP anycast cho toàn thế giới |
| Object storage | Bucket thuộc 1 region (S3); tên bucket là duy nhất toàn cầu | Bucket region / dual-region / multi-region (GCS) |
| IAM | Global | Global |
| Message queue | SQS/SNS regional | **Pub/Sub là global** (topic dùng được từ mọi region) |

✅ **Hệ quả thiết kế**: trên GCP dễ dựng hệ thống đa region "có sẵn" (VPC global, LB global, Pub/Sub global, Spanner multi-region). Trên AWS mọi thứ mặc định **regional** — cô lập lỗi tốt hơn (blast radius nhỏ), nhưng đa region phải tự ghép (Transit Gateway, Route 53, Global Accelerator, DynamoDB Global Tables, Aurora Global Database).

### 2.3. Chọn region

1. **Độ trễ** tới người dùng (Việt Nam: Singapore thường là lựa chọn gần và đầy đủ dịch vụ; Jakarta, Bangkok, Hong Kong, Tokyo là phương án khác — kiểm tra dịch vụ có sẵn).
2. **Tuân thủ / chủ quyền dữ liệu** (data residency).
3. **Dịch vụ có sẵn** — dịch vụ mới (đặc biệt GPU/AI) thường ra ở `us-east-1` / `us-central1` trước.
4. **Giá** — cùng dịch vụ, giá khác nhau theo region (Mỹ thường rẻ nhất).
5. **Region cặp cho DR** cách đủ xa.

<details>
<summary>🧠 Tự kiểm tra: Vì sao "triển khai 2 instance" chưa chắc đã HA?</summary>

Nếu cả 2 instance ở cùng một zone (hoặc cùng một host vật lý) thì sự cố zone vẫn làm sập cả hai. HA thật sự cần: instance trải **≥ 2 zone** (ASG/MIG multi-zone, K8s `topologySpreadConstraints`), load balancer có health check, và **tầng dữ liệu cũng multi-zone** (RDS Multi-AZ, Cloud SQL HA) — nếu DB chỉ ở 1 zone thì app multi-zone cũng vô nghĩa.
</details>

---

## 3. Tổ chức tài nguyên & IAM

> 🎯 **Bài toán:** 20 team, 3 môi trường, hàng nghìn tài nguyên. Cần: team A không xoá được DB của team B; môi trường dev không đụng production; biết chi phí theo team; app chạy trên cloud gọi được S3/GCS **mà không cần access key** dán trong config.
>
> ❌ **Cách ngây thơ:** Một account chung, tạo IAM user cho mỗi người, phát access key dài hạn cho app. → Một key lộ là lộ tất cả; không cô lập được blast radius; không đọc được hoá đơn.
>
> 💡 **Ý tưởng:** (1) **Ranh giới cô lập** = account (AWS) / project (GCP), tổ chức thành cây có chính sách áp từ trên xuống. (2) **Danh tính** con người qua SSO, máy móc qua **role/service account với credential ngắn hạn**. (3) **Least privilege** + **guardrail** ở cấp tổ chức.

### 3.1. Cây tổ chức

```
AWS                                              Google Cloud
───                                              ────────────
Organization (management account)               Organization (gắn với domain Workspace/Cloud Identity)
 ├── OU: Security    ── account: log-archive      ├── Folder: Shared   ── project: shared-vpc-host
 │                   ── account: audit            ├── Folder: Team-A
 ├── OU: Workloads                                │     ├── project: team-a-dev
 │    ├── OU: Prod   ── account: team-a-prod      │     └── project: team-a-prod
 │    └── OU: NonProd── account: team-a-dev       └── Folder: Sandbox
 └── OU: Sandbox                                        └── project: alice-sandbox
 Guardrail: SCP / RCP gắn vào OU                  Guardrail: Organization Policy + IAM deny policy
 Landing zone: Control Tower                      Landing zone: Cloud Foundation / Fabric FAST blueprints
```

| | AWS | Google Cloud |
|---|---|---|
| Ranh giới cô lập & billing | **Account** (cô lập rất mạnh: tài nguyên, IAM, quota) | **Project** (nhẹ hơn, tạo/xoá dễ; billing gắn qua Billing Account) |
| Nhóm hoá | Organizational Unit (OU) | Folder (lồng nhiều cấp) |
| Guardrail tổ chức | **Service Control Policy** (giới hạn quyền tối đa), Resource Control Policy | **Organization Policy constraints** (vd: cấm IP public, giới hạn region), **IAM deny policies** |
| Thực hành chuẩn | Một account cho mỗi (team × môi trường); account riêng cho log & security | Một project cho mỗi (app × môi trường); Shared VPC ở host project |

### 3.2. Mô hình IAM

| | AWS IAM | Google Cloud IAM |
|---|---|---|
| Danh tính người | IAM Identity Center (SSO) → **assume role**; hạn chế IAM user | Google account / Cloud Identity / Workforce Identity Federation (IdP ngoài) |
| Danh tính máy | **IAM Role** (assume → STS cấp credential tạm) | **Service Account** (cũng là một tài nguyên) |
| Biểu diễn quyền | **Policy JSON**: `Effect`, `Action`, `Resource`, `Condition`, gắn vào identity hoặc resource (bucket policy) | **Role** (tập permission: predefined / custom / basic) được **bind** cho principal tại một **resource** (org/folder/project/resource) |
| Kế thừa | Không theo cây (trừ SCP); mỗi policy độc lập | **Kế thừa theo cây**: grant ở folder → áp cho mọi project con |
| Thứ tự đánh giá | Explicit **Deny** > Allow > Implicit deny; giao của SCP ∩ permission boundary ∩ identity policy (∪ resource policy) | Deny policy > Allow policy (hợp của các binding theo cây) |
| Điều kiện | `Condition` (IP, tag, MFA, time...); ABAC bằng tag | IAM Conditions (CEL): thời gian, tên resource, tag |

Ví dụ cùng một ý "app chỉ đọc được bucket `orders-invoices`":

```json
// AWS — identity policy gắn vào role của app
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject"],
    "Resource": "arn:aws:s3:::orders-invoices/*"
  }]
}
```

```bash
# Google Cloud — bind role cho service account tại đúng bucket (không phải cả project!)
gcloud storage buckets add-iam-policy-binding gs://orders-invoices \
  --member="serviceAccount:order-svc@my-proj.iam.gserviceaccount.com" \
  --role="roles/storage.objectViewer"
```

> ⚠️ **Bẫy GCP**: các **basic role** `Owner/Editor/Viewer` quá rộng (Editor sửa được gần như mọi thứ). Default Compute service account từng được gán Editor tự động → tắt bằng Organization Policy `iam.automaticIamGrantsForDefaultServiceAccounts` và dùng service account riêng cho mỗi workload.
>
> ⚠️ **Bẫy AWS**: `"Action": "s3:*", "Resource": "*"` trong policy "cho nhanh"; dùng IAM Access Analyzer để sinh policy tối thiểu từ CloudTrail.

### 3.3. Workload identity — không còn access key dài hạn

```
 App trên EC2 / ECS / Lambda ──► Instance profile / task role / execution role ──► STS cấp credential tạm (tự xoay)
 Pod trên EKS ──► ServiceAccount K8s ──(IRSA hoặc EKS Pod Identity)──► IAM Role
 Pod trên GKE ──► ServiceAccount K8s ──(GKE Workload Identity Federation)──► IAM của Google (principal K8s hoặc SA Google)
 GitHub Actions / GitLab CI ──OIDC token──► AWS IAM OIDC provider / GCP Workload Identity Pool ──► credential ngắn hạn
 Workload ở cloud khác/on-prem ──► IAM Roles Anywhere (AWS) / Workload Identity Federation (GCP)
```

- SDK của AWS và Google (**default credential chain** / **Application Default Credentials**) tự tìm credential theo thứ tự → code **không chứa key**, chạy local dùng credential của developer (`aws sso login`, `gcloud auth application-default login`), chạy cloud dùng role.
- **Service account key (file JSON) của GCP** và **access key của IAM user** là rủi ro số 1: dễ lộ, không tự hết hạn. Chặn tạo bằng Org Policy `iam.disableServiceAccountKeyCreation` / SCP.

### 3.4. Metadata endpoint & SSRF

- VM lấy credential tạm từ **metadata server** `169.254.169.254`. Nếu app có lỗi **SSRF**, kẻ tấn công bắt app gọi endpoint này và lấy credential (vụ Capital One 2019).
- **AWS IMDSv2**: phải `PUT` lấy session token trước rồi gửi header `X-aws-ec2-metadata-token`; đặt `HttpPutResponseHopLimit=1` để container không với tới. → **Bắt buộc IMDSv2** cho mọi instance.
- **GCP**: metadata server yêu cầu header `Metadata-Flavor: Google` → giảm SSRF đơn giản (không chặn được SSRF cho phép đặt header).
- Trong K8s: NetworkPolicy chặn pod gọi `169.254.169.254` (dùng Workload Identity thay thế) — xem `DevOps.md` mục 12.

<details>
<summary>🧠 Tự kiểm tra: Vì sao nên tách account/project theo môi trường thay vì chỉ dùng tag/label?</summary>

Tag chỉ là nhãn; một policy viết sai điều kiện là vượt rào. Account (AWS) / project (GCP) là **ranh giới cứng**: quota riêng, IAM riêng, mặc định không thấy tài nguyên của nhau, xoá nhầm ở dev không thể chạm prod, hoá đơn tách sẵn. Kết hợp với SCP/Org Policy để áp guardrail cho cả nhóm.
</details>

<details>
<summary>🧠 Tự kiểm tra: Grant <code>roles/storage.admin</code> ở cấp folder có nghĩa là gì?</summary>

Principal có quyền admin trên **mọi bucket của mọi project trong folder đó**, kể cả project tạo sau này, vì IAM của GCP kế thừa theo cây. Đây là lý do nên grant ở cấp **thấp nhất** có thể (resource > project > folder > org) và dùng deny policy cho các hạn chế bắt buộc.
</details>

---

# Phần II — Dịch vụ cốt lõi (AWS song song Google Cloud)

## 4. Compute: máy ảo

> 🎯 **Bài toán:** Cần chạy phần mềm cần toàn quyền OS (agent đặc biệt, phần mềm thương mại có license theo máy, workload GPU, DB tự quản), hoặc tải ổn định lớn mà container/serverless không kinh tế.
>
> 💡 **Ý tưởng:** VM chạy trên hypervisor của nhà cung cấp; chọn **họ máy** theo tỉ lệ CPU/RAM; gom VM giống nhau thành **nhóm tự co giãn** sau load balancer; giảm giá bằng **cam kết** hoặc **dung lượng dư (spot)**.

### 4.1. ⚖️ AWS EC2 vs Google Compute Engine

| Khía cạnh | AWS EC2 | Google Compute Engine |
|---|---|---|
| Họ máy | General (M, T burstable), Compute (C), Memory (R, X), Storage (I, D), Accelerated (P, G, Trn, Inf) | General (E2, N2, N4, C3, C4), Compute-optimized (C2, H3), Memory (M3, X4), Accelerator (A3, A4, G2); **Custom machine type** (tự chọn vCPU/RAM) |
| CPU ARM giá rẻ | **Graviton** (họ có hậu tố `g`: m7g, c8g...) — thường rẻ hơn ~20% với hiệu năng tương đương | **Axion** (C4A, N4A), Tau T2A |
| Ảo hoá | Nitro System | Titanium; **live migration** khi bảo trì host (VM không phải khởi động lại) |
| Nhóm tự co giãn | **Auto Scaling Group** + Launch Template | **Managed Instance Group (MIG)** + Instance Template (zonal/regional) |
| Ảnh máy | AMI | Image / Machine image |
| Dung lượng dư | **Spot Instances** — báo trước **2 phút** | **Spot VMs** — báo trước **30 giây** |
| Giảm giá cam kết | **Savings Plans** (Compute SP linh hoạt cả Fargate/Lambda; EC2 Instance SP), Reserved Instances | **Committed Use Discounts** (theo resource hoặc theo chi tiêu — flexible) |
| Giảm giá tự động | Không có | **Sustained Use Discounts** tự áp khi chạy phần lớn tháng (một số họ máy như N1, N2) |
| Tính tiền | Theo giây (Linux, tối thiểu 60s) | Theo giây (tối thiểu 1 phút) |

### 4.2. 🛠 Áp dụng

- **Không SSH vào máy production để sửa tay**: VM nên "bất biến" — build image (Packer) hoặc dùng startup script/cloud-init + config management; muốn thay đổi thì thay instance. Truy cập để debug qua **SSM Session Manager** (AWS) hoặc **IAP TCP forwarding / OS Login** (GCP) thay vì mở cổng 22 ra Internet và bastion.
- **Spot** phù hợp: batch, CI runner, worker stateless có checkpoint, node pool K8s phụ. Không phù hợp: DB, service một instance. Kết hợp đa dạng nhiều loại máy để giảm xác suất bị thu hồi đồng loạt.
- **Java trên VM nhỏ**: loại burstable (T3/T4g, E2 shared-core) có **CPU credit** — JIT + GC lúc khởi động có thể đốt hết credit làm service chậm bất thường.
- Health check của ASG/MIG nên dựa vào **health check của load balancer** (HTTP readiness), không chỉ "VM còn sống".

<details>
<summary>🧠 Tự kiểm tra: Spot báo trước 2 phút (AWS) / 30 giây (GCP) — app Spring Boot cần chuẩn bị gì?</summary>

Bắt tín hiệu thu hồi (metadata endpoint / sự kiện EventBridge; trên K8s dùng node termination handler hoặc Karpenter) → node bị cordon & drain → pod nhận `SIGTERM` → **graceful shutdown** (`server.shutdown=graceful`, ngừng nhận request, hoàn tất request đang chạy, commit offset Kafka) trong thời gian ngắn hơn thời gian báo trước. Với GCP chỉ 30s nên `terminationGracePeriodSeconds` và thời gian shutdown phải ngắn tương ứng; công việc dài cần checkpoint/idempotent để chạy lại.
</details>

---

## 5. Container & Serverless

> 🎯 **Bài toán:** Đã có image Docker (`DevOps.md`), giờ chạy nó ở đâu? Tự dựng K8s thì nặng; nhưng serverless có giới hạn. Mỗi lựa chọn đánh đổi giữa **kiểm soát** và **gánh vận hành**.

### 5.1. Phổ lựa chọn

```
 Nhiều kiểm soát, nhiều việc vận hành ◄───────────────────────────────────► Ít kiểm soát, ít việc
 K8s tự dựng   EKS / GKE Standard   EKS Auto Mode / GKE Autopilot   ECS on Fargate   Cloud Run / ECS Express Mode   Lambda / Cloud Run functions
 trên VM       (bạn quản node)      (cloud quản node)               (không K8s)      (container → URL)              (hàm, theo sự kiện)
```

### 5.2. ⚖️ Bảng đối chiếu

| Nhu cầu | AWS | Google Cloud | Ghi chú |
|---|---|---|---|
| Registry image | **ECR** | **Artifact Registry** (Container Registry `gcr.io` cũ đã ngừng — chuyển sang Artifact Registry) | Bật scan lỗ hổng, immutable tag |
| Kubernetes managed | **EKS** (control plane tính phí theo giờ); **EKS Auto Mode** (AWS quản node, dựa trên Karpenter) | **GKE Standard**; **GKE Autopilot** (trả theo request của pod, Google quản node) | GKE được coi là K8s managed "chín" nhất (Google tạo ra K8s); EKS tích hợp sâu IAM/VPC của AWS |
| Orchestrator riêng, đơn giản hơn K8s | **ECS** (trên EC2 hoặc Fargate) | (không có tương đương — dùng Cloud Run hoặc GKE Autopilot) | ECS đơn giản, rẻ (không phí control plane) |
| Container không quản server | **Fargate** (cho ECS/EKS) | **Cloud Run**, GKE Autopilot | |
| "Đưa image → có URL HTTPS, tự scale về 0" | **ECS Express Mode** (AWS khuyến nghị thay thế **App Runner** — App Runner ngừng nhận khách hàng mới từ 30/04/2026) | **Cloud Run** (services) | Cloud Run là điểm mạnh nổi bật của GCP |
| Job batch container | AWS Batch, ECS task chạy theo lịch | **Cloud Run jobs**, Batch | |
| Function theo sự kiện | **Lambda** | **Cloud Run functions** (tên mới của Cloud Functions, chạy trên hạ tầng Cloud Run) | |
| Lập lịch | EventBridge Scheduler | Cloud Scheduler | |

### 5.3. Lambda vs Cloud Run — khác biệt mô hình đồng thời

| | AWS Lambda | Google Cloud Run (service) |
|---|---|---|
| Đơn vị triển khai | Hàm (zip hoặc container image) với handler | **Container bất kỳ** lắng nghe cổng `$PORT` (Spring Boot chạy nguyên xi) |
| Đồng thời / instance | **1 request / execution environment** (mặc định) → 100 request song song = 100 môi trường | **Nhiều request / instance** (mặc định 80, tối đa 1000) → ít instance, ít cold start, tận dụng thread pool |
| Thời gian chạy tối đa | 15 phút | Tới 60 phút / request (service); job chạy lâu hơn |
| Nguồn kích hoạt | Rất nhiều: API Gateway, ALB, SQS, SNS, S3, DynamoDB Streams, Kinesis, EventBridge... | HTTP/gRPC, Pub/Sub push, **Eventarc** (sự kiện từ nhiều dịch vụ), Cloud Scheduler, Cloud Tasks |
| Tính tiền | Theo số request + GB-giây (làm tròn ms) | Theo vCPU-giây + GiB-giây khi xử lý request (hoặc theo instance nếu chọn "instance-based billing") + request |
| Giảm cold start | **Provisioned Concurrency**, **SnapStart** (Java, Python, .NET — snapshot sau init) | **Min instances**, **startup CPU boost** |
| Lock-in | Cao hơn (handler, event format) | Thấp (chỉ là container HTTP; mang sang K8s/Knative dễ) |

### 5.4. 🛠 Java/Spring Boot trên serverless

- **Cold start** của JVM (vài giây với Spring Boot) là vấn đề chính. Cách giảm:
  1. **Lambda SnapStart** / **CRaC**: chụp snapshot JVM sau khi khởi tạo; lưu ý tính duy nhất (seed random, kết nối mạng phải mở lại sau restore — dùng runtime hooks).
  2. **GraalVM native image** (Spring Boot AOT): khởi động ~100ms, RAM thấp; đổi lại build lâu, reflection cần cấu hình.
  3. **Min instances** / **provisioned concurrency**: trả tiền để luôn có instance ấm.
  4. Giảm việc lúc khởi động: lazy init, bớt auto-configuration, Class Data Sharing (CDS/AppCDS).
- **Connection pool tới DB**: Lambda scale lên 1000 môi trường × pool 10 = 10.000 kết nối → làm sập Postgres. Dùng **RDS Proxy** (AWS), **pool nhỏ (1–2)**, hoặc Cloud Run với concurrency cao + pool vừa phải + `max instances` giới hạn; Cloud SQL dùng **Cloud SQL Auth Proxy/Connector** (IAM auth, TLS) và có managed connection pooling ở bản Enterprise Plus.
- **CPU ngoài request**: Cloud Run mặc định (request-based billing) **bóp CPU khi không có request** → thread chạy nền (scheduler, Kafka consumer, flush metrics) bị đứng. Workload nền → bật "CPU always allocated / instance-based billing" hoặc dùng worker pool / GKE.
- **Graceful shutdown**: Cloud Run gửi `SIGTERM` và cho ~10 giây; Lambda không có shutdown hook đảm bảo (chỉ có extension) → đừng giữ trạng thái quan trọng trong bộ nhớ.

### 5.5. ✅ Chọn gì?

| Tình huống | Gợi ý |
|---|---|
| Vài service HTTP, team nhỏ, tải dao động | **Cloud Run** (GCP) / **ECS Fargate + ALB** hoặc **ECS Express Mode** (AWS) |
| Xử lý sự kiện ngắn (ảnh upload, webhook, message nhỏ) | **Lambda** / Cloud Run functions |
| 30+ microservice, cần service mesh, CRD, GitOps, đa cloud | **EKS / GKE** (Autopilot/Auto Mode nếu không có platform team mạnh) |
| Tải ổn định cao 24/7 | K8s/ECS trên EC2/VM có Savings Plans/CUD — serverless trả theo request sẽ đắt hơn |
| Không muốn học K8s, ở trên AWS | **ECS** |

<details>
<summary>🧠 Tự kiểm tra: Vì sao cùng 1000 request/giây, Cloud Run thường cần ít instance hơn Lambda?</summary>

Lambda mặc định mỗi môi trường thực thi chỉ xử lý **một** request tại một thời điểm, nên số môi trường ≈ RPS × thời gian xử lý. Cloud Run cho mỗi instance xử lý **nhiều** request đồng thời (mặc định 80), nên với service I/O-bound (chờ DB, gọi API) một instance phục vụ được nhiều request → ít instance, ít cold start, ít kết nối DB hơn. Đổi lại phải code thread-safe và tinh chỉnh concurrency theo CPU/RAM.
</details>

---

## 6. Storage: object, block, file

> 🎯 **Bài toán:** Lưu ảnh/video/backup không giới hạn dung lượng; đĩa cho DB tự quản; thư mục dùng chung cho nhiều máy; dữ liệu cũ ít truy cập phải rẻ; dữ liệu tuân thủ không được xoá trong 7 năm.

### 6.1. Ba loại lưu trữ

| Loại | Truy cập | AWS | Google Cloud | Dùng cho |
|---|---|---|---|---|
| **Object** | HTTP API (PUT/GET cả object), không sửa giữa file | **S3** | **Cloud Storage (GCS)** | Ảnh, video, backup, data lake, static web, artifact |
| **Block** | Gắn vào 1 VM như ổ đĩa | **EBS** (gp3, io2), instance store | **Persistent Disk** (pd-balanced, pd-ssd), **Hyperdisk**, Local SSD | Đĩa OS, DB tự quản, PV của K8s |
| **File** | NFS/SMB, nhiều máy mount | **EFS** (NFS), FSx (Windows, Lustre, NetApp ONTAP, OpenZFS) | **Filestore** (NFS), NetApp Volumes, Parallelstore | Thư mục dùng chung, CMS cũ, ML training |

### 6.2. ⚖️ S3 vs Cloud Storage

| | Amazon S3 | Google Cloud Storage |
|---|---|---|
| Nhất quán | **Strong read-after-write** cho mọi thao tác (từ 12/2020) | Strong consistency cho đọc-sau-ghi, list, metadata |
| Vị trí bucket | 1 region (nhân bản đa AZ, trừ One Zone); **Cross/Same-Region Replication** tự cấu hình | **Region, dual-region, multi-region** (nhân bản địa lý có sẵn; turbo replication cho dual-region) |
| Lớp lưu trữ | Standard, Intelligent-Tiering, Standard-IA, One Zone-IA, Glacier Instant Retrieval, Glacier Flexible Retrieval, Glacier Deep Archive; **S3 Express One Zone** (độ trễ cực thấp) | Standard, Nearline (≥30 ngày), Coldline (≥90), Archive (≥365); **Autoclass** tự chuyển lớp |
| Lấy dữ liệu lạnh | Glacier Flexible/Deep Archive cần **restore** (phút → giờ) | **Mọi lớp đều truy cập tức thì (ms)**, chỉ khác phí lưu/phí lấy và thời gian lưu tối thiểu |
| Chia sẻ tạm thời | **Presigned URL** | **Signed URL** |
| Chống xoá/ghi đè | Versioning, **Object Lock** (WORM: governance/compliance) | Versioning (object versioning, soft delete), **Bucket Lock / Object retention** |
| Sự kiện | Event Notifications → SQS/SNS/Lambda, hoặc EventBridge | Pub/Sub notifications, Eventarc |
| Chặn public | **Block Public Access** (bật mặc định cho bucket mới) | **Public access prevention**, Uniform bucket-level access |

### 6.3. 🛠 Thực hành tốt

- **Upload/download file lớn từ client**: backend cấp **presigned/signed URL** → client gửi thẳng lên S3/GCS (không đi qua app server, không tốn băng thông/RAM của app). Với file lớn dùng **multipart upload** (S3) / **resumable upload** (GCS).
- **Lifecycle rule**: chuyển log > 30 ngày sang lớp rẻ, xoá > 365 ngày; xoá phiên bản cũ và **multipart upload dở dang** (chi phí ẩn).
- **Tên object**: S3 tự chia partition theo prefix (≥ 3.500 PUT và 5.500 GET/giây cho mỗi prefix); tránh khóa tăng tuần tự nếu tải ghi rất cao trên GCS (hot-spotting) — thêm hash ngắn đầu tên khi cần.
- **Static website / SPA**: S3 + CloudFront (Origin Access Control, bucket không public) / GCS + Global external ALB + Cloud CDN.
- **Đĩa block là zonal**: PV của K8s (EBS/PD) chỉ gắn vào node cùng zone → `WaitForFirstConsumer` (`DevOps.md` mục 8.2). Cần HA cho đĩa → GCP **Regional PD**; AWS không có EBS đa AZ → nhân bản ở tầng ứng dụng/DB hoặc dùng EFS.
- **Backup**: snapshot EBS/PD là incremental; dùng **AWS Backup** / **Backup and DR Service** để có chính sách tập trung, sao lưu chéo account/region, **vault khoá** chống ransomware.

<details>
<summary>🧠 Tự kiểm tra: Tại sao không nên dùng EFS/Filestore làm nơi lưu ảnh người dùng upload cho web app nhiều instance?</summary>

Được nhưng thường không tối ưu: file storage đắt hơn object storage nhiều lần, giới hạn throughput theo cấu hình, không có CDN/presigned URL/lifecycle tiện như S3/GCS, và tạo phụ thuộc mount NFS cho mọi instance. Object storage là lựa chọn mặc định cho nội dung người dùng; file storage dành cho phần mềm **bắt buộc** cần POSIX filesystem dùng chung.
</details>

---

## 7. Database managed

> 🎯 **Bài toán:** Tự vận hành PostgreSQL production nghĩa là: backup, point-in-time recovery, replica, failover, vá phiên bản, giám sát, mã hoá. Mỗi việc đều có thể làm mất dữ liệu nếu sai.
>
> 💡 **Ý tưởng:** Nhà cung cấp làm phần vận hành; bạn chọn **engine phù hợp mô hình dữ liệu và mô hình truy cập** (xem `SystemDesign.md` mục NoSQL, `Database.md`).

### 7.1. ⚖️ Bảng đối chiếu

| Nhu cầu | AWS | Google Cloud | Ghi chú |
|---|---|---|---|
| SQL managed "chuẩn" | **RDS** (PostgreSQL, MySQL, MariaDB, Oracle, SQL Server, Db2) | **Cloud SQL** (PostgreSQL, MySQL, SQL Server) | Multi-AZ / HA (regional) = standby đồng bộ khác zone, failover tự động |
| SQL cloud-native hiệu năng cao | **Aurora** (tương thích PostgreSQL/MySQL; storage chia sẻ 6 bản sao trên 3 AZ; tới 15 read replica; **Aurora Serverless v2**; **Global Database**) | **AlloyDB for PostgreSQL** (tách compute/storage, **columnar engine** tăng tốc truy vấn phân tích) | Chọn khi RDS/Cloud SQL không đủ hiệu năng/khả năng mở rộng đọc |
| SQL phân tán, nhất quán mạnh, đa region | **Aurora DSQL** (PostgreSQL-compatible, active-active đa region, serverless) | **Spanner** (TrueTime, external consistency, scale ngang gần như không giới hạn; có PostgreSQL interface) | Spanner đã chạy nhiều năm ở quy mô Google; DSQL mới hơn, có giới hạn tính năng PostgreSQL — kiểm tra kỹ |
| Key-value / document serverless | **DynamoDB** (partition key + sort key, GSI/LSI, on-demand/provisioned, Streams, Global Tables) | **Firestore** (document, realtime, offline cho mobile; có chế độ tương thích MongoDB) | Thiết kế theo **access pattern** trước |
| Wide-column, ghi cực lớn | **Keyspaces** (tương thích Cassandra) | **Bigtable** (API HBase; nền của nhiều sản phẩm Google) | Time-series, IoT, ad-tech |
| MongoDB-compatible | **DocumentDB** | Firestore (MongoDB compatibility); hoặc MongoDB Atlas trên GCP | Tương thích ≠ giống 100% MongoDB |
| Cache in-memory | **ElastiCache** (Valkey, Redis OSS, Memcached), **MemoryDB** (bền vững) | **Memorystore** (Valkey, Redis, Memcached) | Xu hướng chuyển sang Valkey (`SystemDesign.md` mục cache) |
| Graph | **Neptune** | Spanner Graph | |
| Time-series | **Timestream** | Bigtable, BigQuery | |
| Vector search | OpenSearch, Aurora/RDS pgvector, S3 Vectors | AlloyDB/Cloud SQL pgvector, Vertex AI Vector Search, BigQuery vector | |

### 7.2. HA & DR của DB managed

```
 RDS Multi-AZ / Cloud SQL HA:      [Primary zone A] ══ đồng bộ ══► [Standby zone B]   (standby KHÔNG phục vụ đọc*)
                                         │ bất đồng bộ
                                         ▼
 Read replica (scale đọc, DR):     [Replica zone C / region khác]   (có replication lag)
 Backup: snapshot hằng ngày + log → Point-in-Time Recovery tới từng giây trong N ngày
 (* RDS Multi-AZ DB cluster và Aurora replica thì vừa failover vừa phục vụ đọc)
```

- **Failover làm đổi IP sau DNS** → app phải: TTL DNS ngắn/không cache DNS vĩnh viễn trong JVM (`networkaddress.cache.ttl`), retry kết nối, HikariCP `maxLifetime` < timeout phía server. Driver AWS Advanced JDBC Wrapper hỗ trợ failover nhanh với Aurora.
- **Read replica có lag** → đọc-sau-ghi của chính người dùng nên đi về primary (`Database.md` replication).
- **Backup managed cũng bị xoá khi xoá instance** (tuỳ cấu hình) → bật deletion protection, giữ snapshot cuối, sao chép backup sang account/region khác.

### 7.3. 🛠 DynamoDB — mô hình tư duy khác SQL

- Truy vấn hiệu quả **chỉ theo khoá** (partition key, + điều kiện trên sort key). Không JOIN; `Scan` toàn bảng là đắt và chậm.
- **Single-table design**: nhiều loại entity chung một bảng, khoá như `PK=USER#123`, `SK=ORDER#2026-11-18#abc` để một `Query` lấy user + đơn hàng mới nhất.
- **Hot partition**: một partition key nhận quá nhiều traffic → throttle. Chọn khoá có độ phân tán cao; write sharding khi cần.
- Đọc mặc định **eventually consistent**; có tuỳ chọn strongly consistent (trên bảng chính, không cho GSI). **Transactions** tối đa 100 item.
- So với Firestore: Firestore có truy vấn linh hoạt hơn (index tự tạo cho field đơn, composite index khai báo), realtime listener cho client; DynamoDB mạnh về throughput ổn định, độ trễ ms ở quy mô rất lớn.

<details>
<summary>🧠 Tự kiểm tra: Khi nào chọn Spanner thay vì Cloud SQL?</summary>

Khi cần **ghi** vượt khả năng một máy (scale ngang ghi), cần **nhất quán mạnh trên nhiều region** với RPO=0 và tính sẵn sàng rất cao (SLA tới 99,999% cho cấu hình multi-region), và chấp nhận chi phí cao hơn + một số khác biệt so với PostgreSQL (thiết kế khoá chính tránh hotspot, interleaved tables...). Hệ thống vừa và nhỏ: Cloud SQL/AlloyDB rẻ và quen thuộc hơn nhiều.
</details>

<details>
<summary>🧠 Tự kiểm tra: Vì sao Aurora failover nhanh hơn RDS PostgreSQL Multi-AZ truyền thống?</summary>

Aurora tách compute khỏi một tầng storage dùng chung (6 bản sao trên 3 AZ). Replica đọc cùng storage nên khi failover chỉ cần "thăng cấp" một replica đã ấm, không phải replay/đồng bộ đĩa; thường dưới ~30 giây (nhanh hơn nữa với driver hỗ trợ failover). RDS Multi-AZ truyền thống phải đợi standby (nhân bản block-level) lên làm primary và DNS cập nhật, thường 1–2 phút.
</details>

---

## 8. Networking trên cloud: VPC, firewall, load balancer, CDN, DNS

> 🎯 **Bài toán:** DB không được lộ ra Internet; app ra được Internet để gọi API đối tác; service ở VPC khác/account khác gọi nhau riêng tư; người dùng toàn cầu vào qua một domain với TLS, chống DDoS.
>
> 💡 **Ý tưởng:** Mạng ảo định nghĩa bằng phần mềm (SDN): **VPC + subnet + route + firewall**, cửa ra **NAT**, cửa vào **load balancer**, kết nối riêng giữa các mạng (**peering, transit, private endpoint**), và lớp **edge** (CDN, WAF, DNS). Nền tảng TCP/IP/DNS/TLS: `Networking.md`.

### 8.1. ⚖️ VPC: AWS vs Google Cloud

```
AWS (VPC regional, subnet theo AZ)                     Google Cloud (VPC global, subnet theo region)
──────────────────────────────────                     ─────────────────────────────────────────────
VPC 10.0.0.0/16  (ap-southeast-1)                      VPC "prod-net" (global, custom mode)
├── public-a  10.0.1.0/24  (AZ a) → IGW                ├── subnet sg   10.10.0.0/20  (asia-southeast1, mọi zone)
├── public-b  10.0.2.0/24  (AZ b) → IGW                ├── subnet jkt  10.20.0.0/20  (asia-southeast2)
├── app-a     10.0.11.0/24 (AZ a) → NAT GW (AZ a)      └── subnet us   10.30.0.0/20  (us-central1)
├── app-b     10.0.12.0/24 (AZ b) → NAT GW (AZ b)          VM ở Singapore gọi VM ở Mỹ bằng IP nội bộ, không cần peering
├── db-a / db-b            (không route ra Internet)       Cloud NAT gắn vào Cloud Router (theo region)
Đa region = nhiều VPC + peering / Transit Gateway
```

| | AWS | Google Cloud |
|---|---|---|
| Phạm vi VPC / subnet | VPC regional, subnet = 1 AZ | VPC **global**, subnet = 1 region |
| Firewall | **Security Group** (stateful, gắn ENI, chỉ allow, tham chiếu SG khác) + **NACL** (stateless, cấp subnet) | **VPC firewall rules / Network firewall policies** (stateful, áp theo **network tag** hoặc **service account** của VM; có allow/deny & priority; mặc định chặn vào, cho ra) |
| Ra Internet từ private | **NAT Gateway** (đặt mỗi AZ, tính phí giờ + GB xử lý) | **Cloud NAT** (managed, phân tán — không có "máy NAT" làm nút cổ chai) |
| Gọi API của cloud không qua Internet | **VPC Endpoint**: Gateway (S3, DynamoDB — miễn phí), Interface (PrivateLink, tính phí) | **Private Google Access**, Private Service Connect cho Google APIs |
| Dùng chung mạng giữa nhiều account/project | VPC sharing qua **RAM** | **Shared VPC** (host project + service projects) |
| Nối nhiều VPC | VPC Peering (không bắc cầu), **Transit Gateway**, Cloud WAN | VPC Peering (không bắc cầu), **Network Connectivity Center** |
| Expose service riêng cho bên khác | **PrivateLink** (endpoint service) | **Private Service Connect** |
| Nối on-prem | Site-to-Site VPN, **Direct Connect** | **HA VPN**, **Cloud Interconnect** (Dedicated/Partner) |
| Đường truyền | Mạng AWS | **Network Service Tiers**: Premium (đi backbone Google từ PoP gần người dùng) / Standard (đi Internet công cộng, rẻ hơn) |

### 8.2. ⚖️ Load balancer

| Loại | AWS | Google Cloud |
|---|---|---|
| L7 HTTP(S), Internet, **toàn cầu, một IP anycast** | (CloudFront hoặc Global Accelerator đặt trước ALB của từng region) | **Global external Application Load Balancer** |
| L7 HTTP(S), regional | **ALB** | Regional external / internal Application LB |
| L4 TCP/UDP | **NLB** (IP tĩnh mỗi AZ, độ trễ thấp, giữ IP nguồn) | **Network LB** (passthrough hoặc proxy) |
| Chèn thiết bị bảo mật bên thứ ba | Gateway Load Balancer | Packet mirroring / third-party appliances qua NCC |
| Tích hợp K8s | AWS Load Balancer Controller (Ingress → ALB, Service → NLB) | GKE Gateway controller / Ingress (→ Application LB, NEG trỏ thẳng pod) |

- **Health check của LB phải trỏ đến readiness** của app; đặt `deregistration_delay` (AWS) / connection draining (GCP) lớn hơn thời gian request dài nhất — kết hợp graceful shutdown (`DevOps.md` mục 10).
- **Idle timeout** của ALB mặc định 60s; nếu keep-alive timeout của app (Tomcat/Netty) **ngắn hơn** LB → LB gửi request vào kết nối app vừa đóng → **502** ngẫu nhiên. Quy tắc: **timeout keep-alive của backend > idle timeout của LB** (`Networking.md` mục 13.3).

### 8.3. Edge: DNS, CDN, WAF, DDoS

| | AWS | Google Cloud |
|---|---|---|
| DNS | **Route 53** (routing: simple, weighted, latency, geolocation, failover + health check; private hosted zone) | **Cloud DNS** (public/private zones, routing policies: weighted round robin, geolocation, failover) |
| CDN | **CloudFront** (+ CloudFront Functions, Lambda@Edge) | **Cloud CDN**, **Media CDN** (video) |
| WAF | **AWS WAF** (gắn CloudFront/ALB/API Gateway) | **Cloud Armor** (gắn Application LB; rule OWASP, rate limit, bot, adaptive protection) |
| DDoS | **Shield Standard** (miễn phí), Shield Advanced | Cloud Armor (Standard / Enterprise) |
| Chứng chỉ TLS | **ACM** (miễn phí cho LB/CloudFront, tự gia hạn) | **Certificate Manager** / Google-managed certificates |
| API gateway | **API Gateway** (REST/HTTP/WebSocket) | **API Gateway**, **Apigee** (quản lý API cấp doanh nghiệp) |

<details>
<summary>🧠 Tự kiểm tra: Vì sao gọi S3 từ private subnet qua NAT Gateway là lãng phí?</summary>

NAT Gateway tính phí theo **mỗi GB dữ liệu xử lý**; app đọc/ghi hàng TB từ S3 sẽ trả phí NAT không cần thiết, lại thêm một bước nhảy. **Gateway VPC Endpoint** cho S3/DynamoDB miễn phí và giữ traffic trong mạng AWS. Tương tự trên GCP, bật **Private Google Access** cho subnet để VM không có IP public vẫn gọi GCS/BigQuery mà không qua Cloud NAT.
</details>

<details>
<summary>🧠 Tự kiểm tra: Firewall của GCP áp theo "network tag" khác gì Security Group của AWS?</summary>

Security Group là đối tượng gắn trực tiếp vào network interface; rule có thể tham chiếu SG khác ("cho phép từ SG app"). Firewall rule của GCP định nghĩa ở cấp VPC (hoặc policy ở cấp org/folder) và chọn **đích** bằng network tag hoặc service account của VM. Dùng **service account làm đích/nguồn** an toàn hơn tag, vì ai sửa được instance là gắn được tag, còn đổi service account cần quyền IAM riêng.
</details>

---

## 9. Messaging, sự kiện & điều phối

> 🎯 **Bài toán:** Tách rời service, hấp thụ tải đột biến, fan-out một sự kiện cho nhiều bên, xử lý luồng sự kiện lớn có thứ tự, điều phối quy trình nhiều bước có retry/bù trừ (saga). Lý thuyết: `SystemDesign.md` mục message queue & saga.

### 9.1. ⚖️ Bảng đối chiếu

| Nhu cầu | AWS | Google Cloud |
|---|---|---|
| Hàng đợi công việc (point-to-point) | **SQS** Standard (at-least-once, thứ tự best-effort) / **FIFO** (thứ tự theo message group, khử trùng lặp) | **Pub/Sub** (pull subscription), **Cloud Tasks** (gọi HTTP có kiểm soát tốc độ, lịch hẹn) |
| Pub/sub fan-out | **SNS** (→ SQS, Lambda, HTTP, email/SMS) | **Pub/Sub** (topic → nhiều subscription; push/pull; ordering keys; exactly-once delivery tuỳ chọn; replay bằng seek) |
| Event bus, định tuyến theo nội dung | **EventBridge** (rule lọc theo pattern, schema registry, Pipes, archive & replay) | **Eventarc** (sự kiện từ dịch vụ Google + Audit Logs → Cloud Run/Workflows) |
| Log streaming có thứ tự, đọc lại | **Kinesis Data Streams** (shard), **MSK** (Kafka managed, có Serverless) | Pub/Sub, **Managed Service for Apache Kafka** |
| Broker truyền thống | **Amazon MQ** (ActiveMQ, RabbitMQ) | (Marketplace / tự chạy trên GKE) |
| Điều phối workflow | **Step Functions** (state machine, Standard/Express) | **Workflows**; **Cloud Composer** (Airflow) cho pipeline dữ liệu |
| Stream processing | Managed Service for Apache Flink | **Dataflow** (Apache Beam, batch + streaming) |

### 9.2. Khác biệt mô hình quan trọng

- **SQS**: consumer **poll** → nhận message → message bị ẩn trong **visibility timeout** → xử lý xong phải **delete**; không delete kịp → message hiện lại → xử lý trùng. Xử lý lâu hơn timeout → gia hạn (`ChangeMessageVisibility`). Lỗi lặp lại → **DLQ** qua redrive policy (`maxReceiveCount`). Mỗi message chỉ do **một** consumer xử lý; muốn nhiều nhóm consumer cùng nhận → SNS fan-out ra nhiều SQS.
- **Pub/Sub**: mỗi **subscription** là một "nhóm consumer" độc lập (giống consumer group Kafka); message phải được **ack** trong ack deadline; có **dead-letter topic**, retry policy, lọc theo attribute, **ordering key** (thứ tự theo khoá, như partition key). Subscription đặc biệt ghi thẳng vào **BigQuery** hoặc **Cloud Storage**.
- **Kafka/Kinesis**: log bền vững, consumer tự quản **offset**, đọc lại được từ quá khứ, thứ tự theo partition/shard. Chọn khi cần replay, event sourcing, throughput rất lớn, hệ sinh thái Kafka Connect/Streams.
- **Mọi hệ trên đều at-least-once trong thực tế** → consumer phải **idempotent** (khoá idempotency, bảng processed-message, upsert) — kể cả khi bật "exactly-once" (chỉ đảm bảo trong phạm vi broker, không bao gồm side effect của bạn).

### 9.3. 🛠 Áp dụng

- Ghi DB + gửi sự kiện → **Transactional Outbox** (`SystemDesign.md`); trên AWS có thể dùng DynamoDB Streams/EventBridge Pipes, trên GCP dùng Datastream/CDC hoặc Debezium.
- Fan-out cấu hình: SNS → nhiều SQS (mỗi service một queue riêng, có DLQ riêng) là pattern kinh điển của AWS; trên GCP là một topic, mỗi service một subscription.
- Tải đột biến tới service yếu: đặt queue phía trước và **giới hạn tốc độ tiêu thụ** (Lambda reserved concurrency, Cloud Tasks rate limit, max instances của Cloud Run).

<details>
<summary>🧠 Tự kiểm tra: Consumer SQS xử lý mất 2 phút nhưng visibility timeout là 30 giây — chuyện gì xảy ra?</summary>

Sau 30 giây message hiện lại trong queue và một consumer khác (hoặc chính nó) nhận và xử lý **lần nữa** trong khi lần đầu chưa xong → xử lý trùng, có thể vượt `maxReceiveCount` và bị đẩy sang DLQ dù không lỗi. Sửa: đặt visibility timeout > thời gian xử lý tối đa (AWS khuyên ≥ 6 lần timeout của Lambda khi dùng event source mapping), hoặc gia hạn định kỳ (heartbeat), và luôn giữ consumer idempotent.
</details>

---

## 10. Dữ liệu lớn, phân tích & AI

> 🎯 **Bài toán:** Phân tích hàng TB sự kiện, làm báo cáo, huấn luyện/gọi mô hình AI — không làm chậm DB giao dịch (OLTP).

| Nhu cầu | AWS | Google Cloud |
|---|---|---|
| Data warehouse | **Redshift** (provisioned / Serverless) | **BigQuery** (serverless hoàn toàn, tách storage/compute, tính theo dữ liệu quét hoặc slot/editions) |
| SQL trên data lake (file trong object storage) | **Athena** (Trino/Presto trên S3) | **BigQuery** external tables / **BigLake** |
| ETL, catalog | **Glue** (Spark serverless, Data Catalog), Lake Formation | **Dataflow**, **Dataplex**, Dataproc Serverless |
| Spark/Hadoop managed | **EMR** | **Dataproc** |
| Airflow managed | **MWAA** | **Cloud Composer** |
| CDC từ DB | **DMS** | **Datastream** |
| Search / log analytics | **OpenSearch Service** | (Elastic Cloud trên GCP, BigQuery) |
| BI | QuickSight | **Looker**, Looker Studio |
| Gọi mô hình nền tảng (LLM) | **Bedrock** (nhiều nhà cung cấp, gồm Claude, Llama, Amazon Nova...) | **Vertex AI** (Gemini, Model Garden — gồm Claude, Llama...) |
| Nền tảng ML (train/deploy) | **SageMaker AI** | **Vertex AI** |
| Phần cứng AI riêng | Trainium, Inferentia | **TPU** |

✅ **BigQuery** là "sản phẩm đinh" của Google Cloud: không quản lý cluster, scale tới PB, SQL chuẩn, ML bằng SQL (BigQuery ML). Nhiều công ty chạy app trên AWS nhưng vẫn dùng BigQuery cho analytics.

> ⚠️ **Bẫy chi phí BigQuery** (on-demand tính theo byte quét): `SELECT *` trên bảng lớn = quét mọi cột. Luôn chọn cột cần thiết, **partition** theo ngày + **cluster** theo cột hay lọc, đặt `maximum_bytes_billed`, xem dry-run ước tính trước khi chạy.

---

## 11. Observability

> 🎯 **Bài toán:** Biết request chậm ở đâu, lỗi từ service nào, ai đã xoá tài nguyên lúc 2h sáng. Khái niệm logs/metrics/traces, SLO: `SystemDesign.md` mục 9.

| Nhu cầu | AWS | Google Cloud |
|---|---|---|
| Log | **CloudWatch Logs** (Logs Insights để truy vấn) | **Cloud Logging** (Log Analytics bằng SQL, log sink → BigQuery/GCS/Pub/Sub) |
| Metrics & cảnh báo | **CloudWatch** Metrics, Alarms, Dashboards | **Cloud Monitoring** (alerting policy, uptime check, SLO monitoring) |
| Distributed tracing | **X-Ray**, CloudWatch Application Signals | **Cloud Trace** |
| Profiling | CodeGuru Profiler | **Cloud Profiler** (chi phí thấp, chạy liên tục được trên production) |
| Prometheus/Grafana managed | Amazon Managed Service for Prometheus, Managed Grafana | **Managed Service for Prometheus** |
| Audit "ai làm gì" | **CloudTrail** (mọi API call) | **Cloud Audit Logs** (Admin Activity luôn bật; **Data Access mặc định tắt** với đa số dịch vụ) |
| Lịch sử cấu hình tài nguyên | **AWS Config** | **Cloud Asset Inventory** |
| Chuẩn thu thập | **OpenTelemetry** (ADOT — AWS Distro for OpenTelemetry) | **OpenTelemetry** (Google-built OTel collector) |

🛠 **Thực hành**:
- **Dùng OpenTelemetry** trong app (Micrometer + OTel cho Spring Boot) để không bị khoá vào SDK riêng; backend (CloudWatch, Cloud Trace, Grafana, Datadog) đổi được.
- **Log có cấu trúc (JSON)** ra stdout; trên GCP, các field như `severity`, `logging.googleapis.com/trace` giúp Cloud Logging tự gom log theo trace.
- **Chi phí log là chi phí ẩn lớn**: cả CloudWatch Logs và Cloud Logging tính phí ingest cỡ **~0,5 USD/GB** → log DEBUG ở production, log nguyên body request có thể tốn hơn cả compute. Đặt retention, lọc/loại log rác tại nguồn hoặc bằng exclusion filter, sampling trace.
- Bật **CloudTrail organization trail** / **Audit Logs ở cấp org** đẩy về account/project log riêng, không ai trong team ứng dụng xoá được.

---

## 12. Bảo mật trên cloud

> 🎯 **Bài toán:** Mã hoá dữ liệu và quản lý khoá; giữ secret; chặn tấn công web; phát hiện cấu hình sai và hành vi bất thường; ngăn **rò rỉ dữ liệu** kể cả khi credential bị đánh cắp. Nguyên lý chung: `security-architecture-vi.md`.

| Nhu cầu | AWS | Google Cloud |
|---|---|---|
| Quản lý khoá | **KMS** (AWS-managed / customer-managed key), **CloudHSM** | **Cloud KMS** (CMEK), **Cloud HSM**, External Key Manager (khoá nằm ngoài Google) |
| Secret | **Secrets Manager** (xoay vòng tự động), SSM Parameter Store | **Secret Manager** |
| Phát hiện mối đe doạ | **GuardDuty** | **Security Command Center** (Event/Container Threat Detection) |
| Tư thế bảo mật tổng hợp (CSPM) | **Security Hub**, AWS Config rules | **Security Command Center** |
| Quét lỗ hổng | **Inspector** (EC2, ECR, Lambda) | **Artifact Analysis**, Web Security Scanner |
| Phát hiện dữ liệu nhạy cảm | **Macie** (S3) | **Sensitive Data Protection** (DLP) |
| Chu vi dữ liệu | Data perimeter = **SCP/RCP + VPC endpoint policy + điều kiện `aws:PrincipalOrgID`, `aws:SourceVpce`** | **VPC Service Controls** (perimeter quanh project: dữ liệu GCS/BigQuery không thể bị copy ra ngoài perimeter dù có credential) |
| Truy cập ứng dụng nội bộ không cần VPN | Verified Access | **Identity-Aware Proxy (IAP)** — mô hình BeyondCorp |

🛠 **Các điểm cần nhớ**:
- **Envelope encryption**: dữ liệu được mã hoá bằng **data key**; data key được mã hoá bằng **KMS key** (không bao giờ rời KMS). Lợi ích: mã hoá dữ liệu lớn cục bộ, nhanh; quyền dùng KMS key được kiểm soát bằng IAM và ghi audit; xoay khoá không phải mã hoá lại toàn bộ dữ liệu.
- Mã hoá at-rest **đã bật mặc định** trên S3, EBS (khi cấu hình mặc định tài khoản), GCS, PD... Điều bạn chọn thêm là **ai giữ khoá** (customer-managed key) để thu hồi được quyền truy cập và đáp ứng tuân thủ.
- Lấy secret lúc runtime qua SDK/CSI driver (`DevOps.md` mục 8.1), **không** bake vào image hay biến môi trường trong file IaC commit lên git.
- Checklist cấu hình sai hay gặp: bucket public, SG/firewall mở `0.0.0.0/0` cho 22/3389/5432, DB có IP public, access key dài hạn, root account không MFA, CloudTrail/Audit Logs tắt, IMDSv1, service account có role `Editor`.

---

# Phần III — Vận hành

## 13. Infrastructure as Code (IaC)

> 🎯 **Bài toán:** Hạ tầng tạo bằng cách bấm console thì không review được, không tái tạo được môi trường mới, không biết ai đổi gì, và staging lệch prod ("drift").
>
> 💡 **Ý tưởng:** Mô tả hạ tầng bằng code **khai báo** (desired state) → công cụ so sánh với thực tế → tính **plan** → **apply**. Code nằm trong git, đi qua PR review và pipeline như code ứng dụng.

| Công cụ | Nền tảng | Ngôn ngữ | Trạng thái (state) | Ghi chú |
|---|---|---|---|---|
| **Terraform** / **OpenTofu** | Đa cloud (+ hàng nghìn provider: Cloudflare, Datadog, GitHub...) | HCL | File state (S3 + khoá DynamoDB / S3 native lock; GCS bucket) | Phổ biến nhất; OpenTofu là fork mã nguồn mở sau khi Terraform đổi license (BSL, 2023) |
| **CloudFormation** | AWS | YAML/JSON | AWS tự quản (stack) | Rollback tự động khi lỗi; StackSets cho nhiều account |
| **AWS CDK** | AWS | TypeScript, Python, **Java**, Go... → sinh CloudFormation | Như CloudFormation | Dùng vòng lặp, abstraction (construct) của ngôn ngữ lập trình |
| **Infrastructure Manager** | Google Cloud | Terraform (managed) | Google quản | Thay thế **Deployment Manager** (đã hết hỗ trợ 31/03/2026) |
| **Config Connector** | Google Cloud | K8s CRD (YAML) | Trạng thái trong K8s | Quản lý tài nguyên GCP theo kiểu GitOps |
| **Pulumi** | Đa cloud | TypeScript, Python, Go, Java, .NET | Pulumi Cloud / backend tự host | "IaC bằng ngôn ngữ thật" đa cloud |
| **Crossplane** | Đa cloud | K8s CRD | Trong K8s | Platform engineering: xây API hạ tầng nội bộ trên K8s |

🛠 **Thực hành tốt với Terraform**:
- **Remote state** có khoá và mã hoá, quyền truy cập hạn chế (state chứa giá trị nhạy cảm).
- Chia state theo **ranh giới & tần suất thay đổi** (network, data, app; theo môi trường) để `plan` nhanh, blast radius nhỏ.
- **Module** dùng chung có version; môi trường khác nhau = cùng module + biến khác nhau.
- Pipeline: PR → `fmt`/`validate`/`tflint`/quét bảo mật (Checkov, Trivy) → `plan` hiển thị trong PR → merge → `apply` bằng credential **OIDC** của CI, con người không có quyền ghi prod trực tiếp.
- Phát hiện **drift** định kỳ (`plan` theo lịch); `prevent_destroy` cho DB/bucket quan trọng.

---

## 14. CI/CD trên cloud

> 🎯 **Bài toán:** Pipeline build image, đẩy lên registry, deploy lên ECS/EKS/Cloud Run/GKE — **không lưu access key dài hạn** trong CI. Pipeline tổng quát và GitOps: `DevOps.md` phần IV.

| Bước | AWS | Google Cloud | Trung lập |
|---|---|---|---|
| Build | **CodeBuild** | **Cloud Build** | GitHub Actions, GitLab CI |
| Điều phối pipeline | **CodePipeline** | **Cloud Deploy** (delivery pipeline: dev → staging → prod, canary, approval, rollback; đích GKE/Cloud Run) | Argo CD, Flux (GitOps) |
| Registry | **ECR** | **Artifact Registry** (image, Maven, npm, Python...) | |
| Deploy an toàn | CodeDeploy (blue/green, canary cho ECS/Lambda), ECS deployment circuit breaker | Cloud Run **traffic splitting** theo revision, Cloud Deploy canary | Argo Rollouts |
| Danh tính CI | **IAM OIDC provider** + role tin cậy `token.actions.githubusercontent.com` | **Workload Identity Federation** (pool + provider OIDC) | |

```yaml
# GitHub Actions → AWS bằng OIDC (không có secret AWS nào trong repo)
permissions: { id-token: write, contents: read }
steps:
  - uses: aws-actions/configure-aws-credentials@<SHA>
    with:
      role-to-assume: arn:aws:iam::123456789012:role/gha-deploy-order-svc
      aws-region: ap-southeast-1
# Trust policy của role giới hạn: "token.actions.githubusercontent.com:sub": "repo:my-org/order-svc:ref:refs/heads/main"

# GitHub Actions → Google Cloud bằng Workload Identity Federation
  - uses: google-github-actions/auth@<SHA>
    with:
      workload_identity_provider: projects/123/locations/global/workloadIdentityPools/github/providers/my-org
      service_account: deployer@my-proj.iam.gserviceaccount.com
# Provider có attribute condition: assertion.repository == 'my-org/order-svc'
```

> ⚠️ Luôn **giới hạn trust theo repo + branch/environment** (claim `sub`, `repository`, `ref`). Trust "mọi repo trên GitHub" = ai cũng assume được role của bạn.

---

## 15. Độ tin cậy, High Availability & Disaster Recovery

> 🎯 **Bài toán:** Zone sập, region sập (hiếm nhưng đã xảy ra — vd sự cố lớn của `us-east-1`), lỗi deploy, xoá nhầm dữ liệu, ransomware. Mỗi loại cần một biện pháp khác nhau; **HA không thay thế được backup**.

### 15.1. Các khái niệm

- **SLA** của nhà cung cấp ≠ độ tin cậy của hệ thống bạn: hệ thống ghép nối tiếp 3 thành phần 99,9% chỉ còn ≈ 99,7%. SLA chỉ hứa hoàn tiền (service credit), không hứa không sập.
- **RPO** (Recovery Point Objective): chấp nhận mất tối đa bao nhiêu dữ liệu (tính bằng thời gian). **RTO** (Recovery Time Objective): bao lâu phải khôi phục xong.
- **HA** (trong region, đa zone) chống lỗi hạ tầng; **DR** (đa region / bản sao cách ly) chống thảm hoạ và lỗi logic; **backup bất biến, khác account** chống xoá nhầm & ransomware.

### 15.2. Chiến lược DR (theo AWS, áp dụng chung)

| Chiến lược | Mô tả | RPO / RTO | Chi phí |
|---|---|---|---|
| **Backup & Restore** | Chỉ sao lưu sang region khác; dựng lại bằng IaC khi cần | Giờ / giờ–ngày | Thấp nhất |
| **Pilot Light** | Dữ liệu nhân bản liên tục (replica DB) sang region DR; compute tắt hoặc tối thiểu | Phút / chục phút–giờ | Thấp |
| **Warm Standby** | Bản thu nhỏ chạy đủ chức năng ở region DR; failover thì scale up | Giây–phút / phút | Trung bình |
| **Multi-site Active/Active** | Nhiều region cùng phục vụ; dữ liệu nhân bản đa chiều | ~0 / gần 0 | Cao nhất, phức tạp nhất (xung đột ghi, nhất quán) |

Dịch vụ hỗ trợ đa region: AWS — Aurora Global Database, DynamoDB Global Tables, S3 Cross-Region Replication, Route 53 failover, Application Recovery Controller, Elastic Disaster Recovery. Google Cloud — Spanner multi-region, Cloud SQL cross-region replica, GCS dual/multi-region, Global LB tự chuyển traffic sang region còn khoẻ, Backup and DR Service.

### 15.3. Well-Architected Framework

- **AWS Well-Architected**: 6 trụ cột — Operational Excellence, Security, Reliability, Performance Efficiency, Cost Optimization, Sustainability; có Well-Architected Tool để tự đánh giá workload.
- **Google Cloud Well-Architected Framework**: các trụ cột Operational excellence; Security, privacy & compliance; Reliability; Cost optimization; Performance optimization; (và Sustainability) — cộng phần System design.
- **Azure Well-Architected Framework**: Reliability, Security, Cost Optimization, Operational Excellence, Performance Efficiency.
- Ba bộ framework **gần như cùng nội dung** — học một bộ là nắm được tư duy chung.

🛠 **Áp dụng tối thiểu cho service production**: chạy ≥ 2–3 zone; DB HA + PITR; backup sao chép sang **account/project khác** với khoá chống xoá; **thử khôi phục định kỳ** (backup chưa từng restore = chưa có backup); runbook failover; quota/limit của dịch vụ được theo dõi (nhiều sự cố là do **chạm quota** chứ không phải do lỗi).

<details>
<summary>🧠 Tự kiểm tra: DB đã Multi-AZ, có cần backup không?</summary>

Có. Multi-AZ nhân bản **đồng bộ mọi thay đổi** — kể cả `DELETE FROM orders` không có `WHERE` hay dữ liệu bị ransomware mã hoá — sang standby ngay lập tức. Nó chống lỗi hạ tầng, không chống lỗi logic/con người. Cần backup + PITR để quay về thời điểm trước sự cố, và bản sao ở account khác để chống kẻ tấn công có quyền admin xoá luôn backup.
</details>

---

## 16. Chi phí & FinOps

> 🎯 **Bài toán:** "Trả theo mức dùng" cũng có nghĩa là **dùng sai thì trả nhiều**. Hoá đơn tăng vọt vì NAT, log, traffic liên zone, tài nguyên quên tắt, đĩa mồ côi.

### 16.1. Mô hình giá

| Cơ chế | AWS | Google Cloud | Dùng khi |
|---|---|---|---|
| Theo nhu cầu | On-Demand | On-demand | Tải chưa rõ, ngắn hạn |
| Cam kết 1–3 năm | **Savings Plans**, Reserved Instances (giảm tới ~70%) | **Committed Use Discounts** (resource-based / flexible spend-based) | Phần tải nền ổn định |
| Tự động giảm | — | **Sustained Use Discounts** (một số họ máy) | — |
| Dung lượng dư | **Spot** (giảm tới ~90%) | **Spot VMs** (giảm tới ~91%) | Workload chịu được gián đoạn |
| Gói miễn phí | Free Tier (credit cho tài khoản mới + một số dịch vụ miễn phí hằng tháng) | Free Trial credit + **Always Free** (vd e2-micro, Cloud Run có hạn mức miễn phí hằng tháng) | Học, prototype |

### 16.2. Chi phí ẩn hay gặp

| Khoản | Vì sao tốn | Cách giảm |
|---|---|---|
| **Data egress ra Internet** | Vào miễn phí, ra tính tiền (cỡ 0,08–0,12 USD/GB ở bậc đầu, tuỳ region/tier) | CDN, nén, tránh trả file lớn trực tiếp từ app |
| **Traffic liên zone / liên region** | Vd AWS ~0,01 USD/GB **mỗi chiều** giữa các AZ | Topology-aware routing trong K8s, đặt service "nói chuyện nhiều" gần nhau; cân nhắc với HA |
| **NAT Gateway** | Phí giờ + phí mỗi GB xử lý | VPC Endpoint / Private Google Access cho dịch vụ của cloud |
| **Log & metrics** | Ingest theo GB, metric tuỳ chỉnh có số chiều (cardinality) cao | Giảm log level, exclusion filter, retention ngắn, sampling |
| **Tài nguyên mồ côi** | Đĩa sau khi xoá VM, snapshot cũ, IP tĩnh không dùng, LB không backend, môi trường dev quên tắt | Tag/label bắt buộc + script dọn dẹp, tắt dev ngoài giờ |
| **Over-provisioning** | Request/limit K8s gấp nhiều lần thực dùng | Rightsizing theo metrics (Compute Optimizer, Recommender), VPA khuyến nghị |
| **Dịch vụ tính theo request/quét** | Vòng lặp lỗi gọi Lambda, `SELECT *` trên BigQuery | Budget alert, giới hạn concurrency/byte quét |

### 16.3. Thực hành FinOps

- **Tag (AWS) / label (GCP)** bắt buộc: `team`, `env`, `service`, `cost-center` — ép bằng Tag Policy / Org Policy và kiểm tra trong IaC.
- **Budget + cảnh báo** theo account/project (AWS Budgets, Cloud Billing budgets), cảnh báo **bất thường** (Cost Anomaly Detection / anomaly detection của Cloud Billing).
- **Xuất dữ liệu billing** (AWS CUR/Data Exports; Cloud Billing export → BigQuery) để phân tích chi phí theo team, chi phí trên mỗi đơn vị kinh doanh (cost per order).
- Kiến trúc là đòn bẩy lớn nhất: chọn đúng mô hình (serverless cho tải thưa, cam kết cho tải nền, spot cho batch) quan trọng hơn mặc cả từng dòng.

---

# Phần IV — So sánh & tổng hợp

## 17. Bảng ánh xạ dịch vụ AWS ↔ Google Cloud ↔ Azure

> Dùng để "dịch" kiến thức từ cloud này sang cloud khác. Tương đương **về mục đích**, không phải giống hệt về tính năng/giới hạn.

| Nhóm | AWS | Google Cloud | Microsoft Azure |
|---|---|---|---|
| **Tổ chức** | Organizations, Account, OU, SCP | Organization, Folder, Project, Org Policy | Management Group, Subscription, Resource Group, Azure Policy |
| **Danh tính** | IAM, IAM Identity Center | Cloud IAM, Cloud Identity | Microsoft Entra ID, Azure RBAC, Managed Identity |
| **VM** | EC2 | Compute Engine | Virtual Machines |
| **Nhóm VM tự co giãn** | Auto Scaling Group | Managed Instance Group | VM Scale Sets |
| **Kubernetes** | EKS | GKE | AKS |
| **Container serverless** | ECS on Fargate, ECS Express Mode | Cloud Run | Container Apps |
| **Function** | Lambda | Cloud Run functions | Azure Functions |
| **PaaS web** | Elastic Beanstalk | App Engine | App Service |
| **Registry** | ECR | Artifact Registry | Container Registry (ACR) |
| **Object storage** | S3 | Cloud Storage | Blob Storage |
| **Block storage** | EBS | Persistent Disk, Hyperdisk | Managed Disks |
| **File storage** | EFS, FSx | Filestore, NetApp Volumes | Azure Files, Azure NetApp Files |
| **SQL managed** | RDS | Cloud SQL | Azure SQL Database, Azure Database for PostgreSQL/MySQL |
| **SQL cloud-native** | Aurora | AlloyDB | Azure SQL Hyperscale |
| **SQL phân tán toàn cầu** | Aurora DSQL | Spanner | Cosmos DB for PostgreSQL (Citus) |
| **NoSQL key-value/document** | DynamoDB | Firestore, Bigtable | Cosmos DB |
| **Cache** | ElastiCache, MemoryDB | Memorystore | Azure Managed Redis |
| **Mạng ảo** | VPC (regional) | VPC (global) | Virtual Network (regional) |
| **Firewall** | Security Group, NACL | VPC firewall rules/policies | Network Security Group, Azure Firewall |
| **NAT** | NAT Gateway | Cloud NAT | NAT Gateway |
| **Private endpoint** | PrivateLink | Private Service Connect | Private Link |
| **Kết nối riêng on-prem** | Direct Connect | Cloud Interconnect | ExpressRoute |
| **LB L7** | ALB | Application Load Balancer | Application Gateway, Front Door (global) |
| **LB L4** | NLB | Network Load Balancer | Azure Load Balancer |
| **DNS** | Route 53 | Cloud DNS | Azure DNS, Traffic Manager |
| **CDN** | CloudFront | Cloud CDN, Media CDN | Front Door / Azure CDN |
| **WAF / DDoS** | AWS WAF, Shield | Cloud Armor | Azure WAF, DDoS Protection |
| **API gateway** | API Gateway | API Gateway, Apigee | API Management |
| **Queue** | SQS | Pub/Sub, Cloud Tasks | Service Bus Queues, Storage Queues |
| **Pub/sub** | SNS | Pub/Sub | Service Bus Topics |
| **Event bus** | EventBridge | Eventarc | Event Grid |
| **Streaming** | Kinesis, MSK | Pub/Sub, Managed Kafka | Event Hubs (giao thức Kafka) |
| **Workflow** | Step Functions | Workflows | Logic Apps, Durable Functions |
| **Data warehouse** | Redshift | BigQuery | Synapse / Microsoft Fabric |
| **Spark managed** | EMR | Dataproc | HDInsight, Databricks, Fabric |
| **AI/LLM** | Bedrock, SageMaker AI | Vertex AI | Azure AI Foundry (Azure OpenAI) |
| **Log/metrics/trace** | CloudWatch, X-Ray | Cloud Logging, Monitoring, Trace | Azure Monitor, Application Insights |
| **Audit** | CloudTrail | Cloud Audit Logs | Activity Log |
| **KMS / Secret** | KMS, Secrets Manager | Cloud KMS, Secret Manager | Key Vault |
| **Threat detection / CSPM** | GuardDuty, Security Hub | Security Command Center | Microsoft Defender for Cloud, Sentinel |
| **IaC gốc** | CloudFormation, CDK | Infrastructure Manager (Terraform), Config Connector | ARM templates, Bicep |
| **CI/CD gốc** | CodeBuild, CodePipeline | Cloud Build, Cloud Deploy | Azure DevOps Pipelines (và GitHub Actions) |

---

## 18. So sánh tổng thể & cách lựa chọn

### 18.1. Thị phần (tham khảo)

Theo số liệu thị trường hạ tầng cloud quý 3/2026: **AWS ~26%**, **Microsoft Azure ~19%**, **Google Cloud ~16%**; Azure và Google Cloud đang tăng trưởng nhanh hơn AWS (một phần nhờ nhu cầu AI). Phần còn lại chia cho Alibaba Cloud, Oracle Cloud (OCI), IBM, Huawei, và các nhà cung cấp khu vực.

### 18.2. ⚖️ Điểm mạnh / điểm yếu

| | **AWS** | **Google Cloud** | **Azure** |
|---|---|---|---|
| Thế mạnh cốt lõi | Dịch vụ **rộng và sâu nhất**, trưởng thành nhất; hệ sinh thái, tài liệu, nhân sự, đối tác lớn nhất | **Dữ liệu & analytics** (BigQuery), **K8s** (GKE), **mạng toàn cầu** (VPC global, LB anycast), Cloud Run, AI (Gemini, TPU), Spanner | Tích hợp **Microsoft** (Entra ID, Windows Server, SQL Server, .NET, M365); mạnh ở doanh nghiệp lớn; Azure OpenAI |
| Triết lý thiết kế | Nhiều "khối Lego" nhỏ, regional, cô lập mạnh; tự ghép | Ít dịch vụ hơn nhưng **tích hợp, global theo mặc định**, hướng developer | Hướng doanh nghiệp, hybrid (Azure Arc) |
| Trải nghiệm developer | Mạnh nhưng nhiều lựa chọn, console phức tạp, IAM policy JSON khó | Console & `gcloud` gọn; project dễ tạo/xoá; IAM theo role dễ đọc hơn | Portal phong phú; nhiều khái niệm (subscription, resource group) |
| Điểm cần lưu ý | Dễ "lạc" giữa quá nhiều dịch vụ trùng chức năng; chi phí mạng (NAT, liên AZ) | Từng ngừng/đổi tên dịch vụ (Container Registry, Deployment Manager, Cloud Functions → Cloud Run functions); ít region/dịch vụ ngách hơn AWS ở vài khu vực | Độ phức tạp sản phẩm, đổi tên thương hiệu thường xuyên |
| Hợp với | Mặc định an toàn cho đa số startup/doanh nghiệp; cần dịch vụ chuyên biệt | Công ty data-heavy/AI, team thích K8s & serverless container, sản phẩm toàn cầu | Doanh nghiệp đã dùng hệ Microsoft, .NET, Windows, hợp đồng EA |

### 18.3. Quy trình chọn nhà cung cấp

1. **Ràng buộc cứng**: region bắt buộc/luật dữ liệu, chứng chỉ tuân thủ, hợp đồng doanh nghiệp sẵn có, dịch vụ không thể thiếu (vd BigQuery, Azure OpenAI, một dịch vụ AWS cụ thể).
2. **Năng lực đội ngũ**: team đã giỏi cloud nào? Chi phí đào tạo/tuyển dụng thường lớn hơn chênh lệch giá dịch vụ.
3. **Mô hình workload**: data/AI-heavy → GCP có lợi thế; hệ Microsoft → Azure; cần dịch vụ phong phú & tuyển người dễ → AWS.
4. **Tổng chi phí sở hữu (TCO)**: giá niêm yết + chiết khấu đàm phán, credit cho startup, chi phí mạng, chi phí vận hành của người.
5. **Thử nghiệm**: dựng proof-of-concept của một luồng thật trên 1–2 nhà cung cấp trước khi quyết định.

### 18.4. Multi-cloud: khi nào nên, khi nào không

| Lý do hay được nêu | Thực tế |
|---|---|
| "Tránh lock-in" | Chi phí trừu tượng hoá mọi thứ (chỉ dùng mẫu số chung) thường **lớn hơn** chi phí chuyển đổi nếu thật sự phải chuyển. Lock-in nên được quản lý (biết phần nào khó chuyển), không phải loại bỏ bằng mọi giá. |
| "Chống sập cả nhà cung cấp" | Multi-**region** trong một cloud đáp ứng đa số nhu cầu với chi phí thấp hơn nhiều. Active-active đa cloud cực kỳ phức tạp (dữ liệu, IAM, mạng, kỹ năng). |
| "Dùng dịch vụ tốt nhất của mỗi bên" | **Hợp lý** — vd app trên AWS, analytics trên BigQuery; hoặc do sáp nhập công ty. Chấp nhận chi phí egress và hai bộ kỹ năng. |
| Yêu cầu pháp lý / đàm phán giá | Hợp lý ở doanh nghiệp lớn. |

✅ **Khuyến nghị**: chọn **một cloud chính**, dùng sâu dịch vụ managed của nó; giữ **tính di động ở những chỗ rẻ**: container (OCI image), Kubernetes, PostgreSQL, Kafka API, OpenTelemetry, Terraform, OIDC. Đa cloud có chủ đích cho từng trường hợp cụ thể, không phải mặc định.

---

## 19. Kiến trúc tham chiếu: một service Spring Boot trên AWS và trên Google Cloud

Cùng bài toán: API đặt hàng (Spring Boot), PostgreSQL, cache, gửi sự kiện cho service khác, lưu hoá đơn PDF, người dùng ở Đông Nam Á.

### 19.1. Trên AWS

```mermaid
flowchart LR
    U[Người dùng] --> R53[Route 53] --> CF[CloudFront + AWS WAF]
    CF --> ALB[ALB - public subnet, 3 AZ]
    subgraph VPC["VPC ap-southeast-1 (3 AZ)"]
      ALB --> ECS[ECS Fargate / EKS<br/>order-svc - private subnet]
      ECS --> AUR[(Aurora PostgreSQL<br/>Multi-AZ, RDS Proxy)]
      ECS --> EC[(ElastiCache Valkey)]
      ECS -->|outbox| SNS[SNS topic] --> SQS[SQS + DLQ<br/>mỗi service 1 queue]
      ECS -->|Gateway Endpoint| S3[(S3 hoá đơn<br/>presigned URL)]
    end
    ECS -.task role.-> SM[Secrets Manager / KMS]
    ECS -.OTel.-> CW[CloudWatch + X-Ray]
    GH[GitHub Actions] -.OIDC.-> ECR[ECR] -.deploy.-> ECS
```

### 19.2. Trên Google Cloud

```mermaid
flowchart LR
    U[Người dùng] --> DNS[Cloud DNS] --> GLB[Global external ALB<br/>+ Cloud Armor + Cloud CDN]
    GLB --> CR[Cloud Run order-svc<br/>asia-southeast1, min instances]
    subgraph VPC["VPC global (subnet asia-southeast1)"]
      CR -->|Direct VPC egress| SQL[(Cloud SQL PostgreSQL HA<br/>hoặc AlloyDB, private IP)]
      CR --> MS[(Memorystore Valkey)]
    end
    CR -->|outbox| PS[Pub/Sub topic] --> SUB[Subscription + dead-letter<br/>mỗi service 1 subscription]
    CR --> GCS[(Cloud Storage hoá đơn<br/>signed URL)]
    CR -.service account.-> SEC[Secret Manager / Cloud KMS]
    CR -.OTel.-> OBS[Cloud Logging + Trace]
    GH[GitHub Actions] -.WIF.-> AR[Artifact Registry] -.Cloud Deploy.-> CR
    PS -.BigQuery subscription.-> BQ[(BigQuery analytics)]
```

### 19.3. Điểm khác biệt đáng chú ý

| Điểm | AWS | Google Cloud |
|---|---|---|
| Vào hệ thống | CloudFront → ALB regional | Một LB global anycast (WAF + CDN gắn trực tiếp) |
| Chạy app | ECS Fargate/EKS trong VPC của bạn | Cloud Run (managed, ngoài VPC) kết nối vào VPC qua Direct VPC egress |
| Kết nối DB | RDS Proxy (gộp kết nối, failover nhanh) | Cloud SQL connector/Auth Proxy (IAM auth, TLS) |
| Fan-out sự kiện | SNS → nhiều SQS | Một topic Pub/Sub → nhiều subscription |
| Analytics | Kinesis Firehose → S3 → Athena/Redshift | Pub/Sub → BigQuery subscription (không cần code) |
| Danh tính | Task role (IAM role) | Service account riêng cho service |

---

## 20. Câu hỏi phỏng vấn

**Q1. IaaS, PaaS, SaaS, serverless khác nhau thế nào? Shared responsibility model là gì?**
Mục 1.1–1.2: ranh giới trách nhiệm dịch chuyển theo mô hình; IAM, dữ liệu, cấu hình luôn là trách nhiệm của khách hàng.

**Q2. Region và Availability Zone là gì? Thiết kế HA cho web app thế nào?**
Mục 2, 15: app ≥ 2–3 AZ sau LB có health check; DB Multi-AZ; stateless app; session ở cache/DB; backup sang region/account khác.

**Q3. Khác biệt lớn nhất giữa VPC của AWS và GCP?**
Mục 8.1: AWS VPC regional, subnet theo AZ; GCP VPC global, subnet theo region; firewall GCP ở cấp VPC theo tag/service account; Cloud NAT phân tán; LB global anycast.

**Q4. Security Group vs NACL?**
Mục 8.1 & `Networking.md` 11.1: stateful/stateless, cấp ENI/subnet, chỉ allow/allow+deny.

**Q5. Ứng dụng chạy trên EC2/GKE truy cập S3/GCS thế nào cho an toàn?**
Mục 3.3: IAM role / instance profile / IRSA / Pod Identity; GKE Workload Identity Federation; không dùng access key/service account key; least privilege theo bucket; IMDSv2.

**Q6. Lambda vs Cloud Run vs ECS/EKS — chọn khi nào?**
Mục 5.3–5.5: mô hình đồng thời, thời gian chạy, cold start, chi phí theo tải, lock-in.

**Q7. Làm sao giảm cold start của Spring Boot trên Lambda?**
Mục 5.4: SnapStart/CRaC, GraalVM native, provisioned concurrency, giảm việc khởi tạo; cẩn thận connection pool → RDS Proxy.

**Q8. S3 có nhất quán mạnh không? Upload file lớn từ client thiết kế thế nào?**
Mục 6.2–6.3: strong read-after-write; presigned URL + multipart upload trực tiếp lên S3; sự kiện S3 → xử lý bất đồng bộ.

**Q9. RDS Multi-AZ vs Read Replica?**
Mục 7.2: Multi-AZ = HA (đồng bộ, standby), Read Replica = scale đọc/DR (bất đồng bộ, có lag).

**Q10. Khi nào dùng DynamoDB thay vì PostgreSQL? Thiết kế khoá thế nào?**
Mục 7.3: access pattern biết trước, quy mô lớn, độ trễ ổn định; partition key phân tán cao; single-table design; không JOIN.

**Q11. SQS vs SNS vs EventBridge vs Kinesis? Pub/Sub tương đương gì?**
Mục 9: queue / fan-out / event bus định tuyến theo nội dung / log có thứ tự; Pub/Sub gộp vai trò SNS+SQS (topic + subscription). Consumer phải idempotent.

**Q12. Thiết kế DR với RPO 5 phút, RTO 30 phút.**
Mục 15.2: Pilot light hoặc warm standby — replica DB cross-region (Aurora Global Database / Cloud SQL cross-region replica), image ở registry nhân bản, IaC dựng compute, DNS failover; diễn tập định kỳ.

**Q13. Hoá đơn AWS tăng gấp đôi tháng này, điều tra thế nào?**
Mục 16: Cost Explorer theo dịch vụ/tag → tìm khoản tăng (thường NAT, data transfer, log, compute bị scale) → billing export truy vấn chi tiết → sửa gốc (VPC endpoint, giảm log, rightsizing) → budget & anomaly alert.

**Q14. Có nên multi-cloud để tránh lock-in?**
Mục 18.4: thường không; một cloud chính + tính di động ở các lớp rẻ (container, K8s, Postgres, OTel, Terraform).

**Q15. Dữ liệu ở GCS/BigQuery bị lộ dù đã cấu hình IAM đúng — còn lớp bảo vệ nào?**
Mục 12: VPC Service Controls (perimeter chống exfiltration), CMEK để thu hồi khoá, Org Policy, audit Data Access logs, Sensitive Data Protection; tương đương AWS: data perimeter bằng SCP/RCP + VPC endpoint policy.

**Q16. Pipeline CI deploy lên cloud không cần secret thế nào?**
Mục 14: OIDC federation (IAM OIDC provider / Workload Identity Federation), giới hạn trust theo repo + branch.

**Q17. ALB thỉnh thoảng trả 502 dù app khoẻ — nguyên nhân hay gặp?**
Mục 8.2: keep-alive timeout của app ngắn hơn idle timeout của LB; app tắt không graceful khi deploy; deregistration delay quá ngắn.

---

## 21. Lộ trình thực hành, chứng chỉ & tài nguyên

### 21.1. Bài lab (dùng free tier/credit; **luôn đặt budget alert trước khi bắt đầu** và xoá tài nguyên sau mỗi bài)

| # | Bài | Tiêu chí đạt |
|---|---|---|
| 1 | Tạo account/project riêng cho lab, bật MFA, SSO/CLI login, **budget alert** | Không dùng root/owner cho việc hằng ngày; nhận được email cảnh báo thử |
| 2 | Dựng VPC 3 tầng (public/app/db, 2 AZ) bằng **Terraform** trên AWS, và VPC tương đương trên GCP | `terraform destroy` rồi `apply` lại ra đúng hạ tầng; DB không có IP public |
| 3 | Deploy service Spring Boot lên **Cloud Run** và lên **ECS Fargate + ALB** | So sánh: thời gian setup, cold start, chi phí ước tính, số dòng IaC |
| 4 | App đọc/ghi S3 và GCS bằng **role/service account**, không có key trong code | `grep` repo không ra credential; quyền chỉ trên 1 bucket |
| 5 | Upload file lớn bằng **presigned/signed URL** + lifecycle rule | File 1GB lên thẳng bucket, app server không tốn RAM |
| 6 | Fan-out sự kiện: SNS→2 SQS (có DLQ) và Pub/Sub topic→2 subscription | Consumer idempotent: gửi trùng message không tạo dữ liệu trùng |
| 7 | GitHub Actions deploy bằng **OIDC** lên cả hai cloud | Repo không có secret cloud nào; branch khác không assume được role |
| 8 | RDS/Cloud SQL HA: kích hoạt failover trong khi chạy tải (k6) | Đo thời gian lỗi; chỉnh HikariCP/retry để giảm lỗi |
| 9 | Đẩy log JSON + trace OpenTelemetry lên CloudWatch/X-Ray và Cloud Logging/Trace | Từ một trace id tìm ra log tương ứng |
| 10 | Đọc billing export, tìm 3 khoản tốn nhất của lab | Viết được đề xuất giảm chi phí cụ thể |

### 21.2. Chứng chỉ (lộ trình gợi ý cho backend engineer)

| Cấp | AWS | Google Cloud | Azure |
|---|---|---|---|
| Nhập môn | Cloud Practitioner | Cloud Digital Leader | AZ-900 Fundamentals |
| Associate (nên bắt đầu ở đây) | **Solutions Architect – Associate**, Developer – Associate | **Associate Cloud Engineer** | AZ-204 Developer, AZ-104 Administrator |
| Professional | Solutions Architect – Professional, DevOps Engineer – Professional | **Professional Cloud Architect**, Professional Cloud Developer, Professional Cloud DevOps Engineer | AZ-305 Solutions Architect Expert |

> Chứng chỉ giúp hệ thống hoá kiến thức và qua vòng lọc CV, nhưng phỏng vấn senior chấm **kinh nghiệm thiết kế & vận hành thật** — làm các bài lab ở trên quan trọng hơn.

### 21.3. Tài nguyên

- **AWS**: [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/); [AWS Architecture Center](https://aws.amazon.com/architecture/); [Amazon Builders' Library](https://aws.amazon.com/builders-library/) (bài viết về timeout, retry, cell-based architecture — rất đáng đọc); [Disaster Recovery of Workloads on AWS (whitepaper)](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-workloads-on-aws.html); *The DynamoDB Book* (Alex DeBrie).
- **Google Cloud**: [Google Cloud Architecture Center](https://cloud.google.com/architecture); [Google Cloud Well-Architected Framework](https://cloud.google.com/architecture/framework); [Compare AWS and Azure services to Google Cloud](https://cloud.google.com/docs/get-started/aws-azure-gcp-service-comparison); [Google SRE books](https://sre.google/books/) (miễn phí); [Spanner: TrueTime and external consistency](https://cloud.google.com/spanner/docs/true-time-external-consistency).
- **Azure**: [Azure Architecture Center](https://learn.microsoft.com/azure/architecture/); [Azure for AWS professionals](https://learn.microsoft.com/azure/architecture/aws-professional/).
- **Trung lập**: [roadmap.sh — AWS](https://roadmap.sh/aws), [roadmap.sh — DevOps](https://roadmap.sh/devops); [Terraform docs](https://developer.hashicorp.com/terraform/docs) / [OpenTofu](https://opentofu.org/); [FinOps Foundation](https://www.finops.org/); [OpenTelemetry](https://opentelemetry.io/); [Cloud Resume Challenge](https://cloudresumechallenge.dev/) (dự án thực hành có ở cả AWS/GCP/Azure).
- **Cập nhật thay đổi dịch vụ**: [AWS What's New](https://aws.amazon.com/new/), [Google Cloud release notes](https://cloud.google.com/release-notes), [App Runner availability change](https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html), [Deployment Manager deprecation](https://docs.cloud.google.com/deployment-manager/docs/deprecations).
