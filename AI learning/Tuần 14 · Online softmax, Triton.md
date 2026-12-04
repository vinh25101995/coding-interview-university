# CUDA tuần 14 — Online softmax và Triton

## Tổng quan tuần 14

Tuần này bạn viết softmax theo hàng, phép mà mọi lớp attention và lớp cuối của mọi LLM đều chạy, bằng bốn kernel CUDA và ba kernel Triton, rồi đo mỗi bản đạt bao nhiêu phần trăm của trần 448 GB/s. Kết luận cần tự thấy bằng số của mình: softmax bị chặn bởi bộ nhớ, cận dưới là 8 B mỗi phần tử, tức 0,300 ms cho ma trận 4096 × 4096 float32. Mọi cải tiến của tuần đều là bớt lượt đọc, và phép gộp (m, d) của online softmax là chìa khoá cho cả FlashAttention.

### Mục tiêu đầu ra

Cuối tuần, bạn làm được:

1. **Đếm byte trước khi viết.** Tính số byte DRAM của bốn cách cài đặt: numpy từng phép 32 B, ba lượt 16 B, online 12 B, fused 8 B mỗi phần tử. Từ đó ra cận dưới 1,198; 0,599; 0,449; 0,300 ms cho 4096 × 4096 float32. Nói được vì sao một dòng nhanh hơn 0,300 ms là đo sai.
2. **Trừ max đúng lý do.** Chứng minh trừ max không đổi kết quả, chỉ ra hai cách float32 hỏng (e¹⁰⁰⁰ = inf, e⁻¹⁰⁰⁰ = 0), và xử lý hàng bị mask hết.
3. **Tự dẫn ra online softmax.** Cập nhật cặp (m, d) từng phần tử, gộp hai cặp bằng phép ⊕, và giải thích vì sao ⊕ có tính kết hợp nên chia hàng cho 256 luồng rồi gộp theo cây XOR vẫn đúng. Biết vì sao dòng kiểm `m == -INFINITY` không bỏ được.
4. **Chọn cách chia hàng cho luồng.** Warp/hàng cho hàng ngắn (đến khoảng 1024 số), block/hàng cho hàng vừa (đến 32768 số), online hai lượt cho hàng dài hơn sức chứa thanh ghi. Nói được ranh giới đó trên máy mình bằng hai con số đo.
5. **Viết Triton ở mức khối.** Đọc và viết kernel có `tl.program_id`, `tl.arange`, `mask`, `other`, `tl.max`, `tl.sum`; chỉ ra mỗi dòng Triton thay cho dòng CUDA nào; chọn `other` trung hoà đúng phép gộp theo sau.
6. **Đo đúng.** Dùng `cudaEvent` và trung vị cho CUDA, `triton.testing.do_bench` cho Triton; đọc `dram__bytes_read.sum` của `ncu` để kiểm lượt đọc lại có ra DRAM hay không.
7. **Nối sang FlashAttention.** Tính tay một hàng attention theo khối K, V với hệ số chỉnh e^(m_cũ − m_mới), và tính được attention chuẩn tốn gấp 1 + T/d_head lần byte so với FlashAttention.

### Vì sao softmax và Triton quan trọng với AI

Softmax có mặt ở hai chỗ nóng nhất của transformer. Ở attention, mỗi query tạo một hàng điểm dài T token rồi softmax hàng đó. Ở lớp cuối, mỗi token tạo một hàng logits dài bằng từ vựng (8192 với GPT tuần 10, 151.936 với Qwen2.5) rồi softmax để ra xác suất. Phép tính rất rẻ (khoảng 5 phép mỗi phần tử) nhưng byte thì không: với GPT tuần 10 ở B = 64, T = 256, riêng logits fp32 là 512 MiB, cận dưới một lần softmax fused là 2,4 ms.

Bài học lớn hơn softmax là cách nghĩ: phép nào có cường độ số học thấp thì thời gian bằng số byte chia băng thông, và cách duy nhất để nhanh hơn là đọc ít hơn. FlashAttention là ví dụ nổi tiếng nhất: nó không làm phép tính nào nhanh hơn, nó chỉ không bao giờ ghi ma trận điểm S ra DRAM, nhờ đúng phép gộp (m, d) của tuần này.

Triton đáng học vì PyTorch dùng nó hằng ngày: `torch.compile` sinh kernel Triton cho các phép từng phần tử và reduction (Bài giảng 2 mục 6). Đọc được Triton là đọc được thứ compile tạo ra cho model của bạn, và viết được kernel gộp mà không phải lo từng luồng.

### GPU khác CPU ở bài toán này

Số CPU là của máy ảo dùng khi viết bài, không phải Ryzen 5 4600G. Mọi số GPU là cận dưới tính từ 448 GB/s hoặc ước lượng, chưa đo.

| Vấn đề | Trên CPU | Trên GPU (RTX 5060) |
| --- | --- | --- |
| Lượt đọc lại hàng | Hàng 16 KB nằm trong L1/L2 của lõi; đọc lại gần như miễn phí, cái đắt là số lần gọi `expf` | Ba kernel nối đuôi thì mỗi lượt ra DRAM (16 B/pt). Ba lượt trong một block có thể trúng L1/L2, kiểm bằng `ncu` |
| Online có nhanh hơn không | Không chắc: máy ảo đo bản online chậm gấp đôi bản ba lượt (20,1 so với 9,8 ns/pt) vì gọi `expf` nhiều hơn | Có khi bị chặn bởi DRAM: 12 B so với 16 B mỗi phần tử |
| Chia việc trong một hàng | Một luồng đi hết hàng, hoặc OpenMP chia hàng cho lõi | 32 lane của warp hoặc 256–1024 luồng của block chia một hàng, gộp bằng shuffle hoặc shared |
| Ai giữ hàng giữa các lượt | Cache tự giữ | Bạn chọn: thanh ghi (fused, 8 B), hoặc đọc lại (online, 12 B) |
| Ô thừa khi N không chia hết | Vòng `for` dừng đúng chỗ | Lane thừa phải nạp giá trị trung hoà (−∞ cho max, 0 cho tổng) và không được ghi |
| Viết bằng ngôn ngữ cao hơn | numpy vector hoá, mỗi phép một lượt qua bộ nhớ (32 B/pt) | Triton: một program một khối, compiler lo luồng, shared và coalescing |

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| Softmax, cross-entropy, log-sum-exp | AI tuần 4, Bài giảng 2 | Bài giảng 1 mục 1 |
| Viết kernel, `cuda_check.h`, `cudaEvent`, trung vị | CUDA tuần 11 | Mọi file `.cu`; Lab 5 Bước 3–4 |
| Coalescing, sector 32 byte | CUDA tuần 12, Bài giảng 1 mục 2 | Bài giảng 1 mục 4 (luồng t đọc t, t + 256, …) |
| Reduction: cây trong shared, `__shfl_xor_sync`, `__syncthreads()` | CUDA tuần 12, Bài giảng 2 | Kernel block/hàng và warp/hàng |
| Roofline, điểm gãy 43 FLOP/byte, `ncu`, `dram__bytes_read.sum` | CUDA tuần 12, Bài giảng 1 mục 6–7 | Bài giảng 1 mục 2; Lab 5 Bước 5 |
| Occupancy, thanh ghi mỗi luồng, `-Xptxas -v`, spill | CUDA tuần 12 mục 5; tuần 13 Bài giảng 2 | Chọn PER, NT; Lab 5 Bước 3 |
| Tiling, ô của matmul | CUDA tuần 13 | Bài giảng 2 mục 5 (`tl.dot`) |
| Attention Q·Kᵀ, softmax, P·V | AI tuần 9–10 | Bài giảng 1 mục 5 (FlashAttention) |
| PyTorch bản CUDA ≥ 12.8, `torch.compile` | AI tuần 11 | Bài giảng 2 mục 6–7; Lab 6 |

### Lịch hai buổi

Giờ là ước lượng: buổi 1 khoảng 3 giờ, buổi 2 khoảng 5 giờ. Buổi 2 dài, nên tách thành hai ngày: Lab 5 một ngày, Lab 6 và bài tập ngày sau.

| Buổi | Giờ | Việc | Máy | Sản phẩm |
| --- | --- | --- | --- | --- |
| 1 | 0:00–1:30 | Bài giảng 1: trừ max, đếm byte, online softmax, kernel warp/hàng và block/hàng, FlashAttention mức trực giác. Chạy `stable_demo.py`, `bytes_demo.py`, `online_demo.py`, `flash_demo.py`; trên PC chạy `softmax_demo.cu` | Python trên Mac; `.cu` trên PC | Bảng cận dưới bốn cách; tự tính tay một lần gộp (m, d) |
| 1 | 1:30–3:00 | Bài giảng 2: mô hình program/khối, cộng vector, fused softmax, `tl.dot`, `torch.compile` sinh Triton. Chạy `mini_triton_sim_demo.py` (mọi máy); trên PC chạy bốn file Triton | Mọi máy cho bản mô phỏng; PC Linux/WSL2 cho Triton | Chỉ ra được mỗi dòng Triton ứng với dòng CUDA nào |
| 2 | 0:00–2:30 | Lab 5 Bước 0–5: `softmax_ref.c`, `plan.py`, `softmax.cu`, bảng năm cỡ N, `ncu` | PC (Mac: Bước 1–2) | Bảng Bước 4 và bảng `ncu` điền đủ |
| 2 | 2:30–4:00 | Lab 6 Bước 0–4: `tri_mirror_np.py`, `softmax_tri.py`, `do_bench`, autotune | PC Linux/WSL2; Mac theo mục "Lab 6 trên Mac" | Bảng Lab 6 đặt cạnh Lab 5 |
| 2 | 4:00–5:00 | Bài tập có lời giải, câu hỏi tự kiểm tra | Bất kỳ | Đáp án tự làm, đã so với lời giải |

### Các khối trong tab

| Khối | Nội dung | Bạn làm gì |
| --- | --- | --- |
| Tổng quan (khối này) | Mục tiêu, kiến thức cần có, lịch, kết quả nộp, chuẩn bị máy | Đọc, chuẩn bị máy, tạo thư mục riêng cho từng bộ file |
| Bài giảng 1 | 5 mục: trừ max, đếm byte, online softmax, kernel mỗi hàng một block hoặc một warp, từ online softmax đến FlashAttention. File `stable_demo.py`, `bytes_demo.py`, `online_demo.py`, `softmax_demo.cu`, `flash_demo.py` | Tính tay trước, chạy python để có số, rồi chạy `.cu` trên PC |
| Bài giảng 2 | 7 mục: mô hình program, cộng vector, Triton lo gì thay bạn, fused softmax, matmul với `tl.dot`, `torch.compile` sinh Triton, chạy trên máy của bạn. File `mini_triton_sim_demo.py`, `vecadd_demo.py`, `softmax_triton_demo.py`, `matmul_triton_demo.py`, `compile_demo.py` | Chạy bản mô phỏng trước, rồi bản Triton thật trên PC |
| Hướng dẫn lab | Lab 5 softmax CUDA (4 kernel, 5 cỡ N, `ncu`); Lab 6 softmax Triton (gói nhiều hàng, online, autotune). Mỗi lab có Kết quả kỳ vọng, Nếu bị kẹt, Tiêu chí đạt | Làm theo thứ tự trong `lab5/`, `lab6/`, chép số thật vào bảng |
| Bài tập có lời giải và lỗi thường gặp | 12 bài từ dễ đến khó, bảng lỗi thường gặp | Tự làm trước, rồi mới mở lời giải |
| Câu hỏi tự kiểm tra | 12 câu có đáp án | Trả lời không nhìn bài; câu nào sai thì đọc lại mục ghi ở dòng "Nối với" |
| Nguồn đọc thêm | Paper, tutorial, mã nguồn, đã mở và ghi phần nên đọc | Đọc sau khi xong lab |

### Kết quả nộp và tiêu chí đạt

Nộp:

- Thư mục `lab5/` (`softmax.cu`, `softmax_ref.c`, `plan.py`, `torch_ref.py`, `cuda_check.h`) và output thật của `./softmax_ref`, `python3 plan.py`, `./softmax` cho năm cỡ N.
- Bảng Lab 5 Bước 4 và bảng `ncu` Bước 5, trả lời 6 câu ở Bước 4 và 3 câu ở Bước 5 bằng số của mình.
- Thư mục `lab6/` (`tri_mirror_np.py`, `softmax_tri.py`) với bảng Bước 3 và bảng autotune Bước 4.
- Chỉ có Mac: Lab 5 Bước 1–2, Lab 6 `tri_mirror_np.py` và ít nhất hai phương án của mục "Lab 6 trên Mac".

Tiêu chí đạt (gộp tiêu chí của hai lab):

| Tiêu chí | Đạt khi |
| --- | --- |
| Các bản đúng | Mọi dòng `./softmax` in `DAT`, vân tay khớp `./softmax_ref` tới 5 chữ số; phần kiểm của `softmax_tri.py` in sai số dưới 10⁻⁶, kể cả dòng view |
| Đo đúng cách | Không dòng nào vượt 448 GB/s; GB/s tính theo 8 B mỗi phần tử cho mọi kernel, ghi rõ đó là quy ước |
| Hiểu ranh giới | Nêu được ranh giới warp/hàng và block/hàng trên máy mình, dẫn bằng số đo ở N = 128 và N = 1024 |
| Đọc ncu | Có `dram__bytes_read.sum` của `sm_v0`, `sm_v1`, `sm_v3` ở N = 4096 và kết luận dự đoán của Bài giảng 1 (lượt đọc lại trúng cache) đúng hay sai |
| Triton so với CUDA | Một câu kết luận có số: với mỗi dải N, bạn viết softmax bằng CUDA, Triton hay gọi `torch.softmax` |
| Lý thuyết | Trả lời đúng ít nhất 9/12 câu tự kiểm tra |

### Chuẩn bị máy

**PC (RTX 5060, `sm_120`):**

- CUDA Toolkit 12.8 trở lên (nên dùng 13.x), driver ≥ 570 cho 12.8 hoặc ≥ 580 cho 13.x. Kiểm bằng `nvcc --version` và `nvidia-smi`.
- Biên dịch với `-O3 -arch=sm_120 -lineinfo`. Không thêm `--use_fast_math`: kernel đã chủ động dùng `__expf`, phần kiểm cần `exp` chuẩn.
- Nsight Compute (`ncu`) chạy được từ tuần 12, có quyền đọc bộ đếm hiệu năng.
- Triton cần **Linux hoặc WSL2**, PyTorch ≥ 2.7 bản CUDA ≥ 12.8, Triton ≥ 3.3 đi kèm (bảng ở Bài giảng 2 mục 7). Không `pip install -U triton` riêng. Kiểm: `python -c "import torch, triton; print(torch.__version__, torch.version.cuda, triton.__version__, torch.cuda.get_device_capability())"` phải in `(12, 0)`.
- Lab 5 cần khoảng 130 MiB VRAM (hai ma trận 64 MiB).

**Mac M3:** không có CUDA và không có Triton cho GPU Apple; `pip install triton` không cài được trên macOS. Chạy mọi file python thuần (numpy) và C (clang + libomp như tuần 11). Triton chỉ chạy được qua interpreter trong container Linux, hoặc học mô hình lập trình bằng `mini_triton_sim_demo.py`. Kernel trên GPU M3 thì viết bằng `mx.fast.metal_kernel` của MLX (Bài giảng 2 mục 7). Băng thông bộ nhớ của M3 thường là 100 GB/s theo [thông số của Apple](https://support.apple.com/en-az/117735), nên trần softmax 4096 × 4096 float32 trên M3 là 1,34 ms thay vì 0,300 ms.

Trạng thái code: mọi file `.cu` của tuần **chưa biên dịch bằng nvcc**, chỉ mới qua kiểm cú pháp bằng clang 18 (`--cuda-gpu-arch=sm_90`, header thật của CUDA 12.0 hoặc header giả). Mọi kernel Triton **chưa chạy**, chỉ qua `py_compile` và được đối chiếu API với mã nguồn triton-lang/triton (commit `f8cddb9`). Code python thuần và C đã chạy thật trên máy ảo dùng khi viết bài; số trên máy bạn sẽ khác. Lần biên dịch và chạy thật đầu tiên là trên máy bạn, nên lỗi là chuyện có thể xảy ra; xem bảng "Nếu bị kẹt" của từng lab.

### Cảnh báo: ba bộ file dễ nhầm

Tên file bài giảng có hậu tố `_demo`; file lab không có. Mỗi bộ để trong thư mục riêng, ví dụ `bg1/`, `bg2/`, `lab5/`, `lab6/` đặt cạnh `tuan11/` (Lab 5 Bước 0 chép `../tuan11/cuda_check.h`).

| Loại file | Ở bài giảng | Ở lab |
| --- | --- | --- |
| Kernel CUDA | Bài giảng 1, `softmax_demo.cu`: ba lượt, online, block/hàng, warp/hàng với N cố định | Lab 5, `softmax.cu`: `sm_v0` … `sm_v3`, nhận N bất kỳ, tự chọn cấu hình theo N, kiểm bằng CPU |
| Kernel Triton | Bài giảng 2: `vecadd_demo.py`, `softmax_triton_demo.py` (mỗi program một hàng), `matmul_triton_demo.py` | Lab 6, `softmax_tri.py`: `sm_rows` (ROWS hàng mỗi program), `sm_online`, `sm_rows_at` (autotune) |
| Python thuần | `stable_demo.py`, `bytes_demo.py`, `online_demo.py`, `flash_demo.py`, `mini_triton_sim_demo.py` | `plan.py` (Lab 5), `tri_mirror_np.py` (Lab 6) |
| File khác | `compile_demo.py` (xem `torch.compile` sinh Triton) | `softmax_ref.c`, `torch_ref.py` (Lab 5) |
| File bài tập | `b1_byte.py`, `b2_online.py`, `b4_b11.py`, `b6_warp.cu`, `b6_sim.py`, `b7_triton_loi.py`, `b7_mirror.py`, `b12_np.py`, `b12_mlx.py` | Đặt trong `baitap/` |

Tên kernel cũng khác: bài giảng dùng tên mô tả; Lab 5 dùng `sm_v0` … `sm_v3`, Lab 6 dùng `sm_rows`, `sm_online`, `sm_rows_at`. Khi `ncu --kernel-name` không bắt được kernel nào, việc đầu tiên là kiểm bạn đang chạy file của bộ nào.

## Bài giảng 1 — Softmax trên GPU: từ ba lượt đọc xuống một lượt

Mục tiêu: tuần 12 cho bạn reduction (cây trong shared, warp shuffle) và roofline; tuần 13 cho bạn tiling và shared memory. Bài này ghép chúng lại cho một phép mà mọi transformer chạy ở mỗi lớp: softmax theo hàng. Bạn sẽ đếm được số byte mỗi cách cài đặt phải kéo qua DRAM, hiểu vì sao phải trừ max, tự dẫn ra online softmax (gộp max và tổng vào một lượt), viết kernel mỗi hàng một block hoặc một warp, và thấy vì sao chính phép gộp này cho phép FlashAttention không bao giờ ghi ma trận điểm ra DRAM. Mỗi mục có đoạn **Khác CPU ở đâu**.

Ghi chú về code: như tuần 12 và 13, file `softmax_demo.cu` **chưa biên dịch bằng nvcc** (máy ảo dùng khi viết bài không có GPU, không có nvcc). Phần host và phần device đã qua `clang++ -x cuda -std=c++17 --cuda-host-only -fsyntax-only -Wall -Wextra` và `--cuda-device-only` (clang 18, `--cuda-gpu-arch=sm_90` vì clang 18 chưa biết `sm_120`) với header thật của CUDA 12.0 và với header giả khai báo thêm `__shfl_xor_sync`, `__expf`, `fmaxf`; không lỗi, không cảnh báo. Trên PC vẫn biên dịch bằng `-arch=sm_120`. File dùng `cuda_check.h` của tuần 11. Code python (numpy 2.5) và C (gcc 13.3) đã chạy thật trên máy ảo dùng khi viết bài; số trên máy bạn sẽ khác. Bài không có số đo GPU nào: mọi thời gian GPU là cận dưới tính từ 448 GB/s.

### 1. Softmax theo hàng và vì sao phải trừ max

**Vì sao cần:** attention tính một hàng điểm cho mỗi query rồi softmax hàng đó thành trọng số; lớp cuối của LLM softmax một hàng logits dài bằng từ vựng. Công thức trong sách là e mũ chia tổng, nhưng viết y nguyên thì float32 tràn số ngay khi điểm vượt khoảng 88. Mọi kernel softmax thật đều trừ max trước, và chính bước trừ max đó là thứ làm softmax tốn thêm một lượt đọc.

**Trực giác:** softmax chỉ quan tâm điểm nào hơn điểm nào bao nhiêu, không quan tâm mốc. Cộng hay trừ cùng một số vào cả hàng thì kết quả không đổi, vì thừa số chung bị rút gọn ở tử và mẫu. Chọn mốc là max thì số mũ lớn nhất bằng 0: không số hạng nào vượt 1, và mẫu luôn ít nhất bằng 1. Giống cân đồ bằng cách so với vật nặng nhất thay vì cân tuyệt đối trên một cân dễ quá tải.

**Ví dụ tính tay:**

1. x = (1, 2, 3): e¹ = 2,718, e² = 7,389, e³ = 20,086; tổng 30,193. Softmax = (0,0900; 0,2447; 0,6652).
2. Trừ max m = 3: x − m = (−2, −1, 0), e mũ = (0,1353; 0,3679; 1); tổng 1,5032. Chia ra đúng (0,0900; 0,2447; 0,6652) như trên.
3. x = (1000, 1001, 1002): số float32 lớn nhất là 3,40 × 10³⁸ ≈ e^88,72, nên e¹⁰⁰⁰ = inf, và inf / inf = NaN. Trừ max được (−2, −1, 0): đúng kết quả của bước 2.
4. x = (−1000, −1001, −1002): e⁻¹⁰⁰⁰ tròn về 0 (số float32 dương nhỏ nhất cỡ 1,4 × 10⁻⁴⁵ ≈ e^−103), nên 0 / 0 = NaN. Trừ max được (0, −1, −2): kết quả là (0,6652; 0,2447; 0,0900).

**Công thức:**

```latex
\mathrm{softmax}(x)_i = \frac{e^{x_i}}{\sum_{j=1}^{C} e^{x_j}} = \frac{e^{x_i - m}}{\sum_{j=1}^{C} e^{x_j - m}}, \qquad m = \max_{j} x_j, \qquad 1 \le \sum_{j=1}^{C} e^{x_j - m} \le C
```

**Code** (python + numpy, `stable_demo.py`):

```python
# stable_demo.py - softmax ngay tho va softmax tru max, float32
import numpy as np
np.seterr(all="ignore")                      # de thay inf/nan thay vi canh bao

def softmax_ngay_tho(x):
    e = np.exp(x)
    return e / e.sum()

def softmax_tru_max(x):
    e = np.exp(x - x.max())
    return e / e.sum()

for x in ([1.0, 2.0, 3.0], [1000.0, 1001.0, 1002.0], [-1000.0, -1001.0, -1002.0]):
    x = np.array(x, dtype=np.float32)
    print(f"x = {x}")
    print(f"   ngay tho: {softmax_ngay_tho(x)}")
    print(f"   tru max : {softmax_tru_max(x)}")

f32 = np.finfo(np.float32)
print(f"float32 lon nhat = {f32.max:.4e}, ln(max) = {np.log(f32.max):.2f}")
print(f"exp(88) = {np.exp(np.float32(88)):.4e}, exp(89) = {np.exp(np.float32(89))}")
print(f"exp(-100) = {np.exp(np.float32(-100)):.3e}, exp(-104) = {np.exp(np.float32(-104))}")
```

Kết quả thật:

```bash
x = [1. 2. 3.]
   ngay tho: [0.09003058 0.24472846 0.66524094]
   tru max : [0.09003057 0.24472846 0.66524094]
x = [1000. 1001. 1002.]
   ngay tho: [nan nan nan]
   tru max : [0.09003057 0.24472846 0.66524094]
x = [-1000. -1001. -1002.]
   ngay tho: [nan nan nan]
   tru max : [0.66524094 0.24472846 0.09003057]
float32 lon nhat = 3.4028e+38, ln(max) = 88.72
exp(88) = 1.6516e+38, exp(89) = inf
exp(-100) = 3.784e-44, exp(-104) = 0.0
```

Đọc kết quả: dòng đầu, hai cách khác nhau ở chữ số thứ 8 (sai số làm tròn float32). Hai hàng sau, bản ngây thơ ra NaN dù điểm chỉ cách nhau 1 đơn vị. exp(−100) = 3,8 × 10⁻⁴⁴ đã là số dưới chuẩn (subnormal), exp(−104) tròn về 0.

**Khác CPU ở đâu:** về số học thì không khác: float32 tràn ở cùng ngưỡng trên mọi máy. Khác ở hàm exp. Trên CPU, `expf` của thư viện C cho kết quả gần đúng tới vài ulp. Trong kernel CUDA bạn có thêm `__expf`, được [tài liệu CUDA Math API](https://docs.nvidia.com/cuda/cuda-math-api/cuda_math_api/group__CUDA__MATH__INTRINSIC__SINGLE.html) mô tả là phép mũ "nhanh, gần đúng" (fast approximate), chạy trên phần cứng chuyên cho hàm đặc biệt. `softmax_demo.cu` ở mục 4 dùng `__expf`; trừ max càng quan trọng hơn ở đây, vì sai số của phép mũ gần đúng được nói là phụ thuộc vào độ lớn của đối số (xem bảng Intrinsic Functions trong CUDA C++ Programming Guide mà trang trên trỏ tới), và sau khi trừ max mọi đối số đều ≤ 0.

**Liên hệ AI:** hàm `softmax` trong code numpy của AI tuần 12 (attention, GQA) viết đúng `z - z.max(-1, keepdims=True)`; `F.softmax` của PyTorch cũng trừ max bên trong. Mask nhân quả đặt điểm bằng −inf: e^(−inf − m) = 0 là đúng ý, nhưng nếu một hàng bị che hết thì m = −inf và −inf − (−inf) = NaN. Hàm `rescale` của kernel ở mục 4 chỉ chặn một trường hợp gần giống: đoạn rỗng, tức cặp (−inf, 0) của luồng không có phần tử nào. Một hàng thật sự bị che hết vẫn ra NaN ở cả bốn kernel; kernel attention thật phải kiểm riêng (ví dụ m = −inf thì ghi 0).

### 2. Đếm byte: softmax là bài toán của bộ nhớ

**Vì sao cần:** trước khi viết kernel, hãy biết nó nhanh nhất được bao nhiêu. Roofline của tuần 12 (mục 6) nói: kernel nào làm ít phép tính trên mỗi byte thì thời gian chỉ phụ thuộc số byte qua DRAM. Softmax là một kernel như vậy, nên mọi cải tiến ở bài này đều là cắt bớt lượt đọc.

**Trực giác:** bản trừ max có ba việc nối đuôi: tìm max, tính tổng e mũ (cần max), ghi kết quả (cần tổng). Mỗi việc là một lượt đi qua hàng. Nếu hàng phải lấy từ kho (DRAM) mỗi lượt thì bạn trả tiền vận chuyển ba lần. Có hai cách bớt: gộp hai lượt đầu thành một (online softmax, mục 3), hoặc giữ cả hàng trên chip sau lần đọc đầu (kernel fused, mục 4). [Milakov và Gimelshein (2018)](https://arxiv.org/abs/1805.02867) đếm đúng kiểu này: softmax trừ max cần 4 lần truy cập bộ nhớ mỗi phần tử (3 đọc, 1 ghi), bản online cần 3.

**Ví dụ tính tay** (4096 hàng × 4096 cột float32 = 64 MiB, lớn hơn L2 32 MB, nên mỗi lượt đi qua cả ma trận phải ra DRAM):

1. Viết từng phép như numpy: `m = max(x)` đọc 1; `t = x - m` đọc 1 ghi 1; `e = exp(t)` đọc 1 ghi 1; `s = sum(e)` đọc 1; `y = e / s` đọc 1 ghi 1. Tổng 5 đọc + 3 ghi = 8 × 4 B = 32 B mỗi phần tử, 512 MiB, ít nhất 512 MiB / 448 GB/s = 1,198 ms.
2. Ba lượt riêng (max, tổng, ghi), mỗi lượt đọc lại x từ DRAM: 3 đọc + 1 ghi = 16 B mỗi phần tử, 256 MiB, ít nhất 0,599 ms.
3. Online: một lượt tính max và tổng cùng lúc, một lượt ghi: 2 đọc + 1 ghi = 12 B, 192 MiB, ít nhất 0,449 ms.
4. Fused (hàng nằm trong thanh ghi sau lần đọc đầu): 1 đọc + 1 ghi = 8 B, 128 MiB, ít nhất 0,300 ms. Không thể ít hơn: đầu vào phải đọc ít nhất một lần, đầu ra phải ghi ít nhất một lần.
5. Phép tính: đếm thô 5 phép mỗi phần tử (so sánh, trừ, exp tính là 1, cộng, nhân nghịch đảo). Cường độ số học của bản fused = 5 / 8 ≈ 0,62 FLOP/byte, thấp hơn điểm gãy 43 FLOP/byte của RTX 5060 khoảng 70 lần. Trần tính toán là 0,0044 ms, trần bộ nhớ 0,300 ms: phép tính gần như miễn phí.

Một điểm tinh tế: "ba lượt" chỉ tốn 16 B khi mỗi lượt đi qua **cả ma trận** (ba kernel nối đuôi). Nếu ba lượt nằm trong **cùng một block**, block đọc lại 16 KB vừa đọc. Theo mục 5 tuần 12, một SM giữ tối đa 6 block 256 luồng, tức 6 × 16 KB = 96 KB mỗi SM, 30 SM là khoảng 2,9 MB đang được xử lý cùng lúc, nhỏ hơn L2 32 MB nhiều. Vì vậy dự đoán (chưa đo) là lượt 2 và 3 của kernel (1) ở mục 4 phần lớn trúng L1 hoặc L2, và số byte DRAM gần 8 B chứ không phải 16 B. Lab 5 kiểm bằng `ncu --metrics dram__bytes_read.sum` (mục 7 tuần 12).

**Công thức** (R hàng, C cột, b byte mỗi số, k\_r lượt đọc và k\_w lượt ghi qua DRAM):

```latex
t \ge \frac{(k_r + k_w)\, R\, C\, b}{BW}, \qquad (k_r, k_w) = (5,3),\ (3,1),\ (2,1),\ (1,1) \;\Rightarrow\; 1{,}198;\ 0{,}599;\ 0{,}449;\ 0{,}300\ \text{ms} \quad (R = C = 4096,\ b = 4,\ BW = 448\ \text{GB/s})
```

**Code 1** (python thuần, `bytes_demo.py`):

```python
# bytes_demo.py - dem byte DRAM cua softmax theo hang, so voi roofline RTX 5060
BW = 448e9                     # byte/s
PEAK = 19.2e12                 # FP32 FLOP/s (tuan 12)
R, C, B = 4096, 4096, 4        # 4096 hang x 4096 cot float32
N = R * C
MiB = 2**20
cach = [
    ("5 phep rieng (max,tru,exp,tong,chia)", 5, 3, R * 4 * 2), # nhu viet tung dong numpy
    ("3 luot rieng (max / tong / ghi)    ", 3, 1, R * 4 * 2),   # +ghi/doc mang max, tong (nho)
    ("online: 1 luot (m,d) + 1 luot ghi  ", 2, 1, R * 4 * 2),
    ("fused: hang nam tren chip          ", 1, 1, 0),
]
print(f"ma tran {R} x {C} float32 = {N*B/MiB:.0f} MiB; L2 = 32 MB -> moi luot qua ca ma tran phai di ra DRAM")
for ten, doc, ghi, phu in cach:
    byte = (doc + ghi) * N * B + phu
    t = byte / BW
    print(f"{ten}: doc {doc}x + ghi {ghi}x = {byte/MiB:6.1f} MiB -> >= {t*1e3:.3f} ms ({(doc+ghi)*B} B/phan tu)")
flop = 5                       # so sanh max, tru, exp (tinh 1), cong, chia: dem tho
print(f"cuong do so hoc ban fused: {flop} FLOP / 8 B = {flop/8:.2f} FLOP/byte; diem gay = {PEAK/BW:.0f} FLOP/byte")
print(f"=> tran tinh toan {N*flop/PEAK*1e3:.4f} ms, tran bo nho {2*N*B/BW*1e3:.3f} ms: bo nho chiem {2*N*B/BW/(N*flop/PEAK):.0f} lan")
```

Kết quả thật:

```bash
ma tran 4096 x 4096 float32 = 64 MiB; L2 = 32 MB -> moi luot qua ca ma tran phai di ra DRAM
5 phep rieng (max,tru,exp,tong,chia): doc 5x + ghi 3x =  512.0 MiB -> >= 1.198 ms (32 B/phan tu)
3 luot rieng (max / tong / ghi)    : doc 3x + ghi 1x =  256.0 MiB -> >= 0.599 ms (16 B/phan tu)
online: 1 luot (m,d) + 1 luot ghi  : doc 2x + ghi 1x =  192.0 MiB -> >= 0.449 ms (12 B/phan tu)
fused: hang nam tren chip          : doc 1x + ghi 1x =  128.0 MiB -> >= 0.300 ms (8 B/phan tu)
cuong do so hoc ban fused: 5 FLOP / 8 B = 0.62 FLOP/byte; diem gay = 43 FLOP/byte
=> tran tinh toan 0.0044 ms, tran bo nho 0.300 ms: bo nho chiem 69 lan
```

**Code 2** (C, `softmax_cpu_demo.c`: cùng ba cách trên CPU, một luồng, để so với GPU):

```c
// softmax_cpu_demo.c - softmax theo hang tren CPU, 1 luong: gcc -O2 softmax_cpu_demo.c -o softmax_cpu_demo -lm
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

enum { R = 4096, C = 4096 };

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

// (a) tung phep rieng nhu numpy: m = max; t = x - m; e = exp(t); s = sum(e); y = e / s  (2 mang tam ca ma tran)
static void tung_phep(const float* x, float* y, float* t, float* e) {
    static float m[R], s[R];
    for (int r = 0; r < R; r++) { float v = -INFINITY; for (int c = 0; c < C; c++) v = fmaxf(v, x[(size_t)r*C+c]); m[r] = v; }
    for (size_t i = 0; i < (size_t)R*C; i++) t[i] = x[i] - m[i / C];
    for (size_t i = 0; i < (size_t)R*C; i++) e[i] = expf(t[i]);
    for (int r = 0; r < R; r++) { float v = 0; for (int c = 0; c < C; c++) v += e[(size_t)r*C+c]; s[r] = v; }
    for (size_t i = 0; i < (size_t)R*C; i++) y[i] = e[i] / s[i / C];
}

// (b) ba luot tren tung hang: max, tong exp, ghi
static void ba_luot(const float* x, float* y) {
    for (int r = 0; r < R; r++) {
        const float* a = x + (size_t)r * C; float* o = y + (size_t)r * C;
        float m = -INFINITY; for (int c = 0; c < C; c++) m = fmaxf(m, a[c]);
        float d = 0;         for (int c = 0; c < C; c++) d += expf(a[c] - m);
        float inv = 1.0f / d; for (int c = 0; c < C; c++) o[c] = expf(a[c] - m) * inv;
    }
}

// (c) online: mot luot tinh (m, d), mot luot ghi
static void online(const float* x, float* y) {
    for (int r = 0; r < R; r++) {
        const float* a = x + (size_t)r * C; float* o = y + (size_t)r * C;
        float m = -INFINITY, d = 0;
        for (int c = 0; c < C; c++) {
            float mn = fmaxf(m, a[c]);
            d = d * expf(m - mn) + expf(a[c] - mn);
            m = mn;
        }
        float inv = 1.0f / d; for (int c = 0; c < C; c++) o[c] = expf(a[c] - m) * inv;
    }
}

static double sai_so(const float* x, const float* y) {     // so voi double, 64 hang dau
    double worst = 0;
    for (int r = 0; r < 64; r++) {
        const float* a = x + (size_t)r * C; double m = -INFINITY, d = 0;
        for (int c = 0; c < C; c++) if (a[c] > m) m = a[c];
        for (int c = 0; c < C; c++) d += exp(a[c] - m);
        for (int c = 0; c < C; c++) { double e = fabs(y[(size_t)r*C+c] - exp(a[c] - m) / d); if (e > worst) worst = e; }
    }
    return worst;
}

int main(void) {
    size_t n = (size_t)R * C;
    float *x = malloc(n * 4), *y = malloc(n * 4), *t = malloc(n * 4), *e = malloc(n * 4);
    srand(1);
    for (size_t i = 0; i < n; i++) x[i] = 20.0f * ((float)rand() / RAND_MAX) - 10.0f;
    for (size_t i = 0; i < n; i++) y[i] = t[i] = e[i] = 0;          // cham trang truoc khi do
    const char* ten[3] = {"(a) tung phep rieng", "(b) ba luot / hang ", "(c) online / hang  "};
    const double byte[3] = {32.0, 16.0, 12.0};                        // B/phan tu theo mo hinh DRAM (bytes_demo.py)
    for (int k = 0; k < 3; k++) {
        double best = 1e9;
        for (int rep = 0; rep < 3; rep++) {
            double t0 = now();
            if (k == 0) tung_phep(x, y, t, e); else if (k == 1) ba_luot(x, y); else online(x, y);
            double dt = now() - t0; if (dt < best) best = dt;
        }
        printf("%s: %7.1f ms, %5.2f ns/phan tu, \"bang thong theo mo hinh\" %5.1f GB/s, sai so %.1e\n",
               ten[k], best * 1e3, best * 1e9 / n, byte[k] * n / best / 1e9, sai_so(x, y));
    }
    return 0;
}
```

Kết quả thật (máy ảo dùng khi viết bài, số trên máy bạn sẽ khác; `gcc -O2`, không `-ffast-math`):

```bash
(a) tung phep rieng:   185.1 ms, 11.03 ns/phan tu, "bang thong theo mo hinh"   2.9 GB/s, sai so 2.3e-08
(b) ba luot / hang :   164.1 ms,  9.78 ns/phan tu, "bang thong theo mo hinh"   1.6 GB/s, sai so 2.3e-08
(c) online / hang  :   336.5 ms, 20.06 ns/phan tu, "bang thong theo mo hinh"   0.6 GB/s, sai so 2.3e-08
```

Đọc kết quả: cả ba cách đều đúng (sai số 2,3 × 10⁻⁸ so với double). Nhưng thứ tự tốc độ ngược với bảng byte: bản online, ít lượt đọc hơn, lại chậm gấp đôi bản ba lượt. "Băng thông" chỉ 0,6–2,9 GB/s, rất xa giới hạn RAM của máy, nghĩa là một lõi CPU không hề bị chặn bởi bộ nhớ ở đây: nó bị chặn bởi số lần gọi `expf`, khoảng 10 ns mỗi phần tử.

**Khác CPU ở đâu:** trên CPU, một hàng 16 KB nằm gọn trong L1/L2 của lõi sau lượt đầu, nên lượt 2 và 3 gần như không tốn byte RAM; cái đắt là phép tính. Bản online gọi `expf` 3 lần mỗi phần tử (2 trong lượt 1, 1 khi ghi) so với 2 lần của bản ba lượt, và vòng lặp có phụ thuộc nối tiếp qua (m, d) nên gcc không vector hoá được, nên chậm hơn. GPU ngược lại: 30 SM làm phép tính nhanh hơn byte đến khoảng 70 lần (bước 5), nên thêm một `__expf` mỗi phần tử không đáng kể, còn bớt một lượt đọc DRAM lại thấy ngay. Cùng một thuật toán, CPU và GPU có thể xếp hạng ngược nhau: luôn tính roofline cho đúng máy.

**Liên hệ AI:** viết softmax bằng từng phép PyTorch (`x - x.max(...)`, `.exp()`, `.sum(...)`, `/`) thì mỗi phép là một kernel riêng và bạn trả đúng 32 B mỗi phần tử như dòng 1, gấp 4 lần bản fused. `F.softmax` là một kernel. Đây cũng là lý do `torch.compile` và Triton (Bài giảng 2) được dùng nhiều cho các chuỗi phép theo từng phần tử: cái họ tiết kiệm là byte, không phải FLOP.

### 3. Online softmax: gộp max và tổng vào một lượt

**Vì sao cần:** lượt tính tổng phải chờ max của cả hàng. Nếu tính được tổng khi max còn đang thay đổi thì bớt được một lượt đọc (16 B xuống 12 B ở mục 2). Quan trọng hơn, cách làm này cho một phép gộp hai đoạn bất kỳ, thoả đúng điều kiện mà reduction theo cây của tuần 12 cần. Đây là thuật toán 3 trong [Milakov và Gimelshein (2018)](https://arxiv.org/abs/1805.02867); bài báo đo trên Tesla V100 và báo softmax nhanh hơn tới 1,3 lần, softmax gộp với top-k nhanh hơn tới 5 lần.

**Trực giác:** bạn cộng dồn e^(x − m) với m là max **tới lúc đó**. Gặp một số lớn hơn m thì mốc đổi, và mọi số hạng đã cộng đều lệch mốc cùng một lượng. Không cần nhớ từng số hạng: nhân cả tổng với e^(m\_cũ − m\_mới) là đổi mốc cho tất cả cùng lúc. Giống đổi tiền: có sẵn tổng bằng đô la, tỷ giá đổi thì nhân cả tổng một lần, không phải đổi lại từng tờ.

**Ví dụ tính tay** (x = (3, 1, 5, 2); bắt đầu m = −inf, d = 0):

1. x = 3: m = 3; d = 0 · e^(−inf) + e⁰ = 1.
2. x = 1: m vẫn 3; d = 1 + e⁻² = 1 + 0,135335 = 1,135335.
3. x = 5: m đổi thành 5; tổng cũ đổi mốc: 1,135335 · e⁻² = 0,153651; cộng e⁰ = 1 → d = 1,153651.
4. x = 2: d = 1,153651 + e⁻³ = 1,153651 + 0,049787 = 1,203438.
5. Kiểm: tính ba lượt với m = 5: e⁻² + e⁻⁴ + e⁰ + e⁻³ = 0,135335 + 0,018316 + 1 + 0,049787 = 1,203438. Trùng. Softmax = e^(x − 5) / 1,203438 = (0,1125; 0,0152; 0,8310; 0,0414).
6. Gộp hai đoạn: nửa đầu (3, 1) cho (m, d) = (3; 1,135335), nửa sau (5, 2) cho (5; 1,049787). Gộp: m = 5, d = 1,135335 · e⁻² + 1,049787 · e⁰ = 0,153651 + 1,049787 = 1,203438. Cũng trùng: hai luồng có thể làm hai nửa rồi gộp.

**Công thức** (cập nhật từng phần tử, và gộp hai cặp):

```latex
m_j = \max(m_{j-1}, x_j), \quad d_j = d_{j-1}\, e^{m_{j-1} - m_j} + e^{x_j - m_j}; \qquad (m_1, d_1) \oplus (m_2, d_2) = \big(M,\; d_1 e^{m_1 - M} + d_2 e^{m_2 - M}\big),\ M = \max(m_1, m_2)
```

Phép ⊕ có tính kết hợp và giao hoán (về toán; về float thì chỉ gần đúng, như phép cộng ở mục 8 Bài giảng 2 tuần 12), nên chia hàng cho bao nhiêu luồng, gộp theo thứ tự nào cũng ra cùng (m, d). Cặp (−inf, 0) là phần tử trung hoà, dùng cho luồng không có phần tử nào.

**Code** (python + numpy, `online_demo.py`: in từng bước của ví dụ trên, rồi chia 4096 số cho 256 "luồng" và gộp theo cây như một block):

```python
# online_demo.py - online softmax (Milakov & Gimelshein 2018) va phep gop hai cap (m, d)
import math
import numpy as np

def online(xs, in_buoc=False):
    m, d = -math.inf, 0.0
    for j, x in enumerate(xs):
        m_moi = max(m, x)
        d = d * math.exp(m - m_moi) + math.exp(x - m_moi)   # exp(-inf) = 0 o buoc dau
        m = m_moi
        if in_buoc:
            print(f"  j={j} x={x}: m = {m}, d = {d:.6f}")
    return m, d

def gop(a, b):                       # (m1, d1) + (m2, d2) -> cap cua ca hai doan
    (m1, d1), (m2, d2) = a, b
    m = max(m1, m2)
    if m == -math.inf:
        return m, 0.0
    return m, d1 * math.exp(m1 - m) + d2 * math.exp(m2 - m)

x = [3.0, 1.0, 5.0, 2.0]
print("(1) tung buoc tren x =", x)
m, d = online(x, True)
print(f"  ket qua: m = {m}, d = {d:.6f}; ba luot cho d = {sum(math.exp(v - max(x)) for v in x):.6f}")
print("  softmax =", [round(math.exp(v - m) / d, 6) for v in x])

a, b = online(x[:2]), online(x[2:])
print(f"(2) nua dau {a[0]}, {a[1]:.6f}; nua sau {b[0]}, {b[1]:.6f}; gop -> {gop(a, b)[0]}, {gop(a, b)[1]:.6f}")

rng = np.random.default_rng(0)
v = (rng.normal(size=4096) * 10).astype(np.float32)
ref = np.exp(v.astype(np.float64) - v.max()); ref /= ref.sum()
# 256 "luong": luong t lo cac phan tu t, t+256, ... roi gop theo cay (giong block 256 luong)
cap = [online(v[t::256].tolist()) for t in range(256)]
while len(cap) > 1:
    cap = [gop(cap[i], cap[i + 1]) for i in range(0, len(cap), 2)]
m, d = cap[0]
out = np.exp(v.astype(np.float64) - m) / d
print(f"(3) 4096 so, 256 luong + gop cay: m = {m:.4f} (dung {v.max():.4f}), sai so lon nhat {np.abs(out - ref).max():.2e}")
print(f"    tong softmax = {out.sum():.10f}")
```

Kết quả thật:

```bash
(1) tung buoc tren x = [3.0, 1.0, 5.0, 2.0]
  j=0 x=3.0: m = 3.0, d = 1.000000
  j=1 x=1.0: m = 3.0, d = 1.135335
  j=2 x=5.0: m = 5.0, d = 1.153651
  j=3 x=2.0: m = 5.0, d = 1.203438
  ket qua: m = 5.0, d = 1.203438; ba luot cho d = 1.203438
  softmax = [0.112457, 0.015219, 0.830953, 0.041371]
(2) nua dau 3.0, 1.135335; nua sau 5.0, 1.049787; gop -> 5.0, 1.203438
(3) 4096 so, 256 luong + gop cay: m = 32.5720 (dung 32.5720), sai so lon nhat 4.44e-16
    tong softmax = 1.0000000000
```

Python tính bằng double nên sai số ở (3) là 4 × 10⁻¹⁶; điều nó chứng minh là thuật toán đúng với cách chia luồng và gộp cây mà kernel (2) ở mục 4 dùng, không phải độ chính xác float32.

**Khác CPU ở đâu:** trên CPU một luồng, online softmax là một vòng lặp nối tiếp, và mục 2 đã thấy nó chậm hơn bản ba lượt (20,1 so với 9,8 ns mỗi phần tử). Trên GPU, giá trị thật của nó là phép gộp ⊕: 256 luồng mỗi luồng tự giữ một cặp (m, d), rồi gộp theo cây bằng `__shfl_xor_sync` y như cây tổng của tuần 12. Chỉ khác là mỗi bước trao đổi hai số thay vì một.

**Liên hệ AI:** cặp (m, d) là một "bản tóm tắt" đủ để tiếp tục softmax mà không cần nhìn lại dữ liệu cũ. Mục 5 thêm vào đó một vector nữa và được FlashAttention. Cùng mẹo đó cũng có trong LayerNorm (tính trung bình và phương sai trong một lượt bằng thuật toán Welford, cũng có phép gộp hai đoạn) và trong log-sum-exp của cross-entropy, vốn là m + ln d.

### 4. Kernel: mỗi hàng một block hoặc một warp

**Vì sao cần:** mục 2 nói kernel tốt nhất chỉ đọc mỗi số một lần và ghi một lần. Muốn vậy phải trả lời câu hỏi đầu tiên của mọi kernel theo hàng: **ai giữ một hàng?** Câu trả lời quyết định hàng có nằm vừa trên chip không, reduction cần shuffle hay cần cả shared và `__syncthreads()`, và mỗi lệnh đọc có coalesced không.

**Trực giác:** hàng ngắn (tới khoảng 1.024 số) giao cho một warp: 32 lane chia nhau hàng, mỗi lane giữ C / 32 số trong thanh ghi, max và tổng đều là 5 bước `__shfl_xor_sync`, không cần shared, không cần `__syncthreads()`. Hàng dài hơn (vài nghìn số) giao cho một block: mỗi warp tự gộp bằng shuffle, rồi 8 kết quả của 8 warp gặp nhau qua 32 ô shared, như bản 4 của tuần 12. Hàng rất dài (logits của từ vựng hàng trăm nghìn số) không vừa thanh ghi của một block nữa: khi đó dùng bản online hai lượt, hoặc chia một hàng cho nhiều block rồi gộp các cặp (m, d) bằng phép ⊕ ở mục 3. File dưới đây có bốn kernel:

- (1) `softmax_3luot`: block/hàng, ba lượt đọc hàng từ bộ nhớ toàn cục.
- (2) `softmax_online`: block/hàng, lượt 1 tính (m, d) theo mục 3, lượt 2 ghi.
- (3) `softmax_fused_block`: block/hàng, cả hàng nằm trong thanh ghi: đọc 1 lần, ghi 1 lần.
- (4) `softmax_fused_warp`: warp/hàng cho hàng 1.024 số, cũng đọc 1 ghi 1.

**Ví dụ tính tay** (C = 4096, block 256 luồng = 8 warp):

1. Mỗi luồng giữ 4096 / 256 = 16 số. Luồng t đọc các chỉ số t, t + 256, t + 512, …: ở mỗi lệnh, 32 lane của một warp đọc 32 float liền nhau = 128 B = 4 sector, hiệu suất 100% (mục 2 tuần 12). Nếu thay vào đó cho luồng t đọc một đoạn liền 16 số (chỉ số 16t + k), hai lane cạnh nhau cách nhau 64 B và mỗi lệnh chạm 32 sector cho 128 B cần dùng: hiệu suất 12,5%. Đây là cái bẫy "chia đoạn liền kiểu OpenMP" của tuần 12.
2. Thanh ghi: 16 float của hàng cộng vài biến, nằm thoải mái dưới 255 thanh ghi mỗi luồng. Kernel (4) với C = 1024: mỗi lane giữ 1024 / 32 = 32 float. Số thanh ghi thật xem bằng `-Xptxas -v` (mục 5 tuần 12).
3. Shared: `block_max` và `block_sum` mỗi hàm 32 × 4 B = 128 B, `block_md` 2 × 128 B = 256 B. Rất nhỏ so với 100 KB mỗi SM, nên occupancy bị chặn bởi số luồng (1.536 / 256 = 6 block mỗi SM) hoặc thanh ghi, không phải bởi shared.
4. Lưới: 4096 hàng = 4096 block; 30 SM × 6 block = 180 block chạy cùng lúc, tức khoảng 4096 / 180 ≈ 22,8 đợt. Kernel (4): 16.384 hàng, 8 hàng mỗi block, 2.048 block.
5. Đồng bộ: kernel (3) làm hai reduction cấp block, mỗi cái hai `__syncthreads()`, tổng 4 lần mỗi hàng. Kernel (4) không có lần nào.

**Công thức** (luồng t của block NT luồng, phần tử thứ k của nó; hàng nằm vừa thanh ghi khi C / NT nhỏ):

```latex
c(t, k) = t + k \cdot NT, \quad k = 0, 1, \dots, \tfrac{C}{NT} - 1; \qquad \text{số/luồng} = \frac{C}{NT} = \frac{4096}{256} = 16, \qquad \text{số/lane (warp/hàng)} = \frac{C}{32} = \frac{1024}{32} = 32
```

**Code** (CUDA, `softmax_demo.cu`, file đầy đủ; `main` chạy hai cỡ cùng 64 MiB, kiểm 16 hàng với CPU tính bằng double, đo bằng `cudaEvent` như tuần 11):

```cpp
// softmax_demo.cu - softmax theo hang: 3 luot, online, fused (block/hang), fused (warp/hang)
// nvcc -O3 -arch=sm_120 -lineinfo softmax_demo.cu -o softmax_demo      (can cuda_check.h cua tuan 11)
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "cuda_check.h"

constexpr unsigned FULL = 0xffffffffu;

// ---------- reduction trong warp va trong block (tuan 12, Bai giang 2, muc 6) ----------
__device__ __forceinline__ float warp_max(float v) {
    for (int off = 16; off > 0; off >>= 1) v = fmaxf(v, __shfl_xor_sync(FULL, v, off));
    return v;                                   // XOR: moi lane deu giu ket qua
}
__device__ __forceinline__ float warp_sum(float v) {
    for (int off = 16; off > 0; off >>= 1) v += __shfl_xor_sync(FULL, v, off);
    return v;
}
// d * exp(m - mn), an toan khi m = -inf (doan rong: d = 0)
__device__ __forceinline__ float rescale(float d, float m, float mn) {
    return (m == -INFINITY) ? 0.0f : d * __expf(m - mn);
}
// gop cap (m, d) cua 32 lane: phep gop o muc 3, ap dung 5 lan theo cay XOR
__device__ __forceinline__ void warp_md(float& m, float& d) {
    for (int off = 16; off > 0; off >>= 1) {
        float m2 = __shfl_xor_sync(FULL, m, off);
        float d2 = __shfl_xor_sync(FULL, d, off);
        float mn = fmaxf(m, m2);
        d = rescale(d, m, mn) + rescale(d2, m2, mn);
        m = mn;
    }
}

// NT = so luong cua block (boi cua 32, <= 1024). Moi warp ghi ket qua vao sh, roi MOI warp
// tu gop lai sh -> moi luong deu co ket qua, khong can phat lai.
template <int NT> __device__ float block_max(float v) {
    __shared__ float sh[32];
    int lane = threadIdx.x % 32, w = threadIdx.x / 32;
    v = warp_max(v);
    if (lane == 0) sh[w] = v;
    __syncthreads();
    v = warp_max(lane < NT / 32 ? sh[lane] : -INFINITY);
    __syncthreads();                            // de lan goi sau khong ghi de sh khi warp khac con doc
    return v;
}
template <int NT> __device__ float block_sum(float v) {
    __shared__ float sh[32];
    int lane = threadIdx.x % 32, w = threadIdx.x / 32;
    v = warp_sum(v);
    if (lane == 0) sh[w] = v;
    __syncthreads();
    v = warp_sum(lane < NT / 32 ? sh[lane] : 0.0f);
    __syncthreads();
    return v;
}
template <int NT> __device__ void block_md(float& m, float& d) {
    __shared__ float sm[32], sd[32];
    int lane = threadIdx.x % 32, w = threadIdx.x / 32;
    warp_md(m, d);
    if (lane == 0) { sm[w] = m; sd[w] = d; }
    __syncthreads();
    m = lane < NT / 32 ? sm[lane] : -INFINITY;
    d = lane < NT / 32 ? sd[lane] : 0.0f;
    warp_md(m, d);
    __syncthreads();
}

// ---------- (1) ba luot: mot block mot hang, doc hang tu bo nho toan cuc 3 lan ----------
template <int NT> __global__ void softmax_3luot(const float* x, float* y, int C) {
    const float* a = x + (size_t)blockIdx.x * C;
    float* o = y + (size_t)blockIdx.x * C;
    float m = -INFINITY;
    for (int c = threadIdx.x; c < C; c += NT) m = fmaxf(m, a[c]);          // luot 1: max
    m = block_max<NT>(m);
    float d = 0.0f;
    for (int c = threadIdx.x; c < C; c += NT) d += __expf(a[c] - m);       // luot 2: tong exp
    d = block_sum<NT>(d);
    float inv = 1.0f / d;
    for (int c = threadIdx.x; c < C; c += NT) o[c] = __expf(a[c] - m) * inv;  // luot 3: ghi
}

// ---------- (2) online: luot 1 tinh (m, d) cung luc, luot 2 ghi ----------
template <int NT> __global__ void softmax_online(const float* x, float* y, int C) {
    const float* a = x + (size_t)blockIdx.x * C;
    float* o = y + (size_t)blockIdx.x * C;
    float m = -INFINITY, d = 0.0f;
    for (int c = threadIdx.x; c < C; c += NT) {                             // luot 1: (m, d)
        float v = a[c];
        float mn = fmaxf(m, v);
        d = rescale(d, m, mn) + __expf(v - mn);
        m = mn;
    }
    block_md<NT>(m, d);
    float inv = 1.0f / d;
    for (int c = threadIdx.x; c < C; c += NT) o[c] = __expf(a[c] - m) * inv;  // luot 2: ghi
}

// ---------- (3) fused, mot block mot hang: hang nam trong thanh ghi, doc 1 lan, ghi 1 lan ----------
// C = NT * PER dung bang (vi du 256 * 16 = 4096). Moi luong giu PER so.
template <int NT, int PER> __global__ void softmax_fused_block(const float* x, float* y) {
    constexpr int C = NT * PER;
    const float* a = x + (size_t)blockIdx.x * C;
    float* o = y + (size_t)blockIdx.x * C;
    float v[PER];
    float m = -INFINITY;
#pragma unroll
    for (int k = 0; k < PER; k++) { v[k] = a[threadIdx.x + k * NT]; m = fmaxf(m, v[k]); }  // coalesced
    m = block_max<NT>(m);
    float d = 0.0f;
#pragma unroll
    for (int k = 0; k < PER; k++) { v[k] = __expf(v[k] - m); d += v[k]; }
    d = block_sum<NT>(d);
    float inv = 1.0f / d;
#pragma unroll
    for (int k = 0; k < PER; k++) o[threadIdx.x + k * NT] = v[k] * inv;
}

// ---------- (4) fused, mot warp mot hang (hang ngan, C = 32 * PER <= 1024) ----------
template <int PER> __global__ void softmax_fused_warp(const float* x, float* y, int R) {
    constexpr int C = 32 * PER;
    int row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    int lane = threadIdx.x % 32;
    if (row >= R) return;                       // ca warp cung thoat: shuffle ben duoi van du 32 lane
    const float* a = x + (size_t)row * C;
    float* o = y + (size_t)row * C;
    float v[PER];
    float m = -INFINITY;
#pragma unroll
    for (int k = 0; k < PER; k++) { v[k] = a[lane + 32 * k]; m = fmaxf(m, v[k]); }
    m = warp_max(m);                            // khong can shared, khong can __syncthreads
    float d = 0.0f;
#pragma unroll
    for (int k = 0; k < PER; k++) { v[k] = __expf(v[k] - m); d += v[k]; }
    d = warp_sum(d);
    float inv = 1.0f / d;
#pragma unroll
    for (int k = 0; k < PER; k++) o[lane + 32 * k] = v[k] * inv;
}

// ---------- host ----------
static double max_err(const std::vector<float>& x, const std::vector<float>& y, int R, int C) {
    double worst = 0;
    for (int r = 0; r < R; r += R / 16) {                    // kiem 16 hang
        const float* a = &x[(size_t)r * C];
        double m = -INFINITY, d = 0;
        for (int c = 0; c < C; c++) m = a[c] > m ? a[c] : m;
        for (int c = 0; c < C; c++) d += std::exp(a[c] - m);
        for (int c = 0; c < C; c++) {
            double e = std::fabs(y[(size_t)r * C + c] - std::exp(a[c] - m) / d);
            worst = e > worst ? e : worst;
        }
    }
    return worst;
}

template <class F> static float time_ms(F launch) {
    cudaEvent_t t0, t1;
    CUDA_CHECK(cudaEventCreate(&t0));
    CUDA_CHECK(cudaEventCreate(&t1));
    launch();                                                // khoi dong
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaEventRecord(t0));
    for (int i = 0; i < 20; i++) launch();
    CUDA_CHECK(cudaEventRecord(t1));
    CUDA_CHECK(cudaEventSynchronize(t1));
    CUDA_CHECK_LAUNCH();
    float ms = 0;
    CUDA_CHECK(cudaEventElapsedTime(&ms, t0, t1));
    CUDA_CHECK(cudaEventDestroy(t0));
    CUDA_CHECK(cudaEventDestroy(t1));
    return ms / 20;
}

static void report(const char* name, float ms, size_t n, const std::vector<float>& hx,
                   float* dy, int R, int C) {
    std::vector<float> hy(n);
    CUDA_CHECK(cudaMemcpy(hy.data(), dy, n * sizeof(float), cudaMemcpyDeviceToHost));
    double gbs = 8.0 * n / (ms * 1e-3) / 1e9;                // 8 B/phan tu = so byte toi thieu
    printf("%-28s %7.3f ms  %6.1f GB/s (tinh theo 8 B/phan tu)  sai so %.1e\n",
           name, ms, gbs, max_err(hx, hy, R, C));
}

int main() {
    constexpr int NT = 256;
    for (int pass = 0; pass < 2; pass++) {
        // pass 0: 4096 x 4096 (hang dai, block/hang); pass 1: 16384 x 1024 (hang ngan, warp/hang). Ca hai 64 MiB.
        const int R = pass == 0 ? 4096 : 16384, C = pass == 0 ? 4096 : 1024;
        const size_t n = (size_t)R * C;
        std::vector<float> hx(n);
        unsigned s = 1;
        for (size_t i = 0; i < n; i++) { s = s * 1664525u + 1013904223u; hx[i] = (s >> 8) * (20.0f / 16777216.0f) - 10.0f; }
        float *dx, *dy;
        CUDA_CHECK(cudaMalloc((void**)&dx, n * sizeof(float)));
        CUDA_CHECK(cudaMalloc((void**)&dy, n * sizeof(float)));
        CUDA_CHECK(cudaMemcpy(dx, hx.data(), n * sizeof(float), cudaMemcpyHostToDevice));
        printf("== %d hang x %d cot float32 (%zu MiB), tran 448 GB/s -> >= %.3f ms cho 8 B/phan tu\n",
               R, C, n * 4 >> 20, 8.0 * n / 448e9 * 1e3);

        float ms = time_ms([&] { softmax_3luot<NT><<<R, NT>>>(dx, dy, C); });
        report("(1) 3 luot, block/hang", ms, n, hx, dy, R, C);
        ms = time_ms([&] { softmax_online<NT><<<R, NT>>>(dx, dy, C); });
        report("(2) online, block/hang", ms, n, hx, dy, R, C);
        if (pass == 0) {
            ms = time_ms([&] { softmax_fused_block<NT, 4096 / NT><<<R, NT>>>(dx, dy); });
            report("(3) fused, block/hang", ms, n, hx, dy, R, C);
        } else {
            constexpr int WPB = NT / 32;                     // 8 warp = 8 hang moi block
            ms = time_ms([&] { softmax_fused_warp<1024 / 32><<<(R + WPB - 1) / WPB, NT>>>(dx, dy, R); });
            report("(4) fused, warp/hang", ms, n, hx, dy, R, C);
        }
        CUDA_CHECK(cudaFree(dx));
        CUDA_CHECK(cudaFree(dy));
    }
    return 0;
}
```

Chưa chạy trên RTX 5060. Điều chắc chắn là cận dưới: mọi kernel đều phải đọc và ghi 64 MiB, nên không kernel nào nhanh hơn 0,300 ms, và cột GB/s mà `main` in (tính theo 8 B mỗi phần tử) không vượt được 448. Theo mô hình byte của mục 2, kernel (1) xấu nhất là 0,599 ms và kernel (2) là 0,449 ms, nhưng như mục 2 đã nói, lượt đọc lại một hàng 16 KB vừa đọc có thể trúng L1/L2, nên khoảng cách thật giữa (1), (2) và (3) có thể nhỏ hơn nhiều. Đó là câu hỏi đo của Lab 5. `__expf` làm sai số lớn hơn `expf` một chút; nếu cột sai số làm bạn lo, đổi `__expf` thành `expf` và đo lại cả thời gian lẫn sai số.

**Khác CPU ở đâu:** trên CPU, "ai giữ một hàng" không phải câu hỏi: một lõi lấy trọn một hàng, cache lo phần còn lại (mục 2 cho thấy đọc lại hàng gần như miễn phí). Trên GPU bạn phải chọn rõ: warp hay block, mỗi luồng giữ bao nhiêu số, đọc theo bước nhảy nào để coalesced. Thanh ghi cũng khác hẳn: một lõi x86 chỉ có 16 thanh ghi vector (AVX2; 32 nếu có AVX-512), còn mỗi SM có 65.536 thanh ghi, nên "cất cả hàng vào thanh ghi" như kernel (3) và (4) là cách làm bình thường trên GPU, không thể làm trên CPU.

**Liên hệ AI:** [hướng dẫn fused softmax của Triton](https://triton-lang.org/main/getting-started/tutorials/02-fused-softmax.html) đếm đúng như mục 2: bản PyTorch viết từng phép đọc 5MN + 2M phần tử và ghi 3MN + 2M, bản fused chỉ đọc và ghi MN, nên tăng tốc lý thuyết khoảng 4 lần. Kernel Triton ở đó cũng cho một chương trình giữ trọn một hàng (`BLOCK_SIZE = triton.next_power_of_2(n_cols)`), tức kernel (3) của bạn viết bằng Python. Bài giảng 2 viết lại nó.

### 5. Từ online softmax đến FlashAttention (mức trực giác)

**Vì sao cần:** mục 8 Bài giảng 1 tuần 12 đã tính: attention thường với T = 4096 ghi ma trận điểm S (32 MiB mỗi head) ra DRAM rồi đọc lại, khoảng 3 GiB mỗi lớp. Tuần 13 cho bạn tiling để nhân Q·Kᵀ và P·V theo từng ô trong shared. Nhưng giữa hai phép nhân có softmax, và softmax bản ba lượt cần cả hàng S trước khi ghi được trọng số đầu tiên. Online softmax gỡ đúng chỗ kẹt đó. Đây là ý cốt lõi của [FlashAttention (Dao và cộng sự, 2022)](https://arxiv.org/abs/2205.14135); mục này chỉ dừng ở một hàng query, không viết kernel.

**Trực giác:** đầu ra của một query là trung bình có trọng số của các hàng V, trọng số là softmax của hàng điểm. Mục 3 giữ (m, l) với l là tổng e mũ (trước đây gọi là d). Thêm một vector o = tổng e^(s − m) · v **chưa chia**. Mỗi lần m tăng, cả l lẫn o đều lệch mốc cùng một lượng, nên nhân cả hai với cùng hệ số e^(m\_cũ − m\_mới). Cuối cùng chia o cho l một lần. Nhờ vậy kernel duyệt K, V theo từng khối nằm trong shared, dùng xong khối nào bỏ khối đó, và hàng S không bao giờ tồn tại trọn vẹn ở đâu cả.

**Ví dụ tính tay** (một query, 4 key; điểm s = (1, 2, 3, 0); mỗi v là một số: (10, 20, 30, 40); khối 2 key):

1. Khối 0, s = (1, 2): m = 2; p = (e⁻¹, e⁰) = (0,367879; 1); l = 1,367879; o = 0,367879 · 10 + 1 · 20 = 23,67879.
2. Khối 1, s = (3, 0): max mới 3, hệ số sửa a = e^(2 − 3) = 0,367879; p = (e⁰, e⁻³) = (1; 0,049787).
3. l = 1,367879 · 0,367879 + 1,049787 = 0,503215 + 1,049787 = 1,553002.
4. o = 23,67879 · 0,367879 + 1 · 30 + 0,049787 · 40 = 8,71093 + 30 + 1,99148 = 40,70241.
5. Đầu ra = o / l = 40,70241 / 1,553002 = 26,2089. Kiểm bằng cách thường: trọng số e^(s − 3) / 1,553002 = (0,0871; 0,2369; 0,6439; 0,0321), nhân với (10, 20, 30, 40) được 0,871 + 4,738 + 19,317 + 1,282 = 26,209. Trùng.

**Công thức** (một hàng query; khối j có điểm s\_j và các hàng V\_j; bắt đầu m = −inf, l = 0, o = 0):

```latex
m' = \max\big(m, \max s_j\big), \quad a = e^{m - m'}, \quad l' = a\, l + \sum e^{s_j - m'}, \quad o' = a\, o + e^{s_j - m'} V_j, \qquad \text{đầu ra} = \frac{o}{l} \text{ sau khối cuối}
```

Bài báo viết cùng ý dưới dạng phân rã softmax của hai đoạn nối nhau (max chung là max của hai max, mỗi tổng được nhân lại theo chênh lệch max), đúng là phép ⊕ của mục 3, và kết luận rằng có thể tính softmax từng khối một.

**Code** (python + numpy, `flash_demo.py`):

```python
# flash_demo.py - y tuong FlashAttention cho MOT hang: online softmax + cong don P.V theo tung khoi K, V
import numpy as np

def attn_thuong(s, V):
    p = np.exp(s - s.max()); p /= p.sum()          # ca hang diem s phai co san
    return p @ V

def attn_tung_khoi(s, V, Bc):
    m, l, o = -np.inf, 0.0, np.zeros(V.shape[1])   # o: tong P.V CHUA chia
    for j in range(0, len(s), Bc):
        sj, Vj = s[j:j + Bc], V[j:j + Bc]
        mn = max(m, sj.max())
        a = np.exp(m - mn)                          # he so sua cho phan cu (= 0 o khoi dau)
        p = np.exp(sj - mn)
        l = l * a + p.sum()
        o = o * a + p @ Vj
        m = mn
        print(f"  sau khoi {j // Bc}: m = {m:g}, l = {l:.6f}, o = {np.round(o, 5)}")
    return o / l

print("(1) tinh tay: s = [1, 2, 3, 0], V = [10, 20, 30, 40] (moi v la 1 so), khoi 2 phan tu")
s, V = np.array([1.0, 2.0, 3.0, 0.0]), np.array([[10.0], [20.0], [30.0], [40.0]])
print(f"  tung khoi = {attn_tung_khoi(s, V, 2)[0]:.6f}, thuong = {attn_thuong(s, V)[0]:.6f}")

rng = np.random.default_rng(0)
T, d = 4096, 128
q, K, V = rng.normal(size=d), rng.normal(size=(T, d)), rng.normal(size=(T, d))
s = K @ q / np.sqrt(d)
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    o = attn_tung_khoi(s, V, 64)
print(f"(2) T = {T}, d = {d}, khoi 64 key: sai so lon nhat so voi attention thuong = {np.abs(o - attn_thuong(s, V)).max():.2e}")
print(f"    trang thai giu tren chip cho 1 hang query: m, l va o ({d} so) = {(d + 2) * 4} B o float32,"
      f" thay vi ca hang diem {T * 4} B")
```

Kết quả thật:

```bash
(1) tinh tay: s = [1, 2, 3, 0], V = [10, 20, 30, 40] (moi v la 1 so), khoi 2 phan tu
  sau khoi 0: m = 2, l = 1.367879, o = [23.67879]
  sau khoi 1: m = 3, l = 1.553002, o = [40.70242]
  tung khoi = 26.208871, thuong = 26.208871
(2) T = 4096, d = 128, khoi 64 key: sai so lon nhat so voi attention thuong = 1.35e-16
    trang thai giu tren chip cho 1 hang query: m, l va o (128 so) = 520 B o float32, thay vi ca hang diem 16384 B
```

Đọc kết quả: kết quả khớp tới sai số double, tức FlashAttention là attention **chính xác**, không phải xấp xỉ. Mỗi hàng query chỉ cần giữ 130 số (520 B) thay vì 4096 điểm (16 KB); một kernel thật giữ một ô nhiều hàng query như vậy trong thanh ghi và shared, còn K, V đi qua shared theo từng ô như `mm_tiled` tuần 13.

Bài báo đếm số truy cập HBM (DRAM của GPU) với độ dài chuỗi N, chiều head d, SRAM cỡ M (Theorem 2): attention thường cần Θ(Nd + N²), FlashAttention cần Θ(N²d²/M); với d từ 64 đến 128 và M cỡ 100 KB thì d² nhỏ hơn M nhiều lần. Các số đo trong bài là trên A100 (bài ghi HBM 1,5–2,0 TB/s, SRAM 192 KB mỗi SM × 108 SM), không phải RTX 5060: GPT-2 nhanh tới 3 lần so với HuggingFace, BERT nhanh hơn 15% so với kỷ lục MLPerf 1.1, long-range arena nhanh 2,4 lần.

**Khác CPU ở đâu:** một hàng điểm 16 KB nằm gọn trong cache của một lõi CPU, và cache tự giữ nó mà bạn không cần viết gì (mục 8 tuần 12 đã nói phần attention trên CPU được L2/L3 che bớt). Trên GPU, phần nhớ nhanh trên chip là shared và thanh ghi do bạn tự quản lý, nhỏ (100 KB mỗi SM trên RTX 5060) và chia cho hàng nghìn luồng. Thuật toán phải được viết lại để vừa chỗ đó; online softmax là cái giá bạn trả (thêm vài phép nhân hệ số sửa) để được viết lại như vậy.

**Liên hệ AI:** khi đọc mã FlashAttention, bạn sẽ thấy ba biến của `attn_tung_khoi` (m, l, o) cho mỗi hàng query trong ô, khung vòng lặp nạp ô K, V của `mm_tiled`, và hai phép nhân ma trận chạy trên Tensor Core (tuần 13). Lab 5 của tuần này dừng ở softmax theo hàng; Triton ở Bài giảng 2 là cách dễ nhất để sau này tự viết một kernel attention theo ý này.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "Trừ max làm softmax khác đi, chỉ là xấp xỉ." | Về toán là đẳng thức: thừa số e^(−m) bị rút gọn ở tử và mẫu. Không trừ max thì float32 ra NaN ngay khi điểm vượt khoảng 88. | 1 |
| "Chỉ cần lo tràn số khi điểm lớn." | Điểm rất âm cũng hỏng: e^(−1000) tròn về 0 và 0 / 0 = NaN. Một hàng bị mask hết (toàn −inf) cũng ra NaN nếu không chặn riêng. | 1 |
| "Softmax có exp nên bị chặn bởi tính toán." | Trên RTX 5060 cường độ số học chỉ khoảng 0,6 FLOP/byte, thấp hơn điểm gãy 43 khoảng 70 lần. Thời gian là số byte chia 448 GB/s. | 2 |
| "Ít lượt đọc hơn thì máy nào cũng nhanh hơn." | Trên máy ảo dùng khi viết bài, bản online chậm gấp đôi bản ba lượt (20,1 so với 9,8 ns mỗi phần tử): hàng nằm trong cache, cái đắt là số lần gọi expf. | 2, 3 |
| "Ba lượt luôn tốn 16 B mỗi phần tử." | Chỉ khi mỗi lượt đi qua cả ma trận lớn hơn L2. Ba lượt trong cùng một block đọc lại hàng 16 KB vừa đọc, có thể trúng L1/L2; đo bằng `dram__bytes_read.sum` ở Lab 5. | 2 |
| "Online softmax tránh được việc đọc lại hàng." | Nó gộp max và tổng vào một lượt, nhưng vẫn cần lượt thứ hai để ghi đầu ra (12 B). Chỉ bản fused giữ hàng trên chip mới xuống 8 B. | 2, 4 |
| "Phép gộp (m, d) phải chạy theo đúng thứ tự phần tử." | Phép ⊕ có tính kết hợp và giao hoán, nên chia hàng cho 256 luồng rồi gộp theo cây XOR vẫn ra đúng, như `online_demo.py` cho thấy. | 3 |
| "Mỗi luồng nên lấy một đoạn liền của hàng." | Đoạn liền 16 số mỗi luồng làm mỗi lệnh chạm 32 sector, hiệu suất 12,5%. Cho luồng t đọc t, t + 256, … để 32 lane đọc 32 số liền nhau. | 4 |
| "Block/hàng luôn tốt hơn warp/hàng vì nhiều luồng hơn." | Với hàng ngắn, warp/hàng không cần shared và không có `__syncthreads()`; block/hàng chỉ đáng khi hàng quá dài cho thanh ghi của 32 lane. | 4 |
| "FlashAttention là attention xấp xỉ để nhanh hơn." | Nó cho đúng kết quả của attention thường (sai số 1,35 × 10⁻¹⁶ ở `flash_demo.py`). Nó nhanh vì không ghi S ra DRAM, nhờ online softmax có thêm vector o. | 5 |

### Nguồn

- [Milakov, Gimelshein — Online normalizer calculation for softmax (arXiv 1805.02867)](https://arxiv.org/abs/1805.02867): thuật toán 3, số truy cập bộ nhớ 4 so với 3, số đo 1,3 lần và 5 lần trên Tesla V100.
- [Dao, Fu, Ermon, Rudra, Ré — FlashAttention (arXiv 2205.14135)](https://arxiv.org/abs/2205.14135): phân rã softmax theo khối, Theorem 2, số đo trên A100.
- [Triton — Fused Softmax tutorial](https://triton-lang.org/main/getting-started/tutorials/02-fused-softmax.html): đếm 5MN + 2M đọc, 3MN + 2M ghi, tăng tốc lý thuyết khoảng 4 lần.
- [CUDA Math API — Single Precision Intrinsics](https://docs.nvidia.com/cuda/cuda-math-api/cuda_math_api/group__CUDA__MATH__INTRINSIC__SINGLE.html): mô tả `__expf`.

## Bài giảng 2 — Triton: viết kernel theo khối bằng Python

Mục tiêu: đọc và viết được kernel Triton đơn giản, và chỉ ra mỗi dòng Triton thay cho dòng CUDA nào. Có ba ví dụ. Một là cộng vector, theo tutorial chính thức. Hai là fused softmax, mỗi program một hàng: đây là kernel (3) của `softmax_demo.cu` viết lại. Ba là matmul có `tl.dot`, tức `mm_regtile` của tuần 13 ở mức ý tưởng. Bài không dạy lại online softmax, cách đếm byte hay tiling. Nó dùng lại các số đã có: 448 GB/s, 8 B mỗi phần tử, 0,300 ms cho softmax 4096 × 4096. Mỗi mục có đoạn **Khác CPU ở đâu**.

Ghi chú về code: các kernel Triton trong bài **chưa chạy**, kể cả bằng `TRITON_INTERPRET=1`. Máy ảo dùng khi viết bài không cài được triton và không có GPU. Bài đã làm ba việc thay thế. (1) Tải mã nguồn [triton-lang/triton](https://github.com/triton-lang/triton) (commit `f8cddb9`, ngày 4/11/2026, `__version__ = '3.9.0'`), rồi đối chiếu mọi hàm và giá trị mặc định dùng trong bài với nguồn đó. (2) Chạy `python3 -m py_compile` cho cả bốn file Triton: không lỗi. (3) Viết `mini_triton_sim_demo.py`, mô phỏng mô hình lập trình bằng numpy 2.5, và chạy thật. Output dưới đây là thật, nhưng là output của bản mô phỏng, không phải của Triton. Mọi thời gian GPU là cận dưới tính từ 448 GB/s hoặc là ước lượng.

### 1. Mô hình lập trình: mỗi program lo một khối

**Vì sao cần:** trong `softmax_demo.cu`, phần lớn số dòng không phải là softmax. Đó là phần chia việc cho luồng: lane, warp, `block_max` qua shared, hai `__syncthreads()`, mẫu đọc `t, t + 256, …` để coalesced. Triton (Tillet, Kung và Cox, hội thảo MAPL 2019) cho bạn viết ở bậc cao hơn một nấc. Bạn nói một program (gần như một block CUDA) làm gì với cả một khối số. Compiler quyết định luồng nào giữ số nào.

**Trực giác:** trong CUDA, bạn là một luồng trong 256 luồng, và chỉ nhìn thấy vài con số của mình. Trong Triton, bạn là cả block và nhìn thấy cả khối `BLOCK_SIZE` số cùng lúc, như một mảng numpy. Mảng lớn được cắt thành nhiều khúc, mỗi program nhận một khúc theo số thứ tự `tl.program_id(0)`. Khúc cuối thường lẻ, nên có `mask` để bỏ các ô thừa.

| CUDA | Triton | Ghi chú |
| --- | --- | --- |
| `blockIdx.x` | `tl.program_id(0)` | số thứ tự program; trục 0, 1, 2 như x, y, z |
| `gridDim.x` | `tl.num_programs(0)` |  |
| `kernel<<<grid, block>>>(...)` | `kernel[grid](...)` | `grid` là tuple, hoặc hàm nhận `meta` trả về tuple |
| `threadIdx.x`, `blockDim.x` | không có | thay bằng cả khối chỉ số `tl.arange(0, BLOCK_SIZE)` |
| `if (i < n)` | `mask = offs < n` | một mask cho cả vector |
| `a[i]` | `tl.load(a_ptr + offs, mask=mask, other=v)` | ô bị mask không đọc bộ nhớ và nhận giá trị `v` |
| `template <int NT>` | `BLOCK_SIZE: tl.constexpr` | biết lúc biên dịch; mỗi giá trị khác là một bản biên dịch khác |
| `__shared__`, `__syncthreads()` | không viết | compiler tự cấp và tự đồng bộ |
| `warp_max`, `block_max` | `tl.max(x, axis=0)` | compiler tự chọn shuffle hay shared |
| số luồng mỗi block | `num_warps` | số luồng = 32 × `num_warps`, mặc định 4 warp |
| `cudaEvent` + vòng lặp | `triton.testing.do_bench` | trả về ms |

Hai luật của `tl.constexpr` cần nhớ ngay. Thứ nhất, độ dài của `tl.arange` phải là lũy thừa của 2: nguồn `semantic.py` báo lỗi "arange's range must be a power of 2". Thứ hai, một khối có tối đa `TRITON_MAX_TENSOR_NUMEL = 1048576` phần tử. Vì vậy hàng 781 cột vẫn phải dùng khối 1024 và mask 243 ô thừa.

**Con trỏ và stride.** Triton không biết "tensor". Kernel chỉ nhận con trỏ tới phần tử đầu và các số nguyên. Phần tử (i, j) của tensor 2 chiều nằm ở `ptr + i * stride0 + j * stride1`, tính bằng **phần tử** chứ không phải byte, vì con trỏ có kiểu. PyTorch cho stride qua `x.stride()`. Muốn một khối 2 chiều con trỏ, cộng hai vector chỉ số theo kiểu broadcasting của numpy: `rm[:, None] * s0 + rk[None, :] * s1` cho khối BM × BK.

**Ví dụ tính tay:**

1. Cộng vector n = 10.000, `BLOCK_SIZE` = 1024: grid = ⌈10000 / 1024⌉ = 10 program. Program 9 có `offs` = 9216 … 10239. Mask đúng ở 10000 − 9216 = 784 ô, sai ở 240 ô. Tổng số ô bị mask = 10 × 1024 − 10000 = 240.
2. Softmax hàng x = (−5, −6, −7, −8, −9), khối 8 ô. Với `other=-inf`: max = −5, ba ô thừa thành e^(−inf) = 0, tổng không đổi, kết quả đúng. Với `other=0`: max thành 0 (sai), ba ô thừa mỗi ô góp e^0 = 1, tổng ≈ 0,0106 + 3 = 3,0106. Ô đầu thành e^(−5) / 3,0106 ≈ 0,0022 thay vì 0,6364. Giá trị `other` phải là phần tử trung hòa của phép gộp: −inf cho max, 0 cho tổng.
3. Tensor 4096 × 4096 float32 liền: stride = (4096, 1). Phần tử (2, 3) ở `ptr + 2 × 4096 + 3` = phần tử 8195, tức byte 32.780. View `x.t()` có stride (1, 4096). View `big[:, 100:200]` của tensor 6 × 300 có stride (300, 1): hàng dài 100 nhưng bước giữa hai hàng là 300. Vì vậy kernel softmax nhận `in_row_stride` riêng, không tự lấy bằng số cột.

**Công thức:**

```latex
\text{grid} = \left\lceil \frac{n}{B} \right\rceil, \qquad \text{offs}(p) = p B + (0, 1, \dots, B-1), \qquad \text{mask} = \text{offs} < n, \qquad \#\text{ô bị mask} = \text{grid}\cdot B - n, \qquad \text{addr}(i, j) = \text{ptr} + i\, s_0 + j\, s_1
```

**Code** (python + numpy, `mini_triton_sim_demo.py`; **mô phỏng**, không phải Triton). Mỗi "program" là một hàm nhận `pid` và làm việc trên cả vector. `launch` chạy lần lượt từng `pid`, giống cách interpreter của Triton chạy grid:

```python
# mini_triton_sim_demo.py - MO PHONG mo hinh lap trinh Triton bang numpy (KHONG phai Triton)
# Muc dich: tu tay thay program_id, grid, arange, mask, load(other=), store hoat dong ra sao.
# Moi "program" thao tac tren CA vector BLOCK so mot luc, giong Triton; grid chay tuan tu nhu TRITON_INTERPRET=1.
import numpy as np


def cdiv(a, b):
    return (a + b - 1) // b


def load(mem, offs, mask, other=0.0):          # = tl.load(ptr + offs, mask, other)
    out = np.full(offs.shape, other, dtype=mem.dtype)
    out[mask] = mem[offs[mask]]                # lane bi mask KHONG cham bo nho (khong doc ngoai mang)
    return out


def store(mem, offs, val, mask):               # = tl.store(ptr + offs, val, mask)
    mem[offs[mask]] = val[mask]


def launch(kernel, grid, *args):               # = kernel[grid](*args): lan luot tung program_id
    for pid in range(grid):
        kernel(pid, *args)


# ---------- (1) cong vector ----------
def add_kernel(pid, x, y, out, n, BLOCK):
    offs = pid * BLOCK + np.arange(BLOCK)
    mask = offs < n
    if pid == cdiv(n, BLOCK) - 1:
        print(f"  program cuoi pid = {pid}: offs {offs[0]}..{offs[-1]}, lane that = {mask.sum()}, lane bi mask = {(~mask).sum()}")
    store(out, offs, load(x, offs, mask) + load(y, offs, mask), mask)


n, BLOCK = 10000, 1024
rng = np.random.default_rng(0)
x, y = rng.random(n, dtype=np.float32), rng.random(n, dtype=np.float32)
out = np.zeros(n, dtype=np.float32)
print(f"(1) n = {n}, BLOCK = {BLOCK} -> grid = cdiv({n}, {BLOCK}) = {cdiv(n, BLOCK)} program")
launch(add_kernel, cdiv(n, BLOCK), x, y, out, n, BLOCK)
print(f"  sai lech max so voi x + y = {np.abs(out - (x + y)).max():.1e}")


# ---------- (2) softmax moi program mot hang; vi sao other = -inf ----------
def softmax_kernel(pid, xin, yout, stride, n_cols, BLOCK, other):
    cols = np.arange(BLOCK)
    mask = cols < n_cols
    with np.errstate(invalid="ignore"):
        r = load(xin, pid * stride + cols, mask, other)
        r = r - r.max()
        e = np.exp(r)
    store(yout, pid * stride + cols, e / e.sum(), mask)


row = np.array([-5, -6, -7, -8, -9], dtype=np.float32)          # mot hang toan so am, 5 cot, BLOCK = 8
ref = np.exp(row - row.max()) / np.exp(row - row.max()).sum()
for other in (-np.inf, 0.0):
    yv = np.zeros(5, dtype=np.float32)
    launch(softmax_kernel, 1, row, yv, 5, 5, 8, other)
    print(f"(2) other = {other!s:>4}: y = {np.round(yv, 4)}, tong = {yv.sum():.4f}, sai lech = {np.abs(yv - ref).max():.1e}")

R, C = 6, 781
X = (rng.standard_normal((R, C)) * 30).astype(np.float32)
Y = np.zeros_like(X)
launch(softmax_kernel, R, X.ravel(), Y.reshape(-1), C, C, 1024, -np.inf)    # Y.reshape(-1) la view cua Y
E = np.exp(X - X.max(1, keepdims=True))
print(f"    {R} x {C}, BLOCK = 1024: sai lech max so voi numpy = {np.abs(Y - E / E.sum(1, keepdims=True)).max():.1e}")
byte_min = 2 * R * C * 4
print(f"    byte toi thieu (1 doc + 1 ghi) = {byte_min} B = 8 B x {R*C} phan tu; 4096 x 4096 -> {8*4096*4096/2**20:.0f} MiB, >= {8*4096*4096/448e9*1e3:.3f} ms o 448 GB/s")


# ---------- (3) matmul theo o: moi program mot o BM x BN, vong k nhu tl.dot ----------
def matmul_kernel(pid, A, B, Cm, M, N, K, BM, BN, BK, dem):
    pid_m, pid_n = pid // cdiv(N, BN), pid % cdiv(N, BN)
    rm, rn = pid_m * BM + np.arange(BM), pid_n * BN + np.arange(BN)
    acc = np.zeros((BM, BN), dtype=np.float32)
    for k0 in range(0, K, BK):
        rk = k0 + np.arange(BK)
        ma = (rm[:, None] < M) & (rk[None, :] < K)
        mb = (rk[:, None] < K) & (rn[None, :] < N)
        a = load(A.ravel(), np.where(ma, rm[:, None] * K + rk[None, :], 0), ma)   # dia chi = hang * stride + cot
        b = load(B.ravel(), np.where(mb, rk[:, None] * N + rn[None, :], 0), mb)
        dem[0] += ma.sum() + mb.sum()
        acc += a @ b                                                             # = tl.dot(a, b, acc)
    mc = (rm[:, None] < M) & (rn[None, :] < N)
    store(Cm.ravel(), np.where(mc, rm[:, None] * N + rn[None, :], 0), acc, mc)


M, N, K, BM, BN, BK = 100, 70, 50, 32, 32, 16
A = rng.standard_normal((M, K)).astype(np.float32)
B = rng.standard_normal((K, N)).astype(np.float32)
Cm = np.zeros((M, N), dtype=np.float32)
dem = [0]
g = cdiv(M, BM) * cdiv(N, BN)
launch(matmul_kernel, g, A, B, Cm, M, N, K, BM, BN, BK, dem)
print(f"(3) M,N,K = {M},{N},{K}, o {BM}x{BN}x{BK}: grid = {cdiv(M, BM)} x {cdiv(N, BN)} = {g} program, "
      f"sai lech max = {np.abs(Cm - A @ B).max():.1e}")
print(f"    so phan tu doc tu 'DRAM' = {dem[0]} = K*(M*cdiv(N,BN) + N*cdiv(M,BM)) = {K*(M*cdiv(N, BN) + N*cdiv(M, BM))}")
print(f"    4096^3 fp16, o 128x128: doc {4096*(4096*32*2)*2/2**30:.2f} GiB (cong thuc tuan 13: 2N^3/T phan tu)")
```

Kết quả thật (`python3 mini_triton_sim_demo.py`, numpy 2.5.3, Python 3.13):

```bash
(1) n = 10000, BLOCK = 1024 -> grid = cdiv(10000, 1024) = 10 program
  program cuoi pid = 9: offs 9216..10239, lane that = 784, lane bi mask = 240
  sai lech max so voi x + y = 0.0e+00
(2) other = -inf: y = [0.6364 0.2341 0.0861 0.0317 0.0117], tong = 1.0000, sai lech = 0.0e+00
(2) other =  0.0: y = [0.0022 0.0008 0.0003 0.0001 0.    ], tong = 0.0035, sai lech = 6.3e-01
    6 x 781, BLOCK = 1024: sai lech max so voi numpy = 1.2e-07
    byte toi thieu (1 doc + 1 ghi) = 37488 B = 8 B x 4686 phan tu; 4096 x 4096 -> 128 MiB, >= 0.300 ms o 448 GB/s
(3) M,N,K = 100,70,50, o 32x32x16: grid = 4 x 3 = 12 program, sai lech max = 7.6e-06
    so phan tu doc tu 'DRAM' = 29000 = K*(M*cdiv(N,BN) + N*cdiv(M,BM)) = 29000
    4096^3 fp16, o 128x128: doc 2.00 GiB (cong thuc tuan 13: 2N^3/T phan tu)
```

Đọc kết quả: dòng (1) khớp ví dụ tính tay 1 (784 và 240). Hai dòng (2) khớp ví dụ 2: với `other=0`, năm số chỉ cộng lại được 0,0035 vì ba ô thừa đã lấy gần hết mẫu số. Dòng (3) là bản xem trước của mục 5. Đếm phần tử đọc khớp công thức K·(M·⌈N/BN⌉ + N·⌈M/BM⌉): mỗi ô A được đọc lại một lần cho mỗi cột ô của C, đúng như tiling của tuần 13.

**Khác CPU ở đâu:** trên CPU, numpy cũng làm theo khối, nhưng một lõi xử lý các khối lần lượt. "Mask" của CPU thường là vòng lặp đuôi sau vòng SIMD 8 số một lần. Trên GPU, các program chạy song song trên 30 SM theo thứ tự không xác định, nên program này không được đọc kết quả của program kia trong cùng một lần launch. Đọc ngoài mảng trên CPU thường vẫn trót lọt trong cùng trang nhớ; trên GPU nó có thể ra rác hoặc lỗi illegal address. Vì vậy `mask` trong `tl.load` không phải để trang trí.

**Liên hệ AI:** khi đọc kernel Triton trong các thư viện, hãy tìm ba thứ theo thứ tự: `program_id` ứng với hàng nào hoặc ô nào, `offs` và stride đi qua tensor ra sao, `mask` và `other` lo phần đuôi thế nào. Ba câu đó trả lời được thì phần còn lại gần như numpy. `torch.compile` (mục 6) sinh ra đúng loại code này.

### 2. Ví dụ 1: cộng vector

**Vì sao cần:** đây là kernel nhỏ nhất có đủ khung của mọi chương trình Triton: hàm `@triton.jit`, hàm bọc phía Python cấp phát đầu ra, `grid`, lời gọi `kernel[grid](...)`, bước kiểm đúng và bước đo. Code dưới đây theo [tutorial 01-vector-add](https://triton-lang.org/main/getting-started/tutorials/01-vector-add.html), chỉ đổi tên biến và thêm phần chạy được trên CPU.

**Trực giác:** giống kernel cộng vector CUDA đầu tiên bạn từng viết, nhưng mỗi program cộng 1024 số thay vì mỗi luồng cộng 1 số. Phép tính là 1 FLOP cho 12 byte (đọc x, đọc y, ghi out), nên thời gian chỉ phụ thuộc số byte. Một kernel Triton tốt ở đây không thể nhanh hơn `x + y` của PyTorch, chỉ có thể ngang.

**Ví dụ tính tay** (n = 2²⁴ = 16.777.216 số float32, RTX 5060):

1. Grid = 2²⁴ / 1024 = 16.384 program, không có ô nào bị mask vì n chia hết.
2. Byte tối thiểu = 3 × 4 B × 2²⁴ = 201.326.592 B = 192 MiB.
3. Cận dưới thời gian = 201.326.592 / 448 × 10⁹ ≈ 0,449 ms. Trùng số của online softmax ở Bài giảng 1, vì cũng là 12 B mỗi phần tử.
4. Công thức GB/s của tutorial là `3 * x.numel() * x.element_size() * 1e-9 / (ms * 1e-3)`, tức đúng 12 B mỗi phần tử như trên.

**Công thức:**

```latex
t \ge \frac{3\, n\, b}{BW} = \frac{3 \cdot 2^{24} \cdot 4}{448 \times 10^9} \approx 0{,}449\ \text{ms}, \qquad \text{GB/s}_{\text{đo}} = \frac{3\, n\, b}{t_{\text{đo}}} \le 448
```

**Code** (`vecadd_demo.py`, file đầy đủ):

```python
# vecadd_demo.py - cong vector bang Triton, theo tutorial 01-vector-add cua triton-lang
# PC (RTX 5060):  python vecadd_demo.py
# Hoc tren CPU:   TRITON_INTERPRET=1 python vecadd_demo.py      (can triton + torch ban CPU, may Linux)
import os
import torch
import triton
import triton.language as tl

INTERPRET = os.environ.get("TRITON_INTERPRET") == "1"
DEVICE = "cpu" if INTERPRET else "cuda"


@triton.jit
def add_kernel(x_ptr, y_ptr, out_ptr, n, BLOCK_SIZE: tl.constexpr):
    pid = tl.program_id(axis=0)                    # = blockIdx.x: program thu may
    offs = pid * BLOCK_SIZE + tl.arange(0, BLOCK_SIZE)   # ca khoi chi so, khong co threadIdx
    mask = offs < n                                # = if (i < n) cua CUDA, nhung cho ca vector
    x = tl.load(x_ptr + offs, mask=mask)           # lane bi mask khong doc bo nho
    y = tl.load(y_ptr + offs, mask=mask)
    tl.store(out_ptr + offs, x + y, mask=mask)     # lane bi mask khong ghi


def add(x, y, BLOCK_SIZE=1024):
    out = torch.empty_like(x)
    n = out.numel()
    grid = lambda meta: (triton.cdiv(n, meta["BLOCK_SIZE"]),)   # so program = ceil(n / BLOCK)
    add_kernel[grid](x, y, out, n, BLOCK_SIZE=BLOCK_SIZE)
    return out


if __name__ == "__main__":
    torch.manual_seed(0)
    # 1) kiem dung, voi n KHONG chia het cho BLOCK de mask co viec lam
    for n in (10, 1000, 10000, 98432):
        x = torch.rand(n, device=DEVICE)
        y = torch.rand(n, device=DEVICE)
        out = add(x, y)
        print(f"n = {n:6d}: grid = {triton.cdiv(n, 1024):3d} program, "
              f"sai lech max = {(out - (x + y)).abs().max().item():.1e}")
    # 2) do bang thong (chi tren GPU: do_bench dung su kien CUDA)
    if not INTERPRET:
        n = 1 << 24                                 # 16 Mi so float32 = 64 MiB moi vector
        x = torch.rand(n, device=DEVICE)
        y = torch.rand(n, device=DEVICE)
        for ten, f in (("torch x + y", lambda: x + y), ("triton add ", lambda: add(x, y))):
            ms = triton.testing.do_bench(f)         # mac dinh: khoi dong 25 ms, do 100 ms, tra ve ms
            gbs = 3 * n * x.element_size() / (ms * 1e-3) / 1e9    # 2 doc + 1 ghi = 12 B/phan tu
            print(f"{ten}: {ms:.3f} ms  {gbs:6.1f} GB/s  (tran 448 GB/s -> >= {3*n*4/448e9*1e3:.3f} ms)")
```

Chưa chạy. Điều chắc chắn: phần kiểm đúng phải in sai lệch 0,0e+00, vì Triton và PyTorch cùng cộng hai số float32 đúng một lần. Cột grid phải là 1, 1, 10, 97. Trên RTX 5060, cả hai dòng đo không thể dưới 0,449 ms và cột GB/s không thể vượt 448. Nếu dòng Triton chậm hơn hẳn dòng torch, hãy thử `BLOCK_SIZE` 256, 512, 2048 trước khi nghi ngờ chỗ khác.

Một chi tiết dễ bỏ qua: `add_kernel[grid](x, y, out, n, ...)` truyền tensor PyTorch, nhưng kernel nhận con trỏ. Triton tự lấy `x.data_ptr()` và kiểu phần tử của tensor. Nó **không** kiểm tensor có liền hay không. Truyền `x.t()` vào kernel này sẽ cộng sai thứ tự mà không báo lỗi. Kernel chỉ nhận `offs` một chiều thì phải được gọi với tensor liền (`.contiguous()`).

**Khác CPU ở đâu:** trên CPU, `x + y` của numpy cũng bị chặn bởi băng thông RAM. Máy nhiều lõi chỉ đạt băng thông đó khi nhiều lõi cùng chạy, và numpy mặc định cộng bằng một luồng. Trên GPU, 16.384 program được phân ra 30 SM; càng nhiều program đợi bộ nhớ cùng lúc thì càng che được độ trễ, đúng câu chuyện occupancy của tuần 12.

**Liên hệ AI:** cộng residual, cộng bias, nhân hệ số đều là kernel cùng dạng này và đều tốn 12 B mỗi phần tử nếu chạy riêng. Không ai viết Triton chỉ để cộng hai vector. Giá trị nằm ở chỗ gộp nhiều phép như vậy vào một lần đọc và một lần ghi. Đó là mục 4.

### 3. Triton lo gì thay bạn, và bạn mất quyền gì

**Vì sao cần:** để biết khi nào Triton đủ, khi nào phải quay về CUDA. Bạn cũng cần biết các núm còn lại trong tay: `BLOCK_SIZE`, `num_warps`, `num_stages`, autotune.

**Trực giác:** bạn đưa cho compiler một phép tính trên khối, kèm số warp. Compiler chia khối cho 32 × `num_warps` luồng, chọn cách sắp số vào thanh ghi (layout), rồi tự thêm shared, shuffle và đồng bộ khi cần. Nó làm tốt việc này khi truy cập có hình dạng đều: khối liền, ô chữ nhật, rút gọn theo một trục.

| Việc | CUDA: bạn tự viết | Triton: ai làm |
| --- | --- | --- |
| Coalescing | chọn luồng t đọc t, t + 256, … (Bài giảng 1 mục 4) | compiler, khi `offs` là khối liền |
| Nạp 128 bit (`float4`) | tự ép kiểu, tự lo căn chỉnh (tuần 13) | compiler, khi chứng minh được liền và căn chỉnh; gợi ý bằng `tl.multiple_of`, `tl.max_contiguous` |
| Shared memory, padding tránh bank conflict | `__shared__`, `PAD` (tuần 13) | compiler |
| `__syncthreads()` | tự đặt, đặt thiếu là sai, đặt thừa là chậm | compiler |
| Reduction trong warp và block | `warp_max`, `block_max` | `tl.max`, `tl.sum` |
| Tensor Core | WMMA, fragment (tuần 13) | `tl.dot` |
| Nạp trước ô kế tiếp trong lúc tính ô này | tự viết double buffering | `num_stages` |
| Số luồng mỗi block | `<<<R, 256>>>` | `num_warps` (256 luồng = 8 warp) |

Bạn mất gì: (1) không chỉ định được luồng nào giữ phần tử nào, nên không viết được shuffle tùy ý như `warp_md` gộp cặp (m, d) của Bài giảng 1. (2) Không đặt được dữ liệu vào shared theo ý mình, ví dụ bản chuyển vị `AsT` của `mm_regtile`. (3) Kiểm soát thanh ghi và occupancy chỉ gián tiếp, qua kích thước khối và `num_warps`. (4) Khối phải có hình dạng lũy thừa 2, nên hàng 5000 cột phải mở khối 8192 và bỏ 39% số ô. (5) Truy cập bất thường như chỉ số gián tiếp, cây, sparse khó viết và khó nhanh. (6) Code sinh ra phụ thuộc phiên bản compiler: nâng triton có thể làm kernel nhanh lên hoặc chậm đi mà bạn không sửa dòng nào.

**`num_warps`** là số warp mỗi program, mặc định 4 (`num_warps: int = 4` trong `CUDAOptions` của backend NVIDIA). Nó quyết định mỗi luồng giữ bao nhiêu số của khối. **`num_stages`** là số ô được nạp trước trong một vòng lặp có `tl.load` (software pipelining), mặc định 3. Thêm một stage là thêm một bản ô trong shared. **`triton.autotune`** nhận danh sách `triton.Config` và danh sách `key`. Lần đầu kernel gặp một bộ giá trị `key` mới, nó chạy thử mọi cấu hình, giữ cái nhanh nhất trong `best_config`, và các lần sau dùng lại. **`triton.testing.do_bench(fn)`** đo bằng sự kiện CUDA như `time_ms` của `softmax_demo.cu`. Khác ba điểm: nó tự tính số lần lặp từ `warmup=25` ms và `rep=100` ms, nó xóa L2 trước mỗi lần chạy ("we clear the L2 cache before each run"), và mặc định trả về trung bình (`return_mode="mean"`; có `"median"` và `quantiles`).

**Ví dụ tính tay:**

1. Softmax hàng 4096 cột, `num_warps=8`: 256 luồng, mỗi luồng 4096 / 256 = 16 số. Đúng bằng `softmax_fused_block<256, 16>` của `softmax_demo.cu`. Đổi `num_warps=4` thì mỗi luồng 32 số, tức `<128, 32>`: ít luồng hơn, nhiều thanh ghi hơn mỗi luồng.
2. Matmul fp16 với ô BM = BN = 128, BK = 32: một stage giữ (128 × 32 + 32 × 128) × 2 B = 16 KiB. `num_stages=3` cần khoảng 48 KiB shared, `num_stages=4` khoảng 64 KiB. SM của RTX 5060 có 100 KB shared, nên 3 stage cho vừa 2 program mỗi SM, 4 stage chỉ còn 1. Đây là bài toán occupancy của tuần 12, giờ là một con số trong `triton.Config`.
3. Autotune 3 cấu hình, `do_bench` mỗi cấu hình khoảng 25 + 100 ms: lần gọi đầu chậm thêm cỡ 0,4 giây cộng thời gian biên dịch 3 bản. Đừng đo lần gọi đầu.

**Công thức:**

```latex
\text{số/luồng} = \frac{\text{BLOCK}}{32 \cdot \text{num\_warps}}, \qquad \text{shared} \approx \text{num\_stages} \cdot (BM \cdot BK + BK \cdot BN) \cdot b
```

**Code:** autotune xuất hiện trong `matmul_triton_demo.py` (mục 5), `do_bench` trong mọi file, vòng thử `num_warps` bằng tay trong `softmax_triton_demo.py` (mục 4).

**Khác CPU ở đâu:** trên CPU, compiler C cũng tự vector hóa vòng lặp và tự xếp lệnh. Nhưng cache do phần cứng quản lý, nên không có gì tương ứng với `num_stages` hay shared. Trên GPU, shared là bộ nhớ do phần mềm quản lý, và Triton thay bạn quản lý nó.

**Liên hệ AI:** khi một thư viện AI có kernel Triton với danh sách `triton.Config` dài, các cấu hình đó thường được chọn trên GPU máy chủ có nhiều shared và nhiều SM hơn RTX 5060. Trên máy 8 GB của bạn, hãy xem `best_config` thật sự là gì trước khi tin số đo của người khác.

### 4. Ví dụ 2: fused softmax, mỗi program một hàng

**Vì sao cần:** Bài giảng 1 mục 2 đã đếm: softmax viết từng phép tốn 32 B mỗi phần tử, bản fused chỉ 8 B, và 4096 × 4096 không thể nhanh hơn 0,300 ms trên RTX 5060. Kernel (3) của `softmax_demo.cu` đạt 8 B nhưng cần `block_max`, `block_sum`, shared và bốn `__syncthreads()`. Mục này viết cùng thuật toán trong 9 dòng Triton.

**Trực giác:** program r nạp cả hàng r vào thanh ghi bằng một `tl.load`, rồi làm softmax trên khối đó như numpy: trừ max, exp, chia tổng. Hàng nằm trên chip từ lúc đọc đến lúc ghi, nên mỗi phần tử chỉ đi qua DRAM hai lần. `tl.max(x, axis=0)` và `tl.sum` là `block_max` và `block_sum` mà compiler viết hộ.

| Dòng Triton | Thay cho trong `softmax_fused_block` |
| --- | --- |
| `row = tl.program_id(0)` | `blockIdx.x` |
| `cols = tl.arange(0, BLOCK_SIZE)` | vòng `k` với `threadIdx.x + k * NT`, coalesced |
| `tl.load(..., mask=mask, other=-float("inf"))` | `v[k] = a[...]`; CUDA không cần mask vì ép C = NT × PER |
| `tl.max(x, axis=0)` | `block_max<NT>`: `warp_max`, shared, 2 `__syncthreads()` |
| `tl.exp(x)` | `__expf`; tutorial ghi exp của Triton "fast but approximate (i.e., think \_\_expf in CUDA)" |
| `tl.sum(num, axis=0)` | `block_sum<NT>` |
| `num_warps=8` | `NT = 256` |

**Ví dụ tính tay:**

1. 4096 × 4096: grid = 4096 program, `BLOCK_SIZE` = 4096, không ô nào bị mask. Byte = 8 B × 16.777.216 = 128 MiB, ít nhất 0,300 ms. Bản `naive_softmax` (5 phép PyTorch) ít nhất 1,198 ms. Cả hai số lấy từ Bài giảng 1 mục 2.
2. 16384 × 1024: cũng 64 MiB đầu vào, cũng ít nhất 0,300 ms. `BLOCK_SIZE` = 1024, quy tắc trong code cho `num_warps=4`: 128 luồng × 8 số. Muốn giống kernel (4) warp/hàng, đặt `num_warps=1`: 32 luồng × 32 số, không cần shared. Khác kernel (4) ở chỗ mỗi block chỉ còn một warp, vì mỗi program vẫn chỉ làm một hàng.
3. 6 × 781 (bản mô phỏng ở mục 1): `BLOCK_SIZE` = 1024, 243 ô bị mask = 23,7% số lane ngồi không. Byte DRAM không tăng: ô bị mask không đọc, không ghi. Cái mất là thanh ghi và lệnh.
4. GB/s của tutorial được tính bằng `2 * x.numel() * x.element_size()`, tức cũng là 8 B mỗi phần tử như cột GB/s của `softmax_demo.cu`. Hai con số so trực tiếp với nhau được.

**Công thức** (R hàng, C cột, b = 4 B):

```latex
\text{BLOCK} = 2^{\lceil \log_2 C \rceil}, \qquad \text{grid} = R, \qquad t \ge \frac{2 R C b}{BW} = \frac{8 \cdot 4096^2}{448 \times 10^9} \approx 0{,}300\ \text{ms}
```

**Code** (`softmax_triton_demo.py`, file đầy đủ):

```python
# softmax_triton_demo.py - fused softmax, moi program mot hang (ban rut gon cua tutorial 02-fused-softmax)
# PC (RTX 5060):  python softmax_triton_demo.py
# Hoc tren CPU:   TRITON_INTERPRET=1 python softmax_triton_demo.py
import os
import torch
import triton
import triton.language as tl

INTERPRET = os.environ.get("TRITON_INTERPRET") == "1"
DEVICE = "cpu" if INTERPRET else "cuda"


@triton.jit
def softmax_kernel(out_ptr, in_ptr, in_row_stride, out_row_stride, n_cols, BLOCK_SIZE: tl.constexpr):
    row = tl.program_id(0)                                   # program r lo hang r (= blockIdx.x)
    cols = tl.arange(0, BLOCK_SIZE)                          # BLOCK_SIZE = luy thua 2 >= n_cols
    mask = cols < n_cols
    x = tl.load(in_ptr + row * in_row_stride + cols, mask=mask, other=-float("inf"))  # 1 lan doc
    x = x - tl.max(x, axis=0)                                # o thua = -inf: khong lam sai max
    num = tl.exp(x)                                          # exp(-inf) = 0: khong lam sai tong
    y = num / tl.sum(num, axis=0)
    tl.store(out_ptr + row * out_row_stride + cols, y, mask=mask)                     # 1 lan ghi


def softmax(x, num_warps=None):
    R, C = x.shape
    BLOCK_SIZE = triton.next_power_of_2(C)
    if num_warps is None:                                    # quy tac tu dat; tutorial 02 hien dat co dinh num_warps = 8
        num_warps = 8 if BLOCK_SIZE >= 2048 else 4
    y = torch.empty_like(x)
    softmax_kernel[(R,)](y, x, x.stride(0), y.stride(0), C, BLOCK_SIZE=BLOCK_SIZE, num_warps=num_warps)
    return y


def naive_softmax(x):                                        # 5 phep rieng = 5 kernel rieng tren GPU
    m = x.max(dim=1, keepdim=True).values
    e = (x - m).exp()
    return e / e.sum(dim=1, keepdim=True)


if __name__ == "__main__":
    torch.manual_seed(0)
    # 1) kiem dung: so cot le (mask), so lon (on dinh), va mot VIEW co stride hang khac so cot
    for R, C in ((3, 5), (7, 781), (4, 1024)):
        x = torch.randn(R, C, device=DEVICE) * 30
        print(f"{R} x {C:4d}: BLOCK_SIZE = {triton.next_power_of_2(C):4d}, "
              f"sai lech so voi torch.softmax = {(softmax(x) - torch.softmax(x, dim=1)).abs().max().item():.1e}")
    big = torch.randn(6, 300, device=DEVICE)
    v = big[:, 100:200]                                      # view: 100 cot, stride(0) = 300
    print(f"view 6 x 100, stride = {tuple(v.stride())}: sai lech = "
          f"{(softmax(v) - torch.softmax(v, dim=1)).abs().max().item():.1e}")
    # 2) do (chi tren GPU) - cung kich thuoc voi softmax_demo.cu: 64 MiB, toi thieu 8 B/phan tu
    if not INTERPRET:
        for R, C in ((4096, 4096), (16384, 1024)):
            x = torch.randn(R, C, device=DEVICE)
            print(f"== {R} x {C}: tran 448 GB/s -> >= {8*R*C/448e9*1e3:.3f} ms")
            for ten, f in (("naive (5 phep)   ", lambda: naive_softmax(x)),
                           ("torch.softmax    ", lambda: torch.softmax(x, dim=1)),
                           ("triton (fused)   ", lambda: softmax(x))):
                ms = triton.testing.do_bench(f)
                print(f"{ten}: {ms:.3f} ms  {8*R*C/(ms*1e-3)/1e9:6.1f} GB/s (tinh theo 8 B/phan tu)")
            for w in (2, 4, 8, 16):                          # thu num_warps bang tay
                ms = triton.testing.do_bench(lambda: softmax(x, num_warps=w))
                print(f"  num_warps = {w:2d}: {ms:.3f} ms")
```

Chưa chạy. Phần kiểm đúng nên in sai lệch cỡ 10⁻⁷ đến 10⁻⁶ (exp xấp xỉ của Triton so với exp của PyTorch). Dòng view nên in stride (300, 1): nếu bạn sửa kernel để dùng `n_cols` thay `in_row_stride`, chính dòng này sẽ sai. Trên RTX 5060, ba dòng đo của mỗi kích thước không dòng nào dưới 0,300 ms. Để tham khảo, [tutorial](https://triton-lang.org/main/getting-started/tutorials/02-fused-softmax.html) in tại M = 4096, N = 4096 (trên GPU máy chủ mà trang không nêu tên): Triton khoảng 1405 GB/s, `torch.softmax` khoảng 1315 GB/s, bản naive khoảng 338 GB/s. Tỉ lệ Triton / naive khoảng 4,2 khớp với 32 B / 8 B = 4 của phép đếm byte. Trên máy bạn mọi số GB/s sẽ thấp hơn 448, nhưng tỉ lệ này là thứ đáng kiểm.

Kernel của tutorial khác bản trên một điểm. Nó không mở R program mà chỉ mở đủ program để lấp các SM, rồi mỗi program đi qua nhiều hàng bằng `for row_idx in tl.range(row_start, n_rows, row_step, num_stages=num_stages)`, với `row_step = tl.num_programs(0)`. Đây là mẫu "persistent kernel": ít lần khởi động program hơn, và `num_stages` cho phép nạp hàng kế tiếp trong lúc tính hàng này. Bản trong bài bỏ phần đó để mỗi dòng ứng đúng một dòng của kernel (3).

**Khác CPU ở đâu:** trên CPU, một hàng 16 KB nằm gọn trong L1/L2, nên bản ba lượt và bản fused gần như đọc DRAM bằng nhau. Bài giảng 1 đã đo: cái đắt trên CPU là số lần gọi `expf`. Trên GPU, "giữ hàng trên chip" nghĩa là giữ trong thanh ghi của 256 luồng. Triton làm việc đó được vì `BLOCK_SIZE` là `constexpr`: compiler biết trước mỗi luồng giữ 16 số và cấp đủ 16 thanh ghi.

**Liên hệ AI:** cách làm này dùng được cho mọi phép "theo hàng" có hàng vừa thanh ghi: LayerNorm, RMSNorm, cross-entropy theo từng token. Tutorial 05 của Triton là LayerNorm. Khi hàng quá dài (vocab 128k của cross-entropy) thì không giữ được cả hàng nữa, và bạn quay về online softmax của Bài giảng 1: một vòng `for` trong kernel Triton nạp từng khúc và cập nhật (m, d).

### 5. Ví dụ 3: matmul với `tl.dot` (giới thiệu)

**Vì sao cần:** tuần 13 đã đi từ `mm_tiled` lên `mm_regtile` và WMMA. Mỗi bước là vài chục dòng về shared, chuyển vị `AsT`, `float4`, fragment. Trong Triton, bạn chỉ nói kích thước ô và kiểu số. Compiler lo thanh ghi, nạp vector hóa và Tensor Core.

**Trực giác:** mỗi program tính một ô BM × BN của C, giống một block 256 luồng của `mm_regtile` tính ô 128 × 128. Vòng `for k0` nạp một ô BM × BK của A và một ô BK × BN của B, rồi `acc = tl.dot(a, b, acc)`. Biến `acc` là `acc[TM][TN]` của mọi luồng gộp lại. Ai giữ phần nào của `acc` là việc của compiler, giống fragment của WMMA.

**Ví dụ tính tay** (M = N = K = 4096, fp16, BM = BN = 128, BK = 32):

1. Grid = (4096 / 128) × (4096 / 128) = 32 × 32 = 1024 program. Mỗi program lặp 4096 / 32 = 128 lần `tl.dot` của (128 × 32) · (32 × 128).
2. Phần tử đọc nếu không có L2: K · (M · N/BN + N · M/BM) = 2N³/128 ≈ 1,07 × 10⁹ phần tử. Đây là công thức 2MNK/T của tuần 13, T = 128. Với 2 B mỗi phần tử: 2,0 GiB, tức ít nhất 4,79 ms ở 448 GB/s.
3. Phép tính 2N³ = 137,4 GFLOP. Ở đỉnh Tensor Core 16 bit khoảng 38,4 TFLOP/s (**ước lượng** của tuần 13), ít nhất 3,58 ms. Cường độ số học 137,4 GFLOP / 2,15 GB = 64 FLOP/byte, dưới điểm gãy 85,7.
4. Kết luận: nếu mọi lần đọc đều ra DRAM thì matmul này vẫn bị chặn bởi bộ nhớ. Nó chỉ nhanh hơn 4,79 ms khi L2 32 MB giúp: các program chạy gần nhau cùng đọc một hàng ô A hoặc một cột ô B. `GROUP_SIZE_M` trong tutorial 03 đổi thứ tự `pid` để điều này xảy ra nhiều hơn. Bản trong bài bỏ phần đó cho dễ đọc.

**Công thức:**

```latex
\text{grid} = \left\lceil \frac{M}{BM} \right\rceil \times \left\lceil \frac{N}{BN} \right\rceil, \qquad \text{phần tử đọc} = K \left( M \left\lceil \frac{N}{BN} \right\rceil + N \left\lceil \frac{M}{BM} \right\rceil \right), \qquad I = \frac{2MNK}{b \cdot \text{phần tử đọc}} = \frac{BM}{b} \ \ (BM = BN)
```

**Code** (`matmul_triton_demo.py`, file đầy đủ; rút gọn từ [tutorial 03](https://triton-lang.org/main/getting-started/tutorials/03-matrix-multiplication.html), bỏ `GROUP_SIZE_M` và activation):

```python
# matmul_triton_demo.py - matmul Triton muc gioi thieu: moi program mot o BM x BN cua C, tl.dot, autotune
# Rut gon tutorial 03-matrix-multiplication (bo GROUP_SIZE_M va activation de de doc).
# PC (RTX 5060):  python matmul_triton_demo.py
# Hoc tren CPU:   TRITON_INTERPRET=1 python matmul_triton_demo.py   (chi phan kiem dung, ma tran nho)
import os
import torch
import triton
import triton.language as tl

INTERPRET = os.environ.get("TRITON_INTERPRET") == "1"
DEVICE = "cpu" if INTERPRET else "cuda"

CONFIGS = [triton.Config({"BM": 128, "BN": 128, "BK": 32}, num_warps=8, num_stages=3),
           triton.Config({"BM": 128, "BN": 64, "BK": 32}, num_warps=4, num_stages=4),
           triton.Config({"BM": 64, "BN": 64, "BK": 32}, num_warps=4, num_stages=4)]
if INTERPRET:                                   # interpreter chay tuan tu tren CPU: mot cau hinh nho la du
    CONFIGS = [triton.Config({"BM": 32, "BN": 32, "BK": 16}, num_warps=4, num_stages=1)]


@triton.autotune(configs=CONFIGS, key=["M", "N", "K"])   # doi M, N, K moi thu lai; cung M, N, K thi dung ket qua cu
@triton.jit
def matmul_kernel(a_ptr, b_ptr, c_ptr, M, N, K,
                  s_am, s_ak, s_bk, s_bn, s_cm, s_cn,
                  BM: tl.constexpr, BN: tl.constexpr, BK: tl.constexpr):
    pid_m = tl.program_id(0)                    # grid (cdiv(M, BM), cdiv(N, BN)): truc 0 (= blockIdx.x) theo hang o, truc 1 (= blockIdx.y) theo cot o
    pid_n = tl.program_id(1)
    rm = pid_m * BM + tl.arange(0, BM)          # hang cua o C
    rn = pid_n * BN + tl.arange(0, BN)          # cot cua o C
    rk = tl.arange(0, BK)
    a_ptrs = a_ptr + rm[:, None] * s_am + rk[None, :] * s_ak     # khoi BM x BK con tro
    b_ptrs = b_ptr + rk[:, None] * s_bk + rn[None, :] * s_bn     # khoi BK x BN con tro
    acc = tl.zeros((BM, BN), dtype=tl.float32)  # = acc[TM][TN] cua mm_regtile, nhung cho ca o
    for k0 in range(0, K, BK):                  # = vong k0 cua mm_tiled / mm_regtile
        a = tl.load(a_ptrs, mask=(rm[:, None] < M) & (rk[None, :] + k0 < K), other=0.0)
        b = tl.load(b_ptrs, mask=(rk[:, None] + k0 < K) & (rn[None, :] < N), other=0.0)
        acc = tl.dot(a, b, acc)                 # fp16 x fp16 -> fp32: chay tren Tensor Core
        a_ptrs += BK * s_ak
        b_ptrs += BK * s_bk
    c_ptrs = c_ptr + rm[:, None] * s_cm + rn[None, :] * s_cn
    tl.store(c_ptrs, acc.to(tl.float16), mask=(rm[:, None] < M) & (rn[None, :] < N))


def matmul(a, b):
    M, K = a.shape
    K2, N = b.shape
    assert K == K2
    c = torch.empty((M, N), device=a.device, dtype=torch.float16)
    grid = lambda meta: (triton.cdiv(M, meta["BM"]), triton.cdiv(N, meta["BN"]))
    matmul_kernel[grid](a, b, c, M, N, K, a.stride(0), a.stride(1), b.stride(0), b.stride(1),
                        c.stride(0), c.stride(1))
    return c


if __name__ == "__main__":
    torch.manual_seed(0)
    for M, N, K in ((64, 64, 64), (100, 70, 50)):           # (100, 70, 50): khong chia het -> mask
        a = torch.randn(M, K, device=DEVICE, dtype=torch.float16)
        b = torch.randn(K, N, device=DEVICE, dtype=torch.float16)
        ref = (a.float() @ b.float())
        print(f"M,N,K = {M},{N},{K}: sai lech max = {(matmul(a, b).float() - ref).abs().max().item():.2e}")
    bt = torch.randn(48, 40, device=DEVICE, dtype=torch.float16).t()    # B la view chuyen vi: stride (1, 40)
    a = torch.randn(30, 40, device=DEVICE, dtype=torch.float16)      # K = 40 = so hang cua bt
    print(f"B chuyen vi, stride = {tuple(bt.stride())}: sai lech max = "
          f"{(matmul(a, bt).float() - a.float() @ bt.float()).abs().max().item():.2e}")
    if not INTERPRET:
        N = 4096
        a = torch.randn(N, N, device=DEVICE, dtype=torch.float16)
        b = torch.randn(N, N, device=DEVICE, dtype=torch.float16)
        for ten, f in (("torch (cuBLAS)", lambda: a @ b), ("triton        ", lambda: matmul(a, b))):
            ms = triton.testing.do_bench(f)
            print(f"{ten}: {ms:.3f} ms  {2*N**3/(ms*1e-3)/1e12:5.1f} TFLOP/s")
        print("cau hinh autotune chon:", matmul_kernel.best_config)
```

Chưa chạy. Phần kiểm đúng so với phép nhân float32 của cùng đầu vào fp16; sai lệch chủ yếu đến từ lúc làm tròn kết quả về fp16, nên cỡ 10⁻³ đến 10⁻² với K = 64. Dòng `B chuyển vị` truyền view có stride (1, 40): kernel vẫn đúng vì mọi địa chỉ đi qua stride, chỉ có thể chậm hơn do đọc B không còn liền theo cột. Trên PC, dòng Triton không thể vượt khoảng 38 TFLOP/s (ước lượng). Tutorial 03 viết rằng bản của họ "on par with cuBLAS" trên GPU của họ; bản trong bài bỏ `GROUP_SIZE_M` và chỉ có 3 cấu hình, nên đừng kỳ vọng bằng.

Hai điều về `tl.dot` cần biết. Thứ nhất, mỗi chiều của ô phải từ 16 trở lên: nguồn `semantic.py` kiểm "Input shapes should have M >= …, N >= … and K >= …" theo `min_dot_size` của backend. Thứ hai, với đầu vào float32 trên NVIDIA, `default_dot_input_precision` là `"tf32"`. Tức `tl.dot` của hai ô float32 mặc định chạy TF32, khác `cublasSgemm` mặc định của tuần 13. Muốn FP32 đúng nghĩa, truyền `input_precision="ieee"`.

**Khác CPU ở đâu:** trên CPU, micro-kernel BLAS (`mk_cpu.c` tuần 13) chia ma trận theo ô cho vừa L1/L2 và thanh ghi ymm, và người viết thư viện chọn cỡ ô bằng tay cho từng dòng CPU. Triton làm việc tương tự cho GPU, và để autotune chọn cỡ ô lúc chạy trên đúng GPU của bạn.

**Liên hệ AI:** bình luận trong tutorial ghi "You can fuse arbitrary activation functions here while the accumulator is still in FP32!". Đó là lý do viết matmul bằng Triton dù đã có cuBLAS: gộp bias, GELU hoặc lượng tử hóa vào ngay sau `tl.dot`, trước khi ghi C, tiết kiệm một lượt đọc ghi C. FlashAttention bằng Triton (tutorial 06) là hai `tl.dot` kẹp online softmax của Bài giảng 1 ở giữa.

### 6. `torch.compile` sinh ra Triton

**Vì sao cần:** phần lớn kernel Triton chạy trên máy bạn sẽ không do bạn viết. Khi gọi `torch.compile(model)` trên GPU, bộ sinh code Inductor viết Triton thay bạn. Đọc được code đó là cách nhanh nhất để biết nó đã gộp những phép nào.

**Trực giác:** Inductor nhìn chuỗi phép PyTorch, gom các phép theo từng phần tử và các phép rút gọn đi cùng nhau vào một kernel, rồi in kernel đó ra dưới dạng Python + Triton giống mục 4. Biến môi trường `TORCH_LOGS=output_code` bật việc in. Trong nguồn PyTorch (`torch/_logging/_registrations.py`), mục này được mô tả là "Prints the code that Inductor generates (either Triton or C++)": Triton cho GPU, C++ cho CPU.

**Ví dụ tính tay:** `my_softmax` dưới đây là 5 phép, chạy không compile là 5 kernel và 32 B mỗi phần tử (Bài giảng 1 mục 2). Nếu Inductor gộp được thành một kernel giữ cả hàng, số byte xuống 8 B; nếu nó gộp thành một kernel nhưng đọc hàng nhiều lượt, số byte nằm giữa 8 và 16 B tuỳ L1/L2. Đếm số `tl.load` trên `in_ptr0` trong code in ra là biết nó chọn cách nào.

**Code** (`compile_demo.py`):

```python
# compile_demo.py - xem torch.compile sinh Triton cho softmax viet tung phep
# PC (RTX 5060):  TORCH_LOGS=output_code python compile_demo.py 2>&1 | less
import torch


def my_softmax(x):
    m = x.max(dim=1, keepdim=True).values
    e = (x - m).exp()
    return e / e.sum(dim=1, keepdim=True)


f = torch.compile(my_softmax)
x = torch.randn(4096, 4096, device="cuda")
y = f(x)                                   # lan goi dau: Inductor sinh va bien dich kernel Triton
print("sai lech so voi torch.softmax:", (y - torch.softmax(x, dim=1)).abs().max().item())
```

Chưa chạy. Cách đọc output: tìm các hàm `@triton.jit`. Tên kernel của Inductor bắt đầu bằng `triton_poi_` (pointwise, theo từng phần tử), `triton_red_` (reduction có vòng lặp qua hàng) hoặc `triton_per_` (persistent reduction: cả hàng trong một khối, như mục 4). Ba tiền tố này lấy từ `torch/_inductor/wrapper_benchmark.py`. Bạn sẽ thấy `tl.program_id`, `tl.arange`, mask và `other=` y như bài này, kèm tên biến tự sinh như `xoffset`, `rindex`.

**Khác CPU ở đâu:** chạy cùng file với `device="cpu"`, Inductor sinh C++ có vòng lặp vector hóa thay vì Triton. Trên Mac M3, `torch.compile` với `device="mps"` không sinh Triton.

**Liên hệ AI:** AI tuần 11 dùng `torch.compile` để train nhanh hơn. Giờ bạn biết cái nhanh hơn đó là gì: các kernel `triton_poi_` và `triton_per_` gom nhiều phép theo từng phần tử vào một lần đọc và một lần ghi. Matmul thì Inductor mặc định vẫn gọi cuBLAS.

### 7. Chạy trên máy của bạn

**RTX 5060 (`sm_120`, Blackwell GeForce).** Cần Triton từ 3.3 trở lên, đi kèm PyTorch từ 2.7 trở lên bản build với CUDA từ 12.8. Ba bằng chứng, đều kiểm trên nguồn thật:

1. Trong mã nguồn Triton, nhánh `release/3.3.x` của `third_party/nvidia/backend/compiler.py` có dòng `name = "ptxas-blackwell" if arch >= 100 else "ptxas"`: từ 3.3, Triton kèm riêng một `ptxas` biết Blackwell. Nhánh `release/3.2.x` không có dòng này.
2. Lỗi thật khi dùng Triton cũ trên RTX 5070 Ti, theo [một thread trên diễn đàn PyTorch](https://discuss.pytorch.org/t/rtx-5070-ti-blackwell-pytorch-nightly-triton-still-getting-sm-120-is-not-defined-for-option-gpu-name-error/220460) (5/2025): `ptxas fatal : Value 'sm_120' is not defined for option 'gpu-name'`. Người hỏi chỉ có Triton 3.2.0.
3. Trên [diễn đàn PyTorch](https://discuss.pytorch.org/t/rtx-5050-sm-120-support-timeline-when-in-stable-pytorch/224288/8) (6/2026), ptrblck viết: "PyTorch does support all Blackwell architectures since the 2.7.0 release if built with CUDA 12.8". Ở thread trước, cùng người đó viết "I don't think triton is supported on Windows"; bảng wheel trong RELEASE.md của Triton cũng chỉ có manylinux (Linux). Nếu PC của bạn chạy Windows, hãy dùng WSL2 hoặc Linux.

Phiên bản Triton mà mỗi nhánh phát hành PyTorch ghim (file `.ci/docker/triton_version.txt` của [pytorch/pytorch](https://github.com/pytorch/pytorch), đọc trực tiếp từng nhánh `release/2.x`). Cột CUDA lấy từ bảng tương thích trong `RELEASE.md` của cùng repo:

| PyTorch | Triton ghim | Bản CUDA của wheel (ổn định; thử nghiệm) | Dùng được trên RTX 5060? |
| --- | --- | --- | --- |
| 2.6 | 3.2.0 | 11.8, 12.4; 12.6 | Không (Triton 3.2 thiếu `sm_120`) |
| 2.7 | 3.3.1 | 11.8, 12.6; 12.8 | Có, chỉ với wheel cu128 |
| 2.8 | 3.4.0 | 12.6, 12.8; 12.9 | Có, wheel cu128 trở lên |
| 2.9 | 3.5.1 | 12.6, 12.8; 13.0 | Có, wheel cu128 trở lên |
| 2.10 | 3.6.0 | 12.6, 12.8; 13.0 | Có, wheel cu128 trở lên |
| 2.15 | 3.9.0 | 13.2; 13.4 | Có |

Cách cài: chọn wheel PyTorch có CUDA từ 12.8 trở lên trên trang cài đặt của PyTorch. `pip install torch` trên Linux tự kéo đúng bản `triton` đi kèm. Đừng `pip install -U triton` riêng: Inductor của mỗi bản PyTorch được thử với một bản Triton cụ thể. Kiểm nhanh: `python -c "import torch, triton; print(torch.__version__, torch.version.cuda, triton.__version__, torch.cuda.get_device_capability())"` phải in capability `(12, 0)` và Triton từ 3.3.

**Mac M3.** Không có Triton cho GPU của Apple: backend chính thức chỉ có NVIDIA và AMD. Nặng hơn, `pip install triton` trên macOS cũng không cài được: bảng tương thích trong `RELEASE.md` của Triton chỉ liệt kê wheel "manylinux" cho x86-64 và AArch64 (AArch64 từ 3.5.0). Interpreter `TRITON_INTERPRET=1` **có** chạy trên CPU, kiểm từ nguồn `python/triton/runtime/interpreter.py`. Nó chép mọi tensor sang CPU (`storage.cpu()`), thực hiện từng phép `tl.*` bằng numpy (`tl.dot` thành `np.matmul`), và chạy grid bằng ba vòng `for x in range(grid[0])` lồng nhau, đúng như `launch` của bản mô phỏng ở mục 1. Nhưng nó vẫn `import` thư viện biên dịch `triton._C.libtriton`, và đọc tensor qua `data_ptr()` của PyTorch. Vậy interpreter cần triton đã cài và cần torch, nên không chạy trực tiếp trên macOS được.

Ba phương án cho Mac, theo thứ tự nên thử:

1. **Docker Linux arm64 + interpreter.** Chạy container Linux arm64 (ví dụ `docker run -it --rm -v "$PWD":/w -w /w python:3.12 bash`), trong đó `pip install torch triton numpy` (torch bản CPU), rồi `TRITON_INTERPRET=1 python softmax_triton_demo.py`. Mọi file `_demo.py` của bài đã có nhánh `DEVICE = "cpu"` cho trường hợp này và bỏ phần đo. **Chưa kiểm trên Mac.** Interpreter dùng để kiểm đúng và đặt `print` trong kernel, không để đo tốc độ: nó chạy tuần tự, và `num_warps`, `num_stages` không có nghĩa.
2. **`mini_triton_sim_demo.py`** của mục 1 chạy trên mọi máy có numpy, kể cả macOS. Nó dạy đúng mô hình program/mask/stride nhưng không phải Triton.
3. **MLX** để viết kernel cho GPU của M3. `mx.fast.metal_kernel` nhận thân một kernel Metal theo kiểu CUDA, mỗi luồng một phần tử, chứ không theo khối như Triton. Ví dụ trong [tài liệu MLX](https://ml-explore.github.io/mlx/build/html/dev/custom_metal_kernels.html) (đọc từ file nguồn `docs/src/dev/custom_metal_kernels.rst` của repo ml-explore/mlx):

```python
source = """
    uint elem = thread_position_in_grid.x;
    T tmp = inp[elem];
    out[elem] = metal::exp(tmp);
"""
kernel = mx.fast.metal_kernel(name="myexp", input_names=["inp"], output_names=["out"], source=source)
out = kernel(inputs=[a], template=[("T", mx.float32)], grid=(a.size, 1, 1), threadgroup=(256, 1, 1),
             output_shapes=[a.shape], output_dtypes=[a.dtype])[0]
```

`thread_position_in_grid.x` ứng với `blockIdx.x * blockDim.x + threadIdx.x` của CUDA; `threadgroup` ứng với kích thước block. MLX không có mask tự động: nếu `grid` lớn hơn số phần tử, bạn tự viết `if (elem < n)`. Phần về đo byte vẫn áp dụng, chỉ đổi 448 GB/s thành băng thông bộ nhớ hợp nhất của M3.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "Một program Triton là một luồng." | Một program gần như một block CUDA, chạy trên 32 × `num_warps` luồng. `tl.program_id(0)` là `blockIdx.x`, không phải chỉ số toàn cục của luồng. | 1 |
| "`BLOCK_SIZE` là số luồng." | `BLOCK_SIZE` là số phần tử của khối. Số luồng do `num_warps` quyết định; khối 4096 với 8 warp là 16 số mỗi luồng. | 1, 3 |
| "`other=` chỉ là giá trị cho đủ ô, để 0 cũng được." | `other` phải trung hòa phép gộp theo sau: −inf cho max, 0 cho tổng và cho `tl.dot`. Hàng (−5, …, −9) với `other=0` cho tổng 0,0035 thay vì 1. | 1 |
| "Khối 1024 cho hàng 781 cột làm đọc thêm 24% byte." | Ô bị mask không đọc và không ghi bộ nhớ. Cái mất là thanh ghi và lane ngồi không, không phải băng thông. | 1, 4 |
| "Triton nhanh hơn CUDA." | Hai bản fused softmax cùng phải đọc và ghi 8 B mỗi phần tử, cùng cận 0,300 ms. Triton ngắn hơn và dễ đúng hơn, không vượt được phép đếm byte. | 4 |
| "Truyền tensor nào vào kernel cũng được, Triton tự lo." | Kernel chỉ nhận con trỏ. Kernel dùng `offs` một chiều mà nhận `x.t()` sẽ sai im lặng. Truyền stride, hoặc gọi `.contiguous()`. | 1, 2 |
| "`tl.dot` trên float32 là FP32 chuẩn như `cublasSgemm`." | Trên NVIDIA, mặc định là `input_precision="tf32"`. Cần FP32 đúng nghĩa thì truyền `"ieee"`. | 5 |
| "Autotune làm kernel nhanh hơn miễn phí." | Lần gọi đầu với mỗi bộ `key` mới phải biên dịch và đo mọi cấu hình. Đừng đo lần gọi đầu, và đừng đưa vào `key` thứ đổi liên tục như số token của batch. | 3 |
| "`pip install triton` là xong, trên mọi máy." | RTX 5060 cần Triton từ 3.3 đi cùng PyTorch bản CUDA từ 12.8, trên Linux hoặc WSL2. macOS không có wheel, nên cả interpreter cũng phải chạy trong Linux. | 7 |
| "`TRITON_INTERPRET=1` cho biết kernel nhanh hay chậm." | Interpreter chạy numpy, tuần tự từng program trên CPU. Nó chỉ kiểm đúng sai; `num_warps` và `num_stages` không có tác dụng. | 7 |

### Nguồn

- [Triton — Vector Addition tutorial](https://triton-lang.org/main/getting-started/tutorials/01-vector-add.html): `add_kernel`, grid `triton.cdiv(n_elements, meta['BLOCK_SIZE'])`, công thức GB/s `3 * x.numel() * x.element_size()`.
- [Triton — Fused Softmax tutorial](https://triton-lang.org/main/getting-started/tutorials/02-fused-softmax.html): kernel persistent với `tl.range(..., num_stages=num_stages)`, `num_warps = 8`, số đo 1405 / 1315 / 338 GB/s tại N = 4096.
- [Triton — Matrix Multiplication tutorial](https://triton-lang.org/main/getting-started/tutorials/03-matrix-multiplication.html) và file nguồn `python/tutorials/03-matrix-multiplication.py`: `tl.dot`, `GROUP_SIZE_M`, danh sách `triton.Config`, "on par with cuBLAS or rocBLAS".
- [triton-lang/triton](https://github.com/triton-lang/triton), commit `f8cddb9` (4/11/2026): `language/core.py` (`tl.load`, `tl.dot`), `language/semantic.py` (arange lũy thừa 2, `min_dot_size`), `runtime/interpreter.py`, `runtime/autotuner.py`, `testing.py` (`do_bench` xóa L2), `third_party/nvidia/backend/compiler.py` (`num_warps = 4`, `num_stages = 3`, `default_dot_input_precision = "tf32"`; nhánh `release/3.3.x`: `ptxas-blackwell`), `RELEASE.md` (bảng wheel manylinux).
- [pytorch/pytorch](https://github.com/pytorch/pytorch): `.ci/docker/triton_version.txt` của các nhánh `release/2.6` đến `release/2.15`, `RELEASE.md` (bảng CUDA), `torch/_logging/_registrations.py` (`output_code`), `torch/_inductor/wrapper_benchmark.py` (tiền tố `triton_poi`, `triton_red`, `triton_per`).
- [Diễn đàn PyTorch — RTX 5070 Ti, lỗi sm\_120 với Triton](https://discuss.pytorch.org/t/rtx-5070-ti-blackwell-pytorch-nightly-triton-still-getting-sm-120-is-not-defined-for-option-gpu-name-error/220460) và [RTX 5050 sm\_120 trong bản ổn định](https://discuss.pytorch.org/t/rtx-5050-sm-120-support-timeline-when-in-stable-pytorch/224288/8).
- [MLX — Custom Metal Kernels](https://ml-explore.github.io/mlx/build/html/dev/custom_metal_kernels.html), đọc từ nguồn `docs/src/dev/custom_metal_kernels.rst` của ml-explore/mlx.

## Hướng dẫn lab

Hai lab tuần này đo cùng một phép tính, softmax theo hàng trên ma trận 2²⁴ số float (64 MiB), bằng hai cách viết: CUDA tự tay (Lab 5) và Triton (Lab 6). Kết luận cần tự thấy bằng số của mình: softmax bị giới hạn bởi bộ nhớ, trần là 8 B mỗi phần tử ở 448 GB/s, tức 0,300 ms; cách chia hàng cho luồng (một warp hay một block mỗi hàng) quyết định có chạm gần trần hay không, và cách chia đúng đổi theo độ dài hàng N.

| Lab | Thư mục | Thời lượng | Máy | Cần đọc trước |
| --- | --- | --- | --- | --- |
| Lab 5: softmax CUDA, 4 kernel, 5 cỡ N, `ncu` | `lab5/` | khoảng 150 phút | PC (RTX 5060); Mac chỉ làm Bước 1–2 | Bài giảng 1, mục 2–4 |
| Lab 6: softmax Triton, `do_bench`, autotune | `lab6/` | khoảng 90 phút | PC Linux/WSL2; Mac theo mục "Lab 6 trên Mac" | Bài giảng 2, mục 1, 3, 4, 7 |

Tên file của lab khác tên file của bài giảng (`softmax_demo.cu`, `softmax_triton_demo.py`) và nội dung cũng khác. Đặt `lab5/` và `lab6/` cạnh `tuan11/`, giống Lab 3, Lab 4.

Trạng thái kiểm code. `softmax.cu` **chưa biên dịch bằng nvcc** (máy ảo dùng khi viết bài không có GPU, không có nvcc); phần host và phần device đã qua `clang++ -x cuda --cuda-host-only` và `--cuda-device-only -fsyntax-only -std=c++17 -Wall -Wextra` (clang 18, `--cuda-gpu-arch=sm_90`, header giả của Bài giảng 1), không lỗi, không cảnh báo, kể cả mọi bản template được gọi trong `main`. Code Triton **chưa chạy**: chỉ qua `python3 -m py_compile` và được đối chiếu API với mã nguồn triton-lang/triton (commit `f8cddb9`, như Bài giảng 2). `softmax_ref.c`, `plan.py` và `tri_mirror_np.py` **đã chạy thật** trên máy ảo dùng khi viết bài; số trên máy bạn sẽ khác. Mọi số GPU trong hai lab là **ước lượng**, ghi rõ ở từng chỗ.

### Lab 5 — Softmax CUDA: bốn kernel, năm cỡ hàng

Lab chạy bốn kernel trên năm cỡ N = 128, 1000, 1024, 4096, 32768, mỗi cỡ M = ⌊2²⁴ / N⌋ hàng (N = 4096 là ma trận 4096 × 4096). Kernel `sm_v0` và `sm_v1` là bản ba lượt và bản online của Bài giảng 1, chạy được với mọi N. `sm_v2` (warp/hàng) và `sm_v3` (block/hàng) giữ cả hàng trong thanh ghi, nhưng khác bản của bài giảng ở hai điểm: chúng nhận N bất kỳ không vượt sức chứa (ô thừa nạp −∞, như `mask` của Triton), và `main` tự chọn cấu hình theo N. N = 1000 có mặt để buộc phần ô thừa phải chạy.

#### Lab 5 · Bước 0 — Môi trường

Giống Bước 0 của Lab 3: CUDA Toolkit 12.8 trở lên (nên dùng 13.x), driver ≥ 570 (12.8) hoặc ≥ 580 (13.x). Chép `cuda_check.h` của tuần 11 vào `lab5/`. Muốn có cột `torch.softmax` thì cần PyTorch bản CUDA ≥ 12.8 trên Linux hoặc WSL2 (bảng ở mục 7 Bài giảng 2); không có thì bỏ cột đó.

```bash
mkdir -p lab5 && cd lab5
cp ../tuan11/cuda_check.h .          # file cua tuan 11, khong sua
# PC (Linux hoac WSL2)
nvcc -O3 -arch=sm_120 -lineinfo softmax.cu -o softmax
gcc  -O2 -fopenmp softmax_ref.c -o softmax_ref -lm
# Windows (x64 Native Tools Command Prompt): nvcc giong tren; phan CPU dung MinGW gcc nhu tuan 11
# Mac M3: chi lam Buoc 1 va Buoc 2
OMP="$(brew --prefix libomp)"
clang -O2 -Xpreprocessor -fopenmp -I"$OMP/include" -L"$OMP/lib" -lomp softmax_ref.c -o softmax_ref
```

Không thêm `-ffast-math` hay `--use_fast_math`: kernel đã chủ động dùng `__expf`, còn phần kiểm trên CPU cần `exp` chuẩn để làm thước đo.

#### Lab 5 · Bước 1 — Bản CPU: `softmax_ref.c`

Bản CPU làm hai việc. Một, nó là bản tham chiếu: cùng bộ sinh số với `softmax.cu`, in hai "vân tay" `y[1][0]` và `y[M-1][N-1]` mà GPU phải in lại gần đúng. Hai, nó cho thấy trên CPU, bỏ một lượt đọc cũng có lợi. Sai số được đo với bản double trên 17 hàng (hàng 0, M/16, 2M/16, …, hàng cuối).

```c
// softmax_ref.c - Lab 5, ban CPU: softmax theo hang, 3 luot va online 2 luot, kiem voi double
// gcc -O2 -fopenmp softmax_ref.c -o softmax_ref -lm        (khong -ffast-math)
// ./softmax_ref            -> chay 5 co N: 128, 1000, 1024, 4096, 32768 (moi co 2^24 phan tu)
// ./softmax_ref 4096       -> chi mot co
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#ifdef _OPENMP
#include <omp.h>
#endif

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

// cung bo sinh so voi softmax.cu: x trong [-10, 10)
static void fill(float* x, size_t n) {
    unsigned s = 1;
    for (size_t i = 0; i < n; i++) {
        s = s * 1664525u + 1013904223u;
        x[i] = (s >> 8) * (20.0f / 16777216.0f) - 10.0f;
    }
}

// (a) 3 luot: max, tong exp, ghi
static void sm_3luot(const float* x, float* y, int M, int N) {
#pragma omp parallel for schedule(static)
    for (int r = 0; r < M; r++) {
        const float* a = x + (size_t)r * N;
        float* o = y + (size_t)r * N;
        float m = -INFINITY;
        for (int c = 0; c < N; c++) m = a[c] > m ? a[c] : m;
        float d = 0.0f;
        for (int c = 0; c < N; c++) d += expf(a[c] - m);
        float inv = 1.0f / d;
        for (int c = 0; c < N; c++) o[c] = expf(a[c] - m) * inv;
    }
}

// (b) online: luot 1 giu cap (m, d), luot 2 ghi
static void sm_online(const float* x, float* y, int M, int N) {
#pragma omp parallel for schedule(static)
    for (int r = 0; r < M; r++) {
        const float* a = x + (size_t)r * N;
        float* o = y + (size_t)r * N;
        float m = -INFINITY, d = 0.0f;
        for (int c = 0; c < N; c++) {
            float v = a[c];
            if (v > m) { d = d * expf(m - v) + 1.0f; m = v; }   // max doi: thu nho d cu
            else       { d += expf(v - m); }
        }
        float inv = 1.0f / d;
        for (int c = 0; c < N; c++) o[c] = expf(a[c] - m) * inv;
    }
}

// sai so lon nhat so voi double, tren 17 hang (0, M/16, 2M/16, ..., M-1)
static double max_err(const float* x, const float* y, int M, int N) {
    double worst = 0;
    for (int k = 0; k <= 16; k++) {
        int r = k < 16 ? (int)((long)M * k / 16) : M - 1;
        const float* a = x + (size_t)r * N;
        double m = -INFINITY, d = 0;
        for (int c = 0; c < N; c++) m = a[c] > m ? a[c] : m;
        for (int c = 0; c < N; c++) d += exp((double)a[c] - m);
        for (int c = 0; c < N; c++) {
            double e = fabs(y[(size_t)r * N + c] - exp((double)a[c] - m) / d);
            worst = e > worst ? e : worst;
        }
    }
    return worst;
}

static void run(int N) {
    const int M = (1 << 24) / N;                       // ~2^24 phan tu, 64 MiB moi ma tran
    const size_t n = (size_t)M * N;
    float* x = malloc(n * sizeof(float));
    float* y = malloc(n * sizeof(float));
    if (!x || !y) { fprintf(stderr, "het RAM\n"); exit(1); }
    fill(x, n);
    printf("== M = %d hang x N = %d cot (%zu MiB)\n", M, N, n * 4 >> 20);
    const char* ten[2] = {"(a) 3 luot", "(b) online 2 luot"};
    for (int v = 0; v < 2; v++) {
        double best = 1e30;
        for (int rep = 0; rep < 3; rep++) {            // lay lan nhanh nhat trong 3 lan
            double t0 = now();
            if (v == 0) sm_3luot(x, y, M, N); else sm_online(x, y, M, N);
            double t = now() - t0;
            best = t < best ? t : best;
        }
        double s0 = 0;
        for (int c = 0; c < N; c++) s0 += y[c];
        printf("%-18s %8.2f ms  %5.2f GB/s (8 B/phan tu)  sai so %.1e  tong hang 0 = %.6f\n",
               ten[v], best * 1e3, 8.0 * n / best / 1e9, max_err(x, y, M, N), s0);
    }
    // "van tay": GPU phai in ra cung hai so nay (sai khac <= ~1e-6 tuong doi)
    printf("van tay: y[1][0] = %.6e   y[M-1][N-1] = %.6e\n", y[N], y[n - 1]);
    free(x);
    free(y);
}

int main(int argc, char** argv) {
#ifdef _OPENMP
    printf("OpenMP: %d luong\n", omp_get_max_threads());
#endif
    if (argc > 1) { run(atoi(argv[1])); return 0; }
    const int Ns[5] = {128, 1000, 1024, 4096, 32768};
    for (int i = 0; i < 5; i++) run(Ns[i]);
    return 0;
}
```

Kết quả thật (`gcc -O2 -fopenmp`, máy ảo dùng khi viết bài, 2 luồng; số trên máy bạn sẽ khác):

```bash
OpenMP: 2 luong
== M = 131072 hang x N = 128 cot (64 MiB)
(a) 3 luot            71.02 ms   1.89 GB/s (8 B/phan tu)  sai so 5.7e-08  tong hang 0 = 1.000000
(b) online 2 luot     53.98 ms   2.49 GB/s (8 B/phan tu)  sai so 5.7e-08  tong hang 0 = 1.000000
van tay: y[1][0] = 2.961790e-05   y[M-1][N-1] = 9.451758e-07
== M = 16777 hang x N = 1000 cot (63 MiB)
(a) 3 luot            71.72 ms   1.87 GB/s (8 B/phan tu)  sai so 2.7e-08  tong hang 0 = 1.000000
(b) online 2 luot     50.59 ms   2.65 GB/s (8 B/phan tu)  sai so 2.7e-08  tong hang 0 = 1.000001
van tay: y[1][0] = 1.332935e-04   y[M-1][N-1] = 4.082675e-04
== M = 16384 hang x N = 1024 cot (64 MiB)
(a) 3 luot            69.87 ms   1.92 GB/s (8 B/phan tu)  sai so 2.8e-08  tong hang 0 = 1.000000
(b) online 2 luot     48.28 ms   2.78 GB/s (8 B/phan tu)  sai so 2.8e-08  tong hang 0 = 1.000001
van tay: y[1][0] = 4.443004e-08   y[M-1][N-1] = 1.367382e-07
== M = 4096 hang x N = 4096 cot (64 MiB)
(a) 3 luot            86.58 ms   1.55 GB/s (8 B/phan tu)  sai so 2.6e-08  tong hang 0 = 1.000004
(b) online 2 luot     49.21 ms   2.73 GB/s (8 B/phan tu)  sai so 2.9e-08  tong hang 0 = 1.000004
van tay: y[1][0] = 1.191345e-05   y[M-1][N-1] = 3.522858e-08
== M = 512 hang x N = 32768 cot (64 MiB)
(a) 3 luot            96.81 ms   1.39 GB/s (8 B/phan tu)  sai so 1.8e-08  tong hang 0 = 1.000024
(b) online 2 luot     50.68 ms   2.65 GB/s (8 B/phan tu)  sai so 1.8e-08  tong hang 0 = 1.000024
van tay: y[1][0] = 7.282450e-12   y[M-1][N-1] = 4.567217e-09
```

Đọc kết quả. Cả năm cỡ đều cho sai số dưới 6 × 10⁻⁸, tức vài ulp của float, nên `expf` chuẩn cộng bằng float là đủ làm tham chiếu. Bản online nhanh hơn bản ba lượt 1,3–1,9 lần dù số lần gọi `expf` như nhau (2 lần mỗi phần tử): nó bỏ hẳn một lượt quét hàng. Khoảng cách lớn nhất ở N = 32768; một giải thích hợp lý (chưa kiểm) là hàng 128 KB không còn nằm trong cache gần của một nhân CPU, nên lượt đọc thêm phải đi xa hơn. Dòng "tổng hàng 0" lệch 1 khoảng 2,4 × 10⁻⁵ ở N = 32768 không phải lỗi softmax: đó là sai số khi cộng 32768 số float đầu ra theo thứ tự.

Trên Ryzen 5 4600G (12 luồng), ước lượng mỗi bản nhanh hơn số trên khoảng 4–6 lần, tức cỡ 10–15 GB/s cho bản online (ước lượng, chưa đo). Vẫn kém trần 448 GB/s của GPU hơn 30 lần.

#### Lab 5 · Bước 2 — Tính trước cấu hình bằng python: `plan.py`

Trước khi viết kernel, tính xem mỗi cỡ N dùng kernel nào, bao nhiêu luồng ngồi chơi, và lưới có bao nhiêu đợt (wave). `plan.py` còn mô phỏng phép gộp (m, d) của `sm_v1`: 256 luồng, mỗi warp gộp bằng cây XOR, rồi 8 kết quả gộp lần nữa qua 32 ô shared. Nó chạy hai lần, có và không có dòng kiểm `m == -inf` trong `rescale`.

```python
# plan.py - Lab 5, Buoc 2: tinh truoc cau hinh kernel cho tung N, roi mo phong phep gop (m, d)
# cua sm_v1 bang numpy (32 lane x 8 warp, cay XOR), ca khi co luong khong co phan tu nao.
# python3 plan.py
import numpy as np

SM, LUONG_SM, BW = 30, 1536, 448e9          # RTX 5060: 30 SM, 1536 luong/SM, 448 GB/s


def cau_hinh(N):
    """Kernel nao chay voi N nay, va voi cau hinh nao (giong ham chon trong softmax.cu)."""
    v2 = 4 if N <= 128 else (32 if N <= 1024 else None)          # PER cua warp/hang
    if N <= 1024:
        v3 = (256, 4)
    elif N <= 4096:
        v3 = (256, 16)
    elif N <= 32768:
        v3 = (1024, 32)
    else:
        v3 = None
    return v2, v3


def dot(so_block, luong_block):
    bps = min(LUONG_SM // luong_block, 32)                       # block/SM theo so luong
    return so_block / (SM * bps)


print("(1) cau hinh va so dot (wave) cho tung N; moi co ~2^24 phan tu = 64 MiB")
print(f"{'N':>6} {'M':>7} {'tran ms':>8} | {'v0/v1: luong ranh luot 1':>25} | "
      f"{'v2 warp/hang: PER, lap day':>27} {'dot':>6} | {'v3 block/hang: NT x PER, lap day':>33} {'dot':>6}")
for N in (128, 1000, 1024, 4096, 32768):
    M = (1 << 24) // N
    tran = 8 * M * N / BW * 1e3
    ranh = max(0, 256 - N) / 256
    v2, v3 = cau_hinh(N)
    s2 = f"{v2:>3}, {N / (32 * v2):6.1%}" if v2 else "khong dung"
    d2 = f"{dot(-(-M // 8), 256):6.1f}" if v2 else "-"
    s3 = f"{v3[0]:>4} x {v3[1]:>2}, {N / (v3[0] * v3[1]):6.1%}" if v3 else "khong dung"
    d3 = f"{dot(M, v3[0]):6.1f}" if v3 else "-"
    print(f"{N:>6} {M:>7} {tran:8.3f} | {ranh:25.0%} | {s2:>27} {d2:>6} | {s3:>33} {d3:>6}")


# ---------- (2) mo phong phep gop (m, d) cua sm_v1: block 256 luong = 8 warp ----------
def rescale(d, m, mn, an_toan):
    with np.errstate(invalid="ignore"):
        if an_toan:
            return np.where(m == -np.inf, np.float32(0), d * np.exp(m - mn))
        return d * np.exp(m - mn)                                 # khong kiem m = -inf


def warp_md(m, d, an_toan):
    """m, d: mang 32 phan tu (moi lane mot cap). Cay XOR 5 buoc nhu __shfl_xor_sync."""
    for off in (16, 8, 4, 2, 1):
        idx = np.arange(32) ^ off
        m2, d2 = m[idx], d[idx]
        mn = np.maximum(m, m2)
        d = rescale(d, m, mn, an_toan) + rescale(d2, m2, mn, an_toan)
        m = mn
    return m, d


def sm_v1_md(row, NT=256, an_toan=True):
    N = len(row)
    m = np.full(NT, -np.inf, np.float32)
    d = np.zeros(NT, np.float32)
    for t in range(NT):                                           # luot 1: luong t doc t, t+NT, ...
        for c in range(t, N, NT):
            v = row[c]
            mn = max(m[t], v)
            d[t] = rescale(d[t], m[t], mn, an_toan) + np.exp(v - mn)
            m[t] = mn
    sm, sd = np.empty(NT // 32, np.float32), np.empty(NT // 32, np.float32)
    for w in range(NT // 32):                                     # moi warp gop, lane 0 ghi shared
        mw, dw = warp_md(m[32 * w:32 * w + 32], d[32 * w:32 * w + 32], an_toan)
        sm[w], sd[w] = mw[0], dw[0]
    m32 = np.full(32, -np.inf, np.float32); m32[:NT // 32] = sm   # lane >= 8 nhan (-inf, 0)
    d32 = np.zeros(32, np.float32); d32[:NT // 32] = sd
    mf, df = warp_md(m32, d32, an_toan)
    return mf[0], df[0]


print("\n(2) gop (m, d) cua sm_v1 (block 256 luong), so voi numpy float64")
rng = np.random.default_rng(0)
for N in (128, 1000, 4096):
    row = (rng.random(N, dtype=np.float32) * 20 - 10).astype(np.float32)
    m_ref = float(row.max())
    d_ref = float(np.exp(row.astype(np.float64) - m_ref).sum())
    for an_toan in (True, False):
        m, d = sm_v1_md(row, an_toan=an_toan)
        print(f"N = {N:5d}, rescale {'co kiem -inf ' if an_toan else 'KHONG kiem -inf'}: "
              f"m = {m:.4f} (dung {m_ref:.4f}), d = {d:.6f} (dung {d_ref:.6f})")
```

Kết quả thật (`python3 plan.py`, numpy 2.5.3):

```bash
(1) cau hinh va so dot (wave) cho tung N; moi co ~2^24 phan tu = 64 MiB
     N       M  tran ms |  v0/v1: luong ranh luot 1 |  v2 warp/hang: PER, lap day    dot |  v3 block/hang: NT x PER, lap day    dot
   128  131072    0.300 |                       50% |                   4, 100.0%   91.0 |                  256 x  4,  12.5%  728.2
  1000   16777    0.300 |                        0% |                  32,  97.7%   11.7 |                  256 x  4,  97.7%   93.2
  1024   16384    0.300 |                        0% |                  32, 100.0%   11.4 |                  256 x  4, 100.0%   91.0
  4096    4096    0.300 |                        0% |                  khong dung      - |                  256 x 16, 100.0%   22.8
 32768     512    0.300 |                        0% |                  khong dung      - |                 1024 x 32, 100.0%   17.1

(2) gop (m, d) cua sm_v1 (block 256 luong), so voi numpy float64
N =   128, rescale co kiem -inf : m = 9.9442 (dung 9.9442), d = 5.981535 (dung 5.981534)
N =   128, rescale KHONG kiem -inf: m = 9.9442 (dung 9.9442), d = nan (dung 5.981534)
N =  1000, rescale co kiem -inf : m = 9.9900 (dung 9.9900), d = 58.307678 (dung 58.307677)
N =  1000, rescale KHONG kiem -inf: m = 9.9900 (dung 9.9900), d = nan (dung 58.307677)
N =  4096, rescale co kiem -inf : m = 9.9989 (dung 9.9989), d = 212.743164 (dung 212.743199)
N =  4096, rescale KHONG kiem -inf: m = 9.9989 (dung 9.9989), d = nan (dung 212.743199)
```

Đọc kết quả, phần (1). Trần thời gian của mọi cỡ là 0,300 ms vì mọi cỡ đều có 2²⁴ phần tử. Với N = 128, bản block/hàng 256 luồng để một nửa số luồng ngồi chơi ngay lượt đầu, và `sm_v3` dùng 256 × 4 = 1024 ô cho 128 số, chỉ lấp đầy 12,5%. Trong khi đó `sm_v2` dùng đúng 4 số mỗi lane, lấp đầy 100%. Với N = 4096 và 32768, warp/hàng không dùng được nữa: 32 lane phải giữ 128 hoặc 1024 số mỗi lane, vượt xa 255 thanh ghi. Đó là ranh giới chọn warp/hàng hay block/hàng mà Bước 4 sẽ kiểm bằng số đo.

Phần (2) là lý do dòng kiểm `m == -INFINITY` trong `rescale` không thể bỏ. Bạn có thể nghĩ nó chỉ cần khi có luồng không nhận phần tử nào (N = 128 < 256 luồng). Nhưng N = 1000 và 4096 cũng ra NaN: ở bước gộp thứ hai, lane 8–31 của warp đầu nhận cặp (−∞, 0) vì block chỉ có 8 warp. Khi đó −∞ − (−∞) = NaN, và 0 × NaN vẫn là NaN.

#### Lab 5 · Bước 3 — Bản GPU: `softmax.cu`

Phần reduction (`warp_max`, `warp_sum`, `rescale`, `warp_md`, `block_max`, `block_sum`, `block_md`) chép nguyên từ `softmax_demo.cu`, không giảng lại. Phần mới nằm ở ba chỗ. Thứ nhất, `sm_v2` và `sm_v3` nạp `-INFINITY` vào ô có chỉ số `c >= C` và không ghi ô đó, nên một bản template chạy được cho cả dải N. Thứ hai, `bench` đổ `0xFF` vào `y` trước mỗi kernel: 4 byte `0xFF` là một số NaN, nên kernel nào quên ghi một ô sẽ hiện `SAI` thay vì "ăn ké" kết quả của kernel trước. Thứ ba, `run` chọn cấu hình theo N đúng như bảng (1) của `plan.py`.

```cpp
// softmax.cu - Lab 5: softmax theo hang tren GPU, 4 kernel sm_v0..sm_v3, nhieu co N
// nvcc -O3 -arch=sm_120 -lineinfo softmax.cu -o softmax        (can cuda_check.h cua tuan 11)
// ./softmax          -> 5 co N: 128, 1000, 1024, 4096, 32768 (moi co ~2^24 phan tu = 64 MiB)
// ./softmax 4096     -> chi mot co
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "cuda_check.h"

constexpr unsigned FULL = 0xffffffffu;

// ---------- reduction: chep nguyen tu softmax_demo.cu (Bai giang 1, muc 4) ----------
__device__ __forceinline__ float warp_max(float v) {
    for (int off = 16; off > 0; off >>= 1) v = fmaxf(v, __shfl_xor_sync(FULL, v, off));
    return v;
}
__device__ __forceinline__ float warp_sum(float v) {
    for (int off = 16; off > 0; off >>= 1) v += __shfl_xor_sync(FULL, v, off);
    return v;
}
__device__ __forceinline__ float rescale(float d, float m, float mn) {
    return (m == -INFINITY) ? 0.0f : d * __expf(m - mn);      // bo dong kiem nay -> NaN (Buoc 2)
}
__device__ __forceinline__ void warp_md(float& m, float& d) {
    for (int off = 16; off > 0; off >>= 1) {
        float m2 = __shfl_xor_sync(FULL, m, off);
        float d2 = __shfl_xor_sync(FULL, d, off);
        float mn = fmaxf(m, m2);
        d = rescale(d, m, mn) + rescale(d2, m2, mn);
        m = mn;
    }
}
template <int NT> __device__ float block_max(float v) {
    __shared__ float sh[32];
    int lane = threadIdx.x % 32, w = threadIdx.x / 32;
    v = warp_max(v);
    if (lane == 0) sh[w] = v;
    __syncthreads();
    v = warp_max(lane < NT / 32 ? sh[lane] : -INFINITY);
    __syncthreads();
    return v;
}
template <int NT> __device__ float block_sum(float v) {
    __shared__ float sh[32];
    int lane = threadIdx.x % 32, w = threadIdx.x / 32;
    v = warp_sum(v);
    if (lane == 0) sh[w] = v;
    __syncthreads();
    v = warp_sum(lane < NT / 32 ? sh[lane] : 0.0f);
    __syncthreads();
    return v;
}
template <int NT> __device__ void block_md(float& m, float& d) {
    __shared__ float sm[32], sd[32];
    int lane = threadIdx.x % 32, w = threadIdx.x / 32;
    warp_md(m, d);
    if (lane == 0) { sm[w] = m; sd[w] = d; }
    __syncthreads();
    m = lane < NT / 32 ? sm[lane] : -INFINITY;
    d = lane < NT / 32 ? sd[lane] : 0.0f;
    warp_md(m, d);
    __syncthreads();
}

// ---------- sm_v0: block/hang, 3 luot doc tu bo nho toan cuc, C bat ky ----------
template <int NT> __global__ void __launch_bounds__(NT)
sm_v0(const float* __restrict__ x, float* __restrict__ y, int C) {
    const float* a = x + (size_t)blockIdx.x * C;
    float* o = y + (size_t)blockIdx.x * C;
    float m = -INFINITY;
    for (int c = threadIdx.x; c < C; c += NT) m = fmaxf(m, a[c]);
    m = block_max<NT>(m);
    float d = 0.0f;
    for (int c = threadIdx.x; c < C; c += NT) d += __expf(a[c] - m);
    d = block_sum<NT>(d);
    float inv = 1.0f / d;
    for (int c = threadIdx.x; c < C; c += NT) o[c] = __expf(a[c] - m) * inv;
}

// ---------- sm_v1: block/hang, online 2 luot, C bat ky ----------
template <int NT> __global__ void __launch_bounds__(NT)
sm_v1(const float* __restrict__ x, float* __restrict__ y, int C) {
    const float* a = x + (size_t)blockIdx.x * C;
    float* o = y + (size_t)blockIdx.x * C;
    float m = -INFINITY, d = 0.0f;
    for (int c = threadIdx.x; c < C; c += NT) {
        float v = a[c];
        float mn = fmaxf(m, v);
        d = rescale(d, m, mn) + __expf(v - mn);
        m = mn;
    }
    block_md<NT>(m, d);
    float inv = 1.0f / d;
    for (int c = threadIdx.x; c < C; c += NT) o[c] = __expf(a[c] - m) * inv;
}

// ---------- sm_v2: warp/hang, ca hang trong thanh ghi, C <= 32 * PER (o thua = -inf) ----------
template <int PER> __global__ void __launch_bounds__(256)
sm_v2(const float* __restrict__ x, float* __restrict__ y, int R, int C) {
    int row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    int lane = threadIdx.x % 32;
    if (row >= R) return;                              // ca warp cung thoat
    const float* a = x + (size_t)row * C;
    float* o = y + (size_t)row * C;
    float v[PER];
    float m = -INFINITY;
#pragma unroll
    for (int k = 0; k < PER; k++) {
        int c = lane + 32 * k;
        v[k] = c < C ? a[c] : -INFINITY;               // "mask" bang tay
        m = fmaxf(m, v[k]);
    }
    m = warp_max(m);
    float d = 0.0f;
#pragma unroll
    for (int k = 0; k < PER; k++) { v[k] = __expf(v[k] - m); d += v[k]; }   // exp(-inf) = 0
    d = warp_sum(d);
    float inv = 1.0f / d;
#pragma unroll
    for (int k = 0; k < PER; k++) {
        int c = lane + 32 * k;
        if (c < C) o[c] = v[k] * inv;
    }
}

// ---------- sm_v3: block/hang, ca hang trong thanh ghi, C <= NT * PER ----------
template <int NT, int PER> __global__ void __launch_bounds__(NT)
sm_v3(const float* __restrict__ x, float* __restrict__ y, int C) {
    const float* a = x + (size_t)blockIdx.x * C;
    float* o = y + (size_t)blockIdx.x * C;
    float v[PER];
    float m = -INFINITY;
#pragma unroll
    for (int k = 0; k < PER; k++) {
        int c = threadIdx.x + k * NT;
        v[k] = c < C ? a[c] : -INFINITY;
        m = fmaxf(m, v[k]);
    }
    m = block_max<NT>(m);
    float d = 0.0f;
#pragma unroll
    for (int k = 0; k < PER; k++) { v[k] = __expf(v[k] - m); d += v[k]; }
    d = block_sum<NT>(d);
    float inv = 1.0f / d;
#pragma unroll
    for (int k = 0; k < PER; k++) {
        int c = threadIdx.x + k * NT;
        if (c < C) o[c] = v[k] * inv;
    }
}

// ---------- host ----------
static double max_err(const std::vector<float>& x, const std::vector<float>& y, int R, int C) {
    double worst = 0;
    for (int k = 0; k <= 16; k++) {                    // 17 hang, giong softmax_ref.c
        int r = k < 16 ? (int)((long)R * k / 16) : R - 1;
        const float* a = &x[(size_t)r * C];
        double m = -INFINITY, d = 0;
        for (int c = 0; c < C; c++) m = a[c] > m ? a[c] : m;
        for (int c = 0; c < C; c++) d += std::exp((double)a[c] - m);
        for (int c = 0; c < C; c++) {
            double e = std::fabs(y[(size_t)r * C + c] - std::exp((double)a[c] - m) / d);
            if (!(e <= worst)) worst = e;              // NaN cung lam worst = NaN
        }
    }
    return worst;
}

template <class F> static float time_ms(F launch) {
    cudaEvent_t t0, t1;
    CUDA_CHECK(cudaEventCreate(&t0));
    CUDA_CHECK(cudaEventCreate(&t1));
    launch();                                          // khoi dong (va bat loi cau hinh)
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaDeviceSynchronize());
    CUDA_CHECK(cudaEventRecord(t0));
    for (int i = 0; i < 20; i++) launch();
    CUDA_CHECK(cudaEventRecord(t1));
    CUDA_CHECK(cudaEventSynchronize(t1));
    CUDA_CHECK_LAUNCH();
    float ms = 0;
    CUDA_CHECK(cudaEventElapsedTime(&ms, t0, t1));
    CUDA_CHECK(cudaEventDestroy(t0));
    CUDA_CHECK(cudaEventDestroy(t1));
    return ms / 20;
}

struct Ctx { int R, C; size_t n; std::vector<float> hx, hy; float *dx, *dy; };

template <class F> static void bench(const char* name, Ctx& t, F launch) {
    CUDA_CHECK(cudaMemset(t.dy, 0xFF, t.n * sizeof(float)));   // 0xFFFFFFFF = NaN: kernel quen ghi -> SAI
    float ms = time_ms(launch);
    CUDA_CHECK(cudaMemcpy(t.hy.data(), t.dy, t.n * sizeof(float), cudaMemcpyDeviceToHost));
    double gbs = 8.0 * t.n / (ms * 1e-3) / 1e9;
    double err = max_err(t.hx, t.hy, t.R, t.C);
    printf("%-26s %8.3f ms %7.1f GB/s %5.1f%%  sai so %.1e  %s\n", name, ms, gbs, gbs / 448 * 100, err,
           err < 1e-5 ? "DAT" : "SAI");
}

static void run(int C) {
    constexpr int NT = 256;
    const int R = (1 << 24) / C;
    Ctx t;
    t.R = R; t.C = C; t.n = (size_t)R * C;
    t.hx.resize(t.n); t.hy.resize(t.n);
    unsigned s = 1;                                    // cung bo sinh so voi softmax_ref.c
    for (size_t i = 0; i < t.n; i++) { s = s * 1664525u + 1013904223u; t.hx[i] = (s >> 8) * (20.0f / 16777216.0f) - 10.0f; }
    CUDA_CHECK(cudaMalloc((void**)&t.dx, t.n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&t.dy, t.n * sizeof(float)));
    CUDA_CHECK(cudaMemcpy(t.dx, t.hx.data(), t.n * sizeof(float), cudaMemcpyHostToDevice));
    printf("== M = %d hang x N = %d cot (%zu MiB), tran 448 GB/s -> >= %.3f ms cho 8 B/phan tu\n",
           R, C, t.n * 4 >> 20, 8.0 * t.n / 448e9 * 1e3);
    float *dx = t.dx, *dy = t.dy;

    bench("sm_v0 3 luot, block/hang", t, [&] { sm_v0<NT><<<R, NT>>>(dx, dy, C); });
    bench("sm_v1 online, block/hang", t, [&] { sm_v1<NT><<<R, NT>>>(dx, dy, C); });

    constexpr int WPB = NT / 32;                       // 8 hang moi block
    const int g2 = (R + WPB - 1) / WPB;
    if (C <= 128)       bench("sm_v2 warp/hang, PER 4", t, [&] { sm_v2<4><<<g2, NT>>>(dx, dy, R, C); });
    else if (C <= 1024) bench("sm_v2 warp/hang, PER 32", t, [&] { sm_v2<32><<<g2, NT>>>(dx, dy, R, C); });
    else                printf("%-26s (khong chay: hang khong vua 32 lane)\n", "sm_v2 warp/hang");

    if (C <= 1024)       bench("sm_v3 block/hang, 256x4", t, [&] { sm_v3<256, 4><<<R, 256>>>(dx, dy, C); });
    else if (C <= 4096)  bench("sm_v3 block/hang, 256x16", t, [&] { sm_v3<256, 16><<<R, 256>>>(dx, dy, C); });
    else if (C <= 32768) bench("sm_v3 block/hang, 1024x32", t, [&] { sm_v3<1024, 32><<<R, 1024>>>(dx, dy, C); });
    else                 printf("%-26s (khong chay: hang qua dai)\n", "sm_v3 block/hang");

    // van tay cua lan chay cuoi, so voi dong "van tay" cua ./softmax_ref
    printf("van tay: y[1][0] = %.6e   y[M-1][N-1] = %.6e\n", t.hy[C], t.hy[t.n - 1]);
    CUDA_CHECK(cudaFree(t.dx));
    CUDA_CHECK(cudaFree(t.dy));
}

int main(int argc, char** argv) {
    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    printf("GPU: %s, sm_%d%d, %d SM, L2 %d MiB\n", p.name, p.major, p.minor, p.multiProcessorCount,
           p.l2CacheSize >> 20);
    if (argc > 1) {
        int C = atoi(argv[1]);
        if (C < 1 || C > (1 << 20)) { fprintf(stderr, "N phai trong [1, 1048576]\n"); return 1; }
        run(C);
        return 0;
    }
    const int Ns[5] = {128, 1000, 1024, 4096, 32768};
    for (int i = 0; i < 5; i++) run(Ns[i]);
    return 0;
}
```

Biên dịch bằng lệnh ở Bước 0 rồi chạy `./softmax` (cả 5 cỡ, mỗi cỡ cần khoảng 128 MiB VRAM và 128 MiB RAM; phần kiểm trên CPU mất vài giây mỗi cỡ) hoặc `./softmax 4096` (một cỡ). Trạng thái kiểm code: **chưa biên dịch bằng nvcc**; đã qua `clang++ -x cuda --cuda-host-only` và `--cuda-device-only -fsyntax-only -std=c++17 -Wall -Wextra` (clang 18, `sm_90`, header giả), không lỗi, không cảnh báo. Để chắc bước kiểm device thật sự dịch từng bản template, khi viết bài đã cố ý chèn một dòng sai vào thân `sm_v3`: clang báo lỗi ở cả ba bản `<256, 4>`, `<256, 16>`, `<1024, 32>`.

Xem thanh ghi và spill (mục 5 tuần 12) trước khi đo:

```bash
nvcc -O3 -arch=sm_120 -Xptxas -v softmax.cu -o softmax 2>&1 | grep -E "Compiling|registers|spill"
```

`__launch_bounds__(1024)` của `sm_v3<1024, 32>` buộc mỗi luồng dùng tối đa 65536 / 1024 = 64 thanh ghi, trong khi riêng hàng đã chiếm 32. Nếu dòng của nó báo `bytes spill stores` khác 0, ghi lại: một phần hàng đang bị đẩy ra local memory (thực chất là VRAM qua L1), và cột N = 32768 của `sm_v3` sẽ thấp hơn kỳ vọng.

Cột `torch.softmax` lấy từ `torch_ref.py`, đo cùng kiểu (khởi động 1 lần, rồi 20 lần giữa hai `cudaEvent`). Dữ liệu là số ngẫu nhiên cùng khoảng \[−10, 10); thời gian không phụ thuộc giá trị, và sai số được so với chính `torch.softmax` bản float64. File chỉ qua `py_compile` (máy ảo dùng khi viết bài không có PyTorch); **chưa chạy**.

```python
# torch_ref.py - Lab 5: do torch.softmax cung 5 co N, cung cach do voi softmax.cu
# (khoi dong 1 lan, roi 20 lan giua hai cudaEvent), de dien cot "torch" cua bang Buoc 4.
# python torch_ref.py
import torch

assert torch.cuda.is_available(), "can GPU NVIDIA va PyTorch ban CUDA"
print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0))


def fill(n):
    """Du lieu trong [-10, 10) nhu softmax.cu. Khong can dung tung so: thoi gian softmax
    khong phu thuoc gia tri, va sai so duoc kiem voi chinh torch.softmax ban float64."""
    g = torch.Generator().manual_seed(1)
    return torch.rand(n, generator=g) * 20 - 10


for N in (128, 1000, 1024, 4096, 32768):
    M = (1 << 24) // N
    x = fill(M * N).view(M, N).cuda()
    y = torch.softmax(x, dim=1)                        # khoi dong
    t0 = torch.cuda.Event(enable_timing=True)
    t1 = torch.cuda.Event(enable_timing=True)
    torch.cuda.synchronize()
    t0.record()
    for _ in range(20):
        y = torch.softmax(x, dim=1)
    t1.record()
    torch.cuda.synchronize()
    ms = t0.elapsed_time(t1) / 20
    gbs = 8 * M * N / (ms * 1e-3) / 1e9
    ref = torch.softmax(x.double(), dim=1)
    print(f"N = {N:5d}: torch.softmax {ms:7.3f} ms {gbs:6.1f} GB/s {gbs / 448:6.1%}  "
          f"sai so voi float64 {(y - ref).abs().max().item():.1e}")
```

Bạn phải đoán trước được ba điều nhờ Bước 1–2: mọi dòng in `DAT`; hai số "vân tay" khớp dòng tương ứng của `./softmax_ref` tới khoảng 5 chữ số (GPU dùng `__expf`, CPU dùng `expf`, nên lệch ở chữ số thứ 6–7 là bình thường); và `sm_v2` không chạy với N = 4096, 32768.

#### Lab 5 · Bước 4 — Điền bảng kết quả

Chép cột GB/s (tính theo 8 B mỗi phần tử) từ `./softmax` và `python torch_ref.py`. Trần cho mọi dòng là 448 GB/s, tức 0,300 ms; dòng nào vượt trần là đo sai.

| N | M | `sm_v0` 3 lượt, block | `sm_v1` online, block | `sm_v2` warp/hàng | `sm_v3` block/hàng | `torch.softmax` | Nhanh nhất, % của 448 | Mọi dòng DAT? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 128 | 131072 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 1000 | 16777 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 1024 | 16384 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 4096 | 4096 | \_\_\_ | \_\_\_ | không chạy | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 32768 | 512 | \_\_\_ | \_\_\_ | không chạy | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Trả lời bằng số trong bảng:

1. Ở N = 128, `sm_v2` nhanh hơn `sm_v3` bao nhiêu lần? Dùng cột "lấp đầy" và "đợt" của `plan.py` để giải thích.
2. Ở N = 1024, warp/hàng và block/hàng chênh nhau bao nhiêu phần trăm? Từ hai dòng N = 128 và N = 1024, bạn đặt ranh giới "dưới N nào thì chọn warp/hàng" ở đâu cho máy của mình?
3. N = 1000 so với N = 1024: ô thừa (2,3% lane không có việc ở lượt cuối) làm chậm bao nhiêu?
4. Ở N = 4096, `sm_v0` (danh nghĩa 16 B mỗi phần tử) kém `sm_v3` (8 B) bao nhiêu? Nếu kém ít hơn nhiều so với tỉ lệ 16 / 8 = 2, điều đó gợi ý gì về lượt đọc lại? Bước 5 sẽ kiểm.
5. Ở N = 32768, `sm_v1` (đọc hàng 2 lần) có thắng `sm_v3` (đọc 1 lần) không? Nếu có, nghi phạm là spill ở Bước 3, chỉ có 1 block mỗi SM, hay đợt cuối lẻ (512 = 17 × 30 + 2)?
6. `torch.softmax` có thắng kernel tốt nhất của bạn ở cỡ nào không?

#### Lab 5 · Bước 5 — Kiểm lượt đọc lại bằng `ncu`

Bài giảng 1 (mục 2) dự đoán: khi ba lượt nằm trong cùng một block, lượt 2 và 3 của `sm_v0` phần lớn trúng L1 hoặc L2, nên số byte đọc từ DRAM gần 8 B chứ không phải 16 B mỗi phần tử. Bước này kiểm dự đoán đó.

| Điều cần xem | Metric | Nguồn tên metric | Dự đoán |
| --- | --- | --- | --- |
| Byte đọc từ DRAM | `dram__bytes_read.sum` | đã dùng ở Lab 3, Lab 4 | cả ba kernel cỡ 67 MB (= 64 MiB) ở N = 4096, nếu lượt đọc lại trúng cache; 201 MB nếu không trúng lần nào |
| Byte ghi xuống DRAM | `dram__bytes_write.sum` | mới, kiểm bằng `ncu --query-metrics` | cỡ 67 MB cho mọi kernel |
| Băng thông DRAM | `dram__throughput.avg.pct_of_peak_sustained_elapsed` | đã dùng ở Lab 3, Lab 4 | cao nhất ở kernel nhanh nhất của Bước 4 |
| Tỉ lệ trúng L1 | `l1tex__t_sector_hit_rate.pct` | mới, kiểm bằng `ncu --query-metrics` | `sm_v0` cao nhất, `sm_v1` thấp hơn, `sm_v3` gần 0 ở N = 4096; cả ba thấp ở N = 32768 |
| Tỉ lệ trúng L2 | `lts__t_sector_hit_rate.pct` | mới, kiểm bằng `ncu --query-metrics` | ở N = 32768, `sm_v0` và `sm_v1` dựa vào L2 nhiều hơn L1 |
| Thanh ghi mỗi luồng | `launch__registers_per_thread` | đã dùng ở Lab 4 | khớp con số `-Xptxas -v` ở Bước 3 |

Lý do của dự đoán L1 (chưa đo). Ở N = 4096, một SM giữ tối đa 6 block 256 luồng, tức 6 × 16 KB = 96 KB hàng đang xử lý, vừa với L1 của một SM. Ở N = 32768, mỗi hàng 128 KB, 6 block là 768 KB, vượt xa L1. Nhưng 30 SM × 768 KB ≈ 23 MB vẫn dưới L2 32 MB, nên lượt đọc lại vẫn có thể trúng L2.

```bash
# 0) Kiem ten metric tren may ban (ten nao khong co thi sua bien M cho dung)
ncu --query-metrics | grep -i -E "dram__bytes|dram__throughput|t_sector_hit_rate|registers_per_thread"

# 1) Hai co N, ba kernel block/hang, moi kernel 1 lan goi dau tien, xuat CSV
M=dram__bytes_read.sum,dram__bytes_write.sum,\
dram__throughput.avg.pct_of_peak_sustained_elapsed,\
l1tex__t_sector_hit_rate.pct,lts__t_sector_hit_rate.pct,launch__registers_per_thread
for N in 4096 32768; do
    for k in sm_v0 sm_v1 sm_v3; do
        ncu --kernel-name regex:$k --launch-count 1 --metrics $M --csv ./softmax $N > ncu_${k}_$N.csv
    done
done
```

`regex:sm_v0` khớp mọi kernel có chữ `sm_v0` trong tên, kể cả phần template `<256>`; vì tên ba kernel không chứa nhau nên không bị khớp nhầm. Hai điều cần biết khi đọc số. Một, theo mặc định `ncu` xoá cache trước mỗi lần đo (cờ `--cache-control all`), nên mọi lần trúng L1, L2 đếm được là do chính kernel đọc lại dữ liệu của nó, không phải do lần chạy trước để lại. Hai, các tỉ lệ trúng gộp cả lượt đọc lẫn lượt ghi, nên dùng chúng để so tương đối giữa ba kernel; bằng chứng chính vẫn là `dram__bytes_read.sum`. Nếu `ncu` báo không có quyền đọc bộ đếm, xem mục 7 Bài giảng 1 tuần 12.

| Kernel, N | DRAM đọc (MB) | DRAM ghi (MB) | DRAM % | L1 trúng % | L2 trúng % | Thanh ghi/luồng |
| --- | --- | --- | --- | --- | --- | --- |
| `sm_v0`, 4096 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| `sm_v1`, 4096 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| `sm_v3`, 4096 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| `sm_v0`, 32768 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| `sm_v1`, 32768 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| `sm_v3`, 32768 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Trả lời: dự đoán của Bài giảng 1 đúng hay sai ở N = 4096? Ở N = 32768, lượt đọc lại được L1 hay L2 cứu? Nếu `dram__bytes_read.sum` của `sm_v0` gần 67 MB mà nó vẫn chậm hơn `sm_v3` ở Bước 4, phần chênh còn lại đến từ đâu (gợi ý: số lệnh đọc L1, số lần `__expf`, số `__syncthreads()`)?

#### Lab 5 · Kết quả kỳ vọng

Cột DAT, vân tay và dòng "không chạy" là chắc chắn, nhờ Bước 1–2. Mọi số GB/s dưới đây là **ước lượng**, chưa đo trên Ryzen 5 4600G + RTX 5060; chỉ thứ tự là điều đáng tin hơn con số.

| N | Ước lượng thứ tự (nhanh trước) | Ước lượng GB/s của bản nhanh nhất | Lý do chính |
| --- | --- | --- | --- |
| 128 | `sm_v2` > `torch.softmax` > `sm_v0`, `sm_v1`, `sm_v3` (ba bản sau gần nhau) | 300–400 | ba bản block/hàng cùng lưới 131072 block × 256 luồng (728 đợt) cho mỗi hàng chỉ 128 số, cộng 2–4 lần `__syncthreads()` mỗi hàng; `sm_v2` gói 8 hàng vào một block, không đồng bộ |
| 1000, 1024 | `sm_v2` ≈ `sm_v3` > `sm_v1` ≥ `sm_v0` | 320–400 | cả hai bản thanh ghi đọc 1 lần; warp/hàng không cần `__syncthreads()` |
| 4096 | `sm_v3` > `sm_v1` ≥ `sm_v0` | 330–400 | `sm_v0` chậm hơn nhưng không tới 2 lần, nếu lượt đọc lại trúng cache như Bài giảng 1 dự đoán |
| 32768 | `sm_v1` ≈ `sm_v3` > `sm_v0` | 250–370 | `sm_v3<1024, 32>` chỉ 1 block mỗi SM, có thể spill, đợt cuối gần rỗng |

Kernel tốt nhất của mỗi cỡ đạt khoảng 70–90% của 448 GB/s, cùng mức với `v3` của Lab 3 (ước lượng). `torch.softmax` ước lượng nằm trong khoảng ±15% của kernel tốt nhất ở mọi cỡ.

#### Lab 5 · Nếu bị kẹt

| Triệu chứng | Nguyên nhân thường gặp | Cách sửa |
| --- | --- | --- |
| `nvcc fatal: Unsupported gpu architecture 'compute_120'` | CUDA Toolkit dưới 12.8 | cài CUDA 12.8 trở lên, như Bước 0 Lab 3 |
| Chỉ `sm_v1` in `SAI`, sai số `nan` | đã sửa `rescale` hoặc `block_md`, bỏ mất dòng kiểm `m == -INFINITY` | chép lại hai hàm từ `softmax_demo.cu`; xem phần (2) của `plan.py` |
| `sm_v2` hoặc `sm_v3` `SAI` chỉ ở N = 1000 | quên điều kiện `c < C` ở lệnh nạp hoặc lệnh ghi | mỗi vòng `k` phải có cả hai điều kiện |
| Mọi kernel `SAI` với sai số `nan`, vân tay là `nan` | kernel không chạy (lỗi cấu hình), `y` còn nguyên `0xFF` | xem lỗi `CUDA_CHECK_LAUNCH`; đừng đổi NT quá 1024 |
| Vân tay lệch ngay chữ số thứ 2–3 so với `./softmax_ref` | sửa bộ sinh số, công thức M, hoặc biên dịch với `--use_fast_math` | dùng đúng file và đúng lệnh Bước 0 |
| Dòng nào đó vượt 448 GB/s | đo sai: kernel không chạy hoặc thời gian không đồng bộ | kiểm cột DAT trước; giữ `cudaEventSynchronize` |
| `ncu` báo metric không tồn tại | tên metric khác trên bản `ncu` của bạn | chạy lệnh 0) ở Bước 5, sửa biến `M` |
| `ncu` báo `ERR_NVGPUCTRPERM` | chưa cho phép đọc bộ đếm hiệu năng | mục 7 Bài giảng 1 tuần 12 |
| `torch_ref.py` dừng ở `assert` | PyTorch bản CPU, hoặc chạy trên Windows/Mac | cài wheel cu128 trở lên trên Linux hoặc WSL2 (mục 7 Bài giảng 2), hoặc bỏ cột `torch` |

#### Lab 5 · Tiêu chí đạt

- [ ] `./softmax_ref` chạy đủ 5 cỡ, sai số dưới 10⁻⁷.
- [ ] `plan.py` chạy, và bạn giải thích được bằng một câu vì sao N = 4096 cũng ra NaN khi bỏ dòng kiểm.
- [ ] `./softmax`: mọi dòng `DAT`, vân tay khớp `./softmax_ref` tới 5 chữ số.
- [ ] Bảng Bước 4 đủ, mỗi N chỉ ra kernel nhanh nhất và % của 448 GB/s.
- [ ] Bạn nêu được ranh giới warp/hàng và block/hàng trên máy mình, dẫn bằng hai con số.
- [ ] Bảng `ncu` có ít nhất `dram__bytes_read.sum` của ba kernel ở N = 4096, kèm kết luận dự đoán của Bài giảng 1 đúng hay sai.

### Lab 6 — Softmax Triton: gói nhiều hàng, online, autotune

Lab 6 viết lại đúng ba ý của Lab 5 bằng Triton rồi đo trên cùng năm cỡ N, để đặt cạnh bảng Bước 4 Lab 5. Ba kernel nằm trong một file:

- `sm_rows`: fused, mỗi program xử lý `ROWS` hàng bằng một khối hai chiều `[ROWS, BLOCK_N]`. `ROWS = 1` chính là kernel của Bài giảng 2 mục 4. `ROWS > 1` là bản Triton của ý "gói 8 hàng ngắn vào một block" của `sm_v2`: hàng 128 số không còn chiếm trọn một program nhỏ xíu.
- `sm_online`: hai lượt theo từng khúc `BLOCK` số, giống `sm_v1`. Mỗi ô của khối giữ một cặp (m, d) riêng; cuối lượt 1, `BLOCK` cặp được gộp bằng phép ⊕ của Bài giảng 1 mục 3. Dùng cho hàng dài, khi cả hàng không nên nằm trong thanh ghi.
- `sm_rows_at`: cùng thân `sm_rows`, bọc `triton.autotune` với 5 cấu hình `num_warps` = 1, 2, 4, 8, 16 và `key=["n_cols"]`.

#### Lab 6 · Bước 0 — Môi trường

Như mục 7 Bài giảng 2: Linux hoặc WSL2 (Triton không chạy trên Windows), PyTorch ≥ 2.7 bản CUDA ≥ 12.8, Triton ≥ 3.3 đi kèm. Không `pip install -U triton` riêng.

```bash
mkdir -p lab6 && cd lab6
python -c "import torch, triton; print(torch.__version__, torch.version.cuda, triton.__version__, torch.cuda.get_device_capability())"
# phai in capability (12, 0) va triton >= 3.3
```

Mac M3: đọc mục "Lab 6 trên Mac" ở cuối lab trước khi làm tiếp.

#### Lab 6 · Bước 1 — Chạy tay hai kernel bằng numpy: `tri_mirror_np.py`

Trước khi đưa cho Triton, chép từng dòng của `sm_rows` và `sm_online` sang numpy, theo cách của `mini_triton_sim_demo.py` (Bài giảng 2 mục 1): mỗi program là một lần gọi hàm, `tl.arange` thành `np.arange`, `tl.load` có mask thành `np.where`. Bước này chạy trên mọi máy, kể cả Mac. Nó còn chạy `sm_online` hai lần, có và không có `tl.where`, để thấy khi nào dòng đó cứu kernel khỏi NaN.

```python
# tri_mirror_np.py - Lab 6: chep tung dong sm_rows va sm_online cua softmax_tri.py sang numpy.
# Moi "program" la mot lan goi ham; tl.arange -> np.arange, tl.load co mask -> np.where.
# Chay tren moi may co numpy (ca Mac):  python3 tri_mirror_np.py
import numpy as np

NEG = np.float32(-np.inf)


def load(buf, offs, mask, other):
    """tl.load(ptr + offs, mask, other): o bi mask khong doc bo nho, nhan gia tri other."""
    safe = np.where(mask, offs, 0)                            # khong doc ra ngoai mang
    return np.where(mask, buf[safe], np.float32(other)).astype(np.float32)


def store(buf, offs, val, mask):
    buf[offs[mask]] = val[mask]


def sm_rows(pid, out, inp, n_rows, n_cols, in_stride, out_stride, ROWS, BLOCK_N):
    r = pid * ROWS + np.arange(ROWS)
    c = np.arange(BLOCK_N)
    mask = (r[:, None] < n_rows) & (c[None, :] < n_cols)
    x = load(inp, r[:, None] * in_stride + c[None, :], mask, NEG)
    m = x.max(axis=1)
    with np.errstate(invalid="ignore"):                       # hang thua: -inf - -inf = nan, bi mask khi ghi
        e = np.exp(x - m[:, None])
    d = e.sum(axis=1, dtype=np.float32)
    store(out, r[:, None] * out_stride + c[None, :], e / d[:, None], mask)


def sm_online(pid, out, inp, n_cols, in_stride, out_stride, BLOCK, an_toan=True):
    a, o = pid * in_stride, pid * out_stride
    m_v = np.full(BLOCK, NEG, np.float32)
    d_v = np.zeros(BLOCK, np.float32)
    with np.errstate(invalid="ignore"):
        for start in range(0, n_cols, BLOCK):
            c = start + np.arange(BLOCK)
            x = load(inp, a + c, c < n_cols, NEG)
            mn = np.maximum(m_v, x)
            moi = d_v * np.exp(m_v - mn) + np.exp(x - mn)
            d_v = np.where(mn == NEG, np.float32(0), moi) if an_toan else moi
            m_v = mn
        m = m_v.max()
        t = d_v * np.exp(m_v - m)
        d = np.where(m_v == NEG, np.float32(0), t).sum(dtype=np.float32) if an_toan else t.sum(dtype=np.float32)
    for start in range(0, n_cols, BLOCK):
        c = start + np.arange(BLOCK)
        x = load(inp, a + c, c < n_cols, NEG)
        store(out, o + c, np.exp(x - m) / d, c < n_cols)


def ref(x2d):
    z = x2d.astype(np.float64)
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


rng = np.random.default_rng(0)
print("(1) sm_rows: grid = cdiv(R, ROWS) program, moi program ROWS hang")
for R, C in ((3, 5), (7, 781), (1000, 128), (33, 1000)):
    x = (rng.standard_normal((R, C)) * 30).astype(np.float32)
    BLOCK_N = 1 << (C - 1).bit_length()
    ROWS = max(1, min(64, 4096 // BLOCK_N))
    y = np.full(R * C, np.nan, np.float32)
    grid = -(-R // ROWS)
    for pid in range(grid):
        sm_rows(pid, y, x.ravel(), R, C, C, C, ROWS, BLOCK_N)
    print(f"  {R:4d} x {C:4d}: BLOCK_N = {BLOCK_N:4d}, ROWS = {ROWS:2d}, grid = {grid:3d}, "
          f"sai so {np.abs(y.reshape(R, C) - ref(x)).max():.1e}")

print("(2) sm_online: grid = R program, moi program di qua hang theo khuc BLOCK, 2 luot")
for R, C, BLOCK in ((4, 32768, 1024), (5, 1000, 256), (3, 100, 256)):
    x = (rng.standard_normal((R, C)) * 30).astype(np.float32)
    for an_toan in (True, False):
        y = np.full(R * C, np.nan, np.float32)
        for pid in range(R):
            sm_online(pid, y, x.ravel(), C, C, C, BLOCK, an_toan)
        print(f"  {R} x {C:5d}, BLOCK = {BLOCK:4d}, so khuc = {-(-C // BLOCK):2d}, "
              f"{'co tl.where' if an_toan else 'KHONG tl.where'}: sai so {np.abs(y.reshape(R, C) - ref(x)).max():.1e}")

print("(3) view: 6 x 100 cat tu ma tran 6 x 300, stride hang = 300")
big = rng.standard_normal((6, 300)).astype(np.float32)
y = np.full(6 * 100, np.nan, np.float32)
for pid in range(6):                                          # con tro dau = big + 100 phan tu
    sm_online(pid, y, big.ravel()[100:], 100, 300, 100, 64)
print(f"  sai so {np.abs(y.reshape(6, 100) - ref(big[:, 100:200])).max():.1e}")
```

Kết quả thật (`python3 tri_mirror_np.py`, numpy 2.5.3, máy ảo dùng khi viết bài):

```bash
(1) sm_rows: grid = cdiv(R, ROWS) program, moi program ROWS hang
     3 x    5: BLOCK_N =    8, ROWS = 64, grid =   1, sai so 5.5e-08
     7 x  781: BLOCK_N = 1024, ROWS =  4, grid =   2, sai so 8.1e-08
  1000 x  128: BLOCK_N =  128, ROWS = 32, grid =  32, sai so 2.0e-07
    33 x 1000: BLOCK_N = 1024, ROWS =  4, grid =   9, sai so 1.0e-07
(2) sm_online: grid = R program, moi program di qua hang theo khuc BLOCK, 2 luot
  4 x 32768, BLOCK = 1024, so khuc = 32, co tl.where: sai so 7.1e-08
  4 x 32768, BLOCK = 1024, so khuc = 32, KHONG tl.where: sai so 7.1e-08
  5 x  1000, BLOCK =  256, so khuc =  4, co tl.where: sai so 1.1e-07
  5 x  1000, BLOCK =  256, so khuc =  4, KHONG tl.where: sai so 1.1e-07
  3 x   100, BLOCK =  256, so khuc =  1, co tl.where: sai so 4.0e-08
  3 x   100, BLOCK =  256, so khuc =  1, KHONG tl.where: sai so nan
(3) view: 6 x 100 cat tu ma tran 6 x 300, stride hang = 300
  sai so 7.3e-09
```

Đọc kết quả. Phần (1): `ROWS` tự chọn sao cho mỗi program chứa khoảng 4096 số, nên 1000 hàng 128 số chỉ cần 32 program thay vì 1000. Hàng thừa của program cuối (ca 3 × 5 với `ROWS = 64` có 61 hàng thừa) cho NaN trong thanh ghi nhưng bị mask khi ghi, nên không làm hỏng kết quả. Phần (2): `tl.where` không đổi gì khi N ≥ `BLOCK`, vì ô nào cũng gặp ít nhất một số thật ở khúc đầu. Khi N < `BLOCK` (100 < 256), 156 ô không bao giờ nhận số nào, giữ (−∞, 0) tới cuối, và bước gộp tính −∞ − (−∞). Đây là cùng cái bẫy với `rescale` ở Bước 2 Lab 5, chỉ khác chỗ nó nằm trong một khối Triton thay vì 32 lane.

#### Lab 6 · Bước 2 — Bản Triton: `softmax_tri.py`

```python
# softmax_tri.py - Lab 6: softmax Triton cho 5 co N, so voi torch.softmax, autotune num_warps
#   sm_rows   : fused, moi program ROWS hang (ROWS = 1 la ban cua Bai giang 2 muc 4)
#   sm_online : 2 luot theo tung khuc BLOCK, cho hang dai (giong sm_v1 cua Lab 5)
#   sm_rows_at: sm_rows boc trong triton.autotune, thu num_warps = 1, 2, 4, 8, 16
# PC (RTX 5060, Linux/WSL2):  python softmax_tri.py
# Chi kiem dung tren CPU:     TRITON_INTERPRET=1 python softmax_tri.py
import os
import torch
import triton
import triton.language as tl

INTERPRET = os.environ.get("TRITON_INTERPRET") == "1"
DEVICE = "cpu" if INTERPRET else "cuda"


@triton.jit
def sm_rows(out_ptr, in_ptr, n_rows, n_cols, in_stride, out_stride,
            ROWS: tl.constexpr, BLOCK_N: tl.constexpr):
    pid = tl.program_id(0)
    r = pid * ROWS + tl.arange(0, ROWS)                       # [ROWS]   cac hang cua program nay
    c = tl.arange(0, BLOCK_N)                                 # [BLOCK_N] cac cot
    mask = (r[:, None] < n_rows) & (c[None, :] < n_cols)      # [ROWS, BLOCK_N]
    x = tl.load(in_ptr + r[:, None] * in_stride + c[None, :], mask=mask, other=-float("inf"))
    m = tl.max(x, axis=1)                                     # [ROWS]: max moi hang
    e = tl.exp(x - m[:, None])                                # o thua: exp(-inf) = 0
    d = tl.sum(e, axis=1)                                     # [ROWS]
    tl.store(out_ptr + r[:, None] * out_stride + c[None, :], e / d[:, None], mask=mask)


@triton.jit
def sm_online(out_ptr, in_ptr, n_cols, in_stride, out_stride, BLOCK: tl.constexpr):
    row = tl.program_id(0)
    a = in_ptr + row * in_stride
    o = out_ptr + row * out_stride
    NEG = -float("inf")
    m_v = tl.full([BLOCK], NEG, tl.float32)                   # moi "o" giu mot cap (m, d) rieng
    d_v = tl.zeros([BLOCK], dtype=tl.float32)
    for start in range(0, n_cols, BLOCK):                     # luot 1: (m, d) online
        c = start + tl.arange(0, BLOCK)
        x = tl.load(a + c, mask=c < n_cols, other=NEG)
        mn = tl.maximum(m_v, x)
        d_v = tl.where(mn == NEG, 0.0, d_v * tl.exp(m_v - mn) + tl.exp(x - mn))
        m_v = mn
    m = tl.max(m_v, axis=0)                                   # gop BLOCK cap bang phep (+) cua BG1
    d = tl.sum(tl.where(m_v == NEG, 0.0, d_v * tl.exp(m_v - m)), axis=0)
    for start in range(0, n_cols, BLOCK):                     # luot 2: doc lai, ghi
        c = start + tl.arange(0, BLOCK)
        x = tl.load(a + c, mask=c < n_cols, other=NEG)
        tl.store(o + c, tl.exp(x - m) / d, mask=c < n_cols)


# cung than ham sm_rows, boc autotune: lan dau gap mot n_cols moi thi do ca 5 cau hinh
sm_rows_at = triton.autotune(
    configs=[triton.Config({}, num_warps=w) for w in (1, 2, 4, 8, 16)],
    key=["n_cols"],
)(sm_rows)


def rows_for(BLOCK_N):
    return max(1, min(64, 4096 // BLOCK_N))                   # mot program ~4096 so, toi da 64 hang


def softmax_rows(x, rows=None, num_warps=None, auto=False):
    R, C = x.shape
    BLOCK_N = triton.next_power_of_2(C)
    ROWS = rows_for(BLOCK_N) if rows is None else rows
    y = torch.empty_like(x)
    grid = (triton.cdiv(R, ROWS),)
    if auto:
        sm_rows_at[grid](y, x, R, C, x.stride(0), y.stride(0), ROWS=ROWS, BLOCK_N=BLOCK_N)
    else:
        if num_warps is None:
            num_warps = 8 if ROWS * BLOCK_N >= 2048 else 4    # quy tac cua tutorial
        sm_rows[grid](y, x, R, C, x.stride(0), y.stride(0), ROWS=ROWS, BLOCK_N=BLOCK_N,
                      num_warps=num_warps)
    return y


def softmax_online(x, BLOCK=1024, num_warps=8):
    R, C = x.shape
    y = torch.empty_like(x)
    sm_online[(R,)](y, x, C, x.stride(0), y.stride(0), BLOCK=BLOCK, num_warps=num_warps)
    return y


def err(y, x):
    return (y - torch.softmax(x.double(), dim=1)).abs().max().item()


if __name__ == "__main__":
    torch.manual_seed(0)
    print(f"torch {torch.__version__}, triton {triton.__version__}, thiet bi {DEVICE}")
    # 1) kiem dung: cot le, hang le, so lon, view co stride khac so cot
    tests = [(3, 5), (7, 781), (1000, 128), (33, 1000), (4, 32768)]
    for R, C in tests:
        x = torch.randn(R, C, device=DEVICE) * 30
        line = f"{R:5d} x {C:5d}: rows {err(softmax_rows(x), x):.1e}  rows(ROWS=1) {err(softmax_rows(x, rows=1), x):.1e}"
        line += f"  online {err(softmax_online(x, BLOCK=256), x):.1e}"
        if not INTERPRET:
            line += f"  autotune {err(softmax_rows(x, auto=True), x):.1e}"
        print(line)
    v = torch.randn(6, 300, device=DEVICE)[:, 100:200]        # 100 cot, stride(0) = 300
    print(f"view 6 x 100, stride {tuple(v.stride())}: rows {err(softmax_rows(v), v):.1e}  "
          f"online {err(softmax_online(v, BLOCK=64), v):.1e}")
    if INTERPRET:
        raise SystemExit("interpreter: bo qua phan do")

    # 2) do: cung 5 co voi Lab 5, ~2^24 phan tu, tinh theo 8 B/phan tu
    def bw(ms, n):
        return 8 * n / (ms * 1e-3) / 1e9

    for N in (128, 1000, 1024, 4096, 32768):
        M = (1 << 24) // N
        x = torch.rand(M, N, device=DEVICE) * 20 - 10
        n = M * N
        BLOCK_N = triton.next_power_of_2(N)
        print(f"== M = {M} x N = {N}: BLOCK_N = {BLOCK_N}, ROWS = {rows_for(BLOCK_N)}, "
              f"tran 448 GB/s -> >= {8 * n / 448e9 * 1e3:.3f} ms")
        cases = [("torch.softmax", lambda: torch.softmax(x, dim=1)),
                 ("sm_rows ROWS=1", lambda: softmax_rows(x, rows=1)),
                 ("sm_rows ROWS tu chon", lambda: softmax_rows(x)),
                 ("sm_rows autotune", lambda: softmax_rows(x, auto=True))]
        if N >= 4096:
            cases.append(("sm_online BLOCK=1024", lambda: softmax_online(x)))
        for name, f in cases:
            e = err(f(), x)                                  # lan goi dau: bien dich (+ autotune)
            ms = triton.testing.do_bench(f, return_mode="median")
            print(f"  {name:22s} {ms:7.3f} ms {bw(ms, n):6.1f} GB/s {bw(ms, n) / 448:6.1%}  sai so {e:.1e}")
        best = sm_rows_at.best_config
        timings = getattr(sm_rows_at, "configs_timings", {})   # {Config: [trung vi, p20, p80]}
        times = {cfg.num_warps: t[0] for cfg, t in timings.items()}
        print(f"  autotune chon num_warps = {best.num_warps}; trung vi ms theo num_warps: "
              + ", ".join(f"{w}: {t:.3f}" for w, t in sorted(times.items())))
```

Trạng thái kiểm code: **chưa chạy** (máy ảo dùng khi viết bài không có GPU, không có PyTorch); qua `python3 -m py_compile`. API đã đối chiếu với mã nguồn Triton (commit `f8cddb9`): `triton.autotune(configs, key, ...)` và `triton.Config(kwargs, num_warps=4, num_stages=3, ...)` trong `python/triton/runtime/autotuner.py`; `Autotuner.run` gán `self.best_config` và, khi có hơn một cấu hình, `self.configs_timings` là dict từ `Config` tới `[trung vị, p20, p80]` (do `_bench` gọi `do_bench` với `quantiles=(0.5, 0.2, 0.8)`); khóa autotune gồm giá trị các tham số trong `key` cộng kiểu `dtype` của tensor. `triton.testing.do_bench(fn, warmup=25, rep=100, grad_to_none=None, quantiles=None, return_mode="mean")` nhận `return_mode="median"`. Hai để phòng: nếu bản Triton của bạn không có `configs_timings`, dòng cuối chỉ in `num_warps` được chọn (đã bọc `getattr`); nếu chưa có `return_mode`, xóa đối số đó.

Chạy `python softmax_tri.py`. Phần 1 phải in mọi sai số cỡ 10⁻⁷ trở xuống: kernel chạy float32, `err` so với `torch.softmax` bản float64. Ba điều cần nhìn trong code:

- `rows_for` chọn `ROWS` = 32 cho N = 128, 4 cho N = 1000 và 1024, 1 cho N ≥ 4096; số này phải là lũy thừa 2 vì nằm trong `tl.arange`.
- `r[:, None] * in_stride` tính bằng int32. Với 2²⁴ phần tử thì an toàn, nhưng tensor từ 2³¹ phần tử trở lên sẽ tràn số; khi đó viết `r.to(tl.int64)`.
- `do_bench` xóa L2 trước mỗi lần chạy và đo từng lần riêng (đọc trong `python/triton/testing.py`: `clear_cache(cache)` rồi cặp `Event` quanh `fn()`), còn Lab 5 chạy 20 lần liền không xóa cache. Với 64 MiB đầu vào, lớn gấp đôi L2 32 MB, chênh lệch do cách đo dự đoán nhỏ (chưa đo); nếu bảng Bước 3 cho `torch.softmax` hai số khác nhau hơn 10%, cách đo là nghi phạm đầu tiên.

#### Lab 6 · Bước 3 — Đo bằng `do_bench`, đặt cạnh Lab 5

Phần 2 của `softmax_tri.py` in mỗi cỡ bốn hoặc năm dòng, mỗi dòng một trung vị thời gian của `do_bench` và GB/s theo 8 B mỗi phần tử. Lần gọi đầu của mỗi dòng (trong `err(f(), x)`) biên dịch kernel và, với dòng autotune, chạy cả 5 cấu hình, nên không nằm trong số đo. Cột cuối chép số GB/s tốt nhất của cùng dòng N trong bảng Bước 4 Lab 5.

| N | `torch.softmax` | `sm_rows` ROWS=1 | `sm_rows` ROWS tự chọn | `sm_rows` autotune | `sm_online` | `num_warps` autotune chọn | Tốt nhất Lab 5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 128 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | không đo | \_\_\_ | \_\_\_ |
| 1000 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | không đo | \_\_\_ | \_\_\_ |
| 1024 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | không đo | \_\_\_ | \_\_\_ |
| 4096 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 32768 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Trả lời bằng số trong bảng:

1. Ở N = 128, `ROWS` tự chọn (32) nhanh hơn `ROWS = 1` bao nhiêu lần? So với tỉ lệ `sm_v2` / `sm_v3` của Lab 5 ở cùng N: đó có phải cùng một bài học không?
2. Ở N = 4096, bản Triton tốt nhất cách `sm_v3` bao nhiêu phần trăm? Nếu dưới 10%, bạn đã đổi 80 dòng CUDA lấy 10 dòng Triton mà gần như không mất gì.
3. Ở N = 32768, `sm_rows` ROWS=1 (cả hàng trong một khối 32768 số) hay `sm_online` (khúc 1024 số, đọc hàng hai lần) nhanh hơn? Kết quả có giống cặp `sm_v3` / `sm_v1` của Lab 5 không?
4. Cột `torch.softmax` của bảng này và của Lab 5 (đo bằng 20 lần liền, không xóa L2) lệch nhau bao nhiêu phần trăm?

#### Lab 6 · Bước 4 — Autotune `num_warps`

Dòng cuối mỗi cỡ in `num_warps` được chọn và trung vị thời gian của cả 5 cấu hình. Chép vào bảng dưới (ms), rồi tính số phần tử mỗi luồng: `ROWS × BLOCK_N / (32 × num_warps)`.

| N (`ROWS` × `BLOCK_N`) | 1 warp | 2 | 4 | 8 | 16 | Chọn | Số phần tử/luồng của cấu hình được chọn |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 128 (32 × 128) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 1000 (4 × 1024) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 1024 (4 × 1024) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 4096 (1 × 4096) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 32768 (1 × 32768) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Trả lời:

1. Với N = 32768, `num_warps = 1` bắt mỗi luồng giữ 1024 số, gấp 4 lần giới hạn 255 thanh ghi. Thời gian của cấu hình đó so với cấu hình được chọn ra sao? Đây là spill, cùng hiện tượng bạn tìm bằng `-Xptxas -v` ở Lab 5.
2. N = 1000 và N = 1024 có cùng `BLOCK_N` nhưng là hai khóa autotune khác nhau (`key=["n_cols"]`). Hai cấu hình được chọn có trùng không? Nếu khác mà thời gian chỉ lệch vài phần trăm, đó là nhiễu đo, không phải quy luật.
3. Quy tắc tay của tutorial (`num_warps` = 8 khi khối ≥ 2048 số, ngược lại 4) thua autotune ở cỡ nào, và thua bao nhiêu phần trăm?
4. Autotune đáng tiền khi nào? Đếm thời gian lần gọi đầu: đặt `TRITON_PRINT_AUTOTUNING=1` trước lệnh chạy, Triton in dòng `finished after ...s` cho mỗi khóa mới (biến này đọc trong `python/triton/knobs.py`). So số giây đó với số mili giây tiết kiệm được mỗi lần gọi.

#### Lab 6 trên Mac

M3 không chạy được Triton trên GPU (mục 7 Bài giảng 2). Ba phương án của Bài giảng 2, áp vào lab này:

1. **Docker Linux arm64 + interpreter**, để kiểm đúng chính `softmax_tri.py`. Trong container của Bài giảng 2 (`python:3.12`, `pip install torch triton numpy`), chạy `TRITON_INTERPRET=1 python softmax_tri.py`. File tự dùng `DEVICE = "cpu"`, bỏ autotune (bước đo cấu hình của nó cần GPU) và dừng sau phần 1. Ca `(4, 32768)` chạy khối 32768 số bằng numpy nên chậm hơn các ca khác vài giây. **Chưa kiểm trên Mac**; các cột `num_warps` và GB/s không có nghĩa trong interpreter.
2. **`tri_mirror_np.py`** ở Bước 1 chạy thẳng trên macOS với numpy. Nó đã chạy thật khi viết bài và cho đúng output in ở Bước 1.
3. **MLX** để có số đo thật trên GPU của M3. Không phải Triton, nhưng câu hỏi "softmax đạt bao nhiêu phần trăm băng thông" vẫn y nguyên, chỉ đổi trần 448 GB/s thành 100 GB/s của bộ nhớ hợp nhất M3 bản thường. API `mx.softmax(a, axis, *, precise=False)` và `mx.random.uniform(low, high, shape, dtype)` đã đối chiếu với `python/src/ops.cpp` và `python/src/random.cpp` của ml-explore/mlx (commit `c69303b`). File qua `py_compile`; **chưa chạy**.

```python
# mlx_softmax.py - Lab 6 tren Mac M3: do mx.softmax tren GPU cua M3, cung 5 co N voi Lab 5, Lab 6
# pip install mlx numpy ;  python3 mlx_softmax.py
import time
import mlx.core as mx
import numpy as np

BW = 100e9                                           # bang thong bo nho hop nhat cua M3 (ban thuong)
for N in (128, 1000, 1024, 4096, 32768):
    M = (1 << 24) // N
    x = mx.random.uniform(-10, 10, (M, N))            # float32, nam tren GPU mac dinh
    mx.eval(x)
    y = mx.softmax(x, axis=1)
    mx.eval(y)                                        # khoi dong: MLX tinh luoi, phai eval moi chay
    t0 = time.perf_counter()
    for _ in range(20):
        y = mx.softmax(x, axis=1)
        mx.eval(y)
    ms = (time.perf_counter() - t0) / 20 * 1e3
    gbs = 8 * M * N / (ms * 1e-3) / 1e9
    a = np.array(x[:4]).astype(np.float64)            # kiem 4 hang dau voi numpy float64
    ref = np.exp(a - a.max(axis=1, keepdims=True))
    ref /= ref.sum(axis=1, keepdims=True)
    print(f"N = {N:5d}: mx.softmax {ms:7.3f} ms {gbs:6.1f} GB/s {gbs / (BW / 1e9):6.1%} cua 100 GB/s  "
          f"sai so {np.abs(np.array(y[:4]) - ref).max():.1e}")
```

MLX tính lười: `mx.softmax` chỉ dựng đồ thị, `mx.eval` mới chạy kernel và chờ xong, nên đồng hồ CPU quanh `mx.eval` đo được thời gian thật (cộng chi phí gọi từ python, đáng kể khi kernel chỉ vài trăm micro giây). Trần thời gian trên M3 là 128 MiB / 100 GB/s ≈ 1,34 ms. Ước lượng (chưa đo): 60–90% của 100 GB/s ở N = 1024 và 4096.

#### Lab 6 · Kết quả kỳ vọng

Phần 1 của `softmax_tri.py` chắc chắn in sai số cỡ 10⁻⁷ trở xuống, vì cùng thuật toán đã chạy đúng trong `tri_mirror_np.py`. Mọi số GB/s dưới đây là **ước lượng**, chưa đo trên RTX 5060.

| N | Ước lượng | Lý do |
| --- | --- | --- |
| 128 | `ROWS` tự chọn nhanh hơn `ROWS = 1` rõ rệt, cỡ 1,5–3 lần; gần `sm_v2` | `ROWS = 1` chạy 131072 program, mỗi program 128 số với 4 warp: phần lớn luồng giữ 1 số và phần lớn thời gian là khởi động program |
| 1000, 1024 | ba dòng `sm_rows` cách nhau dưới 15%; cả ba trong khoảng ±15% của bản tốt nhất Lab 5 | khối 1024 đến 4096 số vừa thanh ghi với 4–8 warp |
| 4096 | `sm_rows` cỡ `sm_v3`, 330–400 GB/s; `sm_online` kém hơn 5–15% | đây là cỡ tutorial của Triton nhắm tới; `sm_online` đọc hàng hai lần |
| 32768 | `sm_online` hoặc autotune với 16 warp thắng; `ROWS = 1` với 8 warp kém nhất | 32768 / 256 = 128 số mỗi luồng, gần giới hạn thanh ghi, dễ spill |

Cấu hình autotune chọn (ước lượng): 4 hoặc 8 warp cho N ≤ 4096, 16 warp cho N = 32768. Bản Triton tốt nhất của mỗi cỡ ước lượng nằm trong khoảng ±15% của bản CUDA tốt nhất Lab 5.

#### Lab 6 · Nếu bị kẹt

| Triệu chứng | Nguyên nhân thường gặp | Cách sửa |
| --- | --- | --- |
| `ptxas fatal : Value 'sm_120' is not defined` | Triton dưới 3.3 (PyTorch dưới 2.7) | cài wheel PyTorch cu128 trở lên, để nó kéo Triton đi kèm (mục 7 Bài giảng 2) |
| `ModuleNotFoundError: triton` trên Windows | Triton không có bản Windows | dùng WSL2 hoặc Linux |
| Lỗi có chữ `arange` và `power of 2` | đổi `rows_for` hoặc truyền `rows` không phải lũy thừa 2 | chỉ dùng 1, 2, 4, …, 64 |
| `sm_online` ra `nan` khi N nhỏ | đã bỏ `tl.where` mà N < `BLOCK` | giữ cả hai `tl.where`; xem phần (2) của `tri_mirror_np.py` |
| Sai số đúng ở ma trận liền nhưng sai ở view | quên truyền `x.stride(0)`, dùng `n_cols` thay stride | xem lại dòng `view` của phần 1 |
| `AttributeError: 'Autotuner' object has no attribute 'configs_timings'` ở dòng khác | bản Triton cũ hơn source đã đối chiếu | dùng `TRITON_PRINT_AUTOTUNING=1` thay cho dòng in cuối |
| Lần chạy đầu rất lâu | biên dịch mỗi cấu hình và autotune 5 cấu hình × mỗi `n_cols` mới | bình thường; lần sau dùng cache biên dịch trong `~/.triton` |
| GB/s vượt 448 | đo sai, thường do kernel chưa chạy hoặc sai số không được xem | kiểm cột sai số cùng dòng trước |

#### Lab 6 · Tiêu chí đạt

- [ ] `tri_mirror_np.py` chạy, và bạn nói được vì sao chỉ ca N = 100 < `BLOCK` ra NaN khi bỏ `tl.where`.
- [ ] Phần 1 của `softmax_tri.py` (trên GPU, hoặc interpreter trên Mac) in mọi sai số dưới 10⁻⁶, kể cả dòng view.
- [ ] Bảng Bước 3 đủ, có cột "Tốt nhất Lab 5" để so.
- [ ] Bảng autotune đủ 5 cỡ, và bạn chỉ ra được cấu hình nào bị spill.
- [ ] Một câu kết luận có số: với mỗi dải N, bạn sẽ viết softmax bằng CUDA, Triton hay dùng `torch.softmax`.
- [ ] Mac: chạy ít nhất phương án 2, và phương án 1 hoặc 3.

## Bài tập có lời giải

Mười hai bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–9 Vừa, Bài 10–12 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mỗi lời giải kết thúc bằng một câu **Khác CPU ở đâu**. Người chỉ có Mac làm được mọi bài trừ phần chạy `.cu` và Triton; Bài 12 viết riêng cho Mac.

Trạng thái code: mọi file python thuần (`b1_byte.py`, `b2_online.py`, `b4_b11.py`, `b6_sim.py`, `b7_mirror.py`, `b12_np.py`) đã chạy thật trên máy ảo dùng khi viết bài (python 3.13, numpy 2.5.3); output in dưới mỗi bài là output thật. Các file chỉ làm số học hoặc mô phỏng sẽ in đúng các số này trên máy bạn; riêng các dòng ms của `b12_np.py` là **số máy ảo**. `b6_warp.cu` **chưa biên dịch bằng nvcc**: đã qua `clang++ -x cuda -std=c++17 --cuda-host-only` và `--cuda-device-only --cuda-gpu-arch=sm_90 -fsyntax-only -Wall -Wextra` (clang 18, header giả khai báo `__shfl_down_sync`, `__shfl_xor_sync`, `__expf`, `fmaxf`), không lỗi, không cảnh báo, cả bản lỗi lẫn bản sửa. Đó là điểm cần nhớ: cả ba lỗi của Bài 6 đều qua được trình biên dịch. `b7_triton_loi.py` và `b12_mlx.py` **chưa chạy**, chỉ qua `python3 -m py_compile`.

Số chuẩn dùng trong mọi bài, lấy từ hai bài giảng và hai lab. RTX 5060 (`sm_120`): 30 SM, mỗi SM tối đa 48 warp; VRAM 448 GB/s; L2 32 MB; điểm gãy FP32 khoảng 43 FLOP/byte. Ma trận chuẩn của tuần: 2²⁴ số float32 = 64 MiB (4096 × 4096 hoặc M = ⌊2²⁴ / N⌋ hàng). Quy ước GB/s: luôn tính theo 8 B mỗi phần tử (đọc 1, ghi 1), dù kernel thật đọc nhiều hơn. Mọi thời gian GPU trong đề bài là **giả định** để tập đọc, không phải số đo.

### Bài 1 (Dễ) — Đếm byte và cận dưới thời gian

(a) Với ma trận 4096 × 4096, tính số byte DRAM và cận dưới thời gian của bốn cách cài đặt (numpy từng phép, ba lượt, online, fused) cho float32 và cho bf16 (đọc bf16, ghi bf16). (b) Logits lớp cuối của GPT tuần 10 khi train: B·T = 64 · 256 hàng, V = 8192 cột. Cận dưới một lần softmax fused là bao nhiêu, fp32 và bf16? Nếu chỉ cần log-sum-exp mỗi hàng (như cross-entropy), cận dưới là bao nhiêu? (c) Hai bạn báo số cho softmax 4096 × 4096 fp32. Lan: bản fused, 0,24 ms. Minh: bản ba lượt, 0,65 ms, báo "92% băng thông". Số nào sai, sai ở đâu?

**Gợi ý.** t ≥ (k_r + k_w) · R · C · b / 448 GB/s (Bài giảng 1 mục 2). Cross-entropy chỉ cần một số mỗi hàng, không cần ghi cả ma trận xác suất.

**Lời giải.**

(a) float32: 1,198; 0,599; 0,449; 0,300 ms như Bài giảng 1. bf16 giảm đúng một nửa mỗi dòng: bản fused bf16 xuống 0,150 ms. Chú ý bản ba lượt bf16 (8 B) bằng đúng bản fused fp32 (8 B): đổi kiểu số có tác dụng ngang với bớt một nửa số lượt.

(b) Ma trận logits fp32 là 512 MiB; fused đọc 1 ghi 1 nên cận dưới 2,397 ms, bf16 1,198 ms. Nếu chỉ tính log-sum-exp (đọc 1 lần, ghi 16.384 số), cận dưới giảm còn 1,199 ms: bớt hẳn lượt ghi 512 MiB. Đây là lý do các thư viện có kernel cross-entropy gộp, không tạo ma trận xác suất. Với từ vựng 151.936 của Qwen2.5 thì ma trận này còn lớn gấp 18,5 lần.

(c) Lan: 559,2 GB/s = 125% trần, **chắc chắn sai**: không kernel nào đọc và ghi 128 MiB nhanh hơn 0,300 ms. Thường là thiếu đồng bộ trước khi đọc đồng hồ, hoặc kernel không chạy (xem cột DAT). Minh: thời gian hợp lý, nhưng "92%" là tính theo 16 B danh nghĩa. Theo quy ước chung 8 B, bản của Minh đạt 206,5 GB/s = 46%. Hai cách tính chỉ trùng nhau khi mọi lượt đọc lại đều thật sự ra DRAM, điều mà Lab 5 Bước 5 kiểm bằng `ncu`. Báo số thì ghi rõ quy ước.

```python
# b1_byte.py - so byte DRAM va can duoi thoi gian cua softmax theo hang tren RTX 5060 (448 GB/s)
BW = 448e9

def t_min(R, C, b, kr, kw):
    byte = (kr + kw) * R * C * b
    return byte, byte / BW

print("(a) 4096 x 4096, float32 va bf16, bon cach cai dat")
for ten, kr, kw in (("numpy tung phep", 5, 3), ("3 luot", 3, 1), ("online", 2, 1), ("fused", 1, 1)):
    for b, kieu in ((4, "fp32"), (2, "bf16")):
        byte, t = t_min(4096, 4096, b, kr, kw)
        print(f"  {ten:16s} {kieu}: {(kr + kw) * b:2d} B/phan tu, {byte / 2**20:6.0f} MiB, t >= {t * 1e3:6.3f} ms")

print("(b) logits lop cuoi GPT tuan 10: B*T = 64*256 = 16384 hang, V = 8192")
R, V = 64 * 256, 8192
for b, kieu in ((4, "fp32"), (2, "bf16")):
    byte, t = t_min(R, V, b, 1, 1)
    print(f"  fused {kieu}: ma tran {R * V * b / 2**20:5.0f} MiB, t >= {t * 1e3:6.3f} ms")
# cross-entropy chi can log-sum-exp moi hang: doc 1 lan, ghi R so
byte = R * V * 4 + R * 4
print(f"  chi tinh logsumexp (doc 1 lan, ghi 1 so/hang) fp32: t >= {byte / BW * 1e3:6.3f} ms")

print("(c) kiem hai bao cao")
for ten, ms, Bper in (("Lan: 4096^2 fp32, fused, 0,24 ms", 0.24, 8), ("Minh: 4096^2 fp32, 3 luot, 0,65 ms", 0.65, 16)):
    n = 4096 * 4096
    gbs8 = n * 8 / (ms * 1e-3) / 1e9
    gbsk = n * Bper / (ms * 1e-3) / 1e9
    print(f"  {ten}: tinh theo 8 B = {gbs8:6.1f} GB/s ({gbs8 / 448:5.1%}); theo {Bper} B danh nghia = {gbsk:6.1f} GB/s ({gbsk / 448:5.1%})")
```

Kết quả (đã chạy):

```text
(a) 4096 x 4096, float32 va bf16, bon cach cai dat
  numpy tung phep  fp32: 32 B/phan tu,    512 MiB, t >=  1.198 ms
  numpy tung phep  bf16: 16 B/phan tu,    256 MiB, t >=  0.599 ms
  3 luot           fp32: 16 B/phan tu,    256 MiB, t >=  0.599 ms
  3 luot           bf16:  8 B/phan tu,    128 MiB, t >=  0.300 ms
  online           fp32: 12 B/phan tu,    192 MiB, t >=  0.449 ms
  online           bf16:  6 B/phan tu,     96 MiB, t >=  0.225 ms
  fused            fp32:  8 B/phan tu,    128 MiB, t >=  0.300 ms
  fused            bf16:  4 B/phan tu,     64 MiB, t >=  0.150 ms
(b) logits lop cuoi GPT tuan 10: B*T = 64*256 = 16384 hang, V = 8192
  fused fp32: ma tran   512 MiB, t >=  2.397 ms
  fused bf16: ma tran   256 MiB, t >=  1.198 ms
  chi tinh logsumexp (doc 1 lan, ghi 1 so/hang) fp32: t >=  1.199 ms
(c) kiem hai bao cao
  Lan: 4096^2 fp32, fused, 0,24 ms: tinh theo 8 B =  559.2 GB/s (124.8%); theo 8 B danh nghia =  559.2 GB/s (124.8%)
  Minh: 4096^2 fp32, 3 luot, 0,65 ms: tinh theo 8 B =  206.5 GB/s (46.1%); theo 16 B danh nghia =  413.0 GB/s (92.2%)
```

**Khác CPU ở đâu:** trên CPU, ma trận 64 MiB cũng lớn hơn cache, nhưng bạn hiếm khi tính trần vì `perf_counter()` luôn đo đúng thời gian đã xong. Trên GPU, phép chia byte cho 448 GB/s là bộ lọc đầu tiên cho mọi số đo: một dòng nhanh hơn trần là lỗi đo, không phải kernel giỏi.

### Bài 2 (Dễ) — Online softmax tính tay

Hàng x = (3, 1, 4, 1, 5). (a) Đọc lần lượt từng số, cập nhật cặp (m, d) bằng m' = max(m, x), d' = d · e^(m − m') + e^(x − m'), bắt đầu từ (−∞, 0). Ghi (m, d) sau mỗi bước, rồi ra softmax. (b) Hai luồng: luồng 0 lấy (3, 1, 4), luồng 1 lấy (1, 5). Mỗi luồng tự tính (m, d), rồi gộp bằng ⊕. Kiểm A ⊕ B = B ⊕ A và bằng kết quả (a).

**Gợi ý.** (m₁, d₁) ⊕ (m₂, d₂) = (m, d₁ · e^(m₁ − m) + d₂ · e^(m₂ − m)) với m = max(m₁, m₂) (Bài giảng 1 mục 3).

**Lời giải.**

(a) Bước 1: (3; 1). Bước 2: x = 1 < 3 nên m giữ 3, d = 1 + e⁻² = 1,1353. Bước 3: x = 4 > 3, m đổi thành 4, phần cũ phải nhân e⁻¹: d = 1,1353 × 0,3679 + 1 = 1,4177. Bước 4: d = 1,4177 + e⁻³ = 1,4675. Bước 5: m đổi thành 5, d = 1,4675 × e⁻¹ + 1 = 1,5398, đúng bằng Σ e^(xᵢ − 5). Softmax = (0,0879; 0,0119; 0,2389; 0,0119; 0,6494).

(b) Luồng 0 ra A = (4; 1,4177), luồng 1 ra B = (5; 1 + e⁻⁴) = (5; 1,0183). A ⊕ B: m = 5, d = 1,4177 × e⁻¹ + 1,0183 = 1,5398, bằng (a). B ⊕ A cho cùng kết quả vì công thức đối xứng. Tính kết hợp và giao hoán là lý do kernel được chia hàng cho bao nhiêu luồng cũng được, gộp theo thứ tự nào cũng được.

```python
# b2_online.py - Bai 2, 3, 9: online softmax tinh tay, phep gop (m, d), truong hop -inf, va mot hang FlashAttention
import math

def cap_nhat(m, d, x):
    """Doc them mot so x vao cap (m, d) - dong 4-5 cua thuat toan 3 (Milakov & Gimelshein)."""
    m_moi = max(m, x)
    d_moi = d * math.exp(m - m_moi) + math.exp(x - m_moi)
    return m_moi, d_moi

def gop(a, b, an_toan=True):
    """(m1, d1) ⊕ (m2, d2). an_toan: chan truong hop m = -inf (cap rong)."""
    (m1, d1), (m2, d2) = a, b
    m = max(m1, m2)
    if an_toan and m == -math.inf:
        return (-math.inf, 0.0)
    s1 = 0.0 if (an_toan and m1 == -math.inf) else d1 * math.exp(m1 - m)
    s2 = 0.0 if (an_toan and m2 == -math.inf) else d2 * math.exp(m2 - m)
    return (m, s1 + s2)

x = [3.0, 1.0, 4.0, 1.0, 5.0]
print("Bai 2 (a): doc tung so, (m, d) sau moi buoc")
m, d = -math.inf, 0.0
for i, xi in enumerate(x):
    m, d = cap_nhat(m, d, xi)
    print(f"  sau x[{i}] = {xi:.0f}: m = {m:.0f}, d = {d:.4f}")
d_dung = sum(math.exp(v - 5) for v in x)
print(f"  kiem: sum exp(x - 5) = {d_dung:.4f}")
y = [math.exp(v - m) / d for v in x]
print("  softmax =", " ".join(f"{v:.4f}" for v in y), f" (tong {sum(y):.4f})")

print("Bai 2 (b): hai luong, luong 0 lay [3, 1, 4], luong 1 lay [1, 5], roi gop")
A = (-math.inf, 0.0)
for v in x[:3]:
    A = cap_nhat(*A, v)
B = (-math.inf, 0.0)
for v in x[3:]:
    B = cap_nhat(*B, v)
print(f"  A = (m {A[0]:.0f}, d {A[1]:.4f}), B = (m {B[0]:.0f}, d {B[1]:.4f}), A ⊕ B = {gop(A, B)[0]:.0f}, {gop(A, B)[1]:.4f}")
print(f"  B ⊕ A = {gop(B, A)[0]:.0f}, {gop(B, A)[1]:.4f}  (giao hoan)")

print("Bai 3: cap rong (-inf, 0)")
rong = (-math.inf, 0.0)
for an_toan in (True, False):
    try:
        r1 = gop(rong, rong, an_toan)
    except Exception as e:
        r1 = repr(e)
    r2 = gop(rong, (2.0, 1.5), an_toan)
    print(f"  an_toan={an_toan}: rong ⊕ rong = {r1}, rong ⊕ (2, 1.5) = {r2}")
print("  hang bi mask het: (m, d) = (-inf, 0); y = exp(-inf - (-inf)) / 0 ->",
      "nan" if True else "")

print("Bai 9: mot hang attention, diem s = (1, 3, 2), v = (10, 20, 30), hai khoi K/V: [0] va [1, 2]")
s, v = [1.0, 3.0, 2.0], [10.0, 20.0, 30.0]
p = [math.exp(t - max(s)) for t in s]
o_dung = sum(pi * vi for pi, vi in zip(p, v)) / sum(p)
print(f"  truc tiep: p = {[round(t, 4) for t in p]}, o = {o_dung:.4f}")
m, d, o = -math.inf, 0.0, 0.0          # o: tong sum p_j v_j CHUA chia d, theo moc m
for khoi in ([0], [1, 2]):
    m_k = max(s[j] for j in khoi)
    m_moi = max(m, m_k)
    a = 0.0 if m == -math.inf else math.exp(m - m_moi)
    d = d * a + sum(math.exp(s[j] - m_moi) for j in khoi)
    o = o * a + sum(math.exp(s[j] - m_moi) * v[j] for j in khoi)
    m = m_moi
    print(f"  sau khoi {khoi}: m = {m:.0f}, he so chinh = {a:.4f}, d = {d:.4f}, o_chua_chia = {o:.4f}, o/d = {o / d:.4f}")
print(f"  sai so = {abs(o / d - o_dung):.2e}")
```

Kết quả (đã chạy; Bài 3 và Bài 9 dùng phần sau của cùng output):

```text
Bai 2 (a): doc tung so, (m, d) sau moi buoc
  sau x[0] = 3: m = 3, d = 1.0000
  sau x[1] = 1: m = 3, d = 1.1353
  sau x[2] = 4: m = 4, d = 1.4177
  sau x[3] = 1: m = 4, d = 1.4675
  sau x[4] = 5: m = 5, d = 1.5398
  kiem: sum exp(x - 5) = 1.5398
  softmax = 0.0879 0.0119 0.2389 0.0119 0.6494  (tong 1.0000)
Bai 2 (b): hai luong, luong 0 lay [3, 1, 4], luong 1 lay [1, 5], roi gop
  A = (m 4, d 1.4177), B = (m 5, d 1.0183), A ⊕ B = 5, 1.5398
  B ⊕ A = 5, 1.5398  (giao hoan)
Bai 3: cap rong (-inf, 0)
  an_toan=True: rong ⊕ rong = (-inf, 0.0), rong ⊕ (2, 1.5) = (2.0, 1.5)
  an_toan=False: rong ⊕ rong = (-inf, nan), rong ⊕ (2, 1.5) = (2.0, 1.5)
  hang bi mask het: (m, d) = (-inf, 0); y = exp(-inf - (-inf)) / 0 -> nan
Bai 9: mot hang attention, diem s = (1, 3, 2), v = (10, 20, 30), hai khoi K/V: [0] va [1, 2]
  truc tiep: p = [0.1353, 1.0, 0.3679], o = 21.5470
  sau khoi [0]: m = 1, he so chinh = 0.0000, d = 1.0000, o_chua_chia = 10.0000, o/d = 10.0000
  sau khoi [1, 2]: m = 3, he so chinh = 0.1353, d = 1.5032, o_chua_chia = 32.3897, o/d = 21.5470
  sai so = 0.00e+00
```

**Khác CPU ở đâu:** trên CPU, một luồng đi hết hàng nên bạn chỉ cần dạng (a). Trên GPU, dạng (b) mới là dạng chạy thật: 256 luồng mỗi luồng giữ một cặp, rồi cây XOR gộp 256 cặp. Phép gộp chỉ đúng vì ⊕ có tính kết hợp.

### Bài 3 (Dễ) — Cặp rỗng, hàng bị mask hết

(a) Một luồng không nhận phần tử nào giữ cặp (−∞, 0). Tính (−∞, 0) ⊕ (−∞, 0) theo đúng công thức, không kiểm gì. Ra gì? (b) Tính (−∞, 0) ⊕ (2; 1,5). Vì sao trường hợp này không hỏng? (c) Attention với mask causal có thể có hàng mà mọi điểm đều là −∞ (ví dụ một token đệm). Softmax hàng đó ra gì nếu không xử lý riêng? Nên trả về gì?

**Lời giải.**

(a) m = −∞, e^(m₁ − m) = e^(−∞ − (−∞)) = e^NaN = NaN, rồi 0 × NaN = NaN. Kết quả (−∞, NaN). Một NaN đi vào cây XOR thì lan ra cả block. Đó là lý do `rescale` phải kiểm `m == -INFINITY` trước khi trừ. Như `plan.py` của Lab 5 đã chỉ ra, chuyện này xảy ra cả khi N = 4096: ở bước gộp thứ hai, lane 8–31 của warp đầu nhận cặp rỗng vì block chỉ có 8 warp.

(b) m = 2. Phần rỗng: e^(−∞ − 2) = 0, 0 × 0 = 0; phần còn lại giữ nguyên: (2; 1,5). Chỉ khi **cả hai** cặp đều rỗng thì m mới là −∞ và mới có −∞ − (−∞).

(c) m = −∞, d = 0, mỗi y = e^(−∞ − (−∞)) / 0 = NaN. Không có quy ước toán học, nhưng thực tế nên trả về 0 cho cả hàng (không chú ý vào đâu), hoặc ít nhất không để NaN lan sang các hàng khác qua phép P·V và gradient. Code: nếu m == −∞ thì ghi 0.

**Khác CPU ở đâu:** trên CPU, vòng `for` không bao giờ chạy cho một "luồng không có phần tử", nên cặp rỗng gần như không xuất hiện. Trên GPU, số luồng cố định theo cấu hình launch, không theo dữ liệu, nên luồng rỗng là chuyện thường ngày ở mọi hàng ngắn và mọi ô thừa.

### Bài 4 (Dễ) — Luồng đọc phần tử nào

Một warp đọc một hàng float32. Đếm số sector 32 byte mà **một lệnh đọc** của warp chạm tới, và hiệu suất (byte có ích / byte kéo về), cho bốn cách giao việc: (1) xen kẽ: lane l đọc phần tử base + l ở lệnh thứ k (luồng t đọc t, t + 32, …); (2) đoạn liền 16 số: lane l đọc 16l + k; (3) đoạn liền 4 số: lane l đọc 4l + k; (4) như (3) nhưng mỗi lane nạp một lần `float4` 16 byte. Làm lại (1) với bf16.

**Lời giải.**

(1) 32 lane × 4 B = 128 B liền nhau = 4 sector, hiệu suất 100%. (2) Hai lane cạnh nhau cách 64 B, nên mỗi lane một sector riêng: 32 sector = 1024 B để lấy 128 B, 12,5%. Các lệnh sau (k = 1, 2, …) có thể trúng L1 nhờ lệnh đầu, nhưng mỗi lệnh vẫn chiếm 32 giao dịch. (3) Hai lane cách 16 B, hai lane chung một sector: 16 sector, 25%. (4) `float4`: mỗi lane 16 B, warp đọc 512 B liền nhau = 16 sector, 100%: cùng cách chia (3) nhưng một lệnh rộng thay bốn lệnh hẹp. bf16 xen kẽ: 64 B = 2 sector, 100%.

File `b4_b11.py` dùng chung cho Bài 4, 5, 8, 10 và 11; mỗi bài chỉ in phần output của mình.

```python
# b4_b11.py - Bai 4 (sector), Bai 5 (chon cau hinh theo N), Bai 8 (doc bang), Bai 10 (byte attention), Bai 11 (softmax khi decode)
BW = 448e9

def sector(dia_chi):                         # so sector 32 B ma mot lenh warp cham toi
    return len({a // 32 for a in dia_chi})

print("Bai 4: mot lenh doc cua warp (32 lane), float32 tru khi ghi khac")
ca = {
    "xen ke: lane l doc phan tu base + l": [4 * l for l in range(32)],
    "doan lien 16 so/luong: lane l doc 16*l + k": [4 * (16 * l) for l in range(32)],
    "doan lien 4 so/luong: lane l doc 4*l + k": [4 * (4 * l) for l in range(32)],
    "bf16 xen ke: lane l doc base + l (2 B)": [2 * l for l in range(32)],
}
for ten, dc in ca.items():
    s = sector(dc)
    co_ich = 32 * (2 if "bf16" in ten else 4)
    print(f"  {ten:46s}: {s:2d} sector = {s * 32:4d} B keo ve, {co_ich} B co ich -> {co_ich / (s * 32):6.1%}")
dc4 = [16 * l + j for l in range(32) for j in range(16)]  # float4: moi lane 16 B lien nhau
print(f"  {'float4: lane l doc 16 B tai 16*l':46s}: {sector(dc4):2d} sector = {sector(dc4) * 32:4d} B keo ve, 512 B co ich -> 100.0%")

print("\nBai 5: chon cau hinh theo N (2^24 phan tu moi co, hoac M hang cho truoc)")
SM, WARP_SM = 30, 48
def chon(N):
    if N <= 1024:
        per = 1
        while 32 * per < N: per *= 2
        return "warp/hang", 32, per, SM * WARP_SM          # 1440 hang cung luc
    for nt, per_max in ((256, 16), (1024, 32)):
        if N <= nt * per_max:
            per = 1
            while nt * per < N: per *= 2
            blk = min(WARP_SM // (nt // 32), 32)
            return f"block/hang {nt}", nt, per, SM * blk
    return "sm_v1 online (doc 2 lan)", 256, None, SM * 6
for N in (128, 512, 768, 2048, 8192, 16384, 32768, 50257, 151936):
    ten, nt, per, cung_luc = chon(N)
    M = 2**24 // N
    if per:
        lap = N / (nt * per)
        print(f"  N = {N:6d}: {ten:16s} NT = {nt:4d}, PER = {per:2d} so/luong, lap day {lap:6.1%}, "
              f"M = {M:6d}, {cung_luc:4d} hang/dot -> {M / cung_luc:6.1f} dot, byte 8 B/pt")
    else:
        print(f"  N = {N:6d}: {ten:16s} M = {M:6d} -> byte 12 B/pt, t >= {M * N * 12 / BW * 1e3:.3f} ms")

print("\nBai 8: doc bang GIA DINH (4096 x 4096, fp32, 2^24 phan tu)")
n = 2**24
bang = {"sm_v0": 0.430, "sm_v1": 0.395, "sm_v3": 0.352, "torch.softmax": 0.338, "ban 'toi uu' cua ban X": 0.262}
for k, ms in bang.items():
    gbs = n * 8 / (ms * 1e-3) / 1e9
    print(f"  {k:24s} {ms:.3f} ms -> {gbs:6.1f} GB/s theo 8 B = {gbs / 448:6.1%} tran")
for k, Bp in (("sm_v0", 16), ("sm_v1", 12)):
    gbs = n * Bp / (bang[k] * 1e-3) / 1e9
    print(f"  {k} neu moi luot that su ra DRAM ({Bp} B/pt): {gbs:6.1f} GB/s = {gbs / 448:6.1%}")

print("\nBai 10: byte attention, mot lop, chuan (ghi S, doc S, ghi P, doc P) so voi FlashAttention")
def attn(B, h, T, dh, b):
    qkvo = 4 * B * h * T * dh * b
    sp = 4 * B * h * T * T * b
    return qkvo, sp
for ten, B, h, T, dh, b in (("GPT tuan 10, B=64, T=256, fp32", 64, 6, 256, 64, 4),
                            ("GPT tuan 10, B=64, T=256, bf16", 64, 6, 256, 64, 2),
                            ("B=1, h=6, T=4096, bf16", 1, 6, 4096, 64, 2),
                            ("B=1, h=32, T=32768, bf16, dh=128", 1, 32, 32768, 128, 2)):
    qkvo, sp = attn(B, h, T, dh, b)
    print(f"  {ten:34s}: Q,K,V,O {qkvo / 1e6:9.1f} MB | S,P qua DRAM {sp / 1e6:10.1f} MB | "
          f"chuan >= {(qkvo + sp) / BW * 1e3:8.3f} ms, flash >= {qkvo / BW * 1e3:7.3f} ms, ti le {(qkvo + sp) / qkvo:5.1f}x;"
          f" S rieng mot lan = {B * h * T * T * b / 2**20:8.1f} MiB")
print("  ti le = 1 + T/dh:", 1 + 256 / 64, 1 + 4096 / 64, 1 + 32768 / 128)

print("\nBai 11: softmax mot hang logits khi decode, V = 151936 (Qwen2.5)")
V = 151936
byte = V * 2 + V * 4                       # doc bf16, ghi xac suat fp32
print(f"  byte = {byte / 1e3:.1f} KB, t >= {byte / BW * 1e6:.2f} us voi ca 448 GB/s")
bw1 = BW / 30                              # GIA DINH don gian: 1 SM chi duoc 1/30 bang thong
print(f"  1 block (1 SM), GIA DINH 1/30 bang thong = {bw1 / 1e9:.1f} GB/s: t ~ {byte / bw1 * 1e6:.1f} us")
for nb in (30, 120):
    chunk = -(-V // nb)
    b2 = V * 2 * 2 + V * 4 + nb * 8 * 2   # luot 1 doc, luot 2 doc lai + ghi, cap (m, d) ghi va doc
    print(f"  chia {nb:3d} block ({chunk} so/block), 2 kernel: byte {b2 / 1e3:.1f} KB, t >= {b2 / BW * 1e6:.2f} us + 2 lan launch")
print(f"  8 hang (batch 8) mot lan: t >= {8 * byte / BW * 1e6:.1f} us")
```

Kết quả phần Bài 4 (đã chạy):

```text
Bai 4: mot lenh doc cua warp (32 lane), float32 tru khi ghi khac
  xen ke: lane l doc phan tu base + l           :  4 sector =  128 B keo ve, 128 B co ich -> 100.0%
  doan lien 16 so/luong: lane l doc 16*l + k    : 32 sector = 1024 B keo ve, 128 B co ich ->  12.5%
  doan lien 4 so/luong: lane l doc 4*l + k      : 16 sector =  512 B keo ve, 128 B co ich ->  25.0%
  bf16 xen ke: lane l doc base + l (2 B)        :  2 sector =   64 B keo ve, 64 B co ich -> 100.0%
  float4: lane l doc 16 B tai 16*l              : 16 sector =  512 B keo ve, 512 B co ich -> 100.0%
```

Kết luận: giao xen kẽ (lane l đọc l, l + 32, …) là mặc định đúng; muốn mỗi luồng nhiều số liền nhau thì phải nạp vector (`float4`) và địa chỉ phải chia hết cho 16 byte (tuần 13, Bài giảng 2 mục 3).

**Khác CPU ở đâu:** trên CPU, một luồng đọc đoạn liền là cách tốt nhất (cache line 64 B được dùng hết theo thời gian). Trên GPU, cùng cách giao đó cho hiệu suất 12,5% vì "liền nhau" phải xét giữa 32 lane trong cùng một lệnh, không phải giữa các lệnh của một luồng.

### Bài 5 (Vừa) — Chọn cấu hình theo độ dài hàng

Quy tắc của Lab 5: warp/hàng nếu mỗi lane giữ tối đa 32 số (N ≤ 1024); block/hàng 256 luồng nếu mỗi luồng giữ tối đa 16 số (N ≤ 4096); block/hàng 1024 luồng nếu tối đa 32 số (N ≤ 32768); dài hơn thì dùng bản online hai lượt `sm_v1`. PER làm tròn lên luỹ thừa 2. (a) Chọn cấu hình, PER, tỉ lệ lấp đầy và số đợt cho N = 128, 512, 768, 2048, 8192, 16384, 32768, 50257 (từ vựng GPT-2), 151936 (Qwen2.5), mỗi cỡ M = ⌊2²⁴ / N⌋ hàng. Lấy số hàng chạy cùng lúc: warp/hàng 30 × 48 = 1440; block 256 luồng 30 × 6 = 180; block 1024 luồng 30 × 1 = 30. (b) Vì sao N = 768 chỉ lấp đầy 75% mà vẫn nên chọn warp/hàng? (c) Hai cỡ cuối tốn bao nhiêu byte mỗi phần tử, cận dưới bao nhiêu?

**Lời giải.**

```text
Bai 5: chon cau hinh theo N (2^24 phan tu moi co, hoac M hang cho truoc)
  N =    128: warp/hang        NT =   32, PER =  4 so/luong, lap day 100.0%, M = 131072, 1440 hang/dot ->   91.0 dot, byte 8 B/pt
  N =    512: warp/hang        NT =   32, PER = 16 so/luong, lap day 100.0%, M =  32768, 1440 hang/dot ->   22.8 dot, byte 8 B/pt
  N =    768: warp/hang        NT =   32, PER = 32 so/luong, lap day  75.0%, M =  21845, 1440 hang/dot ->   15.2 dot, byte 8 B/pt
  N =   2048: block/hang 256   NT =  256, PER =  8 so/luong, lap day 100.0%, M =   8192,  180 hang/dot ->   45.5 dot, byte 8 B/pt
  N =   8192: block/hang 1024  NT = 1024, PER =  8 so/luong, lap day 100.0%, M =   2048,   30 hang/dot ->   68.3 dot, byte 8 B/pt
  N =  16384: block/hang 1024  NT = 1024, PER = 16 so/luong, lap day 100.0%, M =   1024,   30 hang/dot ->   34.1 dot, byte 8 B/pt
  N =  32768: block/hang 1024  NT = 1024, PER = 32 so/luong, lap day 100.0%, M =    512,   30 hang/dot ->   17.1 dot, byte 8 B/pt
  N =  50257: sm_v1 online (doc 2 lan) M =    333 -> byte 12 B/pt, t >= 0.448 ms
  N = 151936: sm_v1 online (doc 2 lan) M =    110 -> byte 12 B/pt, t >= 0.448 ms
```

(a) Bảng trên. Chú ý số đợt: block 1024 luồng chỉ có 1 block mỗi SM (48 warp / 32 warp), nên N = 8192 cần 68,3 đợt mà mỗi đợt chỉ 30 hàng; đợt cuối lẻ (0,3 đợt) để 21 SM ngồi chơi. Với N = 8192 có thể chọn 256 × 32 thay 1024 × 8 (6 block/SM, 180 hàng mỗi đợt) nhưng 32 số mỗi luồng dễ spill. Chỉ số đo mới phân xử được: đây là chỗ autotune của Lab 6 có ích.

(b) 75% lấp đầy nghĩa là 25% ô thanh ghi là −∞ và lane ngồi không ở lượt cuối, không phải 25% byte thừa: ô bị mask không đọc và không ghi. Bản block/hàng 256 × 4 = 1024 ô cũng lấp đầy 75%, mà còn tốn `__syncthreads()`. Byte như nhau, nên chọn bản ít đồng bộ hơn.

(c) Hàng 50.257 hay 151.936 số vượt sức chứa thanh ghi của một block, nên phải đọc hàng hai lần: 12 B mỗi phần tử, cận dưới 0,448 ms cho 2²⁴ số, chậm hơn fused 1,5 lần. Cách khác: chia hàng cho nhiều block rồi gộp (m, d) bằng kernel thứ hai (Bài 11).

**Khác CPU ở đâu:** trên CPU, độ dài hàng không đổi cách viết code; cache tự lo. Trên GPU, độ dài hàng quyết định có giữ được hàng trong thanh ghi không, tức quyết định 8 B hay 12 B mỗi phần tử, và quyết định cả cấu hình launch.

### Bài 6 (Vừa) — Tìm lỗi: kernel warp/hàng

Kernel `sm_warp_loi` dưới đây có ba lỗi. Cả ba đều qua trình biên dịch. Tìm từng lỗi, nói nó làm sai ở cỡ N nào, và sửa. Sau đó chạy `b6_sim.py` (mô phỏng numpy của đúng kernel này) để xem mỗi lỗi sai bao nhiêu.

```cpp
// b6_warp.cu - Bai 6: ba loi trong kernel softmax warp/hang (ban loi va ban sua dat canh nhau)
// Moi warp lo mot hang; lane l giu cac phan tu l, l + 32, ..., l + 32*(PER-1) trong thanh ghi.
#include <math.h>

template <int PER>
__global__ void sm_warp_loi(const float* x, float* y, int M, int C) {
    int lane = threadIdx.x & 31;
    int row  = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= M) return;
    const float* xr = x + (size_t)row * C;
    float*       yr = y + (size_t)row * C;
    float v[PER];
    float m = -INFINITY;
#pragma unroll
    for (int k = 0; k < PER; ++k) {
        int c = lane + 32 * k;
        v[k] = (c < C) ? xr[c] : 0.0f;                         // LOI 1: o thua nap 0 thay vi -inf
        m = fmaxf(m, v[k]);
    }
    for (int o = 16; o > 0; o >>= 1)
        m = fmaxf(m, __shfl_down_sync(0xffffffffu, m, o));    // LOI 2: chi lane 0 co max dung
    float d = 0.0f;
#pragma unroll
    for (int k = 0; k < PER; ++k) { v[k] = __expf(v[k] - m); d += v[k]; }
    for (int o = 16; o > 0; o >>= 1)
        d += __shfl_xor_sync(0xffffffffu, d, o);
    float inv = 1.0f / d;
#pragma unroll
    for (int k = 0; k < PER; ++k)
        yr[lane + 32 * k] = v[k] * inv;                        // LOI 3: ghi ca o thua, tran sang hang sau
}

template <int PER>
__global__ void sm_warp_sua(const float* x, float* y, int M, int C) {
    int lane = threadIdx.x & 31;
    int row  = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    if (row >= M) return;                                      // ca warp cung hang -> cung return, an toan voi shfl
    const float* xr = x + (size_t)row * C;
    float*       yr = y + (size_t)row * C;
    float v[PER];
    float m = -INFINITY;
#pragma unroll
    for (int k = 0; k < PER; ++k) {
        int c = lane + 32 * k;
        v[k] = (c < C) ? xr[c] : -INFINITY;                    // SUA 1: o thua trung hoa phep max
        m = fmaxf(m, v[k]);
    }
    for (int o = 16; o > 0; o >>= 1)
        m = fmaxf(m, __shfl_xor_sync(0xffffffffu, m, o));     // SUA 2: XOR -> moi lane co max
    float d = 0.0f;
#pragma unroll
    for (int k = 0; k < PER; ++k) { v[k] = __expf(v[k] - m); d += v[k]; }   // exp(-inf - m) = 0
    for (int o = 16; o > 0; o >>= 1)
        d += __shfl_xor_sync(0xffffffffu, d, o);
    float inv = 1.0f / d;
#pragma unroll
    for (int k = 0; k < PER; ++k) {
        int c = lane + 32 * k;
        if (c < C) yr[c] = v[k] * inv;                         // SUA 3: chi ghi o that
    }
}

template __global__ void sm_warp_loi<32>(const float*, float*, int, int);
template __global__ void sm_warp_sua<32>(const float*, float*, int, int);
```

**Gợi ý.** Thử trong đầu với N = 1024 (không có ô thừa) và N = 1000 (24 ô thừa ở lượt cuối của mỗi lane có `lane + 32·31 ≥ 1000`). Với `__shfl_down_sync`, lane nào cầm kết quả cuối?

**Lời giải.**

1. **Ô thừa nạp 0.** Ô thừa phải trung hoà phép max (−∞), và sau đó e^(−∞ − m) = 0 trung hoà phép tổng. Nạp 0 thì max vẫn ra đúng nếu hàng có số dương, nhưng mỗi ô thừa góp e^(0 − m) vào tổng d, nên mọi xác suất bị chia cho số quá lớn. Với hàng toàn số âm (hàng 1 bị trừ 50), m = 0 nên mọi số thật thành e^(x − 0) ≈ 0 và tổng của các ô thật về 0. Chỉ sai khi N không chia hết cho 32 · PER: N = 1024 đúng, N = 1000 sai.
2. **`__shfl_down_sync` cho max.** Sau 5 bước, chỉ lane 0 có max của cả warp; lane khác có max của một phần. Mỗi lane tính e mũ theo một mốc khác nhau, rồi tổng d (gộp bằng XOR, đúng) trộn các mốc đó. Sai ở **mọi** N. Mẹo: tổng hàng vẫn bằng 1 vì y = e / d với cùng d. Tổng bằng 1 không chứng minh softmax đúng.
3. **Ghi cả ô thừa.** Với N = 1000, mỗi hàng ghi thêm 24 số vào đầu hàng sau; hàng cuối ghi ra ngoài mảng. Trong mô phỏng chạy theo thứ tự hàng, hàng sau ghi đè lại nên kết quả **trông đúng**; cho các warp chạy theo thứ tự ngược thì sai tới 7 × 10⁻³. Trên GPU thứ tự warp không được hứa, nên lỗi này lúc có lúc không. Bắt bằng `compute-sanitizer --tool memcheck` (hàng cuối ghi ngoài mảng) và bằng phép kiểm so cả ma trận với CPU, nhiều lần.

```python
# b6_sim.py - mo phong bang numpy kernel warp/hang cua b6_warp.cu: tach rieng tung loi, xem sai bao nhieu
import numpy as np

def warp_hang(X, PER=32, loi1=False, loi2=False, loi3=False, nguoc=False):
    M, C = X.shape
    Y = np.zeros(M * C + 64, np.float32)                    # du 64 o cuoi de "ghi tran" khong vo mang
    flat_x = X.ravel()
    for row in (range(M - 1, -1, -1) if nguoc else range(M)):   # GPU khong hua thu tu cac warp
        cot = np.arange(32)[:, None] + 32 * np.arange(PER)[None, :]   # (lane, k)
        hop = cot < C
        v = np.where(hop, flat_x[row * C + np.minimum(cot, C - 1)], 0.0 if loi1 else -np.inf).astype(np.float32)
        m = v.max(axis=1)                                     # max rieng cua moi lane
        if loi2:                                              # shfl_down: chi lane 0 nhan max ca warp
            mm = m.copy()
            for o in (16, 8, 4, 2, 1):
                nhan = np.arange(32) + o
                mm = np.where(nhan < 32, np.maximum(mm, mm[np.minimum(nhan, 31)]), mm)
            m = mm
        else:
            m = np.full(32, m.max(), np.float32)
        e = np.exp(v - m[:, None]).astype(np.float32)
        d = e.sum()                                           # XOR: moi lane co tong dung
        y = e / d
        for lane in range(32):
            for k in range(PER):
                c = lane + 32 * k
                if c < C or loi3:
                    Y[row * C + c] = y[lane, k]
    return Y[:M * C].reshape(M, C)

def dung(X):
    Z = X.astype(np.float64)
    E = np.exp(Z - Z.max(axis=1, keepdims=True))
    return E / E.sum(axis=1, keepdims=True)

rng = np.random.default_rng(0)
for C in (1024, 1000):
    X = (rng.standard_normal((4, C)) * 3).astype(np.float32)
    X[1] -= 50.0                                              # hang 1 toan so am
    ref = dung(X)
    print(f"C = {C}")
    for ten, kw in (("dung (ban sua)", {}), ("chi loi 1: o thua = 0", {"loi1": True}),
                    ("chi loi 2: shfl_down", {"loi2": True}), ("chi loi 3: ghi o thua", {"loi3": True}),
                    ("loi 3, warp chay nguoc", {"loi3": True, "nguoc": True})):
        Y = warp_hang(X, **kw)
        sai = np.abs(Y - ref).max(axis=1)
        tong = Y.sum(axis=1)
        print(f"  {ten:24s}: sai so lon nhat moi hang = {' '.join(f'{s:8.1e}' for s in sai)} | tong hang = {' '.join(f'{t:6.3f}' for t in tong)}")
```

Kết quả (đã chạy):

```text
C = 1024
  dung (ban sua)          : sai so lon nhat moi hang =  3.4e-09  6.3e-09  1.1e-08  7.5e-09 | tong hang =  1.000  1.000  1.000  1.000
  chi loi 1: o thua = 0   : sai so lon nhat moi hang =  3.4e-09  6.3e-09  1.1e-08  7.5e-09 | tong hang =  1.000  1.000  1.000  1.000
  chi loi 2: shfl_down    : sai so lon nhat moi hang =  1.1e-01  3.0e-02  1.1e-01  1.6e-01 | tong hang =  1.000  1.000  1.000  1.000
  chi loi 3: ghi o thua   : sai so lon nhat moi hang =  3.4e-09  6.3e-09  1.1e-08  7.5e-09 | tong hang =  1.000  1.000  1.000  1.000
  loi 3, warp chay nguoc  : sai so lon nhat moi hang =  3.4e-09  6.3e-09  1.1e-08  7.5e-09 | tong hang =  1.000  1.000  1.000  1.000
C = 1000
  dung (ban sua)          : sai so lon nhat moi hang =  7.6e-09  9.0e-09  2.5e-08  8.5e-09 | tong hang =  1.000  1.000  1.000  1.000
  chi loi 1: o thua = 0   : sai so lon nhat moi hang =  8.5e-05  1.5e-01  8.9e-05  4.3e-05 | tong hang =  1.000  0.000  1.000  0.999
  chi loi 2: shfl_down    : sai so lon nhat moi hang =  1.1e-01  1.0e-01  1.6e-01  5.0e-02 | tong hang =  1.000  1.000  1.000  1.000
  chi loi 3: ghi o thua   : sai so lon nhat moi hang =  7.6e-09  9.0e-09  2.5e-08  8.5e-09 | tong hang =  1.000  1.000  1.000  1.000
  loi 3, warp chay nguoc  : sai so lon nhat moi hang =  7.6e-09  6.9e-03  5.4e-03  1.8e-03 | tong hang =  1.000  0.986  0.990  0.997
```

**Khác CPU ở đâu:** trên CPU, ghi lố mảng thường làm chương trình chết ngay hoặc sai ổn định. Trên GPU, ghi lố sang hàng khác cho kết quả phụ thuộc thứ tự chạy của các warp, nên một phép kiểm chạy một lần có thể không thấy gì.

### Bài 7 (Vừa) — Tìm lỗi: softmax Triton gói nhiều hàng

`b7_triton_loi.py` có kernel `sm_rows_loi` (mỗi program `ROWS` hàng) và hàm gọi `softmax_loi`, cùng ba lỗi. Đầu vào là một view: `goc[:, :1000]` của ma trận 1003 × 1500. Tìm ba lỗi; chạy `b7_mirror.py` để thấy mỗi lỗi làm sai bao nhiêu hàng.

```python
# b7_triton_loi.py - Bai 7: ba loi trong ham goi va kernel softmax Triton (moi program ROWS hang)
# PC (RTX 5060, Linux/WSL2): python b7_triton_loi.py ; Mac: doc va chay b7_mirror.py
import torch
import triton
import triton.language as tl


@triton.jit
def sm_rows_loi(x_ptr, y_ptr, n_rows, n_cols, ROWS: tl.constexpr, BLOCK_N: tl.constexpr):
    pid = tl.program_id(0)
    r = pid * ROWS + tl.arange(0, ROWS)[:, None]            # (ROWS, 1)
    c = tl.arange(0, BLOCK_N)[None, :]                       # (1, BLOCK_N)
    mask = (r < n_rows) & (c < n_cols)
    x = tl.load(x_ptr + r * n_cols + c, mask=mask, other=0.0)   # LOI 2 (other=0) va LOI 3 (n_cols thay stride)
    x = x - tl.max(x, axis=1)[:, None]
    e = tl.exp(x)
    y = e / tl.sum(e, axis=1)[:, None]
    tl.store(y_ptr + r * n_cols + c, y, mask=mask)


def softmax_loi(x, ROWS=4):
    n_rows, n_cols = x.shape
    y = torch.empty_like(x)
    grid = (n_rows // ROWS,)                                  # LOI 1: chia nguyen, bo sot hang cuoi
    sm_rows_loi[grid](x, y, n_rows, n_cols, ROWS=ROWS, BLOCK_N=triton.next_power_of_2(n_cols))
    return y


@triton.jit
def sm_rows_sua(x_ptr, y_ptr, n_rows, n_cols, sx, sy, ROWS: tl.constexpr, BLOCK_N: tl.constexpr):
    pid = tl.program_id(0)
    r = pid * ROWS + tl.arange(0, ROWS)[:, None]
    c = tl.arange(0, BLOCK_N)[None, :]
    mask = (r < n_rows) & (c < n_cols)
    x = tl.load(x_ptr + r * sx + c, mask=mask, other=-float("inf"))   # SUA 2, SUA 3
    x = x - tl.max(x, axis=1)[:, None]
    e = tl.exp(x)
    y = e / tl.sum(e, axis=1)[:, None]
    tl.store(y_ptr + r * sy + c, y, mask=mask)


def softmax_sua(x, ROWS=4):
    assert x.stride(1) == 1, "cot phai lien nhau; neu khong thi goi .contiguous()"
    n_rows, n_cols = x.shape
    y = torch.empty((n_rows, n_cols), device=x.device, dtype=x.dtype)
    grid = (triton.cdiv(n_rows, ROWS),)                       # SUA 1
    sm_rows_sua[grid](x, y, n_rows, n_cols, x.stride(0), y.stride(0),
                      ROWS=ROWS, BLOCK_N=triton.next_power_of_2(n_cols))
    return y


if __name__ == "__main__":
    torch.manual_seed(0)
    goc = torch.randn(1003, 1500, device="cuda") * 3
    x = goc[:, :1000]                                          # view: stride(0) = 1500, khong phai 1000
    ref = torch.softmax(x, dim=1)
    for ten, f in (("loi", softmax_loi), ("sua", softmax_sua)):
        y = f(x)
        print(f"{ten}: sai so lon nhat {(y - ref).abs().max().item():.2e}, "
              f"3 hang cuoi co sai {(y[-3:] - ref[-3:]).abs().max().item():.2e}")
```

**Lời giải.**

1. **Grid chia nguyên.** `n_rows // ROWS` = 1003 // 4 = 250 program, phủ 1000 hàng; 3 hàng cuối không ai tính và giữ rác của `torch.empty_like`. Dùng `triton.cdiv(n_rows, ROWS)` = 251. Mask `r < n_rows` đã có sẵn để program cuối không đọc lố.
2. **`other=0.0`.** Như lỗi 1 của Bài 6: ô thừa (cột 1000 đến 1023 của khối `BLOCK_N` = 1024) góp e^(0 − m) vào tổng. Sai ở mọi hàng, nhưng nhỏ (2,3 × 10⁻⁴) vì max của các hàng này cỡ 10, e^(−10) bé. Với hàng toàn số âm thì sai rất lớn. Phải là `-float("inf")`.
3. **Dùng `n_cols` thay stride.** View có stride hàng 1500, không phải 1000. Kernel chỉ nhận con trỏ, nên `r * n_cols` đọc nhầm sang dữ liệu của hàng khác: sai 1002/1003 hàng (chỉ hàng 0 đúng). Truyền `x.stride(0)` và `y.stride(0)`, hoặc gọi `.contiguous()` trước.

```python
# b7_mirror.py - chep tung dong cua sm_rows_loi / sm_rows_sua sang numpy (moi program la mot lan goi ham)
# de thay ba loi cua Bai 7 tren may khong co GPU. python3 b7_mirror.py
import numpy as np

def chay(x_buf, n_rows, n_cols, sx, ROWS, BLOCK_N, grid, other):
    y = np.zeros((n_rows, n_cols), np.float32)               # ban luu y lien nhau (sy = n_cols)
    for pid in range(grid):
        r = pid * ROWS + np.arange(ROWS)[:, None]
        c = np.arange(BLOCK_N)[None, :]
        mask = (r < n_rows) & (c < n_cols)
        off = np.where(mask, r * sx + c, 0)
        x = np.where(mask, x_buf[off], other).astype(np.float32)
        with np.errstate(invalid="ignore"):                  # hang thua (r >= n_rows) toan -inf -> NaN, khong duoc ghi
            x = x - x.max(axis=1, keepdims=True)
        e = np.exp(x)
        yy = e / e.sum(axis=1, keepdims=True)
        rr, cc = np.nonzero(mask)
        y[pid * ROWS + rr, cc] = yy[rr, cc]
    return y

rng = np.random.default_rng(0)
goc = (rng.standard_normal((1003, 1500)) * 3).astype(np.float32)
x = goc[:, :1000]                                             # view: stride hang 1500
ref = np.exp(x - x.max(1, keepdims=True)); ref /= ref.sum(1, keepdims=True)
buf, ROWS, BN = goc.ravel(), 4, 1024
ca = {
    "ca 3 loi":           dict(sx=1000, grid=1003 // ROWS, other=0.0),
    "chi loi 1 (grid)":   dict(sx=1500, grid=1003 // ROWS, other=-np.inf),
    "chi loi 2 (other=0)": dict(sx=1500, grid=-(-1003 // ROWS), other=0.0),
    "chi loi 3 (stride)": dict(sx=1000, grid=-(-1003 // ROWS), other=-np.inf),
    "ban sua":            dict(sx=1500, grid=-(-1003 // ROWS), other=-np.inf),
}
for ten, kw in ca.items():
    y = chay(buf, 1003, 1000, ROWS=ROWS, BLOCK_N=BN, **kw)
    sai = np.abs(y - ref).max(axis=1)
    print(f"{ten:20s}: so program {kw['grid']:4d}, hang sai (>1e-5) {int((sai > 1e-5).sum()):4d}/1003, "
          f"sai so lon nhat {sai.max():.2e}, 3 hang cuoi {sai[-3:].max():.2e}, tong hang 0 = {y[0].sum():.4f}")
```

Kết quả (đã chạy; đây là output của bản chép numpy, không phải Triton):

```text
ca 3 loi            : so program  250, hang sai (>1e-5) 1003/1003, sai so lon nhat 9.56e-01, 3 hang cuoi 3.44e-01, tong hang 0 = 0.9994
chi loi 1 (grid)    : so program  250, hang sai (>1e-5)    3/1003, sai so lon nhat 3.44e-01, 3 hang cuoi 3.44e-01, tong hang 0 = 1.0000
chi loi 2 (other=0) : so program  251, hang sai (>1e-5) 1003/1003, sai so lon nhat 2.33e-04, 3 hang cuoi 1.29e-04, tong hang 0 = 0.9994
chi loi 3 (stride)  : so program  251, hang sai (>1e-5) 1002/1003, sai so lon nhat 9.56e-01, 3 hang cuoi 5.56e-01, tong hang 0 = 1.0000
ban sua             : so program  251, hang sai (>1e-5)    0/1003, sai so lon nhat 2.98e-07, 3 hang cuoi 2.98e-08, tong hang 0 = 1.0000
```

Ba lỗi này không cái nào làm Triton báo lỗi. Bộ kiểm tốt phải có: số hàng không chia hết cho `ROWS`, số cột không phải luỹ thừa 2, một view không liền, một hàng toàn số âm.

**Khác CPU ở đâu:** `torch.softmax(x)` trên CPU nhận view và tự lo stride; numpy cũng vậy. Kernel GPU (CUDA hay Triton) chỉ thấy một con trỏ và vài số nguyên, nên mọi thông tin về hình dạng phải truyền tay, và quên thì sai im lặng.

### Bài 8 (Vừa) — Đọc bảng GB/s

Một bạn đo softmax 4096 × 4096 fp32 trên RTX 5060 và báo (số **giả định**): `sm_v0` 0,430 ms, `sm_v1` 0,395 ms, `sm_v3` 0,352 ms, `torch.softmax` 0,338 ms, và một bản "tối ưu" tự viết 0,262 ms. (a) Đổi ra GB/s theo 8 B và % trần. (b) Nếu mọi lượt đọc lại của `sm_v0` và `sm_v1` thật sự ra DRAM (16 B và 12 B), chúng phải đạt bao nhiêu GB/s? Điều đó nói gì? (c) Kết luận gì về bản "tối ưu"?

**Lời giải.**

```text
Bai 8: doc bang GIA DINH (4096 x 4096, fp32, 2^24 phan tu)
  sm_v0                    0.430 ms ->  312.1 GB/s theo 8 B =  69.7% tran
  sm_v1                    0.395 ms ->  339.8 GB/s theo 8 B =  75.8% tran
  sm_v3                    0.352 ms ->  381.3 GB/s theo 8 B =  85.1% tran
  torch.softmax            0.338 ms ->  397.1 GB/s theo 8 B =  88.6% tran
  ban 'toi uu' cua ban X   0.262 ms ->  512.3 GB/s theo 8 B = 114.3% tran
  sm_v0 neu moi luot that su ra DRAM (16 B/pt):  624.3 GB/s = 139.3%
  sm_v1 neu moi luot that su ra DRAM (12 B/pt):  509.7 GB/s = 113.8%
```

(a) Bảng trên: `sm_v3` 85%, `torch.softmax` 89%, hợp lý cho kernel bị chặn bởi bộ nhớ (Lab 3 tuần 12 cũng ở mức 70–90%).

(b) `sm_v0` sẽ phải đạt 624 GB/s = 139% trần: không thể. Vậy lượt đọc lại của nó phần lớn **không** ra DRAM mà trúng L1/L2, đúng dự đoán của Bài giảng 1. `sm_v1` cũng vậy (114%). Phần chênh 0,43 so với 0,35 ms đến từ chỗ khác: lệnh đọc L1 nhiều gấp ba, `__syncthreads()` và số lần `__expf`. Đây là phép suy luận; bằng chứng là `dram__bytes_read.sum` của Lab 5 Bước 5.

(c) 512 GB/s = 114% trần: sai. Ba nghi phạm theo thứ tự: thiếu đồng bộ khi bấm giờ; kernel không chạy hoặc chỉ chạy một phần (kiểm cột DAT và kiểm cả ma trận); dữ liệu đầu vào nằm sẵn trong L2 vì ma trận nhỏ hơn 32 MB (ở đây 64 MiB nên loại).

**Khác CPU ở đâu:** trên CPU, "byte danh nghĩa" và "byte thật qua DRAM" lệch nhau thường xuyên và không ai đo. Trên GPU, `ncu` cho bạn đếm chính xác byte qua DRAM của từng kernel, nên câu hỏi "lượt đọc lại có tốn không" trả lời được bằng số chứ không phải đoán.

### Bài 9 (Vừa) — Một hàng FlashAttention tính tay

Một query có điểm s = (1, 3, 2) với ba key, giá trị (một chiều) v = (10, 20, 30). (a) Tính trực tiếp o = Σ softmax(s)ⱼ vⱼ. (b) Tính theo kiểu FlashAttention với hai khối K, V: khối 1 là key 0, khối 2 là key 1 và 2. Giữ (m, d, o_chưa_chia); mỗi khối mới: m' = max(m, max khối), hệ số chỉnh a = e^(m − m'), d' = a·d + Σ e^(sⱼ − m'), o' = a·o + Σ e^(sⱼ − m') vⱼ. Cuối cùng chia o/d. (c) Vì sao vector o cũng phải nhân a?

**Lời giải.**

(a) p = (e⁻², 1, e⁻¹) = (0,1353; 1; 0,3679), tổng 1,5032; o = (1,353 + 20 + 11,036) / 1,5032 = 21,5470.

(b) Khối 1: m = 1, d = 1, o = 10 (o/d tạm thời 10: chỉ thấy một key). Khối 2: m' = 3, a = e⁻² = 0,1353; d = 0,1353 + 1 + 0,3679 = 1,5032; o = 0,1353 × 10 + 20 + 0,3679 × 30 = 32,3897; o/d = 21,5470. Sai số 0.

(c) o là tổng các e^(sⱼ − m) vⱼ với mốc m cũ. Khi mốc đổi sang m', mọi số hạng cũ phải nhân e^(m − m') để về cùng mốc, đúng như d. Chính dòng này cho phép FlashAttention đi qua K, V từng khối mà không bao giờ cần cả hàng điểm S cùng lúc.

Output là phần "Bai 9" ở cuối output của Bài 2.

**Khác CPU ở đâu:** trên CPU, hàng điểm T số nằm gọn trong cache nên không ai cần mẹo này. Trên GPU, ma trận S của cả batch quá lớn cho chip, và mẹo chỉnh mốc là thứ giữ S trên shared memory theo từng khối.

### Bài 10 (Khó) — Byte của attention chuẩn và FlashAttention

Attention chuẩn (eager) một lớp: đọc Q, K, V, ghi S = Q·Kᵀ, đọc S, ghi P = softmax(S), đọc P, ghi O = P·V. FlashAttention chỉ đọc Q, K, V và ghi O (bỏ qua việc đọc lại K, V theo từng khối Q, phần thường trúng L2). (a) Tính byte và cận dưới thời gian của hai bản cho: GPT tuần 10 khi train (B = 64, 6 head, T = 256, d_head = 64), fp32 và bf16; B = 1, 6 head, T = 4096, bf16; B = 1, 32 head, T = 32768, d_head = 128, bf16. (b) Chứng minh tỉ lệ byte hai bản là 1 + T / d_head. (c) Riêng ma trận S của một lớp chiếm bao nhiêu VRAM ở T = 32768? So với 8 GB của RTX 5060.

**Lời giải.**

```text
Bai 10: byte attention, mot lop, chuan (ghi S, doc S, ghi P, doc P) so voi FlashAttention
  GPT tuan 10, B=64, T=256, fp32    : Q,K,V,O     100.7 MB | S,P qua DRAM      402.7 MB | chuan >=    1.123 ms, flash >=   0.225 ms, ti le   5.0x; S rieng mot lan =     96.0 MiB
  GPT tuan 10, B=64, T=256, bf16    : Q,K,V,O      50.3 MB | S,P qua DRAM      201.3 MB | chuan >=    0.562 ms, flash >=   0.112 ms, ti le   5.0x; S rieng mot lan =     48.0 MiB
  B=1, h=6, T=4096, bf16            : Q,K,V,O      12.6 MB | S,P qua DRAM      805.3 MB | chuan >=    1.826 ms, flash >=   0.028 ms, ti le  65.0x; S rieng mot lan =    192.0 MiB
  B=1, h=32, T=32768, bf16, dh=128  : Q,K,V,O    1073.7 MB | S,P qua DRAM   274877.9 MB | chuan >=  615.964 ms, flash >=   2.397 ms, ti le 257.0x; S rieng mot lan =  65536.0 MiB
  ti le = 1 + T/dh: 5.0 65.0 257.0
```

(b) Bản Flash: 4 · B·h·T·d_head · b byte (Q, K, V, O). S và P mỗi cái B·h·T·T số, mỗi cái ghi 1 lần đọc 1 lần: 4 · B·h·T² · b. Chia: 1 + T/d_head. Với T = 256, d_head = 64: gấp 5 lần; T = 4096: 65 lần; T = 32768, d_head = 128: 257 lần. Byte của attention chuẩn tăng theo T², của Flash tăng theo T.

(c) S của một lớp ở T = 32768, 32 head, bf16 là 64 GiB, gấp 8 lần toàn bộ VRAM. Attention chuẩn không chạy được chứ không chỉ chậm; FlashAttention không bao giờ tạo S nên chỉ cần vài MB shared trên chip. Với GPT tuần 10 (T = 256) chênh lệch chỉ 5 lần byte của riêng attention, nên đổi sang SDPA ở AI tuần 11 có lợi nhưng không thay đổi cục diện; ngữ cảnh càng dài thì Flash càng quan trọng.

**Khác CPU ở đâu:** trên CPU, ma trận S của T nhỏ vừa cache, và với T lớn thì CPU quá chậm để ai bận tâm. Trên GPU, attention là chỗ đầu tiên mà số byte trung gian vượt cả VRAM, nên tối ưu byte chuyển từ "nhanh hơn" thành "chạy được hay không".

### Bài 11 (Khó) — Softmax khi decode: một hàng 151.936 số

Khi sinh văn bản với batch 1, mỗi token cần softmax một hàng logits V = 151.936 (Qwen2.5), đọc bf16, ghi xác suất fp32. (a) Cận dưới với cả 448 GB/s? (b) Kernel block/hàng chỉ có **một** block cho hàng này, chạy trên 1 SM. Với giả định đơn giản "một SM được 1/30 băng thông" (giả định bi quan; thực tế một SM thường kéo được nhiều hơn phần chia đều), thời gian khoảng bao nhiêu? (c) Đề xuất cách chia một hàng cho nhiều block, viết phép gộp, tính byte. (d) Vì sao ở decode, thời gian launch kernel có thể còn lớn hơn cả phần byte?

**Lời giải.**

```text
Bai 11: softmax mot hang logits khi decode, V = 151936 (Qwen2.5)
  byte = 911.6 KB, t >= 2.03 us voi ca 448 GB/s
  1 block (1 SM), GIA DINH 1/30 bang thong = 14.9 GB/s: t ~ 61.0 us
  chia  30 block (5065 so/block), 2 kernel: byte 1216.0 KB, t >= 2.71 us + 2 lan launch
  chia 120 block (1267 so/block), 2 kernel: byte 1217.4 KB, t >= 2.72 us + 2 lan launch
  8 hang (batch 8) mot lan: t >= 16.3 us
```

(a) 911,6 KB, cận dưới 2,03 µs.

(b) Khoảng 61 µs, gấp 30 lần cận dưới: 29 SM ngồi chơi. Hàng dài nhưng chỉ có một hàng là trường hợp mà quy tắc "mỗi hàng một block" thất bại.

(c) Chia hàng thành 120 khúc, mỗi block lo một khúc 1267 số. Kernel 1: mỗi block tính cặp (m_b, d_b) của khúc mình, ghi ra mảng 120 cặp. Kernel 2: mỗi block đọc 120 cặp, gộp bằng ⊕ ra (m, d) chung (120 cặp là 960 B, rẻ), đọc lại khúc của mình và ghi y = e^(x − m) / d. Byte khoảng 1,2 MB, cận dưới 2,7 µs cộng hai lần launch. Đây chính là ý "split-K" của FlashDecoding: chia theo chiều dài thay vì theo hàng, gộp bằng ⊕.

(d) Theo Bài giảng 2 tuần 15 (CUDA), CPU cần cỡ 8–10 µs (giả định của bài giảng đó) để xếp một kernel. Phần byte ở đây chỉ 2–3 µs, nên một token decode batch 1 thường bị chặn bởi số kernel chứ không bởi băng thông. Hai cách chữa: gộp nhiều phép vào một kernel (softmax + lấy mẫu + top-p), hoặc CUDA Graphs. Với lấy mẫu tham lam (greedy) thì còn không cần softmax: argmax của logits là đủ.

**Khác CPU ở đâu:** trên CPU, một hàng 152 nghìn số là một vòng `for` vài chục µs với một lõi, và không có "29 lõi ngồi chơi" vì bạn vốn chỉ dùng một. Trên GPU, một kernel không chia đủ việc cho 30 SM thì lãng phí 97% máy, nên với batch nhỏ phải chia ngay trong một hàng.

### Bài 12 (Khó) — Trên Mac: online softmax theo khúc và đo bằng MLX

(a) Chạy `b12_np.py`: online softmax đi qua hàng theo từng khúc K cột (giống `sm_online` của Lab 6), so với softmax thường, cho ma trận 512 × 32768. Sai số bao nhiêu? K nào nhanh nhất, vì sao K quá nhỏ hay quá lớn đều chậm? (b) Trên Mac M3, chạy `b12_mlx.py`: đo `mx.softmax` và bản viết tay ba phép cho bốn cỡ N, fp32 và bf16. Tính % của 100 GB/s. (c) Viết một câu so sánh: trần của softmax 4096 × 4096 fp32 trên M3 so với RTX 5060.

**Lời giải.**

(a) Sai số cỡ 2–3 × 10⁻⁷ cho mọi K, ngang bản thường: online không kém chính xác. Trên máy ảo, K = 4096 ngang bản thường, K = 1024 chậm hơn 1,3 lần (nhiều lần gọi numpy nhỏ, mỗi lần có chi phí cố định), K = 32768 (cả hàng một khúc) chậm 1,6 lần (mảng tạm 64 MiB không vừa cache). Trên Mac số sẽ khác, nhưng hình dạng chữ U thường giữ: khúc vừa cache là tốt nhất, giống chọn ô T ở tuần 13. Hàng cộng 1000 vẫn không ra NaN.

```python
# b12_np.py - Bai 12 (Mac hoac may bat ky): online softmax theo khuc cot bang numpy, kiem dung va bam gio
# python3 b12_np.py   (can numpy). So ms la cua may chay, khong phai GPU.
import time
import numpy as np

def softmax_thuong(x):
    m = x.max(axis=1, keepdims=True)
    e = np.exp(x - m)
    return e / e.sum(axis=1, keepdims=True)

def softmax_online_khuc(x, K):
    """Luot 1: di qua tung khuc K cot, giu (m, d) cho moi hang. Luot 2: ghi y."""
    R, C = x.shape
    m = np.full((R, 1), -np.inf, np.float32)
    d = np.zeros((R, 1), np.float32)
    for c0 in range(0, C, K):
        khuc = x[:, c0:c0 + K]
        m_moi = np.maximum(m, khuc.max(axis=1, keepdims=True))
        d = d * np.exp(m - m_moi) + np.exp(khuc - m_moi).sum(axis=1, keepdims=True)
        m = m_moi
    y = np.empty_like(x)
    for c0 in range(0, C, K):
        y[:, c0:c0 + K] = np.exp(x[:, c0:c0 + K] - m) / d
    return y

def do(f, *a, lan=7):
    f(*a)
    t = []
    for _ in range(lan):
        t0 = time.perf_counter(); f(*a); t.append(time.perf_counter() - t0)
    return np.median(t) * 1e3

rng = np.random.default_rng(0)
x = (rng.standard_normal((512, 32768)) * 4).astype(np.float32)   # 2^24 so, 64 MiB
ref = softmax_thuong(x.astype(np.float64))
print(f"thuong            : sai so {np.abs(softmax_thuong(x) - ref).max():.1e}, {do(softmax_thuong, x):7.1f} ms")
for K in (1024, 4096, 32768):
    y = softmax_online_khuc(x, K)
    print(f"online khuc K={K:5d}: sai so {np.abs(y - ref).max():.1e}, {do(softmax_online_khuc, x, K):7.1f} ms")
x[0] += 1000.0                                                     # hang 0 rat lon: van khong tran
print("hang + 1000, online K=4096: co nan?", bool(np.isnan(softmax_online_khuc(x, 4096)).any()))
```

Kết quả (đã chạy trên máy ảo dùng khi viết bài, 2 lõi; số ms trên máy bạn sẽ khác):

```text
thuong            : sai so 1.9e-07,    82.0 ms
online khuc K= 1024: sai so 2.7e-07,   109.5 ms
online khuc K= 4096: sai so 2.5e-07,    83.5 ms
online khuc K=32768: sai so 1.9e-07,   130.6 ms
hang + 1000, online K=4096: co nan? False
```

(b) `b12_mlx.py` chưa chạy (máy viết bài không có Mac). Điều cần để ý khi đọc số của bạn: phải `mx.eval` trong vùng bấm giờ vì MLX tính lười; số GB/s tính theo 8 B (fp32) hoặc 4 B (bf16) mỗi phần tử; dòng nào vượt 100 GB/s là đo sai. Nếu bản viết tay gần bằng `mx.softmax`, MLX đã tự gộp các phép; nếu chậm gấp 2–4 lần, mỗi phép là một lượt qua bộ nhớ như numpy.

```python
# b12_mlx.py - Bai 12 tren Mac M3: do mx.softmax va ban viet tay (3 phep), so voi tran 100 GB/s cua M3
# pip install mlx ; python b12_mlx.py      (CHUA CHAY: may viet bai khong co Mac; da qua py_compile)
import time
import mlx.core as mx

BW = 100e9                                   # M3 thuong (thong so Apple); M3 Pro 150, M3 Max 300/400

def tay(x):                                  # 3 phep rieng: max, exp-tong, chia (MLX co the tu gop mot phan)
    m = mx.max(x, axis=-1, keepdims=True)
    e = mx.exp(x - m)
    return e / mx.sum(e, axis=-1, keepdims=True)

def do(f, x, lan=20):
    for _ in range(3):
        mx.eval(f(x))                        # MLX tinh luoi: khong eval thi chua tinh gi
    t = []
    for _ in range(lan):
        t0 = time.perf_counter()
        mx.eval(f(x))
        t.append(time.perf_counter() - t0)
    t.sort()
    return t[len(t) // 2]

for N in (128, 1024, 4096, 32768):
    M = 2**24 // N
    for dt, b in ((mx.float32, 4), (mx.bfloat16, 2)):
        x = mx.random.normal((M, N)).astype(dt)
        tran = 2 * M * N * b / BW
        for ten, f in (("mx.softmax", lambda a: mx.softmax(a, axis=-1)), ("viet tay", tay)):
            t = do(f, x)
            print(f"N = {N:5d} {str(dt):14s} {ten:10s}: {t * 1e3:7.3f} ms, {2 * M * N * b / t / 1e9:6.1f} GB/s "
                  f"(tran {tran * 1e3:.3f} ms)")
y = mx.softmax(mx.array([[1000.0, 1001.0, 1002.0]]), axis=-1)
print("on dinh voi so lon:", y)
```

(c) Trần M3 thường: 2²⁴ × 8 B / 100 GB/s = 1,34 ms, gấp 4,5 lần 0,300 ms của RTX 5060: tỉ số đúng bằng tỉ số băng thông 448 / 100. Với phép bị chặn bởi bộ nhớ, so hai máy chỉ cần so băng thông.

**Khác CPU ở đâu:** trên Mac, CPU và GPU dùng chung bộ nhớ 100 GB/s, nên "chép sang GPU" không tốn gì, nhưng trần băng thông của softmax là như nhau cho cả hai. Trên PC, CPU dùng DDR4 còn RTX 5060 dùng GDDR7 448 GB/s riêng, nên cùng phép có hai trần khác hẳn nhau.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Softmax ra `nan` khi điểm lớn (cỡ trên 88) hoặc rất âm | Không trừ max: e¹⁰⁰⁰ = inf, e⁻¹⁰⁰⁰ = 0 | Luôn trừ max của hàng trước khi lấy e mũ (Bài giảng 1 mục 1) |
| Hàng bị mask hết ra `nan` và lan sang loss | m = −∞, d = 0, 0/0 | Kiểm `m == -INFINITY` thì ghi 0 (Bài 3) |
| Bản online `nan` ở mọi N, kể cả N chia hết | Bỏ dòng kiểm cặp rỗng trong `rescale`; lane thừa ở bước gộp thứ hai | Giữ dòng kiểm `m == -INFINITY` (Bài 3, `plan.py`) |
| Sai nhỏ ở mọi hàng chỉ khi N không chia hết khối | Ô thừa nạp 0 (CUDA) hoặc `other=0.0` (Triton) | −∞ cho phép max; 0 cho phép tổng; xem lại phép gộp đi sau (Bài 6, Bài 7) |
| Mọi hàng tổng bằng 1 nhưng giá trị sai | Max gộp bằng `__shfl_down_sync`: chỉ lane 0 có kết quả | Dùng `__shfl_xor_sync`, hoặc phát lại từ lane 0 bằng `__shfl_sync(…, 0)` (Bài 6) |
| Kết quả lúc đúng lúc sai, đổi khi chạy lại | Ghi cả ô thừa, tràn sang hàng sau | Mọi lệnh ghi phải có `c < C`; kiểm bằng `compute-sanitizer` (Bài 6) |
| Vài hàng cuối giữ rác | Grid tính bằng chia nguyên | `triton.cdiv` hoặc `(M + R - 1) / R` (Bài 7) |
| Sai lớn khi đầu vào là view hoặc `x.t()` | Kernel dùng số cột thay stride | Truyền `x.stride(0)`, hoặc `.contiguous()` (Bài 7) |
| GB/s vượt 448 | Thiếu đồng bộ, kernel không chạy, hoặc ma trận nhỏ nằm sẵn trong L2 | Kiểm DAT trước; ma trận ≥ 64 MiB; tính trần trước khi đo (Bài 1, Bài 8) |
| Hai người báo "% băng thông" không so được | Một người tính 8 B, người kia tính 16 B danh nghĩa | Thống nhất 8 B mỗi phần tử; byte thật thì đo bằng `dram__bytes_read.sum` (Bài 1, Bài 8) |
| Kernel mỗi luồng một đoạn liền chậm gấp vài lần | 32 sector mỗi lệnh warp, hiệu suất 12,5% | Giao xen kẽ, hoặc nạp `float4` có căn 16 B (Bài 4) |
| Hàng rất dài chậm dù chỉ có một hàng | Một block cho cả hàng, 29 SM ngồi chơi | Chia hàng cho nhiều block, gộp (m, d) bằng kernel thứ hai (Bài 11) |
| Attention hết VRAM ở ngữ cảnh dài | Tạo ma trận S cỡ B·h·T² | SDPA hoặc FlashAttention; không tự viết Q·Kᵀ rồi softmax (Bài 10) |
| Đo MLX ra thời gian gần 0 | Chưa `mx.eval` | `mx.eval` trong vùng bấm giờ, khởi động trước, lấy trung vị (Bài 12) |

## Câu hỏi tự kiểm tra

Mười hai câu: Câu 1–6 bám Bài giảng 1, Câu 7–10 bám Bài giảng 2, Câu 11 nối sang AI, Câu 12 bám Lab 5. Trả lời bằng lời trước (được dùng máy tính bỏ túi cho các câu có số), rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu không lặp bài tính của mục Bài tập; dòng "Nối với" chỉ mục cần đọc lại nếu trả lời sai. Mọi con số trong đáp án đã được kiểm lại bằng python; số của RTX 5060 vẫn là số lý thuyết hoặc ước lượng như trong bài giảng.

### Câu 1. Softmax có hàm mũ, một phép đắt. Vì sao nó vẫn bị chặn bởi bộ nhớ trên RTX 5060? Nếu exp đắt gấp 10 lần (tính là 10 FLOP), kết luận có đổi không?

Nối với: Bài giảng 1 mục 2.

**Đáp án mẫu.** Đếm thô 5 phép mỗi phần tử, bản fused đọc 4 B và ghi 4 B: cường độ 5 / 8 ≈ 0,62 FLOP/byte, thấp hơn điểm gãy khoảng 43 FLOP/byte gần 70 lần. Nếu exp tính là 10 FLOP thì 14 / 8 = 1,75 FLOP/byte, vẫn thấp hơn điểm gãy khoảng 25 lần. Kết luận không đổi: thời gian bằng số byte chia 448 GB/s, phép tính gần như miễn phí. Muốn softmax bị chặn bởi tính toán thì mỗi số đọc vào phải được dùng cho cỡ 340 FLOP, điều không xảy ra.

### Câu 2. Chứng minh trừ max không đổi kết quả softmax. Ngoài chuyện không tràn số, việc chọn đúng max (chứ không phải một số bất kỳ) còn cho bảo đảm gì về mẫu số?

Nối với: Bài giảng 1 mục 1.

**Đáp án mẫu.** e^(xᵢ − c) / Σ e^(xⱼ − c) = e^(−c) e^(xᵢ) / (e^(−c) Σ e^(xⱼ)): thừa số e^(−c) rút gọn, với mọi c. Chọn c = max thì mọi số mũ ≤ 0, nên mọi số hạng nằm trong (0, 1], không tràn. Thêm nữa, số hạng của phần tử lớn nhất bằng đúng e⁰ = 1, nên mẫu số luôn từ 1 đến C: không bao giờ tròn về 0, nên không có 0/0. Chọn c tuỳ ý (ví dụ trung bình) vẫn đúng về toán nhưng mất cả hai bảo đảm: hàng (−1000, …) trừ trung bình vẫn ổn, nhưng hàng có một phần tử vượt xa trung bình 89 trở lên thì tràn. Ngưỡng 88,72 là ln của số float32 lớn nhất 3,40 × 10³⁸.

### Câu 3. Trên máy ảo dùng khi viết bài, bản online chậm gấp đôi bản ba lượt. Trên RTX 5060 với ma trận 64 MiB, dự đoán ngược lại. Giải thích cả hai bằng cùng một cách nghĩ.

Nối với: Bài giảng 1 mục 2 và 3.

**Đáp án mẫu.** Cách nghĩ: thời gian là tài nguyên khan hiếm nhất. Trên CPU, hàng 16 KB nằm trong L1/L2 của lõi nên đọc lại gần như miễn phí; cái khan hiếm là phép tính, và bản online gọi `expf` nhiều hơn (mỗi lần max đổi lại phải nhân e^(m − m')), nên chậm hơn: 20,1 so với 9,8 ns mỗi phần tử. Trên GPU, cái khan hiếm là byte qua DRAM: ba lượt nối đuôi tốn 16 B, online 12 B, nên online nhanh hơn tới 1,33 lần theo trần. Nếu ba lượt nằm trong cùng block và lượt đọc lại trúng cache, lợi thế của online thu hẹp; Lab 5 Bước 5 kiểm điều đó.

### Câu 4. Phép gộp (m₁, d₁) ⊕ (m₂, d₂) có hai tính chất nào, và kernel nào trong tuần dùng mỗi tính chất? Chỉ ra một chỗ mà nếu thiếu tính chất đó thì kernel sai.

Nối với: Bài giảng 1 mục 3; Lab 5 Bước 2.

**Đáp án mẫu.** Kết hợp: (A ⊕ B) ⊕ C = A ⊕ (B ⊕ C). Giao hoán: A ⊕ B = B ⊕ A. Kết hợp cho phép mỗi luồng tự gộp các phần tử của mình rồi gộp các luồng theo cây (shuffle XOR trong warp, rồi qua shared giữa các warp) thay vì đi tuần tự; `sm_v1` và bản online của Triton dùng điều này. Giao hoán cho phép cây XOR ghép lane với lane theo thứ tự bất kỳ, và cho phép split-K của Bài 11 gộp các khúc theo thứ tự block nào xong trước. Nếu phép gộp chỉ đúng theo thứ tự (như cập nhật từng phần tử mà không có ⊕), kernel phải xử lý hàng tuần tự trong một luồng và mất hết song song. Lưu ý phép ⊕ chỉ thật sự an toàn khi có dòng kiểm cặp rỗng (−∞, 0).

### Câu 5. Vì sao kernel warp/hàng không cần `__syncthreads()` còn kernel block/hàng cần? Kernel block/hàng 256 luồng gọi nó bao nhiêu lần mỗi hàng, ở đâu?

Nối với: Bài giảng 1 mục 4.

**Đáp án mẫu.** 32 lane của một warp trao đổi qua `__shfl_xor_sync`, chạy trong thanh ghi, đồng bộ trong phạm vi warp; không cần shared nên không cần chờ cả block. Block 256 luồng là 8 warp: mỗi warp gộp xong phần mình bằng shuffle, rồi 8 kết quả phải qua shared memory, và mọi warp phải chờ nhau trước khi đọc. Với bản fused giữ hàng trong thanh ghi: một lần gộp max (ghi shared, `__syncthreads()`, đọc lại, và thường thêm một lần để phát kết quả cho mọi warp), rồi một lần nữa cho tổng. Tức 2–4 lần mỗi hàng, tuỳ cách viết. Với hàng 128 số mà một block 256 luồng, chi phí đồng bộ này lớn hơn cả việc đọc hàng, nên warp/hàng thắng.

### Câu 6. Vì sao bản fused không thể dưới 8 B mỗi phần tử? Khi nào bạn buộc phải chấp nhận 12 B, và có cách nào tránh không?

Nối với: Bài giảng 1 mục 2 và 4; Bài tập 5, 11.

**Đáp án mẫu.** Mỗi phần tử đầu vào phải được đọc ít nhất một lần (4 B) và mỗi phần tử đầu ra phải được ghi ít nhất một lần (4 B), với float32. Không có gì dưới 8 B trừ khi đổi kiểu số (bf16 vào, bf16 ra: 4 B) hoặc không ghi đầu ra (chỉ cần log-sum-exp cho loss). 12 B là khi hàng quá dài để cả block giữ trong thanh ghi: khoảng trên 32.768 số với 1024 luồng × 32 số, ví dụ hàng logits 50.257 hay 151.936. Cách tránh: gộp softmax với phép đi sau (cross-entropy chỉ cần một số mỗi hàng; lấy mẫu chỉ cần (m, d) và một lượt quét), hoặc giữ hàng trong shared của nhiều block cụm lại (phức tạp, thường không đáng).

### Câu 7. Trong Triton, `tl.program_id(0)`, `BLOCK_SIZE` và `num_warps` ứng với gì trong CUDA? Kernel softmax mỗi program một hàng với `BLOCK_SIZE = 4096`, `num_warps = 8`: mỗi luồng giữ bao nhiêu số?

Nối với: Bài giảng 2 mục 1 và 3.

**Đáp án mẫu.** `tl.program_id(0)` là `blockIdx.x`, chỉ số của program (gần như một block), không phải chỉ số luồng. `BLOCK_SIZE` là số phần tử của khối mà một program xử lý, không phải số luồng. `num_warps` mới là số luồng: 8 warp = 256 luồng. Khối 4096 số chia cho 256 luồng là 16 số mỗi luồng, giống `sm_v3` của Lab 5 với cấu hình 256 × 16. Compiler tự quyết số nào luồng nào giữ, tự xếp cho coalescing, và tự viết phần gộp qua shared.

### Câu 8. `tl.load(..., mask=mask, other=?)` trước một `tl.max` thì `other` phải là gì? Trước `tl.sum`? Trước `tl.dot`? Vì sao `other` sai không làm Triton báo lỗi?

Nối với: Bài giảng 2 mục 1 và 4; Bài tập 7.

**Đáp án mẫu.** `other` phải là phần tử trung hoà của phép gộp đi sau: −∞ cho max (max(a, −∞) = a), 0 cho tổng và cho `tl.dot` (cộng 0, nhân với 0 rồi cộng không đổi tích). Trong softmax, `other = -inf` trước max còn có lợi kép: e^(−∞ − m) = 0 nên ô thừa cũng tự trung hoà phép tổng sau đó. Triton không báo lỗi vì về mặt chương trình, `other = 0` là hợp lệ: nó chỉ là giá trị điền vào ô bị mask. Sai là về ý nghĩa, nên chỉ phép kiểm với số cột không phải luỹ thừa 2 (và hàng toàn số âm) mới bắt được.

### Câu 9. Bạn viết matmul Triton với `tl.dot` trên hai khối float32 và so với `torch.matmul` ở chế độ mặc định. Sai số cỡ 10⁻³ thay vì 10⁻⁶. Vì sao? Sửa thế nào?

Nối với: Bài giảng 2 mục 5; CUDA tuần 13 Bài giảng 2 mục 4.

**Đáp án mẫu.** Trên NVIDIA, `tl.dot` với float32 mặc định `input_precision="tf32"`: đầu vào bị làm tròn về 10 bit mantissa trước khi vào Tensor Core, như TF32 của tuần 13. Còn `torch.matmul` mặc định (`set_float32_matmul_precision("highest")`) tính FP32 đúng nghĩa. Muốn so công bằng: truyền `input_precision="ieee"` cho `tl.dot` (chậm hơn nhiều, không dùng Tensor Core), hoặc bật TF32 cho PyTorch bằng `set_float32_matmul_precision("high")` rồi so. Không phải lỗi, mà là hai bên ngầm định khác nhau.

### Câu 10. Chạy `TORCH_LOGS=output_code` với một hàm softmax tự viết bằng 5 phép PyTorch. Bạn thấy một kernel tên `triton_per_…`. Tên đó nói gì, và bạn kiểm số byte của nó bằng cách nào ngay trong code in ra?

Nối với: Bài giảng 2 mục 6.

**Đáp án mẫu.** Tiền tố `triton_per_` là "persistent reduction": cả hàng nằm trong một khối của một program, giống kernel fused của Bài giảng 2 mục 4. Khác với `triton_red_` (reduction có vòng lặp qua hàng, đọc hàng nhiều lượt) và `triton_poi_` (từng phần tử, không rút gọn). Đếm số lệnh `tl.load` trên con trỏ đầu vào (`in_ptr0`): một lệnh nghĩa là đọc 1 lần, tức 8 B mỗi phần tử; nhiều lệnh nghĩa là đọc lại, từ 12 B trở lên tuỳ L1/L2. Không compile, cùng hàm đó là 5 kernel và 32 B mỗi phần tử.

### Câu 11. Vì sao nói FlashAttention "nhanh nhờ online softmax"? Nó có làm ít phép tính hơn attention chuẩn không? Với GPT tuần 10 (T = 256, d_head = 64), nên kỳ vọng lợi bao nhiêu về byte của riêng attention?

Nối với: Bài giảng 1 mục 5; Bài tập 9, 10.

**Đáp án mẫu.** Attention chuẩn phải có cả hàng điểm S trước khi softmax, nên ghi S ra DRAM, đọc lại, ghi P, đọc lại. Online softmax với thêm vector o cho phép đi qua K, V từng khối, giữ (m, d, o) trên chip và chỉnh mốc bằng e^(m − m'). Vì vậy S và P không bao giờ ra DRAM. Số phép tính không ít hơn, thậm chí nhiều hơn một chút (thêm phép chỉnh mốc; bản train còn tính lại S ở backward). Nó nhanh vì byte: tỉ lệ byte là 1 + T/d_head. Với T = 256, d_head = 64 là 5 lần cho riêng attention, cận dưới 0,56 ms còn 0,11 ms (bf16, B = 64, một lớp). Ở T = 4096 tỉ lệ thành 65 lần, và ở ngữ cảnh rất dài thì S còn không vừa VRAM.

### Câu 12. Ở Lab 5 Bước 5, `dram__bytes_read.sum` của `sm_v0` ở N = 4096 ra khoảng 67 MB, không phải 201 MB. Điều đó chứng minh gì? Vì sao bước này phải chạy với cache bị xoá trước mỗi lần đo, và nếu `sm_v0` vẫn chậm hơn `sm_v3` thì phần chênh đến từ đâu?

Nối với: Lab 5 Bước 5; Bài giảng 1 mục 2.

**Đáp án mẫu.** 67 MB ≈ 64 MiB nghĩa là ma trận chỉ được đọc từ DRAM đúng một lần: lượt 2 và 3 của `sm_v0` trúng L1 hoặc L2, đúng dự đoán của Bài giảng 1 (6 block × 16 KB = 96 KB mỗi SM, vừa L1). 201 MB mới là "ba lượt đều ra DRAM". Cache phải xoá trước mỗi lần đo (mặc định của `ncu`, `--cache-control all`) để mọi lần trúng cache đếm được là do chính kernel đọc lại dữ liệu nó vừa đọc, không phải do lần chạy trước để lại. Nếu byte DRAM như nhau mà `sm_v0` vẫn chậm hơn, phần chênh nằm ở phía trong chip: số lệnh đọc L1 gấp ba, thêm `__syncthreads()` giữa các lượt, và gọi `__expf` hai lần cho mỗi phần tử (một ở lượt tổng, một ở lượt ghi). Đó là thời gian SM bận chứ không phải DRAM bận.

## Nguồn đọc thêm

Các link dưới đây đã được mở khi viết hai bài giảng (ngày 4–6/11/2026) hoặc khi viết mục này (19/11/2026). Mỗi dòng ghi nên đọc phần nào và dùng cho câu nào.

- [Milakov, Gimelshein — Online normalizer calculation for softmax (arXiv 1805.02867)](https://arxiv.org/abs/1805.02867): đọc thuật toán 1 (ba lượt), 3 (online) và phần đếm truy cập bộ nhớ (4 so với 3 mỗi phần tử). Đây là nguồn gốc của phép gộp (m, d) (Câu 3, 4).
- [Dao, Fu, Ermon, Rudra, Ré — FlashAttention (arXiv 2205.14135)](https://arxiv.org/abs/2205.14135): đọc phần phân rã softmax theo khối và Theorem 2 về số lần truy cập HBM. Đặt cạnh `flash_demo.py` và Bài tập 9 (Câu 11).
- [Tri Dao — FlashAttention-2 (arXiv 2307.08691)](https://arxiv.org/abs/2307.08691): đọc phần tóm tắt và phần thuật toán: bớt phép tính ngoài matmul, chia việc thêm theo chiều dài chuỗi. Tóm tắt báo nhanh khoảng 2 lần so với bản đầu và đạt 50–73% đỉnh FLOP/s của A100 (Câu 11; Bài tập 11).
- [Triton — Fused Softmax tutorial](https://triton-lang.org/main/getting-started/tutorials/02-fused-softmax.html): đọc phần đếm 5MN + 2M lần đọc và 3MN + 2M lần ghi của bản viết từng phép (so với MN đọc, MN ghi của bản fused), rồi kernel persistent. So kernel đó với `sm_rows` của Lab 6 (Câu 7, 8).
- [Triton — Vector Addition tutorial](https://triton-lang.org/main/getting-started/tutorials/01-vector-add.html) và [Matrix Multiplication tutorial](https://triton-lang.org/main/getting-started/tutorials/03-matrix-multiplication.html): đọc theo thứ tự; tutorial matmul có `GROUP_SIZE_M` và danh sách `triton.Config` (Câu 7, 9).
- [triton-lang/triton](https://github.com/triton-lang/triton): `python/triton/language/core.py` (`tl.load`, `tl.dot`, `input_precision`), `python/triton/testing.py` (`do_bench` xoá L2), `third_party/nvidia/backend/compiler.py` (`num_warps = 4`, `num_stages = 3`). Đọc bằng tìm kiếm theo tên hàm (Câu 8, 9).
- [Sasha Rush và cộng sự — Triton Puzzles](https://github.com/srush/Triton-Puzzles): các câu đố Triton chạy bằng interpreter, không cần GPU. Làm nửa đầu sau Bài giảng 2; trên Mac chạy trong container Linux như mục 7 (Câu 7, 8).
- [CUDA Math API — Single Precision Intrinsics](https://docs.nvidia.com/cuda/cuda-math-api/cuda_math_api/group__CUDA__MATH__INTRINSIC__SINGLE.html): mô tả `__expf` và sai số của nó so với `expf` (Câu 12).
- [Apple — MacBook Pro (14-inch, M3, Nov 2023) Tech Specs](https://support.apple.com/en-az/117735): dòng "100GB/s memory bandwidth" dùng cho trần của Bài tập 12.
