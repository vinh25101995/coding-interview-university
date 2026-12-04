# Tuần 12 — Kiến trúc hiện đại và inference

## Tổng quan tuần 12

Tuần 10 bạn viết được một GPT nhỏ, tuần 11 bạn đo được nó chạy nhanh đến đâu. Tuần này bạn trả lời hai câu hỏi tiếp theo: các LLM mở hiện nay như Llama, Mistral, Mixtral, DeepSeek khác GPT của bạn ở những chi tiết nào; và khi đã train xong, làm sao sinh văn bản nhanh và tốn ít bộ nhớ. Ở Lab 8a, bạn tự gắn từng chi tiết kiến trúc vào `model_modern.py` (mở rộng từ `model.py` của Lab 5) rồi so loss; ở Lab 8b, bạn viết KV cache và đo token/giây khi có và không có cache. Model của bạn nhỏ, nhưng các khối bạn viết là cùng loại có trong model card của các model mở.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Kể được bốn chỗ một model kiểu Llama khác GPT của Lab 5: RoPE thay cho position embedding học được, RMSNorm thay cho LayerNorm, SwiGLU thay cho MLP GELU, GQA thay cho multi-head attention đầy đủ. Mỗi chỗ nói được một câu "vì sao đổi".
2. Giải thích MoE bằng bốn từ: router, top-k, cân bằng tải, tham số active. Phân biệt được tổng số tham số (quyết định VRAM để chứa model) với số tham số active mỗi token (quyết định FLOPs mỗi token).
3. Tính bộ nhớ KV cache bằng tay theo 2 · n\_layer · n\_kv\_head · head\_dim · số token · số byte mỗi số. Ví dụ: Llama 3 8B có 32 lớp, 8 KV head, head\_dim 128; ở bf16 (2 byte) mỗi token tốn 2 · 32 · 8 · 128 · 2 = 131.072 byte = 128 KiB, nên 8.192 token tốn 1 GiB. Chỉ ra GQA làm con số này nhỏ đi bao nhiêu lần so với khi mọi head đều có K, V riêng.
4. Đổi temperature, top-k, top-p trên cùng một prompt và mô tả được chữ sinh ra thay đổi theo hướng nào. Giải thích được vì sao temperature tiến về 0 thì gần như greedy.
5. Lab 8a: gắn RMSNorm, SwiGLU, RoPE, GQA, MoE vào GPT nhỏ, train cùng số bước trên cùng dữ liệu, ghi val loss và số tham số của mỗi biến thể vào một bảng.
6. Lab 8b: viết KV cache và sampling, đo token/giây khi có và không có cache ở vài độ dài sinh, và giải thích vì sao khoảng cách lớn dần khi chuỗi dài ra.
7. Nói được quantization int8/int4 và speculative decoding đổi cái gì lấy cái gì: bộ nhớ, tốc độ, chất lượng.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| GPT 13,9M tham số, `model.py`, `GPTConfig`, `CausalSelfAttention` | Tuần 10, Bài giảng 1 và Lab 5 | Lab 8a mở rộng file này thành model\_modern.py và thay từng khối; Lab 8b thêm KV cache vào attention |
| Attention: Q, K, V, causal mask, nhiều head | Tuần 10 | RoPE xoay Q, K; GQA cho nhiều head Q dùng chung K, V; KV cache giữ K, V cũ |
| Vòng lặp train, AdamW, warmup + cosine, train.bin, val.bin | Tuần 8, tuần 10 Lab 5 | Giữ nguyên để so loss công bằng giữa các biến thể |
| Script bench token/giây, MFU, VRAM đỉnh | Tuần 11, Lab 7 | Đo token/giây khi sinh văn bản trong Lab 8b |
| bf16, autocast, số byte mỗi kiểu số | Tuần 11, Bài giảng 2 | Tính bộ nhớ KV cache; hiểu int8/int4 tiết kiệm bao nhiêu |
| FLOPs ≈ 2·N mỗi token khi sinh | Tuần 11, Bản đồ khái niệm | So FLOPs của MoE theo tham số active |
| Softmax trên logits, lấy mẫu một token | Hàm `generate` của Lab 5, tuần 10 | Temperature, top-k, top-p đều là phép biến đổi trên softmax của logits |

Tuần này giả định bạn có `model.py` của Lab 5 chạy được và script bench của Lab 7. Nếu chưa có, làm xong trước buổi 2, vì cả hai lab đều sửa và đo đúng code đó.

### Bản đồ khái niệm

| Khái niệm tuần này | Nối từ tuần 10–11 | Dùng lại ở tuần 13 (LLM mở và LoRA) và sau |
| --- | --- | --- |
| RoPE | Position embedding học được trong GPT Lab 5 | Đọc `rope_theta` trong config của model mở; hiểu vì sao kéo dài ngữ cảnh cần chỉnh RoPE |
| RMSNorm | LayerNorm trong Block của Lab 5 | Nhận ra lớp norm khi in cấu trúc model mở |
| SwiGLU | MLP GELU, tham số ≈ 12·L·d² | Biết các ma trận gate, up, down của MLP là chỗ LoRA hay gắn vào |
| GQA / MQA | Nhiều head trong `CausalSelfAttention` | Đọc `num_key_value_heads` trong config; ước lượng KV cache của model mở |
| MoE: router, top-k, cân bằng tải, tham số active | Đếm tham số và FLOPs ≈ 6·N, 2·N của tuần 11 | Đọc model card Mixtral, DeepSeek: phân biệt tổng tham số với tham số active |
| KV cache và công thức bộ nhớ | SDPA, VRAM đỉnh của Lab 7 | Chọn độ dài ngữ cảnh vừa card 8 GB khi chạy model mở |
| Temperature, top-k, top-p | Hàm `generate` của Lab 5 | Chỉnh tham số sinh khi chạy và đánh giá model sau fine-tune |
| Batching khi sinh | Batch size khi train | Chạy nhiều prompt đánh giá một lượt |
| Quantization int8/int4 | bf16, số byte mỗi tham số ở tuần 11 | Nạp model mở lượng tử hoá để vừa VRAM, nền cho QLoRA |
| Speculative decoding | Token/giây, model nhỏ và model lớn | Hiểu các tuỳ chọn tăng tốc trong công cụ chạy model |

### Lịch bốn buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bài giảng 1: RoPE, GQA/MQA, SwiGLU, RMSNorm, MoE. Viết từng khối riêng và kiểm tra shape đầu vào, đầu ra | MacBook | Bài giảng 1 | Các khối mới chạy qua test shape, bảng số tham số mỗi khối | 3 |
| 2 | Lab 8a: gắn RMSNorm, SwiGLU, RoPE, GQA, MoE vào `model_modern.py`, train từng biến thể cùng số bước, cùng dữ liệu, ghi val loss | PC (train), MacBook (bảng, đồ thị) | Hướng dẫn Lab 8a | Bảng val loss và số tham số mỗi biến thể, 3–5 câu nhận xét | 3 |
| 3 | Bài giảng 2: KV cache, sampling, batching, quantization, speculative decoding. Lab 8b phần đầu: viết KV cache, kiểm tra kết quả khớp bản không cache | PC | Bài giảng 2 + Hướng dẫn Lab 8b | Bản sinh có cache cho cùng token như bản không cache khi greedy | 3 |
| 4 | Lab 8b phần sau: đo token/giây có và không có cache, thử temperature, top-k, top-p. Làm bài tập và câu hỏi tự kiểm tra, viết README | PC (lab), MacBook (bài tập) | Hướng dẫn lab + mục Bài tập + Câu hỏi tự kiểm tra | Bảng token/giây, mẫu chữ sinh ở vài cấu hình sampling, README | 3 |

Mẹo phân bổ: ở buổi 2, chạy bản gốc của Lab 5 lại trước với đúng số bước và seed sẽ dùng cho các biến thể, để có mốc so sánh; chỉ đổi một khối mỗi lần thì mới biết khối nào làm loss thay đổi. Với MoE, ghi cả tổng tham số lẫn tham số active, vì so loss của hai model khác cỡ dễ gây hiểu nhầm. Số đo token/giây của Lab 8b lấy trên PC và dùng lại cách đo của Lab 7; so token/giây giữa CUDA và MPS không có ý nghĩa vì phần cứng và kernel khác nhau.

### Sản phẩm nộp cuối tuần

- Các khối RMSNorm, SwiGLU, RoPE, GQA, MoE trong `model_modern.py`, mỗi khối bật tắt được bằng một trường của `ModernConfig` (kế thừa `GPTConfig`).
- Bảng của Lab 8a: mỗi dòng một biến thể, có tổng tham số, tham số active (với MoE), val loss sau cùng số bước, kèm vài câu nhận xét.
- Bảng của Lab 8b: token/giây có và không có KV cache ở vài độ dài sinh, kèm bộ nhớ KV cache tính bằng tay theo công thức.
- Vài mẫu chữ sinh từ cùng một prompt với các mức temperature, top-k, top-p khác nhau.
- README cho hai lab, đã commit lên repo.
- Lời giải bài tập và đáp án câu hỏi tự kiểm tra, tự chấm.

## Bài giảng 1 — Kiến trúc LLM hiện đại

Mục tiêu: biết chính xác năm chỗ mà Llama, Qwen, Mistral, DeepSeek khác với `model.py` của tuần 10, và tự đếm được tham số, bộ nhớ của từng chỗ. Không có gì ở đây là "phép màu": mỗi thay đổi là vài dòng sửa trong một class bạn đã viết. Bài đi qua RMSNorm, SwiGLU, RoPE, MQA/GQA, rồi Mixture-of-Experts (MoE) và cách giữ các expert làm việc đều nhau. Cuối bài, bạn đếm lại N của GPT tuần 10 sau khi sửa.

Mọi code dưới đây dùng numpy và đã chạy thật. Các đoạn sửa `model.py` viết bằng PyTorch để bạn chép vào Lab; chúng chưa chạy ở môi trường viết bài (không có PyTorch), còn bản numpy tương đương ngay dưới đã chạy.

### 1. Từ GPT tuần 10 tới Llama: năm chỗ sửa trong model.py

**Vì sao cần:** mở `config.json` của bất kỳ model mở nào, bạn sẽ gặp `rms_norm_eps`, `hidden_act: silu`, `rope_theta`, `num_key_value_heads`, `num_experts_per_tok`. Không biết các chữ này ứng với dòng code nào thì không đọc được model, cũng không ước lượng được nó cần bao nhiêu RAM.

**Trực giác:** khung vẫn y như tuần 10: embedding → L Block (pre-norm, attention, FFN, residual) → norm cuối → lm\_head. Bài [LLaMA](https://arxiv.org/abs/2302.13971) (Touvron và cộng sự, 2023, mục 2.2) chỉ ghi ba thay đổi so với Transformer gốc: pre-norm bằng RMSNorm (lấy ý từ GPT-3), SwiGLU thay ReLU (lấy từ PaLM) với hidden 2/3 · 4d thay vì 4d, và bỏ position embedding tuyệt đối để dùng rotary embedding (RoPE, lấy từ GPT-Neo) ở mỗi lớp. Các model sau thêm GQA và MoE.

| Thành phần | model.py tuần 10 | Kiến trúc hiện đại | Sửa class nào | Mục |
| --- | --- | --- | --- | --- |
| Chuẩn hoá | `nn.LayerNorm`, có γ và β, pre-norm | RMSNorm, chỉ có γ, vẫn pre-norm | `Block.ln1`, `Block.ln2`, `GPT.ln_f` | 2 |
| FFN | Linear d→4d, GELU, Linear 4d→d, có bias | SwiGLU 3 ma trận, hidden ≈ 8d/3, không bias | `FeedForward` | 3 |
| Vị trí | `pos_emb` học được, cộng vào input một lần | RoPE xoay q và k trong mọi lớp, không tham số | `GPT.pos_emb`, `CausalSelfAttention.forward` | 4 |
| K, V | mỗi head một cặp K, V (MHA), `qkv` không bias | GQA: nhiều head Q dùng chung một cặp K, V | `CausalSelfAttention.qkv` | 5 |
| FFN thưa | không có | MoE: router chọn top-k expert cho mỗi token | `FeedForward` → `MoE` | 6–7 |

Bài LLaMA không nhắc GQA; Bảng 2 của nó chỉ có số head. Llama 3 mới dùng GQA với 8 KV head ở cả ba cỡ (mục 8).

**Ví dụ số tính tay:** LLaMA-7B theo [config.json](https://huggingface.co/huggyllama/llama-7b/raw/main/config.json): d = 4096, L = 32, V = 32.000, hidden FFN h = 11.008, lm\_head không dùng chung với embedding.

1. Attention mỗi Block: 4 ma trận d × d (q, k, v, o), không bias: 4 × 4096² = 67.108.864.
2. SwiGLU mỗi Block: 3 ma trận d × h: 3 × 4096 × 11.008 = 135.266.304.
3. Hai RMSNorm: 2 × 4096 = 8.192. Cộng: 202.383.360 mỗi Block, nhân 32 = 6.476.267.520.
4. Embedding và lm\_head: 2 × 32.000 × 4096 = 262.144.000. Thêm RMSNorm cuối 4096. Tổng ≈ 6,74 tỷ, khớp "6.7B" ở Bảng 2 của bài LLaMA.

**Công thức** (model kiểu Llama, không bias, không tie, h là hidden FFN):

```latex
N = L\,(4d^2 + 3dh + 2d) + d + 2Vd
```

So với tuần 10 (N ≈ 12 L d² + V d + T d): ma trận FFN thành 3dh thay cho 8d², hết số hạng T·d của `pos_emb`, và mỗi norm còn d thay vì 2d.

**Code** (python thuần):

```python
# Đếm tham số LLaMA-7B từ config.json (huggyllama/llama-7b) theo kiến trúc mới
d, L, V, h, n_head = 4096, 32, 32000, 11008, 32
attn = 4 * d * d                 # q, k, v, o: không bias
mlp = 3 * d * h                  # SwiGLU: W1, W3 (d->h), W2 (h->d), không bias
norm = 2 * d                     # 2 RMSNorm mỗi Block, mỗi cái chỉ có d hệ số
per_layer = attn + mlp + norm
emb = V * d                      # tok_emb; không có pos_emb vì dùng RoPE
head = V * d                     # lm_head riêng (tie_word_embeddings = false)
N = L * per_layer + d + emb + head   # + RMSNorm cuối
print(f"moi Block: attn={attn:,}  mlp={mlp:,}  norm={norm:,}  -> {per_layer:,}")
print(f"N = {N:,}  (~{N/1e9:.2f} ty; Bang 2 cua bai LLaMA ghi 6.7B)")
print(f"hidden MLP: 2/3*4d = {2/3*4*d:.2f}; config dung {h} = {h//256} x 256")
```

Kết quả thật:

```bash
moi Block: attn=67,108,864  mlp=135,266,304  norm=8,192  -> 202,383,360
N = 6,738,415,616  (~6.74 ty; Bang 2 cua bai LLaMA ghi 6.7B)
hidden MLP: 2/3*4d = 10922.67; config dung 11008 = 43 x 256
```

2/3 · 4d = 10.922,67 không phải số nguyên. Config dùng 11.008, đúng bằng bội của 256 gần nhất phía trên; số chia hết cho lũy thừa của 2 giúp nhân ma trận trên GPU chạy gọn hơn.

**Liên hệ LLM:** công thức trên đếm được hầu hết model dense hiện nay chỉ từ `config.json`. Hai chỗ cần để ý: model có bias ở qkv (Qwen2.5 có, mục 8) thì cộng thêm, và model có `tie_word_embeddings: true` thì bỏ một số hạng V·d.

### 2. RMSNorm: LayerNorm bỏ bước trừ trung bình

**Vì sao cần:** norm nằm trước mọi sub-layer, nên chạy 2L + 1 lần cho mỗi token. LayerNorm phải tính hai thống kê (trung bình và độ lệch chuẩn) rồi còn cộng bias. [Zhang và Sennrich (2019)](https://arxiv.org/abs/1910.07467) hỏi: bước nào thật sự cần?

**Trực giác:** LayerNorm làm hai việc: dời tâm (trừ μ) và co giãn (chia σ). Bài báo cho rằng phần co giãn mới là lý do LayerNorm giúp train ổn định: nó làm đầu ra không đổi khi input bị nhân lên một hệ số. RMSNorm bỏ dời tâm, chỉ chia cho căn của trung bình bình phương (RMS). Bài báo báo cáo thời gian chạy giảm 7%–64% tùy model, chất lượng tương đương LayerNorm. Mức 64% là của biến thể pRMSNorm trên một model order-embedding; với Transformer, mức giảm chỉ khoảng 7–9%. Llama dùng bản không có bias, nên mỗi norm chỉ còn vector γ.

**Ví dụ số tính tay:** x = (1, 2, 3, 6), γ = 1, bỏ qua eps.

1. LayerNorm: μ = 3. x − μ = (−2, −1, 0, 3). Phương sai = (4 + 1 + 0 + 9) / 4 = 3,5, σ ≈ 1,871. Kết quả ≈ (−1,069; −0,535; 0; 1,604).
2. RMSNorm: RMS = √((1 + 4 + 9 + 36) / 4) = √12,5 ≈ 3,536. Kết quả ≈ (0,283; 0,566; 0,849; 1,697). Các số vẫn cùng dấu, không bị kéo về trung bình 0.
3. Nhân x lên 5: RMS cũng nhân 5, thương không đổi. Cộng 10 vào x: LayerNorm không đổi (μ hút mất số 10), RMSNorm thì đổi.

**Công thức** (công thức 2–4 của bài báo; n = d là số chiều, g là γ):

```latex
\text{LayerNorm: } \bar a_i = \frac{a_i - \mu}{\sigma} g_i + b_i, \quad \mu = \frac{1}{n}\sum_i a_i, \quad \sigma = \sqrt{\frac{1}{n}\sum_i (a_i-\mu)^2}
```

```latex
\text{RMSNorm: } \bar a_i = \frac{a_i}{\mathrm{RMS}(a)} g_i, \quad \mathrm{RMS}(a) = \sqrt{\frac{1}{n}\sum_i a_i^2}
```

Thay vào `model.py`: LayerNorm có 2d tham số (g và b), RMSNorm có d. GPT tuần 10 có 13 norm (2 mỗi Block × 6 + `ln_f`), nên bớt 13 × 384 = 4.992 tham số: nhỏ, lợi ích chính là tốc độ, không phải bộ nhớ.

**Sửa từ model.py này** (PyTorch, chép vào Lab): thêm class mới, rồi thay ba chỗ `nn.LayerNorm(cfg.n_embd)` (`ln1`, `ln2` trong `Block`, `ln_f` trong `GPT`) bằng `RMSNorm(cfg.n_embd)`.

```python
class RMSNorm(nn.Module):
    def __init__(self, d, eps=1e-5):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(d))   # chỉ có γ, không có β

    def forward(self, x):
        rms_inv = torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps)
        return x * rms_inv * self.weight
```

**Code** (numpy, đã chạy):

```python
import numpy as np

def layernorm(x, g, b, eps=1e-5):          # nn.LayerNorm của tuần 10
    mu = x.mean(-1, keepdims=True)
    var = ((x - mu) ** 2).mean(-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps) * g + b

def rmsnorm(x, g, eps=1e-5):               # RMSNorm: bỏ bước trừ trung bình, bỏ b
    rms = np.sqrt((x ** 2).mean(-1, keepdims=True) + eps)
    return x / rms * g

x = np.array([1.0, 2.0, 3.0, 6.0])
d = x.size
g, b = np.ones(d), np.zeros(d)
np.set_printoptions(precision=4, suppress=True)
print("LayerNorm:", layernorm(x, g, b))
print("RMSNorm  :", rmsnorm(x, g))

# tính chất bất biến
print("RMS(5x)  :", rmsnorm(5 * x, g), " <- giữ nguyên khi nhân x lên 5")
print("RMS(x+10):", rmsnorm(x + 10, g), " <- đổi khi cộng 10")
print("LN(x+10) :", layernorm(x + 10, g, b), " <- LayerNorm không đổi")

# đếm tham số norm trong GPT tuần 10: 2 norm mỗi Block x 6 Block + ln_f = 13 norm
n_norm, D = 2 * 6 + 1, 384
print(f"LayerNorm: {n_norm} x 2d = {n_norm*2*D:,}   RMSNorm: {n_norm} x d = {n_norm*D:,}   "
      f"bot {n_norm*D:,} tham so")
```

Kết quả thật:

```bash
LayerNorm: [-1.069  -0.5345  0.      1.6036]
RMSNorm  : [0.2828 0.5657 0.8485 1.6971]
RMS(5x)  : [0.2828 0.5657 0.8485 1.6971]  <- giữ nguyên khi nhân x lên 5
RMS(x+10): [0.8375 0.9137 0.9898 1.2182]  <- đổi khi cộng 10
LN(x+10) : [-1.069  -0.5345  0.      1.6036]  <- LayerNorm không đổi
LayerNorm: 13 x 2d = 9,984   RMSNorm: 13 x d = 4,992   bot 4,992 tham so
```

**Liên hệ LLM:** dòng `rms_norm_eps` trong config chính là `eps` ở trên: 1e-6 ở LLaMA-7B, Qwen2.5-7B, DeepSeek-V3; 1e-5 ở Mixtral. Khi đọc trọng số của một model kiểu Llama, mỗi norm chỉ có một tensor `weight` dài d, không có `bias`: đó là dấu hiệu nhận ra RMSNorm.

### 3. SwiGLU: FFN có cổng, hidden 8d/3

**Vì sao cần:** FFN chiếm khoảng 2/3 tham số của mỗi Block (8d² trên 12d²). Cải thiện nó mà không tốn thêm tham số là lợi ngay. [Shazeer (2020)](https://arxiv.org/abs/2002.05202) thử nhiều biến thể GLU trong FFN của Transformer và thấy một số biến thể cho chất lượng tốt hơn ReLU và GELU.

**Trực giác:** FFN tuần 10 là "mở rộng, bật tắt bằng GELU, thu lại". GLU tách thành hai nhánh song song từ cùng x: nhánh cổng xW₁ qua SiLU (Swish với β = 1, SiLU(z) = z · σ(z)), nhánh giá trị xW₃ không qua hàm nào. Nhân từng phần tử: cổng quyết định mỗi chiều của giá trị được cho qua bao nhiêu. Cái giá là ba ma trận thay vì hai. Bài báo giữ tổng tham số và phép tính bằng cách giảm hidden còn 2/3: với d\_model = 768, FFN thường dùng d\_ff = 3072, các biến thể GLU dùng 2048, và bỏ bias.

**Ví dụ số tính tay:**

1. Đếm tham số (không bias): MLP 4d có d · 4d + 4d · d = 8d². SwiGLU có 3 · d · h. Cho bằng nhau: 3dh = 8d², nên h = 8d/3 = (2/3) · 4d. Với d = 384 của tuần 10: h = 1024, và 3 × 384 × 1024 = 1.179.648 = 8 × 384².
2. Chạy một token, d = h = 2: x = (1, −1), W₁ = I, W₃ = \[\[2, 1\], \[1, 2\]\], W₂ = I. Nhánh cổng xW₁ = (1, −1), SiLU → (1 · 0,731; −1 · 0,269) = (0,731; −0,269). Nhánh giá trị xW₃ = (1 · 2 + (−1) · 1; 1 · 1 + (−1) · 2) = (1, −1).
3. Nhân từng phần tử: (0,731 × 1; −0,269 × −1) = (0,731; 0,269). Chiều thứ hai có cổng âm nhưng giá trị cũng âm, nên tích dương: GLU biểu diễn được tương tác nhân giữa hai hướng mà một hàm kích hoạt đơn không có.

**Công thức** (công thức 6 của bài báo, ⊗ là nhân từng phần tử; bài đặt tên W, V, W₂, ở đây gọi W₁, W₃, W₂ như code Llama):

```latex
\mathrm{FFN}_{\mathrm{SwiGLU}}(x) = \big(\mathrm{SiLU}(xW_1) \otimes xW_3\big)\,W_2, \qquad \mathrm{SiLU}(z) = z\,\sigma(z)
```

```latex
3\,d\,h = 8\,d^2 \;\Rightarrow\; h = \tfrac{2}{3}\cdot 4d = \tfrac{8d}{3}
```

**Sửa từ model.py này** (PyTorch, chép vào Lab): thay toàn bộ `FeedForward`. Hidden 1024 với d = 384; bỏ bias như bài báo. Tên `w1`, `w3`, `w2` là tên đặt trong bài này. Nếu giữ tên `proj` cho `w2` thì vòng init nhỏ hơn (`name.endswith("proj.weight")`) vẫn áp dụng; đặt tên khác thì phải sửa vòng đó.

```python
class FeedForward(nn.Module):             # SwiGLU, thay cho GELU MLP
    def __init__(self, cfg: GPTConfig):
        super().__init__()
        h = 8 * cfg.n_embd // 3                       # 384 -> 1024
        self.w1 = nn.Linear(cfg.n_embd, h, bias=False)  # nhánh cổng
        self.w3 = nn.Linear(cfg.n_embd, h, bias=False)  # nhánh giá trị
        self.proj = nn.Linear(h, cfg.n_embd, bias=False)  # W2, giữ tên proj
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, x):
        return self.drop(self.proj(F.silu(self.w1(x)) * self.w3(x)))
```

**Code** (numpy, đã chạy; GELU dùng bản xấp xỉ tanh):

```python
import numpy as np
rng = np.random.default_rng(0)

def gelu(z):        # xấp xỉ tanh, như F.gelu(approximate="tanh")
    return 0.5 * z * (1 + np.tanh(np.sqrt(2 / np.pi) * (z + 0.044715 * z**3)))

def silu(z):        # Swish với beta = 1: z * sigmoid(z)
    return z / (1 + np.exp(-z))

# (a) tính tay: d = 2, h = 2
x  = np.array([1.0, -1.0])
W1 = np.array([[1.0, 0.0], [0.0, 1.0]])   # nhánh "cổng"
W3 = np.array([[2.0, 1.0], [1.0, 2.0]])   # nhánh "giá trị"
W2 = np.array([[1.0, 0.0], [0.0, 1.0]])
a, v = x @ W1, x @ W3
print("x@W1 =", a, " silu =", silu(a).round(4), " x@W3 =", v)
print("SwiGLU(x) =", ((silu(a) * v) @ W2).round(4))

# (b) đếm tham số: MLP 4d của tuần 10 và SwiGLU hidden 8d/3
for d in (384, 768, 4096):
    mlp = 2 * d * 4 * d                       # không tính bias
    h = 8 * d // 3
    print(f"d={d}: MLP 4d = {mlp:,}  | SwiGLU h={h}: 3*d*h = {3*d*h:,}")

# (c) chạy thử hai FFN trên cùng batch (d = 384, tuần 10)
d, B = 384, 4
X = rng.normal(size=(B, d))
fc, proj = rng.normal(0, 0.02, (d, 4*d)), rng.normal(0, 0.02, (4*d, d))
h = 8 * d // 3
w1, w3, w2 = (rng.normal(0, 0.02, s) for s in [(d, h), (d, h), (h, d)])
y_gelu = gelu(X @ fc) @ proj
y_swiglu = (silu(X @ w1) * (X @ w3)) @ w2
print("shape:", y_gelu.shape, y_swiglu.shape,
      "| tham so:", fc.size + proj.size, w1.size + w3.size + w2.size)

# (d) tỉ lệ hidden/d trong các config thật
for name, D, H in [("LLaMA-7B", 4096, 11008), ("Llama 3 8B", 4096, 14336),
                   ("Qwen2.5-7B", 3584, 18944)]:
    print(f"{name:11s} h/d = {H/D:.3f}")
```

Kết quả thật:

```bash
x@W1 = [ 1. -1.]  silu = [ 0.7311 -0.2689]  x@W3 = [ 1. -1.]
SwiGLU(x) = [0.7311 0.2689]
d=384: MLP 4d = 1,179,648  | SwiGLU h=1024: 3*d*h = 1,179,648
d=768: MLP 4d = 4,718,592  | SwiGLU h=2048: 3*d*h = 4,718,592
d=4096: MLP 4d = 134,217,728  | SwiGLU h=10922: 3*d*h = 134,209,536
shape: (4, 384) (4, 384) | tham so: 1179648 1179648
LLaMA-7B    h/d = 2.688
Llama 3 8B  h/d = 3.500
Qwen2.5-7B  h/d = 5.286
```

Với d = 384 và 768, 8d/3 là số nguyên nên hai FFN bằng tham số tuyệt đối; d = 768, h = 2048 đúng là cấu hình trong bài Shazeer. Với d = 4096 phải làm tròn, nên chênh vài nghìn.

**Liên hệ LLM:** `hidden_act: "silu"` cùng `intermediate_size` trong config chính là SiLU và h ở trên. Dòng (d) cho thấy 8/3 chỉ là điểm khởi đầu: LLaMA-7B gần 8/3 (2,688), Llama 3 8B dùng 3,5 và Qwen2.5-7B dùng hơn 5. Các nhóm chọn h theo ngân sách tham số họ muốn, không phải để khớp MLP 4d. Vì vậy khi đếm tham số, luôn lấy h từ config, đừng tự nhân 8/3.

### 4. RoPE: mã hoá vị trí bằng phép xoay

**Vì sao cần:** `pos_emb` của tuần 10 là một bảng 256 × 384 học được. Nó có hai vấn đề. Thứ nhất, vị trí 300 không có hàng nào, nên model không chạy được với chuỗi dài hơn lúc train. Thứ hai, nó cho biết vị trí tuyệt đối ("token này ở ô 37"), trong khi điều quan trọng với ngôn ngữ thường là khoảng cách ("từ này đứng trước từ kia 2 ô"). [RoPE](https://arxiv.org/abs/2104.09864) (Su và cộng sự, 2021) mã hoá vị trí tuyệt đối bằng một ma trận xoay, và nhờ đó tích q·k tự động chỉ còn phụ thuộc vị trí tương đối.

**Trực giác:** ghép các chiều của q thành từng cặp, mỗi cặp là một mũi tên trên mặt phẳng. Token ở vị trí m thì xoay mũi tên cặp i một góc m · θᵢ. Làm y hệt với k ở vị trí n. Tích vô hướng của hai mũi tên chỉ phụ thuộc góc giữa chúng, tức (m − n) · θᵢ: cùng xoay thêm 100 ô thì góc giữa hai mũi tên không đổi. Mỗi cặp dùng một tốc độ xoay khác nhau, từ nhanh (θ₁ = 1 rad mỗi ô) tới rất chậm, giống kim giây, kim phút, kim giờ của đồng hồ. Phép xoay không đổi độ dài vector và không có tham số nào để học. Khác `pos_emb` được cộng một lần vào input, RoPE áp vào q và k ở mọi lớp, không đụng tới v.

**Ví dụ số tính tay** (d = 4, hai cặp):

1. Tốc độ xoay: θ₁ = 10000⁰ = 1; θ₂ = 10000^(−2/4) = 1/100 = 0,01.
2. q = (1, 0, 1, 0) ở vị trí m = 1. Cặp 1 xoay 1 rad: (cos 1, sin 1) ≈ (0,540; 0,841). Cặp 2 xoay 0,01 rad: ≈ (1,000; 0,010). Độ dài vẫn là √2.
3. q = k = (1, 0, 1, 0), m = 3, n = 1: hai mũi tên cặp 1 lệch nhau 2 · 1 = 2 rad, cặp 2 lệch 2 · 0,01 = 0,02 rad. q · k = cos 2 + cos 0,02 ≈ −0,416 + 1,000 = 0,584. Đổi thành m = 103, n = 101: độ lệch vẫn 2 và 0,02, kết quả vẫn 0,584.

**Công thức** (công thức 15, 16 và mục 3.2.2 của bài; R là ma trận khối chéo, mỗi khối 2 × 2 xoay cặp i):

```latex
R_{\Theta,m}^{(i)} = \begin{pmatrix} \cos m\theta_i & -\sin m\theta_i \\ \sin m\theta_i & \cos m\theta_i \end{pmatrix}, \qquad \theta_i = 10000^{-2(i-1)/d}, \; i = 1,\dots,d/2
```

```latex
q_m^\top k_n = (R_{\Theta,m} W_q x_m)^\top (R_{\Theta,n} W_k x_n) = x_m^\top W_q^\top R_{\Theta,n-m}\, W_k x_n
```

Vế phải chỉ còn n − m vì Rᵀ\_m R\_n = R\_(n−m): xoay ngược m rồi xoay xuôi n là xoay n − m. Khi code, không ai nhân ma trận R thưa thớt; công thức 34 của bài viết lại thành R x = x ⊗ cos + x\_rot ⊗ sin, với x\_rot = (−x₂, x₁, −x₄, x₃, …).

**Sửa từ model.py này** (PyTorch, chép vào Lab): ba chỗ.

```python
# (1) hàm mới, đặt trên class CausalSelfAttention
def rope_cache(hs, T, base=10000.0):
    theta = base ** (-torch.arange(0, hs, 2).float() / hs)        # (hs/2,)
    ang = torch.outer(torch.arange(T).float(), theta)              # (T, hs/2)
    return ang.cos().repeat_interleave(2, -1), ang.sin().repeat_interleave(2, -1)

def apply_rope(x, cos, sin):                                       # x: (B, nh, T, hs)
    x_rot = torch.stack((-x[..., 1::2], x[..., 0::2]), dim=-1).flatten(-2)
    return x * cos + x_rot * sin

# (2) trong CausalSelfAttention.__init__, cạnh buffer mask:
#     cos, sin = rope_cache(cfg.n_embd // cfg.n_head, cfg.block_size)
#     self.register_buffer("cos", cos, persistent=False)
#     self.register_buffer("sin", sin, persistent=False)
#     trong forward, ngay sau 3 dòng .view(...).transpose(1, 2):
#     q = apply_rope(q, self.cos[:T], self.sin[:T])
#     k = apply_rope(k, self.cos[:T], self.sin[:T])   # v giữ nguyên

# (3) trong GPT: xóa self.pos_emb, và forward còn
#     x = self.drop(self.tok_emb(idx))
```

RoPE áp trên từng head (hs = 64), không phải trên cả d = 384. Cả hai nhánh `use_flash` đều nhận q, k đã xoay, nên không cần sửa gì thêm. Bỏ `pos_emb` bớt 256 × 384 = 98.304 tham số. `mask` và bảng cos/sin vẫn tính sẵn tới `block_size`, nên muốn chạy chuỗi dài hơn thì chỉ cần tính bảng dài hơn, không cần thêm tham số.

**Code** (numpy, đã chạy):

```python
import numpy as np
np.set_printoptions(precision=4, suppress=True)

def rope(x, pos, base=10000.0):
    """Xoay vector x (..., d) ở vị trí pos theo công thức 34 của RoFormer:
    cặp chiều (x1,x2), (x3,x4), ... ; theta_i = base^(-2(i-1)/d)."""
    d = x.shape[-1]
    theta = base ** (-np.arange(0, d, 2) / d)          # (d/2,)
    ang = np.multiply.outer(np.asarray(pos, float), theta)  # (..., d/2)
    cos, sin = np.repeat(np.cos(ang), 2, -1), np.repeat(np.sin(ang), 2, -1)
    x_rot = np.empty_like(x)
    x_rot[..., 0::2], x_rot[..., 1::2] = -x[..., 1::2], x[..., 0::2]   # (-x2, x1, -x4, x3)
    return x * cos + x_rot * sin

# (a) tính tay d = 4
q = np.array([1.0, 0.0, 1.0, 0.0])
print("theta =", 10000.0 ** (-np.arange(0, 4, 2) / 4))
print("rope(q, m=1) =", rope(q, 1))
print("do dai truoc/sau:", np.linalg.norm(q), np.linalg.norm(rope(q, 1)).round(6))
print("q.k voi m=3, n=1:", round(rope(q, 3) @ rope(q, 1), 4), "| cos2 + cos0.02 =", round(np.cos(2) + np.cos(0.02), 4))

# (b) q·k chỉ phụ thuộc m - n
rng = np.random.default_rng(0)
q, k = rng.normal(size=64), rng.normal(size=64)        # head_size = 64 như tuần 10
for m, n in [(3, 1), (5, 3), (12, 10), (250, 248), (5000, 4998), (5, 1)]:
    print(f"m={m:5d} n={n:5d} m-n={m-n}: q.k = {rope(q, m) @ rope(k, n):+.6f}")

# (c) position embedding học được của tuần 10 có đúng 256 hàng
pos_emb = rng.normal(size=(256, 384))
try:
    pos_emb[300]
except IndexError as e:
    print("pos_emb[300] ->", "IndexError:", e)
print("rope o vi tri 300 van tinh duoc:", rope(q, 300)[:4])

# (d) suy giảm theo khoảng cách: q = k = vector toàn 1, d = 128
ones = np.ones(128)
for dist in [0, 1, 10, 100, 1000, 10000]:
    print(f"khoang cach {dist:5d}: q.k = {rope(ones, dist) @ rope(ones, 0):7.2f}")
```

Kết quả thật:

```bash
theta = [1.   0.01]
rope(q, m=1) = [0.5403 0.8415 1.     0.01  ]
do dai truoc/sau: 1.4142135623730951 1.414214
q.k voi m=3, n=1: 0.5837 | cos2 + cos0.02 = 0.5837
m=    3 n=    1 m-n=2: q.k = -8.115792
m=    5 n=    3 m-n=2: q.k = -8.115792
m=   12 n=   10 m-n=2: q.k = -8.115792
m=  250 n=  248 m-n=2: q.k = -8.115792
m= 5000 n= 4998 m-n=2: q.k = -8.115792
m=    5 n=    1 m-n=4: q.k = -9.187936
pos_emb[300] -> IndexError: index 300 is out of bounds for axis 0 with size 256
rope o vi tri 300 van tinh duoc: [-0.1349 -0.1228  0.315  -0.5674]
khoang cach     0: q.k =  128.00
khoang cach     1: q.k =  124.19
khoang cach    10: q.k =   85.64
khoang cach   100: q.k =   61.09
khoang cach  1000: q.k =   20.36
khoang cach 10000: q.k =   -3.57
```

Năm cặp (m, n) có cùng m − n = 2 cho cùng một số tới 6 chữ số thập phân, kể cả ở vị trí 5000 mà bảng `pos_emb` không có. Đổi sang m − n = 4 thì số đổi. Dòng (d): với q = k, tích nhỏ dần khi hai token xa nhau. Bài RoFormer (mục 3.4.3) gọi đây là tính suy giảm dài hạn và minh hoạ bằng hình số (Hình 2), không phải chứng minh đầy đủ; với q, k bất kỳ, số không giảm đơn điệu.

Một lưu ý khi đọc code thật: bài báo ghép hai chiều kề nhau (x₁, x₂) thành một cặp. Hàm `rotate_half` trong [modeling\_llama.py](https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/llama/modeling_llama.py) của Hugging Face thì cắt đôi vector và trả về `cat(-x2, x1)`, tức ghép chiều i với chiều i + d/2. Tính chất "chỉ phụ thuộc m − n" đúng với cả hai cách, miễn q và k dùng cùng một cách. Nhưng trọng số train theo cách này chạy bằng code cách kia thì các cặp bị xáo trộn, phải đổi thứ tự cột của W\_q, W\_k cho khớp.

**Liên hệ LLM:** `rope_theta` trong config chính là `base` (10000 trong bài gốc). Base lớn thì cặp chậm nhất xoay chậm hơn nữa, phù hợp ngữ cảnh dài: Llama 3 dùng θ = 500.000, Mixtral và Qwen2.5 dùng 1.000.000 (mục 8). DeepSeek-V3 giữ 10000 nhưng thêm `rope_scaling` kiểu `yarn` với `factor: 40` để kéo từ 4096 lên 163.840 vị trí. Một model đã train với RoPE vẫn không tự động giỏi ở độ dài chưa thấy: RoPE chỉ cho phép tính, còn chất lượng thì phải kiểm.

### 5. MQA và GQA: nhiều head Q dùng chung K, V

**Vì sao cần:** khi sinh từng token, model giữ lại K và V của mọi token trước đó (KV cache, Lab 8 tuần này), và mỗi bước phải đọc toàn bộ cache từ bộ nhớ. [Shazeer (2019)](https://arxiv.org/abs/1911.02150) chỉ ra chính việc đọc K, V này, chứ không phải phép nhân, làm sinh token chậm. Giảm số cặp K, V là giảm thẳng cache và lượng dữ liệu phải đọc.

**Trực giác:** trong `CausalSelfAttention` tuần 10, mỗi head có q, k, v riêng (MHA). MQA (multi-query attention) giữ nhiều head Q nhưng cho tất cả dùng chung một cặp K, V: mỗi head vẫn "hỏi" theo cách riêng, cùng tra một cuốn từ điển. Shazeer báo cáo decoder nhanh khoảng 12 lần (46 xuống 3,8 µs mỗi token trên TPUv2), BLEU WMT14 EN-DE dev chỉ giảm từ 26,7 xuống 26,5. [GQA](https://arxiv.org/abs/2305.13245) (Ainslie và cộng sự, 2023) đứng giữa: chia H head Q thành G nhóm, mỗi nhóm một cặp K, V. G = 1 là MQA, G = H là MHA. Bài báo còn chuyển được checkpoint MHA sẵn có sang GQA: lấy trung bình các head K, V trong mỗi nhóm, rồi train tiếp thêm 5% số bước ban đầu (uptraining). GQA-8 đạt chất lượng gần MHA với tốc độ gần MQA.

**Ví dụ số tính tay:**

1. Tham số, GPT tuần 10 (d = 384, 6 head, hs = 64). MHA: `qkv` là 384 × (3 × 384) = 442.368. GQA với 2 nhóm: Q vẫn 384 × 384, K và V mỗi cái 384 × (2 × 64) = 384 × 128. Tổng 384 × (384 + 256) = 245.760, bớt 196.608 mỗi Block.
2. Tham số, Llama 3 8B (d = 4096, 32 head Q, 8 KV head, hs = 128): Q và O mỗi cái 4096² = 16.777.216; K và V mỗi cái 4096 × 1024 = 4.194.304. Tổng 41.943.040 mỗi Block, so với 67.108.864 nếu là MHA.
3. KV cache Llama 3 8B, bf16 (2 byte): mỗi token lưu K và V ở 32 lớp, mỗi lớp 8 × 128 số. 2 × 32 × 8 × 128 × 2 = 131.072 byte = 128 KiB mỗi token. Ngữ cảnh 8192 token: 1 GiB. Nếu là MHA: gấp H/G = 32/8 = 4 lần, 4 GiB.

**Công thức** (n\_kv = G là số nhóm K, V; b là số byte mỗi số):

```latex
\text{KV cache} = 2 \cdot L \cdot n_{kv} \cdot h_s \cdot T \cdot b, \qquad \text{tham số attention} = 2d^2 + 2\,d\,n_{kv} h_s
```

Tỉ lệ tiết kiệm so với MHA là H / n\_kv. Bài MQA viết rõ mức giảm h lần cho G = 1; con số H/G cho GQA là suy ra từ cùng công thức trên.

**Sửa từ model.py này** (PyTorch, chép vào Lab): thêm `n_kv_head: int = 2` vào `GPTConfig`, rồi trong `CausalSelfAttention`:

```python
# __init__: qkv không còn là 3*d
self.n_kv = cfg.n_kv_head
hs = cfg.n_embd // cfg.n_head
self.qkv = nn.Linear(cfg.n_embd, cfg.n_embd + 2 * self.n_kv * hs, bias=False)

# forward: tách theo kích thước mới, lặp K, V cho đủ n_head
q, k, v = self.qkv(x).split([C, self.n_kv * hs, self.n_kv * hs], dim=2)
q = q.view(B, T, self.n_head, hs).transpose(1, 2)        # (B, nh,  T, hs)
k = k.view(B, T, self.n_kv, hs).transpose(1, 2)          # (B, nkv, T, hs)
v = v.view(B, T, self.n_kv, hs).transpose(1, 2)
rep = self.n_head // self.n_kv
k = k.repeat_interleave(rep, dim=1)                      # (B, nh, T, hs)
v = v.repeat_interleave(rep, dim=1)
# phần còn lại (RoPE, use_flash, att) giữ nguyên
```

Hàm `repeat_kv` trong `modeling_llama.py` của Hugging Face làm đúng việc này (docstring của nó ghi tương đương `repeat_interleave` trên chiều head). Lặp K, V trong lúc tính không tốn cache; cái được lưu vào cache là k, v trước khi lặp.

**Code** (numpy, đã chạy):

```python
import numpy as np
rng = np.random.default_rng(0)

def softmax(z):
    z = z - z.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)

def attention(x, Wq, Wk, Wv, n_head, n_kv):
    """Causal attention với n_kv nhóm K, V; n_kv = n_head là MHA, n_kv = 1 là MQA."""
    T, d = x.shape
    hs = d // n_head
    q = (x @ Wq).reshape(T, n_head, hs).transpose(1, 0, 2)   # (nh, T, hs)
    k = (x @ Wk).reshape(T, n_kv, hs).transpose(1, 0, 2)     # (nkv, T, hs)
    v = (x @ Wv).reshape(T, n_kv, hs).transpose(1, 0, 2)
    rep = n_head // n_kv                                       # mỗi K,V phục vụ rep head Q
    k, v = np.repeat(k, rep, axis=0), np.repeat(v, rep, axis=0)
    att = q @ k.transpose(0, 2, 1) / np.sqrt(hs)
    att = np.where(np.tril(np.ones((T, T), bool)), att, -np.inf)
    y = softmax(att) @ v                                       # (nh, T, hs)
    return y.transpose(1, 0, 2).reshape(T, d)

# GPT tuần 10: d = 384, 6 head, hs = 64
d, nh, hs, T = 384, 6, 64, 8
x = rng.normal(size=(T, d))
Wq = rng.normal(0, 0.05, (d, d))
Wk_full, Wv_full = rng.normal(0, 0.05, (d, d)), rng.normal(0, 0.05, (d, d))

# (a) GQA-6 trùng MHA; chuyển MHA -> GQA-2 bằng mean-pool các head K, V (cách của Ainslie 2023)
y_mha = attention(x, Wq, Wk_full, Wv_full, nh, nh)
def mean_pool(W, n_kv):
    return W.reshape(d, n_kv, nh // n_kv, hs).mean(2).reshape(d, n_kv * hs)
for n_kv in (6, 3, 2, 1):
    Wk, Wv = mean_pool(Wk_full, n_kv), mean_pool(Wv_full, n_kv)
    y = attention(x, Wq, Wk, Wv, nh, n_kv)
    qkv = d * (d + 2 * n_kv * hs)
    print(f"n_kv={n_kv}: Wk {Wk.shape}, tham so qkv = {qkv:,}, |y - y_MHA| max = {np.abs(y - y_mha).max():.4f}")

# (b) KV cache = 2 (K và V) * L * n_kv * hs * T * số byte
def kv_bytes(L, n_kv, hs, T, nbytes=2):
    return 2 * L * n_kv * hs * T * nbytes
print("tuan 10, T=256, bf16: MHA", kv_bytes(6, 6, 64, 256), "byte; GQA-2", kv_bytes(6, 2, 64, 256), "byte")
for name, n_kv in [("MHA (32 KV)", 32), ("GQA (8 KV)", 8), ("MQA (1 KV)", 1)]:
    per_tok = kv_bytes(32, n_kv, 128, 1)
    print(f"Llama 3 8B {name:11s}: {per_tok/1024:5.0f} KiB/token, "
          f"8192 token = {kv_bytes(32, n_kv, 128, 8192)/2**30:.3f} GiB")
```

Kết quả thật:

```bash
n_kv=6: Wk (384, 384), tham so qkv = 442,368, |y - y_MHA| max = 0.0000
n_kv=3: Wk (384, 192), tham so qkv = 294,912, |y - y_MHA| max = 2.2982
n_kv=2: Wk (384, 128), tham so qkv = 245,760, |y - y_MHA| max = 2.8255
n_kv=1: Wk (384, 64), tham so qkv = 196,608, |y - y_MHA| max = 2.8820
tuan 10, T=256, bf16: MHA 2359296 byte; GQA-2 786432 byte
Llama 3 8B MHA (32 KV):   512 KiB/token, 8192 token = 4.000 GiB
Llama 3 8B GQA (8 KV) :   128 KiB/token, 8192 token = 1.000 GiB
Llama 3 8B MQA (1 KV) :    16 KiB/token, 8192 token = 0.125 GiB
```

n\_kv = 6 trùng MHA tới 4 chữ số: GQA đúng là tổng quát hoá của MHA. Với trọng số ngẫu nhiên, các head không giống nhau chút nào, nên lấy trung bình làm đầu ra lệch nhiều; đó là lý do Ainslie và cộng sự phải uptrain 5% để model thích nghi lại. Ở GPT tuần 10 với T = 256, cache chỉ khoảng 2,4 MB nên GQA không đáng kể; ở Llama 3 8B với ngữ cảnh dài và nhiều người dùng cùng lúc, nó là khác biệt giữa vừa và không vừa GPU.

**Liên hệ LLM:** trong config, `num_attention_heads` là H và `num_key_value_heads` là G. [Llama 3](https://arxiv.org/abs/2407.21783) dùng 8 KV head ở cả ba cỡ 8B, 70B, 405B, và bài báo nói rõ mục đích là giảm kích thước KV cache khi decode. Qwen2.5-7B dùng 28 head Q và 4 KV head (7 head Q mỗi nhóm). DeepSeek-V3 đi hướng khác (MLA, nén K, V thành một vector nhỏ), xem mục 8.

### 6. Mixture-of-Experts: router, top-k, tham số tổng và tham số active

**Vì sao cần:** tuần 11 cho thấy model nhiều tham số hơn thì loss thấp hơn, nhưng mỗi tham số tốn 6 FLOPs cho mỗi token. MoE tách hai thứ đó ra: có nhiều tham số, nhưng mỗi token chỉ dùng một phần nhỏ. [Mixtral 8x7B](https://arxiv.org/abs/2401.04088) (Jiang và cộng sự, 2024) ghi mỗi token "có quyền truy cập" 47B tham số nhưng chỉ dùng 13B tham số active khi suy luận.

**Trực giác:** thay một `FeedForward` bằng E bản sao (E expert), mỗi bản trọng số riêng. Thêm một router: một ma trận nhỏ d × E cho mỗi token một điểm với từng expert. Giữ k expert điểm cao nhất (top-k), softmax trên k điểm đó để ra trọng số, chạy token qua k expert và cộng có trọng số. Attention, embedding và norm vẫn dùng chung, chỉ FFN bị nhân bản. Mixtral thay mọi FFN bằng MoE với E = 8, k = 2, mỗi expert là một SwiGLU, và router chọn lại ở mỗi lớp cho mỗi token. [Switch Transformer](https://arxiv.org/abs/2101.03961) dùng k = 1 và làm ngược thứ tự: softmax trên cả E điểm rồi mới chọn expert cao nhất, nhân đầu ra với xác suất của nó.

**Ví dụ số tính tay:**

1. Router của một token cho điểm (2,0; 1,0; 0,5; −1,0) với 4 expert. Top-2 là expert 0 và 1. Softmax trên (2, 1): e² / (e² + e¹) = 7,389 / 10,107 ≈ 0,731 và 0,269. Đầu ra y = 0,731 · E₀(x) + 0,269 · E₁(x). Expert 2 và 3 không chạy.
2. Mixtral, phần expert: mỗi expert là SwiGLU 3 × 4096 × 14.336 = 176.160.768 tham số. 8 expert × 32 lớp = 45,10 tỷ.
3. Mixtral, phần dùng chung: attention GQA 41.943.040 mỗi lớp (giống Llama 3 8B, mục 5) × 32 = 1,34 tỷ; embedding và lm\_head 2 × 32.000 × 4096 = 0,26 tỷ; router 4096 × 8 mỗi lớp và norm rất nhỏ. Tổng ≈ 45,10 + 1,34 + 0,26 = 46,70 tỷ. Active: chỉ 2 expert mỗi lớp, 2 × 32 × 176.160.768 = 11,27 tỷ, cộng 1,61 tỷ dùng chung = 12,88 tỷ.
4. Tên "8x7B" gợi ý 56 tỷ, nhưng thực tế chỉ 46,7 tỷ vì attention và embedding không bị nhân 8.

**Công thức** (Mixtral, mục 2.1; TopK giữ k giá trị lớn nhất, đặt phần còn lại là −∞):

```latex
G(x) = \mathrm{Softmax}\big(\mathrm{TopK}(x \cdot W_g)\big), \qquad y = \sum_{i=0}^{E-1} G(x)_i \cdot \mathrm{SwiGLU}_i(x)
```

```latex
N_{\text{tổng}} = N_{\text{chung}} + L \cdot E \cdot N_{\text{expert}}, \qquad N_{\text{active}} = N_{\text{chung}} + L \cdot k \cdot N_{\text{expert}}
```

Vì G(x)ᵢ = 0 với expert ngoài top-k, tổng trên E expert thực ra chỉ có k số hạng, và chỉ k expert đó phải chạy.

**Sửa từ model.py này** (PyTorch, chép vào Lab): giữ `FeedForward` SwiGLU của mục 3 làm một expert, thêm class `MoE`, rồi trong `Block` thay `self.ffn = FeedForward(cfg)` bằng `self.ffn = MoE(cfg)`. Thêm `n_expert: int = 8` và `top_k: int = 2` vào `GPTConfig`.

```python
class MoE(nn.Module):
    def __init__(self, cfg: GPTConfig):
        super().__init__()
        self.k = cfg.top_k
        self.router = nn.Linear(cfg.n_embd, cfg.n_expert, bias=False)
        self.experts = nn.ModuleList([FeedForward(cfg) for _ in range(cfg.n_expert)])

    def forward(self, x):
        B, T, C = x.shape
        x = x.view(B * T, C)
        logits = self.router(x)                                  # (BT, E)
        val, idx = logits.topk(self.k, dim=-1)                   # (BT, k)
        w = F.softmax(val, dim=-1)                               # Softmax(TopK(.))
        y = torch.zeros_like(x)
        for e, expert in enumerate(self.experts):
            tok, slot = (idx == e).nonzero(as_tuple=True)        # token nào chọn expert e
            if tok.numel():
                y.index_add_(0, tok, w[tok, slot, None] * expert(x[tok]))
        self.last_logits = logits                                # để tính aux loss ở mục 7
        return y.view(B, T, C)
```

Vòng `for` qua từng expert dễ hiểu nhưng chậm; thư viện thật gom token theo expert rồi nhân theo lô. Với model nhỏ của Lab, bản này đủ dùng.

**Code** (numpy, đã chạy):

```python
import numpy as np
rng = np.random.default_rng(0)
np.set_printoptions(precision=4, suppress=True)

def silu(z):
    return z / (1 + np.exp(-z))

def softmax(z):
    e = np.exp(z - z.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)

# (a) tính tay: logits router của 1 token, 4 expert, top-2 theo kiểu Mixtral
logits = np.array([2.0, 1.0, 0.5, -1.0])
top = np.argsort(-logits)[:2]
print("top-2 expert:", top, " trong so:", softmax(logits[top]))

# (b) một lớp MoE: E expert SwiGLU, router W_g, top-k
class MoE:
    def __init__(self, d, h, E, k):
        self.k = k
        self.Wg = rng.normal(0, 0.02, (d, E))                       # router: d x E
        self.w1 = rng.normal(0, 0.02, (E, d, h))
        self.w3 = rng.normal(0, 0.02, (E, d, h))
        self.w2 = rng.normal(0, 0.02, (E, h, d))

    def __call__(self, x):                                           # x: (N, d)
        logits = x @ self.Wg                                         # (N, E)
        top = np.argsort(-logits, axis=1)[:, :self.k]                # (N, k)
        w = softmax(np.take_along_axis(logits, top, 1))              # Softmax(TopK(.))
        y = np.zeros_like(x)
        for e in range(self.Wg.shape[1]):                            # mỗi expert chỉ chạy token của nó
            tok, slot = np.nonzero(top == e)
            if tok.size == 0:
                continue
            xe = x[tok]
            out = (silu(xe @ self.w1[e]) * (xe @ self.w3[e])) @ self.w2[e]
            y[tok] += w[tok, slot][:, None] * out
        return y, top, w

d, h, E, k = 384, 1024, 8, 2          # cỡ GPT tuần 10, 8 expert, top-2
moe = MoE(d, h, E, k)
x = rng.normal(size=(6, d))
y, top, w = moe(x)
for i in range(3):
    print(f"token {i}: expert {top[i]}, trong so {w[i]}")
print("y shape:", y.shape, "| so token moi expert:", np.bincount(top.ravel(), minlength=E))

total = E * 3 * d * h + d * E
active = k * 3 * d * h + d * E
print(f"1 lop MoE: tong {total:,} tham so, active {active:,} (FFN dense: {3*d*h:,})")

# (c) Mixtral 8x7B từ config.json: tổng và active
D, L, V, H, n_q, n_kv, hd, Ex, K = 4096, 32, 32000, 14336, 32, 8, 128, 8, 2
attn = D * n_q * hd * 2 + D * n_kv * hd * 2          # q, o + k, v
expert = 3 * D * H
shared = L * (attn + D * Ex + 2 * D) + D + 2 * V * D  # attention, router, norm, emb, lm_head
N_total = shared + L * Ex * expert
N_active = shared + L * K * expert
print(f"Mixtral: tong {N_total/1e9:.2f} ty, active {N_active/1e9:.2f} ty, "
      f"'8x7B' ngay tho = {8*7} ty")
```

Kết quả thật:

```bash
top-2 expert: [0 1]  trong so: [0.7311 0.2689]
token 0: expert [4 0], trong so [0.518 0.482]
token 1: expert [7 5], trong so [0.5283 0.4717]
token 2: expert [4 2], trong so [0.5208 0.4792]
y shape: (6, 384) | so token moi expert: [3 0 1 0 3 4 0 1]
1 lop MoE: tong 9,440,256 tham so, active 2,362,368 (FFN dense: 1,179,648)
Mixtral: tong 46.70 ty, active 12.88 ty, '8x7B' ngay tho = 56 ty
```

Con số 46,70 và 12,88 tỷ tính từ [config.json của Mixtral](https://huggingface.co/mistralai/Mixtral-8x7B-v0.1/raw/main/config.json) (hidden 4096, 32 lớp, intermediate 14.336, 32 head Q, 8 KV head, vocab 32.000, 8 expert, 2 mỗi token, không tie embedding). Bài báo làm tròn thành 47B và 13B; trang blog của Mistral (nơi thường được trích số 46,7B và 12,9B) không mở được khi viết bài này, nên chỉ dùng số tính ra. Với 6 token và router ngẫu nhiên, số token mỗi expert đã lệch (3 expert không nhận token nào): mục 7 nói về chuyện này.

**Liên hệ LLM:** phân biệt hai con số khi đọc tên model. Tham số active quyết định FLOPs mỗi token (đưa vào 6ND của tuần 11 thay cho N). Tham số tổng quyết định bộ nhớ: bài Mixtral nói rõ bộ nhớ khi phục vụ tăng theo số tham số thưa 47B, còn compute theo 13B active. Bài cũng phân tích router (mục 5) và không thấy expert chuyên theo chủ đề: phân bố expert cho arXiv, sinh học PubMed và triết học gần như giống nhau. Router bám theo cú pháp nhiều hơn, ví dụ `self` trong Python hay ký tự thụt đầu dòng hay đi vào cùng một expert.

### 7. Cân bằng tải: aux loss của Switch và cách không dùng aux loss của DeepSeek-V3

**Vì sao cần:** router cũng được train. Nếu lúc đầu nó hơi thích expert 0, expert 0 nhận nhiều token hơn, được cập nhật nhiều hơn, giỏi hơn, rồi càng được chọn. Các expert còn lại ít được dùng: ta trả tiền bộ nhớ cho 8 expert mà chỉ dùng vài cái. Khi các expert nằm trên nhiều GPU, expert quá tải còn bắt cả hệ thống chờ. [Switch Transformer](https://arxiv.org/abs/2101.03961) giới hạn mỗi expert một "sức chứa" (expert capacity = số token mỗi batch / số expert × capacity factor); token vượt sức chứa bị bỏ qua lớp đó và đi thẳng qua residual.

**Trực giác:** có hai cách kéo tải về đều.

- Switch thêm một loss phụ (auxiliary loss). Với mỗi expert i, lấy fᵢ là tỉ lệ token thật sự được gửi tới i, Pᵢ là trung bình xác suất router dành cho i. Loss là tổng fᵢ · Pᵢ, nhỏ nhất khi cả hai đều phân bố đều. fᵢ đếm bằng argmax nên không có đạo hàm; gradient đi qua Pᵢ, đẩy xác suất ra khỏi expert đang quá tải.
- [DeepSeek-V3](https://arxiv.org/abs/2412.19437) (2024) viết rằng aux loss quá lớn làm giảm chất lượng model (mục 2.1.2), nên dùng cách "không aux loss": mỗi expert có một bias bᵢ cộng vào điểm chỉ khi chọn top-k. Trọng số cổng vẫn tính từ điểm gốc. Cuối mỗi bước train, expert quá tải bị giảm bᵢ đi γ, expert thiếu tải được tăng γ. Bias không phải tham số học bằng gradient, nên không kéo lệch mục tiêu dự đoán token. Bài dùng γ = 0,001 cho 14,3T token đầu và 0 cho 500B token cuối, và vẫn giữ một loss cân bằng theo chuỗi rất nhỏ (α = 0,0001) để tránh lệch cực đoan trong một chuỗi. Điểm của DeepSeek-V3 dùng sigmoid thay vì softmax, rồi chuẩn hoá trên k expert được chọn.

**Ví dụ số tính tay** (aux loss của Switch, N = 4 expert, 8 token, α = 0,01):

1. Đều: mỗi expert nhận 2 token, f = (0,25; 0,25; 0,25; 0,25). Router cho xác suất 0,775 với expert được chọn và 0,075 với ba cái kia, trung bình P = (0,25; ...). Σ fᵢPᵢ = 4 × 0,0625 = 0,25. Loss = 0,01 × 4 × 0,25 = 0,01, đúng bằng α.
2. Lệch: mọi token dồn về expert 0 với xác suất 0,7. f = (1, 0, 0, 0), P = (0,7; 0,1; 0,1; 0,1). Σ fᵢPᵢ = 0,7. Loss = 0,01 × 4 × 0,7 = 0,028, gấp 2,8 lần.
3. Nhân N trong công thức giúp giá trị lúc đều luôn bằng α, dù có 4 hay 128 expert: N × N × (1/N)² = 1.

**Công thức** (Switch, công thức 4–6; T là số token trong batch B, p(x) là softmax của router):

```latex
\mathcal{L}_{\text{aux}} = \alpha \cdot N \sum_{i=1}^{N} f_i P_i, \qquad f_i = \frac{1}{T}\sum_{x \in \mathcal{B}} \mathbb{1}\{\arg\max p(x) = i\}, \qquad P_i = \frac{1}{T}\sum_{x \in \mathcal{B}} p_i(x)
```

Switch chọn α = 10⁻² sau khi quét từ 10⁻¹ tới 10⁻⁵. DeepSeek-V3 (công thức 16): chọn expert theo số cộng bias, lấy trọng số theo điểm gốc.

```latex
\text{chọn } i \text{ nếu } s_{i,t} + b_i \in \mathrm{TopK}\big(\{s_{j,t} + b_j\}_j,\, K\big), \qquad b_i \leftarrow b_i \mp \gamma \;\; (\text{quá tải: } -,\; \text{thiếu tải: } +)
```

**Sửa từ model.py này** (PyTorch, chép vào Lab): `MoE` ở mục 6 đã lưu `self.last_logits`. Trong `GPT.forward`, sau khi tính `loss` cross-entropy:

```python
if targets is not None and self.cfg.n_expert > 1:
    aux = 0.0
    for blk in self.blocks:
        p = F.softmax(blk.ffn.last_logits, dim=-1)              # (BT, E)
        E = p.size(-1)
        f = F.one_hot(p.argmax(-1), E).float().mean(0)          # không có gradient
        P = p.mean(0)
        aux = aux + E * (f * P).sum()
    loss = loss + 0.01 * aux / len(self.blocks)
```

Code này dùng f của top-1 như Switch. Khi top-k > 1, có thể đếm f theo cả k lựa chọn; hai cách đều kéo tải về đều.

**Code** (numpy, đã chạy):

```python
import numpy as np
rng = np.random.default_rng(0)
np.set_printoptions(precision=3, suppress=True)

def softmax(z):
    e = np.exp(z - z.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)

def switch_aux(probs, alpha=1e-2):
    """Switch Transformer, công thức 4-6: alpha * N * sum_i f_i * P_i (top-1)."""
    T, N = probs.shape
    f = np.bincount(probs.argmax(1), minlength=N) / T     # tỉ lệ token gửi tới expert i
    P = probs.mean(0)                                      # tỉ lệ xác suất router dành cho i
    return alpha * N * (f * P).sum(), f, P

# (a) tính tay: 4 expert, 8 token
even = np.tile(np.eye(4), (2, 1)) * 0.7 + 0.075          # mỗi expert nhận 2 token, p = 0.775
skew = np.tile([0.7, 0.1, 0.1, 0.1], (8, 1))               # mọi token dồn về expert 0
for name, p in [("deu", even), ("lech", skew)]:
    loss, f, P = switch_aux(p)
    print(f"{name:4s}: f={f}, P={P}, aux = {loss:.4f}")

# (b) DeepSeek-V3: không aux loss, cộng bias b_i vào điểm chỉ khi chọn top-k
E, k, T, d, gamma = 8, 2, 4096, 16, 0.001
W = rng.normal(size=(d, E)); W[:, 0] += 2.0               # router "thiên vị" expert 0
b = np.zeros(E)
for step in range(3001):
    x = rng.normal(size=(T, d))
    s = 1 / (1 + np.exp(-(x @ W)))                         # điểm affinity: sigmoid
    top = np.argsort(-(s + b), axis=1)[:, :k]               # bias chỉ dùng để CHỌN expert
    g = np.take_along_axis(s, top, 1)
    g = g / g.sum(1, keepdims=True)                        # trọng số cổng lấy từ s gốc
    load = np.bincount(top.ravel(), minlength=E) / (T * k)
    if step in (0, 100, 1000, 3000):
        print(f"buoc {step:4d}: tai = {load}, max/min = {load.max()/load.min():.2f}")
    b -= gamma * np.sign(load - 1 / E)                     # quá tải -> giảm b, thiếu -> tăng b
print("bias cuoi:", b)
```

Kết quả thật:

```bash
deu : f=[0.25 0.25 0.25 0.25], P=[0.25 0.25 0.25 0.25], aux = 0.0100
lech: f=[1. 0. 0. 0.], P=[0.7 0.1 0.1 0.1], aux = 0.0280
buoc    0: tai = [0.203 0.1   0.087 0.141 0.131 0.14  0.105 0.093], max/min = 2.33
buoc  100: tai = [0.12  0.123 0.121 0.129 0.128 0.125 0.126 0.128], max/min = 1.08
buoc 1000: tai = [0.122 0.131 0.124 0.128 0.124 0.124 0.123 0.124], max/min = 1.07
buoc 3000: tai = [0.123 0.127 0.116 0.127 0.122 0.128 0.13  0.126], max/min = 1.12
bias cuoi: [-0.036  0.014  0.018 -0.005  0.    -0.014  0.009  0.013]
```

Đây là mô phỏng router cố định, không train: chỉ bias thay đổi. Tải ban đầu lệch 2,33 lần (expert 0 nhận 20,3%, mức đều là 12,5%). Sau 100 bước còn khoảng 1,1 lần và dao động quanh đó, vì mỗi bước bias nhảy cố định γ. Expert 0 có bias âm nhất (−0,036): nó bị "hãm" để nhường chỗ. Trọng số cổng `g` không chứa b, nên đầu ra của lớp vẫn dùng điểm gốc của router.

**Liên hệ LLM:** `router_aux_loss_coef: 0.02` trong config Hugging Face của Mixtral là hệ số α của loss kiểu Switch. Config của DeepSeek-V3 ghi `topk_method: "noaux_tc"` và `scoring_func: "sigmoid"`, đúng cách ở trên. Ở Lab, nếu bạn bỏ aux loss mà không thêm bias, hãy in số token mỗi expert sau vài trăm bước: nếu có expert gần như không nhận token nào, đó là dấu hiệu của "routing collapse" mà bài DeepSeek-V3 (mục 2.1.2) nhắc tới.

### 8. Các kiến trúc mở hiện nay: đọc config thật

**Vì sao cần:** giờ bạn đã biết mỗi dòng config ứng với dòng code nào. Đọc năm model mở phổ biến cùng lúc cho thấy các nhóm chọn khác nhau ở đâu, và giống nhau ở đâu.

**Trực giác:** cả năm model đều dùng RMSNorm, SwiGLU (`hidden_act: silu`), RoPE và ít KV head hơn Q head. Khác biệt nằm ở con số: tỉ lệ Q/KV, độ rộng FFN, base của RoPE, và có dùng MoE hay không. MoE càng mới càng có nhiều expert nhỏ: Mixtral 8 expert lớn, Qwen3 128 expert, DeepSeek-V3 256 expert cộng 1 expert dùng chung luôn chạy.

| Model | d | Lớp | Head Q / KV | FFN hidden h | Expert (tổng / mỗi token) | rope\_theta | Vocab | Tham số (nguồn ghi) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Llama 3 8B](https://arxiv.org/abs/2407.21783) | 4096 | 32 | 32 / 8 | 14.336 | dense | 500.000 | 128.000 | 8B |
| [Qwen2.5-7B](https://huggingface.co/Qwen/Qwen2.5-7B/raw/main/config.json) | 3584 | 28 | 28 / 4 | 18.944 | dense | 1.000.000 | 152.064 | 7,61B; 6,53B không tính embedding |
| [Mixtral 8x7B](https://huggingface.co/mistralai/Mixtral-8x7B-v0.1/raw/main/config.json) | 4096 | 32 | 32 / 8 | 14.336 mỗi expert | 8 / 2 | 1.000.000 | 32.000 | 47B tổng, 13B active |
| [Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B/raw/main/config.json) | 2048 | 48 | 32 / 4 (head\_dim 128) | 768 mỗi expert | 128 / 8 | 1.000.000 | 151.936 | 30,5B tổng, 3,3B active |
| [DeepSeek-V3](https://huggingface.co/deepseek-ai/DeepSeek-V3/raw/main/config.json) | 7168 | 61 | 128, MLA | 2048 mỗi expert; 18.432 ở 3 lớp dense đầu | 256 + 1 dùng chung / 8 | 10.000, YaRN ×40 | 129.280 | 671B tổng, 37B active |

Nguồn từng dòng: Llama 3 8B theo Bảng 3 của [bài Llama 3](https://arxiv.org/abs/2407.21783) (config Hugging Face của Meta cần đăng nhập nên không mở được); Qwen2.5-7B và Qwen3-30B-A3B theo config và model card ([Qwen2.5-7B](https://huggingface.co/Qwen/Qwen2.5-7B), [Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B)); Mixtral theo config và [bài Mixtral](https://arxiv.org/abs/2401.04088); DeepSeek-V3 theo config và [bài DeepSeek-V3](https://arxiv.org/abs/2412.19437). Qwen2.5-7B có bias ở q, k, v (model card ghi "attention QKV bias"); bốn model còn lại không. Qwen3-30B-A3B có head\_dim 128 nên Q rộng 32 × 128 = 4096, lớn hơn d = 2048: số head nhân head\_dim không bắt buộc bằng d.

**Ví dụ số tính tay** (Qwen3-30B-A3B, đối chiếu con số "30,5B / 3,3B"):

1. Attention mỗi lớp: Q và O mỗi cái 2048 × 4096 = 8.388.608; K và V mỗi cái 2048 × (4 × 128) = 1.048.576. Cộng 18.874.368.
2. Mỗi expert: 3 × 2048 × 768 = 4.718.592. 128 expert = 603.979.776 mỗi lớp; 8 expert active = 37.748.736.
3. 48 lớp × (18,87M + 603,98M + router 0,26M) ≈ 29,9 tỷ, cộng embedding và lm\_head 2 × 151.936 × 2048 ≈ 0,62 tỷ: ≈ 30,5 tỷ. Active: 48 × (18,87M + 37,75M + 0,26M) ≈ 2,73 tỷ, cộng 0,62 tỷ ≈ 3,35 tỷ. Khớp model card.

**Công thức** (tổng quát hoá mục 1 cho head\_dim h\_d riêng, GQA và MoE; E = k = 1 và bỏ số hạng dE là model dense):

```latex
N_{\text{tổng}} = L\,\big(2 d\, n_q h_d + 2 d\, n_{kv} h_d + dE + 2d\big) + d + 2Vd + L\,E\,(3 d h), \qquad N_{\text{active}}: E \to k \text{ ở số hạng cuối}
```

**Code** (python thuần; số liệu lấy từ bảng):

```python
# Số liệu lấy từ config.json / bài báo (xem bảng); đếm tham số và KV cache
def count(d, L, V, n_q, n_kv, hd, ffn, E=1, k=1, tied=False, qkv_bias=False):
    attn = d * n_q * hd * 2 + d * n_kv * hd * 2          # q, o, k, v (không bias)
    if qkv_bias:
        attn += n_q * hd + 2 * n_kv * hd
    router = d * E if E > 1 else 0
    shared = L * (attn + router + 2 * d) + d + V * d * (1 if tied else 2)
    expert = 3 * d * ffn
    return shared + L * E * expert, shared + L * k * expert

models = {
    #               d,   L,     V, n_q, n_kv, hd,   ffn,   E, k
    "Llama 3 8B":  (4096, 32, 128000, 32, 8, 128, 14336, 1, 1, False, False),
    "Qwen2.5-7B":  (3584, 28, 152064, 28, 4, 128, 18944, 1, 1, False, True),
    "Mixtral 8x7B":(4096, 32,  32000, 32, 8, 128, 14336, 8, 2, False, False),
    "Qwen3-30B-A3B":(2048, 48, 151936, 32, 4, 128,  768, 128, 8, False, False),
}
for name, (d, L, V, nq, nkv, hd, ffn, E, k, tied, bias) in models.items():
    tot, act = count(d, L, V, nq, nkv, hd, ffn, E, k, tied, bias)
    kv = 2 * L * nkv * hd * 2                            # byte/token, bf16
    print(f"{name:14s} tong {tot/1e9:6.2f} ty | active {act/1e9:5.2f} ty | "
          f"Q/KV = {nq}/{nkv} = {nq//nkv} | KV cache {kv/1024:4.0f} KiB/token")

# DeepSeek-V3 (MLA): cache vector nén c_KV (512) + khoá RoPE tách riêng (64) mỗi lớp
L, dc, dr = 61, 512, 64
mla = L * (dc + dr) * 2
print(f"DeepSeek-V3 MLA: {mla/1024:.1f} KiB/token")
```

Kết quả thật:

```bash
Llama 3 8B     tong   8.03 ty | active  8.03 ty | Q/KV = 32/8 = 4 | KV cache  128 KiB/token
Qwen2.5-7B     tong   7.62 ty | active  7.62 ty | Q/KV = 28/4 = 7 | KV cache   56 KiB/token
Mixtral 8x7B   tong  46.70 ty | active 12.88 ty | Q/KV = 32/8 = 4 | KV cache  128 KiB/token
Qwen3-30B-A3B  tong  30.53 ty | active  3.35 ty | Q/KV = 32/4 = 8 | KV cache   96 KiB/token
DeepSeek-V3 MLA: 68.6 KiB/token
```

Bốn con số tổng khớp với nguồn trong phạm vi làm tròn. Qwen2.5-7B ra 7,6156 tỷ, model card ghi 7,61B; phần không tính embedding ra 6,53 tỷ, khớp. Llama 3 8B tính với giả định embedding và lm\_head riêng (bài Llama 3 không nói rõ). Với DeepSeek-V3, bài báo (mục 2.1.1) ghi khi sinh token chỉ cần cache vector nén c^KV (512 chiều) và khoá RoPE k^R (64 chiều) mỗi lớp. Vì vậy, dù có 128 head và 61 lớp, cache mỗi token còn nhỏ hơn Llama 3 8B. MLA nằm ngoài phạm vi bài này; chỉ cần nhớ nó cùng mục đích với GQA.

**Liên hệ LLM:** từ bảng này bạn ước lượng được một model có chạy nổi trên máy mình không. Qwen3-30B-A3B tính toán mỗi token như model 3,3 tỷ tham số, nhưng trọng số bf16 cần khoảng 30,5 tỷ × 2 byte ≈ 61 GB: không vừa 8 GB của RTX 5060 nếu không lượng tử hoá hoặc đẩy bớt expert ra RAM. Bài giảng 2 tuần này (quantization) quay lại phép tính này.

### 9. Đếm lại GPT tuần 10 sau khi sửa: N mới là bao nhiêu?

**Vì sao cần:** Lab 8a sẽ chép `model.py` thành `model_modern.py` rồi sửa theo các mục trên rồi train lại. Muốn so loss công bằng với GPT tuần 10, phải biết hai model có cùng cỡ hay không; nếu không, chênh lệch có thể chỉ do N, không phải do kiến trúc. Tuần 10 đã đếm N = 13.884.672 (10.640.640 không tính embedding).

**Trực giác:** RMSNorm, SwiGLU 8d/3 và RoPE được thiết kế để gần như không đổi số tham số, nên ba thay đổi kiểu Llama chỉ làm N giảm dưới 1%. GQA làm N giảm rõ hơn. MoE làm N tăng vọt nhưng N active chỉ tăng vừa phải.

**Ví dụ số tính tay** (d = 384, L = 6, V = 8192, T = 256):

1. RMSNorm: 13 norm, mỗi cái bớt 384 (bỏ β): −4.992.
2. SwiGLU: FFN cũ có 1.179.648 trọng số cộng 4d + d = 1.920 bias. SwiGLU h = 1024 không bias: 1.179.648. Mỗi Block bớt 1.920, 6 Block bớt 11.520.
3. RoPE: bỏ `pos_emb` 256 × 384 = −98.304. Cộng ba bước: −114.816, N = 13.769.856, giảm 0,83%.
4. GQA 2 KV head (sau khi bỏ thêm bias của `proj`, 6 × 384 = 2.304): mỗi Block bớt 196.608 (mục 5), 6 Block bớt 1.179.648. N ≈ 12,59 triệu.
5. MoE 8 expert top-2 trên bản 4: thêm 7 FFN mỗi Block, 7 × 1.179.648 × 6 = 49.545.216, cộng router 384 × 8 × 6. Active chỉ thêm 1 FFN mỗi Block: +7.077.888.

**Công thức** (model kiểu tuần 10 sau khi sửa, tie embedding, RoPE; còn bias của `proj` thì cộng L · d):

```latex
N = L\big(2d + d(d + 2 n_{kv} h_s) + d^2 + dE + E \cdot 3 d h\big) + d + Vd
```

**Code** (python thuần, đếm đúng từng tensor của `model.py`):

```python
# Đếm tham số GPT tuần 10 (model.py) và các bản sửa, đúng từng tensor
V, T, L, d, nh = 8192, 256, 6, 384, 6
hs = d // nh

def gpt_params(norm="ln", ffn="gelu", pos="learned", n_kv=nh, proj_bias=True,
               n_expert=1, top_k=1):
    nrm = 2 * d if norm == "ln" else d                       # LayerNorm: g, b; RMSNorm: g
    qkv = d * (d + 2 * n_kv * hs)                            # không bias (như model.py)
    proj = d * d + (d if proj_bias else 0)
    if ffn == "gelu":
        f = (d * 4 * d + 4 * d) + (4 * d * d + d)            # fc + proj, có bias
    else:
        f = 3 * d * (8 * d // 3)                             # SwiGLU, không bias
    router = d * n_expert if n_expert > 1 else 0
    block_shared = 2 * nrm + qkv + proj + router
    emb = V * d + (T * d if pos == "learned" else 0)         # lm_head dùng chung tok_emb
    total = L * (block_shared + n_expert * f) + nrm + emb
    active = L * (block_shared + top_k * f) + nrm + emb
    non_emb = total - emb
    return total, active, non_emb

steps = [
    ("model.py tuan 10",                 dict()),
    ("+ RMSNorm",                        dict(norm="rms")),
    ("+ SwiGLU (h=1024)",                dict(norm="rms", ffn="swiglu")),
    ("+ RoPE (bo pos_emb)",              dict(norm="rms", ffn="swiglu", pos="rope")),
    ("+ bo bias proj (nhu Llama)",       dict(norm="rms", ffn="swiglu", pos="rope", proj_bias=False)),
    ("+ GQA 2 KV head",                  dict(norm="rms", ffn="swiglu", pos="rope", proj_bias=False, n_kv=2)),
    ("+ MoE 8 expert, top-2",            dict(norm="rms", ffn="swiglu", pos="rope", proj_bias=False, n_kv=2,
                                              n_expert=8, top_k=2)),
]
base = gpt_params()[0]
for name, kw in steps:
    tot, act, ne = gpt_params(**kw)
    print(f"{name:28s} N = {tot:>11,}  (doi {tot-base:+10,})  khong emb {ne:>11,}  active {act:>11,}")
```

Kết quả thật:

```bash
model.py tuan 10             N =  13,884,672  (doi         +0)  khong emb  10,640,640  active  13,884,672
+ RMSNorm                    N =  13,879,680  (doi     -4,992)  khong emb  10,635,648  active  13,879,680
+ SwiGLU (h=1024)            N =  13,868,160  (doi    -16,512)  khong emb  10,624,128  active  13,868,160
+ RoPE (bo pos_emb)          N =  13,769,856  (doi   -114,816)  khong emb  10,624,128  active  13,769,856
+ bo bias proj (nhu Llama)   N =  13,767,552  (doi   -117,120)  khong emb  10,621,824  active  13,767,552
+ GQA 2 KV head              N =  12,587,904  (doi -1,296,768)  khong emb   9,442,176  active  12,587,904
+ MoE 8 expert, top-2        N =  62,151,552  (doi +48,266,880)  khong emb  59,005,824  active  19,684,224
```

Dòng đầu ra đúng 13.884.672 và 10.640.640 của tuần 10 và 11, nên hàm đếm đã khớp với `model.py`. Kiến trúc kiểu Llama (RMSNorm + SwiGLU + RoPE) cho **N = 13.769.856**, ít hơn 114.816 (0,83%), cùng cỡ với GPT cũ nên so loss được trực tiếp. Phần không tính embedding gần như không đổi (10,62 so với 10,64 triệu). Bản MoE có 62,2 triệu tham số nhưng chỉ 19,7 triệu active. Khi so với GPT cũ, phải nói rõ đang so theo N tổng (bộ nhớ) hay N active (FLOPs).

**Liên hệ LLM:** đây đúng là cách các báo cáo kỹ thuật so kiến trúc: giữ N (hoặc FLOPs) bằng nhau rồi mới so loss, như Shazeer giữ d\_ff = 2048 cho GLU để công bằng với 3072, và bài MQA mở rộng FFN từ 4096 lên 5440 để bù phần tham số K, V bị bớt. Khi đọc một bảng "kiến trúc A tốt hơn B", câu hỏi đầu tiên là: hai bên có cùng N và cùng số token không?

### Hiểu lầm thường gặp

"Llama là một kiến trúc hoàn toàn khác GPT." Không. Khung decoder-only, pre-norm, residual giữ nguyên; mục 9 cho thấy ba thay đổi kiểu Llama chỉ làm N của GPT tuần 10 đổi 0,83%. Bạn sửa ba class, không viết lại từ đầu.

"SwiGLU có 3 ma trận nên model to hơn." Chỉ khi giữ hidden 4d. Với h = 8d/3, số tham số bằng MLP 4d (mục 3). Các model thật chọn h tùy ý (Llama 3 8B: 3,5d), nên luôn đọc `intermediate_size`.

"RoPE là một loại position embedding học được, cộng vào input." Không. RoPE không có tham số, không cộng vào x, mà xoay q và k trong mỗi lớp; v không bị xoay.

"Có RoPE thì model tự động hiểu được ngữ cảnh dài bao nhiêu cũng được." RoPE chỉ cho phép tính ở vị trí chưa thấy (mục 4, vị trí 5000). Model vẫn chưa từng học góc xoay đó. Vì vậy DeepSeek-V3 phải thêm YaRN, còn Llama 3 và Qwen tăng `rope_theta`.

"GQA giảm FLOPs của attention rất nhiều." Số head Q không đổi, nên phép nhân QKᵀ và nhân V vẫn như cũ. GQA giảm KV cache và lượng dữ liệu phải đọc khi sinh token: Llama 3 8B 128 KiB mỗi token thay vì 512 KiB.

"Mixtral 8x7B có 56 tỷ tham số." Không. Chỉ FFN được nhân 8, attention và embedding dùng chung: tính từ config ra 46,70 tỷ tổng, 12,88 tỷ active.

"MoE 13B active thì chỉ cần bộ nhớ như model 13B." Không. Mọi expert phải nằm sẵn trong bộ nhớ vì token sau có thể chọn bất kỳ expert nào. Active quyết định FLOPs, tổng quyết định bộ nhớ.

"Mỗi expert là chuyên gia về một chủ đề (toán, code, y học)." Bài Mixtral (mục 5) không thấy chuyên môn theo chủ đề; router bám theo cú pháp và vị trí nhiều hơn. Expert được chọn lại ở mỗi lớp, cho mỗi token, không phải một lần cho cả câu hỏi.

"Aux loss càng lớn càng tốt vì tải càng đều." Tải đều chỉ là phương tiện. Bài DeepSeek-V3 ghi aux loss quá lớn làm giảm chất lượng model; Switch chọn α = 0,01 sau khi quét nhiều giá trị, còn DeepSeek-V3 chuyển sang điều chỉnh bias và chỉ giữ một loss phụ rất nhỏ (α = 0,0001).

Nguồn đã mở khi viết bài này (21/10/2026): [LLaMA (Touvron 2023)](https://arxiv.org/abs/2302.13971) · [RMSNorm (Zhang và Sennrich 2019)](https://arxiv.org/abs/1910.07467) · [GLU Variants (Shazeer 2020)](https://arxiv.org/abs/2002.05202) · [RoFormer/RoPE (Su 2021)](https://arxiv.org/abs/2104.09864) · [MQA (Shazeer 2019)](https://arxiv.org/abs/1911.02150) · [GQA (Ainslie 2023)](https://arxiv.org/abs/2305.13245) · [Mixtral (Jiang 2024)](https://arxiv.org/abs/2401.04088) · [Switch Transformer (Fedus 2021)](https://arxiv.org/abs/2101.03961) · [DeepSeek-V3 (2024)](https://arxiv.org/abs/2412.19437) · [Llama 3 (2024)](https://arxiv.org/abs/2407.21783) · [config LLaMA-7B](https://huggingface.co/huggyllama/llama-7b/raw/main/config.json) · [config Mixtral](https://huggingface.co/mistralai/Mixtral-8x7B-v0.1/raw/main/config.json) · [config Qwen2.5-7B](https://huggingface.co/Qwen/Qwen2.5-7B/raw/main/config.json) · [model card Qwen2.5-7B](https://huggingface.co/Qwen/Qwen2.5-7B) · [config Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B/raw/main/config.json) · [model card Qwen3-30B-A3B](https://huggingface.co/Qwen/Qwen3-30B-A3B) · [config DeepSeek-V3](https://huggingface.co/deepseek-ai/DeepSeek-V3/raw/main/config.json) · [modeling\_llama.py (Hugging Face)](https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/llama/modeling_llama.py). Không mở được: config Meta-Llama-3-8B trên Hugging Face (cần đăng nhập) và trang blog Mixtral của Mistral; các số liên quan lấy từ bài báo hoặc tính từ config như đã ghi.

## Bài giảng 2 — Inference: sinh văn bản nhanh và rẻ

Mục tiêu: hiểu vì sao sinh từng token lại chậm, và mỗi kỹ thuật tăng tốc (KV cache, batching, quantization, speculative decoding) đánh vào chỗ chậm nào. Bài này nối tiếp hàm `generate(idx, max_new_tokens, temperature, top_k)` trong `model.py` của Tuần 10, không viết lại. Temperature và top-k đã học ở đó; ở đây chỉ ôn nhanh rồi thêm top-p và min-p. Ký hiệu giữ như Tuần 10–11: L = `n_layer`, d = `n_embd`, T = số token trong ngữ cảnh, B = batch, V = vocab. GPT của Lab 5: L = 6, a = 6 head, head\_dim = 64, d = 384, `block_size` = 256, N = 13.884.672 tham số.

Thứ tự bài: hai pha của inference (mục 1), KV cache (mục 2–3), giới hạn tốc độ do băng thông (mục 4), sampling (mục 5), batching (mục 6), quantization (mục 7), speculative decoding (mục 8), bài toán của các lab (mục 9) và chạy model thật trên máy bạn (mục 10). Mọi code dùng numpy và đã chạy trên CPU của sandbox; số đo thời gian trên máy bạn sẽ khác.

### 1. Prefill và decode: vì sao sinh từng token bị giới hạn bởi băng thông

**Vì sao cần:** khi bạn gửi một câu hỏi cho chatbot, câu trả lời đầu tiên hiện ra khá nhanh, sau đó chữ chảy ra đều đều từng token. Đó là hai pha khác nhau, với hai nút thắt khác nhau. Không phân biệt hai pha thì không hiểu được vì sao các mục sau giúp được.

**Trực giác:** pha **prefill** đọc cả prompt một lần: T token đi qua model cùng lúc, như forward lúc train. Pha **decode** sinh token mới: mỗi bước chỉ có **một** token mới đi qua model. Nhưng dù chỉ một token, GPU vẫn phải đọc **toàn bộ** trọng số từ VRAM lên lõi tính. Đọc 1 ma trận để nhân với 1 vector là phí: mỗi số đọc lên chỉ dùng cho 1 phép nhân và 1 phép cộng. Lõi tính ngồi chờ dữ liệu. Ta nói decode bị **memory-bound** (giới hạn bởi băng thông bộ nhớ), còn prefill thường **compute-bound** (giới hạn bởi tốc độ tính).

Thước đo là **arithmetic intensity** (AI): số FLOP làm được cho mỗi byte đọc/ghi bộ nhớ. Mỗi GPU có một **điểm gãy** = đỉnh FLOP/s ÷ băng thông. AI thấp hơn điểm gãy thì bộ nhớ là nút thắt; cao hơn thì phép tính là nút thắt. Vẽ thời gian theo AI ra hình mái nhà, gọi là mô hình **roofline**, sẽ học kỹ ở phần CUDA.

**Ví dụ số tính tay:** nhân X (n × d) với W (d × d), d = 4096, số bf16 (2 byte). RTX 5060: đỉnh bf16 khoảng 38,4 TFLOPS dense (ước lượng ở Tuần 11, Bài giảng 1 mục 3), băng thông 448 GB/s (mục 4).

1. Điểm gãy: 38,4 × 10¹² / 448 × 10⁹ ≈ 86 FLOP/byte.
2. Decode, n = 1: FLOP = 2 × 4096² ≈ 33,55 triệu. Byte = 2 × (4096² + 2 × 4096) ≈ 33,57 triệu. AI ≈ 1 FLOP/byte, thấp hơn điểm gãy 86 lần.
3. Thời gian đọc: 33,57 × 10⁶ / 448 × 10⁹ ≈ 74,9 µs. Thời gian tính: 33,55 × 10⁶ / 38,4 × 10¹² ≈ 0,87 µs. GPU dành gần hết thời gian để chờ bộ nhớ.
4. Prefill, n = 256: FLOP tăng 256 lần, byte gần như không đổi (W vẫn đọc một lần). AI ≈ 228 > 86: giờ phép tính mới là nút thắt, mỗi token chỉ tốn 0,87 µs thay vì 74,9 µs.

**Công thức:**

```latex
\text{AI} = \frac{\text{FLOP}}{\text{byte}} = \frac{2nd^2}{b\,(d^2 + 2nd)} \approx \frac{n}{b/2} \ (n \ll d), \qquad t \ge \max\left(\frac{\text{FLOP}}{\text{đỉnh FLOP/s}},\ \frac{\text{byte}}{BW}\right)
```

b là số byte mỗi số (bf16: b = 2, nên AI ≈ n). Muốn decode bớt phí, phải làm cho mỗi lần đọc trọng số phục vụ được nhiều token hơn: đó là ý tưởng của batching (mục 6) và speculative decoding (mục 8). Hoặc làm trọng số nhỏ đi: quantization (mục 7).

**Code** (numpy):

```python
# s1_prefill_decode.py — vì sao decode bị giới hạn bởi băng thông bộ nhớ
import time
import numpy as np

# (a) arithmetic intensity của Y = X @ W, X: (n, d), W: (d, d), số bf16 (2 byte)
d, byte = 4096, 2
peak, bw = 38.4e12, 448e9          # RTX 5060: bf16 dense (ước lượng, tuần 11) và băng thông VRAM
print(f"diem gay (ridge) RTX 5060: {peak/bw:.0f} FLOP/byte")
for n in [1, 8, 64, 256, 2048]:
    flop = 2 * n * d * d
    mem = byte * (d * d + 2 * n * d)          # đọc W một lần, đọc X, ghi Y
    ai = flop / mem
    t = max(flop / peak, mem / bw)            # roofline: chậm hơn trong hai giới hạn
    kind = "memory-bound" if ai < peak / bw else "compute-bound"
    print(f"n={n:5d} token: AI={ai:7.1f} FLOP/byte -> {kind:13s} "
          f"t>={t*1e6:7.1f} us, {t/n*1e6:7.2f} us/token")

# (b) đo thật trên CPU: một token (decode) và nhiều token (prefill) dùng chung W
rng = np.random.default_rng(0)
d = 2048
W = rng.standard_normal((d, d), dtype=np.float32)
def median_time(fn, iters=30):
    ts = []
    for _ in range(iters):
        t0 = time.perf_counter(); fn(); ts.append(time.perf_counter() - t0)
    return sorted(ts)[iters // 2]
for n in [1, 16, 256]:
    X = rng.standard_normal((n, d), dtype=np.float32)
    t = median_time(lambda: X @ W)
    print(f"CPU, n={n:3d}: {t*1e3:6.2f} ms/lan, {t/n*1e3:7.4f} ms/token")
```

Kết quả thật:

```bash
diem gay (ridge) RTX 5060: 86 FLOP/byte
n=    1 token: AI=    1.0 FLOP/byte -> memory-bound  t>=   74.9 us,   74.93 us/token
n=    8 token: AI=    8.0 FLOP/byte -> memory-bound  t>=   75.2 us,    9.40 us/token
n=   64 token: AI=   62.1 FLOP/byte -> memory-bound  t>=   77.2 us,    1.21 us/token
n=  256 token: AI=  227.6 FLOP/byte -> compute-bound t>=  223.7 us,    0.87 us/token
n= 2048 token: AI= 1024.0 FLOP/byte -> compute-bound t>= 1789.6 us,    0.87 us/token
CPU, n=  1:   0.43 ms/lan,  0.4331 ms/token
CPU, n= 16:   5.51 ms/lan,  0.3444 ms/token
CPU, n=256:  19.52 ms/lan,  0.0762 ms/token
```

Phần (a) là giới hạn lý thuyết: từ 1 đến 64 token, thời gian gần như không đổi (75–77 µs), vì đọc W là phần đắt. Thêm token vào lúc này gần như "miễn phí". Phần (b) đo thật trên CPU sandbox: 256 token cùng lúc rẻ hơn khoảng 6 lần mỗi token so với từng token một. Số CPU dao động giữa các lần chạy (n = 1 có lần ra 0,77 ms), nhưng xu hướng giữ nguyên.

**Liên hệ LLM:** các dịch vụ LLM báo hai con số riêng: thời gian tới token đầu tiên (gồm prefill) và tốc độ token mỗi giây khi đang sinh (decode). Prompt dài làm token đầu chậm; câu trả lời dài làm tổng thời gian dài. Hầu hết kỹ thuật trong bài này nhắm vào pha decode, vì đó là pha phí phần cứng nhất.

### 2. KV cache: không tính lại K, V của token cũ

**Vì sao cần:** `generate` của Tuần 10 gọi `self(idx_cond)` trên **cả chuỗi** mỗi khi sinh một token, rồi chỉ lấy `logits[:, -1, :]`. Phần lớn công sức bị vứt đi. Chuỗi càng dài, phí càng lớn.

**Trực giác:** vì mask nhân quả, token ở vị trí t chỉ nhìn các vị trí ≤ t. Thêm token mới vào cuối không làm thay đổi gì ở các vị trí cũ: K và V của chúng ở mọi lớp vẫn y nguyên. Vậy chỉ cần tính q, k, v cho **token mới**, nối k, v vào một bộ nhớ tạm (cache) của từng lớp, rồi cho q mới nhìn toàn bộ K, V trong cache. Q của token cũ không cần giữ: không ai hỏi lại nữa. Đó là lý do gọi là KV cache, không phải QKV cache.

**Ví dụ số tính tay:** prompt 4 token, sinh 40 token mới.

1. Không cache: lần 1 chạy 4 token, lần 2 chạy 5, ..., lần 40 chạy 43. Tổng 4 + 5 + ... + 43 = (4 + 43) × 40 / 2 = 940 lượt "một token đi qua model".
2. Có cache: prefill 4 token một lần, rồi 39 lần decode mỗi lần 1 token (token thứ 40 lấy từ logits của lần thứ 39). Tổng 4 + 39 = 43 lượt, ít hơn 22 lần.
3. Cái giá: cache giữ K và V, mỗi cái H × T × head\_dim số, cho mỗi lớp. GPT đồ chơi trong code (L = 2, H = 4, head\_dim = 8) với T = 43 cần 2 × 2 × 4 × 8 × 43 = 5.504 số. Mục 3 tính con số này cho model thật.

Lưu ý: cache bớt phần tính **lặp**, không bớt phần attention. Mỗi bước decode, q mới vẫn phải nhân với cả T vector K trong cache, nên bước thứ 1000 vẫn đắt hơn bước thứ 10.

**Công thức** (lớp bất kỳ, token mới ở vị trí t, x\_t là vector vào lớp đó):

```latex
K_{1:t} = \begin{bmatrix} K_{1:t-1} \\ x_t W_K \end{bmatrix},\quad V_{1:t} = \begin{bmatrix} V_{1:t-1} \\ x_t W_V \end{bmatrix},\quad o_t = \operatorname{softmax}\!\left(\frac{(x_t W_Q)\,K_{1:t}^{\top}}{\sqrt{d_h}}\right) V_{1:t}
```

Số lượt token đi qua model khi sinh n token từ prompt T₀ token: không cache là T₀ + (T₀ + 1) + ... + (T₀ + n − 1) = n · T₀ + n(n − 1)/2, tăng theo n²; có cache là T₀ + n − 1, tăng theo n.

**Code** (numpy, GPT 2 lớp tự viết, so hai cách sinh greedy):

```python
# s2_kvcache.py — GPT nhỏ bằng numpy: sinh có KV cache cho kết quả y hệt không cache
import numpy as np

rng = np.random.default_rng(0)
V, d, H, L, Tmax = 50, 32, 4, 2, 64
hs = d // H
P = {"tok": rng.normal(0, 0.5, (V, d)), "pos": rng.normal(0, 0.5, (Tmax, d))}
for l in range(L):
    P[f"qkv{l}"] = rng.normal(0, d ** -0.5, (d, 3 * d))
    P[f"o{l}"] = rng.normal(0, d ** -0.5, (d, d))
    P[f"fc{l}"] = rng.normal(0, d ** -0.5, (d, 4 * d))
    P[f"pr{l}"] = rng.normal(0, (4 * d) ** -0.5, (4 * d, d))

def ln(x):
    return (x - x.mean(-1, keepdims=True)) / np.sqrt(x.var(-1, keepdims=True) + 1e-5)

def softmax(z):
    z = z - z.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)

def heads(x):                        # (T, d) -> (H, T, hs)
    return x.reshape(x.shape[0], H, hs).transpose(1, 0, 2)

def forward(ids, start, cache=None):
    """ids: các token MỚI, bắt đầu ở vị trí start. cache=None: không cache."""
    x = P["tok"][ids] + P["pos"][start:start + len(ids)]
    T_new = len(ids)
    for l in range(L):
        q, k, v = np.split(ln(x) @ P[f"qkv{l}"], 3, axis=-1)
        q, k, v = heads(q), heads(k), heads(v)
        if cache is not None:                        # nối K, V mới vào cache của lớp l
            if l in cache:
                k = np.concatenate([cache[l][0], k], axis=1)
                v = np.concatenate([cache[l][1], v], axis=1)
            cache[l] = (k, v)
        T_all = k.shape[1]
        att = q @ k.transpose(0, 2, 1) / np.sqrt(hs)  # (H, T_new, T_all)
        # mask nhân quả: token mới ở vị trí start+i chỉ nhìn các vị trí 0..start+i
        mask = np.arange(T_all)[None, :] > (start + np.arange(T_new))[:, None]
        att = np.where(mask, -np.inf, att)
        y = (softmax(att) @ v).transpose(1, 0, 2).reshape(T_new, d)
        x = x + y @ P[f"o{l}"]
        x = x + np.maximum(ln(x) @ P[f"fc{l}"], 0) @ P[f"pr{l}"]
    return ln(x) @ P["tok"].T                        # logits (T_new, V), weight tying

def generate_no_cache(prompt, n):
    ids, rows, passes = list(prompt), [], 0
    for _ in range(n):
        logits = forward(np.array(ids), 0)           # chạy lại CẢ chuỗi
        passes += len(ids)
        rows.append(logits[-1]); ids.append(int(logits[-1].argmax()))
    return ids, np.array(rows), passes

def generate_cache(prompt, n):
    cache, ids, rows = {}, list(prompt), []
    logits = forward(np.array(ids), 0, cache)        # prefill: cả prompt một lần
    passes = len(ids)
    for _ in range(n):
        rows.append(logits[-1]); ids.append(int(logits[-1].argmax()))
        if len(rows) == n:
            break
        logits = forward(np.array([ids[-1]]), len(ids) - 1, cache)   # decode: 1 token
        passes += 1
    return ids, np.array(rows), passes, cache

prompt, n = [3, 14, 15, 9], 40
a, la, pa = generate_no_cache(prompt, n)
b, lb, pb, cache = generate_cache(prompt, n)
print("token giong nhau:", a == b)
print("sai khac logits lon nhat:", np.abs(la - lb).max())
print("luot token di qua model: khong cache =", pa, "| co cache =", pb)
print("K cua lop 0 trong cache:", cache[0][0].shape, "(H, T, head_dim)")
print("so cho trong cache:", 2 * L * H * hs * cache[0][0].shape[1], "= 2*L*H*hs*T")
```

Kết quả thật:

```bash
token giong nhau: True
sai khac logits lon nhat: 4.773959005888173e-15
luot token di qua model: khong cache = 940 | co cache = 43
K cua lop 0 trong cache: (4, 43, 8) (H, T, head_dim)
so cho trong cache: 5504 = 2*L*H*hs*T
```

Hai cách sinh ra cùng 40 token, logits lệch nhau 4,8 × 10⁻¹⁵, đúng bằng sai số làm tròn float64. Số lượt 940 và 43 khớp tính tay. Hai dòng quan trọng: `np.concatenate([cache[l][0], k], axis=1)` (nối theo trục T) và tham số `start` (token mới phải lấy đúng position embedding của vị trí nó, không phải vị trí 0).

**Liên hệ LLM:** mọi thư viện inference đều có KV cache; trong Hugging Face Transformers nó là `past_key_values`. Prefill tạo cache cho cả prompt, decode mỗi bước thêm một hàng. Vì cache chỉ đúng khi tiền tố không đổi, sửa một token giữa prompt là phải tính lại từ chỗ đó trở đi. Lab 8 sẽ thêm cache vào `model.py` bằng PyTorch theo đúng cách này.

### 3. Bộ nhớ của KV cache: công thức và hai model thật

**Vì sao cần:** KV cache đổi phép tính lấy bộ nhớ. Với model lớn và ngữ cảnh dài, cache có thể lớn ngang trọng số. Biết công thức là biết trước một GPU 8 GB phục vụ được bao nhiêu người cùng lúc, với ngữ cảnh dài bao nhiêu.

**Trực giác:** đếm "ô". Mỗi token, ở mỗi lớp, lưu một vector K và một vector V cho mỗi **head KV**. Với multi-head attention thường (MHA), số head KV bằng số head Q. Với GQA (Bài giảng 1), nhiều head Q dùng chung một cặp K, V, nên số head KV nhỏ hơn và cache nhỏ đi đúng bằng tỉ lệ đó. Nhân số ô với số token, số chuỗi trong batch và số byte mỗi số là ra tổng.

**Ví dụ số tính tay:**

1. GPT Lab 5 (L = 6, 6 head × 64, bf16): mỗi token 2 × 6 × 6 × 64 × 2 = 9.216 byte = 9 KiB. Cả `block_size` 256 token: 9.216 × 256 = 2.359.296 byte ≈ 2,25 MiB. Batch 64: 144 MiB. Nhỏ so với 8 GB VRAM.
2. Llama 3 8B: theo Bảng 3 của [The Llama 3 Herd of Models](https://arxiv.org/abs/2407.21783), bản 8B có 32 lớp, d = 4096, 32 head Q và 8 head KV. head\_dim = 4096 / 32 = 128. Mỗi token 2 × 32 × 8 × 128 × 2 = 131.072 byte = 128 KiB. [Model card](https://huggingface.co/meta-llama/Meta-Llama-3-8B) ghi ngữ cảnh 8k: 8192 × 128 KiB = 1 GiB cho một chuỗi. (File `config.json` của repo này bị khóa, phải đăng nhập và đồng ý điều khoản mới xem được, nên các số trên lấy từ bài báo.)
3. Nếu Llama 3 8B dùng MHA (32 head KV): 512 KiB mỗi token, 4 GiB cho 8192 token. GQA với 8 head KV tiết kiệm 4 lần.
4. Kiểm lại với một con số đã công bố: [bài vLLM](https://arxiv.org/abs/2309.06180) (mục 3) tính KV cache của OPT-13B là "2 (key and value vectors) × 5120 (hidden state size) × 40 (number of layers) × 2 (bytes per FP16)" = 800 KB mỗi token, và một yêu cầu 2048 token có thể cần tới 1,6 GB. Công thức của ta cho đúng 800 KiB và 1.600 MiB.

**Công thức:**

```latex
M_{KV} = 2 \times L \times n_{kv} \times d_h \times T \times B \times b
```

2 là K và V; L là số lớp; n\_kv là số head KV (MHA: n\_kv = số head; MQA: n\_kv = 1); d\_h là head\_dim; T là số token đã có trong chuỗi; B là số chuỗi; b là số byte mỗi số (fp16, bf16: 2). Với MHA, n\_kv × d\_h = d nên công thức gọn thành 2 · L · d · T · B · b. Cache tăng **tuyến tính** theo cả T và B: gấp đôi ngữ cảnh hay gấp đôi số người dùng đều tốn gấp đôi.

**Code** (python thuần):

```python
# s3_kv_memory.py — bộ nhớ KV cache = 2 * L * n_kv_heads * head_dim * T * batch * bytes
def kv_bytes(L, n_kv, head_dim, T, batch=1, nbytes=2):
    return 2 * L * n_kv * head_dim * T * batch * nbytes

def show(name, **kw):
    b = kv_bytes(**kw)
    per_tok = b / kw["T"] / kw.get("batch", 1)
    print(f"{name:34s}: {per_tok/1024:7.1f} KiB/token -> {b/2**20:10.1f} MiB = {b/2**30:6.2f} GiB")

# GPT Lab 5 (tuần 10): L=6, 6 head x 64, block_size 256, bf16
show("Lab 5, T=256, B=1", L=6, n_kv=6, head_dim=64, T=256)
show("Lab 5, T=256, B=64", L=6, n_kv=6, head_dim=64, T=256, batch=64)
# OPT-13B (kiểm lại số 800 KB/token của bài vLLM): L=40, d=5120 = 40 head x 128
show("OPT-13B, T=2048", L=40, n_kv=40, head_dim=128, T=2048)
# Llama 3 8B (Bảng 3, The Llama 3 Herd of Models): L=32, d=4096, 32 head Q, 8 head KV
hd = 4096 // 32
show("Llama 3 8B GQA (8 KV), T=8192", L=32, n_kv=8, head_dim=hd, T=8192)
show("Llama 3 8B neu MHA (32 KV), T=8192", L=32, n_kv=32, head_dim=hd, T=8192)
show("Llama 3 8B GQA, T=131072 (128K)", L=32, n_kv=8, head_dim=hd, T=131072)
show("Llama 3 8B GQA, T=8192, B=16", L=32, n_kv=8, head_dim=hd, T=8192, batch=16)

# số tham số Llama 3 8B từ Bảng 3 (vocab 128.000, embedding và lm_head không dùng chung)
d, L, ffn, V, kv = 4096, 32, 14336, 128_000, 8 * hd
per_layer = d * d * 2 + d * kv * 2 + 3 * d * ffn + 2 * d    # Wq, Wo, Wk, Wv, SwiGLU (3 ma trận), 2 RMSNorm
N = L * per_layer + 2 * V * d + d
print(f"Llama 3 8B: N ~ {N/1e9:.2f} ty tham so -> bf16 {2*N/2**30:.1f} GiB")
```

Kết quả thật:

```bash
Lab 5, T=256, B=1                 :     9.0 KiB/token ->        2.2 MiB =   0.00 GiB
Lab 5, T=256, B=64                :     9.0 KiB/token ->      144.0 MiB =   0.14 GiB
OPT-13B, T=2048                   :   800.0 KiB/token ->     1600.0 MiB =   1.56 GiB
Llama 3 8B GQA (8 KV), T=8192     :   128.0 KiB/token ->     1024.0 MiB =   1.00 GiB
Llama 3 8B neu MHA (32 KV), T=8192:   512.0 KiB/token ->     4096.0 MiB =   4.00 GiB
Llama 3 8B GQA, T=131072 (128K)   :   128.0 KiB/token ->    16384.0 MiB =  16.00 GiB
Llama 3 8B GQA, T=8192, B=16      :   128.0 KiB/token ->    16384.0 MiB =  16.00 GiB
Llama 3 8B: N ~ 8.03 ty tham so -> bf16 15.0 GiB
```

Cách đọc: trọng số Llama 3 8B ở bf16 là 15 GiB. Chỉ 16 người dùng, mỗi người 8192 token, đã cần thêm 16 GiB cache, bằng cả model. Một chuỗi 128K token (độ dài ngữ cảnh tối đa mà bài Llama 3 nêu cho các model của họ) cũng tốn 16 GiB. Số tham số 8,03 tỷ tự tính từ Bảng 3 với vocab 128.000; bài báo và Meta chỉ ghi tròn "8B".

**Liên hệ LLM:** đây là lý do GQA, MQA và các cách nén cache (mục 9) xuất hiện. Khi gọi API với prompt rất dài, nhà cung cấp phải giữ cả cache này trong VRAM suốt thời gian sinh câu trả lời. Trên RTX 5060 8 GB của bạn, model càng nhỏ (mục 7) thì càng còn nhiều chỗ cho cache, tức ngữ cảnh dài hơn.

### 4. Tốc độ decode tối đa ≈ băng thông ÷ kích thước trọng số

**Vì sao cần:** trước khi tải một model 5 GB về máy, bạn muốn biết nó sẽ chạy được khoảng bao nhiêu token/giây. Mục 1 đã cho thấy decode bị giới hạn bởi băng thông. Vậy chỉ cần một phép chia là ra trần tốc độ.

**Trực giác:** mỗi token mới, GPU phải đọc mọi trọng số ít nhất một lần (cộng thêm KV cache). Nếu đống trọng số nặng W byte và băng thông là BW byte/giây, thì mỗi token tốn ít nhất W / BW giây. Không tối ưu nào vượt được trần này khi sinh cho **một** người, trừ khi làm trọng số nhỏ hơn (mục 7) hoặc cho mỗi lần đọc sinh nhiều token (mục 8).

**Băng thông của hai máy học viên** (đã mở các trang ngày 21/10/2026):

| Máy | Bộ nhớ | Băng thông | Nguồn |
| --- | --- | --- | --- |
| RTX 5060 | 8 GB GDDR7, bus 128 bit | 448 GB/s (28 Gbps × 128 / 8) | [NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/) ghi 8 GB GDDR7, 128 bit, không ghi băng thông; [Flopper.io](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb) ghi 28 Gbps và 448 GB/s |
| Apple M3 (MacBook Air 13 inch, 2024) | 8, 16 hoặc 24 GB unified memory | 100 GB/s | [Apple Support](https://support.apple.com/hi-in/118551) |

Với RTX 5060, con số 448 GB/s không có trên trang NVIDIA; nó khớp phép nhân 28 Gbps mỗi chân × 128 chân / 8 bit mỗi byte = 448 GB/s, nên bài dùng số này như Tuần 11. Trên Mac, CPU và GPU dùng chung một bộ nhớ, nên model có thể lớn hơn 8 GB nếu máy có 16 hoặc 24 GB, nhưng băng thông chỉ bằng khoảng 1/4,5 RTX 5060.

**Ví dụ số tính tay:** Llama 3 8B (N ≈ 8,03 tỷ, mục 3).

1. bf16: 8,03 × 10⁹ × 2 = 16,06 GB. Không vừa RTX 5060. Nếu vừa thì trần là 448 / 16,06 ≈ 27,9 token/giây.
2. 4,5 bit mỗi trọng số (kiểu Q4\_K của GGUF, mục 7): 8,03 × 10⁹ × 4,5 / 8 ≈ 4,52 GB. Trần trên RTX 5060: 448 / 4,52 ≈ 99 token/giây. Trên M3: 100 / 4,52 ≈ 22 token/giây.
3. GPT Lab 5 ở bf16: 13.884.672 × 2 ≈ 27,8 MB, trần 448 × 10⁹ / 27,8 × 10⁶ ≈ 16.000 token/giây. Model quá nhỏ nên thực tế bị giới hạn bởi chi phí gọi kernel và Python (Tuần 11, mục 5), không phải băng thông.

**Công thức** (W = byte trọng số, M\_KV(T) = byte KV cache ở mục 3, B = số chuỗi trong batch):

```latex
\text{token/giây (1 chuỗi)} \le \frac{BW}{W + M_{KV}(T)}, \qquad \text{token/giây (B chuỗi)} \le \frac{B \cdot BW}{W + B \cdot M_{KV}(T)}
```

Vế phải cho thấy vì sao batching có lợi (mục 6): trọng số đọc một lần cho cả B chuỗi. Nhưng cache thì mỗi chuỗi một bản, nên khi B lớn, cache thành phần đắt nhất.

**Code** (numpy):

```python
# s4_decode_speed.py — tốc độ decode tối đa ~ băng thông / số byte trọng số phải đọc mỗi token
import time
import numpy as np

devices = {"RTX 5060 (448 GB/s)": 448e9, "Mac M3 (100 GB/s)": 100e9}
N8B = 8.03e9                                   # Llama 3 8B, tính ở mục 3
models = [("Lab 5 GPT, bf16", 13_884_672, 16),
          ("Llama 3 8B, bf16", N8B, 16),
          ("Llama 3 8B, int8", N8B, 8),
          ("Llama 3 8B, Q4_K 4.5 bit", N8B, 4.5)]
for name, N, bits in models:
    w = N * bits / 8
    row = ", ".join(f"{dev.split(' (')[0]}: <= {bw / w:8.1f} tok/s" for dev, bw in devices.items())
    print(f"{name:26s} {w/1e9:6.2f} GB -> {row}")

# đo băng thông "hiệu dụng" của CPU sandbox bằng phép nhân ma trận-vector (giống decode)
rng = np.random.default_rng(0)
W = rng.standard_normal((8192, 8192), dtype=np.float32)   # 268 MB, lớn hơn cache CPU
x = rng.standard_normal(8192, dtype=np.float32)
ts = []
for _ in range(10):
    t0 = time.perf_counter(); W @ x; ts.append(time.perf_counter() - t0)
t = sorted(ts)[5]
print(f"CPU sandbox: doc {W.nbytes/1e6:.0f} MB trong {t*1e3:.1f} ms -> ~{W.nbytes/t/1e9:.1f} GB/s hieu dung")
```

Kết quả thật:

```bash
Lab 5 GPT, bf16              0.03 GB -> RTX 5060: <=  16132.9 tok/s, Mac M3: <=   3601.1 tok/s
Llama 3 8B, bf16            16.06 GB -> RTX 5060: <=     27.9 tok/s, Mac M3: <=      6.2 tok/s
Llama 3 8B, int8             8.03 GB -> RTX 5060: <=     55.8 tok/s, Mac M3: <=     12.5 tok/s
Llama 3 8B, Q4_K 4.5 bit     4.52 GB -> RTX 5060: <=     99.2 tok/s, Mac M3: <=     22.1 tok/s
CPU sandbox: doc 268 MB trong 18.1 ms -> ~14.8 GB/s hieu dung
```

Các dòng Llama 3 là **trần**, chưa tính KV cache và chi phí phụ; tốc độ thật thường thấp hơn. Dòng bf16 và int8 trên RTX 5060 chỉ là lý thuyết, vì mục 7 cho thấy chúng không vừa 8 GB. CPU sandbox đọc được khoảng 15 GB/s, nên cùng model Q4\_K chạy trên CPU này sẽ không quá 15 / 4,52 ≈ 3 token/giây.

**Liên hệ LLM:** phép chia này giải thích vì sao GPU trung tâm dữ liệu quảng cáo băng thông bộ nhớ (HBM) nhiều như quảng cáo FLOPS, và vì sao Mac có nhiều unified memory chạy được model lớn tuy không nhanh. Khi đo Ollama hay llama.cpp trên máy bạn (mục 10), hãy chia tốc độ đo được cho trần này: đó là "MFU của pha decode", thường gọi là mức tận dụng băng thông.

### 5. Sampling: ôn temperature và top-k, thêm top-p và min-p

**Vì sao cần:** model chỉ cho ra một phân phối xác suất; cách chọn token từ phân phối đó quyết định văn bản nhàm chán, lặp lại hay lung tung. Top-k của Tuần 10 có một điểm yếu: nó luôn giữ đúng k token, bất kể model đang chắc hay đang phân vân.

**Trực giác:**

- **Temperature** (đã học): chia logits cho T trước softmax. T < 1 làm phân phối nhọn hơn, T > 1 làm phẳng hơn, T → 0 thành greedy.
- **Top-k** (đã học): giữ k token cao nhất, chuẩn hóa lại.
- **Top-p** (nucleus sampling, [Holtzman và cộng sự, 2019](https://arxiv.org/abs/1904.09751)): xếp token từ cao xuống thấp, giữ tập **nhỏ nhất** có tổng xác suất ≥ p. Model chắc thì tập này nhỏ, model phân vân thì tập lớn. Bài báo gọi phần đuôi xác suất thấp là không đáng tin, và cắt nó đi giúp văn bản gần văn người viết hơn.
- **Min-p** ([Nguyen và cộng sự, arXiv 2407.01082](https://arxiv.org/abs/2407.01082)): ngưỡng cắt tỉ lệ với xác suất của token mạnh nhất. Giữ token i nếu p\_i ≥ p\_base × p\_max. Bài báo gọi đây là cách cắt động, điều chỉnh theo độ tự tin của model.

**Ví dụ số tính tay:** hai phân phối 5 token. Nhọn: \[0,60; 0,20; 0,10; 0,06; 0,04\]. Phẳng: \[0,25; 0,22; 0,20; 0,18; 0,15\].

1. Top-k = 3: cả hai đều giữ 3 token. Nhọn: chia cho 0,90 → \[0,667; 0,222; 0,111\]. Phẳng: chia cho 0,67 → \[0,373; 0,328; 0,299\]. Phân phối phẳng bị cắt mất 33% khối xác suất dù hai token cuối không hề tệ.
2. Top-p = 0,75: nhọn cộng dồn 0,60; 0,80 → dừng ở token thứ 2 → \[0,75; 0,25\]. Phẳng cộng dồn 0,25; 0,47; 0,67; 0,85 → dừng ở token thứ 4 → chia cho 0,85 → \[0,294; 0,259; 0,235; 0,212\].
3. Min-p với p\_base = 0,2: nhọn có ngưỡng 0,2 × 0,60 = 0,12 → giữ 2 token. Phẳng có ngưỡng 0,2 × 0,25 = 0,05 → giữ cả 5.
4. Temperature 0,5 trên phân phối nhọn: bình phương rồi chuẩn hóa. 0,36 / (0,36 + 0,04 + 0,01 + 0,0036 + 0,0016) = 0,36 / 0,4152 ≈ 0,867.

**Công thức:**

```latex
p_i = \frac{e^{z_i/T}}{\sum_j e^{z_j/T}}, \qquad V^{(p)} = \arg\min_{S}\,|S| \ \text{sao cho}\ \sum_{i\in S} p_i \ge p, \qquad V^{\min} = \{\, i : p_i \ge p_{\text{base}} \cdot \max_j p_j \,\}
```

Sau khi chọn tập S, xác suất mới là p\_i / Σ\_{j∈S} p\_j cho i ∈ S và 0 cho phần còn lại. Thứ tự giữ như `generate` của Tuần 10: chia temperature trước, rồi mới cắt.

**Code** (numpy; cùng một hàm lọc cho cả bốn núm):

```python
# s5_sampling.py — temperature, top-k (ôn lại), top-p và min-p trên cùng một phân phối
import numpy as np

def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()

def filter_probs(logits, temperature=1.0, top_k=None, top_p=None, min_p=None):
    p = softmax(logits / temperature)
    keep = np.ones_like(p, dtype=bool)
    if top_k is not None:                         # giữ k token xác suất cao nhất
        keep &= p >= np.sort(p)[-top_k]
    if top_p is not None:                         # nucleus: tập nhỏ nhất có tổng >= top_p
        order = np.argsort(-p)
        before = np.cumsum(p[order]) - p[order]   # tổng của các token đứng TRƯỚC
        nucleus = np.zeros_like(keep)
        nucleus[order[before < top_p]] = True
        keep &= nucleus
    if min_p is not None:                         # ngưỡng tỉ lệ với token mạnh nhất
        keep &= p >= min_p * p.max()
    q = np.where(keep, p, 0.0)
    return q / q.sum()

peak = np.log(np.array([0.60, 0.20, 0.10, 0.06, 0.04]))   # model chắc chắn
flat = np.log(np.array([0.25, 0.22, 0.20, 0.18, 0.15]))   # model phân vân
np.set_printoptions(precision=3, suppress=True)
for name, lg in [("nhon", peak), ("phang", flat)]:
    print(f"--- phan phoi {name}: {softmax(lg)}")
    print("  T=0.5      :", filter_probs(lg, temperature=0.5))
    print("  top_k=3    :", filter_probs(lg, top_k=3))
    print("  top_p=0.75 :", filter_probs(lg, top_p=0.75))
    print("  min_p=0.2  :", filter_probs(lg, min_p=0.2))

# lấy mẫu thật: tần suất phải khớp phân phối đã lọc
rng = np.random.default_rng(0)
q = filter_probs(peak, top_p=0.75)
draws = rng.choice(len(q), size=100_000, p=q)
print("tan suat 100k mau (top_p=0.75, nhon):", np.bincount(draws, minlength=5) / 100_000)
```

Kết quả thật:

```bash
--- phan phoi nhon: [0.6  0.2  0.1  0.06 0.04]
  T=0.5      : [0.867 0.096 0.024 0.009 0.004]
  top_k=3    : [0.667 0.222 0.111 0.    0.   ]
  top_p=0.75 : [0.75 0.25 0.   0.   0.  ]
  min_p=0.2  : [0.75 0.25 0.   0.   0.  ]
--- phan phoi phang: [0.25 0.22 0.2  0.18 0.15]
  T=0.5      : [0.304 0.235 0.194 0.157 0.109]
  top_k=3    : [0.373 0.328 0.299 0.    0.   ]
  top_p=0.75 : [0.294 0.259 0.235 0.212 0.   ]
  min_p=0.2  : [0.25 0.22 0.2  0.18 0.15]
tan suat 100k mau (top_p=0.75, nhon): [0.751 0.249 0.    0.    0.   ]
```

Mọi số khớp tính tay. Top-k cho cùng số token ở cả hai trường hợp; top-p và min-p tự co giãn: giữ 2 token khi model chắc, giữ 4–5 token khi model phân vân. Dòng `before < top_p` là mẹo để luôn giữ ít nhất token đầu tiên và dừng đúng ở token làm tổng vượt p. Sampling chạy trên vector V số sau cùng, nên gần như không tốn thời gian so với forward.

**Liên hệ LLM:** API và công cụ chạy local thường có một phần hoặc tất cả các núm này, dưới tên `temperature`, `top_k`, `top_p`, `min_p`. Khi dùng chung nhiều núm, chúng được áp nối tiếp nhau, nên thứ tự áp có thể đổi kết quả; hãy đọc tài liệu của từng công cụ. Lab 8 thêm `top_p` vào `generate`.

### 6. Batching: static, continuous và PagedAttention

**Vì sao cần:** mục 1 và 4 cho thấy một lần đọc trọng số phục vụ được nhiều chuỗi gần như miễn phí. Một máy chủ LLM nhận hàng nghìn yêu cầu, mỗi yêu cầu dài ngắn khác nhau. Gom chúng thế nào để GPU luôn bận quyết định giá mỗi token.

**Trực giác:**

- **Static batching:** gom B yêu cầu, chạy đến khi **tất cả** xong mới nhận nhóm mới. Câu trả lời 10 token phải chờ câu 200 token; chỗ của nó bỏ trống 190 bước.
- **Continuous batching** (còn gọi là iteration-level scheduling): xếp lịch theo từng bước decode. Chuỗi nào xong thì rời batch ngay, yêu cầu mới vào thay ngay ở bước sau. [Orca (Yu và cộng sự, OSDI 2022)](https://www.usenix.org/conference/osdi22/presentation/yu) đề xuất cách này, xếp lịch "at the granularity of iteration (instead of request)", và báo cáo thông lượng gấp 36,9 lần NVIDIA FasterTransformer trên GPT-3 175B ở cùng mức độ trễ.
- **PagedAttention:** batch lớn cần nhiều KV cache (mục 3). Hệ thống cũ đặt trước một vùng liền cho độ dài tối đa của mỗi yêu cầu, phần lớn bỏ phí. [vLLM (Kwon và cộng sự, 2023)](https://arxiv.org/abs/2309.06180) chia cache thành các **block** nhỏ (mặc định 16 token), cấp khi cần, giống cách hệ điều hành chia bộ nhớ ảo thành trang. Mỗi chuỗi có một "bảng block" ghi block logic thứ i nằm ở đâu trong VRAM. Bài báo đo được các hệ thống cũ chỉ dùng 20,4–38,2% bộ nhớ KV cache cho token thật, và vLLM tăng thông lượng 2–4 lần so với FasterTransformer và Orca ở cùng độ trễ.

**Ví dụ số tính tay:** 8 yêu cầu cần sinh 10, 50, 100, 200, 30, 60, 80, 150 token; GPU có 4 chỗ trong batch. Tổng việc có ích: 680 token.

1. Static: nhóm 1 (10, 50, 100, 200) chạy 200 bước, nhóm 2 (30, 60, 80, 150) chạy 150 bước. Tổng 350 bước. Tận dụng 680 / (4 × 350) ≈ 49%.
2. Continuous: bước 10 chuỗi 10 xong, chuỗi 30 vào (xong ở bước 40). Bước 40 chuỗi 60 vào (xong ở 100). Bước 50 chuỗi 80 vào (xong ở 130). Bước 100 chuỗi 150 vào (xong ở 250). Chuỗi 200 xong ở bước 200. Tổng 250 bước, tận dụng 680 / 1000 = 68%.
3. Bộ nhớ: một yêu cầu 300 token. Đặt trước 2048 ô thì dùng 300 / 2048 ≈ 14,6%. Block 16 token thì cấp ⌈300 / 16⌉ = 19 block = 304 ô, dùng 300 / 304 ≈ 98,7%. Phần phí tối đa là 15 ô ở block cuối.

**Công thức** (ℓ\_i = số token yêu cầu i cần sinh; nhóm G\_j gồm B yêu cầu; s = độ dài block):

```latex
\text{bước}_{\text{static}} = \sum_j \max_{i \in G_j} \ell_i, \qquad \text{tận dụng} = \frac{\sum_i \ell_i}{B \cdot \text{số bước}}, \qquad \text{ô KV cấp cho chuỗi } i = s \left\lceil \frac{T_i}{s} \right\rceil < T_i + s
```

**Code** (python thuần và numpy, mô phỏng theo bước decode, bỏ qua prefill):

```python
# s6_batching.py — static batching vs continuous batching, và bộ nhớ KV kiểu PagedAttention
import math
import numpy as np

def static_batching(lengths, slots):
    steps = 0
    for i in range(0, len(lengths), slots):
        steps += max(lengths[i:i + slots])        # cả batch chờ chuỗi dài nhất
    return steps

def continuous_batching(lengths, slots):
    queue, running, steps = list(lengths), [], 0
    while queue or running:
        while queue and len(running) < slots:    # có chỗ trống là cho yêu cầu mới vào ngay
            running.append(queue.pop(0))
        steps += 1                                # một bước decode cho mọi chuỗi đang chạy
        running = [r - 1 for r in running if r > 1]
    return steps

lengths = [10, 50, 100, 200, 30, 60, 80, 150]     # số token cần sinh của 8 yêu cầu
useful = sum(lengths)
for name, fn in [("static", static_batching), ("continuous", continuous_batching)]:
    s = fn(lengths, slots=4)
    print(f"{name:10s}: {s:4d} buoc, tan dung {useful / (4 * s):.0%} cho trong batch")

rng = np.random.default_rng(0)
many = list(rng.integers(10, 500, size=1000))
for name, fn in [("static", static_batching), ("continuous", continuous_batching)]:
    s = fn(many, slots=32)
    print(f"1000 yeu cau, 32 cho, {name:10s}: {s:6d} buoc, {sum(many)/s:5.1f} token/buoc")

# bộ nhớ KV: đặt trước max_len cho mỗi yêu cầu, hay cấp theo block 16 token (PagedAttention)
max_len, block = 2048, 16
used = np.array(many) + 200                       # giả sử prompt 200 token + phần sinh
reserved_static = len(used) * max_len
reserved_paged = sum(math.ceil(u / block) * block for u in used)
print(f"dat truoc {max_len}: dung that {used.sum()/reserved_static:.1%} so o da cap")
print(f"block {block} token: dung that {used.sum()/reserved_paged:.1%} so o da cap")
```

Kết quả thật:

```bash
static    :  350 buoc, tan dung 49% cho trong batch
continuous:  250 buoc, tan dung 68% cho trong batch
1000 yeu cau, 32 cho, static    :  15625 buoc,  16.8 token/buoc
1000 yeu cau, 32 cho, continuous:   8510 buoc,  30.8 token/buoc
dat truoc 2048: dung that 22.6% so o da cap
block 16 token: dung that 98.4% so o da cap
```

Với 1000 yêu cầu dài ngẫu nhiên 10–500 token, continuous batching gần như lấp đầy 32 chỗ (30,8 token mỗi bước) và xong nhanh gấp 1,8 lần. Đặt trước 2048 ô chỉ dùng 22,6% cache, cùng cỡ với con số 20,4–38,2% mà bài vLLM đo được. Đây là mô phỏng đơn giản: bỏ qua prefill, và coi mọi bước tốn như nhau bất kể số chuỗi (đúng khi còn memory-bound, mục 1).

**Liên hệ LLM:** continuous batching và cache theo block là cách các máy chủ inference mã nguồn mở như vLLM vận hành. Nhờ đó, nhà cung cấp chia chi phí của mỗi lần đọc trọng số cho nhiều yêu cầu cùng lúc. Trên máy cá nhân chỉ có bạn dùng, B = 1, nên mục này ít tác dụng; quantization (mục 7) và speculative decoding (mục 8) mới là thứ giúp bạn.

### 7. Quantization: cất trọng số bằng ít bit hơn

**Vì sao cần:** mục 4 nói tốc độ decode tỉ lệ nghịch với số byte trọng số. Giảm từ 16 bit xuống 4 bit thì model nhỏ 4 lần, vừa máy hơn và trần tốc độ cao gấp 4. Đây là cách duy nhất để Llama 3 8B chạy trên RTX 5060 8 GB.

**Trực giác:** thay mỗi số thực bằng một số nguyên nhỏ q cộng một **scale** dùng chung, w ≈ q × scale. Giống đo chiều dài bằng thước chỉ có 16 vạch: chọn khoảng cách vạch (scale) cho khéo thì sai ít.

- **Absmax (đối xứng):** scale = max|w| / q\_max, với q\_max = 127 cho int8, 7 cho int4. Số 0 luôn biểu diễn đúng.
- **Zero-point (bất đối xứng):** trải 2^b mức từ min đến max, dịch bằng một "điểm 0" z. Dùng hết các mức khi dữ liệu lệch về một phía.
- **Theo nhóm:** một số cực lớn (outlier) làm scale cả tensor to lên, và mọi số nhỏ bị làm tròn về 0. Chia thành nhóm nhỏ (ví dụ 32 số), mỗi nhóm một scale riêng, thì outlier chỉ làm hỏng nhóm của nó. Cái giá: mỗi nhóm lưu thêm một scale fp16, tức 16 / 32 = 0,5 bit mỗi số.

**Ví dụ số tính tay:** w = \[0,5; −1,2; 0,3; 2,0\].

1. Absmax int8: scale = 2,0 / 127 ≈ 0,015748. 0,5 / 0,015748 = 31,75 → 32 → 32 × 0,015748 ≈ 0,5039 (sai 0,0039). −1,2 → −76,2 → −76 → −1,1969 (sai 0,0031).
2. Absmax int4: scale = 2,0 / 7 ≈ 0,2857. 0,5 → 1,75 → 2 → 0,5714 (sai 0,071). −1,2 → −4,2 → −4 → −1,1429 (sai 0,057). Sai gấp khoảng 18 lần int8, đúng tỉ lệ 127 / 7.
3. Zero-point int4: scale = (2,0 − (−1,2)) / 15 ≈ 0,2133; z = round(1,2 / 0,2133) = round(5,625) = 6. Vì z bị làm tròn, dải biểu diễn thành \[−6 × 0,2133; 9 × 0,2133\] = \[−1,28; 1,92\], lệch khỏi \[−1,2; 2,0\]. 2,0 thành 1,92 (sai 0,08). Với 4 số này zero-point không tốt hơn absmax; lợi thế của nó chỉ hiện ra trên nhiều số, xem code.

**Công thức:**

```latex
\text{absmax: } s = \frac{\max|w|}{2^{b-1}-1},\ q = \operatorname{round}\!\left(\frac{w}{s}\right),\ \hat w = q s \qquad \text{zero-point: } s = \frac{\max w - \min w}{2^b - 1},\ z = \operatorname{round}\!\left(\frac{-\min w}{s}\right),\ \hat w = (q - z)\,s
```

Với zero-point, q = clip(round(w / s) + z, 0, 2^b − 1). Sai số làm tròn của mỗi số không quá s / 2, nên mọi cách đều là cuộc chơi làm s nhỏ lại. Số bit thật mỗi trọng số = b + (bit của scale) / g, với g là cỡ nhóm: 4 + 16 / 32 = 4,5.

**Code** (numpy):

```python
# s7_quant.py — lượng tử hóa absmax / zero-point, theo tensor và theo nhóm, rồi đo sai số
import numpy as np

def q_absmax(w, bits):
    """đối xứng: scale = max|w| / qmax, q trong [-qmax, qmax]"""
    qmax = 2 ** (bits - 1) - 1
    scale = np.abs(w).max(axis=-1, keepdims=True) / qmax
    q = np.clip(np.round(w / scale), -qmax, qmax)
    return q * scale                                   # giải lượng tử để đo sai số

def q_zeropoint(w, bits):
    """bất đối xứng: dùng hết [min, max], q trong [0, 2^bits - 1]"""
    qmax = 2 ** bits - 1
    lo, hi = w.min(axis=-1, keepdims=True), w.max(axis=-1, keepdims=True)
    scale = (hi - lo) / qmax
    z = np.round(-lo / scale)
    q = np.clip(np.round(w / scale) + z, 0, qmax)
    return (q - z) * scale

def grouped(fn, w, bits, g):
    """chia mỗi hàng thành nhóm g số, mỗi nhóm một scale riêng"""
    return fn(w.reshape(-1, g), bits).reshape(w.shape)

# (a) ví dụ tính tay
w = np.array([0.5, -1.2, 0.3, 2.0])
np.set_printoptions(precision=4, suppress=True)
for bits in (8, 4):
    print(f"absmax int{bits}:", q_absmax(w, bits), " sai so:", q_absmax(w, bits) - w)
print("zero-point int4:", q_zeropoint(w, 4), " sai so:", q_zeropoint(w, 4) - w)

# (b) ma trận 1024 x 1024 giống trọng số thật, thêm vài outlier lớn
rng = np.random.default_rng(0)
W = rng.normal(0, 0.02, (1024, 1024))
W.flat[rng.choice(W.size, 20, replace=False)] = 0.5    # 20 số lớn gấp 25 lần độ lệch chuẩn
X = rng.normal(0, 1, (64, 1024))
Y = X @ W
cases = {
    "int8 absmax, ca tensor": lambda: q_absmax(W.reshape(1, -1), 8).reshape(W.shape),
    "int8 absmax, theo hang": lambda: q_absmax(W, 8),
    "int4 absmax, ca tensor": lambda: q_absmax(W.reshape(1, -1), 4).reshape(W.shape),
    "int4 absmax, theo hang": lambda: q_absmax(W, 4),
    "int4 absmax, nhom 32  ": lambda: grouped(q_absmax, W, 4, 32),
    "int4 zero-pt, nhom 32 ": lambda: grouped(q_zeropoint, W, 4, 32),
}
for name, fn in cases.items():
    Wq = fn()
    ew = np.linalg.norm(Wq - W) / np.linalg.norm(W)
    ey = np.linalg.norm(X @ Wq - Y) / np.linalg.norm(Y)
    print(f"{name}: sai so W {ew:6.1%}, sai so dau ra XW {ey:6.1%}")

# (c) Llama 3 8B có vừa 8 GB VRAM không? (nhóm 32 + 1 scale fp16 = thêm 0,5 bit mỗi số)
N = 8.03e9
for name, bpw in [("fp16", 16), ("int8 + scale/nhom 32", 8.5), ("int4 + scale/nhom 32", 4.5)]:
    gb = N * bpw / 8
    print(f"{name:22s}: {gb/1e9:5.2f} GB = {gb/2**30:5.2f} GiB")
```

Kết quả thật:

```bash
absmax int8: [ 0.5039 -1.1969  0.2992  2.    ]  sai so: [ 0.0039  0.0031 -0.0008  0.    ]
absmax int4: [ 0.5714 -1.1429  0.2857  2.    ]  sai so: [ 0.0714  0.0571 -0.0143  0.    ]
zero-point int4: [ 0.4267 -1.28    0.2133  1.92  ]  sai so: [-0.0733 -0.08   -0.0867 -0.08  ]
int8 absmax, ca tensor: sai so W   5.6%, sai so dau ra XW   5.7%
int8 absmax, theo hang: sai so W   1.1%, sai so dau ra XW   1.1%
int4 absmax, ca tensor: sai so W  88.2%, sai so dau ra XW  88.4%
int4 absmax, theo hang: sai so W  18.7%, sai so dau ra XW  18.8%
int4 absmax, nhom 32  : sai so W   9.9%, sai so dau ra XW  10.0%
int4 zero-pt, nhom 32 : sai so W   8.1%, sai so dau ra XW   8.2%
fp16                  : 16.06 GB = 14.96 GiB
int8 + scale/nhom 32  :  8.53 GB =  7.95 GiB
int4 + scale/nhom 32  :  4.52 GB =  4.21 GiB
```

Cách đọc:

- **Outlier phá hỏng scale chung.** 20 số 0,5 trong hơn một triệu số cỡ 0,02 làm int4 cả tensor sai 88%: scale = 0,5 / 7 ≈ 0,071, lớn gấp 3,5 lần độ lệch chuẩn, nên gần như mọi trọng số bị làm tròn về 0. Theo hàng còn 18,7%, theo nhóm 32 còn 9,9%, zero-point theo nhóm 8,1%.
- **int8 gần như không mất gì** khi có scale theo hàng (1,1%). int4 cần mẹo hơn.
- **Llama 3 8B trên RTX 5060 8 GB:** fp16 (15 GiB) không vừa. int8 (7,95 GiB) vừa đúng phần trọng số, không còn chỗ cho KV cache (1 GiB cho 8192 token, mục 3), activation và bộ nhớ CUDA dùng sẵn, nên thực tế không chạy được trọn trên GPU. int4 (4,21 GiB) vừa, còn khoảng 3,8 GiB cho cache và phần khác.

**Các phương pháp thật** (đều đã mở trang):

- [LLM.int8() (Dettmers và cộng sự, 2022)](https://arxiv.org/abs/2208.07339): int8 cho các lớp feed-forward và chiếu attention, scale riêng cho từng tích vô hướng, các chiều outlier tính riêng bằng 16 bit; hơn 99,9% giá trị vẫn nhân ở 8 bit. Giảm khoảng một nửa bộ nhớ inference.
- [GPTQ (Frantar và cộng sự, ICLR 2023)](https://arxiv.org/abs/2210.17323): lượng tử hóa sau train xuống 3–4 bit, làm một lần (one-shot) dựa trên thông tin bậc hai xấp xỉ, thay vì chỉ làm tròn từng số như code ở trên. Model 175B mất khoảng 4 giờ GPU, độ chính xác giảm không đáng kể, inference nhanh hơn fp16 khoảng 3,25 lần trên A100 và 4,5 lần trên A6000.
- [AWQ (Lin và cộng sự, 2023)](https://arxiv.org/abs/2306.00978): "Protecting only 1% salient weights can greatly reduce quantization error"; trọng số quan trọng được chọn theo độ lớn **activation**, không theo độ lớn trọng số, rồi được nhân scale lên trước khi lượng tử hóa.
- [GGUF](https://huggingface.co/docs/hub/gguf) và [llama.cpp](https://github.com/ggml-org/llama.cpp): GGUF là định dạng file lưu cả tensor và metadata, do tác giả llama.cpp tạo ra. Trang Hugging Face mô tả Q8\_0 và Q4\_0 là làm tròn theo block 32 trọng số với w = q × block\_scale (đúng absmax theo nhóm ở trên), còn Q4\_K dùng super-block 8 × 32 trọng số, w = q × block\_scale + block\_min (kiểu zero-point), tổng 4,5 bit mỗi trọng số.

**Liên hệ LLM:** khi tải model về chạy local, tên file như `...Q4_K_M.gguf` hay `...-4bit` cho biết cách lượng tử hóa. Nhân số tham số với số bit mỗi trọng số là biết trước file nặng bao nhiêu và có vừa máy không. Quantization chỉ làm nhỏ **trọng số**; KV cache vẫn ở fp16 trừ khi công cụ có tuỳ chọn lượng tử hóa cả cache.

### 8. Speculative decoding: model nhỏ viết nháp, model lớn duyệt

**Vì sao cần:** với một người dùng (B = 1), mỗi bước decode đọc hết trọng số để sinh **một** token, trong khi mục 1 cho thấy kiểm tra 5 token cùng lúc tốn gần bằng kiểm tra 1. Nếu đoán trước được vài token, model lớn có thể duyệt chúng trong một lần đọc.

**Trực giác:** một model nháp nhỏ và nhanh (q) viết trước γ token. Model lớn (p) chạy **một** forward trên cả γ token đó (giống prefill), có ngay xác suất của nó tại từng vị trí. Duyệt từ trái sang phải: token nháp x được giữ với xác suất min(1, p(x) / q(x)). Gặp token bị từ chối thì lấy một token thay thế từ phân phối phần dư max(0, p − q) (chuẩn hóa) rồi bỏ phần nháp còn lại. Nếu cả γ token đều được giữ, forward đó cho thêm một token nữa từ p. Mỗi lượt vì vậy ra ít nhất 1 và nhiều nhất γ + 1 token.

Điều đáng ngạc nhiên: cách duyệt này làm phân phối đầu ra **đúng bằng** p, không phải xấp xỉ. [Leviathan và cộng sự (2022)](https://arxiv.org/abs/2211.17192) viết đầu ra là "identical" và đo được tăng tốc 2–3 lần trên T5-XXL. [Chen và cộng sự (DeepMind, 2023)](https://arxiv.org/abs/2302.01318) đề xuất cùng ý tưởng ("modified rejection sampling scheme which preserves the distribution of the target model") và đo được 2–2,5 lần trên Chinchilla 70B.

**Ví dụ số tính tay:** 3 token, p = \[0,6; 0,3; 0,1\], q = \[0,4; 0,4; 0,2\].

1. Xác suất chấp nhận: α = Σ min(p, q) = 0,4 + 0,3 + 0,1 = 0,8.
2. Phần dư: max(0, p − q) = \[0,2; 0; 0\] → chuẩn hóa thành \[1; 0; 0\].
3. Kiểm phân phối đầu ra. Token 1: được nháp chọn và giữ 0,4 × 0,3/0,4 = 0,3. Token 2: 0,2 × 0,1/0,2 = 0,1. Token 0: được nháp chọn (luôn giữ vì p ≥ q) 0,4, cộng mọi lần bị từ chối (0,4 × 0,25 + 0,2 × 0,5 = 0,2) đều ra token 0. Tổng 0,6. Đầu ra \[0,6; 0,3; 0,1\] = p.
4. γ = 4: số token mỗi lượt kỳ vọng (1 − 0,8⁵) / (1 − 0,8) = (1 − 0,32768) / 0,2 ≈ 3,36. Nếu một bước nháp tốn c = 0,05 bước model lớn, mỗi lượt tốn 4 × 0,05 + 1 = 1,2 đơn vị, tăng tốc 3,36 / 1,2 ≈ 2,80 lần.

**Công thức** (Leviathan và cộng sự, mục 2.3, công thức 1 ở mục 3.1 và Định lý 3.8; p là model lớn, q là model nháp):

```latex
P(\text{giữ } x) = \min\!\left(1, \frac{p(x)}{q(x)}\right),\quad p'(x) = \frac{\max(0,\, p(x) - q(x))}{\sum_{y}\max(0,\, p(y) - q(y))},\quad \alpha = \sum_x \min(p(x), q(x))
```

```latex
E[\text{token/lượt}] = \frac{1 - \alpha^{\gamma+1}}{1 - \alpha}, \qquad \text{tăng tốc kỳ vọng} = \frac{1 - \alpha^{\gamma+1}}{(1 - \alpha)(\gamma c + 1)}
```

c là tỉ lệ thời gian một bước model nháp so với một bước model lớn. Công thức tăng tốc giả định model lớn kiểm γ + 1 vị trí tốn bằng một bước thường, đúng khi còn memory-bound (mục 1). Nháp càng giống model lớn (α cao) và càng rẻ (c nhỏ) thì càng lợi.

**Code** (numpy; để đơn giản, p và q không phụ thuộc ngữ cảnh, nên α giống nhau ở mọi vị trí):

```python
# s8_speculative.py — speculative sampling: phân phối đầu ra đúng bằng phân phối model lớn
import numpy as np

rng = np.random.default_rng(0)
p = np.array([0.6, 0.3, 0.1])        # model lớn (target)
q = np.array([0.4, 0.4, 0.2])        # model nháp (draft), nhỏ và nhanh
alpha = np.minimum(p, q).sum()       # xác suất chấp nhận một token nháp
resid = np.maximum(p - q, 0) / np.maximum(p - q, 0).sum()
print("alpha =", alpha, "| phan phoi lay lai khi tu choi:", resid)

def one_token():
    """một bước: nháp đề xuất x ~ q, model lớn chấp nhận với xác suất min(1, p/q)"""
    x = rng.choice(3, p=q)
    if rng.random() < min(1.0, p[x] / q[x]):
        return x, True
    return rng.choice(3, p=resid), False

n = 200_000
out = np.array([one_token()[0] for _ in range(n)])
print("tan suat dau ra:", np.round(np.bincount(out, minlength=3) / n, 4), " p =", p)

def one_run(gamma):
    """một lượt: nháp viết gamma token, model lớn kiểm cả gamma token trong MỘT forward"""
    toks = []
    for _ in range(gamma):
        x = rng.choice(3, p=q)
        if rng.random() < min(1.0, p[x] / q[x]):
            toks.append(x)
        else:
            toks.append(rng.choice(3, p=resid))    # sửa token sai rồi dừng lượt
            return toks
    toks.append(rng.choice(3, p=p))                # nhận hết: forward đó cho thêm 1 token miễn phí
    return toks

for gamma in [1, 2, 4, 8]:
    runs = [one_run(gamma) for _ in range(50_000)]
    mean_tok = np.mean([len(r) for r in runs])
    theory = (1 - alpha ** (gamma + 1)) / (1 - alpha)
    allt = np.concatenate(runs)
    freq = np.bincount(allt, minlength=3) / len(allt)
    print(f"gamma={gamma}: token/luot do {mean_tok:.3f}, cong thuc {theory:.3f}, tan suat {np.round(freq, 3)}")

for c in [0.05, 0.2]:                               # c = thời gian 1 bước nháp / 1 bước model lớn
    speed = {g: (1 - alpha ** (g + 1)) / ((1 - alpha) * (g * c + 1)) for g in range(1, 11)}
    best = max(speed, key=speed.get)
    print(f"c={c}: gamma=4 -> x{speed[4]:.2f}; tot nhat gamma={best} -> x{speed[best]:.2f}")
```

Kết quả thật (chạy khoảng 20 giây):

```bash
alpha = 0.7999999999999999 | phan phoi lay lai khi tu choi: [1. 0. 0.]
tan suat dau ra: [0.6009 0.2998 0.0993]  p = [0.6 0.3 0.1]
gamma=1: token/luot do 1.801, cong thuc 1.800, tan suat [0.599 0.301 0.1  ]
gamma=2: token/luot do 2.439, cong thuc 2.440, tan suat [0.6   0.299 0.101]
gamma=4: token/luot do 3.362, cong thuc 3.362, tan suat [0.6 0.3 0.1]
gamma=8: token/luot do 4.321, cong thuc 4.329, tan suat [0.602 0.299 0.099]
c=0.05: gamma=4 -> x2.80; tot nhat gamma=8 -> x3.09
c=0.2: gamma=4 -> x1.87; tot nhat gamma=4 -> x1.87
```

Tần suất đầu ra khớp p tới sai số lấy mẫu (khoảng 0,001 với 200.000 mẫu), dù model nháp q khác hẳn p. Số token mỗi lượt đo được khớp công thức. γ lớn hơn không phải lúc nào cũng tốt: với c = 0,2, γ = 4 là tốt nhất, vì nháp dài thì tốn thời gian viết mà phần cuối hay bị bỏ. Trong model thật, p và q đổi theo từng vị trí và α là trung bình của chúng (bài Leviathan định nghĩa α = E(β)).

**Liên hệ LLM:** model nháp thường là bản nhỏ cùng họ, dùng chung tokenizer với model lớn (bắt buộc, vì phải so p và q trên cùng một vocab). Vì đầu ra không đổi, nhà cung cấp có thể bật kỹ thuật này mà người dùng không thấy khác biệt gì ngoài tốc độ. Nó giúp nhiều nhất khi B nhỏ; khi batch đã lớn và GPU đã compute-bound, phần tính thêm cho nháp bị từ chối không còn miễn phí.

### 9. Những bài toán inference các lab đang gặp

**Vì sao cần:** train một model là chi phí trả một lần; phục vụ nó là chi phí trả cho mỗi token, mãi mãi (Tuần 11, Bài giảng 1, mục 7). Các mục 1–8 không phải mẹo vặt: mỗi cái ra đời để trả lời một bài toán thật.

**Trực giác:** ba nút thắt lớn. (1) Decode memory-bound nên mỗi token đắt. (2) KV cache chiếm bộ nhớ, giới hạn số người dùng cùng lúc. (3) Ngữ cảnh dài làm (2) tệ hơn theo tỉ lệ thuận. Bảng dưới chỉ ghi số có trong trang đã mở.

| Bài toán | Số liệu có nguồn | Hướng giải và kết quả báo cáo |
| --- | --- | --- |
| Chi phí mỗi yêu cầu | [vLLM](https://arxiv.org/abs/2309.06180) dẫn ước tính: một yêu cầu LLM có thể đắt gấp 10 lần một truy vấn từ khóa thông thường | Continuous batching: [Orca](https://www.usenix.org/conference/osdi22/presentation/yu) gấp 36,9 lần thông lượng FasterTransformer trên GPT-3 175B |
| KV cache chiếm và phí bộ nhớ | vLLM: model 13B trên A100 40GB, gần 30% bộ nhớ dành cho trạng thái của yêu cầu; hệ thống cũ chỉ dùng 20,4–38,2% bộ nhớ KV cho token thật | PagedAttention: thông lượng gấp 2–4 lần FasterTransformer và Orca |
| Ngữ cảnh dài | [Llama 3](https://arxiv.org/abs/2407.21783): ngữ cảnh tới 128K token; mục 3 tính ra 16 GiB cache mỗi chuỗi cho bản 8B | [GQA](https://arxiv.org/abs/2305.13245): chất lượng gần MHA, tốc độ gần MQA. [DeepSeek-V2](https://arxiv.org/abs/2405.04434) dùng MLA nén K, V vào một vector ẩn: cache giảm 93,3%, thông lượng sinh tối đa gấp 5,76 lần so với DeepSeek 67B |
| Mỗi token đọc hết trọng số | Mục 1 và 4 | Quantization: [GPTQ](https://arxiv.org/abs/2210.17323) nhanh hơn fp16 khoảng 3,25 lần (A100) và 4,5 lần (A6000); [AWQ](https://arxiv.org/abs/2306.00978) hơn 3 lần so với bản FP16 của Hugging Face. Speculative decoding: 2–3 lần ([Leviathan](https://arxiv.org/abs/2211.17192)), 2–2,5 lần ([Chen](https://arxiv.org/abs/2302.01318)) |

Các con số tăng tốc được đo trên phần cứng, model và đường cơ sở khác nhau, nên không cộng hay so trực tiếp với nhau được.

**Ví dụ số tính tay:** một GPU giả định 80 GiB phục vụ Llama 3 8B bf16 (trọng số ≈ 15 GiB, còn ≈ 65 GiB).

1. GQA, mỗi người 8192 token: 1 GiB cache, phục vụ được 65 người cùng lúc.
2. Nếu là MHA: 4 GiB mỗi người, còn 16 người.
3. GQA nhưng mỗi người 128K token: 16 GiB mỗi người, còn 4 người. Ngữ cảnh dài gấp 16 lần thì số người giảm khoảng 16 lần, và giá mỗi người tăng tương ứng.

**Công thức:**

```latex
\text{số người cùng lúc} = \left\lfloor \frac{\text{VRAM} - W}{M_{KV}(T)} \right\rfloor, \qquad M_{KV}(T) = 2 \cdot L \cdot n_{kv} \cdot d_h \cdot T \cdot b
```

**Code** (python thuần):

```python
# s9_serving.py — một GPU phục vụ được bao nhiêu người cùng lúc? (Llama 3 8B, bf16)
GiB = 2 ** 30
weights = 8.03e9 * 2 / GiB                  # ~15 GiB trọng số bf16 (mục 3)
def kv_gib(n_kv, T, L=32, hd=128, nbytes=2):
    return 2 * L * n_kv * hd * T * nbytes / GiB

for vram in [24, 80]:                        # hai cỡ VRAM giả định
    free = vram - weights
    for name, n_kv in [("MHA 32 KV", 32), ("GQA 8 KV", 8)]:
        for T in [8192, 131072]:
            users = int(free // kv_gib(n_kv, T))
            print(f"{vram} GiB, {name}, T={T:6d}: cache {kv_gib(n_kv, T):5.1f} GiB/nguoi -> {users:3d} nguoi")
# bài vLLM: hệ thống cũ chỉ dùng 20,4–38,2% bộ nhớ KV cho token thật
for used in (0.204, 0.382):
    print(f"neu chi dung {used:.1%} bo nho KV: 80 GiB, GQA, T=8192 -> {int((80 - weights) * used // kv_gib(8, 8192))} nguoi")
```

Kết quả thật:

```bash
24 GiB, MHA 32 KV, T=  8192: cache   4.0 GiB/nguoi ->   2 nguoi
24 GiB, MHA 32 KV, T=131072: cache  64.0 GiB/nguoi ->   0 nguoi
24 GiB, GQA 8 KV, T=  8192: cache   1.0 GiB/nguoi ->   9 nguoi
24 GiB, GQA 8 KV, T=131072: cache  16.0 GiB/nguoi ->   0 nguoi
80 GiB, MHA 32 KV, T=  8192: cache   4.0 GiB/nguoi ->  16 nguoi
80 GiB, MHA 32 KV, T=131072: cache  64.0 GiB/nguoi ->   1 nguoi
80 GiB, GQA 8 KV, T=  8192: cache   1.0 GiB/nguoi ->  65 nguoi
80 GiB, GQA 8 KV, T=131072: cache  16.0 GiB/nguoi ->   4 nguoi
neu chi dung 20.4% bo nho KV: 80 GiB, GQA, T=8192 -> 13 nguoi
neu chi dung 38.2% bo nho KV: 80 GiB, GQA, T=8192 -> 24 nguoi
```

Hai dòng cuối cho thấy vì sao PagedAttention quan trọng: cùng GPU, cùng model, nhưng quản lý bộ nhớ kém thì chỉ phục vụ 13–24 người thay vì 65. Hai cỡ 24 và 80 GiB là giả định để tính, không gắn với một GPU cụ thể.

**Liên hệ LLM:** khi đọc thông báo về model mới, hãy tìm số head KV, cách nén cache và độ dài ngữ cảnh, rồi nhân theo công thức mục 3. Kiến trúc (GQA và MoE ở Bài giảng 1, MLA ở bảng trên) ngày nay được chọn một phần vì chi phí inference, không chỉ vì loss.

### 10. Chạy model thật trên máy của bạn: llama.cpp, Ollama, MLX

**Vì sao cần:** GPT Lab 5 của bạn có 14 triệu tham số. Để cảm nhận mọi thứ ở trên (quantization, KV cache, tốc độ decode) trên model cỡ tỷ tham số, bạn không cần tự viết engine: có sẵn công cụ mã nguồn mở làm việc đó.

**Trực giác:** cả ba công cụ đều làm cùng một việc: nạp trọng số đã lượng tử hóa, prefill prompt, rồi decode từng token với KV cache và các núm sampling của mục 5. Chọn công cụ theo máy; chọn model theo bộ nhớ (mục 7) và ước tốc độ bằng trần của mục 4.

| Công cụ | Trang chính thức | Trang nói gì (đã mở 21/10/2026) | Hợp với |
| --- | --- | --- | --- |
| llama.cpp | [github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) | "LLM inference in C/C++"; hỗ trợ Metal (Apple Silicon) và CUDA (NVIDIA); lượng tử hóa nguyên 1,5 đến 8 bit; dùng file GGUF; phần Quick start có câu lệnh tải model GGUF từ Hugging Face bằng cờ `-hf` | RTX 5060 và Mac M3 |
| Ollama | [github.com/ollama/ollama](https://github.com/ollama/ollama) | chạy model mở trên macOS, Windows, Linux; cài trên Linux/macOS bằng `curl -fsSL https://ollama.com/install.sh \| sh`; chạy bằng `ollama run <tên model>`; liệt kê llama.cpp là một backend | RTX 5060 và Mac M3, cách dễ nhất |
| MLX LM | [github.com/ml-explore/mlx-lm](https://github.com/ml-explore/mlx-lm) | gói Python sinh văn bản và fine-tune LLM trên Apple silicon bằng MLX; `pip install mlx-lm`; `mlx_lm.generate --prompt "..."`; `mlx_lm.convert` với cờ `-q` để lượng tử hóa; tối ưu cho model lớn cần macOS 15.0 trở lên | Chỉ Mac M3 |

Câu lệnh cài và chạy thay đổi theo phiên bản; hãy làm theo README tại thời điểm bạn cài.

**Ví dụ số tính tay:** chọn model cho hai máy, chừa khoảng 2 GiB cho KV cache, activation và hệ điều hành (giả định của bài).

1. RTX 5060 8 GB, model 8B ở 4,5 bit: 8,03 × 10⁹ × 4,5 / 8 / 2³⁰ ≈ 4,2 GiB; 4,2 + 2 ≤ 8: vừa. Trần ≈ 99 token/giây.
2. RTX 5060, model 14B ở 4,5 bit: 14 × 10⁹ × 4,5 / 8 / 2³⁰ ≈ 7,3 GiB; cộng 2 là 9,3 > 8: không vừa.
3. Mac M3 16 GB, model 8B ở 8,5 bit: 7,9 GiB + 2 ≤ 16: vừa, trần 100 / 8,53 ≈ 11,7 token/giây. Cùng model ở 4,5 bit nhanh gấp gần 2 lần.

**Công thức** (gộp mục 4 và 7; b\_w = số bit thật mỗi trọng số kể cả scale):

```latex
\text{vừa máy} \iff \frac{N \, b_w}{8} + M_{KV}(T) + \text{phần chừa} \le \text{bộ nhớ}, \qquad \text{token/giây} \le \frac{8 \, BW}{N \, b_w}
```

**Code** (python thuần):

```python
# s10_fit.py — model cỡ N, lượng tử hóa b bit, có vừa máy không và nhanh tối đa bao nhiêu?
GiB = 2 ** 30
machines = {"RTX 5060 8 GB": (8, 448e9), "Mac M3 16 GB": (16, 100e9)}
spare = 2.0                      # chừa ~2 GiB cho KV cache, activation, hệ điều hành (giả định)
for N, label in [(8.03e9, "8B"), (3e9, "3B"), (14e9, "14B")]:
    for bpw in (16, 8.5, 4.5):
        w = N * bpw / 8
        cells = []
        for m, (mem, bw) in machines.items():
            ok = w / GiB + spare <= mem
            cells.append(f"{m}: {'vua' if ok else 'KHONG':5s} {bw / w:6.1f} tok/s")
        print(f"{label:3s} {bpw:4.1f} bit ({w/GiB:5.1f} GiB) | " + " | ".join(cells))
```

Kết quả thật:

```bash
8B  16.0 bit ( 15.0 GiB) | RTX 5060 8 GB: KHONG   27.9 tok/s | Mac M3 16 GB: KHONG    6.2 tok/s
8B   8.5 bit (  7.9 GiB) | RTX 5060 8 GB: KHONG   52.5 tok/s | Mac M3 16 GB: vua     11.7 tok/s
8B   4.5 bit (  4.2 GiB) | RTX 5060 8 GB: vua     99.2 tok/s | Mac M3 16 GB: vua     22.1 tok/s
3B  16.0 bit (  5.6 GiB) | RTX 5060 8 GB: vua     74.7 tok/s | Mac M3 16 GB: vua     16.7 tok/s
3B   8.5 bit (  3.0 GiB) | RTX 5060 8 GB: vua    140.5 tok/s | Mac M3 16 GB: vua     31.4 tok/s
3B   4.5 bit (  1.6 GiB) | RTX 5060 8 GB: vua    265.5 tok/s | Mac M3 16 GB: vua     59.3 tok/s
14B 16.0 bit ( 26.1 GiB) | RTX 5060 8 GB: KHONG   16.0 tok/s | Mac M3 16 GB: KHONG    3.6 tok/s
14B  8.5 bit ( 13.9 GiB) | RTX 5060 8 GB: KHONG   30.1 tok/s | Mac M3 16 GB: vua      6.7 tok/s
14B  4.5 bit (  7.3 GiB) | RTX 5060 8 GB: KHONG   56.9 tok/s | Mac M3 16 GB: vua     12.7 tok/s
```

Cột tok/s vẫn in ra cho trường hợp "KHONG" để so sánh, nhưng máy không chạy được cấu hình đó trên GPU. Dòng 14B 8,5 bit trên Mac 16 GB là sát nút (13,9 + 2 ≈ 15,9 GiB): bộ nhớ này dùng chung với mọi ứng dụng đang mở. Các số 3B và 14B là cỡ tròn để tính, không gắn với model cụ thể nào.

**Liên hệ LLM:** việc nên làm sau bài này: cài một trong ba công cụ, chạy một model 4 bit cỡ vài tỷ tham số, đo token/giây khi sinh, rồi chia cho trần tính bằng code trên với số tham số và số bit ghi trên trang model. Thử thêm: tăng độ dài prompt lên vài nghìn token và xem token đầu tiên chậm đi bao nhiêu (prefill, mục 1), trong khi tốc độ decode gần như không đổi.

### Hiểu lầm thường gặp

- **"GPU càng nhiều TFLOPS thì chat càng nhanh."** Không hẳn. Khi sinh cho một người, decode bị giới hạn bởi băng thông bộ nhớ (mục 1): RTX 5060 có điểm gãy khoảng 86 FLOP/byte mà decode chỉ đạt khoảng 1. Con số cần xem là GB/s, không phải TFLOPS.
- **"KV cache làm kết quả khác đi một chút để đổi lấy tốc độ."** Không. Nó chỉ bỏ phần tính lặp; `s2_kvcache.py` cho cùng token và logits lệch 4,8 × 10⁻¹⁵. Nếu bản cache của bạn ra khác, đó là lỗi, thường do sai vị trí (`start`/`pos0`) hoặc sai mask.
- **"KV cache nhỏ, không đáng lo."** Với GPT Lab 5 thì đúng (2,25 MiB). Với Llama 3 8B, 16 người × 8192 token đã cần 16 GiB, ngang cả trọng số bf16 (mục 3). Cache tăng tuyến tính theo cả độ dài và số người dùng.
- **"Top-p và top-k là một, chỉ khác cách ghi."** Top-k luôn giữ đúng k token; top-p và min-p tự co giãn theo độ tự tin của model (mục 5: 2 token khi model chắc, 4–5 token khi phân vân).
- **"Quantization 4 bit nghĩa là mỗi trọng số đúng 4 bit."** Còn phải lưu scale (và có khi min) cho mỗi nhóm. Nhóm 32 với scale fp16 là 4,5 bit; Q4\_K của GGUF cũng là 4,5 bit mỗi trọng số. Tính dung lượng file theo số này, không theo 4.
- **"Lượng tử hóa cả tensor bằng một scale là đủ."** Một ít outlier làm int4 cả tensor sai tới 88% trong `s7_quant.py`; theo nhóm 32 còn khoảng 8–10%. Đó là lý do mọi định dạng 4 bit thật đều chia nhóm.
- **"Speculative decoding là xấp xỉ, chất lượng giảm một chút."** Không. Quy tắc giữ với xác suất min(1, p/q) và lấy lại từ max(0, p − q) làm phân phối đầu ra đúng bằng p (mục 8). Model nháp kém chỉ làm chậm hơn, không làm sai hơn.
- **"Batching giúp cả khi chỉ mình tôi dùng máy."** Batching chia mỗi lần đọc trọng số cho nhiều chuỗi; với một người và một câu hỏi, B = 1 và không có gì để chia. Trên máy cá nhân, quantization và model nhỏ hơn mới là thứ giúp.
- **"Tốc độ đo được thấp hơn trần là máy tôi lỗi."** Trần băng thông ÷ trọng số (mục 4) chưa tính KV cache, chi phí gọi kernel và phần làm việc khác. Đạt một phần lớn của trần đã là tốt; vượt trần mới là dấu hiệu bạn đang đo sai.

**Nguồn đã mở khi viết bài này** (21/10/2026): [Holtzman 2019 (top-p)](https://arxiv.org/abs/1904.09751) · [Nguyen 2024 (min-p)](https://arxiv.org/abs/2407.01082) · [Orca (OSDI 2022)](https://www.usenix.org/conference/osdi22/presentation/yu) · [vLLM / PagedAttention](https://arxiv.org/abs/2309.06180) · [LLM.int8()](https://arxiv.org/abs/2208.07339) · [GPTQ](https://arxiv.org/abs/2210.17323) · [AWQ](https://arxiv.org/abs/2306.00978) · [Leviathan 2022 (speculative decoding)](https://arxiv.org/abs/2211.17192) · [Chen 2023 (speculative sampling)](https://arxiv.org/abs/2302.01318) · [GQA](https://arxiv.org/abs/2305.13245) · [DeepSeek-V2](https://arxiv.org/abs/2405.04434) · [The Llama 3 Herd of Models](https://arxiv.org/abs/2407.21783) · [Model card Meta-Llama-3-8B](https://huggingface.co/meta-llama/Meta-Llama-3-8B) · [NVIDIA RTX 5060](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/) · [Flopper.io RTX 5060](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb) · [Apple Support: MacBook Air M3](https://support.apple.com/hi-in/118551) · [Hugging Face: GGUF](https://huggingface.co/docs/hub/gguf) · [llama.cpp](https://github.com/ggml-org/llama.cpp) · [Ollama](https://github.com/ollama/ollama) · [MLX LM](https://github.com/ml-explore/mlx-lm). Không mở được: `config.json` của Meta-Llama-3-8B (repo bị khóa, phải đăng nhập), nên cấu hình lấy từ Bảng 3 của bài Llama 3.

## Lab 8a — GPT hiện đại: RMSNorm, SwiGLU, RoPE, GQA, MoE

Lab này lấy đúng GPT của Lab 5 rồi thay từng mảnh bằng mảnh mà Llama, Qwen, Mixtral đang dùng. Mỗi lần chỉ đổi một thứ, rồi train ngắn để xem val loss đổi bao nhiêu. Có tám bước: (0) môi trường, (1) `model_modern.py` có cờ cho từng mảnh, (2) đếm tham số 7 biến thể, (3) kiểm RoPE, GQA, MoE bằng numpy, (4) `train_modern.py`, (5) train 7 biến thể bằng `run_variants.py`, (6) bản nhỏ trên Mac, (7) README.

Mục tiêu số: biến thể 1 có đúng 13.884.672 tham số như Lab 5. Sáu biến thể sau, mỗi cái bật thêm một cờ, có N tổng 13.879.680 / 13.868.160 / 13.769.856 / 12.590.208 / 33.833.088 / 33.833.088. Hai biến thể MoE có N active mỗi token là 12.599.424 và 19.677.312. Mỗi biến thể train 2000 × 64 × 256 = 32.768.000 token, bằng nửa Lab 6. Bạn nộp một bảng val loss 7 dòng do máy bạn đo.

Lab dùng lại các file đã có. `model.py` (`GPTConfig`, `GPT`, `FeedForward`), `train.py`, `check_log.py`, `plot_utils.py` chép nguyên từ week11. Dữ liệu là `data/viwiki/train.bin`, `val.bin`, `meta.json` do `prepare.py` của Lab 5 ghi. `vocab_size` luôn đọc từ `meta.json`, tức là từ `Lab4Tok`; không chỗ nào để cứng 8192.

"Lab kiến trúc" trong phần Tổng quan chính là Lab 8a. Mỗi khối mới bật tắt bằng đúng một trường config: `ModernConfig` kế thừa `GPTConfig` của `model.py` và thêm các trường `norm`, `mlp`, `pos`, `n_kv_head`, `n_expert`, `moe_top_k`. Code đặt trong `model_modern.py` để `model.py` mà Lab 5–7 đang dùng giữ nguyên; để mọi trường mặc định thì hai file cho cùng một model.

Về các con số: số tham số tính bằng công thức và đã chạy thật trong môi trường soạn bài; của bạn phải khớp đúng nếu V = 8192. Ba bài kiểm RoPE, GQA, MoE chạy thật bằng numpy. Môi trường soạn bài không có PyTorch, nên code torch được kiểm bằng `python -m py_compile` và đối chiếu API trên [docs.pytorch.org](https://docs.pytorch.org/docs/stable/index.html). Số loss, tốc độ và thời gian trên GPU là ước lượng, ô số đo để trống `___` cho bạn điền.

Công thức các mảnh lấy từ bài báo gốc, không từ câu chữ của hai bài giảng:

| Mảnh | Thay cho | Nguồn |
| --- | --- | --- |
| RMSNorm: x / √(mean(x²) + ε) · γ | LayerNorm (trừ trung bình, có β) | [Zhang và Sennrich 2019](https://arxiv.org/abs/1910.07467), công thức 4 |
| SwiGLU: W\_down(SiLU(W\_gate x) ⊙ W\_up x), không bias, hidden 2/3 của 4d | FFN GELU 4d | [Shazeer 2020](https://arxiv.org/abs/2002.05202), công thức 6; [LLaMA](https://arxiv.org/abs/2302.13971) mục 2.2 |
| RoPE: quay từng cặp chiều của q, k một góc m·θ\_i, θ\_i = 10000^(−2i/hs) | `pos_emb` học được | [RoFormer](https://arxiv.org/abs/2104.09864), công thức 15–16 |
| GQA: n\_kv\_head cặp K, V dùng chung cho n\_head head Q | MHA (n\_kv\_head = n\_head) | [Ainslie và cộng sự 2023](https://arxiv.org/abs/2305.13245) |
| MoE: router chọn top-k trong E FFN; aux loss α · E · Σ f\_i · P\_i với α = 0,01 | Một FFN cho mọi token | [Switch Transformer](https://arxiv.org/abs/2101.03961) mục 2.2; [Mixtral](https://arxiv.org/abs/2401.04088) mục 2.1 |

### Cấu trúc thư mục

```
ai-roadmap/week12/
├── model.py, train.py          # chép từ week11, không sửa
├── check_log.py, plot_utils.py # chép từ week11
├── bpe.py, tok_lab4.py, codec.py, models/lab5.model   # chép từ week10 (Lab 8b dùng để giải mã)
├── model_modern.py             # 8a bước 1 — cờ norm, mlp, pos, n_kv_head, MoE; 8b thêm cache, top-p
├── variants.py                 # 8a bước 2 — 7 biến thể + công thức đếm (không cần torch)
├── count_modern.py             # 8a bước 2 — đếm bằng công thức, rồi bằng model_modern.py
├── test_np.py                  # 8a bước 3 — RoPE, GQA, MoE bằng numpy
├── train_modern.py             # 8a bước 4 — train.py sửa 6 chỗ
├── run_variants.py             # 8a bước 5 — train 7 biến thể, ghi variants.csv
├── kv_np.py, kv_mem.py         # 8b — cache bằng numpy, công thức bộ nhớ
├── check_cache.py, bench_gen.py, sample_topp.py   # 8b — cần torch
├── quant_np.py, quant_int8.py  # 8b tùy chọn — int8
├── data/viwiki/, data/shakespeare/, data/vi_wiki.txt   # không commit
├── out_modern/                 # 1_base/ … 7_moe_k2/: train_log.csv, ckpt.pt; variants.csv
├── out_modern_mac/             # bản Mac
└── README.md                   # 8a bước 7, 8b bước 6
```

### Bước 0 — Môi trường và file chép lại

Mục tiêu: dùng lại venv, code và dữ liệu của Lab 5–7, không tokenize lại.

**PC RTX 5060 (PowerShell):**

```bash
mkdir ai-roadmap\week12; cd ai-roadmap\week12
..\week07\.venv\Scripts\activate
copy ..\week11\model.py .
copy ..\week11\train.py .
copy ..\week11\check_log.py .
copy ..\week11\plot_utils.py .
copy ..\week10\bpe.py .
copy ..\week10\tok_lab4.py .
copy ..\week10\codec.py .
mkdir models; copy ..\week10\models\lab5.model models\
xcopy /E /I ..\week11\data\viwiki data\viwiki
copy ..\week10\data\vi_wiki.txt data\
python -c "import json, torch; m = json.load(open('data/viwiki/meta.json', encoding='utf-8')); print(m['vocab_size'], m['eot'], torch.__version__, torch.cuda.is_available())"
```

**MacBook Air M3:**

```bash
mkdir -p ai-roadmap/week12 && cd ai-roadmap/week12
source ../week07/.venv/bin/activate
cp ../week11/{model.py,train.py,check_log.py,plot_utils.py} .
cp ../week10/{bpe.py,tok_lab4.py,codec.py} .
mkdir -p data && cp -r ../week11/data/shakespeare data/
python -c "import json, torch; m = json.load(open('data/shakespeare/meta.json')); print(m['vocab_size'], torch.__version__, torch.backends.mps.is_available())"
```

Kết quả kỳ vọng: PC in `8192 8191`, phiên bản torch và `True` (hai số đầu là của `Lab4Tok`; nếu Lab 4 của bạn khác cấu hình mặc định thì in số của bạn). Mac in `65`, phiên bản torch và `True`.

`data/vi_wiki.txt` (khoảng 50 MB) chỉ để `sample_topp.py` ở Lab 8b đếm âm tiết có thật; thiếu thì script bỏ qua phần đó. Tạo `.gitignore` gồm `data/`, `*.pt`, `.venv/`. Lab 8a ghi 7 file `ckpt.pt`, hai file MoE mỗi file khoảng 400 MB (33,8 triệu tham số × 4 byte × 3 cho trọng số và hai trạng thái AdamW), nên tuyệt đối không commit.

Tự kiểm tra:

- `python check_log.py ..\week11\out_scale\d384\train_log.csv` vẫn in `DAT`: `train.py` và dữ liệu vừa chép là bản chạy được.
- `python -c "from codec import Codec; c = Codec('data/viwiki'); print(c.decode(c.encode('Hà Nội')))"` in lại `Hà Nội`. Báo thiếu `models/lab5.model` thì chép lại thư mục `models` từ week10.

### Bước 1 — model\_modern.py: mỗi mảnh một cờ

Mục tiêu: một file model có đủ năm cờ, để mặc định thì giống hệt `model.py`. Bật cờ nào thì chỉ mảnh đó đổi.

| Cờ trong `ModernConfig` | Giá trị | Đổi chỗ nào |
| --- | --- | --- |
| `norm` | `"layer"` (Lab 5) / `"rms"` | `ln1`, `ln2`, `ln_f` |
| `mlp` | `"gelu"` (4d, Lab 5) / `"swiglu"` (8/3·d làm tròn lên bội số 64) | FFN của mỗi Block |
| `pos` | `"learned"` (Lab 5) / `"rope"` | Bỏ `pos_emb`, quay q và k trong attention |
| `n_kv_head` | `0` = bằng `n_head` (MHA) / `1` = MQA / ở giữa = GQA | Cỡ của `qkv`, số cặp K, V |
| `n_expert`, `moe_top_k`, `aux_coef` | `0` = không MoE / ví dụ 4 expert, top-1 hoặc top-2, 0,01 | FFN thành router + E expert; loss train cộng aux |

Ba điều giữ nguyên để so công bằng với Lab 5: `qkv` không bias, `proj` của attention có bias, weight tying và init std 0,02 (thu nhỏ cho mọi `proj.weight`). Llama bỏ hết bias; ở đây giữ bias của `proj` để mỗi biến thể chỉ khác đúng một thứ.

Tên lớp và thuộc tính giữ như `model.py`: `model.blocks[l].attn.use_flash` và `model.blocks[l].attn.last_att` vẫn dùng được, nên `attn_map.py` của Lab 5 và cách bật tắt SDPA của Lab 7 không phải sửa. Tham số `cache`, `caches`, `pos0` chưa dùng ở Lab 8a; Lab 8b dùng chúng cho KV cache.

```python
# model_modern.py — GPT của Lab 5 thêm các cờ kiến trúc hiện đại (Lab 8a); Lab 8b thêm KV cache, top-p
# Mọi cờ để mặc định thì model giống hệt model.py: cùng số tham số 13.884.672 với V = 8192.
import math
from dataclasses import dataclass

import torch
import torch.nn as nn
from torch.nn import functional as F
from model import GPT, GPTConfig, FeedForward   # dùng lại init và FFN GELU của Lab 5


@dataclass
class ModernConfig(GPTConfig):
    norm: str = "layer"        # "layer" (LayerNorm, Lab 5) | "rms" (RMSNorm)
    mlp: str = "gelu"          # "gelu" (4d, Lab 5) | "swiglu" (8/3·d, làm tròn lên bội số mult)
    pos: str = "learned"       # "learned" (pos_emb, Lab 5) | "rope"
    n_kv_head: int = 0         # 0 = bằng n_head (MHA); 1 = MQA; ở giữa = GQA
    n_expert: int = 0          # 0 = FFN thường; > 0 = MoE với n_expert expert
    moe_top_k: int = 1         # mỗi token đi qua bao nhiêu expert
    aux_coef: float = 0.01     # hệ số aux loss cân bằng tải (Switch Transformer dùng 1e-2)
    rope_base: float = 10000.0
    mult: int = 64


class RMSNorm(nn.Module):
    """y = x / sqrt(mean(x²) + eps) · γ. Không trừ trung bình, không có β."""

    def __init__(self, d, eps=1e-5):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(d))

    def forward(self, x):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * self.weight


def make_norm(cfg):
    return RMSNorm(cfg.n_embd) if cfg.norm == "rms" else nn.LayerNorm(cfg.n_embd)


def swiglu_hidden(d, mult=64):
    return math.ceil(8 * d / (3 * mult)) * mult


class SwiGLU(nn.Module):
    """FFN(x) = W_down( SiLU(W_gate x) ⊙ W_up x ), không bias, hidden = 8/3·d."""

    def __init__(self, cfg):
        super().__init__()
        hid = swiglu_hidden(cfg.n_embd, cfg.mult)
        self.w_gate = nn.Linear(cfg.n_embd, hid, bias=False)
        self.w_up = nn.Linear(cfg.n_embd, hid, bias=False)
        self.proj = nn.Linear(hid, cfg.n_embd, bias=False)   # tên "proj" để được thu nhỏ init như Lab 5
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, x):
        return self.drop(self.proj(F.silu(self.w_gate(x)) * self.w_up(x)))


def make_ffn(cfg):
    return SwiGLU(cfg) if cfg.mlp == "swiglu" else FeedForward(cfg)


def rope_cache(T, hs, base=10000.0):
    """cos, sin shape (T, hs/2). Cặp chiều thứ i quay với tần số θ_i = base^(-2i/hs)."""
    theta = 1.0 / base ** (torch.arange(0, hs, 2).float() / hs)
    ang = torch.outer(torch.arange(T).float(), theta)         # (T, hs/2): góc m·θ_i
    return ang.cos(), ang.sin()


def apply_rope(x, cos, sin):
    """x (B, nh, T, hs). Ghép chiều i với chiều i + hs/2 thành một cặp rồi quay một góc m·θ_i."""
    x1, x2 = x.chunk(2, dim=-1)
    cos, sin = cos.to(x.dtype), sin.to(x.dtype)                # giữ bf16 dưới autocast
    return torch.cat([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1)


class Attention(nn.Module):
    """Causal self-attention có RoPE, GQA và KV cache. qkv không bias như Lab 5."""

    def __init__(self, cfg):
        super().__init__()
        assert cfg.n_embd % cfg.n_head == 0
        self.n_head = cfg.n_head
        self.n_kv = cfg.n_kv_head or cfg.n_head
        assert self.n_head % self.n_kv == 0, "n_head phải chia hết cho n_kv_head"
        self.hs = cfg.n_embd // cfg.n_head
        self.rope = cfg.pos == "rope"
        self.dropout = cfg.dropout
        self.qkv = nn.Linear(cfg.n_embd, cfg.n_embd + 2 * self.n_kv * self.hs, bias=False)
        self.proj = nn.Linear(cfg.n_embd, cfg.n_embd)
        self.attn_drop = nn.Dropout(cfg.dropout)
        self.resid_drop = nn.Dropout(cfg.dropout)
        mask = torch.tril(torch.ones(cfg.block_size, cfg.block_size, dtype=torch.bool))
        self.register_buffer("mask", mask, persistent=False)
        self.use_flash = True
        self.last_att = None

    def forward(self, x, cos=None, sin=None, cache=None):
        B, T, C = x.shape
        kv_dim = self.n_kv * self.hs
        q, k, v = self.qkv(x).split([C, kv_dim, kv_dim], dim=2)
        q = q.view(B, T, self.n_head, self.hs).transpose(1, 2)    # (B, h, T, hs)
        k = k.view(B, T, self.n_kv, self.hs).transpose(1, 2)      # (B, n_kv, T, hs)
        v = v.view(B, T, self.n_kv, self.hs).transpose(1, 2)
        if self.rope:
            q, k = apply_rope(q, cos, sin), apply_rope(k, cos, sin)
        if cache is not None:                                     # Lab 8b: nối K, V cũ, lưu lại
            if "k" in cache:
                k = torch.cat([cache["k"], k], dim=2)
                v = torch.cat([cache["v"], v], dim=2)
            cache["k"], cache["v"] = k, v                         # lưu SAU RoPE, TRƯỚC khi lặp head
        S = k.size(2)
        causal = S == T                                           # chưa có token cũ: mask tam giác
        assert causal or T == 1, "có cache thì mỗi lần chỉ đưa vào 1 token"
        if self.n_kv != self.n_head:                              # GQA: mỗi cặp K, V dùng cho nhiều head Q
            k = k.repeat_interleave(self.n_head // self.n_kv, dim=1)
            v = v.repeat_interleave(self.n_head // self.n_kv, dim=1)
        if self.use_flash:
            y = F.scaled_dot_product_attention(
                q, k, v, dropout_p=self.dropout if self.training else 0.0, is_causal=causal)
        else:
            att = (q @ k.transpose(-2, -1)) / math.sqrt(self.hs)  # (B, h, T, S)
            if causal:
                att = att.masked_fill(~self.mask[:T, :T], float("-inf"))
            att = F.softmax(att, dim=-1)
            self.last_att = att.detach()
            y = self.attn_drop(att) @ v
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.resid_drop(self.proj(y))


class MoE(nn.Module):
    """Router chọn top-k trong n_expert FFN cho từng token. Ghi aux loss vào self.aux."""

    def __init__(self, cfg):
        super().__init__()
        self.E, self.k = cfg.n_expert, cfg.moe_top_k
        self.router = nn.Linear(cfg.n_embd, self.E, bias=False)
        self.experts = nn.ModuleList([make_ffn(cfg) for _ in range(self.E)])
        self.aux = torch.zeros(())

    def forward(self, x):
        B, T, C = x.shape
        xf = x.reshape(-1, C)                                     # (n, C), n = B·T token
        probs = F.softmax(self.router(xf).float(), dim=-1)        # (n, E)
        w, idx = probs.topk(self.k, dim=-1)                       # (n, k): trọng số và số hiệu expert
        if self.k > 1:
            w = w / w.sum(-1, keepdim=True)                       # như Mixtral: softmax trên top-k
        out = torch.zeros_like(xf)
        for e, expert in enumerate(self.experts):
            tok, slot = torch.where(idx == e)                     # token nào chọn expert e, ở ô thứ mấy
            if tok.numel() == 0:
                continue
            y = expert(xf[tok]) * w[tok, slot].unsqueeze(-1)
            out.index_add_(0, tok, y.to(out.dtype))
        f = F.one_hot(idx, self.E).float().sum(dim=(0, 1)) / idx.numel()   # tỉ lệ lượt gửi tới mỗi expert
        P = probs.mean(dim=0)                                     # xác suất router trung bình
        self.aux = self.E * (f * P).sum()                         # = 1 khi chia đều; tiến tới E khi dồn hết 1 chỗ
        return out.view(B, T, C)


class Block(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.ln1 = make_norm(cfg)
        self.attn = Attention(cfg)
        self.ln2 = make_norm(cfg)
        self.ffn = MoE(cfg) if cfg.n_expert > 0 else make_ffn(cfg)

    def forward(self, x, cos=None, sin=None, cache=None):
        x = x + self.attn(self.ln1(x), cos, sin, cache)
        x = x + self.ffn(self.ln2(x))
        return x


def chon_token(logits, temperature=1.0, top_k=None, top_p=None):
    """logits (B, V) của vị trí cuối -> token kế tiếp (B, 1)."""
    logits = logits.float() / temperature
    if top_k is not None:
        v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
        logits[logits < v[:, [-1]]] = -float("inf")
    if top_p is not None:
        raise NotImplementedError("top-p: viết ở Lab 8b bước 5")
    probs = F.softmax(logits, dim=-1)
    return torch.multinomial(probs, num_samples=1)


class GPTModern(nn.Module):
    _init_weights = GPT._init_weights                             # cùng init std 0,02 như Lab 5

    def __init__(self, cfg: ModernConfig):
        super().__init__()
        self.cfg = cfg
        self.tok_emb = nn.Embedding(cfg.vocab_size, cfg.n_embd)
        self.pos_emb = nn.Embedding(cfg.block_size, cfg.n_embd) if cfg.pos == "learned" else None
        self.drop = nn.Dropout(cfg.dropout)
        self.blocks = nn.ModuleList([Block(cfg) for _ in range(cfg.n_layer)])
        self.ln_f = make_norm(cfg)
        self.lm_head = nn.Linear(cfg.n_embd, cfg.vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight
        if cfg.pos == "rope":
            cos, sin = rope_cache(cfg.block_size, cfg.n_embd // cfg.n_head, cfg.rope_base)
            self.register_buffer("rope_cos", cos, persistent=False)
            self.register_buffer("rope_sin", sin, persistent=False)
        self.apply(self._init_weights)
        for name, p in self.named_parameters():
            if name.endswith("proj.weight"):
                nn.init.normal_(p, mean=0.0, std=0.02 / math.sqrt(2 * cfg.n_layer))
        self.last_aux = 0.0

    def n_active(self):
        """Tham số một token thật sự dùng: bỏ các expert không được chọn."""
        n = sum(p.numel() for p in self.parameters())
        if self.cfg.n_expert:
            one = sum(p.numel() for p in self.blocks[0].ffn.experts[0].parameters())
            n -= self.cfg.n_layer * (self.cfg.n_expert - self.cfg.moe_top_k) * one
        return n

    def forward(self, idx, targets=None, caches=None, pos0=0):
        B, T = idx.shape
        assert pos0 + T <= self.cfg.block_size, "chuỗi dài hơn block_size"
        x = self.tok_emb(idx)
        cos = sin = None
        if self.pos_emb is not None:
            x = x + self.pos_emb(torch.arange(pos0, pos0 + T, device=idx.device))
        else:
            cos, sin = self.rope_cos[pos0:pos0 + T], self.rope_sin[pos0:pos0 + T]
        x = self.drop(x)
        for i, blk in enumerate(self.blocks):
            x = blk(x, cos, sin, None if caches is None else caches[i])
        logits = self.lm_head(self.ln_f(x))
        aux = None
        if self.cfg.n_expert:
            aux = sum(blk.ffn.aux for blk in self.blocks) / self.cfg.n_layer
            self.last_aux = aux.detach()
        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.view(-1, logits.size(-1)), targets.view(-1))
            if aux is not None and self.training:                 # val loss vẫn là cross-entropy thuần
                loss = loss + self.cfg.aux_coef * aux
        return logits, loss

    @torch.no_grad()
    def generate(self, idx, max_new_tokens, temperature=1.0, top_k=None, top_p=None):
        """Không cache: mỗi token mới chạy lại cả chuỗi, như Lab 5."""
        for _ in range(max_new_tokens):
            logits, _ = self(idx[:, -self.cfg.block_size:])
            idx = torch.cat((idx, chon_token(logits[:, -1, :], temperature, top_k, top_p)), dim=1)
        return idx
```

Bốn chỗ đã đối chiếu với docs PyTorch 2.14:

- [`F.scaled_dot_product_attention`](https://docs.pytorch.org/docs/2.14/generated/torch.nn.functional.scaled_dot_product_attention.html) có chữ ký `(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None, enable_gqa=False)`. Khi số query khác số key, mask của `is_causal=True` "căn góc trên bên trái". Vì vậy lúc có cache (1 query, nhiều key) phải truyền `is_causal=False`; code làm việc này bằng biến `causal = S == T`.
- Cũng trang đó: `enable_gqa=True` cho hàm tự xử lý GQA, nhưng docs ghi là thử nghiệm và chỉ một số kernel CUDA hỗ trợ. Code dùng `repeat_interleave` trên dim của head, đúng cách bản tham chiếu trong docs làm, nên chạy được cả cpu, mps và cuda.
- [`nn.RMSNorm`](https://docs.pytorch.org/docs/2.14/generated/torch.nn.RMSNorm.html) có sẵn, công thức y = x / √(ε + mean(x²)) · γ, γ khởi tạo bằng 1, ε mặc định là epsilon máy. Lớp `RMSNorm` tự viết ở trên cùng công thức, ε = 1e-5, để bạn thấy nó chỉ có một dòng.
- `Tensor.index_add_(dim, index, source, *, alpha=1)` cộng `source` vào các hàng có số hiệu trong `index`. Trong `MoE`, nó cộng output của từng expert vào đúng token đã chọn expert đó.

Vài chỗ dễ sai trong code:

- `apply_rope` ép `cos`, `sin` về kiểu của `x`. Dưới bf16 autocast, q và k là bf16; nhân với `cos` fp32 sẽ ra fp32, trong khi v vẫn là bf16, và SDPA báo lỗi khác kiểu.
- RoPE ghép chiều i với chiều i + hs/2 (kiểu "rotate half", giống bản Llama trên Hugging Face). RoFormer ghép hai chiều liền nhau. Hai cách khác thứ tự chiều nhưng cùng tính chất tương đối; Bước 3 kiểm điều này.
- MoE top-1 giữ trọng số p của expert được chọn như Switch Transformer. Nếu chuẩn hoá lại thành 1, router không nhận gradient nào từ loss chính. Top-k > 1 thì chia cho tổng, tương đương softmax trên top-k logit như Mixtral.
- Aux loss chỉ cộng vào loss khi `model.training` là `True`. `estimate_loss` gọi `model.eval()`, nên cột `val_loss` vẫn là cross-entropy thuần, so được với Lab 5.
- Vòng `for e, expert in ...` của MoE gọi từng expert riêng, với số token khác nhau mỗi bước. Đây là cách dễ đọc nhất, không phải cách nhanh nhất; các thư viện MoE thật gom token theo expert rồi nhân một lần.

Tự kiểm tra (đọc code):

- Để mọi cờ mặc định, mỗi Block có đúng các tham số như `model.py`: `ln1`, `attn.qkv` (d × 3d vì `n_kv = n_head`), `attn.proj`, `ln2`, `ffn.fc`, `ffn.proj`. Bước 2 xác nhận bằng số.
- `python -m py_compile model_modern.py` không in gì. File đã qua bước này trong môi trường soạn bài.

### Bước 2 — Đếm tham số 7 biến thể

Mục tiêu: biết trước N tổng và N active của từng biến thể, rồi để `model_modern.py` xác nhận từng số.

Bảy biến thể cộng dồn giống cách Lab 7 làm: dòng sau giữ mọi thứ của dòng trước và bật thêm đúng một cờ. Hiệu hai dòng liền nhau là tác dụng của một mảnh. Dòng 5 trở đi gần giống Llama 3 thu nhỏ (RMSNorm, SwiGLU, RoPE, GQA). Dòng 6 và 7 thay FFN bằng 4 expert cùng cỡ, chọn 1 hoặc 2. Dòng 6 có FLOPs mỗi token gần bằng dòng 5, nhưng tổng tham số gấp gần 2,7 lần.

Viết `variants.py`. File không cần torch; `count_modern.py`, `run_variants.py` và các script của Lab 8b dùng chung nó.

```python
# variants.py — 7 biến thể của Lab 8a và công thức đếm tham số (không cần torch)
import json
import math
import os

# Mỗi biến thể bật thêm MỘT thứ so với dòng trước (cộng dồn), giống cách Lab 7 làm.
# 0 ở n_kv_head nghĩa là bằng n_head (MHA thường).
VARIANTS = [
    ("1_base",   dict(norm="layer", mlp="gelu",   pos="learned", n_kv_head=0, n_expert=0, moe_top_k=1)),
    ("2_rms",    dict(norm="rms")),
    ("3_swiglu", dict(mlp="swiglu")),
    ("4_rope",   dict(pos="rope")),
    ("5_gqa",    dict(n_kv_head=2)),
    ("6_moe_k1", dict(n_expert=4, moe_top_k=1)),
    ("7_moe_k2", dict(moe_top_k=2)),
]

PRESETS = {
    # PC: model Lab 5, một nửa số token của Lab 6 (2000 bước thay vì 4000)
    "pc": {"data": "data/viwiki", "n_layer": 6, "n_head": 6, "n_embd": 384, "block_size": 256,
           "batch_size": 64, "max_iters": 2000, "warmup": 200, "dropout": 0.1, "eval_iters": 50, "lr": 1e-3},
    # Mac: baby GPT của Lab 5 bước 3, 1000 bước
    "mac": {"data": "data/shakespeare", "n_layer": 4, "n_head": 4, "n_embd": 128, "block_size": 64,
            "batch_size": 12, "max_iters": 1000, "warmup": 100, "dropout": 0.0, "eval_iters": 20, "lr": 1e-3},
}


def cau_hinh(i):
    """Cờ đầy đủ của biến thể thứ i (cộng dồn các dòng 0..i)."""
    c = {}
    for _, thay_doi in VARIANTS[:i + 1]:
        c.update(thay_doi)
    return c


def vocab_size(data_dir):
    with open(os.path.join(data_dir, "meta.json"), encoding="utf-8") as f:
        return json.load(f)["vocab_size"]          # lấy từ prepare.py (Lab4Tok), không để cứng


def swiglu_hidden(d, mult=64):
    return math.ceil(8 * d / (3 * mult)) * mult    # 8/3·d làm tròn lên bội số của mult


def n_params(V, T, L, d, h, norm, mlp, pos, n_kv_head, n_expert, moe_top_k, mult=64):
    """Giống model_modern.py. Trả (tổng, không tính embedding, active mỗi token, tham số 1 expert)."""
    hs = d // h
    kv = n_kv_head or h
    p_norm = d if norm == "rms" else 2 * d                    # RMSNorm chỉ có γ; LayerNorm có γ và β
    attn = d * (d + 2 * kv * hs) + (d * d + d)                # qkv không bias + proj có bias (như Lab 5)
    if mlp == "swiglu":
        ffn1 = 3 * d * swiglu_hidden(d, mult)                 # w_gate, w_up, proj; không bias
    else:
        ffn1 = 8 * d * d + 5 * d                              # fc 4d²+4d, proj 4d²+d
    if n_expert:
        ffn, ffn_active = d * n_expert + n_expert * ffn1, d * n_expert + moe_top_k * ffn1
    else:
        ffn, ffn_active = ffn1, ffn1
    block = 2 * p_norm + attn + ffn
    body = L * block + p_norm                                 # các Block + ln_f
    emb = V * d + (T * d if pos == "learned" else 0)          # lm_head dùng chung tok_emb
    total = body + emb
    active = total - L * (ffn - ffn_active)
    return total, body, active, ffn1


def flops_per_token(N_active, L, T, d):
    return 6 * N_active + 12 * L * T * d                      # GQA không đổi phần QKᵀ, AV: số head Q vẫn là h
```

Viết `count_modern.py`. Nửa đầu chỉ dùng công thức, chạy được ở bất kỳ máy nào. Nửa sau dựng `GPTModern` thật rồi so cả N tổng lẫn N active.

```python
# count_modern.py — đếm tham số 7 biến thể bằng công thức, rồi bằng model_modern.py nếu có torch
import argparse
from variants import VARIANTS, PRESETS, cau_hinh, vocab_size, n_params, flops_per_token

ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="pc", choices=list(PRESETS))
ap.add_argument("--V", type=int, default=None, help="chỉ dùng khi chưa có meta.json")
args = ap.parse_args()

P = PRESETS[args.preset]
L, h, d, T = P["n_layer"], P["n_head"], P["n_embd"], P["block_size"]
V = args.V if args.V else vocab_size(P["data"])
print(f"preset {args.preset}: V = {V}, T = {T}, L = {L}, d = {d}, h = {h}")
print(f"{'bien the':9s} {'N tong':>11s} {'khong emb':>11s} {'active':>11s} {'MFLOP/tok':>9s}")
ket_qua = []
for i, (ten, _) in enumerate(VARIANTS):
    c = cau_hinh(i)
    N, body, act, _ = n_params(V, T, L, d, h, **c)
    ket_qua.append((ten, c, N, act))
    print(f"{ten:9s} {N:11,} {body:11,} {act:11,} {flops_per_token(act, L, T, d) / 1e6:9.1f}")

try:
    import torch  # noqa: F401
    from model_modern import GPTModern, ModernConfig
except ImportError:
    print("(không có torch: bỏ qua phần đếm bằng model_modern.py)")
    raise SystemExit(0)

print("\nso voi model_modern.py:")
for ten, c, N, act in ket_qua:
    m = GPTModern(ModernConfig(vocab_size=V, block_size=T, n_layer=L, n_head=h, n_embd=d, **c))
    code = sum(p.numel() for p in m.parameters())
    ok = code == N and m.n_active() == act
    print(f"{ten:9s} code {code:11,} active {m.n_active():11,}  {'OK' if ok else 'LECH'}")
```

Chạy: `python count_modern.py`. Kết quả với V = 8192 (phần công thức đã chạy thật):

```bash
preset pc: V = 8192, T = 256, L = 6, d = 384, h = 6
bien the       N tong   khong emb      active MFLOP/tok
1_base     13,884,672  10,640,640  13,884,672      90.4
2_rms      13,879,680  10,635,648  13,879,680      90.4
3_swiglu   13,868,160  10,624,128  13,868,160      90.3
4_rope     13,769,856  10,624,128  13,769,856      89.7
5_gqa      12,590,208   9,444,480  12,590,208      82.6
6_moe_k1   33,833,088  30,687,360  12,599,424      82.7
7_moe_k2   33,833,088  30,687,360  19,677,312     125.1
```

Trên PC có torch, sau bảng này còn bảy dòng `so voi model_modern.py`, dòng nào cũng phải in `OK`. Dòng `1_base` bằng đúng 13.884.672 của Lab 5 và 10.640.640 của Lab 6. Nếu `vocab_size` của bạn khác 8192, chỉ cột "N tong" và "active" đổi 384 × (V − 8192); cột "khong emb" giữ nguyên. Bài giảng 1 mục 9 ra số hơi khác vì khác cấu hình, không phải lỗi: ở đó bỏ bias của proj trước GQA (6 × 384 = 2.304, nên còn 12.587.904 thay vì 12.590.208) và MoE dùng 8 expert top-2 (62.151.552 tổng, 19.684.224 active); lab giữ bias proj và dùng 4 expert.

Tính tay từng hiệu, d = 384, L = 6, hs = 64:

| Dòng | Thay đổi | Chênh N | Tính |
| --- | --- | --- | --- |
| 2 | LayerNorm → RMSNorm | −4.992 | Mỗi norm mất β (d số); 2 norm mỗi lớp × 6 lớp + `ln_f` = 13 × 384 |
| 3 | GELU 4d → SwiGLU 1024 | −11.520 | 8d² + 5d = 1.181.568 thành 3 × 384 × 1024 = 1.179.648; chênh 1.920 × 6 |
| 4 | `pos_emb` → RoPE | −98.304 | T × d = 256 × 384; RoPE không có tham số |
| 5 | 6 cặp K, V → 2 | −1.179.648 | `qkv`: 384 × 1152 = 442.368 thành 384 × 640 = 245.760; chênh 196.608 × 6 |
| 6 | 1 FFN → router + 4 expert, top-1 | +21.242.880 tổng, +9.216 active | Mỗi lớp thêm 3 expert (3 × 1.179.648) và router 384 × 4 = 1.536 |
| 7 | top-1 → top-2 | 0 tổng, +7.077.888 active | Mỗi token dùng thêm 1 expert mỗi lớp: 6 × 1.179.648 |

Đọc kết quả:

- Ba dòng đầu gần như không đổi N. RMSNorm và SwiGLU được chọn vì train tốt hơn hoặc nhanh hơn, không phải vì tiết kiệm tham số. Hidden 8/3 · 384 = 1024 là số nguyên và là bội của 64, nên SwiGLU có gần đúng bằng số tham số của FFN 4d, như bài báo của Shazeer đặt ra.
- GQA bớt 8,6% tham số, nhưng lợi chính nằm ở inference: KV cache nhỏ đi 3 lần (Lab 8b).
- Cột MFLOP/token dùng N active. Dòng 6 có 82,7 MFLOP, gần bằng dòng 5. Nó có 30,7 triệu tham số không tính embedding nhưng mỗi token chỉ đi qua khoảng 9,5 triệu. Dòng 7 tốn FLOPs gấp 1,5 lần dòng 5. Mixtral đi theo đúng lô-gic này: 47B tham số tổng, 13B active.

Tự kiểm tra:

- Tính tay N active của dòng 6 từ dòng 5: 12.590.208 + 6 × 1.536 = 12.599.424.
- Giải thích được vì sao `n_kv_head = 4` không dùng được với `n_head = 6`: mỗi cặp K, V phải phục vụ cùng một số head Q, nên `n_head % n_kv_head` phải bằng 0. Với 6 head chỉ có 1, 2, 3, 6.

### Bước 3 — Kiểm RoPE, GQA và MoE bằng numpy

Mục tiêu: trước khi train, tự thấy ba mảnh mới tính đúng điều chúng hứa. Script chép đúng phép tính của `rope_cache`, `apply_rope`, phần lặp K, V và lớp `MoE` sang numpy, nên chạy được trên máy không có torch.

Ba điều cần kiểm:

1. **RoPE tương đối.** RoFormer (công thức 16) chứng minh (R\_m q)ᵀ (R\_n k) = qᵀ R\_(n−m) k: điểm attention chỉ phụ thuộc khoảng cách n − m. Dịch cả hai vị trí cùng một khoảng s thì điểm phải giữ nguyên. Phép quay cũng không đổi độ dài vector.
2. **GQA chia cặp K, V đúng head.** Với 6 head Q và 2 cặp K, V, head 0–2 dùng cặp 0, head 3–5 dùng cặp 1. `repeat_interleave` lặp từng phần tử liền nhau (k0, k0, k0, k1, k1, k1), giống `np.repeat`.
3. **MoE route đúng và aux loss đúng.** Mỗi token phải đi vào expert mà router cho điểm cao nhất, output bằng p × expert(x). Aux loss E · Σ f\_i · P\_i bằng 1 khi chia đều, tăng dần tới E khi dồn hết vào một expert. Switch Transformer ghi nó "đạt cực tiểu khi phân phối đều".

```python
# test_np.py — kiểm RoPE, GQA và MoE bằng numpy, cùng phép tính với model_modern.py (không cần torch)
import numpy as np

rng = np.random.default_rng(0)


# ---------- RoPE: cùng công thức với rope_cache và apply_rope ----------
def rope_cache(T, hs, base=10000.0):
    theta = 1.0 / base ** (np.arange(0, hs, 2) / hs)          # (hs/2,)
    ang = np.outer(np.arange(T), theta)                         # (T, hs/2)
    return np.cos(ang), np.sin(ang)


def apply_rope(x, cos, sin):                                    # x (..., T, hs)
    x1, x2 = np.split(x, 2, axis=-1)
    return np.concatenate([x1 * cos - x2 * sin, x1 * sin + x2 * cos], axis=-1)


hs, T = 64, 256
cos, sin = rope_cache(T, hs)
q, k = rng.normal(size=hs), rng.normal(size=hs)


def diem(m, n):                                                 # q ở vị trí m, k ở vị trí n
    return apply_rope(q[None], cos[m:m + 1], sin[m:m + 1])[0] @ apply_rope(k[None], cos[n:n + 1], sin[n:n + 1])[0]


print("== RoPE")
print(f"q.k (m=5, n=2) = {diem(5, 2):.6f} | (m=105, n=102) = {diem(105, 102):.6f} | "
      f"(m=200, n=197) = {diem(200, 197):.6f}")
lech = max(abs(diem(m, n) - diem(m + s, n + s)) for m in range(0, 40, 7) for n in range(m + 1)
           for s in (1, 17, 100) if m + s < T)
print(f"lech lon nhat khi doi ca hai vi tri cung mot khoang: {lech:.2e} -> tuong doi: {lech < 1e-9}")
qr = apply_rope(np.tile(q, (T, 1)), cos, sin)
print(f"giu do dai: {np.allclose(np.linalg.norm(qr, axis=1), np.linalg.norm(q))}")
print(f"vi tri 0 khong quay: {np.allclose(qr[0], q)}")
print(f"q.k (m=5, n=2) khac (m=5, n=4): {abs(diem(5, 2) - diem(5, 4)) > 1e-3}")


# ---------- GQA: lặp K, V như repeat_interleave(h // n_kv, dim=1) ----------
def attention(q, k, v):                                         # (h, T, hs), causal
    T_ = q.shape[1]
    s = q @ k.transpose(0, 2, 1) / np.sqrt(q.shape[-1])
    s = np.where(np.tril(np.ones((T_, T_), bool)), s, -np.inf)
    a = np.exp(s - s.max(-1, keepdims=True))
    return (a / a.sum(-1, keepdims=True)) @ v


h, n_kv, T2, hs2 = 6, 2, 5, 8
qg = rng.normal(size=(h, T2, hs2))
kg, vg = rng.normal(size=(n_kv, T2, hs2)), rng.normal(size=(n_kv, T2, hs2))
y = attention(qg, np.repeat(kg, h // n_kv, axis=0), np.repeat(vg, h // n_kv, axis=0))
y_tay = np.stack([attention(qg[i:i + 1], kg[i // (h // n_kv)][None], vg[i // (h // n_kv)][None])[0]
                  for i in range(h)])
print("\n== GQA")
print(f"head Q 0,1,2 dung cap K,V so 0; head 3,4,5 dung cap so 1: {np.allclose(y, y_tay)}")
print(f"so so trong cache moi token moi lop: MHA {2 * h * hs2}, GQA {2 * n_kv * hs2} "
      f"(giam {h // n_kv} lan)")


# ---------- MoE: cùng phép tính với lớp MoE ----------
def moe(x, Wr, experts, k):
    logits = x @ Wr.T                                           # (n, E)
    p = np.exp(logits - logits.max(-1, keepdims=True))
    p /= p.sum(-1, keepdims=True)
    idx = np.argsort(-p, axis=-1)[:, :k]                        # top-k
    w = np.take_along_axis(p, idx, axis=-1)
    if k > 1:
        w = w / w.sum(-1, keepdims=True)
    out = np.zeros_like(x)
    for e, W in enumerate(experts):
        tok, slot = np.nonzero(idx == e)
        np.add.at(out, tok, (x[tok] @ W.T) * w[tok, slot][:, None])
    E = len(experts)
    f = np.bincount(idx.ravel(), minlength=E) / idx.size
    P = p.mean(0)
    return out, idx, w, E * (f * P).sum()


print("\n== MoE")
d, E = 4, 4
experts = [np.eye(d) * (e + 1) for e in range(E)]              # expert e nhân x với (e + 1)
Wr = np.eye(E, d)                                               # router: token có chiều e lớn nhất -> expert e
x = np.eye(d)[[0, 1, 2, 3, 0, 1, 2, 3]] * 2.0                   # 8 token, mỗi expert đúng 2 token
out, idx, w, aux = moe(x, Wr, experts, k=1)
print(f"top-1 chon: {idx.ravel().tolist()} (mong doi [0, 1, 2, 3, 0, 1, 2, 3])")
mong_doi = np.array([w[i, 0] * (idx[i, 0] + 1) * x[i] for i in range(len(x))])
print(f"output = p_e · expert_e(x): {np.allclose(out, mong_doi)} | p cua token 0 = {w[0, 0]:.6f}")
print(f"aux khi chia deu = {aux:.4f}")

x_lech = np.eye(d)[[0] * 8] * 2.0                               # cả 8 token cùng muốn expert 0
_, idx_l, _, aux_l = moe(x_lech, Wr, experts, k=1)
print(f"aux khi don het vao expert 0 = {aux_l:.4f} (= E · p = {E} x {w[0, 0]:.4f})")
_, _, _, aux_tran = moe(x_lech, 10 * Wr, experts, k=1)             # router rất chắc chắn: p gần 1
print(f"router chac chan hon (Wr x 10): aux = {aux_tran:.4f} (tran = E = {E})")

x2 = rng.normal(size=(1000, d))
_, idx2, w2, aux2 = moe(x2, rng.normal(size=(E, d)) * 0.01, experts, k=2)
print(f"top-2: moi token 2 expert khac nhau: {bool(np.all(idx2[:, 0] != idx2[:, 1]))} | "
      f"tong trong so = 1: {np.allclose(w2.sum(-1), 1)} | aux router gan deu = {aux2:.4f}")
```

Chạy: `python test_np.py`. Kết quả (đã chạy thật, NumPy 2.x, seed 0):

```bash
== RoPE
q.k (m=5, n=2) = -10.512923 | (m=105, n=102) = -10.512923 | (m=200, n=197) = -10.512923
lech lon nhat khi doi ca hai vi tri cung mot khoang: 2.13e-14 -> tuong doi: True
giu do dai: True
vi tri 0 khong quay: True
q.k (m=5, n=2) khac (m=5, n=4): True

== GQA
head Q 0,1,2 dung cap K,V so 0; head 3,4,5 dung cap so 1: True
so so trong cache moi token moi lop: MHA 96, GQA 32 (giam 3 lan)

== MoE
top-1 chon: [0, 1, 2, 3, 0, 1, 2, 3] (mong doi [0, 1, 2, 3, 0, 1, 2, 3])
output = p_e · expert_e(x): True | p cua token 0 = 0.711235
aux khi chia deu = 1.0000
aux khi don het vao expert 0 = 2.8449 (= E · p = 4 x 0.7112)
router chac chan hon (Wr x 10): aux = 4.0000 (tran = E = 4)
top-2: moi token 2 expert khac nhau: True | tong trong so = 1: True | aux router gan deu = 1.0000
```

Đọc kết quả:

- Ba cặp vị trí (5, 2), (105, 102), (200, 197) cùng khoảng cách 3 nên cùng điểm −10,512923. Sai lệch 2e-14 là sai số làm tròn của float64. Đổi khoảng cách (5, 4) thì điểm đổi. Đây là lý do RoPE không cần bảng `pos_emb`: vị trí đi vào qua góc quay, không qua tham số.
- `pos_emb` học được cộng vào x, nên không có tính chất này: q·k chứa cả vị trí tuyệt đối.
- MoE: tính tay p của token 0 = e² / (e² + 3) = 7,389 / 10,389 = 0,7112, khớp. Khi dồn hết vào expert 0, f = (1, 0, 0, 0) và P₀ = 0,7112, nên aux = 4 × 1 × 0,7112 = 2,8449. Gradient của aux đi qua P (xác suất, khả vi), không qua f (đếm, không khả vi), nên nó đẩy router giảm xác suất cho expert đang quá tải.

Tự kiểm tra:

- Sửa `apply_rope` thành `x1 * cos + x2 * sin` (sai dấu) rồi chạy lại. Dòng `giu do dai` và `tuong doi` phải thành `False`. Xong thì sửa lại.
- Giải thích được vì sao aux bằng đúng 1 khi chia đều: f\_i = 1/E và P\_i = 1/E, nên E · E · (1/E · 1/E) = 1.

### Bước 4 — train\_modern.py: train.py sửa 6 chỗ

Mục tiêu: cùng vòng train, cùng lịch lr (warmup 200 rồi cosine về `min_lr` 1e-4), cùng file log của Lab 5. Chỉ đổi model và thêm cờ dòng lệnh.

Chép `train.py` thành `train_modern.py` (`copy train.py train_modern.py` trên PowerShell, `cp` trên Mac), đổi dòng chú thích đầu file, rồi sửa đúng 6 chỗ dưới đây. Mọi dòng khác giữ nguyên.

1. Dòng import model:

```python
# cũ
from model import GPT, GPTConfig
# mới: đặt bí danh GPT, GPTConfig để phần còn lại của file không phải sửa
from model_modern import GPTModern as GPT, ModernConfig as GPTConfig
```

2. Thêm 7 cờ ngay sau dòng `ap.add_argument("--device", default="auto")`:

```python
ap.add_argument("--norm", default="layer", choices=["layer", "rms"])
ap.add_argument("--mlp", default="gelu", choices=["gelu", "swiglu"])
ap.add_argument("--pos", default="learned", choices=["learned", "rope"])
ap.add_argument("--n_kv_head", type=int, default=0)       # 0 = bằng n_head
ap.add_argument("--n_expert", type=int, default=0)        # 0 = không MoE
ap.add_argument("--moe_top_k", type=int, default=1)
ap.add_argument("--aux_coef", type=float, default=0.01)
```

3. Truyền cờ vào config:

```python
cfg = GPTConfig(vocab_size=meta["vocab_size"], block_size=args.block_size, n_layer=args.n_layer,
                n_head=args.n_head, n_embd=args.n_embd, dropout=args.dropout,
                norm=args.norm, mlp=args.mlp, pos=args.pos, n_kv_head=args.n_kv_head,
                n_expert=args.n_expert, moe_top_k=args.moe_top_k, aux_coef=args.aux_coef)
```

4. Ngay sau lệnh `print(f"thiet bi: ...")`, in thêm số tham số active và cấu hình:

```python
print(f"tham so active moi token: {model.n_active():,} | {cfg}")
```

5. Thêm cột `aux` vào dòng tiêu đề của log:

```python
w_log.writerow(["iter", "train_loss", "val_loss", "lr", "tok_per_s", "vram_gb", "aux"])
```

6. Thêm giá trị aux vào cuối mỗi dòng log (dòng `w_log.writerow([it, ...` trong khối đánh giá):

```python
        w_log.writerow([it, f"{losses['train']:.4f}", f"{losses['val']:.4f}", f"{get_lr(it):.2e}",
                        f"{tok_s:.0f}", f"{vram:.2f}", f"{float(model.last_aux):.4f}"])
```

Cột `aux` là aux loss của batch cuối mà `estimate_loss` đã chạy, trung bình trên các lớp. Model không có MoE thì cột này luôn là 0. `check_log.py` đọc cột theo tên, nên cột thêm không làm nó hỏng. Checkpoint vẫn lưu `asdict(cfg)`, giờ có thêm các cờ mới, nên Lab 8b nạp lại bằng `ModernConfig(**ck["cfg"])`.

File sửa xong đã qua `python -m py_compile` trong môi trường soạn bài. So với `train.py`, `diff` (hoặc `fc` trên Windows) chỉ được báo 7 khối: dòng chú thích đầu file và 6 chỗ trên.

Chạy thử ngắn trên PC với biến thể nhiều cờ nhất (dòng 7), để mọi mảnh cùng chạy một lần:

```bash
python train_modern.py --out out_modern/thu --max_iters 200 --norm rms --mlp swiglu --pos rope --n_kv_head 2 --n_expert 4 --moe_top_k 2
```

Kết quả kỳ vọng. Số tham số, loss bước 0 và lr là số đúng; phần còn lại là ước lượng:

```bash
thiet bi: cuda | so tham so: 33,833,088 | train ... token, val ... token
tham so active moi token: 19,677,312 | ModernConfig(vocab_size=8192, block_size=256, ..., n_expert=4, moe_top_k=2, ...)
it     0 | train 9.0x | val 9.0x | lr 5.00e-06 | 0.0k tok/s | vram ... GB
it   100 | ... | lr 5.05e-04 | ___k tok/s | vram ___ GB
it   200 | ... | lr 1.00e-04 | ...
```

- Hai số đầu phải bằng dòng `7_moe_k2` của Bước 2. Lệch thì so từng cờ với bảng "Tính tay".
- Loss bước 0 gần ln V (9,01 với 8192). Cột `aux` ở bước 0 gần 1,0: router khởi tạo std 0,02 nên gần như chia đều.
- lr bước 100 là 1e-3 × 101/200 = 5,05e-04 (còn trong warmup). Với `--max_iters 200`, bước 200 đã là `min_lr`.
- Tok/s của bản MoE thấp hơn hẳn tỉ lệ FLOPs (125,1 so với 90,4 MFLOP/token) vì vòng lặp expert chạy nhiều kernel nhỏ. Ước lượng 1–3 phút cho 200 bước, của bạn sẽ khác.

Tự kiểm tra:

- `python check_log.py out_modern/thu/train_log.csv` chạy được, không báo thiếu cột. Dòng cuối có thể là `CHUA DAT` vì 200 bước chưa đưa val xuống 4,5; hai dòng đầu (không NaN, trung bình trượt không tăng) phải đạt.
- Cột `aux` ở các dòng sau vẫn trong khoảng 1,0–1,2. Lớn dần về phía 4 là router đang dồn token vào một expert (xem bảng Nếu bị kẹt).
- Xóa thư mục `out_modern/thu` trước Bước 5 cho gọn.

### Bước 5 — Train 7 biến thể, so val loss

Mục tiêu: bảy `train_log.csv` đủ 2000 bước, rồi một bảng `out_modern/variants.csv` để đọc tác dụng của từng mảnh.

Ngân sách: mỗi biến thể thấy D = 2000 × 64 × 256 = 32.768.000 token, bằng nửa Lab 6, khoảng 2,2 lượt qua 14,8 triệu token train (ước lượng của Lab 5). Cùng lr 1e-3, cùng seed 1337, cùng thứ tự batch (`train.py` dùng `np.random.default_rng(1337)`), nên hai biến thể chỉ khác ở kiến trúc. Giống Lab 6, so cùng số token chứ không cùng compute: dòng 7 tốn FLOPs gấp 1,5 lần dòng 5, nhớ điều này khi đọc bảng.

Viết `run_variants.py`. Cấu trúc giống `scaling_run.py` của Lab 6: tạo dòng lệnh, chạy lần lượt, bỏ qua biến thể đã đủ bước, rồi gom log.

```python
# run_variants.py — train 7 biến thể bằng train_modern.py, cùng số token, rồi ghi out_modern/variants.csv
# python run_variants.py               # PC: 7 lần train, mỗi lần 2000 × 64 × 256 token
# python run_variants.py --preset mac  # Mac: Shakespeare, 1000 × 12 × 64 ký tự
# python run_variants.py --dry         # chỉ in lệnh và ước lượng thời gian
# python run_variants.py --collect     # không train, chỉ gom các train_log.csv đã có
import argparse
import csv
import os
import subprocess
import sys
import time
from variants import VARIANTS, PRESETS, cau_hinh, vocab_size, n_params, flops_per_token

ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="pc", choices=list(PRESETS))
ap.add_argument("--root", default=None)
ap.add_argument("--dry", action="store_true")
ap.add_argument("--collect", action="store_true")
ap.add_argument("--only", default=None, help="chỉ chạy một biến thể, ví dụ --only 4_rope")
args = ap.parse_args()

P = PRESETS[args.preset]
root = args.root or ("out_modern" if args.preset == "pc" else "out_modern_mac")
L, h, d, T, B, iters = P["n_layer"], P["n_head"], P["n_embd"], P["block_size"], P["batch_size"], P["max_iters"]
V = vocab_size(P["data"])
D = iters * B * T
os.makedirs(root, exist_ok=True)
print(f"preset {args.preset}: V = {V}, D = {D:,} token mỗi biến thể")


def lenh(name, c):
    cmd = [sys.executable, "train_modern.py", "--data", P["data"], "--out", os.path.join(root, name),
           "--n_layer", str(L), "--n_head", str(h), "--n_embd", str(d), "--block_size", str(T),
           "--batch_size", str(B), "--max_iters", str(iters), "--warmup", str(P["warmup"]),
           "--dropout", str(P["dropout"]), "--eval_iters", str(P["eval_iters"]), "--lr", str(P["lr"])]
    for k in ["norm", "mlp", "pos", "n_kv_head", "n_expert", "moe_top_k"]:
        cmd += [f"--{k}", str(c[k])]
    return cmd


def da_xong(log):
    if not os.path.exists(log):
        return False
    rows = list(csv.DictReader(open(log)))
    return bool(rows) and int(rows[-1]["iter"]) == iters


for i, (name, _) in enumerate(VARIANTS):
    if args.only and name != args.only:
        continue
    c = cau_hinh(i)
    N, _, act, _ = n_params(V, T, L, d, h, **c)
    f_tok = flops_per_token(act, L, T, d)
    uoc = " / ".join(f"{f_tok * D / (tf * 1e12) / 60:.1f}" for tf in (5, 10, 20))
    print(f"== {name}: N = {N:,}, active = {act:,}, ước lượng {uoc} phút ở 5 / 10 / 20 TFLOPS")
    cmd = lenh(name, c)
    log = os.path.join(root, name, "train_log.csv")
    if args.dry:
        print("   " + " ".join(cmd[1:]))
        continue
    if args.collect or da_xong(log):
        print("   bỏ qua train: đã có", log)
        continue
    t0 = time.time()
    subprocess.run(cmd, check=True)
    with open(os.path.join(root, name, "minutes.txt"), "w") as f:
        f.write(f"{(time.time() - t0) / 60:.2f}\n")

if args.dry:
    raise SystemExit(0)

rows_out = []
for i, (name, _) in enumerate(VARIANTS):
    log = os.path.join(root, name, "train_log.csv")
    if not os.path.exists(log):
        print("thiếu", log)
        continue
    rows = list(csv.DictReader(open(log)))
    c = cau_hinh(i)
    N, _, act, _ = n_params(V, T, L, d, h, **c)
    tok_s = [float(r["tok_per_s"]) for r in rows if float(r["tok_per_s"]) > 0]
    mt = os.path.join(root, name, "minutes.txt")
    rows_out.append({"name": name, "N": N, "N_active": act, "iter": int(rows[-1]["iter"]),
                     "final_val": float(rows[-1]["val_loss"]),
                     "best_val": min(float(r["val_loss"]) for r in rows),
                     "aux": float(rows[-1].get("aux") or 0),
                     "tok_per_s": round(sum(tok_s) / len(tok_s)) if tok_s else 0,
                     "vram_gb": max(float(r["vram_gb"]) for r in rows),
                     "minutes": open(mt).read().strip() if os.path.exists(mt) else ""})
if rows_out:
    with open(os.path.join(root, "variants.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)
    print("da ghi", os.path.join(root, "variants.csv"), f"({len(rows_out)} dong)")
    base = rows_out[0]["final_val"]
    for r in rows_out:
        print(f"{r['name']:9s} N {r['N']:>11,} active {r['N_active']:>11,} val {r['final_val']:.4f} "
              f"({r['final_val'] - base:+.4f} so voi dong 1) aux {r['aux']:.3f} "
              f"{r['tok_per_s'] / 1000:.0f}k tok/s {r['minutes']} phut")
```

Chạy trước: `python run_variants.py --dry`. Kết quả với V = 8192 (đã chạy thật; mỗi dòng `==` còn kèm một dòng lệnh `train_modern.py`):

```bash
preset pc: V = 8192, D = 32,768,000 token mỗi biến thể
== 1_base: N = 13,884,672, active = 13,884,672, ước lượng 9.9 / 4.9 / 2.5 phút ở 5 / 10 / 20 TFLOPS
== 2_rms: N = 13,879,680, active = 13,879,680, ước lượng 9.9 / 4.9 / 2.5 phút ở 5 / 10 / 20 TFLOPS
== 3_swiglu: N = 13,868,160, active = 13,868,160, ước lượng 9.9 / 4.9 / 2.5 phút ở 5 / 10 / 20 TFLOPS
== 4_rope: N = 13,769,856, active = 13,769,856, ước lượng 9.8 / 4.9 / 2.4 phút ở 5 / 10 / 20 TFLOPS
== 5_gqa: N = 12,590,208, active = 12,590,208, ước lượng 9.0 / 4.5 / 2.3 phút ở 5 / 10 / 20 TFLOPS
== 6_moe_k1: N = 33,833,088, active = 12,599,424, ước lượng 9.0 / 4.5 / 2.3 phút ở 5 / 10 / 20 TFLOPS
== 7_moe_k2: N = 33,833,088, active = 19,677,312, ước lượng 13.7 / 6.8 / 3.4 phút ở 5 / 10 / 20 TFLOPS
```

Dòng `1_base` bằng đúng nửa số 19,7 / 9,9 / 4,9 phút của Lab 5, vì đây là cùng model với nửa số bước. Cả bảy cộng lại 71 / 36 / 18 phút, chưa tính đánh giá (thêm khoảng 1/3). Hai dòng MoE thường chậm hơn số ước vì vòng lặp expert. Ước lượng cả bảy mất 30–120 phút, của bạn sẽ khác.

Chạy biến thể đầu riêng để kiểm: `python run_variants.py --only 1_base`. Val cuối của nó là mốc cho mọi dòng sau. Sau đó chạy cả bảy: `python run_variants.py`; dòng đã xong được bỏ qua.

Kết quả kỳ vọng: script in `da ghi out_modern/variants.csv (7 dong)` rồi bảy dòng tóm tắt, mỗi dòng có val cuối và chênh lệch so với dòng 1. Phần gom CSV đã chạy thật trên log giả: đủ 7 dòng, cột N và N active khớp Bước 2, `check_log.py` đọc được log có cột `aux`. Bài không đưa số loss vì môi trường soạn không có GPU. Chép số của bạn vào bảng này (cũng là bảng trong README):

| Biến thể | Bật thêm | N tổng | N active | Val cuối | Chênh so với dòng trước | Aux cuối | Tok/s | Phút |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1\_base | (Lab 5) | 13.884.672 | 13.884.672 | \_\_\_ | — | 0 | \_\_\_ | \_\_\_ |
| 2\_rms | RMSNorm | 13.879.680 | 13.879.680 | \_\_\_ | \_\_\_ | 0 | \_\_\_ | \_\_\_ |
| 3\_swiglu | SwiGLU | 13.868.160 | 13.868.160 | \_\_\_ | \_\_\_ | 0 | \_\_\_ | \_\_\_ |
| 4\_rope | RoPE | 13.769.856 | 13.769.856 | \_\_\_ | \_\_\_ | 0 | \_\_\_ | \_\_\_ |
| 5\_gqa | GQA 6 → 2 | 12.590.208 | 12.590.208 | \_\_\_ | \_\_\_ | 0 | \_\_\_ | \_\_\_ |
| 6\_moe\_k1 | MoE 4 expert, top-1 | 33.833.088 | 12.599.424 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 7\_moe\_k2 | top-2 | 33.833.088 | 19.677.312 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Hướng nên thấy (ước lượng, không phải số đo):

- Val cuối dòng 1 cao hơn val cuối Lab 5 một chút vì chỉ train nửa số token; ước lượng 4,0–4,6.
- Dòng 2–5 chênh nhau nhỏ, cỡ vài phần trăm của loss trở xuống. Với 14 triệu tham số và một seed, chênh lệch cỡ 0,01–0,02 có thể chỉ là nhiễu. SwiGLU và RoPE thường giúp một ít; GQA thường làm loss nhích lên một ít vì bớt 8,6% tham số, đổi lại cache nhỏ hơn.
- Dòng 6 có FLOPs như dòng 5 nhưng nhiều tham số hơn, nên thường có val thấp hơn dòng 5. Tok/s thì thường thấp hơn, vì cách cài đặt dễ đọc này chạy nhiều kernel nhỏ.
- Aux cuối của dòng 6 và 7 gần 1 (ước lượng 1,0–1,1): router chia tải tương đối đều.
- Nếu một dòng đi ngược hướng trên, ghi vào README. Đó là một kết quả, không phải bài sai, miễn là `check_log.py` cho thấy lần chạy ổn định.

Tự kiểm tra:

- `python check_log.py out_modern/<tên>/train_log.csv` cho cả bảy: hai dòng đầu (không NaN, trung bình trượt không tăng quá 0,1) đạt. Dòng cuối có thể là `CHUA DAT` nếu val cuối trên 4,5 do nửa số token; ghi lại, không phải lỗi.
- Muốn biết một chênh lệch có phải nhiễu không: sửa `torch.manual_seed(1337)` và `default_rng(1337)` trong `train_modern.py` thành 1338, chạy lại `1_base` vào thư mục khác (`--out out_modern/1_base_seed2`). Hai val cuối của `1_base` lệch nhau bao nhiêu thì đó là cỡ nhiễu. Chênh lệch nhỏ hơn cỡ đó thì chưa kết luận được.
- `variants.csv` có 7 dòng, cột `iter` đều là 2000.

### Bước 6 — Bản nhỏ trên Mac

Mục tiêu: lặp lại cả bảy biến thể trên MacBook Air M3 với tiny Shakespeare mức ký tự, cho ai chưa có PC hoặc muốn thử trước.

Preset `mac` trong `variants.py` lấy baby GPT của Lab 5 Bước 3 (L = 4, h = 4, d = 128, T = 64, B = 12, dropout 0) và train 1000 bước thay vì 2000. Mỗi biến thể thấy 1000 × 12 × 64 = 768.000 ký tự, khoảng 0,77 lượt qua 1.003.854 ký tự train. GQA dùng 2 cặp K, V cho 4 head.

```bash
python count_modern.py --preset mac
python test_np.py
python run_variants.py --preset mac
```

Kết quả của lệnh đầu (đã chạy thật, V = 65):

```bash
preset mac: V = 65, T = 64, L = 4, d = 128, h = 4
bien the       N tong   khong emb      active MFLOP/tok
1_base        808,320     791,808     808,320       5.2
2_rms         807,168     790,656     807,168       5.2
3_swiglu      870,144     853,632     870,144       5.6
4_rope        861,952     853,632     861,952       5.6
5_gqa         796,416     788,096     796,416       5.2
6_moe_k1    2,567,936   2,559,616     798,464       5.2
7_moe_k2    2,567,936   2,559,616   1,388,288       8.7
```

`1_base` đúng là baby GPT 808.320 tham số của Lab 5. Khác bản PC ở dòng 3: 8/3 × 128 = 341,3 làm tròn lên bội số 64 thành 384. SwiGLU giờ có 3 × 128 × 384 = 147.456 tham số mỗi lớp, nhiều hơn FFN GELU (131.712), nên N tăng 62.976. Muốn so sát hơn thì đặt `mult=32` (hidden 352), nhưng phải sửa cả `variants.py` và `ModernConfig` cho khớp.

Với `--dry`, script ước lượng `0.0` phút: FLOPs quá nhỏ nên thời gian do chi phí gọi kernel quyết định, giống bản Mac của Lab 6. Ước lượng từ Lab 5 (2000 bước mất 2–5 phút trên M3): mỗi biến thể 1–3 phút, hai biến thể MoE lâu hơn, cả bảy 10–30 phút. Của bạn sẽ khác.

Kết quả kỳ vọng: loss bước 0 của cả bảy gần ln 65 = 4,17. Val cuối ước lượng 2,0–2,4, cao hơn 1,88 của nanoGPT vì chỉ train 1000 bước. Điền `out_modern_mac/variants.csv` vào bảng cùng dạng Bước 5. Với model nhỏ và ít bước, chênh lệch giữa các dòng dễ bị nhiễu che mất.

Tự kiểm tra:

- `out_modern_mac/` có 7 thư mục con, mỗi `train_log.csv` có 11 dòng số (bước 0, 100, …, 1000).
- Máy nóng làm lần sau chậm hơn lần trước thì chạy từng biến thể bằng `--only`, nghỉ giữa các lần. Cột phút không dùng để so val.

### Bước 7 — README

Mục tiêu: người hướng dẫn đọc README là thấy đủ bảy lần chạy và cách bạn đọc từng chênh lệch. Mỗi ô `___` là số của bạn.

```markdown
# Tuần 12 — Lab 8a: GPT hiện đại

## Máy và dữ liệu
- Máy: ___ (RTX 5060 8 GB / MacBook Air M3), torch ___
- Dữ liệu: data/viwiki từ Lab 5, vocab_size = ___, eot = ___
- Mỗi biến thể: 2000 bước × 64 × 256 = 32.768.000 token, lr 1e-3 → 1e-4, seed 1337

## Kiểm tra trước khi train
- count_modern.py: 7 dòng OK? ___
- test_np.py: RoPE tương đối ___, GQA ___, MoE route ___, aux chia đều = ___

## Bảy biến thể (out_modern/variants.csv)
| Biến thể | N tổng | N active | Val cuối | Chênh so với dòng trước | Aux | Tok/s | Phút |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1_base | 13.884.672 | 13.884.672 | ___ | — | 0 | ___ | ___ |
| 2_rms | 13.879.680 | 13.879.680 | ___ | ___ | 0 | ___ | ___ |
| 3_swiglu | 13.868.160 | 13.868.160 | ___ | ___ | 0 | ___ | ___ |
| 4_rope | 13.769.856 | 13.769.856 | ___ | ___ | 0 | ___ | ___ |
| 5_gqa | 12.590.208 | 12.590.208 | ___ | ___ | 0 | ___ | ___ |
| 6_moe_k1 | 33.833.088 | 12.599.424 | ___ | ___ | ___ | ___ | ___ |
| 7_moe_k2 | 33.833.088 | 19.677.312 | ___ | ___ | ___ | ___ | ___ |

Cỡ nhiễu (1_base, seed 1337 so với seed 1338): ___

## Trả lời
1. Mảnh nào giúp val nhiều nhất? Chênh lệch đó lớn hơn cỡ nhiễu không? ___
2. GQA làm val đổi ___; đổi lại KV cache nhỏ đi ___ lần (Lab 8b).
3. 6_moe_k1 so với 5_gqa: cùng FLOPs, val ___, tok/s ___. Vì sao tok/s không bằng? ___
4. 7_moe_k2 có đáng 1,5 lần FLOPs không? ___

## Bản Mac (out_modern_mac/variants.csv)
(dán bảng nếu có làm)
```

Tự kiểm tra:

- Không còn ô `___`. Ô không đo được thì ghi lý do.
- `git status` có `out_modern/variants.csv` và bảy `train_log.csv`, không có `ckpt.pt`.

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `ImportError: cannot import name 'FeedForward' from 'model'` | `model.py` không phải bản Lab 5 | Chép lại `model.py` từ week11 (hoặc week10), không sửa |
| `count_modern.py` in `LECH` ở dòng 1 | `model.py` khác Lab 5, thường là `bias` của `qkv` | Chép lại `model.py`; dòng 1 phải ra 13.884.672 với V = 8192 |
| `LECH` chỉ ở dòng 3 | Để `bias=True` cho một trong ba ma trận SwiGLU, hoặc đổi `mult` ở một file mà không đổi file kia | Giữ `bias=False` và cùng `mult=64` trong `variants.py` và `ModernConfig` |
| `LECH` ở cột active của dòng 6–7 | `n_active()` trừ sai số expert | So với công thức: trừ L × (E − k) × tham số một expert |
| `RuntimeError: Expected query, key, and value to have the same dtype` | Thiếu dòng ép `cos`, `sin` về kiểu của `x` trong `apply_rope` | Giữ `cos, sin = cos.to(x.dtype), sin.to(x.dtype)` |
| `AssertionError: n_head phải chia hết cho n_kv_head` | Ví dụ `--n_kv_head 4` với 6 head | Chọn 1, 2, 3 hoặc 6 (PC); 1, 2, 4 (Mac) |
| `test_np.py` in `tuong doi: False` | Sửa nhầm dấu trong `apply_rope`, hoặc chỉ quay q mà quên quay k | Chép lại hai hàm RoPE; nhớ sửa cả `model_modern.py` |
| Val loss của biến thể RoPE (dòng 4) không thấp hơn, thậm chí cao hơn dòng 3 dùng pos\_emb học được; loss bước 0 vẫn gần ln V nên không báo trước | Phép quay sai (sai dấu, hoặc q và k ghép cặp khác nhau) nên mất tính tương đối, hoặc `rope_base` quá nhỏ | Chạy lại `test_np.py`; giữ `rope_base = 10000` |
| Cột `aux` tăng dần về phía 4, val của MoE kém hơn dòng 5 | Router dồn token vào một expert ("expert collapse") | Kiểm `loss + aux_coef * aux` chỉ có khi `self.training`; thử `--aux_coef 0.05` và ghi vào README |
| Cột `aux` luôn là 0 ở dòng 6–7 | Quên truyền `--n_expert` sang `train_modern.py` | So lệnh với dòng `--dry` in ra; dòng `tham so active` phải in N active nhỏ hơn N tổng |
| MoE chậm hơn dòng 5 hai, ba lần | Vòng lặp qua từng expert với số token khác nhau mỗi bước | Không phải lỗi của lab. Ghi tok/s vào README; thư viện MoE thật gom token theo expert để nhân một lần |
| `CUDA out of memory` ở dòng 6–7 | Hiếm, vì 16N ≈ 0,54 GB; thường do tiến trình khác giữ VRAM | `nvidia-smi`, dừng tiến trình cũ; vẫn OOM thì giảm `batch_size` trong preset và ghi lại |
| `TypeError: ... unexpected keyword argument 'norm'` khi nạp checkpoint | Nạp checkpoint của Lab 8a bằng `GPTConfig` của `model.py` (ví dụ chạy `sample.py` của Lab 5); chiều ngược lại thì được | Dùng `ModernConfig(**ck["cfg"])` và `GPTModern` |
| Máy tắt giữa chừng | — | Chạy lại `python run_variants.py`: biến thể đủ 2000 bước được bỏ qua |

### Tiêu chí đạt

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Môi trường | `meta.json` in `vocab_size`, `eot` của `Lab4Tok`; `check_log.py` của Lab 6 vẫn `DAT` | — |
| 1 | `model_modern.py` | Qua `py_compile`; cờ mặc định giống `model.py` | Đã qua `py_compile`; chưa chạy torch trong môi trường soạn |
| 2 | Đếm tham số | Bảy dòng `OK`; dòng 1 = 13.884.672 (V = 8192); tính tay được 2 chênh lệch bất kỳ | Phần công thức đã chạy: 7 số ở Bước 2 |
| 3 | Kiểm numpy | Mọi dòng `True`; aux chia đều = 1,0000, dồn một chỗ = 2,8449 | Đã chạy thật, khớp |
| 4 | `train_modern.py` | Chạy thử 200 bước: in 33.833.088 và 19.677.312; loss bước 0 gần ln V; aux bước 0 gần 1 | Đã qua `py_compile`; chưa chạy trên GPU |
| 5 | Bảy biến thể | `variants.csv` 7 dòng; mỗi log không NaN, trung bình trượt không tăng quá 0,1; có cỡ nhiễu từ seed thứ hai | Gom CSV chạy đúng trên log giả |
| 6 | Mac (nếu làm) | 7 log × 11 điểm; loss bước 0 gần 4,17 | Bảng N đã chạy |
| 7 | README | Không còn `___`; trả lời đủ 4 câu, có câu nhắc tới cỡ nhiễu | — |

### Kết quả kỳ vọng

Các số có chữ "ước lượng" chưa được đo; của bạn sẽ khác.

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| N tổng 7 biến thể (V = 8192) | 13.884.672 / 13.879.680 / 13.868.160 / 13.769.856 / 12.590.208 / 33.833.088 / 33.833.088 | Công thức, đã chạy |
| N active dòng 6 / 7 | 12.599.424 / 19.677.312 | Công thức, đã chạy |
| MFLOP/token dòng 1 / 5 / 6 / 7 | 90,4 / 82,6 / 82,7 / 125,1 | 6N\_active + 12LTd |
| D mỗi biến thể | 32.768.000 token | 2000 × 64 × 256 |
| Thời gian cả bảy | ước lượng 30–120 phút | 71 / 36 / 18 phút ở 5 / 10 / 20 TFLOPS + eval + MoE chậm |
| Val cuối `1_base` | ước lượng 4,0–4,6 | Lab 5 với nửa số token |
| Chênh lệch dòng 2–5 | ước lượng nhỏ, cỡ 0,01–0,05 mỗi dòng, có thể nằm trong nhiễu | Một seed, model 14 triệu tham số |
| Dòng 6 so với dòng 5 | ước lượng: val thấp hơn, tok/s thấp hơn | Cùng FLOPs, gấp 2,7 lần tham số; vòng lặp expert |
| Aux cuối dòng 6–7 | ước lượng 1,0–1,1 | 1 khi chia đều (Bước 3) |
| Kiểm numpy | Mọi dòng `True`; −10,512923 cho cả ba cặp vị trí; aux 1,0000 / 2,8449 / 4,0000 | Đã chạy thật |

## Lab 8b — KV cache và sampling

Hàm `generate` của Lab 5 chạy lại cả chuỗi mỗi khi sinh một token. Lab này thêm KV cache: mỗi lớp giữ lại K và V của các token đã qua, nên mỗi bước chỉ còn đưa 1 token mới vào model. Sau đó kiểm bản cache cho đúng logits như bản không cache, đo tốc độ, tính bộ nhớ cache, thêm top-p, và (tùy chọn) thử lượng tử hoá trọng số int8. Có chín bước: (0) môi trường và checkpoint, (1) `generate_cached` và bản numpy, (2) `check_cache.py`, (3) công thức bộ nhớ, (4) đo tok/s, (5) top-p, (6) int8 (tùy chọn), (7) bản Mac, (8) README.

Mục tiêu số: logits có cache và không cache lệch nhau dưới 1e-4 cho cả bảy biến thể của Lab 8a. Một bảng tok/s ở độ dài 64 và 256 do máy bạn đo. Bộ nhớ cache của model Lab 5 là 2,25 MiB cho 256 token ở bf16, còn 0,75 MiB với GQA 2 cặp K, V.

Lab làm tiếp trong `ai-roadmap/week12/` của Lab 8a, dùng `model_modern.py`, `variants.py` và các checkpoint `out_modern/<tên>/ckpt.pt`. Chưa làm Lab 8a vẫn làm được: mọi script chạy được với model khởi tạo ngẫu nhiên, và checkpoint của Lab 5 (`../week10/out/ckpt.pt`) nạp được bằng `GPTModern` vì tên tham số trùng khi để cờ mặc định.

Về các con số: phép so cache bằng numpy, công thức bộ nhớ, bộ lọc top-p và lượng tử hoá int8 trên ma trận giả đã chạy thật. Code torch đã qua `py_compile` và đối chiếu API, nhưng chưa chạy trong môi trường soạn bài. Mọi số tok/s và loss là của bạn; bài để ô `___`.

Thêm các file sau vào cây thư mục của Lab 8a:

```
ai-roadmap/week12/
├── model_modern.py      # bước 1 thêm generate_cached; bước 5 thêm top-p vào chon_token
├── kv_np.py             # bước 1 — GPT numpy thu nhỏ: cache, top-p, đếm lượt (không cần torch)
├── check_cache.py       # bước 2 — logits có/không cache, 7 biến thể
├── kv_mem.py            # bước 3 — công thức bộ nhớ (không cần torch)
├── bench_gen.py         # bước 4 — tok/s ở độ dài 64 và 256, ghi bench_gen.csv
├── sample_topp.py       # bước 5 — sinh văn với top-k, top-p, ghi samples_topp.txt
├── quant_np.py          # bước 6 — int8 trên ma trận giả (không cần torch)
├── quant_int8.py        # bước 6 — int8 trên checkpoint thật, đo val loss
└── README.md            # bước 8 — thêm mục Lab 8b
```

### Bước 0 — Môi trường và checkpoint

Mục tiêu: biết mình sẽ dùng checkpoint nào để đo, và kiểm nó nạp được.

Không cài thêm gì. Chọn một checkpoint cho Bước 4–6, ưu tiên theo thứ tự: `out_modern/4_rope/ckpt.pt` (MHA, có RoPE), `out_modern/5_gqa/ckpt.pt` (để so cache nhỏ hơn), rồi `../week10/out/ckpt.pt` của Lab 5. Kiểm nạp:

```bash
python -c "import torch; from model_modern import GPTModern, ModernConfig; ck = torch.load('out_modern/4_rope/ckpt.pt', map_location='cpu'); m = GPTModern(ModernConfig(**ck['cfg'])); m.load_state_dict(ck['model']); print(ck['iter'], round(ck['best_val'], 4), m.cfg.pos, m.cfg.n_kv_head)"
```

Kết quả kỳ vọng: một dòng gồm bước của checkpoint tốt nhất, val tốt nhất của bạn, `rope` và `0`. Với checkpoint của Lab 5, dòng cuối in `learned 0`: `ck['cfg']` chỉ có sáu trường của `GPTConfig`, các cờ còn lại lấy giá trị mặc định.

Tự kiểm tra:

- `load_state_dict` không báo `Missing key(s)` hay `Unexpected key(s)`. Nếu báo, bạn đang nạp checkpoint của biến thể này vào cấu hình của biến thể khác.

### Bước 1 — generate\_cached: lưu K, V theo từng lớp

Mục tiêu: thêm hàm sinh có cache vào `GPTModern`, rồi thấy bằng numpy rằng nó cho đúng logits như bản không cache.

Ý tưởng: vì causal mask, K và V của token ở vị trí t chỉ phụ thuộc các token 0..t. Sinh thêm token mới không làm chúng đổi. Vậy mỗi lớp chỉ cần tính q, k, v cho token mới, nối k, v vào phần đã lưu, rồi cho q mới nhìn toàn bộ phần đã lưu.

Phần đọc và ghi cache đã nằm sẵn trong `model_modern.py` từ Lab 8a, chỉ chưa ai gọi:

- `Attention.forward(x, cos, sin, cache)`: nếu `cache` là một dict, nối `cache["k"]`, `cache["v"]` cũ với k, v mới theo chiều thời gian (`dim=2`) rồi ghi lại. K được lưu sau khi quay RoPE, nên token cũ không phải quay lại. K, V được lưu trước khi lặp head cho GQA, nên cache chỉ có `n_kv` head.
- `causal = S == T`: lần đầu (prefill) S = T, dùng mask tam giác. Các lần sau T = 1 và S > 1, token mới được nhìn mọi token đã lưu nên không cần mask, và phải truyền `is_causal=False` (Bước 1 của Lab 8a đã giải thích vì sao).
- `GPTModern.forward(idx, caches=..., pos0=...)`: `caches` là danh sách L dict, mỗi lớp một cái. `pos0` là vị trí của token đầu tiên trong `idx`, dùng để lấy đúng hàng của `pos_emb` hoặc đúng góc RoPE.

Thêm phương thức sau vào cuối lớp `GPTModern`, ngay dưới `generate`:

```python
    @torch.no_grad()
    def generate_cached(self, idx, max_new_tokens, temperature=1.0, top_k=None, top_p=None):
        """Có KV cache: chạy prompt một lần, sau đó mỗi bước chỉ đưa vào 1 token mới."""
        assert idx.size(1) + max_new_tokens - 1 <= self.cfg.block_size, "bản này không trượt cửa sổ"
        caches = [dict() for _ in self.blocks]
        logits, _ = self(idx, caches=caches, pos0=0)              # prefill
        for i in range(max_new_tokens):
            nxt = chon_token(logits[:, -1, :], temperature, top_k, top_p)
            idx = torch.cat((idx, nxt), dim=1)
            if i < max_new_tokens - 1:
                logits, _ = self(nxt, caches=caches, pos0=idx.size(1) - 1)   # decode
        self.last_caches = caches
        return idx
```

Hai điều khác với `generate`:

- Không cắt `idx[:, -block_size:]`. Khi chuỗi dài quá `block_size`, bản không cache trượt cửa sổ và tính lại từ đầu, còn bản cache sẽ phải bỏ token cũ nhất và đánh lại vị trí. Bản này không làm việc đó, nên `assert` chặn trước. Prompt 1 token sinh tối đa 256 token với T = 256.
- Token cuối cùng không cần đưa vào model nữa, nên cache cuối có `idx.size(1) - 1` vị trí. `self.last_caches` giữ lại cache của lần gọi gần nhất để Bước 4 đo bộ nhớ.

Gọi `generate_cached` sau `model.eval()`. Ở chế độ train, dropout làm hai bản không còn so được với nhau.

Trước khi chạy torch, kiểm ý tưởng bằng `kv_np.py`. File dựng một GPT numpy 2 lớp, đi đúng đường của `GPTModern` (RMSNorm, RoPE hoặc `pos_emb`, GQA, SwiGLU, weight tying). Nó so logits khi đưa cả 32 token một lần với khi prefill 8 token rồi đưa từng token một.

```python
# kv_np.py — GPT numpy thu nhỏ, cùng đường đi với model_modern.py: so logits có và không có KV cache,
# kiểm bộ lọc top-p, và đếm số lượt token đi qua model (không cần torch)
import numpy as np


def rmsnorm(x, g, eps=1e-5):
    return x / np.sqrt((x * x).mean(-1, keepdims=True) + eps) * g


def rope_cache(T, hs, base=10000.0):
    ang = np.outer(np.arange(T), 1.0 / base ** (np.arange(0, hs, 2) / hs))
    return np.cos(ang), np.sin(ang)


def apply_rope(x, cos, sin):
    x1, x2 = np.split(x, 2, axis=-1)
    return np.concatenate([x1 * cos - x2 * sin, x1 * sin + x2 * cos], axis=-1)


def softmax(s):
    e = np.exp(s - s.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)


class MiniGPT:
    def __init__(self, V=50, T=32, L=2, d=32, h=4, n_kv=2, pos="rope", seed=0, dtype=np.float64):
        r = np.random.default_rng(seed)
        self.V, self.T, self.L, self.d, self.h, self.n_kv, self.pos = V, T, L, d, h, n_kv, pos
        self.hs = d // h
        w = lambda *s: (r.normal(size=s) * 0.3).astype(dtype)
        self.emb, self.pemb = w(V, d), w(T, d)
        self.layers = [dict(g1=1 + w(d), g2=1 + w(d), qkv=w(d + 2 * n_kv * self.hs, d), proj=w(d, d),
                            wg=w(64, d), wu=w(64, d), wd=w(d, 64)) for _ in range(L)]
        self.gf = 1 + w(d)
        self.cos, self.sin = rope_cache(T, self.hs)

    def forward(self, idx, caches=None, pos0=0):
        T, hs, h, kv = len(idx), self.hs, self.h, self.n_kv
        x = self.emb[idx]
        if self.pos == "learned":
            x = x + self.pemb[pos0:pos0 + T]
        cos, sin = self.cos[pos0:pos0 + T], self.sin[pos0:pos0 + T]
        for i, p in enumerate(self.layers):
            a = rmsnorm(x, p["g1"]) @ p["qkv"].T
            q = a[:, :self.d].reshape(T, h, hs).transpose(1, 0, 2)              # (h, T, hs)
            k = a[:, self.d:self.d + kv * hs].reshape(T, kv, hs).transpose(1, 0, 2)
            v = a[:, self.d + kv * hs:].reshape(T, kv, hs).transpose(1, 0, 2)
            if self.pos == "rope":
                q, k = apply_rope(q, cos, sin), apply_rope(k, cos, sin)
            if caches is not None:
                c = caches[i]
                if "k" in c:
                    k, v = np.concatenate([c["k"], k], 1), np.concatenate([c["v"], v], 1)
                c["k"], c["v"] = k, v
            S = k.shape[1]
            k, v = np.repeat(k, h // kv, 0), np.repeat(v, h // kv, 0)
            s = q @ k.transpose(0, 2, 1) / np.sqrt(hs)                         # (h, T, S)
            if S == T:
                s = np.where(np.tril(np.ones((T, T), bool)), s, -np.inf)
            y = (softmax(s) @ v).transpose(1, 0, 2).reshape(T, self.d)
            x = x + y @ p["proj"].T
            z = rmsnorm(x, p["g2"])
            gate = z @ p["wg"].T
            x = x + ((gate / (1 + np.exp(-gate))) * (z @ p["wu"].T)) @ p["wd"].T  # SwiGLU
        return rmsnorm(x, self.gf) @ self.emb.T                                 # weight tying


seq = np.random.default_rng(1).integers(0, 50, size=32)
print("== logits co cache vs khong cache (prompt 8 token, roi 24 buoc 1 token)")
for pos in ["learned", "rope"]:
    for n_kv in [4, 2, 1]:
        for dt in [np.float64, np.float32]:
            m = MiniGPT(pos=pos, n_kv=n_kv, dtype=dt)
            full = m.forward(seq)                                               # (32, V): 1 lần cả chuỗi
            caches = [dict() for _ in range(m.L)]
            parts = [m.forward(seq[:8], caches, 0)]
            for t in range(8, 32):
                parts.append(m.forward(seq[t:t + 1], caches, t))
            lech = np.abs(full - np.concatenate(parts)).max()
            kc = caches[0]["k"]
            print(f"pos={pos:7s} n_kv={n_kv} {np.dtype(dt).name:7s}: max|lech| = {lech:.2e} "
                  f"{'OK' if lech < 1e-4 else 'SAI'} | cache lop 0: K {kc.shape}")

print("\n== cache sai vi tri (quen pos0) thi lech ro:")
m = MiniGPT(pos="rope")
caches = [dict() for _ in range(m.L)]
parts = [m.forward(seq[:8], caches, 0)] + [m.forward(seq[t:t + 1], caches, 0) for t in range(8, 32)]
print(f"max|lech| = {np.abs(m.forward(seq) - np.concatenate(parts)).max():.2e}")


# ---------- top-p: cùng thuật toán với chon_token ----------
def loc_top_p(logits, top_p):
    order = np.argsort(-logits)
    p = softmax(logits[order])
    bo = (np.cumsum(p) - p) >= top_p
    out = np.full_like(logits, -np.inf)
    out[order[~bo]] = logits[order[~bo]]
    return out


print("\n== top-p")
lg = np.log(np.array([0.5, 0.2, 0.15, 0.1, 0.05]))
for tp in [0.4, 0.6, 0.8, 0.9, 1.0]:
    giu = np.nonzero(np.isfinite(loc_top_p(lg, tp)))[0].tolist()
    print(f"top_p={tp}: giu token {giu}, xac suat moi {np.round(softmax(loc_top_p(lg, tp))[giu], 4).tolist()}")

print("\n== so luot 'mot token di qua model' khi sinh n token tu 1 token dau")
for n in [64, 256]:
    print(f"n={n}: khong cache {n * (n + 1) // 2:,} | co cache {n} | giam {(n + 1) / 2:.1f} lan")
```

Chạy: `python kv_np.py`. Kết quả (đã chạy thật; hai phần top-p và đếm lượt dùng ở Bước 4–5):

```bash
== logits co cache vs khong cache (prompt 8 token, roi 24 buoc 1 token)
pos=learned n_kv=4 float64: max|lech| = 1.40e-14 OK | cache lop 0: K (4, 32, 8)
pos=learned n_kv=4 float32: max|lech| = 6.10e-06 OK | cache lop 0: K (4, 32, 8)
pos=learned n_kv=2 float64: max|lech| = 2.95e-14 OK | cache lop 0: K (2, 32, 8)
pos=learned n_kv=2 float32: max|lech| = 4.34e-06 OK | cache lop 0: K (2, 32, 8)
pos=learned n_kv=1 float64: max|lech| = 2.40e-14 OK | cache lop 0: K (1, 32, 8)
pos=learned n_kv=1 float32: max|lech| = 9.82e-06 OK | cache lop 0: K (1, 32, 8)
pos=rope    n_kv=4 float64: max|lech| = 1.44e-14 OK | cache lop 0: K (4, 32, 8)
pos=rope    n_kv=4 float32: max|lech| = 3.96e-06 OK | cache lop 0: K (4, 32, 8)
pos=rope    n_kv=2 float64: max|lech| = 1.80e-14 OK | cache lop 0: K (2, 32, 8)
pos=rope    n_kv=2 float32: max|lech| = 7.88e-06 OK | cache lop 0: K (2, 32, 8)
pos=rope    n_kv=1 float64: max|lech| = 1.69e-14 OK | cache lop 0: K (1, 32, 8)
pos=rope    n_kv=1 float32: max|lech| = 8.04e-06 OK | cache lop 0: K (1, 32, 8)

== cache sai vi tri (quen pos0) thi lech ro:
max|lech| = 6.81e+00

== top-p
top_p=0.4: giu token [0], xac suat moi [1.0]
top_p=0.6: giu token [0, 1], xac suat moi [0.7143, 0.2857]
top_p=0.8: giu token [0, 1, 2], xac suat moi [0.5882, 0.2353, 0.1765]
top_p=0.9: giu token [0, 1, 2, 3], xac suat moi [0.5263, 0.2105, 0.1579, 0.1053]
top_p=1.0: giu token [0, 1, 2, 3, 4], xac suat moi [0.5, 0.2, 0.15, 0.1, 0.05]

== so luot 'mot token di qua model' khi sinh n token tu 1 token dau
n=64: khong cache 2,080 | co cache 64 | giam 32.5 lan
n=256: khong cache 32,896 | co cache 256 | giam 128.5 lan
```

Đọc kết quả:

- float64 lệch cỡ 1e-14, float32 cỡ 1e-5: cùng phép tính, chỉ khác thứ tự cộng của phép nhân ma trận. Ngưỡng 1e-4 của lab đủ rộng cho fp32 và đủ hẹp để bắt lỗi thật.
- Cache của lớp 0 có shape `(n_kv, 32, 8)`: GQA với 2 cặp K, V giữ đúng một nửa số của MHA 4 cặp.
- Quên `pos0` (mọi token mới đều coi là vị trí 0) làm logits lệch tới 6,8. Đây là lỗi hay gặp nhất khi tự viết cache, và nó không làm chương trình báo lỗi.
- 256 token từ 1 token đầu: không cache thì tổng cộng 1 + 2 + … + 256 = 32.896 lượt token đi qua model, có cache thì 256 lượt. Khớp đáp án Câu 12 tuần 10.

Tự kiểm tra:

- Trong `MiniGPT.forward`, đổi `if S == T:` thành `if True:` và `np.ones((T, T), bool)` thành `np.ones((T, S), bool)`, rồi chạy lại. Mọi dòng thành `SAI` (lệch cỡ 10): mask tam giác 1 × S căn góc trên bên trái chỉ cho token mới nhìn token đầu tiên. Đây đúng là điều xảy ra nếu truyền `is_causal=True` cho SDPA lúc có cache. Xong thì sửa lại.

### Bước 2 — check\_cache.py: logits có cache phải trùng logits không cache

Mục tiêu: cùng phép so của `kv_np.py`, giờ chạy trên `GPTModern` thật, cho cả bảy biến thể và cả hai đường attention (`use_flash` True và False). Ngưỡng: sai lệch tuyệt đối lớn nhất dưới 1e-4.

Script chạy trên CPU ở fp32 cho tất định. Nó đưa một chuỗi ngẫu nhiên dài `block_size` vào model một lần, rồi đưa lại chuỗi đó theo kiểu prefill 16 token và từng token một, rồi so logits ở mọi vị trí. Cuối cùng nó sinh 32 token "tham lam" (`top_k=1`) bằng cả hai hàm và so hai chuỗi.

```python
# check_cache.py — logits có KV cache phải trùng logits không cache (sai lệch < 1e-4), cho cả 7 biến thể
# python check_cache.py                          # model khởi tạo ngẫu nhiên, CPU, fp32
# python check_cache.py --ckpt out_modern/5_gqa/ckpt.pt   # model đã train
import argparse
import json
import os

import torch
from model_modern import GPTModern, ModernConfig
from variants import VARIANTS, PRESETS, cau_hinh

ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="pc", choices=list(PRESETS))
ap.add_argument("--ckpt", default=None)
ap.add_argument("--prompt", type=int, default=16, help="số token đưa vào lúc prefill")
args = ap.parse_args()

P = PRESETS[args.preset]
V = json.load(open(os.path.join(P["data"], "meta.json"), encoding="utf-8"))["vocab_size"]
torch.manual_seed(0)


def kiem(model, ten):
    model.eval()
    T = model.cfg.block_size
    seq = torch.randint(0, model.cfg.vocab_size, (2, T))
    for flash in [True, False]:
        for blk in model.blocks:
            blk.attn.use_flash = flash
        with torch.no_grad():
            full, _ = model(seq)                                   # một lần cả chuỗi, không cache
            caches = [dict() for _ in model.blocks]
            parts = [model(seq[:, :args.prompt], caches=caches, pos0=0)[0]]
            for t in range(args.prompt, T):
                parts.append(model(seq[:, t:t + 1], caches=caches, pos0=t)[0])
        lech = (full - torch.cat(parts, dim=1)).abs().max().item()
        print(f"{ten:9s} use_flash={flash!s:5s} max|lech| = {lech:.2e}  {'OK' if lech < 1e-4 else 'SAI'}")
    p = seq[:1, :4]
    torch.manual_seed(1)
    a = model.generate(p, 32, top_k=1)                             # top_k=1: luôn lấy token lớn nhất
    b = model.generate_cached(p, 32, top_k=1)
    print(f"{ten:9s} sinh tham lam 32 token: giong het = {torch.equal(a, b)}")


if args.ckpt:
    ck = torch.load(args.ckpt, map_location="cpu")
    m = GPTModern(ModernConfig(**ck["cfg"]))
    m.load_state_dict(ck["model"])
    kiem(m, os.path.basename(os.path.dirname(args.ckpt)))
else:
    for i, (ten, _) in enumerate(VARIANTS):
        cfg = ModernConfig(vocab_size=V, block_size=P["block_size"], n_layer=P["n_layer"],
                           n_head=P["n_head"], n_embd=P["n_embd"], dropout=0.0, **cau_hinh(i))
        kiem(GPTModern(cfg), ten)
```

Code đã qua `py_compile`. `torch.load` mặc định `weights_only=True` từ PyTorch 2.6; checkpoint chỉ gồm tensor, dict, số và chuỗi nên nạp được, như Lab 5 đã ghi.

Chạy: `python check_cache.py`, rồi `python check_cache.py --ckpt out_modern/4_rope/ckpt.pt`. Ước lượng 1–5 phút trên CPU, hai biến thể MoE lâu nhất.

Kết quả kỳ vọng: 21 dòng (7 biến thể × 3), dạng

```bash
1_base    use_flash=True  max|lech| = ___  OK
1_base    use_flash=False max|lech| = ___  OK
1_base    sinh tham lam 32 token: giong het = True
...
7_moe_k2  sinh tham lam 32 token: giong het = True
```

Mọi dòng `max|lech|` phải in `OK`. Bản numpy fp32 cho cỡ 1e-5, nên số của bạn ước lượng cũng cỡ 1e-6 đến 1e-5. Với checkpoint đã train, logits lớn hơn nên sai lệch có thể lớn hơn một chút, vẫn phải dưới 1e-4.

Đọc kết quả:

- Dòng `giong het = True` là bằng chứng mạnh nhất: sinh tham lam chỉ cần một token khác là cả đoạn sau khác.
- MoE cũng phải `OK`: router của mỗi token chỉ nhìn token đó, nên chạy một lần hay từng token một đều chọn cùng expert.
- Hiếm khi `giong het` là `False` dù `max|lech|` đã `OK`: hai token có logit gần bằng nhau và sai số 1e-6 đổi thứ tự. Chạy lại với `--prompt 8`; nếu chỉ một biến thể bị và luôn ở cùng vị trí thì ghi vào README.

Tự kiểm tra:

- Trong `check_cache.py`, đổi `pos0=t` thành `pos0=0` rồi chạy lại: các dòng `max|lech|` phải thành `SAI`, giống lỗi quên `pos0` của `kv_np.py`. Xong thì sửa lại.

### Bước 3 — Bộ nhớ KV cache theo công thức

Mục tiêu: tính trước cache tốn bao nhiêu byte, để Bước 4 so với số đo thật.

Mỗi token, mỗi lớp lưu một vector K và một vector V, mỗi cái n\_kv × hs số:

```latex
\text{bytes} = 2 \times L \times n_{kv} \times hs \times S \times B \times \text{byte mỗi số}
```

S là số token đã lưu, B là số chuỗi sinh cùng lúc. bf16 và fp16 là 2 byte, fp32 là 4 byte. Công thức không chứa n\_head của Q: GQA thu nhỏ cache đúng bằng tỉ lệ n\_head / n\_kv.

```python
# kv_mem.py — bộ nhớ KV cache theo công thức (không cần torch)
# bytes = 2 (K và V) × L × n_kv × hs × S × B × byte mỗi số


def kv_bytes(L, n_kv, hs, S, B=1, nbytes=2):
    return 2 * L * n_kv * hs * S * B * nbytes


if __name__ == "__main__":
    rows = [  # (tên, L, n_kv, hs, S, B, byte)
        ("Lab 5 MHA, 256 token, bf16", 6, 6, 64, 256, 1, 2),
        ("Lab 8a GQA n_kv=2, 256 token, bf16", 6, 2, 64, 256, 1, 2),
        ("Lab 8a MQA n_kv=1, 256 token, bf16", 6, 1, 64, 256, 1, 2),
        ("Lab 5 MHA, 256 token, fp32", 6, 6, 64, 256, 1, 4),
        ("Lab 5 MHA, batch 64 x 256, bf16", 6, 6, 64, 256, 64, 2),
        ("GPT-2 small, 1024 token, fp16", 12, 12, 64, 1024, 1, 2),
        ("Llama 3 8B, 8192 token, bf16", 32, 8, 128, 8192, 1, 2),
        ("Llama 3 8B, 131072 token, bf16", 32, 8, 128, 131072, 1, 2),
        ("Llama 3 8B neu MHA 32 head, 131072", 32, 32, 128, 131072, 1, 2),
    ]
    for ten, L, kv, hs, S, B, nb in rows:
        b = kv_bytes(L, kv, hs, S, B, nb)
        print(f"{ten:38s} {b:>16,} byte = {b / 2 ** 20:10.2f} MiB | {b // (S * B):,} byte/token")
```

Chạy: `python kv_mem.py`. Kết quả (đã chạy thật):

```bash
Lab 5 MHA, 256 token, bf16                    2,359,296 byte =       2.25 MiB | 9,216 byte/token
Lab 8a GQA n_kv=2, 256 token, bf16              786,432 byte =       0.75 MiB | 3,072 byte/token
Lab 8a MQA n_kv=1, 256 token, bf16              393,216 byte =       0.38 MiB | 1,536 byte/token
Lab 5 MHA, 256 token, fp32                    4,718,592 byte =       4.50 MiB | 18,432 byte/token
Lab 5 MHA, batch 64 x 256, bf16             150,994,944 byte =     144.00 MiB | 9,216 byte/token
GPT-2 small, 1024 token, fp16                37,748,736 byte =      36.00 MiB | 36,864 byte/token
Llama 3 8B, 8192 token, bf16              1,073,741,824 byte =    1024.00 MiB | 131,072 byte/token
Llama 3 8B, 131072 token, bf16           17,179,869,184 byte =   16384.00 MiB | 131,072 byte/token
Llama 3 8B neu MHA 32 head, 131072       68,719,476,736 byte =   65536.00 MiB | 524,288 byte/token
```

Cấu hình Llama 3 8B lấy từ Bảng 3 của [bài Llama 3](https://arxiv.org/abs/2407.21783): 32 lớp, d = 4096, 32 head Q, 8 head K/V, nên hs = 4096 / 32 = 128; bài ghi model lớn nhất đọc được tới 128K token. GPT-2 small (12 lớp, 12 head, d = 768, ngữ cảnh 1024) là số đã dùng ở Câu 12 tuần 10.

Đọc kết quả:

- Hai dòng đầu khớp đáp án Câu 12 tuần 10: 2,25 MiB và 0,75 MiB.
- Với model Lab 5, cache nhỏ hơn trọng số bf16 (26,5 MiB) rất nhiều. Với Llama 3 8B ở 128K token, riêng cache của một chuỗi là 16 GiB, gần bằng trọng số bf16 của chính model (khoảng 16 GB cho 8 tỷ tham số). Nếu dùng MHA 32 head thì là 64 GiB. Đây là lý do GQA trở thành mặc định.
- Cache tăng tuyến tính theo S và theo B. Phục vụ nhiều người cùng lúc (B lớn) làm cache, không phải trọng số, thành thứ đầy VRAM trước.

Tự kiểm tra:

- Tính tay dòng 1: 2 × 6 × 6 × 64 × 256 × 2 = 2.359.296 byte; chia 1024² ra 2,25 MiB.
- Trong `generate_cached` với prompt 1 token và sinh 255 token, cache cuối có S = 255 (token cuối không đưa vào model). Tính tay được: 2,241 MiB cho MHA ở bf16, 0,747 MiB cho GQA.

### Bước 4 — Đo tok/s ở độ dài 64 và 256

Mục tiêu: một bảng tok/s khi sinh tới độ dài 64 và 256, có và không có cache, kèm bộ nhớ cache đo thật so với công thức Bước 3.

Script bắt đầu từ 1 token (EOT, token mà `prepare.py` dùng để ngăn cách các bài) và sinh n − 1 token, nên chuỗi cuối dài đúng n. Mỗi cách chạy 1 lần khởi động rồi 3 lần bấm giờ, lấy trung vị; có `synchronize()` trước khi đọc đồng hồ như Lab 7. Trên CUDA chạy dưới bf16 autocast, nên cache là bf16.

```python
# bench_gen.py — đo token/giây khi sinh 64 và 256 token, có và không có KV cache
# python bench_gen.py --ckpt out_modern/4_rope/ckpt.pt     # PC
# python bench_gen.py --preset mac --lens 32 64             # Mac, model ngẫu nhiên cỡ baby GPT
import argparse
import csv
import json
import os
import time

import torch
from model_modern import GPTModern, ModernConfig
from variants import PRESETS, VARIANTS, cau_hinh
from kv_mem import kv_bytes

ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="pc", choices=list(PRESETS))
ap.add_argument("--ckpt", default=None, help="bỏ trống: model ngẫu nhiên theo --variant")
ap.add_argument("--variant", default="4_rope")
ap.add_argument("--lens", type=int, nargs="+", default=[64, 256], help="tổng độ dài chuỗi sau khi sinh")
ap.add_argument("--batch", type=int, default=1)
ap.add_argument("--repeats", type=int, default=3)
ap.add_argument("--device", default="auto")
ap.add_argument("--out", default="bench_gen.csv")
args = ap.parse_args()

if args.device == "auto":
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
else:
    device = args.device
P = PRESETS[args.preset]
meta = json.load(open(os.path.join(P["data"], "meta.json"), encoding="utf-8"))
if args.ckpt:
    ck = torch.load(args.ckpt, map_location="cpu")
    model = GPTModern(ModernConfig(**ck["cfg"]))
    model.load_state_dict(ck["model"])
else:
    i = [t for t, _ in VARIANTS].index(args.variant)
    model = GPTModern(ModernConfig(vocab_size=meta["vocab_size"], block_size=P["block_size"],
                                   n_layer=P["n_layer"], n_head=P["n_head"], n_embd=P["n_embd"],
                                   dropout=0.0, **cau_hinh(i)))
model = model.to(device).eval()
cfg = model.cfg
assert max(args.lens) <= cfg.block_size, "độ dài không vượt block_size"
start_tok = meta.get("eot", 0)                                  # bắt đầu từ token EOT (token ngăn cách các bài)
ctx = torch.autocast(device_type="cuda", dtype=torch.bfloat16) if device == "cuda" else torch.no_grad()


def sync():
    if device == "cuda":
        torch.cuda.synchronize()
    elif device == "mps":
        torch.mps.synchronize()


def do(fn, n_new):
    times = []
    for r in range(args.repeats + 1):                           # lần đầu là warmup
        idx = torch.full((args.batch, 1), start_tok, dtype=torch.long, device=device)
        torch.manual_seed(r)
        sync()
        t0 = time.perf_counter()
        with ctx:
            fn(idx, n_new, temperature=1.0, top_k=50)
        sync()
        if r > 0:
            times.append(time.perf_counter() - t0)
    times.sort()
    return times[len(times) // 2]


rows = []
hs = cfg.n_embd // cfg.n_head
for n in args.lens:
    t_no = do(model.generate, n - 1)
    t_kv = do(model.generate_cached, n - 1)
    thuc = sum(c["k"].numel() * c["k"].element_size() * 2 for c in model.last_caches)
    cong_thuc = kv_bytes(cfg.n_layer, cfg.n_kv_head or cfg.n_head, hs, n - 1, args.batch,
                         model.last_caches[0]["k"].element_size())
    r = {"len": n, "tok_s_no_cache": args.batch * (n - 1) / t_no, "tok_s_cache": args.batch * (n - 1) / t_kv,
         "speedup": t_no / t_kv, "kv_mib_thuc": thuc / 2 ** 20, "kv_mib_cong_thuc": cong_thuc / 2 ** 20}
    rows.append(r)
    print(f"len {n:4d}: khong cache {r['tok_s_no_cache']:8.1f} tok/s | co cache {r['tok_s_cache']:8.1f} tok/s | "
          f"nhanh {r['speedup']:.1f} lan | KV cache {r['kv_mib_thuc']:.3f} MiB (cong thuc {r['kv_mib_cong_thuc']:.3f})")

with open(args.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("thiet bi:", device, "| model:", args.ckpt or args.variant, "| da ghi", args.out)
```

Code đã qua `py_compile`. `torch.mps.synchronize()` và `torch.cuda.synchronize()` dùng như Lab 5 và Lab 7.

Chạy trên PC:

```bash
python bench_gen.py --ckpt out_modern/4_rope/ckpt.pt --out bench_gen_rope.csv
python bench_gen.py --ckpt out_modern/5_gqa/ckpt.pt --out bench_gen_gqa.csv
```

Kết quả kỳ vọng. Cột "công thức" là số đúng (bf16, S = n − 1); cột "thật" phải bằng nó; các cột tok/s là của bạn:

| Checkpoint | Độ dài | Không cache (tok/s) | Có cache (tok/s) | Nhanh hơn | KV cache thật (MiB) | Công thức (MiB) |
| --- | --- | --- | --- | --- | --- | --- |
| 4\_rope (MHA) | 64 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | 0,554 |
| 4\_rope (MHA) | 256 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | 2,241 |
| 5\_gqa | 64 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | 0,185 |
| 5\_gqa | 256 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | 0,747 |

Hướng nên thấy (ước lượng):

- Ở độ dài 64, hai cách có thể gần bằng nhau. Model 14 triệu tham số với B = 1 quá nhỏ để GPU bận; mỗi bước tốn chủ yếu thời gian gọi kernel, dù đưa 1 hay 64 token vào.
- Ở độ dài 256, bản cache nhanh hơn rõ hơn, vì bản không cache phải xử lý tới 256 token mỗi bước. Mức nhanh hơn thật nhỏ hơn nhiều so với tỉ lệ 128,5 lần của Bước 1, vì tỉ lệ đó đếm lượt token, không đếm thời gian.
- Tok/s của bản cache giảm nhẹ khi chuỗi dài ra: mỗi bước đọc nhiều K, V hơn, và `torch.cat` chép lại cache mỗi bước. Thư viện inference thật cấp phát sẵn vùng nhớ cache để không phải chép.
- 5\_gqa có cache nhỏ đúng 3 lần. Tok/s có thể không khác 4\_rope bao nhiêu, vì ở cỡ này đọc cache chưa phải nút thắt.

Tự kiểm tra:

- Cột KV cache thật bằng cột công thức đến 3 chữ số. Lệch gấp 3 lần với 5\_gqa là bạn đang lưu K, V sau khi lặp head.
- Chạy thêm `--batch 16` với 4\_rope: tok/s của bản cache tăng gần theo B (GPU bắt đầu bận), còn cache tăng đúng 16 lần. Ghi cả hai số vào README.

### Bước 5 — Thêm top-p

Mục tiêu: thay dòng `raise NotImplementedError` trong `chon_token` bằng bộ lọc top-p thật, rồi so văn sinh ra với top-k của Lab 5.

Top-p (nucleus sampling, [Holtzman và cộng sự 2019](https://arxiv.org/abs/1904.09751)) giữ tập token nhỏ nhất có tổng xác suất từ p trở lên, bỏ phần còn lại, rồi chuẩn hoá lại. Khác top-k ở chỗ số token giữ lại tự co giãn: model chắc chắn thì giữ ít, model phân vân thì giữ nhiều.

Trong `model_modern.py`, thay hai dòng

```python
    if top_p is not None:
        raise NotImplementedError("top-p: viết ở Lab 8b bước 5")
```

bằng

```python
    if top_p is not None and top_p < 1.0:
        sx, si = torch.sort(logits, dim=-1, descending=True)
        p = F.softmax(sx, dim=-1)
        bo = (p.cumsum(dim=-1) - p) >= top_p                      # bỏ token khi phần cộng dồn TRƯỚC nó đã đủ p
        sx[bo] = -float("inf")                                    # token đầu không bao giờ bị bỏ
        logits = torch.full_like(logits, -float("inf")).scatter(-1, si, sx)
```

Cách đọc: sắp logits giảm dần, tính xác suất cộng dồn. Một token bị bỏ khi tổng xác suất của các token đứng trước nó đã đạt p. Trừ `p` khỏi `cumsum` là để token làm tổng vượt p vẫn được giữ. `scatter` đưa logits đã lọc về đúng thứ tự token ban đầu. Bộ lọc chạy sau temperature và sau top-k nếu có cả hai. Một mẫu chỉ nên bật top-k hoặc top-p để dễ so.

Bản numpy `loc_top_p` trong `kv_np.py` cùng thuật toán. Với xác suất (0,5; 0,2; 0,15; 0,1; 0,05), Bước 1 đã in: p = 0,4 giữ 1 token; 0,6 giữ 2; 0,8 giữ 3; 0,9 giữ 4. Tính tay p = 0,8: cộng dồn 0,5 → 0,7 → 0,85; token thứ ba làm tổng vượt 0,8 nên được giữ, token thứ tư bị bỏ. Chuẩn hoá lại: 0,5 / 0,85 = 0,5882.

Viết `sample_topp.py`. Script giống `sample.py` của Lab 5 nhưng dùng `generate_cached` và thử năm cách lấy mẫu trên cùng prompt, cùng seed.

```python
# sample_topp.py — sinh văn bằng generate_cached với top-k và top-p, so tỉ lệ âm tiết có thật
# python sample_topp.py --ckpt out_modern/4_rope/ckpt.pt
import argparse
import os

import torch
from model_modern import GPTModern, ModernConfig
from codec import Codec, EOT, am_tiet, ti_le_am_tiet

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", required=True)
ap.add_argument("--data", default="data/viwiki")
ap.add_argument("--tokens", type=int, default=150)
ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--out", default="samples_topp.txt")
args = ap.parse_args()

device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
ck = torch.load(args.ckpt, map_location=device)
model = GPTModern(ModernConfig(**ck["cfg"])).to(device)
model.load_state_dict(ck["model"])
model.eval()
codec = Codec(args.data)
if codec.kind == "char":
    prompts, tu_dien = ["ROMEO:", "JULIET:", "First Citizen:"], None
else:
    prompts = ["Hà Nội là", "Sông Mê Kông", "Năm 1945,", "Trong toán học,", "Phở là món"]
    tp = codec.meta.get("text_path", "")
    tu_dien = set(am_tiet(open(tp, encoding="utf-8").read(5_000_000))) if os.path.exists(tp) else None

CACH = [  # (temperature, top_k, top_p)
    (0.8, 50, None),     # mặc định sample.py của Lab 5
    (0.8, None, 0.9),
    (1.0, None, 0.9),
    (1.0, None, 0.5),
    (1.0, None, None),   # lấy mẫu thuần, không lọc
]
f = open(args.out, "w", encoding="utf-8")
for temp, k, p in CACH:
    torch.manual_seed(args.seed)
    dung, tong, mau = 0.0, 0, ""
    for pr in prompts:
        idx = torch.tensor([codec.encode(pr)], dtype=torch.long, device=device)
        n = min(args.tokens, model.cfg.block_size - idx.size(1) + 1)
        out = model.generate_cached(idx, n, temperature=temp, top_k=k, top_p=p)
        text = codec.decode(out[0].tolist()).split(EOT)[0]
        mau = mau or text
        f.write(f"=== temperature={temp} top_k={k} top_p={p}\n{text}\n\n")
        if tu_dien is not None:
            tl, na = ti_le_am_tiet(text[len(pr):], tu_dien)
            dung, tong = dung + tl * na, tong + na
    tl = f"{dung / tong:.1%}" if tong else "—"
    print(f"T={temp} top_k={k} top_p={p}: ti le am tiet co that {tl} | {mau[:70]!r}")
f.close()
print("da ghi", args.out)
```

Code đã qua `py_compile`. `Codec`, `am_tiet`, `ti_le_am_tiet` là của `codec.py` Lab 5 (chép ở Bước 0 của Lab 8a). `torch.sort` và `Tensor.scatter` dùng theo API chuẩn của PyTorch.

Chạy: `python sample_topp.py --ckpt out_modern/4_rope/ckpt.pt`. Ước lượng dưới một phút trên PC.

Kết quả kỳ vọng: năm dòng, mỗi dòng một cách lấy mẫu, có tỉ lệ âm tiết có thật và 70 ký tự đầu của đoạn đầu. Chép vào bảng:

| Temperature | top\_k | top\_p | Tỉ lệ âm tiết có thật | Nhận xét của bạn |
| --- | --- | --- | --- | --- |
| 0,8 | 50 | — | \_\_\_ | \_\_\_ |
| 0,8 | — | 0,9 | \_\_\_ | \_\_\_ |
| 1,0 | — | 0,9 | \_\_\_ | \_\_\_ |
| 1,0 | — | 0,5 | \_\_\_ | \_\_\_ |
| 1,0 | — | — | \_\_\_ | \_\_\_ |

Hướng nên thấy (ước lượng): dòng cuối (không lọc) có tỉ lệ thấp nhất và nhiều âm tiết lạ, vì đuôi dài của phân phối được bốc trúng. top\_p = 0,5 có tỉ lệ cao nhưng dễ lặp cụm từ. Hai dòng top\_p = 0,9 thường gần dòng top\_k = 50 của Lab 5.

Tự kiểm tra:

- `python check_cache.py` vẫn in toàn `OK`: sửa `chon_token` không được làm hỏng đường `top_k=1`.
- Giải thích được vì sao `top_p=1.0` bỏ qua bộ lọc: tổng xác suất chỉ đạt 1 ở token cuối, nên không token nào bị bỏ; điều kiện `top_p < 1.0` tiết kiệm một lần sắp xếp.

### Bước 6 (tùy chọn) — Lượng tử hoá trọng số int8 bằng hàm tự viết

Mục tiêu: cất trọng số các Block ở int8 (1 byte mỗi số) thay vì fp32 (4 byte), rồi đo val loss tăng bao nhiêu.

Cách làm đơn giản nhất là int8 đối xứng theo từng hàng. Mỗi hàng của ma trận trọng số (một output) có một hệ số scale riêng:

```latex
s = \frac{\max_j |w_j|}{127}, \qquad q_j = \mathrm{round}(w_j / s) \in [-127, 127], \qquad w'_j = q_j \cdot s
```

Sai số của mỗi số không quá s / 2. Một số ngoại lai lớn trong hàng làm s lớn theo, nên mọi số còn lại của hàng đó bị làm tròn thô hơn.

Kiểm trước bằng numpy:

```python
# quant_np.py — int8 đối xứng theo từng hàng, kiểm bằng numpy (cùng công thức với quant_int8.py)
import numpy as np


def quant_int8(w):
    scale = np.maximum(np.abs(w).max(axis=1, keepdims=True), 1e-8) / 127.0   # một scale cho mỗi hàng
    q = np.clip(np.round(w / scale), -127, 127).astype(np.int8)
    return q, scale.astype(np.float32)


def dequant(q, scale):
    return q.astype(np.float32) * scale


rng = np.random.default_rng(0)
w = np.array([[0.30, -1.27, 0.01, 0.635]], dtype=np.float32)
q, s = quant_int8(w)
print("vi du tay: w =", [f"{v:.3f}" for v in w[0]])
print(f"  scale = 1.27 / 127 = {s[0, 0]:.4f} | q = {q.tolist()[0]} | w' = {[f'{v:.3f}' for v in dequant(q, s)[0]]}")

for ten, W in [("Gauss std 0,02 (384 x 1536)", rng.normal(0, 0.02, (384, 1536))),
               ("Gauss + 1 so ngoai lai 0,5 moi hang", rng.normal(0, 0.02, (384, 1536)))]:
    W = W.astype(np.float32)
    if "ngoai lai" in ten:
        W[np.arange(384), rng.integers(0, 1536, 384)] = 0.5
    q, s = quant_int8(W)
    err = dequant(q, s) - W
    x = rng.normal(size=(64, 1536)).astype(np.float32)
    rel_out = np.linalg.norm(x @ dequant(q, s).T - x @ W.T) / np.linalg.norm(x @ W.T)
    print(f"{ten:36s}: max|loi| = {np.abs(err).max():.2e} (<= scale/2: {bool(np.all(np.abs(err) <= s / 2 + 1e-9))}) "
          f"| loi tuong doi cua x @ W.T = {100 * rel_out:.2f}%")

N = 13_884_672
print(f"\nbo nho trong so Lab 5: fp32 {4 * N / 2 ** 20:.1f} MiB | bf16 {2 * N / 2 ** 20:.1f} MiB | "
      f"int8 {N / 2 ** 20:.1f} MiB (chua tinh scale)")
```

Chạy: `python quant_np.py`. Kết quả (đã chạy thật):

```bash
vi du tay: w = ['0.300', '-1.270', '0.010', '0.635']
  scale = 1.27 / 127 = 0.0100 | q = [30, -127, 1, 64] | w' = ['0.300', '-1.270', '0.010', '0.640']
Gauss std 0,02 (384 x 1536)         : max|loi| = 3.72e-04 (<= scale/2: True) | loi tuong doi cua x @ W.T = 0.81%
Gauss + 1 so ngoai lai 0,5 moi hang : max|loi| = 1.97e-03 (<= scale/2: True) | loi tuong doi cua x @ W.T = 4.84%

bo nho trong so Lab 5: fp32 53.0 MiB | bf16 26.5 MiB | int8 13.2 MiB (chua tinh scale)
```

Ví dụ tay: 0,635 / 0,01 = 63,5, làm tròn thành 64, giải lượng tử ra 0,640, sai đúng s / 2 = 0,005. Ma trận Gauss có sai số output 0,81%; thêm một số ngoại lai 0,5 mỗi hàng (gấp 25 lần std) làm sai số tăng gần 6 lần, lên 4,84%. Đây là lý do các cách lượng tử hoá thật xử lý riêng số ngoại lai hoặc chia hàng thành nhóm nhỏ hơn.

Giờ làm trên checkpoint thật. Script lượng tử hoá mọi `nn.Linear` trong `blocks.*`, giải lượng tử về fp32 rồi ghi đè vào trọng số ("fake quant"). Model chạy không nhanh hơn; phép đo này chỉ trả lời câu "mất bao nhiêu độ chính xác". Muốn nhanh thật cần kernel nhân int8, ngoài phạm vi lab.

```python
# quant_int8.py — (tùy chọn) lượng tử hoá trọng số int8 bằng hàm tự viết, đo val loss tăng bao nhiêu
# python quant_int8.py --ckpt out_modern/4_rope/ckpt.pt
# "Fake quant": lưu int8 + scale rồi giải lượng tử về fp32 để chạy. Đo độ chính xác, không đo tốc độ.
import argparse
import json
import os

import numpy as np
import torch
import torch.nn as nn
from model_modern import GPTModern, ModernConfig

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", required=True)
ap.add_argument("--data", default="data/viwiki")
ap.add_argument("--batches", type=int, default=50)
ap.add_argument("--batch_size", type=int, default=32)
ap.add_argument("--emb", action="store_true", help="lượng tử hoá cả tok_emb (= lm_head)")
ap.add_argument("--device", default="auto")
args = ap.parse_args()

if args.device == "auto":
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
else:
    device = args.device


def quant_int8(w):
    """Đối xứng, một scale cho mỗi hàng (mỗi output). Trả q int8 và scale fp32."""
    scale = w.abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / 127.0
    q = torch.round(w / scale).clamp(-127, 127).to(torch.int8)
    return q, scale


def dequant(q, scale):
    return q.float() * scale


ck = torch.load(args.ckpt, map_location="cpu")
model = GPTModern(ModernConfig(**ck["cfg"]))
model.load_state_dict(ck["model"])
model = model.to(device).eval()
T = model.cfg.block_size
data = np.memmap(os.path.join(args.data, "val.bin"), dtype=np.uint16, mode="r")
assert json.load(open(os.path.join(args.data, "meta.json"), encoding="utf-8"))["vocab_size"] == model.cfg.vocab_size


@torch.no_grad()
def val_loss():
    rng = np.random.default_rng(0)                    # cùng các batch cho cả hai lần đo
    tong = 0.0
    for _ in range(args.batches):
        ix = rng.integers(0, len(data) - T - 1, size=args.batch_size)
        x = torch.from_numpy(np.stack([data[i:i + T].astype(np.int64) for i in ix])).to(device)
        y = torch.from_numpy(np.stack([data[i + 1:i + 1 + T].astype(np.int64) for i in ix])).to(device)
        tong += model(x, y)[1].item()
    return tong / args.batches


l0 = val_loss()
n_q, byte_q, loi = 0, 0, []
with torch.no_grad():
    for name, mod in model.named_modules():
        lam = isinstance(mod, nn.Linear) and name.startswith("blocks.")
        lam = lam or (args.emb and name == "tok_emb")
        if not lam:
            continue
        w = mod.weight.data.float()
        q, s = quant_int8(w)
        w2 = dequant(q, s)
        loi.append(((w2 - w).norm() / w.norm()).item())
        mod.weight.data.copy_(w2.to(mod.weight.dtype))
        n_q += w.numel()
        byte_q += q.numel() + 4 * s.numel()
l1 = val_loss()
N = sum(p.numel() for p in model.parameters())
print(f"so trong so da luong tu hoa: {n_q:,} / {N:,} ({100 * n_q / N:.1f}%) | "
      f"loi tuong doi trung binh {100 * sum(loi) / len(loi):.2f}%")
print(f"bo nho phan do: fp32 {4 * n_q / 2 ** 20:.1f} MiB -> int8 + scale {byte_q / 2 ** 20:.1f} MiB")
print(f"val loss fp32 {l0:.4f} -> int8 {l1:.4f} (tang {l1 - l0:+.4f})")
```

Code đã qua `py_compile`. Chạy: `python quant_int8.py --ckpt out_modern/4_rope/ckpt.pt`, rồi thêm `--emb` để lượng tử hoá cả embedding. Ước lượng dưới một phút trên PC.

Kết quả kỳ vọng với 4\_rope. Hai dòng đầu là số đúng (tính từ cấu hình), dòng cuối là của bạn:

```bash
so trong so da luong tu hoa: 10,616,832 / 13,769,856 (77.1%) | loi tuong doi trung binh ___%
bo nho phan do: fp32 40.5 MiB -> int8 + scale 10.2 MiB
val loss fp32 ___ -> int8 ___ (tang ___)
```

10.616.832 = 6 lớp × (384 × 1152 + 384 × 384 + 2 × 384 × 1024 + 1024 × 384). Scale là 1 số fp32 cho mỗi hàng: 6 × (1152 + 384 + 1024 + 1024 + 384) = 23.808 số, khoảng 93 KiB. Hướng nên thấy (ước lượng): val loss tăng rất ít, cỡ vài phần nghìn, vì trọng số của model nhỏ này gần với phân phối Gauss ở trên. Nếu tăng trên 0,05 thì xem có hàng nào chứa số ngoại lai lớn không.

Tự kiểm tra:

- Chạy hai lần liền, số `val loss fp32` giống hệt nhau: cùng seed 0 nên cùng các batch.
- Thử sửa 127 thành 7 (int4 đối xứng) trong `quant_int8`: loss phải tăng rõ. Ghi số đó vào README rồi sửa lại.

### Bước 7 — Bản nhỏ trên Mac

Mục tiêu: làm lại Bước 2–6 trên MacBook Air M3 với baby GPT (L = 4, h = 4, d = 128, T = 64) và tiny Shakespeare.

```bash
python kv_np.py
python kv_mem.py
python check_cache.py --preset mac
python bench_gen.py --preset mac --ckpt out_modern_mac/4_rope/ckpt.pt --lens 32 64 --out bench_gen_mac.csv
python bench_gen.py --preset mac --ckpt out_modern_mac/5_gqa/ckpt.pt --lens 32 64 --out bench_gen_mac_gqa.csv
python sample_topp.py --ckpt out_modern_mac/4_rope/ckpt.pt --data data/shakespeare --tokens 60
python quant_np.py
python quant_int8.py --ckpt out_modern_mac/4_rope/ckpt.pt --data data/shakespeare --batch_size 12
```

Chưa làm Bước 6 của Lab 8a thì bỏ `--ckpt` ở hai lệnh `bench_gen.py` và thêm `--variant 4_rope` hoặc `--variant 5_gqa`: đo tốc độ không cần model đã train. `sample_topp.py` và `quant_int8.py` thì cần checkpoint.

Khác bản PC:

- Độ dài tối đa là 64 vì T = 64, nên đo ở 32 và 64 thay vì 64 và 256.
- Mac không dùng autocast, cache là fp32 (4 byte). Công thức cho 4\_rope: 0,121 MiB ở độ dài 32 (S = 31) và 0,246 MiB ở 64; cho 5\_gqa là 0,061 và 0,123 MiB.
- Tiny Shakespeare không có EOT. `bench_gen.py` bắt đầu từ token 0 khi `meta.json` không có khóa `eot`. `sample_topp.py` không tính tỉ lệ âm tiết với dữ liệu mức ký tự, nên cột đó in `—`; so văn bằng mắt.

Kết quả kỳ vọng (ước lượng): `check_cache.py` in toàn `OK` và `True`, mất dưới một phút. Với model nhỏ và chuỗi ngắn, bản cache trên `mps` có thể không nhanh hơn bản không cache, vì thời gian do chi phí gọi kernel quyết định. Nếu vậy, ghi số đó vào README; thử thêm `--device cpu` để so.

Tự kiểm tra:

- Cột KV cache thật trong `bench_gen_mac.csv` bằng các số công thức ở trên.

### Bước 8 — README

Mục tiêu: thêm mục Lab 8b vào `README.md` của tuần. Mỗi ô `___` là số của bạn.

```markdown
# Tuần 12 — Lab 8b: KV cache và sampling

## Máy và checkpoint
- Máy: ___, torch ___, thiết bị đo: ___
- Checkpoint: ___ (bước ___, val tốt nhất ___)

## Đúng đắn
- kv_np.py: 12 dòng OK? ___ | quên pos0 thì lệch ___
- check_cache.py: max|lech| lớn nhất trong 14 dòng = ___ ; 7 dòng "giong het" = ___

## Tốc độ (bench_gen*.csv)
| Checkpoint | Độ dài | Không cache tok/s | Có cache tok/s | Nhanh hơn | KV thật MiB | Công thức MiB |
| --- | --- | --- | --- | --- | --- | --- |
| 4_rope | 64 | ___ | ___ | ___ | ___ | 0,554 |
| 4_rope | 256 | ___ | ___ | ___ | ___ | 2,241 |
| 5_gqa | 64 | ___ | ___ | ___ | ___ | 0,185 |
| 5_gqa | 256 | ___ | ___ | ___ | ___ | 0,747 |
| 4_rope, batch 16 | 256 | ___ | ___ | ___ | ___ | ___ |

## Sampling (samples_topp.txt)
| T | top_k | top_p | Tỉ lệ âm tiết có thật |
| --- | --- | --- | --- |
| 0,8 | 50 | — | ___ |
| 0,8 | — | 0,9 | ___ |
| 1,0 | — | 0,9 | ___ |
| 1,0 | — | 0,5 | ___ |
| 1,0 | — | — | ___ |

## int8 (nếu làm)
- Val loss fp32 ___ → int8 ___ (tăng ___); có --emb: ___; thử int4: ___

## Trả lời
1. Vì sao ở độ dài 64 cache giúp ít hơn ở 256? ___
2. Llama 3 8B ở 128K token cần bao nhiêu GiB cache cho một chuỗi, và GQA tiết kiệm bao nhiêu? ___
3. Bạn chọn cách lấy mẫu nào cho model này, vì sao? ___
```

Tự kiểm tra:

- Không còn ô `___`; ô không đo được thì ghi lý do.
- `git status` có `bench_gen*.csv` và `samples_topp.txt`, không có `ckpt.pt`.

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `AttributeError: 'GPTModern' object has no attribute 'generate_cached'` | Chưa dán phương thức ở Bước 1, hoặc dán lệch thụt dòng ra ngoài lớp | Dán ngay dưới `generate`, thụt 4 dấu cách như `generate` |
| `check_cache.py` in `SAI`, lệch cỡ 1–10 | Sai `pos0`, hoặc dùng `is_causal=True` lúc có cache | Giữ `pos0=t` và `causal = S == T` như Bước 1 của Lab 8a |
| `SAI` chỉ ở biến thể RoPE | Quay K trước khi lưu nhưng dùng góc của vị trí 0, hoặc cắt `rope_cos` sai | `cos = self.rope_cos[pos0:pos0 + T]` |
| `SAI` hoặc lỗi khác cỡ ở torch.cat, chỉ ở biến thể GQA; hoặc KV thật gấp 3 lần công thức | Lưu K, V sau `repeat_interleave` | Lưu vào `cache` trước đoạn lặp head |
| Sai lệch cỡ 1e-3 đến 1e-2 khi tự so trên GPU | Đang so dưới bf16 autocast | `check_cache.py` chạy CPU fp32; đừng sửa nó sang cuda |
| `AssertionError: bản này không trượt cửa sổ` | Prompt + số token sinh vượt `block_size` + 1 | Giảm `--tokens` hoặc `--lens`; `sample_topp.py` đã tự cắt |
| `AssertionError: có cache thì mỗi lần chỉ đưa vào 1 token` | Gọi `model(idx, caches=...)` hai lần với nhiều token | Chỉ prefill một lần với dict rỗng; các lần sau mỗi lần 1 token |
| Bản cache không nhanh hơn, kể cả ở 256 | Model nhỏ, B = 1, GPU rảnh; thời gian do gọi kernel | Không phải lỗi. Thử `--batch 16`; ghi cả hai số vào README |
| `NotImplementedError: top-p` | Chưa làm Bước 5 | Thay hai dòng `raise` bằng đoạn top-p |
| `RuntimeError: probability tensor contains either inf, nan or element < 0` | Temperature bằng 0, hoặc lọc hết token | Dùng `top_k=1` thay cho temperature 0; kiểm dấu `>=` và phép trừ `- p` trong top-p |
| `quant_int8.py` dừng ở `assert ... vocab_size` | `--data` không khớp checkpoint (ví dụ checkpoint Mac với `data/viwiki`) | Truyền đúng `--data data/shakespeare` cho checkpoint Mac |
| Val loss int8 tăng trên 0,1 | Một vài hàng có số ngoại lai lớn | In `w.abs().amax(1)` của từng lớp để tìm; ghi vào README |

### Tiêu chí đạt

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Checkpoint | Nạp được, không báo thiếu khóa | — |
| 1 | `generate_cached` + `kv_np.py` | 12 dòng `OK`; giải thích được vì sao quên `pos0` thì sai | Đã chạy thật: fp32 lệch tối đa 9,82e-06 |
| 2 | `check_cache.py` | 14 dòng `OK` (sai lệch < 1e-4) và 7 dòng `True` | Đã qua `py_compile`; chưa chạy torch |
| 3 | Công thức bộ nhớ | Tính tay được 2,25 MiB và 0,75 MiB | Đã chạy thật |
| 4 | Tok/s | `bench_gen*.csv` đủ 4 dòng; KV thật khớp công thức | Chưa đo (không có GPU) |
| 5 | Top-p | `kv_np.py` giữ đúng 1 / 2 / 3 / 4 / 5 token; bảng 5 cách lấy mẫu đã điền | Bộ lọc numpy đã chạy |
| 6 | int8 (nếu làm) | `quant_np.py` in `True` hai lần; có số val loss tăng | Đã chạy numpy: sai số 0,81% / 4,84% |
| 7 | Mac (nếu làm) | `check_cache.py --preset mac` toàn `OK`; `bench_gen_mac.csv` 2 dòng | — |
| 8 | README | Không còn `___`; trả lời đủ 3 câu | — |

### Kết quả kỳ vọng

Chỉ các số tính bằng công thức hoặc đã chạy numpy là cố định. Mọi số đo trên GPU là của bạn.

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| Sai lệch logits có / không cache | Dưới 1e-4; numpy fp32 cỡ 4e-6 đến 1e-5 | `kv_np.py`, đã chạy |
| Lượt token khi sinh 64 / 256 token | 2.080 so với 64; 32.896 so với 256 | n(n + 1)/2 |
| KV cache model Lab 5, 256 token, bf16 | 2,25 MiB; GQA 2 cặp 0,75 MiB; MQA 0,38 MiB | `kv_mem.py`, đã chạy |
| KV cache Llama 3 8B, 128K token | 16 GiB (GQA 8 cặp); 64 GiB nếu MHA | `kv_mem.py` + Bảng 3 bài Llama 3 |
| Tok/s có / không cache ở 64 | ước lượng gần bằng nhau | Model nhỏ, B = 1 |
| Tok/s ở 256 | ước lượng: cache nhanh hơn rõ, nhưng xa dưới 128,5 lần | Đếm lượt không phải đếm thời gian |
| Top-p trên (0,5; 0,2; 0,15; 0,1; 0,05) | p = 0,4 / 0,6 / 0,8 / 0,9 / 1,0 giữ 1 / 2 / 3 / 4 / 5 token | `kv_np.py`, đã chạy |
| int8 trên ma trận giả | Sai số output 0,81%; có số ngoại lai 4,84% | `quant_np.py`, đã chạy |
| int8 trên 4\_rope | 10.616.832 trọng số (77,1%), 40,5 → 10,2 MiB; val loss ước lượng tăng vài phần nghìn | Công thức; phần loss chưa đo |

## Bài tập có lời giải

Mười bốn bài, xếp từ dễ đến khó: Bài 1–5 Dễ, Bài 6–11 Vừa, Bài 12–14 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mọi con số đã được tính lại bằng Python 3.13 và NumPy 2.x trên CPU. Máy soạn bài không có PyTorch và GPU, nên code ở đây chỉ dùng thư viện chuẩn và NumPy. Bảng tốc độ ở Bài 14 đo trên CPU của máy soạn bài và có ghi rõ trong đề; số của bạn là số bench\_gen.py (Lab 8b) in ra trên máy bạn.

Số chuẩn dùng trong mọi bài, lấy từ hai bài giảng và hai lab. GPT Lab 5: N = 13.884.672, V = 8192, T = 256, L = 6, d = 384, 6 head × 64. Llama 3 8B (Bảng 3 bài Llama 3): L = 32, d = 4096, 32 head Q, 8 head KV, head\_dim 128, N ≈ 8,03 tỷ. Băng thông: RTX 5060 448 GB/s, MacBook Air M3 100 GB/s. Bảy biến thể Lab 8a có N tổng 13.884.672 / 13.879.680 / 13.868.160 / 13.769.856 / 12.590.208 / 33.833.088 / 33.833.088.

### Bài 1 (Dễ) — RMSNorm và LayerNorm: tính một vector, đếm tham số

(a) Với x = (3, −1, 1, 1), γ = 1, β = 0, bỏ qua ε, tính LayerNorm(x) và RMSNorm(x). (b) GPT Lab 5 có bao nhiêu lớp norm? Đổi hết sang RMSNorm thì bớt bao nhiêu tham số, bằng bao nhiêu phần trăm N? (c) Hỏi như (b) cho LLaMA-7B (L = 32, d = 4096). (d) Lợi về tham số nhỏ như vậy thì vì sao các model mới vẫn đổi?

Gợi ý. LayerNorm có γ và β, mỗi cái d số; RMSNorm chỉ có γ. Mỗi Block có 2 norm (ln1, ln2), cộng thêm ln\_f ở cuối.

Lời giải.

(a) LayerNorm: μ = 1, x − μ = (2, −2, 0, 0), phương sai = (4 + 4 + 0 + 0) / 4 = 2, σ = √2 ≈ 1,414. Kết quả (1,414; −1,414; 0; 0). RMSNorm: trung bình bình phương = (9 + 1 + 1 + 1) / 4 = 3, RMS = √3 ≈ 1,732. Kết quả (1,732; −0,577; 0,577; 0,577). RMSNorm không dời tâm: ba số cuối vẫn dương, tổng không về 0.

(b) 2 × 6 + 1 = 13 norm. LayerNorm: 13 × 2 × 384 = 9.984 tham số; RMSNorm: 13 × 384 = 4.992. Bớt 4.992, tức 0,036% N. Khớp dòng 2\_rms của Lab 8a: 13.884.672 − 4.992 = 13.879.680.

(c) 2 × 32 + 1 = 65 norm: 532.480 thành 266.240, bớt 266.240, chỉ 0,0040% của 6,74 tỷ.

(d) Lợi chính là tốc độ, không phải bộ nhớ: bỏ bước tính trung bình và bỏ cộng β. Bài RMSNorm báo thời gian chạy giảm khoảng 7–9% với Transformer, chất lượng tương đương (Bài giảng 1, mục 2).

```python
# b1_norm.py — RMSNorm và LayerNorm: tính một vector, rồi đếm tham số norm
import numpy as np
np.set_printoptions(precision=4, suppress=True)

def layernorm(x, eps=0.0):                       # γ = 1, β = 0
    mu = x.mean()
    return (x - mu) / np.sqrt(((x - mu) ** 2).mean() + eps)

def rmsnorm(x, eps=0.0):                         # γ = 1
    return x / np.sqrt((x ** 2).mean() + eps)

x = np.array([3.0, -1.0, 1.0, 1.0])
print("LayerNorm:", layernorm(x), "| RMSNorm:", rmsnorm(x))

def n_norm(L):                                   # 2 norm mỗi Block + 1 norm cuối
    return 2 * L + 1

for name, L, d in [("GPT Lab 5", 6, 384), ("LLaMA-7B", 32, 4096)]:
    k = n_norm(L)
    ln, rms = k * 2 * d, k * d
    print(f"{name:9s}: {k} norm | LayerNorm {ln:,} | RMSNorm {rms:,} | bot {ln - rms:,}")
print(f"ty le trong GPT Lab 5: {4992 / 13_884_672:.3%}; trong LLaMA-7B: {266_240 / 6_738_415_616:.4%}")
```

Kết quả (đã chạy):

```bash
LayerNorm: [ 1.4142 -1.4142  0.      0.    ] | RMSNorm: [ 1.7321 -0.5774  0.5774  0.5774]
GPT Lab 5: 13 norm | LayerNorm 9,984 | RMSNorm 4,992 | bot 4,992
LLaMA-7B : 65 norm | LayerNorm 532,480 | RMSNorm 266,240 | bot 266,240
ty le trong GPT Lab 5: 0.036%; trong LLaMA-7B: 0.0040%
```

Cách nhận ra RMSNorm khi đọc trọng số một model mở: mỗi norm chỉ có một tensor weight dài d, không có bias.

### Bài 2 (Dễ) — Chọn hidden cho SwiGLU để bằng MLP 4d

MLP GELU 4d của Lab 5, nếu bỏ bias, có d · 4d + 4d · d = 8d² tham số. (a) Lập phương trình tìm h để SwiGLU (ba ma trận W₁, W₃: d → h và W₂: h → d, không bias) có cùng số tham số. Tính h cho d = 384 và d = 768. (b) model\_modern.py làm tròn 8d/3 lên bội số của 64. Tính h và chênh lệch tham số so với MLP 4d khi d = 128 (preset Mac), 512 và 4096. (c) LLaMA-7B (d = 4096) dùng h = 11.008. Làm tròn lên bội số nào thì ra đúng số này?

Gợi ý. 3dh = 8d². Làm tròn lên bội số m: h = ⌈8d / (3m)⌉ · m.

Lời giải.

(a) 3dh = 8d² nên h = 8d/3 = (2/3) · 4d. d = 384: h = 1024 và 3 × 384 × 1024 = 1.179.648 = 8 × 384². d = 768: h = 2048, đúng cấu hình trong bài của Shazeer (d\_ff 3072 thành 2048).

(b) d = 128: 8d/3 = 341,33, làm tròn lên 384. SwiGLU có 3 × 128 × 384 = 147.456, nhiều hơn 131.072 của MLP 4d là 12,5%. Đây là lý do dòng 3\_swiglu của bản Mac làm N tăng (Lab 8a ghi 131.712 cho FFN GELU vì tính cả bias). d = 512: 1365,33 thành 1408, hơn 3,12%. d = 4096: 10.922,67 thành 10.944, hơn 0,20%. Bước làm tròn 64 càng lớn so với h thì chênh càng nhiều.

(c) Làm tròn lên bội số 256: ⌈10.922,67 / 256⌉ = 43, và 43 × 256 = 11.008.

```python
# b2_swiglu.py — chọn hidden h của SwiGLU để bằng tham số MLP 4d (không bias)
import math

def swiglu_hidden(d, mult=64):                   # cùng hàm với variants.py của Lab 8a
    return math.ceil(8 * d / (3 * mult)) * mult

for d in (128, 384, 512, 768, 4096):
    mlp = 8 * d * d                              # d·4d + 4d·d
    h_exact = 8 * d / 3
    h = swiglu_hidden(d)
    sw = 3 * d * h
    print(f"d={d:4d}: 8d/3 = {h_exact:9.2f} | h (boi 64) = {h:5d} | MLP 4d {mlp:>11,} | "
          f"SwiGLU {sw:>11,} | chenh {sw / mlp - 1:+.2%}")
h256 = math.ceil(8 * 4096 / (3 * 256)) * 256
print(f"d=4096, lam tron len boi 256: h = {h256} (LLaMA-7B: 11008)")
```

Kết quả (đã chạy):

```bash
d= 128: 8d/3 =    341.33 | h (boi 64) =   384 | MLP 4d     131,072 | SwiGLU     147,456 | chenh +12.50%
d= 384: 8d/3 =   1024.00 | h (boi 64) =  1024 | MLP 4d   1,179,648 | SwiGLU   1,179,648 | chenh +0.00%
d= 512: 8d/3 =   1365.33 | h (boi 64) =  1408 | MLP 4d   2,097,152 | SwiGLU   2,162,688 | chenh +3.12%
d= 768: 8d/3 =   2048.00 | h (boi 64) =  2048 | MLP 4d   4,718,592 | SwiGLU   4,718,592 | chenh +0.00%
d=4096: 8d/3 =  10922.67 | h (boi 64) = 10944 | MLP 4d 134,217,728 | SwiGLU 134,479,872 | chenh +0.20%
d=4096, lam tron len boi 256: h = 11008 (LLaMA-7B: 11008)
```

Nhớ rằng 8/3 chỉ là điểm khởi đầu: Llama 3 8B dùng h/d = 3,5, Qwen2.5-7B hơn 5. Khi đếm tham số model thật, luôn lấy intermediate\_size trong config.

### Bài 3 (Dễ) — RoPE: tính tay một phép xoay

d = 4, base 10000, q = (1, 2, 3, 4) ở vị trí m = 2. (a) Tính θ₁, θ₂ và góc xoay của mỗi cặp. (b) Xoay theo cách của RoFormer (Bài giảng 1): cặp (q₁, q₂) và (q₃, q₄). (c) Xoay theo cách "rotate half" của model\_modern.py (Lab 8a): cặp (q₁, q₃) và (q₂, q₄). (d) Kiểm độ dài vector trước và sau.

Gợi ý. θᵢ = 10000^(−2(i−1)/d), góc của cặp i là m · θᵢ. Cặp (a, b) xoay góc φ thành (a cos φ − b sin φ, a sin φ + b cos φ). Dùng cos 2 ≈ −0,4161; sin 2 ≈ 0,9093; cos 0,02 ≈ 0,9998; sin 0,02 ≈ 0,0200.

Lời giải.

(a) θ₁ = 10000⁰ = 1, θ₂ = 10000^(−1/2) = 0,01. Góc: 2 × 1 = 2 rad và 2 × 0,01 = 0,02 rad.

(b) Cặp (1, 2), góc 2: (1 × (−0,4161) − 2 × 0,9093; 1 × 0,9093 + 2 × (−0,4161)) = (−2,2347; 0,0770). Cặp (3, 4), góc 0,02: (3 × 0,9998 − 4 × 0,0200; 3 × 0,0200 + 4 × 0,9998) = (2,9194; 4,0592). Kết quả (−2,2347; 0,0770; 2,9194; 4,0592).

(c) Cặp (q₁, q₃) = (1, 3), góc 2: (1 × (−0,4161) − 3 × 0,9093; 1 × 0,9093 + 3 × (−0,4161)) = (−3,1440; −0,3391), đặt vào chiều 1 và 3. Cặp (q₂, q₄) = (2, 4), góc 0,02: (2 × 0,9998 − 4 × 0,0200; 2 × 0,0200 + 4 × 0,9998) = (1,9196; 4,0392), đặt vào chiều 2 và 4. Kết quả (−3,1440; 1,9196; −0,3391; 4,0392).

(d) |q| = √(1 + 4 + 9 + 16) = √30 ≈ 5,4772, sau khi xoay vẫn 5,4772 ở cả hai cách. Hai cách ra hai vector khác nhau, nên trọng số train bằng cách này không chạy đúng bằng code cách kia; tính chất tương đối thì cả hai đều có (Bài 10 kiểm).

```python
# b3_rope_tay.py — xoay q = (1, 2, 3, 4) ở vị trí m = 2 bằng RoPE, d = 4, base 10000
import numpy as np
np.set_printoptions(precision=4, suppress=True)

q, m, d = np.array([1.0, 2.0, 3.0, 4.0]), 2, 4
theta = 10000.0 ** (-np.arange(0, d, 2) / d)          # (1, 0.01)
ang = m * theta
print("theta =", theta, "| goc =", ang, "| cos =", np.cos(ang), "| sin =", np.sin(ang))

# (a) kiểu RoFormer (Bài giảng 1): cặp (x1, x2), (x3, x4)
def rope_interleave(x, m):
    out = x.copy()
    for i in range(d // 2):
        a, b = x[2 * i], x[2 * i + 1]
        c, s = np.cos(m * theta[i]), np.sin(m * theta[i])
        out[2 * i], out[2 * i + 1] = a * c - b * s, a * s + b * c
    return out

# (b) kiểu "rotate half" (model_modern.py của Lab 8a): cặp (x1, x3), (x2, x4)
def rope_half(x, m):
    x1, x2 = x[:d // 2], x[d // 2:]
    c, s = np.cos(m * theta), np.sin(m * theta)
    return np.concatenate([x1 * c - x2 * s, x1 * s + x2 * c])

for name, f in [("RoFormer   ", rope_interleave), ("rotate-half", rope_half)]:
    r = f(q, m)
    print(f"{name}: R q = {r} | |q| = {np.linalg.norm(q):.4f}, |Rq| = {np.linalg.norm(r):.4f}")
```

Kết quả (đã chạy):

```bash
theta = [1.   0.01] | goc = [2.   0.02] | cos = [-0.4161  0.9998] | sin = [0.9093 0.02  ]
RoFormer   : R q = [-2.2347  0.077   2.9194  4.0592] | |q| = 5.4772, |Rq| = 5.4772
rotate-half: R q = [-3.144   1.9196 -0.3391  4.0392] | |q| = 5.4772, |Rq| = 5.4772
```

### Bài 4 (Dễ) — Bộ nhớ KV cache cho MHA, GQA, MQA

(a) GPT Lab 5, 256 token, bf16: tính KV cache khi có 6 cặp K, V (MHA), 2 cặp (GQA, như biến thể 5\_gqa) và 1 cặp (MQA). (b) Llama 3 8B ở 32.768 token, bf16: tính KiB mỗi token và GiB cả chuỗi cho MHA 32 cặp, GQA 8 cặp (cấu hình thật), MQA 1 cặp. (c) GQA, 32.768 token, 4 người dùng cùng lúc: cache tốn bao nhiêu, so với 15 GiB trọng số bf16? (d) GQA tiết kiệm bao nhiêu lần so với MHA, viết theo số head?

Gợi ý. Bytes = 2 (K và V) × L × n\_kv × hs × S × B × byte mỗi số. Số head Q không có trong công thức. 1 MiB = 2²⁰ byte, 1 GiB = 2³⁰ byte.

Lời giải.

(a) MHA: 2 × 6 × 6 × 64 × 256 × 2 = 2.359.296 byte = 2,25 MiB. GQA 2 cặp: 786.432 byte = 0,75 MiB. MQA: 393.216 byte = 0,375 MiB. Khớp kv\_mem.py của Lab 8b.

(b) Mỗi token với GQA: 2 × 32 × 8 × 128 × 2 = 131.072 byte = 128 KiB; nhân 32.768 token ra 4 GiB. MHA: 512 KiB mỗi token, 16 GiB. MQA: 16 KiB mỗi token, 0,5 GiB.

(c) 4 × 4 GiB = 16 GiB, lớn hơn cả 15 GiB trọng số. Khi phục vụ nhiều người với ngữ cảnh dài, cache là thứ đầy VRAM trước.

(d) Tỉ lệ là n\_head / n\_kv: 6 / 2 = 3 lần với GPT Lab 5, 32 / 8 = 4 lần với Llama 3 8B.

```python
# b4_kv.py — bộ nhớ KV cache = 2 · L · n_kv · hs · S · B · byte, cho MHA, GQA, MQA
def kv_bytes(L, n_kv, hs, S, B=1, nbytes=2):
    return 2 * L * n_kv * hs * S * B * nbytes

print("GPT Lab 5 (L=6, 6 head x 64), S=256, bf16:")
for name, kv in [("MHA 6", 6), ("GQA 2", 2), ("MQA 1", 1)]:
    b = kv_bytes(6, kv, 64, 256)
    print(f"  {name}: {b:>9,} byte = {b / 2**20:.3f} MiB")
print("Llama 3 8B (L=32, 32 head Q x 128), S=32768, bf16:")
for name, kv in [("MHA 32", 32), ("GQA 8", 8), ("MQA 1", 1)]:
    b = kv_bytes(32, kv, 128, 32768)
    print(f"  {name}: {kv_bytes(32, kv, 128, 1) // 1024:3d} KiB/token -> {b / 2**30:6.3f} GiB")
b = kv_bytes(32, 8, 128, 32768, B=4)
print(f"Llama 3 8B GQA, S=32768, B=4: {b / 2**30:.0f} GiB")
```

Kết quả (đã chạy):

```bash
GPT Lab 5 (L=6, 6 head x 64), S=256, bf16:
  MHA 6: 2,359,296 byte = 2.250 MiB
  GQA 2:   786,432 byte = 0.750 MiB
  MQA 1:   393,216 byte = 0.375 MiB
Llama 3 8B (L=32, 32 head Q x 128), S=32768, bf16:
  MHA 32: 512 KiB/token -> 16.000 GiB
  GQA 8: 128 KiB/token ->  4.000 GiB
  MQA 1:  16 KiB/token ->  0.500 GiB
Llama 3 8B GQA, S=32768, B=4: 16 GiB
```

### Bài 5 (Dễ) — Top-p: tính tay tập token được giữ

Sáu token có id 0 đến 5, xác suất sau softmax (đã chia temperature) là (0,10; 0,42; 0,03; 0,25; 0,05; 0,15). (a) Với top\_p = 0,8, giữ những token nào, xác suất mới là bao nhiêu? (b) Làm lại với top\_p = 0,5 và 0,9. (c) Một bạn quên sắp xếp, cộng dồn theo thứ tự id. Với top\_p = 0,8, bản sai giữ những token nào, và sai ở đâu?

Gợi ý. Sắp xếp giảm dần trước. Một token được giữ khi tổng xác suất của các token đứng TRƯỚC nó còn nhỏ hơn p; đây là điều kiện (cumsum − p) < top\_p trong chon\_token của Lab 8b.

Lời giải. Sắp giảm dần: 0,42 (id 1), 0,25 (id 3), 0,15 (id 5), 0,10 (id 0), 0,05 (id 4), 0,03 (id 2). Tổng các token đứng trước lần lượt là 0; 0,42; 0,67; 0,82; 0,92; 0,97.

(a) top\_p = 0,8: giữ id 1, 3, 5 (tổng trước 0; 0,42; 0,67 đều < 0,8). Token id 0 có tổng trước 0,82 ≥ 0,8 nên bị bỏ. Chia cho 0,82: 0,512; 0,305; 0,183.

(b) top\_p = 0,5: giữ id 1 và 3, chia cho 0,67: 0,627 và 0,373. top\_p = 0,9: giữ thêm id 0, chia cho 0,92: 0,457; 0,272; 0,163; 0,109.

(c) Cộng dồn theo id: tổng trước là 0; 0,10; 0,52; 0,55; 0,80; 0,85. Bản sai giữ id 0, 1, 2, 3: nó giữ token id 2 (0,03, thấp nhất) và bỏ token id 5 (0,15, cao thứ ba). Tập giữ lại phụ thuộc thứ tự token trong vocab, không phụ thuộc xác suất. Với top\_p = 0,9, bản sai giữ cả 6 token, bộ lọc mất tác dụng.

```python
# b5_topp.py — top-p trên 6 token, xác suất KHÔNG xếp sẵn theo thứ tự
import numpy as np
np.set_printoptions(precision=4, suppress=True)

p = np.array([0.10, 0.42, 0.03, 0.25, 0.05, 0.15])          # token 0..5

def top_p_dung(p, top_p):
    order = np.argsort(-p)                                   # xếp giảm dần TRƯỚC
    before = np.cumsum(p[order]) - p[order]                  # tổng các token đứng trước
    keep = order[before < top_p]
    q = np.zeros_like(p); q[keep] = p[keep]
    return sorted(keep.tolist()), q / q.sum()

def top_p_sai(p, top_p):                                     # quên xếp: cộng dồn theo id token
    before = np.cumsum(p) - p
    keep = np.nonzero(before < top_p)[0]
    q = np.zeros_like(p); q[keep] = p[keep]
    return keep.tolist(), q / q.sum()

for tp in (0.5, 0.8, 0.9):
    k, q = top_p_dung(p, tp)
    ks, qs = top_p_sai(p, tp)
    print(f"top_p={tp}: dung giu {k} -> {q} | quen xep giu {ks}")
```

Kết quả (đã chạy):

```bash
top_p=0.5: dung giu [1, 3] -> [0.     0.6269 0.     0.3731 0.     0.    ] | quen xep giu [0, 1]
top_p=0.8: dung giu [1, 3, 5] -> [0.     0.5122 0.     0.3049 0.     0.1829] | quen xep giu [0, 1, 2, 3]
top_p=0.9: dung giu [0, 1, 3, 5] -> [0.1087 0.4565 0.     0.2717 0.     0.163 ] | quen xep giu [0, 1, 2, 3, 4, 5]
```

Trong torch, chon\_token làm đúng việc này bằng torch.sort rồi scatter để đưa logits đã lọc về đúng thứ tự id. Quên scatter cũng là một lỗi: token được chọn là vị trí trong danh sách đã sắp, không phải id thật.

### Bài 6 (Vừa) — MoE: tham số tổng và tham số active của Mixtral

Config của Mixtral 8x7B: d = 4096, L = 32, V = 32.000, h = 14.336 mỗi expert, 32 head Q, 8 head KV, head\_dim 128, E = 8 expert, k = 2 mỗi token, không dùng chung embedding với lm\_head. (a) Tính tham số một expert, attention mỗi lớp và phần dùng chung (attention, router, norm, embedding, lm\_head). (b) Tính N tổng và N active. (c) Cần bao nhiêu GB để chứa trọng số ở bf16? Mỗi token sinh ra tốn khoảng bao nhiêu FLOP? (d) Kiểm lại hai dòng MoE của Lab 8a: 33.833.088 tổng, 12.599.424 active (top-1) và 19.677.312 active (top-2). (e) Vì sao tên "8x7B" không có nghĩa là 56 tỷ?

Gợi ý. Chỉ FFN bị nhân E lần. N\_tổng = N\_chung + L · E · N\_expert, N\_active = N\_chung + L · k · N\_expert. Khi sinh, FLOP mỗi token ≈ 2 · N\_active (tuần 11).

Lời giải.

(a) Một expert SwiGLU: 3 × 4096 × 14.336 = 176.160.768. Attention: Q và O mỗi cái 4096 × 4096, K và V mỗi cái 4096 × (8 × 128) = 4096 × 1024, cộng 41.943.040. Phần dùng chung: 32 × (41.943.040 + router 4096 × 8 + 2 norm 2 × 4096) + norm cuối 4096 + 2 × 32.000 × 4096 = 1.605.636.096 ≈ 1,61 tỷ.

(b) Tổng: 1,61 + 32 × 8 × 176.160.768 (= 45,10 tỷ) = 46,70 tỷ. Active: 1,61 + 32 × 2 × 176.160.768 (= 11,27 tỷ) = 12,88 tỷ, tức 27,6% tổng.

(c) Chứa trọng số: 46,70 × 10⁹ × 2 ≈ 93,4 GB, vì mọi expert phải nằm sẵn trong bộ nhớ (token sau có thể chọn bất kỳ expert nào). Tính toán: ≈ 2 × 12,88 = 25,8 GFLOP mỗi token, như một model dense 13 tỷ.

(d) Lab 8a, d = 384, L = 6, n\_kv = 2, RoPE, RMSNorm, proj của attention có bias, SwiGLU h = 1024 (1.179.648 tham số một expert). Phần chung mỗi Block: 2 × 384 + qkv 384 × 640 + proj 384 × 384 + 384 + router 384 × 4 = 395.904; nhân 6, cộng ln\_f 384 và tok\_emb 8192 × 384 ra 5.521.536. Tổng: 5.521.536 + 6 × 4 × 1.179.648 = 33.833.088. Active top-1: 5.521.536 + 6 × 1.179.648 = 12.599.424; top-2: 19.677.312. Cả ba khớp Bước 2 của Lab 8a.

(e) Attention, embedding, lm\_head và norm không bị nhân 8, chỉ FFN bị nhân.

```python
# b6_moe.py — Mixtral 8x7B: tham số tổng và active từ config.json; rồi biến thể 6_moe_k1 của Lab 8a
d, L, V, h, n_q, n_kv, hd, E, k = 4096, 32, 32000, 14336, 32, 8, 128, 8, 2
attn = 2 * d * n_q * hd + 2 * d * n_kv * hd          # Wq, Wo + Wk, Wv (không bias)
expert = 3 * d * h                                   # một SwiGLU
shared = L * (attn + d * E + 2 * d) + d + 2 * V * d  # attention, router, 2 norm mỗi lớp, norm cuối, emb + lm_head
N_tot = shared + L * E * expert
N_act = shared + L * k * expert
print(f"1 expert = {expert:,} | attn/lop = {attn:,} | phan dung chung = {shared / 1e9:.2f} ty")
print(f"Mixtral: tong {N_tot / 1e9:.2f} ty, active {N_act / 1e9:.2f} ty, ty le {N_act / N_tot:.1%}")
print(f"bf16: bo nho trong so {2 * N_tot / 1e9:.1f} GB | FLOP/token ~ 2 x active = {2 * N_act / 1e9:.1f} GFLOP")

# Lab 8a, biến thể 6: d=384, L=6, 4 expert SwiGLU h = 1024, n_kv=2, RoPE, proj có bias
d, L, V, hs = 384, 6, 8192, 64
ffn1 = 3 * d * 1024
attn = d * (d + 2 * 2 * hs) + d * d + d
block_shared = 2 * d + attn + d * 4                  # 2 RMSNorm + attention + router 4 expert
base = L * block_shared + d + V * d                  # + ln_f + tok_emb (dùng chung lm_head)
for E, k in [(4, 1), (4, 2)]:
    print(f"Lab 8a E={E} top-{k}: tong {base + L * E * ffn1:,}, active {base + L * k * ffn1:,}")
```

Kết quả (đã chạy):

```bash
1 expert = 176,160,768 | attn/lop = 41,943,040 | phan dung chung = 1.61 ty
Mixtral: tong 46.70 ty, active 12.88 ty, ty le 27.6%
bf16: bo nho trong so 93.4 GB | FLOP/token ~ 2 x active = 25.8 GFLOP
Lab 8a E=4 top-1: tong 33,833,088, active 12,599,424
Lab 8a E=4 top-2: tong 33,833,088, active 19,677,312
```

Quy tắc nhớ: tổng quyết định VRAM, active quyết định FLOPs. Dùng nhầm N active để ước VRAM là một lỗi trong bảng Lỗi thường gặp.

### Bài 7 (Vừa) — Tính aux loss khi router lệch

Một lớp MoE có 4 expert, top-1, một batch 8 token. Router cho 6 token xác suất (0,7; 0,1; 0,1; 0,1), token thứ 7 cho (0,1; 0,4; 0,2; 0,3), token thứ 8 cho (0,1; 0,2; 0,4; 0,3). (a) Tính f, P và aux = E · Σ fᵢPᵢ theo đúng cách lớp MoE của model\_modern.py tính. Với aux\_coef = 0,01, loss train cộng thêm bao nhiêu? (b) So với trường hợp chia đều và trường hợp dồn hết 8 token vào expert 0 với xác suất 0,97. (c) Đạo hàm của aux theo Pᵢ là gì? Nó đẩy router theo hướng nào, và vì sao gradient không đi qua f?

Gợi ý. fᵢ = số token có argmax là i, chia cho 8. Pᵢ = trung bình cột i. model\_modern.py lưu aux = E · Σ fᵢPᵢ và nhân aux\_coef sau; công thức của Switch gộp α vào (α · N · Σ fᵢPᵢ), hai cách cùng giá trị.

Lời giải.

(a) Argmax: expert 0 nhận 6 token, expert 1 và 2 mỗi cái 1, expert 3 không nhận token nào. f = (0,75; 0,125; 0,125; 0). P₀ = (6 × 0,7 + 0,1 + 0,1) / 8 = 0,55; P₁ = (0,6 + 0,4 + 0,2) / 8 = 0,15; P₂ = 0,15; P₃ = (0,6 + 0,3 + 0,3) / 8 = 0,15. Σ fᵢPᵢ = 0,4125 + 0,01875 + 0,01875 + 0 = 0,45. aux = 4 × 0,45 = 1,8. Loss train cộng thêm 0,01 × 1,8 = 0,018.

(b) Chia đều: f = P = (0,25; 0,25; 0,25; 0,25), aux = 4 × 4 × 0,0625 = 1. Dồn hết: f = (1; 0; 0; 0), P₀ = 0,97, aux = 4 × 0,97 = 3,88, sát trần E = 4. Cột aux trong train\_log.csv của Lab 8a đọc theo thang này: gần 1 là tốt, tiến về 4 là router đang dồn token.

(c) ∂aux / ∂Pᵢ = E · fᵢ = (3; 0,5; 0,5; 0). Giảm loss nghĩa là giảm P₀ mạnh nhất, tức bớt xác suất cho expert đang quá tải. f là phép đếm argmax: đổi logit một chút thì f thường không đổi, nên đạo hàm bằng 0 hầu khắp nơi; code dùng one\_hot cho f, không có gradient.

```python
# b7_aux.py — aux loss E · Σ f_i · P_i (như MoE của model_modern.py, top-1) khi router lệch
import numpy as np
np.set_printoptions(precision=4, suppress=True)

def aux(probs, k=1):
    n, E = probs.shape
    idx = np.argsort(-probs, axis=1)[:, :k]                 # top-k
    f = np.bincount(idx.ravel(), minlength=E) / idx.size    # tỉ lệ lượt gửi tới mỗi expert
    P = probs.mean(0)                                       # xác suất router trung bình
    return E * (f * P).sum(), f, P

lech = np.array([[0.7, 0.1, 0.1, 0.1]] * 6 +               # 6 token chọn expert 0
                [[0.1, 0.4, 0.2, 0.3],                      # 1 token chọn expert 1
                 [0.1, 0.2, 0.4, 0.3]])                     # 1 token chọn expert 2
a, f, P = aux(lech)
print(f"lech : f = {f}, P = {P}, aux = {a:.4f}, aux_coef*aux = {0.01 * a:.4f}")
print(f"       d(aux)/dP = E*f = {4 * f}  (lon nhat o expert 0)")
deu = np.tile(np.eye(4) * 0.7 + 0.075, (2, 1))              # mỗi expert đúng 2 token
a, f, P = aux(deu)
print(f"deu  : f = {f}, P = {P}, aux = {a:.4f}")
sap = np.array([[0.97, 0.01, 0.01, 0.01]] * 8)               # dồn hết, router rất chắc
a, f, P = aux(sap)
print(f"don  : f = {f}, P = {P}, aux = {a:.4f} (tran E = 4)")
```

Kết quả (đã chạy):

```bash
lech : f = [0.75  0.125 0.125 0.   ], P = [0.55 0.15 0.15 0.15], aux = 1.8000, aux_coef*aux = 0.0180
       d(aux)/dP = E*f = [3.  0.5 0.5 0. ]  (lon nhat o expert 0)
deu  : f = [0.25 0.25 0.25 0.25], P = [0.25 0.25 0.25 0.25], aux = 1.0000
don  : f = [1. 0. 0. 0.], P = [0.97 0.01 0.01 0.01], aux = 3.8800 (tran E = 4)
```

0,018 là nhỏ so với loss cross-entropy cỡ 4: aux\_coef 0,01 được chọn để kéo tải về đều mà không lấn mục tiêu chính.

### Bài 8 (Vừa) — Trần token/giây khi decode trên RTX 5060 và M3

Decode cho một chuỗi bị giới hạn bởi băng thông bộ nhớ. Tính trần token/giây trên RTX 5060 (448 GB/s) và MacBook Air M3 (100 GB/s). (a) GPT Lab 5 ở bf16, không tính cache và có cộng KV cache 255 token. (b) Llama 3 8B ở 4,5 bit mỗi trọng số: không cache, rồi cộng cache 8192 token (1 GiB) và 32.768 token (4 GiB) ở cuối chuỗi. (c) Qwen3-30B-A3B ở 4,5 bit, mỗi token chỉ đọc 3,35 tỷ tham số active: trần là bao nhiêu, và vì sao nó vẫn không chạy được trên RTX 5060? (d) Vì sao tốc độ thật của GPT Lab 5 thấp hơn trần rất nhiều?

Gợi ý. token/giây ≤ BW / (W + M\_KV(T)) (Bài giảng 2, mục 4). Băng thông tính theo GB = 10⁹ byte; 1 GiB = 1,074 GB.

Lời giải.

(a) W = 13.884.672 × 2 ≈ 27,8 MB. Trần: 448 × 10⁹ / 27,77 × 10⁶ ≈ 16.133 token/giây trên RTX 5060, 3.601 trên M3. KV 255 token: 2 × 6 × 6 × 64 × 255 × 2 = 2.350.080 byte, tổng 30,1 MB, trần còn 14.874 và 3.320.

(b) 8,03 × 10⁹ × 4,5 / 8 ≈ 4,52 GB: 99,2 và 22,1 token/giây. Cộng 1 GiB cache: 5,59 GB, còn 80,1 và 17,9. Cộng 4 GiB: 8,81 GB, còn 50,8 và 11,3. Ngữ cảnh dài làm decode chậm đi gần một nửa, vì mỗi bước phải đọc cả cache. (Ở 32.768 token, 4,21 GiB trọng số cộng 4 GiB cache cũng đã vượt 8 GiB, xem Bài 12.)

(c) 3,35 × 10⁹ × 4,5 / 8 ≈ 1,88 GB mỗi token: trần 237,7 token/giây trên RTX 5060, 53,1 trên M3. Nhưng model phải chứa cả 30,53 tỷ tham số: 16,0 GiB ở 4,5 bit, không vừa 8 GB của RTX 5060. MacBook Air M3 bản 24 GB thì chứa được (16,0 + 2 GiB chừa theo giả định của Bài giảng 2 mục 10 ≤ 24), và ở đó MoE cho tốc độ của một model 3 tỷ.

(d) Model quá nhỏ: mỗi bước decode chỉ đọc 28 MB, nên thời gian do chi phí gọi kernel và Python quyết định, không phải băng thông (Tuần 11, mục 5). Bài 14 cho thấy điều đó bằng số đo.

```python
# b8_tok_s.py — trần token/giây khi decode 1 chuỗi: BW / (byte trọng số + byte KV cache)
GiB = 2 ** 30
BW = {"RTX 5060": 448e9, "M3": 100e9}

def tran(w_bytes, kv_bytes=0):
    return {k: bw / (w_bytes + kv_bytes) for k, bw in BW.items()}

def show(name, w, kv=0):
    t = tran(w, kv)
    print(f"{name:44s} doc {(w + kv) / 1e9:6.2f} GB/token -> RTX 5060 <= {t['RTX 5060']:7.1f} | M3 <= {t['M3']:6.1f} tok/s")

show("Lab 5 GPT, bf16", 13_884_672 * 2)
show("Lab 5 GPT, bf16 + KV 255 token", 13_884_672 * 2, 2 * 6 * 6 * 64 * 255 * 2)
N8 = 8.03e9
show("Llama 3 8B, Q4_K 4,5 bit", N8 * 4.5 / 8)
show("Llama 3 8B, 4,5 bit + KV 8192 (1 GiB)", N8 * 4.5 / 8, 1 * GiB)
show("Llama 3 8B, 4,5 bit + KV 32768 (4 GiB)", N8 * 4.5 / 8, 4 * GiB)
# MoE: mỗi token chỉ đọc expert được chọn, nhưng phải CHỨA mọi expert
show("Qwen3-30B-A3B, 4,5 bit, doc 3,35 ty active", 3.35e9 * 4.5 / 8)
print(f"Qwen3-30B-A3B 4,5 bit phai chua: {30.53e9 * 4.5 / 8 / GiB:.1f} GiB")
```

Kết quả (đã chạy):

```bash
Lab 5 GPT, bf16                              doc   0.03 GB/token -> RTX 5060 <= 16132.9 | M3 <= 3601.1 tok/s
Lab 5 GPT, bf16 + KV 255 token               doc   0.03 GB/token -> RTX 5060 <= 14874.1 | M3 <= 3320.1 tok/s
Llama 3 8B, Q4_K 4,5 bit                     doc   4.52 GB/token -> RTX 5060 <=    99.2 | M3 <=   22.1 tok/s
Llama 3 8B, 4,5 bit + KV 8192 (1 GiB)        doc   5.59 GB/token -> RTX 5060 <=    80.1 | M3 <=   17.9 tok/s
Llama 3 8B, 4,5 bit + KV 32768 (4 GiB)       doc   8.81 GB/token -> RTX 5060 <=    50.8 | M3 <=   11.3 tok/s
Qwen3-30B-A3B, 4,5 bit, doc 3,35 ty active   doc   1.88 GB/token -> RTX 5060 <=   237.7 | M3 <=   53.1 tok/s
Qwen3-30B-A3B 4,5 bit phai chua: 16.0 GiB
```

Các số này là trần, chưa tính chi phí phụ. Đạt một phần lớn của trần đã là tốt (Bài giảng 2, Hiểu lầm thường gặp); đo được hơn trần là dấu hiệu bấm giờ sai.

### Bài 9 (Vừa) — Lượng tử hóa int8 absmax: tính tay rồi kiểm bằng code

(a) Lượng tử hóa int8 đối xứng (absmax, một scale) 8 số w = (0,12; −0,50; 0,31; 0,07; −0,02; 0,26; 0,40; −0,15). Tính scale, q, w' và sai số lớn nhất. (b) Thay −0,50 bằng một outlier −8,0. Lượng tử hóa lại bằng một scale cho cả vector, rồi bằng 2 nhóm 4 số (mỗi nhóm một scale). Những số nào bị làm tròn thô, sai số tương đối của 7 số còn lại là bao nhiêu? (c) Mỗi scale lưu bằng fp16 (16 bit). Tính số bit thật mỗi trọng số với nhóm 4, 32, 128.

Gợi ý. s = max|w| / 127, q = round(w / s), w' = q · s, và |w' − w| ≤ s / 2. Bit mỗi số = 8 + 16 / g.

Lời giải.

(a) s = 0,50 / 127 ≈ 0,0039370. w / s = (30,48; −127; 78,74; 17,78; −5,08; 66,04; 101,6; −38,1), làm tròn ra q = (30; −127; 79; 18; −5; 66; 102; −38). w' = (0,11811; −0,5; 0,31102; 0,07087; −0,01969; 0,25984; 0,40157; −0,14961). Sai lớn nhất 0,00189 ở số 0,12, dưới s / 2 = 0,00197.

(b) Một scale: s = 8 / 127 ≈ 0,0630, q = (2; −127; 5; 1; 0; 4; 6; −2). Số −0,02 thành 0, số 0,07 thành 0,063; sai số tương đối của 7 số bình thường là 6,7%. Hai nhóm 4: nhóm đầu chứa outlier nên vẫn có s ≈ 0,0630; nhóm sau có s = 0,40 / 127 ≈ 0,00315, q = (−6; 83; 127; −48). Sai số còn 1,8%, và gần hết phần sai đến từ nhóm có outlier: outlier chỉ làm hỏng nhóm của nó.

(c) Nhóm 4: 12 bit; nhóm 32: 8,5 bit; nhóm 128: 8,125 bit. Nhóm càng nhỏ càng chính xác nhưng càng tốn bit. Block 32 là mức Q8\_0 và Q4\_0 của GGUF dùng (Bài giảng 2, mục 7).

```python
# b9_int8.py — int8 absmax: tính tay 8 số, rồi thêm một outlier và so cả tensor với chia nhóm
import numpy as np
np.set_printoptions(precision=5, suppress=True)

def q_absmax(w, bits=8):
    qmax = 2 ** (bits - 1) - 1
    s = np.abs(w).max(axis=-1, keepdims=True) / qmax
    q = np.clip(np.round(w / s), -qmax, qmax)
    return q, s

w = np.array([0.12, -0.50, 0.31, 0.07, -0.02, 0.26, 0.40, -0.15])
q, s = q_absmax(w)
print(f"scale = {s[0]:.7f} | w/s = {np.round(w / s, 2)}")
print("q =", q.astype(int), "| w' =", q * s)
print(f"max|loi| = {np.abs(q * s - w).max():.5f} <= scale/2 = {s[0] / 2:.5f}")

w2 = w.copy(); w2[1] = -8.0                             # một outlier
for name, g in [("ca vector (1 scale)", 8), ("nhom 4 (2 scale)  ", 4)]:
    q, s = q_absmax(w2.reshape(-1, g))
    wq = (q * s).ravel()
    nho = np.abs(w2) < 1                                # 7 số "bình thường"
    rel = np.linalg.norm(wq[nho] - w2[nho]) / np.linalg.norm(w2[nho])
    print(f"outlier -8, {name}: q = {q.ravel().astype(int)} | loi tuong doi 7 so con lai = {rel:.1%}")
for g in (4, 32, 128):
    print(f"int8 + 1 scale fp16 moi nhom {g:3d}: {8 + 16 / g:.3f} bit/so")
```

Kết quả (đã chạy):

```bash
scale = 0.0039370 | w/s = [  30.48 -127.     78.74   17.78   -5.08   66.04  101.6   -38.1 ]
q = [  30 -127   79   18   -5   66  102  -38] | w' = [ 0.11811 -0.5      0.31102  0.07087 -0.01969  0.25984  0.40157 -0.14961]
max|loi| = 0.00189 <= scale/2 = 0.00197
outlier -8, ca vector (1 scale): q = [   2 -127    5    1    0    4    6   -2] | loi tuong doi 7 so con lai = 6.7%
outlier -8, nhom 4 (2 scale)  : q = [   2 -127    5    1   -6   83  127  -48] | loi tuong doi 7 so con lai = 1.8%
int8 + 1 scale fp16 moi nhom   4: 12.000 bit/so
int8 + 1 scale fp16 moi nhom  32: 8.500 bit/so
int8 + 1 scale fp16 moi nhom 128: 8.125 bit/so
```

Cùng hiện tượng ở cỡ lớn: trong s7\_quant.py của Bài giảng 2, int8 cả tensor sai 5,6%, theo hàng còn 1,1%; quant\_np.py của Lab 8b thêm một outlier mỗi hàng làm sai số đầu ra tăng từ 0,81% lên 4,84%.

### Bài 10 (Vừa) — Code numpy chứng minh tính chất tương đối của RoPE

Viết code numpy (hs = 64, base 10000) để kiểm: (a) với cả hai cách ghép cặp (RoFormer và rotate-half), dịch cả m và n thêm s = 1, 100, 5000 thì q·k không đổi; (b) dạng ma trận R\_mᵀ R\_n = R\_(n−m); (c) position embedding học được, cộng vào x, thì không có tính chất này; (d) xoay q theo cách này mà k theo cách kia thì tính chất mất; (e) với attention cả chuỗi 6 token, dịch cả chuỗi sang vị trí 50–55 thì đầu ra không đổi khi chỉ xoay q, k, nhưng đổi nếu xoay cả v.

Gợi ý. Dùng công thức x ⊗ cos + x\_rot ⊗ sin. Để lấy ma trận R\_m, xoay từng vector đơn vị e\_j rồi xếp thành cột. So số bằng sai lệch lớn nhất: cỡ 1e-12 là làm tròn float64, cỡ 1 trở lên là khác thật.

Lời giải. Code dưới đây làm cả năm phần. Cách đọc kết quả:

(a) Cả hai cách lệch tối đa cỡ 8e-13 trên 71 cặp (m, n) và ba khoảng dịch, kể cả vị trí 5000: điểm attention chỉ phụ thuộc m − n. Sai lệch lớn hơn 1e-14 của test\_np.py chỉ vì góc ở vị trí 5000 lớn, làm tròn cos, sin kém hơn.

(b) |R₅ᵀR₁₂ − R₇| cỡ 4e-16: đúng đẳng thức của RoFormer.

(c) Cùng khoảng cách 2 mà (3, 1) cho −10,74, (103, 101) cho −16,17: với pos\_emb, q·k chứa cả vị trí tuyệt đối.

(d) Trộn hai cách: −7,86 và −0,80. Đây là điều xảy ra khi nạp trọng số train theo một cách vào code dùng cách kia mà không đổi thứ tự cột W\_q, W\_k.

(e) Chỉ xoay q, k: đầu ra lệch 8e-16 khi dịch cả chuỗi. Xoay cả v: lệch 4,6, tức giá trị được trộn vào residual bị "đóng dấu" vị trí tuyệt đối. test\_np.py và check\_cache.py không bắt được lỗi này, vì chúng chỉ kiểm q·k và kiểm cache tự khớp với chính nó; phải đọc code, hoặc chạy phép thử (e).

```python
# b10_rope_np.py — chứng minh bằng số: với RoPE, q·k chỉ phụ thuộc m − n
import numpy as np
rng = np.random.default_rng(0)
hs, base = 64, 10000.0
theta = base ** (-np.arange(0, hs, 2) / hs)                 # (hs/2,)

def rope_inter(x, pos):                                      # RoFormer: cặp (0,1), (2,3), ...
    a = np.multiply.outer(np.atleast_1d(pos).astype(float), theta)   # (T, hs/2)
    c, s = np.repeat(np.cos(a), 2, -1), np.repeat(np.sin(a), 2, -1)
    xr = np.empty_like(x); xr[..., 0::2], xr[..., 1::2] = -x[..., 1::2], x[..., 0::2]
    return x * c + xr * s

def rope_half(x, pos):                                       # model_modern.py: cặp (i, i + hs/2)
    a = np.multiply.outer(np.atleast_1d(pos).astype(float), theta)
    c, s = np.cos(a), np.sin(a)
    x1, x2 = x[..., :hs // 2], x[..., hs // 2:]
    return np.concatenate([x1 * c - x2 * s, x1 * s + x2 * c], -1)

q, k = rng.normal(size=hs), rng.normal(size=hs)
cap = [(m, n) for m in range(0, 50, 7) for n in range(0, m + 1, 3)]
for name, f in [("RoFormer   ", rope_inter), ("rotate-half", rope_half)]:
    lech = max(abs(f(q, m)[0] @ f(k, n)[0] - f(q, m + s)[0] @ f(k, n + s)[0])
               for m, n in cap for s in (1, 100, 5000))
    print(f"(a) {name}: lech lon nhat khi dich ca hai vi tri = {lech:.1e}")

# (b) ma trận: R_m^T R_n = R_(n-m)
R = lambda m: rope_inter(np.eye(hs), np.full(hs, m)).T        # cột j = R e_j
print(f"(b) |R_5^T R_12 - R_7| max = {np.abs(R(5).T @ R(12) - R(7)).max():.1e}")

# (c) pos_emb học được, cộng vào x: điểm phụ thuộc vị trí tuyệt đối
P = rng.normal(0, 0.5, (6000, hs))
d1 = (q + P[3]) @ (k + P[1]); d2 = (q + P[103]) @ (k + P[101])
print(f"(c) pos_emb cong: (3,1) -> {d1:.4f} | (103,101) -> {d2:.4f}")

# (d) q xoay kiểu này, k xoay kiểu kia: mất tính tương đối
d1 = rope_inter(q, 3)[0] @ rope_half(k, 1)[0]; d2 = rope_inter(q, 103)[0] @ rope_half(k, 101)[0]
print(f"(d) tron hai kieu: (3,1) -> {d1:.4f} | (103,101) -> {d2:.4f}")

# (e) attention cả chuỗi, dịch cả chuỗi đi 50 vị trí: RoPE chỉ trên q, k thì đầu ra không đổi
T = 6
Q, K, Vv = rng.normal(size=(3, T, hs))
def attn(start, rot_v):
    pos = np.arange(start, start + T)
    q_, k_ = rope_half(Q, pos), rope_half(K, pos)
    v_ = rope_half(Vv, pos) if rot_v else Vv
    s = q_ @ k_.T / np.sqrt(hs)
    s = np.where(np.tril(np.ones((T, T), bool)), s, -np.inf)
    a = np.exp(s - s.max(1, keepdims=True)); a /= a.sum(1, keepdims=True)
    return a @ v_
for rot_v in (False, True):
    print(f"(e) xoay ca v = {rot_v!s:5s}: |out(bat dau 0) - out(bat dau 50)| max = "
          f"{np.abs(attn(0, rot_v) - attn(50, rot_v)).max():.1e}")
```

Kết quả (đã chạy):

```bash
(a) RoFormer   : lech lon nhat khi dich ca hai vi tri = 8.7e-13
(a) rotate-half: lech lon nhat khi dich ca hai vi tri = 7.8e-13
(b) |R_5^T R_12 - R_7| max = 4.4e-16
(c) pos_emb cong: (3,1) -> -10.7421 | (103,101) -> -16.1650
(d) tron hai kieu: (3,1) -> -7.8619 | (103,101) -> -0.8037
(e) xoay ca v = False: |out(bat dau 0) - out(bat dau 50)| max = 8.0e-16
(e) xoay ca v = True : |out(bat dau 0) - out(bat dau 50)| max = 4.6e+00
```

### Bài 11 (Vừa) — GQA: lặp head K, V đúng và sai

Biến thể 5\_gqa có 6 head Q và 2 cặp K, V. (a) Viết ra head Q nào dùng cặp nào khi lặp bằng repeat\_interleave(3, dim=1) (cách của model\_modern.py) và khi lặp bằng .repeat(1, 3, 1, 1) (giống np.tile). (b) Viết code numpy so cả hai cách với bản tham chiếu tính từng head riêng. Head nào lệch? (c) Nếu lưu K, V vào cache sau khi lặp, cache tốn bao nhiêu so với công thức (256 token, bf16)? (d) Nếu cả lúc train lẫn lúc sinh đều dùng cách "sai" thì model có hỏng không?

Gợi ý. repeat\_interleave lặp từng phần tử liền nhau (k0, k0, k0, k1, k1, k1); tile lặp cả dãy (k0, k1, k0, k1, k0, k1). Quy ước chuẩn: head i dùng cặp i // 3.

Lời giải.

(a) repeat\_interleave: head 0–2 dùng cặp 0, head 3–5 dùng cặp 1. Tile: head 0, 2, 4 dùng cặp 0, head 1, 3, 5 dùng cặp 1.

(b) repeat\_interleave trùng bản tham chiếu (lệch 0). Tile lệch tới 2,56 ở đúng hai head 1 và 4, là hai head bị gán nhầm cặp; head 0, 2, 3, 5 tình cờ vẫn đúng cặp.

(c) Công thức: 2 × 6 × 2 × 64 × 256 × 2 = 0,75 MiB. Lưu sau khi lặp thì mỗi lớp giữ 6 head: 2,25 MiB, gấp 3 lần, và GQA mất hết lợi ích về bộ nhớ. Đây là dòng "KV thật gấp 3 lần công thức" trong bảng Nếu bị kẹt của Lab 8b.

(d) Không hỏng về toán: đó chỉ là một cách chia nhóm khác, train và sinh vẫn khớp nhau. Nó hỏng khi trộn hai đường code: nạp trọng số của model mở (Llama, Qwen dùng quy ước i // g) vào code dùng tile, hoặc bản không cache dùng một cách còn bản cache dùng cách kia. Khi đó check\_cache.py sẽ in SAI.

```python
# b11_gqa.py — lặp head K, V trong GQA: repeat_interleave (đúng) và tile (sai), 6 head Q, 2 cặp K, V
import numpy as np
rng = np.random.default_rng(0)
h, n_kv, T, hs = 6, 2, 5, 8
g = h // n_kv                                         # 3 head Q mỗi nhóm

print("np.repeat (= repeat_interleave):", np.repeat(np.arange(n_kv), g).tolist())
print("np.tile   (= .repeat(1, g, 1, 1)):", np.tile(np.arange(n_kv), g).tolist())

def attention(q, k, v):                               # (h, T, hs), causal
    s = q @ k.transpose(0, 2, 1) / np.sqrt(hs)
    s = np.where(np.tril(np.ones((T, T), bool)), s, -np.inf)
    a = np.exp(s - s.max(-1, keepdims=True))
    return (a / a.sum(-1, keepdims=True)) @ v

q = rng.normal(size=(h, T, hs))
k, v = rng.normal(size=(n_kv, T, hs)), rng.normal(size=(n_kv, T, hs))
# bản tham chiếu: head i dùng cặp i // g (head liền nhau chung một cặp, như repeat_kv của Hugging Face)
ref = np.stack([attention(q[i:i + 1], k[i // g][None], v[i // g][None])[0] for i in range(h)])
dung = attention(q, np.repeat(k, g, 0), np.repeat(v, g, 0))
sai = attention(q, np.tile(k, (g, 1, 1)), np.tile(v, (g, 1, 1)))
print(f"repeat_interleave: lech {np.abs(dung - ref).max():.1e} | tile: lech {np.abs(sai - ref).max():.2f}")
print("head lech khi dung tile:", [i for i in range(h) if np.abs(sai[i] - ref[i]).max() > 1e-9])

# lưu cache SAU khi lặp: tốn gấp g lần
L, S = 6, 256                                         # Lab 5: 6 lớp, hs = 64, 256 token, bf16
print(f"cache GQA dung: {2 * L * n_kv * 64 * S * 2 / 2**20:.3f} MiB | luu sau khi lap: {2 * L * h * 64 * S * 2 / 2**20:.3f} MiB")
```

Kết quả (đã chạy):

```bash
np.repeat (= repeat_interleave): [0, 0, 0, 1, 1, 1]
np.tile   (= .repeat(1, g, 1, 1)): [0, 1, 0, 1, 0, 1]
repeat_interleave: lech 0.0e+00 | tile: lech 2.56
head lech khi dung tile: [1, 4]
cache GQA dung: 0.750 MiB | luu sau khi lap: 2.250 MiB
```

### Bài 12 (Khó) — Model 8B có vừa 8 GB VRAM ở int4 cộng KV cache không?

Coi VRAM của RTX 5060 là 8 GiB như Bài giảng 2 mục 10, và chừa 1 GiB cho CUDA context và activation (giả định của bài này; KV cache tính riêng). (a) Llama 3 8B ở int8 (8,5 bit kể cả scale nhóm 32) và int4 (4,5 bit): trọng số bao nhiêu GiB, còn bao nhiêu cho cache? (b) Với int4, ngữ cảnh 8192 và 32.768 token có vừa không? Ngữ cảnh tối đa là bao nhiêu token khi cache ở bf16, và khi công cụ lượng tử hóa cả cache về int8? (c) Làm lại cho Qwen2.5-7B (7,62 tỷ tham số, 28 lớp, 4 head KV × 128). Vì sao chỉ ít hơn khoảng 5% tham số mà ngữ cảnh tối đa gấp hơn 2 lần? (d) Nếu Llama 3 8B dùng MHA (32 head KV) thì còn bao nhiêu token?

Gợi ý. Vừa khi N · b\_w / 8 + M\_KV(T) + phần chừa ≤ 8 GiB. Cache mỗi token = 2 · L · n\_kv · hd · byte.

Lời giải.

(a) int8: 8,03 × 10⁹ × 8,5 / 8 = 7,95 GiB; cộng 1 GiB chừa là 8,95 GiB, thiếu 0,95 GiB ngay cả khi chưa có token nào trong cache. int4: 4,21 GiB, còn 8 − 1 − 4,21 = 2,79 GiB cho cache.

(b) 8192 token: 4,21 + 1,00 + 1 = 6,21 GiB, vừa. 32.768 token: 4,21 + 4,00 + 1 = 9,21 GiB, không vừa. Tối đa 2,79 GiB / 128 KiB = 22.882 token với cache bf16, 45.765 token với cache int8. Model card của Llama 3 8B ghi ngữ cảnh 8k, nên ở đây giới hạn thật là model, không phải VRAM.

(c) Qwen2.5-7B int4: 3,99 GiB, còn 3,01 GiB. Cache mỗi token: 2 × 28 × 4 × 128 × 2 = 57.344 byte = 56 KiB, nên tối đa 56.325 token (bf16) hoặc 112.651 token (int8). int8 trọng số (7,54 GiB) cũng không vừa. Ngữ cảnh gấp 2,5 lần Llama 3 8B chủ yếu do cache mỗi token nhỏ hơn 128 / 56 ≈ 2,3 lần (4 head KV thay vì 8, 28 lớp thay vì 32); phần trọng số chỉ nhỏ hơn 0,22 GiB.

(d) MHA: 512 KiB mỗi token, chỉ còn 5.720 token, chưa tới 8k. Muốn chạy model 7–8B trên card 8 GB cần cả hai thứ: trọng số int4 và GQA. Phần chừa 1 GiB là giả định; trên máy thật, hãy xem VRAM trống bằng nvidia-smi và trừ hao.

```python
# b12_fit.py — model 8B ở int4 có vừa RTX 5060 8 GB cùng KV cache không? Ngữ cảnh dài tối đa bao nhiêu?
GiB = 2 ** 30
VRAM, CHUA = 8.0, 1.0            # GiB; chừa 1 GiB cho CUDA context + activation (giả định của bài)

def kv_tok(L, n_kv, hd, nbytes=2):
    return 2 * L * n_kv * hd * nbytes                     # byte mỗi token

models = {  # tên: (N, L, n_kv, hd) — số từ Bài giảng 1 mục 8 và Bài giảng 2 mục 3
    "Llama 3 8B": (8.03e9, 32, 8, 128),
    "Qwen2.5-7B": (7.62e9, 28, 4, 128),
}
for name, (N, L, n_kv, hd) in models.items():
    for bpw in (8.5, 4.5):
        w = N * bpw / 8 / GiB
        con = VRAM - CHUA - w
        if con <= 0:
            print(f"{name} {bpw} bit: trong so {w:5.2f} GiB -> khong con cho cho cache ({con:+.2f} GiB)")
            continue
        for kv_name, nb in [("KV bf16", 2), ("KV int8", 1)]:
            per = kv_tok(L, n_kv, hd, nb)
            print(f"{name} {bpw} bit: trong so {w:5.2f} GiB, con {con:4.2f} GiB | "
                  f"{kv_name} {per // 1024:3d} KiB/token -> toi da {int(con * GiB // per):7,} token")
w = 8.03e9 * 4.5 / 8 / GiB
for T in (8192, 32768):
    tong = w + T * kv_tok(32, 8, 128) / GiB + CHUA
    print(f"Llama 3 8B 4,5 bit, T={T}: {w:.2f} + {T * kv_tok(32, 8, 128) / GiB:.2f} + {CHUA} = {tong:.2f} GiB "
          f"-> {'vua' if tong <= VRAM else 'KHONG vua'}")
per_mha = kv_tok(32, 32, 128)
print(f"neu Llama 3 8B dung MHA: {per_mha // 1024} KiB/token -> toi da {int((VRAM - CHUA - w) * GiB // per_mha):,} token")
```

Kết quả (đã chạy):

```bash
Llama 3 8B 8.5 bit: trong so  7.95 GiB -> khong con cho cho cache (-0.95 GiB)
Llama 3 8B 4.5 bit: trong so  4.21 GiB, con 2.79 GiB | KV bf16 128 KiB/token -> toi da  22,882 token
Llama 3 8B 4.5 bit: trong so  4.21 GiB, con 2.79 GiB | KV int8  64 KiB/token -> toi da  45,765 token
Qwen2.5-7B 8.5 bit: trong so  7.54 GiB -> khong con cho cho cache (-0.54 GiB)
Qwen2.5-7B 4.5 bit: trong so  3.99 GiB, con 3.01 GiB | KV bf16  56 KiB/token -> toi da  56,325 token
Qwen2.5-7B 4.5 bit: trong so  3.99 GiB, con 3.01 GiB | KV int8  28 KiB/token -> toi da 112,651 token
Llama 3 8B 4,5 bit, T=8192: 4.21 + 1.00 + 1.0 = 6.21 GiB -> vua
Llama 3 8B 4,5 bit, T=32768: 4.21 + 4.00 + 1.0 = 9.21 GiB -> KHONG vua
neu Llama 3 8B dung MHA: 512 KiB/token -> toi da 5,720 token
```

### Bài 13 (Khó) — Tốc độ kỳ vọng của speculative decoding

Model nháp viết γ token mỗi lượt, mỗi token nháp được model lớn nhận với xác suất α (coi như độc lập), một bước nháp tốn c bước model lớn. (a) α = 0,7, γ = 3, c = 0,1: tính số token kỳ vọng mỗi lượt, chi phí mỗi lượt và mức tăng tốc. (b) Làm lại với α = 0,9. (c) Với c = 0,1, chọn γ nào cho α = 0,7 và cho α = 0,9? (d) Nếu c = 0,5 (nháp chỉ nhỏ hơn 2 lần), hoặc α = 0,3, thì sao? (e) Kiểm (a) bằng mô phỏng. (f) α thấp có làm văn bản sinh ra kém đi không?

Gợi ý. E\[token/lượt\] = (1 − α^(γ+1)) / (1 − α); chi phí mỗi lượt = γc + 1; tăng tốc = E / (γc + 1) (Bài giảng 2, mục 8). Công thức giả định model lớn kiểm γ + 1 vị trí tốn bằng một bước thường, tức còn memory-bound.

Lời giải.

(a) 0,7⁴ = 0,2401. E = (1 − 0,2401) / 0,3 = 2,533 token mỗi lượt. Chi phí 3 × 0,1 + 1 = 1,3. Tăng tốc 2,533 / 1,3 ≈ 1,95 lần.

(b) 0,9⁴ = 0,6561. E = 0,3439 / 0,1 = 3,439, tăng tốc ≈ 2,65 lần.

(c) α = 0,7: γ = 4 tốt nhất (1,98 lần); γ = 8 tụt còn 1,78 vì phần cuối bản nháp hay bị bỏ. α = 0,9: γ = 10 tốt nhất (3,43 lần), γ = 8 đã được 3,40. Nháp càng giống model lớn thì nên viết nháp càng dài.

(d) c = 0,5: 2,533 / 2,5 ≈ 1,01, gần như không lợi. α = 0,3: γ = 1 cho 1,18, γ = 3 còn 1,09. Speculative decoding cần nháp vừa rẻ vừa đoán trúng.

(e) Mô phỏng 200.000 lượt ra 2,531 token mỗi lượt, khớp 2,533.

(f) Không. Quy tắc nhận với xác suất min(1, p/q) và lấy lại từ max(0, p − q) cho phân phối đầu ra đúng bằng p của model lớn. α thấp chỉ làm chậm hơn, không làm sai hơn.

```python
# b13_spec.py — speculative decoding với α, γ, c cho trước: token kỳ vọng mỗi lượt và tăng tốc (Leviathan 2022)
import numpy as np

def tok_luot(a, g):
    return (1 - a ** (g + 1)) / (1 - a)

def tang_toc(a, g, c):
    return tok_luot(a, g) / (g * c + 1)

for a, g, c in [(0.7, 3, 0.1), (0.9, 3, 0.1), (0.7, 3, 0.5)]:
    print(f"alpha={a}, gamma={g}, c={c}: {tok_luot(a, g):.3f} token/luot, chi phi {g * c + 1:.1f}, "
          f"tang toc x{tang_toc(a, g, c):.2f}")
for a in (0.7, 0.9):
    sp = {g: tang_toc(a, g, 0.1) for g in range(1, 16)}
    best = max(sp, key=sp.get)
    print(f"alpha={a}, c=0.1: gamma tot nhat = {best} -> x{sp[best]:.2f} | " +
          ", ".join(f"g={g}: x{sp[g]:.2f}" for g in (1, 2, 4, 8)))
print(f"alpha=0.3, c=0.1: gamma=1 -> x{tang_toc(0.3, 1, 0.1):.2f}, gamma=3 -> x{tang_toc(0.3, 3, 0.1):.2f}")

# kiểm token/lượt bằng mô phỏng: mỗi token nháp được nhận với xác suất alpha, độc lập
rng = np.random.default_rng(0)
a, g, n = 0.7, 3, 200_000
nhan = rng.random((n, g)) < a
k = np.where(nhan.all(1), g, nhan.argmin(1))         # số token nháp được nhận trước lần từ chối đầu
print(f"mo phong alpha={a}, gamma={g}: {np.mean(k + 1):.3f} token/luot (cong thuc {tok_luot(a, g):.3f})")
```

Kết quả (đã chạy):

```bash
alpha=0.7, gamma=3, c=0.1: 2.533 token/luot, chi phi 1.3, tang toc x1.95
alpha=0.9, gamma=3, c=0.1: 3.439 token/luot, chi phi 1.3, tang toc x2.65
alpha=0.7, gamma=3, c=0.5: 2.533 token/luot, chi phi 2.5, tang toc x1.01
alpha=0.7, c=0.1: gamma tot nhat = 4 -> x1.98 | g=1: x1.55, g=2: x1.82, g=4: x1.98, g=8: x1.78
alpha=0.9, c=0.1: gamma tot nhat = 10 -> x3.43 | g=1: x1.73, g=2: x2.26, g=4: x2.93, g=8: x3.40
alpha=0.3, c=0.1: gamma=1 -> x1.18, gamma=3 -> x1.09
mo phong alpha=0.7, gamma=3: 2.531 token/luot (cong thuc 2.533)
```

Trong mô phỏng, mỗi lượt ra số token nháp được nhận cộng 1: cộng 1 là token sửa (khi bị từ chối) hoặc token thưởng (khi nhận hết γ token).

### Bài 14 (Khó) — Đọc bảng tok/s của Lab 8b

Bảng dưới là số đo thật, nhưng không đo trên RTX 5060: b14\_bench\_np.py (ở lời giải) chạy NumPy fp32 trên CPU 2 lõi của máy soạn bài, model cỡ Lab 5 (V = 8192, L = 6, d = 384, 6 head, pos\_emb học được) với trọng số ngẫu nhiên. Cách đo giống bench\_gen.py: bắt đầu từ 1 token, sinh n − 1 token tham lam, lấy trung vị (bản không cache ở 256 chỉ bấm giờ một lần vì mỗi lần mất khoảng 40 giây). Cột cuối so chuỗi token của hai cách sinh.

| Model | Độ dài | Không cache (tok/s) | Có cache (tok/s) | Nhanh hơn | KV thật (MiB) | Công thức (MiB) | Giống hệt |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MHA 6 | 64 | 16,7 | 120,8 | 7,2× | 1,107 | 1,107 | True |
| MHA 6 | 256 | 6,1 | 106,2 | 17,3× | 4,482 | 4,482 | True |
| GQA 2 | 64 | 19,1 | 132,9 | 7,0× | 0,369 | 0,369 | True |
| GQA 2 | 256 | 6,3 | 123,0 | 19,6× | 1,494 | 1,494 | True |

(a) Kiểm cột KV thật bằng công thức (fp32 là 4 byte, S = n − 1). Trên PC dưới bf16 autocast thì ra số nào, so với cột Công thức trong bảng Kết quả kỳ vọng của Lab 8b Bước 4? (b) Tính số lượt token đi qua model của hai cách ở 64 và 256. Vì sao mức nhanh hơn đo được nhỏ hơn nhiều? Dùng số trong bảng để tính thời gian mỗi lượt token của mỗi cách. (c) Vì sao tok/s của bản cache chỉ giảm nhẹ từ 64 lên 256, còn bản không cache giảm gần 3 lần? (d) GQA nhanh hơn MHA bao nhiêu phần trăm khi có cache, và vì sao ít? (e) Không cần đưa số: trên RTX 5060 với B = 1, cột Nhanh hơn ở độ dài 64 sẽ lớn hơn hay nhỏ hơn 7×, vì sao? (f) Một bạn nộp bảng Lab 8b có KV thật của 5\_gqa ở 256 là 2,241 MiB. Bạn đó sai ở đâu?

Gợi ý. Bắt đầu từ 1 token và sinh n − 1 token: không cache thì các lần gọi dài 1, 2, …, n − 1 token; có cache thì n − 1 lần gọi, mỗi lần 1 token. Thời gian mỗi lượt = (n − 1) / tok\_s / số lượt. Nhớ mục 1 Bài giảng 2: nhân ma trận với một vector kém hiệu quả hơn nhiều so với nhân với nhiều token cùng lúc.

Lời giải.

(a) MHA, 64: 2 × 6 × 6 × 64 × 63 × 4 = 1.161.216 byte = 1,107 MiB, khớp. Ở bf16 còn một nửa: 0,554 MiB (MHA, 64), 2,241 (MHA, 256), 0,185 (GQA, 64), 0,747 (GQA, 256), đúng bốn số của Lab 8b. GQA nhỏ đúng 3 lần MHA.

(b) Ở 64: không cache 1 + 2 + … + 63 = 2.016 lượt, có cache 63 lượt, giảm 32 lần. Ở 256: 32.640 so với 255, giảm 128 lần. Thời gian mỗi lượt (MHA): không cache ở 64 là 63 / 16,7 / 2.016 ≈ 1,87 ms; có cache là 1 / 120,8 ≈ 8,28 ms. Một lượt token trong lần gọi 1 token đắt hơn khoảng 4,4 lần, nên 32 / 4,4 ≈ 7,2. Ở 256: 1,28 ms so với 9,42 ms, đắt hơn 7,4 lần, nên 128 / 7,4 ≈ 17,3. Hai nguyên nhân: mỗi lần gọi có chi phí cố định (vòng Python, chục phép numpy mỗi lớp, np.concatenate chép cache), và nhân trọng số với 1 vector tận dụng phần cứng kém hơn nhiều so với nhân với cả khối token (Bài giảng 2 mục 1 đo trên CPU: 0,43 ms so với 0,076 ms mỗi token). Đếm lượt là đếm việc, không đếm thời gian.

(c) Bản cache: mỗi bước vẫn chỉ một token, chỉ có phần q·K và việc chép cache dài dần, nên 120,8 còn 106,2 (giảm 12%). Bản không cache: bước thứ t chạy lại t token, độ dài trung bình mỗi lần gọi tăng từ khoảng 32 lên khoảng 128, nên 16,7 còn 6,1. Khoảng cách giữa hai cách lớn dần khi chuỗi dài ra: đúng điều Lab 8b muốn bạn giải thích.

(d) 132,9 / 120,8 ≈ 1,10 ở 64 và 123,0 / 106,2 ≈ 1,16 ở 256: nhanh hơn 10–16%. GQA bớt qkv từ 384 × 1152 còn 384 × 640 và có cache nhỏ hơn, nhưng ở model này cache chỉ vài MiB, chưa phải nút thắt; lợi lớn của GQA nằm ở model lớn, ngữ cảnh dài (Bài 4, Bài 12).

(e) Nhỏ hơn, có khi gần 1×. Trên GPU, model 14 triệu tham số với B = 1 không làm GPU bận: forward 1 token và forward 64 token tốn gần như nhau vì thời gian do số lần gọi kernel quyết định. Khi đó bản không cache không bị phạt theo số token, nên cache giúp ít; Lab 8b ghi đúng hướng này ("Ở độ dài 64, hai cách có thể gần bằng nhau"). Trên CPU numpy, thời gian tăng theo số phép tính nên cache lộ rõ hơn.

(f) 2,241 MiB là số của MHA 6 cặp. Bạn đó lưu K, V vào cache sau khi lặp head (Bài 11c), nên cache gấp 3 lần và GQA mất lợi ích bộ nhớ. Số đúng là 0,747 MiB.

```python
# b14_bench_np.py — bảng tok/s kiểu bench_gen.py của Lab 8b, đo bằng numpy fp32 trên CPU máy soạn bài
# Model cỡ Lab 5: V=8192, T=256, L=6, d=384, 6 head; MHA hoặc GQA 2 cặp K, V; trọng số ngẫu nhiên.
import time
import numpy as np

V, Tmax, L, d, h = 8192, 256, 6, 384, 6
hs = d // h

def make(n_kv, seed=0):
    r = np.random.default_rng(seed)
    w = lambda *s: (r.normal(size=s) * 0.02).astype(np.float32)
    P = {"tok": w(V, d), "pos": w(Tmax, d), "n_kv": n_kv}
    for l in range(L):
        P[l] = dict(qkv=w(d, d + 2 * n_kv * hs), o=w(d, d), fc=w(d, 4 * d), pr=w(4 * d, d))
    return P

def ln(x):
    m = x.mean(-1, keepdims=True)
    return (x - m) / np.sqrt(((x - m) ** 2).mean(-1, keepdims=True) + 1e-5)

def forward(P, ids, pos0=0, caches=None):
    n_kv, T = P["n_kv"], len(ids)
    x = P["tok"][ids] + P["pos"][pos0:pos0 + T]
    for l in range(L):
        a = ln(x) @ P[l]["qkv"]
        q = a[:, :d].reshape(T, h, hs).transpose(1, 0, 2)
        k = a[:, d:d + n_kv * hs].reshape(T, n_kv, hs).transpose(1, 0, 2)
        v = a[:, d + n_kv * hs:].reshape(T, n_kv, hs).transpose(1, 0, 2)
        if caches is not None:
            c = caches[l]
            if "k" in c:
                k, v = np.concatenate([c["k"], k], 1), np.concatenate([c["v"], v], 1)
            c["k"], c["v"] = k, v                                 # lưu TRƯỚC khi lặp head
        S = k.shape[1]
        k, v = np.repeat(k, h // n_kv, 0), np.repeat(v, h // n_kv, 0)
        s = q @ k.transpose(0, 2, 1) / hs ** 0.5                  # số Python: giữ float32
        if S == T:
            s = np.where(np.tril(np.ones((T, T), bool)), s, -np.inf)
        s = np.exp(s - s.max(-1, keepdims=True)); s /= s.sum(-1, keepdims=True)
        x = x + (s @ v).transpose(1, 0, 2).reshape(T, d) @ P[l]["o"]
        z = ln(x) @ P[l]["fc"]
        x = x + (0.5 * z * (1 + np.tanh(0.7978845608 * (z + 0.044715 * z ** 3)))) @ P[l]["pr"]
    return ln(x) @ P["tok"].T                                     # logits mọi vị trí, weight tying

def gen_no_cache(P, n_new):                                       # như generate của Lab 5
    ids = [0]
    for _ in range(n_new):
        ids.append(int(forward(P, np.array(ids))[-1].argmax()))
    return ids, None

def gen_cache(P, n_new):                                          # như generate_cached của Lab 8b
    caches = [dict() for _ in range(L)]
    ids = [0]
    logits = forward(P, np.array(ids), 0, caches)
    for i in range(n_new):
        ids.append(int(logits[-1].argmax()))
        if i < n_new - 1:
            logits = forward(P, np.array(ids[-1:]), len(ids) - 1, caches)
    return ids, caches

def median_time(fn, *a, reps=3):                                 # reps lần bấm giờ, lấy trung vị
    ts, out = [], None
    for r in range(reps + 1):                                      # lần đầu là warmup
        t0 = time.perf_counter(); out = fn(*a); t = time.perf_counter() - t0
        if r: ts.append(t)
    return sorted(ts)[reps // 2], out

print("model   | do dai | khong cache tok/s | co cache tok/s | nhanh hon | KV that MiB | cong thuc MiB | giong het")
for name, n_kv in [("MHA 6", 6), ("GQA 2", 2)]:
    P = make(n_kv)
    for n in (64, 256):
        t0, (a, _) = median_time(gen_no_cache, P, n - 1, reps=3 if n <= 64 else 1)
        t1, (b, caches) = median_time(gen_cache, P, n - 1)
        that = sum(c["k"].nbytes + c["v"].nbytes for c in caches) / 2 ** 20
        ct = 2 * L * n_kv * hs * (n - 1) * 4 / 2 ** 20             # fp32: 4 byte, S = n - 1
        print(f"{name}   | {n:6d} | {(n - 1) / t0:17.1f} | {(n - 1) / t1:14.1f} | {t0 / t1:8.1f}x | "
              f"{that:11.3f} | {ct:13.3f} | {a == b}")
```

Kết quả (đã chạy trên CPU máy soạn bài; số tok/s trên máy bạn sẽ khác, hai cột MiB và cột cuối thì phải giống):

```bash
model   | do dai | khong cache tok/s | co cache tok/s | nhanh hon | KV that MiB | cong thuc MiB | giong het
MHA 6   |     64 |              16.7 |          120.8 |      7.2x |       1.107 |         1.107 | True
MHA 6   |    256 |               6.1 |          106.2 |     17.3x |       4.482 |         4.482 | True
GQA 2   |     64 |              19.1 |          132.9 |      7.0x |       0.369 |         0.369 | True
GQA 2   |    256 |               6.3 |          123.0 |     19.6x |       1.494 |         1.494 | True
```

Một lỗi đã gặp khi viết script này: chia cho np.sqrt(hs) (một số float64 của numpy) làm attention từ lớp 1 trở đi chạy float64, nên cột KV thật lệch công thức. So hai cột MiB chính là phép thử bắt được lỗi kiểu này.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Dịch cả chuỗi sang vị trí khác thì đầu ra attention đổi (lệch cỡ 1 thay vì 1e-15), trong khi test\_np.py và check\_cache.py vẫn đạt | Áp apply\_rope lên cả v: giá trị trộn vào residual bị gắn vị trí tuyệt đối | Chỉ xoay q và k, v giữ nguyên; thêm phép thử dịch chuỗi 50 vị trí (Bài 10e) |
| check\_cache.py in SAI, lệch cỡ 1–10; kv\_np.py lệch 6,8 khi quên pos0 | Quên offset vị trí khi decode: token mới lấy pos\_emb hoặc góc RoPE của vị trí 0 | Truyền pos0 = idx.size(1) − 1 khi decode; cắt rope\_cos\[pos0:pos0 + T\] (Lab 8b Bước 1–2) |
| Có cache thì mọi biến thể đều SAI dù pos0 đúng | Truyền is\_causal=True (hoặc mask tam giác 1 × S) lúc decode: mask căn góc trên bên trái, token mới chỉ nhìn token đầu | causal = S == T; lúc T = 1 truyền is\_causal=False |
| GQA lệch bản tham chiếu ở một số head (6 head, 2 cặp: head 1 và 4); nạp trọng số model mở thì sinh văn vô nghĩa | Lặp head K, V bằng .repeat hoặc tile, cho ra (k0, k1, k0, k1, …) thay vì (k0, k0, k0, k1, …) | repeat\_interleave(n\_head // n\_kv, dim=1), head i dùng cặp i // g (Bài 11) |
| KV cache đo được gấp n\_head / n\_kv lần công thức (5\_gqa ở 256 token: 2,241 thay vì 0,747 MiB) | Lưu K, V vào cache sau khi lặp head | Lưu cache trước đoạn lặp; chỉ lặp lúc tính attention (Bài 11c) |
| Cột aux tăng dần về phía E = 4, một expert nhận gần hết token | Router dồn token vào một expert: thiếu aux loss trong loss train, hoặc aux\_coef quá nhỏ | Kiểm loss + aux\_coef · aux khi self.training; in f của từng expert; thử --aux\_coef 0.05 và ghi README (Bài 7) |
| Top-p giữ token xác suất thấp, bỏ token cao; tập giữ lại đổi khi đổi thứ tự vocab | Cộng dồn theo id token khi chưa sắp xếp, hoặc sắp rồi quên scatter về id thật | torch.sort giảm dần, lọc, rồi scatter về thứ tự cũ (Bài 5) |
| RuntimeError: probability tensor contains either inf, nan or element < 0 khi top\_p nhỏ | Bỏ token khi cumsum ≥ top\_p (quên trừ p): token đầu đã đủ top\_p thì mọi token bị bỏ | Bỏ khi (cumsum − p) ≥ top\_p; token đầu không bao giờ bị bỏ |
| int8 sai số cỡ 5–7% thay vì cỡ 1% | Một scale cho cả tensor, vài outlier làm scale lớn, số nhỏ bị làm tròn thô | Scale theo hàng (quant\_int8.py) hoặc theo nhóm 32; s7\_quant.py: 5,6% cả tensor, 1,1% theo hàng (Bài 9) |
| AssertionError: bản này không trượt cửa sổ (hoặc chuỗi dài hơn block\_size) khi sinh dài | Cache tràn block\_size: prompt cộng số token sinh vượt bảng pos\_emb hoặc rope\_cos | Giữ prompt + n − 1 ≤ block\_size; muốn dài hơn thì bỏ token cũ rồi tính lại cache, hoặc với RoPE tính bảng cos, sin dài hơn và kiểm chất lượng |
| Ước VRAM cho model MoE quá thấp, nạp xong thì hết bộ nhớ | Dùng N active để tính bộ nhớ | Bộ nhớ theo N tổng (Mixtral 93,4 GB ở bf16), FLOPs theo N active (Bài 6, Bài 8c) |
| Model "vừa" trên giấy nhưng không nạp nổi, hoặc nạp được nhưng ngữ cảnh dài thì hết bộ nhớ | Tính 4 bit thay vì 4,5 bit (quên scale nhóm), và quên KV cache cùng phần chừa | Dùng b\_w = 4,5; cộng M\_KV(T) theo độ dài ngữ cảnh và phần chừa (Bài 12) |

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm, đi theo thứ tự hai bài giảng: sáu câu đầu về kiến trúc, sáu câu sau về inference. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu này hỏi "vì sao", không lặp bài tính ở mục Bài tập; con số nào xuất hiện đều lấy từ Bài giảng 1, Bài giảng 2 và hai lab của tuần.

### Câu 1. RMSNorm bỏ hẳn bước trừ trung bình của LayerNorm. Vì sao bỏ được mà model vẫn train ổn định, và lợi ích thật của nó nằm ở đâu?

**Đáp án mẫu.** LayerNorm làm hai việc: dời tâm (trừ μ) và co giãn (chia σ). Zhang và Sennrich cho rằng phần co giãn mới là lý do LayerNorm giúp train ổn định, vì nó làm đầu ra không đổi khi input bị nhân lên một hệ số; RMSNorm giữ đúng tính chất đó (nhân x lên 5 thì RMS cũng nhân 5, thương không đổi). Phần dời tâm thì bài báo thấy không cần, và bỏ nó đi chất lượng vẫn tương đương LayerNorm. Lợi ích chính là tốc độ, không phải bộ nhớ: bớt một thống kê và bỏ bias, thời gian chạy giảm khoảng 7–9% với Transformer, còn số tham số chỉ bớt 13 × 384 = 4.992 ở GPT tuần 10. Khi đọc trọng số, mỗi norm chỉ có một tensor weight dài d, không có bias: đó là dấu hiệu nhận ra RMSNorm.

### Câu 2. SwiGLU có ba ma trận thay vì hai. Vì sao nó tốt hơn FFN GELU, và vì sao hidden lại là 8d/3 chứ không phải 4d?

**Đáp án mẫu.** SwiGLU tách FFN thành hai nhánh từ cùng x: nhánh cổng qua SiLU và nhánh giá trị không qua hàm nào, rồi nhân từng phần tử. Phép nhân này cho model một tương tác giữa hai hướng mà một hàm kích hoạt đơn không có (ví dụ ở mục 3: cổng âm nhân giá trị âm ra số dương), và Shazeer (2020) đo được chất lượng tốt hơn ReLU và GELU. Để so công bằng, phải giữ tham số và FLOPs bằng nhau: MLP 4d có 8d², SwiGLU có 3dh, cho bằng nhau ra h = 8d/3 = (2/3) · 4d. Không chỉnh hidden thì SwiGLU sẽ to hơn 1,5 lần, và lợi thế có thể chỉ do nhiều tham số hơn. Con số 8/3 là điểm khởi đầu: config thật làm tròn lên bội của 256 (LLaMA-7B dùng 11.008) hoặc chọn rộng hơn (Llama 3 8B 3,5d), nên khi đếm tham số luôn lấy intermediate\_size từ config.

### Câu 3. RoPE khác position embedding học được của tuần 10 ở những điểm nào? Có RoPE rồi thì model có tự chạy tốt ở ngữ cảnh dài hơn lúc train không?

**Đáp án mẫu.** pos\_emb tuần 10 là một bảng 256 × 384 học được, cộng vào input một lần, mã hoá vị trí tuyệt đối, và vị trí 300 không có hàng nào nên báo IndexError. RoPE không có tham số, không cộng vào x, mà xoay q và k ở mọi lớp theo vị trí; vì xoay ngược m rồi xoay xuôi n là xoay n − m, tích q · k chỉ còn phụ thuộc khoảng cách. Nhờ đó RoPE tính được ở mọi vị trí (mục 4 tính ở vị trí 5000) và có tính suy giảm theo khoảng cách. Nhưng "tính được" không có nghĩa là "làm tốt": model chưa từng học các góc xoay ở vị trí chưa thấy, nên chất lượng phải kiểm. Vì vậy các lab muốn ngữ cảnh dài phải làm thêm: Llama 3 tăng rope\_theta lên 500.000, Mixtral và Qwen2.5 dùng 1.000.000, DeepSeek-V3 thêm YaRN với factor 40 để kéo từ 4096 lên 163.840 vị trí.

### Câu 4. GQA giảm cái gì và không giảm cái gì? Cái giá phải trả là gì?

**Đáp án mẫu.** GQA cho nhiều head Q dùng chung một cặp K, V, nên giảm số K, V phải lưu trong cache và phải đọc mỗi bước decode, đúng bằng tỉ lệ H / n\_kv: Llama 3 8B với 8 KV head cần 128 KiB mỗi token thay vì 512 KiB nếu là MHA. Nó cũng bớt tham số ở W\_k, W\_v, nhưng đó chỉ là phụ. Số head Q giữ nguyên, nên phép QKᵀ và nhân với V vẫn tốn FLOPs như cũ; GQA không làm attention "tính ít hơn", nó làm decode "đọc ít hơn". Cái giá là các head trong cùng nhóm phải tra cùng một bộ K, V, nên model kém linh hoạt hơn: MQA (một cặp K, V) làm BLEU giảm nhẹ từ 26,7 xuống 26,5, còn GQA-8 đạt chất lượng gần MHA với tốc độ gần MQA. Nếu chuyển từ checkpoint MHA có sẵn, còn phải uptrain thêm khoảng 5% để model thích nghi lại sau khi gộp các head.

### Câu 5. MoE có nhiều tham số mà vẫn rẻ. Rẻ ở đâu, không rẻ ở đâu, và vì sao phải cân bằng tải giữa các expert?

**Đáp án mẫu.** Router chỉ chọn k expert cho mỗi token ở mỗi lớp, nên chỉ k FFN chạy; FLOPs mỗi token đi theo tham số active, không theo tham số tổng. Tính từ config, Mixtral có 46,70 tỷ tham số tổng nhưng chỉ 12,88 tỷ active, vì vậy trong 6ND phải dùng N active. Không rẻ ở bộ nhớ: token sau có thể chọn bất kỳ expert nào, nên mọi expert phải nằm sẵn trong bộ nhớ; Qwen3-30B-A3B tính như model 3,3 tỷ nhưng trọng số bf16 cần khoảng 61 GB. Cân bằng tải cần vì router cũng được train: expert được chọn nhiều thì được cập nhật nhiều, giỏi hơn, rồi càng được chọn, và ta trả bộ nhớ cho 8 expert mà chỉ dùng vài cái (routing collapse). Switch thêm aux loss với α = 0,01, còn DeepSeek-V3 cộng một bias vào điểm chỉ lúc chọn expert và chỉnh nó theo tải, vì aux loss lớn làm giảm chất lượng.

### Câu 6. Prefill và decode khác nhau ở đâu? Vì sao decode bị memory-bound dù GPU có rất nhiều TFLOPS?

**Đáp án mẫu.** Prefill đưa cả T token của prompt qua model cùng lúc, giống forward lúc train; decode mỗi bước chỉ đưa một token mới qua. Dù chỉ một token, GPU vẫn phải đọc toàn bộ trọng số từ VRAM, và mỗi số đọc lên chỉ dùng cho một phép nhân và một phép cộng, nên arithmetic intensity chỉ khoảng 1 FLOP/byte. RTX 5060 cần khoảng 86 FLOP/byte mới dùng hết sức tính, nên ở decode lõi tính ngồi chờ bộ nhớ: với ma trận 4096 × 4096, đọc mất khoảng 74,9 µs còn tính chỉ 0,87 µs. Prefill với 256 token dùng mỗi lần đọc W cho 256 token, AI vượt 86 và thành compute-bound. Hệ quả: prompt dài làm token đầu chậm, còn tốc độ token/giây khi sinh do GB/s quyết định, và mọi kỹ thuật tăng tốc decode đều nhằm cho mỗi lần đọc phục vụ nhiều token hơn hoặc làm trọng số nhỏ đi.

### Câu 7. KV cache tăng theo những đại lượng nào, và không phụ thuộc vào những gì? Vì sao nó có thể lớn ngang cả trọng số?

**Đáp án mẫu.** Mỗi token, ở mỗi lớp, lưu một vector K và một vector V cho mỗi head KV, nên cache = 2 · L · n\_kv · d\_h · T · B · b: tăng theo số lớp, số head KV, head\_dim, số byte mỗi số, và tuyến tính theo cả độ dài T lẫn số chuỗi B. Nó không phụ thuộc số head Q, độ rộng FFN, vocab hay số expert, vì Q không cần giữ và FFN không tạo ra gì để nhớ. Trọng số đọc một lần cho cả batch, còn cache thì mỗi chuỗi một bản, nên khi nhiều người dùng ngữ cảnh dài, cache thành phần đắt nhất: với Llama 3 8B, 16 người mỗi người 8192 token đã cần 16 GiB, bằng cả 15 GiB trọng số bf16. Vì vậy các cách giảm cache đều đánh vào một thừa số trong công thức: GQA/MQA giảm n\_kv, MLA nén K, V thành một vector nhỏ, lượng tử hoá cache giảm b. Quantization trọng số thì không đụng tới cache, nó vẫn ở fp16 trừ khi công cụ có tuỳ chọn riêng.

### Câu 8. Temperature, top-k, top-p và min-p khác nhau thế nào? Vì sao top-p và min-p được gọi là cắt "động"?

**Đáp án mẫu.** Temperature không cắt token nào: nó chia logits cho T để làm phân phối nhọn hơn (T < 1) hay phẳng hơn (T > 1). Ba núm còn lại chọn một tập token rồi chuẩn hoá lại: top-k giữ đúng k token cao nhất, top-p giữ tập nhỏ nhất có tổng xác suất ≥ p, min-p giữ token có xác suất ≥ p\_base × p\_max. Top-k không nhìn độ tự tin của model, nên khi model phân vân nó cắt mất cả token không tệ, còn khi model chắc nó vẫn giữ đủ k token đuôi. Top-p và min-p tự co giãn: trong ví dụ mục 5, cả hai giữ 2 token với phân phối nhọn và 4–5 token với phân phối phẳng. Thứ tự cũng quan trọng: generate chia temperature trước rồi mới cắt, và khi dùng nhiều núm cùng lúc chúng được áp nối tiếp, nên đổi thứ tự có thể đổi kết quả.

### Câu 9. Continuous batching và PagedAttention mỗi cái giải quyết vấn đề gì? Vì sao cả hai gần như vô dụng trên máy cá nhân?

**Đáp án mẫu.** Static batching chờ cả nhóm xong mới nhận nhóm mới, nên câu trả lời ngắn để trống chỗ của nó trong lúc chờ câu dài nhất. Continuous batching xếp lịch theo từng bước decode: chuỗi xong thì rời đi ngay, yêu cầu mới vào thay ở bước sau, nhờ đó mỗi lần đọc trọng số luôn phục vụ gần đủ số chuỗi (Orca báo cáo thông lượng gấp 36,9 lần FasterTransformer). PagedAttention giải quyết chuyện khác: hệ thống cũ đặt trước một vùng liền cho độ dài tối đa của mỗi yêu cầu và chỉ dùng 20,4–38,2% bộ nhớ KV cho token thật; vLLM cấp cache theo block 16 token khi cần, kèm bảng block như trang bộ nhớ ảo, nên phần phí tối đa chỉ là block cuối. Bộ nhớ đỡ phí thì batch lớn hơn, và vLLM báo cáo thông lượng gấp 2–4 lần FasterTransformer và Orca ở cùng độ trễ. Cả hai kỹ thuật đều chia chi phí cho nhiều yêu cầu, nên trên máy chỉ có bạn dùng (B = 1) không có gì để chia.

### Câu 10. Vì sao lượng tử hoá trọng số xuống 4 bit vẫn dùng được? Sai số nằm ở đâu, và các định dạng thật làm gì để giữ nó nhỏ?

**Đáp án mẫu.** Mỗi trọng số được thay bằng q × scale, nên sai số làm tròn của mỗi số không quá scale / 2; toàn bộ cuộc chơi là giữ scale nhỏ. Sai số lớn nhất đến từ outlier: một số cực lớn kéo scale cả tensor lên, và mọi số nhỏ bị làm tròn về 0; trong s7\_quant.py, int4 một scale cho cả tensor sai 88%, theo hàng 18,7%, theo nhóm 32 còn 9,9%, thêm zero-point 8,1%. Chia nhóm nhốt outlier trong nhóm của nó, đổi lại phải lưu thêm scale fp16 cho mỗi nhóm, nên "4 bit" thật ra là 4,5 bit mỗi trọng số (Q4\_K của GGUF cũng vậy). Các phương pháp mạnh hơn không chỉ làm tròn từng số: GPTQ dùng thông tin bậc hai xấp xỉ để bù sai số và báo cáo độ chính xác giảm không đáng kể ở 3–4 bit, AWQ bảo vệ khoảng 1% trọng số quan trọng chọn theo độ lớn activation, LLM.int8() tính riêng các chiều outlier bằng 16 bit. Đổi lại, model nhỏ khoảng 3,6 lần so với bf16 (16 bit xuống 4,5 bit), vừa máy hơn và trần tốc độ decode cao hơn theo cùng tỉ lệ, vì decode bị giới hạn bởi số byte phải đọc.

### Câu 11. Speculative decoding dùng một model nháp kém hơn. Vì sao đầu ra vẫn có đúng phân phối của model lớn, và nháp kém thì ảnh hưởng tới đâu?

**Đáp án mẫu.** Token nháp x được giữ với xác suất min(1, p(x) / q(x)), nên xác suất "nháp chọn x và được giữ" là q(x) · min(1, p/q) = min(p(x), q(x)). Phần còn thiếu để đủ p(x) là max(0, p(x) − q(x)), và đó đúng là phân phối dùng để lấy lại khi bị từ chối (sau chuẩn hoá, nhân với xác suất bị từ chối); cộng hai phần ra đúng p(x), như ví dụ mục 8 ra lại \[0,6; 0,3; 0,1\]. Vì vậy Leviathan và cộng sự viết đầu ra là "identical", không phải xấp xỉ. Nháp kém chỉ làm tỉ lệ chấp nhận α thấp, mỗi lượt ra ít token hơn, tức chậm hơn chứ không sai hơn; tệ nhất mỗi lượt vẫn ra 1 token. Lợi ích dựa vào việc model lớn kiểm γ + 1 vị trí tốn gần bằng một bước thường, điều chỉ đúng khi còn memory-bound, nên kỹ thuật này giúp nhiều nhất khi batch nhỏ và đòi nháp dùng chung tokenizer với model lớn.

### Câu 12. Các lab đang đối mặt những bài toán inference nào, và vì sao chúng ảnh hưởng ngược lại tới cách chọn kiến trúc?

**Đáp án mẫu.** Train là chi phí trả một lần, còn phục vụ là chi phí trả cho mỗi token mãi mãi, và nó vướng ở ba nút thắt: decode memory-bound nên mỗi token đắt, KV cache chiếm bộ nhớ nên giới hạn số người dùng cùng lúc, và ngữ cảnh dài làm chuyện cache tệ hơn theo tỉ lệ thuận. Trong ví dụ mục 9, một GPU giả định 80 GiB chạy Llama 3 8B phục vụ 65 người ở 8192 token, chỉ 4 người ở 128K token, và 13–24 người nếu quản lý bộ nhớ kém như hệ thống cũ. Mỗi kỹ thuật của tuần đánh vào một nút: batching và PagedAttention chia chi phí đọc trọng số và bớt phí cache, quantization và speculative decoding làm mỗi token rẻ hơn. Vì cache và băng thông quyết định giá, kiến trúc ngày nay được chọn một phần vì inference: GQA để cắt cache, MoE để có nhiều tham số mà ít FLOPs mỗi token, MLA của DeepSeek-V2 giảm cache 93,3%. Các con số tăng tốc được đo trên phần cứng, model và đường cơ sở khác nhau, nên không cộng hay nhân chúng với nhau để ra một mức tăng tốc chung.

## Nguồn đọc thêm

Bảy nguồn dưới đây đã được mở ngày 21/10/2026. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào. Bài LLaMA (Touvron 2023) không mở được lần này nên không có trong danh sách; Bài giảng 1 đã tóm tắt mục 2.2 của nó.

- [Su và cộng sự, RoFormer: Enhanced Transformer with Rotary Position Embedding (2021)](https://arxiv.org/abs/2104.09864): đọc tóm tắt, mục 3.2 (định nghĩa phép xoay, dạng tổng quát ở 3.2.2), công thức 34 (cách tính bằng cos và sin thay vì nhân ma trận thưa) và mục 3.4.3 (tính suy giảm dài hạn, Hình 2). Tóm tắt nêu ba tính chất: dùng được với độ dài chuỗi bất kỳ, phụ thuộc giảm dần theo khoảng cách, và gắn được vào linear attention (Câu 3).
- [Ainslie và cộng sự, GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints (2023)](https://arxiv.org/abs/2305.13245): bài ngắn, đọc tóm tắt, phần uptraining (gộp head K, V bằng trung bình rồi train tiếp với 5% compute pretrain ban đầu), định nghĩa GQA và các bảng so chất lượng với thời gian inference của MHA, MQA, GQA. Đọc để thấy rõ đánh đổi "chất lượng gần MHA, tốc độ gần MQA" (Câu 4).
- [Jiang và cộng sự, Mixtral of Experts (2024)](https://arxiv.org/abs/2401.04088): đọc mục 2.1 (công thức router top-2, khái niệm tham số thưa và tham số active), đoạn Size and Efficiency ở mục 3 (chi phí bộ nhớ tỉ lệ với 47B tham số thưa) và mục 5 (phân tích router: expert không chuyên theo chủ đề mà bám cú pháp). Tóm tắt ghi khoảng 47B tham số tổng, 13B active và ngữ cảnh 32k token (Câu 5).
- [Kwon và cộng sự, Efficient Memory Management for Large Language Model Serving with PagedAttention (SOSP 2023)](https://arxiv.org/abs/2309.06180): đọc mục 3 (vì sao KV cache lớn và đổi kích thước liên tục, con số 800 KB mỗi token của OPT-13B), mục 1 và Hình 2 (hệ thống cũ chỉ dùng 20,4–38,2% bộ nhớ cho token thật), rồi mục 4.1–4.3 (PagedAttention và bảng block). Tóm tắt báo cáo thông lượng gấp 2–4 lần FasterTransformer và Orca ở cùng độ trễ, lợi nhiều hơn khi chuỗi dài và model lớn (Câu 7, 9, 12).
- [Leviathan, Kalman và Matias, Fast Inference from Transformers via Speculative Decoding (2022)](https://arxiv.org/abs/2211.17192): đọc mục 2.3 (quy tắc giữ với xác suất min(1, p/q) và lấy lại từ max(0, p − q)), rồi phần phân tích số token mỗi lượt và mức tăng tốc kỳ vọng (Định lý 3.8, nguồn của công thức ở mục 8). Tóm tắt nói rõ không cần train lại hay đổi kiến trúc, đầu ra giữ nguyên phân phối, và đạt 2–3 lần trên T5-XXL (Câu 11).
- [Frantar và cộng sự, GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers (ICLR 2023)](https://arxiv.org/abs/2210.17323): đọc tóm tắt và phần thuật toán (lượng tử hoá từng cột rồi dùng thông tin bậc hai xấp xỉ để bù sai số vào các cột chưa làm), rồi bảng kết quả 3 và 4 bit. Tóm tắt ghi model 175B lượng tử hoá trong khoảng 4 giờ GPU, chạy được trên một GPU, nhanh hơn fp16 khoảng 3,25 lần trên A100 và 4,5 lần trên A6000. Đây là ví dụ rõ nhất cho ý "không chỉ làm tròn từng số" (Câu 10).
- [ggml-org/llama.cpp, README](https://github.com/ggml-org/llama.cpp): đọc mục Description (lượng tử hoá nguyên 1,5 đến 8 bit, hỗ trợ Metal và CUDA), Supported backends và Quick start (tải và chạy một model GGUF từ Hugging Face bằng cờ -hf). Sau khi chạy thử, chia token/giây đo được cho trần băng thông ÷ kích thước file để thấy decode memory-bound trên chính máy mình. Câu lệnh trong Quick start đổi theo phiên bản, nên làm theo README lúc bạn cài (Câu 6, 10).
