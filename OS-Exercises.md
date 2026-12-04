# Bài tập thực hành — Operating Systems (theo CS162)

Bài tập đi kèm [`OS.md`](OS.md). Quy ước chung (🎯 📝 ✅ 💡 🧠 🚀, độ khó ⭐) xem [`Labs-OrderLab.md`](Labs-OrderLab.md#-quy-ước-chung-cho-mọi-bài).

Bộ bài này **phỏng theo** homework và project của [CS162 (UC Berkeley)](https://cs162.org), được **viết lại** cho người tự học: đề bài tách thành bước nhỏ, có tiêu chí kiểm chứng tự động, thêm bài tính có đáp án và bài liên hệ Linux/JVM. Không chép đề gốc — khi muốn đọc spec đầy đủ, mở link CS162 ghi ở từng bài.

| Phần | Nội dung | Tương ứng CS162 |
| :--- | :--- | :--- |
| **A — Bài tập theo chương** | 🛠 lập trình hệ thống (C), ✍️ bài tính có đáp án, 🔬 quan sát trên Linux/JVM | HW0–HW6, discussion worksheet |
| **P — Project Pintos** | Tự cài phần lõi của một OS thật chạy trong QEMU | Project 0–3 |
| **B — Mốc `order-lab`** | Nhìn hệ thống backend của bạn bằng "kính hiển vi OS" | — |

> ⚖️ **Về tính trung thực học thuật:** nếu bạn đang **học CS162 chính thức** (hoặc một khoá tương tự), đừng dùng tài liệu này để làm bài nộp, và không public code Pintos lên GitHub — đó là quy định của khoá học. Bộ bài này dành cho người tự học.

### Môi trường

```bash
# Linux (Ubuntu 22.04/24.04, WSL2 được) hoặc container:
docker run -it --rm --privileged -v "$PWD":/work -w /work ubuntu:24.04 bash
apt update && apt install -y build-essential gdb valgrind strace ltrace linux-tools-generic \
  qemu-system-x86 python3 git cgdb clang
```

- Ngôn ngữ: **C** cho A2–A4, A6, A11, A13 và Pintos (giống CS162). A10, A14, A19, A20 viết bằng ngôn ngữ nào cũng được (Java/Rust/Go/Python).
- **Pintos:** bản dùng trong CS162 nằm trong repo nội bộ của khoá. Người tự học dùng **[Pintos của Stanford](https://web.stanford.edu/class/cs140/projects/pintos/pintos.html)** (cùng nguồn gốc, cùng bộ test). Khác biệt chính: Stanford làm `threads` trước `userprog` và có thêm project `vm`; CS162 làm `userprog` trước và thêm phần *user threads*. Bài P1–P3 dưới đây theo thứ tự CS162 và ghi rõ tên test tương ứng trong bản Stanford.
- Luôn bật `-Wall -Wextra -Werror -g -fsanitize=address,undefined` cho bài C ngoài Pintos.

## 🧪 Chấm điểm tự động

Thư mục [`grading/`](grading/README.md) có grader cho các bài đánh dấu 🧪. Chạy từ thư mục gốc repo (Linux/WSL):

```bash
python3 grading/grade.py            # liệt kê bài có grader
python3 grading/grade.py os a04     # chấm một bài
python3 grading/grade.py os         # chấm toàn bộ OS
```

| Loại | Bài | Cần |
| :--- | :--- | :--- |
| Trắc nghiệm lý thuyết 24 câu (§1–§15) | `os a00` | Python 3.8+ |
| Bài tính / đoán output | `os a03 a08 a09 a12 a14 a16 a17` | — |
| Lập trình hệ thống C, harness + test hộp đen | `os a02 a03 a04 a06 a07 a11 a13` | gcc, make; tuỳ chọn valgrind, strace |
| Simulator viết bằng ngôn ngữ bất kỳ (giao kèo JSON) | `os a10 a14` | — |
| Pintos (đọc kết quả `make check`, gom điểm theo nhóm test) | `os p1 p2 p3 p4` | toolchain Pintos |

Bài không có 🧪 (A0, A1, A5, A15, A18–A20, P0, M22–M24) tự đánh giá theo ✅ Tiêu chí đạt; A20 có thể dùng bộ test của MIT 6.5840.

### Bảng tiến độ

| # | Bài | Chương | CS162 | Loại | Độ khó | Xong |
|---|---|---|---|---|---|---|
| A0 | Môi trường + "chương trình in chính nó ra như thế nào" | §1 | HW0 | 🔬 | ⭐ | ☐ |
| A1 | GDB, strace, ltrace, objdump — bộ công cụ | §1–2 | HW0, Dis 0 | 🔬 | ⭐ | ☐ |
| A2 | Word count với intrusive linked list | §2 | HW1 | 🛠 | ⭐⭐ | ☐ |
| A3 | fork / exec / wait / signal lab | §2 | Dis 1 | 🛠✍️ | ⭐ | ☐ |
| A4 | Shell của riêng bạn | §2–3 | HW2 | 🛠 | ⭐⭐⭐ | ☐ |
| A5 | Race condition lab | §4 | Dis 2–3 | 🛠🔬 | ⭐ | ☐ |
| A6 | Tự cài 4 loại lock & đo | §5 | Dis 3 | 🛠 | ⭐⭐ | ☐ |
| A7 | Monitor: bounded buffer, readers/writers, barrier | §6 | Dis 3–4 | 🛠 | ⭐⭐ | ☐ |
| A8 | Deadlock: tái hiện, phát hiện, Banker (có đáp án) | §7 | Dis 5 | 🛠✍️ | ⭐⭐ | ☐ |
| A9 | Bài tính scheduling (có đáp án) | §8 | Dis 5–6 | ✍️ | ⭐ | ☐ |
| A10 | Scheduler simulator: FCFS, SRTF, RR, MLFQ, stride | §8 | — | 🛠 | ⭐⭐ | ☐ |
| A11 | HTTP server: từng bước tới thread pool | §3, 6 | HW3 | 🛠 | ⭐⭐⭐ | ☐ |
| A12 | Bài tính dịch địa chỉ & TLB (có đáp án) | §9–10 | Dis 6–7 | ✍️ | ⭐ | ☐ |
| A13 | Tự viết `malloc` | §9 | HW4 | 🛠 | ⭐⭐⭐ | ☐ |
| A14 | Thay trang: tính tay + simulator | §11 | Dis 7 | ✍️🛠 | ⭐⭐ | ☐ |
| A15 | Quan sát virtual memory trên Linux & JVM | §9–11 | — | 🔬 | ⭐⭐ | ☐ |
| A16 | Queueing & I/O: tính và đo (có đáp án) | §12 | Dis 8 | ✍️🔬 | ⭐⭐ | ☐ |
| A17 | Bài tính file system (có đáp án) | §13 | Dis 9 | ✍️ | ⭐ | ☐ |
| A18 | Crash consistency: `fsync`, atomic rename, mini journal | §14 | Dis 9–10 | 🛠🔬 | ⭐⭐ | ☐ |
| A19 | MapReduce qua RPC, chịu worker chết | §15 | HW5, RPC Lab | 🛠 | ⭐⭐⭐ | ☐ |
| A20 | Replicated KV store bằng Raft | §16 | HW6 | 🛠 | ⭐⭐⭐ | ☐ |
| P0 | Pintos: lần theo một page fault | §1–2 | Project 0 | 🛠 | ⭐⭐ | ☐ |
| P1 | Pintos: User Programs | §2–3 | Project 1 | 🛠 | ⭐⭐⭐ | ☐ |
| P2 | Pintos: Threads | §5–8 | Project 2 | 🛠 | ⭐⭐⭐ | ☐ |
| P3 | Pintos: File Systems | §13–14 | Project 3 | 🛠 | ⭐⭐⭐ | ☐ |
| P4 | Pintos: Virtual Memory (tuỳ chọn) | §9–11 | Stanford Project 3 | 🛠 | ⭐⭐⭐ | ☐ |
| M22–M24 | Mốc `order-lab` | §4–14 | — | 🔬 | ⭐⭐ | ☐ |

Lộ trình 14 tuần gợi ý: [`OS.md` §18.1](OS.md).

---

# Phần A — Bài tập theo chương

## A0 — Môi trường + "chương trình in chính nó ra như thế nào" ⭐

🎯 §1. Thấy được ranh giới user/kernel trong một chương trình 5 dòng. (Phỏng theo HW0.)

📝 **Đề bài:**

1. Viết `hello.c` in `Hello` rồi đọc một dòng từ stdin. Biên dịch tĩnh (`-static`) và động.
2. `strace ./hello` — liệt kê **mọi** syscall, đánh dấu cái nào do bạn gọi, cái nào do loader/libc tự gọi (`execve`, `brk`, `mmap`, `arch_prctl`…).
3. `ltrace ./hello` (bản động) — so sánh lời gọi thư viện với syscall: `printf` thành `write` lúc nào? (thử có/không `\n`, có/không chuyển hướng stdout ra file.)
4. Viết lại chương trình **không dùng libc**: chỉ dùng inline assembly gọi `syscall` cho `write` và `exit` (`-nostdlib`).

✅ **Tiêu chí đạt:** bảng syscall của bản static vs dynamic (số lượng, cái nào khác); giải thích được vì sao `printf("Hello")` không có `\n` mà chuyển hướng ra file thì `write` chỉ xảy ra lúc thoát; bản `-nostdlib` chạy và `strace` chỉ còn 3 syscall (`execve`, `write`, `exit`).

---

## A1 — GDB, strace, ltrace, objdump — bộ công cụ ⭐

🎯 §1–2. Công cụ dùng cho mọi bài sau (đặc biệt Pintos).

📝 **Đề bài:** với một chương trình đệ quy có lỗi (vd. truy cập `NULL` ở độ sâu 5):

- GDB: `break`, `run`, `bt`, `frame`, `info registers`, `x/16xw $sp`, `watch`, `finish`; in địa chỉ biến cục bộ ở mỗi tầng đệ quy → stack lớn lên theo hướng nào? mỗi frame bao nhiêu byte?
- `objdump -d` hàm đệ quy: chỉ ra lệnh `push rbp`, `call`, `ret`, chỗ cấp phát frame.
- Core dump: `ulimit -c unlimited`, mở core bằng GDB.

✅ **Tiêu chí đạt:** `NOTES.md` có bản đồ stack frame (return address, saved rbp, biến cục bộ) vẽ từ output thật; tìm được dòng lỗi từ core dump mà không chạy lại chương trình.

---

## A2 — Word count với intrusive linked list ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a02` · nộp bài: `grading/os/a02_words/student/` (Makefile tạo `words`, tuỳ chọn `words_mt`). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §2. Làm quen C hệ thống và cấu trúc dữ liệu kiểu kernel. (Phỏng theo [HW1 List](https://cs162.org/static/hw/hw-list/).)

📝 **Đề bài:**

1. `words file1 file2 …` đếm tần suất từ (không phân biệt hoa thường, chỉ chữ cái), in theo tần suất giảm dần rồi theo bảng chữ cái.
2. Cài **hai** phiên bản danh sách:
   - Danh sách liên kết thường (`struct node { char *word; int count; struct node *next; }`).
   - **Intrusive list** kiểu Pintos/Linux: `struct list_elem { prev, next }` nhúng **bên trong** `struct word_count`, lấy lại struct chứa nó bằng macro `list_entry(elem, struct word_count, elem)` (dùng `offsetof`). Tự cài `list_init`, `list_push_back`, `list_remove`, `list_sort`.
3. Phiên bản đa luồng: mỗi file một thread (`pthread`), cùng ghi vào một danh sách chung có mutex.

✅ **Tiêu chí đạt:** kết quả 3 phiên bản giống hệt nhau trên bộ test (tự tạo vài file văn bản lớn, so với `tr -cs 'A-Za-z' '\n' | tr A-Z a-z | sort | uniq -c | sort -k1,1nr -k2`); `valgrind --leak-check=full` sạch; bỏ mutex ở bản đa luồng → chạy 20 lần thấy kết quả sai/crash (chứng minh race).

🧠 Vì sao kernel dùng intrusive list thay vì list chứa con trỏ? (gợi ý: không cần cấp phát thêm khi chèn, một object nằm trong nhiều list cùng lúc.)

---

## A3 — fork / exec / wait / signal lab 🛠✍️ ⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a03` · nộp bài: `grading/os/a03_fork/answers.txt` (phần ✍️) và `grading/os/a03_timeout/student/mytimeout.c`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §2.3–2.4.

📝 **Đề bài:**

**Phần ✍️ — đoán output trước, chạy sau:**

```c
// (a)
int main() { int x = 1; if (fork() == 0) { x++; printf("child %d\n", x); } else { wait(NULL); printf("parent %d\n", x); } }
// (b)
int main() { for (int i = 0; i < 3; i++) fork(); printf("hi\n"); }
// (c)
int main() { printf("A"); fork(); printf("B\n"); }          // chạy ra terminal, rồi ./c > out.txt
// (d)
int main() { int fd = open("f.txt", O_WRONLY|O_CREAT|O_TRUNC, 0644);
             if (fork() == 0) { write(fd, "child\n", 6); } else { wait(NULL); write(fd, "parent\n", 7); } }
// (e)
int main() { if (fork() == 0) { execlp("ls", "ls", NULL); printf("after exec\n"); } wait(NULL); printf("done\n"); }
```

**Phần 🛠:**

1. Tạo **zombie** có chủ đích (con exit, cha `sleep(30)` không wait) → thấy `Z` trong `ps -o pid,stat,cmd`. Sửa bằng `SIGCHLD` handler gọi `waitpid(-1, …, WNOHANG)` trong vòng lặp.
2. Viết `timeout N cmd…`: chạy `cmd`, nếu quá N giây thì `SIGTERM`, thêm 2 giây nữa thì `SIGKILL`; trả về exit status giống lệnh `timeout` của coreutils (124 khi hết giờ).

✅ **Tiêu chí đạt:** đáp án (a)–(e) viết ra **trước** khi chạy, sai câu nào ghi lý do; `timeout` qua 4 test: lệnh xong sớm (giữ exit code), lệnh bị TERM, lệnh bỏ qua TERM (bị KILL), lệnh không tồn tại (127).

<details>
<summary>💡 Đáp án phần ✍️</summary>

(a) `child 2` rồi `parent 1` — address space tách riêng. (b) 8 dòng `hi`. (c) Terminal (line-buffered): `AB` `AB` — `A` nằm trong buffer chưa flush bị nhân đôi khi `fork`; ra file cũng `AB` hai lần. Nếu thêm `\n` sau `A` thì terminal in `A` một lần, nhưng ra file vẫn hai lần (full-buffered). (d) File chứa `child` rồi `parent` — fd chia sẻ cùng open file description nên **chia sẻ offset**, không ghi đè nhau. (e) Kết quả `ls` rồi `done`; `after exec` không bao giờ in vì `exec` thành công không trả về.
</details>

---

## A4 — Shell của riêng bạn ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a04` · nộp bài: `grading/os/a04_shell/student/` (Makefile tạo `mysh`). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §2–3: process, fd, `dup2`, pipe, signal, process group. (Phỏng theo [HW2 Shell](https://cs162.org/static/hw/hw-shell/).)

📝 **Đề bài:** viết `mysh` theo từng bước, mỗi bước một commit + test:

1. **Built-in:** `exit`, `pwd`, `cd` (có `cd` không tham số → `$HOME`), `help`. Vì sao `cd` **phải** là built-in?
2. **Chạy chương trình:** `fork` + `execv` với đường dẫn đầy đủ, rồi tự **tìm trong `$PATH`** (không dùng `execvp`).
3. **Redirect:** `cmd > out`, `cmd < in`, `cmd >> out`, `cmd 2> err`.
4. **Pipe:** `a | b | c | …` với số lệnh tuỳ ý — đóng đúng mọi đầu pipe thừa.
5. **Signal & job control:** Ctrl+C / Ctrl+Z chỉ tác động tới chương trình đang chạy, không giết shell. Mỗi job một **process group** (`setpgid`), job tiền cảnh được trao terminal bằng `tcsetpgrp`; shell bỏ qua `SIGINT`, `SIGTSTP`, `SIGTTOU`; con khôi phục handler mặc định trước `exec`.
6. 🚀 `&` (chạy nền), `jobs`, `fg`, `bg`, `wait`.

✅ **Tiêu chí đạt:** script test (bash hoặc Python `pexpect`) so sánh output `mysh` với `bash` cho ≥ 20 lệnh, gồm: `ls -l | grep c | wc -l`, `cat < in.txt | sort > out.txt`, `cd /tmp; pwd`, lệnh không tồn tại (thông báo lỗi, shell vẫn sống), pipe 5 tầng; `sleep 100` rồi Ctrl+C → shell vẫn sống, `ps` không còn `sleep`; không rò fd (kiểm tra `ls /proc/$$/fd` của shell sau 100 lệnh pipe vẫn chỉ có 0, 1, 2 — `valgrind --track-fds=yes`).

<details>
<summary>💡 Gợi ý</summary>

- Viết hàm tách lệnh thành `struct command { char **argv; char *in, *out; int append; }` trước; parser riêng dễ test.
- Pipe N lệnh: tạo N−1 pipe trước, mỗi con `dup2` đúng 2 đầu rồi **đóng tất cả** các fd pipe; cha đóng tất cả rồi `waitpid` từng con.
- Thứ tự quan trọng: gọi `setpgid` ở **cả** cha và con (tránh race ai chạy trước).
</details>

🧠 Vì sao nếu shell quên đóng đầu ghi của pipe, `cat file | wc -l` treo? Vì sao lệnh `exit` trong một pipeline (`exit | cat`) không làm thoát shell trong bash?

---

## A5 — Race condition lab ⭐

🎯 §4.3–4.5.

📝 **Đề bài:**

1. C: 4 thread × 10 triệu lần `counter++` → in kết quả 10 lần chạy. Sửa bằng (a) `pthread_mutex`, (b) `__atomic_fetch_add`, (c) mỗi thread biến cục bộ rồi cộng lại cuối cùng. Đo thời gian 4 cách.
2. `objdump -d` vòng lặp `counter++` bản `-O0` và `-O2`: chỉ ra load/add/store. Vì sao bản `-O2` có thể cho kết quả sai **khác kiểu** (compiler gom thành một lần cộng)?
3. Java: cùng thí nghiệm với `int`, `volatile int` (vẫn sai — vì sao?), `synchronized`, `AtomicInteger`, `LongAdder`, ở 1/2/4/8 thread.
4. **Store reordering** (thí nghiệm Dekker): hai thread, `x = 1; r1 = y;` và `y = 1; r2 = x;` lặp 1 triệu lần với rào chắn đồng bộ bắt đầu → đếm số lần thấy `r1 == 0 && r2 == 0` (không thể xảy ra nếu bộ nhớ tuần tự). Thêm `__atomic_thread_fence(__ATOMIC_SEQ_CST)` → về 0.

✅ **Tiêu chí đạt:** bảng thời gian 4 cách C và 5 cách Java; bước 4 bắt được ít nhất một lần `0,0` trên x86 (store buffer) và giải thích được bằng §4.5.

🧠 Vì sao `LongAdder` nhanh hơn `AtomicInteger` khi nhiều thread, và khi nào **không** nên dùng nó?

---

## A6 — Tự cài 4 loại lock & đo ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a06` · nộp bài: `grading/os/a06_locks/student/locks.c` + `locks.h`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §5.

📝 **Đề bài:** cài cùng một interface `lock()/unlock()` bằng C11 atomics:

1. Spinlock `test_and_set` (`atomic_flag`).
2. Test-and-test-and-set + exponential backoff (`_mm_pause()` / `sched_yield`).
3. **Ticket lock** (FIFO, công bằng): `next_ticket`, `now_serving`.
4. Mutex dùng **futex** theo mã trong `OS.md` §5.1 (`syscall(SYS_futex, …)`).

Benchmark: N thread (1, 2, 4, 8, 16, gấp đôi số core) cùng tăng một biến chung, đoạn găng dài 0, 100, 10 000 vòng lặp rỗng. So với `pthread_mutex_t`.

✅ **Tiêu chí đạt:**

- Test đúng đắn: counter cuối = N × số lần, chạy 50 lần.
- Bảng throughput 5 lock × số thread × độ dài đoạn găng; chỉ ra trường hợp spinlock **thắng** (đoạn găng ngắn, ≤ số core) và **thua thảm** (số thread > số core).
- `strace -c -f`: futex mutex không tranh chấp (1 thread) có **0** lần gọi `futex`.
- Ticket lock: đo độ lệch số lần mỗi thread lấy được lock (công bằng) so với spinlock thường.

---

## A7 — Monitor: bounded buffer, readers/writers, barrier ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a07` · nộp bài: `grading/os/a07_monitor/student/monitor.c` (grader bơm cả spurious wakeup). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §6.

📝 **Đề bài:** chỉ dùng `pthread_mutex_t` + `pthread_cond_t`:

1. **Bounded buffer** N phần tử, M producer, K consumer. Thêm `close()`: consumer nhận được hết phần tử còn lại rồi mới thấy "đã đóng".
2. **Readers/writers ưu tiên writer** theo đúng mô hình 4 biến đếm + 2 CV trong `OS.md` §6.3.
3. **Barrier tái sử dụng được** cho N thread (cẩn thận: một thread nhanh có thể vào vòng sau trước khi thread chậm ra khỏi vòng trước → dùng "generation").
4. Cố ý thay `while` bằng `if` trong (1) với 4 consumer → viết test bắt được lỗi (dequeue từ buffer rỗng).

✅ **Tiêu chí đạt:** stress test mỗi cấu trúc 1 triệu thao tác, chạy dưới `-fsanitize=thread` (ThreadSanitizer) không cảnh báo; (2): test chứng minh writer chờ không bị bỏ đói khi reader đến liên tục; (4) test đỏ với `if`, xanh với `while`.

🚀 Viết lại bounded buffer bằng 3 semaphore (`OS.md` §6.1), rồi cố ý đảo thứ tự `P()` để tái hiện deadlock.

---

## A8 — Deadlock: tái hiện, phát hiện, Banker ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a08` · nộp bài: `grading/os/a08_banker/answers.txt` (phần 2). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §7.

📝 **Đề bài:**

**🛠 Phần 1:** chương trình chuyển tiền giữa 10 tài khoản bằng 8 thread, mỗi tài khoản một mutex, khoá `from` rồi `to` → treo sau vài giây. Gắn GDB (`thread apply all bt`) chứng minh chu trình chờ. Sửa bằng (a) khoá theo thứ tự id, (b) `pthread_mutex_trylock` + thả hết + backoff. Cài thêm **wait-for graph** đơn giản: mỗi thread ghi "đang giữ / đang chờ" vào bảng chung, một thread giám sát tìm chu trình mỗi giây và in ra.

**✍️ Phần 2 — Banker.** Tổng tài nguyên A = 9, B = 6, C = 5.

| Thread | Allocation (A,B,C) | Max (A,B,C) |
| :--- | :--- | :--- |
| T0 | 1, 1, 0 | 4, 3, 2 |
| T1 | 2, 0, 1 | 3, 2, 2 |
| T2 | 3, 1, 1 | 6, 2, 3 |
| T3 | 0, 2, 1 | 2, 4, 2 |
| T4 | 1, 0, 1 | 2, 1, 3 |

1. Tính Available và ma trận Need.
2. Trạng thái có safe không? Nếu có, đưa ra một safe sequence.
3. T4 xin thêm (1, 0, 1). Có cấp không?
4. (Làm lại từ trạng thái ban đầu) T1 xin thêm (1, 0, 0). Có cấp không?

✅ **Tiêu chí đạt:** phần 1 chạy 10 phút không treo với cả 2 cách sửa, tổng tiền không đổi; phần 2 tự giải rồi viết chương trình Banker kiểm tra lại đáp án của chính mình.

<details>
<summary>💡 Đáp án phần 2</summary>

1. Tổng allocation = (7, 4, 4) → **Available = (2, 2, 1)**. Need: T0 (3,2,2), T1 (1,2,1), T2 (3,1,2), T3 (2,2,1), T4 (1,1,2).
2. **Safe**, ví dụ: T1 (Avail → 4,2,2) → T3 (→ 4,4,3) → T0 (→ 5,5,3) → T2 (→ 8,6,4) → T4 (→ 9,6,5).
3. Hợp lệ (≤ Need, ≤ Available) nhưng sau khi cấp: Available = (1, 2, 0), Need T4 = (0, 1, 1). Mọi thread đều cần ≥ 1 đơn vị C mà C = 0 → không ai chạy xong được → **unsafe → từ chối** (T4 phải chờ).
4. Sau khi cấp: Available = (1, 2, 1), Need T1 = (0, 2, 1) → T1 chạy xong được (→ 4,2,2) rồi T3, T0, T2, T4 như câu 2 → **safe → cấp**.
</details>

---

## A9 — Bài tính scheduling ✍️ ⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a09` · nộp bài: `grading/os/a09_sched/answers.txt`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §8.2. Vẽ biểu đồ Gantt **bằng tay** trước, dùng A10 kiểm tra sau.

📝 **Đề bài:**

| Process | Arrival | Burst |
| :--- | :--- | :--- |
| P1 | 0 | 8 |
| P2 | 1 | 4 |
| P3 | 2 | 9 |
| P4 | 3 | 5 |

Với FCFS, SJF (không preempt), SRTF, RR (q = 4): vẽ Gantt, tính waiting time và turnaround time trung bình; với RR tính thêm response time. Quy ước RR: process mới đến vào hàng **trước** process vừa bị preempt cùng thời điểm; context switch = 0.

Câu thêm:

1. RR với q = 1 và q = 100 thì giống thuật toán nào? Với 4 job cùng burst 100, đến cùng lúc, RR q = 1 so với FCFS về average turnaround thế nào?
2. MLFQ 3 mức (q = 2, 4, FCFS), một job CPU-bound 20 đơn vị và một job tương tác dùng CPU 1 đơn vị rồi chờ I/O 3 đơn vị, lặp lại. Vẽ 20 đơn vị thời gian đầu. Job tương tác nằm ở mức nào?
3. Ba thread có ticket 100, 50, 250 (lottery). Xác suất mỗi thread được chạy mỗi lượt? Sau 1000 lượt kỳ vọng mỗi thread chạy bao nhiêu lượt?

✅ **Tiêu chí đạt:** khớp đáp án; giải thích bằng lời vì sao SRTF có waiting nhỏ nhất và RR lớn nhất ở bảng này.

<details>
<summary>💡 Đáp án</summary>

- **FCFS:** P1 0–8, P2 8–12, P3 12–21, P4 21–26. Waiting 0, 7, 10, 18 → **8.75**. Turnaround 8, 11, 19, 23 → **15.25**.
- **SJF:** P1 0–8, P2 8–12, P4 12–17, P3 17–26. Waiting 0, 7, 15, 9 → **7.75**. Turnaround 8, 11, 24, 14 → **14.25**.
- **SRTF:** P1 0–1, P2 1–5, P4 5–10, P1 10–17, P3 17–26. Waiting P1 9, P2 0, P3 15, P4 2 → **6.5**. Turnaround 17, 4, 24, 7 → **13**.
- **RR q=4:** P1 0–4, P2 4–8, P3 8–12, P4 12–16, P1 16–20, P3 20–24, P4 24–25, P3 25–26. Xong: P1 20, P2 8, P3 26, P4 25. Turnaround 20, 7, 24, 22 → **18.25**. Waiting 12, 3, 15, 17 → **11.75**. Response 0, 3, 6, 9 → **4.5**.
- Câu 1: q rất lớn → FCFS; q rất nhỏ → "processor sharing" (mọi job chạy song song chậm đi). 4 job × 100: FCFS turnaround 100, 200, 300, 400 → 250; RR q=1 xong ở 397, 398, 399, 400 → ~398.5 — **tệ hơn nhiều**, RR chỉ tốt cho response time.
- Câu 2: job tương tác luôn nhường CPU trước khi hết quantum nên ở lại **mức cao nhất**; job CPU-bound bị hạ dần xuống mức FCFS và chạy khi job tương tác đang chờ I/O.
- Câu 3: 100/400 = 25%, 12.5%, 62.5% → kỳ vọng 250, 125, 625 lượt.
</details>

---

## A10 — Scheduler simulator: FCFS, SRTF, RR, MLFQ, stride ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a10` · nộp bài: lệnh chạy simulator vào `grading/os/a10_schedsim/cmd.txt` — giao kèo JSON trong README cùng thư mục. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §8. Biến bài tính A9 thành công cụ.

📝 **Đề bài:** simulator rời rạc theo thời gian: đầu vào là danh sách job (arrival, chuỗi CPU burst / I/O burst), đầu ra là Gantt dạng text + bảng chỉ số (waiting, turnaround, response, số context switch, CPU utilization). Cài FCFS, SJF, SRTF, RR (q tham số), MLFQ (số mức, quantum mỗi mức, chu kỳ boost), stride scheduling. Thêm chi phí context switch tham số hoá.

✅ **Tiêu chí đạt:** unit test bằng đúng đáp án A9; thí nghiệm: 100 job ngẫu nhiên (90% ngắn, 10% dài) → biểu đồ average response time theo q của RR (q = 1…50) có tính chi phí context switch 0.1 → tìm q tối ưu; chứng minh MLFQ **không** boost thì job dài chết đói khi job ngắn đến liên tục.

---

## A11 — HTTP server: từng bước tới thread pool ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a11` · nộp bài: `grading/os/a11_http/student/` (Makefile tạo `httpserver`). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §3.4, §6. (Phỏng theo [HW3 HTTP](https://cs162.org/static/hw/hw-http/).)

📝 **Đề bài:** `httpserver --files www/ --port 8000 [--num-threads N] [--proxy host:port]`:

1. **Phục vụ file:** parse request line, `GET /path` → trả file với `Content-Type` (theo đuôi) và `Content-Length`; thư mục có `index.html` thì trả nó, không có thì liệt kê thư mục dạng HTML; `404` khi không có. Chặn `..`.
2. **Ba mô hình đồng thời**, chọn bằng tham số: một thread (lần lượt), fork mỗi kết nối, thread mỗi kết nối, **thread pool** N thread lấy fd client từ một **work queue** (bounded buffer của A7).
3. **Proxy mode:** chuyển tiếp hai chiều giữa client và upstream bằng 2 thread (hoặc `poll`), đóng đúng khi một bên đóng.
4. Xử lý *short write*, `SIGPIPE` (client đóng sớm), client gửi chậm (timeout đọc).

✅ **Tiêu chí đạt:** `curl` và trình duyệt tải được trang có ảnh; `ab -n 10000 -c 100` (hoặc `wrk`) cho 4 mô hình → bảng throughput + p99 với file nhỏ và một handler cố ý `sleep(100ms)`; thread pool với N = 4 khi có 100 client chậm → chứng minh client mới bị chờ (hiện tượng hàng đợi, liên hệ §12.3); `valgrind`/ASan sạch; không rò fd sau 10 000 request.

🚀 Thêm mô hình `epoll` một thread và so sánh với thread pool khi 10 000 kết nối idle (liên hệ [Networking A11](Networking-Exercises.md)).

---

## A12 — Bài tính dịch địa chỉ & TLB ✍️ ⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a12` · nộp bài: `grading/os/a12_addr/answers.txt`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §9–10.

📝 **Đề bài:**

1. Hệ 32-bit, trang 4KB, page table 2 tầng (10/10/12), PTE 4 byte. Dịch địa chỉ ảo `0x00403ABC`: chỉ số tầng 1? tầng 2? offset? Biết entry tầng 1 tương ứng trỏ tới bảng tầng 2 hợp lệ và entry tầng 2 có PFN = `0x2F` → địa chỉ vật lý?
2. x86-64: địa chỉ ảo 48-bit, trang 4KB, PTE 8 byte. Mỗi bảng bao nhiêu entry? Cần bao nhiêu tầng? Nếu dùng bảng **phẳng** thì mỗi process tốn bao nhiêu bộ nhớ cho page table?
3. TLB 64 entry. TLB reach với trang 4KB? Với trang 2MB?
4. TLB hit 0.5ns, truy cập bộ nhớ 80ns, page walk 4 tầng (mỗi tầng 1 lần truy cập bộ nhớ, không cache), hit rate 98%. Effective access time?
5. Truy cập bộ nhớ 100ns, xử lý page fault (major) 10ms, tỉ lệ fault 1/1000 truy cập. EAT? Chậm hơn bao nhiêu lần?
6. Base & bound: base = 0x4000, bound = 0x2000. Địa chỉ ảo 0x1A00 và 0x2100 dịch ra gì?

✅ **Tiêu chí đạt:** khớp đáp án; viết script nhỏ (Python) dịch địa chỉ cho câu 1 với page table mô phỏng bằng dict để kiểm tra.

<details>
<summary>💡 Đáp án</summary>

1. `0x00403ABC` = `0000000001 | 0000000011 | 101010111100` → tầng 1 = **1**, tầng 2 = **3**, offset = **0xABC** → vật lý **0x0002FABC**.
2. 4KB / 8B = **512 entry** (9 bit). 48 − 12 = 36 bit VPN / 9 = **4 tầng**. Bảng phẳng: 2³⁶ × 8B = 2³⁹ B = **512GB**.
3. 64 × 4KB = **256KB**; 64 × 2MB = **128MB**.
4. Hit: 0.5 + 80 = 80.5ns. Miss: 0.5 + 4 × 80 + 80 = 400.5ns. EAT = 0.98 × 80.5 + 0.02 × 400.5 = 78.89 + 8.01 = **86.9ns**.
5. 0.999 × 100 + 0.001 × 10 000 000 = 99.9 + 10 000 = **≈ 10 100ns** → chậm khoảng **100 lần**.
6. 0x1A00 < bound → vật lý **0x5A00**; 0x2100 ≥ 0x2000 → **exception** (segmentation fault).
</details>

---

## A13 — Tự viết `malloc` ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a13` · nộp bài: `grading/os/a13_malloc/student/mm.c` — lấy bộ nhớ bằng `mem_sbrk()` (giả lập sbrk để grader đo heap). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §9.5. Hiểu heap là gì, vì sao phân mảnh, vì sao allocator là phần mềm khó. (Phỏng theo [HW4 Memory](https://cs162.org/static/hw/hw-memory/).)

📝 **Đề bài:** thư viện `mm_malloc`, `mm_free`, `mm_realloc` (calloc là mở rộng):

1. Lấy bộ nhớ bằng `mem_sbrk` (bản giả lập `sbrk` trong `grading/os/a13_malloc/harness/memlib.c`, để grader đo chính xác kích thước heap). Ghi lại vì sao glibc thật dùng `mmap` cho khối lớn. Phần `LD_PRELOAD` (bước 5) làm trên bản chuyển sang `sbrk` thật.
2. Mỗi khối có **header** (kích thước, cờ free); duyệt danh sách khối theo **first fit**; **tách** khối lớn khi cấp phát; **gộp** khối free kề nhau khi giải phóng (cần footer hoặc danh sách hai chiều để gộp với khối trước).
3. Đảm bảo **căn lề 16 byte**; `malloc(0)`, `free(NULL)`, `realloc(NULL, n)`, `realloc(p, 0)` đúng ngữ nghĩa.
4. Cài thêm **best fit** và **segregated free list** (các danh sách theo lớp kích thước).
5. Nạp vào chương trình thật bằng `LD_PRELOAD` (đổi tên hàm thành `malloc/free/realloc/calloc`) và chạy `ls`, `python3 -c "print(1)"`.

✅ **Tiêu chí đạt:**

- Bộ test tự viết: cấp phát/giải phóng ngẫu nhiên 1 triệu lần, ghi một mẫu byte vào từng khối và kiểm tra không bị ghi đè; tổng kích thước heap không tăng vô hạn khi số byte đang dùng không đổi.
- Bảng **utilization** (byte đang dùng / kích thước heap đỉnh) và throughput của first fit, best fit, segregated list trên 3 trace (nhiều khối nhỏ; xen kẽ lớn–nhỏ; tăng dần rồi giải phóng một nửa).
- `LD_PRELOAD` chạy được `ls -la /usr/bin` không crash.

🧠 Phân mảnh trong vs phân mảnh ngoài xuất hiện ở đâu trong allocator của bạn? Vì sao allocator đa luồng hiện đại (jemalloc, tcmalloc, mimalloc) có cache **theo thread**?

---

## A14 — Thay trang: tính tay + simulator ✍️🛠 ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a14` · nộp bài: `grading/os/a14_paging/answers.txt` (tính tay) và lệnh simulator vào `grading/os/a14_pagersim/cmd.txt`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §11.2–11.3.

📝 **Đề bài:**

**✍️ Tính tay** với chuỗi `A B C A B D A D B C B`, 3 frame (ban đầu rỗng): số page fault của FIFO, LRU, OPT (MIN). Rồi với chuỗi `1 2 3 4 1 2 5 1 2 3 4 5`: FIFO với 3 và 4 frame (Bélády's anomaly).

**🛠 Simulator:** đầu vào là trace địa chỉ (tự sinh, hoặc ghi bằng `valgrind --tool=lackey --trace-mem=yes` từ một chương trình thật), cài FIFO, Random, LRU, Clock, Nth-chance (N = 2), OPT. Vẽ đường **số fault theo số frame** (1…64) cho từng thuật toán.

✅ **Tiêu chí đạt:** khớp đáp án; biểu đồ cho thấy LRU/Clock gần OPT với trace có locality và **đều tệ như nhau** với trace quét tuần tự vòng (lớn hơn số frame một chút) — liên hệ "sequential flooding" của buffer pool ([Database A5](Database-Exercises.md)).

<details>
<summary>💡 Đáp án tính tay</summary>

- FIFO: A B C (3 fault) · A, B hit · D thay A · A thay B · D hit · B thay C · C thay D · B hit → **7 fault**.
- LRU: A B C (3) · A, B hit · D thay C (LRU) · A, D, B hit · C thay A (lúc đó A ít dùng gần đây nhất) · B hit → **5 fault**.
- OPT: A B C (3) · A, B hit · D thay C (C dùng lại xa nhất) · A, D, B hit · C thay A hoặc D (không dùng nữa) · B hit → **5 fault**.
- Bélády: FIFO 3 frame **9** fault, 4 frame **10** fault.
</details>

---

## A15 — Quan sát virtual memory trên Linux & JVM 🔬 ⭐⭐

🎯 §9–11 trên hệ thống thật.

📝 **Đề bài:**

1. Chương trình C `malloc(1GB)` rồi `sleep` → xem VSZ/RSS (`ps -o vsz,rss`). Ghi vào từng trang 4KB một nửa vùng đó → RSS tăng bao nhiêu? `/proc/<pid>/status`, `/proc/<pid>/smaps_rollup`. Giải thích bằng zero-fill on demand.
2. **COW:** process 1GB đã ghi đủ, `fork`; con ghi vào 10%, 50%, 100% số trang → đo `minor faults` (`/usr/bin/time -v` hoặc `getrusage`) và RSS tổng của máy (`free -m`).
3. **mmap file:** đọc file 2GB bằng `read()` theo buffer 64KB vs `mmap` + duyệt; lần 1 (cache lạnh: `echo 3 > /proc/sys/vm/drop_caches` trong VM lab) và lần 2 (cache nóng). Đếm major/minor fault.
4. **Thrashing có chủ đích** (trong VM/container riêng, `docker run -m 512m --memory-swap 1g`): chương trình duyệt ngẫu nhiên vùng nhớ 400MB → 600MB → 800MB; đo thời gian mỗi vòng duyệt và `vmstat 1` cột `si/so`.
5. **JVM:** `java -Xmx2g -XX:NativeMemoryTracking=summary` một app Spring Boot; so `jcmd <pid> VM.native_memory summary` với RSS và `pmap -x`. Bật `-XX:+AlwaysPreTouch` → RSS lúc khởi động thay đổi thế nào, vì sao một số hệ thống bật cờ này?

✅ **Tiêu chí đạt:** 5 bảng số đo, mỗi bảng kèm 2–3 câu giải thích bằng thuật ngữ §9–11 (VMA, minor/major fault, COW, page cache, working set).

---

## A16 — Queueing & I/O: tính và đo ✍️🔬 ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a16` · nộp bài: `grading/os/a16_queue/answers.txt` (phần ✍️). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §12.

📝 **Đề bài:**

**✍️**

1. HDD 7200 rpm, seek trung bình 5ms, tốc độ truyền 200 MB/s. Thời gian trung bình đọc ngẫu nhiên 4KB? IOPS tối đa? Đọc 1MB liên tục (1 seek)? Đọc 1MB dưới dạng 256 lần 4KB ngẫu nhiên?
2. Đĩa ở câu 1 (lấy Tₛ ≈ 8ms cho dễ), request đến theo Poisson 100/s. Utilization? T_q? Thời gian trong hệ? Số request trung bình trong hệ? Nếu tải tăng lên 120/s?
3. API có 200 request/s, mỗi request giữ connection DB trung bình 30ms. Trung bình bao nhiêu connection bận? Pool nên ít nhất bao nhiêu để utilization pool ≤ 70%?

**🔬**

4. `fio`: đọc/ghi ngẫu nhiên 4KB và tuần tự 1MB trên SSD/NVMe của bạn với `iodepth` 1, 4, 32 → bảng IOPS, MB/s, latency p50/p99. Đối chiếu với Little's law: IOPS ≈ iodepth / latency.
5. Thí nghiệm hàng đợi bằng chính A11: thread pool 1 thread, handler `sleep` ngẫu nhiên phân phối mũ trung bình 10ms, client gửi theo Poisson với λ = 50, 80, 90, 95 request/s → đo thời gian chờ trung bình và so với công thức M/M/1.

✅ **Tiêu chí đạt:** khớp đáp án phần ✍️; phần 5 số đo nằm trong ±25% công thức ở u ≤ 0.9 và cho thấy rõ "đầu gối" của đường cong.

<details>
<summary>💡 Đáp án phần ✍️</summary>

1. Nửa vòng quay = 0.5 × 60/7200 s = 4.17ms; truyền 4KB ≈ 0.02ms → **≈ 9.2ms**, ~**109 IOPS**. 1MB liên tục: 5 + 4.17 + 5 = **≈ 14.2ms**. 256 lần ngẫu nhiên: 256 × 9.2 ≈ **2.35 giây** — chậm hơn ~165 lần.
2. u = 100 × 0.008 = **0.8**; T_q = 8 × 0.8/0.2 = **32ms**; trong hệ = **40ms**; L = 100 × 0.04 = **4**. Ở 120/s: u = 0.96, T_q = 8 × 0.96/0.04 = **192ms** (tăng 6 lần khi tải tăng 20%).
3. L = 200 × 0.03 = **6** connection bận trung bình; pool ≥ 6/0.7 ≈ **9** (thực tế thêm dư cho đỉnh tải).
</details>

---

## A17 — Bài tính file system ✍️ ⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os a17` · nộp bài: `grading/os/a17_fs/answers.txt`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §13.

📝 **Đề bài:**

1. Inode có 10 con trỏ trực tiếp, 1 single indirect, 1 double indirect; block 1KB; con trỏ 4 byte. Kích thước file tối đa?
2. Cùng FS, đọc 1 byte ở offset 300KB (inode chưa trong cache, không có buffer cache): bao nhiêu lần đọc đĩa?
3. Mở `/a/b/c.txt` (mỗi thư mục nằm gọn trong 1 block, không có cache): bao nhiêu lần đọc đĩa để có được inode của `c.txt`?
4. FAT: file 100 block, muốn đọc block thứ 90. Bao nhiêu lần tra bảng FAT? Nếu bảng FAT được cache toàn bộ trong RAM thì sao?
5. `ln a b; rm a` — dữ liệu còn không? `ln -s a c; rm a` — `cat c` ra gì? Một process đang mở `a` khi `rm a` — process đó còn đọc được không, khi nào đĩa được giải phóng?
6. Tạo một file mới 1 block trong thư mục đã có, trên FS kiểu ext2 (không journal): liệt kê các block bị **ghi** (bitmap inode, inode mới, bitmap block, block dữ liệu, block thư mục, inode thư mục). Nếu mất điện sau khi chỉ ghi được block thư mục, hậu quả là gì? Nếu chỉ ghi được bitmap thì sao?

✅ **Tiêu chí đạt:** khớp đáp án; câu 6 viết thành bảng "tập con block đã ghi → trạng thái sau crash → fsck có sửa được không".

<details>
<summary>💡 Đáp án</summary>

1. 256 con trỏ/block. (10 + 256 + 256²) × 1KB = (10 + 256 + 65 536) KB = **65 802 KB ≈ 64.3MB**.
2. Block thứ 300: direct phủ 0–9, single 10–265 → nằm ở double. Inode + block double + block indirect cấp 2 + block dữ liệu = **4**.
3. Inode `/` + dữ liệu `/` + inode `a` + dữ liệu `a` + inode `b` + dữ liệu `b` + inode `c.txt` = **7**.
4. Phải đi theo chuỗi từ đầu: **90** lần tra; nếu FAT trong RAM thì vẫn 90 bước nhưng là truy cập RAM, chỉ 1 lần đọc đĩa cho block dữ liệu.
5. Còn (link count 2 → 1). `cat c` báo **No such file or directory** (symlink treo). Process đang mở vẫn đọc/ghi được; đĩa giải phóng khi link count = 0 **và** fd cuối cùng đóng.
6. Ghi block thư mục mà chưa có inode → mục thư mục trỏ tới inode rác (nguy hiểm, fsck phải xoá mục đó). Chỉ ghi bitmap → inode/block bị đánh dấu dùng nhưng không ai trỏ tới → **rò rỉ** (fsck thu hồi được). Đây là lý do thứ tự ghi cẩn thận hoặc journaling (§14.2).
</details>

---

## A18 — Crash consistency: `fsync`, atomic rename, mini journal ⭐⭐

🎯 §14.2–14.3.

📝 **Đề bài:**

1. Đo chi phí: ghi 10 000 bản ghi 100 byte với (a) không `fsync`, (b) `fsync` sau mỗi bản ghi, (c) `fsync` sau mỗi 100 bản ghi (group commit), (d) `O_DSYNC`. Bảng thời gian trên SSD của bạn (và trên ổ mạng/cloud nếu có).
2. **Atomic update** file cấu hình: viết hàm `save_config(path, data)` đúng chuẩn (`tmp` → `fsync` → `rename` → `fsync` thư mục). Viết bản sai (`open(path, O_TRUNC)` rồi `write`) và chứng minh bản sai có thể để lại file **rỗng**: chạy vòng lặp ghi trong một VM, tắt cứng VM (`virsh destroy` / tắt QEMU) giữa chừng 20 lần, kiểm tra file sau khởi động lại. (Không có VM: dùng `dm-flakey` hoặc chỉ mô phỏng bằng `kill -9` + phân tích, ghi rõ giới hạn.)
3. **Mini journal:** "file system" giả trong một file ảnh đĩa gồm 64 block; thao tác `create(name, data)` sửa 3 block (bitmap, bảng file, data). Cài journal: ghi 3 block vào vùng journal + bản ghi commit → `fsync` → ghi vào vị trí thật → xoá journal. Lúc khởi động: nếu journal có commit thì replay, không có thì bỏ qua. Bơm lỗi: "crash" (thoát `_exit`) ngẫu nhiên giữa bất kỳ hai lần ghi block nào.

✅ **Tiêu chí đạt:** bảng chi phí (1); bản đúng ở (2) không bao giờ để lại file rỗng/hỏng; (3) chạy 1000 lần crash ngẫu nhiên, sau recovery FS luôn nhất quán (bitmap khớp bảng file) và mỗi `create` hoặc có đủ hoặc không có gì.

🧠 So sánh journal ở bước 3 với WAL của Postgres và ARIES ([Database A17–A18](Database-Exercises.md)): giống ở đâu (write-ahead rule, commit record, replay idempotent), khác ở đâu (redo-only vs redo/undo)?

---

## A19 — MapReduce qua RPC, chịu worker chết ⭐⭐⭐

🎯 §15. (Phỏng theo [HW5 MapReduce](https://cs162.org/static/hw/hw-map-reduce/) và RPC Lab.)

📝 **Đề bài:** một **coordinator** và N **worker** giao tiếp bằng RPC (gRPC — Java/Go/Rust; hoặc ONC RPC/C như CS162):

1. Worker gọi `GetTask()` → nhận task Map (một file input) hoặc Reduce (một partition); Map ghi output trung gian ra `mr-<map>-<reduce>` theo `hash(key) mod R`; Reduce đọc đủ các file của partition, sort theo key, gọi hàm reduce, ghi `mr-out-<r>`.
2. Coordinator chỉ giao Reduce khi **mọi** Map đã xong; trả "chờ" khi chưa có việc; trả "xong hết" để worker thoát.
3. **Chịu lỗi:** task không báo xong sau 10s → giao lại cho worker khác. Worker ghi output ra **file tạm rồi rename** (§14.3) để task chạy trùng không tạo ra output hỏng.
4. Hai ứng dụng: word count và inverted index (từ → danh sách file chứa nó).

✅ **Tiêu chí đạt:** script test: kết quả word count trên ~10 file văn bản khớp bản chạy tuần tự; test **crash**: worker có xác suất 30% tự `exit` giữa task → kết quả vẫn đúng; test **chậm**: một worker cố ý chậm 20s → job vẫn xong (task được giao lại) và output không bị trùng/hỏng; test song song: thời gian với 4 worker < thời gian với 1 worker.

🧠 Task Map chạy hai lần (do bị giao lại) có làm sai kết quả không? Vì sao điều đó đòi hỏi hàm map/reduce là **tất định**? Liên hệ end-to-end argument (§15.1).

---

## A20 — Replicated KV store bằng Raft ⭐⭐⭐

🎯 §16.3. (Phỏng theo HW6 Raft; nếu muốn có test sẵn chất lượng cao, làm [MIT 6.5840 Lab 3–4](https://pdos.csail.mit.edu/6.824/) bằng Go.)

📝 **Đề bài:** mở rộng [SystemDesign A13](SystemDesign-Exercises.md) (leader election) thành Raft đầy đủ:

1. `AppendEntries` với kiểm tra `prevLogIndex/prevLogTerm`, xử lý log xung đột (cắt bỏ phần sai), cập nhật `commitIndex` khi **đa số** đã có entry của **term hiện tại**.
2. **Persistence:** `currentTerm`, `votedFor`, `log[]` ghi bền vững (dùng kỹ thuật A18) trước khi trả lời RPC.
3. KV service phía trên: `Put`, `Get`, `Append`; client gửi tới leader (redirect nếu sai), mỗi request có `(clientId, seq)` để **dedup** khi retry.
4. 🚀 Snapshot + `InstallSnapshot` khi log quá dài.

✅ **Tiêu chí đạt (test tự động, 50 seed):** 5 node, mạng giả có rớt 10% message + trễ ngẫu nhiên + phân hoạch; client liên tục ghi; kill/khởi động lại ngẫu nhiên tối đa 2 node. Kết thúc: mọi node còn sống có cùng trạng thái KV; mọi thao tác đã được xác nhận cho client đều có mặt **đúng một lần**; lịch sử Get/Put **linearizable** (dùng [Porcupine](https://github.com/anishathalye/porcupine) hoặc checker tự viết cho trường hợp nhỏ).

---

# Phần P — Project Pintos

Pintos là một OS nhỏ cho x86 chạy trong QEMU/Bochs, dùng chung cho CS162 (Berkeley) và CS140 (Stanford). Bạn được cho sẵn khung: bootloader, thread cơ bản, round-robin scheduler, file system đơn giản, và **bộ test tự chấm** (`make check`). Việc của bạn là cài phần còn thiếu.

**Cách làm mỗi project (giống CS162):**

1. **Design doc trước khi code** (1–3 trang): cấu trúc dữ liệu thêm/sửa (struct, biến toàn cục, kích thước), thuật toán, **đồng bộ hoá** (dữ liệu nào chia sẻ, bảo vệ bằng gì, có race nào), lý do chọn thiết kế. Đây là phần CS162 chấm rất nặng.
2. Code + `make check` + test tự viết (mỗi project ≥ 2 test mới).
3. Report sau khi xong: thiết kế thay đổi gì so với design doc, bug khó nhất, bài học.

**Chuẩn bị:** cài toolchain theo hướng dẫn Pintos Stanford (cần `i386-elf-gcc` hoặc gcc hỗ trợ `-m32`, QEMU), chạy được `pintos -- run alarm-multiple`. Thuộc lòng `pintos --gdb` + `make check` + đọc file `.result` / `.output` trong `build/tests/`.

---

## P0 — Lần theo một page fault ⭐⭐

🎯 §1–2. Đọc code kernel, dùng GDB với kernel, hiểu ngắt và stack người dùng. (Phỏng theo [Project 0 Pregame](https://cs162.org/static/proj/proj-pregame/).)

📝 **Đề bài:** trong thư mục `userprog/` của bản chưa sửa, chạy test `args-none` (hoặc `do-nothing` nếu bản của bạn có):

1. Test bị **page fault**. Từ output, ghi lại: địa chỉ ảo gây lỗi, giá trị `eip`, lỗi khi đọc hay ghi, ở user hay kernel.
2. `objdump -d` chương trình test, tìm lệnh ở `eip` — nó thuộc hàm nào (gợi ý: `_start`), đang cố đọc gì?
3. `pintos --gdb`, đặt breakpoint ở `process_execute`, `start_process`, `load`, `setup_stack`, `intr_exit`. Lần theo con đường từ khi kernel tạo thread cho chương trình tới khi nhảy xuống user mode. Ở `intr_exit`, in `struct intr_frame` — các thanh ghi `esp`, `eip`, `cs`, `eflags` là gì?
4. Giải thích vì sao lỗi: `_start` đọc `argc/argv` ở đỉnh stack người dùng, nhưng `setup_stack` để `esp = PHYS_BASE` và chưa đặt gì lên đó.
5. Sửa tối thiểu: dời `esp` xuống và đặt `argc = 0`, `argv = NULL` + địa chỉ trả về giả, đủ cho test chạy tới syscall đầu tiên. Lúc đó syscall nào được gọi, kernel xử lý ở đâu (`syscall_handler`)?

✅ **Tiêu chí đạt:** file trả lời các câu trên bằng output thật từ GDB; sơ đồ "từ `pintos run` đến lệnh user đầu tiên" (≥ 8 hàm); test `args-none` không còn page fault ở `_start` (có thể chưa pass hẳn vì thiếu syscall `exit`/`write` — làm ở P1).

---

## P1 — User Programs ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os p1` · nộp bài: ghi đường dẫn `pintos/src` vào `grading/os/pintos_path.txt`, chạy `make check` trong `src/userprog` (hoặc `PINTOS_RUN=1`). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §2–3: system call, kiểm tra con trỏ người dùng, process lifecycle, fd table. (Phỏng theo [Project 1 User Programs](https://cs162.org/static/proj/proj-userprog/).)

📝 **Đề bài:**

**1. Argument passing.** `process_execute("echo x y  z")`: tách tham số (`strtok_r`), đặt lên stack người dùng đúng quy ước gọi hàm x86 32-bit: các chuỗi → căn lề → `argv[argc] = NULL` → các con trỏ `argv[i]` (ngược thứ tự) → `argv` → `argc` → địa chỉ trả về giả. Vẽ sơ đồ stack trong design doc (địa chỉ, tên, dữ liệu) cho ví dụ `/bin/ls -l foo bar`. (CS162 còn yêu cầu căn lề 16 byte tại điểm gọi hàm.)

**2. Kiểm tra bộ nhớ người dùng.** Mọi con trỏ từ user (kể cả **chính `esp`** và **từng byte** của tham số, buffer, chuỗi) phải được kiểm tra: không NULL, nằm dưới `PHYS_BASE`, đã được ánh xạ. Chọn một trong hai cách và giải thích: kiểm tra trước bằng `pagedir_get_page`, hoặc để page fault xảy ra và sửa `page_fault()` để trả lỗi về syscall. Lỗi → process bị kết thúc với `exit(-1)`, **không** được làm kernel panic hay rò tài nguyên (lock, bộ nhớ).

**3. Process control syscalls:** `halt`, `exit` (in `name: exit(status)`), `exec` (cha phải **chờ con load xong** mới biết thành công hay thất bại → semaphore), `wait` (chỉ chờ được con trực tiếp, mỗi con một lần; con đã chết trước khi cha wait vẫn phải lấy được status; cha chết trước thì phải dọn dữ liệu của con). Thiết kế một struct chia sẻ giữa cha và con (status, semaphore, reference count, lock) — đây là chỗ hay sai nhất.

**4. File syscalls:** `create`, `remove`, `open`, `filesize`, `read`, `write` (fd 1 → `putbuf`), `seek`, `tell`, `close`. Mỗi process một **fd table** riêng; fd 0/1 dành cho console. File system có sẵn không thread-safe → một **global lock** quanh mọi lời gọi FS (P3 sẽ thay bằng đồng bộ chi tiết). **Chặn ghi vào file thực thi** đang chạy (`file_deny_write`).

**5. (CS162) Lưu/khôi phục trạng thái FPU** khi context switch và khi vào/ra syscall — tuỳ chọn với bản Stanford.

✅ **Tiêu chí đạt:**

- `make check` trong `userprog/`: pass toàn bộ nhóm `args-*`, `sc-*` (vd. `sc-bad-sp`, `sc-bad-arg`, `sc-boundary-*`), `halt`, `exit`, `create-*`, `open-*`, `read-*`, `write-*`, `close-*`, `exec-*`, `wait-*` (`wait-simple`, `wait-twice`, `wait-killed`, `wait-bad-pid`), `multi-recurse`, `multi-child-fd`, `rox-*`, `bad-*`; và `multi-oom` (không rò bộ nhớ khi tạo con lặp đi lặp lại tới khi hết bộ nhớ).
- 2 test tự viết, vd.: một process mở 128 fd rồi đóng xen kẽ; `exec` một file thực thi hỏng; con ghi vào file thực thi của cha.
- Design doc trả lời: nếu một syscall đọc buffer 4096 byte vắt qua ranh giới hai trang, bạn kiểm tra bao nhiêu lần và kiểm tra gì?

---

## P2 — Threads ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os p2` · nộp bài: như P1, thư mục `src/threads`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §5–8: ngắt timer, scheduler, lock, condition variable, priority donation. (Phỏng theo [Project 2 Threads](https://cs162.org/static/proj/proj-threads/).)

📝 **Đề bài:**

**1. Efficient alarm clock.** `timer_sleep(ticks)` hiện tại busy-wait (`thread_yield` trong vòng lặp). Sửa: đặt thread vào **danh sách ngủ sắp theo thời điểm thức**, block thread; `timer_interrupt` (chạy trong ngữ cảnh ngắt — **không được ngủ, không được lấy lock**) đánh thức các thread đến hạn. Phân tích chi phí trong ngắt: vì sao danh sách phải được sắp xếp?

**2. Strict priority scheduler.** 64 mức ưu tiên; luôn chạy thread READY ưu tiên cao nhất; thread mới hoặc được đánh thức có ưu tiên cao hơn thread đang chạy → **preempt ngay** (trong ngắt thì dùng `intr_yield_on_return`). Lock, semaphore, condition variable đánh thức thread **ưu tiên cao nhất** trước.

**3. Priority donation** cho lock: đủ các trường hợp — một donation; nhiều thread cùng donate cho một thread giữ nhiều lock (nhận **max**); **donation lồng nhau** qua chuỗi lock (giới hạn độ sâu, vd. 8); khi nhả một lock chỉ bỏ các donation đến từ lock đó; `thread_set_priority` khi đang được donate (ưu tiên hiệu dụng vs gốc). Vẽ ví dụ trong design doc.

**4. (CS162) User threads** — tuỳ chọn với bản Stanford: syscall `pt_create`, `pt_exit`, `pt_join` cho chương trình người dùng có nhiều thread trong một process; mỗi thread một user stack riêng trong address space; `exit` từ bất kỳ thread nào kết thúc cả process; thêm syscall cho lock/semaphore người dùng. Lưu ý: P1 giả định 1 process = 1 thread, giờ phải sửa chỗ nào?

**5. (Stanford, tuỳ chọn) MLFQS** — 4.4BSD scheduler với `nice`, `recent_cpu`, `load_avg` tính bằng số thực **fixed-point** (kernel không dùng FPU).

✅ **Tiêu chí đạt:**

- `make check` trong `threads/`: `alarm-*` (`alarm-single`, `alarm-multiple`, `alarm-simultaneous`, `alarm-priority`, `alarm-zero`, `alarm-negative`), `priority-*` (`priority-change`, `priority-preempt`, `priority-fifo`, `priority-sema`, `priority-condvar`, `priority-donate-one`, `-multiple`, `-multiple2`, `-nest`, `-chain`, `-sema`, `-lower`). (Tuỳ chọn) `mlfqs-*`.
- Đo: trước khi sửa alarm, `alarm-multiple` tốn bao nhiêu tick CPU ở trạng thái "running" của idle thread so với sau khi sửa (in thống kê `thread_print_stats` cuối test).
- Design doc có phần "race condition giữa `timer_interrupt` và `timer_sleep`, giải bằng cách tắt ngắt trong đoạn nào và vì sao chỉ đoạn đó".

🧠 Vì sao priority donation cho **semaphore** khó hơn cho lock (gợi ý: semaphore không có "chủ sở hữu")? Liên hệ Mars Pathfinder (`OS.md` §8.3).

---

## P3 — File Systems ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os p3` · nộp bài: như P1, thư mục `src/filesys`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §13–14: buffer cache, inode nhiều tầng, thư mục, đồng bộ hoá chi tiết. (Phỏng theo [Project 3 File Systems](https://cs162.org/static/proj/proj-filesys/), xây trên kết quả P1.)

📝 **Đề bài:**

**1. Buffer cache** ≤ 64 sector: mọi đọc/ghi sector đi qua cache; **write-back** (ghi xuống khi bị đuổi và khi tắt máy); chính sách thay thế Clock hoặc LRU; nhiều thread cùng truy cập — hai thread cùng miss một sector không được đọc 2 lần; không giữ global lock khi đang chờ I/O. Thêm syscall thống kê hit/miss để test.

**2. Extensible files.** Thay inode cấp phát liên tục bằng inode **indexed**: con trỏ direct + indirect + doubly indirect, hỗ trợ file tới 8MB (cỡ đĩa Pintos). Ghi qua cuối file → file **lớn ra**, phần trống ở giữa đọc ra **0**; hết chỗ giữa chừng → rollback phần đã cấp. Không còn giới hạn kích thước khi `create`.

**3. Subdirectories.** Đường dẫn tuyệt đối và tương đối, `.` và `..`; mỗi process có **thư mục làm việc** (con kế thừa từ cha khi `exec`); syscall `chdir`, `mkdir`, `readdir`, `isdir`, `inumber`; `open` được thư mục; `remove` thư mục chỉ khi rỗng và không là cwd của process nào (hoặc ghi rõ chính sách bạn chọn).

**4. Đồng bộ hoá.** Bỏ global FS lock của P1: thao tác trên **file khác nhau** chạy song song; nhiều reader đọc cùng file song song; mở rộng file và đọc phần cuối file đồng thời không thấy dữ liệu chưa ghi xong; thao tác thư mục (thêm/xoá mục) nguyên tử.

✅ **Tiêu chí đạt:**

- `make check` trong `filesys/`: các test kế thừa của userprog vẫn pass, cộng với `grow-*`, `dir-*`, `syn-*` và các test `*-persistence` (dữ liệu còn sau khi khởi động lại).
- 2 test tự viết, gợi ý (CS162 cũng yêu cầu dạng này): (a) đọc một file 2 lần với cache nguội rồi nóng → hit rate lần 2 cao hơn rõ; (b) ghi 64KB từng byte một → số lần ghi xuống đĩa ≈ 128 (cache gom ghi), không phải 65 536.
- Design doc: vẽ inode trên đĩa (≤ 512 byte), tính kích thước file tối đa, mô tả thứ tự khoá để tránh deadlock khi đổi tên/xoá trong thư mục lồng nhau.

🚀 Thêm **journal** metadata đơn giản (ý tưởng A18) để `*-persistence` vẫn đúng khi tắt QEMU giữa chừng.

---

## P4 — Virtual Memory (tuỳ chọn, theo Stanford) ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py os p4` · nộp bài: như P1, thư mục `src/vm`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §9–11: page fault handler thật, frame table, eviction, swap, mmap. CS162 không có project này (nội dung VM nằm ở bài giảng và HW4); Stanford CS140 có.

📝 **Đề bài:** supplemental page table (mỗi trang của process biết nội dung nằm ở đâu: file thực thi, swap, zero, mmap); frame table toàn cục + **eviction bằng Clock** dùng accessed/dirty bit; **swap** trên block device riêng; **stack growth** (fault ngay dưới `esp` trong giới hạn hợp lý → cấp trang mới); `mmap`/`munmap` file với ghi lại trang dirty; **lazy loading** file thực thi.

✅ **Tiêu chí đạt:** `make check` trong `vm/`: `pt-grow-*`, `page-linear`, `page-parallel`, `page-merge-*`, `page-shuffle`, `mmap-*`, `swap-*` (tuỳ phiên bản); design doc có phần đồng bộ hoá giữa page fault của process A và eviction trang của process B cùng lúc.

---

# Phần B — Mốc `order-lab`

Ba mốc này đặt sau M21 trong [`Labs-OrderLab.md`](Labs-OrderLab.md), nhưng làm được ngay sau M9 (khi đã có tải k6 và dashboard). Mục tiêu: trả lời được câu "thời gian của một request **thật sự** đi đâu" ở tầng OS.

## M22 — CPU, syscall, lock: `order-service` dưới kính hiển vi ⭐⭐

🎯 §2, §4–5, §8.

📝 **Đề bài:** chạy k6 ổn định 200 req/s vào `POST /orders` và `GET /products/{id}`, rồi:

1. `strace -f -c -p <pid>` 30 giây → top syscall; chia cho số request → **số syscall trung bình mỗi request**. Bao nhiêu `futex`, `epoll_wait`, `read/write`, `sendto/recvfrom`? Thử platform thread vs virtual thread (`spring.threads.virtual.enabled=true`) và so lại.
2. `pidstat -w -t -p <pid> 1` → context switch tự nguyện/bắt buộc mỗi giây theo thread. Thread nào switch nhiều nhất, vì sao?
3. async-profiler chế độ `cpu`, `wall`, `lock` → 3 flame graph. Cố ý dùng `synchronized` quanh đoạn gọi payment-mock (M8) → flame graph `lock` thay đổi thế nào? p99 thay đổi bao nhiêu?
4. Đặt container `cpus: 0.5` → đo `nr_throttled`, `throttled_usec` trong `cpu.stat` của cgroup + p99; rồi bỏ limit, chỉ đặt request/`cpu.weight` (liên hệ `OS.md` §8.6).

✅ **Tiêu chí đạt:** `docs/os/cpu.md` có bảng syscall/request, 3 flame graph (ảnh SVG), bảng throttling vs p99; kết luận ≥ 3 điểm nghẽn ở tầng OS/JVM và một thay đổi cụ thể đã làm p99 giảm (kèm số đo trước/sau).

## M23 — Bộ nhớ: RSS, page cache, OOM ⭐⭐

🎯 §9–11.

📝 **Đề bài:**

1. Bảng phân rã RSS của `order-service` (NMT: heap, metaspace, thread stack, code cache, GC, direct buffer) so với `memory.current` của cgroup; tìm `-Xmx`/`MaxRAMPercentage` để container 768MB chạy 1 giờ dưới tải không bị OOMKilled.
2. Postgres & Kafka: đo hit rate buffer/page cache (`pg_statio_user_tables`, `vmtouch` trên file log segment của Kafka). Giảm RAM container Kafka xuống còn ít hơn kích thước segment đang được đọc → consumer lag và I/O đĩa thay đổi thế nào?
3. Cố ý gây rò bộ nhớ (cache `HashMap` không giới hạn) → quan sát GC log, RSS, cuối cùng là `OutOfMemoryError` (heap) hay OOMKilled (cgroup) — cái nào xảy ra trước và vì sao? Thử lại với `-XX:MaxDirectMemorySize` và một rò `ByteBuffer.allocateDirect`.

✅ **Tiêu chí đạt:** `docs/os/memory.md` có 3 bảng/biểu đồ; giải thích được exit code 137 vs `java.lang.OutOfMemoryError`; cấu hình bộ nhớ cuối cùng cho cả 3 service kèm lý do.

## M24 — I/O & durability: `fsync`, queueing, pool sizing ⭐⭐

🎯 §12, §14.

📝 **Đề bài:**

1. `iostat -x 1` và `biolatency`/`biosnoop` (bcc/bpftrace, nếu có) trong khi tạo đơn: Postgres ghi WAL bao nhiêu `fsync`/giây? So với `synchronous_commit=off` và với `commit_delay` (group commit).
2. Kafka: `acks=all` + `min.insync.replicas=2` trên cluster 3 broker vs 1 broker với `log.flush.interval.messages=1` → throughput và latency producer; viết 1 đoạn so sánh hai cách đạt durability (`OS.md` §14 "Áp dụng").
3. Định cỡ HikariCP bằng **Little's law**: đo thời gian giữ connection trung bình (metric `hikaricp_connections_usage_seconds`) × request/s → số connection bận; thử pool = 0.5×, 1×, 1.5×, 3× con số đó → biểu đồ p99 và `hikaricp_connections_pending`. Giải thích kết quả bằng M/M/c (đường cong "đầu gối") và vì sao pool **quá lớn** cũng làm Postgres chậm đi.

✅ **Tiêu chí đạt:** `docs/os/io.md` có 3 bảng/biểu đồ; cấu hình pool cuối cùng được chọn bằng công thức + số đo, ghi vào ADR `docs/adr/00X-db-pool-size.md`.
