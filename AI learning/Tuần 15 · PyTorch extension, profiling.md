# CUDA tuần 15 — Kernel trong PyTorch và profiling

## Tổng quan tuần 15

Tuần cuối của phần CUDA nối mọi thứ trước đó vào PyTorch thật. Bạn gọi kernel CUDA tự viết như một hàm PyTorch, train được qua nó, chứng minh backward đúng, rồi cắm nó vào GPT tuần 10. Sau đó bạn học nhìn cả một bước train: thời gian đi đâu, GPU rảnh ở đâu, và bước train bị chặn bởi CPU hay bởi GPU. Kết luận cần tự thấy bằng số của mình: tối ưu đúng chỗ quan trọng hơn kernel nhanh. Kernel bias+GELU của Lab 7 đúng nhưng không làm bước train nhanh hơn; CUDA Graphs làm B = 1 nhanh hẳn mà B = 64 gần như không đổi.

### Mục tiêu đầu ra

Cuối tuần, bạn làm được:

1. **Biết khi nào đáng viết kernel.** Đếm byte của chuỗi phép từng phần tử (eager 4n, gộp 2n cho bias+GELU forward), chọn bậc trong bậc thang op có sẵn → `torch.compile` → Triton → CUDA extension, và so với **đúng mốc** (`F.gelu(fc(x))`, bias đã nằm trong epilogue của cuBLASLt).
2. **Nạp kernel vào PyTorch.** Dùng `load_inline`, viết hàm cổng có đủ `TORCH_CHECK` (GPU, cùng thiết bị, liền nhau, cùng dtype, đúng hình), dùng stream hiện tại, dispatch theo dtype cho fp32, fp16, bf16.
3. **Tự viết backward.** Viết `torch.autograd.Function` lưu đúng tensor bằng `save_for_backward`, tính lại z = x + b trong backward, trả gradient của b bằng tổng theo hàng.
4. **Chứng minh backward đúng.** Chạy `gradcheck` với float64 và giải thích vì sao float32 không dùng được; chạy `opcheck` để kiểm việc đăng ký op cho `torch.compile`.
5. **Đo một bước train đúng cách.** Phân biệt thời gian CPU xếp việc với thời gian GPU chạy; dùng `torch.cuda.synchronize` hoặc `torch.cuda.Event`; bỏ bước khởi động.
6. **Profile theo quy trình bốn bước.** torch.profiler cho bảng op và trace, Nsight Systems cho timeline cả tiến trình với vùng NVTX, Nsight Compute cho một kernel đã chọn.
7. **Chẩn đoán và chữa đúng bệnh.** Kết luận CPU-bound hay GPU-bound bằng ba bằng chứng, rồi chọn cách chữa đúng: tăng batch, `torch.compile`, CUDA Graphs (`reduce-overhead`), bỏ đồng bộ thừa, sửa DataLoader. Dùng Amdahl để biết trước một cải tiến đáng bao nhiêu.
8. **Làm được trên Mac.** Viết kernel Metal bằng `mx.fast.metal_kernel` với `mx.custom_function` và VJP, đo bằng `mx.eval`, ghi Metal capture.

### Vì sao tuần này quan trọng với AI

Mọi thư viện tăng tốc LLM bạn sẽ gặp (flash-attn, các kernel lượng tử hoá, kernel MoE) đến tay người dùng qua đúng con đường của Bài giảng 1: kernel CUDA, hàm cổng C++, đăng ký op, backward tự viết. Đọc được cách chúng được đóng gói là đọc được chúng làm gì và giả định gì về đầu vào.

Quan trọng hơn, phần lớn thời gian tối ưu trong thực tế không phải viết kernel mà là tìm chỗ chậm. Một bước train 120 ms có thể mất 40 ms vì DataLoader, hoặc một token decode 6 ms có thể chỉ có 2 ms GPU thật sự làm việc. Không profile thì bạn tối ưu nhầm chỗ. Theo `tinh_tay.py` của Lab 7, phần GELU chỉ chiếm khoảng 18% trần dưới của một lớp FFN; Amdahl nói dù làm nó nhanh vô hạn, lớp FFN cũng chỉ nhanh lên tối đa khoảng 1,22 lần, cả bước còn ít hơn.

### GPU khác CPU ở bài toán này

| Vấn đề | Trên CPU | Trên GPU (RTX 5060 + Ryzen 5 4600G) |
| --- | --- | --- |
| Bấm giờ | `perf_counter()` hai đầu lời gọi là đúng: hàm trả về khi đã tính xong | Lời gọi trả về ngay khi kernel vào hàng đợi; phải `synchronize` hoặc dùng `cudaEvent` |
| Ai làm việc | Một bên | Hai bên song song qua hàng đợi; tốc độ là của bên chậm hơn |
| Chi phí mỗi phép | Một lời gọi hàm | CPU tốn khoảng vài đến chục µs để xếp một kernel (Python, dispatcher, driver) |
| Công cụ profile | `perf`, py-spy: lấy mẫu một chương trình | Hai công cụ: `nsys` cho "ai chờ ai", `ncu` cho "kernel dùng phần cứng được bao nhiêu" |
| Chép dữ liệu | Không có | PCIe 3.0 x8 (4600G giới hạn): trần 7,88 GB/s; cần `pin_memory` để chép không chặn |
| Gộp phép | Compiler C tự gộp vòng lặp | `torch.compile` sinh Triton; CUDA Graphs gộp cả chuỗi launch thành một |
| Đạo hàm | Tự viết hoặc autograd | Cùng autograd, nhưng backward của kernel tự viết phải tự viết và tự kiểm |

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| Viết kernel, `CUDA_CHECK`, `cudaEvent`, trung vị | CUDA tuần 11 | Bài giảng 1 mục 2–3; Lab 7 Bước 1 |
| Coalescing, roofline, `ncu` | CUDA tuần 12 | Bài giảng 1 mục 1; Bài giảng 2 mục 4; Lab 8 Bước 6 |
| Matmul, cuBLAS, MFU, đỉnh bf16 ước lượng 38,4 TFLOP/s | CUDA tuần 13; AI tuần 11 | `tinh_tay.py`; Lab 8 Bước 2 |
| Triton, `torch.compile` sinh Triton | CUDA tuần 14 | Bài giảng 1 mục 6; Lab 7 Bước 5 |
| Autograd, chain rule, gradient của phép cộng broadcast | AI tuần 3, 6 | Bài giảng 1 mục 4–5 |
| GPT tuần 10: `model.py`, `FeedForward`, `train.py`, `data/viwiki/` | AI tuần 10 | Lab 7, Lab 8 |
| bf16, autocast, `torch.compile`, fused AdamW | AI tuần 11 | Lab 7 Bước 4–5; Lab 8 Bước 2, 5 |
| MLX, `mx.eval`, `mx.compile` | AI tuần 13 (Lab 9 trên Mac) | Bài giảng 1 mục 7; Bài giảng 2 mục 7; Lab 7 Bước 6; Lab 8 Bước 7 |

### Lịch hai buổi

Giờ là ước lượng: buổi 1 khoảng 5 giờ, buổi 2 khoảng 5 giờ. Mỗi buổi nên tách thành hai ngày: lần biên dịch đầu và lần chạy `nsys` đầu thường lâu hơn dự kiến.

| Buổi | Giờ | Việc | Máy | Sản phẩm |
| --- | --- | --- | --- | --- |
| 1 | 0:00–2:00 | Bài giảng 1: khi nào viết kernel, `load_inline`, hàm cổng, `autograd.Function`, `gradcheck`, `torch.compile` và op đã đăng ký, kernel Metal. Chạy `bias_gelu_demo.py` (PC), `gelu_check_demo.py` (mọi máy), `mlx_bias_gelu_demo.py` (Mac) | PC; Mac cho phần MLX | `gradcheck: True`, bảng bốn cách đo của phần 5 |
| 1 | 2:00–5:00 | Lab 7 Bước 0–6: kernel `lab7::bias_gelu`, kiểm đúng, cắm vào GPT, so loss 100 bước, đo tốc độ, bản MLX | PC (Mac: Bước 6) | `kiem_dung.py`, `so_loss.py` in DAT; bảng Bước 5 |
| 2 | 0:00–2:00 | Bài giảng 2: đo đúng, torch.profiler, Nsight Systems, Nsight Compute, CPU-bound hay GPU-bound, CUDA Graphs, Mac. Chạy ba file python thuần (`sim_timeline_demo.py`, `pcie_bw_demo.py`, `profiler_schedule_demo.py`) trên mọi máy; bốn file còn lại trên PC hoặc Mac | Mọi máy cho python thuần | Bảng đo của `profile_step_demo.py --mode time` |
| 2 | 2:00–4:30 | Lab 8 Bước 0–7: dự đoán, đo, torch.profiler, `nsys`, bốn thí nghiệm, `ncu`, bản MLX | PC (Mac: Bước 1, 3 với trace giả, 7) | Sáu bảng của Lab 8, nhật ký Giữ/Bỏ |
| 2 | 4:30–5:30 | Bài tập có lời giải, câu hỏi tự kiểm tra | Bất kỳ | Đáp án tự làm, đã so với lời giải |

### Các khối trong tab

| Khối | Nội dung | Bạn làm gì |
| --- | --- | --- |
| Tổng quan (khối này) | Mục tiêu, kiến thức cần có, lịch, kết quả nộp, chuẩn bị máy | Đọc, chuẩn bị máy, tạo `tuan15/lab7/` và `tuan15/lab8/` |
| Bài giảng 1 | 8 mục: khi nào viết kernel, `load_inline`, hàm cổng, `autograd.Function`, `gradcheck`, `torch.compile` và kernel fusion, kernel Metal trên M3, ghép ba file | Đọc, chạy ba file, tự viết lại hàm cổng không nhìn bài |
| Bài giảng 2 | 8 mục: đo đúng, torch.profiler, Nsight Systems, Nsight Compute, CPU-bound hay GPU-bound, CUDA Graphs, Mac, quy trình bốn bước | Chạy python thuần trước để hiểu cơ chế, rồi profile thật trên PC |
| Hướng dẫn lab | Lab 7 kernel bias+GELU trong GPT nhỏ; Lab 8 profile một bước train GPT và chữa đúng bệnh. Mỗi lab có Kết quả kỳ vọng, Nếu bị kẹt, Tiêu chí đạt | Làm theo thứ tự; ghi dự đoán trước khi đo |
| Bài tập có lời giải và lỗi thường gặp | 12 bài từ dễ đến khó | Tự làm trước, rồi mới mở lời giải |
| Câu hỏi tự kiểm tra | 12 câu có đáp án | Trả lời không nhìn bài |
| Nguồn đọc thêm | Tài liệu PyTorch, NVIDIA, MLX đã mở và ghi phần nên đọc | Đọc sau khi xong lab |

### Kết quả nộp và tiêu chí đạt

Nộp:

- `tuan15/lab7/`: `bias_gelu_ext.py`, `kiem_dung.py`, `so_loss.py`, `do_toc_do.py`, `tinh_tay.py`, `nguong_bf16.py` và output thật của chúng; bảng Bước 5; Mac: `mlx_ffn_lab7.py` và output.
- `tuan15/lab8/`: `prof_lab8.py`, `du_doan_lab8.py`, `dem_kernel.py`, các file `stats_b64.txt`, `stats_b1.txt`, sáu bảng của Lab 8, nhật ký có bốn dự đoán và hai dòng `Giữ`.
- Không nộp file `.nsys-rep`, `.ncu-rep`, trace JSON (nặng); chỉ nộp bảng và ảnh chụp một đoạn timeline B = 1 có khoảng trắng.

Tiêu chí đạt (gộp tiêu chí của hai lab):

| Tiêu chí | Đạt khi |
| --- | --- |
| Kernel đúng | `gradcheck: True`, ba dòng `opcheck` ok, `kiem_dung.py` DAT cho fp32, bf16, fp16 |
| Train khớp | `so_loss.py` DAT, kèm nhiễu nền \|A2 − A\| của máy bạn |
| Đo đúng mốc | Bảng Lab 7 Bước 5 dùng mốc `F.gelu(fc(x))` và `torch.compile`; giải thích bằng số byte vì sao kernel không nhanh hơn |
| Chẩn đoán | Kết luận B = 64 và B = 1 ở chế độ nào, mỗi kết luận ba bằng chứng (tỉ số CPU/GPU, % GPU bận, timeline) |
| Chữa đúng bệnh | Một cải tiến `Giữ` cho mỗi B, có số trước và sau, và lý do cùng cách chữa không có tác dụng ở B kia |
| Lý thuyết | Trả lời đúng ít nhất 9/12 câu tự kiểm tra |

### Chuẩn bị máy

**PC (RTX 5060, `sm_120`):**

- PyTorch bản CUDA ≥ 12.8 (PyTorch ≥ 2.7). `nvcc` **cùng bản CUDA** với `torch.version.cuda` (12.8 trở lên), vì `load_inline` biên dịch bằng `nvcc` của máy bạn. `pip install ninja`.
- Lần biên dịch `load_inline` đầu mất khoảng một đến vài phút; các lần sau dùng cache trong `~/.cache/torch_extensions` (Linux) cho tới khi bạn sửa mã nguồn.
- Nsight Systems (`nsys`) và Nsight Compute (`ncu`) đi kèm CUDA Toolkit. `ncu` cần quyền đọc bộ đếm hiệu năng (mục 7 Bài giảng 1 tuần 12). Trên Windows, `nsys` có thể không nhận `-t osrt`.
- Chép `model.py` và `data/viwiki/` của AI tuần 10 vào `lab7/` và `lab8/`. Lab 8 ở B = 64 fp32 cần nhiều VRAM nhất của tuần; nếu báo `out of memory`, giảm batch cho riêng dòng đó.
- Windows: `torch.compile` và Triton cần Linux hoặc WSL2 (CUDA tuần 14, Bài giảng 2 mục 7). Các dòng compile của Lab 7, Lab 8 chạy trong WSL2.

**Mac M3:** không có CUDA, `nsys`, `ncu`. Làm phần MLX: `mx.fast.metal_kernel`, `mx.custom_function` với VJP, `mx.compile`, đo bằng `mx.eval`, Metal capture với `MTL_CAPTURE_ENABLED=1` và Xcode. Mọi file python thuần (`gelu_check_demo.py`, `sim_timeline_demo.py`, `pcie_bw_demo.py`, `profiler_schedule_demo.py`, `tinh_tay.py`, `nguong_bf16.py`, `du_doan_lab8.py`, `dem_kernel.py`, `tao_trace_gia.py`) chạy được trên Mac.

Trạng thái code: phần CUDA và C++ của tuần **chưa biên dịch bằng nvcc**, chỉ qua kiểm cú pháp bằng clang 18 với header giả của CUDA và PyTorch (header giả chỉ xác nhận cú pháp, không xác nhận PyTorch thật chấp nhận). Mọi file `.py` cần torch hoặc mlx **chưa chạy**, chỉ qua `py_compile`; tên API đã đối chiếu với mã nguồn PyTorch và MLX. File python thuần đã chạy thật trên máy ảo dùng khi viết bài. Mọi số thời gian GPU trong tuần là dự đoán hoặc giả định, ghi rõ ở từng chỗ.

### Cảnh báo: ba bộ file dễ nhầm

| Loại | Bài giảng (hậu tố `_demo`) | Lab 7 | Lab 8 |
| --- | --- | --- | --- |
| Kernel và op | `bias_gelu_demo.py`, op `cu15::bias_gelu` | `bias_gelu_ext.py`, op `lab7::bias_gelu` | Không viết kernel mới |
| Đo và profile | `profile_step_demo.py`, `cuda_graph_demo.py`, `h2d_bw_demo.py` | `do_toc_do.py` | `prof_lab8.py` (thêm DataLoader, `--sync_every`, `--compile`), `dem_kernel.py` |
| Python thuần | `gelu_check_demo.py`, `sim_timeline_demo.py`, `pcie_bw_demo.py`, `profiler_schedule_demo.py` | `tinh_tay.py`, `nguong_bf16.py` | `du_doan_lab8.py`, `tao_trace_gia.py` |
| Mac | `mlx_bias_gelu_demo.py`, `mlx_profile_demo.py` | `mlx_ffn_lab7.py` | `mlx_lab8.py` |
| Bài tập | — | — | `b_so.py`, `b5_gelu.py`, `b6_function_loi.py`, `b6_mirror.py`, `b12_mlx_gelu.py` trong `baitap/` |

Tên op khác nhau (`cu15::` và `lab7::`) nên nạp cả hai trong một tiến trình không đụng nhau. Khi `ncu --kernel-name` hay `nsys` không thấy kernel mong đợi, việc đầu tiên là kiểm bạn đang chạy file của bộ nào.

## Bài giảng 1 — Kernel của mình trong PyTorch: load\_inline, autograd.Function, torch.compile

Mục tiêu: cuối bài bạn gọi được một kernel CUDA tự viết như một hàm PyTorch bình thường, train được qua nó (có backward), chứng minh backward đúng bằng `gradcheck`, và biết khi nào `torch.compile` đã làm thay bạn. Ví dụ xuyên suốt là y = GELU(x + b): cộng bias rồi GELU, đúng chỗ nằm giữa hai lớp `fc` của FeedForward trong GPT tuần 10. Lab 7 sẽ cắm kernel này vào GPT thật.

Bài này không dạy lại grid, block, `CUDA_CHECK` (tuần 11), coalescing, roofline, `ncu` (tuần 12), hay matmul (tuần 13). Fusion và `torch.compile` ở mức "gộp chuyến đi chợ" đã có ở mục 5 AI tuần 11; ở đây ta tự làm fusion bằng tay rồi so với nó. Profiling để Bài giảng 2.

Ghi chú về code: ba file `bias_gelu_demo.py`, `gelu_check_demo.py`, `mlx_bias_gelu_demo.py` (gom đầy đủ ở mục 8). Phần CUDA và C++ **chưa biên dịch bằng nvcc**: sandbox không có GPU, không có torch. Mã C++/CUDA được tách ra khỏi chuỗi trong file Python, ghép thêm đúng các dòng `#include` mà `load_inline` tự chèn, rồi kiểm cú pháp bằng `clang++ -x cuda --cuda-gpu-arch=sm_90` với header **giả** của CUDA và PyTorch (chỉ khai báo các hàm đã dùng). Vì header là giả, clang chỉ xác nhận cú pháp và kiểu, không xác nhận PyTorch thật chấp nhận. Mọi tên API đã đối chiếu với mã nguồn PyTorch (commit `e1194c6`, 05/11/2026) và MLX (commit `c69303b`, 02/11/2026). File Python kiểm bằng `py_compile`; `gelu_check_demo.py` chỉ cần numpy nên đã chạy thật. Số đo thời gian trong bài là **dự đoán** từ số byte, bạn điền số thật trên RTX 5060.

Ký hiệu: x có hình (M, H), M = B·T = 64·256 = 16.384 hàng, H = 4d = 1.536 cột, n = M·H = 25.165.824 phần tử, fp32 (4 byte). Băng thông VRAM RTX 5060: 448 GB/s.

### 1. Khi nào đáng tự viết kernel

**Vì sao cần:** viết kernel CUDA tốn công, khó gỡ lỗi, lại phải tự viết backward. Trước khi viết, cần biết nó tiết kiệm được gì, và đã có ai làm thay chưa.

**Trực giác:** với phép tính từng phần tử, GPU gần như chỉ chờ bộ nhớ (roofline tuần 12). Mỗi phép riêng lẻ ở chế độ eager là một kernel: đọc từ VRAM, tính, ghi lại VRAM. Gộp hai phép thành một kernel thì kết quả tạm z = x + b nằm luôn trong thanh ghi, khỏi đi một vòng VRAM.

**Ví dụ tính tay** (byte đọc ghi VRAM, bỏ qua b vì b chỉ 6 KB):

1. Eager, forward: kernel `add` đọc x, ghi z (2n số); kernel `gelu` đọc z, ghi y (2n số). Tổng 4n · 4 byte = 402,7 MB, tức 402,7 MB / 448 GB/s ≈ **0,90 ms**.
2. Gộp, forward: đọc x, ghi y. Tổng 2n · 4 = 201,3 MB ≈ **0,45 ms**. Nhanh gấp 2.
3. Eager, backward: `gelu_backward` đọc gy và z đã lưu, ghi gz (3n); gradient của b là tổng gz theo hàng (đọc n). Tổng 4n.
4. Gộp, backward: kernel của ta đọc gy và x (tính lại z = x + b ngay trong thanh ghi), ghi gx (3n); tổng theo hàng cho gb (n). Cũng 4n: **backward không lợi gì** nếu không gộp luôn phép tổng.
5. Cả bước: eager 8n, gộp 6n, tức 1,80 ms so với 1,35 ms cho mỗi lớp FFN, nhân 6 lớp thì khoảng 2,7 ms mỗi bước train. Đây là trần lý thuyết; số thật sẽ thấp hơn một chút vì không kernel nào đạt đủ 448 GB/s.

Bước 5 là lý do đứng đắn để viết kernel. Nhưng có hai chỗ người khác đã làm thay bạn:

- `nn.Linear` có bias trên GPU thường gọi cuBLASLt với epilogue cộng bias: bias được cộng ngay khi GEMM ghi kết quả, không tốn kernel riêng. Điều kiện nằm trong `isInputCompliesAddmmCudaLt` của `aten/src/ATen/native/cuda/Blas.cpp` (bias 1 chiều, liền nhau, fp32/fp16/bf16). PyTorch còn có op nội bộ `_addmm_activation(..., use_gelu=True)` gộp cả GELU (dạng xấp xỉ tanh) vào epilogue. Vì vậy Lab 7 phải so với đúng mốc: `F.gelu(fc(x))` có bias trong Linear, không phải `F.gelu(x + b)`.
- `torch.compile` gộp `add` và `gelu` thành một kernel Triton (AI tuần 11, mục 5). Nó đạt đúng 2n như kernel tự viết.

Bậc thang chọn công cụ, đi từ trên xuống, dừng ở bậc đầu tiên đủ nhanh:

| Bậc | Công cụ | Bạn viết gì | Backward | Khi nào dừng ở đây |
| --- | --- | --- | --- | --- |
| 1 | Op PyTorch có sẵn | Python | Tự có | Gần như mọi lúc |
| 2 | `torch.compile` | Không viết thêm | Tự có | Chuỗi phép từng phần tử, LayerNorm, softmax |
| 3 | Triton (tuần 14) | Kernel bằng Python, theo block | Tự viết | Cần kiểu gộp mà compile không tự nghĩ ra |
| 4 | CUDA extension (bài này) | Kernel C++ CUDA + hàm cổng | Tự viết | Cần warp shuffle, Tensor Core, PTX, thư viện CUDA |

**Công thức** (thời gian tối thiểu của kernel chỉ chờ bộ nhớ, k = số lần đọc hoặc ghi mỗi phần tử):

```latex
t_{\min} = \frac{k \cdot n \cdot \text{byte}}{BW}, \qquad \text{tỷ lệ nhanh lên khi gộp} = \frac{k_{\text{eager}}}{k_{\text{gộp}}}
```

**Code:** phần 5 của `bias_gelu_demo.py` đo bốn cách và in GB/s hiệu dụng = số byte tối thiểu / thời gian đo. Nếu kernel của bạn đạt dưới 60% của 448 GB/s, hãy xem lại coalescing (tuần 12) trước khi nghĩ đến thuật toán.

**Khác CPU ở đâu:** trên Ryzen 5 4600G, L3 chỉ có 8 MB, nên tensor 100 MB như x cũng phải đi về RAM mỗi phép, và gộp cũng có lợi. Khác ở mức độ: GPU tính nhanh hơn rất nhiều so với tốc độ đọc VRAM, nên phép từng phần tử trên GPU gần như chỉ còn là chi phí bộ nhớ, và mỗi kernel còn tốn thêm vài micro giây để khởi chạy.

**Liên hệ AI:** những thư viện nổi tiếng như `flash-attn` được đóng gói đúng theo cách của bài này: kernel CUDA viết tay, build bằng `CUDAExtension` và `BuildExtension` của `torch.utils.cpp_extension`. Chúng ở bậc 4 vì attention cần những thứ compile chưa tự sinh được (tuần 14).

### 2. load\_inline: biên dịch kernel ngay trong Python

**Vì sao cần:** PyTorch không biết gọi một hàm `__global__`. Cần một lớp keo: hàm C++ nhận `torch::Tensor`, lấy con trỏ, gọi kernel, rồi được "dán" sang Python. `torch.utils.cpp_extension` làm việc dán và việc gọi `nvcc`, `ninja` cho bạn.

**Trực giác:** có ba mảnh. `cuda_sources` chứa kernel và hàm gọi kernel (phải là file `.cu` vì có `<<<...>>>`). `cpp_sources` chứa khai báo của hàm đó. `functions` là danh sách tên hàm cần dán sang Python. Theo docstring của `load_inline`:

- chuỗi `cpp_sources` được ghép thành `main.cpp`, chèn `#include <torch/extension.h>` ở đầu;
- chuỗi `cuda_sources` được ghép thành `cuda.cu`, chèn `torch/types.h`, `cuda.h`, `cuda_runtime.h`;
- có `functions` thì nó tự sinh khối `PYBIND11_MODULE(TORCH_EXTENSION_NAME, m)` với một dòng `m.def(...)` cho mỗi hàm, bọc qua `torch::wrap_pybind_function` để lỗi `TORCH_CHECK` hiện thành exception Python có thông báo đầy đủ;
- hai file biên dịch riêng (g++ cho `.cpp`, nvcc cho `.cu`) rồi link thành một thư viện `.so`, import thành module Python.

Ba cách build, cùng một mã C++:

| Cách | Gọi thế nào | Dùng khi |
| --- | --- | --- |
| `load_inline` | Chuỗi mã trong file `.py` | Học, thử nhanh, bài này |
| `load` | `load(name, sources=["a.cpp", "a_kernel.cu"])` | Mã dài, muốn editor tô màu |
| `setup.py` | `CUDAExtension` + `BuildExtension`, rồi `pip install .` | Phát hành gói, build một lần cho nhiều máy |

**Ví dụ tính tay** (cái gì nằm ở đâu sau lần chạy đầu):

1. Thư mục build mặc định là thư mục cache của người dùng, trên Linux là `~/.cache/torch_extensions/<bản python, bản CUDA>/cu15_bias_gelu/`. Đặt biến `TORCH_EXTENSIONS_DIR` để đổi chỗ.
2. Trong đó có `main.cpp`, `cuda.cu`, `build.ninja`, và `cu15_bias_gelu.so`. Mở `main.cpp` để xem đúng khối `PYBIND11_MODULE` đã được sinh.
3. Lần chạy sau, nếu chuỗi mã không đổi, `ninja` thấy không có gì cần build lại và chỉ nạp `.so`: nhanh. Sửa một ký tự trong chuỗi là build lại.
4. Cần `TORCH_CUDA_ARCH_LIST="12.0"` cho RTX 5060 (sm\_120). Không đặt thì PyTorch tự đoán theo GPU đang cắm và in cảnh báo. Danh sách dài như `"8.0 8.6 9.0 12.0"` làm build chậm gấp mấy lần.

**Công thức:** không có công thức; có một điều kiện phiên bản. `nvcc` trên máy phải cùng bản CUDA chính với bản torch đã cài (xem `torch.version.cuda`), và phải đủ mới để biết `sm_120` (CUDA 12.8 trở lên). Trên Windows còn cần trình biên dịch MSVC của Visual Studio Build Tools, vì `cpp_extension` gọi `cl.exe` cho phần `.cpp`.

**Code** (phần dán của `bias_gelu_demo.py`; mã kernel ở mục 3):

```python
from torch.utils.cpp_extension import load_inline
os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "12.0")

CPP_SRC = r"""
torch::Tensor bias_gelu_forward(torch::Tensor x, torch::Tensor b);
torch::Tensor bias_gelu_backward(torch::Tensor gy, torch::Tensor x, torch::Tensor b);
"""   # bản đầy đủ ở mục 8 còn có khối TORCH_LIBRARY của mục 6

ext = load_inline(
    name="cu15_bias_gelu",
    cpp_sources=CPP_SRC,
    cuda_sources=CUDA_SRC,                                   # mục 3
    functions=["bias_gelu_forward", "bias_gelu_backward"],   # tự sinh PYBIND11_MODULE
    extra_cuda_cflags=["-O3", "-lineinfo"],                  # -lineinfo: ncu chỉ được tới dòng code
    verbose=True,                                            # in lệnh nvcc, thấy lỗi biên dịch
)
y = ext.bias_gelu_forward(x, b)
```

Lần đầu có thể mất cả phút (nvcc phải biên dịch cả header của PyTorch); `MAX_JOBS` giới hạn số tiến trình biên dịch song song nếu máy 16 GB RAM bị đầy.

**Khác CPU ở đâu:** bỏ `cuda_sources` đi, chỉ giữ `cpp_sources`, thì `load_inline` chỉ cần g++ hoặc clang. Mac M3 làm được, nên bạn có thể tập phần dán và phần kiểm tensor trên Mac với một hàm C++ chạy trên CPU (ví dụ trong docstring: `sin_add` trả về `x.sin() + y.sin()`), rồi mới sang PC làm phần CUDA.

**Liên hệ AI:** `-lineinfo` không làm chậm kernel, nhưng cho `ncu` (tuần 12) và Nsight Systems (Bài giảng 2) chỉ ra dòng nào trong `cuda.cu` tốn thời gian. Luôn để nó khi đang tối ưu.

### 3. Hàm cổng: kiểm tensor, chọn GPU, dùng stream hiện tại

**Vì sao cần:** kernel chỉ thấy con trỏ thô. Nó không biết tensor nằm trên CPU hay GPU, liền nhau hay là view chuyển vị, là float hay bf16. Đưa sai thứ vào kernel thì không có lỗi nào hiện ra, chỉ có kết quả sai hoặc `illegal memory access` ở một lệnh rất xa phía sau. Hàm cổng (hàm C++ nhận `torch::Tensor`) là nơi duy nhất chặn được.

**Trực giác:** hàm cổng làm năm việc, theo thứ tự:

1. **Kiểm** bằng `TORCH_CHECK`: trên GPU (`is_cuda()`), cùng GPU, liền nhau (`is_contiguous()`), cùng dtype, b dài đúng bằng chiều cuối của x.
2. **Chọn GPU** bằng `c10::cuda::OptionalCUDAGuard guard(x.device())`: máy nhiều GPU mà x nằm trên `cuda:1` thì kernel phải chạy trên `cuda:1`.
3. **Cấp phát** đầu ra bằng `torch::empty_like(x)`: dùng bộ cấp phát có cache của PyTorch, không gọi `cudaMalloc`.
4. **Lấy stream hiện tại** bằng `c10::cuda::getCurrentCUDAStream()` và đặt nó vào tham số thứ tư của `<<<...>>>`.
5. **Chọn kiểu** bằng `AT_DISPATCH_FLOATING_TYPES`: macro này sinh một nhánh `switch` cho float và một cho double, trong mỗi nhánh `scalar_t` là kiểu tương ứng. Cần double cho `gradcheck` ở mục 5.

Vì sao bước 4 quan trọng: stream là hàng đợi lệnh (tuần 11, mục 8). Nếu người dùng viết `with torch.cuda.stream(s): y = ext.bias_gelu_forward(x, b)` mà kernel của bạn chạy trên stream mặc định, nó có thể chạy trước khi kernel tạo ra x trên stream `s` xong, và đọc phải rác. Dùng stream hiện tại thì kernel xếp hàng đúng sau những gì PyTorch đã xếp.

**Ví dụ tính tay:**

1. Chỉ số cột. x hình (2, 3) liền nhau, phần tử thứ i nằm ở hàng i / 3, cột i % 3. i = 4: hàng 1, cột 1, nên cộng b\[1\]. Chạy `gelu_check_demo.py` in ra cả 6 cặp: `(0,0,0) (1,0,1) (2,0,2) (3,1,0) (4,1,1) (5,1,2)` (i, hàng, cột).
2. Vì sao phải liền nhau. `x.t()` của một tensor (3, 2) có hình (2, 3) nhưng stride (1, 2): phần tử ở vị trí bộ nhớ 1 là hàng 1 cột 0, không phải hàng 0 cột 1. Công thức `i % H` sẽ cộng nhầm bias. `TORCH_CHECK(x.is_contiguous())` báo lỗi ngay; người dùng gọi `.contiguous()` (tốn một lần chép 2n) hoặc bạn viết kernel nhận stride.
3. Kích thước grid. n = 25.165.824, 256 luồng mỗi block, số block = (n + 255) / 256 = 98.304. Giới hạn chiều x của grid là 2^31 − 1, nên một chiều là đủ. Chỉ số i phải là `int64_t`: kernel trên tensor 3 tỷ phần tử sẽ tràn `int`.
4. Căn lề. Kernel này đọc từng float nên không cần căn đặc biệt. Nếu đổi sang đọc `float4` (tuần 13, mục căn lề), thêm `TORCH_CHECK(reinterpret_cast<uintptr_t>(x.data_ptr()) % 16 == 0)` và H chia hết cho 4: một lát cắt như `x[:, 1:]` lệch 4 byte.

**Công thức** (chỉ số của phần tử i trong tensor liền nhau hình (M, H)):

```latex
\text{hàng} = \left\lfloor i / H \right\rfloor, \qquad \text{cột} = i \bmod H, \qquad y_i = \mathrm{GELU}(x_i + b_{\,i \bmod H})
```

**Code** (phần `CUDA_SRC` của `bias_gelu_demo.py`: kernel forward, kernel backward, hai hàm cổng):

```cpp
#include <c10/cuda/CUDAGuard.h>
#include <c10/cuda/CUDAStream.h>
#include <c10/cuda/CUDAException.h>

template <typename T>
__device__ __forceinline__ T gelu_f(T z) {                 // GELU chính xác, giống F.gelu mặc định
  const T k = T(0.70710678118654752440);                   // 1/sqrt(2)
  return T(0.5) * z * (T(1) + erf(z * k));
}
template <typename T>
__device__ __forceinline__ T gelu_grad(T z) {              // GELU'(z) = Phi(z) + z * phi(z)
  const T k = T(0.70710678118654752440);
  const T c = T(0.39894228040143267794);                   // 1/sqrt(2*pi)
  return T(0.5) * (T(1) + erf(z * k)) + z * c * exp(T(-0.5) * z * z);
}

template <typename T>
__global__ void bias_gelu_fwd_kernel(const T* __restrict__ x, const T* __restrict__ b,
                                     T* __restrict__ y, int64_t n, int64_t H) {
  int64_t i = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
  if (i < n) y[i] = gelu_f(x[i] + b[i % H]);               // x liền nhau: cột của phần tử i là i % H
}

template <typename T>
__global__ void bias_gelu_bwd_kernel(const T* __restrict__ gy, const T* __restrict__ x,
                                     const T* __restrict__ b, T* __restrict__ gx,
                                     int64_t n, int64_t H) {
  int64_t i = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
  if (i < n) gx[i] = gy[i] * gelu_grad(x[i] + b[i % H]);   // tính lại z = x + b, không cần lưu z
}

static void check_inputs(const torch::Tensor& x, const torch::Tensor& b) {
  TORCH_CHECK(x.is_cuda() && b.is_cuda(), "x va b phai nam tren GPU");
  TORCH_CHECK(x.device() == b.device(), "x va b phai cung mot GPU");
  TORCH_CHECK(x.is_contiguous() && b.is_contiguous(), "x va b phai lien nhau (goi .contiguous())");
  TORCH_CHECK(x.scalar_type() == b.scalar_type(), "x va b phai cung dtype");
  TORCH_CHECK(b.dim() == 1 && x.dim() >= 1 && x.size(-1) == b.size(0),
              "b phai la vector co do dai bang chieu cuoi cua x");
}

torch::Tensor bias_gelu_forward(torch::Tensor x, torch::Tensor b) {
  check_inputs(x, b);
  const c10::cuda::OptionalCUDAGuard guard(x.device());    // chạy trên đúng GPU chứa x
  auto y = torch::empty_like(x);
  const int64_t n = x.numel(), H = b.numel();
  if (n == 0) return y;
  const int threads = 256;
  const int64_t blocks = (n + threads - 1) / threads;
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream(); // stream PyTorch đang dùng, không phải stream 0
  AT_DISPATCH_FLOATING_TYPES(x.scalar_type(), "bias_gelu_forward", [&] {
    bias_gelu_fwd_kernel<scalar_t><<<blocks, threads, 0, stream>>>(
        x.data_ptr<scalar_t>(), b.data_ptr<scalar_t>(), y.data_ptr<scalar_t>(), n, H);
  });
  C10_CUDA_KERNEL_LAUNCH_CHECK();                          // giống CUDA_CHECK_LAUNCH() của cuda_check.h
  return y;
}
// bias_gelu_backward: giống hệt, thêm kiểm gy cùng hình, liền nhau; xem mục 8
```

Chuỗi thông báo lỗi viết không dấu cho chắc chắn hiển thị đúng trên mọi terminal. Muốn hỗ trợ bf16, đổi sang `AT_DISPATCH_FLOATING_TYPES_AND2(at::kHalf, at::kBFloat16, ...)` và tính bên trong bằng float (bài tập của Lab 7).

**Khác CPU ở đâu:** một hàm C++ trên CPU trả về khi đã tính xong. Hàm cổng ở đây trả về ngay sau khi xếp kernel vào hàng đợi, kernel có thể chưa chạy. `C10_CUDA_KERNEL_LAUNCH_CHECK()` chỉ bắt lỗi khởi chạy (cấu hình grid sai, không có mã cho sm\_120). Lỗi trong lúc chạy như đọc ngoài mảng hiện ra ở lệnh đồng bộ kế tiếp, ví dụ `.item()` hay `print(y)`. Khi gỡ lỗi, chạy với `CUDA_LAUNCH_BLOCKING=1` để mỗi kernel chạy xong mới trả về, lỗi hiện ra đúng chỗ.

**Liên hệ AI:** `torch::empty_like` lấy bộ nhớ từ bộ cấp phát có cache (AI tuần 11, mục VRAM), nên `torch.cuda.max_memory_allocated()` tính cả tensor của bạn. Nếu bạn tự `cudaMalloc` trong extension, PyTorch không thấy phần đó, và con số VRAM trong `bench.py` sẽ sai.

### 4. autograd.Function: tự viết backward

**Vì sao cần:** autograd ghi lại các phép PyTorch để tính ngược. Kernel của bạn là một hộp đen với autograd: gọi `ext.bias_gelu_forward` trên x có `requires_grad=True` sẽ trả về y không nối vào đồ thị, và `loss.backward()` không có đường đi qua đó. Phải nói cho autograd biết gradient tính thế nào.

**Trực giác:** `torch.autograd.Function` là một cặp hàm. `forward(ctx, x, b)` chạy kernel và cất vào `ctx` những gì backward cần. `backward(ctx, gy)` nhận gradient của loss theo y, trả về gradient theo từng đầu vào của forward, đúng thứ tự, `None` cho đầu vào không cần gradient. Ta chọn cất x chứ không cất z = x + b: hai cái tốn bộ nhớ như nhau, nhưng x là tensor đã có sẵn, và tính lại z trong backward chỉ tốn một phép cộng trong thanh ghi.

**Ví dụ tính tay** (đạo hàm GELU, Φ là hàm phân phối chuẩn, φ là mật độ chuẩn):

1. z = 0: Φ(0) = 0,5, φ(0) = 0,3989, GELU'(0) = 0,5 + 0 · 0,3989 = **0,5**.
2. z = 1: Φ(1) = 0,8413, φ(1) = 0,2420, GELU'(1) = 0,8413 + 0,2420 = **1,0833**. Lớn hơn 1: GELU dốc hơn đường y = z một chút ở đây.
3. z = −1: Φ(−1) = 0,1587, GELU'(−1) = 0,1587 − 0,2420 = **−0,0833**. Âm: khác ReLU, GELU có một đoạn đi xuống bên trái 0.
4. Gradient của b. Mỗi b\[j\] được cộng vào mọi hàng ở cột j, nên gradient của nó là tổng gx theo các hàng ở cột j. Với x (2, 3), `gelu_check_demo.py` tính gb = (−4,0532; −0,8166; −0,2772) bằng công thức và ra đúng các số đó bằng sai phân.

`gelu_check_demo.py` in ra: `z=-1.00 gelu'=-0.0833`, `z=0.00 gelu'=0.5000`, `z=1.00 gelu'=1.0833`, `z=2.00 gelu'=1.0852`.

**Công thức:**

```latex
\mathrm{GELU}(z) = z\,\Phi(z), \quad \mathrm{GELU}'(z) = \Phi(z) + z\,\varphi(z), \quad \varphi(z) = \tfrac{1}{\sqrt{2\pi}} e^{-z^2/2}
```

```latex
\frac{\partial L}{\partial x_{rj}} = g_{rj}\,\mathrm{GELU}'(x_{rj} + b_j), \qquad \frac{\partial L}{\partial b_j} = \sum_{r} \frac{\partial L}{\partial x_{rj}}
```

**Code:**

```python
class BiasGELU(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, b):
        ctx.save_for_backward(x, b)                # lưu x (không lưu z = x + b), backward tính lại z
        return ext.bias_gelu_forward(x, b)

    @staticmethod
    def backward(ctx, gy):
        x, b = ctx.saved_tensors
        gx = ext.bias_gelu_backward(gy.contiguous(), x, b)   # gy có thể không liền nhau
        gb = gx.reshape(-1, b.numel()).sum(0) if ctx.needs_input_grad[1] else None
        return gx, gb                              # một gradient cho mỗi đầu vào của forward

bias_gelu = BiasGELU.apply                         # dùng: y = bias_gelu(x, b)
```

Ba chi tiết dễ quên:

- Gọi qua `BiasGELU.apply(x, b)`, không gọi `BiasGELU.forward` trực tiếp (gọi trực tiếp thì autograd không ghi lại gì).
- `gy.contiguous()` là bắt buộc. Tài liệu `register_autograd` cảnh báo stride của gradient đi vào backward "không xác định": nó có thể là view không liền nhau, ví dụ khi phía sau là `torch.cat`. Kernel giả định liền nhau mà nhận view thì tính sai mà không báo lỗi. `.contiguous()` không tốn gì nếu tensor đã liền nhau.
- `save_for_backward` chứ không gán `ctx.x = x`: autograd kiểm được tensor đã lưu có bị sửa tại chỗ sau forward hay không, còn thuộc tính thường thì không.

**Khác CPU ở đâu:** `autograd.Function` y hệt trên CPU. Cái khác là phép tính toán học của lựa chọn "lưu hay tính lại". Trên GPU, tính lại GELU' (vài chục phép tính mỗi phần tử) gần như miễn phí vì kernel đang chờ bộ nhớ, nên kernel tốt thường tính lại thay vì lưu thêm tensor. Activation checkpointing (AI tuần 11, mục 8) là cùng ý tưởng ở quy mô cả lớp.

**Liên hệ AI:** gb là một phép tổng theo hàng, đọc lại toàn bộ gx (n số). Gộp luôn phép tổng vào kernel backward (mỗi block cộng dồn một phần rồi `atomicAdd` vào gb) thì backward còn 3n thay vì 4n. Đó là kiểu gộp mà Lab 7 để ở phần mở rộng.

### 5. gradcheck: chứng minh backward đúng

**Vì sao cần:** backward viết tay sai một dấu vẫn chạy, loss vẫn giảm (chậm hơn), và bạn sẽ không bao giờ biết. `torch.autograd.gradcheck` so backward của bạn với đạo hàm tính bằng sai phân hữu hạn, phần tử theo phần tử.

**Trực giác:** đạo hàm là độ dốc. Nhích đầu vào thứ k lên ε và xuống ε, xem đầu ra đổi bao nhiêu, chia cho 2ε: đó là cột thứ k của ma trận Jacobian. Làm cho mọi k rồi so với Jacobian mà backward của bạn ngầm tính. Mặc định của `gradcheck` trong mã nguồn: `eps=1e-6`, `atol=1e-5`, `rtol=1e-3`.

**Ví dụ tính tay** (vì sao bắt buộc float64):

1. Hiệu f(z + ε) − f(z − ε) với ε = 10^−6 là một số rất nhỏ, khoảng 2·10^−6 · f'(z). Mỗi giá trị f bị làm tròn với sai số tương đối cỡ độ chính xác máy.
2. float32: độ chính xác máy 2^−24 ≈ 6·10^−8. Sai số làm tròn chia cho 2ε cho sai số đạo hàm cỡ 6·10^−8 / 2·10^−6 = **0,03**, gấp 3.000 lần `atol`.
3. float64: 2^−53 ≈ 1,1·10^−16, sai số cỡ **5,6·10^−11**, nhỏ hơn `atol` rất nhiều.
4. `gelu_check_demo.py` tính thật trên 13 điểm từ −3 đến 3: float64 lệch tối đa 1,11·10^−10, float32 lệch tối đa 8,39·10^−2. Khớp bậc độ lớn với ước lượng.

Vì vậy kernel phải có bản double (`AT_DISPATCH_FLOATING_TYPES` ở mục 3), và kiểm trên tensor nhỏ: `gradcheck` gọi forward 2 lần cho mỗi phần tử đầu vào.

**Công thức:**

```latex
J_{\text{số}}[:, k] = \frac{f(x + \varepsilon e_k) - f(x - \varepsilon e_k)}{2\varepsilon}, \qquad \text{đạt nếu } \left|J_{\text{số}} - J_{\text{backward}}\right| \le \text{atol} + \text{rtol}\cdot\left|J_{\text{số}}\right|
```

**Code** (phần 1–3 của `bias_gelu_demo.py`):

```python
# 1) so với PyTorch trên tensor thật (fp32): kỳ vọng cỡ 1e-6; trên 1e-4 là có lỗi
y1, y2 = bias_gelu(x, b), F.gelu(x + b)
gx1, gb1 = torch.autograd.grad(y1, (x, b), g)
gx2, gb2 = torch.autograd.grad(y2, (x, b), g)

# 2) gradcheck: float64, tensor nhỏ
xd = torch.randn(3, 5, 8, device="cuda", dtype=torch.float64, requires_grad=True)
bd = torch.randn(8, device="cuda", dtype=torch.float64, requires_grad=True)
print(torch.autograd.gradcheck(bias_gelu, (xd, bd)))       # True, hoặc exception chỉ rõ phần tử lệch

# 3) opcheck (mục 6): kiểm đăng ký op, KHÔNG kiểm toán học của gradient
torch.library.opcheck(torch.ops.cu15.bias_gelu.default, (xd, bd))
```

Chọn H = 8 trong `gradcheck` chứ không lấy H = 1: với H = 1 thì `i % H` luôn bằng 0, một lỗi chỉ số cột sẽ lọt qua.

**Khác CPU ở đâu:** trên GeForce, phép float64 chậm hơn float32 rất nhiều lần (GPU tiêu dùng chỉ có ít bộ tính FP64), trên CPU thì gần như bằng nhau. Với tensor 120 phần tử thì không ảnh hưởng gì; đừng đo tốc độ bằng float64.

**Liên hệ AI:** `gradcheck` đúng không có nghĩa là train ổn trong bf16. Bản bf16 của kernel cần được so với tham chiếu fp32 bằng sai số tương đối, theo cách AI tuần 11 so fp32 với bf16.

### 6. torch.compile và kernel fusion: cho compile nhìn thấy kernel của bạn

**Vì sao cần:** bạn viết kernel để chạy nhanh, rồi bật `torch.compile` cho cả model để chạy nhanh hơn nữa. Nhưng trang [Custom Operators](https://docs.pytorch.org/tutorials/_sources/advanced/custom_ops_landing_page.rst.txt) của PyTorch nói rõ: đưa con trỏ dữ liệu cho một kernel dán qua pybind11 thì không kết hợp được với autograd, `torch.compile` hay `vmap`; phải đăng ký thành operator.

**Trực giác:** khi biên dịch, Dynamo chạy model trên "tensor giả" chỉ mang hình dạng và dtype, không có dữ liệu, để dựng đồ thị. Hàm pybind11 của bạn đòi con trỏ thật, Dynamo không biết nó trả về hình gì, nên phải cắt đồ thị ở đó (graph break): một đồ thị trước, chạy hàm của bạn bằng Python, một đồ thị sau. Muốn không bị cắt, cho PyTorch biết ba điều:

1. **Chữ ký** (schema): `bias_gelu(Tensor x, Tensor b) -> Tensor`, khai trong `TORCH_LIBRARY`.
2. **Bản thật trên CUDA**: `m.impl("bias_gelu", &bias_gelu_forward)` trong `TORCH_LIBRARY_IMPL(cu15, CUDA, m)`.
3. **Bản giả** (fake): hàm Python chỉ trả về tensor rỗng đúng hình, đăng ký bằng `torch.library.register_fake`. Dynamo gọi bản này thay cho kernel.

Thêm `torch.library.register_autograd` để có backward. Sau đó op được gọi là `torch.ops.cu15.bias_gelu(x, b)`, và compile coi nó là một nút trong đồ thị.

**Ví dụ tính tay** (bốn cách ở phần 5 của `bias_gelu_demo.py`, x (16.384, 1.536) fp32, dự đoán tại 448 GB/s):

| Cách | Số kernel | Byte tối thiểu | Dự đoán | Số đo của bạn |
| --- | --- | --- | --- | --- |
| Eager `F.gelu(x + b)` | 2 | 4n · 4 = 403 MB | ≈ 0,90 ms |  |
| `torch.compile(ref)` | 1 (Triton) | 2n · 4 = 201 MB | ≈ 0,45 ms |  |
| `ext.bias_gelu_forward` | 1 (của bạn) | 201 MB | ≈ 0,45 ms |  |
| `compile(op * 2)`, op đã đăng ký | 2 | 403 MB | ≈ 0,90 ms |  |

Dòng 2 và 3 nên gần bằng nhau: với phép từng phần tử, compile làm được đúng như bạn. Dòng 4 cho thấy giới hạn: compile không gộp được phép `* 2` vào trong kernel của bạn, vì với nó op là hộp kín; kernel tự viết đã ngăn compile gộp tiếp. Phần 4 của file thử `torch.compile(bias_gelu, fullgraph=True)` với bản `autograd.Function` dán qua pybind11; `fullgraph=True` biến graph break thành lỗi. Dự đoán của bài là có lỗi; hãy ghi lại thông báo bạn thấy.

**Công thức** (lợi ích của kernel tự viết so với compile, với b\_x là byte mà mỗi cách đọc ghi):

```latex
\text{lợi} \approx \frac{b_{\text{compile}}}{b_{\text{tự viết}}}, \quad \text{thường} \approx 1 \text{ với phép từng phần tử; chỉ} > 1 \text{ khi bạn gộp được thứ compile không gộp}
```

**Code** (phần đăng ký trong `bias_gelu_demo.py`):

```cpp
// thêm vào CPP_SRC
TORCH_LIBRARY(cu15, m) {
  m.def("bias_gelu(Tensor x, Tensor b) -> Tensor");
  m.def("bias_gelu_backward(Tensor gy, Tensor x, Tensor b) -> Tensor");
}
TORCH_LIBRARY_IMPL(cu15, CUDA, m) {
  m.impl("bias_gelu", &bias_gelu_forward);
  m.impl("bias_gelu_backward", &bias_gelu_backward);
}
```

```python
@torch.library.register_fake("cu15::bias_gelu")
def _(x, b):
    return torch.empty_like(x)                     # chỉ báo hình dạng/dtype, không tính gì

@torch.library.register_fake("cu15::bias_gelu_backward")
def _(gy, x, b):
    return torch.empty_like(x)

def _setup_context(ctx, inputs, output):
    x, b = inputs
    ctx.save_for_backward(x, b)

def _backward(ctx, gy):
    x, b = ctx.saved_tensors
    gx = torch.ops.cu15.bias_gelu_backward(gy.contiguous(), x, b)
    return gx, gx.reshape(-1, b.numel()).sum(0)

torch.library.register_autograd("cu15::bias_gelu", _backward, setup_context=_setup_context)

op_c = torch.compile(lambda x, b: torch.ops.cu15.bias_gelu(x, b) * 2, fullgraph=True)
```

Backward cũng gọi một op đã đăng ký (`bias_gelu_backward`), không gọi `ext.` qua pybind11: tài liệu `register_autograd` yêu cầu backward "traceable", không được đụng `data_ptr` trực tiếp. `TORCH_LIBRARY` và `PYBIND11_MODULE` sống chung một file `.so` được, giống `test/cpp_extensions/torch_library.cu` trong mã nguồn PyTorch: import module là op được đăng ký.

So với Triton (tuần 14): docstring của `torch.library.triton_op` ghi rằng `custom_op` bị compile coi là hộp kín, còn `triton_op` "làm phần cài đặt hiện ra" cho compile tối ưu tiếp. Kernel CUDA thì luôn là hộp kín. Đó là thêm một lý do để thử Triton trước.

**Khác CPU ở đâu:** trên CPU, Inductor sinh mã C++ có OpenMP và vector hoá thay cho Triton. Op của bạn đăng ký cho khoá `CUDA` thôi, nên gọi trên tensor CPU sẽ báo không có bản cài cho CPU; muốn chạy cả hai thì thêm `TORCH_LIBRARY_IMPL(cu15, CPU, m)`.

**Liên hệ AI:** cùng chuỗi ba bước (schema, bản thật, bản giả) là cách các thư viện suy luận đưa kernel attention, kernel lượng tử hoá viết tay vào model mà vẫn bật được `torch.compile`. Hướng dẫn chính thức: [Custom C++ and CUDA Operators](https://docs.pytorch.org/tutorials/advanced/cpp_custom_ops.html), trong đó có cả cách viết trong `setup.py`.

### 7. Trên Mac M3: kernel Metal với mx.fast.metal\_kernel

**Vì sao cần:** Mac không có CUDA. MLX (thư viện mảng của Apple) cho viết kernel Metal ngay trong Python, cùng tinh thần `load_inline`: bạn đưa thân hàm dưới dạng chuỗi, MLX sinh chữ ký, biên dịch lúc chạy, và nối nó vào hệ đạo hàm của MLX.

**Trực giác:** bảng đối chiếu với phần CUDA ở trên. Mọi dòng bên phải lấy từ [tài liệu Custom Metal Kernels](https://ml-explore.github.io/mlx/build/html/dev/custom_metal_kernels.html) và mã nguồn `python/src/fast.cpp` của MLX.

| Việc | PyTorch + CUDA | MLX + Metal |
| --- | --- | --- |
| Biên dịch kernel | `load_inline(cuda_sources=...)`, nvcc | `mx.fast.metal_kernel(name, input_names, output_names, source)` |
| Bạn viết | Cả hàm `__global__` | Chỉ thân hàm; chữ ký tự sinh |
| Chỉ số luồng | `blockIdx.x * blockDim.x + threadIdx.x` | `thread_position_in_grid.x` |
| `grid` nghĩa là | Số block | Tổng số luồng (`dispatchThreads`) |
| Hình của đầu vào | Tự truyền n, H | Viết `b_shape` trong mã là MLX tự thêm |
| Liền nhau | `TORCH_CHECK(is_contiguous())` | `ensure_row_contiguous=True` mặc định: tự chép nếu cần |
| Kiểu dữ liệu | `AT_DISPATCH_FLOATING_TYPES` | `template=[("T", mx.float32)]` |
| Backward | `autograd.Function` | `@mx.custom_function` + `.vjp` |
| Đo giờ | `torch.cuda.Event`, đồng bộ | `mx.eval(...)` vì MLX tính lười |

**Ví dụ tính tay:**

1. Số luồng. x (16.384, 1.536) có 25.165.824 phần tử, `grid=(x.size, 1, 1)`, `threadgroup=(256, 1, 1)`: MLX khởi chạy đúng 25.165.824 luồng chia thành nhóm 256. Ở CUDA bạn phải tự tính 98.304 block.
2. Metal không có sẵn `erf` như thư viện toán CUDA (MLX tự cài `erf` trong `mlx/backend/metal/kernels/erf.h`). Bản Mac dùng GELU xấp xỉ tanh, giống `mlx.nn.gelu_approx`. Tài liệu MLX ghi sai số tuyệt đối dưới 0,0005 trên \[−6, 6\]; numpy cho sai số tối đa 4,7·10^−4 trên 1.201 điểm. Vì vậy bản Mac so với `nn.gelu_approx`, không so với GELU chính xác.
3. Băng thông. Theo thông số của Apple, chip M3 bản thường có băng thông bộ nhớ hợp nhất 100 GB/s. Bản gộp đọc ghi 2n · 4 = 201 MB, dự đoán khoảng 2 ms; bản tách khoảng 4 ms. Tỷ lệ giống hệt PC: cùng một roofline, chỉ khác trần.

**Công thức** (GELU xấp xỉ tanh và đạo hàm, với u = √(2/π)·(z + 0,044715 z³)):

```latex
\mathrm{GELU}_{\tanh}(z) = \tfrac12 z\,(1 + \tanh u), \qquad \mathrm{GELU}_{\tanh}'(z) = \tfrac12 (1 + \tanh u) + \tfrac12 z\,(1 - \tanh^2 u)\,\sqrt{2/\pi}\,(1 + 3 \cdot 0{,}044715\, z^2)
```

Đạo hàm này đã kiểm bằng sai phân trong numpy: lệch tối đa 3,5·10^−10 trên \[−4, 4\].

**Code** (`mlx_bias_gelu_demo.py`, phần kernel và đạo hàm):

```python
import mlx.core as mx
import mlx.nn as nn

FWD_SRC = """
    uint i = thread_position_in_grid.x;          // grid tính bằng SỐ LUỒNG, không phải số block
    uint H = b_shape[0];                         // b_shape được MLX tự thêm vì ta dùng nó
    T z = x[i] + b[i % H];
    T u = T(0.7978845608028654) * (z + T(0.044715) * z * z * z);
    y[i] = T(0.5) * z * (T(1) + metal::tanh(u));
"""
BWD_SRC = """
    uint i = thread_position_in_grid.x;
    uint H = b_shape[0];
    T z = x[i] + b[i % H];
    T u = T(0.7978845608028654) * (z + T(0.044715) * z * z * z);
    T t = metal::tanh(u);
    T du = T(0.7978845608028654) * (T(1) + T(3) * T(0.044715) * z * z);
    gx[i] = gy[i] * (T(0.5) * (T(1) + t) + T(0.5) * z * (T(1) - t * t) * du);
"""

# tạo kernel MỘT lần rồi dùng lại (mỗi lần tạo là một thư viện Metal mới)
fwd_kernel = mx.fast.metal_kernel(name="bias_gelu_fwd", input_names=["x", "b"],
                                  output_names=["y"], source=FWD_SRC)
bwd_kernel = mx.fast.metal_kernel(name="bias_gelu_bwd", input_names=["gy", "x", "b"],
                                  output_names=["gx"], source=BWD_SRC)

@mx.custom_function
def bias_gelu(x, b):
    return fwd_kernel(inputs=[x, b], template=[("T", x.dtype)],
                      grid=(x.size, 1, 1), threadgroup=(256, 1, 1),
                      output_shapes=[x.shape], output_dtypes=[x.dtype])[0]

@bias_gelu.vjp
def bias_gelu_vjp(primals, cotangent, output):     # vai trò như backward của autograd.Function
    x, b = primals
    gx = bwd_kernel(inputs=[cotangent, x, b], template=[("T", x.dtype)],
                    grid=(x.size, 1, 1), threadgroup=(256, 1, 1),
                    output_shapes=[x.shape], output_dtypes=[x.dtype])[0]
    return gx, gx.reshape(-1, b.shape[0]).sum(axis=0)

# kiểm: mx.grad(lambda x, b: (bias_gelu(x, b) * w).sum(), argnums=(0, 1)) so với nn.gelu_approx
```

Kernel không có `if (i < n)`: `dispatchThreads` khởi chạy đúng `x.size` luồng, không làm tròn lên bội của 256 như grid CUDA. Truyền `verbose=True` khi gọi kernel để xem chữ ký MLX đã sinh. Tài liệu MLX cảnh báo mỗi lần gọi `metal_kernel(...)` là một thư viện Metal mới, nên tạo kernel một lần ở ngoài hàm.

**Khác CPU ở đâu:** trên M3, CPU và GPU dùng chung một bộ nhớ, không có bước chép qua PCIe như tuần 11. Nhưng MLX lười: `bias_gelu(x, b)` chỉ ghi phép tính vào đồ thị, `mx.eval(y)` mới chạy. Đo giờ mà quên `mx.eval` thì bạn đo thời gian dựng đồ thị, nhanh đến vô lý. Đó là cùng bài học với `torch.cuda.synchronize()` của PyTorch.

**Liên hệ AI:** `mx.compile` của MLX cũng gộp các phép từng phần tử, giống `torch.compile`; file demo đo cả ba (tách, `mx.compile`, kernel Metal). Bậc thang ở mục 1 áp dụng y nguyên trên Mac: thử `mx.compile` trước, viết Metal sau.

### 8. Ghép lại: ba file đầy đủ

`bias_gelu_demo.py` (PC, RTX 5060). Cần torch có CUDA 12.8 trở lên, `nvcc` cùng bản, `pip install ninja`. Chạy `python bias_gelu_demo.py`; lần đầu chờ biên dịch.

```python
# bias_gelu_demo.py — kernel CUDA tự viết y = GELU(x + b) nạp vào PyTorch bằng load_inline
# Chạy trên PC (RTX 5060, sm_120): python bias_gelu_demo.py
# Cần: torch bản CUDA 12.8 trở lên, nvcc cùng bản CUDA với torch, ninja (pip install ninja).
import os
import torch
import torch.nn.functional as F
from torch.utils.cpp_extension import load_inline

os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "12.0")   # chỉ biên dịch cho sm_120: nhanh hơn, file nhỏ hơn

# ---------------------------------------------------------------- phần C++ (.cpp): khai báo + đăng ký op
CPP_SRC = r"""
torch::Tensor bias_gelu_forward(torch::Tensor x, torch::Tensor b);
torch::Tensor bias_gelu_backward(torch::Tensor gy, torch::Tensor x, torch::Tensor b);

// Đường 2 (mục 6): đăng ký thành op của PyTorch để torch.compile nhìn thấy.
TORCH_LIBRARY(cu15, m) {
  m.def("bias_gelu(Tensor x, Tensor b) -> Tensor");
  m.def("bias_gelu_backward(Tensor gy, Tensor x, Tensor b) -> Tensor");
}
TORCH_LIBRARY_IMPL(cu15, CUDA, m) {
  m.impl("bias_gelu", &bias_gelu_forward);
  m.impl("bias_gelu_backward", &bias_gelu_backward);
}
"""

# ---------------------------------------------------------------- phần CUDA (.cu): kernel + hàm gọi kernel
CUDA_SRC = r"""
#include <c10/cuda/CUDAGuard.h>
#include <c10/cuda/CUDAStream.h>
#include <c10/cuda/CUDAException.h>

template <typename T>
__device__ __forceinline__ T gelu_f(T z) {                 // GELU chính xác, giống F.gelu mặc định
  const T k = T(0.70710678118654752440);                   // 1/sqrt(2)
  return T(0.5) * z * (T(1) + erf(z * k));
}
template <typename T>
__device__ __forceinline__ T gelu_grad(T z) {              // GELU'(z) = Phi(z) + z * phi(z)
  const T k = T(0.70710678118654752440);
  const T c = T(0.39894228040143267794);                   // 1/sqrt(2*pi)
  return T(0.5) * (T(1) + erf(z * k)) + z * c * exp(T(-0.5) * z * z);
}

template <typename T>
__global__ void bias_gelu_fwd_kernel(const T* __restrict__ x, const T* __restrict__ b,
                                     T* __restrict__ y, int64_t n, int64_t H) {
  int64_t i = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
  if (i < n) y[i] = gelu_f(x[i] + b[i % H]);               // x liền nhau: cột của phần tử i là i % H
}

template <typename T>
__global__ void bias_gelu_bwd_kernel(const T* __restrict__ gy, const T* __restrict__ x,
                                     const T* __restrict__ b, T* __restrict__ gx,
                                     int64_t n, int64_t H) {
  int64_t i = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
  if (i < n) gx[i] = gy[i] * gelu_grad(x[i] + b[i % H]);   // tính lại z = x + b, không cần lưu z
}

static void check_inputs(const torch::Tensor& x, const torch::Tensor& b) {
  TORCH_CHECK(x.is_cuda() && b.is_cuda(), "x va b phai nam tren GPU");
  TORCH_CHECK(x.device() == b.device(), "x va b phai cung mot GPU");
  TORCH_CHECK(x.is_contiguous() && b.is_contiguous(), "x va b phai lien nhau (goi .contiguous())");
  TORCH_CHECK(x.scalar_type() == b.scalar_type(), "x va b phai cung dtype");
  TORCH_CHECK(b.dim() == 1 && x.dim() >= 1 && x.size(-1) == b.size(0),
              "b phai la vector co do dai bang chieu cuoi cua x");
}

torch::Tensor bias_gelu_forward(torch::Tensor x, torch::Tensor b) {
  check_inputs(x, b);
  const c10::cuda::OptionalCUDAGuard guard(x.device());    // chạy trên đúng GPU chứa x
  auto y = torch::empty_like(x);
  const int64_t n = x.numel(), H = b.numel();
  if (n == 0) return y;
  const int threads = 256;
  const int64_t blocks = (n + threads - 1) / threads;
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream(); // stream PyTorch đang dùng, không phải stream 0
  AT_DISPATCH_FLOATING_TYPES(x.scalar_type(), "bias_gelu_forward", [&] {
    bias_gelu_fwd_kernel<scalar_t><<<blocks, threads, 0, stream>>>(
        x.data_ptr<scalar_t>(), b.data_ptr<scalar_t>(), y.data_ptr<scalar_t>(), n, H);
  });
  C10_CUDA_KERNEL_LAUNCH_CHECK();                          // giống CUDA_CHECK_LAUNCH() của cuda_check.h
  return y;
}

torch::Tensor bias_gelu_backward(torch::Tensor gy, torch::Tensor x, torch::Tensor b) {
  check_inputs(x, b);
  TORCH_CHECK(gy.sizes() == x.sizes() && gy.scalar_type() == x.scalar_type(), "gy phai giong x");
  TORCH_CHECK(gy.is_contiguous() && gy.device() == x.device(), "gy phai lien nhau, cung GPU");
  const c10::cuda::OptionalCUDAGuard guard(x.device());
  auto gx = torch::empty_like(x);
  const int64_t n = x.numel(), H = b.numel();
  if (n == 0) return gx;
  const int threads = 256;
  const int64_t blocks = (n + threads - 1) / threads;
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  AT_DISPATCH_FLOATING_TYPES(x.scalar_type(), "bias_gelu_backward", [&] {
    bias_gelu_bwd_kernel<scalar_t><<<blocks, threads, 0, stream>>>(
        gy.data_ptr<scalar_t>(), x.data_ptr<scalar_t>(), b.data_ptr<scalar_t>(),
        gx.data_ptr<scalar_t>(), n, H);
  });
  C10_CUDA_KERNEL_LAUNCH_CHECK();
  return gx;
}
"""

ext = load_inline(
    name="cu15_bias_gelu",
    cpp_sources=CPP_SRC,
    cuda_sources=CUDA_SRC,
    functions=["bias_gelu_forward", "bias_gelu_backward"],   # đường 1: tự sinh PYBIND11_MODULE
    extra_cuda_cflags=["-O3", "-lineinfo"],                  # -lineinfo: ncu chỉ được tới dòng code
    verbose=True,
)


# ---------------------------------------------------------------- đường 1: autograd.Function
class BiasGELU(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, b):
        ctx.save_for_backward(x, b)                # lưu x (không lưu z = x + b), backward tính lại z
        return ext.bias_gelu_forward(x, b)

    @staticmethod
    def backward(ctx, gy):
        x, b = ctx.saved_tensors
        gx = ext.bias_gelu_backward(gy.contiguous(), x, b)   # gy có thể không liền nhau
        gb = gx.reshape(-1, b.numel()).sum(0) if ctx.needs_input_grad[1] else None
        return gx, gb                              # một gradient cho mỗi đầu vào của forward


bias_gelu = BiasGELU.apply


def ref(x, b):
    return F.gelu(x + b)                           # 2 kernel: add rồi gelu


# ---------------------------------------------------------------- đường 2: op đã đăng ký + fake + autograd
@torch.library.register_fake("cu15::bias_gelu")
def _(x, b):
    return torch.empty_like(x)                     # chỉ báo hình dạng/dtype, không tính gì


@torch.library.register_fake("cu15::bias_gelu_backward")
def _(gy, x, b):
    return torch.empty_like(x)


def _setup_context(ctx, inputs, output):
    x, b = inputs
    ctx.save_for_backward(x, b)


def _backward(ctx, gy):
    x, b = ctx.saved_tensors
    gx = torch.ops.cu15.bias_gelu_backward(gy.contiguous(), x, b)
    return gx, gx.reshape(-1, b.numel()).sum(0)


torch.library.register_autograd("cu15::bias_gelu", _backward, setup_context=_setup_context)


def timeit(fn, *args, iters=50):
    for _ in range(5):                             # warmup (torch.compile biên dịch ở lần đầu)
        fn(*args)
    s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    s.record()
    for _ in range(iters):
        fn(*args)
    e.record()
    e.synchronize()                                # chờ GPU xong rồi mới đọc giờ
    return s.elapsed_time(e) / iters               # ms mỗi lần


if __name__ == "__main__":
    torch.manual_seed(0)
    dev = "cuda"

    # 1) đúng chưa: so với PyTorch, cả forward lẫn backward (fp32)
    x = torch.randn(4, 256, 1536, device=dev, requires_grad=True)
    b = torch.randn(1536, device=dev, requires_grad=True)
    y1, y2 = bias_gelu(x, b), ref(x, b)
    g = torch.randn_like(y1)
    gx1, gb1 = torch.autograd.grad(y1, (x, b), g)
    gx2, gb2 = torch.autograd.grad(y2, (x, b), g)
    print("max|y-ref|  ", (y1 - y2).abs().max().item())
    print("max|gx-ref| ", (gx1 - gx2).abs().max().item())
    print("max|gb-ref| ", (gb1 - gb2).abs().max().item())

    # 2) gradcheck: so backward với sai phân hữu hạn, BẮT BUỘC float64
    xd = torch.randn(3, 5, 8, device=dev, dtype=torch.float64, requires_grad=True)
    bd = torch.randn(8, device=dev, dtype=torch.float64, requires_grad=True)
    print("gradcheck autograd.Function:", torch.autograd.gradcheck(bias_gelu, (xd, bd)))
    print("gradcheck op cu15::bias_gelu:", torch.autograd.gradcheck(torch.ops.cu15.bias_gelu, (xd, bd)))

    # 3) opcheck: đăng ký op có khớp không (schema, fake, autograd); KHÔNG kiểm toán học của gradient
    torch.library.opcheck(torch.ops.cu15.bias_gelu.default, (xd, bd))
    print("opcheck: ok")

    # 4) thí nghiệm: torch.compile có "nhìn xuyên" được hàm pybind11 không?
    try:
        torch.compile(bias_gelu, fullgraph=True)(x, b)
        print("compile(autograd.Function) fullgraph: chay duoc")
    except Exception as err:                       # dự đoán: lỗi, vì Dynamo không trace được hàm C++ qua pybind11
        print("compile(autograd.Function) fullgraph: LOI ->", type(err).__name__)

    # 5) so tốc độ forward trên tensor ẩn FFN của tuần 10: (64*256, 1536) fp32
    xb = torch.randn(64 * 256, 1536, device=dev)
    bb = torch.randn(1536, device=dev)
    n = xb.numel()
    ref_c = torch.compile(ref)
    op_c = torch.compile(lambda x, b: torch.ops.cu15.bias_gelu(x, b) * 2, fullgraph=True)  # fullgraph: graph break thì báo lỗi
    with torch.no_grad():
        for name, fn, nbytes in [
            ("eager x+b, gelu", ref, 4 * n * 4),
            ("torch.compile(ref)", ref_c, 2 * n * 4),
            ("ext.bias_gelu_forward", ext.bias_gelu_forward, 2 * n * 4),
            ("compile(op*2) fullgraph", op_c, 4 * n * 4),
        ]:
            ms = timeit(fn, xb, bb)
            print(f"{name:26s} {ms:6.3f} ms  ~{nbytes / ms / 1e6:6.1f} GB/s hieu dung")
```

`gelu_check_demo.py` (chạy được ở mọi máy có numpy, đã chạy trong sandbox):

```python
# gelu_check_demo.py — kiểm công thức GELU' và lý do gradcheck cần float64, chỉ dùng numpy
import math
import numpy as np

erf = np.vectorize(math.erf)


def gelu(z):
    return 0.5 * z * (1 + erf(z / math.sqrt(2)))


def gelu_grad(z):                                   # Phi(z) + z * phi(z)
    return 0.5 * (1 + erf(z / math.sqrt(2))) + z * np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)


for z in [-1.0, 0.0, 0.5, 1.0, 2.0]:
    print(f"z={z:5.2f}  gelu={gelu(np.float64(z)):8.4f}  gelu'={gelu_grad(np.float64(z)):8.4f}")

# sai phân trung tâm như gradcheck (eps = 1e-6), tính trong float64 và float32
z = np.linspace(-3, 3, 13)
for dt in [np.float64, np.float32]:
    zz, eps = z.astype(dt), dt(1e-6)
    fd = (gelu(zz + eps).astype(dt) - gelu(zz - eps).astype(dt)) / (2 * eps)
    err = np.abs(fd - gelu_grad(z)).max()
    print(f"{dt.__name__}: max |sai phan - GELU'| = {err:.2e}  (gradcheck cho phep atol 1e-5 + rtol 1e-3*|g|)")

# gradient của b = tổng gx theo mọi hàng: kiểm trên x (2, 3), b (3,)
rng = np.random.default_rng(0)
x, b, gy = rng.normal(size=(2, 3)), rng.normal(size=3), rng.normal(size=(2, 3))
gx = gy * gelu_grad(x + b)
gb = gx.reshape(-1, 3).sum(0)
h = 1e-6
gb_fd = np.array([((gy * gelu(x + b + h * np.eye(3)[j])).sum() - (gy * gelu(x + b - h * np.eye(3)[j])).sum()) / (2 * h)
                  for j in range(3)])
print("gb =", np.round(gb, 6), " sai phan =", np.round(gb_fd, 6))

# cách chỉ số i % H chọn đúng cột: x (2, 3) liền nhau
H = 3
print("i -> (hang, cot, b[i % H]):", [(i, i // H, i % H) for i in range(6)])
```

Kết quả thật trong sandbox:

```text
z=-1.00  gelu= -0.1587  gelu'= -0.0833
z= 0.00  gelu=  0.0000  gelu'=  0.5000
z= 0.50  gelu=  0.3457  gelu'=  0.8675
z= 1.00  gelu=  0.8413  gelu'=  1.0833
z= 2.00  gelu=  1.9545  gelu'=  1.0852
float64: max |sai phan - GELU'| = 1.11e-10  (gradcheck cho phep atol 1e-5 + rtol 1e-3*|g|)
float32: max |sai phan - GELU'| = 8.39e-02  (gradcheck cho phep atol 1e-5 + rtol 1e-3*|g|)
gb = [-4.0532   -0.816614 -0.277186]  sai phan = [-4.0532   -0.816614 -0.277186]
i -> (hang, cot, b[i % H]): [(0, 0, 0), (1, 0, 1), (2, 0, 2), (3, 1, 0), (4, 1, 1), (5, 1, 2)]
```

`mlx_bias_gelu_demo.py` (Mac M3, `pip install mlx`; chưa chạy, mới kiểm cú pháp). Phần kernel và `vjp` đã in ở mục 7; phần còn lại của file:

```python
# mlx_bias_gelu_demo.py — cùng phép y = GELU(x + b) nhưng là kernel Metal trên Mac M3, qua MLX
# Chạy: pip install mlx ; python mlx_bias_gelu_demo.py
# Metal không có sẵn erf như CUDA, nên ở đây dùng GELU xấp xỉ tanh (giống mlx.nn.gelu_approx).
import time
import mlx.core as mx
import mlx.nn as nn

# ... FWD_SRC, BWD_SRC, fwd_kernel, bwd_kernel, bias_gelu, bias_gelu_vjp: y như mục 7 ...


def ref(x, b):
    return nn.gelu_approx(x + b)


if __name__ == "__main__":
    mx.random.seed(0)
    x = mx.random.normal((4, 256, 1536))
    b = mx.random.normal((1536,))
    w = mx.random.normal(x.shape)
    print("max|y-ref| ", mx.abs(bias_gelu(x, b) - ref(x, b)).max().item())

    loss1 = lambda x, b: (bias_gelu(x, b) * w).sum()
    loss2 = lambda x, b: (ref(x, b) * w).sum()
    gx1, gb1 = mx.grad(loss1, argnums=(0, 1))(x, b)
    gx2, gb2 = mx.grad(loss2, argnums=(0, 1))(x, b)
    print("max|gx-ref|", mx.abs(gx1 - gx2).max().item())
    print("max|gb-ref|", (mx.abs(gb1 - gb2).max() / mx.abs(gb2).max()).item(), "(sai so tuong doi)")

    # đo: MLX lười (lazy), phải mx.eval mới thật sự chạy; không eval thì chỉ đo thời gian dựng đồ thị
    xb, bb = mx.random.normal((64 * 256, 1536)), mx.random.normal((1536,))
    ref_c = mx.compile(ref)                        # mx.compile cũng gộp được các phép từng phần tử
    for name, fn in [("mlx x+b, gelu_approx", ref), ("mx.compile(ref)", ref_c), ("metal_kernel", bias_gelu)]:
        for _ in range(5):
            mx.eval(fn(xb, bb))
        t0 = time.perf_counter()
        for _ in range(20):
            mx.eval(fn(xb, bb))
        ms = (time.perf_counter() - t0) / 20 * 1e3
        print(f"{name:22s} {ms:6.2f} ms  ~{2 * xb.size * 4 / ms / 1e6:5.1f} GB/s (tinh theo 2n*4 byte)")
```

Điều cần ghi lại khi chạy trên PC, để Bài giảng 2 và Lab 7 dùng: ba sai số tối đa của phần 1 (kỳ vọng cỡ 1e-6), hai dòng `gradcheck` (phải là `True`), dòng thí nghiệm `fullgraph`, và bốn dòng tốc độ của phần 5 điền vào bảng ở mục 6.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế |
| --- | --- |
| Kernel tự viết luôn nhanh hơn PyTorch | Với phép từng phần tử, `torch.compile` gộp được y như bạn; mốc so sánh đúng là bản compile, không phải bản eager |
| Gộp bias + GELU thì cả forward lẫn backward nhanh gấp đôi | Forward 4n còn 2n; backward vẫn 4n nếu phép tổng cho gb còn là kernel riêng |
| `nn.Linear` rồi GELU tốn một kernel cộng bias riêng | Bias 1 chiều thường được cộng trong epilogue cuBLASLt ngay trong GEMM |
| Gọi `ext.forward(x)` là autograd tự tính gradient | Hàm pybind11 là hộp đen; phải bọc trong `autograd.Function` hoặc `register_autograd` |
| `gradcheck` chạy với float32 cũng được | Sai phân với eps 1e-6 trong float32 lệch cỡ 0,03 đến 0,08, gấp hàng nghìn lần atol; luôn dùng float64 |
| `opcheck` đạt nghĩa là gradient đúng | `opcheck` chỉ kiểm việc đăng ký (schema, fake, autograd); toán học thì phải `gradcheck` |
| gy trong backward luôn liền nhau | Stride của gradient không được bảo đảm; gọi `gy.contiguous()` trước khi đưa cho kernel |
| Chạy kernel trên stream 0 là an toàn | Phải dùng `c10::cuda::getCurrentCUDAStream()`, nếu không sẽ chạy lệch với các stream mà PyTorch đang dùng |
| `C10_CUDA_KERNEL_LAUNCH_CHECK()` bắt mọi lỗi của kernel | Nó chỉ bắt lỗi khởi chạy; lỗi lúc chạy hiện ra ở lần đồng bộ sau, dùng `CUDA_LAUNCH_BLOCKING=1` để tìm |
| `torch.compile` gộp tiếp được qua kernel CUDA của mình | Op CUDA là hộp kín với compile; nó chỉ không bị graph break khi đã có schema và bản fake |
| `load_inline` biên dịch lại mỗi lần chạy script | Nó ghi mã vào thư mục build trong cache; chuỗi mã không đổi thì `ninja` không build lại, chỉ nạp `.so` có sẵn |
| MLX `grid` giống grid CUDA | `grid` của MLX là tổng số luồng (`dispatchThreads`), không phải số block |
| Đo kernel MLX bằng `time.perf_counter()` quanh lời gọi là đủ | MLX tính lười; phải `mx.eval(...)` trong vùng đo |

## Bài giảng 2 — Profiling: Nsight Systems, Nsight Compute, torch.profiler, đọc timeline, giới hạn bởi CPU hay GPU, CUDA Graphs

Mục tiêu: cuối bài bạn đo đúng thời gian một bước train, chụp được timeline của bước đó bằng torch.profiler và Nsight Systems, chỉ ra GPU đang rảnh ở đâu và vì sao, rồi chọn đúng cách chữa: tăng batch, gộp kernel, bỏ đồng bộ thừa, sửa DataLoader, hay dùng CUDA Graphs. Lab 8 áp dụng nguyên quy trình này cho một bước train của GPT tuần 10.

Bài này không dạy lại `ncu`, metric và roofline (tuần 12 mục 7, tuần 13 Lab 4), cũng không dạy lại `bench.py`, MFU và vòng train (AI tuần 11). Ở đây ta học cách nhìn **cả bước**, rồi mới khoanh vào một kernel để đưa cho `ncu`.

Ghi chú về code: bảy file có hậu tố `_demo` (gom ở mục 8). Ba file python thuần đã chạy thật trong sandbox: `sim_timeline_demo.py`, `pcie_bw_demo.py`, `profiler_schedule_demo.py`. Bốn file cần torch hoặc mlx (`profile_step_demo.py`, `h2d_bw_demo.py`, `cuda_graph_demo.py`, `mlx_profile_demo.py`) mới kiểm bằng `py_compile`, **chưa chạy**: sandbox không có GPU, không có torch, không có Mac. Tên API đã đối chiếu với mã nguồn PyTorch (commit 6165191, 05/11/2026) và MLX (commit c69303b, 02/11/2026). Tuỳ chọn của `nsys` lấy từ [Nsight Systems User Guide](https://docs.nvidia.com/nsight-systems/UserGuide) và [Post-Collection Analysis Guide](https://docs.nvidia.com/nsight-systems/AnalysisGuide/); của `ncu` lấy từ [Nsight Compute CLI](https://docs.nvidia.com/nsight-compute/NsightComputeCli/index.html). Trang docs.nvidia.com/nsight-systems/UserGuide/index.html và trang CUDA semantics trên docs.pytorch.org bị chặn khi mở; trang CUDA semantics được đọc từ mã nguồn (docs/source/notes/cuda.md). Mọi số thời gian trong bài là **dự đoán** hoặc **giả định**, ghi rõ ở từng chỗ; bạn điền số thật trên RTX 5060.

Ký hiệu: K = số kernel trong một bước, c = thời gian CPU cần để xếp một kernel vào hàng đợi (gồm Python, dispatcher của PyTorch, driver CUDA), g = thời gian GPU chạy một kernel. GPT tuần 10: N = 13.884.672 tham số, T = 256, FLOP mỗi token 6N + 12LTd ≈ 90,4 triệu (AI tuần 11, mục 9).

### 1. Đo thời gian đúng cách

**Vì sao cần:** mọi quyết định tối ưu dựa trên một con số ms/bước. Đo sai thì bạn có thể "tăng tốc 20 lần" mà thật ra chẳng nhanh hơn chút nào, hoặc vứt đi một tối ưu tốt.

**Trực giác:** CPU và GPU giống người bồi bàn và nhà bếp. Bồi bàn (CPU, chạy Python) ghi món vào phiếu rồi dán lên bảng (hàng đợi của stream, tuần 11 mục 8), không đứng chờ món chín. Lệnh `y = model(x)` trả về khi phiếu đã dán, không phải khi bếp nấu xong. Theo trang CUDA semantics: "By default, GPU operations are asynchronous… the operations are *enqueued* to the particular device, but not necessarily executed until later." Vì vậy `time.perf_counter()` đặt quanh một đoạn code GPU chỉ đo thời gian **dán phiếu**.

Ba cách lấy giờ đúng:

1. `torch.cuda.synchronize()` trước khi đọc đồng hồ: CPU đứng chờ đến khi mọi việc trên GPU xong. Đơn giản, đo được cả phần CPU lẫn GPU, là cách `bench.py` dùng.
2. `torch.cuda.Event(enable_timing=True)`: cắm hai mốc **vào hàng đợi của GPU**, `record()` trước và sau, rồi `elapsed_time()` cho số ms giữa hai mốc theo đồng hồ của GPU. Phải `synchronize()` (của event hoặc của cả GPU) trước khi đọc, như ví dụ trong docs: "Wait for the events to be recorded!"
3. Bỏ qua mấy bước đầu (**warmup**). Bước đầu tiên làm thêm nhiều việc chỉ xảy ra một lần: khởi tạo cuBLAS, bộ cấp phát có cache gọi `cudaMalloc` thật, torch.compile biên dịch (AI tuần 11 đã đo: bước đầu có thể mất chục giây).

**Ví dụ tính tay** (mục 1 của `sim_timeline_demo.py`, số giả định): một bước có K = 500 kernel, mỗi kernel GPU chạy g = 190 µs, CPU xếp mỗi kernel mất c = 8 µs.

1. CPU xếp xong cả 500 kernel sau 500 × 8 µs = 4 ms.
2. GPU cần 500 × 190 µs = 95 ms.
3. Không `synchronize`: đồng hồ đọc 4 ms. Có `synchronize`: 95 ms. Sai **24 lần**, và cái sai này không hiện lỗi nào.
4. Nếu trong vòng lặp có một lệnh ngầm đồng bộ (ví dụ `loss.item()` để in loss), số "sai" lại gần đúng một cách tình cờ. Đó là lý do người mới thấy kết quả đo nhảy lung tung khi thêm hay bỏ một dòng `print`.

Output thật của mục 1:

```text
B lon (GPU 190 us/kernel)              CPU xep xong    4.00 ms | GPU xong   95.01 ms | GPU ban 100.0%
   khong sync: dong ho doc 4.00 ms; co sync: 95.01 ms -> sai 24 lan
```

**Công thức** (thời gian một bước khi CPU xếp việc liên tục, không có đồng bộ giữa chừng):

```latex
t_{\text{bước}} \approx \max\Big(K\,c,\ \sum_{i=1}^{K} g_i\Big), \qquad t_{\text{perf\_counter, không sync}} \approx K\,c
```

Hệ quả hữu ích: tỉ số t(không sync) / t(có sync) là một phép thử nhanh. Gần 1 thì CPU là phần chậm; nhỏ hơn 1 nhiều thì GPU là phần chậm (mục 5).

**Code** (mode `time` của `profile_step_demo.py`; đặt cạnh `model.py` tuần 10):

```python
for _ in range(10):                            # warmup: cuBLAS, bo cap phat, compile (neu bat)
    train_step()
torch.cuda.synchronize()

t0 = time.perf_counter()                       # SAI: chi do thoi gian CPU xep viec
for _ in range(20):
    train_step()
t_sai = (time.perf_counter() - t0) / 20
torch.cuda.synchronize()

t0 = time.perf_counter()                       # DUNG cach 1: synchronize truoc khi doc dong ho
for _ in range(20):
    train_step()
torch.cuda.synchronize()
t_dung = (time.perf_counter() - t0) / 20

s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
s.record()                                     # DUNG cach 2: cudaEvent ghi moc tren stream GPU
for _ in range(20):
    train_step()
e.record()
e.synchronize()
t_event = s.elapsed_time(e) / 20 / 1e3
```

Đo 20 bước liền rồi chia là cách gần với lúc train thật nhất. `bench.py` của AI tuần 11 sync sau từng bước để lấy trung vị; mỗi lần sync thêm một khoảng nhỏ (độ trễ của lệnh đồng bộ, và kernel đầu của bước sau phải chờ CPU xếp). Với bước 100 ms khoảng này không đáng kể; với phép đo dưới 1 ms thì nó có thể chiếm phần lớn con số.

**Khác CPU ở đâu:** trên Ryzen 5 4600G, `time.perf_counter()` quanh một hàm numpy là đúng vì hàm trả về khi đã tính xong. Trên GPU, hàm trả về khi việc mới **được giao**. Cùng một dòng code đo hai thứ khác nhau.

**Liên hệ AI:** mọi số tok/s và MFU ở AI tuần 11 đều dựa trên `sync()`. Nếu MFU vượt 100% hay tok/s vượt 38,4 × 10¹² / 90,4 × 10⁶ ≈ 425.000, việc đầu tiên là tìm chỗ thiếu `synchronize`.

### 2. torch.profiler: nhìn từng op của PyTorch

**Vì sao cần:** con số 95 ms/bước không nói 95 ms đó đi đâu. Muốn biết attention chiếm bao nhiêu, AdamW bao nhiêu, phải ghi lại từng op và từng kernel. torch.profiler có sẵn trong PyTorch, chạy được cả trên Windows lẫn Linux, không cần cài gì thêm, nên là công cụ đầu tiên nên dùng.

**Trực giác:** profiler gắn hai cái máy ghi. Một cái ghi phía CPU: mỗi op PyTorch (`aten::addmm`, `aten::layer_norm`…) bắt đầu và kết thúc lúc nào, trên luồng nào. Một cái ghi phía GPU (qua thư viện CUPTI của NVIDIA): mỗi kernel và mỗi lần chép bộ nhớ chạy lúc nào. Hai luồng ghi được nối với nhau, nên bạn thấy op nào ở CPU đã sinh ra kernel nào ở GPU. Ghi tốn chỗ và làm chậm chương trình, nên chỉ ghi vài bước, sau warmup. Đó là việc của `schedule`.

Bốn mảnh cần biết, tên lấy từ `torch/profiler/profiler.py`:

| Mảnh | Làm gì | Ghi chú |
| --- | --- | --- |
| `activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA]` | Ghi cả op CPU lẫn kernel GPU | Thiếu CUDA thì bảng không có cột thời gian GPU |
| `schedule(skip_first, wait, warmup, active, repeat)` | Mỗi lần `prof.step()` là một bước; schedule quyết định bước nào được ghi | `warmup=0` thì profiler in cảnh báo kết quả có thể lệch |
| `record_function("ten")` | Đặt một nhãn bao quanh một đoạn code | Hiện thành một khối có tên trong trace và một dòng trong bảng |
| `export_chrome_trace("trace.json")` | Ghi trace dạng JSON của Chrome | Đuôi `.gz` thì nén gzip; chỉ chu kỳ cuối của schedule được ghi |

`key_averages()` gộp mọi lần gọi cùng tên op thành một dòng; `.table(sort_by=..., row_limit=...)` in bảng. Khoá sắp xếp hay dùng: `cuda_time_total`, `self_cuda_time_total`, `cpu_time_total`, `self_cpu_time_total`, `count`. Trong mã nguồn hiện tại, chữ `cuda` trong khoá được tự đổi thành `device`, nên viết `device_time_total` cũng được. **Total** tính cả op con, **Self** chỉ tính phần của chính op đó: `aten::linear` có total lớn vì chứa `aten::addmm` bên trong, nhưng self gần 0.

**Ví dụ tính tay** (chạy thật bằng `profiler_schedule_demo.py`, chép đúng logic `schedule` của PyTorch). Với `schedule(skip_first=5, wait=1, warmup=2, active=3, repeat=1)`:

1. Bước 0 đến 4: bỏ qua (`skip_first=5`).
2. Bước 5: `wait`, không ghi.
3. Bước 6, 7: `warmup`, profiler đã bật nhưng bỏ kết quả. Lý do có pha này: lần bật đầu tiên tự nó tốn thời gian, làm méo bước đầu được ghi.
4. Bước 8, 9, 10: ghi. Sau bước 10 (RECORD\_AND\_SAVE) thì gọi `on_trace_ready` nếu bạn truyền vào.
5. Vì vậy vòng lặp phải chạy ít nhất 11 bước, và `prof.step()` phải nằm cuối mỗi bước. Quên `prof.step()` thì profiler tưởng cả vòng lặp là bước 0 và không ghi gì.

```text
{'wait': 1, 'warmup': 1, 'active': 3, 'repeat': 1}
   buoc ghi: [2, 3, 4] | goi on_trace_ready sau buoc: [4]
{'skip_first': 10, 'wait': 1, 'warmup': 2, 'active': 3, 'repeat': 1}
   buoc ghi: [13, 14, 15] | goi on_trace_ready sau buoc: [15]
{'wait': 1, 'warmup': 1, 'active': 2, 'repeat': 2}
   buoc ghi: [2, 3, 6, 7] | goi on_trace_ready sau buoc: [3, 7]
```

**Công thức** (số bước tối thiểu của vòng lặp để có đủ r chu kỳ ghi):

```latex
n_{\min} = \text{skip\_first} + r\,(\text{wait} + \text{warmup} + \text{active})
```

Với dòng thứ hai: 10 + 1 × (1 + 2 + 3) = 16 bước, đúng là bước cuối được ghi là bước 15.

**Code** (mode `torch` của `profile_step_demo.py`; `train_step` bọc bốn phần bằng `record_function`):

```python
def train_step():
    # record_function: ten hien trong torch.profiler; nvtx.range: ten hien trong nsys
    with record_function("0_batch"), nvtx.range("0_batch"):
        x, y = get_batch()
    with record_function("1_forward"), nvtx.range("1_forward"):
        with ctx:
            _, loss = run(x, y)
    with record_function("2_backward"), nvtx.range("2_backward"):
        loss.backward()
    with record_function("3_optimizer"), nvtx.range("3_optimizer"):
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
    return loss

with profile(
    activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA],
    schedule=schedule(skip_first=5, wait=1, warmup=2, active=3, repeat=1),
    record_shapes=True,
) as prof:
    for _ in range(12):                        # buoc 8, 9, 10 duoc ghi (xem profiler_schedule_demo.py)
        train_step()
        prof.step()                            # bao profiler: sang buoc moi
print(prof.key_averages().table(sort_by="cuda_time_total", row_limit=15))
print(prof.key_averages().table(sort_by="cpu_time_total", row_limit=10))
prof.export_chrome_trace("trace_buoc_train.json")   # mo bang ui.perfetto.dev hoac chrome://tracing
```

**Đọc bảng và trace.** Bảng sắp theo `cuda_time_total` trả lời "GPU tốn thời gian ở đâu": với GPT B = 64, dự đoán các dòng đầu là kernel GEMM (tên có `gemm`), rồi attention (`scaled_dot_product`, flash), rồi các kernel từng phần tử. Bảng sắp theo `cpu_time_total` trả lời "CPU tốn thời gian ở đâu". Cột `# of Calls` cho biết mỗi op gọi bao nhiêu lần trong 3 bước: chia cho 3 là số lần mỗi bước.

Trace thì mở bằng [Perfetto](https://ui.perfetto.dev) (kéo thả file JSON vào) hoặc gõ `chrome://tracing` trong Chrome. Trace có hai nhóm hàng: hàng của luồng Python ở trên (các khối `1_forward`, `aten::...` lồng nhau), hàng của GPU ở dưới (mỗi kernel một khối, nằm trên dòng của stream). Phím W/S để phóng to/thu nhỏ, A/D để sang trái/phải. Ba điều cần nhìn:

1. Hàng GPU có liền mạch không, hay có khoảng trắng? Khoảng trắng là lúc GPU rảnh.
2. Khối CPU của một op kết thúc trước hay sau khi kernel của nó bắt đầu? Nếu CPU luôn đi trước GPU một quãng dài, hàng đợi đang đầy: GPU là phần chậm. Nếu kernel bắt đầu gần như ngay khi CPU vừa launch, rồi xong rất nhanh và chờ, CPU là phần chậm.
3. Bấm một kernel, Perfetto vẽ mũi tên về op CPU đã launch nó. Đó là cách biết một kernel có chữ `gemm` trong tên đến từ lớp nào.

**Khác CPU ở đâu:** profiler của Python (`cProfile`) chỉ thấy hàm Python, đo thời gian theo một đồng hồ. Ở đây có **hai** đồng hồ chạy song song: CPU xếp việc và GPU làm việc. Một op có thể tốn 10 µs ở CPU và 3 ms ở GPU, hoặc ngược lại; chỉ trace hai hàng mới cho thấy hai thứ đó chồng lên nhau ra sao.

**Liên hệ AI:** bảng `key_averages` là cách nhanh nhất để kiểm một tối ưu ở AI tuần 11 có thật sự diễn ra không. Bật `--compile` mà vẫn thấy hàng trăm lần `aten::gelu`, `aten::add` thì compile đã bị graph break. Bật SDPA mà vẫn thấy `aten::softmax` với hình T × T trong cột Input Shapes (cần `record_shapes=True`) thì attention vẫn chạy đường cũ.

### 3. Nsight Systems: timeline của cả chương trình

**Vì sao cần:** torch.profiler chỉ thấy những gì PyTorch biết. Nó không thấy luồng worker của DataLoader đang đọc đĩa, không thấy thread Python bị khoá, không thấy một thư viện khác gọi CUDA. Nsight Systems (lệnh `nsys`, đi kèm CUDA Toolkit) ghi **cả tiến trình**: mọi lệnh CUDA API, mọi kernel, mọi lần chép bộ nhớ, các vùng NVTX, các lời gọi hệ điều hành, trên một trục thời gian chung. Nó cũng nhẹ hơn: không chạy lại kernel như `ncu`, nên thời gian trên timeline gần với lúc chạy thật.

**Trực giác:** `ncu` là kính hiển vi soi một kernel. `nsys` là camera quay cả căn bếp từ trên cao: bạn thấy ai đứng chờ ai, chứ không thấy chảo nóng bao nhiêu độ. Quy trình chuẩn là `nsys` trước để tìm chỗ đáng soi, `ncu` sau (mục 4).

**Lệnh cơ bản** (tuỳ chọn lấy từ User Guide):

```bash
# ghi ca chuong trinh, file ra: buoc_train.nsys-rep
nsys profile -t cuda,nvtx,osrt -o buoc_train --force-overwrite true python profile_step_demo.py --mode nsys

# chi ghi doan giua torch.cuda.profiler.start() va stop() (bo qua warmup)
nsys profile -t cuda,nvtx,osrt --capture-range=cudaProfilerApi --capture-range-end=stop \
     -o buoc_train python profile_step_demo.py --mode nsys

# bang tom tat ngay tren terminal
nsys stats --report cuda_gpu_kern_sum,cuda_api_sum,cuda_gpu_mem_time_sum,nvtx_sum buoc_train.nsys-rep
```

| Tuỳ chọn | Nghĩa |
| --- | --- |
| `-t cuda,nvtx,osrt` | Ghi CUDA API và kernel, vùng NVTX, lời gọi thư viện hệ điều hành (khoá, sleep, đọc file). User Guide liệt kê cả `cudnn`, `cublas`. Nếu bản `nsys` trên Windows không nhận `osrt`, bỏ nó đi |
| `--capture-range=cudaProfilerApi` | Chỉ ghi giữa `cudaProfilerStart` và `cudaProfilerStop`; trong PyTorch là `torch.cuda.profiler.start()` và `stop()` |
| `--capture-range-end=stop` | Dừng ghi ở `stop()` nhưng để chương trình chạy tiếp (mặc định `stop-shutdown` tắt luôn chương trình) |
| `--pytorch=autograd-nvtx` | Tuỳ chọn mới trong User Guide: tự đặt vùng NVTX cho các op autograd, khỏi tự viết |
| `--cuda-memory-usage=true` | Vẽ thêm đường VRAM đã dùng; User Guide cảnh báo có thể làm chậm đáng kể |
| `-o`, `--force-overwrite true` | Tên file ra (`.nsys-rep`) và cho phép ghi đè |

Bốn report của `nsys stats` (tên từ Post-Collection Analysis Guide): `cuda_gpu_kern_sum` tổng thời gian từng kernel, `cuda_api_sum` thời gian CPU trong từng hàm CUDA API (ví dụ `cudaLaunchKernel`, `cudaStreamSynchronize`), `cuda_gpu_mem_time_sum` thời gian các lần chép H2D, D2H, `nvtx_sum` thời gian từng vùng NVTX. Ngoài ra `nsys analyze buoc_train.nsys-rep` chạy các luật chẩn đoán có sẵn, trong đó có `cuda_memcpy_async` (chép "bất đồng bộ" nhưng từ RAM không ghim nên thành đồng bộ) và `gpu_gaps` (GPU rảnh lâu hơn một ngưỡng, mặc định 500 ms).

**NVTX: đặt tên cho các đoạn thời gian.** Timeline thô chỉ có hàng nghìn kernel tên khó đọc. `torch.cuda.nvtx.range("1_forward")` (context manager, có trong `torch/cuda/nvtx.py`) đặt một thanh có tên lên hàng NVTX; bên dưới nó là đúng các kernel do đoạn đó launch. Đây là mảnh nối giữa code Python của bạn và timeline. `profile_step_demo.py` đặt cả `record_function` (cho torch.profiler) lẫn `nvtx.range` (cho nsys) ở cùng chỗ, nên một file dùng được cho cả hai.

**Đọc timeline.** Mở `buoc_train.nsys-rep` bằng `nsys-ui` (ứng dụng Nsight Systems). Từ trên xuống có: hàng CPU của từng luồng, trong đó có hàng `CUDA API` (mỗi lần `cudaLaunchKernel` là một khối nhỏ), hàng `NVTX`, rồi hàng của GPU với `Kernels` và `Memory` theo từng stream. Bốn hình mẫu cần nhận ra:

| Bạn thấy | Nghĩa là | Thường do |
| --- | --- | --- |
| Hàng kernel liền một dải, hàng CUDA API chạy trước rất xa | GPU-bound: hàng đợi luôn đầy | Bình thường khi batch lớn; tối ưu bằng kernel nhanh hơn, bf16, fusion |
| Kernel mảnh như sợi chỉ, cách nhau những khoảng trắng đều đặn | Launch overhead: CPU xếp không kịp | Kernel quá nhỏ (batch nhỏ, nhiều phép từng phần tử) |
| Một khoảng trắng dài mỗi bước, đúng lúc hàng CPU có `cudaStreamSynchronize` hoặc `cudaMemcpy` D2H | Đồng bộ thừa | `loss.item()`, `print(tensor)`, `if tensor > 0:` trong vòng lặp |
| Khoảng trắng đầu mỗi bước, hàng CPU bận ở luồng khác hoặc ở `osrt` (đọc file, khoá) | Chờ dữ liệu | DataLoader chậm, `num_workers=0`, tokenize ngay lúc đọc |

**Ví dụ tính tay: H2D qua PCIe 3.0 x8.** RTX 5060 là card PCIe 5.0 x8, nhưng Ryzen 5 4600G (APU dòng Renoir) chỉ có PCIe 3.0, nên đường nối chạy ở 3.0 x8.

1. PCIe 3.0: 8 GT/s mỗi lane (8 tỷ lần truyền một bit mỗi giây).
2. Mã hoá 128b/130b: cứ 130 bit truyền thì 128 bit là dữ liệu, hiệu suất 0,9846.
3. 8 lane, chia 8 để đổi bit ra byte: 8 × 10⁹ × 0,9846 × 8 / 8 = **7,88 GB/s mỗi chiều**.
4. Kiểm lại bằng cách khác: PCIe 5.0 x8 nhanh gấp 4 lần (32 GT/s), ra 31,51 GB/s; chia 4 đúng bằng 7,88. Còn VRAM 448 GB/s nhanh gấp 57 lần đường PCIe này.
5. Trần thực tế thấp hơn, vì mỗi gói dữ liệu (TLP) mang tối đa thường 256 byte kèm khoảng 24 byte đầu gói và mã kiểm lỗi: 256 / 280 = 91,4%, tức khoảng 7,2 GB/s. Đây là ước lượng; con số đo được còn thấp hơn một chút do các gói điều khiển khác.
6. Áp vào GPT: một batch x, y kiểu int64 hình 64 × 256 là 2 × 64 × 256 × 8 = 262 KB, chép mất 0,033 ms, không đáng kể so với một bước khoảng 100 ms. Nhưng chép 55,5 MB trọng số fp32 mất khoảng 7 ms, và chép ngược tensor 100 MB như x ở Bài giảng 1 mất 12,8 ms trong khi đọc nó từ VRAM chỉ mất 0,22 ms.

Output thật của `pcie_bw_demo.py`:

```text
PCIe 3.0 x8: 8 GT/s x 0.9846 x 8 / 8 =  7.88 GB/s moi chieu
PCIe 4.0 x8: 16 GT/s x 0.9846 x 8 / 8 = 15.75 GB/s moi chieu
PCIe 5.0 x8: 32 GT/s x 0.9846 x 8 / 8 = 31.51 GB/s moi chieu
payload 128 B: hieu suat goi 84.2% -> tran ~6.63 GB/s (uoc luong)
payload 256 B: hieu suat goi 91.4% -> tran ~7.20 GB/s (uoc luong)

VRAM 448 GB/s / PCIe 3.0 x8 7.88 GB/s = 57 lan
1 batch x,y int64 (64x256)                        0.26 MB ->   0.033 ms qua PCIe,  0.001 ms neu doc tu VRAM
1 batch x,y uint16 roi doi kieu tren GPU          0.07 MB ->   0.008 ms qua PCIe,  0.000 ms neu doc tu VRAM
trong so GPT 13,9M fp32                          55.54 MB ->   7.051 ms qua PCIe,  0.124 ms neu doc tu VRAM
tensor x (16384, 1536) fp32 cua Bai giang 1     100.66 MB ->  12.780 ms qua PCIe,  0.225 ms neu doc tu VRAM
```

**Công thức:**

```latex
BW_{\text{PCIe}} = \frac{\text{GT/s} \times \text{hiệu suất mã hoá} \times \text{số lane}}{8}\ \text{byte/s}, \qquad t_{H2D} \approx \frac{\text{số byte}}{BW_{\text{PCIe}}}
```

**Kiểm con số trên máy bạn** (không đo được trong sandbox). Bước 1, xem link đang chạy ở thế hệ và độ rộng nào: `nvidia-smi --query-gpu=pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current --format=csv`. Chạy lệnh này khi GPU đang bận; lúc rảnh card thường tự hạ thế hệ link để tiết kiệm điện, nên có thể thấy số 1. Bước 2, đo bằng `h2d_bw_demo.py`:

```python
THEORY = 8e9 * 128 / 130 * 8 / 8                   # PCIe 3.0 x8, moi chieu
for mb in (1, 16, 256):
    n = mb * 2**20
    src_pageable = torch.empty(n, dtype=torch.uint8)                  # RAM thuong
    src_pinned = torch.empty(n, dtype=torch.uint8, pin_memory=True)   # RAM da ghim
    dst = torch.empty(n, dtype=torch.uint8, device=dev)
    for ten, src in (("pageable", src_pageable), ("pinned", src_pinned)):
        for _ in range(3):                         # warmup
            dst.copy_(src, non_blocking=True)
        torch.cuda.synchronize()
        s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        s.record()
        for _ in range(10):
            dst.copy_(src, non_blocking=True)
        e.record()
        e.synchronize()
        ms = s.elapsed_time(e) / 10
        gbs = n / (ms / 1e3) / 1e9
        print(f"{mb:4d} MiB {ten:8s}: {ms:8.3f} ms  {gbs:5.2f} GB/s = {gbs*1e9/THEORY:5.1%} cua 7,88")
```

Dự đoán (chưa đo): bản pinned 256 MiB đạt khoảng 80–90% của 7,88 GB/s; bản pageable thấp hơn rõ, vì driver phải chép qua một vùng đệm đã ghim trước; bản 1 MiB thấp hơn cả hai vì chi phí cố định mỗi lần chép. Nếu bản pinned chỉ đạt khoảng một nửa, xem lại bước 1: rất có thể link đang chạy x4 hoặc thế hệ thấp hơn. Trên timeline nsys, mỗi lần chép là một khối trên hàng `Memory`; độ dài khối chia cho số byte là băng thông, so được trực tiếp với dòng này.

**Khác CPU ở đâu:** trên CPU, RAM và lõi tính nối nhau bằng đường khoảng chục GB/s đến vài chục GB/s, và không có "chép sang thiết bị". Trên PC có GPU rời, dữ liệu sống ở hai nơi, và đường nối giữa hai nơi (7,88 GB/s) chậm hơn đường bên trong GPU (448 GB/s) 57 lần. Mọi lần dữ liệu phải đi qua PCIe giữa chừng một bước train đều đáng nghi.

**Liên hệ AI:** `train.py` của tuần 10 đã dùng `pin_memory()` và `non_blocking=True` (AI tuần 11, mục 10), nên lần chép batch chạy chồng lên phần tính. Trên timeline, khối H2D 0,03 ms phải nằm song song với kernel của bước trước. Nếu nó nằm riêng và có khoảng trắng quanh nó, luật `cuda_memcpy_async` của `nsys analyze` sẽ báo bạn đang chép từ RAM không ghim.

### 4. Nsight Compute: từ timeline xuống một kernel

**Vì sao cần:** `nsys` cho biết kernel nào tốn nhiều thời gian nhất trong bước, không cho biết vì sao nó chậm. Câu "vì sao" là việc của `ncu`, đã học ở tuần 12 (mục 7) và Lab 3, Lab 4. Phần này chỉ nối hai công cụ lại.

**Trực giác:** đi từ to xuống nhỏ. Bước 1, `nsys stats --report cuda_gpu_kern_sum` xếp kernel theo tổng thời gian. Bước 2, lấy một hai kernel đứng đầu, kiểm chúng có đáng tối ưu không (tổng thời gian của chúng là bao nhiêu phần trăm của bước). Bước 3, đưa đúng kernel đó cho `ncu` và đọc Speed Of Light: đạt bao nhiêu % của 448 GB/s hoặc của SM. Đừng chạy `ncu` cho cả bước train: nó chạy lại từng kernel nhiều lần, hàng trăm kernel mỗi bước sẽ mất rất lâu.

**Ví dụ tính tay** (số giả định để luyện cách đọc, không phải số đo): `cuda_gpu_kern_sum` của 5 bước báo một kernel GEMM tốn 210 ms, một kernel từng phần tử tên có `gelu` tốn 22 ms, tổng mọi kernel là 475 ms.

1. Mỗi bước: GEMM 42 ms, gelu 4,4 ms, cả bước 95 ms.
2. Định luật Amdahl: dù làm gelu nhanh vô hạn, bước chỉ còn 95 − 4,4 = 90,6 ms, nhanh hơn 4,9%. Gộp bias + GELU ở Bài giảng 1 chỉ cắt khoảng một nửa của 4,4 ms.
3. GEMM chiếm 44%: đáng soi trước. Với `ncu`, nếu `sm__throughput` đã trên 70% thì kernel đã gần trần, muốn nhanh nữa phải đổi bài toán (bf16, batch lớn hơn), không phải viết lại GEMM.

**Công thức** (Amdahl: phần p của thời gian được tăng tốc s lần):

```latex
\text{tăng tốc cả bước} = \frac{1}{(1 - p) + p / s}, \qquad \text{trần khi } s \to \infty:\ \frac{1}{1 - p}
```

**Code** (tuỳ chọn `--nvtx`, `--nvtx-include`, `--launch-skip`, `--kernel-name regex:` lấy từ trang Nsight Compute CLI):

```bash
# chi do kernel nam trong vung NVTX "1_forward", bo qua 50 lan launch dau (warmup), do 1 lan
ncu --nvtx --nvtx-include "1_forward/" --kernel-name regex:gemm --launch-skip 50 --launch-count 1 \
    --section SpeedOfLight -o gemm_fwd python profile_step_demo.py --mode time
```

`--launch-skip` đếm các lần launch **khớp bộ lọc**, nên 50 ở đây là 50 lần GEMM, không phải 50 kernel bất kỳ; mục đích là bỏ qua phần warmup. Chuỗi `"1_forward/"` (có dấu `/` ở cuối) là cú pháp cho vùng push/pop thuộc miền NVTX mặc định, tức đúng loại vùng mà `torch.cuda.nvtx.range` tạo; nếu `ncu` không bắt được kernel nào, đối chiếu cú pháp với mục NVTX Filtering trong tài liệu CLI. Tên kernel GEMM do cuBLAS đặt; chép tên chính xác từ `cuda_gpu_kern_sum` rồi thu hẹp regex nếu cần. Số thời gian in ra trong lúc chạy dưới `ncu` không dùng được (tuần 12 đã nói).

**Khác CPU ở đâu:** trên CPU, `perf record` lấy mẫu cả chương trình một lượt rồi chỉ ra hàm nóng. Trên GPU phải dùng hai công cụ khác nhau cho hai câu hỏi khác nhau: `nsys` cho "thời gian đi đâu, ai chờ ai", `ncu` cho "kernel này dùng phần cứng được bao nhiêu".

**Liên hệ AI:** quy trình nsys rồi ncu là cách người ta tìm ra rằng attention chuẩn tốn thời gian ở việc đọc ghi ma trận T × T chứ không ở phép nhân, dẫn đến FlashAttention (tuần 14). Lab 8 sẽ đi đúng ba bước trên cho bước train GPT.

### 5. Bị chặn bởi CPU hay bởi GPU

**Vì sao cần:** chữa sai bệnh thì vô ích. Nếu GPU đang rảnh 50% vì CPU xếp việc không kịp, viết kernel nhanh gấp đôi không nhanh hơn chút nào. Nếu GPU bận 100%, bỏ Python cũng không nhanh hơn. Phải biết bước train đang ở phía nào trước khi tối ưu.

**Trực giác:** dùng lại hình bồi bàn và bếp. Nếu mỗi món chỉ nấu 4 giây mà ghi phiếu mất 8 giây, bếp đứng chờ một nửa thời gian: **CPU-bound**. Nếu mỗi món nấu 3 phút, bồi bàn ghi phiếu xong cả bàn rồi ngồi chơi: **GPU-bound**. Ba nguyên nhân thường gặp khiến GPU đói:

1. **Kernel nhỏ.** Batch nhỏ hoặc nhiều phép từng phần tử: mỗi kernel GPU chạy vài µs, ít hơn thời gian CPU cần để launch nó.
2. **Python overhead và đồng bộ thừa.** Mỗi op PyTorch đi qua Python, dispatcher, autograd, rồi driver. Thêm vào đó, mỗi `loss.item()`, `print(tensor)` hay `if (x > 0).any():` bắt CPU đứng chờ GPU, làm hàng đợi cạn; GPU phải chờ lại CPU xếp tiếp.
3. **DataLoader.** CPU phải đọc, giải mã, tokenize batch kế tiếp. Nếu làm trong tiến trình chính (`num_workers=0`), GPU rảnh suốt lúc đó.

**Ví dụ tính tay** (`sim_timeline_demo.py`, mọi số là giả định; K = 500 kernel, c = 8 µs mỗi kernel):

1. g = 190 µs: CPU xếp xong sau 4 ms, GPU làm 95 ms. GPU bận 100%: GPU-bound.
2. g = 8 µs: hai bên bằng nhau, cả hai cùng xong khoảng 4 ms. Đây là điểm cân bằng.
3. g = 4 µs: GPU chỉ cần 2 ms nhưng bước vẫn mất 4 ms vì phải chờ CPU. GPU bận 50%. g = 2 µs: 25%.
4. Thêm một `.item()` mỗi 50 kernel với g = 12 µs: bước tăng từ 6,01 ms lên 6,35 ms và GPU bận còn 94%. Ở đây ít, vì g lớn hơn c; trong trường hợp CPU-bound thì mỗi lần sync làm mất hẳn phần chồng lấn.
5. DataLoader: GPU tính 95 ms, CPU chuẩn bị batch mất 150 ms. `num_workers=0`: 245 ms/bước, GPU bận 38,8%. `num_workers=2`: hai worker cùng chuẩn bị, mỗi batch sẵn sàng sau 75 ms, nhanh hơn GPU, nên bước còn 95 ms, GPU bận 100%.
6. Áp vào GPT tuần 10 (giả định MFU 30%, 600 kernel mỗi bước, 10 µs CPU mỗi op): B = 64 GPU cần khoảng 129 ms, CPU chỉ 6 ms, GPU-bound rõ. B = 1 GPU chỉ cần 2 ms, CPU vẫn 6 ms: CPU-bound. Thực tế MFU ở batch nhỏ còn thấp hơn 30%, nên điểm chuyển nằm quanh B = 2 đến 4.

```text
== 2) Bi chan boi CPU hay GPU: doi kich thuoc kernel, giu c = 8 us ==
g = 190.0 us/kernel                    CPU xep xong    4.00 ms | GPU xong   95.01 ms | GPU ban 100.0%
g =  40.0 us/kernel                    CPU xep xong    4.00 ms | GPU xong   20.01 ms | GPU ban 100.0%
g =  12.0 us/kernel                    CPU xep xong    4.00 ms | GPU xong    6.01 ms | GPU ban 99.9%
g =   8.0 us/kernel                    CPU xep xong    4.00 ms | GPU xong    4.01 ms | GPU ban 99.8%
g =   4.0 us/kernel                    CPU xep xong    4.00 ms | GPU xong    4.00 ms | GPU ban 50.0%
g =   2.0 us/kernel                    CPU xep xong    4.00 ms | GPU xong    4.00 ms | GPU ban 25.0%

== 3) Mot lan .item() moi 50 kernel (sync), g = 12 us ==
khong sync giua chung                  CPU xep xong    4.00 ms | GPU xong    6.01 ms | GPU ban 99.9%
sync moi 50 kernel, them 30 us Python  CPU xep xong    6.38 ms | GPU xong    6.35 ms | GPU ban 94.0%

== 5) DataLoader: CPU chuan bi batch t_d, GPU tinh t_g (ms) ==
t_d =    20 ms, num_workers = 0: ~ 115.0 ms/buoc, GPU ban 82.6%
t_d =   150 ms, num_workers = 0: ~ 245.0 ms/buoc, GPU ban 38.8%
t_d =   150 ms, num_workers = 2: ~  95.0 ms/buoc, GPU ban 100.0%
t_d =   150 ms, num_workers = 4: ~  95.0 ms/buoc, GPU ban 100.0%

== 6) Mot buoc train GPT tuan 10 (N = 13,9M, T = 256): GPU-bound hay CPU-bound? ==
B = 64: GPU ~ 128.6 ms, CPU xep 600 kernel ~ 6.0 ms -> GPU-bound
B = 16: GPU ~  32.1 ms, CPU xep 600 kernel ~ 6.0 ms -> GPU-bound
B =  4: GPU ~   8.0 ms, CPU xep 600 kernel ~ 6.0 ms -> GPU-bound
B =  1: GPU ~   2.0 ms, CPU xep 600 kernel ~ 6.0 ms -> CPU-bound
```

**Công thức** (tỉ lệ GPU bận khi CPU xếp liên tục và không có đồng bộ; với DataLoader dùng w worker):

```latex
\text{GPU bận} \approx \frac{\sum g_i}{\max(K c,\ \sum g_i)}, \qquad t_{\text{bước}} \approx \max\Big(\frac{t_{\text{data}}}{w},\ t_{\text{GPU}}\Big)\ (w \ge 1), \qquad t_{\text{bước}} \approx t_{\text{data}} + t_{\text{GPU}}\ (w = 0)
```

**Bốn phép thử nhanh, không cần công cụ nào**, xếp theo thứ tự nên làm:

| Phép thử | Nếu kết quả là | Kết luận |
| --- | --- | --- |
| So t(perf\_counter không sync) với t(có sync), mode `time` của `profile_step_demo.py` | Tỉ số gần 1 | CPU-bound: CPU xếp xong cũng là lúc GPU xong |
| Tăng batch gấp đôi | ms/bước tăng ít hơn nhiều so với gấp đôi | Đang CPU-bound hoặc kernel quá nhỏ; batch lớn hơn gần như miễn phí |
| Thay batch thật bằng tensor ngẫu nhiên tạo sẵn trên GPU (như `bench.py`) | Nhanh hơn rõ | Dữ liệu là nút thắt: sửa DataLoader |
| `nvidia-smi` cột GPU-Util | Dưới khoảng 90% khi đang train | GPU có lúc rảnh; mở `nsys` để xem lúc nào |

GPU-Util của `nvidia-smi` chỉ là tỉ lệ thời gian **có ít nhất một kernel chạy**, không phải mức dùng SM. Một kernel nhỏ chạy trên 1 SM trong 30 SM vẫn tính là 100%. Vì vậy GPU-Util thấp là dấu hiệu chắc chắn của GPU đói, nhưng GPU-Util cao không chứng minh GPU được dùng tốt; câu đó phải hỏi MFU hoặc `ncu`.

**Cách chữa theo từng nguyên nhân:**

| Nguyên nhân | Dấu hiệu trên timeline | Chữa |
| --- | --- | --- |
| Kernel nhỏ | Kernel mảnh, khoảng trắng đều | Tăng batch; gộp phép bằng torch.compile; CUDA Graphs (mục 6) |
| Python overhead | Hàng CPU kín khối `aten::`, hàng GPU thưa | torch.compile; CUDA Graphs; fused optimizer (`fused=True` của AdamW gộp các kernel cập nhật của mọi tham số thành rất ít kernel) |
| Đồng bộ thừa | Khoảng trắng ngay sau `cudaStreamSynchronize` hoặc memcpy D2H | Chỉ gọi `.item()` mỗi 50 hay 100 bước; giữ loss trên GPU rồi cộng dồn |
| DataLoader | Khoảng trắng đầu bước, luồng chính bận đọc dữ liệu | `num_workers` lớn hơn 0, `pin_memory=True`, `persistent_workers=True`, `prefetch_factor`; tokenize trước (như `prepare.py` ghi `train.bin`) |

Với Ryzen 5 4600G có 6 lõi 12 luồng, `num_workers` khoảng 2 đến 4 là điểm bắt đầu hợp lý; nhiều hơn thì các worker tranh lõi với chính luồng chính đang launch kernel. Trên Windows mỗi worker là một tiến trình mới phải import lại script, nên code tạo DataLoader phải nằm trong `if __name__ == "__main__":`.

**Khác CPU ở đâu:** một chương trình chỉ chạy trên CPU không có khái niệm "CPU-bound so với thiết bị": chỉ có một bên làm việc. Với GPU, có hai bên làm việc song song qua một hàng đợi, và tốc độ là của bên chậm hơn. Tối ưu bên nhanh hơn không có tác dụng gì.

**Liên hệ AI:** đây là lý do suy luận (decode) từng token với batch 1 thường CPU-bound khi dùng PyTorch eager: mỗi token là vài trăm kernel rất nhỏ. Các thư viện suy luận dùng CUDA Graphs và kernel gộp để chữa đúng bệnh đó. Còn train GPT tuần 10 với B = 64 là GPU-bound, nên ở đó bf16, SDPA và compile mới có tác dụng (AI tuần 11).

### 6. CUDA Graphs: launch cả chuỗi kernel bằng một lệnh

**Vì sao cần:** khi bước đã CPU-bound vì có hàng trăm kernel nhỏ, cách chữa triệt để là bớt hẳn công việc của CPU trong mỗi bước. Trang CUDA semantics viết: "Replaying a graph sacrifices the dynamic flexibility of typical eager execution in exchange for greatly reduced CPU overhead." Một lần replay gửi cả đồ thị cho GPU bằng **một** lời gọi `cudaGraphLaunch`, bỏ qua Python, dispatcher và phần chuẩn bị tham số của từng kernel.

**Trực giác:** thay vì bồi bàn đọc từng món cho bếp mỗi tối, ta ghi âm cả thực đơn một lần (capture), từ đó mỗi tối chỉ bấm nút phát lại (replay). Cái giá: bản ghi cố định. Món, số lượng, và cả vị trí đặt nguyên liệu đều phải y như lúc ghi. Với GPU, điều đó nghĩa là:

1. Mọi tensor đầu vào và đầu ra nằm ở **cùng địa chỉ bộ nhớ** mỗi lần replay. Muốn chạy với dữ liệu mới thì `copy_` dữ liệu vào tensor tĩnh đã dùng lúc capture.
2. Hình dạng cố định: không đổi batch, không đổi độ dài chuỗi.
3. Không có việc đồng bộ CPU với GPU trong lúc capture (`.item()` bị cấm) và không có rẽ nhánh theo dữ liệu.
4. Việc chạy trên CPU (ví dụ code Python giữa hai op) không được ghi lại; lúc replay nó biến mất mà không báo lỗi.
5. Phải warmup vài lần trên một stream phụ trước khi capture, để cuBLAS, bộ cấp phát và các thứ khởi tạo một lần đã xong.

Bốn điều trên lấy từ mục Constraints của trang CUDA semantics; vi phạm nhóm sau (địa chỉ, hình dạng, việc CPU) không báo lỗi mà cho **kết quả sai âm thầm**.

**Ví dụ tính tay** (mục 4 của `sim_timeline_demo.py`, số giả định; K = 500, c = 8 µs, một lần `cudaGraphLaunch` tốn 20 µs CPU):

1. Kernel nhỏ g = 4 µs. Eager: bị CPU chặn, 500 × 8 = 4 ms. Graph: 20 µs + 500 × 4 µs = 2,02 ms. Nhanh gần **2 lần**, đúng bằng tỉ số c / g.
2. Kernel lớn g = 190 µs. Eager: 95,01 ms. Graph: 95,02 ms. Không nhanh hơn chút nào: GPU vốn đã bận 100%.
3. Kết luận: CUDA Graphs chỉ có lợi khi bước đang CPU-bound. Với GPT B = 64 (mục 5), đừng kỳ vọng gì; với suy luận batch 1 hay model rất nhỏ thì có.

```text
== 4) CUDA Graph: 1 lan launch cho ca 500 kernel ==
eager, g = 4 us                        CPU xep xong    4.00 ms | GPU xong    4.00 ms | GPU ban 50.0%
graph replay, g = 4 us                 tong ~    2.02 ms -> nhanh 2.0 lan
eager, g = 190 us                      CPU xep xong    4.00 ms | GPU xong   95.01 ms | GPU ban 100.0%
graph replay, g = 190 us               tong ~   95.02 ms -> nhanh 1.000 lan
```

**Công thức:**

```latex
t_{\text{eager}} \approx \max\Big(K c,\ \sum g_i\Big), \qquad t_{\text{graph}} \approx c_{\text{launch}} + \sum g_i, \qquad \text{lợi} \approx \frac{\max(K c,\ \sum g_i)}{c_{\text{launch}} + \sum g_i}
```

**Code 1, bắt tay** (`cuda_graph_demo.py`, theo đúng mẫu trong trang CUDA semantics; mô hình là MLP 8 lớp 256 chiều, batch 8, để mỗi kernel chỉ vài µs):

```python
static_x = torch.randn(B, 256, device=dev)  # dia chi co dinh: moi lan replay doc dung o nho nay
st = torch.cuda.Stream()
st.wait_stream(torch.cuda.current_stream())
with torch.cuda.stream(st):                 # warmup tren stream phu (docs yeu cau)
    for _ in range(3):
        model(static_x)
torch.cuda.current_stream().wait_stream(st)
g = torch.cuda.CUDAGraph()
with torch.cuda.graph(g):                   # bat: kernel duoc ghi lai, khong chay that
    static_y = model(static_x)

def replay():
    static_x.copy_(x)                       # dua du lieu moi vao o nho co dinh
    g.replay()                              # mot lan cudaGraphLaunch cho ca 16 kernel
    return static_y
```

`static_y` là tensor đầu ra cố định: mỗi lần replay ghi đè lên nó. Muốn giữ kết quả của lần trước thì `.clone()` trước khi replay tiếp. Trang CUDA semantics còn có mẫu bắt **cả một bước train** (forward, backward, `optimizer.step()`) vào một graph; khi đó không cần `zero_grad` giữa các lần, vì backward đã bắt sẽ ghi lại `.grad` tại chỗ. Mẫu đó đòi warmup bằng vài batch dữ liệu thật vì có `optimizer.step()`.

**Code 2, để torch.compile làm:** `torch.compile(model, mode="reduce-overhead")`. Docstring của `torch.compile` ghi: chế độ này "reduces the overhead of python with CUDA graphs, useful for small batches", có thể tốn thêm bộ nhớ, và "Reduction of overhead is not guaranteed to work; today, we only reduce overhead for CUDA only graphs which do not mutate inputs". Bên trong là CUDAGraph Trees: lần gọi đầu chạy để warmup, lần hai ghi graph rồi replay, từ lần ba chỉ replay. Ba điều hay gặp:

1. Hình dạng đầu vào đổi thì ghi lại graph mới cho mỗi hình; đổi liên tục thì mất hết lợi ích.
2. Graph bị bỏ qua (chạy thường, không báo lỗi) nếu hàm sửa tại chỗ một đầu vào, có op trên CPU, hoặc có op không tương thích; docstring gợi ý xem bằng `TORCH_LOGS=perf_hints`; trong mã nguồn hiện tại, dòng "skipping cudagraphs due to …" đi qua logger `cudagraphs`, nên chạy với `TORCH_LOGS=perf_hints,cudagraphs` cho chắc.
3. Giữ đầu ra của lần gọi trước rồi gọi lần nữa có thể gặp lỗi "accessing tensor output of CUDAGraphs that has been overwritten by a subsequent run". Chữa: `.clone()` đầu ra cần giữ, hoặc gọi `torch.compiler.cudagraph_mark_step_begin()` đầu mỗi vòng lặp khi heuristic về "bước mới" của PyTorch đoán sai.

```python
m_default = torch.compile(model)
m_ro = torch.compile(model, mode="reduce-overhead")
t_comp = bench(lambda: m_default(x))
t_ro = bench(lambda: m_ro(x))
```

Dự đoán cho `cuda_graph_demo.py` (chưa chạy): eager chậm nhất vì 16 kernel nhỏ đi qua Python; compile default gộp Linear + GELU nên bớt kernel nhưng vẫn launch từng kernel; CUDA Graph tay và reduce-overhead nhanh nhất, có thể nhanh hơn eager vài lần. Với GPT B = 64 thì `profile_step_demo.py --compile reduce-overhead` gần như không nhanh hơn `--compile default`; nếu bạn thấy khác, đó là phát hiện đáng ghi vào Lab 8.

**Khác CPU ở đâu:** trên CPU, gọi một hàm C++ đã biên dịch gần như không tốn gì để "bắt đầu". Trên GPU, mỗi kernel phải được CPU đóng gói tham số và gửi qua driver, nên chi phí khởi chạy là một khoản riêng, có thể lớn hơn chính kernel. CUDA Graphs tồn tại để trả khoản đó một lần thay vì K lần.

**Liên hệ AI:** các engine suy luận LLM thường bắt graph cho bước decode ở một vài batch cố định, vì decode từng token là trường hợp CPU-bound điển hình (mục 5). Trong train, CUDA Graphs ít phổ biến hơn vì bước train thường đủ lớn để GPU-bound, và vì các ràng buộc (hình cố định, không `.item()`) khó giữ trong vòng train có log, eval, clip gradient.

### 7. Trên Mac M3: không có nsys, đo bằng tay và Metal capture

**Vì sao cần:** Nsight Systems và Nsight Compute chỉ chạy với GPU NVIDIA. Trên Mac, MLX chạy trên GPU của M3 qua Metal, và ta vẫn cần trả lời đúng hai câu: một bước mất bao lâu, và thời gian đó đi đâu.

**Trực giác:** MLX còn "lười" hơn CUDA. Bài giảng 1 mục 7 đã nói: `y = f(x)` chỉ ghi phép tính vào đồ thị, `mx.eval(y)` mới bắt GPU chạy. Vì vậy `mx.eval` đóng vai trò của `torch.cuda.synchronize()`: đặt nó trong vùng bấm giờ. Muốn xem bên trong thì dùng công cụ của Apple: `mx.metal.start_capture(path)` và `mx.metal.stop_capture()` ghi mọi việc GPU của MLX vào một file `.gputrace`, mở bằng Xcode. Theo tài liệu Metal Debugger của MLX (`docs/src/dev/metal_debugger.rst`): phải chạy với biến môi trường `MTL_CAPTURE_ENABLED=1`, đường dẫn phải có đuôi `.gputrace` và chưa tồn tại, và mục Dependencies trong Xcode "has a great overview of all operations". Build MLX với `MLX_METAL_DEBUG` thì tên đối tượng và mã nguồn kernel hiện rõ hơn trong capture. Ngoài ra Instruments (đi kèm Xcode) có mẫu Metal System Trace để xem timeline CPU và GPU giống `nsys`; phần này bạn tự khám phá, bài không kiểm được trên máy thật.

**Ví dụ tính tay** (Mac không có PCIe giữa CPU và GPU):

1. Bộ nhớ hợp nhất: CPU và GPU dùng chung 100 GB/s (Bài giảng 1 mục 7). Không có khối H2D nào để tìm; mục "chép qua PCIe 7,88 GB/s" của mục 3 không áp dụng.
2. Nhưng launch overhead vẫn có: mỗi lần `mx.eval` phải mã hoá lệnh Metal và gửi cho GPU. Vì vậy MLP nhỏ ở mục 6 trên Mac cũng có thể bị CPU chặn, và `mx.compile` (gộp phép) là công cụ gần nhất với CUDA Graphs.
3. Dự đoán cho `mlx_profile_demo.py` (chưa chạy): dòng "không eval" nhỏ đến vô lý vì chỉ đo thời gian dựng đồ thị; dòng "có eval" mới là số thật; `mx.compile` nhanh hơn eager ở model nhỏ này.

**Công thức:** giống mục 1, thay `synchronize` bằng `mx.eval`:

```latex
t_{\text{bước, MLX}} = \text{thời gian giữa hai lần đọc đồng hồ có } \texttt{mx.eval} \text{ ở giữa}
```

**Code** (`mlx_profile_demo.py`; API kiểm trong `python/src/metal.cpp` và `python/src/transforms.cpp` của MLX):

```python
def bam_gio(fn, iters=200, ten=""):
    for _ in range(20):                            # warmup
        mx.eval(fn())
    t0 = time.perf_counter()
    for _ in range(iters):
        y = fn()                                   # SAI neu dung o day: moi chi dung do thi
    t_sai = (time.perf_counter() - t0) / iters
    t0 = time.perf_counter()
    for _ in range(iters):
        mx.eval(fn())                              # DUNG: eval bat GPU chay xong moi lan
    t_dung = (time.perf_counter() - t0) / iters
    print(f"{ten:16s} khong eval {t_sai*1e6:8.1f} us | co eval {t_dung*1e6:8.1f} us")

if args.capture:
    path = "mlx_buoc.gputrace"
    assert not os.path.exists(path), "xoa file cu truoc: start_capture can duong dan chua ton tai"
    mx.metal.start_capture(path)                   # can bien moi truong MTL_CAPTURE_ENABLED=1
    for _ in range(5):
        mx.eval(model(x))
    mx.metal.stop_capture()
```

Chạy: `MTL_CAPTURE_ENABLED=1 python mlx_profile_demo.py --capture`, rồi mở `mlx_buoc.gputrace` bằng Xcode. PyTorch trên MPS thì có `torch.mps.synchronize()` (đã dùng trong `bench.py`) để bấm giờ đúng.

**Khác CPU ở đâu:** trên M3, CPU và GPU chung một bộ nhớ nên không có chi phí chép; nhưng chúng vẫn là hai bộ xử lý chạy song song qua hàng đợi lệnh. Mọi bài học về bất đồng bộ, warmup và CPU-bound của mục 1 và mục 5 vẫn đúng.

**Liên hệ AI:** khi so tốc độ Mac với PC trong Lab 8, chỉ so những con số đo cùng cách: cả hai đều có đồng bộ (`synchronize` hoặc `mx.eval`), đều bỏ warmup, cùng batch và cùng dtype.

### 8. Ghép lại: bảy file và quy trình cho Lab 8

Quy trình bốn bước mà Lab 8 sẽ đi, mỗi bước dùng một công cụ của bài này:

1. **Đo đúng** (mục 1): `python profile_step_demo.py --mode time --bf16`. Ghi ba dòng ms/bước và tỉ số CPU/GPU.
2. **Chia thời gian theo op** (mục 2): `--mode torch`. Ghi 5 dòng đầu của bảng `cuda_time_total`, mở `trace_buoc_train.json` bằng Perfetto, tìm khoảng trắng trên hàng GPU.
3. **Nhìn cả tiến trình** (mục 3): `nsys profile ... --mode nsys`, rồi `nsys stats`. Ghi thời gian bốn vùng NVTX `0_batch`, `1_forward`, `2_backward`, `3_optimizer` và kernel đứng đầu `cuda_gpu_kern_sum`.
4. **Chẩn đoán và chữa** (mục 4 đến 6): kết luận CPU-bound hay GPU-bound bằng bảng phép thử ở mục 5; nếu GPU-bound, đưa kernel đứng đầu cho `ncu`; nếu CPU-bound, thử `--compile reduce-overhead`. Đo lại bằng bước 1.

`profile_step_demo.py` (PC, RTX 5060; đặt cạnh `model.py` tuần 10; cần torch có CUDA; chưa chạy):

```python
# profile_step_demo.py — do gio dung, torch.profiler, NVTX cho nsys tren mot buoc train GPT (tuan 10)
# Dat canh model.py cua tuan 10 (giong bench.py cua AI tuan 11).
#   python profile_step_demo.py --mode time                 # 1) sai vs dung khi bam gio
#   python profile_step_demo.py --mode torch                # 2) torch.profiler -> bang + trace.json
#   nsys profile -t cuda,nvtx,osrt --capture-range=cudaProfilerApi --capture-range-end=stop \
#        -o buoc_train python profile_step_demo.py --mode nsys   # 3) Nsight Systems
import argparse
import time
from contextlib import nullcontext

import torch
from torch.profiler import ProfilerActivity, profile, record_function, schedule
from model import GPT, GPTConfig

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="time", choices=["time", "torch", "nsys"])
ap.add_argument("--batch_size", type=int, default=64)
ap.add_argument("--bf16", action="store_true")
ap.add_argument("--compile", default="none", choices=["none", "default", "reduce-overhead"])
args = ap.parse_args()

dev = "cuda"
torch.manual_seed(0)
cfg = GPTConfig()
model = GPT(cfg).to(dev)
opt = torch.optim.AdamW(model.parameters(), lr=1e-3, fused=True)
run = model if args.compile == "none" else torch.compile(model, mode=args.compile)
ctx = torch.autocast("cuda", dtype=torch.bfloat16) if args.bf16 else nullcontext()
nvtx = torch.cuda.nvtx


def get_batch():
    x = torch.randint(0, cfg.vocab_size, (args.batch_size, cfg.block_size), device=dev)
    return x, torch.roll(x, shifts=-1, dims=1)


def train_step():
    # record_function: ten hien trong torch.profiler; nvtx.range: ten hien trong nsys
    with record_function("0_batch"), nvtx.range("0_batch"):
        x, y = get_batch()
    with record_function("1_forward"), nvtx.range("1_forward"):
        with ctx:
            _, loss = run(x, y)
    with record_function("2_backward"), nvtx.range("2_backward"):
        loss.backward()
    with record_function("3_optimizer"), nvtx.range("3_optimizer"):
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
    return loss


if args.mode == "time":
    for _ in range(10):                            # warmup: cuBLAS, bo cap phat, compile (neu bat)
        train_step()
    torch.cuda.synchronize()

    t0 = time.perf_counter()                       # SAI: chi do thoi gian CPU xep viec
    for _ in range(20):
        train_step()
    t_sai = (time.perf_counter() - t0) / 20
    torch.cuda.synchronize()

    t0 = time.perf_counter()                       # DUNG cach 1: synchronize truoc khi doc dong ho
    for _ in range(20):
        train_step()
    torch.cuda.synchronize()
    t_dung = (time.perf_counter() - t0) / 20

    s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    s.record()                                     # DUNG cach 2: cudaEvent ghi moc tren stream GPU
    for _ in range(20):
        train_step()
    e.record()
    e.synchronize()
    t_event = s.elapsed_time(e) / 20 / 1e3

    print(f"perf_counter khong sync : {t_sai*1e3:7.2f} ms/buoc  (thoi gian CPU xep viec)")
    print(f"perf_counter + sync     : {t_dung*1e3:7.2f} ms/buoc")
    print(f"cudaEvent               : {t_event*1e3:7.2f} ms/buoc")
    print(f"ti le CPU/GPU ~ {t_sai/t_dung:.2f}  (gan 1: CPU-bound; nho hon nhieu: GPU-bound)")

elif args.mode == "torch":
    with profile(
        activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA],
        schedule=schedule(skip_first=5, wait=1, warmup=2, active=3, repeat=1),
        record_shapes=True,
    ) as prof:
        for _ in range(12):                        # buoc 8, 9, 10 duoc ghi (xem profiler_schedule_demo.py)
            train_step()
            prof.step()                            # bao profiler: sang buoc moi
    print(prof.key_averages().table(sort_by="cuda_time_total", row_limit=15))
    print(prof.key_averages().table(sort_by="cpu_time_total", row_limit=10))
    prof.export_chrome_trace("trace_buoc_train.json")   # mo bang ui.perfetto.dev hoac chrome://tracing
    print("da ghi trace_buoc_train.json")

else:  # nsys
    for _ in range(10):
        train_step()
    torch.cuda.synchronize()
    torch.cuda.profiler.start()                    # cudaProfilerStart: nsys bat dau ghi o day
    for i in range(5):
        with nvtx.range(f"buoc_{i}"):
            train_step()
    torch.cuda.synchronize()
    torch.cuda.profiler.stop()                     # cudaProfilerStop
    print("xong; mo buoc_train.nsys-rep bang nsys-ui")
```

`sim_timeline_demo.py` (python thuần, đã chạy thật; mọi số trong file là giả định để hiểu cơ chế):

```python
# sim_timeline_demo.py — mo phong hang doi CPU -> GPU (python thuan, khong can GPU)
# Mo hinh: CPU mat c us de "xep" moi kernel vao hang doi; GPU chay kernel i trong g_i us,
# bat dau khi (a) CPU da xep xong kernel i va (b) GPU da chay xong kernel i-1.
# Moi so thoi gian o day la GIA DINH de hieu co che, khong phai so do.


def run(g_list, c, sync_every=None, sync_cost=0.0):
    """Tra ve (t_cpu_xong, t_gpu_xong, tong thoi gian GPU ban)."""
    cpu = gpu = busy = 0.0
    for i, g in enumerate(g_list):
        cpu += c                                   # CPU xep kernel i xong o thoi diem cpu
        start = max(cpu, gpu)                      # GPU ranh va kernel da co trong hang doi
        gpu = start + g
        busy += g
        if sync_every and (i + 1) % sync_every == 0:   # vi du loss.item(): CPU dung cho GPU
            cpu = gpu + sync_cost
    return cpu, gpu, busy


def bang(ten, g_list, c, **kw):
    cpu, gpu, busy = run(g_list, c, **kw)
    end = max(cpu, gpu)
    print(f"{ten:38s} CPU xep xong {cpu/1e3:7.2f} ms | GPU xong {gpu/1e3:7.2f} ms | "
          f"GPU ban {busy/end:5.1%}")
    return cpu, gpu


print("== 1) Do gio sai: perf_counter khong synchronize ==")
K, c = 500, 8.0                                     # 500 kernel/buoc, CPU 8 us moi kernel (gia dinh)
g_big = [190.0] * K                                 # GPU 190 us moi kernel: ~95 ms/buoc
cpu, gpu = bang("B lon (GPU 190 us/kernel)", g_big, c)
print(f"   khong sync: dong ho doc {cpu/1e3:.2f} ms; co sync: {gpu/1e3:.2f} ms -> sai {gpu/cpu:.0f} lan\n")

print("== 2) Bi chan boi CPU hay GPU: doi kich thuoc kernel, giu c = 8 us ==")
for g in (190.0, 40.0, 12.0, 8.0, 4.0, 2.0):
    bang(f"g = {g:5.1f} us/kernel", [g] * K, c)

print("\n== 3) Mot lan .item() moi 50 kernel (sync), g = 12 us ==")
bang("khong sync giua chung", [12.0] * K, c)
bang("sync moi 50 kernel, them 30 us Python", [12.0] * K, c, sync_every=50, sync_cost=30.0)

print("\n== 4) CUDA Graph: 1 lan launch cho ca 500 kernel ==")
c_graph = 20.0                                      # gia dinh: 20 us CPU cho mot lan cudaGraphLaunch
g = 4.0
_, eager = bang("eager, g = 4 us", [g] * K, c)
graph = c_graph + K * g                              # GPU chay lien mach, khong cho CPU
print(f"{'graph replay, g = 4 us':38s} tong ~ {graph/1e3:7.2f} ms -> nhanh {eager/graph:.1f} lan")
_, eager_b = bang("eager, g = 190 us", g_big, c)
graph_b = c_graph + K * 190.0
print(f"{'graph replay, g = 190 us':38s} tong ~ {graph_b/1e3:7.2f} ms -> nhanh {eager_b/graph_b:.3f} lan")

print("\n== 5) DataLoader: CPU chuan bi batch t_d, GPU tinh t_g (ms) ==")
t_g = 95.0
for t_d, w in ((20.0, 0), (150.0, 0), (150.0, 2), (150.0, 4)):
    if w == 0:
        step = t_d + t_g                          # num_workers=0: lam tuan tu trong tien trinh chinh
    else:
        step = max(t_d / w, t_g)                  # w worker chuan bi song song, chong len phan tinh
    print(f"t_d = {t_d:5.0f} ms, num_workers = {w}: ~{step:6.1f} ms/buoc, GPU ban {t_g/step:5.1%}")

print("\n== 6) Mot buoc train GPT tuan 10 (N = 13,9M, T = 256): GPU-bound hay CPU-bound? ==")
flops_tok = 90.4e6                                   # 6N + 12LTd, AI tuan 11 muc 9
peak, mfu = 38.4e12, 0.30                            # bf16 dense uoc luong; MFU 30% la GIA DINH
K_step, c_op = 600, 10e-6                            # ~600 kernel/buoc, 10 us CPU moi op: GIA DINH
t_cpu = K_step * c_op
for B in (64, 16, 4, 1):
    t_gpu = flops_tok * B * 256 / (peak * mfu)
    ket = "GPU-bound" if t_gpu > t_cpu else "CPU-bound"
    print(f"B = {B:2d}: GPU ~{t_gpu*1e3:6.1f} ms, CPU xep {K_step} kernel ~{t_cpu*1e3:4.1f} ms -> {ket}")
```

`pcie_bw_demo.py` (python thuần, đã chạy thật):

```python
# pcie_bw_demo.py — bang thong ly thuyet PCIe va thoi gian chep H2D (python thuan)
# RTX 5060 la card PCIe 5.0 x8; Ryzen 5 4600G (APU Renoir) chi co PCIe 3.0 -> link chay 3.0 x8.
GEN = {  # GT/s moi lane, ma hoa (bit co ich / bit truyen)
    "PCIe 3.0": (8.0, 128 / 130),
    "PCIe 4.0": (16.0, 128 / 130),
    "PCIe 5.0": (32.0, 128 / 130),
}
lanes = 8
for ten, (gt, enc) in GEN.items():
    bw = gt * 1e9 * enc * lanes / 8              # bit/s -> byte/s, moi chieu
    print(f"{ten} x{lanes}: {gt:.0f} GT/s x {enc:.4f} x {lanes} / 8 = {bw/1e9:5.2f} GB/s moi chieu")

bw3 = 8e9 * 128 / 130 * lanes / 8

# Tran thuc te hon: moi goi TLP mang payload toi da (thuong 256 B) + khoang 24 B header/CRC/framing
for payload in (128, 256):
    eff = payload / (payload + 24)
    print(f"payload {payload} B: hieu suat goi {eff:.1%} -> tran ~{bw3*eff/1e9:.2f} GB/s (uoc luong)")

VRAM = 448e9
print(f"\nVRAM 448 GB/s / PCIe 3.0 x8 {bw3/1e9:.2f} GB/s = {VRAM/bw3:.0f} lan")

B, T = 64, 256
for ten, nbytes in [("1 batch x,y int64 (64x256)", 2 * B * T * 8),
                    ("1 batch x,y uint16 roi doi kieu tren GPU", 2 * B * T * 2),
                    ("trong so GPT 13,9M fp32", 13_884_672 * 4),
                    ("tensor x (16384, 1536) fp32 cua Bai giang 1", 16384 * 1536 * 4)]:
    t = nbytes / bw3
    print(f"{ten:45s} {nbytes/1e6:8.2f} MB -> {t*1e3:7.3f} ms qua PCIe, "
          f"{nbytes/VRAM*1e3:6.3f} ms neu doc tu VRAM")
```

`profiler_schedule_demo.py` (python thuần, đã chạy thật):

```python
# profiler_schedule_demo.py — chep logic torch.profiler.schedule (torch/profiler/profiler.py, commit 6165191)
# de xem moi buoc prof.step() thuoc pha nao, khong can torch.

def schedule(wait, warmup, active, repeat=0, skip_first=0):
    def fn(step):
        if step < skip_first:
            return "NONE"
        step -= skip_first
        num = wait + warmup + active
        if repeat > 0 and step / num >= repeat:
            return "NONE"
        m = step % num
        if m < wait:
            return "NONE"
        if m < wait + warmup:
            return "WARMUP"
        return "RECORD" if m < num - 1 else "RECORD_AND_SAVE"
    return fn


for kw in (dict(wait=1, warmup=1, active=3, repeat=1),
           dict(skip_first=10, wait=1, warmup=2, active=3, repeat=1),
           dict(wait=1, warmup=1, active=2, repeat=2)):
    f = schedule(**kw)
    acts = [f(i) for i in range(16)]
    ghi = [i for i, a in enumerate(acts) if a.startswith("RECORD")]
    luu = [i for i, a in enumerate(acts) if a == "RECORD_AND_SAVE"]
    print(kw)
    print("   buoc ghi:", ghi, "| goi on_trace_ready sau buoc:", luu)
```

`h2d_bw_demo.py` (PC; cần torch có CUDA; chưa chạy):

```python
# h2d_bw_demo.py — do bang thong chep CPU -> GPU (H2D) that tren may ban, so voi 7,88 GB/s ly thuyet
# python h2d_bw_demo.py        (can torch co CUDA; chua chay trong sandbox)
import torch

dev = "cuda"
THEORY = 8e9 * 128 / 130 * 8 / 8                   # PCIe 3.0 x8, moi chieu
for mb in (1, 16, 256):
    n = mb * 2**20
    src_pageable = torch.empty(n, dtype=torch.uint8)                  # RAM thuong
    src_pinned = torch.empty(n, dtype=torch.uint8, pin_memory=True)   # RAM da ghim
    dst = torch.empty(n, dtype=torch.uint8, device=dev)
    for ten, src in (("pageable", src_pageable), ("pinned", src_pinned)):
        for _ in range(3):                         # warmup
            dst.copy_(src, non_blocking=True)
        torch.cuda.synchronize()
        s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        s.record()
        for _ in range(10):
            dst.copy_(src, non_blocking=True)
        e.record()
        e.synchronize()
        ms = s.elapsed_time(e) / 10
        gbs = n / (ms / 1e3) / 1e9
        print(f"{mb:4d} MiB {ten:8s}: {ms:8.3f} ms  {gbs:5.2f} GB/s = {gbs*1e9/THEORY:5.1%} cua 7,88")
```

`cuda_graph_demo.py` (PC; cần torch có CUDA, torch.compile cần Triton; chưa chạy):

```python
# cuda_graph_demo.py — eager vs CUDA Graph tu bat vs torch.compile(mode="reduce-overhead")
# Mo hinh: MLP 8 lop nho, batch nho -> moi kernel chi vai us, CPU xep viec la phan chinh.
# python cuda_graph_demo.py      (can torch co CUDA; chua chay trong sandbox)
import torch
import torch.nn as nn

dev = "cuda"
torch.manual_seed(0)
model = nn.Sequential(*[m for _ in range(8) for m in (nn.Linear(256, 256), nn.GELU())]).to(dev).eval()
B = 8


def bench(fn, iters=200):
    for _ in range(20):
        fn()
    torch.cuda.synchronize()
    s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    s.record()
    for _ in range(iters):
        fn()
    e.record()
    e.synchronize()
    return s.elapsed_time(e) / iters * 1e3       # us moi lan


with torch.no_grad():
    x = torch.randn(B, 256, device=dev)
    t_eager = bench(lambda: model(x))

    # --- CUDA Graph bang tay, dung mau trong docs "CUDA semantics" cua PyTorch
    static_x = torch.randn(B, 256, device=dev)  # dia chi co dinh: moi lan replay doc dung o nho nay
    st = torch.cuda.Stream()
    st.wait_stream(torch.cuda.current_stream())
    with torch.cuda.stream(st):                 # warmup tren stream phu (docs yeu cau)
        for _ in range(3):
            model(static_x)
    torch.cuda.current_stream().wait_stream(st)
    g = torch.cuda.CUDAGraph()
    with torch.cuda.graph(g):                   # bat: kernel duoc ghi lai, khong chay that
        static_y = model(static_x)

    def replay():
        static_x.copy_(x)                       # dua du lieu moi vao o nho co dinh
        g.replay()                              # mot lan cudaGraphLaunch cho ca 16 kernel
        return static_y

    t_graph = bench(replay)
    print("max|graph - eager| =", (replay() - model(x)).abs().max().item())

    # --- torch.compile tu bat CUDA Graph (CUDAGraph Trees)
    m_default = torch.compile(model)
    m_ro = torch.compile(model, mode="reduce-overhead")
    t_comp = bench(lambda: m_default(x))
    t_ro = bench(lambda: m_ro(x))

for ten, t in (("eager", t_eager), ("CUDA Graph tay", t_graph),
               ("compile default", t_comp), ("compile reduce-overhead", t_ro)):
    print(f"{ten:24s} {t:8.1f} us/lan  (x{t_eager/t:.1f} so voi eager)")
```

`mlx_profile_demo.py` (Mac M3; `pip install mlx`; chưa chạy):

```python
# mlx_profile_demo.py — do gio dung tren Mac M3 va ghi Metal capture (MLX, commit c69303b)
#   python mlx_profile_demo.py                          # do gio
#   MTL_CAPTURE_ENABLED=1 python mlx_profile_demo.py --capture   # ghi mlx_buoc.gputrace, mo bang Xcode
# Chua chay trong sandbox (khong co Mac); da kiem cu phap.
import argparse
import os
import time

import mlx.core as mx
import mlx.nn as nn

ap = argparse.ArgumentParser()
ap.add_argument("--capture", action="store_true")
args = ap.parse_args()

mx.random.seed(0)
model = nn.Sequential(*[m for _ in range(8) for m in (nn.Linear(256, 256), nn.GELU())])
mx.eval(model.parameters())                        # MLX luoi: khoi tao tham so cung phai eval
x = mx.random.normal((8, 256))


def bam_gio(fn, iters=200, ten=""):
    for _ in range(20):                            # warmup
        mx.eval(fn())
    t0 = time.perf_counter()
    for _ in range(iters):
        y = fn()                                   # SAI neu dung o day: moi chi dung do thi
    t_sai = (time.perf_counter() - t0) / iters
    t0 = time.perf_counter()
    for _ in range(iters):
        mx.eval(fn())                              # DUNG: eval bat GPU chay xong moi lan
    t_dung = (time.perf_counter() - t0) / iters
    print(f"{ten:16s} khong eval {t_sai*1e6:8.1f} us | co eval {t_dung*1e6:8.1f} us")


bam_gio(lambda: model(x), ten="eager")
bam_gio(mx.compile(lambda: model(x)), ten="mx.compile")

if args.capture:
    path = "mlx_buoc.gputrace"
    assert not os.path.exists(path), "xoa file cu truoc: start_capture can duong dan chua ton tai"
    mx.metal.start_capture(path)                   # can bien moi truong MTL_CAPTURE_ENABLED=1
    for _ in range(5):
        mx.eval(model(x))
    mx.metal.stop_capture()
    print("da ghi", path, "- mo bang Xcode (Dependencies / timeline)")
```

Điều cần ghi lại khi chạy trên PC, để Lab 8 dùng: ba dòng của mode `time` (có và không `--bf16`), năm dòng đầu bảng `cuda_time_total`, bốn số `nvtx_sum`, băng thông pinned và pageable 256 MiB của `h2d_bw_demo.py` cùng output `nvidia-smi --query-gpu=pcie.link.gen.current,pcie.link.width.current --format=csv`, và bốn dòng của `cuda_graph_demo.py`.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế |
| --- | --- |
| `time.perf_counter()` quanh `model(x)` cho thời gian chạy trên GPU | Nó chỉ đo thời gian CPU xếp việc; phải `torch.cuda.synchronize()` trước khi đọc đồng hồ hoặc dùng `torch.cuda.Event` |
| `elapsed_time` đọc ngay sau `e.record()` là được | Phải `e.synchronize()` hoặc `torch.cuda.synchronize()` trước; event chưa được GPU ghi thì chưa có giờ |
| Bước đầu tiên là con số đại diện | Bước đầu gồm khởi tạo cuBLAS, cấp phát, compile; luôn bỏ vài bước warmup |
| torch.profiler ghi từ đầu đến cuối vòng lặp | Chỉ các bước `active` của `schedule` được ghi, và chỉ khi gọi `prof.step()` cuối mỗi bước |
| Thời gian trên trace của profiler bằng thời gian chạy thường | Profiler làm chậm phía CPU; dùng trace để xem tỉ lệ và khoảng trắng, dùng mục 1 để lấy ms/bước |
| `ncu` cho cả bước train để tìm chỗ chậm | `ncu` chạy lại từng kernel nhiều lần, rất chậm; dùng `nsys` tìm kernel đáng soi rồi mới lọc bằng `--kernel-name`, `--nvtx-include` |
| GPU-Util 100% trong `nvidia-smi` nghĩa là GPU được dùng hết | GPU-Util chỉ là tỉ lệ thời gian có kernel chạy; một kernel dùng 1 SM cũng tính; hỏi MFU hoặc `ncu` |
| Kernel nhanh gấp đôi thì bước nhanh gấp đôi | Chỉ khi bước GPU-bound và kernel đó chiếm phần lớn thời gian (Amdahl); nếu CPU-bound thì không nhanh hơn chút nào |
| RTX 5060 là PCIe 5.0 nên chép H2D được khoảng 31 GB/s | Trên Ryzen 5 4600G link chạy 3.0 x8: trần 7,88 GB/s, thực tế thấp hơn; kiểm bằng `nvidia-smi` và `h2d_bw_demo.py` |
| `non_blocking=True` luôn làm việc chép chạy song song | Chỉ khi nguồn là RAM đã ghim (`pin_memory`); từ RAM thường nó vẫn chép qua vùng đệm và chặn CPU |
| `loss.item()` mỗi bước là vô hại | Mỗi lần là một lần đồng bộ, làm cạn hàng đợi; ở bước CPU-bound nó làm GPU rảnh rõ rệt |
| CUDA Graphs luôn làm train nhanh hơn | Chỉ có lợi khi CPU-bound; với GPT B = 64 đang GPU-bound thì gần như không đổi |
| Bắt graph xong thì đưa tensor mới vào hàm là được | Graph đọc đúng địa chỉ lúc capture; phải `copy_` dữ liệu vào tensor tĩnh, sai thì kết quả sai mà không báo lỗi |
| `mode="reduce-overhead"` chắc chắn đã dùng CUDA Graphs | Có thể bị bỏ qua âm thầm (sửa đầu vào, op trên CPU, hình đổi liên tục); xem log với `TORCH_LOGS=perf_hints,cudagraphs` |
| `num_workers` càng lớn càng nhanh | Khi worker đã chuẩn bị kịp thì thêm nữa vô ích; trên 6 lõi, quá nhiều worker còn tranh lõi với luồng launch kernel |
| Mac không có nsys nên không profile được | Đo bằng `mx.eval` trong vùng bấm giờ; xem bên trong bằng `mx.metal.start_capture` với `MTL_CAPTURE_ENABLED=1` và Xcode, hoặc Instruments |
| Trên Mac không cần đồng bộ khi đo vì bộ nhớ hợp nhất | Bộ nhớ chung không làm GPU chạy đồng bộ; MLX tính lười, phải `mx.eval` (MPS: `torch.mps.synchronize()`) |

## Hướng dẫn lab

Hai lab của tuần dùng lại đúng những gì hai bài giảng đã dạy, không thêm khái niệm mới. Lab 7 cắm kernel bias+GELU vào `FeedForward` của GPT tuần 10 và đo xem nó có thắng mốc đúng hay không. Lab 8 profile một bước train của cùng GPT theo quy trình bốn bước ở Bài giảng 2 mục 8, rồi thử một cải tiến và đo lại.

Trạng thái code: mọi file `.py` có torch hoặc mlx mới qua `python3 -m py_compile`, **chưa chạy**. Phần CUDA và C++ trong `bias_gelu_ext.py` **chưa biên dịch bằng nvcc**: đã tách khỏi chuỗi, ghép các dòng `#include` mà `load_inline` tự chèn, rồi kiểm cú pháp bằng `clang++ -x cuda --cuda-gpu-arch=sm_90 -std=c++17` (clang 18) với header **giả** (khai báo thêm `c10::Half`, `c10::BFloat16`, `at::opmath_type` và macro `AT_DISPATCH_FLOATING_TYPES_AND2`). Header giả chỉ xác nhận cú pháp, không xác nhận PyTorch thật chấp nhận. Hai file chỉ cần numpy (`tinh_tay.py`, `nguong_bf16.py`) đã chạy thật trên máy ảo dùng khi viết bài; số trên máy bạn sẽ khác. Tên API đối chiếu với mã nguồn PyTorch (commit `3d1dba8`, 06/11/2026: `Dispatch.h`, `OpMathType.h`, `cpp_extension.py`, `library.py`, `cuda/nvtx.py`) và MLX (commit `c69303b`, 02/11/2026: `fast.cpp`, `metal.cpp`, `transforms.cpp`, `nn/layers/linear.py`, `nn/utils.py`). Mọi số đo thời gian dưới đây là **dự đoán** từ số byte và FLOP, có ghi rõ.

Cách xếp thư mục: tạo `tuan15/lab7/` và `tuan15/lab8/`, chép `model.py` của AI tuần 10 vào cả hai, và tạo link (hoặc chép) `data/viwiki/` của tuần 10 vào hai thư mục. Tên file lab không trùng file `_demo` của bài giảng; tên op là `lab7::bias_gelu`, khác `cu15::bias_gelu` của Bài giảng 1, nên nạp cả hai trong một tiến trình cũng không đụng nhau.

### Lab 7 — Kernel bias+GELU trong GPT nhỏ

Mục tiêu: thay `F.gelu(self.fc(x))` trong `FeedForward.forward` bằng GEMM không bias cộng kernel bias+GELU tự viết, chứng minh gradient đúng, chứng minh loss sau 100 bước khớp bản gốc, rồi đo tốc độ so với hai mốc: bản gốc `F.gelu(fc(x))` (bias đã nằm trong epilogue cuBLASLt) và `torch.compile`. Thời gian ước lượng: 2–3 giờ, phần lớn là lần biên dịch đầu và đọc kết quả.

Trước khi gõ, nhớ kết luận đã tính ở Bài giảng 1 mục 1: so với mốc đúng, kernel gộp **không bớt được byte nào**. Mốc gốc: GEMM ghi h (bias cộng sẵn), `gelu` đọc h ghi a, tức 2n. Bản của ta: GEMM ghi h không bias, kernel đọc h ghi a, cũng 2n. Backward cả hai đều 4n. Lab này dạy cách cắm và kiểm một kernel vào model thật, và dạy đo trung thực; nếu bảng ở Bước 5 cho thấy kernel nhanh hơn bản gốc nhiều, nhiều khả năng bạn đo sai.

#### Bước 0. Chuẩn bị (PC)

```bash
cd tuan15/lab7
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_capability())"
nvcc --version          # cùng bản CUDA với torch.version.cuda (12.8 trở lên cho sm_120)
pip install ninja
python -c "from model import FeedForward; import inspect; print(inspect.getsource(FeedForward.forward))"
```

Dòng cuối phải in `return self.drop(self.proj(F.gelu(self.fc(x))))`. Nếu `model.py` của bạn đã sửa khác (ví dụ thêm `approximate="tanh"`), kernel exact-erf dưới đây sẽ không khớp bản gốc ở Bước 4; sửa kernel cho khớp hoặc dùng `model.py` gốc. `model_modern.py` của AI tuần 12 import `FeedForward` từ `model.py` và chỉ dùng nó khi `mlp="gelu"`, nên với `mlp="swiglu"` lab này không có gì để thay (hàm `dung_kernel` sẽ báo lỗi).

#### Bước 1. Viết kernel và đăng ký op

Khác `bias_gelu_demo.py` ba điểm, mỗi điểm vì GPT thật đòi hỏi:

1. **Hỗ trợ bf16.** `train.py` tuần 10 chạy dưới `torch.autocast(bfloat16)`, nên h là bf16. Kernel dùng `AT_DISPATCH_FLOATING_TYPES_AND2(Half, BFloat16, ...)` và tính trong `at::opmath_type<scalar_t>` (float cho bf16/fp16), chỉ làm tròn về bf16 một lần ở cuối. Đây là bài tập Bài giảng 1 mục 3 để lại.
2. **Bias fp32, h bf16.** Dưới autocast, `fc.bias` vẫn là fp32. Hàm `bias_gelu` ép `b.to(h.dtype)` trước khi gọi op; autograd tự đổi gradient của b về fp32.
3. **Chỉ đường op.** Không cần `autograd.Function` pybind11 vì Bước 5 phải `torch.compile` cả model; chỉ giữ `TORCH_LIBRARY` + `register_fake` + `register_autograd` (Bài giảng 1 mục 6). Không có `functions=` nên không có module pybind11; `is_python_module=False` bảo `load_inline` nạp `.so` bằng `torch.ops.load_library` (nhánh `else` của `_import_module_from_library` trong `cpp_extension.py`).

Backward cũng là kernel CUDA, như Bài giảng 1 đã chọn: tính lại z = h + b trong thanh ghi thay vì lưu z, còn gb là `sum(0)` của PyTorch.

`bias_gelu_ext.py` (PC; chưa biên dịch bằng nvcc):

```python
# bias_gelu_ext.py — Lab 7: kernel bias+GELU (fp32, fp64, fp16, bf16) thành op lab7::bias_gelu
# Đặt cạnh model.py tuần 10. Các file khác của lab7/ chỉ cần: from bias_gelu_ext import ...
import os

import torch
import torch.nn.functional as F
from torch.utils.cpp_extension import load_inline

from model import FeedForward

os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "12.0")       # RTX 5060 = sm_120

CPP_SRC = r"""
torch::Tensor bias_gelu_fwd(torch::Tensor h, torch::Tensor b);
torch::Tensor bias_gelu_bwd(torch::Tensor gy, torch::Tensor h, torch::Tensor b);

TORCH_LIBRARY(lab7, m) {
  m.def("bias_gelu(Tensor h, Tensor b) -> Tensor");
  m.def("bias_gelu_backward(Tensor gy, Tensor h, Tensor b) -> Tensor");
}
TORCH_LIBRARY_IMPL(lab7, CUDA, m) {
  m.impl("bias_gelu", &bias_gelu_fwd);
  m.impl("bias_gelu_backward", &bias_gelu_bwd);
}
"""

CUDA_SRC = r"""
#include <ATen/OpMathType.h>
#include <c10/cuda/CUDAGuard.h>
#include <c10/cuda/CUDAStream.h>
#include <c10/cuda/CUDAException.h>

// acc_t: kiểu dùng để TÍNH. bf16/fp16 -> float; float -> float; double -> double.
template <typename acc_t>
__device__ __forceinline__ acc_t gelu_f(acc_t z) {
  return acc_t(0.5) * z * (acc_t(1) + erf(z * acc_t(0.70710678118654752440)));
}
template <typename acc_t>
__device__ __forceinline__ acc_t gelu_grad(acc_t z) {        // Phi(z) + z * phi(z)
  return acc_t(0.5) * (acc_t(1) + erf(z * acc_t(0.70710678118654752440)))
       + z * acc_t(0.39894228040143267794) * exp(acc_t(-0.5) * z * z);
}

template <typename scalar_t>
__global__ void fwd_kernel(const scalar_t* __restrict__ h, const scalar_t* __restrict__ b,
                           scalar_t* __restrict__ y, int64_t n, int64_t H) {
  using acc_t = at::opmath_type<scalar_t>;
  int64_t i = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
  if (i < n) {
    acc_t z = static_cast<acc_t>(h[i]) + static_cast<acc_t>(b[i % H]);  // cộng trong float
    y[i] = static_cast<scalar_t>(gelu_f(z));                            // làm tròn đúng 1 lần
  }
}

template <typename scalar_t>
__global__ void bwd_kernel(const scalar_t* __restrict__ gy, const scalar_t* __restrict__ h,
                           const scalar_t* __restrict__ b, scalar_t* __restrict__ gh,
                           int64_t n, int64_t H) {
  using acc_t = at::opmath_type<scalar_t>;
  int64_t i = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
  if (i < n) {
    acc_t z = static_cast<acc_t>(h[i]) + static_cast<acc_t>(b[i % H]);  // tính lại z, không lưu
    gh[i] = static_cast<scalar_t>(static_cast<acc_t>(gy[i]) * gelu_grad(z));
  }
}

static void check(const torch::Tensor& h, const torch::Tensor& b) {
  TORCH_CHECK(h.is_cuda() && b.is_cuda() && h.device() == b.device(), "h, b phai cung mot GPU");
  TORCH_CHECK(h.is_contiguous() && b.is_contiguous(), "h, b phai lien nhau");
  TORCH_CHECK(h.scalar_type() == b.scalar_type(), "h, b phai cung dtype (ep b.to(h.dtype))");
  TORCH_CHECK(b.dim() == 1 && h.dim() >= 1 && h.size(-1) == b.size(0), "b dai bang chieu cuoi cua h");
}

static int64_t n_blocks(int64_t n, int threads) { return (n + threads - 1) / threads; }

torch::Tensor bias_gelu_fwd(torch::Tensor h, torch::Tensor b) {
  check(h, b);
  const c10::cuda::OptionalCUDAGuard guard(h.device());
  auto y = torch::empty_like(h);
  const int64_t n = h.numel(), H = b.numel();
  if (n == 0) return y;
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  AT_DISPATCH_FLOATING_TYPES_AND2(at::ScalarType::Half, at::ScalarType::BFloat16,
                                  h.scalar_type(), "lab7_bias_gelu_fwd", [&] {
    fwd_kernel<scalar_t><<<n_blocks(n, 256), 256, 0, stream>>>(
        h.data_ptr<scalar_t>(), b.data_ptr<scalar_t>(), y.data_ptr<scalar_t>(), n, H);
  });
  C10_CUDA_KERNEL_LAUNCH_CHECK();
  return y;
}

torch::Tensor bias_gelu_bwd(torch::Tensor gy, torch::Tensor h, torch::Tensor b) {
  check(h, b);
  TORCH_CHECK(gy.sizes() == h.sizes() && gy.scalar_type() == h.scalar_type(), "gy phai giong h");
  TORCH_CHECK(gy.is_contiguous() && gy.device() == h.device(), "gy phai lien nhau, cung GPU");
  const c10::cuda::OptionalCUDAGuard guard(h.device());
  auto gh = torch::empty_like(h);
  const int64_t n = h.numel(), H = b.numel();
  if (n == 0) return gh;
  cudaStream_t stream = c10::cuda::getCurrentCUDAStream();
  AT_DISPATCH_FLOATING_TYPES_AND2(at::ScalarType::Half, at::ScalarType::BFloat16,
                                  h.scalar_type(), "lab7_bias_gelu_bwd", [&] {
    bwd_kernel<scalar_t><<<n_blocks(n, 256), 256, 0, stream>>>(
        gy.data_ptr<scalar_t>(), h.data_ptr<scalar_t>(), b.data_ptr<scalar_t>(),
        gh.data_ptr<scalar_t>(), n, H);
  });
  C10_CUDA_KERNEL_LAUNCH_CHECK();
  return gh;
}
"""

# Không có functions= nên không có PYBIND11_MODULE: is_python_module=False bảo load_inline
# nạp .so bằng torch.ops.load_library, khối TORCH_LIBRARY chạy và torch.ops.lab7.* xuất hiện.
so_path = load_inline(name="lab7_bias_gelu", cpp_sources=CPP_SRC, cuda_sources=CUDA_SRC,
                      extra_cuda_cflags=["-O3", "-lineinfo"], is_python_module=False)


@torch.library.register_fake("lab7::bias_gelu")
def _(h, b):
    return torch.empty_like(h)


@torch.library.register_fake("lab7::bias_gelu_backward")
def _(gy, h, b):
    return torch.empty_like(h)


def _setup_context(ctx, inputs, output):
    h, b = inputs
    ctx.save_for_backward(h, b)                  # lưu h (đầu ra GEMM chưa cộng bias), không lưu z


def _backward(ctx, gy):
    h, b = ctx.saved_tensors
    gh = torch.ops.lab7.bias_gelu_backward(gy.contiguous(), h, b)
    gb = gh.reshape(-1, b.numel()).sum(0)        # kernel thứ hai của backward: tổng theo hàng
    return gh, gb


torch.library.register_autograd("lab7::bias_gelu", _backward, setup_context=_setup_context)


def bias_gelu(h, b):
    """GELU(h + b). Dưới autocast h là bf16 còn b (fc.bias) là fp32: ép b về dtype của h."""
    return torch.ops.lab7.bias_gelu(h.contiguous(), b.to(h.dtype))


class FeedForwardKernel(FeedForward):
    """Giữ nguyên fc, proj, drop của FeedForward (cùng tên tham số), chỉ đổi forward."""

    def forward(self, x):
        h = F.linear(x, self.fc.weight)          # GEMM KHÔNG cộng bias
        return self.drop(self.proj(bias_gelu(h, self.fc.bias)))


def dung_kernel(model):
    """Đổi mọi FeedForward trong model sang FeedForwardKernel, không tạo tham số mới."""
    k = 0
    for m in model.modules():
        if type(m) is FeedForward:
            m.__class__ = FeedForwardKernel
            k += 1
    assert k > 0, "khong tim thay FeedForward nao (model dung SwiGLU?)"
    return model
```

Chạy thử: `python -c "import bias_gelu_ext as e; print(e.so_path)"`. Lần đầu mất vài phút (biên dịch `.cu` cho bốn dtype). Lần sau chuỗi mã không đổi thì chỉ nạp `.so` có sẵn.

#### Bước 2. Kiểm đúng: so số, gradcheck, opcheck

Bốn phép kiểm, từ nhỏ tới lớn. (1) Op lẻ cho fp32, bf16, fp16, so với tham chiếu fp64, đo sai số |a − r| / (1 + |r|) để số lớn và số nhỏ cùng một thước. (2) `gradcheck` fp64 với H = 7 (không chia hết 32, bắt lỗi chỉ số `i % H`). (3) `opcheck` cho ba dtype. (4) Cả lớp `FeedForward` so với `FeedForwardKernel` cùng trọng số, so cả gradient của bốn tham số `fc.weight`, `fc.bias`, `proj.weight`, `proj.bias`.

`kiem_dung.py` (PC; chưa chạy):

```python
# kiem_dung.py — Lab 7 Bước 2: kernel có đúng không (op, gradcheck, opcheck, cả lớp FFN)
# python kiem_dung.py
import copy

import torch
import torch.nn.functional as F

from bias_gelu_ext import FeedForwardKernel, bias_gelu
from model import FeedForward, GPTConfig

torch.manual_seed(0)
dev = "cuda"

# 1) op lẻ, so với PyTorch, mỗi dtype một dòng
for dt, tol in ((torch.float32, 1e-5), (torch.bfloat16, 2e-2), (torch.float16, 3e-3)):
    h = torch.randn(8, 256, 1536, device=dev, dtype=dt, requires_grad=True)
    b = torch.randn(1536, device=dev, dtype=torch.float32, requires_grad=True)   # bias fp32 như fc.bias
    y = bias_gelu(h, b)
    g = torch.randn_like(y)
    gh, gb = torch.autograd.grad(y, (h, b), g)
    # tham chiếu tính bằng fp64 rồi so: sai số còn lại là sai số làm tròn của dtype
    h64, b64 = h.detach().double().requires_grad_(), b.detach().double().requires_grad_()
    y64 = F.gelu(h64 + b64)
    gh64, gb64 = torch.autograd.grad(y64, (h64, b64), g.double())
    sai = lambda a, r: ((a.double() - r).abs() / (1 + r.abs())).max().item()   # |a-r| / (1+|r|)
    e_y, e_h = sai(y, y64), sai(gh, gh64)
    e_b = ((gb.double() - gb64).abs().max() / gb64.abs().max()).item()
    ok = e_y < tol and e_h < tol
    print(f"{str(dt):15s} sai so y {e_y:.2e}  gh {e_h:.2e}  gb (tuong doi) {e_b:.2e}  "
          f"{'DAT' if ok else 'KHONG DAT'} (nguong {tol:g})")

# 2) gradcheck: float64, cỡ nhỏ, H không chia hết 32 để bắt lỗi chỉ số i % H
hd = torch.randn(3, 5, 7, device=dev, dtype=torch.float64, requires_grad=True)
bd = torch.randn(7, device=dev, dtype=torch.float64, requires_grad=True)
print("gradcheck:", torch.autograd.gradcheck(torch.ops.lab7.bias_gelu, (hd, bd)))

# 3) opcheck: schema, fake, autograd đăng ký đúng chưa (KHÔNG kiểm toán học)
for dt in (torch.float64, torch.float32, torch.bfloat16):
    hs = torch.randn(4, 6, device=dev, dtype=dt, requires_grad=True)
    bs = torch.randn(6, device=dev, dtype=dt, requires_grad=True)
    torch.library.opcheck(torch.ops.lab7.bias_gelu.default, (hs, bs))
    print("opcheck", dt, ": ok")

# 4) cả lớp FFN: cùng trọng số, so đầu ra và gradient của MỌI tham số (fp32, dropout tắt)
cfg = GPTConfig(dropout=0.0)
goc = FeedForward(cfg).to(dev)
moi = copy.deepcopy(goc)
moi.__class__ = FeedForwardKernel
x = torch.randn(4, 256, cfg.n_embd, device=dev)
y1, y2 = goc(x), moi(x)
g = torch.randn_like(y1)
y1.backward(g)
y2.backward(g)
print("FFN max|y| :", (y1 - y2).abs().max().item())
for (ten, p1), (_, p2) in zip(goc.named_parameters(), moi.named_parameters()):
    print(f"  grad {ten:12s} sai so tuong doi {((p1.grad - p2.grad).abs().max() / p1.grad.abs().max()).item():.2e}")
```

Ngưỡng bf16 và fp16 không đoán mò. `nguong_bf16.py` mô phỏng đúng những gì kernel làm (h đã là bf16, b ép về bf16, cộng và tính trong float, làm tròn kết quả một lần) bằng numpy với 8 × 256 hàng × 1536 cột, rồi đo cùng thước sai số:

```python
# nguong_bf16.py — mô phỏng bằng numpy sai số của kernel bf16/fp16 để chọn ngưỡng trong kiem_dung.py
import math
import numpy as np
try:
    from scipy.special import erf             # nhanh
except ImportError:
    erf = np.vectorize(math.erf)              # chậm hơn nhưng chỉ cần numpy


def to_bf16(a):                                   # làm tròn gần nhất, hòa thì chẵn
    u = a.astype(np.float32).view(np.uint32)
    u = (u + 0x7FFF + ((u >> 16) & 1)) & 0xFFFF0000
    return u.view(np.float32)


gelu = lambda z: 0.5 * z * (1 + erf(z / math.sqrt(2)))
dgelu = lambda z: 0.5 * (1 + erf(z / math.sqrt(2))) + z * np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
rng = np.random.default_rng(0)
H = 1536
for ten, rd in (("bf16", to_bf16), ("fp16", lambda a: a.astype(np.float16).astype(np.float32))):
    h = rd(rng.standard_normal((8 * 256, H)))
    b = rng.standard_normal(H)                    # fc.bias fp32 (đây fp64 cho tham chiếu)
    gy = rd(rng.standard_normal(h.shape))
    z = h.astype(np.float32) + rd(b)              # kernel: b ép về dtype, cộng trong float
    y = rd(gelu(z.astype(np.float32)))
    gh = rd(gy * dgelu(z))
    zr = h.astype(np.float64) + b
    sai = lambda a, r: (np.abs(a - r) / (1 + np.abs(r))).max()
    print(f"{ten}: sai so y {sai(y, gelu(zr)):.2e}  gh {sai(gh, gy * dgelu(zr)):.2e}")
```

Output thật trên máy ảo dùng khi viết bài:

```text
bf16: sai so y 6.02e-03  gh 1.07e-02
fp16: sai so y 7.47e-04  gh 1.26e-03
```

gh bf16 chạm 1,07 × 10⁻², nên ngưỡng 10⁻² sẽ đánh trượt một kernel đúng; vì vậy `kiem_dung.py` đặt 2 × 10⁻² cho bf16 và 3 × 10⁻³ cho fp16, gấp khoảng hai lần số mô phỏng. Phần lớn sai số gh đến từ việc b bị làm tròn về bf16 trước khi cộng: với |b| cỡ 4, bước làm tròn của bf16 là 4 × 2⁻⁸ ≈ 0,016, nhân với gy cỡ vài đơn vị. Mô phỏng không tính `erf` của GPU (sai số cỡ vài ulp float), không đáng kể so với bf16.

#### Bước 3. Gắn vào MLP của GPT nhỏ

Không sửa `model.py`. `FeedForwardKernel` kế thừa `FeedForward` nên giữ nguyên `self.fc`, `self.proj`, `self.drop`; `dung_kernel(model)` đổi `__class__` của từng `FeedForward` có trong model. Kết quả: `state_dict` giữ đúng tên khóa (`blocks.0.ffn.fc.weight`...), checkpoint của tuần 10 nạp được vào model đã đổi và ngược lại, không có tham số nào được tạo mới.

Kiểm nhanh trong REPL:

```python
from model import GPT, GPTConfig
from bias_gelu_ext import dung_kernel, FeedForwardKernel
m = dung_kernel(GPT(GPTConfig()).cuda())
print(sum(type(x) is FeedForwardKernel for x in m.modules()))   # 6: một cho mỗi Block
print(m.blocks[0].ffn.fc.bias.shape)                            # torch.Size([1536])
```

Vì sao không viết `self.fc.bias = None` rồi gọi `self.fc(x)`? Làm vậy mất tham số bias khỏi `state_dict` và optimizer. `F.linear(x, self.fc.weight)` chỉ bỏ bias khỏi lời gọi, còn tham số vẫn ở đó cho kernel dùng.

#### Bước 4. Loss sau N bước phải khớp bản gốc

Gradient đúng từng lớp chưa đủ: phải thấy cả quá trình train đi cùng một đường. Nhưng "khớp" phải so với cái gì? Hai lần chạy cùng một code trên GPU cũng có thể lệch nhau, vì một số kernel (backward của attention, một số thuật toán cuBLAS) cộng theo thứ tự không cố định. Nên `so_loss.py` chạy **ba** lượt cùng trọng số đầu, cùng các batch tạo sẵn: A là bản gốc, A2 là bản gốc chạy lại, K là bản kernel. |A2 − A| là nhiễu nền của máy bạn; |K − A| phải cùng cỡ.

Dropout đặt 0 để bỏ một nguồn ngẫu nhiên. Batch 16 vì fp32 với batch 64 có thể không vừa 8 GB (tuần 10 train batch 64 dưới bf16).

`so_loss.py` (PC; chưa chạy):

```python
# so_loss.py — Lab 7 Bước 4: train N bước GPT gốc và GPT dùng kernel, so loss từng bước
#   python so_loss.py --steps 100                 # fp32
#   python so_loss.py --steps 100 --bf16          # autocast bf16 như train.py tuần 10
# Ba lượt chạy cùng trọng số đầu, cùng các batch: A = gốc, A2 = gốc chạy lại, K = kernel.
# |A2 - A| là "nhiễu nền" của GPU (cuBLAS, attention có thể không tất định); |K - A| phải cùng cỡ.
import argparse
import copy
import json
import os
from contextlib import nullcontext

import numpy as np
import torch

from bias_gelu_ext import dung_kernel
from model import GPT, GPTConfig

ap = argparse.ArgumentParser()
ap.add_argument("--steps", type=int, default=100)
ap.add_argument("--batch_size", type=int, default=16)        # 16 cho fp32 vừa 8 GB; bf16 dùng được 64
ap.add_argument("--bf16", action="store_true")
ap.add_argument("--data", default="data/viwiki")              # train.bin của tuần 10; không có thì sinh ngẫu nhiên
args = ap.parse_args()

dev = "cuda"
meta = os.path.join(args.data, "meta.json")
V = json.load(open(meta, encoding="utf-8"))["vocab_size"] if os.path.exists(meta) else 8192
cfg = GPTConfig(vocab_size=V, dropout=0.0)                    # tắt dropout: bỏ một nguồn ngẫu nhiên
rng = np.random.default_rng(1337)
path = os.path.join(args.data, "train.bin")
n_batch = args.steps
if os.path.exists(path):
    data = np.memmap(path, dtype=np.uint16, mode="r")
else:
    n_batch = min(args.steps, 8)
    print("khong thay", path, "-> dung token ngau nhien (loss chi giam do hoc thuoc 8 batch)")
    data = rng.integers(0, cfg.vocab_size, size=8 * args.batch_size * (cfg.block_size + 1), dtype=np.uint16)
T = cfg.block_size
batches = []                                                  # tạo sẵn mọi batch: ba lượt thấy đúng một dữ liệu
for _ in range(n_batch):
    ix = rng.integers(0, len(data) - T - 1, size=args.batch_size)
    x = torch.from_numpy(np.stack([data[i:i + T].astype(np.int64) for i in ix]))
    y = torch.from_numpy(np.stack([data[i + 1:i + 1 + T].astype(np.int64) for i in ix]))
    batches.append((x, y))

torch.manual_seed(1337)
model0 = GPT(cfg)                                             # trọng số đầu chung cho cả ba lượt
ctx = torch.autocast("cuda", dtype=torch.bfloat16) if args.bf16 else nullcontext()


def train(dung_kernel_moi=False):
    model = copy.deepcopy(model0).to(dev)
    if dung_kernel_moi:
        dung_kernel(model)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, betas=(0.9, 0.95), fused=True)
    losses = []
    for it in range(args.steps):
        x, y = batches[it % len(batches)]
        x, y = x.to(dev), y.to(dev)
        with ctx:
            _, loss = model(x, y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        losses.append(loss.item())
    return np.array(losses)


A, A2, K = train(), train(), train(dung_kernel_moi=True)
print(f"{'buoc':>5s} {'A goc':>9s} {'K kernel':>9s} {'|A2-A|':>9s} {'|K-A|':>9s}")
for it in list(range(0, args.steps, max(1, args.steps // 10))) + [args.steps - 1]:
    print(f"{it:5d} {A[it]:9.4f} {K[it]:9.4f} {abs(A2[it] - A[it]):9.2e} {abs(K[it] - A[it]):9.2e}")
nen, lech = np.abs(A2 - A).max(), np.abs(K - A).max()
print(f"max |A2-A| = {nen:.2e}   max |K-A| = {lech:.2e}")
nguong = max(10 * nen, 2e-2 if args.bf16 else 1e-3)
print("DAT" if lech <= nguong else "KHONG DAT", f"(nguong = max(10 x nhieu nen, {'2e-2' if args.bf16 else '1e-3'}) = {nguong:.2e})")
```

Ngưỡng là max(10 × nhiễu nền, sàn cố định). Sàn 10⁻³ cho fp32 và 2 × 10⁻² cho bf16 là lựa chọn của bài, không phải số đo: sàn cần vì nếu máy bạn tất định hoàn toàn thì |A2 − A| = 0. Bản bf16 lệch nhiều hơn fp32 là bình thường: bản gốc làm tròn h = W·x + b về bf16 rồi mới GELU, bản kernel làm tròn W·x về bf16, làm tròn b về bf16, cộng trong float. Hai cách làm tròn khác nhau cỡ một ulp bf16 ở mỗi phần tử, và qua 100 bước AdamW sai khác nhỏ đó lan ra.

#### Bước 5. Đo tốc độ

Tính tay trước (Bài giảng 1 mục 1 làm cho fp32; ở đây thêm bf16 và so với GEMM). `tinh_tay.py` dùng chung cho Lab 7 và Lab 8:

```python
# tinh_tay.py — các con số tính tay của Lab 7 và Lab 8 (chỉ dùng python thuần)
V, T, L, d, B = 8192, 256, 6, 384, 64          # GPTConfig mặc định tuần 10, batch 64 như train.py
H = 4 * d
tok = B * T
n = tok * H                                     # số phần tử của tensor ẩn FFN mỗi lớp
p_blk = (3 * d * d) + (d * d + d) + 2 * (2 * d) + (d * H + H) + (H * d + d)  # qkv, proj, 2 LN, fc, proj
N = V * d + T * d + L * p_blk + 2 * d           # tok_emb (=lm_head), pos_emb, blocks, ln_f
print(f"so tham so N = {N:,}")
print(f"n = {B}*{T}*{H} = {n:,} phan tu moi lop FFN")
BW = 448e9
for name, bpe in (("fp32", 4), ("bf16", 2)):
    for k, label in ((2, "gop: doc h, ghi a"), (4, "eager x+b roi gelu (KHONG phai moc dung)")):
        print(f"  {name} {label:44s}: {k}n = {k*n*bpe/1e6:7.1f} MB -> {k*n*bpe/BW*1e3:.3f} ms/lop")
# FLOP mỗi bước: 6 N tok (matmul của tham số, không tính emb vị trí) + attention 12 L T d tok
N_mm = N - T * d
flop = 6 * N_mm * tok + 6 * L * T * d * tok      # attention: 12·L·T·d mỗi token, causal giữ một nửa
print(f"FLOP moi buoc ~ {flop/1e12:.2f} TFLOP")
for peak, ten in ((38.4e12, "bf16 38,4 (uoc luong)"), (19.2e12, "fp32 19,2")):
    for mfu in (0.3, 0.5):
        print(f"  dinh {ten} TFLOP/s, MFU {mfu:.0%}: {flop/(peak*mfu)*1e3:6.1f} ms/buoc")
# H2D: x và y int64 mỗi bước
byt = 2 * tok * 8
for bw, ten in ((7.88e9, "ly thuyet PCIe 3.0 x8"), (6.0e9, "gia dinh pinned 6 GB/s"), (3.0e9, "gia dinh pageable 3 GB/s")):
    print(f"H2D {byt/1e3:.0f} KB moi buoc @ {ten}: {byt/bw*1e3:.3f} ms")
# Số kernel GELU/bias bị đụng tới trong một bước, mỗi lớp: forward 1, backward 2 (gelu_backward, sum)
print("kernel phan tu/lop: goc fwd 1 (gelu) bwd 2 (gelu_backward, sum cho bias);"
      " kernel cua ta fwd 1 bwd 2 -> bang nhau")
# Một lớp FFN, forward + backward: FLOP của hai GEMM so với byte của phần GELU (6n: fwd 2n, bwd 4n)
gemm = 3 * 2 * (2 * tok * d * H)                 # fwd 2 GEMM; bwd gấp đôi fwd
for name, bpe, peak in (("fp32", 4, 19.2e12), ("bf16", 2, 38.4e12)):
    t_g, t_e = gemm / peak * 1e3, 6 * n * bpe / BW * 1e3
    print(f"FFN {name}: GEMM {gemm/1e9:.0f} GFLOP >= {t_g:.2f} ms; phan GELU 6n = {6*n*bpe/1e6:.0f} MB"
          f" >= {t_e:.2f} ms ({t_e/(t_g+t_e):.0%} cua tran duoi)")
```

Output thật trên máy ảo dùng khi viết bài:

```text
so tham so N = 13,884,672
n = 64*256*1536 = 25,165,824 phan tu moi lop FFN
  fp32 gop: doc h, ghi a                           : 2n =   201.3 MB -> 0.449 ms/lop
  fp32 eager x+b roi gelu (KHONG phai moc dung)    : 4n =   402.7 MB -> 0.899 ms/lop
  bf16 gop: doc h, ghi a                           : 2n =   100.7 MB -> 0.225 ms/lop
  bf16 eager x+b roi gelu (KHONG phai moc dung)    : 4n =   201.3 MB -> 0.449 ms/lop
FLOP moi buoc ~ 1.41 TFLOP
  dinh bf16 38,4 (uoc luong) TFLOP/s, MFU 30%:  122.7 ms/buoc
  dinh bf16 38,4 (uoc luong) TFLOP/s, MFU 50%:   73.6 ms/buoc
  dinh fp32 19,2 TFLOP/s, MFU 30%:  245.4 ms/buoc
  dinh fp32 19,2 TFLOP/s, MFU 50%:  147.2 ms/buoc
H2D 262 KB moi buoc @ ly thuyet PCIe 3.0 x8: 0.033 ms
H2D 262 KB moi buoc @ gia dinh pinned 6 GB/s: 0.044 ms
H2D 262 KB moi buoc @ gia dinh pageable 3 GB/s: 0.087 ms
kernel phan tu/lop: goc fwd 1 (gelu) bwd 2 (gelu_backward, sum cho bias); kernel cua ta fwd 1 bwd 2 -> bang nhau
FFN fp32: GEMM 116 GFLOP >= 6.04 ms; phan GELU 6n = 604 MB >= 1.35 ms (18% cua tran duoi)
FFN bf16: GEMM 116 GFLOP >= 3.02 ms; phan GELU 6n = 302 MB >= 0.67 ms (18% cua tran duoi)
```

Cách đọc: phần GELU chỉ chiếm khoảng 18% trần dưới của một lớp FFN, và kernel của ta đọc ghi đúng bằng chừng ấy byte như bản gốc. Dòng "eager x+b rồi gelu" là mốc sai mà Bài giảng 1 đã cảnh báo; nó có trong bảng chỉ để bạn thấy nếu so nhầm mốc thì "lợi" 2 lần là ảo. Các số ms là trần lý thuyết với đỉnh 448 GB/s, 19,2 TFLOP/s fp32 và 38,4 TFLOP/s bf16 (số bf16 là ước lượng của tuần 13).

`do_toc_do.py` (PC; chưa chạy) đo hai tầng: một lớp FFN (forward + backward) và cả bước train, mỗi tầng bốn biến thể: gốc, kernel, `torch.compile(gốc)`, `torch.compile(kernel)`. Biến thể cuối chạy được nhờ op đã có schema và bản fake; compile coi nó là hộp kín và gộp phần còn lại.

```python
# do_toc_do.py — Lab 7 Bước 5: đo tốc độ, mốc là F.gelu(fc(x)) (bias nằm trong GEMM) và torch.compile
#   python do_toc_do.py --mode ffn            # một lớp FFN, forward + backward, fp32 và bf16
#   python do_toc_do.py --mode step           # cả bước train GPT (bf16, batch 64 như train.py)
import argparse
import copy

import torch

from bias_gelu_ext import dung_kernel, FeedForwardKernel
from model import GPT, FeedForward, GPTConfig

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="ffn", choices=["ffn", "step"])
ap.add_argument("--batch_size", type=int, default=64)
args = ap.parse_args()
dev = "cuda"
torch.manual_seed(0)


def bam_gio(fn, iters=30, warmup=10):
    for _ in range(warmup):                       # lần đầu: cuBLAS chọn thuật toán, compile biên dịch
        fn()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    s.record()
    for _ in range(iters):
        fn()
    e.record()
    e.synchronize()
    return s.elapsed_time(e) / iters, torch.cuda.max_memory_allocated() / 2**20


cfg = GPTConfig(dropout=0.0)
if args.mode == "ffn":
    goc = FeedForward(cfg).to(dev)
    moi = copy.deepcopy(goc)
    moi.__class__ = FeedForwardKernel
    x = torch.randn(args.batch_size, cfg.block_size, cfg.n_embd, device=dev)
    for ten_dt, ctx_dt in (("fp32", None), ("bf16", torch.bfloat16)):
        print(f"--- FFN mot lop, x {tuple(x.shape)}, {ten_dt}, forward + backward")
        for ten, m in (("goc F.gelu(fc(x))", goc), ("kernel lab7", moi),
                       ("compile(goc)", torch.compile(goc)), ("compile(kernel)", torch.compile(moi))):
            def buoc():
                with torch.autocast("cuda", dtype=ctx_dt, enabled=ctx_dt is not None):
                    y = m(x)
                y.sum().backward()
            ms, mib = bam_gio(buoc)
            print(f"{ten:20s} {ms:7.3f} ms   dinh VRAM {mib:7.1f} MiB")
else:
    xb = torch.randint(0, cfg.vocab_size, (args.batch_size, cfg.block_size), device=dev)
    yb = torch.roll(xb, -1, 1)
    base = GPT(cfg)
    print(f"--- ca buoc train, batch {args.batch_size}, bf16 autocast, AdamW fused")
    for ten, kernel, comp in (("goc", False, False), ("kernel lab7", True, False),
                              ("compile(goc)", False, True), ("compile(kernel)", True, True)):
        model = copy.deepcopy(base).to(dev)
        if kernel:
            dung_kernel(model)
        run = torch.compile(model) if comp else model
        opt = torch.optim.AdamW(model.parameters(), lr=1e-3, fused=True)

        def buoc():
            with torch.autocast("cuda", dtype=torch.bfloat16):
                _, loss = run(xb, yb)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()

        ms, mib = bam_gio(buoc, iters=20)
        tok_s = args.batch_size * cfg.block_size / (ms / 1e3)
        print(f"{ten:16s} {ms:7.2f} ms/buoc  {tok_s/1e3:7.1f}k tok/s  dinh VRAM {mib:7.0f} MiB")
        del model, run, opt
        torch.cuda.empty_cache()
```

`torch.autocast(..., dtype=None, enabled=False)` ở nhánh fp32 là cách viết một hàm cho cả hai dtype: khi `enabled=False`, autocast không làm gì. Nếu bản torch của bạn báo lỗi về `dtype=None`, thay bằng `dtype=torch.bfloat16` (vẫn giữ `enabled=False`).

Bảng điền (chạy mỗi lệnh 3 lần, ghi trung vị):

| Tầng, dtype | gốc `F.gelu(fc(x))` (ms) | kernel lab7 (ms) | compile(gốc) (ms) | compile(kernel) (ms) | Đỉnh VRAM gốc / kernel (MiB) |
| --- | --- | --- | --- | --- | --- |
| FFN, fp32 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ / \_\_\_ |
| FFN, bf16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ / \_\_\_ |
| Cả bước, bf16, batch 64 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ / \_\_\_ |

Dự đoán (chưa đo): cột kernel nằm trong khoảng ±10% của cột gốc ở cả ba hàng, vì số byte bằng nhau và số kernel bằng nhau; bf16 có thêm một kernel ép `b.to(bf16)` mỗi lớp, 6 KB, không đáng kể. Đỉnh VRAM gốc và kernel bằng nhau vì cả hai đều lưu đúng một tensor n phần tử cho backward (gốc lưu h có bias, kernel lưu h không bias). Ở hàng cả bước, compile(gốc) nhanh hơn hai cột eager, vì nó gộp cả LayerNorm, cộng residual, dropout, không chỉ GELU; bao nhiêu phần trăm thì chưa biết trước. compile(kernel) khó nhanh hơn compile(gốc): op của ta là hộp kín, chặn Inductor gộp `gelu_backward` với phép tổng cho gb.

#### Bước 6. Trên Mac: cùng FFN bằng MLX

Mac không có CUDA, và AI tuần 10 không có bản GPT viết bằng MLX, nên bước này làm trên một lớp FFN cùng hình (384 → 1536 → 384, 64 × 256 token). Kernel Metal lấy từ `mlx_bias_gelu_demo.py` (Bài giảng 1 mục 7), sửa để tính trong float dù dữ liệu là half, và cùng cách cắt bias: `x @ fc.weight.T` rồi `bias_gelu(h, fc.bias)`. Thay cho "loss GPT sau N bước", file train hai FFN cùng trọng số đầu để bắt chước một FFN "thầy" cố định (hồi quy MSE), rồi so loss từng bước. Cờ `--capture` ghi `.gputrace` dùng lại ở Lab 8 Bước 6.

`mlx_ffn_lab7.py` (Mac M3; `pip install mlx`; chưa chạy):

```python
# mlx_ffn_lab7.py — Lab 7 trên Mac M3: FFN của GPT (384 -> 1536 -> 384) dùng kernel Metal bias+GELU
#   pip install mlx ; python mlx_ffn_lab7.py
#   MTL_CAPTURE_ENABLED=1 python mlx_ffn_lab7.py --capture     # ghi lab7_ffn.gputrace cho Xcode (Lab 8)
# GELU ở đây là dạng xấp xỉ tanh (Metal không có erf sẵn), nên mốc so là nn.gelu_approx.
import argparse
import os
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim

ap = argparse.ArgumentParser()
ap.add_argument("--steps", type=int, default=100)
ap.add_argument("--capture", action="store_true")
args = ap.parse_args()

FWD = """
    uint i = thread_position_in_grid.x;
    uint H = b_shape[0];
    float z = float(h[i]) + float(b[i % H]);                 // tính trong float, kể cả khi T là half
    float u = 0.7978845608028654f * (z + 0.044715f * z * z * z);
    y[i] = T(0.5f * z * (1.0f + metal::tanh(u)));
"""
BWD = """
    uint i = thread_position_in_grid.x;
    uint H = b_shape[0];
    float z = float(h[i]) + float(b[i % H]);
    float u = 0.7978845608028654f * (z + 0.044715f * z * z * z);
    float t = metal::tanh(u);
    float du = 0.7978845608028654f * (1.0f + 3.0f * 0.044715f * z * z);
    gh[i] = T(float(gy[i]) * (0.5f * (1.0f + t) + 0.5f * z * (1.0f - t * t) * du));
"""
k_fwd = mx.fast.metal_kernel(name="lab7_fwd", input_names=["h", "b"], output_names=["y"], source=FWD)
k_bwd = mx.fast.metal_kernel(name="lab7_bwd", input_names=["gy", "h", "b"], output_names=["gh"], source=BWD)


def _goi(kernel, inputs, like):
    return kernel(inputs=inputs, template=[("T", like.dtype)], grid=(like.size, 1, 1),
                  threadgroup=(256, 1, 1), output_shapes=[like.shape], output_dtypes=[like.dtype])[0]


@mx.custom_function
def bias_gelu(h, b):
    return _goi(k_fwd, [h, b.astype(h.dtype)], h)


@bias_gelu.vjp
def _vjp(primals, cotangent, output):
    h, b = primals
    gh = _goi(k_bwd, [cotangent, h, b.astype(h.dtype)], h)
    return gh, gh.reshape(-1, b.shape[0]).sum(axis=0).astype(b.dtype)


class FFN(nn.Module):                                        # giống FeedForward tuần 10 (không dropout)
    def __init__(self, d=384):
        super().__init__()
        self.fc = nn.Linear(d, 4 * d)
        self.proj = nn.Linear(4 * d, d)

    def __call__(self, x):
        return self.proj(nn.gelu_approx(self.fc(x)))


class FFNKernel(FFN):
    def __call__(self, x):
        h = x @ self.fc.weight.T                             # GEMM không cộng bias
        return self.proj(bias_gelu(h, self.fc.bias))


mx.random.seed(0)
x = mx.random.normal((64 * 256, 384))                         # cùng số token như batch 64 x 256 của GPT
thay = FFN()
mx.eval(thay.parameters())
y_dich = thay(x)                                              # "thầy": đích hồi quy cố định
goc = FFN()
mx.eval(goc.parameters())
moi = FFNKernel()
moi.update(goc.parameters())     # cùng trọng số đầu; mảng MLX bất biến, optimizer thay chứ không sửa tại chỗ


def train(model):
    opt = optim.AdamW(learning_rate=1e-3)
    loss_fn = lambda m: ((m(x) - y_dich) ** 2).mean()
    step = nn.value_and_grad(model, loss_fn)
    losses = []
    for _ in range(args.steps):
        loss, g = step(model)
        opt.update(model, g)
        mx.eval(loss, model.parameters(), opt.state)
        losses.append(loss.item())
    return losses


A, K = train(goc), train(moi)
lech = max(abs(a - k) for a, k in zip(A, K))
print(f"loss buoc 0: {A[0]:.5f} / {K[0]:.5f}   buoc {args.steps - 1}: {A[-1]:.5f} / {K[-1]:.5f}")
print(f"max |K - A| qua {args.steps} buoc = {lech:.2e}")

# đo forward + backward một lớp; MLX lười: phải mx.eval mới chạy thật
for ten, m in (("goc gelu_approx", goc), ("kernel Metal", moi)):
    f = nn.value_and_grad(m, lambda mm: mm(x).sum())
    fc = mx.compile(lambda: f(m), inputs=m.state)       # tham số là đầu vào, không phải hằng
    for ten2, fn in ((ten, lambda: f(m)), (ten + " + mx.compile", fc)):
        for _ in range(5):
            mx.eval(fn())
        t0 = time.perf_counter()
        for _ in range(20):
            mx.eval(fn())
        print(f"{ten2:30s} {(time.perf_counter() - t0) / 20 * 1e3:7.2f} ms")

if args.capture:
    path = "lab7_ffn.gputrace"
    assert not os.path.exists(path), "xoa lab7_ffn.gputrace cu truoc"
    f = nn.value_and_grad(moi, lambda mm: mm(x).sum())
    mx.eval(f(moi))
    mx.metal.start_capture(path)                              # cần MTL_CAPTURE_ENABLED=1
    for _ in range(3):
        mx.eval(f(moi))
    mx.metal.stop_capture()
    print("da ghi", path)
```

`moi.update(goc.parameters())` cho hai model dùng chung các mảng ban đầu. Điều này an toàn vì mảng MLX không bị sửa tại chỗ: `opt.update` gán mảng mới vào model đang train, model kia giữ mảng cũ. Dự đoán (chưa chạy): |K − A| rất nhỏ vì cả hai đều là GELU tanh trong float32 với cùng công thức, chỉ khác thứ tự cộng bias; kernel Metal không nhanh hơn `nn.gelu_approx` + `mx.compile` vì cùng lý do số byte như trên PC.

#### Kết quả kỳ vọng (Lab 7)

Tất cả là ước lượng, chưa đo trên RTX 5060:

- `kiem_dung.py`: dòng fp32 cỡ 10⁻⁷ đến 10⁻⁶; bf16 và fp16 gần số mô phỏng ở Bước 2; cả ba in DAT; `gradcheck: True`; ba dòng `opcheck ... : ok`; FFN `max|y|` cỡ 10⁻⁶, gradient tương đối cỡ 10⁻⁶ đến 10⁻⁵.
- `so_loss.py`: loss A và K trùng đến 3–4 chữ số ở fp32 qua 100 bước; bf16 lệch nhiều hơn nhưng dòng cuối in DAT.
- `do_toc_do.py`: kernel ≈ gốc (±10%), compile(gốc) nhanh nhất ở hàng cả bước.
- Kết luận đúng của lab: kernel đúng và cắm được, nhưng **không đáng giữ** trong GPT này. Muốn nó đáng, phải làm phần mở rộng bên dưới.

Mở rộng (không bắt buộc): gộp phép tổng gb vào kernel backward (mỗi block cộng dồn theo cột trong shared memory rồi `atomicAdd` vào một mảng gb fp32), backward còn 3n thay vì 4n (Bài giảng 1 mục 4). Kiểm lại bằng `gradcheck` và điền thêm một cột vào bảng Bước 5. Lưu ý `atomicAdd` float làm gb không tất định, nên |A2 − A| của bản mới sẽ khác 0.

#### Nếu bị kẹt (Lab 7)

| Triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| `nvcc fatal: Unsupported gpu architecture 'compute_120'` | `nvcc` cũ hơn CUDA 12.8 | Cài CUDA Toolkit cùng bản `torch.version.cuda`, kiểm `nvcc --version` |
| `AttributeError: '_OpNamespace' 'lab7' object has no attribute 'bias_gelu'` | `.so` chưa nạp, hoặc quên `is_python_module=False` | `import bias_gelu_ext` trước khi dùng `torch.ops.lab7` |
| `ImportError: dynamic module does not define module export function` | Để `is_python_module=True` mà không có `functions=` | Đặt `is_python_module=False` như file mẫu |
| `h, b phai cung dtype` khi train bf16 | Gọi `torch.ops.lab7.bias_gelu` trực tiếp với `fc.bias` fp32 | Luôn gọi qua hàm `bias_gelu`, nơi ép `b.to(h.dtype)` |
| `"lab7_bias_gelu_fwd" not implemented for 'BFloat16'` | Vẫn dùng `AT_DISPATCH_FLOATING_TYPES` của Bài giảng 1 | Đổi sang `AT_DISPATCH_FLOATING_TYPES_AND2(Half, BFloat16, ...)` |
| `gradcheck` False chỉ ở gb | Quên `reshape(-1, H)` hoặc tổng sai trục | gb phải có hình `(H,)`: tổng theo mọi hàng |
| `gradcheck` False với float32 | gradcheck cần fp64 (Bài giảng 1 mục 5) | Tạo tensor `dtype=torch.float64` |
| `opcheck` lỗi `test_aot_dispatch` | Bản fake trả sai hình hoặc sai dtype | `register_fake` trả `torch.empty_like(h)` |
| `dung_kernel` báo không tìm thấy FeedForward | Model là `GPTModern` với `mlp="swiglu"`, hoặc gọi sau `torch.compile` | Dùng `GPT` của `model.py`; gọi `dung_kernel` trước `torch.compile` |
| `so_loss.py`: \|K − A\| fp32 lớn cỡ 0,1 ngay từ bước 0 | Kernel dùng GELU khác bản gốc (tanh thay vì erf), hoặc quên cộng bias | Chạy lại `kiem_dung.py` trước; kernel phải dùng `erff` như `F.gelu` mặc định (Bước 0) |
| Kernel nhanh hơn gốc 2 lần | So nhầm với `F.gelu(x + b)`, hoặc thiếu đồng bộ khi bấm giờ | Mốc phải là `FeedForward` gốc; bấm giờ bằng `torch.cuda.Event` + `synchronize` |
| `CUDA error: an illegal memory access` ở lệnh sau kernel | Chỉ số sai hoặc h không liền nhau | Chạy với `CUDA_LAUNCH_BLOCKING=1`; kiểm `h.is_contiguous()` |
| Mac: `ValueError` khi `mx.metal.start_capture` | Thiếu `MTL_CAPTURE_ENABLED=1` hoặc file `.gputrace` đã có | Đặt biến môi trường; xóa file cũ |

#### Tiêu chí đạt (Lab 7)

| Tiêu chí | Đạt khi |
| --- | --- |
| Kernel đúng | `kiem_dung.py` in DAT cho fp32, bf16, fp16; `gradcheck: True`; ba dòng `opcheck` ok |
| Gắn vào GPT | `dung_kernel` đổi đủ 6 `FeedForward`; `state_dict` có cùng tên khóa với bản gốc |
| Train khớp | `so_loss.py` in DAT cả fp32 lẫn `--bf16`, kèm số nhiễu nền \|A2 − A\| của máy bạn |
| Đo đúng mốc | Bảng Bước 5 điền đủ 12 ô thời gian bằng trung vị, mốc là `F.gelu(fc(x))` và `torch.compile` |
| Hiểu kết quả | Giải thích bằng số byte vì sao kernel không nhanh hơn gốc, và vì sao compile(gốc) nhanh hơn compile(kernel) |
| Mac | `mlx_ffn_lab7.py` chạy xong, ghi được max \|K − A\| và bốn dòng ms |

### Lab 8 — Profile một bước train GPT và chữa đúng bệnh

Mục tiêu: đi đủ quy trình bốn bước của Bài giảng 2 mục 8 trên một bước train GPT tuần 10: đo đúng, chia thời gian theo op, nhìn cả tiến trình bằng `nsys`, rồi chẩn đoán CPU-bound hay GPU-bound và thử bốn cách chữa. Mỗi thí nghiệm chỉ đổi **một** thứ và có dự đoán viết trước. Thời gian ước lượng: 2,5–3 giờ, phần lớn là chạy và đọc timeline.

Kết luận cần tự thấy bằng số của mình: cùng một model, B = 64 là GPU-bound (chỉ bf16, compile và kernel tốt mới giúp), còn B = 1 là CPU-bound (chỉ bớt số lần launch mới giúp). Cách chữa đúng cho trường hợp này là vô dụng cho trường hợp kia.

Cách xếp thư mục: `tuan15/lab8/` chứa `model.py` và `data/viwiki/` của AI tuần 10 (chép hoặc tạo link), `tinh_tay.py` của Lab 7, và năm file mới của lab: `prof_lab8.py`, `du_doan_lab8.py`, `dem_kernel.py`, `tao_trace_gia.py`, `mlx_lab8.py`. Trạng thái kiểm: `du_doan_lab8.py`, `dem_kernel.py`, `tao_trace_gia.py` là python thuần, **đã chạy thật** trên máy ảo dùng khi viết bài, output in dưới đây là thật. `prof_lab8.py` và `mlx_lab8.py` **chưa chạy** (máy viết bài không có GPU, torch, Mac), chỉ qua `python3 -m py_compile`; tên API đối chiếu với các file của Bài giảng 2 đã kiểm trên mã nguồn PyTorch và MLX. Mọi số ms của GPU trong lab là **dự đoán**.

#### Bước 0. Chuẩn bị (PC)

```bash
cd tuan15/lab8
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_capability())"
nsys --version && ncu --version          # ca hai di kem CUDA Toolkit; Windows: them thu muc cai vao PATH
python -c "import numpy as np; d = np.memmap('data/viwiki/train.bin', dtype=np.uint16, mode='r'); print(len(d))"
python -c "from model import GPT, GPTConfig; print(GPTConfig())"
```

Dòng cuối phải in `vocab_size=8192, block_size=256, n_layer=6, n_head=6, n_embd=384`. Nếu `ncu` báo `ERR_NVGPUCTRPERM`, xem mục 7 Bài giảng 1 tuần 12. Trên Windows, `nsys` có thể không nhận `osrt`; khi đó bỏ nó khỏi `-t` (Bài giảng 2 mục 3).

#### Bước 1. Dự đoán trước khi đo

Chạy `python3 du_doan_lab8.py` (chạy được trên mọi máy). File dùng số FLOP của `tinh_tay.py` (1,41 TFLOP mỗi bước ở B = 64) và các giả định của Bài giảng 2 mục 5 (600 kernel mỗi bước, 10 µs CPU mỗi kernel, MFU 30%).

```python
# du_doan_lab8.py — Lab 8 Buoc 1: du doan truoc khi do. Python thuan. Moi so la GIA DINH ghi ro, khong phai so do.
FLOP64 = 1.41e12                 # tinh_tay.py (Lab 7 Buoc 5): FLOP mot buoc train o B = 64, T = 256
PEAK = {"bf16": 38.4e12, "fp32": 19.2e12}   # bf16 la uoc luong (tuan 13)
K, C_US = 600, 10.0              # GIA DINH cua Bai giang 2 muc 5: 600 kernel moi buoc, 10 us CPU moi kernel
MFU = 0.30                       # GIA DINH; batch nho thuong thap hon

print("(1) GPU-bound hay CPU-bound theo B (bf16, MFU 30%, 600 kernel x 10 us)")
t_cpu = K * C_US / 1e3
for B in (1, 4, 16, 64):
    t_gpu = FLOP64 * B / 64 / (PEAK["bf16"] * MFU) * 1e3
    buoc = max(t_gpu, t_cpu)
    print(f"  B = {B:2d}: GPU {t_gpu:7.2f} ms, CPU xep {t_cpu:5.2f} ms -> buoc ~ {buoc:7.2f} ms, "
          f"{'GPU-bound' if t_gpu > t_cpu else 'CPU-bound'}, GPU ban ~ {t_gpu / buoc:6.1%}, {B * 256 / buoc:7.1f}k tok/s")
t64_bf16 = FLOP64 / (PEAK["bf16"] * MFU) * 1e3
t64_fp32 = FLOP64 / (PEAK["fp32"] * MFU) * 1e3
print(f"  B = 64 fp32 cung MFU: {t64_fp32:.1f} ms (gap {t64_fp32 / t64_bf16:.1f} lan bf16)")

print("(2) .item() o CUOI moi buoc: CPU phai cho GPU xong roi moi xep buoc sau")
for B in (1, 64):
    t_gpu = FLOP64 * B / 64 / (PEAK["bf16"] * MFU) * 1e3
    khong = max(t_gpu, t_cpu)
    # GPU-bound: buoc sau mat them c us cho kernel dau tien duoc xep. CPU-bound: them duoi = 1 kernel trung binh
    co = khong + (C_US / 1e3 if t_gpu > t_cpu else t_gpu / K)
    print(f"  B = {B:2d}: khong sync ~ {khong:7.2f} ms; sync cuoi buoc ~ {co:7.3f} ms (+{(co / khong - 1):.2%})")

print("(3) DataLoader: CPU chuan bi mot batch mat t_data (GIA LAP bang --cpu_ms), GPU B = 64 bf16")
t_gpu = t64_bf16
for t_data in (5.0, 40.0, 150.0):
    for w in (0, 2, 4):
        buoc = t_data + t_gpu if w == 0 else max(t_data / w, t_gpu)
        print(f"  t_data = {t_data:5.0f} ms, num_workers = {w}: ~ {buoc:7.1f} ms/buoc, GPU ban {t_gpu / buoc:6.1%}")

print("(4) Amdahl: tang toc ca buoc khi lam nhanh phan chiem ti le p len s lan")
for p, s in ((0.18, 2.0), (0.18, 1e9), (0.6, 2.0), (0.9, 2.0)):
    print(f"  p = {p:.0%}, s = {'vo cung' if s > 1e6 else s}: {1 / ((1 - p) + p / s):.2f} lan")
```

Output thật (máy ảo dùng khi viết bài; mọi số là hệ quả của giả định, không phải số đo):

```text
(1) GPU-bound hay CPU-bound theo B (bf16, MFU 30%, 600 kernel x 10 us)
  B =  1: GPU    1.91 ms, CPU xep  6.00 ms -> buoc ~    6.00 ms, CPU-bound, GPU ban ~  31.9%,    42.7k tok/s
  B =  4: GPU    7.65 ms, CPU xep  6.00 ms -> buoc ~    7.65 ms, GPU-bound, GPU ban ~ 100.0%,   133.9k tok/s
  B = 16: GPU   30.60 ms, CPU xep  6.00 ms -> buoc ~   30.60 ms, GPU-bound, GPU ban ~ 100.0%,   133.9k tok/s
  B = 64: GPU  122.40 ms, CPU xep  6.00 ms -> buoc ~  122.40 ms, GPU-bound, GPU ban ~ 100.0%,   133.9k tok/s
  B = 64 fp32 cung MFU: 244.8 ms (gap 2.0 lan bf16)
(2) .item() o CUOI moi buoc: CPU phai cho GPU xong roi moi xep buoc sau
  B =  1: khong sync ~    6.00 ms; sync cuoi buoc ~   6.003 ms (+0.05%)
  B = 64: khong sync ~  122.40 ms; sync cuoi buoc ~ 122.406 ms (+0.01%)
(3) DataLoader: CPU chuan bi mot batch mat t_data (GIA LAP bang --cpu_ms), GPU B = 64 bf16
  t_data =     5 ms, num_workers = 0: ~   127.4 ms/buoc, GPU ban  96.1%
  t_data =     5 ms, num_workers = 2: ~   122.4 ms/buoc, GPU ban 100.0%
  t_data =     5 ms, num_workers = 4: ~   122.4 ms/buoc, GPU ban 100.0%
  t_data =    40 ms, num_workers = 0: ~   162.4 ms/buoc, GPU ban  75.4%
  t_data =    40 ms, num_workers = 2: ~   122.4 ms/buoc, GPU ban 100.0%
  t_data =    40 ms, num_workers = 4: ~   122.4 ms/buoc, GPU ban 100.0%
  t_data =   150 ms, num_workers = 0: ~   272.4 ms/buoc, GPU ban  44.9%
  t_data =   150 ms, num_workers = 2: ~   122.4 ms/buoc, GPU ban 100.0%
  t_data =   150 ms, num_workers = 4: ~   122.4 ms/buoc, GPU ban 100.0%
(4) Amdahl: tang toc ca buoc khi lam nhanh phan chiem ti le p len s lan
  p = 18%, s = 2.0: 1.10 lan
  p = 18%, s = vo cung: 1.22 lan
  p = 60%, s = 2.0: 1.43 lan
  p = 90%, s = 2.0: 1.82 lan
```

Chép bốn dự đoán vào nhật ký trước khi sang Bước 2: (1) điểm chuyển CPU-bound sang GPU-bound nằm giữa B = 1 và B = 4; (2) `.item()` ở cuối bước gần như không tốn gì; (3) với 40 ms chuẩn bị dữ liệu mỗi batch, `num_workers = 0` chậm thêm khoảng 33%, `num_workers = 2` gỡ hết; (4) kernel bias+GELU của Lab 7 (khoảng 18% trần dưới của FFN, mà FFN chỉ là một phần của bước) không thể làm cả bước nhanh hơn quá vài phần trăm dù nhanh vô hạn. Dự đoán sai là bình thường; dự đoán không viết ra trước thì không học được gì từ chỗ sai.

#### Bước 2. Đo đúng: bảng ms/bước theo B

```python
# prof_lab8.py — Lab 8: do, profile va thu cai tien mot buoc train GPT tuan 10 tren RTX 5060
# Dat canh model.py cua AI tuan 10 va thu muc data/viwiki/ (train.bin uint16). Chay tren PC co CUDA.
#   python prof_lab8.py --mode time  --batch_size 64 --bf16                  # Buoc 2: ms/buoc dung cach
#   python prof_lab8.py --mode torch --batch_size 64 --bf16                  # Buoc 3: torch.profiler + trace
#   nsys profile -t cuda,nvtx,osrt --capture-range=cudaProfilerApi --capture-range-end=stop \
#        -o lab8_b64 --force-overwrite true python prof_lab8.py --mode nsys --batch_size 64 --bf16   # Buoc 4
#   python prof_lab8.py --mode time --batch_size 1 --sync_every 1            # Buoc 5: cac thi nghiem
#   python prof_lab8.py --mode time --data memmap --cpu_ms 40 --num_workers 2
import argparse
import os
import time
from contextlib import nullcontext

import numpy as np
import torch
from torch.profiler import ProfilerActivity, profile, record_function, schedule
from model import GPT, GPTConfig


class CuaSo(torch.utils.data.Dataset):
    """Moi phan tu la mot cua so T+1 token ngau nhien cua train.bin. cpu_ms: GIA LAP viec tien xu ly
    nang (tokenize, augment) bang time.sleep, chia deu cho B mau, de thay DataLoader thanh nut that."""

    def __init__(self, path, T, cpu_ms, B):
        self.path, self.T, self.ngu = path, T, cpu_ms / 1e3 / B
        self.data = None                                  # mo trong tung worker, khong mo o tien trinh chinh

    def __len__(self):
        return 10**9

    def __getitem__(self, i):
        if self.data is None:
            self.data = np.memmap(self.path, dtype=np.uint16, mode="r")
        rng = np.random.default_rng(i)
        j = int(rng.integers(0, len(self.data) - self.T - 1))
        w = torch.from_numpy(self.data[j:j + self.T + 1].astype(np.int64))
        if self.ngu > 0:
            time.sleep(self.ngu)
        return w[:-1], w[1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="time", choices=["time", "torch", "nsys"])
    ap.add_argument("--batch_size", type=int, default=64)
    ap.add_argument("--bf16", action="store_true")
    ap.add_argument("--compile", default="none", choices=["none", "default", "reduce-overhead"])
    ap.add_argument("--data", default="gpu", choices=["gpu", "memmap"])
    ap.add_argument("--data_dir", default="data/viwiki")
    ap.add_argument("--num_workers", type=int, default=0)
    ap.add_argument("--cpu_ms", type=float, default=0.0)
    ap.add_argument("--sync_every", type=int, default=0, help="goi loss.item() moi k buoc; 0 = khong bao gio")
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--trace", default="")
    args = ap.parse_args()

    dev = "cuda"
    assert torch.cuda.is_available(), "Lab 8 can GPU CUDA; tren Mac lam muc Buoc 7"
    torch.manual_seed(0)
    cfg = GPTConfig()
    B, T = args.batch_size, cfg.block_size
    model = GPT(cfg).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, fused=True)
    run = model if args.compile == "none" else torch.compile(model, mode=args.compile)
    ctx = torch.autocast("cuda", dtype=torch.bfloat16) if args.bf16 else nullcontext()
    nvtx = torch.cuda.nvtx

    if args.data == "memmap":
        ds = CuaSo(os.path.join(args.data_dir, "train.bin"), T, args.cpu_ms, B)
        dl = torch.utils.data.DataLoader(ds, batch_size=B, num_workers=args.num_workers, pin_memory=True,
                                         persistent_workers=args.num_workers > 0,
                                         sampler=torch.utils.data.RandomSampler(ds, num_samples=10**9))
        it = iter(dl)

        def get_batch():
            x, y = next(it)
            return x.to(dev, non_blocking=True), y.to(dev, non_blocking=True)
    else:
        def get_batch():                                  # du lieu tao san tren GPU: khong ton CPU, khong H2D
            x = torch.randint(0, cfg.vocab_size, (B, T), device=dev)
            return x, torch.roll(x, shifts=-1, dims=1)

    dem = [0]

    def train_step():
        with record_function("0_batch"), nvtx.range("0_batch"):
            x, y = get_batch()
        with record_function("1_forward"), nvtx.range("1_forward"):
            with ctx:
                _, loss = run(x, y)
        with record_function("2_backward"), nvtx.range("2_backward"):
            loss.backward()
        with record_function("3_optimizer"), nvtx.range("3_optimizer"):
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
        dem[0] += 1
        if args.sync_every and dem[0] % args.sync_every == 0:
            with record_function("4_item"), nvtx.range("4_item"):
                _ = loss.item()                           # dong bo: CPU dung cho GPU xong
        return loss

    ten = (f"B={B} {'bf16' if args.bf16 else 'fp32'} compile={args.compile} data={args.data}"
           f" workers={args.num_workers} cpu_ms={args.cpu_ms:g} sync_every={args.sync_every}")

    if args.mode == "time":
        for _ in range(10):                               # warmup: cuBLAS, bo cap phat, compile, worker
            train_step()
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        for _ in range(args.steps):
            train_step()
        t_xep = (time.perf_counter() - t0) / args.steps  # chi la thoi gian CPU xep viec (+ cho neu co sync)
        torch.cuda.synchronize()
        t_dung = (time.perf_counter() - t0) / args.steps
        s, e = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        s.record()
        for _ in range(args.steps):
            train_step()
        e.record()
        e.synchronize()
        t_ev = s.elapsed_time(e) / args.steps / 1e3
        flop = 1.41e12 * B / 64                           # tinh_tay.py: ~1,41 TFLOP moi buoc o B = 64
        print(ten)
        print(f"  CPU xep viec   : {t_xep * 1e3:8.2f} ms/buoc")
        print(f"  perf + sync    : {t_dung * 1e3:8.2f} ms/buoc")
        print(f"  cudaEvent      : {t_ev * 1e3:8.2f} ms/buoc   {B * T / t_ev / 1e3:7.1f}k tok/s")
        print(f"  ti so CPU/GPU  : {t_xep / t_dung:6.2f}   (gan 1: CPU-bound; nho: GPU-bound)")
        print(f"  MFU (dinh bf16 38,4 TFLOP/s, uoc luong): {flop / t_ev / 38.4e12:6.1%}")
        print(f"  dinh VRAM      : {torch.cuda.max_memory_allocated() / 2**20:8.0f} MiB")

    elif args.mode == "torch":
        trace = args.trace or f"trace_b{B}.json"
        with profile(activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA],
                     schedule=schedule(skip_first=5, wait=1, warmup=2, active=3, repeat=1)) as prof:
            for _ in range(12):                           # buoc 8, 9, 10 duoc ghi
                train_step()
                prof.step()
        print(ten)
        print(prof.key_averages().table(sort_by="cuda_time_total", row_limit=8))
        prof.export_chrome_trace(trace)
        print("da ghi", trace, "-> python dem_kernel.py", trace)

    else:  # nsys
        for _ in range(10):
            train_step()
        torch.cuda.synchronize()
        torch.cuda.profiler.start()
        for i in range(5):
            with nvtx.range(f"buoc_{i}"):
                train_step()
        torch.cuda.synchronize()
        torch.cuda.profiler.stop()
        print(ten, "- xong; nsys stats --report nvtx_sum,cuda_gpu_kern_sum,cuda_api_sum <file>.nsys-rep")


if __name__ == "__main__":                                # bat buoc tren Windows khi num_workers > 0
    main()
```

Chạy mỗi dòng 3 lần, ghi trung vị:

```bash
for B in 1 4 16 64; do python prof_lab8.py --mode time --batch_size $B --bf16; done
python prof_lab8.py --mode time --batch_size 64            # fp32 de so
```

| B, dtype | CPU xếp việc (ms) | perf + sync (ms) | cudaEvent (ms) | Tỉ số CPU/GPU | k tok/s | MFU (ước lượng) | Đỉnh VRAM (MiB) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1, bf16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 4, bf16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 16, bf16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 64, bf16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 64, fp32 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Cách đọc: "CPU xếp việc" là thời gian vòng lặp Python chạy xong khi chưa đồng bộ. Nếu nó gần bằng "perf + sync" (tỉ số gần 1), CPU là bên chậm: CPU-bound. Nếu nhỏ hơn nhiều, GPU là bên chậm. Hai cột "perf + sync" và "cudaEvent" phải gần nhau; lệch nhiều thì có gì đó chen vào giữa (xem "Nếu bị kẹt"). MFU dùng FLOP tỉ lệ theo B và đỉnh bf16 38,4 TFLOP/s là ước lượng, nên chỉ dùng để so các dòng với nhau. Lưu ý: hàng đợi lệnh CUDA có giới hạn, nên ở hàng GPU-bound CPU cũng bị chặn lại khi hàng đợi đầy và tỉ số có thể không nhỏ như mong đợi; khi đó tin vào phép thử tăng batch ở câu 2 dưới đây.

Trả lời bằng số trong bảng:

1. B = 1 lên B = 4: số token mỗi bước gấp 4, ms/bước tăng bao nhiêu lần? Từ B = 16 lên 64 thì sao? Hai tỉ lệ này nói gì về chế độ của mỗi dải B (phép thử thứ hai trong bảng của Bài giảng 2 mục 5)?
2. Điểm chuyển trên máy bạn nằm ở B nào? So với dự đoán (1) của Bước 1.
3. fp32 so với bf16 ở B = 64: nhanh hơn bao nhiêu lần? Vì sao không đủ 2 lần (gợi ý: phần nào của bước không phải matmul)?

#### Bước 3. Chia thời gian theo op bằng torch.profiler

```bash
python prof_lab8.py --mode torch --batch_size 64 --bf16      # ghi trace_b64.json
python prof_lab8.py --mode torch --batch_size 1  --bf16      # ghi trace_b1.json
python dem_kernel.py trace_b64.json
python dem_kernel.py trace_b1.json
```

Trace của torch.profiler là file JSON theo định dạng Chrome trace: mỗi kernel GPU là một sự kiện `cat = "kernel"`, mỗi lệnh launch là một sự kiện `cat = "cuda_runtime"` tên `cudaLaunchKernel`, mỗi bước là một vùng `ProfilerStep#N`. `dem_kernel.py` đọc file đó và tính cho từng bước được ghi: số kernel, tổng thời gian có kernel chạy (gộp các khoảng chồng nhau), % GPU bận (thời gian có kernel / khoảng từ kernel đầu của bước này đến kernel đầu của bước sau), số lần launch và µs CPU trung bình mỗi lần launch, cùng 5 kernel tốn nhất.

```python
# dem_kernel.py — Lab 8 Buoc 3: doc trace JSON cua torch.profiler (export_chrome_trace), moi buoc dem
# so kernel, tong thoi gian kernel, % GPU ban, so lan cudaLaunchKernel va kernel dung dau. Python thuan.
#   python dem_kernel.py trace_b64.json
import json
import sys
from collections import defaultdict


def hop(khoang):                                     # do dai hop cac khoang [a, b) (gop phan chong nhau)
    tong, cuoi = 0.0, -1e30
    for a, b in sorted(khoang):
        if b <= cuoi:
            continue
        tong += b - max(a, cuoi)
        cuoi = b
    return tong


def doc(path):
    with open(path, encoding="utf-8") as f:
        ev = json.load(f)
    ev = ev["traceEvents"] if isinstance(ev, dict) else ev
    ev = [e for e in ev if e.get("ph") == "X" and "dur" in e]
    buoc = sorted((e for e in ev if str(e.get("name", "")).startswith("ProfilerStep#")
                   and e.get("cat") != "gpu_user_annotation"), key=lambda e: e["ts"])
    kernel = [e for e in ev if e.get("cat") == "kernel"]
    launch = [e for e in ev if e.get("cat") == "cuda_runtime" and "LaunchKernel" in str(e.get("name", ""))]
    return buoc, kernel, launch


def main(path):
    buoc, kernel, launch = doc(path)
    if not buoc:
        sys.exit("khong thay ProfilerStep# trong trace: co goi prof.step() moi buoc khong?")
    print(f"{path}: {len(buoc)} buoc duoc ghi")
    print(f"{'buoc':16s} {'CPU ms':>8s} {'so kernel':>9s} {'kernel ms':>9s} {'GPU ban':>8s} {'launch':>7s} {'us/launch':>9s}")
    ten_tg = defaultdict(float)
    nhom = []
    for s in buoc:
        a, b = s["ts"], s["ts"] + s["dur"]
        ln = [e for e in launch if a <= e["ts"] < b]
        # kernel thuoc buoc nay: kernel ma lenh launch cua no nam trong buoc (theo correlation), neu khong co thi theo ts
        corr = {e.get("args", {}).get("correlation") for e in ln}
        ks = [k for k in kernel if k.get("args", {}).get("correlation") in corr] if None not in corr else []
        if not ks:
            ks = [k for k in kernel if a <= k["ts"] < b]
        nhom.append((s, ks, ln))
    # GPU ban = thoi gian co kernel chay / khoang tu kernel dau cua buoc nay den kernel dau cua buoc sau
    dau = [min((k["ts"] for k in ks), default=s["ts"]) for s, ks, _ in nhom]
    for i, (s, ks, ln) in enumerate(nhom):
        ban = hop([(k["ts"], k["ts"] + k["dur"]) for k in ks])
        het = dau[i + 1] if i + 1 < len(nhom) else max((k["ts"] + k["dur"] for k in ks), default=dau[i])
        span = max(het - dau[i], 1e-9)
        for k in ks:
            ten_tg[k["name"]] += k["dur"]
        us_l = sum(e["dur"] for e in ln) / len(ln) if ln else 0.0
        print(f"{s['name']:16s} {s['dur'] / 1e3:8.2f} {len(ks):9d} {ban / 1e3:9.2f} {ban / span:8.1%} {len(ln):7d} {us_l:9.1f}")
    print("5 kernel ton nhieu thoi gian nhat (cong ca cac buoc):")
    tong = sum(ten_tg.values())
    for ten, t in sorted(ten_tg.items(), key=lambda x: -x[1])[:5]:
        print(f"  {t / 1e3:8.2f} ms  {t / tong:6.1%}  {ten[:90]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "trace_b64.json")
```

Chưa có GPU thì thử công cụ trên hai trace **giả** do `tao_trace_gia.py` sinh theo mô hình hàng đợi của Bài giảng 2 mục 5 (600 kernel, 10 µs mỗi lần launch; một trace kernel trung bình 100 µs, một trace 3 µs):

```python
# tao_trace_gia.py — tao hai trace JSON GIA (cung dinh dang torch.profiler) de thu dem_kernel.py khi chua co GPU.
# Mo hinh hang doi cua Bai giang 2 muc 5: CPU mat c us de launch moi kernel; kernel i chay g us, bat dau khi
# CPU da launch no VA kernel truoc da xong. Moi so la GIA DINH, khong phai so do.
import json


def tao(path, K, c, g, so_buoc=3, cpu_them=200.0):
    ev, t_cpu, t_gpu, corr = [], 0.0, 0.0, 0
    for s in range(so_buoc):
        a = t_cpu
        for i in range(K):
            corr += 1
            ev.append({"ph": "X", "cat": "cuda_runtime", "name": "cudaLaunchKernel", "ts": t_cpu, "dur": c,
                       "args": {"correlation": corr}})
            t_cpu += c
            bat_dau = max(t_cpu, t_gpu)
            ten = "gemm_gia" if i % 5 == 0 else "phan_tu_gia"
            dur = g * (4 if i % 5 == 0 else 0.25)       # 1/5 kernel la GEMM dai, 4/5 la kernel phan tu ngan
            ev.append({"ph": "X", "cat": "kernel", "name": ten, "ts": bat_dau, "dur": dur,
                       "args": {"correlation": corr}})
            t_gpu = bat_dau + dur
        t_cpu += cpu_them                                 # phan Python cuoi buoc (optimizer, prof.step)
        ev.append({"ph": "X", "cat": "user_annotation", "name": f"ProfilerStep#{8 + s}", "ts": a, "dur": t_cpu - a})
    with open(path, "w") as f:
        json.dump({"traceEvents": ev}, f)


tao("trace_gia_gpu_bound.json", K=600, c=10.0, g=100.0)  # trung binh g = (4 + 4*0.25)/5 * 100 = 100 us > c
tao("trace_gia_cpu_bound.json", K=600, c=10.0, g=3.0)    # trung binh 3 us < c = 10 us
print("da tao trace_gia_gpu_bound.json, trace_gia_cpu_bound.json")
```

Output thật của `dem_kernel.py` trên hai trace giả (mọi số là hệ quả của giả định):

```text
trace_gia_gpu_bound.json: 3 buoc duoc ghi
buoc               CPU ms so kernel kernel ms  GPU ban  launch us/launch
ProfilerStep#8       6.20       600     60.00   100.0%     600      10.0
ProfilerStep#9       6.20       600     60.00   100.0%     600      10.0
ProfilerStep#10      6.20       600     60.00   100.0%     600      10.0
5 kernel ton nhieu thoi gian nhat (cong ca cac buoc):
    144.00 ms   80.0%  gemm_gia
     36.00 ms   20.0%  phan_tu_gia
trace_gia_cpu_bound.json: 3 buoc duoc ghi
buoc               CPU ms so kernel kernel ms  GPU ban  launch us/launch
ProfilerStep#8       6.20       600      1.80    29.0%     600      10.0
ProfilerStep#9       6.20       600      1.80    29.0%     600      10.0
ProfilerStep#10      6.20       600      1.80    30.0%     600      10.0
5 kernel ton nhieu thoi gian nhat (cong ca cac buoc):
      4.32 ms   80.0%  gemm_gia
      1.08 ms   20.0%  phan_tu_gia
```

Trace giả GPU-bound cho GPU bận 100%: CPU xếp xong 600 kernel trong 6,2 ms, còn GPU cần 60 ms. Trace CPU-bound chỉ cho GPU bận 29%: kernel chỉ chiếm 1,8 ms trong mỗi 6,2 ms CPU xếp việc. Đây chính là hai hình dạng bạn sẽ tìm trên trace thật.

Điền bảng (số của bước giữa trong ba bước được ghi):

| Trace | Số kernel/bước | Kernel ms/bước | GPU bận | µs/launch | Kernel đứng đầu và % của nó | Op đứng đầu trong bảng `cuda_time_total` |
| --- | --- | --- | --- | --- | --- | --- |
| B = 64, bf16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| B = 1, bf16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Mở `trace_b1.json` bằng [ui.perfetto.dev](https://ui.perfetto.dev): hàng CPU kín các khối `aten::`, hàng GPU thưa với các khoảng trắng đều là dấu hiệu CPU-bound (bảng "Cách chữa theo từng nguyên nhân" ở Bài giảng 2 mục 5). Profiler làm chậm phía CPU, nên ms/bước trên trace lớn hơn Bước 2; dùng trace để xem tỉ lệ và khoảng trắng, dùng Bước 2 để lấy ms/bước.

#### Bước 4. Nhìn cả tiến trình bằng Nsight Systems

```bash
for B in 64 1; do
  nsys profile -t cuda,nvtx,osrt --capture-range=cudaProfilerApi --capture-range-end=stop \
       -o lab8_b$B --force-overwrite true python prof_lab8.py --mode nsys --batch_size $B --bf16
  nsys stats --report nvtx_sum,cuda_gpu_kern_sum,cuda_api_sum lab8_b$B.nsys-rep > stats_b$B.txt
done
```

`--capture-range=cudaProfilerApi` chỉ ghi 5 bước nằm giữa `torch.cuda.profiler.start()` và `stop()`, sau 10 bước khởi động. Trong `stats_b64.txt`, bảng `nvtx_sum` cho thời gian CPU của từng vùng (`0_batch`, `1_forward`, `2_backward`, `3_optimizer`, `buoc_0` … `buoc_4`); bảng `cuda_gpu_kern_sum` cho kernel tốn nhất; bảng `cuda_api_sum` cho số lần và tổng thời gian `cudaLaunchKernel` (hoặc `cuLaunchKernel`, tuỳ bản).

| Báo cáo | B = 64 | B = 1 |
| --- | --- | --- |
| Thời gian vùng `buoc_*` (trung vị, ms) | \_\_\_ | \_\_\_ |
| `1_forward` / `2_backward` / `3_optimizer` (ms, phía CPU) | \_\_\_ | \_\_\_ |
| Kernel đứng đầu `cuda_gpu_kern_sum`, % thời gian | \_\_\_ | \_\_\_ |
| Số lần launch kernel mỗi bước (tổng / 5) | \_\_\_ | \_\_\_ |
| Thời gian trung bình mỗi lần launch (µs) | \_\_\_ | \_\_\_ |
| Khoảng trắng dài nhất trên hàng GPU trong một bước (đo bằng chuột trên `nsys-ui`) | \_\_\_ | \_\_\_ |

Chú ý: với B = 64, thời gian CPU của vùng `1_forward` có thể rất nhỏ so với thời gian GPU, vì NVTX đo phía CPU, và CPU chỉ xếp việc rồi đi tiếp. Trên `nsys-ui`, bật hàng "CUDA HW" để thấy kernel nằm ở đâu so với vùng NVTX; GPU-bound thì kernel của bước i còn chạy khi CPU đã sang vùng của bước i + 1 hoặc i + 2.

#### Bước 5. Chẩn đoán, thử bốn cách chữa, đo lại

Kết luận chế độ cho B = 64 và B = 1 bằng ba bằng chứng: tỉ số CPU/GPU (Bước 2), % GPU bận (Bước 3), khoảng trắng trên timeline (Bước 4). Rồi chạy bốn thí nghiệm, mỗi lần đổi đúng một thứ so với dòng gốc, đo bằng `--mode time`, ghi trung vị 3 lần.

```bash
# A. dong bo .item() o cuoi moi buoc
python prof_lab8.py --mode time --batch_size 1  --bf16 --sync_every 1
python prof_lab8.py --mode time --batch_size 64 --bf16 --sync_every 1
# B. du lieu that tu train.bin, gia lap 40 ms tien xu ly moi batch
for w in 0 2 4; do python prof_lab8.py --mode time --batch_size 64 --bf16 --data memmap --cpu_ms 40 --num_workers $w; done
# C. torch.compile, hai che do
for m in default reduce-overhead; do
  python prof_lab8.py --mode time --batch_size 1  --bf16 --compile $m
  python prof_lab8.py --mode time --batch_size 64 --bf16 --compile $m
done
# D. kernel Lab 7: chay do_toc_do.py --mode step cua Lab 7 (da do) va chep lai so
```

| Thí nghiệm | Dòng gốc (ms/bước) | Sau thay đổi (ms/bước) | Thay đổi % | Dự đoán (Bước 1) | Đúng? |
| --- | --- | --- | --- | --- | --- |
| A. `.item()` mỗi bước, B = 1 | \_\_\_ | \_\_\_ | \_\_\_ | gần 0% | \_\_\_ |
| A. `.item()` mỗi bước, B = 64 | \_\_\_ | \_\_\_ | \_\_\_ | gần 0% | \_\_\_ |
| B. memmap 40 ms, `num_workers` 0 so với dữ liệu tạo trên GPU | \_\_\_ | \_\_\_ | \_\_\_ | +33% | \_\_\_ |
| B. memmap 40 ms, `num_workers` 2 | \_\_\_ | \_\_\_ | \_\_\_ | gần 0% | \_\_\_ |
| B. memmap 40 ms, `num_workers` 4 | \_\_\_ | \_\_\_ | \_\_\_ | gần 0% | \_\_\_ |
| C. compile default, B = 1 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| C. compile reduce-overhead, B = 1 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| C. compile default, B = 64 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| C. compile reduce-overhead, B = 64 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| D. kernel Lab 7, B = 64 | \_\_\_ | \_\_\_ | \_\_\_ | ±10% | \_\_\_ |

Bốn dòng C để trống cột dự đoán: tự viết trước khi chạy, dựa trên Bài giảng 2 mục 6 (CUDA Graphs chỉ có lợi khi CPU-bound). Với `reduce-overhead`, chạy thêm một lần với `TORCH_LOGS=perf_hints,cudagraphs` để kiểm CUDA Graphs có thật sự được dùng hay bị bỏ qua âm thầm.

Chọn một cải tiến có lợi nhất cho B = 64 và một cho B = 1. Ghi vào nhật ký theo mẫu của tuần 19 (AI): giả thuyết, thay đổi, số trước, số sau, quyết định `Giữ` hay `Bỏ`.

#### Bước 6. Từ timeline xuống một kernel bằng `ncu`

Lấy tên chính xác của kernel đứng đầu `cuda_gpu_kern_sum` ở B = 64 (thường là một GEMM của cuBLAS). Đo nó bằng `ncu`, chỉ trong vùng `1_forward`, bỏ qua phần khởi động:

```bash
ncu --nvtx --nvtx-include "1_forward/" --kernel-name regex:gemm --launch-skip 50 --launch-count 1 \
    --section SpeedOfLight -o lab8_top python prof_lab8.py --mode time --batch_size 64 --bf16 --steps 5
ncu --import lab8_top.ncu-rep --page details
```

`--launch-skip` đếm các lần launch khớp bộ lọc. Nếu `ncu` không bắt được kernel nào, thay `regex:gemm` bằng một phần tên chép từ `cuda_gpu_kern_sum`, rồi đối chiếu cú pháp NVTX với mục NVTX Filtering trong tài liệu CLI (Bài giảng 2 mục 4). Ghi "Compute (SM) Throughput" và "Memory Throughput" (% của đỉnh). Kernel đó bị chặn bởi tính toán hay bởi bộ nhớ? Dùng Amdahl (phần (4) của `du_doan_lab8.py`) để nói: nếu kernel này nhanh gấp đôi, cả bước nhanh lên tối đa bao nhiêu?

#### Bước 7. Trên Mac: điểm chuyển CPU-bound bằng MLX

Mac không có `nsys`, `ncu`. Ta làm phép thử thứ hai của Bài giảng 2 mục 5 (tăng batch) cho một bước train MLP 8 lớp 1024 × 1024, eager và `mx.compile`:

```python
# mlx_lab8.py — Lab 8 Buoc 7 tren Mac M3: tim diem chuyen CPU-bound -> GPU-bound bang cach doi batch,
# eager so voi mx.compile, cho mot buoc train MLP 8 lop (forward + backward + cap nhat AdamW).
#   python mlx_lab8.py                    (CHUA CHAY: may viet bai khong co Mac; da qua py_compile)
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim

mx.random.seed(0)
D = 1024


def tao_model():
    m = nn.Sequential(*[l for _ in range(8) for l in (nn.Linear(D, D), nn.GELU())])
    mx.eval(m.parameters())
    return m


def loss_fn(model, x, y):
    return nn.losses.mse_loss(model(x), y)


def do(B, dung_compile, iters=30):
    model = tao_model()
    opt = optim.AdamW(learning_rate=1e-3)
    grad_fn = nn.value_and_grad(model, loss_fn)

    def buoc(x, y):
        loss, g = grad_fn(model, x, y)
        opt.update(model, g)
        return loss

    if dung_compile:
        trang_thai = [model.state, opt.state]
        buoc = mx.compile(buoc, inputs=trang_thai, outputs=trang_thai)
    x, y = mx.random.normal((B, D)), mx.random.normal((B, D))
    for _ in range(5):
        mx.eval(buoc(x, y), model.parameters(), opt.state)
    t = []
    for _ in range(iters):
        t0 = time.perf_counter()
        mx.eval(buoc(x, y), model.parameters(), opt.state)   # eval = dong bo, nhu torch.cuda.synchronize
        t.append(time.perf_counter() - t0)
    t.sort()
    return t[len(t) // 2]


flop_mau = 6 * 8 * D * D                                     # ~6 FLOP moi tham so moi mau (fwd + bwd)
print(f"{'B':>5s} {'eager ms':>9s} {'compile ms':>11s} {'TFLOP/s eager':>14s}")
for B in (1, 4, 16, 64, 256, 1024):
    te, tc = do(B, False), do(B, True)
    print(f"{B:5d} {te * 1e3:9.3f} {tc * 1e3:11.3f} {flop_mau * B / te / 1e12:14.3f}")
print("Doc: B nho -> thoi gian gan nhu khong doi khi tang B (CPU-bound); B lon -> tang gan tuyen tinh (GPU-bound).")
```

Dự đoán (chưa chạy): ở B = 1 đến 16, thời gian gần như không đổi khi B tăng (CPU-bound: mã hoá và gửi lệnh Metal chiếm phần lớn), và `mx.compile` nhanh hơn eager rõ rệt; ở B = 256 đến 1024, thời gian tăng gần tuyến tính theo B và hai cột gần nhau. Muốn xem bên trong, ghi một Metal capture như `mlx_profile_demo.py --capture` của Bài giảng 2 mục 7 cho B = 1 và B = 1024, mở bằng Xcode và so độ dày của các khối việc GPU.

| B | eager (ms) | `mx.compile` (ms) | TFLOP/s eager | CPU-bound hay GPU-bound? |
| --- | --- | --- | --- | --- |
| 1 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 256 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 1024 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

#### Kết quả kỳ vọng (Lab 8)

Tất cả là ước lượng, chưa đo trên Ryzen 5 4600G + RTX 5060:

- Bước 2: B = 64 bf16 cỡ 75–125 ms/bước (MFU 30–50% theo `tinh_tay.py`); fp32 chậm hơn 1,5–2 lần. Từ B = 16 lên 64, ms/bước tăng gần 4 lần (GPU-bound). Từ B = 1 lên 4, ms/bước tăng ít hơn nhiều so với 4 lần (CPU-bound ở B = 1).
- Bước 3: mỗi bước cỡ vài trăm đến hơn một nghìn kernel ở eager (forward, backward, AdamW fused, clip norm). B = 64: GPU bận trên 90%, kernel đứng đầu là GEMM. B = 1: GPU bận dưới 50%, µs/launch cỡ 5–20.
- Bước 5: A gần như không đổi ở cả hai B (sync ở cuối bước rẻ). B: `num_workers = 0` chậm thêm cỡ 40 ms mỗi bước, `num_workers = 2` gỡ gần hết. C: `reduce-overhead` có lợi lớn nhất ở B = 1, ít hoặc không ở B = 64; `default` có lợi ở B = 64 nhờ gộp LayerNorm, residual, GELU. D: ±10%, như Lab 7.
- Bước 6: GEMM bf16 ở B = 64 có "Compute (SM) Throughput" cao hơn "Memory Throughput" (chặn bởi tính toán). Amdahl: GEMM chiếm phần lớn thời gian, nên đó là chỗ duy nhất đáng tối ưu thêm, và cuBLAS đã gần trần.
- Kết luận đúng của lab: B = 64 nên giữ bf16 + `torch.compile`; B = 1 (tương tự decode của suy luận) nên dùng CUDA Graphs qua `reduce-overhead`. Kernel bias+GELU của Lab 7 không có chỗ trong cả hai.

#### Nếu bị kẹt (Lab 8)

| Triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| "CPU xếp việc" lớn hơn "perf + sync" | Có đồng bộ ẩn trong bước (`.item()`, `print(tensor)`, `if tensor`), hoặc `--sync_every` đang bật | Tìm `cudaStreamSynchronize` / `cudaMemcpy` D2H trên `nsys`; tắt `--sync_every` cho dòng gốc |
| "perf + sync" và "cudaEvent" lệch nhau nhiều | Máy đang chạy việc khác trên GPU (trình duyệt, game), hoặc GPU hạ xung vì nhiệt | Đóng ứng dụng khác; đo 3 lần lấy trung vị; xem `nvidia-smi -q -d CLOCK` |
| `dem_kernel.py` báo không thấy `ProfilerStep#` | Thiếu `prof.step()` sau mỗi bước, hoặc trace từ công cụ khác | Dùng đúng `--mode torch` của `prof_lab8.py` |
| `dem_kernel.py` đếm 0 kernel | Bản PyTorch đặt `cat` khác cho kernel GPU | Mở JSON, tìm sự kiện có tên GEMM, sửa chuỗi `"kernel"` trong hàm `doc` |
| `nsys` ghi file rỗng hoặc ghi cả chương trình | Thiếu `--capture-range=cudaProfilerApi`, hoặc `--mode` không phải `nsys` | Chép đúng lệnh Bước 4 |
| `nsys` báo không nhận `osrt` trên Windows | Bản Windows không hỗ trợ | Bỏ `osrt` khỏi `-t` |
| `ncu` không bắt được kernel nào | Regex tên sai, sai cú pháp NVTX, `--launch-skip` lớn hơn số lần launch | Chép tên từ `cuda_gpu_kern_sum`; bỏ `--nvtx-include` để thử; giảm `--launch-skip` |
| Lỗi `RuntimeError` về worker hoặc treo khi `num_workers > 0` trên Windows | Thiếu `if __name__ == "__main__":` | `prof_lab8.py` đã có; nếu bạn tự viết lại thì giữ khối này |
| `num_workers` 2 vẫn chậm như 0 | Worker chưa khởi động trong lượt đo, hoặc `cpu_ms` lớn hơn 2 × thời gian GPU | Đã có 10 bước khởi động; thử 4 worker; kiểm `t_data / w` so với `t_gpu` |
| `reduce-overhead` không nhanh hơn ở B = 1 | CUDA Graphs bị bỏ qua (đầu vào đổi hình, op CPU, sửa tensor đầu vào) | Chạy với `TORCH_LOGS=perf_hints,cudagraphs` và đọc lý do |
| Lần chạy đầu với compile rất lâu | Biên dịch Inductor | Bình thường; 10 bước khởi động đã tính đến, đừng đo bước đầu |
| `out of memory` ở B = 64 fp32 | Activation fp32 lớn gấp đôi bf16 | Giảm `--batch_size` cho dòng fp32 và ghi rõ |
| Mac: thời gian gần 0 | Quên `mx.eval` trong vùng bấm giờ | Giữ nguyên `mx.eval(buoc(x, y), ...)` như file |

#### Tiêu chí đạt (Lab 8)

| Tiêu chí | Đạt khi |
| --- | --- |
| Dự đoán trước | Nhật ký có bốn dự đoán của Bước 1, viết trước khi đo, và một dòng "đúng/sai, vì sao" cho mỗi cái |
| Đo đúng | Bảng Bước 2 đủ 5 dòng, trung vị 3 lần; "perf + sync" và "cudaEvent" lệch dưới 5% |
| Chia thời gian | Bảng Bước 3 đủ hai dòng; chỉ ra được khoảng trắng trên trace B = 1 |
| Nhìn cả tiến trình | Bảng Bước 4 đủ; giải thích được vì sao thời gian NVTX phía CPU của `1_forward` ở B = 64 nhỏ hơn thời gian GPU |
| Chẩn đoán | Kết luận chế độ cho B = 64 và B = 1, mỗi kết luận dẫn ba bằng chứng |
| Chữa đúng bệnh | Bảng Bước 5 đủ; một cải tiến `Giữ` cho mỗi B, có số trước và sau; giải thích được vì sao cùng một cách chữa có lợi ở B này mà không ở B kia |
| Một kernel | Số `ncu` của kernel đứng đầu và phép tính Amdahl |
| Mac | `mlx_lab8.py` chạy xong, bảng Bước 7 đủ, chỉ ra điểm chuyển |

## Bài tập có lời giải

Mười hai bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–9 Vừa, Bài 10–12 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mỗi lời giải kết thúc bằng một câu **Khác CPU ở đâu**. Người chỉ có Mac làm được mọi bài; Bài 12 viết riêng cho Mac.

Trạng thái code: `b_so.py`, `b5_gelu.py`, `b6_mirror.py` là python thuần (numpy), **đã chạy thật** trên máy ảo dùng khi viết bài (python 3.13, numpy 2.5.3); output in dưới mỗi bài là output thật và sẽ giống trên máy bạn vì chỉ có số học. `b6_function_loi.py` (cần torch) và `b12_mlx_gelu.py` (cần Mac) **chưa chạy**, chỉ qua `python3 -m py_compile`. Mọi thời gian GPU trong đề bài là **giả định** để tập đọc, hoặc trần lý thuyết từ 448 GB/s, 19,2 TFLOP/s fp32 và 38,4 TFLOP/s bf16 (ước lượng).

Số chuẩn dùng trong mọi bài: tensor ẩn FFN của GPT tuần 10 khi train có hình (M, H) = (64 · 256, 4 · 384) = (16.384, 1.536), n = 25.165.824 phần tử; FLOP một bước train ở B = 64 khoảng 1,41 TFLOP (`tinh_tay.py`); PCIe 3.0 x8 trần 7,88 GB/s; giả định của Bài giảng 2 mục 5: 600 kernel mỗi bước, 8–10 µs CPU mỗi kernel.

File `b_so.py` dùng chung cho Bài 1, 3, 4, 9, 10, 11; mỗi bài chỉ in phần của mình:

```python
# b_so.py — phan so hoc cua Bai 1, 3, 4, 9, 10, 11 (CUDA tuan 15). Python thuan. Moi thoi gian GPU la tran
# ly thuyet hoac GIA DINH ghi ro, khong phai so do.
BW = 448e9

print("Bai 1: chuoi phep tung phan tu tren tensor (M, H) = (16384, 1536), n = 25.165.824")
n = 16384 * 1536
for ten, k_eager, k_gop in (("y = gelu(x + b)", 4, 2),
                            ("y = dropout(gelu(x + b))  (mask 1 byte/pt, eager luu mask)", 6, 2),
                            ("y = x + dropout(gelu(h + b))  (residual)", 7, 3)):
    for kieu, b in (("fp32", 4), ("bf16", 2)):
        te, tg = k_eager * n * b / BW * 1e3, k_gop * n * b / BW * 1e3
        print(f"  {ten:58s} {kieu}: eager {k_eager}n -> {te:.3f} ms, gop {k_gop}n -> {tg:.3f} ms, nhanh {te / tg:.2f} lan")
print("  (dong dropout: eager = add 2n, gelu 2n, dropout doc 1n ghi 1n (+ mask n/4 neu fp32, bo qua) -> lam tron 6n)")

print("\nBai 3: Amdahl voi bang profile GIA DINH cua mot buoc 100 ms")
phan = {"GEMM (cuBLAS)": 62.0, "attention (SDPA)": 14.0, "phan tu (gelu, add, dropout)": 9.0,
        "LayerNorm": 5.0, "AdamW fused": 4.0, "khoang trang GPU ranh": 6.0}
tong = sum(phan.values())
for ten, ms in phan.items():
    p = ms / tong
    print(f"  {ten:32s} {ms:5.1f} ms ({p:5.1%}): x2 -> {1 / ((1 - p) + p / 2):.3f} lan, vo cung -> {1 / (1 - p):.3f} lan")

print("\nBai 4: torch.profiler.schedule (chep logic profiler_schedule_demo.py)")
def schedule(wait, warmup, active, repeat=0, skip_first=0):
    def fn(step):
        if step < skip_first:
            return "NONE"
        step -= skip_first
        num = wait + warmup + active
        if repeat > 0 and step / num >= repeat:
            return "NONE"
        m = step % num
        if m < wait:
            return "NONE"
        if m < wait + warmup:
            return "WARMUP"
        return "RECORD" if m < num - 1 else "RECORD_AND_SAVE"
    return fn
for kw, so_buoc in ((dict(skip_first=5, wait=1, warmup=2, active=3, repeat=1), 12),
                    (dict(skip_first=5, wait=1, warmup=2, active=3, repeat=2), 20),
                    (dict(skip_first=5, wait=1, warmup=2, active=3, repeat=0), 20)):
    f = schedule(**kw)
    a = [f(i) for i in range(so_buoc)]
    print(f"  {kw}, {so_buoc} buoc: ghi {[i for i, x in enumerate(a) if x.startswith('RECORD')]},"
          f" luu sau buoc {[i for i, x in enumerate(a) if x == 'RECORD_AND_SAVE']}")

print("\nBai 9: CUDA Graphs cho decode batch 1 (GIA DINH: K kernel/token, c us CPU moi kernel, g us GPU moi kernel)")
for K, c, g in ((400, 8.0, 3.0), (400, 8.0, 20.0), (1200, 8.0, 3.0)):
    eager = max(K * c, K * g)
    graph = 10.0 + K * g * 1.0          # GIA DINH: launch ca graph ~10 us CPU, GPU chay lien mach
    print(f"  K = {K:4d}, c = {c:.0f} us, g = {g:4.1f} us: eager ~ {eager / 1e3:6.2f} ms/token ({1e6 / eager:6.0f} tok/s),"
          f" graph ~ {graph / 1e3:6.2f} ms ({1e6 / graph:6.0f} tok/s), loi {eager / graph:4.2f} lan")

print("\nBai 10: H2D qua PCIe 3.0 x8 (ly thuyet 7,88 GB/s; GIA DINH pinned 6, pageable 3 GB/s)")
for ten, byte in (("GPT tuan 10: x, y int64, B = 64, T = 256", 2 * 64 * 256 * 8),
                  ("cung batch nhung uint16 (2 B), y tao tren GPU", 64 * 257 * 2),
                  ("anh 224x224x3 float32, B = 256", 256 * 224 * 224 * 3 * 4),
                  ("anh 224x224x3 uint8, B = 256 (chuan hoa tren GPU)", 256 * 224 * 224 * 3)):
    print(f"  {ten:52s} {byte / 1e6:8.2f} MB: " +
          ", ".join(f"{bw / 1e9:.2f} GB/s -> {byte / bw * 1e3:7.3f} ms" for bw in (7.88e9, 6e9, 3e9)))

print("\nBai 11: MFU tu so do GIA DINH (FLOP moi buoc 1,41 TFLOP o B = 64, tinh_tay.py)")
F = 1.41e12
for ten, ms, peak in (("bf16 eager", 140.0, 38.4e12), ("bf16 compile", 112.0, 38.4e12), ("fp32 eager", 260.0, 19.2e12),
                      ("fp32 eager nhung tinh MFU voi dinh bf16", 260.0, 38.4e12)):
    print(f"  {ten:42s} {ms:6.1f} ms -> {F / (ms / 1e3) / 1e12:6.2f} TFLOP/s, MFU {F / (ms / 1e3) / peak:6.1%}")
```

### Bài 1 (Dễ) — Đếm byte khi gộp phép

Trên tensor (M, H) ở trên, tính số byte VRAM và cận dưới thời gian của bản eager (mỗi phép một kernel) và bản gộp (một kernel), fp32 và bf16, cho ba chuỗi: (a) y = GELU(x + b); (b) y = dropout(GELU(x + b)); (c) y = x + dropout(GELU(h + b)) (thêm residual: x là một tensor khác cùng hình). Bỏ qua b và mặt nạ dropout (nhỏ). Bản gộp nhanh hơn bao nhiêu lần?

**Gợi ý.** Eager: mỗi kernel đọc đầu vào, ghi đầu ra. Gộp: chỉ đọc các tensor đầu vào thật và ghi kết quả cuối (Bài giảng 1 mục 1).

**Lời giải.**

```text
Bai 1: chuoi phep tung phan tu tren tensor (M, H) = (16384, 1536), n = 25.165.824
  y = gelu(x + b)                                            fp32: eager 4n -> 0.899 ms, gop 2n -> 0.449 ms, nhanh 2.00 lan
  y = gelu(x + b)                                            bf16: eager 4n -> 0.449 ms, gop 2n -> 0.225 ms, nhanh 2.00 lan
  y = dropout(gelu(x + b))  (mask 1 byte/pt, eager luu mask) fp32: eager 6n -> 1.348 ms, gop 2n -> 0.449 ms, nhanh 3.00 lan
  y = dropout(gelu(x + b))  (mask 1 byte/pt, eager luu mask) bf16: eager 6n -> 0.674 ms, gop 2n -> 0.225 ms, nhanh 3.00 lan
  y = x + dropout(gelu(h + b))  (residual)                   fp32: eager 7n -> 1.573 ms, gop 3n -> 0.674 ms, nhanh 2.33 lan
  y = x + dropout(gelu(h + b))  (residual)                   bf16: eager 7n -> 0.786 ms, gop 3n -> 0.337 ms, nhanh 2.33 lan
  (dong dropout: eager = add 2n, gelu 2n, dropout doc 1n ghi 1n (+ mask n/4 neu fp32, bo qua) -> lam tron 6n)
```

(a) Eager 4n (add 2n, gelu 2n), gộp 2n: nhanh 2 lần, 0,899 so với 0,449 ms ở fp32. (b) Thêm dropout là thêm một kernel đọc 1 ghi 1: eager 6n, gộp vẫn 2n, nhanh 3 lần. (c) Residual thêm một tensor phải đọc (x): eager 7n, gộp 3n, nhanh 2,33 lần. Quy luật: gộp có lợi càng nhiều khi chuỗi càng dài, vì bản gộp chỉ trả cho đầu vào và đầu ra thật. Đây chính là việc `torch.compile` làm cho LayerNorm, residual, dropout. Nhưng nhớ mốc đúng ở Lab 7: nếu bias đã nằm trong epilogue GEMM thì chuỗi (a) chỉ còn GELU, eager đã là 2n và không còn gì để gộp.

**Khác CPU ở đâu:** trên CPU, eager numpy cũng đọc ghi mỗi phép một lượt, nhưng mỗi "kernel" là một vòng lặp C không tốn chi phí khởi chạy. Trên GPU, mỗi kernel còn tốn vài µs CPU để launch, nên gộp vừa bớt byte vừa bớt số lần launch.

### Bài 2 (Dễ) — Bấm giờ sai ở đâu

Bốn cách đo `y = model(x)` trên GPU. Cách nào đúng, cách nào sai, và con số sai thật ra đo cái gì?

```python
# (1)
t0 = time.perf_counter(); y = model(x); t = time.perf_counter() - t0
# (2)
torch.cuda.synchronize(); t0 = time.perf_counter(); y = model(x); torch.cuda.synchronize(); t = time.perf_counter() - t0
# (3)
s.record(); y = model(x); e.record(); t = s.elapsed_time(e)
# (4)
for _ in range(10): model(x)
torch.cuda.synchronize(); s.record()
for _ in range(50): model(x)
e.record(); e.synchronize(); t = s.elapsed_time(e) / 50
```

Một bạn đo bằng cách (1) được 0,9 ms, bằng cách (4) được 14 ms. Bước đó GPU-bound hay CPU-bound?

**Lời giải.** (1) sai: chỉ đo thời gian CPU xếp các kernel vào hàng đợi, kernel có thể chưa chạy xong, thậm chí chưa bắt đầu. (2) đúng về nguyên tắc nhưng chỉ một lần, gồm cả lần chạy đầu (cuBLAS chọn thuật toán, cấp phát); số sẽ lớn và dao động. (3) sai: `elapsed_time` đọc ngay sau `e.record()` khi GPU chưa ghi mốc `e`, PyTorch báo lỗi hoặc trả số vô nghĩa; phải `e.synchronize()` trước. (4) đúng: khởi động 10 lần, mốc ghi trên stream GPU, đồng bộ trước khi đọc, chia trung bình 50 lần. 0,9 ms (CPU xếp việc) so với 14 ms (GPU chạy): tỉ số 0,06, GPU-bound rõ. CPU xếp xong rồi ngồi chờ 13 ms.

**Khác CPU ở đâu:** trên CPU, cách (1) là cách chuẩn và đúng. Trên GPU, cách (1) chính là phép đo "CPU xếp việc" mà Lab 8 dùng để chẩn đoán: số sai cho thời gian chạy, nhưng là số đúng cho câu hỏi "CPU tốn bao nhiêu".

### Bài 3 (Dễ) — Amdahl trên bảng profile

Một bước train 100 ms có bảng chia thời gian **giả định**: GEMM 62 ms, attention (SDPA) 14 ms, phép từng phần tử 9 ms, LayerNorm 5 ms, AdamW fused 4 ms, GPU rảnh (khoảng trắng) 6 ms. (a) Nếu làm mỗi phần nhanh gấp 2 (từng phần riêng), cả bước nhanh lên bao nhiêu? Nếu nhanh vô hạn? (b) Bạn có một tuần. Làm gì trước?

**Lời giải.**

```text
Bai 3: Amdahl voi bang profile GIA DINH cua mot buoc 100 ms
  GEMM (cuBLAS)                     62.0 ms (62.0%): x2 -> 1.449 lan, vo cung -> 2.632 lan
  attention (SDPA)                  14.0 ms (14.0%): x2 -> 1.075 lan, vo cung -> 1.163 lan
  phan tu (gelu, add, dropout)       9.0 ms ( 9.0%): x2 -> 1.047 lan, vo cung -> 1.099 lan
  LayerNorm                          5.0 ms ( 5.0%): x2 -> 1.026 lan, vo cung -> 1.053 lan
  AdamW fused                        4.0 ms ( 4.0%): x2 -> 1.020 lan, vo cung -> 1.042 lan
  khoang trang GPU ranh              6.0 ms ( 6.0%): x2 -> 1.031 lan, vo cung -> 1.064 lan
```

(a) Chỉ GEMM mới cho lợi đáng kể: nhanh gấp 2 thì cả bước 1,45 lần. Phép từng phần tử nhanh vô hạn cũng chỉ 1,10 lần, khoảng trắng 1,06 lần. (b) GEMM đã là cuBLAS, khó làm nhanh hơn bằng tay. Ba việc rẻ theo thứ tự: bật bf16 nếu chưa (GEMM nhanh gấp khoảng 2 lần trên lý thuyết), `torch.compile` (gộp phép từng phần tử và LayerNorm: gom được một phần của 14 ms), tìm nguyên nhân 6 ms khoảng trắng trên `nsys`. Kernel tự viết chỉ đáng làm sau cả ba.

**Khác CPU ở đâu:** Amdahl như nhau. Khác ở chỗ trên GPU có thêm một hạng mục không có trên CPU: "GPU rảnh". Nó không phải op nào, không hiện trong bảng `cuda_time_total`, chỉ thấy trên timeline.

### Bài 4 (Dễ) — Profiler ghi những bước nào

`prof_lab8.py` dùng `schedule(skip_first=5, wait=1, warmup=2, active=3, repeat=1)` và chạy 12 bước. (a) Bước nào được ghi, sau bước nào trace sẵn sàng? (b) Đổi `repeat=2` và chạy 20 bước. (c) `repeat=0` thì sao? (d) Vì sao cần `warmup` dù đã có `skip_first`?

**Lời giải.**

```text
Bai 4: torch.profiler.schedule (chep logic profiler_schedule_demo.py)
  {'skip_first': 5, 'wait': 1, 'warmup': 2, 'active': 3, 'repeat': 1}, 12 buoc: ghi [8, 9, 10], luu sau buoc [10]
  {'skip_first': 5, 'wait': 1, 'warmup': 2, 'active': 3, 'repeat': 2}, 20 buoc: ghi [8, 9, 10, 14, 15, 16], luu sau buoc [10, 16]
  {'skip_first': 5, 'wait': 1, 'warmup': 2, 'active': 3, 'repeat': 0}, 20 buoc: ghi [8, 9, 10, 14, 15, 16], luu sau buoc [10, 16]
```

(a) Bước 8, 9, 10 (đếm từ 0); sau `prof.step()` của bước 10 thì trace được lưu (gọi `on_trace_ready` nếu có). (b) Hai chu kỳ: 8–10 và 14–16. (c) `repeat=0` là lặp mãi: với 20 bước cũng ra 8–10 và 14–16, và nếu vòng lặp dài hơn thì cứ 6 bước lại ghi thêm 3. Với `export_chrome_trace` một lần ở cuối, lặp mãi thường không phải ý bạn. (d) `skip_first` bỏ hẳn các bước đầu (khởi tạo cuBLAS, compile). `warmup` là bước profiler đã bật nhưng bỏ kết quả: bản thân việc bật profiler tốn chi phí lúc đầu, và các bước warmup để chi phí đó không lọt vào số đo.

**Khác CPU ở đâu:** profiler lấy mẫu của CPU (`perf`, py-spy) thường ghi liên tục và rẻ. Trên GPU, torch.profiler ghi mọi sự kiện CUDA với chi phí đáng kể và file lớn nhanh, nên phải chọn đúng vài bước đại diện.

### Bài 5 (Vừa) — Đạo hàm GELU và vì sao gradcheck cần float64

GELU chính xác: GELU(z) = z · Φ(z), với Φ là hàm phân phối chuẩn, Φ(z) = ½(1 + erf(z/√2)). (a) Chứng minh GELU'(z) = Φ(z) + z · φ(z), với φ là mật độ chuẩn. Tính GELU và GELU' tại z = −3, −1, 0, 1, 3. (b) Tính sai phân trung tâm (f(1 + ε) − f(1 − ε)) / 2ε với ε = 10⁻², 10⁻⁴, 10⁻⁶ trong float32 và float64. Giải thích vì sao sai số float32 tăng khi ε nhỏ đi. (c) x có hình (2, 3), b có hình (3,), gy = 1. Tính gx và gb.

**Lời giải.**

(a) Quy tắc tích: (z · Φ(z))' = Φ(z) + z · Φ'(z) = Φ(z) + z · φ(z). Chú ý GELU' âm khi z âm vừa phải (−0,083 tại z = −1) và vượt 1 khi z dương vừa phải (1,083 tại z = 1): GELU không đơn điệu như ReLU.

(b) Sai số của sai phân trung tâm có hai phần: phần cắt cụt tỉ lệ ε² (nhỏ đi khi ε nhỏ) và phần làm tròn cỡ (độ chính xác máy · |f|) / ε (lớn lên khi ε nhỏ). Float32 có độ chính xác cỡ 6 · 10⁻⁸, nên với ε = 10⁻⁶ phần làm tròn cỡ 10⁻¹: sai 4 · 10⁻². Float64 (cỡ 1,1 · 10⁻¹⁶) thì ε = 10⁻⁶ cho sai 4 · 10⁻¹¹. `gradcheck` mặc định dùng ε = 10⁻⁶ và dung sai atol 10⁻⁵, rtol 10⁻³: chỉ float64 mới qua được với backward đúng.

(c) gx = GELU'(x + b) từng phần tử; gb = tổng gx theo các hàng, có hình (3,) như b. Đây là quy tắc chung: tham số được broadcast trong forward thì gradient của nó là tổng theo các chiều đã broadcast.

```python
# b5_gelu.py — Bai 5: GELU chinh xac (erf), dao ham tinh tay, va vi sao gradcheck can float64. Can numpy.
import math
import numpy as np

def gelu(x):
    return 0.5 * x * (1.0 + math.erf(x / math.sqrt(2.0)))

def gelu_dao_ham(x):                     # Phi(x) + x * phi(x)
    Phi = 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))
    phi = math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)
    return Phi + x * phi

print("(a) gia tri va dao ham tai mot vai diem")
for x in (-3.0, -1.0, 0.0, 1.0, 3.0):
    print(f"  x = {x:4.1f}: GELU = {gelu(x):9.5f}, GELU' = {gelu_dao_ham(x):8.5f}")

print("(b) sai phan trung tam (f(x+e) - f(x-e)) / 2e tai x = 1, so voi dao ham dung", f"{gelu_dao_ham(1.0):.10f}")
verf = np.vectorize(math.erf)
for dt in (np.float32, np.float64):
    for e in (1e-2, 1e-4, 1e-6):
        x, eps = dt(1.0), dt(e)
        f = lambda t: dt(0.5) * t * (dt(1) + dt(verf(t / dt(math.sqrt(2.0)))))
        fd = (f(x + eps) - f(x - eps)) / (dt(2) * eps)
        print(f"  {np.dtype(dt).name:7s} eps = {e:.0e}: {float(fd):.10f}, sai so {abs(float(fd) - gelu_dao_ham(1.0)):.1e}")

print("(c) gradient cua b: tong gx theo moi hang; x (2, 3), b (3,), gy = 1")
x = np.array([[0.5, -1.0, 2.0], [1.5, 0.0, -0.5]])
b = np.array([0.1, 0.2, -0.3])
gx = np.vectorize(gelu_dao_ham)(x + b)
print("  gx =\n", np.round(gx, 5))
print("  gb = gx.sum(axis=0) =", np.round(gx.sum(axis=0), 5), " (hinh (3,), khong phai (2, 3))")
```

Kết quả (đã chạy):

```text
(a) gia tri va dao ham tai mot vai diem
  x = -3.0: GELU =  -0.00405, GELU' = -0.01195
  x = -1.0: GELU =  -0.15866, GELU' = -0.08332
  x =  0.0: GELU =   0.00000, GELU' =  0.50000
  x =  1.0: GELU =   0.84134, GELU' =  1.08332
  x =  3.0: GELU =   2.99595, GELU' =  1.01195
(b) sai phan trung tam (f(x+e) - f(x-e)) / 2e tai x = 1, so voi dao ham dung 1.0833154706
  float32 eps = 1e-02: 1.0833024979, sai so 1.3e-05
  float32 eps = 1e-04: 1.0836124420, sai so 3.0e-04
  float32 eps = 1e-06: 1.0430812836, sai so 4.0e-02
  float64 eps = 1e-02: 1.0833033722, sai so 1.2e-05
  float64 eps = 1e-04: 1.0833154694, sai so 1.2e-09
  float64 eps = 1e-06: 1.0833154706, sai so 3.6e-11
(c) gradient cua b: tong gx theo moi hang; x (2, 3), b (3,), gy = 1
  gx =
 [[ 0.92568 -0.0199   1.11532]
 [ 1.12267  0.65747 -0.0199 ]]
  gb = gx.sum(axis=0) = [2.04836 0.63757 1.09542]  (hinh (3,), khong phai (2, 3))
```

**Khác CPU ở đâu:** phép kiểm này giống hệt trên CPU. Khác ở chỗ trên GPU, kernel của bạn thường chỉ có bản fp32, bf16, fp16; nếu nó không có bản float64 thì `gradcheck` không chạy được trên chính kernel đó. Bài giảng 1 dùng `AT_DISPATCH_FLOATING_TYPES` (có double) chính vì lý do này.

### Bài 6 (Vừa) — Tìm lỗi trong autograd.Function

`b6_function_loi.py` viết y = GELU(x + b) bằng `torch.autograd.Function` với tham số `loi` chọn một trong ba lỗi. Tìm ba lỗi, nói cái nào `gradcheck` bắt được, cái nào không, và vì sao. Chạy `b6_mirror.py` (bản numpy, không cần torch) để thấy độ lớn sai số.

```python
# b6_function_loi.py — Bai 6: ba loi trong autograd.Function cho y = GELU(x + b), viet bang op PyTorch
# (khong can kernel) de tap trung vao backward. PC hoac Mac: python b6_function_loi.py (can torch; CHUA CHAY)
import math

import torch


def gelu_grad(z):                                   # GELU'(z) = Phi(z) + z * phi(z), ban erf chinh xac
    return 0.5 * (1 + torch.erf(z / math.sqrt(2))) + z * torch.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)


def gelu_grad_tanh(z):                              # dao ham cua ban XAP XI tanh, khong phai cua erf
    k = math.sqrt(2 / math.pi)
    u = k * (z + 0.044715 * z ** 3)
    t = torch.tanh(u)
    return 0.5 * (1 + t) + 0.5 * z * (1 - t * t) * k * (1 + 3 * 0.044715 * z * z)


class BiasGeluLoi(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, b, loi):
        ctx.loi = loi
        if loi == 3:
            ctx.x, ctx.b = x, b                     # LOI 3: luu bang thuoc tinh, autograd khong theo doi
        else:
            ctx.save_for_backward(x, b)
        return torch.nn.functional.gelu(x + b)

    @staticmethod
    def backward(ctx, gy):
        x, b = (ctx.x, ctx.b) if ctx.loi == 3 else ctx.saved_tensors
        if ctx.loi == 1:
            z = x                                   # LOI 1: quen cong b khi tinh lai z
        else:
            z = x + b
        d = gelu_grad_tanh(z) if ctx.loi == 2 else gelu_grad(z)   # LOI 2: dao ham cua ham khac
        gx = gy * d
        gb = gx.reshape(-1, gx.shape[-1]).sum(0)
        return gx, gb, None                         # mot gradient cho moi dau vao cua forward, ke ca 'loi'


if __name__ == "__main__":
    torch.manual_seed(0)
    for loi in (0, 1, 2):
        x = torch.randn(4, 5, dtype=torch.float64, requires_grad=True)
        b = torch.randn(5, dtype=torch.float64, requires_grad=True)
        ok = torch.autograd.gradcheck(lambda x, b: BiasGeluLoi.apply(x, b, loi), (x, b), raise_exception=False)
        print(f"loi {loi}: gradcheck = {ok}")
    for loi in (0, 3):                              # sua x tai cho sau forward
        x = torch.randn(4, 5, dtype=torch.float64, requires_grad=True)
        b = torch.randn(5, dtype=torch.float64, requires_grad=True)
        xx = x * 1.0                                # tensor trung gian de duoc phep sua tai cho
        y = BiasGeluLoi.apply(xx, b, loi)
        xx.add_(1.0)                                # mot doan code khac vo tinh sua dau vao
        try:
            y.sum().backward()
            print(f"loi {loi} + sua tai cho: backward chay im lang, gradient SAI")
        except RuntimeError as e:
            print(f"loi {loi} + sua tai cho: RuntimeError: {str(e)[:80]}...")
```

**Lời giải.**

1. **Tính lại z = x, quên b.** Đạo hàm lấy sai điểm: sai số cỡ 1, `gradcheck` bắt ngay. Lỗi này hay gặp khi bạn đổi từ lưu z sang lưu x để tiết kiệm bộ nhớ (Bài giảng 1 mục 4) mà quên cộng lại b.
2. **Dùng đạo hàm của GELU xấp xỉ tanh** trong khi forward là GELU chính xác (erf). Sai số cỡ 10⁻³: đủ để `gradcheck` ở float64 bắt (dung sai 10⁻⁵ + 10⁻³ · |giá trị|), nhưng **không** đủ để loss khi train lệch thấy rõ. Đây là lý do phải `gradcheck`, không chỉ nhìn loss giảm.
3. **Lưu bằng `ctx.x = x`** thay vì `save_for_backward`. Nếu một đoạn code khác sửa x tại chỗ sau forward (`x.add_(1)`), backward dùng x đã sửa: gradient sai hẳn và **không có lỗi nào được báo**. Với `save_for_backward`, autograd ghi số phiên bản của tensor và báo `RuntimeError: one of the variables needed for gradient computation has been modified by an inplace operation`. `gradcheck` không bắt được lỗi này vì trong `gradcheck` không ai sửa x tại chỗ.

Phụ: `backward` phải trả **một gradient cho mỗi đầu vào** của `forward`, kể cả đầu vào không phải tensor (`loi`), với `None`. Trả thiếu thì autograd báo lỗi số lượng gradient.

```python
# b6_mirror.py — Bai 6 ban numpy (chay duoc khong can torch): gradient cua tung ban backward so voi sai phan
# trung tam float64, giong gradcheck. python3 b6_mirror.py
import math
import numpy as np

erf = np.vectorize(math.erf)

def gelu(z):
    return 0.5 * z * (1 + erf(z / math.sqrt(2)))

def d_erf(z):
    return 0.5 * (1 + erf(z / math.sqrt(2))) + z * np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)

def d_tanh(z):
    k = math.sqrt(2 / math.pi); t = np.tanh(k * (z + 0.044715 * z ** 3))
    return 0.5 * (1 + t) + 0.5 * z * (1 - t * t) * k * (1 + 3 * 0.044715 * z * z)

def backward(x, b, loi):
    z = x if loi == 1 else x + b
    d = d_tanh(z) if loi == 2 else d_erf(z)
    gx = d                                           # gy = 1 (loss = tong y)
    return gx, gx.sum(0)

rng = np.random.default_rng(0)
x, b = rng.standard_normal((4, 5)), rng.standard_normal(5)
L = lambda x, b: gelu(x + b).sum()
eps = 1e-6
gx_so = np.zeros_like(x)
for i in np.ndindex(x.shape):
    e = np.zeros_like(x); e[i] = eps
    gx_so[i] = (L(x + e, b) - L(x - e, b)) / (2 * eps)
gb_so = np.array([(L(x, b + eps * np.eye(5)[j]) - L(x, b - eps * np.eye(5)[j])) / (2 * eps) for j in range(5)])
for loi, ten in ((0, "dung"), (1, "loi 1: z = x"), (2, "loi 2: dao ham tanh")):
    gx, gb = backward(x, b, loi)
    sx, sb = np.abs(gx - gx_so).max(), np.abs(gb - gb_so).max()
    # gradcheck mac dinh: atol 1e-5, rtol 1e-3
    dat = np.allclose(gx, gx_so, atol=1e-5, rtol=1e-3) and np.allclose(gb, gb_so, atol=1e-5, rtol=1e-3)
    print(f"{ten:22s}: sai so gx {sx:.1e}, gb {sb:.1e} -> {'DAT' if dat else 'TRUOT'}")
x_sua = x + 1.0                                      # loi 3: x bi sua tai cho sau forward
gx, gb = backward(x_sua, b, 0)
print(f"{'loi 3: x bi sua sau fwd':22s}: sai so gx {np.abs(gx - gx_so).max():.1e}, gb {np.abs(gb - gb_so).max():.1e} -> TRUOT, va torch khong bao loi")
```

Kết quả (đã chạy):

```text
dung                  : sai so gx 7.0e-10, gb 1.2e-09 -> DAT
loi 1: z = x          : sai so gx 9.2e-01, gb 2.1e+00 -> TRUOT
loi 2: dao ham tanh   : sai so gx 8.5e-04, gb 9.0e-04 -> TRUOT
loi 3: x bi sua sau fwd: sai so gx 7.2e-01, gb 2.4e+00 -> TRUOT, va torch khong bao loi
```

**Khác CPU ở đâu:** ba lỗi này xảy ra y hệt với `autograd.Function` trên CPU. Khác ở chỗ trên GPU, backward là một kernel riêng bạn tự viết, nên ngoài ba lỗi toán học còn có lỗi chỉ số và lỗi dtype; `gradcheck` vẫn là phép kiểm đầu tiên, nhưng phải chạy trên kernel thật ở float64.

### Bài 7 (Vừa) — Hàm cổng: thiếu kiểm thì chuyện gì xảy ra

Hàm cổng của Bài giảng 1 mục 3 có năm `TORCH_CHECK`: trên GPU, cùng GPU, liền nhau, cùng dtype, b dài đúng bằng chiều cuối của x. Với mỗi lời gọi dưới đây, nói `TORCH_CHECK` nào bắt, và nếu bỏ kiểm đó thì kernel làm gì.

1. `bias_gelu(x.t(), b)` với x hình (H, H).
2. `bias_gelu(x, b)` với x trên GPU, b trên CPU.
3. `bias_gelu(x.bfloat16(), b)` với b float32.
4. `bias_gelu(x, b[:-1])`.
5. `bias_gelu(x[:, 1:], b[1:])` khi kernel nạp bằng `float4`.

**Lời giải.**

1. Liền nhau. Không kiểm: kernel tính chỉ số i % H giả định hàng liền nhau, nhưng `x.t()` có stride (1, H): phần tử ở vị trí bộ nhớ i thật ra thuộc cột i / H, nên bias cộng nhầm cột. Kết quả sai im lặng.
2. Trên GPU. Không kiểm: kernel đọc con trỏ RAM của CPU từ GPU: `an illegal memory access`, và lỗi thường hiện ở lệnh CUDA **sau** đó, làm bạn tìm nhầm chỗ.
3. Cùng dtype. Không kiểm: kernel dispatch theo dtype của x (bf16). Nếu hàm cổng lấy con trỏ bằng `b.data_ptr<scalar_t>()`, chính PyTorch báo lỗi kiểu (hàm này kiểm dtype), nhưng thông báo khó hiểu hơn. Nếu lấy `data_ptr()` không kiểu rồi ép, kernel đọc b float32 như mảng bf16: mỗi số float32 thành hai số bf16 rác, sai im lặng. Lab 7 xử lý bằng cách ép `b.to(h.dtype)` trong hàm Python bọc ngoài.
4. Đúng hình. Không kiểm: kernel đọc b[H − 1], vượt cuối mảng b một phần tử: đọc rác hoặc lỗi truy cập.
5. Hai kiểm của mục căn lề: địa chỉ chia hết cho 16 byte và H chia hết cho 4. `x[:, 1:]` lệch 4 byte và còn không liền nhau. Không kiểm: `misaligned address`.

**Khác CPU ở đâu:** trên CPU, đọc con trỏ sai thường gây segfault ngay tại dòng sai. Trên GPU, lỗi bất đồng bộ: kernel đã được xếp hàng, lỗi chỉ hiện khi một lệnh sau đó đồng bộ. Chạy với `CUDA_LAUNCH_BLOCKING=1` để lỗi hiện đúng chỗ.

### Bài 8 (Vừa) — Chẩn đoán từ ba bảng số

Ba người chạy `prof_lab8.py --mode time` và báo (số **giả định**):

| Người | Cấu hình | CPU xếp việc | perf + sync | GPU bận (dem\_kernel.py) | Khi tăng B gấp đôi |
| --- | --- | --- | --- | --- | --- |
| An | B = 2, bf16, dữ liệu trên GPU | 5,8 ms | 6,1 ms | 38% | ms/bước tăng 8% |
| Bình | B = 64, bf16, memmap, `cpu_ms 60`, `num_workers 0` | 180 ms | 182 ms | 67% | ms/bước tăng 70% |
| Chi | B = 64, bf16, dữ liệu trên GPU | 9 ms | 121 ms | 99% | ms/bước tăng 98% |

Mỗi người đang ở chế độ nào, và nên làm gì trước?

**Lời giải.** An: tỉ số CPU/GPU 0,95, GPU bận 38%, tăng batch gần như miễn phí: **CPU-bound vì kernel nhỏ**. Làm: tăng batch nếu được; nếu không (decode, batch cố định), `torch.compile(mode="reduce-overhead")` để dùng CUDA Graphs. Bình: tỉ số gần 1 nhưng ở 180 ms, GPU bận 67%: CPU bận **chuẩn bị dữ liệu** (60 ms mỗi batch trong tiến trình chính) chứ không bận launch kernel. Phép thử thứ ba của Bài giảng 2 mục 5 (dữ liệu tạo sẵn trên GPU) sẽ nhanh hơn rõ. Làm: `num_workers = 2` trở lên, `pin_memory=True`. Tăng batch làm tăng cả thời gian dữ liệu, nên ms/bước tăng 70%. Chi: tỉ số 0,07, GPU bận 99%, ms/bước tỉ lệ thuận với B: **GPU-bound**. Làm: bf16 đã có; `torch.compile` (mặc định), kiểm MFU, rồi `nsys` + `ncu` cho kernel đứng đầu. CUDA Graphs ở đây gần như vô ích.

**Khác CPU ở đâu:** một chương trình CPU chậm vì dữ liệu hay vì tính toán thì đều hiện ra là "CPU bận 100%". Trên GPU, ba bệnh khác nhau cho ba chữ ký khác nhau trên ba con số, và mỗi bệnh có thuốc riêng.

### Bài 9 (Vừa) — CUDA Graphs cho decode batch 1

Một token decode batch 1 chạy K kernel. CPU tốn c µs xếp mỗi kernel, GPU chạy mỗi kernel g µs (giả định). Với CUDA Graphs, CPU chỉ tốn khoảng 10 µs để launch cả graph, GPU chạy các kernel liền mạch. (a) Tính ms/token và token/s, eager và graph, cho (K, c, g) = (400, 8, 3), (400, 8, 20), (1200, 8, 3). (b) Khi nào graph không có lợi? (c) Graph ghi địa chỉ bộ nhớ lúc capture. Nêu hai việc phải làm đúng khi dùng graph cho decode mỗi token.

**Lời giải.**

```text
Bai 9: CUDA Graphs cho decode batch 1 (GIA DINH: K kernel/token, c us CPU moi kernel, g us GPU moi kernel)
  K =  400, c = 8 us, g =  3.0 us: eager ~   3.20 ms/token (   312 tok/s), graph ~   1.21 ms (   826 tok/s), loi 2.64 lan
  K =  400, c = 8 us, g = 20.0 us: eager ~   8.00 ms/token (   125 tok/s), graph ~   8.01 ms (   125 tok/s), loi 1.00 lan
  K = 1200, c = 8 us, g =  3.0 us: eager ~   9.60 ms/token (   104 tok/s), graph ~   3.61 ms (   277 tok/s), loi 2.66 lan
```

(a) Khi g < c (kernel nhỏ hơn chi phí launch), eager bị chặn bởi CPU: 3,20 ms/token, graph 1,21 ms, lợi 2,6 lần. (b) Khi g ≥ c, GPU đã là bên chậm: (400, 8, 20) không lợi gì. Đây là GPT tuần 10 khi train ở B = 64. (c) Một: đầu vào mới phải `copy_` vào **đúng tensor tĩnh** đã dùng lúc capture, không gán tensor mới (graph vẫn đọc địa chỉ cũ, kết quả sai mà không báo lỗi). Hai: hình phải cố định; KV cache dài dần mỗi token, nên các thư viện suy luận cấp phát trước KV cache cỡ tối đa và bắt sẵn graph cho vài cỡ batch, rồi dùng mask hoặc độ dài truyền vào. Thêm nữa: không có đồng bộ CPU (`.item()`) bên trong vùng capture.

**Khác CPU ở đâu:** trên CPU không có khái niệm "chi phí xếp hàng một phép tính", nên không có gì tương ứng với CUDA Graphs; gần nhất là compiler gộp vòng lặp. Trên GPU, chi phí đó cố định cho mỗi kernel, nên khi kernel nhỏ, bỏ nó đi là lợi lớn nhất có thể có.

### Bài 10 (Khó) — Khi nào PCIe là nút thắt

RTX 5060 trên Ryzen 5 4600G chạy PCIe 3.0 x8: trần 7,88 GB/s; giả định RAM đã ghim đạt 6 GB/s, RAM thường 3 GB/s. (a) Tính thời gian chép mỗi bước cho: batch GPT tuần 10 (x, y int64, B = 64, T = 256); cùng batch nhưng chỉ chép một mảng uint16 B × (T + 1) rồi tách x, y trên GPU; batch ảnh 224 × 224 × 3 float32, B = 256; cùng batch ảnh uint8, chuẩn hoá trên GPU. (b) Với bước GPU 40 ms (giả định), trường hợp nào PCIe có thể thành nút thắt? (c) `non_blocking=True` giúp gì và cần điều kiện gì?

**Lời giải.**

```text
Bai 10: H2D qua PCIe 3.0 x8 (ly thuyet 7,88 GB/s; GIA DINH pinned 6, pageable 3 GB/s)
  GPT tuan 10: x, y int64, B = 64, T = 256                 0.26 MB: 7.88 GB/s ->   0.033 ms, 6.00 GB/s ->   0.044 ms, 3.00 GB/s ->   0.087 ms
  cung batch nhung uint16 (2 B), y tao tren GPU            0.03 MB: 7.88 GB/s ->   0.004 ms, 6.00 GB/s ->   0.005 ms, 3.00 GB/s ->   0.011 ms
  anh 224x224x3 float32, B = 256                         154.14 MB: 7.88 GB/s ->  19.561 ms, 6.00 GB/s ->  25.690 ms, 3.00 GB/s ->  51.380 ms
  anh 224x224x3 uint8, B = 256 (chuan hoa tren GPU)       38.54 MB: 7.88 GB/s ->   4.890 ms, 6.00 GB/s ->   6.423 ms, 3.00 GB/s ->  12.845 ms
```

(a) GPT tuần 10: 0,26 MB, 0,03–0,09 ms, không đáng kể so với bước 75–125 ms. Ảnh float32: 154 MB, 20–51 ms: bằng nửa đến hơn cả bước GPU. Ảnh uint8: 4 lần ít byte hơn, 5–13 ms. (b) Ảnh float32 với RAM thường (51 ms > 40 ms): PCIe thành nút thắt nếu chép không chồng với tính toán. Chữa: chép uint8 và chuẩn hoá trên GPU (bớt 4 lần byte), ghim RAM, và chép batch sau trong lúc GPU tính batch này. (c) `non_blocking=True` cho phép CPU đi tiếp ngay sau khi xếp lệnh chép, để chép chồng với kernel trước đó trên GPU, nhưng chỉ khi nguồn là RAM đã ghim (`pin_memory`). Từ RAM thường, driver phải chép qua vùng đệm ghim tạm và lệnh vẫn chặn CPU (Hiểu lầm thường gặp của Bài giảng 2).

**Khác CPU ở đâu:** trên CPU, dữ liệu đã ở RAM là xong. Trên PC có GPU rời, mọi byte phải đi qua một đường ống hẹp hơn VRAM gần 60 lần (7,88 so với 448 GB/s). Trên Mac M3 thì đường ống này không tồn tại vì bộ nhớ hợp nhất.

### Bài 11 (Khó) — MFU từ số đo và vì sao fp32 "MFU cao hơn"

Bước train GPT tuần 10 ở B = 64 có FLOP khoảng 1,41 TFLOP. Ba số đo **giả định**: bf16 eager 140 ms, bf16 + compile 112 ms, fp32 eager 260 ms. (a) Tính TFLOP/s đạt được và MFU (bf16 so với 38,4, fp32 so với 19,2). (b) fp32 có MFU 28%, cao hơn bf16 eager 26%. Bạn có nên chuyển về fp32 không? (c) Nếu báo MFU của fp32 với đỉnh bf16 thì ra bao nhiêu, và cách báo nào đúng?

**Lời giải.**

```text
Bai 11: MFU tu so do GIA DINH (FLOP moi buoc 1,41 TFLOP o B = 64, tinh_tay.py)
  bf16 eager                                  140.0 ms ->  10.07 TFLOP/s, MFU  26.2%
  bf16 compile                                112.0 ms ->  12.59 TFLOP/s, MFU  32.8%
  fp32 eager                                  260.0 ms ->   5.42 TFLOP/s, MFU  28.2%
  fp32 eager nhung tinh MFU voi dinh bf16     260.0 ms ->   5.42 TFLOP/s, MFU  14.1%
```

(a) bf16 eager 10,1 TFLOP/s, MFU 26%; compile 12,6 TFLOP/s, 33%; fp32 5,4 TFLOP/s, 28%. (b) Không. MFU là tỉ lệ so với **đỉnh của chính kiểu số đó**; câu hỏi của bạn là thời gian mỗi bước, và bf16 nhanh hơn 1,86 lần (140 so với 260 ms). MFU fp32 cao hơn vì đỉnh fp32 thấp hơn, nên phần không phải matmul (LayerNorm, softmax, phép từng phần tử: không được bf16 làm nhanh gấp đôi) chiếm tỉ lệ nhỏ hơn. (c) 14% nếu chia cho 38,4. Cách đúng: ghi rõ kiểu số và đỉnh dùng để chia, và khi so hai cấu hình thì so ms/bước hoặc token/s, không so MFU khác mẫu số. Thêm nữa, 38,4 là ước lượng (NVIDIA không công bố cho 5060), nên mọi MFU bf16 trên máy này cũng là ước lượng.

**Khác CPU ở đâu:** trên CPU, đỉnh fp32 và fp64 lệch 2 lần qua độ rộng SIMD, và ít ai báo MFU. Trên GPU có nhiều đỉnh khác nhau cho từng kiểu số (fp32 CUDA core, tf32, bf16, fp8 Tensor Core), nên một con số MFU không kèm mẫu số là vô nghĩa.

### Bài 12 (Khó) — Trên Mac: ba cách viết bias+GELU và trần 100 GB/s

(a) Trên M3 thường (100 GB/s), tính trần của y = GELU(x + b) fp32 với n = 25.165.824: bản gộp 2n và bản từng phép 4n. (b) Chạy `b12_mlx_gelu.py`: đo eager (`nn.gelu_approx(x + b)`), `mx.compile` của cùng hàm, và kernel Metal tự viết (chép `FWD_SRC` của Bài giảng 1 mục 7). Tính GB/s hiệu dụng theo 2n. (c) Nếu kernel Metal không nhanh hơn `mx.compile`, điều đó nói gì?

**Lời giải.**

(a) 2n · 4 B = 201 MB → 2,01 ms; 4n → 4,03 ms. Gấp 4,5 lần trần của RTX 5060 (0,449 ms) vì tỉ số băng thông 448 / 100.

(b) Chưa chạy (máy viết bài không có Mac). Dự đoán: eager gần 4n (hai kernel: cộng, rồi GELU xấp xỉ tanh nhiều phép, có thể còn hơn nếu MLX không tự gộp các phép trong `gelu_approx`); `mx.compile` gộp thành một kernel, gần 2n; kernel Metal cũng 2n. Dòng nào vượt 100 GB/s hiệu dụng là đo sai (thiếu `mx.eval`).

```python
# b12_mlx_gelu.py — Bai 12 tren Mac M3: y = GELU(x + b) bang ba cach (eager, mx.compile, mx.fast.metal_kernel),
# do dung bang mx.eval, so voi tran 100 GB/s. pip install mlx ; python b12_mlx_gelu.py
# CHUA CHAY (may viet bai khong co Mac); da qua py_compile. Kernel Metal chep tu FWD_SRC cua Bai giang 1 muc 7 (GELU tanh).
import time

import mlx.core as mx
import mlx.nn as nn

M, H = 16384, 1536
n = M * H
BW = 100e9
x = mx.random.normal((M, H))
b = mx.random.normal((H,))
mx.eval(x, b)

SRC = """
    uint i = thread_position_in_grid.x;          // grid = dung n luong, khong can kiem bien
    uint H = b_shape[0];                         // b_shape: MLX tu them vi nguon co dung
    T z = x[i] + b[i % H];
    T u = T(0.7978845608028654) * (z + T(0.044715) * z * z * z);
    y[i] = T(0.5) * z * (T(1) + metal::tanh(u));
"""
k = mx.fast.metal_kernel(name="bias_gelu_b12", input_names=["x", "b"], output_names=["y"], source=SRC)


def metal(x, b):
    return k(inputs=[x, b], template=[("T", x.dtype)], grid=(x.size, 1, 1), threadgroup=(256, 1, 1),
             output_shapes=[x.shape], output_dtypes=[x.dtype])[0]


def eager(x, b):
    return nn.gelu_approx(x + b)


def do(f, iters=20):
    for _ in range(3):
        mx.eval(f(x, b))
    t = []
    for _ in range(iters):
        t0 = time.perf_counter()
        mx.eval(f(x, b))
        t.append(time.perf_counter() - t0)
    t.sort()
    return t[len(t) // 2]


print(f"tran: gop 2n = {2 * n * 4 / BW * 1e3:.2f} ms, tung phep 4n = {4 * n * 4 / BW * 1e3:.2f} ms (fp32, 100 GB/s)")
ref = eager(x, b)
for ten, f in (("eager", eager), ("mx.compile", mx.compile(eager)), ("metal_kernel", metal)):
    t = do(f)
    sai = mx.abs(f(x, b) - ref).max().item()
    print(f"{ten:12s}: {t * 1e3:7.3f} ms, {2 * n * 4 / t / 1e9:6.1f} GB/s hieu dung (theo 2n), sai so {sai:.1e}")
```

(c) Cùng một bài học như Lab 7 trên PC: khi compiler đã gộp được chuỗi phép, kernel tự viết không bớt được byte nào. Kernel tự viết chỉ đáng khi bạn cần thứ compiler không tự làm (gộp với phép tổng gb của backward, dùng shared memory theo cách đặc biệt), và Metal capture là chỗ kiểm xem compile đã sinh mấy kernel.

**Khác CPU ở đâu:** trên Mac, CPU và GPU cùng đọc một bộ nhớ 100 GB/s, nên chạy phép từng phần tử này trên CPU bằng numpy cũng bị chặn bởi gần cùng một trần; GPU M3 thắng chủ yếu nhờ chạy được nhiều luồng hơn để bão hoà băng thông. Trên PC, RTX 5060 có trần riêng 448 GB/s, xa hơn hẳn RAM của CPU.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Kernel gộp "nhanh gấp 2" bản gốc | So với `F.gelu(x + b)` thay vì `F.gelu(fc(x))`; bias đã nằm trong epilogue GEMM | Luôn so với mốc đúng và với `torch.compile` (Bài 1; Lab 7) |
| Thời gian nhỏ đến vô lý | Bấm giờ không đồng bộ; đọc `elapsed_time` khi event chưa xong | `synchronize` hoặc `cudaEvent` + `e.synchronize()`; bỏ bước khởi động (Bài 2) |
| Tối ưu một kernel mà bước không nhanh hơn | Kernel chiếm phần nhỏ (Amdahl), hoặc bước đang CPU-bound | Profile trước; tính 1 / (1 − p) trước khi viết code (Bài 3, Bài 8) |
| Trace rỗng hoặc ghi nhầm bước | Thiếu `prof.step()`, hoặc `schedule` ghi bước khác bạn tưởng | Chạy logic `schedule` bằng python trước (Bài 4) |
| `gradcheck` False dù backward đúng | Tensor float32 | float64, ε = 10⁻⁶ mặc định (Bài 5) |
| `gradcheck` True nhưng gradient khi train sai | Lưu tensor bằng `ctx.x`, rồi tensor bị sửa tại chỗ | `save_for_backward` để autograd kiểm phiên bản (Bài 6) |
| Sai số gradient cỡ 10⁻³ ổn định | Đạo hàm của biến thể khác (tanh so với erf) | Forward và backward cùng một công thức; so với `F.gelu(..., approximate=...)` đúng loại (Bài 6) |
| Bias cộng nhầm cột, không có lỗi | Tensor không liền nhau (`x.t()`, lát cắt) | `TORCH_CHECK(x.is_contiguous())` hoặc kernel nhận stride (Bài 7) |
| `illegal memory access` hiện ở dòng sau kernel | Lỗi bất đồng bộ: tensor trên CPU, b ngắn, chỉ số sai | `CUDA_LAUNCH_BLOCKING=1`; đủ năm `TORCH_CHECK` (Bài 7) |
| GPU bận thấp, ms/bước gần như không đổi khi tăng B | CPU-bound vì kernel nhỏ | Tăng batch; `torch.compile(mode="reduce-overhead")` (Bài 8, Bài 9) |
| GPU bận thấp, ms/bước tăng theo B dù kernel lớn | DataLoader trong tiến trình chính | `num_workers` ≥ 2, `pin_memory=True`, tiền xử lý trước (Bài 8) |
| CUDA Graphs ra kết quả sai, không lỗi | Gán tensor mới thay vì `copy_` vào tensor tĩnh | `static_x.copy_(x_moi)` trước `g.replay()` (Bài 9) |
| Chép H2D chiếm gần cả bước | Gửi float32 to qua PCIe 3.0 x8, RAM không ghim | Gửi uint8 hoặc uint16, chuẩn hoá trên GPU; `pin_memory` + `non_blocking` (Bài 10) |
| MFU fp32 "cao hơn" bf16 | Mỗi kiểu số chia cho đỉnh riêng | So ms/bước; ghi rõ mẫu số của MFU (Bài 11) |
| Mac: thời gian gần 0 | Thiếu `mx.eval` trong vùng bấm giờ | `mx.eval(f(x))` trong vòng đo (Bài 12) |

## Câu hỏi tự kiểm tra

Mười hai câu: Câu 1–6 bám Bài giảng 1, Câu 7–11 bám Bài giảng 2, Câu 12 bám hai lab. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu không lặp bài tính của mục Bài tập; dòng "Nối với" chỉ mục cần đọc lại nếu trả lời sai. Mọi con số trong đáp án đã được kiểm lại bằng python; số của RTX 5060 vẫn là số lý thuyết, ước lượng hoặc giả định như trong bài giảng.

### Câu 1. Kernel bias+GELU gộp bớt được bao nhiêu byte so với `F.gelu(x + b)`, và bao nhiêu so với `F.gelu(fc(x))` trong GPT? Vì sao hai câu trả lời khác nhau?

Nối với: Bài giảng 1 mục 1; Lab 7.

**Đáp án mẫu.** So với `F.gelu(x + b)` (hai kernel: cộng, rồi GELU), bản gộp bớt từ 4n xuống 2n ở forward, nhanh 2 lần trên lý thuyết. So với `F.gelu(fc(x))` thì không bớt được gì: `nn.Linear` có bias trên GPU thường gọi cuBLASLt với epilogue cộng bias, nên bias được cộng ngay khi GEMM ghi kết quả. Bản gốc là GEMM ghi h (có bias) rồi GELU đọc h ghi a: 2n. Bản của ta là GEMM ghi h (không bias) rồi kernel đọc h ghi a: cũng 2n. Backward cả hai đều 4n. Bài học: phải so với cách PyTorch thật sự chạy, không so với cách bạn tưởng nó chạy.

### Câu 2. `load_inline` làm những gì giữa chuỗi mã nguồn bạn đưa và hàm Python bạn gọi được? Vì sao lần đầu chậm còn lần sau nhanh?

Nối với: Bài giảng 1 mục 2.

**Đáp án mẫu.** Nó ghi chuỗi C++ và CUDA ra file trong thư mục build, tự chèn các dòng `#include` cần thiết (ví dụ `torch/extension.h`), và nếu bạn truyền `functions` thì tự sinh khối `PYBIND11_MODULE` với một `m.def` cho mỗi hàm. Sau đó nó gọi `ninja` để biên dịch bằng `nvcc` (phần `.cu`) và trình biên dịch C++ (phần `.cpp`), liên kết thành một thư viện chia sẻ rồi nạp vào Python. Lần đầu phải biên dịch, mất khoảng một đến vài phút. Lần sau, nếu mã nguồn và cờ không đổi, nó dùng lại bản đã build trong cache nên nạp gần như ngay. Vì thế `nvcc` của máy phải cùng bản CUDA với `torch.version.cuda`.

### Câu 3. Hàm cổng lấy stream nào để launch kernel, và chuyện gì xảy ra nếu bạn launch trên stream mặc định `0` thay vì stream hiện tại?

Nối với: Bài giảng 1 mục 3.

**Đáp án mẫu.** Hàm cổng phải dùng stream hiện tại mà PyTorch đang dùng (`at::cuda::getCurrentCUDAStream()`), launch kernel với tham số thứ tư là stream đó. PyTorch có thể chạy op trên stream khác stream mặc định: khi người dùng mở `torch.cuda.stream(s)`, khi CUDA Graphs đang capture, hoặc khi một thư viện chồng chép và tính toán. Launch trên stream 0 thì kernel của bạn không còn xếp đúng thứ tự với các op trước và sau nó: có thể đọc h trước khi GEMM ghi xong (sai số ngẫu nhiên), và khi CUDA Graphs đang capture thì lời launch ngoài stream capture làm hỏng việc capture.

### Câu 4. Vì sao backward của kernel bias+GELU lưu x (hoặc h) chứ không lưu z = x + b? Đổi lại phải trả gì?

Nối với: Bài giảng 1 mục 4.

**Đáp án mẫu.** Backward cần GELU'(z), nên phải có z hoặc thứ tính lại được z. Lưu z nghĩa là forward phải ghi thêm một tensor n phần tử (thêm byte, thêm VRAM), trong khi x đã được giữ sẵn cho backward của phép trước (GEMM cần đầu vào của nó). Lưu x và tính lại z = x + b trong backward chỉ tốn một phép cộng trong thanh ghi, gần như miễn phí với kernel bị chặn bởi bộ nhớ. Đổi lại, backward phải nhớ cộng b (Bài tập 6, lỗi 1), và gradient của b phải là tổng gx theo các hàng, hình (H,).

### Câu 5. `gradcheck` kiểm điều gì, và `opcheck` kiểm điều gì? Một op qua `opcheck` có chắc backward đúng không?

Nối với: Bài giảng 1 mục 5 và 6.

**Đáp án mẫu.** `gradcheck` so gradient từ backward của bạn với gradient tính bằng sai phân hữu hạn, trên tensor float64 nhỏ: nó kiểm **toán học** của backward. `opcheck` kiểm **việc đăng ký op**: schema khai đúng (op có sửa đầu vào tại chỗ không), bản fake trả đúng hình và dtype để `torch.compile` truy vết được mà không chạy kernel, autograd đăng ký đúng, op chạy được trong các chế độ mà compile dùng (ví dụ `test_aot_dispatch`). Qua `opcheck` không chứng minh gradient đúng; phải qua cả hai.

### Câu 6. Bạn đăng ký op với `torch.library`, có bản fake. Vì sao `torch.compile(kernel)` vẫn khó nhanh hơn `torch.compile(gốc)` trong Lab 7?

Nối với: Bài giảng 1 mục 6; Lab 7 Bước 5.

**Đáp án mẫu.** Với op đã đăng ký, compile coi nó là hộp kín: biết hình và dtype đầu ra nhờ bản fake, nhưng không biết bên trong làm gì, nên không gộp được nó với các phép xung quanh. Bản gốc thì compile nhìn thấy GELU và backward của nó (`gelu_backward`, phép tổng cho gradient bias) như các phép thường, nên có thể gộp chúng với nhau và với phép kế bên. Op tự viết còn chặn đúng chỗ mà compile có thể gộp. Vì vậy op tự viết chỉ nên dùng khi nó làm được điều compile không làm được.

### Câu 7. "GPU-Util 98% trong `nvidia-smi`, vậy GPU đang được dùng tốt." Sai ở đâu? Hỏi câu nào thay?

Nối với: Bài giảng 2 mục 5.

**Đáp án mẫu.** GPU-Util chỉ là tỉ lệ thời gian có **ít nhất một** kernel đang chạy, không phải tỉ lệ SM hay tỉ lệ băng thông được dùng. Một kernel nhỏ chạy trên 1 SM trong 30 SM vẫn tính là "bận". GPU-Util thấp là dấu hiệu chắc chắn GPU đói; GPU-Util cao không chứng minh gì. Câu hỏi đúng: MFU bao nhiêu (FLOP thật / thời gian / đỉnh), kernel đứng đầu đạt bao nhiêu % "Compute (SM) Throughput" và "Memory Throughput" trong `ncu`, và timeline có khoảng trắng không.

### Câu 8. Vì sao quy trình chuẩn là `nsys` trước, `ncu` sau? Điều gì xảy ra nếu bạn chạy `ncu` cho cả bước train?

Nối với: Bài giảng 2 mục 3 và 4.

**Đáp án mẫu.** `nsys` ghi cả tiến trình trên một trục thời gian, nhẹ (không chạy lại kernel), trả lời "thời gian đi đâu, ai chờ ai, kernel nào đáng soi". `ncu` chạy lại **từng** kernel nhiều lần để đọc bộ đếm phần cứng, trả lời "kernel này dùng phần cứng được bao nhiêu". Chạy `ncu` cho cả bước train với hàng trăm kernel mỗi bước thì rất chậm, file rất lớn, và phần lớn số liệu là của kernel không đáng tối ưu. Hơn nữa thời gian đo dưới `ncu` không phản ánh chạy thường. Nên khoanh bằng `--kernel-name`, `--nvtx-include`, `--launch-skip`, `--launch-count` sau khi `nsys` chỉ ra kernel đứng đầu.

### Câu 9. Bước train của bạn CPU-bound. Ba nguyên nhân thường gặp là gì, và mỗi nguyên nhân để lại dấu vết gì trên timeline?

Nối với: Bài giảng 2 mục 5.

**Đáp án mẫu.** (1) Kernel nhỏ (batch nhỏ, nhiều phép từng phần tử): hàng GPU có kernel mảnh, khoảng trắng đều giữa các kernel; chữa bằng tăng batch, compile, CUDA Graphs. (2) Python overhead và đồng bộ thừa: hàng CPU kín các khối `aten::`; khoảng trắng ngay sau `cudaStreamSynchronize` hoặc memcpy D2H (dấu vết của `.item()`, `print(tensor)`, `if tensor`); chữa bằng bỏ đồng bộ, compile, fused optimizer. (3) DataLoader: khoảng trắng lớn ở đầu mỗi bước, luồng chính bận đọc và xử lý dữ liệu; chữa bằng `num_workers` > 0, `pin_memory`, tiền xử lý trước.

### Câu 10. CUDA Graphs làm gì để giảm chi phí, và ba điều kiện nào code phải thoả để capture được?

Nối với: Bài giảng 2 mục 6.

**Đáp án mẫu.** CUDA Graphs ghi lại một chuỗi kernel cùng tham số của chúng (kể cả địa chỉ bộ nhớ) một lần, rồi mỗi lần sau chỉ cần một lệnh launch cả chuỗi: chi phí CPU từ K lần xếp kernel xuống một lần. Điều kiện: (1) hình tensor cố định giữa các lần chạy; (2) không đồng bộ CPU trong vùng capture (không `.item()`, không op chạy trên CPU phụ thuộc kết quả GPU); (3) địa chỉ bộ nhớ cố định: đầu vào phải `copy_` vào tensor tĩnh đã dùng khi capture, không cấp phát tensor mới. Với `torch.compile(mode="reduce-overhead")`, vi phạm điều kiện thường làm CUDA Graphs bị bỏ qua âm thầm; xem bằng `TORCH_LOGS=perf_hints,cudagraphs`.

### Câu 11. RTX 5060 là card PCIe 5.0 x8. Trên Ryzen 5 4600G thì băng thông chép CPU sang GPU tối đa bao nhiêu, vì sao? `non_blocking=True` giúp gì và khi nào không giúp?

Nối với: Bài giảng 2 mục 3 (`pcie_bw_demo.py`, `h2d_bw_demo.py`).

**Đáp án mẫu.** Ryzen 5 4600G là APU Renoir, chỉ hỗ trợ PCIe 3.0, nên link chạy ở 3.0 x8: 8 GT/s × 8 làn, mã hoá 128b/130b, trần khoảng 7,88 GB/s; thực tế thấp hơn vì phần đầu gói tin. Kiểm bằng `nvidia-smi` (thế hệ và số làn đang chạy) và `h2d_bw_demo.py`. `non_blocking=True` cho CPU đi tiếp sau khi xếp lệnh chép, để việc chép chồng với tính toán đang chạy, nhưng chỉ khi nguồn là RAM đã ghim (`pin_memory`). Từ RAM thường, driver phải chép qua vùng đệm ghim tạm và lệnh vẫn chặn CPU. Với batch GPT tuần 10 (262 KB) thì chuyện này không quan trọng; với batch ảnh float32 hàng trăm MB thì quan trọng.

### Câu 12. Hai lab của tuần cho hai kết luận nghe có vẻ trái nhau: kernel của Lab 7 đúng nhưng "không đáng giữ", còn một dòng `--compile reduce-overhead` ở Lab 8 có thể làm B = 1 nhanh hẳn. Giải thích bằng một nguyên tắc chung.

Nối với: Lab 7 Kết quả kỳ vọng; Lab 8 Bước 5.

**Đáp án mẫu.** Nguyên tắc: chỉ tối ưu được bên đang chậm, và chỉ được phần nó chiếm (Amdahl). Ở Lab 7, bước train B = 64 GPU-bound, và phần GELU chỉ chiếm khoảng 18% trần dưới của FFN; kernel tự viết lại không bớt byte nào so với mốc đúng, nên p nhỏ và s ≈ 1: không lợi. Ở Lab 8 với B = 1, bước CPU-bound: GPU rảnh phần lớn thời gian vì CPU xếp kernel không kịp. CUDA Graphs nhắm đúng bên chậm (CPU) và đúng phần lớn nhất của nó (chi phí launch), nên lợi lớn. Áp cùng cách chữa sang chỗ kia thì vô ích: CUDA Graphs ở B = 64 gần như không đổi, kernel nhanh hơn ở B = 1 cũng không đổi vì GPU vốn đang chờ.

## Nguồn đọc thêm

Các link dưới đây đã được mở khi viết hai bài giảng (ngày 5–6/11/2026) hoặc khi viết mục này (19/11/2026), trừ hai link ghi "chưa mở toàn trang": hai link đó mới được kiểm qua kết quả tìm kiếm ngày 19/11/2026. Mỗi dòng ghi nên đọc phần nào và dùng cho câu nào.

- [PyTorch — Custom C++ and CUDA Operators](https://docs.pytorch.org/tutorials/advanced/cpp_custom_ops.html): đọc phần định nghĩa op bằng `TORCH_LIBRARY`, đăng ký bản CUDA, thêm hỗ trợ `torch.compile` bằng bản fake và thêm autograd; đây là con đường của Bài giảng 1 mục 6 (Câu 5, 6).
- [PyTorch — Custom Operators (trang tổng)](https://docs.pytorch.org/tutorials/_sources/advanced/custom_ops_landing_page.rst.txt): bảng chọn giữa custom op Python, custom op C++/CUDA và `autograd.Function`; đọc để biết khi nào không cần đăng ký op (Câu 5, 6).
- [Hendrycks, Gimpel — Gaussian Error Linear Units (arXiv 1606.08415)](https://arxiv.org/abs/1606.08415): bài gốc định nghĩa GELU = x · Φ(x) và dạng xấp xỉ tanh; dùng cho Bài tập 5, 6 và lý do bản Mac dùng xấp xỉ (Câu 4).
- [NVIDIA — Nsight Systems User Guide](https://docs.nvidia.com/nsight-systems/UserGuide) và [Post-Collection Analysis Guide](https://docs.nvidia.com/nsight-systems/AnalysisGuide/): đọc mục CLI `profile` (các cờ `-t`, `--capture-range`) và các báo cáo `nvtx_sum`, `cuda_gpu_kern_sum`, `cuda_api_sum` của `nsys stats` (Câu 8, 9; Lab 8 Bước 4).
- [NVIDIA — Nsight Compute CLI](https://docs.nvidia.com/nsight-compute/NsightComputeCli/index.html): đọc mục NVTX Filtering và các cờ `--kernel-name`, `--launch-skip`, `--launch-count`, `--section` (Câu 8; Lab 8 Bước 6).
- [PyTorch Blog — Accelerating PyTorch with CUDA Graphs](https://pytorch.org/blog/accelerating-pytorch-with-cuda-graphs/): bài giới thiệu CUDA Graphs trong PyTorch (từ v1.10, bắt graph bằng stream capture) và hình so sánh năm lần launch riêng với một lần launch cả graph. Chưa mở toàn trang khi viết mục này (Câu 10; Bài tập 9).
- [NVIDIA — CUDA Graph Best Practice for PyTorch](https://docs.nvidia.com/dl-cuda-graph/latest): hướng dẫn dài của NVIDIA: cơ bản về CUDA Graphs, tích hợp với PyTorch (`torch.cuda.graph`, `make_graphed_callables`, CUDA Graphs tự động qua `torch.compile` ở trang PyTorch Integration), viết code không đồng bộ, mẫu động, và mục gỡ lỗi khi capture hỏng (Câu 10, 12).
- [Perfetto UI](https://ui.perfetto.dev): mở trace JSON của torch.profiler; đọc phần hướng dẫn điều hướng timeline (phím W/A/S/D) trước khi làm Lab 8 Bước 3 (Câu 9).
- [MLX — Custom Metal Kernels](https://ml-explore.github.io/mlx/build/html/dev/custom_metal_kernels.html) và [MLX — Compilation](https://ml-explore.github.io/mlx/build/html/usage/compile.html): đọc `mx.fast.metal_kernel`, `mx.custom_function` với VJP, rồi mục Compiling Training Graphs: biên dịch một bước train với `inputs` và `outputs` là trạng thái của model và optimizer, đúng mẫu của `mlx_lab8.py`. Trang Compilation chưa mở toàn trang khi viết mục này (Bài tập 12; Lab 8 Bước 7).
