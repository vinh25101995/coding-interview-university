# Bài tập thực hành — Linux, Docker, Kubernetes & CI/CD

Bài tập đi kèm [`DevOps.md`](DevOps.md). Quy ước chung (🎯 📝 ✅ 💡 🧠 🚀, độ khó ⭐) xem [`Labs-OrderLab.md`](Labs-OrderLab.md#-quy-ước-chung-cho-mọi-bài).

- **Phần A** — mini project theo chương. Nhiều bài là bản **chi tiết hoá** của bảng lab ở `DevOps.md` §25.1 (có ghi chú "↔ lab §25.1 #n"), thêm đề bài từng bước và tiêu chí kiểm chứng.
- **Phần B** — mốc M12–M15 của [`order-lab`](Labs-OrderLab.md).

- **Muốn đào sâu hơn?** [`DockerK8s-DeepDive.md`](DockerK8s-DeepDive.md) có các thí nghiệm "đoán trước → chạy → giải thích" mổ từng lớp Docker và control plane K8s (bổ sung cho A3–A16, không trùng).

**Môi trường chung:** Linux (WSL2 được), Docker, [kind](https://kind.sigs.k8s.io) hoặc k3d, `kubectl`, `helm`, `kustomize`, `k6`, [`dive`](https://github.com/wagoodman/dive), `crane`/`skopeo`, `trivy`, `syft`, `cosign`. Một service Spring Boot nhỏ bất kỳ để làm "chuột bạch" (hoặc dùng luôn `order-service`).

```bash
kind create cluster --name lab --config kind-3nodes.yaml   # 1 control-plane + 2 worker
```

### Bảng tiến độ

| # | Bài | Chương | Độ khó | Xong |
|---|---|---|---|---|
| A1 | Thám tử Linux: 4 process có vấn đề | §1 | ⭐⭐ | ☐ |
| A2 | Signal & systemd unit | §1.2, 1.6 | ⭐ | ☐ |
| A3 | Container làm bằng tay: namespace + cgroup + overlayfs | §2 | ⭐⭐⭐ | ☐ |
| A4 | Image: tag vs digest, manifest, layer | §3 | ⭐ | ☐ |
| A5 | Dockerfile từ 800MB xuống < 250MB | §4.1–4.2 | ⭐⭐ | ☐ |
| A6 | PID 1, graceful shutdown & JVM trong container | §4.3–4.4 | ⭐⭐ | ☐ |
| A7 | Compose: network, healthcheck, volume | §5 | ⭐ | ☐ |
| A8 | Nhìn reconcile loop tận mắt | §6 | ⭐ | ☐ |
| A9 | Đủ 5 loại workload | §7 | ⭐⭐ | ☐ |
| A10 | ConfigMap, Secret, PVC | §8 | ⭐ | ☐ |
| A11 | Requests/limits, throttling, HPA | §9 | ⭐⭐ | ☐ |
| A12 | Probe sai → sự cố; rolling update không rớt request | §10 | ⭐⭐ | ☐ |
| A13 | Theo một gói tin qua Service | §11 | ⭐⭐ | ☐ |
| A14 | Bảo mật K8s: securityContext, RBAC, NetworkPolicy | §12 | ⭐⭐ | ☐ |
| A15 | Helm chart và Kustomize overlay cho cùng app | §13 | ⭐⭐ | ☐ |
| A16 | 10 manifest hỏng (troubleshooting drill) | §14 | ⭐⭐ | ☐ |
| A17 | Pipeline CI từ 0 | §15–16 | ⭐⭐ | ☐ |
| A18 | GitOps với Argo CD | §17 | ⭐⭐ | ☐ |
| A19 | Canary có phân tích tự động | §18 | ⭐⭐⭐ | ☐ |
| A20 | Supply chain: SBOM, scan, ký image | §20 | ⭐⭐ | ☐ |
| A21 | Đo DORA metrics từ repo của mình | §21 | ⭐ | ☐ |
| M12–M15 | Mốc `order-lab` | §4–19 | | ☐ |

---

# Phần A — Bài tập theo chương

## A1 — Thám tử Linux: 4 process có vấn đề ⭐⭐

🎯 §1.3–1.5. Đọc `top`, `vmstat`, `pidstat`, `iostat`, `ss`, `lsof`, `/proc`.

📝 **Đề bài:** viết 4 chương trình "có bệnh" (hoặc nhờ người khác viết để bạn không biết trước), chạy trong container có giới hạn tài nguyên, rồi chẩn đoán **chỉ bằng công cụ**:

| # | Bệnh | Ví dụ cài |
| :--- | :--- | :--- |
| 1 | CPU 100% một core | vòng lặp regex backtracking |
| 2 | Rò bộ nhớ → OOM killer | `List<byte[]>` lớn dần |
| 3 | Rò file descriptor | mở file/socket không đóng |
| 4 | Load average cao nhưng CPU thấp | nhiều thread chờ I/O đĩa (`dd oflag=direct`) hoặc NFS treo |

✅ **Tiêu chí đạt:** với mỗi bệnh, bảng "lệnh → con số nhìn thấy → kết luận" (vd. `cat /proc/<pid>/status | grep VmRSS`, `ls /proc/<pid>/fd | wc -l`, `dmesg | grep -i oom`, process ở trạng thái `D`). Giải thích vì sao load average tính cả process trạng thái `D`.

🧠 Page cache "ăn" hết RAM có phải là vấn đề không? Nhìn cột nào trong `free -m`?

---

## A2 — Signal & systemd unit ⭐

🎯 §1.2, §1.6.

📝 **Đề bài:** script bash/Java bắt `SIGTERM` (dọn dẹp, in log, thoát 0), bỏ qua `SIGHUP` hoặc dùng để reload config. Viết systemd unit cho `java -jar app.jar` với `Restart=on-failure`, `MemoryMax=512M`, `LimitNOFILE=65536`, user riêng, `ExecStop` gửi SIGTERM và `TimeoutStopSec=30`.

✅ **Tiêu chí đạt:** `systemctl stop` → log dọn dẹp xuất hiện; `kill -9` → systemd tự restart (xem `journalctl -u`); vượt `MemoryMax` → bị kill và restart. Bảng signal 1, 2, 9, 15 và việc có bắt được không.

---

## A3 — Container làm bằng tay: namespace + cgroup + overlayfs ⭐⭐⭐

🎯 §2. ↔ lab §25.1 #1.

📝 **Đề bài:**

1. Tải rootfs Alpine (`docker export $(docker create alpine)` | tar -x).
2. Overlayfs: `mount -t overlay overlay -o lowerdir=alpine,upperdir=up,workdir=work merged` → sửa file trong `merged`, xem nó nằm ở `up/`.
3. `unshare --pid --fork --mount --uts --net --mount-proc chroot merged /bin/sh` → `ps` chỉ thấy PID 1; đổi hostname không ảnh hưởng host.
4. cgroup v2: tạo `/sys/fs/cgroup/lab`, ghi `memory.max=100M`, `cpu.max="50000 100000"`, đưa PID vào `cgroup.procs`.
5. Nối mạng bằng `veth` vào namespace (dùng lại Networking A3).

✅ **Tiêu chí đạt:** chương trình ăn 200MB bên trong bị OOM kill, host không ảnh hưởng (`memory.events` có `oom_kill 1`); vòng lặp CPU chỉ dùng ~50% một core; viết `mini-docker.sh run <rootfs> <cmd>` gói cả 5 bước.

🧠 Container khác VM ở đâu về kernel? Vì sao container chạy root mà không có user namespace là nguy hiểm?

---

## A4 — Image: tag vs digest, manifest, layer ⭐

🎯 §3.2.

📝 **Đề bài:** `crane manifest eclipse-temurin:21-jre` → đọc manifest list (multi-arch), chọn manifest `linux/amd64`, đọc config + layers. Pull bằng digest `@sha256:…`. Push image của bạn lên registry local (`registry:2`) với tag `v1`, đổi code, push lại cùng tag `v1` → máy khác pull `v1` ra bản nào?

✅ **Tiêu chí đạt:** giải thích bằng output thật vì sao production nên deploy theo **digest** chứ không phải tag; `dive` một image để chỉ ra layer lớn nhất và lệnh Dockerfile tạo ra nó.

---

## A5 — Dockerfile từ 800MB xuống < 250MB ⭐⭐

🎯 §4.1–4.2. ↔ lab §25.1 #2.

📝 **Đề bài:** bắt đầu với Dockerfile "ngây thơ":

```dockerfile
FROM maven:3.9-eclipse-temurin-21
COPY . /app
WORKDIR /app
RUN mvn package
CMD java -jar target/app.jar
```

Tối ưu từng bước, mỗi bước ghi **kích thước image** và **thời gian build lại khi đổi 1 dòng code**: multi-stage → JRE thay JDK → `.dockerignore` → copy `pom.xml` + `dependency:go-offline` trước → BuildKit cache mount `~/.m2` → layered jar (`java -Djarmode=tools … extract --layers`) → user non-root → exec form `ENTRYPOINT`.

✅ **Tiêu chí đạt:** bảng 8 bước; image cuối < 250MB, `docker run --user` không phải root (`id` trong container), rebuild khi đổi code < 20s; `trivy image` không có CVE `CRITICAL` (hoặc ghi lý do chấp nhận).

🚀 Thử `jlink` tạo JRE tối giản hoặc distroless; image native GraalVM — so sánh startup & RSS.

---

## A6 — PID 1, graceful shutdown & JVM trong container ⭐⭐

🎯 §4.3–4.4. ↔ lab §25.1 #3, #5.

📝 **Đề bài:**

1. Cùng app, 2 image: `CMD java -jar app.jar` (shell form → `/bin/sh -c`) và `ENTRYPOINT ["java","-jar","app.jar"]`. `docker stop` mỗi cái: đo thời gian dừng, `@PreDestroy` có chạy không? (`ps` trong container xem PID 1 là ai.)
2. Bật `server.shutdown=graceful`; gửi request dài 5s rồi `docker stop` → request có hoàn tất không?
3. `docker run -m 512m`: in `Runtime.getRuntime().maxMemory()` với mặc định, rồi với `-XX:MaxRAMPercentage=75`. Cấp phát vượt → phân biệt `OutOfMemoryError` (Java heap) với container bị OOMKilled (exit 137). Dùng `-XX:NativeMemoryTracking=summary` + `jcmd VM.native_memory` giải thích RSS > heap.

✅ **Tiêu chí đạt:** bảng thời gian dừng 2 kiểu (≈10s vs < 3s); test request dài không bị cắt; bảng NMT: heap, metaspace, thread stack, code cache… cộng lại ≈ RSS.

---

## A7 — Compose: network, healthcheck, volume ⭐

🎯 §5.

📝 **Đề bài:** compose `app + postgres + redis`. (1) `docker network inspect` → app gọi `postgres` qua DNS nội bộ; đổi tên service → lỗi gì? (2) `depends_on: condition: service_healthy` với `pg_isready`; bỏ healthcheck → app có crash lúc khởi động không? (3) Named volume vs bind mount: `docker compose down` vs `down -v` → dữ liệu còn không? (4) Hai project compose cùng chạy → cô lập network ra sao?

✅ **Tiêu chí đạt:** 4 câu trả lời có output minh chứng; `docker compose up` từ máy sạch chạy được không cần sửa gì.

---

## A8 — Nhìn reconcile loop tận mắt ⭐

🎯 §6. "Desired state vs actual state".

📝 **Đề bài:** Deployment 3 replica. Mở `kubectl get events -w` và `kubectl get pods -w` song song, rồi: xoá 1 pod; `kubectl scale --replicas=5`; sửa tay label của 1 pod cho không khớp selector (pod đó thành "mồ côi", ReplicaSet tạo pod mới); `docker stop` node worker của kind.

✅ **Tiêu chí đạt:** ghi lại chuỗi event và **thành phần nào** (scheduler, kubelet, ReplicaSet controller, node controller) tạo ra event đó. Trả lời câu hỏi kinh điển §6.2 bằng chính log bạn thu được.

---

## A9 — Đủ 5 loại workload ⭐⭐

🎯 §7.

📝 **Đề bài:** Deployment (app), StatefulSet Postgres 1 replica có `volumeClaimTemplates` (xoá pod → dữ liệu còn, tên pod giữ nguyên `pg-0`), DaemonSet (agent log in hostname node mỗi 10s), Job (migration chạy 1 lần, `backoffLimit: 2`), CronJob (backup `pg_dump` mỗi 5 phút, `concurrencyPolicy: Forbid`).

✅ **Tiêu chí đạt:** chứng minh từng đặc tính: DaemonSet có đúng 1 pod/node (thêm node → tự có pod); Job lỗi retry đúng 2 lần; CronJob không chạy chồng khi job trước chậm.

---

## A10 — ConfigMap, Secret, PVC ⭐

🎯 §8.

📝 **Đề bài:** ConfigMap mount thành **file** và thành **env**. Sửa ConfigMap → cái nào thấy giá trị mới mà không restart, sau bao lâu? Secret: `kubectl get secret -o yaml` → base64 không phải mã hoá; bật encryption at rest là gì (đọc, không cần làm). PVC với StorageClass mặc định của kind → xoá pod/PVC, quan sát `reclaimPolicy`.

✅ **Tiêu chí đạt:** bảng file-vs-env; cách bạn chọn để reload config (restart rollout khi hash ConfigMap đổi — Kustomize `configMapGenerator` hoặc annotation checksum Helm).

---

## A11 — Requests/limits, throttling, HPA ⭐⭐

🎯 §9. ↔ lab §25.1 #6, #7.

📝 **Đề bài:**

1. App Spring Boot, `limits.cpu: 200m`. Đo thời gian khởi động và p99 dưới tải so với `1000m`. Xem `container_cpu_cfs_throttled_periods_total` (cài kube-prometheus-stack hoặc đọc `cpu.stat` trong cgroup).
2. Không đặt request → quan sát QoS class `BestEffort` và thứ tự bị evict khi node thiếu RAM.
3. Cài metrics-server, HPA theo CPU 60%; k6 tăng tải → số pod tăng; ngừng tải → giảm (chú ý `stabilizationWindowSeconds`).

✅ **Tiêu chí đạt:** biểu đồ throttling tương quan p99; bảng 3 QoS class; ảnh `kubectl get hpa -w` lúc tăng/giảm.

🧠 Vì sao nhiều team đặt CPU **request** nhưng **không** đặt CPU limit, còn memory thì luôn đặt limit?

---

## A12 — Probe sai → sự cố; rolling update không rớt request ⭐⭐

🎯 §10.

📝 **Đề bài:**

1. Cố tình cấu hình sai và quan sát hậu quả: liveness gọi endpoint kiểm tra **DB** → DB chậm làm mọi pod restart dây chuyền; liveness `initialDelaySeconds` quá ngắn → CrashLoopBackOff khi app khởi động chậm (sửa bằng `startupProbe`); không có readiness → pod nhận traffic trước khi sẵn sàng.
2. Rolling update 3 replica trong khi k6 chạy liên tục: lần 1 không có `preStop`, lần 2 có `preStop: sleep 10` + graceful shutdown + readiness tách bạch (`/actuator/health/readiness`). Đếm request lỗi.
3. `kubectl rollout undo`, `maxSurge`/`maxUnavailable` khác nhau.

✅ **Tiêu chí đạt:** lần 2 có **0** request lỗi trong báo cáo k6; giải thích bằng trình tự dừng pod §10.2 vì sao lần 1 lỗi (endpoint chưa kịp gỡ khỏi Service).

---

## A13 — Theo một gói tin qua Service ⭐⭐

🎯 §11.

📝 **Đề bài:** trong kind: pod A gọi Service `ClusterIP` của B. Vào node (`docker exec -it lab-worker bash`): `iptables-save | grep <service>` tìm chain `KUBE-SVC-…` → `KUBE-SEP-…` (xác suất chọn endpoint). Bắt gói trên `veth` của pod B: IP nguồn là gì? Thử `NodePort`, headless Service (`dig` trả nhiều A record), và Ingress (nginx-ingress).

✅ **Tiêu chí đạt:** sơ đồ đường đi gói tin do bạn vẽ, có tên chain iptables thật; giải thích vì sao `ping` ClusterIP không trả lời.

---

## A14 — Bảo mật K8s: securityContext, RBAC, NetworkPolicy ⭐⭐

🎯 §12.

📝 **Đề bài:**

1. `securityContext`: `runAsNonRoot`, `readOnlyRootFilesystem` (app cần ghi `/tmp` → `emptyDir`), `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`. Bật Pod Security Admission `restricted` cho namespace → thử deploy pod privileged bị từ chối.
2. RBAC: ServiceAccount chỉ được `get/list` ConfigMap trong namespace của nó. Kiểm tra bằng `kubectl auth can-i --as=system:serviceaccount:ns:sa …`. Gọi API server từ trong pod bằng token mount sẵn.
3. NetworkPolicy (kind cần CNI hỗ trợ — cài Calico hoặc Cilium): default deny ingress; chỉ cho `app` → `postgres:5432`. Chứng minh pod khác không kết nối được.

✅ **Tiêu chí đạt:** script test tự động 3 phần (lệnh nào phải thành công, lệnh nào phải thất bại).

---

## A15 — Helm chart và Kustomize overlay cho cùng app ⭐⭐

🎯 §13.

📝 **Đề bài:** đóng gói app bằng **cả hai**: Helm chart (`values-dev.yaml`, `values-prod.yaml`) và Kustomize (`base/` + `overlays/dev`, `overlays/prod` khác nhau ở replica, resource, ConfigMap, image tag).

✅ **Tiêu chí đạt:** `helm template` và `kustomize build` cho prod ra manifest tương đương (so bằng `dyff` hoặc `diff` sau khi sort); `helm lint` sạch; bảng so sánh của riêng bạn: cái nào dễ review diff hơn, cái nào hợp làm chart cho người khác dùng.

---

## A16 — 10 manifest hỏng (troubleshooting drill) ⭐⭐

🎯 §14.

📝 **Đề bài:** viết 10 manifest mỗi cái một lỗi (hoặc nhờ người khác viết), deploy và chẩn đoán chỉ bằng `kubectl describe/logs/get events/exec/port-forward`:

1. Image tag không tồn tại (`ImagePullBackOff`). 2. Lệnh sai → `CrashLoopBackOff`. 3. Memory limit 64Mi cho JVM → `OOMKilled`. 4. Request 64 CPU → `Pending`. 5. Service selector sai label → không có Endpoints. 6. `targetPort` sai. 7. Liveness sai port → restart liên tục. 8. Secret tham chiếu không tồn tại → `CreateContainerConfigError`. 9. PVC không bind được. 10. NetworkPolicy chặn DNS (port 53) → app không resolve được tên.

✅ **Tiêu chí đạt:** bảng: trạng thái nhìn thấy → lệnh dùng → dòng output then chốt → cách sửa. Làm lại sau 1 tuần với thứ tự xáo trộn, mỗi lỗi < 5 phút.

---

## A17 — Pipeline CI từ 0 ⭐⭐

🎯 §15–16.

📝 **Đề bài:** GitHub Actions cho repo Spring Boot: `build + unit test` → `integration test (Testcontainers)` → `build image` (BuildKit cache `type=gha`) → `scan` → `push` với tag = `git sha` (không dùng `latest`). Cache Maven. PR chỉ chạy đến scan; `main` mới push. Branch protection: bắt buộc CI xanh + 1 review.

✅ **Tiêu chí đạt:** pipeline < 8 phút với cache ấm; một PR cố tình làm test đỏ không merge được; artifact có version truy ngược được về commit (`org.opencontainers.image.revision` label). Viết 1 đoạn: trunk-based vs GitFlow cho team 5 người.

---

## A18 — GitOps với Argo CD ⭐⭐

🎯 §17. ↔ lab §25.1 #8.

📝 **Đề bài:** cài Argo CD vào kind. Repo `gitops/` theo bố cục §17.1 (`apps/<service>/overlays/<env>`). CI (A17) sau khi push image sẽ **mở PR** cập nhật tag trong repo gitops (không `kubectl apply` từ CI). Bật auto-sync + self-heal.

✅ **Tiêu chí đạt:** merge PR → staging cập nhật trong < 3 phút; `kubectl edit` tay đổi replica → Argo CD tự trả về (self-heal); `git revert` → rollback; CI **không** có kubeconfig nào.

---

## A19 — Canary có phân tích tự động ⭐⭐⭐

🎯 §18.1–18.2. ↔ lab §25.1 #9.

📝 **Đề bài:** Argo Rollouts canary 10% → 30% → 60% → 100%, mỗi bước 2 phút, `AnalysisTemplate` truy vấn Prometheus tỉ lệ 5xx. Deploy bản lỗi trả 500 với 20% request.

✅ **Tiêu chí đạt:** bản lỗi tự abort ở bước 10% hoặc 30%, traffic quay về bản cũ; tổng request lỗi người dùng thấy < 2% (báo cáo k6); bản tốt đi hết 100% không cần người can thiệp.

---

## A20 — Supply chain: SBOM, scan, ký image ⭐⭐

🎯 §20.

📝 **Đề bài:** trong CI: `syft` tạo SBOM (CycloneDX), `trivy` scan image + filesystem (fail khi `CRITICAL` có bản sửa), `gitleaks` chặn secret (thử commit một chuỗi giống AWS key giả), `cosign sign` bằng keyless OIDC, attach SBOM attestation. Cluster: policy (Kyverno hoặc `sigstore/policy-controller`) chỉ cho chạy image đã ký. Pin mọi GitHub Action theo **commit SHA**.

✅ **Tiêu chí đạt:** image không ký bị cluster từ chối; commit chứa secret giả bị CI chặn; `cosign verify` thành công với identity của workflow.

---

## A21 — Đo DORA metrics từ repo của mình ⭐

🎯 §21.

📝 **Đề bài:** script (GitHub API hoặc `git log` + lịch sử Argo CD) tính 4 chỉ số trong 30 ngày của `order-lab`: deployment frequency, lead time for changes (commit → production), change failure rate (deploy bị rollback/hotfix), time to restore.

✅ **Tiêu chí đạt:** bảng 4 chỉ số + xếp hạng theo mức của DORA; 1 đề xuất cải thiện cụ thể cho chỉ số yếu nhất.

---

# Phần B — Mốc `order-lab`

## M12 — Image production-ready + compose đầy đủ ⭐⭐

🎯 §4–5. Tiếp từ M10.

📝 **Đề bài:** áp dụng A5–A6 cho `order-service`, `notification-service`, `payment-mock`. `infra/docker-compose.yml` chạy đủ hệ thống M10 (nginx TLS, app ×3, Postgres, Redis, Kafka, Prometheus, Grafana) với healthcheck, giới hạn tài nguyên, `restart: unless-stopped`.

✅ **Tiêu chí đạt:** mỗi image < 250MB, non-root, exec form; `docker compose up` từ máy sạch → k6 smoke xanh; `docker compose stop order-service-1` khi đang tải → 0 request lỗi (graceful shutdown + nginx retry upstream cho request idempotent).

## M13 — Chạy trên Kubernetes (kind) ⭐⭐⭐

🎯 §6–14.

📝 **Đề bài:**

- Kustomize `base` + overlay `dev`/`prod` cho 3 service. Postgres bằng operator (CloudNativePG) hoặc Bitnami chart; Kafka bằng Strimzi.
- Mỗi Deployment: requests/limits, 3 probe đúng (A12), `preStop`, PDB `minAvailable: 2`, `topologySpreadConstraints` theo node, securityContext (A14), NetworkPolicy chỉ mở luồng cần thiết.
- HPA cho `order-service` theo CPU; KEDA cho `notification-service` theo consumer lag (↔ lab §25.1 #7).
- Ingress (nginx-ingress) + cert-manager cert tự ký.

✅ **Tiêu chí đạt:** `kubectl drain` một worker khi k6 chạy → 0 request lỗi; bơm 100k đơn → `notification-service` tăng tới số partition rồi giảm về; checklist §23 "production-ready" tự chấm, mỗi mục ghi bằng chứng.

## M14 — CI + GitOps ⭐⭐⭐

🎯 §15–17, §19.

📝 **Đề bài:** áp dụng A17 + A18 cho monorepo `order-lab` (chỉ build service có thay đổi — `paths` filter). Môi trường `staging` auto-sync, `prod` cần PR được approve trong repo gitops.

✅ **Tiêu chí đạt:** merge PR đổi code `order-service` → chỉ image `order-service` build lại, staging cập nhật tự động, prod chỉ đổi sau khi approve PR; repo không chứa secret (dùng Sealed Secrets hoặc External Secrets).

## M15 — Canary + migration expand/contract khi đang tải ⭐⭐⭐

🎯 §18. Ghép với M4. ↔ lab §25.1 #9, #10.

📝 **Đề bài:** chuyển `order-service` sang Argo Rollouts canary (A19). Thực hiện lại migration tách cột của M4, nhưng lần này **mỗi bước expand/migrate/contract là một lần deploy canary** qua GitOps, Flyway chạy bằng Job trước rollout (Argo CD sync wave / hook `PreSync`).

✅ **Tiêu chí đạt:** toàn bộ quá trình (≥ 3 lần deploy) dưới k6 liên tục: 0 request lỗi; trong lúc canary 2 phiên bản code cùng chạy với cùng schema mà không lỗi — viết bảng "phiên bản code × phiên bản schema" chứng minh mọi cặp đều tương thích; deploy một bản lỗi cố ý ở giữa → abort tự động, dữ liệu không hỏng.
