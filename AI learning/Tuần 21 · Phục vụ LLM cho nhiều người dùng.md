# Tuần 21 — Phục vụ LLM cho nhiều người dùng

## Tổng quan tuần 21

Tuần này bạn biến model chạy cho một người (llama-server, mlx_lm.server ở tuần 13) thành một server phục vụ nhiều người cùng lúc, rồi đo xem nó chịu được bao nhiêu. Kết luận cần tự thấy bằng số của mình: decode của LLM bị chặn bởi băng thông bộ nhớ, nên gom nhiều người vào cùng một bước decode gần như miễn phí. Continuous batching và PagedAttention tồn tại để tận dụng điều đó. Nhưng khi số người vượt sức chứa, hàng đợi làm TTFT vọt lên rất nhanh, và chỉ con số p95 ở đúng mức tải đó mới cho bạn biết hệ thống có đạt yêu cầu hay không.

### Mục tiêu đo được

Cuối tuần, bạn làm được:

1. **Đặt tên đúng cho độ trễ.** Đo TTFT (thời gian tới token đầu), TPOT (thời gian mỗi token sau đó), E2E (cả yêu cầu) và thông lượng (token/s, yêu cầu/s) từ một luồng streaming, và nói được người dùng cảm nhận con số nào.
2. **Giải thích vì sao batching gần như miễn phí khi decode.** Tính trần 145 token/s cho một người với Qwen2.5-1.5B bf16 trên RTX 5060, và điểm B ≈ 86 chuỗi mà từ đó decode chuyển sang bị chặn bởi tính toán.
3. **So sánh static và continuous batching** bằng mô phỏng: cùng tải 6 yêu cầu/s, continuous batching cho thông lượng gấp 2,6 lần và p50 E2E 2,2 s thay vì 48 s (số mô phỏng, giả định).
4. **Tính ngân sách KV cache.** 28 KiB mỗi token với Qwen2.5-1.5B, khoảng 125 nghìn token trên 8 GB (ước lượng), và vì sao PagedAttention giảm lãng phí từ 88% xuống khoảng 1%.
5. **Dựng một server có API kiểu OpenAI** (vLLM trong WSL2, hoặc llama-server, Ollama), gọi được bằng streaming, đọc được `/metrics`.
6. **Đo tải đúng cách.** Chạy `tai_thu.py` theo vòng đóng (N người dùng) và vòng mở (λ yêu cầu/s), tìm điểm gãy nơi TTFT p95 vọt lên, và giải thích nó bằng luật Little.
7. **Quy hoạch công suất và chi phí.** Từ bảng đo, chọn `max-num-seqs`, số server cho giờ cao điểm với 30% dư địa, và tính chi phí mỗi triệu token tự host so với API.

### Vì sao tuần này quan trọng

Một tính năng AI trong hệ thống thật hiếm khi chết vì model trả lời sai. Nó thường chết vì lúc 9 giờ sáng 200 nhân viên chăm sóc khách hàng cùng mở màn hình, và mỗi ticket phải chờ 40 giây. Hoặc vì hoá đơn API tháng đầu gấp mười lần dự tính. Hai câu hỏi "chịu được bao nhiêu người" và "mỗi triệu token tốn bao nhiêu" phải trả lời được bằng số trước khi bật tính năng cho người dùng. Cả tuần 23 (gọi model từ Spring Boot) và tuần 26 (dự án) đều dựa trên bảng đo của tuần này.

### Một người dùng khác nhiều người dùng ở đâu

| Vấn đề | Một người (tuần 12–13) | Nhiều người (tuần này) |
| --- | --- | --- |
| Chỉ số chính | token/s của một luồng | TTFT p95, TPOT p95 ở mức tải cho trước; tổng token/s |
| Giới hạn của decode | Băng thông: đọc toàn bộ trọng số cho mỗi token | Vẫn đọc trọng số một lần mỗi bước, nhưng chia cho B chuỗi |
| KV cache | Một chuỗi, cấp phát theo độ dài tối đa cũng không sao | Hàng chục chuỗi dài ngắn khác nhau: cấp phát liền khối lãng phí tới 88% |
| Lập lịch | Không có | Ai vào lô, khi nào, ai phải chờ, ai bị đẩy ra (preemption) |
| Lỗi thường gặp | Model không vừa VRAM | Hàng đợi dài dần, TTFT vọt, timeout ở phía client |
| Công cụ | `llama-cli`, `mlx_lm.generate` | `vllm serve`, `llama-server -np`, `OLLAMA_NUM_PARALLEL`, `/metrics` |

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| KV cache, GQA, sampling | AI tuần 12, Lab 8b | Bài giảng 1 mục 3 |
| GGUF, lượng tử hoá, llama-server, mlx_lm.server, Ollama | AI tuần 13, Lab 9 | Bài giảng 2 mục 1; Lab 16 Bước 1 |
| Roofline, băng thông 448 GB/s, đỉnh bf16 38,4 TFLOP/s (ước lượng) | CUDA tuần 12–13 | Bài giảng 1 mục 2 |
| CPU-bound hay GPU-bound, CUDA Graphs | CUDA tuần 15 | Bài giảng 1 mục 2; Bài tập 7 |
| p95, kiểm định thống kê, nhật ký thí nghiệm | AI tuần 16, 19 | Lab 16 Bước 4–5 |
| asyncio, HTTP, JSON | Tuần 1 và kinh nghiệm backend | `tai_thu.py`, `server_gia.py` |

### Lịch bốn buổi

Giờ là ước lượng, tổng khoảng 11 giờ.

| Buổi | Giờ | Việc | Máy | Sản phẩm |
| --- | --- | --- | --- | --- |
| 1 | 2,5 | Bài giảng 1: các chỉ số độ trễ, vì sao batching rẻ, static và continuous batching, PagedAttention, prefix caching, chunked prefill. Chạy `batching_sim.py`, `kv_ngan_sach.py` | Bất kỳ | Bảng ngân sách KV cho ba model |
| 2 | 2,5 | Bài giảng 2: chọn server, API kiểu OpenAI và streaming, `/metrics`, đo tải vòng đóng và vòng mở, SLO, chi phí. Chạy `server_gia.py` + `tai_thu.py`, `chi_phi.py` | Bất kỳ | Bảng đo trên server giả |
| 3 | 4 | Lab 16: dựng server thật, đo 6 mức người dùng và 3 mức tốc độ đến, đổi `max-num-seqs`, đọc `/metrics` | PC (Mac: mlx_lm.server) | Bảng Bước 4–5 điền đủ |
| 4 | 2 | Bài tập có lời giải, câu hỏi tự kiểm tra | Bất kỳ | Đáp án tự làm |

### Các khối trong tab

| Khối | Nội dung | Bạn làm gì |
| --- | --- | --- |
| Tổng quan (khối này) | Mục tiêu, kiến thức cần có, lịch, kết quả nộp, chuẩn bị máy | Đọc, chuẩn bị máy |
| Bài giảng 1 | 5 mục: chỉ số độ trễ, vì sao batching rẻ, static và continuous batching, KV cache và PagedAttention, prefix caching và chunked prefill | Tính tay trước, chạy python sau |
| Bài giảng 2 | 6 mục: chọn server, API kiểu OpenAI và streaming, `/metrics`, đo tải đúng cách, SLO và quy hoạch công suất, chi phí và dự phòng | Chạy server giả và `tai_thu.py` |
| Lab 16 | Bước 0 môi trường; 1 dựng server; 2 thử nhanh; 3 đo trên server giả; 4 đo server thật vòng đóng; 5 vòng mở và `max-num-seqs`; 6 quy hoạch và chi phí. Sau đó Kết quả kỳ vọng, Nếu bị kẹt, Tiêu chí đạt | Chép số thật vào bảng |
| Bài tập có lời giải | 12 bài và bảng lỗi thường gặp | Tự làm trước |
| Câu hỏi tự kiểm tra | 12 câu có đáp án | Trả lời không nhìn bài |
| Nguồn đọc thêm | Paper PagedAttention, tài liệu vLLM, metrics | Đọc sau lab |

### Kết quả nộp và tiêu chí đạt

Nộp thư mục `lab16/` gồm `tai_thu.py`, `server_gia.py`, `chi_phi.py`, các file CSV do `tai_thu.py` ghi, và `LAB16.md` chứa: lệnh dựng server đúng như bạn đã gõ, bảng Bước 4 và Bước 5, đoạn `/metrics` lúc tải cao, một đoạn quy hoạch công suất cho kịch bản của bạn.

| Tiêu chí | Đạt khi |
| --- | --- |
| Server chạy | Gọi được `/v1/chat/completions` có `stream: true` từ `tai_thu.py`; lỗi dưới 1% ở mức tải thấp nhất |
| Đo đúng | Mỗi dòng bảng có ít nhất 48 yêu cầu, báo p50 và p95, đã bỏ lượt khởi động; TPOT tính từ token đầu, không từ lúc gửi |
| Tìm được điểm gãy | Chỉ ra mức người dùng (hoặc yc/s) nơi TTFT p95 tăng hơn 3 lần so với mức trước, và giải thích bằng `max-num-seqs` hoặc luật Little |
| Quy hoạch | Chọn được số server và `max-num-seqs` cho một SLO có số (ví dụ TTFT p95 < 1 s), có 30% dư địa |
| Chi phí | Một bảng chi phí mỗi triệu token tự host ở 3 mức bận, so với giá API bạn tự tra (ghi ngày tra) |

### Chuẩn bị máy

**PC (RTX 5060 8 GB, `sm_120`), hai đường:**

- **Đường A, vLLM (khuyên dùng để học batching):** cần Linux hoặc **WSL2** trên Windows; vLLM không chạy trực tiếp trên Windows. Driver NVIDIA nhánh R580 trở lên (vì wheel vLLM mặc định hiện build với CUDA 13.0). Trong WSL2: `uv venv --python 3.12 && source .venv/bin/activate && uv pip install vllm --torch-backend=auto`. Theo trang Releases của vLLM, bản mới nhất lúc viết là v0.34.0 và wheel PyPI build với CUDA 13.0. Có báo cáo trên diễn đàn vLLM chạy được RTX 5060 Ti (cùng `sm_120`) trong WSL2 với tuỳ chọn `--attention-backend TRITON_ATTN`; bài **chưa chạy vLLM trên RTX 5060**, nên coi các lệnh dưới đây là điểm bắt đầu.
- **Đường B, llama-server hoặc Ollama (chạy thẳng trên Windows):** dùng lại bản đã cài ở tuần 13. llama-server phục vụ nhiều người bằng tuỳ chọn `-np` (số slot song song, ngữ cảnh `-c` chia đều cho các slot); Ollama dùng biến môi trường `OLLAMA_NUM_PARALLEL`.
- Model: `Qwen/Qwen2.5-1.5B-Instruct` (bf16, khoảng 3,1 GB) cho vLLM; file GGUF Q4_K_M cùng model cho llama-server. Đây là model đã dùng ở tuần 13, 16, 17.

**Mac M3:** `mlx_lm.server` (tuần 13) có API kiểu OpenAI. Mọi file python của tuần chạy được trên Mac, kể cả `server_gia.py` và `tai_thu.py`.

**Mọi máy:** Python 3.12, `pip install httpx`. Các file python thuần đã chạy thật trên máy ảo dùng khi viết bài (Python 3.13); `tai_thu.py` đã chạy thật với `server_gia.py`. Chưa chạy với vLLM, llama-server hay Ollama thật: mọi số của GPU trong tuần là ước lượng hoặc mô phỏng, ghi rõ ở từng chỗ.

### Cảnh báo: số mô phỏng và số đo

Tuần này có ba loại số, đừng trộn: (1) **trần lý thuyết** tính từ băng thông và FLOP (ví dụ 145 token/s); (2) **số mô phỏng** từ `batching_sim.py` và `server_gia.py`, dùng mô hình thời gian giả định `A + B × số chuỗi` mỗi bước; (3) **số đo** trên server thật ở Lab 16 Bước 4–5. Báo cáo chỉ dùng loại (3) để kết luận về máy của bạn; (1) và (2) để biết số đo có hợp lý không.

## Bài giảng 1 — Từ một người dùng đến nhiều người dùng

Mục tiêu: hiểu vì sao một GPU 8 GB phục vụ được hàng chục người cùng lúc với tốc độ mỗi người gần như không đổi, và chính xác thì điều gì làm nó gãy. Năm mục: các chỉ số độ trễ, vì sao batching rẻ khi decode, static và continuous batching, KV cache và PagedAttention, prefix caching và chunked prefill.

Ghi chú về code: `batching_sim.py` và `kv_ngan_sach.py` là python thuần, đã chạy thật trên máy ảo dùng khi viết bài; output in dưới mỗi file là output thật. Số thời gian trong mô phỏng là **giả định** (mô hình `A + B × số chuỗi` mỗi bước), không phải số đo GPU.

### 1. TTFT, TPOT, E2E và thông lượng

**Vì sao cần:** "model chạy 80 token/s" không trả lời được câu hỏi của người dùng. Một nhân viên chăm sóc khách hàng bấm nút "gợi ý trả lời" quan tâm hai thứ: bao lâu thì chữ đầu tiên hiện ra, và chữ chạy ra có kịp tốc độ đọc không. Người vận hành quan tâm thứ ba: cả hệ thống xử lý được bao nhiêu yêu cầu mỗi giây.

**Trực giác:** một yêu cầu có hai pha. **Prefill** đọc cả prompt một lượt, tính KV cho mọi token prompt, ra token đầu: giống đọc hết đề bài trước khi viết chữ đầu. **Decode** sinh từng token một, mỗi bước đọc lại toàn bộ trọng số: giống viết từng chữ. TTFT gồm thời gian chờ trong hàng đợi cộng prefill; TPOT là tốc độ viết.

**Ví dụ tính tay** (Bài tập 2 làm đủ): một yêu cầu gửi lúc 0, token đầu tới lúc 412 ms, token thứ 10 tới lúc 582 ms. TTFT = 412 ms. TPOT = (582 − 412) / 9 = 18,9 ms, tức khoảng 53 token/s cho người này. Nếu người đọc tiếng Việt khoảng 4–5 từ mỗi giây và mỗi từ cỡ 1,5–2 token, 53 token/s đã nhanh hơn tốc độ đọc nhiều lần; với giao diện chat, TTFT quan trọng hơn TPOT.

**Công thức:**

```latex
\text{E2E} = \text{TTFT} + (n_{\text{out}} - 1)\cdot\text{TPOT}, \qquad \text{TTFT} = t_{\text{chờ}} + t_{\text{prefill}}, \qquad \text{thông lượng} = \frac{\sum n_{\text{out}}}{t_{\text{đo}}}
```

ITL (inter-token latency) là khoảng cách giữa hai token liên tiếp; TPOT là trung bình của nó trong một yêu cầu. vLLM xuất cả hai dưới dạng histogram: `vllm:time_to_first_token_seconds`, `vllm:inter_token_latency_seconds`, `vllm:e2e_request_latency_seconds`, cùng `vllm:request_queue_time_seconds` để tách phần chờ khỏi TTFT.

**Liên hệ hệ thống thật:** chọn chỉ số theo cách dùng. Chat và gợi ý trả lời: TTFT p95. Phân loại ticket chạy nền (tuần 23): E2E p95 và yêu cầu/s; TTFT không quan trọng vì không ai nhìn. Sinh báo cáo dài: TPOT.

### 2. Vì sao gom nhiều người vào một bước decode gần như miễn phí

**Vì sao cần:** đây là lý do cả ngành phục vụ LLM xoay quanh batching. Hiểu nó thì đoán được server nhanh hay chậm trước khi đo.

**Trực giác:** ở mỗi bước decode, GPU phải kéo toàn bộ 3,1 GB trọng số của Qwen2.5-1.5B từ VRAM vào chip, chỉ để nhân với **một** vector. Đó là roofline của tuần 12: cường độ số học cỡ 1 FLOP/byte, thấp hơn điểm gãy hàng chục lần. Nếu cùng bước đó nhân trọng số với 32 vector của 32 người, GPU vẫn kéo đúng 3,1 GB, chỉ tính nhiều hơn, mà phần tính vốn đang rảnh. Giống xe buýt chạy một tuyến: chở 1 người hay 30 người thì xăng gần như như nhau.

**Ví dụ tính tay** (Bài tập 5 chạy đủ): N = 1,54 tỉ tham số bf16 = 3,08 GB. Một người: mỗi bước ít nhất 3,08 GB / 448 GB/s = 6,88 ms, trần 145 token/s (đúng con số decode batch 1 của tuần 13). Phần tính: 2N = 3,08 GFLOP mỗi token, với đỉnh bf16 ước lượng 38,4 TFLOP/s là 0,08 ms. Với B chuỗi, phần đọc vẫn 6,88 ms, phần tính là 0,08·B ms. Hai bên bằng nhau khi B ≈ 86. Dưới mức đó, thêm người gần như không làm bước chậm đi; tổng thông lượng tăng gần tuyến tính theo B.

**Công thức:**

```latex
t_{\text{bước}}(B) \approx \max\!\Big(\frac{b_w N + B\cdot \text{ctx}\cdot b_{kv}}{BW},\ \frac{2NB}{\text{PEAK}}\Big), \qquad B^{*} = \frac{\text{PEAK}\cdot b_w}{2\,BW}
```

với b_w là byte mỗi tham số (2 cho bf16), b_kv là byte KV mỗi token. Số hạng KV là lý do thực tế B không lên được tới 86 khi ngữ cảnh dài: với B = 32 và ngữ cảnh 2048, mỗi bước còn phải đọc 1,75 GiB KV, bước chậm thêm khoảng 61% (Bài tập 6).

**Liên hệ hệ thống thật:** mô hình `A + B × số chuỗi` dùng trong mô phỏng của tuần này chính là xấp xỉ bậc nhất của công thức trên: A là phần đọc trọng số, B là phần tăng theo số chuỗi (KV và tính). Với A = 12 ms, B = 0,4 ms (giả định): một người 80,6 token/s; 32 người 40,3 token/s mỗi người nhưng 1.290 token/s tổng.

### 3. Static batching và continuous batching

**Vì sao cần:** biết batching rẻ là một chuyện; xếp lịch thế nào để tận dụng nó là chuyện khác. Cách xếp sai làm người hỏi câu ngắn phải chờ người hỏi câu dài.

**Trực giác:** **static batching** gom một lô, chạy đến khi **yêu cầu dài nhất** xong mới nhận lô mới. Người cần 20 token phải ngồi chờ người cần 640 token; chỗ của người đã xong bị bỏ trống. **Continuous batching** (còn gọi là iteration-level scheduling, do hệ thống Orca đề xuất) xếp lịch ở **từng bước**: yêu cầu nào xong thì rời lô ngay, yêu cầu mới vào ngay khi có chỗ. Xe buýt dừng ở mọi trạm thay vì chở trọn một đoàn khách đến cuối tuyến.

**Ví dụ tính tay:** lô 2 yêu cầu, cần 2 và 6 token, bước mất 1 đơn vị. Static: cả hai giữ chỗ 6 bước; yêu cầu thứ ba đến ở bước 1 phải chờ tới bước 6. Continuous: yêu cầu 1 rời ở bước 2, yêu cầu 3 vào ở bước 3 và xong ở bước 3 + n₃ − 1.

**Code** (python thuần, `batching_sim.py`):

```python
# batching_sim.py — Bài giảng 1 mục 2: static batching so với continuous batching, mô phỏng bằng python thuần
# Mô hình thời gian một bước decode (GIẢ ĐỊNH, cùng mô hình với server_gia.py của Lab 16):
#   t_buoc = A + B * so_yeu_cau_dang_chay     (A: đọc trọng số mỗi bước; B: phần tăng theo batch)
# Prefill bỏ qua để dễ thấy ý chính. python3 batching_sim.py
import random
import statistics

A, B = 0.012, 0.0004          # giây: GIẢ ĐỊNH, cỡ model 1,5B bf16 trên GPU 448 GB/s (đọc ~3 GB trọng số ~7 ms + phụ)

def tao_yeu_cau(n, toc_do, seed=0):
    r = random.Random(seed)
    t, ds = 0.0, []
    for i in range(n):
        t += r.expovariate(toc_do)                      # đến theo Poisson
        ds.append((t, r.choice([20, 40, 80, 160, 320, 640])))  # (lúc đến, số token cần sinh)
    return ds

def static(ds, cap):
    """Gom tối đa `cap` yêu cầu đang chờ, chạy đến khi yêu cầu DÀI NHẤT xong, rồi mới nhận lô mới."""
    t, i, xong = 0.0, 0, []
    while i < len(ds):
        t = max(t, ds[i][0])
        lo = [d for d in ds[i:] if d[0] <= t][:cap]
        i += len(lo)
        buoc = max(n for _, n in lo)
        for k in range(1, buoc + 1):
            t += A + B * len(lo)                        # yêu cầu đã xong vẫn giữ chỗ trong lô
            for den, n in lo:
                if n == k:
                    xong.append((den, t, n))
    return xong

def continuous(ds, cap):
    """Mỗi bước: thêm yêu cầu mới vào ngay nếu còn chỗ, bỏ yêu cầu đã xong ngay."""
    t, i, chay, xong = 0.0, 0, [], []
    while i < len(ds) or chay:
        while i < len(ds) and ds[i][0] <= t and len(chay) < cap:
            chay.append([ds[i][0], ds[i][1], 0]); i += 1
        if not chay:
            t = ds[i][0]; continue
        t += A + B * len(chay)
        for r in chay:
            r[2] += 1
        for r in [r for r in chay if r[2] == r[1]]:
            xong.append((r[0], t, r[1])); chay.remove(r)
    return xong

def bao_cao(ten, xong):
    tre = sorted(k - d for d, k, _ in xong)
    tok = sum(n for *_, n in xong)
    dai = max(k for _, k, _ in xong) - min(d for d, _, _ in xong)
    p95 = tre[int(0.95 * (len(tre) - 1))]
    print(f"  {ten:24s}: {tok / dai:7.1f} token/s, trễ E2E p50 {statistics.median(tre):6.2f} s, p95 {p95:6.2f} s")

for toc_do in (2.0, 6.0):
    ds = tao_yeu_cau(300, toc_do)
    print(f"Tốc độ đến {toc_do} yêu cầu/s, 300 yêu cầu, tối đa 32 yêu cầu chạy cùng lúc:")
    bao_cao("static batching", static(ds, 32))
    bao_cao("continuous batching", continuous(ds, 32))
print("Một yêu cầu chạy một mình:", f"{1 / (A + B):.1f} token/s;",
      "32 yêu cầu cùng lúc:", f"{32 / (A + 32 * B):.1f} token/s tổng, {1 / (A + 32 * B):.1f} token/s mỗi người")
```

Kết quả (đã chạy; số mô phỏng):

```text
Tốc độ đến 2.0 yêu cầu/s, 300 yêu cầu, tối đa 32 yêu cầu chạy cùng lúc:
  static batching         :   358.4 token/s, trễ E2E p50  12.20 s, p95  25.46 s
  continuous batching     :   385.5 token/s, trễ E2E p50   1.26 s, p95   9.52 s
Tốc độ đến 6.0 yêu cầu/s, 300 yêu cầu, tối đa 32 yêu cầu chạy cùng lúc:
  static batching         :   384.5 token/s, trễ E2E p50  48.08 s, p95  93.40 s
  continuous batching     :  1016.2 token/s, trễ E2E p50   2.22 s, p95  15.32 s
Một yêu cầu chạy một mình: 80.6 token/s; 32 yêu cầu cùng lúc: 1290.3 token/s tổng, 40.3 token/s mỗi người
```

Đọc kết quả: ở 2 yêu cầu/s, cả hai cách đều theo kịp nhu cầu (khoảng 420 token/s), nên thông lượng gần nhau, nhưng p50 E2E của static là 12,2 s so với 1,26 s: người hỏi câu ngắn chịu thiệt. Ở 6 yêu cầu/s, static không theo kịp: thông lượng kẹt ở 385 token/s, hàng đợi dài mãi, p50 lên 48 s; continuous đạt 1.016 token/s và p50 2,2 s.

**Liên hệ hệ thống thật:** vLLM, SGLang, TensorRT-LLM và llama-server đều làm continuous batching. Núm điều khiển chính là số chuỗi tối đa chạy cùng lúc: `--max-num-seqs` của vLLM, `-np` của llama-server, `OLLAMA_NUM_PARALLEL` của Ollama. Đặt thấp quá thì hàng đợi dài; đặt cao quá thì KV cache không đủ chỗ và server phải đẩy bớt chuỗi ra (preemption) rồi tính lại.

### 4. KV cache, ngân sách bộ nhớ và PagedAttention

**Vì sao cần:** với 8 GB VRAM, thứ giới hạn số người phục vụ cùng lúc thường không phải tốc độ mà là chỗ chứa KV cache.

**Trực giác:** mỗi token đã xử lý của mỗi chuỗi để lại một vector K và một vector V ở mỗi lớp. Cách cũ cấp cho mỗi chuỗi một vùng liền đủ cho độ dài tối đa ngay từ đầu, như đặt trước cả dãy ghế cho một nhóm chưa biết đi mấy người. PagedAttention chia KV thành các khối nhỏ (16 token), cấp khối khi cần, giữ một bảng ánh xạ từ vị trí logic sang khối vật lý, đúng như bộ nhớ ảo phân trang của hệ điều hành.

**Ví dụ tính tay:** Qwen2.5-1.5B có 28 lớp, 2 KV head (GQA), head_dim 128. KV mỗi token = 2 × 28 × 2 × 128 × 2 byte = 28.672 byte = 28 KiB. Với `gpu-memory-utilization` 0,85 trên 8 GiB, trừ 2,87 GiB trọng số và khoảng 0,6 GiB phụ (giả định), còn 3,33 GiB, tức khoảng 125 nghìn token KV: 61 chuỗi dài 2048 cùng lúc. Model 3B thì chỉ còn chỗ cho khoảng 6 chuỗi dài 2048.

**Công thức:**

```latex
b_{kv} = 2\cdot n_{\text{lớp}}\cdot n_{kv}\cdot d_{\text{head}}\cdot b, \qquad n_{\text{token}} \approx \frac{u\cdot \text{VRAM} - b_w N - \text{phụ}}{b_{kv}}
```

**Code** (python thuần, `kv_ngan_sach.py`):

```python
# kv_ngan_sach.py — Bài giảng 1 mục 3: ngân sách bộ nhớ KV cache trên RTX 5060 8 GB, và lãng phí khi cấp phát liền khối
# python3 kv_ngan_sach.py   (python thuần). Cấu hình model lấy từ config.json của Qwen2.5 (tuần 13).
GiB = 2**30

def kv_moi_token(n_lop, n_kv_head, head_dim, byte=2):
    return 2 * n_lop * n_kv_head * head_dim * byte          # 2 = K và V

models = {   # tên: (tham số, n_lop, n_kv_head, head_dim)
    "Qwen2.5-0.5B-Instruct": (0.49e9, 24, 2, 64),
    "Qwen2.5-1.5B-Instruct": (1.54e9, 28, 2, 128),
    "Qwen2.5-3B-Instruct":   (3.09e9, 36, 2, 128),
}
VRAM, UTIL, PHU = 8 * GiB, 0.85, 0.6 * GiB                  # PHU: GIẢ ĐỊNH ~0,6 GiB cho activation, CUDA graph, workspace
print(f"(1) Ngân sách KV với gpu-memory-utilization {UTIL}, trừ {PHU / GiB:.1f} GiB phụ (giả định), trọng số bf16")
for ten, (N, L, kvh, hd) in models.items():
    w = N * 2
    kv_tok = kv_moi_token(L, kvh, hd)
    con = VRAM * UTIL - w - PHU
    so_tok = con / kv_tok
    print(f"  {ten:22s}: trọng số {w / GiB:5.2f} GiB, KV {kv_tok / 1024:5.1f} KiB/token, còn {con / GiB:5.2f} GiB "
          f"-> {so_tok:9,.0f} token = {so_tok / 2048:6.1f} yêu cầu dài 2048")

print("\n(2) Cấp phát liền khối theo max_model_len so với PagedAttention (khối 16 token), 32 yêu cầu")
import random
random.seed(1)
dai = [random.randint(150, 900) for _ in range(32)]          # độ dài thật (prompt + output) của 32 yêu cầu
for max_len in (2048, 4096):
    lien = 32 * max_len
    trang = sum(-(-d // 16) * 16 for d in dai)
    print(f"  max_model_len {max_len}: liền khối giữ {lien:6d} ô token, dùng thật {sum(dai):5d} "
          f"-> lãng phí {1 - sum(dai) / lien:5.1%}; paged giữ {trang:5d} -> lãng phí {1 - sum(dai) / trang:5.1%}")
kv = kv_moi_token(28, 2, 128)
print(f"  với Qwen2.5-1.5B: liền khối 4096 x 32 = {32 * 4096 * kv / GiB:.2f} GiB, paged = {sum(-(-d // 16) * 16 for d in dai) * kv / GiB:.2f} GiB")

print("\n(3) Prefix caching: 32 yêu cầu chung system prompt 600 token")
chung, rieng = 600, 120
khong = 32 * (chung + rieng)
co = chung + 32 * rieng
print(f"  không chia sẻ: {khong} token KV, prefill {khong} token; có prefix cache: {co} token KV, prefill {co} token "
      f"-> giảm {1 - co / khong:.0%}")
```

Kết quả (đã chạy):

```text
(1) Ngân sách KV với gpu-memory-utilization 0.85, trừ 0.6 GiB phụ (giả định), trọng số bf16
  Qwen2.5-0.5B-Instruct : trọng số  0.91 GiB, KV  12.0 KiB/token, còn  5.29 GiB ->   462,012 token =  225.6 yêu cầu dài 2048
  Qwen2.5-1.5B-Instruct : trọng số  2.87 GiB, KV  28.0 KiB/token, còn  3.33 GiB ->   124,763 token =   60.9 yêu cầu dài 2048
  Qwen2.5-3B-Instruct   : trọng số  5.76 GiB, KV  36.0 KiB/token, còn  0.44 GiB ->    12,945 token =    6.3 yêu cầu dài 2048

(2) Cấp phát liền khối theo max_model_len so với PagedAttention (khối 16 token), 32 yêu cầu
  max_model_len 2048: liền khối giữ  65536 ô token, dùng thật 15526 -> lãng phí 76.3%; paged giữ 15744 -> lãng phí  1.4%
  max_model_len 4096: liền khối giữ 131072 ô token, dùng thật 15526 -> lãng phí 88.2%; paged giữ 15744 -> lãng phí  1.4%
  với Qwen2.5-1.5B: liền khối 4096 x 32 = 3.50 GiB, paged = 0.42 GiB

(3) Prefix caching: 32 yêu cầu chung system prompt 600 token
  không chia sẻ: 23040 token KV, prefill 23040 token; có prefix cache: 4440 token KV, prefill 4440 token -> giảm 81%
```

Đọc kết quả, phần (2): 32 yêu cầu dài thật từ 150 đến 900 token. Cấp liền khối theo `max_model_len` 4096 giữ 3,50 GiB KV, quá ngân sách của model 1,5B, mà 88% là chỗ trống. Paged chỉ giữ 0,42 GiB; phần lãng phí chỉ còn ở khối cuối của mỗi chuỗi. Bài báo PagedAttention ghi nhận vLLM tăng thông lượng 2–4 lần so với FasterTransformer và Orca ở cùng độ trễ.

**Liên hệ hệ thống thật:** khi khởi động, vLLM in số khối KV cấp được và độ đồng thời tối đa ước tính cho `max_model_len`; ghi con số đó vào `LAB16.md`. `--max-model-len` càng nhỏ thì càng nhiều chuỗi vừa; với phân loại ticket, 4096 là thừa.

### 5. Prefix caching và chunked prefill

**Vì sao cần:** prompt trong hệ thống thật thường có một phần chung rất dài (system prompt, hướng dẫn, ví dụ mẫu) và phần riêng rất ngắn (nội dung ticket). Prefill lặp lại phần chung cho mỗi yêu cầu là lãng phí, và một prompt rất dài có thể chặn cả lô đang decode.

**Trực giác:** **prefix caching** giữ lại các khối KV của phần prompt đã gặp; yêu cầu sau có cùng tiền tố thì dùng lại, chỉ prefill phần mới. **Chunked prefill** cắt prefill của một prompt dài thành các khúc và trộn với các bước decode của người khác, để người đang đọc câu trả lời không bị khựng vì một người vừa dán 8.000 token.

**Ví dụ tính tay** (Bài tập 9 chạy đủ): system prompt 1.500 token, câu hỏi 60 token, prefill giả định 0,05 ms mỗi token. Không cache: 78 ms prefill mỗi yêu cầu; có cache: 3 ms. 16 yêu cầu đến cùng lúc, prefill nối tiếp: người cuối chờ 1.248 ms so với 48 ms. Phần (3) của `kv_ngan_sach.py`: 32 yêu cầu chung 600 token giảm 81% KV và prefill.

**Liên hệ hệ thống thật:** để hưởng prefix cache, đặt **phần chung ở đầu** prompt và giữ nó giống hệt từng byte: một dấu cách khác, một ngày giờ chèn vào system prompt là mất cache. Đây là quy tắc viết prompt có giá trị cả khi gọi API trả tiền, nơi nhiều nhà cung cấp tính giá rẻ hơn cho token đọc từ cache (trường `gen_ai.usage.cache_read.input_tokens` trong quy ước OpenTelemetry ở tuần 25).

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "Model chạy 80 token/s thì phục vụ được 80 token/s." | Đó là một luồng. Cùng GPU có thể ra hơn 1.000 token/s tổng khi gom 32 chuỗi, vì decode bị chặn bởi băng thông. | 2 |
| "Thêm người thì mỗi người chậm đi tỉ lệ thuận." | Dưới điểm B* và khi KV còn nhỏ, TPOT tăng rất ít; cái tăng mạnh là TTFT khi hàng đợi bắt đầu dài. | 2, 3 |
| "Static batching đủ tốt nếu lô lớn." | Lô lớn làm người hỏi câu ngắn chờ người hỏi câu dài; ở tải cao còn làm hàng đợi dài mãi. | 3 |
| "8 GB VRAM thì model 3B vẫn phục vụ tốt hơn 1,5B." | Trọng số 3B chiếm gần hết ngân sách, chỉ còn chỗ KV cho khoảng 6 chuỗi dài 2048. | 4 |
| "`max_model_len` đặt to cho chắc." | Với cấp phát liền khối là lãng phí lớn; với PagedAttention ít lãng phí hơn nhưng vẫn giới hạn độ đồng thời tối đa và lượng KV một chuỗi được giữ. | 4 |
| "TTFT chỉ phụ thuộc độ dài prompt." | TTFT = chờ + prefill. Ở tải cao, phần chờ áp đảo. | 1, 5 |
| "Prefix caching tự có tác dụng." | Chỉ khi phần chung nằm ở đầu và giống hệt nhau từng byte. | 5 |

## Bài giảng 2 — Vận hành một LLM server

Mục tiêu: chọn được server phù hợp cho máy và cho tải của mình, gọi nó đúng chuẩn API kiểu OpenAI, đọc được nó đang làm gì qua `/metrics`, đo tải mà không tự lừa mình, rồi biến bảng đo thành quyết định: bao nhiêu server, đặt núm nào, tốn bao nhiêu tiền.

Ghi chú về code: `hang_doi.py`, `chi_phi.py` là python thuần, đã chạy thật. Bảng đo trong mục 4 là output thật của `tai_thu.py` chạy với `server_gia.py` (server **giả**, mô hình thời gian giả định), không phải GPU. Hai file đó nằm ở Lab 16.

### 1. Chọn server cho máy của bạn

**Vì sao cần:** cùng một model, server khác nhau cho thông lượng khác nhau nhiều lần ở tải cao, và không phải server nào cũng chạy được trên Windows hay Mac.

**Trực giác:** vLLM được thiết kế cho nhiều người dùng (PagedAttention, continuous batching, nhiều kiểu lượng tử hoá cho GPU), nhưng chỉ chạy trên Linux. llama.cpp (llama-server) và Ollama nhắm tới máy cá nhân, chạy GGUF lượng tử hoá trên mọi hệ điều hành, có batching nhưng đơn giản hơn. mlx_lm.server là lựa chọn tự nhiên trên Mac.

| Server | Hệ điều hành | Định dạng model | Phục vụ nhiều người | Metrics | Khi nào chọn |
| --- | --- | --- | --- | --- | --- |
| vLLM | Linux, WSL2 | safetensors (bf16, AWQ, GPTQ, FP8…) | continuous batching, PagedAttention, `--max-num-seqs` | `/metrics` Prometheus, tiền tố `vllm:` | Tải nhiều người, cần thông lượng; học batching |
| llama-server (llama.cpp) | Windows, Linux, macOS | GGUF | slot song song `-np`, ngữ cảnh `-c` chia cho các slot | có tuỳ chọn bật `/metrics` | Windows không có WSL2, VRAM ít, model lượng tử hoá |
| Ollama | Windows, Linux, macOS | GGUF (qua thư viện của Ollama) | `OLLAMA_NUM_PARALLEL` | ít | Dựng nhanh, dùng ở tuần 17 |
| mlx_lm.server | macOS (Apple Silicon) | MLX | đơn giản | ít | Mac M3 |

**Ví dụ tính tay:** Qwen2.5-1.5B bf16 cho vLLM chiếm 2,87 GiB; bản GGUF Q4_K_M cùng model cỡ 1 GB. Trên 8 GB, bản lượng tử hoá để lại nhiều chỗ KV hơn, nhưng vLLM có lập lịch tốt hơn. Không có câu trả lời chung: đo cả hai ở Lab 16 nếu có thời gian.

**Liên hệ hệ thống thật:** cả bốn đều có API kiểu OpenAI, nên code phía client (Python ở tuần này, Spring AI ở tuần 23) không đổi khi đổi server; chỉ đổi `base_url` và tên model. Đó là lý do mọi lab của Chặng 6 gọi qua API này, không import thư viện của server.

### 2. API kiểu OpenAI và streaming

**Vì sao cần:** mọi công cụ đo, mọi thư viện tích hợp, kể cả Spring AI, nói chuyện với server qua đúng một dạng yêu cầu. Hiểu dạng đó thì gỡ lỗi được ở tầng HTTP mà không đoán.

**Trực giác:** client gửi `POST /v1/chat/completions` với danh sách tin nhắn. Không stream: server trả một JSON khi xong. Có stream: server trả Server-Sent Events, mỗi dòng `data: {...}` mang một mẩu `delta` vài token, kết thúc bằng `data: [DONE]`. TTFT chỉ đo được khi stream.

**Ví dụ** (lệnh `curl` gọi server ở cổng 8000):

```bash
curl -N http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "Qwen/Qwen2.5-1.5B-Instruct", "stream": true, "max_tokens": 32, "temperature": 0,
  "stream_options": {"include_usage": true},
  "messages": [{"role": "user", "content": "Chào bạn"}]}'
# data: {"id":"...","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"content":"Xin"},...}]}
# ...
# data: {"id":"...","choices":[],"usage":{"prompt_tokens":..,"completion_tokens":..}}
# data: [DONE]
```

`stream_options.include_usage` xin server gửi thêm một chunk cuối có số token; không phải server nào cũng hỗ trợ, nên `tai_thu.py` có đường dự phòng là đếm chunk. Một chunk có thể chứa nhiều hơn một token, nên đếm chunk cho TPOT hơi cao hơn thật.

**Liên hệ hệ thống thật:** đặt **timeout hai tầng** ở client: timeout kết nối ngắn (vài giây) và timeout tổng theo độ dài output tối đa. Khi người dùng đóng tab, client phải huỷ yêu cầu (đóng kết nối) để server giải phóng chỗ trong lô; một yêu cầu "mồ côi" sinh 2.000 token cho không ai đọc chiếm chỗ của người khác.

### 3. Đọc /metrics

**Vì sao cần:** số đo ở client cho biết người dùng chịu gì; `/metrics` cho biết vì sao: đang chờ hay đang chạy, KV cache đầy chưa, có bị preemption không.

**Trực giác:** `/metrics` trả văn bản định dạng Prometheus: counter (chỉ tăng), gauge (giá trị hiện tại), histogram (đếm theo các ngăn `le`). Prometheus lấy mẫu định kỳ, Grafana vẽ.

| Câu hỏi | Metric của vLLM |
| --- | --- |
| Bao nhiêu chuỗi đang chạy, đang chờ? | `vllm:num_requests_running`, `vllm:num_requests_waiting` |
| KV cache dùng bao nhiêu? | `vllm:kv_cache_usage_perc` (bản cũ: `vllm:gpu_cache_usage_perc`) |
| Có bị đẩy chuỗi ra không? | `vllm:num_preemptions` (counter) |
| Thời gian chia thế nào? | `vllm:request_queue_time_seconds`, `vllm:request_prefill_time_seconds`, `vllm:request_decode_time_seconds` |
| Độ trễ người dùng thấy? | `vllm:time_to_first_token_seconds`, `vllm:inter_token_latency_seconds`, `vllm:e2e_request_latency_seconds` |
| Thông lượng? | `vllm:generation_tokens` (counter; lấy tốc độ tăng) |

Tên metric đổi theo phiên bản; luôn kiểm bằng `curl -s localhost:8000/metrics | grep vllm:` trên bản bạn cài.

**Ví dụ tính tay:** histogram TTFT có ngăn `le="0.1"` đếm 870, `le="0.25"` đếm 940, `le="+Inf"` đếm 1.000. Vậy 87% yêu cầu có TTFT ≤ 100 ms, 94% ≤ 250 ms; p95 nằm trên 250 ms. Prometheus ước lượng phân vị bằng nội suy trong ngăn (`histogram_quantile`), nên độ chính xác phụ thuộc cách chia ngăn.

**Liên hệ hệ thống thật:** đặt cảnh báo trên ba thứ: `num_requests_waiting` tăng liên tục trong vài phút (sắp quá tải), `kv_cache_usage_perc` gần 1 kèm `num_preemptions` tăng (thiếu chỗ KV), và TTFT p95 vượt SLO.

### 4. Đo tải mà không tự lừa mình

**Vì sao cần:** một bài đo tải sai cho con số đẹp, và bạn sẽ phát hiện ra nó vào đúng buổi sáng thứ hai đông nhất.

**Trực giác:** có hai cách sinh tải. **Vòng đóng** (closed loop): N người dùng ảo, mỗi người gửi yêu cầu kế tiếp **sau khi** nhận xong yêu cầu trước. Số yêu cầu trong hệ không bao giờ vượt N, nên server chậm thì tải tự giảm theo: hệ thống không bao giờ thật sự quá tải. **Vòng mở** (open loop): yêu cầu đến theo lịch (ví dụ Poisson λ yêu cầu/s) bất kể server nhanh hay chậm, đúng như người dùng thật, những người không biết server đang bận. Lỗi đo kinh điển "coordinated omission" là dùng vòng đóng rồi tưởng mình đo được hệ thống ở tải λ.

**Ví dụ** (output thật của `tai_thu.py` với `server_gia.py --max-num-seqs 16`, 48 yêu cầu mỗi mức, 64 token output; số của server **giả**):

```text
       1 người |  48/ 48 ok | TTFT p50      18 ms p95      19 ms | TPOT p50   14.3 ms p95   14.3 ms | E2E p95   0.92 s |    69.7 token/s |  1.09 yc/s
       2 người |  48/ 48 ok | TTFT p50      21 ms p95      21 ms | TPOT p50   14.3 ms p95   14.3 ms | E2E p95   0.92 s |   138.8 token/s |  2.17 yc/s
       4 người |  48/ 48 ok | TTFT p50      23 ms p95      25 ms | TPOT p50   14.4 ms p95   14.5 ms | E2E p95   0.94 s |   275.6 token/s |  4.31 yc/s
       8 người |  48/ 48 ok | TTFT p50      30 ms p95      31 ms | TPOT p50   16.3 ms p95   16.3 ms | E2E p95   1.06 s |   484.7 token/s |  7.57 yc/s
      16 người |  48/ 48 ok | TTFT p50      45 ms p95      47 ms | TPOT p50   19.5 ms p95   19.5 ms | E2E p95   1.28 s |   803.3 token/s | 12.55 yc/s
      32 người |  48/ 48 ok | TTFT p50    1292 ms p95    1313 ms | TPOT p50   19.6 ms p95   19.6 ms | E2E p95   2.54 s |   806.0 token/s | 12.59 yc/s
đã ghi t1.csv
        2 yc/s |  18/ 18 ok | TTFT p50      25 ms p95      30 ms | TPOT p50   14.4 ms p95   14.4 ms | E2E p95   0.94 s |   107.8 token/s |  1.68 yc/s
        8 yc/s |  73/ 73 ok | TTFT p50      28 ms p95      35 ms | TPOT p50   16.0 ms p95   16.6 ms | E2E p95   1.07 s |   426.9 token/s |  6.67 yc/s
       20 yc/s | 185/185 ok | TTFT p50    1592 ms p95    3971 ms | TPOT p50   19.7 ms p95   19.8 ms | E2E p95   5.19 s |   773.6 token/s | 12.09 yc/s
đã ghi t2.csv
```

Đọc kết quả. Vòng đóng: từ 1 đến 16 người, TPOT chỉ tăng từ 14,3 lên 19,5 ms trong khi thông lượng tăng 11,5 lần: batching rẻ, đúng mục 2 của Bài giảng 1. Ở 32 người, thông lượng đứng yên (806 token/s) còn TTFT nhảy từ 45 ms lên 1.292 ms: 16 người dư phải chờ trong hàng đợi vì `max-num-seqs` là 16. Vòng mở: 2 và 8 yêu cầu/s ổn; 20 yêu cầu/s vượt trần khoảng 12,6 yêu cầu/s của server, TTFT p95 lên 4 s, và nếu đo lâu hơn nó còn tăng tiếp vì hàng đợi dài mãi.

Năm quy tắc đo:

1. Bỏ lượt khởi động (biên dịch kernel, CUDA graph, nạp cache).
2. Đo phân phối prompt và độ dài output giống thật; `max_tokens` cố định làm số đẹp hơn thật.
3. Mỗi mức đủ yêu cầu để p95 có nghĩa (từ vài chục trở lên), ghi từng yêu cầu ra CSV để tính lại.
4. Đếm cả lỗi và timeout; một bảng không có cột lỗi là bảng chưa xong.
5. Chạy máy sinh tải trên máy khác server nếu có thể, hoặc ít nhất kiểm CPU của máy sinh tải không chạm 100%.

**Liên hệ hệ thống thật:** vLLM có sẵn lệnh `vllm bench serve` để đo, và NVIDIA có công cụ AIPerf; dùng chúng để đối chiếu `tai_thu.py`. Tự viết `tai_thu.py` một lần là để hiểu từng con số đến từ đâu.

### 5. SLO và quy hoạch công suất

**Vì sao cần:** "nhanh" không phải yêu cầu. "TTFT p95 dưới 1 giây ở 20 yêu cầu/s" là yêu cầu: đo được, kiểm được, và quyết định số server.

**Trực giác:** luật Little: số yêu cầu đang ở trong hệ L = λ · W. Nếu server xử lý được cùng lúc tối đa 16 chuỗi và mỗi yêu cầu mất W giây, thì nó chịu được tối đa 16 / W yêu cầu mỗi giây; vượt mức đó, phần dư xếp hàng. Gần trần, thời gian chờ không tăng đều mà bùng nổ, như đường cao tốc gần giờ tan tầm: thêm 5% xe có thể làm thời gian đi gấp đôi.

**Ví dụ tính tay:** 12 yêu cầu/s, mỗi yêu cầu 2 s thì có 24 yêu cầu trong hệ: nhiều hơn 16 chỗ, nên 8 cái đang chờ. Mô hình đồ chơi M/M/1 cho hình dạng đường cong:

```python
# hang_doi.py — Bài giảng 2 mục 5: vì sao gần trần thì hàng đợi bùng nổ. Mô hình đồ chơi M/M/1 (một quầy, đến
# ngẫu nhiên Poisson, thời gian phục vụ mũ). LLM server không đúng là M/M/1; chỉ dùng hình dạng đường cong.
#   python3 hang_doi.py
mu = 12.6                       # yc/s: trần đo được trên server_gia (Lab 16), coi như tốc độ phục vụ
print(f"Tốc độ phục vụ mu = {mu} yc/s. W = 1/(mu - lambda), Wq = rho/(mu - lambda), L = lambda * W (Little)")
for rho in (0.3, 0.5, 0.7, 0.8, 0.9, 0.95):
    lam = rho * mu
    W, Wq = 1 / (mu - lam), rho / (mu - lam)
    print(f"  dùng {rho:4.0%}: lambda {lam:5.2f} yc/s -> ở trong hệ {W * 1e3:5.0f} ms, trong đó chờ {Wq * 1e3:5.0f} ms, "
          f"L = {lam * W:5.2f} yêu cầu")
```

```text
Tốc độ phục vụ mu = 12.6 yc/s. W = 1/(mu - lambda), Wq = rho/(mu - lambda), L = lambda * W (Little)
  dùng  30%: lambda  3.78 yc/s -> ở trong hệ   113 ms, trong đó chờ    34 ms, L =  0.43 yêu cầu
  dùng  50%: lambda  6.30 yc/s -> ở trong hệ   159 ms, trong đó chờ    79 ms, L =  1.00 yêu cầu
  dùng  70%: lambda  8.82 yc/s -> ở trong hệ   265 ms, trong đó chờ   185 ms, L =  2.33 yêu cầu
  dùng  80%: lambda 10.08 yc/s -> ở trong hệ   397 ms, trong đó chờ   317 ms, L =  4.00 yêu cầu
  dùng  90%: lambda 11.34 yc/s -> ở trong hệ   794 ms, trong đó chờ   714 ms, L =  9.00 yêu cầu
  dùng  95%: lambda 11.97 yc/s -> ở trong hệ  1587 ms, trong đó chờ  1508 ms, L = 19.00 yêu cầu
```

Từ 70% lên 90% mức dùng, thời gian chờ tăng gần 4 lần (185 lên 714 ms). Đó là lý do quy tắc thực hành giữ mức dùng giờ cao điểm dưới khoảng 70% trần đo được.

**Công thức:**

```latex
L = \lambda W, \qquad \lambda_{\max} \approx \frac{n_{\text{seqs}}}{W}, \qquad W_q^{M/M/1} = \frac{\rho}{\mu - \lambda},\ \rho = \frac{\lambda}{\mu}, \qquad n_{\text{server}} = \Big\lceil \frac{\lambda_{\text{cao điểm}}}{0{,}7\,\lambda_{\text{trần}}} \Big\rceil
```

**Liên hệ hệ thống thật:** tải của hệ thống doanh nghiệp có chu kỳ rõ (giờ hành chính, cuối tháng, ngày khuyến mãi). Quy hoạch theo giờ cao điểm, không theo trung bình ngày. Việc không cần trả lời ngay (phân loại ticket, tóm tắt cuối ngày) đẩy vào hàng đợi Kafka và chạy đều, để làm phẳng đỉnh tải (tuần 23).

### 6. Chi phí, định tuyến và dự phòng

**Vì sao cần:** quyết định "tự host hay gọi API" là quyết định tiền, và nó phụ thuộc mức bận nhiều hơn phụ thuộc tốc độ GPU.

**Trực giác:** tự host tốn tiền cố định (máy, điện) dù có việc hay không; API tốn tiền theo token. Máy càng rảnh, mỗi token tự host càng đắt.

**Code** (python thuần, `chi_phi.py`; mọi giá là **giả định**, thay bằng số thật):

```python
# chi_phi.py — Bài giảng 2 mục 5: chi phí mỗi triệu token khi tự host, so với API, và quy hoạch công suất
# Mọi giá, công suất điện và tỉ giá dưới đây là GIẢ ĐỊNH để tập tính; thay bằng số thật của bạn.
#   python3 chi_phi.py
GIA_DIEN = 3000          # đồng/kWh (giả định)
CONG_SUAT = 250          # W cả máy khi GPU chạy hết sức (giả định cho PC Ryzen 5 4600G + RTX 5060)
GIA_MAY = 25_000_000     # đồng: phần GPU + máy dành cho việc này (giả định)
KHAU_HAO_THANG = 36      # khấu hao 3 năm
GIO_CHAY_THANG = 24 * 30
TI_GIA = 26_000          # đồng/USD (giả định)
GIA_API_USD = {"API rẻ (giả định)": 0.6, "API trung bình (giả định)": 3.0}   # USD mỗi 1M token output


def tu_host(token_s, ti_le_ban):
    """token_s: thông lượng đo ở Lab 16 khi đầy tải; ti_le_ban: phần trăm thời gian máy thật sự có việc."""
    token_thang = token_s * 3600 * GIO_CHAY_THANG * ti_le_ban
    dien = CONG_SUAT / 1000 * GIO_CHAY_THANG * GIA_DIEN          # máy bật cả tháng (rảnh vẫn tốn điện; giả định như đầy tải)
    may = GIA_MAY / KHAU_HAO_THANG
    return (dien + may) / (token_thang / 1e6), token_thang

print("(1) Chi phí mỗi 1M token output khi tự host (đồng), theo thông lượng và tỉ lệ thời gian có việc")
for token_s in (80, 400, 800):
    dong = []
    for ban in (0.05, 0.3, 1.0):
        c, _ = tu_host(token_s, ban)
        dong.append(f"bận {ban:4.0%}: {c:9,.0f} đ")
    print(f"  {token_s:4d} token/s | " + " | ".join(dong))
for ten, usd in GIA_API_USD.items():
    print(f"  {ten}: {usd} USD = {usd * TI_GIA:,.0f} đ mỗi 1M token")

print("\n(2) Quy hoạch công suất: giờ cao điểm 1.200 ticket/giờ, mỗi ticket 1 lần gọi, 150 token output, SLO TTFT p95 < 1 s")
yc_s = 1200 / 3600
can = yc_s * 150
print(f"  nhu cầu {yc_s:.2f} yêu cầu/s = {can:.0f} token/s output")
for ten, tran_yc_s in (("server_gia.py, max-num-seqs 16 (Lab 16)", 12.6), ("1 người/lượt, không batching", 1.1)):
    print(f"  {ten}: trần ~{tran_yc_s} yc/s trước khi TTFT vọt -> dùng {yc_s / tran_yc_s:.0%} công suất")
print("  Quy tắc: giữ mức dùng ở giờ cao điểm dưới khoảng 70% trần đo được, vì hàng đợi tăng rất nhanh gần trần (luật Little).")
```

```text
(1) Chi phí mỗi 1M token output khi tự host (đồng), theo thông lượng và tỉ lệ thời gian có việc
    80 token/s | bận   5%:   119,063 đ | bận  30%:    19,844 đ | bận 100%:     5,953 đ
   400 token/s | bận   5%:    23,813 đ | bận  30%:     3,969 đ | bận 100%:     1,191 đ
   800 token/s | bận   5%:    11,906 đ | bận  30%:     1,984 đ | bận 100%:       595 đ
  API rẻ (giả định): 0.6 USD = 15,600 đ mỗi 1M token
  API trung bình (giả định): 3.0 USD = 78,000 đ mỗi 1M token

(2) Quy hoạch công suất: giờ cao điểm 1.200 ticket/giờ, mỗi ticket 1 lần gọi, 150 token output, SLO TTFT p95 < 1 s
  nhu cầu 0.33 yêu cầu/s = 50 token/s output
  server_gia.py, max-num-seqs 16 (Lab 16): trần ~12.6 yc/s trước khi TTFT vọt -> dùng 3% công suất
  1 người/lượt, không batching: trần ~1.1 yc/s trước khi TTFT vọt -> dùng 30% công suất
  Quy tắc: giữ mức dùng ở giờ cao điểm dưới khoảng 70% trần đo được, vì hàng đợi tăng rất nhanh gần trần (luật Little).
```

Đọc kết quả: ở 400 token/s, máy bận 5% thời gian thì mỗi triệu token tốn khoảng 23.800 đồng, đắt hơn API rẻ giả định (15.600 đồng); bận 30% thì còn khoảng 4.000 đồng. So sánh này chỉ công bằng khi chất lượng ngang nhau: một model 1,5B rẻ hơn nhiều nhưng không làm được mọi việc của một model lớn qua API. Chi phí còn thiếu một khoản lớn không có trong file: thời gian người vận hành.

**Liên hệ hệ thống thật:** kiến trúc hay gặp là **định tuyến theo bậc**: việc đơn giản, khối lượng lớn (phân loại, trích trường) đi model nhỏ tự host; việc khó hoặc khi model nhỏ không chắc thì chuyển sang API. Mọi lời gọi đều có timeout, và có đường dự phòng khi server tự host chết: chuyển sang API, hoặc rơi về luật đơn giản và đánh dấu "chưa phân loại". Tuần 23 viết đúng các đường này trong Spring Boot.

### Hiểu lầm thường gặp

| Hiểu lầm | Thực tế | Xem mục |
| --- | --- | --- |
| "vLLM chạy được trên Windows." | Cần Linux hoặc WSL2. Trên Windows thuần dùng llama-server hoặc Ollama. | 1 |
| "Không stream thì đo TTFT bằng E2E cũng được." | Không stream thì không thấy token đầu; E2E gộp cả decode. | 2 |
| "Đếm chunk là đếm token." | Một chunk có thể chứa nhiều token; ưu tiên số `usage` server báo. | 2 |
| "GPU-Util cao nghĩa là server đang khoẻ." | Xem `num_requests_waiting`, KV cache và preemption; GPU bận không nói gì về hàng đợi. | 3 |
| "Chạy 32 người dùng ảo là đo được tải 32 người." | Vòng đóng tự giảm tải khi server chậm. Người dùng thật là vòng mở. | 4 |
| "Trung bình độ trễ là đủ." | Một ít yêu cầu kẹt hàng đợi kéo p99 lên gấp 10 lần mà trung bình gần như không đổi (Bài tập 4). | 4 |
| "Chạy ở 95% công suất là tận dụng tốt." | Gần trần, thời gian chờ tăng theo 1/(1 − ρ). Giữ dưới khoảng 70%. | 5 |
| "Tự host luôn rẻ hơn API." | Chỉ khi máy bận đủ nhiều và chất lượng model nhỏ đủ dùng; tính cả công vận hành. | 6 |

## Lab 16 — Đo tải một LLM server

Mục tiêu: dựng một server có API kiểu OpenAI trên máy của bạn, đo TTFT, TPOT, E2E và thông lượng ở 6 mức người dùng đồng thời và 3 mức tốc độ đến, tìm điểm gãy, rồi biến bảng đo thành quyết định công suất và chi phí. Thời gian ước lượng: 4 giờ, phần lớn là cài đặt lần đầu và chờ đo.

Trạng thái kiểm code: `server_gia.py` và `tai_thu.py` **đã chạy thật** với nhau trên máy ảo dùng khi viết bài (Python 3.13, httpx 0.28.1); output ở Bước 3 là output thật. Các lệnh dựng vLLM, llama-server, Ollama, mlx_lm.server **chưa chạy** trên RTX 5060 hay Mac M3; tuỳ chọn lấy từ tài liệu và báo cáo người dùng ghi ở Nguồn đọc thêm. Mọi số của server thật ở mục Kết quả kỳ vọng là **ước lượng**.

Cách xếp thư mục: `tuan21/lab16/` chứa `server_gia.py`, `tai_thu.py`, `chi_phi.py` (Bài giảng 2) và `LAB16.md`.

### Bước 0 — Môi trường

```bash
mkdir -p tuan21/lab16 && cd tuan21/lab16
python -m venv .venv && source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install httpx
```

Đường A (vLLM) cần WSL2. Trong PowerShell quản trị: `wsl --install -d Ubuntu`, rồi trong Ubuntu chạy `nvidia-smi`: phải thấy RTX 5060 và driver từ nhánh 580 trở lên. Không cài driver NVIDIA bên trong WSL2; driver Windows đã đủ.

### Bước 1 — Dựng server (chọn một đường)

**Đường A, vLLM trong WSL2:**

```bash
uv venv --python 3.12 ~/vllm && source ~/vllm/bin/activate
uv pip install vllm --torch-backend=auto
vllm serve Qwen/Qwen2.5-1.5B-Instruct --port 8000 \
    --max-model-len 4096 --gpu-memory-utilization 0.85 --max-num-seqs 16
# nếu lỗi về attention backend trên sm_120, thêm: --attention-backend TRITON_ATTN
```

Ghi lại từ log khởi động: phiên bản vLLM, attention backend được chọn, kích thước KV cache (số token) và độ đồng thời tối đa ước tính cho 4096 token. So với con số khoảng 125 nghìn token của `kv_ngan_sach.py`.

**Đường B, llama-server trên Windows** (bản llama.cpp có CUDA đã dùng ở tuần 13):

```bash
llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf -ngl 99 -c 32768 -np 8 --port 8000 --metrics
```

`-np 8` là 8 slot song song; `-c 32768` chia đều nên mỗi slot có 4096 token.

**Đường C, Ollama:** đặt biến môi trường `OLLAMA_NUM_PARALLEL=8` trước khi khởi động Ollama, rồi dùng `--url http://127.0.0.1:11434/v1 --model qwen2.5:1.5b` ở các bước sau.

**Mac M3:** `mlx_lm.server --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --port 8000`.

### Bước 2 — Thử nhanh

```bash
curl -s http://127.0.0.1:8000/v1/models
python tai_thu.py --url http://127.0.0.1:8000/v1 --model Qwen/Qwen2.5-1.5B-Instruct --nguoi 1 --so-yeu-cau 5
```

Dòng in ra phải có `5/5 ok`. Nếu `TTFT` bằng `nan`, server không stream: kiểm đường dẫn `/v1/chat/completions` và tên model.

### Bước 3 — Tập đo trên server giả

Trước khi đo GPU, chạy cùng bài đo trên server giả để biết hình dạng bảng phải ra sao. Hai cửa sổ dòng lệnh:

```bash
python server_gia.py --port 8011 --max-num-seqs 16
python tai_thu.py --url http://127.0.0.1:8011/v1 --nguoi 1 2 4 8 16 32 --so-yeu-cau 48 --max-tokens 64 --csv gia_dong.csv
python tai_thu.py --url http://127.0.0.1:8011/v1 --nguoi --toc-do 2 8 20 --thoi-gian 10 --max-tokens 64 --csv gia_mo.csv
```

`server_gia.py` (thư viện chuẩn; mô hình thời gian giả định như `batching_sim.py`):

```python
# server_gia.py — LLM server GIẢ, API kiểu OpenAI (/v1/chat/completions, có stream), để thử tai_thu.py khi chưa có GPU.
# Không sinh chữ có nghĩa: mỗi "token" là một từ lấy vòng từ một câu cố định. Thời gian theo mô hình continuous batching:
#   một bước decode mất A + B * (số yêu cầu đang chạy) giây; prefill mất C giây mỗi token prompt (GIẢ ĐỊNH).
#   python3 server_gia.py --port 8000 --max-num-seqs 16
# Chỉ dùng thư viện chuẩn. Không dùng cho việc gì khác ngoài tập đo tải.
import argparse
import asyncio
import json
import time

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8000)
ap.add_argument("--max-num-seqs", type=int, default=16)
ap.add_argument("--A", type=float, default=0.012)
ap.add_argument("--B", type=float, default=0.0004)
ap.add_argument("--C", type=float, default=0.00002)
args = ap.parse_args()

TU = "Đơn hàng của bạn đang được giao và sẽ tới trong hai ngày làm việc tới".split()
cho, chay = [], []                       # hàng đợi và các yêu cầu đang chạy
dem = {"xong": 0, "token_sinh": 0}


class YeuCau:
    def __init__(self, n_prompt, n_ra):
        self.n_prompt, self.n_ra, self.da_sinh = n_prompt, n_ra, 0
        self.q = asyncio.Queue()


async def dong_co():
    while True:
        while cho and len(chay) < args.max_num_seqs:      # nhận yêu cầu mới ngay khi có chỗ
            r = cho.pop(0)
            await asyncio.sleep(args.C * r.n_prompt)        # prefill (đơn giản: tuần tự)
            chay.append(r)
        if not chay:
            await asyncio.sleep(0.002)
            continue
        await asyncio.sleep(args.A + args.B * len(chay))    # một bước decode cho cả lô
        for r in list(chay):
            r.q.put_nowait(TU[r.da_sinh % len(TU)] + " ")
            r.da_sinh += 1
            dem["token_sinh"] += 1
            if r.da_sinh >= r.n_ra:
                r.q.put_nowait(None)
                chay.remove(r)
                dem["xong"] += 1


def dong_sse(obj):
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n".encode()


async def xu_ly(reader, writer):
    try:
        dau = await reader.readuntil(b"\r\n\r\n")
        dong = dau.decode().split("\r\n")
        phuong_thuc, duong_dan, _ = dong[0].split(" ", 2)
        hdr = {k.lower(): v.strip() for k, v in (l.split(":", 1) for l in dong[1:] if ":" in l)}
        than = await reader.readexactly(int(hdr.get("content-length", 0)))
        if phuong_thuc == "GET" and duong_dan == "/metrics":
            noi = (f"gia:num_requests_running {len(chay)}\ngia:num_requests_waiting {len(cho)}\n"
                   f"gia:requests_finished_total {dem['xong']}\ngia:generation_tokens_total {dem['token_sinh']}\n").encode()
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\n\r\n" % len(noi) + noi)
            return
        if phuong_thuc != "POST" or duong_dan != "/v1/chat/completions":
            writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")
            return
        req = json.loads(than)
        n_prompt = sum(len(m.get("content", "").split()) for m in req.get("messages", [])) * 2  # ~2 token/từ
        r = YeuCau(n_prompt, int(req.get("max_tokens", 128)))
        cho.append(r)
        rid, tao = f"chatcmpl-gia-{id(r)}", int(time.time())
        if req.get("stream"):
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-cache\r\n"
                         b"Connection: close\r\n\r\n")
            while (tok := await r.q.get()) is not None:
                writer.write(dong_sse({"id": rid, "object": "chat.completion.chunk", "created": tao, "model": "gia",
                                       "choices": [{"index": 0, "delta": {"content": tok}, "finish_reason": None}]}))
                await writer.drain()
            writer.write(dong_sse({"id": rid, "object": "chat.completion.chunk", "created": tao, "model": "gia",
                                   "choices": [{"index": 0, "delta": {}, "finish_reason": "length"}],
                                   "usage": {"prompt_tokens": n_prompt, "completion_tokens": r.n_ra,
                                             "total_tokens": n_prompt + r.n_ra}}))
            writer.write(b"data: [DONE]\n\n")
        else:
            chu = []
            while (tok := await r.q.get()) is not None:
                chu.append(tok)
            noi = json.dumps({"id": rid, "object": "chat.completion", "created": tao, "model": "gia",
                              "choices": [{"index": 0, "message": {"role": "assistant", "content": "".join(chu)},
                                           "finish_reason": "length"}],
                              "usage": {"prompt_tokens": n_prompt, "completion_tokens": r.n_ra,
                                        "total_tokens": n_prompt + r.n_ra}}, ensure_ascii=False).encode()
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n"
                         b"Connection: close\r\n\r\n" % len(noi) + noi)
        await writer.drain()
    except (asyncio.IncompleteReadError, ConnectionResetError):
        pass
    finally:
        writer.close()


async def main():
    asyncio.create_task(dong_co())
    srv = await asyncio.start_server(xu_ly, "127.0.0.1", args.port, backlog=1024)
    print(f"server_gia nghe ở http://127.0.0.1:{args.port}/v1  (max-num-seqs {args.max_num_seqs})", flush=True)
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
```

`tai_thu.py` (cần `httpx`):

```python
# tai_thu.py — Lab 16: đo tải một LLM server có API kiểu OpenAI (vLLM, llama-server, Ollama, server_gia.py)
# Đo TTFT, TPOT, E2E cho từng yêu cầu bằng streaming, ở nhiều mức người dùng đồng thời (vòng đóng),
# hoặc theo tốc độ đến cố định (vòng mở, Poisson). Ghi từng yêu cầu ra CSV để tính lại sau.
#   pip install httpx
#   python tai_thu.py --url http://127.0.0.1:8000/v1 --model Qwen/Qwen2.5-1.5B-Instruct --nguoi 1 2 4 8 16 32
#   python tai_thu.py --url ... --model ... --toc-do 1 2 4 --thoi-gian 60          # vòng mở
import argparse
import asyncio
import csv
import json
import random
import statistics
import time

import httpx

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8000/v1")
ap.add_argument("--model", default="gia")
ap.add_argument("--api-key", default="khong-can")
ap.add_argument("--nguoi", type=int, nargs="*", default=[1, 4, 16], help="vòng đóng: số người dùng đồng thời")
ap.add_argument("--toc-do", type=float, nargs="*", default=[], help="vòng mở: yêu cầu mỗi giây (Poisson)")
ap.add_argument("--so-yeu-cau", type=int, default=64, help="vòng đóng: số yêu cầu mỗi mức")
ap.add_argument("--thoi-gian", type=float, default=30, help="vòng mở: số giây gửi mỗi mức")
ap.add_argument("--max-tokens", type=int, default=128)
ap.add_argument("--timeout", type=float, default=120)
ap.add_argument("--csv", default="tai_thu.csv")
args = ap.parse_args()

CAU = ["Tóm tắt chính sách đổi trả của cửa hàng trong ba câu.",
       "Viết lời xin lỗi khách vì đơn hàng giao trễ hai ngày.",
       "Giải thích phí vận chuyển nội thành và ngoại thành.",
       "Liệt kê năm câu hỏi thường gặp về thanh toán khi nhận hàng."]


async def mot_yeu_cau(client, i):
    body = {"model": args.model, "stream": True, "max_tokens": args.max_tokens, "temperature": 0,
            "messages": [{"role": "user", "content": CAU[i % len(CAU)]}],
            "stream_options": {"include_usage": True}}
    t0 = time.perf_counter()
    t_dau, so_chunk, n_out, loi = None, 0, None, ""
    try:
        async with client.stream("POST", f"{args.url}/chat/completions", json=body) as r:
            if r.status_code != 200:
                return {"ok": 0, "loi": f"HTTP {r.status_code}", "e2e": time.perf_counter() - t0}
            async for dong in r.aiter_lines():
                if not dong.startswith("data: ") or dong == "data: [DONE]":
                    continue
                d = json.loads(dong[6:])
                if d.get("usage"):
                    n_out = d["usage"].get("completion_tokens")
                for c in d.get("choices", []):
                    if c.get("delta", {}).get("content"):
                        so_chunk += 1
                        if t_dau is None:
                            t_dau = time.perf_counter()
    except (httpx.HTTPError, asyncio.TimeoutError) as e:
        loi = type(e).__name__
    t1 = time.perf_counter()
    n = n_out or so_chunk                              # ưu tiên số token server báo; không có thì đếm chunk
    if t_dau is None:
        return {"ok": 0, "loi": loi or "khong co token", "e2e": t1 - t0}
    return {"ok": 1, "loi": "", "ttft": t_dau - t0, "e2e": t1 - t0, "n_out": n,
            "tpot": (t1 - t_dau) / (n - 1) if n > 1 else 0.0}


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def tong_ket(nhan, kq, dai):
    ok = [r for r in kq if r["ok"]]
    tok = sum(r["n_out"] for r in ok)
    print(f"{nhan:>14s} | {len(ok):3d}/{len(kq):3d} ok | TTFT p50 {pct([r['ttft'] for r in ok], .5) * 1e3:7.0f} ms "
          f"p95 {pct([r['ttft'] for r in ok], .95) * 1e3:7.0f} ms | TPOT p50 {pct([r['tpot'] for r in ok], .5) * 1e3:6.1f} ms "
          f"p95 {pct([r['tpot'] for r in ok], .95) * 1e3:6.1f} ms | E2E p95 {pct([r['e2e'] for r in ok], .95):6.2f} s | "
          f"{tok / dai:7.1f} token/s | {len(ok) / dai:5.2f} yc/s", flush=True)


async def vong_dong(client, n_nguoi):
    hang = list(range(args.so_yeu_cau))
    kq = []

    async def nguoi_dung():
        while hang:
            kq.append(await mot_yeu_cau(client, hang.pop()))
    t0 = time.perf_counter()
    await asyncio.gather(*(nguoi_dung() for _ in range(n_nguoi)))
    return kq, time.perf_counter() - t0


async def vong_mo(client, toc_do):
    rng, viec, t0, i = random.Random(0), [], time.perf_counter(), 0
    while time.perf_counter() - t0 < args.thoi_gian:
        viec.append(asyncio.create_task(mot_yeu_cau(client, i)))   # gửi đúng giờ, không chờ yêu cầu trước
        i += 1
        await asyncio.sleep(rng.expovariate(toc_do))
    kq = await asyncio.gather(*viec)
    return kq, time.perf_counter() - t0


async def main():
    lim = httpx.Limits(max_connections=1000, max_keepalive_connections=100)
    headers = {"Authorization": f"Bearer {args.api_key}"}
    with open(args.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["che_do", "muc", "ok", "loi", "ttft", "tpot", "e2e", "n_out"])
        w.writeheader()
        async with httpx.AsyncClient(timeout=args.timeout, limits=lim, headers=headers) as client:
            await mot_yeu_cau(client, 0)                                # khởi động: không tính
            for n in args.nguoi:
                kq, dai = await vong_dong(client, n)
                tong_ket(f"{n} người", kq, dai)
                w.writerows({"che_do": "dong", "muc": n, **r} for r in kq)
            for tdo in args.toc_do:
                kq, dai = await vong_mo(client, tdo)
                tong_ket(f"{tdo:g} yc/s", kq, dai)
                w.writerows({"che_do": "mo", "muc": tdo, **r} for r in kq)
    print("đã ghi", args.csv)

asyncio.run(main())
```

Output thật trên máy ảo dùng khi viết bài (số trên máy bạn lệch vài ms, hình dạng phải giống):

```text
       1 người |  48/ 48 ok | TTFT p50      18 ms p95      19 ms | TPOT p50   14.3 ms p95   14.3 ms | E2E p95   0.92 s |    69.7 token/s |  1.09 yc/s
       2 người |  48/ 48 ok | TTFT p50      21 ms p95      21 ms | TPOT p50   14.3 ms p95   14.3 ms | E2E p95   0.92 s |   138.8 token/s |  2.17 yc/s
       4 người |  48/ 48 ok | TTFT p50      23 ms p95      25 ms | TPOT p50   14.4 ms p95   14.5 ms | E2E p95   0.94 s |   275.6 token/s |  4.31 yc/s
       8 người |  48/ 48 ok | TTFT p50      30 ms p95      31 ms | TPOT p50   16.3 ms p95   16.3 ms | E2E p95   1.06 s |   484.7 token/s |  7.57 yc/s
      16 người |  48/ 48 ok | TTFT p50      45 ms p95      47 ms | TPOT p50   19.5 ms p95   19.5 ms | E2E p95   1.28 s |   803.3 token/s | 12.55 yc/s
      32 người |  48/ 48 ok | TTFT p50    1292 ms p95    1313 ms | TPOT p50   19.6 ms p95   19.6 ms | E2E p95   2.54 s |   806.0 token/s | 12.59 yc/s
đã ghi t1.csv
        2 yc/s |  18/ 18 ok | TTFT p50      25 ms p95      30 ms | TPOT p50   14.4 ms p95   14.4 ms | E2E p95   0.94 s |   107.8 token/s |  1.68 yc/s
        8 yc/s |  73/ 73 ok | TTFT p50      28 ms p95      35 ms | TPOT p50   16.0 ms p95   16.6 ms | E2E p95   1.07 s |   426.9 token/s |  6.67 yc/s
       20 yc/s | 185/185 ok | TTFT p50    1592 ms p95    3971 ms | TPOT p50   19.7 ms p95   19.8 ms | E2E p95   5.19 s |   773.6 token/s | 12.09 yc/s
đã ghi t2.csv
```

Ba điều phải thấy: (1) thông lượng tăng gần tuyến tính từ 1 đến 16 người trong khi TPOT tăng ít; (2) ở 32 người, thông lượng đứng yên và TTFT nhảy lên cỡ giây; (3) ở vòng mở 20 yc/s, TTFT p95 lên vài giây. Đổi `--max-num-seqs 32` và chạy lại vòng đóng: điểm gãy phải dời sang phải.

### Bước 4 — Server thật, vòng đóng

```bash
python tai_thu.py --url http://127.0.0.1:8000/v1 --model Qwen/Qwen2.5-1.5B-Instruct \
    --nguoi 1 2 4 8 16 32 --so-yeu-cau 64 --max-tokens 128 --csv that_dong.csv
```

| Người đồng thời | ok / tổng | TTFT p50 (ms) | TTFT p95 (ms) | TPOT p50 (ms) | TPOT p95 (ms) | E2E p95 (s) | token/s tổng | yc/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 2 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 4 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 8 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 32 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Trả lời bằng số trong bảng:

1. Ở 1 người, token/s bằng bao nhiêu phần trăm trần 145 token/s (bf16) hoặc trần tương ứng với kích thước file GGUF của bạn?
2. Từ 1 lên 16 người, thông lượng tăng bao nhiêu lần, TPOT p50 tăng bao nhiêu phần trăm?
3. Điểm gãy (TTFT p95 tăng hơn 3 lần so với mức trước) nằm ở mức nào? Khớp với `--max-num-seqs` (hoặc `-np`) không?

### Bước 5 — Vòng mở, đổi số chuỗi tối đa, đọc /metrics

Lấy thông lượng yêu cầu ở mức 16 người của Bước 4 làm λ_trần. Chạy vòng mở ở 30%, 70% và 110% của λ_trần, 60 giây mỗi mức. Trong lúc mức 110% đang chạy, ở cửa sổ khác chụp `/metrics`:

```bash
python tai_thu.py --url http://127.0.0.1:8000/v1 --model Qwen/Qwen2.5-1.5B-Instruct --nguoi \
    --toc-do <0,3·λ> <0,7·λ> <1,1·λ> --thoi-gian 60 --max-tokens 128 --csv that_mo.csv
curl -s http://127.0.0.1:8000/metrics | grep -E "vllm:(num_requests_(running|waiting)|kv_cache_usage_perc|num_preemptions)"
```

Sau đó khởi động lại server với `--max-num-seqs 8` rồi `32` (llama-server: `-np 4` rồi `-np 16`, giữ ngữ cảnh mỗi slot bằng nhau), chạy lại vòng đóng ở 16 và 32 người.

| Thí nghiệm | TTFT p95 (ms) | TPOT p95 (ms) | token/s | Lỗi | Ghi chú từ /metrics |
| --- | --- | --- | --- | --- | --- |
| Mở, 30% λ_trần | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| Mở, 70% λ_trần | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| Mở, 110% λ_trần | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | running = \_\_\_, waiting = \_\_\_ |
| Đóng 32 người, max-num-seqs 8 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| Đóng 32 người, max-num-seqs 16 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| Đóng 32 người, max-num-seqs 32 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | KV usage = \_\_\_, preemptions = \_\_\_ |

### Bước 6 — Quy hoạch công suất và chi phí

Sửa đầu `chi_phi.py`: điện năng thật của máy (đo bằng ổ cắm có đồng hồ nếu có), giá điện, phần giá máy, giá API bạn tra hôm nay (ghi ngày). Thay `token_s` bằng số đo của bạn. Rồi viết vào `LAB16.md` một đoạn trả lời: hệ thống ShopVN có giờ cao điểm 1.200 ticket/giờ, mỗi ticket một lần gọi 150 token output, yêu cầu E2E p95 dưới 5 s. Cần mấy server như máy của bạn, đặt `max-num-seqs` bao nhiêu, mỗi triệu token tốn bao nhiêu ở mức bận thực tế, và bạn chọn tự host hay API.

### Kết quả kỳ vọng

Mọi số dưới đây là **ước lượng**, chưa đo trên RTX 5060.

| Mục | Ước lượng | Lý do |
| --- | --- | --- |
| vLLM bf16, 1 người | 90–130 token/s (60–90% trần 145) | Decode bị chặn bởi băng thông; còn chi phí ngoài đọc trọng số |
| vLLM bf16, 16 người | 800–1.600 token/s tổng, TPOT tăng dưới 50% | Gần trường hợp B ≪ 86 của Bài giảng 1 |
| Điểm gãy | Ngay sau `max-num-seqs` ở vòng đóng | Như server giả |
| llama-server Q4, 1 người | cao hơn vLLM bf16 | File nhỏ hơn 3 lần nên trần băng thông cao hơn |
| llama-server, nhiều người | thông lượng tăng chậm hơn vLLM | Lập lịch và quản lý KV đơn giản hơn |
| Vòng mở 110% | TTFT p95 tăng theo thời gian đo, `num_requests_waiting` tăng dần | Hàng đợi không bao giờ cạn |
| max-num-seqs 32 | Thông lượng cao hơn 16, TPOT cao hơn; có thể xuất hiện preemption nếu KV không đủ | Đánh đổi thông lượng và độ trễ |

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân thường gặp | Cách sửa |
| --- | --- | --- |
| `vllm: command not found` trên Windows | vLLM không chạy trên Windows thuần | Dùng WSL2 (Bước 0) hoặc Đường B |
| `nvidia-smi` trong WSL2 không thấy GPU | Driver Windows cũ hoặc WSL cũ | Cập nhật driver NVIDIA trên Windows, `wsl --update` |
| Lỗi CUDA khi nạp model, có chữ `sm_120` hoặc `no kernel image` | Bản torch/vLLM không có kernel cho `sm_120`, hoặc driver dưới R580 với wheel CUDA 13.0 | Cập nhật driver; `uv pip install -U vllm --torch-backend=auto`; thử `--attention-backend TRITON_ATTN` |
| `out of memory` khi khởi động vLLM | `--gpu-memory-utilization` cao trong khi Windows đang dùng VRAM cho màn hình | Giảm xuống 0.8 hoặc 0.75; giảm `--max-model-len` |
| Mọi yêu cầu `HTTP 404` | Sai đường dẫn (thiếu `/v1`) hoặc sai tên model | `curl .../v1/models` để lấy tên đúng |
| `TTFT` là `nan`, `ok` bằng 0 | Server không stream, hoặc proxy công ty chặn SSE | Thử với `server_gia.py`; gọi thẳng `127.0.0.1` |
| Thông lượng không tăng khi thêm người | Server xử lý tuần tự (`-np 1`, `OLLAMA_NUM_PARALLEL` chưa đặt) | Đặt số slot hoặc `--max-num-seqs` |
| TPOT ở 1 người cao bất thường | Model chạy một phần trên CPU (llama-server thiếu `-ngl`) | `-ngl 99`; xem log có dòng offload hết các lớp |
| Lỗi `ReadTimeout` ở mức tải cao | Hàng đợi dài hơn `--timeout` của `tai_thu.py` | Đó là kết quả đo, ghi vào cột lỗi; đừng tăng timeout để bảng đẹp |
| Máy sinh tải chạy CPU 100% | 32 luồng stream và in log trên máy yếu | Chạy `tai_thu.py` trên Mac hoặc máy khác, trỏ vào IP của PC |

### Tiêu chí đạt

- [ ] Server chạy, Bước 2 in `5/5 ok`, ghi lại lệnh dựng và phiên bản.
- [ ] Bước 3 trên server giả ra đúng ba hiện tượng đã nêu.
- [ ] Bảng Bước 4 đủ 6 dòng, mỗi dòng 64 yêu cầu, có p50 và p95.
- [ ] Bảng Bước 5 đủ, có một đoạn `/metrics` chụp lúc tải 110%.
- [ ] Chỉ ra điểm gãy bằng số và giải thích bằng số chuỗi tối đa hoặc luật Little.
- [ ] Đoạn quy hoạch Bước 6 có số server, `max-num-seqs`, chi phí mỗi triệu token và lựa chọn tự host hay API, mỗi kết luận dẫn một con số trong bảng.

## Bài tập có lời giải

Mười hai bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–9 Vừa, Bài 10–12 Khó. Làm trên giấy trước, xem gợi ý sau, xem lời giải cuối cùng. Mỗi lời giải kết thúc bằng một câu **Liên hệ hệ thống thật**.

Trạng thái code: `bt21.py` là python thuần, **đã chạy thật** trên máy ảo dùng khi viết bài; output in dưới đây là output thật và sẽ giống trên máy bạn. Số của RTX 5060 (448 GB/s, đỉnh bf16 38,4 TFLOP/s là ước lượng) như tuần 12–13. Mọi thời gian prefill, giá điện, giá máy, giá API trong đề là **giả định**.

`bt21.py` dùng chung cho các bài có tính toán:

```python
# bt21.py — phần số học của Bài 1, 2, 3, 4, 5, 6, 9, 10, 11, 12 (tuần 21). Python thuần.
#   python3 bt21.py
import statistics
GiB = 2**30

print("Bai 1: luật Little L = lambda * W")
for lam, W in ((12.0, 2.0), (12.0, 4.0), (5.0, 1.2)):
    print(f"  lambda {lam:4.1f} yc/s, W {W:3.1f} s -> L = {lam * W:5.1f} yêu cầu đang ở trong hệ thống")

print("Bai 2: TTFT, TPOT, E2E từ mốc thời gian (giây, tính từ lúc gửi)")
moc = [0.412, 0.431, 0.449, 0.470, 0.488, 0.507, 0.525, 0.546, 0.563, 0.582]   # lúc nhận 10 token
xong = 0.590
ttft = moc[0]
tpot = (moc[-1] - moc[0]) / (len(moc) - 1)
itl = [b - a for a, b in zip(moc, moc[1:])]
print(f"  TTFT = {ttft * 1e3:.0f} ms, TPOT = {tpot * 1e3:.1f} ms, ITL max = {max(itl) * 1e3:.0f} ms, E2E = {xong * 1e3:.0f} ms")
print(f"  kiểm: TTFT + (n-1)*TPOT = {(ttft + 9 * tpot) * 1e3:.0f} ms (lệch E2E vì gói cuối và đóng kết nối)")

print("Bai 3: KV cache mỗi token (bf16) = 2 * n_lop * n_kv_head * head_dim * 2 byte")
for ten, L, kvh, hd, nh in (("Qwen2.5-1.5B", 28, 2, 128, 12), ("Qwen2.5-7B", 28, 4, 128, 28),
                            ("cùng 7B nếu không dùng GQA", 28, 28, 128, 28)):
    kv = 2 * L * kvh * hd * 2
    print(f"  {ten:28s}: {kv / 1024:6.1f} KiB/token, 4096 token = {kv * 4096 / GiB:5.2f} GiB")

print("Bai 4: vì sao không báo trung bình")
tre = [0.9] * 90 + [1.1] * 5 + [9.0] * 5      # 100 yêu cầu: 5 cái bị kẹt hàng đợi
s = sorted(tre)
print(f"  trung bình {statistics.mean(tre):.2f} s, p50 {statistics.median(tre):.2f} s, p95 {s[94]:.2f} s, p99 {s[98]:.2f} s")

print("Bai 5: decode bị chặn bởi băng thông; batch bao nhiêu thì chạm trần tính toán (RTX 5060)")
N, BW, PEAK = 1.54e9, 448e9, 38.4e12          # đỉnh bf16 38,4 TFLOP/s là ước lượng (tuần 13)
byte_w = 2 * N
print(f"  1 người: trần {BW / byte_w:.0f} token/s (đọc {byte_w / 1e9:.2f} GB trọng số mỗi bước)")
B_sao = PEAK * byte_w / (2 * N * BW)
print(f"  điểm cân bằng: B* = PEAK * byte_trong_so / (2N * BW) = {B_sao:.1f} chuỗi mỗi bước")
for B in (1, 8, 32, 86):
    t_mem, t_tinh = byte_w / BW, 2 * N * B / PEAK
    print(f"  B = {B:3d}: đọc trọng số {t_mem * 1e3:5.2f} ms, tính {t_tinh * 1e3:5.2f} ms -> "
          f"trần {B / max(t_mem, t_tinh):6.0f} token/s tổng")

print("Bai 6: KV cũng phải đọc mỗi bước decode (Qwen2.5-1.5B, 28 KiB/token)")
for B, ctx in ((8, 512), (32, 2048), (32, 8192)):
    kv = B * ctx * 28 * 1024
    print(f"  B = {B:2d}, ngữ cảnh {ctx:5d}: KV {kv / GiB:5.2f} GiB mỗi bước, so với trọng số {byte_w / GiB:.2f} GiB "
          f"-> bước chậm hơn {kv / byte_w:5.0%}")

print("Bai 9: prefix caching và TTFT (prefill GIẢ ĐỊNH 0,05 ms/token khi 1 mình; system prompt 1.500 token, câu hỏi 60)")
c = 0.05e-3
for ten, n in (("không cache", 1500 + 60), ("có cache", 60)):
    print(f"  {ten:12s}: prefill {n} token -> TTFT tối thiểu {n * c * 1e3:5.1f} ms")
print(f"  16 yêu cầu đến cùng lúc, prefill nối tiếp: người cuối chờ {16 * 1560 * c * 1e3:.0f} ms (không cache) so với {16 * 60 * c * 1e3:.0f} ms")

print("Bai 10: quy hoạch số server")
tran = 12.6                                  # yc/s trước khi TTFT vọt (bảng Lab 16, server_gia)
for cao_diem in (5, 20, 40):
    so = -(-cao_diem // (0.7 * tran))
    print(f"  cao điểm {cao_diem:3d} yc/s: cần {so:.0f} server (mỗi server dùng tối đa 70% của {tran} yc/s)")

print("Bai 11: hoà vốn tự host so với API (đồng mỗi tháng)")
co_dinh = 250 / 1000 * 24 * 30 * 3000 + 25_000_000 / 36       # điện + khấu hao (giả định như chi_phi.py)
for gia_api_usd in (0.6, 3.0):
    gia = gia_api_usd * 26_000
    print(f"  API {gia_api_usd} USD/1M: hoà vốn khi dùng {co_dinh / gia:5.1f} triệu token/tháng "
          f"= {co_dinh / gia * 1e6 / (30 * 24 * 3600):5.1f} token/s trung bình")

print("Bai 12: trần decode 1 người trên Mac M3 (100 GB/s) theo kiểu số")
for ten, b in (("bf16", 2), ("8 bit", 1), ("4 bit (~4,5 bit/tham số)", 4.5 / 8)):
    print(f"  Qwen2.5-1.5B {ten:26s}: {N * b / 1e9:4.2f} GB -> trần {100e9 / (N * b):5.0f} token/s")
```

### Bài 1 (Dễ) — Luật Little

(a) Server xử lý 12 yêu cầu/s, mỗi yêu cầu ở trong hệ trung bình 2 s. Có bao nhiêu yêu cầu trong hệ? Với `max-num-seqs` 16, bao nhiêu cái đang chờ? (b) Nếu E2E tăng lên 4 s (output dài gấp đôi) mà λ giữ nguyên? (c) Hàng đợi Kafka của bộ phân loại ticket nhận 5 ticket/s, mỗi ticket mất 1,2 s: cần bao nhiêu worker xử lý song song?

**Lời giải.**

```text
Bai 1: luật Little L = lambda * W
  lambda 12.0 yc/s, W 2.0 s -> L =  24.0 yêu cầu đang ở trong hệ thống
  lambda 12.0 yc/s, W 4.0 s -> L =  48.0 yêu cầu đang ở trong hệ thống
  lambda  5.0 yc/s, W 1.2 s -> L =   6.0 yêu cầu đang ở trong hệ thống
```

(a) 24 yêu cầu trong hệ; 16 đang chạy, 8 đang chờ. (b) 48 trong hệ, 32 đang chờ: output dài gấp đôi làm hàng đợi dài thêm 4 lần. (c) Ít nhất 6 worker, nên chọn 8–9 để mức dùng dưới 70%.

**Liên hệ hệ thống thật:** luật Little không cần giả định nào về phân phối; nó là phép kiểm nhanh nhất cho mọi bảng đo. Nếu tích λ·W lệch xa số `num_requests_running + num_requests_waiting` trong `/metrics`, có gì đó trong bài đo sai.

### Bài 2 (Dễ) — Tính TTFT, TPOT, E2E từ mốc thời gian

Một yêu cầu gửi lúc 0. Mười token tới lúc 412, 431, 449, 470, 488, 507, 525, 546, 563, 582 ms; kết nối đóng lúc 590 ms. Tính TTFT, TPOT, ITL lớn nhất, E2E, và kiểm công thức E2E ≈ TTFT + (n − 1)·TPOT.

**Lời giải.**

```text
Bai 2: TTFT, TPOT, E2E từ mốc thời gian (giây, tính từ lúc gửi)
  TTFT = 412 ms, TPOT = 18.9 ms, ITL max = 21 ms, E2E = 590 ms
  kiểm: TTFT + (n-1)*TPOT = 582 ms (lệch E2E vì gói cuối và đóng kết nối)
```

TTFT 412 ms chiếm 70% E2E: với yêu cầu ngắn, người dùng chủ yếu chờ token đầu. Phần lệch 8 ms giữa công thức và E2E là thời gian nhận gói cuối có `usage` và đóng kết nối.

**Liên hệ hệ thống thật:** TPOT tính từ token đầu, không từ lúc gửi; tính từ lúc gửi sẽ trộn hàng đợi vào tốc độ sinh và làm mọi so sánh giữa các mức tải vô nghĩa.

### Bài 3 (Dễ) — KV cache mỗi token và GQA

Tính KV mỗi token và KV cho một chuỗi 4096 token, bf16, của: Qwen2.5-1.5B (28 lớp, 2 KV head, head_dim 128), Qwen2.5-7B (28 lớp, 4 KV head, head_dim 128), và cùng model 7B nếu không dùng GQA (28 KV head).

**Lời giải.**

```text
Bai 3: KV cache mỗi token (bf16) = 2 * n_lop * n_kv_head * head_dim * 2 byte
  Qwen2.5-1.5B                :   28.0 KiB/token, 4096 token =  0.11 GiB
  Qwen2.5-7B                  :   56.0 KiB/token, 4096 token =  0.22 GiB
  cùng 7B nếu không dùng GQA  :  392.0 KiB/token, 4096 token =  1.53 GiB
```

GQA giảm KV của model 7B 7 lần (28 / 4). Không có GQA, một chuỗi 4096 token đã chiếm 1,53 GiB, tức 8 GB chỉ đủ cho dưới 3 chuỗi sau khi trừ trọng số lượng tử hoá.

**Liên hệ hệ thống thật:** khi chọn model để tự host cho nhiều người, nhìn số KV head trong `config.json` cùng lúc với số tham số; hai model cùng cỡ có thể phục vụ số người khác nhau nhiều lần.

### Bài 4 (Dễ) — Vì sao báo p95, không báo trung bình

100 yêu cầu: 90 cái 0,9 s, 5 cái 1,1 s, 5 cái kẹt hàng đợi 9 s. Tính trung bình, p50, p95, p99.

**Lời giải.**

```text
Bai 4: vì sao không báo trung bình
  trung bình 1.31 s, p50 0.90 s, p95 1.10 s, p99 9.00 s
```

Trung bình 1,31 s trông chấp nhận được và không đại diện cho ai: 95% người dùng thấy dưới 1,1 s, còn 5% thấy 9 s. p95 nói về đa số, p99 nói về những người sẽ gọi tổng đài phàn nàn.

**Liên hệ hệ thống thật:** viết SLO bằng phân vị ("TTFT p95 < 1 s") và kèm số mẫu tối thiểu; với 20 mẫu, p95 gần như chính là giá trị lớn thứ hai.

### Bài 5 (Vừa) — Batch bao nhiêu thì decode hết miễn phí

Qwen2.5-1.5B bf16 trên RTX 5060. (a) Trần token/s của một người. (b) Tính B* nơi thời gian tính bằng thời gian đọc trọng số. (c) Trần thông lượng tổng ở B = 1, 8, 32, 86, bỏ qua KV.

**Gợi ý.** Đọc trọng số: 2N byte / 448 GB/s mỗi bước. Tính: 2N·B FLOP / 38,4 TFLOP/s.

**Lời giải.**

```text
Bai 5: decode bị chặn bởi băng thông; batch bao nhiêu thì chạm trần tính toán (RTX 5060)
  1 người: trần 145 token/s (đọc 3.08 GB trọng số mỗi bước)
  điểm cân bằng: B* = PEAK * byte_trong_so / (2N * BW) = 85.7 chuỗi mỗi bước
  B =   1: đọc trọng số  6.88 ms, tính  0.08 ms -> trần    145 token/s tổng
  B =   8: đọc trọng số  6.88 ms, tính  0.64 ms -> trần   1164 token/s tổng
  B =  32: đọc trọng số  6.88 ms, tính  2.57 ms -> trần   4655 token/s tổng
  B =  86: đọc trọng số  6.88 ms, tính  6.90 ms -> trần  12468 token/s tổng
```

Đến khoảng 86 chuỗi, thêm người không làm bước chậm đi theo mô hình này: thông lượng tổng tăng gần tuyến tính. Thực tế dừng sớm hơn nhiều vì KV (Bài 6) và vì VRAM chỉ đủ cho khoảng 60 chuỗi dài 2048 (Bài giảng 1 mục 4).

**Liên hệ hệ thống thật:** cùng phép tính cho thấy vì sao lượng tử hoá trọng số 4 bit làm decode một người nhanh hơn gần 3 lần (đọc ít byte hơn) nhưng không thay đổi bản chất: vẫn bị chặn bởi băng thông.

### Bài 6 (Vừa) — KV cũng phải đọc mỗi bước

Mỗi bước decode, attention đọc KV của mọi token trước đó, của mọi chuỗi trong lô. Tính lượng KV đọc mỗi bước và mức chậm đi so với chỉ đọc trọng số cho (B, ngữ cảnh) = (8, 512), (32, 2048), (32, 8192).

**Lời giải.**

```text
Bai 6: KV cũng phải đọc mỗi bước decode (Qwen2.5-1.5B, 28 KiB/token)
  B =  8, ngữ cảnh   512: KV  0.11 GiB mỗi bước, so với trọng số 2.87 GiB -> bước chậm hơn    4%
  B = 32, ngữ cảnh  2048: KV  1.75 GiB mỗi bước, so với trọng số 2.87 GiB -> bước chậm hơn   61%
  B = 32, ngữ cảnh  8192: KV  7.00 GiB mỗi bước, so với trọng số 2.87 GiB -> bước chậm hơn  244%
```

Ở (32, 8192), đọc KV gấp 2,4 lần đọc trọng số: decode giờ bị chặn bởi KV chứ không phải trọng số, và batching không còn rẻ. Đó là lý do người ta lượng tử hoá cả KV cache (FP8, NVFP4 ở các bản vLLM gần đây cho Blackwell) và đặt `max-model-len` vừa đủ.

**Liên hệ hệ thống thật:** RAG nhồi 6.000 token tài liệu vào mỗi prompt (tuần 24) có giá thật ở đây: không chỉ prefill lâu hơn mà mọi bước decode của cả lô cũng chậm đi. Truy xuất ít đoạn mà đúng rẻ hơn truy xuất nhiều đoạn cho chắc.

### Bài 7 (Vừa) — Đọc bảng đo vòng đóng

Dùng bảng vòng đóng của server giả ở Lab 16 Bước 3 (in lại dưới đây). (a) Thông lượng từ 1 lên 16 người tăng bao nhiêu lần, TPOT p50 tăng bao nhiêu phần trăm? (b) Vì sao 32 người có thông lượng bằng 16 người? (c) Vì sao TTFT p50 ở 32 người khoảng 1,3 s? Ước lượng bằng một phép tính.

```text
       1 người |  48/ 48 ok | TTFT p50      18 ms p95      19 ms | TPOT p50   14.3 ms p95   14.3 ms | E2E p95   0.92 s |    69.7 token/s |  1.09 yc/s
       2 người |  48/ 48 ok | TTFT p50      21 ms p95      21 ms | TPOT p50   14.3 ms p95   14.3 ms | E2E p95   0.92 s |   138.8 token/s |  2.17 yc/s
       4 người |  48/ 48 ok | TTFT p50      23 ms p95      25 ms | TPOT p50   14.4 ms p95   14.5 ms | E2E p95   0.94 s |   275.6 token/s |  4.31 yc/s
       8 người |  48/ 48 ok | TTFT p50      30 ms p95      31 ms | TPOT p50   16.3 ms p95   16.3 ms | E2E p95   1.06 s |   484.7 token/s |  7.57 yc/s
      16 người |  48/ 48 ok | TTFT p50      45 ms p95      47 ms | TPOT p50   19.5 ms p95   19.5 ms | E2E p95   1.28 s |   803.3 token/s | 12.55 yc/s
      32 người |  48/ 48 ok | TTFT p50    1292 ms p95    1313 ms | TPOT p50   19.6 ms p95   19.6 ms | E2E p95   2.54 s |   806.0 token/s | 12.59 yc/s
đã ghi t1.csv
```

**Lời giải.** (a) 803,3 / 69,7 = 11,5 lần; TPOT 14,3 lên 19,5 ms, tăng 36%. (b) Server giới hạn 16 chuỗi chạy cùng lúc; 16 người dư chỉ xếp hàng, không làm lô lớn hơn. (c) Người thứ 17 phải chờ một lượt của người đang chạy kết thúc: một yêu cầu 64 token ở TPOT 19,5 ms mất khoảng 64 × 19,5 ≈ 1,25 s, cộng prefill và TTFT riêng khoảng 45 ms, ra cỡ 1,3 s.

**Liên hệ hệ thống thật:** điểm gãy ở vòng đóng thường nằm đúng tại số chuỗi tối đa. Nếu điểm gãy của server thật nằm sớm hơn, giới hạn là thứ khác: KV cache, CPU của máy sinh tải, hay pool kết nối HTTP của client.

### Bài 8 (Vừa) — Vòng đóng hay vòng mở

Bạn chạy 16 người dùng ảo vòng đóng và báo "hệ thống chịu được 12,5 yêu cầu/s với TTFT p95 47 ms". (a) Vì sao câu đó có thể sai? (b) Bảng vòng mở của server giả cho gì ở 8 và 20 yêu cầu/s? (c) Viết lại câu báo cáo cho đúng.

```text
        2 yc/s |  18/ 18 ok | TTFT p50      25 ms p95      30 ms | TPOT p50   14.4 ms p95   14.4 ms | E2E p95   0.94 s |   107.8 token/s |  1.68 yc/s
        8 yc/s |  73/ 73 ok | TTFT p50      28 ms p95      35 ms | TPOT p50   16.0 ms p95   16.6 ms | E2E p95   1.07 s |   426.9 token/s |  6.67 yc/s
       20 yc/s | 185/185 ok | TTFT p50    1592 ms p95    3971 ms | TPOT p50   19.7 ms p95   19.8 ms | E2E p95   5.19 s |   773.6 token/s | 12.09 yc/s
đã ghi t2.csv
```

**Lời giải.** (a) Vòng đóng không bao giờ có hơn 16 yêu cầu trong hệ: khi server chậm, người dùng ảo gửi chậm theo. Nó đo được hệ thống ở 12,5 yc/s chỉ trong điều kiện không ai phải chờ, nên không cho biết TTFT khi yêu cầu đến dồn dập. (b) 8 yc/s (khoảng 63% trần): TTFT p95 35 ms. 20 yc/s (159% trần): TTFT p95 3,97 s và còn tăng nếu đo lâu hơn. (c) "Trần khoảng 12,5 yc/s đo bằng vòng đóng 16 người. Ở vòng mở 8 yc/s, TTFT p95 35 ms; vượt trần, TTFT p95 tăng theo thời gian, đo được 3,97 s sau 10 giây ở 20 yc/s."

**Liên hệ hệ thống thật:** người dùng web là vòng mở; một batch job xử lý 10.000 ticket với 8 worker là vòng đóng. Chọn cách sinh tải giống cách tải thật đến.

### Bài 9 (Vừa) — Prefix caching và thứ tự phần trong prompt

System prompt 1.500 token giống nhau cho mọi ticket, nội dung ticket khoảng 60 token, prefill giả định 0,05 ms mỗi token. (a) TTFT tối thiểu có và không có prefix cache. (b) 16 ticket đến cùng lúc, prefill nối tiếp: người cuối chờ bao lâu? (c) Một đồng nghiệp chèn "Hôm nay là {ngày giờ hiện tại}" vào **đầu** system prompt. Chuyện gì xảy ra, sửa thế nào?

**Lời giải.**

```text
Bai 9: prefix caching và TTFT (prefill GIẢ ĐỊNH 0,05 ms/token khi 1 mình; system prompt 1.500 token, câu hỏi 60)
  không cache : prefill 1560 token -> TTFT tối thiểu  78.0 ms
  có cache    : prefill 60 token -> TTFT tối thiểu   3.0 ms
  16 yêu cầu đến cùng lúc, prefill nối tiếp: người cuối chờ 1248 ms (không cache) so với 48 ms
```

(c) Mỗi yêu cầu có tiền tố khác nhau ngay từ những token đầu, nên cache không bao giờ trúng: quay về 78 ms và 1.248 ms. Sửa: chuyển dòng ngày giờ xuống **cuối**, sau phần hướng dẫn cố định, hoặc làm tròn theo ngày.

**Liên hệ hệ thống thật:** cùng quy tắc áp dụng cho API trả tiền có tính giá token đọc từ cache: thứ tự phần trong prompt là một quyết định chi phí.

### Bài 10 (Khó) — Quy hoạch số server

Trần đo được của một server là 12,6 yc/s (vòng đóng, server giả). Quy tắc: giờ cao điểm dùng tối đa 70% trần. (a) Cần mấy server cho cao điểm 5, 20, 40 yc/s? (b) Với 20 yc/s và 3 server, một server chết. Hai server còn lại chạy ở bao nhiêu phần trăm trần, và TTFT sẽ ra sao? (c) Đề xuất hai cách để hệ thống sống sót qua giờ cao điểm khi mất một server mà không mua thêm máy.

**Lời giải.**

```text
Bai 10: quy hoạch số server
  cao điểm   5 yc/s: cần 1 server (mỗi server dùng tối đa 70% của 12.6 yc/s)
  cao điểm  20 yc/s: cần 3 server (mỗi server dùng tối đa 70% của 12.6 yc/s)
  cao điểm  40 yc/s: cần 5 server (mỗi server dùng tối đa 70% của 12.6 yc/s)
```

(b) 20 / (2 × 12,6) = 79% trần: theo mô hình M/M/1 của Bài giảng 2 mục 5, thời gian chờ ở 80% gấp khoảng 1,7 lần ở 70%; còn chịu được nhưng sát mép. Nếu cao điểm vượt 25 yc/s thì quá trần và hàng đợi dài mãi. (c) Một: chuyển việc không cần ngay (phân loại, tóm tắt) vào hàng đợi Kafka và để chúng chờ qua giờ cao điểm. Hai: giảm `max_tokens` hoặc chuyển phần dư sang API trả tiền (định tuyến theo bậc, mục 6). Ba: từ chối sớm (HTTP 429) khi `num_requests_waiting` vượt ngưỡng thay vì để mọi người cùng chậm.

**Liên hệ hệ thống thật:** quy hoạch theo N+1: đủ công suất cho cao điểm khi mất một máy. Với hai máy trở xuống, N+1 thường có nghĩa là có sẵn đường dự phòng sang API.

### Bài 11 (Khó) — Điểm hoà vốn tự host so với API

Chi phí cố định mỗi tháng như `chi_phi.py` (điện máy bật cả tháng và khấu hao 3 năm, giả định). (a) Hoà vốn ở bao nhiêu triệu token mỗi tháng với giá API 0,6 và 3,0 USD mỗi triệu token output? (b) Đổi ra token/s trung bình. (c) Kể hai chi phí không có trong phép tính làm điểm hoà vốn dời lên.

**Lời giải.**

```text
Bai 11: hoà vốn tự host so với API (đồng mỗi tháng)
  API 0.6 USD/1M: hoà vốn khi dùng  79.1 triệu token/tháng =  30.5 token/s trung bình
  API 3.0 USD/1M: hoà vốn khi dùng  15.8 triệu token/tháng =   6.1 token/s trung bình
```

(b) 30,5 và 6,1 token/s trung bình cả tháng: một máy RTX 5060 phục vụ hàng trăm token/s, nên về tiền thuần, tự host hoà vốn rất sớm nếu có việc đều. (c) Công người vận hành (cập nhật driver, vá lỗi, trực khi máy chết), và chênh lệch chất lượng: nếu model 1,5B sai nhiều hơn, chi phí sửa sai của nhân viên có thể lớn hơn cả hoá đơn API. Còn thêm: dự phòng cho N+1, sao lưu, và rủi ro dữ liệu khi gửi ra ngoài (nghiêng về tự host).

**Liên hệ hệ thống thật:** quyết định đúng thường là cả hai: tự host cho việc khối lượng lớn, dễ, nhạy cảm dữ liệu; API cho việc khó, ít, cần model mạnh.

### Bài 12 (Khó) — Trên Mac M3: trần decode và đo mlx_lm.server

(a) Tính trần decode một người của Qwen2.5-1.5B trên M3 (100 GB/s) với bf16, 8 bit và 4 bit (khoảng 4,5 bit mỗi tham số tính cả hệ số scale). (b) Chạy `mlx_lm.server` với bản 4 bit và `tai_thu.py --nguoi 1 2 4 8`. Thông lượng có tăng theo số người như vLLM không? (c) Mac có thể làm server cho cả phòng 20 người không?

**Lời giải.**

```text
Bai 12: trần decode 1 người trên Mac M3 (100 GB/s) theo kiểu số
  Qwen2.5-1.5B bf16                      : 3.08 GB -> trần    32 token/s
  Qwen2.5-1.5B 8 bit                     : 1.54 GB -> trần    65 token/s
  Qwen2.5-1.5B 4 bit (~4,5 bit/tham số)  : 0.87 GB -> trần   115 token/s
```

(a) 32, 65 và 115 token/s. (b) Chưa chạy (máy viết bài không có Mac). Dự đoán: 1 người đạt một phần trần 115 token/s; khi thêm người, thông lượng tổng tăng ít hơn nhiều so với vLLM nếu server xử lý các yêu cầu gần như tuần tự. Bảng của bạn trả lời câu này. (c) Với model nhỏ và việc không gấp, có thể; nhưng M3 thường có băng thông 100 GB/s, bằng khoảng 22% của RTX 5060, và Mac là máy làm việc của bạn. Mac hợp để phát triển và thử, PC hợp để phục vụ.

**Liên hệ hệ thống thật:** chọn máy phục vụ theo băng thông bộ nhớ và dung lượng chứa KV, không theo số nhân CPU hay TFLOP quảng cáo.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| TTFT p95 tăng dần theo thời gian đo | Tải vượt trần, hàng đợi không bao giờ cạn | Giảm λ, tăng server, hoặc từ chối sớm; đừng báo một con số cho một bài đo chưa ổn định (Bài 8, 10) |
| Thông lượng không tăng khi thêm người | Server chạy tuần tự (`-np 1`, `OLLAMA_NUM_PARALLEL` chưa đặt) | Đặt số chuỗi song song (Lab 16 Bước 1) |
| Điểm gãy đến sớm hơn `max-num-seqs` | Thiếu KV cache (preemption), hoặc máy sinh tải quá tải | Xem `kv_cache_usage_perc`, `num_preemptions`; giảm `max-model-len`; đo từ máy khác (Bài 7) |
| `out of memory` khi khởi động vLLM | `gpu-memory-utilization` quá cao khi Windows giữ VRAM cho màn hình | Giảm xuống 0,75–0,8 (Lab 16) |
| TPOT tăng mạnh khi prompt dài | Đọc KV mỗi bước lớn hơn đọc trọng số | Rút ngắn ngữ cảnh, truy xuất ít đoạn hơn (Bài 6) |
| Prefix cache không có tác dụng | Phần thay đổi (ngày giờ, tên người dùng) nằm ở đầu prompt | Đặt phần cố định lên đầu, phần thay đổi xuống cuối (Bài 9) |
| Báo cáo dùng trung bình độ trễ | Trung bình che phần đuôi | Báo p50, p95, p99 và số mẫu (Bài 4) |
| "Chịu được X yc/s" đo bằng vòng đóng | Coordinated omission | Đo vòng mở ở 30%, 70%, 110% trần (Bài 8) |
| So chi phí tự host với API mà quên mức bận | Chi phí cố định chia cho số token thật | Tính ở mức bận thực tế, cộng công vận hành (Bài 11) |
| Server chết, cả tính năng chết theo | Không có timeout, không có đường dự phòng | Timeout hai tầng, dự phòng sang API hoặc luật (Bài giảng 2 mục 6; tuần 23) |

## Câu hỏi tự kiểm tra

Mười hai câu: Câu 1–5 bám Bài giảng 1, Câu 6–10 bám Bài giảng 2, Câu 11–12 bám Lab 16. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng. Mọi con số trong đáp án đã kiểm bằng python ở các file của tuần.

### Câu 1. Prefill và decode khác nhau thế nào về thứ chặn tốc độ? Chỉ số nào người dùng chat cảm nhận rõ nhất?

Nối với: Bài giảng 1 mục 1–2.

**Đáp án mẫu.** Prefill xử lý cả prompt trong một lượt: nhiều token nhân với cùng trọng số, cường độ số học cao, thường bị chặn bởi tính toán. Decode sinh một token mỗi bước và mỗi bước phải đọc lại toàn bộ trọng số, nên bị chặn bởi băng thông bộ nhớ. Người dùng chat cảm nhận TTFT rõ nhất (khoảng trống trước chữ đầu); TPOT chỉ quan trọng khi nó chậm hơn tốc độ đọc.

### Câu 2. Vì sao thêm người vào một bước decode gần như không làm bước đó chậm đi? Giới hạn của lập luận này là gì?

Nối với: Bài giảng 1 mục 2; Bài tập 5, 6.

**Đáp án mẫu.** Mỗi bước phải đọc 3,08 GB trọng số dù phục vụ 1 hay 32 người; phần tính cho mỗi người thêm chỉ khoảng 0,08 ms so với 6,88 ms đọc trọng số. Giới hạn: (1) đến khoảng B* ≈ 86 thì phần tính bằng phần đọc; (2) mỗi người thêm còn mang KV phải đọc mỗi bước, với ngữ cảnh dài phần này vượt cả trọng số; (3) VRAM chỉ chứa được KV cho một số chuỗi nhất định.

### Câu 3. Continuous batching khác static batching ở đâu, và vì sao khác biệt lớn nhất nằm ở độ trễ chứ không chỉ ở thông lượng?

Nối với: Bài giảng 1 mục 3.

**Đáp án mẫu.** Static batching chạy cả lô tới khi yêu cầu dài nhất xong; continuous batching xếp lịch từng bước, cho yêu cầu xong rời lô ngay và yêu cầu mới vào ngay. Ở tải vừa, cả hai theo kịp nhu cầu nên thông lượng gần nhau, nhưng với static, người hỏi câu ngắn phải chờ người hỏi câu dài: p50 E2E 12,2 s so với 1,26 s trong mô phỏng ở 2 yc/s. Ở tải cao, static còn không theo kịp nhu cầu nên hàng đợi dài mãi.

### Câu 4. Tính KV mỗi token của Qwen2.5-1.5B. Vì sao cấp phát KV liền khối theo `max_model_len` lãng phí, và PagedAttention sửa điều đó thế nào?

Nối với: Bài giảng 1 mục 4.

**Đáp án mẫu.** 2 (K, V) × 28 lớp × 2 KV head × 128 × 2 byte = 28 KiB mỗi token. Cấp liền khối phải giữ chỗ cho độ dài tối đa ngay từ đầu, trong khi đa số yêu cầu ngắn hơn nhiều: với 32 yêu cầu dài 150–900 token và `max_model_len` 4096, 88% chỗ bị bỏ trống. PagedAttention cấp KV theo khối 16 token khi cần, có bảng ánh xạ vị trí logic sang khối vật lý, nên chỉ lãng phí phần lẻ của khối cuối (khoảng 1%), và các chuỗi chung tiền tố có thể dùng chung khối.

### Câu 5. Prefix caching chỉ có tác dụng khi nào? Cho một ví dụ cách viết prompt làm mất nó.

Nối với: Bài giảng 1 mục 5; Bài tập 9.

**Đáp án mẫu.** Khi nhiều yêu cầu có cùng một đoạn đầu prompt giống hệt nhau từng token (system prompt, hướng dẫn, ví dụ mẫu). Chèn thông tin thay đổi lên đầu (ngày giờ, tên người dùng, mã ticket) làm mọi yêu cầu khác nhau ngay từ token đầu, cache không bao giờ trúng. Đặt phần cố định ở đầu, phần thay đổi ở cuối.

### Câu 6. Bạn chỉ có PC Windows, không muốn cài WSL2. Chọn server nào, đặt núm nào để phục vụ 8 người cùng lúc?

Nối với: Bài giảng 2 mục 1; Lab 16 Bước 1.

**Đáp án mẫu.** llama-server (llama.cpp bản CUDA) hoặc Ollama, vì vLLM cần Linux. llama-server: `-np 8` cho 8 slot song song, `-c` bằng 8 lần ngữ cảnh mỗi slot cần (ví dụ 32768 cho 4096 mỗi slot), `-ngl 99` để mọi lớp nằm trên GPU. Ollama: biến môi trường `OLLAMA_NUM_PARALLEL=8`. Cả hai đều có API kiểu OpenAI nên code client không đổi.

### Câu 7. Muốn đo TTFT thì phải gọi server thế nào? Vì sao đếm chunk có thể cho TPOT sai?

Nối với: Bài giảng 2 mục 2.

**Đáp án mẫu.** Phải gọi với `stream: true` và ghi thời điểm nhận mẩu `delta` có nội dung đầu tiên; không stream thì chỉ thấy E2E. Một chunk có thể chứa nhiều token, nên chia thời gian cho số chunk cho TPOT lớn hơn thật; dùng `usage.completion_tokens` khi server hỗ trợ `stream_options.include_usage`.

### Câu 8. Ba metric nào trong `/metrics` của vLLM báo sớm nhất rằng server sắp quá tải, và mỗi cái nói gì?

Nối với: Bài giảng 2 mục 3.

**Đáp án mẫu.** `vllm:num_requests_waiting` tăng liên tục: yêu cầu đến nhanh hơn tốc độ xử lý. `vllm:kv_cache_usage_perc` gần 1 cùng `vllm:num_preemptions` tăng: hết chỗ KV, server phải đẩy chuỗi ra và tính lại. `vllm:request_queue_time_seconds` (hoặc TTFT p95) tăng trong khi `inter_token_latency` gần như không đổi: thời gian đang mất ở hàng đợi chứ không ở tính toán.

### Câu 9. Coordinated omission là gì? Cho một ví dụ con số bị đẹp hơn thật vì nó.

Nối với: Bài giảng 2 mục 4; Bài tập 8.

**Đáp án mẫu.** Là lỗi đo khi bộ sinh tải tự chậm lại theo hệ thống đang chậm, nên không bao giờ đo được lúc yêu cầu dồn tới. Vòng đóng 16 người không bao giờ có quá 16 yêu cầu trong hệ, nên báo TTFT p95 47 ms ở 12,5 yc/s; trong khi người dùng thật đến theo vòng mở, và ở 20 yc/s server giả cho TTFT p95 gần 4 s và còn tăng.

### Câu 10. Theo luật Little, server có tối đa 16 chuỗi chạy cùng lúc, mỗi yêu cầu mất 1,3 s, chịu được tối đa bao nhiêu yêu cầu/s? Vì sao nên quy hoạch ở 70% con số đó?

Nối với: Bài giảng 2 mục 5.

**Đáp án mẫu.** λ_max ≈ 16 / 1,3 ≈ 12,3 yêu cầu/s. Gần trần, thời gian chờ tăng theo 1 / (1 − ρ): theo mô hình M/M/1 với trần 12,6 yc/s, chờ 185 ms ở 70% nhưng 714 ms ở 90% và 1,5 s ở 95%. Tải thật lại dao động quanh trung bình, nên cần dư địa để các đợt dồn ngắn không đẩy hệ thống sang vùng bùng nổ.

### Câu 11. Ở Lab 16, bảng vòng đóng có điểm gãy ở 8 người trong khi `--max-num-seqs` là 16. Kể ba nghi phạm và cách kiểm từng cái.

Nối với: Lab 16 Bước 4–5, Nếu bị kẹt.

**Đáp án mẫu.** (1) Thiếu KV cache: `kv_cache_usage_perc` gần 1 và `num_preemptions` tăng; giảm `max-model-len` hoặc dùng model nhỏ hơn. (2) Máy sinh tải quá tải hoặc giới hạn kết nối của client: CPU 100% trên máy chạy `tai_thu.py`; chạy từ máy khác. (3) Server không thật sự song song (llama-server với `-np` nhỏ hơn bạn tưởng, Ollama chưa đặt `OLLAMA_NUM_PARALLEL`): xem log khởi động và `num_requests_running` lúc tải.

### Câu 12. Bạn có bảng đo và giá API. Viết khung một đoạn khuyến nghị "tự host hay API" cho tính năng phân loại ticket, chỉ ra các con số cần điền.

Nối với: Lab 16 Bước 6; Bài giảng 2 mục 6; Bài tập 11.

**Đáp án mẫu.** "Giờ cao điểm ___ ticket/giờ = ___ yc/s, mỗi ticket ___ token output. Một server RTX 5060 đạt trần ___ yc/s (vòng đóng, ___ người), E2E p95 ___ s ở 70% trần (vòng mở), đạt SLO ___ s. Cần ___ server cho N+1. Mức bận trung bình tháng ___%, chi phí ___ đồng mỗi triệu token so với API ___ USD (tra ngày ___). Độ chính xác trên bộ test ___: model tự host ___%, API ___%. Khuyến nghị: ___, vì ___." Thiếu dòng độ chính xác thì khuyến nghị chưa đủ: rẻ mà sai nhiều thì không rẻ.

## Nguồn đọc thêm

Các link dưới đây đã được mở hoặc kiểm qua kết quả tìm kiếm ngày 20/11/2026. Mỗi dòng ghi nên đọc phần nào và dùng cho câu nào.

- [Kwon và cộng sự — Efficient Memory Management for Large Language Model Serving with PagedAttention (arXiv 2309.06180)](https://arxiv.org/abs/2309.06180): đọc phần tóm tắt và mục về quản lý KV theo khối; tóm tắt báo thông lượng tăng 2–4 lần so với FasterTransformer và Orca ở cùng độ trễ (Câu 4).
- [vLLM — Releases](https://github.com/vllm-project/vllm/releases): xem bản mới nhất và cách cài (`pip install vllm` cho wheel CUDA 13.0, `uv pip install vllm --torch-backend=auto`) trước khi làm Lab 16 (Câu 6).
- [vLLM — tài liệu cài đặt cho GPU CUDA](https://github.com/vllm-project/vllm/blob/main/docs/getting_started/installation/gpu.cuda.inc.md): phần cài bằng `uv`, ghi chú Blackwell cần CUDA từ 12.8 (Lab 16 Bước 1).
- [Diễn đàn vLLM — Field Report: AWQ on RTX 5060 Ti (SM_120)](https://discuss.vllm.ai/t/field-report-awq-on-rtx-5060-ti-sm-120-blackwell-awq-marlin-triton-attn-working/2463): báo cáo người dùng chạy vLLM trên card cùng kiến trúc trong WSL2, với `--attention-backend TRITON_ATTN`. Đây là báo cáo của người dùng, không phải tài liệu chính thức (Lab 16, Nếu bị kẹt).
- [vLLM — Metrics design](https://docs.vllm.ai/en/v0.11.2/design/metrics/): danh sách metric `vllm:` và ý nghĩa; bản tài liệu là v0.11.2, kiểm lại tên trên bản bạn cài (Câu 8).
- [NVIDIA AIPerf — Server Metrics Reference](https://docs.nvidia.com/aiperf/server-metrics/ai-perf-server-metrics-reference): bảng đối chiếu TTFT, ITL, hàng đợi giữa vLLM, SGLang, TensorRT-LLM; cách tách E2E thành hàng đợi + prefill + decode (Câu 8, 11).

