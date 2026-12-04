# CUDA tuần 11 — CPU so với GPU và kernel đầu tiên

## Tổng quan CUDA tuần 11

Tuần này bạn chạy kernel CUDA đầu tiên trên RTX 5060 và tự đo để thấy khi nào GPU thắng CPU, khi nào thua. Cùng lúc, tuần 11 của lộ trình AI nói về tối ưu train, MFU và FlashAttention; phần CUDA cho bạn nền phần cứng để hiểu vì sao những tối ưu đó có tác dụng. Điểm cần nhớ xuyên suốt: GPU không phải "CPU nhanh hơn", mà là một kiểu máy khác, đòi cách viết code khác.

### Mục tiêu đầu ra

Cuối tuần, bạn làm được và giải thích được:

1. **GPU tối ưu thông lượng, CPU tối ưu độ trễ.** Ryzen 5 4600G có 6 lõi / 12 luồng mạnh, thực thi không theo thứ tự, dự đoán rẽ nhánh, cache L3 8 MB. RTX 5060 có 3.840 CUDA core đơn giản gom trong 30 SM. Nói được vì sao vì thế GPU chỉ có lợi khi có đủ việc song song.
2. **Đổi cách nghĩ từ vòng lặp sang lưới luồng.** Trên CPU, một luồng chạy vòng `for` qua nhiều phần tử. Trên GPU, bạn viết hàm cho **một** phần tử rồi tính chỉ số `i = blockIdx.x * blockDim.x + threadIdx.x`. Viết được kernel cộng vector có kiểm tra `if (i < n)`.
3. **SIMT khác SIMD.** AVX2 trên CPU: một lệnh xử lý 8 số float, người viết code (hoặc trình biên dịch) tự gom. GPU: warp 32 luồng chạy cùng một lệnh, phần cứng tự gom. Nói được warp divergence là gì và vì sao làm chậm.
4. **Che độ trễ bằng nhiều luồng, không bằng cache lớn.** Khi một warp chờ bộ nhớ, SM chuyển sang warp khác. Giải thích được vì sao chạy ít luồng thì GPU ngồi chờ.
5. **Hai không gian bộ nhớ.** CPU có một không gian địa chỉ; GPU có VRAM riêng, dữ liệu phải đi qua PCIe. Dùng được `cudaMalloc`, `cudaMemcpy`, `cudaFree` và nói được quy tắc: copy lên một lần, tính nhiều lần, chỉ copy kết quả về.
6. **Đo băng thông ba đường (Lab 1).** Tự đo copy host→device với bộ nhớ thường, với pinned memory (`cudaMallocHost`), và copy trong VRAM. So với hai mốc lý thuyết của máy: PCIe 3.0 x8 khoảng 8 GB/s, GDDR7 448 GB/s. Giải thích vì sao pinned nhanh hơn và vì sao PCIe chậm hơn VRAM hàng chục lần.
7. **Kernel launch bất đồng bộ.** Gọi hàm trên CPU là chạy ngay; khởi chạy kernel thì CPU đi tiếp ngay, mỗi lần khởi chạy tốn vài micro giây. Đo thời gian đúng bằng `cudaEvent` (hoặc đồng bộ trước khi bấm giờ CPU), và chỉ ra con số sai sẽ ra sao nếu quên.
8. **Kiểm tra lỗi kiểu GPU.** Lỗi kernel báo muộn, không có `print` thoải mái như CPU. Bọc mọi lệnh CUDA bằng macro kiểm tra lỗi và luôn so kết quả GPU với bản CPU.
9. **Cộng vector ba cách (Lab 2).** CPU 1 luồng, CPU 12 luồng (OpenMP), GPU; đo có và không tính thời gian copy. Kiểm chứng rằng với cộng vector, GPU (tính cả copy) thua ở mọi n, và giải thích vì sao: n nhỏ thua vì độ trễ cố định, n lớn thua vì PCIe chậm hơn RAM CPU, dù GPU có 3.840 lõi.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| C cơ bản: con trỏ, mảng, `malloc`/`free` | Điều kiện của phần CUDA; chưa biết thì dành thêm 1 tuần học C trước | Cấp phát mảng host, `cudaMalloc` trả về con trỏ device |
| Biên dịch bằng dòng lệnh | Như trên | Chạy `nvcc` thay cho `gcc` |
| Số byte mỗi kiểu số (float 4 byte, bf16 2 byte) | Lộ trình AI, tuần 11 Bài giảng 2 | Tính số byte phải đọc/ghi để ra GB/s trong Lab 1–2 |
| GPT nhỏ đã chạy trên RTX 5060 | Lộ trình AI, Phần 0 và Lab 5 | Máy đã có driver và GPU chạy được; tuần 15 đưa kernel vào model này |
| Băng thông là byte mỗi giây | Không cần học trước, Bài giảng 1 giải thích | So số đo với 8 GB/s (PCIe) và 448 GB/s (VRAM) |

Trên Mac M3 không có CUDA: đọc được toàn bộ phần lý thuyết và code, nhưng mọi lab GPU chạy trên PC. Trước buổi 1, cài trên PC Ubuntu 24.04 (hoặc WSL2), CUDA Toolkit 12.8 trở lên (12.8 là bản đầu tiên hỗ trợ sm\_120; nên dùng 13.x) và driver NVIDIA đủ mới cho bản đó (≥ 570 với 12.8, ≥ 580 với 13.x); kiểm tra bằng `nvcc --version` và `nvidia-smi`.

### Bản đồ khái niệm

Cột giữa là đặc trưng riêng của GPU, tức chỗ bạn không thể mang thói quen viết code CPU sang.

| Khái niệm tuần này | Đặc trưng riêng so với CPU | Nối với lộ trình AI tuần 11 và CUDA tuần sau |
| --- | --- | --- |
| Tối ưu độ trễ và tối ưu thông lượng | CPU: ít lõi mạnh làm xong một việc thật nhanh. GPU: rất nhiều lõi đơn giản, mỗi việc chậm nhưng tổng lượng việc lớn | MFU (AI tuần 11) đo GPU dùng được bao nhiêu phần sức tính, chỉ cao khi đủ việc song song |
| SM, warp 32 luồng, SIMT | Phần cứng gom 32 luồng chạy chung một lệnh; CPU dùng SIMD (AVX2, 8 float) do code hoặc trình biên dịch gom | Warp divergence, warp shuffle ở CUDA tuần 12 |
| Che độ trễ bằng đa luồng | CPU dựa vào cache lớn nhiều tầng; GPU cache nhỏ, chuyển warp khi chờ bộ nhớ | Occupancy ở CUDA tuần 12 |
| Kernel, `__global__`, lưới block × thread | Vòng lặp biến thành lưới luồng; mỗi luồng tự tính chỉ số của mình | Mọi kernel từ Lab 3 đến Lab 8 |
| Host và device, `cudaMalloc`, `cudaMemcpy` | Hai không gian bộ nhớ; dữ liệu đi qua PCIe 3.0 x8 khoảng 8 GB/s, chậm hơn VRAM khoảng 50 lần | Giữ weight và activation trên GPU suốt bước train; `.to("cuda")` trong PyTorch là một lần copy như vậy |
| Pinned memory, stream | Bộ nhớ host bị khoá trang để GPU đọc thẳng; stream cho copy chạy chồng với tính | DataLoader `pin_memory=True` khi tối ưu train |
| Băng thông VRAM 448 GB/s | DDR4-3200 kênh đôi của 4600G khoảng 51 GB/s lý thuyết; GDDR7 nhanh hơn khoảng 9 lần nhưng chỉ có 8 GB | Roofline ở CUDA tuần 12; FlashAttention (AI tuần 11) nhanh nhờ đọc VRAM ít hơn |
| Kernel launch bất đồng bộ | Gọi hàm CPU chạy ngay; kernel được xếp hàng, mỗi lần khởi chạy tốn vài micro giây | Kernel fusion, `torch.compile`; nhiều kernel nhỏ làm MFU thấp |
| `cudaEvent`, kiểm tra lỗi | Phải đồng bộ trước khi đo; lỗi kernel báo muộn | Nsight Systems ở CUDA tuần 15 |
| OpenMP trên CPU | Song song kiểu CPU: 12 luồng, mỗi luồng một đoạn vòng lặp | Mốc so sánh công bằng cho GPU trong mọi lab |

### Lịch hai buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bài giảng 1: kiến trúc CPU và GPU. Bài giảng 2 phần đầu: host/device, kernel, chỉ số. Cài CUDA Toolkit, chạy `deviceQuery`, biên dịch và chạy `s2_vec_add.cu` | Đọc trên MacBook; cài và chạy trên PC | PMPP chương 1–2; mục "Đặc trưng riêng" và "Mô hình lập trình CUDA" ở tab Tổng quan | Bảng thông số `deviceQuery` (số SM, shared memory mỗi block, số thanh ghi); `s2_vec_add.cu` chạy đúng | 2,5 |
| 2 | Bài giảng 2 phần sau: kiểm tra lỗi, `cudaEvent`, pinned memory, stream. Lab 1 đo băng thông, Lab 2 cộng vector CPU/OpenMP/GPU. Làm bài tập và câu hỏi tự kiểm tra | PC | [CUDA C++ Best Practices Guide](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/), mục truyền dữ liệu host–device và pinned memory; Hướng dẫn lab | Bảng 3 con số băng thông của Lab 1; bảng thời gian theo n của Lab 2 và nhận xét vì sao GPU (tính cả copy) không thắng ở n nào | 2,5 |

Mẹo phân bổ: ở buổi 1, cài toolkit trước rồi mới đọc, vì tải và cài có thể lâu. Ở Lab 1 và Lab 2, chạy mỗi phép đo vài lần, bỏ lần đầu (lần đầu gồm cả chi phí khởi tạo CUDA), và ghi rõ con số có hay không tính thời gian copy; trộn hai loại số là lỗi hay gặp nhất của tuần này.

## Bài giảng 1 — CPU và GPU: hai triết lý thiết kế

Mục tiêu: sau bài này bạn giải thích được vì sao CPU làm **một** việc xong nhanh nhất, còn GPU làm **hàng chục nghìn** việc cùng lúc, và vì sao điều đó bắt bạn viết code GPU theo cách khác hẳn. Mọi số liệu lấy theo hai linh kiện trong PC của khóa học: CPU Ryzen 5 4600G và GPU RTX 5060.

Code C trong bài chạy được trên máy có `gcc`; các số đo dán vào là của **máy sandbox** (Intel Xeon ảo hoá, 2 lõi, 7 GB RAM), không phải PC của bạn. Chạy lại trên PC để có số của mình.

### 1. Độ trễ và thông lượng

**Vì sao cần:** "nhanh" có hai nghĩa. Một là **độ trễ** (latency): một việc mất bao lâu từ lúc bắt đầu đến lúc xong. Hai là **thông lượng** (throughput): mỗi giây xong được bao nhiêu việc. CPU tối ưu cái thứ nhất, GPU tối ưu cái thứ hai. Không tách được hai nghĩa này thì không hiểu vì sao GPU "chậm" khi chạy một phép tính nhưng "nhanh" khi chạy một triệu phép.

**Trực giác:** đi từ Hà Đông vào trung tâm, xe máy chở 1 người, xe buýt chở 50 người. Xe máy tới sớm hơn (độ trễ thấp). Xe buýt chậm hơn mỗi chuyến nhưng một giờ chở được nhiều người hơn hẳn (thông lượng cao). CPU là xe máy, GPU là đội xe buýt. Chở một người thì gọi xe máy; chở cả trường thì gọi xe buýt.

**Ví dụ tính tay — định luật Little:** một quán phở, mỗi khách ngồi trung bình 20 phút, cứ mỗi phút có 3 khách vào. Hỏi lúc nào cũng có bao nhiêu khách trong quán?

1. Độ trễ (thời gian một khách ở trong quán) = 20 phút.
2. Thông lượng (khách vào, cũng là khách ra, mỗi phút) = 3 khách/phút.
3. Số khách đang ngồi = 20 × 3 = **60 khách**. Quán chỉ có 30 ghế thì không thể phục vụ 3 khách/phút, dù bếp nấu nhanh đến đâu.

Điều này áp dụng y hệt cho bộ nhớ: muốn đạt băng thông B khi mỗi lần đọc mất độ trễ L, phải có L × B byte **đang trên đường đi** cùng lúc. Không đủ "ghế" (yêu cầu đọc đang chờ), băng thông không lên được.

**Công thức:**

```latex
N_{\text{đang làm}} = L \times X \qquad (L = \text{độ trễ},\; X = \text{thông lượng})
```

**Code** (python thuần, chạy trong vài mili giây):

```python
# little.py — định luật Little: số việc đang làm = độ trễ x thông lượng
def in_flight(latency_s, throughput_per_s):
    return latency_s * throughput_per_s

# Quán phở: mỗi khách ngồi 20 phút, khách vào 3 người/phút
print("khach dang ngoi trong quan:", in_flight(20, 3))

# Bộ nhớ CPU sandbox (số đo ở mục 7): 35,1 GB/s, độ trễ 221 ns
b = in_flight(221e-9, 35.1e9)
print(f"CPU sandbox: {b:,.0f} byte dang bay = {b/64:,.0f} dong cache 64 B")
```

Kết quả thật (máy sandbox):

```bash
khach dang ngoi trong quan: 60
CPU sandbox: 7,757 byte dang bay = 121 dong cache 64 B
```

Nghĩa là để kéo được 35 GB/s, CPU sandbox phải cùng lúc chờ khoảng 121 dòng cache. Một luồng chạy vòng lặp bình thường không tự tạo ra nhiều yêu cầu chờ như vậy; CPU nhờ bộ prefetch phần cứng đoán trước và đọc sẵn. GPU giải bài toán này theo cách khác: có thật nhiều luồng, mỗi luồng gửi một yêu cầu (mục 5).

**Liên hệ LLM/AI:** khi chat với một model, "thời gian ra token đầu tiên" là độ trễ; "token/giây cho cả máy chủ" là thông lượng. Máy chủ gom nhiều người dùng vào một batch để tăng thông lượng, đổi lại mỗi người chờ lâu hơn một chút. Đó là cùng một đánh đổi xe máy hay xe buýt.

### 2. CPU: ít lõi mạnh, làm một việc xong thật nhanh

**Vì sao cần:** hầu hết code bạn từng viết (Python, C, web) là một chuỗi bước nối tiếp: bước sau cần kết quả bước trước, có nhiều `if`, nhiều lần gọi hàm. CPU được thiết kế để loại code này chạy nhanh mà bạn không phải nghĩ về phần cứng. Biết CPU đã làm hộ bạn những gì thì mới thấy GPU **không** làm hộ những gì.

**Trực giác:** mỗi lõi CPU là một đầu bếp giỏi có bốn trợ thủ vô hình:

- **Cache lớn:** tủ lạnh nhỏ ngay cạnh bếp, chứa đồ hay dùng, để ít phải ra chợ (RAM).
- **Dự đoán rẽ nhánh:** gặp `if`, CPU đoán trước nhánh nào sẽ xảy ra và làm luôn, không chờ. Đoán sai thì bỏ việc đã làm và làm lại.
- **Thực thi ngoài thứ tự** (out-of-order): lệnh đang chờ dữ liệu thì tạm gác lại, làm trước lệnh phía sau đã đủ dữ liệu.
- **SIMD** (AVX2): một lệnh xử lý cùng lúc 8 số float 32 bit, như một con dao thái 8 củ một lượt (mục 4).

Các trợ thủ này tốn rất nhiều diện tích chip. Vì vậy CPU chỉ có vài lõi.

**Ví dụ số thật — Ryzen 5 4600G** (theo [TechPowerUp CPU Database](https://techpowerup.com/cpu-specs/ryzen-5-4600g.c2319); trang sản phẩm của AMD không mở được khi soạn, bạn tự đối chiếu trên amd.com):

| Thông số | Giá trị |
| --- | --- |
| Kiến trúc | Zen 2 (Renoir) |
| Lõi / luồng | 6 / 12 (SMT: 2 luồng mỗi lõi) |
| Xung | 3,7 GHz cơ bản, tối đa 4,2 GHz |
| Cache | L1 64 KB/lõi, L2 512 KB/lõi, L3 8 MB dùng chung |
| Bộ nhớ | DDR4-3200, kênh đôi |
| SIMD | AVX2, FMA3 (không có AVX-512) |
| PCIe | Gen 3 |

**Ví dụ tính tay — băng thông RAM lý thuyết:**

1. DDR4-3200 truyền 3200 triệu lần/giây trên mỗi kênh.
2. Mỗi lần truyền 64 bit = 8 byte, vậy một kênh = 3200 × 10⁶ × 8 = 25,6 GB/s.
3. Hai kênh: 2 × 25,6 = **51,2 GB/s**. Con số này là trần; đo thật luôn thấp hơn.

Ghi nhớ tổng số cache của CPU: 6 × (64 + 512) KB + 8 MB ≈ 11,4 MB, phục vụ chỉ 12 luồng. Mỗi luồng được chia khoảng 1 MB cache. Mục 6 sẽ thấy GPU chia nhỏ hơn thế rất nhiều.

**Code** (C, thấy tận mắt dự đoán rẽ nhánh và SIMD; phần (b) dùng lại ở mục 4):

```c
// branch_simd.c — (a) dự đoán rẽ nhánh của CPU, (b) SIMD AVX2: 1 lệnh cộng 8 float
// Biên dịch: gcc -O1 -fno-if-conversion -fno-if-conversion2 -mavx2 branch_simd.c -o branch_simd
// (hai cờ -fno-if-conversion giữ nguyên lệnh nhảy, không cho gcc đổi if thành cmov)
// Chạy: ./branch_simd
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <immintrin.h>

static double now(void) {
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}
static int cmp(const void *a, const void *b) { return *(const int *)a - *(const int *)b; }

static long sum_big(const int *x, int n) {        // có một nhánh if
    long s = 0;
    for (int i = 0; i < n; i++)
        if (x[i] >= 128) s += x[i];
    return s;
}

int main(void) {
    const int n = 1 << 24;                       // 16,7 triệu số
    int *x = malloc(n * sizeof(int));
    srand(1);
    for (int i = 0; i < n; i++) x[i] = rand() % 256;

    double t = now(); long s1 = sum_big(x, n); double t_rand = now() - t;
    qsort(x, n, sizeof(int), cmp);              // cùng dữ liệu, chỉ đổi thứ tự
    t = now(); long s2 = sum_big(x, n); double t_sort = now() - t;
    printf("(a) if tren du lieu ngau nhien: %6.1f ms (tong %ld)\n", t_rand * 1e3, s1);
    printf("    if tren du lieu da sap xep: %6.1f ms (tong %ld)\n", t_sort * 1e3, s2);

    // (b) cộng hai mảng float: vô hướng vs AVX2 (8 float / lệnh)
    const int m = 1 << 12;                       // 16 KB mỗi mảng: nằm gọn trong L1
    float *a = aligned_alloc(32, m * 4), *b = aligned_alloc(32, m * 4), *c = aligned_alloc(32, m * 4);
    for (int i = 0; i < m; i++) { a[i] = 1.0f; b[i] = 2.0f; }
    const int reps = 20000;

    t = now();
    for (int r = 0; r < reps; r++) {
        for (int i = 0; i < m; i++) c[i] = a[i] + b[i];
        __asm__ volatile("" ::: "memory");      // không cho compiler bỏ vòng lặp
    }
    double t_scalar = now() - t;

    t = now();
    for (int r = 0; r < reps; r++) {
        for (int i = 0; i < m; i += 8) {
            __m256 va = _mm256_load_ps(a + i), vb = _mm256_load_ps(b + i);
            _mm256_store_ps(c + i, _mm256_add_ps(va, vb));
        }
        __asm__ volatile("" ::: "memory");
    }
    double t_avx = now() - t;
    printf("(b) cong vo huong: %6.1f ms | AVX2: %6.1f ms | nhanh hon %.1f lan (c[0]=%.0f)\n",
           t_scalar * 1e3, t_avx * 1e3, t_scalar / t_avx, c[0]);
    return 0;
}
```

Kết quả thật (máy sandbox, hai lần chạy):

```bash
(a) if tren du lieu ngau nhien:   78.4 ms (tong 1606854552)
    if tren du lieu da sap xep:   23.4 ms (tong 1606854552)
(b) cong vo huong:   29.5 ms | AVX2:    4.6 ms | nhanh hon 6.4 lan (c[0]=3)
(a) if tren du lieu ngau nhien:   63.2 ms (tong 1606854552)
    if tren du lieu da sap xep:   20.3 ms (tong 1606854552)
(b) cong vo huong:   24.2 ms | AVX2:    3.4 ms | nhanh hon 7.2 lan (c[0]=3)
```

Cùng dữ liệu, cùng tổng, nhưng bản đã sắp xếp nhanh hơn khoảng 3 lần. Lý do: với dữ liệu ngẫu nhiên, CPU đoán `x[i] >= 128` sai khoảng một nửa số lần và phải bỏ việc đã làm. Dữ liệu đã sắp xếp thì nhánh là "sai, sai, ..., đúng, đúng", gần như luôn đoán trúng. Nếu bỏ hai cờ `-fno-if-conversion`, gcc thay `if` bằng lệnh chọn `cmov` không rẽ nhánh, và hai bản chạy gần bằng nhau (sandbox đo được 36,6 và 36,2 ms).

**Liên hệ LLM/AI:** tokenizer, đọc file, chuẩn bị batch, lịch trình request trong máy chủ LLM đều là code nhiều nhánh, từng bước. Chúng chạy trên CPU. Nếu CPU làm không kịp, GPU ngồi chờ: đây là lỗi "CPU-bound" bạn sẽ tìm ra bằng Nsight Systems ở tuần 15.

### 3. GPU: nhiều lõi đơn giản gom trong SM

**Vì sao cần:** khi viết CUDA, bạn không viết cho "một GPU" chung chung. Bạn viết cho một con chip có số SM cụ thể, số thanh ghi cụ thể, số luồng tối đa cụ thể. Chọn số block, số luồng mỗi block, lượng shared memory đều dựa vào các con số này.

**Trực giác:** GPU bỏ gần hết ba trợ thủ đầu của CPU (cache lớn, dự đoán rẽ nhánh, chạy ngoài thứ tự) và dành diện tích đó cho rất nhiều bộ tính toán đơn giản. Thay vì 6 đầu bếp giỏi, bạn có 30 bếp ăn tập thể, mỗi bếp 128 người phụ bếp làm theo khẩu lệnh.

- **SM** (Streaming Multiprocessor): một "bếp". Có thanh ghi, bộ nhớ L1/shared riêng, và bộ lập lịch warp. Mỗi block luồng bạn khởi chạy sẽ nằm trọn trên một SM.
- **CUDA core**: một "phụ bếp". Mỗi chu kỳ làm được một phép FMA float32 (nhân rồi cộng, a × b + c). Không phải một "lõi" theo nghĩa CPU: nó không tự chạy chương trình riêng.
- **Tensor Core**: bộ chuyên nhân ma trận nhỏ ở kiểu số thấp (FP16, BF16, FP8, FP4). Một lệnh nhân cả một ô ma trận, nên nhanh hơn CUDA core rất nhiều cho matmul. Tuần 13 dùng tới.

**Ví dụ số thật — RTX 5060:**

| Thông số | Giá trị | Nguồn |
| --- | --- | --- |
| Kiến trúc | Blackwell, compute capability 12.0 | [NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/) |
| SM | 30 | [Wikipedia, bảng RTX 50](https://en.wikipedia.org/wiki/GeForce_RTX_50_series) |
| Mỗi SM | 128 CUDA core, 4 Tensor Core thế hệ 5, thanh ghi 256 KB, L1/shared 128 KB | [Whitepaper RTX Blackwell](https://images.nvidia.com/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf) |
| Tổng | 3.840 CUDA core, 120 Tensor Core | NVIDIA, Wikipedia |
| Xung | 2,28 GHz cơ bản, 2,50 GHz boost | NVIDIA |
| Bộ nhớ | 8 GB GDDR7, bus 128 bit, 28 Gb/s, **448 GB/s** | [Guru3D](https://www.guru3d.com/review/geforce-rtx-5060-8gb-review/page-2/) |
| Luồng tối đa mỗi SM | 48 warp = 1.536 luồng | [Blackwell Tuning Guide](https://docs.nvidia.com/cuda/blackwell-tuning-guide/index.html), [CUDA Programming Guide](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html) |
| Kết nối | PCIe 5.0 x8 (PC khóa học chạy ở PCIe 3.0 x8 vì CPU chỉ có Gen 3) | Guru3D |

Whitepaper chỉ mô tả chip GB202/GB203/GB205; RTX 5060 dùng chip GB206 cùng kiến trúc SM. 30 × 128 = 3.840 và 30 × 4 = 120 khớp với số NVIDIA công bố. NVIDIA còn ghi 614 "AI TOPS"; đó là số của Tensor Core ở kiểu số thấp, không so trực tiếp được với TFLOP/s float32 bên dưới.

**Ví dụ tính tay:**

1. Sức tính float32 đỉnh = 3.840 core × 2 phép (FMA) × 2,50 × 10⁹ chu kỳ/giây = **19,2 TFLOP/s**.
2. Số luồng sống cùng lúc = 30 SM × 1.536 = **46.080 luồng**. CPU 4600G: 12. Gấp khoảng 3.800 lần.
3. Điểm gãy = 19,2 × 10¹² / 448 × 10⁹ ≈ **43 FLOP/byte**: mỗi byte đọc từ VRAM phải được dùng cho khoảng 43 phép tính thì lõi mới bận hết. Ít hơn, lõi ngồi chờ bộ nhớ.

**Công thức:**

```latex
\text{FLOP/s}_{\text{đỉnh}} = \text{số SM} \times \text{core/SM} \times 2 \times f_{\text{xung}}, \qquad I_{\text{gãy}} = \frac{\text{FLOP/s}_{\text{đỉnh}}}{\text{băng thông}}
```

**Code** (python thuần):

```python
# gpu_peak.py — các con số chính của RTX 5060 suy ra từ thông số công bố
SM, CORE_PER_SM, GHZ, BW = 30, 128, 2.50, 448e9   # BW: byte/giây
MAX_THREADS_PER_SM = 1536                         # compute capability 12.0

cores = SM * CORE_PER_SM
fp32 = cores * 2 * GHZ * 1e9                      # FMA = 2 phép / chu kỳ
print(f"CUDA core        : {cores}")
print(f"FP32 dinh        : {fp32/1e12:.1f} TFLOP/s")
print(f"Diem gay roofline: {fp32/BW:.1f} FLOP/byte")
print(f"Luong cung luc   : {SM*MAX_THREADS_PER_SM:,} (CPU 4600G: 12)")
```

Kết quả thật:

```bash
CUDA core        : 3840
FP32 dinh        : 19.2 TFLOP/s
Diem gay roofline: 42.9 FLOP/byte
Luong cung luc   : 46,080 (CPU 4600G: 12)
```

Trên PC, chạy `deviceQuery` (trong repo [cuda-samples](https://github.com/NVIDIA/cuda-samples)) để đọc số SM, xung, kích thước L2 do driver báo. Bài giảng 2 và Lab 1 dùng các con số đó.

**Liên hệ LLM/AI:** 19,2 TFLOP/s là trần khi dùng CUDA core với float32. Train và chạy LLM dùng BF16/FP8/FP4 trên Tensor Core nên trần cao hơn nhiều. Đó là lý do PyTorch mặc định khuyên `torch.autocast(dtype=torch.bfloat16)`: nó đưa phép nhân ma trận sang Tensor Core.

### 4. SIMD của CPU so với SIMT của GPU: warp và warp divergence

**Vì sao cần:** cả CPU và GPU đều "một lệnh, nhiều dữ liệu". Khác nhau ở **ai phải lo việc gom dữ liệu**. Hiểu điểm này thì bạn biết vì sao kernel CUDA viết cho **một** phần tử, và vì sao `if` trong kernel có thể làm chậm gấp đôi.

**Trực giác:**

- **SIMD** (CPU, AVX2): bạn (hoặc compiler) tự xếp 8 số float vào một thanh ghi 256 bit rồi ra một lệnh `_mm256_add_ps`. Code nhìn thấy "8 ô". Có `if` thì bạn phải tự tạo mặt nạ (mask) và trộn kết quả.
- **SIMT** (GPU, Single Instruction Multiple Threads): bạn viết code cho **một luồng**, xử lý một phần tử, như code vô hướng bình thường. Phần cứng gom 32 luồng liền nhau thành một **warp** và chạy cả 32 bằng cùng một lệnh. Mask khi có `if` cũng do phần cứng tự làm.

Giống một đội 32 người chạy theo một người hô nhịp. Nếu một nửa đội phải rẽ trái, nửa kia rẽ phải, người hô nhịp dẫn nhóm trái đi trước (nhóm phải đứng chờ), rồi quay lại dẫn nhóm phải. Đó là **warp divergence**. CPU không có chuyện này theo kiểu đó: mỗi lõi chỉ có một dòng lệnh, và cái giá của `if` là đoán sai (mục 2).

**Ví dụ tính tay:** một kernel có `if (điều kiện) A else B`, mỗi nhánh 10 lệnh.

1. Cả 32 luồng của warp đi nhánh A: warp chạy 10 lệnh, 32/32 luồng làm việc. Hiệu suất 100%.
2. Luồng chẵn đi A, luồng lẻ đi B (điều kiện `i % 2 == 0`): warp chạy 10 lệnh A (16 luồng nghỉ) rồi 10 lệnh B (16 luồng kia nghỉ) = 20 lệnh. Hiệu suất 50%.
3. Đổi điều kiện thành `(i / 32) % 2 == 0`: cùng số luồng đi mỗi nhánh, nhưng cả warp đi chung một nhánh. Mỗi warp chạy 10 lệnh. Quay lại 100%.

**Công thức** (số lệnh một warp phải chạy qua một đoạn rẽ nhánh):

```latex
T_{\text{warp}} = \sum_{\text{nhánh } k \text{ có ít nhất 1 luồng đi}} T_k
```

**Code 1** (CPU, SIMD): phần (b) của `branch_simd.c` ở mục 2. Trên sandbox, bản AVX2 nhanh hơn bản vô hướng 6,4–7,2 lần, gần mức tối đa 8 lần vì một lệnh xử lý 8 float. Chú ý bạn phải tự viết vòng lặp `i += 8` và gọi intrinsic: SIMD là việc của người viết code.

**Code 2** (GPU, SIMT — chạy trên RTX 5060 sau Bài giảng 2; sandbox không có GPU nên chưa có số đo):

```cpp
// diverge.cu — cùng một việc, hai cách chia nhánh
// nvcc -O3 -arch=sm_120 diverge.cu -o diverge
__device__ float work_a(float x) { for (int k = 0; k < 64; k++) x = x * 1.0001f + 0.5f; return x; }
__device__ float work_b(float x) { for (int k = 0; k < 64; k++) x = x * 0.9999f - 0.5f; return x; }

// Luồng chẵn/lẻ rẽ khác nhau -> mọi warp chạy cả hai nhánh
__global__ void divergent(float* y, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    y[i] = (i % 2 == 0) ? work_a(y[i]) : work_b(y[i]);
}

// Cả warp (32 luồng liền nhau) rẽ cùng một hướng -> mỗi warp chạy một nhánh
__global__ void uniform(float* y, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    y[i] = ((i / 32) % 2 == 0) ? work_a(y[i]) : work_b(y[i]);
}
```

Code mỗi luồng viết như C vô hướng, không có thanh ghi 8 ô nào. Bài tập sau Bài giảng 2: đo hai kernel bằng `cudaEvent`, dự đoán trước `divergent` chậm hơn khoảng 2 lần (theo tính tay ở trên), rồi so với số đo.

**Liên hệ LLM/AI:** các phép trong transformer (matmul, softmax, LayerNorm) làm cùng một việc cho mọi phần tử, gần như không rẽ nhánh, nên hợp SIMT. Chỗ hay gặp divergence: xử lý chuỗi có độ dài khác nhau trong một batch, mask attention, và MoE (mỗi token đi expert khác). Các thư viện phục vụ LLM sắp xếp lại token theo expert trước khi tính chính là để các luồng cùng warp đi cùng một nhánh.

### 5. Che độ trễ bằng nhiều warp và occupancy

**Vì sao cần:** đây là khác biệt quan trọng nhất của bài. CPU che độ trễ bộ nhớ bằng **cache lớn và đoán trước**. GPU có cache nhỏ hơn nhiều so với số luồng, nên che độ trễ bằng **có sẵn việc khác để làm**. Nếu bạn khởi chạy quá ít luồng, hoặc mỗi luồng chiếm quá nhiều tài nguyên, GPU ngồi chờ và chạy chậm hơn cả CPU.

**Trực giác:** một đầu bếp nấu 48 nồi. Nồi 1 đang chờ nước sôi, ông chuyển sang thái rau cho nồi 2, rồi nêm nồi 3... Không nồi nào nấu nhanh hơn, nhưng ông không bao giờ đứng không. SM làm đúng như vậy: mỗi chu kỳ, bộ lập lịch chọn một warp đã có đủ dữ liệu và cho nó chạy lệnh tiếp theo. Việc chuyển warp gần như miễn phí vì thanh ghi của mọi warp đều nằm sẵn trong SM, không phải cất ra bộ nhớ như khi CPU đổi luồng.

**Occupancy** = số warp đang sống trên SM / số warp tối đa (48 trên RTX 5060). Số warp sống bị giới hạn bởi ba thứ chia nhau trong SM: thanh ghi (64K thanh ghi 32 bit), shared memory, và số block tối đa.

**Ví dụ tính tay 1 — cần bao nhiêu byte "đang bay"?** Đây là **ước lượng**: NVIDIA không công bố độ trễ DRAM của RTX 5060, nên ta giả định khoảng 500 ns ("vài trăm ns") và xem kết quả đổi thế nào khi giả định đổi.

1. Little: byte đang bay = 448 × 10⁹ B/s × 500 × 10⁻⁹ s = 224.000 B ≈ 219 KB cho cả GPU.
2. Chia cho 30 SM: ≈ 7,3 KB mỗi SM phải đang chờ cùng lúc.
3. Một lệnh đọc `float` của cả warp lấy 32 × 4 = 128 B. Cần 7,3 KB / 128 B ≈ **58 lệnh đọc đang chờ mỗi SM**.
4. SM chỉ có tối đa 48 warp. Vậy kể cả occupancy 100%, mỗi warp chỉ đọc một `float` rồi chờ thì **chưa đủ** để bão hoà 448 GB/s.
5. Cách sửa: mỗi luồng gửi nhiều lệnh đọc độc lập trước khi dùng kết quả (xử lý 2–4 phần tử mỗi luồng), hoặc đọc `float4` (16 B/luồng, 512 B/warp): chỉ cần ≈ 15 lệnh mỗi SM.

**Ví dụ tính tay 2 — occupancy theo thanh ghi** (block 256 luồng, bỏ qua đơn vị cấp phát làm tròn của phần cứng):

1. Kernel dùng 64 thanh ghi/luồng: một block cần 64 × 256 = 16.384 thanh ghi.
2. SM có 65.536 → vừa 4 block = 1.024 luồng = 32 warp.
3. Occupancy = 32 / 48 ≈ **67%**. Giảm xuống 32 thanh ghi/luồng thì vừa 8 block, bị chặn ở 1.536 luồng = 48 warp = 100%.

**Công thức:**

```latex
\text{byte đang bay} = \text{băng thông} \times \text{độ trễ}, \qquad \text{occupancy} = \frac{\text{warp đang sống trên SM}}{48}
```

**Code** (python thuần):

```python
# inflight.py — cần bao nhiêu byte "đang bay" để bão hoà 448 GB/s? (ước lượng)
BW, SM, MAX_WARPS = 448e9, 30, 48
for lat_ns in (300, 500, 700):                  # độ trễ DRAM giả định: vài trăm ns
    total = BW * lat_ns * 1e-9                  # định luật Little
    per_sm = total / SM
    req4 = per_sm / 128                         # 1 lệnh đọc float của cả warp = 32 x 4 B
    req16 = per_sm / 512                        # đọc float4: 32 x 16 B
    print(f"tre {lat_ns} ns: {total/1024:6.0f} KB tong, {per_sm/1024:4.1f} KB/SM"
          f" -> {req4:4.0f} lenh doc float/SM, {req16:4.0f} lenh float4/SM (toi da {MAX_WARPS} warp)")

# Occupancy: giới hạn bởi thanh ghi (64K thanh ghi 32 bit mỗi SM, 1536 luồng tối đa)
REGS, MAX_THREADS, BLOCK = 65536, 1536, 256
for regs in (32, 40, 64, 128):
    blocks = REGS // (regs * BLOCK)
    threads = min(blocks * BLOCK, MAX_THREADS)
    print(f"{regs:3d} thanh ghi/luong: {blocks} block x {BLOCK} -> {threads//32} warp,"
          f" occupancy {threads/MAX_THREADS:.0%}")
```

Kết quả thật:

```bash
tre 300 ns:    131 KB tong,  4.4 KB/SM ->   35 lenh doc float/SM,    9 lenh float4/SM (toi da 48 warp)
tre 500 ns:    219 KB tong,  7.3 KB/SM ->   58 lenh doc float/SM,   15 lenh float4/SM (toi da 48 warp)
tre 700 ns:    306 KB tong, 10.2 KB/SM ->   82 lenh doc float/SM,   20 lenh float4/SM (toi da 48 warp)
 32 thanh ghi/luong: 8 block x 256 -> 48 warp, occupancy 100%
 40 thanh ghi/luong: 6 block x 256 -> 48 warp, occupancy 100%
 64 thanh ghi/luong: 4 block x 256 -> 32 warp, occupancy 67%
128 thanh ghi/luong: 2 block x 256 -> 16 warp, occupancy 33%
```

Dù độ trễ thật là 300 hay 700 ns, kết luận không đổi: cần hàng chục lệnh đọc đang chờ trên mỗi SM, tức vừa nhiều warp vừa nhiều lệnh đọc mỗi warp. So với CPU sandbox ở mục 1 (≈ 7,6 KB đang bay cho cả chip), GPU cần gấp khoảng 30 lần. Trên PC, Nsight Compute in sẵn occupancy và số thanh ghi mỗi luồng (tuần 15).

**Liên hệ LLM/AI:** khi sinh token với batch 1, phép nhân ma trận–vector không có nhiều việc độc lập, nên kernel nhân ma trận–vector thường giao mỗi hàng trọng số cho cả một warp và cho mỗi luồng đọc nhiều byte một lúc (tuần 12 dạy cách đo một kernel đạt bao nhiêu phần trăm băng thông). Mục đích chính là tạo đủ byte đang bay để đạt gần 448 GB/s.

### 6. Phân cấp bộ nhớ GPU: thanh ghi, shared/L1, L2, DRAM

**Vì sao cần:** trên CPU, cache tự động giữ dữ liệu hay dùng; bạn gần như không phải nghĩ. Trên GPU, phần lớn tối ưu là **tự tay** đưa dữ liệu dùng lại nhiều lần lên tầng nhanh: khai báo `__shared__`, giữ biến trong thanh ghi. Muốn làm thế phải biết mỗi tầng to bao nhiêu và ai dùng chung.

**Trực giác:** bốn tầng, từ gần đến xa, từ nhỏ và nhanh đến lớn và chậm:

- **Thanh ghi:** riêng từng luồng. Biến cục bộ trong kernel nằm ở đây.
- **Shared memory / L1:** chung một vùng 128 KB trong mỗi SM. Phần shared do bạn quản lý, dùng chung cho các luồng trong **một block**; phần L1 là cache tự động.
- **L2:** cache chung cả chip, mọi SM thấy.
- **DRAM (global memory, VRAM):** 8 GB GDDR7, 448 GB/s, mọi luồng đọc được, chậm nhất.

| Tầng | RTX 5060 | Ai dùng chung | Ai quản lý | Nguồn |
| --- | --- | --- | --- | --- |
| Thanh ghi | 256 KB mỗi SM (64K thanh ghi 32 bit); tối đa 255 thanh ghi/luồng | Một luồng | Compiler | [Whitepaper](https://images.nvidia.com/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf), [Tuning Guide](https://docs.nvidia.com/cuda/blackwell-tuning-guide/index.html) |
| Shared / L1 | 128 KB mỗi SM; shared tối đa 99 KB mỗi block | Một block | Bạn (shared) / phần cứng (L1) | Whitepaper, Tuning Guide |
| L2 | Không có số trong các nguồn đã mở; đọc bằng `deviceQuery` trên PC | Cả chip | Phần cứng | — |
| DRAM | 8 GB GDDR7, 128 bit, 448 GB/s | Cả chip | Bạn (`cudaMalloc`, `cudaMemcpy`) | [NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/), [Guru3D](https://www.guru3d.com/review/geforce-rtx-5060-8gb-review/page-2/) |

Các nguồn trên không công bố độ trễ (số chu kỳ) của từng tầng, nên bài này không ghi. Chỉ cần nhớ thứ tự: thanh ghi nhanh nhất, DRAM chậm nhất. Ngoài ra còn một tầng xa hơn nữa: RAM của CPU, nối qua PCIe. Trên PC khóa học, khe PCIe chạy Gen 3 x8, chậm hơn VRAM hàng chục lần (Lab 1 đo số này).

**Ví dụ tính tay — mỗi luồng được chia bao nhiêu bộ nhớ nhanh?**

1. CPU: 11,4 MB cache (mục 2) chia 12 luồng ≈ **971 KB mỗi luồng**.
2. GPU, SM chạy đủ 1.536 luồng: 256 KB thanh ghi / 1.536 ≈ 171 B ≈ 42 thanh ghi 32 bit mỗi luồng. Cộng 128 KB / 1.536 ≈ 85 B L1/shared.
3. Tổng bộ nhớ nhanh trên mỗi luồng GPU ≈ 256 B, ít hơn CPU khoảng **4.000 lần**. GPU không thể trông vào cache để "may mắn" giữ dữ liệu cho từng luồng.
4. Điều thú vị: tổng thanh ghi cả chip GPU là 30 × 256 KB = 7,5 MB, gần bằng L3 8 MB của CPU. GPU dành bộ nhớ nhanh cho thanh ghi (để nuôi nhiều warp cùng sống), CPU dành cho cache.

**Code** (python thuần):

```python
# per_thread.py — mỗi luồng được chia bao nhiêu bộ nhớ nhanh?
KB = 1024
# CPU Ryzen 5 4600G: 6 lõi, 12 luồng; L1 64 KB + L2 512 KB mỗi lõi, L3 8 MB chung
cpu_cache = 6 * (64 + 512) * KB + 8 * KB * KB
print(f"CPU: {cpu_cache/KB/KB:.1f} MB cache / 12 luong = {cpu_cache/12/KB:,.0f} KB moi luong")
# GPU RTX 5060: 30 SM; mỗi SM thanh ghi 256 KB, L1/shared 128 KB, tối đa 1536 luồng
regs, l1 = 256 * KB, 128 * KB
print(f"GPU: thanh ghi toan chip {30*regs/KB/KB:.1f} MB, L1/shared toan chip {30*l1/KB/KB:.2f} MB")
print(f"GPU o 1536 luong/SM: {regs/1536:.0f} B thanh ghi (= {regs/4/1536:.1f} thanh ghi 32 bit)"
      f" + {l1/1536:.0f} B L1/shared moi luong")
```

Kết quả thật:

```bash
CPU: 11.4 MB cache / 12 luong = 971 KB moi luong
GPU: thanh ghi toan chip 7.5 MB, L1/shared toan chip 3.75 MB
GPU o 1536 luong/SM: 171 B thanh ghi (= 42.7 thanh ghi 32 bit) + 85 B L1/shared moi luong
```

42,7 thanh ghi mỗi luồng chính là ngưỡng ở mục 5: kernel dùng nhiều hơn 40 thanh ghi/luồng thì không đạt được 48 warp mỗi SM (phần cứng cấp thanh ghi theo bội của 8 mỗi luồng, nên 42,7 làm tròn xuống thành 40).

**Liên hệ LLM/AI:** FlashAttention tồn tại vì bảng này. Ma trận attention T × T quá lớn để nằm trong shared memory, nên cách thường ghi nó ra DRAM rồi đọc lại. FlashAttention cắt Q, K, V thành ô nhỏ vừa shared memory, tính xong trong SM, không bao giờ ghi ma trận T × T ra DRAM (tuần 14).

### 7. Đo thật trên CPU: băng thông memcpy, 1 luồng so với OpenMP, và độ trễ DRAM

**Vì sao cần:** số trên giấy (51,2 GB/s, 448 GB/s) là trần. Bạn cần biết máy mình thật sự đạt bao nhiêu, và thấy tận mắt rằng **một luồng không đủ để kéo hết băng thông**. Đây cũng là bản CPU của Lab 1.

**Trực giác:** một luồng giống một người khuân hàng: đường rộng mấy cũng chỉ đi được từng đó. Thêm người (luồng OpenMP) thì tổng hàng mỗi giây tăng, cho đến khi đường (băng thông RAM) kẹt. Độ trễ thì đo kiểu khác: cho một người đi theo chuỗi địa chỉ ngẫu nhiên, đến nơi mới biết địa chỉ tiếp theo, nên không thể đi trước hay đoán trước.

**Ví dụ tính tay:** `memcpy` 512 MiB đọc 512 MiB và ghi 512 MiB, tức 2 × 536.870.912 ≈ 1,07 × 10⁹ byte đi qua RAM. Nếu mất 0,05 giây thì băng thông = 1,07 × 10⁹ / 0,05 ≈ 21,5 GB/s. Trên 4600G, trần là 51,2 GB/s (mục 2); đạt 60–80% trần là bình thường.

**Công thức:**

```latex
\text{băng thông} = \frac{\text{byte đọc} + \text{byte ghi}}{\text{thời gian}}, \qquad \text{độ trễ} = \frac{\text{thời gian}}{\text{số bước đuổi con trỏ}}
```

**Code** (C + OpenMP, `gcc` có sẵn trên Ubuntu):

```c
// bw.c — đo băng thông (memcpy) và độ trễ bộ nhớ (pointer chasing) trên CPU
// Biên dịch: gcc -O2 -fopenmp bw.c -o bw   |   Chạy: ./bw
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

static double now(void) { return omp_get_wtime(); }

int main(void) {
    const size_t bytes = 512u << 20;              // 512 MiB, lớn hơn mọi cache
    char *src = malloc(bytes), *dst = malloc(bytes);
    memset(src, 1, bytes); memset(dst, 0, bytes); // chạm trang trước khi đo

    // 1) memcpy một luồng: lấy lần nhanh nhất trong 5 lần
    double best = 1e9;
    for (int r = 0; r < 5; r++) {
        double t = now(); memcpy(dst, src, bytes); t = now() - t;
        if (t < best) best = t;
    }
    // memcpy đọc 'bytes' và ghi 'bytes' -> tính 2*bytes
    printf("memcpy 1 luong      : %6.2f GB/s\n", 2.0 * bytes / best / 1e9);

    // 2) memcpy chia đều cho mọi luồng OpenMP
    int nt = omp_get_max_threads();
    best = 1e9;
    for (int r = 0; r < 5; r++) {
        double t = now();
        #pragma omp parallel
        {
            int id = omp_get_thread_num();
            size_t chunk = bytes / nt;
            memcpy(dst + id * chunk, src + id * chunk, chunk);
        }
        t = now() - t;
        if (t < best) best = t;
    }
    printf("memcpy %2d luong     : %6.2f GB/s\n", nt, 2.0 * bytes / best / 1e9);

    // 3) Độ trễ: đi theo chuỗi con trỏ ngẫu nhiên, mỗi bước phải chờ bước trước
    const size_t n = (256u << 20) / sizeof(size_t);  // 256 MiB
    size_t *next = malloc(n * sizeof(size_t));
    size_t *perm = malloc(n * sizeof(size_t));
    for (size_t i = 0; i < n; i++) perm[i] = i;
    srand(42);
    for (size_t i = n - 1; i > 0; i--) {             // xáo trộn Fisher–Yates
        size_t j = ((size_t)rand() * RAND_MAX + rand()) % (i + 1);
        size_t tmp = perm[i]; perm[i] = perm[j]; perm[j] = tmp;
    }
    for (size_t i = 0; i < n; i++) next[perm[i]] = perm[(i + 1) % n];
    const size_t steps = 20u * 1000 * 1000;
    size_t p = 0;
    double t = now();
    for (size_t s = 0; s < steps; s++) p = next[p];  // không thể chạy trước
    t = now() - t;
    printf("do tre 1 lan doc DRAM: %6.1f ns (p=%zu)\n", t / steps * 1e9, p);
    free(src); free(dst); free(next); free(perm);
    return 0;
}
```

Kết quả thật trên **máy sandbox** (Intel Xeon ảo hoá, 2 lõi, nên OpenMP chỉ có 2 luồng). Hai lần đầu chạy ngày 22/10/2026, ba lần sau ngày 23/10/2026 trên một máy ảo khác:

```bash
# 22/10
memcpy 1 luong      :  21.14 GB/s
memcpy  2 luong     :  24.45 GB/s
do tre 1 lan doc DRAM:  225.0 ns (p=20738957)
memcpy 1 luong      :  20.28 GB/s
memcpy  2 luong     :  35.11 GB/s
do tre 1 lan doc DRAM:  220.8 ns (p=20738957)
# 23/10
memcpy 1 luong      :  16.23 GB/s
memcpy  2 luong     :  32.18 GB/s
do tre 1 lan doc DRAM:  153.0 ns (p=20738957)
memcpy 1 luong      :  16.47 GB/s
memcpy  2 luong     :  31.11 GB/s
do tre 1 lan doc DRAM:  149.4 ns (p=20738957)
memcpy 1 luong      :  16.73 GB/s
memcpy  2 luong     :  31.45 GB/s
do tre 1 lan doc DRAM:  155.0 ns (p=20738957)
```

Đọc kết quả:

- Hai luồng nhanh hơn một luồng 1,2–2,0 lần. Một luồng không kéo hết băng thông vì nó không tạo đủ yêu cầu đọc đang chờ (định luật Little, mục 1).
- Độ trễ 150–225 ns gồm cả thời gian tra bảng trang (TLB miss) và chi phí ảo hoá, nên cao hơn độ trễ DRAM thuần. Đây là độ trễ "đầu cuối" mà code thật gặp.
- Máy ảo dùng chung phần cứng với máy khác, nên số dao động giữa các lần chạy. Luôn chạy nhiều lần và ghi cả khoảng.

Trên PC (Ryzen 5 4600G), chạy `OMP_NUM_THREADS=1 ./bw`, `OMP_NUM_THREADS=6 ./bw`, `OMP_NUM_THREADS=12 ./bw` rồi so với trần 51,2 GB/s. Dự đoán trước khi chạy: đến một số luồng nào đó, băng thông ngừng tăng vì đường đã kẹt. Ghi lại số luồng đó trên máy bạn.

**Liên hệ LLM/AI:** chạy LLM bằng CPU (llama.cpp không dùng GPU) thì tốc độ sinh token bị chặn bởi chính con số này. Băng thông RAM CPU của bạn (khoảng 30–50 GB/s) so với 448 GB/s của VRAM cho trần token/giây trên GPU cao hơn trên CPU khoảng 448 / 50 ≈ 9 đến 448 / 30 ≈ 15 lần (mục 8).

### 8. Liên hệ AI: vì sao matmul hợp GPU, vì sao decode bị giới hạn bộ nhớ

**Vì sao cần:** LLM gần như toàn là nhân ma trận. Nhưng cùng một model, lúc xử lý prompt (prefill) thì GPU chạy hết sức, lúc sinh từng token (decode) thì lõi GPU rảnh phần lớn thời gian. Hiểu vì sao thì bạn hiểu quantization, batching và cả tuần 12 của lộ trình AI.

**Trực giác:** điểm gãy của RTX 5060 là khoảng 43 FLOP/byte (mục 3): mỗi byte đọc vào phải "được dùng" khoảng 43 lần.

- **Matmul lớn** dùng lại dữ liệu rất nhiều: mỗi phần tử của A được nhân với cả một cột của B. N càng lớn, mỗi byte được dùng càng nhiều lần. Đây là việc "nhiều việc giống nhau, ít rẽ nhánh" mà GPU sinh ra để làm.
- **Decode batch 1** là nhân ma trận trọng số với **một vector**: mỗi trọng số đọc vào chỉ dùng cho 2 phép (nhân, cộng) rồi bỏ. Lõi GPU ngồi chờ bộ nhớ.

**Ví dụ tính tay 1 — matmul N × N float32:**

1. Số phép: mỗi phần tử của C cần N phép nhân và N phép cộng; có N² phần tử → 2N³ phép.
2. Số byte tối thiểu: đọc A, B và ghi C, mỗi ma trận 4N² byte → 12N² byte.
3. I = 2N³ / 12N² = N/6. Với N = 4096: I ≈ 683 FLOP/byte, gấp khoảng 16 lần điểm gãy → **giới hạn tính toán**, nếu kernel thật sự dùng lại dữ liệu (tiling, tuần 13).

**Ví dụ tính tay 2 — decode model 7B, batch 1:**

1. Mỗi token phải đọc mọi trọng số một lần. Ở 4 bit (0,5 byte/tham số): 7 × 10⁹ × 0,5 = 3,5 GB mỗi token.
2. Trần = 448 GB/s / 3,5 GB ≈ **128 token/giây**. Ở bf16 (14 GB) thì trần là 32 token/giây, và cũng không vừa 8 GB VRAM.
3. Cường độ tính toán: 2 phép / 0,5 byte = 4 FLOP/byte, thấp hơn điểm gãy khoảng 10 lần → **giới hạn bộ nhớ**. Lõi rảnh khoảng 90% thời gian.
4. Batch 8 (8 người dùng cùng lúc): vẫn đọc trọng số một lần, nhưng dùng cho 8 chuỗi → I = 32, tổng trần 8 × 128 = 1.024 token/giây. Đây là lý do máy chủ LLM gom batch.

Phép tính này bỏ qua KV cache và các lớp không phải matmul, nên là trần trên; số đo thật luôn thấp hơn.

**Công thức:**

```latex
I_{\text{matmul}} = \frac{2N^3}{12N^2} = \frac{N}{6}, \qquad \text{token/giây} \le \frac{\text{băng thông}}{\text{số byte trọng số}} \times \text{batch} \quad (\text{khi } I < I_{\text{gãy}})
```

**Code** (python thuần):

```python
# ai_roofline.py — matmul và decode LLM trên RTX 5060 (FP32 CUDA core, 448 GB/s)
PEAK, BW = 19.2e12, 448e9
ridge = PEAK / BW
print(f"diem gay: {ridge:.1f} FLOP/byte")

# Nhân hai ma trận N x N float32: 2N^3 phép, tối thiểu đọc A, B và ghi C = 12N^2 byte
for N in (64, 256, 4096):
    I = 2 * N**3 / (12 * N**2)
    print(f"matmul N={N:5d}: I = {I:6.1f} FLOP/byte -> {'gioi han tinh toan' if I > ridge else 'gioi han bo nho'}")

# Decode: mỗi token đọc mọi trọng số 1 lần, mỗi trọng số 2 phép (nhân + cộng) cho mỗi chuỗi trong batch
params = 7e9
for name, bpw in (("bf16", 2.0), ("4-bit", 0.5)):
    gb = params * bpw / 1e9
    for batch in (1, 8, 32):
        I = 2 * batch / bpw
        steps = BW / (params * bpw)             # trần số bước/giây khi bị giới hạn bộ nhớ
        kind = "bo nho" if I < ridge else "tinh toan"
        print(f"7B {name:5s} batch {batch:2d}: {gb:4.1f} GB, I = {I:4.0f} FLOP/byte (gioi han {kind:9s}),"
              f" tran {steps:4.0f} buoc/s = {steps*batch:5.0f} token/s")
```

Kết quả thật:

```bash
diem gay: 42.9 FLOP/byte
matmul N=   64: I =   10.7 FLOP/byte -> gioi han bo nho
matmul N=  256: I =   42.7 FLOP/byte -> gioi han bo nho
matmul N= 4096: I =  682.7 FLOP/byte -> gioi han tinh toan
7B bf16  batch  1: 14.0 GB, I =    1 FLOP/byte (gioi han bo nho   ), tran   32 buoc/s =    32 token/s
7B bf16  batch  8: 14.0 GB, I =    8 FLOP/byte (gioi han bo nho   ), tran   32 buoc/s =   256 token/s
7B bf16  batch 32: 14.0 GB, I =   32 FLOP/byte (gioi han bo nho   ), tran   32 buoc/s =  1024 token/s
7B 4-bit batch  1:  3.5 GB, I =    4 FLOP/byte (gioi han bo nho   ), tran  128 buoc/s =   128 token/s
7B 4-bit batch  8:  3.5 GB, I =   32 FLOP/byte (gioi han bo nho   ), tran  128 buoc/s =  1024 token/s
7B 4-bit batch 32:  3.5 GB, I =  128 FLOP/byte (gioi han tinh toan), tran  128 buoc/s =  4096 token/s
```

Dòng cuối đã vượt điểm gãy, nên 4.096 token/giây không còn là trần thật: lúc này sức tính mới là giới hạn (và trên thực tế phần tính chạy trên Tensor Core, trần khác 19,2 TFLOP/s). Matmul N = 64 hay 256 cũng bị giới hạn bộ nhớ: ma trận nhỏ không đáng đưa lên GPU riêng lẻ.

**Liên hệ LLM/AI:** mục này là nền cho tuần 12 của lộ trình AI. Công thức token/giây ≤ băng thông / byte trọng số giải thích ba kỹ thuật: **quantization** giảm mẫu số (byte trọng số), **batching / continuous batching** nhân thêm hệ số batch, và **speculative decoding** kiểm nhiều token trong một lần đọc trọng số. Cả ba đều là cách đẩy cường độ tính toán của decode lại gần điểm gãy 43 FLOP/byte.

### Hiểu lầm thường gặp

- **"GPU có 3.840 lõi nên nhanh hơn CPU 6 lõi khoảng 640 lần."** Sai. Một CUDA core không phải một lõi CPU: nó không tự chạy chương trình riêng, chạy theo warp 32 luồng, không dự đoán rẽ nhánh. GPU chỉ nhanh hơn khi có hàng chục nghìn việc giống nhau; với việc tuần tự nó chậm hơn CPU.
- **"GPU nhanh vì mỗi phép tính nhanh hơn."** Sai. GPU chạy 2,50 GHz, CPU 4600G tối đa 4,2 GHz. Một luồng GPU chậm hơn một luồng CPU. GPU thắng nhờ thông lượng (nhiều việc cùng lúc), không nhờ độ trễ (mục 1).
- **"Đưa việc lên GPU là luôn nhanh hơn."** Sai. Dữ liệu phải đi qua PCIe (trên PC khóa học chậm hơn RAM CPU), và mỗi lần gọi kernel tốn chi phí cố định. Việc nhỏ, hoặc việc phải copy qua lại, để CPU làm. Lab 2 cho bạn thấy bằng số.
- **"Occupancy 100% là mục tiêu."** Không hẳn. Mục tiêu là đủ byte đang bay và đủ việc độc lập. Mục 5 cho thấy occupancy 100% mà mỗi luồng chỉ đọc một `float` vẫn chưa đủ; ngược lại, kernel nhân ma trận tốt thường chạy occupancy thấp nhưng mỗi luồng giữ nhiều dữ liệu trong thanh ghi.
- **"SIMT chỉ là tên khác của SIMD."** Gần đúng về phần cứng, sai về cách viết code. Với SIMD bạn tự gom 8 số vào một thanh ghi; với SIMT bạn viết cho một luồng, phần cứng tự gom 32 luồng và tự xử lý `if`. Cái giá là warp divergence (mục 4).
- **"`if` trong kernel luôn làm chậm."** Sai. Chỉ chậm khi các luồng **trong cùng một warp** đi nhánh khác nhau. `if (i < n)` ở cuối mảng hay `if` theo số warp gần như không tốn gì.
- **"GPU có cache nên cứ viết như CPU, cache sẽ lo."** Sai. Mỗi luồng GPU chỉ được khoảng 256 B bộ nhớ nhanh, so với khoảng 971 KB mỗi luồng CPU (mục 6). Dữ liệu dùng lại phải do bạn chủ động đưa vào shared memory.
- **"Model sinh token chậm là vì GPU tính không kịp."** Thường sai. Với batch 1, decode bị giới hạn bởi băng thông bộ nhớ, lõi rảnh phần lớn thời gian (mục 8). Mua GPU có TFLOP/s cao hơn mà băng thông ngang nhau thì token/giây gần như không đổi.

### Tổng kết: CPU so với GPU

Mọi khác biệt dưới đây đều suy ra từ một điều: CPU tối ưu độ trễ của một luồng, GPU tối ưu thông lượng của hàng chục nghìn luồng. Số liệu theo Ryzen 5 4600G và RTX 5060, nguồn ở mục 2, 3 và 6.

| Tiêu chí | CPU — Ryzen 5 4600G | GPU — RTX 5060 | Hệ quả khi viết code GPU |
| --- | --- | --- | --- |
| Mục tiêu thiết kế | Độ trễ thấp: một luồng xong nhanh nhất | Thông lượng cao: nhiều việc xong mỗi giây nhất | Chỉ đưa lên GPU việc có hàng chục nghìn phần tử giống nhau |
| Số lõi | 6 lõi / 12 luồng, tối đa 4,2 GHz | 30 SM × 128 = 3.840 CUDA core + 120 Tensor Core, 2,50 GHz; tối đa 46.080 luồng sống | Khởi chạy đủ nhiều block để lấp 30 SM, số luồng mỗi block là bội của 32 |
| Cache và thanh ghi | Cache lớn: L1 64 KB + L2 512 KB mỗi lõi, L3 8 MB; ≈ 971 KB mỗi luồng | Thanh ghi lớn (256 KB/SM), L1/shared 128 KB/SM; ≈ 256 B bộ nhớ nhanh mỗi luồng | Giữ số thanh ghi mỗi luồng thấp (≤ 40 để đạt 48 warp/SM); không trông vào cache |
| Cách che độ trễ | Cache, prefetch, thực thi ngoài thứ tự, dự đoán rẽ nhánh | Nhiều warp luân phiên: warp chờ bộ nhớ thì warp khác chạy | Cần đủ warp (occupancy) và đủ lệnh đọc đang bay, cỡ vài trăm KB toàn chip (ước lượng) |
| Rẽ nhánh | Mỗi lõi một dòng lệnh; cái giá là đoán sai (sandbox: chậm 3 lần với dữ liệu ngẫu nhiên) | 32 luồng một warp chung lệnh; rẽ khác nhau thì chạy lần lượt từng nhánh (warp divergence) | Sắp dữ liệu hoặc điều kiện để cả warp đi cùng một nhánh |
| Mô hình bộ nhớ | Một không gian địa chỉ; DDR4-3200 kênh đôi, trần 51,2 GB/s; cache tự động | VRAM riêng 8 GB, 448 GB/s; nối CPU qua PCIe; shared memory do bạn quản lý | Copy lên một lần, tính nhiều lần trên GPU; luồng liền nhau đọc địa chỉ liền nhau; đưa dữ liệu dùng lại vào `__shared__` |
| Đồng bộ | Mutex, biến điều kiện giữa vài luồng; gọi hàm là chạy ngay | `__syncthreads()` chỉ trong một block; các block không chờ nhau; kernel khởi chạy bất đồng bộ | Chia thuật toán thành block độc lập; đồng bộ trước khi đo giờ hoặc đọc kết quả (Bài giảng 2) |
| Cách nghĩ khi viết code | Một luồng chạy vòng lặp qua nhiều phần tử; SIMD (AVX2, 8 float) do bạn hoặc compiler gom | Viết hàm cho **một** phần tử; vòng lặp biến thành lưới luồng; phần cứng gom 32 luồng (SIMT) | Hỏi trước: mỗi byte đọc vào được dùng bao nhiêu lần? Dưới 43 FLOP/byte là giới hạn bộ nhớ, tối ưu bằng cách đọc ít byte hơn |

## Bài giảng 2 — Mô hình lập trình CUDA

Mục tiêu: cuối bài bạn tự viết được một chương trình CUDA đủ 5 bước (cấp phát, chép lên, chạy kernel, chép về, giải phóng), tính được grid cho mọi N, bắt được lỗi, đo được thời gian đúng cách, và biết vì sao pinned memory với stream làm chương trình nhanh hơn. Mỗi mục có một đoạn **Khác CPU ở đâu** để bạn thấy rõ chỗ thói quen lập trình CPU sẽ làm bạn sai.

Ghi chú về code: sandbox viết bài không có GPU và không cài được `nvcc` (máy chủ gói bị chặn), nên code **chưa biên dịch bằng nvcc**. Mỗi file đã được kiểm cú pháp bằng `clang++ -x cuda -fsyntax-only` (clang 18) với một header giả khai báo các hàm CUDA Runtime theo đúng chữ ký trên [CUDA Runtime API](https://docs.nvidia.com/cuda/cuda-runtime-api/group__CUDART__MEMORY.html). Kết quả chạy thật bạn sẽ có ở Lab 1 và Lab 2.

### 1. Host và device: hai vùng nhớ riêng

**Vì sao cần:** lỗi đầu tiên gần như ai cũng gặp là lấy con trỏ của GPU rồi đọc nó trên CPU, hoặc ngược lại. Chương trình biên dịch êm, chạy thì sập hoặc ra rác. Muốn tránh, bạn phải nhớ mỗi biến đang nằm ở bộ nhớ nào.

**Trực giác:** CUDA gọi CPU cùng RAM của nó là **host**, GPU cùng VRAM của nó là **device**. Hãy hình dung hai căn nhà, mỗi nhà một tủ đồ, nối nhau bằng một cây cầu hẹp là khe PCIe. CPU chỉ mở được tủ nhà mình, GPU cũng vậy. Muốn GPU dùng dữ liệu thì phải chở dữ liệu qua cầu, và chở về khi cần xem kết quả.

CUDA đánh dấu mỗi hàm chạy ở nhà nào:

| Từ khoá | Chạy trên | Gọi từ | Ví dụ |
| --- | --- | --- | --- |
| `__global__` | device | host (chính là **kernel**) | `vec_add<<<grid, block>>>(...)` |
| `__device__` | device | code đang chạy trên device | hàm phụ `relu(x)` gọi trong kernel |
| `__host__` (mặc định khi không ghi gì) | host | host | `main()` |

Quy ước đặt tên trong mọi code của khoá: biến host bắt đầu bằng `h_`, biến device bắt đầu bằng `d_`.

**Ví dụ tính tay:** một tensor 1 GB (khoảng 250 triệu số float32) cần chở qua cầu PCIe 3.0 x8. Băng thông lý thuyết của PCIe 3.0 là 8 GT/s mỗi làn, mã hoá 128b/130b, nên một làn được 8 × 128/130 / 8 ≈ 0,985 GB/s; 8 làn ≈ 7,88 GB/s. Thời gian chở 1 GB một chiều ≈ 1 / 7,88 ≈ 0,127 s = 127 ms, và đó là mức trần, thực tế chậm hơn. Trong khi đó GPU cộng 250 triệu số chỉ mất cỡ vài ms. Bài học: cây cầu thường chậm hơn nhà máy ở hai đầu.

**Code** (đoạn minh hoạ, không phải chương trình đầy đủ):

```cpp
float* h_x = (float*)malloc(4 * sizeof(float));      // nằm trong RAM
float* d_x;
cudaMalloc((void**)&d_x, 4 * sizeof(float));         // nằm trong VRAM

h_x[0] = 1.0f;     // đúng: CPU ghi vào RAM
// d_x[0] = 1.0f;  // SAI: CPU ghi vào địa chỉ VRAM -> thường sập (segfault)
cudaMemcpy(d_x, h_x, 4 * sizeof(float), cudaMemcpyHostToDevice);  // cách đúng
```

**Khác CPU ở đâu:** trên CPU chỉ có một không gian nhớ; con trỏ nào từ `malloc` cũng dùng được ở mọi hàm. Với CUDA, `h_x` và `d_x` cùng kiểu `float*` nên trình biên dịch **không** báo lỗi khi bạn dùng nhầm. Bạn phải tự theo dõi con trỏ nào thuộc nhà nào; tiền tố `h_`/`d_` là cách rẻ nhất.

**Liên hệ AI:** trong PyTorch, `x.to("cuda")` chính là `cudaMalloc` + `cudaMemcpy` lên device, còn `x.cpu()` là chép về. Lỗi `Expected all tensors to be on the same device` là phiên bản PyTorch của lỗi "dùng con trỏ nhầm nhà" ở trên; PyTorch bắt được vì mỗi tensor có ghi nó nằm ở device nào, còn con trỏ C thì không.

### 2. Vòng đời một chương trình CUDA

**Vì sao cần:** gần như mọi chương trình CUDA cơ bản đều theo cùng một khung 5 bước. Thuộc khung này thì bạn đọc được code của người khác và biết thiếu bước nào khi chương trình sai.

**Trực giác:** năm bước giống thuê một xưởng ở xa:

1. `cudaMalloc`: thuê kho trong xưởng (cấp phát VRAM).
2. `cudaMemcpy(..., cudaMemcpyHostToDevice)`: chở nguyên liệu tới kho.
3. `kernel<<<grid, block>>>(...)`: ra lệnh cho `grid × block` công nhân cùng làm.
4. `cudaMemcpy(..., cudaMemcpyDeviceToHost)`: chở thành phẩm về.
5. `cudaFree`: trả kho.

Trong `<<<grid, block>>>`, `block` là số luồng (thread) trong một khối, `grid` là số khối. Tổng số luồng = `grid × block`. Mỗi khối tối đa 1024 luồng trên các GPU hiện nay ([CUDA C++ Programming Guide](https://docs.nvidia.com/cuda/archive/12.8.0/cuda-c-programming-guide/index.html)).

**Ví dụ tính tay:** cộng hai vector n = 2^20 = 1.048.576 số float32.

1. Mỗi mảng: 1.048.576 × 4 B = 4.194.304 B = 4 MiB. Ba mảng (a, b, c) = 12 MiB.
2. Qua cầu PCIe: chép a, b lên và c về = 12 MiB = 12.582.912 B. Ở 7,88 GB/s: 12.582.912 / 7,88×10^9 ≈ 1,60 ms (mức trần).
3. Trong kernel: đọc a, b và ghi c = cũng 12 MiB, nhưng là đọc ghi VRAM. VRAM của RTX 5060 có băng thông lý thuyết 448 GB/s (Bài giảng 1; Lab 1 sẽ đo số thật): 12.582.912 / 448×10^9 ≈ 0,028 ms.
4. Tỉ lệ: 1,60 / 0,028 ≈ 57. Phần chở hàng tốn gấp khoảng 57 lần phần làm việc. Phép cộng vector đơn lẻ không đáng mang lên GPU; nó chỉ đáng khi dữ liệu đã nằm sẵn trên GPU và được dùng lại nhiều lần.

**Code** (`s2_vec_add.cu`, chưa có kiểm tra lỗi; mục 5 sẽ thêm):

```cpp
// s2_vec_add.cu — vong doi 5 buoc cua mot chuong trinh CUDA
#include <cstdio>
#include <cstdlib>
#include <cuda_runtime.h>

__global__ void vec_add(const float* a, const float* b, float* c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;   // chi so toan cuc (muc 3)
    if (i < n) c[i] = a[i] + b[i];                   // kiem bien
}

int main() {
    const int n = 1 << 20;                    // 1.048.576 phan tu
    const size_t bytes = n * sizeof(float);   // 4 MiB moi mang

    // Host: bo nho RAM thuong
    float* h_a = (float*)malloc(bytes);
    float* h_b = (float*)malloc(bytes);
    float* h_c = (float*)malloc(bytes);
    for (int i = 0; i < n; ++i) { h_a[i] = 1.0f; h_b[i] = 2.0f; }

    // (1) cudaMalloc: cap phat tren VRAM
    float *d_a, *d_b, *d_c;
    cudaMalloc((void**)&d_a, bytes);
    cudaMalloc((void**)&d_b, bytes);
    cudaMalloc((void**)&d_c, bytes);

    // (2) cudaMemcpy host -> device
    cudaMemcpy(d_a, h_a, bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_b, h_b, bytes, cudaMemcpyHostToDevice);

    // (3) goi kernel: grid x block luong
    int block = 256;
    int grid = (n + block - 1) / block;       // lam tron len
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);

    // (4) cudaMemcpy device -> host (cho kernel xong roi moi copy)
    cudaMemcpy(h_c, d_c, bytes, cudaMemcpyDeviceToHost);

    // kiem ket qua tren CPU
    int sai = 0;
    for (int i = 0; i < n; ++i) if (h_c[i] != 3.0f) ++sai;
    printf("grid=%d block=%d, so phan tu sai: %d\n", grid, block, sai);

    // (5) cudaFree + free
    cudaFree(d_a); cudaFree(d_b); cudaFree(d_c);
    free(h_a); free(h_b); free(h_c);
    return 0;
}
```

Kết quả mong đợi (tính tay, chưa chạy): `grid=4096 block=256, so phan tu sai: 0`, vì 1.048.576 / 256 = 4096 chia hết.

Vì sao bước 4 không cần lệnh chờ riêng: `cudaMemcpy` chiều device → host "chỉ trả về khi việc chép đã xong", và nó chạy sau kernel trong cùng stream mặc định nên tự đợi kernel xong ([API synchronization behavior](https://docs.nvidia.com/cuda/cuda-runtime-api/api-sync-behavior.html)). `cudaMalloc` không xoá bộ nhớ về 0, nên đừng giả định `d_c` ban đầu toàn số 0.

**Khác CPU ở đâu:** trên CPU, cộng vector là `malloc` → vòng `for` → `free`, một luồng đi hết n phần tử. Trên GPU, vòng `for` **biến mất**: bạn viết thân vòng lặp cho **một** phần tử, rồi phóng hàng triệu luồng, mỗi luồng tự tính chỉ số `i` của mình. Ngoài ra có thêm hai bước chép qua cầu mà CPU không có, và lời gọi kernel trả về ngay trước khi kernel chạy xong (mục 5).

**Liên hệ AI:** một vòng huấn luyện PyTorch có đúng khung này: `batch.to("cuda")` (bước 2), `model(batch)` gọi hàng chục kernel (bước 3), `loss.item()` chép một số về CPU (bước 4). Bộ nhớ cho trọng số được cấp một lần lúc đầu (bước 1) và dùng lại suốt quá trình, đúng như bài học ở ví dụ tính tay: dữ liệu nằm sẵn trên GPU mới đáng.

### 3. Chỉ số 1D, kiểm biên và grid-stride loop

**Vì sao cần:** mọi luồng chạy cùng một đoạn code. Thứ duy nhất phân biệt luồng này với luồng kia là chỉ số của nó. Tính sai chỉ số thì hai luồng ghi đè cùng một ô, hoặc có ô không ai làm, hoặc ghi ra ngoài mảng.

**Trực giác:** một rạp chiếu phim, mỗi dãy ghế là một block, mỗi ghế là một thread. Vé ghi "dãy `blockIdx.x`, ghế `threadIdx.x`", mỗi dãy có `blockDim.x` ghế. Muốn biết mình là người thứ mấy trong cả rạp (đếm từ 0): `i = blockIdx.x * blockDim.x + threadIdx.x`. Vì số ghế luôn là bội của `blockDim.x`, rạp thường dư ghế; người ngồi ghế dư (`i >= n`) phải ngồi yên, đó là **kiểm biên** `if (i < n)`.

Có hai kiểu chia việc:

- **Một luồng một phần tử:** `grid = (n + block - 1) / block`, tức ceil(n / block). Đơn giản, grid lớn theo n.
- **Grid-stride loop:** grid cố định (ví dụ vài block mỗi SM). Luồng làm phần tử `i`, rồi `i + stride`, `i + 2·stride`... với `stride = gridDim.x * blockDim.x` = tổng số luồng. Một kernel chạy đúng với mọi n, kể cả n lớn hơn số luồng.

**Ví dụ tính tay:** n = 10^6, block = 256.

1. grid = (1.000.000 + 255) / 256 = 1.000.255 / 256 = 3907,2 → chia nguyên của C lấy **3907**. (Kiểm: 1.000.000 / 256 = 3906,25, làm tròn lên là 3907.)
2. Tổng luồng = 3907 × 256 = 1.000.192, dư **192** luồng.
3. Block cuối có `blockIdx.x` = 3906, bắt đầu từ i = 3906 × 256 = 999.936. Phần tử hợp lệ cuối cùng là 999.999, nên block này chỉ có 1.000.000 − 999.936 = **64** luồng làm việc, 192 luồng còn lại (i từ 1.000.000 đến 1.000.191) bị `if (i < n)` chặn. Thiếu dòng đó là 192 lần ghi ra ngoài mảng.
4. Luồng `blockIdx.x = 2`, `threadIdx.x = 5` làm phần tử i = 2 × 256 + 5 = 517.
5. Grid-stride: RTX 5060 có 3.840 CUDA core ([trang NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/)); nếu mỗi SM 128 core thì là 30 SM (con số này chương trình dưới in ra để bạn kiểm). grid = 4 × 30 = 120, stride = 120 × 256 = 30.720. Mỗi luồng làm 1.000.000 / 30.720 ≈ 32,55 phần tử: 30.720 × 32 = 983.040, còn 16.960 phần tử, nên 16.960 luồng đầu làm 33 phần tử, số còn lại làm 32.

Giới hạn cần nhớ: `block` tối đa 1024 luồng; chọn bội của 32 (kích thước warp, Bài giảng 1) để không có warp thiếu luồng. 128, 256, 512 là các lựa chọn thường gặp.

**Code** (`s3_index_1d.cu`):

```cpp
// s3_index_1d.cu — chi so 1D: mot luong mot phan tu va grid-stride loop
#include <cstdio>
#include <cuda_runtime.h>

// Kieu 1: moi luong lo dung 1 phan tu. Can grid du lon de phu het n.
__global__ void scale_1to1(float* x, float alpha, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) x[i] *= alpha;          // luong thua (i >= n) khong lam gi
}

// Kieu 2: grid-stride loop. Grid co dinh, moi luong nhay buoc = tong so luong.
__global__ void scale_stride(float* x, float alpha, int n) {
    int stride = gridDim.x * blockDim.x;
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < n; i += stride)
        x[i] *= alpha;
}

int main() {
    const int n = 1000000;                       // 10^6
    float* d_x;
    cudaMalloc((void**)&d_x, n * sizeof(float));

    int block = 256;
    int grid = (n + block - 1) / block;          // = 3907
    printf("kieu 1: grid=%d, tong luong=%d, luong thua=%d\n",
           grid, grid * block, grid * block - n);
    scale_1to1<<<grid, block>>>(d_x, 2.0f, n);

    int dev = 0, sm = 0;
    cudaGetDevice(&dev);
    cudaDeviceProp prop;
    cudaGetDeviceProperties(&prop, dev);
    sm = prop.multiProcessorCount;
    int grid2 = 4 * sm;                          // vai block moi SM, khong phu thuoc n
    printf("kieu 2: %d SM -> grid=%d, stride=%d\n", sm, grid2, grid2 * block);
    scale_stride<<<grid2, block>>>(d_x, 2.0f, n);

    cudaDeviceSynchronize();
    cudaFree(d_x);
    return 0;
}
```

Dòng đầu in ra chắc chắn là `kieu 1: grid=3907, tong luong=1000192, luong thua=192` (thuần số học). Dòng hai phụ thuộc số SM thật của GPU. (Dữ liệu `d_x` chưa được gán, vì ví dụ chỉ minh hoạ cách chia luồng.)

**Khác CPU ở đâu:** trên CPU, `i` là biến đếm của vòng `for` do bạn tăng dần, và điều kiện `i < n` nằm sẵn trong vòng lặp. Trên GPU, `i` được **tính ra** từ tọa độ của luồng, không ai tăng nó; điều kiện `i < n` phải tự viết vì số luồng hiếm khi khớp đúng n. Grid-stride loop là cách đưa vòng `for` quen thuộc trở lại, nhưng bước nhảy là tổng số luồng chứ không phải 1, để các luồng cạnh nhau vẫn đọc các ô cạnh nhau. Cũng khác với OpenMP chia mảng thành các đoạn liền cho mỗi lõi: trên GPU chia đoạn liền (luồng 0 làm 0–32, luồng 1 làm 33–65...) là cách chậm, lý do sẽ học ở phần coalescing.

**Liên hệ AI:** các kernel elementwise của PyTorch (`relu`, `add`, `mul`...) đều có dạng này: tensor bao nhiêu chiều cũng được duỗi thành một mảng 1D rồi chia cho các luồng. Tensor cỡ `[32, 4096]` có 131.072 phần tử; với block 256 cần grid = 512.

### 4. Chỉ số 2D

**Vì sao cần:** ảnh, ma trận trọng số, attention score đều là bảng hai chiều. CUDA cho phép xếp luồng theo lưới 2D để mỗi luồng biết ngay mình lo hàng nào, cột nào, không phải chia lấy dư.

**Trực giác:** lát gạch một sân hình chữ nhật bằng các tấm thảm vuông 16 × 16 ô. Mỗi tấm thảm là một block `dim3 block(16, 16)`, số tấm theo hai chiều là `dim3 grid(gx, gy)`. Quy ước trong khoá: **x ứng với cột, y ứng với hàng**, giống toạ độ trên màn hình. Thảm ở mép phải và mép dưới thường lòi ra ngoài sân, nên phải kiểm biên **cả hai chiều**. Bộ nhớ thì vẫn là một dải thẳng, nên cuối cùng (hàng, cột) được đổi về chỉ số 1D: `idx = row * cols + col` (lưu theo hàng, row-major). Công thức `blockIdx.y * blockDim.y + threadIdx.y` giống ví dụ `MatAdd` trong [CUDA C++ Programming Guide](https://docs.nvidia.com/cuda/archive/12.8.0/cuda-c-programming-guide/index.html).

**Ví dụ tính tay:** ma trận 1000 hàng × 1500 cột, block 16 × 16 = 256 luồng.

1. grid.x (theo cột) = ceil(1500 / 16) = ceil(93,75) = **94**; grid.y (theo hàng) = ceil(1000 / 16) = ceil(62,5) = **63**.
2. Tổng luồng = (94 × 16) × (63 × 16) = 1504 × 1008 = 1.516.032, so với 1.500.000 phần tử: dư 16.032 luồng, nằm ở 4 cột thừa bên phải và 8 hàng thừa bên dưới.
3. Phần tử (row = 500, col = 730) do luồng nào làm? Theo cột: 730 / 16 = 45 dư 10 → `blockIdx.x = 45`, `threadIdx.x = 10`. Theo hàng: 500 / 16 = 31 dư 4 → `blockIdx.y = 31`, `threadIdx.y = 4`. Kiểm lại: 45 × 16 + 10 = 730, 31 × 16 + 4 = 500.
4. Chỉ số trong bộ nhớ: idx = 500 × 1500 + 730 = **750.730**.

**Code** (`s4_index_2d.cu`):

```cpp
// s4_index_2d.cu — chi so 2D cho ma tran rows x cols luu theo hang (row-major)
#include <cstdio>
#include <cuda_runtime.h>

__global__ void mat_add(const float* A, const float* B, float* C, int rows, int cols) {
    int col = blockIdx.x * blockDim.x + threadIdx.x;   // x <-> cot
    int row = blockIdx.y * blockDim.y + threadIdx.y;   // y <-> hang
    if (row < rows && col < cols) {                    // kiem bien CA HAI chieu
        int idx = row * cols + col;                    // doi (row, col) -> chi so 1D
        C[idx] = A[idx] + B[idx];
    }
}

int main() {
    const int rows = 1000, cols = 1500;
    const size_t bytes = (size_t)rows * cols * sizeof(float);
    float *d_A, *d_B, *d_C;
    cudaMalloc((void**)&d_A, bytes);
    cudaMalloc((void**)&d_B, bytes);
    cudaMalloc((void**)&d_C, bytes);

    dim3 block(16, 16);                                // 256 luong / block
    dim3 grid((cols + block.x - 1) / block.x,          // 94
              (rows + block.y - 1) / block.y);         // 63
    printf("grid=(%u,%u), block=(%u,%u)\n", grid.x, grid.y, block.x, block.y);
    mat_add<<<grid, block>>>(d_A, d_B, d_C, rows, cols);

    cudaDeviceSynchronize();
    cudaFree(d_A); cudaFree(d_B); cudaFree(d_C);
    return 0;
}
```

Kết quả mong đợi (tính tay): `grid=(94,63), block=(16,16)`.

**Khác CPU ở đâu:** trên CPU bạn viết hai vòng `for` lồng nhau, vòng ngoài chạy hàng, vòng trong chạy cột, và chỉ cần một điều kiện dừng mỗi vòng. Trên GPU cả hai vòng đều biến mất, thay bằng `(row, col)` tính từ toạ độ luồng, và phải kiểm biên hai chiều cùng lúc. Một điểm dễ nhầm: trên CPU chỉ số đầu tiên (`i`) thường là hàng; trong CUDA `x` (thành phần đầu của `dim3`) nên là cột, vì các luồng cạnh nhau theo `threadIdx.x` nằm trong cùng một warp và nên đọc các ô cạnh nhau trong cùng một hàng. Đảo ngược (x là hàng) vẫn ra kết quả đúng nhưng chậm hơn.

**Liên hệ AI:** ma trận attention score của một head có cỡ `[seq, seq]`; kernel softmax hay mask thường giao mỗi hàng (một token truy vấn) cho một block hoặc một nhóm luồng. Phép nhân ma trận (tuần sau) cũng dùng lưới 2D: mỗi block tính một ô vuông của ma trận kết quả.

### 5. Kiểm tra lỗi: kernel chạy bất đồng bộ

**Vì sao cần:** mọi hàm CUDA Runtime trả về một mã `cudaError_t`, nhưng CUDA không tự dừng chương trình khi có lỗi. Bỏ qua mã lỗi thì kernel có thể không hề chạy, `cudaMemcpy` chép về rác, và bạn mất cả buổi tìm lỗi ở chỗ khác. Code trong mục 2 có đúng lỗi này.

**Trực giác:** gọi kernel giống bỏ một đơn hàng vào hòm thư rồi đi về ngay: "Kernel launches are asynchronous with respect to the host" ([API synchronization behavior](https://docs.nvidia.com/cuda/cuda-runtime-api/api-sync-behavior.html)). Lỗi vì thế đến vào hai thời điểm khác nhau:

| Loại lỗi | Ví dụ | Bắt bằng |
| --- | --- | --- |
| Lỗi lúc gửi đơn (cấu hình kernel sai) | block > 1024 luồng, biên dịch thiếu kiến trúc GPU | `cudaGetLastError()` ngay sau `<<<...>>>` |
| Lỗi lúc làm hàng (trong khi kernel chạy) | ghi ra ngoài mảng được cấp | `cudaDeviceSynchronize()` (hoặc lệnh đồng bộ bất kỳ sau đó) |

`cudaGetLastError` "trả về lỗi cuối cùng do bất kỳ lời gọi runtime nào gây ra" rồi đặt lại về `cudaSuccess`; `cudaPeekAtLastError` đọc mà không đặt lại ([Error Handling](https://docs.nvidia.com/cuda/cuda-runtime-api/group__CUDART__ERROR.html)). Gom việc kiểm tra vào một macro `CUDA_CHECK` bọc quanh mọi lời gọi, in tên lỗi, file, dòng.

**Ví dụ tính tay:**

1. Gọi `fill<<<n / 2048, 2048>>>` với n = 2^20: grid = 512, block = 2048 > 1024. Kernel **không được phóng**, không ô nào được ghi. Mã lỗi là `cudaErrorInvalidConfiguration` ("invalid configuration argument").
2. Bỏ dòng `if (i < n)` trong ví dụ n = 10^6 ở mục 3: 192 luồng ghi quá cuối mảng, tức 192 × 4 = 768 byte. Kernel vẫn được phóng, `cudaGetLastError` ngay sau đó thường trả về thành công. 768 byte thừa có thể rơi vào vùng nhớ khác mà không báo gì, hoặc gây lỗi "an illegal memory access was encountered" ở lần đồng bộ sau. Công cụ `compute-sanitizer` đi kèm CUDA Toolkit chạy chương trình và báo đúng dòng ghi ra ngoài: `compute-sanitizer ./s5_errors`.

**Code** (`cuda_check.h`, dùng cho mọi file từ đây):

```cpp
// cuda_check.h — dung chung cho moi bai
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cuda_runtime.h>

#define CUDA_CHECK(call)                                                   \
    do {                                                                   \
        cudaError_t err_ = (call);                                         \
        if (err_ != cudaSuccess) {                                         \
            fprintf(stderr, "CUDA loi %s (%s) tai %s:%d: %s\n",            \
                    cudaGetErrorName(err_), cudaGetErrorString(err_),      \
                    __FILE__, __LINE__, #call);                            \
            exit(EXIT_FAILURE);                                            \
        }                                                                  \
    } while (0)

// Goi ngay sau kernel<<<...>>>: bat loi cau hinh luc phong (khong cho kernel xong)
#define CUDA_CHECK_LAUNCH() CUDA_CHECK(cudaGetLastError())
```

`s5_errors.cu`:

```cpp
// s5_errors.cu — hai loai loi: loi luc phong kernel va loi luc kernel dang chay
#include "cuda_check.h"

__global__ void fill(float* x, float v, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) x[i] = v;
}

int main() {
    const int n = 1 << 20;
    float* d_x;
    CUDA_CHECK(cudaMalloc((void**)&d_x, n * sizeof(float)));

    // Loi 1: block 2048 > 1024 luong -> kernel KHONG duoc phong.
    fill<<<n / 2048, 2048>>>(d_x, 1.0f, n);
    cudaError_t e = cudaGetLastError();          // doc va XOA loi
    printf("sau launch block=2048: %s\n", cudaGetErrorString(e));

    // Cach dung: kiem ca hai thoi diem
    fill<<<(n + 255) / 256, 256>>>(d_x, 1.0f, n);
    CUDA_CHECK_LAUNCH();                         // loi cau hinh / phong
    CUDA_CHECK(cudaDeviceSynchronize());         // loi xay ra TRONG kernel
    printf("lan phong dung: OK\n");

    CUDA_CHECK(cudaFree(d_x));
    return 0;
}
```

Kết quả mong đợi (chưa chạy): dòng đầu `sau launch block=2048: invalid configuration argument`, dòng hai `lan phong dung: OK`. Nếu ở lần phóng đúng bạn thấy `cudaErrorNoKernelImageForDevice` thì file được biên dịch thiếu `-arch=sm_120` (mục 9).

Một điểm cần biết: lỗi truy cập bộ nhớ trái phép trong kernel làm hỏng ngữ cảnh CUDA của tiến trình; mọi lời gọi sau đó đều trả về cùng lỗi đó, và cách duy nhất là khởi động lại chương trình. Lỗi cấu hình như block = 2048 thì không, `cudaGetLastError` xoá nó và chương trình chạy tiếp được, như code trên.

**Khác CPU ở đâu:** trên CPU, ghi ra ngoài mảng thường sập ngay tại dòng sai (segfault), và trình gỡ lỗi chỉ đúng dòng đó. Trên GPU, lỗi hiện ra ở **một lời gọi sau đó**, có khi cách xa dòng gây lỗi nhiều lệnh; chương trình không sập mà chỉ có mã lỗi nếu bạn chịu đọc. Vì vậy khi gỡ lỗi, đặt `CUDA_CHECK(cudaDeviceSynchronize())` ngay sau kernel nghi ngờ; khi đã chạy đúng thì bỏ bớt, vì mỗi lần đồng bộ bắt CPU ngồi chờ.

**Liên hệ AI:** thông báo quen thuộc của PyTorch "CUDA error: device-side assert triggered ... CUDA kernel errors might be asynchronously reported at some other API call" chính là hiện tượng trên; PyTorch gợi ý đặt `CUDA_LAUNCH_BLOCKING=1` để mỗi kernel chạy đồng bộ và lỗi báo đúng chỗ. Nguyên nhân hay gặp là nhãn lớp nằm ngoài khoảng `[0, số lớp)` khi tính cross-entropy: một lần đọc ra ngoài mảng trong kernel.

### 6. Đo thời gian bằng cudaEvent

**Vì sao cần:** vì kernel trả về ngay, bấm đồng hồ CPU trước và sau `<<<...>>>` chỉ đo thời gian **gửi lệnh**. Bạn sẽ thấy một con số cỡ micro giây và kết luận sai rằng GPU nhanh hơn CPU hàng nghìn lần. Lab 2 so CPU, OpenMP, GPU, nên phải đo đúng ngay từ đầu.

**Trực giác:** GPU làm việc theo một hàng đợi lệnh (stream, mục 8). `cudaEventRecord(start)` thả một cái mốc vào hàng đợi; khi GPU làm tới mốc đó, nó ghi lại giờ. Hai mốc kẹp kernel ở giữa cho thời gian GPU thực sự bận. `cudaEventElapsedTime` trả về khoảng cách hai mốc "tính bằng mili giây, độ phân giải khoảng 0,5 micro giây"; cả hai mốc phải đã xong, nên trước đó gọi `cudaEventSynchronize(stop)` ([Event Management](https://docs.nvidia.com/cuda/cuda-runtime-api/group__CUDART__EVENT.html)).

**Ví dụ tính tay:** cộng vector n = 2^24 = 16.777.216 số float32.

1. Dữ liệu kernel đụng tới: đọc a, b, ghi c = 3 × 64 MiB = 201.326.592 B.
2. Thời gian tối thiểu ở 448 GB/s: 201.326.592 / 448×10^9 ≈ **0,449 ms**.
3. Nếu `cudaEvent` đo được 0,56 ms (số ví dụ) thì băng thông đạt = 201.326.592 / 0,56×10^-3 ≈ 359 GB/s, bằng 80% lý thuyết.
4. Nếu đồng hồ CPU không đồng bộ báo vài micro giây, thì "băng thông" suy ra sẽ vượt xa 448 GB/s. Một con số vượt trần vật lý là dấu hiệu đo sai.

**Code** (`s6_timing.cu`):

```cpp
// s6_timing.cu — do kernel bang cudaEvent, va bay cua viec do bang dong ho CPU
#include <chrono>
#include "cuda_check.h"

__global__ void vec_add(const float* a, const float* b, float* c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) c[i] = a[i] + b[i];
}

int main() {
    const int n = 1 << 24;                        // 16.777.216 phan tu, 64 MiB / mang
    const size_t bytes = (size_t)n * sizeof(float);
    float *d_a, *d_b, *d_c;
    CUDA_CHECK(cudaMalloc((void**)&d_a, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_b, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_c, bytes));
    int block = 256, grid = (n + block - 1) / block;

    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);   // chay khoi dong (warm-up), bo so do
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaDeviceSynchronize());

    // (A) SAI: dong ho CPU khong cho GPU -> chi do thoi gian GUI lenh
    auto t0 = std::chrono::high_resolution_clock::now();
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);
    auto t1 = std::chrono::high_resolution_clock::now();
    CUDA_CHECK(cudaDeviceSynchronize());
    auto t2 = std::chrono::high_resolution_clock::now();
    double ms_launch = std::chrono::duration<double, std::milli>(t1 - t0).count();
    double ms_sync   = std::chrono::duration<double, std::milli>(t2 - t0).count();

    // (B) DUNG: cudaEvent ghi moc thoi gian ngay tren GPU
    cudaEvent_t start, stop;
    CUDA_CHECK(cudaEventCreate(&start));
    CUDA_CHECK(cudaEventCreate(&stop));
    CUDA_CHECK(cudaEventRecord(start));
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaEventRecord(stop));
    CUDA_CHECK(cudaEventSynchronize(stop));       // cho toi khi GPU di qua moc stop
    float ms_event = 0.0f;
    CUDA_CHECK(cudaEventElapsedTime(&ms_event, start, stop));

    double gb = 3.0 * bytes / 1e9;                // doc a, b + ghi c
    printf("CPU, khong sync : %.3f ms (chi la thoi gian gui lenh)\n", ms_launch);
    printf("CPU, co sync    : %.3f ms\n", ms_sync);
    printf("cudaEvent       : %.3f ms -> %.1f GB/s\n", ms_event, gb / (ms_event / 1e3));

    CUDA_CHECK(cudaEventDestroy(start)); CUDA_CHECK(cudaEventDestroy(stop));
    CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b)); CUDA_CHECK(cudaFree(d_c));
    return 0;
}
```

Chưa chạy trên GPU thật, nên không có số dán vào. Điều chắc chắn về thứ tự: dòng 1 nhỏ hơn hẳn hai dòng còn lại; dòng 3 không thể dưới 0,449 ms; dòng 2 lớn hơn dòng 3 một chút vì còn gồm thời gian gửi lệnh và đánh thức CPU. Lần chạy khởi động bị bỏ vì lần gọi CUDA đầu tiên còn tốn chi phí khởi tạo.

**Khác CPU ở đâu:** trên CPU, hàm chạy xong mới trả về, nên `now()` trước và sau là đủ. Trên GPU có hai đồng hồ chạy song song: CPU đã chạy tiếp trong khi GPU còn làm. Muốn dùng đồng hồ CPU phải `cudaDeviceSynchronize()` trước khi bấm giờ lần hai (cách A, dòng 2); `cudaEvent` gọn hơn và đo đúng phần việc của GPU. Khi so với CPU trong Lab 2, ghi rõ con số có gồm thời gian chép qua PCIe hay không: theo mục 2, phần chép có thể lớn gấp hàng chục lần phần kernel.

**Liên hệ AI:** trong PyTorch, `time.time()` quanh `model(x)` gặp đúng bẫy này. Cách đúng là gọi `torch.cuda.synchronize()` trước khi bấm giờ, hoặc dùng `torch.cuda.Event(enable_timing=True)`, lớp bọc quanh chính `cudaEvent`. Số "token/giây" bạn đo ở các tuần LLM cũng phải đo theo cách này.

### 7. Pinned memory và băng thông PCIe

**Vì sao cần:** mục 2 cho thấy chép qua PCIe thường tốn hơn cả kernel. Pinned memory là cách rẻ nhất để đẩy tốc độ chép lên gần trần PCIe, và là điều kiện bắt buộc để dùng stream ở mục 8.

**Trực giác:** bộ nhớ từ `malloc` là **pageable**: hệ điều hành được quyền dời trang nhớ sang chỗ khác hay đẩy ra đĩa bất cứ lúc nào. Bộ chép DMA của GPU đọc thẳng RAM theo địa chỉ vật lý, nên không dám đọc vùng có thể bị dời đi giữa chừng. Vì vậy driver phải chép dữ liệu của bạn sang một vùng đệm đã khoá trước, rồi mới đẩy qua PCIe: hai lần chép thay vì một. `cudaMallocHost` cấp luôn vùng nhớ **page-locked** (pinned), bỏ được bước trung gian. Tài liệu NVIDIA ghi vùng này "đọc ghi được với băng thông cao hơn nhiều so với pageable", nhưng cũng cảnh báo khoá quá nhiều "có thể làm giảm hiệu năng hệ thống" và khuyên dùng "một cách dè sẻn" cho vùng đệm trao đổi ([Memory Management](https://docs.nvidia.com/cuda/cuda-runtime-api/group__CUDART__MEMORY.html)). Giải phóng bằng `cudaFreeHost`, không phải `free`.

**Ví dụ tính tay:** PC khoá học chạy PCIe 3.0 x8.

1. Trần lý thuyết: 8 GT/s × 128/130 ÷ 8 bit ≈ 0,985 GB/s mỗi làn; × 8 làn ≈ **7,88 GB/s** mỗi chiều.
2. Chép 256 MiB = 268.435.456 B: ít nhất 268.435.456 / 7,88×10^9 ≈ **34,1 ms**.
3. Nếu pinned đạt 6,3 GB/s (khoảng 80% trần, ước lượng của Lab 1, chưa phải số đo): 268.435.456 / 6,3×10^9 ≈ 42,6 ms.
4. Nếu pageable chỉ được nửa pinned (trường hợp xấu mà Lab 1 nêu): khoảng 85 ms. Cùng một lệnh `cudaMemcpy`, chỉ đổi cách cấp RAM, có thể chênh gấp đôi.

**Code** (`s7_pinned.cu`):

```cpp
// s7_pinned.cu — so sanh bang thong H2D tu bo nho pageable (malloc) va pinned (cudaMallocHost)
#include <cstring>
#include "cuda_check.h"

static float time_h2d(void* dst, const void* src, size_t bytes, int reps) {
    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a));
    CUDA_CHECK(cudaEventCreate(&b));
    CUDA_CHECK(cudaMemcpy(dst, src, bytes, cudaMemcpyHostToDevice));   // warm-up
    CUDA_CHECK(cudaEventRecord(a));
    for (int r = 0; r < reps; ++r)
        CUDA_CHECK(cudaMemcpy(dst, src, bytes, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaEventSynchronize(b));
    float ms = 0.0f;
    CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    return ms / reps;
}

int main() {
    const size_t bytes = 256u << 20;               // 256 MiB
    const int reps = 10;

    void* d_buf;
    CUDA_CHECK(cudaMalloc(&d_buf, bytes));

    void* h_pageable = malloc(bytes);              // RAM thuong, he dieu hanh co the doi trang
    void* h_pinned;
    CUDA_CHECK(cudaMallocHost(&h_pinned, bytes));  // RAM bi khoa trang (page-locked)
    memset(h_pageable, 1, bytes);                  // cham vao moi trang de he dieu hanh cap that
    memset(h_pinned, 1, bytes);

    float ms_pg = time_h2d(d_buf, h_pageable, bytes, reps);
    float ms_pn = time_h2d(d_buf, h_pinned, bytes, reps);
    printf("pageable: %.2f ms -> %.2f GB/s\n", ms_pg, bytes / (ms_pg / 1e3) / 1e9);
    printf("pinned  : %.2f ms -> %.2f GB/s\n", ms_pn, bytes / (ms_pn / 1e3) / 1e9);
    printf("ly thuyet PCIe 3.0 x8: 7.88 GB/s\n");

    free(h_pageable);
    CUDA_CHECK(cudaFreeHost(h_pinned));            // pinned phai tra bang cudaFreeHost
    CUDA_CHECK(cudaFree(d_buf));
    return 0;
}
```

Chưa chạy trên GPU thật. Điều chắc chắn: không dòng nào được vượt 7,88 GB/s; vượt là đo sai. Lab 1 đo đầy đủ cả hai chiều. Trên WSL2, NVIDIA ghi rõ lượng pinned memory ứng dụng dùng được bị giới hạn ([CUDA on WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html)); nếu `cudaMallocHost` báo thiếu bộ nhớ, giảm 256 MiB xuống 64 MiB.

**Khác CPU ở đâu:** trên CPU, `malloc` là `malloc`; bạn không bao giờ phải nghĩ hệ điều hành có dời trang hay không, vì CPU đọc qua bảng trang nên dời đi vẫn đọc đúng. GPU chép bằng DMA, không qua bảng trang của CPU, nên **cách cấp phát RAM ở host ảnh hưởng tới tốc độ GPU**. Mặt trái: pinned memory là RAM bị giữ chặt, hệ điều hành và các chương trình khác không dùng được, nên chỉ dùng cho vùng đệm trao đổi, không phải mọi mảng.

**Liên hệ AI:** `DataLoader(..., pin_memory=True)` của PyTorch đặt mỗi batch vào pinned memory, và `x.to("cuda", non_blocking=True)` chỉ thực sự bất đồng bộ khi `x` nằm trong pinned memory. Khi nạp trọng số một model 7B bản BF16 (khoảng 15 GB) lên GPU qua PCIe 3.0 x8, riêng phần chép đã tốn ít nhất 15 / 7,88 ≈ 1,9 giây; còn RTX 5060 8 GB thì không chứa nổi 15 GB, đó là lý do các tuần LLM dùng bản lượng tử hoá.

### 8. Stream và chồng chép copy với tính toán

**Vì sao cần:** ở mục 2, GPU ngồi chơi trong lúc chép lên, PCIe ngồi chơi trong lúc kernel chạy. Nếu cho hai việc chạy cùng lúc trên các phần dữ liệu khác nhau thì tổng thời gian giảm mà không cần viết lại kernel.

**Trực giác:** một **stream** là một hàng đợi lệnh: lệnh trong cùng stream chạy đúng thứ tự, lệnh ở các stream khác nhau được phép chạy chồng lên nhau. Giống dây chuyền giặt, sấy: chia đồ thành 4 mẻ, mẻ 1 vào máy sấy thì mẻ 2 vào máy giặt. Mỗi mẻ đi qua 3 khâu trong stream riêng của nó: `cudaMemcpyAsync` lên, kernel `<<<grid, block, 0, stream>>>`, `cudaMemcpyAsync` về. Ba điều kiện để chồng chép thật sự xảy ra:

1. Bộ nhớ host là **pinned**. Với pageable, `cudaMemcpyAsync` "có thể đồng bộ với host" vì driver phải chép qua vùng đệm ([API synchronization behavior](https://docs.nvidia.com/cuda/cuda-runtime-api/api-sync-behavior.html)).
2. Dùng stream **khác 0**. Stream mặc định kiểu cũ (legacy default stream) đồng bộ ngầm với mọi stream khác ([Stream synchronization behavior](https://docs.nvidia.com/cuda/cuda-runtime-api/stream-sync-behavior.html)), nên mọi lệnh trên stream 0 chặn dây chuyền. Code dưới cố ý dùng đúng tính chất này để đặt mốc đo: sự kiện ghi trên stream 0 tự đợi mọi stream.
3. GPU có bộ chép riêng. `cudaDeviceProp::asyncEngineCount` cho biết số bộ chép; bằng 2 thì chép lên và chép về cũng chạy cùng lúc được. Chương trình in con số này của máy bạn.

**Ví dụ tính tay:** quy tắc dây chuyền hai khâu: nếu chạy tuần tự mất A + B, chia làm K phần thì mất khoảng max(A, B) + min(A, B) / K.

1. Cộng vector n = 2^24 (mỗi mảng 64 MiB), pinned đạt 6,3 GB/s (ước lượng). Chép lên a, b: 134.217.728 / 6,3×10^9 ≈ 21,3 ms. Kernel: ≈ 0,45 ms (mục 6). Chép về c: 67.108.864 / 6,3×10^9 ≈ 10,7 ms. Tuần tự ≈ **32,4 ms**.
2. 4 stream, GPU có 2 bộ chép: chép lên (21,3 ms) chồng với chép về (10,7 ms) → khoảng 21,3 + 10,7 / 4 ≈ **24 ms**, nhanh hơn khoảng 26%. Phần kernel quá nhỏ nên gần như toàn bộ lợi đến từ việc chép hai chiều cùng lúc. Chỉ có 1 bộ chép thì hai chiều chép phải xếp hàng, gần như không lợi gì.
3. Trường hợp lợi nhất: kernel nặng bằng phần chép, A = B = 32 ms. Tuần tự 64 ms; 4 stream ≈ 32 + 32 / 4 = **40 ms**. Tham số `iters` trong code dùng để tăng lượng tính và thử trường hợp này.

**Code** (`s8_streams.cu`; chạy `./s8_streams 1` rồi tăng dần, ví dụ `./s8_streams 2000`):

```cpp
// s8_streams.cu — chia du lieu thanh K phan, moi phan mot stream: copy len, tinh, copy ve
#include "cuda_check.h"

__global__ void work(const float* a, const float* b, float* c, int n, int iters) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) {
        float x = a[i], y = b[i];
        for (int k = 0; k < iters; ++k) x = x * 0.999f + y;   // tang luong tinh de de thay chong cheo
        c[i] = x;
    }
}

int main(int argc, char** argv) {
    const int n = 1 << 24;                        // 16.777.216 phan tu
    const int K = 4;                              // so stream / so phan
    const int chunk = n / K;                      // 4.194.304 phan tu moi phan
    const size_t bytes = (size_t)n * sizeof(float), cbytes = (size_t)chunk * sizeof(float);
    const int iters = (argc > 1) ? atoi(argv[1]) : 1;
    const int block = 256, cgrid = (chunk + block - 1) / block, grid = (n + block - 1) / block;

    float *h_a, *h_b, *h_c;                       // BAT BUOC pinned de copy that su bat dong bo
    CUDA_CHECK(cudaMallocHost((void**)&h_a, bytes));
    CUDA_CHECK(cudaMallocHost((void**)&h_b, bytes));
    CUDA_CHECK(cudaMallocHost((void**)&h_c, bytes));
    for (int i = 0; i < n; ++i) { h_a[i] = 1.0f; h_b[i] = 2.0f; }
    float *d_a, *d_b, *d_c;
    CUDA_CHECK(cudaMalloc((void**)&d_a, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_b, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_c, bytes));

    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    printf("asyncEngineCount (so bo copy) = %d\n", p.asyncEngineCount);

    cudaEvent_t t0, t1;
    CUDA_CHECK(cudaEventCreate(&t0));
    CUDA_CHECK(cudaEventCreate(&t1));
    float ms;

    // (A) Tuan tu: mot stream mac dinh, copy het -> tinh het -> copy het
    work<<<grid, block>>>(d_a, d_b, d_c, n, iters);           // warm-up
    CUDA_CHECK(cudaDeviceSynchronize());
    CUDA_CHECK(cudaEventRecord(t0));
    CUDA_CHECK(cudaMemcpy(d_a, h_a, bytes, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaMemcpy(d_b, h_b, bytes, cudaMemcpyHostToDevice));
    work<<<grid, block>>>(d_a, d_b, d_c, n, iters);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaMemcpy(h_c, d_c, bytes, cudaMemcpyDeviceToHost));
    CUDA_CHECK(cudaEventRecord(t1));
    CUDA_CHECK(cudaEventSynchronize(t1));
    CUDA_CHECK(cudaEventElapsedTime(&ms, t0, t1));
    printf("tuan tu      : %.2f ms\n", ms);

    // (B) K stream: phan s copy len trong khi phan s-1 dang tinh, phan s-2 dang copy ve
    cudaStream_t st[K];
    for (int s = 0; s < K; ++s) CUDA_CHECK(cudaStreamCreate(&st[s]));
    CUDA_CHECK(cudaEventRecord(t0));               // stream mac dinh: cho moi viec truoc do
    for (int s = 0; s < K; ++s) {
        size_t off = (size_t)s * chunk;
        CUDA_CHECK(cudaMemcpyAsync(d_a + off, h_a + off, cbytes, cudaMemcpyHostToDevice, st[s]));
        CUDA_CHECK(cudaMemcpyAsync(d_b + off, h_b + off, cbytes, cudaMemcpyHostToDevice, st[s]));
        work<<<cgrid, block, 0, st[s]>>>(d_a + off, d_b + off, d_c + off, chunk, iters);
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaMemcpyAsync(h_c + off, d_c + off, cbytes, cudaMemcpyDeviceToHost, st[s]));
    }
    CUDA_CHECK(cudaEventRecord(t1));               // stream mac dinh: cho moi stream xong
    CUDA_CHECK(cudaEventSynchronize(t1));
    CUDA_CHECK(cudaEventElapsedTime(&ms, t0, t1));
    printf("%d stream     : %.2f ms\n", K, ms);

    for (int s = 0; s < K; ++s) CUDA_CHECK(cudaStreamDestroy(st[s]));
    CUDA_CHECK(cudaEventDestroy(t0)); CUDA_CHECK(cudaEventDestroy(t1));
    CUDA_CHECK(cudaFreeHost(h_a)); CUDA_CHECK(cudaFreeHost(h_b)); CUDA_CHECK(cudaFreeHost(h_c));
    CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b)); CUDA_CHECK(cudaFree(d_c));
    return 0;
}
```

Chưa chạy trên GPU thật. Code này chạy đúng với stream mặc định kiểu cũ (mặc định của `nvcc`); nếu biên dịch với `--default-stream per-thread` thì mốc `t0`, `t1` không còn tự đợi các stream khác và phải thay bằng `cudaDeviceSynchronize()` cộng đồng hồ CPU. Công cụ Nsight Systems vẽ được dòng thời gian của từng stream để bạn thấy tận mắt các khâu chồng lên nhau.

**Khác CPU ở đâu:** trên CPU, muốn hai việc chạy song song bạn tạo hai luồng hệ điều hành (hay OpenMP), mỗi luồng tự chạy code của nó. Trên GPU, **một** luồng CPU xếp lệnh vào nhiều stream rồi đi làm việc khác; chính phần cứng GPU (bộ chép và các SM) chạy song song. Stream không phải luồng: nó là một hàng đợi có thứ tự, và song song chỉ có giữa các hàng đợi khác nhau.

**Liên hệ AI:** khi huấn luyện, `pin_memory=True` cộng `non_blocking=True` cho phép chép batch kế tiếp trong khi GPU đang tính batch hiện tại, đúng kỹ thuật của mục này. Các công cụ chạy model lớn hơn VRAM bằng cách để một phần trọng số ở RAM (offload) cũng phải chép lớp kế tiếp chồng với lúc tính lớp hiện tại, nếu không PCIe sẽ quyết định tốc độ.

### 9. Biên dịch bằng nvcc và chạy trên Linux, Windows, WSL2

**Vì sao cần:** biên dịch sai kiến trúc thì chương trình vẫn ra file chạy, nhưng kernel không chạy và báo "no kernel image is available for execution on the device". Đây là lỗi hay gặp nhất với card đời mới như RTX 5060.

**Trực giác:** `nvcc` tách file `.cu` làm hai. Phần host giao cho trình biên dịch C++ thường (`gcc` trên Linux, `cl.exe` của MSVC trên Windows). Phần device được dịch thành hai dạng: **cubin** là mã máy cho đúng một thế hệ GPU (`sm_XX`), và **PTX** là mã trung gian mà driver có thể dịch tiếp lúc chạy cho GPU mới hơn. NVIDIA viết "khác với cubin, PTX tương thích về sau" ([Blackwell Compatibility Guide](https://docs.nvidia.com/cuda/blackwell-compatibility-guide/index.html)). Theo tài liệu nvcc, `--gpu-architecture=sm_100` tương đương `--gpu-architecture=compute_100 --gpu-code=sm_100,compute_100` ([NVCC](https://docs.nvidia.com/cuda/cuda-compiler-driver-nvcc/index.html)); cùng quy tắc, `-arch=sm_120` sinh cả cubin sm\_120 lẫn PTX compute\_120.

RTX 5060 có compute capability 12.0, tức `sm_120`. Bản ghi phát hành CUDA 12.8 ghi: "This release adds compiler support for the following Nvidia Blackwell GPU architectures", trong danh sách có SM\_120 ([CUDA 12.8 Release Notes](https://docs.nvidia.com/cuda/archive/12.8.0/cuda-toolkit-release-notes/index.html)). Vậy cần CUDA Toolkit **12.8 trở lên**; bản mới nhất lúc viết là 13.4 Update 2 ([Release Notes](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html)).

**Ví dụ tính tay:** đọc compute capability ra cờ biên dịch: `major` = 12, `minor` = 0 → ghép thành `sm_120`. Biên dịch bằng CUDA 12.6 thì `nvcc` không biết `sm_120` và dừng ngay lúc biên dịch; biên dịch bằng 12.8 nhưng quên `-arch` thì `nvcc` dùng kiến trúc mặc định của phiên bản đó, và bạn chỉ chắc chắn chạy được nếu file có cubin sm\_120 hoặc PTX đủ cũ để driver dịch lên. Ghi rõ `-arch=sm_120` là cách không phải đoán.

**Code** (`s9_devinfo.cu`, chạy đầu tiên để kiểm môi trường):

```cpp
// s9_devinfo.cu — kiem moi truong: GPU nao, compute capability bao nhieu, kernel co chay khong
#include "cuda_check.h"

__global__ void hello(int* out) { out[threadIdx.x] = threadIdx.x * 2; }

int main() {
    cudaDeviceProp p;
    CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    printf("GPU: %s, compute capability %d.%d -> can -arch=sm_%d%d\n",
           p.name, p.major, p.minor, p.major, p.minor);
    printf("SM: %d, toi da %d luong/block\n", p.multiProcessorCount, p.maxThreadsPerBlock);

    int* d_out; int h_out[4];
    CUDA_CHECK(cudaMalloc((void**)&d_out, sizeof(h_out)));
    hello<<<1, 4>>>(d_out);
    CUDA_CHECK_LAUNCH();                 // thieu -arch dung -> loi "no kernel image" o day
    CUDA_CHECK(cudaMemcpy(h_out, d_out, sizeof(h_out), cudaMemcpyDeviceToHost));
    printf("kernel tra ve: %d %d %d %d\n", h_out[0], h_out[1], h_out[2], h_out[3]);
    CUDA_CHECK(cudaFree(d_out));
    return 0;
}
```

Kết quả mong đợi trên RTX 5060 (chưa chạy): dòng đầu có `compute capability 12.0 -> can -arch=sm_120`, dòng hai `SM: 30, toi da 1024 luong/block`, dòng cuối `kernel tra ve: 0 2 4 6`.

Lệnh biên dịch và chạy, giống nhau cho mọi file của bài (đặt `cuda_check.h` cùng thư mục):

```bash
# Linux (Ubuntu) va WSL2: kiem driver va toolkit
nvidia-smi                 # phai thay RTX 5060
nvcc --version             # phai la 12.8 tro len

nvcc -O2 -arch=sm_120 -o s9_devinfo s9_devinfo.cu
./s9_devinfo

# Kiem bien dich ma khong can GPU (chi tao file .o)
nvcc -c -arch=sm_120 s2_vec_add.cu -o s2_vec_add.o

# Tim loi ghi ra ngoai mang (muc 5)
compute-sanitizer ./s5_errors
```

```bat
REM Windows: mo "x64 Native Tools Command Prompt for VS" de nvcc tim thay cl.exe
nvcc -O2 -arch=sm_120 -o s9_devinfo.exe s9_devinfo.cu
s9_devinfo.exe
```

Cài đặt theo từng nền tảng:

| Nền tảng | Driver | Toolkit | Lưu ý |
| --- | --- | --- | --- |
| Linux gốc | driver NVIDIA cho Linux | CUDA Toolkit 12.8+ từ trang tải của NVIDIA | cần `gcc` được hỗ trợ |
| Windows gốc | driver NVIDIA cho Windows | CUDA Toolkit 12.8+ bản Windows | cần Visual Studio hoặc Build Tools có MSVC; `nvcc` mặc định tìm `cl.exe` trong PATH ([NVCC](https://docs.nvidia.com/cuda/cuda-compiler-driver-nvcc/index.html)) |
| WSL2 | **chỉ** driver Windows; không cài driver Linux trong WSL | gói WSL-Ubuntu, hoặc metapackage `cuda-toolkit-12-x`; tránh `cuda`, `cuda-12-x`, `cuda-drivers` vì chúng cài driver Linux | pinned memory bị giới hạn, managed memory không đủ tính năng ([CUDA on WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html)) |

Hướng dẫn WSL của NVIDIA viết theo dòng 12.x; nếu cài 13.x, chọn gói WSL-Ubuntu của bản đó trên trang tải CUDA và giữ nguyên tắc chỉ cài toolkit, không cài driver.

**Khác CPU ở đâu:** `gcc` mặc định sinh mã x86-64 chạy được trên gần như mọi CPU Intel, AMD của mấy chục năm qua, và bạn hiếm khi phải nghĩ về đời CPU. Mã GPU thì gắn với từng thế hệ: cubin cho sm\_89 không chạy trên sm\_120, và toolkit quá cũ không biết GPU quá mới. Một lệnh `nvcc` còn gọi hai trình biên dịch cùng lúc, nên lỗi có thể đến từ phần C++ (thiếu `cl.exe`, `gcc` quá mới) chứ không chỉ từ phần GPU.

**Liên hệ AI:** PyTorch cũng là một chương trình CUDA đã biên dịch sẵn cho một danh sách kiến trúc. Bản PyTorch build với CUDA cũ hơn 12.8 không có mã cho sm\_120, nên trên RTX 50 bạn sẽ gặp cảnh báo kiểu "... with CUDA capability sm\_120 is not compatible with the current PyTorch installation" và lỗi "no kernel image" y như mục này. Cách sửa cũng giống: cài bản PyTorch dựng với CUDA 12.8 trở lên. Biến `TORCH_CUDA_ARCH_LIST` khi tự build extension CUDA của PyTorch là để chọn danh sách `sm_XX` này.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "GPU luôn nhanh hơn CPU." | Cộng vector 4 MiB: chép qua PCIe tốn khoảng 57 lần thời gian kernel. GPU chỉ thắng khi dữ liệu nằm sẵn trên GPU hoặc mỗi byte được tính nhiều lần. | 2 |
| "Con trỏ nào cũng dùng được ở cả CPU lẫn GPU." | `d_x` từ `cudaMalloc` là địa chỉ VRAM; CPU đọc nó là lỗi, và trình biên dịch không cảnh báo. | 1 |
| "`cudaMalloc` trả về bộ nhớ toàn số 0." | Không được xoá; cần thì gọi `cudaMemset`. | 2 |
| "Số luồng luôn bằng đúng n nên không cần `if (i < n)`." | n = 10^6, block 256 tạo ra 1.000.192 luồng; 192 luồng thừa sẽ ghi ra ngoài mảng. | 3 |
| "Block càng to càng nhanh." | Tối đa 1024 luồng; vượt thì kernel không chạy. Điều quan trọng là có đủ block cho cả 30 SM; 128–512 luồng mỗi block là khoảng thường dùng. | 3, 5 |
| "Trong lưới 2D, x là hàng." | Quy ước nên dùng: x là cột, để các luồng cạnh nhau đọc các ô cạnh nhau. | 4 |
| "Lệnh `<<<...>>>` trả về là kernel đã chạy xong." | Kernel bất đồng bộ với host; nó có thể chưa bắt đầu. | 5, 6 |
| "Không thấy báo lỗi là chạy đúng." | CUDA không tự dừng; phải kiểm mã lỗi sau mỗi lời gọi, sau kernel bằng `cudaGetLastError`, và khi gỡ lỗi bằng `cudaDeviceSynchronize`. | 5 |
| "Đồng hồ CPU quanh kernel cho biết kernel chạy bao lâu." | Nó chỉ đo thời gian gửi lệnh; dùng `cudaEvent` hoặc đồng bộ trước khi bấm giờ. Băng thông suy ra vượt 448 GB/s (VRAM) hay 7,88 GB/s (PCIe) là đo sai. | 6 |
| "Pinned memory nhanh hơn nên cấp mọi mảng bằng `cudaMallocHost`." | Khoá quá nhiều RAM làm chậm cả hệ thống; chỉ dùng cho vùng đệm trao đổi với GPU. Trên WSL2 lượng pinned còn bị giới hạn. | 7 |
| "`cudaMemcpyAsync` luôn bất đồng bộ." | Với bộ nhớ pageable nó có thể đồng bộ với host; muốn chồng chép phải dùng pinned và stream khác 0. | 8 |
| "Stream là một luồng CPU (hoặc một nhóm luồng GPU)." | Stream là hàng đợi lệnh có thứ tự; song song chỉ xảy ra giữa các stream khác nhau. | 8 |
| "Nhiều stream thì chương trình nhanh gấp nhiều lần." | Lợi tối đa là giấu khâu ngắn sau khâu dài: khoảng max(A, B) + min(A, B) / K. Cộng vector chỉ lợi khoảng 26%. | 8 |
| "Cài CUDA mới nhất trong WSL2 cũng như trên Linux." | Trong WSL2 chỉ cài toolkit; driver là driver Windows. Cài metapackage `cuda` sẽ kéo theo driver Linux và gây hỏng. | 9 |
| "Biên dịch được là chạy được trên mọi GPU." | Thiếu `-arch=sm_120` (hoặc toolkit cũ hơn 12.8) thì RTX 5060 báo "no kernel image". | 9 |

## Lab 1 — Đo băng thông CPU và GPU

Lab này cho bạn tự đo bốn con số: RAM CPU, PCIe (CPU ↔ GPU), VRAM GPU và một kernel copy. Bạn đặt các con số đó cạnh giới hạn lý thuyết. Kết luận cần nhớ: chép dữ liệu qua PCIe chậm hơn VRAM khoảng 50 lần, nên mọi chương trình CUDA phải hạn chế chép qua lại.

Thời lượng: khoảng 90 phút. Cần đọc trước Bài giảng 2 (cudaMalloc, cudaMemcpy, cudaEvent, pinned memory).

### Bước 0 — Chuẩn bị môi trường

**PC (Ryzen 5 4600G + RTX 5060, Windows hoặc Linux):**

1. RTX 5060 là kiến trúc Blackwell, compute capability 12.0 (`sm_120`). Bạn cần CUDA Toolkit **12.8 trở lên** (12.8 là bản đầu tiên hỗ trợ biên dịch SM\_120) hoặc CUDA 13.x. Nguồn: [CUDA 12.8 Release Notes](https://docs.nvidia.com/cuda/archive/12.8.0/cuda-toolkit-release-notes/index.html).
2. Driver: CUDA 12.8 cần driver ≥ 570.26 (Linux) hoặc ≥ 570.65 (Windows). CUDA 13.x cần driver ≥ 580 ([Release Notes hiện hành](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html)).
3. Windows: cài thêm Visual Studio Build Tools (gói "Desktop development with C++"). `nvcc` trên Windows dùng trình biên dịch `cl` của MSVC. Mở **x64 Native Tools Command Prompt** rồi mới gõ lệnh `nvcc`.
4. Linux: cài `gcc` (đã có OpenMP sẵn, cờ `-fopenmp`).
5. Kiểm tra bằng ba lệnh sau:

```bash
nvidia-smi          # thấy "NVIDIA GeForce RTX 5060" và Driver Version >= 570
nvcc --version      # thấy "release 12.8" trở lên
gcc --version       # Linux; trên Windows dùng cl hoặc gcc của MinGW
```

Mọi file `.cu` trong lab biên dịch theo cùng một mẫu:

```bash
nvcc -O2 -arch=sm_120 ten_file.cu -o ten_file
```

Nếu file `.cu` dùng thêm OpenMP ở phía CPU, thêm `-Xcompiler -fopenmp` (Linux) hoặc `-Xcompiler /openmp` (Windows).

**Mac M3:** không có GPU NVIDIA nên không chạy được CUDA. Bạn chỉ làm Bước 1, Bước 2 của Lab 1 và các bản CPU/OpenMP của Lab 2. Clang của Apple không kèm thư viện OpenMP, nên cần cài `libomp` qua Homebrew ([libomp trên Homebrew](https://formulae.brew.sh/formula/libomp)). Gói này là "keg-only", tức Homebrew không tự đưa nó vào đường dẫn mặc định, nên phải chỉ đường bằng `-I` và `-L`:

```bash
brew install libomp
OMP="$(brew --prefix libomp)"
clang -O2 -Xpreprocessor -fopenmp -I"$OMP/include" -L"$OMP/lib" -lomp bw_cpu.c -o bw_cpu
```

Lệnh clang này chưa được chạy thử trên Mac khi soạn bài. Nếu báo lỗi, xem bảng "Nếu bị kẹt" cuối lab.

### Bước 1 — Tính băng thông lý thuyết

Băng thông lý thuyết là trần mà phần cứng không thể vượt. Số đo thực tế luôn thấp hơn. Bạn tính ba con số sau.

**RAM DDR4 của CPU.** Mỗi kênh DDR4 rộng 64 bit, tức 8 byte mỗi lần truyền.

```latex
B_{\text{DDR4}} = \text{tốc độ (MT/s)} \times 8\ \text{byte} \times \text{số kênh}
```

Ví dụ: DDR4-3200, 2 kênh → 3200 × 10⁶ × 8 × 2 = 51,2 GB/s. Xem tốc độ RAM của bạn trong BIOS, Task Manager (Windows, tab Performance → Memory → Speed) hoặc `sudo dmidecode -t memory` (Linux). Cắm 1 thanh RAM = 1 kênh; 2 thanh đúng khe = 2 kênh.

**VRAM của RTX 5060.** GDDR7 28 Gbps mỗi chân, bus 128 bit: 28 × 128 / 8 = **448 GB/s**.

**PCIe giữa CPU và GPU.** RTX 5060 là card PCIe 5.0 x8, nhưng Ryzen 5 4600G chỉ hỗ trợ PCIe 3.0. Liên kết chạy ở mức thấp hơn của hai bên: PCIe 3.0 x8. Mỗi làn 8 GT/s, mã hoá 128b/130b:

```latex
B_{\text{PCIe}} = 8 \times 10^9 \times \frac{128}{130} \times 8\ \text{làn} \div 8\ \text{bit/byte} \approx 7{,}88\ \text{GB/s mỗi chiều}
```

Kiểm tra liên kết thật: `nvidia-smi -q | grep -A3 "Link"` (Linux) hoặc GPU-Z (Windows), xem dòng "Current" khi GPU đang chạy tải. Lúc rảnh, GPU tự hạ PCIe xuống Gen1 để tiết kiệm điện.

| Đại lượng | Công thức của bạn | Lý thuyết (GB/s) |
| --- | --- | --- |
| RAM DDR4 (CPU) | \_\_\_ MT/s × 8 × \_\_\_ kênh | \_\_\_ |
| PCIe 3.0 x8 | 8 × 128/130 × 8 / 8 | 7,88 |
| VRAM RTX 5060 | 28 × 128 / 8 | 448 |

### Bước 2 — Đo RAM CPU bằng memcpy (1 luồng và OpenMP)

Chương trình chép 256 MiB từ mảng `src` sang `dst`, lặp 10 lần và lấy lần nhanh nhất. Bản OpenMP chia mảng thành T khúc, mỗi luồng chép một khúc. Mảng phải lớn hơn nhiều so với cache L3 (8 MB trên 4600G), nếu không bạn đo cache chứ không phải RAM.

Mỗi dòng kết quả in hai cách tính. Cách `n/t` là "số byte chép được mỗi giây". Cách `2n/t` là lưu lượng bộ nhớ thật, vì chép n byte phải đọc n byte và ghi n byte. Khi so với lý thuyết DDR4, dùng `2n/t`.

Tạo file `bw_cpu.c`:

```c
// bw_cpu.c - Lab 1a: do bang thong bo nho CPU bang memcpy
// Bien dich (Linux/Windows MinGW): gcc -O2 -fopenmp bw_cpu.c -o bw_cpu
// Chay:  ./bw_cpu            (mac dinh 256 MiB, 10 lan lap)
//        ./bw_cpu 512 20     (512 MiB, 20 lan lap)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

static double now(void) { return omp_get_wtime(); }   // dong ho tuong (giay)

int main(int argc, char **argv) {
    size_t mib  = (argc > 1) ? (size_t)atol(argv[1]) : 256;
    int    reps = (argc > 2) ? atoi(argv[2]) : 10;
    size_t n = mib * 1024 * 1024;                 // so byte moi mang

    char *src = malloc(n), *dst = malloc(n);
    if (!src || !dst) { printf("Khong du RAM cho %zu MiB\n", mib); return 1; }
    memset(src, 1, n);                            // "cham" trang de OS cap RAM that
    memset(dst, 0, n);

    // ---- 1) memcpy 1 luong ----
    memcpy(dst, src, n);                          // lan khoi dong, khong tinh
    double best1 = 1e30;
    for (int r = 0; r < reps; r++) {
        double t0 = now();
        memcpy(dst, src, n);
        double t = now() - t0;
        if (t < best1) best1 = t;
    }

    // ---- 2) memcpy song song: chia mang thanh T khuc, moi luong chep 1 khuc ----
    int T = omp_get_max_threads();
    double bestT = 1e30;
    for (int r = 0; r <= reps; r++) {             // r = 0 la lan khoi dong
        double t0 = now();
        #pragma omp parallel
        {
            int id = omp_get_thread_num(), nt = omp_get_num_threads();
            size_t chunk = (n + nt - 1) / nt;
            size_t beg = (size_t)id * chunk;
            size_t len = (beg >= n) ? 0 : ((beg + chunk > n) ? n - beg : chunk);
            if (len) memcpy(dst + beg, src + beg, len);
        }
        double t = now() - t0;
        if (r > 0 && t < bestT) bestT = t;
    }

    if (memcmp(dst, src, n) != 0) { printf("LOI: ban sao khong khop!\n"); return 1; }

    // Chep n byte = doc n + ghi n => luu luong bo nho ~ 2n
    printf("Kich thuoc: %zu MiB, lap %d lan, lay lan nhanh nhat\n", mib, reps);
    printf("memcpy 1 luong   : %8.3f ms | %6.2f GB/s (n/t) | %6.2f GB/s (2n/t)\n",
           best1 * 1e3, n / best1 / 1e9, 2.0 * n / best1 / 1e9);
    printf("memcpy %2d luong  : %8.3f ms | %6.2f GB/s (n/t) | %6.2f GB/s (2n/t)\n",
           T, bestT * 1e3, n / bestT / 1e9, 2.0 * n / bestT / 1e9);
    free(src); free(dst);
    return 0;
}
```

Biên dịch và chạy. Thử thêm số luồng khác bằng biến môi trường `OMP_NUM_THREADS` (Windows cmd: `set OMP_NUM_THREADS=6`):

```bash
gcc -O2 -fopenmp bw_cpu.c -o bw_cpu
./bw_cpu
OMP_NUM_THREADS=6  ./bw_cpu
OMP_NUM_THREADS=12 ./bw_cpu
```

Kết quả thật khi soạn bài, chạy trên **máy sandbox** (Intel Xeon ảo 2 nhân @ 2,10 GHz, 7 GB RAM, gcc 13.3). Đây không phải máy Ryzen của bạn, chỉ để bạn biết định dạng đầu ra:

```text
Kich thuoc: 256 MiB, lap 10 lan, lay lan nhanh nhat
memcpy 1 luong   :   28.788 ms |   9.32 GB/s (n/t) |  18.65 GB/s (2n/t)
memcpy  2 luong  :   21.542 ms |  12.46 GB/s (n/t) |  24.92 GB/s (2n/t)
```

Nhận xét trên sandbox: thêm luồng thứ hai chỉ tăng khoảng 34%, không gấp đôi. Chép bộ nhớ bị giới hạn bởi RAM, không phải bởi số nhân. Trên 4600G bạn sẽ thấy điều tương tự: sau khoảng 2–4 luồng, thêm luồng gần như không nhanh hơn.

### Bước 3 — Đo PCIe: H2D, D2H, pageable so với pinned

Bộ nhớ host có hai loại. **Pageable** là bộ nhớ `malloc` thường: hệ điều hành được phép chuyển trang của nó ra ổ đĩa. GPU không chép thẳng từ vùng như vậy được, nên driver phải chép trước sang một vùng đệm cố định rồi mới đẩy qua PCIe, tức chép hai lần. **Pinned** (page-locked) là bộ nhớ `cudaMallocHost`: trang bị khoá cố định trong RAM, GPU đọc thẳng bằng DMA, chỉ chép một lần.

Một file `bw_gpu.cu` đo cả Bước 3 và Bước 4. Phần 1b đo PCIe, phần 1c đo VRAM. Với PCIe, băng thông tính bằng `bytes / t` (mỗi byte qua cầu một lần). Dữ liệu được tô mẫu `i * 7 + 3` để cuối chương trình kiểm được kernel copy chép đúng.

Tạo file `bw_gpu.cu`:

```cpp
// bw_gpu.cu - Lab 1b + 1c: do bang thong PCIe (H2D, D2H) va VRAM (D2D, kernel copy)
// Bien dich: nvcc -O2 -arch=sm_120 bw_gpu.cu -o bw_gpu
// Chay:      ./bw_gpu          (mac dinh 256 MiB, 20 lan lap)
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cuda_runtime.h>

// CUDA_CHECK: kiem tra loi sau moi lenh CUDA, in file, dong, thong bao roi thoat
// (cung ten macro voi cuda_check.h o Bai giang 2; viet lai o day de file tu bien dich duoc)
#define CUDA_CHECK(call)                                                   \
    do {                                                                   \
        cudaError_t e_ = (call);                                           \
        if (e_ != cudaSuccess) {                                           \
            fprintf(stderr, "Loi CUDA %s:%d: %s\n", __FILE__, __LINE__,    \
                    cudaGetErrorString(e_));                               \
            exit(1);                                                       \
        }                                                                  \
    } while (0)

// Kernel copy: moi luong chep mot so float4 (16 byte), vong lap grid-stride
__global__ void copy_kernel(const float4* __restrict__ in,
                            float4* __restrict__ out, size_t n4) {
    size_t i      = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    size_t stride = (size_t)gridDim.x * blockDim.x;
    for (; i < n4; i += stride) out[i] = in[i];
}

// Do thoi gian trung binh cua 'reps' lan cudaMemcpy bang cudaEvent (ms)
static float time_memcpy(void* dst, const void* src, size_t bytes,
                         cudaMemcpyKind kind, int reps) {
    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    CUDA_CHECK(cudaMemcpy(dst, src, bytes, kind));            // khoi dong
    CUDA_CHECK(cudaEventRecord(a));
    for (int r = 0; r < reps; r++) CUDA_CHECK(cudaMemcpy(dst, src, bytes, kind));
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaEventSynchronize(b));
    float ms; CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    return ms / reps;
}

static void report(const char* name, size_t bytes, float ms, double factor) {
    // factor = 1: dem byte mot lan (PCIe); factor = 2: doc + ghi (VRAM)
    printf("%-26s %8.3f ms  %8.2f GB/s\n", name, ms,
           factor * bytes / (ms * 1e-3) / 1e9);
}

int main(int argc, char** argv) {
    size_t mib  = (argc > 1) ? (size_t)atol(argv[1]) : 256;
    int    reps = (argc > 2) ? atoi(argv[2]) : 20;
    size_t bytes = mib * 1024 * 1024;

    cudaDeviceProp p; CUDA_CHECK(cudaGetDeviceProperties(&p, 0));
    printf("GPU: %s, compute capability %d.%d, %d SM\n",
           p.name, p.major, p.minor, p.multiProcessorCount);
    printf("Kich thuoc: %zu MiB, lap %d lan\n\n", mib, reps);

    // Bo nho host "pageable" (malloc thuong) va "pinned" (cudaMallocHost)
    char* h_page = (char*)malloc(bytes);
    char* h_pin;  CUDA_CHECK(cudaMallocHost(&h_pin, bytes));
    char *d_a, *d_b;
    CUDA_CHECK(cudaMalloc(&d_a, bytes));
    CUDA_CHECK(cudaMalloc(&d_b, bytes));
    if (!h_page) { printf("Khong du RAM\n"); return 1; }
    for (size_t i = 0; i < bytes; i++)          // mau du lieu de kiem tra sau nay
        h_page[i] = h_pin[i] = (char)(i * 7 + 3);

    // ---- 1b) PCIe: H2D va D2H, pageable so voi pinned ----
    printf("--- PCIe (so voi ly thuyet 7,88 GB/s) ---\n");
    report("H2D pageable", bytes, time_memcpy(d_a, h_page, bytes, cudaMemcpyHostToDevice, reps), 1);
    report("H2D pinned",   bytes, time_memcpy(d_a, h_pin,  bytes, cudaMemcpyHostToDevice, reps), 1);
    report("D2H pageable", bytes, time_memcpy(h_page, d_a, bytes, cudaMemcpyDeviceToHost, reps), 1);
    report("D2H pinned",   bytes, time_memcpy(h_pin,  d_a, bytes, cudaMemcpyDeviceToHost, reps), 1);

    // ---- 1c) VRAM: D2D va kernel copy (tinh 2 x bytes vi doc + ghi) ----
    printf("\n--- VRAM (so voi ly thuyet 448 GB/s, tinh 2 x bytes) ---\n");
    report("D2D cudaMemcpy", bytes, time_memcpy(d_b, d_a, bytes, cudaMemcpyDeviceToDevice, reps), 2);

    size_t n4 = bytes / sizeof(float4);
    int threads = 256;
    int blocks  = p.multiProcessorCount * 8;   // du nhieu block de lap day moi SM
    CUDA_CHECK(cudaMemset(d_b, 0, bytes));          // xoa d_b de kiem tra kernel that su chep
    copy_kernel<<<blocks, threads>>>((const float4*)d_a, (float4*)d_b, n4);  // khoi dong
    CUDA_CHECK(cudaGetLastError());
    CUDA_CHECK(cudaDeviceSynchronize());

    cudaEvent_t a, b;
    CUDA_CHECK(cudaEventCreate(&a)); CUDA_CHECK(cudaEventCreate(&b));
    CUDA_CHECK(cudaEventRecord(a));
    for (int r = 0; r < reps; r++)
        copy_kernel<<<blocks, threads>>>((const float4*)d_a, (float4*)d_b, n4);
    CUDA_CHECK(cudaEventRecord(b));
    CUDA_CHECK(cudaGetLastError());
    CUDA_CHECK(cudaEventSynchronize(b));
    float ms; CUDA_CHECK(cudaEventElapsedTime(&ms, a, b));
    report("Kernel copy (float4)", bytes, ms / reps, 2);

    // Kiem tra kernel chep dung: so sanh d_b voi du lieu goc tren host
    CUDA_CHECK(cudaMemcpy(h_page, d_b, bytes, cudaMemcpyDeviceToHost));
    printf("\nKiem tra kernel copy: %s\n",
           memcmp(h_page, h_pin, bytes) == 0 ? "DUNG" : "SAI");

    CUDA_CHECK(cudaEventDestroy(a)); CUDA_CHECK(cudaEventDestroy(b));
    CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b));
    CUDA_CHECK(cudaFreeHost(h_pin)); free(h_page);
    return 0;
}
```

Biên dịch và chạy:

```bash
nvcc -O2 -arch=sm_120 bw_gpu.cu -o bw_gpu
./bw_gpu            # Windows: bw_gpu.exe
./bw_gpu 64 50      # thử mảng nhỏ hơn: 64 MiB, 50 lần lặp
```

Trạng thái kiểm code: **chưa biên dịch bằng nvcc**. Sandbox soạn bài không có GPU, và máy chủ gói Python bị chặn nên không cài được `nvidia-cuda-nvcc-cu12`. Phần chạy trên host đã qua kiểm cú pháp bằng `clang++ -x cuda --cuda-host-only -fsyntax-only` (clang 18) với một header giả khai báo các hàm CUDA Runtime. Kiểm tra này không thay được nvcc thật; nếu nvcc báo lỗi, xem bảng "Nếu bị kẹt".

Dòng cần đọc: `H2D pinned` và `D2H pinned` là số so với 7,88 GB/s. Hai dòng pageable thường thấp hơn, vì phải chép thêm một lần trong RAM CPU.

### Bước 4 — Đo VRAM: D2D và kernel copy

Phần 1c của `bw_gpu.cu` (đã có trong file ở Bước 3) đo hai cách chép trong VRAM:

- `cudaMemcpy(..., cudaMemcpyDeviceToDevice)`: driver tự chép, dữ liệu không đi qua PCIe.
- `copy_kernel`: kernel của bạn, mỗi luồng chép các phần tử `float4` (16 byte mỗi lần). Vòng lặp grid-stride (`i += stride`) cho phép dùng số block cố định (số SM × 8) cho mọi kích thước mảng.

Cả hai đều tính `2 × bytes / t`, vì chép trong VRAM phải đọc và ghi cùng một bộ nhớ. Đây cũng là cách công cụ `bandwidthTest` của NVIDIA tính D2D. Dòng cuối `Kiem tra kernel copy: DUNG` xác nhận kernel chép đúng từng byte (mảng đích đã được xoá về 0 bằng `cudaMemset` trước khi chạy kernel).

Thử thêm: đổi `p.multiProcessorCount * 8` thành `1`, biên dịch lại và chạy. Với 1 block, chỉ một SM làm việc và không đủ yêu cầu đọc đang chờ để che độ trễ (định luật Little, Bài giảng 1). Ghi số đo vào bảng.

### Bước 5 — Điền bảng kết quả

Cột "% lý thuyết" = đo / lý thuyết × 100. Với CPU, dùng số `2n/t` và lý thuyết DDR4 bạn tính ở Bước 1.

| Phép đo | Đo được (GB/s) | Lý thuyết (GB/s) | % lý thuyết |
| --- | --- | --- | --- |
| CPU memcpy 1 luồng (2n/t) | \_\_\_ | \_\_\_ (DDR4) | \_\_\_ |
| CPU memcpy 6 luồng (2n/t) | \_\_\_ | \_\_\_ (DDR4) | \_\_\_ |
| CPU memcpy 12 luồng (2n/t) | \_\_\_ | \_\_\_ (DDR4) | \_\_\_ |
| H2D pageable | \_\_\_ | 7,88 | \_\_\_ |
| H2D pinned | \_\_\_ | 7,88 | \_\_\_ |
| D2H pageable | \_\_\_ | 7,88 | \_\_\_ |
| D2H pinned | \_\_\_ | 7,88 | \_\_\_ |
| D2D cudaMemcpy | \_\_\_ | 448 | \_\_\_ |
| Kernel copy, Số SM × 8 block | \_\_\_ | 448 | \_\_\_ |
| Kernel copy, 1 block | \_\_\_ | 448 | \_\_\_ |

Trả lời ba câu, mỗi câu 1–2 dòng:

1. VRAM nhanh hơn PCIe pinned bao nhiêu lần trên máy bạn? (kỳ vọng cỡ 50 lần)
2. Pinned nhanh hơn pageable bao nhiêu phần trăm? Vì sao?
3. Tăng từ 6 lên 12 luồng CPU có làm memcpy nhanh hơn không? Vì sao?

### Kết quả kỳ vọng (ước lượng, không phải số đo)

Các khoảng dưới đây là ước lượng từ tỉ lệ thường gặp giữa số đo và lý thuyết, chưa đo trên máy Ryzen 5 4600G + RTX 5060. Số của bạn nằm ngoài khoảng không có nghĩa là sai; hãy xem bảng "Nếu bị kẹt".

| Phép đo | Ước lượng | Lý do |
| --- | --- | --- |
| CPU memcpy, nhiều luồng (2n/t) | 50–80% DDR4 (với DDR4-3200 hai kênh: khoảng 25–40 GB/s) | memcpy còn tốn thêm lượt đọc đích (write-allocate) |
| H2D / D2H pinned | 75–85% của 7,88, tức khoảng 6–6,5 GB/s | PCIe còn tốn phần đầu gói tin |
| H2D / D2H pageable | thấp hơn pinned, có thể chỉ bằng một nửa | thêm một lần chép trong RAM CPU |
| D2D và kernel copy | 75–90% của 448, tức khoảng 340–400 GB/s | VRAM GDDR7 chạy gần trần khi đủ luồng |
| Kernel copy 1 block | chỉ vài phần trăm của 448 | một SM không che được độ trễ bộ nhớ |

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| `nvcc fatal: Unsupported gpu architecture 'compute_120'` | CUDA Toolkit cũ hơn 12.8 | Cài CUDA 12.8+ hoặc 13.x; kiểm `nvcc --version` |
| `Loi CUDA ...: no kernel image is available for execution on the device` | Biên dịch thiếu `-arch=sm_120` | Biên dịch lại với `-arch=sm_120` |
| `CUDA driver version is insufficient for CUDA runtime version` | Driver cũ hơn toolkit | Cập nhật driver: ≥ 570 cho 12.8, ≥ 580 cho 13.x |
| Windows: `nvcc fatal: Cannot find compiler 'cl.exe' in PATH` | Chưa cài hoặc chưa mở môi trường MSVC | Cài Visual Studio Build Tools, dùng x64 Native Tools Command Prompt |
| Mac: `fatal error: 'omp.h' file not found` | Chưa cài libomp hoặc thiếu `-I` | `brew install libomp`, dùng đúng lệnh clang ở Bước 0 |
| Mac: `ld: library not found for -lomp` | Thiếu `-L` tới thư viện libomp | Thêm `-L"$(brew --prefix libomp)/lib"` |
| PCIe chỉ được \~1–3 GB/s kể cả pinned | Card cắm khe x4, hoặc chạy Gen1 | Kiểm link bằng `nvidia-smi -q` / GPU-Z khi đang chạy tải; cắm khe x16 trên cùng |
| `cudaMallocHost` báo `out of memory` | Thiếu RAM để khoá trang | Chạy `./bw_gpu 64` |
| Số CPU lớn bất thường (> lý thuyết) | Mảng quá nhỏ, nằm gọn trong cache | Dùng ≥ 256 MiB |
| Số đo dao động mạnh giữa các lần | Máy đang chạy việc khác, CPU chưa tăng xung | Đóng trình duyệt, cắm sạc, chạy 3 lần lấy số tốt nhất |

### Tiêu chí đạt

| Tiêu chí | Đạt khi |
| --- | --- |
| Tính lý thuyết | Điền đủ bảng Bước 1, có công thức DDR4 với số của máy mình |
| Chạy được code | `bw_cpu` chạy không báo `LOI`; `bw_gpu` in `Kiem tra kernel copy: DUNG` (Mac: chỉ `bw_cpu`) |
| Bảng kết quả | Điền đủ các ô `___` của Bước 5 bằng số tự đo |
| Đọc số đúng cách | Phân biệt được `n/t` và `2n/t`, biết vì sao D2D tính 2 × bytes còn PCIe tính 1 × |
| Giải thích | Trả lời được ba câu hỏi ở Bước 5 bằng số của mình |

## Lab 2 — Cộng vector: CPU, OpenMP, GPU

Lab này cài đặt `c = a + b` theo ba cách, kiểm kết quả đúng, rồi đo thời gian. Kết luận cần tự thấy bằng số của mình: nếu chỉ tính kernel, GPU nhanh hơn CPU nhiều lần; nếu tính cả thời gian chép qua PCIe, GPU **thua** OpenMP ở mọi kích thước. Phép cộng vector quá ít tính toán trên mỗi byte nên không bù được chi phí chở dữ liệu. Đây là khác biệt căn bản giữa GPU rời và CPU: CPU đọc thẳng RAM của nó, còn GPU phải chờ dữ liệu qua cầu.

Thời lượng: khoảng 90 phút. Cần làm xong Lab 1 trước, vì Lab 2 dùng lại số băng thông đã đo.

### Bước 0 — Môi trường

Giống hệt Bước 0 của Lab 1: CUDA Toolkit 12.8+ hoặc 13.x, driver ≥ 570 (12.8) hoặc ≥ 580 (13.x), biên dịch với `-arch=sm_120`. Lab 2 có file `.cu` dùng cả OpenMP, nên lệnh nvcc cần thêm cờ cho trình biên dịch host:

```bash
# Linux (host compiler là gcc)
nvcc -O2 -arch=sm_120 -Xcompiler -fopenmp vadd_gpu.cu -o vadd_gpu
# Windows (host compiler là cl của MSVC), trong x64 Native Tools Command Prompt
nvcc -O2 -arch=sm_120 -Xcompiler /openmp vadd_gpu.cu -o vadd_gpu
```

Mac M3: chỉ làm Bước 1, Bước 2 với file `vadd_cpu.c`, biên dịch bằng lệnh clang + libomp ở Bước 0 của Lab 1 (thêm `-lm` cuối lệnh nếu báo thiếu `fabsf`).

### Bước 1 — Tính tay arithmetic intensity

**Arithmetic intensity** (cường độ tính toán) I là số phép tính trên mỗi byte dữ liệu phải đọc hoặc ghi. I nhỏ thì chương trình bị giới hạn bởi bộ nhớ; I lớn thì bị giới hạn bởi sức tính.

Với mỗi phần tử `c[i] = a[i] + b[i]` (float32, 4 byte):

1. Phép tính: 1 phép cộng = 1 FLOP.
2. Dữ liệu: đọc `a[i]` 4 byte, đọc `b[i]` 4 byte, ghi `c[i]` 4 byte = 12 byte.
3. I = 1 / 12 ≈ **0,083 FLOP/byte**.

```latex
I = \frac{\text{số FLOP}}{\text{số byte}} = \frac{1}{4 + 4 + 4} \approx 0{,}083\ \text{FLOP/byte}
```

So với điểm gãy của RTX 5060 là 43 FLOP/byte (Bài giảng 1, mục 3): I nhỏ hơn khoảng 500 lần. GPU chỉ dùng được cỡ 0,2% sức tính, phần còn lại ngồi chờ VRAM.

Từ I suy ra tốc độ tối đa theo từng "ống" dữ liệu: hiệu năng tối đa = I × băng thông.

| Dữ liệu đi qua | Băng thông (GB/s) | Trần hiệu năng = I × BW (GFLOP/s) | Thời gian tối thiểu, n = 2²⁶ (805 MB) |
| --- | --- | --- | --- |
| VRAM (chỉ kernel) | 448 | 37 | 1,8 ms |
| RAM CPU, DDR4-3200 hai kênh | 51,2 | 4,3 | 15,7 ms |
| PCIe 3.0 x8 (chép a, b lên và c về) | 7,88 | 0,66 | 102 ms |

Cách tính dòng cuối: n = 2²⁶ = 67.108.864 phần tử, 12 byte mỗi phần tử = 805.306.368 byte; chia 7,88 × 10⁹ ≈ 0,102 s. Đây là trần lý thuyết; thực tế chậm hơn. Dù GPU tính nhanh vô hạn, riêng việc chở dữ liệu đã lâu gấp khoảng 6,5 lần CPU đọc thẳng từ RAM của nó. Nếu RAM của bạn không phải DDR4-3200 hai kênh, tính lại dòng giữa bằng số ở Bước 1 của Lab 1: \_\_\_ GB/s → \_\_\_ ms.

### Bước 2 — Bản CPU tuần tự và OpenMP

File `vadd_cpu.c` chạy được trên mọi máy, kể cả Mac. Nó quét n từ 2¹⁰ (1.024) đến 2²⁶ (67 triệu), nhân 4 mỗi bước. Với mỗi n, chương trình xoá `c` về -1, chạy mỗi bản nhiều lần lấy lần nhanh nhất, rồi so từng phần tử với `a[i] + b[i]`. Cột `sai` phải bằng 0.

Bản OpenMP chỉ khác bản tuần tự đúng một dòng `#pragma omp parallel for`. `schedule(static)` chia vòng lặp thành T khúc liền nhau, mỗi luồng một khúc.

```c
// vadd_cpu.c - Lab 2 (phan CPU): cong vector c = a + b, tuan tu va OpenMP
// Linux/Windows MinGW: gcc -O2 -fopenmp vadd_cpu.c -o vadd_cpu
// Chay: ./vadd_cpu            (quet n tu 2^10 den 2^26)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <omp.h>

// Ban 1: tuan tu, 1 luong
static void vadd_seq(const float *a, const float *b, float *c, long n) {
    for (long i = 0; i < n; i++) c[i] = a[i] + b[i];
}

// Ban 2: OpenMP, chia vong lap cho cac luong
static void vadd_omp(const float *a, const float *b, float *c, long n) {
    #pragma omp parallel for schedule(static)
    for (long i = 0; i < n; i++) c[i] = a[i] + b[i];
}

// Chay f nhieu lan, tra ve thoi gian nhanh nhat (ms)
static double best_ms(void (*f)(const float*, const float*, float*, long),
                      const float *a, const float *b, float *c, long n, int reps) {
    f(a, b, c, n);                                  // khoi dong
    double best = 1e30;
    for (int r = 0; r < reps; r++) {
        double t0 = omp_get_wtime();
        f(a, b, c, n);
        double t = (omp_get_wtime() - t0) * 1e3;
        if (t < best) best = t;
    }
    return best;
}

// So sanh c voi ket qua dung a[i] + b[i]; tra ve so phan tu sai
static long check(const float *a, const float *b, const float *c, long n) {
    long bad = 0;
    for (long i = 0; i < n; i++)
        if (fabsf(c[i] - (a[i] + b[i])) > 1e-6f) bad++;
    return bad;
}

int main(void) {
    const long NMAX = 1L << 26;                     // 67 trieu phan tu = 256 MiB moi mang
    float *a = malloc(NMAX * sizeof(float));
    float *b = malloc(NMAX * sizeof(float));
    float *c = malloc(NMAX * sizeof(float));
    if (!a || !b || !c) { printf("Khong du RAM\n"); return 1; }
    for (long i = 0; i < NMAX; i++) { a[i] = (float)(i % 1000) * 0.5f; b[i] = 1.0f + (float)(i % 7); }

    printf("So luong OpenMP: %d\n", omp_get_max_threads());
    printf("%10s %12s %12s %10s %12s %6s\n", "n", "seq (ms)", "omp (ms)", "tang toc", "omp GB/s", "sai");
    for (long n = 1L << 10; n <= NMAX; n <<= 2) {
        int reps = (n < (1L << 20)) ? 200 : 10;
        for (long i = 0; i < n; i++) c[i] = -1.0f;  // xoa c de kiem that
        double ts = best_ms(vadd_seq, a, b, c, n, reps);
        long bad = check(a, b, c, n);
        for (long i = 0; i < n; i++) c[i] = -1.0f;
        double to = best_ms(vadd_omp, a, b, c, n, reps);
        bad += check(a, b, c, n);
        // moi phan tu: doc a, doc b, ghi c = 12 byte
        printf("%10ld %12.4f %12.4f %10.2f %12.2f %6ld\n",
               n, ts, to, ts / to, 12.0 * n / (to * 1e-3) / 1e9, bad);
    }
    free(a); free(b); free(c);
    return 0;
}
```

Biên dịch và chạy (Linux; trên Mac dùng lệnh clang ở Lab 1 Bước 0, đổi tên file):

```bash
gcc -O2 -fopenmp vadd_cpu.c -o vadd_cpu -lm
./vadd_cpu
```

Kết quả thật khi soạn bài, chạy trên **máy sandbox** (Intel Xeon ảo 2 nhân @ 2,10 GHz, gcc 13.3, 2 luồng OpenMP). Không phải máy Ryzen; chỉ để bạn thấy hình dạng số liệu:

```text
So luong OpenMP: 2
         n     seq (ms)     omp (ms)   tang toc     omp GB/s    sai
      1024       0.0001       0.0012       0.11        10.57      0
      4096       0.0004       0.0018       0.23        28.04      0
     16384       0.0021       0.0041       0.50        47.42      0
     65536       0.0083       0.0151       0.55        51.95      0
    262144       0.0953       0.0566       1.69        55.59      0
   1048576       0.4452       0.3018       1.47        41.69      0
   4194304       1.8579       1.1758       1.58        42.81      0
  16777216      14.5770       9.0222       1.62        22.31      0
  67108864      62.9687      38.8141       1.62        20.75      0
```

Ba điều đọc được từ bảng sandbox:

1. n ≤ 65.536: OpenMP **chậm hơn** tuần tự (tăng tốc < 1). Chi phí đánh thức và đồng bộ luồng (cỡ 1 micro giây) lớn hơn cả thời gian cộng.
2. n từ 262.144 đến 4 triệu: GB/s cao vì ba mảng còn nằm trong cache (sandbox báo L3 260 MiB, dùng chung với máy ảo khác), chưa phải băng thông RAM thật. Trên 4600G (L3 8 MB), mốc này sẽ sớm hơn: ba mảng vượt 8 MB từ n ≈ 700.000.
3. n ≥ 16 triệu (192 MB cho ba mảng): tốc độ giảm còn khoảng 21 GB/s, gần với băng thông chép RAM đo ở Lab 1 trên cùng máy (25 GB/s), và 2 luồng chỉ nhanh hơn 1 luồng 1,6 lần. Cộng vector bị giới hạn bởi bộ nhớ, đúng như I = 0,083 dự đoán.

### Bước 3 — Bản CUDA, tách thời gian kernel và thời gian copy

File `vadd_gpu.cu` chứa cả ba bản, nên mọi số đo cùng điều kiện. Phần GPU đặt **bốn event** để cắt thời gian thành ba đoạn:

- `e0 → e1`: chép `a`, `b` lên GPU (H2D).
- `e1 → e2`: chạy kernel.
- `e2 → e3`: chép `c` về CPU (D2H).

"GPU tổng" = tổng ba đoạn, là thời gian thật nếu dữ liệu xuất phát từ RAM CPU và kết quả cần dùng trên CPU. Host dùng pinned memory (`cudaMallocHost`), tức đã cho GPU điều kiện chép nhanh nhất từ Lab 1. Mỗi lần lặp xoá `h_c` về -1 trước khi chép về, nên bước kiểm sau đó kiểm đúng kết quả của GPU.

```cpp
// vadd_gpu.cu - Lab 2: cong vector c = a + b bang 3 cach: CPU tuan tu, OpenMP, CUDA
// Linux:   nvcc -O2 -arch=sm_120 -Xcompiler -fopenmp vadd_gpu.cu -o vadd_gpu
// Windows: nvcc -O2 -arch=sm_120 -Xcompiler /openmp  vadd_gpu.cu -o vadd_gpu
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <omp.h>
#include <cuda_runtime.h>

// CUDA_CHECK: giong bw_gpu.cu (cung ten macro voi cuda_check.h o Bai giang 2)
#define CUDA_CHECK(call)                                                   \
    do {                                                                   \
        cudaError_t e_ = (call);                                           \
        if (e_ != cudaSuccess) {                                           \
            fprintf(stderr, "Loi CUDA %s:%d: %s\n", __FILE__, __LINE__,    \
                    cudaGetErrorString(e_));                               \
            exit(1);                                                       \
        }                                                                  \
    } while (0)

// ---- Ban 1: CPU tuan tu ----
static void vadd_seq(const float* a, const float* b, float* c, long n) {
    for (long i = 0; i < n; i++) c[i] = a[i] + b[i];
}

// ---- Ban 2: CPU OpenMP ----
static void vadd_omp(const float* a, const float* b, float* c, long n) {
    #pragma omp parallel for schedule(static)
    for (long i = 0; i < n; i++) c[i] = a[i] + b[i];
}

// ---- Ban 3: CUDA kernel, moi luong tinh 1 phan tu ----
__global__ void vadd_kernel(const float* a, const float* b, float* c, long n) {
    long i = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (i < n) c[i] = a[i] + b[i];
}

static double cpu_best_ms(void (*f)(const float*, const float*, float*, long),
                          const float* a, const float* b, float* c, long n, int reps) {
    f(a, b, c, n);                                   // khoi dong
    double best = 1e30;
    for (int r = 0; r < reps; r++) {
        double t0 = omp_get_wtime();
        f(a, b, c, n);
        double t = (omp_get_wtime() - t0) * 1e3;
        if (t < best) best = t;
    }
    return best;
}

static long check(const float* a, const float* b, const float* c, long n) {
    long bad = 0;
    for (long i = 0; i < n; i++)
        if (fabsf(c[i] - (a[i] + b[i])) > 1e-6f) bad++;
    return bad;
}

static void clear(float* c, long n) { for (long i = 0; i < n; i++) c[i] = -1.0f; }

int main() {
    const long NMAX = 1L << 26;                      // 256 MiB moi mang
    const size_t BMAX = NMAX * sizeof(float);

    // Dung pinned memory cho host de copy PCIe nhanh nhat co the (Lab 1)
    float *h_a, *h_b, *h_c;
    CUDA_CHECK(cudaMallocHost(&h_a, BMAX));
    CUDA_CHECK(cudaMallocHost(&h_b, BMAX));
    CUDA_CHECK(cudaMallocHost(&h_c, BMAX));
    for (long i = 0; i < NMAX; i++) { h_a[i] = (float)(i % 1000) * 0.5f; h_b[i] = 1.0f + (float)(i % 7); }

    float *d_a, *d_b, *d_c;
    CUDA_CHECK(cudaMalloc(&d_a, BMAX));
    CUDA_CHECK(cudaMalloc(&d_b, BMAX));
    CUDA_CHECK(cudaMalloc(&d_c, BMAX));

    cudaEvent_t e0, e1, e2, e3;
    CUDA_CHECK(cudaEventCreate(&e0)); CUDA_CHECK(cudaEventCreate(&e1));
    CUDA_CHECK(cudaEventCreate(&e2)); CUDA_CHECK(cudaEventCreate(&e3));

    // Khoi dong GPU (lan goi CUDA dau tien ton them thoi gian khoi tao context)
    vadd_kernel<<<1, 32>>>(d_a, d_b, d_c, 32);
    CUDA_CHECK(cudaDeviceSynchronize());

    printf("OpenMP: %d luong\n", omp_get_max_threads());
    printf("%10s %10s %10s %10s %10s %10s %10s %5s\n", "n", "seq ms", "omp ms",
           "H2D ms", "kernel ms", "D2H ms", "GPU tong", "sai");

    for (long n = 1L << 10; n <= NMAX; n <<= 2) {
        size_t bytes = n * sizeof(float);
        int reps = (n < (1L << 20)) ? 200 : 10;

        clear(h_c, n);
        double ts = cpu_best_ms(vadd_seq, h_a, h_b, h_c, n, reps);
        long bad = check(h_a, h_b, h_c, n);
        clear(h_c, n);
        double to = cpu_best_ms(vadd_omp, h_a, h_b, h_c, n, reps);
        bad += check(h_a, h_b, h_c, n);

        // GPU: do rieng H2D, kernel, D2H bang 4 event; lay lan nhanh nhat theo tong
        int threads = 256;
        int blocks  = (int)((n + threads - 1) / threads);
        float best_h2d = 0, best_k = 0, best_d2h = 0, best_tot = 1e30f;
        for (int r = 0; r <= reps; r++) {            // r = 0 la lan khoi dong
            clear(h_c, n);
            CUDA_CHECK(cudaEventRecord(e0));
            CUDA_CHECK(cudaMemcpy(d_a, h_a, bytes, cudaMemcpyHostToDevice));
            CUDA_CHECK(cudaMemcpy(d_b, h_b, bytes, cudaMemcpyHostToDevice));
            CUDA_CHECK(cudaEventRecord(e1));
            vadd_kernel<<<blocks, threads>>>(d_a, d_b, d_c, n);
            CUDA_CHECK(cudaGetLastError());
            CUDA_CHECK(cudaEventRecord(e2));
            CUDA_CHECK(cudaMemcpy(h_c, d_c, bytes, cudaMemcpyDeviceToHost));
            CUDA_CHECK(cudaEventRecord(e3));
            CUDA_CHECK(cudaEventSynchronize(e3));
            float h2d, k, d2h;
            CUDA_CHECK(cudaEventElapsedTime(&h2d, e0, e1));
            CUDA_CHECK(cudaEventElapsedTime(&k,   e1, e2));
            CUDA_CHECK(cudaEventElapsedTime(&d2h, e2, e3));
            float tot = h2d + k + d2h;
            if (r > 0 && tot < best_tot) { best_tot = tot; best_h2d = h2d; best_k = k; best_d2h = d2h; }
        }
        bad += check(h_a, h_b, h_c, n);              // kiem ket qua GPU lan cuoi

        printf("%10ld %10.4f %10.4f %10.4f %10.4f %10.4f %10.4f %5ld\n",
               n, ts, to, best_h2d, best_k, best_d2h, best_tot, bad);
    }

    CUDA_CHECK(cudaEventDestroy(e0)); CUDA_CHECK(cudaEventDestroy(e1));
    CUDA_CHECK(cudaEventDestroy(e2)); CUDA_CHECK(cudaEventDestroy(e3));
    CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b)); CUDA_CHECK(cudaFree(d_c));
    CUDA_CHECK(cudaFreeHost(h_a)); CUDA_CHECK(cudaFreeHost(h_b)); CUDA_CHECK(cudaFreeHost(h_c));
    return 0;
}
```

Biên dịch bằng lệnh ở Bước 0 của Lab 2, rồi chạy `./vadd_gpu` (Windows: `vadd_gpu.exe`). Chương trình cần khoảng 768 MiB pinned RAM và 768 MiB VRAM.

Trạng thái kiểm code: **chưa biên dịch bằng nvcc** (cùng lý do với Lab 1). Phần host đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only` với header giả. Hai hàm CPU trong file giống hệt `vadd_cpu.c`, file đã biên dịch và chạy thật ở Bước 2.

Vì sao không đo kernel bằng `omp_get_wtime()`: lời gọi `vadd_kernel<<<...>>>` trả về ngay, trước khi kernel chạy xong. Đồng hồ CPU đặt quanh nó chỉ đo thời gian gửi lệnh. Event được GPU ghi dấu khi nó thực sự đi tới điểm đó trong hàng lệnh, nên đo đúng (Bài giảng 2).

### Bước 4 — Điền bảng và so sánh

Chép số từ đầu ra của `vadd_gpu` vào bảng. "Kernel / OMP" = omp ms ÷ kernel ms (GPU nhanh hơn bao nhiêu lần nếu bỏ qua copy). "Tổng / OMP" = GPU tổng ÷ omp ms (lớn hơn 1 nghĩa là GPU thua).

| n | seq (ms) | OMP 12 luồng (ms) | H2D (ms) | kernel (ms) | D2H (ms) | GPU tổng (ms) | Kernel / OMP | Tổng / OMP |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.024 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 65.536 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 1.048.576 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 16.777.216 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 67.108.864 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Với dòng n = 67.108.864, tính thêm: băng thông kernel = 805.306.368 byte ÷ (kernel ms × 10⁶) = \_\_\_ GB/s (so với D2D ở Lab 1); hiệu năng kernel = n ÷ (kernel ms × 10⁶) = \_\_\_ GFLOP/s (so với trần 37 GFLOP/s ở Bước 1).

Trả lời bốn câu, mỗi câu 1–2 dòng, dùng số của mình:

1. Chiếm bao nhiêu phần trăm của "GPU tổng" là copy (H2D + D2H)?
2. Có n nào mà GPU tổng nhanh hơn OpenMP không? Nếu không, giải thích bằng bảng trần ba ống ở Bước 1.
3. Với n = 1.024, vì sao kernel không nhanh hơn CPU dù GPU có 3.840 lõi?
4. Khi nào đưa phép cộng vector lên GPU là đáng? (Gợi ý: dữ liệu đã nằm sẵn trên GPU, như activation giữa hai lớp của một mạng neural.)

### Kết quả kỳ vọng (ước lượng, không phải số đo)

Các số dưới đây tính từ kết quả kỳ vọng của Lab 1 (PCIe pinned khoảng 6,3 GB/s, VRAM khoảng 380 GB/s, RAM CPU 20–30 GB/s cho cộng vector), chưa đo trên Ryzen 5 4600G + RTX 5060. Dòng n = 67.108.864:

| Đoạn | Cách ước lượng | Kỳ vọng |
| --- | --- | --- |
| H2D (a và b, 537 MB) | 537 MB ÷ 6,3 GB/s | khoảng 85 ms |
| kernel (805 MB qua VRAM) | 805 MB ÷ 380 GB/s | khoảng 2 ms |
| D2H (c, 268 MB) | 268 MB ÷ 6,3 GB/s | khoảng 43 ms |
| GPU tổng | cộng ba dòng | khoảng 130 ms |
| OpenMP 12 luồng | 805 MB ÷ 20–30 GB/s | khoảng 27–40 ms |

Hình dạng kỳ vọng: kernel nhanh hơn OpenMP 10–20 lần, nhưng GPU tổng chậm hơn OpenMP 3–5 lần, và copy chiếm khoảng 98% GPU tổng. Với n nhỏ (1.024), mọi đoạn GPU đều chỉ là chi phí cố định cỡ vài micro giây mỗi lần gọi, trong khi CPU tuần tự cộng xong trong dưới 1 micro giây. Câu trả lời kỳ vọng cho câu 2 là "không có n nào": riêng ống PCIe đã hẹp hơn ống RAM CPU khoảng 6,5 lần.

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| `undefined reference to omp_get_wtime` | Thiếu cờ OpenMP khi biên dịch | gcc: thêm `-fopenmp`; nvcc: thêm `-Xcompiler -fopenmp` (Windows `-Xcompiler /openmp`) |
| `undefined reference to fabsf` | Thiếu thư viện toán | Thêm `-lm` cuối lệnh gcc |
| Cột `sai` khác 0 ở bản GPU | Kernel không chạy (thiếu `-arch=sm_120`) hoặc tính sai số block | Xem dòng `Loi CUDA` in ra; kiểm `blocks = (n + threads - 1) / threads` |
| `Loi CUDA ...: out of memory` | VRAM hoặc RAM không đủ cho 3 mảng 256 MiB | Đóng ứng dụng dùng GPU khác; hoặc đổi `NMAX` thành `1L << 24` |
| kernel ms bằng 0 hoặc rất nhỏ ở mọi n | Kernel lỗi nhưng chưa kiểm | Giữ `CUDA_CHECK(cudaGetLastError())` ngay sau lời gọi kernel |
| OpenMP không nhanh hơn tuần tự ở n lớn | Chỉ có 1 luồng, hoặc RAM chạy 1 kênh | Kiểm dòng `OpenMP: ... luong`; kiểm cấu hình RAM ở Lab 1 Bước 1 |
| H2D/D2H chậm hơn Lab 1 nhiều | Host không phải pinned | Giữ `cudaMallocHost`, không đổi sang `malloc` |
| Số đo dòng đầu tiên lớn bất thường | Chi phí khởi tạo CUDA | Code đã có lần khởi động; chạy chương trình 2–3 lần và lấy lần sau |

### Tiêu chí đạt

| Tiêu chí | Đạt khi |
| --- | --- |
| Ba bản đúng | Cột `sai` bằng 0 ở mọi n (Mac: với `vadd_cpu`) |
| Đo tách đoạn | Bảng Bước 4 có đủ H2D, kernel, D2H, GPU tổng từ số tự đo |
| Arithmetic intensity | Tính được I = 1/12 FLOP/byte và trần hiệu năng của ba ống, có dòng RAM theo máy mình |
| Hiểu kết luận | Giải thích được bằng số vì sao kernel thắng nhưng GPU tổng thua, và khi nào GPU đáng dùng |
| Đo đúng cách | Biết vì sao kernel đo bằng `cudaEvent` chứ không bằng đồng hồ CPU |

## Bài tập có lời giải

Mười một bài, xếp từ dễ đến khó: Bài 1–3 Dễ, Bài 4–9 Vừa, Bài 10–11 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mỗi lời giải kết thúc bằng một câu **Khác CPU ở đâu**.

Trạng thái code: mọi file C đã biên dịch bằng gcc 13.3 và chạy thật trên máy sandbox; chúng chỉ làm số học hoặc mô phỏng, nên in ra đúng các số này trên PC của bạn (trừ Bài 9, phần đo giờ). File CUDA **chưa biên dịch bằng nvcc** (sandbox không có GPU, không cài được nvcc); phần host đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only` (clang 18) với header giả, như Bài giảng 2.

Số chuẩn dùng trong mọi bài, lấy từ hai bài giảng và hai lab. RTX 5060: 30 SM × 128 = 3.840 CUDA core, tối đa 1.536 luồng (48 warp) và 65.536 thanh ghi mỗi SM, block tối đa 1.024 luồng, VRAM 448 GB/s, đỉnh float32 19,2 TFLOP/s, điểm gãy ≈ 43 FLOP/byte, compute capability 12.0 (`-arch=sm_120`, cần CUDA 12.8 trở lên). PCIe 3.0 x8: 7,88 GB/s lý thuyết, pinned khoảng 6,3 GB/s (ước lượng của Lab 1). RAM DDR4-3200 kênh đôi: 51,2 GB/s. Độ trễ DRAM 500 ns là **giả định** của Bài giảng 1, mục 5 (NVIDIA không công bố số này).

### Bài 1 (Dễ) — Tính grid cho n bất kỳ

(a) Với block = 256, tính grid, tổng số luồng, số luồng thừa và số luồng thật sự làm việc ở block cuối, cho n = 1.000; 4.096; 100.000; 1.000.000 và 1.048.577 (= 2²⁰ + 1). (b) Một bạn viết `grid = n / block`. Với mỗi n ở trên, bao nhiêu phần tử không ai tính? (c) Với n = 10⁶, làm lại cho block = 128, 1.024, 2.048 và 100. Block nào không hợp lệ, block nào hợp lệ nhưng phí?

**Gợi ý.** grid = (n + block − 1) / block là chia nguyên làm tròn lên. Block cuối bắt đầu từ i = (grid − 1) × block. Phần cứng gom luồng thành warp 32 luồng, kể cả khi block không chia hết cho 32.

**Lời giải.**

(a) n = 1.000: grid = 4, 1.024 luồng, thừa 24; block cuối bắt đầu ở i = 768 nên chỉ 232 luồng làm việc. n = 4.096: grid = 16, vừa khít. n = 100.000: grid = 391, thừa 96, block cuối 160 luồng làm. n = 10⁶: grid = 3.907, thừa 192, block cuối 64 luồng làm (khớp Bài giảng 2, mục 3). n = 2²⁰ + 1: grid = 4.097, thừa 255; block cuối chỉ có **1** luồng làm việc.

(b) Chia nguyên làm tròn xuống làm mất đúng phần lẻ: 232; 0; 160; 64; 1 phần tử. Trường hợp n = 2²⁰ + 1 nguy hiểm nhất: 99,9999% kết quả đúng, chỉ phần tử cuối là rác. n = 4.096 chạy đúng, nên lỗi lọt qua mọi bài kiểm với n là lũy thừa của 2.

(c) Block 128: grid = 7.813, thừa 64. Block 1.024: grid = 977, thừa 448. Block 2.048: không hợp lệ (> 1.024), kernel không được phóng và `cudaGetLastError` trả về `invalid configuration argument`. Block 100: hợp lệ, grid = 10.000 vừa khít không thừa luồng nào, nhưng mỗi block chiếm 4 warp = 128 làn, bỏ trống 28 làn. Cả grid bỏ trống 280.000 trên 1.280.000 làn, tức 21,9% sức tính. Vì vậy block nên là bội của 32.

```c
// b1_grid.c - tinh grid cho n bat ky, dem luong thua va so luong lam viec o block cuoi
#include <stdio.h>

static void tinh(long n, int block) {
    if (block > 1024) {                            // kernel khong duoc phong
        printf("n=%9ld block=%4d: KHONG HOP LE (> 1024 luong/block)\n", n, block);
        return;
    }
    if (block % 32 != 0) {                         // hop le nhung warp cuoi moi block thieu luong
        int warp = (block + 31) / 32;
        printf("n=%9ld block=%4d: hop le, nhung moi block chiem %d warp = %d o, bo trong %d o\n",
               n, block, warp, warp * 32, warp * 32 - block);
    }
    long grid  = (n + block - 1) / block;          // lam tron len
    long tong  = grid * block;
    long thua  = tong - n;
    long cuoi  = n - (grid - 1) * block;            // so luong lam viec o block cuoi
    long sai   = n / block;                         // loi hay gap: chia nguyen lam tron xuong
    printf("n=%9ld block=%4d: grid=%6ld tong=%9ld thua=%4ld | block cuoi: %3ld luong lam | "
           "neu grid=n/block=%6ld thi bo sot %4ld phan tu\n",
           n, block, grid, tong, thua, cuoi, sai, n - sai * block);
}

int main(void) {
    long ns[] = {1000, 4096, 100000, 1000000, 1048577};
    for (int k = 0; k < 5; k++) tinh(ns[k], 256);
    tinh(1000000, 128);
    tinh(1000000, 1024);
    tinh(1000000, 2048);
    tinh(1000000, 100);
    return 0;
}
```

Kết quả (đã chạy, `gcc -O2 -Wall b1_grid.c -o b1 && ./b1`):

```text
n=     1000 block= 256: grid=     4 tong=     1024 thua=  24 | block cuoi: 232 luong lam | neu grid=n/block=     3 thi bo sot  232 phan tu
n=     4096 block= 256: grid=    16 tong=     4096 thua=   0 | block cuoi: 256 luong lam | neu grid=n/block=    16 thi bo sot    0 phan tu
n=   100000 block= 256: grid=   391 tong=   100096 thua=  96 | block cuoi: 160 luong lam | neu grid=n/block=   390 thi bo sot  160 phan tu
n=  1000000 block= 256: grid=  3907 tong=  1000192 thua= 192 | block cuoi:  64 luong lam | neu grid=n/block=  3906 thi bo sot   64 phan tu
n=  1048577 block= 256: grid=  4097 tong=  1048832 thua= 255 | block cuoi:   1 luong lam | neu grid=n/block=  4096 thi bo sot    1 phan tu
n=  1000000 block= 128: grid=  7813 tong=  1000064 thua=  64 | block cuoi:  64 luong lam | neu grid=n/block=  7812 thi bo sot   64 phan tu
n=  1000000 block=1024: grid=   977 tong=  1000448 thua= 448 | block cuoi: 576 luong lam | neu grid=n/block=   976 thi bo sot  576 phan tu
n=  1000000 block=2048: KHONG HOP LE (> 1024 luong/block)
n=  1000000 block= 100: hop le, nhung moi block chiem 4 warp = 128 o, bo trong 28 o
n=  1000000 block= 100: grid= 10000 tong=  1000000 thua=   0 | block cuoi: 100 luong lam | neu grid=n/block= 10000 thi bo sot    0 phan tu
```

**Khác CPU ở đâu:** vòng `for (i = 0; i < n; i++)` trên CPU dừng đúng ở n, không có khái niệm luồng thừa. Trên GPU, số luồng luôn là bội của block, nên phải làm tròn lên khi tính grid và chặn luồng thừa bằng `if (i < n)`.

### Bài 2 (Dễ) — Chỉ số 2D của một ảnh Full HD

Ảnh 1920 cột × 1080 hàng, mỗi pixel 3 byte RGB xếp liền theo hàng (RGBRGB...). Kernel dùng `dim3 block(16, 16)`, x là cột, y là hàng. (a) Tính grid, số block, số luồng và số luồng thừa. Luồng thừa nằm ở đâu? (b) Pixel (row = 700, col = 1234) do luồng nào làm (blockIdx, threadIdx)? Chỉ số pixel `idx` và byte R của nó nằm ở đâu trong bộ đệm? (c) Một bạn viết nhầm `idx = col * rows + row`. Mô phỏng trên CPU để trả lời: có ô nào bị bỏ sót hay ghi hai lần không? Pixel (700, 1234) bị ghi vào đâu? Khi nào lỗi này lộ ra?

**Gợi ý.** grid.x theo cột, grid.y theo hàng, mỗi chiều làm tròn lên riêng. Theo một chiều: blockIdx = toạ độ / 16, threadIdx = toạ độ % 16. Mô phỏng bằng bốn vòng for: hai vòng ngoài là block, hai vòng trong là thread.

**Lời giải.**

(a) grid.x = 1920 / 16 = 120 (vừa khít), grid.y = ceil(1080 / 16) = ceil(67,5) = 68. Có 120 × 68 = 8.160 block, 2.088.960 luồng, thừa 15.360 = 8 hàng × 1920 cột: các hàng 1080–1087 ở mép dưới. Không có cột thừa, nên điều kiện `col < cols` ở đây không chặn gì, nhưng vẫn phải viết vì ảnh khác (ví dụ 1000 × 1500 ở Bài giảng 2) có cả hai.

(b) col 1234 = 77 × 16 + 2 → blockIdx.x = 77, threadIdx.x = 2. row 700 = 43 × 16 + 12 → blockIdx.y = 43, threadIdx.y = 12. idx = 700 × 1920 + 1234 = 1.345.234. Byte R ở 3 × idx = 4.035.702, G ở 4.035.703, B ở 4.035.704.

(c) Mô phỏng cho thấy cách viết nhầm vẫn ghi mỗi ô **đúng một lần**: vì rows × cols = cols × rows, công thức sai chỉ là một hoán vị các ô. Phép cộng hai ảnh cùng dùng công thức sai vì thế vẫn ra kết quả đúng, và không có lỗi nào được báo. Nhưng pixel (700, 1234) bị ghi vào ô 1.333.420, tức (row 694, col 940). Lỗi lộ ra khi phép tính phụ thuộc vị trí (lật ảnh, tô theo hàng) hoặc khi đọc ảnh do CPU ghi theo hàng. Ngoài ra, các luồng cạnh nhau theo x nhảy cách nhau 1080 ô thay vì nằm cạnh nhau, nên kernel chậm hơn (Bài giảng 2, mục 4).

```c
// b2_index2d.c - mo phong luoi 2D tren CPU: anh Full HD 1920 x 1080, block 16 x 16
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    const int cols = 1920, rows = 1080, bx = 16, by = 16;
    const int gx = (cols + bx - 1) / bx, gy = (rows + by - 1) / by;
    long tong = (long)gx * bx * gy * by;
    printf("grid=(%d,%d) block=(%d,%d), %d block, %ld luong, thua %ld\n",
           gx, gy, bx, by, gx * gy, tong, tong - (long)cols * rows);

    // (b) pixel (row=700, col=1234) do luong nao lam, nam o o nho nao
    int row = 700, col = 1234;
    printf("pixel (row=%d, col=%d): blockIdx=(%d,%d) threadIdx=(%d,%d), idx=%d, byte RGB dau=%d\n",
           row, col, col / bx, row / by, col % bx, row % by, row * cols + col, 3 * (row * cols + col));

    // (c) chay "kernel" bang 4 vong lap long nhau, dem moi o duoc ghi bao nhieu lan
    unsigned char *dem_dung = calloc((size_t)rows * cols, 1);
    unsigned char *dem_sai  = calloc((size_t)rows * cols, 1);
    long ngoai = 0;
    for (int byi = 0; byi < gy; byi++) for (int bxi = 0; bxi < gx; bxi++)
    for (int ty = 0; ty < by; ty++)    for (int tx = 0; tx < bx; tx++) {
        int c = bxi * bx + tx, r = byi * by + ty;          // x -> cot, y -> hang
        if (r < rows && c < cols) {
            dem_dung[(long)r * cols + c]++;                 // dung: idx = row * cols + col
            long k = (long)c * rows + r;                    // SAI: doi nham thanh col * rows + row
            dem_sai[k]++;                                   // (van nam trong mang, nhung sai o)
        } else ngoai++;
    }
    long d0 = 0, d1 = 0, d2 = 0, s1 = 0;
    for (long k = 0; k < (long)rows * cols; k++) {
        if (dem_dung[k] == 0) d0++; else if (dem_dung[k] == 1) d1++; else d2++;
        if (dem_sai[k] == 1) s1++;
    }
    printf("idx = row*cols+col: %ld o ghi 1 lan, %ld o bo sot, %ld o ghi >1 lan; %ld luong bi if chan\n",
           d1, d0, d2, ngoai);
    printf("idx = col*rows+row: %ld o ghi dung 1 lan (van phu het mang, nhung sai vi tri)\n", s1);
    // kiem cach sai: pixel (700,1234) bi ghi vao o nao
    long k_sai = (long)col * rows + row;
    printf("idx = col*rows+row: pixel (700,1234) roi vao o %ld = (row %ld, col %ld) cua anh\n",
           k_sai, k_sai / cols, k_sai % cols);
    free(dem_dung); free(dem_sai);
    return 0;
}
```

Kết quả (đã chạy):

```text
grid=(120,68) block=(16,16), 8160 block, 2088960 luong, thua 15360
pixel (row=700, col=1234): blockIdx=(77,43) threadIdx=(2,12), idx=1345234, byte RGB dau=4035702
idx = row*cols+col: 2073600 o ghi 1 lan, 0 o bo sot, 0 o ghi >1 lan; 15360 luong bi if chan
idx = col*rows+row: 2073600 o ghi dung 1 lan (van phu het mang, nhung sai vi tri)
idx = col*rows+row: pixel (700,1234) roi vao o 1333420 = (row 694, col 940) cua anh
```

**Khác CPU ở đâu:** trên CPU bạn viết hai vòng for lồng nhau, vòng nào cũng tự dừng ở biên. Trên GPU hai vòng biến mất, (row, col) tính từ toạ độ luồng, phải kiểm biên cả hai chiều, và x nên là cột để các luồng cùng warp đọc các ô cạnh nhau.

### Bài 3 (Dễ) — Định luật Little: cần bao nhiêu byte đang bay

(a) Với độ trễ DRAM giả định 300, 500 và 700 ns, để đạt 448 GB/s cần bao nhiêu byte đang trên đường đi cùng lúc, cho cả GPU và cho mỗi SM? (b) Giả định 500 ns. Mỗi luồng gửi một lệnh đọc rồi chờ. Tính băng thông tối đa cho bốn cấu hình: 1 block × 256 luồng đọc float; 1 block × 256 luồng đọc float4; 30 SM × 1.536 luồng đọc float; 30 SM × 1.536 luồng đọc float4. Cấu hình nào ứng với dòng "Kernel copy, 1 block" của Lab 1? (c) Mỗi SM cần bao nhiêu luồng nếu mỗi luồng chỉ có một float4 đang chờ? Nếu chỉ một float?

**Gợi ý.** Little: byte đang bay = băng thông × độ trễ, nên băng thông tối đa = byte đang bay / độ trễ, và không vượt được 448 GB/s.

**Lời giải.**

(a) 448 × 10⁹ × 500 × 10⁻⁹ = 224.000 B ≈ 219 KB cho cả GPU, ≈ 7,3 KB mỗi SM. Với 300 ns: 131 KB (4,4 KB/SM); 700 ns: 306 KB (10,2 KB/SM). Khớp bảng ở Bài giảng 1, mục 5.

(b) 1 block đọc float: 256 × 4 = 1.024 B đang bay → tối đa 2,0 GB/s, 0,5% của 448. 1 block đọc float4: 4.096 B → 8,2 GB/s, 1,8%. Đây là "Kernel copy, 1 block" của Lab 1 (`copy_kernel` đọc float4), và giải thích vì sao Lab 1 dự đoán "chỉ vài phần trăm của 448". Cả GPU đầy luồng, đọc float: 46.080 × 4 = 184.320 B → 368,6 GB/s, 82%: occupancy 100% mà mỗi luồng chỉ một float đang chờ thì vẫn chưa chạm trần. Đọc float4: 737.280 B, dư để đạt 448 GB/s.

(c) float4: 7,3 KB / 16 B ≈ 467 luồng ≈ 14,6 warp mỗi SM, dễ đạt. float: 1.867 luồng = 58,3 warp mỗi SM, vượt mức tối đa 48 warp. Vậy với float, mỗi luồng phải gửi ít nhất 2 lệnh đọc độc lập trước khi dùng kết quả.

```c
// b3_little.c - dinh luat Little: byte dang bay = bang thong x do tre
// Do tre DRAM 500 ns la GIA DINH (NVIDIA khong cong bo so cua RTX 5060), nhu Bai giang 1 muc 5
#include <stdio.h>

int main(void) {
    const double BW = 448e9, SM = 30;
    const double tre[] = {300e-9, 500e-9, 700e-9};
    for (int k = 0; k < 3; k++) {
        double can = BW * tre[k];
        printf("tre %3.0f ns: can %6.0f KB dang bay ca GPU = %4.1f KB/SM\n",
               tre[k] * 1e9, can / 1024, can / SM / 1024);
    }
    // (b) neu chi co B byte dang bay thi bang thong toi da = B / do tre
    const double L = 500e-9;
    struct { const char *ten; double byte; } ca[] = {
        {"1 block x 256 luong, moi luong 1 float (4 B)", 256 * 4.0},
        {"1 block x 256 luong, moi luong 1 float4 (16 B)", 256 * 16.0},
        {"30 SM x 1536 luong, moi luong 1 float", 30 * 1536 * 4.0},
        {"30 SM x 1536 luong, moi luong 1 float4", 30 * 1536 * 16.0},
    };
    for (int k = 0; k < 4; k++) {
        double bw = ca[k].byte / L;
        if (bw > BW) bw = BW;                       // khong vuot duoc tran VRAM
        printf("%-48s: %8.0f B dang bay -> toi da %6.1f GB/s = %5.1f%% cua 448\n",
               ca[k].ten, ca[k].byte, bw / 1e9, 100 * bw / BW);
    }
    // (c) can bao nhieu luong moi SM neu moi luong doc 1 float4 roi cho
    double can_sm = BW * L / SM;
    printf("float4: can %.0f luong/SM = %.1f warp (toi da 48)\n", can_sm / 16, can_sm / 16 / 32);
    printf("float : can %.0f luong/SM = %.1f warp (toi da 48)\n", can_sm / 4, can_sm / 4 / 32);
    return 0;
}
```

Kết quả (đã chạy):

```text
tre 300 ns: can    131 KB dang bay ca GPU =  4.4 KB/SM
tre 500 ns: can    219 KB dang bay ca GPU =  7.3 KB/SM
tre 700 ns: can    306 KB dang bay ca GPU = 10.2 KB/SM
1 block x 256 luong, moi luong 1 float (4 B)    :     1024 B dang bay -> toi da    2.0 GB/s =   0.5% cua 448
1 block x 256 luong, moi luong 1 float4 (16 B)  :     4096 B dang bay -> toi da    8.2 GB/s =   1.8% cua 448
30 SM x 1536 luong, moi luong 1 float           :   184320 B dang bay -> toi da  368.6 GB/s =  82.3% cua 448
30 SM x 1536 luong, moi luong 1 float4          :   737280 B dang bay -> toi da  448.0 GB/s = 100.0% cua 448
float4: can 467 luong/SM = 14.6 warp (toi da 48)
float : can 1867 luong/SM = 58.3 warp (toi da 48)
```

Đây là cận trên theo một giả định độ trễ, không phải số đo; số thật của bạn là dòng "Kernel copy" ở Lab 1.

**Khác CPU ở đâu:** CPU sandbox ở Bài giảng 1, mục 1 chỉ cần khoảng 7,6 KB đang bay cho cả chip, và bộ prefetch phần cứng tự tạo ra chúng. GPU cần gấp khoảng 30 lần, và bạn tạo ra chúng bằng cách phóng đủ luồng cùng cho mỗi luồng đọc nhiều byte.

### Bài 4 (Vừa) — Warp divergence: tính hiệu suất

Một kernel có `if (điều kiện) A else B`, nhánh A dài 40 lệnh, nhánh B dài 10 lệnh. Dùng mô hình của Bài giảng 1, mục 4: warp phải chạy mọi nhánh có ít nhất một luồng đi vào. Với mỗi điều kiện dưới đây (n = 2²⁰), tính số lệnh trung bình mỗi warp phải chạy và hiệu suất làn = (lệnh-luồng có ích) / (lệnh warp chạy × 32). (a) `i % 4 == 0`. (b) `(i / 32) % 4 == 0`. (c) `x[i] > 0` với x ngẫu nhiên, khoảng 50% dương. (d) Cùng điều kiện nhưng x đã sắp xếp. Bản nào nhanh hơn bao nhiêu lần?

**Gợi ý.** Đếm trong mỗi warp 32 luồng liền nhau có bao nhiêu luồng đi A. Xác suất cả 32 luồng ngẫu nhiên cùng một nhánh là 2 × 0,5³².

**Lời giải.**

(a) Mỗi warp có 8 luồng đi A, 24 luồng đi B, nên warp chạy 40 + 10 = 50 lệnh. Có ích: 8 × 40 + 24 × 10 = 560 lệnh-luồng trên 50 × 32 = 1.600. Hiệu suất 35%.

(b) Một phần tư số warp đi toàn A (40 lệnh), ba phần tư đi toàn B (10 lệnh): trung bình (40 + 3 × 10) / 4 = 17,5 lệnh, hiệu suất 100%. Số luồng đi mỗi nhánh y hệt (a), nhưng nhanh hơn 50 / 17,5 ≈ 2,86 lần.

(c) 2 × 0,5³² ≈ 4,7 × 10⁻¹⁰, nên gần như mọi warp rẽ cả hai nhánh: 50 lệnh, hiệu suất (16 × 40 + 16 × 10) / 1.600 = 50%.

(d) Sau khi sắp xếp, nửa số warp toàn số âm, nửa toàn số dương, nhiều nhất một warp ở ranh giới bị lẫn: 25 lệnh, 100%. Nhanh hơn (c) 2 lần.

```c
// b4_diverge.c - mo phong warp divergence: dem so lenh moi warp phai chay va hieu suat lan
// Mo hinh don gian cua Bai giang 1 muc 4: warp chay moi nhanh co it nhat 1 luong di vao
#include <stdio.h>
#include <stdlib.h>

#define LA 40   // so lenh nhanh A
#define LB 10   // so lenh nhanh B

// tra ve 1 neu luong i di nhanh A
typedef int (*dk_t)(long i, const float *x);
static int dk_mod4(long i, const float *x)  { (void)x; return i % 4 == 0; }
static int dk_warp4(long i, const float *x) { (void)x; return (i / 32) % 4 == 0; }
static int dk_ngau(long i, const float *x)  { return x[i] > 0.0f; }
static int dk_sapxep(long i, const float *x){ return x[i] > 0.0f; }   // x da sap xep

static void do_warp(const char *ten, dk_t f, const float *x, long n) {
    long lenh = 0, co_ich = 0, warp_tron = 0, nw = n / 32;
    for (long w = 0; w < nw; w++) {
        int na = 0;
        for (int l = 0; l < 32; l++) na += f(w * 32 + l, x);
        int nb = 32 - na;
        int L = (na ? LA : 0) + (nb ? LB : 0);          // nhanh nao co luong thi warp phai chay
        lenh += L;
        co_ich += (long)na * LA + (long)nb * LB;        // lenh-luong thuc su can
        if (na && nb) warp_tron++;
    }
    printf("%-34s: %5.1f lenh/warp, hieu suat lan %5.1f%%, warp re 2 nhanh %5.1f%%\n",
           ten, (double)lenh / nw, 100.0 * co_ich / (lenh * 32.0), 100.0 * warp_tron / nw);
}

static int cmpf(const void *a, const void *b) {
    float u = *(const float *)a, v = *(const float *)b; return (u > v) - (u < v);
}

int main(void) {
    const long n = 1L << 20;
    float *x = malloc(n * sizeof(float));
    srand(1);
    for (long i = 0; i < n; i++) x[i] = (float)rand() / RAND_MAX - 0.5f;   // ~50% duong
    do_warp("(a) if (i % 4 == 0)", dk_mod4, x, n);
    do_warp("(b) if ((i / 32) % 4 == 0)", dk_warp4, x, n);
    do_warp("(c) if (x[i] > 0), x ngau nhien", dk_ngau, x, n);
    qsort(x, n, sizeof(float), cmpf);
    do_warp("(d) if (x[i] > 0), x da sap xep", dk_sapxep, x, n);
    free(x);
    return 0;
}
```

Kết quả (đã chạy):

```text
(a) if (i % 4 == 0)               :  50.0 lenh/warp, hieu suat lan  35.0%, warp re 2 nhanh 100.0%
(b) if ((i / 32) % 4 == 0)        :  17.5 lenh/warp, hieu suat lan 100.0%, warp re 2 nhanh   0.0%
(c) if (x[i] > 0), x ngau nhien   :  50.0 lenh/warp, hieu suat lan  50.0%, warp re 2 nhanh 100.0%
(d) if (x[i] > 0), x da sap xep   :  25.0 lenh/warp, hieu suat lan 100.0%, warp re 2 nhanh   0.0%
```

Mô hình chỉ đếm lệnh, bỏ qua thời gian chờ bộ nhớ. Trên PC, đo hai kernel `divergent` và `uniform` của Bài giảng 1, mục 4 bằng `cudaEvent` để so với dự đoán.

**Khác CPU ở đâu:** sắp xếp dữ liệu giúp cả hai, nhưng vì hai lý do khác nhau. CPU (branch\_simd.c, nhanh 3 lần) đỡ bị phạt đoán sai. GPU không đoán: warp trộn hai nhánh thì phải chạy cả hai, và chi phí phụ thuộc việc 32 luồng cạnh nhau có đi cùng hướng hay không.

### Bài 5 (Vừa) — Arithmetic intensity của cộng vector, saxpy và dot

Với ba phép trên float32: cộng `c = a + b`, saxpy `y = a·x + y` (a là một số), tích vô hướng `s = Σ x[i]·y[i]`. (a) Tính số FLOP và số byte mỗi phần tử, rồi I. (b) Trần hiệu năng = I × băng thông trên GPU (448 GB/s) và CPU (51,2 GB/s); bằng bao nhiêu phần trăm của 19,2 TFLOP/s? (c) Với n = 2²⁴, kernel chạy ít nhất bao lâu? Vì sao saxpy có gấp đôi FLOP mà không chậm hơn cộng? (d) Một phép đọc hai mảng, ghi một mảng (12 byte mỗi phần tử) cần bao nhiêu FLOP mỗi phần tử thì mới chạm điểm gãy?

**Gợi ý.** Hằng số a nằm trong thanh ghi, không tốn byte. Dot chỉ ghi một số cuối cùng, bỏ qua được. Điểm gãy = 19,2 × 10¹² / 448 × 10⁹.

**Lời giải.**

(a) Cộng: 1 FLOP, 12 byte, I = 1/12 ≈ 0,083. Saxpy: 2 FLOP (nhân, cộng), đọc x, y và ghi y = 12 byte, I = 1/6 ≈ 0,167. Dot: 2 FLOP, đọc x, y = 8 byte, I = 0,25.

(b) GPU: 37,3 / 74,7 / 112,0 GFLOP/s, tức 0,19% / 0,39% / 0,58% đỉnh. CPU: 4,3 / 8,5 / 12,8 GFLOP/s. Cả ba đều thấp hơn điểm gãy 43 FLOP/byte hơn 170 lần, nên bị giới hạn bộ nhớ.

(c) Cộng và saxpy cùng đụng 201,3 MB, nên cùng ít nhất 0,449 ms. Dot đụng 134,2 MB, ít nhất 0,300 ms. Khi bị giới hạn bộ nhớ, thời gian do số byte quyết định; thêm phép tính gần như miễn phí. (Dot trên GPU còn cần cộng dồn giữa các luồng, tức phép reduction của tuần 12.)

(d) 43 × 12 ≈ 514 FLOP mỗi phần tử. Phép từng phần tử nào cũng khó đạt, nên cách thật là gộp nhiều phép vào một kernel (fusion) hoặc dùng lại dữ liệu như matmul.

```c
// b5_ai.c - arithmetic intensity va tran hieu nang cua 3 phep vector float32
#include <stdio.h>

int main(void) {
    const double VRAM = 448e9, RAM = 51.2e9, PEAK = 19.2e12, n = 1 << 24;
    const double ridge = PEAK / VRAM;
    struct { const char *ten; double flop, byte; } op[] = {
        {"cong   c = a + b",      1, 12},   // doc a, b, ghi c
        {"saxpy  y = a*x + y",    2, 12},   // doc x, y, ghi y (a la hang so trong thanh ghi)
        {"dot    s = sum x*y",    2,  8},   // doc x, y; ghi 1 so cuoi cung, bo qua
    };
    printf("diem gay RTX 5060 = %.1f FLOP/byte\n", ridge);
    for (int k = 0; k < 3; k++) {
        double I = op[k].flop / op[k].byte;
        double g = I * VRAM;                                  // tran hieu nang khi gioi han bo nho
        printf("%-20s I = %.3f FLOP/B | tran GPU %6.1f GFLOP/s (%.2f%% dinh) | tran CPU %5.1f GFLOP/s"
               " | n=2^24: %5.1f MB, >= %.3f ms tren VRAM\n",
               op[k].ten, I, g / 1e9, 100 * g / PEAK, I * RAM / 1e9,
               n * op[k].byte / 1e6, n * op[k].byte / VRAM * 1e3);
    }
    printf("muon cham diem gay voi 12 byte/phan tu: can >= %.0f FLOP moi phan tu\n", ridge * 12);
    return 0;
}
```

Kết quả (đã chạy):

```text
diem gay RTX 5060 = 42.9 FLOP/byte
cong   c = a + b     I = 0.083 FLOP/B | tran GPU   37.3 GFLOP/s (0.19% dinh) | tran CPU   4.3 GFLOP/s | n=2^24: 201.3 MB, >= 0.449 ms tren VRAM
saxpy  y = a*x + y   I = 0.167 FLOP/B | tran GPU   74.7 GFLOP/s (0.39% dinh) | tran CPU   8.5 GFLOP/s | n=2^24: 201.3 MB, >= 0.449 ms tren VRAM
dot    s = sum x*y   I = 0.250 FLOP/B | tran GPU  112.0 GFLOP/s (0.58% dinh) | tran CPU  12.8 GFLOP/s | n=2^24: 134.2 MB, >= 0.300 ms tren VRAM
muon cham diem gay voi 12 byte/phan tu: can >= 514 FLOP moi phan tu
```

**Khác CPU ở đâu:** với phép giới hạn bộ nhớ, GPU nhanh hơn CPU đúng bằng tỉ lệ băng thông 448 / 51,2 ≈ 8,75 lần cho cả ba phép, không phải tỉ lệ số lõi 3.840 / 6 = 640. Số lõi chỉ có ý nghĩa khi I vượt điểm gãy.

### Bài 6 (Vừa) — Copy qua PCIe 3.0 x8 so với thời gian kernel

Saxpy với n = 2²⁶ float32, mỗi mảng 256 MiB = 268.435.456 B. Dữ liệu nằm trên RAM CPU, kết quả cần dùng trên CPU. (a) Tính thời gian tối thiểu của H2D (x, y), kernel, D2H (y) với trần 7,88 GB/s và 448 GB/s. Copy lớn gấp mấy lần kernel? So với CPU đọc thẳng RAM ở 51,2 GB/s. (b) Giờ chép lên một lần, chạy k lần saxpy trên GPU, chép về một lần. Tính tổng thời gian và phần trăm copy cho k = 1, 10, 100, 1.000. (c) Từ k nào GPU (tính cả copy) thắng CPU? Từ k nào copy chỉ còn ≤ 10% tổng?

**Gợi ý.** Copy qua PCIe tính mỗi byte một lần; kernel trong VRAM đọc x, y và ghi y, tức 3 mảng. GPU thắng khi copy + k × kernel < k × CPU.

**Lời giải.**

(a) H2D: 536.870.912 B / 7,877 GB/s = 68,2 ms. D2H: 34,1 ms. Kernel: 805.306.368 B / 448 GB/s = 1,80 ms. Tổng 104,0 ms, copy gấp 57 lần kernel (khớp con số "khoảng 55 lần" của Bài giảng 2, mục 2). CPU đọc thẳng RAM: 15,7 ms, nhanh hơn GPU 6,6 lần.

(b) k = 1: 104,0 ms, copy 98,3%. k = 10: 120,2 ms, 85,0%. k = 100: 282,0 ms, 36,3%. k = 1.000: 1.899,8 ms, 5,4%.

(c) GPU thắng khi k > 102,2 / (15,7 − 1,8) ≈ 7,34, tức k ≥ 8. Copy ≤ 10% khi k ≥ 9 × 102,2 / 1,80 ≈ 511,9, tức k ≥ 512. Tất cả đều tính bằng trần; với số đo thật (pinned khoảng 6,3 GB/s, RAM CPU 20–30 GB/s) các mốc k sẽ dịch đi, nên tính lại bằng số Lab 1 của bạn.

```c
// b6_pcie.c - thoi gian copy qua PCIe 3.0 x8 so voi thoi gian kernel, saxpy n = 2^26 float32
#include <stdio.h>
#include <math.h>

int main(void) {
    const double PCIE = 8e9 * 128.0 / 130.0 / 8.0 * 8.0;   // 8 GT/s, 128b/130b, 8 lan -> byte/s
    const double VRAM = 448e9, RAM = 51.2e9;
    const double n = 1 << 26, mang = n * 4;                // 268.435.456 B moi mang
    double h2d = 2 * mang / PCIE, d2h = mang / PCIE;       // chep x, y len; chep y ve
    double ker = 3 * mang / VRAM;                          // doc x, y, ghi y trong VRAM
    double cpu = 3 * mang / RAM;                           // CPU doc thang RAM cua no
    printf("PCIe 3.0 x8 = %.3f GB/s\n", PCIE / 1e9);
    printf("H2D %.1f ms + kernel %.2f ms + D2H %.1f ms = %.1f ms; copy/kernel = %.0f lan\n",
           h2d * 1e3, ker * 1e3, d2h * 1e3, (h2d + ker + d2h) * 1e3, (h2d + d2h) / ker);
    printf("CPU (tran RAM 51,2 GB/s): %.1f ms\n", cpu * 1e3);
    // (b) copy len 1 lan, chay k lan saxpy tren GPU, copy ve 1 lan
    for (int k = 1; k <= 1000; k *= 10) {
        double tot = h2d + k * ker + d2h;
        printf("k=%4d: GPU %7.1f ms (copy %4.1f%%) | CPU %7.1f ms\n",
               k, tot * 1e3, 100 * (h2d + d2h) / tot, k * cpu * 1e3);
    }
    // (c) k nho nhat de copy <= 10% tong:  copy <= 0.1 (copy + k ker)  <=>  k >= 9 copy / ker
    double kmin = 9 * (h2d + d2h) / ker;
    printf("copy <= 10%% khi k >= %.1f, tuc k = %.0f\n", kmin, ceil(kmin));
    // GPU (tinh ca copy) bat dau thang CPU khi copy + k ker < k cpu  <=>  k > copy / (cpu - ker)
    double khoa = (h2d + d2h) / (cpu - ker);
    printf("GPU thang CPU khi k > %.2f, tuc k = %.0f\n", khoa, floor(khoa) + 1);
    return 0;
}
```

Kết quả (đã chạy, `gcc -O2 -Wall b6_pcie.c -o b6 -lm && ./b6`):

```text
PCIe 3.0 x8 = 7.877 GB/s
H2D 68.2 ms + kernel 1.80 ms + D2H 34.1 ms = 104.0 ms; copy/kernel = 57 lan
CPU (tran RAM 51,2 GB/s): 15.7 ms
k=   1: GPU   104.0 ms (copy 98.3%) | CPU    15.7 ms
k=  10: GPU   120.2 ms (copy 85.0%) | CPU   157.3 ms
k= 100: GPU   282.0 ms (copy 36.3%) | CPU  1572.9 ms
k=1000: GPU  1899.8 ms (copy  5.4%) | CPU 15728.6 ms
copy <= 10% khi k >= 511.9, tuc k = 512
GPU thang CPU khi k > 7.34, tuc k = 8
```

**Khác CPU ở đâu:** CPU đọc thẳng RAM của nó, không có bước chở hàng. GPU rời phải trả phí PCIe một lần cho mỗi chuyến, nên chỉ đáng khi dữ liệu ở lại trên GPU và được dùng nhiều lần, như trọng số và activation khi train.

### Bài 7 (Vừa) — Pageable so với pinned

Giả sử ở Lab 1 bạn đo được H2D pinned 6,3 GB/s và H2D pageable 3,5 GB/s (6,3 là ước lượng của Lab 1; 3,5 là **số giả định** để tính tay, thay bằng số của bạn). (a) Chép 256 MiB mất bao lâu với mỗi loại, so với trần 7,88 GB/s? Pinned nhanh hơn bao nhiêu phần trăm? (b) Coi pageable là hai lần chép nối tiếp (vào vùng đệm đã khoá, rồi qua PCIe với tốc độ pinned). Suy ra tốc độ bước chép vào vùng đệm. (c) Một epoch có 1.000 batch, mỗi batch 64 MiB phải chép lên GPU. Pinned tiết kiệm bao nhiêu giây mỗi epoch? (d) Đúng hay sai: "pinned nhanh hơn, vậy cấp mọi mảng bằng `cudaMallocHost`"; "`cudaMemcpyAsync` từ mảng `malloc` vẫn chồng được với kernel"; "mảng từ `cudaMallocHost` giải phóng bằng `free`".

**Gợi ý.** Hai lần chép nối tiếp: t = S / B\_đệm + S / B\_pinned, nên 1 / B\_pageable = 1 / B\_đệm + 1 / B\_pinned. Xem lại Bài giảng 2, mục 7 và 8.

**Lời giải.**

(a) Trần 34,1 ms; pinned 42,6 ms; pageable 76,7 ms. Pinned nhanh hơn 6,3 / 3,5 − 1 = 80%.

(b) 1 / B\_đệm = 1 / 3,5 − 1 / 6,3, nên B\_đệm ≈ 7,9 GB/s: bước chép thêm trong RAM CPU tốn gần bằng chính lần qua PCIe. Đây là mô hình đơn giản; driver có thể chia ra từng khúc, nên số thật không nhất thiết khớp.

(c) Pinned 10,7 s, pageable 19,2 s, tiết kiệm 8,5 s mỗi epoch chỉ nhờ đổi cách cấp RAM.

(d) Cả ba đều sai. Khoá quá nhiều RAM làm chậm cả hệ thống, chỉ nên pin vùng đệm trao đổi (trên WSL2 lượng pinned còn bị giới hạn). Với bộ nhớ pageable, `cudaMemcpyAsync` có thể đồng bộ với host, nên không chồng được. Bộ nhớ từ `cudaMallocHost` phải trả bằng `cudaFreeHost`.

```c
// b7_pinned.c - pageable so voi pinned: mo hinh "chep hai lan"
// 6,3 GB/s (pinned) la uoc luong cua Lab 1; 3,5 GB/s (pageable) la SO GIA DINH de tinh tay
#include <stdio.h>

int main(void) {
    const double S = 256.0 * 1024 * 1024, PCIE = 7.877e9;
    const double pin = 6.3e9, page = 3.5e9;
    printf("256 MiB: tran %.1f ms | pinned %.1f ms | pageable %.1f ms | pinned nhanh hon %.0f%%\n",
           S / PCIE * 1e3, S / pin * 1e3, S / page * 1e3, 100 * (pin / page - 1));
    // mo hinh tuan tu: t_page = S / B_dem + S / B_pin  =>  1/B_dem = 1/page - 1/pin
    double dem = 1.0 / (1.0 / page - 1.0 / pin);
    printf("neu hai lan chep noi tiep: buoc chep vao vung dem chay %.1f GB/s\n", dem / 1e9);
    // mot epoch: 1000 batch, moi batch 64 MiB
    const double B = 64.0 * 1024 * 1024; const int nb = 1000;
    printf("1000 batch x 64 MiB: pinned %.1f s, pageable %.1f s, tiet kiem %.1f s\n",
           nb * B / pin, nb * B / page, nb * B / page - nb * B / pin);
    return 0;
}
```

Kết quả (đã chạy):

```text
256 MiB: tran 34.1 ms | pinned 42.6 ms | pageable 76.7 ms | pinned nhanh hon 80%
neu hai lan chep noi tiep: buoc chep vao vung dem chay 7.9 GB/s
1000 batch x 64 MiB: pinned 10.7 s, pageable 19.2 s, tiet kiem 8.5 s
```

**Khác CPU ở đâu:** CPU đọc RAM qua bảng trang, nên hệ điều hành dời trang đi đâu cũng đọc đúng, và `malloc` nào cũng như nhau. Bộ chép DMA của GPU đọc theo địa chỉ vật lý, nên cách cấp RAM ở host quyết định tốc độ copy của GPU.

### Bài 8 (Vừa) — Tìm bug: kiểm biên, grid và thứ tự cudaMemcpy

Chương trình dưới đây biên dịch êm (kể cả với `-Wall`), chạy không báo gì, nhưng in ra số phần tử sai khác 0. Tìm bốn lỗi ở các dòng đánh dấu (1)–(4). Với mỗi lỗi, nói hậu quả với n = 1.000 và cách sửa. Vì sao không có thông báo lỗi nào?

```cpp
// b8_bug.cu - BAN CO LOI: tim 4 loi (khong sua o day)
#include <cstdio>
#include <cstdlib>
#include <cuda_runtime.h>

__global__ void vec_add(const float* a, const float* b, float* c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    c[i] = a[i] + b[i];                                        // (1)
}

int main() {
    const int n = 1000;
    size_t bytes = n * sizeof(float);
    float *h_a = (float*)malloc(bytes), *h_b = (float*)malloc(bytes), *h_c = (float*)malloc(bytes);
    for (int i = 0; i < n; i++) { h_a[i] = i; h_b[i] = 2.0f * i; }
    float *d_a, *d_b, *d_c;
    cudaMalloc((void**)&d_a, bytes); cudaMalloc((void**)&d_b, bytes); cudaMalloc((void**)&d_c, bytes);

    cudaMemcpy(d_a, h_a, bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(h_b, d_b, bytes, cudaMemcpyDeviceToHost);      // (2)
    int block = 256;
    int grid = n / block;                                      // (3)
    cudaMemcpy(h_c, d_c, bytes, cudaMemcpyDeviceToHost);      // (4)
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);

    int sai = 0;
    for (int i = 0; i < n; i++) if (h_c[i] != 3.0f * i) sai++;
    printf("so phan tu sai: %d\n", sai);
    cudaFree(d_a); cudaFree(d_b); cudaFree(d_c); free(h_a); free(h_b); free(h_c);
    return 0;
}
```

**Gợi ý.** Chữ ký là `cudaMemcpy(đích, nguồn, byte, chiều)`. Dùng lại kết quả Bài 1 cho n = 1.000. Nhớ rằng `cudaMalloc` không xoá bộ nhớ về 0.

**Lời giải.**

(1) Thiếu `if (i < n)`. Khi sửa (3) thành grid = 4, có 1.024 luồng; 24 luồng thừa ghi 96 byte quá cuối `d_c` và đọc quá cuối `d_a`, `d_b`. Có thể không báo gì, hoặc báo "an illegal memory access" ở lần đồng bộ sau. `compute-sanitizer ./b8` chỉ đúng dòng này.

(2) Chép ngược chiều: dòng này chép `d_b` (chưa gán, chứa rác) đè lên `h_b`, còn `d_b` vẫn là rác. Kernel tính a + rác. CUDA không báo lỗi vì chiều `DeviceToHost` khớp đúng với hai con trỏ. Sửa: `cudaMemcpy(d_b, h_b, bytes, cudaMemcpyHostToDevice)`.

(3) `grid = 1000 / 256 = 3` → 768 luồng, 232 phần tử cuối không ai tính (Bài 1). Sửa: `(n + block - 1) / block` = 4.

(4) Chép kết quả về **trước** khi gọi kernel: `h_c` nhận nội dung chưa gán của `d_c`; kernel chạy sau đó nhưng không ai chép kết quả về. Sửa: chuyển dòng này xuống sau kernel. Không cần lệnh chờ riêng, vì `cudaMemcpy` D2H cùng stream mặc định tự đợi kernel xong.

Không có thông báo vì chương trình không kiểm mã lỗi nào. Số phần tử sai của bản lỗi phụ thuộc rác trong VRAM, không đoán trước được. Bản đã sửa, bọc mọi lời gọi bằng `CUDA_CHECK` của Bài giảng 2:

```cpp
// b8_fix.cu - ban da sua: nvcc -O2 -arch=sm_120 b8_fix.cu -o b8_fix
#include <cstdio>
#include <cstdlib>
#include "cuda_check.h"

__global__ void vec_add(const float* a, const float* b, float* c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) c[i] = a[i] + b[i];                             // (1) kiem bien
}

int main() {
    const int n = 1000;
    size_t bytes = n * sizeof(float);
    float *h_a = (float*)malloc(bytes), *h_b = (float*)malloc(bytes), *h_c = (float*)malloc(bytes);
    for (int i = 0; i < n; i++) { h_a[i] = i; h_b[i] = 2.0f * i; }
    float *d_a, *d_b, *d_c;
    CUDA_CHECK(cudaMalloc((void**)&d_a, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_b, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_c, bytes));

    CUDA_CHECK(cudaMemcpy(d_a, h_a, bytes, cudaMemcpyHostToDevice));
    CUDA_CHECK(cudaMemcpy(d_b, h_b, bytes, cudaMemcpyHostToDevice));   // (2) dung chieu
    int block = 256;
    int grid = (n + block - 1) / block;                        // (3) lam tron len: 4
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaMemcpy(h_c, d_c, bytes, cudaMemcpyDeviceToHost));   // (4) sau kernel

    int sai = 0;
    for (int i = 0; i < n; i++) if (h_c[i] != 3.0f * i) sai++;
    printf("grid=%d, so phan tu sai: %d\n", grid, sai);
    CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b)); CUDA_CHECK(cudaFree(d_c));
    free(h_a); free(h_b); free(h_c);
    return 0;
}
```

Trạng thái kiểm code: **chưa biên dịch bằng nvcc**; cả hai file đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall` với header giả, không có cảnh báo nào (nhắc lại: cả bản lỗi cũng qua). Kết quả mong đợi của bản sửa (tính tay): `grid=4, so phan tu sai: 0`; phép so `!=` an toàn vì i + 2i với i < 1.000 là số nguyên biểu diễn đúng hoàn toàn trong float32.

**Khác CPU ở đâu:** trên CPU chỉ có một vùng nhớ, nên không có bước chép nào để chép ngược hay sai thứ tự. Trên GPU, `h_b` và `d_b` cùng kiểu `float*`, nên trình biên dịch không phân biệt được nhà nào; bạn phải tự giữ tiền tố `h_`/`d_` và thứ tự H2D, kernel, D2H.

### Bài 9 (Vừa) — Tìm bug đo giờ: clock(), thiếu sync

File `b9_timing.cu` đo cùng một kernel cộng vector n = 2²⁴ theo ba cách. (a) Giả sử dòng `SAI 1` in ra 0,012 ms (số giả định). Suy ra băng thông, và vì sao con số này chắc chắn sai? (b) Ngay cả khi thêm `cudaDeviceSynchronize()` trước lần gọi `clock()` thứ hai, vì sao `clock()` vẫn có thể báo gần 0? Chạy `b9_clock.c` để kiểm. (c) Dòng `SAI 2` thường in ra gì? (d) Dòng `DUNG` không thể nhỏ hơn bao nhiêu? Nếu nó in 0,56 ms thì đạt bao nhiêu GB/s?

```cpp
// b9_timing.cu - hai cach do SAI va mot cach do DUNG cho cung mot kernel
#include <cstdio>
#include <ctime>
#include "cuda_check.h"

__global__ void vec_add(const float* a, const float* b, float* c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) c[i] = a[i] + b[i];
}

int main() {
    const int n = 1 << 24, block = 256, grid = (n + block - 1) / block;
    const size_t bytes = (size_t)n * sizeof(float);
    float *d_a, *d_b, *d_c;
    CUDA_CHECK(cudaMalloc((void**)&d_a, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_b, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_c, bytes));
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);               // khoi dong
    CUDA_CHECK(cudaDeviceSynchronize());

    // SAI 1: clock() la thoi gian CPU cua tien trinh, va khong cho GPU
    clock_t c0 = clock();
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);
    clock_t c1 = clock();
    printf("SAI 1 clock()            : %.3f ms\n", 1e3 * (c1 - c0) / CLOCKS_PER_SEC);
    CUDA_CHECK(cudaDeviceSynchronize());

    // SAI 2: event dung, nhung doc ket qua khi GPU chua di toi moc stop
    cudaEvent_t start, stop;
    CUDA_CHECK(cudaEventCreate(&start));
    CUDA_CHECK(cudaEventCreate(&stop));
    CUDA_CHECK(cudaEventRecord(start));
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);
    CUDA_CHECK(cudaEventRecord(stop));
    float ms = 0;
    cudaError_t e = cudaEventElapsedTime(&ms, start, stop);   // thieu cudaEventSynchronize(stop)
    printf("SAI 2 thieu sync         : %s\n", cudaGetErrorString(e));
    CUDA_CHECK(cudaDeviceSynchronize());

    // DUNG: event + cudaEventSynchronize(stop)
    CUDA_CHECK(cudaEventRecord(start));
    vec_add<<<grid, block>>>(d_a, d_b, d_c, n);
    CUDA_CHECK_LAUNCH();
    CUDA_CHECK(cudaEventRecord(stop));
    CUDA_CHECK(cudaEventSynchronize(stop));
    CUDA_CHECK(cudaEventElapsedTime(&ms, start, stop));
    printf("DUNG event + sync        : %.3f ms -> %.1f GB/s\n", ms, 3.0 * bytes / (ms * 1e-3) / 1e9);

    CUDA_CHECK(cudaEventDestroy(start)); CUDA_CHECK(cudaEventDestroy(stop));
    CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b)); CUDA_CHECK(cudaFree(d_c));
    return 0;
}
```

Trạng thái kiểm code: **chưa biên dịch bằng nvcc**; đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall` với header giả.

**Gợi ý.** Kernel trả về ngay khi được xếp hàng. `clock()` đếm thời gian CPU mà tiến trình dùng, không phải thời gian trôi qua. `cudaEventElapsedTime` cần cả hai mốc đã xong.

**Lời giải.**

(a) 201.326.592 B / 0,012 ms ≈ 16.777 GB/s, gấp khoảng 37 lần trần 448 GB/s, nên chắc chắn đo sai. Hai lý do cộng lại: kernel bất đồng bộ, nên `c1` được ghi khi kernel có thể chưa bắt đầu; và `clock()` chỉ đếm thời gian CPU gửi lệnh.

(b) Khi CPU chờ GPU bằng cách ngủ, tiến trình không dùng CPU, nên `clock()` không tăng. `b9_clock.c` giả lập đúng điều đó trên CPU: ngủ 200 ms thì `clock()` báo 0,1 ms, đồng hồ tường báo 200 ms; quay vòng chờ thì hai đồng hồ gần bằng nhau. CPU ngủ hay quay khi đồng bộ là do driver chọn, nên đừng dựa vào `clock()`; dùng `cudaEvent` hoặc đồng hồ tường (`std::chrono`) sau khi đồng bộ.

(c) Thường là `device not ready` (mã `cudaErrorNotReady`): CPU hỏi lúc GPU chưa đi tới mốc `stop`, và `ms` giữ nguyên giá trị cũ. Kernel này chạy khoảng nửa mili giây, dài hơn hẳn thời gian gửi lệnh, nên gần như luôn gặp. Thiếu `CUDA_CHECK` ở đây là cố ý để thấy mã lỗi; trong code thật, dòng này sẽ làm chương trình dừng.

(d) Không dưới 201.326.592 / 448 × 10⁹ ≈ 0,449 ms. Nếu in 0,56 ms thì đạt ≈ 359,5 GB/s, khoảng 80% lý thuyết, hợp lý.

```c
// b9_clock.c - clock() do thoi gian CPU cua tien trinh, khong phai thoi gian thuc
// Gia lap "CPU ngoi cho GPU": nanosleep 200 ms (CPU ngu), roi mot vong lap ban 200 ms (CPU quay)
#include <stdio.h>
#include <time.h>

static double tuong(void) {                      // dong ho tuong (wall clock)
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

int main(void) {
    struct timespec ngu = {0, 200 * 1000 * 1000};

    clock_t c0 = clock(); double w0 = tuong();
    nanosleep(&ngu, NULL);                       // nhu cudaDeviceSynchronize khi CPU duoc cho ngu
    clock_t c1 = clock(); double w1 = tuong();
    printf("cho kieu ngu : clock() %7.1f ms | dong ho tuong %7.1f ms\n",
           1e3 * (c1 - c0) / CLOCKS_PER_SEC, 1e3 * (w1 - w0));

    c0 = clock(); w0 = tuong();
    while (tuong() - w0 < 0.2) { }               // nhu khi CPU quay vong cho GPU
    c1 = clock(); w1 = tuong();
    printf("cho kieu quay: clock() %7.1f ms | dong ho tuong %7.1f ms\n",
           1e3 * (c1 - c0) / CLOCKS_PER_SEC, 1e3 * (w1 - w0));

    // so "bang thong" suy ra tu mot so do sai: vec_add n = 2^24, 201.326.592 byte
    const double byte = 3.0 * (1 << 24) * 4;
    const double ms[] = {0.012, 0.56};
    for (int k = 0; k < 2; k++)
        printf("do duoc %.3f ms -> %8.1f GB/s %s\n", ms[k], byte / (ms[k] * 1e-3) / 1e9,
               byte / (ms[k] * 1e-3) > 448e9 ? "(vuot 448 GB/s: chac chan do sai)" : "(hop ly)");
    return 0;
}
```

Kết quả (đã chạy trên sandbox; hai dòng đầu dao động vài ms giữa các lần chạy):

```text
cho kieu ngu : clock()     0.1 ms | dong ho tuong   200.3 ms
cho kieu quay: clock()   200.0 ms | dong ho tuong   200.0 ms
do duoc 0.012 ms ->  16777.2 GB/s (vuot 448 GB/s: chac chan do sai)
do duoc 0.560 ms ->    359.5 GB/s (hop ly)
```

**Khác CPU ở đâu:** trên CPU, hàm chạy xong mới trả về, nên bấm giờ trước và sau là đủ, và với code một luồng chạy liên tục thì `clock()` gần bằng đồng hồ tường. Với GPU có hai đồng hồ chạy song song, và CPU thường ngồi chờ, nên phải đo bằng mốc trên chính GPU (`cudaEvent`).

### Bài 10 (Khó) — Dùng stream để chồng copy với tính toán

Dùng số của Bài giảng 2, mục 8: cộng vector n = 2²⁴, pinned 6,3 GB/s, H2D 21,3 ms, kernel 0,45 ms, D2H 10,7 ms. Trường hợp thứ hai: kernel nặng (tham số `iters` lớn), giả định 20 ms. Chia dữ liệu thành K phần, mỗi phần một stream. (a) Dùng mô phỏng `b10_stream.c`, tính tổng thời gian với K = 1, 2, 4, 8, 16 khi GPU có 2 bộ chép (`asyncEngineCount` = 2). Kiểm kết quả bằng công thức. (b) Nếu chỉ có 1 bộ chép, so hai cách gửi lệnh: theo từng stream (H2D, kernel, D2H của phần 0, rồi phần 1...) và theo từng khâu (mọi H2D, rồi mọi kernel, rồi mọi D2H). Vì sao khác nhau? (c) Đoạn code `b10_stream_bug.cu` có hai lỗi làm mất hoàn toàn chồng chéo, và một lỗi thứ ba làm sai kết quả với một số n. Tìm và sửa.

**Gợi ý.** Dây chuyền ba khâu có trần dưới là khâu dài nhất; khi chia K phần, tổng thời gian ≈ khâu dài nhất + (tổng hai khâu kia) / K. Mỗi bộ chép làm việc theo đúng thứ tự lệnh được gửi tới nó. Ba điều kiện chồng chéo nằm ở Bài giảng 2, mục 8.

**Lời giải.**

(a) Cộng vector: K = 4 mất 24,09 ms (Bài giảng 2 tính xấp xỉ 24 ms); công thức cho 21,3 + (0,45 + 10,7) / 4 = 24,09 ms. K = 16 còn 22,00 ms, tiến dần về khâu dài nhất 21,3 ms, tức thời gian giảm tối đa khoảng 34% so với tuần tự (32,45 ms). Kernel nặng: tuần tự 52,0 ms; K = 4 mất 21,3 + (20 + 10,7) / 4 = 28,98 ms; K = 16 mất 23,22 ms. Kernel càng nặng ngang phần chép thì stream càng lợi.

(b) Một bộ chép, gửi theo từng stream: không lợi gì ở mọi K (32,45 và 52,00 ms). Trong hàng của bộ chép, D2H của phần s đứng trước H2D của phần s + 1, mà D2H phần s phải chờ kernel phần s xong, nên bộ chép đứng chờ đúng lúc kernel chạy. Gửi theo từng khâu: các H2D chạy liền nhau trong khi kernel chạy chồng lên, kernel nặng còn 32,0 ms = 21,3 + 10,7, tức bộ chép bận liên tục, thời gian giảm 38%. Cộng vector chỉ còn 32,0 ms vì gần như toàn bộ là copy, và hai chiều copy phải xếp hàng. Chương trình `s8_streams.cu` in `asyncEngineCount` của máy bạn; đây là mô hình, hãy xem dòng thời gian thật bằng Nsight Systems.

Mô hình bỏ qua chi phí vài micro giây mỗi lần gọi lệnh. K quá lớn thì chi phí này cộng dồn, và mỗi phần quá nhỏ để kernel có đủ block lấp 30 SM, nên 4–8 stream thường đủ.

```c
// b10_stream.c - mo phong dong thoi gian K stream: H2D -> kernel -> D2H cho moi phan
// Mo hinh: moi "may" (bo chep H2D, bo chep D2H, SM) lam viec theo dung thu tu lenh duoc gui;
// trong mot stream, khau sau chi bat dau khi khau truoc xong. Khong tinh chi phi goi lenh.
#include <stdio.h>

static double maxd(double a, double b) { return a > b ? a : b; }

// engines = 2: chep len va chep ve co bo chep rieng; engines = 1: dung chung mot bo chep
// thu_tu = 0: gui theo tung stream (H2D s, K s, D2H s, roi s+1...) nhu s8_streams.cu
// thu_tu = 1: gui theo tung khau (moi H2D, roi moi K, roi moi D2H)
static double mo_phong(double A, double C, double B, int K, int engines, int thu_tu) {
    double h = A / K, c = C / K, d = B / K;
    double ranh_len = 0, ranh_ve = 0, ranh_sm = 0;
    double xong_len[64], xong_k[64], ket = 0;
    if (thu_tu == 0) {
        for (int s = 0; s < K; s++) {
            xong_len[s] = ranh_len + h; ranh_len = xong_len[s];
            if (engines == 1) ranh_ve = ranh_len;
            xong_k[s] = maxd(ranh_sm, xong_len[s]) + c; ranh_sm = xong_k[s];
            double bd = maxd(engines == 1 ? ranh_len : ranh_ve, xong_k[s]);
            ranh_ve = bd + d; if (engines == 1) ranh_len = ranh_ve;
            ket = maxd(ket, ranh_ve);
        }
    } else {
        for (int s = 0; s < K; s++) { xong_len[s] = ranh_len + h; ranh_len = xong_len[s]; }
        if (engines == 1) ranh_ve = ranh_len;
        for (int s = 0; s < K; s++) { xong_k[s] = maxd(ranh_sm, xong_len[s]) + c; ranh_sm = xong_k[s]; }
        for (int s = 0; s < K; s++) { ranh_ve = maxd(ranh_ve, xong_k[s]) + d; ket = ranh_ve; }
    }
    return ket;
}

int main(void) {
    struct { const char *ten; double A, C, B; } ca[] = {
        {"cong vector n=2^24 (Bai giang 2 muc 8)", 21.3, 0.45, 10.7},
        {"kernel nang, iters lon (gia dinh 20 ms)", 21.3, 20.0, 10.7},
    };
    int Ks[] = {1, 2, 4, 8, 16};
    for (int t = 0; t < 2; t++) {
        printf("%s: H2D %.1f + kernel %.2f + D2H %.1f = %.2f ms tuan tu\n",
               ca[t].ten, ca[t].A, ca[t].C, ca[t].B, ca[t].A + ca[t].C + ca[t].B);
        for (int k = 0; k < 5; k++) {
            int K = Ks[k];
            printf("  K=%2d | 2 bo chep: %6.2f ms | 1 bo chep, gui theo stream: %6.2f ms,"
                   " gui theo khau: %6.2f ms\n", K,
                   mo_phong(ca[t].A, ca[t].C, ca[t].B, K, 2, 0),
                   mo_phong(ca[t].A, ca[t].C, ca[t].B, K, 1, 0),
                   mo_phong(ca[t].A, ca[t].C, ca[t].B, K, 1, 1));
        }
    }
    return 0;
}
```

Kết quả (đã chạy):

```text
cong vector n=2^24 (Bai giang 2 muc 8): H2D 21.3 + kernel 0.45 + D2H 10.7 = 32.45 ms tuan tu
  K= 1 | 2 bo chep:  32.45 ms | 1 bo chep, gui theo stream:  32.45 ms, gui theo khau:  32.45 ms
  K= 2 | 2 bo chep:  26.88 ms | 1 bo chep, gui theo stream:  32.45 ms, gui theo khau:  32.00 ms
  K= 4 | 2 bo chep:  24.09 ms | 1 bo chep, gui theo stream:  32.45 ms, gui theo khau:  32.00 ms
  K= 8 | 2 bo chep:  22.69 ms | 1 bo chep, gui theo stream:  32.45 ms, gui theo khau:  32.00 ms
  K=16 | 2 bo chep:  22.00 ms | 1 bo chep, gui theo stream:  32.45 ms, gui theo khau:  32.00 ms
kernel nang, iters lon (gia dinh 20 ms): H2D 21.3 + kernel 20.00 + D2H 10.7 = 52.00 ms tuan tu
  K= 1 | 2 bo chep:  52.00 ms | 1 bo chep, gui theo stream:  52.00 ms, gui theo khau:  52.00 ms
  K= 2 | 2 bo chep:  36.65 ms | 1 bo chep, gui theo stream:  52.00 ms, gui theo khau:  36.65 ms
  K= 4 | 2 bo chep:  28.98 ms | 1 bo chep, gui theo stream:  52.00 ms, gui theo khau:  32.00 ms
  K= 8 | 2 bo chep:  25.14 ms | 1 bo chep, gui theo stream:  52.00 ms, gui theo khau:  32.00 ms
  K=16 | 2 bo chep:  23.22 ms | 1 bo chep, gui theo stream:  52.00 ms, gui theo khau:  32.00 ms
```

(c) Đoạn code có lỗi:

```cpp
// b10_stream_bug.cu - doan vong lap stream co 2 loi lam mat chong cheo (chi phan lien quan)
#include "cuda_check.h"
__global__ void work(const float* a, const float* b, float* c, int n, int iters) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) { float v = a[i]; for (int k = 0; k < iters; k++) v = v * 0.999f + b[i]; c[i] = v; }
}
void chay(int n, int iters) {
    const int K = 4, chunk = n / K, block = 256, cgrid = (chunk + block - 1) / block;
    const size_t cbytes = (size_t)chunk * sizeof(float), bytes = (size_t)n * sizeof(float);
    float* h_a = (float*)malloc(bytes);                         // loi A
    float* h_b = (float*)malloc(bytes);
    float* h_c = (float*)malloc(bytes);
    float *d_a, *d_b, *d_c;
    CUDA_CHECK(cudaMalloc((void**)&d_a, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_b, bytes));
    CUDA_CHECK(cudaMalloc((void**)&d_c, bytes));
    cudaStream_t st[K];
    for (int s = 0; s < K; s++) CUDA_CHECK(cudaStreamCreate(&st[s]));
    for (int s = 0; s < K; s++) {
        size_t off = (size_t)s * chunk;
        CUDA_CHECK(cudaMemcpyAsync(d_a + off, h_a + off, cbytes, cudaMemcpyHostToDevice, st[s]));
        CUDA_CHECK(cudaMemcpyAsync(d_b + off, h_b + off, cbytes, cudaMemcpyHostToDevice, st[s]));
        work<<<cgrid, block>>>(d_a + off, d_b + off, d_c + off, chunk, iters);   // loi B
        CUDA_CHECK_LAUNCH();
        CUDA_CHECK(cudaMemcpyAsync(h_c + off, d_c + off, cbytes, cudaMemcpyDeviceToHost, st[s]));
    }
    CUDA_CHECK(cudaDeviceSynchronize());
    for (int s = 0; s < K; s++) CUDA_CHECK(cudaStreamDestroy(st[s]));
    CUDA_CHECK(cudaFree(d_a)); CUDA_CHECK(cudaFree(d_b)); CUDA_CHECK(cudaFree(d_c));
    free(h_a); free(h_b); free(h_c);
}
```

Trạng thái kiểm code: **chưa biên dịch bằng nvcc**; đã qua `clang++ -x cuda --cuda-host-only -fsyntax-only -Wall` với header giả.

Lỗi A: host cấp bằng `malloc` (pageable), nên `cudaMemcpyAsync` có thể đồng bộ với host và không chồng được. Sửa: `cudaMallocHost` cho ba mảng, giải phóng bằng `cudaFreeHost`. Lỗi B: kernel gọi không kèm stream, nên chạy trên stream mặc định kiểu cũ, vốn đồng bộ ngầm với mọi stream khác: mỗi kernel chờ mọi copy trước nó xong và chặn mọi copy sau nó. Sửa: `work<<<cgrid, block, 0, st[s]>>>(...)`. Lỗi thứ ba: `chunk = n / K` làm tròn xuống, nên khi n không chia hết cho 4, n % 4 phần tử cuối không được chép và tính. Sửa: cho phần cuối nhận thêm `n - K * chunk` phần tử, hoặc tính chunk làm tròn lên và cắt phần cuối.

**Khác CPU ở đâu:** trên CPU, muốn hai việc chạy cùng lúc bạn tạo hai luồng, và hệ điều hành lo phần còn lại. Trên GPU, một luồng CPU xếp lệnh vào các hàng đợi, phần cứng (bộ chép và SM) chạy song song, và cả thứ tự gửi lệnh lẫn số bộ chép đều quyết định có chồng được hay không.

### Bài 11 (Khó) — Occupancy và định luật Little cho một kernel copy

Kernel copy grid-stride, block 256, đủ block cho cả 30 SM. Tuỳ cách viết, compiler báo 32, 64 hoặc 128 thanh ghi mỗi luồng. (a) Với mỗi mức, tính số warp sống mỗi SM và occupancy (bỏ qua làm tròn cấp phát thanh ghi). (b) Với độ trễ giả định 500 ns, ước lượng trần băng thông cho ba cách đọc: mỗi luồng 1 float rồi chờ; 2 float độc lập rồi chờ (unroll 2); 1 float4 rồi chờ. (c) Rút ra quy tắc chọn khi occupancy thấp.

**Gợi ý.** Số block vừa một SM = 65.536 / (thanh ghi mỗi luồng × 256), bị chặn ở 1.536 luồng. Byte đang bay = 30 × số luồng mỗi SM × byte mỗi luồng đang chờ; trần = byte đang bay / 500 ns, không quá 448 GB/s (Bài 3).

**Lời giải.**

(a) 32 thanh ghi: 8 block, bị chặn ở 48 warp, occupancy 100%. 64 thanh ghi: 4 block = 32 warp, 67%. 128 thanh ghi: 2 block = 16 warp, 33%. Khớp Bài giảng 1, mục 5.

(b) 100% occupancy, đọc float: 180 KB đang bay → khoảng 369 GB/s (82%); unroll 2 hoặc float4 thì chạm trần. 67%: float chỉ còn khoảng 246 GB/s (55%), nhưng unroll 2 (240 KB) hoặc float4 (480 KB) vẫn chạm trần. 33%: float khoảng 123 GB/s (27%), unroll 2 khoảng 246 GB/s (55%), float4 (240 KB) vẫn chạm trần.

(c) Occupancy thấp không tự động là chậm: điều cần là đủ khoảng 219 KB đang bay. Thiếu warp thì bù bằng nhiều byte mỗi luồng (float4, nhiều lệnh đọc độc lập trước khi dùng). Đây là lý do "occupancy 100% không phải mục tiêu" ở phần Hiểu lầm của Bài giảng 1. Các con số là cận trên; Lab 1 kỳ vọng kernel copy thật đạt khoảng 340–400 GB/s.

```c
// b11_occ.c - occupancy theo thanh ghi + dinh luat Little -> tran bang thong uoc luong cua kernel copy
// So lieu RTX 5060: 65.536 thanh ghi/SM, toi da 1.536 luong (48 warp)/SM, 30 SM, 448 GB/s.
// Do tre DRAM 500 ns la GIA DINH (nhu Bai giang 1 muc 5). Bo qua lam tron cap phat thanh ghi.
#include <stdio.h>

int main(void) {
    const int REGS = 65536, MAXT = 1536, SM = 30, BLOCK = 256;
    const double BW = 448e9, L = 500e-9;
    const int regs[] = {32, 64, 128};
    const int byte_doc[] = {4, 16};               // float hoac float4 moi luong, moi lan cho
    for (int r = 0; r < 3; r++) {
        int blocks = REGS / (regs[r] * BLOCK);
        int threads = blocks * BLOCK; if (threads > MAXT) threads = MAXT;
        for (int b = 0; b < 2; b++) {
            for (int dl = 1; dl <= 2 - b; dl++) { // dl = so lenh doc doc lap moi luong truoc khi cho
                double bay = (double)SM * threads * byte_doc[b] * dl;   // byte dang bay ca GPU
                double bw = bay / L; if (bw > BW) bw = BW;
                printf("%3d thanh ghi: %d warp/SM (%3.0f%%) | %-6s x %d lenh/luong | %4.0f KB dang bay"
                       " -> tran ~%5.1f GB/s (%3.0f%%)\n",
                       regs[r], threads / 32, 100.0 * threads / MAXT, b ? "float4" : "float", dl,
                       bay / 1024, bw / 1e9, 100 * bw / BW);
            }
        }
    }
    return 0;
}
```

Kết quả (đã chạy):

```text
 32 thanh ghi: 48 warp/SM (100%) | float  x 1 lenh/luong |  180 KB dang bay -> tran ~368.6 GB/s ( 82%)
 32 thanh ghi: 48 warp/SM (100%) | float  x 2 lenh/luong |  360 KB dang bay -> tran ~448.0 GB/s (100%)
 32 thanh ghi: 48 warp/SM (100%) | float4 x 1 lenh/luong |  720 KB dang bay -> tran ~448.0 GB/s (100%)
 64 thanh ghi: 32 warp/SM ( 67%) | float  x 1 lenh/luong |  120 KB dang bay -> tran ~245.8 GB/s ( 55%)
 64 thanh ghi: 32 warp/SM ( 67%) | float  x 2 lenh/luong |  240 KB dang bay -> tran ~448.0 GB/s (100%)
 64 thanh ghi: 32 warp/SM ( 67%) | float4 x 1 lenh/luong |  480 KB dang bay -> tran ~448.0 GB/s (100%)
128 thanh ghi: 16 warp/SM ( 33%) | float  x 1 lenh/luong |   60 KB dang bay -> tran ~122.9 GB/s ( 27%)
128 thanh ghi: 16 warp/SM ( 33%) | float  x 2 lenh/luong |  120 KB dang bay -> tran ~245.8 GB/s ( 55%)
128 thanh ghi: 16 warp/SM ( 33%) | float4 x 1 lenh/luong |  240 KB dang bay -> tran ~448.0 GB/s (100%)
```

**Khác CPU ở đâu:** trên CPU, số luồng phần cứng cố định (12 trên 4600G), và biến cục bộ dùng nhiều thanh ghi không làm mất luồng nào. Trên GPU, mỗi thanh ghi thêm cho một luồng là bớt chỗ cho luồng khác, nên cách viết kernel quyết định bao nhiêu warp cùng sống để che độ trễ.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Kết quả đúng gần hết mảng, sai vài chục đến vài trăm phần tử cuối; với n là lũy thừa của 2 thì đúng | `grid = n / block` làm tròn xuống, block cuối bị thiếu | `grid = (n + block - 1) / block`; luôn thử với n lẻ như 1.000 hoặc 2²⁰ + 1 (Bài 1) |
| Báo "an illegal memory access was encountered" ở một lời gọi sau kernel, hoặc dữ liệu cạnh mảng bị hỏng | Thiếu `if (i < n)`: luồng thừa đọc, ghi quá cuối mảng | Thêm kiểm biên; chạy `compute-sanitizer ./chuong_trinh` để biết đúng dòng ghi ra ngoài (Bài 8) |
| Ảnh ra bị xáo trộn hoặc lệch, kernel chậm bất thường, nhưng phép cộng hai ảnh vẫn ra đúng | Viết nhầm `idx = col * rows + row`, hoặc lấy x làm hàng | `idx = row * cols + col`, x là cột, kiểm `row < rows && col < cols` (Bài 2) |
| Mọi phần tử đều sai, không có thông báo lỗi nào | Chép ngược chiều (đích, nguồn đảo chỗ), hoặc chép kết quả về trước khi gọi kernel; `cudaMalloc` không xoá về 0 nên đọc phải rác | Nhớ `cudaMemcpy(đích, nguồn, byte, chiều)`; thứ tự H2D, kernel, D2H; tiền tố `h_`/`d_` (Bài 8) |
| Kernel không chạy, `cudaGetLastError` báo "invalid configuration argument" | Block lớn hơn 1.024 luồng | Chọn 128–512 luồng, bội của 32; kiểm bằng `CUDA_CHECK_LAUNCH()` ngay sau `<<<...>>>` |
| "no kernel image is available for execution on the device" | Biên dịch thiếu `-arch=sm_120`, hoặc toolkit cũ hơn 12.8 | `nvcc -arch=sm_120`, CUDA Toolkit 12.8 trở lên; kiểm bằng `nvcc --version` |
| Thời gian kernel cỡ micro giây, băng thông suy ra vượt 448 GB/s | Bấm đồng hồ CPU quanh `<<<...>>>` mà không đồng bộ; kernel trả về ngay khi được xếp hàng | Dùng `cudaEvent`, hoặc `cudaDeviceSynchronize()` trước lần bấm giờ thứ hai; số vượt trần vật lý là đo sai (Bài 9) |
| `clock()` báo gần 0 dù chương trình chạy lâu | `clock()` đếm thời gian CPU của tiến trình; khi CPU ngủ chờ GPU nó không tăng | Dùng đồng hồ tường (`std::chrono`, `clock_gettime`) sau khi đồng bộ, hoặc `cudaEvent` (Bài 9) |
| `cudaEventElapsedTime` trả về "device not ready" | Đọc thời gian khi GPU chưa đi tới mốc `stop` | Gọi `cudaEventSynchronize(stop)` trước; bọc bằng `CUDA_CHECK` để không bỏ sót lỗi |
| H2D, D2H thấp hơn hẳn số pinned của Lab 1, có khi chỉ bằng một nửa | Host cấp bằng `malloc` (pageable), driver phải chép thêm qua vùng đệm | `cudaMallocHost` cho vùng đệm trao đổi, trả bằng `cudaFreeHost`; không pin mọi mảng (Bài 7) |
| Dùng nhiều stream mà tổng thời gian không giảm | Host pageable; kernel gọi không kèm stream nên rơi vào stream mặc định đồng bộ ngầm; GPU chỉ 1 bộ chép và lệnh gửi theo từng stream | Pinned, `<<<grid, block, 0, st[s]>>>`, đọc `asyncEngineCount`, thử gửi theo từng khâu, xem dòng thời gian bằng Nsight Systems (Bài 10) |
| Kernel copy chỉ đạt vài phần trăm hoặc vài chục phần trăm của 448 GB/s | Quá ít byte đang bay: quá ít block, mỗi luồng đọc một float rồi chờ, hoặc quá nhiều thanh ghi mỗi luồng | Đủ block cho 30 SM, đọc float4 hoặc nhiều lệnh đọc độc lập mỗi luồng; cần khoảng 219 KB đang bay (Bài 3, 11) |

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm: Câu 1–5 bám Bài giảng 1 (kiến trúc CPU và GPU), Câu 6–11 bám Bài giảng 2 và hai lab, Câu 12 nối về mục 8 của Bài giảng 1 và lộ trình AI. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu hỏi "vì sao" chứ không lặp bài tính ở mục Bài tập. Mỗi đáp án đều chỉ ra GPU khác CPU ở chỗ nào. Mọi con số lấy từ hai bài giảng và hai lab của tuần.

### Câu 1. "CPU tối ưu độ trễ, GPU tối ưu thông lượng" nghĩa là gì? Vì sao một luồng GPU chậm hơn một luồng CPU mà GPU vẫn thắng ở việc lớn?

**Đáp án mẫu.** Độ trễ là thời gian để xong một việc. Thông lượng là số việc xong mỗi giây. CPU dồn diện tích chip vào cache lớn, dự đoán rẽ nhánh và thực thi ngoài thứ tự, để một luồng chạy xong nhanh nhất ở 4,2 GHz. GPU bỏ gần hết các bộ phận đó và dùng diện tích cho 3.840 CUDA core đơn giản chạy 2,50 GHz. Mỗi luồng GPU vì thế chậm hơn, nhưng 46.080 luồng sống cùng lúc cho tổng lượng việc lớn hơn nhiều, như đội xe buýt so với xe máy. Hệ quả: việc tuần tự, nhiều if, ít dữ liệu thì để CPU; việc có hàng chục nghìn phần tử giống nhau mới đáng đưa lên GPU.

### Câu 2. Vì sao GPU cần hàng nghìn luồng mới chạy nhanh, trong khi CPU chỉ cần 12?

**Đáp án mẫu.** Mỗi lần đọc DRAM mất vài trăm nano giây. Theo định luật Little, muốn đạt băng thông cao thì phải có nhiều yêu cầu đọc đang trên đường đi cùng lúc. CPU che độ trễ bằng cache lớn (khoảng 971 KB mỗi luồng) và bộ prefetch phần cứng tự đọc trước. GPU chỉ có khoảng 256 B bộ nhớ nhanh mỗi luồng, nên nó che độ trễ bằng cách khác: khi một warp chờ bộ nhớ, bộ lập lịch chuyển sang warp khác đã đủ dữ liệu. Việc chuyển này gần như miễn phí, vì thanh ghi của mọi warp nằm sẵn trong SM; CPU đổi luồng thì phải cất trạng thái ra bộ nhớ. Ít luồng thì không có warp nào để chuyển sang, và GPU ngồi chờ.

### Câu 3. SIMT của GPU khác SIMD (AVX2) của CPU ở đâu, nếu cả hai đều là "một lệnh, nhiều dữ liệu"?

**Đáp án mẫu.** Phần cứng hai bên giống nhau ở chỗ một lệnh chạy cho nhiều làn dữ liệu. Khác nhau ở chỗ ai phải gom dữ liệu. Với AVX2, bạn hoặc compiler tự xếp 8 số float vào thanh ghi 256 bit, tự viết vòng `i += 8` và tự làm mặt nạ khi có if: độ rộng SIMD hiện ra trong code. Với SIMT, bạn viết code vô hướng cho một luồng xử lý một phần tử; phần cứng tự gom 32 luồng liền nhau thành một warp và tự làm mặt nạ khi rẽ nhánh. Vì vậy kernel CUDA trông như C bình thường, còn cái giá phải trả là warp divergence (Câu 4).

### Câu 4. Warp divergence là gì? Có phải cứ có if trong kernel là chậm không?

**Đáp án mẫu.** Warp divergence xảy ra khi các luồng trong cùng một warp đi hai nhánh khác nhau. Warp chỉ chạy một lệnh mỗi lúc, nên nó chạy nhánh này trong khi các luồng của nhánh kia nghỉ, rồi đổi lại; tổng thời gian là cộng hai nhánh. Nếu cả 32 luồng đi chung một nhánh thì không mất gì, ví dụ `if (i < n)` chỉ chặn vài luồng ở warp cuối, hoặc điều kiện theo `i / 32`. CPU không có kiểu chậm này: mỗi lõi có một dòng lệnh riêng, và cái giá của if là đoán sai nhánh rồi bỏ việc đã làm. Cách sửa vì thế cũng khác: trên GPU, bạn sắp dữ liệu hoặc điều kiện để cả warp đi cùng một hướng.

### Câu 5. Occupancy là gì, và vì sao số thanh ghi mỗi luồng quyết định nó? Vì sao con số cần nhớ trên RTX 5060 là 40?

**Đáp án mẫu.** Occupancy là số warp đang sống trên một SM chia cho số tối đa, mà trên compute capability 12.0 (sm\_120) là 48 warp = 1.536 luồng. Mỗi SM có 64K thanh ghi 32 bit chia cho mọi luồng đang sống: 65.536 / 1.536 ≈ 42,7 thanh ghi mỗi luồng. Phần cứng cấp thanh ghi theo bội của 8 nên con số làm tròn xuống thành 40; kernel dùng hơn 40 thanh ghi mỗi luồng thì không đạt đủ 48 warp. CPU không có ràng buộc này: thêm biến cục bộ chỉ làm compiler đẩy vài giá trị ra stack trong cache, số luồng phần cứng không đổi. Nhưng occupancy 100% không phải mục tiêu tự thân: kernel nhân ma trận tốt thường chạy occupancy thấp và giữ nhiều dữ liệu trong thanh ghi.

### Câu 6. Vì sao kernel CUDA phải viết cho một phần tử, và vì sao số luồng mỗi block nên là bội của 32?

**Đáp án mẫu.** Trên CPU, một luồng chạy vòng for, tự tăng `i` và tự dừng ở `n`. Trên GPU, vòng for biến mất: mọi luồng chạy cùng một thân hàm, và thứ duy nhất phân biệt chúng là chỉ số tính từ `blockIdx`, `blockDim`, `threadIdx`. Vì số luồng luôn là bội của block, gần như luôn có luồng thừa, nên phải tự viết `if (i < n)`. Phần cứng luôn chia block thành các warp 32 luồng, nên block không chia hết cho 32 sẽ có warp cuối thiếu luồng, và các làn trống đó vẫn chiếm chỗ. Chọn 128, 256 hay 512 luồng mỗi block và đủ block cho cả 30 SM là thói quen đúng.

### Câu 7. Vì sao host và device có bộ nhớ riêng lại làm thay đổi cách viết chương trình?

**Đáp án mẫu.** Trên CPU chỉ có một không gian nhớ: con trỏ nào từ `malloc` cũng dùng được ở mọi hàm. Với GPU rời, VRAM là bộ nhớ riêng; CPU chỉ đọc được bộ nhớ host, kernel chỉ đọc được bộ nhớ device, trừ các kiểu bộ nhớ ánh xạ đặc biệt. Dữ liệu phải chở qua PCIe 3.0 x8, trần khoảng 7,88 GB/s, chậm hơn VRAM 448 GB/s khoảng 57 lần. Vì `h_x` và `d_x` cùng kiểu `float*`, compiler không báo khi bạn dùng nhầm, nên phải tự theo dõi bằng tiền tố `h_`/`d_`. Quy tắc thiết kế rút ra: cấp phát và copy lên một lần, tính nhiều lần trên GPU, chỉ copy kết quả về, giống cách PyTorch giữ trọng số trên GPU suốt quá trình train.

### Câu 8. Kernel chạy bất đồng bộ nghĩa là gì? Đo thời gian kernel thế nào cho đúng?

**Đáp án mẫu.** Trên CPU, gọi hàm thì hàm chạy xong mới trả về. Gọi kernel thì chỉ là xếp lệnh vào hàng đợi của GPU; CPU đi tiếp ngay khi kernel có thể chưa bắt đầu. Bấm đồng hồ CPU quanh `<<<...>>>` vì thế chỉ đo thời gian gửi lệnh, cỡ micro giây, và băng thông suy ra có thể vượt trần vật lý. Cách đúng là dùng `cudaEventRecord` để GPU tự ghi mốc giờ trong hàng đợi, rồi `cudaEventSynchronize` và `cudaEventElapsedTime`; hoặc gọi `cudaDeviceSynchronize()` trước mỗi lần bấm giờ CPU. Cũng vì bất đồng bộ mà lỗi trong kernel báo muộn, ở một lời gọi sau đó, nên PyTorch có `CUDA_LAUNCH_BLOCKING=1` và `torch.cuda.synchronize()`.

### Câu 9. Vì sao copy từ pinned memory nhanh hơn từ bộ nhớ `malloc` thường? Vì sao không nên cấp mọi mảng bằng `cudaMallocHost`?

**Đáp án mẫu.** Bộ nhớ `malloc` là pageable: hệ điều hành được dời trang hoặc đẩy ra đĩa bất cứ lúc nào. CPU không bận tâm, vì nó đọc qua bảng trang. Bộ chép DMA của GPU thì đọc thẳng RAM theo địa chỉ vật lý, nên không thể đọc vùng có thể bị dời giữa chừng. Driver phải chép dữ liệu sang một vùng đệm đã khoá rồi mới đẩy qua PCIe, tức hai lần chép. Pinned memory đã khoá sẵn nên GPU đọc thẳng, chỉ một lần chép, và còn là điều kiện để `cudaMemcpyAsync` thật sự bất đồng bộ. Mặt trái: RAM bị khoá thì hệ điều hành và chương trình khác không dùng được, nên chỉ dùng cho vùng đệm trao đổi với GPU.

### Câu 10. Stream giúp chồng copy và tính toán như thế nào? Vì sao stream không phải là một luồng?

**Đáp án mẫu.** Stream là một hàng đợi lệnh có thứ tự: lệnh trong cùng stream chạy lần lượt, lệnh ở các stream khác nhau được phép chạy chồng lên nhau. Chia dữ liệu thành K phần, mỗi phần đi qua copy lên, kernel, copy về trong stream riêng; khi phần này đang tính thì phần kia đang copy. Điều kiện là host dùng pinned memory, dùng stream khác stream mặc định kiểu cũ, và GPU có bộ chép riêng. Lợi tối đa chỉ là giấu khâu ngắn sau khâu dài, nên với 4 stream cộng vector chỉ giảm thời gian khoảng 26% (32,45 ms còn khoảng 24 ms). Khác CPU ở chỗ: trên CPU, song song là nhiều luồng hệ điều hành, mỗi luồng chạy code riêng; trên GPU, một luồng CPU xếp lệnh vào nhiều stream, còn phần cứng GPU (bộ chép và các SM) mới là thứ chạy song song.

### Câu 11. Vì sao cộng vector chạy kernel nhanh hơn CPU nhiều lần mà đưa lên GPU vẫn không đáng, nếu tính cả copy?

**Đáp án mẫu.** Cộng vector làm 1 phép cộng cho 12 byte dữ liệu, rất ít việc trên mỗi byte. Kernel chỉ đọc ghi VRAM 448 GB/s nên nhanh hơn OpenMP trên RAM CPU 51,2 GB/s. Nhưng muốn chạy kernel, a và b phải đi qua PCIe khoảng 7,88 GB/s và c phải đi về. CPU đọc thẳng RAM của nó, không có cây cầu này. Ống PCIe hẹp hơn ống RAM CPU khoảng 6,5 lần, nên dù kernel nhanh vô hạn, GPU tính cả copy vẫn thua ở mọi n; với n nhỏ, chi phí cố định vài micro giây mỗi lần gọi còn lớn hơn cả phép cộng. Cộng vector chỉ đáng làm trên GPU khi dữ liệu đã nằm sẵn ở đó, như activation giữa hai lớp của mạng neural.

### Câu 12. Arithmetic intensity và điểm gãy là gì? Vì sao matmul và attention hợp với GPU, còn decode batch 1 thì lõi GPU rảnh?

**Đáp án mẫu.** Arithmetic intensity là số phép tính trên mỗi byte phải đọc hoặc ghi. Điểm gãy của RTX 5060 là 19,2 TFLOP/s chia 448 GB/s ≈ 43 FLOP/byte: dưới mức đó kernel bị giới hạn bởi bộ nhớ, trên mức đó mới bị giới hạn bởi sức tính. Matmul N × N có I = N/6, nên với N lớn mỗi byte được dùng hàng trăm lần, toàn phép giống nhau và ít rẽ nhánh, đúng loại việc GPU sinh ra để làm. Attention cũng là matmul; FlashAttention nhanh vì cắt Q, K, V thành ô vừa shared memory, nên không phải ghi ma trận T × T ra DRAM. Decode batch 1 thì mỗi trọng số đọc vào chỉ dùng cho 2 phép, I khoảng 4 FLOP/byte với model 4 bit, nên token/giây do băng thông quyết định; quantization và batching là cách kéo I lại gần điểm gãy. Khác CPU: trên CPU, cache lớn tự giữ phần dữ liệu dùng lại; trên GPU, bạn phải tự đưa nó vào shared memory và thanh ghi (tiling, tuần 13).

## Nguồn đọc thêm

Bảy nguồn dưới đây đã được mở ngày 24/10/2026. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào. Không mở được trang GitHub của cuda-samples lần này. Thay vào đó là CUDA Demo Suite, tài liệu chính thức của cùng hai công cụ deviceQuery và bandwidthTest.

- [NVIDIA, CUDA Programming Guide](https://docs.nvidia.com/cuda/cuda-programming-guide/index.html): bản mới chia thành nhiều trang. Đọc ba trang. Trang [1.2 Programming Model](https://docs.nvidia.com/cuda/cuda-programming-guide/01-introduction/programming-model.html): mục 1.2.1 Heterogeneous Systems (host và host memory), 1.2.3.4 Unified Memory ("CPU memory can only be accessed from CPU code, and GPU memory can only be accessed from kernels running on the GPU") và 1.2.2.2 Warps and SIMT. Trang [3.2 Advanced Kernel Programming](https://docs.nvidia.com/cuda/cuda-programming-guide/03-advanced/advanced-kernel-programming.html): mục 3.2.2.1 SIMT Execution Model (warp 32 luồng, SIMD lộ độ rộng cho phần mềm còn SIMT tả hành vi của một luồng, warp chạy từng nhánh khi rẽ khác nhau) và 3.2.2.2 Hardware Multithreading (đổi warp không tốn chi phí, số warp sống phụ thuộc thanh ghi và shared memory). Trang [2.5 Asynchronous Execution](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/asynchronous-execution.html): mục 2.5.2 CUDA Streams (copy bất đồng bộ cần host buffer pinned), 2.5.3.3 Timing Operations in CUDA Streams và 2.5.6 về default stream (Câu 2, 3, 4, 5, 7, 8, 10).
- [NVIDIA, CUDA C++ Best Practices Guide](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html): đọc mục 9.1 Timing (9.1.1 CPU timer phải `cudaDeviceSynchronize()` trước khi bấm và dừng giờ; 9.1.2 event đo trên đồng hồ GPU), mục 10.1 Data Transfer Between Host and Device với khuyến nghị ưu tiên cao "Minimize data transfer between the host and the device", 10.1.1 Pinned Memory ("should not be overused"), 10.1.2 Asynchronous and Overlapping Transfers with Computation (chia việc thành nStreams phần), 10.2.7 Registers và 11.1 Occupancy (Câu 5, 8, 9, 10, 11).
- [NVIDIA, Blackwell Tuning Guide (CUDA 13.4.2)](https://docs.nvidia.com/cuda/archive/13.4.2/blackwell-tuning-guide/index.html): đọc mục 1.4.1.1 Occupancy. Mục này ghi tối đa 48 warp đồng thời mỗi SM với compute capability 12.0, 64K thanh ghi 32 bit mỗi SM, tối đa 255 thanh ghi mỗi luồng, 32 block mỗi SM, shared memory 128 KB mỗi SM và tối đa 99 KB mỗi block. Đây là nguồn của con số 40 thanh ghi ở Câu 5 (Câu 2, 5).
- [NVIDIA, RTX Blackwell GPU Architecture (whitepaper, PDF)](https://images.nvidia.com/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf): đọc mục SM Architecture và Hình 5 "The Blackwell Streaming Multiprocessor (SM)": 128 CUDA core, 4 Tensor Core thế hệ 5, thanh ghi 256 KB, L1/shared 128 KB mỗi SM. Whitepaper mô tả các chip lớn hơn GB206 của RTX 5060, nhưng cùng kiến trúc SM (Câu 1, 2, 12).
- [Mark Harris, An Even Easier Introduction to CUDA (Updated), NVIDIA Technical Blog, 2025](https://developer.nvidia.com/blog/parallelforall/even-easier-introduction-cuda): đọc cả bài, khoảng 20 phút. Bài cộng hai mảng một triệu số, đi từ bản CPU sang một luồng, một block 256 luồng, rồi nhiều block với grid-stride loop, đo bằng `nsys`. Bài dùng Unified Memory thay cho `cudaMemcpy` như tuần này. Chú ý mục Profile it! và lời giải thích vì sao phải `cudaDeviceSynchronize()` trước khi đọc kết quả (Câu 6, 8).
- [Mark Harris, How to Optimize Data Transfers in CUDA C/C++, NVIDIA Technical Blog, 2012](https://developer.nvidia.com/blog/how-optimize-data-transfers-cuda-cc/): đọc mục Minimizing Data Transfers, Pinned Host Memory (GPU không đọc thẳng được pageable memory, driver phải chép qua vùng đệm pinned; laptop của tác giả đo khoảng 5,8 GB/s pinned so với 2,3 GB/s pageable) và Batching Small Transfers. Bài dùng `nvprof`, công cụ đã bị thay bằng Nsight Systems; ý tưởng không đổi (Câu 7, 9, 11).
- [NVIDIA, CUDA Demo Suite](https://docs.nvidia.com/cuda/demo-suite): đọc mục 2.1 deviceQuery (liệt kê thuộc tính GPU) và 2.3 bandwidthTest (đo D2D, H2D, D2H; `--memory=pageable` hoặc `--memory=pinned`, `--mode=quick|range|shmoo`). Chạy bandwidthTest với hai chế độ memory rồi so với bảng của Lab 1 (Câu 7, 9).
