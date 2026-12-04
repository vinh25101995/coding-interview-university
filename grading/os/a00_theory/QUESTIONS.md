# OS — Câu hỏi trắc nghiệm ôn lý thuyết (theo OS.md)

Điền một chữ cái (A/B/C/D) vào `answers.txt`. Làm **không mở tài liệu**, chấm, rồi đọc lại mục ghi trong ngoặc cho những câu sai. Làm lại sau 3 ngày và 1 tuần.

**q01** (§1) Cơ chế nào bảo đảm kernel lấy lại được CPU từ một chương trình đang chạy vòng lặp vô hạn không gọi syscall?
A. Ngắt timer · B. DMA · C. Lệnh `syscall` · D. Page fault

**q02** (§1) Điều nào KHÔNG làm CPU chuyển từ user mode sang kernel mode?
A. Gọi `read()` · B. Gọi một hàm trong thư viện C chỉ thao tác trên bộ nhớ (`strlen`) · C. Ngắt từ card mạng · D. Chia cho 0

**q03** (§2) Vì sao Unix tách `fork()` và `exec()` thành hai lời gọi?
A. Để `fork` nhanh hơn · B. Để tránh zombie · C. Để process con có thể đổi fd/thư mục/quyền giữa hai bước (redirect, pipe) · D. Vì phần cứng yêu cầu

**q04** (§2) Process con đã `exit` nhưng cha chưa `wait` ở trạng thái gì?
A. Zombie · B. Daemon · C. Blocked · D. Orphan

**q05** (§3) Sau `fork()`, cha và con cùng ghi vào một fd đã mở trước đó. Điều gì đúng?
A. Con không ghi được · B. Mỗi bên có offset riêng · C. Hai bên chia sẻ offset vì cùng trỏ một open file description · D. Ghi của con ghi đè ghi của cha

**q06** (§3) `cat file | wc -l` bị treo mãi. Nguyên nhân hay gặp nhất khi tự viết shell?
A. Còn một process giữ đầu GHI của pipe chưa đóng nên `wc` không thấy EOF · B. Quên `wait` · C. Pipe đầy · D. `cat` không tìm thấy file

**q07** (§4) Hai thread cùng chạy `count++` 1 triệu lần. Giá trị cuối nhỏ nhất có thể là:
A. 1 · B. 0 · C. 1 000 000 · D. 2

**q08** (§5) Vì sao tắt ngắt KHÔNG đủ để làm lock trên máy nhiều CPU?
A. User mode được phép tắt ngắt · B. Tắt ngắt quá chậm · C. Chỉ tắt ngắt trên CPU hiện tại, CPU khác vẫn chạy song song · D. Ngắt timer không thể tắt

**q09** (§5) Ưu điểm chính của futex so với mutex luôn gọi syscall:
A. Không tranh chấp thì không cần vào kernel · B. Công bằng tuyệt đối · C. Không cần lệnh nguyên tử · D. Không bao giờ ngủ

**q10** (§6) Vì sao phải viết `while (!cond) wait(&cv, &lock);` thay vì `if`?
A. Mesa semantics + spurious wakeup: khi được chạy lại điều kiện có thể đã sai · B. Để tăng hiệu năng · C. Để tránh deadlock · D. Hoare semantics

**q11** (§6) Hàm `wait(cv, lock)` phải thả lock và ngủ một cách nguyên tử để tránh:
A. Priority inversion · B. Lost wakeup · C. Starvation · D. Convoy effect

**q12** (§7) Cách phòng deadlock thực tế nhất khi một thao tác phải khoá nhiều đối tượng:
A. Banker's algorithm · B. Dùng spinlock · C. Tắt preemption · D. Khoá theo một thứ tự toàn cục cố định

**q13** (§8) Chính sách tối ưu average completion time khi biết trước độ dài job:
A. SRTF · B. FCFS · C. Lottery · D. Round robin

**q14** (§8) Thread ưu tiên cao chờ lock do thread ưu tiên thấp giữ, trong khi thread ưu tiên trung bình chiếm CPU. Đây là:
A. Thrashing · B. Convoy effect · C. Priority inversion · D. Starvation do MLFQ

**q15** (§8) Container có CPU limit 0.5 bị p99 tăng vọt dù máy còn rảnh. Nguyên nhân:
A. CFS bandwidth throttling: hết quota trong chu kỳ phải chờ chu kỳ sau · B. Thiếu RAM · C. Ngắt mạng · D. Page fault

**q16** (§9) Page table nhiều tầng giải quyết vấn đề gì của page table phẳng?
A. Phân mảnh ngoài · B. Bảo vệ bộ nhớ · C. Tốn bộ nhớ cho vùng địa chỉ không dùng · D. Tốc độ dịch địa chỉ

**q17** (§9) VSZ của process Java 30GB nhưng RSS 1.2GB. Điều gì đúng?
A. Máy đang swap 28.8GB · B. Lỗi của `ps` · C. Đang rò bộ nhớ 30GB · D. VSZ là dải địa chỉ ảo đã ánh xạ, RSS mới là trang đang nằm trong RAM

**q18** (§10) False sharing là:
A. Hai thread dùng chung một biến · B. Hai thread ghi hai biến khác nhau nằm trên cùng một cache line · C. Hai process chia sẻ trang COW · D. TLB chứa entry sai

**q19** (§11) Thuật toán thay trang có Bélády's anomaly:
A. FIFO · B. LRU · C. OPT · D. LRU-K

**q20** (§11) Clock (second chance) xấp xỉ thuật toán nào bằng một bit phần cứng?
A. FIFO · B. Random · C. OPT · D. LRU

**q21** (§12) Server có utilization 95%. Theo M/M/1, thời gian chờ trong hàng so với lúc 50%:
A. Gần như không đổi · B. Giảm đi · C. Gấp khoảng 2 lần · D. Gấp khoảng 19 lần

**q22** (§13) Xoá file log 50GB bằng `rm` nhưng `df` vẫn báo đầy. Lý do:
A. Cần `fsync` · B. Hard link bị hỏng · C. Process khác vẫn đang mở file; inode chỉ giải phóng khi fd cuối cùng đóng · D. Journal chưa ghi

**q23** (§14) Cách ghi đè file cấu hình an toàn khi có thể mất điện:
A. Ghi file tạm → `fsync` → `rename` → `fsync` thư mục · B. `write` rồi `flush()` · C. `open(O_TRUNC)` rồi `write` · D. Ghi hai lần

**q24** (§15) Nhược điểm cốt lõi của 2PC:
A. Blocking: participant đã prepared phải chờ khi coordinator chết · B. Không nguyên tử · C. Không chịu được mất gói · D. Cần đồng hồ đồng bộ
