# CUDA tuần 13 — Nhân ma trận

## Tổng quan tuần 13

Tuần này bạn nhân hai ma trận float 4096 × 4096 (137,4 GFLOP mỗi lần) bằng năm kernel tự viết, một kernel Tensor Core và cuBLAS, rồi đo mỗi bản đạt bao nhiêu phần trăm đỉnh FP32 19,2 TFLOP/s của RTX 5060. Kết luận cần tự thấy bằng số của mình: matmul chỉ bị chặn bởi sức tính khi mỗi số đọc vào được dùng lại nhiều lần trong chip. Trên CPU, cache làm hộ phần lớn việc dùng lại đó; trên GPU, bạn tự viết nó bằng shared memory và thanh ghi.

### Mục tiêu đầu ra

Cuối tuần, bạn làm được:

1. **Đếm trước khi đo.** Tính số FLOP (2N³) và số byte VRAM của bản naive, tiled và register tiling. Nói được vì sao 4096³ FP32 mất ít nhất 7,16 ms, và vì sao một dòng FP32 nhanh hơn số đó là đo sai (hoặc cuBLAS đã dùng TF32).
2. **Coalescing trong matmul.** Giải thích vì sao chỉ đổi `threadIdx.x` từ hàng sang cột (v0 → v1) làm số sector mỗi bước k của một warp giảm từ 33 xuống 5. Boehm đo được chênh 6,4 lần trên RTX A6000.
3. **Tiling bằng shared.** Viết vòng lặp qua các ô với hai `__syncthreads()`, nói mỗi cái chặn lỗi gì, và chọn T theo dung lượng shared, số luồng mỗi block và occupancy.
4. **Biết vì sao bản tiled vẫn chậm.** Mỗi FMA cần 2 lệnh đọc shared, tức 0,25 FLOP/byte shared, trong khi cần 2. Vì vậy trần của bản tiled chỉ khoảng 2,4 TFLOP/s (ước lượng).
5. **Register tiling.** Cho mỗi luồng tính ô 8 × 8 của C trong thanh ghi và nạp bằng `float4`. Giải thích được vì sao occupancy 33% vẫn đủ nhanh (song song trong một luồng, ILP), và kiểm `0 bytes spill` bằng `-Xptxas -v`.
6. **Tensor Core và cuBLAS.** Viết kernel WMMA bf16 trên ô 16 × 16 và biết sai số của nó cỡ 10⁻³. Gọi `cublasSgemm` đúng với ma trận lưu theo hàng (truyền `dB` trước `dA`).
7. **Đọc `ncu`.** Chỉ ra bản nào bị chặn bởi DRAM, bản nào bị chặn bởi SM, và số lệnh đọc shared có khớp dự đoán của python không.

### Vì sao matmul là trung tâm của AI

Gần như mọi FLOP của transformer là matmul. Ví dụ ở Bài giảng 1 mục 7 (GPT 13,9 triệu tham số, khi train): các lớp Linear tốn khoảng 83,3 triệu FLOP mỗi token, attention (Q·Kᵀ và P·V) khoảng 7,08 triệu, tổng matmul khoảng 90,4 triệu. Phần còn lại (LayerNorm, GELU, softmax, residual) được ước lượng thô cỡ nửa triệu, dưới 1%. Model càng lớn thì tỉ lệ matmul càng cao.

Vì vậy tốc độ train gần bằng tốc độ matmul. MFU ở AI tuần 11 chính là câu hỏi này: model dùng được bao nhiêu phần trăm sức tính đỉnh của GPU. `peak_matmul.py` của AI tuần 11 đo cuBLAS bf16 bằng 2n³ / t. Với n = 4096, tử số là 137 GFLOP, đúng bằng phép tính của tuần này. Đỉnh Tensor Core bf16 dense của RTX 5060 lấy là **khoảng 38,4 TFLOP/s, ước lượng** (gấp đôi FP32; NVIDIA không công bố số này cho 5060). Vì vậy mọi % MFU chia cho 38,4 cũng chỉ là ước lượng. Tuần này đo xem kernel tự viết đuổi được bao nhiêu phần trăm của đích đó.

### GPU khác CPU ở bài toán này

Số CPU dưới đây đo trên máy ảo dùng khi viết bài, không phải Ryzen 5 4600G; số trên máy bạn sẽ khác. Số GPU của RTX 5060 đều là ước lượng, chưa đo.

| Vấn đề | Trên CPU | Trên GPU (RTX 5060) |
| --- | --- | --- |
| Đọc liền nhau | Do một luồng theo thời gian. Bản i-j-k đọc B theo cột; đổi sang i-k-j nhanh 4–7 lần (sandbox: 0,50–0,71 lên 2,3–3,8 GFLOP/s) | Do 32 luồng trong cùng một lệnh. Mỗi luồng đọc B theo cột vẫn ổn, miễn là các luồng cạnh nhau đọc các ô cạnh nhau (33 so với 5 sector) |
| Dùng lại dữ liệu | Blocking cho L1/L2, cache tự giữ dữ liệu | Tự chép ô vào shared, đồng bộ bằng hai `__syncthreads()` mỗi pha |
| Giữ ô C gần bộ tính | 16 thanh ghi ymm (AVX2), cố định. Micro-kernel 4 × 16 đạt 24–26 GFLOP/s, so với 2,7–3,0 của i-k-j | Tối đa 255 thanh ghi mỗi luồng, lấy từ chung 65.536 thanh ghi của SM. Thêm thanh ghi cho ô C thì bớt warp: 128 thanh ghi, block 256 còn 33% occupancy |
| Đơn vị tính chuyên dụng | FMA vector 8 float | Tensor Core nhân ô 16 × 16 bf16, đỉnh ước lượng gấp đôi FP32 |
| Thư viện làm mốc | OpenBLAS qua numpy: 117,8 GFLOP/s với 1 luồng, 236,8 với 2 luồng | cuBLAS: kỳ vọng khoảng 11,5–16 TFLOP/s FP32 (ước lượng của Lab 4) |
| Thứ tự lưu ma trận | C và numpy lưu theo hàng | cuBLAS lưu theo cột: phải đổi chỗ A và B khi gọi |

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| Viết kernel, tính chỉ số luồng, `cudaMalloc`/`cudaMemcpy` | CUDA tuần 11, Bài giảng 2 | Mọi file `.cu` của tuần |
| `cuda_check.h` (`CUDA_CHECK`, `CUDA_CHECK_LAUNCH`), đo bằng `cudaEvent`, lấy trung vị | CUDA tuần 11; Lab 3 tuần 12 | Chép vào `lab4/`; Lab 4 Bước 3–4 |
| Coalescing, sector 32 byte | CUDA tuần 12, Bài giảng 1 mục 2 | Bài giảng 1 mục 3; v0 và v1 của Lab 4 |
| Shared memory, 32 bank, cột đệm, `__syncthreads()` | CUDA tuần 12, Bài giảng 1 mục 3 (`transpose.cu`) | Bài giảng 1 mục 4; v2–v4 và `PAD` của Lab 4 |
| Occupancy theo bốn giới hạn, `cudaOccupancyMaxActiveBlocksPerMultiprocessor`, `-Xptxas -v` | CUDA tuần 12, Bài giảng 1 mục 5 (`occupancy.cu`) | Bài giảng 1 mục 5; Bài giảng 2 mục 2 |
| Roofline, điểm gãy FP32 khoảng 43 FLOP/byte, matmul naive I = 0,25 và tiled I = T/4 | CUDA tuần 12, Bài giảng 1 mục 6 | Bài giảng 1 mục 6; Bài giảng 2 mục 1 |
| Nsight Compute (`ncu`) | CUDA tuần 12, Bài giảng 1 mục 7 | Lab 4 Bước 5 |
| OpenMP `parallel for`; clang + libomp trên Mac | CUDA tuần 11, Lab 1–2 | `matmul_cpu.c` của Lab 4 |
| MFU, `peak_matmul.py` | AI tuần 11 | Bài giảng 1 mục 1 và 6 |
| bf16 và sai số của nó | Không cần học trước | Lab 4 Bước 2 phần (4) tính sẵn; Bài giảng 2 giải thích |

### Lịch hai buổi

Giờ là ước lượng: buổi 1 khoảng 2,5 giờ, buổi 2 khoảng 5,5 giờ. Buổi 2 dài, nên tách thành hai ngày: Bài giảng 2 một ngày, Lab 4 và bài tập ngày sau.

| Buổi | Giờ | Việc | Máy | Sản phẩm |
| --- | --- | --- | --- | --- |
| 1 | 0:00–1:00 | Bài giảng 1 mục 1–3: đếm FLOP và byte, kernel naive, coalescing. Làm tay các "Ví dụ tính tay" trước khi đọc lời giải | Mac hoặc PC | Số FLOP, byte và số sector của v0, v1 tính bằng tay |
| 1 | 1:00–2:30 | Bài giảng 1 mục 4–7: tiling, chọn T, roofline, liên hệ AI. Chạy `tile_sim.py`, `matmul_cpu_demo.c`, `roof13.py`, rồi biên dịch và chạy `matmul_demo.cu` của Bài giảng 1 | Python và C trên Mac; `.cu` trên PC | Bảng dự đoán so với số đo cho bốn bản của `matmul_demo.cu` |
| 2 | 0:00–2:00 | Bài giảng 2: register tiling, nạp vector hoá, Tensor Core và WMMA, cuBLAS, đo GFLOP/s, liên hệ PyTorch. Chạy `rt_sim.py`, `mk_cpu.c`, `align.py`, `prec.py`, `colmajor.py`, `bench_cpu.py`; trên PC chạy `bg2.cu` và `mm_torch.py` | Python và C trên Mac; `.cu` trên PC | Số thanh ghi và spill từ `-Xptxas -v`; GFLOP/s của từng bản |
| 2 | 2:00–4:30 | Lab 4 Bước 0–5 (khoảng 150 phút): bản CPU, mô phỏng python, `matmul.cu` của lab, điền bảng, đo bằng `ncu` | PC (Mac: Bước 1–2) | Bảng Bước 4 điền đủ, trả lời các câu hỏi ở Bước 4–5 |
| 2 | 4:30–5:30 | Bài tập có lời giải, câu hỏi tự kiểm tra | Bất kỳ | Đáp án tự làm, đã so với lời giải |

### Các khối trong tab

| Khối | Nội dung | Bạn làm gì |
| --- | --- | --- |
| Tổng quan (khối này) | Mục tiêu, kiến thức cần có, lịch, kết quả nộp, chuẩn bị máy | Đọc, chuẩn bị máy, tạo thư mục riêng cho từng bộ file |
| Bài giảng 1 | 7 mục: đếm FLOP và byte, kernel naive, coalescing, tiling bằng shared, chọn T, roofline, liên hệ AI. File `matmul_demo.cu`, `matmul_cpu_demo.c`, `tile_sim.py`, `roof13.py` | Tính tay trước, chạy python và C để có dự đoán, rồi chạy `matmul_demo.cu` trên PC và so |
| Bài giảng 2 | 7 mục: register tiling, nạp vector hoá, Tensor Core và WMMA, cuBLAS, đo GFLOP/s, liên hệ PyTorch. File `bg2.cu`, `rt_sim.py`, `mk_cpu.c`, `align.py`, `prec.py`, `colmajor.py`, `bench_cpu.py`, `mm_torch.py` | Như Bài giảng 1; kiểm `0 bytes spill` và thứ tự tham số cuBLAS |
| Lab 4 | Bước 0 môi trường; Bước 1 bản CPU; Bước 2 mô phỏng chỉ số bằng python; Bước 3 bản GPU `matmul.cu`; Bước 4 điền bảng; Bước 5 `ncu`. Sau đó: Kết quả kỳ vọng, Nếu bị kẹt, Tiêu chí đạt | Làm theo thứ tự trong `lab4/`, chép số thật vào bảng, đối chiếu với Kết quả kỳ vọng |
| Bài tập có lời giải và lỗi thường gặp | Bài tập từ dễ đến khó | Tự làm trước, rồi mới mở lời giải |
| Câu hỏi tự kiểm tra | Câu hỏi có đáp án, nguồn đọc thêm | Trả lời không nhìn bài; câu nào sai thì đọc lại mục tương ứng |

### Kết quả nộp và tiêu chí đạt

Nộp:

- Thư mục `lab4/` (`matmul.cu`, `matmul_cpu.c`, `matmul_sim.py`, `cuda_check.h`) và output thật của `./matmul 512`, `./matmul` (N = 4096), `./matmul_cpu 1024`, `python3 matmul_sim.py`.
- Bảng Bước 4 điền đủ, gồm bốn cột `ncu` của Bước 5.
- Câu trả lời cho 7 câu ở Bước 4 và 4 câu ở Bước 5, bằng số của mình.
- Chỉ có Mac: nộp Bước 1–2 (bốn dòng của `matmul_cpu` và output của `matmul_sim.py`).

Tiêu chí đạt, giống bảng cuối Lab 4:

| Tiêu chí | Đạt khi |
| --- | --- |
| Các bản đúng | Dòng kiểm cuBLAS bằng CPU và v0–v3 (có làm thì cả v4, WMMA) in DAT với N = 512 và N = 4096. Mac: bốn dòng `matmul_cpu` và ba dòng "moi o C ghi dung 1 lan: CO" của `matmul_sim.py` khớp Bước 1–2 |
| Hiểu layout cuBLAS | Giải thích được vì sao `cublasSgemm(..., dB, N, dA, N, ...)` cho ra đúng C theo hàng, và viết được lời gọi cho C (M × N) = A (M × K) · B (K × N) |
| Đo đúng cách | Bảng Bước 4 dùng trung vị từ số tự đo, không dòng FP32 nào dưới 7,16 ms, và ghi rõ đỉnh bf16 38,4 TFLOP/s là ước lượng |
| Tốc độ | v3 (hoặc v4) đạt từ 35% của 19,2 TFLOP/s trở lên, tức từ 6,7 TFLOP/s. Nếu thấp hơn, nêu được nguyên nhân bằng số `ncu` |
| Đọc ncu | Bốn cột `ncu` đã điền; chỉ ra được bản cuối cùng còn bị chặn bởi bộ nhớ, bản đầu tiên bị chặn bởi SM, và số lệnh đọc shared có khớp dự đoán python không |
| Hiểu kết luận | Trả lời được 7 câu ở Bước 4 và 4 câu ở Bước 5 bằng số của mình |

### Chuẩn bị máy

**PC (RTX 5060, `sm_120`):**

- CUDA Toolkit 12.8 trở lên (12.8 là bản đầu hỗ trợ `sm_120`; nên dùng 13.x), driver ≥ 570 cho 12.8 hoặc ≥ 580 cho 13.x. Kiểm bằng `nvcc --version` và `nvidia-smi`.
- cuBLAS (`cublas_v2.h`, `libcublas`), `mma.h` và `cuda_bf16.h` đi kèm sẵn CUDA Toolkit. Nhớ `-lcublas` khi biên dịch (thiếu thì linker báo `undefined reference to cublasSgemm_v2`); trên Windows thêm `cublas.lib` nếu linker báo thiếu.
- Biên dịch với `-arch=sm_120 -lineinfo`. **Không** thêm `--use_fast_math` hay `-ffast-math`, vì lab so sai số giữa các bản.
- Nsight Compute (`ncu`) đã cài và chạy được từ tuần 12.
- `matmul.cu` của Lab 4 cần khoảng 320 MiB VRAM và 300 MiB RAM.

**Mac M3:** không có CUDA. Chạy python (cần numpy) và C. `matmul_cpu.c` biên dịch bằng clang + libomp như Lab 1 tuần 11. Trên Mac chỉ làm Lab 4 Bước 1–2; phần `.cu` và `ncu` làm trên PC.

Trạng thái code: mọi file `.cu` của tuần **chưa biên dịch bằng nvcc**, chỉ mới qua kiểm cú pháp bằng clang 18 (`sm_90`, header giả); riêng `bg2.cu` của Bài giảng 2 đã kiểm thêm với header thật của CUDA 12.0. Code C và python đã chạy thật trên máy ảo dùng khi viết bài; số đo tốc độ trên máy bạn sẽ khác. Lần biên dịch thật đầu tiên là trên máy bạn, nên lỗi biên dịch là chuyện có thể xảy ra; xem bảng "Nếu bị kẹt" của Lab 4.

### Cảnh báo: hai bộ file dễ nhầm

File C và CUDA của Bài giảng 1 tên `matmul_demo.cu` và `matmul_cpu_demo.c`; Lab 4 dùng `matmul.cu` và `matmul_cpu.c` với nội dung khác. Mỗi bộ để trong thư mục riêng, ví dụ `bg1/`, `bg2/` và `lab4/` đặt cạnh `tuan11/` (lệnh của Lab 4 Bước 0 chép `../tuan11/cuda_check.h`).

| Loại file | Ở Bài giảng 1 hoặc 2 | Ở `lab4/` |
| --- | --- | --- |
| File CUDA chính | Bài giảng 1, `matmul_demo.cu`: bốn phiên bản minh hoạ (naive hai cách gán `threadIdx.x`, tiled), kiểm 64 ô ngẫu nhiên bằng CPU | `matmul.cu`: kernel `mm_v0` … `mm_v4`, `mm_wmma` và cuBLAS, kiểm mọi bản với cuBLAS, đo bằng trung vị |
| File C | Bài giảng 1, `matmul_cpu_demo.c`: naive i-j-k, đổi thứ tự i-k-j và blocked, một luồng. Bài giảng 2: `mk_cpu.c` | `matmul_cpu.c` (Bước 1): bốn bản naive, đổi vòng, chia khối, OpenMP |
| File python | Bài giảng 1: `tile_sim.py`, `roof13.py`. Bài giảng 2: `rt_sim.py`, `align.py`, `prec.py`, `colmajor.py`, `bench_cpu.py`, `mm_torch.py` | `matmul_sim.py` (Bước 2) |
| File khác | Bài giảng 2: `bg2.cu` (kernel `mm_regtile`, `mm_wmma_bf16`, `to_bf16` và ba lời gọi cuBLAS) | `cuda_check.h` chép từ tuần 11 |

Tên kernel cũng khác: Bài giảng 1 dùng tên như `mm_naive_colx`, `mm_tiled`; Lab 4 dùng `mm_v0` … `mm_v4`, `mm_wmma`. Khi `ncu --kernel-name` không bắt được kernel nào, việc đầu tiên là kiểm bạn đang chạy file của bộ nào.

## Bài giảng 1 — Nhân ma trận: từ naive đến tiling

Mục tiêu: viết ba phiên bản kernel nhân ma trận và **đếm** được mỗi phiên bản đọc VRAM bao nhiêu byte trước khi đo. Tuần 12 đã dạy coalescing, bank conflict, occupancy, roofline, và đã đặt sẵn matmul naive (I = 0,25) và tiled (I = T/4) lên roofline. Bài này không dạy lại các công cụ đó. Nó dùng chúng trên một kernel thật: chỉ số row/col, hai cách gán `threadIdx.x`, vòng lặp qua các ô với hai `__syncthreads()`, và cách chọn T. Mỗi mục có đoạn **Khác CPU ở đâu**, so với blocking cho cache L1/L2 và thư viện BLAS.

Ghi chú về code: như tuần 12, file `matmul_demo.cu` **chưa biên dịch bằng nvcc** (sandbox không có GPU, không có nvcc). Phần host và phần device đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall -Wextra` và `--cuda-device-only` (clang 18) với header giả khai báo các hàm CUDA Runtime và `__syncthreads`, không lỗi, không cảnh báo. Clang 18 chưa biết `sm_120`, nên phía device được kiểm với `--cuda-gpu-arch=sm_90`; trên PC vẫn biên dịch bằng `-arch=sm_120`. File dùng `cuda_check.h` (macro `CUDA_CHECK`, `CUDA_CHECK_LAUNCH`) của tuần 11. Code C (gcc 13.3) và python (numpy 2.5) đã chạy thật trên máy sandbox (máy ảo dùng khi viết bài; số trên máy bạn sẽ khác). Mọi số GFLOP/s của CPU dưới đây là **số sandbox**, không phải của Ryzen 5 4600G. Số GPU đo thật duy nhất trong bài là của Simon Boehm, đo trên **RTX A6000**, không phải RTX 5060.

Ký hiệu: C (M × N) = A (M × K) · B (K × N), float32, lưu theo hàng (row-major): A\[i\]\[k\] nằm ở ô thứ i·K + k của mảng. Ví dụ chính dùng M = N = K = 4096.

### 1. Bài toán C = A·B: đếm FLOP và byte trước khi viết code

**Vì sao cần:** bạn cần biết đích trước khi chạy. Nếu không biết matmul 4096 "nên" mất bao nhiêu mili giây, bạn không biết 1 giây là tệ hay tốt, và không biết nên dừng tối ưu ở đâu.

**Trực giác:** mỗi ô C\[i\]\[j\] là tích vô hướng của hàng i của A với cột j của B: K phép nhân và K phép cộng. Có M·N ô như vậy. Dữ liệu thì ít hơn nhiều: chỉ M·K + K·N + M·N số. Mỗi số của A được dùng N lần (cho mọi cột của B), mỗi số của B được dùng M lần. Matmul là phép "dùng lại" nhiều nhất bạn sẽ gặp. Cả bài này là chuyện làm sao cho lần dùng lại đó xảy ra bên trong chip, thay vì đọc lại từ VRAM.

**Ví dụ tính tay** (M = N = K = 4096, float32):

1. FLOP = 2 · 4096³ = 2 · 68.719.476.736 = 137.438.953.472 ≈ **137 GFLOP**.
2. Byte tối thiểu: đọc A, đọc B, ghi C, mỗi ma trận 4096² × 4 B = 64 MiB = 67,1 MB. Tổng 3 × 67,1 ≈ **201 MB**.
3. I lý tưởng = 137,4 × 10⁹ / 201 × 10⁶ ≈ **683 FLOP/byte** (= N/6, như tuần 11), vượt xa điểm gãy 43.
4. Thời gian tối thiểu trên RTX 5060: phần tính 137,4 GFLOP / 19,2 TFLOP/s ≈ **7,2 ms**; phần đọc ghi 201 MB / 448 GB/s ≈ 0,45 ms. Đích của bài là 7,2 ms với CUDA core FP32, giới hạn bởi tính toán.
5. Nhưng 201 MB chỉ đúng khi mỗi số được đọc từ VRAM **đúng một lần**. A và B cộng lại 128 MiB, gấp 4 lần L2 32 MB, nên chip không thể tự giữ hết. I thực tế do cách viết kernel quyết định, và đó là nội dung các mục sau.

Simon Boehm làm cùng phép đếm cho ma trận 4092² trong bài [How to Optimize a CUDA Matmul Kernel for cuBLAS-like Performance](https://gwern.net/doc/www/siboehm.com/d4b3e9d6de0655f490fe6369f4d004936248a833.html) (bản lưu của siboehm.com trên gwern.net) và ra cùng cỡ số: khoảng 137 GFLOP, đọc tối thiểu khoảng 201 MB, cộng ghi C thành khoảng 268 MB.

**Công thức:**

```latex
\text{FLOP} = 2MNK, \qquad \text{byte}_{\min} = 4\,(MK + KN + MN), \qquad I_{\text{lý tưởng}} = \frac{2MNK}{4\,(MK + KN + MN)} \;\overset{M=N=K}{=}\; \frac{N}{6}
```

**Code:** phần (2) của `tile_sim.py` (mục 4) in đúng các số này: `4096^3: 2N^3 = 137.4 GFLOP, toi thieu doc A, B + ghi C = 201 MB`.

**Khác CPU ở đâu:** phép đếm giống hệt; khác ở chỗ ai lo việc "dùng lại". Trên CPU, cache phần cứng tự giữ những số vừa dùng, và thư viện BLAS (OpenBLAS, MKL) chia ma trận thành khối vừa L1/L2 để mỗi số được kéo từ RAM ít lần nhất. Trên sandbox, numpy (gọi OpenBLAS 0.3.34) nhân hai ma trận 2048 × 2048 float32 đạt **149 GFLOP/s** trên 2 lõi, còn vòng lặp ba tầng tự viết chỉ đạt khoảng 0,5 GFLOP/s (mục 2). Khoảng cách 300 lần đó chính là bài toán của tuần này, nhìn từ phía CPU.

**Liên hệ AI:** `peak_matmul.py` ở AI tuần 11 chính là phép đo này cho bf16: lấy 2n³ chia cho thời gian. Với n = 4096, tử số là đúng 137 GFLOP ở trên. Con số TFLOPS nó in ra là điểm cuối mà các kernel tự viết trong tuần này đuổi theo.

### 2. Kernel naive: mỗi luồng một ô C

**Vì sao cần:** đây là bản đúng đơn giản nhất. Nó là chuẩn để kiểm kết quả của mọi bản nhanh hơn, và là điểm xuất phát để đếm byte.

**Trực giác:** lưới luồng phủ lên C như phủ lên một tấm ảnh ở tuần 11. Luồng (row, col) tính C\[row\]\[col\] bằng một vòng lặp theo k. Không luồng nào hợp tác với luồng nào: mỗi luồng tự đọc cả hàng row của A và cả cột col của B.

Chỉ số, với block 32 × 32 luồng và grid (N/32) × (N/32) = 128 × 128 = 16.384 block:

```text
col = blockIdx.x * blockDim.x + threadIdx.x      // x chạy theo cột
row = blockIdx.y * blockDim.y + threadIdx.y      // y chạy theo hàng
C[row][col] = Σ_k A[row*N + k] * B[k*N + col]
```

Ví dụ: block (bx = 2, by = 1), luồng (tx = 5, ty = 3) có col = 2 · 32 + 5 = 69, row = 1 · 32 + 3 = 35. Luồng này tính C\[35\]\[69\]: nó đọc A ở các ô 35 · 4096 + k và B ở các ô k · 4096 + 69, với k từ 0 đến 4095, rồi ghi một số vào ô 35 · 4096 + 69 của C.

**Ví dụ tính tay** (đếm số đọc global, coi như cache không giữ được gì):

1. Một luồng: 4096 vòng, mỗi vòng đọc 1 float của A và 1 float của B. Tổng 2K = 8.192 float = 32 KiB, cho 2K = 8.192 FLOP. I = 8.192 / 32.768 = **0,25 FLOP/byte**.
2. Cả kernel: 4096² luồng × 32 KiB = 2 · 4096³ · 4 B ≈ **550 GB**, gấp khoảng 2.730 lần mức tối thiểu 201 MB của mục 1.
3. Thời gian ≥ 550 GB / 448 GB/s ≈ **1,23 s**, trần 112 GFLOP/s, đúng điểm "matmul naive" trên roofline tuần 12.
4. Mỗi số A\[i\]\[k\] bị đọc N = 4096 lần, mỗi luồng của hàng i một lần. [CUDA C++ Programming Guide](https://cese.ewi.tudelft.nl/computer-engineering/docs/CUDA_Cpp_Programming_Guide-Subset2-printout.pdf) (bản 12.5, mục Shared Memory, bản in của TU Delft) nói đúng điều này về kernel không dùng shared: "A is therefore read B.width times from global memory and B is read A.height times".

550 GB là **cận trên** của số byte, và 1,23 s là cận dưới của thời gian nếu cache không giúp gì. Trên máy thật, L1 và L2 giữ lại một phần, nên số byte DRAM thật thấp hơn. Thấp hơn bao nhiêu thì phải đo bằng `ncu` (mục 7 tuần 12); mục 6 cho thấy cache giúp nhiều hơn bạn nghĩ.

**Công thức:**

```latex
\text{byte}_{\text{naive}} = 4 \cdot 2MNK, \qquad I_{\text{naive}} = \frac{2MNK}{8MNK} = \frac{1}{4}\ \text{FLOP/byte}, \qquad \frac{\text{byte}_{\text{naive}}}{\text{byte}_{\min}} \overset{M=N=K}{=} \frac{2N}{3}
```

**Code** (kernel naive trong `matmul_demo.cu`, file đầy đủ ở mục 4):

```cpp
// (2) Naive, gan DUNG: threadIdx.x chay theo COT cua C.
__global__ void mm_naive_colx(const float* A, const float* B, float* C, int N) {
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < N && col < N) {                      // N khong chia het cho 32 thi le phai bo qua
        float sum = 0.0f;
        for (int k = 0; k < N; k++) sum += A[(size_t)row * N + k] * B[(size_t)k * N + col];
        C[(size_t)row * N + col] = sum;
    }
}
// goi: dim3 block(32, 32), grid((N + 31) / 32, (N + 31) / 32);
//      mm_naive_colx<<<grid, block>>>(dA, dB, dC, N);
```

`(size_t)row * N` cần thiết: 4096 · 4096 = 16.777.216 vẫn vừa `int`, nhưng với N = 50.000 thì row · N vượt 2³¹ và tràn số âm.

**Khác CPU ở đâu:** bản naive trên CPU là ba vòng `for` i-j-k, và vòng trong cùng đọc B\[k\]\[j\] theo cột: mỗi bước nhảy N float, mỗi lần kéo về một cache line 64 B mới để dùng 4 B. Trên sandbox (`matmul_cpu_demo.c` ở mục 4, `gcc -O2`, N = 1024), bản i-j-k đạt **0,50–0,71 GFLOP/s**. Chỉ đổi thứ tự vòng thành i-k-j (cùng số phép tính, vòng trong đọc B và C theo hàng) là lên **2,3–3,8 GFLOP/s** qua năm lần chạy, tức nhanh 4–7 lần (máy ảo dùng chung nên dao động). Trên CPU, "đọc cột B" là lỗi của một luồng theo thời gian. Trên GPU, mỗi luồng của `mm_naive_colx` cũng đọc B theo cột, mà vẫn ổn, vì điều quan trọng là 32 luồng cạnh nhau đọc gì trong cùng một lệnh (mục 3).

**Liên hệ AI:** kernel naive giống hệt việc viết `nn.Linear` bằng ba vòng `for`. PyTorch không bao giờ làm thế: `x @ W` trên GPU gọi thư viện cuBLAS. Viết bản naive là để có chuẩn so sánh, và để hiểu việc cuBLAS phải làm thêm, không phải để dùng.

### 3. Coalescing: threadIdx.x đi theo cột hay theo hàng

**Vì sao cần:** vẫn kernel naive đó, chỉ đổi hai dòng gán chỉ số. Simon Boehm đo trên RTX A6000 (ma trận 4092²): bản gán sai đạt **309,0 GFLOP/s**, bản gán đúng đạt **1.986,5 GFLOP/s**, nhanh 6,4 lần; thông lượng bộ nhớ global tăng từ khoảng 15 GB/s lên khoảng 110 GB/s ([bài của Boehm](https://gwern.net/doc/www/siboehm.com/d4b3e9d6de0655f490fe6369f4d004936248a833.html)). Đây là bài học coalescing của tuần 12 áp vào một kernel thật, và là lỗi rất dễ mắc vì cả hai bản đều cho kết quả đúng.

**Trực giác:** một warp là 32 luồng có `threadIdx.x` liền nhau (cùng `threadIdx.y`, khi `blockDim.x` = 32). Câu hỏi duy nhất là: 32 luồng đó có cùng row hay cùng col?

- **Cách A, x = hàng:** row = bx · 32 + tx, col = by · 32 + ty. Một warp = 32 hàng khác nhau, cùng một cột. Đây là cách "tự nhiên" nếu bạn nghĩ x là chỉ số đầu tiên, C\[x\]\[y\], và là bản "naive" của Boehm.
- **Cách B, x = cột:** như mục 2. Một warp = cùng một hàng, 32 cột liền nhau. Tuần 11 đã dặn "x là cột": với ma trận lưu theo hàng, cột là chỉ số đi liền nhau trong bộ nhớ.

**Ví dụ tính tay** (N = 4096, một warp ở bước k, đếm sector 32 B như tuần 12):

1. **Cách A**, đọc A\[row\]\[k\]: 32 hàng khác nhau, địa chỉ cách nhau 4096 · 4 B = 16 KiB, nên mỗi luồng một sector: **32 sector**. Đọc B\[k\]\[col\]: cả warp cùng một địa chỉ, phát chung: **1 sector**. Tổng 33 sector = 1.056 B cho 32 phép FMA = 64 FLOP.
2. **Cách B**, đọc A\[row\]\[k\]: cùng một địa chỉ, phát chung: **1 sector**. Đọc B\[k\]\[col … col + 31\]: 32 float liền nhau, thẳng hàng: **4 sector**. Tổng 5 sector = 160 B cho cùng 64 FLOP.
3. Tỉ lệ 33 / 5 = **6,6 lần** số sector. Boehm đo 6,4 lần về tốc độ trên A6000. Hai số gần nhau, nhưng đừng coi đó là chứng minh: ở cách A, sector chứa A\[row\]\[k\] cũng chứa A\[row\]\[k+1 … k+7\], nên 7 bước sau có thể trúng L1 nếu sector chưa bị đẩy ra. Con số thật phụ thuộc vào L1.
4. I tính theo byte đi qua L1: cách A là 64 / 1.056 ≈ 0,06 FLOP/byte; cách B là 64 / 160 = **0,4 FLOP/byte**, cao hơn con số 0,25 "mỗi luồng" của mục 2 vì số A được phát chung cho cả warp.
5. Ghi C: cách A tốn 32 sector, cách B tốn 4 sector, nhưng mỗi luồng chỉ ghi một lần sau 4096 vòng đọc, nên không đáng kể.

**Công thức** (sector mỗi warp mỗi bước k, float 4 B):

```latex
S_{\text{A: x = hàng}} = \underbrace{32}_{A[\text{row}][k]} + \underbrace{1}_{B[k][\text{col}]} = 33, \qquad S_{\text{B: x = cột}} = \underbrace{1}_{A[\text{row}][k]} + \underbrace{\tfrac{32 \cdot 4}{32}}_{B[k][\text{col}]} = 5
```

**Code 1** (CUDA, hai kernel trong `matmul_demo.cu` chỉ khác nhau hai dòng đầu):

```cpp
// (1) Naive, gan SAI: threadIdx.x chay theo HANG cua C.
//     32 luong mot warp = 32 hang khac nhau -> A[row*N + k] cach nhau N float: 32 sector moi lenh.
__global__ void mm_naive_rowx(const float* A, const float* B, float* C, int N) {
    int row = blockIdx.x * blockDim.x + threadIdx.x;
    int col = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < N && col < N) {
        float sum = 0.0f;
        for (int k = 0; k < N; k++) sum += A[(size_t)row * N + k] * B[(size_t)k * N + col];
        C[(size_t)row * N + col] = sum;
    }
}
// (2) mm_naive_colx (muc 2): col = blockIdx.x * blockDim.x + threadIdx.x;
//                             row = blockIdx.y * blockDim.y + threadIdx.y;   phan con lai giong het
```

**Code 2** (python, phần (3) của `tile_sim.py` ở mục 4, đếm sector bằng địa chỉ thật). Kết quả thật:

```text
naive x = hang: doc A 32 sector, doc B  1 sector -> 33 sector = 1056 B cho 64 FLOP
naive x = cot : doc A  1 sector, doc B  4 sector ->  5 sector =  160 B cho 64 FLOP
```

Chưa chạy trên GPU thật. Dự đoán trước khi chạy `matmul_demo.cu` trên RTX 5060: bản x = hàng chậm hơn bản x = cột vài lần, cỡ như 6,4 lần của A6000; cả hai đều in "so o sai (64 o kiem): 0". Ghi số của bạn cạnh dự đoán.

**Khác CPU ở đâu:** ở cách B, mỗi luồng GPU vẫn đọc B theo cột (k tăng thì địa chỉ nhảy N float), đúng cái đã làm bản i-j-k trên CPU chậm 4–7 lần. Trên GPU điều đó không sao, vì trong cùng một lệnh, 32 luồng đọc 32 cột liền nhau của cùng hàng k. "Liền nhau" tính theo chiều luồng, không theo chiều vòng lặp. Vì vậy một kernel GPU tốt có thể trông giống code CPU tệ, và ngược lại: cách A trông đẹp (mỗi luồng đọc A theo hàng, liền nhau theo thời gian) nhưng là bản chậm. Trên CPU, BLAS lo việc này bằng cách chép (pack) khối của B thành dải liền nhau trước khi nhân; trên GPU, bạn lo bằng cách gán chỉ số.

**Liên hệ AI:** hàm GEMM của cuBLAS nhận cờ "ma trận đã chuyển vị" (`transa`, `transb`), nên `x @ W.t()` trong PyTorch không cần `.contiguous()` trước: thư viện tự chọn cách gán chỉ số sao cho warp đọc liền nhau. Kernel tự viết (như kernel fuse bằng Triton hay CUDA) thì không có sẵn điều đó, và gán sai chiều x là mất ngay vài lần tốc độ.

### 4. Tiling bằng shared memory

**Vì sao cần:** bản x = cột đã coalesced, nhưng mỗi số của A và B vẫn bị yêu cầu 4096 lần từ global, và có được giữ ở L1/L2 hay không là do may rủi. Các luồng trong một block cần chung rất nhiều số: 32 luồng cùng hàng cần cùng hàng A, 32 luồng cùng cột cần cùng cột B. Mục 3 tuần 12 đã cho công cụ: chép một ô vào shared bằng lần đọc coalesced, rồi cả block dùng chung. Tuần 12 cũng đã tính sẵn I = T/4; mục này viết kernel và giải thích từng chỉ số.

**Trực giác:** block T × T luồng tính một ô C cỡ T × T. Ô đó cần T hàng của A (một dải T × K) và T cột của B (một dải K × T). Cắt mỗi dải thành K/T miếng vuông T × T. Mỗi **pha**: cả block chép một miếng A và một miếng B vào shared (mỗi luồng chép đúng 1 số của mỗi miếng), chờ nhau, nhân T bước lấy số từ shared, chờ nhau, rồi sang miếng tiếp. Giống một tổ T² người cùng làm bài: thay vì mỗi người tự chạy lên thư viện lấy sách, cả tổ photo một chương để giữa bàn, đọc xong thì cùng đổi chương.

Chỉ số của luồng (tx, ty) trong block (bx, by), ở pha bắt đầu tại cột p của A (p = 0, T, 2T, …):

```text
row = by*T + ty,  col = bx*T + tx                 // o C ma luong nay tinh
As[ty][tx] = A[row][p + tx]                       // luong (tx, ty) chep 1 so cua mieng A
Bs[ty][tx] = B[p + ty][col]                       // ... va 1 so cua mieng B
sum += As[ty][k] * Bs[k][tx],  k = 0..T-1         // = A[row][p+k] * B[p+k][col]
```

Dòng cuối là điểm mấu chốt: As\[ty\]\[k\] là số mà luồng (k, ty) đã chép, tức A\[row\]\[p + k\]; Bs\[k\]\[tx\] là số mà luồng (tx, k) đã chép, tức B\[p + k\]\[col\]. Gộp mọi pha, k chạy đủ từ 0 đến K − 1, đúng tổng của bản naive. Mỗi luồng chép 1 số nhưng dùng 2T số do luồng khác chép.

Ví dụ nhỏ (T = 4, N = 8): block (bx = 1, by = 0), luồng (tx = 2, ty = 3) tính C\[3\]\[6\]. Pha p = 0: nó chép A\[3\]\[2\] vào As\[3\]\[2\] và B\[3\]\[6\] vào Bs\[3\]\[2\], rồi cộng A\[3\]\[0..3\] · B\[0..3\]\[6\]. Pha p = 4: nó chép A\[3\]\[6\] và B\[7\]\[6\] vào cùng hai ô đó, rồi cộng A\[3\]\[4..7\] · B\[4..7\]\[6\]. Hai pha, 8 số hạng, đủ cho C\[3\]\[6\].

Hai `__syncthreads()` làm hai việc khác nhau. Chú thích của [Programming Guide](https://cese.ewi.tudelft.nl/computer-engineering/docs/CUDA_Cpp_Programming_Guide-Subset2-printout.pdf) (ví dụ `MatMulKernel`, `BLOCK_SIZE` 16) nói rõ:

- **(a) sau khi chép**: "Synchronize to make sure the sub-matrices are loaded before starting the computation". Thiếu nó, luồng nhanh đọc As\[ty\]\[k\] khi luồng (k, ty) chưa ghi xong.
- **(b) sau khi nhân**: "Synchronize to make sure that the preceding computation is done before loading two new sub-matrices of A and B in the next iteration". Thiếu nó, luồng nhanh sang pha sau và ghi đè As trong khi luồng chậm còn đọc số của pha cũ. Lỗi này khó thấy vì nó chỉ sai thỉnh thoảng.

**Ví dụ tính tay** (số lần đọc global):

1. Mỗi pha, block đọc 2T² float từ global. Có K/T pha, nên mỗi block đọc 2T·K float. Có (M/T)(N/T) block, nên cả kernel đọc 2MNK/T float: **ít hơn bản naive đúng T lần**.
2. N = 4096, T = 32: 550 GB / 32 = **17,2 GB**, thời gian ≥ 17,2 / 448 ≈ **38,3 ms**. T = 16: 34,4 GB, ≥ 76,7 ms. I = T/4 = 8 và 4, khớp roofline tuần 12.
3. Mỗi số A\[i\]\[k\] giờ được đọc N/T = 128 lần thay vì 4096 lần. Programming Guide: "A is only read (B.width / block\_size) times from global memory and B is read (A.height / block\_size) times".
4. Nạp có coalesced không? T = 32: một warp là một hàng ty với tx = 0..31, đọc A\[row\]\[p .. p+31\] là 32 float liền nhau = 4 sector, và B\[p+ty\]\[bx·32 .. bx·32+31\] cũng 4 sector. T = 16: một warp là hai hàng × 16 cột, mỗi nửa 16 float = 64 B = 2 sector, tổng vẫn 4 sector. Cả hai đạt 100% hiệu suất sector, vì `tx` chạy theo cột.

**Có bank conflict khi đọc As, Bs không?** Không, và không cần cột đệm 33 như bài chuyển vị. Đếm theo quy tắc tuần 12 (float thứ i nằm ở bank i mod 32):

1. Ghi As\[ty\]\[tx\] (T = 32): warp ghi 32 ô liền nhau của hàng ty, 32 bank khác nhau, **1 lượt**.
2. Đọc As\[ty\]\[k\]: cả warp cùng ty, cùng k, tức cùng một địa chỉ: phát chung, **1 lượt**.
3. Đọc Bs\[k\]\[tx\]: 32 ô liền nhau của hàng k, **1 lượt**.
4. T = 16: warp gồm hàng ty và ty + 1. As\[ty\]\[k\] và As\[ty+1\]\[k\] là hai địa chỉ cách nhau 16 float, rơi vào hai bank khác nhau, mỗi địa chỉ phát chung cho 16 luồng: 1 lượt. Bs\[k\]\[tx\] với tx = 0..15: hai nửa warp đọc cùng 16 địa chỉ: 1 lượt.

Khác với chuyển vị: ở đó warp đọc một **cột** của tile với 32 địa chỉ khác nhau cùng bank. Ở đây không ai đọc cột: As được đọc theo kiểu phát chung, Bs theo hàng. Phần (4) của `tile_sim.py` dưới đây đếm lại và ra 1 lượt cho cả 6 trường hợp.

**Công thức:**

```latex
\text{số pha} = \frac{K}{T}, \qquad \text{byte}_{\text{tiled}} = 4 \cdot \frac{2MNK}{T}, \qquad I_{\text{tiled}} = \frac{2MNK}{8MNK/T} = \frac{T}{4}, \qquad \text{shared/block} = 2T^2 \cdot 4\ \text{byte}
```

**Code 1** (CUDA, `matmul_demo.cu` đầy đủ: cả bốn phiên bản, đo bằng `cudaEvent`, kiểm 64 ô ngẫu nhiên bằng double trên CPU; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang):

```cpp
// matmul_demo.cu — C = A·B, float32, hang-chinh (row-major), N x N
// 3 phien ban: naive (x = hang), naive (x = cot, coalesced), tiled bang shared memory
// nvcc -O3 -arch=sm_120 matmul_demo.cu -o matmul_demo   |   ./matmul_demo
#include "cuda_check.h"

// (1) Naive, gan SAI: threadIdx.x chay theo HANG cua C.
//     32 luong mot warp = 32 hang khac nhau -> A[row*N + k] cach nhau N float: 32 sector moi lenh.
__global__ void mm_naive_rowx(const float* A, const float* B, float* C, int N) {
    int row = blockIdx.x * blockDim.x + threadIdx.x;
    int col = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < N && col < N) {
        float sum = 0.0f;
        for (int k = 0; k < N; k++) sum += A[(size_t)row * N + k] * B[(size_t)k * N + col];
        C[(size_t)row * N + col] = sum;
    }
}

// (2) Naive, gan DUNG: threadIdx.x chay theo COT cua C.
//     Ca warp chung 1 hang -> A[row*N + k] la 1 dia chi (broadcast), B[k*N + col] la 32 float lien nhau (4 sector).
__global__ void mm_naive_colx(const float* A, const float* B, float* C, int N) {
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < N && col < N) {
        float sum = 0.0f;
        for (int k = 0; k < N; k++) sum += A[(size_t)row * N + k] * B[(size_t)k * N + col];
        C[(size_t)row * N + col] = sum;
    }
}

// (3) Tiled: block T x T luong tinh mot o T x T cua C.
//     Moi pha p: ca block nap o A[by*T.., p*T..] va o B[p*T.., bx*T..] vao shared (moi luong 1 phan tu moi o),
//     dong bo, nhan T buoc tu shared, dong bo lai roi moi nap o tiep theo.
template <int T>
__global__ void mm_tiled(const float* A, const float* B, float* C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int col = blockIdx.x * T + tx;              // tx chay theo cot -> nap va ghi deu coalesced
    int row = blockIdx.y * T + ty;
    float sum = 0.0f;
    for (int p = 0; p < N; p += T) {            // N / T pha
        As[ty][tx] = (row < N && p + tx < N) ? A[(size_t)row * N + (p + tx)] : 0.0f;
        Bs[ty][tx] = (p + ty < N && col < N) ? B[(size_t)(p + ty) * N + col] : 0.0f;
        __syncthreads();                        // (a) ca hai o da nam du trong shared
        for (int k = 0; k < T; k++) sum += As[ty][k] * Bs[k][tx];
        __syncthreads();                        // (b) moi luong dung xong o cu moi duoc ghi de
    }
    if (row < N && col < N) C[(size_t)row * N + col] = sum;
}

typedef void (*Kernel)(const float*, const float*, float*, int);

static float time_kernel(Kernel k, const float* dA, const float* dB, float* dC, int N, dim3 grid, dim3 block) {
    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    k<<<grid, block>>>(dA, dB, dC, N);                       // warm-up
    CUDA_CHECK_LAUNCH();
    const int R = 5;
    CUDA_CHECK(cudaEventRecord(a));
    for (int r = 0; r < R; r++) k<<<grid, block>>>(dA, dB, dC, N);
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaEventSynchronize(b));
    CUDA_CHECK_LAUNCH();
    float ms; CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    return ms / R;
}

// Kiem 64 o C ngau nhien bang double tren CPU (kiem ca 16,7 trieu o thi CPU mat hang gio)
static int check(const float* A, const float* B, const float* C, int N) {
    int sai = 0;
    unsigned s = 12345;
    for (int t = 0; t < 64; t++) {
        s = s * 1103515245u + 12345u; int i = (s >> 8) % N;
        s = s * 1103515245u + 12345u; int j = (s >> 8) % N;
        double ref = 0.0;
        for (int k = 0; k < N; k++) ref += (double)A[(size_t)i * N + k] * B[(size_t)k * N + j];
        double err = C[(size_t)i * N + j] - ref;
        if (err < 0) err = -err;
        if (err > 1e-3 * (ref < 0 ? -ref : ref) + 1e-3) sai++;
    }
    return sai;
}

int main() {
    const int N = 4096;
    const size_t bytes = (size_t)N * N * sizeof(float);       // 64 MiB moi ma tran
    float* hA = (float*)malloc(bytes);
    float* hB = (float*)malloc(bytes);
    float* hC = (float*)malloc(bytes);
    for (size_t i = 0; i < (size_t)N * N; i++) {
        hA[i] = (float)((i * 7) % 11) / 11.0f - 0.5f;          // so nho, de kiem sai so
        hB[i] = (float)((i * 5) % 13) / 13.0f - 0.5f;
    }
    float *dA, *dB, *dC;
    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));
    CUDA_CHECK(cudaMemcpy(dA, hA, bytes, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaMemcpy(dB, hB, bytes, cudaMemcpyHostToDevice));

    const double flop = 2.0 * N * N * N;                       // 2N^3 = 137,4 GFLOP
    dim3 b32(32, 32), g32((N + 31) / 32, (N + 31) / 32);
    dim3 b16(16, 16), g16((N + 15) / 16, (N + 15) / 16);
    const char* ten[4] = {"naive x = hang", "naive x = cot", "tiled T = 16", "tiled T = 32"};
    Kernel ks[4] = {mm_naive_rowx, mm_naive_colx, mm_tiled<16>, mm_tiled<32>};
    dim3 gs[4] = {g32, g32, g16, g32}, bs[4] = {b32, b32, b16, b32};
    for (int v = 0; v < 4; v++) {
        float ms = time_kernel(ks[v], dA, dB, dC, N, gs[v], bs[v]);
        CUDA_CHECK(cudaMemcpy(hC, dC, bytes, cudaMemcpyDeviceToHost));
        printf("%-16s: %8.2f ms -> %7.1f GFLOP/s | so o sai (64 o kiem): %d\n",
               ten[v], ms, flop / (ms / 1e3) / 1e9, check(hA, hB, hC, N));
    }
    CUDA_CHECK(cudaFree(dA)); CUDA_CHECK(cudaFree(dB)); CUDA_CHECK(cudaFree(dC));
    free(hA); free(hB); free(hC);
    return 0;
}
```

Chưa chạy trên GPU thật. Chương trình cần khoảng 192 MiB RAM và 192 MiB VRAM. Dự đoán trước khi chạy: thứ tự từ chậm đến nhanh là naive x = hàng, naive x = cột, tiled; tiled T = 32 không chắc nhanh hơn T = 16 (mục 5). Boehm đo trên A6000 bản shared memory với ô 32 đạt **2.980,3 GFLOP/s** trong bảng kết quả, chỉ gấp 1,5 lần bản coalesced; trong phần phân tích, ông ghi khoảng 2.200 GFLOP/s và giải thích mức tăng nhỏ là vì bản coalesced đã có tỉ lệ trúng L1 cao. Tiling đảm bảo sự dùng lại mà trước đó L1 chỉ làm được một phần.

**Code 2** (python + numpy, `tile_sim.py`: chạy "kernel" tiled từng luồng một trên ma trận nhỏ và kiểm bằng `A @ B`, rồi đếm byte, sector, bank và occupancy cho các mục 1–5):

```python
# tile_sim.py — mo phong kernel tiled bang python: chi so, so lan doc global, sector, bank, occupancy
# Chay: python3 tile_sim.py   (can numpy)
import time
import numpy as np

# ---------- (1) Chay "kernel" tiled tung luong mot, kiem bang numpy ----------
def tiled_matmul(A, B, T):
    M, K = A.shape
    _, N = B.shape
    C = np.zeros((M, N), dtype=np.float64)
    loads = 0                                         # so float doc tu global
    for by in range((M + T - 1) // T):               # moi (by, bx) la mot block
        for bx in range((N + T - 1) // T):
            acc = np.zeros((T, T))                    # acc[ty][tx] = bien sum cua tung luong
            for p in range(0, K, T):                  # cac pha
                As = np.zeros((T, T)); Bs = np.zeros((T, T))
                for ty in range(T):                   # moi luong nap 1 phan tu cua moi o
                    for tx in range(T):
                        row, col = by * T + ty, bx * T + tx
                        if row < M and p + tx < K: As[ty, tx] = A[row, p + tx]; loads += 1
                        if p + ty < K and col < N: Bs[ty, tx] = B[p + ty, col]; loads += 1
                # __syncthreads()
                for ty in range(T):
                    for tx in range(T):
                        for k in range(T):
                            acc[ty, tx] += As[ty, k] * Bs[k, tx]
                # __syncthreads()
            for ty in range(T):
                for tx in range(T):
                    row, col = by * T + ty, bx * T + tx
                    if row < M and col < N: C[row, col] = acc[ty, tx]
    return C, loads

rng = np.random.default_rng(0)
for (M, K, N, T) in [(8, 8, 8, 4), (10, 7, 9, 4), (32, 32, 32, 8)]:
    A, B = rng.standard_normal((M, K)), rng.standard_normal((K, N))
    C, loads = tiled_matmul(A, B, T)
    print(f"M={M:2d} K={K:2d} N={N:2d} T={T}: sai lech so voi A@B = {np.abs(C - A @ B).max():.1e}, "
          f"doc global tiled = {loads:5d}, naive = 2MNK = {2 * M * N * K:6d}, ti le = {2 * M * N * K / loads:.2f}")

# ---------- (2) So lan doc global cho 4096^3 ----------
n = 4096
naive = 2 * n**3 * 4                                  # byte: moi o C doc 2K float
print(f"\n4096^3: 2N^3 = {2 * n**3 / 1e9:.1f} GFLOP, toi thieu doc A, B + ghi C = {3 * n * n * 4 / 1e6:.0f} MB")
print(f"naive : {naive / 1e9:6.1f} GB tu global -> I = 0.25, t >= {naive / 448e9 * 1e3:7.1f} ms o 448 GB/s")
for T in (8, 16, 32):
    b = naive / T
    print(f"T = {T:2d}: {b / 1e9:6.1f} GB tu global -> I = {T / 4:4.1f}, t >= {b / 448e9 * 1e3:7.1f} ms")

# ---------- (3) Sector moi warp moi buoc k (naive), N = 4096, block 32 x 32 ----------
def sectors(addrs):                                   # so sector 32 B khac nhau
    return len({a // 32 for a in addrs})
k = 5
for ten, rows, cols in [("x = hang", range(32), [0] * 32), ("x = cot ", [0] * 32, range(32))]:
    a = sectors([(r * n + k) * 4 for r in rows])
    b = sectors([(k * n + c) * 4 for c in cols])
    print(f"naive {ten}: doc A {a:2d} sector, doc B {b:2d} sector -> {a + b:2d} sector = {(a + b) * 32:4d} B cho 64 FLOP")

# ---------- (4) Bank conflict trong kernel tiled ----------
def ways(idx):                                        # so luot = so dia chi khac nhau nhieu nhat trong 1 bank
    by_bank = {}
    for i in idx: by_bank.setdefault(i % 32, set()).add(i)
    return max(len(s) for s in by_bank.values())
for T in (16, 32):
    warp = [(t // T, t % T) for t in range(32)]       # (ty, tx) cua 32 luong dau tien trong block
    kk = 3
    print(f"T = {T}: ghi As[ty][tx] {ways([ty * T + tx for ty, tx in warp])} luot | "
          f"doc As[ty][k] {ways([ty * T + kk for ty, tx in warp])} luot | "
          f"doc Bs[k][tx] {ways([kk * T + tx for ty, tx in warp])} luot")

# ---------- (5) Occupancy theo T (RTX 5060: 48 warp, 32 block, 64K thanh ghi, 100 KB shared/SM) ----------
for T, reg in [(8, 32), (16, 32), (16, 48), (32, 32)]:
    thr = T * T
    if thr > 1024:
        print(f"T = {T}: {thr} luong/block > 1024 -> khong chay"); continue
    w = (thr + 31) // 32
    sh = 2 * T * T * 4
    lim = {"warp": 48 // w, "block": 32, "thanh ghi": 65536 // (reg * thr), "shared": int(100 * 1024 // (sh + 1024))}
    nb = min(lim.values())
    ten = min(lim, key=lim.get)
    print(f"T = {T:2d}, {reg} thanh ghi: {thr:4d} luong, shared {sh / 1024:4.1f} KB/block -> {nb:2d} block/SM "
          f"= {nb * w:2d} warp = {100 * nb * w / 48:3.0f}% (chan boi {ten})")
print("T = 64: 4096 luong/block > 1024 -> khong chay")

# ---------- (6) BLAS tren CPU sandbox (numpy) ----------
for m in (1024, 2048):
    X = rng.standard_normal((m, m), dtype=np.float32); Y = rng.standard_normal((m, m), dtype=np.float32)
    X @ Y
    ts = []
    for _ in range(5):
        t0 = time.perf_counter(); X @ Y; ts.append(time.perf_counter() - t0)
    t = sorted(ts)[2]
    print(f"numpy (BLAS) {m}: {t * 1e3:7.1f} ms -> {2 * m**3 / t / 1e9:6.1f} GFLOP/s")
```

Kết quả thật trên sandbox (dòng numpy là số sandbox, các dòng khác chỉ là số học nên máy nào cũng in giống vậy):

```text
M= 8 K= 8 N= 8 T=4: sai lech so voi A@B = 1.8e-15, doc global tiled =   256, naive = 2MNK =   1024, ti le = 4.00
M=10 K= 7 N= 9 T=4: sai lech so voi A@B = 1.8e-15, doc global tiled =   399, naive = 2MNK =   1260, ti le = 3.16
M=32 K=32 N=32 T=8: sai lech so voi A@B = 4.4e-15, doc global tiled =  8192, naive = 2MNK =  65536, ti le = 8.00

4096^3: 2N^3 = 137.4 GFLOP, toi thieu doc A, B + ghi C = 201 MB
naive :  549.8 GB tu global -> I = 0.25, t >=  1227.1 ms o 448 GB/s
T =  8:   68.7 GB tu global -> I =  2.0, t >=   153.4 ms
T = 16:   34.4 GB tu global -> I =  4.0, t >=    76.7 ms
T = 32:   17.2 GB tu global -> I =  8.0, t >=    38.3 ms
naive x = hang: doc A 32 sector, doc B  1 sector -> 33 sector = 1056 B cho 64 FLOP
naive x = cot : doc A  1 sector, doc B  4 sector ->  5 sector =  160 B cho 64 FLOP
T = 16: ghi As[ty][tx] 1 luot | doc As[ty][k] 1 luot | doc Bs[k][tx] 1 luot
T = 32: ghi As[ty][tx] 1 luot | doc As[ty][k] 1 luot | doc Bs[k][tx] 1 luot
T =  8, 32 thanh ghi:   64 luong, shared  0.5 KB/block -> 24 block/SM = 48 warp = 100% (chan boi warp)
T = 16, 32 thanh ghi:  256 luong, shared  2.0 KB/block ->  6 block/SM = 48 warp = 100% (chan boi warp)
T = 16, 48 thanh ghi:  256 luong, shared  2.0 KB/block ->  5 block/SM = 40 warp =  83% (chan boi thanh ghi)
T = 32, 32 thanh ghi: 1024 luong, shared  8.0 KB/block ->  1 block/SM = 32 warp =  67% (chan boi warp)
T = 64: 4096 luong/block > 1024 -> khong chay
numpy (BLAS) 1024:    14.8 ms ->  144.9 GFLOP/s
numpy (BLAS) 2048:   115.2 ms ->  149.1 GFLOP/s
```

Đọc kết quả: ba phép nhân đều khớp `A @ B` tới sai số làm tròn, nên chỉ số row, col, p + tx, p + ty đúng, kể cả khi M, K, N không chia hết cho T. Tỉ lệ đọc global là đúng T khi chia hết (4,00 và 8,00); trường hợp 10 × 7 × 9 chỉ 3,16 vì ô ở rìa bị thiếu, phần thiếu được điền 0 mà không đọc, nhưng phép tính vẫn tốn như ô đầy.

**Khác CPU ở đâu:** trên CPU, cùng ý tưởng tên là **blocking cho cache**: chia ma trận thành ô BS × BS sao cho ba ô đang dùng (của A, B, C) nằm gọn trong L1 hoặc L2. Khác biệt là không ai phải chép: cache tự giữ ô đó vì nó vừa được dùng. Không có `__syncthreads()`, vì chỉ một luồng đọc và ghi. Trên GPU, shared là bộ nhớ bạn tự quản lý: tự chép vào, tự đồng bộ, tự chọn khi nào ghi đè.

**Code 3** (C, `matmul_cpu_demo.c`: naive i-j-k, đổi thứ tự i-k-j và blocked, một luồng):

```c
// matmul_cpu_demo.c — C = A·B tren CPU, 1 luong: naive (i-j-k), doi thu tu (i-k-j), blocked cho cache
// gcc -O2 matmul_cpu_demo.c -o matmul_cpu_demo -lm   |   ./matmul_cpu_demo 1024   (./matmul_cpu_demo 2048 x: bo ban naive)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

// (1) naive i-j-k: vong trong cung doc B[k][j] theo COT -> nhay N float moi buoc, moi lan mot cache line moi
static void mm_ijk(const float* A, const float* B, float* C, int N) {
    for (int i = 0; i < N; i++)
        for (int j = 0; j < N; j++) {
            float s = 0.0f;
            for (int k = 0; k < N; k++) s += A[(size_t)i * N + k] * B[(size_t)k * N + j];
            C[(size_t)i * N + j] = s;
        }
}

// (2) i-k-j: cung phep tinh, vong trong doc B[k][..] va C[i][..] theo HANG -> lien tiep (o -O3 compiler vector hoa duoc)
static void mm_ikj(const float* A, const float* B, float* C, int N) {
    memset(C, 0, (size_t)N * N * sizeof(float));
    for (int i = 0; i < N; i++)
        for (int k = 0; k < N; k++) {
            float a = A[(size_t)i * N + k];
            for (int j = 0; j < N; j++) C[(size_t)i * N + j] += a * B[(size_t)k * N + j];
        }
}

// (3) blocked: chia thanh o BS x BS. Ba o (A, B, C) cung nam trong cache trong luc nhan,
//     giong het y tuong o shared memory tren GPU, chi khac la phan cung (cache) tu giu, khong phai ban chep.
static void mm_blocked(const float* A, const float* B, float* C, int N, int BS) {
    memset(C, 0, (size_t)N * N * sizeof(float));
    for (int ii = 0; ii < N; ii += BS)
        for (int kk = 0; kk < N; kk += BS)
            for (int jj = 0; jj < N; jj += BS) {
                int ie = ii + BS < N ? ii + BS : N, ke = kk + BS < N ? kk + BS : N, je = jj + BS < N ? jj + BS : N;
                for (int i = ii; i < ie; i++)
                    for (int k = kk; k < ke; k++) {
                        float a = A[(size_t)i * N + k];
                        float* c = C + (size_t)i * N;            // con tro rieng: compiler de vector hoa vong j
                        const float* b = B + (size_t)k * N;
                        for (int j = jj; j < je; j++) c[j] += a * b[j];
                    }
            }
}

static double maxdiff(const float* X, const float* Y, size_t n) {
    double m = 0; for (size_t i = 0; i < n; i++) { double d = fabs((double)X[i] - Y[i]); if (d > m) m = d; } return m;
}

int main(int argc, char** argv) {
    int N = argc > 1 ? atoi(argv[1]) : 1024;
    int skip_naive = argc > 2;                                   // ./matmul_cpu_demo 2048 x -> bo qua ban naive (qua lau)
    size_t n = (size_t)N * N;
    float *A = malloc(n * 4), *B = malloc(n * 4), *C0 = malloc(n * 4), *C1 = malloc(n * 4);
    srand(1);
    for (size_t i = 0; i < n; i++) { A[i] = rand() / (float)RAND_MAX - 0.5f; B[i] = rand() / (float)RAND_MAX - 0.5f; }
    double flop = 2.0 * N * N * N, t;
    printf("N = %d, 2N^3 = %.2f GFLOP, moi ma tran %.1f MiB\n", N, flop / 1e9, n * 4 / 1048576.0);

    t = now(); mm_ikj(A, B, C0, N); t = now() - t;               // ket qua tham chieu
    printf("i-k-j (doi thu tu)   : %7.3f s -> %6.2f GFLOP/s\n", t, flop / t / 1e9);
    if (!skip_naive) {
        t = now(); mm_ijk(A, B, C1, N); t = now() - t;
        printf("i-j-k (naive)        : %7.3f s -> %6.2f GFLOP/s | lech %.1e\n", t, flop / t / 1e9, maxdiff(C0, C1, n));
    }
    int bss[3] = {32, 64, 128};
    for (int b = 0; b < 3; b++) {
        t = now(); mm_blocked(A, B, C1, N, bss[b]); t = now() - t;
        printf("blocked BS = %3d     : %7.3f s -> %6.2f GFLOP/s | lech %.1e | 3 o = %3d KiB\n",
               bss[b], t, flop / t / 1e9, maxdiff(C0, C1, n), 3 * bss[b] * bss[b] * 4 / 1024);
    }
    free(A); free(B); free(C0); free(C1);
    return 0;
}
```

Kết quả thật trên sandbox (số sandbox: máy ảo dùng chung khi viết bài, số trên máy bạn sẽ khác, một lần chạy; các lần khác lệch tới khoảng 30%):

```text
== gcc -O2
N = 1024, 2N^3 = 2.15 GFLOP, moi ma tran 4.0 MiB
i-k-j (doi thu tu)   :   0.759 s ->   2.83 GFLOP/s
i-j-k (naive)        :   3.006 s ->   0.71 GFLOP/s | lech 0.0e+00
blocked BS =  32     :   0.814 s ->   2.64 GFLOP/s | lech 0.0e+00 | 3 o =  12 KiB
blocked BS =  64     :   0.768 s ->   2.80 GFLOP/s | lech 0.0e+00 | 3 o =  48 KiB
blocked BS = 128     :   0.827 s ->   2.60 GFLOP/s | lech 0.0e+00 | 3 o = 192 KiB
N = 2048, 2N^3 = 17.18 GFLOP, moi ma tran 16.0 MiB
i-k-j (doi thu tu)   :   6.562 s ->   2.62 GFLOP/s
blocked BS =  32     :   6.523 s ->   2.63 GFLOP/s | lech 0.0e+00 | 3 o =  12 KiB
blocked BS =  64     :   6.752 s ->   2.54 GFLOP/s | lech 0.0e+00 | 3 o =  48 KiB
blocked BS = 128     :   7.799 s ->   2.20 GFLOP/s | lech 0.0e+00 | 3 o = 192 KiB
== gcc -O3 -march=native (cung file)
N = 1024, 2N^3 = 2.15 GFLOP, moi ma tran 4.0 MiB
i-k-j (doi thu tu)   :   0.155 s ->  13.89 GFLOP/s
i-j-k (naive)        :   2.862 s ->   0.75 GFLOP/s | lech 4.8e-06
blocked BS =  32     :   0.199 s ->  10.78 GFLOP/s | lech 0.0e+00 | 3 o =  12 KiB
blocked BS =  64     :   0.133 s ->  16.12 GFLOP/s | lech 0.0e+00 | 3 o =  48 KiB
blocked BS = 128     :   0.115 s ->  18.69 GFLOP/s | lech 0.0e+00 | 3 o = 192 KiB
N = 2048, 2N^3 = 17.18 GFLOP, moi ma tran 16.0 MiB
i-k-j (doi thu tu)   :   1.613 s ->  10.65 GFLOP/s
blocked BS =  32     :   1.520 s ->  11.30 GFLOP/s | lech 0.0e+00 | 3 o =  12 KiB
blocked BS =  64     :   1.285 s ->  13.37 GFLOP/s | lech 0.0e+00 | 3 o =  48 KiB
blocked BS = 128     :   1.043 s ->  16.47 GFLOP/s | lech 0.0e+00 | 3 o = 192 KiB
```

Đọc kết quả (đây là bài học roofline của tuần 12, lần này trên CPU):

- Với `-O2`, blocked **không nhanh hơn** i-k-j (2,2–2,8 so với 2,6–2,8 GFLOP/s). Lý do: ở `-O2`, gcc 13 không vector hoá vòng trong (báo cáo `-fopt-info-vec` chỉ ghi một đoạn nhỏ được vector hoá), nên CPU tính từng số một và bị giới hạn bởi tính toán, không phải bộ nhớ. Giảm byte mà không phải nút thắt thì không được gì.
- Với `-O3 -march=native`, vòng trong chạy bằng lệnh vector (CPU sandbox có AVX2 và AVX-512), phần tính nhanh lên khoảng 5 lần, và bộ nhớ thành nút thắt. Lúc này blocked BS = 128 thắng i-k-j: 18,7 so với 13,9 GFLOP/s (N = 1024) và 16,5 so với 10,7 (N = 2048). Lần chạy trước, mức thắng là 37% và 14%, nên coi "14–55%" là khoảng đo được trên sandbox.
- BS = 32 (3 ô = 12 KiB, vừa L1) lại kém nhất ở `-O3`: vòng trong chỉ 32 số, quá ngắn cho lệnh vector 16 số, phí vòng lặp đè lên lợi ích cache.
- Cả bản tốt nhất (18,7) vẫn chậm hơn numpy khoảng 8 lần (145–149 GFLOP/s, nhưng numpy dùng 2 lõi). Phần còn lại của BLAS là tầng trong cùng giữ số trong **thanh ghi** và đã chép sẵn khối B thành dải liền nhau, đúng thứ Bài giảng 2 làm trên GPU.

**Liên hệ AI:** FlashAttention (mục 8 tuần 12) là tiling của mục này áp vào attention: chép ô Q, K, V vào shared, nhân trong shared, không ghi ma trận T × T ra DRAM. Khi đọc mã nguồn của nó, bạn sẽ thấy đúng khung `for (p ...) { nạp; __syncthreads(); nhân; __syncthreads(); }` của `mm_tiled`, cộng thêm softmax online.

### 5. Chọn kích thước tile

**Vì sao cần:** T lớn thì ít byte VRAM hơn (I = T/4), nên bạn muốn T càng lớn càng tốt. Nhưng T bị chặn bởi số luồng tối đa mỗi block, bởi shared, và bởi occupancy. Chọn T là bài toán bốn giới hạn của mục 5 tuần 12, cộng thêm số byte.

**Trực giác:** T là cỡ cái bàn chung của tổ. Bàn to thì ít phải đi lấy sách. Nhưng tổ quá đông thì phòng (SM) xếp được ít tổ, và mỗi lần "chờ cả tổ" (`__syncthreads()`) phải chờ nhiều người hơn. Với kiểu "mỗi luồng một ô C" của bài này, số người trong tổ là T², nên T to lên một chút là tổ đông lên rất nhanh.

**Ví dụ tính tay** (RTX 5060 theo tuần 12: 48 warp, 32 block, 64K thanh ghi, 100 KB shared mỗi SM, khoảng 1 KB shared hệ thống giữ mỗi block; tối đa 1.024 luồng mỗi block theo bảng [Compute Capabilities](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html)):

1. **T = 8**: 64 luồng = 2 warp, shared 2 · 64 · 4 = 512 B. Warp: 48 / 2 = 24 block, dưới giới hạn 32 block. Occupancy 100%. Nhưng I = 2: 68,7 GB, ≥ 153 ms. Rẻ về tài nguyên, đắt về byte.
2. **T = 16**: 256 luồng = 8 warp, shared 2 KB. Warp: 48 / 8 = 6 block; thanh ghi (32 mỗi luồng): 65.536 / (32 · 256) = 8; shared: 100 / 3 = 33. Nhỏ nhất là 6 block = **100%**. Nếu compiler cấp 48 thanh ghi thì còn 5 block = 83%. I = 4, ≥ 76,7 ms.
3. **T = 32**: 1.024 luồng = 32 warp, shared 8 KB. Warp: 48 / 32 = 1,5, làm tròn xuống **1 block = 32 warp = 67%**. Thanh ghi không phải vấn đề (65.536 / 1.024 = 64 thanh ghi mỗi luồng vẫn vừa 1 block). I = 8, ≥ 38,3 ms. Boehm gặp đúng con số này trên A6000: kernel shared memory của ông, ô 32 và 8 KB shared mỗi block, bị chặn ở khoảng 66% occupancy (32 trên 48 warp).
4. **T = 64**: 4.096 luồng, vượt 1.024: **không chạy được**. Shared thì vẫn vừa (2 · 64² · 4 = 32 KB < 48 KB). Giới hạn ở đây là số luồng, không phải shared. Muốn ô C lớn hơn thì mỗi luồng phải tính nhiều ô C: đó là register tiling của Bài giảng 2.
5. **Đủ việc cho cả GPU không**: N = 4096, T = 32 cho 128 × 128 = 16.384 block. RTX 5060 có 30 SM (AI tuần 11), 1 block mỗi SM, nên 16.384 / 30 ≈ 546 lượt: dư việc. Ma trận nhỏ thì khác: N = 256, T = 32 chỉ có 64 block, tức 3 lượt mà lượt cuối chỉ 4 SM có việc.

Kết luận: T = 32 đọc ít hơn một nửa số byte nhưng chỉ được 67% occupancy; T = 16 được 100% occupancy nhưng đọc gấp đôi. Tuần 12 đã nói: occupancy không phải mục tiêu, chỉ cần đủ warp để che độ trễ. Trên RTX 5060 bên nào thắng thì chưa biết trước được; dòng "tiled T = 16" và "tiled T = 32" của `matmul_demo.cu` trả lời câu này khi bạn chạy nó trên PC (Lab 4 chỉ dùng T = 32).

**Công thức** (ràng buộc khi mỗi luồng tính một ô C; số block mỗi SM tính bằng công thức occupancy của tuần 12 với w = T²/32, s = 8T² byte):

```latex
T^2 \le 1024 \;\Rightarrow\; T \le 32, \qquad s = 2T^2 \cdot 4 \le 99\ \text{KB}, \qquad \text{byte}_{\text{VRAM}} = \frac{8MNK}{T}
```

**Code:** phần (5) của `tile_sim.py` (mục 4) tính bốn trường hợp trên, kết quả thật: T = 8 và T = 16 (32 thanh ghi) đạt 100%, T = 16 với 48 thanh ghi còn 83% (chặn bởi thanh ghi), T = 32 là 67% (chặn bởi warp), T = 64 không chạy. Như tuần 12, số có thẩm quyền là của driver: gọi `cudaOccupancyMaxActiveBlocksPerMultiprocessor` cho `mm_tiled<16>` và `mm_tiled<32>` (code `occupancy.cu` của tuần 12), và xem số thanh ghi thật bằng `-Xptxas -v`.

**Khác CPU ở đâu:** trên CPU, cỡ khối được chọn theo cache: ba khối BS × BS phải vừa L1 hoặc L2 (BS = 32 là 12 KiB, BS = 64 là 48 KiB, BS = 128 là 192 KiB). Không có khái niệm occupancy, và cỡ khối không bị chặn bởi số luồng: một luồng xử lý khối 128 × 128 vẫn được. Trên sandbox, BS = 128 (vượt L1, vừa L2) lại nhanh nhất ở `-O3`, vì vòng trong dài hơn hợp lệnh vector hơn. Thư viện BLAS cũng chọn cỡ khối riêng cho từng đời CPU: numpy trên sandbox báo OpenBLAS dựng với `DYNAMIC_ARCH`, tức chọn nhân theo CPU lúc chạy (chữ Haswell trong np.show\_config() chỉ là đích lúc dựng; nhân đang dùng thật xem bằng np.show\_runtime(), trên sandbox là SkylakeX).

**Liên hệ AI:** cuBLAS không có một kernel matmul mà có nhiều cấu hình ô, và chọn theo kích thước ma trận và đời GPU. Ma trận nhỏ (batch nhỏ khi decode, model 14 triệu tham số của tuần 10) có ít block đến mức không phủ hết 30 SM, như ví dụ N = 256 ở trên. Đó là một lý do MFU của model nhỏ thấp (AI tuần 11 giả định 10–30%).

### 6. Vị trí trên roofline, và vì sao vẫn còn xa đỉnh

**Vì sao cần:** sau tiling, bạn cần biết còn bao xa nữa và vướng ở đâu, để biết Bài giảng 2 phải sửa cái gì. Tuần 12 đã đặt ba điểm matmul lên roofline; mục này thêm số đo thật của Boehm để thấy mô hình đúng ở đâu, sai ở đâu.

**Trực giác:** tiling đẩy điểm sang phải trên roofline (ít byte VRAM hơn). Nhưng số liệu không biến mất: nó chuyển từ VRAM sang shared. Muốn tính một phép FMA, luồng vẫn phải đọc hai số (As\[ty\]\[k\] và Bs\[k\]\[tx\]), chỉ là đọc từ shared thay vì VRAM. Giờ nút thắt là "xe chở" bên trong SM. Giống xưởng đã xây kho cạnh xưởng, nhưng công nhân vẫn phải ra kho lấy hai món cho mỗi nhát búa.

Bảng dưới đây đặt cạnh nhau trần tính cho RTX 5060 (mô hình "cache không giữ gì", float32, 4096³) và số đo thật của Boehm trên **RTX A6000** (4092², [bảng kết quả của ông](https://gwern.net/doc/www/siboehm.com/d4b3e9d6de0655f490fe6369f4d004936248a833.html)). Hai GPU khác nhau, nên cột cuối chỉ để thấy thứ tự và tỉ lệ, không phải dự đoán cho máy bạn.

| Phiên bản | Byte VRAM (cận trên) | I (FLOP/byte) | Trần RTX 5060 | Thời gian tối thiểu | A6000 đo (GFLOP/s, % cuBLAS) |
| --- | --- | --- | --- | --- | --- |
| naive x = hàng | 550 GB | 0,25 | 112 GFLOP/s | 1,23 s | 309,0 (1,3%) |
| naive x = cột | 550 GB | 0,25 | 112 GFLOP/s | 1,23 s | 1.986,5 (8,5%) |
| tiled T = 16 | 34,4 GB | 4 | 1,79 TFLOP/s | 76,7 ms | — |
| tiled T = 32 | 17,2 GB | 8 | 3,58 TFLOP/s | 38,3 ms | 2.980,3 (12,8%) |
| lý tưởng, mỗi số đọc 1 lần | 0,201 GB | 683 | 19,2 TFLOP/s | 7,2 ms | cuBLAS 23.249,6 (100%) |

**Ví dụ tính tay** (đọc bảng):

1. **Mô hình "không cache" là cận trên về byte, không phải dự đoán.** A6000 có 768 GB/s (số Boehm ghi), nên theo mô hình này bản naive x = cột tối đa 0,25 × 768 = 192 GFLOP/s. Boehm đo được 1.986,5, cao gấp 10 lần. Không có gì sai: L1 và L2 đã giữ lại phần lớn số liệu, nên số byte DRAM thật nhỏ hơn 550 GB nhiều. Boehm đo được thông lượng bộ nhớ global chỉ khoảng 110 GB/s cho bản này.
2. **Tiled chỉ gấp 1,5 lần bản coalesced** trên A6000 (2.980,3 so với 1.986,5), dù theo mô hình thì byte VRAM giảm 32 lần. Vì cache đã làm một phần việc của tiling, và vì nút thắt đã chuyển sang shared (ý 3).
3. **Shared thành nút thắt.** Mỗi bước k của vòng trong, mỗi warp chạy 2 lệnh đọc shared (LDS) cho 1 lệnh FMA. RTX 5060 có 3.840 CUDA core trên 30 SM, tức 128 làn FP32 mỗi SM, đủ cho 4 lệnh FMA của warp mỗi chu kỳ. **Giả định** shared cấp được 1 lệnh LDS của warp mỗi chu kỳ mỗi SM (32 bank × 4 B; bài chưa tìm được nguồn NVIDIA ghi số này cho RTX 5060), thì FMA chỉ chạy được 0,5 lệnh mỗi chu kỳ, bằng 1/8 đỉnh: 19,2 / 8 ≈ **2,4 TFLOP/s (ước lượng)**. Con số này thấp hơn cả trần 3,58 TFLOP/s của phía VRAM. Boehm thấy đúng triệu chứng này khi profile trên A6000: kernel dừng chờ nhiều ở hàng đợi lệnh MIO, tức các lệnh đọc shared.
4. **Cách sửa** là cho mỗi luồng tính nhiều ô C. Nếu mỗi luồng tính TM × TN ô, mỗi bước k nó đọc TM số của A và TN số của B vào thanh ghi, rồi làm TM · TN phép FMA. Với 8 × 8: 16 lần đọc cho 64 FMA = 0,25 LDS mỗi FMA, ít hơn 8 lần so với 2. Đồng thời block có thể lấy ô C lớn hơn 32 × 32 mà không vượt 1.024 luồng (ví dụ ô 128 × 128 với 256 luồng), nên I theo VRAM cũng tăng. Boehm đo trên A6000: 1D blocktiling 8.474,7 GFLOP/s (36,5% cuBLAS), 2D blocktiling 15.971,7 (68,7%), thêm nạp vector hoá 18.237,3 (78,4%).

**Công thức** (số lệnh đọc shared trên mỗi FMA, khi mỗi luồng tính TM × TN ô C):

```latex
\frac{\text{LDS}}{\text{FMA}} = \frac{T_M + T_N}{T_M \cdot T_N}: \qquad 1 \times 1 \to 2, \quad 8 \times 1 \to 1{,}125, \quad 4 \times 4 \to 0{,}5, \quad 8 \times 8 \to 0{,}25
```

**Code** (python thuần, `roof13.py`):

```python
# roof13.py — dat cac phien ban matmul 4096^3 len roofline RTX 5060, va dem FLOP matmul trong GPT tuan 10
BW, PEAK = 448e9, 19.2e12                  # GDDR7, FP32 CUDA core (tuan 11)
n = 4096
flop = 2 * n**3
rows = [("naive (khong cache)", 2 * n**3 * 4),
        ("tiled T = 16", 2 * n**3 * 4 / 16),
        ("tiled T = 32", 2 * n**3 * 4 / 32),
        ("ly tuong (moi so doc 1 lan)", 3 * n * n * 4)]
for ten, byte in rows:
    I = flop / byte
    P = min(PEAK, I * BW)
    print(f"{ten:28s}: {byte / 1e9:7.3f} GB, I = {I:7.2f}, tran {P / 1e9:8.1f} GFLOP/s, t >= {flop / P * 1e3:7.1f} ms")

# Trong SM: so lenh doc shared (LDS) tren moi lenh FMA cua warp
for TM, TN in [(1, 1), (8, 1), (4, 4), (8, 8)]:
    print(f"moi luong tinh {TM}x{TN} o C: moi buoc k doc {TM + TN} so tu shared cho {TM * TN} FMA "
          f"-> {(TM + TN) / (TM * TN):.3f} LDS/FMA")
# Uoc luong (GIA DINH: shared cap 1 lenh LDS cua warp moi chu ky moi SM; 128 lan FP32/SM = 4 lenh FFMA/chu ky)
print(f"tiled 1 o/luong, uoc luong tran do shared: {PEAK * (1 / 2) / 4 / 1e12:.1f} TFLOP/s")

# GPT tuan 10: FLOP moi token (train = forward + backward)
N_all, N_body, L, T, d = 13_884_672, 10_640_640, 6, 256, 384
mm = 6 * N_all                              # cac lop Linear (6N, gom ca embedding nen la xap xi)
att = 12 * L * T * d                        # QK^T va PV (cung la matmul)
print(f"moi token: 6N = {mm / 1e6:.1f} M FLOP, attention QK^T + PV = {att / 1e6:.2f} M FLOP, "
      f"tong matmul = {(mm + att) / 1e6:.1f} M")
```

Kết quả thật:

```text
naive (khong cache)         : 549.756 GB, I =    0.25, tran    112.0 GFLOP/s, t >=  1227.1 ms
tiled T = 16                :  34.360 GB, I =    4.00, tran   1792.0 GFLOP/s, t >=    76.7 ms
tiled T = 32                :  17.180 GB, I =    8.00, tran   3584.0 GFLOP/s, t >=    38.3 ms
ly tuong (moi so doc 1 lan) :   0.201 GB, I =  682.67, tran  19200.0 GFLOP/s, t >=     7.2 ms
moi luong tinh 1x1 o C: moi buoc k doc 2 so tu shared cho 1 FMA -> 2.000 LDS/FMA
moi luong tinh 8x1 o C: moi buoc k doc 9 so tu shared cho 8 FMA -> 1.125 LDS/FMA
moi luong tinh 4x4 o C: moi buoc k doc 8 so tu shared cho 16 FMA -> 0.500 LDS/FMA
moi luong tinh 8x8 o C: moi buoc k doc 16 so tu shared cho 64 FMA -> 0.250 LDS/FMA
tiled 1 o/luong, uoc luong tran do shared: 2.4 TFLOP/s
moi token: 6N = 83.3 M FLOP, attention QK^T + PV = 7.08 M FLOP, tong matmul = 90.4 M
```

Dẫn sang Bài giảng 2: register tiling (mỗi luồng nhiều ô C, số nằm trong thanh ghi), nạp vector hoá (`float4`), rồi Tensor Core: một lệnh nhân cả một ô ma trận nhỏ ở bf16, nâng mái ngang của roofline lên khoảng 38,4 TFLOP/s (ước lượng) và đẩy điểm gãy bf16 lên khoảng 86 FLOP/byte. Khi đó I = 8 của bản tiled càng xa điểm gãy hơn, nên không thể dùng Tensor Core mà bỏ qua register tiling.

**Khác CPU ở đâu:** CPU cũng có đúng cầu thang này: RAM → L2 → L1 → thanh ghi. Blocking cho cache chỉ sửa bậc RAM → cache; tầng trong cùng của BLAS (nhân nhỏ viết tay bằng lệnh vector, giữ một ô C nhỏ trong thanh ghi) sửa bậc cache → thanh ghi, giống hệt register tiling. Khác biệt: trên CPU, bậc L1 và L2 do phần cứng tự quản lý; trên GPU, bậc shared và thanh ghi do bạn tự quản lý, và cả hai đều nằm trong ngân sách occupancy của mục 5. Ở sandbox, khoảng cách từ bản blocked tốt nhất (18,7 GFLOP/s, 1 lõi) đến numpy (149 GFLOP/s, 2 lõi) chính là khoảng cách của bậc thanh ghi và đa lõi.

**Liên hệ AI:** đo MFU của một kernel FP32 cũng là đặt nó lên cột "% của đỉnh". Bản tiled ở đâu đó quanh 2–3 TFLOP/s sẽ chỉ cỡ 10–15% của 19,2. `peak_matmul.py` của AI tuần 11 đo cuBLAS với bf16 trên Tensor Core, nên con số nó in ra là đích thật; Bài giảng 2 và Lab 4 đo xem kernel tự viết đuổi được bao nhiêu phần trăm.

### 7. Liên hệ AI: matmul là gần hết số FLOP của transformer

**Vì sao cần:** để trả lời câu "vì sao cả một tuần cho một kernel". Nếu matmul chiếm gần hết số phép tính khi train và khi prefill, thì tốc độ của nó gần như là tốc độ của cả model.

**Trực giác:** trong transformer, mọi lớp `Linear` là một matmul: chiếu Q, K, V, chiếu đầu ra của attention, hai lớp của MLP và lớp ra (LM head). Quy tắc 6ND của AI tuần 11 đếm đúng các matmul này: mỗi tham số là một ô của ma trận trọng số, mỗi token nhân với nó một lần (2 FLOP) khi đi tới và hai lần (4 FLOP) khi đi lùi. Attention cũng là matmul: S = Q·Kᵀ và O = P·V, chỉ khác là cả hai vế đều là activation. Phần còn lại (LayerNorm, GELU, softmax, cộng residual) chỉ làm vài đến vài chục phép trên mỗi số activation.

**Ví dụ tính tay** (GPT 13,9 triệu tham số của tuần 10: L = 6, T = 256, d = 384, số liệu như AI tuần 11):

1. Linear: 6N = 6 × 13.884.672 ≈ **83,3 triệu FLOP mỗi token** khi train. 6N tính cả bảng embedding (tra bảng, không phải matmul), nên là xấp xỉ.
2. Attention Q·Kᵀ và P·V: 12 · L · T · d = 12 · 6 · 256 · 384 ≈ **7,08 triệu FLOP mỗi token**, cũng là matmul.
3. Tổng matmul ≈ 90,4 triệu FLOP mỗi token (dòng cuối của `roof13.py`).
4. Phần không phải matmul, **ước lượng thô**: mỗi lớp, mỗi token có cỡ vài chục nghìn phép (hai LayerNorm trên 384 số, GELU trên 1.536 số, softmax trên các điểm attention, hai lần cộng residual). Nhân 6 lớp và nhân 3 cho tới + lùi được cỡ nửa triệu FLOP mỗi token, dưới 1% so với 90 triệu.
5. Với model lớn, tỉ lệ matmul còn cao hơn, vì số FLOP matmul tăng theo d² mỗi token còn phần theo từng số chỉ tăng theo d.

**Công thức** (FLOP train mỗi token, như AI tuần 11):

```latex
C_{\text{token}} \approx \underbrace{6N}_{\text{các lớp Linear}} + \underbrace{12\,L\,T\,d}_{QK^\top \text{ và } PV} \qquad (\text{cả hai đều là matmul})
```

**Code:** dòng cuối của `roof13.py` ở mục 6: `moi token: 6N = 83.3 M FLOP, attention QK^T + PV = 7.08 M FLOP, tong matmul = 90.4 M`.

**Khác CPU ở đâu:** trên CPU cũng vậy, matmul là gần hết số FLOP, và PyTorch hay numpy trên CPU đều giao nó cho BLAS. Khác biệt nằm ở thời gian chứ không ở FLOP: GPU có Tensor Core chỉ tăng tốc matmul, nên khi matmul nhanh lên, dưới 1% FLOP còn lại (đều nằm trên đoạn xiên của roofline, giới hạn bởi bộ nhớ) chiếm tỷ lệ thời gian lớn hơn hẳn. Đó là lý do trên GPU người ta gộp các phép từng phần tử vào cùng kernel (fusion, `torch.compile` ở AI tuần 11) nhiều hơn trên CPU.

**Dẫn sang Bài giảng 2:** matmul quyết định tốc độ train và prefill; tiling đưa I từ 0,25 lên 8 nhưng vẫn dưới điểm gãy 43 và vướng ở shared. Bài giảng 2 đi tiếp bằng register tiling, nạp vector hoá, Tensor Core với WMMA, rồi so với cuBLAS.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "Kernel naive chậm vì làm nhiều phép tính." | Naive, tiled và cuBLAS cùng làm 137 GFLOP cho 4096³. Khác nhau ở số byte: 550 GB so với 17,2 GB so với gần 0,2 GB. | 1, 2 |
| "Mỗi luồng đọc B theo cột nên bản naive không coalesced." | Coalescing tính theo 32 luồng trong một lệnh. Với x = cột, 32 luồng đọc 32 cột liền nhau của cùng hàng k: 4 sector. | 3 |
| "Gán x là hàng hay cột chỉ là thói quen." | x = hàng tốn 33 sector mỗi bước, x = cột tốn 5. Boehm đo trên A6000: 309 so với 1.987 GFLOP/s. | 3 |
| "Tiling giảm số phép tính." | Số FLOP giữ nguyên. Tiling giảm số lần đọc global đúng T lần (mỗi số đọc N/T thay vì N lần). | 4 |
| "Một `__syncthreads()` sau khi nạp là đủ." | Cần hai. Cái thứ hai ngăn luồng nhanh ghi đè As, Bs khi luồng chậm còn đọc pha cũ; thiếu nó thì kết quả sai thỉnh thoảng. | 4 |
| "Shared 2D nào cũng cần cột đệm 33." | Đệm chỉ cần khi warp đọc cột với địa chỉ khác nhau cùng bank. Matmul tiled đọc As kiểu phát chung và Bs theo hàng: 1 lượt, không xung đột. | 4 |
| "T càng lớn càng tốt." | T² luồng phải ≤ 1.024 nên T ≤ 32; T = 32 chỉ được 1 block = 67% occupancy; T = 64 không chạy được dù shared vẫn vừa. | 5 |
| "T = 16 có occupancy 100% nên chắc chắn nhanh hơn T = 32." | T = 16 đọc gấp đôi số byte. Occupancy chỉ cần đủ để che độ trễ; phải đo. | 5 |
| "Mô hình 550 GB dự đoán được thời gian thật của bản naive." | Đó là cận trên về byte khi cache không giúp gì. Trên A6000, bản naive coalesced đạt 1.987 GFLOP/s, gấp 10 lần trần 192 của mô hình, nhờ L1/L2. | 6 |
| "Tiled bằng shared là đã gần đỉnh FP32." | I = 8 vẫn dưới 43, và mỗi FMA cần 2 lệnh đọc shared. Boehm đo trên A6000: 12,8% cuBLAS. Cần register tiling (Bài giảng 2). | 6 |
| "Blocking cho cache luôn làm code CPU nhanh hơn." | Trên sandbox, ở `-O2` (tính từng số, giới hạn bởi tính toán) blocked không nhanh hơn i-k-j; ở `-O3 -march=native` (vector hoá) nó nhanh hơn 14–55%. Giảm byte chỉ có ích khi byte là nút thắt. | 4 |
| "Matmul chỉ là một phần của transformer, còn attention là thứ khác." | Các lớp Linear (6N) và cả Q·Kᵀ, P·V đều là matmul: cỡ 90 trong khoảng 90,5 triệu FLOP mỗi token của GPT tuần 10 (phần còn lại là ước lượng thô). | 7 |

## Bài giảng 2 — Register tiling, Tensor Core và cuBLAS

Mục tiêu: hiểu vì sao kernel tiled của Bài giảng 1 vẫn còn xa đỉnh 19,2 TFLOP/s, và đi tiếp ba bậc. Bậc một: mỗi luồng tính một khối 8 × 8 của C trong thanh ghi (register tiling), nạp bằng float4. Bậc hai: giao phép nhân ô 16 × 16 cho Tensor Core qua WMMA. Bậc ba: gọi cuBLAS và đo đúng cách để so mọi bản với đỉnh. Bài không dạy lại roofline, occupancy, bank conflict (tuần 12) hay tiling bằng shared (Bài giảng 1); nó dùng các số đã có ở đó. Mỗi mục có đoạn **Khác CPU ở đâu**, so với thanh ghi vector AVX và micro-kernel của thư viện BLAS.

Ghi chú về code: `bg2.cu` **chưa biên dịch bằng nvcc** (máy ảo dùng khi viết bài không có GPU, không có nvcc). Phần host và phần device đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall -Wextra` và `--cuda-device-only` (clang 18, `--cuda-gpu-arch=sm_90` vì clang 18 chưa biết sm\_120), không lỗi, không cảnh báo, hai lần. Lần đầu với header giả do bài tự viết theo `cuda-samples` và `CUDALibrarySamples`. Lần hai với header thật của CUDA 12.0 (`mma.h`, `cuda_bf16.h`, `cublas_v2.h`), lấy từ bản sao thư mục `include` trên GitHub (`tpn/cuda-samples`, không phải gói chính thức của NVIDIA). Với header thật, phía device cần hai chỉnh nhỏ chỉ vì clang (một đoạn asm trong `device_functions.hpp` và khai báo `cudaConfigureCall`), không liên quan đến code của bài; PTX sinh ra có đúng các lệnh `wmma.load.a`, `wmma.load.b` (`m16n16k16.bf16`, `row`) và `wmma.mma.sync.aligned.row.row.m16n16k16.f32.bf16.bf16.f32`. Code C (gcc, `-O2 -mavx2 -mfma`) và python (numpy) đã chạy thật trên máy ảo dùng khi viết bài (không có lệnh bf16). Mọi số GFLOP/s của CPU là số của máy đó; số trên máy bạn sẽ khác. Không có số đo GPU nào: mọi số GPU là ước lượng hoặc giả định, ghi rõ.

Số chuẩn dùng trong bài (tuần 12 và AI tuần 11): RTX 5060 có 30 SM, mỗi SM 128 làn FP32 (3.840 / 30), 65.536 thanh ghi, tối đa 48 warp, 32 bank shared; VRAM 448 GB/s; đỉnh FP32 19,2 TFLOP/s; đỉnh Tensor Core bf16 dense khoảng 38,4 TFLOP/s (**ước lượng**, NVIDIA không công bố cho 5060).

### 1. Vì sao tiling bằng shared vẫn chưa đủ

**Vì sao cần:** tuần 12 đặt kernel tiled T = 32 lên roofline với I = 8 FLOP/byte và trần 3,6 TFLOP/s, dưới điểm gãy 43. Nhưng có một trần thấp hơn chưa ai tính: tốc độ đọc shared. Biết trần này mới biết vì sao bước tiếp theo phải là thanh ghi, chứ không phải ô shared to hơn.

**Trực giác:** roofline của tuần 12 hỏi "mỗi byte từ VRAM nuôi được bao nhiêu phép?". Câu hỏi giống hệt cũng áp dụng một tầng gần hơn: mỗi byte từ shared nuôi được bao nhiêu phép? Trong vòng trong của Bài giảng 1, `sum += As[ty][k] * Bs[k][tx]`, mỗi phép FMA cần hai số mới lấy từ shared. Shared nhanh hơn VRAM nhiều, nhưng không nhanh vô hạn: giống người thợ có đồ nghề ngay trên bàn mà mỗi động tác vẫn phải với tay lấy hai món.

**Ví dụ tính tay** (mỗi SM, mỗi chu kỳ):

1. Sức tính: 128 làn FP32, mỗi làn 1 FMA = 2 FLOP, tổng 256 FLOP mỗi chu kỳ.
2. Sức đọc shared: 32 bank × 4 byte = 128 byte mỗi chu kỳ. Đây là **giả định** quen dùng (một lượt bank mỗi chu kỳ), không phải số NVIDIA công bố cho RTX 5060.
3. Để shared không làm nghẽn, mỗi byte shared phải nuôi ít nhất 256 / 128 = 2 FLOP.
4. Kernel tiled: mỗi luồng, mỗi bước k đọc 2 float = 8 byte cho 1 FMA = 2 FLOP. Tỉ lệ 2 / 8 = 0,25 FLOP/byte shared, thiếu 8 lần.
5. Trần do shared: 0,25 × 128 = 32 FLOP mỗi chu kỳ, tức 32 / 256 = 12,5% đỉnh, khoảng 0,125 × 19,2 ≈ 2,4 TFLOP/s. Thấp hơn trần VRAM 3,6 TFLOP/s của tuần 12.
6. Đếm theo lệnh cũng ra cùng hướng: mỗi bước k có 2 lệnh đọc shared và 1 lệnh FMA, nên dù không nghẽn ở bank, tối đa chỉ 1/3 số lệnh là phép tính có ích.

Ô shared to hơn không cứu được: T chỉ quyết định I với VRAM (T/4), còn tỉ lệ 0,25 FLOP/byte shared không đổi với mọi T, vì mỗi luồng vẫn chỉ tính một ô C. Muốn tăng tỉ lệ đó, mỗi số đã lấy từ shared phải được dùng cho nhiều phép, và chỗ để giữ nó là thanh ghi.

**Công thức** (cường độ ở tầng shared → thanh ghi; P là đỉnh FLOP mỗi chu kỳ, W là byte shared mỗi chu kỳ, cả hai tính cho một SM):

```latex
I_{\text{shared}} = \frac{\text{FLOP}}{\text{byte đọc từ shared}}, \qquad \text{tiled: } I_{\text{shared}} = \frac{2}{2 \cdot 4} = 0{,}25, \qquad \text{cần } I_{\text{shared}} \ge \frac{P}{W} = \frac{256}{128} = 2
```

**Khác CPU ở đâu:** trên CPU, cache L1 đóng vai shared, và vấn đề y hệt: vòng i-k-j của Bài giảng 1 mỗi lệnh FMA vector phải đọc một vector B, rồi đọc và ghi lại một vector C, nên nghẽn ở cổng đọc ghi cache chứ không ở bộ FMA. Khác là trên CPU không có tầng nào do người viết code tự chép vào: cache tự giữ dữ liệu, còn thanh ghi do compiler cấp. Trên GPU, shared là bộ nhớ bạn tự chép vào, nên trần "byte shared mỗi chu kỳ" là thứ bạn phải tự tính.

**Liên hệ AI:** mọi kernel matmul nhanh (cuBLAS, CUTLASS, Triton ở tuần 14) đều có ba tầng dùng lại: VRAM → shared → thanh ghi. Khi Triton cho bạn chọn `BLOCK_SIZE_M`, `BLOCK_SIZE_N`, `BLOCK_SIZE_K` (tên trong tutorial matmul của Triton), bạn đang chọn cỡ ô ở tầng shared; phần thanh ghi do compiler Triton tự lo, theo đúng ý của mục 2.

### 2. Register tiling: mỗi luồng tính một khối 8 × 8

**Vì sao cần:** mục 1 cho thấy kernel tiled chỉ đạt 0,25 FLOP/byte shared, trong khi cần 2. Cách duy nhất để tăng tỉ lệ này là cho mỗi luồng tính nhiều ô C cùng lúc, để mỗi số lấy từ shared được dùng nhiều lần trong thanh ghi. Bài giảng 1 mục 5 cũng đã dừng ở đúng chỗ này: ô C 64 × 64 cần 4.096 luồng nếu mỗi luồng một ô, vượt giới hạn 1.024.

**Trực giác:** mỗi luồng giữ một khối TM × TN = 8 × 8 của C trong 64 thanh ghi `acc`. Ở mỗi bước k, nó lấy từ shared 8 số của cột k trong ô A (vector a) và 8 số của hàng k trong ô B (vector b), rồi cộng tích ngoài (outer product) a·bᵀ vào acc: 8 × 8 = 64 phép FMA, mọi toán hạng đều đã nằm sẵn trong thanh ghi. Giống bảng cửu chương: chép 8 số đầu hàng và 8 số đầu cột là điền được 64 ô. Block 256 luồng (16 × 16) vì vậy tính được ô C cỡ BM × BN = 128 × 128, và mỗi pha nạp ô A 128 × 8 và ô B 8 × 128 (BK = 8) vào shared.

**Ví dụ tính tay:**

1. Tầng shared → thanh ghi, mỗi luồng mỗi bước k: đọc 8 + 8 = 16 float = 64 byte, làm 64 FMA = 128 FLOP. I\_shared = 128 / 64 = 2 FLOP/byte, gấp 8 lần kernel tiled và vừa chạm mức cần 2 của mục 1. Trong một warp, 32 luồng chỉ có 2 giá trị ty, nên đọc A phần lớn là phát chung (broadcast): số byte shared thật còn ít hơn, 2 là cận dưới.
2. Tầng VRAM → shared: mỗi pha block nạp (128 + 128) × 8 float = 8 KB cho 2 × 128 × 128 × 8 = 262.144 FLOP, tức 32 FLOP/byte, gấp 4 lần T = 32. N = 4096: kernel đọc 4,3 GB từ global (số của Lab 4 Bước 2), trần 32 × 448 GB/s ≈ 14,3 TFLOP/s nếu mọi byte đều phải lấy từ DRAM. Các block chạy cùng lúc dùng chung hàng A và cột B qua L2, nên DRAM thật còn ít hơn.
3. Thanh ghi: acc 64 + a 8 + b 8 = 80, cộng con trỏ và chỉ số. Dự đoán khoảng 90–130; số thật lấy từ `-Xptxas -v`.
4. Occupancy (công thức tuần 12, block 256): 40 thanh ghi cho 6 block = 48 warp = 100%. 128 thanh ghi chỉ còn 65.536 / (128 × 256) = 2 block = 16 warp = 33%. Trên 128 thì còn 1 block = 17%.
5. Vì sao 33% vẫn đủ cho phần tính: để một bộ lập lịch (4 bộ mỗi SM) phát 1 lệnh FMA mỗi chu kỳ với độ trễ FMA giả định 4 chu kỳ, cần 4 lệnh FMA độc lập đang bay (luật Little). Một luồng đã có 64 FMA độc lập mỗi bước k, nên chỉ 4 warp mỗi bộ lập lịch là thừa. Song song trong một luồng (ILP) thay cho song song giữa các warp. Phần khó che là lúc nạp ô từ VRAM (≈ 351 ns, ước lượng tuần 12): lúc block này chờ thì block thứ hai trên SM đang tính.

Bảng dưới (chạy thật, `rt_sim.py`) cho thấy đánh đổi: TM × TN càng lớn thì I\_shared càng cao, nhưng số thanh ghi tăng theo bình phương. 8 × 8 là cỡ nhỏ nhất chạm mức 2 FLOP/byte; 16 × 8 cần hơn 152 thanh ghi và chỉ còn 1 block mỗi SM.

Cách giao cột cho luồng quan trọng không kém. Nếu luồng tx giữ 8 cột liền nhau (tx·8 … tx·8 + 7) và đọc bằng float4, 8 luồng liên tiếp đọc 8 địa chỉ cách nhau 32 byte và đụng bank 2 lượt. Kernel dưới cho luồng giữ hai nhóm 4 cột: tx·4 … tx·4 + 3 và 64 + tx·4 … 64 + tx·4 + 3. Khi đó 8 luồng liên tiếp đọc 128 byte liền nhau, 1 lượt. Hàng của A cũng chia như vậy. Đây là cách ánh xạ của v4 trong Lab 4; phần (1c) và (2) của `matmul_sim.py` ở Lab 4 Bước 2 kiểm lại chỉ số và đếm bank. A được lưu chuyển vị (`AsT[k][m]`) để 8 số của cột k nằm liền nhau, cộng 4 cột đệm để lúc ghi chuyển vị không đụng bank.

**Công thức** (BM × BN là ô C của block, TM × TN là ô C của luồng, float 4 byte):

```latex
I_{\text{shared}} = \frac{2\,T_M T_N}{4\,(T_M + T_N)}, \qquad I_{\text{VRAM}} = \frac{2\,B_M B_N}{4\,(B_M + B_N)}, \qquad \text{thanh ghi} \ge T_M T_N + T_M + T_N
```

Với TM = TN = 8, BM = BN = 128: I\_shared = 2, I\_VRAM = 32, thanh ghi ≥ 80.

**Code 1** (CUDA, phần đầu của `bg2.cu`; mục 4 và mục 6 có phần còn lại, ghép theo thứ tự là được file đầy đủ; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang):

```cpp
// bg2.cu — Bai giang 2 tuan 13: register tiling + float4, WMMA bf16, cuBLAS (Sgemm, TF32, GemmEx bf16), do GFLOP/s
// nvcc -O3 -arch=sm_120 -Xptxas -v bg2.cu -lcublas -o bg2   |   ./bg2
// Gia dinh: ma tran vuong row-major, N chia het cho 128 (khong co kiem bien de code ngan).
#include "cuda_check.h"
#include <cuda_bf16.h>
#include <cublas_v2.h>
#include <mma.h>
#include <algorithm>
using namespace nvcuda;

#define CUBLAS_CHECK(call) do { cublasStatus_t s_ = (call); if (s_ != CUBLAS_STATUS_SUCCESS) { \
    fprintf(stderr, "cuBLAS loi %d tai %s:%d\n", (int)s_, __FILE__, __LINE__); exit(1); } } while (0)

// ---------------- (1) Register tiling + nap float4 ----------------
// Block 256 luong tinh o 128 x 128 cua C; moi luong giu 8 x 8 o C trong thanh ghi (acc).
// Luong (ty, tx) giu hang {ty*4..ty*4+3, 64+ty*4..64+ty*4+3} va cot {tx*4..+3, 64+tx*4..+3}:
// hai nhom 4 so lien nhau cach nhau 64, de 8 luong lien tiep doc float4 tu 128 byte lien nhau (khong conflict).
constexpr int BM = 128, BN = 128, BK = 8, TM = 8, TN = 8, PAD = 4;
__global__ void __launch_bounds__(256)
mm_regtile(const float* __restrict__ A, const float* __restrict__ B, float* __restrict__ C, int N) {
    __shared__ __align__(16) float AsT[BK][BM + PAD];         // A luu CHUYEN VI (AsT[k][m]), them 4 cot dem
    __shared__ __align__(16) float Bs[BK][BN];
    const int tid = threadIdx.x;
    const int ty = tid / 16, tx = tid % 16;                   // 16 x 16 luong, moi luong 8 x 8 o C
    const float* Ab = A + (size_t)blockIdx.y * BM * N;        // hang dau cua block trong A
    const float* Bb = B + (size_t)blockIdx.x * BN;            // cot dau cua block trong B
    const int ar = tid / 2, ac = (tid % 2) * 4;               // A: moi luong 1 float4, hang 0..127, cot 0 hoac 4
    const int br = tid / 32, bc = (tid % 32) * 4;             // B: moi luong 1 float4, hang 0..7, cot 0..124

    float acc[TM][TN] = {};                                   // 64 thanh ghi
    float a[TM], b[TN];                                       // 8 + 8 thanh ghi
    for (int k0 = 0; k0 < N; k0 += BK) {
        // dia chi chia het cho 16 byte vi N, k0, ac, bc deu chia het cho 4 va cudaMalloc can chinh >= 256 byte
        float4 va = *reinterpret_cast<const float4*>(Ab + (size_t)ar * N + k0 + ac);
        AsT[ac + 0][ar] = va.x; AsT[ac + 1][ar] = va.y; AsT[ac + 2][ar] = va.z; AsT[ac + 3][ar] = va.w;
        *reinterpret_cast<float4*>(&Bs[br][bc]) = *reinterpret_cast<const float4*>(Bb + (size_t)(k0 + br) * N + bc);
        __syncthreads();
#pragma unroll
        for (int k = 0; k < BK; k++) {
            // 4 lenh doc shared 128 bit: 8 so A (cot k cua o A) va 8 so B (hang k cua o B)
            float4 a0 = *reinterpret_cast<const float4*>(&AsT[k][ty * 4]);
            float4 a1 = *reinterpret_cast<const float4*>(&AsT[k][64 + ty * 4]);
            float4 b0 = *reinterpret_cast<const float4*>(&Bs[k][tx * 4]);
            float4 b1 = *reinterpret_cast<const float4*>(&Bs[k][64 + tx * 4]);
            a[0] = a0.x; a[1] = a0.y; a[2] = a0.z; a[3] = a0.w; a[4] = a1.x; a[5] = a1.y; a[6] = a1.z; a[7] = a1.w;
            b[0] = b0.x; b[1] = b0.y; b[2] = b0.z; b[3] = b0.w; b[4] = b1.x; b[5] = b1.y; b[6] = b1.z; b[7] = b1.w;
#pragma unroll
            for (int i = 0; i < TM; i++)                      // outer product: 64 FMA, chi dung thanh ghi
#pragma unroll
                for (int j = 0; j < TN; j++) acc[i][j] += a[i] * b[j];
        }
        __syncthreads();
    }
#pragma unroll
    for (int i = 0; i < TM; i++) {
        const int row = blockIdx.y * BM + (i < 4 ? ty * 4 + i : 64 + ty * 4 + i - 4);
        float* c = C + (size_t)row * N + blockIdx.x * BN;
        *reinterpret_cast<float4*>(c + tx * 4)      = make_float4(acc[i][0], acc[i][1], acc[i][2], acc[i][3]);
        *reinterpret_cast<float4*>(c + 64 + tx * 4) = make_float4(acc[i][4], acc[i][5], acc[i][6], acc[i][7]);
    }
}
```

Mảng `acc`, `a`, `b` chỉ nằm trong thanh ghi khi mọi chỉ số của chúng là hằng số lúc biên dịch. Vì vậy các vòng i, j, k phải `#pragma unroll` hết; nếu một chỉ số còn là biến lúc chạy, compiler đẩy mảng ra local memory (về bản chất là DRAM, tuần 12). Kiểm: dòng `-Xptxas -v` phải báo `0 bytes spill`. PTX mà clang sinh cho kernel này (đã chạy, `--cuda-device-only -S -O3`) có đúng 512 lệnh `fma.rn.f32` = 8 bước k × 64, nghĩa là vòng đã được trải hết.

**Code 2** (python, đã chạy; mô phỏng thuật toán register tiling và đếm số đọc shared, thanh ghi, occupancy):

```python
# rt_sim.py — mo phong register tiling bang numpy: dung khong, doc shared bao nhieu, ton bao nhieu thanh ghi
# Chay: python3 rt_sim.py   (can numpy)
import numpy as np

# ---------- (1) Mot block BM x BN, moi luong giu o TM x TN trong "thanh ghi" ----------
def block_regtile(A, B, BM, BN, BK, TM, TN):
    """Tinh C = A @ B theo dung thu tu cua kernel register-tiled, dem so float doc tu shared."""
    M, K = A.shape
    _, N = B.shape
    C = np.zeros((M, N))
    lds = 0                                            # so float doc tu shared vao thanh ghi
    fma = 0
    for by in range(M // BM):
        for bx in range(N // BN):
            # acc[ty, tx] la o TM x TN cua luong (ty, tx): (BM/TM) x (BN/TN) luong
            acc = np.zeros((BM // TM, BN // TN, TM, TN))
            for k0 in range(0, K, BK):
                As = A[by*BM:(by+1)*BM, k0:k0+BK].T.copy()   # luu chuyen vi: As[k][m], nhu kernel
                Bs = B[k0:k0+BK, bx*BN:(bx+1)*BN].copy()     # Bs[k][n]
                # __syncthreads()
                for ty in range(BM // TM):
                    for tx in range(BN // TN):
                        for k in range(BK):
                            a = As[k, ty*TM:(ty+1)*TM]       # TM so tu shared -> thanh ghi
                            b = Bs[k, tx*TN:(tx+1)*TN]       # TN so tu shared -> thanh ghi
                            lds += TM + TN
                            acc[ty, tx] += np.outer(a, b)    # TM x TN phep FMA, chi dung thanh ghi
                            fma += TM * TN
                # __syncthreads()
            for ty in range(BM // TM):
                for tx in range(BN // TN):
                    C[by*BM + ty*TM: by*BM + (ty+1)*TM, bx*BN + tx*TN: bx*BN + (tx+1)*TN] = acc[ty, tx]
    return C, lds, fma

rng = np.random.default_rng(0)
A = rng.standard_normal((64, 32)); B = rng.standard_normal((32, 64))
for (BM, BN, BK, TM, TN) in [(16, 16, 8, 1, 1), (32, 32, 8, 4, 4), (64, 64, 8, 8, 8)]:
    C, lds, fma = block_regtile(A, B, BM, BN, BK, TM, TN)
    print(f"BM={BM:2d} BN={BN:2d} TM x TN = {TM} x {TN}: sai lech {np.abs(C - A @ B).max():.1e}, "
          f"FMA = {fma}, float doc shared = {lds:6d}, FMA / float shared = {fma / lds:.2f}")

# ---------- (2) Cuong do o cap shared -> thanh ghi, va thanh ghi can co ----------
print("\nTM x TN | FMA/k | float shared/k | FLOP/byte shared | thanh ghi toi thieu (acc + a + b)")
for TM, TN in [(1, 1), (2, 2), (4, 4), (8, 4), (8, 8), (16, 8)]:
    f = TM * TN; l = TM + TN
    print(f"{TM:2d} x {TN:2d} | {f:5d} | {l:14d} | {2 * f / (4 * l):16.2f} | {f + TM + TN:4d}")
SM_FLOP_CLK = 2 * 128                                   # 128 lan FP32 moi SM (3840 / 30), FMA = 2 FLOP
SM_SHARED_B_CLK = 32 * 4                                # 32 bank x 4 byte moi chu ky (gia dinh)
print(f"can >= {SM_FLOP_CLK / SM_SHARED_B_CLK:.1f} FLOP/byte shared de shared khong la nut that (FP32)")

# ---------- (3) Cuong do o cap global, theo o cua block ----------
print("\nBM x BN (BK=8) | FLOP / byte nap vao shared | tran neu moi byte do la DRAM (448 GB/s)")
for BM, BN in [(32, 32), (64, 64), (128, 64), (128, 128)]:
    I = (2 * BM * BN) / (4 * (BM + BN))
    print(f"{BM:3d} x {BN:3d}      | {I:6.1f}                    | {min(19.2, I * 0.448):5.1f} TFLOP/s")

# ---------- (4) Thanh ghi -> occupancy (64K thanh ghi, 48 warp, block 256) ----------
print("\nthanh ghi/luong | block 256 / SM | warp / SM | occupancy")
for r in (40, 64, 96, 128, 168):
    blocks = min(65536 // (r * 256), 1536 // 256)
    print(f"{r:15d} | {blocks:14d} | {blocks * 8:9d} | {blocks * 8 / 48:6.0%}")
```

Kết quả thật:

```bash
BM=16 BN=16 TM x TN = 1 x 1: sai lech 3.6e-15, FMA = 131072, float doc shared = 262144, FMA / float shared = 0.50
BM=32 BN=32 TM x TN = 4 x 4: sai lech 3.6e-15, FMA = 131072, float doc shared =  65536, FMA / float shared = 2.00
BM=64 BN=64 TM x TN = 8 x 8: sai lech 3.6e-15, FMA = 131072, float doc shared =  32768, FMA / float shared = 4.00

TM x TN | FMA/k | float shared/k | FLOP/byte shared | thanh ghi toi thieu (acc + a + b)
 1 x  1 |     1 |              2 |             0.25 |    3
 2 x  2 |     4 |              4 |             0.50 |    8
 4 x  4 |    16 |              8 |             1.00 |   24
 8 x  4 |    32 |             12 |             1.33 |   44
 8 x  8 |    64 |             16 |             2.00 |   80
16 x  8 |   128 |             24 |             2.67 |  152
can >= 2.0 FLOP/byte shared de shared khong la nut that (FP32)

BM x BN (BK=8) | FLOP / byte nap vao shared | tran neu moi byte do la DRAM (448 GB/s)
 32 x  32      |    8.0                    |   3.6 TFLOP/s
 64 x  64      |   16.0                    |   7.2 TFLOP/s
128 x  64      |   21.3                    |   9.6 TFLOP/s
128 x 128      |   32.0                    |  14.3 TFLOP/s

thanh ghi/luong | block 256 / SM | warp / SM | occupancy
             40 |              6 |        48 |   100%
             64 |              4 |        32 |    67%
             96 |              2 |        16 |    33%
            128 |              2 |        16 |    33%
            168 |              1 |         8 |    17%
```

Cách đọc: ba cấu hình tính cùng 131.072 FMA và cùng kết quả (lệch 3,6 × 10⁻¹⁵, làm tròn double). Đi từ 1 × 1 lên 8 × 8, số float đọc từ shared giảm 8 lần, từ 262.144 xuống 32.768. Bảng occupancy bỏ qua đơn vị cấp phát thanh ghi của phần cứng; số có thẩm quyền vẫn là `cudaOccupancyMaxActiveBlocksPerMultiprocessor` (tuần 12).

**Khác CPU ở đâu:** micro-kernel của thư viện BLAS trên CPU làm đúng việc này, chỉ khác chỗ để giữ ô C. CPU x86-64 có 16 thanh ghi ymm 256 bit với AVX2 (32 thanh ghi zmm với AVX-512), mỗi thanh ghi 8 float. Micro-kernel 4 × 16 dưới giữ ô C trong 8 thanh ghi ymm, mỗi bước k nạp 2 vector B và broadcast 4 số A, làm 8 lệnh FMA vector = 64 FMA. Tỉ lệ với L1 tăng từ 16 FLOP / 96 byte ≈ 0,17 của vòng i-k-j (đọc B, đọc và ghi C cho mỗi FMA vector) lên 128 / 80 = 1,6 FLOP/byte, cùng hướng với 0,25 → 2 trên GPU. Khác biệt lớn: CPU chỉ có 16 hoặc 32 thanh ghi vector mỗi lõi, cố định, và không có occupancy; GPU cho mỗi luồng tối đa 255 thanh ghi lấy từ chung 65.536 thanh ghi của SM, nên mỗi thanh ghi thêm cho ô C là bớt warp đi (mục 5 tuần 12). Thư viện BLAS còn chép (pack) ô A, ô B vào vùng nhớ liền nhau trước khi gọi micro-kernel; đó chính là việc chép ô vào shared trên GPU.

**Code 3** (C, đã chạy trên sandbox, `gcc -O2 -mavx2 -mfma mk_cpu.c -o mk_cpu`):

```c
// mk_cpu.c — register tiling tren CPU: micro-kernel 4 x 16 bang AVX2 + FMA, so voi vong i-k-j
// gcc -O2 -mavx2 -mfma mk_cpu.c -o mk_cpu   |   ./mk_cpu 1024
#include <immintrin.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

// (1) i-k-j: vong trong cung doc B[k][..] va C[i][..] lien tiep; compiler tu vector hoa,
//     nhung moi FMA phai doc va ghi lai C tu bo nho (cache) -> 2 truy cap bo nho cho 1 phep FMA vector
static void mm_ikj(const float* A, const float* B, float* C, int N) {
    memset(C, 0, (size_t)N * N * sizeof(float));
    for (int i = 0; i < N; i++)
        for (int k = 0; k < N; k++) {
            float a = A[(size_t)i * N + k];
            for (int j = 0; j < N; j++) C[(size_t)i * N + j] += a * B[(size_t)k * N + j];
        }
}

// (2) micro-kernel 4 x 16: 8 thanh ghi ymm (moi cai 8 float) giu o C 4 x 16 suot vong k.
//     Moi buoc k: nap 2 vector B (16 float), broadcast 4 so A, lam 8 lenh FMA vector = 64 FMA.
//     Day chinh la "outer product" cua register tiling: TM = 4, TN = 16.
static void mm_reg4x16(const float* A, const float* B, float* C, int N) {
    for (int i = 0; i < N; i += 4)
        for (int j = 0; j < N; j += 16) {
            __m256 c00 = _mm256_setzero_ps(), c01 = _mm256_setzero_ps();
            __m256 c10 = _mm256_setzero_ps(), c11 = _mm256_setzero_ps();
            __m256 c20 = _mm256_setzero_ps(), c21 = _mm256_setzero_ps();
            __m256 c30 = _mm256_setzero_ps(), c31 = _mm256_setzero_ps();
            for (int k = 0; k < N; k++) {
                __m256 b0 = _mm256_loadu_ps(B + (size_t)k * N + j);       // khong can can chinh
                __m256 b1 = _mm256_loadu_ps(B + (size_t)k * N + j + 8);
                __m256 a0 = _mm256_broadcast_ss(A + (size_t)(i + 0) * N + k);
                __m256 a1 = _mm256_broadcast_ss(A + (size_t)(i + 1) * N + k);
                __m256 a2 = _mm256_broadcast_ss(A + (size_t)(i + 2) * N + k);
                __m256 a3 = _mm256_broadcast_ss(A + (size_t)(i + 3) * N + k);
                c00 = _mm256_fmadd_ps(a0, b0, c00); c01 = _mm256_fmadd_ps(a0, b1, c01);
                c10 = _mm256_fmadd_ps(a1, b0, c10); c11 = _mm256_fmadd_ps(a1, b1, c11);
                c20 = _mm256_fmadd_ps(a2, b0, c20); c21 = _mm256_fmadd_ps(a2, b1, c21);
                c30 = _mm256_fmadd_ps(a3, b0, c30); c31 = _mm256_fmadd_ps(a3, b1, c31);
            }
            float* c = C + (size_t)i * N + j;
            _mm256_storeu_ps(c, c00);         _mm256_storeu_ps(c + 8, c01);
            _mm256_storeu_ps(c + N, c10);     _mm256_storeu_ps(c + N + 8, c11);
            _mm256_storeu_ps(c + 2 * N, c20); _mm256_storeu_ps(c + 2 * N + 8, c21);
            _mm256_storeu_ps(c + 3 * N, c30); _mm256_storeu_ps(c + 3 * N + 8, c31);
        }
}

typedef void (*Fn)(const float*, const float*, float*, int);

static int cmp(const void* a, const void* b) { double x = *(const double*)a, y = *(const double*)b; return (x > y) - (x < y); }

// do dung cach: 1 lan khoi dong, R lan do, lay trung vi
static double median_s(Fn f, const float* A, const float* B, float* C, int N, int R) {
    double t[16];
    f(A, B, C, N);
    for (int r = 0; r < R; r++) { double t0 = now(); f(A, B, C, N); t[r] = now() - t0; }
    qsort(t, R, sizeof(double), cmp);
    return t[R / 2];
}

int main(int argc, char** argv) {
    int N = argc > 1 ? atoi(argv[1]) : 1024;               // N chia het cho 16
    size_t n2 = (size_t)N * N;
    float *A = malloc(n2 * 4), *B = malloc(n2 * 4), *C = malloc(n2 * 4), *R = malloc(n2 * 4);
    for (size_t i = 0; i < n2; i++) { A[i] = (float)((i * 7) % 11) / 11.0f - 0.5f; B[i] = (float)((i * 5) % 13) / 13.0f - 0.5f; }
    double flop = 2.0 * N * N * N;
    const char* ten[2] = {"i-k-j (tu vector hoa)", "micro-kernel 4x16 AVX2"};
    Fn fs[2] = {mm_ikj, mm_reg4x16};
    for (int v = 0; v < 2; v++) {
        double s = median_s(fs[v], A, B, v ? C : R, N, 5);
        double maxd = 0;
        if (v) for (size_t i = 0; i < n2; i++) { double d = fabs(C[i] - R[i]); if (d > maxd) maxd = d; }
        printf("%-24s N=%d: trung vi %7.1f ms -> %6.1f GFLOP/s%s", ten[v], N, s * 1e3, flop / s / 1e9, v ? "" : "\n");
        if (v) printf(" | lech lon nhat so voi i-k-j: %.1e\n", maxd);
    }
    free(A); free(B); free(C); free(R);
    return 0;
}
```

Kết quả thật, hai lần chạy (sandbox, 1 luồng):

```bash
i-k-j (tu vector hoa)    N=1024: trung vi   705.5 ms ->    3.0 GFLOP/s
micro-kernel 4x16 AVX2   N=1024: trung vi    88.6 ms ->   24.2 GFLOP/s | lech lon nhat so voi i-k-j: 0.0e+00
i-k-j (tu vector hoa)    N=1024: trung vi   782.0 ms ->    2.7 GFLOP/s
micro-kernel 4x16 AVX2   N=1024: trung vi    83.0 ms ->   25.9 GFLOP/s | lech lon nhat so voi i-k-j: 0.0e+00
```

Chỉ giữ ô C trong thanh ghi đã nhanh khoảng 8–9 lần. Cùng máy, `A @ B` của numpy (OpenBLAS) đo bằng trung vị 9 lần đạt 117,8 GFLOP/s với 1 luồng và 236,8 GFLOP/s với 2 luồng (`OPENBLAS_NUM_THREADS`), thêm khoảng 4,9 lần nữa nhờ chép ô (packing), chia khối theo cache và micro-kernel viết tay cho từng đời CPU. Lệch 0 vì hai bản cộng theo cùng thứ tự k và cùng dùng FMA.

**Liên hệ AI:** cuBLAS và CUTLASS gọi phần việc của một luồng hay một warp là "warp tile" hoặc "thread tile". Ví dụ Tensor Core của `cuda-samples` (`cudaTensorCoreGemm`) dùng ô 128 × 128 cho mỗi block 8 warp, mỗi warp giữ 2 × 4 = 8 mảnh 16 × 16 của C: register tiling ở cấp warp. Khi dùng `torch.compile` hay Triton, bảng "thanh ghi → occupancy" ở trên là lý do autotuner thử nhiều cấu hình ô thay vì chọn cái lớn nhất.

### 3. Nạp vector hoá bằng float4 và yêu cầu căn chỉnh

**Vì sao cần:** sau mục 2, số byte đã đủ ít. Thứ còn lãng phí là số **lệnh**: mỗi lệnh nạp chiếm một lượt phát lệnh mà lẽ ra có thể là một FMA. `float4` là kiểu 16 byte có sẵn của CUDA; nạp nó bằng một lệnh 128 bit (trong SASS là `LDG.E.128` với global, `LDS.128` với shared) thay cho bốn lệnh 32 bit.

**Trực giác:** đi chợ một chuyến xách bốn túi thay vì bốn chuyến mỗi chuyến một túi. Lượng hàng như nhau, số chuyến ít hơn. Điều kiện: bốn túi phải nằm cạnh nhau trên cùng một kệ, và kệ phải bắt đầu đúng vạch: địa chỉ của `float4` phải chia hết cho 16 byte.

**Ví dụ tính tay:**

1. Nạp ô từ global mỗi pha: ô A 128 × 8 và ô B 8 × 128 là 2.048 float cho 256 luồng. Nạp từng float: 8 lệnh mỗi luồng. Nạp float4: 2 lệnh.
2. Một lệnh `float4` của cả warp mang 32 × 16 = 512 byte = 16 sector. Với ô B, 32 luồng cùng hàng `br`, `bc` = 0, 4, …, 124: đúng 512 byte liền nhau. Với ô A, mỗi cặp luồng đọc 32 byte liền nhau của một hàng, 16 hàng = 16 sector. Cả hai dùng hết 100% byte của sector, như coalescing của Bài giảng 1.
3. Đọc shared mỗi bước k: 16 float. Không vector: 16 lệnh cho 64 FMA, FMA chiếm 64 / 80 = 80% số lệnh của vòng trong. Vector: 4 lệnh, FMA chiếm 64 / 68 ≈ 94%. Lab 4 Bước 2 đếm cho cả kernel N = 4096: 5,37 × 10⁸ xuống 1,34 × 10⁸ lệnh đọc shared cấp warp, cùng 68,7 GB.
4. Căn chỉnh: địa chỉ của phần tử (hàng r, cột c) là gốc + 4(r·ld + c) byte, với ld là số float mỗi hàng. Gốc của `cudaMalloc` đã căn sẵn: CUDA Programming Guide (từ bản 3.0, mục Device Memory Accesses) viết địa chỉ do các hàm cấp phát trả về "is always aligned to at least 256 bytes". Bài chỉ đọc câu này qua lời trích trên [diễn đàn NVIDIA](https://forums.developer.nvidia.com/t/256b-aligned-address-in-global-memory/22088), chưa mở được bản Guide hiện hành; ở đây chỉ cần gốc chia hết cho 16. Vậy cần r·ld + c chia hết cho 4 với mọi hàng: c chia hết cho 4 (kernel luôn nạp tại cột 0, 4, 8, …) và ld chia hết cho 4.
5. N = 4096: mọi hàng bắt đầu ở bội của 16.384 byte, đều căn. N = 4095: hàng 1 bắt đầu ở byte 16.380, dư 12. Lệnh 128 bit ở địa chỉ đó làm kernel dừng với lỗi `misaligned address`, và `CUDA_CHECK_LAUNCH` của tuần 11 sẽ báo. Cách sửa: cấp phát mỗi hàng ld = 4096 float (chèn 1 cột đệm), hoặc dùng bản nạp từng float cho ma trận lẻ.

Trong shared, `__align__(16)` bắt mảng bắt đầu ở địa chỉ chia hết cho 16. Mỗi hàng của `AsT` dài 132 float = 528 byte, chia hết cho 16, nên cột đệm không phá căn chỉnh. Nếu đệm 1 cột như bài chuyển vị tuần 12 (129 float = 516 byte), hàng 1 trở đi sẽ lệch và không đọc được bằng float4.

**Công thức** (gốc đã căn 16 byte):

```latex
\text{địa chỉ}(r, c) = \text{gốc} + 4\,(r \cdot ld + c), \qquad \text{float4 hợp lệ} \iff (r \cdot ld + c) \bmod 4 = 0 \;\Leftarrow\; ld \bmod 4 = 0,\; c \bmod 4 = 0
```

**Code** (python, đã chạy; đếm số hàng có địa chỉ đầu hàng không chia hết cho 16 byte):

```python
# align.py — dia chi float4 cua kernel o muc 2 co chia het cho 16 byte khong, voi N va ld khac nhau
def dau_hang_lech(N, ld):                       # bao nhieu hang co dia chi dau hang (byte) khong chia het cho 16
    return sum(((r * ld) * 4) % 16 != 0 for r in range(N))
for N, ld in [(4096, 4096), (4095, 4095), (4095, 4096), (1000, 1000), (1002, 1002)]:
    print(f"N = {N}, ld = {ld}: {dau_hang_lech(N, ld):4d} / {N} hang lech 16 byte; "
          f"vi du hang 1 bat dau o byte {ld * 4} -> du {ld * 4 % 16}")
```

Kết quả thật:

```bash
N = 4096, ld = 4096:    0 / 4096 hang lech 16 byte; vi du hang 1 bat dau o byte 16384 -> du 0
N = 4095, ld = 4095: 3071 / 4095 hang lech 16 byte; vi du hang 1 bat dau o byte 16380 -> du 12
N = 4095, ld = 4096:    0 / 4095 hang lech 16 byte; vi du hang 1 bat dau o byte 16384 -> du 0
N = 1000, ld = 1000:    0 / 1000 hang lech 16 byte; vi du hang 1 bat dau o byte 4000 -> du 0
N = 1002, ld = 1002:  501 / 1002 hang lech 16 byte; vi du hang 1 bat dau o byte 4008 -> du 8
```

Ba phần tư số hàng của N = 4095 bị lệch; chèn một cột đệm (ld = 4096) là hết. Muốn chắc compiler thật sự sinh lệnh 128 bit, xem SASS: `cuobjdump -sass bg2 | grep -c "LDS.128"` (PTX của clang không dùng để kết luận được: ngay cả với header thật của CUDA 12.0, clang tách 32 lần đọc float4 từ shared của vòng k thành 128 lệnh `ld.shared.f32`, còn nvcc có thể làm khác; với header giả thì thêm lý do `float4` của header giả không phải kiểu thật).

**Khác CPU ở đâu:** AVX có hai lệnh nạp: `_mm256_load_ps` đòi địa chỉ chia hết cho 32 byte, `_mm256_loadu_ps` nhận mọi địa chỉ. `mk_cpu.c` ở mục 2 dùng bản `u` nên chạy với mọi N, chỉ có thể chậm đi khi một vector vắt qua hai cache line. Trên GPU không có bản "u" của lệnh 128 bit: ép con trỏ sang `float4*` là bạn hứa với compiler rằng địa chỉ đã căn, hứa sai thì kernel lỗi. Thêm nữa, trên CPU mỗi lệnh vector là việc của một lõi; trên GPU một lệnh `float4` của warp là 32 lần nạp 16 byte, và còn phải coalesced với nhau.

**Liên hệ AI:** tensor PyTorch tạo mới trên GPU có địa chỉ gốc đã căn, nhưng một lát cắt như `x[:, 1:]` bắt đầu lệch 4 byte và có stride không đổi. Kernel tự viết dùng float4 (tuần 15, PyTorch extension) phải kiểm `x.data_ptr() % 16 == 0` và stride, hoặc gọi `.contiguous()` trước. Đó cũng là lý do các chiều của model (d = 384, 4d = 1.536 của tuần 10) nên là bội của 8 hay 16: mọi hàng đều căn và nạp vector được.

### 4. Tensor Core và WMMA

**Vì sao cần:** mục 1–3 đẩy kernel FP32 về phía đỉnh 19,2 TFLOP/s của CUDA core. Tensor Core là một mạch khác trong mỗi SM, chỉ biết nhân ô ma trận nhỏ ở kiểu số ít bit, với đỉnh bf16 khoảng 38,4 TFLOP/s (ước lượng). Tuần 12 đã vẽ nó là mái ngang thứ hai trên roofline, với điểm gãy 85,7 FLOP/byte. Mục này cho thấy cách gọi nó trực tiếp và vì sao gọi trực tiếp thôi thì chưa nhanh.

**Trực giác:** với CUDA core, mỗi luồng làm một FMA, warp làm 32 FMA mỗi lệnh. Với Tensor Core, cả warp cùng giao một việc cỡ lớn: D = A·B + C với A là 16 × 16, B là 16 × 16, C và D là 16 × 16 (phép MMA, matrix multiply-accumulate), tức 16³ = 4.096 FMA trong một lệnh cấp warp. Các ô này nằm trong thanh ghi của 32 luồng dưới dạng **fragment**: mỗi luồng giữ vài phần tử, và luồng nào giữ phần tử nào là việc của phần cứng. Chú thích trong `cudaTensorCoreGemm.cu` của `cuda-samples` viết: "Although the memory access pattern is not specified for that function, each lane in the warp can read one or multiple matrix elements from different matrix rows or columns." Giống việc cả tổ khiêng một cái bàn: không ai khiêng một mình, và phải cùng nhấc một lúc.

API WMMA (namespace `nvcuda::wmma`, header `mma.h`), theo cách `cuda-samples` dùng:

- `wmma::fragment<wmma::matrix_a, 16, 16, 16, __nv_bfloat16, wmma::row_major> fa;` khai báo mảnh A: vai trò (`matrix_a`, `matrix_b`, `accumulator`), kích thước m-n-k, kiểu phần tử, cách xếp trong bộ nhớ. Mảnh `accumulator` không có tham số xếp, kiểu phần tử `float`.
- `wmma::fill_fragment(fc, 0.0f)` gán mọi phần tử của mảnh.
- `wmma::load_matrix_sync(fa, ptr, ldm)` nạp ô 16 × 16 bắt đầu ở `ptr`, mỗi hàng cách nhau `ldm` phần tử. Chú thích của `cuda-samples` nói hàng/cột phải "256-bit aligned, as required by nvcuda::wmma::load\_matrix\_sync": địa chỉ chia hết cho 32 byte.
- `wmma::mma_sync(fd, fa, fb, fc)` tính fd = fa·fb + fc.
- `wmma::store_matrix_sync(ptr, fc, ldm, wmma::mem_row_major)` ghi mảnh kết quả ra bộ nhớ.

Hậu tố `_sync` nghĩa là cả 32 luồng của warp phải cùng gọi với cùng tham số, giống `__shfl_down_sync` của tuần 12: đặt nó trong một `if` mà chỉ một nửa warp đi vào là sai. Ba ví dụ của `cuda-samples` dùng kích thước 16 × 16 × 16 cho `half` (`cudaTensorCoreGemm`) và `__nv_bfloat16` (`bf16TensorCoreGemm`), 16 × 16 × 8 cho `wmma::precision::tf32` (`tf32TensorCoreGemm`, đầu vào vẫn là mảng `float`), cả ba cộng dồn `float`. Bảng đầy đủ các kiểu và kích thước nằm ở mục Warp Matrix Functions của CUDA Programming Guide; bài này không mở được trang đó (trang mới bị cắt trước đoạn WMMA khi tải), nên chỉ đối chiếu với mã nguồn `cuda-samples`. `mma.h` thật của CUDA 12.0 khai báo mảnh bf16 16 × 16 × 16 với cả `row_major` lẫn `col_major` cho A và B, nên `row_major` cho B ở kernel dưới là hợp lệ. Hãy tự mở bảng đó trước khi dùng kích thước khác.

**Ví dụ tính tay:**

1. Một `mma_sync` 16 × 16 × 16 = 4.096 FMA = 8.192 FLOP, gấp 128 lần một lệnh FMA của warp (32 FMA).
2. Đỉnh mỗi SM mỗi chu kỳ: 38,4 × 10¹² / (30 × 2,5 × 10⁹) = 512 FLOP, gấp đôi 256 FLOP của CUDA core (ước lượng, cùng nguồn AI tuần 11). Mỗi SM vậy chỉ xong 512 / 8.192 = 1/16 phép MMA 16 × 16 × 16 mỗi chu kỳ.
3. Kernel WMMA đơn giản dưới đây: mỗi warp mỗi bước k nạp hai ô 16 × 16 bf16 = 2 × 512 = 1.024 byte cho 8.192 FLOP, tức 8 FLOP/byte. Cả kernel N = 4096: (N/16)² warp × N/16 bước × 1.024 byte = 17,2 GB, ngang kernel tiled T = 32 của Bài giảng 1. Nếu mọi byte đó là DRAM: 17,2 GB / 448 GB/s ≈ 38,3 ms, trần 3,6 TFLOP/s = 9% của 38,4. L1 và L2 giúp phần nào (4 warp trong block dùng chung hàng và cột), nhưng cách trần Tensor Core rất xa.
4. Muốn tới điểm gãy 85,7 FLOP/byte thì vẫn phải tiling như mục 2: ô block trong shared, nhiều mảnh mỗi warp. Với bf16 (2 byte), ô block 128 × 128 cho I\_VRAM = 2 · 128 · 128 / (2 · 256) = 64 FLOP/byte: vẫn dưới 85,7, phần còn lại nhờ L2. Đó là cách `compute_gemm` của `cuda-samples` làm: ô 128 × 128 mỗi block 8 warp, mỗi warp 8 mảnh. Chính `cuda-samples` gọi bản không dùng shared của họ là "a less performant version … designed for demonstration purposes only".

Ba kiểu số cho Tensor Core (số bit theo AI tuần 11; sai số là kết quả thật của `prec.py` bên dưới, N = 4096, đầu vào ngẫu nhiên chuẩn):

| Kiểu | Mũ / định trị (bit) | Mảnh WMMA trong `cuda-samples` | Đỉnh RTX 5060 dense | Sai số tương đối trung vị |
| --- | --- | --- | --- | --- |
| tf32 | 8 / 10 | 16 × 16 × 8, đầu vào `float` | ≈ 19,2 TFLOP/s, bằng FP32 (ước lượng từ tỉ lệ của whitepaper) | 2,0 × 10⁻⁴ |
| fp16 (`half`) | 5 / 10 | 16 × 16 × 16 | chưa có số, bài không dùng | như tf32 nếu số không tràn (cùng 10 bit định trị) |
| bf16 | 8 / 7 | 16 × 16 × 16 | ≈ 38,4 TFLOP/s (ước lượng, AI tuần 11) | 1,6 × 10⁻³ |

Trên card GeForce, chỉ bf16 cho tốc độ gấp đôi; tf32 được lợi chủ yếu là đầu vào vẫn là `float`. fp16 mịn hơn bf16 nhưng tràn ở 65.504, nên cần GradScaler khi train (AI tuần 11 mục 4).

**Công thức** (s là số byte mỗi phần tử, 2 với bf16):

```latex
\text{FLOP mỗi } \texttt{mma\_sync} = 2 \cdot 16 \cdot 16 \cdot 16 = 8192, \qquad I_{\text{VRAM}} = \frac{2\,B_M B_N}{s\,(B_M + B_N)}, \qquad \text{cần } I_{\text{VRAM}} \ge \frac{38{,}4 \cdot 10^{12}}{448 \cdot 10^{9}} \approx 85{,}7
```

**Code 1** (CUDA, phần thứ hai của `bg2.cu`, nối ngay sau Code 1 mục 2; chưa biên dịch bằng nvcc; cú pháp đã kiểm bằng clang với cả `mma.h` giả và `mma.h` thật của CUDA 12.0):

```cpp
// ---------------- (2) Tensor Core qua WMMA, bf16 vao, float cong don ----------------
// Block 128 luong = 4 warp xep 2 x 2; moi warp tinh mot o 16 x 16 cua C. Ban don gian: doc thang tu global.
__global__ void mm_wmma_bf16(const __nv_bfloat16* A, const __nv_bfloat16* B, float* C, int N) {
    const int warp = threadIdx.x / 32;
    const int row = (blockIdx.y * 2 + warp / 2) * 16;         // goc tren-trai o C cua warp
    const int col = (blockIdx.x * 2 + warp % 2) * 16;
    wmma::fragment<wmma::matrix_a, 16, 16, 16, __nv_bfloat16, wmma::row_major> fa;
    wmma::fragment<wmma::matrix_b, 16, 16, 16, __nv_bfloat16, wmma::row_major> fb;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> fc;
    wmma::fill_fragment(fc, 0.0f);
    for (int k0 = 0; k0 < N; k0 += 16) {                      // ca 32 luong cua warp cung goi
        wmma::load_matrix_sync(fa, A + (size_t)row * N + k0, N);   // o 16 x 16 cua A, ldm = N
        wmma::load_matrix_sync(fb, B + (size_t)k0 * N + col, N);   // o 16 x 16 cua B
        wmma::mma_sync(fc, fa, fb, fc);                       // fc += fa * fb: 4096 FMA trong 1 lenh cua warp
    }
    wmma::store_matrix_sync(C + (size_t)row * N + col, fc, N, wmma::mem_row_major);
}

__global__ void to_bf16(const float* x, __nv_bfloat16* y, size_t n) {
    size_t i = (size_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) y[i] = __float2bfloat16(x[i]);
}
```

Chỉ số: lưới (N/32) × (N/32) block, mỗi block 2 × 2 warp, mỗi warp một ô 16 × 16, phủ đủ N × N. Căn chỉnh: địa chỉ A + row·N + k0 cách gốc 2(row·N + k0) byte; với N = 4096 và k0 bội của 16, số đó chia hết cho 32 byte. B lấy `row_major` vì dữ liệu của ta lưu theo hàng; `cuda-samples` dùng `col_major` cho B vì họ lưu B theo cột. Kernel đọc đầu vào bf16, nên `main` (mục 6) đổi A, B sang bf16 một lần bằng `to_bf16`, ngoài phần đo giờ.

**Code 2** (python, đã chạy; mô phỏng làm tròn đầu vào về tf32, bf16 rồi cộng dồn fp32, để chọn dung sai khi kiểm):

```python
# prec.py — sai so cua matmul khi dau vao lam tron ve tf32 / bf16, cong don fp32
# Chay: python3 prec.py   (can numpy)
import numpy as np

def round_mantissa(x, p):                     # lam tron ve p bit dinh tri (gan nhat, hoa ve chan), nhu tuan 11 AI
    x = np.asarray(x, dtype=np.float32)
    if p >= 23: return x
    u = x.view(np.uint32).astype(np.uint64)
    drop = 23 - p
    half = (1 << (drop - 1)) - 1 + ((u >> drop) & 1)
    u = ((u + half) >> drop) << drop
    return u.astype(np.uint32).view(np.float32)

n = 4096
rng = np.random.default_rng(1)
idx = np.arange(n * n, dtype=np.int64)
Af = ((idx * 7 % 11) / 11 - 0.5).astype(np.float32).reshape(n, n)  # cung cach khoi tao voi matmul.cu
Bf = ((idx * 5 % 13) / 13 - 0.5).astype(np.float32).reshape(n, n)
rows, cols = rng.integers(0, n, 64), rng.integers(0, n, 64)
ref = np.array([np.dot(Af[i].astype(np.float64), Bf[:, j].astype(np.float64)) for i, j in zip(rows, cols)])
mag = np.array([np.dot(np.abs(Af[i]).astype(np.float64), np.abs(Bf[:, j]).astype(np.float64)) for i, j in zip(rows, cols)])
for name, p in [("fp32", 23), ("tf32", 10), ("bf16", 7)]:
    Ar, Br = round_mantissa(Af, p), round_mantissa(Bf, p)
    got = np.array([np.dot(Ar[i], Br[:, j]) for i, j in zip(rows, cols)])   # tich, cong don fp32
    e = np.abs(got - ref) / mag
    print(f"{name}: sai so lon nhat / sum|a||b| tren 64 o = {e.max():.1e}  (can tren 2 x 2^-(p+1) = {2 * 2.0**-(p + 1):.1e})")

# cung phep do voi so ngau nhien chuan (gan voi trong so/activation that hon)
Ag = rng.standard_normal((n, n)).astype(np.float32); Bg = rng.standard_normal((n, n)).astype(np.float32)
ref = np.array([np.dot(Ag[i].astype(np.float64), Bg[:, j].astype(np.float64)) for i, j in zip(rows, cols)])
for name, p in [("fp32", 23), ("tf32", 10), ("bf16", 7)]:
    Ar, Br = round_mantissa(Ag, p), round_mantissa(Bg, p)
    got = np.array([np.dot(Ar[i], Br[:, j]) for i, j in zip(rows, cols)])
    print(f"ngau nhien {name}: sai so tuong doi trung vi |got-ref|/|ref| = {np.median(np.abs(got - ref) / np.abs(ref)):.1e}")
```

Kết quả thật:

```bash
fp32: sai so lon nhat / sum|a||b| tren 64 o = 2.9e-09  (can tren 2 x 2^-(p+1) = 1.2e-07)
tf32: sai so lon nhat / sum|a||b| tren 64 o = 8.2e-07  (can tren 2 x 2^-(p+1) = 9.8e-04)
bf16: sai so lon nhat / sum|a||b| tren 64 o = 5.5e-06  (can tren 2 x 2^-(p+1) = 7.8e-03)
ngau nhien fp32: sai so tuong doi trung vi |got-ref|/|ref| = 3.0e-08
ngau nhien tf32: sai so tuong doi trung vi |got-ref|/|ref| = 2.0e-04
ngau nhien bf16: sai so tuong doi trung vi |got-ref|/|ref| = 1.6e-03
```

Cách đọc: với dữ liệu khởi tạo của `matmul.cu`, sai số thật nhỏ hơn cận trên rất nhiều vì lỗi làm tròn của các tích triệt tiêu nhau. Với số ngẫu nhiên, tf32 cỡ 10⁻⁴ và bf16 cỡ 10⁻³, khớp AI tuần 11. Vì vậy hàm `check` của `bg2.cu` (mục 6) so |C − ref| với dung sai nhân Σ|a||b|, không nhân |ref|: 10⁻⁴ cho fp32 (như Lab 4), 2 × 10⁻³ cho tf32, 10⁻² cho bf16, đều trên cận trên của cột cuối. Mô phỏng này chỉ làm tròn đầu vào; thứ tự cộng bên trong Tensor Core khác và không được mô phỏng.

**Khác CPU ở đâu:** CPU cho đến AVX-512 vẫn chỉ có lệnh vector: một lệnh FMA làm 8 hoặc 16 phép trên một hàng số, và "ô ma trận" chỉ có trong đầu người viết micro-kernel (8 thanh ghi ymm của `mk_cpu.c`). Một số CPU máy chủ mới của Intel có AMX, lệnh nhân ô ma trận bf16 gần giống Tensor Core; Ryzen 5 4600G không có, và máy ảo dùng khi viết bài cũng không (`/proc/cpuinfo` không có cờ `amx_tile` hay `avx512_bf16`). Trên GPU, Tensor Core có trong mọi SM từ Volta, và cách gọi nó là việc của cả warp, không phải của một luồng: đơn vị làm việc nhảy từ 1 số (luồng) lên một ô 16 × 16 (warp).

**Liên hệ AI:** `torch.autocast("cuda", dtype=torch.bfloat16)` của AI tuần 11 là đường ngắn nhất để mọi `nn.Linear` chạy trên Tensor Core: nó đổi đầu vào sang bf16, cuối cùng gọi đúng loại hàm `cublasGemmEx` của mục 5. Kernel attention viết tay như FlashAttention (tuần 14) thì tự gọi phép MMA cấp warp như `mma_sync`, vì nó cần ghép softmax vào giữa hai phép nhân, điều mà một lời gọi cuBLAS không làm được.

### 5. cuBLAS: cublasSgemm, cublasGemmEx và mẹo Cᵀ = Bᵀ·Aᵀ

**Vì sao cần:** kernel tự viết cần một mốc để so. cuBLAS là thư viện đại số tuyến tính của NVIDIA, đi kèm CUDA Toolkit, có nhiều kernel matmul cho từng đời GPU và cỡ ma trận (Bài giảng 1 mục 5). Lab 4 dùng nó để kiểm đúng sai và làm "100%" khi so tốc độ. Chỗ hay sai nhất khi gọi nó không phải là tốc độ mà là cách xếp ma trận.

**Trực giác:** tài liệu cuBLAS (mục Data Layout) viết: "the cuBLAS library uses column-major storage, and 1-based indexing". cuBLAS đọc bộ đệm theo cột, còn C/C++ và PyTorch xếp theo hàng. Một bộ đệm hàng-chính của ma trận X (M × K), đọc theo cột với ld = K, chính là Xᵀ (K × M). Không cần chép hay chuyển vị gì: chỉ cần nhớ rằng cuBLAS nhìn thấy Aᵀ, Bᵀ, Cᵀ. Muốn C = A·B thì nhờ cuBLAS tính Cᵀ = Bᵀ·Aᵀ: truyền B trước, A sau, đổi chỗ m và n. Kết quả Cᵀ nó ghi theo cột, đọc lại theo hàng là C.

Chữ ký (thứ tự tham số như `cublas_gemm_example.cu` và `cublas_GemmEx_example.cu` trong `CUDALibrarySamples` của NVIDIA):

```cpp
// C(m x n) = alpha * op(A)(m x k) * op(B)(k x n) + beta * C, moi ma tran COT-chinh, ld = so hang cua mang
cublasSgemm(handle, transa, transb, m, n, k, &alpha, A, lda, B, ldb, &beta, C, ldc);
cublasGemmEx(handle, transa, transb, m, n, k, &alpha, A, Atype, lda, B, Btype, ldb,
             &beta, C, Ctype, ldc, computeType, algo);
```

**Ví dụ tính tay** (A 2 × 3, B 3 × 4, lưu theo hàng):

1. A = \[\[1, 2, 3\], \[4, 5, 6\]\], bộ đệm là 1 2 3 4 5 6. cuBLAS đọc theo cột với lda = 3: cột 0 là (1, 2, 3), cột 1 là (4, 5, 6), tức ma trận 3 × 2 = Aᵀ.
2. Nếu gọi thẳng `Sgemm(m = 2, n = 4, k = 3, A, lda = 2, B, ldb = 3, …)`, cuBLAS hiểu sai cả hai ma trận (lda = 2 còn cắt hàng sai chỗ) và ra số vô nghĩa, không báo lỗi.
3. Gọi `Sgemm(m = 4, n = 2, k = 3, B, ldb = 4, A, lda = 3, C, ldc = 4)`: cuBLAS tính Bᵀ (4 × 3) · Aᵀ (3 × 2) = Cᵀ (4 × 2), ghi theo cột. Bộ đệm C là 38 44 50 56 83 98 113 128, đọc theo hàng 2 × 4 là đúng A·B: hàng 0 là 1·1 + 2·5 + 3·9 = 38, …
4. Ma trận vuông N × N: m = n = k = N, mọi ld = N, chỉ còn việc đổi chỗ dB và dA. Đây là lỗi dễ bỏ qua nhất: với ma trận vuông, gọi sai thứ tự (dA trước, dB sau) vẫn chạy, cuBLAS tính Aᵀ·Bᵀ = (B·A)ᵀ theo cột, và đọc lại theo hàng bạn được B·A thay vì A·B. Hàm `check` 64 ô của mục 6 bắt được lỗi này.

Ba lời gọi dùng trong `bg2.cu` (đều đã đổi chỗ A, B):

- FP32 thuần: `cublasSgemm(h, CUBLAS_OP_N, CUBLAS_OP_N, N, N, N, &alpha, dB, N, dA, N, &beta, dC, N)`.
- TF32: cùng lời gọi, trước đó `cublasSetMathMode(h, CUBLAS_TF32_TENSOR_OP_MATH)`. Tài liệu ghi chế độ này: "Enable acceleration of single-precision routines using TF32 tensor cores." Cách khác là `cublasGemmEx` với `CUBLAS_COMPUTE_32F_FAST_TF32`: "Allows the library to use Tensor Cores with TF32 compute for 32-bit floating point input and output matrices."
- bf16: `cublasGemmEx(h, CUBLAS_OP_N, CUBLAS_OP_N, N, N, N, &alpha, dB16, CUDA_R_16BF, N, dA16, CUDA_R_16BF, N, &beta, dC, CUDA_R_32F, N, CUBLAS_COMPUTE_32F, CUBLAS_GEMM_DEFAULT)`: A, B là bf16, C là float, cộng dồn fp32, `alpha` và `beta` là `float`. PyTorch dùng cùng kiểu A, B và cùng cách cộng dồn fp32 cho matmul bf16; với `a16 @ b16` thì C là bf16 (mục 7).

Tạo handle một lần (`cublasCreate`) ở đầu chương trình, không tạo trong vòng đo; liên kết bằng `-lcublas`.

**Công thức:**

```latex
C = A B \iff C^{\mathsf T} = B^{\mathsf T} A^{\mathsf T}, \qquad \texttt{Sgemm}(m{=}N_C,\ n{=}M_C,\ k{=}K,\ B,\ ld{=}N_C,\ A,\ ld{=}K,\ C,\ ld{=}N_C)
```

(M\_C × N\_C là cỡ của C hàng-chính, K là chiều chung.)

**Code** (python, đã chạy; giả lập `cublasSgemm` đọc bộ đệm phẳng theo cột để kiểm mẹo đổi chỗ):

```python
# colmajor.py — meo C^T = B^T A^T cua cuBLAS, mo phong tren bo dem phang
# Chay: python3 colmajor.py   (can numpy)
import numpy as np

def gemm_colmajor(m, n, k, A, lda, B, ldb, C, ldc):
    """Gia lap cublasSgemm(N, N): C(m x n) = A(m x k) . B(k x n), moi ma tran la bo dem PHANG doc theo cot."""
    for j in range(n):
        for i in range(m):
            C[i + j * ldc] = sum(A[i + p * lda] * B[p + j * ldb] for p in range(k))

M, K, N = 2, 3, 4
A = np.arange(1, M * K + 1, dtype=np.float64).reshape(M, K)        # du lieu cua ta: row-major
B = np.arange(1, K * N + 1, dtype=np.float64).reshape(K, N)
a, b = A.ravel(), B.ravel()                                         # bo dem phang dung nhu tren GPU
print("bo dem A (row-major):", a)
AT = a.reshape((K, M), order="F")                                   # doc theo cot, lda = K
print("cuBLAS doc bo dem do (lda = 3) thanh ma tran 3 x 2:\n", AT, "\nbang A^T?", np.array_equal(AT, A.T))

c = np.zeros(M * N)
gemm_colmajor(N, M, K, b, N, a, K, c, N)                            # DOI CHO CO Y: truyen B truoc, A sau; m = N, n = M
print("C dung =\n", A @ B)
print("bo dem C sau goi (B, A), doc lai row-major =\n", c.reshape(M, N))
print("khop:", np.allclose(c.reshape(M, N), A @ B))
```

Kết quả thật:

```bash
bo dem A (row-major): [1. 2. 3. 4. 5. 6.]
cuBLAS doc bo dem do (lda = 3) thanh ma tran 3 x 2:
 [[1. 4.]
 [2. 5.]
 [3. 6.]] 
bang A^T? True
C dung =
 [[ 38.  44.  50.  56.]
 [ 83.  98. 113. 128.]]
bo dem C sau goi (B, A), doc lai row-major =
 [[ 38.  44.  50.  56.]
 [ 83.  98. 113. 128.]]
khop: True
```

**Khác CPU ở đâu:** giao diện CBLAS trên CPU có sẵn tham số đầu tiên `CblasRowMajor` hoặc `CblasColMajor` trong `cblas_sgemm`, nên người gọi không phải nhớ mẹo; numpy còn tự xử lý stride. API cổ điển của cuBLAS không có cờ đó, nên mẹo đổi chỗ là việc của bạn. Khác nữa: trên CPU, BLAS chạy đồng bộ và trả về khi xong; `cublasSgemm` chỉ đẩy kernel vào hàng đợi (stream) rồi trả về ngay, nên đo giờ phải bằng event (mục 6), và lỗi trong kernel của nó chỉ hiện ra ở lần đồng bộ sau.

**Liên hệ AI:** tensor PyTorch xếp theo hàng, vậy mỗi `a @ b` trên GPU đều phải đi qua một phép đổi như trên, hoặc qua cờ `CUBLAS_OP_T`, trước khi gọi cuBLAS. `nn.Linear` tính x·Wᵀ với W lưu (out, in): phần "ᵀ" đó không tốn một lần chép nào, nó chỉ là cờ `transa`/`transb` trong lời gọi.

### 6. Đo GFLOP/s đúng cách và tính MFU

**Vì sao cần:** mỗi bậc tối ưu chỉ có nghĩa khi con số đo đáng tin. Với GPU có năm cách đo sai phổ biến: không đồng bộ nên đo thời gian đẩy lệnh chứ không phải thời gian chạy; tính lần gọi đầu; lấy trung bình khi có lần chậm bất thường; đếm N³ thay vì 2N³; và so bf16 với đỉnh FP32. AI tuần 11 đã gặp hậu quả: một dòng MFU 102,8% do thiếu `synchronize()`.

**Trực giác:** đo như bấm giờ chạy 100 mét. Cho chạy khởi động vài vòng trước (warmup). Bấm giờ bằng đồng hồ đặt ngay ở đường chạy, không phải ở khán đài: `cudaEvent` được ghi vào cùng hàng đợi với kernel, nên nó đánh dấu lúc GPU thật sự bắt đầu và xong. Chạy nhiều lần và lấy lần ở giữa (trung vị): một lần vấp ngã không kéo con số đi như trung bình.

Quy tắc, theo thứ tự:

1. Kiểm đúng trước, đo sau. Kernel sai có thể rất nhanh (ví dụ gọi cuBLAS sai thứ tự ở mục 5).
2. Khởi động 3 lần. Lần gọi đầu có thể gồm việc nạp kernel lên GPU (lazy loading, xem mục Lazy Loading của CUDA Programming Guide) và việc cuBLAS chọn kernel, không phải thời gian tính.
3. Ghi event ngay trước và ngay sau mỗi lần chạy, `cudaEventSynchronize` rồi mới đọc `cudaEventElapsedTime`. Không đưa `cudaMemcpy`, `to_bf16` hay `cublasCreate` vào giữa hai event.
4. R = 21 lần, lấy trung vị. `time_kernel` của Bài giảng 1 lấy trung bình 5 lần bằng một cặp event; cách đó gọn nhưng một lần chậm sẽ lẫn vào kết quả.
5. FLOP = 2N³: mỗi ô C có N phép nhân và N phép cộng (mục 1 Bài giảng 1).
6. So với đỉnh cùng kiểu số: fp32 và tf32 so với 19,2 TFLOP/s, bf16 so với 38,4 (ước lượng). Tỉ lệ đó là MFU của riêng phép nhân ma trận, cùng định nghĩa với AI tuần 11 mục 9.
7. Ghi lại điều kiện: driver, CUDA, N, nhiệt độ và xung (`nvidia-smi`). Xung boost thay đổi theo nhiệt và công suất, nên chính đỉnh cũng xê dịch vài phần trăm.

**Ví dụ tính tay** (thời gian là **giả định** để tập đọc, không phải số đo):

1. N = 4096: 2N³ = 2 × 4096³ = 1,374 × 10¹¹ FLOP = 137,4 GFLOP.
2. Giả sử bản register tiling chạy 12,0 ms: 137,4 / 0,0120 = 11.450 GFLOP/s = 11,45 TFLOP/s. MFU = 11,45 / 19,2 = 59,6%.
3. Giả sử `cublasGemmEx` bf16 chạy 5,0 ms: 27,5 TFLOP/s. So với 38,4 là 71,6%. Nếu lỡ chia cho 19,2 sẽ ra 143%, một con số không thể có: dấu hiệu lấy nhầm đỉnh.
4. Nếu đếm N³ thay vì 2N³, mọi con số trên giảm đúng một nửa, và bạn sẽ nghĩ kernel của mình kém hơn thật.
5. Trung vị so với trung bình: 21 lần đo, 20 lần 12,0 ms và một lần 60 ms (bị chương trình khác chen vào). Trung bình = (20 × 12 + 60) / 21 = 14,3 ms, tụt 16% tốc độ. Trung vị vẫn là 12,0 ms.

**Công thức:**

```latex
\text{GFLOP/s} = \frac{2N^3}{t_{\text{trung vị}} \cdot 10^{9}}, \qquad \text{MFU}_{\text{matmul}} = \frac{2N^3 / t}{\text{đỉnh cùng kiểu số}}
```

**Code 1** (CUDA, phần cuối của `bg2.cu`, nối sau Code 1 mục 4; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang với header giả và với header thật của CUDA 12.0):

```cpp
// ---------------- (3) Do dung cach: khoi dong, R lan rieng re, trung vi ----------------
template <class F>
static float median_ms(F launch, int warm = 3, int R = 21) {
    for (int w = 0; w < warm; w++) launch();
    CUDA_CHECK_LAUNCH();
    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    float t[64];
    for (int r = 0; r < R; r++) {
        CUDA_CHECK(cudaEventRecord(a));
        launch();
        CUDA_CHECK(cudaEventRecord(b));
        CUDA_CHECK(cudaEventSynchronize(b));
        CUDA_CHECK(cudaEventElapsedTime(&t[r], a, b));
    }
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    std::sort(t, t + R);
    return t[R / 2];
}

// Kiem 64 o ngau nhien: |C - ref| <= tol * sum|a||b| (tol theo kieu so: fp32 1e-4, tf32 2e-3, bf16 1e-2)
static int check(const float* A, const float* B, const float* C, int N, double tol) {
    int sai = 0; unsigned s = 12345;
    for (int t = 0; t < 64; t++) {
        s = s * 1103515245u + 12345u; int i = (s >> 8) % N;
        s = s * 1103515245u + 12345u; int j = (s >> 8) % N;
        double ref = 0.0, mag = 0.0;
        for (int k = 0; k < N; k++) {
            double p = (double)A[(size_t)i * N + k] * B[(size_t)k * N + j];
            ref += p; mag += p < 0 ? -p : p;
        }
        double err = C[(size_t)i * N + j] - ref;
        if ((err < 0 ? -err : err) > tol * mag) sai++;
    }
    return sai;
}

int main() {
    const int N = 4096;
    const size_t n2 = (size_t)N * N, bytes = n2 * sizeof(float);
    float *hA = (float*)malloc(bytes), *hB = (float*)malloc(bytes), *hC = (float*)malloc(bytes);
    for (size_t i = 0; i < n2; i++) { hA[i] = (float)((i * 7) % 11) / 11.0f - 0.5f; hB[i] = (float)((i * 5) % 13) / 13.0f - 0.5f; }
    float *dA, *dB, *dC; __nv_bfloat16 *dA16, *dB16;
    CUDA_CHECK(cudaMalloc((void**)&dA, bytes)); CUDA_CHECK(cudaMalloc((void**)&dB, bytes)); CUDA_CHECK(cudaMalloc((void**)&dC, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dA16, n2 * 2)); CUDA_CHECK(cudaMalloc((void**)&dB16, n2 * 2));
    CUDA_CHECK(cudaMemcpy(dA, hA, bytes, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaMemcpy(dB, hB, bytes, cudaMemcpyHostToDevice));
    to_bf16<<<(unsigned)((n2 + 255) / 256), 256>>>(dA, dA16, n2);
    to_bf16<<<(unsigned)((n2 + 255) / 256), 256>>>(dB, dB16, n2);
    CUDA_CHECK_LAUNCH();

    cublasHandle_t h;
    CUBLAS_CHECK(cublasCreate(&h));
    const float alpha = 1.0f, beta = 0.0f;
    const double flop = 2.0 * N * N * N;                      // 2N^3

    struct Row { const char* ten; double peak; double tol; } rows[5] = {
        {"regtile 128x128, 8x8", 19.2e12, 1e-4}, {"WMMA bf16 don gian", 38.4e12, 1e-2},
        {"cublasSgemm fp32", 19.2e12, 1e-4}, {"cublasSgemm TF32", 19.2e12, 2e-3}, {"cublasGemmEx bf16", 38.4e12, 1e-2}};
    for (int v = 0; v < 5; v++) {
        float ms = 0.0f;
        if (v == 0) ms = median_ms([&] { mm_regtile<<<dim3(N / 128, N / 128), 256>>>(dA, dB, dC, N); });
        if (v == 1) ms = median_ms([&] { mm_wmma_bf16<<<dim3(N / 32, N / 32), 128>>>(dA16, dB16, dC, N); });
        if (v == 2 || v == 3) {
            CUBLAS_CHECK(cublasSetMathMode(h, v == 3 ? CUBLAS_TF32_TENSOR_OP_MATH : CUBLAS_DEFAULT_MATH));
            // row-major C = A.B  <=>  column-major C^T = B^T . A^T: truyen B truoc, A sau
            ms = median_ms([&] { CUBLAS_CHECK(cublasSgemm(h, CUBLAS_OP_N, CUBLAS_OP_N, N, N, N, &alpha, dB, N, dA, N, &beta, dC, N)); });
            CUBLAS_CHECK(cublasSetMathMode(h, CUBLAS_DEFAULT_MATH));
        }
        if (v == 4)
            ms = median_ms([&] { CUBLAS_CHECK(cublasGemmEx(h, CUBLAS_OP_N, CUBLAS_OP_N, N, N, N, &alpha,
                dB16, CUDA_R_16BF, N, dA16, CUDA_R_16BF, N, &beta, dC, CUDA_R_32F, N, CUBLAS_COMPUTE_32F, CUBLAS_GEMM_DEFAULT)); });
        CUDA_CHECK(cudaMemcpy(hC, dC, bytes, cudaMemcpyDeviceToHost));
        double gf = flop / (ms * 1e-3) / 1e9;
        printf("%-22s: %7.2f ms -> %8.1f GFLOP/s = %5.1f%% dinh %4.1f TFLOP/s | o sai: %d/64\n",
               rows[v].ten, ms, gf, 100.0 * gf * 1e9 / rows[v].peak, rows[v].peak / 1e12, check(hA, hB, hC, N, rows[v].tol));
    }
    CUBLAS_CHECK(cublasDestroy(h));
    CUDA_CHECK(cudaFree(dA)); CUDA_CHECK(cudaFree(dB)); CUDA_CHECK(cudaFree(dC)); CUDA_CHECK(cudaFree(dA16)); CUDA_CHECK(cudaFree(dB16));
    free(hA); free(hB); free(hC);
    return 0;
}
```

Chưa chạy trên GPU thật. Chương trình cần khoảng 192 MiB RAM và 256 MiB VRAM (ba ma trận float, hai ma trận bf16). Dự đoán trước khi chạy: WMMA đơn giản không chắc nhanh hơn register tiling FP32, vì nó có I = 8 (mục 4); `cublasGemmEx` bf16 nhanh nhất; dòng TF32 gần dòng FP32 vì trên GeForce đỉnh TF32 bằng đỉnh FP32 (AI tuần 11). Cột "ô sai" phải là 0/64 cho mọi dòng trước khi tin cột GFLOP/s.

**Code 2** (python, đã chạy trên CPU sandbox; vì sao lấy trung vị):

```python
# bench_cpu.py — vi sao lay trung vi: do 21 lan A @ B tren CPU (numpy/OpenBLAS), N = 1024
import time, numpy as np
N = 1024
i = np.arange(N * N)
A = (((i * 7) % 11) / 11 - 0.5).astype(np.float32).reshape(N, N)
B = (((i * 5) % 13) / 13 - 0.5).astype(np.float32).reshape(N, N)
ts = []
for r in range(21):                       # lan 0 KHONG khoi dong truoc: de thay lan dau cham
    t0 = time.perf_counter(); A @ B; ts.append(time.perf_counter() - t0)
flop = 2 * N ** 3
g = lambda t: flop / t / 1e9
s = sorted(ts[1:])
print(f"lan dau   : {ts[0] * 1e3:6.2f} ms -> {g(ts[0]):6.1f} GFLOP/s")
print(f"trung binh 21 lan (ca lan dau): {np.mean(ts) * 1e3:6.2f} ms -> {g(np.mean(ts)):6.1f} GFLOP/s")
print(f"trung vi 20 lan sau           : {s[len(s) // 2] * 1e3:6.2f} ms -> {g(s[len(s) // 2]):6.1f} GFLOP/s")
print(f"nhanh nhat / cham nhat        : {s[0] * 1e3:6.2f} / {s[-1] * 1e3:6.2f} ms")
```

Kết quả thật, hai lần chạy:

```bash
lan dau   :  19.02 ms ->  112.9 GFLOP/s
trung binh 21 lan (ca lan dau):  19.00 ms ->  113.0 GFLOP/s
trung vi 20 lan sau           :  18.83 ms ->  114.0 GFLOP/s
nhanh nhat / cham nhat        :  17.72 /  21.14 ms
lan dau   :  19.45 ms ->  110.4 GFLOP/s
trung binh 21 lan (ca lan dau):  18.26 ms ->  117.6 GFLOP/s
trung vi 20 lan sau           :  18.10 ms ->  118.6 GFLOP/s
nhanh nhat / cham nhat        :  17.65 /  19.57 ms
```

Ngay cả trên CPU rảnh, lần nhanh nhất và chậm nhất lệch 11–19%, và hai lần chạy cùng một script cho trung vị khác nhau 4%. Một khác biệt dưới 5% giữa hai kernel vì vậy chưa nói lên gì; hãy chạy cả chương trình vài lần.

**Khác CPU ở đâu:** trên CPU, `A @ B` trả về khi đã tính xong, nên `time.perf_counter()` hai đầu là đủ, và lần đầu chỉ chậm hơn chút ít (số trên). Trên GPU, lời gọi kernel hay cuBLAS trả về ngay khi lệnh vào hàng đợi; đo bằng đồng hồ CPU mà không đồng bộ là đo thời gian đẩy lệnh, vài micro giây. `peak_matmul.py` của AI tuần 11 dùng `torch.cuda.synchronize()` hai bên `perf_counter()`, đúng nhưng tính thêm thời gian đẩy lệnh; với ma trận 4096 phần đó không đáng kể, với ma trận nhỏ thì đáng kể, và khi đó nên dùng event.

**Liên hệ AI:** `peak_matmul.py` (AI tuần 11) là đúng phép đo này viết bằng PyTorch: 3 lần warmup, 20 lần đo, trung vị, 2n³, chia cho 38,4. Con số nó in ra là MFU trần của riêng matmul bf16 trên máy bạn. MFU của cả vòng train (Lab 7 AI tuần 11) luôn thấp hơn con số này, vì ngoài matmul còn softmax, LayerNorm, AdamW, và các ma trận của model nhỏ hơn 4096 nhiều.

### 7. Liên hệ AI: torch.matmul, TF32 và autocast bf16

**Vì sao cần:** trong AI tuần 11 bạn đã bật TF32 và bf16 autocast bằng một dòng PyTorch và đo MFU. Mục này nối mỗi dòng đó với lời gọi cuBLAS cụ thể ở mục 5, để bạn đoán trước được nút nào giúp trên RTX 5060 và nút nào không.

**Trực giác:** `a @ b` trên GPU không chạy kernel nào của PyTorch tự viết; nó chọn kiểu số, chọn cờ chuyển vị, rồi gọi cuBLAS. Docstring của `torch.backends.cuda.preferred_blas_library` trong mã nguồn PyTorch viết: "When PyTorch runs a CUDA BLAS operation it defaults to cuBLAS even if both cuBLAS and cuBLASLt are available." Hàm đó (được ghi là thử nghiệm) cho chọn `"cublas"`, `"cublaslt"` hoặc `"default"` (để PyTorch tự chọn theo heuristic), hay đặt biến môi trường `TORCH_BLAS_PREFER_CUBLASLT=1`. cuBLASLt là API "nhẹ" của cùng thư viện, cho điều khiển chi tiết hơn (bố cục ma trận, phép gộp sau matmul).

Bốn cách gọi trong PyTorch và điều chúng trở thành:

| Trong PyTorch | Trong cuBLAS (mục 5) | Đỉnh RTX 5060 dense |
| --- | --- | --- |
| `a @ b` với tensor float32, `set_float32_matmul_precision("highest")` (mặc định) | phép nhân fp32 thuần, như `cublasSgemm` | 19,2 TFLOP/s |
| như trên với `"high"` | cho phép TF32 trên Tensor Core | ≈ 19,2 (ước lượng, bằng FP32 trên GeForce) |
| `a16 @ b16` với tensor bfloat16 | `cublasGemmEx` với `CUDA_R_16BF`, cộng dồn fp32 | ≈ 38,4 (ước lượng) |
| `a @ b` trong `torch.autocast("cuda", dtype=torch.bfloat16)` | ép a, b sang bf16, rồi như dòng trên | ≈ 38,4, trừ thời gian ép kiểu |

Dòng bf16 có bằng chứng trong mã nguồn: `aten/src/ATen/cuda/CUDABlas.cpp` gọi `cublasGemmEx(handle, opa, opb, m, n, k, &falpha, a, CUDA_R_16BF, lda, b, CUDA_R_16BF, ldb, &fbeta, c, …, ldc, compute_type, CUBLAS_GEMM_DEFAULT_TENSOR_OP)`, với C là `CUDA_R_32F` hoặc `CUDA_R_16BF` tùy kiểu đầu ra, và `alpha`, `beta` là float. Với `a16 @ b16`, đầu ra là tensor bf16 nên C là `CUDA_R_16BF`; chỉ khi đầu ra là float thì mới là cùng tổ hợp kiểu với dòng `cublasGemmEx bf16` của `bg2.cu`.

**Ví dụ tính tay** (N = 4096):

1. TF32 trên RTX 5060: đỉnh ước lượng bằng FP32, nên lý thuyết không nhanh hơn. Nếu đo thấy nhanh hơn, lý do là Tensor Core dễ chạy gần đỉnh hơn CUDA core, không phải đỉnh cao hơn. Đây là dự đoán của AI tuần 11, giờ bạn đo được trực tiếp bằng hai dòng `cublasSgemm` của `bg2.cu`.
2. Chi phí ép kiểu của autocast khi a, b là tensor thường: đọc 2 × 64 MiB float, ghi 2 × 32 MiB bf16 = 192 MiB ≈ 201 MB mỗi lần gọi. Ở 448 GB/s là ≥ 0,45 ms. Nếu matmul bf16 mất 5,0 ms (giả định của mục 6) thì ép kiểu cộng thêm khoảng 9%. Với trọng số của model, autocast có bộ đệm bản bf16 trong một vùng autocast (tham số `cache_enabled`), nên chi phí này nhỏ hơn.
3. MFU của riêng matmul so với cả model: nếu `a16 @ b16` đạt 70% của 38,4 mà vòng train chỉ đạt 20%, phần mất nằm ngoài matmul lớn: ma trận nhỏ (d = 384 của tuần 10), các phép từng phần tử, AdamW (AI tuần 11 mục 5 và 10).

**Code** (python + PyTorch, **chưa chạy**: sandbox không có GPU và không có PyTorch; chỉ đã kiểm cú pháp bằng `python3 -m py_compile`):

```python
# mm_torch.py — torch.matmul goi cuBLAS: do fp32, TF32, bf16 (ep san) va bf16 autocast, N = 4096
# Chay tren PC co GPU: python mm_torch.py
import torch

n = 4096
a = torch.randn(n, n, device="cuda"); b = torch.randn(n, n, device="cuda")
a16, b16 = a.bfloat16(), b.bfloat16()
flop = 2 * n ** 3

def median_ms(f, warm=3, R=21):
    for _ in range(warm): f()
    st = [torch.cuda.Event(enable_timing=True) for _ in range(R)]
    en = [torch.cuda.Event(enable_timing=True) for _ in range(R)]
    for i in range(R):
        st[i].record(); f(); en[i].record()
    torch.cuda.synchronize()
    t = sorted(s.elapsed_time(e) for s, e in zip(st, en))
    return t[R // 2]

def bf16_autocast():
    with torch.autocast("cuda", dtype=torch.bfloat16):
        return a @ b                                # moi lan goi: ep a, b sang bf16 roi moi nhan

rows = []
torch.set_float32_matmul_precision("highest"); rows.append(("fp32 (highest)", median_ms(lambda: a @ b), 19.2))
torch.set_float32_matmul_precision("high");    rows.append(("tf32 (high)", median_ms(lambda: a @ b), 19.2))
torch.set_float32_matmul_precision("highest")
rows.append(("bf16 ep san", median_ms(lambda: a16 @ b16), 38.4))
rows.append(("bf16 autocast", median_ms(bf16_autocast), 38.4))
for name, ms, peak in rows:
    tf = flop / (ms * 1e-3) / 1e12
    print(f"{name:15s}: {ms:6.2f} ms -> {tf:5.1f} TFLOP/s = {100 * tf / peak:4.1f}% cua {peak} (uoc luong)")
```

So bảng này với bảng của `bg2.cu`: dòng `fp32 (highest)` nên gần `cublasSgemm fp32`, `tf32 (high)` gần `cublasSgemm TF32`, `bf16 ep san` gần `cublasGemmEx bf16`. Nếu lệch nhiều, nghi phạm đầu tiên là PyTorch đã chọn cuBLASLt hay một thuật toán khác; thử `torch.backends.cuda.preferred_blas_library("cublas")`. Dòng `bf16 autocast` chậm hơn `bf16 ep san` khoảng thời gian ép kiểu đã tính ở trên.

**Khác CPU ở đâu:** trên CPU, `a @ b` của PyTorch gọi thư viện BLAS của CPU, cùng loại với OpenBLAS mà numpy dùng ở mục 2. `torch.autocast("cpu", dtype=torch.bfloat16)` vẫn có, nhưng Ryzen 5 4600G không có lệnh bf16, nên không có mái ngang thứ hai cao gấp đôi như Tensor Core; lợi ích còn lại chỉ là nửa số byte. Còn `set_float32_matmul_precision`, theo docstring đã trích ở AI tuần 11, chỉ có tác dụng trên CUDA.

**Liên hệ AI:** toàn bộ bài giảng này giải thích con số của `peak_matmul.py`. Tuần 14 viết matmul bằng Triton: bạn chỉ chọn ô shared (mục 1) và kiểu số (mục 4), Triton tự lo thanh ghi, float4 và Tensor Core. Tuần 15 gọi kernel tự viết từ PyTorch, và bảng so với cuBLAS ở đây là cách biết kernel đó có đáng thay `torch.matmul` hay không.

**Nguồn đã mở cho bài này:** [cuda-samples](https://github.com/NVIDIA/cuda-samples) (`cpp/3_CUDA_Features/cudaTensorCoreGemm`, `bf16TensorCoreGemm`, `tf32TensorCoreGemm`); [CUDALibrarySamples](https://github.com/NVIDIA/CUDALibrarySamples) (`cuBLAS/Level-3/gemm`, `cuBLAS/Extensions/GemmEx`); [tài liệu cuBLAS](https://docs.nvidia.com/cuda/cublas/index.html) (Data Layout, `cublasComputeType_t`, `cublasMath_t`; trang bị cắt khi tải nên chữ ký hàm lấy từ CUDALibrarySamples); [mã nguồn PyTorch](https://github.com/pytorch/pytorch) (`torch/backends/cuda/__init__.py`, `aten/src/ATen/cuda/CUDABlas.cpp`); header CUDA 12.0 trong bản sao [tpn/cuda-samples](https://github.com/tpn/cuda-samples) (thư mục `v12.0/include`, chỉ dùng để kiểm cú pháp, không phải nguồn chính thức); [diễn đàn NVIDIA](https://forums.developer.nvidia.com/t/256b-aligned-address-in-global-memory/22088) (trích câu về căn chỉnh 256 byte của Programming Guide 3.0). CUDA Programming Guide bản hiện hành, kể cả mục Warp Matrix Functions, **chưa đối chiếu được**: trang không tải được hoặc bị cắt trước đoạn đó.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "Ô shared to hơn (T lớn hơn) là đủ để đến gần đỉnh." | T chỉ tăng I với VRAM. Mỗi luồng một ô C thì vẫn 0,25 FLOP/byte shared với mọi T, trần khoảng 2,4 TFLOP/s (ước lượng). Phải giữ nhiều ô C trong thanh ghi. | 1, 2 |
| "Occupancy 33% là kernel chậm." | Mỗi luồng có 64 FMA độc lập mỗi bước k (ILP), nên 4 warp mỗi bộ lập lịch đã đủ cho phần tính. Phải đo rồi mới kết luận. | 2 |
| "Khai báo `float acc[8][8]` là chắc chắn nằm trong thanh ghi." | Chỉ khi mọi chỉ số là hằng lúc biên dịch (`#pragma unroll` hết). Nếu không, mảng ra local memory; kiểm `0 bytes spill` bằng `-Xptxas -v`. | 2 |
| "Ép con trỏ sang `float4*` lúc nào cũng được." | Địa chỉ phải chia hết cho 16 byte. Với N = 4095, ba phần tư số hàng lệch và kernel lỗi `misaligned address`; shared đệm 1 cột (129 float) cũng phá căn chỉnh. | 3 |
| "Cứ dùng Tensor Core (WMMA) là nhanh hơn FP32." | Bản WMMA đơn giản chỉ có 8 FLOP/byte: trần khoảng 3,6 TFLOP/s nếu mọi byte là DRAM, 9% của 38,4 (ước lượng). Vẫn phải tiling qua shared như mục 2. | 4 |
| "Gọi `mma_sync` trong một `if` của vài luồng cũng được." | Cả 32 luồng của warp phải cùng gọi với cùng tham số; luồng nào giữ phần tử nào của fragment là việc của phần cứng. | 4 |
| "Ma trận vuông thì thứ tự dA, dB trong `cublasSgemm` không quan trọng." | Truyền dA trước vẫn chạy, không báo lỗi, nhưng đọc theo hàng ra B·A. Phải truyền dB trước; hàm `check` bắt được lỗi này. | 5 |
| "TF32 trên RTX 5060 nhanh gấp đôi FP32." | Trên GeForce, đỉnh TF32 dense ước lượng bằng FP32; chỉ bf16 có đỉnh gấp đôi (38,4, ước lượng). | 4, 7 |
| "Đo một lần bằng đồng hồ CPU là đủ." | Trên GPU phải đo bằng event, khởi động trước, đo nhiều lần lấy trung vị, đếm 2N³ và chia cho đỉnh cùng kiểu số. Một dòng FP32 dưới 7,16 ms là đo sai. | 6 |
| "MFU của `peak_matmul.py` cũng là MFU khi train." | Đó là trần của riêng matmul 4096. Vòng train còn softmax, LayerNorm, AdamW và ma trận nhỏ hơn, nên luôn thấp hơn. | 6, 7 |

## Lab 4 — Nhân ma trận 4096×4096

Lab này nhân hai ma trận float 4096 × 4096 (64 MiB mỗi ma trận) bằng năm kernel tự viết, một kernel Tensor Core tuỳ chọn và cuBLAS, kiểm mọi kết quả với cuBLAS (cuBLAS lại được kiểm với CPU double), rồi đo GFLOP/s = 2N³ / t. Kết luận cần tự thấy bằng số của mình: matmul bị giới hạn bởi tính toán chỉ khi mỗi số đọc vào được dùng lại nhiều lần trong chip. Bản naive dùng lại gần như bằng 0. Tiling bằng shared dùng lại 32 lần. Register tiling dùng lại thêm 8 lần nữa trong thanh ghi. Mỗi bước đẩy số FLOP trên mỗi byte lên, và GFLOP/s đi theo.

Thời lượng: khoảng 150 phút. Cần đọc Bài giảng 1 (đếm FLOP và byte, kernel naive, coalescing, tiling bằng shared) và Bài giảng 2 (register tiling, float4, Tensor Core, cuBLAS) của tuần này, và mục 7 (`ncu`) Bài giảng 1 tuần 12.

Trạng thái kiểm code: `matmul.cu` **chưa biên dịch bằng nvcc** (sandbox không có GPU và nvcc). Phần host và phần device đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall -Wextra` và `--cuda-device-only -fsyntax-only` (clang 18, `--cuda-gpu-arch=sm_90` vì clang 18 chưa biết `sm_120`), cả khi bật và khi tắt phần WMMA (`-DNO_WMMA`), không lỗi, không cảnh báo. Header giả khai báo CUDA Runtime, `float4`, `__syncthreads`, `cublasSgemm`, `__nv_bfloat16` và các hàm `nvcuda::wmma`; vì header đó do lab tự viết, clang chỉ kiểm được rằng code dùng đúng chữ ký mà header giả khai báo. Chữ ký thật được đối chiếu với tài liệu ở Bước 3. `matmul_cpu.c` và `matmul_sim.py` đã chạy thật trên máy sandbox (máy ảo dùng khi viết bài, gcc 13.3, numpy 2.5; số trên máy bạn sẽ khác). **Không có số đo GPU nào trong lab này**: mọi số GPU dưới đây là ước lượng, ghi rõ. Số GPU đo thật duy nhất được nhắc là của Simon Boehm trên RTX A6000.

Lab có bộ file riêng trong `lab4/` (`matmul.cu`, `matmul_cpu.c`, `matmul_sim.py`). Tên file và tên kernel (`mm_v0` … `mm_v4`, `mm_wmma`) khác với `matmul_demo.cu`, `matmul_cpu_demo.c` và `tile_sim.py` của Bài giảng 1.

### Bước 0 — Môi trường

Giống Bước 0 của Lab 3: CUDA Toolkit 12.8 trở lên (12.8 là bản đầu hỗ trợ `sm_120`; nên dùng 13.x), driver ≥ 570 (12.8) hoặc ≥ 580 (13.x), kiểm bằng `nvcc --version` và `nvidia-smi`. Chép `cuda_check.h` của tuần 11 (macro `CUDA_CHECK` và `CUDA_CHECK_LAUNCH`) vào `lab4/`. cuBLAS (`cublas_v2.h`, `libcublas`), `mma.h` và `cuda_bf16.h` đi kèm sẵn CUDA Toolkit, không cần cài thêm.

```bash
mkdir -p lab4 && cd lab4
cp ../tuan11/cuda_check.h .          # file cua tuan 11, khong sua
# PC (Linux hoac WSL2)
nvcc -O3 -arch=sm_120 -lineinfo matmul.cu -o matmul -lcublas
gcc  -O2 -fopenmp matmul_cpu.c -o matmul_cpu
# Windows (x64 Native Tools Command Prompt): nvcc giong tren (them cublas.lib neu linker bao thieu);
# phan CPU dung MinGW gcc nhu tuan 11
```

`-lcublas` là bắt buộc: thiếu nó thì linker báo `undefined reference to cublasSgemm_v2` (header `cublas_v2.h` đổi tên `cublasSgemm` thành `cublasSgemm_v2`). `-lineinfo` không làm chậm kernel; nó giữ số dòng nguồn để trang Source của Nsight Compute chỉ đúng dòng (Bước 5). **Không** thêm `--use_fast_math` hay `-ffast-math`: lab so sai số giữa các bản, và các cờ đó cho trình biên dịch đổi thứ tự phép tính.

**Mac M3:** không có CUDA. Chỉ làm Bước 1 và Bước 2. Biên dịch `matmul_cpu.c` bằng lệnh clang + libomp của Lab 1 tuần 11, đổi tên file:

```bash
OMP="$(brew --prefix libomp)"
clang -O2 -Xpreprocessor -fopenmp -I"$OMP/include" -L"$OMP/lib" -lomp matmul_cpu.c -o matmul_cpu
```

### Bước 1 — Bản CPU: naive, đổi vòng, chia khối, OpenMP

Dữ liệu: `A[i]`, `B[i]` là số giả ngẫu nhiên trong \[−1, 1), tạo bằng một hàm băm của chỉ số `i` (hai hạt giống khác nhau cho A và B), nên CPU, python và GPU có cùng ma trận mà không cần file. Mỗi số có 24 bit nên float biểu diễn đúng tuyệt đối.

Đáp án là phép nhân bằng double. Vì C có số dương lẫn số âm, nhiều ô gần 0, sai số tương đối từng ô vô nghĩa (chia cho số gần 0). Lab dùng **sai số chuẩn hoá**: max |C − R| / max |R| trên toàn bộ ma trận. Với float32 cộng nối tiếp 4096 số, sai số này cỡ 7 × 10⁻⁷ (Bước 2 tính sẵn). Ngưỡng đạt của bản CPU là 10⁻⁵, của bản GPU là 10⁻⁴: rộng hơn sai số làm tròn hàng trăm lần, nhưng một lỗi chỉ số (đọc nhầm hàng, quên một ô) cho sai số cỡ 10⁻² đến 1, nên vẫn bị bắt.

Bốn bản trong `matmul_cpu.c`:

- **naive i-j-k:** vòng trong cùng chạy k, đọc `B[k][j]` theo cột: mỗi bước nhảy N float.
- **đổi vòng i-k-j:** cùng phép tính, vòng trong cùng chạy j, nên `B[k][j]` và `C[i][j]` đều đọc liền nhau. Đây là bài học v0 → v1 của GPU, nhìn từ phía CPU.
- **chia khối 64:** chia k và j thành khối 64, để một khối 64 × 64 float = 16 KiB của B nằm yên trong L1/L2 khi được dùng cho 64 hàng của A. Đây là ý tưởng tile của v2, nhưng "shared" ở CPU là cache, phần cứng tự quản.
- **chia khối + OpenMP:** mỗi luồng nhận một dải 64 hàng của C. Không hai luồng nào ghi chung một ô, nên không cần atomic hay reduction.

```c
// matmul_cpu.c - Lab 4 (phan CPU): C = A x B, ma tran vuong N x N, float, luu theo hang (row-major)
// Linux/Windows MinGW: gcc -O2 -fopenmp matmul_cpu.c -o matmul_cpu
// Chay: ./matmul_cpu 1024    (mac dinh N = 1024; ban naive cham, nen dung N <= 1024)
// KHONG dung -ffast-math, -Ofast, -march=native: muon so sanh 4 cach viet vong lap, khong phai so co compiler
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <omp.h>

// Du lieu giong het matmul.cu: so trong [-1, 1), 24 bit nen float bieu dien dung tuyet doi
static float gen(uint32_t i, uint32_t seed) {
    uint32_t h = (i ^ seed) * 2654435761u;
    h ^= h >> 16;
    return (float)(h & 0xFFFFFFu) / 8388608.0f - 1.0f;
}

// Ban 1: naive i-j-k. Vong trong cung chay k: A[i][k] di lien tiep, B[k][j] nhay N float moi buoc
static void mm_naive(const float *A, const float *B, float *C, int N) {
    for (int i = 0; i < N; i++)
        for (int j = 0; j < N; j++) {
            float s = 0.0f;
            for (int k = 0; k < N; k++) s += A[(size_t)i * N + k] * B[(size_t)k * N + j];
            C[(size_t)i * N + j] = s;
        }
}

// Ban 2: doi thu tu thanh i-k-j. Vong trong cung chay j: B[k][j] va C[i][j] deu lien tiep
// (cung y tuong voi v0 -> v1 tren GPU: cho cac truy cap canh nhau di vao dia chi canh nhau)
static void mm_ikj(const float *A, const float *B, float *C, int N) {
    memset(C, 0, (size_t)N * N * sizeof(float));
    for (int i = 0; i < N; i++)
        for (int k = 0; k < N; k++) {
            float a = A[(size_t)i * N + k];
            for (int j = 0; j < N; j++) C[(size_t)i * N + j] += a * B[(size_t)k * N + j];
        }
}

// Ban 3: chia khoi BS x BS (giong tile shared 32 x 32 cua v2, nhung "shared" o day la cache L1/L2)
#define BS 64
static void mm_block_rows(const float *A, const float *B, float *C, int N, int i0) {
    // Tinh BS hang i0..i0+BS-1 cua C, quet het k va j theo khoi
    for (int k0 = 0; k0 < N; k0 += BS)
        for (int j0 = 0; j0 < N; j0 += BS)
            for (int i = i0; i < i0 + BS && i < N; i++)
                for (int k = k0; k < k0 + BS && k < N; k++) {
                    float a = A[(size_t)i * N + k];
                    float *c = C + (size_t)i * N;
                    const float *b = B + (size_t)k * N;
                    int jend = (j0 + BS < N) ? j0 + BS : N;
                    for (int j = j0; j < jend; j++) c[j] += a * b[j];
                }
}

static void mm_blocked(const float *A, const float *B, float *C, int N) {
    memset(C, 0, (size_t)N * N * sizeof(float));
    for (int i0 = 0; i0 < N; i0 += BS) mm_block_rows(A, B, C, N, i0);
}

// Ban 4: chia khoi + OpenMP. Moi luong nhan mot dai BS hang cua C, khong hai luong ghi chung mot o
static void mm_blocked_omp(const float *A, const float *B, float *C, int N) {
    memset(C, 0, (size_t)N * N * sizeof(float));
    #pragma omp parallel for schedule(static)
    for (int i0 = 0; i0 < N; i0 += BS) mm_block_rows(A, B, C, N, i0);
}

typedef void (*mmf)(const float *, const float *, float *, int);

static int cmp_d(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

// 1 lan khoi dong + reps lan do, tra ve trung vi (ms)
static double median_ms(mmf f, const float *A, const float *B, float *C, int N, int reps) {
    double t[16];
    f(A, B, C, N);
    for (int r = 0; r < reps; r++) {
        double t0 = omp_get_wtime();
        f(A, B, C, N);
        t[r] = (omp_get_wtime() - t0) * 1e3;
    }
    qsort(t, reps, sizeof(double), cmp_d);
    return t[reps / 2];
}

int main(int argc, char **argv) {
    int N = (argc > 1) ? atoi(argv[1]) : 1024;
    size_t nn = (size_t)N * N;
    float *A = malloc(nn * 4), *B = malloc(nn * 4), *C = malloc(nn * 4);
    double *R = malloc(nn * 8);
    if (!A || !B || !C || !R) { printf("Khong du RAM\n"); return 1; }
    for (size_t i = 0; i < nn; i++) { A[i] = gen((uint32_t)i, 0x1234u); B[i] = gen((uint32_t)i, 0xABCDu); }

    // Dap an: nhan bang double (thu tu i-k-j cho nhanh), dung de kiem moi ban float
    memset(R, 0, nn * 8);
    double rmax = 0.0;
    for (int i = 0; i < N; i++)
        for (int k = 0; k < N; k++) {
            double a = A[(size_t)i * N + k];
            for (int j = 0; j < N; j++) R[(size_t)i * N + j] += a * B[(size_t)k * N + j];
        }
    for (size_t i = 0; i < nn; i++) if (fabs(R[i]) > rmax) rmax = fabs(R[i]);

    const double flop = 2.0 * N * (double)N * N;
    const double tol = 1e-5;                   // sai so: max|C - R| / max|R|, giai thich o Buoc 1
    printf("N = %d, %d luong OpenMP, max|C| = %.3f, 2N^3 = %.3g FLOP\n", N, omp_get_max_threads(), rmax, flop);
    printf("%-22s %10s %9s %10s %5s\n", "ban", "ms", "GFLOP/s", "sai so", "dat");

    const char *name[] = {"naive i-j-k", "doi vong i-k-j", "chia khoi 64", "chia khoi 64 + OpenMP"};
    mmf fn[] = {mm_naive, mm_ikj, mm_blocked, mm_blocked_omp};
    for (int v = 0; v < 4; v++) {
        int reps = (v == 0 && N > 512) ? 3 : 5;
        double ms = median_ms(fn[v], A, B, C, N, reps);
        double e = 0.0;
        for (size_t i = 0; i < nn; i++) { double d = fabs((double)C[i] - R[i]); if (d > e) e = d; }
        e /= rmax;
        printf("%-22s %10.2f %9.2f %10.2e %5s\n", name[v], ms, flop / (ms * 1e-3) / 1e9, e, e <= tol ? "DAT" : "SAI");
    }
    free(A); free(B); free(C); free(R);
    return 0;
}
```

Kết quả thật trên **máy sandbox** (máy ảo dùng khi viết bài, `gcc -O2 -Wall -Wextra -fopenmp`, không cảnh báo), lần chạy đầu. Máy ảo dùng chung nên số dao động: lần chạy thứ hai cho naive 0,75 GFLOP/s ở N = 1024 và chỉ 3,5 GFLOP/s cho OpenMP ở N = 512. Máy bạn sẽ ra số khác; cột `dat` mới là thứ phải khớp:

```text
N = 512, 2 luong OpenMP, max|C| = 16.802, 2N^3 = 2.68e+08 FLOP
ban                            ms   GFLOP/s     sai so   dat
naive i-j-k                159.13      1.69   1.08e-06   DAT
doi vong i-k-j              58.93      4.56   1.08e-06   DAT
chia khoi 64                68.66      3.91   1.08e-06   DAT
chia khoi 64 + OpenMP       36.37      7.38   1.08e-06   DAT
N = 1024, 2 luong OpenMP, max|C| = 16.239, 2N^3 = 2.15e+09 FLOP
ban                            ms   GFLOP/s     sai so   dat
naive i-j-k               3368.98      0.64   1.83e-06   DAT
doi vong i-k-j             532.14      4.04   1.83e-06   DAT
chia khoi 64               591.51      3.63   1.83e-06   DAT
chia khoi 64 + OpenMP      340.05      6.32   1.83e-06   DAT
```

Ba điều đọc ra:

1. **Đổi thứ tự vòng nhanh gấp khoảng 6 lần ở N = 1024**, cùng số phép tính. Từ N = 512 lên 1024, bản naive tụt từ 1,69 xuống 0,64 GFLOP/s, còn i-k-j gần như giữ nguyên: một cột của B (1024 cache line 64 B, mỗi line cách nhau 4 KiB) không còn nằm vừa L1 48 KiB.
2. **Chia khối không thắng i-k-j trên sandbox**, thậm chí chậm hơn một chút. Ma trận 1024 × 1024 float = 4 MiB, nằm gọn trong L3 260 MiB của máy này, nên i-k-j đã đọc từ cache sẵn; chia khối chỉ thêm vòng lặp. Trên PC khoá học (Ryzen 5 4600G, L3 8 MB) và với N lớn hơn, chia khối mới bắt đầu có lợi. Bài học: tile chỉ có ích khi dữ liệu không tự vừa cache, và trên GPU thì A, B 4096 gấp 4 lần L2.
3. **Cả bốn bản ra cùng sai số đến từng chữ số** (1,08 × 10⁻⁶ và 1,83 × 10⁻⁶), vì cả bốn đều cộng mỗi ô C\[i\]\[j\] theo đúng thứ tự k = 0, 1, …, N−1. Đổi thứ tự vòng ngoài không đổi thứ tự cộng của từng ô. Trên GPU, v0, v1, v2, v3, v4 cũng cộng theo k tăng dần, nên sai số so với cuBLAS sẽ chỉ do FMA và do cuBLAS cộng theo thứ tự khác.

So với GPU: 6,3 GFLOP/s trên 2 lõi là khoảng 1/3.000 của đỉnh FP32 19,2 TFLOP/s. Ngay cả numpy (OpenBLAS) trên sandbox, 149 GFLOP/s theo Bài giảng 1, cũng chỉ bằng 0,8% đỉnh của RTX 5060.

### Bước 2 — Mô phỏng chỉ số bằng python (trước khi viết kernel)

Kernel v3 và v4 có nhiều phép chia lấy dư trên `threadIdx.x`; sai một chỗ là ghi đè ô của luồng khác hoặc bỏ sót ô, và trên GPU bạn chỉ thấy "SAI" mà không biết vì sao. Vì vậy, trước khi lên GPU, `matmul_sim.py` chạy **đúng công thức chỉ số của từng kernel** cho mọi luồng, bằng numpy, với N = 256:

- **(1)** cho mỗi block: nạp ô A, B vào mảng "shared" bằng chính các biểu thức `idx / BK`, `idx % BK`, `t / 2`, `(t % 2) * 4`… của `matmul.cu`, cộng dồn vào "thanh ghi" theo k, ghi ra C. Script đếm mỗi ô C được ghi bao nhiêu lần (phải đúng 1) và so C với A @ B.
- **(2)** cho một warp: đếm sector 32 B khi đọc VRAM (v0, v1) và số lượt bank khi đọc/ghi shared (v2, v3, v4), theo cách đếm của mục 2 và mục 3 Bài giảng 1 tuần 12.
- **(3)** cho N = 4096: số float mỗi bản đọc từ bộ nhớ global, số float đọc từ shared, và số lệnh shared cấp warp, để có con số dự đoán cho cột `ncu` ở Bước 5.
- **(4)** sai số kỳ vọng của float32 và của bf16, để chọn dung sai ở Bước 3.

```python
# matmul_sim.py - mo phong chi so cua v2, v3, v4 trong matmul.cu bang numpy (khong can GPU)
# Chay: python3 matmul_sim.py
# (1) chay dung cong thuc chi so cua tung kernel cho MOI luong, so ket qua voi A @ B
# (2) dem sector khi mot warp doc VRAM (v0, v1) va so luot bank khi doc/ghi shared (v2, v3, v4)
# (3) dem so float doc tu global (VRAM, qua L1/L2) va tu shared cua moi ban o N = 4096, va so lenh shared
# (4) sai so ky vong cua float32 va bf16, de chon dung sai
import numpy as np

def gen(n, seed):
    i = np.arange(n, dtype=np.uint64)
    h = ((i ^ seed) * 2654435761) & 0xFFFFFFFF
    h ^= h >> 16
    return (h & 0xFFFFFF).astype(np.float32) / np.float32(8388608.0) - np.float32(1.0)

N = 256                                          # chia het cho 128 nhu v3, v4 yeu cau
A = gen(N * N, 0x1234).reshape(N, N)
B = gen(N * N, 0xABCD).reshape(N, N)
R = A.astype(np.float64) @ B.astype(np.float64)
Af, Bf = A.ravel(), B.ravel()

def check(name, C, written):
    err = np.abs(C - R).max() / np.abs(R).max()
    print(f"{name:26s} moi o C ghi dung 1 lan: {'CO' if (written == 1).all() else 'KHONG'}, "
          f"sai so so voi A@B {err:.2e}")

# ---------- (1a) v2: o 32 x 32 ----------
T = 32
C = np.zeros((N, N), np.float32); W = np.zeros((N, N), int)
ty, tx = np.divmod(np.arange(T * T), T)          # block 32 x 32 luong, t = ty*32 + tx
for by in range(N // T):
    for bx in range(N // T):
        row, col = by * T + ty, bx * T + tx
        s = np.zeros(T * T, np.float32)
        for k0 in range(0, N, T):
            As = np.zeros((T, T), np.float32); Bs = np.zeros((T, T), np.float32)
            As[ty, tx] = Af[row * N + k0 + tx]   # As[ty][tx] = A[row*N + k0 + tx]
            Bs[ty, tx] = Bf[(k0 + ty) * N + col] # Bs[ty][tx] = B[(k0+ty)*N + col]
            for k in range(T):
                s = s + As[ty, k] * Bs[k, tx]
        C[row, col] = s; W[row, col] += 1
check("v2 tiled 32x32", C, W)

# ---------- (1b) v3: o 128 x 128, BK = 8, moi luong 8 x 8, hang/cot xen ke ----------
BM = BN = 128; BK = 8; TM = TN = 8
t = np.arange(256); tx, ty = t % 16, t // 16
mm = np.arange(TM)
C = np.zeros((N, N), np.float32); W = np.zeros((N, N), int)
for by in range(N // BM):
    for bx in range(N // BN):
        acc = np.zeros((256, TM, TN), np.float32)
        for k0 in range(0, N, BK):
            As = np.zeros((BM, BK), np.float32); Bs = np.zeros((BK, BN), np.float32)
            for i in range(4):
                idx = t + i * 256
                r, c = idx // BK, idx % BK
                As[r, c] = Af[(by * BM + r) * N + k0 + c]
                r, c = idx // BN, idx % BN
                Bs[r, c] = Bf[(k0 + r) * N + bx * BN + c]
            for k in range(BK):
                ra = As[ty[:, None] + 16 * mm[None, :], k]           # (256, 8)
                rb = Bs[k, tx[:, None] + 16 * mm[None, :]]           # (256, 8)
                acc = acc + ra[:, :, None] * rb[:, None, :]
        rows = by * BM + ty[:, None] + 16 * mm[None, :]
        cols = bx * BN + tx[:, None] + 16 * mm[None, :]
        C[rows[:, :, None], cols[:, None, :]] = acc
        np.add.at(W, (np.broadcast_to(rows[:, :, None], acc.shape), np.broadcast_to(cols[:, None, :], acc.shape)), 1)
check("v3 register tile 8x8", C, W)

# ---------- (1c) v4: float4, A chuyen vi vao AsT[BK][BM+4] ----------
PAD = 4
def map4(i, base):                               # i = 0..7 -> base*4 + i hoac 64 + base*4 + i - 4
    return np.where(i < 4, base * 4 + i, 64 + base * 4 + (i - 4))
ra_r, ra_c = t // 2, (t % 2) * 4
rb_r, rb_c = t // 32, (t % 32) * 4
C = np.zeros((N, N), np.float32); W = np.zeros((N, N), int)
for by in range(N // BM):
    for bx in range(N // BN):
        acc = np.zeros((256, TM, TN), np.float32)
        for k0 in range(0, N, BK):
            AsT = np.zeros((BK, BM + PAD), np.float32); Bs = np.zeros((BK, BN), np.float32)
            for j in range(4):                   # 1 float4 cua A -> 4 o cua AsT (chuyen vi)
                AsT[ra_c + j, ra_r] = Af[(by * BM + ra_r) * N + k0 + ra_c + j]
                Bs[rb_r, rb_c + j] = Bf[(k0 + rb_r) * N + bx * BN + rb_c + j]
            for k in range(BK):
                ra = AsT[k, map4(mm[None, :], ty[:, None])]
                rb = Bs[k, map4(mm[None, :], tx[:, None])]
                acc = acc + ra[:, :, None] * rb[:, None, :]
        rows = by * BM + map4(mm[None, :], ty[:, None])
        cols = bx * BN + map4(mm[None, :], tx[:, None])
        C[rows[:, :, None], cols[:, None, :]] = acc
        np.add.at(W, (np.broadcast_to(rows[:, :, None], acc.shape), np.broadcast_to(cols[:, None, :], acc.shape)), 1)
check("v4 8x8 + float4", C, W)

# ---------- (2) sector VRAM va bank shared cho MOT warp (luong 0..31) ----------
lane = np.arange(32)
def sectors(addr_float):                         # so sector 32 byte khac nhau
    return len(np.unique((addr_float * 4) // 32))
def bank_ways(addr_float):                       # so dia chi khac nhau lon nhat tren cung mot bank
    d = {}
    for a in np.unique(addr_float):
        d.setdefault(a % 32, set()).add(a)
    return max(len(v) for v in d.values())
NN = 4096
print(f"\n(2) mot warp, N = {NN}, o vong lap k = 0")
# v0: block (32, 8), threadIdx.x -> hang; v1: threadIdx.x -> cot (luong 0..31 cung threadIdx.y = 0)
print(f"v0 doc A[row*N+k]: {sectors(lane * NN):2d} sector, doc B[k*N+col]: {sectors(np.zeros(32, int)):2d}, "
      f"ghi C[row*N+col]: {sectors(lane * NN):2d}")
print(f"v1 doc A[row*N+k]: {sectors(np.zeros(32, int)):2d} sector, doc B[k*N+col]: {sectors(lane):2d}, "
      f"ghi C[row*N+col]: {sectors(lane):2d}")
k = 5
print(f"v2 doc As[ty][k]: {bank_ways(0 * 32 + k + 0 * lane)}-way (broadcast), doc Bs[k][tx]: {bank_ways(k * 32 + lane)}-way")
w_ty, w_tx = lane // 16, lane % 16              # warp 0 cua v3/v4: ty = 0..1, tx = 0..15
print(f"v3 doc As[ty+16m][k]: {bank_ways((w_ty + 16 * 3) * BK + k)}-way, "
      f"doc Bs[k][tx+16n]: {bank_ways(k * BN + w_tx + 16 * 3)}-way; "
      f"neu cot lien tiep tx*8+n: {bank_ways(k * BN + w_tx * 8 + 3)}-way")
for pad in (0, 4):
    worst = max(bank_ways((ra_c[:32] + j) * (BM + pad) + ra_r[:32]) for j in range(4))
    print(f"v4 ghi chuyen vi AsT[c+j][r], so cot {BM + pad}: {worst}-way")

# ---------- (3) so float doc tu VRAM va tu shared, N = 4096 ----------
n3 = NN ** 3
print(f"\n(3) N = {NN}: 2N^3 = {2 * n3:.3e} FLOP; doc ly tuong 3 ma tran = {3 * NN * NN * 4 / 1e6:.0f} MB")
rows = [("v1 naive", 2 * n3, 0),                  # moi FMA doc 1 A + 1 B tu VRAM/L1/L2
        ("v2 tiled 32", 2 * n3 // T, 2 * n3),     # moi luong 2 lan doc shared moi FMA
        ("v3 128x128, 8x8", n3 // BM + n3 // BN, n3 * (TM + TN) // (TM * TN)),
        ("v4 (nhu v3)", n3 // BM + n3 // BN, n3 * (TM + TN) // (TM * TN))]
for name, g, s in rows:
    print(f"{name:16s}: doc global {g * 4 / 1e9:8.1f} GB = {2 * n3 / (g * 4):6.2f} FLOP/byte; "
          f"doc shared {s * 4 / 1e9:7.1f} GB" + ("" if s == 0 else f" = {2 * n3 / (s * 4):4.2f} FLOP/byte shared"))
# so LENH shared cap warp (= so lenh moi luong x so luong / 32), neu compiler khong gop lenh doc
nb3 = (NN // BM) * (NN // BN) * 256              # so luong cua v3/v4
lenh = [("v2", 64 * (NN // T) * NN * NN, 2 * (NN // T) * NN * NN),
        ("v3", 128 * (NN // BK) * nb3, 8 * (NN // BK) * nb3),
        ("v4", 32 * (NN // BK) * nb3, 5 * (NN // BK) * nb3)]
for name, ld, st in lenh:
    print(f"{name}: lenh doc shared cap warp {ld / 32:.3e}, lenh ghi shared {st / 32:.3e}")

# ---------- (4) sai so ky vong ----------
rng = np.random.default_rng(0)
NB = 4096
A4 = gen(NB * NB, 0x1234).reshape(NB, NB); B4 = gen(NB * NB, 0xABCD).reshape(NB, NB)
ii = rng.integers(0, NB, 64); jj = rng.integers(0, NB, 64)
a, b = A4[ii, :], B4[:, jj].T                     # 64 cap hang/cot
ref = (a.astype(np.float64) * b.astype(np.float64)).sum(1)
acc = np.zeros(64, np.float32)
for kk in range(NB): acc = acc + a[:, kk] * b[:, kk]   # cong float32 noi tiep theo k, nhu v1
def bf16(x):
    u = x.astype(np.float32).view(np.uint32).astype(np.uint64)
    u = ((u + 0x7FFF + ((u >> 16) & 1)) & 0xFFFF0000).astype(np.uint32)
    return u.view(np.float32)
ref16 = (bf16(a).astype(np.float64) * bf16(b).astype(np.float64)).sum(1)
cmax = np.abs(A4[:512].astype(np.float64) @ B4[:, :512].astype(np.float64)).max()
print(f"\n(4) N = {NB}, 64 o ngau nhien; max|C| tren goc 512x512 = {cmax:.2f}")
print(f"float32 cong noi tiep : max|loi| / max|C| = {np.abs(acc - ref).max() / cmax:.2e}")
print(f"bf16 dau vao, cong FP32: max|loi| / max|C| = {np.abs(ref16 - ref).max() / cmax:.2e}")
```

Kết quả thật (python 3, numpy 2.5, khoảng 1 giây trên sandbox):

```text
v2 tiled 32x32             moi o C ghi dung 1 lan: CO, sai so so voi A@B 6.53e-07
v3 register tile 8x8       moi o C ghi dung 1 lan: CO, sai so so voi A@B 6.53e-07
v4 8x8 + float4            moi o C ghi dung 1 lan: CO, sai so so voi A@B 6.53e-07

(2) mot warp, N = 4096, o vong lap k = 0
v0 doc A[row*N+k]: 32 sector, doc B[k*N+col]:  1, ghi C[row*N+col]: 32
v1 doc A[row*N+k]:  1 sector, doc B[k*N+col]:  4, ghi C[row*N+col]:  4
v2 doc As[ty][k]: 1-way (broadcast), doc Bs[k][tx]: 1-way
v3 doc As[ty+16m][k]: 1-way, doc Bs[k][tx+16n]: 1-way; neu cot lien tiep tx*8+n: 4-way
v4 ghi chuyen vi AsT[c+j][r], so cot 128: 2-way
v4 ghi chuyen vi AsT[c+j][r], so cot 132: 1-way

(3) N = 4096: 2N^3 = 1.374e+11 FLOP; doc ly tuong 3 ma tran = 201 MB
v1 naive        : doc global    549.8 GB =   0.25 FLOP/byte; doc shared     0.0 GB
v2 tiled 32     : doc global     17.2 GB =   8.00 FLOP/byte; doc shared   549.8 GB = 0.25 FLOP/byte shared
v3 128x128, 8x8 : doc global      4.3 GB =  32.00 FLOP/byte; doc shared    68.7 GB = 2.00 FLOP/byte shared
v4 (nhu v3)     : doc global      4.3 GB =  32.00 FLOP/byte; doc shared    68.7 GB = 2.00 FLOP/byte shared
v2: lenh doc shared cap warp 4.295e+09, lenh ghi shared 1.342e+08
v3: lenh doc shared cap warp 5.369e+08, lenh ghi shared 3.355e+07
v4: lenh doc shared cap warp 1.342e+08, lenh ghi shared 2.097e+07

(4) N = 4096, 64 o ngau nhien; max|C| tren goc 512x512 = 36.95
float32 cong noi tiep : max|loi| / max|C| = 6.92e-07
bf16 dau vao, cong FP32: max|loi| / max|C| = 2.60e-03
```

Cách đọc:

1. **Ba ánh xạ chỉ số đúng.** Mỗi ô C được ghi đúng một lần, và sai số so với A @ B là 6,5 × 10⁻⁷, ngang làm tròn float32. Ba bản cho cùng một số vì cả ba cộng theo k tăng dần. numpy tính `acc + ra * rb` thành nhân rồi cộng, còn GPU dùng FMA, nên trên GPU chữ số cuối có thể khác chút.
2. **v0 tốn 32 + 1 sector cho mỗi bước k của một warp, v1 tốn 1 + 4.** Đúng tỉ lệ 33 / 5 của Bài giảng 1. Trên GPU thật, L1 giữ lại phần còn lại của sector A\[row\]\[k … k+7\], nên v0 không chậm đúng 6,6 lần; Boehm đo 6,4 lần trên A6000.
3. **v3 đọc shared không conflict nhờ hàng/cột xen kẽ.** Luồng (ty, tx) giữ cột tx, tx + 16, …, tx + 112, nên 16 luồng của nửa warp đọc 16 ô liền nhau. Nếu giao cho mỗi luồng 8 cột liền nhau (tx·8 … tx·8 + 7), 16 luồng đọc 16 ô cách nhau 8 float, chỉ rơi vào 4 bank: **4-way conflict**. `As[ty + 16m][k]` chỉ có 2 địa chỉ khác nhau trong warp (ty = 0, 1), phát chung.
4. **v4 cần cột đệm.** Khi ghi chuyển vị 4 float của A vào `AsT[c + j][r]`, hai luồng t và t + 1 có cùng r, c lệch 4. Với 128 cột, địa chỉ cách nhau 4 · 128 = 512 float, cùng bank: **2-way**. Thêm 4 cột (132) thì lệch 16 bank, hết conflict. Đọc `AsT[k][ty*4]` bằng float4 vẫn thẳng hàng 16 byte vì 132 · 4 = 528 chia hết cho 16.
5. **Số float đọc từ global giảm 32 lần rồi 4 lần nữa.** v1 đọc 550 GB (số của Bài giảng 1, phần lớn trúng L1/L2), v2 đọc 17,2 GB (8 FLOP/byte), v3/v4 đọc 4,3 GB (32 FLOP/byte, gần điểm gãy 43 của RTX 5060). Ở shared, v2 tốn một lần đọc shared cho mỗi FLOP (0,25 FLOP/byte shared); v3 tốn 16 lần đọc cho 64 FMA, tức 2 FLOP/byte shared, gấp 8 lần. Đó là lý do register tiling thắng: nút thắt của v2 không còn là VRAM mà là shared.
6. **v4 không giảm byte mà giảm số lệnh.** Cùng 68,7 GB đọc shared, nhưng 1,34 × 10⁸ lệnh float4 thay vì 5,37 × 10⁸ lệnh float. Các số lệnh này là **dự đoán khi compiler không tự gộp lệnh**; nvcc có thể tự gộp `As[ty][0..31]` của v2 hay `As[r][0..7]` của v3 thành lệnh 128 bit, nên số `ncu` thật có thể thấp hơn.
7. **Dung sai.** float32 cộng nối tiếp 4096 số lệch cỡ 7 × 10⁻⁷ (chuẩn hoá theo max |C|); bf16 làm tròn A, B về 8 bit định trị nên lệch 2,6 × 10⁻³ dù cộng bằng FP32. Lab dùng 10⁻⁴ cho các bản FP32 và 2 × 10⁻² cho WMMA bf16: rộng gấp vài chục đến vài trăm lần sai số làm tròn, nhưng một lỗi chỉ số cho sai số cỡ 10⁻¹ trở lên.

### Bước 3 — Bản GPU: matmul.cu

File này là bản riêng của lab, đặt trong `lab4/`. Các phần của file:

- **v0, v1 (naive):** mỗi luồng một ô C, block 32 × 8 = 256 luồng. Hai kernel chỉ khác hai dòng đầu: v0 cho `threadIdx.x` chạy theo hàng (cách A của Bài giảng 1), v1 cho `threadIdx.x` chạy theo cột (cách B).
- **v2 (tiled 32 × 32):** block 32 × 32 = 1.024 luồng, hai ô shared 4 KB. Mỗi vòng k0 cả block nạp một ô của A và một ô của B, `__syncthreads()`, mỗi luồng cộng 32 tích, `__syncthreads()` lần nữa. Chú ý: RTX 5060 cho tối đa 1.536 luồng mỗi SM, nên block 1.024 luồng chỉ đặt được 1 block/SM, occupancy tối đa 67%.
- **v3 (register tiling 8 × 8):** block 256 luồng tính ô 128 × 128 của C, mỗi luồng 64 ô trong 64 thanh ghi `acc`. Mỗi vòng k0 nạp ô A 128 × 8 và ô B 8 × 128 (8 KB shared). Mỗi bước k, luồng đọc 8 số của A và 8 số của B vào thanh ghi `ra`, `rb` rồi làm 64 phép FMA. Hàng và cột của luồng xen kẽ (ty, ty + 16, …) để đọc shared không conflict (Bước 2).
- **v4 (float4, tuỳ chọn):** cùng ô và cùng 64 FMA mỗi bước như v3, nhưng nạp VRAM, đọc shared và ghi C bằng lệnh 128 bit. A được chép chuyển vị vào `AsT[k][hàng]` (đệm 4 cột) để 4 hàng liền nhau của một cột A nằm cạnh nhau. Mỗi luồng giữ hai nhóm 4 hàng (ty·4 … ty·4 + 3 và 64 + ty·4 …) và hai nhóm 4 cột.
- **cuBLAS:** `cublasSgemm`, chạy trước, làm đáp án cho mọi bản khác và làm mốc "tốt nhất có thể có" trên CUDA core FP32. Bản thân cuBLAS được kiểm với CPU double: toàn bộ C nếu N ≤ 512, 256 ô ngẫu nhiên nếu N = 4096 (256 × 4096 phép nhân, chưa tới 1 giây).
- **WMMA bf16 (tuỳ chọn):** mỗi warp tính ô 16 × 16 của C bằng Tensor Core, đầu vào bf16, cộng dồn float. Đây là bản đơn giản nhất, đọc thẳng từ VRAM không qua shared, nên chỉ để thấy API và sai số của bf16, không phải để đuổi trần Tensor Core.

**cuBLAS và thứ tự theo cột.** Tài liệu [cuBLAS](https://docs.nvidia.com/cuda/cublas) (mục 1.1) ghi: "the cuBLAS library uses column-major storage, and 1-based indexing", và leading dimension là số hàng của ma trận đã cấp phát. Chữ ký được dùng: `cublasSgemm(handle, transa, transb, m, n, k, &alpha, A, lda, B, ldb, &beta, C, ldc)`, tính C = alpha · op(A) · op(B) + beta · C với C là m × n theo cột. Thứ tự tham số này đối chiếu với mẫu [cublas\_gemm\_example.cu của NVIDIA/CUDALibrarySamples](https://github.com/NVIDIA/CUDALibrarySamples/blob/master/cuBLAS/Level-3/gemm/cublas_gemm_example.cu), gọi `cublasDgemm(cublasH, transa, transb, m, n, k, &alpha, d_A, lda, d_B, ldb, &beta, d_C, ldc)` (Sgemm cùng thứ tự, chỉ khác kiểu float). Chữ ký đầy đủ nằm ở mục 2.7.1 `cublas<t>gemm()` của tài liệu, hoặc trong `cublas_api.h` của Toolkit trên máy bạn.

Mẹo không cần chuyển vị: một mảng row-major N × N, khi cuBLAS đọc theo cột, chính là ma trận chuyển vị của nó. Ta muốn C = A · B theo hàng, tức Cᵀ = Bᵀ · Aᵀ theo cột. Nhưng Bᵀ và Aᵀ theo cột lại chính là mảng `dB`, `dA` nguyên vẹn. Vậy gọi Sgemm với `dB` ở vị trí thứ nhất, `dA` ở vị trí thứ hai, `CUBLAS_OP_N` cho cả hai: kết quả ghi theo cột là Cᵀ, tức đúng C theo hàng. Với ma trận không vuông C (M × N) = A (M × K) · B (K × N), lời gọi là `m = N, n = M, k = K, lda = N, ldb = K, ldc = N`. Nếu để `dA` trước `dB`, cuBLAS tính Aᵀ·Bᵀ = (B·A)ᵀ theo cột, nên đọc lại theo hàng bạn nhận B·A thay vì A·B, và cột "Đạt" sẽ báo SAI ngay ở dòng kiểm bằng CPU, vì vậy dòng kiểm đó được in trước mọi thứ.

`cublasSetMathMode(h, CUBLAS_DEFAULT_MATH)`: theo tài liệu, chế độ mặc định dùng Tensor Core khi có thể nhưng đòi độ chính xác ít nhất bằng kiểu đã yêu cầu; TF32 cho FP32 là chế độ riêng `CUBLAS_TF32_TENSOR_OP_MATH` phải bật thêm. Tài liệu không nói thẳng "Sgemm mặc định không dùng TF32"; đó là suy ra từ bảng chế độ. Muốn chắc, chạy với biến môi trường `NVIDIA_TF32_OVERRIDE=0` (tài liệu: "cuBLAS will not accelerate single-precision computations with TF32 tensor cores"). Nếu cuBLAS đã dùng TF32 thì số của nó không còn là mốc FP32 công bằng, và sai số của các bản khác so với nó sẽ tăng lên cỡ 10⁻³.

**WMMA.** Cách khai báo fragment và bốn hàm `fill_fragment`, `load_matrix_sync`, `mma_sync`, `store_matrix_sync` lấy theo mẫu `bf16TensorCoreGemm.cu` của NVIDIA cuda-samples ([mã nguồn trên GitHub](https://github.com/NVIDIA/cuda-samples/blob/master/cpp/3_CUDA_Features/bf16TensorCoreGemm/bf16TensorCoreGemm.cu)): `#include <mma.h>`, `#include <cuda_bf16.h>`, `using namespace nvcuda;`, fragment `matrix_a`/`matrix_b` kiểu `__nv_bfloat16` kích thước 16 × 16 × 16, accumulator kiểu `float`. Mẫu đó dùng B `col_major`; lab dùng B `row_major` vì B của ta lưu theo hàng. bf16 WMMA cần compute capability 8.0 trở lên (mẫu thoát nếu `deviceProp.major < 8`, báo "requires SM 8.0 or higher"); RTX 5060 là 12.0. Nếu nvcc báo lỗi ở phần này, thêm `-DNO_WMMA` để làm tiếp phần còn lại.

**Cách đo.** Giống Lab 3: mỗi bản chạy 2 lần khởi động rồi 11 lần đo (v0: 1 + 3, v1: 1 + 5 vì chậm), mỗi lần một cặp `cudaEventRecord` quanh đúng lần gọi kernel, `cudaEventSynchronize(b)`, lấy **trung vị**. GFLOP/s = 2N³ / t, cột "%dinh" chia cho 19.200 GFLOP/s (WMMA chia cho 38.400, một con số ước lượng, xem Bước 4). Trước mỗi bản, C được xoá về 0: nếu kernel không chạy, bạn thấy SAI chứ không thấy ĐẠT nhờ kết quả còn sót của bản trước. Trần thời gian để so: 137,4 GFLOP / 19,2 TFLOP/s = **7,16 ms**. Không dòng FP32 nào được nhanh hơn số này; nhanh hơn là đo sai (hoặc cuBLAS đã dùng TF32).

```cpp
// matmul.cu - Lab 4: C = A x B, ma tran vuong N x N float, luu theo hang (row-major)
// Bien dich: nvcc -O3 -arch=sm_120 -lineinfo matmul.cu -o matmul -lcublas
// Chay:      ./matmul            (N = 4096)
//            ./matmul 512        (N nho: kiem them bang CPU double tren toan bo C)
// Khong lam phan WMMA: them -DNO_WMMA. N phai chia het cho 128 (v3, v4, WMMA khong kiem bien).
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cublas_v2.h>
#include "cuda_check.h"
#ifndef NO_WMMA
#include <mma.h>
#include <cuda_bf16.h>
#endif

// cuBLAS tra ve cublasStatus_t chu khong phai cudaError_t, nen can macro rieng
#define CUBLAS_CHECK(call)                                                  \
    do {                                                                    \
        cublasStatus_t st_ = (call);                                        \
        if (st_ != CUBLAS_STATUS_SUCCESS) {                                 \
            fprintf(stderr, "cuBLAS loi %d tai %s:%d: %s\n", (int)st_,      \
                    __FILE__, __LINE__, #call);                             \
            exit(EXIT_FAILURE);                                             \
        }                                                                   \
    } while (0)

// Du lieu giong het matmul_cpu.c: so trong [-1, 1)
static float gen(uint32_t i, uint32_t seed) {
    uint32_t h = (i ^ seed) * 2654435761u;
    h ^= h >> 16;
    return (float)(h & 0xFFFFFFu) / 8388608.0f - 1.0f;
}

// ---------- v0: naive, coalescing SAI ----------
// threadIdx.x chay theo HANG: 32 luong cua mot warp doc A va ghi C o 32 hang khac nhau
__global__ void mm_v0(const float* __restrict__ A, const float* __restrict__ B,
                      float* __restrict__ C, int N) {
    int row = blockIdx.x * blockDim.x + threadIdx.x;
    int col = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < N && col < N) {
        float s = 0.0f;
        for (int k = 0; k < N; k++) s += A[(size_t)row * N + k] * B[(size_t)k * N + col];
        C[(size_t)row * N + col] = s;
    }
}

// ---------- v1: naive, coalescing DUNG ----------
// Chi doi vai tro x va y: threadIdx.x chay theo COT, 32 luong doc 32 float lien tiep cua B
__global__ void mm_v1(const float* __restrict__ A, const float* __restrict__ B,
                      float* __restrict__ C, int N) {
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < N && col < N) {
        float s = 0.0f;
        for (int k = 0; k < N; k++) s += A[(size_t)row * N + k] * B[(size_t)k * N + col];
        C[(size_t)row * N + col] = s;
    }
}

// ---------- v2: tiling bang shared memory, o 32 x 32 ----------
// Block 32 x 32 luong tinh o 32 x 32 cua C. Moi vong k0: ca block nap mot o cua A va mot o cua B
// vao shared (moi luong 1 phan tu moi o), roi moi luong doc 32 + 32 so tu shared.
#define T 32
__global__ void mm_v2(const float* __restrict__ A, const float* __restrict__ B,
                      float* __restrict__ C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int row = blockIdx.y * T + ty, col = blockIdx.x * T + tx;
    float s = 0.0f;
    for (int k0 = 0; k0 < N; k0 += T) {
        As[ty][tx] = (row < N && k0 + tx < N) ? A[(size_t)row * N + k0 + tx] : 0.0f;
        Bs[ty][tx] = (k0 + ty < N && col < N) ? B[(size_t)(k0 + ty) * N + col] : 0.0f;
        __syncthreads();                         // ca hai o da nap xong
        for (int k = 0; k < T; k++) s += As[ty][k] * Bs[k][tx];
        __syncthreads();                         // chua ai duoc ghi de o khi con nguoi dang doc
    }
    if (row < N && col < N) C[(size_t)row * N + col] = s;
}

// ---------- v3: register tiling, moi luong tinh 8 x 8 o cua C ----------
// Block 256 luong tinh o BM x BN = 128 x 128. Luong (ty, tx) trong luoi 16 x 16 giu cac hang
// ty, ty+16, ..., ty+112 va cac cot tx, tx+16, ..., tx+112 (xen ke, de doc shared khong conflict).
#define BM 128
#define BN 128
#define BK 8
#define TM 8
#define TN 8
__global__ void __launch_bounds__(256) mm_v3(const float* __restrict__ A, const float* __restrict__ B,
                                             float* __restrict__ C, int N) {
    __shared__ float As[BM][BK];                 // 128 x 8 = 4 KB
    __shared__ float Bs[BK][BN];                 // 8 x 128 = 4 KB
    int t = threadIdx.x, tx = t % 16, ty = t / 16;
    const float* Ab = A + (size_t)blockIdx.y * BM * N;   // hang dau cua o A
    const float* Bb = B + (size_t)blockIdx.x * BN;       // cot dau cua o B
    float acc[TM][TN] = {};
    float ra[TM], rb[TN];
    for (int k0 = 0; k0 < N; k0 += BK) {
        for (int i = 0; i < 4; i++) {            // 1024 so cua A, 4 so moi luong
            int idx = t + i * 256, r = idx / BK, c = idx % BK;
            As[r][c] = Ab[(size_t)r * N + k0 + c];
        }
        for (int i = 0; i < 4; i++) {            // 1024 so cua B, 4 so moi luong
            int idx = t + i * 256, r = idx / BN, c = idx % BN;
            Bs[r][c] = Bb[(size_t)(k0 + r) * N + c];
        }
        __syncthreads();
        for (int k = 0; k < BK; k++) {
            for (int m = 0; m < TM; m++) ra[m] = As[ty + 16 * m][k];
            for (int n = 0; n < TN; n++) rb[n] = Bs[k][tx + 16 * n];
            for (int m = 0; m < TM; m++)         // 64 phep nhan-cong cho 16 lan doc shared
                for (int n = 0; n < TN; n++) acc[m][n] += ra[m] * rb[n];
        }
        __syncthreads();
    }
    for (int m = 0; m < TM; m++)
        for (int n = 0; n < TN; n++)
            C[((size_t)blockIdx.y * BM + ty + 16 * m) * N + (size_t)blockIdx.x * BN + tx + 16 * n] = acc[m][n];
}

// ---------- v4: nhu v3, them nap va doc float4 (128 bit) ----------
// Luong (ty, tx) giu hang ty*4..ty*4+3 va 64+ty*4..64+ty*4+3, cot tuong tu voi tx,
// de 4 so canh nhau trong shared doc bang MOT lenh float4.
// A duoc chep CHUYEN VI vao AsT[k][hang], de mot cot cua o A thanh 4 float lien tiep.
// Dem 4 cot (BM + 4) de lenh ghi chuyen vi khong bi bank conflict 2-way.
#define PAD 4
__device__ __forceinline__ int map4(int i, int base) {      // i = 0..7 -> 4 so dau va 4 so sau
    return (i < 4) ? base * 4 + i : 64 + base * 4 + (i - 4);
}
__global__ void __launch_bounds__(256) mm_v4(const float* __restrict__ A, const float* __restrict__ B,
                                             float* __restrict__ C, int N) {
    __shared__ __align__(16) float AsT[BK][BM + PAD];
    __shared__ __align__(16) float Bs[BK][BN];
    int t = threadIdx.x, tx = t % 16, ty = t / 16;
    const float* Ab = A + (size_t)blockIdx.y * BM * N;
    const float* Bb = B + (size_t)blockIdx.x * BN;
    int ra_r = t / 2, ra_c = (t % 2) * 4;        // o A: 128 hang x 2 float4
    int rb_r = t / 32, rb_c = (t % 32) * 4;      // o B: 8 hang x 32 float4
    float acc[TM][TN] = {};
    float ra[TM], rb[TN];
    for (int k0 = 0; k0 < N; k0 += BK) {
        float4 a = *reinterpret_cast<const float4*>(&Ab[(size_t)ra_r * N + k0 + ra_c]);
        AsT[ra_c + 0][ra_r] = a.x;
        AsT[ra_c + 1][ra_r] = a.y;
        AsT[ra_c + 2][ra_r] = a.z;
        AsT[ra_c + 3][ra_r] = a.w;
        *reinterpret_cast<float4*>(&Bs[rb_r][rb_c]) =
            *reinterpret_cast<const float4*>(&Bb[(size_t)(k0 + rb_r) * N + rb_c]);
        __syncthreads();
        for (int k = 0; k < BK; k++) {
            float4 a0 = *reinterpret_cast<const float4*>(&AsT[k][ty * 4]);
            float4 a1 = *reinterpret_cast<const float4*>(&AsT[k][64 + ty * 4]);
            float4 b0 = *reinterpret_cast<const float4*>(&Bs[k][tx * 4]);
            float4 b1 = *reinterpret_cast<const float4*>(&Bs[k][64 + tx * 4]);
            ra[0] = a0.x; ra[1] = a0.y; ra[2] = a0.z; ra[3] = a0.w;
            ra[4] = a1.x; ra[5] = a1.y; ra[6] = a1.z; ra[7] = a1.w;
            rb[0] = b0.x; rb[1] = b0.y; rb[2] = b0.z; rb[3] = b0.w;
            rb[4] = b1.x; rb[5] = b1.y; rb[6] = b1.z; rb[7] = b1.w;
            for (int m = 0; m < TM; m++)
                for (int n = 0; n < TN; n++) acc[m][n] += ra[m] * rb[n];
        }
        __syncthreads();
    }
    for (int m = 0; m < TM; m++) {
        size_t row = (size_t)blockIdx.y * BM + map4(m, ty);
        for (int h = 0; h < 2; h++) {            // 2 lenh ghi float4 moi hang
            size_t col = (size_t)blockIdx.x * BN + map4(4 * h, tx);
            float4 v = make_float4(acc[m][4 * h], acc[m][4 * h + 1], acc[m][4 * h + 2], acc[m][4 * h + 3]);
            *reinterpret_cast<float4*>(&C[row * N + col]) = v;
        }
    }
}

#ifndef NO_WMMA
// ---------- WMMA (tuy chon): Tensor Core, dau vao bf16, cong don float ----------
// Moi warp tinh mot o 16 x 16 cua C; block 128 luong = 4 warp xep 2 x 2 -> o 32 x 32.
// Ban don gian nhat: doc thang tu VRAM, khong dung shared, nen con xa tran Tensor Core.
using namespace nvcuda;
__global__ void to_bf16(const float* __restrict__ x, __nv_bfloat16* __restrict__ y, size_t n) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (i < n) y[i] = __float2bfloat16(x[i]);
}
__global__ void mm_wmma(const __nv_bfloat16* __restrict__ A, const __nv_bfloat16* __restrict__ B,
                        float* __restrict__ C, int N) {
    int warp = threadIdx.x / 32;
    int row = blockIdx.y * 32 + (warp / 2) * 16;
    int col = blockIdx.x * 32 + (warp % 2) * 16;
    wmma::fragment<wmma::matrix_a, 16, 16, 16, __nv_bfloat16, wmma::row_major> fa;
    wmma::fragment<wmma::matrix_b, 16, 16, 16, __nv_bfloat16, wmma::row_major> fb;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> fc;
    wmma::fill_fragment(fc, 0.0f);
    for (int k0 = 0; k0 < N; k0 += 16) {
        wmma::load_matrix_sync(fa, A + (size_t)row * N + k0, N);   // o 16 x 16 cua A, ld = N
        wmma::load_matrix_sync(fb, B + (size_t)k0 * N + col, N);   // o 16 x 16 cua B
        wmma::mma_sync(fc, fa, fb, fc);                            // fc += fa x fb
    }
    wmma::store_matrix_sync(C + (size_t)row * N + col, fc, N, wmma::mem_row_major);
}
#endif

// Trung vi thoi gian (ms) cua 'reps' lan chay f, sau 'warm' lan khoi dong (giong Lab 3)
template <class F>
static float median_ms(F f, int warm, int reps) {
    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a));
    CUDA_CHECK(cudaEventCreate(&b));
    for (int r = 0; r < warm; r++) f();
    CUDA_CHECK(cudaDeviceSynchronize());
    std::vector<float> t(reps);
    for (int r = 0; r < reps; r++) {
        CUDA_CHECK(cudaEventRecord(a));
        f();
        CUDA_CHECK(cudaEventRecord(b));
        CUDA_CHECK(cudaEventSynchronize(b));
        CUDA_CHECK(cudaEventElapsedTime(&t[r], a, b));
    }
    CUDA_CHECK(cudaEventDestroy(a));
    CUDA_CHECK(cudaEventDestroy(b));
    std::sort(t.begin(), t.end());
    return t[reps / 2];
}

// Sai so = max|C - R| / max|R| tren toan bo ma tran; co NaN/inf thi tra ve inf (chac chan SAI)
static double max_rel_err(const std::vector<float>& c, const std::vector<float>& r) {
    double e = 0.0, m = 0.0;
    for (size_t i = 0; i < c.size(); i++) {
        if (!std::isfinite(c[i])) return INFINITY;
        e = std::max(e, (double)std::fabs(c[i] - r[i]));
        m = std::max(m, (double)std::fabs(r[i]));
    }
    return e / m;
}

static void report(const char* name, float ms, int N, float* d_C, const std::vector<float>& ref,
                   double tol, double peak) {
    std::vector<float> h((size_t)N * N);
    CUDA_CHECK(cudaMemcpy(h.data(), d_C, h.size() * sizeof(float), cudaMemcpyDeviceToHost));
    double err = max_rel_err(h, ref);
    double gf = 2.0 * N * (double)N * N / (ms * 1e-3) / 1e9;          // GFLOP/s = 2N^3 / t
    printf("%-26s %10.3f %9.1f %7.1f%% %10.2e %5s\n", name, ms, gf, 100.0 * gf / peak, err,
           err <= tol ? "DAT" : "SAI");
}

int main(int argc, char** argv) {
    const int N = (argc > 1) ? atoi(argv[1]) : 4096;
    if (N % 128 != 0) { printf("N phai chia het cho 128\n"); return 1; }
    const size_t nn = (size_t)N * N, bytes = nn * sizeof(float);
    const double tol = 1e-4;                      // sai so max|C - R| / max|R|, giai thich o Buoc 2
    const double P32 = 19200.0;                   // GFLOP/s: dinh FP32 cua RTX 5060

    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    printf("GPU: %s, %d SM, N = %d, 2N^3 = %.3g FLOP, tran FP32 %.1f TFLOP/s -> t >= %.2f ms\n",
           p.name, p.multiProcessorCount, N, 2.0 * N * (double)N * N, P32 / 1000,
           2.0 * N * (double)N * N / (P32 * 1e9) * 1e3);

    std::vector<float> hA(nn), hB(nn), ref(nn);
    for (size_t i = 0; i < nn; i++) { hA[i] = gen((uint32_t)i, 0x1234u); hB[i] = gen((uint32_t)i, 0xABCDu); }

    float *dA, *dB, *dC, *dR;
    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dR, bytes));
    CUDA_CHECK(cudaMemcpy(dA, hA.data(), bytes, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaMemcpy(dB, hB.data(), bytes, cudaMemcpyHostToDevice));

    // ---------- cuBLAS: chay truoc, lam dap an cho moi ban khac ----------
    // cuBLAS hieu ma tran theo COT (column-major). Mang row-major C (N x N) doc theo cot chinh la C^T.
    // C = A B  <=>  C^T = B^T A^T, nen goi Sgemm voi B o vi tri thu nhat va A o vi tri thu hai,
    // khong chuyen vi gi ca: ket qua ghi ra (theo cot) la C^T, tuc dung C theo hang.
    cublasHandle_t h;
    CUBLAS_CHECK(cublasCreate(&h));
    CUBLAS_CHECK(cublasSetMathMode(h, CUBLAS_DEFAULT_MATH));   // FP32 dung nghia, khong TF32
    const float one = 1.0f, zero = 0.0f;
    auto run_cublas = [&] {
        CUBLAS_CHECK(cublasSgemm(h, CUBLAS_OP_N, CUBLAS_OP_N, N, N, N,
                                 &one, dB, N, dA, N, &zero, dR, N));
    };
    float ms_cublas = median_ms(run_cublas, 2, 11);
    CUDA_CHECK(cudaMemcpy(ref.data(), dR, bytes, cudaMemcpyDeviceToHost));

    // Kiem chinh cuBLAS (va cach goi C^T = B^T A^T) bang CPU double
    double cpu_err = 0.0, cpu_max = 0.0;
    if (N <= 512) {                               // N nho: toan bo C
        for (int i = 0; i < N; i++)
            for (int j = 0; j < N; j++) {
                double s = 0.0;
                for (int k = 0; k < N; k++) s += (double)hA[(size_t)i * N + k] * hB[(size_t)k * N + j];
                cpu_err = std::max(cpu_err, std::fabs(s - ref[(size_t)i * N + j]));
                cpu_max = std::max(cpu_max, std::fabs(s));
            }
        printf("cuBLAS so voi CPU double, toan bo %d x %d o: ", N, N);
    } else {                                      // N lon: 256 o ngau nhien
        uint32_t s0 = 12345u;
        for (int q = 0; q < 256; q++) {
            s0 = s0 * 1664525u + 1013904223u; int i = s0 % N;
            s0 = s0 * 1664525u + 1013904223u; int j = s0 % N;
            double s = 0.0;
            for (int k = 0; k < N; k++) s += (double)hA[(size_t)i * N + k] * hB[(size_t)k * N + j];
            cpu_err = std::max(cpu_err, std::fabs(s - ref[(size_t)i * N + j]));
            cpu_max = std::max(cpu_max, std::fabs(s));
        }
        printf("cuBLAS so voi CPU double, 256 o ngau nhien: ");
    }
    printf("sai so %.2e %s\n\n", cpu_err / cpu_max, cpu_err / cpu_max <= tol ? "DAT" : "SAI");

    printf("%-26s %10s %9s %8s %10s %5s\n", "phien ban", "ms", "GFLOP/s", "%dinh", "sai so", "dat");
    float ms;
    // Xoa C ve 0 truoc moi ban: kernel khong ghi gi thi C = 0, sai so = 1 -> SAI,
    // thay vi "DAT" nho ket qua con sot lai cua ban truoc
    auto clearC = [&] { CUDA_CHECK(cudaMemset(dC, 0, bytes)); };

    dim3 b32x8(32, 8);
    clearC();
    ms = median_ms([&] {
        mm_v0<<<dim3(N / 32, N / 8), b32x8>>>(dA, dB, dC, N);
        CUDA_CHECK_LAUNCH();
    }, 1, 3);                                     // v0 rat cham: it lan hon
    report("v0 naive, coalescing sai", ms, N, dC, ref, tol, P32);

    clearC();
    ms = median_ms([&] {
        mm_v1<<<dim3(N / 32, N / 8), b32x8>>>(dA, dB, dC, N);
        CUDA_CHECK_LAUNCH();
    }, 1, 5);
    report("v1 naive, coalescing dung", ms, N, dC, ref, tol, P32);

    clearC();
    ms = median_ms([&] {
        mm_v2<<<dim3(N / T, N / T), dim3(T, T)>>>(dA, dB, dC, N);
        CUDA_CHECK_LAUNCH();
    }, 2, 11);
    report("v2 tiled shared 32x32", ms, N, dC, ref, tol, P32);

    clearC();
    ms = median_ms([&] {
        mm_v3<<<dim3(N / BN, N / BM), 256>>>(dA, dB, dC, N);
        CUDA_CHECK_LAUNCH();
    }, 2, 11);
    report("v3 register tile 8x8", ms, N, dC, ref, tol, P32);

    clearC();
    ms = median_ms([&] {
        mm_v4<<<dim3(N / BN, N / BM), 256>>>(dA, dB, dC, N);
        CUDA_CHECK_LAUNCH();
    }, 2, 11);
    report("v4 8x8 + float4", ms, N, dC, ref, tol, P32);

    report("cuBLAS cublasSgemm", ms_cublas, N, dR, ref, tol, P32);

#ifndef NO_WMMA
    __nv_bfloat16 *dA16, *dB16;
    CUDA_CHECK(cudaMalloc((void**)&dA16, nn * sizeof(__nv_bfloat16)));
    CUDA_CHECK(cudaMalloc((void**)&dB16, nn * sizeof(__nv_bfloat16)));
    to_bf16<<<(unsigned)((nn + 255) / 256), 256>>>(dA, dA16, nn);
    CUDA_CHECK_LAUNCH();
    to_bf16<<<(unsigned)((nn + 255) / 256), 256>>>(dB, dB16, nn);
    CUDA_CHECK_LAUNCH();
    clearC();
    ms = median_ms([&] {                          // chi do phep nhan, khong tinh luc doi sang bf16
        mm_wmma<<<dim3(N / 32, N / 32), 128>>>(dA16, dB16, dC, N);
        CUDA_CHECK_LAUNCH();
    }, 2, 11);
    // So voi tran bf16 (uoc luong) va dung sai rong hon: bf16 chi giu 8 bit dinh tri
    const double tol_bf16 = 2e-2, P16 = 38400.0;  // GFLOP/s bf16: UOC LUONG, xem Buoc 4
    report("WMMA bf16 (so voi bf16)", ms, N, dC, ref, tol_bf16, P16);
    CUDA_CHECK(cudaFree(dA16));
    CUDA_CHECK(cudaFree(dB16));
#endif

    CUBLAS_CHECK(cublasDestroy(h));
    CUDA_CHECK(cudaFree(dA)); CUDA_CHECK(cudaFree(dB));
    CUDA_CHECK(cudaFree(dC)); CUDA_CHECK(cudaFree(dR));
    return 0;
}
```

Biên dịch bằng lệnh ở Bước 0 rồi chạy `./matmul 512` trước (vài giây, kiểm toàn bộ C của cuBLAS bằng CPU), sau đó `./matmul` (N = 4096). Chương trình cần khoảng 320 MiB VRAM (4 ma trận float + 2 ma trận bf16) và 300 MiB RAM; dòng kiểm CPU của N = 4096 và 7 lần so toàn bộ C trên CPU (mỗi dòng của bảng một lần) mất thêm vài giây. Trạng thái kiểm code: **chưa biên dịch bằng nvcc**; đã qua `clang++ -x cuda --cuda-host-only` và `--cuda-device-only -fsyntax-only -Wall -Wextra` (clang 18, `sm_90`, header giả), có và không có `-DNO_WMMA`, không lỗi, không cảnh báo. Chỉ số của v2, v3, v4 đã chạy đúng trong `matmul_sim.py`; chỉ số của `mm_wmma` chưa được mô phỏng.

Bạn phải đoán trước được, nhờ Bước 1–2: dòng kiểm cuBLAS bằng CPU in `DAT` với sai số cỡ 10⁻⁷ đến 10⁻⁶; mọi dòng FP32 in `DAT` với sai số cỡ 10⁻⁶ trở xuống; dòng WMMA in `DAT` với sai số cỡ 10⁻³ (python dự đoán 2,6 × 10⁻³). Thứ tự thời gian dự đoán: v0 chậm nhất, rồi v1, v2, v3, v4, cuBLAS.

### Bước 4 — Điền bảng kết quả

Chép số từ `./matmul` (N = 4096) và `./matmul_cpu 1024` vào bảng. Bốn cột `ncu` điền sau Bước 5. Mốc để so: đỉnh FP32 của RTX 5060 là 19,2 TFLOP/s (số của tuần 12), nên 4096³ FP32 mất ít nhất 7,16 ms. Đỉnh bf16 trên Tensor Core lấy là **khoảng 38,4 TFLOP/s, ước lượng** (gấp đôi FP32, như trần Tensor Core ước lượng trên roofline tuần 12, không phải số công bố của NVIDIA), tức ít nhất khoảng 3,6 ms. Cột "% của đỉnh" của WMMA chia cho 38,4.

| Phiên bản | ms | GFLOP/s | % của đỉnh | Sai số | Đạt | ncu: DRAM % | ncu: SM % | ncu: lệnh đọc shared | ncu: bank conflict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v0 naive, coalescing sai | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |  |  |
| v1 naive, coalescing đúng | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |  |  |
| v2 tiled shared 32 × 32 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| v3 register tile 8 × 8 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| v4 8 × 8 + float4 (tuỳ chọn) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| cuBLAS cublasSgemm | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |  |  |
| WMMA bf16 (tuỳ chọn, % của 38,4) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |  |  |
| CPU naive i-j-k (N = 1024) | \_\_\_ | \_\_\_ |  | \_\_\_ | \_\_\_ |  |  |  |  |
| CPU đổi vòng i-k-j (N = 1024) | \_\_\_ | \_\_\_ |  | \_\_\_ | \_\_\_ |  |  |  |  |
| CPU chia khối 64 (N = 1024) | \_\_\_ | \_\_\_ |  | \_\_\_ | \_\_\_ |  |  |  |  |
| CPU chia khối + OpenMP 12 luồng (N = 1024) | \_\_\_ | \_\_\_ |  | \_\_\_ | \_\_\_ |  |  |  |  |

Trả lời bằng số trong bảng:

1. v1 nhanh hơn v0 bao nhiêu lần? So với tỉ lệ sector 33 / 5 = 6,6 của Bước 2 và 6,4 lần Boehm đo trên A6000. Nếu ít hơn nhiều, L1 đã cứu v0 bao nhiêu (gợi ý: một sector của A chứa 8 bước k)?
2. v2 đọc global ít hơn v1 32 lần (550 GB xuống 17,2 GB), nhưng nhanh hơn bao nhiêu lần? Nếu chỉ 1,5–2 lần, nút thắt mới nằm ở đâu (gợi ý: cột DRAM % của v2, và v2 đọc shared một lần cho mỗi FLOP)?
3. v3 đạt \_\_\_% của 19,2 TFLOP/s. Cái gì giảm 8 lần từ v2 sang v3, và cột `ncu` nào cho thấy nó?
4. v4 nhanh hơn v3 bao nhiêu phần trăm? Số byte đọc shared không đổi, chỉ số lệnh giảm 4 lần: nếu v4 gần như bằng v3, cột lệnh đọc shared của v3 có cho thấy nvcc đã tự gộp lệnh không?
5. cuBLAS đạt \_\_\_% của 19,2 TFLOP/s; bản tốt nhất của bạn đạt \_\_\_% của cuBLAS. So với 68,7% (2D blocktiling) và 78,4% (thêm float4) Boehm đo trên A6000.
6. (Nếu làm WMMA) WMMA bf16 có nhanh hơn v4 không? Mỗi warp đọc thẳng hai ô 16 × 16 bf16 (1 KB) từ VRAM cho 8.192 FLOP, không dùng lại qua shared: tính FLOP/byte và so với v3. Sai số có cỡ 2,6 × 10⁻³ như python dự đoán không?
7. GPU tốt nhất (cuBLAS) nhanh hơn CPU OpenMP bao nhiêu lần tính theo GFLOP/s? Vì sao so GFLOP/s công bằng hơn so ms ở đây (CPU chạy N = 1024, GPU chạy N = 4096)?

### Bước 5 — Nhìn vào bên trong bằng ncu

Nsight Compute (`ncu`, mục 7 Bài giảng 1 tuần 12) trả lời câu hỏi còn lại: mỗi bản bị chặn bởi VRAM, bởi shared hay bởi phép tính. Hai metric đầu đã dùng và đã kiểm tên ở tuần 12; các metric shared là mới:

| Điều cần xem | Metric | Dự đoán từ Bước 2 |
| --- | --- | --- |
| VRAM bận cỡ nào | `dram__throughput.avg.pct_of_peak_sustained_elapsed`, `dram__bytes_read.sum` | v3, v4, cuBLAS đọc DRAM vài GB trở xuống (A, B 128 MiB với L2 32 MB, đọc lại nhiều lần); DRAM % của chúng thấp |
| SM bận cỡ nào | `sm__throughput.avg.pct_of_peak_sustained_elapsed` | tăng dần từ v1 đến cuBLAS; một kernel bị chặn bởi tính toán có SM % cao hơn hẳn DRAM % |
| Số lệnh đọc và ghi shared | `smsp__inst_executed_op_shared_ld.sum`, `smsp__inst_executed_op_shared_st.sum` (bản ncu mới có thể có `sass__inst_executed_shared_loads`) | đọc: v2 ≈ 4,3 × 10⁹, v3 ≈ 5,4 × 10⁸, v4 ≈ 1,3 × 10⁸; ghi: v2 ≈ 1,3 × 10⁸, v3 ≈ 3,4 × 10⁷, v4 ≈ 2,1 × 10⁷ (nếu compiler không gộp lệnh) |
| Lượt (wavefront) shared và bank conflict | `l1tex__data_pipe_lsu_wavefronts_mem_shared_op_ld.sum`, `l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_ld.sum`, `..._op_st.sum` | gần 0 conflict cho v2, v3, v4; nếu đặt `PAD` của v4 về 0 (thử thêm, Bước 2 dự đoán 2-way), conflict ghi `op_st` tăng |
| Thanh ghi và occupancy | `launch__registers_per_thread`, `sm__warps_active.avg.pct_of_peak_sustained_active` | v2 tối đa 67% (1 block 1.024 luồng/SM); v3, v4 dùng nhiều thanh ghi (64 cho `acc` cộng 16 cho `ra`, `rb`), occupancy thấp hơn mà vẫn nhanh hơn |

Tên metric shared lấy từ hai luồng diễn đàn NVIDIA, không phải từ tài liệu chính thức của Nsight Compute: [luồng so sánh nvprof với Nsight](https://forums.developer.nvidia.com/t/nsight-and-nvprof-results-have-large-differences/107139) (nêu `smsp__inst_executed_op_shared_ld.sum`, `smsp__inst_executed_op_shared_st.sum` là số lệnh, và `l1tex__data_pipe_lsu_wavefronts_mem_shared_op_ld.sum` là số lượt, tương ứng `shared_load_transactions` của nvprof) và [một luồng tháng 2/2026](https://forums.developer.nvidia.com/t/clarification-bank-conflicts-metric-vs-wavefronts-for-shared-memory-lds-128/359822) (nêu `l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_ld` và `sass__inst_executed_shared_loads`). Người trả lời trong luồng tháng 2/2026 xác nhận: với LDS.128 (đọc float4) số wavefront tối thiểu là 4 mỗi lệnh, và chỉ phần vượt quá mới là conflict; người đó không được ghi là nhân viên NVIDIA. Vì vậy với v4, hãy so wavefront chia cho số lệnh với 4, đừng so với 1. Lưu ý của Lab 3 vẫn đúng: bộ đếm bank conflict có thể đếm dư, chỉ so tương đối giữa các bản. Vì tên metric có thể đổi giữa các bản `ncu`, trước khi chạy hãy kiểm từng tên bằng lệnh 0 (`ncu --query-metrics`).

```bash
# 0) Kiem ten metric tren may ban (ten nao khong co thi sua bien M cho dung)
ncu --query-metrics | grep -i -E "dram__throughput|sm__throughput|inst_executed_op_shared|shared_loads|wavefronts_mem_shared|bank_conflicts"

# 1) Moi kernel 1 lan goi dau tien, xuat CSV
M=dram__throughput.avg.pct_of_peak_sustained_elapsed,dram__bytes_read.sum,\
sm__throughput.avg.pct_of_peak_sustained_elapsed,\
smsp__inst_executed_op_shared_ld.sum,smsp__inst_executed_op_shared_st.sum,\
l1tex__data_pipe_lsu_wavefronts_mem_shared_op_ld.sum,\
l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_ld.sum,\
l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_st.sum,\
launch__registers_per_thread,sm__warps_active.avg.pct_of_peak_sustained_active
for k in mm_v0 mm_v1 mm_v2 mm_v3 mm_v4 mm_wmma; do
    ncu --kernel-name $k --launch-count 1 --metrics $M --csv ./matmul > ncu_$k.csv
done
# cuBLAS: ten kernel do thu vien dat, thuong co chu "gemm"; xem ten in o dau bao cao
ncu --kernel-name regex:gemm --launch-count 1 --metrics $M --csv ./matmul > ncu_cublas.csv

# 2) Bao cao day du cua v3, xem trang Source (can -lineinfo o Buoc 0)
ncu --set full -o v3_report --kernel-name mm_v3 --launch-count 1 ./matmul
# mo v3_report.ncu-rep bang ncu-ui: muc "Memory Workload Analysis" (shared), "Occupancy", trang Source
```

`--kernel-name`, `--launch-count`, `--metrics`, `--csv`, `--set full` là các cờ đã dùng ở tuần 12. `--kernel-name mm_v0` là so khớp chính xác, không dính sang `mm_v0x`; `regex:gemm` thì khớp mọi kernel có chữ "gemm", nên kiểm tên in ra. Mỗi lần chạy `ncu` vẫn chạy cả chương trình (kể cả phần kiểm trên CPU), và `ncu` chạy lại kernel nhiều lần để đếm đủ metric, nên vòng `for` có thể mất vài phút; muốn nhanh, đo trên `./matmul 1024` trước (số lệnh shared khi đó nhỏ hơn 64 lần). Các dòng ms mà `./matmul` in ra trong lúc chạy dưới `ncu` không dùng được. Nếu `ncu` báo không có quyền đọc bộ đếm, xem mục 7 Bài giảng 1 tuần 12.

Điền bốn cột `ncu` vào bảng Bước 4 và trả lời: (a) cột lệnh đọc shared có giảm khoảng 8 lần từ v2 sang v3 và 4 lần từ v3 sang v4 không; nếu v3 đã thấp hơn 5,4 × 10⁸ nhiều, nvcc đã gộp lệnh nào? (b) Bản nào có DRAM % cao hơn SM %, bản nào ngược lại, và điểm chuyển nằm giữa hai bản nào? (c) `dram__bytes_read.sum` của v1 so với 550 GB của Bài giảng 1: cache đã giữ lại bao nhiêu phần trăm? (d) v3 có occupancy thấp hơn v2 mà vẫn nhanh hơn: điều đó nói gì về câu "occupancy càng cao càng tốt"?

### Kết quả kỳ vọng

Cột Sai số và Đạt là chắc chắn theo nghĩa: python đã chạy đúng chỉ số của v2, v3, v4 và tính sẵn sai số của float32 và bf16. **Mọi con số thời gian và GFLOP/s GPU dưới đây là ước lượng**, chưa đo trên Ryzen 5 4600G + RTX 5060. Chúng được suy ra bằng cách giả định cuBLAS đạt 60–85% đỉnh FP32, rồi nhân với tỉ lệ "so với cuBLAS" mà Boehm đo trên A6000 (1,3%; 8,5%; 12,8%; 68,7%; 78,4%), nới rộng vì hai GPU khác kiến trúc.

| Phiên bản | Sai số, Đạt | Thời gian, GFLOP/s (ước lượng) |
| --- | --- | --- |
| cuBLAS so với CPU double | cỡ 10⁻⁷–10⁻⁶, ĐẠT | — |
| v0 naive, coalescing sai | cỡ 10⁻⁷–10⁻⁶, ĐẠT | 1–3% đỉnh, khoảng 0,2–0,6 TFLOP/s, 230–700 ms; chậm nhất |
| v1 naive, coalescing đúng | như v0 | 5–12% đỉnh, khoảng 1–2,3 TFLOP/s, 60–140 ms; nhanh hơn v0 4–7 lần |
| v2 tiled 32 × 32 | như v0 | 8–18% đỉnh, khoảng 1,5–3,5 TFLOP/s, 40–90 ms; chỉ hơn v1 1,3–2 lần, vì đọc shared mỗi FLOP |
| v3 register tile 8 × 8 | như v0 | 40–65% đỉnh, khoảng 7,7–12,5 TFLOP/s, 11–18 ms; bước nhảy lớn nhất của lab |
| v4 8 × 8 + float4 | như v0 | 45–75% đỉnh, 9,5–16 ms; hơn v3 vài phần trăm đến khoảng 15% |
| cuBLAS cublasSgemm | 0 (là đáp án) | 60–85% đỉnh, khoảng 11,5–16 TFLOP/s, 8,4–12 ms |
| WMMA bf16 đơn giản | cỡ 2–3 × 10⁻³, ĐẠT (ngưỡng 2 × 10⁻²) | rất khó đoán: từ chậm hơn v3 đến ngang cuBLAS FP32; xa trần ước lượng 38,4 TFLOP/s vì không dùng shared |
| CPU 4 bản, N = 1024 | cỡ 10⁻⁶, ĐẠT (giống nhau đến từng chữ số) | naive vài GFLOP/s trở xuống; OpenMP 12 luồng khoảng 20–60 GFLOP/s, tức vẫn chậm hơn cuBLAS khoảng 200–800 lần |

Hình dạng cần thấy: hai bước nhảy lớn là v0 → v1 (coalescing) và v2 → v3 (dùng lại trong thanh ghi). Tiling bằng shared một mình (v1 → v2) giúp ít hơn số byte gợi ý, vì L1/L2 đã làm sẵn một phần việc và vì nút thắt chuyển sang shared. Không dòng FP32 nào được dưới 7,16 ms.

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| `undefined reference to cublasSgemm_v2` (hoặc `cublasCreate_v2`) | thiếu `-lcublas` khi liên kết | biên dịch lại đúng lệnh Bước 0; trên Windows thêm `cublas.lib` |
| `CUDA loi ... no kernel image is available for execution on the device` | thiếu hoặc sai `-arch=sm_120` | biên dịch lại; kiểm `nvcc --version` ≥ 12.8 |
| `cuda_check.h: No such file or directory` | chưa chép file của tuần 11 | chép vào `lab4/` cạnh `matmul.cu` |
| Dòng "cuBLAS so voi CPU double" in SAI, sai số cỡ 1 | đổi chỗ `dA` và `dB` trong `cublasSgemm` (đọc theo hàng ra B·A thay vì A·B), hoặc sai `lda`/`ldb` | để `dB` trước `dA`, cả hai `CUBLAS_OP_N`, ba leading dimension bằng N; đọc lại đoạn "cuBLAS và thứ tự theo cột" ở Bước 3 |
| Mọi dòng FP32 SAI hay sát ngưỡng, sai số cỡ 10⁻³; cuBLAS nhanh hơn 7,16 ms | cuBLAS đã dùng TF32 trên Tensor Core | chạy `NVIDIA_TF32_OVERRIDE=0 ./matmul` |
| v2 SAI | thiếu `__syncthreads()` thứ hai: luồng nhanh ghi ô mới khi luồng chậm còn đọc ô cũ | giữ đủ hai `__syncthreads()`, cả hai ngoài mọi `if` |
| v3 hoặc v4 SAI, sai số cỡ 0,1–1 | sai một biểu thức chỉ số (`idx / BK`, `t / 2`, `map4`…), hoặc đổi chỗ `blockIdx.x` và `blockIdx.y` | chép biểu thức vào `matmul_sim.py` và chạy; dòng "moi o C ghi dung 1 lan" chỉ ra lỗi |
| `N phai chia het cho 128` | chạy với N không chia hết (ví dụ 1000) | dùng 512, 1024, 2048, 4096; v3, v4, WMMA không kiểm biên |
| v4: `misaligned address` | con trỏ float4 không thẳng hàng 16 byte: thiếu `__align__(16)`, hoặc `PAD` không chia hết cho 4 | giữ `__align__(16)` và `PAD` = 0, 4, 8… |
| `an illegal memory access` ở v3/v4 | grid sai chiều, hoặc sửa BM/BN mà không sửa grid | grid là `dim3(N / BN, N / BM)`, block 256 |
| nvcc báo lỗi ở `wmma::` hoặc `__nv_bfloat16` | Toolkit thiếu `mma.h`/`cuda_bf16.h`, hoặc biên dịch cho kiến trúc cũ hơn 8.0 | thêm `-DNO_WMMA` để làm tiếp; kiểm lại `-arch=sm_120` |
| v0 chạy vài giây | bình thường: 1 + 3 lần, mỗi lần vài trăm ms | không phải lỗi; chạy `./matmul 2048` nếu muốn nhanh |
| Một dòng FP32 nhanh hơn 7,16 ms (vượt 19,2 TFLOP/s) | đo sai (thiếu `cudaEventSynchronize(b)`), kernel không chạy (xem cột Đạt), hoặc TF32 | dùng đúng `median_ms` của file; kiểm lỗi bằng `CUDA_CHECK_LAUNCH()` |
| CPU nhanh bất thường và sai số bốn bản khác nhau | biên dịch có `-ffast-math`, `-Ofast` hoặc `-march=native` | bỏ cờ, biên dịch lại đúng lệnh Bước 0 |
| `ncu: ERR_NVGPUCTRPERM` hoặc không có quyền đọc bộ đếm | driver chặn profiling với người dùng thường | xem mục 7 Bài giảng 1 tuần 12 |
| `ncu`: metric không tồn tại | tên metric khác trên bản `ncu` của bạn | tìm tên đúng bằng lệnh 0 của Bước 5 rồi sửa biến `M` |
| Mac: `omp.h file not found` | thiếu đường dẫn libomp | dùng đúng lệnh clang có `-I"$OMP/include" -L"$OMP/lib"` ở Bước 0 |

### Tiêu chí đạt

| Tiêu chí | Đạt khi |
| --- | --- |
| Các bản đúng | Dòng kiểm cuBLAS bằng CPU và v0–v3 (có làm thì cả v4, WMMA) in DAT với N = 512 và N = 4096; Mac: bốn dòng `matmul_cpu` và ba dòng "moi o C ghi dung 1 lan: CO" của `matmul_sim.py` khớp Bước 1–2 |
| Hiểu layout cuBLAS | Giải thích được vì sao gọi `cublasSgemm(..., dB, N, dA, N, ...)` cho ra đúng C theo hàng, và viết được lời gọi cho C (M × N) = A (M × K) · B (K × N) |
| Đo đúng cách | Bảng Bước 4 có trung vị từ số tự đo, không dòng FP32 nào dưới 7,16 ms, và ghi rõ đỉnh bf16 38,4 TFLOP/s là ước lượng |
| Tốc độ | v3 (hoặc v4) đạt từ 35% của 19,2 TFLOP/s trở lên, tức từ 6,7 TFLOP/s; nếu thấp hơn, nêu được nguyên nhân bằng số `ncu` |
| Đọc ncu | Bốn cột `ncu` đã điền; chỉ ra được những bản đầu (DRAM % cao hơn SM %) còn bị chặn bởi bộ nhớ, và từ bản nào trở đi bị chặn bởi SM, và số lệnh đọc shared có khớp dự đoán python không |
| Hiểu kết luận | Trả lời được 7 câu ở Bước 4 và 4 câu ở Bước 5 bằng số của mình |

Nguồn đã mở khi viết lab: [tài liệu cuBLAS của NVIDIA](https://docs.nvidia.com/cuda/cublas) (layout theo cột, `cublasCreate`/`cublasDestroy`, chế độ math, `NVIDIA_TF32_OVERRIDE`); [cublas\_gemm\_example.cu của NVIDIA/CUDALibrarySamples](https://github.com/NVIDIA/CUDALibrarySamples/blob/master/cuBLAS/Level-3/gemm/cublas_gemm_example.cu) (thứ tự tham số `cublas<t>gemm`); [bf16TensorCoreGemm.cu của NVIDIA cuda-samples](https://github.com/NVIDIA/cuda-samples/blob/master/cpp/3_CUDA_Features/bf16TensorCoreGemm/bf16TensorCoreGemm.cu) (API `nvcuda::wmma` với bf16, 16 × 16 × 16, SM 8.0 trở lên); [bài của Simon Boehm, bản lưu trên gwern.net](https://gwern.net/doc/www/siboehm.com/d4b3e9d6de0655f490fe6369f4d004936248a833.html) (số đo A6000); [diễn đàn NVIDIA: nvprof và Nsight](https://forums.developer.nvidia.com/t/nsight-and-nvprof-results-have-large-differences/107139) và [diễn đàn NVIDIA về wavefront LDS.128](https://forums.developer.nvidia.com/t/clarification-bank-conflicts-metric-vs-wavefronts-for-shared-memory-lds-128/359822) (tên metric shared).

## Bài tập có lời giải

Mười hai bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–9 Vừa, Bài 10–12 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mỗi lời giải kết thúc bằng một câu **Khác CPU ở đâu**. Người chỉ có Mac làm được mọi bài trừ phần chạy `.cu`; Bài 12 viết riêng cho Mac.

Trạng thái code: mọi file python đã chạy thật trên máy sandbox (python 3.13, numpy 2.5; máy ảo dùng khi viết bài, số trên máy bạn sẽ khác). Các file chỉ làm số học hoặc mô phỏng in ra đúng các số này trên máy bạn; riêng các dòng có ms và GFLOP/s của CPU ở Bài 12 là **số sandbox**. Hai cặp file CUDA (Bài 6, Bài 7) **chưa biên dịch bằng nvcc** (sandbox không có GPU, không có nvcc); cả bản lỗi lẫn bản sửa đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall -Wextra` và `--cuda-device-only --cuda-gpu-arch=sm_90` (clang 18, `-std=c++17`, header giả của Lab 4 khai báo CUDA Runtime và `__syncthreads`), rồi kiểm lại với header thật của CUDA 12.0 như bg2.cu (PTX của b6\_bug có 1 lệnh bar.sync, b6\_fix có 2). Cả hai lần không lỗi, không cảnh báo. Đó chính là điểm cần nhớ: mọi chỗ sai của hai bài đều qua được trình biên dịch. `b12_mlx.py` cần Mac và **chưa chạy**, chỉ qua `python3 -m py_compile`.

Tên file: các bài nhắc file của Bài giảng 1 bằng tên mới `matmul_demo.cu`, `matmul_cpu_demo.c`; `matmul.cu`, `matmul_cpu.c`, `matmul_sim.py` là của Lab 4.

Số chuẩn dùng trong mọi bài, lấy từ hai bài giảng và Lab 4. RTX 5060 (`sm_120`): 30 SM; mỗi SM 128 làn FP32, tối đa 48 warp, 32 block (Blackwell Tuning Guide: "The maximum number of thread blocks per SM is 32 for devices of compute capability 10.0 and 12.0"; giới hạn này không chặn cấu hình nào trong các bài), 65.536 thanh ghi, 100 KB shared (khoảng 1 KB hệ thống giữ mỗi block); mỗi block tối đa 1.024 luồng; mỗi luồng tối đa 255 thanh ghi; VRAM 448 GB/s; L2 32 MB; đỉnh FP32 19,2 TFLOP/s, điểm gãy khoảng 43 FLOP/byte. Đỉnh bf16 Tensor Core khoảng 38,4 TFLOP/s là **ước lượng** (NVIDIA không công bố cho 5060), điểm gãy bf16 khoảng 85,7. Sức đọc shared 128 byte mỗi chu kỳ mỗi SM và xung 2,5 GHz là **giả định** của Bài giảng 2 mục 1. Mọi thời gian GPU trong đề bài là **giả định** để tập đọc, không phải số đo.

### Bài 1 (Dễ) — Đếm FLOP, byte và thời gian tối thiểu

(a) Với ma trận vuông float32 N = 1024, 2048, 4096, 8192, tính số FLOP, số byte tối thiểu (đọc A, B, ghi C mỗi số một lần), I lý tưởng, và hai cận dưới thời gian trên RTX 5060: phần tính và phần bộ nhớ. Bên nào chặn? (b) Làm lại cho ma trận không vuông M = 8192, K = 1024, N = 1024. (c) Làm lại cho M = 1, K = N = 4096 (một vector nhân một ma trận, như decode batch 1). (d) Hai bạn báo số cho 4096³ FP32: Lan đo 6,5 ms; Minh đo 14 ms và báo 4,91 TFLOP/s. Số nào sai, sai ở đâu?

**Gợi ý.** FLOP = 2MNK, byte = 4(MK + KN + MN), t ≥ max(FLOP / 19,2 TFLOP/s, byte / 448 GB/s) (Bài giảng 1 mục 1). Ma trận vuông có I = N/6.

**Lời giải.**

(a) N = 4096: 137,4 GFLOP, 201,3 MB, I = 682,7, phần tính ≥ 7,158 ms, phần bộ nhớ ≥ 0,449 ms: **chặn bởi tính toán**, đúng con số 7,16 ms của Lab 4. Mỗi lần N gấp đôi, FLOP tăng 8 lần còn byte chỉ tăng 4 lần, nên I gấp đôi: 170,7; 341,3; 682,7; 1.365,3. Cả bốn cỡ đều nằm xa bên phải điểm gãy 43, nên trên giấy matmul vuông luôn là bài của sức tính. Mọi khó khăn của tuần nằm ở chỗ biến byte "tối thiểu" thành byte thật.

(b) 17,18 GFLOP (bằng đúng N = 2048 vuông, vì MNK như nhau), 71,3 MB, I = 240,9: vẫn chặn bởi tính toán. Ma trận dẹt có I thấp hơn ma trận vuông cùng số FLOP, vì C to (32 MiB) mà chỉ được dùng một lần.

(c) 0,034 GFLOP mà phải đọc cả ma trận 64 MiB: I = 0,5, phần bộ nhớ 0,150 ms gấp 86 lần phần tính 0,002 ms. **Chặn bởi bộ nhớ**, dù vẫn gọi là "matmul". Mỗi số của B chỉ được dùng đúng 1 lần, nên không có tiling nào cứu được: đây là lý do decode một token bị chặn bởi băng thông (Bài 11).

(d) Lan: 21,14 TFLOP/s = 110% đỉnh FP32, nhanh hơn trần 7,16 ms: **chắc chắn sai**. Thường là thiếu `cudaEventSynchronize`, kernel không chạy (xem cột Đạt), hoặc cuBLAS đã dùng TF32 (dòng "nhanh hơn 7,16 ms" của bảng "Nếu bị kẹt"). Minh: thời gian hợp lý nhưng chia N³ thay vì 2N³; con số đúng là 9,82 TFLOP/s = 51% đỉnh. Đếm thiếu một nửa làm bạn tưởng kernel kém đi gấp đôi.

```python
# b1_flop.py - FLOP, byte toi thieu, I ly tuong va thoi gian toi thieu cua C = A.B (float32) tren RTX 5060
PEAK, BW = 19.2e12, 448e9                      # FP32 CUDA core, GDDR7 (so cua tuan 11-12)

def bai(ten, M, K, N, s=4):                    # s = so byte moi phan tu
    flop = 2 * M * N * K
    byte = s * (M * K + K * N + M * N)         # doc A, doc B, ghi C, moi so dung 1 lan
    I = flop / byte
    tc, tm = flop / PEAK, byte / BW
    chan = "tinh toan" if tc > tm else "bo nho"
    print(f"{ten:28s}: {flop / 1e9:9.3f} GFLOP, {byte / 1e6:8.1f} MB, I = {I:7.1f} FLOP/byte,"
          f" t_tinh >= {tc * 1e3:7.3f} ms, t_nho >= {tm * 1e3:6.3f} ms -> chan boi {chan}")

for n in (1024, 2048, 4096, 8192):
    bai(f"(a) vuong N = {n}", n, n, n)
bai("(b) M=8192, K=1024, N=1024", 8192, 1024, 1024)
bai("(c) M=1, K=N=4096 (mat-vec)", 1, 4096, 4096)
# (d) hai bao cao can kiem
n = 4096; flop = 2 * n**3
for ten, ms in (("ban A: 4096^3 FP32 6,5 ms", 6.5), ("ban B: 4096^3, chia N^3, 14 ms", 14.0)):
    print(f"(d) {ten}: 2N^3/t = {flop / (ms * 1e-3) / 1e12:5.2f} TFLOP/s = {flop / (ms * 1e-3) / PEAK:6.1%} dinh;"
          f" N^3/t = {n**3 / (ms * 1e-3) / 1e12:5.2f} TFLOP/s")
```

Kết quả (đã chạy):

```text
(a) vuong N = 1024          :     2.147 GFLOP,     12.6 MB, I =   170.7 FLOP/byte, t_tinh >=   0.112 ms, t_nho >=  0.028 ms -> chan boi tinh toan
(a) vuong N = 2048          :    17.180 GFLOP,     50.3 MB, I =   341.3 FLOP/byte, t_tinh >=   0.895 ms, t_nho >=  0.112 ms -> chan boi tinh toan
(a) vuong N = 4096          :   137.439 GFLOP,    201.3 MB, I =   682.7 FLOP/byte, t_tinh >=   7.158 ms, t_nho >=  0.449 ms -> chan boi tinh toan
(a) vuong N = 8192          :  1099.512 GFLOP,    805.3 MB, I =  1365.3 FLOP/byte, t_tinh >=  57.266 ms, t_nho >=  1.798 ms -> chan boi tinh toan
(b) M=8192, K=1024, N=1024  :    17.180 GFLOP,     71.3 MB, I =   240.9 FLOP/byte, t_tinh >=   0.895 ms, t_nho >=  0.159 ms -> chan boi tinh toan
(c) M=1, K=N=4096 (mat-vec) :     0.034 GFLOP,     67.1 MB, I =     0.5 FLOP/byte, t_tinh >=   0.002 ms, t_nho >=  0.150 ms -> chan boi bo nho
(d) ban A: 4096^3 FP32 6,5 ms: 2N^3/t = 21.14 TFLOP/s = 110.1% dinh; N^3/t = 10.57 TFLOP/s
(d) ban B: 4096^3, chia N^3, 14 ms: 2N^3/t =  9.82 TFLOP/s =  51.1% dinh; N^3/t =  4.91 TFLOP/s
```

**Khác CPU ở đâu:** phép đếm FLOP và byte giống hệt trên CPU, nhưng CPU không có ai bắt bạn tính trần trước: `perf_counter()` hai đầu `A @ B` luôn đo đúng vì lời gọi trả về khi đã tính xong. Trên GPU, lời gọi trả về ngay, nên một con số nhanh hơn 7,16 ms phải bị loại bằng phép chia này trước khi bạn tin nó.

### Bài 2 (Dễ) — Cầu thang dùng lại: byte VRAM, I và ba cái trần

Với N = 4096 float32, tính cho sáu phiên bản: số byte VRAM (cận trên, coi như cache không giữ gì), I\_VRAM, I\_shared, trần do VRAM, trần do shared, trần chung và thời gian tối thiểu. Sáu phiên bản: naive; tiled T = 16; tiled T = 32; register tiling với ô block 64 × 64, mỗi luồng 4 × 4; ô block 128 × 64, mỗi luồng 8 × 4; ô block 128 × 128, mỗi luồng 8 × 8 (v3 của Lab 4). (a) Bản nào bị chặn bởi VRAM, bản nào bởi shared? (b) Vì sao T = 32 có trần VRAM 3,58 TFLOP/s mà trần chung chỉ 2,40? (c) A6000 đo bản naive coalesced nhanh gấp 10 lần trần VRAM của mô hình (Bài giảng 1 mục 6). Vậy cột "trần" ở đây là gì?

**Gợi ý.** Một block BM × BN đọc (BM + BN)·K float, có (M/BM)(N/BN) block, nên byte = 4MNK(1/BM + 1/BN) và I\_VRAM = BM·BN / (2(BM + BN)). Mỗi luồng TM × TN đọc TM + TN float từ shared cho TM·TN FMA, nên I\_shared = TM·TN / (2(TM + TN)). Trần shared = I\_shared × 128 B × 30 SM × 2,5 GHz = I\_shared × 9,6 TB/s (giả định).

**Lời giải.**

(a) Naive, T = 16 và mọi bản register tiling bị chặn bởi VRAM trong mô hình này; chỉ T = 32 bị chặn bởi shared. Đi lên mỗi bậc, byte VRAM giảm: 549,8 → 34,4 → 17,2 → 8,6 → 6,4 → 4,3 GB, và trần chung tăng: 0,11 → 1,79 → 2,40 → 7,17 → 9,56 → 14,34 TFLOP/s.

(b) Tiling bằng shared chỉ đẩy I\_VRAM lên (T/4 = 8), còn I\_shared vẫn là 0,25 với mọi T, vì mỗi luồng vẫn tính một ô C và đọc 2 float shared cho mỗi FMA. Trần shared 0,25 × 9,6 = 2,4 TFLOP/s nằm dưới trần VRAM. Đây là con số 2,4 TFLOP/s (ước lượng) của Bài giảng 1 mục 6 và Bài giảng 2 mục 1. Chỉ khi mỗi luồng tính nhiều ô (4 × 4 cho I\_shared = 1; 8 × 8 cho I\_shared = 2) thì trần shared mới thôi là nút thắt; 8 × 8 vừa chạm đỉnh 19,2.

(c) Cột trần ở đây là **trần dưới của trần**: byte VRAM là cận trên vì L1, L2 giữ lại một phần, nên tốc độ thật có thể vượt nó. Nó đúng về thứ tự và về câu "phải sửa cái gì tiếp", không đúng về con số. Với 128 × 128, các block chạy cùng lúc dùng chung hàng A và cột B qua L2, nên 4,3 GB là cận trên; Lab 4 Bước 5 đo số thật bằng `dram__bytes_read.sum`.

```python
# b2_ladder.py - cau thang dung lai cua matmul 4096^3 float32: byte VRAM, I_VRAM, I_shared va ba tran
PEAK, BW = 19.2e12, 448e9
# GIA DINH (nhu Bai giang 2 muc 1): shared cap 128 byte/chu ky/SM, 30 SM, xung 2,5 GHz
SH_BW = 128 * 30 * 2.5e9                        # = 9,6e12 byte/s cho ca GPU
n = 4096
flop = 2 * n**3

def dong(ten, BM, BN, TM, TN):                  # TM = 0: khong dung shared
    byte = 4 * n**3 * (1 / BM + 1 / BN)         # moi block doc (BM + BN) * K float; khong tinh cache
    I_v = flop / byte                            # = BM*BN / (2(BM+BN))
    tran = {"dinh": PEAK, "VRAM": I_v * BW}
    if TM:
        I_s = TM * TN / (2 * (TM + TN))          # 2*TM*TN FLOP / 4*(TM+TN) byte shared
        tran["shared"] = I_s * SH_BW
        sh = f"I_shared {I_s:5.3f}, tran shared {tran['shared'] / 1e12:5.2f}"
    else:
        sh = "khong dung shared              "
    chan = min(tran, key=tran.get); P = tran[chan]
    print(f"{ten:28s}: VRAM {byte / 1e9:7.2f} GB, I_VRAM {I_v:5.2f}, tran VRAM {tran['VRAM'] / 1e12:5.2f};"
          f" {sh} -> tran chung {P / 1e12:5.2f} TFLOP/s ({chan}), t >= {flop / P * 1e3:6.1f} ms")

dong("naive", 1, 1, 0, 0)
dong("tiled T=16", 16, 16, 1, 1)
dong("tiled T=32", 32, 32, 1, 1)
dong("regtile 64x64, luong 4x4", 64, 64, 4, 4)
dong("regtile 128x64, luong 8x4", 128, 64, 8, 4)
dong("regtile 128x128, luong 8x8", 128, 128, 8, 8)
```

Kết quả (đã chạy):

```text
naive                       : VRAM  549.76 GB, I_VRAM  0.25, tran VRAM  0.11; khong dung shared               -> tran chung  0.11 TFLOP/s (VRAM), t >= 1227.1 ms
tiled T=16                  : VRAM   34.36 GB, I_VRAM  4.00, tran VRAM  1.79; I_shared 0.250, tran shared  2.40 -> tran chung  1.79 TFLOP/s (VRAM), t >=   76.7 ms
tiled T=32                  : VRAM   17.18 GB, I_VRAM  8.00, tran VRAM  3.58; I_shared 0.250, tran shared  2.40 -> tran chung  2.40 TFLOP/s (shared), t >=   57.3 ms
regtile 64x64, luong 4x4    : VRAM    8.59 GB, I_VRAM 16.00, tran VRAM  7.17; I_shared 1.000, tran shared  9.60 -> tran chung  7.17 TFLOP/s (VRAM), t >=   19.2 ms
regtile 128x64, luong 8x4   : VRAM    6.44 GB, I_VRAM 21.33, tran VRAM  9.56; I_shared 1.333, tran shared 12.80 -> tran chung  9.56 TFLOP/s (VRAM), t >=   14.4 ms
regtile 128x128, luong 8x8  : VRAM    4.29 GB, I_VRAM 32.00, tran VRAM 14.34; I_shared 2.000, tran shared 19.20 -> tran chung 14.34 TFLOP/s (VRAM), t >=    9.6 ms
```

**Khác CPU ở đâu:** CPU có cùng cầu thang RAM → cache → thanh ghi, nhưng hai bậc giữa do phần cứng tự lo, nên người viết code chỉ thấy hai mức: "vòng lặp đọc liền nhau" và "micro-kernel trong thanh ghi" (`mk_cpu.c`). Trên GPU, mỗi bậc là một dòng code bạn tự viết, và bậc nào thiếu thì trần của bậc đó chặn ngay.

### Bài 3 (Dễ) — Sector của một warp theo hình dạng block

Kernel naive (mỗi luồng một ô C, N = 4096). Với warp 0 của block (0, 0) ở một bước k, đếm số sector 32 B phải kéo về khi đọc A\[row\]\[k\], đọc B\[k\]\[col\], và khi ghi C, cho bảy cấu hình: x = hàng với block 32 × 32 và 32 × 8 (v0); x = cột với block 32 × 32, 32 × 8 (v1 của Lab 4), 16 × 16, 8 × 32 và 4 × 64. (a) Block 32 × 8 của Lab 4 có khác 32 × 32 của `matmul_demo.cu` không? (b) Vì sao 16 × 16 chỉ tốn 4 sector, ít hơn cả 32 × 32? (c) Có nên chọn block 4 × 64 không?

**Gợi ý.** Luồng thứ `lane` của warp có tx = lane mod blockDim.x, ty = lane / blockDim.x. Đếm số giá trị khác nhau của (địa chỉ byte) / 32. Cùng địa chỉ thì phát chung một sector.

**Lời giải.**

(a) Không khác: warp chỉ gồm 32 luồng có `threadIdx.x` liền nhau, nên khi blockDim.x = 32, warp luôn là một hàng ty, bất kể blockDim.y. Cả hai đều 33 sector với x = hàng và 5 sector với x = cột (con số 33 / 5 của Bài giảng 1 mục 3). blockDim.y chỉ đổi số warp mỗi block, tức occupancy.

(b) Với 16 × 16, warp là hai hàng × 16 cột: A cần 2 địa chỉ (2 sector), B cần 16 float liền nhau = 64 B (2 sector, hai hàng dùng chung). Tổng 4 sector = 128 B cho 64 FLOP, ít hơn 5 sector của 32 × 32. Không có hình nào "đúng" duy nhất; điều kiện cần là x chạy theo cột và mỗi đoạn liền nhau theo x dài ít nhất 8 float (32 B, một sector).

(c) Không. Với 4 × 64, mỗi warp chạm 8 hàng: A tốn 8 sector, B chỉ đọc 16 B nhưng vẫn kéo cả sector 32 B. Tổng 9 sector, ghi C 8 sector. Khi blockDim.x nhỏ hơn 8, một nửa sector B bị bỏ phí ở mọi bước k.

```python
# b3_sector.py - so sector 32 B ma warp 0 cua block (0, 0) keo ve o mot buoc k, theo hinh dang block
# Kernel naive: moi luong mot o C. "x = cot" la v1/mm_naive_colx, "x = hang" la v0/mm_naive_rowx.
N, k = 4096, 0
def warp_dia_chi(bdx, bdy, x_la_cot):
    a, b, c = [], [], []
    for lane in range(32):                      # luong lien nhau theo threadIdx.x truoc, roi threadIdx.y
        tx, ty = lane % bdx, lane // bdx
        row, col = (ty, tx) if x_la_cot else (tx, ty)
        a.append(4 * (row * N + k)); b.append(4 * (k * N + col)); c.append(4 * (row * N + col))
    return a, b, c
sec = lambda ds: len({d // 32 for d in ds})
for bdx, bdy, cot in [(32, 32, False), (32, 8, False), (32, 32, True), (32, 8, True),
                      (16, 16, True), (8, 32, True), (4, 64, True)]:
    a, b, c = warp_dia_chi(bdx, bdy, cot)
    sa, sb, sc = sec(a), sec(b), sec(c)
    print(f"block {bdx:2d} x {bdy:2d}, x = {'cot ' if cot else 'hang'}: doc A {sa:2d}, doc B {sb:2d}"
          f" -> {sa + sb:2d} sector = {32 * (sa + sb):4d} B cho 64 FLOP; ghi C {sc:2d} sector")
```

Kết quả (đã chạy):

```text
block 32 x 32, x = hang: doc A 32, doc B  1 -> 33 sector = 1056 B cho 64 FLOP; ghi C 32 sector
block 32 x  8, x = hang: doc A 32, doc B  1 -> 33 sector = 1056 B cho 64 FLOP; ghi C 32 sector
block 32 x 32, x = cot : doc A  1, doc B  4 ->  5 sector =  160 B cho 64 FLOP; ghi C  4 sector
block 32 x  8, x = cot : doc A  1, doc B  4 ->  5 sector =  160 B cho 64 FLOP; ghi C  4 sector
block 16 x 16, x = cot : doc A  2, doc B  2 ->  4 sector =  128 B cho 64 FLOP; ghi C  4 sector
block  8 x 32, x = cot : doc A  4, doc B  1 ->  5 sector =  160 B cho 64 FLOP; ghi C  4 sector
block  4 x 64, x = cot : doc A  8, doc B  1 ->  9 sector =  288 B cho 64 FLOP; ghi C  8 sector
```

**Khác CPU ở đâu:** trên CPU không có khái niệm "hình dạng block"; một luồng duyệt ô C theo thứ tự nào là việc của vòng lặp. Trên GPU, cùng một kernel, chỉ đổi hai con số trong `dim3 block(...)` là đổi số sector mỗi lệnh từ 4 lên 9, hay lên 33 nếu gán nhầm x.

### Bài 4 (Dễ) — Bank conflict khi đọc và ghi ô shared của matmul

Đếm số lượt phục vụ (1 = không xung đột) cho từng lệnh của một warp: (a) `mm_tiled<32>`: đọc `As[ty][k]` và `Bs[k][tx]`. (b) Một bạn chép B **chuyển vị** vào shared rồi đọc `Bs[tx][k]`, với `Bs[32][32]` và `Bs[32][33]`. (c) v3 của Lab 4 (warp 0 gồm t = 0..31, tx = t mod 16, ty = t / 16): đọc `Bs[k][tx + 16n]`, so với cách giao cột liền nhau `Bs[k][tx*8 + n]`; đọc `As[ty + 16m][k]` với `As[128][8]`. (d) v4 ghi chuyển vị `AsT[c + j][r]` với r = t / 2, c = (t mod 2)·4, khi mỗi hàng của `AsT` rộng 128, 129 và 132 float. Rộng 129 có được không?

**Gợi ý.** Float thứ i nằm ở bank i mod 32. Cùng địa chỉ thì phát chung. Số lượt = số địa chỉ khác nhau lớn nhất trên cùng một bank (tuần 12, Bài 2).

**Lời giải.**

(a) `As[ty][k]`: cả warp một địa chỉ, **1 lượt** (phát chung). `Bs[k][tx]`: 32 ô liền nhau, **1 lượt**. Matmul tiled không cần cột đệm.

(b) `Bs[tx][k]` là đọc **cột**: 32 địa chỉ cách nhau 32 float, cùng bank: **32 lượt**. Đệm thành 33 thì 1 lượt. Bài học: cột đệm chỉ cần khi bạn đọc cột, và cách đơn giản hơn là đừng chép chuyển vị khi không cần.

(c) `Bs[k][tx + 16n]`: 16 ô liền nhau (hai nửa warp đọc chung), **1 lượt**. `Bs[k][tx*8 + n]`: 16 địa chỉ cách nhau 8 float chỉ rơi vào 4 bank, **4 lượt**: cùng 64 FMA mà mỗi lệnh đọc B chậm 4 lần. `As[ty + 16m][k]`: chỉ 2 địa chỉ (ty = 0, 1), cách nhau 8 float, khác bank: **1 lượt**. Khớp phần (2) của `matmul_sim.py`.

(d) Rộng 128: hai luồng t và t + 1 cùng r, c lệch 4, địa chỉ cách 512 float, cùng bank: **2 lượt**. Rộng 132: lệch 528 float = 16 bank: **1 lượt**. Rộng 129 vẫn **2 lượt** (lệch 516 mod 32 = 4 bank, đụng luồng có r lớn hơn 4), và tệ hơn: hàng 1 bắt đầu ở byte 516, không chia hết cho 16, nên lệnh đọc `float4` `AsT[k][ty*4]` gây `misaligned address`. Cột đệm của v4 phải vừa phá bank, vừa giữ hàng là bội 4 float.

```python
# b4_bank.py - so luot phuc vu shared (32 bank, float thu i o bank i mod 32) cho cac lenh cua matmul
from collections import defaultdict
def luot(chi_so):                               # cung dia chi -> phat chung, khong tinh xung dot
    tb = defaultdict(set)
    for i in chi_so: tb[i % 32].add(i)
    return max(len(v) for v in tb.values())
W = range(32)
k = 3
# (a) mm_tiled T = 32: warp = 1 hang ty, tx = 0..31
print("(a) T=32  doc As[ty][k]          :", luot([0 * 32 + k for t in W]))
print("(a) T=32  doc Bs[k][tx]          :", luot([k * 32 + t for t in W]))
# (b) ban 'chep B chuyen vi' Bs[tx][k], rong 32 va 33
for w in (32, 33):
    print(f"(b) Bs[{32}][{w}] doc Bs[tx][k]     :", luot([t * w + k for t in W]))
# (c) v3: block 256 = luoi 16 x 16, warp 0 gom t = 0..31 -> tx = t % 16, ty = t // 16
n = 2
print("(c) v3 doc Bs[k][tx + 16n]       :", luot([k * 128 + (t % 16) + 16 * n for t in W]))
print("(c) v3 doc Bs[k][tx*8 + n]       :", luot([k * 128 + (t % 16) * 8 + n for t in W]))
print("(c) v3 doc As[ty + 16m][k] (BK=8):", luot([((t // 16) + 16 * 1) * 8 + k for t in W]))
# (d) v4 ghi chuyen vi AsT[c + j][r], r = t / 2, c = (t % 2) * 4, j = 0
for w in (128, 129, 132):
    print(f"(d) v4 ghi AsT[c+j][r], rong {w}  :", luot([((t % 2) * 4 + 0) * w + t // 2 for t in W]),
          f"| hang 1 bat dau o byte {4 * w}, {'chia het' if 4 * w % 16 == 0 else 'KHONG chia het'} cho 16")
```

Kết quả (đã chạy):

```text
(a) T=32  doc As[ty][k]          : 1
(a) T=32  doc Bs[k][tx]          : 1
(b) Bs[32][32] doc Bs[tx][k]     : 32
(b) Bs[32][33] doc Bs[tx][k]     : 1
(c) v3 doc Bs[k][tx + 16n]       : 1
(c) v3 doc Bs[k][tx*8 + n]       : 4
(c) v3 doc As[ty + 16m][k] (BK=8): 1
(d) v4 ghi AsT[c+j][r], rong 128  : 2 | hang 1 bat dau o byte 512, chia het cho 16
(d) v4 ghi AsT[c+j][r], rong 129  : 2 | hang 1 bat dau o byte 516, KHONG chia het cho 16
(d) v4 ghi AsT[c+j][r], rong 132  : 1 | hang 1 bat dau o byte 528, chia het cho 16
```

**Khác CPU ở đâu:** cache L1 của CPU cũng chia bank, nhưng một lõi chỉ đọc vài vector mỗi chu kỳ và phần cứng lo phần còn lại, nên người viết BLAS hiếm khi đếm bank. Trên GPU, mỗi lệnh đọc shared là 32 địa chỉ cùng lúc, và chọn `tx + 16n` hay `tx*8 + n` là chọn giữa 1 và 4 lượt.

### Bài 5 (Vừa) — Chọn kích thước ô theo giới hạn của sm\_120

Bạn có chín cấu hình cho matmul N = 4096. Số thanh ghi là **giả sử** `-Xptxas -v` báo như sau (A, B, C: 32; D: 48; E, F, H: 128; I: 168). Với mỗi cấu hình, tính số luồng, shared mỗi block, số block mỗi SM, occupancy và giới hạn chặn, I\_VRAM, I\_shared, số block và số lượt (wave) trên 30 SM; cấu hình nào không chạy được và vì sao. Cuối cùng chọn một cấu hình và giải thích.

(A) tiled T = 16. (B) tiled T = 32. (C) tiled T = 64. (D) ô block 64 × 64, BK = 8, mỗi luồng 4 × 4. (E) 128 × 128, BK = 8, mỗi luồng 8 × 8 (v3). (F) như E với BK = 32. (G) như E với BK = 64. (H) 256 × 128, BK = 8, mỗi luồng 8 × 8. (I) 128 × 128, BK = 8, mỗi luồng 16 × 8.

**Gợi ý.** Số luồng = (BM/TM)(BN/TN), phải ≤ 1.024. Shared = 4(BM + BN)·BK byte; `__shared__` khai báo tĩnh tối đa 48 KB mỗi block. Block/SM = min(48 / w, 24, 65.536 / (r × luồng), 100 KB / (shared + 1 KB)), r làm tròn lên bội 8 (công thức tuần 12). Công thức I như Bài 2.

**Lời giải.**

Không chạy được: **C** cần 4.096 luồng mỗi block (gấp 4 giới hạn) dù shared 32 KB vẫn vừa. **G** cần 64 KB shared tĩnh, vượt 48 KB: nvcc báo lỗi lúc biên dịch. Muốn dùng hơn 48 KB phải chuyển sang shared động (`extern __shared__`) và gọi `cudaFuncSetAttribute(kernel, cudaFuncAttributeMaxDynamicSharedMemorySize, ...)`; khi đó 65 KB mỗi block chỉ còn 1 block/SM.

Chạy được, xếp theo I\_shared: A và B (0,25) bị trần shared 2,4 TFLOP/s của Bài 2, dù A có occupancy 100%. D (1,0) có 83% occupancy nhưng trần 7,2 TFLOP/s. E, F, H đạt I\_shared = 2 với 33% occupancy (chặn bởi thanh ghi). I có I\_shared 2,67 nhưng 25% occupancy và 168 thanh ghi mỗi luồng, sát ngưỡng spill.

Chọn **E** (v3 của Lab 4): I\_shared chạm mức cần 2, I\_VRAM 32, 2 block mỗi SM nên khi block này chờ `__syncthreads()` hay chờ nạp ô mới thì block kia đang tính, và 1.024 block chạy trong 18 lượt (17 lượt đầy, lượt cuối chỉ 4 block; xem Bài 10). F giữ cùng occupancy (thanh ghi chặn, không phải shared) và giảm số lần `__syncthreads()` 4 lần, nên là ứng viên đáng đo thêm. H có I\_VRAM 42,7, ngay điểm gãy 43, nhưng chỉ 1 block mỗi SM: lúc block đó chờ nạp, SM không còn việc gì. Không có cách nào biết chắc E hay F nhanh hơn trước khi đo; đó là lý do cuBLAS và Triton thử nhiều cấu hình.

```python
# b5_tile.py - chon cau hinh o cho matmul tren RTX 5060 (sm_120): occupancy, I, so luot, gioi han cung
# So cua sm_120 (Blackwell Tuning Guide, CC 12.0): moi SM 48 warp, 32 block, 65.536 thanh ghi, 100 KB shared, ~1 KB he thong giu moi block.
# Moi block toi da 1.024 luong; moi luong toi da 255 thanh ghi; __shared__ tinh toi da 48 KB moi block.
MAXW, MAXB, REGS, SH_SM, SM = 48, 32, 65536, 100 * 1024, 30
N = 4096

def cauhinh(ten, BM, BN, BK, TM, TN, regs):
    th = (BM // TM) * (BN // TN)                  # so luong moi block
    sh = 4 * (BM + BN) * BK                       # o A BM x BK + o B BK x BN, float
    loi = []
    if th > 1024: loi.append(f"{th} luong > 1024")
    if regs > 255: loi.append("thanh ghi > 255")
    if sh > 48 * 1024: loi.append("shared tinh > 48 KB")
    if loi:
        print(f"{ten:34s}: {th:4d} luong, shared {sh / 1024:5.1f} KB -> KHONG CHAY: {', '.join(loi)}"); return
    w = th // 32
    r = (regs + 7) // 8 * 8
    lim = {"warp": MAXW // w, "block": MAXB, "thanh ghi": REGS // (r * th), "shared": SH_SM // (sh + 1024)}
    nb = min(lim.values()); chan = min(lim, key=lim.get)
    I_v = BM * BN / (2 * (BM + BN)); I_s = TM * TN / (2 * (TM + TN))
    nblk = (N // BM) * (N // BN); luot = -(-nblk // (SM * nb))
    print(f"{ten:34s}: {th:4d} luong, {regs:3d} reg, shared {sh / 1024:5.1f} KB -> {nb} block/SM = {nb * w:2d} warp"
          f" = {nb * w / MAXW:4.0%} ({chan}); I_VRAM {I_v:5.1f}, I_shared {I_s:4.2f}; N=4096: {nblk} block, {luot} luot")

cauhinh("(A) tiled T=16", 16, 16, 16, 1, 1, 32)
cauhinh("(B) tiled T=32", 32, 32, 32, 1, 1, 32)
cauhinh("(C) tiled T=64", 64, 64, 64, 1, 1, 32)
cauhinh("(D) 64x64, BK=8, luong 4x4", 64, 64, 8, 4, 4, 48)
cauhinh("(E) 128x128, BK=8, luong 8x8 (v3)", 128, 128, 8, 8, 8, 128)
cauhinh("(F) 128x128, BK=32, luong 8x8", 128, 128, 32, 8, 8, 128)
cauhinh("(G) 128x128, BK=64, luong 8x8", 128, 128, 64, 8, 8, 128)
cauhinh("(H) 256x128, BK=8, luong 8x8", 256, 128, 8, 8, 8, 128)
cauhinh("(I) 128x128, BK=8, luong 16x8", 128, 128, 8, 16, 8, 168)
```

Kết quả (đã chạy):

```text
(A) tiled T=16                    :  256 luong,  32 reg, shared   2.0 KB -> 6 block/SM = 48 warp = 100% (warp); I_VRAM   4.0, I_shared 0.25; N=4096: 65536 block, 365 luot
(B) tiled T=32                    : 1024 luong,  32 reg, shared   8.0 KB -> 1 block/SM = 32 warp =  67% (warp); I_VRAM   8.0, I_shared 0.25; N=4096: 16384 block, 547 luot
(C) tiled T=64                    : 4096 luong, shared  32.0 KB -> KHONG CHAY: 4096 luong > 1024
(D) 64x64, BK=8, luong 4x4        :  256 luong,  48 reg, shared   4.0 KB -> 5 block/SM = 40 warp =  83% (thanh ghi); I_VRAM  16.0, I_shared 1.00; N=4096: 4096 block, 28 luot
(E) 128x128, BK=8, luong 8x8 (v3) :  256 luong, 128 reg, shared   8.0 KB -> 2 block/SM = 16 warp =  33% (thanh ghi); I_VRAM  32.0, I_shared 2.00; N=4096: 1024 block, 18 luot
(F) 128x128, BK=32, luong 8x8     :  256 luong, 128 reg, shared  32.0 KB -> 2 block/SM = 16 warp =  33% (thanh ghi); I_VRAM  32.0, I_shared 2.00; N=4096: 1024 block, 18 luot
(G) 128x128, BK=64, luong 8x8     :  256 luong, shared  64.0 KB -> KHONG CHAY: shared tinh > 48 KB
(H) 256x128, BK=8, luong 8x8      :  512 luong, 128 reg, shared  12.0 KB -> 1 block/SM = 16 warp =  33% (thanh ghi); I_VRAM  42.7, I_shared 2.00; N=4096: 512 block, 18 luot
(I) 128x128, BK=8, luong 16x8     :  128 luong, 168 reg, shared   8.0 KB -> 3 block/SM = 12 warp =  25% (thanh ghi); I_VRAM  32.0, I_shared 2.67; N=4096: 1024 block, 12 luot
```

Máy tính này là ước lượng (bỏ qua đơn vị cấp phát thật của thanh ghi và shared). Số có thẩm quyền là của `cudaOccupancyMaxActiveBlocksPerMultiprocessor` và của `-Xptxas -v` trên máy bạn.

**Khác CPU ở đâu:** trên CPU, cỡ khối chỉ cần vừa cache, và khối to hơn không làm mất luồng nào (`matmul_cpu_demo.c` chạy BS = 128 với một luồng). Trên GPU, mỗi lựa chọn ô đồng thời đổi bốn con số: số luồng, thanh ghi, shared và số block, và một trong bốn cái đó luôn là nút chặn.

### Bài 6 (Vừa) — Tìm lỗi: sai chỉ số và thiếu `__syncthreads()` trong kernel tiled

Kernel dưới đây là `mm_tiled` T = 16 có ba chỗ đánh dấu, chưa chắc chỗ nào cũng sai. Nó biên dịch không lỗi, không cảnh báo. (a) Với dòng (1) và chỗ (2), nói hậu quả và cách sửa. (b) Dòng (3) có phải lỗi không? Khi nào nó thành lỗi? (c) Lỗi (2) có làm sai kết quả mọi lần không? Chạy `b6_sim.py` để trả lời.

```cpp
// b6_bug.cu - BAN CO LOI: matmul tiled T = 16, N chia het cho 16 (tim 3 cho danh dau)
#include "cuda_check.h"
#define T 16

__global__ void mm_tiled_bug(const float* A, const float* B, float* C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int row = blockIdx.x * T + ty;                              // (3)
    int col = blockIdx.y * T + tx;                              // (3)
    float sum = 0.0f;
    for (int p = 0; p < N; p += T) {
        As[ty][tx] = A[(size_t)row * N + p + tx];
        Bs[ty][tx] = B[(size_t)(p + tx) * N + col];             // (1)
        __syncthreads();
        for (int k = 0; k < T; k++) sum += As[ty][k] * Bs[k][tx];
                                                                // (2)
    }
    C[(size_t)row * N + col] = sum;
}

int main() {
    const int N = 1024;
    const size_t bytes = (size_t)N * N * sizeof(float);
    float *dA, *dB, *dC;
    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));
    dim3 block(T, T), grid(N / T, N / T);
    mm_tiled_bug<<<grid, block>>>(dA, dB, dC, N);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaDeviceSynchronize());
    CUDA_CHECK(cudaFree(dA)); CUDA_CHECK(cudaFree(dB)); CUDA_CHECK(cudaFree(dC));
    return 0;
}
```

**Gợi ý.** Viết ra Bs\[k\]\[tx\] là số nào của B theo dòng (1): nó có phụ thuộc k không? Với (2), nhớ hai việc của hai `__syncthreads()` ở Bài giảng 1 mục 4. Với (3), đếm xem mỗi ô C có được đúng một luồng tính không, và warp còn đọc liền nhau không.

**Lời giải.**

(1) Luồng (tx, ty) nạp B\[p + tx\]\[col\] vào Bs\[ty\]\[tx\], nên Bs\[k\]\[tx\] = B\[p + tx\]\[col\] với mọi k: vòng trong tính Σ\_k A\[row\]\[p + k\] · B\[p + tx\]\[col\], một số B nhân với cả đoạn hàng A. Mô phỏng với N = 32 lệch tới 230 trên số nguyên nhỏ. Sửa: `B[(size_t)(p + ty) * N + col]`. Mẹo nhớ: ô shared luôn nạp theo cùng hình dạng `X[hàng gốc + ty][cột gốc + tx]`; tx chỉ được cộng vào chỉ số cột.

(2) Thiếu `__syncthreads()` sau vòng nhân. Warp nhanh xong pha p, sang pha p + T và ghi đè hàng của nó trong As, Bs, trong khi warp chậm còn đọc Bs\[k\]\[tx\] của pha cũ (Bs\[k\] là hàng do warp khác nạp). Sửa: thêm `__syncthreads();` ngay sau vòng `for (k ...)`, ngoài mọi `if`.

(3) **Không phải lỗi** với ma trận vuông: block (bx, by) tính ô C ở hàng bx·16.., cột by·16.., mỗi ô C vẫn đúng một luồng, và tx vẫn chạy theo cột nên warp vẫn đọc liền nhau. Mô phỏng in sai số 0. Nó chỉ đổi thứ tự các block chạy. Nó thành lỗi khi ma trận không vuông: C (M × N) với grid (N/T, M/T) theo quy ước "x là cột" sẽ để row chạy tới N và col tới M. Giữ quy ước của tuần 11: x → cột, y → hàng, cho cả threadIdx lẫn blockIdx.

(c) Không phải mọi lần. Với bộ lập lịch chọn warp ngẫu nhiên sau mỗi bước k, block (0, 0) sai 1.969 / 2.000 lần khi thiếu vạch (b) và 0 / 2.000 khi có. GPU thật không xếp warp ngẫu nhiên, nên tỉ lệ trên máy bạn có thể là 0% hôm nay và khác đi khi đổi N, T, driver hay GPU. Kiểm lỗi loại này trên PC bằng `compute-sanitizer --tool racecheck` (xem `compute-sanitizer --help` trên bản của bạn), đừng dựa vào cột Đạt.

Mô phỏng (số nguyên nhỏ để so bằng `==`; chạy khoảng 20 giây trên sandbox):

```python
# b6_sim.py - chay cong thuc chi so cua b6_bug.cu cho moi luong bang python, va mo phong loi thieu
# __syncthreads() thu hai bang mot bo lap lich chon warp ngau nhien.
import random
import numpy as np

def tiled(A, B, T, bug_nap_B=False, doi_block=False):
    """Chay kernel tiled tuan tu, dong bo dung (moi pha: ca block nap xong roi moi nhan)."""
    N = A.shape[0]; C = np.full((N, N), np.nan); ghi = np.zeros((N, N), int)
    for bx in range(N // T):
        for by in range(N // T):
            As = np.zeros((T, T)); Bs = np.zeros((T, T)); s = np.zeros((T, T))
            for p in range(0, N, T):
                for ty in range(T):
                    for tx in range(T):
                        row = (bx if doi_block else by) * T + ty
                        col = (by if doi_block else bx) * T + tx
                        As[ty, tx] = A[row, p + tx]
                        Bs[ty, tx] = B[p + tx, col] if bug_nap_B else B[p + ty, col]
                for ty in range(T):
                    for tx in range(T):
                        s[ty, tx] += sum(As[ty, k] * Bs[k, tx] for k in range(T))
            for ty in range(T):
                for tx in range(T):
                    row = (bx if doi_block else by) * T + ty
                    col = (by if doi_block else bx) * T + tx
                    C[row, col] = s[ty, tx]; ghi[row, col] += 1
    return C, ghi

rng = np.random.default_rng(0)
N, T = 32, 16
A = rng.integers(-4, 5, (N, N)).astype(float); B = rng.integers(-4, 5, (N, N)).astype(float)
for ten, kw in (("dung", {}), ("loi (1): B[p + tx]", {"bug_nap_B": True}), ("dong (3): doi blockIdx", {"doi_block": True})):
    C, ghi = tiled(A, B, T, **kw)
    print(f"{ten:24s}: max|C - A@B| = {np.abs(C - A @ B).max():6.1f}, moi o C ghi dung 1 lan: {'CO' if (ghi == 1).all() else 'KHONG'}")

# Loi (2): mot block T = 16 (256 luong = 8 warp, moi warp 2 hang ty), N = 32 -> 2 pha.
# Moi warp: nap pha 0 | vach (a) | 16 buoc k | [vach (b)] | nap pha 1 | vach (a) | 16 buoc k.
def mot_block(co_vach_b, r):
    As = np.full((T, T), -99.0); Bs = np.full((T, T), -99.0); s = np.zeros((T, T))
    def nap(w, p):
        for ty in (2 * w, 2 * w + 1):
            for tx in range(T):
                As[ty, tx] = A[ty, p + tx]; Bs[ty, tx] = B[p + ty, tx]
    def buoc(w, k):
        for ty in (2 * w, 2 * w + 1):
            for tx in range(T):
                s[ty, tx] += As[ty, k] * Bs[k, tx]
    prog = []
    for p in (0, T):
        prog += [("nap", p), ("vach", None)] + [("k", k) for k in range(T)]
        if co_vach_b: prog.append(("vach", None))
    pc = [0] * 8
    while any(pc[w] < len(prog) for w in range(8)):
        cho = [w for w in range(8) if pc[w] < len(prog) and prog[pc[w]][0] == "vach"]
        chay = [w for w in range(8) if pc[w] < len(prog) and prog[pc[w]][0] != "vach"]
        if not chay:                                   # moi warp con lai deu dang o vach: mo vach
            for w in cho: pc[w] += 1
            continue
        w = r.choice(chay); op, v = prog[pc[w]]
        nap(w, v) if op == "nap" else buoc(w, v)
        pc[w] += 1
    return np.array_equal(s, A[:T] @ B[:, :T])

r = random.Random(1)
for co in (True, False):
    sai = sum(not mot_block(co, r) for _ in range(2000))
    print(f"{'co' if co else 'THIEU'} vach (b): {sai:4d} / 2000 lan block (0,0) ra ket qua sai")
```

Kết quả (đã chạy):

```text
dung                    : max|C - A@B| =    0.0, moi o C ghi dung 1 lan: CO
loi (1): B[p + tx]      : max|C - A@B| =  230.0, moi o C ghi dung 1 lan: CO
dong (3): doi blockIdx  : max|C - A@B| =    0.0, moi o C ghi dung 1 lan: CO
co vach (b):    0 / 2000 lan block (0,0) ra ket qua sai
THIEU vach (b): 1969 / 2000 lan block (0,0) ra ket qua sai
```

Bản đã sửa (**chưa biên dịch bằng nvcc**; đã qua clang host và device với header giả, như bản lỗi):

```cpp
// b6_fix.cu - ban da sua: nvcc -O3 -arch=sm_120 b6_fix.cu -o b6_fix
#include "cuda_check.h"
#define T 16

__global__ void mm_tiled_fix(const float* A, const float* B, float* C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int row = blockIdx.y * T + ty;                              // (3) y -> hang, x -> cot
    int col = blockIdx.x * T + tx;
    float sum = 0.0f;
    for (int p = 0; p < N; p += T) {
        As[ty][tx] = A[(size_t)row * N + p + tx];
        Bs[ty][tx] = B[(size_t)(p + ty) * N + col];             // (1) hang p + ty cua B
        __syncthreads();
        for (int k = 0; k < T; k++) sum += As[ty][k] * Bs[k][tx];
        __syncthreads();                                        // (2) dung xong o cu moi duoc ghi de
    }
    C[(size_t)row * N + col] = sum;
}

int main() {
    const int N = 1024;
    const size_t bytes = (size_t)N * N * sizeof(float);
    float *dA, *dB, *dC;
    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));
    dim3 block(T, T), grid(N / T, N / T);
    mm_tiled_fix<<<grid, block>>>(dA, dB, dC, N);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaDeviceSynchronize());
    CUDA_CHECK(cudaFree(dA)); CUDA_CHECK(cudaFree(dB)); CUDA_CHECK(cudaFree(dC));
    return 0;
}
```

Hai file chỉ cấp phát, không nạp dữ liệu: chúng để đọc và biên dịch thử. Muốn kiểm đúng sai trên GPU, chép `mm_tiled_fix` vào `matmul_demo.cu` thay cho `mm_tiled<16>` và xem dòng "so o sai".

**Khác CPU ở đâu:** bản blocked trên CPU (`matmul_cpu_demo.c`) cũng có chỉ số khối, nhưng một luồng vừa nạp vừa đọc theo đúng thứ tự câu lệnh, nên sai chỉ số thì sai mọi lần và không có lỗi kiểu (2). Trên GPU, lỗi (2) phụ thuộc thứ tự các warp, nên nó có thể qua mọi lần kiểm trên máy bạn rồi sai trên máy khác.

### Bài 7 (Vừa) — Tìm lỗi biên: N không chia hết cho T

Kernel dưới chạy với N = 1000, T = 32 (1000 không chia hết cho 32). Nó biên dịch không lỗi, không cảnh báo. (a) Mỗi chỗ (1), (2), (3) gây hậu quả gì? Đếm bằng số. (b) Viết bản sửa. (c) Ở Lab 4, chạy v3, v4 với N = 1000 thì chương trình báo `N phai chia het cho 128`. Nếu bạn đệm ma trận lên 1024 để dùng v3, tốn thêm bao nhiêu phần trăm FLOP?

```cpp
// b7_bug.cu - BAN CO LOI: matmul tiled T = 32 cho N bat ky (tim 3 cho danh dau)
#include "cuda_check.h"
#define T 32

__global__ void mm_tiled_bien(const float* A, const float* B, float* C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int row = blockIdx.y * T + ty, col = blockIdx.x * T + tx;
    if (row >= N || col >= N) return;                           // (1)
    float sum = 0.0f;
    for (int p = 0; p < N; p += T) {
        As[ty][tx] = A[(size_t)row * N + p + tx];               // (2)
        Bs[ty][tx] = B[(size_t)(p + ty) * N + col];             // (2)
        __syncthreads();
        for (int k = 0; k < T; k++) sum += As[ty][k] * Bs[k][tx];
        __syncthreads();
    }
    C[(size_t)row * N + col] = sum;
}

int main() {
    const int N = 1000;
    const size_t bytes = (size_t)N * N * sizeof(float);
    float *dA, *dB, *dC;
    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));
    dim3 block(T, T), grid(N / T, N / T);                       // (3)
    mm_tiled_bien<<<grid, block>>>(dA, dB, dC, N);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaDeviceSynchronize());
    CUDA_CHECK(cudaFree(dA)); CUDA_CHECK(cudaFree(dB)); CUDA_CHECK(cudaFree(dC));
    return 0;
}
```

**Gợi ý.** 1000 / 32 = 31 dư 8. Xem pha cuối p = 992: luồng tx ≥ 8 đọc cột nào của A, luồng ty ≥ 8 đọc hàng nào của B? Với (1), hỏi: ai nạp As\[ty\]\[tx\] khi luồng (tx, ty) đã `return`? Quy tắc của Programming Guide: `__syncthreads()` trong code rẽ nhánh chỉ được phép khi điều kiện giống nhau cho cả block.

**Lời giải.**

(3) `grid(N / T, N / T)` chia nguyên thành 31 × 31 block, phủ 992 × 992: **15.936 ô C không ai tính** (8 hàng cuối và 8 cột cuối), C giữ nguyên giá trị cũ. Sửa: `(N + T - 1) / T`, thành 32 × 32 block = 1.048.576 luồng cho 1.000.000 ô, 48.576 luồng thừa (4,6%).

(1) Sau khi sửa (3), 63 trong 1.024 block (hàng block cuối và cột block cuối) có luồng thừa `return` trước `__syncthreads()`. Hai hậu quả. Thứ nhất, điều kiện rẽ nhánh khác nhau trong block, nên theo Programming Guide hành vi không xác định: có thể treo, có thể chạy tiếp. Thứ hai, kể cả khi nó chạy tiếp, kết quả vẫn sai: luồng (tx ≥ 8, ty) của cột block cuối đã thoát, nên không ai nạp As\[ty\]\[8..31\] = A\[row\]\[p + 8 .. p + 31\], trong khi các luồng hợp lệ cùng hàng cần đủ 32 số đó. Sửa: không `return` sớm; mọi luồng đi hết vòng, nạp 0 khi ngoài biên, và chỉ kiểm biên ở lệnh ghi C.

(2) Ở pha cuối p = 992, luồng tx ≥ 8 đọc A\[row\]\[1000..1023\], tức phần đầu của hàng row + 1: đúng bộ nhớ nhưng sai số, không báo lỗi gì. Với row = 999 nó đọc vượt cuối mảng 24 float. Luồng ty ≥ 8 đọc B\[1000..1023\]\[col\], vượt cuối B tới 24.000 float (94 KiB): có thể ra rác, có thể báo `an illegal memory access`. Sửa: `(row < N && p + tx < N) ? ... : 0.0f` và `(p + ty < N && col < N) ? ... : 0.0f`, đúng như `mm_tiled` của `matmul_demo.cu`. Nạp 0 không làm sai tổng vì 0 nhân gì cũng bằng 0.

Mô phỏng trên N = 10, T = 4 (bộ nhớ sau cuối mảng được điền NaN để dễ thấy; GPU thật có rác bất kỳ): không kiểm biên thì cả 100 ô đều sai, vì ô nào cũng cộng một tích với số ngoài mảng ở pha cuối; có kiểm biên thì 0 ô sai.

(c) 1024³ / 1000³ − 1 = **7,37%** FLOP thừa, chưa kể chép ma trận sang bộ đệm mới. Với một lần nhân, đệm thường vẫn lợi hơn dùng bản tiled có kiểm biên, vì v3 nhanh hơn v2 vài lần (Lab 4, Kết quả kỳ vọng). Lưu ý: N = 1000 có mỗi hàng 4.000 byte, chia hết cho 16, nên `float4` vẫn thẳng hàng; thứ thiếu là kiểm biên của v3, v4, không phải căn chỉnh.

```python
# b7_bien.py - dem hau qua cua 3 loi bien trong b7_bug.cu (N = 1000, T = 32) va kiem ban sua tren N nho
import numpy as np
N, T = 1000, 32
g_sai, g_dung = N // T, -(-N // T)
print(f"(3) grid {g_sai} x {g_sai} phu {g_sai * T} x {g_sai * T}: {N * N - (g_sai * T) ** 2:,} o C khong ai tinh")
luong = (g_dung * T) ** 2
print(f"    grid {g_dung} x {g_dung}: {luong:,} luong cho {N * N:,} o, {luong - N * N:,} luong thua = {(luong - N * N) / luong:.1%}")
print(f"(1) block co luong thua (return som truoc __syncthreads): {2 * g_dung - 1} / {g_dung ** 2}")
# (2) pha cuoi p = 992, nap khong kiem bien: chi so lon nhat ma mot luong HOP LE (row, col < N) cham toi
p = (N - 1) // T * T
maxA = (N - 1) * N + p + (T - 1); maxB = (p + T - 1) * N + (N - 1)
print(f"(2) pha cuoi p = {p}: luong tx >= {N - p} doc A[row][{N}..{p + T - 1}] = sang hang row + 1;"
      f" A lon nhat {maxA:,} (vuot cuoi {maxA - (N * N - 1)} float), B lon nhat {maxB:,} (vuot {maxB - (N * N - 1):,} float = {4 * (maxB - N * N + 1) / 1024:.0f} KiB)")
print(f"(4) dem N len 1024 cho v3: FLOP them {1024 ** 3 / N ** 3 - 1:.2%}")

def tiled(A, B, T, kiem_bien):                  # chay kernel tren mang phang; ngoai mang la rac (NaN)
    n = A.shape[0]; g = -(-n // T)
    Af = np.concatenate([A.ravel(), np.full(4 * T * n, np.nan)]); Bf = np.concatenate([B.ravel(), np.full(4 * T * n, np.nan)])
    C = np.zeros((n, n))
    for by in range(g):
        for bx in range(g):
            s = np.zeros((T, T)); As = np.zeros((T, T)); Bs = np.zeros((T, T))
            for p in range(0, n, T):
                for ty in range(T):
                    for tx in range(T):
                        row, col = by * T + ty, bx * T + tx
                        if kiem_bien:
                            As[ty, tx] = Af[row * n + p + tx] if (row < n and p + tx < n) else 0.0
                            Bs[ty, tx] = Bf[(p + ty) * n + col] if (p + ty < n and col < n) else 0.0
                        else:
                            As[ty, tx] = Af[row * n + p + tx]; Bs[ty, tx] = Bf[(p + ty) * n + col]
                s += As @ Bs
            for ty in range(T):
                for tx in range(T):
                    row, col = by * T + ty, bx * T + tx
                    if row < n and col < n: C[row, col] = s[ty, tx]
    return C
rng = np.random.default_rng(0)
n = 10; A = rng.integers(-4, 5, (n, n)).astype(float); B = rng.integers(-4, 5, (n, n)).astype(float)
for kb in (False, True):
    C = tiled(A, B, 4, kb); R = A @ B
    sai = int((~np.isclose(C, R)).sum())
    print(f"N = 10, T = 4, {'co' if kb else 'KHONG'} kiem bien khi nap: {sai:3d} / 100 o sai, trong do {int(np.isnan(C).sum())} o NaN")
```

Kết quả (đã chạy):

```text
(3) grid 31 x 31 phu 992 x 992: 15,936 o C khong ai tinh
    grid 32 x 32: 1,048,576 luong cho 1,000,000 o, 48,576 luong thua = 4.6%
(1) block co luong thua (return som truoc __syncthreads): 63 / 1024
(2) pha cuoi p = 992: luong tx >= 8 doc A[row][1000..1023] = sang hang row + 1; A lon nhat 1,000,023 (vuot cuoi 24 float), B lon nhat 1,023,999 (vuot 24,000 float = 94 KiB)
(4) dem N len 1024 cho v3: FLOP them 7.37%
N = 10, T = 4, KHONG kiem bien khi nap: 100 / 100 o sai, trong do 100 o NaN
N = 10, T = 4, co kiem bien khi nap:   0 / 100 o sai, trong do 0 o NaN
```

Bản đã sửa (**chưa biên dịch bằng nvcc**; đã qua clang host và device với header giả):

```cpp
// b7_fix.cu - ban da sua: nvcc -O3 -arch=sm_120 b7_fix.cu -o b7_fix
#include "cuda_check.h"
#define T 32

__global__ void mm_tiled_bien(const float* A, const float* B, float* C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int row = blockIdx.y * T + ty, col = blockIdx.x * T + tx;
    float sum = 0.0f;                                           // (1) khong return som: moi luong toi du vach
    for (int p = 0; p < N; p += T) {
        As[ty][tx] = (row < N && p + tx < N) ? A[(size_t)row * N + p + tx] : 0.0f;    // (2) ngoai bien nap 0
        Bs[ty][tx] = (p + ty < N && col < N) ? B[(size_t)(p + ty) * N + col] : 0.0f;
        __syncthreads();
        for (int k = 0; k < T; k++) sum += As[ty][k] * Bs[k][tx];
        __syncthreads();
    }
    if (row < N && col < N) C[(size_t)row * N + col] = sum;     // (1) chi kiem bien o lenh ghi
}

int main() {
    const int N = 1000;
    const size_t bytes = (size_t)N * N * sizeof(float);
    float *dA, *dB, *dC;
    CUDA_CHECK(cudaMalloc((void**)&dA, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dB, bytes));
    CUDA_CHECK(cudaMalloc((void**)&dC, bytes));
    dim3 block(T, T), grid((N + T - 1) / T, (N + T - 1) / T);   // (3) lam tron len
    mm_tiled_bien<<<grid, block>>>(dA, dB, dC, N);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaDeviceSynchronize());
    CUDA_CHECK(cudaFree(dA)); CUDA_CHECK(cudaFree(dB)); CUDA_CHECK(cudaFree(dC));
    return 0;
}
```

**Khác CPU ở đâu:** trên CPU, vòng `for (j = jj; j < je; j++)` với `je = min(jj + BS, N)` (như `matmul_cpu_demo.c`) tự cắt ô rìa, và đọc vượt mảng thường bị AddressSanitizer bắt. Trên GPU, lưới luồng luôn là bội của T, nên luồng thừa là chuyện bình thường: chúng phải đi cùng cả block qua mọi `__syncthreads()`, nạp 0, và chỉ được bỏ qua ở lệnh ghi.

### Bài 8 (Vừa) — Đọc và giải thích bảng GFLOP/s

Bảng dưới là **số giả định do bài đặt ra** cho Lab 4 với N = 4096 (trung vị, ms), chọn nằm trong khoảng của "Kết quả kỳ vọng", không phải số đo. Dòng cuối là bản Lan tự sửa từ v4.

| Phiên bản | ms (trung vị) |
| --- | --- |
| v0 naive, coalescing sai | 520 |
| v1 naive, coalescing đúng | 95 |
| v2 tiled 32 × 32 | 61 |
| v3 register tile 8 × 8 | 15,2 |
| v4 8 × 8 + float4 | 13,3 |
| cuBLAS cublasSgemm | 9,8 |
| WMMA bf16 đơn giản | 12,0 |
| v4b của Lan | 6,4 |

(a) Đổi ra GFLOP/s, % đỉnh (WMMA chia cho 38,4) và % cuBLAS. (b) So tỉ lệ v0/v1, v1/v2, v2/v3 với các con số "lý thuyết" 6,6 (sector), 32 (byte VRAM), 8 (lệnh đọc shared). Vì sao chênh? (c) Dòng nào không thể đúng? (d) 11 lần đo v3 là 15,2; 15,1; 15,3; 15,2; 15,2; 41,0; 15,1; 15,3; 15,2; 15,4; 15,2 ms. Báo trung bình hay trung vị? (e) "WMMA đạt 81,7% cuBLAS" có là một so sánh đúng không?

**Gợi ý.** GFLOP/s = 2N³ / t (Bài giảng 2 mục 6); trần FP32 là 7,16 ms. Đọc lại câu 1–5 ở Bước 4 Lab 4.

**Lời giải.**

(a) v0 264 GFLOP/s (1,4% đỉnh); v1 1.447 (7,5%); v2 2.253 (11,7%); v3 9.042 (47,1%); v4 10.334 (53,8%); cuBLAS 14.024 (73,0%); WMMA 11.453 (29,8% của 38,4). Bản tốt nhất tự viết (v4) đạt 73,7% cuBLAS, gần con số 78,4% Boehm đo trên A6000. v3 đạt 47,1% đỉnh, qua ngưỡng "Tốc độ" 35% của Tiêu chí đạt.

(b) v1/v0 = 5,5, dưới 6,6: sector chứa A\[row\]\[k\] của v0 cũng chứa 7 bước k sau, nên L1 cứu một phần. v2/v1 = 1,56, rất xa 32: L1, L2 đã làm sẵn phần lớn việc dùng lại của v1, còn v2 đụng trần shared 2,4 TFLOP/s của Bài 2 (2,25 đo được là 94% của trần đó). v3/v2 = 4,0, bằng nửa số 8: số lệnh đọc shared giảm 8 lần, nhưng v3 đổi lại occupancy 33% và còn các lệnh nạp, ghi, đồng bộ; nút thắt đã chuyển chỗ khác. v4 nhanh hơn v3 14%. Quy tắc: tỉ lệ lý thuyết cho biết hướng và trần, không cho biết tốc độ.

(c) v4b: 6,4 ms < 7,16 ms, tức 21,5 TFLOP/s = 112% đỉnh FP32. Không thể có. Trước khi tìm cái sai trong cách đo, xem cột Đạt: kernel lỗi hay không chạy cũng rất nhanh.

(d) Trung bình 17,56 ms (7.825 GFLOP/s) bị một lần 41 ms kéo xuống 13%; trung vị 15,20 ms (9.042 GFLOP/s) không đổi. Báo trung vị, như `median_ms` của Lab 4.

(e) Không. WMMA chạy bf16 trên Tensor Core, cuBLAS Sgemm chạy FP32 trên CUDA core: khác kiểu số, khác đỉnh, khác sai số (10⁻³ so với 10⁻⁶). So WMMA với 38,4 (29,8%) hoặc với `cublasGemmEx` bf16 (Bài 10). Thêm một bẫy: nếu đếm N³ thay vì 2N³, cuBLAS chỉ còn 7.012 GFLOP/s: mọi cột giảm đúng một nửa, các tỉ lệ giữ nguyên, nên lỗi này chỉ lộ ra khi so với đỉnh.

```python
# b8_bang.py - doi bang ms (GIA DINH, khong phai so do) cua Lab 4, N = 4096, ra GFLOP/s, % dinh, % cuBLAS
import statistics as st
N = 4096; flop = 2 * N**3
FP32, BF16 = 19200.0, 38400.0                  # GFLOP/s; bf16 la uoc luong
ms = {"v0": 520.0, "v1": 95.0, "v2": 61.0, "v3": 15.2, "v4": 13.3, "cuBLAS": 9.8, "WMMA bf16": 12.0, "v4b (ban cua Lan)": 6.4}
g = {k: flop / (v * 1e-3) / 1e9 for k, v in ms.items()}
for k, v in ms.items():
    dinh = BF16 if "bf16" in k else FP32
    print(f"{k:18s}: {v:6.1f} ms -> {g[k]:8.1f} GFLOP/s = {g[k] / dinh:6.1%} dinh, {g[k] / g['cuBLAS']:6.1%} cuBLAS")
print(f"ti le v1/v0 = {ms['v0'] / ms['v1']:.1f} (so sector 6,6); v2/v1 = {ms['v1'] / ms['v2']:.2f} (byte 32); "
      f"v3/v2 = {ms['v2'] / ms['v3']:.1f} (lenh doc shared 8); v4/v3 = {ms['v3'] / ms['v4'] - 1:.0%}")
print(f"tran FP32: t >= {flop / (FP32 * 1e9) * 1e3:.2f} ms")
# 11 lan do cua v3 (gia dinh), co 1 lan bi chuong trinh khac chen
lan = [15.2, 15.1, 15.3, 15.2, 15.2, 41.0, 15.1, 15.3, 15.2, 15.4, 15.2]
tb, tv = st.mean(lan), st.median(lan)
print(f"v3 11 lan: trung binh {tb:.2f} ms -> {flop / (tb * 1e-3) / 1e9:.0f} GFLOP/s; trung vi {tv:.2f} ms -> {flop / (tv * 1e-3) / 1e9:.0f} GFLOP/s")
print(f"neu dem N^3 thay vi 2N^3, cuBLAS chi con {N**3 / 9.8e-3 / 1e9:.0f} GFLOP/s")
```

Kết quả (đã chạy):

```text
v0                :  520.0 ms ->    264.3 GFLOP/s =   1.4% dinh,   1.9% cuBLAS
v1                :   95.0 ms ->   1446.7 GFLOP/s =   7.5% dinh,  10.3% cuBLAS
v2                :   61.0 ms ->   2253.1 GFLOP/s =  11.7% dinh,  16.1% cuBLAS
v3                :   15.2 ms ->   9042.0 GFLOP/s =  47.1% dinh,  64.5% cuBLAS
v4                :   13.3 ms ->  10333.8 GFLOP/s =  53.8% dinh,  73.7% cuBLAS
cuBLAS            :    9.8 ms ->  14024.4 GFLOP/s =  73.0% dinh, 100.0% cuBLAS
WMMA bf16         :   12.0 ms ->  11453.2 GFLOP/s =  29.8% dinh,  81.7% cuBLAS
v4b (ban cua Lan) :    6.4 ms ->  21474.8 GFLOP/s = 111.8% dinh, 153.1% cuBLAS
ti le v1/v0 = 5.5 (so sector 6,6); v2/v1 = 1.56 (byte 32); v3/v2 = 4.0 (lenh doc shared 8); v4/v3 = 14%
tran FP32: t >= 7.16 ms
v3 11 lan: trung binh 17.56 ms -> 7825 GFLOP/s; trung vi 15.20 ms -> 9042 GFLOP/s
neu dem N^3 thay vi 2N^3, cuBLAS chi con 7012 GFLOP/s
```

**Khác CPU ở đâu:** bảng CPU của Lab 4 Bước 1 cũng có tỉ lệ "lý thuyết" không khớp (chia khối không thắng i-k-j trên sandbox), nhưng chỉ có một mốc là BLAS. Trên GPU có hai mốc cùng lúc, đỉnh của kiểu số và cuBLAS cùng kiểu số, và trần 7,16 ms cho phép loại một dòng sai mà không cần chạy lại.

### Bài 9 (Vừa) — Gọi cuBLAS cho ma trận không vuông và cho nn.Linear

Mọi ma trận lưu theo hàng như C và PyTorch. (a) Viết lời gọi `cublasSgemm` cho C (M × N) = A (M × K) · B (K × N), với M = 3, K = 5, N = 4. (b) Viết lời gọi cho `nn.Linear`: y (T × out) = x (T × in) · Wᵀ, với W lưu (out × in) như PyTorch, không chép hay chuyển vị W. (c) Ma trận vuông, gọi nhầm `dA` trước `dB`. Đọc lại bộ đệm C theo hàng, bạn được A·B, B·A hay (B·A)ᵀ? Kiểm cả ba bằng `b9_layout.py` (chạy được trên Mac).

**Gợi ý.** Một bộ đệm hàng-chính của X (r × c), đọc theo cột với ld = c, là Xᵀ (Bài giảng 2 mục 5). `CUBLAS_OP_T` bảo cuBLAS chuyển vị ma trận nó đọc được. ld luôn là số phần tử của một "cột" theo cách nhìn của cuBLAS, tức số phần tử một hàng của bạn.

**Lời giải.**

(a) cuBLAS thấy Aᵀ (K × M), Bᵀ (N × K), và ta cần nó ghi Cᵀ (N × M) = Bᵀ · Aᵀ. Vậy `cublasSgemm(h, CUBLAS_OP_N, CUBLAS_OP_N, N, M, K, &alpha, dB, N, dA, K, &beta, dC, N)`: m = N, n = M, k = K, B trước; ld đi kèm dB là N, ld đi kèm dA là K, ldc = N. Lab 4 Bước 3 viết cùng lời gọi bằng tên tham số của cuBLAS: lda = N (của dB, nằm ở vị trí thứ nhất), ldb = K (của dA).

(b) Ta cần cuBLAS ghi yᵀ (out × T) = W · xᵀ. Bộ đệm x là xᵀ (in × T) đúng như cần, ld = in. Bộ đệm W là Wᵀ (in × out) theo cột, ld = in; muốn W thì bật `CUBLAS_OP_T` cho nó. Lời gọi: `cublasSgemm(h, CUBLAS_OP_T, CUBLAS_OP_N, out, T, in, &alpha, dW, in, dx, in, &beta, dy, out)`. Phần "ᵀ" của x·Wᵀ là một cờ, không tốn lần chép nào (Liên hệ AI của Bài giảng 2 mục 5).

(c) cuBLAS tính Aᵀ · Bᵀ = (B·A)ᵀ và ghi nó theo cột; đọc lại theo hàng là chuyển vị thêm một lần, nên mảng C bạn nhận là **B·A**. Bài giảng 2 mục 5 và Lab 4 Bước 3 nói cùng ý: (B·A)ᵀ là ma trận cuBLAS ghi theo cột, B·A là mảng bạn đọc theo hàng. Cách nào cũng sai, và với ma trận vuông nó không báo lỗi: chỉ dòng kiểm bằng CPU mới bắt được.

```python
# b9_layout.py - goi cublasSgemm cho ma tran KHONG vuong va cho nn.Linear, mo phong bang bo dem phang doc theo cot
import numpy as np

def sgemm(transa, transb, m, n, k, A, lda, B, ldb, C, ldc):
    """Gia lap cublasSgemm: C(m x n) = op(A)(m x k) . op(B)(k x n), moi bo dem PHANG doc theo cot."""
    def op(X, ld, t, r, c):                     # tra ve ma tran r x c ma cuBLAS 'thay'
        if t == "N": return np.array([[X[i + j * ld] for j in range(c)] for i in range(r)])
        return np.array([[X[j + i * ld] for j in range(c)] for i in range(r)])   # 'T': doc X (c x r) roi chuyen vi
    R = op(A, lda, transa, m, k) @ op(B, ldb, transb, k, n)
    for j in range(n):
        for i in range(m): C[i + j * ldc] = R[i, j]

rng = np.random.default_rng(0)
# (a) C (M x N) = A (M x K) . B (K x N), tat ca luu theo hang
M, K, N = 3, 5, 4
A = rng.integers(-3, 4, (M, K)).astype(float); B = rng.integers(-3, 4, (K, N)).astype(float)
c = np.zeros(M * N)
sgemm("N", "N", N, M, K, B.ravel(), N, A.ravel(), K, c, N)                # m = N, n = M, k = K; B truoc
print("(a) Sgemm(N, N, m=N, n=M, k=K, B, ldb=N, A, lda=K, C, ldc=N) khop A@B:", np.array_equal(c.reshape(M, N), A @ B))
# (b) nn.Linear: y (Tk x out) = x (Tk x in) . W^T, W luu theo hang (out x in) nhu PyTorch
Tk, d_in, d_out = 2, 5, 3
x = rng.integers(-3, 4, (Tk, d_in)).astype(float); W = rng.integers(-3, 4, (d_out, d_in)).astype(float)
y = np.zeros(Tk * d_out)
sgemm("T", "N", d_out, Tk, d_in, W.ravel(), d_in, x.ravel(), d_in, y, d_out)
print("(b) Sgemm(T, N, m=out, n=Tk, k=in, W, lda=in, x, ldb=in, y, ldc=out) khop x@W.T:", np.array_equal(y.reshape(Tk, d_out), x @ W.T))
# (c) ma tran vuong, goi NHAM thu tu (dA truoc dB)
n = 3
A = rng.integers(-3, 4, (n, n)).astype(float); B = rng.integers(-3, 4, (n, n)).astype(float)
c = np.zeros(n * n)
sgemm("N", "N", n, n, n, A.ravel(), n, B.ravel(), n, c, n)
R = c.reshape(n, n)                             # doc lai theo hang
print("(c) goi nham, doc theo hang: bang A@B?", np.array_equal(R, A @ B), "| bang B@A?", np.array_equal(R, B @ A),
      "| bang (B@A)^T?", np.array_equal(R, (B @ A).T))
```

Kết quả (đã chạy):

```text
(a) Sgemm(N, N, m=N, n=M, k=K, B, ldb=N, A, lda=K, C, ldc=N) khop A@B: True
(b) Sgemm(T, N, m=out, n=Tk, k=in, W, lda=in, x, ldb=in, y, ldc=out) khop x@W.T: True
(c) goi nham, doc theo hang: bang A@B? False | bang B@A? True | bang (B@A)^T? False
```

**Khác CPU ở đâu:** `cblas_sgemm` trên CPU nhận `CblasRowMajor` làm tham số đầu, nên bạn viết đúng thứ tự A, B như toán học. API cổ điển của cuBLAS chỉ có theo cột, nên mọi lời gọi từ code hàng-chính đều phải đổi chỗ A, B hoặc dùng cờ chuyển vị, và sai thì vẫn chạy.

### Bài 10 (Khó) — MFU, so với cuBLAS, và vì sao ma trận nhỏ không đạt đỉnh

(a) Với các thời gian **giả định** cho N = 4096: v4 FP32 13,3 ms; `cublasSgemm` FP32 9,8 ms; `cublasSgemm` bật TF32 9,0 ms; `cublasGemmEx` bf16 5,0 ms; WMMA bf16 đơn giản 12,0 ms. Tính TFLOP/s và MFU của riêng phép nhân, so với đúng đỉnh của kiểu số. Nếu lỡ chia mọi dòng cho 19,2 thì dòng nào lộ ra sai? Viết MFU của v4 thành tích của hai tỉ lệ. (b) Kernel v3 dùng ô 128 × 128, giả sử 2 block mỗi SM (Bài 5). Với N = 256, 512, 1024, 2048, 4096, có bao nhiêu block, mấy lượt trên 30 SM, và bao nhiêu phần trăm số chỗ block có việc? Làm lại với ô 64 × 64 (cấu hình D của Bài 5, 5 block mỗi SM). (c) Từ (b), giải thích vì sao MFU của model nhỏ (AI tuần 11 giả định 10–30%) thấp, và cuBLAS làm gì với ma trận nhỏ.

**Gợi ý.** MFU = (2N³ / t) / đỉnh cùng kiểu số (Bài giảng 2 mục 6). Số chỗ block = 30 × số block mỗi SM; số lượt = số block / số chỗ, làm tròn lên; phần có việc = số block / (số lượt × số chỗ). Đây là ví dụ N = 256 của Bài giảng 1 mục 5, làm cho đủ.

**Lời giải.**

(a) v4 10,33 TFLOP/s = 53,8%; Sgemm FP32 14,02 = 73,0%; TF32 15,27 = 79,5% (so với 19,2, vì trên GeForce đỉnh TF32 ước lượng bằng FP32); GemmEx bf16 27,49 = 71,6% của 38,4; WMMA 11,45 = 29,8% của 38,4. Chia nhầm cho 19,2 thì bf16 thành **143,2%**: không thể có, dấu hiệu lấy nhầm đỉnh. WMMA thành 59,7%, trông "khá" mà thật ra chỉ bằng 42% của GemmEx cùng kiểu số (5,0 / 12,0). MFU của v4 = (v4 / cuBLAS) × (cuBLAS / đỉnh) = 0,737 × 0,730 = 53,8%. Cách viết này tách hai câu hỏi: kernel của bạn cách thư viện bao xa, và thư viện cách đỉnh phần cứng bao xa. Phần thứ hai thường không phải việc của bạn.

(b) Ô 128 × 128 với 60 chỗ: N = 256 có 4 block, 1 lượt, chỉ 6,7% chỗ có việc; N = 512: 16 block, 26,7%; N = 1024: 64 block, 2 lượt mà lượt sau chỉ 4 block, 53,3%; N = 2048: 256 block, 5 lượt, 85,3%; N = 4096: 1.024 block, 18 lượt, 94,8%. Ô 64 × 64 với 150 chỗ: 10,7%; 42,7%; 85,3%; 97,5%; 97,5%. Với N ≤ 2048, ô nhỏ hơn thắng về số SM có việc, dù thua về I\_VRAM (16 so với 32) và I\_shared (1 so với 2).

(c) Một kernel chạy trên 6,7% số chỗ thì MFU không thể vượt khoảng đó, dù mỗi block chạy hoàn hảo. Model 14 triệu tham số của tuần 10 có d = 384, nên nhiều matmul chỉ cỡ vài trăm: phần lớn GPU ngồi chơi. cuBLAS chọn cấu hình ô theo kích thước ma trận (Bài giảng 1 mục 5); với ma trận nhỏ nó có thể dùng ô nhỏ hơn hoặc chia chiều K cho nhiều block. Muốn biết nó chọn kernel nào, xem tên kernel trong `ncu` (Lab 4 Bước 5, `regex:gemm`).

```python
# b10_mfu.py - MFU so voi dinh va so voi cuBLAS; gioi han "luot" (wave) khi ma tran nho
FP32, BF16, SM = 19.2e12, 38.4e12, 30          # BF16 la uoc luong
# (a) thoi gian GIA DINH cho N = 4096 (khong phai so do)
N = 4096; flop = 2 * N**3
gia = [("v4 FP32", 13.3, FP32), ("cuBLAS Sgemm FP32", 9.8, FP32), ("cuBLAS Sgemm TF32", 9.0, FP32),
       ("cuBLAS GemmEx bf16", 5.0, BF16), ("WMMA bf16 don gian", 12.0, BF16)]
for ten, ms, dinh in gia:
    P = flop / (ms * 1e-3)
    print(f"(a) {ten:20s}: {ms:5.1f} ms -> {P / 1e12:5.2f} TFLOP/s, MFU {P / dinh:6.1%}  (neu chia nham cho 19,2: {P / FP32:6.1%})")
print(f"(a) v4 so voi cuBLAS FP32: {9.8 / 13.3:.1%}; v4 MFU = {9.8 / 13.3:.3f} x {flop / 9.8e-3 / FP32:.3f} = {flop / 13.3e-3 / FP32:.1%}")
# (b) luot: v3 (o 128 x 128, 2 block/SM o 128 thanh ghi) va mot cau hinh nho hon (64 x 64, 5 block/SM)
def luot(n, BM, bps):
    blk = (n // BM) ** 2; cho = SM * bps; w = -(-blk // cho)
    return blk, w, blk / (w * cho)
for n in (256, 512, 1024, 2048, 4096):
    b1, w1, e1 = luot(n, 128, 2); b2, w2, e2 = luot(n, 64, 5)
    print(f"(b) N = {n:4d}: o 128 -> {b1:4d} block, {w1:2d} luot, SM co viec {e1:6.1%} | o 64 -> {b2:4d} block, {w2:2d} luot, {e2:6.1%}")
```

Kết quả (đã chạy; "SM co viec" là phần trăm số chỗ block có việc, tính trên mọi lượt):

```text
(a) v4 FP32             :  13.3 ms -> 10.33 TFLOP/s, MFU  53.8%  (neu chia nham cho 19,2:  53.8%)
(a) cuBLAS Sgemm FP32   :   9.8 ms -> 14.02 TFLOP/s, MFU  73.0%  (neu chia nham cho 19,2:  73.0%)
(a) cuBLAS Sgemm TF32   :   9.0 ms -> 15.27 TFLOP/s, MFU  79.5%  (neu chia nham cho 19,2:  79.5%)
(a) cuBLAS GemmEx bf16  :   5.0 ms -> 27.49 TFLOP/s, MFU  71.6%  (neu chia nham cho 19,2: 143.2%)
(a) WMMA bf16 don gian  :  12.0 ms -> 11.45 TFLOP/s, MFU  29.8%  (neu chia nham cho 19,2:  59.7%)
(a) v4 so voi cuBLAS FP32: 73.7%; v4 MFU = 0.737 x 0.730 = 53.8%
(b) N =  256: o 128 ->    4 block,  1 luot, SM co viec   6.7% | o 64 ->   16 block,  1 luot,  10.7%
(b) N =  512: o 128 ->   16 block,  1 luot, SM co viec  26.7% | o 64 ->   64 block,  1 luot,  42.7%
(b) N = 1024: o 128 ->   64 block,  2 luot, SM co viec  53.3% | o 64 ->  256 block,  2 luot,  85.3%
(b) N = 2048: o 128 ->  256 block,  5 luot, SM co viec  85.3% | o 64 -> 1024 block,  7 luot,  97.5%
(b) N = 4096: o 128 -> 1024 block, 18 luot, SM co viec  94.8% | o 64 -> 4096 block, 28 luot,  97.5%
```

**Khác CPU ở đâu:** CPU 6 lõi chia ma trận 512 cho 6 luồng là đủ việc cho cả máy, nên BLAS trên CPU gần đỉnh ngay từ ma trận vài trăm. GPU cần hàng trăm block đang chạy cùng lúc; ma trận nhỏ để phần lớn 30 SM không có việc, và đó là giới hạn mà không tối ưu nào bên trong một block sửa được.

### Bài 11 (Khó) — Liên hệ AI: FLOP của Qwen2.5-1.5B và thời gian lý thuyết trên RTX 5060

Cấu hình như AI tuần 13: hidden d = 1536, intermediate 8960, 28 lớp, 12 head Q và 2 head KV (head\_dim 128, nên k\_proj, v\_proj ra 256 chiều), vocab 151.936, embedding dùng chung với LM head, tổng 1.543.714.304 tham số. AI tuần 13 lấy các số này từ [config.json của Qwen2.5-Coder-1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/blob/94fddf431e34febf6c1e297d26d30c95c4f43262/config.json) (cùng kiến trúc; trang config của bản gốc không mở được lúc soạn) và kiểm bằng dung lượng 3,09 GB bf16 của [file trọng số Qwen2.5-1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B/tree/main).

(a) Tính FLOP forward mỗi token của từng lớp Linear trong một lớp transformer (q, k, v, o, gate, up, down), của cả 28 lớp và của LM head. So với quy tắc 2N. (b) FLOP attention (Q·Kᵀ và P·V) cho một token mới khi ngữ cảnh dài 512, 4.096 và 32.768 token, so với phần Linear. (c) Prefill một prompt 512 token bằng bf16: cận dưới thời gian theo sức tính (38,4 TFLOP/s, ước lượng) và theo việc đọc trọng số một lần (448 GB/s). (d) Decode một token (ngữ cảnh 512): hai cận đó, và trần token/giây. (e) gate\_proj là matmul C (M × 8960) = X (M × 1536) · Wᵀ với M là số token trong một lần gọi. Tính I (bf16) với M = 1, 8, 64, 128, 512 và so với điểm gãy 85,7. Theo Bài 9, lời gọi cuBLAS cho nó có m, n, k bằng bao nhiêu?

**Gợi ý.** Một Linear a × b tốn 2ab FLOP mỗi token. Attention của một token mới với ngữ cảnh c: Q·Kᵀ và P·V mỗi cái 2·c·(12 × 128) FLOP mỗi lớp (GQA giảm bộ nhớ KV, không giảm FLOP này). Prefill causal: token thứ i nhìn i + 1 token. Mỗi bước decode phải đọc toàn bộ trọng số ít nhất một lần.

**Lời giải.**

(a) Mỗi lớp: q và o mỗi cái 4,72 triệu FLOP, k và v mỗi cái 0,79 triệu, gate, up, down mỗi cái 27,53 triệu; tổng 93,59 triệu, trong đó MLP chiếm 88,2%. 28 lớp: 2,620 GFLOP; LM head 2 × 1536 × 151.936 = 0,467 GFLOP. Tổng Linear 3,087 GFLOP mỗi token, trùng 2N = 3,087 GFLOP: LayerNorm và bias quá nhỏ để thấy, còn embedding được dùng đúng một lần làm matmul (LM head) vì nó dùng chung.

(b) Ngữ cảnh 512: 0,088 GFLOP = 2,9% phần Linear; 4.096: 0,705 GFLOP = 22,8%; 32.768: 5,64 GFLOP = 183%. Với ngữ cảnh ngắn, Linear là gần hết; ngữ cảnh dài thì attention vượt lên, và cả hai vẫn là matmul (32.768 chỉ là giả định để thấy xu hướng).

(c) Prefill 512 token: 1,603 TFLOP, cần ≥ 41,8 ms ở 38,4 TFLOP/s; đọc trọng số 3,09 GB một lần chỉ ≥ 6,9 ms. **Chặn bởi tính toán**: 512 token dùng chung mỗi trọng số. Đạt 70% MFU (cỡ `cublasGemmEx` bf16 giả định ở Bài 10) thì khoảng 60 ms.

(d) Decode một token: 3,18 GFLOP, chỉ ≥ 0,083 ms theo sức tính, nhưng ≥ 6,89 ms để đọc 3,09 GB trọng số: phần bộ nhớ lớn gấp **83 lần**. Trần là 448 / 3,09 ≈ **145 token/giây** (chưa tính đọc KV cache). Đây là trường hợp (c) của Bài 1: vector nhân ma trận, I ≈ 1, không tiling nào cứu được. Muốn nhanh hơn phải đọc ít byte hơn (lượng tử hoá 4 bit) hoặc phục vụ nhiều người cùng lúc (batch).

(e) I = 1,0 (M = 1); 8,0 (M = 8); 61,0 (M = 64); 116,6 (M = 128); 368,2 (M = 512). Điểm chuyển từ chặn bởi bộ nhớ sang chặn bởi tính toán nằm giữa M = 64 và M = 128 token. Nói cách khác: batch decode cỡ 100 chuỗi thì GPU mới dùng hết sức tính cho lớp này. Lời gọi cuBLAS giống Bài 9 (b): m = 8960 (out), n = M, k = 1536 (in), W có cờ `CUBLAS_OP_T`.

```python
# b11_qwen.py - FLOP cua cac lop Linear va attention trong Qwen2.5-1.5B, va thoi gian ly thuyet tren RTX 5060
# Cau hinh nhu AI tuan 13: hidden 1536, intermediate 8960, 28 lop, 12 head Q, 2 head KV (head_dim 128),
# vocab 151.936, embedding dung chung voi LM head; tong 1.543.714.304 tham so.
d, ff, L, H, G, V = 1536, 8960, 28, 12, 2, 151936
hd = d // H; kv = G * hd                       # 128, 256
N_all = 1_543_714_304
BF16, BW = 38.4e12, 448e9                      # dinh bf16 (uoc luong) va bang thong VRAM
lin = {"q_proj": (d, d), "k_proj": (d, kv), "v_proj": (d, kv), "o_proj": (d, d),
       "gate_proj": (d, ff), "up_proj": (d, ff), "down_proj": (ff, d)}
moi_lop = {k: 2 * a * b for k, (a, b) in lin.items()}          # FLOP moi token, forward
for k, f in moi_lop.items():
    print(f"  {k:9s} {lin[k][0]:5d} x {lin[k][1]:5d}: {f / 1e6:6.2f} M FLOP/token")
f_lop = sum(moi_lop.values()); f_head = 2 * d * V
f_lin = L * f_lop + f_head
print(f"(a) mot lop: {f_lop / 1e6:.2f} M (MLP {sum(moi_lop[k] for k in ('gate_proj','up_proj','down_proj')) / f_lop:.1%});"
      f" 28 lop: {L * f_lop / 1e9:.3f} G; LM head: {f_head / 1e9:.3f} G; tong Linear {f_lin / 1e9:.3f} G FLOP/token"
      f" (2N = {2 * N_all / 1e9:.3f} G)")
def att(ctx):                                   # QK^T va PV cho 1 token moi, ngu canh ctx: 2 * 2 * ctx * (H*hd) moi lop
    return L * 4 * ctx * H * hd
for ctx in (512, 4096, 32768):
    print(f"(b) attention 1 token, ngu canh {ctx:5d}: {att(ctx) / 1e9:6.3f} G FLOP = {att(ctx) / f_lin:6.1%} cua phan Linear")
# (c) prefill P token (causal: token thu i nhin i+1 token), (d) decode 1 token
P = 512
f_pre = P * f_lin + sum(att(i + 1) for i in range(P))
w_byte = 2 * N_all                              # trong so bf16
print(f"(c) prefill {P} token: {f_pre / 1e12:.3f} TFLOP -> t_tinh >= {f_pre / BF16 * 1e3:5.1f} ms; doc trong so {w_byte / 1e9:.2f} GB -> t_nho >= {w_byte / BW * 1e3:4.1f} ms")
f_dec = f_lin + att(P)
print(f"(d) decode 1 token (ngu canh {P}): {f_dec / 1e9:.2f} GFLOP -> t_tinh >= {f_dec / BF16 * 1e3:.3f} ms;"
      f" t_nho >= {w_byte / BW * 1e3:.2f} ms -> toi da {BW / w_byte:.0f} token/s; ti so {w_byte / BW / (f_dec / BF16):.0f} lan")
# (e) I cua gate_proj (bf16) theo so token M trong mot lan goi: C (M x ff) = X (M x d) . W^T
for M in (1, 8, 64, 128, 512):
    I = 2 * M * d * ff / (2 * (M * d + d * ff + M * ff))
    print(f"(e) gate_proj voi M = {M:3d} token: I = {I:6.1f} FLOP/byte ({'tren' if I > BF16 / BW else 'duoi'} diem gay {BF16 / BW:.1f})")
```

Kết quả (đã chạy):

```text
  q_proj     1536 x  1536:   4.72 M FLOP/token
  k_proj     1536 x   256:   0.79 M FLOP/token
  v_proj     1536 x   256:   0.79 M FLOP/token
  o_proj     1536 x  1536:   4.72 M FLOP/token
  gate_proj  1536 x  8960:  27.53 M FLOP/token
  up_proj    1536 x  8960:  27.53 M FLOP/token
  down_proj  8960 x  1536:  27.53 M FLOP/token
(a) mot lop: 93.59 M (MLP 88.2%); 28 lop: 2.620 G; LM head: 0.467 G; tong Linear 3.087 G FLOP/token (2N = 3.087 G)
(b) attention 1 token, ngu canh   512:  0.088 G FLOP =   2.9% cua phan Linear
(b) attention 1 token, ngu canh  4096:  0.705 G FLOP =  22.8% cua phan Linear
(b) attention 1 token, ngu canh 32768:  5.637 G FLOP = 182.6% cua phan Linear
(c) prefill 512 token: 1.603 TFLOP -> t_tinh >=  41.8 ms; doc trong so 3.09 GB -> t_nho >=  6.9 ms
(d) decode 1 token (ngu canh 512): 3.18 GFLOP -> t_tinh >= 0.083 ms; t_nho >= 6.89 ms -> toi da 145 token/s; ti so 83 lan
(e) gate_proj voi M =   1 token: I =    1.0 FLOP/byte (duoi diem gay 85.7)
(e) gate_proj voi M =   8 token: I =    8.0 FLOP/byte (duoi diem gay 85.7)
(e) gate_proj voi M =  64 token: I =   61.0 FLOP/byte (duoi diem gay 85.7)
(e) gate_proj voi M = 128 token: I =  116.6 FLOP/byte (tren diem gay 85.7)
(e) gate_proj voi M = 512 token: I =  368.2 FLOP/byte (tren diem gay 85.7)
```

**Khác CPU ở đâu:** trên Ryzen 5 4600G không có lệnh bf16 (Bài giảng 2 mục 4), nên prefill chậm hơn GPU nhiều lần, còn decode thì bị chặn bởi băng thông RAM, thấp hơn 448 GB/s của VRAM nhiều lần. Cùng một model, hai giai đoạn có hai nút thắt khác nhau, trên CPU cũng như trên GPU; chỉ có con số là khác.

### Bài 12 (Khó) — Trên Mac: tiling bằng numpy và đo matmul bằng MLX

Bài này không cần GPU NVIDIA. (a) Viết `tiled(A, B, T)` bằng numpy theo đúng khung của `mm_tiled`: ô C cỡ T × T, vòng p qua các ô của K, mỗi bước nhân hai ô nhỏ. Kiểm với ma trận 300 × 200 nhân 200 × 250 (không chia hết cho T). (b) Đo bằng trung vị GFLOP/s của `A @ B` và của `tiled` với T = 64, 256, 1024, N = 2048 float32. Vì sao T nhỏ lại chậm? (c) Đo `A @ B` bằng float64. Tỉ lệ float32 / float64 là bao nhiêu, và vì sao khoảng 2? (d) Chạy `b12_mlx.py` trên Mac M3 để đo matmul trên GPU của Mac. Dòng cuối (không `mx.eval`) in ra con số gì, và nó giống lỗi nào của CUDA?

**Gợi ý.** Mỗi lần gọi `@` trên mảng nhỏ có chi phí cố định của python và numpy; đếm số lần gọi = (N/T)³. Thanh ghi vector chứa một số byte cố định. MLX tính lười (lazy): `a @ b` chỉ dựng đồ thị, `mx.eval` mới chạy.

**Lời giải** (số dưới đây là **số sandbox**, numpy gọi OpenBLAS 0.3.34; máy ảo dùng khi viết bài, số trên máy bạn sẽ khác; trên Mac, numpy có thể gọi Accelerate hoặc OpenBLAS, xem `np.show_config()`).

(a) Sai số chuẩn hoá 1,8–3,6 × 10⁻⁷ với cả ba T: chỉ số đúng kể cả ô rìa, vì lát cắt numpy `A[i:i+T]` tự cắt ngắn ở biên, đúng vai trò của `(row < N && p + tx < N) ? ... : 0` trong kernel.

(b) Qua ba lần chạy: `A @ B` 100–111 GFLOP/s; T = 64: 25–27 GFLOP/s với 32.768 lần gọi; T = 256: 57–59 với 512 lần; T = 1024: 77–94 với 8 lần. T nhỏ chậm vì mỗi lần gọi `@` trên ô 64 × 64 chỉ có 0,5 triệu FLOP, không đủ bù chi phí gọi và cộng vào `s`. Đây là bài học của Bài 10 ở cấp CPU: việc quá nhỏ thì chi phí cố định ăn hết. Bản thân BLAS bên trong `A @ B` đã chia khối cho cache và thanh ghi, nên tiling thêm ở python không thể nhanh hơn nó.

(c) float64 45–53 GFLOP/s, tức chậm khoảng 2 lần. Một thanh ghi vector chứa số float32 gấp đôi số float64, nên mỗi lệnh FMA làm gấp đôi phép tính; byte cũng gấp đôi. Cùng lý do đó ở cấp cao hơn là Tensor Core bf16 trên GPU.

(d) Không có `mx.eval`, dòng cuối đo thời gian dựng đồ thị, cỡ nhỏ hơn một mili giây nhiều, chứ không phải thời gian nhân. Đó đúng là lỗi "thiếu `cudaEventSynchronize`" của CUDA và lỗi MFU 102,8% của AI tuần 11. Bài này không đưa ra đỉnh FLOP của GPU M3 và không dự đoán số MLX: hãy ghi ba dòng TFLOP/s của bạn cạnh dòng `A @ B` của numpy trên cùng máy, và cạnh đỉnh 19,2 TFLOP/s của RTX 5060.

```python
# b12_mac.py - chay duoc tren Mac M3 (va moi may co numpy): tiling bang numpy, do GFLOP/s bang trung vi
# Chay: python3 b12_mac.py
import time
import numpy as np

def trung_vi_ms(f, lap=7):
    f()                                          # khoi dong 1 lan
    ts = []
    for _ in range(lap):
        t0 = time.perf_counter(); f(); ts.append(time.perf_counter() - t0)
    return sorted(ts)[len(ts) // 2] * 1e3

def tiled(A, B, T):                              # dung khung cua mm_tiled: o C T x T, vong p qua cac o cua K
    M, K = A.shape; N = B.shape[1]
    C = np.zeros((M, N), dtype=A.dtype)
    for i in range(0, M, T):
        for j in range(0, N, T):
            s = np.zeros((min(T, M - i), min(T, N - j)), dtype=A.dtype)
            for p in range(0, K, T):
                s += A[i:i + T, p:p + T] @ B[p:p + T, j:j + T]      # "nap o vao shared" roi nhan
            C[i:i + T, j:j + T] = s
    return C

rng = np.random.default_rng(0)
# (a) dung voi N khong chia het cho T
A = rng.standard_normal((300, 200)).astype(np.float32); B = rng.standard_normal((200, 250)).astype(np.float32)
R = A.astype(np.float64) @ B.astype(np.float64)
for T in (32, 64, 128):
    print(f"(a) tiled T = {T:3d}, 300x200 . 200x250: max|C - R| / max|R| = {np.abs(tiled(A, B, T) - R).max() / np.abs(R).max():.1e}")
# (b) N = 2048: A @ B cua numpy (BLAS) so voi tiled cac T
N = 2048; flop = 2 * N**3
A = rng.standard_normal((N, N)).astype(np.float32); B = rng.standard_normal((N, N)).astype(np.float32)
t = trung_vi_ms(lambda: A @ B)
print(f"(b) A @ B float32 N = {N}: {t:7.1f} ms -> {flop / t / 1e6:6.1f} GFLOP/s")
for T in (64, 256, 1024):
    t = trung_vi_ms(lambda: tiled(A, B, T), lap=3)
    so_goi = (N // T) ** 3
    print(f"(b) tiled T = {T:4d}        : {t:7.1f} ms -> {flop / t / 1e6:6.1f} GFLOP/s, {so_goi:6d} lan goi A@B nho")
# (c) float64 so voi float32
A64, B64 = A.astype(np.float64), B.astype(np.float64)
t = trung_vi_ms(lambda: A64 @ B64)
print(f"(c) A @ B float64 N = {N}: {t:7.1f} ms -> {flop / t / 1e6:6.1f} GFLOP/s")
```

Kết quả (đã chạy, một trong ba lần, khoảng 9 giây; số sandbox):

```text
(a) tiled T =  32, 300x200 . 200x250: max|C - R| / max|R| = 1.8e-07
(a) tiled T =  64, 300x200 . 200x250: max|C - R| / max|R| = 2.0e-07
(a) tiled T = 128, 300x200 . 200x250: max|C - R| / max|R| = 3.6e-07
(b) A @ B float32 N = 2048:   170.9 ms ->  100.5 GFLOP/s
(b) tiled T =   64        :   645.5 ms ->   26.6 GFLOP/s,  32768 lan goi A@B nho
(b) tiled T =  256        :   299.3 ms ->   57.4 GFLOP/s,    512 lan goi A@B nho
(b) tiled T = 1024        :   183.7 ms ->   93.5 GFLOP/s,      8 lan goi A@B nho
(c) A @ B float64 N = 2048:   325.7 ms ->   52.7 GFLOP/s
```

Phần MLX (**chưa chạy**: sandbox không có Mac; chỉ qua `python3 -m py_compile`; cài bằng `pip install mlx`):

```python
# b12_mlx.py - do matmul tren GPU cua Mac M3 bang MLX (pip install mlx). CHUA CHAY: sandbox khong co Mac.
import time
import mlx.core as mx

def trung_vi_ms(f, lap=11):
    for _ in range(3): mx.eval(f())              # khoi dong; MLX tinh LUOI (lazy): phai eval moi chay that
    ts = []
    for _ in range(lap):
        t0 = time.perf_counter(); mx.eval(f()); ts.append(time.perf_counter() - t0)
    return sorted(ts)[len(ts) // 2] * 1e3

N = 4096; flop = 2 * N**3
for dt in (mx.float32, mx.float16, mx.bfloat16):
    a = mx.random.normal((N, N)).astype(dt); b = mx.random.normal((N, N)).astype(dt)
    mx.eval(a, b)
    t = trung_vi_ms(lambda: a @ b)
    print(f"{str(dt):14s} N = {N}: {t:7.2f} ms -> {flop / t / 1e9:6.2f} TFLOP/s")
t0 = time.perf_counter(); c = a @ b; t1 = time.perf_counter()  # khong eval: chi do thoi gian dung do thi
print(f"khong mx.eval: {(t1 - t0) * 1e3:.3f} ms (sai, giong do GPU khong dong bo)"); mx.eval(c)
```

**Khác CPU ở đâu:** numpy trên CPU trả về khi đã tính xong, nên `perf_counter()` hai đầu là đủ. GPU của Mac qua MLX, cũng như GPU NVIDIA qua CUDA, nhận việc rồi trả về ngay: phải có một lệnh đồng bộ (`mx.eval`, `cudaEventSynchronize`) trước khi đọc đồng hồ.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Một dòng FP32 4096³ nhanh hơn 7,16 ms (vượt 19,2 TFLOP/s) | Đo sai (thiếu `cudaEventSynchronize`), kernel không chạy, hoặc cuBLAS đã dùng TF32 | Tính trần 2N³ / 19,2 TFLOP/s trước khi đo; xem cột Đạt; chạy `NVIDIA_TF32_OVERRIDE=0` (Bài 1, Bài 8) |
| Mọi GFLOP/s đều bằng đúng một nửa bảng của bạn cùng lớp | Đếm N³ thay vì 2N³ | Mỗi ô C có K phép nhân và K phép cộng: FLOP = 2MNK (Bài 1) |
| MFU bf16 vượt 100%, hoặc WMMA trông "gần cuBLAS" | Chia bf16 cho đỉnh FP32, hoặc so WMMA bf16 với Sgemm FP32 | So với đỉnh cùng kiểu số (38,4, ước lượng) và với `cublasGemmEx` cùng kiểu số (Bài 8, Bài 10) |
| Bản naive chậm gấp vài lần dù cả hai bản đều ĐẠT | `threadIdx.x` chạy theo hàng: 33 sector mỗi bước k thay vì 5 | Cho x chạy theo cột, cả threadIdx lẫn blockIdx; blockDim.x từ 8 trở lên (Bài 3) |
| v2 hay `mm_tiled` sai lớn ở mọi ô, mỗi lần chạy như nhau | Sai chỉ số khi nạp ô shared, ví dụ `B[(p + tx) * N + col]` | Nạp theo hình `X[hàng gốc + ty][cột gốc + tx]`; chạy công thức bằng python trước (Bài 6, `matmul_sim.py`) |
| Kết quả tiled sai thỉnh thoảng, đổi khi đổi N, T hay máy | Thiếu `__syncthreads()` thứ hai: warp nhanh ghi đè ô khi warp chậm còn đọc | Đủ hai `__syncthreads()` mỗi pha, cả hai ngoài mọi `if`; kiểm bằng `compute-sanitizer --tool racecheck` (Bài 6) |
| N không chia hết cho T: dải hàng và cột cuối của C giữ số cũ | Grid tính bằng `N / T` chia nguyên | `(N + T - 1) / T` (Bài 7) |
| N không chia hết cho T: treo, sai ở ô rìa, hoặc `an illegal memory access` | `return` sớm trước `__syncthreads()`, hoặc nạp A, B không kiểm biên | Không `return` sớm; nạp 0 khi `p + tx` hay `p + ty` ngoài biên; chỉ kiểm biên ở lệnh ghi C (Bài 7) |
| `ncu` báo bank conflict lớn ở kernel shared | Đọc cột của ô (chép chuyển vị không cần thiết), giao mỗi luồng cột liền nhau `tx*8 + n`, hoặc ghi chuyển vị không đệm | Giữ `Bs[k][tx]`; giao cột xen kẽ `tx + 16n`; đệm `AsT` thành 132 (Bài 4) |
| v4 báo `misaligned address` sau khi đổi cột đệm | Đệm 1 cột như bài chuyển vị: hàng 129 float = 516 byte, không chia hết cho 16 | `PAD` là bội của 4 float; kiểm bằng `align.py` của Bài giảng 2 (Bài 4) |
| nvcc báo dùng quá nhiều shared, hoặc launch lỗi sau khi tăng T hay BK | T² > 1.024 luồng, hoặc `__shared__` tĩnh vượt 48 KB | T ≤ 32 với mỗi luồng một ô; muốn ô lớn hơn thì dùng register tiling; trên 48 KB phải dùng shared động và `cudaFuncSetAttribute` (Bài 5) |
| Dòng kiểm cuBLAS SAI với ma trận vuông, hoặc sai/lỗi với ma trận không vuông | Để `dA` trước `dB` (đọc lại theo hàng ra B·A), hoặc sai m, n, ld | C (M × N): `m = N, n = M, k = K`, B trước, `ld của B = N, ld của A = K, ldc = N`; nn.Linear dùng `CUBLAS_OP_T` cho W (Bài 9) |
| Kernel tốt với N = 4096 nhưng MFU rất thấp với N = 256 hay 512 | Quá ít block cho 30 SM: ô 128 × 128 với N = 256 chỉ có 4 block | Tính số block và số lượt trước; dùng ô nhỏ hơn cho ma trận nhỏ, hoặc để cuBLAS chọn (Bài 10) |
| Decode LLM chậm dù GPU còn rất nhiều sức tính | Mỗi token đọc toàn bộ trọng số: I ≈ 1, chặn bởi băng thông | Trần là 448 GB/s chia số byte trọng số (Qwen2.5-1.5B bf16: khoảng 145 token/s); giảm byte bằng lượng tử hoá hoặc tăng batch (Bài 11) |
| Đo trên Mac bằng MLX ra thời gian gần 0 | MLX tính lười, chưa gọi `mx.eval` nên chưa tính gì | `mx.eval(...)` trong vòng đo, khởi động vài lần, lấy trung vị (Bài 12) |

## Câu hỏi tự kiểm tra

Mười hai câu: Câu 1–4 bám Bài giảng 1, Câu 5–9 bám Bài giảng 2, Câu 10–11 nối sang AI, Câu 12 bám Lab 4. Trả lời bằng lời trước (được dùng máy tính bỏ túi cho các câu có số), rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu không lặp bài tính của mục Bài tập; dòng "Nối với" chỉ mục cần đọc lại nếu trả lời sai. Mọi con số trong đáp án đã được kiểm lại bằng python; số của RTX 5060 vẫn là số lý thuyết hoặc ước lượng như trong bài giảng.

### Câu 1. Vì sao matmul có thể bị chặn bởi sức tính, còn cộng hai vector (vadd) thì không bao giờ? Từ cỡ N nào thì matmul vuông float32, nếu mỗi số chỉ đọc một lần, vượt điểm gãy FP32 của RTX 5060?

Nối với: Bài giảng 1 mục 1 và mục 6.

**Đáp án mẫu.** Ở vadd, mỗi số đọc vào chỉ dùng cho một phép cộng: I = 1 FLOP / 12 byte ≈ 0,083 với mọi n, nên mãi nằm trên đoạn xiên. Ở matmul, mỗi số của A được dùng N lần và mỗi số của B được dùng M lần. Khi mỗi số chỉ đọc một lần, I = 2N³ / (3 · 4N²) = N/6 FLOP/byte, tăng theo N. Điểm gãy FP32 là 19,2 TFLOP/s / 448 GB/s ≈ 42,86. N = 257 cho I ≈ 42,83, còn thiếu; N = 258 cho đúng 43. Vậy từ khoảng N = 258 trở lên. Với bf16 (cả A, B, C đều 2 byte), I = N/3 và điểm gãy là 85,71, nên ngưỡng cũng rơi vào N = 258. Ở N = 4096, I lý tưởng là 683, vượt xa điểm gãy. Điều kiện "nếu mỗi số chỉ đọc một lần" là cả bài toán: bản naive đọc mỗi số 4096 lần nên I chỉ còn 0,25.

### Câu 2. Kernel v1 đọc B theo cột, giống bản i-j-k mà CPU chạy chậm. Vì sao trên GPU nó lại là bản nhanh? Ở một bước k của một warp, mỗi bản dùng được bao nhiêu phần trăm số byte kéo về?

Nối với: Bài giảng 1 mục 2 và mục 3; Lab 4 Bước 2 phần (2).

**Đáp án mẫu.** Trên CPU, "đọc liền nhau" là chuyện của một luồng theo thời gian: vòng sau dùng tiếp cache line 64 byte mà vòng trước kéo về. Trên GPU, đó là chuyện của 32 luồng trong cùng một lệnh. Ở v1, mỗi luồng tự đọc B theo cột (k tăng thì nhảy N float), nhưng trong cùng một lệnh, 32 luồng đọc 32 cột liền nhau của hàng k: 4 sector, dùng hết. Cả hai bản đều chỉ cần 132 byte có ích mỗi bước k (32 số B và 1 số A). v1 kéo 5 sector = 160 byte, dùng 82,5%. v0 kéo 33 sector = 1.056 byte, dùng 12,5%; riêng phần đọc A thì 32 sector cho 32 số 4 byte, cũng 12,5%. Bài học khác CPU: code GPU tốt có thể trông như code CPU tệ. Phải hỏi "32 luồng cạnh nhau đọc gì trong cùng lệnh", không hỏi "một luồng đọc gì theo thời gian".

### Câu 3. Trên sandbox, blocking cho cache không làm `matmul_cpu` nhanh hơn i-k-j ở `-O2`. Vậy vì sao trên GPU tiling bằng shared lại là bước bắt buộc, và nó khác blocking của CPU ở đâu?

Nối với: Bài giảng 1 mục 4 (đoạn Khác CPU ở đâu và kết quả `matmul_cpu_demo.c`); Lab 4 Bước 1.

**Đáp án mẫu.** Giảm byte chỉ có ích khi byte là nút thắt. Ở `-O2`, gcc không vector hoá vòng trong, nên CPU chặn bởi phép tính; ở N = 1024 của Lab 4 Bước 1, các ma trận (mỗi ma trận float 4 MiB) còn nằm gọn trong cache L3 của máy ảo dùng khi viết bài; số trên máy bạn sẽ khác. Trên GPU, A và B 4096 cộng lại 128 MiB, gấp 4 lần L2 32 MB, nên không có tầng nào tự giữ hết. Khác biệt thứ hai là ai làm việc: trên CPU, cache phần cứng tự giữ khối vừa dùng, không ai phải chép, và chỉ một luồng đọc ghi nên không cần đồng bộ. Trên GPU, shared là bộ nhớ kernel tự chép vào, cả block dùng chung. Vì vậy cần hai `__syncthreads()` mỗi pha, và kernel phải tự quyết khi nào được ghi đè ô cũ.

### Câu 4. Ô C mà một luồng v3 giữ trong thanh ghi và ô C mà micro-kernel 4 × 16 của CPU giữ trong thanh ghi ymm có cùng cỡ không? Vì sao thêm thanh ghi trên GPU lại có giá, còn trên CPU thì không?

Nối với: Bài giảng 2 mục 2 (đoạn Khác CPU ở đâu, `mk_cpu.c`).

**Đáp án mẫu.** Cùng cỡ: cả hai giữ 64 float = 256 byte của C. CPU dùng 8 trong 16 thanh ghi ymm (mỗi ymm 8 float); luồng GPU dùng 64 thanh ghi 32 bit cho `acc`. Trên CPU, 16 thanh ghi ymm (512 byte) là cố định cho mỗi lõi: không dùng thì cũng không ai lấy, nên micro-kernel cứ dùng tối đa. Trên GPU, mọi luồng của SM lấy chung một kho 65.536 thanh ghi (256 KB). Nếu một luồng v3 dùng 128 thanh ghi (bài giảng dự đoán 90–130), block 256 luồng chiếm 32.768, nên SM chỉ chứa 2 block = 16 warp = 33% occupancy. Mỗi thanh ghi thêm cho ô C là bớt warp, và người viết kernel phải chọn điểm cân bằng; người viết micro-kernel CPU không có câu hỏi đó. Điểm chung: cả hai cùng đổi "đọc hai số cho một FMA" thành tích ngoài, để mỗi số đã đọc vào thanh ghi được dùng nhiều lần (1,6 FLOP/byte với L1 trên CPU, 2 FLOP/byte với shared trên GPU).

### Câu 5. v3 chỉ có occupancy 33%, thấp hơn v2 (67%), mà vẫn nhanh hơn nhiều. Dùng luật Little để giải thích.

Nối với: Bài giảng 2 mục 2 (ý "Vì sao 33% vẫn đủ cho phần tính").

**Đáp án mẫu.** Luật Little: số việc cần đang bay = độ trễ × tốc độ phát. Mỗi bộ lập lịch (4 bộ mỗi SM) phát 1 lệnh FMA mỗi chu kỳ; với độ trễ FMA giả định 4 chu kỳ, nó cần 4 lệnh FMA độc lập đang bay. Occupancy 33% là 16 warp mỗi SM, tức 4 warp mỗi bộ lập lịch. Mỗi warp có 64 FMA độc lập ở mỗi bước k (64 ô `acc` khác nhau), nên mỗi bộ lập lịch có tới 4 × 64 = 256 lệnh độc lập để chọn, thừa xa mức 4. Song song bên trong một luồng (ILP) thay cho song song giữa các warp. Ở v2, mỗi luồng chỉ có một chuỗi `sum += ...` phụ thuộc nhau, nên mới cần nhiều warp. Occupancy chỉ là một cách che độ trễ, không phải mục tiêu.

### Câu 6. Vì sao GPU không có bản "loadu" như AVX cho lệnh 128 bit? Với tensor bf16 lưu theo hàng, mỗi hàng dài d phần tử, d phải chia hết cho bao nhiêu để mọi hàng nạp được bằng lệnh 16 byte, và bằng `wmma::load_matrix_sync`?

Nối với: Bài giảng 2 mục 3 và mục 4 (yêu cầu 256 bit của `load_matrix_sync`).

**Đáp án mẫu.** AVX có `_mm256_loadu_ps` nhận mọi địa chỉ, chỉ có thể chậm hơn. Trên GPU, ép con trỏ sang `float4*` là hứa với compiler rằng địa chỉ chia hết cho 16 byte; hứa sai thì kernel dừng với `misaligned address`. Lại thêm một lệnh `float4` của warp là 32 lần nạp 16 byte, còn phải coalesced với nhau. Với bf16, hàng dài 2d byte. Lệnh 16 byte cần 2d chia hết cho 16, tức d chia hết cho 8; `load_matrix_sync` cần 32 byte, tức d chia hết cho 16. Các chiều thật đều qua: d = 384 (768 byte), 1.536 (3.072 byte), 8.960 (17.920 byte), vocab 151.936 (303.872 byte) đều chia hết cho 32. d = 1.000 qua mức 16 byte nhưng không qua mức 32 (2.000 chia 32 dư 16); d = 1.001 không qua mức nào. Một lát cắt như `x[:, 1:]` lệch 2 byte (bf16) hoặc 4 byte (float) ngay từ gốc, dù tensor gốc đã căn.

### Câu 7. Kernel WMMA đơn giản dùng Tensor Core mà vẫn có thể chậm hơn v3 chạy trên CUDA core. Vì sao? Ô block bf16 cỡ nào mới chạm điểm gãy 85,7 FLOP/byte?

Nối với: Bài giảng 2 mục 4 (ví dụ tính tay và công thức I\_VRAM).

**Đáp án mẫu.** Tensor Core chỉ nâng mái ngang của roofline (từ 19,2 lên khoảng 38,4 TFLOP/s, ước lượng), nên điểm gãy bf16 dời sang phải, 85,7 FLOP/byte. Kernel WMMA đơn giản cho mỗi warp đọc thẳng hai ô 16 × 16 bf16 (1.024 byte) cho 8.192 FLOP: I = 8. Đó là I của tiled T = 32, đứng ở đoạn xiên, xa mái mới. Với ô block BM × BN trong shared và bf16, I\_VRAM = BM · BN / (BM + BN). Ô 128 × 128 cho 64; ô 256 × 128 cho 85,3, vẫn chưa tới 85,7; ô 256 × 256 cho 128. Phần còn thiếu nhờ các block dùng chung hàng và cột qua L2. Vậy Tensor Core không thay được tiling; nó còn đòi tiling lớn hơn. Trên CPU không có chuyện này: không có mạch nhân ô ma trận (Ryzen 5 4600G không có AMX), nên chỉ có một mái ngang.

### Câu 8. Vì sao sai số trung vị của bf16 (1,6 × 10⁻³) gấp đúng 8 lần của tf32 (2,0 × 10⁻⁴) trong `prec.py`? Và vì sao Tensor Core cộng dồn bằng float32 chứ không bằng bf16?

Nối với: Bài giảng 2 mục 4 (bảng ba kiểu số, `prec.py`); Lab 4 Bước 2 phần (4).

**Đáp án mẫu.** Sai số làm tròn mỗi số tỉ lệ với 2 mũ trừ số bit định trị (kể cả bit ẩn): bf16 có 8 bit, u = 2⁻⁸ ≈ 3,9 × 10⁻³; tf32 có 11 bit, u = 2⁻¹¹ ≈ 4,9 × 10⁻⁴; float32 có 24 bit, u ≈ 6,0 × 10⁻⁸. bf16 kém tf32 đúng 3 bit định trị, nên sai số gấp 2³ = 8 lần, khớp số đo. Cộng dồn phải bằng float32 vì bf16 có khoảng cách giữa hai số liền kề lớn rất nhanh: ở 256 khoảng cách là 2, nên 256 + 1 làm tròn về 256. Cộng 4.096 lần số 1 bằng bf16 (mô phỏng làm tròn về số chẵn gần nhất) dừng ở 256, còn float32 ra đúng 4.096. Liên hệ AI: autocast bf16 và `cublasGemmEx` với `CUBLAS_COMPUTE_32F` đều làm tròn đầu vào về bf16 nhưng cộng bằng fp32. Vì vậy sai số cỡ 10⁻³ chứ không lớn hơn.

### Câu 9. Một bạn đo `cublasSgemm` 4096³ bằng `perf_counter()` của CPU, không đồng bộ, được 0,02 ms. Con số đó tương ứng bao nhiêu TFLOP/s, và nó thật ra đo cái gì?

Nối với: Bài giảng 2 mục 5 (đoạn Khác CPU ở đâu) và mục 6.

**Đáp án mẫu.** 137,4 GFLOP / 0,02 ms ≈ 6.872 TFLOP/s, gấp khoảng 358 lần đỉnh FP32. Không cần biết gì thêm cũng biết là sai, vì mọi dòng FP32 phải từ 7,16 ms trở lên. `cublasSgemm` chỉ đẩy kernel vào hàng đợi (stream) rồi trả về ngay. 0,02 ms là thời gian đẩy lệnh, không phải thời gian nhân. Trên CPU, BLAS trả về khi đã tính xong, nên đồng hồ CPU hai đầu là đủ. Trên GPU phải ghi `cudaEvent` vào cùng stream, gọi `cudaEventSynchronize` rồi mới đọc. Hệ quả khác cũng từ tính bất đồng bộ này: lỗi bên trong kernel cuBLAS chỉ hiện ra ở lần đồng bộ sau, không ở dòng gọi.

### Câu 10. Trên RTX 5060, ba cách gọi sau khác nhau thế nào về kernel cuBLAS và cận dưới thời gian cho 4096³: `a @ b` float32 mặc định; như trên sau `torch.set_float32_matmul_precision("high")`; `a @ b` trong `torch.autocast("cuda", dtype=torch.bfloat16)`?

Nối với: Bài giảng 2 mục 5 và mục 7.

**Đáp án mẫu.** Mặc định là "highest": phép nhân fp32 thuần như `cublasSgemm`, cận dưới 7,16 ms ở 19,2 TFLOP/s. "high" cho phép TF32 trên Tensor Core; trên GeForce, đỉnh TF32 dense ước lượng bằng FP32, nên cận dưới vẫn khoảng 7,16 ms. Nếu đo thấy nhanh hơn, lý do là Tensor Core dễ chạy gần đỉnh hơn, không phải đỉnh cao hơn; đổi lại sai số tăng lên cỡ 10⁻⁴. Autocast ép a, b sang bf16 rồi gọi loại hàm `cublasGemmEx` với `CUDA_R_16BF`, cộng dồn fp32: cận dưới khoảng 3,58 ms ở 38,4 TFLOP/s (ước lượng). Với a, b là tensor thường, lần ép kiểu đọc và ghi khoảng 201 MB, tức ít nhất 0,45 ms nữa. Trên CPU, `set_float32_matmul_precision` không có tác dụng (chỉ ảnh hưởng thiết bị CUDA), và Ryzen 5 4600G không có lệnh bf16 nên autocast CPU chỉ lợi nửa số byte.

### Câu 11. Q·Kᵀ và P·V đều là matmul. Vậy vì sao FlashAttention tự viết kernel với phép MMA cấp warp, thay vì gọi cuBLAS hai lần? Tính cho một head, T = 4.096 token, head\_dim 128.

Nối với: Bài giảng 1 mục 4 (Liên hệ AI) và mục 7; Bài giảng 2 mục 4 (Liên hệ AI).

**Đáp án mẫu.** Gọi cuBLAS hai lần thì ma trận điểm S (T × T) phải ghi ra VRAM rồi đọc lại cho softmax và P·V. Nếu S là float32: 4.096² × 4 byte ≈ 67,1 MB mỗi head mỗi lớp, ghi rồi đọc là 134 MB, ít nhất 0,30 ms ở 448 GB/s. Phép Q·Kᵀ chỉ có 2 × 4.096² × 128 ≈ 4,29 GFLOP, cần 0,11 ms ở 38,4 TFLOP/s. Tính riêng phần S, I = 4,29 GFLOP / 134 MB = 32 FLOP/byte, dưới điểm gãy 85,7: phần đọc ghi S tốn thời gian hơn phép nhân. FlashAttention dùng đúng khung tiling của `mm_tiled`: chép ô Q, K, V vào shared, nhân bằng MMA cấp warp, làm softmax online ngay trong chip, không bao giờ ghi S ra VRAM. Một lời gọi cuBLAS không chèn được softmax vào giữa hai phép nhân, nên phải tự viết.

### Câu 12. Bốn bản CPU của Lab 4 ra sai số giống nhau đến từng chữ số, còn các bản GPU lệch so với cuBLAS cỡ 10⁻⁷ đến 10⁻⁶. Vì sao? Vì sao ngưỡng Đạt 10⁻⁴ vừa đủ rộng mà vẫn bắt được lỗi chỉ số?

Nối với: Lab 4 Bước 1 (ba điều đọc ra) và Bước 2 (dung sai); Bài giảng 2 mục 4.

**Đáp án mẫu.** Bốn bản CPU (kể cả bản OpenMP) đều cộng mỗi ô C\[i\]\[j\] theo đúng thứ tự k = 0, 1, …, N−1; đổi vòng ngoài hay chia khối không đổi thứ tự cộng của từng ô, nên làm tròn giống hệt. Các bản GPU v0–v4 cũng cộng theo k tăng dần, nhưng dùng FMA (nhân rồi cộng chỉ làm tròn một lần). cuBLAS cộng theo thứ tự riêng của kernel nó chọn. Cộng float không có tính kết hợp, nên đổi thứ tự là đổi chữ số cuối. Sai số chuẩn hoá của float32 cộng nối tiếp 4.096 số là cỡ 7 × 10⁻⁷. Ngưỡng 10⁻⁴ rộng hơn khoảng 143 lần, nên không báo nhầm vì làm tròn. Một lỗi chỉ số (đọc nhầm hàng, quên một ô) cho sai số cỡ 10⁻² đến 1, nên vẫn bị bắt. WMMA bf16 có sai số khoảng 2,6 × 10⁻³ nên dùng ngưỡng riêng 2 × 10⁻², rộng gấp khoảng 7,7 lần. Trên CPU một luồng, chạy lại luôn ra cùng một số. Trên GPU, thư viện chọn kernel theo kích thước và đời GPU, nên phải so bằng sai số tương đối với tham chiếu double, không bằng `==`.

## Nguồn đọc thêm

Các link dưới đây đã được mở ngày 06/11/2026: link web bằng trình tải trang, ba link GitHub bằng `git clone` (bản mới nhất của nhánh mặc định, kiểm đúng file và đúng dòng được nhắc). Mỗi dòng ghi nên đọc phần nào và dùng cho câu nào.

- [Simon Boehm, How to Optimize a CUDA Matmul Kernel for cuBLAS-like Performance: a Worklog (bản lưu trên gwern.net)](https://gwern.net/doc/www/siboehm.com/d4b3e9d6de0655f490fe6369f4d004936248a833.html): đọc cả bài, theo thứ tự kernel 1 đến 6. Bảng kết quả đi từ naive 309,0 GFLOP/s (1,3% cuBLAS) đến nạp vector hoá 18.237,3 (78,4%), đo chủ yếu trên RTX A6000. Đây là bản "đo thật" của chính bậc thang tuần này (Câu 2, 4, 5).
- [NVIDIA, CUDA C++ Programming Guide 12.5, bản in một phần của TU Delft (PDF)](https://cese.ewi.tudelft.nl/computer-engineering/docs/CUDA_Cpp_Programming_Guide-Subset2-printout.pdf): đọc mục 6.2.4 Shared Memory, hai phiên bản `MatMulKernel` (không và có shared). Câu "A is therefore read B.width times" và chú thích hai `__syncthreads()` nằm ở đây (Câu 1, 3).
- [NVIDIA, cuBLAS Library documentation](https://docs.nvidia.com/cuda/cublas/index.html): đọc mục 1.1 Data Layout ("column-major storage, and 1-based indexing"), 2.2.10 `cublasMath_t` (chế độ TF32) và 2.8.12 `cublasGemmEx()`. Trang rất dài; tìm theo tên mục (Câu 9, 10).
- [NVIDIA cuda-samples, bf16TensorCoreGemm.cu](https://github.com/NVIDIA/cuda-samples/blob/master/cpp/3_CUDA_Features/bf16TensorCoreGemm/bf16TensorCoreGemm.cu): đọc khai báo `wmma::fragment` (M = N = K = 16, A `row_major`, B `col_major`, accumulator `float`) và hàm `compute_bf16gemm` có dùng shared, rồi so với `simple_wmma_bf16gemm` không dùng shared. Đặt cạnh kernel WMMA đơn giản của Bài giảng 2 để thấy phần tiling mà Câu 7 nói tới (Câu 7, 8).
- [NVIDIA CUDALibrarySamples, cublas\_gemm\_example.cu](https://github.com/NVIDIA/CUDALibrarySamples/blob/main/cuBLAS/Level-3/gemm/cublas_gemm_example.cu): chương trình nhỏ nhất gọi `cublasDgemm` với ma trận 2 × 2, đủ handle, stream, đồng bộ và dọn dẹp. Đọc để thấy thứ tự tham số và chỗ đồng bộ trước khi đọc kết quả (Câu 9).
- [NVIDIA CUTLASS, Efficient GEMM in CUDA](https://github.com/NVIDIA/cutlass/blob/main/media/docs/cpp/efficient_gemm.md): đọc mục Hierarchical Structure và ba mục Threadblock-level, Warp-level, Thread-level GEMM. Mục Thread-level viết đúng ý của register tiling: luồng không đọc được thanh ghi của nhau, nên mỗi luồng tính một tích ngoài 2D trong thanh ghi (Câu 4, 5, 7).
- [Lei Mao, CUDA Data Alignment](https://leimao.github.io/blog/CUDA-Data-Alignment): bài ngắn về căn chỉnh tự nhiên (địa chỉ chia hết cho cỡ phần tử 1, 2, 4, 8, 16 byte), lệnh nạp vector, `__align__` và căn 256 byte của `cudaMalloc`. Đọc cùng Bài giảng 2 mục 3 (Câu 6).
- [PyTorch, torch.set\_float32\_matmul\_precision](https://docs.pytorch.org/docs/main/generated/torch.set_float32_matmul_precision.html): ba mức "highest" (mặc định, float32 bên trong), "high" (TF32 hoặc cách dựa trên bf16 nếu có thuật toán nhanh) và "medium" (bf16); trang ghi rõ chỉ ảnh hưởng thiết bị CUDA (Câu 10).
- [Tri Dao và cộng sự, FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness, arXiv 2205.14135](https://arxiv.org/abs/2205.14135): đọc phần tóm tắt và mục thuật toán. Bài dùng tiling để giảm số lần đọc ghi giữa HBM và SRAM trên chip, đúng phép tính byte của Câu 11 (Câu 11).
