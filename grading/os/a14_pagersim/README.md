# OS A14 — Giao kèo vào/ra của page replacement simulator

Ghi lệnh chạy vào `cmd.txt`. Mỗi test, grader gửi qua stdin:

```json
{"algorithm": "clock", "frames": 3, "refs": ["A", "B", "C", "A", "B", "D"]}
```

`algorithm` ∈ `fifo`, `lru`, `opt`, `clock`. Simulator in ra `{"faults": 7, "evicted": ["A", "B", ...]}`
(`evicted`: trang bị đuổi theo thứ tự).

Quy ước để chấm được:

- Bộ nhớ ban đầu rỗng; nạp vào frame trống trước khi đuổi.
- `opt`: đuổi trang được dùng lại xa nhất trong tương lai; nhiều trang không bao giờ dùng lại → đuổi trang nạp **sớm nhất** trong số đó.
- `clock`: các frame xếp vòng theo thứ tự nạp lần đầu (frame 0, 1, 2…); kim bắt đầu ở frame 0; trang **mới nạp có ref bit = 1**; hit đặt ref bit = 1.
  Khi cần đuổi: tại kim, ref = 1 → xoá về 0 và tiến kim; ref = 0 → thay trang ở frame đó (trang mới có ref = 1) rồi tiến kim sang frame kế.
