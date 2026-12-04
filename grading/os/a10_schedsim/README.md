# OS A10 — Giao kèo vào/ra của scheduler simulator

Viết simulator bằng ngôn ngữ bất kỳ, ghi lệnh chạy vào `cmd.txt`. Grader gửi **một JSON qua stdin** cho mỗi test:

```json
{"policy": "rr", "quantum": 4,
 "jobs": [{"id": "P1", "arrival": 0, "burst": 8}, {"id": "P2", "arrival": 1, "burst": 4}]}
```

`policy` ∈ `fcfs`, `sjf`, `srtf`, `rr` (`quantum` chỉ có với `rr`). Thời gian là số nguyên, chi phí context switch = 0.

Simulator in ra **một JSON**:

```json
{"gantt": [["P1", 0, 4], ["P2", 4, 8], ["IDLE", 8, 10]],
 "avg_waiting": 11.75, "avg_turnaround": 18.25, "avg_response": 4.5}
```

- `gantt`: các đoạn liên tục [id, bắt đầu, kết thúc], gộp các đoạn liền nhau của cùng một job; CPU rảnh ghi `"IDLE"`.
- waiting = turnaround − burst; turnaround = hoàn thành − arrival; response = lần chạy đầu − arrival.

**Quy tắc phá hoà (bắt buộc để chấm tự động):**

| Policy | Quy tắc |
| :--- | :--- |
| `fcfs` | Theo arrival, rồi theo thứ tự xuất hiện trong `jobs` |
| `sjf` (không preempt) | Trong các job đã đến: burst nhỏ nhất → arrival sớm hơn → thứ tự trong `jobs` |
| `srtf` | Xét lại mỗi đơn vị thời gian: remaining nhỏ nhất → arrival sớm hơn → thứ tự trong `jobs` |
| `rr` | Hàng đợi FIFO; job đến tại thời điểm t được xếp vào hàng **trước** job vừa hết quantum tại t; job đến cùng lúc theo thứ tự trong `jobs` |

MLFQ và stride là phần mở rộng — tự kiểm bằng thí nghiệm trong đề, không chấm tự động.
