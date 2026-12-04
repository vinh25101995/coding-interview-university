# Database — Câu hỏi trắc nghiệm ôn lý thuyết (theo Database.md)

Điền một chữ cái (A/B/C/D) vào `answers.txt`. Làm không mở tài liệu; câu sai thì đọc lại mục trong ngoặc. Làm lại sau 3 ngày và 1 tuần.

**q01** (§1.2) Vì sao không dùng được alias của SELECT trong WHERE?
A. Đây là lỗi của PostgreSQL · B. Alias chỉ dùng được trong JOIN · C. WHERE được xử lý trước SELECT theo thứ tự logic · D. Do optimizer bỏ alias

**q02** (§1.3) `WHERE id NOT IN (SELECT dept_id FROM emp)` trả 0 dòng dù có phòng rỗng. Nguyên nhân:
A. Thiếu index · B. Subquery có NULL nên mọi so sánh NOT IN thành UNKNOWN · C. NOT IN không hỗ trợ subquery · D. Do kiểu dữ liệu khác nhau

**q03** (§1.5) Lương 5000, 4000, 4000, 3000. RANK() và DENSE_RANK() của 3000 lần lượt là:
A. 3 và 3 · B. 4 và 3 · C. 4 và 4 · D. 3 và 4

**q04** (§2) Bảng phẳng lưu tên khách trên mọi dòng đơn hàng; đổi tên khách phải sửa nhiều dòng. Đây là:
A. Insert anomaly · B. Delete anomaly · C. Phantom read · D. Update anomaly

**q05** (§3.4) Vai trò của slot array trong slotted page:
A. Lưu dữ liệu tuple · B. Nén dữ liệu · C. Cho phép dời tuple trong trang mà record id (page, slot) không đổi · D. Lưu index

**q06** (§3.2) Lý do chính DBMS không dựa vào `mmap` của OS để quản lý trang:
A. DBMS cần kiểm soát thứ tự ghi trang xuống đĩa (WAL) và chính sách đuổi trang · B. mmap không hỗ trợ file lớn · C. mmap chậm hơn read · D. mmap không chạy trên Linux

**q07** (§4) So với B+Tree, LSM-tree thường:
A. Ghi nhanh hơn, đọc point lookup chậm hơn · B. Không cần compaction · C. Đọc nhanh hơn, ghi chậm hơn · D. Nhanh hơn ở mọi thao tác

**q08** (§5.2) Một lần full scan làm buffer pool LRU mất hết trang nóng. Hiện tượng này là:
A. Thrashing · B. Sequential flooding · C. Write amplification · D. Phantom

**q09** (§6) Truy vấn `SELECT sum(price) FROM sales` trên 1 tỷ dòng, 30 cột. Kiểu lưu trữ phù hợp:
A. Row store (NSM) · B. Column store (DSM) · C. Hash index · D. Slotted page

**q10** (§7.3) Extendible hashing khi một bucket đầy:
A. Chỉ tách bucket đó, có thể nhân đôi directory · B. Chuyển sang open addressing · C. Từ chối chèn · D. Rehash toàn bộ bảng

**q11** (§8) Vì sao B+Tree chỉ cần 3–4 I/O cho hàng trăm triệu dòng?
A. Mọi node nằm trong RAM · B. Dữ liệu được nén · C. Dùng hash · D. Fan-out lớn (hàng trăm con mỗi node) nên cây rất thấp

**q12** (§9.1) Bloom filter trả lời "không có" thì:
A. Phụ thuộc số hàm băm · B. Có thể sai · C. Cần kiểm tra lại trên đĩa · D. Chắc chắn không có

**q13** (§10) Khác biệt giữa lock và latch:
A. Latch có deadlock detection · B. Không khác · C. Lock chỉ dùng cho index · D. Lock bảo vệ nội dung logic trong suốt transaction; latch bảo vệ cấu trúc dữ liệu trong bộ nhớ trong thời gian rất ngắn

**q14** (§11) PostgreSQL báo `Sort Method: external merge Disk`. Tăng tham số nào để sort trong RAM?
A. wal_buffers · B. work_mem · C. max_connections · D. shared_buffers

**q15** (§12) Join 2 bảng lớn không có index, điều kiện bằng nhau. Optimizer thường chọn:
A. Nested loop · B. Hash join · C. Cartesian product · D. Index nested loop

**q16** (§13) Trong iterator (Volcano) model, operator nào là pipeline breaker?
A. Sort · B. Limit · C. Project · D. Filter

**q17** (§15) Ước lượng số dòng (rows=) lệch thực tế 1000 lần. Việc nên làm đầu tiên:
A. Đổi isolation level · B. Chạy ANALYZE / kiểm tra thống kê, extended statistics cho cột tương quan · C. Thêm index · D. Tăng work_mem

**q18** (§16) Ở REPEATABLE READ của PostgreSQL (snapshot isolation), anomaly nào VẪN có thể xảy ra?
A. Lost update không lỗi · B. Non-repeatable read · C. Write skew · D. Dirty read

**q19** (§16.2) Trong MVCC của PostgreSQL, UPDATE một dòng thực chất là:
A. Ghi vào undo log rồi ghi đè · B. Xoá rồi chèn ở trang khác bắt buộc · C. Tạo phiên bản tuple mới, đánh dấu xmax cho bản cũ · D. Ghi đè tại chỗ

**q20** (§17) Quy tắc write-ahead logging:
A. Log của một thay đổi phải bền vững trước khi trang dữ liệu tương ứng được ghi xuống đĩa · B. Ghi trang dữ liệu trước, log sau · C. Log và dữ liệu ghi cùng lúc · D. Chỉ ghi log khi commit

**q21** (§18) Vì sao CLR (compensation log record) không bao giờ cần undo?
A. CLR không được ghi xuống đĩa · B. CLR là checkpoint · C. CLR chỉ dùng cho index · D. CLR chỉ chứa thông tin redo và trỏ undoNextLSN, nên undo không lặp lại khi crash giữa chừng

**q22** (§19.6) Nhược điểm cốt lõi của two-phase commit:
A. Cần quorum đa số · B. Không chịu được mất gói · C. Blocking khi coordinator chết sau khi participant đã prepared · D. Không nguyên tử

**q23** (§20.4) Vì sao keyset pagination nhanh hơn OFFSET ở trang sâu?
A. Keyset không cần index · B. OFFSET vẫn phải đọc và bỏ qua mọi dòng trước đó; keyset dùng index để nhảy thẳng tới vị trí · C. Dùng cache · D. OFFSET không dùng được ORDER BY

**q24** (§20.7) Một transaction "idle in transaction" để mở hàng giờ trên PostgreSQL gây ra:
A. Không ảnh hưởng gì · B. VACUUM không dọn được dead tuple mới hơn snapshot của nó → bloat, chậm dần · C. Mất dữ liệu đã commit · D. Deadlock ngay lập tức
