# Bài tập thực hành — Database

Bài tập đi kèm [`Database.md`](Database.md). Quy ước chung (🎯 📝 ✅ 💡 🧠 🚀, độ khó ⭐) xem [`Labs-OrderLab.md`](Labs-OrderLab.md#-quy-ước-chung-cho-mọi-bài).

- **Phần A** — mini project theo từng chương. Có hai loại: 🔬 **thí nghiệm** trên PostgreSQL/MySQL thật, và 🛠 **tự cài đặt** cấu trúc bên trong DBMS (Java hoặc ngôn ngữ bạn thích). Tự cài đặt là cách nhanh nhất để hiểu vì sao DB hành xử như vậy.
- **Phần B** — mốc M1–M4 của lab xuyên suốt `order-lab`.

**Môi trường chung:**

```bash
docker run -d --name pg -e POSTGRES_PASSWORD=pg -p 5432:5432 postgres:16 \
  -c shared_preload_libraries=pg_stat_statements
docker run -d --name my -e MYSQL_ROOT_PASSWORD=my -p 3306:3306 mysql:8.4
docker exec -it pg psql -U postgres     # extension: pageinspect, pg_buffercache, pg_stat_statements, pgvector (image pgvector/pgvector:pg16)
```

Mini DBMS tự viết (bài A3, A4, A5, A7, A8, A11–A13, A17) gom vào một repo `toydb/` — cuối phần A bạn có một "DB đồ chơi" chạy được.

## 🧪 Chấm điểm tự động

Thư mục [`grading/`](grading/README.md) có grader cho các bài đánh dấu 🧪 bên dưới. Chạy từ thư mục gốc repo:

```bash
python3 grading/grade.py            # liệt kê bài có grader
python3 grading/grade.py db a01     # chấm một bài
python3 grading/grade.py db         # chấm toàn bộ Database
```

| Loại | Bài | Cần |
| :--- | :--- | :--- |
| Trắc nghiệm lý thuyết 24 câu (§1–§20) | `db a00` | Python 3.8+ |
| SQL trên 3 bộ dữ liệu (1 công khai, 2 ẩn) | `db a01` | PostgreSQL + `pip install "psycopg[binary]"` |
| Cài đặt internals bằng Java (toydb) | `db a03 a04 a05 a07 a08 a09 a10 a11 a12 a13` | JDK 17+ (không cần Maven) |
| Dự đoán isolation → chạy thật | `db a16` | PostgreSQL |
| Bài tính | `db a18` | — |
| Acceptance test cho `order-lab` | `db m3` | order-service + PostgreSQL đang chạy |

Bài không có 🧪 (thí nghiệm đo đạc, thiết kế, mock interview) tự đánh giá theo ✅ Tiêu chí đạt. Lịch sử điểm ghi vào `grading/scores.csv`.

### Bảng tiến độ

| # | Bài | Chương | Loại | Độ khó | Xong |
|---|---|---|---|---|---|
| A1 | 10 bài SQL kinh điển có chấm tự động | §1 | 🔬 | ⭐⭐ | ☐ |
| A2 | Chuẩn hoá một bảng "Excel" | §2 | 🔬 | ⭐ | ☐ |
| A3 | Slotted page + soi page thật của Postgres | §3 | 🛠🔬 | ⭐⭐ | ☐ |
| A4 | Mini LSM-tree KV store | §4 | 🛠 | ⭐⭐⭐ | ☐ |
| A5 | Buffer pool: LRU vs Clock vs LRU-K | §5 | 🛠 | ⭐⭐ | ☐ |
| A6 | Row store vs column store | §6 | 🔬 | ⭐ | ☐ |
| A7 | Extendible hashing | §7 | 🛠 | ⭐⭐ | ☐ |
| A8 | B+Tree có property test | §8 | 🛠 | ⭐⭐⭐ | ☐ |
| A9 | Bloom filter, full-text, vector index | §9 | 🛠🔬 | ⭐⭐ | ☐ |
| A10 | Latch: từ global lock đến crabbing | §10 | 🛠 | ⭐⭐⭐ | ☐ |
| A11 | External merge sort + `work_mem` | §11 | 🛠🔬 | ⭐⭐ | ☐ |
| A12 | Ba thuật toán join | §12 | 🛠🔬 | ⭐⭐ | ☐ |
| A13 | Volcano query engine | §13 | 🛠 | ⭐⭐⭐ | ☐ |
| A14 | Parallel query | §14 | 🔬 | ⭐ | ☐ |
| A15 | Làm optimizer chọn sai — rồi sửa | §15 | 🔬 | ⭐⭐ | ☐ |
| A16 | Phòng thí nghiệm isolation anomaly | §16 | 🔬 | ⭐⭐ | ☐ |
| A17 | WAL + crash test bằng `kill -9` | §17 | 🛠🔬 | ⭐⭐ | ☐ |
| A18 | ARIES bằng tay | §18 | ✍️ | ⭐ | ☐ |
| A19 | Replication, sharding, 2PC | §19 | 🔬 | ⭐⭐⭐ | ☐ |
| A20 | InnoDB locking, VACUUM, slow query | §20 | 🔬 | ⭐⭐ | ☐ |
| A21 | Mock interview tự ghi âm | §21 | ✍️ | ⭐ | ☐ |
| M1–M4 | Mốc `order-lab` | §1–2, 8, 15–16, 20 | | | ☐ |

---

# Phần A — Bài tập theo chương

## A1 — 10 bài SQL kinh điển có chấm tự động ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a01` · nộp bài: `grading/database/a01_sql/answers/qNN.sql`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §1.2–1.6. Thứ tự thực thi logic, JOIN & NULL, CTE đệ quy, window function.

📝 **Đề bài:** tạo schema và seed nhỏ sau, viết mỗi query vào `grading/database/a01_sql/answers/q01.sql` … `q10.sql` (mỗi file đã ghi sẵn thứ tự cột kết quả mà grader chờ).

```sql
CREATE TABLE dept(id int PRIMARY KEY, name text);
CREATE TABLE emp(id int PRIMARY KEY, name text, dept_id int REFERENCES dept, manager_id int REFERENCES emp, salary int, hired date);
CREATE TABLE login(user_id int, day date);
INSERT INTO dept VALUES (1,'Eng'),(2,'Sales'),(3,'Empty');
INSERT INTO emp VALUES
 (1,'An',1,NULL,5000,'2020-01-01'),(2,'Bình',1,1,4000,'2021-03-01'),(3,'Chi',1,1,4000,'2021-06-01'),
 (4,'Dũng',2,1,3000,'2022-01-01'),(5,'Em',2,4,3500,'2022-05-01'),(6,'Giang',NULL,4,2000,'2023-01-01');
INSERT INTO login VALUES (1,'2024-01-01'),(1,'2024-01-02'),(1,'2024-01-03'),(1,'2024-01-05'),
 (2,'2024-01-01'),(2,'2024-01-03'),(2,'2024-01-04');
```

1. Lương cao thứ 2 (khác biệt) của công ty; trả `NULL` nếu không có.
2. Top 2 mức lương mỗi phòng, **tính cả đồng hạng** (Bình và Chi cùng 4000); chỉ xét nhân viên có phòng.
3. Phòng không có nhân viên nào — viết bằng 3 cách: `LEFT JOIN … IS NULL`, `NOT EXISTS`, `NOT IN (SELECT dept_id FROM emp)`. Cách `NOT IN` trả **0 dòng** dù phòng `Empty` rỗng — giải thích (gợi ý: Giang có `dept_id = NULL`). Nộp cho grader một cách đúng.
4. Nhân viên lương cao hơn quản lý trực tiếp.
5. Cây tổ chức từ mọi gốc (`manager_id IS NULL`, ở đây là An): mỗi người kèm `level` (gốc = 0) và đường dẫn `An > Dũng > Em` (recursive CTE).
6. Tổng lương luỹ kế theo `hired` trong từng phòng (running total; `dept_id = NULL` là một nhóm riêng).
7. Chuỗi ngày đăng nhập liên tiếp dài nhất của mỗi user (gaps & islands).
8. Pivot: **mọi** phòng (kể cả phòng rỗng) một dòng, cột `y2020, y2021, y2022, y2023` = số người vào làm năm đó.
9. Câu `DELETE` xoá dòng trùng trong bảng `login`, giữ 1 (grader tự chèn dòng trùng trước khi chạy lệnh của bạn).
10. Phần trăm lương của mỗi người so với tổng phòng, làm tròn 1 chữ số.

✅ **Tiêu chí đạt:**

- Tự tính kết quả **bằng tay trên giấy trước**, rồi mới chạy `python3 grading/grade.py db a01`. Grader chạy mỗi query trên bộ dữ liệu công khai (đúng như trên) **và 2 bộ ẩn** (đồng hạng, nhiều cấp quản lý, phòng rỗng, NULL) — đạt 30/30.
- Q3: giải thích được tại sao `NOT IN` trả 0 dòng khi subquery có `NULL` (logic 3 giá trị).
- Q2: chỉ ra khác biệt `ROW_NUMBER` / `RANK` / `DENSE_RANK` trên đúng dữ liệu này.

<details>
<summary>💡 Gợi ý</summary>

- Q7: `day - (ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY day))::int` là hằng số trong một "đảo".
- Q8: `count(e.id) FILTER (WHERE extract(year FROM e.hired) = 2020)` sau `dept LEFT JOIN emp e` — dùng `count(*)` thì phòng rỗng bị đếm thành 1.
- Q9: dùng `ctid` trong Postgres, hoặc `ROW_NUMBER()` rồi `DELETE … WHERE ctid IN (…)`.
</details>

🧠 Vì sao không dùng được alias của `SELECT` trong `WHERE` nhưng dùng được trong `ORDER BY`? `COUNT(*)` vs `COUNT(col)` khác nhau thế nào trên Q3?

🚀 Giải lại 10 bài trên MySQL 8; ghi chỗ cú pháp/kết quả khác.

---

## A2 — Chuẩn hoá một bảng "Excel" ⭐

🎯 §2.1–2.3. Nhận ra dị thường, tách bảng đến 3NF/BCNF, biết khi nào phá chuẩn.

📝 **Đề bài:** bảng phẳng do phòng kinh doanh gửi:

```
order_id | order_date | customer_email | customer_name | customer_city | product_sku | product_name | unit_price | qty | salesman | salesman_phone
```

1. Liệt kê **phụ thuộc hàm** (FD) bạn suy ra được.
2. Viết 3 câu SQL minh hoạ 3 dị thường: insert (không thêm được sản phẩm chưa ai mua), update (đổi tên khách phải sửa N dòng — sửa sót 1 dòng thì sao?), delete (xoá đơn cuối cùng làm mất thông tin salesman).
3. Thiết kế schema 3NF, migrate dữ liệu cũ bằng `INSERT … SELECT DISTINCT`.
4. Quyết định có giữ `unit_price` trong `order_items` không — đây là chuẩn hoá hay phá chuẩn?

✅ **Tiêu chí đạt:** script tạo bảng phẳng với 50 dòng, script migrate; query "tổng doanh thu theo salesman" ra cùng kết quả trên cả hai schema; 3 dị thường được chứng minh bằng output thật.

🧠 `unit_price` trong `order_items` là "lịch sử giá tại thời điểm mua" — vì sao nó **không** vi phạm 3NF dù trông giống dữ liệu lặp?

---

## A3 — Slotted page + soi page thật của Postgres ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a03` · nộp bài: `grading/database/toydb/src/main/java/toydb/page/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §3.3–3.5. Page header, slot array, tuple header; vì sao xoá không làm file nhỏ lại.

📝 **Đề bài:**

**Phần 🛠:** cài đặt `SlottedPage` 4096 byte trên `byte[]`/`ByteBuffer`:

```java
interface SlottedPage {
    int insert(byte[] tuple);     // trả slotId, -1 nếu hết chỗ
    byte[] get(int slotId);       // null nếu đã xoá
    boolean delete(int slotId);   // chỉ đánh dấu, KHÔNG dời dữ liệu
    void compact();               // dồn tuple, giữ nguyên slotId
    int freeSpace();
}
```

Layout: header (số slot, offset đầu vùng free) → slot array lớn dần từ đầu → tuple lớn dần từ cuối.

**Phần 🔬:**

```sql
CREATE EXTENSION pageinspect;
CREATE TABLE t(id int, v text);
INSERT INTO t SELECT g, repeat('x', 100) FROM generate_series(1, 100) g;
SELECT lp, lp_off, lp_len, t_xmin, t_xmax, t_ctid FROM heap_page_items(get_raw_page('t', 0));
UPDATE t SET v = 'y' WHERE id = 1;   -- xem lại: tuple cũ còn không? t_ctid trỏ đi đâu?
DELETE FROM t WHERE id <= 50; VACUUM t; -- xem lại lp_flags
```

✅ **Tiêu chí đạt:**

- Unit test: insert đến khi đầy; xoá 1 tuple giữa; `compact()` → `get()` mọi slot còn lại trả đúng dữ liệu, `freeSpace()` tăng đúng bằng kích thước tuple đã xoá.
- `NOTES.md` có bảng trước/sau `UPDATE`, `DELETE`, `VACUUM` lấy từ `heap_page_items`, giải thích được `t_ctid` và tại sao `pg_relation_size('t')` không giảm sau `VACUUM` (chỉ `VACUUM FULL` mới giảm).

🧠 Vì sao slot array cần thiết thay vì để index trỏ thẳng tới offset byte? Postgres có 1 page = bao nhiêu KB?

---

## A4 — Mini LSM-tree KV store ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a04` · nộp bài: `grading/database/toydb/src/main/java/toydb/lsm/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §4. Memtable, SSTable, compaction, write/read/space amplification.

📝 **Đề bài:** `toydb-lsm` với API `put(k,v)`, `get(k)`, `delete(k)` (tombstone), `scan(from,to)`:

1. Memtable = `TreeMap` (hoặc `ConcurrentSkipListMap`). Mọi `put` ghi **WAL** trước (append + `fsync` tuỳ chọn).
2. Memtable > 4MB → flush thành SSTable bất biến: block dữ liệu sắp xếp + sparse index + footer.
3. `get`: memtable → SSTable mới → cũ. Thêm Bloom filter mỗi SSTable (dùng lại A9).
4. Compaction: khi có ≥ 4 SSTable ở L0, merge thành 1 (k-way merge), bỏ bản cũ và tombstone.
5. Khởi động lại: đọc lại WAL để dựng memtable.

✅ **Tiêu chí đạt:**

- Property test: chuỗi 100k thao tác ngẫu nhiên, so sánh với `HashMap` tham chiếu → luôn khớp, kể cả sau restart.
- Bảng số đo: ghi 1 triệu key ngẫu nhiên → write amplification = (byte ghi xuống đĩa) / (byte user ghi). So sánh có/không Bloom filter: số SSTable phải đọc trung bình cho `get` key **không tồn tại**.

<details>
<summary>💡 Gợi ý</summary>

- Đếm byte ghi bằng một wrapper quanh `FileChannel`.
- Tombstone phải được giữ cho đến khi compaction tới tầng thấp nhất, nếu không key cũ "sống lại".
</details>

🧠 Vì sao LSM ghi nhanh hơn B+Tree nhưng đọc point lookup chậm hơn? Compaction gây ra vấn đề gì cho p99?

🚀 Leveled compaction (L0, L1 ×10, L2 ×100); so sánh write amplification với tiered.

---

## A5 — Buffer pool: LRU vs Clock vs LRU-K ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a05` · nộp bài: `grading/database/toydb/src/main/java/toydb/buffer/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §5. Page table, pin count, dirty flag, replacement policy, sequential flooding.

📝 **Đề bài:** `BufferPool(int frames, DiskManager disk)` với `fetchPage(id)`, `unpinPage(id, dirty)`, `flushAll()`. Viết 3 `Replacer`: LRU, Clock, LRU-2. Chạy 3 workload trên pool 100 frame, 10.000 page:

- W1: Zipf (80% truy cập vào 20% page).
- W2: W1 xen kẽ một lần **full scan** 10.000 page mỗi 1000 truy cập.
- W3: vòng lặp tuần tự 0..149 lặp lại.

✅ **Tiêu chí đạt:**

- Test: page đang pin không bao giờ bị evict; evict page dirty phải ghi xuống disk trước.
- Bảng hit rate 3 policy × 3 workload. Giải thích vì sao LRU sụp ở W2/W3 và LRU-2 thì không.
- 🔬 Postgres: `CREATE EXTENSION pg_buffercache;` chạy `SELECT count(*)` trên bảng lớn hơn `shared_buffers`, kiểm tra bảng đó chiếm bao nhiêu buffer — giải thích bằng "ring buffer" cho seq scan.

🧠 Vì sao DBMS không để OS page cache lo việc này (§3.2 `mmap`)?

---

## A6 — Row store vs column store ⭐

🎯 §6. Khi nào cột thắng, nén RLE/dictionary.

📝 **Đề bài:** sinh 20 triệu dòng `sales(id, ts, store_id, product_id, qty, price)`. Nạp vào Postgres và **DuckDB** (`pip install duckdb`, file Parquet). Chạy:

1. `SELECT store_id, sum(qty*price) FROM sales GROUP BY 1` (phân tích).
2. `SELECT * FROM sales WHERE id = 12345678` (point lookup).

✅ **Tiêu chí đạt:** bảng thời gian 2 query × 2 hệ thống; kích thước trên đĩa (Postgres `pg_total_relation_size`, Parquet file size); giải thích kết quả bằng số byte phải đọc. Tự viết hàm RLE + dictionary encoding cho cột `store_id` (sort trước và không sort) và báo tỉ lệ nén.

🧠 Vì sao sort theo `store_id` làm RLE tốt hơn hẳn? OLTP đơn hàng của bạn nên dùng loại nào?

---

## A7 — Extendible hashing ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a07` · nộp bài: `grading/database/toydb/src/main/java/toydb/hash/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §7.3. Directory, global/local depth, split bucket.

📝 **Đề bài:** `ExtendibleHashTable<K,V>` bucket size 4. In trạng thái directory sau mỗi lần split. Sau đó cài **linear hashing** và so sánh.

✅ **Tiêu chí đạt:** chèn 1..64 → in số bucket, global depth; test xoá/tra cứu khớp `HashMap`; chèn 1000 key có cùng 8 bit thấp → quan sát directory phình — giải thích vì sao hàm hash tốt quan trọng.

🧠 Vì sao khi split chỉ 1 bucket bị chia mà không phải rehash toàn bộ như `HashMap` của Java?

---

## A8 — B+Tree có property test ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a08` · nộp bài: `grading/database/toydb/src/main/java/toydb/btree/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §8. Insert + split, search, range scan qua leaf chain, delete + merge/redistribute.

📝 **Đề bài:** `BPlusTree<K extends Comparable<K>, V>` với `order` tham số hoá:

- `insert`, `search`, `rangeScan(from, to)` (đi theo con trỏ `next` giữa các leaf), `delete` (có merge/borrow).
- Hàm `checkInvariants()`: mọi leaf cùng độ sâu, mỗi node (trừ root) có ≥ ⌈order/2⌉ − 1 key, key trong node tăng dần, khoá phân tách đúng.
- `toDot()` xuất Graphviz để nhìn cây.

✅ **Tiêu chí đạt:**

- Property test (jqwik hoặc vòng lặp seed ngẫu nhiên): 10.000 thao tác insert/delete xen kẽ; sau **mỗi** thao tác `checkInvariants()` đúng và kết quả khớp `TreeMap`.
- Bảng: chiều cao cây với 1 triệu key ở `order` = 4, 64, 256. So sánh với công thức log<sub>fanout</sub>(N) trong lý thuyết.

🧠 Vì sao B+Tree chỉ cần 3–4 lần I/O cho hàng trăm triệu dòng? Clustered vs secondary index trong InnoDB khác gì về leaf?

🚀 Bulk loading từ dữ liệu đã sort (nhanh hơn insert từng key bao nhiêu lần?).

---

## A9 — Bloom filter, full-text, vector index ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a09` · nộp bài: `grading/database/toydb/src/main/java/toydb/bloom/` (phần 1; phần 2–3 tự đánh giá). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §9.1, 9.4, 9.5.

📝 **Đề bài:**

1. 🛠 `BloomFilter(n, p)` tự tính `m` và `k`. Chèn 1 triệu key, thử 1 triệu key khác → đo tỉ lệ false positive thực tế so với `p` lý thuyết ở p = 1%, 0.1%.
2. 🔬 Full-text: nạp ~50k bài (vd. dump tiêu đề Wikipedia hoặc tự sinh), cột `tsvector` + index GIN. So sánh `ILIKE '%từ%'` vs `@@ to_tsquery(...)` bằng `EXPLAIN ANALYZE`.
3. 🔬 Vector: image `pgvector/pgvector:pg16`, 100k vector 128 chiều ngẫu nhiên. Đo **recall@10** của index HNSW so với quét chính xác, với `hnsw.ef_search` = 10, 40, 200, kèm latency.

✅ **Tiêu chí đạt:** 3 bảng số đo; giải thích được trade-off recall ↔ latency và vì sao Bloom filter không có false negative.

🧠 Inverted index lưu gì ở "posting list"? Vì sao `LIKE '%abc%'` không dùng được B+Tree?

---

## A10 — Latch: từ global lock đến crabbing ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a10` · nộp bài: `grading/database/toydb/src/main/java/toydb/btree/` (cùng lớp BPlusTree, phải an toàn đa luồng). Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §10. Lock vs latch, latch crabbing/coupling, optimistic latching.

📝 **Đề bài:** làm B+Tree ở A8 an toàn đa luồng theo 3 bước, mỗi bước một commit:

1. Một `ReentrantReadWriteLock` toàn cây.
2. Latch crabbing: mỗi node một RW latch; thả latch cha khi node con "an toàn" (không split/merge).
3. Optimistic: insert đi xuống bằng read latch, chỉ lấy write latch ở leaf; nếu leaf cần split thì làm lại theo cách 2.

✅ **Tiêu chí đạt:**

- Stress test 8 luồng × 100k thao tác hỗn hợp, cuối cùng `checkInvariants()` đúng và kết quả khớp tập tham chiếu; chạy 20 lần không lỗi.
- Biểu đồ throughput theo số luồng (1, 2, 4, 8) cho 3 phiên bản.

🧠 Vì sao latch luôn phải lấy theo thứ tự từ trên xuống? Điều gì xảy ra nếu một luồng scan leaf từ trái sang phải trong khi luồng khác đi từ phải sang trái?

---

## A11 — External merge sort + `work_mem` ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a11` · nộp bài: `grading/database/toydb/src/main/java/toydb/sort/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §11.3–11.4.

📝 **Đề bài:**

1. 🛠 Sort file 1GB số nguyên (mỗi dòng 1 số) với giới hạn heap 64MB (`-Xmx64m`): pass 0 tạo run đã sort, các pass sau merge k-way bằng `PriorityQueue`.
2. 🔬 Postgres: bảng 5 triệu dòng, `EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM t ORDER BY v` với `SET work_mem` = `1MB`, `64MB`, `512MB`. Ghi `Sort Method` (`external merge Disk: …kB` / `quicksort`) và thời gian. Thêm `LIMIT 10` → xem `top-N heapsort`.

✅ **Tiêu chí đạt:** output đã sort đúng (`sort -n -c`); tính số pass theo công thức trong lý thuyết và khớp với số pass chương trình thực chạy; bảng 3 mức `work_mem`.

🧠 Vì sao tăng `work_mem` cho cả server là nguy hiểm (gợi ý: mỗi node sort/hash của mỗi connection)?

---

## A12 — Ba thuật toán join ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a12` · nộp bài: `grading/database/toydb/src/main/java/toydb/join/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §12.

📝 **Đề bài:** 🛠 cài Nested Loop (block), Sort-Merge, Hash Join (+ Grace hash join khi bảng build không vừa bộ nhớ) cho 2 file CSV `orders(100k)` và `customers(10k)`. 🔬 Trên Postgres, cùng query, lần lượt `SET enable_hashjoin=off; enable_mergejoin=off; enable_nestloop=off` để ép từng thuật toán.

✅ **Tiêu chí đạt:** cả 3 thuật toán ra cùng tập kết quả (so sánh hash của output đã sort); bảng thời gian; tìm một trường hợp Postgres chọn **Nested Loop** là đúng (gợi ý: bảng ngoài nhỏ + index bên trong).

🧠 Hash join chọn bảng nào làm build side? Sort-merge thắng khi nào?

---

## A13 — Volcano query engine ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a13` · nộp bài: `grading/database/toydb/src/main/java/toydb/exec/`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §13. Iterator model (`open/next/close`), pipeline breaker, push vs pull.

📝 **Đề bài:** engine nhỏ chạy trên CSV với các operator: `SeqScan`, `Filter(predicate)`, `Project`, `HashJoin` (từ A12), `HashAggregate`, `Sort` (từ A11), `Limit`. Dựng tay plan cho:

```sql
SELECT c.city, count(*), sum(o.total)
FROM orders o JOIN customers c ON o.customer_id = c.id
WHERE o.total > 100 GROUP BY c.city ORDER BY 3 DESC LIMIT 5;
```

✅ **Tiêu chí đạt:** kết quả khớp với cùng query chạy trên Postgres; `Limit` dừng sớm (đếm số lần `next()` của `SeqScan` khi bỏ `ORDER BY` — phải nhỏ hơn số dòng file); chỉ ra operator nào là pipeline breaker.

🚀 Thêm mô hình vectorized (`next()` trả batch 1024 dòng) và đo tăng tốc.

---

## A14 — Parallel query ⭐

🎯 §14.5.

📝 **Đề bài:** bảng 20 triệu dòng. `EXPLAIN ANALYZE SELECT count(*), avg(v) FROM t` với `max_parallel_workers_per_gather` = 0, 2, 4, 8. Quan sát `Gather`, `Partial Aggregate`, `Workers Launched`.

✅ **Tiêu chí đạt:** biểu đồ thời gian theo số worker; giải thích vì sao tăng không tuyến tính (Amdahl, I/O, `max_worker_processes`); tìm một query **không** được song song hoá và nêu lý do.

---

## A15 — Làm optimizer chọn sai — rồi sửa ⭐⭐

🎯 §15.3.3 Cost model, cardinality estimation, statistics.

📝 **Đề bài:**

1. **Thống kê cũ:** tạo bảng, `ANALYZE`, rồi chèn thêm 10× dữ liệu với `autovacuum_enabled = off` cho bảng đó. Tìm query mà `rows=` ước lượng lệch thực tế > 100×, plan chọn sai. `ANALYZE` lại → plan đổi.
2. **Cột tương quan:** bảng `addr(city, district)` trong đó `district` quyết định `city`. `WHERE city='HN' AND district='Ba Đình'` → optimizer nhân xác suất độc lập, ước lượng quá thấp. Sửa bằng `CREATE STATISTICS s (dependencies) ON city, district FROM addr`.
3. **Dữ liệu lệch:** cột `status` 99% là `DONE`. So sánh plan `WHERE status='DONE'` vs `'FAILED'`; giải thích bằng `pg_stats.most_common_vals`.
4. **Generic plan:** prepared statement với tham số lệch ở bước 3, chạy 6 lần, quan sát `plan_cache_mode`.

✅ **Tiêu chí đạt:** mỗi phần có cặp `EXPLAIN ANALYZE` trước/sau, đánh dấu dòng có ước lượng sai và thời gian chênh.

🧠 Vì sao lỗi ước lượng cardinality ở node dưới cùng bị "khuếch đại" khi lên trên plan join nhiều bảng?

---

## A16 — Phòng thí nghiệm isolation anomaly ⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a16` · nộp bài: `grading/database/a16_isolation/predictions.txt` — điền dự đoán TRƯỚC, grader chạy thật trên PostgreSQL rồi chấm. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §16. ACID, isolation level, MVCC, write skew.

📝 **Đề bài:** mở **2 terminal psql** (T1, T2). Với mỗi anomaly, viết kịch bản từng bước `T1: … / T2: …` và chạy ở `READ COMMITTED`, `REPEATABLE READ`, `SERIALIZABLE`:

| Anomaly | Kịch bản gợi ý |
| :--- | :--- |
| Non-repeatable read | T1 đọc số dư 2 lần, T2 update + commit ở giữa |
| Phantom | T1 `count(*) WHERE dept=1` 2 lần, T2 insert ở giữa |
| Lost update | Cả hai `SELECT stock` rồi `UPDATE stock = <giá trị đọc> - 1` |
| Write skew | Bác sĩ trực: cần ≥ 1 người `on_call`; mỗi T kiểm tra còn 2 người rồi tự `off` |
| Read-only anomaly (bonus) | Theo ví dụ trong paper SSI của Fekete |

Sau đó soi MVCC: `SELECT xmin, xmax, ctid, * FROM t` trong lúc T1 chưa commit, và `txid_current()`.

✅ **Tiêu chí đạt:**

- Bảng 5 anomaly × 3 level: xảy ra / bị chặn / bị abort (ghi mã lỗi, vd. `40001 could not serialize access`).
- Chạy lại lost update trên **MySQL** ở `REPEATABLE READ` — kết quả khác Postgres thế nào? Vì sao?
- Một test Java (2 thread + `CountDownLatch`) tái hiện write skew và chứng minh `SERIALIZABLE` + retry chặn được.

🧠 Snapshot isolation chặn được lost update không? Vì sao vẫn có write skew?

---

## A17 — WAL + crash test bằng `kill -9` ⭐⭐

🎯 §17. Write-ahead rule, `fsync`, group commit, no-force/steal.

📝 **Đề bài:**

1. 🛠 Lấy WAL của A4 (hoặc một KV store file đơn giản). Viết `crash-test.sh`: chạy ghi liên tục và in "ACK key=…" sau mỗi lần ghi được xác nhận; `kill -9` ngẫu nhiên; khởi động lại; kiểm tra **mọi key đã ACK đều còn**. Chạy 50 vòng.
2. Làm lại với `fsync` tắt → tìm được vòng mất dữ liệu (có thể cần dùng `docker` + `--memory` hoặc tắt máy ảo để page cache mất thật — ghi rõ bạn mô phỏng thế nào).
3. 🔬 `pgbench -c 16 -T 60` với `synchronous_commit = on` vs `off`; so TPS. Đọc `pg_stat_wal`.

✅ **Tiêu chí đạt:** 50/50 vòng không mất key ACK ở chế độ fsync; bảng TPS Postgres; giải thích group commit.

🧠 `synchronous_commit=off` mất tối đa bao nhiêu dữ liệu khi crash? Có làm DB **hỏng** (corrupt) không?

---

## A18 — ARIES bằng tay ✍️ ⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db a18` · nộp bài: `grading/database/a18_aries/answers.txt`. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §18. LSN, pageLSN, Dirty Page Table, Transaction Table, 3 pha Analysis/Redo/Undo, CLR.

📝 **Đề bài:** cho log sau (crash sau LSN 90):

```
10 BEGIN T1
20 T1 UPDATE P1 (A: 1→2)       prevLSN=10
30 BEGIN T2
40 T2 UPDATE P2 (B: 5→6)       prevLSN=30
50 CHECKPOINT-BEGIN
55 CHECKPOINT-END  ATT={T1:20, T2:40}  DPT={P1:20}
60 T1 UPDATE P2 (B: 6→7)       prevLSN=20
70 T2 COMMIT
80 T1 UPDATE P3 (C: 0→9)       prevLSN=60
90 T2 END
--- CRASH --- (trên đĩa: pageLSN(P1)=20, pageLSN(P2)=40, pageLSN(P3)=0)
```

1. Pha Analysis: ATT và DPT cuối cùng?
2. Pha Redo bắt đầu từ LSN nào? Bản ghi nào được redo, bản ghi nào bỏ qua (vì pageLSN ≥ LSN)?
3. Pha Undo: viết các CLR (kèm `undoNextLSN`) được sinh ra.
4. Giá trị A, B, C cuối cùng?

✅ **Tiêu chí đạt:** tự giải trên giấy, rồi so với đáp án bên dưới.

<details>
<summary>💡 Đáp án</summary>

1. ATT = {T1: lastLSN 80, trạng thái U (undo)} — T2 đã END nên bị xoá. DPT = {P1:20, P2:60, P3:80}.
2. Redo từ min recLSN = 20. LSN 20 (P1, pageLSN 20 ≥ 20) → bỏ qua; 40 (P2 recLSN=60 > 40) → bỏ qua; 60 (P2 pageLSN 40 < 60) → redo, B=7; 80 (P3 pageLSN 0) → redo, C=9.
3. Undo T1 theo chuỗi prevLSN 80 → 60 → 20: CLR 100 (C: 9→0, undoNext=60), CLR 110 (B: 7→6, undoNext=20), CLR 120 (A: 2→1, undoNext=10), rồi `T1 END`.
4. A=1, B=6 (T2 đã commit giữ B=6), C=0.
</details>

🧠 Vì sao CLR không bao giờ cần undo? Fuzzy checkpoint khác checkpoint "dừng cả thế giới" ở đâu?

---

## A19 — Replication, sharding, 2PC ⭐⭐⭐

🎯 §19.3–19.7.

📝 **Đề bài:**

1. **Streaming replication:** docker compose Postgres primary + 1 replica (image `bitnami/postgresql` có sẵn biến `POSTGRESQL_REPLICATION_MODE`). Viết chương trình ghi vào primary rồi **ngay lập tức** đọc từ replica 10.000 lần → đếm số lần đọc không thấy dữ liệu vừa ghi (vi phạm read-your-writes). Đo `pg_stat_replication.replay_lag`. Bật `synchronous_commit = remote_apply` → đếm lại và đo TPS giảm bao nhiêu.
2. **Sharding:** 3 instance Postgres; một lớp route trong Java theo `hash(customer_id) mod 3`. Thêm shard thứ 4 → đo phần trăm key phải di chuyển. Đổi sang consistent hashing (dùng lại SystemDesign A10) → đo lại.
3. **2PC:** dùng `PREPARE TRANSACTION 'tx1'` trên 2 shard, kill coordinator giữa chừng. Quan sát `pg_prepared_xacts` và lock bị giữ. Viết thủ tục recovery.

✅ **Tiêu chí đạt:** 3 bảng số đo; phần 3 chứng minh được "2PC blocking" bằng một query bị treo do lock của transaction prepared.

🧠 Vì sao replica trễ có thể làm user "thấy đơn hàng biến mất"? Giải pháp nào rẻ nhất cho read-your-writes?

---

## A20 — InnoDB locking, VACUUM, slow query ⭐⭐

🎯 §20.3, 20.5, 20.7, 20.11.

📝 **Đề bài:**

1. **Gap lock deadlock (MySQL 8):** bảng `t(id PK, k int, INDEX(k))` với k = 10, 20, 30. Hai session cùng `SELECT … WHERE k = 25 FOR UPDATE` (không tồn tại) rồi cùng `INSERT k=25` → deadlock. Đọc `SHOW ENGINE INNODB STATUS` và `performance_schema.data_locks`, giải thích từng lock. Thử ở `READ COMMITTED`.
2. **Bloat:** Postgres, bảng 1 triệu dòng, update toàn bộ 5 lần với autovacuum tắt → đo kích thước; mở một transaction `REPEATABLE READ` treo ở session khác rồi `VACUUM` → dead tuple có bị dọn không? (`pg_stat_user_tables.n_dead_tup`).
3. **Slow query:** bật `pg_stat_statements`, chạy workload M1, lấy top 3 theo `total_exec_time`, áp dụng checklist §20.11 cho từng query.

✅ **Tiêu chí đạt:** output deadlock đã giải thích; biểu đồ kích thước bảng; 3 query được tối ưu kèm `EXPLAIN (ANALYZE, BUFFERS)` trước/sau.

🧠 Vì sao một transaction quên đóng (idle in transaction) có thể làm cả DB chậm dần?

---

## A21 — Mock interview tự ghi âm ✍️ ⭐

🎯 §21. Diễn đạt.

📝 **Đề bài:** chọn ngẫu nhiên 10 câu ở §21, đặt hẹn giờ 3 phút/câu, ghi âm câu trả lời **không nhìn tài liệu**. Nghe lại, chấm theo 3 tiêu chí: đúng bản chất / có ví dụ thực tế / có trade-off. Câu nào < 2/3 → đọc lại mục tương ứng và ghi âm lại sau 3 ngày.

✅ **Tiêu chí đạt:** bảng điểm 2 lần ghi âm, lần 2 tiến bộ ở mọi câu yếu.

---

# Phần B — Mốc `order-lab`

## M1 — Schema, Flyway, seed 1 triệu dòng ⭐⭐

🎯 §1, §2, §2.5 (kiểu dữ liệu).

📝 **Đề bài:**

- `V1__init.sql`: bảng ở M0 với khoá chính `bigint GENERATED ALWAYS AS IDENTITY`, FK, `CHECK (stock >= 0)`, `CHECK (qty > 0)`, tiền dùng `bigint` (cent) — **không** dùng `float`. `created_at timestamptz`.
- `V2__seed.sql` (hoặc job Java): 100k customer, 10k product, **1 triệu order**, ~3 triệu order_items. Phân phối thực tế: 5% khách tạo 50% đơn; 1% sản phẩm "hot".
- Viết 5 query báo cáo: doanh thu theo ngày 30 ngày gần nhất, top 10 sản phẩm, khách chưa mua lần nào trong 90 ngày, tỉ lệ đơn huỷ theo tháng, giỏ hàng trung bình.

✅ **Tiêu chí đạt:** `flyway migrate` từ DB rỗng < 2 phút; test Testcontainers chạy migration + 1 query báo cáo; `NOTES.md` ghi thời gian từng query báo cáo (**chưa có index** — để M2 so sánh).

## M2 — Index & EXPLAIN cho query nóng ⭐⭐

🎯 §8, §15, §20.2–20.3.

📝 **Đề bài:**

- Xác định 5 query nóng của API + báo cáo. Với mỗi query: dự đoán plan → `EXPLAIN (ANALYZE, BUFFERS)` → thêm index → đo lại.
- Bắt buộc có ít nhất: 1 composite index đúng thứ tự cột (`(customer_id, created_at DESC)`), 1 covering index (`INCLUDE`), 1 partial index (`WHERE status = 'PENDING'`). Chứng minh một index **sai thứ tự cột** không được dùng.
- Đo chi phí ghi: thời gian insert 100k order trước/sau khi thêm index.

✅ **Tiêu chí đạt:** bảng 5 query × (thời gian, buffers đọc) trước/sau; có `Index Only Scan` với `Heap Fetches: 0` (sau `VACUUM`); test tự động khẳng định plan của query chính dùng index (parse output `EXPLAIN (FORMAT JSON)`).

## M3 — Chống bán vượt tồn kho ⭐⭐⭐

> 🧪 **Chấm tự động:** `python3 grading/grade.py db m3` · nộp bài: chạy `order-service` (ORDER_LAB_URL, mặc định http://localhost:8080) + Postgres (DATABASE_URL); grader tự tạo khách/sản phẩm rồi bắn 200 request đồng thời. Giao kèo chi tiết (tên file, chữ ký hàm, định dạng output) nằm trong file stub/README của grader — chỗ nào khác đề thì theo grader.


🎯 §16 (isolation, lock, MVCC). Đây là bug kinh điển của mọi hệ thống bán hàng.

📝 **Đề bài:** sản phẩm có `stock = 10`, 200 request `POST /orders` đồng thời mua 1 cái.

1. Viết bản **ngây thơ**: `SELECT stock` → kiểm tra trong Java → `UPDATE products SET stock = ?`. Test chứng minh bán vượt.
2. Cài 4 cách sửa, mỗi cách 1 class, cùng chạy một test:
   - Atomic: `UPDATE products SET stock = stock - :q WHERE id = :id AND stock >= :q` (kiểm tra số dòng ảnh hưởng).
   - Pessimistic: `SELECT … FOR UPDATE`.
   - Optimistic: cột `version` + `@Version`, retry có giới hạn.
   - `SERIALIZABLE` + retry khi `40001`.
3. Đơn nhiều sản phẩm: lock theo **thứ tự `product_id` tăng dần** để tránh deadlock; viết test 2 đơn `[A,B]` và `[B,A]` chạy song song 1000 lần.

✅ **Tiêu chí đạt:**

- Test (200 thread, `CountDownLatch` cùng xuất phát): đúng 10 đơn thành công, `stock = 0`, số `order_items` = 10 — với cả 4 cách.
- Bảng throughput & p99 của 4 cách khi 1 sản phẩm hot vs 1000 sản phẩm khác nhau. Chọn 1 cách cho `order-lab`, viết ADR ngắn `docs/adr/001-stock-concurrency.md`.

<details>
<summary>💡 Gợi ý</summary>

- Transaction boundary: `@Transactional` trên service public, không gọi nội bộ (self-invocation) — xem `SpringBoot.md` §4.3.
- Retry optimistic: Spring Retry `@Retryable(retryFor = ObjectOptimisticLockingFailureException.class, maxAttempts = 3)` — đặt **ngoài** transaction.
</details>

## M4 — Phân trang keyset + migration không downtime ⭐⭐

🎯 §20.4, §20.10.

📝 **Đề bài:**

1. `GET /customers/{id}/orders`: cài OFFSET trước, đo trang 1 vs trang 5000 với khách "VIP" có 50k đơn. Đổi sang keyset `WHERE (created_at, id) < (:c, :i) ORDER BY created_at DESC, id DESC LIMIT :n`, cursor mã hoá base64.
2. Migration: tách `customers.name` thành `first_name` + `last_name` **trong khi** k6 đang ghi/đọc liên tục — theo expand → backfill (theo lô 10k, có sleep) → dual-write → đọc cột mới → contract. Mỗi bước một Flyway migration + 1 release code.

✅ **Tiêu chí đạt:** keyset trang sâu có thời gian ≈ trang 1; test: thêm đơn mới giữa 2 lần lấy trang **không** làm trùng/sót phần tử (OFFSET thì có — chứng minh); toàn bộ migration chạy dưới tải với 0 request lỗi (báo cáo k6); không có lock `ACCESS EXCLUSIVE` kéo dài > 1s (log `log_lock_waits = on`, `lock_timeout = '2s'` trong migration).
