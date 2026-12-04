# Operating Systems & System Programming — theo khung CS162 (UC Berkeley)

> 🏋️ **Bài tập thực hành:** [`OS-Exercises.md`](OS-Exercises.md) — bài tập phỏng theo homework/project của CS162 (shell, HTTP server, malloc, MapReduce, Pintos), bài tính có đáp án, và mốc lab [`order-lab`](Labs-OrderLab.md) nhìn từ góc độ hệ điều hành. Đọc xong chương nào, làm bài của chương đó ngay.

Tài liệu ôn tập **Hệ điều hành** cho Backend/Java engineer, đi theo đúng trình tự bài giảng của **CS162 — Operating Systems and System Programming** (UC Berkeley, giáo trình chính: *Operating Systems: Principles and Practice*, Anderson & Dahlin — viết tắt **A&D**). Nội dung được viết lại bằng tiếng Việt, rút gọn phần chứng minh và bổ sung phần **"liên hệ với Linux/JVM/production"** mà khoá học không đi sâu.

> 💡 **Tài liệu liên quan**:
> - [`DevOps.md`](DevOps.md): mục 1–2 — process, memory, file descriptor trên Linux; namespace, cgroup (container được xây từ các khái niệm ở đây).
> - [`Java.md`](Java.md): mục 7–9 — JVM memory, GC, concurrency (`synchronized`, `ReentrantLock`, virtual thread là các tầng trên của chương 4–6, 8 ở đây); mục 15 — NIO/epoll.
> - [`Database.md`](Database.md): buffer pool (§5) vs page replacement (chương 11), WAL & recovery (§17–18) vs journaling (chương 14), latch (§10) vs lock (chương 5).
> - [`Networking.md`](Networking.md): socket, I/O model, C10K (chương 3, 12 ở đây là phần OS phía dưới).
> - [`SystemDesign.md`](SystemDesign.md): §11 — 2PC, Raft, consistent hashing (chương 15–16 ở đây).

## 📖 Cách đọc tài liệu này

Mỗi chương được viết theo mạch **Bài toán → Cách giải → Áp dụng**:

| Ký hiệu | Ý nghĩa |
| :--- | :--- |
| 🎯 **Bài toán** | Vấn đề thực tế cần giải quyết — vì sao cơ chế này tồn tại |
| ❌ **Cách ngây thơ** | Cách làm "tự nhiên nhất" và lý do nó không đủ |
| 💡 **Ý tưởng giải** | Nguyên lý cốt lõi của giải pháp |
| ⚖️ **Các phương án** | Khi có nhiều cách: bảng ưu/nhược điểm |
| ✅ **Vì sao chọn** | Lý do hệ thống thực tế (Linux, Windows, macOS) chọn phương án đó |
| 🛠 **Áp dụng** | Dùng kiến thức này khi viết/debug service backend thế nào |
| 🧠 **Tự kiểm tra** | Câu hỏi "tại sao" để tự đánh giá (bấm để xem đáp án) |

### 🗺 Chuỗi bài toán: từ một CPU trần đến hệ thống nhiều người dùng, nhiều máy

```
 Nhiều chương trình cùng chạy trên 1 máy, không được phá nhau      → 4 khái niệm: thread, address space, process, dual mode (1)
 Chương trình cần dịch vụ của kernel, kernel phải giữ quyền kiểm soát → system call, interrupt, exception; fork/exec/wait (2)
 Mọi thiết bị khác nhau, chương trình muốn một giao diện chung     → "mọi thứ là file": fd, read/write, pipe, socket (3)
 Muốn làm nhiều việc cùng lúc trong 1 chương trình                  → thread; nhưng chia sẻ dữ liệu sinh ra race condition (4)
   └─ cần đoạn găng (critical section) nguyên tử                    → lock dựng từ phần cứng: tắt ngắt, test&set, CAS, futex (5)
   └─ cần chờ điều kiện, không chỉ loại trừ                         → semaphore, monitor, condition variable (6)
   └─ chờ nhau vòng tròn                                              → deadlock: điều kiện, phòng, tránh, phát hiện (7)
 Nhiều thread hơn số CPU                                              → scheduling: FCFS, RR, MLFQ, CFS/EEVDF, realtime (8)
 Mỗi process tưởng mình có cả bộ nhớ                                 → address translation: segmentation, paging (9)
   └─ dịch địa chỉ mỗi lần truy cập bộ nhớ thì quá chậm             → TLB, cache (10)
   └─ RAM không đủ cho mọi process                                   → demand paging, thay trang, thrashing (11)
 Thiết bị chậm hơn CPU hàng triệu lần                                → I/O: interrupt, DMA, driver; queueing theory (12)
 Dữ liệu phải sống sau khi tắt máy, có tên, có thư mục               → file system: FAT, inode/FFS, NTFS (13)
   └─ đĩa chậm, mất điện giữa chừng                                  → buffer cache, journaling, COW, RAID (14)
 Một máy không đủ / một máy có thể chết                              → end-to-end, 2PC, RPC (15)
 Chia sẻ file & dữ liệu qua mạng                                      → VFS, NFS, AFS, DHT/Chord, Raft (16)
```

### 🗂 Bản đồ CS162 → chương trong tài liệu

Theo lịch CS162 Fall 2026 ([cs162.org](https://cs162.org)):

| Bài giảng CS162 | Đọc A&D | Chương ở đây | Homework / Project tương ứng (xem [`OS-Exercises.md`](OS-Exercises.md)) |
| :--- | :--- | :--- | :--- |
| L1–2 What is an OS?, Four Fundamental Concepts | Ch 1–2 | 1 | HW0 Intro, Project 0 Pregame |
| L3–4 Threads & Processes, Process Management | Ch 3–4 | 2 | HW1 List, Project 1 User Programs |
| L4–6 Files & I/O, Sockets, IPC | Ch 3 | 3 | HW2 Shell, HW3 HTTP Server |
| L6–7 Concurrency, Mutual Exclusion | 5.1–5.3 | 4 | Project 2 Threads |
| L7–8 Lock Implementation, Atomic Instructions, Futex | 5.4–5.6 | 5 | Project 2 Threads |
| L8–9 Semaphores, Monitors, Readers/Writers | 5.4–5.6 | 6 | Project 2 Threads |
| L10–12 Scheduling 1–3 | Ch 6–7 | 8 | Project 2: alarm clock, priority scheduler |
| L13 Realtime, Deadlock | 7.4–7.6 | 7, 8 | — |
| L14–17 Memory 1–4 | Ch 8–10, 12 | 9, 10, 11 | HW4 Memory (malloc) |
| L18–20 I/O, Drivers, Storage, Queueing Theory | Ch 11–13 | 12 | — |
| L20–23 File Systems 1–3 | Ch 13–14 | 13, 14 | Project 3 File Systems |
| L24–25 Reliability, Transactions, End-to-End, 2PC, RPC | Ch 14 | 15 | HW5 MapReduce, RPC Lab |
| L21, 26–27 Raft, NFS, AFS, Chord | — | 16 | HW6 Raft |

## Mục lục

0. [✅ Checklist trọng tâm OS](#-checklist-trọng-tâm-os)

**Phần I — Trừu tượng hoá nền tảng**
1. [OS là gì & bốn khái niệm nền tảng](#1-os-là-gì--bốn-khái-niệm-nền-tảng)
2. [Process, system call, fork/exec/wait](#2-process-system-call-forkexecwait)
3. [File, I/O, pipe, socket & IPC](#3-file-io-pipe-socket--ipc)

**Phần II — Đồng thời & đồng bộ hoá**

4. [Thread & concurrency: race condition, critical section](#4-thread--concurrency-race-condition-critical-section)
5. [Cài đặt lock: tắt ngắt, lệnh nguyên tử, spinlock, futex](#5-cài-đặt-lock-tắt-ngắt-lệnh-nguyên-tử-spinlock-futex)
6. [Semaphore, monitor, condition variable, readers/writers](#6-semaphore-monitor-condition-variable-readerswriters)
7. [Deadlock](#7-deadlock)

**Phần III — Lập lịch CPU**

8. [Scheduling: chính sách cổ điển → Linux EEVDF → realtime](#8-scheduling-chính-sách-cổ-điển--linux-eevdf--realtime)

**Phần IV — Bộ nhớ**

9. [Address translation: base & bound, segmentation, paging](#9-address-translation-base--bound-segmentation-paging)
10. [TLB & caching](#10-tlb--caching)
11. [Demand paging, thay trang & thrashing](#11-demand-paging-thay-trang--thrashing)

**Phần V — I/O & lưu trữ**

12. [I/O, driver, thiết bị lưu trữ & queueing theory](#12-io-driver-thiết-bị-lưu-trữ--queueing-theory)
13. [File system: thiết kế & case study](#13-file-system-thiết-kế--case-study)
14. [Buffer cache, độ tin cậy, journaling & RAID](#14-buffer-cache-độ-tin-cậy-journaling--raid)

**Phần VI — Hệ phân tán**

15. [End-to-end, 2PC, RPC](#15-end-to-end-2pc-rpc)
16. [Lưu trữ phân tán: VFS, NFS, AFS, Chord, Raft](#16-lưu-trữ-phân-tán-vfs-nfs-afs-chord-raft)

17. [Câu hỏi phỏng vấn OS](#17-câu-hỏi-phỏng-vấn-os)
18. [Tài nguyên & lộ trình tự học CS162](#18-tài-nguyên--lộ-trình-tự-học-cs162)

---

## ✅ Checklist trọng tâm OS

| Mức | Chủ đề | Phải giải thích được | Mục |
| :--- | :--- | :--- | :--- |
| ⭐⭐⭐ | Process vs thread | Cái gì riêng (stack, register, TCB), cái gì chung (address space, fd); chi phí context switch | 1, 2, 4 |
| ⭐⭐⭐ | System call | Đường đi từ `read()` trong user code vào kernel và về; vì sao không gọi thẳng hàm kernel | 2 |
| ⭐⭐⭐ | fork/exec/wait | Copy-on-write, zombie, orphan, vì sao tách fork và exec | 2, 11 |
| ⭐⭐⭐ | Race condition & lock | Ví dụ `count++` không nguyên tử; lock dựng từ test&set/CAS; spin vs sleep; futex | 4, 5 |
| ⭐⭐⭐ | Condition variable | Vì sao `while` chứ không `if` (Mesa semantics); producer–consumer | 6 |
| ⭐⭐⭐ | Deadlock | 4 điều kiện Coffman; khoá theo thứ tự; Banker | 7 |
| ⭐⭐⭐ | Virtual memory | Page table nhiều tầng, TLB, page fault, đổi trang LRU/Clock, thrashing | 9–11 |
| ⭐⭐ | Scheduling | FCFS/SJF/RR/MLFQ, starvation, priority inversion & donation, CFS/EEVDF | 8 |
| ⭐⭐ | File descriptor | fd table → open file description → inode; điều gì được chia sẻ sau `fork`/`dup2` | 3 |
| ⭐⭐ | File system | Inode, direct/indirect block, hard link vs symlink, FFS | 13 |
| ⭐⭐ | Crash consistency | Journaling (ext4 `data=ordered`), `fsync`, COW file system | 14 |
| ⭐⭐ | I/O | Polling vs interrupt, DMA, page cache, zero-copy, `epoll` | 3, 12 |
| ⭐⭐ | Queueing | Little's law, vì sao latency nổ khi utilization → 100% | 12 |
| ⭐ | Phân tán | End-to-end argument, 2PC blocking, RPC, NFS stateless, Chord | 15, 16 |

---

# Phần I — Trừu tượng hoá nền tảng

## 1. OS là gì & bốn khái niệm nền tảng

> 🎯 **Bài toán:** Phần cứng chỉ có CPU, RAM, thiết bị. Ta muốn chạy **nhiều chương trình của nhiều người** trên đó: chương trình lỗi không được làm sập máy, không được đọc dữ liệu của người khác, mỗi chương trình viết như thể nó có cả máy riêng, và mọi thiết bị (SSD, NIC, bàn phím) dùng qua một giao diện chung.
>
> ❌ **Cách ngây thơ:** để các chương trình chạy trực tiếp trên phần cứng và "tự giác" không động vào nhau (như MS-DOS, Mac OS cổ điển). Một con trỏ lỗi ghi đè lên bộ nhớ của chương trình khác hoặc của chính OS → cả máy treo.
>
> 💡 **Ý tưởng:** OS đóng ba vai (cách nói của CS162):
>
> | Vai | Ý nghĩa | Ví dụ |
> | :--- | :--- | :--- |
> | **Referee** (trọng tài) | Cấp phát & bảo vệ tài nguyên, cô lập lỗi | Scheduler, quyền truy cập file, page table |
> | **Illusionist** (ảo thuật gia) | Tạo ảo giác tài nguyên vô hạn, riêng tư | Mỗi process thấy CPU riêng, bộ nhớ riêng liên tục |
> | **Glue** (keo dán) | Dịch vụ dùng chung | File system, socket, thư viện chuẩn |

### 1.1. Bốn khái niệm nền tảng (Four Fundamental OS Concepts)

| Khái niệm | Là gì | Phần cứng hỗ trợ |
| :--- | :--- | :--- |
| **Thread** | Ngữ cảnh thực thi: PC (program counter), thanh ghi, stack. Đủ để "tạm dừng rồi chạy tiếp". | Thanh ghi, ngắt timer (để lấy lại CPU) |
| **Address space** | Tập địa chỉ một chương trình nhìn thấy và **ánh xạ** của chúng sang bộ nhớ vật lý | MMU, page table, TLB |
| **Process** | Một môi trường thực thi có bảo vệ = address space + một hay nhiều thread + tài nguyên OS (fd, quyền…) | Kết hợp hai cái trên |
| **Dual-mode operation** | CPU có ít nhất 2 chế độ: **kernel mode** (làm được mọi thứ) và **user mode** (bị cấm lệnh đặc quyền, chỉ truy cập địa chỉ được ánh xạ) | Bit mode trong CPU (x86: ring 0/3; ARM: EL0/EL1), lệnh `syscall`/`sysret` |

```
           User mode                         Kernel mode
 ┌───────────────────────────┐      ┌──────────────────────────────┐
 │ Process A   Process B     │      │  Scheduler   VM manager      │
 │ ┌───────┐   ┌───────┐     │ syscall  File system  Drivers      │
 │ │thread │   │thread │ ────┼──────►  Network stack               │
 │ │thread │   └───────┘     │ ◄────┼─ (trả kết quả / tín hiệu)    │
 │ └───────┘                 │      │                              │
 └───────────────────────────┘      └──────────────┬───────────────┘
                                                    │ lệnh đặc quyền, MMIO, DMA
                                       ┌────────────▼────────────┐
                                       │ CPU · RAM · Disk · NIC   │
                                       └──────────────────────────┘
```

**Ba cách duy nhất để chuyển user → kernel:**

| Loại | Nguồn | Đồng bộ? | Ví dụ |
| :--- | :--- | :--- | :--- |
| **System call** (trap) | Chương trình chủ động yêu cầu | Đồng bộ | `read`, `write`, `mmap`, `futex` |
| **Exception** (fault) | Lệnh vừa chạy gặp lỗi/điều kiện đặc biệt | Đồng bộ | Chia cho 0, **page fault**, lệnh đặc quyền trong user mode |
| **Interrupt** | Thiết bị bên ngoài | Bất đồng bộ | Timer, NIC nhận gói, disk xong I/O |

Vào kernel luôn qua **bảng vector** (interrupt descriptor table) do kernel cài sẵn — user không thể nhảy vào giữa một hàm kernel tuỳ ý. Kernel dùng **stack riêng** (kernel stack) cho mỗi thread để user không làm hỏng được.

### 1.2. Kernel monolithic vs microkernel

| | Monolithic (Linux, FreeBSD) | Microkernel (seL4, QNX, Mach một phần) | Hybrid (Windows NT, XNU/macOS) |
| :--- | :--- | :--- | :--- |
| Driver, FS, network ở đâu | Trong kernel | User-space server, giao tiếp bằng IPC | Phần lớn trong kernel |
| Hiệu năng | Cao (gọi hàm) | Thấp hơn (IPC, context switch) | Cao |
| Cô lập lỗi | Driver lỗi → kernel panic | Driver lỗi chỉ chết server đó | Trung bình |

> 🛠 **Áp dụng:** container (Docker) **không** có kernel riêng — mọi container dùng chung kernel Linux của host, cô lập bằng namespace + cgroup (`DevOps.md` §2). VM có kernel riêng, cô lập bằng hypervisor. Đó là lý do một lỗ hổng kernel nguy hiểm với container hơn với VM.

<details>
<summary>🧠 Tự kiểm tra: Nếu không có ngắt timer, OS còn lấy lại được CPU từ một chương trình chạy vòng lặp vô hạn không?</summary>

Không. Chương trình không gọi syscall và không gây exception thì không bao giờ trả quyền cho kernel. Ngắt timer là cơ chế đảm bảo kernel **luôn** được chạy định kỳ → nền tảng của preemptive scheduling. Hệ thống "cooperative multitasking" cũ (Windows 3.1) dựa vào chương trình tự nhường CPU, nên một chương trình treo làm treo cả máy.
</details>

---

## 2. Process, system call, fork/exec/wait

> 🎯 **Bài toán:** tạo, chạy, dừng, chờ chương trình; chương trình cần dịch vụ của kernel (đọc file, cấp bộ nhớ) mà không được trao quyền kernel.
>
> 💡 **Ý tưởng:** kernel giữ một **PCB** (process control block) cho mỗi process và **TCB** (thread control block) cho mỗi thread; mọi yêu cầu đi qua **system call** — một "cổng" được kiểm soát, kernel **kiểm tra mọi tham số** trước khi dùng.

### 2.1. PCB / TCB chứa gì

| PCB (per process) | TCB (per thread) |
| :--- | :--- |
| PID, parent PID, trạng thái | Thanh ghi đã lưu (PC, SP, general registers) |
| Con trỏ tới page table (address space) | Con trỏ kernel stack, user stack |
| Bảng file descriptor | Trạng thái (RUNNING / READY / BLOCKED), độ ưu tiên |
| Thư mục hiện tại, uid/gid, rlimit | Con trỏ về process chứa nó |
| Danh sách thread, signal handler | |

Trên Linux, process và thread đều là `task_struct`; thread chỉ là task **chia sẻ** `mm` (address space), `files` (fd table)… với task khác (tạo bằng `clone(CLONE_VM | CLONE_FILES | …)`).

### 2.2. Vòng đời một system call (x86-64 Linux)

```
user: n = read(fd, buf, 4096);
  └─ glibc wrapper: đặt số syscall (0 = read) vào rax, tham số vào rdi, rsi, rdx
     └─ lệnh `syscall`: CPU chuyển sang kernel mode, nhảy tới entry đã cài sẵn (MSR LSTAR)
        └─ kernel: lưu thanh ghi user lên kernel stack
           └─ tra bảng sys_call_table[rax] → ksys_read()
              └─ KIỂM TRA tham số: fd có hợp lệ? buf có nằm trong user space và ghi được? (copy_to_user)
                 └─ VFS → file system → page cache (hit: copy luôn; miss: gửi I/O, thread BLOCKED, scheduler chạy thread khác)
        └─ khôi phục thanh ghi, `sysret` về user mode, rax = số byte đọc được hoặc -errno
```

> ❌ Nếu kernel tin con trỏ `buf` của user mà không kiểm tra: user truyền địa chỉ **của kernel** → kernel tự ghi đè chính mình theo ý kẻ tấn công. Đây là cả một lớp lỗ hổng kernel (xem Project 1 của CS162: phải validate mọi con trỏ từ user).

**Chi phí:** một syscall rẻ ~ vài trăm ns (đắt hơn nhiều so với gọi hàm, nhất là sau các bản vá Spectre/Meltdown như KPTI). Vì vậy: đọc/ghi theo **buffer lớn**, gom nhiều thao tác (`writev`, `io_uring`), và một số "syscall" như `clock_gettime` chạy hoàn toàn ở user space qua **vDSO**.

### 2.3. fork / exec / wait / exit

```c
pid_t pid = fork();                  // nhân bản process hiện tại
if (pid == 0) {                      // con
    execvp("ls", argv);              // thay toàn bộ address space bằng chương trình mới
    _exit(127);                      // chỉ tới đây nếu exec thất bại
} else if (pid > 0) {                // cha
    int status;
    waitpid(pid, &status, 0);        // chờ con kết thúc, thu dọn PCB
    if (WIFEXITED(status)) printf("exit=%d\n", WEXITSTATUS(status));
}
```

| Khái niệm | Giải thích |
| :--- | :--- |
| **Copy-on-write fork** | `fork` không sao chép RAM; cha và con trỏ tới cùng trang vật lý, đánh dấu read-only. Ai ghi trước → page fault → kernel mới sao chép trang đó (chương 11). Nhờ vậy `fork` + `exec` ngay sau gần như không tốn sao chép. |
| **Vì sao tách fork và exec?** | Giữa hai lệnh, process con có thể **chỉnh môi trường** của chính nó trước khi chạy chương trình mới: đổi fd (`dup2` để redirect `>`), đóng fd, đổi thư mục, đặt rlimit, `setuid`. Đây là cách shell làm `ls > out.txt` và pipe. (`posix_spawn` là API gộp cho trường hợp đơn giản.) |
| **Zombie** | Con đã `exit` nhưng cha chưa `wait` → PCB còn giữ exit status. Nhiều zombie = rò PID. |
| **Orphan** | Cha chết trước → con được nhận nuôi bởi `init`/`systemd` (PID 1) hoặc "subreaper", process này sẽ `wait` giúp. |
| **exit status** | 0 = thành công. Bị signal giết: shell báo `128 + signo` (vd. 137 = 128 + 9 `SIGKILL` → OOM kill trong container). |

### 2.4. Signal

Signal là "ngắt mềm" kernel gửi tới process: `SIGINT` (Ctrl+C), `SIGTERM` (xin dừng lịch sự), `SIGKILL`/`SIGSTOP` (không bắt được), `SIGSEGV` (truy cập bộ nhớ sai), `SIGCHLD` (con đổi trạng thái), `SIGPIPE` (ghi vào pipe/socket đã đóng đầu đọc). Handler chạy **bất đồng bộ** giữa chừng code của bạn → chỉ được gọi hàm *async-signal-safe* (không `printf`, không `malloc`).

> 🛠 **Áp dụng:**
> - Container: process PID 1 không có handler mặc định cho `SIGTERM` → `docker stop` chờ 10s rồi `SIGKILL`. Dùng exec form `ENTRYPOINT ["java", …]` để JVM là PID 1 và nhận `SIGTERM`, chạy shutdown hook (`DevOps.md` §4.3).
> - Java process dùng `Runtime.exec`/`ProcessBuilder` mà **không đọc stdout** của con → pipe đầy (64KB trên Linux) → con bị chặn ở `write` → treo vĩnh viễn.
> - Thấy `exit code 137` → bị `SIGKILL` (thường là OOM killer hoặc K8s vượt memory limit); `143` → `SIGTERM`.

<details>
<summary>🧠 Tự kiểm tra: Chương trình gọi fork() 3 lần liên tiếp (không if) — có bao nhiêu process? Vì sao printf trước fork đôi khi in ra 2 lần?</summary>

2³ = 8 process. `printf` ghi vào **buffer user-space** của stdio; nếu buffer chưa flush (stdout chuyển hướng ra file/pipe là full-buffered) thì `fork` sao chép cả buffer → cả cha và con đều flush nội dung đó khi thoát. Sửa: `fflush(stdout)` trước `fork`, hoặc dùng `write()` trực tiếp.
</details>

---

## 3. File, I/O, pipe, socket & IPC

> 🎯 **Bài toán:** hàng nghìn loại thiết bị và nguồn dữ liệu (file trên SSD, terminal, kết nối mạng, process khác). Chương trình không muốn viết riêng cho từng loại.
>
> 💡 **Ý tưởng Unix: "mọi thứ là file"** — một giao diện duy nhất `open/read/write/close` trên **luồng byte**, đối tượng được tham chiếu bằng **file descriptor** (số nguyên nhỏ). Đặc tính: đồng nhất, mở trước khi dùng, hướng byte, kernel buffer, đóng tường minh.

### 3.1. Ba tầng: fd table → open file description → inode

```
 Process A                     Kernel (dùng chung toàn hệ thống)
 fd table                      Open file table                      Inode / vnode
 ┌───┬─────────┐               ┌──────────────────────────┐        ┌────────────────┐
 │ 0 │ ───────────────────────►│ tty, offset -, flags RW  │───────►│ /dev/pts/0     │
 │ 1 │ ───────────┐            ├──────────────────────────┤        ├────────────────┤
 │ 3 │ ─────┐     └───────────►│ offset 4096, O_RDONLY    │───┐    │ /var/log/a.log │
 └───┴──────│──┘               ├──────────────────────────┤   ├───►│ (size, block   │
            └─────────────────►│ offset 0,   O_WRONLY     │───┘    │  pointers…)    │
 Process B (sau fork của A)    └──────────────────────────┘        └────────────────┘
   fd 3 ──► CÙNG open file description với A (chia sẻ offset!)
```

| Thao tác | Điều gì được chia sẻ |
| :--- | :--- |
| `fork()` | Con được **bản sao fd table**, các fd trỏ cùng open file description → **chia sẻ offset** |
| `dup2(old, new)` | `new` trỏ cùng description với `old` → nền tảng của redirect `>` và pipe trong shell |
| `open()` cùng file 2 lần | Hai description khác nhau → offset độc lập, cùng inode |
| `exec()` | fd được giữ nguyên, trừ fd có cờ `O_CLOEXEC` |

### 3.2. Hai tầng API: low-level vs high-level

| | Low-level (syscall) | High-level (thư viện) |
| :--- | :--- | :--- |
| C | `open/read/write/close` trên `int fd` | `fopen/fread/fprintf` trên `FILE*` |
| Java | `FileChannel`, `SocketChannel` | `BufferedReader`, `BufferedOutputStream` |
| Buffer | Không có buffer user-space (mỗi lần gọi = 1 syscall) | Có buffer user-space → ít syscall hơn |
| Rủi ro | Phải tự xử lý *short read/write* | Dữ liệu nằm trong buffer chưa ghi khi crash/`fork` |

> ❌ Lỗi kinh điển: coi `read(fd, buf, n)` luôn trả đủ `n` byte. Với pipe/socket/terminal, `read` trả **ít hơn** là bình thường → luôn đọc trong vòng lặp. Tương tự `write` có thể ghi thiếu.

Hai tầng buffer khi ghi: **buffer user-space** (stdio/`BufferedOutputStream`) → `write()` → **page cache của kernel** → (sau này, hoặc khi `fsync`) → đĩa. `flush()` trong Java chỉ đẩy xuống kernel, **không** đảm bảo xuống đĩa; cần `FileChannel.force(true)` (= `fsync`). Xem chương 14.

### 3.3. IPC: pipe, socket, shared memory, signal

| Cơ chế | Mô hình | Phạm vi | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Pipe** (`pipe()`, `|` trong shell) | Luồng byte một chiều, buffer kernel có giới hạn | Process có quan hệ cha–con | Đầy → writer bị chặn; reader đọc EOF khi **mọi** đầu ghi đã đóng (quên đóng đầu ghi thừa → reader chờ mãi) |
| **FIFO** (named pipe) | Như pipe, có tên trong FS | Bất kỳ process trên máy | |
| **Unix domain socket** | Luồng byte/datagram hai chiều | Cùng máy | Nhanh hơn TCP loopback; truyền được fd giữa process (`SCM_RIGHTS`); Docker daemon dùng `/var/run/docker.sock` |
| **TCP/UDP socket** | Hai chiều, qua mạng | Mọi máy | Chương 3 + `Networking.md` |
| **Shared memory** (`mmap` `MAP_SHARED`, `shm_open`) | Vùng nhớ chung | Cùng máy | Nhanh nhất, nhưng tự lo đồng bộ (chương 5–6) |
| **Signal** | Thông báo không mang dữ liệu | Cùng máy | |

### 3.4. Socket nhìn từ OS & mô hình server

Socket là một fd; server làm `socket → bind → listen → accept` (mỗi `accept` trả **fd mới** cho một kết nối), client làm `socket → connect`. Ba mô hình phục vụ nhiều client — đúng là tiến trình của HW3 (HTTP server) trong CS162:

| Mô hình | Cách làm | Ưu | Nhược |
| :--- | :--- | :--- | :--- |
| Process-per-connection | `fork()` sau mỗi `accept` | Cô lập lỗi tốt | Tốn bộ nhớ, tạo process chậm |
| Thread-per-connection | `pthread_create` mỗi kết nối | Đơn giản, chia sẻ dữ liệu dễ | Hàng chục nghìn thread → tốn stack, context switch |
| **Thread pool** | N thread lấy kết nối từ hàng đợi (producer–consumer, chương 6) | Giới hạn tài nguyên, có backpressure | Thread bị chặn I/O vẫn chiếm chỗ |
| Event-driven (`epoll`) | 1 thread theo dõi nhiều fd sẵn sàng | Hàng trăm nghìn kết nối | Code callback phức tạp; một handler chậm chặn tất cả |

> 🛠 **Áp dụng:** Tomcat (thread pool + NIO acceptor), Netty (event loop + `epoll`), Java virtual thread (thread-per-request rẻ: runtime tự "park" virtual thread khi chặn I/O và chạy thread khác trên cùng carrier thread). `Too many open files` = hết fd → `ulimit -n`, và tìm chỗ quên đóng (`ls /proc/<pid>/fd | wc -l`).

<details>
<summary>🧠 Tự kiểm tra: Shell chạy `ls | wc -l`. Liệt kê các syscall theo thứ tự và chỉ ra fd nào phải đóng ở đâu.</summary>

Shell: `pipe(p)` → `fork()` con 1: `dup2(p[1], 1)`, `close(p[0])`, `close(p[1])`, `exec("ls")` → `fork()` con 2: `dup2(p[0], 0)`, `close(p[0])`, `close(p[1])`, `exec("wc")` → shell `close(p[0])`, `close(p[1])`, `waitpid` cả hai. Nếu shell hoặc con 2 quên đóng `p[1]` thì `wc` không bao giờ thấy EOF và treo.
</details>

---

# Phần II — Đồng thời & đồng bộ hoá

## 4. Thread & concurrency: race condition, critical section

> 🎯 **Bài toán:** một chương trình muốn làm nhiều việc cùng lúc (phục vụ nhiều request, tính toán trên nhiều core, không treo UI khi chờ I/O). Process thì nặng và khó chia sẻ dữ liệu.
>
> 💡 **Ý tưởng:** nhiều **thread** trong cùng một process: chung address space, chung heap, chung fd; mỗi thread có **stack + thanh ghi riêng**. Rẻ để tạo, chia sẻ dữ liệu tự nhiên — và chính sự chia sẻ đó sinh ra vấn đề.

### 4.1. Concurrency vs parallelism, kernel thread vs user thread

- **Concurrency**: nhiều việc **đan xen** (có thể trên 1 core). **Parallelism**: nhiều việc chạy **đồng thời thật** trên nhiều core.
- Mô hình ánh xạ thread:

| Mô hình | Ý nghĩa | Ví dụ |
| :--- | :--- | :--- |
| 1:1 | Mỗi user thread = 1 kernel thread | pthread trên Linux, Java platform thread |
| N:1 | Nhiều user thread trên 1 kernel thread (chuyển đổi ở thư viện) | Green thread Java đời đầu; một thread chặn syscall → tất cả chặn |
| M:N | M user thread trên N kernel thread | Goroutine, **Java virtual thread** (carrier thread), Erlang process |

### 4.2. Context switch

Lưu thanh ghi thread cũ vào TCB → chọn thread mới (scheduler) → khôi phục thanh ghi → (nếu khác process) đổi page table (thanh ghi `CR3` trên x86) và có thể phải xoá TLB. Chi phí trực tiếp vài µs, **chi phí gián tiếp lớn hơn**: cache và TLB "nguội" sau khi đổi.

Trạng thái thread: `NEW → READY ⇄ RUNNING → BLOCKED (chờ I/O, lock) → READY …→ TERMINATED`.

### 4.3. Race condition

```c
// 2 thread cùng chạy, mỗi thread 1 triệu lần:
count++;          // trông như 1 lệnh, thực tế là 3: load count → add 1 → store count
```

```
 Thread A                Thread B              count
 load  r1 ← count (5)                            5
                         load  r2 ← count (5)    5
 add   r1 = 6                                    5
                         add   r2 = 6            5
 store count ← r1                                6
                         store count ← r2        6   ← mất một lần tăng
```

**Định nghĩa** (dùng đúng từ khi phỏng vấn):

- **Race condition**: kết quả phụ thuộc vào thứ tự đan xen của các thread.
- **Critical section**: đoạn code truy cập tài nguyên chung, chỉ một thread được ở trong đó tại một thời điểm.
- **Mutual exclusion**: đảm bảo điều trên.
- **Atomic operation**: thao tác không thể bị cắt ngang giữa chừng (nhìn từ thread khác: hoặc chưa xảy ra, hoặc đã xong).

Yêu cầu của một lời giải critical section: **mutual exclusion**, **progress** (nếu không ai ở trong, ai muốn vào phải vào được), **bounded waiting** (không ai chờ mãi).

### 4.4. Bài toán "Too Much Milk" — vì sao chỉ dùng load/store thì rất khó

Hai người ở chung, ai thấy hết sữa thì đi mua; không được mua trùng. Chỉ dùng biến chung (ghi chú dán tủ lạnh). Lời giải đúng duy nhất với 2 ghi chú là **bất đối xứng** (một người "chờ" trong vòng lặp), không mở rộng được cho N người, và dựa vào thứ tự bộ nhớ tuần tự — điều CPU hiện đại **không đảm bảo** (store buffer, reordering). Kết luận của CS162: cần **phần cứng hỗ trợ** lệnh nguyên tử → chương 5.

### 4.5. Memory model — vì sao code "đúng trên giấy" vẫn sai

CPU và compiler được phép **đổi thứ tự** load/store miễn kết quả đơn luồng không đổi. Với đa luồng, thread khác có thể thấy ghi theo thứ tự khác. Ngôn ngữ cung cấp **memory model** và **memory barrier**: Java `volatile`, `synchronized`, `java.util.concurrent.atomic`, `VarHandle` thiết lập quan hệ **happens-before** (`Java.md` §9). Lock/unlock luôn kèm barrier phù hợp — một lý do nữa để dùng lock chuẩn thay vì tự chế cờ.

<details>
<summary>🧠 Tự kiểm tra: `count++` với 2 thread × 1 triệu lần — giá trị nhỏ nhất có thể là bao nhiêu?</summary>

Đáp án nổi tiếng là **2** (không phải 1 triệu): A load 0, B chạy 999 999 lần → count = 999 999, A store 1; B load 1, A chạy hết 999 999 lần còn lại, B store 2. Bài này cho thấy race condition có thể cho kết quả tệ đến mức không trực giác.
</details>

---

## 5. Cài đặt lock: tắt ngắt, lệnh nguyên tử, spinlock, futex

> 🎯 **Bài toán:** xây `acquire()` / `release()` sao cho đúng (mutual exclusion), nhanh khi không tranh chấp, và **không đốt CPU** khi phải chờ lâu.

### 5.1. Các cách cài đặt

| Cách | Ý tưởng | Vấn đề |
| :--- | :--- | :--- |
| **Tắt ngắt** (`cli`/`sti`) | Không có ngắt timer → không bị preempt trên CPU này | Chỉ kernel làm được; **vô dụng trên đa CPU**; tắt lâu → mất ngắt I/O. Dùng cho đoạn rất ngắn trong kernel, như trong Pintos |
| **Lock dựa trên tắt ngắt + hàng đợi** | Tắt ngắt chỉ để bảo vệ **biến trạng thái của lock**, thread chờ thì ngủ trong hàng đợi | Vẫn chỉ cho uniprocessor kernel |
| **Spinlock** bằng `test&set` / `xchg` | `while (test_and_set(&locked)) ;` | Đúng trên đa CPU nhưng **busy-wait**; tốn băng thông cache coherence (mỗi lần test&set là một lần ghi) |
| **Test-and-test-and-set** | Chỉ đọc (`while (locked);`) cho tới khi thấy rảnh rồi mới test&set | Giảm lưu lượng cache khi chờ |
| **CAS** (`compare_and_swap`, x86 `lock cmpxchg`) | Đổi giá trị chỉ khi nó vẫn bằng giá trị mong đợi | Nền tảng của lock-free (`AtomicInteger.compareAndSet`), coi chừng **ABA** |
| **Lock có "guard"** | Spinlock ngắn (guard) bảo vệ trạng thái lock + hàng đợi thread ngủ | Chỉ spin trong vài lệnh, phần chờ thật thì ngủ |
| **Futex** (Linux) | Đường nhanh hoàn toàn ở user space bằng CAS; chỉ khi tranh chấp mới gọi `futex(FUTEX_WAIT)` để ngủ, `FUTEX_WAKE` để đánh thức | Gần như tối ưu: không tranh chấp = **0 syscall** |

```c
// Mutex dựa trên futex (đơn giản hoá, theo ý tưởng của Ulrich Drepper "Futexes are Tricky")
// state: 0 = rảnh, 1 = bị giữ, 2 = bị giữ và có người chờ
void lock(atomic_int *s) {
    int c = 0;
    if (atomic_compare_exchange_strong(s, &c, 1)) return;       // đường nhanh: không syscall
    if (c != 2) c = atomic_exchange(s, 2);
    while (c != 0) {
        futex_wait(s, 2);                                        // ngủ nếu *s vẫn == 2
        c = atomic_exchange(s, 2);
    }
}
void unlock(atomic_int *s) {
    if (atomic_fetch_sub(s, 1) != 1) {                           // có người chờ
        atomic_store(s, 0);
        futex_wake(s, 1);
    }
}
```

### 5.2. Spin hay ngủ?

| | Spin | Ngủ (block) |
| :--- | :--- | :--- |
| Hợp khi | Thời gian giữ lock **rất ngắn** (< chi phí 2 lần context switch), đa CPU, không thể ngủ (trong interrupt handler) | Thời gian chờ dài/không biết trước |
| Hại khi | Trên 1 CPU (người giữ lock không chạy được!), giữ lock lâu | Đoạn găng cực ngắn — chi phí ngủ/thức lớn hơn chính việc chờ |

Thực tế dùng **adaptive**: spin một chút rồi mới ngủ (pthread mutex adaptive, HotSpot `synchronized`, Linux `mutex` optimistic spinning).

> 🛠 **Áp dụng:**
> - `synchronized` và `ReentrantLock` của Java cuối cùng đều xuống `futex` trên Linux khi tranh chấp (`LockSupport.park` → `pthread_cond_wait` → `futex`). Profile thấy nhiều thời gian trong `futex` / `__lll_lock_wait` → lock contention, không phải "CPU chậm".
> - `strace -f -c -e futex java …` đếm số lần futex; `perf lock` / async-profiler chế độ `lock` tìm lock nóng.
> - Virtual thread **bị "pin"** vào carrier thread khi chặn trong `synchronized` (trước JDK 24) → dùng `ReentrantLock` cho đoạn chặn I/O lâu.

<details>
<summary>🧠 Tự kiểm tra: Vì sao spinlock trên máy 1 CPU với kernel preemptive không chỉ chậm mà còn có thể treo?</summary>

Thread A giữ spinlock bị preempt; thread B được chạy và spin chờ lock. Trên 1 CPU, A chỉ chạy lại khi B hết time slice → lãng phí cả slice. Nếu B có độ ưu tiên cao hơn A và scheduler là strict priority, A **không bao giờ** được chạy lại → treo (đây cũng là dạng priority inversion, chương 8). Vì vậy kernel tắt preemption khi giữ spinlock.
</details>

---

## 6. Semaphore, monitor, condition variable, readers/writers

> 🎯 **Bài toán:** lock chỉ cho **loại trừ**. Ta còn cần **chờ một điều kiện**: "chờ đến khi hàng đợi có phần tử", "chờ đến khi không còn ai đang ghi". Chờ bằng vòng lặp kiểm tra (busy-wait) thì lãng phí; ngủ mà không ai đánh thức thì treo.

### 6.1. Semaphore (Dijkstra)

Số nguyên không âm với 2 thao tác nguyên tử: `P()`/`down()`/`wait()` — chờ đến khi > 0 rồi giảm 1; `V()`/`up()`/`signal()` — tăng 1 và đánh thức một người chờ.

- **Binary semaphore** (khởi tạo 1) = mutex.
- **Counting semaphore** (khởi tạo N) = giới hạn N người dùng đồng thời (connection pool, `java.util.concurrent.Semaphore` làm bulkhead).

Producer–consumer với buffer N phần tử bằng 3 semaphore:

```
emptySlots = N, fullSlots = 0, mutex = 1
Producer:  P(emptySlots); P(mutex); enqueue(x); V(mutex); V(fullSlots);
Consumer:  P(fullSlots);  P(mutex); x = dequeue(); V(mutex); V(emptySlots);
```

> ❌ Đảo thứ tự `P(mutex)` trước `P(emptySlots)` ở producer → buffer đầy, producer giữ mutex rồi ngủ chờ chỗ trống, consumer không vào được mutex để lấy bớt → **deadlock**. Semaphore mạnh nhưng dễ sai vì một công cụ làm hai việc (loại trừ và đếm điều kiện).

### 6.2. Monitor & condition variable

**Monitor** = một lock + một hay nhiều **condition variable** (CV). CV là hàng đợi thread đang chờ một điều kiện, luôn dùng **khi đang giữ lock**:

- `wait(lock)`: **nguyên tử** thả lock + ngủ; khi thức dậy, lấy lại lock rồi mới trả về.
- `signal()`: đánh thức một thread chờ. `broadcast()`: đánh thức tất cả.

```java
// Bounded buffer bằng monitor (Java)
final Lock lock = new ReentrantLock();
final Condition notFull = lock.newCondition(), notEmpty = lock.newCondition();

void put(T x) throws InterruptedException {
    lock.lock();
    try {
        while (count == items.length) notFull.await();     // WHILE, không phải IF
        enqueue(x);
        notEmpty.signal();
    } finally { lock.unlock(); }
}
```

**Mesa vs Hoare semantics:**

| | Hoare | Mesa (Java, pthread, Pintos, gần như mọi hệ thống thực) |
| :--- | :--- | :--- |
| Khi `signal` | Người được đánh thức chạy **ngay**, điều kiện chắc chắn còn đúng | Người được đánh thức chỉ vào hàng chờ READY; khi tới lượt chạy, thread khác có thể đã làm điều kiện sai lại |
| Hệ quả | Dùng `if` được | **Bắt buộc `while`** kiểm tra lại. Thêm nữa, thread có thể thức dậy mà không ai signal (*spurious wakeup*) |

### 6.3. Readers / Writers

Nhiều reader đọc cùng lúc được; writer cần độc quyền. Cài đặt bằng 1 lock + 2 CV (`okToRead`, `okToWrite`) + 4 biến đếm (`activeReaders`, `waitingReaders`, `activeWriters`, `waitingWriters`). Chính sách:

- **Ưu tiên reader**: writer có thể chết đói nếu reader liên tục tới.
- **Ưu tiên writer** (lời giải chuẩn trong CS162): reader mới phải chờ nếu có writer đang chờ → reader có thể chờ lâu.
- Thực tế: `ReentrantReadWriteLock(fair=true)`, `StampedLock` (optimistic read), `RwLock` trong kernel/Rust.

### 6.4. Chọn công cụ nào

| Tình huống | Công cụ |
| :--- | :--- |
| Bảo vệ biến chung, đoạn ngắn | Mutex / `synchronized` |
| Chờ một điều kiện về trạng thái chung | Monitor: lock + CV + `while` |
| Giới hạn N truy cập đồng thời | Counting semaphore |
| Đọc nhiều hơn ghi rất nhiều | Readers/writers lock, hoặc copy-on-write / snapshot bất biến |
| Một biến đếm / cờ | Atomic (CAS) |
| Chuyển dữ liệu giữa các thread | Dùng **cấu trúc có sẵn** (`BlockingQueue`, channel) thay vì tự viết |

<details>
<summary>🧠 Tự kiểm tra: Vì sao `wait()` phải thả lock và ngủ một cách nguyên tử? Điều gì xảy ra nếu thả lock xong rồi mới ngủ (2 bước rời)?</summary>

**Lost wakeup**: giữa lúc thả lock và lúc ngủ, một thread khác lấy lock, làm điều kiện thành đúng và `signal()` — nhưng chưa có ai trong hàng chờ nên tín hiệu mất. Thread đầu sau đó đi ngủ và có thể không bao giờ được đánh thức.
</details>

---

## 7. Deadlock

> 🎯 **Bài toán:** các thread chờ nhau vòng tròn, không ai tiến được. Khác **starvation** (một thread chờ mãi nhưng hệ thống vẫn chạy) và **livelock** (các thread vẫn chạy nhưng liên tục nhường nhau, không ai xong).

### 7.1. Bốn điều kiện cần (Coffman) — phải có **đủ cả 4**

| Điều kiện | Ý nghĩa | Phá bằng cách |
| :--- | :--- | :--- |
| **Mutual exclusion** | Tài nguyên chỉ một người dùng | Tài nguyên chia sẻ được / lock-free (hiếm khi làm được) |
| **Hold and wait** | Giữ một cái, chờ cái khác | Xin tất cả **một lần** (all-or-nothing), hoặc thả hết rồi xin lại |
| **No preemption** | Không thể giật tài nguyên đang bị giữ | `tryLock(timeout)` rồi thả và thử lại; abort transaction (DB làm thế) |
| **Circular wait** | Chuỗi chờ khép vòng | **Thứ tự toàn cục**: luôn khoá theo thứ tự tăng dần của id/địa chỉ — cách thực tế nhất |

### 7.2. Bốn chiến lược

| Chiến lược | Cách | Ai dùng |
| :--- | :--- | :--- |
| **Ignore** (đà điểu) | Cho rằng hiếm, khởi động lại khi gặp | Phần lớn ứng dụng, chính kernel cho tài nguyên user |
| **Prevention** | Thiết kế để một trong 4 điều kiện không bao giờ xảy ra | Lock ordering (Linux `lockdep` kiểm tra thứ tự lúc chạy) |
| **Avoidance** | Trước khi cấp, kiểm tra trạng thái sau khi cấp còn **an toàn** không (Banker's algorithm) | Ít dùng thực tế: cần biết trước nhu cầu tối đa |
| **Detection & recovery** | Dựng **wait-for graph**, tìm chu trình, giết/rollback một nạn nhân | Database (`deadlock detected`, InnoDB chọn transaction nhỏ hơn để rollback) |

### 7.3. Banker's algorithm (ý tưởng)

Mỗi thread khai báo **Max** cần; hệ thống biết **Allocation** hiện tại và **Available**. Need = Max − Allocation. Trạng thái **safe** nếu tồn tại một thứ tự các thread sao cho mỗi thread lần lượt có `Need ≤ Available` (lấy đủ, chạy xong, trả hết vào `Available`). Chỉ cấp tài nguyên nếu trạng thái sau khi cấp vẫn safe. Bài tính có đáp án ở [`OS-Exercises.md`](OS-Exercises.md).

### 7.4. Dining philosophers

5 triết gia, 5 chiếc đũa; ai cũng cầm đũa trái rồi chờ đũa phải → deadlock. Lời giải: một người cầm đũa **phải trước** (phá circular wait = lock ordering), hoặc chỉ cho tối đa 4 người ngồi (semaphore = 4), hoặc cầm cả hai một lần dưới một monitor.

> 🛠 **Áp dụng:**
> - Java: `jstack <pid>` hoặc thread dump tự báo `Found one Java-level deadlock`. Nguyên nhân hay gặp: hai đơn hàng khoá sản phẩm theo thứ tự ngược nhau (xem [Database M3](Database-Exercises.md) — khoá theo `product_id` tăng dần).
> - DB: deadlock là **bình thường** dưới tải; ứng dụng phải bắt lỗi (`40P01` Postgres, `1213` MySQL) và **retry** transaction.
> - Distributed: thread pool A chờ kết quả từ pool B, B chờ A, cả hai đã đầy → "thread pool deadlock". Phá bằng pool riêng cho từng tầng và timeout.

---

# Phần III — Lập lịch CPU

## 8. Scheduling: chính sách cổ điển → Linux EEVDF → realtime

> 🎯 **Bài toán:** có nhiều thread READY hơn số CPU. Chọn ai chạy, chạy bao lâu? Các mục tiêu **mâu thuẫn nhau**.

### 8.1. Mục tiêu & thước đo

| Thước đo | Định nghĩa | Ai quan tâm |
| :--- | :--- | :--- |
| **Response time / latency** | Thời gian từ lúc yêu cầu tới lúc có phản hồi đầu tiên | Ứng dụng tương tác, API |
| **Turnaround / completion time** | Từ lúc đến tới lúc xong | Batch job |
| **Throughput** | Số việc xong / đơn vị thời gian | Server, batch |
| **Fairness** | Chia CPU công bằng, không ai chết đói | Hệ đa người dùng |
| **Waiting time** | Tổng thời gian nằm trong hàng READY | Dùng để so sánh thuật toán |
| **Deadline** | Có xong kịp hạn không | Realtime |

Workload thực tế gồm các **CPU burst** xen kẽ **I/O burst**; phần lớn burst rất ngắn (thread I/O-bound) và một số ít rất dài (CPU-bound).

### 8.2. Các chính sách cổ điển

| Chính sách | Cách | Ưu | Nhược |
| :--- | :--- | :--- | :--- |
| **FCFS / FIFO** | Theo thứ tự đến, chạy tới khi xong/chặn | Đơn giản, ít context switch | **Convoy effect**: job ngắn kẹt sau job dài |
| **SJF / SRTF** | Job ngắn nhất trước (SRTF: preemptive, còn lại ngắn nhất trước) | **Tối ưu** average completion time | Phải biết trước độ dài (chỉ ước lượng được bằng lịch sử — trung bình mũ); job dài có thể chết đói |
| **Round Robin** | Mỗi thread chạy tối đa 1 quantum q rồi về cuối hàng | Công bằng, response time tốt, không chết đói | q nhỏ → overhead context switch; q lớn → thành FCFS; tệ khi mọi job dài bằng nhau |
| **Strict priority** | Luôn chạy thread ưu tiên cao nhất | Rõ ràng | **Starvation** thread ưu tiên thấp; **priority inversion** |
| **Lottery / Stride** | Mỗi thread có số vé ∝ phần CPU; bốc thăm (lottery) hoặc tất định (stride) | Chia tỉ lệ dễ, không chết đói | Ngắn hạn không chính xác (lottery) |
| **MLFQ** (multi-level feedback queue) | Nhiều hàng ưu tiên, quantum tăng dần; dùng hết quantum → bị **hạ**; nhường CPU sớm (I/O) → giữ mức cao; định kỳ **boost** tất cả lên cao | Xấp xỉ SRTF mà không cần biết trước; ưu tiên tương tác | Có thể bị "lừa" (gọi I/O giả trước khi hết quantum) → tính tổng thời gian dùng thay vì từng lần |

**Ví dụ (làm tay ở OS-Exercises):** P1 = 24, P2 = 3, P3 = 3, đến cùng lúc theo thứ tự P1, P2, P3. FCFS: waiting trung bình (0 + 24 + 27)/3 = 17. SJF: (0 + 3 + 6)/3 = 3. RR q=4: P1 chạy 0–4, P2 4–7, P3 7–10, P1 10–30 → waiting (6 + 4 + 7)/3 ≈ 5.67.

### 8.3. Priority inversion & priority donation

```
 H (cao) ─── cần lock L ──────────── chờ ──────────────────────► chạy
 M (giữa) ────────────── chạy liên tục, chiếm CPU ───────
 L (thấp) ─ giữ lock L ─ bị M preempt, không chạy được để nhả L
```

H bị chặn **gián tiếp** bởi M — một thread không liên quan. Sự cố nổi tiếng: **Mars Pathfinder (1997)** liên tục reset vì watchdog. Lời giải **priority donation / inheritance**: khi H chờ lock của L, L tạm "mượn" ưu tiên của H cho tới khi nhả lock; donation phải **lan truyền** qua chuỗi lock (H chờ L1 do M giữ, M chờ L2 do L giữ → L được ưu tiên của H) và khi một thread giữ nhiều lock thì nhận ưu tiên **lớn nhất** trong các donation. Đây chính là phần khó nhất của Project 2 (Threads) trong CS162/Pintos.

### 8.4. Linux: O(1) → CFS → EEVDF

| Thế hệ | Ý tưởng |
| :--- | :--- |
| O(1) scheduler (2.6 đầu) | Mảng hàng đợi theo priority + heuristic "interactive" phức tạp |
| **CFS** (2.6.23–6.5) | Mỗi thread có **vruntime** = thời gian chạy đã quy đổi theo trọng số (`nice` −20..19, mỗi bậc ≈ 1.25× trọng số); luôn chạy thread có vruntime **nhỏ nhất** (cây đỏ-đen). Xấp xỉ "ideal fair share" |
| **EEVDF** (từ 6.6, 2023) | Earliest Eligible Virtual Deadline First: mỗi thread có *lag* (được nợ bao nhiêu CPU) và *virtual deadline*; chọn thread **eligible** có deadline sớm nhất. Công bằng như CFS nhưng kiểm soát latency tốt hơn, bớt heuristic |
| Lớp realtime `SCHED_FIFO`, `SCHED_RR`, `SCHED_DEADLINE` | Luôn chạy trước lớp thường; `SCHED_DEADLINE` dùng EDF + bandwidth reservation |

### 8.5. Realtime scheduling

- **Hard realtime** (lỡ deadline = thất bại: phanh ABS) vs **soft realtime** (lỡ thì chất lượng giảm: video).
- **EDF** (Earliest Deadline First): tối ưu trên 1 CPU — lập lịch được nếu tổng utilization Σ(Cᵢ/Tᵢ) ≤ 1.
- **RMS** (Rate Monotonic): ưu tiên cố định theo chu kỳ ngắn hơn; đảm bảo khi Σ(Cᵢ/Tᵢ) ≤ n(2^(1/n) − 1) (→ ~69% khi n lớn).

### 8.6. Đa CPU

Hàng đợi **per-CPU** (tránh tranh chấp một hàng chung) + **load balancing / work stealing** định kỳ; **affinity** (giữ thread trên CPU cũ để cache còn nóng); **gang scheduling** cho các thread hợp tác chặt; NUMA-aware.

> 🛠 **Áp dụng:**
> - Container có CPU **limit** dùng CFS bandwidth control (`cpu.max`): hết quota trong chu kỳ 100ms → **bị throttle** dù máy còn rảnh → p99 tăng vọt (lab ở [DevOps A11](DevOps-Exercises.md)). JVM có nhiều thread GC/JIT càng dễ tiêu hết quota sớm.
> - `ForkJoinPool` (parallel stream, virtual thread scheduler) là **work stealing** ở user space.
> - Load average cao + CPU thấp → thread chờ I/O (trạng thái `D`), không phải thiếu CPU (`DevOps.md` §1.5).
> - Thread pool với hàng đợi FIFO + request dài lẫn ngắn → convoy effect; tách pool cho loại request chậm (bulkhead).

<details>
<summary>🧠 Tự kiểm tra: Vì sao SRTF tối ưu average completion time mà gần như không OS nào dùng trực tiếp?</summary>

Không biết trước độ dài CPU burst tiếp theo. OS chỉ **ước lượng** (trung bình mũ của các burst trước, hoặc gián tiếp như MLFQ hạ cấp thread dùng hết quantum). Ngoài ra SRTF có thể làm job dài chết đói và không quan tâm fairness giữa người dùng.
</details>

---

# Phần IV — Bộ nhớ

## 9. Address translation: base & bound, segmentation, paging

> 🎯 **Bài toán:** nhiều process cùng nằm trong RAM. Mỗi process phải (1) **không thấy/không phá** bộ nhớ của process khác và của kernel, (2) tưởng mình có một dải địa chỉ **liên tục, bắt đầu từ 0, rất lớn**, (3) chia sẻ được khi muốn (thư viện chung, shared memory), (4) dùng RAM hiệu quả.
>
> ❌ **Cách ngây thơ:** nạp chương trình vào một chỗ trống và sửa (relocate) mọi địa chỉ lúc nạp. Không có bảo vệ, không di chuyển được, phân mảnh nặng.
>
> 💡 **Ý tưởng:** CPU phát ra **địa chỉ ảo** (virtual address); phần cứng **MMU** dịch sang **địa chỉ vật lý** theo bảng do kernel quản lý, **mỗi lần truy cập bộ nhớ**. Process không thể tự sửa bảng (chỉ kernel mode).

### 9.1. Base & bound

Hai thanh ghi: `physical = base + virtual`, nếu `virtual ≥ bound` → exception. Đơn giản, bảo vệ được — nhưng cả process phải liên tục trong RAM, không chia sẻ một phần, khó tăng kích thước heap/stack, **phân mảnh ngoài** (external fragmentation).

### 9.2. Segmentation

Chia address space thành vài **segment** (code, data, heap, stack), mỗi segment có base/bound/quyền riêng; địa chỉ ảo = (segment #, offset). Chia sẻ được segment code, đặt quyền read-only/execute; nhưng vẫn **phân mảnh ngoài** vì segment có kích thước tuỳ ý. x86-64 gần như bỏ segmentation (chỉ còn `fs`/`gs` cho thread-local storage).

### 9.3. Paging

Chia bộ nhớ ảo và vật lý thành **trang** kích thước cố định (thường 4KB). Địa chỉ ảo = (virtual page number **VPN**, offset). Page table ánh xạ VPN → (physical frame number **PFN**, bit Valid, Read/Write, User/Kernel, Execute/NX, Dirty, Accessed).

```
 Virtual address (32-bit, trang 4KB)
 ┌──────────────────────┬──────────────┐
 │  VPN (20 bit)        │ offset (12)  │
 └─────────┬────────────┴──────┬───────┘
           ▼                   │
     Page table[VPN] → PFN     │
           │                   │
 ┌─────────▼────────────┬──────▼───────┐
 │  PFN                 │ offset       │   Physical address
 └──────────────────────┴──────────────┘
```

- **Không phân mảnh ngoài** (mọi frame như nhau); chỉ **phân mảnh trong** (trang cuối dùng dở).
- Chia sẻ: hai page table trỏ cùng PFN (thư viện `.so`, `fork` COW, `mmap MAP_SHARED`).
- Vấn đề: **kích thước page table**. 32-bit, trang 4KB, entry 4 byte → 2²⁰ entry × 4B = **4MB mỗi process**, dù process chỉ dùng vài MB. 64-bit thì bất khả thi nếu làm phẳng.

### 9.4. Page table nhiều tầng

Chỉ cấp phát các phần bảng **đang được dùng**: VPN được chia thành nhiều phần, mỗi phần là chỉ số vào một tầng bảng.

```
 x86-64, 4 tầng, địa chỉ ảo 48-bit, trang 4KB (mỗi bảng 512 entry × 8 byte = đúng 1 trang)
 ┌────────┬────────┬────────┬────────┬────────────┐
 │ L4 (9) │ L3 (9) │ L2 (9) │ L1 (9) │ offset (12)│
 └───┬────┴───┬────┴───┬────┴───┬────┴────────────┘
 CR3 → PML4 → PDPT → Page Directory → Page Table → frame
```

- Ưu: dải địa chỉ thưa (stack ở trên, heap ở dưới, giữa trống) chỉ tốn vài trang bảng.
- Nhược: một lần dịch = **4 lần truy cập bộ nhớ** (5 với LA57 — địa chỉ ảo 57-bit) → bắt buộc phải có TLB (chương 10).
- **Huge page** (2MB = dừng ở tầng L2, 1GB = dừng ở L3): ít entry hơn, TLB phủ được nhiều bộ nhớ hơn.

**Lựa chọn khác:** *inverted page table* (một bảng theo frame vật lý, tra bằng hash — kích thước ∝ RAM chứ không ∝ address space; PowerPC, IA-64 dùng), *segmentation + paging* (x86 32-bit).

### 9.5. Bố cục address space của một process Linux

```
 0xFFFF…  ┌────────────────────┐ kernel (cùng ánh xạ trong mọi process, chỉ truy cập ở kernel mode)
          ├────────────────────┤
          │ stack ↓            │ mỗi thread một stack (8MB mặc định cho main thread)
          │                    │
          │ mmap: .so, file    │ thư viện chung, file ánh xạ, anonymous mmap lớn (malloc > 128KB)
          │                    │
          │ heap ↑ (brk/sbrk)  │ malloc nhỏ
          │ .bss / .data       │ biến toàn cục
          │ .text              │ code (read-only + execute)
 0x0000…  └────────────────────┘ trang 0 không ánh xạ → NULL dereference = SIGSEGV
```

`cat /proc/<pid>/maps` để xem. **ASLR** đặt các vùng ở địa chỉ ngẫu nhiên mỗi lần chạy (chống khai thác lỗi bộ nhớ, [Security A10](Security-Exercises.md)).

> 🛠 **Áp dụng:**
> - Malloc của bạn (HW4 trong CS162) lấy bộ nhớ từ kernel bằng `sbrk`/`mmap`, rồi tự chia nhỏ bằng free list; glibc malloc dùng `mmap` cho khối lớn. Java heap là một vùng `mmap` lớn được JVM tự quản lý (GC).
> - **VSZ vs RSS**: VSZ = tổng dải địa chỉ ảo đã ánh xạ (có thể rất lớn, vô hại); RSS = số trang **đang nằm trong RAM**. JVM có VSZ hàng chục GB là bình thường.
> - Dùng Transparent Huge Pages / `-XX:+UseLargePages` cho heap lớn giảm TLB miss; nhưng THP `always` có thể gây pause khi kernel gom trang (khuyến nghị `madvise` cho nhiều DB).

<details>
<summary>🧠 Tự kiểm tra: Hệ 32-bit, trang 4KB, page table 2 tầng 10/10/12, entry 4 byte. Process dùng đúng 1 trang code ở đáy và 1 trang stack ở đỉnh. Tốn bao nhiêu bộ nhớ cho page table? So với bảng phẳng?</summary>

1 bảng tầng 1 (1024 × 4B = 4KB) + 2 bảng tầng 2 (một cho vùng đáy, một cho vùng đỉnh) = 3 × 4KB = **12KB**. Bảng phẳng: 2²⁰ × 4B = **4MB**.
</details>

---

## 10. TLB & caching

> 🎯 **Bài toán:** với page table 4 tầng, mỗi lệnh load/store cần thêm 4 lần đọc bộ nhớ chỉ để dịch địa chỉ → chậm 5 lần. Không thể chấp nhận.
>
> 💡 **Ý tưởng:** **cache** kết quả dịch gần đây trong **TLB** (Translation Lookaside Buffer) — bộ nhớ kết hợp (associative) rất nhanh, vài chục đến vài nghìn entry. Hiệu quả nhờ **locality**.

### 10.1. Nguyên lý cache chung

- **Temporal locality**: vừa dùng thì sắp dùng lại. **Spatial locality**: dùng địa chỉ này thì sắp dùng địa chỉ bên cạnh.
- **Average access time** = hit time + miss rate × miss penalty.
- Ba loại miss (3C): **Compulsory** (lần đầu), **Capacity** (cache quá nhỏ), **Conflict** (va chạm do cách đặt — direct-mapped/set-associative). Thêm loại thứ 4 trên đa CPU: **Coherence** (core khác ghi làm vô hiệu dòng cache).
- Tổ chức: direct-mapped → N-way set associative → fully associative (TLB thường fully hoặc highly associative).
- Ghi: **write-through** vs **write-back** (dùng dirty bit). Thay thế: LRU, random.

### 10.2. TLB

```
 VA → TLB? ── hit ──► PFN (≈ 1 chu kỳ)
          └─ miss ──► page walk (phần cứng trên x86/ARM; phần mềm trên MIPS cũ) ──► nạp TLB
                        └─ entry không Valid ──► PAGE FAULT → kernel (chương 11)
```

- **Context switch** đổi page table → các entry TLB của process cũ vô nghĩa. Hoặc **flush** toàn bộ (đắt), hoặc gắn **ASID/PCID** (tag process) vào mỗi entry để giữ lại.
- Đổi mapping (`munmap`, đổi quyền) trên đa CPU → phải gửi **TLB shootdown** (ngắt liên CPU) để các core khác xoá entry cũ — một nguồn chi phí ẩn khi nhiều thread `mmap/munmap` liên tục.
- **TLB reach** = số entry × kích thước trang. 1536 entry × 4KB ≈ 6MB; với trang 2MB ≈ 3GB → lý do huge page giúp các workload heap lớn.

### 10.3. Liên hệ: cache phần cứng ảnh hưởng code của bạn thế nào

| Hiện tượng | Giải thích | Ví dụ thực tế |
| :--- | :--- | :--- |
| Duyệt mảng 2 chiều theo hàng nhanh hơn theo cột | Spatial locality | Ma trận, ảnh |
| `ArrayList` duyệt nhanh hơn `LinkedList` nhiều lần | Phần tử liền kề vs con trỏ rải rác (cache miss mỗi node) | Chọn cấu trúc dữ liệu |
| **False sharing** | Hai thread ghi hai biến **khác nhau** nằm trên cùng dòng cache 64 byte → dòng đó bị chuyển qua lại giữa các core | `@Contended` trong JDK, padding trong `LongAdder`, ring buffer của LMAX Disruptor |
| Column store nhanh cho phân tích | Đọc tuần tự đúng cột cần | `Database.md` §6 |

<details>
<summary>🧠 Tự kiểm tra: TLB hit time 1ns, memory access 100ns, page table 4 tầng, TLB hit rate 99%. Thời gian truy cập bộ nhớ hiệu dụng (bỏ qua cache dữ liệu)?</summary>

Hit: 1 + 100 = 101ns. Miss: 1 + 4×100 (page walk) + 100 = 501ns. EAT = 0.99 × 101 + 0.01 × 501 = 99.99 + 5.01 = **105ns** — chỉ chậm hơn ~5% so với không cần dịch. Với hit rate 90%: 0.9×101 + 0.1×501 = 141ns. Thực tế page walk còn được các cache dữ liệu (L1/L2) và *paging-structure cache* đỡ.
</details>

---

## 11. Demand paging, thay trang & thrashing

> 🎯 **Bài toán:** tổng bộ nhớ các process muốn dùng > RAM. Và phần lớn bộ nhớ một chương trình cấp phát thì hiếm khi chạm tới (code xử lý lỗi, thư viện lớn).
>
> 💡 **Ý tưởng:** coi RAM là **cache** của toàn bộ address space (nằm trên đĩa: file thực thi, file mmap, swap). Chỉ nạp trang **khi bị truy cập lần đầu** (demand paging). Hết chỗ → chọn một trang để **đuổi** (evict).

### 11.1. Page fault

```
 1. Truy cập trang có PTE invalid → exception vào kernel
 2. Kernel kiểm tra: địa chỉ có thuộc một vùng hợp lệ (VMA) không?
      không → SIGSEGV
      có   → 3
 3. Tìm frame trống; nếu không có → chọn nạn nhân, nếu dirty thì ghi ra đĩa, sửa PTE của nạn nhân (+ TLB shootdown)
 4. Đọc nội dung trang (từ file / swap) hoặc điền 0 (anonymous) — thread bị BLOCKED trong lúc chờ I/O
 5. Sửa PTE → Valid, PFN mới
 6. Quay lại chạy LẠI lệnh gây lỗi
```

- **Minor fault**: trang đã có trong RAM (page cache, COW, trang zero) — chỉ cần sửa PTE, vài µs. **Major fault**: phải đọc đĩa — ms (HDD) hoặc chục–trăm µs (SSD).
- **Effective access time** = (1 − p) × memory_time + p × fault_time. Memory 100ns, fault 8ms (HDD): muốn chậm không quá 10% → p < ~1.25 × 10⁻⁶ — một fault trên gần **một triệu** lần truy cập.

### 11.2. Thuật toán thay trang

| Thuật toán | Ý tưởng | Ghi chú |
| :--- | :--- | :--- |
| **OPT / MIN** (Bélády) | Đuổi trang sẽ dùng lại **xa nhất** trong tương lai | Tối ưu, không cài được; dùng làm mốc so sánh |
| **FIFO** | Đuổi trang vào sớm nhất | Có **Bélády's anomaly**: tăng số frame mà số fault lại tăng |
| **Random** | Ngẫu nhiên | Không tệ bất ngờ, đơn giản |
| **LRU** | Đuổi trang lâu nhất chưa dùng | Tốt nhờ locality; **không có anomaly** (stack algorithm); nhưng cập nhật chính xác mỗi lần truy cập là quá đắt |
| **Clock** (second chance) | Kim đồng hồ quét vòng; Accessed bit = 1 → xoá về 0, đi tiếp; = 0 → đuổi | Xấp xỉ LRU bằng 1 bit phần cứng — dạng phổ biến nhất |
| **Nth chance** | Đếm số vòng quét chưa được dùng, đuổi khi đạt N; trang dirty được thêm cơ hội | Cân bằng giữa chính xác và chi phí ghi |
| **Linux** | Hai danh sách active/inactive (LRU 2Q), từ 6.1 có **MGLRU** (multi-generational LRU) | Tách page cache (file) và anonymous |

Ví dụ chuỗi truy cập `A B C A B D A D B C B`, 3 frame — tự tính số fault của FIFO, LRU, OPT trong [`OS-Exercises.md`](OS-Exercises.md).

### 11.3. Working set & thrashing

- **Working set** của process: tập trang dùng trong cửa sổ Δ lần truy cập gần nhất.
- Tổng working set > RAM → process liên tục fault, đuổi trang của nhau, CPU chỉ ngồi chờ đĩa → **thrashing**: throughput rơi tự do dù "load cao".
- Cách xử lý: giảm số process chạy đồng thời (swap hẳn một số ra), đo **page fault frequency** để cấp thêm/bớt frame, hoặc (Linux) **OOM killer** giết process theo `oom_score`.

### 11.4. Các kỹ thuật dựa trên paging

| Kỹ thuật | Cách | Dùng ở đâu |
| :--- | :--- | :--- |
| **Copy-on-write** | Chia sẻ trang read-only, sao chép khi có người ghi | `fork`, snapshot Redis `BGSAVE` (tốn RAM gấp đôi nếu ghi nhiều trong lúc snapshot) |
| **Zero-fill on demand** | Trang anonymous mới chỉ trỏ tới trang 0 dùng chung | `malloc` lớn, stack |
| **mmap file** | Ánh xạ file vào address space; page fault nạp từ file, trang dirty được ghi lại | `MappedByteBuffer` (Java), LMDB, file index của Kafka, SQLite (chế độ mmap tuỳ chọn) |
| **Shared library** | Code `.so` ánh xạ read-only, chia sẻ giữa mọi process | libc, libjvm |
| **Guard page** | Trang không ánh xạ dưới stack | Phát hiện stack overflow |

> 🛠 **Áp dụng:**
> - **Page cache** chính là demand paging cho file: `free -m` thấy "buff/cache" lớn là **tốt**. Kafka dựa hoàn toàn vào page cache (ghi tuần tự, đọc lại từ cache, `sendfile` zero-copy) — vì vậy broker Kafka nên có heap JVM nhỏ và để phần lớn RAM cho page cache.
> - Database tự quản lý buffer pool, **không** dựa vào page cache/`mmap` (`Database.md` §3.2) để kiểm soát thứ tự ghi và đuổi trang — cùng bài toán thay trang ở đây.
> - Server Java chạy chậm dần, `vmstat` cột `si/so` (swap in/out) > 0 → đang swap; với JVM thì GC quét heap bị swap ra là thảm hoạ → tắt swap hoặc `vm.swappiness` thấp, đặt heap vừa đủ.
> - Container OOMKilled (exit 137) trong khi heap chưa đầy: RSS = heap + metaspace + thread stack + direct buffer + code cache… vượt cgroup `memory.max` (`DevOps.md` §4.4).

<details>
<summary>🧠 Tự kiểm tra: Vì sao LRU không bị Bélády's anomaly mà FIFO thì có?</summary>

LRU là *stack algorithm*: tập trang trong RAM với k frame luôn là **tập con** của tập trang với k+1 frame (k trang dùng gần nhất ⊂ k+1 trang dùng gần nhất). Nên thêm frame không bao giờ làm một hit thành miss. FIFO không có tính chất này — tập trang phụ thuộc thời điểm nạp, có thể khác hẳn khi số frame đổi. Chuỗi kinh điển `1 2 3 4 1 2 5 1 2 3 4 5`: FIFO 3 frame = 9 fault, 4 frame = 10 fault.
</details>

---

# Phần V — I/O & lưu trữ

## 12. I/O, driver, thiết bị lưu trữ & queueing theory

> 🎯 **Bài toán:** thiết bị rất đa dạng (bàn phím vài byte/giây, NVMe vài GB/giây), rất chậm so với CPU, và hoạt động **bất đồng bộ**. OS phải điều khiển chúng hiệu quả mà không bắt CPU ngồi chờ.

### 12.1. CPU nói chuyện với thiết bị thế nào

| Câu hỏi | Lựa chọn |
| :--- | :--- |
| Truy cập thanh ghi thiết bị | **Port-mapped I/O** (lệnh `in`/`out` riêng trên x86) vs **memory-mapped I/O** (thanh ghi nằm ở một dải địa chỉ vật lý, dùng load/store thường — phổ biến nhất) |
| Biết khi nào xong | **Polling** (CPU hỏi liên tục — tốt khi thiết bị rất nhanh/tải rất cao) vs **interrupt** (thiết bị báo — tốt khi sự kiện thưa). Thực tế lai: Linux NAPI cho NIC chuyển sang polling khi gói đến dồn dập; NVMe/`io_uring` có chế độ poll |
| Ai chép dữ liệu | **Programmed I/O** (CPU chép từng byte) vs **DMA** (controller tự chép giữa thiết bị và RAM, chỉ ngắt khi xong cả khối) |

**Driver** chia hai nửa: *top half* (interrupt handler — làm rất ít, nhanh, không ngủ được) và *bottom half* (softirq/tasklet/workqueue — phần việc nặng, chạy sau). Phía trên driver là giao diện chung: block device, character device, network device.

**Giao diện I/O cho ứng dụng:**

| Kiểu | Hành vi | Ví dụ |
| :--- | :--- | :--- |
| Blocking | Gọi xong mới trả về | `read()` mặc định |
| Non-blocking | Trả về ngay, có thể `EAGAIN` | `O_NONBLOCK` + `epoll` (readiness: "fd đã sẵn sàng, tự đọc đi") |
| Asynchronous | Gửi yêu cầu, được báo khi **đã xong** | `io_uring` (completion), Windows IOCP |

### 12.2. Thiết bị lưu trữ

**HDD**: thời gian một request = **seek** (dời đầu đọc, 3–10ms) + **rotational latency** (trung bình nửa vòng: 7200 rpm → 4.17ms) + **transfer** (100–250 MB/s tuần tự). Truy cập ngẫu nhiên 4KB ≈ 100–200 IOPS; tuần tự nhanh hơn **hàng trăm lần**. → File system, DB, Kafka đều cố biến ghi ngẫu nhiên thành tuần tự.

**SSD (NAND flash)**: đọc 4KB vài chục µs, NVMe hàng trăm nghìn – triệu IOPS. Đặc điểm cần biết:

- Ghi theo **page** (4–16KB) nhưng chỉ **xoá theo erase block** (vài MB); không ghi đè tại chỗ được.
- **FTL** (flash translation layer) ánh xạ logic → vật lý, ghi kiểu log, **garbage collection** nền → **write amplification**; ổ gần đầy thì GC nhiều, latency ghi giật.
- Mỗi cell chỉ chịu số lần xoá có hạn → **wear leveling**; lệnh **TRIM/discard** báo block nào đã rỗng.

Lập lịch đĩa (HDD): FIFO, SSTF (chết đói), SCAN/C-SCAN (thang máy). Với SSD/NVMe, Linux thường dùng `none` hoặc `mq-deadline`.

### 12.3. Queueing theory — vì sao latency nổ tung khi tải gần 100%

Ký hiệu: λ = tốc độ đến (request/s), Tₛ = thời gian phục vụ trung bình, μ = 1/Tₛ, **utilization** u = λ × Tₛ (phải < 1).

- **Little's law** (đúng cho mọi hệ ổn định): **L = λ × W** — số request trung bình trong hệ = tốc độ đến × thời gian trung bình trong hệ.
- **M/M/1** (đến ngẫu nhiên Poisson, phục vụ phân phối mũ, 1 server): thời gian chờ trong hàng **T_q = Tₛ × u / (1 − u)**.

| u | T_q (Tₛ = 10ms) |
| :--- | :--- |
| 50% | 10ms |
| 80% | 40ms |
| 90% | 90ms |
| 95% | 190ms |
| 99% | 990ms |

Hàng đợi **phi tuyến**: từ 80% lên 95% utilization, chờ tăng gần 5 lần. Phân phối thời gian phục vụ càng biến động (M/G/1, hệ số biến thiên lớn) thì càng tệ.

> 🛠 **Áp dụng:**
> - Đừng chạy server/DB/thread pool ở 90%+ utilization rồi ngạc nhiên vì p99 tệ; capacity planning nhắm ~60–70%.
> - Little's law để **định cỡ pool**: 200 req/s × 50ms thời gian giữ connection = trung bình 10 connection đang dùng → pool 10 chạy ở u = 100% → cần ~15–20.
> - Tính nhanh: Kafka ghi tuần tự vào page cache rồi đĩa (nhanh trên cả HDD), Postgres WAL ghi tuần tự, LSM-tree đổi ghi ngẫu nhiên thành tuần tự (`Database.md` §4).
> - `iostat -x 1`: `await` (thời gian mỗi I/O), `%util`, `aqu-sz` (độ dài hàng đợi — chính là L trong Little's law).

<details>
<summary>🧠 Tự kiểm tra: Đĩa phục vụ một request trung bình 5ms, request đến 150/s theo Poisson. Utilization? Thời gian trung bình một request ở trong hệ (chờ + phục vụ)? Trung bình bao nhiêu request trong hệ?</summary>

u = 150 × 0.005 = 0.75. T_q = 5 × 0.75/0.25 = 15ms; tổng = 15 + 5 = **20ms**. Little: L = 150 × 0.020 = **3** request.
</details>

---

## 13. File system: thiết kế & case study

> 🎯 **Bài toán:** đĩa chỉ là một mảng block đánh số. Người dùng muốn: file có **tên** dễ nhớ, tổ chức **thư mục**, kích thước thay đổi được, truy cập nhanh cả tuần tự lẫn ngẫu nhiên, **quyền**, chia sẻ, và dữ liệu **không mất** khi mất điện.
>
> 💡 **Ý tưởng:** ba lớp ánh xạ — **tên → số file** (thư mục), **số file → metadata + danh sách block** (inode/FAT/MFT), **offset trong file → block đĩa**.

### 13.1. Các thành phần

| Thành phần | Vai trò |
| :--- | :--- |
| **Superblock** | Thông tin toàn FS: kích thước, số inode, vị trí các vùng |
| **Free space map** | Bitmap block trống / inode trống |
| **Inode** (file header) | Metadata (kích thước, owner, mode, thời gian, số link) + **con trỏ tới block dữ liệu**. Không chứa tên! |
| **Directory** | Một file đặc biệt chứa danh sách (tên → số inode) |
| **Data block** | Nội dung file |

Mở `/home/an/a.txt`: đọc inode của `/` (số cố định, thường 2) → đọc block thư mục `/`, tìm `home` → inode `home` → … → inode `a.txt`. Mỗi bước là I/O → kernel có **dentry cache** và **inode cache**.

### 13.2. Ba cách lưu danh sách block

| Thiết kế | Cách | Ưu | Nhược |
| :--- | :--- | :--- | :--- |
| **FAT** (MS-DOS, USB, thẻ nhớ) | Một bảng toàn cục: `FAT[b]` = block tiếp theo của file → danh sách liên kết | Đơn giản, dễ tương thích | Truy cập ngẫu nhiên phải đi dọc chuỗi; không có quyền; dễ phân mảnh |
| **Unix inode / FFS / ext2–3** | Inode có **12 con trỏ trực tiếp** + 1 *single indirect* + 1 *double indirect* + 1 *triple indirect* | File nhỏ (đa số) rất nhanh; file lớn vẫn được; ngẫu nhiên nhanh | File lớn tốn thêm I/O cho block gián tiếp |
| **Extent** (ext4, XFS, NTFS, APFS) | Lưu dải (block bắt đầu, độ dài) | Ít metadata cho file lớn liên tục | Phức tạp hơn khi phân mảnh |

Với block 4KB, con trỏ 4 byte (1024 con trỏ/block): kích thước tối đa ≈ 12×4KB + 1024×4KB + 1024²×4KB + 1024³×4KB ≈ **4TB**, trong đó file ≤ 48KB chỉ cần inode.

**FFS** (Berkeley Fast File System) bổ sung: chia đĩa thành **cylinder group** (đặt inode cạnh dữ liệu của nó, file cùng thư mục gần nhau), block lớn + fragment, giữ ~10% chỗ trống để luôn tìm được block liền kề. Ý tưởng "đặt gần nhau những thứ dùng cùng nhau" vẫn đúng với SSD ở mức thấp hơn.

**NTFS**: Master File Table (MFT) — mỗi file một bản ghi ~1KB chứa *attribute*; file rất nhỏ nằm **ngay trong** bản ghi MFT; file lớn dùng extent.

### 13.3. Link

| | Hard link | Symbolic link |
| :--- | :--- | :--- |
| Là gì | Thêm một mục thư mục trỏ tới **cùng inode** (tăng link count) | File riêng chứa **đường dẫn** tới file khác |
| Xoá file gốc | Dữ liệu còn đến khi link count = 0 **và** không ai còn mở | Link bị "treo" (dangling) |
| Qua FS khác / thư mục | Không | Được |

`rm` chỉ là `unlink` — xoá tên. Process đang mở file vẫn đọc/ghi được, đĩa chỉ được giải phóng khi fd cuối cùng đóng (lý do `df` vẫn báo đầy sau khi xoá log lớn mà service chưa restart; tìm bằng `lsof | grep deleted`).

### 13.4. VFS — một giao diện, nhiều file system

Linux có tầng **VFS** với các đối tượng chung (`superblock`, `inode`, `dentry`, `file`) và bảng hàm; ext4, XFS, btrfs, NFS, tmpfs, procfs, overlayfs đều cài cùng giao diện → `read()` không cần biết dữ liệu nằm ở đâu. Overlayfs của Docker là một FS như vậy (`DevOps.md` §2.3).

<details>
<summary>🧠 Tự kiểm tra: Đọc byte ở offset 5MB của một file trên FS kiểu ext2 (block 4KB, 12 direct, con trỏ 4B), inode chưa có trong cache. Cần bao nhiêu lần đọc đĩa?</summary>

5MB / 4KB = block thứ 1280. 12 direct phủ block 0–11; single indirect phủ 12–1035; 1280 > 1035 → nằm trong **double indirect**. Cần: đọc inode (1) + block double indirect (1) + block indirect cấp 2 (1) + block dữ liệu (1) = **4 lần** (chưa tính tra thư mục để tìm inode).
</details>

---

## 14. Buffer cache, độ tin cậy, journaling & RAID

> 🎯 **Bài toán:** (1) đĩa chậm → cần cache; (2) cache + một thao tác FS sửa **nhiều block** (tạo file = sửa bitmap inode, inode, block thư mục, có khi bitmap block) → mất điện giữa chừng để lại FS **không nhất quán**; (3) đĩa hỏng → mất dữ liệu.

### 14.1. Buffer cache / page cache

Kernel giữ block/trang file vừa dùng trong RAM: đọc lại = hit; ghi = sửa trong RAM, đánh dấu dirty, **ghi xuống sau** (write-back, Linux: khoảng 30 giây hoặc khi nhiều dirty) → nhanh nhưng **mất dữ liệu khi crash** nếu chưa `fsync`. Đọc trước (read-ahead) khi phát hiện truy cập tuần tự. Thay thế trang dùng các thuật toán của chương 11. Project 3 của CS162 yêu cầu tự cài buffer cache (giới hạn số sector, write-back, chính sách thay thế, đồng bộ hoá giữa nhiều thread).

### 14.2. Crash consistency — các phương án

| Phương án | Cách | Nhược |
| :--- | :--- | :--- |
| **Thứ tự ghi cẩn thận + fsck** | Ghi theo thứ tự sao cho trạng thái trung gian chỉ gây "rò" (block không ai dùng) chứ không hỏng; khởi động lại chạy `fsck` quét toàn đĩa | `fsck` trên đĩa lớn mất hàng giờ |
| **Journaling / write-ahead log** | Ghi mô tả thay đổi vào **journal** trước (một *transaction*: begin … commit), rồi mới ghi vào vị trí thật (*checkpoint*); khởi động lại chỉ cần **replay** journal | Ghi hai lần (journal + vị trí thật) |
| **Copy-on-write FS** (ZFS, btrfs, APFS, WAFL) | Không bao giờ ghi đè: ghi block mới, rồi cập nhật cây con trỏ lên tới gốc; đổi gốc là **một lần ghi nguyên tử** | Phân mảnh; ghi lan truyền lên cây |
| **Log-structured FS** (LFS, F2FS cho flash) | Toàn bộ FS là một log tuần tự | Cần dọn rác (cleaning) |

ext4 có 3 chế độ journal: `journal` (cả dữ liệu và metadata vào journal — an toàn nhất, chậm), **`ordered`** (mặc định: chỉ metadata vào journal, nhưng **dữ liệu được ghi xuống trước** khi commit metadata → không bao giờ thấy file trỏ tới block rác), `writeback` (nhanh nhất, có thể thấy rác sau crash).

**Transaction** ở FS và ở DB là **cùng một ý tưởng** — atomicity + durability bằng log (`Database.md` §17–18: WAL, ARIES).

### 14.3. `fsync` và các bẫy durability

- `write()` thành công **không** có nghĩa là dữ liệu đã ở trên đĩa. Chỉ `fsync(fd)` (Java: `FileChannel.force(true)`) mới đảm bảo (tới mức thiết bị báo cáo trung thực và không có cache ghi không có pin).
- Tạo file mới hoặc `rename`: phải `fsync` **cả thư mục cha** để mục thư mục bền vững.
- Ghi đè file cấu hình an toàn (atomic replace): ghi `config.tmp` → `fsync(tmp)` → `rename(tmp, config)` (rename là nguyên tử trong POSIX) → `fsync(thư mục)`.
- `fsync` thất bại (lỗi I/O) thì trang dirty có thể đã bị đánh dấu sạch → thử `fsync` lại **không** cứu được dữ liệu ("fsyncgate" 2018, Postgres đổi sang panic khi `fsync` lỗi).

### 14.4. RAID

| Mức | Cách | Chịu hỏng | Dung lượng dùng được | Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| RAID 0 | Striping | 0 ổ | 100% | Chỉ để nhanh |
| RAID 1 | Mirroring | 1 ổ (mỗi cặp) | 50% | Đọc nhanh |
| RAID 5 | Striping + parity XOR phân tán | 1 ổ | (N−1)/N | Ghi nhỏ = đọc cũ + parity cũ, ghi mới + parity mới (4 I/O); rebuild lâu, rủi ro hỏng ổ thứ 2 |
| RAID 6 | 2 parity | 2 ổ | (N−2)/N | Cho ổ dung lượng lớn |
| RAID 10 | Mirror rồi stripe | 1 ổ mỗi cặp | 50% | Phổ biến cho DB |

RAID **không phải backup**: xoá nhầm, ransomware, bug ứng dụng đều được "nhân bản" trung thực. Trên cloud, EBS/persistent disk đã tự nhân bản trong một AZ; vẫn cần snapshot và backup khác region (`Cloud.md` §15).

> 🛠 **Áp dụng:**
> - Kafka mặc định **không** `fsync` từng message — durability đến từ **replication** (`acks=all`, `min.insync.replicas=2`) chứ không phải đĩa một máy. Postgres thì `fsync` WAL tại mỗi commit (trừ `synchronous_commit=off`). Hai triết lý khác nhau cho cùng bài toán ([Database A17](Database-Exercises.md)).
> - Log ứng dụng ghi qua page cache → crash có thể mất vài giây log cuối — chấp nhận được cho log, **không** cho dữ liệu nghiệp vụ.

<details>
<summary>🧠 Tự kiểm tra: Vì sao ext4 `data=ordered` ghi dữ liệu trước khi commit metadata? Điều gì xảy ra với `data=writeback` khi crash ngay sau khi append vào file?</summary>

Nếu metadata (inode mới với kích thước lớn hơn, trỏ tới block mới cấp) được commit trước mà dữ liệu chưa ghi, sau crash file sẽ trỏ tới block chứa **dữ liệu cũ của file khác** (rò rỉ thông tin + rác). `ordered` ngăn điều đó. Với `writeback`, kịch bản đó có thể xảy ra: file có kích thước mới nhưng phần cuối chứa rác.
</details>

---

# Phần VI — Hệ phân tán

## 15. End-to-end, 2PC, RPC

> 🎯 **Bài toán:** khi một máy không đủ (năng lực) hoặc không đủ tin cậy (một máy chết là mất), ta dùng nhiều máy. Giờ có thêm lỗi mới: **mạng mất/trễ/đảo gói**, **máy chết giữa chừng**, và không có đồng hồ chung. Các trừu tượng của OS một máy (gọi hàm, transaction, file) phải được làm lại.

### 15.1. End-to-end argument (Saltzer, Reed, Clark, 1984)

Một chức năng (độ tin cậy, mã hoá, chống trùng…) chỉ có thể được cài **đúng và đầy đủ** ở **hai đầu cuối** của hệ thống; cài ở tầng giữa chỉ là **tối ưu hiệu năng**, không thay thế được kiểm tra ở đầu cuối.

Ví dụ: chép file qua mạng — TCP đảm bảo từng hop đúng, nhưng file vẫn có thể hỏng trên đĩa nguồn, trong RAM, do bug ứng dụng → chỉ **checksum toàn file ở hai đầu** mới chắc chắn. Tương tự: TLS giữa client–LB không bảo vệ đoạn LB–backend; retry của TCP không thay được **idempotency key** ở tầng ứng dụng.

### 15.2. Distributed decision making & Two-Phase Commit

**Bài toán hai vị tướng** (Two Generals): qua kênh có thể mất tin, **không giao thức nào** đảm bảo hai bên cùng tấn công *đồng thời*. → Ta chỉ đạt được đồng thuận **cuối cùng** (eventually), không đồng thời.

**2PC** — để nhiều máy cùng commit hoặc cùng abort một transaction:

```
 Coordinator                         Participants (A, B, C)
 1. ghi log "begin", gửi PREPARE ───► mỗi bên: làm việc, ghi log (đủ để redo/undo), khoá tài nguyên
                                       ghi "prepared" xuống log BỀN VỮNG, trả VOTE-COMMIT (hoặc VOTE-ABORT)
 2. đủ phiếu COMMIT → ghi "commit" (đây là ĐIỂM QUYẾT ĐỊNH) ───► COMMIT; ngược lại ABORT
                                       mỗi bên: áp dụng, nhả khoá, ACK
```

- **Atomic**: tất cả cùng commit hoặc cùng abort, nhờ log bền vững ở mọi bên.
- **Blocking**: participant đã "prepared" mà coordinator chết → không được tự quyết (có thể bên khác đã commit hoặc abort) → giữ khoá **chờ vô hạn** cho tới khi coordinator hồi phục. Đây là nhược điểm chính (thí nghiệm `PREPARE TRANSACTION` ở [Database A19](Database-Exercises.md)).
- Khắc phục: 3PC (không chịu được phân hoạch mạng), hoặc dùng **consensus** (Paxos/Raft) để chính coordinator được nhân bản (Spanner); trong microservice thường tránh 2PC, dùng **Saga + outbox** (`SystemDesign.md` §3.6, §5.3).

**Byzantine Generals**: khi một số bên có thể **nói dối** (lỗi tuỳ ý, bị chiếm quyền), cần ≥ 3f + 1 bên để chịu f kẻ phản bội. Hệ thống trong DC thường giả định *crash-fault* (không nói dối); blockchain giả định Byzantine.

### 15.3. RPC

RPC làm cho gọi hàm từ xa **trông giống** gọi hàm cục bộ: client stub **marshal** tham số → gửi qua mạng → server stub **unmarshal** → gọi hàm thật → trả kết quả ngược lại. IDL (Protobuf, Thrift) sinh stub.

Những chỗ RPC **khác** gọi hàm cục bộ (và là nguồn bug):

| Khác biệt | Hệ quả |
| :--- | :--- |
| Có thể mất request **hoặc** mất response | Client không biết server đã làm hay chưa → ngữ nghĩa *at-most-once* / *at-least-once* / (gần) *exactly-once* nhờ id request + dedup phía server |
| Latency lớn hơn hàng nghìn lần | Không gọi RPC trong vòng lặp; batch; đặt **deadline** |
| Không chia sẻ bộ nhớ | Không truyền con trỏ; tham số được sao chép |
| Server có thể chết, khởi động lại | Timeout, retry có backoff, chỉ retry thao tác idempotent |
| Phiên bản client/server khác nhau | Tương thích ngược của schema |

> 🛠 **Áp dụng:** gRPC, Spring `RestClient`, Feign đều là RPC; mọi bài học về timeout, retry, idempotency ở `Networking.md` §13 và [SystemDesign A8](SystemDesign-Exercises.md) là hệ quả của bảng trên. HW5 của CS162 (MapReduce) dùng RPC giữa coordinator và worker, phải xử lý worker chết bằng timeout và giao lại task.

---

## 16. Lưu trữ phân tán: VFS, NFS, AFS, Chord, Raft

> 🎯 **Bài toán:** nhiều máy cần dùng chung file/dữ liệu. Muốn: trong suốt (dùng như file cục bộ), nhanh (cache), nhất quán (thấy bản mới), chịu lỗi.

### 16.1. NFS vs AFS

| | **NFS** (Sun, v2/v3) | **AFS** (CMU Andrew) |
| :--- | :--- | :--- |
| Cache ở client | Block, trong RAM | **Cả file**, trên đĩa local |
| Trạng thái server | **Stateless** (mỗi request mang đủ thông tin: file handle, offset) → server restart không ảnh hưởng client | **Stateful**: server nhớ ai đang cache file nào |
| Thao tác | **Idempotent** (read/write tại offset) để client retry an toàn | — |
| Nhất quán | Client **hỏi lại** server định kỳ (vd. 3–30s) xem file có đổi → có thể đọc dữ liệu cũ trong vài giây; ghi *write-through* khi `close` | **Callback**: server báo client khi file bị thay; ngữ nghĩa **open-to-close** (người mở sau thấy bản của người đóng gần nhất) |
| Mở rộng | Server bận vì nhiều client poll | Tốt hơn nhiều cho số lượng client lớn |

NFSv4 thêm trạng thái (open, lock, delegation) — hội tụ dần về phía AFS. Trên cloud: EFS/Filestore là NFS; lỗi kinh điển là dùng NFS cho file lock hoặc DB và gặp ngữ nghĩa nhất quán yếu hơn đĩa cục bộ.

### 16.2. Key-value phân tán & DHT (Chord)

Thay vì cây thư mục, nhiều hệ chỉ cần `put(key, value)` / `get(key)` trên hàng trăm máy. Vấn đề: **key nằm ở máy nào**, khi máy liên tục tham gia/rời đi?

- **Consistent hashing**: máy và key cùng được băm lên một vòng tròn; key thuộc máy đầu tiên theo chiều kim đồng hồ. Thêm/bớt máy chỉ di chuyển ~1/N key (`SystemDesign.md` §11.1).
- **Chord**: mỗi node chỉ biết O(log N) node khác qua **finger table** (finger thứ i trỏ tới node đứng sau `n + 2^i`) → tra cứu trong **O(log N)** bước mà không cần thư mục trung tâm.
- Nhân bản: lưu key trên k node kế tiếp; đọc/ghi theo **quorum** R + W > N để đọc thấy ghi mới nhất (Dynamo, Cassandra).

### 16.3. Raft — đồng thuận để nhân bản trạng thái

Để nhiều máy giữ **cùng một log lệnh** dù có máy chết (replicated state machine):

1. **Leader election**: node có *term* (nhiệm kỳ) tăng dần; follower không nghe heartbeat sau *election timeout ngẫu nhiên* thì thành candidate, xin phiếu; được **đa số** phiếu thì thành leader. Mỗi node chỉ bầu 1 lần mỗi term → nhiều nhất 1 leader/term.
2. **Log replication**: client gửi lệnh tới leader → leader append và gửi `AppendEntries` → khi **đa số** đã lưu thì entry được **commit** và áp dụng.
3. **Safety**: chỉ node có log **đủ mới** mới được bầu (so term và index của entry cuối) → leader mới luôn chứa mọi entry đã commit.

5 node chịu được 2 node chết. Dùng trong etcd (Kubernetes), Consul, Kafka KRaft, CockroachDB, TiKV. HW6 của CS162 là cài Raft; [SystemDesign A13](SystemDesign-Exercises.md) là phiên bản rút gọn (chỉ leader election).

> 🛠 **Áp dụng:** cluster etcd của Kubernetes phải có số node **lẻ** (3 hoặc 5) và mất đa số = API server không ghi được; Kafka KRaft controller quorum cũng vậy. Hiểu quorum giúp trả lời "vì sao 2 node không tốt hơn 1 node" (2 node: chết 1 là mất đa số).

---

## 17. Câu hỏi phỏng vấn OS

<details>
<summary><b>Q1. Process và thread khác nhau thế nào? Khi nào chọn multi-process thay vì multi-thread?</b></summary>

Thread chia sẻ address space, heap, fd; riêng stack + thanh ghi. Tạo/chuyển rẻ hơn, giao tiếp qua bộ nhớ chung nhưng một thread làm hỏng bộ nhớ là cả process chết. Multi-process: cô lập lỗi và bảo mật tốt (Chrome mỗi tab một process, Postgres mỗi connection một process, nginx worker), giao tiếp qua IPC đắt hơn. Chọn process khi cần cô lập/đặc quyền khác nhau hoặc dùng thư viện không thread-safe.
</details>

<details>
<summary><b>Q2. Điều gì xảy ra khi gọi <code>read()</code> trên một file?</b></summary>

Wrapper libc → lệnh `syscall` → kernel mode, kernel stack → kiểm tra fd và con trỏ buffer → VFS → FS tìm block theo offset (inode, extent) → page cache: hit thì `copy_to_user`; miss thì tạo request block I/O, driver lập lịch, DMA đọc vào trang, thread BLOCKED và CPU chạy thread khác; interrupt khi xong → đánh thức thread → copy → `sysret` → trả số byte. (Chương 2, 3, 12.)
</details>

<details>
<summary><b>Q3. Mutex, semaphore, condition variable khác nhau? Vì sao phải dùng <code>while</code> với <code>wait</code>?</b></summary>

Mutex: loại trừ, có chủ sở hữu (ai lock người đó unlock). Semaphore: bộ đếm, không có chủ, dùng cho giới hạn N hoặc báo hiệu. CV: hàng chờ một điều kiện, luôn đi với mutex. `while` vì Mesa semantics (người khác có thể chen vào làm điều kiện sai trước khi bạn chạy) và spurious wakeup. (Chương 6.)
</details>

<details>
<summary><b>Q4. Deadlock là gì, 4 điều kiện, cách bạn tránh trong code thực tế?</b></summary>

Mutual exclusion, hold-and-wait, no preemption, circular wait. Thực tế: khoá theo thứ tự toàn cục (id tăng dần), giữ lock ngắn và không gọi code lạ (callback, I/O, RPC) khi đang giữ lock, `tryLock` có timeout, với DB thì bắt lỗi deadlock và retry. (Chương 7.)
</details>

<details>
<summary><b>Q5. Virtual memory hoạt động thế nào? Page fault là gì? TLB để làm gì?</b></summary>

Mỗi process có địa chỉ ảo; MMU dịch qua page table nhiều tầng do kernel quản lý; TLB cache kết quả dịch. Trang chưa có trong RAM → page fault → kernel nạp từ file/swap hoặc điền 0, sửa PTE, chạy lại lệnh. Lợi ích: cô lập, ảo giác bộ nhớ lớn, chia sẻ trang, COW, mmap. (Chương 9–11.)
</details>

<details>
<summary><b>Q6. Thrashing là gì, nhận biết và xử lý thế nào trên server?</b></summary>

Tổng working set > RAM, hệ thống dành phần lớn thời gian swap trang. Dấu hiệu: `vmstat` `si/so` cao, major fault tăng, CPU iowait cao, throughput sập. Xử lý: giảm bộ nhớ (heap nhỏ lại, ít process), thêm RAM, tắt/giảm swap cho JVM và DB, giới hạn bằng cgroup để chỉ process vượt bị OOM thay vì cả máy. (Chương 11.)
</details>

<details>
<summary><b>Q7. <code>fork()</code> trên process 10GB có chậm không?</b></summary>

Không sao chép 10GB nhờ copy-on-write, nhưng vẫn phải sao chép **page table** (với 10GB/4KB = 2.6 triệu PTE ≈ 20MB), có thể mất vài chục ms — Redis ghi nhận độ trễ này khi `BGSAVE`. Sau đó mỗi trang bị ghi sẽ được sao chép → RAM có thể tăng gần gấp đôi nếu ghi nhiều trong lúc con còn sống. Huge page làm page table nhỏ hơn nhưng mỗi lần COW sao chép 2MB. (Chương 2, 11.)
</details>

<details>
<summary><b>Q8. Scheduler của Linux chọn thread thế nào? Vì sao container bị CPU throttle?</b></summary>

Lớp thường dùng EEVDF (trước 6.6 là CFS): công bằng theo vruntime có trọng số theo `nice`, thêm deadline ảo để giảm latency. Lớp realtime chạy trước. CPU limit của cgroup = quota trong mỗi chu kỳ (mặc định 100ms); dùng hết quota thì mọi thread của container phải chờ chu kỳ sau dù máy rảnh → spike latency. (Chương 8.)
</details>

<details>
<summary><b>Q9. Dữ liệu đã <code>write()</code> có an toàn khi mất điện không? Làm sao ghi file "nguyên tử"?</b></summary>

Không — mới nằm trong page cache. Cần `fsync`. Ghi nguyên tử: ghi file tạm, `fsync` file tạm, `rename` đè file đích, `fsync` thư mục. (Chương 14.)
</details>

<details>
<summary><b>Q10. Priority inversion là gì? Ví dụ thực tế?</b></summary>

Thread ưu tiên cao chờ lock do thread ưu tiên thấp giữ, trong khi thread ưu tiên trung bình chiếm CPU khiến thread thấp không chạy được để nhả lock. Mars Pathfinder 1997. Giải bằng priority inheritance/donation. (Chương 8.)
</details>

<details>
<summary><b>Q11. epoll khác select/poll ở đâu?</b></summary>

`select`/`poll` truyền toàn bộ danh sách fd mỗi lần gọi và kernel quét O(n). `epoll` đăng ký fd một lần (`epoll_ctl`), kernel giữ danh sách sẵn sàng, `epoll_wait` trả về chỉ các fd sẵn sàng — O(số fd sẵn sàng). Có level-triggered và edge-triggered. (Chương 3, 12; `Networking.md` §8.)
</details>

<details>
<summary><b>Q12. Little's law nói gì và dùng để làm gì?</b></summary>

L = λW. Dùng để định cỡ: số connection DB cần = request/s × thời gian giữ connection; số thread trong pool; độ dài hàng đợi Kafka consumer lag ↔ tốc độ và độ trễ xử lý. Kết hợp M/M/1 để giải thích vì sao latency tăng phi tuyến khi utilization → 1. (Chương 12.)
</details>

---

## 18. Tài nguyên & lộ trình tự học CS162

### 18.1. Lộ trình 14 tuần (song song với tài liệu này + [`OS-Exercises.md`](OS-Exercises.md))

| Tuần | Bài giảng CS162 | Chương | Làm bài |
| :--- | :--- | :--- | :--- |
| 1 | L1–2 | 1 | A0 môi trường, A1 công cụ, P0 Pregame |
| 2 | L3–4 | 2 | A2 List, A3 fork/exec |
| 3 | L4–6 | 3 | A4 Shell |
| 4 | L6–7 | 4 | A5 race lab, bắt đầu P1 User Programs |
| 5 | L7–9 | 5, 6 | A6 lock tự cài, A7 monitor; tiếp P1 |
| 6 | L13 + bài đọc | 7 | A8 deadlock & Banker; hoàn tất P1 |
| 7 | L10–12 | 8 | A9 bài tính scheduling, A10 simulator; bắt đầu P2 Threads |
| 8 | — | 3, 6, 12 | A11 HTTP server + thread pool; tiếp P2 |
| 9 | L14–15 | 9, 10 | A12 bài tính địa chỉ, A13 malloc; hoàn tất P2 |
| 10 | L16–17 | 11 | A14 page replacement, A15 quan sát VM trên Linux/JVM |
| 11 | L18–20 | 12 | A16 queueing & I/O; bắt đầu P3 File Systems |
| 12 | L20–23 | 13, 14 | A17 FS bài tính, A18 crash consistency; tiếp P3 |
| 13 | L24–25 | 15 | A19 MapReduce qua RPC; hoàn tất P3 |
| 14 | L21, 26–27 | 16 | A20 KV store + Raft (hoặc SystemDesign A13), ôn §17 |

### 18.2. Tài nguyên

- **Khoá học:** [CS162 — cs162.org](https://cs162.org) (lịch, slide, discussion worksheet, homework/project spec); video bài giảng các kỳ trước trên YouTube/archive.org (README dự án này có link ở mục *Processes and Threads*).
- **Sách chính:** Anderson & Dahlin, *Operating Systems: Principles and Practice* (2nd ed.).
- **Sách miễn phí, rất hợp tự học:** Arpaci-Dusseau, [*Operating Systems: Three Easy Pieces*](https://pages.cs.wisc.edu/~remzi/OSTEP/) (OSTEP) — mỗi chương có homework mô phỏng bằng Python.
- **OS giáo dục mã nguồn mở:** [Pintos (Stanford)](https://web.stanford.edu/class/cs140/projects/pintos/pintos.html) — cùng nền với project CS162; [xv6 + labs của MIT 6.1810](https://pdos.csail.mit.edu/6.1810/).
- **Linux thực chiến:** Brendan Gregg, *Systems Performance* (2nd ed.); `man 2` (syscall), `man 7 signal/pipe/epoll`; [LWN.net](https://lwn.net) cho các thay đổi kernel (EEVDF, MGLRU, io_uring).
- **Bài báo kinh điển đọc kèm:** End-to-End Arguments in System Design (Saltzer et al.); A Fast File System for UNIX (McKusick et al.); In Search of an Understandable Consensus Algorithm (Raft); Chord (Stoica et al.).
