# CUDA tuần 12 — Bộ nhớ, roofline và reduction

## Tổng quan CUDA tuần 12

Tuần này bạn học cách dùng bộ nhớ GPU cho đúng, đo được một kernel đang bị chặn bởi bộ nhớ hay bởi sức tính, rồi dùng tất cả cho một bài toán: cộng 2²⁶ số float thành một. Cùng lúc, tuần 12 của lộ trình AI nói về KV cache và vì sao sinh token (decode) bị giới hạn bởi băng thông; phần CUDA cho bạn công cụ để tính chuyện đó bằng số. Điểm cần nhớ xuyên suốt: trên CPU, cache và compiler lo hộ việc dữ liệu đi đường nào; trên GPU, luồng nào đọc ô nào và ô nào nằm ở tầng nào là việc của người viết kernel.

### Mục tiêu đầu ra

Cuối tuần, bạn làm được và giải thích được:

1. **GPU không thắng nhờ bộ nhớ nhanh hơn từng lần đọc.** L1 của GPU khoảng 14 ns (ước lượng), L1 của CPU khoảng 1,5 ns; DRAM hai bên cùng cỡ vài trăm ns. Nói được GPU thắng nhờ băng thông và nhiều warp, và vì sao mọi kỹ thuật tuần này là đổi một lần đọc ở tầng chậm thành nhiều lần đọc ở tầng nhanh.
2. **"Đọc liền nhau" là chuyện của 32 luồng trong một lệnh, không phải của một luồng theo thời gian.** Tính được số sector 32 byte một warp chạm và hiệu suất của một lệnh đọc; chỉ ra vì sao chia mảng thành đoạn liền kiểu OpenMP lại thành stride lớn trên GPU, và vì sao từ stride 8 (float) hiệu suất chạm đáy 12,5%.
3. **Shared memory là bộ nhớ nhanh do bạn tự quản lý, CPU không có thứ tương đương.** Nói được 32 bank là gì, vì sao đọc cột của `tile[32][32]` phải xếp hàng 32 lượt còn cả warp đọc cùng một ô thì không, và sửa bằng một cột đệm. Đọc được ba bản chuyển vị trong `transpose.cu` (naive, shared, shared + padding) và biết `__syncthreads()` chỉ đồng bộ trong một block.
4. **L2 to nhưng chia mỗi luồng thì rất nhỏ.** RTX 5060 có L2 32 MB cho tới 46.080 luồng sống, khoảng 728 B mỗi luồng, so với khoảng 683 KB mỗi luồng của L3 8 MB trên Ryzen 5 4600G. Nhận ra benchmark ra hơn 448 GB/s là đang đo L2, không phải DRAM.
5. **Tài nguyên của SM bị chia cố định khi block được xếp vào.** Tính occupancy theo cả bốn giới hạn (48 warp, 32 block, 64K thanh ghi, 100 KB shared mỗi SM) và tìm giới hạn nhỏ nhất; giải thích ví dụ 42 thay vì 40 thanh ghi (block 256) kéo occupancy từ 100% xuống 83%. Trên CPU, số luồng phần cứng cố định và không phụ thuộc code.
6. **Trên GPU, nhích điểm sang phải trên roofline là việc của bạn.** Đặt được vadd, saxpy, reduction, decode batch 1 và matmul lên roofline của RTX 5060 (điểm gãy FP32 khoảng 43 FLOP/byte) và nói kernel nào bị chặn bởi bộ nhớ. Biết Tensor Core chỉ nâng mái ngang, không giúp kernel nằm trên đoạn xiên.
7. **Đo theo từng kernel bằng Nsight Compute.** Đọc được `dram__throughput` và occupancy achieved so với theoretical; biết `ncu` chạy lại kernel nhiều lần nên dùng `cudaEvent` để lấy thời gian và `ncu` để hỏi vì sao. Câu hỏi đầu tiên trên GPU là "đạt bao nhiêu % của DRAM hoặc SM", không phải "cache miss bao nhiêu".
8. **Reduction trên GPU phải tự xây cây; trên CPU một dòng pragma là xong.** OpenMP `reduction(+:s)` chỉ gộp 12 tổng riêng; GPU có hàng chục nghìn luồng, nên phải cộng theo cây log₂ N vòng và đồng bộ giữa các vòng. Viết và giải thích được bốn bản của Lab 3: v0 `atomicAdd`, v1 interleaved (và v1b), v2 sequential addressing, v3 grid-stride + warp shuffle (`__shfl_down_sync`), và biết mỗi bản chậm ở đâu: tranh chấp, warp divergence, bank conflict, quá nhiều `__syncthreads()`.
9. **Cộng float không có tính kết hợp, và atomic trên GPU không cố định thứ tự.** Giải thích được vì sao v0 và bản CPU tuần tự cùng dừng ở 16.777.216 = 2²⁴ với n = 2²⁶, còn cây, nhiều tổng riêng và Kahan thì không. So kết quả GPU với CPU bằng sai số tương đối (Lab 3 dùng 10⁻⁶), không bằng `==`.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| Viết kernel, tính chỉ số luồng, `cudaMalloc`/`cudaMemcpy` | CUDA tuần 11, Bài giảng 2 | Mọi file `.cu` của Bài giảng 1, 2 và Lab 3 |
| `cuda_check.h` (`CUDA_CHECK`, `CUDA_CHECK_LAUNCH`) và đo bằng `cudaEvent` | CUDA tuần 11, Bài giảng 2 và Lab 1–2 | Chép nguyên vào thư mục `lab3/`; mọi phép đo thời gian |
| Warp 32 luồng, SIMT, warp divergence | CUDA tuần 11, Bài giảng 1 mục 4 | Vì sao v1 chậm hơn v2 trong reduction |
| Phân cấp bộ nhớ, occupancy theo thanh ghi, che độ trễ bằng nhiều warp | CUDA tuần 11, Bài giảng 1 mục 5–6 | Bài giảng 1 mục 1 và mục 5 đi tiếp từ đây |
| Số đo của Lab 1 tuần 11 (kernel copy, chép host→device) | Bảng bạn tự đo ở Lab 1 tuần 11 | So với băng thông của v3 và dòng H2D ở Bước 4 Lab 3 |
| OpenMP `reduction(+:s)` | CUDA tuần 11, Lab 2 (mới có parallel for; mệnh đề reduction học ở Bài giảng 2 mục 1) | Bản CPU trong `reduce_cpu.c` |
| Prefill và decode, arithmetic intensity, công thức bộ nhớ KV cache | Lộ trình AI tuần 12, mục 1–4 | Bài giảng 1 mục 6 (roofline) và mục 8 (liên hệ AI) |
| Float32 chỉ có 24 bit phần định trị | Không cần học trước, Lab 3 Bước 1 giải thích | Vì sao tổng dừng ở 2²⁴ |

Trên Mac M3 không có CUDA: đọc được toàn bộ lý thuyết, chạy được mọi code python và C; ở Lab 3 chỉ làm Bước 1 (`reduce_cpu.c`, biên dịch bằng clang + libomp như Lab 1 tuần 11) và Bước 2 (mô phỏng bằng python). Mọi phần GPU chạy trên PC với CUDA Toolkit 12.8 trở lên như tuần 11; Nsight Compute (`ncu`) và CUB đi kèm Toolkit, không cần cài thêm.

### Bản đồ khái niệm

Cột giữa là đặc trưng riêng của GPU, tức chỗ thói quen viết code CPU không mang sang được. Cột phải nối với tuần 12 của lộ trình AI (KV cache, decode bị giới hạn bởi băng thông) và các tuần CUDA sau.

| Khái niệm tuần này | Đặc trưng riêng so với CPU | Nối với AI tuần 12 và CUDA tuần sau |
| --- | --- | --- |
| Độ trễ từng tầng bộ nhớ | L1 của GPU chậm hơn L1 của CPU gần 10 lần (ước lượng); GPU bù bằng băng thông và nhiều warp, không bằng độ trễ thấp | Decode đọc toàn bộ trọng số cho mỗi token: tốc độ do số byte quyết định |
| Coalescing, sector 32 byte | 32 luồng cạnh nhau trong một lệnh phải đọc 32 ô cạnh nhau; CPU kéo dòng 64 byte cho một luồng theo thời gian | Kernel nhân ma trận–vector của decode giao mỗi hàng trọng số cho cả một warp (2 sector, hiệu suất 100%, thay vì 6,25%) |
| Shared memory, bank conflict, `__syncthreads()` | Bộ nhớ nhanh do bạn tự chép vào, 32 bank phải tự tính; đồng bộ chỉ trong một block | FlashAttention giữ ô Q, K, V trong shared nên ma trận điểm không ra DRAM; tiling matmul ở CUDA tuần 13 |
| L1 và L2 32 MB | Mỗi luồng chỉ được khoảng 728 B L2; cache là lưới an toàn, không phải cách chính để nhanh | Trọng số và KV cache của model 7B gấp hàng trăm lần L2, nên mỗi token đều đi ra DRAM |
| Occupancy với bốn giới hạn | Thanh ghi và shared bị chia cố định khi block vào SM; thêm một thanh ghi có thể mất cả một block | Kernel kiểu FlashAttention bị chặn bởi shared, occupancy thấp mà vẫn nhanh vì ít byte qua DRAM |
| Roofline | Trên GPU, tăng cường độ tính toán là việc của người viết kernel (tiling); CPU có cache lớn mỗi luồng nên tự cao lên một phần | Trần token/s = băng thông ÷ số byte mỗi token; KV cache dài hạ trần (ví dụ T = 4096, không GQA: từ 128 xuống khoảng 79 token/s); vì thế có GQA và lượng tử hoá KV cache |
| Nsight Compute (`ncu`) | Đo theo từng kernel và chạy lại nhiều lần; hỏi % của DRAM hoặc SM trước | Kiểm kernel decode có gần 448 GB/s bằng `dram__throughput`; Nsight Systems cho cả chương trình ở CUDA tuần 15 |
| Reduction theo cây, sequential addressing | OpenMP gộp 12 tổng là xong; GPU phải tự xây cây và dồn luồng nghỉ thành cả warp để warp được bỏ qua | Softmax cần hai reduction (max, tổng các exp) trước khi sampling ở Lab 8b; LayerNorm, RMSNorm cũng vậy |
| Grid-stride, warp shuffle, `__syncwarp` | Có cấp warp nằm giữa luồng và block, với cách đồng bộ rẻ riêng; chia xen kẽ theo stride bằng tổng số luồng để đọc coalesced | Tổng rất lớn như chuẩn của toàn bộ gradient (gradient clipping); kernel norm mỗi hàng một warp |
| `atomicAdd`, float không kết hợp, Kahan | Thứ tự atomic không cố định nên tổng float không giống nhau từng bit giữa các lần chạy; bản CPU tuần tự thì cố định | `torch.use_deterministic_algorithms(True)`; so kết quả bằng sai số tương đối |
| CUB `cub::DeviceReduce::Sum` | Thư viện của NVIDIA làm mốc "tốt nhất có thể có" cho reduction | Mốc so sánh cho mọi kernel bạn tự viết ở các tuần sau |

### Lịch hai buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bài giảng 1, mục 1–8: phân cấp bộ nhớ, coalescing, shared memory và bank, L1/L2, occupancy, roofline, `ncu`, liên hệ AI. Chạy các code python và C trước để có dự đoán, rồi biên dịch và chạy `stride_copy.cu`, `transpose.cu`, `l2_sweep.cu`, `occupancy.cu` trên PC | Đọc và chạy python, C trên MacBook; chạy `.cu` và `ncu` trên PC | CUDA C++ Best Practices Guide (mục truy cập bộ nhớ); Nsight Compute Kernel Profiling Guide; các nguồn ghi trong từng mục | Bảng dự đoán so với số đo cho `stride_copy` theo stride, ba bản transpose và occupancy; danh sách kernel đã đặt lên roofline kèm kết luận bị chặn bởi bộ nhớ hay sức tính | 2,5 |
| 2 | Bài giảng 2: reduction từ `atomicAdd` đến warp shuffle và sai số float. Lab 3 Bước 0–5 (khoảng 120 phút): `reduce_cpu.c`, mô phỏng python, `reduce.cu`, điền bảng, đo bằng `ncu`. Làm bài tập và câu hỏi tự kiểm tra | PC (Mac: Bước 1–2 của Lab 3) | Slide "Optimizing Parallel Reduction in CUDA" của Mark Harris; bài blog NVIDIA về reduction; mã nguồn CUB trong NVIDIA/cccl | Bảng Bước 4 Lab 3 điền đủ (ms, GB/s, % của 448, Đạt, ba cột `ncu`), trả lời 4 câu ở Bước 4 bằng số của mình, đạt các dòng của Tiêu chí đạt (v3 hoặc CUB từ 60% của 448 GB/s trở lên) | 3 |

Mẹo phân bổ: ở cả hai buổi, chạy bản python hay C trước để có con số dự đoán, rồi mới chạy trên GPU; số đo lệch xa dự đoán là chỗ đáng hỏi `ncu`. Đo DRAM thì dùng vùng dữ liệu lớn hơn L2 32 MB nhiều lần, và không lấy thời gian chạy dưới `ncu`. Ở Lab 3, không thêm `--use_fast_math`, và nhớ trần 0,599 ms cho 2²⁶ float: dòng GPU nào nhanh hơn số này là đo sai.

## Bài giảng 1 — Bộ nhớ GPU và roofline

Mục tiêu: tuần 11 cho bạn biết GPU có những tầng bộ nhớ nào và to bao nhiêu. Tuần này bạn học cách **dùng** chúng: đọc global memory sao cho cả warp chung vài giao dịch (coalescing), dùng shared memory mà không bị bank conflict, tính occupancy khi kernel dùng cả thanh ghi lẫn shared, và đặt mọi kernel lên một biểu đồ roofline để biết nó bị chặn bởi bộ nhớ hay bởi sức tính. Cuối bài bạn đo được các con số này bằng Nsight Compute. Mỗi mục có đoạn **Khác CPU ở đâu**.

Ghi chú về code: sandbox viết bài không có GPU và không có nvcc, nên mọi file .cu **chưa biên dịch bằng nvcc**. Chúng được kiểm cú pháp bằng `clang++ -x cuda --cuda-host-only -fsyntax-only` (clang 18) với một header giả khai báo các hàm CUDA Runtime, giống cách làm ở tuần 11. Mọi file dùng lại `cuda_check.h` (macro `CUDA_CHECK`, `CUDA_CHECK_LAUNCH`) và cách đo bằng `cudaEvent` của tuần 11. Code python và C đã chạy thật trên máy sandbox; số liệu RTX 5060 lấy từ nguồn ghi bên cạnh, số nào là ước lượng thì ghi rõ.

### 1. Phân cấp bộ nhớ và độ trễ tương đối

**Vì sao cần:** bảng ở mục 6 Bài giảng 1 tuần 11 cho biết mỗi tầng **to** bao nhiêu. Tối ưu thì cần biết mỗi tầng **chậm** bao nhiêu. Mọi kỹ thuật trong tuần này (coalescing, shared memory, tiling) đều là một ý: đổi một lần đọc ở tầng chậm thành nhiều lần đọc ở tầng nhanh.

**Trực giác:** thanh ghi là đồ đang cầm trên tay. Shared/L1 là ngăn kéo bàn làm việc, chung cho cả nhóm (block) ngồi cùng bàn. L2 là kho ở tầng trệt, cả toà nhà (mọi SM) dùng chung. DRAM là kho ngoài thành phố. RAM của CPU (qua PCIe) là kho ở tỉnh khác.

NVIDIA không công bố độ trễ từng tầng. Số đo công khai gần nhất là bài [Dissecting the NVIDIA Blackwell Architecture with Microbenchmarks](https://arxiv.org/html/2507.10789v2), đo trên **RTX 5080** (chip GB203, cùng kiến trúc Blackwell với GB206 của RTX 5060). Dùng chúng như **thứ tự độ lớn**, không phải số chính xác của máy bạn.

| Tầng | Dung lượng trên RTX 5060 | Độ trễ đo trên RTX 5080 | Nguồn |
| --- | --- | --- | --- |
| Thanh ghi | 64K × 32 bit = 256 KB mỗi SM, tối đa 255/luồng | Bài báo không đo riêng; hai lệnh FP32 phụ thuộc nhau cách nhau 4 chu kỳ | [Blackwell Tuning Guide](https://docs.nvidia.com/cuda/blackwell-tuning-guide), bài báo |
| Shared / L1 | Khối chung 128 KB mỗi SM; phần shared chọn được 0, 8, 16, 32, 64 hoặc 100 KB; tối đa 99 KB mỗi block | L1: 30–40 chu kỳ; shared chỉ có đồ thị | [Compute Capabilities](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html), bài báo |
| L2 | 32 MB cả chip (mục 4) | ≈ 358 chu kỳ | [mezha.ua](https://mezha.ua/en/reviews/oglyad-videokarti-asus-prime-geforce-rtx-5060-8gb-oc-302350/), [PCComponentes](https://www.pccomponentes.com/review-nvidia-rtx-5060), bài báo |
| DRAM (global) | 8 GB GDDR7, 448 GB/s | ≈ 876,7 chu kỳ | tuần 11, bài báo |

Một chi tiết mới so với tuần 11: trong 128 KB của mỗi SM, shared memory **tối đa 100 KB**, phần còn lại luôn là L1. Con số 100 KB này sẽ dùng khi tính occupancy ở mục 5.

**Ví dụ tính tay** (đổi chu kỳ ra ns ở 2,50 GHz, xung boost của RTX 5060, nên là **ước lượng**):

1. L1: 35 / 2,5 = 14 ns.
2. L2: 358 / 2,5 ≈ 143 ns, chậm hơn L1 khoảng 10 lần.
3. DRAM: 876,7 / 2,5 ≈ 351 ns, chậm hơn L1 khoảng 25 lần. Con số này nằm trong khoảng 300–700 ns mà tuần 11 đã giả định khi áp định luật Little.
4. Little với 351 ns: 448 × 10⁹ × 351 × 10⁻⁹ ≈ 157.000 B ≈ 153 KB phải đang bay trên cả chip, tức ≈ 5,1 KB mỗi SM.

**Công thức:**

```latex
t_{\text{ns}} = \frac{\text{số chu kỳ}}{f_{\text{GHz}}}, \qquad \text{tỉ lệ} = \frac{t_{\text{tầng}}}{t_{\text{L1}}}
```

**Code 1** (python thuần, đổi số đo ra ns):

```python
# latency_table.py — doi do tre (chu ky) ra ns va so sanh cac tang
# So chu ky: do tren RTX 5080 (GB203, cung kien truc Blackwell), arXiv 2507.10789
# Xung 2,50 GHz: boost cua RTX 5060 -> phan doi ra ns la UOC LUONG cho RTX 5060
GHZ, BW = 2.50, 448e9
tang = [("L1", 35), ("L2", 358), ("DRAM", 876.7)]     # L1: bai bao ghi 30-40 -> lay giua
l1 = tang[0][1]
for ten, ck in tang:
    ns = ck / GHZ
    print(f"{ten:5s}: {ck:6.1f} chu ky = {ns:6.1f} ns, gap {ck/l1:4.1f} lan L1")
ns_dram = tang[2][1] / GHZ
print(f"Little o {ns_dram:.0f} ns: {BW*ns_dram*1e-9/1024:.0f} KB dang bay ca chip,"
      f" {BW*ns_dram*1e-9/30/1024:.1f} KB moi SM")
```

Kết quả thật:

```bash
L1   :   35.0 chu ky =   14.0 ns, gap  1.0 lan L1
L2   :  358.0 chu ky =  143.2 ns, gap 10.2 lan L1
DRAM :  876.7 chu ky =  350.7 ns, gap 25.0 lan L1
Little o 351 ns: 153 KB dang bay ca chip, 5.1 KB moi SM
```

**Code 2** (C, đo bậc thang độ trễ trên CPU bằng cách đuổi con trỏ qua vùng dữ liệu to dần; mỗi nút nằm trên một cache line 64 byte):

```c
// lat_ws.c — do tre mot lan doc theo kich thuoc vung du lieu (pointer chasing) tren CPU
// Bien dich: gcc -O2 lat_ws.c -o lat_ws   |   Chay: ./lat_ws
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double now(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

int main(void) {
    const size_t sizes_kb[] = {16, 32, 256, 1024, 4096, 16384, 65536, 262144};
    const int LINE = 64;                                  // cache line CPU: 64 byte
    for (int s = 0; s < 8; s++) {
        size_t bytes = sizes_kb[s] * 1024, n = bytes / LINE;   // moi nut nam tren 1 cache line
        char *buf = aligned_alloc(LINE, bytes);
        size_t *perm = malloc(n * sizeof(size_t));
        for (size_t i = 0; i < n; i++) perm[i] = i;
        srand(1);
        for (size_t i = n - 1; i > 0; i--) {               // xao tron Fisher-Yates
            size_t j = ((size_t)rand() * RAND_MAX + rand()) % (i + 1);
            size_t t = perm[i]; perm[i] = perm[j]; perm[j] = t;
        }
        for (size_t i = 0; i < n; i++)                     // nut perm[i] tro toi nut perm[i+1]
            *(char **)(buf + perm[i] * LINE) = buf + perm[(i + 1) % n] * LINE;
        const size_t steps = 20u * 1000 * 1000;
        char *p = buf + perm[0] * LINE;
        for (size_t k = 0; k < n; k++) p = *(char **)p;   // lam nong cache
        double t = now();
        for (size_t k = 0; k < steps; k++) p = *(char **)p;
        t = now() - t;
        printf("%8zu KB: %6.1f ns/lan doc (p=%p)\n", sizes_kb[s], t / steps * 1e9, (void *)p);
        free(buf); free(perm);
    }
    return 0;
}
```

Kết quả thật trên hai máy sandbox khác nhau (Intel Xeon ảo hoá; máy A: 2,10 GHz, L1d 48 KB/lõi, L2 2 MB/lõi; máy B: 2,80 GHz, L1d 32 KB/lõi, L2 1 MB/lõi, L3 33 MB; phần (p=...) ở cuối mỗi dòng đã lược bỏ cho gọn):

```bash
# may A                              # may B
      16 KB:    1.6 ns/lan doc       #       16 KB:    1.6 ns/lan doc
      32 KB:    1.6 ns/lan doc       #       32 KB:    1.5 ns/lan doc
     256 KB:    5.3 ns/lan doc       #      256 KB:    4.7 ns/lan doc
    1024 KB:    7.8 ns/lan doc       #     1024 KB:   23.8 ns/lan doc
    4096 KB:   57.9 ns/lan doc       #     4096 KB:  114.7 ns/lan doc
   16384 KB:  183.6 ns/lan doc       #    16384 KB:  163.3 ns/lan doc
   65536 KB:  195.4 ns/lan doc       #    65536 KB:  138.8 ns/lan doc
  262144 KB:  225.8 ns/lan doc       #   262144 KB:  209.0 ns/lan doc
```

Đọc kết quả: vùng vừa L1 thì mỗi lần đọc ≈ 1,5 ns (khoảng 4 chu kỳ ở 2,8 GHz). Vùng vượt L2 và L3 thì lên 140–225 ns, khớp với số DRAM đo ở tuần 11. Bậc thang lệch giữa hai máy vì cache khác nhau và máy ảo dùng chung L3 với máy khác. Chạy trên Ryzen 5 4600G (L1d 32 KB, L2 512 KB mỗi lõi, L3 8 MB) bạn sẽ thấy các bậc ở đúng các mốc đó.

**Khác CPU ở đâu:** L1 của CPU trả lời trong khoảng 1,5 ns; L1 của GPU khoảng 14 ns (ước lượng), chậm hơn gần 10 lần. DRAM thì hai bên cùng cỡ vài trăm ns. Vậy GPU **không** thắng nhờ bộ nhớ nhanh hơn từng lần đọc; nó thắng nhờ băng thông và nhờ có hàng nghìn warp để giấu độ trễ (tuần 11, mục 5). Thứ hai, trên CPU bậc thang này xảy ra tự động; trên GPU tầng shared là do bạn tự chép dữ liệu vào (mục 3).

**Liên hệ AI:** khi sinh token, trọng số và KV cache nằm ở DRAM, mỗi lần đọc trả giá khoảng 350 ns (ước lượng). Kernel nhân ma trận–vector tốt không làm lần đọc nhanh hơn được; nó chỉ tạo đủ khoảng 153 KB đang bay (dòng cuối Code 1) để băng thông đạt gần 448 GB/s.

### 2. Coalescing: cả warp đi chung một chuyến

**Vì sao cần:** cùng một kernel copy, chỉ đổi cách đánh chỉ số, có thể chậm đi 8 lần. Đây là lỗi hiệu năng hay gặp nhất của người mới viết CUDA, và là lý do tuần 11 dặn "x là cột" và "đừng chia đoạn liền cho mỗi luồng".

**Trực giác:** bộ nhớ không giao từng số float lẻ. Nó giao theo **sector 32 byte** (8 float liền nhau, thẳng hàng bội của 32). Mỗi lệnh đọc, phần cứng gom địa chỉ của cả 32 luồng trong warp và đếm xem chúng rơi vào bao nhiêu sector khác nhau. Giống 32 người đi chợ chung một xe tải: cả nhóm mua ở cùng 4 sạp liền nhau thì xe chạy 4 điểm; mỗi người mua ở một sạp xa nhau thì xe chạy 32 điểm, mỗi điểm chở về 32 byte nhưng chỉ dùng 4.

Các câu gốc từ [CUDA C++ Best Practices Guide](https://docs.nvidia.com/cuda/archive/13.4.2/pdf/CUDA_C_Best_Practices_Guide.pdf), mục 10.2.1: với compute capability 6.0 trở lên, truy cập của một warp "coalesce thành số giao dịch bằng số giao dịch 32 byte cần để phục vụ warp"; warp đọc các từ 4 byte liền nhau thì "bốn giao dịch 32 byte"; lệch khỏi mốc 32 byte thì "năm sector 32 byte"; "stride 2 cho hiệu suất load/store 50%". Ngoài sector, L1 quản lý theo dòng 128 byte (4 sector), con số NVIDIA đã ghi từ thế hệ Fermi ([bài blog NVIDIA về truy cập global memory](https://developer.nvidia.com/blog/how-access-global-memory-efficiently-cuda-c-kernels/)).

**Ví dụ tính tay** (một warp, mỗi luồng đọc một float 4 byte, cần 32 × 4 = 128 B):

1. Liên tiếp, thẳng hàng: luồng t đọc địa chỉ 4t, từ 0 đến 127. Chia 32: rơi vào sector 0, 1, 2, 3 → **4 sector** = 128 B kéo về, dùng hết 128 B. Hiệu suất 100%.
2. Liên tiếp nhưng lệch 1 float: địa chỉ 4 đến 131 → sector 0 đến 4 = **5 sector** = 160 B. Hiệu suất 128 / 160 = 80%.
3. Stride 2: luồng t đọc phần tử 2t, địa chỉ 8t, từ 0 đến 248 → **8 sector** = 256 B. Hiệu suất 50%, đúng câu của Best Practices Guide.
4. Stride 8: địa chỉ 32t → mỗi luồng một sector riêng = **32 sector** = 1.024 B cho 128 B cần dùng. Hiệu suất 12,5%. Stride lớn hơn 8 không tệ hơn nữa, vì đã chạm đáy 1 sector mỗi luồng.
5. Ngẫu nhiên trên mảng lớn: gần như chắc chắn 32 sector khác nhau → cũng 12,5%, giống stride 8.

Nếu DRAM phải giao đủ số sector đó, băng thông **có ích** tối đa là 448 × hiệu suất: 448, 358, 224, 56 GB/s cho bốn trường hợp đầu.

**Công thức:**

```latex
\text{hiệu suất} = \frac{32 \times \text{số byte mỗi luồng}}{32 \times \text{số sector}}, \qquad \text{BW}_{\text{có ích}} \le 448 \text{ GB/s} \times \text{hiệu suất}
```

**Code 1** (python thuần, đếm sector cho từng kiểu truy cập):

```python
# sectors.py — mot warp (32 luong) doc float 4 byte: can bao nhieu sector 32 byte?
import random
SECTOR, LINE, WARP, B = 32, 128, 32, 4

def dem(dia_chi):
    sec = {a // SECTOR for a in dia_chi}
    line = {a // LINE for a in dia_chi}
    hieu_suat = len(set(dia_chi)) * B / (len(sec) * SECTOR)  # byte khac nhau can / byte keo ve
    return len(sec), len(line), hieu_suat

random.seed(0)
mau = {
    "lien tiep, thang hang": [4 * t for t in range(WARP)],
    "lien tiep, lech 1 float": [4 * (t + 1) for t in range(WARP)],
    "stride 2": [4 * 2 * t for t in range(WARP)],
    "stride 4": [4 * 4 * t for t in range(WARP)],
    "stride 8": [4 * 8 * t for t in range(WARP)],
    "stride 32": [4 * 32 * t for t in range(WARP)],
    "ngau nhien (mang 64 MiB)": [4 * random.randrange(16 << 20) for _ in range(WARP)],
    "ca warp doc 1 o": [0] * WARP,
}
for ten, dc in mau.items():
    s, l, h = dem(dc)
    print(f"{ten:26s}: {s:2d} sector ({s*SECTOR:4d} B), {l:2d} line 128 B, hieu suat {h:6.1%}")
```

Kết quả thật:

```bash
lien tiep, thang hang     :  4 sector ( 128 B),  1 line 128 B, hieu suat 100.0%
lien tiep, lech 1 float   :  5 sector ( 160 B),  2 line 128 B, hieu suat  80.0%
stride 2                  :  8 sector ( 256 B),  2 line 128 B, hieu suat  50.0%
stride 4                  : 16 sector ( 512 B),  4 line 128 B, hieu suat  25.0%
stride 8                  : 32 sector (1024 B),  8 line 128 B, hieu suat  12.5%
stride 32                 : 32 sector (1024 B), 32 line 128 B, hieu suat  12.5%
ngau nhien (mang 64 MiB)  : 32 sector (1024 B), 32 line 128 B, hieu suat  12.5%
ca warp doc 1 o           :  1 sector (  32 B),  1 line 128 B, hieu suat  12.5%
```

Dòng cuối: cả warp đọc cùng một ô chỉ tốn 1 sector, giá trị được phát cho cả 32 luồng. Nó không lãng phí băng thông, dù công thức tính ra 12,5%.

**Code 2** (CUDA, `stride_copy.cu`, để bạn đo trên RTX 5060; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang). Số phần tử thật sự chép luôn là 4 Mi float, chỉ đổi khoảng cách giữa hai luồng liền kề:

```cpp
// stride_copy.cu — chep mang voi buoc nhay s giua cac luong lien ke; do bang thong co ich
// nvcc -O3 -arch=sm_120 stride_copy.cu -o stride_copy   |   ./stride_copy
#include "cuda_check.h"

// Luong t doc/ghi phan tu t*s: s = 1 la coalesced, s lon thi moi luong mot sector rieng
__global__ void stride_copy(float* out, const float* in, int s, int m) {
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    if (t < m) out[(size_t)t * s] = in[(size_t)t * s];
}

// Lech dau mang di 'off' float: cung truy cap lien tiep nhung khong thang hang 32 byte
__global__ void offset_copy(float* out, const float* in, int off, int m) {
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    if (t < m) out[t + off] = in[t + off];
}

int main() {
    const int m = 1 << 22;                         // so phan tu THUC SU chep: 4 Mi float = 16 MiB
    const int SMAX = 32;
    const size_t bytes = (size_t)m * SMAX * sizeof(float);   // mang du cho stride 32: 512 MiB
    float *d_in, *d_out;
    CUDA_CHECK(cudaMalloc((void**)&d_in, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_out, bytes));
    CUDA_CHECK(cudaMemset(d_in, 0, bytes));

    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a));
    CUDA_CHECK(cudaEventCreate(&b));
    const int block = 256, grid = (m + block - 1) / block;
    const double useful = 2.0 * m * sizeof(float);            // doc m + ghi m float

    printf("kieu        tham so    ms     GB/s co ich\n");
    for (int s = 1; s <= SMAX; s *= 2) {
        stride_copy<<<grid, block>>>(d_out, d_in, s, m);     // warm-up
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaEventRecord(a));
        for (int r = 0; r < 10; r++) stride_copy<<<grid, block>>>(d_out, d_in, s, m);
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaEventRecord(b));
        CUDA_CHECK(cudaEventSynchronize(b));
        float ms; CUDA_CHECK(cudaEventElapsedTime(&ms, a, b)); ms /= 10;
        printf("stride      %4d   %7.3f  %8.1f\n", s, ms, useful / (ms / 1e3) / 1e9);
    }
    for (int off = 0; off <= 8; off++) {
        offset_copy<<<grid, block>>>(d_out, d_in, off, m);
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaEventRecord(a));
        for (int r = 0; r < 10; r++) offset_copy<<<grid, block>>>(d_out, d_in, off, m);
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaEventRecord(b));
        CUDA_CHECK(cudaEventSynchronize(b));
        float ms; CUDA_CHECK(cudaEventElapsedTime(&ms, a, b)); ms /= 10;
        printf("offset      %4d   %7.3f  %8.1f\n", off, ms, useful / (ms / 1e3) / 1e9);
    }
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    CUDA_CHECK(cudaFree(d_in)); CUDA_CHECK(cudaFree(d_out));
    return 0;
}
```

Chưa chạy trên GPU thật. Dự đoán trước khi chạy, theo mô hình sector: stride 1 gần nhất với 448 GB/s; mỗi lần gấp đôi stride thì băng thông có ích giảm khoảng một nửa; từ stride 8 trở đi nó chậm lại ở khoảng 1/8. Dòng offset có thể chỉ chậm hơn offset 0 một chút: sector thừa của warp này thường cũng là sector warp bên cạnh cần, và L2 giữ nó lại. Ghi kết quả của bạn cạnh dự đoán; mục 7 dùng Nsight Compute để đếm số byte DRAM thật.

**Code 3** (C, điều tương tự trên CPU: một luồng cộng mảng int với bước nhảy s):

```c
// stride_cpu.c — CPU: cong mang int voi buoc nhay s, tinh "bang thong co ich"
// Bien dich: gcc -O3 stride_cpu.c -o stride_cpu   |   Chay: ./stride_cpu
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double now(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

int main(void) {
    const size_t n = 64u << 20;                   // 64 Mi int = 256 MiB, lon hon moi cache
    int *a = malloc(n * sizeof(int));
    for (size_t i = 0; i < n; i++) a[i] = 1;
    const int strides[] = {1, 2, 4, 8, 16, 32};
    for (int k = 0; k < 6; k++) {
        int s = strides[k];
        size_t m = n / s;                         // so phan tu thuc su doc
        double best = 1e9; long sum = 0;
        for (int r = 0; r < 3; r++) {
            double t = now();
            long acc = 0;
            for (size_t i = 0; i < n; i += s) acc += a[i];
            t = now() - t;
            if (t < best) best = t;
            sum += acc;
        }
        printf("stride %2d: %7.2f ms/luot, %6.2f GB/s co ich, %5.2f ns/phan tu (sum=%ld)\n",
               s, best * 1e3, m * 4.0 / best / 1e9, best / m * 1e9, sum);
    }
    free(a);
    return 0;
}
```

Kết quả thật trên máy sandbox B (một trong hai lần chạy; lần kia lệch dưới 5%):

```bash
stride  1:   44.20 ms/luot,   6.07 GB/s co ich,  0.66 ns/phan tu (sum=201326592)
stride  2:   35.01 ms/luot,   3.83 GB/s co ich,  1.04 ns/phan tu (sum=100663296)
stride  4:   29.89 ms/luot,   2.24 GB/s co ich,  1.78 ns/phan tu (sum=50331648)
stride  8:   29.82 ms/luot,   1.13 GB/s co ich,  3.56 ns/phan tu (sum=25165824)
stride 16:   26.61 ms/luot,   0.63 GB/s co ich,  6.34 ns/phan tu (sum=12582912)
stride 32:   23.35 ms/luot,   0.36 GB/s co ich, 11.14 ns/phan tu (sum=6291456)
```

Đọc kết quả: từ stride 4 đến 32, thời gian mỗi lượt gần như không đổi (23–30 ms) dù số phần tử đọc giảm 8 lần. CPU vẫn phải kéo gần hết các cache line 64 byte về, nên băng thông có ích giảm một nửa mỗi lần gấp đôi stride. Stride 32 (128 B) cũng không nhanh hơn stride 16 bao nhiêu, có thể vì bộ nạp trước (prefetch) của CPU kéo luôn dòng bên cạnh; đây là giải thích, chưa kiểm bằng bộ đếm phần cứng.

**Khác CPU ở đâu:** trên CPU, "đọc liền nhau" là chuyện của **một luồng theo thời gian**: vòng lặp sau dùng phần còn lại của cache line 64 byte mà vòng trước đã kéo về. Trên GPU, "đọc liền nhau" là chuyện của **32 luồng trong cùng một lệnh**: luồng t và luồng t+1 phải đọc hai ô cạnh nhau. Vì vậy mảng chia đoạn liền (luồng 0 làm phần tử 0–99, luồng 1 làm 100–199), cách chuẩn của OpenMP, lại là stride 100 trên GPU. Đơn vị cũng khác: CPU kéo cả dòng 64 byte, GPU kéo theo sector 32 byte, nên truy cập ngẫu nhiên trên GPU phí ít hơn một chút (32 B thay vì 64 B cho mỗi 4 B cần dùng).

**Liên hệ AI:** tensor trong PyTorch có `stride`. `x.t()` hay `x.permute(...)` không chép dữ liệu, chỉ đổi stride; kernel chạy trên tensor đó có thể đọc theo cột, tức stride lớn. Đó là lý do nhiều chỗ gọi `.contiguous()` trước khi tính: trả một lần chép (mục 3 làm việc này nhanh bằng shared memory) để mọi kernel sau đọc coalesced.

### 3. Shared memory, bank conflict và chuyển vị ma trận

**Vì sao cần:** có những việc không thể viết cho cả đọc lẫn ghi đều coalesced. Chuyển vị ma trận là ví dụ gọn nhất: đọc A theo hàng thì ghi B theo cột, và ngược lại. Shared memory giải bài toán này: chép một ô vuông vào shared bằng lần đọc coalesced, đảo hàng cột ngay trong shared, rồi ghi ra bằng lần ghi coalesced. Cùng kỹ thuật đó là nền của matmul tiled (tuần 13) và reduction (Bài giảng 2).

**Trực giác:** shared memory là một cái bàn chung cho mọi luồng trong block. Ba điều cần biết:

- Khai báo `__shared__ float tile[32][33];` trong kernel. Mỗi block có bản riêng; block khác không thấy. Kích thước chỉ biết lúc chạy thì dùng `extern __shared__ float s[];` và truyền số byte ở tham số thứ ba của `<<<grid, block, bytes>>>` ([bài blog NVIDIA về shared memory](https://developer.nvidia.com/blog/using-shared-memory-cuda-cc/)).
- `__syncthreads()` là vạch chờ: mọi luồng trong block dừng ở đó cho đến khi cả block tới. Thiếu nó, luồng nhanh sẽ đọc ô mà luồng chậm chưa ghi. Bài blog trên nhắc: mọi luồng trong block phải gọi `__syncthreads()` tại cùng một chỗ; gọi trong một nhánh `if` mà chỉ một số luồng đi vào là lỗi.
- Shared memory chia thành **32 bank**, "các từ 32 bit liên tiếp nằm ở các bank liên tiếp" ([Best Practices Guide](https://docs.nvidia.com/cuda/archive/13.4.2/pdf/CUDA_C_Best_Practices_Guide.pdf), mục 10.2.3.1; bảng [Compute Capabilities](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html) ghi 32 bank cho mọi đời). Float thứ k nằm ở bank k mod 32. Trong một lệnh, 32 luồng chạm 32 bank khác nhau thì xong một lượt. Nhiều luồng chạm **cùng bank nhưng khác địa chỉ** thì phải xếp hàng: đó là **bank conflict**. Nhiều luồng đọc **cùng một địa chỉ** thì được phát chung (broadcast), không xung đột.

Giống 32 quầy thu ngân xếp thành một dãy: 32 khách đến 32 quầy khác nhau thì một lượt là xong; 32 khách cùng xếp vào quầy số 0 thì mất 32 lượt.

**Ví dụ tính tay** (ô vuông 32 × 32 float):

1. `float tile[32][32]`: phần tử `tile[r][c]` là float thứ 32r + c, nằm ở bank (32r + c) mod 32 = **c**.
2. Đọc theo hàng: luồng t đọc `tile[0][t]` → bank t. 32 bank khác nhau, **1 lượt**.
3. Đọc theo cột: luồng t đọc `tile[t][0]` → bank (32t) mod 32 = 0 cho mọi t. Cả warp dồn vào bank 0 với 32 địa chỉ khác nhau: **32 lượt** (32-way conflict), chậm 32 lần cho lệnh đó.
4. Thêm một cột đệm: `float tile[32][33]`. Giờ `tile[t][0]` là float 33t, bank (33t) mod 32 = t mod 32 = t. Ba mươi hai bank khác nhau, quay lại **1 lượt**. Giá phải trả: 32 × 4 = 128 byte shared thừa mỗi block (4.224 B thay vì 4.096 B).
5. Tổng quát, luồng t đọc float thứ s · t: số luồng chung một bank là ước chung lớn nhất của s và 32. Stride lẻ (1, 3, 33) không xung đột; stride 2 → 2-way, 4 → 4-way, 32 → 32-way.

**Công thức:**

```latex
\text{bank}(k) = k \bmod 32, \qquad \text{số lượt (stride } s) = \gcd(s, 32)
```

**Code 1** (python thuần, đếm số lượt):

```python
# banks.py — 32 luong cua mot warp doc shared memory: bao nhieu luong dung chung 1 bank?
from collections import defaultdict
BANKS, WORD = 32, 4                         # 32 bank, moi bank rong 4 byte (1 float)

def do_xung_dot(chi_so_float):
    # cung mot dia chi -> phat (broadcast), khong tinh la xung dot
    theo_bank = defaultdict(set)
    for idx in chi_so_float:
        theo_bank[idx % BANKS].add(idx)
    return max(len(v) for v in theo_bank.values())   # = so luot phai phuc vu

for ten, W in (("tile[32][32]", 32), ("tile[32][33]", 33)):
    hang = [0 * W + t for t in range(32)]           # luong t doc tile[0][t]
    cot = [t * W + 0 for t in range(32)]            # luong t doc tile[t][0]
    print(f"{ten}: doc theo hang -> {do_xung_dot(hang):2d} luot, doc theo cot -> {do_xung_dot(cot):2d} luot")

for s in (1, 2, 3, 4, 8, 16, 32):
    print(f"stride {s:2d} float: {do_xung_dot([t * s for t in range(32)]):2d}-way")
```

Kết quả thật:

```bash
tile[32][32]: doc theo hang ->  1 luot, doc theo cot -> 32 luot
tile[32][33]: doc theo hang ->  1 luot, doc theo cot ->  1 luot
stride  1 float:  1-way
stride  2 float:  2-way
stride  3 float:  1-way
stride  4 float:  4-way
stride  8 float:  8-way
stride 16 float: 16-way
stride 32 float: 32-way
```

**Code 2** (CUDA, `transpose.cu`: ba phiên bản chuyển vị ma trận 4096 × 4096; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang; cách đánh chỉ số của bản shared đã được mô phỏng lại bằng python với N = 70 và cho kết quả đúng):

```cpp
// transpose.cu — chuyen vi ma tran N x N: naive / shared / shared + padding
// nvcc -O3 -arch=sm_120 transpose.cu -o transpose   |   ./transpose
#include "cuda_check.h"

#define TILE 32          // moi block lo mot o vuong 32 x 32
#define ROWS 8           // block 32 x 8 luong: moi luong lo 4 phan tu (32 / 8)

// (1) Naive: doc A theo hang (coalesced), ghi B theo cot (stride N -> 32 sector moi warp)
__global__ void transpose_naive(float* B, const float* A, int N) {
    int x = blockIdx.x * TILE + threadIdx.x;
    int y = blockIdx.y * TILE + threadIdx.y;
    for (int j = 0; j < TILE; j += ROWS)
        if (x < N && y + j < N) B[(size_t)x * N + (y + j)] = A[(size_t)(y + j) * N + x];
}

// (2) Shared: doc o vuong vao shared theo hang, ghi ra B theo hang -> ca hai phia coalesced
//     nhung doc tile[threadIdx.x][...] theo cot -> 32 luong cung 1 bank (32-way conflict)
// (3) Padding: PAD = 1 -> moi hang 33 float, cot k cua cac hang roi vao 32 bank khac nhau
template <int PAD>
__global__ void transpose_shared(float* B, const float* A, int N) {
    __shared__ float tile[TILE][TILE + PAD];
    int x = blockIdx.x * TILE + threadIdx.x;
    int y = blockIdx.y * TILE + threadIdx.y;
    for (int j = 0; j < TILE; j += ROWS)
        if (x < N && y + j < N) tile[threadIdx.y + j][threadIdx.x] = A[(size_t)(y + j) * N + x];
    __syncthreads();                                   // ca o vuong da vao shared
    x = blockIdx.y * TILE + threadIdx.x;               // doi vai tro block: (by, bx)
    y = blockIdx.x * TILE + threadIdx.y;
    for (int j = 0; j < TILE; j += ROWS)
        if (x < N && y + j < N) B[(size_t)(y + j) * N + x] = tile[threadIdx.x][threadIdx.y + j];
}

template <class K>
static float time_kernel(K kernel, float* d_B, const float* d_A, int N, dim3 grid, dim3 block) {
    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    kernel<<<grid, block>>>(d_B, d_A, N);              // warm-up
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaEventRecord(a));
    for (int r = 0; r < 20; r++) kernel<<<grid, block>>>(d_B, d_A, N);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaEventSynchronize(b));
    float ms; CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    return ms / 20;
}

int main() {
    const int N = 4096;
    const size_t bytes = (size_t)N * N * sizeof(float);       // 64 MiB moi ma tran
    float* h_A = (float*)malloc(bytes);
    float* h_B = (float*)malloc(bytes);
    for (size_t i = 0; i < (size_t)N * N; i++) h_A[i] = (float)i;
    float *d_A, *d_B;
    CUDA_CHECK(cudaMalloc((void**)&d_A, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_B, bytes));
    CUDA_CHECK(cudaMemcpy(d_A, h_A, bytes, cudaMemcpyHostToDevice));

    dim3 block(TILE, ROWS), grid((N + TILE - 1) / TILE, (N + TILE - 1) / TILE);
    const char* ten[3] = {"naive", "shared (conflict)", "shared + padding"};
    float ms[3];
    ms[0] = time_kernel(transpose_naive, d_B, d_A, N, grid, block);
    ms[1] = time_kernel(transpose_shared<0>, d_B, d_A, N, grid, block);
    ms[2] = time_kernel(transpose_shared<1>, d_B, d_A, N, grid, block);

    CUDA_CHECK(cudaMemcpy(h_B, d_B, bytes, cudaMemcpyDeviceToHost));   // ket qua cua ban (3)
    int sai = 0;
    for (int r = 0; r < N; r++)
        for (int c = 0; c < N; c++)
            if (h_B[(size_t)r * N + c] != h_A[(size_t)c * N + r]) sai++;
    for (int k = 0; k < 3; k++)
        printf("%-18s: %6.3f ms -> %6.1f GB/s\n", ten[k], ms[k], 2.0 * bytes / (ms[k] / 1e3) / 1e9);
    printf("so phan tu sai: %d\n", sai);

    CUDA_CHECK(cudaFree(d_A)); CUDA_CHECK(cudaFree(d_B));
    free(h_A); free(h_B);
    return 0;
}
```

Chưa chạy trên GPU thật. Trần dự đoán: mỗi bản đọc 64 MiB và ghi 64 MiB = 134.217.728 B, nên ở 448 GB/s không bản nào nhanh hơn 134.217.728 / 448 × 10⁹ ≈ 0,30 ms. Thứ tự mong đợi: naive chậm nhất (ghi theo cột, mục 2), shared có conflict ở giữa, shared + padding nhanh nhất và gần với băng thông của `stride_copy` với stride 1. Dòng `so phan tu sai: 0` kiểm bản (3). Mục 7 dùng Nsight Compute để đếm số bank conflict thật của bản (2).

**Khác CPU ở đâu:** CPU không có vùng nhớ nhanh nào do bạn tự quản lý; cache tự giữ dữ liệu vừa dùng. Chuyển vị trên CPU cũng chia ô vuông (blocking) nhưng chỉ để ô vuông nằm gọn trong L1, không cần chép tay, không cần `__syncthreads()`, không có khái niệm bank mà lập trình viên phải tính. Đồng bộ cũng khác: trên CPU, barrier của OpenMP chờ các luồng hệ điều hành trên nhiều lõi, nên người ta tránh đặt nó trong vòng lặp nóng; trên GPU, `__syncthreads()` chờ các warp trong một block, đủ rẻ để gọi mỗi vòng lặp, nhưng **không** đồng bộ được giữa các block.

**Liên hệ AI:** `.contiguous()` sau `transpose` hay `permute` trong PyTorch chính là một kernel chuyển vị kiểu này. Trong attention, K phải dùng dưới dạng chuyển vị (Q × Kᵀ); các kernel attention nạp từng ô của K vào shared rồi đọc theo chiều cần, nên phải xếp dữ liệu trong shared sao cho không dồn bank (đệm như trên, hoặc xáo thứ tự cột).

### 4. L1 và L2: cache tự động của GPU

**Vì sao cần:** không phải dữ liệu nào cũng được bạn chép tay vào shared. Phần còn lại đi qua L1 và L2. Biết L2 to bao nhiêu giúp bạn đoán trước: bài toán nào đọc lại dữ liệu mà vẫn nhanh, và vì sao benchmark với mảng nhỏ cho băng thông "vượt 448 GB/s".

**Trực giác:** L1 nằm trong từng SM, dùng chung khối 128 KB với shared memory: shared lấy bao nhiêu (0 đến 100 KB, mục 1) thì L1 còn lại bấy nhiêu. L2 nằm giữa mọi SM và DRAM, cả 30 SM dùng chung. Mọi byte đi từ DRAM vào SM đều đi qua L2; nếu một SM khác vừa đọc sector đó, L2 trả luôn mà không ra DRAM.

Dung lượng L2 của RTX 5060: tuần 11 chưa tìm được nguồn. Tuần này có hai bài đánh giá ghi **32 MB**: [mezha.ua](https://mezha.ua/en/reviews/oglyad-videokarti-asus-prime-geforce-rtx-5060-8gb-oc-302350/) ("dung lượng L2 vẫn giữ ở mức 32 MB") và [PCComponentes](https://www.pccomponentes.com/review-nvidia-rtx-5060) ("L2: 32 MB", chip GB206-250-A1). Bảng RTX 50 trên [Wikipedia](https://en.wikipedia.org/wiki/GeForce_RTX_50_series) để trống ô L2 của RTX 5060 (ghi 32 MB cho RTX 5060 Ti); trang TechPowerUp và whitepaper (chỉ mô tả GB202/GB203/GB205) không mở được hoặc không có số. Vì vậy hãy coi 32 MB là số của báo chí và **tự xác nhận** bằng `cudaDeviceProp::l2CacheSize` (code dưới) hoặc dòng "L2 Cache Size" của `deviceQuery` trong [cuda-samples](https://github.com/NVIDIA/cuda-samples).

**Ví dụ tính tay** (L2 = 32 MiB):

1. Cộng vector 2²⁰ float: ba mảng = 12 MiB, chiếm 0,38 L2. Chạy kernel lần hai ngay sau lần một thì phần lớn dữ liệu có thể đã nằm sẵn trong L2; số "GB/s" đo được lúc đó không phải băng thông DRAM. Đó là lý do tuần 11 đo với 2²⁴ phần tử (192 MiB, gấp 6 lần L2).
2. Chuyển vị 4096 × 4096 (mục 3): A và B cộng lại 128 MiB = 4 lần L2, nên phần lớn đi thật ra DRAM.
3. Một ma trận trọng số 4096 × 4096 bf16 = 32 MiB, vừa khít L2 trên giấy. Thực tế L2 còn chứa input, output và dữ liệu khác nên không giữ trọn được.
4. Model 7B 4 bit = 3,5 GB ≈ 104 lần L2. Mỗi token đọc hết trọng số một lượt, nên L2 gần như không giúp được: mọi byte đều ra DRAM.

**Công thức** (quy tắc để đo đúng băng thông DRAM):

```latex
\text{vùng dữ liệu} \gg \text{L2} \;\Rightarrow\; \text{BW}_{\text{đo}} \approx \text{BW}_{\text{DRAM}}, \qquad \text{vùng dữ liệu} < \text{L2} \;\Rightarrow\; \text{BW}_{\text{đo}} \text{ có thể } > 448 \text{ GB/s}
```

**Code 1** (python thuần, cái gì vừa L2):

```python
# l2_fit.py — nhung gi vua L2 32 MB cua RTX 5060? (so 32 MB: bai danh gia mezha.ua, PCComponentes)
MB = 1024 * 1024
L2 = 32 * MB
viec = {
    "vector 1M float x 3 mang (vadd)": 3 * (1 << 20) * 4,
    "ma tran 2048x2048 float": 2048 * 2048 * 4,
    "2 ma tran 4096x4096 float (transpose)": 2 * 4096 * 4096 * 4,
    "1 ma tran trong so 4096x4096 bf16": 4096 * 4096 * 2,
    "model 7B 4-bit (moi token doc het)": 7e9 * 0.5,
}
for ten, b in viec.items():
    print(f"{ten:40s}: {b/MB:9.1f} MiB = {b/L2:7.2f} lan L2 -> {'VUA' if b <= L2 else 'khong vua'}")
```

Kết quả thật:

```bash
vector 1M float x 3 mang (vadd)         :      12.0 MiB =    0.38 lan L2 -> VUA
ma tran 2048x2048 float                 :      16.0 MiB =    0.50 lan L2 -> VUA
2 ma tran 4096x4096 float (transpose)   :     128.0 MiB =    4.00 lan L2 -> khong vua
1 ma tran trong so 4096x4096 bf16       :      32.0 MiB =    1.00 lan L2 -> VUA
model 7B 4-bit (moi token doc het)      :    3337.9 MiB =  104.31 lan L2 -> khong vua
```

**Code 2** (CUDA, `l2_sweep.cu`: in thông số driver báo rồi đo băng thông đọc khi vùng dữ liệu lớn dần từ 1 đến 256 MiB; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang):

```cpp
// l2_sweep.cu — in thong so bo nho do driver bao, roi do bang thong doc theo kich thuoc vung du lieu
// nvcc -O3 -arch=sm_120 l2_sweep.cu -o l2_sweep   |   ./l2_sweep
#include "cuda_check.h"

// Doc lap lai mot vung 'n' float4 (16 B) bang grid-stride loop; cong don de compiler khong bo
__global__ void read_loop(const float4* in, float* out, size_t n, int reps) {
    float acc = 0.f;
    size_t stride = (size_t)gridDim.x * blockDim.x;
    for (int r = 0; r < reps; r++)
        for (size_t i = blockIdx.x * blockDim.x + threadIdx.x; i < n; i += stride) {
            float4 v = in[i];
            acc += v.x + v.y + v.z + v.w;
        }
    if (acc == 12345.f) out[0] = acc;                    // gan nhu khong bao gio ghi
}

int main() {
    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    printf("%s: %d SM\n", p.name, p.multiProcessorCount);
    printf("L2                       : %d KB (persisting toi da %d KB)\n",
           p.l2CacheSize / 1024, p.persistingL2CacheMaxSize / 1024);
    printf("shared moi SM / moi block: %zu KB / %zu KB (opt-in %zu KB)\n",
           p.sharedMemPerMultiprocessor / 1024, p.sharedMemPerBlock / 1024, p.sharedMemPerBlockOptin / 1024);
    printf("thanh ghi moi SM         : %d; luong toi da/SM: %d; block toi da/SM: %d\n",
           p.regsPerMultiprocessor, p.maxThreadsPerMultiProcessor, p.maxBlocksPerMultiProcessor);

    const size_t max_bytes = 256u << 20;                  // 256 MiB
    float4* d_in; float* d_out;
    CUDA_CHECK(cudaMalloc((void**)&d_in, max_bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_out, sizeof(float)));
    CUDA_CHECK(cudaMemset(d_in, 0, max_bytes));
    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    const int block = 256, grid = 8 * p.multiProcessorCount;

    printf("vung (MiB)   GB/s doc\n");
    for (size_t bytes = 1u << 20; bytes <= max_bytes; bytes *= 2) {
        size_t n = bytes / sizeof(float4);
        int reps = (int)(max_bytes / bytes) * 4;          // tong luong doc nhu nhau o moi kich thuoc
        read_loop<<<grid, block>>>(d_in, d_out, n, 1);    // warm-up: nap vao L2 neu vua
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaEventRecord(a));
        read_loop<<<grid, block>>>(d_in, d_out, n, reps);
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaEventRecord(b));
        CUDA_CHECK(cudaEventSynchronize(b));
        float ms; CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
        printf("%8zu   %8.1f\n", bytes >> 20, (double)bytes * reps / (ms / 1e3) / 1e9);
    }
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    CUDA_CHECK(cudaFree(d_in)); CUDA_CHECK(cudaFree(d_out));
    return 0;
}
```

Chưa chạy trên GPU thật. Dự đoán: các dòng đầu in số driver báo; nếu báo chí đúng thì dòng L2 là 32768 KB, và dòng shared nên khớp với 100 KB mỗi SM, 99 KB opt-in mỗi block (mục 1). Phần đo: vùng từ 16 MiB trở xuống (nằm trọn trong L2) có thể cho số cao hơn 448 GB/s; vùng từ 64 MiB trở lên phải rơi về dưới 448 GB/s. Chỗ đường cong gãy cho biết dung lượng L2 hiệu dụng trên máy bạn. NVIDIA không công bố băng thông L2 của RTX 5060, nên bài không ghi con số dự đoán cho phần trên.

**Khác CPU ở đâu:** Ryzen 5 4600G có L3 8 MB chung cho 12 luồng; RTX 5060 có L2 32 MB chung cho tới 46.080 luồng sống. L2 của GPU to hơn 4 lần nhưng chia cho mỗi luồng thì nhỏ hơn khoảng 1.000 lần (8 MB / 12 ≈ 683 KB so với 32 MB / 46.080 ≈ 728 B). Trên CPU, cache là cách chính để nhanh; trên GPU, L1/L2 là lưới an toàn cho các truy cập bạn chưa tối ưu, còn dữ liệu dùng lại nhiều lần thì nên đưa vào shared. Một điểm nữa: CPU không cho bạn đổi dung lượng L1; GPU cho chọn tỷ lệ shared/L1 trong khối 128 KB.

**Liên hệ AI:** vì model không vừa L2, tốc độ decode được quyết định bởi DRAM (tuần 11, mục 8). Nhưng các thứ nhỏ và được đọc lại nhiều lần trong một bước, như vector kích hoạt của một token (4096 số bf16 = 8 KB), nằm gọn trong L1/L2 và gần như miễn phí. Khi đọc số "GB/s" trong một bài benchmark LLM, hãy hỏi: dữ liệu có lớn hơn L2 không.

### 5. Occupancy sâu hơn: bốn giới hạn cùng lúc

**Vì sao cần:** tuần 11 tính occupancy chỉ theo thanh ghi. Từ mục 3 trở đi kernel của bạn dùng cả shared memory, và có lúc dùng block nhỏ. Khi đó giới hạn thật có thể là shared hoặc số block, không phải thanh ghi. Tính sai thì bạn tối ưu nhầm chỗ.

**Trực giác:** mỗi SM là một nhà trọ có bốn thứ giới hạn: số giường (48 warp), số phòng (32 block), điện (64K thanh ghi) và nước (100 KB shared). Mỗi đoàn khách (block) đến là lấy đủ phần của cả bốn thứ. Số đoàn vào được là **nhỏ nhất** trong bốn phép chia. Nguồn các giới hạn: [Blackwell Tuning Guide](https://docs.nvidia.com/cuda/blackwell-tuning-guide) (48 warp, 32 block, 64K thanh ghi, 255 thanh ghi/luồng) và bảng [Compute Capabilities](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html) (shared tối đa 100 KB mỗi SM, 99 KB mỗi block; trên 48 KB phải dùng shared động và xin phép rõ ràng).

**Ví dụ tính tay** (thanh ghi làm tròn lên bội của 8 mỗi luồng, như tuần 11):

1. **Block 256, 32 thanh ghi, 24 KB shared.** Warp: 48 / 8 = 6 block. Thanh ghi: 65.536 / (32 × 256) = 8 block. Shared: 100 / 24 = 4,17 → 4 block. Số block: 32. Nhỏ nhất là **4 block** = 32 warp = 67%, bị chặn bởi **shared**. Giảm thanh ghi không giúp gì; phải giảm shared xuống ≤ 16 KB mỗi block (100 / 16 = 6,25 → 6 block) mới đạt 100% theo máy tính đơn giản này. Thực tế driver còn giữ khoảng 1 KB shared mỗi block cho hệ thống (từ compute capability 8.0), nên có thể cần xuống khoảng 15 KB; kiểm bằng occupancy.cu ở dưới.
2. **Block 32, 16 thanh ghi, không shared.** Warp: 48 / 1 = 48. Thanh ghi: 65.536 / (16 × 32) = 128. Số block: **32**. Vậy 32 block = 32 warp = 67%, bị chặn bởi **số block**. Block quá nhỏ thì không bao giờ đầy SM.
3. **Block 256, 42 thanh ghi.** Làm tròn lên 48. Thanh ghi: 65.536 / (48 × 256) = 5,33 → 5 block = 40 warp = 83%. Chỉ cần giảm 2 thanh ghi (xuống 40) là lên 6 block = 100%.
4. **`__launch_bounds__(256, 6)`.** Bạn hứa với compiler: block tối đa 256 luồng và muốn ít nhất 6 block mỗi SM. 6 × 256 = 1.536 luồng chia 65.536 thanh ghi = 42,7 → compiler phải giữ ≤ 40 thanh ghi mỗi luồng. Nếu kernel cần nhiều hơn, phần thừa bị đẩy ra local memory (spill), về bản chất là DRAM qua L1/L2, và có thể chậm hơn.

**Công thức:**

```latex
\text{block/SM} = \min\left(\left\lfloor \frac{48}{w} \right\rfloor, 32, \left\lfloor \frac{65536}{r \cdot 32w} \right\rfloor, \left\lfloor \frac{100\text{ KB}}{s} \right\rfloor\right), \qquad \text{occupancy} = \frac{\text{block/SM} \times w}{48}
```

với w = số warp mỗi block, r = số thanh ghi mỗi luồng (đã làm tròn), s = shared mỗi block.

**Code 1** (python thuần, máy tính occupancy):

```python
# occupancy.py — occupancy ly thuyet tren RTX 5060 (compute capability 12.0)
# Gioi han: Blackwell Tuning Guide + bang Compute Capabilities; thanh ghi lam tron len boi 8/luong (tuan 11)
MAX_WARPS, MAX_BLOCKS, REGS, SHARED_SM = 48, 32, 65536, 100 * 1024

def occupancy(block, regs, shared):
    warps_blk = (block + 31) // 32
    regs = (regs + 7) // 8 * 8                       # cap theo boi 8 thanh ghi moi luong
    lim = {
        "warp": MAX_WARPS // warps_blk,
        "block": MAX_BLOCKS,
        "thanh ghi": REGS // (regs * warps_blk * 32) if regs else 10**9,
        "shared": SHARED_SM // shared if shared else 10**9,   # khong dung shared: khong chan
    }
    nb = min(lim.values())
    chan = [k for k, v in lim.items() if v == nb]
    return nb, nb * warps_blk, lim, chan

cases = [
    ("A: 256 luong, 64 reg, 0 KB", 256, 64, 0),
    ("B: 256 luong, 32 reg, 24 KB", 256, 32, 24 * 1024),
    ("C: 32 luong, 16 reg, 0 KB", 32, 16, 0),
    ("D: 128 luong, 40 reg, 8 KB", 128, 40, 8 * 1024),
    ("E: transpose (gia su 30 reg), 4224 B", 256, 30, 4224),
    ("F: 256 luong, 42 reg, 0 KB", 256, 42, 0),
]
for ten, b, r, s in cases:
    nb, w, lim, chan = occupancy(b, r, s)
    print(f"{ten:40s}: {nb:2d} block, {w:2d} warp = {w/MAX_WARPS:4.0%}  bi chan boi {', '.join(chan)}")
print("chi tiet B:", occupancy(256, 32, 24 * 1024)[2])
# __launch_bounds__(256, 6): 6 block x 256 = 1536 luong phai vua 65536 thanh ghi
print(f"launch_bounds(256,6): toi da {65536 // 1536} thanh ghi/luong -> lam tron xuong boi 8 = {65536 // 1536 // 8 * 8}")
```

Kết quả thật:

```bash
A: 256 luong, 64 reg, 0 KB              :  4 block, 32 warp =  67%  bi chan boi thanh ghi
B: 256 luong, 32 reg, 24 KB             :  4 block, 32 warp =  67%  bi chan boi shared
C: 32 luong, 16 reg, 0 KB               : 32 block, 32 warp =  67%  bi chan boi block
D: 128 luong, 40 reg, 8 KB              : 12 block, 48 warp = 100%  bi chan boi warp, thanh ghi, shared
E: transpose (gia su 30 reg), 4224 B    :  6 block, 48 warp = 100%  bi chan boi warp
F: 256 luong, 42 reg, 0 KB              :  5 block, 40 warp =  83%  bi chan boi thanh ghi
chi tiet B: {'warp': 6, 'block': 32, 'thanh ghi': 8, 'shared': 4}
launch_bounds(256,6): toi da 42 thanh ghi/luong -> lam tron xuong boi 8 = 40
```

Máy tính này bỏ qua vài chi tiết phần cứng (ví dụ cách shared được cấp theo từng mức), nên coi là ước lượng. Con số có thẩm quyền là của driver, lấy bằng code dưới.

**Code 2** (CUDA, `occupancy.cu`; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang). Hàm [`cudaOccupancyMaxActiveBlocksPerMultiprocessor(int* numBlocks, const void* func, int blockSize, size_t dynamicSMemSize)`](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__OCCUPANCY.html) "trả về trong `*numBlocks` số block hoạt động tối đa trên mỗi SM" cho một kernel cụ thể; nó biết số thanh ghi thật mà compiler đã cấp. `__launch_bounds__(maxThreadsPerBlock, minBlocksPerMultiprocessor)` được mô tả ở mục Launch Bounds của CUDA C++ Programming Guide (phiên viết bài không mở lại được trang này; hãy đọc mục đó trước khi dùng):

```cpp
// occupancy.cu — hoi driver: moi SM chay duoc bao nhieu block cua kernel nay?
// nvcc -O3 -arch=sm_120 -Xptxas -v occupancy.cu -o occupancy   |   ./occupancy
// (-Xptxas -v in so thanh ghi va shared moi kernel ngay luc bien dich)
#include "cuda_check.h"

// Kernel "nang": nhieu bien tam song cung luc -> compiler can nhieu thanh ghi
__global__ void heavy(const float* in, float* out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    float v[16];
    for (int k = 0; k < 16; k++) v[k] = in[(i + k * 4096) % n];
    float s = 0.f;
    for (int k = 0; k < 16; k++) s += v[k] * v[(k + 5) % 16];
    out[i] = s;
}

// Cung than kernel, nhung hua voi compiler: block <= 256 luong, muon >= 6 block/SM
// -> compiler phai giu so thanh ghi du nho de 6 x 256 = 1536 luong cung song
__global__ void __launch_bounds__(256, 6) heavy_lb(const float* in, float* out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    float v[16];
    for (int k = 0; k < 16; k++) v[k] = in[(i + k * 4096) % n];
    float s = 0.f;
    for (int k = 0; k < 16; k++) s += v[k] * v[(k + 5) % 16];
    out[i] = s;
}

// Kernel dung shared dong (dynamic shared memory) de thu gioi han do shared
__global__ void with_shared(const float* in, float* out, int n) {
    extern __shared__ float buf[];
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    buf[threadIdx.x] = (i < n) ? in[i] : 0.f;
    __syncthreads();
    if (i < n) out[i] = buf[blockDim.x - 1 - threadIdx.x];
}

template <class K>
static void report(const char* ten, K kernel, int block, size_t shared, int max_warps) {
    cudaFuncAttributes fa;
    CUDA_CHECK(cudaFuncGetAttributes(&fa, kernel));
    int nb = 0;
    CUDA_CHECK(cudaOccupancyMaxActiveBlocksPerMultiprocessor(&nb, kernel, block, shared));
    int warps = nb * ((block + 31) / 32);
    printf("%-22s block %4d, shared %6zu B: %3d thanh ghi/luong -> %2d block/SM, %2d warp = %3.0f%%\n",
           ten, block, shared, fa.numRegs, nb, warps, 100.0 * warps / max_warps);
}

int main() {
    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    int max_warps = p.maxThreadsPerMultiProcessor / 32;            // 1536 / 32 = 48 tren RTX 5060
    printf("%s: toi da %d warp/SM, %d block/SM\n", p.name, max_warps, p.maxBlocksPerMultiProcessor);

    report("heavy", heavy, 256, 0, max_warps);
    report("heavy_lb (256, 6)", heavy_lb, 256, 0, max_warps);
    report("with_shared", with_shared, 256, 1024, max_warps);
    report("with_shared", with_shared, 256, 24 * 1024, max_warps);
    report("with_shared", with_shared, 32, 128, max_warps);         // block nho: chan boi so block
    return 0;
}
```

Chưa chạy trên GPU thật. Điều chắc chắn: dòng `heavy_lb` có số thanh ghi ≤ 40 và ít nhất 6 block/SM; dòng `with_shared` 24 KB theo máy tính trên là 4 block (nếu driver báo ít hơn, phần chênh là shared mà hệ thống giữ lại; hãy ghi chú lại); dòng block 32 tối đa 32 block = 67%. Số thanh ghi của `heavy` phụ thuộc compiler; so nó với dòng `-Xptxas -v` in lúc biên dịch.

**Khác CPU ở đâu:** trên CPU, số luồng phần cứng cố định (12 trên 4600G) và không phụ thuộc code; hàm dùng nhiều biến thì compiler cất bớt ra stack, và hệ điều hành đổi luồng bằng cách cất thanh ghi ra bộ nhớ. Trên GPU, tài nguyên của SM bị chia cố định lúc block được xếp vào: mỗi thanh ghi thêm cho **một** luồng là thêm cho **mọi** luồng của kernel, và có thể làm mất cả một block (ví dụ 3: 42 thay vì 40 thanh ghi làm mất 17% occupancy). Vì vậy trên GPU, số thanh ghi và số byte shared là thông số thiết kế, không phải chi tiết của compiler.

**Liên hệ AI:** các kernel attention kiểu FlashAttention nạp ô Q, K, V vào shared nên thường bị chặn bởi **shared** chứ không bởi thanh ghi (mục 8 tính ví dụ cụ thể). Khi đọc mã nguồn các thư viện đó, bạn sẽ thấy `__launch_bounds__` và các bảng cấu hình "block bao nhiêu luồng, ô bao nhiêu" riêng cho từng đời GPU: đó chính là phép tính của mục này, làm sẵn cho từng chip.

### 6. Roofline đầy đủ: đặt mọi kernel lên một biểu đồ

**Vì sao cần:** tuần 11 mới tính điểm gãy (≈ 43 FLOP/byte). Tuần này bạn dùng roofline để trả lời hai câu **trước** khi tối ưu: kernel này nhanh nhất được bao nhiêu, và nên tối ưu phía bộ nhớ hay phía tính toán. Kernel đã đạt 90% trần thì đừng tốn thêm một buổi cho nó.

**Trực giác:** một xưởng có hai giới hạn: xe chở nguyên liệu về (448 GB/s) và số công nhân (19,2 TFLOP/s). Mỗi sản phẩm cần một tỉ lệ "việc trên mỗi kg nguyên liệu", gọi là cường độ tính toán I (FLOP trên mỗi byte đọc ghi DRAM). I thấp thì công nhân ngồi chờ xe, I cao thì xe chờ công nhân. Trần là cái nhỏ hơn trong hai thứ đó. Tensor Core là một tổ công nhân khác, nhanh hơn, chỉ làm phép nhân ma trận ở kiểu số thấp: nó nâng mái ngang lên nhưng **không** nâng đường xiên.

Trần Tensor Core bf16 dùng dưới đây là 38,4 TFLOP/s, lấy từ doc AI tuần 11 và là **ước lượng**. Bảng RTX 50 trên [Wikipedia](https://en.wikipedia.org/wiki/GeForce_RTX_50_series) ghi "Tensor compute" của RTX 5060 là 76,8 (dày) / 153,5 (thưa) mà không ghi rõ kiểu số và kiểu cộng dồn, nên bài không dùng số đó.

**Ví dụ tính tay** (float32, chỉ đếm byte đi từ DRAM):

1. **vadd** c = a + b: mỗi phần tử 1 phép cộng, đọc a, b và ghi c = 12 B. I = 1 / 12 ≈ 0,083. Trần = 0,083 × 448 ≈ 37 GFLOP/s, chưa tới 0,2% của 19,2 TFLOP/s.
2. **saxpy** y = a·x + y: 2 phép (nhân, cộng), đọc x, y và ghi y = 12 B. I = 2 / 12 ≈ 0,167, trần ≈ 75 GFLOP/s.
3. **transpose** (mục 3): 0 phép tính, nên không có điểm trên trục FLOP. Kernel không tính gì thì đánh giá bằng GB/s so với 448 GB/s (trần thời gian 0,30 ms cho N = 4096).
4. **reduction** (tính tổng N float, Bài giảng 2): N − 1 phép cộng cho 4N byte đọc vào. I ≈ 0,25, trần ≈ 112 GFLOP/s. Với N = 2²⁴: 67.108.864 B / 448 GB/s ≈ 0,15 ms là thời gian ngắn nhất có thể. Bài giảng 2 so mọi phiên bản (bản 0–4 và CUB) với con số này.
5. **matmul naive** (mỗi luồng một ô C, đọc hàng A và cột B thẳng từ DRAM): 2N phép cho 2N float = 8N byte. I = 0,25, trần ≈ 112 GFLOP/s. Đây là trường hợp xấu nhất, coi như L1/L2 không giữ được gì; thực tế cache giúp một phần.
6. **matmul tiled** với ô T × T trong shared: để tính một ô C cỡ T × T, block nạp N/T cặp ô của A và B, mỗi cặp 2 × T² × 4 byte, tổng 8NT byte, cho 2N · T² phép. I = T / 4. T = 16 → 4; T = 32 → 8 FLOP/byte, trần ≈ 3,6 TFLOP/s. Vẫn **dưới** điểm gãy 43: chỉ tiling bằng shared thì chưa đủ, cần thêm tiling trong thanh ghi (tuần 13).
7. **matmul lý tưởng** N = 4096 (tuần 11): I ≈ 683, vượt xa điểm gãy, trần = 19,2 TFLOP/s.

Đổi ra thời gian cho matmul 4096 × 4096 (2N³ ≈ 1,37 × 10¹¹ phép): naive ≥ 1,23 s, tiled T = 32 ≥ 38 ms, đỉnh FP32 ≥ 7,2 ms. Cùng một phép toán, chênh nhau 170 lần chỉ vì cách dùng bộ nhớ.

**Công thức:**

```latex
P \le \min\left(P_{\text{đỉnh}},\; I \times BW\right), \qquad I = \frac{\text{FLOP}}{\text{byte DRAM}}, \qquad I_{\text{gãy}} = \frac{P_{\text{đỉnh}}}{BW} \approx 43 \;(\text{FP32}),\; 86 \;(\text{bf16, ước lượng})
```

**Code** (python + matplotlib, chạy được, xuất `roofline_rtx5060.png`):

```python
# roofline.py — roofline RTX 5060: tinh tran cho tung kernel va ve ra roofline_rtx5060.png
# Chay: python3 roofline.py   (can matplotlib: pip install matplotlib)
import numpy as np
import matplotlib
matplotlib.use("Agg")                                  # ve ra file, khong can man hinh
import matplotlib.pyplot as plt

BW = 448e9                                             # byte/s, GDDR7 (tuan 11)
PEAK_FP32 = 19.2e12                                    # FLOP/s, CUDA core FP32 (tuan 11)
PEAK_TC = 38.4e12                                      # FLOP/s, Tensor Core bf16: UOC LUONG (doc AI tuan 11)

def tran(I, peak):                                     # P = min(peak, I x BW)
    return min(peak, I * BW)

N, T = 4096, 32
kernels = [                                            # (ten, FLOP moi phan tu / byte moi phan tu)
    ("vadd  c=a+b", 1 / 12),                           # 1 phep cong; doc a, b + ghi c = 12 B
    ("saxpy y=a*x+y", 2 / 12),                         # nhan + cong; doc x, y + ghi y = 12 B
    ("reduction tong", 1 / 4),                         # ~1 phep cong moi float 4 B doc vao
    ("matmul naive", 2 * N / (8 * N)),                 # moi C[i][j]: 2N phep, doc 2N float tu DRAM
    (f"matmul tiled T={T}", 2 * N / (8 * N / T)),      # moi phan tu A, B doc 1 lan moi o T x T
    ("decode 7B 4-bit, batch 1", 2 / 0.5),             # tuan 11: 2 phep / 0,5 byte trong so
    (f"matmul ly tuong N={N}", N / 6),                 # tuan 11: 2N^3 / 12N^2
]
print(f"diem gay FP32: {PEAK_FP32/BW:5.1f} FLOP/byte | Tensor Core bf16 (uoc luong): {PEAK_TC/BW:5.1f}")
print("transpose: 0 FLOP -> khong co diem tren roofline; danh gia bang GB/s so voi 448")
for ten, I in kernels:
    p = tran(I, PEAK_FP32)
    loai = "bo nho" if I * BW < PEAK_FP32 else "tinh toan"
    print(f"{ten:26s}: I = {I:7.3f} FLOP/byte -> tran {p/1e12:6.3f} TFLOP/s (gioi han {loai})")

# --- Ve ---
I = np.logspace(-2, 3, 400)
fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
ax.loglog(I, np.minimum(PEAK_FP32, I * BW) / 1e12, color="#1f4e79", lw=2.2, label="FP32 CUDA core (19,2 TFLOP/s)")
ax.loglog(I, np.minimum(PEAK_TC, I * BW) / 1e12, color="#b0413e", lw=1.6, ls="--",
          label="Tensor Core bf16 (38,4 TFLOP/s, uoc luong)")
for ten, x in kernels:
    y = tran(x, PEAK_FP32) / 1e12
    ax.plot(x, y, "o", color="#333333", ms=5)
    lech = {"saxpy y=a*x+y": (-64, 3), "reduction tong": (10, -12), "matmul naive": (8, 6)}.get(ten, (6, -12 if x > 40 else 4))
    ax.annotate(ten, (x, y), textcoords="offset points", xytext=lech, fontsize=8)
for peak in (PEAK_FP32, PEAK_TC):
    ax.axvline(peak / BW, color="#999999", lw=0.8, ls=":")
    ax.text(peak / BW * 1.05, 1.5e-2, f"{peak/BW:.0f}", fontsize=8, color="#666666")
ax.set_xlabel("Cuong do tinh toan I (FLOP/byte doc tu DRAM)")
ax.set_ylabel("Tran hieu nang (TFLOP/s)")
ax.set_title("Roofline RTX 5060: P = min(dinh, I x 448 GB/s)")
ax.set_ylim(1e-2, 1e2)
ax.grid(True, which="major", lw=0.4, alpha=0.5)
ax.legend(loc="upper left", fontsize=8)
fig.tight_layout()
fig.savefig("roofline_rtx5060.png")
print("da ghi roofline_rtx5060.png")
```

Kết quả thật (matplotlib 3.11.2):

```bash
diem gay FP32:  42.9 FLOP/byte | Tensor Core bf16 (uoc luong):  85.7
transpose: 0 FLOP -> khong co diem tren roofline; danh gia bang GB/s so voi 448
vadd  c=a+b               : I =   0.083 FLOP/byte -> tran  0.037 TFLOP/s (gioi han bo nho)
saxpy y=a*x+y             : I =   0.167 FLOP/byte -> tran  0.075 TFLOP/s (gioi han bo nho)
reduction tong            : I =   0.250 FLOP/byte -> tran  0.112 TFLOP/s (gioi han bo nho)
matmul naive              : I =   0.250 FLOP/byte -> tran  0.112 TFLOP/s (gioi han bo nho)
matmul tiled T=32         : I =   8.000 FLOP/byte -> tran  3.584 TFLOP/s (gioi han bo nho)
decode 7B 4-bit, batch 1  : I =   4.000 FLOP/byte -> tran  1.792 TFLOP/s (gioi han bo nho)
matmul ly tuong N=4096    : I = 682.667 FLOP/byte -> tran 19.200 TFLOP/s (gioi han tinh toan)
da ghi roofline_rtx5060.png
```

&#91;image: Roofline RTX 5060: đường liền là trần FP32, đường đứt là trần Tensor Core bf16 ước lượng; mọi kernel trừ matmul lý tưởng nằm trên đoạn xiên\]

Đọc hình: sáu trong bảy điểm nằm trên đoạn xiên, nơi hai đường FP32 và Tensor Core trùng nhau. Với các kernel đó, Tensor Core không giúp gì; muốn nhanh hơn phải dịch điểm sang phải (đọc ít byte hơn cho cùng số phép) hoặc đẩy điểm đo thật lên sát đường xiên (coalescing, mục 2). Khi có số đo thật từ mục 7, thêm chúng vào danh sách `kernels` dưới dạng (I, TFLOP/s đo được) để thấy mỗi kernel cách trần bao xa.

**Khác CPU ở đâu:** roofline dùng được cho cả CPU. Với Ryzen 5 4600G (51,2 GB/s, tuần 11), điểm gãy phụ thuộc vào sức tính đỉnh của 6 lõi với AVX2, con số bài này không tính vì chưa có nguồn về số đơn vị FMA mỗi lõi. Khác biệt thực tế: CPU có cache lớn cho mỗi luồng nên cường độ tính toán "thật" (tính theo byte RAM) thường tự cao lên mà bạn không cần làm gì; trên GPU, I của matmul chỉ tăng từ 0,25 lên 8 khi bạn tự viết tiling. Trên GPU, nhích điểm sang phải là việc của người viết kernel.

**Liên hệ AI:** điểm "decode 7B 4-bit, batch 1" (I = 4) nằm sâu trong vùng giới hạn bộ nhớ, cách điểm gãy FP32 khoảng 10 lần và điểm gãy Tensor Core khoảng 20 lần. Vì vậy khi sinh token, đổi sang GPU có Tensor Core mạnh hơn mà băng thông như cũ thì gần như không nhanh hơn. Prefill (xử lý cả prompt một lúc) giống matmul lớn, nằm bên phải điểm gãy, và đó mới là nơi Tensor Core phát huy.

### 7. Đo bằng Nsight Compute: kiểm dự đoán bằng bộ đếm phần cứng

**Vì sao cần:** `cudaEvent` chỉ cho biết kernel chạy bao lâu. Nó không cho biết vì sao. Nsight Compute (lệnh `ncu`, có sẵn trong CUDA Toolkit) đọc bộ đếm của GPU: bao nhiêu byte thật sự đi từ DRAM, SM bận bao nhiêu phần trăm, bao nhiêu warp thật sự sống. Mọi dự đoán ở mục 2–6 đều kiểm được bằng nó.

**Trực giác:** `cudaEvent` là đồng hồ bấm giờ của vận động viên; Nsight Compute là máy đo nhịp tim và oxy. Ba chỉ số đọc đầu tiên, tên metric lấy từ [Compute Triage Guide](https://docs.nvidia.com/nsight-compute/ComputeTriage/index.html) của NVIDIA và [trả lời của nhân viên NVIDIA trên diễn đàn](https://forums.developer.nvidia.com/t/what-is-l2-l1-dram-throughput-here/294652):

| Chỉ số | Tên metric | Ý nghĩa |
| --- | --- | --- |
| DRAM throughput | `dram__throughput.avg.pct_of_peak_sustained_elapsed` | % của băng thông DRAM đỉnh, tính cả đọc lẫn ghi ("For DRAM the throughput is the read + write bandwidth") |
| SM throughput | `sm__throughput.avg.pct_of_peak_sustained_elapsed` | % của đơn vị bận nhất trong SM so với đỉnh |
| Achieved occupancy | `sm__warps_active.avg.pct_of_peak_sustained_active` | số warp sống trung bình / số tối đa, đo thật |
| Byte DRAM | `dram__bytes_read.sum`, `dram__bytes_write.sum` | số byte đọc / ghi DRAM thật |

Ghi chú nguồn: tên `dram__throughput` lấy từ trả lời trên diễn đàn; trang Compute Triage dùng bản cấp GPU `gpu__dram_throughput.avg.pct_of_peak_sustained_elapsed`. Hai dòng `sm__throughput` và `sm__warps_active` có nguyên văn trong trang Compute Triage. Tên nào không có trên bản `ncu` của bạn thì tìm bằng `ncu --query-metrics`.

Tên metric có dạng `đơn-vị__bộ-đếm.gộp.phụ-metric` ([Kernel Profiling Guide](https://docs.nvidia.com/nsight-compute/2023.3/ProfilingGuide/index.html)): `dram__throughput` là bộ đếm, `.avg` là lấy trung bình qua các đơn vị, `.pct_of_peak_sustained_elapsed` là phần trăm so với đỉnh trong suốt thời gian chạy. Theo cùng tài liệu, occupancy là "tỉ lệ warp hoạt động trên mỗi SM so với số warp hoạt động tối đa"; section Occupancy in cả **theoretical** (con số mục 5 tính) lẫn **achieved** (con số đo).

Cách đọc nhanh: DRAM throughput cao (gần 80–90%) và SM thấp → kernel bị chặn bởi bộ nhớ, đúng với vị trí trên đoạn xiên của roofline. Cả hai đều thấp → kernel không tạo đủ việc (ít warp, ít byte đang bay, hoặc chờ `__syncthreads`). Achieved thấp hơn hẳn theoretical → block không đều hoặc grid quá nhỏ so với 30 SM.

**Ví dụ tính tay** (dự đoán `dram__bytes_read.sum` cho một lần chạy `stride_copy` ở mục 2, m = 4 Mi float):

1. Stride 1: 4 Mi × 4 B = 16,8 MB đọc, đúng bằng số byte có ích.
2. Stride 2: mỗi warp 8 sector thay vì 4 → 33,6 MB, gấp đôi.
3. Stride ≥ 8: mỗi luồng một sector 32 B → 4 Mi × 32 B = 134,2 MB, gấp 8 lần. Đọc 134,2 MB ở 448 GB/s mất ít nhất 0,30 ms, trong khi stride 1 chỉ cần 0,037 ms.
4. Nếu `ncu` báo stride 8 chỉ đọc khoảng 17 MB thay vì khiến 134 MB như mô hình dự đoán, thì không phải do L2 (134 MB không vừa L2 32 MB, mục 4): hoặc mô hình đếm sector của bạn sai, hoặc bạn đang đo nhầm kernel, hãy kiểm lại cả hai. Trang Compute Triage nhắc tới tùy chọn `--cache-control none` dành cho trường hợp muốn giữ nguyên trạng thái cache; mặc định của `ncu` là xoá cache trước khi đo, nên số đo gần với mô hình "mọi thứ đi từ DRAM".

**Công thức:**

```latex
\text{băng thông DRAM đo} = \frac{\texttt{dram\_\_bytes\_read.sum} + \texttt{dram\_\_bytes\_write.sum}}{\text{thời gian kernel}}, \qquad \text{hệ số lãng phí} = \frac{\text{byte DRAM}}{\text{byte có ích}}
```

**Code 1** (python thuần, viết dự đoán ra trước khi mở `ncu`):

```python
# ncu_predict.py — du doan dram__bytes_read.sum cho moi lan chay stride_copy (m = 4 Mi float)
# Mo hinh: moi luong doc 4 B; DRAM giao theo sector 32 B; vung doc lon hon L2 nen khong tai su dung
m, SECTOR, BW = 1 << 22, 32, 448e9
for s in (1, 2, 4, 8, 16, 32):
    sectors = m * min(4 * s, SECTOR) // SECTOR if s < 8 else m      # s >= 8: moi luong 1 sector
    doc = sectors * SECTOR
    print(f"stride {s:2d}: doc DRAM ~ {doc/1e6:6.1f} MB (gap {doc/(m*4):3.0f} lan byte co ich),"
          f" thoi gian doc toi thieu {doc/BW*1e3:5.3f} ms")
```

Kết quả thật:

```bash
stride  1: doc DRAM ~   16.8 MB (gap   1 lan byte co ich), thoi gian doc toi thieu 0.037 ms
stride  2: doc DRAM ~   33.6 MB (gap   2 lan byte co ich), thoi gian doc toi thieu 0.075 ms
stride  4: doc DRAM ~   67.1 MB (gap   4 lan byte co ich), thoi gian doc toi thieu 0.150 ms
stride  8: doc DRAM ~  134.2 MB (gap   8 lan byte co ich), thoi gian doc toi thieu 0.300 ms
stride 16: doc DRAM ~  134.2 MB (gap   8 lan byte co ich), thoi gian doc toi thieu 0.300 ms
stride 32: doc DRAM ~  134.2 MB (gap   8 lan byte co ich), thoi gian doc toi thieu 0.300 ms
```

**Code 2** (lệnh `ncu` trên PC; chưa chạy vì sandbox không có GPU). Tên section `SpeedOfLight`, `Occupancy`, `MemoryWorkloadAnalysis` lấy từ Kernel Profiling Guide; `--list-sections`, `--query-metrics`, `--kernel-name`, `--set full` có trong các trang NVIDIA đã dẫn. `--launch-count` và `--csv` là tùy chọn của `ncu` được mô tả trong tài liệu Nsight Compute CLI (--launch-count: "Limit the number of profiled kernel launches"; --csv: "Use comma-separated values as console output"); vẫn nên chạy `ncu --help` để kiểm trên bản của bạn:

```bash
# 0) Xem section va metric co tren may ban
ncu --list-sections
ncu --query-metrics | grep -i bank          # tim ten metric bank conflict cua shared memory

# 1) Ba section chinh cho mot kernel (chi do 1 lan goi de nhanh)
ncu --section SpeedOfLight --section Occupancy --section MemoryWorkloadAnalysis \
    --kernel-name transpose_shared --launch-count 1 ./transpose

# 2) Dung metric cua bang tren, xuat CSV de so voi du doan
ncu --metrics dram__throughput.avg.pct_of_peak_sustained_elapsed,sm__throughput.avg.pct_of_peak_sustained_elapsed,sm__warps_active.avg.pct_of_peak_sustained_active,dram__bytes_read.sum,dram__bytes_write.sum \
    --kernel-name stride_copy --csv ./stride_copy > stride.csv

# 3) Bao cao day du, mo bang giao dien Nsight Compute (ncu-ui) de xem bieu do roofline co san
ncu --set full -o transpose_report --kernel-name transpose_naive --launch-count 1 ./transpose
```

`stride_copy` gọi kernel 11 lần cho mỗi stride; lệnh (2) đo tất cả nên chạy lâu hơn nhiều so với chạy thường: `ncu` chạy lại mỗi kernel nhiều lần để đọc đủ bộ đếm. Thời gian in ra khi đang profile không dùng để so tốc độ. Report của `--set full` có sẵn biểu đồ roofline (Kernel Profiling Guide: "Roofline charts provide a very helpful way to visualize achieved performance"), đối chiếu được với hình ở mục 6. Nếu `ncu` báo không có quyền đọc bộ đếm hiệu năng, chạy lại với quyền quản trị (Windows: mở terminal bằng Run as administrator; Linux: `sudo`).

**Khác CPU ở đâu:** trên CPU, công cụ như `perf` đếm sự kiện cho **cả chương trình** trong khi nó chạy một lần. Trên GPU, đơn vị đo là **từng kernel**, và `ncu` chạy lại kernel đó nhiều lần để thu đủ bộ đếm, nên chương trình dưới `ncu` chậm hơn hẳn. Câu hỏi cũng khác: trên CPU bạn thường hỏi "cache miss bao nhiêu"; trên GPU câu đầu tiên là "đạt bao nhiêu % của DRAM hoặc SM" (Speed Of Light), vì hầu hết kernel chỉ cần biết mình đang ở đoạn nào của roofline.

**Liên hệ AI:** khi đọc một kernel decode (nhân ma trận–vector), con số cần nhìn là `dram__throughput`: kernel tốt đạt phần trăm cao của 448 GB/s, còn `sm__throughput` thấp là bình thường. Ngược lại, với kernel prefill hay matmul lớn thì `sm__throughput` (và các pipe Tensor Core, tìm bằng `ncu --query-metrics | grep sm__pipe_` như trang Compute Triage gợi ý) mới là thước đo. PyTorch cũng profile được bằng `ncu python script.py` với `--kernel-name` để lọc đúng kernel cần xem.

### 8. Liên hệ AI: decode bị chặn bởi bộ nhớ, FlashAttention sống nhờ shared memory

**Vì sao cần:** hai ý quan trọng nhất của phần AI đều là chuyện bộ nhớ. Tuần 12 của lộ trình AI giải thích vì sao sinh token (decode) chậm dù GPU rảnh. Tuần 11 của lộ trình AI giới thiệu FlashAttention. Mục này dùng công cụ của bài (sector, L2, occupancy, roofline) để tính hai chuyện đó bằng số.

**Trực giác:** decode giống đọc toàn bộ một cuốn từ điển để viết ra một chữ: số trang đọc (byte) quyết định tốc độ, không phải tốc độ viết. Việc của người viết kernel là lật trang đúng cách (coalesced) để không phải đọc thừa. Attention thường giống chép cả một bảng nháp khổng lồ ra kho rồi mang về đọc lại; FlashAttention làm nháp từng mẩu nhỏ ngay trên bàn (shared memory) và không bao giờ mang bảng nháp ra kho.

**Ví dụ tính tay** (model kiểu 7B: 32 lớp, 32 head × 128 = 4096 chiều; bỏ qua GQA, nên số KV cache là trần trên):

1. **Coalescing trong nhân ma trận–vector.** Trọng số bf16 \[4096 × 4096\] lưu theo hàng. Nếu mỗi *luồng* lo một hàng, một lệnh đọc của warp chạm 32 hàng khác nhau, cách nhau 8 KB: 32 sector cho 64 B cần dùng, hiệu suất 6,25% cho lệnh đó (L1 có thể cứu một phần ở các lần lặp sau, nhưng không đáng tin cậy). Nếu mỗi *warp* lo một hàng, 32 luồng đọc 32 số liền nhau = 64 B = 2 sector, hiệu suất 100%. Đây là lý do tuần 11 nói kernel decode "giao mỗi hàng cho cả một warp".
2. **KV cache cũng là byte phải đọc.** Ngữ cảnh T token, K và V bf16: 2 × 32 lớp × T × 4096 × 2 B. T = 4096 → 2,15 GB, cộng 3,5 GB trọng số 4 bit = 5,65 GB mỗi token → trần 448 / 5,65 ≈ 79 token/s, thấp hơn con số 128 token/s của tuần 11 (chỉ tính trọng số). Cả hai đều gấp hàng trăm lần L2 32 MB, nên mỗi token đều đi ra DRAM.
3. **Attention thường khi T = 4096** (prefill hoặc huấn luyện): ma trận điểm S của một head là 4096 × 4096 × 2 B = 32 MiB. Ghi S, đọc lại cho softmax, đọc lại để nhân V: ít nhất 3 lượt × 32 MiB × 32 head ≈ 3 GiB qua DRAM mỗi lớp, tức ≥ 7,2 ms mỗi lớp chỉ để di chuyển S.
4. **FlashAttention** cắt Q, K, V thành ô nhỏ nằm trong shared. Ví dụ ô 64 hàng × 128 chiều bf16: Q + K + V = 3 × 64 × 128 × 2 B = 48 KB mỗi block. Theo mục 5: 100 KB / 48 KB → 2 block mỗi SM, bị chặn bởi **shared**. Occupancy thấp nhưng không sao: S không bao giờ ra DRAM, nên 3 GiB mỗi lớp ở ví dụ 3 biến mất. Kích thước ô 64 × 128 ở đây là ví dụ để tính, không phải cấu hình của một thư viện cụ thể.

**Công thức:**

```latex
\text{token/s} \le \frac{BW}{\text{byte trọng số} + \text{byte KV cache}}, \qquad \text{byte}_{S} = 3 \times T^2 \times 2 \times H \;\text{(attention thường, mỗi lớp)}
```

**Code** (python thuần):

```python
# ai_memory.py — bo nho GPU trong LLM: decode (tuan 12 AI) va attention (FlashAttention, tuan 11 AI)
BW, MiB = 448e9, 1024 * 1024
L, H, DH = 32, 32, 128                 # model kieu 7B: 32 lop, 32 head x 128 = 4096 chieu (khong tinh GQA)
D = H * DH

# (a) Nhan ma tran-vector, trong so bf16 [4096 x 4096] luu theo hang
# Cach 1: moi LUONG mot hang -> moi lenh doc, 32 luong o 32 hang khac nhau -> 32 sector cho 32 x 2 B
# Cach 2: moi WARP mot hang -> 32 luong doc 32 so bf16 lien nhau = 64 B = 2 sector
for ten, sec, can in (("luong/hang", 32, 32 * 2), ("warp/hang ", 2, 32 * 2)):
    print(f"matvec {ten}: {sec:2d} sector moi lenh doc, hieu suat {can/(sec*32):6.1%}")

# (b) KV cache doc them moi token khi ngu canh dai T (bf16, K va V)
w = 7e9 * 0.5                           # trong so 4-bit (tuan 11)
for T in (1024, 4096):
    kv = 2 * L * T * D * 2
    print(f"T={T:5d}: KV cache {kv/1e9:4.2f} GB + trong so {w/1e9:3.1f} GB -> tran {BW/(kv+w):4.0f} token/s (batch 1)")

# (c) Attention: ma tran diem T x T moi head
T = 4096
S = T * T * 2                           # bf16
naive = 3 * S * H                       # ghi S, doc lai cho softmax, doc lai de nhan V (toi thieu ~3 luot)
print(f"attention thuong T={T}: S moi head {S/MiB:.0f} MiB, ~{naive/2**30:.1f} GiB qua DRAM moi lop"
      f" -> >= {naive/BW*1e3:.1f} ms moi lop chi de di chuyen S")
# FlashAttention: o Q, K, V kich thuoc Br = Bc = 64 hang x 128 chieu bf16 nam trong shared
Br = Bc = 64
tile = (Br + 2 * Bc) * DH * 2
print(f"FlashAttention o 64x128: Q+K+V = {tile/1024:.0f} KB shared/block -> {100*1024//tile} block/SM"
      f" (gioi han shared 100 KB, muc 5); S khong bao gio ra DRAM")
```

Kết quả thật:

```bash
matvec luong/hang: 32 sector moi lenh doc, hieu suat   6.2%
matvec warp/hang :  2 sector moi lenh doc, hieu suat 100.0%
T= 1024: KV cache 0.54 GB + trong so 3.5 GB -> tran  111 token/s (batch 1)
T= 4096: KV cache 2.15 GB + trong so 3.5 GB -> tran   79 token/s (batch 1)
attention thuong T=4096: S moi head 32 MiB, ~3.0 GiB qua DRAM moi lop -> >= 7.2 ms moi lop chi de di chuyen S
FlashAttention o 64x128: Q+K+V = 48 KB shared/block -> 2 block/SM (gioi han shared 100 KB, muc 5); S khong bao gio ra DRAM
```

**Khác CPU ở đâu:** chạy LLM bằng CPU cũng bị chặn bởi băng thông (tuần 11, mục 7), nhưng CPU không có bài toán "mỗi luồng một hàng hay mỗi warp một hàng": một lõi đọc trọn một hàng liên tục và bộ nạp trước tự lo. Phần attention trên CPU cũng được cache L2/L3 lớn che bớt; trên GPU, nếu kernel không tự giữ ô trong shared như FlashAttention thì S đi thẳng ra DRAM.

**Liên hệ AI:** ba con số nên mang sang phần AI. Một: trần token/s = băng thông chia tổng byte phải đọc mỗi token, và KV cache có thể lớn ngang trọng số khi ngữ cảnh dài (đó là lý do các model mới dùng GQA và lượng tử hoá KV cache). Hai: kernel decode tốt là kernel đạt gần 448 GB/s, kiểm bằng `dram__throughput` (mục 7). Ba: FlashAttention không giảm số phép tính; nó giảm số byte đi qua DRAM bằng shared memory, tức dịch điểm của attention sang phải trên roofline.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "Bộ nhớ GPU nhanh hơn CPU nên mỗi lần đọc nhanh hơn." | L1 của GPU khoảng 14 ns (ước lượng) so với khoảng 1,5 ns của CPU; DRAM hai bên cùng cỡ vài trăm ns. GPU thắng nhờ băng thông và nhiều warp, không nhờ độ trễ. | 1 |
| "Coalescing là mỗi luồng đọc liên tiếp qua mảng của nó." | Coalescing là 32 luồng **cạnh nhau** trong cùng một lệnh đọc 32 ô cạnh nhau. Chia mảng thành đoạn liền cho mỗi luồng (kiểu OpenMP) lại là stride lớn. | 2 |
| "Stride càng lớn càng chậm, mãi mãi." | Với float, từ stride 8 mỗi luồng đã chiếm một sector riêng; chạm đáy 12,5% hiệu suất, ngang truy cập ngẫu nhiên. | 2 |
| "Shared memory luôn nhanh." | 32 luồng cùng bank khác địa chỉ thì phải xếp hàng 32 lượt. Đọc cột của `tile[32][32]` là ví dụ điển hình; thêm một cột đệm là hết. | 3 |
| "Cả warp đọc cùng một ô shared là bank conflict 32 lượt." | Cùng một địa chỉ thì được phát chung (broadcast), một lượt. Xung đột chỉ khi cùng bank **khác** địa chỉ. | 3 |
| "`__syncthreads()` đồng bộ cả GPU." | Chỉ các luồng trong một block. Muốn mọi block chờ nhau thì tách thành hai kernel. Gọi nó trong nhánh `if` mà chỉ một số luồng đi vào là lỗi. | 3 |
| "Benchmark ra hơn 448 GB/s, GPU của tôi đặc biệt." | Dữ liệu nhỏ hơn L2 32 MB thì bạn đang đo L2. Đo DRAM cần vùng dữ liệu lớn hơn L2 nhiều lần. | 4 |
| "Giảm thanh ghi là cách duy nhất tăng occupancy." | Giới hạn có thể là shared (24 KB/block → 4 block) hoặc số block (block 32 luồng → tối đa 32 block = 67%). Tính cả bốn giới hạn rồi mới sửa. | 5 |
| "Thêm 2 thanh ghi không đáng kể." | 42 thay vì 40 thanh ghi (block 256) làm mất một block: 100% xuống 83%. | 5 |
| "`__launch_bounds__` làm kernel nhanh hơn." | Nó ép compiler giới hạn thanh ghi; có thể gây tràn ra local memory và chậm hơn. Phải đo trước và sau. | 5 |
| "Tensor Core làm mọi kernel nhanh gấp đôi." | Nó chỉ nâng mái ngang của roofline. vadd, saxpy, reduction, decode batch 1 nằm trên đoạn xiên, không nhanh thêm chút nào. | 6 |
| "Matmul dùng shared memory là đã giới hạn tính toán." | Tiling T = 32 chỉ đưa I lên 8 FLOP/byte, vẫn dưới điểm gãy 43; cần thêm tiling trong thanh ghi (tuần 13). | 6 |
| "Thời gian chạy dưới `ncu` là thời gian thật." | `ncu` chạy lại kernel nhiều lần và xoá cache để đọc bộ đếm. Dùng `cudaEvent` để đo thời gian, `ncu` để hỏi vì sao. | 7 |
| "Occupancy theoretical 100% là đủ." | Phải xem achieved (`sm__warps_active.avg.pct_of_peak_sustained_active`); grid nhỏ hoặc block lệch tải làm nó thấp hơn nhiều. | 7 |
| "FlashAttention nhanh vì tính ít hơn." | Số phép tính gần như như cũ; nó nhanh vì không ghi ma trận T × T ra DRAM (khoảng 3 GiB mỗi lớp với T = 4096 ở ví dụ). | 8 |
| "Ngữ cảnh dài chỉ tốn thêm VRAM, không ảnh hưởng tốc độ." | KV cache cũng phải đọc mỗi token: T = 4096 hạ trần từ 128 xuống khoảng 79 token/s trong ví dụ (không GQA). | 8 |

## Bài giảng 2 — Reduction trên GPU

Mục tiêu: Bài giảng 1 cho bạn công cụ (coalescing, shared memory, bank, occupancy, roofline). Bài này dùng tất cả cho một bài toán: cộng N số thành một. Bạn sẽ viết năm phiên bản, từ `atomicAdd` đơn giản nhất đến warp shuffle, và với mỗi bản biết trước nó chậm ở đâu: tranh chấp, warp divergence, bank conflict, quá nhiều `__syncthreads()`. Cuối bài là chuyện sai số float khi đổi thứ tự cộng, thứ mà softmax và LayerNorm trong AI gặp hằng ngày. Mỗi mục có đoạn **Khác CPU ở đâu**.

Ghi chú về code: như Bài giảng 1, mọi file `.cu` **chưa biên dịch bằng nvcc** (sandbox không có GPU). File `reduce_demo.cu` đã kiểm cú pháp bằng `clang++ -x cuda --cuda-host-only -fsyntax-only` (và cả `--cuda-device-only`) với header giả khai báo thêm `atomicAdd`, `__shfl_down_sync`, `__syncwarp`. Mọi file dùng `cuda_check.h` của tuần 11. Logic chỉ số, số warp chạy và bank conflict được mô phỏng bằng python; code C và python đã chạy thật trên sandbox (Intel Xeon 2,80 GHz, 2 lõi ảo).

### 1. Bài toán tổng một mảng: việc ít, phụ thuộc nhiều

**Vì sao cần:** softmax cần max và tổng của một hàng; LayerNorm cần trung bình và phương sai; loss cần tổng trên cả batch; gradient clipping cần chuẩn của cả vector. Tất cả là reduction: gộp N số thành một bằng một phép kết hợp (cộng, max). Đây là kernel đầu tiên mà kiểu "mỗi luồng một phần tử" của tuần 11 không đủ: các luồng phải góp kết quả cho nhau.

**Trực giác:** cộng tuần tự giống một hàng người chuyền xô: người sau phải chờ người trước. Cộng theo cây giống giải đấu loại trực tiếp: 16 đội đá 8 trận cùng lúc, rồi 4, 2, 1. Số trận vẫn là 15 (N − 1), nhưng chỉ cần 4 vòng (log₂ N). Muốn song song thì phải đổi thứ tự cộng, và các vòng phải chờ nhau (đồng bộ).

**Ví dụ tính tay** (N = 2²⁴ float = 64 MiB):

1. Trần thời gian (đã tính ở mục 6 Bài giảng 1): 67.108.864 B / 448 GB/s ≈ 0,150 ms. Từ đây mọi phiên bản được chấm bằng một con số: băng thông hiệu dụng 4N / t, so với 448 GB/s.
2. Cộng tuần tự là một chuỗi 16.777.215 phép cộng, phép sau chờ phép trước. Sandbox đo 21,5 ms (Code dưới), tức 1,28 ns mỗi phép ≈ 3,6 chu kỳ ở 2,8 GHz. Chỉ đạt 3,1 GB/s, trong khi memcpy trên cùng máy đạt 35 GB/s (tuần 11, mục 7): vòng lặp bị chặn bởi độ trễ phép cộng, không phải bởi RAM.
3. Cộng theo cây: 24 vòng. Vòng đầu có 2²³ phép cộng độc lập, đủ việc cho 46.080 luồng sống của RTX 5060 (30 SM × 1.536) gấp 182 lần.
4. So với CPU: Ryzen 5 4600G có trần 51,2 GB/s, tức ≥ 1,31 ms cho cùng 64 MiB; GPU ≥ 0,15 ms, nhanh hơn khoảng 8,7 lần, nhưng chỉ khi dữ liệu đã nằm sẵn trên GPU. Chép 64 MiB qua PCIe khoảng 8 GB/s (tuần 11) mất ≈ 8,4 ms, gấp 56 lần thời gian cộng.

**Công thức** (W = tổng số phép cộng, D = số vòng phải chờ nhau, BW = băng thông DRAM):

```latex
W = N - 1, \qquad D_{\text{tuần tự}} = N - 1, \qquad D_{\text{cây}} = \lceil \log_2 N \rceil, \qquad t \ge \frac{4N}{BW}
```

**Code** (C, `sum_cpu.c`: cùng một tổng, ba cách trên CPU):

```c
// sum_cpu.c — tong 2^24 float tren CPU: 1 luong va OpenMP reduction
// gcc -O3 -march=native -fopenmp sum_cpu.c -o sum_cpu
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>

static double now(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

static float sum_seq(const float* x, int n) {       // dung thu tu: ((x0 + x1) + x2) + ...
    float s = 0.0f;
    for (int i = 0; i < n; i++) s += x[i];
    return s;
}

static float sum_simd(const float* x, int n) {      // 1 luong, nhung cho phep chia 8 tong con (AVX2)
    float s = 0.0f;
    #pragma omp simd reduction(+:s)
    for (int i = 0; i < n; i++) s += x[i];
    return s;
}

static float sum_omp(const float* x, int n) {       // nhieu luong + SIMD, doi thu tu cong
    float s = 0.0f;
    #pragma omp parallel for simd reduction(+:s)
    for (int i = 0; i < n; i++) s += x[i];
    return s;
}

int main(void) {
    const int n = 1 << 24;                            // 16.777.216 float = 64 MiB
    float* x = malloc((size_t)n * sizeof(float));
    for (int i = 0; i < n; i++) x[i] = (float)(i % 1000) * 0.001f;   // 0,000 .. 0,999
    double ref = 0.0;
    for (int i = 0; i < n; i++) ref += x[i];          // tham chieu bang double

    const char* ten[3] = {"1 luong, dung thu tu  ", "1 luong, omp simd     ", "OpenMP parallel + simd"};
    for (int k = 0; k < 3; k++) {
        float s = 0.0f; double best = 1e9;
        for (int r = 0; r < 5; r++) {
            double t0 = now();
            s = (k == 0) ? sum_seq(x, n) : (k == 1) ? sum_simd(x, n) : sum_omp(x, n);
            double t = now() - t0;
            if (t < best) best = t;
        }
        printf("%s: %6.2f ms, %5.1f GB/s, tong = %.1f (sai so tuong doi %.1e)\n",
               ten[k], best * 1e3, n * 4.0 / best / 1e9, s, (s - ref) / ref);
    }
    printf("so luong OpenMP: %d, tham chieu double = %.1f\n", omp_get_max_threads(), ref);
    free(x);
    return 0;
}
```

Kết quả thật (sandbox, 2 lõi ảo; dòng OpenMP dao động 3,9–7,9 ms giữa các lần chạy):

```bash
1 luong, dung thu tu  :  21.49 ms,   3.1 GB/s, tong = 8386400.5 (sai so tuong doi 7.5e-04)
1 luong, omp simd     :   5.65 ms,  11.9 GB/s, tong = 8380134.5 (sai so tuong doi -7.4e-08)
OpenMP parallel + simd:   3.81 ms,  17.6 GB/s, tong = 8380134.5 (sai so tuong doi -7.4e-08)
so luong OpenMP: 2, tham chieu double = 8380135.1
```

Đọc kết quả: chỉ một dòng `#pragma omp simd` (vẫn một luồng) đã nhanh hơn 3,8 lần và sai số nhỏ hơn khoảng 10.000 lần. Lý do: nó cho phép compiler giữ 8 tổng con trong một thanh ghi AVX2 rồi gộp lại cuối cùng, tức là một cây nhỏ. Không có pragma, `-O3` không được làm việc đó, vì cộng float không có tính kết hợp: đổi thứ tự là đổi kết quả. Biên dịch thêm `-ffast-math` thì gcc tự làm, và dòng đầu xuống 5,73 ms (đo trên cùng máy). Mục 8 quay lại chuyện sai số.

**Khác CPU ở đâu:** trên CPU, tổng là một vòng lặp; muốn song song bạn viết `reduction(+:s)` và OpenMP lo hết: mỗi luồng một tổng riêng, cuối cùng gộp 12 tổng (trên 4600G). Gộp 12 số thì làm cách nào cũng nhanh. Trên GPU có hàng chục nghìn luồng; gộp chúng là một bài toán thật, phải tổ chức thành cây và đồng bộ giữa các vòng. CUDA không có pragma `reduction`; mục 2–6 là cách bạn tự làm việc mà OpenMP làm hộ.

**Liên hệ AI:** softmax trên một hàng 4096 số cần hai reduction (max, rồi tổng các exp); LayerNorm cần hai (trung bình, phương sai). Một hàng 4096 float chỉ 16 KB, nhỏ hơn nhiều so với 64 MiB ở đây, nên trong các kernel đó mỗi hàng giao cho một block hoặc một warp. Kỹ thuật của mục 4–6 (cây trong shared, warp shuffle) là nhân của chúng.

### 2. Bản 0: atomicAdd vào một ô toàn cục

**Vì sao cần:** đây là cách đầu tiên ai cũng nghĩ ra: mỗi luồng cộng phần tử của mình vào một biến tổng. Viết `*out += in[i]` thì sai (hai luồng cùng đọc giá trị cũ, cùng ghi, mất một phép cộng). `atomicAdd` sửa được lỗi đúng, nhưng rất chậm. Hiểu vì sao nó chậm là hiểu vì sao cần cây.

**Trực giác:** một cuốn sổ quỹ duy nhất và 46.080 người cầm tiền muốn ghi vào. Mỗi lần chỉ một người được cầm bút: đọc số cũ, cộng, ghi số mới. Nhiều luồng không giúp gì, vì mọi phép cộng vẫn xếp một hàng trước một ô nhớ. Đó là tranh chấp (contention). Thứ tự ai được ghi trước do phần cứng quyết định và đổi giữa các lần chạy.

Định nghĩa trong [Programming Guide, mục atomicAdd](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/cpp-language-extensions.html#atomicadd): `T atomicAdd(T* address, T val);` (T gồm `int`, `unsigned`, `unsigned long long`, `float`, `double`, `__half`, `__half2`; thêm \_\_nv\_bfloat16, \_\_nv\_bfloat162 từ compute capability 8.x). Hàm trả về giá trị cũ; các hàm atomic này có thứ tự bộ nhớ `memory_order_relaxed` và nguyên tử ở phạm vi cả device. Tài liệu không hứa gì về thứ tự các phép cộng.

**Ví dụ tính tay** (N = 2²⁴):

1. Bản 0 có 16.777.216 lần `atomicAdd` vào cùng một địa chỉ. Các phép trên cùng một ô phải lần lượt, nên thời gian tỉ lệ với N bất kể GPU có bao nhiêu luồng.
2. NVIDIA không công bố tốc độ atomic trên cùng một ô cho RTX 5060. Giả sử lạc quan (giả định, không phải số đo) L2 xử lý được một phép mỗi chu kỳ ở 2,5 GHz: 2²⁴ / 2,5 × 10⁹ ≈ 6,7 ms, chậm hơn trần 0,15 ms khoảng 45 lần. Bạn sẽ đo số thật ở mục 6.
3. Giảm tranh chấp bằng cách gộp trước rồi mới atomic: mỗi warp một lần thì còn 2²⁴ / 32 = 524.288 lần; mỗi block 256 luồng một lần thì 65.536 lần; grid-stride 180 block (mục 5) thì chỉ 180 lần. Atomic không xấu; atomic trên mỗi phần tử mới xấu.
4. Thứ tự đổi thì tổng float đổi. Code dưới cộng cùng 1.048.576 số theo bốn thứ tự ngẫu nhiên (giống bốn lần chạy bản 0): bốn kết quả khác nhau, lệch tới ±3,8 so với tổng đúng ≈ 524.643.

**Công thức** (k = số lần atomic vào cùng một ô, t\_a = thời gian mỗi lần khi bị xếp hàng):

```latex
t_{\text{atomic}} \gtrsim k \cdot t_a, \qquad k_{\text{bản 0}} = N, \quad k_{\text{mỗi warp}} = \frac{N}{32}, \quad k_{\text{mỗi block}} = \text{số block}
```

**Code 1** (CUDA, kernel bản 0 trong `reduce_demo.cu`; file đầy đủ có hàm `main` đo mọi phiên bản nằm ở cuối mục 6):

```cpp
// Ban 0: moi luong mot atomicAdd vao cung mot o
__global__ void reduce0_atomic(const float* in, float* out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) atomicAdd(out, in[i]);
}
// Host: phai xoa o tong ve 0 truoc MOI lan chay
//   CUDA_CHECK(cudaMemset(d_out, 0, sizeof(float)));
//   reduce0_atomic<<<n / 256, 256>>>(d_in, d_out, n);
//   CUDA_CHECK_LAUNCH();
```

**Code 2** (python + numpy, `order.py`: mô phỏng "ai đến trước cộng trước"):

```python
# order.py — atomicAdd cong theo thu tu ai den truoc: doi thu tu la doi ket qua
import math
import numpy as np

rng = np.random.default_rng(0)
x = rng.random(1 << 20, dtype=np.float32)          # 1.048.576 so trong [0, 1)
dung = math.fsum(x.astype(np.float64))             # tong chinh xac (lam tron 1 lan)

print(f"tong chinh xac (math.fsum)   : {dung:.4f}")
print(f"numpy np.sum float32 (cay)   : {float(np.sum(x)):.4f}")
for lan in range(4):                                # 4 "lan chay" atomicAdd, moi lan mot thu tu
    p = rng.permutation(x.size)
    s = np.cumsum(x[p], dtype=np.float32)[-1]      # cumsum = cong tuan tu, dung thu tu cho truoc
    print(f"thu tu ngau nhien {lan + 1} (tuan tu): {float(s):.4f}  lech {float(s) - dung:+.4f}")
```

Kết quả thật (numpy 2.5.3):

```bash
tong chinh xac (math.fsum)   : 524643.2017
numpy np.sum float32 (cay)   : 524643.1875
thu tu ngau nhien 1 (tuan tu): 524641.5625  lech -1.6392
thu tu ngau nhien 2 (tuan tu): 524647.0000  lech +3.7983
thu tu ngau nhien 3 (tuan tu): 524645.7500  lech +2.5483
thu tu ngau nhien 4 (tuan tu): 524643.8125  lech +0.6108
```

Trên GPU thật, thứ tự atomic không ngẫu nhiên hoàn toàn như mô phỏng, nhưng cũng không cố định. Justin Luitjens viết trong [bài blog NVIDIA về reduction trên Kepler](https://developer.nvidia.com/blog/parallelforall/faster-parallel-reductions-kepler): dùng atomic thì "floating point reductions will not be bit-wise exact from run to run". Dòng `np.sum` cũng cho thấy trước ý của mục 8: cộng theo cây gần tổng đúng hơn cộng tuần tự.

**Khác CPU ở đâu:** trên CPU, kiểu này tương đương `#pragma omp atomic` bên trong vòng lặp, và ai học OpenMP cũng được dặn đừng làm thế: 12 luồng giành nhau một cache line, chậm hơn cả một luồng. Khác biệt là quy mô: trên GPU có hàng chục nghìn luồng giành một ô, và atomic được xử lý ở L2 (ngoài SM) chứ không phải trong cache riêng của lõi. Mặt khác, trên GPU atomic đủ rẻ để dùng cho bước cuối (vài trăm lần, mỗi block một lần), thay cho việc phóng thêm một kernel.

**Liên hệ AI:** vì atomic float không xác định, hai lần huấn luyện cùng seed có thể ra loss khác nhau ở chữ số thứ 7, rồi lệch dần. PyTorch có `torch.use_deterministic_algorithms(True)` để báo lỗi hoặc chọn kernel khác khi một phép (thường là backward của `index_add`, `scatter_add`, embedding) dùng atomic. Khi so kết quả GPU với CPU, so bằng sai số tương đối cỡ 1e-6 cho float32, không so bằng `==`.

### 3. Bản 1: cây trong shared memory, interleaved addressing

**Vì sao cần:** để hết tranh chấp, mỗi block tự cộng 256 phần tử của nó thành một số, trên cái bàn chung là shared memory (Bài giảng 1, mục 3). Cả grid ra 65.536 tổng riêng; một lượt kernel thứ hai cộng chúng. Bản 1 là cách viết cây tự nhiên nhất, và là kernel 1 trong slide "Optimizing Parallel Reduction in CUDA" (mục 7). Nó đúng nhưng lãng phí, và cách nó lãng phí chính là warp divergence của tuần 11 ở dạng thật.

**Trực giác:** ở bước s, luồng t cộng ô t + s vào ô t, nhưng chỉ nếu t chia hết cho 2s. Bước 1: luồng 0, 2, 4, ... làm. Bước 2: luồng 0, 4, 8, ... Bước 4: luồng 0, 8, 16, ... Người làm việc thưa dần nhưng rải đều khắp 8 warp. Giống đội 32 người của tuần 11: chỉ cần một người trong đội phải chạy là cả đội phải đi theo nhịp, 31 người còn lại đứng chờ.

Giữa hai bước là `__syncthreads()`: bước sau đọc ô mà bước trước vừa ghi, có khi của warp khác. Lệnh này nằm ngoài `if`, đúng quy tắc của Bài giảng 1: mọi luồng trong block phải gọi nó tại cùng một chỗ.

**Ví dụ tính tay** (block 8 luồng, s\[\] = 3, 1, 4, 1, 5, 9, 2, 6; tổng 31):

1. s = 1, luồng 0, 2, 4, 6 làm: s\[0\] = 3 + 1 = 4, s\[2\] = 4 + 1 = 5, s\[4\] = 5 + 9 = 14, s\[6\] = 2 + 6 = 8.
2. s = 2, luồng 0, 4 làm: s\[0\] = 4 + 5 = 9, s\[4\] = 14 + 8 = 22.
3. s = 4, luồng 0 làm: s\[0\] = 9 + 22 = 31. Ba bước = log₂ 8, bảy phép cộng = 8 − 1.
4. Với block 256 luồng = 8 warp (Code 2 đếm): bước s = 1 có 128 luồng cộng, rải trong cả 8 warp, mỗi warp 16/32 luồng = hiệu suất 50%. s = 2: vẫn 8 warp, 25%. s = 4: 12,5%; s = 8: 6,25%; s = 16: mỗi warp chỉ còn 1 luồng, vẫn 8 warp chạy. Tổng 8 bước là 47 lượt warp để làm 255 phép cộng, trong khi 255 / 32 ≈ 8 lượt là đủ nếu warp nào cũng đầy.
5. Thêm: phép `%` trên số nguyên khá đắt trên GPU, và bản này làm nó ở mọi luồng mỗi bước (slide của Harris ghi "% operator is very slow").

Sửa nửa vời (bản 1b, kernel 2 của slide): cho luồng liền nhau làm việc, `idx = 2 * s * tid`, `if (idx < blockDim.x) s[idx] += s[idx + s]`. Bước s = 1, luồng 0–127 làm, đúng 4 warp đầy: hết divergence, tổng còn 12 lượt warp. Nhưng luồng t ghi ô 2t: stride 2 float, theo quy tắc ước chung lớn nhất của Bài giảng 1 là bank conflict 2-way; s = 2 → stride 4 → 4-way; s = 4 → 8-way. Chữa một bệnh, sinh bệnh khác. Mục 4 chữa cả hai.

**Công thức** (bản 1, block B luồng, warp 32; số warp phải chạy ở bước s):

```latex
\text{warp chạy}(s) = \min\!\left(\frac{B}{32},\; \frac{B}{2s}\right), \qquad \text{hiệu suất}(s) = \frac{B / (2s)}{32 \cdot \text{warp chạy}(s)}
```

**Code 1** (CUDA, hai kernel trong `reduce_demo.cu`):

```cpp
constexpr int BLOCK = 256;                     // luy thua cua 2

// Ban 1: interleaved addressing
__global__ void reduce1_interleaved(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    unsigned i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? in[i] : 0.0f;           // luong thua nap 0, khong lam sai tong
    __syncthreads();
    for (unsigned st = 1; st < blockDim.x; st *= 2) {
        if (tid % (2 * st) == 0) s[tid] += s[tid + st];   // luong chan/le xen ke -> divergence
        __syncthreads();                       // NGOAI if: moi luong deu toi day
    }
    if (tid == 0) out[blockIdx.x] = s[0];      // moi block 1 tong rieng
}

// Ban 1b: het divergence nhung sinh bank conflict
__global__ void reduce1b_strided(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    unsigned i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned st = 1; st < blockDim.x; st *= 2) {
        unsigned idx = 2 * st * tid;           // luong 0..k lien nhau lam viec -> ca warp chung nhanh
        if (idx < blockDim.x) s[idx] += s[idx + st];      // nhung dia chi cach nhau 2*st float
        __syncthreads();
    }
    if (tid == 0) out[blockIdx.x] = s[0];
}
```

**Code 2** (python thuần, `tree_sim.py`: chạy từng bước trên 256 ô, đếm số luồng cộng, số warp chạy, số lượt bank, và kiểm s\[0\] có bằng tổng không; dùng lại cho mục 4):

```python
# tree_sim.py — mo phong vong lap reduction trong mot block 256 luong:
# moi buoc: bao nhieu luong cong, bao nhieu warp phai chay, bank conflict bao nhieu luot
import random
from collections import defaultdict

B, WARP, BANKS = 256, 32, 32

def luot_bank(dia_chi):                        # dia chi (chi so float) cua cac luong trong 1 warp
    theo_bank = defaultdict(set)
    for a in dia_chi:
        theo_bank[a % BANKS].add(a)
    return max((len(v) for v in theo_bank.values()), default=0)

def chay(ten, cac_buoc, ai_cong):
    """cac_buoc: danh sach stride; ai_cong(tid, s) -> (dich, nguon) hoac None"""
    s_mem = [random.random() for _ in range(B)]
    dung = sum(s_mem)
    tong_warp = 0
    print(ten)
    for s in cac_buoc:
        viec = {t: ai_cong(t, s) for t in range(B)}
        viec = {t: v for t, v in viec.items() if v is not None}
        warp_chay = sorted({t // WARP for t in viec})
        conflict = max(luot_bank([viec[t][0] for t in viec if t // WARP == w]) for w in warp_chay)
        hieu_suat = len(viec) / (len(warp_chay) * WARP)
        tong_warp += len(warp_chay)
        print(f"  s={s:3d}: {len(viec):3d} luong cong, {len(warp_chay)} warp chay,"
              f" hieu suat warp {hieu_suat:6.1%}, bank {conflict}-way")
        moi = s_mem[:]                         # moi buoc doc truoc, ghi sau (__syncthreads)
        for t, (d, n) in viec.items():
            moi[d] = s_mem[d] + s_mem[n]
        s_mem = moi
    print(f"  tong so luot warp: {tong_warp}, s[0] dung? {abs(s_mem[0] - dung) < 1e-9}")

buoc_tang = [1 << k for k in range(8)]            # 1, 2, 4, ..., 128
buoc_giam = [B >> k for k in range(1, 9)]         # 128, 64, ..., 1

chay("Ban 1 (interleaved, tid % (2s) == 0):", buoc_tang,
     lambda t, s: (t, t + s) if t % (2 * s) == 0 else None)
chay("Ban 1b (interleaved, idx = 2*s*tid):", buoc_tang,
     lambda t, s: (2 * s * t, 2 * s * t + s) if 2 * s * t < B else None)
chay("Ban 2 (sequential, tid < s):", buoc_giam,
     lambda t, s: (t, t + s) if t < s else None)
```

Kết quả thật (phần bản 1 và 1b; phần bản 2 ở mục 4):

```bash
Ban 1 (interleaved, tid % (2s) == 0):
  s=  1: 128 luong cong, 8 warp chay, hieu suat warp  50.0%, bank 1-way
  s=  2:  64 luong cong, 8 warp chay, hieu suat warp  25.0%, bank 1-way
  s=  4:  32 luong cong, 8 warp chay, hieu suat warp  12.5%, bank 1-way
  s=  8:  16 luong cong, 8 warp chay, hieu suat warp   6.2%, bank 1-way
  s= 16:   8 luong cong, 8 warp chay, hieu suat warp   3.1%, bank 1-way
  s= 32:   4 luong cong, 4 warp chay, hieu suat warp   3.1%, bank 1-way
  s= 64:   2 luong cong, 2 warp chay, hieu suat warp   3.1%, bank 1-way
  s=128:   1 luong cong, 1 warp chay, hieu suat warp   3.1%, bank 1-way
  tong so luot warp: 47, s[0] dung? True
Ban 1b (interleaved, idx = 2*s*tid):
  s=  1: 128 luong cong, 4 warp chay, hieu suat warp 100.0%, bank 2-way
  s=  2:  64 luong cong, 2 warp chay, hieu suat warp 100.0%, bank 4-way
  s=  4:  32 luong cong, 1 warp chay, hieu suat warp 100.0%, bank 8-way
  s=  8:  16 luong cong, 1 warp chay, hieu suat warp  50.0%, bank 8-way
  s= 16:   8 luong cong, 1 warp chay, hieu suat warp  25.0%, bank 8-way
  s= 32:   4 luong cong, 1 warp chay, hieu suat warp  12.5%, bank 4-way
  s= 64:   2 luong cong, 1 warp chay, hieu suat warp   6.2%, bank 2-way
  s=128:   1 luong cong, 1 warp chay, hieu suat warp   3.1%, bank 1-way
  tong so luot warp: 12, s[0] dung? True
```

Cột bank đếm địa chỉ ô đích của các luồng đang cộng. Bản 1 không conflict vì trong mỗi warp chỉ vài luồng làm, cách nhau 2s ô và rơi vào các bank khác nhau; cái giá của nó nằm ở cột "warp chạy". Trên G80, slide của Harris đo 4M phần tử: kernel 1 mất 8,054 ms (2,083 GB/s), kernel 2 (= bản 1b) 3,456 ms (4,854 GB/s), nhanh hơn 2,33 lần. GPU đó cách RTX 5060 gần 20 năm, nên chỉ lấy tỉ lệ làm hướng, không lấy con số.

**Khác CPU ở đâu:** trên CPU cũng có thể viết cây y hệt (12 luồng OpenMP, mỗi vòng một barrier), nhưng không ai làm: gộp 12 tổng riêng thì một luồng cộng tuần tự là xong. Trên CPU, "luồng 0, 2, 4 làm việc, luồng 1, 3, 5 nghỉ" không tốn gì cho luồng đang làm, vì mỗi luồng có dòng lệnh riêng. Trên GPU, cách bạn chọn **luồng nào** nghỉ quyết định tốc độ: luồng nghỉ rải trong mọi warp thì warp vẫn phải chạy; luồng nghỉ dồn thành cả warp thì warp đó được bỏ qua.

**Liên hệ AI:** kiểu lỗi này gặp lại ở mask attention: nếu ô bị che (causal mask) rải lốm đốm trong mỗi warp, warp vẫn phải chạy đủ lệnh. Các kernel attention tốt chọn cách chia ô sao cho cả một ô hoặc bị che hết (bỏ qua luôn), hoặc không bị che gì, đúng ý "dồn luồng nghỉ thành cả warp" của mục này.

### 4. Bản 2: sequential addressing, hết divergence và hết bank conflict

**Vì sao cần:** bản 1 phí warp, bản 1b phí bank. Cần một cách đánh chỉ số mà các luồng đang làm luôn liền nhau (để warp đầy) và đọc các ô liền nhau (để mỗi luồng một bank). Chỉ cần đảo chiều vòng lặp: bắt đầu từ bước lớn nhất.

**Trực giác:** gập đôi một tờ giấy. Nửa sau chồng lên nửa trước: ô t cộng ô t + 128, với t = 0..127. Gập tiếp: t cộng t + 64, t = 0..63. Mỗi lần gập, người làm việc là một đoạn liền từ luồng 0, nên warp hoặc đầy việc, hoặc nghỉ hẳn. Ô được đọc cũng liền nhau, giống đọc theo hàng ở ví dụ `tile[32][32]` của Bài giảng 1: luồng t chạm bank t mod 32.

**Ví dụ tính tay** (cùng 8 số 3, 1, 4, 1, 5, 9, 2, 6 của mục 3):

1. s = 4, luồng 0–3: s\[0\] = 3 + 5 = 8, s\[1\] = 1 + 9 = 10, s\[2\] = 4 + 2 = 6, s\[3\] = 1 + 6 = 7.
2. s = 2, luồng 0–1: s\[0\] = 8 + 6 = 14, s\[1\] = 10 + 7 = 17.
3. s = 1, luồng 0: s\[0\] = 14 + 17 = 31. Cùng kết quả, cùng 7 phép cộng, nhưng cộng theo cặp khác (mục 8 cần điểm này).
4. Block 256 luồng, số warp chạy mỗi bước: s = 128 → 128 luồng = 4 warp đầy; s = 64 → 2 warp; s = 32 → 1 warp; s = 16, 8, 4, 2, 1 → vẫn 1 warp (warp 0, chỉ 16, 8, 4, 2, 1 luồng làm). Tổng 4 + 2 + 1 + 5 × 1 = 12 lượt warp, so với 47 của bản 1.
5. Bank: ở bước s, luồng t của một warp đọc s\[t\] và s\[t + s\]. Cả hai dãy đều là 32 ô liền nhau → 32 bank khác nhau, 1 lượt. Hết cả conflict 8-way của bản 1b.
6. Chỗ còn phí: ở bước đầu tiên chỉ 128/256 luồng làm, và 128 luồng kia chỉ để nạp một số vào shared rồi ngồi chơi. Slide của Harris ghi đúng câu đó: "Half of the threads are idle on first loop iteration!". 5 bước cuối (s ≤ 16) cũng chỉ có một warp thiếu người, nhưng vẫn trả mỗi bước một `__syncthreads()` cho cả block. Mục 5 xử lý cả hai.

**Công thức** (bản 2, block B, bước s = B/2, B/4, ..., 1):

```latex
\text{warp chạy}(s) = \left\lceil \frac{s}{32} \right\rceil, \qquad \sum_{s} \left\lceil \frac{s}{32} \right\rceil = \frac{B}{32} - 1 + \log_2 32 = 7 + 5 = 12 \;\;(B = 256)
```

**Code 1** (CUDA, kernel trong `reduce_demo.cu`; chỉ khác bản 1 ở hai dòng vòng lặp):

```cpp
// Ban 2: sequential addressing
__global__ void reduce2_sequential(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    unsigned i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned st = blockDim.x / 2; st > 0; st >>= 1) {
        if (tid < st) s[tid] += s[tid + st];   // nua dau cong nua sau: lien nhau, khong conflict
        __syncthreads();
    }
    if (tid == 0) out[blockIdx.x] = s[0];
}
```

**Code 2:** phần thứ ba của `tree_sim.py` ở mục 3. Kết quả thật:

```bash
Ban 2 (sequential, tid < s):
  s=128: 128 luong cong, 4 warp chay, hieu suat warp 100.0%, bank 1-way
  s= 64:  64 luong cong, 2 warp chay, hieu suat warp 100.0%, bank 1-way
  s= 32:  32 luong cong, 1 warp chay, hieu suat warp 100.0%, bank 1-way
  s= 16:  16 luong cong, 1 warp chay, hieu suat warp  50.0%, bank 1-way
  s=  8:   8 luong cong, 1 warp chay, hieu suat warp  25.0%, bank 1-way
  s=  4:   4 luong cong, 1 warp chay, hieu suat warp  12.5%, bank 1-way
  s=  2:   2 luong cong, 1 warp chay, hieu suat warp   6.2%, bank 1-way
  s=  1:   1 luong cong, 1 warp chay, hieu suat warp   3.1%, bank 1-way
  tong so luot warp: 12, s[0] dung? True
```

Trên G80 (slide của Harris, 4M phần tử), bước này đưa thời gian từ 3,456 ms xuống 1,722 ms (9,741 GB/s), nhanh hơn kernel 1 tổng cộng 4,68 lần. Nhưng 9,7 GB/s vẫn chỉ khoảng 11% băng thông 86,4 GB/s của G80 mà slide lấy làm mốc: cây đã đúng cách, cái chậm còn lại là quá nhiều luồng, quá nhiều block và quá nhiều lần đồng bộ cho mỗi byte đọc vào.

**Khác CPU ở đâu:** trên CPU, hai cách đánh chỉ số (cặp kề nhau hay cặp cách nửa mảng) gần như như nhau: cache tự lo, không có bank, không có warp. Chỉ đổi thứ tự hai vòng lặp mà nhanh hơn 2 lần là chuyện hiếm trên CPU và bình thường trên GPU. Cái gập đôi này thật ra chính là điều `#pragma omp simd` làm trong một thanh ghi AVX2 ở mục 1: 8 tổng con, rồi gộp 8 → 4 → 2 → 1 khi kết thúc; trên CPU compiler viết hộ, trên GPU bạn viết.

**Liên hệ AI:** khi LayerNorm hay RMSNorm giao mỗi hàng cho một block, phần cây trong shared của chúng có đúng dạng `for (s = blockDim.x / 2; s > 0; s >>= 1)` này (hoặc bản warp shuffle của mục 6). Đọc mã nguồn một kernel norm, hãy tìm vòng lặp đó trước tiên: nó cho biết tác giả đã tránh divergence và bank conflict hay chưa.

### 5. Bản 3: mỗi luồng cộng nhiều phần tử trước, bỏ \_\_syncthreads ở 32 luồng cuối

**Vì sao cần:** bản 2 có cây đúng cách nhưng làm quá nhiều việc phụ cho mỗi byte: 65.536 block, mỗi block 9 lần `__syncthreads()` để ra một số, và trung bình mỗi luồng chỉ cộng một phép. Reduction bị chặn bởi bộ nhớ (mục 1), nên việc của kernel là giữ cho DRAM luôn bận; mọi lệnh không phải "đọc và cộng" là lệnh thừa.

**Trực giác:** thay vì 16 triệu người mỗi người cầm một tờ tiền rồi đấu loại, cho 46.080 người mỗi người tự đếm một xấp khoảng 364 tờ trước (trong thanh ghi, không cần ai chờ ai), rồi mới đấu loại. Đếm xấp bằng grid-stride loop của tuần 11 (mục 3 Bài giảng 2), nên mỗi lần đọc vẫn coalesced: luồng t và t + 1 đọc hai ô cạnh nhau. Đến cuối cây, khi chỉ còn ≤ 32 luồng làm, tất cả nằm trong warp 0; đồng bộ cả block lúc đó là thừa, chỉ cần đồng bộ trong warp.

**Ví dụ tính tay** (N = 2²⁴, block 256, RTX 5060 30 SM × 6 block 256 luồng = 48 warp, đầy occupancy theo mục 5 Bài giảng 1):

1. Grid = 30 × 6 = 180 block = 46.080 luồng, stride 46.080. 2²⁴ = 46.080 × 364 + 4.096, nên 4.096 luồng cộng 365 phần tử, 41.984 luồng cộng 364.
2. Phần việc nằm trong vòng grid-stride (thanh ghi): 2²⁴ − 46.080 = 16.731.136 trên 16.777.215 phép cộng = 99,73%. Cây trong shared chỉ còn là phần đuôi.
3. Đồng bộ: bản 2 có 65.536 × 9 = 589.824 lần `__syncthreads()` trên cả grid; bản 3 có 180 × 3 = 540 lần (một sau vòng grid-stride, hai ở bước s = 128 và 64). Bước s = 32, 16, 8, 4, 2, 1 do 32 luồng của warp 0 làm, chỉ cần `__syncwarp()`.
4. Lượt 2: bản 2 phải cộng 65.536 tổng riêng (256 KB); bản 3 chỉ 180 số (720 B), một block làm trong chớp mắt.
5. Tham khảo G80 (slide của Harris, 4M phần tử): "first add during global load" 0,965 ms; thêm "unroll last warp" 0,536 ms; mở hết vòng lặp bằng template 0,381 ms; nhiều phần tử mỗi luồng 0,268 ms (62,671 GB/s), nhanh hơn kernel 1 tổng cộng 30 lần. Với 32M phần tử bản cuối đạt 73 GB/s, khoảng 84% của 86,4 GB/s ("384 \* 1800 / 8 = 86.4 GB/s" trong slide).

**Chỗ phải cẩn thận.** Slide năm 2007 bỏ `__syncthreads()` ở warp cuối vì "Instructions are SIMD synchronous within a warp", chỉ cần thêm từ khóa `volatile`. Từ Volta (2017), các luồng trong warp có thể không còn chạy cùng nhịp. [Bài blog NVIDIA "Using CUDA Warp-Level Primitives"](https://developer.nvidia.com/blog/using-cuda-warp-level-primitives/) (Yuan Lin, Vinod Grover, 2018) nói rõ: "Such implicit warp-synchronous programming is unsafe and may not work correctly", và dặn "Use `__syncwarp()` to separate operations with intra-warp dependences". Bài đó còn chỉ ra rằng đặt một `__syncwarp()` sau mỗi dòng `s[tid] += s[tid + 16]` vẫn sai, vì "The CUDA programming model does not guarantee that all the reads will be performed before all the writes"; cách đúng là đọc vào biến tạm, `__syncwarp()`, ghi, `__syncwarp()`. Code dưới theo cách đó. RTX 5060 là Blackwell, nên bản `volatile` không `__syncwarp()` của slide và của nhiều bài hướng dẫn cũ là code có race.

**Công thức** (T = số luồng cả grid, B = số luồng mỗi block):

```latex
\text{phần tử mỗi luồng} \approx \frac{N}{T}, \qquad \#\,\texttt{\_\_syncthreads} = \frac{T}{B}\left(1 + \log_2 \frac{B}{64}\right), \qquad T = \text{số SM} \times \text{block/SM} \times B
```

**Code 1** (CUDA, kernel trong `reduce_demo.cu`; cần blockDim.x là lũy thừa của 2 và ≥ 64):

```cpp
// Tu Volta tro di, luong trong warp KHONG con chac chan chay cung nhip, nen
// moi lan doc va moi lan ghi shared phai cach nhau bang __syncwarp() (blog NVIDIA, Listing 8).
__device__ void warp_reduce_shared(float* s, unsigned tid) {
    float v = s[tid];
    for (unsigned off = 32; off > 0; off >>= 1) {
        v += s[tid + off]; __syncwarp();        // doc xong het roi moi ghi
        s[tid] = v;        __syncwarp();        // ghi xong het roi moi doc vong sau
    }
}

// Ban 3: grid-stride + 32 luong cuoi chi dong bo trong warp
__global__ void reduce3_gridstride(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    float sum = 0.0f;
    for (int i = blockIdx.x * blockDim.x + tid; i < n; i += gridDim.x * blockDim.x)
        sum += in[i];                           // phan lon phep cong nam o day, trong thanh ghi
    s[tid] = sum;
    __syncthreads();
    for (unsigned st = blockDim.x / 2; st > 32; st >>= 1) {
        if (tid < st) s[tid] += s[tid + st];
        __syncthreads();
    }
    if (tid < 32) warp_reduce_shared(s, tid);   // s = 32, 16, ..., 1: khong __syncthreads
    if (tid == 0) out[blockIdx.x] = s[0];
}
// Host: grid = so SM x (maxThreadsPerMultiProcessor / BLOCK) = 30 x 6 = 180 tren RTX 5060
```

**Code 2** (python thuần, `gridstride_sim.py`: đếm việc và kiểm logic warp cuối):

```python
# gridstride_sim.py — ban 2 (1 phan tu/luong) so voi ban 3 (grid-stride + bo __syncthreads o 32 luong cuoi)
import random
N, B, SM, BLK_PER_SM = 1 << 24, 256, 30, 6

# Ban 2: moi luong 1 phan tu
grid2 = N // B
print(f"ban 2: grid = {grid2} block, {grid2} tong rieng phai cong tiep o luot 2")
print(f"       moi block: 1 lan nap + 8 buoc cay = 9 lan __syncthreads; ca grid {9 * grid2:,} lan")
print(f"       moi block {B - 1} phep cong cho {B} luong: trung binh {(B - 1) / B:.2f} phep cong/luong,"
      f" {B // 2} luong khong cong lan nao")

# Ban 3: grid-stride
grid3 = SM * BLK_PER_SM
T = grid3 * B
q, r = divmod(N, T)
print(f"ban 3: grid = {SM} SM x {BLK_PER_SM} = {grid3} block, {T:,} luong, stride {T:,}")
print(f"       {r:,} luong cong {q + 1} phan tu, {T - r:,} luong cong {q} phan tu")
print(f"       moi block: 1 lan sau vong grid-stride + 2 buoc (s=128, 64) = 3 lan __syncthreads; ca grid {3 * grid3}")
print(f"       phan tu do vong grid-stride cong: {N - T:,} / {N - 1:,} = {(N - T) / (N - 1):.2%} tong so phep cong")

# Kiem logic: cay den s = 64, roi 32 luong cuoi cong s = 32, 16, ..., 1 (moi buoc doc het roi moi ghi)
s = [random.random() for _ in range(B)]
dung = sum(s)
st = B // 2
while st > 32:
    s = [s[t] + s[t + st] if t < st else s[t] for t in range(B)]
    st //= 2
for off in (32, 16, 8, 4, 2, 1):                   # tid < 32: v = s[tid] + s[tid+off]; __syncwarp; s[tid] = v
    v = [s[t] + s[t + off] for t in range(32)]
    s[:32] = v
print(f"kiem: s[0] = tong? {abs(s[0] - dung) < 1e-9}")
```

Kết quả thật:

```bash
ban 2: grid = 65536 block, 65536 tong rieng phai cong tiep o luot 2
       moi block: 1 lan nap + 8 buoc cay = 9 lan __syncthreads; ca grid 589,824 lan
       moi block 255 phep cong cho 256 luong: trung binh 1.00 phep cong/luong, 128 luong khong cong lan nao
ban 3: grid = 30 SM x 6 = 180 block, 46,080 luong, stride 46,080
       4,096 luong cong 365 phan tu, 41,984 luong cong 364 phan tu
       moi block: 1 lan sau vong grid-stride + 2 buoc (s=128, 64) = 3 lan __syncthreads; ca grid 540
       phan tu do vong grid-stride cong: 16,731,136 / 16,777,215 = 99.73% tong so phep cong
kiem: s[0] = tong? True
```

Phần mô phỏng warp cuối cố ý tính hết giá trị mới `v` cho 32 luồng rồi mới ghi, đúng thứ tự mà hai `__syncwarp()` ép ra. Luồng t đọc cả s\[t + off\] với t + off có thể > 31: ở bước off = 16 luồng 31 đọc s\[47\], ô rác, nhưng kết quả của nó không bao giờ chảy về s\[0\]. Chỉ s\[0\] là đúng, và chỉ s\[0\] được ghi ra.

**Khác CPU ở đâu:** "mỗi luồng cộng một xấp trước" chính là cách OpenMP `reduction` làm sẵn trên CPU. Khác ở hai điểm. Một: OpenMP chia mảng thành 12 đoạn liền, còn GPU phải chia xen kẽ theo stride 46.080 để mỗi lệnh đọc của warp coalesced (Bài giảng 1, mục 2). Hai: trên CPU không có cấp "warp" nằm giữa luồng và cả nhóm; trên GPU, 32 luồng của một warp có cách đồng bộ rẻ riêng (`__syncwarp`), rẻ hơn barrier cả block, và viết đúng nó là việc của bạn.

**Liên hệ AI:** grid cố định theo số SM ("persistent" hay "grid = số SM × k") là cách các thư viện tính tổng lớn như norm của toàn bộ gradient (gradient clipping qua hàng trăm triệu tham số). Chuyện `volatile` so với `__syncwarp()` cũng là lý do nhiều kernel CUDA cũ trên mạng chạy đúng trên GPU cũ mà cho kết quả sai thỉnh thoảng trên GPU mới: khi chép kernel reduction từ đâu về, hãy tìm `volatile` mà không có `__syncwarp`.

### 6. Bản 4: warp shuffle, cộng trong warp không cần shared

**Vì sao cần:** ở bản 3, 32 luồng cuối vẫn phải đi vòng qua shared: ghi, `__syncwarp()`, đọc, `__syncwarp()`, mỗi bước hai lần. Giá trị cần cộng đã nằm sẵn trong thanh ghi của luồng bên cạnh. Warp shuffle cho một luồng đọc thẳng thanh ghi của luồng khác trong cùng warp, bằng một lệnh, không dùng shared, đồng bộ nằm sẵn trong lệnh. Đây là cách viết reduction trong warp tiêu chuẩn hiện nay; bản đồ khái niệm tuần 11 đã hẹn nó cho tuần này.

**Trực giác:** 32 người ngồi một hàng ghế, đánh số lane 0–31. Hiệu lệnh "nhìn sang phải 16 ghế, cộng số của người đó vào số của mình": lane 0 cộng lane 16, lane 1 cộng lane 17. Rồi 8, 4, 2, 1 ghế. Sau 5 lần, lane 0 cầm tổng cả hàng. Người ở cuối hàng nhìn sang phải thì không có ai, nên nhận lại chính số của mình; kết quả của họ sai, nhưng không ai cần.

Nguồn: nguyên mẫu `__shfl_down_sync(unsigned mask, int var, unsigned delta, int width=warpSize)` và vòng lặp cộng với `FULL_MASK 0xffffffff` lấy từ ["Using CUDA Warp-Level Primitives"](https://developer.nvidia.com/blog/using-cuda-warp-level-primitives/). Phiên viết bài không mở được mục Warp Shuffle Functions của Programming Guide (trang quá dài, bị cắt); các câu gốc sau lấy từ bản trích của mục đó trong [bài đọc Programming Guide trên Tencent Cloud](https://cloud.tencent.com/developer/article/1173233) và [trả lời trên diễn đàn NVIDIA](https://forums.developer.nvidia.com/t/what-does-mask-mean-in-warp-shuffle-functions-shfl-sync/67697), hãy đối chiếu với bản Guide của bạn: `__shfl_down_sync()` "calculates a source lane ID by adding delta to the caller's lane ID"; "the upper delta lanes will remain unchanged"; T có thể là `int`, `unsigned`, `long`, `long long` (có/không dấu), `float`, `double`; và "All non-exited threads named in mask must execute the same intrinsic with the same mask, or the result is undefined".

**Ví dụ tính tay** (lane i giữ số i, tổng đúng 0 + 1 + ... + 31 = 496):

1. offset 16: lane 0 = 0 + 16 = 16, lane 1 = 1 + 17 = 18, ..., lane 15 = 15 + 31 = 46. Lane 16–31 cũng cộng nhưng nguồn vượt 31 nên nhận lại số của mình: lane 31 = 31 + 31 = 62.
2. offset 8: lane 0 = 16 + (8 + 24) = 48. offset 4: lane 0 = 112. offset 2: lane 0 = 240. offset 1: lane 0 = 240 + 256 = 496. Đúng.
3. Lane 31 cuối cùng giữ 992, gấp đôi tổng: chỉ lane 0 đáng tin. Muốn mọi lane có tổng (ví dụ để chia trung bình trong LayerNorm) thì dùng `__shfl_xor_sync` thay cho `down`, hoặc phát lại bằng `__shfl_sync(mask, v, 0)`.
4. Cả block 256 luồng: mỗi warp 5 lệnh shuffle ra một tổng ở lane 0, ghi vào `warp_part[8]` trong shared (8 ô = 32 B), một `__syncthreads()`, rồi warp 0 nạp 8 số đó (lane 8–31 nạp 0) và shuffle thêm 5 lần. Cả block chỉ còn 1 lần `__syncthreads()` sau vòng grid-stride, so với 3 lần của bản 3 và 9 lần của bản 2.
5. Mask `0xffffffff` = 32 bit 1 = cả 32 lane. Vì vậy không được gọi `warp_sum` bên trong `if (i < n)`: lane hết việc vẫn phải gọi, với giá trị 0. Bài blog ở trên cảnh báo "Don't just use FULL\_MASK" khi không chắc mọi luồng đều tới được lệnh; code dưới đảm bảo điều đó bằng cách để cả warp cùng vào nhánh `if (wid == 0)`.

Phần cứng Ampere trở đi còn có `__reduce_add_sync(mask, value)`, một lệnh cộng cả warp, nhưng theo [mục Warp Reduce Functions của Programming Guide](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/cpp-language-extensions.html) nó chỉ nhận số nguyên ("T can be an unsigned or signed integer"), nên không dùng được cho tổng float. Cùng mục đó khuyên dùng `cub::WarpReduce` khi có thể (mục 7).

**Công thức** (vòng shuffle, lane x, offset d = 16, 8, 4, 2, 1):

```latex
v_x \leftarrow v_x + \begin{cases} v_{x+d} & x + d < 32 \\ v_x & x + d \ge 32 \end{cases}, \qquad \text{sau } \log_2 32 = 5 \text{ bước: } v_0 = \sum_{x=0}^{31} v_x
```

**Code 1** (CUDA, kernel trong `reduce_demo.cu`):

```cpp
// Ban 4: warp shuffle
__device__ float warp_sum(float v) {
    for (int off = 16; off > 0; off >>= 1)
        v += __shfl_down_sync(0xffffffffu, v, off);   // ca 32 lane phai goi
    return v;                                   // chi lane 0 giu tong dung
}

__global__ void reduce4_shfl(const float* in, float* out, int n) {
    __shared__ float warp_part[32];             // toi da 1024 / 32 = 32 warp
    unsigned tid = threadIdx.x, lane = tid % 32, wid = tid / 32;
    float sum = 0.0f;
    for (int i = blockIdx.x * blockDim.x + tid; i < n; i += gridDim.x * blockDim.x)
        sum += in[i];
    sum = warp_sum(sum);                        // KHONG dat trong if: luong het viec van goi voi sum = 0
    if (lane == 0) warp_part[wid] = sum;
    __syncthreads();
    if (wid == 0) {                             // ca warp 0 vao nhanh nay -> mask day du van dung
        sum = (lane < blockDim.x / 32) ? warp_part[lane] : 0.0f;
        sum = warp_sum(sum);
        if (lane == 0) out[blockIdx.x] = sum;
    }
}
```

**Code 2** (python thuần, `shfl_sim.py`, mô phỏng đúng quy tắc "lane vượt biên giữ nguyên"):

```python
# shfl_sim.py — mo phong __shfl_down_sync(0xffffffff, v, offset) tren 32 lane
# Quy tac (Programming Guide): lane X nhan v cua lane X + offset; neu X + offset >= 32 thi giu nguyen v cua minh
def shfl_down(v, offset, width=32):
    return [v[x + offset] if (x % width) + offset < width else v[x] for x in range(32)]

v = list(range(32))                                # lane i giu gia tri i; tong dung = 496
for offset in (16, 8, 4, 2, 1):
    nhan = shfl_down(v, offset)
    v = [a + b for a, b in zip(v, nhan)]
    print(f"offset {offset:2d}: lane0={v[0]:3d} lane1={v[1]:3d} lane2={v[2]:3d} lane3={v[3]:3d}  lane31={v[31]:3d}")
print("lane 0 =", v[0], "| dung =", sum(range(32)))

# Block 256 luong = 8 warp: moi warp ra 1 tong o lane 0, ghi vao warp_part[8], warp 0 cong tiep
gia_tri = list(range(256))
warp_part = []
for w in range(8):
    v = gia_tri[32 * w: 32 * w + 32]
    for offset in (16, 8, 4, 2, 1):
        v = [a + b for a, b in zip(v, shfl_down(v, offset))]
    warp_part.append(v[0])
v = [warp_part[l] if l < 8 else 0 for l in range(32)]   # lane >= so warp nap 0
for offset in (16, 8, 4, 2, 1):
    v = [a + b for a, b in zip(v, shfl_down(v, offset))]
print("block 256:", v[0], "| dung =", sum(range(256)), "| warp_part =", warp_part)
```

Kết quả thật:

```bash
offset 16: lane0= 16 lane1= 18 lane2= 20 lane3= 22  lane31= 62
offset  8: lane0= 48 lane1= 52 lane2= 56 lane3= 60  lane31=124
offset  4: lane0=112 lane1=120 lane2=128 lane3=136  lane31=248
offset  2: lane0=240 lane1=256 lane2=256 lane3=272  lane31=496
offset  1: lane0=496 lane1=512 lane2=528 lane3=544  lane31=992
lane 0 = 496 | dung = 496
block 256: 32640 | dung = 32640 | warp_part = [496, 1520, 2544, 3568, 4592, 5616, 6640, 7664]
```

**Code 3** (CUDA, `reduce_demo.cu` đầy đủ: năm phiên bản của mục 2–6 cộng hàm `main` đo tất cả; chưa biên dịch bằng nvcc, đã kiểm cú pháp bằng clang cả phía host lẫn device). Mọi bản trừ bản 0 chạy hai lượt: kernel ra các tổng riêng, rồi một block 1.024 luồng của bản 4 cộng chúng theo thứ tự cố định, nên kết quả giống hệt giữa các lần chạy:

```cpp
// reduce_demo.cu — tong 2^24 float tren GPU: 5 phien ban, do bang cudaEvent, kiem voi tong double tren CPU
// nvcc -O3 -arch=sm_120 reduce_demo.cu -o reduce_demo   (dat cuda_check.h cung thu muc, tuan 11)
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <cmath>
#include "cuda_check.h"

constexpr int BLOCK = 256;                     // luy thua cua 2, >= 64

// ---------- Ban 0 (muc 2): moi luong mot atomicAdd vao cung mot o ----------
__global__ void reduce0_atomic(const float* in, float* out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) atomicAdd(out, in[i]);
}

// ---------- Ban 1 (muc 3): cay trong shared, interleaved addressing ----------
__global__ void reduce1_interleaved(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    unsigned i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned st = 1; st < blockDim.x; st *= 2) {
        if (tid % (2 * st) == 0) s[tid] += s[tid + st];
        __syncthreads();
    }
    if (tid == 0) out[blockIdx.x] = s[0];
}

// Ban 1b (muc 3): het divergence nhung sinh bank conflict
__global__ void reduce1b_strided(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    unsigned i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned st = 1; st < blockDim.x; st *= 2) {
        unsigned idx = 2 * st * tid;
        if (idx < blockDim.x) s[idx] += s[idx + st];
        __syncthreads();
    }
    if (tid == 0) out[blockIdx.x] = s[0];
}

// ---------- Ban 2 (muc 4): sequential addressing ----------
__global__ void reduce2_sequential(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    unsigned i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned st = blockDim.x / 2; st > 0; st >>= 1) {
        if (tid < st) s[tid] += s[tid + st];
        __syncthreads();
    }
    if (tid == 0) out[blockIdx.x] = s[0];
}

// ---------- Ban 3 (muc 5): grid-stride + 32 luong cuoi chi dong bo trong warp ----------
__device__ void warp_reduce_shared(float* s, unsigned tid) {
    float v = s[tid];
    for (unsigned off = 32; off > 0; off >>= 1) {
        v += s[tid + off]; __syncwarp();
        s[tid] = v;        __syncwarp();
    }
}

__global__ void reduce3_gridstride(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    float sum = 0.0f;
    for (int i = blockIdx.x * blockDim.x + tid; i < n; i += gridDim.x * blockDim.x)
        sum += in[i];
    s[tid] = sum;
    __syncthreads();
    for (unsigned st = blockDim.x / 2; st > 32; st >>= 1) {
        if (tid < st) s[tid] += s[tid + st];
        __syncthreads();
    }
    if (tid < 32) warp_reduce_shared(s, tid);
    if (tid == 0) out[blockIdx.x] = s[0];
}

// ---------- Ban 4 (muc 6): warp shuffle ----------
__device__ float warp_sum(float v) {
    for (int off = 16; off > 0; off >>= 1)
        v += __shfl_down_sync(0xffffffffu, v, off);
    return v;
}

__global__ void reduce4_shfl(const float* in, float* out, int n) {
    __shared__ float warp_part[32];
    unsigned tid = threadIdx.x, lane = tid % 32, wid = tid / 32;
    float sum = 0.0f;
    for (int i = blockIdx.x * blockDim.x + tid; i < n; i += gridDim.x * blockDim.x)
        sum += in[i];
    sum = warp_sum(sum);
    if (lane == 0) warp_part[wid] = sum;
    __syncthreads();
    if (wid == 0) {
        sum = (lane < blockDim.x / 32) ? warp_part[lane] : 0.0f;
        sum = warp_sum(sum);
        if (lane == 0) out[blockIdx.x] = sum;
    }
}

// ---------- Do ----------
typedef void (*Kern)(const float*, float*, int);

// Luot 1: kernel k ra 'grid' tong rieng; luot 2: 1 block ban 4 cong cac tong rieng (thu tu co dinh)
static float two_pass(Kern k, int grid, const float* d_in, float* d_part, float* d_out, int n) {
    k<<<grid, BLOCK>>>(d_in, d_part, n);
    CUDA_CHECK_LAUNCH();
    reduce4_shfl<<<1, 1024>>>(d_part, d_out, grid);
    CUDA_CHECK_LAUNCH();
    float r;
    CUDA_CHECK(cudaMemcpy(&r, d_out, sizeof(float), cudaMemcpyDeviceToHost));
    return r;
}

static void report(const char* ten, float ms, float r, double ref, int n) {
    printf("%-26s %8.3f ms %7.1f GB/s  tong %.2f  sai so tuong doi %.1e\n",
           ten, ms, n * 4.0 / (ms / 1e3) / 1e9, r, std::fabs(r - ref) / ref);
}

int main() {
    const int n = 1 << 24;                      // 16.777.216 float = 64 MiB
    std::vector<float> h(n);
    unsigned st = 12345u;
    for (int i = 0; i < n; i++) { st = st * 1664525u + 1013904223u; h[i] = (st >> 8) * (1.0f / 16777216.0f); }
    double ref = 0.0;
    for (int i = 0; i < n; i++) ref += h[i];

    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    const int grid_full = n / BLOCK;                                        // 65.536
    const int grid_gs = p.multiProcessorCount * (p.maxThreadsPerMultiProcessor / BLOCK);   // 30 x 6 = 180
    printf("%s: %d SM, grid ban 1-2 = %d, grid ban 3-4 = %d\n", p.name, p.multiProcessorCount, grid_full, grid_gs);

    float *d_in, *d_part, *d_out;
    CUDA_CHECK(cudaMalloc((void**)&d_in, (size_t)n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_part, grid_full * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_out, sizeof(float)));
    CUDA_CHECK(cudaMemcpy(d_in, h.data(), (size_t)n * sizeof(float), cudaMemcpyHostToDevice));

    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    const int REPS = 20;
    float ms, r = 0.0f;

    // Ban 0: phai xoa o tong ve 0 truoc moi lan
    CUDA_CHECK(cudaEventRecord(a));
    for (int k = 0; k < REPS; k++) {
        CUDA_CHECK(cudaMemset(d_out, 0, sizeof(float)));
        reduce0_atomic<<<grid_full, BLOCK>>>(d_in, d_out, n);
        CUDA_CHECK_LAUNCH();
    }
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaEventSynchronize(b));
    CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    CUDA_CHECK(cudaMemcpy(&r, d_out, sizeof(float), cudaMemcpyDeviceToHost));
    report("ban 0 atomicAdd", ms / REPS, r, ref, n);

    struct { const char* ten; Kern k; int grid; } v[] = {
        {"ban 1 interleaved", reduce1_interleaved, grid_full},
        {"ban 1b strided (conflict)", reduce1b_strided, grid_full},
        {"ban 2 sequential", reduce2_sequential, grid_full},
        {"ban 3 grid-stride", reduce3_gridstride, grid_gs},
        {"ban 4 warp shuffle", reduce4_shfl, grid_gs},
    };
    for (auto& x : v) {
        r = two_pass(x.k, x.grid, d_in, d_part, d_out, n);            // warm-up + lay ket qua
        CUDA_CHECK(cudaEventRecord(a));
        for (int k = 0; k < REPS; k++) {
            x.k<<<x.grid, BLOCK>>>(d_in, d_part, n);
            reduce4_shfl<<<1, 1024>>>(d_part, d_out, x.grid);
        }
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaEventRecord(b));
        CUDA_CHECK(cudaEventSynchronize(b));
        CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
        report(x.ten, ms / REPS, r, ref, n);
    }
    printf("tran: %.3f ms (64 MiB / 448 GB/s), tham chieu double = %.2f\n", n * 4.0 / 448e9 * 1e3, ref);

    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    CUDA_CHECK(cudaFree(d_in)); CUDA_CHECK(cudaFree(d_part)); CUDA_CHECK(cudaFree(d_out));
    return 0;
}
```

Chưa chạy trên GPU thật. Điều chắc chắn: dòng đầu in 30 SM và hai grid 65536, 180 (nếu driver báo 1536 luồng mỗi SM); dòng `tran` in 0.150 ms; cột sai số của bản 1–4 cỡ 1e-7 trở xuống và giống nhau giữa các lần chạy, còn bản 0 có thể đổi ở chữ số cuối giữa các lần. Dự đoán thứ tự thời gian, theo các mục trên và theo tỉ lệ trên G80 của Harris: bản 0 chậm nhất, rồi 1, 1b, 2; bản 3 và 4 gần nhau và gần trần 0,15 ms nhất. Giữa 3 và 4 có thể chỉ khác vài phần trăm: 99,73% việc nằm trong vòng grid-stride giống hệt nhau, và cả hai đều bị chặn bởi DRAM. Shuffle thắng rõ ở bài toán nhỏ (một hàng 4096 số của softmax), nơi phần cây chiếm tỉ lệ lớn. Ghi số đo của bạn cạnh dự đoán; Lab 3 đo kỹ hơn.

**Khác CPU ở đâu:** CPU cũng có lệnh xáo các ô trong thanh ghi SIMD (AVX2 có lệnh hoán vị và cộng ngang), và compiler dùng chúng để gộp 8 tổng con ở cuối vòng `omp simd` của mục 1. Nhưng đó là 8 ô của một thanh ghi trong một luồng. Trên GPU, shuffle là trao đổi giữa 32 luồng riêng biệt, mỗi luồng có thanh ghi riêng, nên có thêm khái niệm mask (luồng nào tham gia) mà SIMD của CPU không cần. Hiểu theo kiểu tuần 11: ở đây SIMT lộ ra bản chất SIMD của nó, và bạn phải nhớ rằng 32 "luồng" thật ra là 32 ô của một warp.

**Liên hệ AI:** hầu hết kernel softmax, LayerNorm, RMSNorm trong các thư viện LLM có một hàm `warp_reduce_sum` / `warp_reduce_max` y hệt `warp_sum` ở trên (đổi `+` thành `fmaxf` là ra max). Khi hàng ngắn (≤ 1024 số), mỗi hàng giao cho một warp và cả reduction chỉ là 5 lệnh shuffle, không chạm shared, không `__syncthreads()`. Thường chúng dùng bản XOR để mọi lane đều có max và tổng, vì bước sau (chia cho tổng) cần giá trị đó ở mọi luồng.

### 7. Từ slide của Mark Harris đến CUB: vì sao thực tế dùng thư viện

**Vì sao cần:** các mục 3–6 đi theo bài học kinh điển về tối ưu CUDA, và bạn nên đọc bản gốc một lần. Nhưng trong code thật, gần như không ai tự viết reduction cho cả một mảng lớn: NVIDIA đã có thư viện làm việc đó, được chỉnh cho từng đời GPU. Bạn tự viết để hiểu, dùng thư viện để làm.

**Trực giác:** tự viết reduction giống tự viết hàm sắp xếp: học thuật toán thì nên, nhưng khi làm việc thì gọi `sort` của thư viện. Thư viện biết những thứ bạn phải tự lo ở mục 5–6: grid bao nhiêu block, mỗi luồng bao nhiêu phần tử, đọc theo vector, `__syncwarp` ở đâu, và các cấu hình đó khác nhau giữa Ampere, Hopper, Blackwell.

Tài liệu gốc: ["Optimizing Parallel Reduction in CUDA"](https://developer.download.nvidia.com/compute/cuda/1.1-Beta/x86_website/projects/reduction/doc/reduction.pdf), Mark Harris, NVIDIA Developer Technology (slide đi kèm mẫu reduction của CUDA 1.1). Bảng kết quả trong slide, đo trên G80, 4M phần tử, block 128 luồng:

| Kernel | Thay đổi chính | Thời gian | Băng thông | Tăng tốc cộng dồn | Trong bài này |
| --- | --- | --- | --- | --- | --- |
| 1 | interleaved, `tid % (2*s) == 0` | 8,054 ms | 2,083 GB/s | 1× | bản 1 |
| 2 | interleaved, chỉ số strided | 3,456 ms | 4,854 GB/s | 2,33× | bản 1b |
| 3 | sequential addressing | 1,722 ms | 9,741 GB/s | 4,68× | bản 2 |
| 4 | cộng lần đầu khi nạp từ global | 0,965 ms | 17,377 GB/s | 8,34× | một phần bản 3 |
| 5 | mở vòng warp cuối (`volatile`) | 0,536 ms | 31,289 GB/s | 15,01× | bản 3, nhưng dùng `__syncwarp` |
| 6 | mở hết vòng lặp bằng template | 0,381 ms | 43,996 GB/s | 21,16× | không làm |
| 7 | nhiều phần tử mỗi luồng (grid-stride) | 0,268 ms | 62,671 GB/s | 30,04× | bản 3 |

Slide ra đời trước warp shuffle (Kepler, 2012), nên không có bản 4. Phần kết luận của slide vẫn đúng nguyên: "Memory coalescing", "Divergent branching", "Bank conflicts", "Latency hiding", "Use peak performance metrics to guide optimization", "Optimize your algorithm, then unroll loops". Đó là tóm tắt của cả tuần 12.

**Ví dụ tính tay:**

1. Bản cuối của slide: 62,671 / 86,4 = 72,5% băng thông đỉnh của G80 với 4M phần tử; 73 / 86,4 ≈ 84% với 32M phần tử. Mảng to hơn thì phần cố định (phóng kernel, lượt 2) chiếm ít hơn.
2. Mục tiêu của bạn trên RTX 5060 cũng tính như vậy: 80% của 448 GB/s = 358 GB/s, tức ≈ 0,19 ms cho 2²⁴ float. Bản 4 hoặc CUB chậm hơn nhiều so với con số đó thì đo lại bằng `ncu` (Bài giảng 1, mục 7), xem `dram__throughput`.
3. Bản 6 của slide nhanh hơn bản 5 1,41 lần chỉ nhờ biết trước blockDim lúc biên dịch. Đó là loại chi tiết thư viện làm sẵn cho mọi kiểu dữ liệu và mọi đời GPU.

Vì sao nên dùng thư viện, tóm lại bằng chính các bẫy của bài này:

- **Đúng trên mọi đời GPU.** Mẫu `volatile` của slide 2007 có race từ Volta (mục 5). Thư viện được NVIDIA cập nhật khi mô hình lập trình thay đổi; code bạn chép từ mạng thì không.
- **Nhanh trên mọi đời GPU.** Số block, số phần tử mỗi luồng, độ rộng mỗi lần đọc được chọn theo kiến trúc.
- **Biết trước về tính xác định.** [Trang Determinism của CUB](https://nvidia.github.io/cccl/unstable/cub/determinism.html) ghi mức mặc định của `cub::DeviceReduce` là `run_to_run`; theo [tổng quan determinism của CCCL](https://nvidia.github.io/cccl/unstable/cccl/determinism.html), mức đó có nghĩa "The result is reproducible across repeated runs on the same GPU" nhưng "may still differ on a different GPU architecture". Có mức `gpu_to_gpu` mạnh hơn (hỗ trợ một phần cho DeviceReduce) và `not_guaranteed` yếu hơn. Bản 0 của bạn thì không đạt nổi mức yếu nhất có đảm bảo.
- **Một dòng thay vì 150 dòng.** `thrust::reduce(d.begin(), d.end(), 0.0f)` ([trang Thrust reductions](https://nvidia.github.io/cccl/thrust/api/groups/group__reductions.html): `T reduce(InputIterator first, InputIterator last, T init);`). Trang đó ghi rõ cái giá: khác `std::accumulate`, reduce "requires associativity of the binary operation to parallelize the reduction", tức thứ tự cộng không cố định như vòng for.

Trong kernel của chính bạn (ví dụ softmax tự viết), cùng thư viện có `cub::WarpReduce` và `cub::BlockReduce` để thay cho `warp_sum` và phần `warp_part` của mục 6; Programming Guide cũng khuyên dùng chúng (mục 6).

**Công thức** (tiêu chí "đủ tốt" cho một kernel bị chặn bởi bộ nhớ):

```latex
\eta = \frac{4N / t}{BW_{\text{đỉnh}}}, \qquad \eta \ge 0{,}8 \;\Rightarrow\; \text{dừng tối ưu, dùng thư viện hoặc chuyển sang kernel khác}
```

**Code 1** (CUDA, `reduce_lib.cu`; cùng dữ liệu với `reduce_demo.cu` để so thẳng. Chưa biên dịch bằng nvcc và **chưa kiểm cú pháp**: sandbox không có header CUB/Thrust. Cách gọi hai pha lấy từ [trang Device-Wide Primitives của CUB](https://nvidia.github.io/cccl/unstable/cub/device_wide.html): lần 1 truyền `d_temp_storage = nullptr` để hỏi số byte, lần 2 truyền vùng nhớ đã cấp):

```cpp
// reduce_lib.cu — cung tong 2^24 float bang thu vien: thrust::reduce va cub::DeviceReduce::Sum
// nvcc -O3 -arch=sm_120 reduce_lib.cu -o reduce_lib     (CUB va Thrust co san trong CUDA Toolkit)
#include <cub/cub.cuh>
#include <thrust/device_vector.h>
#include <thrust/reduce.h>
#include <vector>
#include "cuda_check.h"

int main() {
    const int n = 1 << 24;
    std::vector<float> h(n);
    unsigned st = 12345u;                                   // cung du lieu voi reduce_demo.cu
    for (int i = 0; i < n; i++) { st = st * 1664525u + 1013904223u; h[i] = (st >> 8) * (1.0f / 16777216.0f); }
    thrust::device_vector<float> d(h.begin(), h.end());    // chep len GPU
    const float* d_in = thrust::raw_pointer_cast(d.data());

    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    float ms;

    // (1) Thrust: mot dong, tra ve float tren host (co mot lan chep 4 byte ve)
    float t = thrust::reduce(d.begin(), d.end(), 0.0f);    // warm-up
    CUDA_CHECK(cudaEventRecord(a));
    for (int r = 0; r < 20; r++) t = thrust::reduce(d.begin(), d.end(), 0.0f);
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaEventSynchronize(b));
    CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    printf("thrust::reduce          %7.3f ms  %6.1f GB/s  tong %.2f\n", ms / 20, n * 4.0 / (ms / 20 / 1e3) / 1e9, t);

    // (2) CUB, kieu hai pha: goi lan 1 voi d_temp = nullptr de hoi can bao nhieu byte nhap
    float* d_out;
    CUDA_CHECK(cudaMalloc((void**)&d_out, sizeof(float)));
    void* d_temp = nullptr;
    size_t temp_bytes = 0;
    CUDA_CHECK(cub::DeviceReduce::Sum(d_temp, temp_bytes, d_in, d_out, n));
    CUDA_CHECK(cudaMalloc(&d_temp, temp_bytes));
    printf("CUB can %zu byte bo nho nhap\n", temp_bytes);
    CUDA_CHECK(cub::DeviceReduce::Sum(d_temp, temp_bytes, d_in, d_out, n));    // warm-up
    CUDA_CHECK(cudaEventRecord(a));
    for (int r = 0; r < 20; r++) CUDA_CHECK(cub::DeviceReduce::Sum(d_temp, temp_bytes, d_in, d_out, n));
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaEventSynchronize(b));
    CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    float c;
    CUDA_CHECK(cudaMemcpy(&c, d_out, sizeof(float), cudaMemcpyDeviceToHost));
    printf("cub::DeviceReduce::Sum  %7.3f ms  %6.1f GB/s  tong %.2f\n", ms / 20, n * 4.0 / (ms / 20 / 1e3) / 1e9, c);

    CUDA_CHECK(cudaFree(d_temp)); CUDA_CHECK(cudaFree(d_out));
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    return 0;
}
```

Chưa chạy trên GPU thật. Dự đoán: CUB nhanh nhất hoặc ngang bản 4 của bạn, gần mốc 80% ở trên. Thrust có thể chậm hơn CUB một chút ở mảng nhỏ, vì mỗi lần gọi nó tự cấp vùng nhớ nháp và chép kết quả về host rồi đợi; với 64 MiB phần đó nhỏ. Nếu tổng của CUB khác bản 4 ở chữ số cuối, đó không phải lỗi: hai bên cộng theo hai cây khác nhau (mục 8).

**Code 2** (C++, `std_reduce.cpp`, điều tương tự trên CPU: thư viện chuẩn có hai hàm, một giữ thứ tự, một được đổi):

```cpp
// std_reduce.cpp — thu vien C++ tren CPU: accumulate (thu tu co dinh) va reduce (duoc doi thu tu)
// g++ -O3 -march=native -std=c++17 std_reduce.cpp -o std_reduce
#include <chrono>
#include <cstdio>
#include <numeric>
#include <vector>

int main() {
    const int n = 1 << 24;
    std::vector<float> x(n);
    unsigned st = 12345u;
    for (int i = 0; i < n; i++) { st = st * 1664525u + 1013904223u; x[i] = (st >> 8) * (1.0f / 16777216.0f); }
    double ref = 0.0;
    for (float v : x) ref += v;

    for (int k = 0; k < 2; k++) {
        float s = 0.0f; double best = 1e9;
        for (int r = 0; r < 5; r++) {
            auto t0 = std::chrono::steady_clock::now();
            s = (k == 0) ? std::accumulate(x.begin(), x.end(), 0.0f)
                         : std::reduce(x.begin(), x.end(), 0.0f);
            double t = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
            if (t < best) best = t;
        }
        printf("%s: %6.2f ms, %5.1f GB/s, sai so tuong doi %.1e\n", k == 0 ? "std::accumulate" : "std::reduce    ",
               best * 1e3, n * 4.0 / best / 1e9, (s - ref) / ref);
    }
    return 0;
}
```

Kết quả thật (sandbox, g++ 13.3):

```bash
std::accumulate:  12.14 ms,   5.5 GB/s, sai so tuong doi 2.2e-05
std::reduce    :   4.87 ms,  13.8 GB/s, sai so tuong doi -1.3e-05
```

Cùng một luồng, `std::reduce` nhanh hơn 2,5 lần chỉ vì nó được phép đổi thứ tự cộng. Tổng cũng đổi (sai số đổi dấu), nhưng ở lần này không chính xác hơn: được đổi thứ tự không có nghĩa là được cộng theo cây.

**Khác CPU ở đâu:** trên CPU, thư viện reduction là một tiện ích nhỏ (`std::reduce`, `#pragma omp reduction`), và tự viết vòng for cũng chỉ chậm hơn vài lần. Trên GPU, khoảng cách giữa bản tự nhiên nhất và bản tốt là 30 lần (bảng của Harris), và cách đạt bản tốt phụ thuộc kiến trúc. CUB tồn tại vì các phép "đơn giản" như tổng, prefix sum, sắp xếp là bài toán khó trên GPU, không phải trên CPU.

**Liên hệ AI:** PyTorch `x.sum()` trên GPU không gọi kernel bạn viết mà gọi kernel reduction riêng của PyTorch, với cùng các ý của mục 5–6 (nhiều phần tử mỗi luồng, shuffle trong warp). Các kernel softmax/LayerNorm viết tay (Triton, CUDA) thì dùng reduction cấp warp/block như `cub::BlockReduce` hoặc `tl.sum` của Triton. Khi bạn thấy loss lệch chút ít giữa hai GPU khác đời dù cùng code, nhớ câu "may still differ on a different GPU architecture" ở trên.

### 8. Sai số float: cộng theo cây, cộng tuần tự và Kahan

**Vì sao cần:** từ mục 1 đến mục 7, mỗi lần đổi thứ tự cộng là tổng đổi ở vài chữ số cuối. Bạn cần biết đổi bao nhiêu là bình thường, để không tưởng kernel sai khi so kết quả GPU với CPU, và để biết khi nào sai số đủ lớn để làm hỏng một phép tính AI.

**Trực giác:** float32 giữ được khoảng 7 chữ số có nghĩa (24 bit phần định trị). Cộng một số nhỏ vào một tổng đã lớn giống cân một hạt gạo trên cân xe tải: phần lẻ bị làm tròn mất. Cộng tuần tự thì tổng lớn dần, và về sau phần tử nào cũng là hạt gạo. Cộng theo cây thì mỗi phép cộng hai số cùng cỡ (hai tổng con cùng số phần tử), ít bị làm tròn hơn. Kahan thì giữ riêng một biến `c` ghi lại phần vừa bị làm tròn mất, rồi trả lại vào lần cộng sau.

**Ví dụ tính tay:**

1. 2²⁴ = 16.777.216. Số float kế tiếp lớn hơn nó là 16.777.218 (khoảng cách 2). Vậy 16.777.216 + 1 = 16.777.217 làm tròn về 16.777.216: cộng tuần tự 2²⁵ số 1,0 bằng float dừng lại ở 16.777.216, sai một nửa. Cộng theo cây thì mọi phép là 2ᵏ + 2ᵏ, đúng tuyệt đối, ra 33.554.432.
2. Sai số mỗi phép làm tròn float32 tối đa ε = 2⁻²⁴ ≈ 5,96 × 10⁻⁸. Chặn trên (trường hợp xấu nhất, theo [Wikipedia: Pairwise summation](https://en.wikipedia.org/wiki/Pairwise_summation)): tuần tự cỡ nε, với n = 2²⁴ là ≈ 1, tức có thể sai 100% trên giấy; cây cỡ ε log₂ n = 24 × 5,96 × 10⁻⁸ ≈ 1,4 × 10⁻⁶; Kahan cỡ 2ε, không phụ thuộc n.
3. Thực tế nhỏ hơn chặn trên nhiều vì sai số làm tròn có lúc âm lúc dương. Code 1 đo trên 2²⁴ số ngẫu nhiên trong \[0, 1): tuần tự 2,2 × 10⁻⁵, cây 7,6 × 10⁻⁸, kiểu GPU (grid-stride 364 phần tử rồi cây) 4,3 × 10⁻⁸, Kahan 1,6 × 10⁻⁸.
4. Đọc số Kahan: tổng đúng là 8.387.366,3633. Số này nằm trong \[2²², 2²³), nơi hai float liền nhau cách 0,5, nên float gần nhất là 8.387.366,5. Kahan ra đúng số đó: sai số 1,6 × 10⁻⁸ là cái giá của việc cất kết quả vào một float, không thể tốt hơn.
5. Bản 3/4 trên GPU "vô tình" chính xác hơn CPU tuần tự khoảng 500 lần: mỗi luồng chỉ cộng tuần tự 364 số (tổng con cỡ 180, chưa lớn), phần còn lại là cây. Vì vậy khi so với CPU, bản CPU tuần tự mới là bản sai nhiều hơn; hãy lấy tham chiếu bằng `double`.

**Công thức** (sai số tương đối xấu nhất khi cộng n số không âm, ε = 2⁻²⁴ cho float32; Kahan còn thêm số hạng bậc nε²) và vòng Kahan:

```latex
\frac{|\hat{S} - S|}{S} \lesssim \begin{cases} (n-1)\,\varepsilon & \text{tuần tự} \\ \varepsilon \lceil \log_2 n \rceil & \text{cây} \\ 2\varepsilon & \text{Kahan} \end{cases} \qquad y = x_i - c,\;\; t = s + y,\;\; c = (t - s) - y,\;\; s = t
```

**Code 1** (C, `sum_error.c`: cùng 2²⁴ số với `reduce_demo.cu`, bốn cách cộng, tham chiếu bằng `long double`):

```c
// sum_error.c — cung 2^24 so float, bon cach cong, sai so khac nhau
// gcc -O2 sum_error.c -o sum_error -lm   (KHONG dung -ffast-math: no xoa mat buoc bu cua Kahan)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>

#define N      (1 << 24)
#define BLOCK  256
#define GRID   180                       // 30 SM x 6 block, giong ban 3/4 tren RTX 5060

static float x[N];

static float seq(const float* a, int n) { float s = 0.0f; for (int i = 0; i < n; i++) s += a[i]; return s; }

static float tree(float* a, int n) {     // cay sequential addressing, n la luy thua cua 2
    for (int s = n / 2; s > 0; s >>= 1)
        for (int t = 0; t < s; t++) a[t] += a[t + s];
    return a[0];
}

static float gpu_like(const float* a, int n) {   // grid-stride -> cay trong block -> cay cac block
    static float part[GRID], sm[BLOCK];
    for (int b = 0; b < GRID; b++) {
        for (int t = 0; t < BLOCK; t++) {
            float s = 0.0f;
            for (int i = b * BLOCK + t; i < n; i += GRID * BLOCK) s += a[i];
            sm[t] = s;
        }
        part[b] = tree(sm, BLOCK);
    }
    static float p2[BLOCK];                      // luot 2: 1 block 256 luong cong 180 so
    for (int t = 0; t < BLOCK; t++) p2[t] = (t < GRID) ? part[t] : 0.0f;
    return tree(p2, BLOCK);
}

static float kahan(const float* a, int n) {
    float s = 0.0f, c = 0.0f;                    // c giu phan bi lam tron mat
    for (int i = 0; i < n; i++) {
        float y = a[i] - c;
        float t = s + y;
        c = (t - s) - y;
        s = t;
    }
    return s;
}

int main(void) {
    unsigned st = 12345u;
    for (int i = 0; i < N; i++) { st = st * 1664525u + 1013904223u; x[i] = (st >> 8) * (1.0f / 16777216.0f); }
    long double ref = 0.0L;
    for (int i = 0; i < N; i++) ref += x[i];

    static float tmp[N];
    for (int i = 0; i < N; i++) tmp[i] = x[i];
    float r[4] = { seq(x, N), tree(tmp, N), gpu_like(x, N), kahan(x, N) };
    const char* ten[4] = { "tuan tu float     ", "cay thuan float   ", "kieu GPU (ban 3/4)", "Kahan float       " };
    printf("tham chieu (long double): %.4Lf\n", ref);
    for (int k = 0; k < 4; k++)
        printf("%s: %.4f  sai so tuong doi %.2e\n", ten[k], r[k], (double)fabsl((r[k] - ref) / ref));

    // Truong hop cuc doan: cong 2^25 so 1.0f
    float s1 = 0.0f; for (int i = 0; i < (1 << 25); i++) s1 += 1.0f;
    printf("2^25 lan 1.0f: tuan tu = %.0f, dung = %d\n", s1, 1 << 25);
    return 0;
}
```

Kết quả thật (gcc 13.3, -O2):

```bash
tham chieu (long double): 8387366.3633
tuan tu float     : 8387549.0000  sai so tuong doi 2.18e-05
cay thuan float   : 8387367.0000  sai so tuong doi 7.59e-08
kieu GPU (ban 3/4): 8387366.0000  sai so tuong doi 4.33e-08
Kahan float       : 8387366.5000  sai so tuong doi 1.63e-08
2^25 lan 1.0f: tuan tu = 16777216, dung = 33554432
```

Kahan chỉ đúng khi compiler giữ nguyên `(t - s) - y`. Với `-ffast-math`, compiler được coi phép cộng float là kết hợp và có thể rút gọn biểu thức đó thành 0, xóa mất phần bù. Trên GPU cũng vậy với `nvcc --use_fast_math`; trong kernel, Kahan thường chỉ cần ở vòng grid-stride của mỗi luồng.

**Code 2** (python + numpy, `err_np.py`: sai số theo độ dài n; `np.sum` dùng pairwise summation, Wikipedia ghi "Pairwise summation is the default summation algorithm in NumPy", còn `np.cumsum` cộng tuần tự):

```python
# err_np.py — sai so cua tong float32 theo do dai n: tuan tu (cumsum) so voi cay (np.sum, pairwise)
import math
import numpy as np

rng = np.random.default_rng(1)
eps = np.finfo(np.float32).eps / 2                 # 2^-24: sai so lam tron 1 phep
print(f"eps float32 = {eps:.2e}")
for k in (12, 16, 20, 24):
    x = rng.random(1 << k, dtype=np.float32)
    dung = math.fsum(x.astype(np.float64))
    tuan_tu = float(np.cumsum(x, dtype=np.float32)[-1])
    cay = float(np.sum(x, dtype=np.float32))
    print(f"n = 2^{k:2d}: tuan tu {abs(tuan_tu - dung) / dung:.1e}, cay {abs(cay - dung) / dung:.1e},"
          f"  can tren n*eps = {(1 << k) * eps:.1e}, log2(n)*eps = {k * eps:.1e}")
```

Kết quả thật (numpy 2.5.3):

```bash
eps float32 = 5.96e-08
n = 2^12: tuan tu 3.6e-07, cay 1.0e-08,  can tren n*eps = 2.4e-04, log2(n)*eps = 7.2e-07
n = 2^16: tuan tu 7.4e-07, cay 3.3e-08,  can tren n*eps = 3.9e-03, log2(n)*eps = 9.5e-07
n = 2^20: tuan tu 6.2e-06, cay 5.3e-09,  can tren n*eps = 6.2e-02, log2(n)*eps = 1.2e-06
n = 2^24: tuan tu 1.2e-04, cay 1.3e-08,  can tren n*eps = 1.0e+00, log2(n)*eps = 1.4e-06
```

Đọc kết quả: n tăng 4.096 lần (2¹² → 2²⁴) thì sai số tuần tự tăng khoảng 330 lần, còn sai số cây gần như đứng yên quanh 10⁻⁸. Cả hai đều nằm dưới chặn trên của chúng rất xa.

**Khác CPU ở đâu:** trên CPU, vòng for đơn giản là cách kém chính xác nhất, và bạn phải chủ động chọn cách tốt hơn (pairwise, Kahan, cộng bằng double). Trên GPU, cây là bắt buộc vì lý do tốc độ, và độ chính xác tốt đi kèm miễn phí. Cái GPU mất là tính xác định: CPU một luồng luôn ra cùng một số; GPU ra cùng một số chỉ khi cây cố định (bản 1–4 có hai lượt kernel, CUB `run_to_run`), không khi có atomic (bản 0). Double trên RTX 5060 cũng không rẻ như trên CPU, nên cách "cộng bằng double cho chắc" quen thuộc trên CPU ít được dùng trong kernel.

**Liên hệ AI:** softmax cần tổng các exp(xᵢ − max) trên một hàng; LayerNorm cần trung bình và phương sai. Hai điều của mục này được dùng thẳng: input bf16/fp16 nhưng phép cộng dồn (accumulate) luôn làm bằng float32, và cộng theo cây warp/block (mục 6). Bf16 chỉ có 8 bit định trị, nên mốc "cộng 1 vào tổng không đổi" của ví dụ 1 đến ngay ở 2⁸ = 256 thay vì 2²⁴: cộng dồn bằng bf16 là sai ngay từ hàng ngắn. Reduction còn một cái giá nữa: softmax thường phải đi qua hàng ba lần (tìm max, cộng exp, chia). Online softmax ở tuần 14 giữ max và tổng cùng lúc trong một lượt, bằng một phép kết hợp hai cặp (max, tổng) có tính kết hợp, nên chạy được trên đúng cái cây warp shuffle của bài này; đó cũng là nhân của FlashAttention.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "Nhiều luồng thì tổng tự nhanh lên." | Cộng tuần tự là chuỗi N − 1 phép phụ thuộc nhau. Phải đổi thứ tự cộng thành cây (log₂ N vòng) mới song song được; cả CPU cũng vậy (`omp simd` nhanh 3,8 lần trên một luồng). | 1 |
| "`atomicAdd` sai hoặc cấm dùng." | Nó đúng; chậm vì mọi phép trên cùng một ô xếp hàng. Gộp trước trong warp hoặc block rồi mỗi block một atomic (180 lần thay vì 16,8 triệu) là cách dùng tốt. | 2 |
| "Cùng input thì GPU luôn ra cùng tổng." | Atomic float cộng theo thứ tự ai đến trước, nên chữ số cuối đổi giữa các lần chạy. Cây cố định (bản 1–4, CUB `run_to_run`) thì lặp lại được trên cùng GPU, chưa chắc trên GPU khác đời. | 2, 7 |
| "Luồng không làm gì thì không tốn gì." | Luồng nghỉ rải trong mọi warp thì warp vẫn chạy đủ lệnh: bản 1 tốn 47 lượt warp cho việc mà bản 2 làm trong 12. | 3, 4 |
| "Hết divergence là hết chậm." | Bản 1b hết divergence nhưng sinh bank conflict tới 8-way. Phải kiểm cả hai; sequential addressing (bản 2) chữa cả hai. | 3, 4 |
| "Đặt `__syncthreads()` trong `if (tid < s)` cho gọn." | Mọi luồng của block phải gọi nó cùng chỗ. Đặt trong nhánh mà chỉ một số luồng đi vào là lỗi. | 3 |
| "Mỗi luồng một phần tử là song song nhất nên nhanh nhất." | Với reduction, 65.536 block và 589.824 lần `__syncthreads()` là việc thừa. Grid theo số SM (180 block), mỗi luồng cộng khoảng 364 số trong thanh ghi, đưa 99,73% phép cộng ra khỏi cây. | 5 |
| "Trong một warp các luồng luôn chạy cùng nhịp, chỉ cần `volatile`." | Đúng với G80 năm 2007, sai từ Volta. NVIDIA gọi cách đó là "unsafe"; phải tách đọc và ghi bằng `__syncwarp()`, hoặc dùng warp shuffle. | 5 |
| "Sau `warp_sum`, lane nào cũng có tổng." | Với `__shfl_down_sync` chỉ lane 0 đúng (lane 31 giữ 992 thay vì 496 trong ví dụ). Cần tổng ở mọi lane thì dùng `__shfl_xor_sync` hoặc phát lại từ lane 0. | 6 |
| "Mask `0xffffffff` lúc nào cũng được." | Mọi luồng có bit trong mask phải tới được lệnh. Gọi shuffle trong `if (i < n)` với mask đầy là kết quả không xác định; để luồng hết việc gọi với giá trị 0. | 6 |
| "`__reduce_add_sync` thay được shuffle cho tổng float." | Nó chỉ nhận số nguyên (compute capability 8.x trở lên). Tổng float vẫn dùng shuffle hoặc `cub::WarpReduce`. | 6 |
| "Tự viết reduction giỏi thì nhanh hơn thư viện." | CUB được chỉnh theo từng đời GPU và có chế độ xác định. Tự viết để học; trong code thật dùng `cub::DeviceReduce::Sum` hoặc `thrust::reduce`, và dừng tối ưu khi đã đạt khoảng 80% băng thông. | 7 |
| "Kết quả GPU khác CPU ở chữ số thứ 7 là kernel sai." | Hai bên cộng theo thứ tự khác nhau. Với 2²⁴ số, CPU tuần tự sai 2,2 × 10⁻⁵, cây kiểu GPU chỉ 4,3 × 10⁻⁸. So với tham chiếu double, bằng sai số tương đối, không bằng `==`. | 8 |
| "Kahan luôn an toàn." | `-ffast-math` (hay `--use_fast_math`) cho phép compiler rút gọn `(t - s) - y` thành 0 và xóa mất phần bù. | 8 |
| "Input bf16 thì cộng dồn bằng bf16 cho nhanh." | Bf16 có 8 bit định trị: tổng đến 256 là cộng thêm 1 không đổi. Softmax và LayerNorm luôn cộng dồn bằng float32. | 8 |

## Lab 3 — Reduction: bốn phiên bản

Lab này tính tổng của 2²⁶ = 67.108.864 số float (256 MiB) theo bốn cách trên GPU và ba cách trên CPU, kiểm từng kết quả với tổng cộng bằng double, rồi đo thời gian và băng thông hiệu dụng. Kết luận cần tự thấy bằng số của mình: tổng là bài toán bị giới hạn bởi bộ nhớ (mỗi float đọc vào chỉ dùng cho một phép cộng), nên bản tốt nhất là bản đọc VRAM gần 448 GB/s nhất. Muốn vậy phải bỏ atomicAdd vào một biến, bỏ phân nhánh trong warp và bank conflict, và để mỗi luồng cộng nhiều phần tử.

Thời lượng: khoảng 120 phút. Cần đọc Bài giảng 1 (mục 2 coalescing, mục 3 shared memory và bank, mục 5 occupancy, mục 7 ncu) và Bài giảng 2 (reduction) trước.

Trạng thái kiểm code: `reduce.cu` **chưa biên dịch bằng nvcc** (sandbox không có GPU và nvcc). Phần host và phần device đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only` và `--cuda-device-only -fsyntax-only` (clang 18) với một header giả khai báo các hàm CUDA Runtime, `atomicAdd`, `__shfl_down_sync`; phần CUB được tắt bằng `-DNO_CUB` khi kiểm, nên đoạn CUB chỉ được đối chiếu với mã nguồn CUB (xem Bước 3). `reduce_cpu.c` và `reduce_sim.py` đã chạy thật trên máy sandbox (Intel Xeon 2,80 GHz, 2 luồng). Không có số đo GPU nào trong lab này: mọi số GPU dưới đây là ước lượng, ghi rõ.

### Bước 0 — Môi trường

Giống Bước 0 của Lab 1–2 tuần 11: CUDA Toolkit 12.8 trở lên (12.8 là bản đầu hỗ trợ sm\_120; nên dùng 13.x), driver ≥ 570 (12.8) hoặc ≥ 580 (13.x), kiểm bằng `nvcc --version` và `nvidia-smi`. Tạo thư mục `lab3/`, chép `cuda_check.h` của tuần 11 (macro `CUDA_CHECK` và `CUDA_CHECK_LAUNCH`) vào đó. CUB đi kèm sẵn CUDA Toolkit (thư viện CCCL), không cần cài thêm.

```bash
mkdir -p lab3 && cd lab3
cp ../tuan11/cuda_check.h .          # file cua tuan 11, khong sua
# PC (Linux hoac WSL2)
nvcc -O3 -arch=sm_120 -lineinfo reduce.cu -o reduce
gcc  -O2 -fopenmp reduce_cpu.c -o reduce_cpu
# Windows (x64 Native Tools Command Prompt): nvcc giong tren; phan CPU dung MinGW gcc nhu tuan 11
```

`-lineinfo` không làm chậm kernel; nó giữ số dòng nguồn để trang Source của Nsight Compute chỉ đúng dòng có bank conflict (Bước 5). **Không** thêm `-ffast-math` (hay `--use_fast_math` cho nvcc) trong lab này: cờ đó cho phép trình biên dịch đổi thứ tự phép cộng và xoá bước bù của Kahan.

**Mac M3:** không có CUDA. Chỉ làm Bước 1 và Bước 2. Biên dịch `reduce_cpu.c` bằng lệnh clang + libomp ở Bước 0 Lab 1 tuần 11, đổi tên file:

```bash
OMP="$(brew --prefix libomp)"
clang -O2 -Xpreprocessor -fopenmp -I"$OMP/include" -L"$OMP/lib" -lomp reduce_cpu.c -o reduce_cpu
```

### Bước 1 — Bản CPU: tuần tự, OpenMP, Kahan

Dữ liệu: `x[i]` là số giả ngẫu nhiên trong \[0, 1), tạo bằng một hàm băm của i, nên CPU và GPU có cùng mảng mà không cần file. Mỗi số chỉ có 24 bit nên float biểu diễn đúng tuyệt đối. Tổng đúng khoảng n/2 = 33,5 triệu.

Đáp án là tổng cộng bằng double. Một kết quả **đạt** khi sai số tương đối |s − đáp án| / đáp án ≤ 10⁻⁶. Lý do chọn 10⁻⁶: float có 24 bit, nên ở 33,5 triệu khoảng cách giữa hai số float liền nhau là 2 (từ 2²⁵ = 33.554.432 trở lên là 4), nên chỉ riêng việc làm tròn đã lệch được 1–2, tức sai số cỡ 3–6 × 10⁻⁸; một thuật toán cộng tốt nằm trong khoảng đó. Ngược lại, quên một block 256 phần tử (lỗi hay gặp) làm mất khoảng 128, tức 3,8 × 10⁻⁶, vượt ngưỡng. Ngưỡng này không bắt được lỗi mất một vài phần tử; muốn chắc, chạy thêm `./reduce 22` và các n lẻ.

Ba bản trong `reduce_cpu.c`:

- **Tuần tự float:** một biến `float s`, cộng lần lượt.
- **OpenMP reduction:** `#pragma omp parallel for reduction(+:s)` cho mỗi luồng một tổng riêng, cuối cùng cộng các tổng riêng. Đây chính là ý tưởng "cây" của GPU, chỉ có hai tầng.
- **Kahan:** vẫn là float, nhưng thêm biến `c` giữ phần bị làm tròn mất ở lần cộng trước rồi bù vào lần sau.

```c
// reduce_cpu.c - Lab 3 (phan CPU): tong mot mang float bang 4 cach
// Linux/Windows MinGW: gcc -O2 -fopenmp reduce_cpu.c -o reduce_cpu
// Chay: ./reduce_cpu        (n = 2^26)   |   ./reduce_cpu 22   (n = 2^22)
// KHONG dung -ffast-math: co nay cho phep doi thu tu cong va xoa mat buoc bu cua Kahan
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <omp.h>

// Du lieu giong het reduce.cu: x[i] trong [0, 1), 24 bit nen bieu dien dung bang float
static float gen(uint32_t i) {
    uint32_t h = i * 2654435761u;
    h ^= h >> 16;
    return (float)(h & 0xFFFFFFu) / 16777216.0f;
}

// Ban 1: tuan tu, bien cong float
static float sum_seq(const float *x, long n) {
    float s = 0.0f;
    for (long i = 0; i < n; i++) s += x[i];
    return s;
}

// Ban 1b: tuan tu, bien cong double (dung lam dap an)
static double sum_seq_double(const float *x, long n) {
    double s = 0.0;
    for (long i = 0; i < n; i++) s += x[i];
    return s;
}

// Ban 2: OpenMP reduction: moi luong mot tong rieng, cuoi cung cong cac tong rieng
static float sum_omp(const float *x, long n) {
    float s = 0.0f;
    #pragma omp parallel for reduction(+:s) schedule(static)
    for (long i = 0; i < n; i++) s += x[i];
    return s;
}

// Ban 3: Kahan, van la float nhung giu lai phan bi lam tron mat o moi lan cong
static float sum_kahan(const float *x, long n) {
    float s = 0.0f, c = 0.0f;              // c = phan bu (sai so cua lan cong truoc)
    for (long i = 0; i < n; i++) {
        float y = x[i] - c;
        float t = s + y;                   // s lon, y nho: cac bit thap cua y bi mat
        c = (t - s) - y;                   // (t - s) la phan cua y da vao duoc; tru y ra phan mat
        s = t;
    }
    return s;
}

typedef float (*sumf)(const float *, long);

static int cmp_d(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

// Chay f: 1 lan khoi dong + reps lan do, tra ve trung vi (ms); *out = ket qua lan cuoi
static double median_ms(sumf f, const float *x, long n, int reps, float *out) {
    double t[64];
    *out = f(x, n);                        // khoi dong
    for (int r = 0; r < reps; r++) {
        double t0 = omp_get_wtime();
        *out = f(x, n);
        t[r] = (omp_get_wtime() - t0) * 1e3;
    }
    qsort(t, reps, sizeof(double), cmp_d);
    return t[reps / 2];
}

int main(int argc, char **argv) {
    int  e = (argc > 1) ? atoi(argv[1]) : 26;
    long n = 1L << e;
    const int reps = 11;
    const double tol = 1e-6;               // dung sai tuong doi, giai thich o Buoc 1
    float *x = malloc(n * sizeof(float));
    if (!x) { printf("Khong du RAM\n"); return 1; }
    for (long i = 0; i < n; i++) x[i] = gen((uint32_t)i);

    double ref = sum_seq_double(x, n);
    printf("n = 2^%d = %ld, %d luong OpenMP, dap an (double) = %.3f\n",
           e, n, omp_get_max_threads(), ref);
    printf("%-14s %10s %8s %16s %10s %5s\n", "ban", "ms", "GB/s", "ket qua", "sai so", "dat");

    const char *name[] = {"tuan tu float", "OpenMP float", "Kahan float"};
    sumf fn[] = {sum_seq, sum_omp, sum_kahan};
    for (int k = 0; k < 3; k++) {
        float s;
        double ms  = median_ms(fn[k], x, n, reps, &s);
        double rel = fabs((double)s - ref) / fabs(ref);
        printf("%-14s %10.3f %8.2f %16.3f %10.2e %5s\n", name[k], ms,
               4.0 * n / (ms * 1e-3) / 1e9, (double)s, rel, rel <= tol ? "DAT" : "SAI");
    }
    free(x);
    return 0;
}
```

Kết quả thật trên **máy sandbox** (Intel Xeon 2,80 GHz, 2 luồng, `gcc -O2 -Wall -Wextra -fopenmp`, không cảnh báo). Máy bạn sẽ ra số khác; cột `dat` mới là thứ phải khớp:

```text
n = 2^26 = 67108864, 2 luong OpenMP, dap an (double) = 33554429.967
ban                    ms     GB/s          ket qua     sai so   dat
tuan tu float      85.949     3.12     16777216.000   5.00e-01   SAI
OpenMP float       44.501     6.03     33554428.000   5.86e-08   DAT
Kahan float       340.269     0.79     33554430.000   9.90e-10   DAT
n = 2^22 = 4194304, 2 luong OpenMP, dap an (double) = 2097144.794
ban                    ms     GB/s          ket qua     sai so   dat
tuan tu float       5.530     3.03      2097144.875   3.85e-08   DAT
OpenMP float        2.935     5.72      2097145.000   9.81e-08   DAT
Kahan float        21.305     0.79      2097144.750   2.11e-08   DAT
```

Ba điều đọc ra:

1. **Tuần tự float dừng đúng ở 16.777.216 = 2²⁴ và sai 50%.** Khi tổng đạt 2²⁴, khoảng cách giữa hai float liền nhau là 2, nên cộng thêm một số nhỏ hơn 1 bị làm tròn về chính tổng cũ: mọi phần tử sau đó "biến mất". Với n = 2²² tổng chỉ khoảng 2 triệu, chưa chạm 2²⁴, nên vẫn đạt. Chạy `OMP_NUM_THREADS=1 ./reduce_cpu` thì OpenMP cũng chỉ còn một tổng riêng và cũng ra 16777216 (đã thử trên sandbox). Bản v0 của GPU ở Bước 3 sẽ gặp đúng lỗi này.
2. **Chia thành nhiều tổng riêng vừa nhanh hơn vừa đúng hơn.** Mỗi tổng riêng nhỏ hơn nên ít bị làm tròn. Trên PC khoá học (12 luồng) mỗi tổng riêng chỉ khoảng 2,8 triệu.
3. **Kahan đúng nhất (10⁻⁹) nhưng chậm gấp khoảng 4 lần.** Mỗi vòng có 4 phép float phụ thuộc nhau nối tiếp. Bản tuần tự cũng chỉ đạt 3 GB/s, xa trần RAM: nó bị giới hạn bởi độ trễ phép cộng (lần cộng sau phải chờ lần trước), không phải bởi bộ nhớ. Đây là lý do GPU (và OpenMP) phải chia thành nhiều chuỗi cộng độc lập.

### Bước 2 — Mô phỏng chỉ số bằng python (trước khi viết kernel)

Trước khi lên GPU, kiểm logic trên giấy bằng python: ở mỗi bước của cây, luồng nào làm việc, bao nhiêu warp bị phân nhánh, bao nhiêu luồng của một warp đụng cùng bank. Script cũng cộng float32 đúng **thứ tự** của từng phiên bản (numpy làm tròn từng phép cộng float32 giống GPU), nên bạn biết trước cột `dat` của Bước 4 phải ra gì. Ba cách chọn luồng, block 256 luồng = 8 warp:

- **v1** (interleaved): `if (tid % (2*s) == 0) sm[tid] += sm[tid + s]`, s = 1, 2, 4, …
- **v1b** (interleaved, luồng liên tiếp): `idx = 2*s*tid; if (idx < 256) sm[idx] += sm[idx + s]`. Cùng các cặp cộng với v1, chỉ đổi luồng nào làm. Thêm bản này để có một kernel thật sự có bank conflict cho Bước 5.
- **v2** (sequential addressing): `if (tid < s) sm[tid] += sm[tid + s]`, s = 128, 64, …, 1.

```python
# reduce_sim.py - mo phong logic chi so cua reduce.cu tren CPU (khong can GPU)
# Chay: python3 reduce_sim.py
# (1) dem warp phan nhanh va bank conflict tung buoc cua v1, v1b, v2 (block 256)
# (2) cong float32 dung THU TU cua tung phien ban, so voi dap an double
import numpy as np

B = 256          # luong moi block
WARP = 32

def gen(n):
    i = np.arange(n, dtype=np.uint64)
    h = (i * 2654435761) & 0xFFFFFFFF
    h ^= h >> 16
    return ((h & 0xFFFFFF).astype(np.float32) / np.float32(16777216.0))

# ---------- (1) phan nhanh va bank conflict ----------
def steps(version):
    """Moi buoc cua vong lap cay: tra ve list (stride, {tid: (dia chi doc 1, dia chi doc 2)})"""
    out = []
    if version == "v2":
        s = B // 2
        while s > 0:
            out.append((s, {t: (t, t + s) for t in range(B) if t < s}))
            s //= 2
    else:
        s = 1
        while s < B:
            if version == "v1":      # if (tid % (2*s) == 0) sm[tid] += sm[tid + s]
                act = {t: (t, t + s) for t in range(B) if t % (2 * s) == 0}
            else:                    # v1b: idx = 2*s*tid; if (idx < B) sm[idx] += sm[idx + s]
                act = {t: (2 * s * t, 2 * s * t + s) for t in range(B) if 2 * s * t < B}
            out.append((s, act))
            s *= 2
    return out

def conflict_degree(addrs):
    """so luot phuc vu = so dia chi KHAC NHAU lon nhat roi vao cung mot bank"""
    per_bank = {}
    for a in addrs:
        per_bank.setdefault(a % 32, set()).add(a)
    return max((len(v) for v in per_bank.values()), default=0)

print("(1) block 256 luong = 8 warp; 'phan nhanh' = warp co 0 < so luong lam viec < 32")
for v in ("v1", "v1b", "v2"):
    print(f"--- {v} ---")
    for s, act in steps(v):
        warps_busy = warps_div = 0
        worst = 0
        for w in range(B // WARP):
            lanes = [t for t in range(w * WARP, (w + 1) * WARP) if t in act]
            if not lanes:
                continue
            warps_busy += 1
            if len(lanes) < WARP:
                warps_div += 1
            worst = max(worst, conflict_degree([act[t][0] for t in lanes]))
        print(f"stride {s:3d}: luong lam {len(act):3d}, warp phai chay {warps_busy}, "
              f"warp phan nhanh {warps_div}, bank conflict {worst}-way")

# ---------- (2) thu tu cong float32 ----------
def tree_pass(x, version):
    """mot lan goi kernel v1/v2: moi block 256 phan tu -> 1 tong rieng"""
    g = (len(x) + B - 1) // B
    a = np.zeros(g * B, dtype=np.float32)
    a[:len(x)] = x
    a = a.reshape(g, B)
    if version == "v2":                       # sm[t] += sm[t + s], s = 128, 64, ...
        while a.shape[1] > 1:
            h = a.shape[1] // 2
            a = a[:, :h] + a[:, h:]
    else:                                     # v1 va v1b cong cung cap: (0,1), (0,2), (0,4)...
        while a.shape[1] > 1:
            a = a[:, 0::2] + a[:, 1::2]
    return a[:, 0]

def tree_all(x, version):
    while len(x) > 1:                         # goi lai kernel cho toi khi con 1 so
        x = tree_pass(x, version)
    return x[0]

def warp_sum(v):
    """__shfl_down_sync(0xffffffff, v, off): lan l nhan v[l+off]; lan ngoai bien nhan chinh no"""
    v = v.copy()
    off = 16
    while off > 0:
        src = np.arange(WARP) + off
        src[src >= WARP] = np.arange(WARP)[src >= WARP]
        v = v + v[src]
        off //= 2
    return v[0]

def v3_kernel(x, grid, block):
    T = grid * block
    k = (len(x) + T - 1) // T
    a = np.zeros(k * T, dtype=np.float32)
    a[:len(x)] = x
    a = a.reshape(k, T)
    acc = np.zeros(T, dtype=np.float32)
    for r in range(k):                        # vong grid-stride: luong t cong x[t], x[t+T], ...
        acc = acc + a[r]
    part = np.zeros(grid, dtype=np.float32)
    nw = block // WARP
    for b in range(grid):
        th = acc[b * block:(b + 1) * block]
        ws = np.array([warp_sum(th[w * WARP:(w + 1) * WARP]) for w in range(nw)], dtype=np.float32)
        lane = np.zeros(WARP, dtype=np.float32)
        lane[:nw] = ws                        # warp 0 gom tong cua cac warp
        part[b] = warp_sum(lane)
    return part

# kiem warp_sum bang so nguyen nho (cong khong lam tron)
r = np.random.default_rng(0).integers(0, 100, WARP).astype(np.float32)
assert warp_sum(r) == r.sum(), "warp_sum sai"
print("\n(2) warp_sum cua 32 so nguyen ngau nhien khop tong dung: OK")

tol = 1e-6
for e in (22, 26):
    n = 1 << e
    x = gen(n)
    ref = x.astype(np.float64).sum()
    print(f"n = 2^{e}: dap an double = {ref:.3f}")
    s0 = np.add.accumulate(x)[-1]            # v0: moi luong atomicAdd vao 1 bien float, coi nhu cong noi tiep
    s0r = np.add.accumulate(x[::-1])[-1]     # thu tu nguoc lai, de thay ket qua khong phu thuoc thu tu
    res = {"v0 (noi tiep)": s0, "v0 (thu tu nguoc)": s0r,
           "v1/v1b": tree_all(x, "v1"), "v2": tree_all(x, "v2")}
    grid = 30 * 6                            # 30 SM x 6 block 256 luong (1536 luong/SM)
    p = v3_kernel(x, grid, 256)
    res["v3 (180 x 256, roi 1 x 1024)"] = v3_kernel(p, 1, 1024)[0]
    for k, v in res.items():
        rel = abs(float(v) - ref) / ref
        print(f"  {k:30s} {float(v):16.3f}  sai so {rel:.2e}  {'DAT' if rel <= tol else 'SAI'}")
```

Kết quả thật (python 3, numpy 2.5, khoảng 4 giây):

```text
(1) block 256 luong = 8 warp; 'phan nhanh' = warp co 0 < so luong lam viec < 32
--- v1 ---
stride   1: luong lam 128, warp phai chay 8, warp phan nhanh 8, bank conflict 1-way
stride   2: luong lam  64, warp phai chay 8, warp phan nhanh 8, bank conflict 1-way
stride   4: luong lam  32, warp phai chay 8, warp phan nhanh 8, bank conflict 1-way
stride   8: luong lam  16, warp phai chay 8, warp phan nhanh 8, bank conflict 1-way
stride  16: luong lam   8, warp phai chay 8, warp phan nhanh 8, bank conflict 1-way
stride  32: luong lam   4, warp phai chay 4, warp phan nhanh 4, bank conflict 1-way
stride  64: luong lam   2, warp phai chay 2, warp phan nhanh 2, bank conflict 1-way
stride 128: luong lam   1, warp phai chay 1, warp phan nhanh 1, bank conflict 1-way
--- v1b ---
stride   1: luong lam 128, warp phai chay 4, warp phan nhanh 0, bank conflict 2-way
stride   2: luong lam  64, warp phai chay 2, warp phan nhanh 0, bank conflict 4-way
stride   4: luong lam  32, warp phai chay 1, warp phan nhanh 0, bank conflict 8-way
stride   8: luong lam  16, warp phai chay 1, warp phan nhanh 1, bank conflict 8-way
stride  16: luong lam   8, warp phai chay 1, warp phan nhanh 1, bank conflict 8-way
stride  32: luong lam   4, warp phai chay 1, warp phan nhanh 1, bank conflict 4-way
stride  64: luong lam   2, warp phai chay 1, warp phan nhanh 1, bank conflict 2-way
stride 128: luong lam   1, warp phai chay 1, warp phan nhanh 1, bank conflict 1-way
--- v2 ---
stride 128: luong lam 128, warp phai chay 4, warp phan nhanh 0, bank conflict 1-way
stride  64: luong lam  64, warp phai chay 2, warp phan nhanh 0, bank conflict 1-way
stride  32: luong lam  32, warp phai chay 1, warp phan nhanh 0, bank conflict 1-way
stride  16: luong lam  16, warp phai chay 1, warp phan nhanh 1, bank conflict 1-way
stride   8: luong lam   8, warp phai chay 1, warp phan nhanh 1, bank conflict 1-way
stride   4: luong lam   4, warp phai chay 1, warp phan nhanh 1, bank conflict 1-way
stride   2: luong lam   2, warp phai chay 1, warp phan nhanh 1, bank conflict 1-way
stride   1: luong lam   1, warp phai chay 1, warp phan nhanh 1, bank conflict 1-way

(2) warp_sum cua 32 so nguyen ngau nhien khop tong dung: OK
n = 2^22: dap an double = 2097144.794
  v0 (noi tiep)                       2097144.875  sai so 3.85e-08  DAT
  v0 (thu tu nguoc)                   2097144.750  sai so 2.11e-08  DAT
  v1/v1b                              2097144.750  sai so 2.11e-08  DAT
  v2                                  2097144.875  sai so 3.85e-08  DAT
  v3 (180 x 256, roi 1 x 1024)        2097144.875  sai so 3.85e-08  DAT
n = 2^26: dap an double = 33554429.967
  v0 (noi tiep)                      16777216.000  sai so 5.00e-01  SAI
  v0 (thu tu nguoc)                  16777216.000  sai so 5.00e-01  SAI
  v1/v1b                             33554432.000  sai so 6.06e-08  DAT
  v2                                 33554432.000  sai so 6.06e-08  DAT
  v3 (180 x 256, roi 1 x 1024)       33554428.000  sai so 5.86e-08  DAT
```

Cách đọc:

1. **v1 phân nhánh ở mọi bước.** Ở stride 1, cả 8 warp phải chạy dù chỉ nửa số luồng làm việc. Ở stride 16, 8 warp vẫn phải chạy để phục vụ 8 luồng. Không có bank conflict, vì các luồng làm việc của một warp luôn nằm trong 32 ô liền nhau.
2. **v1b hết phân nhánh ở 3 bước đầu, nhưng đổi lại conflict tới 8-way.** Ở stride 4, luồng t đọc ô 8t, nên 32 luồng chỉ dùng các bank 0, 8, 16, 24: mỗi bank phải phục vụ 8 lượt.
3. **v2 không conflict, và chỉ phân nhánh khi s < 32** (5 bước cuối, mỗi bước một warp). Tổng số lượt warp phải chạy: v1 = 47, v1b = 12, v2 = 12; cộng từ cột "warp phai chay".
4. **v0 sai với n = 2²⁶, ở mọi thứ tự.** atomicAdd xếp các phép cộng nối tiếp vào một biến float, theo thứ tự không đoán trước được. Nhưng mọi số đều nhỏ hơn 1, nên khi biến chạm 2²⁴ thì nó đứng yên, bất kể thứ tự: v0 trên GPU thật cũng phải in 16777216.000. Cây cộng các số cùng cỡ với nhau nên sai số chỉ 6 × 10⁻⁸.
5. **warp\_sum đúng.** Ở mỗi bước, luồng l nhận giá trị của luồng l + off. Các luồng cao (l + off ≥ 32) nhận lại giá trị của chính mình và cộng thành rác, nhưng chỉ luồng 0 được dùng. Script dùng 180 block × 256 luồng, tức 6 block/SM × 30 SM; số thật do `cudaOccupancyMaxActiveBlocksPerMultiprocessor` trả về ở Bước 3 và có thể khác, nhưng sai số vẫn cùng cỡ.

### Bước 3 — Bản GPU: reduce.cu

File này là bản riêng của lab, đặt trong `lab3/`; tên kernel (`reduce_v0`…`reduce_v3`) khác với file reduce\_demo.cu của Bài giảng 2. Các phần của file:

- **v0:** mỗi luồng `atomicAdd(out, in[i])` vào một ô. Trước mỗi lần chạy phải xoá ô về 0 (`cudaMemsetAsync` 4 byte, nằm trong phần đo, rất nhỏ so với v0).
- **v1, v1b, v2:** mỗi block 256 luồng đọc 256 phần tử vào shared, cộng theo cây, ghi một tổng riêng. Hàm `run_tree` gọi lại cùng kernel trên mảng tổng riêng cho tới khi còn 1 số: 2²⁶ → 262.144 → 1.024 → 4 → 1, tức 4 lần gọi.
- **v3:** số block vừa đủ lấp đầy GPU (số SM × số block sống được trên mỗi SM, hỏi bằng `cudaOccupancyMaxActiveBlocksPerMultiprocessor` như mục 5 Bài giảng 1). Mỗi luồng cộng nhiều phần tử bằng vòng grid-stride (đọc coalesced), rồi `warp_sum` dùng `__shfl_down_sync` cộng 32 giá trị của một warp ngay trong thanh ghi; shared chỉ còn giữ 8 tổng của 8 warp. Lần gọi thứ hai, 1 block 1.024 luồng, cộng các tổng riêng.
- **CUB (tuỳ chọn):** `cub::DeviceReduce::Sum`, bản thư viện của NVIDIA, làm mốc "tốt nhất có thể có". Chữ ký và cách gọi hai lần lấy từ [mã nguồn `cub/device/device_reduce.cuh` của NVIDIA/cccl](https://github.com/NVIDIA/cccl/blob/main/cub/cub/device/device_reduce.cuh) (bản clone ngày 27/10/2026): `Sum(void* d_temp_storage, size_t& temp_storage_bytes, InputIteratorT d_in, OutputIteratorT d_out, NumItemsT num_items, cudaStream_t stream = nullptr)`. Lần gọi đầu với `d_temp_storage = nullptr` chỉ trả về số byte bộ nhớ tạm cần cấp; lần thứ hai mới cộng. Tài liệu trong file ghi CUB cho kết quả giống nhau giữa các lần chạy trên cùng GPU ("run-to-run determinism"), nhưng có thể khác giữa hai GPU khác compute capability.

Cách đo: mỗi phiên bản chạy 3 lần khởi động rồi 21 lần đo (v0 chậm nên 1 + 5 lần). Mỗi lần đo có cặp event riêng: `cudaEventRecord(a)`, chạy mọi lần gọi kernel của phiên bản đó, `cudaEventRecord(b)`, `cudaEventSynchronize(b)`. Lấy **trung vị** chứ không lấy trung bình, để một lần bị hệ điều hành chen ngang không kéo lệch số. Băng thông hiệu dụng = N × 4 / t, chỉ tính lần đọc mảng vào (các lần gọi sau chỉ đọc vài MB tổng riêng, vẫn nằm trong t). Dữ liệu chép lên GPU một lần trước khi đo; lần chép đó cũng được đo bằng hai event để bạn so với thời gian kernel, giống cách tách đoạn của Lab 2 tuần 11.

```cpp
// reduce.cu - Lab 3: tong mot mang float tren GPU, 4 phien ban (+ v1b, + CUB de so)
// Bien dich: nvcc -O3 -arch=sm_120 -lineinfo reduce.cu -o reduce
// Chay:      ./reduce          (n = 2^26 = 64 Mi float = 256 MiB)
//            ./reduce 22       (n = 2^22)
// Khong co CUB (hiem): them -DNO_CUB
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include "cuda_check.h"
#ifndef NO_CUB
#include <cub/cub.cuh>
#endif

#define BLOCK 256            // v1, v1b, v2 can BLOCK la luy thua cua 2

// Du lieu giong het reduce_cpu.c: x[i] trong [0, 1)
static float gen(uint32_t i) {
    uint32_t h = i * 2654435761u;
    h ^= h >> 16;
    return (float)(h & 0xFFFFFFu) / 16777216.0f;
}

// ---------- v0: moi luong atomicAdd thang vao MOT bien float trong VRAM ----------
__global__ void reduce_v0(const float* __restrict__ in, float* out, size_t n) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (i < n) atomicAdd(out, in[i]);
}

// ---------- v1: cay interleaved trong shared, chon luong bang tid % (2*s) ----------
// Luong lam viec nam rai rac trong moi warp -> warp divergence
__global__ void reduce_v1(const float* __restrict__ in, float* out, size_t n) {
    __shared__ float sm[BLOCK];
    unsigned tid = threadIdx.x;
    size_t i = blockIdx.x * (size_t)blockDim.x + tid;
    sm[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned s = 1; s < blockDim.x; s *= 2) {
        if (tid % (2 * s) == 0) sm[tid] += sm[tid + s];
        __syncthreads();                       // ngoai if: moi luong deu phai toi day
    }
    if (tid == 0) out[blockIdx.x] = sm[0];
}

// ---------- v1b: van interleaved, nhung dung luong lien tiep (idx = 2*s*tid) ----------
// Het divergence o cac buoc dau, doi lai bank conflict (dia chi cach nhau 2*s)
__global__ void reduce_v1b(const float* __restrict__ in, float* out, size_t n) {
    __shared__ float sm[BLOCK];
    unsigned tid = threadIdx.x;
    size_t i = blockIdx.x * (size_t)blockDim.x + tid;
    sm[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned s = 1; s < blockDim.x; s *= 2) {
        unsigned idx = 2 * s * tid;
        if (idx < blockDim.x) sm[idx] += sm[idx + s];
        __syncthreads();
    }
    if (tid == 0) out[blockIdx.x] = sm[0];
}

// ---------- v2: sequential addressing, s = 128, 64, ..., 1 ----------
// Luong 0..s-1 lam viec: lien tiep (it divergence), dia chi lien tiep (khong bank conflict)
__global__ void reduce_v2(const float* __restrict__ in, float* out, size_t n) {
    __shared__ float sm[BLOCK];
    unsigned tid = threadIdx.x;
    size_t i = blockIdx.x * (size_t)blockDim.x + tid;
    sm[tid] = (i < n) ? in[i] : 0.0f;
    __syncthreads();
    for (unsigned s = blockDim.x / 2; s > 0; s >>= 1) {
        if (tid < s) sm[tid] += sm[tid + s];
        __syncthreads();
    }
    if (tid == 0) out[blockIdx.x] = sm[0];
}

// ---------- v3: grid-stride + warp shuffle ----------
// Cong 32 gia tri cua mot warp bang thanh ghi, khong qua shared, khong __syncthreads
__device__ __forceinline__ float warp_sum(float v) {
    for (int off = 16; off > 0; off >>= 1)
        v += __shfl_down_sync(0xffffffffu, v, off);   // lan l nhan v cua lan l + off
    return v;                                          // chi lan 0 giu tong dung
}

__global__ void reduce_v3(const float* __restrict__ in, float* out, size_t n) {
    __shared__ float warp_part[32];                    // toi da 1024 / 32 = 32 warp
    float sum = 0.0f;
    size_t stride = (size_t)gridDim.x * blockDim.x;
    for (size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x; i < n; i += stride)
        sum += in[i];                                  // doc coalesced, moi luong nhieu phan tu
    sum = warp_sum(sum);
    unsigned lane = threadIdx.x & 31, wid = threadIdx.x >> 5;
    if (lane == 0) warp_part[wid] = sum;
    __syncthreads();
    if (wid == 0) {                                    // warp 0 cong tong cua cac warp
        unsigned nw = blockDim.x >> 5;
        sum = (lane < nw) ? warp_part[lane] : 0.0f;
        sum = warp_sum(sum);
        if (lane == 0) out[blockIdx.x] = sum;
    }
}

typedef void (*tree_kernel)(const float*, float*, size_t);

// v1, v1b, v2: goi lai cung kernel tren mang tong rieng cho toi khi con 1 so.
// Lan 1: 2^26 -> 262.144 tong; lan 2 -> 1.024; lan 3 -> 4; lan 4 -> 1.
static const float* run_tree(tree_kernel k, const float* d_in, size_t n, float* d_a, float* d_b) {
    const float* src = d_in;
    float* dst = d_a;
    while (n > 1) {
        size_t g = (n + BLOCK - 1) / BLOCK;
        k<<<(unsigned)g, BLOCK>>>(src, dst, n);
        CUDA_CHECK_LAUNCH();
        src = dst;
        dst = (dst == d_a) ? d_b : d_a;
        n = g;
    }
    return src;                                        // con tro toi o chua tong
}

// Trung vi thoi gian (ms) cua 'reps' lan chay f, sau 'warm' lan khoi dong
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

static void report(const char* name, float ms, const float* d_res, size_t n, double ref, double tol) {
    float s;
    CUDA_CHECK(cudaMemcpy(&s, d_res, sizeof(float), cudaMemcpyDeviceToHost));
    double rel = fabs((double)s - ref) / fabs(ref);
    double gbs = 4.0 * n / (ms * 1e-3) / 1e9;          // bang thong hieu dung = N x 4 / t
    printf("%-28s %9.3f %8.1f %6.1f%% %16.3f %10.2e %5s\n", name, ms, gbs,
           100.0 * gbs / 448.0, (double)s, rel, rel <= tol ? "DAT" : "SAI");
}

int main(int argc, char** argv) {
    int e = (argc > 1) ? atoi(argv[1]) : 26;
    const size_t n = (size_t)1 << e;
    const size_t bytes = n * sizeof(float);
    const int WARM = 3, REPS = 21;
    const double tol = 1e-6;

    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    printf("GPU: %s, %d SM, n = 2^%d = %zu (%.0f MiB)\n", p.name, p.multiProcessorCount,
           e, n, bytes / 1048576.0);

    // Host: du lieu va dap an cong bang double
    std::vector<float> h(n);
    double ref = 0.0;
    for (size_t i = 0; i < n; i++) { h[i] = gen((uint32_t)i); ref += h[i]; }
    printf("dap an CPU (double) = %.3f\n", ref);

    float *d_in, *d_a, *d_b;
    size_t parts = (n + BLOCK - 1) / BLOCK;            // so tong rieng nhieu nhat (lan 1 cua v1/v2)
    CUDA_CHECK(cudaMalloc((void**)&d_in, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_a, parts * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_b, parts * sizeof(float)));

    // Chep len 1 lan va do bang 2 event, de so voi thoi gian kernel ben duoi
    cudaEvent_t c0, c1;
    CUDA_CHECK(cudaEventCreate(&c0)); CUDA_CHECK(cudaEventCreate(&c1));
    CUDA_CHECK(cudaEventRecord(c0));
    CUDA_CHECK(cudaMemcpy(d_in, h.data(), bytes, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaEventRecord(c1));
    CUDA_CHECK(cudaEventSynchronize(c1));
    float ms_h2d; CUDA_CHECK(cudaEventElapsedTime(&ms_h2d, c0, c1));
    printf("H2D (pageable, 1 lan): %.3f ms = %.2f GB/s\n\n", ms_h2d, bytes / (ms_h2d * 1e-3) / 1e9);

    printf("%-28s %9s %8s %7s %16s %10s %5s\n", "phien ban", "ms", "GB/s", "%448", "ket qua", "sai so", "dat");

    // v0: xoa bien tong ve 0 roi atomicAdd (cudaMemsetAsync 4 byte nam trong phan do, rat nho)
    float ms = median_ms([&] {
        CUDA_CHECK(cudaMemsetAsync(d_a, 0, sizeof(float)));
        reduce_v0<<<(unsigned)parts, BLOCK>>>(d_in, d_a, n);
        CUDA_CHECK_LAUNCH();
    }, 1, 5);                                          // v0 cham: it lan hon
    report("v0 atomicAdd", ms, d_a, n, ref, tol);

    const char* names[] = {"v1 interleaved (tid % 2s)", "v1b interleaved (2*s*tid)", "v2 sequential addressing"};
    tree_kernel ks[] = {reduce_v1, reduce_v1b, reduce_v2};
    for (int k = 0; k < 3; k++) {
        const float* res = nullptr;
        ms = median_ms([&] { res = run_tree(ks[k], d_in, n, d_a, d_b); }, WARM, REPS);
        report(names[k], ms, res, n, ref, tol);
    }

    // v3: so block = so SM x so block 256 luong song duoc tren moi SM (Bai giang 1, muc 5)
    int occ = 0;
    CUDA_CHECK(cudaOccupancyMaxActiveBlocksPerMultiprocessor(&occ, reduce_v3, BLOCK, 0));
    int grid3 = p.multiProcessorCount * occ;
    printf("(v3: %d block/SM x %d SM = %d block)\n", occ, p.multiProcessorCount, grid3);
    ms = median_ms([&] {
        reduce_v3<<<grid3, BLOCK>>>(d_in, d_a, n);     // lan 1: n -> grid3 tong rieng
        CUDA_CHECK_LAUNCH();
        reduce_v3<<<1, 1024>>>(d_a, d_b, grid3);       // lan 2: grid3 -> 1
        CUDA_CHECK_LAUNCH();
    }, WARM, REPS);
    report("v3 grid-stride + shuffle", ms, d_b, n, ref, tol);

#ifndef NO_CUB
    // CUB: lan goi 1 (d_temp = nullptr) chi hoi can bao nhieu byte bo nho tam
    void* d_temp = nullptr;
    size_t temp_bytes = 0;
    CUDA_CHECK(cub::DeviceReduce::Sum(d_temp, temp_bytes, d_in, d_b, (int)n));
    CUDA_CHECK(cudaMalloc(&d_temp, temp_bytes));
    ms = median_ms([&] {
        CUDA_CHECK(cub::DeviceReduce::Sum(d_temp, temp_bytes, d_in, d_b, (int)n));
    }, WARM, REPS);
    report("cub::DeviceReduce::Sum", ms, d_b, n, ref, tol);
    CUDA_CHECK(cudaFree(d_temp));
#endif

    CUDA_CHECK(cudaEventDestroy(c0)); CUDA_CHECK(cudaEventDestroy(c1));
    CUDA_CHECK(cudaFree(d_in)); CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b));
    return 0;
}
```

Biên dịch bằng lệnh ở Bước 0 rồi chạy `./reduce` (Windows: `reduce.exe`). Chương trình cần khoảng 256 MiB RAM và 260 MiB VRAM. Trạng thái kiểm code: **chưa biên dịch bằng nvcc**; đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall -Wextra` và `--cuda-device-only -fsyntax-only` (clang 18, header giả, `-DNO_CUB`), không lỗi, không cảnh báo. Hai dòng `cub::DeviceReduce::Sum` chưa được trình biên dịch nào kiểm; nếu nvcc báo lỗi ở đó, biên dịch lại với `-DNO_CUB` để làm tiếp phần còn lại.

Bạn phải đoán trước được hai điều, nhờ Bước 1–2: dòng v0 in `16777216.000` và `SAI` (atomicAdd vẫn đúng về đồng bộ, không mất phép cộng nào; cái sai là biến float đứng yên ở 2²⁴), còn mọi dòng còn lại in `DAT`. Chạy thêm `./reduce 22`: lần này v0 cũng phải `DAT`.

### Bước 4 — Điền bảng kết quả

Chép số từ `./reduce` và `./reduce_cpu` (cả hai với n = 2²⁶) vào bảng. Ba cột ncu điền sau Bước 5. Trần thời gian để so: đọc 268.435.456 byte ở 448 GB/s mất ít nhất 0,599 ms; không dòng GPU nào được nhanh hơn số này, nhanh hơn là đo sai.

| Phiên bản | ms | GB/s | % của 448 | Kết quả | Đạt | ncu: DRAM % | ncu: luồng/lệnh | ncu: bank conflict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v0 atomicAdd | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| v1 interleaved | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| v1b interleaved, luồng liên tiếp | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| v2 sequential addressing | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| v3 grid-stride + shuffle | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| CUB (tuỳ chọn) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |  |  |  |
| CPU tuần tự float | \_\_\_ | \_\_\_ |  | \_\_\_ | \_\_\_ |  |  |  |
| CPU OpenMP float (12 luồng) | \_\_\_ | \_\_\_ |  | \_\_\_ | \_\_\_ |  |  |  |
| CPU Kahan float | \_\_\_ | \_\_\_ |  | \_\_\_ | \_\_\_ |  |  |  |
| H2D 256 MiB (dòng đầu của `./reduce`) | \_\_\_ | \_\_\_ |  |  |  |  |  |  |

Trả lời bằng số trong bảng:

1. v3 nhanh hơn v2 bao nhiêu lần? Hai thứ v3 bỏ đi so với v2 là gì (gợi ý: số lần gọi kernel, số lần `__syncthreads`, số luồng ngồi chơi ở bước đầu)?
2. v3 đạt \_\_\_% của 448 GB/s. So với dòng "Kernel copy (float4)" của Lab 1 tuần 11: nếu v3 thấp hơn kernel copy nhiều, vì sao (gợi ý: v3 đọc từng float, kernel copy đọc float4; xem Bài 3 tuần 11 về số byte đang bay)?
3. GPU (v3) nhanh hơn CPU OpenMP bao nhiêu lần nếu dữ liệu đã nằm sẵn trên GPU? Còn nếu phải tính cả dòng H2D? Kết luận giống hay khác Lab 2 tuần 11?
4. với `./reduce 22` thì v0 đạt nhưng với `./reduce` thì sai. Nếu đổi kiểu ô tổng của v0 sang `double` (`atomicAdd(double*, double)` có sẵn), điều gì xảy ra với cột Đạt, và cột ms có khá lên không?

### Bước 5 — Nhìn vào bên trong bằng ncu

Nsight Compute (`ncu`, có sẵn trong CUDA Toolkit, mục 7 Bài giảng 1) đếm ba thứ Bước 2 đã dự đoán:

| Điều cần xem | Metric | Nguồn tên metric | Dự đoán từ Bước 2 |
| --- | --- | --- | --- |
| Băng thông DRAM | `dram__throughput.avg.pct_of_peak_sustained_elapsed`, `dram__bytes_read.sum` | bảng mục 7 Bài giảng 1 | v3 cao nhất; `dram__bytes_read.sum` cỡ 268 MB ở lần gọi đầu của mọi bản |
| Warp divergence | `smsp__thread_inst_executed_per_inst_executed.ratio` (số luồng hoạt động trung bình mỗi lệnh; 32 là không phân nhánh) | [tài liệu Nsight Compute CLI](https://docs.nvidia.com/nsight-compute/pdf/NsightComputeCli.pdf), bảng đổi metric từ nvprof: bản thay cho `warp_execution_efficiency` (xem thêm [diễn đàn NVIDIA](https://forums.developer.nvidia.com/t/warp-efficiency/164858)); vẫn **kiểm bằng `ncu --query-metrics`** | v1 thấp nhất; v1b, v2 cao hơn v1; v3 gần 32 |
| Bank conflict | `l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_ld.sum`, `..._op_st.sum` | [tài liệu Nsight Compute CLI](https://docs.nvidia.com/nsight-compute/pdf/NsightComputeCli.pdf), bảng đổi event từ nvprof: bản thay cho `shared_ld_bank_conflict`, `shared_st_bank_conflict` (xem thêm [diễn đàn NVIDIA](https://forums.developer.nvidia.com/t/shared-memory-bank-conflicts-and-nsight-metric/115731/12)); vẫn **kiểm bằng `ncu --query-metrics`** | v1b lớn hơn hẳn v1, v2, v3 |

Lưu ý về cột bank conflict: trong chính luồng diễn đàn trên, nhân viên NVIDIA xác nhận bộ đếm này có thể cao hơn số conflict thật vì nó "also counts certain types of stalled cycles", và khuyên xem trang Source: cột "Memory L1 Transactions Shared" lớn hơn cột "Ideal" bao nhiêu thì có bấy nhiêu giao dịch thừa. Vì vậy chỉ so **tương đối** giữa các bản, đừng đòi số tuyệt đối khớp với python. Bài viết đó từ năm 2020; trên ncu đời mới tên và cách đếm có thể đã đổi.

```bash
# 0) Kiem ten metric tren may ban (ten nao khong co thi sua lenh 1 cho dung)
ncu --query-metrics | grep -i -E "dram__throughput|dram__bytes_read|thread_inst_executed_per_inst|bank_conflicts"

# 1) Moi kernel 1 lan goi dau tien (lan doc 256 MiB), 5 metric, xuat CSV
M=dram__throughput.avg.pct_of_peak_sustained_elapsed,dram__bytes_read.sum,\
smsp__thread_inst_executed_per_inst_executed.ratio,\
l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_ld.sum,\
l1tex__data_bank_conflicts_pipe_lsu_mem_shared_op_st.sum
for k in reduce_v0 reduce_v1 reduce_v1b reduce_v2 reduce_v3; do
    ncu --kernel-name $k --launch-count 1 --metrics $M --csv ./reduce > ncu_$k.csv
done

# 2) Xem bank conflict theo tung dong nguon cua v1b (can -lineinfo o Buoc 0)
ncu --set full -o v1b_report --kernel-name reduce_v1b --launch-count 1 ./reduce
# mo v1b_report.ncu-rep bang ncu-ui, trang Source, chon cot "Memory L1 Transactions Shared"
```

`--kernel-name`, `--launch-count`, `--metrics`, `--csv`, `--set full` là các cờ đã dùng ở mục 7 Bài giảng 1. Mỗi lần chạy ncu vẫn chạy cả chương trình nhưng chỉ đo kernel được chọn, nên các dòng ms mà `./reduce` in ra trong lúc chạy ncu không dùng được. ncu chạy lại kernel nhiều lần để đếm đủ metric, nên v0 có thể mất vài chục giây. Nếu ncu báo không có quyền đọc bộ đếm, xem mục 7 Bài giảng 1.

Điền ba cột ncu vào bảng Bước 4 và trả lời: cột luồng/lệnh có xếp v1 < v2 như python dự đoán không? Cột bank conflict có cho v1b vượt hẳn hai bản còn lại không? Nếu v1b có conflict mà vẫn nhanh hơn v1, điều đó nói gì về chi phí của divergence so với conflict trong kernel này?

### Kết quả kỳ vọng

Cột Kết quả và Đạt là chắc chắn, vì python đã cộng đúng thứ tự của từng bản. Mọi con số thời gian và băng thông GPU dưới đây là **ước lượng, chưa đo** trên Ryzen 5 4600G + RTX 5060.

| Phiên bản | Kết quả (n = 2²⁶) | Đạt | Thời gian, băng thông (ước lượng) |
| --- | --- | --- | --- |
| v0 atomicAdd | 16777216.000 | SAI | chậm nhất. Nếu L2 xử lý một atomic mỗi chu kỳ ở 2,5 GHz (giả định của mục 2 Bài giảng 2), 2²⁶ lần mất cỡ 27 ms, dưới 3% của 448 GB/s |
| v1 interleaved | gần 33554432 | ĐẠT | chậm hơn v2; phép `%` và 47 lượt warp, so với 12 của v2 |
| v1b | gần 33554432 | ĐẠT | giữa v1 và v2 |
| v2 sequential | gần 33554432 | ĐẠT | nhanh hơn v1, chậm hơn v3 rõ rệt; 4 lần gọi kernel, nửa số luồng ngồi chơi ngay bước đầu |
| v3 grid-stride + shuffle | gần 33554432 | ĐẠT | khoảng 70–90% của 448 GB/s, tức 314–403 GB/s, 0,67–0,85 ms (ước lượng; cùng cỡ với mức 340–400 GB/s Lab 1 tuần 11 kỳ vọng cho kernel copy) |
| CUB | gần 33554432 | ĐẠT | ngang hoặc nhanh hơn v3 một chút |
| CPU OpenMP (12 luồng) | gần 33554430 | ĐẠT | 20–30 GB/s (mức RAM Lab 2 tuần 11 kỳ vọng), tức 9–13 ms |
| H2D 256 MiB, pageable |  |  | ít nhất 34 ms (trần PCIe 3.0 x8 là 7,88 GB/s), gấp khoảng 40–50 lần kernel v3 |

"Gần 33554432" nghĩa là sai số tương đối cỡ 10⁻⁷ trở xuống. Hai GPU khác nhau, hay số block của v3 khác 180, có thể lệch vài đơn vị ở chữ số cuối; điều đó bình thường. Hình dạng cần thấy: v0 vừa sai vừa chậm; cây đúng nhưng còn xa trần; v3 và CUB chạm gần trần băng thông. Và giống tuần 11: nếu phải chép dữ liệu lên chỉ để cộng một lần, CPU thắng.

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| `CUDA loi ... no kernel image is available for execution on the device` | thiếu hoặc sai `-arch=sm_120` | biên dịch lại đúng lệnh Bước 0; kiểm `nvcc --version` ≥ 12.8 |
| `cuda_check.h: No such file or directory` | chưa chép file của tuần 11 | chép vào `lab3/` cạnh `reduce.cu` |
| nvcc báo lỗi ở dòng `cub::DeviceReduce::Sum` | phiên bản CCCL khác, hoặc `#include <cub/cub.cuh>` không tìm thấy | thêm `-DNO_CUB` để làm tiếp; đối chiếu chữ ký `Sum` trong `include/cub/device/device_reduce.cuh` của toolkit trên máy |
| v0 in 16777216.000, SAI | đúng như dự đoán: ô tổng float đứng yên ở 2²⁴ | không phải lỗi code; chạy `./reduce 22` để thấy v0 đạt |
| v1, v1b hoặc v2 SAI, lệch cỡ 10⁻⁶ đến 10⁻² | thiếu `(i < n) ? in[i] : 0.0f`, đặt `__syncthreads()` bên trong `if`, hoặc `run_tree` quên cập nhật `n = g` | so với code mẫu; thử `./reduce 22` và một n không chia hết cho 256 |
| Chương trình treo ở v1/v2 | `__syncthreads()` trong nhánh mà chỉ một số luồng đi vào | đưa `__syncthreads()` ra ngoài `if`, đúng như code mẫu |
| v3 SAI, kết quả nhỏ hơn nhiều | chỉ lấy tổng của warp 0, hoặc quên lần gọi thứ hai `<<<1, 1024>>>` | kiểm dòng `warp_part[wid] = sum` và lần gọi thứ hai |
| Một dòng GPU nhanh hơn 0,599 ms (vượt 448 GB/s) | đo sai: thiếu `cudaEventSynchronize(b)`, hoặc kernel không chạy (xem cột Đạt) | dùng đúng `median_ms` của file; kiểm lỗi bằng `CUDA_CHECK_LAUNCH()` |
| CPU tuần tự nhanh bất thường và Kahan sai | biên dịch có `-ffast-math` hoặc `-Ofast` | bỏ cờ đó, biên dịch lại đúng lệnh Bước 0 |
| `ncu`: `ERR_NVGPUCTRPERM` hoặc không có quyền đọc bộ đếm | driver chặn profiling với người dùng thường | xem mục 7 Bài giảng 1 |
| `ncu`: metric không tồn tại | tên metric khác trên bản ncu của bạn | tìm tên đúng bằng lệnh 0 của Bước 5 rồi sửa biến `M` |
| `ncu --kernel-name reduce_v1` đo nhầm sang `reduce_v1b` | dùng regex:reduce\_v1 (khớp cả reduce\_v1b); tên viết thường, không có regex:, là so khớp chính xác | kiểm tên kernel in ở đầu mỗi báo cáo; xem `ncu --help` mục `--kernel-name` |
| Mac: `omp.h file not found` | thiếu đường dẫn libomp | dùng đúng lệnh clang có `-I"$OMP/include" -L"$OMP/lib"` ở Bước 0 |

### Tiêu chí đạt

| Tiêu chí | Đạt khi |
| --- | --- |
| Các bản đúng | v1, v1b, v2, v3 (và CUB nếu làm) in `DAT` với n = 2²⁶ và 2²²; Mac: ba dòng `reduce_cpu` khớp Bước 1 |
| Hiểu lỗi float | Giải thích được vì sao v0 và CPU tuần tự cùng ra đúng 16777216, và vì sao Kahan hay cây thì không |
| Đo đúng cách | Bảng Bước 4 có trung vị từ số tự đo, không dòng GPU nào dưới 0,599 ms, và ghi rõ dòng nào không tính H2D |
| Băng thông | v3 (hoặc CUB) đạt từ 60% của 448 GB/s trở lên; nếu thấp hơn, nêu được nguyên nhân bằng số ncu |
| Đọc ncu | Ba cột ncu đã điền; chỉ ra được bản nào divergence nhiều nhất, bản nào bank conflict nhiều nhất, và có khớp dự đoán python không |
| Hiểu kết luận | Trả lời được 4 câu ở Bước 4 bằng số của mình |

## Bài tập có lời giải

Mười hai bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–9 Vừa, Bài 10–12 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mỗi lời giải kết thúc bằng một câu **Khác CPU ở đâu**.

Trạng thái code: mọi file python đã chạy thật (python 3, chỉ dùng thư viện chuẩn) và mọi file C đã biên dịch bằng gcc 13.3 rồi chạy thật trên máy sandbox; chúng chỉ làm số học hoặc mô phỏng, nên in ra đúng các số này trên máy bạn. File CUDA **chưa biên dịch bằng nvcc** (sandbox không có GPU, không có nvcc); cả phần host lẫn phần device đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall -Wextra` và `--cuda-device-only` (clang 18) với một header giả khai báo các hàm CUDA Runtime, `__syncthreads`, `__shfl_down_sync`, `__shfl_xor_sync`, `atomicAdd`. Clang 18 chưa biết `sm_120`, nên phía device được kiểm với `--cuda-gpu-arch=sm_90`; trên PC vẫn biên dịch bằng `-arch=sm_120`.

Số chuẩn dùng trong mọi bài, lấy từ hai bài giảng và Lab 3. RTX 5060: 30 SM; mỗi SM tối đa 48 warp (1.536 luồng), 32 block, 65.536 thanh ghi, 100 KB shared (99 KB mỗi block); VRAM 448 GB/s; đỉnh FP32 19,2 TFLOP/s, điểm gãy ≈ 43 FLOP/byte; L2 32 MB (số của báo chí, tự xác nhận bằng `l2_sweep.cu`). DRAM giao theo sector 32 byte; shared có 32 bank, float thứ k ở bank k mod 32. Độ trễ DRAM ≈ 351 ns là **ước lượng** (số chu kỳ đo trên RTX 5080, đổi ra ns ở 2,5 GHz). Tốc độ "một atomic mỗi chu kỳ trên cùng một ô" là **giả định** của Bài giảng 2, mục 2, không phải số đo.

### Bài 1 (Dễ) — Đếm sector cho sáu mẫu truy cập

Một warp 32 luồng thực hiện một lệnh đọc. Với mỗi mẫu dưới đây, tính số sector 32 byte phải kéo về, hiệu suất (byte cần / byte kéo về) và băng thông có ích tối đa nếu DRAM giao đủ số sector đó. Mảng bắt đầu ở địa chỉ chia hết cho 32.

(a) Luồng t đọc `double` thứ t. (b) Luồng t đọc `bf16` (2 byte) thứ t. (c) Luồng t đọc `float4` thứ t. (d) Mảng struct `{float x, y, z, w;}` (16 byte), luồng t chỉ đọc `p[t].x`. (e) Luồng t đọc float thứ 3t. (f) Ma trận float 4096 × 4096 lưu theo hàng, luồng t đọc `A[t][0]`.

**Gợi ý.** Sector của byte a là a / 32 (chia nguyên). Liệt kê địa chỉ byte đầu và byte cuối mỗi luồng chạm, đếm số giá trị a / 32 khác nhau. Băng thông có ích ≤ 448 GB/s × hiệu suất (Bài giảng 1, mục 2).

**Lời giải.**

(a) 32 × 8 = 256 B liền nhau, từ byte 0 đến 255: **8 sector**, hiệu suất 100%. (b) 64 B liền nhau: **2 sector**, 100%; đây là con số "mỗi warp một hàng bf16 = 2 sector" của mục 8 Bài giảng 1. (c) 512 B liền nhau: **16 sector**, 100%. Ba trường hợp đầu cho thấy coalescing không đòi kiểu float: chỉ cần 32 luồng cạnh nhau đọc một dải liền nhau.

(d) Luồng t đọc 4 byte ở địa chỉ 16t: cứ hai luồng một sector, **16 sector** = 512 B kéo về cho 128 B cần, hiệu suất 25%, giống stride 4 float. Đây là cái giá của cách xếp "mảng struct" (AoS); xếp thành bốn mảng riêng `x[]`, `y[]`, `z[]`, `w[]` (SoA) thì đọc `x` trở lại 4 sector.

(e) Địa chỉ 12t, byte cuối là 12 × 31 + 3 = 375, nằm trong sector 0 đến 11: **12 sector**, hiệu suất 128 / 384 = 33,3%, tối đa 149 GB/s. Stride lẻ không giúp gì ở global memory (khác với shared, Bài 2).

(f) Hai luồng liền nhau cách nhau 4096 × 4 = 16 KB: mỗi luồng một sector riêng, **32 sector**, hiệu suất 12,5%, tối đa 56 GB/s. Đây là trường hợp ghi `B` của `transpose_naive`.

```python
# b1_sector.py - dem sector 32 B va hieu suat cho 6 mau truy cap cua mot warp (32 luong)
SECTOR = 32

def dem(ten, dia_chi, byte_moi_luong):
    # dia_chi: dia chi byte dau tien moi luong doc; moi luong doc 'byte_moi_luong' byte lien nhau
    sec = set()
    for a in dia_chi:
        for b in range(a, a + byte_moi_luong):
            sec.add(b // SECTOR)
    can = len(set(dia_chi)) * byte_moi_luong          # byte khac nhau thuc su can
    keo = len(sec) * SECTOR
    print(f"{ten:42s}: {len(sec):2d} sector ({keo:4d} B keo ve, {can:4d} B can), hieu suat {can/keo:6.1%}"
          f" -> BW co ich <= {448*can/keo:5.0f} GB/s")

W = range(32)
dem("(a) double lien tiep (8 B/luong)",          [8 * t for t in W], 8)
dem("(b) half/bf16 lien tiep (2 B/luong)",        [2 * t for t in W], 2)
dem("(c) float4 lien tiep (16 B/luong)",          [16 * t for t in W], 16)
dem("(d) struct {x,y,z,w} float, chi doc .x",     [16 * t for t in W], 4)
dem("(e) float, stride 3",                        [12 * t for t in W], 4)
dem("(f) cot cua ma tran float 4096 x 4096",      [4 * 4096 * t for t in W], 4)
```

Kết quả (đã chạy):

```text
(a) double lien tiep (8 B/luong)          :  8 sector ( 256 B keo ve,  256 B can), hieu suat 100.0% -> BW co ich <=   448 GB/s
(b) half/bf16 lien tiep (2 B/luong)       :  2 sector (  64 B keo ve,   64 B can), hieu suat 100.0% -> BW co ich <=   448 GB/s
(c) float4 lien tiep (16 B/luong)         : 16 sector ( 512 B keo ve,  512 B can), hieu suat 100.0% -> BW co ich <=   448 GB/s
(d) struct {x,y,z,w} float, chi doc .x    : 16 sector ( 512 B keo ve,  128 B can), hieu suat  25.0% -> BW co ich <=   112 GB/s
(e) float, stride 3                       : 12 sector ( 384 B keo ve,  128 B can), hieu suat  33.3% -> BW co ich <=   149 GB/s
(f) cot cua ma tran float 4096 x 4096     : 32 sector (1024 B keo ve,  128 B can), hieu suat  12.5% -> BW co ich <=    56 GB/s
```

**Khác CPU ở đâu:** trên CPU, một luồng đọc `p[i].x` qua vòng for kéo về cả dòng 64 byte, và `y`, `z`, `w` nằm sẵn trong cache nếu vòng sau cần; lãng phí chỉ lộ ra khi băng thông RAM là nút thắt. Trên GPU, hiệu suất được tính cho **một lệnh của 32 luồng**, nên cách xếp dữ liệu (AoS hay SoA) quyết định ngay có bỏ phí 75% băng thông hay không.

### Bài 2 (Dễ) — Tìm bank conflict và chọn cột đệm

Một kernel khai báo `__shared__ float tile[32][W];` rồi cho luồng t của một warp đọc `tile[t][5]` (một cột). (a) Tính số lượt phục vụ với W = 32, 33, 34, 36, 48, 64. (b) Một bạn "đệm cho chắc" bằng `tile[32][36]`. Có hết conflict không? W nào là lựa chọn tốt nhất, tốn thêm bao nhiêu byte? (c) Hai trường hợp khác: cả warp đọc `tile[0][0]`; luồng t đọc `tile[t % 2][0]` với W = 32 và W = 33.

**Gợi ý.** `tile[r][c]` là float thứ W·r + c, nằm ở bank (W·r + c) mod 32. Đọc cột là stride W float, nên số lượt = ước chung lớn nhất của W và 32 (Bài giảng 1, mục 3). Cùng địa chỉ thì được phát chung, không tính là xung đột.

**Lời giải.**

(a) gcd(32, 32) = 32 → **32 lượt**; gcd(33, 32) = 1 → **1 lượt**; W = 34 → 2; 36 → 4; 48 → 16; 64 → 32. Cột số 5 hay cột số 0 không đổi gì, vì cộng cùng một hằng số vào mọi chỉ số chỉ xoay vòng các bank.

(b) `tile[32][36]` vẫn **4-way**: đệm 4 cột là đệm sai, tốn 512 B thừa mà không hết xung đột. Điều cần là W lẻ, không phải W lớn. W = 33 là tốt nhất: 1 lượt, chỉ thêm 32 × 4 = 128 B mỗi block (4.224 B thay vì 4.096 B), đúng con số của Bài giảng 1. W = 48 hay 64 (hay gặp khi ai đó "làm tròn lên cho đẹp") còn tệ hơn.

(c) Cả warp đọc `tile[0][0]`: 32 luồng cùng một địa chỉ, **1 lượt** (broadcast). `tile[t % 2][0]` chỉ có 2 địa chỉ: với W = 33 chúng là float 0 và 33, nằm ở bank 0 và bank 1, nên 1 lượt; với W = 32 là float 0 và 32, cùng bank 0, nên **2 lượt**. Quy tắc đếm: trong mỗi bank, đếm số địa chỉ **khác nhau**; số lượt là con số lớn nhất.

```python
# b2_bank.py - so luot phuc vu (bank conflict) khi warp doc mot COT cua tile[32][W] trong shared
from collections import defaultdict
from math import gcd

def luot(chi_so_float):                    # cung dia chi -> broadcast, khong tinh la xung dot
    theo_bank = defaultdict(set)
    for k in chi_so_float:
        theo_bank[k % 32].add(k)
    return max(len(v) for v in theo_bank.values())

for W in (32, 33, 34, 36, 48, 64):
    cot = [t * W + 5 for t in range(32)]   # luong t doc tile[t][5]
    print(f"tile[32][{W}]: doc cot -> {luot(cot):2d} luot (gcd({W},32) = {gcd(W, 32):2d}),"
          f" shared {32 * W * 4:5d} B, thua {32 * (W - 32) * 4:4d} B so voi [32][32]")
print("ca warp doc tile[0][0]           ->", luot([0] * 32), "luot (broadcast)")
print("luong t doc tile[t % 2][0] (W=33) ->", luot([(t % 2) * 33 for t in range(32)]), "luot (2 dia chi, 2 bank khac nhau)")
print("luong t doc tile[t % 2][0] (W=32) ->", luot([(t % 2) * 32 for t in range(32)]), "luot (2 dia chi, cung bank 0)")
```

Kết quả (đã chạy):

```text
tile[32][32]: doc cot -> 32 luot (gcd(32,32) = 32), shared  4096 B, thua    0 B so voi [32][32]
tile[32][33]: doc cot ->  1 luot (gcd(33,32) =  1), shared  4224 B, thua  128 B so voi [32][32]
tile[32][34]: doc cot ->  2 luot (gcd(34,32) =  2), shared  4352 B, thua  256 B so voi [32][32]
tile[32][36]: doc cot ->  4 luot (gcd(36,32) =  4), shared  4608 B, thua  512 B so voi [32][32]
tile[32][48]: doc cot -> 16 luot (gcd(48,32) = 16), shared  6144 B, thua 2048 B so voi [32][32]
tile[32][64]: doc cot -> 32 luot (gcd(64,32) = 32), shared  8192 B, thua 4096 B so voi [32][32]
ca warp doc tile[0][0]           -> 1 luot (broadcast)
luong t doc tile[t % 2][0] (W=33) -> 1 luot (2 dia chi, 2 bank khac nhau)
luong t doc tile[t % 2][0] (W=32) -> 2 luot (2 dia chi, cung bank 0)
```

**Khác CPU ở đâu:** trên CPU, đệm mảng đôi khi dùng để tránh xung đột trong cache, nhưng đó là việc tinh chỉnh hiếm gặp và cache tự lo phần lớn. Trên GPU, 32 bank là luật cứng cho mọi lệnh đọc shared của 32 luồng, và một con số trong khai báo (33 thay vì 32) quyết định lệnh đó mất 1 hay 32 lượt.

### Bài 3 (Dễ) — Occupancy theo thanh ghi và shared

`-Xptxas -v` báo cho năm kernel như sau. Với mỗi kernel, tính số block mỗi SM theo cả bốn giới hạn, số warp, occupancy lý thuyết và giới hạn nào chặn.

(a) Block 128, 56 thanh ghi, không shared. (b) Block 512, 32 thanh ghi, 40 KB shared. (c) Block 64, 24 thanh ghi, 2 KB shared. (d) Block 256, 72 thanh ghi, không shared; phải giảm xuống bao nhiêu thanh ghi để thêm một block? (e) `reduce_v2` của Lab 3: block 256, `__shared__ float sm[256]` (1 KB), giả sử 30 thanh ghi. Cho (b): shared mỗi block phải xuống bao nhiêu để đạt 100%?

**Gợi ý.** Làm tròn thanh ghi lên bội của 8. Block/SM = min(48 / w, 32, 65.536 / (r × 32w), 100 KB / s), mỗi phép chia làm tròn xuống; occupancy = block/SM × w / 48 (công thức mục 5 Bài giảng 1).

**Lời giải.**

(a) w = 4. Warp: 48 / 4 = 12. Thanh ghi: 65.536 / (56 × 128) = 9,1 → **9 block** = 36 warp = **75%**, chặn bởi thanh ghi. Xuống 48 thanh ghi thì 65.536 / (48 × 128) = 10,7 → 10 block; xuống 40 thì 12,8 → 12 block = 100%.

(b) w = 16. Warp: 3. Thanh ghi: 65.536 / (32 × 512) = 4. Shared: 100 / 40 = 2,5 → **2 block** = 32 warp = **67%**, chặn bởi shared. Muốn 3 block thì shared mỗi block ≤ 100 / 3 = 33,3 KB (34.133 B) theo máy tính đơn giản; thực tế trừ thêm khoảng 1 KB mỗi block mà hệ thống giữ (Bài giảng 1, mục 5), nên nhắm khoảng 32 KB rồi kiểm bằng `occupancy.cu`.

(c) w = 2. Warp: 24. Block: 32. Thanh ghi: 65.536 / (24 × 64) = 42. Shared: 100 / 2 = 50. Nhỏ nhất là **24 block** = 48 warp = **100%**, chặn bởi số warp. Block 64 luồng vẫn đầy SM vì 24 < 32 block; block 32 luồng thì không (ví dụ 2 của Bài giảng 1). Phần 1 KB hệ thống giữ cũng không đổi kết luận: 24 × (2 + 1) = 72 KB < 100 KB.

(d) 72 là bội của 8. Thanh ghi: 65.536 / (72 × 256) = 3,56 → **3 block** = 24 warp = **50%**. 4 block cần 65.536 / (4 × 256) = 64 thanh ghi: giảm 8 thanh ghi thì lên 67%. Muốn 100% (6 block) phải xuống 40, đúng con số của `__launch_bounds__(256, 6)`.

(e) Warp 6, thanh ghi 65.536 / (32 × 256) = 8, shared 100 block: **6 block** = 48 warp = **100%**, chặn bởi số warp. 1 KB shared của reduction không bao giờ là nút thắt; đó là lý do grid 30 × 6 = 180 block của v3 lấp đầy GPU (số thanh ghi thật lấy từ `-Xptxas -v`; 30 ở đây là giả sử).

```python
# b3_occ.py - occupancy ly thuyet RTX 5060 theo 4 gioi han (ham giong occupancy.py cua Bai giang 1 muc 5)
MAX_WARPS, MAX_BLOCKS, REGS, SHARED_SM = 48, 32, 65536, 100 * 1024

def occupancy(block, regs, shared):
    warps_blk = (block + 31) // 32
    regs = (regs + 7) // 8 * 8                       # lam tron len boi 8 thanh ghi moi luong
    lim = {
        "warp": MAX_WARPS // warps_blk,
        "block": MAX_BLOCKS,
        "thanh ghi": REGS // (regs * warps_blk * 32) if regs else 10**9,
        "shared": SHARED_SM // shared if shared else 10**9,
    }
    nb = min(lim.values())
    chan = [k for k, v in lim.items() if v == nb]
    return nb, nb * warps_blk, lim, chan

cases = [
    ("(a) 128 luong, 56 reg, 0 KB", 128, 56, 0),
    ("(b) 512 luong, 32 reg, 40 KB", 512, 32, 40 * 1024),
    ("(c) 64 luong, 24 reg, 2 KB", 64, 24, 2 * 1024),
    ("(d) 256 luong, 72 reg, 0 KB", 256, 72, 0),
    ("(d') 256 luong, 64 reg, 0 KB", 256, 64, 0),
    ("(e) 256 luong, 30 reg, 1 KB (reduce v2)", 256, 30, 1024),
]
for ten, b, r, s in cases:
    nb, w, lim, chan = occupancy(b, r, s)
    print(f"{ten:42s}: {nb:2d} block, {w:2d} warp = {w/MAX_WARPS:4.0%}  bi chan boi {', '.join(chan)}  {lim}")
# (b) can giam shared xuong bao nhieu de len 3 block (48 warp)?
print("(b) 3 block can shared/block <=", SHARED_SM // 3, "B =", round(SHARED_SM / 3 / 1024, 2), "KB")
```

Kết quả (đã chạy; số 10⁹ nghĩa là "không dùng shared, không chặn"):

```text
(a) 128 luong, 56 reg, 0 KB               :  9 block, 36 warp =  75%  bi chan boi thanh ghi  {'warp': 12, 'block': 32, 'thanh ghi': 9, 'shared': 1000000000}
(b) 512 luong, 32 reg, 40 KB              :  2 block, 32 warp =  67%  bi chan boi shared  {'warp': 3, 'block': 32, 'thanh ghi': 4, 'shared': 2}
(c) 64 luong, 24 reg, 2 KB                : 24 block, 48 warp = 100%  bi chan boi warp  {'warp': 24, 'block': 32, 'thanh ghi': 42, 'shared': 50}
(d) 256 luong, 72 reg, 0 KB               :  3 block, 24 warp =  50%  bi chan boi thanh ghi  {'warp': 6, 'block': 32, 'thanh ghi': 3, 'shared': 1000000000}
(d') 256 luong, 64 reg, 0 KB              :  4 block, 32 warp =  67%  bi chan boi thanh ghi  {'warp': 6, 'block': 32, 'thanh ghi': 4, 'shared': 1000000000}
(e) 256 luong, 30 reg, 1 KB (reduce v2)   :  6 block, 48 warp = 100%  bi chan boi warp  {'warp': 6, 'block': 32, 'thanh ghi': 8, 'shared': 100}
(b) 3 block can shared/block <= 34133 B = 33.33 KB
```

Máy tính này là ước lượng (bỏ qua cách shared được cấp theo từng mức); con số có thẩm quyền là của `cudaOccupancyMaxActiveBlocksPerMultiprocessor`.

**Khác CPU ở đâu:** trên CPU, một hàm dùng thêm biến tạm thì compiler cất bớt ra stack, và số luồng chạy cùng lúc vẫn là 12. Trên GPU, 8 thanh ghi thêm mỗi luồng ở (d) là 8 × 256 = 2.048 thanh ghi thêm mỗi block, đủ để mất cả một block: số luồng sống cùng lúc phụ thuộc vào chính code của kernel.

### Bài 4 (Dễ) — Trần thời gian của reduction

(a) Tính thời gian ngắn nhất có thể có trên RTX 5060 để cộng 2²⁴ float, 2²⁶ float, 2²⁶ double và 2²⁶ bf16. (b) v1 và v2 của Lab 3 gọi kernel 4 lần (2²⁶ → 262.144 → 1.024 → 4 → 1). Các lần sau đọc thêm bao nhiêu byte, so với lần đầu? Có cần tính vào trần không? (c) Ba số đo **giả định** với n = 2²⁶: v2 2,40 ms, v3 0,70 ms, một dòng khác 0,45 ms. Đổi ra GB/s và % của 448. Dòng nào chắc chắn đo sai? (d) Nếu phải chép 2²⁶ float lên GPU trước qua PCIe 3.0 x8 (7,88 GB/s lý thuyết), phần chép tốn ít nhất bao lâu?

**Gợi ý.** Reduction đọc mỗi phần tử đúng một lần và gần như không ghi gì, nên t ≥ (số byte đọc) / 448 GB/s. Băng thông hiệu dụng = N × cỡ mỗi phần tử / t, như cột GB/s của `reduce.cu`.

**Lời giải.**

(a) 2²⁴ float = 67.108.864 B → **0,150 ms** (con số của Bài giảng 2). 2²⁶ float = 268.435.456 B → **0,599 ms** (con số của Lab 3). 2²⁶ double → 1,198 ms, gấp đôi. 2²⁶ bf16 → 0,300 ms, một nửa. Trần chỉ phụ thuộc số byte, không phụ thuộc số phép cộng: cùng 2²⁶ phép cộng mà thời gian chênh 4 lần giữa bf16 và double.

(b) (262.144 + 1.024 + 4) × 4 = 1.052.688 B, chỉ 0,39% của lần đầu, và 1 MiB đó vừa ghi xong nên còn nằm trong L2 32 MB. Bỏ qua được trong trần. Cái giá thật của các lần gọi sau là thời gian phóng kernel và các block gần như rỗng việc, không phải byte.

(c) v2: 268.435.456 / 2,40 ms = **111,8 GB/s = 25,0%**. v3: 383,5 GB/s = **85,6%**, nằm trong khoảng 70–90% mà "Kết quả kỳ vọng" của Lab 3 ước lượng. Dòng 0,45 ms cho 596,5 GB/s = 133% của 448: nhanh hơn trần 0,599 ms, nên **chắc chắn đo sai**. Với 256 MiB, lớn gấp 8 lần L2, không thể đổ cho L2; thường là thiếu `cudaEventSynchronize(b)` hoặc kernel không chạy (xem cột Đạt).

(d) 268.435.456 / 7,88 GB/s ≥ **34,1 ms**, gấp 57 lần trần kernel. Nếu dữ liệu nằm trên CPU và chỉ cộng một lần, CPU OpenMP (9–13 ms theo ước lượng của Lab 3) thắng.

```python
# b4_tran.py - tran thoi gian cua reduction: t >= so byte doc / 448 GB/s
BW = 448e9
def tran(ten, n, byte):
    b = n * byte
    print(f"{ten:34s}: {b:13,d} B -> t >= {b / BW * 1e3:6.3f} ms")
tran("(a) 2^24 float (Bai giang 2)", 1 << 24, 4)
tran("(b) 2^26 float (Lab 3)", 1 << 26, 4)
tran("(c) 2^26 double", 1 << 26, 8)
tran("(d) 2^26 bf16", 1 << 26, 2)
# (e) luot 2 cua v1/v2: doc 262.144 tong rieng, roi 1.024, roi 4
them = (262144 + 1024 + 4) * 4
print(f"(e) cac lan goi sau cua v1/v2 doc them {them:,d} B = {them / ((1 << 26) * 4):.2%} cua lan dau")
# (f) so ms gia dinh -> % cua 448 (bang thong hieu dung = 4N / t)
n = 1 << 26
for ten, ms in (("v2 (gia dinh 2,40 ms)", 2.40), ("v3 (gia dinh 0,70 ms)", 0.70), ("dong dang ngo (0,45 ms)", 0.45)):
    gbs = 4 * n / (ms * 1e-3) / 1e9
    print(f"(f) {ten:26s}: {gbs:6.1f} GB/s = {gbs / 448:6.1%} cua 448")
# (g) H2D 256 MiB qua PCIe 3.0 x8 (tran ly thuyet 7,88 GB/s)
print(f"(g) H2D 2^26 float o 7,88 GB/s >= {4 * n / 7.88e9 * 1e3:.1f} ms = {4 * n / 7.88e9 / (4 * n / BW):.0f} lan tran kernel")
```

Kết quả (đã chạy; nhãn (a)–(g) trong script không trùng với nhãn câu hỏi):

```text
(a) 2^24 float (Bai giang 2)      :    67,108,864 B -> t >=  0.150 ms
(b) 2^26 float (Lab 3)            :   268,435,456 B -> t >=  0.599 ms
(c) 2^26 double                   :   536,870,912 B -> t >=  1.198 ms
(d) 2^26 bf16                     :   134,217,728 B -> t >=  0.300 ms
(e) cac lan goi sau cua v1/v2 doc them 1,052,688 B = 0.39% cua lan dau
(f) v2 (gia dinh 2,40 ms)     :  111.8 GB/s =  25.0% cua 448
(f) v3 (gia dinh 0,70 ms)     :  383.5 GB/s =  85.6% cua 448
(f) dong dang ngo (0,45 ms)   :  596.5 GB/s = 133.2% cua 448
(g) H2D 2^26 float o 7,88 GB/s >= 34.1 ms = 57 lan tran kernel
```

**Khác CPU ở đâu:** trên CPU, vòng cộng tuần tự chỉ đạt 3 GB/s (Lab 3, Bước 1), xa trần RAM 51,2 GB/s, vì nó bị chặn bởi độ trễ phép cộng, nên trần băng thông ít khi là câu hỏi đầu tiên. Trên GPU, một reduction tốt đủ song song để chạm trần băng thông, nên "bao nhiêu % của 448" là thước đo duy nhất cần nhìn, và số vượt 100% là bằng chứng đo sai.

### Bài 5 (Vừa) — Vì sao tổng float dừng đúng ở 16.777.216

Ở Lab 3, bản CPU tuần tự và v0 cùng in `16777216.000` với n = 2²⁶, trong khi đáp án là 33.554.429,967. (a) Tính khoảng cách giữa hai float liền nhau (ulp) tại 2²³, 2²⁴, 2²⁵. (b) 16.777.216 + x bằng bao nhiêu với x = 0,4; 0,6; 0,999; 1,0; 1,001; 1,5? (c) Trong đoạn \[2²³, 2²⁴), cộng một số x trong \[0, 1) cũng bị làm tròn. Vì sao tổng vẫn đi lên gần đúng, mà đến 2²⁴ mới đứng yên? (d) Tổng chạm 2²⁴ ở khoảng phần tử thứ mấy? Vì sao với n = 2²² thì đạt? (e) Với bf16 (8 bit định trị), cộng dồn 1.000 lần số 1,0 ra bao nhiêu?

**Gợi ý.** Float32 có 24 bit phần định trị, nên trong \[2ᵏ, 2ᵏ⁺¹) ulp = 2ᵏ⁻²³. Phép cộng làm tròn về float gần nhất; cách đều hai phía thì về số có bit cuối bằng 0 (làm tròn chẵn). Dữ liệu Lab 3 có mọi `x[i]` < 1, trung bình khoảng 0,5.

**Lời giải.**

(a) ulp(2²³) = 1, ulp(2²⁴) = 2, ulp(2²⁵) = 4.

(b) Hai float quanh 16.777.216 + x là 16.777.216 và 16.777.218; điểm giữa là +1. x = 0,4; 0,6; 0,999 đều < 1 nên về **16.777.216**. x = 1,0 nằm đúng điểm giữa, làm tròn chẵn về 16.777.216 (vì thế cộng 2²⁵ số 1,0 cũng dừng ở đây, ví dụ 1 mục 8 Bài giảng 2). x = 1,001 và 1,5 qua điểm giữa nên lên 16.777.218.

(c) Trong \[2²³, 2²⁴) ulp = 1: x > 0,5 làm tổng tăng 1, x < 0,5 làm tổng tăng 0 (8.388.608 + 0,4 = 8.388.608; + 0,6 = 8.388.609). Với x rải đều trong \[0, 1), mỗi bước tăng trung bình 0,5, đúng bằng trung bình của x, nên sai số làm tròn bù trừ nhau: lúc chạm 2²⁴, tổng double chỉ là 16.777.216,3. Từ 2²⁴ trở đi ulp = 2, điểm giữa là 1, mà mọi x < 1: **không phần tử nào đẩy được tổng lên nữa**, đúng lý do thứ tự cộng (atomic của v0) không cứu được.

(d) Trung bình 0,5 mỗi phần tử, nên chạm 2²⁴ sau khoảng 2²⁵ phần tử; chương trình đo được i = 33.554.435. Nửa còn lại của 2²⁶ phần tử "biến mất", sai số 5,00 × 10⁻¹, khớp dòng `SAI` của Lab 3. Với n = 2²², tổng chỉ khoảng 2,1 triệu, chưa tới 2²⁴ nên đạt.

(e) bf16 có ulp = 2 từ 256: 256 + 1 cách đều 256 và 258, làm tròn chẵn về 256. Kết quả **256** thay vì 1.000, đúng mốc mà mục 8 Bài giảng 2 nói khi dặn cộng dồn bằng float32.

```c
// b5_ulp.c - vi sao tong float tuan tu dung o 16777216 = 2^24
// gcc -O2 b5_ulp.c -o b5_ulp -lm   (KHONG -ffast-math)
#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include <string.h>

static float gen(uint32_t i) {                 // giong reduce_cpu.c cua Lab 3
    uint32_t h = i * 2654435761u;
    h ^= h >> 16;
    return (float)(h & 0xFFFFFFu) / 16777216.0f;
}

int main(void) {
    // (a) khoang cach giua hai float lien nhau (ulp) o vai moc
    float moc[] = {8388608.0f, 16777216.0f, 33554432.0f};
    for (int k = 0; k < 3; k++)
        printf("ulp tai %10.0f = %g\n", moc[k], nextafterf(moc[k], INFINITY) - moc[k]);
    // (b) cong vao 2^24 cac so x < 1, = 1, > 1
    float s = 16777216.0f, xs[] = {0.4f, 0.6f, 0.999f, 1.0f, 1.001f, 1.5f};
    for (int k = 0; k < 6; k++) printf("16777216 + %.3f = %.1f\n", xs[k], s + xs[k]);
    // (c) cong tuan tu du lieu Lab 3: tong cham 2^24 o phan tu thu may
    long n = 1L << 26, cham = -1;
    float t = 0.0f;
    double d = 0.0, d_cham = 0.0;
    for (long i = 0; i < n; i++) {
        float x = gen((uint32_t)i);
        t += x; d += x;
        if (cham < 0 && t >= 16777216.0f) { cham = i; d_cham = d; }
    }
    printf("tong float cham 2^24 o i = %ld (~ 2^25 = 33554432), tong double luc do = %.1f\n",
           cham, d_cham);
    printf("ket thuc n = 2^26: float = %.1f, double = %.3f, sai so tuong doi %.2e\n", t, d, fabs(t - d) / d);
    // (d) doan [2^23, 2^24): ulp = 1, cong x trong [0,1) thi tang 1 khi x > 0,5, tang 0 khi x < 0,5
    float u = 8388608.0f;
    printf("8388608 + 0.4 = %.1f, 8388608 + 0.6 = %.1f\n", u + 0.4f, u + 0.6f);
    // (e) bf16 (8 bit dinh tri): lam tron float ve bf16 (round-to-nearest-even) sau moi phep cong 1
    float b = 0.0f;
    for (int i = 0; i < 1000; i++) {
        float v = b + 1.0f;
        uint32_t bits; memcpy(&bits, &v, 4);
        bits = (bits + 0x7FFF + ((bits >> 16) & 1)) & 0xFFFF0000u;   // cat 16 bit thap, lam tron chan
        memcpy(&b, &bits, 4);
    }
    printf("bf16: cong 1000 lan 1.0 -> %.0f\n", b);
    return 0;
}
```

Kết quả (đã chạy, `gcc -O2 -Wall b5_ulp.c -o b5_ulp -lm && ./b5_ulp`):

```text
ulp tai    8388608 = 1
ulp tai   16777216 = 2
ulp tai   33554432 = 4
16777216 + 0.400 = 16777216.0
16777216 + 0.600 = 16777216.0
16777216 + 0.999 = 16777216.0
16777216 + 1.000 = 16777216.0
16777216 + 1.001 = 16777218.0
16777216 + 1.500 = 16777218.0
tong float cham 2^24 o i = 33554435 (~ 2^25 = 33554432), tong double luc do = 16777216.3
ket thuc n = 2^26: float = 16777216.0, double = 33554429.967, sai so tuong doi 5.00e-01
8388608 + 0.4 = 8388608.0, 8388608 + 0.6 = 8388609.0
bf16: cong 1000 lan 1.0 -> 256
```

**Khác CPU ở đâu:** quy tắc làm tròn float giống hệt nhau trên CPU và GPU; khác ở chỗ ai cộng vào một biến duy nhất. Trên CPU, chỉ vòng for tuần tự mắc lỗi này và ra cùng một số mỗi lần chạy; trên GPU, v0 mắc lỗi y hệt dù có hàng chục nghìn luồng, vì mọi `atomicAdd` vẫn xếp hàng vào một ô float, còn các bản cây (v1–v3) thoát lỗi nhờ mỗi phép cộng hai tổng cùng cỡ.

### Bài 6 (Vừa) — Đếm warp hoạt động ở từng bước cây

Bài giảng 2 đếm với block 256: v1 tốn 47 lượt warp, v1b và v2 tốn 12. (a) Làm lại cho block 512: với mỗi bản, liệt kê số warp phải chạy ở từng bước và cộng lại. (b) Viết công thức tổng theo B cho v1 và v2, kiểm với B = 128 và 1.024. (c) Bank conflict xấu nhất của v1b đổi thế nào khi B tăng? (d) Số lượt tối thiểu nếu warp nào cũng đầy là bao nhiêu, và v2 cách con số đó bao xa?

**Gợi ý.** v1 ở bước s (1, 2, 4, ...) có B / (2s) luồng làm, rải cách nhau 2s, nên số warp chạy = min(B / 32, B / (2s)). v2 ở bước s (B/2, B/4, ..., 1) có luồng 0..s−1 làm, số warp = ⌈s / 32⌉. v1b có cùng số luồng như v1 nhưng dồn về luồng 0, địa chỉ cách nhau 2s float.

**Lời giải.**

(a) B = 512 = 16 warp, 9 bước. v1: 16, 16, 16, 16, 16, 8, 4, 2, 1 = **95 lượt**. v1b: 8, 4, 2, 1, 1, 1, 1, 1, 1 = **20 lượt**. v2: 8, 4, 2, 1, 1, 1, 1, 1, 1 = **20 lượt**.

(b) v1: năm bước đầu (s = 1..16) cả B/32 warp đều chạy, sau đó B/64 + ... + 1 = B/32 − 1, nên tổng = 5B/32 + B/32 − 1 = **6B/32 − 1**: B = 128 → 23, 256 → 47, 512 → 95, 1.024 → 191. v2: (B/64 + ... + 1) + 5 = **B/32 − 1 + 5** (công thức mục 4 Bài giảng 2): 8, 12, 20, 36. Tỉ lệ v1 / v2 tăng từ 2,9 lần (B = 128) lên 5,3 lần (B = 1.024): block càng to, divergence càng đắt.

(c) v1b xấu nhất ở bước còn đúng 32 luồng làm, khi stride là 2s = B/32 float: B = 128 → 4-way, 256 → 8-way, 512 → **16-way**, 1.024 → 32-way. v2 luôn 1-way.

(d) Tối thiểu ⌈(B − 1)/32⌉: 4, 8, 16, 32. v2 chỉ thừa đúng 4 lượt ở mọi B (5 bước cuối mỗi bước một warp thiếu người); đó là phần v3 và warp shuffle làm gọn.

```python
# b6_warp.py - dem warp phai chay o tung buoc cay cua v1, v1b, v2 cho block B bat ky (B luy thua cua 2)
from collections import defaultdict
WARP = 32

def bank(addrs):
    d = defaultdict(set)
    for a in addrs: d[a % 32].add(a)
    return max((len(v) for v in d.values()), default=0)

def dem(B, ver):
    buoc = [B >> k for k in range(1, B.bit_length())] if ver == "v2" else [1 << k for k in range(B.bit_length() - 1)]
    tong, chi_tiet, xau_nhat = 0, [], 1
    for s in buoc:
        if ver == "v1":  act = {t: t for t in range(B) if t % (2 * s) == 0}
        elif ver == "v1b": act = {t: 2 * s * t for t in range(B) if 2 * s * t < B}
        else: act = {t: t for t in range(B) if t < s}
        warps = sorted({t // WARP for t in act})
        for w in warps:
            xau_nhat = max(xau_nhat, bank([act[t] for t in act if t // WARP == w]))
        tong += len(warps)
        chi_tiet.append(len(warps))
    return tong, chi_tiet, len(buoc), xau_nhat

for B in (128, 256, 512, 1024):
    for v in ("v1", "v1b", "v2"):
        tong, ct, nb, xn = dem(B, v)
        print(f"B={B:4d} {v:3s}: {nb:2d} buoc, warp moi buoc {ct}, tong {tong:3d} luot warp, bank xau nhat {xn}-way")
    print(f"        so luot toi thieu neu moi warp day: ceil({B - 1}/32) = {-(-(B - 1) // 32)}")
```

Kết quả (đã chạy; dòng B = 256 trùng với `tree_sim.py` và `reduce_sim.py`):

```text
B= 128 v1 :  7 buoc, warp moi buoc [4, 4, 4, 4, 4, 2, 1], tong  23 luot warp, bank xau nhat 1-way
B= 128 v1b:  7 buoc, warp moi buoc [2, 1, 1, 1, 1, 1, 1], tong   8 luot warp, bank xau nhat 4-way
B= 128 v2 :  7 buoc, warp moi buoc [2, 1, 1, 1, 1, 1, 1], tong   8 luot warp, bank xau nhat 1-way
        so luot toi thieu neu moi warp day: ceil(127/32) = 4
B= 256 v1 :  8 buoc, warp moi buoc [8, 8, 8, 8, 8, 4, 2, 1], tong  47 luot warp, bank xau nhat 1-way
B= 256 v1b:  8 buoc, warp moi buoc [4, 2, 1, 1, 1, 1, 1, 1], tong  12 luot warp, bank xau nhat 8-way
B= 256 v2 :  8 buoc, warp moi buoc [4, 2, 1, 1, 1, 1, 1, 1], tong  12 luot warp, bank xau nhat 1-way
        so luot toi thieu neu moi warp day: ceil(255/32) = 8
B= 512 v1 :  9 buoc, warp moi buoc [16, 16, 16, 16, 16, 8, 4, 2, 1], tong  95 luot warp, bank xau nhat 1-way
B= 512 v1b:  9 buoc, warp moi buoc [8, 4, 2, 1, 1, 1, 1, 1, 1], tong  20 luot warp, bank xau nhat 16-way
B= 512 v2 :  9 buoc, warp moi buoc [8, 4, 2, 1, 1, 1, 1, 1, 1], tong  20 luot warp, bank xau nhat 1-way
        so luot toi thieu neu moi warp day: ceil(511/32) = 16
B=1024 v1 : 10 buoc, warp moi buoc [32, 32, 32, 32, 32, 16, 8, 4, 2, 1], tong 191 luot warp, bank xau nhat 1-way
B=1024 v1b: 10 buoc, warp moi buoc [16, 8, 4, 2, 1, 1, 1, 1, 1, 1], tong  36 luot warp, bank xau nhat 32-way
B=1024 v2 : 10 buoc, warp moi buoc [16, 8, 4, 2, 1, 1, 1, 1, 1, 1], tong  36 luot warp, bank xau nhat 1-way
        so luot toi thieu neu moi warp day: ceil(1023/32) = 32
```

**Khác CPU ở đâu:** trên CPU, chi phí của vòng cây tỉ lệ với số phép cộng thật (B − 1), luồng nào nghỉ thì không tốn gì. Trên GPU, chi phí tỉ lệ với số **warp** có ít nhất một luồng làm việc, nên cùng 511 phép cộng có thể tốn 95 hay 20 lượt tuỳ cách chọn luồng.

### Bài 7 (Vừa) — Đặt kernel mới lên roofline

Dùng roofline FP32 của RTX 5060 (mục 6 Bài giảng 1). Với mỗi kernel, tính cường độ tính toán I, trần hiệu năng, kernel bị chặn bởi bộ nhớ hay sức tính, và thời gian ngắn nhất.

(a) ReLU `y[i] = fmaxf(x[i], 0)` trên 2²⁴ float (đếm `fmaxf` là 1 phép). (b) Tổng bình phương `s += x[i] * x[i]` trên 2²⁴ float (bước đầu của RMSNorm). So với reduction thường. (c) Nhân ma trận–vector, trọng số fp32 4096 × 4096, batch 1. (d) Như (c) nhưng trọng số bf16. (e) Trọng số fp32 4096 × 4096 nhân với B vector cùng lúc, giả sử mỗi trọng số chỉ đọc từ DRAM một lần. B ít nhất bằng bao nhiêu thì chạm điểm gãy?

**Gợi ý.** I = FLOP / byte DRAM; trần = min(19,2 TFLOP/s, I × 448 GB/s). Với (c)–(e), bỏ qua byte của vector đầu vào và đầu ra: 4096 số nhỏ hơn ma trận 4096 lần và nằm gọn trong L2 (mục 4). Mỗi trọng số dùng cho 1 phép nhân và 1 phép cộng mỗi vector. Thời gian ≥ max(byte / 448 GB/s, FLOP / 19,2 TFLOP/s).

**Lời giải.**

(a) 1 phép cho 4 B đọc + 4 B ghi: I = **0,125**, trần 56 GFLOP/s, bộ nhớ. 2²⁴ × 8 B = 128 MiB → **≥ 0,300 ms**, đúng bằng một lần copy. Phép tính miễn phí: đây là lý do các framework gộp (fuse) ReLU vào kernel trước nó, để không phải đọc ghi lại cả tensor.

(b) 2 phép cho 4 B đọc: I = **0,5**, gấp đôi reduction thường (0,25), trần 224 GFLOP/s. Nhưng thời gian vẫn **≥ 0,150 ms**, y hệt tổng thường: trên đoạn xiên, thêm phép tính làm tăng GFLOP/s chứ không làm chậm.

(c) 2 phép cho 4 B: I = **0,5**, trần 224 GFLOP/s. 64 MiB trọng số → **≥ 0,150 ms**, trong khi phần tính chỉ cần 0,002 ms.

(d) 2 phép cho 2 B: I = **1**, trần 448 GFLOP/s, **≥ 0,075 ms**: nhanh gấp đôi chỉ vì đọc nửa số byte. Cùng lý do model 4 bit (I = 4 ở bài giảng) nhanh hơn nữa khi decode.

(e) I = 2B / 4 = B/2. Chạm điểm gãy khi B/2 ≥ 42,9, tức **B ≥ 86**. B = 8: I = 4, vẫn bị chặn bởi bộ nhớ nhưng làm 8 lần việc trong cùng 0,150 ms. B = 128: I = 64, bị chặn bởi sức tính, thời gian lên 0,224 ms. Đây là phép tính đằng sau việc gom nhiều yêu cầu thành một batch khi phục vụ LLM; giả định "đọc một lần" chỉ đúng khi kernel giữ ô trọng số trong shared hoặc thanh ghi (tiling, tuần 13).

```python
# b7_roof.py - dat 5 kernel moi len roofline RTX 5060 (FP32 19,2 TFLOP/s, 448 GB/s)
BW, PEAK = 448e9, 19.2e12
GAY = PEAK / BW
def diem(ten, flop, byte, n=None):
    I = flop / byte
    P = min(PEAK, I * BW)
    loai = "bo nho" if I < GAY else "tinh toan"
    s = f"{ten:44s}: I = {I:6.3f} FLOP/byte -> tran {P/1e9:8.1f} GFLOP/s ({loai})"
    if n: s += f", t >= max({n * byte / BW * 1e3:.3f}, {n * flop / PEAK * 1e3:.3f}) ms"
    print(s)
print(f"diem gay FP32 = {GAY:.1f} FLOP/byte")
N = 1 << 24
diem("(a) ReLU y = max(x, 0), float", 1, 8, N)          # 1 phep so sanh; doc x 4 B, ghi y 4 B
diem("(b) sum of squares s += x*x, float", 2, 4, N)     # nhan + cong; doc x 4 B
K = 4096
diem("(c) matvec fp32 4096x4096, batch 1", 2, 4, K * K) # moi trong so: 2 phep (nhan, cong), doc 4 B
diem("(d) matvec bf16 4096x4096, batch 1", 2, 2, K * K)
for b in (8, 64, 86, 128):
    diem(f"(e) matmul fp32 W 4096x4096, batch {b}", 2 * b, 4, K * K)
print(f"(e) batch toi thieu de cham diem gay: 2B/4 >= {GAY:.1f} -> B >= {GAY * 4 / 2:.1f}")
```

Kết quả (đã chạy; cột cuối là max(thời gian theo byte, thời gian theo FLOP)):

```text
diem gay FP32 = 42.9 FLOP/byte
(a) ReLU y = max(x, 0), float               : I =  0.125 FLOP/byte -> tran     56.0 GFLOP/s (bo nho), t >= max(0.300, 0.001) ms
(b) sum of squares s += x*x, float          : I =  0.500 FLOP/byte -> tran    224.0 GFLOP/s (bo nho), t >= max(0.150, 0.002) ms
(c) matvec fp32 4096x4096, batch 1          : I =  0.500 FLOP/byte -> tran    224.0 GFLOP/s (bo nho), t >= max(0.150, 0.002) ms
(d) matvec bf16 4096x4096, batch 1          : I =  1.000 FLOP/byte -> tran    448.0 GFLOP/s (bo nho), t >= max(0.075, 0.002) ms
(e) matmul fp32 W 4096x4096, batch 8        : I =  4.000 FLOP/byte -> tran   1792.0 GFLOP/s (bo nho), t >= max(0.150, 0.014) ms
(e) matmul fp32 W 4096x4096, batch 64       : I = 32.000 FLOP/byte -> tran  14336.0 GFLOP/s (bo nho), t >= max(0.150, 0.112) ms
(e) matmul fp32 W 4096x4096, batch 86       : I = 43.000 FLOP/byte -> tran  19200.0 GFLOP/s (tinh toan), t >= max(0.150, 0.150) ms
(e) matmul fp32 W 4096x4096, batch 128      : I = 64.000 FLOP/byte -> tran  19200.0 GFLOP/s (tinh toan), t >= max(0.150, 0.224) ms
(e) batch toi thieu de cham diem gay: 2B/4 >= 42.9 -> B >= 85.7
```

**Khác CPU ở đâu:** trên CPU, ReLU hay tổng bình phương viết bằng vòng for cũng bị chặn bởi băng thông RAM, nhưng khoảng cách đến điểm gãy nhỏ hơn và cache lớn mỗi luồng tự giữ lại một phần dữ liệu. Trên GPU, điểm gãy 43 FLOP/byte cách xa mọi kernel từng phần tử hàng trăm lần, và cách duy nhất để dịch điểm sang phải là bạn tự tổ chức dùng lại dữ liệu (batch, fuse, tiling).

### Bài 8 (Vừa) — Kahan tính tay

Bắt đầu từ s = 16.777.216 = 2²⁴ (ulp = 2, Bài 5), cộng 4 lần số 1,0 bằng float. (a) Cộng thường ra bao nhiêu? (b) Chạy tay vòng Kahan `y = x − c; t = s + y; c = (t − s) − y; s = t` cho 4 bước, ghi y, t, c, s mỗi bước. (c) Cộng 1.000 lần thì Kahan ra bao nhiêu? (d) Biên dịch lại với `-ffast-math`. Hai dòng kết quả đổi thế nào, và vì sao cả hai đều là tin xấu?

**Gợi ý.** Quanh 2²⁴ chỉ có các số chẵn. Một phép cộng rơi đúng giữa hai float thì làm tròn về số có bit cuối bằng 0: 16.777.217 → 16.777.216, 16.777.219 → 16.777.220. Hiệu t − s của hai float gần nhau tính đúng tuyệt đối, nên c là phần vừa bị làm tròn mất (đổi dấu).

**Lời giải.**

(a) Mỗi lần 16.777.216 + 1 = 16.777.217 làm tròn chẵn về 16.777.216: cộng thường đứng yên ở **16.777.216**.

(b) Bước 1: y = 1 − 0 = 1; t = 16.777.216 (tròn xuống); c = (t − s) − y = 0 − 1 = **−1**: Kahan nhớ rằng mất 1. Bước 2: y = 1 − (−1) = 2; t = 16.777.218, đúng tuyệt đối; c = 2 − 2 = 0. Bước 3: y = 1; t = 16.777.219 làm tròn chẵn **lên** 16.777.220; c = (16.777.220 − 16.777.218) − 1 = **+1**: lần này dư 1. Bước 4: y = 1 − 1 = 0; t = 16.777.220; c = 0. Kết quả **16.777.220**, đúng. Phần bù c có thể âm hoặc dương; nó cất phần lẻ mà s không chứa nổi và trả lại ở lần sau.

(c) **16.778.216**, đúng 16.777.216 + 1.000. Cùng cơ chế giải thích dòng Kahan của Lab 3: 33.554.430,000 so với đáp án 33.554.429,967, sai số 9,90 × 10⁻¹⁰.

(d) Với `-ffast-math`, dòng cộng thường **đổi thành 16.777.220**: compiler được coi phép cộng float là kết hợp nên gộp bốn lần +1 thành +4. Còn Kahan **hỏng**: c luôn bằng 0 và kết quả về 16.777.216, vì (t − s) − y với t = s + y được rút gọn thành 0. Cả hai đều là tin xấu: kết quả phụ thuộc vào việc compiler chọn gộp gì, không còn là thuật toán bạn viết. Đó là lý do Lab 3 cấm `-ffast-math` và `--use_fast_math`.

```c
// b8_kahan.c - theo doi tung buoc Kahan khi cong 1.0f vao s = 2^24 (ulp = 2)
// gcc -O2 b8_kahan.c -o b8_kahan        (thu them: gcc -O2 -ffast-math ... de thay phan bu bi xoa)
#include <stdio.h>

__attribute__((noinline)) static float kahan_n(float s, float x, int n, int in_buoc) {
    float c = 0.0f;
    for (int i = 0; i < n; i++) {
        float y = x - c;
        float t = s + y;
        c = (t - s) - y;
        if (in_buoc) printf("  buoc %d: y = %4.1f, t = %.1f, c = %4.1f, s = %.1f\n", i + 1, y, t, c, t);
        s = t;
    }
    return s;
}

int main(void) {
    volatile float s0 = 16777216.0f, one = 1.0f;     // volatile: compiler khong tinh san luc bien dich
    float s = s0;
    for (int i = 0; i < 4; i++) s += one;
    printf("thuong: 16777216 + 4 lan 1.0 = %.1f\n", s);
    printf("Kahan:\n");
    float k = kahan_n(s0, one, 4, 1);
    printf("Kahan: 16777216 + 4 lan 1.0 = %.1f (dung: 16777220)\n", k);
    printf("Kahan, 1000 lan: %.1f (dung: %d)\n", kahan_n(s0, one, 1000, 0), 16777216 + 1000);
    return 0;
}
```

Kết quả (đã chạy, gcc 13.3), trước với `-O2`, sau với `-O2 -ffast-math`:

```text
thuong: 16777216 + 4 lan 1.0 = 16777216.0
Kahan:
  buoc 1: y =  1.0, t = 16777216.0, c = -1.0, s = 16777216.0
  buoc 2: y =  2.0, t = 16777218.0, c =  0.0, s = 16777218.0
  buoc 3: y =  1.0, t = 16777220.0, c =  1.0, s = 16777220.0
  buoc 4: y =  0.0, t = 16777220.0, c =  0.0, s = 16777220.0
Kahan: 16777216 + 4 lan 1.0 = 16777220.0 (dung: 16777220)
Kahan, 1000 lan: 16778216.0 (dung: 16778216)
---- gcc -O2 -ffast-math ----
thuong: 16777216 + 4 lan 1.0 = 16777220.0
Kahan:
  buoc 1: y =  1.0, t = 16777216.0, c =  0.0, s = 16777216.0
  buoc 2: y =  1.0, t = 16777216.0, c =  0.0, s = 16777216.0
  buoc 3: y =  1.0, t = 16777216.0, c =  0.0, s = 16777216.0
  buoc 4: y =  1.0, t = 16777216.0, c =  0.0, s = 16777216.0
Kahan: 16777216 + 4 lan 1.0 = 16777216.0 (dung: 16777220)
Kahan, 1000 lan: 16777216.0 (dung: 16778216)
```

**Khác CPU ở đâu:** trên CPU, Kahan là cách chính để một vòng for tuần tự vừa đúng vừa xác định, đổi lại chậm khoảng 4 lần (Lab 3, Bước 1). Trên GPU, cây đã cho sai số cỡ 10⁻⁸ miễn phí, nên Kahan chỉ cần trong vòng grid-stride của mỗi luồng (mục 8 Bài giảng 2), và cờ `--use_fast_math` của nvcc phá nó đúng như `-ffast-math` ở đây.

### Bài 9 (Vừa) — Tìm bug: thiếu `__syncthreads()` và đặt nó trong `if`

Kernel dưới đây là v2 (sequential addressing) viết sai ở ba dòng đánh dấu. Nó biên dịch được. (a) Với mỗi dòng (1)–(3), nói hậu quả với n = 1.000 và cách sửa. (b) Lỗi (2) có làm sai kết quả mỗi lần chạy không? Chạy mô phỏng `b9_race.py` để trả lời. (c) `clang++ -Wextra` in một cảnh báo cho bản lỗi. Cảnh báo đó chỉ vào lỗi nào?

```cpp
// b9_bug.cu - BAN CO LOI: reduction sequential addressing, block 256 (tim 3 loi)
#include "cuda_check.h"
#define BLOCK 256

__global__ void reduce_bug(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    int i = blockIdx.x * blockDim.x + tid;
    s[tid] = in[i];                                        // (1)
                                                           // (2)
    for (unsigned st = blockDim.x / 2; st > 0; st >>= 1) {
        if (tid < st) {
            s[tid] += s[tid + st];
            __syncthreads();                               // (3)
        }
    }
    if (tid == 0) out[blockIdx.x] = s[0];
}

int main() {
    const int n = 1000;
    float *d_in, *d_out;
    CUDA_CHECK(cudaMalloc((void**)&d_in, n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_out, 4 * sizeof(float)));
    reduce_bug<<<(n + BLOCK - 1) / BLOCK, BLOCK>>>(d_in, d_out, n);
    CUDA_CHECK_LAUNCH();
    return 0;
}
```

**Gợi ý.** Grid = 4 block = 1.024 luồng cho 1.000 phần tử. Ở bước st = 128, luồng 0 (warp 0) đọc `s[128]`, do luồng 128 (warp 4) nạp. Không có gì bắt warp 4 nạp xong trước khi warp 0 đọc, nếu không có vạch chờ. Quy tắc của Bài giảng 1, mục 3: mọi luồng trong block phải gọi `__syncthreads()` tại cùng một chỗ.

**Lời giải.**

(1) Thiếu kiểm biên. 24 luồng cuối của block 3 (i = 1.000..1.023) đọc quá cuối `in`: rác cộng vào tổng của block 3, hoặc báo "an illegal memory access". Sửa: `s[tid] = (i < n) ? in[i] : 0.0f;`, luồng thừa nạp 0, không làm sai tổng. Đây cũng là dòng "thiếu `(i < n) ? in[i] : 0.0f`" trong bảng "Nếu bị kẹt" của Lab 3.

(2) Thiếu `__syncthreads()` sau bước nạp. Warp 0–3 có thể cộng `s[t] + s[t + 128]` trước khi warp 4–7 nạp xong nửa sau, nên cộng phải giá trị cũ còn sót trong shared. Sai **không phải mọi lần**: mô phỏng cho 6.833 / 10.000 lần sai khi thứ tự các warp là ngẫu nhiên, và 0 / 10.000 khi có vạch chờ. GPU thật không xếp warp ngẫu nhiên, nên tỉ lệ trên máy bạn có thể là 0% hôm nay và khác đi khi đổi GPU, driver hay kích thước block. Đó là kiểu lỗi nguy hiểm nhất. Sửa: thêm `__syncthreads();` ngay sau dòng nạp.

(3) `__syncthreads()` nằm trong `if (tid < st)`: ở bước st = 128 chỉ nửa block tới được vạch, nửa kia không bao giờ tới. Hành vi không xác định: chương trình có thể treo, hoặc chạy tiếp với kết quả sai (dòng "Chương trình treo ở v1/v2" của Lab 3). Ngoài ra các bước không còn được ngăn cách: luồng 0 ở bước 64 có thể đọc `s[64]` trước khi luồng 64 ghi xong bước 128. Sửa: đưa `__syncthreads()` ra ngoài `if`, cuối mỗi vòng.

(c) Cảnh báo là `unused parameter 'n'` ở dòng khai báo kernel: kernel nhận n mà không dùng, dấu hiệu chắc chắn của lỗi (1). Hai lỗi đồng bộ không có cảnh báo nào; trên PC, `compute-sanitizer --tool racecheck` (cho lỗi 2) và `--tool synccheck` (cho lỗi 3) là công cụ dành cho chúng, hãy xem `compute-sanitizer --help` trên bản của bạn.

Mô phỏng lỗi (2), dùng số nguyên nhỏ để so bằng `==` mà không vướng làm tròn:

```python
# b9_race.py - mo phong reduce v2 (block 256 = 8 warp) khi THIEU __syncthreads() sau buoc nap shared.
# Mo hinh: truoc vach __syncthreads() dau tien, moi warp lam 2 viec theo thu tu: nap s[] roi buoc s = 128.
# Bo lap lich chon NGAU NHIEN warp nao di tiep (GPU that khong ngau nhien, nhung cung khong hua thu tu nao).
import random

B, W = 256, 32
def chay(co_vach, rng):
    x = [rng.randint(1, 9) for _ in range(B)]   # so nguyen nho: cong khong lam tron, de so bang ==
    s = [-1000] * B                             # shared chua nap: gia tri cu (rac) cua block truoc
    viec = []                                   # danh sach (warp, pha); pha 0 = nap, pha 1 = buoc s=128
    if co_vach:
        viec = [(w, 0) for w in range(8)] + [(w, 1) for w in range(8)]     # moi warp nap xong roi moi cong
    else:
        con = {w: [0, 1] for w in range(8)}
        while any(con.values()):
            w = rng.choice([w for w in con if con[w]])
            viec.append((w, con[w].pop(0)))
    for w, pha in viec:
        lanes = range(w * W, (w + 1) * W)
        if pha == 0:
            for t in lanes: s[t] = x[t]
        else:
            moi = {t: s[t] + s[t + 128] for t in lanes if t < 128}     # ca warp doc truoc, ghi sau
            for t, v in moi.items(): s[t] = v
    st = 64                                     # tu day tro di co __syncthreads() dung cho
    while st > 0:
        s = [s[t] + s[t + st] if t < st else s[t] for t in range(B)]
        st //= 2
    return s[0] == sum(x)

rng = random.Random(0)
for co_vach in (True, False):
    sai = sum(not chay(co_vach, rng) for _ in range(10000))
    print(f"{'co' if co_vach else 'THIEU'} __syncthreads sau buoc nap: {sai:5d} / 10000 lan ra tong sai")
```

Kết quả (đã chạy):

```text
co __syncthreads sau buoc nap:     0 / 10000 lan ra tong sai
THIEU __syncthreads sau buoc nap:  6833 / 10000 lan ra tong sai
```

Bản đã sửa (**chưa biên dịch bằng nvcc**; cả bản lỗi và bản sửa đã qua clang host và device với header giả, bản sửa không có cảnh báo nào):

```cpp
// b9_fix.cu - ban da sua: nvcc -O3 -arch=sm_120 b9_fix.cu -o b9_fix
#include "cuda_check.h"
#define BLOCK 256

__global__ void reduce_fix(const float* in, float* out, int n) {
    __shared__ float s[BLOCK];
    unsigned tid = threadIdx.x;
    int i = blockIdx.x * blockDim.x + tid;
    s[tid] = (i < n) ? in[i] : 0.0f;                       // (1) kiem bien, luong thua nap 0
    __syncthreads();                                       // (2) ca block nap xong moi bat dau cong
    for (unsigned st = blockDim.x / 2; st > 0; st >>= 1) {
        if (tid < st) s[tid] += s[tid + st];
        __syncthreads();                                   // (3) NGOAI if: moi luong deu toi day
    }
    if (tid == 0) out[blockIdx.x] = s[0];
}

int main() {
    const int n = 1000;
    float *d_in, *d_out;
    CUDA_CHECK(cudaMalloc((void**)&d_in, n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_out, 4 * sizeof(float)));
    reduce_fix<<<(n + BLOCK - 1) / BLOCK, BLOCK>>>(d_in, d_out, n);
    CUDA_CHECK_LAUNCH();
    return 0;
}
```

**Khác CPU ở đâu:** trên CPU, OpenMP `reduction(+:s)` tự đặt barrier ở đúng chỗ và bạn không bao giờ viết nó trong một nhánh. Trên GPU, vị trí từng `__syncthreads()` là việc của bạn, thiếu một cái thì kết quả phụ thuộc thứ tự các warp, còn đặt trong nhánh thì có thể treo cả block.

### Bài 10 (Khó) — Tìm bug: warp shuffle với mask và lane sai

Kernel dưới đây muốn làm hai việc: mỗi warp trừ đi trung bình của các phần tử của nó (kiểu bước đầu của LayerNorm, mỗi hàng một warp), và cộng tổng mọi phần tử vào `*total`. n = 1.000, block 256. (a) Dòng (a) sai gì với warp cuối? (b) Dòng (b) sai ở những lane nào, và sai thêm gì ở warp cuối? (c) Dòng (c) dùng offset tăng dần 1, 2, 4, 8, 16 thay vì giảm dần như bài giảng. Đây có phải lỗi không? (d) Viết bản sửa.

```cpp
// b10_bug.cu - BAN CO LOI: moi warp tru di trung binh cua 32 phan tu cua no, va cong tong vao *total
#include "cuda_check.h"

__device__ float warp_sum(float v) {
    for (int off = 1; off < 32; off <<= 1)                 // (c) offset tang dan: co loi khong?
        v += __shfl_down_sync(0xffffffffu, v, off);
    return v;
}

__global__ void center_bug(const float* in, float* out, float* total, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    unsigned lane = threadIdx.x % 32;
    if (i < n) {                                           // (a)
        float v = in[i];
        float s = warp_sum(v);
        out[i] = v - s / 32.0f;                            // (b)
        if (lane == 0) atomicAdd(total, s);
    }
}

int main() {
    const int n = 1000;
    float *d_in, *d_out, *d_total;
    CUDA_CHECK(cudaMalloc((void**)&d_in, n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_out, n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_total, sizeof(float)));
    CUDA_CHECK(cudaMemset(d_total, 0, sizeof(float)));
    center_bug<<<(n + 255) / 256, 256>>>(d_in, d_out, d_total, n);
    CUDA_CHECK_LAUNCH();
    return 0;
}
```

**Gợi ý.** Warp cuối chứa i = 992..1.023. Quy tắc của Programming Guide (Bài giảng 2, mục 6): "All non-exited threads named in mask must execute the same intrinsic with the same mask, or the result is undefined". Với `__shfl_down_sync`, lane x nhận giá trị của lane x + d, lane vượt biên giữ nguyên. Chạy `b10_shfl.py` để kiểm (b) và (c).

**Lời giải.**

(a) Warp cuối chỉ có **8 lane** (i = 992..999) vào nhánh `if`, 24 lane còn lại không gọi shuffle, trong khi mask `0xffffffff` nói cả 32 lane tham gia. Kết quả **không xác định** theo đúng câu trích ở gợi ý: có thể ra số đúng trên máy này, sai trên máy khác. Mọi warp đủ 32 phần tử (31 trên 32 warp ở đây) không bị ảnh hưởng, nên lỗi chỉ lộ ra khi n không chia hết cho 32. Sửa: cho mọi lane gọi shuffle, lane thừa mang giá trị 0 (đúng cách `reduce4_shfl` làm).

(b) Sau `__shfl_down_sync`, chỉ **lane 0** giữ tổng đúng; với lane i giữ số i, lane 1 giữ 527 với offset tăng dần của bản lỗi (512 nếu giảm dần), lane 31 giữ 992, thay vì 496. Vậy `out[i]` sai ở 31 trên 32 lane. Thêm nữa, warp cuối chỉ có 8 phần tử thật nên phải chia cho 8, không chia cho 32: với in\[i\] = i, trung bình đúng là 7.964 / 8 = 995,5, chia 32 ra 248,9. Dòng `atomicAdd` dùng giá trị của lane 0 nên phần tổng đúng (khi đã sửa (a)).

(c) **Không phải lỗi.** Sau offset 1, lane x giữ tổng 2 ô x..x+1; sau offset 2, tổng 4 ô; ...; sau offset 16, lane 0 giữ tổng 32 ô. Mô phỏng cho lane 0 = 496 với cả hai thứ tự. Thứ tự offset chỉ đổi giá trị rác ở các lane khác và đổi thứ tự cộng float (nên bit cuối của tổng float có thể khác). Không phải cái gì trông lạ cũng là bug; hãy kiểm bằng mô phỏng trước khi sửa.

(d) Bản sửa bên dưới: nạp `(i < n) ? in[i] : 0.0f`, gọi shuffle **ngoài** `if`, dùng `__shfl_xor_sync` để mọi lane đều có tổng (cách mục 6 Bài giảng 2 gợi ý cho LayerNorm), chia cho số phần tử thật của warp. Bản sửa cần blockDim.x là bội của 32, để mỗi warp ứng với 32 chỉ số i liền nhau.

```python
# b10_shfl.py - mo phong __shfl_down_sync va __shfl_xor_sync tren 32 lane (mask day du, moi lane deu goi)
# down: lane x nhan v[x + d]; x + d >= 32 thi giu v cua minh (quy tac o Bai giang 2 muc 6)
# xor : lane x nhan v[x ^ d]
def down(v, d): return [v[x + d] if x + d < 32 else v[x] for x in range(32)]
def xor(v, d):  return [v[x ^ d] for x in range(32)]

def chay(v, f, offsets):
    for d in offsets:
        v = [a + b for a, b in zip(v, f(v, d))]
    return v

v0 = list(range(32))                      # lane i giu i, tong dung 496
for ten, f, offs in (("down 16,8,4,2,1", down, (16, 8, 4, 2, 1)),
                     ("down 1,2,4,8,16", down, (1, 2, 4, 8, 16)),
                     ("xor  16,8,4,2,1", xor, (16, 8, 4, 2, 1))):
    r = chay(v0, f, offs)
    dung = sum(1 for x in r if x == 496)
    print(f"{ten}: lane0 = {r[0]}, lane1 = {r[1]}, lane31 = {r[31]}, so lane giu dung 496: {dung}/32")

# warp cuoi khi n = 1000: i = 992..1023, chi 8 lane co du lieu
n, base = 1000, 992
co = [base + l < n for l in range(32)]
print(f"warp cuoi (n = {n}): {sum(co)} lane co du lieu, {32 - sum(co)} lane khong co")
x = [float(base + l) if co[l] else 0.0 for l in range(32)]   # ban sua: lane thua nap 0
s = chay(x, xor, (16, 8, 4, 2, 1))
cnt = min(32, n - base)
print(f"ban sua: tong = {s[0]:.0f} (dung {sum(range(992, 1000))}), chia cho {cnt} -> trung binh {s[0]/cnt:.1f};"
      f" neu chia 32 -> {s[0]/32:.1f}")
```

Kết quả (đã chạy):

```text
down 16,8,4,2,1: lane0 = 496, lane1 = 512, lane31 = 992, so lane giu dung 496: 1/32
down 1,2,4,8,16: lane0 = 496, lane1 = 527, lane31 = 992, so lane giu dung 496: 1/32
xor  16,8,4,2,1: lane0 = 496, lane1 = 496, lane31 = 496, so lane giu dung 496: 32/32
warp cuoi (n = 1000): 8 lane co du lieu, 24 lane khong co
ban sua: tong = 7964 (dung 7964), chia cho 8 -> trung binh 995.5; neu chia 32 -> 248.9
```

Bản đã sửa (**chưa biên dịch bằng nvcc**; cả hai file đã qua clang host và device với header giả, không cảnh báo; nhắc lại: bản lỗi cũng qua, compiler không bắt được lỗi mask):

```cpp
// b10_fix.cu - ban da sua: nvcc -O3 -arch=sm_120 b10_fix.cu -o b10_fix   (blockDim.x phai la boi cua 32)
#include "cuda_check.h"

// Ban XOR: sau 5 buoc MOI lane deu giu tong cua ca warp
__device__ float warp_sum_all(float v) {
    for (int off = 16; off > 0; off >>= 1)
        v += __shfl_xor_sync(0xffffffffu, v, off);
    return v;
}

__global__ void center_fix(const float* in, float* out, float* total, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    unsigned lane = threadIdx.x % 32;
    float v = (i < n) ? in[i] : 0.0f;                      // (a) lane thua nap 0, nhung VAN goi shuffle
    float s = warp_sum_all(v);                             //     ca 32 lane cung toi day: mask day du la dung
    int base = i - (int)lane;                              // chi so cua lane 0 trong warp nay
    int cnt = (n - base < 32) ? (n - base) : 32;           // (b) so phan tu that cua warp (warp cuoi: 8)
    if (i < n) out[i] = v - s / (float)cnt;
    if (lane == 0 && cnt > 0) atomicAdd(total, s);
}

int main() {
    const int n = 1000;
    float *d_in, *d_out, *d_total;
    CUDA_CHECK(cudaMalloc((void**)&d_in, n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_out, n * sizeof(float)));
    CUDA_CHECK(cudaMalloc((void**)&d_total, sizeof(float)));
    CUDA_CHECK(cudaMemset(d_total, 0, sizeof(float)));
    center_fix<<<(n + 255) / 256, 256>>>(d_in, d_out, d_total, n);
    CUDA_CHECK_LAUNCH();
    return 0;
}
```

**Khác CPU ở đâu:** trên CPU, `if (i < n)` quanh một phép tính chỉ bỏ qua phần tử thừa, và cộng ngang 8 ô của một thanh ghi AVX2 không có khái niệm "ô nào tham gia". Trên GPU, shuffle trao đổi giữa 32 luồng riêng, nên một `if` bao quanh nó làm sai mask, và kết quả chỉ đúng ở lane mà cây dồn về, trừ khi bạn chọn bản XOR.

### Bài 11 (Khó) — Đọc output ncu giả để chẩn đoán

Bảng dưới là **số giả do bài tạo ra** theo mô hình của Bài giảng 1 (không phải số đo trên RTX 5060), gom từ `cudaEvent` và các metric của mục 7 Bài giảng 1 và Bước 5 Lab 3. A và B cùng là `reduce_v3` với n = 2²⁶, khác nhau chỉ ở grid. C là `stride_copy` với stride 16 (m = 4 Mi float). D0, D1 là `transpose_shared<0>` và `<1>` với N = 4096. Với mỗi dòng: (a) kernel bị chặn bởi cái gì; (b) số nào trong bảng cho bạn biết điều đó; (c) nên sửa gì, hay dừng tối ưu. Kiểm bằng tính tay rằng các số của B, C, D0 khớp với mô hình.

| Dòng | Grid (block) | cudaEvent (ms) | DRAM throughput (%) | SM throughput (%) | Occupancy achieved / theoretical (%) | dram\_\_bytes\_read.sum (MB) | Bank conflict ld |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A: reduce\_v3 | 180 | 0,70 | 86 | 18 | 90 / 100 | 268,4 | 0 |
| B: reduce\_v3 | 30 | 3,10 | 19 | 4 | 16 / 100 | 268,4 | 0 |
| C: stride\_copy, stride 16 | 16.384 | 0,70 | 86 | 6 | 85 / 100 | 134,2 | 0 |
| D0: transpose\_shared<0> | 128 × 128 | 0,95 | 31 | 58 | 93 / 100 | 67,1 | 16.252.928 |
| D1: transpose\_shared<1> | 128 × 128 | 0,34 | 88 | 25 | 94 / 100 | 67,1 | 0 |

**Gợi ý.** Cách đọc nhanh của mục 7: DRAM cao, SM thấp → bị chặn bởi bộ nhớ; cả hai thấp → không đủ việc; achieved thấp hơn hẳn theoretical → grid quá nhỏ hoặc lệch tải. So `dram__bytes_read.sum` với số byte có ích (hệ số lãng phí). Dùng định luật Little với độ trễ ước lượng 351 ns cho B.

**Lời giải.**

**A:** 268.435.456 B / 0,70 ms = 383 GB/s = 86% của 448, khớp cột DRAM; SM 18% là bình thường cho reduction (I = 0,25). Bị chặn bởi bộ nhớ và đã trên mốc 80% của mục 7 Bài giảng 2: **dừng tối ưu**.

**B:** cả DRAM lẫn SM đều thấp, achieved 16% so với theoretical 100%: **không đủ việc**. 30 block, mỗi SM một block 8 warp, nên achieved tối đa 8 / 48 = 16,7%. Theoretical không đổi vì nó chỉ phụ thuộc kernel, không phụ thuộc grid. Little: 30 × 256 luồng × 4 B = 30.720 B đang bay, trong khi cần khoảng 153 KB, nên trần là 30.720 / 351 ns ≈ 87,6 GB/s = 19,6% và t ≥ 3,06 ms, khớp 19% và 3,10 ms. Sửa: grid = số SM × số block sống được mỗi SM (180), đúng cách `reduce.cu` hỏi `cudaOccupancyMaxActiveBlocksPerMultiprocessor`.

**C:** DRAM 86%, nhìn như A, nhưng đó là bẫy. Mỗi luồng đọc 4 B mà kéo về cả sector 32 B: 4 Mi × 32 B = 134,2 MB đọc, gấp 8 lần 16,8 MB có ích (mục 7 Bài giảng 1). Giả sử lần ghi cũng tốn mỗi luồng một sector, DRAM chuyển 268,4 MB trong 0,70 ms = 383 GB/s, nhưng băng thông có ích chỉ 33,6 MB / 0,70 ms = 48 GB/s. **DRAM bận chở rác**: câu hỏi đúng là "bao nhiêu phần trăm byte DRAM là byte có ích", không chỉ "DRAM bao nhiêu %". Sửa: đổi cách đánh chỉ số cho luồng liền nhau đọc ô liền nhau (Bài 1).

**D0 so với D1:** cùng 67,1 MB đọc (A là 4096 × 4096 float), cùng trần 0,30 ms, nhưng D0 chậm gấp 2,8 lần với DRAM chỉ 31% và SM 58%: thời gian nằm ở shared. Mô hình: N² / 32 = 524.288 lệnh đọc shared cấp warp, mỗi lệnh đọc một cột của `tile[32][32]`, 32-way, tức 31 lượt thừa mỗi lệnh: 31 × 524.288 = 16.252.928, khớp cột bank conflict. Sửa: một cột đệm (D1), DRAM lên 88%, xong. Lưu ý của Lab 3 vẫn đúng: bộ đếm bank conflict thật có thể đếm dư, nên chỉ so tương đối D0 với D1.

Con số không dùng được: thời gian in ra khi chương trình chạy dưới `ncu`. Bảng này lấy cột ms từ một lần chạy thường với `cudaEvent`.

```python
# b11_ncu.py - kiem cac con so "ncu gia" cua Bai 11 bang mo hinh cua Bai giang 1
BW, LAT = 448e9, 350.7e-9                     # 448 GB/s; do tre DRAM ~351 ns (uoc luong, BG1 muc 1)
n = 1 << 26
# A: reduce_v3 du grid, cudaEvent 0,70 ms (gia dinh)
print(f"A: 4N/t = {4*n/0.70e-3/1e9:.0f} GB/s = {4*n/0.70e-3/BW:.0%} cua 448")
# B: reduce_v3 nhung grid = 30 block (1 block 256 luong / SM)
warps = 256 // 32
print(f"B: achieved occupancy toi da {warps}/48 = {warps/48:.1%}")
bay = 30 * 256 * 4                           # moi luong 1 float dang cho
bw = min(BW, bay / LAT)
print(f"B: {bay} B dang bay -> tran Little {bw/1e9:.1f} GB/s = {bw/BW:.1%}, t >= {4*n/bw*1e3:.2f} ms;"
      f" can {BW*LAT/1024:.0f} KB dang bay")
# C: stride_copy stride 16, m = 4 Mi float: moi luong doc 1 sector va ghi 1 sector
m = 1 << 22
doc = m * 32; co_ich = 2 * m * 4
print(f"C: dram doc {doc/1e6:.1f} MB (+ ghi {doc/1e6:.1f} MB), byte co ich {co_ich/1e6:.1f} MB;"
      f" voi t = 0,70 ms: DRAM {2*doc/0.70e-3/1e9:.0f} GB/s = {2*doc/0.70e-3/BW:.0%}, co ich {co_ich/0.70e-3/1e9:.0f} GB/s")
# D: transpose_shared<0>, N = 4096: so lenh doc shared cap warp va conflict thua
N = 4096
lenh = N * N // 32
print(f"D: {lenh:,d} lenh doc shared cap warp, moi lenh 32-way -> thua {31*lenh:,d} luot; ban <1>: 0")
print(f"D: tran thoi gian chung cho ca hai ban: {2*N*N*4/BW*1e3:.2f} ms")
```

Kết quả (đã chạy):

```text
A: 4N/t = 383 GB/s = 86% cua 448
B: achieved occupancy toi da 8/48 = 16.7%
B: 30720 B dang bay -> tran Little 87.6 GB/s = 19.6%, t >= 3.06 ms; can 153 KB dang bay
C: dram doc 134.2 MB (+ ghi 134.2 MB), byte co ich 33.6 MB; voi t = 0,70 ms: DRAM 383 GB/s = 86%, co ich 48 GB/s
D: 524,288 lenh doc shared cap warp, moi lenh 32-way -> thua 16,252,928 luot; ban <1>: 0
D: tran thoi gian chung cho ca hai ban: 0.30 ms
```

**Khác CPU ở đâu:** trên CPU, câu đầu tiên thường là "cache miss bao nhiêu", và một con số cho cả chương trình là đủ. Trên GPU, chẩn đoán là đọc nhiều con số của **từng kernel** cùng lúc: C có cùng DRAM % với A mà bệnh hoàn toàn khác, và chỉ lộ ra khi so số byte DRAM với số byte có ích.

### Bài 12 (Khó) — Chọn giữa atomicAdd, cây và CUB

Với mỗi tình huống, chọn một cách gộp: `atomicAdd` (mỗi phần tử, mỗi warp hay mỗi block), cây tự viết trong block (shuffle + `warp_part`, hoặc `cub::BlockReduce`), `cub::DeviceReduce::Sum`, hay để CPU làm. Giải thích bằng số.

(a) Mảng 2²⁶ float đã nằm trên GPU, cần tổng mỗi bước huấn luyện, và phải ra cùng một số giữa các lần chạy trên cùng máy. (b) Một kernel tính loss có 180 block, mỗi block đã có tổng riêng trong thanh ghi; cần tổng chung, chấp nhận chữ số cuối đổi giữa các lần. Nếu sau đó lại cần xác định thì sao? (c) Softmax trên 4096 hàng, mỗi hàng 4096 float, mỗi hàng một block 256 luồng. (d) Đếm số phần tử dương của 2²⁶ float, kết quả là số nguyên, cần giống hệt giữa các lần. (e) 2²⁶ float đang nằm trong RAM của CPU, chỉ cần tổng một lần. (f) Câu 4 ở Bước 4 Lab 3: đổi ô tổng của v0 sang `double`. Cột Đạt và cột ms thay đổi thế nào?

**Gợi ý.** Chi phí atomic tỉ lệ với số lần vào **cùng một ô**; dùng giả định một lần mỗi chu kỳ ở 2,5 GHz và so với trần đọc 0,599 ms (Bài 4). CUB mặc định `run_to_run` (mục 7 Bài giảng 2). Cộng số nguyên có tính kết hợp, cộng float thì không. Chép 256 MiB qua PCIe 3.0 x8 mất ≥ 34,1 ms (Bài 4).

**Lời giải.**

(a) **`cub::DeviceReduce::Sum`.** Mức `run_to_run` cho cùng một kết quả trên cùng GPU, tốc độ được chỉnh theo kiến trúc (kỳ vọng ngang hoặc nhanh hơn v3 một chút, theo Lab 3). Không dùng atomic mỗi phần tử: 2²⁶ lần vào một ô mất ≥ 26,8 ms theo giả định, gấp 45 lần trần, và còn dừng ở 2²⁴ (Bài 5).

(b) **Mỗi block một `atomicAdd`**: 180 lần, cỡ 0,07 µs theo cùng giả định, không đáng kể và khỏi phóng thêm kernel. Đây là cách dùng atomic đúng mà Bài giảng 2 mô tả. Nhưng 180 số float vẫn được cộng theo thứ tự ai đến trước, nên chữ số cuối có thể đổi. Khi cần xác định: ghi `out[blockIdx.x]` rồi gọi lượt 2 một block, đúng cấu trúc hai lượt của v3. Mốc giữa hai cực: atomic mỗi warp vẫn là 2.097.152 lần, ≥ 0,84 ms, chậm hơn cả trần đọc.

(c) **Cây trong block** (`warp_sum` + `warp_part`, hoặc `cub::BlockReduce`). Một hàng chỉ 16 KB: mỗi luồng cộng 16 số trong thanh ghi, rồi 5 bước shuffle trong warp và 5 bước giữa 8 warp. Gọi `DeviceReduce` 4096 lần, mỗi lần cho một hàng, sẽ trả chi phí phóng kernel 4096 lần cho việc vài micro giây; còn atomic thì không cần, vì kết quả của hàng được dùng ngay trong block (chia exp cho tổng). Dùng bản XOR nếu mọi luồng cần tổng (Bài 10).

(d) **Atomic số nguyên, mỗi block một lần** là đủ và vẫn xác định: cộng `int` (kể cả tràn số quay vòng 2³²) không phụ thuộc thứ tự. Script dưới cộng 1.000 số nguyên 32 bit theo 5 thứ tự ngẫu nhiên và ra đúng một giá trị. Tính xác định là vấn đề của **float**, không phải của atomic.

(e) **Để CPU làm.** Chép lên GPU đã ≥ 34,1 ms; CPU OpenMP (20–30 GB/s theo kỳ vọng Lab 3) xong trong 8,9–13,4 ms. GPU chỉ thắng khi dữ liệu đã ở trên GPU hoặc được dùng lại nhiều lần, giống kết luận của tuần 11.

(f) **Đạt chuyển thành ĐẠT**: double có 53 bit định trị, ngay dưới 2²⁵ ≈ 3,36 × 10⁷ ulp là 2⁻²⁸ ≈ 3,7 × 10⁻⁹, nên cộng số < 1 không còn bị nuốt. **Cột ms không khá lên**: vẫn là 2²⁶ phép xếp hàng vào một ô, nên vẫn cỡ ≥ 26,8 ms theo giả định; double còn không rẻ trên RTX 5060 (mục 8 Bài giảng 2). Và vì thứ tự vẫn tùy lần, bit cuối của tổng double vẫn có thể đổi. Sửa độ chính xác không sửa được tranh chấp.

```python
# b12_chon.py - uoc luong chi phi cho cac cach gop tong, n = 2^26 float (Lab 3)
# Gia dinh cua Bai giang 2 muc 2: L2 xu ly 1 atomic tren CUNG mot o moi chu ky o 2,5 GHz (khong phai so do)
n, F, BW = 1 << 26, 2.5e9, 448e9
tran = 4 * n / BW
for ten, k in (("atomic moi phan tu (v0)", n), ("atomic moi warp", n // 32),
               ("atomic moi block 256", n // 256), ("atomic moi block, grid 180", 180)):
    t = k / F
    print(f"{ten:28s}: {k:11,d} atomic -> >= {t*1e3:8.4f} ms = {t/tran:8.3f} lan tran doc {tran*1e3:.3f} ms")
print(f"CPU OpenMP 20-30 GB/s (Lab 3 ky vong): {4*n/30e9*1e3:.1f}-{4*n/20e9*1e3:.1f} ms;"
      f" H2D 256 MiB o 7,88 GB/s >= {4*n/7.88e9*1e3:.1f} ms")
# softmax 1 hang 4096 float: du lieu bao nhieu, cay bao nhieu buoc
print(f"hang 4096 float = {4096*4} B; 1 block 256 luong: moi luong {4096//256} so trong thanh ghi,"
      f" roi 5 buoc shuffle trong warp + 5 buoc giua 8 warp")
# so nguyen: tong cong int khong phu thuoc thu tu
import random
r1 = random.Random(1)
xs = [r1.randint(-10**9, 10**9) for _ in range(1000)]
r = random.Random(2)
tong = set()
for _ in range(5):
    p = xs[:]; r.shuffle(p)
    s = 0
    for v in p: s = (s + v) & 0xFFFFFFFF      # cong int 32 bit (tran so cung quay vong nhu nhau)
    tong.add(s)
print("tong int theo 5 thu tu khac nhau:", tong)
```

Kết quả (đã chạy; một giá trị duy nhất trong tập hợp nghĩa là cả 5 thứ tự ra cùng một tổng):

```text
atomic moi phan tu (v0)     :  67,108,864 atomic -> >=  26.8435 ms =   44.800 lan tran doc 0.599 ms
atomic moi warp             :   2,097,152 atomic -> >=   0.8389 ms =    1.400 lan tran doc 0.599 ms
atomic moi block 256        :     262,144 atomic -> >=   0.1049 ms =    0.175 lan tran doc 0.599 ms
atomic moi block, grid 180  :         180 atomic -> >=   0.0001 ms =    0.000 lan tran doc 0.599 ms
CPU OpenMP 20-30 GB/s (Lab 3 ky vong): 8.9-13.4 ms; H2D 256 MiB o 7,88 GB/s >= 34.1 ms
hang 4096 float = 16384 B; 1 block 256 luong: moi luong 16 so trong thanh ghi, roi 5 buoc shuffle trong warp + 5 buoc giua 8 warp
tong int theo 5 thu tu khac nhau: {3284059656}
```

**Khác CPU ở đâu:** trên CPU, lựa chọn gần như luôn là `reduction(+:s)` hay `std::reduce`, và gộp 12 tổng riêng cách nào cũng nhanh. Trên GPU, cùng một phép tổng có ba cách đúng cho ba quy mô khác nhau (một hàng trong block, vài trăm tổng riêng, cả mảng lớn), và chọn sai quy mô có thể chậm hàng chục lần hoặc mất tính xác định.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Kernel copy hay đọc mảng chỉ đạt 50–150 GB/s dù đủ block | Luồng liền nhau đọc ô cách xa nhau: stride, đọc cột, chia đoạn liền kiểu OpenMP, hoặc chỉ đọc một trường của mảng struct | Đếm sector cho một warp trước khi viết; đánh chỉ số sao cho luồng t đọc ô t; đổi AoS sang SoA (Bài 1) |
| `ncu` báo DRAM throughput cao mà băng thông có ích thấp | DRAM kéo về cả sector 32 B cho mỗi 4 B cần dùng | So `dram__bytes_read.sum` với số byte có ích; hệ số lãng phí trên 1 là lỗi coalescing (Bài 11) |
| Bản dùng shared chậm hơn mong đợi, bộ đếm bank conflict rất lớn | Đọc cột của `tile[32][32]` hay stride chẵn trong shared: nhiều luồng cùng bank, khác địa chỉ | Đệm thành chiều rộng lẻ, thường là `tile[32][33]`; đệm 36 hay 48 vẫn còn conflict (Bài 2) |
| Occupancy thấp dù đã giảm thanh ghi | Giới hạn thật là shared mỗi block hoặc số block tối đa, không phải thanh ghi | Tính cả bốn giới hạn và lấy nhỏ nhất; kiểm bằng `cudaOccupancyMaxActiveBlocksPerMultiprocessor` (Bài 3) |
| Achieved occupancy khoảng 16% trong khi theoretical 100%, DRAM và SM đều thấp | Grid quá nhỏ, ví dụ mỗi SM một block 256 luồng: thiếu byte đang bay | Grid = số SM × số block sống được mỗi SM (180 cho reduce v3); định luật Little cần khoảng 153 KB đang bay (Bài 11) |
| Băng thông đo được vượt 448 GB/s (ví dụ nhanh hơn 0,599 ms với 2²⁶ float) | Đo sai: thiếu `cudaEventSynchronize`, kernel không chạy, hoặc dữ liệu nhỏ hơn L2 32 MB | Tính trần bằng số byte / 448 GB/s trước khi đo; kiểm cột Đạt; đo DRAM bằng dữ liệu lớn hơn L2 nhiều lần (Bài 4) |
| Tổng float đứng yên ở đúng 16777216, sai 50% | Cộng dồn vào một biến float (CPU tuần tự hoặc v0 atomicAdd); từ 2²⁴ ulp = 2 nên cộng số nhỏ hơn 1 bị nuốt | Cộng theo cây, nhiều tổng riêng, hoặc Kahan; tính đáp án bằng double và so bằng sai số tương đối 10⁻⁶ (Bài 5) |
| Kahan cho kết quả y như cộng thường, hoặc cộng thường bỗng đúng một cách khó hiểu | Biên dịch với `-ffast-math`, `-Ofast` hoặc `--use_fast_math`: compiler rút gọn phần bù và đổi thứ tự cộng | Bỏ các cờ đó ở code cần độ chính xác; kiểm lại bằng ví dụ cộng 1,0 vào 2²⁴ (Bài 8) |
| Tổng của reduction sai thỉnh thoảng, đổi khi đổi kích thước block hay đổi máy | Thiếu `__syncthreads()` sau bước nạp shared: warp này đọc ô warp khác chưa ghi | Đặt `__syncthreads()` sau bước nạp và cuối mỗi vòng cây; kiểm bằng `compute-sanitizer --tool racecheck` (Bài 9) |
| Chương trình treo hoặc sai ngẫu nhiên ở vòng cây | `__syncthreads()` nằm trong `if (tid < s)`: một phần block không bao giờ tới vạch | Đưa `__syncthreads()` ra ngoài `if`, để mọi luồng gọi nó tại cùng một chỗ (Bài 9) |
| Warp cuối cho tổng lạ khi n không chia hết cho 32; kết quả đổi giữa các máy | Gọi `__shfl_down_sync(0xffffffff, ...)` bên trong `if (i < n)`: lane có trong mask nhưng không gọi lệnh | Lane thừa nạp 0 và vẫn gọi shuffle ở ngoài `if`; không `return` sớm trước shuffle (Bài 10) |
| Chỉ lane 0 có trung bình đúng, các lane khác ghi ra số sai | Dùng kết quả `__shfl_down_sync` ở mọi lane, trong khi chỉ lane 0 giữ tổng | Dùng `__shfl_xor_sync`, hoặc phát lại từ lane 0 bằng `__shfl_sync(mask, v, 0)`; chia cho số phần tử thật của warp (Bài 10) |

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm: Câu 1–5 bám Bài giảng 1 (bộ nhớ và roofline), Câu 6–11 bám Bài giảng 2 và Lab 3, Câu 12 nối về lộ trình AI tuần 12. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu hỏi "vì sao", không lặp bài tính ở mục Bài tập. Mỗi đáp án đều chỉ ra GPU khác CPU ở chỗ nào. Mọi con số lấy từ hai bài giảng và Lab 3.

### Câu 1. L1 của GPU chậm hơn L1 của CPU gần 10 lần. Vậy vì sao GPU vẫn nhanh hơn, và vì sao cách dùng bộ nhớ lại quyết định tốc độ kernel?

**Đáp án mẫu.** GPU không thắng nhờ từng lần đọc nhanh: L1 khoảng 14 ns so với 1,5 ns của CPU (ước lượng), còn DRAM hai bên cùng cỡ vài trăm ns. Nó thắng nhờ băng thông 448 GB/s và hàng nghìn warp cùng chờ, để khoảng 153 KB dữ liệu luôn đang bay trên cả chip. Phần lớn kernel chỉ làm vài phép tính cho mỗi byte đọc vào, nên thời gian chạy gần bằng số byte qua DRAM chia băng thông; bớt byte thừa là cách chính để nhanh hơn. Trên CPU, cache lớn cho mỗi luồng và bộ nạp trước (prefetch) tự lo phần lớn việc đó. Trên GPU, luồng nào đọc ô nào và dữ liệu nằm ở tầng nào là việc của người viết kernel.

### Câu 2. Coalescing là gì? Vì sao cách chia mảng thành đoạn liền cho mỗi luồng, vốn tốt trên CPU, lại chậm trên GPU?

**Đáp án mẫu.** Coalescing là khi 32 luồng của một warp, trong cùng một lệnh đọc, chạm 32 ô liền nhau, nên phần cứng gom lại thành ít sector 32 byte nhất (4 sector cho 32 float). Trên CPU, "đọc liền nhau" là chuyện của một luồng theo thời gian: vòng lặp sau dùng phần còn lại của cache line 64 byte mà vòng trước đã kéo về. Trên GPU, đó là chuyện của các luồng cạnh nhau ở cùng một lệnh. Chia đoạn liền kiểu OpenMP (luồng 0 làm phần tử 0–99, luồng 1 làm 100–199) khiến hai luồng cạnh nhau cách nhau 100 ô: mỗi luồng một sector riêng, chỉ dùng 4 trong 32 byte kéo về. Vì vậy trên GPU dùng grid-stride, để luồng t và t + 1 luôn đọc hai ô cạnh nhau.

### Câu 3. Shared memory khác cache của CPU ở đâu? Bank conflict là gì, và vì sao cả warp đọc cùng một ô lại không bị?

**Đáp án mẫu.** Cache CPU tự quyết giữ dữ liệu nào; shared memory là vùng nhớ nhanh do kernel tự chép vào, tự đồng bộ bằng `__syncthreads()`, và chỉ block đó thấy. CPU không có vùng tương đương, nên chuyển vị trên CPU chỉ cần chia ô cho vừa L1, không phải chép tay. Shared chia thành 32 bank, float thứ k nằm ở bank k mod 32; nhiều luồng trong một lệnh chạm cùng bank nhưng khác địa chỉ thì phải xếp hàng, đó là bank conflict (đọc cột của `tile[32][32]` mất 32 lượt, thêm một cột đệm là hết). Nhiều luồng đọc cùng một địa chỉ thì được phát chung (broadcast) trong một lượt, nên không tính là xung đột. Bank là thứ người viết kernel GPU phải tự tính; trên CPU không ai phải nghĩ tới.

### Câu 4. Occupancy cao hơn có luôn làm kernel nhanh hơn không?

**Đáp án mẫu.** Không. Occupancy là số warp sống chia số tối đa (48 mỗi SM trên RTX 5060); nó cần đủ cao để luôn có warp khác chạy khi một warp chờ bộ nhớ, nhưng qua ngưỡng đó thì không lợi thêm. Kernel kiểu FlashAttention bị chặn bởi shared ở khoảng 2 block mỗi SM mà vẫn nhanh, vì nó bớt hẳn số byte qua DRAM; còn ép `__launch_bounds__` để tăng occupancy có thể làm thanh ghi tràn ra local memory và chậm hơn. Khi đo, phải nhìn occupancy achieved trong ncu chứ không chỉ con số theoretical. Trên CPU không có câu hỏi này: số luồng phần cứng cố định (12 trên Ryzen 5 4600G), không đổi theo số thanh ghi hay số byte shared mà code dùng.

### Câu 5. Nhìn roofline, làm sao biết một kernel nên tối ưu phía nào? Vì sao Tensor Core không giúp vadd hay decode batch 1?

**Đáp án mẫu.** Trục ngang là cường độ tính toán I (FLOP trên mỗi byte DRAM), trần là min(đỉnh tính, I × 448 GB/s), điểm gãy FP32 khoảng 43 FLOP/byte. Kernel nằm bên trái điểm gãy, trên đoạn xiên, là bị chặn bởi bộ nhớ: muốn nhanh hơn thì đọc ít byte hơn cho cùng số phép, hoặc đẩy số đo lên sát đường xiên bằng coalescing. Tensor Core chỉ nâng mái ngang, nên vadd (I ≈ 0,083), reduction (0,25) và decode batch 1 (khoảng 4) không nhanh thêm chút nào. Kernel đã đạt 80–90% trần thì nên dừng tối ưu. Roofline dùng được cho cả CPU, nhưng trên CPU cache lớn tự nâng I thật lên một phần; trên GPU, dịch điểm sang phải (tiling) là việc của người viết kernel.

### Câu 6. Vì sao tính tổng một mảng là bài khó trên GPU, trong khi trên CPU chỉ cần một dòng pragma?

**Đáp án mẫu.** Cộng tuần tự là chuỗi N − 1 phép phụ thuộc nhau; muốn song song phải đổi sang cây log₂ N vòng, và các vòng phải chờ nhau. Trên CPU, `reduction(+:s)` của OpenMP cho mỗi luồng một tổng riêng rồi gộp 12 số, làm cách nào cũng nhanh. Trên GPU có hàng chục nghìn luồng, nên chính việc gộp là bài toán: phải xây cây trong shared, `__syncthreads()` chỉ đồng bộ trong một block, và cần thêm một lượt kernel (hoặc atomic) để gộp giữa các block. Atomic vào một ô thì đúng nhưng mọi phép xếp hàng, nên chậm tỉ lệ với N. Thêm nữa, reduction bị chặn bởi bộ nhớ, nên mọi lệnh không phải "đọc và cộng" (đồng bộ, luồng ngồi chơi) đều kéo kernel xa khỏi trần 448 GB/s.

### Câu 7. Ở bản 1 (interleaved), luồng nghỉ không làm gì mà vẫn tốn thời gian. Vì sao? Bản 2 (sequential addressing) sửa được những gì?

**Đáp án mẫu.** Ở bản 1, luồng làm việc là các luồng có `tid` chia hết cho 2s, rải đều trong cả 8 warp; warp nào còn một luồng làm thì cả warp vẫn chạy đủ lệnh, nên tốn 47 lượt warp cho việc chỉ cần khoảng 12. Bản 1b dồn luồng làm việc lại nên hết divergence, nhưng luồng t ghi ô 2st nên sinh bank conflict tới 8-way. Bản 2 đảo chiều vòng lặp (s = 128, 64, ..., 1, luồng t cộng ô t + s): luồng làm việc là một đoạn liền từ luồng 0, nên warp hoặc đầy việc hoặc nghỉ hẳn và được bỏ qua, còn 32 luồng của một warp đọc 32 ô liền nhau ở 32 bank khác nhau. Chỗ bản 2 còn phí là nửa số luồng ngồi chơi ngay bước đầu, việc của bản 3. Trên CPU, chọn luồng nào nghỉ không tốn gì vì mỗi lõi có dòng lệnh riêng, và cũng không có bank; trên GPU, cách chọn đó quyết định tốc độ.

### Câu 8. Warp shuffle là gì, và vì sao nó thay được shared memory ở 32 luồng cuối?

**Đáp án mẫu.** `__shfl_down_sync` cho một luồng đọc thẳng thanh ghi của luồng khác trong cùng warp bằng một lệnh, với đồng bộ nằm sẵn trong lệnh. Ở cuối cây, giá trị cần cộng đã nằm trong thanh ghi của luồng bên cạnh, nên 5 lệnh shuffle (offset 16, 8, 4, 2, 1) thay cho các vòng ghi shared, `__syncwarp()`, đọc lại; sau đó chỉ lane 0 giữ tổng đúng. Mọi luồng có bit trong mask phải tới được lệnh, nên không gọi nó bên trong `if (i < n)`. CPU cũng có lệnh xáo các ô trong một thanh ghi AVX2, nhưng đó là 8 ô của một luồng; trên GPU, shuffle trao đổi giữa 32 luồng riêng biệt, nên mới cần khái niệm mask.

### Câu 9. Slide của Harris năm 2007 bỏ đồng bộ ở warp cuối, chỉ thêm `volatile`. Vì sao từ Volta cách đó có race, và phải sửa thế nào?

**Đáp án mẫu.** Năm 2007, 32 luồng của một warp luôn chạy cùng nhịp, nên slide coi chúng tự đồng bộ với nhau. Từ Volta, các luồng trong warp có thể chạy xen kẽ, nên luồng này có thể đọc `s[tid + 16]` trước khi luồng kia ghi xong; NVIDIA gọi cách viết ngầm định đó là "unsafe". Phải tách đọc và ghi bằng `__syncwarp()`: đọc vào biến tạm, `__syncwarp()`, ghi, `__syncwarp()`; hoặc dùng warp shuffle. Trên CPU không có cấp "warp" nằm giữa luồng và cả nhóm, nên không có kiểu lỗi chạy đúng trên chip cũ mà thỉnh thoảng sai trên chip mới này. RTX 5060 là Blackwell, nên code `volatile` chép từ bài hướng dẫn cũ là code có race.

### Câu 10. Đã hiểu cả năm bản, vì sao trong code thật vẫn nên gọi `cub::DeviceReduce::Sum`?

**Đáp án mẫu.** Trên GPU, khoảng cách giữa bản tự nhiên nhất và bản tốt là khoảng 30 lần (bảng của Harris), và cách đạt bản tốt đổi theo kiến trúc: số block, số phần tử mỗi luồng, độ rộng mỗi lần đọc, chỗ đặt `__syncwarp()`. CUB được NVIDIA chỉnh và cập nhật cho từng đời GPU, nên vừa nhanh vừa đúng khi mô hình lập trình thay đổi, như chuyện `volatile` từ Volta. Nó còn hứa rõ mức tất định: run\_to\_run trên cùng một GPU. Trên CPU, thư viện reduction (`std::reduce`, `#pragma omp reduction`) chỉ là tiện ích nhỏ, tự viết vòng for cũng chỉ chậm vài lần. Tự viết để hiểu, dùng thư viện để làm, và dừng tối ưu khi đã đạt khoảng 80% băng thông.

### Câu 11. Vì sao tổng float trên GPU có thể khác CPU ở chữ số cuối, và có thể khác giữa hai lần chạy?

**Đáp án mẫu.** Cộng float không có tính kết hợp: đổi thứ tự cộng là đổi kết quả làm tròn. CPU một luồng cộng tuần tự theo một thứ tự cố định, nên lần nào cũng ra cùng một số, dù số đó kém chính xác (dừng ở 2²⁴ với n = 2²⁶). GPU buộc phải cộng theo cây vì tốc độ, nên kết quả khác CPU và thường chính xác hơn; cây cố định (hai lượt kernel, CUB run\_to\_run) thì lặp lại được trên cùng GPU, còn `atomicAdd` cộng theo thứ tự ai tới trước nên đổi giữa các lần chạy. Sang GPU đời khác vẫn có thể lệch, vì thư viện chọn cây khác theo kiến trúc. Vì vậy so kết quả bằng sai số tương đối với tham chiếu double, không bằng `==`; trong PyTorch, cần lặp lại từng bit thì bật `torch.use_deterministic_algorithms(True)`.

### Câu 12. Softmax, LayerNorm và decode batch 1 liên quan gì đến bộ nhớ và reduction của tuần này?

**Đáp án mẫu.** Softmax cần hai reduction trên mỗi hàng (max, rồi tổng các exp); LayerNorm cần hai (trung bình, phương sai). Mỗi hàng chỉ vài nghìn số nên giao cho một warp hoặc một block, và nhân của chúng là cây warp shuffle của bài này, cộng dồn bằng float32 dù input là bf16. Decode batch 1 đọc hết trọng số và KV cache cho mỗi token, I khoảng 4 FLOP/byte, nằm sâu bên trái điểm gãy; trần token/s là 448 GB/s chia số byte mỗi token, và kernel tốt là kernel đọc coalesced (mỗi warp một hàng) để đạt gần 448 GB/s. Chạy LLM bằng CPU cũng bị chặn bởi băng thông, nhưng một lõi đọc trọn một hàng liên tục và cache lớn che bớt; trên GPU, coalescing và việc giữ dữ liệu trong shared (như FlashAttention) là việc người viết kernel phải tự làm.

## Nguồn đọc thêm

Tám nguồn dưới đây đã được mở ngày 01/11/2026. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào. Lần này không mở được bản mới nhất của Kernel Profiling Guide, nên dòng Nsight Compute dẫn bản 2023.1; các mục được nêu vẫn có trong bản mới, nhưng tên metric cụ thể thì kiểm bằng `ncu --query-metrics`.

- [Mark Harris, Optimizing Parallel Reduction in CUDA (slide, PDF)](https://developer.download.nvidia.com/compute/cuda/1.1-Beta/x86_website/projects/reduction/doc/reduction.pdf): đọc cả bộ slide, khoảng 30 phút. Bảy kernel đi từ interleaved có divergence (8,054 ms) đến nhiều phần tử mỗi luồng (0,268 ms) trên G80, 4M phần tử. Đọc phần "Unrolling the Last Warp" với con mắt của Câu 9: cách đó không còn an toàn từ Volta (Câu 6, 7, 9, 10).
- [Yuan Lin, Vinod Grover, Using CUDA Warp-Level Primitives, NVIDIA Technical Blog, 2018](https://developer.nvidia.com/blog/using-cuda-warp-level-primitives/): đọc mục Synchronized Data Exchange (`__shfl_down_sync` và mask), Warp Synchronization (`__syncwarp()`), Implicit Warp-Synchronous Programming is Unsafe và Update Legacy Warp-Level Programming. Bài nói rõ Volta cho các nhánh của một warp chạy xen kẽ (Câu 8, 9).
- [Justin Luitjens, Faster Parallel Reductions on Kepler, NVIDIA Technical Blog, 2014](https://developer.nvidia.com/blog/parallelforall/faster-parallel-reductions-kepler): đọc mục Shuffle Warp Reduce, Block Reduce, Reducing Large Arrays, Atomic Power và The CUB Library. Bài dùng `__shfl_down` đời cũ, không có mask; khi chép code hãy đổi sang `__shfl_down_sync`. Mục Atomic Power ghi rõ tổng float dùng atomic "will not be bit-wise exact from run to run" (Câu 8, 10, 11).
- [NVIDIA, CUDA C++ Best Practices Guide](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html): đọc chương 10 Memory Optimizations, mục 10.2.1 Coalesced Access to Global Memory (bốn tiểu mục, từ truy cập liền nhau đến Strided Accesses), 10.2.2 L2 Cache và 10.2.3.1 Shared Memory and Memory Banks (Câu 1, 2, 3).
- [NVIDIA, Nsight Compute Kernel Profiling Guide (bản 2023.1)](https://docs.nvidia.com/nsight-compute/2023.1/ProfilingGuide/index.html): đọc mục Metrics Structure (cách đọc tên metric), phần Occupancy trong Metrics Guide ("the ratio of the number of active warps per multiprocessor to the maximum number of possible active warps") và mục Roofline Charts (Câu 4, 5).
- [NVIDIA CCCL, cub::DeviceReduce](https://nvidia.github.io/cccl/cub/api/structcub_1_1DeviceReduce.html): đọc hàm `Sum` và ví dụ gọi hai pha (lần đầu `d_temp_storage` bằng null chỉ để hỏi số byte), cùng đoạn nói về tính tất định: "run-to-run" trên cùng GPU, có thể khác giữa hai GPU khác compute capability vì kích thước tile khác (Câu 10, 11).
- [NVIDIA, Blackwell Tuning Guide (CUDA 13.4.2)](https://docs.nvidia.com/cuda/archive/13.4.2/blackwell-tuning-guide/index.html): đọc mục 1.4.1.1 Occupancy (48 warp, 32 block, 64K thanh ghi mỗi SM với compute capability 12.0; shared 128 KB mỗi SM, tối đa 99 KB mỗi block) và 1.4.2.3 Unified Shared Memory/L1/Texture Cache (Câu 3, 4).
- [Aaron Jarmusch, Nathan Graddon, Sunita Chandrasekaran, Dissecting the NVIDIA Blackwell Architecture with Microbenchmarks, arXiv 2507.10789, 2025](https://arxiv.org/abs/2507.10789v2): bài đo trên RTX 5080 và so với H100 PCIe; đọc phần về phân cấp bộ nhớ, nguồn của các số độ trễ L1, L2, DRAM ở mục 1 Bài giảng 1. Coi đó là thứ tự độ lớn cho RTX 5060, không phải số đo của máy bạn (Câu 1).
