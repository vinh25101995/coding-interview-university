# 🧪 Bộ chấm điểm tự động

Grader cho [`Database-Exercises.md`](../Database-Exercises.md) và [`OS-Exercises.md`](../OS-Exercises.md). Mỗi grader in từng test **PASS / FAIL kèm lý do** và tổng điểm; mỗi lần chấm được ghi thêm vào `scores.csv` để theo dõi tiến độ.

```bash
python3 grading/grade.py            # liệt kê các bài có grader
python3 grading/grade.py db a01     # chấm một bài
python3 grading/grade.py os         # chấm cả một module (db | os)
python3 grading/grade.py all        # chấm tất cả
```

## Cài đặt

| Cần cho | Cài gì |
| :--- | :--- |
| Mọi grader | Python 3.8+ (không cần thư viện ngoài) |
| `db a01`, `db a16`, `db m3` | PostgreSQL (vd. `docker run -d --name pg -e POSTGRES_PASSWORD=pg -p 5432:5432 postgres:16`) + `pip install "psycopg[binary]"`. Chuỗi kết nối: biến `DATABASE_URL`, mặc định `postgresql://postgres:pg@localhost:5432/postgres` |
| `db a03`–`db a13` (toydb) | JDK 17+ (`javac`, `java`). Không cần Maven/Gradle: grader tự biên dịch bằng `javac` và chạy bộ test mini (`minitest`) |
| `os a02 a03 a04 a06 a07 a11 a13` | Linux hoặc WSL2: `gcc`, `make`. Tuỳ chọn: `valgrind` (a02), `strace` (a06), gcc có ThreadSanitizer (a07) |
| `os p1`–`p4` | Toolchain Pintos; ghi đường dẫn `pintos/src` vào `os/pintos_path.txt` |
| `db m3` | `order-service` của `order-lab` đang chạy (`ORDER_LAB_URL`, mặc định `http://localhost:8080`) |

## Làm bài ở đâu

| Kiểu bài | Bạn sửa | Grader làm gì |
| :--- | :--- | :--- |
| Bài tính, đoán output, trắc nghiệm | `answers.txt` / `predictions.txt` trong thư mục bài (dòng `khoá = giá trị`, `# chú thích`) | So với đáp án; số được phép sai số ~1% |
| SQL (`db a01`) | `database/a01_sql/answers/qNN.sql` | Chạy trên 1 bộ dữ liệu công khai + 2 bộ **ẩn**, so tập kết quả (không quan tâm thứ tự dòng) |
| Isolation (`db a16`) | `database/a16_isolation/predictions.txt` | Chạy thật 15 kịch bản trên PostgreSQL bằng 2 session, chấm dự đoán của bạn theo kết quả thật |
| Java (toydb) | `database/toydb/src/main/java/toydb/<gói>/` — các lớp stub ném `UnsupportedOperationException("TODO")` | Biên dịch riêng từng gói (code dở ở gói này không làm hỏng gói khác) rồi chạy test trong `src/test/java` |
| C | `os/<bài>/student/` (giữ tên file, chữ ký hàm, target Makefile) | Biên dịch với `-Wall -Wextra -Werror`, chạy harness C trong `harness/` hoặc test hộp đen bằng Python |
| Simulator (ngôn ngữ bất kỳ) | lệnh chạy vào `os/a10_schedsim/cmd.txt`, `os/a14_pagersim/cmd.txt` | Gửi JSON qua stdin, so JSON ra với mô phỏng tham chiếu; giao kèo trong `README.md` cùng thư mục |
| Pintos | code Pintos của bạn | Đọc `build/tests/**/*.result` sau `make check` (hoặc `PINTOS_RUN=1` để grader tự chạy), gom điểm theo nhóm test |

**Không sửa** các file test/harness/dữ liệu (`src/test/java`, `harness/`, `data/`, `expected.json`, `grader.py`). Đọc test để hiểu yêu cầu là được — đó cũng là một cách học.

## Danh sách grader

| Lệnh | Bài | Điểm | Kiểm tra gì |
| :--- | :--- | :--- | :--- |
| `db a00` | Trắc nghiệm lý thuyết Database | 24 | 24 câu theo §1–§20 |
| `db a01` | SQL kinh điển | 30 | 10 query × 3 bộ dữ liệu |
| `db a03` | Slotted page | 10 | insert/get/delete/compact, slot id ổn định, round-trip bytes, property test |
| `db a04` | LSM-tree | 14 | flush, compaction, tombstone, phục hồi từ WAL khi không close, property test có mở lại |
| `db a05` | Buffer pool | 12 | LRU, Clock, LRU-K đúng thứ tự đuổi; chống sequential flooding; pin/dirty/flush |
| `db a07` | Extendible hashing | 8 | đúng hình dạng directory, bất biến localDepth, so với HashMap |
| `db a08` | B+Tree | 9 | độ đầy node sau xoá (mượn/gộp), chiều cao logarit, so với TreeMap |
| `db a10` | B+Tree đa luồng | 3 | 8 thread insert/delete/search/scan đồng thời |
| `db a09` | Bloom filter | 4 | công thức m, k; không false negative; FPR gần mục tiêu |
| `db a11` | External sort | 7 | đúng kết quả, số run; sort 6 triệu số với heap 32MB |
| `db a12` | Join | 4 | 3 thuật toán khớp kết quả, khoá trùng, null; tốc độ hash/sort-merge |
| `db a13` | Volcano | 7 | truy vấn đầy đủ join–aggregate–sort–limit; Limit dừng sớm; Sort là pipeline breaker |
| `db a16` | Isolation | 18 | dự đoán 15 ô anomaly × level + 3 câu lý thuyết |
| `db a18` | ARIES | 17 | ATT, DPT, redo, undo, CLR, giá trị cuối |
| `db m3` | order-lab chống bán vượt | 10 | 200 request đồng thời mua hàng còn 10; đơn [A,B] và [B,A] song song |
| `os a00` | Trắc nghiệm lý thuyết OS | 24 | 24 câu theo §1–§15 |
| `os a02` | words | 14 | định dạng, stdin, lỗi file, file lớn, valgrind, bản đa luồng |
| `os a03` | fork/exec (✍️) + mytimeout | 15 + 11 | đoán output; exit code 124/137/127, không busy-wait |
| `os a04` | Shell | 25 | built-in, PATH, redirect, pipe 6 tầng, không rò fd, Ctrl+C trong pseudo-terminal |
| `os a06` | Lock tự cài | 14 | loại trừ lẫn nhau, futex ngủ khi chờ, 0 syscall khi không tranh chấp |
| `os a07` | Monitor | 18 | bounded buffer, readers/writers ưu tiên writer, barrier; bơm spurious wakeup; ThreadSanitizer |
| `os a08` `a09` `a12` `a14` `a16` `a17` | Bài tính | 13–20 mỗi bài | Banker, scheduling, dịch địa chỉ, thay trang, queueing, file system |
| `os a10` | Scheduler simulator | 22 | FCFS/SJF/SRTF/RR trên đề bài + 16 workload ngẫu nhiên |
| `os a11` | HTTP server | 17 | file/thư mục/404, path traversal, 40 client đồng thời, client treo, proxy, không rò fd |
| `os a13` | malloc | 17 | căn lề, toàn vẹn dữ liệu, tái dùng, gộp khối, utilization ≥ 50% / 65%, tốc độ |
| `os a14` | Pager simulator | 18 | FIFO/LRU/OPT/Clock, Bélády, workload ngẫu nhiên |
| `os p1`–`p4` | Pintos | 100 mỗi project | theo nhóm test của Pintos |

Bài không có grader (thí nghiệm đo đạc, thiết kế, viết báo cáo) tự đánh giá theo mục ✅ Tiêu chí đạt trong đề.

## Ghi chú về độ tin cậy

- Mọi grader đã được chạy với **lời giải tham chiếu** (đạt 100%) và với **lời giải cố ý sai** (vd. bỏ khoá, `if` thay `while`, không gộp khối, không ghi WAL, đếm nhầm tombstone) để chắc test bắt được lỗi. Lời giải tham chiếu không đi kèm bộ này.
- Test đa luồng có yếu tố ngẫu nhiên: nếu một test lúc qua lúc trượt, gần như chắc chắn code có race — đừng bỏ qua.
- Grader chạy code của bạn trên máy bạn; đừng chạy grader với code bạn không tin.
