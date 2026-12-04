# 🔬 Docker & Kubernetes chuyên sâu: dùng thành thạo và tự tay mổ kiến trúc

> **File này để làm gì?** [`DevOps.md`](DevOps.md) trả lời *"cái gì và vì sao"*. [`DevOps-Exercises.md`](DevOps-Exercises.md) cho bài tập theo chương. Còn file này đi **một tầng sâu hơn**: bạn tự tay mở từng lớp của Docker và Kubernetes, **tắt từng thành phần** để xem hệ thống hỏng ra sao, đọc thẳng dữ liệu trong etcd, nói chuyện trực tiếp với API server, rồi tự viết một controller nhỏ.
>
> Học xong, bạn không chỉ "gõ đúng lệnh". Bạn sẽ **đoán trước được** hệ thống phản ứng thế nào, và khi có sự cố thì biết nhìn vào đâu.

| Tài liệu | Vai trò | Dùng khi |
| :--- | :--- | :--- |
| [`DevOps.md`](DevOps.md) §2–§14 | Lý thuyết: namespace, image, Dockerfile, control plane, workload, probe… | Đọc trước, mỗi lab đều ghi § tương ứng |
| [`DevOps-Exercises.md`](DevOps-Exercises.md) A3–A16 | Bài tập theo chương (có tiêu chí đạt) | Làm song song |
| **File này** D1–D10, K1–K12 | Thí nghiệm mổ xẻ: **đoán → chạy → so sánh → giải thích** | Khi muốn hiểu "bên dưới thật sự xảy ra gì" |
| [`Labs-OrderLab.md`](Labs-OrderLab.md) M12–M13 | Áp vào project thật `order-lab` | Sau khi xong file này |

---

## 📖 Cách dùng file này

Mỗi lab có cùng một nhịp:

| Ký hiệu | Việc của bạn |
| :--- | :--- |
| 🎯 **Câu hỏi lớn** | Điều lab này giúp bạn tự trả lời được |
| 🔮 **Đoán trước** | Ghi dự đoán vào `NOTES.md` **trước khi chạy**. Sai cũng được, sai càng tốt |
| 🔬 **Làm** | Chạy lệnh, quan sát |
| 💬 **Giải thích** | Bấm mở **sau khi** đã chạy và so với dự đoán |
| 🧠 **Tự kiểm tra** | Trả lời bằng lời của bạn, rồi mới mở đáp án |
| 🔁 **Biến thể** | Đổi một điều kiện, đoán lại, chạy lại |

> 💡 **Vì sao giải thích bị giấu?** Nếu đọc giải thích trước, bạn sẽ có *cảm giác* là đã hiểu, nhưng não chưa phải làm gì cả. Còn khi đoán sai rồi tự thấy kết quả khác, chính chỗ lệch đó là thứ bạn nhớ lâu nhất. Nếu bí quá 15 phút thì cứ mở ra, không sao.

**Quy tắc an toàn:** mọi lab chạy trên **cluster kind của riêng bạn**. Các thao tác như sửa thẳng etcd, dời file manifest của control plane, hay xoá finalizer **chỉ làm trong lab**, đừng bao giờ làm trên cluster thật.

---

## Mục lục

**0.** [Chuẩn bị môi trường (Windows + WSL2)](#0-chuẩn-bị-môi-trường-windows--wsl2)

**Phần I — Docker: dùng thành thạo, hiểu tới đáy**
- [D1. Container chỉ là một process](#d1-container-chỉ-là-một-process)
- [D2. Image, layer và copy-on-write](#d2-image-layer-và-copy-on-write)
- [D3. Build cache: dự đoán bước nào chạy lại](#d3-build-cache-dự-đoán-bước-nào-chạy-lại)
- [D4. Giới hạn tài nguyên: cgroup, OOM, pids](#d4-giới-hạn-tài-nguyên-cgroup-oom-pids)
- [D5. Signal, vòng đời và exit code qua `docker events`](#d5-signal-vòng-đời-và-exit-code-qua-docker-events)
- [D6. Mạng: DNS nội bộ, alias, publish port](#d6-mạng-dns-nội-bộ-alias-publish-port)
- [D7. Lưu trữ: volume, bind mount, read-only](#d7-lưu-trữ-volume-bind-mount-read-only)
- [D8. Compose chuyên sâu](#d8-compose-chuyên-sâu)
- [D9. Hộp đồ nghề debug, log và bẫy trên Windows](#d9-hộp-đồ-nghề-debug-log-và-bẫy-trên-windows)
- [D10. Cây cầu sang Kubernetes: cờ `docker run` ↔ field trong Pod](#d10-cây-cầu-sang-kubernetes-cờ-docker-run--field-trong-pod)

**Phần II — Kubernetes: tự tay mổ kiến trúc**
- [K0. Bản đồ: mọi thứ đi qua API server](#k0-bản-đồ-mọi-thứ-đi-qua-api-server)
- [K1. Mổ cluster kind: node là container, control plane là static pod](#k1-mổ-cluster-kind-node-là-container-control-plane-là-static-pod)
- [K2. Nói chuyện trực tiếp với API server](#k2-nói-chuyện-trực-tiếp-với-api-server)
- [K3. Đọc thẳng etcd](#k3-đọc-thẳng-etcd)
- [K4. resourceVersion, generation và conditions](#k4-resourceversion-generation-và-conditions)
- [K5. Tắt từng controller để thấy vai trò của nó](#k5-tắt-từng-controller-để-thấy-vai-trò-của-nó)
- [K6. Scheduler: filter, score, taint và preemption](#k6-scheduler-filter-score-taint-và-preemption)
- [K7. kubelet và node: sandbox, cgroup, khi node chết](#k7-kubelet-và-node-sandbox-cgroup-khi-node-chết)
- [K8. Admission: chặn và sửa object trước khi lưu](#k8-admission-chặn-và-sửa-object-trước-khi-lưu)
- [K9. Garbage collection, ownerReferences và finalizer](#k9-garbage-collection-ownerreferences-và-finalizer)
- [K10. Server-side apply: ai sở hữu field nào](#k10-server-side-apply-ai-sở-hữu-field-nào)
- [K11. Tự viết một controller (CRD + vòng reconcile)](#k11-tự-viết-một-controller-crd--vòng-reconcile)
- [K12. Capstone: dựng lại dòng thời gian của `kubectl apply`](#k12-capstone-dựng-lại-dòng-thời-gian-của-kubectl-apply)

**Phần III —** [Lộ trình 3 tuần, câu hỏi tổng hợp, cheat sheet](#phần-iii--lộ-trình-củng-cố-và-tra-cứu)

---

## 0. Chuẩn bị môi trường (Windows + WSL2)

**Làm mọi lab trong terminal Ubuntu của WSL2**, không làm trong PowerShell hay Git Bash. Lý do: lệnh Linux (`jq`, `strings`, `time`…) có sẵn, đường dẫn không bị đổi ngầm, và bind mount nhanh hơn nhiều (xem D9).

```bash
# 1) Docker Desktop: Settings → Resources → WSL integration → bật cho distro Ubuntu
docker version            # thấy cả Client và Server là được

# 2) Công cụ
sudo apt update && sudo apt install -y jq binutils    # binutils có lệnh `strings`
curl -LO "https://dl.k8s.io/release/$(curl -Ls https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install kubectl /usr/local/bin/ && rm kubectl
# kind: tải binary theo hướng dẫn "Quick Start" tại https://kind.sigs.k8s.io rồi `sudo install kind /usr/local/bin/`

# 3) Thư mục lab nằm trong filesystem của WSL, KHÔNG nằm ở /mnt/c/...
mkdir -p ~/k8s-lab && cd ~/k8s-lab
```

Tạo cluster 3 node (giống file `kind-3nodes.yaml` trong `DevOps-Exercises.md`):

```yaml
# ~/k8s-lab/kind-3nodes.yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
  - role: worker
```

```bash
kind create cluster --name lab --config kind-3nodes.yaml
kubectl get nodes -o wide
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
```

🔮 **Câu hỏi khởi động:** lệnh `docker ps` ở trên sẽ in ra gì? Kubernetes "chạy" ở đâu trên máy bạn?

<details>
<summary>💬 Giải thích</summary>

Bạn sẽ thấy 3 container `lab-control-plane`, `lab-worker`, `lab-worker2`. Với kind, **mỗi node Kubernetes là một container Docker**. Trong mỗi container đó lại có systemd, containerd và kubelet, và chính containerd này chạy các pod của bạn ("container lồng trong container"). Nhờ vậy bạn có thể `docker exec` vào một "node" để xem bên trong, hoặc `docker stop` nó để giả lập node chết. Phần II dùng mẹo này rất nhiều.
</details>

---

# Phần I — Docker: dùng thành thạo, hiểu tới đáy

Mô hình cần giữ trong đầu khi dùng Docker Desktop trên Windows:

```
 Windows ── docker CLI (Windows hoặc WSL Ubuntu)
              │  socket / named pipe
              ▼
 ┌──────────── VM Linux của Docker Desktop (WSL2) ─────────────┐
 │ dockerd ──► containerd ──► shim ──► runc ──► PROCESS của bạn │  ← "host" mà container thấy
 │   (kernel Linux này cấp namespace + cgroup + overlayfs)      │
 └──────────────────────────────────────────────────────────────┘
```

> "Host" của container **không phải Windows** mà là VM Linux bên trong Docker Desktop. Nhớ câu này thì sẽ hiểu vì sao Task Manager không thấy process của container, vì sao `localhost` trong container không phải Windows, và vì sao file ở `C:\` mount vào lại chậm.

---

## D1. Container chỉ là một process

🎯 **Câu hỏi lớn:** "container" thật ra là cái gì, nếu không phải một máy ảo nhỏ? (Lý thuyết: `DevOps.md` §2, §2.5)

🔮 **Đoán trước:**
1. Bên trong container `sleeper`, process `sleep` có PID bao nhiêu?
2. Từ một container khác chạy với `--pid=host`, bạn có thấy process `sleep` đó không? Nếu thấy thì nó có PID bao nhiêu?
3. Một container "mượn" mạng của `sleeper` (`--network container:sleeper`) sẽ có địa chỉ IP gì?

🔬 **Làm:**

```bash
docker run -d --name sleeper alpine sleep 1000

docker exec sleeper ps                          # nhìn từ BÊN TRONG
docker top sleeper                              # nhìn từ phía "host" (VM)
docker inspect -f '{{.State.Pid}}' sleeper      # PID thật trên VM

docker run --rm --pid=host alpine ps -o pid,comm | grep sleep

docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' sleeper
docker run --rm --network container:sleeper alpine ip -4 addr show eth0
```

<details>
<summary>💬 Giải thích</summary>

- Bên trong container, `sleep` là **PID 1** vì nó ở trong một **PID namespace** riêng. Từ VM nhìn vào (`--pid=host`), nó là một process bình thường với PID lớn, đúng bằng `.State.Pid`. Hai con số khác nhau nhưng chỉ là **một process**, nhìn qua hai "cửa sổ".
- Container thứ hai join **network namespace** của `sleeper`, nên thấy cùng `eth0` và cùng IP. Pod trong Kubernetes hoạt động y như vậy: mọi container trong pod dùng chung network namespace của container `pause`, nên gọi nhau qua `localhost` được.
- Kết luận: **container = process + namespace (giới hạn những gì nó thấy) + cgroup (giới hạn những gì nó được dùng) + rootfs riêng (overlayfs)**. Không có kernel riêng, cũng không có "máy" riêng.
</details>

🔁 **Biến thể:** chạy `docker run --rm -it --network container:sleeper nicolaka/netshoot` rồi gõ `ss -tlnp`, `ip route`. Đây là cách debug mạng cho một container không có shell. Kubernetes cũng có cách tương tự là `kubectl debug` (D9, K7).

🧹 `docker rm -f sleeper`

---

## D2. Image, layer và copy-on-write

🎯 **Câu hỏi lớn:** image được lưu dưới dạng gì? Container ghi file vào đâu? (`DevOps.md` §2.3, §3.2)

🔮 **Đoán trước:**
1. Image `eclipse-temurin:21-jre` gồm mấy layer? Layer nào lớn nhất, và lệnh nào tạo ra nó?
2. Dockerfile có `RUN curl -o big.bin <file 100MB>`, rồi ở dòng sau có `RUN rm big.bin`. Image cuối cùng có nhỏ lại 100MB không?
3. Trong một container đang chạy, bạn tạo một file, xoá một file có sẵn và sửa một file có sẵn. `docker diff` sẽ hiện gì?

🔬 **Làm:**

```bash
docker pull eclipse-temurin:21-jre
docker history eclipse-temurin:21-jre                 # mỗi dòng ≈ một lệnh Dockerfile; cột SIZE
docker image inspect eclipse-temurin:21-jre -f '{{json .RootFS.Layers}}' | jq length

# Mở image ra xem bằng mắt
mkdir -p /tmp/img && docker save eclipse-temurin:21-jre -o /tmp/img/jre.tar
tar -xf /tmp/img/jre.tar -C /tmp/img && ls /tmp/img
# Tuỳ phiên bản Docker sẽ có manifest.json và/hoặc index.json + blobs/sha256/
jq . /tmp/img/manifest.json 2>/dev/null || jq . /tmp/img/index.json

# Copy-on-write
docker run -d --name cow alpine sleep 1000
docker exec cow sh -c 'echo hi > /root/new.txt && rm /etc/alpine-release && echo "# sua" >> /etc/profile'
docker diff cow
```

<details>
<summary>💬 Giải thích</summary>

- Image gồm **manifest** (danh sách layer), **config** (env, entrypoint, user…) và các **layer** là file tar. Mọi thứ được định danh bằng `sha256` của nội dung.
- Mỗi layer chỉ **cộng thêm** vào layer trước. `RUN rm big.bin` không xoá được dữ liệu ở layer cũ mà chỉ thêm một "whiteout" (dấu hiệu "file này đã bị xoá") để che file đi. Vì vậy **image không nhỏ lại**, và nếu đó là file secret thì **ai pull image cũng lấy ra được**. Muốn tải và xoá trong cùng một layer thì phải làm trong **cùng một `RUN`**, hoặc dùng multi-stage.
- `docker diff` cho thấy layer ghi của container: `A` (added), `C` (changed), `D` (deleted). Khi sửa `/etc/profile`, overlayfs **chép file lên layer ghi rồi mới sửa** (copy-on-write). Layer của image vẫn nguyên, nên 100 container dùng chung một image chỉ tốn đĩa cho phần khác nhau của từng container.
- Layer ghi **mất theo container** khi `docker rm`. Dữ liệu cần giữ phải nằm trong volume (D7).
</details>

🧠 **Tự kiểm tra:** vì sao hai image khác nhau cùng dựa trên `eclipse-temurin:21-jre` pull về lại nhanh hơn image thứ nhất?

<details><summary>Đáp án</summary>

Các layer được định danh theo nội dung (digest). Layer chung với image đã có trên máy thì không cần tải lại (`Already exists`). Registry và đĩa đều chỉ lưu mỗi layer một lần.
</details>

🧹 `docker rm -f cow`

---

## D3. Build cache: dự đoán bước nào chạy lại

🎯 **Câu hỏi lớn:** khi nào Docker dùng lại cache, khi nào build lại, và vì sao một thay đổi nhỏ có khi làm build lại cả thế giới? (`DevOps.md` §4.1)

Tạo một project "đồ chơi" để thấy rõ, vì build Java thật thì chậm, khó quan sát:

```bash
mkdir -p ~/k8s-lab/cache-lab/src && cd ~/k8s-lab/cache-lab
echo "spring-web 3.3" > deps.txt
echo 'echo "hello"' > src/app.sh
echo "# readme" > README.md
cat > Dockerfile <<'EOF'
# syntax=docker/dockerfile:1
FROM alpine:3.20
ARG BUILD_NOTE=v1
RUN echo "Buoc A: cai cong cu he thong (gia lap cham)" && sleep 5
COPY deps.txt /app/deps.txt
RUN echo "Buoc B: tai dependency theo deps.txt" && sleep 5
COPY . /app
RUN echo "Buoc C: build voi note=$BUILD_NOTE" && sleep 2
EOF
docker build --progress=plain -t cache-lab .      # lần đầu: chạy hết
```

🔮 **Đoán trước:** với **từng** thay đổi dưới đây (làm lần lượt, mỗi lần build lại), những bước nào in ra `CACHED`, bước nào chạy lại? Ghi bảng A / B / C vào `NOTES.md`.

| # | Thay đổi | Dự đoán của bạn | Thực tế |
|---|---|---|---|
| 1 | Không đổi gì | | |
| 2 | Sửa `README.md` | | |
| 3 | Tạo `.dockerignore` chứa `README.md`, build một lần, **rồi** sửa `README.md` | | |
| 4 | `touch deps.txt` (không đổi nội dung) | | |
| 5 | Sửa nội dung `deps.txt` | | |
| 6 | `docker build --build-arg BUILD_NOTE=v2 ...` | | |

🔬 **Làm:** sau mỗi thay đổi chạy `docker build --progress=plain -t cache-lab . 2>&1 | grep -E 'CACHED|Buoc'`.

<details>
<summary>💬 Giải thích</summary>

Ba quy tắc giải thích hết bảng trên:

1. **`COPY`/`ADD`: cache key là checksum *nội dung* các file được copy.** Thời gian sửa file (mtime) không tính, nên `touch` vẫn `CACHED` (#4). Sửa `README.md` làm `COPY . /app` đổi, nên C chạy lại (#2). Khi đã đưa `README.md` vào `.dockerignore` thì file này không còn trong build context, sửa nó không ảnh hưởng gì (#3).
2. **`RUN`: cache key chỉ là *chuỗi lệnh* (cộng với layer trước nó).** Docker không biết lệnh đó tải gì từ Internet. Vì vậy `RUN apt-get update` có thể bị cache **mãi mãi** và dần cũ đi. Muốn làm mới thì phải `--no-cache` hoặc đổi chuỗi lệnh.
3. **Một bước đã miss cache thì mọi bước sau nó đều chạy lại** (#5: B, COPY ., C đều chạy lại).

**Bẫy ở #6:** nhiều người đoán chỉ C chạy lại, nhưng thật ra **A cũng chạy lại**. Lý do: `ARG` được đưa vào môi trường của **mọi `RUN` phía sau chỗ khai báo**, nên giá trị đổi thì cache miss ngay ở `RUN` đầu tiên sau `ARG`. Cách sửa: **khai báo `ARG` ngay trước bước cần nó**. Đây chính là lý do mẫu Dockerfile Spring Boot copy `pom.xml` và tải dependency *trước* khi copy `src`.
</details>

**Secret lúc build: cách sai và cách đúng**

```bash
echo "ghp_TOKEN_GIA_123" > token.txt && echo "token.txt" >> .dockerignore

# Cách SAI: truyền bằng ARG
docker build -t leak --build-arg TOKEN=$(cat token.txt) -f- . <<'EOF'
FROM alpine:3.20
ARG TOKEN
RUN echo "dung token de tai private package..." > /dev/null
EOF
docker history --no-trunc leak | grep -o 'TOKEN=[^ ]*'      # 🔮 có lộ không?

# Cách ĐÚNG: secret mount, chỉ tồn tại trong lúc RUN
docker build -t noleak --secret id=token,src=token.txt -f- . <<'EOF'
FROM alpine:3.20
RUN --mount=type=secret,id=token sh -c 'echo "token dai $(wc -c < /run/secrets/token) byte"'
EOF
docker history --no-trunc noleak | grep -c ghp_                 # 🔮 bao nhiêu?
```

<details>
<summary>💬 Giải thích</summary>

Với `ARG`, giá trị nằm trong metadata của layer và hiện ra trong `docker history` dưới dạng `|1 TOKEN=ghp_...`. Còn `--mount=type=secret` gắn file vào `/run/secrets/token` **chỉ trong lúc bước `RUN` đó chạy**, nên không có layer nào chứa nó. Trong CI cũng dùng đúng cách này (GitHub Actions: `docker/build-push-action` với `secrets:`).
</details>

**Cache trong CI:** runner CI thường là máy trắng, không có cache local. Hai cách phổ biến:

```bash
# Có thể cần builder kiểu docker-container: docker buildx create --use
docker buildx build \
  --cache-from type=registry,ref=ghcr.io/<you>/app:buildcache \
  --cache-to   type=registry,ref=ghcr.io/<you>/app:buildcache,mode=max \
  -t ghcr.io/<you>/app:$(git rev-parse --short HEAD) --push .
# GitHub Actions: type=gha (DevOps-Exercises A17)
```

🧠 **Tự kiểm tra:** build trên máy bạn mất 20 giây, nhưng trên CI lần nào cũng mất 6 phút. Bạn kiểm tra những gì, theo thứ tự nào?

<details><summary>Đáp án gợi ý</summary>

(1) Log CI có `CACHED` không? Nếu không có thì CI chưa có cache, cần thêm `--cache-from/--cache-to`. (2) Dòng `transferring context: …MB` có lớn không? Nếu lớn thì thiếu `.dockerignore` (`target/`, `.git`). (3) Có `ARG`/`LABEL` chứa git SHA hay thời gian build đặt ở *đầu* Dockerfile không? Nếu có thì nó làm miss cache mọi bước phía sau, cần dời xuống cuối. (4) Có copy toàn bộ source trước bước tải dependency không?
</details>

---

## D4. Giới hạn tài nguyên: cgroup, OOM, pids

🎯 **Câu hỏi lớn:** `-m 256m --cpus 0.5` thật ra ghi gì vào kernel? Khi vượt giới hạn thì chuyện gì xảy ra? (`DevOps.md` §2.2, §4.4)

🔮 **Đoán trước:**
1. File `/sys/fs/cgroup/cpu.max` trong container chạy với `--cpus 0.5` chứa gì?
2. Một process Python cấp phát 200MB trong container `-m 64m`: nó nhận lỗi `MemoryError` hay bị giết? Exit code là bao nhiêu?
3. Container `--pids-limit 10` cố tạo 20 process: chuyện gì xảy ra với container đó và với máy?

🔬 **Làm:**

```bash
docker run --rm -m 256m --cpus 0.5 alpine cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/cpu.max

docker run --name oom -m 64m python:3.12-alpine \
  python -c "a = b'x' * (200*1024*1024); print('song sot')"
docker inspect oom -f 'OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}'

docker run --rm --pids-limit 10 alpine sh -c 'for i in $(seq 20); do sleep 30 & done; wait'

docker run -d --name busy --cpus 0.5 alpine sh -c 'while :; do :; done'
docker stats --no-stream busy          # 🔮 CPU % bao nhiêu?
```

<details>
<summary>💬 Giải thích</summary>

- `memory.max` = `268435456` (256 × 1024²). `cpu.max` = `50000 100000`, nghĩa là **được chạy 50ms trong mỗi chu kỳ 100ms**. CPU limit không "làm CPU chậm đi" mà là **cho chạy rồi bắt dừng** (throttle). Đây là nguồn gốc của p99 tăng vọt khi đặt CPU limit thấp trên K8s (`DevOps-Exercises` A11).
- Python **không** nhận `MemoryError`. Linux cho phép cấp phát vượt (overcommit), nhưng khi các trang nhớ thật sự được ghi và cgroup vượt `memory.max` thì **OOM killer của kernel** gửi `SIGKILL`. Kết quả: exit code **137** (128 + 9), `OOMKilled=true`. Trên K8s thì đây là `OOMKilled` trong `kubectl describe pod`.
- `--pids-limit` làm `fork` thất bại (`can't fork: Resource temporarily unavailable`) **chỉ trong container đó**. Máy vẫn ổn. Đây là cách chặn fork bomb.
- `docker stats` cho thấy khoảng **50%** của một core.
</details>

🔁 **Biến thể (Java):** chạy image Spring Boot của bạn với `-m 512m`, in `Runtime.getRuntime().maxMemory()`. Sau đó làm tiếp `DevOps-Exercises` A6 phần 3.

🧹 `docker rm -f oom busy`

---

## D5. Signal, vòng đời và exit code qua `docker events`

🎯 **Câu hỏi lớn:** `docker stop` thật ra làm gì, theo trình tự nào? (`DevOps.md` §4.3)

🔮 **Đoán trước:**
1. `docker stop` một container `alpine sleep 1000` mất bao lâu? Exit code là bao nhiêu?
2. Cũng container đó nhưng chạy thêm `--init`: mất bao lâu, exit code bao nhiêu?
3. Container `--restart on-failure:3` chạy một lệnh luôn `exit 1`: sau một phút, `RestartCount` là bao nhiêu và container đang ở trạng thái nào?

🔬 **Làm:** mở **terminal 1**:

```bash
docker events --filter type=container --format '{{.Time}} {{.Action}} {{.Actor.Attributes.name}} {{.Actor.Attributes.signal}}{{.Actor.Attributes.exitCode}}'
```

Terminal 2:

```bash
docker run -d --name sig1 alpine sleep 1000
time docker stop sig1
docker run -d --init --name sig2 alpine sleep 1000
time docker stop sig2
docker inspect sig1 sig2 -f '{{.Name}} exit={{.State.ExitCode}}'

docker run -d --name flaky --restart on-failure:3 alpine sh -c 'echo chay; exit 1'
sleep 60; docker inspect flaky -f 'restarts={{.RestartCount}} status={{.State.Status}}'
docker logs flaky
```

<details>
<summary>💬 Giải thích</summary>

- Trình tự của `docker stop`: gửi **SIGTERM** (`kill … signal=15` trong events), chờ **10 giây**, nếu chưa dừng thì gửi **SIGKILL** (`signal=9`), sau đó là `die exitCode=…`.
- `sig1` mất khoảng **10 giây**, exit **137**. Lý do: `sleep` đang là PID 1, mà kernel **không áp hành động mặc định** của signal cho PID 1 trong namespace. PID 1 chỉ chết vì SIGTERM nếu nó *tự cài handler*, và `sleep` không cài. Java với exec form `ENTRYPOINT ["java", …]` thì có cài handler (shutdown hook), nên dừng gọn.
- `sig2` mất **dưới 1 giây**, exit **143** (128 + 15). `--init` đặt `tini` làm PID 1, tini chuyển SIGTERM cho `sleep` (lúc này không còn là PID 1, nên hành động mặc định "chết" có hiệu lực).
- `flaky`: `restarts=3`, `status=exited`. Khoảng chờ giữa các lần restart tăng dần, và đây chính là bản nhỏ của `CrashLoopBackOff` trong K8s.

**Bảng exit code cần thuộc:**

| Code | Nghĩa | Thường gặp khi |
|---|---|---|
| 0 | Thoát bình thường | Job xong |
| 1 | Lỗi của ứng dụng | Exception không bắt, sai config |
| 125 | `docker run` tự nó lỗi | Sai cờ, trùng tên container |
| 126 | Lệnh không chạy được | Thiếu quyền thực thi (`chmod +x`) |
| 127 | Không tìm thấy lệnh | Sai `ENTRYPOINT`, thiếu binary trong image distroless |
| 137 | Bị SIGKILL | OOM, hoặc hết thời gian chờ sau SIGTERM |
| 143 | Bị SIGTERM và thoát | Dừng gọn bình thường |
</details>

🧹 `docker rm -f sig1 sig2 flaky`

---

## D6. Mạng: DNS nội bộ, alias, publish port

🎯 **Câu hỏi lớn:** vì sao trong Compose gọi `http://db:5432` được, còn hai container `docker run` bình thường thì không gọi nhau bằng tên được? (`DevOps.md` §5.1)

🔮 **Đoán trước:**
1. Hai container cùng nằm trên network `bridge` mặc định: gọi nhau bằng **tên** được không?
2. Trên một network tự tạo, file `/etc/resolv.conf` trong container trỏ tới DNS server nào?
3. Hai container cùng mang `--network-alias api`: `nslookup api` trả về mấy địa chỉ?

🔬 **Làm:**

```bash
docker run -d --name web1 nginx:alpine
docker run --rm alpine sh -c 'wget -qO- -T 2 http://web1 >/dev/null && echo OK || echo "KHONG goi duoc"'

docker network create labnet
docker run -d --name web2 --network labnet nginx:alpine
docker run --rm --network labnet alpine sh -c 'cat /etc/resolv.conf; wget -qO- -T 2 http://web2 | head -n 4'

docker run -d --network labnet --network-alias api --name api1 nginx:alpine
docker run -d --network labnet --network-alias api --name api2 nginx:alpine
docker run --rm --network labnet alpine nslookup api

# Publish port: thử từ trình duyệt Windows http://localhost:8080
docker run -d --name pub -p 127.0.0.1:8080:80 nginx:alpine
# Từ container gọi ngược ra một dịch vụ chạy trên Windows (vd. Postgres cài trên Windows):
docker run --rm alpine nslookup host.docker.internal
```

<details>
<summary>💬 Giải thích</summary>

- Network `bridge` mặc định **không có DNS theo tên**, đây là thiết kế cũ được giữ lại để tương thích. Network do người dùng tạo (và mọi network do Compose tạo) có **DNS nhúng ở `127.0.0.11`**, phân giải tên container, tên service và alias.
- Alias chung cho nhiều container nghĩa là DNS trả về **nhiều IP**, client tự chọn. Kubernetes cũng làm y như vậy với **headless Service** (`clusterIP: None`).
- `-p 127.0.0.1:8080:80` chỉ mở trên loopback. Nếu viết `-p 8080:80` thì Docker bind `0.0.0.0`, tức là mọi interface. Trên server Linux, cách này còn **vượt qua firewall** (UFW) vì Docker tự chèn rule iptables.
- `host.docker.internal` là tên đặc biệt của Docker Desktop, trỏ về máy Windows. Trong container, `localhost` là **chính container đó**.
</details>

🧹 `docker rm -f web1 web2 api1 api2 pub && docker network rm labnet`

---

## D7. Lưu trữ: volume, bind mount, read-only

🎯 **Câu hỏi lớn:** dữ liệu sống ở đâu, ai sở hữu nó, và vì sao app non-root hay gặp `Permission denied`? (`DevOps.md` §5.2)

🔮 **Đoán trước:**
1. Mount một **named volume rỗng** vào `/usr/share/nginx/html` của nginx: `ls` thấy gì?
2. Bind mount một **thư mục rỗng trên host** vào cùng chỗ đó: `ls` thấy gì?
3. `docker run --read-only alpine touch /x` thì sao? Còn `touch /tmp/x` khi có thêm `--tmpfs /tmp`?

🔬 **Làm:**

```bash
docker volume create data1
docker run --rm -v data1:/usr/share/nginx/html nginx:alpine ls /usr/share/nginx/html
mkdir -p ~/k8s-lab/empty
docker run --rm -v ~/k8s-lab/empty:/usr/share/nginx/html nginx:alpine ls /usr/share/nginx/html

docker run --rm --read-only alpine touch /x
docker run --rm --read-only --tmpfs /tmp alpine sh -c 'touch /tmp/x && echo ghi /tmp OK'

# Quyền sở hữu: app chạy UID 10001 ghi vào volume
docker run --rm -v data2:/data alpine ls -ld /data
docker run --rm -u 10001 -v data2:/data alpine touch /data/f      # 🔮 được không?
```

<details>
<summary>💬 Giải thích</summary>

- **Named volume rỗng** được Docker **chép sẵn nội dung** của thư mục trong image vào (lần đầu), nên bạn thấy `index.html`, `50x.html`. **Bind mount thì che hẳn** thư mục trong image, nên `ls` trống. Rất nhiều bug "mất file config sau khi mount" bắt nguồn từ đây.
- Volume mới tạo thuộc `root`. Khi app chạy UID 10001, ghi vào sẽ bị `Permission denied`. Cách sửa: trong Dockerfile `RUN mkdir /data && chown 10001 /data`, vì volume rỗng lần đầu sẽ **nhận cả quyền sở hữu** từ thư mục trong image. Trên K8s thì dùng `securityContext.fsGroup`.
- `--read-only` + `--tmpfs /tmp` là cấu hình tốt cho production. Nếu kẻ tấn công chiếm được app thì cũng không ghi được file thực thi vào rootfs. Tương đương trên K8s là `readOnlyRootFilesystem: true` + `emptyDir`.
</details>

🧹 `docker volume rm data1 data2`

---

## D8. Compose chuyên sâu

🎯 **Câu hỏi lớn:** làm sao để một lệnh `docker compose up` dựng được môi trường dev đúng thứ tự (DB sẵn sàng, migrate xong, app mới chạy), lặp lại được trên máy ai cũng như nhau? (`DevOps.md` §5.3)

```yaml
# ~/k8s-lab/compose-lab/compose.yaml
name: orderlab
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: orders
      POSTGRES_USER: app
      POSTGRES_PASSWORD: ${DB_PASSWORD:?Thieu DB_PASSWORD trong .env}
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U app -d orders"]
      interval: 5s
      timeout: 3s
      retries: 10

  migrate:                                  # chạy 1 lần rồi thoát
    image: flyway/flyway:10
    command: -url=jdbc:postgresql://db:5432/orders -user=app -password=${DB_PASSWORD} migrate
    volumes: ["./db/migration:/flyway/sql:ro"]
    depends_on:
      db: { condition: service_healthy }

  app:
    image: nginx:alpine                     # thay bằng `build: .` với app Spring Boot của bạn
    ports: ["127.0.0.1:8080:80"]
    depends_on:
      migrate: { condition: service_completed_successfully }
    logging:
      driver: json-file
      options: { max-size: "10m", max-file: "3" }

  adminer:                                  # công cụ, chỉ bật khi cần
    image: adminer
    profiles: [tools]
    ports: ["127.0.0.1:8081:8080"]

volumes:
  pgdata:
```

```bash
cd ~/k8s-lab/compose-lab && mkdir -p db/migration
echo "DB_PASSWORD=devpass" > .env
echo "CREATE TABLE orders(id bigserial primary key, total numeric);" > db/migration/V1__init.sql
```

🔮 **Đoán trước:**
1. `DB_PASSWORD=khac docker compose config | grep -i password`: password là `devpass` hay `khac`?
2. `docker compose up -d`: thứ tự các service khởi động thế nào? Sau đó `docker compose ps -a` cho `migrate` ở trạng thái gì?
3. Sửa file migration thành SQL sai cú pháp, rồi `docker compose down && docker compose up -d`: app có chạy không? (Gợi ý: đặt `V1` sai thì bảng đã có rồi, nên hãy tạo `V2__bad.sql`.)
4. `docker compose down` rồi `up` lại: bảng `orders` còn không? Còn sau `down -v` thì sao?
5. Mở thêm một bản sao thư mục này và chạy `docker compose -p orderlab2 up -d`: hai bộ có đụng nhau không?

🔬 **Làm:** chạy từng câu. Thêm `docker compose --profile tools up -d` để bật adminer.

<details>
<summary>💬 Giải thích</summary>

1. Ra **`khac`**. Khi Compose *nội suy* `${VAR}`, biến môi trường của shell **thắng** file `.env`. Luôn chạy `docker compose config` để thấy file sau khi đã nội suy và gộp. Đây là lệnh debug Compose số 1. (`env_file:` thì khác: nó nạp biến vào *container*, không dùng để nội suy file YAML.)
2. `db` → (chờ healthy) → `migrate` → (chờ **thoát với exit 0**) → `app`. `migrate` ở trạng thái `Exited (0)`, và đó là bình thường.
3. Migration lỗi thì `migrate` thoát khác 0, nên `app` **không bao giờ được khởi động**, và `up` báo service migrate không hoàn thành. Đây là mô hình giống *init container* / *Job migration* trên K8s.
4. `down` giữ named volume. `down -v` **xoá volume**, tức là mất dữ liệu.
5. Không đụng nhau. Project name là tiền tố cho mọi container, network và volume (`orderlab2_pgdata`, `orderlab2_default`). Chỉ có **port publish trên host** là trùng, nên bộ thứ hai sẽ lỗi bind port. Mỗi project cần port khác (dùng biến `${APP_PORT:-8080}`).
</details>

**Ba tính năng Compose nên biết thêm:**

| Tính năng | Dùng để | Ví dụ |
|---|---|---|
| File override | Khác biệt theo môi trường | `compose.override.yaml` được **tự gộp**. Muốn chọn file rõ ràng thì `-f compose.yaml -f compose.ci.yaml`. Mapping gộp theo key, còn một số list như `ports` thì **cộng dồn**. Muốn thay hẳn thì dùng tag `!override` |
| `develop.watch` | Dev loop nhanh | `docker compose watch`: sửa file thì tự `sync`, `rebuild` hoặc `sync+restart` |
| `include:` | Chia file lớn | Một file compose cho hạ tầng (db, kafka), một file cho app |

🧹 `docker compose down -v; docker compose -p orderlab2 down -v`

---

## D9. Hộp đồ nghề debug, log và bẫy trên Windows

**Hộp đồ nghề:**

```bash
docker logs -f --since 10m --tail 200 <c>                 # log (stdout/stderr của PID 1)
docker inspect <c> | jq '.[0].State, .[0].HostConfig.RestartPolicy, .[0].Mounts'
docker inspect -f '{{json .Config.Env}}' <c> | jq         # env thật container đang có
docker exec -it -u 0 <c> sh                               # vào với root dù image chạy non-root
docker run --rm -it --entrypoint sh <image>               # image crash ngay khi start → vào xem bên trong
docker run --rm -it --network container:<c> --pid container:<c> nicolaka/netshoot   # image distroless không có shell
docker cp <c>:/app/logs/app.log .                          # chép file ra
docker system df                                           # cái gì đang chiếm đĩa
docker builder prune                                       # xoá build cache
```

> ⚠️ `docker system prune -a --volumes` xoá **cả volume không có container nào dùng**. Nếu DB local của bạn đang tắt thì dữ liệu sẽ mất luôn. Đọc kỹ trước khi gõ.

**Log driver và rotation:** mặc định `json-file` **không giới hạn dung lượng**, nên một app log nhiều có thể làm đầy đĩa server. Cách xử lý: đặt `max-size`/`max-file` cho từng service (như D8), hoặc đặt mặc định trong `daemon.json` (Docker Desktop: Settings → Docker Engine):

```json
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "3" } }
```

**Bẫy riêng của Windows:**

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| `exec /entrypoint.sh: no such file or directory` dù file có thật | File `.sh` có **CRLF**: shebang thành `/bin/sh\r`, mà file đó không tồn tại | `.gitattributes`: `*.sh text eol=lf`, rồi chạy lại `git add --renormalize .` |
| Build hoặc hot-reload rất chậm | Code nằm ở `C:\` (`/mnt/c`), mỗi thao tác file phải đi qua lớp chia sẻ giữa Windows và VM | Để repo trong filesystem WSL (`~/…`, Windows mở qua `\\wsl$\Ubuntu\home\...`) |
| Docker / WSL ăn hết RAM | VM WSL2 mặc định được dùng phần lớn RAM máy | `%UserProfile%\.wslconfig`: `[wsl2]` / `memory=8GB`, rồi `wsl --shutdown` |
| `-v /data:/data` trong Git Bash mount sai chỗ | Git Bash (MSYS) tự đổi `/data` thành `C:/Program Files/Git/data` | Dùng terminal WSL, hoặc `MSYS_NO_PATHCONV=1` |
| `bind: An attempt was made to access a socket…` | Windows/Hyper-V **giữ trước** một dải port | `netsh interface ipv4 show excludedportrange protocol=tcp`, rồi chọn port khác |
| App trong container gọi `localhost:5432` không tới DB cài trên Windows | `localhost` là chính container | Dùng `host.docker.internal:5432` |

---

## D10. Cây cầu sang Kubernetes: cờ `docker run` ↔ field trong Pod

Mọi thứ bạn vừa làm với Docker đều có "tên mới" trong Kubernetes. Cố tự điền cột phải **trước khi** mở bảng đáp án:

<details>
<summary>📋 Bảng đối chiếu (mở sau khi tự điền)</summary>

| Docker | Kubernetes | Ghi chú |
|---|---|---|
| `--network container:x` | Nhiều container trong **cùng Pod** | Chung network namespace (pause container) |
| `--init` | `shareProcessNamespace: true` (pause làm PID 1) | Hoặc đưa `tini` vào image |
| `-m`, `--cpus` | `resources.limits` (+ `requests` để xếp chỗ) | `requests` không có bên Docker, nó phục vụ scheduler |
| `--user 10001` | `securityContext.runAsUser`, `runAsNonRoot: true` | |
| `--read-only` + `--tmpfs /tmp` | `readOnlyRootFilesystem: true` + `emptyDir` (`medium: Memory`) | |
| `--cap-drop ALL`, `--security-opt no-new-privileges` | `capabilities.drop: [ALL]`, `allowPrivilegeEscalation: false` | |
| `--pids-limit` | `podPidsLimit` trong cấu hình kubelet (cấp node) | |
| `--restart on-failure` | `restartPolicy` của Pod + controller tạo lại Pod | Restart do kubelet làm, tạo lại do controller làm |
| `HEALTHCHECK` | `startupProbe` / `readinessProbe` / `livenessProbe` | K8s **bỏ qua** `HEALTHCHECK` |
| `-v volume:/path` | `PersistentVolumeClaim` | |
| bind mount config | `ConfigMap` / `Secret` mount thành file | |
| `-e`, `--env-file` | `env`, `envFrom` | |
| Network alias (nhiều IP) | Headless Service | |
| `-p 8080:80` | `Service` (`NodePort`/`LoadBalancer`), Ingress/Gateway | |
| `depends_on: service_completed_successfully` | `initContainers` hoặc `Job` | |
| `docker stop` (SIGTERM → chờ 10s → SIGKILL) | `terminationGracePeriodSeconds` (mặc định 30s) + `preStop` | |
| `docker compose` | Deployment + Service + ConfigMap… (Helm/Kustomize để đóng gói) | |
</details>

---

# Phần II — Kubernetes: tự tay mổ kiến trúc

## K0. Bản đồ: mọi thứ đi qua API server

Trước khi vào lab, tự vẽ lại sơ đồ này từ trí nhớ (đọc `DevOps.md` §6.1 nếu cần), rồi so với bản dưới:

```
                            ┌───────────────────────── control plane ─────────────────────────┐
   kubectl / CI / ArgoCD ──►│ kube-apiserver ◄────► etcd  (nơi DUY NHẤT lưu trạng thái)        │
                            │   ▲   ▲   ▲                                                       │
                            │   │   │   └── kube-scheduler        watch Pod chưa có node → bind │
                            │   │   └────── controller-manager    watch Deployment/RS/Node… → ghi│
                            │   │           (mỗi controller = 1 vòng reconcile)                 │
                            └───┼───────────────────────────────────────────────────────────────┘
                                │ watch Pod của node mình / báo status / heartbeat (Lease)
                     ┌──────────┴──────────┐
                     │ kubelet → containerd → runc → process   (mỗi worker node)
                     │ kube-proxy / CNI                         │
                     └──────────────────────┘
```

**Ba ý quan trọng nhất cả phần II sẽ chứng minh bằng thí nghiệm:**
1. **Không thành phần nào gọi trực tiếp thành phần nào.** Tất cả chỉ **đọc/ghi object qua API server** và **watch** thay đổi (K2, K5).
2. **Trạng thái nằm ở etcd**, mọi thứ khác đều "không trạng thái" và dựng lại được (K3).
3. **Controller so trạng thái hiện tại với trạng thái mong muốn**, không phản ứng theo từng sự kiện. Vì vậy hệ thống tự sửa được sau sự cố (K5, K11).

---

## K1. Mổ cluster kind: node là container, control plane là static pod

🎯 **Câu hỏi lớn:** apiserver chạy dưới dạng pod, nhưng pod lại cần apiserver mới được tạo. Vậy ai khởi động apiserver? (`DevOps.md` §6.1)

🔮 **Đoán trước:**
1. Trong các thành phần apiserver, etcd, scheduler, controller-manager, kubelet, containerd, thành phần nào là pod, thành phần nào không?
2. `kubectl -n kube-system delete pod kube-scheduler-lab-control-plane`: chuyện gì xảy ra?

🔬 **Làm:**

```bash
kubectl -n kube-system get pods -o wide
docker exec lab-control-plane ls /etc/kubernetes/manifests
docker exec lab-control-plane grep -i staticPodPath /var/lib/kubelet/config.yaml
docker exec lab-control-plane systemctl is-active kubelet containerd
docker exec lab-control-plane crictl ps --name kube-scheduler     # container thật, nhìn bằng CRI

kubectl -n kube-system delete pod kube-scheduler-lab-control-plane
kubectl -n kube-system get pod kube-scheduler-lab-control-plane
docker exec lab-control-plane crictl ps --name kube-scheduler     # 🔮 cột CREATED có đổi không?
```

<details>
<summary>💬 Giải thích</summary>

- **kubelet** và **containerd** là service systemd, không phải pod. **apiserver, etcd, scheduler, controller-manager** là **static pod**: kubelet đọc file YAML trong `/etc/kubernetes/manifests` trên đĩa và **tự chạy** chúng mà không cần hỏi apiserver. Đó là lời giải cho bài toán con gà và quả trứng: kubelet khởi động control plane từ file trên đĩa.
- Pod bạn thấy qua `kubectl` chỉ là **mirror pod**, một bản sao để bạn nhìn thấy, do kubelet đăng lên. Xoá mirror pod thì kubelet đăng lại ngay. Nguồn thật vẫn là file trên node. Muốn dừng static pod thì phải **dời file manifest ra khỏi thư mục đó** (K5 sẽ làm).
- Trên EKS/GKE/AKS bạn không thấy những pod này vì control plane do nhà cung cấp chạy ở chỗ khác.
</details>

---

## K2. Nói chuyện trực tiếp với API server

🎯 **Câu hỏi lớn:** `kubectl` thật ra chỉ là một HTTP client. Nó gửi gì, và các thành phần "nghe" thay đổi bằng cách nào? (`DevOps.md` §6.2, §6.3)

🔮 **Đoán trước:**
1. `kubectl get pods` gửi mấy HTTP request? Tới URL nào?
2. Khi tạo một Deployment 2 replica, một stream `watch` trên pod sẽ nhận khoảng bao nhiêu sự kiện cho **mỗi** pod?

🔬 **Làm:**

```bash
kubectl get pods -v=6 2>&1 | grep -E ' (GET|POST|PUT|PATCH) '
kubectl api-resources | head -20                       # mọi loại object cluster biết
kubectl api-resources --api-group=apps
kubectl get --raw /apis/apps/v1 | jq -r '.resources[].name'     # có cả deployments/scale, deployments/status
kubectl explain deployment.spec.strategy.rollingUpdate
kubectl auth whoami 2>/dev/null || kubectl config view --minify   # bạn là ai với apiserver

# Mở cổng HTTP không cần TLS tới apiserver (chỉ trên máy bạn)
kubectl proxy --port=8001 &
curl -s localhost:8001/api/v1/namespaces/kube-system/pods | jq -r '.items[].metadata.name'
```

Giờ xem **watch** tận mắt. Terminal 1:

```bash
curl -sN "localhost:8001/api/v1/namespaces/default/pods?watch=1" \
 | jq --unbuffered -c '{type, pod: .object.metadata.name, node: .object.spec.nodeName, phase: .object.status.phase, rv: .object.metadata.resourceVersion}'
```

Terminal 2:

```bash
kubectl create deploy web --image=nginx:alpine --replicas=2
```

<details>
<summary>💬 Giải thích</summary>

- `kubectl get pods` gọi `GET /api/v1/namespaces/default/pods?limit=500`. Có thể thêm vài request **discovery** (`/api`, `/apis`) nếu cache trong `~/.kube/cache` đã hết hạn. Cấu trúc URL: core group ở `/api/v1/...`, các group khác ở `/apis/<group>/<version>/namespaces/<ns>/<resource>/<name>[/<subresource>]`.
- Mỗi pod tạo ra khoảng **4–6 sự kiện**: `ADDED` (ReplicaSet controller tạo, chưa có `node`), `MODIFIED` (scheduler gán `node`), rồi nhiều `MODIFIED` nữa (kubelet cập nhật `Pending` → `ContainerCreating` → `Running`, và Ready). **Mỗi lần một thành phần ghi** thì `resourceVersion` tăng và mọi bên đang watch đều nhận được. Đây chính là "đường dây thần kinh" của cả hệ thống.
- **Subresource** như `/status` và `/scale` tách quyền: kubelet được ghi `pods/status` nhưng không được sửa `spec`. `kubectl scale` và HPA chỉ gọi `/scale`.
</details>

🧠 **Tự kiểm tra:** controller-manager quản lý hàng nghìn Deployment. Nếu nó gọi `GET` lặp lại mỗi giây cho từng cái thì apiserver chịu sao nổi? Watch giải quyết chuyện này thế nào?

<details><summary>Đáp án</summary>

Controller chỉ **LIST một lần** rồi **WATCH** để nhận phần thay đổi, sau đó giữ một **cache cục bộ** (informer). Mọi lần đọc đều đọc từ cache, không gọi API. apiserver cũng có watch cache riêng để không phải hỏi etcd mỗi lần. Xem sơ đồ informer ở K5.
</details>

---

## K3. Đọc thẳng etcd

🎯 **Câu hỏi lớn:** "mọi trạng thái nằm trong etcd" cụ thể trông như thế nào? (`DevOps.md` §6.1, `Database.md` phần Raft)

> ⚠️ **Chỉ đọc.** Ghi thẳng vào etcd sẽ bỏ qua toàn bộ validation, admission và RBAC. Đừng bao giờ làm thế ở cluster thật.

```bash
etcdctl() {
  kubectl -n kube-system exec etcd-lab-control-plane -- etcdctl \
    --endpoints=https://127.0.0.1:2379 \
    --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt \
    --key=/etc/kubernetes/pki/etcd/server.key "$@"
}
```

🔮 **Đoán trước:**
1. Key của Deployment `web` trong namespace `default` trông thế nào?
2. `metadata.resourceVersion` của một object liên quan gì tới etcd?
3. Bạn tạo một Secret `password=SieuBiMat123`. Đọc thẳng từ etcd thì thấy được chuỗi đó không?

🔬 **Làm:**

```bash
etcdctl get /registry --prefix --keys-only | grep -c .              # cluster nhỏ cũng có vài trăm key
etcdctl get /registry --prefix --keys-only | grep -E 'deployments|/pods/default' | head
etcdctl get /registry/deployments/default/web -w json | jq '.kvs[0] | {mod_revision, version}'
kubectl get deploy web -o jsonpath='{.metadata.resourceVersion}{"\n"}'

kubectl create secret generic demo-secret --from-literal=password=SieuBiMat123
kubectl get secret demo-secret -o jsonpath='{.data.password}{"\n"}'         # base64
etcdctl get /registry/secrets/default/demo-secret --print-value-only | strings | head
etcdctl endpoint status -w table
```

<details>
<summary>💬 Giải thích</summary>

- Key có dạng `/registry/<resource>/<namespace>/<name>`. Giá trị được mã hoá **protobuf** (nên trông như nhị phân), không phải JSON hay YAML.
- `resourceVersion` của object **chính là `mod_revision`** của key trong etcd: một số tăng dần toàn cluster sau mỗi lần ghi. Client phải coi nó là chuỗi "không trong suốt" và không được so sánh lớn nhỏ, nhưng nhìn vào đây bạn hiểu nó từ đâu ra.
- **Thấy rõ `SieuBiMat123`.** Base64 trong API chỉ là *encoding*, không phải mã hoá, và kind mặc định **không bật encryption at rest**. Trên production: bật `EncryptionConfiguration` (tốt nhất qua KMS), hạn chế quyền truy cập etcd và backup etcd, và giới hạn RBAC `get secrets`.
</details>

---

## K4. resourceVersion, generation và conditions

🎯 **Câu hỏi lớn:** hai người (hoặc hai controller) cùng sửa một object thì sao? Làm sao biết controller "đã xử lý xong" thay đổi của mình? (`DevOps.md` §6.3, §10.3)

🔮 **Đoán trước:**
1. Lưu YAML của ConfigMap ra file, người khác sửa ConfigMap, sau đó bạn `kubectl replace -f` file cũ. Thành công hay lỗi?
2. `metadata.generation` của Deployment tăng khi nào: đổi label? `scale`? đổi image?

🔬 **Làm:**

```bash
kubectl create configmap demo --from-literal=color=blue
kubectl get cm demo -o yaml > demo-old.yaml
kubectl patch cm demo -p '{"data":{"color":"green"}}'          # "người khác" sửa
kubectl replace -f demo-old.yaml                                # 🔮

g() { kubectl get deploy web -o jsonpath='gen={.metadata.generation} observed={.status.observedGeneration}{"\n"}'; }
g
kubectl label deploy web team=lab --overwrite;              g
kubectl scale deploy web --replicas=3;                      g
kubectl set image deploy/web nginx=nginx:1.27-alpine;       g
kubectl get deploy web -o jsonpath='{range .status.conditions[*]}{.type}={.status} ({.reason}){"\n"}{end}'
```

<details>
<summary>💬 Giải thích</summary>

- `replace` báo **409 Conflict** ("the object has been modified"). File cũ mang `resourceVersion` cũ, và apiserver chỉ chấp nhận ghi khi `resourceVersion` gửi lên **khớp bản hiện tại**. Đây là **optimistic concurrency** (khoá lạc quan), giống `UPDATE … WHERE version = ?` trong JPA `@Version`. Controller gặp 409 thì đọc lại và thử lại.
- `generation` **chỉ tăng khi `spec` đổi** (scale, đổi image). Đổi label (metadata) thì không tăng. `observedGeneration` là số generation mà controller **đã xử lý**. Khi `observedGeneration == generation` và condition `Available=True`, `Progressing=True (NewReplicaSetAvailable)` thì rollout xong. `kubectl rollout status` và `kubectl wait --for=condition=Available` đọc đúng những field này, nên trong CI hãy dùng chúng thay vì `sleep 60`.
</details>

---

## K5. Tắt từng controller để thấy vai trò của nó

🎯 **Câu hỏi lớn:** mỗi thành phần control plane chịu trách nhiệm phần nào? Cách chắc nhất để biết là tắt nó đi. (Khác với `DevOps-Exercises` A8: ở đó mọi thứ vẫn chạy, còn ở đây bạn **gỡ từng mảnh**.)

🔮 **Đoán trước:** ghi bảng sau vào `NOTES.md`:

| Tình huống | Pod của Deployment mới ở trạng thái gì? | Có event nào không? | Pod đang chạy bị ảnh hưởng không? |
|---|---|---|---|
| Tắt **scheduler** rồi tạo Deployment | | | |
| Tắt **controller-manager** rồi tạo Deployment | | | |
| Tắt controller-manager rồi **xoá** một pod đang chạy | | | |
| Bật lại controller-manager | | | |

🔬 **Làm:**

```bash
# ---- 1) Tắt scheduler ----
docker exec lab-control-plane mv /etc/kubernetes/manifests/kube-scheduler.yaml /root/
sleep 20; kubectl -n kube-system get pods | grep scheduler           # đã biến mất
kubectl create deploy no-sched --image=nginx:alpine --replicas=2
kubectl get pods -l app=no-sched -o wide
kubectl describe pods -l app=no-sched | sed -n '/Events/,$p'
docker exec lab-control-plane mv /root/kube-scheduler.yaml /etc/kubernetes/manifests/
kubectl get pods -l app=no-sched -o wide -w                           # Ctrl+C khi Running

# ---- 2) Tắt controller-manager ----
docker exec lab-control-plane mv /etc/kubernetes/manifests/kube-controller-manager.yaml /root/
sleep 20
kubectl create deploy no-cm --image=nginx:alpine --replicas=2
kubectl get deploy,rs,pods -l app=no-cm
kubectl delete pod -l app=no-sched
kubectl get pods -l app=no-sched
kubectl get --raw /readyz; echo                       # apiserver vẫn sống?
docker exec lab-control-plane mv /root/kube-controller-manager.yaml /etc/kubernetes/manifests/
kubectl get deploy,rs,pods -l 'app in (no-cm,no-sched)' -w
```

<details>
<summary>💬 Giải thích</summary>

| Tình huống | Kết quả | Vì sao |
|---|---|---|
| Không có scheduler | Pod `Pending`, `NODE <none>`, **không có event nào** | Event `FailedScheduling` do *chính scheduler* ghi. Không có scheduler thì cũng không ai báo gì |
| Không có controller-manager, tạo Deployment | Có object Deployment (`READY 0/2`) nhưng **không có ReplicaSet và không có Pod** | apiserver chỉ *lưu* object. Biến Deployment thành ReplicaSet rồi thành Pod là việc của các controller |
| Không có controller-manager, xoá pod | Pod bị xoá và **không được tạo lại** | Không còn ReplicaSet controller để so "có 1, cần 2" |
| Bật lại | Mọi thứ được sửa **một lượt** về đúng trạng thái mong muốn | Controller không cần "nhớ" những sự kiện đã lỡ. Nó chỉ so trạng thái hiện tại với `spec` |

Trong suốt thời gian đó, **pod đang chạy vẫn phục vụ bình thường**. Data plane (kubelet, kube-proxy, container) không cần control plane để tiếp tục chạy.

**Bên trong một controller thật (client-go / fabric8 / controller-runtime):**

```
 apiserver ──LIST 1 lần + WATCH──► Reflector ──► Informer cache (Indexer) ◄── Lister: mọi lần ĐỌC đều từ cache
                                        │
                        event handler chỉ đẩy KEY "namespace/name"
                                        ▼
                                   WorkQueue  (gộp key trùng, rate-limit, retry có backoff)
                                        ▼
                         reconcile(key): đọc trạng thái hiện tại → so với spec → GHI qua API
```

Vì handler chỉ đẩy **key** chứ không đẩy nội dung sự kiện, 10 thay đổi liên tiếp của cùng một object có thể gộp thành **một lần** reconcile. Đó là **level-triggered** (nhìn *mức* hiện tại), khác với **edge-triggered** (phản ứng theo từng *cạnh* sự kiện). Lỡ sự kiện cũng không sao, vì lần reconcile sau vẫn ra kết quả đúng.
</details>

**Leader election (chạy nhiều bản control plane):**

```bash
kubectl -n kube-system get lease
kubectl -n kube-system get lease kube-controller-manager -o jsonpath='{.spec.holderIdentity}  renew={.spec.renewTime}{"\n"}'
kubectl -n kube-node-lease get lease          # heartbeat của từng node (K7)
```

🧠 **Tự kiểm tra:** cluster HA có 3 bản controller-manager. Vì sao chỉ một bản được làm việc? Nếu cả 3 cùng làm thì chuyện gì xảy ra với ReplicaSet cần 2 pod?

<details><summary>Đáp án</summary>

Ba bản cùng thấy "thiếu 2 pod" và mỗi bản tạo 2 pod, thành ra 6 pod, rồi lại cùng xoá bớt… Để tránh vậy, chỉ bản **giữ Lease** mới chạy vòng reconcile. Hai bản kia đứng chờ, nếu Lease không được gia hạn đúng hạn thì một bản khác giành lấy.
</details>

🧹 `kubectl delete deploy no-sched no-cm`

---

## K6. Scheduler: filter, score, taint và preemption

🎯 **Câu hỏi lớn:** scheduler quyết định đặt pod vào đâu bằng cách nào, và đọc thông báo `FailedScheduling` ra sao? (`DevOps.md` §9.2)

Khung xử lý của scheduler (scheduling framework), lần lượt cho **từng pod**:

```
 Hàng đợi (ưu tiên theo PriorityClass)
   → PreFilter → Filter (loại node không đủ điều kiện: tài nguyên, taint, affinity, port…)
   → [không còn node nào?] PostFilter = PREEMPTION (đá pod ưu tiên thấp hơn)
   → PreScore → Score (chấm điểm các node còn lại) → chọn node điểm cao nhất
   → Reserve → Permit → PreBind → Bind (ghi pod.spec.nodeName qua API)
```

🔮 **Đoán trước:**
1. Một pod request `cpu: 50` (50 core). Thông báo lỗi sẽ nói gì về **node control-plane**, và nói gì về **2 node worker**?
2. Taint `NoSchedule` lên `lab-worker2`: các pod **đang chạy** trên node đó có bị đuổi đi không?
3. Cluster đã đầy, bạn tạo một pod có PriorityClass cao: chuyện gì xảy ra với pod ưu tiên thấp?

🔬 **Làm:**

```bash
kubectl create deploy big --image=nginx:alpine
kubectl set resources deploy big --requests=cpu=50,memory=1Gi
kubectl describe pods -l app=big | grep -A2 FailedScheduling
kubectl delete deploy big

kubectl taint node lab-worker2 dedicated=batch:NoSchedule
kubectl scale deploy web --replicas=6 && sleep 10
kubectl get pods -l app=web -o wide          # 🔮 pod mới nằm ở đâu? pod cũ trên lab-worker2 còn không?
kubectl taint node lab-worker2 dedicated-    # gỡ taint
```

**Preemption:**

```bash
kubectl get node lab-worker -o jsonpath='{.status.allocatable.cpu}{"\n"}'    # vd: 8
REQ=6        # ≈ 70% allocatable của MỘT worker, tự chỉnh theo máy bạn
kubectl create deploy filler --image=nginx:alpine --replicas=2
kubectl set resources deploy filler --requests=cpu=$REQ
kubectl get pods -l app=filler -o wide       # mỗi worker một pod, gần đầy

cat <<EOF | kubectl apply -f -
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata: { name: lab-high }
value: 100000
description: "Lab: duoc phep da pod uu tien thap"
---
apiVersion: v1
kind: Pod
metadata: { name: vip }
spec:
  priorityClassName: lab-high
  containers:
  - name: app
    image: nginx:alpine
    resources: { requests: { cpu: "$REQ" } }
EOF
kubectl get pods -o wide -w        # 🔮
kubectl get events --sort-by=.lastTimestamp | grep -i preempt
```

<details>
<summary>💬 Giải thích</summary>

1. Thông báo kiểu `0/3 nodes are available: 1 node(s) had untolerated taint {node-role.kubernetes.io/control-plane: }, 2 Insufficient cpu.`. **Mỗi node chỉ báo lý do lọc đầu tiên khiến nó bị loại.** Node control-plane bị loại vì taint, trước cả khi xét CPU. Hãy đọc thông báo này như một bảng thống kê "node nào bị loại vì lý do gì".
2. **Không.** `NoSchedule` chỉ chặn pod *mới*. Muốn đuổi cả pod đang chạy thì dùng `NoExecute` (hoặc `kubectl drain`).
3. Scheduler thấy không node nào đủ chỗ cho `vip`. Ở bước PostFilter, nó chọn một node mà nếu **xoá pod ưu tiên thấp hơn** (`filler`) thì đủ chỗ. Pod `filler` bị xoá (event `Preempted`), `vip` chạy. ReplicaSet của `filler` tạo pod thay thế, nhưng pod này nằm `Pending` vì hết chỗ. Ứng dụng thực tế: đặt PriorityClass cao cho service quan trọng và thấp cho batch job. Đồng thời phải đặt `requests` đúng thực tế, nếu không mọi tính toán của scheduler đều sai.
</details>

🧹 `kubectl delete pod vip; kubectl delete deploy filler; kubectl delete priorityclass lab-high; kubectl scale deploy web --replicas=3`

---

## K7. kubelet và node: sandbox, cgroup, khi node chết

🎯 **Câu hỏi lớn:** trên một node thì pod thật sự là gì? Khi cả node chết, mất bao lâu thì pod được dựng lại ở nơi khác? (`DevOps.md` §6.2 bước 6, §9.1, §10)

**Phần 1: nhìn pod từ phía node**

```bash
docker exec lab-worker crictl pods                    # mỗi dòng = 1 pod sandbox
docker exec lab-worker crictl ps                      # container app
docker exec lab-worker crictl images | grep pause     # 🔮 image này để làm gì?
docker exec lab-worker sh -c 'find /sys/fs/cgroup -maxdepth 4 -type d -name "*kubepods*" | head'
docker exec lab-worker journalctl -u kubelet --since "10 min ago" --no-pager | tail -30
kubectl debug node/lab-worker -it --image=busybox -- sh   # shell trên node, filesystem node ở /host
```

<details>
<summary>💬 Giải thích</summary>

- Mỗi pod có một **sandbox**, tức là container `pause` giữ network namespace. CNI cấp IP cho sandbox này *trước* khi container app chạy. Container app join vào namespace đó, giống `--network container:` ở D1.
- Cây cgroup chia theo **QoS class**: pod Guaranteed nằm thẳng dưới `kubepods`, pod Burstable dưới `kubepods-burstable`, pod BestEffort dưới `kubepods-besteffort`. Khi node thiếu RAM, kubelet đuổi BestEffort trước, rồi tới Burstable vượt request.
</details>

**Phần 2: giết một node**

🔮 **Đoán trước** (ghi thời gian cụ thể):
1. Sau bao nhiêu giây thì `lab-worker` chuyển sang `NotReady`?
2. Sau bao lâu thì pod của Deployment `web` trên node đó được tạo lại ở node khác?
3. Pod **cũ** trên node chết hiện trạng thái gì? Nếu đó là pod của **StatefulSet** thì có được tạo lại không?

```bash
kubectl scale deploy web --replicas=4 && kubectl get pods -l app=web -o wide
# Terminal 1:  kubectl get nodes -w
# Terminal 2:  kubectl get pods -l app=web -o wide -w
date; docker stop lab-worker
kubectl get node lab-worker -o jsonpath='{.spec.taints}{"\n"}' | jq
kubectl get pod <một-pod-trên-lab-worker> -o jsonpath='{.spec.tolerations}' | jq
# Quan sát ít nhất 6 phút, rồi:
docker start lab-worker
```

<details>
<summary>💬 Giải thích</summary>

- kubelet gia hạn **Lease** của node vài giây một lần (`kube-node-lease`). Node controller thấy Lease không được gia hạn quá **grace period (khoảng 40–50 giây, tuỳ phiên bản)** thì đánh dấu `NotReady`/`Unknown` và gắn taint `node.kubernetes.io/unreachable:NoExecute`.
- Mọi pod được tự động thêm toleration cho taint đó với **`tolerationSeconds: 300`**. Vì vậy phải khoảng **5 phút** sau pod mới bị đuổi và được tạo lại ở node khác. Đây là con số nhiều người không ngờ tới. Với service cần phục hồi nhanh, có thể đặt `tolerationSeconds` thấp hơn trong pod spec, nhưng nhớ cân nhắc chuyện mạng chập chờn làm pod bị dời qua dời lại.
- Pod cũ hiện `Terminating` **mãi** cho tới khi node quay lại. apiserver không thể xác nhận container đã thật sự dừng, vì có thể node chỉ mất mạng chứ vẫn chạy.
- Chính vì vậy **pod StatefulSet không được tạo lại tự động**: StatefulSet đảm bảo *tối đa một* `pg-0` tồn tại. Nếu tạo `pg-0` mới trong khi cái cũ có thể vẫn đang ghi đĩa thì sẽ hỏng dữ liệu. Người vận hành phải xác nhận node đã chết thật rồi mới `kubectl delete pod pg-0 --force --grace-period=0`.
</details>

---

## K8. Admission: chặn và sửa object trước khi lưu

🎯 **Câu hỏi lớn:** làm sao để cả cluster **bắt buộc** mọi workload có memory limit, mà không cần dựa vào việc review từng PR? (`DevOps.md` §6.2 bước 2, §12)

**Phần 1: mutating, tức là object bị "thêm thắt" trước khi lưu**

```bash
kubectl run plain --image=nginx:alpine --dry-run=client -o yaml > mine.yaml   # thứ bạn gửi
kubectl apply -f mine.yaml && kubectl get pod plain -o yaml > stored.yaml     # thứ được lưu
diff <(grep -v '^\s*$' mine.yaml) stored.yaml | head -60
```

🔮 Trước khi chạy `diff`, đoán xem những field nào sẽ tự xuất hiện. (Gợi ý: toleration 300s ở K7 từ đâu ra?)

<details>
<summary>💬 Giải thích</summary>

Bạn sẽ thấy các field bạn không viết: `tolerations` (`not-ready`/`unreachable`, 300s), volume chứa token của ServiceAccount, `serviceAccountName: default`, `dnsPolicy`, `restartPolicy`, `terminationGracePeriodSeconds: 30`, `imagePullPolicy`… Chúng do **defaulting** và các **admission plugin** có sẵn thêm vào. Service mesh như Istio cũng dùng đúng cơ chế mutating webhook này để chèn sidecar.
</details>

**Phần 2: validating với ValidatingAdmissionPolicy (CEL, không cần viết webhook)**

```yaml
# require-mem-limit.yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata: { name: require-mem-limit }
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups: ["apps"]
      apiVersions: ["v1"]
      operations: ["CREATE", "UPDATE"]
      resources: ["deployments"]
  validations:
  - expression: >-
      object.spec.template.spec.containers.all(c,
        has(c.resources) && has(c.resources.limits) && 'memory' in c.resources.limits)
    message: "Moi container phai co resources.limits.memory"
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata: { name: require-mem-limit-binding }
spec:
  policyName: require-mem-limit
  validationActions: [Deny]
  matchResources:
    namespaceSelector:
      matchLabels: { policy: strict }
```

```bash
kubectl create ns strict && kubectl label ns strict policy=strict
kubectl apply -f require-mem-limit.yaml
kubectl -n strict create deploy nolimit --image=nginx:alpine                   # 🔮
kubectl -n strict create deploy nolimit --image=nginx:alpine --dry-run=server  # thử mà không lưu
kubectl -n strict run barepod --image=nginx:alpine                             # 🔮 Pod trần thì sao?
```

<details>
<summary>💬 Giải thích</summary>

- Deployment không có limit bị **từ chối ngay ở apiserver** kèm thông báo của bạn. `--dry-run=server` chạy qua toàn bộ admission mà không ghi gì, rất tiện để kiểm tra manifest trong CI.
- **Lỗ hổng:** `barepod` lọt qua, vì policy chỉ match `deployments`. Nếu ai đó tạo StatefulSet, Job hay Pod trần thì sẽ né được. Cách bịt: match luôn `pods`, vì mọi workload cuối cùng đều thành Pod. Đánh đổi là khi pod bị chặn, lỗi xuất hiện ở **event của ReplicaSet** chứ không hiện ngay trong `kubectl apply`. Vì vậy thực tế người ta thường **chặn cả hai tầng**. Các công cụ như Kyverno hay Gatekeeper làm việc này một cách có hệ thống.
- ⚠️ Với **webhook** (`failurePolicy: Fail`), nếu service webhook sập thì mọi thao tác ghi bị match đều thất bại, kể cả việc deploy bản sửa cho chính webhook đó. Hãy loại trừ `kube-system` và namespace của webhook, đồng thời chạy webhook nhiều replica.
</details>

🧹 `kubectl delete ns strict; kubectl delete -f require-mem-limit.yaml; kubectl delete pod plain`

---

## K9. Garbage collection, ownerReferences và finalizer

🎯 **Câu hỏi lớn:** xoá Deployment thì ai xoá ReplicaSet và Pod? Vì sao namespace có khi kẹt `Terminating` mãi? (`DevOps.md` §6.3)

🔮 **Đoán trước:**
1. `kubectl delete deploy web --cascade=orphan`: ReplicaSet và Pod còn không?
2. Sau đó tạo lại Deployment `web` **giống hệt**: có sinh thêm ReplicaSet mới không?
3. Một object có finalizer bị `delete`: `kubectl get` còn thấy nó không? Nó trông thế nào?

🔬 **Làm:**

```bash
kubectl get rs -l app=web -o jsonpath='{.items[0].metadata.ownerReferences}' | jq
kubectl delete deploy web --cascade=orphan
kubectl get rs,pods -l app=web                 # 🔮
kubectl get rs -l app=web -o jsonpath='{.items[*].metadata.ownerReferences}{"\n"}'
kubectl create deploy web --image=nginx:1.27-alpine --replicas=4   # tạo lại, template giống bản cũ (K4 đã đổi image)
kubectl get rs -l app=web                      # 🔮 1 hay 2 ReplicaSet?

kubectl create cm stuck --from-literal=a=1
kubectl patch cm stuck --type=merge -p '{"metadata":{"finalizers":["lab.example.com/cho-toi"]}}'
kubectl delete cm stuck --wait=false
kubectl get cm stuck -o jsonpath='deletionTimestamp={.metadata.deletionTimestamp} finalizers={.metadata.finalizers}{"\n"}'
kubectl patch cm stuck --type=merge -p '{"metadata":{"finalizers":null}}'
kubectl get cm stuck                           # giờ mới biến mất
```

<details>
<summary>💬 Giải thích</summary>

- Pod có `ownerReferences` trỏ tới ReplicaSet, ReplicaSet trỏ tới Deployment. **Garbage collector** (trong controller-manager) xoá con khi cha không còn. Chế độ `background` (mặc định) xoá cha trước rồi dọn con sau, `foreground` xoá con trước, còn `orphan` giữ con lại và gỡ ownerReference của chúng.
- Khi tạo lại Deployment, controller **nhận lại** ReplicaSet mồ côi khớp selector. Nếu template giống hệt thì cùng `pod-template-hash`, nên không sinh ReplicaSet mới. Nếu bạn thấy 2 ReplicaSet thì template đã khác ở đâu đó; so `kubectl get rs -o yaml` để tìm. Hãy kiểm tra `ownerReferences` để thấy RS đã có cha trở lại.
- **Finalizer** là một "khoá" chặn việc xoá hẳn. `delete` chỉ đặt `deletionTimestamp`, object vẫn còn cho tới khi danh sách `finalizers` rỗng. Controller dùng cơ chế này để **dọn tài nguyên bên ngoài trước** (xoá load balancer trên cloud, xoá disk), xong rồi mới gỡ finalizer của mình. `kubernetes.io/pvc-protection` giữ PVC lại khi pod còn đang dùng.
- Namespace kẹt `Terminating` thường là do một object bên trong có finalizer mà controller tương ứng đã bị gỡ hoặc đang lỗi. **Đừng gỡ finalizer một cách mù quáng**, vì làm vậy có thể để lại tài nguyên mồ côi trên cloud mà vẫn bị tính tiền. Hãy tìm object nào đang kẹt (`kubectl api-resources --verbs=list --namespaced -o name | xargs -n1 kubectl get -n <ns> --ignore-not-found`) và vì sao controller của nó không xử lý.
</details>

---

## K10. Server-side apply: ai sở hữu field nào

🎯 **Câu hỏi lớn:** Git nói `replicas: 2`, HPA nói `replicas: 5`. Ai thắng, và làm sao để hai bên không giành nhau mãi? (`DevOps.md` §9.3, §13, §17)

```yaml
# ssa-demo.yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: ssa-demo }
spec:
  replicas: 2
  selector: { matchLabels: { app: ssa-demo } }
  template:
    metadata: { labels: { app: ssa-demo } }
    spec:
      containers:
      - name: web
        image: nginx:alpine
```

🔮 **Đoán trước:** apply file trên với field manager `gitops`, sau đó "HPA" (giả lập bằng `kubectl scale`) đổi replicas thành 5, rồi `gitops` apply lại **đúng file cũ**. Kết quả là gì?

🔬 **Làm:**

```bash
kubectl apply --server-side --field-manager=gitops -f ssa-demo.yaml
kubectl get deploy ssa-demo -o yaml --show-managed-fields | sed -n '/managedFields:/,/^  name:/p' | head -40
kubectl scale deploy ssa-demo --replicas=5
kubectl get deploy ssa-demo -o yaml --show-managed-fields | grep -E 'manager:|f:replicas'
kubectl apply --server-side --field-manager=gitops -f ssa-demo.yaml          # 🔮
```

<details>
<summary>💬 Giải thích</summary>

- Mỗi field có **chủ sở hữu** được ghi trong `managedFields`. Lúc đầu `gitops` sở hữu `spec.replicas`. `kubectl scale` ghi đè thì quyền sở hữu field đó chuyển sang manager kia.
- Lần apply sau của `gitops` muốn đặt lại một field **người khác đang sở hữu** với giá trị khác, nên bị **conflict** và thông báo lỗi ghi rõ manager nào và field nào. Không ai bị âm thầm ghi đè.
- Ba cách giải quyết: `--force-conflicts` (giành quyền, có ý thức), hoặc **xoá `replicas` khỏi file trong Git** để nhường cho HPA (đây là cách đúng khi có HPA), hoặc tách field cho từng bên quản lý.
- So với `kubectl apply` thường (client-side): kubectl lưu file bạn apply lần trước vào annotation `kubectl.kubernetes.io/last-applied-configuration` rồi **merge ba chiều** ở client. Cách này không biết "ai khác" đã sửa gì, nên thường xảy ra chuyện GitOps và HPA đè qua đè lại. Argo CD và Flux hỗ trợ server-side apply chính vì lý do này.
</details>

🧹 `kubectl delete deploy ssa-demo`

---

## K11. Tự viết một controller (CRD + vòng reconcile)

🎯 **Câu hỏi lớn:** Operator (Strimzi, CloudNativePG…) thật ra là gì? Tự viết một controller tí hon bằng bash để thấy rằng "Kubernetes = API + các vòng reconcile". (`DevOps.md` §6.2, §7)

**Bước 1: định nghĩa loại object mới**

```yaml
# greeting-crd.yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata: { name: greetings.lab.example.com }
spec:
  group: lab.example.com
  scope: Namespaced
  names: { plural: greetings, singular: greeting, kind: Greeting, shortNames: [gr] }
  versions:
  - name: v1
    served: true
    storage: true
    subresources: { status: {} }
    additionalPrinterColumns:
    - { name: Message,  type: string, jsonPath: .spec.message }
    - { name: Observed, type: string, jsonPath: .status.observedMessage }
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            required: [message]
            properties:
              message: { type: string, maxLength: 200 }
          status:
            type: object
            properties:
              observedMessage: { type: string }
```

```bash
kubectl apply -f greeting-crd.yaml
kubectl api-resources | grep greeting            # API server vừa "học" thêm một loại resource
kubectl get --raw /apis/lab.example.com/v1 | jq
```

**Bước 2: controller.** Trạng thái mong muốn: mỗi `Greeting` có một ConfigMap `greeting-<tên>` chứa `message`, và ConfigMap đó **thuộc sở hữu** của Greeting.

```bash
#!/usr/bin/env bash
# greeting-controller.sh — controller đồ chơi: cứ 5 giây reconcile một lần (polling, level-triggered)
set -euo pipefail
NS=${NS:-default}
echo "greeting-controller dang chay trong namespace $NS (Ctrl+C de dung)"
while true; do
  for name in $(kubectl -n "$NS" get greetings -o jsonpath='{.items[*].metadata.name}'); do
    msg=$(kubectl -n "$NS" get greeting "$name" -o jsonpath='{.spec.message}')
    uid=$(kubectl -n "$NS" get greeting "$name" -o jsonpath='{.metadata.uid}')
    # 1) Đưa ConfigMap về đúng trạng thái mong muốn (tạo nếu thiếu, sửa nếu lệch)
    cat <<EOF | kubectl -n "$NS" apply --server-side --force-conflicts \
                  --field-manager=greeting-controller -f - >/dev/null
apiVersion: v1
kind: ConfigMap
metadata:
  name: greeting-$name
  ownerReferences:
  - apiVersion: lab.example.com/v1
    kind: Greeting
    name: $name
    uid: $uid
    controller: true
    blockOwnerDeletion: true
data:
  message: "$msg"
EOF
    # 2) Báo lại trạng thái đã xử lý (qua subresource status)
    kubectl -n "$NS" patch greeting "$name" --subresource=status --type=merge \
      -p "{\"status\":{\"observedMessage\":\"$msg\"}}" >/dev/null
    echo "$(date +%T) reconciled $name"
  done
  sleep 5
done
```

```bash
chmod +x greeting-controller.sh && ./greeting-controller.sh      # terminal 1
```

🔮 **Đoán trước, rồi làm từng thí nghiệm ở terminal 2:**

| # | Thao tác | Dự đoán |
|---|---|---|
| 1 | `kubectl apply -f - <<< '{"apiVersion":"lab.example.com/v1","kind":"Greeting","metadata":{"name":"hello"},"spec":{"message":"xin chao"}}'` rồi `kubectl get gr,cm` | |
| 2 | `kubectl delete cm greeting-hello`, đợi 5 giây | |
| 3 | `kubectl edit cm greeting-hello` sửa message bằng tay | |
| 4 | Ctrl+C controller. Sửa message thành `"a"`, rồi `"b"`, rồi `"c"`. Bật lại controller | |
| 5 | **Controller vẫn tắt**: `kubectl delete gr hello`. ConfigMap còn không? | |
| 6 | Tạo Greeting với `message` dài 300 ký tự | |

<details>
<summary>💬 Giải thích</summary>

1. ConfigMap xuất hiện trong vòng 5 giây, cột `Observed` của `kubectl get gr` hiện message.
2. **Tự sửa:** ConfigMap được tạo lại, vì controller chỉ so trạng thái hiện tại với mong muốn.
3. Thay đổi bằng tay bị **ghi đè** ở vòng tiếp theo. Đây là lý do controller dùng `--force-conflicts`: nó là chủ sở hữu hợp pháp của field này (K10). Trên thực tế, sửa tay một object do operator quản lý sẽ bị "trả về" y như vậy.
4. Controller chỉ thấy `"c"`. Nó **không cần** biết đã có `"a"` và `"b"`, và đó chính là level-triggered (K5).
5. ConfigMap **vẫn bị xoá** dù controller của bạn đang tắt. Người xoá là **garbage collector** của Kubernetes, dựa vào `ownerReferences` (K9). Controller của bạn chỉ cần khai đúng quan hệ cha con.
6. Bị **apiserver từ chối** ngay (`maxLength: 200`). Schema của CRD chính là validation miễn phí.

**Từ đồ chơi đến operator thật:** thay polling bằng **informer/watch** + workqueue (K5), đọc từ cache thay vì gọi `kubectl` liên tục, ghi `status.conditions` và `observedGeneration` (K4), dùng **finalizer** khi cần dọn tài nguyên ngoài cluster (K9), và bật leader election (K5). Dân Java dùng **Java Operator SDK** (trên fabric8 client), dân Go dùng **kubebuilder / controller-runtime**.
</details>

🚀 **Mở rộng:** viết lại controller này bằng Java Operator SDK, sau đó đổi spec thành `replicas` + `image` và để controller tự tạo một Deployment. Lúc đó bạn đã viết một "Deployment controller" thu nhỏ.

🧹 `kubectl delete gr --all; kubectl delete -f greeting-crd.yaml`

---

## K12. Capstone: dựng lại dòng thời gian của `kubectl apply`

🎯 Trả lời câu hỏi phỏng vấn kinh điển *"điều gì xảy ra khi `kubectl apply` một Deployment?"* (`DevOps.md` §6.2) **bằng bằng chứng của chính bạn**, không học thuộc.

📝 **Đề bài:** mở song song 4 nguồn quan sát, sau đó apply một Deployment mới (`capstone`, 2 replica, có `readinessProbe`):

| Nguồn | Lệnh | Thấy được tầng nào |
|---|---|---|
| HTTP của kubectl | `kubectl apply -f capstone.yaml -v=8 2>&1 \| grep -E 'Request|Response Status'` | Client → apiserver |
| Watch stream | lệnh `curl …?watch=1` ở K2 (thêm `-l app=capstone` qua `&labelSelector=app%3Dcapstone`) | Từng lần ghi của từng thành phần |
| Events | `kubectl get events -w --field-selector involvedObject.kind=Pod` | Scheduler, kubelet |
| Node | `docker exec lab-worker journalctl -u kubelet -f` và `crictl ps` | kubelet, CRI, CNI |

✅ **Tiêu chí đạt:** một bảng ít nhất 10 dòng `thời điểm | thành phần | bằng chứng (dòng log/event thật) | object nào thay đổi | resourceVersion`, đi từ request đầu tiên tới lúc pod `Ready` và có mặt trong EndpointSlice (`kubectl get endpointslice -l kubernetes.io/service-name=…` nếu bạn tạo thêm Service). So bảng của bạn với `DevOps.md` §6.2. Chỗ nào khác, chỗ nào bạn chưa giải thích được?

🧠 Sau đó **gập file lại** và giải thích toàn bộ dòng thời gian này trong 5 phút cho một người khác (hoặc tự ghi âm). Chỗ nào bạn ấp úng là chỗ cần làm lại lab tương ứng.

---

# Phần III — Lộ trình, củng cố và tra cứu

## Lộ trình 3 tuần (khoảng 1 giờ/ngày)

| Tuần | Ngày 1–2 | Ngày 3–4 | Ngày 5 | Cuối tuần |
|---|---|---|---|---|
| **1 — Docker** | D1, D2 | D3, D4 | D5, D6 | D7–D9 + tự điền bảng D10 |
| **2 — Kiến trúc K8s** | Chuẩn bị kind, K1, K2 | K3, K4 | K5 | K6 + ôn flashcard tuần 1 |
| **3 — K8s nâng cao** | K7 | K8, K9 | K10 | K11, K12, rồi áp vào `order-lab` M13 |

**Ôn giãn cách:** sau mỗi lab, chép 2–3 câu 🔮 mà bạn **đoán sai** thành flashcard. Ôn lại sau 1 ngày, 3 ngày, 1 tuần, 1 tháng. Câu đoán sai có giá trị hơn câu đoán đúng.

## Câu hỏi tổng hợp (trả lời trước, mở đáp án sau)

<details>
<summary>1. Trên Docker Desktop, process của container là process của máy nào? Vì sao điều đó quan trọng?</summary>

Của VM Linux (WSL2) do Docker Desktop chạy, không phải của Windows. Từ đó suy ra: `localhost` trong container không phải Windows (dùng `host.docker.internal`), bind mount từ `C:\` chậm, và giới hạn RAM do `.wslconfig` quyết định.
</details>

<details>
<summary>2. Đổi một <code>--build-arg</code> thì cache bị hỏng từ đâu? Sửa Dockerfile thế nào?</summary>

Từ `RUN` đầu tiên sau chỗ khai báo `ARG`, vì `ARG` được đưa vào môi trường của mọi `RUN` phía sau. Sửa: khai báo `ARG` ngay trước bước cần nó, và đặt những thứ hay đổi (git SHA, thời gian build) ở cuối.
</details>

<details>
<summary>3. Exit code 137 và 143 khác nhau thế nào? Lần lượt gặp trong những tình huống nào?</summary>

137 = SIGKILL: OOM kill, hoặc hết grace period sau SIGTERM (thường do PID 1 không xử lý signal). 143 = SIGTERM rồi thoát gọn.
</details>

<details>
<summary>4. apiserver là pod, vậy ai khởi động nó?</summary>

kubelet, từ file static pod trong `/etc/kubernetes/manifests`. Không cần apiserver.
</details>

<details>
<summary>5. Control plane mất 10 phút. Liệt kê 3 thứ vẫn chạy và 3 thứ hỏng.</summary>

Vẫn chạy: pod đang chạy, traffic qua Service (rule đã có sẵn trên node), restart container do kubelet làm. Hỏng: deploy/scale, pod chết không được tạo lại ở chỗ khác, endpoint không cập nhật, HPA đứng yên.
</details>

<details>
<summary>6. Vì sao controller trong Kubernetes là level-triggered? Lợi gì khi có sự cố?</summary>

Vì nó so trạng thái hiện tại với `spec` thay vì xử lý từng sự kiện. Lỡ sự kiện, restart hay chạy lại đều cho cùng kết quả (idempotent). Nhờ vậy hệ thống tự phục hồi về đúng trạng thái sau khi control plane hoặc controller quay lại (K5, K11).
</details>

<details>
<summary>7. <code>resourceVersion</code> dùng để làm gì? Gặp lỗi 409 thì xử lý thế nào?</summary>

Để kiểm soát đồng thời theo kiểu lạc quan, và để watch tiếp từ một mốc. Gặp 409 thì đọc lại bản mới nhất, áp lại thay đổi, rồi thử lại.
</details>

<details>
<summary>8. Một node chết. Pod của Deployment được tạo lại sau bao lâu? Pod của StatefulSet thì sao?</summary>

Khoảng grace period (40–50 giây) cộng 300 giây toleration, tức là khoảng 5–6 phút. Pod StatefulSet không được tạo lại tự động cho tới khi node quay lại hoặc có người force delete, để đảm bảo tối đa một bản sao mang cùng danh tính.
</details>

<details>
<summary>9. Dùng HPA và GitOps cùng lúc thì nên làm gì với field <code>replicas</code>?</summary>

Bỏ `replicas` khỏi manifest trong Git (hoặc chỉ đặt lúc tạo lần đầu) để HPA sở hữu field này. Nếu không, hai bên sẽ giành nhau (K10).
</details>

<details>
<summary>10. Policy bắt buộc có memory limit nên đặt ở Deployment hay ở Pod?</summary>

Cả hai. Đặt ở Pod để không lọt (mọi workload đều thành Pod). Đặt ở Deployment/StatefulSet/Job để báo lỗi sớm và rõ ràng ngay lúc apply.
</details>

<details>
<summary>11. Namespace kẹt <code>Terminating</code>: bạn xử lý theo thứ tự nào?</summary>

Tìm object còn sót lại trong namespace, xem finalizer của nó, rồi tìm controller sở hữu finalizer đó (đã bị gỡ? đang lỗi?). Sửa hoặc khôi phục controller đó. Chỉ gỡ finalizer bằng tay khi đã chắc tài nguyên bên ngoài đã được dọn sạch.
</details>

<details>
<summary>12. Vì sao Secret trong etcd của kind đọc được ở dạng rõ? Trên production cần làm gì?</summary>

Base64 chỉ là encoding, và kind không bật encryption at rest. Trên production: bật `EncryptionConfiguration`/KMS, giới hạn truy cập etcd và các bản backup, giới hạn RBAC `get/list secrets`, hoặc dùng secret manager bên ngoài (`security-architecture-vi.md` §10).
</details>

## Cheat sheet

**Docker:**

```bash
docker build --progress=plain -t app .            # xem bước nào CACHED
docker history --no-trunc app                      # layer + lệnh tạo ra nó (soát secret)
docker run --init --read-only --tmpfs /tmp --cap-drop ALL \
  --security-opt no-new-privileges -u 10001 -m 512m --cpus 1 --pids-limit 200 app
docker events --filter type=container             # vòng đời: kill/die/oom/restart
docker inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}}' <c>
docker run --rm -it --network container:<c> --pid container:<c> nicolaka/netshoot
docker compose config                              # file sau khi nội suy + gộp
docker system df && docker builder prune
```

**kubectl (hiểu sâu):**

```bash
kubectl get pods -v=6                              # thấy HTTP request
kubectl api-resources / kubectl explain <type.field> --recursive
kubectl get --raw /apis/<group>/<version>          # discovery
kubectl get <obj> -o yaml --show-managed-fields    # ai sở hữu field nào
kubectl apply --server-side --field-manager=<me>   # SSA
kubectl apply --dry-run=server -f x.yaml           # chạy qua admission mà không lưu
kubectl diff -f x.yaml                             # sẽ thay đổi gì
kubectl wait --for=condition=Available deploy/<d> --timeout=120s
kubectl get events --sort-by=.lastTimestamp
kubectl -n kube-system get lease                   # leader election
kubectl debug -it <pod> --image=busybox --target=<container>
kubectl debug node/<node> -it --image=busybox      # filesystem node ở /host
kubectl delete <obj> --cascade=orphan|foreground
```

**Trong node kind:**

```bash
docker exec <node> crictl pods                     # sandbox
docker exec <node> crictl ps                       # container
docker exec <node> crictl logs <container-id>
docker exec <node> journalctl -u kubelet --since "5 min ago"
docker exec lab-control-plane ls /etc/kubernetes/manifests
```

## Dọn dẹp

```bash
kill %1 2>/dev/null                                 # tắt kubectl proxy nếu còn chạy nền
kind delete cluster --name lab
docker rm -f $(docker ps -aq --filter name=sleeper --filter name=cow) 2>/dev/null
docker image rm cache-lab leak noleak 2>/dev/null
docker builder prune -f
```

---

> **Bước tiếp theo:** đem những gì vừa học vào [`order-lab`](Labs-OrderLab.md) mốc **M12** (image production-ready + compose) và **M13** (chạy trên kind). Lần này, với mỗi quyết định cấu hình (probe, limit, toleration, PriorityClass, policy…), ghi một dòng *"mình chọn vậy vì đã thấy ở lab Kx rằng…"*.
