# Tuần 10 — GPT từ đầu và cổng 2

## Tổng quan tuần 10

Tuần này bạn tự viết một Transformer decoder hoàn chỉnh và train nó trên RTX 5060. Đây là cùng họ kiến trúc mà các bài báo GPT công bố, và là nền của Claude, Gemini, ChatGPT. Model của bạn nhỏ hơn hàng chục nghìn lần, và các lab thương mại không công bố đủ chi tiết kiến trúc hiện tại của họ. Nhưng các mảnh ghép cơ bản (attention, FFN, residual, LayerNorm, dự đoán token kế tiếp) là như nhau. Cuối tuần là **cổng 2**: điểm kiểm tra bạn đã thật sự hiểu Chặng 2 hay chưa.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Viết từ đầu các lớp `Head`/`MultiHeadAttention`, `FeedForward`, `Block`, `GPT` bằng PyTorch. Model chạy forward với shape đúng `(B, T, V)`.
2. Đếm số tham số bằng tay theo công thức. Kết quả khớp **chính xác** với `sum(p.numel() for p in model.parameters())`.
3. Train GPT khoảng 10,6 triệu tham số (không tính embedding; 13,9 triệu nếu tính) trên 10–50 MB Wikipedia tiếng Việt, dùng tokenizer BPE của Lab 4. Val loss giảm ổn định từ khoảng 9,0 (= ln 8192) xuống dưới khoảng 4,5.
4. Sinh 5 đoạn văn tiếng Việt phần lớn đúng chính tả, và vẽ bản đồ attention cho một câu.
5. Xoá hàm attention rồi viết lại trong 30 phút, chạy lại vẫn ra cùng loss.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| Mô hình ngôn ngữ, cross-entropy, sinh văn bản bằng lấy mẫu | Tuần 7 | Hàm loss, hàm `generate` |
| Khởi tạo trọng số, chuẩn hoá (BatchNorm/LayerNorm), AdamW, lịch learning rate | Tuần 8 | Block pre-norm, vòng lặp train, warmup + cosine |
| BPE tokenizer (Lab 4), Q/K/V, softmax, causal mask | Tuần 9 | Tokenize dữ liệu, lớp attention |
| Tensor, broadcasting, `nn.Module`, `autograd` | Chặng 1 | Mọi đoạn code |

Nếu còn lúng túng với causal mask hoặc vì sao chia cho √d, đọc lại Bài giảng 2 của tuần 9 trước buổi 1.

### Bản đồ khái niệm

| Khái niệm tuần này | Dùng lại ở đâu sau này |
| --- | --- |
| Token embedding + position embedding | So sánh với RoPE trong Llama/Qwen (Chặng 3); chạy LLM local |
| Multi-head causal self-attention | KV cache khi suy luận, FlashAttention, GQA (Chặng 3, tuần CUDA) |
| FeedForward 4× | Mixture-of-Experts thay FFN bằng nhiều "chuyên gia" |
| Residual + pre-norm LayerNorm | RMSNorm trong Llama; lý do model sâu train được |
| Weight tying | Tiết kiệm tham số ở model nhỏ; đọc config model mở |
| Đếm tham số ≈ 12·L·d² + V·d | Ước tính VRAM khi fine-tune, khi chọn model chạy trên M3 |
| FLOPs ≈ 6·N mỗi token | Scaling law, ước tính chi phí train |
| bf16 autocast, AdamW, warmup + cosine | Fine-tune bằng LoRA (TRL/PEFT), mọi lần train sau |
| Bản đồ attention | Interpretability: các lab dùng nó để "nhìn vào" model |

### Lịch bốn buổi

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Karpathy "Let's build GPT" từ đầu tới hết self-attention một head (mốc 01:21:59). Gõ lại từng dòng, chạy trên Mac (Shakespeare, ký tự) | [Video](https://www.youtube.com/watch?v=kCc8FmEb1nY) + Bài giảng 1 mục 1–3 | `gpt_shakespeare.py` chạy với 1 head, loss giảm | 3 |
| 2 | Phần còn lại của video: multi-head, FFN, residual, LayerNorm, dropout, scale up. Đếm tham số bằng tay và bằng code | Video từ 01:21:59 + Bài giảng 1 mục 4–10 | `model.py` hoàn chỉnh; bảng đếm tham số khớp code | 3 |
| 3 | Đọc mục 3 của "Attention Is All You Need". Lab 5: chuẩn bị dữ liệu Wikipedia tiếng Việt, sang PC train \~10M tham số, log loss mỗi 100 bước | [Bài báo](https://arxiv.org/abs/1706.03762) + Bài giảng 2 + Hướng dẫn lab bước 1–6 | `train.bin`, `val.bin`, `train_log.csv`, checkpoint | 3 |
| 4 | Sinh 5 đoạn văn; vẽ bản đồ attention một câu; viết README. Làm đề cổng 2 | Hướng dẫn lab bước 7–9 + mục Bài tập | `samples.txt`, `attention.png`, README; kết quả cổng 2 | 3 |

Mẹo phân bổ: buổi 3 nên bắt đầu bằng bước tải dữ liệu (chạy nền 10–20 phút) rồi mới đọc bài báo. Như vậy khi đọc xong là có dữ liệu để train.

### Đọc mục 3 bài báo: tra từng mục với code

Buổi 3 đọc mục 3 của "Attention Is All You Need" (khoảng 60 phút, bỏ qua mục 4–7). Lúc này bạn đã gõ xong `model.py`, nên mục tiêu là nhận ra mỗi công thức chính là dòng code nào, và GPT tuần này khác bài báo ở đâu.

| Mục | Bài báo nói gì | Ứng với code của bạn | GPT tuần này khác ở đâu |
| --- | --- | --- | --- |
| 3 và Hình 1 | Kiến trúc encoder–decoder cho dịch máy | Chỉ nửa bên phải (decoder) | GPT bỏ hẳn encoder |
| 3.1 | Mỗi bên N = 6 lớp, d\_model = 512; mỗi lớp con bọc bằng LayerNorm(x + Sublayer(x)) | `n_layer`, `n_embd`, residual | Bài báo dùng post-norm, ta dùng pre-norm. Mỗi lớp decoder có 3 lớp con (thêm cross-attention), Block của ta có 2 |
| 3.2.1 | Scaled dot-product attention; chú thích cuối trang giải thích vì sao chia √d\_k | Nhánh `use_flash = False` của `CausalSelfAttention` | Giống hệt |
| 3.2.2 | Multi-head, h = 8, d\_k = d\_v = 64, có ma trận W^O | `qkv` gộp + `proj` | Ta dùng h = 6, hs = 64 |
| 3.2.3 | Ba chỗ dùng attention; che tương lai bằng cách đặt −∞ trước softmax | `mask` + `masked_fill` | Chỉ giữ loại self-attention có che của decoder |
| 3.3 | FFN "position-wise", d\_ff = 2048 = 4 × 512, ReLU | `FeedForward` | GELU thay ReLU, giữ tỉ lệ 4× |
| 3.4 | Embedding và lớp trước softmax dùng chung ma trận; nhân embedding với √d\_model | Weight tying | Không nhân √d\_model (GPT-2 cũng không), vì đã init std 0,02 |
| 3.5 | Mã hoá vị trí bằng hàm sin/cos cố định | `pos_emb` | Ta dùng bảng vị trí học được; Bài 14 cài thử sin/cos |

Ba chỗ bài báo lướt qua mà người mới hay vướng:

- **"Sublayer" là gì.** Là hàm attention hoặc FFN. LayerNorm(x + Sublayer(x)) chính là residual cộng chuẩn hoá, chỉ khác chỗ đặt LayerNorm so với `Block` của bạn.
- **Ba kiểu attention ở 3.2.3.** (a) Encoder tự nhìn mình, không che: bỏ `mask` khỏi code của bạn là ra loại này, dùng cho phân loại câu. (b) Decoder tự nhìn mình, có che: loại duy nhất GPT dùng. (c) Cross-attention: query lấy từ decoder, key và value lấy từ đầu ra encoder (câu nguồn khi dịch).
- **"Position-wise" ở 3.3.** Cùng một cặp ma trận W₁, W₂ áp cho mọi vị trí, độc lập nhau. Đúng như `nn.Linear` áp lên tensor `(B, T, d)`: nó chỉ nhân chiều cuối, không trộn các token.

### Cổng 2 đạt khi

- Lab 3, Lab 4, Lab 5 đã commit lên repo, có README.
- Loss Lab 5 giảm ổn định (không NaN, không nhảy vọt), văn bản sinh ra phần lớn đúng chính tả tiếng Việt.
- Xoá hàm attention, viết lại trong 30 phút, chạy đúng.
- Trả lời đúng ≥ 4/5 câu hỏi về tuần 7–9 và 7 câu kiểm tra Phần A1. Đề mẫu ở mục Bài tập.

## Bài giảng 1 — Khối Transformer decoder từng mảnh

Mục tiêu: cuối bài bạn có file `model.py` hoàn chỉnh (khoảng 150 dòng), hiểu từng dòng, và đếm được chính xác số tham số. Video Karpathy dạy theo thứ tự "từ bigram đi lên". Bài này đi theo thứ tự "từ sơ đồ đi xuống", để bạn có hai góc nhìn. Ký hiệu dùng suốt bài: B = batch, T = số token trong một chuỗi, d = `n_embd`, h = `n_head`, V = `vocab_size`, L = `n_layer`.

### 1. Bức tranh tổng thể

**Vì sao cần:** GPT chỉ làm một việc: nhận T token, trả về phân phối xác suất cho token kế tiếp tại **mỗi** vị trí. Mọi thành phần bên dưới phục vụ việc đó.

**Trực giác:** hình dung một dãy bàn học, mỗi token ngồi một bàn và cầm một tờ giấy ghi 384 con số. Mỗi Block có hai pha. Pha attention: mỗi token nhìn sang các bàn **phía trước** và chép thêm thông tin vào giấy của mình. Pha FFN: mỗi token tự xử lý tờ giấy của mình, không nhìn ai. Lặp lại L lần, rồi đọc tờ giấy cuối cùng để đoán từ tiếp theo.

```mermaid
flowchart TD
    A["idx: B x T số nguyên"] --> B1["tok_emb: B x T x d"]
    A --> B2["pos_emb: T x d"]
    B1 --> C(("+"))
    B2 --> C
    C --> D["Block 1"]
    D --> E["... Block L"]
    E --> F["ln_f: LayerNorm"]
    F --> G["lm_head: d -> V, dùng chung trọng số với tok_emb"]
    G --> H["logits: B x T x V"]
    H --> I["cross_entropy với targets"]
```

Bên trong mỗi Block (pre-norm):

```mermaid
flowchart LR
    X["x: B x T x d"] --> N1["LayerNorm 1"] --> AT["Multi-head causal attention"] --> P1(("+"))
    X --> P1
    P1 --> N2["LayerNorm 2"] --> FF["FFN: d -> 4d -> d"] --> P2(("+"))
    P1 --> P2
    P2 --> Y["x mới: B x T x d"]
```

Shape không đổi qua mỗi Block: vào `(B, T, d)`, ra `(B, T, d)`. Nhờ vậy ta xếp chồng bao nhiêu Block cũng được.

### 2. Token embedding và position embedding

**Vì sao cần:** mạng nơ-ron không tính toán được với số hiệu token (số 1532 không "gần" số 1533 về nghĩa). Ta cần mỗi token là một vector học được. Thêm nữa, attention không biết thứ tự: "chó cắn người" và "người cắn chó" sẽ giống nhau nếu không có thông tin vị trí.

**Trực giác:** `tok_emb` là một cuốn từ điển V dòng, mỗi dòng d con số. Tra token số i = lấy dòng i. `pos_emb` là từ điển thứ hai, tra theo vị trí 0, 1, …, T−1. Hai vector được cộng lại, giống dán thêm nhãn "tôi đứng thứ mấy" vào nghĩa của từ.

**Ví dụ số tính tay:** V = 3, d = 2, block\_size = 2.

- tok\_emb = \[\[0,1; 0,2\], \[0,5; −0,3\], \[0,0; 0,4\]\] (dòng 0, 1, 2).
- pos\_emb = \[\[1,0; 0,0\], \[0,0; 1,0\]\] (vị trí 0, 1).
- Chuỗi idx = \[2, 0\]. Bước 1: tra tok\_emb → \[0,0; 0,4\] và \[0,1; 0,2\].
- Bước 2: cộng pos\_emb theo vị trí → \[0,0+1,0; 0,4+0,0\] = \[1,0; 0,4\] và \[0,1+0,0; 0,2+1,0\] = \[0,1; 1,2\].

**Công thức:**

```latex
x_t^{(0)} = E_{\text{tok}}[\mathrm{idx}_t] + E_{\text{pos}}[t], \qquad E_{\text{tok}} \in \mathbb{R}^{V \times d},\; E_{\text{pos}} \in \mathbb{R}^{T_{\max} \times d}
```

**Code:** trong `GPT.forward`, `self.tok_emb(idx)` cho `(B, T, d)`; `self.pos_emb(torch.arange(T))` cho `(T, d)`. Broadcasting tự cộng `(T, d)` vào từng phần tử của batch. Toàn bộ code nằm ở mục 8.

**Liên hệ LLM:** GPT-2 dùng đúng kiểu position embedding học được này. Bài báo gốc 2017 dùng sin/cos cố định (mục 3.5). Model mở hiện nay như Llama, Qwen dùng RoPE: xoay Q và K theo vị trí thay vì cộng vào x. Claude, Gemini, GPT-5.x không công bố cách mã hoá vị trí. Hệ quả quan trọng: model của bạn **không thể** đọc quá 256 token, vì `pos_emb` chỉ có 256 dòng.

### 3. Self-attention một head

**Vì sao cần:** để đoán từ sau "Thủ đô của Việt Nam là", token cuối phải lấy thông tin từ "Việt Nam" ở xa phía trước. Attention cho mỗi token tự chọn nên lấy bao nhiêu từ mỗi token trước nó.

**Trực giác** (đã học tuần 9): mỗi token phát ra ba vector. Query = "tôi đang tìm gì". Key = "tôi có gì". Value = "nếu bạn chọn tôi, đây là thứ bạn nhận". Điểm Q·K cao thì lấy nhiều Value hơn. Causal mask cấm nhìn tương lai, nếu không model sẽ "chép đáp án" khi train.

**Bước đệm: trung bình quá khứ bằng một phép nhân ma trận** (đoạn video ngay trước mốc 01:02:00). Cách đơn giản nhất để vị trí t "biết" quá khứ là lấy trung bình các vector từ 0 tới t. Attention chỉ nâng cấp ý này: thay trung bình đều bằng trung bình có trọng số do dữ liệu quyết định.

**Ví dụ số tính tay:** T = 3, mỗi token chỉ có một số (C = 1), x = \[1, 2, 6\]. Vị trí 0: trung bình \[1\] = 1. Vị trí 1: (1 + 2) / 2 = 1,5. Vị trí 2: (1 + 2 + 6) / 3 = 3. Viết thành ma trận, hàng t là trọng số của vị trí t:

```latex
W = \begin{pmatrix} 1 & 0 & 0 \\ \tfrac12 & \tfrac12 & 0 \\ \tfrac13 & \tfrac13 & \tfrac13 \end{pmatrix}, \qquad W x = \begin{pmatrix} 1 \\ 1{,}5 \\ 3 \end{pmatrix}
```

W là ma trận tam giác dưới, mỗi hàng chia đều cho tổng bằng 1. Có thể tạo W đúng theo cách attention làm: cho mọi điểm bằng 0, đặt −∞ ở các ô tương lai, rồi softmax từng hàng. e⁰ = 1 chia đều cho t + 1 ô quá khứ, còn e^(−∞) = 0. Attention chỉ thay các số 0 đó bằng điểm q·k/√hs.

**Code** (đã chạy, numpy 2.x; video viết cùng ý bằng `torch.tril` và `F.softmax`). Ba cách phải cho cùng kết quả:

```python
# trung_binh_qua_khu.py — ba cách tính trung bình quá khứ, phải cho cùng kết quả
import numpy as np

rng = np.random.default_rng(1337)
B, T, C = 4, 8, 2
x = rng.standard_normal((B, T, C))

# Cách 1: vòng for (chậm, dễ hiểu)
xbow = np.zeros((B, T, C))
for b in range(B):
    for t in range(T):
        xbow[b, t] = x[b, : t + 1].mean(axis=0)       # trung bình vị trí 0..t

# Cách 2: nhân ma trận tam giác dưới đã chia đều mỗi hàng
W = np.tril(np.ones((T, T)))
W = W / W.sum(axis=1, keepdims=True)                 # mỗi hàng cộng = 1
xbow2 = W @ x                                        # (T, T) @ (B, T, C) -> (B, T, C)

# Cách 3: điểm 0, che tương lai bằng -inf, rồi softmax (dạng attention dùng)
S = np.where(np.tril(np.ones((T, T))) == 1, 0.0, -np.inf)
W3 = np.exp(S - S.max(axis=1, keepdims=True))
W3 = W3 / W3.sum(axis=1, keepdims=True)
xbow3 = W3 @ x

print(np.allclose(xbow, xbow2), np.allclose(xbow, xbow3))
print(W3[:3, :3].round(3))

# Ví dụ tính tay: T = 3, C = 1, x = [1, 2, 6]
W_small = np.tril(np.ones((3, 3)))
W_small = W_small / W_small.sum(axis=1, keepdims=True)
print(W_small @ np.array([1.0, 2.0, 6.0]))
```

Kết quả thật:

```bash
True True
[[1.    0.    0.   ]
 [0.5   0.5   0.   ]
 [0.333 0.333 0.333]]
[1.  1.5 3. ]
```

Phép `W @ x` với W shape (T, T) và x shape (B, T, C) chạy riêng cho từng phần tử của batch: các chuỗi khác nhau trong batch không bao giờ trộn vào nhau. Đây cũng là lý do ma trận attention có shape (B, T, T) chứ không phải (B·T, B·T).

**Ví dụ số tính tay:** 3 token, điểm q·k/√d đã tính sẵn. Value của 3 token: v₁ = \[1, 0\], v₂ = \[0, 1\], v₃ = \[1, 1\].

|  | key 1 | key 2 | key 3 |
| --- | --- | --- | --- |
| query 1 | 2 | (che) | (che) |
| query 2 | 1 | 3 | (che) |
| query 3 | 0 | 2 | 2 |

1. Dòng 1: chỉ có một ô → softmax = \[1, 0, 0\]. Output = v₁ = \[1, 0\].
2. Dòng 2: e¹ = 2,718; e³ = 20,086; tổng 22,804 → \[0,119; 0,881; 0\]. Output = 0,119·\[1,0\] + 0,881·\[0,1\] = \[0,119; 0,881\].
3. Dòng 3: e⁰ = 1; e² = 7,389 (hai lần); tổng 15,778 → \[0,063; 0,468; 0,468\]. Output = \[0,063 + 0,468; 0,468 + 0,468\] = \[0,532; 0,937\].

Mỗi dòng của ma trận sau softmax cộng lại bằng 1, và các ô bị che bằng 0 chính xác.

**Công thức:**

```latex
\mathrm{Attention}(Q,K,V) = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}} + M\right)V, \qquad M_{ij} = \begin{cases} 0 & j \le i \\ -\infty & j > i \end{cases}
```

**Code** (giống video tại mốc 01:02:00, dùng cho buổi 1):

```python
import torch
import torch.nn as nn
from torch.nn import functional as F

class Head(nn.Module):
    """Một head self-attention có causal mask."""
    def __init__(self, n_embd, head_size, block_size, dropout=0.0):
        super().__init__()
        self.key = nn.Linear(n_embd, head_size, bias=False)
        self.query = nn.Linear(n_embd, head_size, bias=False)
        self.value = nn.Linear(n_embd, head_size, bias=False)
        # tril là buffer: đi theo model sang GPU, nhưng không phải tham số học
        self.register_buffer("tril", torch.tril(torch.ones(block_size, block_size)))
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        B, T, C = x.shape
        k = self.key(x)                                       # (B, T, hs)
        q = self.query(x)                                     # (B, T, hs)
        wei = q @ k.transpose(-2, -1) * k.shape[-1] ** -0.5   # (B, T, T)
        wei = wei.masked_fill(self.tril[:T, :T] == 0, float("-inf"))
        wei = F.softmax(wei, dim=-1)
        wei = self.dropout(wei)
        v = self.value(x)                                     # (B, T, hs)
        return wei @ v                                        # (B, T, hs)

# Kiểm tra lại ví dụ tính tay ở trên
S = torch.tensor([[2., 0, 0], [1, 3, 0], [0, 2, 2]])
S = S.masked_fill(torch.tril(torch.ones(3, 3)) == 0, float("-inf"))
A = F.softmax(S, dim=-1)
V = torch.tensor([[1., 0], [0, 1], [1, 1]])
print(A.round(decimals=3))
print((A @ V).round(decimals=3))
```

Kết quả kỳ vọng: dòng `A` là \[1, 0, 0\], \[0,119; 0,881; 0\], \[0,063; 0,468; 0,468\]. Dòng `A @ V` là \[1, 0\], \[0,119; 0,881\], \[0,532; 0,937\].

**Liên hệ LLM:** đây là phép tính tốn nhất khi ngữ cảnh dài. Ma trận `wei` có T×T phần tử. Với ngữ cảnh 1 triệu token, ma trận này không thể lưu nguyên. FlashAttention tính nó theo từng khối mà không bao giờ lưu toàn bộ (tuần CUDA sẽ nói kỹ).

### 4. Multi-head attention và gộp QKV

**Vì sao cần:** một head chỉ tính một kiểu "quan tâm". Nhưng một token cần nhiều thứ cùng lúc: chủ ngữ ở đâu, dấu ngoặc đã đóng chưa, từ liền trước là gì.

**Trực giác:** thay vì một người đọc toàn bộ 384 chiều, ta chia cho 6 người, mỗi người 64 chiều, tự quyết định nhìn đâu. Sau đó ghép 6 bản ghi chú lại (384 chiều) và đi qua một lớp `proj` để trộn.

**Ví dụ số:** d = 384, h = 6 → head\_size = 64. 6 head riêng, mỗi head có 3 ma trận 384×64 = 3 × 24.576 = 73.728 tham số. 6 head = 442.368. Gộp thành một `nn.Linear(384, 1152)`: 384 × 1152 = 442.368. **Giống hệt**, nhưng một phép nhân ma trận lớn chạy nhanh hơn 18 phép nhân nhỏ trên GPU.

**Công thức** (mục 3.2.2 bài báo):

```latex
\mathrm{MultiHead}(X) = \mathrm{Concat}(\mathrm{head}_1,\dots,\mathrm{head}_h)\,W^O, \qquad \mathrm{head}_i = \mathrm{Attention}(XW_i^Q, XW_i^K, XW_i^V)
```

**Code:** đọc lớp `CausalSelfAttention` ở mục 8. Mấu chốt là đổi shape:

- `self.qkv(x)` → `(B, T, 3d)`, `.split(d, dim=2)` → ba tensor `(B, T, d)`.
- `.view(B, T, h, hs)` tách d thành h × hs; `.transpose(1, 2)` → `(B, h, T, hs)`. Giờ mỗi head là một "batch" riêng.
- `q @ k.transpose(-2, -1)` → `(B, h, T, T)`: mỗi head có ma trận attention riêng.
- Sau `att @ v` → `(B, h, T, hs)`; `.transpose(1, 2).contiguous().view(B, T, d)` ghép lại.

`.contiguous()` cần vì sau `transpose` bộ nhớ không còn liền mạch, và `view` sẽ báo lỗi. Lớp này có cờ `use_flash`. Khi `True`, nó gọi `F.scaled_dot_product_attention(..., is_causal=True)`, nhanh và ít bộ nhớ hơn. Khi `False`, nó tự tính và lưu `last_att` để vẽ bản đồ attention ở buổi 4.

**Liên hệ LLM:** model mở lớn dùng biến thể GQA (Grouped-Query Attention): nhiều head Q dùng chung một cặp K, V. Mục đích là giảm KV cache khi suy luận. Bạn sẽ thấy `num_key_value_heads` trong file config của Llama/Qwen ở Chặng 3.

### 5. FeedForward 4×

**Vì sao cần:** attention chỉ là trung bình có trọng số của các Value, gần như tuyến tính. Model cần chỗ để "suy nghĩ" phi tuyến trên thông tin vừa gom được. Nghiên cứu interpretability cho thấy nhiều kiến thức dạng sự kiện được lưu trong các lớp FFN.

**Trực giác:** mở rộng 384 chiều lên 1536 "ô nhớ", bật tắt từng ô bằng GELU, rồi nén về 384. Mỗi token làm việc này một mình, không nhìn token khác.

**Ví dụ số:** d = 384. `fc`: 384 × 1536 + 1536 = 591.360. `proj`: 1536 × 384 + 384 = 590.208. Tổng FFN = 1.181.568, gấp đôi attention (590.208). Hai phần ba tham số của mỗi Block nằm ở FFN.

**Công thức:**

```latex
\mathrm{FFN}(x) = W_2\,\mathrm{GELU}(W_1 x + b_1) + b_2, \qquad W_1 \in \mathbb{R}^{4d \times d},\; W_2 \in \mathbb{R}^{d \times 4d}
```

Bài báo gốc dùng ReLU và d\_ff = 2048 = 4 × 512. GPT-2 đổi sang GELU.

**Liên hệ LLM:** Llama/Qwen dùng SwiGLU (ba ma trận thay vì hai). Model Mixture-of-Experts thay mỗi FFN bằng nhiều FFN "chuyên gia" và mỗi token chỉ dùng vài chuyên gia. Google công bố Gemini dùng MoE từ thế hệ 1.5; Anthropic và OpenAI không công bố chi tiết này cho Claude và GPT-5.x.

### 6. Residual và LayerNorm pre-norm

**Vì sao cần:** chồng 6 (hoặc 100) lớp lên nhau thì gradient dễ biến mất hoặc bùng nổ (tuần 8). Residual tạo "đường cao tốc" cho gradient. LayerNorm giữ độ lớn của vector đầu vào mỗi lớp ổn định.

**Trực giác:** `x = x + f(x)` nghĩa là mỗi lớp chỉ **viết thêm ghi chú** vào x, không xóa bản gốc. Đạo hàm của x + f(x) theo x là 1 + f′(x), nên gradient luôn có phần "1" chảy thẳng về đầu mạng. Pre-norm đặt LayerNorm **trước** f, nên đường cao tốc x không bị chuẩn hoá chặn lại.

**Ví dụ số tính tay** (LayerNorm một vector x = \[1, 2, 3, 6\], trọng số γ = 1, β = 0):

1. Trung bình: (1 + 2 + 3 + 6) / 4 = 3.
2. Phương sai: ((−2)² + (−1)² + 0² + 3²) / 4 = 14 / 4 = 3,5. Độ lệch chuẩn √3,5 = 1,871.
3. Chuẩn hoá: \[−2, −1, 0, 3\] / 1,871 = \[−1,069; −0,535; 0; 1,604\].

Kết quả có trung bình 0 và phương sai 1. Khác BatchNorm (tuần 8): LayerNorm tính trên **các chiều của một token**, không phụ thuộc token khác hay batch khác.

**Công thức:**

```latex
\mathrm{LN}(x) = \gamma \odot \frac{x - \mu}{\sqrt{\sigma^2 + \epsilon}} + \beta, \qquad \mu = \tfrac{1}{d}\sum_i x_i,\; \sigma^2 = \tfrac{1}{d}\sum_i (x_i - \mu)^2
```

```latex
\text{Pre-norm (GPT-2, model này):}\quad x \leftarrow x + \mathrm{Attn}(\mathrm{LN}_1(x)),\quad x \leftarrow x + \mathrm{FFN}(\mathrm{LN}_2(x))
```

```latex
\text{Post-norm (bài báo 2017):}\quad x \leftarrow \mathrm{LN}(x + \mathrm{Sublayer}(x))
```

**Code:**

```python
import torch
import torch.nn as nn

x = torch.tensor([[1., 2., 3., 6.]])
ln = nn.LayerNorm(4)                       # γ khởi tạo = 1, β = 0
print(ln(x).detach().round(decimals=3))    # tensor([[-1.069, -0.535, 0.000, 1.604]])
print(sum(p.numel() for p in ln.parameters()))  # 8 = 2·d (γ và β)
```

**Liên hệ LLM:** model mở hiện đại dùng RMSNorm, bỏ bước trừ trung bình và bỏ β. Ý tưởng "residual stream" (dòng x chảy suốt các Block) là nền tảng của các nghiên cứu interpretability của Anthropic.

### 7. Dropout

**Vì sao cần:** model 13,9 triệu tham số trên vài chục triệu token dễ học thuộc. Dropout chống học thuộc bằng cách ngẫu nhiên tắt một phần neuron khi train.

**Trực giác:** giống một đội bóng mà mỗi buổi tập vắng ngẫu nhiên 10% cầu thủ. Không ai được dựa hẳn vào một người.

**Ví dụ số:** p = 0,1, vector \[2, 4, 6, 8, 10\]. Giả sử phần tử thứ 2 bị tắt. Phần còn lại nhân 1/(1 − 0,1) = 1,111 → \[2,222; 0; 6,667; 8,889; 11,111\]. Phép nhân bù giữ kỳ vọng không đổi. Ở `model.eval()`, dropout không làm gì.

**Vị trí trong model:** sau embedding, trên ma trận attention, sau `proj` của attention, sau FFN. **Liên hệ LLM:** pretraining LLM lớn thường đặt dropout = 0 vì dữ liệu quá nhiều, mỗi token chỉ gặp khoảng một lần. Model của bạn gặp lại dữ liệu nhiều lần nên cần 0,1.

### 8. Ghép lại: file model.py hoàn chỉnh

Thêm ba ý mới ở lớp `GPT`:

- **lm\_head**: `nn.Linear(d, V)` biến vector cuối cùng thành V điểm (logits), mỗi điểm cho một token.
- **Weight tying**: `lm_head.weight` có shape `(V, d)`, giống hệt `tok_emb.weight`. Ta dùng chung một ma trận (mục 3.4 bài báo). Trực giác: token có vector gần với trạng thái cuối thì được điểm cao. Tiết kiệm V × d = 3.145.728 tham số, tức 23% model của bạn.
- **Init nhỏ cho `proj`**: hai lớp ghi vào residual (`attn.proj`, `ffn.proj`) dùng std = 0,02/√(2L). Có 2L lớp cùng cộng vào x, nên thu nhỏ để phương sai của x không tăng theo độ sâu (ý tưởng từ GPT-2).

```python
# model.py — GPT decoder-only, chạy được trên CPU, MPS (Mac) và CUDA (PC)
import math
from dataclasses import dataclass

import torch
import torch.nn as nn
from torch.nn import functional as F


@dataclass
class GPTConfig:
    vocab_size: int = 8192   # bằng vocab của tokenizer Lab 4
    block_size: int = 256    # độ dài ngữ cảnh tối đa T
    n_layer: int = 6         # số Block
    n_head: int = 6          # số head; head_size = n_embd / n_head = 64
    n_embd: int = 384        # d, chiều vector của mỗi token
    dropout: float = 0.1


class CausalSelfAttention(nn.Module):
    """Multi-head causal self-attention, gộp Q, K, V vào một phép nhân ma trận."""

    def __init__(self, cfg: GPTConfig):
        super().__init__()
        assert cfg.n_embd % cfg.n_head == 0, "n_embd phải chia hết cho n_head"
        self.n_head = cfg.n_head
        self.dropout = cfg.dropout
        self.qkv = nn.Linear(cfg.n_embd, 3 * cfg.n_embd, bias=False)  # 3·d² tham số
        self.proj = nn.Linear(cfg.n_embd, cfg.n_embd)                  # d² + d tham số
        self.attn_drop = nn.Dropout(cfg.dropout)
        self.resid_drop = nn.Dropout(cfg.dropout)
        mask = torch.tril(torch.ones(cfg.block_size, cfg.block_size, dtype=torch.bool))
        self.register_buffer("mask", mask, persistent=False)  # buffer: không phải tham số
        self.use_flash = True    # True: kernel nhanh của PyTorch; False: tự tính, lưu được att
        self.last_att = None     # ma trận attention lần forward gần nhất (khi use_flash=False)

    def forward(self, x):
        B, T, C = x.shape
        hs = C // self.n_head
        q, k, v = self.qkv(x).split(C, dim=2)                 # mỗi cái (B, T, C)
        q = q.view(B, T, self.n_head, hs).transpose(1, 2)     # (B, nh, T, hs)
        k = k.view(B, T, self.n_head, hs).transpose(1, 2)
        v = v.view(B, T, self.n_head, hs).transpose(1, 2)
        if self.use_flash:
            y = F.scaled_dot_product_attention(
                q, k, v, dropout_p=self.dropout if self.training else 0.0, is_causal=True)
        else:
            att = (q @ k.transpose(-2, -1)) / math.sqrt(hs)    # (B, nh, T, T)
            att = att.masked_fill(~self.mask[:T, :T], float("-inf"))
            att = F.softmax(att, dim=-1)
            self.last_att = att.detach()
            att = self.attn_drop(att)
            y = att @ v                                         # (B, nh, T, hs)
        y = y.transpose(1, 2).contiguous().view(B, T, C)       # nối các head lại
        return self.resid_drop(self.proj(y))


class FeedForward(nn.Module):
    def __init__(self, cfg: GPTConfig):
        super().__init__()
        self.fc = nn.Linear(cfg.n_embd, 4 * cfg.n_embd)    # mở rộng 4×: 4d² + 4d
        self.proj = nn.Linear(4 * cfg.n_embd, cfg.n_embd)  # thu về d:   4d² + d
        self.drop = nn.Dropout(cfg.dropout)

    def forward(self, x):
        return self.drop(self.proj(F.gelu(self.fc(x))))


class Block(nn.Module):
    """Pre-norm: x = x + Attn(LN(x)); x = x + FFN(LN(x))."""

    def __init__(self, cfg: GPTConfig):
        super().__init__()
        self.ln1 = nn.LayerNorm(cfg.n_embd)
        self.attn = CausalSelfAttention(cfg)
        self.ln2 = nn.LayerNorm(cfg.n_embd)
        self.ffn = FeedForward(cfg)

    def forward(self, x):
        x = x + self.attn(self.ln1(x))   # token "nói chuyện" với nhau
        x = x + self.ffn(self.ln2(x))    # từng token "suy nghĩ" riêng
        return x


class GPT(nn.Module):
    def __init__(self, cfg: GPTConfig):
        super().__init__()
        self.cfg = cfg
        self.tok_emb = nn.Embedding(cfg.vocab_size, cfg.n_embd)
        self.pos_emb = nn.Embedding(cfg.block_size, cfg.n_embd)
        self.drop = nn.Dropout(cfg.dropout)
        self.blocks = nn.ModuleList([Block(cfg) for _ in range(cfg.n_layer)])
        self.ln_f = nn.LayerNorm(cfg.n_embd)
        self.lm_head = nn.Linear(cfg.n_embd, cfg.vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight   # weight tying: dùng chung 1 ma trận V×d
        self.apply(self._init_weights)
        for name, p in self.named_parameters():     # thu nhỏ init cho phép chiếu vào residual
            if name.endswith("proj.weight"):
                nn.init.normal_(p, mean=0.0, std=0.02 / math.sqrt(2 * cfg.n_layer))

    def _init_weights(self, m):
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)

    def forward(self, idx, targets=None):
        B, T = idx.shape
        assert T <= self.cfg.block_size, "chuỗi dài hơn block_size"
        pos = torch.arange(T, device=idx.device)
        x = self.drop(self.tok_emb(idx) + self.pos_emb(pos))  # (B,T,d) + (T,d) -> (B,T,d)
        for blk in self.blocks:
            x = blk(x)
        logits = self.lm_head(self.ln_f(x))                   # (B, T, V)
        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.view(-1, logits.size(-1)), targets.view(-1))
        return logits, loss

    @torch.no_grad()
    def generate(self, idx, max_new_tokens, temperature=1.0, top_k=None):
        for _ in range(max_new_tokens):
            idx_cond = idx[:, -self.cfg.block_size:]          # chỉ giữ T token cuối
            logits, _ = self(idx_cond)
            logits = logits[:, -1, :].float() / temperature   # chỉ cần vị trí cuối
            if top_k is not None:
                v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                logits[logits < v[:, [-1]]] = -float("inf")
            probs = F.softmax(logits, dim=-1)
            nxt = torch.multinomial(probs, num_samples=1)     # (B, 1)
            idx = torch.cat((idx, nxt), dim=1)
        return idx
```

### 9. Đếm tham số bằng tay

**Vì sao cần:** số tham số quyết định VRAM, thời gian train và "model có vừa máy không". Khi bạn đọc "model 8B" ở Chặng 3, bạn cần biết con số đó đến từ đâu.

**Trực giác:** một `nn.Linear(a, b)` có a × b trọng số cộng b bias. Một `nn.LayerNorm(d)` có 2d. Một `nn.Embedding(n, d)` có n × d. Chỉ cần cộng lại.

**Bảng công thức và số cụ thể cho cấu hình Lab 5** (d = 384, L = 6, V = 8192, T = 256):

| Thành phần | Công thức | Số tham số |
| --- | --- | --- |
| ln1 | 2d | 768 |
| attn.qkv (không bias) | 3d² | 442.368 |
| attn.proj | d² + d | 147.840 |
| ln2 | 2d | 768 |
| ffn.fc | 4d² + 4d | 591.360 |
| ffn.proj | 4d² + d | 590.208 |
| **Một Block** | **12d² + 10d** | **1.773.312** |
| 6 Block | L · (12d² + 10d) | 10.639.872 |
| tok\_emb (= lm\_head, dùng chung) | V · d | 3.145.728 |
| pos\_emb | T · d | 98.304 |
| ln\_f | 2d | 768 |
| **Tổng** |  | **13.884.672** |

**Công thức xấp xỉ:**

```latex
N \approx 12 \cdot L \cdot d^2 + V \cdot d = 12 \cdot 6 \cdot 384^2 + 8192 \cdot 384 = 10\,616\,832 + 3\,145\,728 = 13\,762\,560
```

Sai số so với con số đúng 13.884.672 là 0,9%, do bỏ qua bias, LayerNorm và pos\_emb. Phần thân (không tính embedding) là 10,64 triệu. Đây là "model \~10M" theo cách đếm của bài báo scaling law. Nếu muốn tổng đúng 10 triệu kể cả embedding, dùng d = 320, n\_head = 5: tổng 10.096.000.

**Kiểm tra chéo với video:** Karpathy dùng cùng thân (L = 6, d = 384, T = 256) với V = 65 ký tự và **không** tying, lm\_head có bias. Tính: 10.639.872 + 65·384 + 98.304 + 768 + (384·65 + 65) = 10.639.872 + 24.960 + 98.304 + 768 + 25.025 = **10.788.929**. Video in ra đúng "10.788929 M parameters". Nếu bạn ra số khác, bạn đang đặt `bias` khác video.

**Ví dụ số tính tay cấu hình nhỏ** (dùng cho test mục 10): V = 100, T = 16, L = 2, h = 2, d = 32.

1. Một Block: 12 · 32² + 10 · 32 = 12.288 + 320 = 12.608. Hai Block: 25.216.
2. tok\_emb: 100 · 32 = 3.200. pos\_emb: 16 · 32 = 512. ln\_f: 64.
3. Tổng: 25.216 + 3.200 + 512 + 64 = **28.992**.

### 10. Chạy thử forward trên CPU

Thêm đoạn sau vào cuối `model.py`. Chạy trên Mac hoặc PC bằng `python model.py`, không cần GPU.

```python
if __name__ == "__main__":
    torch.manual_seed(0)
    cfg = GPTConfig(vocab_size=100, block_size=16, n_layer=2, n_head=2, n_embd=32, dropout=0.0)
    model = GPT(cfg)
    print("so tham so:", sum(p.numel() for p in model.parameters()))
    idx = torch.randint(0, cfg.vocab_size, (4, 8))
    tgt = torch.randint(0, cfg.vocab_size, (4, 8))
    model.eval()
    logits, loss = model(idx, tgt)
    print("logits:", tuple(logits.shape), "loss: %.2f" % loss.item(),
          "ln(V): %.2f" % math.log(cfg.vocab_size))
    idx2 = idx.clone()
    idx2[:, -1] = (idx2[:, -1] + 1) % cfg.vocab_size       # đổi token cuối
    logits2, _ = model(idx2)
    print("causal dung:", torch.allclose(logits[:, :-1], logits2[:, :-1], atol=1e-6))
    for b in model.blocks:
        b.attn.use_flash = False                           # chuyển sang attention tự viết
    logits3, _ = model(idx)
    print("flash == tu viet:", torch.allclose(logits, logits3, atol=1e-5))
    print("att:", tuple(model.blocks[0].attn.last_att.shape))
    out = model.generate(idx[:1, :3], max_new_tokens=5)
    print("generate:", tuple(out.shape))
```

Kết quả kỳ vọng:

```bash
so tham so: 28992
logits: (4, 8, 100) loss: 4.61 ln(V): 4.61
causal dung: True
flash == tu viet: True
att: (4, 2, 8, 8)
generate: (1, 8)
```

Cách đọc từng dòng:

- **28992** khớp bảng tính tay. `model.parameters()` tự bỏ trùng ma trận dùng chung, nên weight tying được đếm một lần. Buffer `mask` không được đếm.
- **Loss ≈ ln V**: init nhỏ làm logits gần 0, phân phối gần đều, nên loss ≈ −ln(1/V). Chấp nhận sai lệch ±0,05. Nếu loss ban đầu lớn hơn nhiều (vd 6–7 với V = 100), init có vấn đề.
- **causal đúng = True**: đổi token cuối mà các vị trí trước không đổi. Nếu `False`, mask đang để lọt tương lai.
- **flash == tự viết = True**: hai cách tính attention cho cùng kết quả. Đây cũng là bài kiểm tra cho phần "xoá hàm attention viết lại" của cổng 2.

Với cấu hình Lab 5 (`GPTConfig()` mặc định), dòng đầu phải in **13884672**, và loss ban đầu ≈ ln 8192 = 9,01.

**Liên hệ LLM:** các lab thường chạy đúng kiểu kiểm tra này (đếm tham số, loss ban đầu = ln V, so kernel nhanh với bản tham chiếu) trước mỗi lần train tốn hàng triệu đô la. Bug phát hiện ở bước 0 rẻ hơn nhiều bug phát hiện sau ba tuần train.

### Hiểu lầm thường gặp

- **"Multi-head có nhiều tham số hơn single-head."** Không. Với cùng d, 6 head × 64 chiều có đúng số tham số như 1 head × 384 chiều. Chỉ cách chia việc thay đổi.
- **"Causal mask là để model chạy nhanh hơn."** Không. Mask để mỗi vị trí chỉ dùng quá khứ, nhờ đó một chuỗi T token cho T bài toán dự đoán hợp lệ cùng lúc.
- **"LayerNorm giống BatchNorm."** BatchNorm chuẩn hoá qua các mẫu trong batch. LayerNorm chuẩn hoá qua các chiều của một token, không phụ thuộc batch, nên hoạt động giống nhau khi train và khi sinh từng token.
- **"Weight tying là hai ma trận giống nhau lúc khởi tạo."** Không. Đó là **cùng một đối tượng** tham số; gradient từ cả hai chỗ cộng vào một ma trận. Viết `self.lm_head.weight = self.tok_emb.weight`, không phải `.data.copy_()`.

## Bài giảng 2 — Train GPT trên Wikipedia tiếng Việt

Model đã có. Bài này dựng phần còn lại: dữ liệu vào, vòng lặp train, đánh giá, sinh văn bản, và cách ước tính model có vừa RTX 5060 không. Trong các lab thật, phần này chiếm phần lớn công sức: kiến trúc vài trăm dòng, còn pipeline dữ liệu và hạ tầng train lớn hơn nhiều.

```mermaid
flowchart LR
    A["HF wikimedia/wikipedia 20231101.vi"] --> B["clean: NFC, cắt Tham khảo, lọc bài ngắn"]
    B --> C["tokenizer Lab 4 + EOT"]
    C --> D["train.bin / val.bin uint16"]
    D --> E["get_batch: x, y shape B x T"]
    E --> F["GPT + bf16 autocast"]
    F --> G["loss.backward, clip, AdamW, lr warmup+cosine"]
    G --> E
    F --> H["estimate_loss trên val, lưu ckpt.pt"]
    H --> I["generate, bản đồ attention"]
```

### 1. Lấy dữ liệu: một phần Wikipedia tiếng Việt

**Vì sao cần:** model học được gì hoàn toàn do dữ liệu quyết định. Shakespeare (1 MB) đủ để thử code. Để viết tiếng Việt đúng chính tả, cần vài chục MB văn bản tiếng Việt sạch.

**Trực giác:** bản dump đầy đủ của Wikipedia tiếng Việt là file nén XML chứa cú pháp wiki (`[[...]]`, `{{...}}`), phải tự gỡ. Hugging Face có bản đã gỡ sẵn thành văn bản thuần. Ta dùng bản này và chỉ lấy đủ số MB cần.

**Thông tin đã xác minh** (trang dataset trên Hugging Face, tháng 10/2026):

| Mục | Giá trị |
| --- | --- |
| Tên dataset | `wikimedia/wikipedia` |
| Config tiếng Việt | `20231101.vi` (dạng `ngày-dump.mã-ngôn-ngữ`) |
| Số bài | khoảng 1,29 triệu, chỉ có split `train` |
| Cột | `id`, `url`, `title`, `text` (đều là chuỗi) |

Dùng `streaming=True` để không tải cả bộ: thư viện đọc dần từng file parquet và trả từng bài.

```python
# Chạy trên PC hoặc Mac (cần mạng): pip install datasets
from datasets import load_dataset

ds = load_dataset("wikimedia/wikipedia", "20231101.vi", split="train", streaming=True)
for i, row in enumerate(ds):
    print(row["title"], "|", len(row["text"]), "ký tự |", row["text"][:80].replace("\n", " "))
    if i == 4:
        break
```

Kết quả kỳ vọng: 5 dòng, mỗi dòng một tiêu đề bài, độ dài, và 80 ký tự đầu. Nếu báo lỗi tên config, kiểm tra lại danh sách config trên trang dataset; có thể đã có bản dump mới hơn.

**Liên hệ LLM:** Wikipedia có trong dữ liệu pretraining của hầu hết LLM đã công bố thành phần dữ liệu (GPT-3, Llama). Nhưng nó chỉ là phần nhỏ; phần lớn là web đã lọc, sách, code. Anthropic, Google, OpenAI không công bố đầy đủ tỉ lệ dữ liệu cho Claude, Gemini, GPT-5.x.

### 2. Làm sạch văn bản

**Vì sao cần:** rác vào thì rác ra. Ba loại rác chính trong Wikipedia tiếng Việt: (1) dấu tiếng Việt mã hoá nhiều kiểu, (2) phần "Tham khảo", "Liên kết ngoài" toàn danh sách link, (3) rất nhiều bài sơ khai do bot tạo (loài sinh vật, đơn vị hành chính) lặp cùng một khuôn câu.

**Trực giác về NFC:** chữ "ệ" có thể lưu là **một** ký tự (dạng NFC) hoặc **ba** ký tự "e" + dấu mũ + dấu nặng (dạng NFD). Mắt người thấy y hệt, nhưng tokenizer thấy hai chuỗi byte khác nhau. Model sẽ phải học hai lần cùng một chữ.

**Ví dụ số tính tay:** từ "Việt".

1. Dạng NFC: V, i, ệ, t → 4 ký tự (code point).
2. Dạng NFD: V, i, e, dấu mũ (U+0302), dấu nặng (U+0323), t → 6 ký tự.
3. So sánh `"Việt" == unicodedata.normalize("NFD", "Việt")` cho `False`.

Lab 4 của bạn đã train BPE trên dạng nào thì lúc tokenize dữ liệu phải cùng dạng đó. Mặc định dùng NFC.

**Code** (đã chạy thử trên CPU):

```python
import re, unicodedata

CUT = re.compile(r"\n(Tham khảo|Chú thích|Liên kết ngoài|Xem thêm)\s*\n")

def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)   # 1 một dạng Unicode duy nhất cho dấu tiếng Việt
    m = CUT.search(text)                          # 2 cắt phần tham khảo/liên kết cuối bài
    if m:
        text = text[:m.start()]
    text = re.sub(r"[ \t]+", " ", text)          # 3 gộp khoảng trắng
    text = re.sub(r"\n{3,}", "\n\n", text)       # 4 tối đa một dòng trống
    return text.strip()

nfd = unicodedata.normalize("NFD", "Việt")
print(len("Việt"), len(nfd), "Việt" == nfd)
raw = "Hà Nội là thủ đô của Việt Nam.\n\n\n\nThành phố   nằm bên sông Hồng.\nTham khảo\n[1] abc"
print(repr(clean(raw)))
```

Kết quả thật:

```bash
4 6 False
'Hà Nội là thủ đô của Việt Nam.\n\nThành phố nằm bên sông Hồng.'
```

Bài ngắn hơn 500 ký tự sau khi làm sạch bị bỏ (tham số `--min_chars`). Ngưỡng này loại phần lớn bài sơ khai một-hai câu. Nếu văn bản sinh ra vẫn toàn "... là một loài ... được miêu tả khoa học năm ...", hãy nâng ngưỡng lên 1500.

**Liên hệ LLM:** lọc và khử trùng lặp dữ liệu là một mảng nghiên cứu lớn ở các lab. Các bộ dữ liệu mở như FineWeb công bố chi tiết pipeline lọc và cho thấy lọc tốt cải thiện model rõ rệt với cùng số token.

### 3. Tokenize và lưu uint16 bằng np.memmap

**Vì sao cần:** tokenize lại 50 MB mỗi lần train tốn nhiều phút (BPE viết bằng Python chậm). Tokenize một lần, lưu ra file nhị phân, sau đó đọc tức thì.

**Trực giác:** vocab 8192 < 65.536 = 2¹⁶, nên mỗi id vừa trong 2 byte (`uint16`). `np.memmap` cho phép coi file trên đĩa như một mảng numpy. Hệ điều hành chỉ nạp phần bạn đọc vào RAM. Các bài nối đuôi với nhau, ngăn cách bằng token `<|endoftext|>` (EOT) để model biết chỗ hết bài.

**Ví dụ số tính tay:** lấy 50 MB văn bản (50.000.000 byte). Giả sử tokenizer Lab 4 đạt 3,2 byte/token (con số này bạn tự đo, `prepare.py` in ra).

1. Số token: 50.000.000 / 3,2 ≈ 15,6 triệu.
2. Kích thước file: 15,6 triệu × 2 byte ≈ 31 MB (nhỏ hơn văn bản gốc).
3. Nếu lưu `int64` mặc định của Python/numpy: 15,6 triệu × 8 = 125 MB, gấp 4 lần.
4. Train 95%: khoảng 14,8 triệu token. Một bước dùng 64 × 256 = 16.384 token. 4000 bước = 65,5 triệu token ≈ 4,4 lượt qua dữ liệu (epoch).

**Công thức:**

```latex
\text{số epoch} = \frac{\text{max\_iters} \times B \times T}{\text{số token train}}, \qquad \text{dung lượng file} = 2 \times \text{số token (byte)}
```

**Code** (phần lõi của `prepare.py`; bản đầy đủ ở Hướng dẫn lab). Đã chạy thử trên CPU với tokenizer giả mức byte:

```python
import numpy as np

class ByteTok:   # tokenizer giả để thử: 256 byte + 1 token EOT; thay bằng tokenizer Lab 4
    vocab_size, eot = 257, 256
    def encode(self, s): return list(s.encode("utf-8"))
    def decode(self, ids): return bytes(i for i in ids if i < 256).decode("utf-8", "replace")

tok = ByteTok()
docs = ["Hà Nội là thủ đô của Việt Nam.\n\nThành phố nằm bên sông Hồng.", "Huế là cố đô."]
ids = []
for d in docs:
    ids.extend(tok.encode(d))
    ids.append(tok.eot)                     # ngăn cách các bài
arr = np.memmap("toy.bin", dtype=np.uint16, mode="w+", shape=(len(ids),))
arr[:] = ids
arr.flush()
del arr

data = np.memmap("toy.bin", dtype=np.uint16, mode="r")   # đọc lại, không nạp hết vào RAM
print("so token:", len(data), "kich thuoc file:", len(data) * 2, "byte")
```

Kết quả thật: `so token: 103 kich thuoc file: 206 byte`. Với tokenizer giả mức byte, số token bằng số byte UTF-8 cộng 2 token EOT. Tokenizer BPE thật sẽ cho ít token hơn nhiều.

**Liên hệ LLM:** nanoGPT và nhiều codebase mở lưu dữ liệu đúng kiểu này. Model có vocab lớn hơn 65.536 (nhiều model mở hiện nay có vocab 128k–256k) phải dùng `uint32`.

### 4. get\_batch: cắt batch (B, T)

**Vì sao cần:** GPU cần nhiều chuỗi cùng lúc để chạy hiệu quả. Mỗi bước train cần B chuỗi đầu vào x và B chuỗi đáp án y.

**Trực giác:** chọn ngẫu nhiên B vị trí bắt đầu trong file. Mỗi vị trí cắt T token làm x, và T token **lệch sang phải một ô** làm y. y\[t\] là token đứng ngay sau x\[t\].

**Ví dụ số tính tay:** data = \[5, 9, 2, 7, 3, 8, 1\], T = 3, vị trí bắt đầu i = 2.

1. x = data\[2:5\] = \[2, 7, 3\].
2. y = data\[3:6\] = \[7, 3, 8\].
3. Một chuỗi này chứa 3 bài dự đoán: thấy \[2\] → đoán 7; thấy \[2, 7\] → đoán 3; thấy \[2, 7, 3\] → đoán 8. Nhờ causal mask, cả 3 được tính trong một lần forward.
4. i lớn nhất hợp lệ: i + T + 1 ≤ len(data) → i ≤ 7 − 3 − 1 = 3. Vì vậy code dùng `randint(len(data) - T - 1)`, cho i từ 0 đến 2. Cách này bỏ qua vị trí cuối cùng, không ảnh hưởng gì khi file có hàng triệu token.

**Code** (đã chạy thử bản numpy trên CPU; bản PyTorch nằm trong `train.py`):

```python
import numpy as np

rng = np.random.default_rng(0)
data = np.memmap("toy.bin", dtype=np.uint16, mode="r")

def get_batch(data, B, T):
    ix = rng.integers(0, len(data) - T - 1, size=B)              # B vị trí bắt đầu
    x = np.stack([data[i:i + T].astype(np.int64) for i in ix])      # (B, T)
    y = np.stack([data[i + 1:i + 1 + T].astype(np.int64) for i in ix])
    return x, y

x, y = get_batch(data, 2, 8)
print(x.shape, y.shape, (x[:, 1:] == y[:, :-1]).all())   # y là x dịch trái 1 ô
```

Kết quả thật: `(2, 8) (2, 8) True`. `.astype(np.int64)` bắt buộc: `nn.Embedding` và `cross_entropy` cần id kiểu `long`. Trong `train.py`, trên CUDA ta thêm `pin_memory()` và `.to(device, non_blocking=True)` để chép sang GPU song song với tính toán. Card của bạn chạy PCIe 3.0 x8 (khoảng 8 GB/s). Một batch 64 × 256 × 8 byte × 2 (x và y) = 262 KB, chép mất khoảng 0,03 ms, nên PCIe không phải nút thắt ở đây.

### 5. Vòng lặp train: AdamW, warmup + cosine, clip gradient

**Vì sao cần:** đã học ở tuần 8. Tóm tắt: AdamW tự chỉnh bước cho từng tham số. Warmup tránh bước quá lớn khi trạng thái Adam còn chưa ổn định. Cosine giảm dần learning rate để "hạ cánh" vào điểm tốt. Clip gradient chặn một batch xấu làm hỏng model.

**Trực giác:** lái xe ra khỏi bãi: khởi động chậm (warmup), chạy nhanh trên đường lớn, giảm tốc dần khi gần đích (cosine).

**Ví dụ số tính tay:** max\_lr = 1e-3, min\_lr = 1e-4, warmup = 200, max\_iters = 4000.

1. it = 99 (đang warmup): lr = 1e-3 × (99 + 1) / 200 = 5,0e-4.
2. it = 200 (hết warmup): ratio = 0, cos(0) = 1, coeff = 1 → lr = 1e-3.
3. it = 2100 (giữa cosine): ratio = 1900 / 3800 = 0,5; cos(π/2) = 0; coeff = 0,5 → lr = 1e-4 + 0,5 × 9e-4 = 5,5e-4.
4. it = 4000: lr = min\_lr = 1e-4.

**Công thức:**

```latex
\mathrm{lr}(t) = \begin{cases} \mathrm{lr}_{\max} \cdot \dfrac{t+1}{W} & t < W \\[2mm] \mathrm{lr}_{\min} + \tfrac{1}{2}\left(1 + \cos\!\left(\pi \dfrac{t - W}{T_{\max} - W}\right)\right)(\mathrm{lr}_{\max} - \mathrm{lr}_{\min}) & W \le t < T_{\max} \end{cases}
```

**Code** (đã chạy thử trên CPU):

```python
import math

def get_lr(it, max_lr=1e-3, min_lr=1e-4, warmup=200, max_iters=4000):
    if it < warmup:                       # 1) warmup tuyến tính
        return max_lr * (it + 1) / warmup
    if it >= max_iters:                   # 3) hết lịch: giữ min
        return min_lr
    ratio = (it - warmup) / (max_iters - warmup)   # 2) cosine từ max về min
    coeff = 0.5 * (1 + math.cos(math.pi * ratio))
    return min_lr + coeff * (max_lr - min_lr)

for it in [0, 99, 199, 200, 2100, 3999, 4000]:
    print(f"it={it:5d}  lr={get_lr(it):.2e}")
```

Kết quả thật:

```bash
it=    0  lr=5.00e-06
it=   99  lr=5.00e-04
it=  199  lr=1.00e-03
it=  200  lr=1.00e-03
it= 2100  lr=5.50e-04
it= 3999  lr=1.00e-04
it= 4000  lr=1.00e-04
```

Một bước train đầy đủ gồm sáu dòng. Thứ tự quan trọng:

```python
for g in optimizer.param_groups:          # 1 đặt lr cho bước này
    g["lr"] = get_lr(it)
with ctx:                                 # 2 forward trong bf16 autocast
    _, loss = model(x, y)
optimizer.zero_grad(set_to_none=True)     # 3 xoá gradient cũ
loss.backward()                           # 4 tính gradient
norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)  # 5 chặn chuẩn gradient ≤ 1
optimizer.step()                          # 6 cập nhật tham số
```

AdamW tạo với `betas=(0.9, 0.95)` và hai nhóm tham số. Ma trận (`p.dim() >= 2`) có weight decay 0,1. Bias và LayerNorm không decay, vì kéo chúng về 0 không có ý nghĩa chống học thuộc. `fused=True` trên CUDA gộp cập nhật vào ít kernel hơn.

**Liên hệ LLM:** công thức warmup + cosine, betas (0,9; 0,95), weight decay 0,1, clip 1,0 là bộ tham số được công bố cho GPT-3 và Llama. Model lớn hiện nay có thể dùng lịch khác (vd WSD: warmup-stable-decay) hoặc optimizer khác; các lab thương mại thường không công bố.

### 6. estimate\_loss trên tập val

**Vì sao cần:** loss của một batch train rất nhiễu, và nó không cho biết model có đang học thuộc hay không. Cần trung bình nhiều batch, trên dữ liệu model chưa thấy.

**Trực giác:** đề thi thử và đề thi thật. Train loss là điểm trên bài đã làm; val loss là điểm trên bài mới. Khi train tiếp tục giảm mà val bắt đầu tăng, model đang học thuộc.

**Ví dụ số:** loss ban đầu phải ≈ ln 8192 = 9,01. Giả sử sau 4000 bước bạn thấy val = 4,0. Perplexity = e⁴ ≈ 54,6: model đang phân vân trung bình giữa khoảng 55 token, so với 8192 lúc đầu. Nếu train = 3,2 mà val = 4,3 và đang tăng, khoảng cách 1,1 cho thấy đã học thuộc: dừng sớm, thêm dữ liệu, hoặc tăng dropout.

**Code:** hàm `estimate_loss()` trong `train.py` gọi `model.eval()` (tắt dropout), chạy 50 batch mỗi tập dưới `torch.no_grad()`, lấy trung bình, rồi `model.train()` lại. Quên `model.train()` là lỗi rất hay gặp: dropout tắt luôn cho phần còn lại.

**Liên hệ LLM:** các lab theo dõi loss trên nhiều tập val riêng (code, toán, từng ngôn ngữ) để biết model đang tốt lên ở đâu. Phần Chặng 3 về đánh giá sẽ quay lại ý này.

### 7. bf16 autocast

**Vì sao cần:** tensor core của RTX 5060 nhân ma trận 16-bit nhanh hơn nhiều lần so với FP32, và activation 16-bit tốn nửa bộ nhớ.

**Trực giác:** một số thực 32-bit có 8 bit số mũ (phạm vi) và 23 bit định trị (độ chính xác). bf16 giữ nguyên 8 bit số mũ, chỉ còn 7 bit định trị: phạm vi như FP32, kém chính xác hơn. fp16 có 5 bit số mũ: chính xác hơn bf16 nhưng dễ tràn số (lớn nhất 65.504). Vì vậy fp16 cần `GradScaler`, bf16 thì không.

**Ví dụ số tính tay:**

1. 1 + 2⁻⁸ = 1,00390625. bf16 chỉ có 7 bit định trị, bước nhỏ nhất sau 1 là 2⁻⁷ = 0,0078. Số nằm đúng giữa 1 và 1,0078, làm tròn về số chẵn → **1,0**.
2. π = 3,14159 → bf16 = 3,140625 (sai 0,03%).
3. 262.016 trong fp16 → **inf** (vượt 65.504). Trong bf16 → 262.144 (sai 0,05%, nhưng không tràn).

Bài học: cộng một cập nhật nhỏ vào trọng số trong bf16 có thể mất hẳn. Vì vậy **trọng số và trạng thái Adam vẫn giữ FP32**. Autocast chỉ đổi phép nhân ma trận sang bf16, còn softmax, LayerNorm, cross-entropy tự được giữ FP32.

**Code** (các số đã kiểm tra bằng mô phỏng làm tròn bf16 trong numpy; chạy được trên CPU):

```python
import torch

for v in [1 + 2**-8, 3.14159265, 262016.0]:
    t = torch.tensor(v)
    print(f"{v:>12}  bf16={t.bfloat16().item():<10}  fp16={t.half().item()}")

# Cách dùng trong train.py: chỉ bọc forward + loss, backward nằm ngoài
ctx = torch.autocast(device_type="cuda", dtype=torch.bfloat16)
# with ctx:
#     logits, loss = model(x, y)
# loss.backward()
```

Kết quả kỳ vọng: dòng 1 cho bf16 = 1.0; dòng 2 cho bf16 = 3.140625; dòng 3 cho bf16 = 262144.0 và fp16 = inf.

**Liên hệ LLM:** bf16 là chuẩn train của mô hình lớn nhiều năm nay. Các đợt train mới dùng cả FP8. Blackwell (card của bạn) còn hỗ trợ FP4 ở phần cứng, chủ yếu cho suy luận. Bạn sẽ gặp lại định dạng số khi lượng tử hoá model để chạy local.

### 8. Ước tính VRAM và thời gian trên RTX 5060

**Vì sao cần:** biết trước model có vừa 8 GB không và chạy mất bao lâu, trước khi ngồi chờ. Mọi con số dưới đây là **ước tính**; con số thật là do `train.py` in ra.

**Trực giác:** bộ nhớ GPU khi train gồm ba phần. (1) Trạng thái: trọng số, gradient, hai biến của Adam. (2) Activation: mọi tensor trung gian phải giữ lại cho backward. (3) Logits: B × T × V số, rất lớn khi V lớn.

**Ví dụ số tính tay** (N = 13,88 triệu, B = 64, T = 256, d = 384, L = 6, V = 8192):

1. Trạng thái: 16 byte/tham số (FP32: trọng số 4 + gradient 4 + Adam m 4 + Adam v 4). 13,88 triệu × 16 = 222 MB.
2. Activation: theo công thức Korthikanti et al. (2022), khoảng 34 × B × T × d byte mỗi lớp. 34 × 64 × 256 × 384 = 214 MB/lớp, × 6 lớp = 1,28 GB.
3. Logits: 64 × 256 × 8192 = 134 triệu số. Giả định 10 byte mỗi số (bf16 + bản FP32 trong cross-entropy + gradient) → 1,34 GB.
4. Tổng ≈ 2,8 GB cộng overhead của CUDA (vài trăm MB). Vừa thoải mái 8 GB.

Thời gian: mỗi token cần khoảng 6N FLOPs cho forward + backward, cộng 12 · L · T · d cho attention. RTX 5060 có 3.840 CUDA core; ở xung boost khoảng 2,5 GHz, FP32 lý thuyết ≈ 3.840 × 2 × 2,5 GHz ≈ 19 TFLOPS. Tensor core bf16 cao hơn. Nhưng model nhỏ có ma trận bé, nên GPU hiếm khi đạt đỉnh. Ta giả định 5–20 TFLOPS hiệu dụng.

**Công thức:**

```latex
\text{FLOPs/token} \approx 6N + 12\,L\,T\,d, \qquad \text{thời gian/bước} \approx \frac{B \cdot T \cdot \text{FLOPs/token}}{\text{TFLOPS hiệu dụng}}
```

**Code** (đã chạy trên CPU, chỉ là số học):

```python
def estimate(N, B, T, d, L, n_head, V, flash=True):
    GB = 1024**3
    states = N * 16                    # FP32: weight + grad + Adam m + Adam v
    per_layer = B * T * d * 34         # Korthikanti 2022, 16-bit, có dropout
    if not flash:
        per_layer += B * T * T * n_head * 5   # thêm khi lưu ma trận attention T×T
    acts = per_layer * L
    logits = B * T * V * (2 + 4 + 4)   # bf16 + FP32 trong cross-entropy + gradient
    for k, v in [("trang thai (w,g,Adam)", states), ("activation", acts), ("logits", logits)]:
        print(f"{k:22s} {v/GB:6.2f} GB")
    print(f"{'tong (chua tinh overhead)':22s} {(states+acts+logits)/GB:6.2f} GB")

estimate(N=13_884_672, B=64, T=256, d=384, L=6, n_head=6, V=8192)

N, L, T, d = 13_884_672, 6, 256, 384
flops_tok = 6 * N + 12 * L * T * d
print(f"FLOPs moi token: {flops_tok/1e6:.0f} MFLOP")
for tflops in [5, 10, 20]:
    tok_s = tflops * 1e12 / flops_tok
    step_s = 64 * 256 / tok_s
    print(f"{tflops:2d} TFLOPS -> {tok_s/1e3:5.0f}k token/s, {step_s:.2f} s/buoc, 4000 buoc ~ {4000*step_s/60:.0f} phut")
```

Kết quả thật (đơn vị GiB):

```bash
trang thai (w,g,Adam)    0.21 GB
activation               1.20 GB
logits                   1.25 GB
tong (chua tinh overhead)   2.65 GB
FLOPs moi token: 90 MFLOP
 5 TFLOPS ->    55k token/s, 0.30 s/buoc, 4000 buoc ~ 20 phut
10 TFLOPS ->   111k token/s, 0.15 s/buoc, 4000 buoc ~ 10 phut
20 TFLOPS ->   221k token/s, 0.07 s/buoc, 4000 buoc ~ 5 phut
```

Kết luận ước tính: VRAM đỉnh khoảng 3–4 GB, train 4000 bước mất khoảng 5–25 phút. Khi chạy thật, so với dòng `VRAM đỉnh` và cột `tok_per_s` mà `train.py` in ra. Nếu tok/s thấp hơn 30k, nghi ngờ đang chạy CPU hoặc chưa bật bf16. Riêng Mac M3 (MPS, không quạt) sẽ chậm hơn nhiều lần và có thể hạ xung khi nóng; chỉ dùng Mac cho cấu hình nhỏ kiểu Shakespeare.

**Liên hệ LLM:** cùng phép tính này cho biết vì sao train model hàng trăm tỷ tham số cần hàng nghìn GPU. 16 byte/tham số cũng giải thích vì sao fine-tune đầy đủ model 8B cần khoảng 128 GB chỉ cho trạng thái, và vì sao Chặng 3 dùng LoRA.

### 9. Lưu checkpoint

**Vì sao cần:** để sinh văn bản và vẽ attention ở buổi sau mà không train lại, và để không mất công khi máy tắt giữa chừng.

**Trực giác:** checkpoint là "ảnh chụp" model. Lưu cái có val loss tốt nhất, không phải cái cuối cùng.

**Ví dụ số:** `model.state_dict()` chứa 13,88 triệu số FP32 ≈ 56 MB. `optimizer.state_dict()` chứa m và v, gấp đôi, ≈ 111 MB. File `ckpt.pt` khoảng 170 MB. Không commit file này lên git; thêm `out/` vào `.gitignore`.

**Code:**

```python
# lưu (trong train.py, khi val loss tốt hơn)
torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(),
            "cfg": asdict(cfg), "iter": it, "best_val": best_val}, "out/ckpt.pt")

# nạp lại (trong sample.py)
ckpt = torch.load("out/ckpt.pt", map_location=device)
model = GPT(GPTConfig(**ckpt["cfg"])).to(device)
model.load_state_dict(ckpt["model"])
model.eval()
```

`state_dict` có cả khoá `tok_emb.weight` và `lm_head.weight` dù là cùng một tensor; `torch.save` chỉ lưu dữ liệu một lần. Lưu `cfg` dạng dict số và chuỗi để tương thích `torch.load` mặc định `weights_only=True` của PyTorch mới.

### 10. Sinh văn bản: temperature và top-k

**Vì sao cần:** model cho phân phối xác suất. Cách lấy mẫu từ phân phối quyết định văn bản nhàm chán (luôn chọn từ chắc nhất) hay loạn (chọn cả từ rất hiếm).

**Trực giác:** temperature < 1 làm phân phối "nhọn" hơn (bảo thủ). Temperature > 1 làm nó "phẳng" hơn (liều). Top-k chỉ cho phép k token đứng đầu được chọn, cắt đuôi dài các token vô lý.

**Ví dụ số tính tay:** logits = \[2, 1, 0\].

1. T = 1: softmax = \[0,665; 0,245; 0,090\].
2. T = 0,5: chia logits cho 0,5 → \[4, 2, 0\] → softmax = \[0,867; 0,117; 0,016\].
3. T = 2: \[1; 0,5; 0\] → \[0,506; 0,307; 0,186\].
4. Top-k = 2, T = 1: bỏ token 3, softmax(\[2, 1\]) = \[0,731; 0,269\].

**Công thức:**

```latex
p_i = \frac{\exp(z_i / \tau)}{\sum_{j \in \text{top-}k} \exp(z_j / \tau)} \quad (i \in \text{top-}k), \qquad p_i = 0 \text{ ngoài top-}k
```

**Code:** hàm `generate` trong `model.py` (Bài giảng 1, mục 8). Lab dùng temperature 0,8, top-k 50, 200 token mỗi đoạn. Hai dòng quan trọng: `idx[:, -block_size:]` (model không đọc được quá 256 token) và `logits[:, -1, :]` (chỉ vị trí cuối dự đoán token mới).

**Liên hệ LLM:** API của Claude, Gemini, OpenAI đều có tham số `temperature`; một số có `top_k`, `top_p`. Khi dùng Ollama hay llama.cpp trên Mac, bạn sẽ chỉnh đúng các núm này. Hàm `generate` của bạn tính lại toàn bộ chuỗi mỗi token mới. LLM thật dùng KV cache để không tính lại K, V của token cũ.

### 11. Đọc bản đồ attention

**Vì sao cần:** buổi 4 bạn vẽ `attention.png`. Ảnh chỉ có ích khi bạn biết nhìn vào đâu, và biết điều gì nó không nói được.

**Trực giác:** bản đồ là ma trận `(T, T)` sau softmax của một head, cho một câu cụ thể. Hàng i là token đang xét (query), cột j là token được nhìn tới (key). Ô (i, j) sáng nghĩa là vị trí i lấy nhiều thông tin từ vị trí j. Trong `model.py`, đặt `use_flash = False` rồi chạy forward một câu; `model.blocks[l].attn.last_att[0, h]` là bản đồ của head h ở lớp l.

Hai điều chắc chắn phải thấy, nếu không thì code có lỗi: tam giác trên toàn bằng 0 (mask), và mỗi hàng cộng bằng 1. Hàng đầu luôn là \[1, 0, 0, …\] vì token đầu chỉ nhìn được chính nó.

Những kiểu hình hay gặp (model của bạn có thể có hoặc không):

| Kiểu hình | Trông thế nào | Cách diễn giải |
| --- | --- | --- |
| Đường chéo phụ | Ô (i, i − 1) sáng | "Head token trước" (previous-token head): báo cho mỗi vị trí biết token ngay trước là gì. Có ích cho từ ghép tiếng Việt: "Nội" nhìn "Hà" |
| Đường chéo chính | Ô (i, i) sáng | Head chủ yếu giữ thông tin của chính token |
| Cột đầu sáng | Nhiều hàng dồn vào token 0 | Head "không có gì để làm" ở vị trí đó, đổ trọng số vào một chỗ cố định |
| Dải ngang đều | Một hàng trải đều | Head đang lấy trung bình ngữ cảnh, giống ma trận W ở Bài giảng 1, mục 3 |
| Ô sáng xa đường chéo | Ví dụ "Minh" nhìn về "Hồ" | Head liên kết các phần của một tên riêng hoặc cụm từ |

**Ví dụ số tính tay:** head lấy trung bình đều với T = 6. Hàng i có mọi ô quá khứ bằng 1/(i + 1). Lấy trung bình trên hàng 2 đến 5 (bỏ hàng 0 luôn là \[1, 0, …\], và hàng 1 vì "token trước" của nó cũng là token 0): (1/3 + 1/4 + 1/5 + 1/6) / 4 = 0,2375 (code làm tròn thành 0,237). Ô chéo chính, ô token trước và ô cột đầu đều ra 0,237: không có kiểu hình nào nổi lên. Một head token trước thật sự sẽ có số thứ hai gần 1.

**Code** (đã chạy, numpy 2.x). Ba con số tóm tắt giúp bạn so 36 head (6 lớp × 6 head) mà không phải nhìn 36 ảnh. Với model thật, truyền vào `last_att[0, h].float().cpu().numpy()`:

```python
# doc_attention.py — ba con số tóm tắt kiểu hình của một bản đồ attention (T, T)
import numpy as np

def softmax_causal(S):
    T = S.shape[0]
    S = np.where(np.tril(np.ones((T, T))) == 1, S, -np.inf)
    W = np.exp(S - S.max(axis=1, keepdims=True))
    return W / W.sum(axis=1, keepdims=True)

def tom_tat(att):
    T = att.shape[0]
    assert np.allclose(np.triu(att, k=1), 0), "tam giác trên phải bằng 0"
    assert np.allclose(att.sum(axis=1), 1), "mỗi hàng phải cộng bằng 1"
    r = np.arange(2, T)       # bỏ hàng 0 (luôn [1, 0, ...]) và hàng 1 (token trước chính là token 0)
    return {"chéo chính": round(float(att[r, r].mean()), 3),
            "token trước": round(float(att[r, r - 1].mean()), 3),
            "cột đầu": round(float(att[r, 0].mean()), 3)}

T = 6
deu = softmax_causal(np.zeros((T, T)))             # head lấy trung bình đều
truoc = softmax_causal(4.0 * np.eye(T, k=-1))      # điểm cao ở ô (i, i-1)
dau = softmax_causal(np.tile([4.0] + [0.0] * (T - 1), (T, 1)))  # dồn vào token 0
for ten, a in [("trung bình đều", deu), ("token trước", truoc), ("cột đầu", dau)]:
    print(f"{ten:15s}", tom_tat(a))
```

Kết quả thật:

```bash
trung bình đều  {'chéo chính': 0.237, 'token trước': 0.237, 'cột đầu': 0.237}
token trước     {'chéo chính': 0.017, 'token trước': 0.94, 'cột đầu': 0.017}
cột đầu         {'chéo chính': 0.017, 'token trước': 0.017, 'cột đầu': 0.94}
```

**Cảnh báo khi diễn giải:** attention cho biết thông tin được lấy từ đâu, không cho biết nó được dùng thế nào. Một ô sáng chưa chắc quan trọng cho dự đoán, vì value của token đó có thể gần 0 hoặc bị `proj` bỏ đi. Viết trong README theo dạng "head này có vẻ…", và kiểm tra trên 2–3 câu khác trước khi kết luận.

**Liên hệ LLM:** previous-token head là một trong những mạch đầu tiên mà nghiên cứu interpretability của Anthropic mô tả trong Transformer nhỏ. Nó ghép với một head ở lớp sau thành "induction head": thấy "A B … A" thì đoán tiếp "B". Hiện tượng nhiều head dồn trọng số vào token đầu cũng được ghi nhận ở LLM lớn, gọi là attention sink.

### Hiểu lầm thường gặp

- **"Loss 4 nghĩa là model tệ."** Loss phụ thuộc vocab. Với V = 8192, loss ban đầu là 9,01; xuống 4 là perplexity giảm từ 8192 còn khoảng 55. Không so loss giữa hai tokenizer khác nhau.
- **"bf16 autocast là lưu model ở bf16."** Không. Trọng số và trạng thái Adam vẫn FP32. Chỉ phép tính bên trong `with ctx:` được hạ xuống bf16.
- **"Train càng lâu càng tốt."** Với 15 triệu token và 14 triệu tham số, sau vài epoch val loss sẽ ngừng giảm rồi tăng. Theo dõi val và giữ checkpoint tốt nhất.
- **"Chia train/val theo vị trí token là đủ."** Cắt giữa một bài thì nửa đầu nằm ở train, nửa sau ở val, val loss sẽ đẹp giả. `prepare.py` chia theo **bài** sau khi trộn.

## Lab 5 — GPT từ đầu: Shakespeare trên Mac, Wikipedia tiếng Việt trên RTX 5060

Lab ghép mọi mảnh của hai bài giảng thành một GPT chạy thật. Có mười bước: (0) môi trường, (1) `model.py` và Head, MultiHead kiểu video, (2) đếm tham số bằng tay so với code, (3) chạy thử Shakespeare trên Mac, (4) lấy Wikipedia tiếng Việt, (5) tokenizer Lab 4 và `prepare.py`, (6) train trên RTX 5060, (7) sinh 5 đoạn văn, (8) vẽ bản đồ attention, (9) README. Buổi 3 làm bước 0–6, buổi 4 làm bước 7–9.

Mục tiêu số: model Wikipedia có 13.884.672 tham số, trong đó 10.640.640 nằm ngoài embedding (đây là phần "khoảng 10M"). VRAM đỉnh dưới 8 GB. Val loss cuối không quá 4,5, ngưỡng của `check_log.py`. Năm đoạn văn sinh ra có phần lớn âm tiết là âm tiết thật.

Cần Python ≥ 3.10, PyTorch ≥ 2.11, numpy, matplotlib, regex (cho tokenizer Lab 4) và datasets (chỉ để tải Wikipedia). Mac dùng `mps`, PC dùng `cuda`. Mọi script tự chọn thiết bị: cuda nếu có, rồi mps, rồi cpu.

Về các con số trong "Kết quả kỳ vọng": phần không ngẫu nhiên (số tham số, shape, số ký tự Shakespeare) đã chạy thật hoặc tính bằng công thức, của bạn phải khớp đúng. Môi trường soạn bài không cài được PyTorch, nên phần PyTorch được kiểm bằng một bản numpy thu nhỏ (Bước 2) và đối chiếu API với [docs.pytorch.org](https://docs.pytorch.org/docs/stable/index.html). Số loss, tốc độ và thời gian trên GPU ghi "ước lượng, của bạn sẽ khác".

### Cấu trúc thư mục

```
ai-roadmap/week10/
├── bpe.py                  # chép từ week09 (Lab 4)
├── model.py                # bước 1 — chép từ Bài giảng 1 mục 8, thêm đoạn kiểm ở mục 10
├── heads_video.py          # bước 1 — Head, MultiHeadAttention kiểu video
├── kiem_np.py              # bước 2 — forward numpy thu nhỏ: shape, số tham số, causal
├── dem_tay.py              # bước 2 — đếm tham số bằng công thức
├── count_params.py         # bước 2 — đếm bằng named_parameters, so với công thức
├── codec.py                # bước 3 — encode/decode theo meta.json (ký tự hoặc BPE)
├── prepare_shakespeare.py  # bước 3 — tải và mã hoá tiny Shakespeare
├── train.py                # bước 3 và 6 — vòng train, ghi train_log.csv mỗi 100 bước
├── plot_utils.py           # bước 6 và 8 — vẽ loss, vẽ bản đồ attention
├── get_wiki.py             # bước 4 — tải và làm sạch Wikipedia tiếng Việt
├── tok_lab4.py             # chép từ week09 (Lab 4 bước 5) — lớp Lab4Tok
├── prepare.py              # bước 5 — train.bin, val.bin, meta.json
├── check_log.py            # bước 6 — chép từ mục Đề mẫu cổng 2
├── sample.py               # bước 7 — sinh 5 đoạn văn
├── attn_map.py             # bước 8 — bản đồ attention
├── data/                   # shakespeare/, viwiki/, vi_wiki.txt (không commit)
├── models/                 # lab5.model, chép từ week09/models
├── out_shakespeare/        # ckpt.pt, train_log.csv, samples.txt của bước 3
├── out/                    # ckpt.pt, train_log.csv, samples.txt của bước 6–7
├── figures/                # loss.png, attn_L0.png, attn_L5.png
└── README.md               # bước 9
```

### Bước 0 — Môi trường và file chép lại

Mục tiêu: dùng lại venv của Lab 3, cài thêm ba thư viện, chép tokenizer của Lab 4 sang thư mục mới.

**MacBook Air M3:**

```bash
mkdir -p ai-roadmap/week10 && cd ai-roadmap/week10
source ../week07/.venv/bin/activate        # hoặc tạo venv mới như Lab 3 Bước 0
pip install numpy matplotlib regex datasets
cp ../week09/bpe.py ../week09/tok_lab4.py .
mkdir -p models && cp ../week09/models/lab5.model models/
python -c "import torch; print(torch.__version__, torch.backends.mps.is_available())"
```

**PC RTX 5060 (Windows, PowerShell):** venv đã có PyTorch bản CUDA 13 từ Lab 3. Chỉ cài thêm thư viện, không cài lại torch.

```bash
mkdir ai-roadmap\week10; cd ai-roadmap\week10
..\week07\.venv\Scripts\activate
pip install numpy matplotlib regex datasets
copy ..\week09\bpe.py .
copy ..\week09\tok_lab4.py .
mkdir models; copy ..\week09\models\lab5.model models\
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.is_bf16_supported())"
```

Kết quả kỳ vọng: Mac in phiên bản torch và `True`. PC in phiên bản, `13.0`, `True`, tên card có chữ `RTX 5060` và `True` (card hỗ trợ bf16).

Tạo file `.gitignore` gồm ba dòng `data/`, `*.pt`, `.venv/`. Dữ liệu (khoảng 85 MB) và checkpoint (khoảng 170 MB) không đưa lên repo; `train_log.csv`, `samples.txt` và hình thì có.

Tự kiểm tra:

- `python -c "from tok_lab4 import Lab4Tok; lt = Lab4Tok('models/lab5.model'); print(lt.vocab_size, lt.eot)"` in hai số của Lab 4 (8192 và 8191 với cấu hình mặc định) mà không train lại. Nếu báo thiếu `regex`, chạy lại lệnh `pip install`; nếu thiếu file, làm Bước 5 của Lab 4 trước.
- Trên PC, `torch.cuda.is_available()` là `True`. Nếu `False`, quay lại Lab 3 Bước 0 và cài đúng bản CUDA.

### Bước 1 — model.py và Head, MultiHead kiểu video

Mục tiêu: có `model.py` đủ các lớp (attention, FFN, Block pre-norm, GPT, generate). Sau đó tự thấy lớp attention gộp Q, K, V của nó tính đúng như `Head` và `MultiHeadAttention` trong video "Let's build GPT" của Karpathy.

1. Chép khối `model.py` ở Bài giảng 1 mục 8, rồi dán đoạn `if __name__ == "__main__":` ở mục 10 vào cuối file. Chép nguyên, đừng gõ lại: lệch một `bias` là số tham số khác. Chạy `python model.py` (CPU là đủ).

Kết quả kỳ vọng (giống mục 10):

```
so tham so: 28992
logits: (4, 8, 100) loss: 4.61 ln(V): 4.61
causal dung: True
flash == tu viet: True
att: (4, 2, 8, 8)
generate: (1, 8)
```

Số 28992 phải đúng từng chữ số (Bước 2 tính lại bằng công thức). Loss có thể lệch ở chữ số thứ hai, miễn là gần ln 100 = 4,61.

2. Viết `heads_video.py`. Video viết mỗi head là một lớp riêng với ba `nn.Linear` (key, query, value). `model.py` gộp cả 3h ma trận đó vào một `qkv` để GPU nhân một lần. Script chép trọng số từ bản gộp sang bản video rồi so output.

```python
# heads_video.py — Head và MultiHeadAttention viết như video "Let's build GPT",
# rồi chứng minh chúng tính ĐÚNG CÙNG KẾT QUẢ với CausalSelfAttention gộp trong model.py
import torch
import torch.nn as nn
from torch.nn import functional as F
from model import GPTConfig, CausalSelfAttention


class Head(nn.Module):
    """Một head self-attention, có causal mask."""

    def __init__(self, n_embd, head_size, block_size):
        super().__init__()
        self.key = nn.Linear(n_embd, head_size, bias=False)
        self.query = nn.Linear(n_embd, head_size, bias=False)
        self.value = nn.Linear(n_embd, head_size, bias=False)
        self.register_buffer("tril", torch.tril(torch.ones(block_size, block_size)))

    def forward(self, x):
        B, T, C = x.shape
        k = self.key(x)                                              # (B, T, hs)
        q = self.query(x)                                            # (B, T, hs)
        wei = q @ k.transpose(-2, -1) * k.shape[-1] ** -0.5          # (B, T, T), chia √hs
        wei = wei.masked_fill(self.tril[:T, :T] == 0, float("-inf"))
        wei = F.softmax(wei, dim=-1)
        v = self.value(x)                                            # (B, T, hs)
        return wei @ v                                               # (B, T, hs)


class MultiHeadAttention(nn.Module):
    """h head chạy song song, nối kết quả, rồi trộn bằng proj."""

    def __init__(self, n_embd, n_head, block_size):
        super().__init__()
        hs = n_embd // n_head
        self.heads = nn.ModuleList([Head(n_embd, hs, block_size) for _ in range(n_head)])
        self.proj = nn.Linear(n_embd, n_embd)

    def forward(self, x):
        out = torch.cat([h(x) for h in self.heads], dim=-1)          # (B, T, h·hs) = (B, T, C)
        return self.proj(out)


if __name__ == "__main__":
    torch.manual_seed(0)
    cfg = GPTConfig(vocab_size=100, block_size=16, n_layer=1, n_head=4, n_embd=32, dropout=0.0)
    fused = CausalSelfAttention(cfg).eval()
    video = MultiHeadAttention(cfg.n_embd, cfg.n_head, cfg.block_size).eval()

    n_f = sum(p.numel() for p in fused.parameters())
    n_v = sum(p.numel() for p in video.parameters())
    print("tham so: gop =", n_f, "| video =", n_v, "| cong thuc 4d²+d =", 4 * 32 * 32 + 32)

    # chép trọng số: hàng của qkv.weight là [Q của mọi head | K của mọi head | V của mọi head]
    C, hs = cfg.n_embd, cfg.n_embd // cfg.n_head
    W = fused.qkv.weight
    with torch.no_grad():
        for i, h in enumerate(video.heads):
            s = slice(i * hs, (i + 1) * hs)
            h.query.weight.copy_(W[0:C][s])
            h.key.weight.copy_(W[C:2 * C][s])
            h.value.weight.copy_(W[2 * C:3 * C][s])
        video.proj.weight.copy_(fused.proj.weight)
        video.proj.bias.copy_(fused.proj.bias)
        x = torch.randn(2, 10, C)
        y_f = fused(x)
        fused.use_flash = False
        y_f2 = fused(x)
        y_v = video(x)
    print("shape:", tuple(y_v.shape))
    print("video == gop (flash):", torch.allclose(y_v, y_f, atol=1e-5))
    print("video == gop (tu tinh):", torch.allclose(y_v, y_f2, atol=1e-5))
```

Chạy: `python heads_video.py`.

Kết quả kỳ vọng:

```
tham so: gop = 4128 | video = 4128 | cong thuc 4d²+d = 4128
shape: (2, 10, 32)
video == gop (flash): True
video == gop (tu tinh): True
```

Số 4128 tính bằng công thức: với d = 32, Q, K, V chiếm 3d² = 3.072, proj chiếm d² + d = 1.056. Cách chép hàng `qkv.weight` sang từng head đã chạy thử bằng numpy (B = 2, T = 5, d = 12, 3 head): output hai cách khớp nhau. Hai dòng `True` thì cần PyTorch của bạn xác nhận.

Đọc kết quả: `qkv.weight` có shape (3d, d). d hàng đầu là Q của mọi head xếp liền nhau; head i giữ hàng i·hs đến (i + 1)·hs. Vì vậy nối output các head bằng `torch.cat` cho đúng tensor mà `transpose(1, 2).contiguous().view(B, T, C)` của bản gộp cho ra. Bản gộp nhanh hơn vì thay 3h phép nhân nhỏ bằng một phép nhân lớn.

Về `F.scaled_dot_product_attention`: theo [docs PyTorch](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html), chữ ký là `(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None, enable_gqa=False)`. Hàm chỉ trả output, không trả ma trận attention. Scale mặc định là 1/√E, với E là chiều cuối của query (ở đây là hs). Đặt cùng lúc `attn_mask` và `is_causal=True` sẽ báo lỗi. Hàm luôn áp dropout theo `dropout_p`, nên lúc đánh giá phải truyền 0; `model.py` đã làm việc này bằng `self.dropout if self.training else 0.0`. Vì hàm không trả attention, Bước 8 phải bật nhánh `use_flash = False` để lấy `last_att`.

Tự kiểm tra:

- Đổi `k.shape[-1] ** -0.5` thành `C ** -0.5` (bản nháp đầu của video từng viết vậy). Hai dòng so sánh thành `False`, vì chia nhầm √d thay vì √hs. Đổi lại.
- Tính tay: một head có 3 × d × hs = 3 × 32 × 8 = 768 tham số; bốn head là 3.072 = 3d², bằng đúng `qkv`. `tril` là buffer nên không được đếm.

### Bước 2 — Đếm tham số bằng tay, so với code

Mục tiêu: biết trước model có bao nhiêu tham số, rồi để code xác nhận. Ba cách (tay, công thức, `named_parameters`) phải ra cùng một số. Sau đó chạy một bản numpy thu nhỏ của `GPT.forward` để thấy shape đi qua từng lớp.

**Đếm tay** cấu hình Wikipedia (V = 8192, T = 256, L = 6, d = 384). Quy tắc: `nn.Linear(a, b)` có a·b trọng số cộng b bias, `nn.LayerNorm(d)` có 2d, `nn.Embedding(n, d)` có n·d. Bảng từng lớp trong một Block ở Bài giảng 1 mục 9; ở đây gộp thành bốn nhóm:

1. `tok_emb`: 8192 × 384 = 3.145.728. `lm_head` dùng chung ma trận này nên không cộng lần hai.
2. `pos_emb`: 256 × 384 = 98.304.
3. 6 Block: 6 × (12 × 384² + 10 × 384) = 6 × 1.773.312 = 10.639.872.
4. `ln_f`: 2 × 384 = 768.

Tổng 13.884.672. Bỏ hai embedding còn 10.640.640, tức khoảng 10,6 triệu: đây là "model 10M" của tuần.

Số này ứng với V = 8.192, vocab mặc định của `tok_lab4.py`. Nếu `Lab4Tok().vocab_size` của bạn khác, chỉ embedding đổi: N = 10.738.944 + 384 × V. Với V = 8.192 lại ra 13.884.672.

**Đếm bằng công thức** (không cần torch, chạy được ở bất kỳ máy nào):

```python
# dem_tay.py — đếm tham số bằng công thức, từng thành phần (không cần torch)
def bang(ten, V, T, L, d, tying=True, lm_bias=False):
    dong = [("tok_emb (V·d)", V * d), ("pos_emb (T·d)", T * d),
            (f"{L} block × (12d² + 10d)", L * (12 * d * d + 10 * d)), ("ln_f (2d)", 2 * d)]
    if not tying:
        dong.append(("lm_head riêng (V·d" + (" + V)" if lm_bias else ")"), V * d + (V if lm_bias else 0)))
    tong = sum(n for _, n in dong)
    print(f"== {ten}: V={V} T={T} L={L} d={d} tying={tying}")
    for t, n in dong:
        print(f"   {t:28s} {n:>12,}")
    khong_emb = tong - V * d - T * d
    print(f"   {'TỔNG':28s} {tong:>12,}   (không tính embedding: {khong_emb:,})")
    return tong


bang("Mac, Shakespeare ký tự", V=65, T=64, L=4, d=128)
bang("PC, Wikipedia (Lab 5)", V=8192, T=256, L=6, d=384)
bang("Cấu hình video, model.py", V=65, T=256, L=6, d=384)
bang("Cấu hình video, code video", V=65, T=256, L=6, d=384, tying=False, lm_bias=True)
bang("Cấu hình test_attention.py", V=100, T=16, L=2, d=32)
```

Chạy: `python dem_tay.py`. Kết quả (đã chạy thật):

```
== Mac, Shakespeare ký tự: V=65 T=64 L=4 d=128 tying=True
   tok_emb (V·d)                       8,320
   pos_emb (T·d)                       8,192
   4 block × (12d² + 10d)            791,552
   ln_f (2d)                             256
   TỔNG                              808,320   (không tính embedding: 791,808)
== PC, Wikipedia (Lab 5): V=8192 T=256 L=6 d=384 tying=True
   tok_emb (V·d)                   3,145,728
   pos_emb (T·d)                      98,304
   6 block × (12d² + 10d)         10,639,872
   ln_f (2d)                             768
   TỔNG                           13,884,672   (không tính embedding: 10,640,640)
== Cấu hình video, model.py: V=65 T=256 L=6 d=384 tying=True
   tok_emb (V·d)                      24,960
   pos_emb (T·d)                      98,304
   6 block × (12d² + 10d)         10,639,872
   ln_f (2d)                             768
   TỔNG                           10,763,904   (không tính embedding: 10,640,640)
== Cấu hình video, code video: V=65 T=256 L=6 d=384 tying=False
   tok_emb (V·d)                      24,960
   pos_emb (T·d)                      98,304
   6 block × (12d² + 10d)         10,639,872
   ln_f (2d)                             768
   lm_head riêng (V·d + V)            25,025
   TỔNG                           10,788,929   (không tính embedding: 10,665,665)
== Cấu hình test_attention.py: V=100 T=16 L=2 d=32 tying=True
   tok_emb (V·d)                       3,200
   pos_emb (T·d)                         512
   2 block × (12d² + 10d)             25,216
   ln_f (2d)                              64
   TỔNG                               28,992   (không tính embedding: 25,280)
```

Đọc kết quả: dòng "code video" ra đúng 10.788.929, con số Bài giảng 1 mục 9 ghi cho video (lm\_head riêng, có bias). Với cùng cấu hình, `model.py` ít hơn 25.025 vì weight tying. Phần thân 10.639.872 của model Wikipedia giống hệt model của video; chỉ embedding lớn hơn vì V = 8192 thay vì 65.

**Đếm bằng code.** Script dùng `named_parameters()`, nhóm theo tên lớp ngoài cùng, rồi so với công thức:

```python
# count_params.py — đếm tham số bằng code (named_parameters) và so với công thức tay
from collections import defaultdict
from tok_lab4 import Lab4Tok
from model import GPT, GPTConfig


def cong_thuc(c):
    d, V, T, L = c.n_embd, c.vocab_size, c.block_size, c.n_layer
    return {"tok_emb": V * d, "pos_emb": T * d, "blocks": L * (12 * d * d + 10 * d), "ln_f": 2 * d}


for ten, cfg in [("Mac Shakespeare", GPTConfig(vocab_size=65, block_size=64, n_layer=4, n_head=4, n_embd=128)),
                 ("PC Wikipedia", GPTConfig(vocab_size=Lab4Tok("models/lab5.model").vocab_size))]:
    model = GPT(cfg)
    nhom = defaultdict(int)
    for name, p in model.named_parameters():      # tok_emb và lm_head dùng chung: chỉ hiện 1 lần
        nhom[name.split(".")[0]] += p.numel()
    tay = cong_thuc(cfg)
    print(f"== {ten}")
    for k in ["tok_emb", "pos_emb", "blocks", "ln_f"]:
        print(f"   {k:8s} code {nhom[k]:>11,}  tay {tay[k]:>11,}  {'OK' if nhom[k] == tay[k] else 'LECH'}")
    tong = sum(p.numel() for p in model.parameters())
    print(f"   tong     code {tong:>11,}  tay {sum(tay.values()):>11,}")
    print(f"   khoa trong state_dict: {len(model.state_dict())}, "
          f"lm_head la tok_emb: {model.lm_head.weight is model.tok_emb.weight}")
```

Chạy: `python count_params.py`. Kết quả kỳ vọng (cột "tay" đã chạy thật; cột "code" phải bằng nó):

```
== Mac Shakespeare
   tok_emb  code       8,320  tay       8,320  OK
   pos_emb  code       8,192  tay       8,192  OK
   blocks   code     791,552  tay     791,552  OK
   ln_f     code         256  tay         256  OK
   tong     code     808,320  tay     808,320
   khoa trong state_dict: 49, lm_head la tok_emb: True
== PC Wikipedia
   tok_emb  code   3,145,728  tay   3,145,728  OK
   pos_emb  code      98,304  tay      98,304  OK
   blocks   code  10,639,872  tay  10,639,872  OK
   ln_f     code         768  tay         768  OK
   tong     code  13,884,672  tay  13,884,672
   khoa trong state_dict: 71, lm_head la tok_emb: True
```

Số khoá 71 = 2 embedding + 6 × 11 khoá mỗi Block + 2 của `ln_f` + 1 `lm_head.weight`. `state_dict` giữ cả hai tên của ma trận dùng chung, còn `parameters()` chỉ đếm một lần. `mask` là buffer `persistent=False` nên không có trong cả hai.

**Bản numpy thu nhỏ.** Cùng phép tính với `GPT.forward`, nhưng 1 Block, V = 32, T = 8, d = 16, 2 head: 3.904 tham số. Tên mảng giống hệt `named_parameters()`, và `nn.Linear` lưu W dạng (out, in) nên phép nhân là `x @ W.T`.

```python
# kiem_np.py — bản numpy THU NHỎ của GPT.forward trong model.py (không cần torch)
# Kiểm shape từng bước, số tham số, tính causal và loss lúc khởi tạo.
import math
import numpy as np

V, T, L, H, D = 32, 8, 1, 2, 16          # vocab, block_size, n_layer, n_head, n_embd
HS = D // H
rng = np.random.default_rng(0)
erf = np.vectorize(math.erf)


def normal(*shape, std=0.02):
    return rng.normal(0.0, std, size=shape)


# Tên và shape giống hệt named_parameters() của model.py (nn.Linear lưu W dạng (out, in))
P = {"tok_emb.weight": normal(V, D), "pos_emb.weight": normal(T, D)}
for l in range(L):
    b = f"blocks.{l}."
    P[b + "ln1.weight"], P[b + "ln1.bias"] = np.ones(D), np.zeros(D)
    P[b + "attn.qkv.weight"] = normal(3 * D, D)                     # không bias
    P[b + "attn.proj.weight"] = normal(D, D, std=0.02 / math.sqrt(2 * L))
    P[b + "attn.proj.bias"] = np.zeros(D)
    P[b + "ln2.weight"], P[b + "ln2.bias"] = np.ones(D), np.zeros(D)
    P[b + "ffn.fc.weight"], P[b + "ffn.fc.bias"] = normal(4 * D, D), np.zeros(4 * D)
    P[b + "ffn.proj.weight"] = normal(D, 4 * D, std=0.02 / math.sqrt(2 * L))
    P[b + "ffn.proj.bias"] = np.zeros(D)
P["ln_f.weight"], P["ln_f.bias"] = np.ones(D), np.zeros(D)
# lm_head.weight = tok_emb.weight (weight tying) nên không thêm khoá mới


def linear(x, w, b=None):
    y = x @ w.T
    return y if b is None else y + b


def layer_norm(x, g, b, eps=1e-5):
    mu = x.mean(-1, keepdims=True)
    var = x.var(-1, keepdims=True)                 # phương sai lệch (chia n), như PyTorch
    return (x - mu) / np.sqrt(var + eps) * g + b


def softmax(z):
    z = z - z.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)


def attn(x, b, log):
    B, T_, C = x.shape
    qkv = linear(x, P[b + "attn.qkv.weight"])                      # (B, T, 3C)
    q, k, v = np.split(qkv, 3, axis=2)                             # mỗi cái (B, T, C)
    q, k, v = [t.reshape(B, T_, H, HS).transpose(0, 2, 1, 3) for t in (q, k, v)]
    att = q @ k.transpose(0, 1, 3, 2) / math.sqrt(HS)              # (B, nh, T, T)
    mask = np.tril(np.ones((T_, T_), dtype=bool))
    att = softmax(np.where(mask, att, -np.inf))
    y = (att @ v).transpose(0, 2, 1, 3).reshape(B, T_, C)          # nối các head
    log += [("q", q.shape), ("att", att.shape), ("y nối head", y.shape)]
    return linear(y, P[b + "attn.proj.weight"], P[b + "attn.proj.bias"]), att


def ffn(x, b):
    h = linear(x, P[b + "ffn.fc.weight"], P[b + "ffn.fc.bias"])    # (B, T, 4C)
    h = 0.5 * h * (1 + erf(h / math.sqrt(2)))                      # GELU chuẩn, như F.gelu
    return linear(h, P[b + "ffn.proj.weight"], P[b + "ffn.proj.bias"])


def forward(idx, log):
    B, T_ = idx.shape
    x = P["tok_emb.weight"][idx] + P["pos_emb.weight"][:T_]        # (B,T,D) + (T,D)
    log.append(("x sau embedding", x.shape))
    for l in range(L):
        b = f"blocks.{l}."
        a, att = attn(layer_norm(x, P[b + "ln1.weight"], P[b + "ln1.bias"]), b, log)
        x = x + a                                                  # residual 1
        x = x + ffn(layer_norm(x, P[b + "ln2.weight"], P[b + "ln2.bias"]), b)
        log.append((f"x sau block {l}", x.shape))
    logits = layer_norm(x, P["ln_f.weight"], P["ln_f.bias"]) @ P["tok_emb.weight"].T
    log.append(("logits", logits.shape))
    return logits, att


B = 4
idx = rng.integers(0, V, size=(B, T))
tgt = rng.integers(0, V, size=(B, T))
log = []
logits, att = forward(idx, log)
for ten, shape in log:
    print(f"{ten:18s} {shape}")

# 1) số tham số: đếm từ mảng và từ công thức L(12d² + 10d) + Vd + Td + 2d
n_code = sum(p.size for p in P.values())
n_cong_thuc = L * (12 * D * D + 10 * D) + V * D + T * D + 2 * D
print("so tham so (dem mang):", n_code, "| cong thuc:", n_cong_thuc, "| khop:", n_code == n_cong_thuc)

# 2) loss lúc khởi tạo phải gần ln V
logp = logits - logits.max(-1, keepdims=True)
logp = logp - np.log(np.exp(logp).sum(-1, keepdims=True))
loss = -logp.reshape(-1, V)[np.arange(B * T), tgt.reshape(-1)].mean()
print(f"loss buoc 0: {loss:.4f} | ln V = {math.log(V):.4f}")

# 3) attention: mỗi dòng cộng 1, ô tương lai bằng 0
print("dong att cong 1:", np.allclose(att.sum(-1), 1.0),
      "| tuong lai = 0:", bool((np.triu(att[0, 0], 1) == 0).all()))

# 4) causal: đổi token cuối, logits các vị trí trước không đổi
idx2 = idx.copy()
idx2[:, -1] = (idx2[:, -1] + 1) % V
logits2, _ = forward(idx2, [])
print("causal:", np.allclose(logits[:, :-1], logits2[:, :-1]),
      "| vi tri cuoi doi:", not np.allclose(logits[:, -1], logits2[:, -1]))
```

Chạy: `python kiem_np.py`. Kết quả (đã chạy thật, numpy có seed nên của bạn phải giống hệt):

```
x sau embedding    (4, 8, 16)
q                  (4, 2, 8, 8)
att                (4, 2, 8, 8)
y nối head         (4, 8, 16)
x sau block 0      (4, 8, 16)
logits             (4, 8, 32)
so tham so (dem mang): 3904 | cong thuc: 3904 | khop: True
loss buoc 0: 3.4727 | ln V = 3.4657
dong att cong 1: True | tuong lai = 0: True
causal: True | vi tri cuoi doi: True
```

Đọc kết quả: với hs = 8, `q` có shape (B, nh, T, hs) = (4, 2, 8, 8), trùng shape của `att` (B, nh, T, T) chỉ vì T = hs = 8. Residual giữ shape (4, 8, 16) qua Block. Loss 3,4727 chỉ lệch ln 32 = 3,4657 có 0,007, nhờ init std 0,02: logits gần 0, softmax gần đều.

Tự kiểm tra:

- Đổi `T` trong `kiem_np.py` thành 12. `q` và `att` giờ có shape khác nhau: (4, 2, 12, 8) và (4, 2, 12, 12). Số tham số tăng đúng 4 × 16 = 64 (chỉ `pos_emb` lớn thêm).
- Xoá dòng `att = softmax(np.where(mask, ...))` và thay bằng `att = softmax(att)`. Dòng `causal` phải thành `False`. Đổi lại.
- Giải thích được vì sao công thức có 10d: 4d bias của `fc`, d của `ffn.proj`, d của `attn.proj`, 4d của hai LayerNorm.

### Bước 3 — Chạy thử trên Mac với Shakespeare

Mục tiêu: chạy trọn vòng train trên một bài toán nhỏ, quen thuộc, trước khi tốn thời gian với Wikipedia. Dữ liệu là tiny Shakespeare của Karpathy, mã hoá mức ký tự như trong video. Model là bản "baby GPT" trong [README của nanoGPT](https://github.com/karpathy/nanoGPT): 4 lớp, 4 head, d = 128, T = 64, 808.320 tham số.

1. Viết `prepare_shakespeare.py`. Link `input.txt` là link mà [data/shakespeare\_char/prepare.py](https://github.com/karpathy/nanoGPT/blob/master/data/shakespeare_char/prepare.py) của nanoGPT dùng.

```python
# prepare_shakespeare.py — tải tiny Shakespeare, mã hoá mức ký tự, ghi data/shakespeare/*.bin
import json
import os
import urllib.request
import numpy as np

URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
D = "data/shakespeare"
os.makedirs(D, exist_ok=True)
path = os.path.join(D, "input.txt")
if not os.path.exists(path):
    urllib.request.urlretrieve(URL, path)

text = open(path, encoding="utf-8").read()
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
ids = np.array([stoi[c] for c in text], dtype=np.uint16)
n = int(0.9 * len(ids))                                  # 90% đầu train, 10% cuối val
ids[:n].tofile(os.path.join(D, "train.bin"))
ids[n:].tofile(os.path.join(D, "val.bin"))
json.dump({"kind": "char", "vocab_size": len(chars), "chars": chars, "n_train": n,
           "n_val": len(ids) - n}, open(os.path.join(D, "meta.json"), "w", encoding="utf-8"))
print(f"so ky tu: {len(text):,} | vocab: {len(chars)} | train: {n:,} | val: {len(ids) - n:,}")
print("ky tu:", repr("".join(chars)))
```

Chạy: `python prepare_shakespeare.py`. Kết quả kỳ vọng (khớp số nanoGPT ghi trong file của họ):

```
so ky tu: 1,115,394 | vocab: 65 | train: 1,003,854 | val: 111,540
ky tu: "\n !$&',-.3:;?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
```

2. Viết `codec.py`. Nó đọc `meta.json` và trả về đúng cặp encode/decode: bảng ký tự cho Shakespeare, tokenizer Lab 4 cho Wikipedia. `sample.py` và `attn_map.py` dùng chung file này. Hai hàm cuối đếm âm tiết, dùng ở Bước 7.

```python
# codec.py — đọc meta.json của một thư mục dữ liệu, trả về encode/decode đúng loại (không cần torch)
import json
import os
import re

EOT = "<|endoftext|>"


class Codec:
    def __init__(self, data_dir):
        self.meta = json.load(open(os.path.join(data_dir, "meta.json"), encoding="utf-8"))
        self.kind = self.meta["kind"]
        if self.kind == "char":                              # Shakespeare: mỗi ký tự là 1 token
            chars = self.meta["chars"]
            self.stoi = {c: i for i, c in enumerate(chars)}
            self.itos = dict(enumerate(chars))
        else:                                                # Wikipedia: tokenizer BPE của Lab 4
            from tok_lab4 import Lab4Tok
            self.tok = Lab4Tok(self.meta["tok_path"])

    def encode(self, s):
        if self.kind == "char":
            return [self.stoi[c] for c in s]
        return self.tok.encode(s)

    def decode(self, ids):
        if self.kind == "char":
            return "".join(self.itos[i] for i in ids)
        return self.tok.decode(ids)


WORD = re.compile(r"[^\W\d_]+")                              # chuỗi chữ cái liền nhau (có dấu)


def am_tiet(text):
    return WORD.findall(text.lower())


def ti_le_am_tiet(text, tu_dien):
    """Tỉ lệ âm tiết trong text có mặt trong tu_dien (tập âm tiết lấy từ dữ liệu train)."""
    ds = am_tiet(text)
    return sum(a in tu_dien for a in ds) / max(1, len(ds)), len(ds)
```

Kiểm nhanh: `python -c "from codec import Codec; c = Codec('data/shakespeare'); print(c.decode(c.encode('First Citizen:')))"` in lại `First Citizen:`.

3. Viết `train.py`. Đây là vòng train của Bài giảng 2 ghép lại: `get_batch` mục 4, lr warmup + cosine và một bước train mục 5, `estimate_loss` mục 6, bf16 mục 7, checkpoint mục 9. Cùng file chạy cả Shakespeare trên Mac lẫn Wikipedia trên PC; chỉ đổi tham số dòng lệnh. Mặc định là cấu hình Wikipedia. Mỗi 100 bước, nó ghi một dòng vào `train_log.csv` với các cột `iter`, `train_loss`, `val_loss`, `lr`, `tok_per_s`, `vram_gb`, đúng tên cột mà `check_log.py` đọc.

```python
# train.py — train GPT của model.py trên data/<tên>/train.bin, val.bin. Chạy được cuda, mps, cpu.
import argparse
import csv
import json
import math
import os
import time
from contextlib import nullcontext
from dataclasses import asdict

import numpy as np
import torch
from model import GPT, GPTConfig

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/viwiki")
ap.add_argument("--out", default="out")
ap.add_argument("--n_layer", type=int, default=6)
ap.add_argument("--n_head", type=int, default=6)
ap.add_argument("--n_embd", type=int, default=384)
ap.add_argument("--block_size", type=int, default=256)
ap.add_argument("--dropout", type=float, default=0.1)
ap.add_argument("--batch_size", type=int, default=64)
ap.add_argument("--max_iters", type=int, default=4000)
ap.add_argument("--warmup", type=int, default=200)
ap.add_argument("--lr", type=float, default=1e-3)
ap.add_argument("--min_lr", type=float, default=1e-4)
ap.add_argument("--eval_every", type=int, default=100)    # ghi loss mỗi 100 bước
ap.add_argument("--eval_iters", type=int, default=50)
ap.add_argument("--device", default="auto")
args = ap.parse_args()

if args.device == "auto":
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
else:
    device = args.device
torch.manual_seed(1337)
rng = np.random.default_rng(1337)
os.makedirs(args.out, exist_ok=True)

# ---------- dữ liệu ----------
meta = json.load(open(os.path.join(args.data, "meta.json"), encoding="utf-8"))
data = {s: np.memmap(os.path.join(args.data, f"{s}.bin"), dtype=np.uint16, mode="r") for s in ["train", "val"]}


def get_batch(split):
    d, T = data[split], args.block_size
    ix = rng.integers(0, len(d) - T - 1, size=args.batch_size)
    x = torch.from_numpy(np.stack([d[i:i + T].astype(np.int64) for i in ix]))
    y = torch.from_numpy(np.stack([d[i + 1:i + 1 + T].astype(np.int64) for i in ix]))
    if device == "cuda":
        return x.pin_memory().to(device, non_blocking=True), y.pin_memory().to(device, non_blocking=True)
    return x.to(device), y.to(device)


# ---------- model, optimizer ----------
cfg = GPTConfig(vocab_size=meta["vocab_size"], block_size=args.block_size, n_layer=args.n_layer,
                n_head=args.n_head, n_embd=args.n_embd, dropout=args.dropout)
model = GPT(cfg).to(device)
n_params = sum(p.numel() for p in model.parameters())
print(f"thiet bi: {device} | so tham so: {n_params:,} | train {len(data['train']):,} token, "
      f"val {len(data['val']):,} token")

params = list(model.parameters())                 # tok_emb = lm_head chỉ xuất hiện 1 lần
groups = [{"params": [p for p in params if p.dim() >= 2], "weight_decay": 0.1},
          {"params": [p for p in params if p.dim() < 2], "weight_decay": 0.0}]
optimizer = torch.optim.AdamW(groups, lr=args.lr, betas=(0.9, 0.95), fused=(device == "cuda"))
ctx = torch.autocast(device_type="cuda", dtype=torch.bfloat16) if device == "cuda" else nullcontext()


def get_lr(it):                                   # warmup tuyến tính rồi cosine, như Bài giảng 2 mục 5
    if it < args.warmup:
        return args.lr * (it + 1) / args.warmup
    if it >= args.max_iters:
        return args.min_lr
    ratio = (it - args.warmup) / (args.max_iters - args.warmup)
    return args.min_lr + 0.5 * (1 + math.cos(math.pi * ratio)) * (args.lr - args.min_lr)


@torch.no_grad()
def estimate_loss():
    model.eval()
    out = {}
    for split in ["train", "val"]:
        losses = torch.zeros(args.eval_iters)
        for k in range(args.eval_iters):
            x, y = get_batch(split)
            with ctx:
                _, loss = model(x, y)
            losses[k] = loss.item()
        out[split] = losses.mean().item()
    model.train()
    return out


# ---------- vòng train ----------
log_path = os.path.join(args.out, "train_log.csv")
f_log = open(log_path, "w", newline="")
w_log = csv.writer(f_log)
w_log.writerow(["iter", "train_loss", "val_loss", "lr", "tok_per_s", "vram_gb"])
best_val, t0, t_start, n_tok = float("inf"), time.time(), time.time(), 0
for it in range(args.max_iters + 1):
    if it % args.eval_every == 0 or it == args.max_iters:
        if device == "cuda":
            torch.cuda.synchronize()               # GPU chạy bất đồng bộ: chờ xong rồi mới bấm giờ
        elif device == "mps":
            torch.mps.synchronize()
        dt = time.time() - t0
        tok_s = n_tok / dt if n_tok else 0.0
        losses = estimate_loss()
        vram = torch.cuda.max_memory_allocated() / 1e9 if device == "cuda" else 0.0
        w_log.writerow([it, f"{losses['train']:.4f}", f"{losses['val']:.4f}", f"{get_lr(it):.2e}",
                        f"{tok_s:.0f}", f"{vram:.2f}"])
        f_log.flush()
        print(f"it {it:5d} | train {losses['train']:.4f} | val {losses['val']:.4f} | "
              f"lr {get_lr(it):.2e} | {tok_s / 1000:6.1f}k tok/s | vram {vram:.2f} GB")
        if not math.isfinite(losses["train"]):
            raise SystemExit("loss la NaN/inf: dung lai, giam lr hoac kiem tra du lieu")
        if losses["val"] < best_val:
            best_val = losses["val"]
            torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(),
                        "cfg": asdict(cfg), "iter": it, "best_val": best_val},
                       os.path.join(args.out, "ckpt.pt"))
        if it == args.max_iters:
            break
        t0, n_tok = time.time(), 0                 # đo tốc độ riêng phần train, không tính eval

    for g in optimizer.param_groups:
        g["lr"] = get_lr(it)
    x, y = get_batch("train")
    with ctx:
        _, loss = model(x, y)
    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    optimizer.step()
    n_tok += x.numel()

f_log.close()
print(f"xong {args.max_iters} buoc trong {(time.time() - t_start) / 60:.1f} phut | best val {best_val:.4f}")
if device == "cuda":
    print(f"VRAM đỉnh: {torch.cuda.max_memory_allocated() / 1e9:.2f} GB")
print("log:", log_path, "| checkpoint:", os.path.join(args.out, "ckpt.pt"))
```

Vài chỗ đã đối chiếu với docs PyTorch: `torch.optim.AdamW` có tham số `fused` (mặc định `None`), nên truyền `False` trên mps và cpu là hợp lệ. `clip_grad_norm_` trả chuẩn gradient trước khi cắt. `torch.mps.synchronize()` chờ mọi kernel trên GPU của Mac chạy xong, giống `torch.cuda.synchronize()`. Mac không dùng autocast: train fp32 cho đơn giản.

4. Train trên Mac bằng cấu hình baby GPT của nanoGPT:

```bash
python train.py --data data/shakespeare --out out_shakespeare --n_layer 4 --n_head 4 --n_embd 128 --block_size 64 --batch_size 12 --max_iters 2000 --warmup 100 --dropout 0.0 --eval_iters 20
```

Kết quả kỳ vọng. Dòng đầu và cột lr của dòng `it 0` là số đúng; các số loss sau đó là ước lượng, của bạn sẽ khác:

```
thiet bi: mps | so tham so: 808,320 | train 1,003,854 token, val 111,540 token
it     0 | train 4.17xx | val 4.17xx | lr 1.00e-05 |    0.0k tok/s | vram 0.00 GB
...
it  2000 | train ~1.7 | val ~1.9 | ...
```

- Loss bước 0 phải gần ln 65 = 4,17. Cao gấp nhiều lần là init sai (Lab tuần 8).
- Val cuối: README nanoGPT ghi 1,88 cho đúng cấu hình này chạy trên CPU, khoảng 3 phút. Khoảng 1,8–2,0 là bình thường.
- Thời gian trên M3 (ước lượng): 2–5 phút. Batch 12 × 64 token rất nhỏ, nên mps có thể không nhanh hơn cpu, giống điều Lab 3 đã thấy. Chạy thêm một lần với `--device cpu` và ghi cả hai thời gian vào README.

Không bắt buộc: chạy đúng cấu hình của video (bỏ các tham số `--n_layer` đến `--batch_size`, giữ `--dropout 0.2 --max_iters 5000`). Model này có 10.763.904 tham số (Bước 2). README nanoGPT ghi val 1,4697 cho cấu hình cùng cỡ, khoảng 3 phút trên một A100; trên M3 không quạt, ước lượng mất từ một giờ trở lên và máy có thể hạ xung khi nóng.

Tự kiểm tra:

- `out_shakespeare/train_log.csv` có 21 dòng số (bước 0, 100, …, 2000) cộng dòng tiêu đề.
- `python check_log.py out_shakespeare/train_log.csv` in `DAT` (chép `check_log.py` từ mục Đề mẫu cổng 2).
- Cột `lr` ở bước 100 là `1.00e-03` (hết warmup), ở bước 2000 là `1.00e-04`.

### Bước 4 — Lấy Wikipedia tiếng Việt

Mục tiêu: có `data/vi_wiki.txt` gồm 10–50 MB văn bản sạch, mỗi bài kết thúc bằng một dòng `<|endoftext|>`. Từ bước này trở đi làm trên PC (Mac cũng chạy được bước 4–5, chỉ chậm hơn).

Nguồn: dataset [wikimedia/wikipedia](https://huggingface.co/datasets/wikimedia/wikipedia) trên Hugging Face, config `20231101.vi`. Khi soạn bài, trang dataset ghi 1,29 triệu bài, bốn cột `id`, `url`, `title`, `text`; [thư mục 20231101.vi](https://huggingface.co/datasets/wikimedia/wikipedia/tree/main/20231101.vi) có 4 file parquet, tổng 730 MB. Với `streaming=True`, script đọc dần từng phần và dừng khi đủ số MB cần, không phải tải toàn bộ trước.

Cách khác là bản dump gốc ở dumps.wikimedia.org (thư mục viwiki): file XML nén chứa wikitext thô, phải tự gỡ cú pháp `[[...]]`, `{{...}}`. Khi soạn bài không mở được trang này để kiểm tên file, nên lab không hướng dẫn đường này.

```python
# get_wiki.py — lấy MB văn bản đầu tiên của Wikipedia tiếng Việt, làm sạch, ghi data/vi_wiki.txt
import argparse
import os
import re
import time
import unicodedata

EOT = "<|endoftext|>"
CUT = re.compile(r"\n(Tham khảo|Chú thích|Liên kết ngoài|Xem thêm)\s*\n")


def clean(text: str) -> str:                       # giống Bài giảng 2 mục 2
    text = unicodedata.normalize("NFC", text)
    m = CUT.search(text)
    if m:
        text = text[:m.start()]
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def ghi(rows, path, mb, min_chars):
    target, n_byte, n_doc, n_bo = int(mb * 1_000_000), 0, 0, 0
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            t = clean(row["text"]).replace(EOT, "")   # phòng khi bài có sẵn chuỗi EOT
            if len(t) < min_chars:
                n_bo += 1
                continue
            f.write(t + "\n" + EOT + "\n")
            n_byte += len(t.encode("utf-8"))
            n_doc += 1
            if n_byte >= target:
                break
    return n_doc, n_bo, n_byte


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mb", type=float, default=50)          # 10–50 MB là đủ cho Lab 5
    ap.add_argument("--min_chars", type=int, default=500)
    args = ap.parse_args()
    from datasets import load_dataset
    ds = load_dataset("wikimedia/wikipedia", "20231101.vi", split="train", streaming=True)
    os.makedirs("data", exist_ok=True)
    t0 = time.time()
    n_doc, n_bo, n_byte = ghi(ds, "data/vi_wiki.txt", args.mb, args.min_chars)
    print(f"giữ {n_doc:,} bài, bỏ {n_bo:,} bài ngắn, {n_byte / 1e6:.1f} MB, "
          f"{(time.time() - t0) / 60:.1f} phút -> data/vi_wiki.txt")
```

Chạy thử nhỏ trước: `python get_wiki.py --mb 1`. Thấy ổn thì chạy thật: `python get_wiki.py --mb 50`.

Kết quả kỳ vọng: một dòng dạng `giữ ... bài, bỏ ... bài ngắn, 50.0 MB, ... phút`. Số MB in ra nhỉnh hơn 50 một chút vì script dừng sau bài vượt ngưỡng. Số bài và thời gian phụ thuộc mạng và thứ tự bài trong file; ước lượng 5–20 phút, của bạn sẽ khác. Hàm `ghi` đã chạy thử với vài bài giả: bài ngắn hơn 500 ký tự bị bỏ, phần "Tham khảo" bị cắt, mỗi bài kết thúc bằng dòng `<|endoftext|>`.

Đọc kết quả: script lấy bài theo thứ tự trong file, không ngẫu nhiên. 50 MB đầu không đại diện cho cả Wikipedia tiếng Việt, nhưng đủ cho một model 14 triệu tham số học chính tả và câu ngắn.

Tự kiểm tra:

- `python -c "t = open('data/vi_wiki.txt', encoding='utf-8').read(); print(t.count('<|endoftext|>'), len(t.encode('utf-8')) / 1e6)"` in số bài đúng bằng số `giữ` và khoảng 50 MB.
- `python -c "import unicodedata as u; print(u.is_normalized('NFC', open('data/vi_wiki.txt', encoding='utf-8').read(2_000_000)))"` in `True`.
- Mở file bằng trình soạn thảo, xem hai, ba bài đầu: không còn mục "Tham khảo", không có ba dòng trống liền nhau.

### Bước 5 — Tokenizer Lab 4 và prepare.py

Mục tiêu: mã hoá `vi_wiki.txt` bằng tokenizer của Lab 4 (lớp `Lab4Tok` trong `tok_lab4.py`, file `models/lab5.model` đã chép ở Bước 0), ghi `data/viwiki/train.bin`, `val.bin` kiểu `uint16` và `meta.json`.

Không train lại tokenizer ở đây. Bước 5 của Lab 4 đã train `models/lab5.model` (mặc định 8.192 token, kể cả EOT), và `Lab4Tok` có sẵn `vocab_size`, `eot`, `encode`, `decode`. `prepare.py` lấy số token từ `lt.vocab_size` rồi ghi vào `meta.json`; `train.py` đọc lại số đó. Không chỗ nào để cứng 8192. Nếu Lab 4 in cảnh báo hết cặp và vocab nhỏ hơn 8.192, mọi script vẫn chạy; chỉ số tham số đổi (Bước 2).

Kiểm nhanh tokenizer: `python -c "from tok_lab4 import Lab4Tok; lt = Lab4Tok('models/lab5.model'); print(lt.vocab_size, lt.eot, lt.vocab_size <= 65536)"`. Ghi hai số đầu vào README.

Viết `prepare.py`, bản đầy đủ của phần lõi ở Bài giảng 2 mục 3. Hai điểm mới:

- Chia train/val theo **bài** (5% bài cuối làm val), không cắt giữa bài, để val là văn bản model chưa thấy.
- Cache theo mẩu regex. BPE của Lab 4 gộp trong từng mẩu (" người", " Việt"...), nên cùng một mẩu luôn ra cùng dãy id. Mẩu lặp lại hàng nghìn lần chỉ cần mã hoá một lần. Dòng `assert` so cache với `encode_ordinary` trên 2.000 ký tự đầu.

```python
# prepare.py — tokenize data/vi_wiki.txt bằng tokenizer Lab 4 thành data/viwiki/train.bin, val.bin (uint16) + meta.json
import argparse
import json
import os
import time
from array import array
import numpy as np
from tok_lab4 import Lab4Tok

ap = argparse.ArgumentParser()
ap.add_argument("--tok", default="models/lab5.model")
ap.add_argument("--val_frac", type=float, default=0.05)
args = ap.parse_args()

EOT = "<|endoftext|>"
lt = Lab4Tok(args.tok)                                   # tokenizer bước 5 của Lab 4
tok, eot, vocab_size = lt.t, lt.eot, lt.vocab_size      # lt.t là Tokenizer trong bpe.py
assert vocab_size <= 65536, "vocab lớn hơn 65.536 thì phải lưu uint32"

docs = open("data/vi_wiki.txt", encoding="utf-8").read().split("\n" + EOT + "\n")
docs = [d for d in docs if d.strip()]
n_val = max(1, int(len(docs) * args.val_frac))          # chia theo BÀI, không cắt giữa bài
splits = {"train": docs[:-n_val], "val": docs[-n_val:]}

cache = {}                                               # mẩu regex -> id; mẩu lặp lại rất nhiều


def encode_fast(text):
    out = []
    for chunk in tok.compiled.findall(text):
        ids = cache.get(chunk)
        if ids is None:
            ids = cache[chunk] = tok._encode_chunk(chunk.encode("utf-8"))
        out.extend(ids)
    return out


assert encode_fast(docs[0][:2000]) == tok.encode_ordinary(docs[0][:2000]), "cache cho kết quả khác encode"

os.makedirs("data/viwiki", exist_ok=True)
t0 = time.time()
meta = {"kind": "bpe", "tok_path": args.tok, "vocab_size": vocab_size, "eot": eot,
        "text_path": "data/vi_wiki.txt"}
n_byte = 0
for name, part in splits.items():
    ids = array("H")                                    # "H" = unsigned 16 bit, đỡ tốn RAM hơn list
    for d in part:
        ids.extend(encode_fast(d))
        ids.append(eot)                                 # ngăn cách các bài
        n_byte += len(d.encode("utf-8"))
    arr = np.memmap(f"data/viwiki/{name}.bin", dtype=np.uint16, mode="w+", shape=(len(ids),))
    arr[:] = np.frombuffer(ids, dtype=np.uint16)
    arr.flush()
    meta[f"n_{name}"] = len(ids)
    print(f"{name}: {len(part):,} bài, {len(ids):,} token, file {len(ids) * 2 / 1e6:.1f} MB")
meta["byte_per_token"] = round(n_byte / (meta["n_train"] + meta["n_val"]), 2)
json.dump(meta, open("data/viwiki/meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"vocab_size = {vocab_size}, EOT = {eot}, byte/token = {meta['byte_per_token']}, "
      f"{len(cache):,} mẩu trong cache, {time.time() - t0:.0f} giây")
```

`get_wiki.py` đã chuẩn hoá NFC, nên `prepare.py` gọi thẳng `lt.t` (Tokenizer của `bpe.py`) để dùng cache; kết quả giống `lt.encode`.

Chạy: `python prepare.py`.

Kết quả kỳ vọng (ước lượng cho 50 MB và 3,2 byte/token, của bạn sẽ khác): `train` khoảng 14,8 triệu token, file khoảng 30 MB; `val` khoảng 0,8 triệu token. Dòng cuối in `vocab_size` và `EOT` đúng bằng hai số `Lab4Tok` của bạn (8192 và 8191 nếu Lab 4 đủ 7.935 merge). Thời gian ước lượng vài phút nhờ cache. Script đã chạy thật trên 300 bài giả với một tokenizer 600 token nạp qua `Lab4Tok`: `train: 285 bài, 75,993 token`, `val: 15 bài, 3,447 token`, `assert` qua, và giải mã `train.bin` ra đúng từng bài gốc.

Tự kiểm tra:

- `data/viwiki/meta.json` có `vocab_size` và `eot` bằng `lt.vocab_size` và `lt.eot`. Kích thước `train.bin` (byte) đúng bằng 2 × `n_train`.
- `python -c "import numpy as np; from codec import Codec; c = Codec('data/viwiki'); a = np.memmap('data/viwiki/train.bin', dtype=np.uint16, mode='r'); print(int(a.max()), c.meta['vocab_size'], c.decode(a[:120].tolist()))"` in số đầu nhỏ hơn số thứ hai, rồi đoạn đầu của bài thứ nhất, đọc được.
- Tính được số lượt qua dữ liệu: 4000 bước × 64 × 256 = 65.536.000 token, chia cho `n_train` của bạn. Với 14,8 triệu token là khoảng 4,4 lượt (Bài giảng 2 mục 3).

### Bước 6 — Train trên RTX 5060, ghi loss mỗi 100 bước

Mục tiêu: train model 13.884.672 tham số trong 4000 bước với cấu hình mặc định của `train.py` (B = 64, T = 256, lr 1e-3 → 1e-4, warmup 200, bf16). Loss được ghi mỗi 100 bước, VRAM đỉnh dưới 8 GB, `check_log.py` in `DAT`.

1. Chạy thử ngắn trước: `python train.py --max_iters 200`. Mất khoảng một phút (ước lượng). Kiểm ba điều trước khi chạy dài:
   - Dòng đầu phải là `thiet bi: cuda | so tham so: 13,884,672 | ...`. Số này ứng với vocab 8.192; nếu `lt.vocab_size` của bạn khác, so với 10.738.944 + 384 × V. Lệch công thức thì quay lại Bước 2.
   - Dòng `it 0`: train và val cùng gần ln V (khoảng 9,0; ln 8192 = 9,01), lr `5.00e-06` (= 1e-3 × 1/200).
   - Dòng `it 100`: cột tok/s từ 30k trở lên. Thấp hơn thì nghi đang chạy cpu hoặc chưa bật bf16 (Bài giảng 2 mục 8).
2. Chạy thật: `python train.py`. Để cửa sổ PowerShell mở tới khi in dòng `xong 4000 buoc`. Mở thêm một cửa sổ và gõ `nvidia-smi` để nhìn bộ nhớ GPU đang dùng.

Kết quả kỳ vọng. Số tham số, loss bước 0 và lr là số đúng; các cột còn lại là ước lượng, của bạn sẽ khác:

| Số đo | Kỳ vọng | Nguồn |
| --- | --- | --- |
| Số tham số | 13.884.672 | Bước 2, đã tính |
| Loss bước 0 | khoảng 9,0 | ln 8192 = 9,01 |
| lr bước 0 / 200 / 4000 | 5,00e-06 / 1,00e-03 / 1,00e-04 | công thức `get_lr` |
| Tốc độ | ước lượng 55k–220k token/s | Bài giảng 2 mục 8, 5–20 TFLOPS |
| Thời gian 4000 bước | ước lượng 5–25 phút, cộng thêm thời gian đánh giá | Bài giảng 2 mục 8 |
| VRAM đỉnh | ước lượng 3–4 GB | 2,65 GB tính tay + overhead |
| Val cuối | ước lượng 3,8–4,4; không quá 4,5 là đạt | ví dụ ở Bài giảng 2 mục 6 lấy 4,0 |

Mỗi lần đánh giá chạy 50 batch mỗi tập, tức 100 lượt forward. Forward tốn khoảng 1/3 một bước train, nên 41 lần đánh giá làm tổng thời gian dài thêm khoảng 1/3. Cột tok/s chỉ đo phần train.

3. Chép `check_log.py` từ mục Đề mẫu cổng 2 vào thư mục, rồi chạy `python check_log.py out/train_log.csv`. Dòng cuối phải là `DAT`. Script đã chạy thử trên một log giả đúng định dạng `train.py` ghi ra và đọc được đủ cột.
4. Vẽ đường loss. File này không cần torch; hàm thứ hai dùng ở Bước 8.

```python
# plot_utils.py — vẽ đường loss từ train_log.csv và vẽ bản đồ attention (không cần torch)
import csv
import os
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def ve_loss(csv_path, png_path):
    rows = list(csv.DictReader(open(csv_path)))
    it = [int(r["iter"]) for r in rows]
    plt.figure(figsize=(7, 4))
    plt.plot(it, [float(r["train_loss"]) for r in rows], label="train")
    plt.plot(it, [float(r["val_loss"]) for r in rows], label="val")
    plt.xlabel("bước")
    plt.ylabel("loss (cross-entropy)")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    os.makedirs(os.path.dirname(png_path) or ".", exist_ok=True)
    plt.savefig(png_path, dpi=120)
    plt.close()
    print("đã lưu", png_path)


def ve_ban_do(att, labels, png_path, title):
    """att: mảng (nh, T, T), dòng = query, cột = key. labels: T nhãn token."""
    nh, T = att.shape[0], att.shape[1]
    cot = 3 if nh % 3 == 0 else 2
    hang = (nh + cot - 1) // cot
    fig, axes = plt.subplots(hang, cot, figsize=(4.2 * cot, 4.2 * hang), squeeze=False)
    for h in range(hang * cot):
        ax = axes[h // cot][h % cot]
        if h >= nh:
            ax.axis("off")
            continue
        ax.imshow(att[h], cmap="viridis", vmin=0.0, vmax=1.0)
        ax.set_title(f"head {h}", fontsize=10)
        ax.set_xticks(range(T))
        ax.set_yticks(range(T))
        ax.set_xticklabels(labels, rotation=90, fontsize=7)
        ax.set_yticklabels(labels, fontsize=7)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(png_path, dpi=130)
    plt.close(fig)
    print("đã lưu", png_path)


if __name__ == "__main__":                       # python plot_utils.py out/train_log.csv figures/loss.png
    ve_loss(sys.argv[1], sys.argv[2])
```

Chạy: `python plot_utils.py out/train_log.csv figures/loss.png`. Đã chạy thử trên log giả: ra một hình hai đường train, val.

Đọc kết quả:

- Hai đường cùng giảm và sát nhau (cách dưới 0,3) là bình thường.
- 4000 bước là khoảng 4,4 lượt qua dữ liệu, nên cuối buổi train có thể tiếp tục giảm trong khi val chững lại. Nếu val tăng trở lại, `ckpt.pt` vẫn giữ bản val tốt nhất, vì `train.py` chỉ lưu khi val giảm.
- Perplexity = e^val. Với val 4,0 là khoảng 55: model phân vân trung bình giữa khoảng 55 token, so với 8192 lúc đầu.

Tự kiểm tra:

- `out/train_log.csv` có 41 dòng số (bước 0, 100, …, 4000).
- Cột `vram_gb` cuối dưới 8. Ghi số này và dòng `VRAM đỉnh` vào README.
- Loss bước 0 lệch 9,0 quá 0,3 thì dừng lại, xem bảng Nếu bị kẹt trước khi chạy tiếp.

### Bước 7 — Sinh 5 đoạn văn

Mục tiêu: nạp `out/ckpt.pt`, sinh 5 đoạn văn từ 5 câu mở đầu, ghi `out/samples.txt`. Script cũng đo một con số đơn giản cho tiêu chí "phần lớn đúng chính tả" của cổng 2: tỉ lệ âm tiết sinh ra có mặt trong 5 triệu ký tự đầu của dữ liệu. Âm tiết bịa như "nguyx" hay mảnh byte hỏng "�" sẽ không có trong đó.

```python
# sample.py — nạp out/ckpt.pt, sinh 5 đoạn văn, ghi samples.txt và đo tỉ lệ âm tiết có thật
import argparse
import torch
from model import GPT, GPTConfig
from codec import Codec, EOT, am_tiet, ti_le_am_tiet

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/viwiki")
ap.add_argument("--out", default="out")
ap.add_argument("--tokens", type=int, default=200)
ap.add_argument("--temperature", type=float, default=0.8)
ap.add_argument("--top_k", type=int, default=50)
ap.add_argument("--seed", type=int, default=42)
args = ap.parse_args()

device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
torch.manual_seed(args.seed)
ckpt = torch.load(f"{args.out}/ckpt.pt", map_location=device)
model = GPT(GPTConfig(**ckpt["cfg"])).to(device)
model.load_state_dict(ckpt["model"])
model.eval()
codec = Codec(args.data)
print(f"checkpoint buoc {ckpt['iter']}, val {ckpt['best_val']:.4f}, thiet bi {device}")

if codec.kind == "char":
    prompts = ["ROMEO:", "JULIET:", "KING HENRY VI:", "First Citizen:", "\n"]
    tu_dien = None
else:
    prompts = ["Hà Nội là", "Sông Mê Kông", "Năm 1945,", "Trong toán học,", "Phở là món"]
    with open(codec.meta["text_path"], encoding="utf-8") as f:
        tu_dien = set(am_tiet(f.read(5_000_000)))           # âm tiết gặp trong 5 triệu ký tự đầu

doan, tong_dung, tong_am = [], 0.0, 0
for p in prompts:
    idx = torch.tensor([codec.encode(p)], dtype=torch.long, device=device)
    out = model.generate(idx, args.tokens, temperature=args.temperature, top_k=args.top_k)
    text = codec.decode(out[0].tolist()).split(EOT)[0]       # dừng ở chỗ hết bài
    doan.append(text)
    msg = ""
    if tu_dien is not None:
        tl, n = ti_le_am_tiet(text[len(p):], tu_dien)        # bỏ phần prompt
        tong_dung, tong_am = tong_dung + tl * n, tong_am + n
        msg = f" | {n} am tiet, {tl:.0%} co trong du lieu"
    print(f"--- [{p.strip() or 'xuong dong'}]{msg}\n{text}\n")

with open(f"{args.out}/samples.txt", "w", encoding="utf-8") as f:
    f.write(f"temperature={args.temperature} top_k={args.top_k} tokens={args.tokens} seed={args.seed}\n\n")
    f.write("\n\n-----\n\n".join(doan))
if tong_am:
    print(f"ti le am tiet co that (ca 5 doan): {tong_dung / tong_am:.1%}")
print("da ghi", f"{args.out}/samples.txt")
```

Chạy: `python sample.py`. Thử luôn model Shakespeare trên Mac: `python sample.py --data data/shakespeare --out out_shakespeare --tokens 300`.

Kết quả kỳ vọng (ước lượng, của bạn sẽ khác):

- 5 đoạn, mỗi đoạn mở đầu đúng bằng câu gợi ý. Một đoạn có thể ngắn hơn các đoạn kia nếu model sinh EOT sớm ("hết bài").
- Câu ngắn đúng ngữ pháp, giọng văn bách khoa ("... là một ...", "... nằm ở ..."). Nội dung thường sai: năm, số liệu, tên người là bịa. Model 14 triệu tham số học được hình dạng của văn bản, chưa học được kiến thức.
- Dòng cuối: tỉ lệ âm tiết có thật ước lượng 85–95%. Dưới 80% là chưa đạt; xem bảng Nếu bị kẹt.
- Shakespeare: văn bản có dạng kịch (tên nhân vật viết hoa, dấu hai chấm, xuống dòng), nhiều từ tiếng Anh đúng nhưng câu vô nghĩa. Với val khoảng 1,9 thì đó là mức bình thường.

Hàm `am_tiet` và `ti_le_am_tiet` đã chạy thử: `am_tiet("Năm 1945, nước Việt Nam ra đời")` cho `['năm', 'nước', 'việt', 'nam', 'ra', 'đời']` (bỏ số và dấu câu). Phần sinh văn bản cần PyTorch và checkpoint của bạn.

Đọc kết quả: đổi nhiệt độ rồi chạy lại, giữ nguyên seed. `--temperature 0.3` cho văn trơn nhưng lặp cụm từ. `--temperature 1.3` cho nhiều âm tiết hỏng hơn, tỉ lệ âm tiết có thật giảm rõ. Chép ba tỉ lệ vào README.

Tự kiểm tra:

- `out/samples.txt` có dòng đầu ghi tham số sinh và 5 đoạn ngăn bằng `-----`.
- Chạy lại cùng lệnh trên cùng máy: văn bản giống hệt, vì `torch.manual_seed(42)`.
- Tự đọc 5 đoạn và đánh dấu vài âm tiết sai. Người hướng dẫn sẽ đọc đúng file này khi chấm cổng 2.

### Bước 8 — Vẽ bản đồ attention

Mục tiêu: nhìn tận mắt mỗi head đang "nhìn" token nào. Script chạy một câu qua model, lấy ma trận attention (B, nh, T, T) của lớp đầu và lớp cuối, vẽ mỗi head một ô. `F.scaled_dot_product_attention` không trả ma trận này (Bước 1), nên script bật `use_flash = False` để `model.py` tự tính softmax và giữ `last_att`.

```python
# attn_map.py — vẽ bản đồ attention của một câu, mọi head của lớp đầu và lớp cuối
import argparse
import os
import torch
from model import GPT, GPTConfig
from codec import Codec
from plot_utils import ve_ban_do

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/viwiki")
ap.add_argument("--out", default="out")
ap.add_argument("--text", default="Hà Nội là thủ đô của Việt Nam. Thành phố nằm bên sông Hồng.")
args = ap.parse_args()

ckpt = torch.load(f"{args.out}/ckpt.pt", map_location="cpu")    # CPU là đủ cho một câu
model = GPT(GPTConfig(**ckpt["cfg"]))
model.load_state_dict(ckpt["model"])
model.eval()
for blk in model.blocks:
    blk.attn.use_flash = False          # tự tính softmax để giữ lại ma trận att (last_att)

codec = Codec(args.data)
ids = codec.encode(args.text)
labels = [codec.decode([i]).replace(" ", "·").replace("\n", "↵") for i in ids]
print(len(ids), "token:", labels)
with torch.no_grad():
    model(torch.tensor([ids]))

os.makedirs("figures", exist_ok=True)
L = len(model.blocks)
for layer in [0, L - 1]:
    att = model.blocks[layer].attn.last_att[0].numpy()             # (nh, T, T)
    ve_ban_do(att, labels, f"figures/attn_L{layer}.png", f"lớp {layer}: dòng = query, cột = key")
    print(f"lop {layer}, token cuoi '{labels[-1]}' nhin nhieu nhat:")
    for h in range(att.shape[0]):
        top = att[h, -1].argsort()[::-1][:3]
        print(f"   head {h}: " + ", ".join(f"'{labels[j]}' {att[h, -1, j]:.2f}" for j in top))
```

Chạy: `python attn_map.py`. Muốn xem câu khác: `python attn_map.py --text "Sông Mê Kông chảy qua sáu quốc gia."`. Model Shakespeare: thêm `--data data/shakespeare --out out_shakespeare --text "ROMEO: But soft, what light"`.

Kết quả kỳ vọng: dòng đầu in số token và danh sách nhãn (dấu `·` thay khoảng trắng đầu token). Số token phụ thuộc tokenizer của bạn, ước lượng 15–30. Hai file `figures/attn_L0.png` và `figures/attn_L5.png`, mỗi file 6 ô (2 hàng × 3 cột). Mọi ô phải là tam giác dưới: nửa trên đường chéo tối hẳn. Hàm vẽ `ve_ban_do` đã chạy thật với ma trận ngẫu nhiên có mask: ra đúng 6 ô tam giác, chữ tiếng Việt có dấu hiển thị đúng với font mặc định của matplotlib. Ảnh từ model thật thì cần checkpoint của bạn.

Đọc kết quả. Một vài kiểu head thường gặp (model của bạn có thể có hoặc không):

- Ô sáng dọc đường ngay dưới đường chéo: head nhìn **token liền trước**, hay gặp ở lớp đầu.
- Cột đầu tiên sáng suốt: head dồn trọng số vào token đầu khi không có gì đáng nhìn. Đây không phải lỗi.
- Ô sáng rải rác ở các cột xa: head nối âm tiết của cùng một từ hoặc tên riêng ("Việt" → "Nam", "sông" → "Hồng"). Hay gặp hơn ở lớp cuối.

Đừng đọc quá nhiều vào một câu: bản đồ attention cho biết head lấy thông tin từ đâu, không cho biết nó làm gì với thông tin đó. Chọn một head có hình rõ nhất, mô tả bằng một câu trong README.

Tự kiểm tra:

- Mọi ô đều là tam giác dưới. Nếu nửa trên có màu, mask trong `model.py` sai: Buổi 4 cổng 2 sẽ hỏi đúng chỗ này.
- Ở dòng đầu tiên của mọi ô, chỉ ô (0, 0) sáng với trọng số 1: token đầu chỉ nhìn được chính nó.
- Ba số in sau mỗi `head` là ba trọng số lớn nhất của token cuối; cộng lại không vượt quá 1.

### Bước 9 — README

Mục tiêu: viết `README.md` để người hướng dẫn chạy lại được lab và thấy đủ số đo của cổng 2 mà không phải hỏi bạn. Mỗi ô `___` là số của bạn; cột "Kỳ vọng" chép từ các bước trên.

```markdown
# Tuần 10 — Lab 5: GPT từ đầu

## Máy và phiên bản
- Mac: MacBook Air M3, torch ___, mps = ___
- PC: RTX 5060 8 GB, torch ___, CUDA ___, bf16 = ___
- Tokenizer: models/lab5.model, vocab_size = ___, eot = ___

## Cách chạy
| Lệnh | Máy | Thời gian của tôi |
| --- | --- | --- |
| python prepare_shakespeare.py && python train.py --data data/shakespeare --out out_shakespeare ... | Mac | ___ phút (mps), ___ phút (cpu) |
| python get_wiki.py --mb 50 | PC | ___ phút |
| python prepare.py | PC | ___ phút |
| python train.py | PC | ___ phút |
| python sample.py && python attn_map.py | PC | ___ giây |

## Số tham số
| | Tay | count_params.py |
| --- | --- | --- |
| Mac (V = 65) | 808.320 | ___ |
| PC (V = ___) | ___ (= 10.738.944 + 384 × V) | ___ |

## Dữ liệu
| | Của tôi | Kỳ vọng (ước lượng) |
| --- | --- | --- |
| MB văn bản | ___ | 50 |
| Số bài giữ / bỏ | ___ / ___ | — |
| Token train / val | ___ / ___ | 14,8 triệu / 0,8 triệu |
| Byte/token | ___ | 3,2 |

## Train
| | Shakespeare (Mac) | Wikipedia (PC) | Kỳ vọng PC (ước lượng) |
| --- | --- | --- | --- |
| Loss bước 0 | ___ | ___ | ln V (9,01 với 8192) |
| Val cuối / tốt nhất | ___ | ___ | 3,8–4,4 |
| Token/giây | ___ | ___ | 55k–220k |
| VRAM đỉnh | — | ___ GB | 3–4 GB |
| check_log.py | ___ | ___ | DAT |

![loss](figures/loss.png)

## Sinh văn bản (out/samples.txt)
| Temperature | Tỉ lệ âm tiết có thật |
| --- | --- |
| 0,3 | ___ |
| 0,8 | ___ |
| 1,3 | ___ |

Một đoạn tôi thích nhất: ___

## Bản đồ attention
![lớp 0](figures/attn_L0.png)
![lớp cuối](figures/attn_L5.png)

Head rõ nhất: lớp ___, head ___, nó nhìn ___.

## Ba điều rút ra
1. ___
2. ___
3. ___
```

Tự kiểm tra:

- Không còn ô `___` nào. Ô không đo được thì ghi lý do, không để trống.
- `git status` không thấy `data/` hay `*.pt`, nhưng có `out/train_log.csv`, `out/samples.txt` và ba hình trong `figures/`.
- Một người khác chỉ cần README này và Lab 4 là chạy lại được từ Bước 0.

### Nếu bị kẹt

Bảng này gom lỗi hay gặp của riêng lab. Lỗi về công thức và code model xem thêm bảng Lỗi thường gặp ở mục Bài tập.

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'tok_lab4'` hoặc `FileNotFoundError: models/lab5.model` | Chưa chép file từ week09, hoặc chưa làm Bước 5 của Lab 4 | Chạy lại lệnh chép ở Bước 0; nếu week09 chưa có `lab5.model`, chạy `python tok_lab4.py` bên đó trước |
| `count_params.py` ra 13.891.584 | Để `bias=True` cho `qkv` (thừa 6 × 3 × 384 = 6.912) | Chép lại `model.py` nguyên từ Bài giảng 1 mục 8 |
| `prepare_shakespeare.py` báo lỗi mạng hoặc SSL | Mạng chặn raw.githubusercontent.com | Mở link trong trình duyệt, lưu thành `data/shakespeare/input.txt`, chạy lại |
| `get_wiki.py` báo không tìm thấy config `20231101.vi` | Dataset đổi tên hoặc thêm bản dump mới | Mở trang dataset, chọn config `.vi` mới nhất, sửa một dòng `load_dataset` |
| `prepare.py` dừng ở `assert vocab_size <= 65536` | Tokenizer quá lớn so với `uint16` | Train lại Lab 4 với vocab nhỏ hơn (8192 là đủ) |
| Dòng `it 0` có loss cao hơn ln V nhiều (ví dụ 70–80) | Thiếu `_init_weights` hoặc std lớn | Giữ init std 0,02 của `model.py` (Lab tuần 8, Bài 7 tuần này) |
| `CUDA out of memory` | Batch quá lớn, hoặc đang chạy attention tự viết khi train | Giữ `use_flash = True` khi train; giảm `--batch_size 32` và ghi vào README |
| tok/s dưới 30k trên PC | Dòng đầu in `thiet bi: cpu`: torch bản CPU | Cài lại torch bản CUDA theo Lab 3 Bước 0 |
| Loss thành `nan`, script dừng với `loss la NaN/inf` | lr quá lớn hoặc dữ liệu có id ngoài vocab | Giảm `--lr 6e-4`; kiểm `a.max() < vocab_size` (Bước 5) |
| Val giảm rồi tăng lại sau khoảng 3000 bước | Học thuộc: 4,4 lượt qua dữ liệu nhỏ | Không phải lỗi; `ckpt.pt` đã giữ bản tốt nhất. Muốn tốt hơn thì lấy thêm MB hoặc tăng `--dropout 0.2` |
| Tỉ lệ âm tiết có thật dưới 80% | Val còn cao, hoặc temperature cao | Kiểm val cuối; sinh lại với `--temperature 0.7`; train thêm bước |
| `attn_map.py` báo `last_att` là `None` | Quên đặt `use_flash = False` trước khi chạy model | Giữ vòng `for blk in model.blocks` ở đầu script |
| Nhãn trên bản đồ có ký tự `�` | Token là nửa chữ cái UTF-8 (BPE mức byte) | Không phải lỗi; ghi chú trong README |

### Tiêu chí đạt

Lab đạt khi đủ mọi dòng dưới đây. Cột cuối ghi số đã chạy khi soạn bài, hoặc ghi rõ khi chưa chạy được.

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 1 | `model.py` đúng | In 28992 tham số, `causal dung: True`, `flash == tu viet: True` | 28.992 bằng công thức; phần torch chưa chạy trong môi trường soạn |
| 1 | Head kiểu video khớp bản gộp | Hai dòng `video == gop` là `True` | Phép chép hàng kiểm bằng numpy: khớp |
| 2 | Đếm tham số | Ba cách cùng số; `kiem_np.py` in `khop: True`, `causal: True` | 808.320; 13.884.672 (V = 8192); 3.904 |
| 3 | Shakespeare trên Mac | Loss bước 0 gần 4,17; val cuối dưới 2,1; `check_log.py` in `DAT` | nanoGPT ghi 1,88 cho cấu hình này (CPU) |
| 4 | Dữ liệu Wikipedia | 10–50 MB, NFC `True`, mỗi bài kết thúc bằng EOT | Hàm `ghi` chạy đúng trên bài giả |
| 5 | `prepare.py` | `vocab_size`, `eot` trong `meta.json` bằng `Lab4Tok`; giải mã được `train.bin` | Bài giả: giải mã khớp từng bài |
| 6 | Train trên RTX 5060 | 41 dòng log; VRAM đỉnh dưới 8 GB; `check_log.py` in `DAT` (val cuối ≤ 4,5) | Ước lượng: VRAM 3–4 GB, val 3,8–4,4 |
| 7 | 5 đoạn văn | `samples.txt` đủ 5 đoạn; tỉ lệ âm tiết có thật từ 80% | Ước lượng 85–95% |
| 8 | Bản đồ attention | Hai hình, mọi ô tam giác dưới; README mô tả một head | Hàm vẽ chạy đúng trên ma trận giả |
| 9 | README đủ mục | Không còn ô `___`; có hình loss và hai hình attention | — |

## Bài tập có lời giải

Mười bốn bài: Bài 1–12 xếp từ dễ đến khó, Bài 13–14 là hai bài thêm mức Vừa. Làm trên giấy trước, máy tính bỏ túi được phép. Chỉ xem lời giải sau khi đã có đáp số của mình. Mọi con số đã được kiểm lại bằng Python và NumPy 2.x trên CPU; máy soạn bài không có PyTorch, nên code ở đây chỉ dùng NumPy. Ký hiệu giống hai bài giảng: B = batch, T = số token, d = `n_embd`, h = `n_head`, hs = d / h, V = `vocab_size`, L = `n_layer`, log là log tự nhiên. Đề mẫu cổng 2 nằm ngay sau bảng Lỗi thường gặp.

### Bài 1 (Dễ) — Đếm tham số theo công thức

Cấu hình: V = 4096, T = 128, L = 4, h = 4, d = 128, có weight tying, model giống hệt `model.py` (qkv không bias, `lm_head` không bias). (a) Đếm tham số một Block. (b) Đếm tổng. (c) So với công thức xấp xỉ 12·L·d² + V·d. (d) Bỏ weight tying thì tổng là bao nhiêu? Embedding chiếm bao nhiêu phần trăm model?

**Lời giải.**

Một Block, theo bảng của Bài giảng 1, mục 9:

| Thành phần | Công thức | Số tham số |
| --- | --- | --- |
| ln1 + ln2 | 4d | 512 |
| attn.qkv | 3d² | 49.152 |
| attn.proj | d² + d | 16.512 |
| ffn.fc | 4d² + 4d | 66.048 |
| ffn.proj | 4d² + d | 65.664 |
| **Một Block** | **12d² + 10d** | **197.888** |

Tổng = 4 × 197.888 + tok\_emb 4096 × 128 + pos\_emb 128 × 128 + ln\_f 2 × 128 = 791.552 + 524.288 + 16.384 + 256 = **1.332.480**.

Xấp xỉ: 12 × 4 × 128² + 4096 × 128 = 786.432 + 524.288 = 1.310.720, thấp hơn 1,6%. Sai số lớn hơn cấu hình Lab 5 (0,9%) vì d nhỏ thì phần 10d và pos\_emb chiếm tỉ lệ lớn hơn.

Bỏ tying: thêm một ma trận V × d = 524.288, tổng 1.856.768. Với tying, embedding chiếm 524.288 / 1.332.480 = 39,3% model. Model càng nhỏ, embedding càng "nặng", nên tying càng đáng giá.

### Bài 2 (Dễ) — Kiểm tra bằng GPT-2 small

GPT-2 small có V = 50.257, T = 1024, L = 12, d = 768, có weight tying. Khác `model.py` ở một điểm: lớp qkv **có** bias. (a) Một Block có bao nhiêu tham số? (b) Tổng có khớp con số "124M" hay được nhắc không? (c) Viết code đếm cho cả ba cấu hình (Bài 1, Lab 5, GPT-2).

**Lời giải.**

Bias của qkv thêm 3d vào mỗi Block: 12d² + 13d = 12 × 589.824 + 13 × 768 = 7.077.888 + 9.984 = 7.087.872.

Tổng = 12 × 7.087.872 + 50.257 × 768 + 1024 × 768 + 2 × 768 = 85.054.464 + 38.597.376 + 786.432 + 1.536 = **124.439.808**. Đây đúng là con số mà `GPT2LMHeadModel` của Hugging Face in ra, nên "124M" là số đã tính cả embedding (dùng chung với lm\_head).

```python
# dem_tham_so.py — đếm tham số GPT theo công thức (không cần torch)
def dem(V, T, L, d, tying=True, qkv_bias=False):
    blk = 12 * d * d + 10 * d + (3 * d if qkv_bias else 0)   # một Block
    tong = L * blk + V * d + T * d + 2 * d                   # + tok_emb, pos_emb, ln_f
    if not tying:
        tong += V * d                                        # lm_head riêng, không bias
    return blk, tong

for ten, cfg in [("Bai 1", dict(V=4096, T=128, L=4, d=128)),
                 ("Lab 5", dict(V=8192, T=256, L=6, d=384)),
                 ("GPT-2", dict(V=50257, T=1024, L=12, d=768, qkv_bias=True))]:
    blk, n = dem(**cfg)
    _, n2 = dem(**cfg, tying=False)
    xap_xi = 12 * cfg["L"] * cfg["d"] ** 2 + cfg["V"] * cfg["d"]
    print(f"{ten}: block={blk:,} tong={n:,} khong tying={n2:,} xap xi={xap_xi:,} "
          f"sai so={(n - xap_xi) / n:.1%} embedding={cfg['V'] * cfg['d'] / n:.1%}")
```

Kết quả (đã chạy, Python 3.13):

```bash
Bai 1: block=197,888 tong=1,332,480 khong tying=1,856,768 xap xi=1,310,720 sai so=1.6% embedding=39.3%
Lab 5: block=1,773,312 tong=13,884,672 khong tying=17,030,400 xap xi=13,762,560 sai so=0.9% embedding=22.7%
GPT-2: block=7,087,872 tong=124,439,808 khong tying=163,037,184 xap xi=123,532,032 sai so=0.7% embedding=31.0%
```

Dòng Lab 5 phải trùng 13.884.672 mà `model.py` in ra. Nếu bạn ra 13.891.584 (thừa 6.912 = 6 × 3 × 384), bạn đã để `bias=True` cho qkv.

### Bài 3 (Dễ) — Shape qua từng lớp

Cấu hình nhỏ của Bài giảng 1, mục 10: V = 100, T tối đa 16, L = 2, h = 2, d = 32. Đưa vào `idx` shape (4, 8). Ghi shape sau mỗi bước, theo đúng code `model.py`.

**Lời giải.** B = 4, T = 8, hs = 32 / 2 = 16.

| Bước | Tensor | Shape |
| --- | --- | --- |
| 1 | `idx` | (4, 8) |
| 2 | `tok_emb(idx)` | (4, 8, 32) |
| 3 | `pos_emb(arange(8))` | (8, 32), broadcast khi cộng |
| 4 | x vào Block | (4, 8, 32) |
| 5 | `qkv(x)` | (4, 8, 96) |
| 6 | q sau `split` | (4, 8, 32) |
| 7 | q sau `view` | (4, 8, 2, 16) |
| 8 | q sau `transpose(1, 2)` | (4, 2, 8, 16) |
| 9 | `att = q @ k.transpose(-2, -1)` | (4, 2, 8, 8) |
| 10 | `att @ v` | (4, 2, 8, 16) |
| 11 | sau `transpose(1, 2).contiguous().view` | (4, 8, 32) |
| 12 | `ffn.fc` | (4, 8, 128) |
| 13 | ra Block, sau `ln_f` | (4, 8, 32) |
| 14 | `logits` | (4, 8, 100) |
| 15 | `logits.view(-1, 100)` và `targets.view(-1)` | (32, 100) và (32,) |

Hai chỗ hay sai: bước 9 có T × T chứ không phải T × hs, và bước 15 gộp B × T = 32 bài dự đoán thành một batch cho `cross_entropy`. Mỗi lớp attention giữ 4 × 2 × 8 × 8 = 512 trọng số attention.

### Bài 4 (Dễ) — Mask nhân quả

(a) Viết ma trận mask cho T = 4. Có bao nhiêu ô được nhìn, bao nhiêu ô bị che? (b) Token thứ 3 có điểm \[1, 2, 3, 5\] với 4 key, ô cuối là tương lai. Value: v₁ = \[1, 0\], v₂ = \[0, 1\], v₃ = \[1, 1\], v₄ = \[10, 10\]. Tính output khi đặt −∞ **trước** softmax. (c) Một bạn làm ngược: softmax cả 4 ô rồi đặt ô cuối về 0. Tính output. Đổi điểm tương lai từ 5 thành 0 thì output của hai cách thay đổi thế nào?

**Lời giải.**

Mask là ma trận tam giác dưới (1 = được nhìn):

```bash
[[1 0 0 0]
 [1 1 0 0]
 [1 1 1 0]
 [1 1 1 1]]
```

Được nhìn T(T + 1)/2 = 10 ô, bị che 6 ô.

Cách đúng: softmax(\[1, 2, 3\]) = \[0,0900; 0,2447; 0,6652\], ô thứ 4 bằng 0. Output = 0,0900·\[1, 0\] + 0,2447·\[0, 1\] + 0,6652·\[1, 1\] = \[0,7553; 0,9100\].

Cách sai: softmax(\[1, 2, 3, 5\]) = \[0,0152; 0,0414; 0,1125; 0,8310\]. Đặt ô cuối về 0 còn \[0,0152; 0,0414; 0,1125; 0\], tổng chỉ 0,1690, không còn là phân phối. Output = \[0,1277; 0,1538\].

Đổi điểm tương lai thành 0: cách đúng không đổi (ô đó không bao giờ vào softmax). Cách sai thành \[0,0871; 0,2369; 0,6439; 0\], tổng 0,9679, output \[0,7311; 0,8808\]. Output phụ thuộc token tương lai qua mẫu số của softmax: đó là rò rỉ thông tin. Model sẽ học "chép đáp án" khi train, rồi sinh văn bản kém vì lúc sinh không có tương lai để chép.

### Bài 5 (Vừa) — Tính tay một head attention 3 token

d = hs = 2, quy ước numpy (x @ W). Ba token: x₁ = \[1, 0\], x₂ = \[0, 1\], x₃ = \[1, 1\].

```latex
W_Q = \begin{bmatrix} 1 & 0 \\ 0 & 1 \end{bmatrix}, \quad W_K = \begin{bmatrix} 1 & 1 \\ 0 & 1 \end{bmatrix}, \quad W_V = \begin{bmatrix} 1 & 0 \\ 0 & 2 \end{bmatrix}
```

(a) Tính Q, K, V. (b) Tính QKᵀ/√2 và áp mask. (c) Tính softmax từng dòng và output.

**Lời giải.**

Q = X W\_Q = X: q₁ = \[1, 0\], q₂ = \[0, 1\], q₃ = \[1, 1\].

K = X W\_K: k₁ = \[1, 1\], k₂ = \[0, 1\], k₃ = \[1, 2\].

V = X W\_V: v₁ = \[1, 0\], v₂ = \[0, 2\], v₃ = \[1, 2\].

QKᵀ (dòng là query, cột là key) = \[\[1, 0, 1\], \[1, 1, 2\], \[2, 1, 3\]\]. Chia √2 ≈ 1,4142 rồi che tam giác trên:

|  | key 1 | key 2 | key 3 |
| --- | --- | --- | --- |
| query 1 | 0,7071 | −∞ | −∞ |
| query 2 | 0,7071 | 0,7071 | −∞ |
| query 3 | 1,4142 | 0,7071 | 2,1213 |

Softmax:

- Dòng 1: \[1, 0, 0\]. Output = v₁ = \[1, 0\].
- Dòng 2: hai điểm bằng nhau → \[0,5; 0,5; 0\]. Output = 0,5·\[1, 0\] + 0,5·\[0, 2\] = \[0,5; 1\].
- Dòng 3: e^1,4142 = 4,1133; e^0,7071 = 2,0281; e^2,1213 = 8,3421; tổng 14,4835 → \[0,2840; 0,1400; 0,5760\]. Output = 0,2840·\[1, 0\] + 0,1400·\[0, 2\] + 0,5760·\[1, 2\] = \[0,8600; 1,4320\].

Kiểm tra: mỗi dòng cộng lại bằng 1, ô bị che bằng 0 chính xác. Bài 11 chạy lại đúng phép tính này ở dạng tổng quát.

### Bài 6 (Vừa) — Vai trò của residual và LayerNorm

(a) Tính LayerNorm (γ = 1, β = 0, bỏ qua ε) của x = \[2, 4, 6, 8\] và của 10x = \[20, 40, 60, 80\]. Nhận xét. (b) Mạng 10 lớp nối tiếp, mỗi lớp có đạo hàm cục bộ f′ = 0,05 (giống lúc mới init, khi `proj` được khởi tạo rất nhỏ). Tính hệ số gradient từ đầu ra về đầu vào khi không có residual và khi có residual x + f(x). (c) Vì sao `model.py` dùng pre-norm, không đặt LayerNorm lên chính đường residual?

**Lời giải.**

Trung bình 5, phương sai ((−3)² + (−1)² + 1² + 3²) / 4 = 5, độ lệch chuẩn √5 = 2,2361. LN(x) = \[−3, −1, 1, 3\] / 2,2361 = \[−1,3416; −0,4472; 0,4472; 1,3416\]. Với 10x, trung bình và độ lệch chuẩn cùng nhân 10, kết quả **giống hệt**. LayerNorm bỏ độ lớn, chỉ giữ "hình dạng" của vector, nên đầu vào mỗi lớp attention và FFN luôn cùng thang đo dù x trên residual lớn dần qua các Block.

Không residual: gradient nhân 10 đạo hàm cục bộ, 0,05¹⁰ ≈ 9,8 × 10⁻¹⁴. Coi như bằng 0: các lớp đầu không học được gì. Có residual: mỗi lớp góp 1 + f′ = 1,05, nên 1,05¹⁰ ≈ 1,63. Phần "1" là đường cao tốc; gradient về tới đầu mạng gần như nguyên vẹn, dù các lớp chưa học được gì.

Pre-norm: x ← x + Attn(LN(x)). Đường x đi thẳng từ embedding tới `ln_f` không qua phép chuẩn hoá nào, nên đạo hàm luôn giữ được phần 1 nói trên. Post-norm (bài báo 2017) đặt LN lên chính tổng x + f(x), gradient phải đi qua L lần LN; model sâu khi đó cần warmup cẩn thận hơn mới train được. Vì đường x không được chuẩn hoá, model cần thêm một `ln_f` trước `lm_head`.

### Bài 7 (Vừa) — Vì sao loss bước 0 ≈ ln V

(a) Model chưa học gì cho xác suất đều 1/V cho mọi token. Tính loss khi V = 8192, V = 100, V = 50.257. (b) Đầu ra `ln_f` có mỗi chiều phương sai khoảng 1. `lm_head` (chính là `tok_emb` vì tying) khởi tạo std = 0,02. Độ lệch chuẩn của logits khoảng bao nhiêu? Loss bước 0 bao nhiêu? (c) Một bạn quên `_init_weights`, nên `tok_emb` giữ init mặc định của `nn.Embedding` là N(0, 1). Loss bước 0 thành bao nhiêu?

**Lời giải.**

Phân phối đều: loss = −ln(1/V) = ln V. ln 8192 = 9,0109; ln 100 = 4,6052; ln 50.257 = 10,8249. Đây là "mốc đoán mù".

Mỗi logit là tổng của d = 384 tích h\_i·w\_i, mỗi tích có phương sai 1 × 0,02². Độ lệch chuẩn logits = 0,02 × √384 = 0,392. Logits gần 0 nên phân phối gần đều. Với σ nhỏ, loss kỳ vọng ≈ ln V + σ²/2 = 9,0109 + 0,0768 = 9,088.

Với std = 1: σ = √384 = 19,6. Logits lớn và lệch nhau hàng chục đơn vị, softmax gần one-hot vào một token ngẫu nhiên, và token đó gần như luôn sai. Công thức σ²/2 không còn dùng được (nó chỉ đúng khi σ nhỏ); phải mô phỏng:

```python
# loss_init.py — loss bước 0 phụ thuộc độ lớn khởi tạo lm_head
import math
import numpy as np

rng = np.random.default_rng(0)
V, d, n = 8192, 384, 512                      # n vị trí, nhãn ngẫu nhiên
h = rng.standard_normal((n, d))               # đầu ra ln_f: mỗi chiều trung bình 0, phương sai 1
y = rng.integers(0, V, n)
for std in [0.02, 1.0]:
    W = rng.standard_normal((d, V)) * std     # lm_head (= tok_emb khi tying)
    z = h @ W                                 # logits (n, V)
    m = z.max(axis=1, keepdims=True)
    lse = np.log(np.exp(z - m).sum(axis=1)) + m[:, 0]
    loss = (lse - z[np.arange(n), y]).mean()
    print(f"std={std}: do lech logits={z.std():.3f}, loss={loss:.3f}, ln V={math.log(V):.3f}")
```

Kết quả (đã chạy, numpy 2.x):

```bash
std=0.02: do lech logits=0.392, loss=9.083, ln V=9.011
std=1.0: do lech logits=19.629, loss=74.566, ln V=9.011
```

Loss bước 0 khoảng 9,08 là bình thường (sai lệch 0,07 so với ln V). Loss khoảng 75 nghĩa là init sai: model bắt đầu bằng việc "tự tin sai", và hàng trăm bước đầu chỉ để kéo logits về gần 0. Vì vậy dòng đầu tiên cần nhìn trong log train là loss bước 0.

### Bài 8 (Vừa) — FLOPs ≈ 6ND cho một lần train

Lab 5: N = 13.884.672, B = 64, T = 256, 4000 bước. (a) Model thấy bao nhiêu token D? (b) Tính 6ND, và phần attention 12·L·T·d·D. (c) Với 5, 10, 20 TFLOPS hiệu dụng, train mất bao lâu? (d) Quy tắc Chinchilla gợi ý D ≈ 20N. Lab 5 đang ở đâu so với quy tắc đó? (e) GPT-3 (175 tỷ tham số, 300 tỷ token) cần bao nhiêu FLOPs, gấp bao nhiêu lần Lab 5?

**Lời giải.**

D = 4000 × 64 × 256 = 65.536.000 token.

6ND = 6 × 13.884.672 × 65.536.000 ≈ 5,46 × 10¹⁵ FLOPs. Hệ số 6 = 2 (forward: một nhân + một cộng cho mỗi tham số) + 4 (backward gấp đôi forward). Phần attention 12 × 6 × 256 × 384 × D ≈ 4,64 × 10¹⁴, thêm khoảng 8,5%. Tổng ≈ 5,92 × 10¹⁵.

```python
# flops_mem.py (phần 1) — FLOPs cả lần train
N, L, T, d, B = 13_884_672, 6, 256, 384, 64
D = 4000 * B * T                                    # số token đi qua model
flops = 6 * N * D
flops_att = 12 * L * T * d * D
print(f"D = {D:,} token, 6ND = {flops:.3e}, them attention = {flops_att:.3e}")
for tf in [5, 10, 20]:
    print(f"  {tf:2d} TFLOPS hieu dung -> {(flops + flops_att) / (tf * 1e12) / 60:.1f} phut")
```

Kết quả (đã chạy):

```bash
D = 65,536,000 token, 6ND = 5.460e+15, them attention = 4.639e+14
   5 TFLOPS hieu dung -> 19.7 phut
  10 TFLOPS hieu dung -> 9.9 phut
  20 TFLOPS hieu dung -> 4.9 phut
```

Khớp ước tính "5–25 phút" của Bài giảng 2, mục 8.

Chinchilla: 20N ≈ 277,7 triệu token. Lab 5 dùng D/N ≈ 4,7 token mỗi tham số, ít hơn khoảng 4 lần. Nhưng tập train chỉ có khoảng 14,8 triệu token; muốn đủ 277,7 triệu token thì phải lặp lại dữ liệu khoảng 19 lần, và model sẽ học thuộc. Với dữ liệu nhỏ, giới hạn là dữ liệu chứ không phải tính toán.

GPT-3: 6 × 175 × 10⁹ × 300 × 10⁹ = 3,15 × 10²³ FLOPs, gấp khoảng 5,8 × 10⁷ lần (58 triệu lần) 6ND của Lab 5.

### Bài 9 (Vừa) — Bộ nhớ activation

Dùng các công thức của Bài giảng 2, mục 8 (đơn vị GiB = 1024³ byte): trạng thái 16N byte; activation 34·B·T·d byte mỗi lớp; nếu không dùng flash thì thêm 5·B·h·T² byte mỗi lớp để lưu ma trận attention; logits 10·B·T·V byte. B = 64, d = 384, L = 6, h = 6, V = 8192. (a) Tính từng phần với T = 256. (b) Tăng T lên 1024 (pos\_emb thêm 768 × 384 tham số). Phần nào tăng 4 lần, phần nào tăng 16 lần? (c) Cấu hình nào vừa RTX 5060 8 GB?

**Lời giải.**

```python
# flops_mem.py (phần 2) — bộ nhớ khi train
L, d, h, V, B = 6, 384, 6, 8192, 64
GiB = 1024 ** 3
for T_ in [256, 1024]:
    N_ = L * (12 * d * d + 10 * d) + V * d + T_ * d + 2 * d
    act = L * B * T_ * d * 34                        # Korthikanti 2022, có flash
    att = L * B * T_ * T_ * h * 5                    # thêm nếu lưu ma trận T×T
    lg = B * T_ * V * 10
    print(f"T={T_}: trang thai {N_ * 16 / GiB:.2f}, activation {act / GiB:.2f}, "
          f"them T*T {att / GiB:.2f}, logits {lg / GiB:.2f} GiB; "
          f"tong flash {(N_ * 16 + act + lg) / GiB:.2f}, khong flash {(N_ * 16 + act + att + lg) / GiB:.2f}")
```

Kết quả (đã chạy):

```bash
T=256: trang thai 0.21, activation 1.20, them T*T 0.70, logits 1.25 GiB; tong flash 2.65, khong flash 3.36
T=1024: trang thai 0.21, activation 4.78, them T*T 11.25, logits 5.00 GiB; tong flash 9.99, khong flash 21.24
```

| Phần | Tỉ lệ theo T | T = 256 (GiB) | T = 1024 (GiB) |
| --- | --- | --- | --- |
| Trạng thái (w, grad, Adam) | gần như không đổi | 0,21 | 0,21 |
| Activation | × 4 (tuyến tính theo T) | 1,20 | 4,78 |
| Ma trận attention T × T (không flash) | × 16 (bình phương theo T) | 0,70 | 11,25 |
| Logits | × 4 | 1,25 | 5,00 |

Với model nhỏ, trạng thái gần như không đáng kể; bộ nhớ nằm ở activation và logits, tức là tỉ lệ với B × T. T = 256 vừa 8 GB cả khi không flash (3,36 GiB). T = 1024 thì không: 9,99 GiB với flash, đã vượt 8 GB (7,45 GiB). Muốn T = 1024 thì giảm B xuống 16: mọi phần trừ trạng thái chia 4, còn khoảng 2,66 GiB. Bản attention tự viết (`use_flash = False`) chỉ dùng để vẽ bản đồ attention, không dùng để train ngữ cảnh dài.

### Bài 10 (Vừa) — Temperature và top-k khi sinh

Logits ở vị trí cuối cho 5 token là z = \[3, 2, 1, 0, −1\]. (a) Tính phân phối với temperature 1 và 0,7. (b) Thêm top-k = 3 với temperature 0,7. (c) Máy bốc u = 0,95 rồi chọn token theo xác suất cộng dồn. Ở (b) chọn token nào? (d) Greedy chọn token nào, temperature có ảnh hưởng không?

**Lời giải.**

T = 1: e³ = 20,0855; e² = 7,3891; e¹ = 2,7183; e⁰ = 1; e⁻¹ = 0,3679; tổng 31,5608 → p = \[0,6364; 0,2341; 0,0861; 0,0317; 0,0117\].

T = 0,7: chia logits cho 0,7 → \[4,2857; 2,8571; 1,4286; 0; −1,4286\] → p = \[0,7610; 0,1824; 0,0437; 0,0105; 0,0025\]. Token đầu từ 64% lên 76%: phân phối nhọn hơn.

Top-k = 3, T = 0,7: chỉ giữ \[4,2857; 2,8571; 1,4286\] → p = \[0,7710; 0,1848; 0,0443\], hai token cuối bằng 0. Cộng dồn: \[0,7710; 0,9557; 1\]. u = 0,95 nằm trong \[0,7710; 0,9557) → chọn **token 2** (đếm từ 1).

Greedy luôn chọn token 1. Chia mọi logit cho cùng một số dương không đổi thứ tự, nên temperature không ảnh hưởng greedy; top-k với k ≥ 1 cũng vậy. Hai núm này chỉ có tác dụng khi lấy mẫu.

Thứ tự trong `generate` của `model.py`: chia temperature trước, cắt top-k sau, rồi softmax. Đổi thứ tự hai bước đầu cho cùng kết quả, vì chia cho số dương không đổi thứ tự. Lab dùng T = 0,8 và top-k = 50: đủ nhọn để ra chữ hợp lý, đủ đa dạng để không lặp.

### Bài 11 (Khó) — Tự viết causal self-attention bằng numpy, so với vòng lặp

Viết `attn_vec(x, Wqkv, Wo, bo, n_head)` dạng ma trận, giống hệt nhánh `use_flash = False` của `CausalSelfAttention`, quy ước numpy (x @ W): x shape (B, T, d), Wqkv shape (d, 3d), Wo shape (d, d). Viết thêm `attn_loop` tính cùng phép tính bằng vòng lặp qua batch, head, vị trí; vòng lặp chỉ nhìn j ≤ t nên không cần mask. Kiểm tra bốn điều: (a) hai bản khớp đến sai số máy; (b) mỗi dòng attention cộng lại bằng 1; (c) mọi ô tương lai bằng 0; (d) đổi token cuối thì các vị trí trước không đổi. Đo thời gian hai bản với B = 8, T = 128, d = 64, h = 4.

**Lời giải.**

```python
# attn_numpy.py — causal self-attention nhiều head bằng numpy, so với vòng lặp
import time
import numpy as np

def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)      # trừ max: tránh tràn exp
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)

def attn_vec(x, Wqkv, Wo, bo, n_head):
    """x (B, T, d); Wqkv (d, 3d); Wo (d, d). Quy ước numpy: x @ W."""
    B, T, d = x.shape
    hs = d // n_head
    q, k, v = np.split(x @ Wqkv, 3, axis=-1)                   # mỗi cái (B, T, d)
    q = q.reshape(B, T, n_head, hs).transpose(0, 2, 1, 3)      # (B, h, T, hs)
    k = k.reshape(B, T, n_head, hs).transpose(0, 2, 1, 3)
    v = v.reshape(B, T, n_head, hs).transpose(0, 2, 1, 3)
    att = q @ k.transpose(0, 1, 3, 2) / np.sqrt(hs)            # (B, h, T, T)
    mask = np.tril(np.ones((T, T), dtype=bool))
    att = np.where(mask, att, -np.inf)                         # che tương lai TRƯỚC softmax
    att = softmax(att, axis=-1)
    y = att @ v                                                # (B, h, T, hs)
    y = y.transpose(0, 2, 1, 3).reshape(B, T, d)               # nối các head
    return y @ Wo + bo, att

def attn_loop(x, Wqkv, Wo, bo, n_head):
    """Cùng phép tính, viết bằng vòng lặp từng batch, head, vị trí."""
    B, T, d = x.shape
    hs = d // n_head
    out = np.zeros((B, T, d))
    for b in range(B):
        qkv = x[b] @ Wqkv                                      # (T, 3d)
        q, k, v = qkv[:, :d], qkv[:, d:2 * d], qkv[:, 2 * d:]
        y = np.zeros((T, d))
        for h in range(n_head):
            sl = slice(h * hs, (h + 1) * hs)
            for t in range(T):
                s = np.array([q[t, sl] @ k[j, sl] for j in range(t + 1)]) / np.sqrt(hs)
                w = np.exp(s - s.max()); w = w / w.sum()       # chỉ j ≤ t: mask bằng cách không nhìn
                y[t, sl] = sum(w[j] * v[j, sl] for j in range(t + 1))
        out[b] = y @ Wo + bo
    return out

rng = np.random.default_rng(0)
B, T, d, n_head = 2, 5, 8, 2
x = rng.standard_normal((B, T, d))
Wqkv = rng.standard_normal((d, 3 * d)) * 0.3
Wo = rng.standard_normal((d, d)) * 0.3
bo = np.zeros(d)

y1, att = attn_vec(x, Wqkv, Wo, bo, n_head)
y2 = attn_loop(x, Wqkv, Wo, bo, n_head)
print("shape y:", y1.shape, "shape att:", att.shape)
print("sai lech vec vs loop:", np.abs(y1 - y2).max())
print("tong moi dong att = 1:", np.allclose(att.sum(-1), 1.0))
iu = np.triu_indices(T, k=1)                                   # các ô phía trên đường chéo
print("o tuong lai = 0:", np.all(att[:, :, iu[0], iu[1]] == 0))
x2 = x.copy(); x2[:, -1] += 10.0                               # đổi mạnh token cuối
y3, _ = attn_vec(x2, Wqkv, Wo, bo, n_head)
print("causal: vi tri truoc khong doi:", np.allclose(y1[:, :-1], y3[:, :-1]))
print("vi tri cuoi co doi:", not np.allclose(y1[:, -1], y3[:, -1]))

xb = rng.standard_normal((8, 128, 64))
Wb, Wob = rng.standard_normal((64, 192)) * 0.1, rng.standard_normal((64, 64)) * 0.1
t0 = time.perf_counter(); attn_vec(xb, Wb, Wob, np.zeros(64), 4); t1 = time.perf_counter()
attn_loop(xb, Wb, Wob, np.zeros(64), 4); t2 = time.perf_counter()
print(f"B=8, T=128, d=64: vec {1000*(t1-t0):.1f} ms, loop {1000*(t2-t1):.0f} ms")
```

Kết quả (đã chạy, numpy 2.x; dòng thời gian phụ thuộc máy):

```bash
shape y: (2, 5, 8) shape att: (2, 2, 5, 5)
sai lech vec vs loop: 4.440892098500626e-16
tong moi dong att = 1: True
o tuong lai = 0: True
causal: vi tri truoc khong doi: True
vi tri cuoi co doi: True
B=8, T=128, d=64: vec 19.5 ms, loop 1017 ms
```

Đọc kết quả:

- Sai lệch 4,4 × 10⁻¹⁶ là sai số làm tròn float64. Hai bản là cùng một phép tính.
- Bản ma trận nhanh hơn khoảng 50 lần ngay trên CPU, vì mọi phép nhân được gom thành vài lệnh `@` lớn. Trên GPU khoảng cách còn lớn hơn nhiều.
- Phép thử causal là phép thử mạnh nhất: cộng 10 vào token cuối mà các vị trí trước không nhúc nhích. Nếu bạn quên mask, dòng này in `False`.
- Bản numpy dùng W shape (vào, ra). `nn.Linear` của PyTorch lưu `weight` shape (ra, vào), nên muốn nạp trọng số từ `model.py` thì `Wqkv = qkv.weight.T`, `Wo = proj.weight.T`, `bo = proj.bias`.

### Bài 12 (Khó) — Chọn hình dạng model trong cùng ngân sách

Ba cấu hình cùng V = 8192, T = 256, B = 64, hs = 64, cùng D = 65.536.000 token: (A) L = 6, d = 384 (Lab 5); (B) L = 12, d = 256; (C) L = 3, d = 512. Với mỗi cấu hình, tính N, FLOPs mỗi token (6N + 12LTd), thời gian train ở 10 TFLOPS, activation (34·B·T·d·L) và tổng bộ nhớ (thêm 16N và logits 10·B·T·V). Cấu hình nào nên thử trước?

**Lời giải.**

```python
# hinh_dang.py — so ba hình dạng model cùng cỡ
GiB = 1024 ** 3
V, T, B, D = 8192, 256, 64, 65_536_000
for L, d, h in [(6, 384, 6), (12, 256, 4), (3, 512, 8)]:
    body = L * (12 * d * d + 10 * d)
    N = body + V * d + T * d + 2 * d
    ft = 6 * N + 12 * L * T * d
    act = L * B * T * d * 34
    tong = N * 16 + act + B * T * V * 10
    print(f"L={L:2d} d={d} h={h}: N={N:,} than={body:,} flops/token={ft/1e6:.1f}M "
          f"10TFLOPS={ft*D/10e12/60:.1f} phut act={act/GiB:.2f} GiB tong={tong/GiB:.2f} GiB")
```

Kết quả (đã chạy):

```bash
L= 6 d=384 h=6: N=13,884,672 than=10,639,872 flops/token=90.4M 10TFLOPS=9.9 phut act=1.20 GiB tong=2.65 GiB
L=12 d=256 h=4: N=11,631,104 than=9,467,904 flops/token=79.2M 10TFLOPS=8.7 phut act=1.59 GiB tong=3.02 GiB
L= 3 d=512 h=8: N=13,778,944 than=9,452,544 flops/token=87.4M 10TFLOPS=9.5 phut act=0.80 GiB tong=2.25 GiB
```

| Cấu hình | N | Phần thân | Phút ở 10 TFLOPS | Activation (GiB) | Tổng (GiB) |
| --- | --- | --- | --- | --- | --- |
| A: L = 6, d = 384 | 13.884.672 | 10.639.872 | 9,9 | 1,20 | 2,65 |
| B: L = 12, d = 256 | 11.631.104 | 9.467.904 | 8,7 | 1,59 | 3,02 |
| C: L = 3, d = 512 | 13.778.944 | 9.452.544 | 9,5 | 0,80 | 2,25 |

Ba cấu hình có phần thân gần bằng nhau (9,5–10,6 triệu) và thời gian gần bằng nhau. Khác biệt nằm ở chỗ khác: activation tỉ lệ với L × d, nên model sâu và hẹp (B) tốn bộ nhớ nhất dù ít tham số nhất. Model nông và rộng (C) dồn 30% tham số vào embedding, phần không "suy nghĩ".

Thử A trước. Bài báo scaling law của Kaplan và cộng sự (2020) cho thấy, với cùng số tham số phần thân, loss phụ thuộc rất ít vào tỉ lệ sâu/rộng trong một khoảng rộng. Vì vậy chọn cấu hình đã biết chạy ổn, rồi chỉ đổi hình dạng khi có số đo val loss thật. Con số tính tay chỉ trả lời "có vừa máy không, mất bao lâu", không trả lời "cái nào cho loss thấp hơn".

### Bài 13 (Vừa) — So loss giữa hai tokenizer bằng bit mỗi byte

Bạn train hai model giống hệt nhau, chỉ khác tokenizer, rồi đo trên cùng một tập val 1.000.000 byte UTF-8. Tokenizer A: V = 4096, trung bình 2,6 byte/token, val loss 3,6. Tokenizer B: V = 8192, 3,2 byte/token, val loss 4,0. (a) Tập val có bao nhiêu token với mỗi tokenizer? Model nào có loss mỗi token thấp hơn? (b) Đổi cả hai sang bit mỗi byte (bpb). Model nào thật sự dự đoán văn bản tốt hơn? (c) Tính bpb của mốc "đoán mù" ln V cho mỗi tokenizer. (d) Video Karpathy đạt val loss 1,48 trên Shakespeare mức ký tự (ASCII, 1 byte mỗi ký tự). Đổi sang bpb. Có nên kết luận model nào tốt hơn không?

**Lời giải.**

Số token = số byte / (byte mỗi token): A có 1.000.000 / 2,6 ≈ 384.615 token, B có 312.500 token. Nhìn loss mỗi token thì A thắng (3,6 < 4,0). Nhưng mỗi token của B chứa nhiều chữ hơn, nên đoán đúng một token B khó hơn đoán đúng một token A. So từng token là so hai đơn vị khác nhau.

Cách so công bằng là tính trên đơn vị chung là byte. Loss là số nat mỗi token; chia ln 2 để ra bit, rồi chia số byte mỗi token:

```latex
\text{bpb} = \frac{\text{loss (nat/token)}}{\ln 2 \times \text{số byte mỗi token}}
```

A: 3,6 / (0,6931 × 2,6) = 1,998 bpb. B: 4,0 / (0,6931 × 3,2) = 1,803 bpb. B tốt hơn khoảng 10%, dù loss mỗi token cao hơn. Nói cách khác: nếu dùng model để nén tập val, B cần khoảng 220 KiB, A cần 244 KiB.

Mốc đoán mù: A là ln 4096 / (0,6931 × 2,6) = 4,615 bpb, B là ln 8192 / (0,6931 × 3,2) = 4,062 bpb. Ngay cả mốc xuất phát cũng khác nhau, nên "loss giảm bao nhiêu so với ln V" cũng không so được giữa hai tokenizer.

Shakespeare: 1,48 / (0,6931 × 1) = 2,135 bpb. Con số này đã cùng đơn vị với hai model trên, nhưng văn bản khác hẳn: tiếng Anh cổ 1 MB so với Wikipedia tiếng Việt, mà chữ tiếng Việt có dấu tốn 2–3 byte UTF-8. bpb chỉ so được khi cùng tập val; khác dữ liệu thì không kết luận được.

```python
# bpb.py — đổi loss mỗi token (nat) sang bit mỗi byte để so hai tokenizer
import math

def bpb(loss_nat_per_token, bytes_per_token):
    return loss_nat_per_token / (math.log(2) * bytes_per_token)

n_bytes = 1_000_000                       # cùng một tập val, tính bằng byte UTF-8
cases = [("A: V=4096", 4096, 2.6, 3.6),
         ("B: V=8192", 8192, 3.2, 4.0)]
for name, V, bpt, loss in cases:
    n_tok = n_bytes / bpt
    print(f"{name}: {n_tok:,.0f} token, loss={loss}, ppl={math.exp(loss):.1f}, "
          f"bpb={bpb(loss, bpt):.3f}, doan_mu_bpb={bpb(math.log(V), bpt):.3f}, "
          f"nen_KiB={bpb(loss, bpt) * n_bytes / 8 / 1024:.0f}")
print(f"video Shakespeare (1 byte/ky tu): bpb={bpb(1.48, 1.0):.3f}")
```

Kết quả (đã chạy, Python 3, chỉ dùng thư viện chuẩn):

```bash
A: V=4096: 384,615 token, loss=3.6, ppl=36.6, bpb=1.998, doan_mu_bpb=4.615, nen_KiB=244
B: V=8192: 312,500 token, loss=4.0, ppl=54.6, bpb=1.803, doan_mu_bpb=4.062, nen_KiB=220
video Shakespeare (1 byte/ky tu): bpb=2.135
```

Trong Lab 5, lấy số byte mỗi token thật từ dòng `prepare.py` in ra, và ghi cả val loss lẫn bpb vào README. Khi bạn đổi vocab ở các tuần sau, chỉ bpb mới so được với kết quả cũ.

### Bài 14 (Vừa) — Mã hoá vị trí sin/cos của bài báo 2017

Mục 3.5 của "Attention Is All You Need" không học `pos_emb` mà dùng bảng cố định:

```latex
PE_{(pos,\,2i)} = \sin\!\left(\frac{pos}{10000^{2i/d}}\right), \qquad PE_{(pos,\,2i+1)} = \cos\!\left(\frac{pos}{10000^{2i/d}}\right)
```

(a) Với d = 4, tính tay PE cho vị trí 0, 1, 2. (b) Viết `sincos_pe(T, d)` bằng numpy, cho T = 256, d = 384. Giá trị nằm trong khoảng nào? Thay `pos_emb` bằng bảng này thì model Lab 5 bớt bao nhiêu tham số? (c) Kiểm tra bằng code: tích vô hướng PE\[p\] · PE\[p + k\] có phụ thuộc p không? Giải thích bằng công thức lượng giác. (d) Bảng sin/cos tính được cho vị trí 300, còn `pos_emb` thì không. Vậy model dùng sin/cos có đọc tốt chuỗi 300 token không?

**Lời giải.**

Với d = 4 có hai cặp chiều. Cặp i = 0 có tần số 1/10000⁰ = 1; cặp i = 1 có tần số 1/10000^(2/4) = 1/100. Mỗi vị trí là \[sin(pos), cos(pos), sin(pos/100), cos(pos/100)\]:

| pos | sin(pos) | cos(pos) | sin(pos/100) | cos(pos/100) |
| --- | --- | --- | --- | --- |
| 0 | 0 | 1 | 0 | 1 |
| 1 | 0,8415 | 0,5403 | 0,0100 | 1,0000 |
| 2 | 0,9093 | −0,4161 | 0,0200 | 0,9998 |

Cặp đầu quay nhanh, cặp sau quay chậm, giống kim giây và kim giờ: cùng nhau chúng cho mỗi vị trí một vector riêng. Với d = 384, bước sóng trải từ 2π tới gần 10000 · 2π.

```python
# sincos_pe.py — mã hoá vị trí sin/cos của bài báo 2017 (mục 3.5)
import numpy as np

def sincos_pe(T, d):
    pos = np.arange(T)[:, None]                    # (T, 1)
    i2 = np.arange(0, d, 2)[None, :]               # 2i = 0, 2, 4, ... (1, d/2)
    angle = pos / 10000 ** (i2 / d)                # (T, d/2)
    pe = np.zeros((T, d))
    pe[:, 0::2] = np.sin(angle)                    # chiều chẵn
    pe[:, 1::2] = np.cos(angle)                    # chiều lẻ
    return pe

print(sincos_pe(3, 4).round(4))                    # khớp bảng tính tay

pe = sincos_pe(256, 384)
print(pe.shape, pe.min().round(3), pe.max().round(3))
print("tham so pos_emb hoc duoc bi bo:", 256 * 384)

# tích vô hướng PE[p]·PE[p+k] chỉ phụ thuộc khoảng cách k, không phụ thuộc p
for k in (1, 5):
    print(k, [round(float(pe[p] @ pe[p + k]), 4) for p in (0, 50, 200)])

# vượt block_size: bảng sin/cos tính được cho vị trí 300, bảng học được thì không
print(sincos_pe(301, 384)[300, :4].round(4))
```

Kết quả (đã chạy, numpy 2.x):

```bash
[[ 0.      1.      0.      1.    ]
 [ 0.8415  0.5403  0.01    1.    ]
 [ 0.9093 -0.4161  0.02    0.9998]]
(256, 384) -1.0 1.0
tham so pos_emb hoc duoc bi bo: 98304
1 [186.7676, 186.7676, 186.7676]
5 [142.1164, 142.1164, 142.1164]
[-0.9998 -0.0221 -0.0636 -0.998 ]
```

Giá trị nằm trong \[−1, 1\], cùng cỡ với embedding sau init. Bỏ `pos_emb` bớt T · d = 98.304 tham số, tổng Lab 5 còn 13.786.368. Tích vô hướng không phụ thuộc p vì mỗi cặp chiều góp sin(ωp)·sin(ω(p + k)) + cos(ωp)·cos(ω(p + k)) = cos(ωk), chỉ còn k. Nhờ vậy, về nguyên tắc, attention có thể nhận ra "cách nhau k token" ở bất kỳ đâu trong chuỗi. Kiểm tra thêm: k = 0 cho PE\[p\] · PE\[p\] = d/2 = 192, vì mỗi cặp góp sin² + cos² = 1.

Tính được vector cho vị trí 300 không có nghĩa là model đọc tốt chuỗi 300 token. Model chưa từng gặp các vector đó khi train, nên chất lượng thường giảm khi vượt độ dài đã train. Bài báo chỉ nêu đây là một giả thuyết để chọn sin/cos, và báo rằng bảng học được cho kết quả gần như bằng. RoPE của Llama, Qwen giữ ý "chỉ phụ thuộc khoảng cách" nhưng áp trực tiếp lên q và k.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Loss bước 0 khoảng 70–80 với V = 8192, thay vì khoảng 9,0 | Quên `self.apply(self._init_weights)`, embedding giữ init N(0, 1) nên logits lệch chuẩn khoảng 20 | Gọi `_init_weights`; in loss bước 0 trước khi train, phải gần ln V (Bài 7) |
| Đếm tham số ra 17.030.400 thay vì 13.884.672 | Weight tying viết `lm_head.weight.data.copy_(tok_emb.weight)`: hai ma trận riêng, chỉ giống nhau lúc đầu | Gán đúng một đối tượng: `self.lm_head.weight = self.tok_emb.weight` (Bài 1) |
| Đếm tham số thừa 6.912 (ra 13.891.584) | `nn.Linear(d, 3d)` của qkv để bias mặc định `True` | `bias=False` cho qkv; GPT-2 thì có bias, nên số của nó là 12d² + 13d mỗi Block (Bài 2) |
| `loss = nan` ngay bước 0 | Mask đảo chiều: `masked_fill(self.mask[:T, :T], -inf)` thiếu dấu `~`, dòng cuối bị che toàn bộ, softmax của toàn −∞ ra NaN | Che chỗ mask bằng False: `masked_fill(~self.mask[:T, :T], float("-inf"))`; in thử ma trận mask với T = 4 (Bài 4) |
| Val loss tụt rất nhanh xuống dưới 1, nhưng văn bản sinh ra vô nghĩa | Mask để lọt tương lai (dùng `triu` thay `tril`, hoặc không che), model chép token kế tiếp khi train | Chạy phép thử causal: đổi token cuối, các vị trí trước phải không đổi (Bài 11) |
| `causal dung: False` dù mask đúng | Ghép head bằng `y.view(B, T, C)` mà quên `transpose(1, 2)`: shape đúng nhưng trộn các vị trí với nhau | `y.transpose(1, 2).contiguous().view(B, T, C)` (Bài 3, bước 11) |
| `RuntimeError: view size is not compatible with input tensor's size and stride` | Gọi `view` ngay sau `transpose` | Thêm `.contiguous()`, hoặc dùng `reshape` |
| Chỉ dòng 5 (flash == tự viết) trượt, các dòng khác đều đạt | Quên chia `math.sqrt(hs)`, hoặc chia `sqrt(C)` thay vì `sqrt(hs)` | Chia đúng √hs = 8 với hs = 64; nhánh flash đúng vì \`scaled\_dot\_product\_attention\` tự chia √hs (\`scale\` mặc định), nên chỉ nhánh tự viết lệch |
| `CUDA out of memory` khi tăng `block_size` lên 1024 | Activation và logits tăng 4 lần, ma trận attention tăng 16 lần (Bài 9) | Giảm B theo cùng tỉ lệ, giữ `use_flash = True` khi train |
| Văn bản sinh ra lặp đi lặp lại một cụm | Greedy (`argmax`) hoặc temperature quá thấp (Bài 10) | Lấy mẫu với T = 0,8 và top-k = 50 |
| `AssertionError` ở `forward` khi sinh đoạn dài hơn 256 token | Quên cắt `idx[:, -block_size:]` trong `generate` | Cắt đúng T token cuối trước mỗi lần gọi model |
| Loss train giảm đều nhưng val loss ngừng giảm từ giữa chừng rồi tăng | Model học thuộc: 14 triệu tham số trên khoảng 15 triệu token, lặp vài epoch (Bài 8) | Giữ checkpoint val tốt nhất, thêm dữ liệu, hoặc giữ dropout 0,1 |
| `RuntimeError: Expected all tensors to be on the same device` ở dòng cộng `pos_emb` | Tự gõ lại từ video: `torch.arange(T)` tạo trên CPU trong khi model ở CUDA/MPS, hoặc mask lưu bằng thuộc tính thường thay vì buffer | `torch.arange(T, device=idx.device)`; tạo mask bằng `register_buffer` để nó đi theo `.to(device)` |
| `AssertionError: n_embd phải chia hết cho n_head` | Chọn số head không chia hết d, ví dụ d = 384, h = 5 | Chọn h là ước của d (384 chia hết cho 1, 2, 3, 4, 6, 8, 12…), hoặc đổi cả cặp như d = 320, h = 5 |
| Loss chỉ xuống ngang bigram rồi đứng (khoảng 2,5 với Shakespeare) dù đã có 6 Block | Quên cộng residual (`x = self.attn(self.ln1(x))` thay vì `x = x + ...`), hoặc quên `ln_f` trước `lm_head` | So `Block.forward` với hai dòng `x = x + ...` ở Bài giảng 1, mục 8; kiểm tra `ln_f` có trong `forward` |
| Loss đứng gần ln V (khoảng 9,0) suốt hàng trăm bước | Không có cập nhật nào: quên `optimizer.step()`, gọi `zero_grad()` giữa `backward()` và `step()`, hoặc hàm lịch lr trả về 0 | In `lr` và `norm` (giá trị `clip_grad_norm_` trả về) mỗi 100 bước; giữ đúng thứ tự sáu dòng ở Bài giảng 2, mục 5 (zero\_grad trước backward, step sau clip) |
| Loss bước 0 bình thường nhưng thành `nan` sau vài trăm bước | Learning rate quá cao, quên clip gradient, hoặc autocast dùng `torch.float16` mà không có `GradScaler` | Dùng `dtype=torch.bfloat16`; gọi `clip_grad_norm_` trước `optimizer.step()`; hạ max\_lr (ví dụ 6e-4) và train lại từ checkpoint tốt gần nhất |
| `CUDA error: no kernel image is available for execution on the device` | Bản PyTorch đang cài không có kernel cho kiến trúc Blackwell (sm\_120) của RTX 5060 | Cài lại PyTorch theo lệnh trên pytorch.org cho bản CUDA mới; kiểm tra `torch.cuda.get_arch_list()` có `sm_120` |
| `CUDA out of memory` với B = 64, T = 256 dù ước tính chỉ khoảng 3–4 GB | Màn hình, trình duyệt hoặc một tiến trình train cũ đang giữ VRAM | `nvidia-smi` tìm và dừng tiến trình cũ; nếu vẫn thiếu, dùng gradient accumulation: `zero_grad()` một lần, chạy 2 micro-batch × 32, mỗi lần chia loss cho 2 rồi `backward()`, sau đó clip và `step()` một lần. Batch hiệu dụng vẫn là 64 |

## Đề mẫu bài kiểm tra cổng 2

Khoảng 105 phút, 100 điểm, chấm trong buổi họp với người hướng dẫn. Được dùng giấy, máy tính bỏ túi, máy có Python, numpy, PyTorch và tài liệu chính thức của PyTorch. Không dùng AI, không mở bài giảng, code cũ hay đáp án.

**Đạt cổng 2 khi đủ cả năm điều kiện:**

1. Hồ sơ: Lab 3, Lab 4, Lab 5 đã commit, mỗi lab có README ghi lệnh chạy, cấu hình và số đo.
2. GPT nhỏ train ổn định: `check_log.py` (dưới đây) in `DAT` trên `train_log.csv` của Lab 5, và người hướng dẫn đọc 5 đoạn văn sinh ra thấy phần lớn âm tiết đúng chính tả.
3. Phần A1 đúng cả 7 câu. Sai số học được sửa tại chỗ một lần; sai cách làm thì làm lại đề A1 đổi số sau 2–3 ngày.
4. Phần B1: viết lại attention trong 30 phút, `python test_attention.py` báo mọi dòng `DAT`.
5. Phần C2 đúng ít nhất 4/5 câu, và tổng điểm ≥ 70.

Không đạt điều kiện nào thì ôn phần đó rồi thi lại riêng phần đó, không phải thi lại cả đề.

**Kiểm tra hồ sơ (trước giờ thi).** Script đọc log Lab 5. Đổi tên cột cho khớp file của bạn. Code đã chạy thử trên một file log giả để kiểm cú pháp; ngưỡng 4,5 lấy từ mục tiêu tuần.

```python
# check_log.py — kiểm tiêu chí "train ổn định" từ train_log.csv
import csv, math, sys

path = sys.argv[1] if len(sys.argv) > 1 else "out/train_log.csv"
rows = list(csv.DictReader(open(path)))
it = [int(r["iter"]) for r in rows]
tr = [float(r["train_loss"]) for r in rows]
va = [float(r["val_loss"]) for r in rows if r.get("val_loss")]
WARMUP, K = 200, 5                                   # trung bình trượt 5 điểm log

ok_nan = all(math.isfinite(v) for v in tr + va)
after = [l for i, l in zip(it, tr) if i >= WARMUP]
ma = [sum(after[j - K + 1:j + 1]) / K for j in range(K - 1, len(after))]
max_up = max([b - a for a, b in zip(ma, ma[1:])] + [0.0])
print(f"khong NaN/inf: {ok_nan}")
print(f"trung binh truot tang lon nhat sau warmup: {max_up:.3f} (dat khi <= 0.1)")
print(f"val dau {va[0]:.3f} -> val cuoi {va[-1]:.3f} (dat khi <= 4.5)")
print("DAT" if ok_nan and max_up <= 0.1 and va[-1] <= 4.5 else "CHUA DAT")
```

**Dữ kiện chung cho Phần A.** Model E giống hệt `model.py` (weight tying, qkv không bias, `lm_head` không bias):

```python
GPTConfig(vocab_size=2048, block_size=128, n_layer=4, n_head=4, n_embd=64, dropout=0.0)
```

Batch B = 8, độ dài T = 128. Giữ 4 chữ số sau dấu phẩy.

**Phần A — Tính tay (40 điểm, khoảng 40 phút).** Ghi công thức và bước trung gian.

A1 — bảy câu bắt buộc (4 đ mỗi câu, cần đúng cả 7):

1. Đếm chính xác số tham số của model E. So với công thức xấp xỉ 12·L·d² + V·d.
2. Nêu shape của q sau `transpose(1, 2)`, của `att` và của `logits`. Mỗi lớp attention có bao nhiêu trọng số attention?
3. Với T = 5, ma trận mask có bao nhiêu ô được nhìn và bao nhiêu ô bị che?
4. Loss bước 0 nên vào khoảng bao nhiêu? Nếu `train.py` in loss bước 0 là 10,5 thì nghi gì?
5. Một head, 3 token, điểm đã chia √hs (dòng là query, ô "·" là tương lai): dòng 1 = \[1, ·, ·\]; dòng 2 = \[0, 2, ·\]; dòng 3 = \[1, 1, 0\]. Value: v₁ = \[2, 0\], v₂ = \[0, 2\], v₃ = \[1, 1\]. Tính ma trận attention và output 3 token.
6. Logits ở vị trí cuối là \[2, 1, 0, −1\]. Tính phân phối với temperature 0,5; rồi với temperature 0,5 và top-k = 2.
7. Train model E trên D = 20.000.000 token. Tính 6ND. Với 5 TFLOPS hiệu dụng thì mất bao nhiêu giây?

A2 (12 đ). (a) Bỏ weight tying thì model E có bao nhiêu tham số, tying tiết kiệm bao nhiêu phần trăm? (b) Ước tính bộ nhớ khi train model E với B = 8, T = 128, đơn vị MiB = 2²⁰ byte: trạng thái 16N byte; activation 34·B·T·d·L; logits 10·B·T·V; ma trận attention khi không flash 5·B·h·T²·L. Phần nào lớn nhất?

**Phần B — Code (35 điểm).**

B1 (25 đ, đúng 30 phút) — viết lại attention. Quy trình:

1. Trước giờ thi, người hướng dẫn chạy `python test_attention.py --make-ref` trên code gốc. Lệnh này lưu logits của checkpoint Lab 5 trên một batch cố định vào `out/attn_ref.pt`.
2. Người hướng dẫn xoá thân hai hàm `__init__` và `forward` của lớp `CausalSelfAttention` trong `model.py`, chỉ giữ dòng `class` và docstring.
3. Người học viết lại trong 30 phút. Giữ tên thuộc tính để checkpoint nạp được: `qkv` (không bias), `proj` (có bias), buffer `mask` (`persistent=False`), `attn_drop`, `resid_drop`, cờ `use_flash` (mặc định `True`, nhánh `False` tự tính và lưu `last_att`).
4. Hết giờ, chạy `python test_attention.py`. Đạt khi cả 7 dòng in `DAT`.

```python
# test_attention.py — chấm Phần B1 cổng 2 (chạy trên CPU, không cần GPU)
import math, os, sys
import torch
from model import GPT, GPTConfig

REF, CKPT = "out/attn_ref.pt", "out/ckpt.pt"

def lab5_model():
    ck = torch.load(CKPT, map_location="cpu")
    m = GPT(GPTConfig(**ck["cfg"]))
    m.load_state_dict(ck["model"])
    return m.eval()

if "--make-ref" in sys.argv:                    # người hướng dẫn chạy TRƯỚC khi xoá code
    torch.manual_seed(1)
    m = lab5_model()
    idx = torch.randint(0, m.cfg.vocab_size, (2, 64))
    with torch.no_grad():
        logits, _ = m(idx)
    torch.save({"idx": idx, "logits": logits}, REF)
    print("da luu", REF)
    sys.exit()

ok = True
def check(ten, dk):
    global ok
    ok = ok and bool(dk)
    print(("DAT   " if dk else "TRUOT ") + ten)

torch.manual_seed(0)
cfg = GPTConfig(vocab_size=100, block_size=16, n_layer=2, n_head=2, n_embd=32, dropout=0.0)
model = GPT(cfg).eval()
idx = torch.randint(0, cfg.vocab_size, (4, 8))
tgt = torch.randint(0, cfg.vocab_size, (4, 8))
with torch.no_grad():
    logits, loss = model(idx, tgt)
    check("1 so tham so = 28992", sum(p.numel() for p in model.parameters()) == 28992)
    check("2 logits shape (4, 8, 100)", tuple(logits.shape) == (4, 8, 100))
    check("3 loss buoc 0 ~ ln V", abs(loss.item() - math.log(cfg.vocab_size)) < 0.05)
    idx2 = idx.clone()
    idx2[:, -1] = (idx2[:, -1] + 1) % cfg.vocab_size
    check("4 causal", torch.allclose(logits[:, :-1], model(idx2)[0][:, :-1], atol=1e-6))
    for b in model.blocks:
        b.attn.use_flash = False
    logits3, _ = model(idx)
    check("5 flash == tu viet", torch.allclose(logits, logits3, atol=1e-5))
    att = model.blocks[0].attn.last_att
    check("6 last_att (4, 2, 8, 8), dong cong 1, tuong lai = 0",
          att is not None and tuple(att.shape) == (4, 2, 8, 8)
          and torch.allclose(att.sum(-1), torch.ones(4, 2, 8), atol=1e-6)
          and bool((att.triu(diagonal=1) == 0).all()))
    if os.path.exists(REF):
        ref = torch.load(REF)
        check("7 khop checkpoint Lab 5", torch.allclose(lab5_model()(ref["idx"])[0], ref["logits"], atol=1e-4))
    else:
        check("7 co file " + REF, False)
print("DAT" if ok else "CHUA DAT")
```

Script này chưa chạy ở máy soạn bài (không có torch). Sáu phép kiểm đầu là đúng các dòng kiểm tra ở Bài giảng 1, mục 10, mà kết quả kỳ vọng đã ghi ở đó. Phép kiểm 7 bắt lỗi mà init ngẫu nhiên không lộ, như tách q, k, v sai thứ tự ở cả hai nhánh. Quên chia √hs thì dòng 5 trượt, vì nhánh flash tự chia √hs.

B2 (10 đ, khoảng 15 phút). Viết `causal_attention(x, Wqkv, Wo, bo, n_head)` bằng numpy, quy ước x @ W, trả về `(y, att)`. Chạy trên dữ liệu cố định dưới đây và in năm dòng: shape, `y.sum()` 6 chữ số, `y[0, 0]` và `att[0, 0, -1]` làm tròn 4 chữ số, rồi phép thử causal (đặt token cuối bằng 0). Đạt khi khớp đáp án đến 1e-6.

```python
B, T, d, n_head = 2, 4, 6, 2
x = np.sin(np.arange(B * T * d)).reshape(B, T, d)
Wqkv = 0.3 * np.cos(np.arange(d * 3 * d)).reshape(d, 3 * d)
Wo = 0.3 * np.sin(np.arange(d * d) + 1.0).reshape(d, d)
bo = np.full(d, 0.1)
```

**Phần C — Giải thích (25 điểm, khoảng 20 phút, vấn đáp).**

C1 (10 đ). Ba câu trên chính code B1 vừa viết: (a) vì sao chia √hs, và chuyện gì xảy ra nếu bỏ; (b) vì sao đặt −∞ trước softmax mà không đặt 0 sau softmax; (c) `att` có shape gì, và vì sao các phần tử khác nhau trong batch không trộn vào nhau.

C2 (15 đ, 3 đ mỗi câu). Người hướng dẫn bốc 5 câu bằng `random.sample(range(1, 13), 5)`. Trả lời bằng lời của mình, có con số khi câu hỏi cần.

1. Mô hình ngôn ngữ V token, chưa train, có loss khởi đầu khoảng bao nhiêu? Tính với V = 8192 và V = 60.
2. Perplexity là gì? Loss 2,0 và loss 4,0 (nat) ứng với perplexity bao nhiêu?
3. Bỏ hết hàm kích hoạt thì mạng 10 lớp Linear tương đương mạng mấy lớp? Vì sao?
4. AdamW giữ thêm gì cho mỗi tham số? Trạng thái train của model 13.884.672 tham số tốn bao nhiêu byte?
5. Warmup và cosine decay mỗi thứ giải quyết vấn đề gì? Với max\_lr = 1e-3, min\_lr = 1e-4, warmup 200, 4000 bước, lr ở bước 2100 là bao nhiêu?
6. bf16 khác fp16 ở đâu? Vì sao train bf16 không cần loss scaling, nhưng vẫn giữ trọng số FP32?
7. LayerNorm khác BatchNorm ở chiều chuẩn hoá nào? Vì sao mô hình ngôn ngữ dùng LayerNorm?
8. Dropout p = 0,1 làm gì khi train và khi eval? Vì sao nhân 1/(1 − p)?
9. Mô tả một vòng merge của BPE. Vì sao cùng một câu, tiếng Việt thường tốn nhiều token hơn tiếng Anh?
10. `nn.Embedding(V, d)` tương đương phép toán nào với vector one-hot?
11. Nhìn đồ thị loss train/val, nhận ra overfitting thế nào? Nêu ba cách chữa.
12. Gradient clipping với max\_norm = 1 làm gì với gradient g = \[3, 4\]? Khi nào nó có tác dụng?

**Thang chấm.** A1: mỗi câu 4 đ khi đúng số và có bước trung gian; đúng công thức, sai số học thì 2 đ và được sửa tại chỗ một lần. A2: (a) 4 đ, (b) 8 đ. B1: 25 đ khi cả 7 dòng `DAT`; mỗi dòng `TRUOT` trừ 4 đ, nhưng điều kiện đạt cổng vẫn cần đủ 7. B2: 10 đ khi khớp cả năm dòng; sai một dòng trừ 2 đ. C1: (a) 4 đ, (b) 3 đ, (c) 3 đ. C2: mỗi câu 3 đ, đúng ý chính là đủ, không cần trùng chữ. Sai kéo theo từ câu trước không bị trừ lần hai.

### Đáp án cổng 2

Mọi con số dưới đây đã kiểm bằng Python và numpy 2.x. Phần dùng PyTorch (B1) chưa chạy ở máy soạn bài; nó là đúng lớp `CausalSelfAttention` của Bài giảng 1, mục 8.

**Phần A1.**

1. Một Block = 12d² + 10d = 12 × 4096 + 640 = 49.792. Bốn Block = 199.168. tok\_emb 2048 × 64 = 131.072; pos\_emb 128 × 64 = 8.192; ln\_f 128. Tổng = **338.560**. Xấp xỉ 12 × 4 × 64² + 2048 × 64 = 196.608 + 131.072 = 327.680, thấp hơn 3,2%, vì d = 64 nhỏ nên phần 10d và pos\_emb chiếm tỉ lệ đáng kể.
2. hs = 64 / 4 = 16. q: (8, 4, 128, 16). `att`: (8, 4, 128, 128). `logits`: (8, 128, 2048). Mỗi lớp có 8 × 4 × 128 × 128 = 524.288 trọng số attention.
3. Được nhìn T(T + 1)/2 = 15 ô, bị che 25 − 15 = 10 ô.
4. ln 2048 = 7,6246. Init std 0,02 cho logits lệch chuẩn 0,02 × √64 = 0,16, nên loss kỳ vọng ≈ 7,6246 + 0,16²/2 = 7,6374. Loss 10,5 cao hơn mốc đoán mù gần 3 đơn vị: model đang "tự tin sai" ngay từ đầu. Nghi init quá lớn (quên `_init_weights`, Bài 7). Sửa init cho tới khi loss bước 0 về khoảng 7,6 rồi mới train.
5. Dòng 1: \[1, 0, 0\] → output \[2, 0\]. Dòng 2: softmax(\[0, 2\]) = \[0,1192; 0,8808; 0\] → 0,1192·\[2, 0\] + 0,8808·\[0, 2\] = \[0,2384; 1,7616\]. Dòng 3: e¹ = 2,7183 hai lần, e⁰ = 1, tổng 6,4366 → \[0,4223; 0,4223; 0,1554\] → \[0,8446 + 0,1554; 0,8446 + 0,1554\] = \[1; 1\].
6. Temperature 0,5: logits thành \[4, 2, 0, −2\] → \[0,8650; 0,1171; 0,0158; 0,0021\]. Thêm top-k = 2: chỉ giữ \[4, 2\] → \[0,8808; 0,1192; 0; 0\].
7. 6ND = 6 × 338.560 × 2 × 10⁷ = 4,06 × 10¹³ FLOPs. Ở 5 × 10¹² FLOPs/giây: khoảng 8,1 giây. Phần attention 12·L·T·d·D = 7,86 × 10¹² cộng thêm khoảng 19%, vì d nhỏ so với T; tổng khoảng 9,7 giây.

**Phần A2.**

(a) Không tying: thêm 131.072, tổng 469.632. Tying tiết kiệm 131.072 / 469.632 = 27,9%.

(b) Bảng (1 MiB = 1.048.576 byte):

| Phần | Phép tính | Byte | MiB |
| --- | --- | --- | --- |
| Trạng thái | 16 × 338.560 | 5.416.960 | 5,17 |
| Activation | 34 × 8 × 128 × 64 × 4 | 8.912.896 | 8,50 |
| Logits | 10 × 8 × 128 × 2048 | 20.971.520 | 20,00 |
| Attention T × T (không flash) | 5 × 8 × 4 × 128² × 4 | 10.485.760 | 10,00 |

Tổng 33,67 MiB khi dùng flash, 43,67 MiB khi không. Logits lớn nhất, vì V = 2048 lớn hơn nhiều so với 34·d·L / 10 = 870 của phần activation. Model nhỏ với từ vựng lớn thì logits luôn là phần tốn bộ nhớ nhất.

```python
# dap_an_a.py — kiểm Phần A bằng numpy
import math
import numpy as np

def sm(z):
    z = np.asarray(z, float); e = np.exp(z - z.max(-1, keepdims=True)); return e / e.sum(-1, keepdims=True)

V, T, L, h, d, B = 2048, 128, 4, 4, 64, 8
N = L * (12 * d * d + 10 * d) + V * d + T * d + 2 * d
print("A1.1 N =", N, " xap xi =", 12 * L * d * d + V * d)
print("A1.4 ln V =", round(math.log(V), 4))
S = np.array([[1, 0, 0], [0, 2, 0], [1, 1, 0]], float)
A = sm(np.where(np.tril(np.ones((3, 3))) == 1, S, -np.inf))
print("A1.5 att =", A.round(4).tolist(), " out =", (A @ np.array([[2, 0], [0, 2], [1, 1.]])).round(4).tolist())
z = np.array([2, 1, 0, -1.])
print("A1.6", sm(z / 0.5).round(4).tolist(), sm(z[:2] / 0.5).round(4).tolist())
print("A1.7 6ND =", 6 * N * 2e7, " giay =", round(6 * N * 2e7 / 5e12, 2))
MiB = 2 ** 20
print("A2 MiB:", [round(x / MiB, 2) for x in (16 * N, 34 * B * T * d * L, 10 * B * T * V, 5 * B * h * T * T * L)])
```

Kết quả (đã chạy, numpy 2.x):

```bash
A1.1 N = 338560  xap xi = 327680
A1.4 ln V = 7.6246
A1.5 att = [[1.0, 0.0, 0.0], [0.1192, 0.8808, 0.0], [0.4223, 0.4223, 0.1554]]  out = [[2.0, 0.0], [0.2384, 1.7616], [1.0, 1.0]]
A1.6 [0.865, 0.1171, 0.0158, 0.0021] [0.8808, 0.1192]
A1.7 6ND = 40627200000000.0  giay = 8.13
A2 MiB: [5.17, 8.5, 20.0, 10.0]
```

**Phần B1 — lời giải tham khảo.** Đúng lớp của `model.py`:

```python
class CausalSelfAttention(nn.Module):
    """Multi-head causal self-attention, gộp Q, K, V vào một phép nhân ma trận."""

    def __init__(self, cfg: GPTConfig):
        super().__init__()
        assert cfg.n_embd % cfg.n_head == 0, "n_embd phải chia hết cho n_head"
        self.n_head = cfg.n_head
        self.dropout = cfg.dropout
        self.qkv = nn.Linear(cfg.n_embd, 3 * cfg.n_embd, bias=False)
        self.proj = nn.Linear(cfg.n_embd, cfg.n_embd)
        self.attn_drop = nn.Dropout(cfg.dropout)
        self.resid_drop = nn.Dropout(cfg.dropout)
        mask = torch.tril(torch.ones(cfg.block_size, cfg.block_size, dtype=torch.bool))
        self.register_buffer("mask", mask, persistent=False)
        self.use_flash = True
        self.last_att = None

    def forward(self, x):
        B, T, C = x.shape
        hs = C // self.n_head
        q, k, v = self.qkv(x).split(C, dim=2)                 # mỗi cái (B, T, C)
        q = q.view(B, T, self.n_head, hs).transpose(1, 2)     # (B, nh, T, hs)
        k = k.view(B, T, self.n_head, hs).transpose(1, 2)
        v = v.view(B, T, self.n_head, hs).transpose(1, 2)
        if self.use_flash:
            y = F.scaled_dot_product_attention(
                q, k, v, dropout_p=self.dropout if self.training else 0.0, is_causal=True)
        else:
            att = (q @ k.transpose(-2, -1)) / math.sqrt(hs)    # (B, nh, T, T)
            att = att.masked_fill(~self.mask[:T, :T], float("-inf"))
            att = F.softmax(att, dim=-1)
            self.last_att = att.detach()
            att = self.attn_drop(att)
            y = att @ v                                         # (B, nh, T, hs)
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.resid_drop(self.proj(y))
```

Bốn chỗ người chấm nhìn đầu tiên: `bias=False` ở qkv (không thì nạp checkpoint báo thiếu khoá `qkv.bias`), dấu `~` trước mask, chia `math.sqrt(hs)` chứ không phải `sqrt(C)`, và `transpose(1, 2)` trước `view` khi ghép head. Cả bốn đều có dòng riêng trong bảng Lỗi thường gặp.

**Phần B2 — lời giải.**

```python
# exam_b2.py — Phần B2: attention numpy trên dữ liệu cố định (không dùng số ngẫu nhiên)
import numpy as np

def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)

def causal_attention(x, Wqkv, Wo, bo, n_head):
    B, T, d = x.shape
    hs = d // n_head
    q, k, v = np.split(x @ Wqkv, 3, axis=-1)
    q, k, v = (a.reshape(B, T, n_head, hs).transpose(0, 2, 1, 3) for a in (q, k, v))
    att = q @ k.transpose(0, 1, 3, 2) / np.sqrt(hs)
    att = np.where(np.tril(np.ones((T, T), dtype=bool)), att, -np.inf)
    att = softmax(att)
    y = (att @ v).transpose(0, 2, 1, 3).reshape(B, T, d)
    return y @ Wo + bo, att

B, T, d, n_head = 2, 4, 6, 2
x = np.sin(np.arange(B * T * d)).reshape(B, T, d)
Wqkv = 0.3 * np.cos(np.arange(d * 3 * d)).reshape(d, 3 * d)
Wo = 0.3 * np.sin(np.arange(d * d) + 1.0).reshape(d, d)
bo = np.full(d, 0.1)

y, att = causal_attention(x, Wqkv, Wo, bo, n_head)
print("y.shape:", y.shape, " att.shape:", att.shape)
print(f"y.sum() = {y.sum():.6f}")
print("y[0, 0] =", np.round(y[0, 0], 4).tolist())
print("att[0, 0, -1] =", np.round(att[0, 0, -1], 4).tolist())
x2 = x.copy(); x2[:, -1] = 0.0
y2, _ = causal_attention(x2, Wqkv, Wo, bo, n_head)
print("causal:", np.allclose(y[:, :-1], y2[:, :-1]))
```

Kết quả (đã chạy, numpy 2.x):

```bash
y.shape: (2, 4, 6)  att.shape: (2, 2, 4, 4)
y.sum() = 4.888357
y[0, 0] = [0.4819, 0.3105, -0.0545, -0.2774, -0.1533, 0.2036]
att[0, 0, -1] = [0.248, 0.256, 0.2539, 0.2421]
causal: True
```

Kiểm nhanh khi chấm: dòng `att[0, 0, -1]` cộng lại bằng 1; token đầu chỉ nhìn chính nó nên `att[0, 0, 0] = [1, 0, 0, 0]`. Nếu `y.sum()` lệch mà hai dòng này đúng, lỗi nằm ở bước ghép head hoặc nhân `Wo`.

**Phần C1 — đáp án mẫu.**

(a) Mỗi chiều của q và k có phương sai khoảng 1, nên q·k là tổng của hs tích, phương sai hs, độ lệch chuẩn √hs = 8 khi hs = 64. Điểm lớn cỡ ±16 làm softmax gần one-hot: gradient của mọi ô khác gần 0, model khó học. Chia √hs đưa độ lệch chuẩn về 1.

```python
# c1_scale.py — vì sao chia √hs
import numpy as np

rng = np.random.default_rng(0)
hs = 64
q = rng.standard_normal((100_000, hs))       # mỗi chiều trung bình 0, phương sai 1
k = rng.standard_normal((100_000, hs))
dot = (q * k).sum(axis=1)
print(f"do lech chuan q.k: {dot.std():.3f}, sau khi chia sqrt(hs) = 8: {(dot / 8).std():.3f}")

def softmax(z):
    e = np.exp(z - z.max()); return e / e.sum()
s = rng.standard_normal(8) * 8                # 8 điểm có độ lệch chuẩn 8, như q.k chưa chia
print(f"xac suat lon nhat: chua chia {softmax(s).max():.3f}, da chia {softmax(s / 8).max():.3f}")
```

Kết quả (đã chạy, numpy 2.x):

```bash
do lech chuan q.k: 7.999, sau khi chia sqrt(hs) = 8: 1.000
xac suat lon nhat: chua chia 0.986, da chia 0.339
```

(b) e^(−∞) = 0, nên ô tương lai biến mất khỏi cả tử lẫn mẫu softmax; mỗi dòng vẫn cộng lại bằng 1. Đặt 0 sau softmax thì mẫu số đã chứa điểm tương lai: dòng không còn cộng bằng 1 và output vẫn phụ thuộc token tương lai (Bài 4: đổi điểm tương lai từ 5 về 0 làm output nhảy từ \[0,1277; 0,1538\] lên \[0,7311; 0,8808\]). Đặt 0 **trước** softmax cũng sai, vì e⁰ = 1 vẫn chia xác suất cho tương lai.

(c) `att` có shape (B, nh, T, T). Phép `@` của PyTorch coi hai chiều đầu (B, nh) là chiều batch: mỗi cặp (b, head) nhân ma trận T × T riêng. Softmax lấy theo chiều cuối (các key của một query). Không phép nào cộng qua chiều B, nên câu này không đọc được câu khác. Riêng BatchNorm mới trộn qua batch, và vì vậy GPT dùng LayerNorm.

**Phần C2 — đáp án mẫu ngân hàng 12 câu.**

1. Chưa train thì xác suất gần đều 1/V, loss = −ln(1/V) = ln V. V = 8192: 9,0109. V = 60: 4,0943. Loss bước 0 lệch xa ln V là dấu hiệu init sai.
2. Perplexity = e^loss: số lựa chọn "ngang nhau" mà model còn phân vân mỗi bước. Loss 2,0 → e² = 7,39. Loss 4,0 → e⁴ = 54,6.
3. Tương đương một lớp. Tích W₁W₂…W₁₀ vẫn là một ma trận, và cộng các bias vẫn ra một bias; không có phi tuyến thì xếp chồng không tạo thêm khả năng biểu diễn.
4. Thêm hai số: m (trung bình trượt của gradient) và v (trung bình trượt của bình phương gradient). Cùng trọng số và gradient FP32 là 4 số × 4 byte = 16 byte/tham số. 13.884.672 × 16 = 222.154.752 byte ≈ 222 MB, chưa tính activation.
5. Warmup: lúc đầu m và v của Adam chưa ổn định, bước lớn dễ làm loss nổ, nên tăng lr dần. Cosine: cuối train giảm lr để "hạ cánh" vào đáy thay vì nhảy quanh nó. Bước 2100: ratio = 1900 / 3800 = 0,5, cos(π/2) = 0, lr = 1e-4 + 0,5 × 9e-4 = 5,5e-4.
6. Cả hai 16 bit. bf16 có 8 bit mũ như FP32 nên phạm vi rộng, không tràn, không cần loss scaling; fp16 có 5 bit mũ, lớn nhất 65.504, gradient nhỏ dễ thành 0 và số lớn dễ thành inf. Nhưng bf16 chỉ có 7 bit định trị: 1 + 2⁻⁸ làm tròn về 1,0, nên cập nhật nhỏ cộng vào trọng số bf16 sẽ mất. Vì vậy trọng số và trạng thái Adam giữ FP32.
7. BatchNorm chuẩn hoá mỗi đặc trưng qua các mẫu trong batch; LayerNorm chuẩn hoá qua các chiều của một token. LayerNorm không phụ thuộc batch, nên chạy giống hệt khi train và khi sinh từng token một (batch 1), và không làm token này phụ thuộc chuỗi khác.
8. Khi train, mỗi phần tử bị đặt về 0 với xác suất 0,1, phần còn lại nhân 1/(1 − 0,1) = 1,111 để kỳ vọng không đổi. Khi `model.eval()`, dropout không làm gì. Không nhân bù thì đầu ra lúc eval lớn hơn lúc train khoảng 11%, lệch với cái model đã học.
9. Đếm mọi cặp token liền kề trong dữ liệu, gộp cặp xuất hiện nhiều nhất thành token mới, thay mọi chỗ cặp đó xuất hiện, lặp lại cho tới khi đủ cỡ từ vựng. Tiếng Việt tốn token hơn vì tokenizer của các model lớn học chủ yếu từ văn bản tiếng Anh, ít cặp tiếng Việt được gộp, và chữ có dấu tốn nhiều byte UTF-8: "ệ" là 3 byte, "Việt" là 6 byte cho 4 ký tự.
10. One-hot của token i (vector 1 × V, chỉ ô i bằng 1) nhân ma trận W (V × d) cho đúng dòng i của W. `nn.Embedding` làm cùng phép đó bằng cách tra dòng, không nhân với V − 1 số 0.
11. Train loss tiếp tục giảm còn val loss ngừng giảm rồi tăng, khoảng cách giữa hai đường rộng dần. Ba cách chữa: thêm dữ liệu; tăng điều chuẩn (dropout, weight decay); dừng sớm và giữ checkpoint val tốt nhất (hoặc thu nhỏ model).
12. Chuẩn của g = √(3² + 4²) = 5 > 1, nên g được nhân 1/5 thành \[0,6; 0,8\]: giữ hướng, chỉ thu độ dài về 1. Clipping chỉ có tác dụng khi chuẩn vượt max\_norm, thường ở các bước đầu hoặc khi gặp một batch xấu; `clip_grad_norm_` trả về chuẩn trước khi clip, nên log giá trị này để biết nó kích hoạt bao nhiêu lần.

## Câu hỏi tự kiểm tra

Mười hai câu, từ dễ đến khó. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Các câu này hỏi lại những mảnh ghép của tuần từ góc khác, không lặp bài tập hay ngân hàng C2. Mọi con số đã kiểm lại bằng Python và NumPy. Nếu không nói khác, cấu hình là Lab 5: V = 8192, T = 256, L = 6, h = 6, d = 384, N = 13.884.672; log là log tự nhiên.

### Câu 1. Với T = 256, causal mask cho phép bao nhiêu ô trong ma trận attention T × T? Trung bình mỗi query nhìn bao nhiêu key, và output của query ở vị trí 1 bằng gì?

**Đáp án mẫu.** Ô được nhìn là đường chéo và phần bên dưới: 1 + 2 + … + 256 = 256 × 257 / 2 = 32.896 trên 65.536 ô, tức 50,2%. Trung bình mỗi query nhìn (256 + 1) / 2 = 128,5 key: token cuối nhìn 256 key, token đầu chỉ nhìn chính nó. Ở vị trí 1, softmax chỉ còn một ô nên trọng số là 1, và output của mỗi head đúng bằng v₁ của chính token đó. Vì vậy dự đoán đầu tiên của mỗi chuỗi chỉ dựa trên một token, giống bigram, và loss ở vài vị trí đầu thường cao hơn ở cuối chuỗi.

### Câu 2. LayerNorm (γ = 1, β = 0, ε = 1e-5) biến vector \[5, 5, 5, 5\] thành gì? ε để làm gì, và model Lab 5 có bao nhiêu tham số LayerNorm?

**Đáp án mẫu.** Trung bình 5, phương sai 0, nên x − μ = \[0, 0, 0, 0\] và kết quả là \[0, 0, 0, 0\]. Không có ε thì phép chia là 0/0 và ra NaN; ε = 1e-5 dưới dấu căn giữ mẫu số khác 0. Sau LayerNorm, vector hằng chỉ còn lại β; γ và β (mỗi thứ d số) cho model tự chọn lại độ lớn và độ dịch của từng chiều. Mỗi Block có 2 LayerNorm, cộng thêm `ln_f`: 2 × 6 + 1 = 13 LayerNorm × 2 × 384 = 9.984 tham số, chỉ 0,07% của 13.884.672.

### Câu 3. d = 384, B = 1, T = 256. So 6 head 64 chiều với 1 head 384 chiều về số phép nhân-cộng khi tính QKᵀ và số ô attention phải lưu mỗi lớp. Vậy multi-head được gì?

**Đáp án mẫu.** QKᵀ của 6 head tốn 6 × 256 × 256 × 64 = 25.165.824 phép nhân-cộng, của 1 head là 256 × 256 × 384 = 25.165.824: bằng nhau. Số ô attention thì gấp h lần: 6 × 65.536 = 393.216 so với 65.536; đây là bộ nhớ activation, không phải tham số. Cái được là mỗi head có một phân phối softmax riêng. Một head muốn lấy cả v\_a = \[1, 0\] và v\_b = \[0, 1\] phải chia 0,5/0,5 và ra \[0,5; 0,5\], không còn biết phần nào từ đâu. Hai head, mỗi head đặt trọng số 1 vào một token, giữ nguyên cả hai thông tin rồi ghép lại qua `proj`.

### Câu 4. FFN trong Block làm việc trên từng token hay trộn các token với nhau? Nó chiếm bao nhiêu phần trăm tham số một Block? Llama dùng SwiGLU với ba ma trận; chiều ẩn bằng bao nhiêu thì số tham số bằng FFN 4d hai ma trận?

**Đáp án mẫu.** FFN làm trên từng token riêng: cùng một MLP áp lên mọi vị trí, token này không thấy token kia; trộn thông tin giữa các token là việc của attention. FFN có 8d² + 5d = 1.181.568 tham số trên 1.773.312 của một Block, tức 66,6%. SwiGLU có ba ma trận d × m (không bias), FFN cũ có 2 × d × 4d = 8d². Đặt 3dm = 8d² được m = 8d/3 = (2/3) × 4d; với d = 384 là m = 1024, và 3 × 384 × 1024 = 1.179.648 = 2 × 384 × 1536. Bài báo LLaMA (2023) ghi đúng chiều 2/3 · 4d này.

### Câu 5. Giữ V và T, so tổng tham số khi gấp đôi d (384 → 768) với khi gấp đôi L (6 → 12). Vì sao hai kết quả khác nhau?

**Đáp án mẫu.** Phần thân là L(12d² + 10d) = 10.639.872 ở Lab 5. Gấp đôi d: 6 × (12 × 768² + 10 × 768) = 42.513.408, gấp 3,996 lần; tổng thành 49.003.008. Gấp đôi L: phần thân 21.279.744, đúng 2 lần; tổng thành 24.524.544. Các ma trận trong Block là d × d hoặc d × 4d nên tham số tăng theo d², còn số Block chỉ nhân tuyến tính. Embedding V·d gấp đôi khi d gấp đôi (3.145.728 → 6.291.456) nhưng không đổi khi tăng L.

### Câu 6. Weight tying tiết kiệm V·d tham số. Tính tỉ lệ đó trong GPT-2 small (L = 12, d = 768) và GPT-2 XL (L = 48, d = 1600), cùng V = 50.257, T = 1024, qkv có bias. Vì sao tying quan trọng với model nhỏ hơn?

**Đáp án mẫu.** Small: 50.257 × 768 = 38.597.376 trên tổng 124.439.808, tức 31,0%; bỏ tying thì tổng lên 163.037.184. XL: 50.257 × 1600 = 80.411.200 trên 1.557.611.200, chỉ 5,2%. Lab 5 nằm giữa, 22,7%. Embedding tăng theo d, còn phần thân tăng theo L·d², nên model càng lớn thì embedding càng nhỏ về tỉ lệ và tying tiết kiệm càng ít. Bảng 2 bài báo GPT-2 ghi 117M và 1542M; đếm lại theo cấu hình công khai ra hai số ở trên.

### Câu 7. Loss bước 0 là khoảng 9,0 đúng như kỳ vọng, nhưng chỉ sau 200 bước cả train lẫn val đã xuống 0,5. Vì sao con số "đẹp" này là dấu hiệu lỗi? Nêu hai lỗi có thể và cách kiểm.

**Đáp án mẫu.** Loại đầu khớp: ln 8192 = 9,01. Nhưng loss 0,5 là perplexity e^0,5 ≈ 1,65: model gần như đoán chắc từng token kế tiếp của Wikipedia, việc mà model 14 triệu tham số sau vài phút không thể làm nếu đáp án không lọt vào đầu vào. Lỗi 1: y không lệch một vị trí so với x (y = x), model chỉ cần học chép token đang thấy. Lỗi 2: mask sai hoặc bị quên, vị trí t nhìn thấy x\_(t+1), mà x\_(t+1) chính là y\_t. Val cũng thấp vì lỗi nằm trong code, không phải trong dữ liệu. Kiểm bằng cách in `x[0, :8]` và `y[0, :8]` (y phải là x dịch trái một ô) và sinh thử văn bản: model rò rỉ sinh ra rác, vì lúc sinh không có token tương lai để nhìn.

### Câu 8. Đọc ba đồ thị loss: (a) val thấp hơn train khoảng 0,05 suốt 1000 bước đầu, với đường train là loss từng batch lúc train; (b) train và val cùng dừng ở 5,8 từ bước 1500 tới 4000, cách nhau 0,02; (c) loss đang giảm đều thì nhảy từ 4,6 lên 7,5 ở một bước rồi giảm dần lại.

**Đáp án mẫu.** (a) Không phải lỗi: lúc train, dropout 0,1 đang tắt ngẫu nhiên 10% đơn vị nên model kém hơn một chút, còn val đo với `model.eval()`; so công bằng thì dùng số train của `estimate_loss()`. (b) Underfit hoặc học bị tắc: hai đường sát nhau mà còn cao, perplexity e^5,8 ≈ 330; kiểm lr thật sự đang dùng (warmup và cosine có đúng không), rồi mới tăng lr hoặc cỡ model. (c) Loss spike: một batch xấu hoặc lr quá lớn đẩy trọng số ra xa; clipping đã giúp model hồi lại. Nếu spike lặp lại thì giảm max\_lr hoặc kéo dài warmup; nếu loss thành NaN thì nạp lại checkpoint gần nhất.

### Câu 9. Top-p (nucleus sampling): xác suất 5 token đã sắp giảm dần là \[0,5; 0,2; 0,15; 0,1; 0,05\], p = 0,8. Giữ những token nào, xác suất sau khi chuẩn hoá lại là bao nhiêu? Với \[0,9; 0,04; 0,03; 0,02; 0,01\] thì sao? Top-p khác top-k ở đâu?

**Đáp án mẫu.** Cộng dồn 0,5; 0,7; 0,85: dừng ở token thứ 3, vì đây là lần đầu tổng ≥ 0,8. Chuẩn hoá chia cho 0,85: \[0,5882; 0,2353; 0,1765\]. Với phân phối nhọn, riêng token đầu đã 0,9 ≥ 0,8 nên chỉ giữ 1 token, giống greedy. Top-k luôn giữ đúng k token, bất kể model chắc hay phân vân; top-p tự co giãn: model chắc thì giữ ít, phân vân thì giữ nhiều. Hàm `generate` của lab chỉ có top-k; nhiều API LLM có thêm tham số `top_p`.

### Câu 10. Model chỉ có một lớp attention và bỏ `pos_emb`. So output ở vị trí 3 của chuỗi "A B C" và "B A C". Thêm lớp thứ hai thì sao? Từ đó, vì sao vẫn cần mã hoá vị trí?

**Đáp án mẫu.** Ở một lớp, query của C giống nhau ở hai chuỗi, tập key và value {A, B, C} cũng giống nhau, chỉ khác thứ tự; softmax và tổng có trọng số không quan tâm thứ tự, nên output giống hệt. Chạy thử bằng NumPy với trọng số ngẫu nhiên (d = 8): chênh lệch lớn nhất là 0,0 khi không có `pos_emb`, và 2,99 khi có. Với hai lớp, chênh lệch là 1,21 dù không có `pos_emb`: ở lớp 1, A đứng đầu chỉ thấy chính nó, còn A đứng thứ hai thấy cả B, nên biểu diễn của A đã khác. Causal mask vì thế lộ ra một ít thông tin vị trí, nhưng đó là tín hiệu gián tiếp và yếu. Vì vậy GPT-2 dùng position embedding học được, còn LLaMA thay bằng RoPE.

### Câu 11. Mục 2.3 bài báo GPT-2 công bố ba thay đổi: đưa LayerNorm lên đầu vào mỗi sub-block, thêm một LayerNorm sau Block cuối, và nhân trọng số các lớp residual với 1/√N lúc init (N là số lớp residual). Ba thay đổi ứng với chỗ nào trong `model.py`? Với Lab 5, std của `proj` là bao nhiêu, và vì sao chia cho √N?

**Đáp án mẫu.** Lần lượt là pre-norm x + Attn(ln1(x)), `ln_f` trước `lm_head`, và std = 0,02/√(2L) cho `attn.proj` và `ffn.proj`. Lab 5 có 2L = 12 lớp ghi vào residual, nên std = 0,02/√12 = 0,00577; GPT-2 small có 24 lớp, std = 0,00408. Giả sử x ban đầu có phương sai 1 và mỗi lớp cộng vào một lượng độc lập cũng có phương sai 1: sau 12 lần cộng, phương sai là 1 + 12 = 13. Thu std đi √12 lần thì mỗi lớp chỉ cộng phương sai 1/12, tổng là 1 + 12 × 1/12 = 2. Nhờ vậy độ lớn của residual stream lúc init gần như không phụ thuộc độ sâu.

### Câu 12. KV cache: hàm `generate` của bạn tính lại cả chuỗi mỗi khi sinh một token. (a) Sinh 256 token từ một token đầu, tổng số lượt "một token đi qua model" khi không có và có cache? (b) Cache của Lab 5 ở bf16 cho 256 token tốn bao nhiêu? Của GPT-2 small với 1024 token ở fp16? (c) Dùng GQA với 2 cặp K, V thay vì 6 thì cache Lab 5 còn bao nhiêu?

**Đáp án mẫu.** (a) Không cache: 1 + 2 + … + 256 = 32.896 lượt; có cache: 256 lượt, ít hơn 128,5 lần, vì K, V của token cũ không đổi nhờ causal mask. (b) Mỗi token, mỗi lớp lưu K và V, mỗi thứ d số: 2 × 6 × 384 × 2 byte = 9.216 byte; 256 token là 2.359.296 byte = 2,25 MiB. GPT-2 small: 2 × 12 × 768 × 1024 × 2 = 37.748.736 byte = 36 MiB cho một chuỗi. (c) Cache tỉ lệ với số head K, V: 6 → 2 giảm 3 lần, còn 0,75 MiB. Đây là lý do các model mở như Llama, Qwen dùng GQA (`num_key_value_heads`); các lab thương mại không công bố cách làm của Claude, Gemini, GPT-5.x.

### Nguồn đọc thêm

- [Karpathy, Let's build GPT: from scratch, in code, spelled out](https://www.youtube.com/watch?v=kCc8FmEb1nY): video 2023 dựng từng mảnh self-attention, multi-head, FFN, residual, LayerNorm từ bigram đi lên (Câu 1–4, 10).
- [karpathy/nanoGPT trên GitHub](https://github.com/karpathy/nanoGPT): `model.py` và `train.py` mỗi file khoảng 300 dòng, nạp được trọng số GPT-2; README ghi tái lập GPT-2 124M trên OpenWebText mất khoảng 4 ngày với 8 card A100 40GB. Repo nay đã chuyển sang nanochat (Câu 6, 11, 12).
- [Vaswani và cộng sự, Attention Is All You Need](https://arxiv.org/abs/1706.03762): bài báo Transformer gốc (2017); đọc mục 3.2 về attention và multi-head, 3.5 về mã hoá vị trí (Câu 1, 3, 10).
- [Radford và cộng sự, Language Models are Unsupervised Multitask Learners](https://cdn.openai.com/better-language-models/language_models_are_unsupervised_multitask_learners.pdf): bài báo GPT-2 (2019); mục 2.3 nêu các thay đổi kiến trúc, Bảng 2 nêu bốn cỡ model (Câu 6, 11).
- [Jay Alammar, The Illustrated Transformer](https://jalammar.github.io/illustrated-transformer/): hình minh hoạ self-attention dạng ma trận, "The Beast With Many Heads", positional encoding và "The Residuals" (Câu 2, 3, 10).
- [Touvron và cộng sự, LLaMA: Open and Efficient Foundation Language Models](https://arxiv.org/abs/2302.13971): mục 2.2 mô tả pre-norm với RMSNorm, SwiGLU chiều 2/3 · 4d và RoPE (Câu 4, 10).
