# Tuần 6 — PyTorch, MLP và cổng 1

## Tổng quan tuần 6

Tuần này khép lại Phần 0. Bạn chuyển từ numpy sang PyTorch, train mạng nơ-ron đầu tiên trên dữ liệu thật (MNIST), rồi làm bài kiểm tra cổng 1. Mọi thứ sau này (Transformer, GPT nhỏ, fine-tune LoRA) đều viết bằng PyTorch với đúng vòng lặp train học tuần này.

### Mục tiêu đo được

Cuối tuần, bạn phải làm được các việc sau mà không nhìn tài liệu:

- Viết đoạn code chọn thiết bị tự động `cuda` → `mps` → `cpu` và đưa model, dữ liệu lên đúng thiết bị.
- Viết vòng lặp train chuẩn 5 dòng (`zero_grad`, forward, loss, `backward`, `step`) và giải thích từng dòng.
- Tự dẫn công thức `dlogits = probs − onehot` cho softmax + cross-entropy, và viết backward dạng ma trận cho mạng 2 lớp bằng numpy.
- MLP numpy (Lab 2a) đạt **≥ 95%** test MNIST; MLP PyTorch (Lab 2b) đạt **≥ 97%** test MNIST.
- Vẽ đồ thị loss train/val và chỉ ra epoch bắt đầu overfitting.
- Tính nhanh bộ nhớ của model 1B, 7B, 70B ở bf16, 4-bit và khi train với AdamW (16 byte/tham số).
- Qua bài kiểm tra cuối Phần 0: gradient tính tay, numpy và PyTorch khớp nhau, sai lệch < 1e-6.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này để |
| --- | --- | --- |
| numpy: broadcasting, `@`, `axis` | Tuần 1 | Viết MLP bằng numpy |
| Nhân ma trận, shape, chuyển vị | Tuần 2 | Forward/backward dạng ma trận |
| Đạo hàm, chain rule, đồ thị tính toán, autograd tự viết | Tuần 3 | Hiểu `loss.backward()` làm gì |
| Softmax, cross-entropy, log-likelihood | Tuần 4 | Hàm loss phân loại 10 lớp |
| Gradient descent, learning rate, train/val/test, overfitting | Tuần 5 (Lab 1) | Vòng lặp train, chọn epoch |

Nếu chưa chắc chain rule, đọc lại phần backprop của tuần 3 trước buổi 2.

### Bản đồ khái niệm

| Khái niệm tuần này | Xuất hiện lại ở đâu |
| --- | --- |
| Tensor, dtype, device | Mọi lab từ tuần 7; tuần CUDA (bộ nhớ GPU, bandwidth) |
| bf16 / fp16 / 4-bit | Train GPT nhỏ bằng mixed precision; chạy LLM local bằng Ollama, llama.cpp, MLX; QLoRA |
| Autograd | Mọi model; hiểu vì sao cần `torch.no_grad()` khi sinh văn bản |
| `nn.Module`, `nn.Linear` | Khối attention (Q, K, V là 3 lớp Linear), khối MLP trong Transformer |
| Dataset / DataLoader | Nạp token cho GPT nhỏ, dữ liệu fine-tune |
| Vòng lặp train 5 dòng | Pre-training, SFT, LoRA — cùng một khung |
| MLP + GELU | Khối feed-forward trong mỗi lớp Transformer (GPT-2 dùng GELU) |
| `dlogits = probs − onehot` | Loss dự đoán token kế tiếp của mọi LLM |
| Ngân sách bộ nhớ | Chọn model vừa RTX 5060 8 GB / MacBook M3; ZeRO, FSDP ở các lab lớn |

### Lịch 4 buổi

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | PyTorch cơ bản: Tensors, Datasets & DataLoaders, Build the Neural Network, Autograd, Optimization. Chạy trên Mac (MPS) | [Learn the Basics](https://docs.pytorch.org/tutorials/beginner/basics/intro.html) + Bài giảng 1 | Notebook chạy hết 5 mục trên `mps`; file `device.py` | 3 |
| 2 | Lab 2a: MLP 2 lớp MNIST bằng numpy (forward, backward, cập nhật) | Bài giảng 2 + Hướng dẫn lab | `mlp_numpy.py`, test ≥ 95%, gradient check pass | 3 |
| 3 | Lab 2b: viết lại bằng PyTorch; vẽ loss train/val; chỉ điểm overfitting | Hướng dẫn lab | `mlp_torch.py`, test ≥ 97%, `loss_curve.png`, README | 3 |
| 4 | Bài kiểm tra cuối Phần 0 (2 giờ) + 1 giờ ôn câu hỏi tuần 1–5 | Đề mẫu ở mục Bài tập | Bài làm tay + `gate1.py` | 3 |

Máy dùng: buổi 1–3 chạy được trên **MacBook Air M3** (`mps`) hoặc **PC RTX 5060** (`cuda`). MNIST nhỏ, nên CPU cũng đủ. Buổi 4 chỉ cần CPU.

### Cổng 1 đạt khi

1. Bài kiểm tra cuối Phần 0 đạt (≥ 70/100 và phần so khớp PyTorch đạt).
2. Lab 1 (tuần 5) và Lab 2 (tuần này) đã commit lên Git, mỗi lab có README ghi cách chạy và số đo.
3. Trả lời đúng ≥ 4/5 câu hỏi ngẫu nhiên lấy từ phần “Câu hỏi tự kiểm tra” của tuần 1–5.

Không đạt thì dành thêm một tuần ôn phần yếu rồi thi lại với đề mới (đổi số). Đừng bỏ qua cổng: Phần 1 (Transformer) giả định bạn viết backward dạng ma trận không cần nhìn.

## Bài giảng 1 — PyTorch từ tensor đến vòng lặp train

Nguồn chính đi kèm: [PyTorch — Learn the Basics](https://docs.pytorch.org/tutorials/beginner/basics/intro.html). Bài giảng này giải thích *vì sao* từng phần tồn tại; tutorial cho thêm ví dụ code.

Cài đặt (cả hai máy):

```bash
# PC RTX 5060 (Ubuntu 24.04 / WSL2): wheel PyPI mặc định đã kèm CUDA 13.0, có kernel sm_120
pip install "torch>=2.11" torchvision matplotlib
# MacBook Air M3: cùng lệnh, wheel macOS có sẵn backend mps
pip install "torch>=2.11" torchvision matplotlib
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.backends.mps.is_available())"
# Kỳ vọng: PC in True ở cột cuda; Mac in True ở cột mps
```

### 1. Tensor — ndarray biết chạy GPU và biết đạo hàm

**Vì sao cần.** numpy chỉ chạy CPU và không tự tính gradient. Train LLM cần cả hai: nhân ma trận khổng lồ trên GPU, và gradient cho hàng tỷ tham số.

**Trực giác.** Tensor giống ndarray: một khối số có `shape` và `dtype`. Khác biệt là nó mang thêm hai “nhãn”: `device` (nằm ở CPU hay GPU) và `requires_grad` (có cần ghi lại phép tính để đạo hàm không).

|  | `numpy.ndarray` | `torch.Tensor` |
| --- | --- | --- |
| dtype mặc định khi tạo từ số thực | float64 | float32 |
| Chạy GPU | Không | Có (`cuda`, `mps`) |
| Tự tính gradient | Không | Có (`requires_grad=True`) |
| Tham số trục | `axis=` | `dim=` (cũng nhận `axis=`) |
| bfloat16 | Không có sẵn | Có |

**Ví dụ số.** x = \[\[0, 1, 2\], \[3, 4, 5\]\] có shape (2, 3). Tổng theo `dim=1` (theo hàng): 0+1+2 = 3 và 3+4+5 = 12. Tích x × xᵀ có shape (2, 2): ô (0,0) = 0²+1²+2² = 5; ô (0,1) = 0×3+1×4+2×5 = 14; ô (1,1) = 9+16+25 = 50.

```python
import numpy as np, torch

a = np.array([[1., 2.], [3., 4.]])
t_share = torch.from_numpy(a)   # DÙNG CHUNG bộ nhớ với a
t_copy = torch.tensor(a)        # SAO CHÉP sang vùng nhớ mới
a[0, 0] = 100.
print(t_share[0, 0].item(), t_copy[0, 0].item())   # 100.0 1.0
print(t_share.dtype, torch.ones(2).dtype)          # torch.float64 torch.float32

x = torch.arange(6).reshape(2, 3)
print(x.shape, x.sum(dim=1).tolist())   # torch.Size([2, 3]) [3, 12]
print((x @ x.T).tolist())               # [[5, 14], [14, 50]]
print(x.numpy().dtype)                  # int64 — quay về numpy (chỉ khi tensor ở CPU)
```

**Liên hệ LLM.** Trọng số của một model như Llama hay Qwen lưu dưới dạng tập tensor có tên (`model.layers.0.self_attn.q_proj.weight`…). File `.safetensors` bạn tải về ở các tuần sau chính là dict tên → tensor.

### 2. dtype — float32, float16, bfloat16

**Vì sao cần.** Mỗi tham số float32 tốn 4 byte. Model 7B ở float32 cần 28 GB chỉ để chứa trọng số — không vừa RTX 5060 8 GB. Dùng 16 bit thì giảm một nửa bộ nhớ và bandwidth.

**Trực giác.** Số thực dấu phẩy động giống cách viết khoa học 6,02 × 10²³. Phần *mũ* (exponent) quyết định **phạm vi** (số to/nhỏ cỡ nào). Phần *định trị* (mantissa) quyết định **độ mịn** (bao nhiêu chữ số có nghĩa). Khi chỉ có 16 bit, phải chọn: dành bit cho phạm vi hay cho độ mịn.

```latex
x = (-1)^{s} \cdot 2^{\,e - \text{bias}} \cdot (1.m)_2
```

| dtype | Bit dấu / mũ / định trị | Byte | Số lớn nhất | Khoảng cách kề 1,0 (eps) |
| --- | --- | --- | --- | --- |
| float32 | 1 / 8 / 23 | 4 | ≈ 3,4 × 10³⁸ | 2⁻²³ ≈ 1,2 × 10⁻⁷ |
| float16 | 1 / 5 / 10 | 2 | 65.504 | 2⁻¹⁰ ≈ 0,00098 |
| bfloat16 | 1 / 8 / 7 | 2 | ≈ 3,4 × 10³⁸ | 2⁻⁷ = 0,0078 |

**Ví dụ số tính tay.**

1. Số 1,001 ở bf16: gần 1,0 các số bf16 cách nhau 0,0078. Số bf16 gần nhất là 1,0 (cách 0,001) chứ không phải 1,0078. Vậy 1,001 → **1,0**. Ở fp16, khoảng cách là 0,00098, nên 1,001 → 1 + 0,00098 = **1,0009765625**.
2. Số 70.000 ở fp16: vượt 65.504 → **inf** (tràn). Ở bf16: số nằm trong \[2¹⁶, 2¹⁷) = \[65.536, 131.072), bước là 2¹⁶ × 2⁻⁷ = 512. 70.000 = 65.536 + 8,72 × 512 → làm tròn thành 65.536 + 9 × 512 = **70.144**.
3. Số 1e-8 ở fp16: nhỏ hơn số dương nhỏ nhất của fp16 (≈ 6 × 10⁻⁸) → **0** (mất hẳn). Ở bf16: giữ được ≈ 1,0012 × 10⁻⁸.

```python
import torch
x = torch.tensor([1.001, 70000.0, 1e-8])     # float32
print(x.to(torch.float16).tolist())    # [1.0009765625, inf, 0.0]
print(x.to(torch.bfloat16).tolist())   # [1.0, 70144.0, 1.0011717677116394e-08]
for dt in [torch.float32, torch.float16, torch.bfloat16]:
    fi = torch.finfo(dt)
    print(dt, fi.max, fi.eps)
# torch.float32 3.4028234663852886e+38 1.1920928955078125e-07
# torch.float16 65504.0 0.0009765625
# torch.bfloat16 3.3895313892515355e+38 0.0078125
```

**Vì sao bf16 phổ biến cho LLM.** Gradient và activation của LLM trải rất rộng: có giá trị cỡ 10⁻⁸, có giá trị vài nghìn. fp16 hay tràn (inf) hoặc mất số nhỏ (về 0), nên phải dùng thủ thuật *loss scaling*. bf16 có cùng 8 bit mũ với fp32, nên cùng phạm vi, không cần loss scaling. Độ mịn kém (chỉ \~2–3 chữ số thập phân) thì bù bằng cách cộng dồn trong fp32 và giữ bản sao trọng số fp32 khi train (mixed precision). Google TPU, GPU NVIDIA từ Ampere (gồm RTX 5060) và Apple Silicon đều hỗ trợ bf16.

**Liên hệ LLM.** Phần lớn trọng số model mở (Llama, Qwen, Gemma) phát hành ở bf16. Khi chạy local, người ta nén tiếp xuống 8-bit hay 4-bit (quantization) — bạn sẽ làm điều này với llama.cpp và MLX ở chặng sau.

### 3. device — code tự chọn cuda / mps / cpu

**Vì sao cần.** Cùng một file code phải chạy được trên PC (CUDA), Mac (MPS) và máy không có GPU. Mọi tensor tham gia một phép tính phải nằm cùng một device.

**Trực giác.** CPU và GPU như hai xưởng ở hai thành phố. Muốn GPU làm việc, phải chở nguyên liệu (tensor) sang bằng `.to(device)`. Trên PC, “con đường” là PCIe 3.0 x8, chỉ khoảng 8 GB/s. Trên M3, CPU và GPU dùng chung bộ nhớ hợp nhất, nhưng vẫn phải gọi `.to("mps")` để PyTorch biết dùng GPU.

**Ví dụ số.** Toàn bộ ảnh train MNIST ở float32: 60.000 × 784 × 4 byte = 188,16 MB. Qua PCIe \~8 GB/s mất cỡ 0,188 / 8 ≈ 0,024 giây. Một batch 64 ảnh = 64 × 784 × 4 = 200.704 byte. Copy từng batch nhỏ nhiều lần có chi phí cố định mỗi lần, nên với dữ liệu nhỏ như MNIST, đưa cả tập lên GPU một lần thường nhanh hơn (ước tính, chưa đo).

```python
# device.py — dùng lại cho mọi lab
import torch

def get_device() -> torch.device:
    if torch.cuda.is_available():            # PC RTX 5060
        return torch.device("cuda")
    if torch.backends.mps.is_available():    # MacBook M3 (macOS 14+)
        return torch.device("mps")
    return torch.device("cpu")

if __name__ == "__main__":
    device = get_device()
    a = torch.randn(1000, 1000, device=device)   # tạo thẳng trên device
    b = torch.randn(1000, 1000).to(device)       # tạo ở CPU rồi chuyển
    c = a @ b
    print(device, c.device, c.shape)
    # PC: cuda cuda:0 torch.Size([1000, 1000])
    # Mac: mps mps:0 torch.Size([1000, 1000])
```

Tutorial chính thức dùng cách viết ngắn hơn, tương đương: `device = torch.accelerator.current_accelerator().type if torch.accelerator.is_available() else "cpu"`.

**Liên hệ LLM.** Khi model không vừa một GPU, người ta chia các lớp ra nhiều device (`cuda:0`, `cuda:1`…). Ollama và llama.cpp cũng làm việc tương tự: đặt một số lớp lên GPU, phần còn lại ở CPU.

### 4. Autograd — `backward()` làm thay chain rule

**Vì sao cần.** Tuần 3 bạn tự viết autograd cho vài phép tính. Model thật có hàng triệu phép tính; PyTorch ghi lại chúng thành đồ thị và tự áp dụng chain rule ngược từ loss.

**Trực giác.** Mỗi tensor có `requires_grad=True` giống có một “cái camera” ghi lại mọi phép tính dùng nó. Gọi `loss.backward()` là tua ngược băng ghi, nhân đạo hàm cục bộ từng bước, rồi **cộng** kết quả vào `.grad`.

```mermaid
flowchart LR
    w[w = 2] --> m["mul: w·x = 6"]
    x[x = 3] --> m
    m --> a["add: + b = 7"]
    b[b = 1] --> a
    a --> s["sub: y − t = −3"]
    t[t = 10] --> s
    s --> q["square: L = 9"]
```

**Ví dụ số tính tay.** y = w·x + b, L = (y − t)² với w = 2, x = 3, b = 1, t = 10.

1. Forward: y = 2×3 + 1 = 7; L = (7 − 10)² = 9.
2. dL/dy = 2(y − t) = 2×(−3) = −6.
3. dL/dw = dL/dy × dy/dw = −6 × x = −18.
4. dL/db = dL/dy × 1 = −6.

```latex
\frac{\partial L}{\partial w} = 2(wx + b - t)\,x, \qquad \frac{\partial L}{\partial b} = 2(wx + b - t)
```

```python
import torch
w = torch.tensor(2.0, requires_grad=True)
b = torch.tensor(1.0, requires_grad=True)
x, t = torch.tensor(3.0), torch.tensor(10.0)

L = (w * x + b - t) ** 2
L.backward()
print(L.item(), w.grad.item(), b.grad.item())   # 9.0 -18.0 -6.0

# backward lần hai KHÔNG xóa grad cũ — nó CỘNG DỒN
L = (w * x + b - t) ** 2
L.backward()
print(w.grad.item())                             # -36.0  (= -18 + -18)
w.grad.zero_(); b.grad.zero_()                   # phải xóa tay (optimizer.zero_grad() làm việc này)
```

Cộng dồn là cố ý: nó cho phép *gradient accumulation* — chạy 4 batch nhỏ rồi mới `step()` một lần, giả lập batch lớn gấp 4 khi GPU thiếu bộ nhớ.

**Liên hệ LLM.** Khi fine-tune model trên RTX 5060 8 GB, bạn sẽ dùng batch 1–2 và gradient accumulation 8–16 bước. Khi *sinh văn bản*, không cần gradient nên tắt autograd để đỡ tốn bộ nhớ (mục 8).

### 5. `nn.Module` và `nn.Linear`

**Vì sao cần.** Model có nhiều tham số. `nn.Module` gom chúng lại để một lệnh làm được mọi việc: liệt kê (`parameters()`), chuyển device (`.to()`), lưu (`state_dict()`), bật tắt chế độ train/eval.

**Trực giác.** `nn.Module` là một hộp Lego. Bên trong có tham số (`nn.Parameter`) và các hộp con. Bạn chỉ viết `__init__` (khai báo các mảnh) và `forward` (cách lắp). Backward tự có nhờ autograd.

`nn.Linear(in_features, out_features)` tính y = x·Wᵀ + b. **Chú ý:** `weight` có shape **(out, in)**, ngược với cách viết x @ W của bài numpy (W shape (in, out)).

```latex
y = x W^{\top} + b, \quad x \in \mathbb{R}^{B \times d_{in}},\; W \in \mathbb{R}^{d_{out} \times d_{in}},\; b \in \mathbb{R}^{d_{out}}
```

**Ví dụ số tính tay.**

1. Linear(2, 3) với x = \[1, 2\], W = \[\[1, 0\], \[0, 1\], \[1, 1\]\], b = \[0, 0, 1\]. Mỗi hàng của W cho một đầu ra: 1×1+2×0+0 = 1; 1×0+2×1+0 = 2; 1×1+2×1+1 = 4. Kết quả y = \[1, 2, 4\].
2. Số tham số của Linear(784, 128): 784×128 + 128 = 100.352 + 128 = **100.480**. Thêm Linear(128, 10): 1.280 + 10 = 1.290. Tổng MLP 784→128→10 = **101.770** tham số.

```python
import torch
from torch import nn

lin = nn.Linear(2, 3)
print(lin.weight.shape, lin.bias.shape)          # torch.Size([3, 2]) torch.Size([3])
with torch.no_grad():                            # gán tay trọng số, không ghi vào đồ thị
    lin.weight.copy_(torch.tensor([[1., 0.], [0., 1.], [1., 1.]]))
    lin.bias.copy_(torch.tensor([0., 0., 1.]))
print(lin(torch.tensor([[1., 2.]])).tolist())    # [[1.0, 2.0, 4.0]]

class MLP(nn.Module):
    def __init__(self, d_in=784, d_hidden=128, d_out=10):
        super().__init__()
        self.fc1 = nn.Linear(d_in, d_hidden)
        self.act = nn.ReLU()
        self.fc2 = nn.Linear(d_hidden, d_out)

    def forward(self, x):                        # x: (B, 784)
        return self.fc2(self.act(self.fc1(x)))   # logits: (B, 10)

model = MLP()
print(sum(p.numel() for p in model.parameters()))          # 101770
print([(n, tuple(p.shape)) for n, p in model.named_parameters()])
# [('fc1.weight', (128, 784)), ('fc1.bias', (128,)), ('fc2.weight', (10, 128)), ('fc2.bias', (10,))]
print(model(torch.zeros(5, 784)).shape)                    # torch.Size([5, 10])
```

**Liên hệ LLM.** Một lớp Transformer gồm vài `nn.Linear`: Q, K, V, O trong attention và 2–3 lớp trong khối MLP. Hơn 90% tham số của LLM nằm trong các ma trận Linear này. LoRA (chặng sau) chèn ma trận nhỏ vào chính các lớp Linear đó.

### 6. Dataset và DataLoader

**Vì sao cần.** Không train cả 60.000 ảnh một lúc (tốn bộ nhớ, cập nhật ít lần). Ta chia thành mini-batch, xáo trộn mỗi epoch. `Dataset` trả lời “mẫu thứ i là gì”; `DataLoader` lo việc xáo, gom batch, nạp song song.

**Trực giác.** Dataset là cuốn sách đánh số trang. DataLoader là người xé sách thành các xấp 64 trang, xáo thứ tự xấp mỗi lần đọc lại.

**Ví dụ số.** 60.000 ảnh, batch 64: 60.000 / 64 = 937,5 → **938 batch**; 937 batch đầy (59.968 ảnh) và batch cuối có 60.000 − 59.968 = **32 ảnh**. Với `drop_last=True` thì chỉ còn 937 batch. Nếu tách 55.000 train / 5.000 val: 860 batch, batch cuối 24 ảnh.

```python
import torch
from torch.utils.data import Dataset, DataLoader

class ToyDataset(Dataset):
    def __init__(self, n):
        self.x = torch.arange(n, dtype=torch.float32).unsqueeze(1)   # (n, 1)
        self.y = torch.arange(n) % 2                                  # nhãn 0/1 xen kẽ
    def __len__(self):
        return len(self.x)
    def __getitem__(self, i):
        return self.x[i], self.y[i]

loader = DataLoader(ToyDataset(10), batch_size=4, shuffle=False)
print(len(loader))                       # 3
for xb, yb in loader:
    print(tuple(xb.shape), yb.tolist())
# (4, 1) [0, 1, 0, 1]
# (4, 1) [0, 1, 0, 1]
# (2, 1) [0, 1]
```

Khi train dùng `shuffle=True`; khi đánh giá dùng `shuffle=False`. `torchvision.datasets.MNIST` là một `Dataset` viết sẵn, dùng ở phần Lab.

**Liên hệ LLM.** Khi train GPT nhỏ, Dataset trả về cặp (chuỗi token, chuỗi token dịch sang phải 1 vị trí). Với LLM thật, “batch size” thường đo bằng số token (hàng triệu token mỗi bước).

### 7. Vòng lặp train chuẩn 5 dòng và optimizer

**Vì sao cần.** Mọi model PyTorch, từ hồi quy tuyến tính đến LLM, đều train bằng cùng một khung 5 dòng. Thuộc khung này thì đọc được code train của bất kỳ dự án nào.

**Trực giác.** Giống tập bắn cung: xóa vết cũ trên bia (`zero_grad`), bắn (forward), đo độ lệch (loss), tính nên chỉnh tay hướng nào (`backward`), chỉnh tay (`step`).

```mermaid
flowchart LR
    Z["1. optimizer.zero_grad()"] --> F["2. logits = model(x)"]
    F --> L["3. loss = loss_fn(logits, y)"]
    L --> B["4. loss.backward()"]
    B --> S["5. optimizer.step()"]
    S --> Z
```

`optimizer.step()` với SGD thực hiện đúng công thức gradient descent tuần 5 cho mọi tham số:

```latex
\theta \leftarrow \theta - \eta \, \nabla_{\theta} L
```

**Ví dụ số.** Tiếp ví dụ mục 4: w = 2, dL/dw = −18, lr η = 0,01. Sau `step()`: w = 2 − 0,01 × (−18) = **2,18**. Tương tự b = 1 − 0,01 × (−6) = 1,06. Kiểm tra: y mới = 2,18×3 + 1,06 = 7,6; L mới = (7,6 − 10)² = 5,76 < 9. Loss giảm, đúng hướng.

Với **AdamW**, mỗi tham số có thêm 2 biến trạng thái: trung bình động của gradient (m) và của gradient bình phương (v). Hai biến này khiến optimizer tốn gấp đôi bộ nhớ trọng số — xem ngân sách bộ nhớ ở Bài giảng 2.

```python
import torch
from torch import nn

torch.manual_seed(0)
x = torch.linspace(-1, 1, 100).unsqueeze(1)   # (100, 1)
y = 3 * x + 2                                   # dữ liệu không nhiễu: đáp án w=3, b=2

model = nn.Linear(1, 1)
loss_fn = nn.MSELoss()
optimizer = torch.optim.SGD(model.parameters(), lr=0.1)

for step in range(200):
    optimizer.zero_grad()          # 1. xóa gradient cũ
    pred = model(x)                # 2. forward
    loss = loss_fn(pred, y)        # 3. tính loss
    loss.backward()                # 4. tính gradient mới
    optimizer.step()               # 5. cập nhật tham số

print(f"{model.weight.item():.3f} {model.bias.item():.3f}")   # 3.000 2.000
print(loss.item() < 1e-8)                                      # True
```

Tutorial chính thức đặt `zero_grad()` sau `step()`. Hai cách tương đương, miễn là mỗi lần `backward()` bắt đầu từ gradient bằng 0.

**Liên hệ LLM.** Pre-training GPT, SFT, LoRA đều là vòng lặp này. Khác biệt chỉ ở dữ liệu, model và các tiện ích thêm: mixed precision (`torch.autocast`), cắt gradient, lịch learning rate.

### 8. `model.train()`, `model.eval()` và `torch.no_grad()`

**Vì sao cần.** Một số lớp hoạt động khác nhau khi train và khi dùng: Dropout tắt ngẫu nhiên nơ-ron khi train nhưng phải tắt cơ chế này khi đánh giá. Ngoài ra, khi đánh giá không cần gradient, nên không nên tốn bộ nhớ lưu đồ thị.

**Trực giác.** Hai công tắc độc lập:

| Công tắc | Ảnh hưởng | Không ảnh hưởng |
| --- | --- | --- |
| `model.train()` / `model.eval()` | Hành vi của Dropout, BatchNorm | Autograd vẫn ghi đồ thị |
| `with torch.no_grad():` | Tắt ghi đồ thị, tiết kiệm bộ nhớ | Dropout vẫn theo chế độ train/eval |

Khi đánh giá, bật **cả hai**: `model.eval()` và `torch.no_grad()`.

**Ví dụ số.** `nn.Dropout(p=0.5)` với đầu vào \[1, 1, 1, 1\]. Ở chế độ train, mỗi phần tử bị đặt về 0 với xác suất 0,5, phần còn lại nhân 1/(1−0,5) = 2. Một kết quả có thể: \[2, 0, 0, 2\]. Kỳ vọng mỗi phần tử vẫn là 0,5×2 = 1. Ở chế độ eval: giữ nguyên \[1, 1, 1, 1\].

```python
import torch
from torch import nn

drop = nn.Dropout(p=0.5)
x = torch.ones(8)
drop.train()
print(sorted(set(drop(x).tolist())))       # tập con của [0.0, 2.0], thường là [0.0, 2.0]
drop.eval()
print(drop(x).tolist())                    # [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]

lin = nn.Linear(4, 2)
with torch.no_grad():
    out = lin(torch.ones(1, 4))
print(out.requires_grad)                   # False — không có đồ thị nào được lưu
print(lin(torch.ones(1, 4)).requires_grad) # True
```

**Liên hệ LLM.** Khi LLM sinh từng token, code chạy trong `torch.no_grad()` (hoặc `torch.inference_mode()`). Nếu quên, bộ nhớ tăng dần theo độ dài văn bản sinh ra.

### 9. Lưu và tải `state_dict`

**Vì sao cần.** Train mất hàng giờ (với LLM là hàng tháng). Phải lưu trọng số để dùng lại, để tiếp tục khi máy tắt giữa chừng, để chia sẻ model.

**Trực giác.** `state_dict()` là một dict: tên tham số → tensor. Chỉ lưu *số*, không lưu *code*. Muốn tải lại, bạn tạo model cùng kiến trúc rồi đổ số vào.

**Ví dụ số.** MLP 101.770 tham số × 4 byte = 407.080 byte ≈ 0,41 MB. File `.pt` lớn hơn con số này một chút do tên và metadata.

```python
import torch
from torch import nn

model = nn.Sequential(nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))
sd = model.state_dict()
print({k: tuple(v.shape) for k, v in sd.items()})
# {'0.weight': (128, 784), '0.bias': (128,), '2.weight': (10, 128), '2.bias': (10,)}

torch.save(sd, "mlp.pt")
model2 = nn.Sequential(nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))
model2.load_state_dict(torch.load("mlp.pt", weights_only=True))
x = torch.randn(3, 784)
print(torch.equal(model(x), model2(x)))   # True
```

Lớp `ReLU` không có tham số nên không có khóa `1.*`. Khi lưu để train tiếp, lưu thêm `optimizer.state_dict()` và số epoch.

**Liên hệ LLM.** File `model.safetensors` trên Hugging Face chính là state\_dict được lưu theo định dạng an toàn hơn (không chạy code khi tải). `weights_only=True` cũng nhằm mục đích an toàn đó.

### Hiểu lầm thường gặp

- *“backward() ghi đè gradient.”* Sai: nó **cộng dồn**. Quên `zero_grad()` thì gradient lớn dần, loss dao động hoặc nổ.
- *“model.eval() tắt gradient.”* Sai: nó chỉ đổi hành vi Dropout/BatchNorm. Tắt gradient là việc của `torch.no_grad()`.
- *“Trên Mac bộ nhớ hợp nhất nên không cần .to(device).”* Sai: không gọi `.to("mps")` thì tensor ở device `cpu` và phép tính chạy trên CPU.
- *“bf16 chính xác hơn fp16 vì mới hơn.”* Sai: bf16 **kém mịn hơn** fp16 (7 so với 10 bit định trị). Nó được chuộng vì **phạm vi** rộng, không tràn số.

## Bài giảng 2 — MLP: forward, backward dạng ma trận và ngân sách bộ nhớ

Bài này là nền toán cho Lab 2a và cho bài kiểm tra cổng 1. Quy ước trong bài: X shape (B, D) là batch B mẫu, mỗi mẫu D đặc trưng; W1 shape (D, H); W2 shape (H, C); C là số lớp. Đây là quy ước numpy (x @ W), khác `nn.Linear` (weight shape (out, in)).

### 1. MLP — vì sao cần lớp ẩn và hàm kích hoạt

**Vì sao cần.** Logistic regression tuần 5 chỉ vẽ được ranh giới thẳng. Chữ số viết tay, ngôn ngữ tự nhiên cần ranh giới cong phức tạp. MLP (multi-layer perceptron) xếp nhiều lớp Linear, xen giữa là hàm phi tuyến.

**Trực giác.** Lớp ẩn tự tạo “đặc trưng mới” từ đầu vào (với MNIST: nét ngang, nét cong, vòng tròn…). Lớp ra chỉ cần kết hợp tuyến tính các đặc trưng đó. Thiếu hàm kích hoạt thì vô ích: hai lớp Linear liền nhau gộp được thành một, vì (x·W1)·W2 = x·(W1·W2).

```latex
A_1 = X W_1 + b_1, \quad H = \mathrm{ReLU}(A_1), \quad Z = H W_2 + b_2, \quad P = \mathrm{softmax}(Z)
```

**Ví dụ số tính tay — XOR.** XOR(x1, x2) = 1 khi đúng một đầu vào bằng 1. Không đường thẳng nào tách được (0,1),(1,0) khỏi (0,0),(1,1). Chọn tay: h1 = ReLU(x1 + x2), h2 = ReLU(x1 + x2 − 1), đầu ra = h1 − 2·h2.

| (x1, x2) | x1+x2 | h1 | h2 | h1 − 2·h2 |
| --- | --- | --- | --- | --- |
| (0, 0) | 0 | 0 | 0 | 0 |
| (0, 1) | 1 | 1 | 0 | 1 |
| (1, 0) | 1 | 1 | 0 | 1 |
| (1, 1) | 2 | 2 | 1 | 0 |

ReLU “gập” không gian ở ngưỡng x1+x2 = 1, nhờ vậy một tổ hợp tuyến tính phía sau tách được XOR.

```python
import numpy as np
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
W1 = np.array([[1., 1.], [1., 1.]]); b1 = np.array([0., -1.])
w2 = np.array([1., -2.])
H = np.maximum(X @ W1 + b1, 0)
print(H.tolist())         # [[0.0, 0.0], [1.0, 0.0], [1.0, 0.0], [2.0, 1.0]]
print((H @ w2).tolist())  # [0.0, 1.0, 1.0, 0.0]  — đúng XOR
```

**Liên hệ LLM.** Mỗi lớp Transformer có một khối MLP: Linear(d → 4d), hàm kích hoạt, Linear(4d → d). Khối này chiếm khoảng 2/3 tham số của mỗi lớp trong GPT-2. Đó chính là MLP 2 lớp bạn viết tuần này, áp dụng độc lập cho từng token.

### 2. Hàm kích hoạt: ReLU và GELU

**Vì sao cần.** Cần một hàm phi tuyến rẻ, đạo hàm không tắt dần khi mạng sâu. Sigmoid (tuần 5) có đạo hàm tối đa 0,25, xếp nhiều lớp thì gradient teo nhanh.

**Trực giác.** ReLU là công tắc cứng: âm thì tắt (0), dương thì cho qua nguyên. GELU là công tắc mềm: nhân x với “xác suất giữ lại” Φ(x), tăng dần theo x. Số âm nhỏ vẫn lọt qua một chút, và đường cong trơn tại 0.

```latex
\mathrm{ReLU}(x) = \max(0, x), \qquad \mathrm{ReLU}'(x) = \begin{cases} 1 & x > 0 \\ 0 & x \le 0 \end{cases}
```

```latex
\mathrm{GELU}(x) = x \, \Phi(x) = \frac{x}{2}\left(1 + \mathrm{erf}\!\left(\frac{x}{\sqrt{2}}\right)\right) \approx \frac{x}{2}\left(1 + \tanh\!\left(\sqrt{2/\pi}\,(x + 0.044715\,x^3)\right)\right)
```

Φ là hàm phân phối tích lũy của phân phối chuẩn (tuần 4). Công thức tanh là bản xấp xỉ GPT-2 dùng.

**Ví dụ số tính tay.** GELU(1) = 1 × Φ(1). Tra bảng: Φ(1) ≈ 0,8413, vậy GELU(1) ≈ 0,8413. GELU(−1) = −1 × Φ(−1) = −1 × (1 − 0,8413) = −0,1587. ReLU(−1) = 0, ReLU(1) = 1.

| x | −2 | −1 | −0,5 | 0 | 0,5 | 1 | 2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ReLU | 0 | 0 | 0 | 0 | 0,5 | 1 | 2 |
| GELU (erf) | −0,0455 | −0,1587 | −0,1543 | 0 | 0,3457 | 0,8413 | 1,9545 |

```python
import torch
import torch.nn.functional as F
x = torch.tensor([-2., -1., -0.5, 0., 0.5, 1., 2.])
print([round(v, 4) for v in F.relu(x).tolist()])   # [0.0, 0.0, 0.0, 0.0, 0.5, 1.0, 2.0]
print([round(v, 4) for v in F.gelu(x).tolist()])   # [-0.0455, -0.1587, -0.1543, 0.0, 0.3457, 0.8413, 1.9545]
print([round(v, 4) for v in F.gelu(x, approximate="tanh").tolist()])
# [-0.0454, -0.1588, -0.1543, 0.0, 0.3457, 0.8412, 1.9546]  — khác bản erf ở chữ số thứ 4
```

**Liên hệ LLM.** GPT-2 và BERT dùng GELU trong khối MLP. Nhiều model mở mới hơn (Llama, Qwen) dùng biến thể có cổng là SwiGLU, sẽ gặp ở Phần 1. Các model thương mại (Claude, Gemini, GPT-5.x) không công bố chi tiết hàm kích hoạt. Tuần này dùng ReLU cho đơn giản; Lab 2b có bài phụ thử GELU.

### 3. Softmax + cross-entropy và công thức dlogits = probs − onehot

**Vì sao cần.** Đây là gradient quan trọng nhất của khóa học. Mọi LLM được train bằng đúng loss này, với C = kích thước từ vựng (hàng trăm nghìn lớp) thay vì 10.

**Trực giác.** Model đặt cược xác suất p cho mỗi lớp. Gradient theo logit của mỗi lớp chỉ là “cược − sự thật”. Lớp đúng (sự thật = 1) có gradient p − 1 < 0, nên gradient descent đẩy logit lên. Lớp sai có gradient p > 0, bị đẩy xuống, mạnh nhất ở lớp bị cược sai nhiều nhất.

**Dẫn công thức (một mẫu).** y là vector one-hot, p = softmax(z), L = −Σ y\_k log p\_k.

1. log p\_k = z\_k − log Σ\_j e^{z\_j}.
2. Đạo hàm theo z\_i: ∂ log p\_k / ∂ z\_i = 1\[i = k\] − e^{z\_i} / Σ\_j e^{z\_j} = 1\[i = k\] − p\_i.
3. ∂L/∂z\_i = −Σ\_k y\_k (1\[i = k\] − p\_i) = −y\_i + p\_i Σ\_k y\_k.
4. Vì Σ\_k y\_k = 1 (one-hot), ta được ∂L/∂z\_i = p\_i − y\_i.

```latex
\frac{\partial L}{\partial z_i} = p_i - y_i \quad\Longrightarrow\quad dZ = \frac{1}{B}\left(P - Y_{\text{onehot}}\right) \text{ khi loss lấy trung bình trên batch}
```

**Ví dụ số tính tay.** z = \[2, 1, 0\], nhãn đúng lớp 0.

1. e² = 7,389; e¹ = 2,718; e⁰ = 1. Tổng = 11,107.
2. p = \[7,389/11,107; 2,718/11,107; 1/11,107\] = \[0,6652; 0,2447; 0,0900\].
3. L = −ln 0,6652 = 0,4076.
4. dz = p − \[1, 0, 0\] = \[−0,3348; 0,2447; 0,0900\]. Tổng các phần tử bằng 0 — luôn đúng, dùng để tự kiểm tra.

**Ổn định số.** e^1000 tràn số. Softmax không đổi khi trừ cùng một hằng số khỏi mọi logit, nên luôn trừ max trước khi lấy exp. `nn.CrossEntropyLoss` của PyTorch làm sẵn việc này và **nhận logits**, không nhận xác suất.

**Liên hệ LLM.** Khi LLM dự đoán token kế tiếp, z là vector \~100.000–260.000 logit. Gradient ở mỗi vị trí vẫn là p − onehot(token đúng).

### 4. Backward dạng ma trận cho mạng 2 lớp

**Vì sao cần.** Tính gradient từng phần tử bằng vòng lặp quá chậm (MNIST có hơn 100.000 tham số). Viết dạng ma trận thì mỗi lớp chỉ cần vài phép nhân ma trận, chạy nhanh trên numpy và GPU.

**Trực giác.** Chain rule chạy ngược từ loss. Hai quy tắc giúp không cần nhớ công thức:

1. **Gradient có cùng shape với biến nó thuộc về.** dW1 shape (D, H) giống W1.
2. **Với Y = X @ W:** dW = Xᵀ @ dY và dX = dY @ Wᵀ. Chỉ có một cách sắp xếp chuyển vị cho shape khớp.

```latex
\begin{aligned}
dZ &= \tfrac{1}{B}(P - Y) & &(B, C)\\
dW_2 &= H^{\top} dZ, \quad db_2 = \textstyle\sum_{\text{batch}} dZ & &(H, C),\ (C)\\
dH &= dZ\, W_2^{\top} & &(B, H)\\
dA_1 &= dH \odot \mathbf{1}[A_1 > 0] & &(B, H)\\
dW_1 &= X^{\top} dA_1, \quad db_1 = \textstyle\sum_{\text{batch}} dA_1 & &(D, H),\ (H)
\end{aligned}
```

⊙ là nhân từng phần tử. Bias được cộng vào mọi mẫu (broadcasting), nên gradient của nó là tổng theo chiều batch.

**Ví dụ số tính tay.** Một mẫu x = \[2, 1\], nhãn đúng lớp 1. W1 = \[\[1, −1\], \[1, 1\]\], b1 = 0, W2 = \[\[0,5; 0\], \[0; 1\]\], b2 = 0.

1. A1 = x·W1 = \[2×1 + 1×1; 2×(−1) + 1×1\] = \[3, −1\]. H = ReLU(A1) = \[3, 0\].
2. Z = H·W2 = \[3×0,5 + 0; 3×0 + 0×1\] = \[1,5; 0\].
3. p = softmax(\[1,5; 0\]) = \[e^1,5; 1\] / (4,4817 + 1) = \[0,8176; 0,1824\]. L = −ln 0,1824 = 1,7014.
4. dZ = p − \[0, 1\] = \[0,8176; −0,8176\].
5. dW2 = Hᵀ·dZ: hàng 1 = 3 × dZ = \[2,4527; −2,4527\]; hàng 2 = 0 × dZ = \[0; 0\].
6. dH = dZ·W2ᵀ = \[0,8176×0,5 + (−0,8176)×0; 0,8176×0 + (−0,8176)×1\] = \[0,4088; −0,8176\].
7. dA1 = dH ⊙ \[A1 > 0\] = \[0,4088; −0,8176\] ⊙ \[1, 0\] = \[0,4088; 0\]. Nơ-ron thứ 2 “chết” ở mẫu này nên không nhận gradient.
8. dW1 = xᵀ·dA1 = \[\[2×0,4088; 0\], \[1×0,4088; 0\]\] = \[\[0,8176; 0\], \[0,4088; 0\]\].

Bài kiểm tra cổng 1 yêu cầu đúng chuỗi 8 bước này, cộng thêm bước cập nhật W ← W − η·dW.

### 5. Code numpy và kiểm tra gradient

**Vì sao cần.** Backward tự viết rất dễ sai một dấu hoặc quên chia B. Model vẫn train “gần được” nên khó phát hiện. Kiểm tra gradient (gradient check) so với đạo hàm số — cách đã học ở tuần 3.

```latex
\frac{\partial L}{\partial \theta_i} \approx \frac{L(\theta_i + \varepsilon) - L(\theta_i - \varepsilon)}{2\varepsilon}, \quad \varepsilon = 10^{-6}
```

```python
import numpy as np

def forward(X, W1, b1, W2, b2):
    A1 = X @ W1 + b1                 # (B, H)
    H = np.maximum(A1, 0)            # ReLU
    Z = H @ W2 + b2                  # logits (B, C)
    return A1, H, Z

def softmax_ce(Z, y):
    Zs = Z - Z.max(axis=1, keepdims=True)          # trừ max cho ổn định số
    P = np.exp(Zs) / np.exp(Zs).sum(axis=1, keepdims=True)
    B = len(y)
    loss = -np.log(P[np.arange(B), y]).mean()
    dZ = P.copy()
    dZ[np.arange(B), y] -= 1                        # probs - onehot
    return loss, dZ / B                             # chia B vì loss lấy trung bình

def backward(X, A1, H, W2, dZ):
    dW2 = H.T @ dZ                   # (H, C)
    db2 = dZ.sum(axis=0)             # (C,)
    dH = dZ @ W2.T                   # (B, H)
    dA1 = dH * (A1 > 0)              # đạo hàm ReLU: 1 nếu A1 > 0
    dW1 = X.T @ dA1                  # (D, H)
    db1 = dA1.sum(axis=0)            # (H,)
    return dW1, db1, dW2, db2

# Gradient check: so với sai phân hữu hạn (float64)
rng = np.random.default_rng(0)
X = rng.normal(size=(5, 4)); y = rng.integers(0, 3, size=5)
P = [rng.normal(size=(4, 6)), np.zeros(6), rng.normal(size=(6, 3)), np.zeros(3)]

def loss_of(P):
    return softmax_ce(forward(X, *P)[2], y)[0]

A1, H, Z = forward(X, *P)
loss, dZ = softmax_ce(Z, y)
grads = backward(X, A1, H, P[2], dZ)
for name, p, g in zip(["W1", "b1", "W2", "b2"], P, grads):
    num = np.zeros_like(p)
    for i in np.ndindex(p.shape):
        old = p[i]
        p[i] = old + 1e-6; lp = loss_of(P)
        p[i] = old - 1e-6; lm = loss_of(P)
        p[i] = old
        num[i] = (lp - lm) / 2e-6
    print(name, g.shape, f"sai lệch lớn nhất = {np.abs(num - g).max():.1e}")
# W1 (4, 6) sai lệch lớn nhất = 8.2e-11
# b1 (6,) sai lệch lớn nhất = 6.2e-11
# W2 (6, 3) sai lệch lớn nhất = 5.5e-11
# b2 (3,) sai lệch lớn nhất = 9.1e-11
```

Sai lệch cỡ 1e-10 là đúng. Nếu thấy cỡ 1e-2 trở lên là có lỗi. Thường gặp nhất: quên chia B, sai chiều chuyển vị, quên nhân mặt nạ ReLU.

**Liên hệ LLM.** Người viết kernel GPU tùy biến (ví dụ FlashAttention, kernel Triton ở chặng sau) luôn kiểm tra backward của họ theo đúng cách này, hoặc so với PyTorch — chính là yêu cầu của bài kiểm tra cổng 1.

### 6. Khởi tạo trọng số

**Vì sao cần.** Khởi tạo toàn 0 thì mọi nơ-ron ẩn giống hệt nhau, nhận gradient giống hệt nhau, và mãi giống nhau (bài toán đối xứng). Khởi tạo quá lớn thì activation nổ qua từng lớp; quá nhỏ thì tắt dần về 0.

**Trực giác.** Mỗi nơ-ron cộng D số hạng ngẫu nhiên. Phương sai của tổng tăng theo D. Muốn đầu ra có độ lớn cỡ đầu vào, phải chia nhỏ trọng số theo √D. ReLU cắt mất một nửa, nên nhân thêm √2 (khởi tạo He / Kaiming).

```latex
W \sim \mathcal{N}\!\left(0,\ \frac{2}{D_{in}}\right), \qquad b = 0
```

**Ví dụ số.** D = 784: độ lệch chuẩn = √(2/784) = √0,002551 = 0,0505. Nếu dùng std = 1, mỗi nơ-ron lớp 1 có độ lớn cỡ √784 = 28 lần đầu vào; qua 5 lớp thành cỡ 28⁵ — nổ.

```python
import numpy as np
rng = np.random.default_rng(0)
X = rng.normal(size=(1000, 784))
for name, std in [("std=1", lambda n: 1.0), ("std=0.01", lambda n: 0.01), ("He", lambda n: np.sqrt(2 / n))]:
    h = X; stds = []
    for layer in range(5):                       # 5 lớp Linear 784->784 + ReLU
        W = rng.normal(0, std(784), size=(784, 784))
        h = np.maximum(h @ W, 0)
        stds.append(h.std())
    print(f"{name:>8}:", " ".join(f"{s:.3g}" for s in stds))
#    std=1: 16.3 331 6.4e+03 1.22e+05 2.32e+06       <- nổ
# std=0.01: 0.164 0.0332 0.00679 0.00133 0.000271    <- tắt dần
#       He: 0.825 0.803 0.773 0.76 0.729            <- ổn định
```

`nn.Linear` mặc định dùng phân phối đều trong khoảng ±1/√D\_in (biến thể Kaiming), đủ tốt cho MLP nông. Với numpy, bạn tự dùng công thức He phía trên.

**Liên hệ LLM.** GPT-2 khởi tạo std = 0,02 và thu nhỏ thêm các lớp chiếu ra theo số lớp, để tín hiệu không phình ra khi cộng qua nhiều khối residual. Bạn sẽ gặp lại khi viết GPT nhỏ.

### 7. Ngân sách bộ nhớ: số tham số × byte theo dtype

**Vì sao cần.** Câu hỏi đầu tiên trước khi chạy hay train một model: nó có vừa máy không? RTX 5060 có 8 GB VRAM; MacBook Air M3 dùng chung RAM (tuỳ cấu hình 8/16/24 GB) cho cả hệ điều hành lẫn model.

**Trực giác.** Model là một đống số. Bộ nhớ tối thiểu = số lượng số × kích thước mỗi số. Khi train, mỗi tham số kéo theo gradient và trạng thái optimizer, nên tốn gấp nhiều lần so với chỉ chạy.

```latex
\text{Bộ nhớ (byte)} = N_{\text{tham số}} \times \text{byte/tham số}
```

| dtype | Byte / tham số |
| --- | --- |
| float32 | 4 |
| bfloat16 / float16 | 2 |
| int8 | 1 |
| 4-bit | 0,5 (thực tế nhỉnh hơn, khoảng 4,5–5 bit/tham số, vì phải lưu thêm hệ số scale cho từng nhóm) |

**16 byte/tham số khi train với AdamW (mixed precision).** Đây là cách đếm trong bài báo ZeRO:

| Thành phần | dtype | Byte |
| --- | --- | --- |
| Trọng số dùng cho forward/backward | bf16 | 2 |
| Gradient | bf16 | 2 |
| Bản sao trọng số “gốc” để cập nhật chính xác | fp32 | 4 |
| AdamW: m (trung bình gradient) | fp32 | 4 |
| AdamW: v (trung bình gradient bình phương) | fp32 | 4 |
| **Tổng** |  | **16** |

Con số này **chưa tính activation** (phụ thuộc batch và độ dài chuỗi) và bộ nhớ tạm của framework. Khi chạy suy luận, cần thêm KV cache (học ở Phần 1).

**Ví dụ số tính tay** (1 GB = 10⁹ byte).

1. MLP MNIST, 101.770 tham số. fp32: 101.770 × 4 = 407.080 byte ≈ 0,41 MB. Train AdamW: × 16 = 1.628.320 byte ≈ 1,6 MB. Không đáng kể.
2. Model 1B. bf16: 10⁹ × 2 = 2 GB. 4-bit: 10⁹ × 0,5 = 0,5 GB. Train AdamW: 10⁹ × 16 = 16 GB.
3. Model 7B. bf16: 7 × 2 = 14 GB. 4-bit: 7 × 0,5 = 3,5 GB. Train: 7 × 16 = 112 GB.
4. Model 70B. bf16: 140 GB. 4-bit: 35 GB. Train: 1.120 GB.

```python
def mem_gb(n_params, bytes_per_param):
    return n_params * bytes_per_param / 1e9   # GB thập phân (1 GB = 10^9 byte)

models = {"MLP MNIST": 101_770, "1B": 1e9, "7B": 7e9, "70B": 70e9}
print(f"{'model':>10} | {'fp32':>9} | {'bf16':>9} | {'4-bit':>9} | {'train AdamW':>11}")
for name, n in models.items():
    print(f"{name:>10} | {mem_gb(n,4):9.4g} | {mem_gb(n,2):9.4g} | {mem_gb(n,0.5):9.4g} | {mem_gb(n,16):11.4g}")
#      model |      fp32 |      bf16 |     4-bit | train AdamW
#  MLP MNIST | 0.0004071 | 0.0002035 | 5.088e-05 |    0.001628
#         1B |         4 |         2 |       0.5 |          16
#         7B |        28 |        14 |       3.5 |         112
#        70B |       280 |       140 |        35 |        1120
```

**Đối chiếu phần cứng của bạn** (chỉ tính trọng số, chưa tính activation/KV cache):

| Việc | RTX 5060 8 GB | M3 (bộ nhớ hợp nhất) |
| --- | --- | --- |
| Chạy 1B bf16 (2 GB) | Vừa | Vừa |
| Chạy 7B bf16 (14 GB) | Không vừa | Chỉ với bản 24 GB, sát giới hạn |
| Chạy 7B 4-bit (\~3,5–4,5 GB) | Vừa | Vừa (bản ≥ 16 GB thoải mái) |
| Chạy 70B 4-bit (\~35–40 GB) | Không | Không |
| Train toàn bộ 1B với AdamW (16 GB+) | Không | Không thực tế |

Vì vậy ở chặng sau bạn sẽ fine-tune bằng LoRA/QLoRA: đóng băng trọng số gốc (có thể ở 4-bit) và chỉ train vài triệu tham số thêm vào.

**Liên hệ LLM.** Phép tính này giải thích vì sao train model lớn cần hàng nghìn GPU và kỹ thuật chia trạng thái optimizer (ZeRO, FSDP). Các lab lớn không công bố số tham số của Claude, Gemini hay GPT-5.x, nên mọi con số bạn thấy trên mạng về chúng đều là đoán.

### Hiểu lầm thường gặp

- *“Thêm lớp Linear là mạng mạnh hơn.”* Không có hàm kích hoạt giữa các lớp thì nhiều lớp vẫn chỉ bằng một lớp Linear.
- *“dZ = P − Y là xong.”* Nếu loss lấy trung bình trên batch thì phải chia B. Quên chia thì gradient lớn gấp B lần, tương đương learning rate lớn gấp B.
- *“Truyền softmax(logits) vào nn.CrossEntropyLoss.”* Hàm này tự làm softmax bên trong. Truyền xác suất vào là softmax hai lần: vẫn chạy, nhưng loss sai và học chậm.
- *“Model 7B cần 7 GB.”* Chỉ đúng ở int8. Ở bf16 là 14 GB, train AdamW cần ≥ 112 GB.

## Lab tuần 6 — MNIST bằng numpy rồi bằng PyTorch

Lab 2 có hai nửa. Lab 2a (buổi 2): MLP 784 → 128 → 10 bằng numpy, tự viết forward, softmax-CE, backward và SGD, đạt ≥ 95% test. Lab 2b (buổi 3): viết lại bằng PyTorch với `nn.Module`, `DataLoader`, AdamW, đạt ≥ 97% test, vẽ loss train/val và lưu `state_dict`. Tổng thời gian code khoảng 5–6 giờ.

Code lab dùng đúng tên hàm của hai bài giảng: `forward`, `softmax_ce`, `backward` (Bài giảng 2, mục 5), `get_device` (Bài giảng 1, mục 3), lớp `MLP` với `fc1`, `act`, `fc2` (Bài giảng 1, mục 5). Quy ước shape giữ nguyên: X (B, D), W1 (D, H), W2 (H, C).

**Về các số trong lab.** Phần numpy đã chạy thật, nhưng trên tập `load_digits` của sklearn (ảnh 8×8, 1.797 ảnh), vì máy soạn bài không tải được MNIST. Mọi số đo trên digits đều ghi rõ “digits”. Phần PyTorch chưa chạy được ở máy soạn bài, nên kết quả kỳ vọng ghi dạng khoảng. Số thật của bạn sẽ khác một chút, tùy máy và seed.

### Cấu trúc thư mục

Repo `ai-roadmap`, thư mục `week06/`:

```text
ai-roadmap/week06/
├── data.py            # bước 1 — tải MNIST, chuẩn hoá, tách val (dùng chung 2a và 2b)
├── mlp_numpy.py       # bước 2 — Lab 2a
├── gradcheck.py       # bước 3 — kiểm tra gradient
├── device.py          # bước 5 — chọn cuda → mps → cpu (đã viết ở buổi 1)
├── mlp_torch.py       # bước 5 — Lab 2b
├── kiem_tra_pt.py     # bước 7 — nạp lại state_dict, đo lại test
├── results/           # log, ảnh loss, metrics, file .pt
├── data/              # MNIST tải về — thêm vào .gitignore
└── README.md          # bước 8
```

### Bước 0 — Môi trường

**Mục tiêu:** có Python ≥ 3.10, numpy, PyTorch, torchvision, matplotlib. Dùng lại venv của buổi 1 nếu đã có.

```bash
cd ai-roadmap && mkdir -p week06/results && cd week06
python3 -m venv .venv && source .venv/bin/activate
pip install numpy matplotlib scikit-learn "torch>=2.11" torchvision
echo "data/" >> .gitignore && echo "results/*.pt" >> .gitignore && echo ".venv/" >> .gitignore
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.backends.mps.is_available())"
```

**Chạy:** các lệnh trên, trên PC RTX 5060 hoặc MacBook Air M3.

**Kết quả kỳ vọng:** dòng cuối in phiên bản torch ≥ 2.11. PC in `True False`. Mac in `False True`. Máy không GPU in `False False`: vẫn làm được cả lab, chỉ chậm hơn một chút.

**Tự kiểm tra:**

- `scikit-learn` cài để có phương án tải dự phòng và tập digits chạy thử. Nếu không cần, có thể bỏ.
- File `.gitignore` có ba dòng `data/`, `results/*.pt`, `.venv/`. Không commit dữ liệu và trọng số lên Git.

### Bước 1 — Tải MNIST và chuẩn hoá (`data.py`)

**Mục tiêu:** một file duy nhất trả về `Xtr, ytr, Xte, yte` dạng numpy, X float32 shape (N, 784), y int64. Có ba nguồn:

1. **Cách A — torchvision** (chính): `torchvision.datasets.MNIST(root, train=True, download=True)`. Thuộc tính `.data` là tensor uint8 shape (N, 28, 28), `.targets` là nhãn.
2. **Cách B — OpenML qua sklearn** (dự phòng, không cần torchvision): `fetch_openml("mnist_784", version=1, as_frame=False)`. Trả về 70.000 ảnh đã duỗi thành 784 cột. 60.000 ảnh đầu là train, 10.000 ảnh cuối là test. Nhãn là chuỗi `'0'`…`'9'`, phải đổi sang số.
3. **Cách C — `load_digits`** (chỉ để chạy thử logic, không cần mạng): 1.797 ảnh 8×8, D = 64. Không dùng để báo cáo kết quả lab.

Chuẩn hoá: chia 255 để pixel về \[0, 1\], rồi trừ 0,1307 và chia 0,3081 (trung bình và độ lệch chuẩn pixel của tập train MNIST). Sau bước này dữ liệu có trung bình ≈ 0, độ lệch chuẩn ≈ 1.

```python
# data.py — tải MNIST, chuẩn hoá, tách validation (dùng chung cho Lab 2a và 2b)
import sys
import numpy as np

MEAN, STD = 0.1307, 0.3081          # trung bình, độ lệch chuẩn pixel tập train MNIST (sau khi chia 255)

def _tu_torchvision(root):
    from torchvision import datasets          # cách A: cần torchvision
    tr = datasets.MNIST(root, train=True, download=True)
    te = datasets.MNIST(root, train=False, download=True)
    # .data là tensor uint8 shape (N, 28, 28); .targets là nhãn 0..9
    return (tr.data.numpy(), tr.targets.numpy(), te.data.numpy(), te.targets.numpy())

def _tu_openml(root):
    from sklearn.datasets import fetch_openml  # cách B: không cần torchvision
    X, y = fetch_openml("mnist_784", version=1, as_frame=False, parser="liac-arff",
                        data_home=root, return_X_y=True)
    y = y.astype(np.int64)                     # nhãn đang là chuỗi '0'..'9'
    # OpenML giữ thứ tự gốc: 60.000 ảnh đầu là train, 10.000 ảnh cuối là test
    return X[:60000], y[:60000], X[60000:], y[60000:]

def tai_mnist(root="data"):
    try:
        Xtr, ytr, Xte, yte = _tu_torchvision(root)
        print("Nguồn dữ liệu: torchvision")
    except Exception as e:                     # thiếu torchvision, lỗi mạng, lỗi tải file...
        print(f"torchvision không dùng được ({type(e).__name__}: {e}), chuyển sang OpenML")
        try:
            Xtr, ytr, Xte, yte = _tu_openml(root)
        except Exception as e2:
            raise RuntimeError(f"OpenML cũng không tải được ({type(e2).__name__}: {e2}). "
                               "Trong lúc chờ, chạy với --data digits") from e2
        print("Nguồn dữ liệu: OpenML (sklearn)")
    # duỗi ảnh 28×28 thành vector 784, đưa pixel về [0, 1], rồi chuẩn hoá
    Xtr = np.asarray(Xtr, dtype=np.float32).reshape(-1, 784) / 255.0
    Xte = np.asarray(Xte, dtype=np.float32).reshape(-1, 784) / 255.0
    Xtr = (Xtr - MEAN) / STD
    Xte = (Xte - MEAN) / STD
    return Xtr, np.asarray(ytr, np.int64), Xte, np.asarray(yte, np.int64)

def tai_digits(seed=0):
    # cách C: ảnh 8×8 có sẵn trong sklearn, KHÔNG cần mạng. Chỉ để kiểm tra logic code.
    from sklearn.datasets import load_digits
    X, y = load_digits(return_X_y=True)        # 1.797 ảnh, D = 64, pixel 0..16
    X = (X / 16.0).astype(np.float32)
    idx = np.random.default_rng(seed).permutation(len(X))
    te, tr = idx[:297], idx[297:]               # 297 ảnh test, 1.500 ảnh train
    m, s = X[tr].mean(), X[tr].std()            # thống kê chỉ lấy từ train
    X = (X - m) / s
    return X[tr], y[tr].astype(np.int64), X[te], y[te].astype(np.int64)

def chia_val(X, y, n_val=5000, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(X))
    va, tr = idx[:n_val], idx[n_val:]
    return (X[tr], y[tr]), (X[va], y[va])

def tai(nguon="mnist"):
    return tai_digits() if nguon == "digits" else tai_mnist()

if __name__ == "__main__":
    nguon = sys.argv[1] if len(sys.argv) > 1 else "mnist"
    Xtr, ytr, Xte, yte = tai(nguon)
    print(Xtr.shape, ytr.shape, Xte.shape, yte.shape, Xtr.dtype)
    print(f"mean {Xtr.mean():.3f} | std {Xtr.std():.3f} | số lớp {len(np.unique(ytr))}")
```

**Chạy:** `python data.py` (MNIST). Chạy thử không cần mạng: `python data.py digits`.

**Kết quả kỳ vọng:** với MNIST, lần đầu tải khoảng 11 MB (torchvision) hoặc lâu hơn vài phút (OpenML). Sau đó in:

```text
Nguồn dữ liệu: torchvision
(60000, 784) (60000,) (10000, 784) (10000,) float32
mean 0.000 | std 1.000 | số lớp 10
```

mean và std có thể lệch ở chữ số thứ ba, vì 0,1307 và 0,3081 là số đã làm tròn. Với digits (đã chạy thật):

```text
(1500, 64) (1500,) (297, 64) (297,) float32
mean 0.000 | std 1.000 | số lớp 10
```

**Tự kiểm tra:**

- dtype của X là `float32`. Nếu là `float64`, Lab 2a chạy chậm gần gấp đôi và Lab 2b lỗi trên `mps` (MPS không hỗ trợ float64).
- `chia_val` dùng `seed=0` cố định. Lab 2a và 2b phải dùng cùng một tập val để so sánh công bằng.
- Tập test chỉ dùng một lần ở cuối. Mọi lựa chọn (epoch, H, lr) đều dựa vào val.

### Bước 2 — Lab 2a: MLP bằng numpy (`mlp_numpy.py`, buổi 2)

**Mục tiêu:** train MLP 784 → 128 → 10 bằng numpy thuần, không autograd. Bốn hàm lõi chép đúng từ Bài giảng 2: `khoi_tao` (He init, mục 6), `forward`, `softmax_ce`, `backward` (mục 5). Vòng lặp train làm 4 việc cho mỗi mini-batch: forward → loss và dZ → backward → cập nhật W ← W − η·dW.

Hãy tự gõ lại `forward`, `softmax_ce`, `backward` mà không nhìn, rồi mới so với code dưới đây. Đây là phần bài kiểm tra cổng 1 hỏi.

```python
# mlp_numpy.py — Lab 2a: MLP 784 → 128 → 10 bằng numpy, tự viết backward
import argparse, time
import numpy as np
from data import tai, chia_val

def khoi_tao(D, d_hidden, C, rng, dtype=np.float32):
    # He init: W ~ N(0, 2/D_in), b = 0 (Bài giảng 2, mục 6)
    W1 = rng.normal(0, np.sqrt(2 / D), size=(D, d_hidden)).astype(dtype)
    W2 = rng.normal(0, np.sqrt(2 / d_hidden), size=(d_hidden, C)).astype(dtype)
    return [W1, np.zeros(d_hidden, dtype), W2, np.zeros(C, dtype)]   # [W1, b1, W2, b2]

def forward(X, W1, b1, W2, b2):
    A1 = X @ W1 + b1                 # (B, H)  trước ReLU
    H = np.maximum(A1, 0)            # (B, H)  sau ReLU
    Z = H @ W2 + b2                  # (B, C)  logits
    return A1, H, Z

def softmax_ce(Z, y):
    Zs = Z - Z.max(axis=1, keepdims=True)           # trừ max cho ổn định số
    P = np.exp(Zs) / np.exp(Zs).sum(axis=1, keepdims=True)
    B = len(y)
    loss = -np.log(P[np.arange(B), y]).mean()
    dZ = P.copy()
    dZ[np.arange(B), y] -= 1                         # probs − onehot
    return loss, dZ / B                              # chia B vì loss lấy trung bình

def backward(X, A1, H, W2, dZ):
    dW2 = H.T @ dZ                   # (H, C)
    db2 = dZ.sum(axis=0)             # (C,)
    dH = dZ @ W2.T                   # (B, H)
    dA1 = dH * (A1 > 0)              # mặt nạ ReLU
    dW1 = X.T @ dA1                  # (D, H)
    db1 = dA1.sum(axis=0)            # (H,)
    return [dW1, db1, dW2, db2]

def danh_gia(params, X, y, batch=1000):
    # trả về (loss trung bình, accuracy) trên cả tập, chia batch cho đỡ tốn RAM
    tong_loss, dung = 0.0, 0
    for i in range(0, len(X), batch):
        Xb, yb = X[i:i + batch], y[i:i + batch]
        _, _, Z = forward(Xb, *params)
        tong_loss += softmax_ce(Z, yb)[0] * len(yb)
        dung += (Z.argmax(axis=1) == yb).sum()
    return tong_loss / len(X), dung / len(X)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="mnist")        # "digits" để kiểm tra nhanh không cần mạng
    ap.add_argument("--d_hidden", type=int, default=128)
    ap.add_argument("--lr", type=float, default=0.1)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    Xtr, ytr, Xte, yte = tai(a.data)
    n_val = 5000 if a.data == "mnist" else 200
    (Xtr, ytr), (Xva, yva) = chia_val(Xtr, ytr, n_val=n_val, seed=0)
    D, C = Xtr.shape[1], 10
    params = khoi_tao(D, a.d_hidden, C, rng)
    print(f"Train {len(Xtr)} | val {len(Xva)} | test {len(Xte)} | D = {D}")
    print(f"Loss ban đầu: {danh_gia(params, Xtr[:1000], ytr[:1000])[0]:.4f} (kỳ vọng 2,3–3,5; ln 10 = 2,30)")

    for ep in range(1, a.epochs + 1):
        t0 = time.time()
        idx = rng.permutation(len(Xtr))              # xáo lại mỗi epoch
        tong, n = 0.0, 0
        for i in range(0, len(Xtr), a.batch):
            b = idx[i:i + a.batch]
            Xb, yb = Xtr[b], ytr[b]
            A1, H, Z = forward(Xb, *params)          # 1. forward
            loss, dZ = softmax_ce(Z, yb)             # 2. loss và dZ
            grads = backward(Xb, A1, H, params[2], dZ)   # 3. backward
            for p, g in zip(params, grads):          # 4. SGD: W ← W − η·dW (sửa tại chỗ)
                p -= a.lr * g
            tong += loss * len(b); n += len(b)
        l_va, acc_va = danh_gia(params, Xva, yva)
        print(f"Epoch {ep:2d} | loss train {tong / n:.4f} | loss val {l_va:.4f} | "
              f"acc val {acc_va * 100:.2f}% | {time.time() - t0:.1f}s")

    l_te, acc_te = danh_gia(params, Xte, yte)
    print(f"Test: loss {l_te:.4f} | accuracy {acc_te * 100:.2f}%")
    np.savez(f"results/mlp_numpy_{a.data}.npz", W1=params[0], b1=params[1], W2=params[2], b2=params[3])

if __name__ == "__main__":
    main()
```

Ba chi tiết dễ bỏ qua:

- `p -= a.lr * g` sửa mảng **tại chỗ**, nên phần tử trong list `params` đổi theo. Viết `p = p - a.lr * g` thì chỉ tạo biến mới, trọng số không hề đổi.
- `params[2]` là W2, cần cho dòng dH = dZ·W2ᵀ.
- Loss train in ra là trung bình mọi batch trong epoch, không phải loss của batch cuối.

**Chạy thử trước trên digits** (vài giây, không cần mạng):

```bash
python mlp_numpy.py --data digits --epochs 30 --batch 32
```

**Kết quả đã chạy thật trên digits** (numpy 2.5, seed 0; bỏ bớt các epoch giữa):

```text
Train 1300 | val 200 | test 297 | D = 64
Loss ban đầu: 3.1868 (kỳ vọng 2,3–3,5; ln 10 = 2,30)
Epoch  1 | loss train 0.9551 | loss val 0.5225 | acc val 84.00% | 0.0s
Epoch  2 | loss train 0.3088 | loss val 0.2376 | acc val 94.00% | 0.0s
Epoch  3 | loss train 0.1975 | loss val 0.1724 | acc val 97.00% | 0.0s
...
Epoch 28 | loss train 0.0188 | loss val 0.0815 | acc val 97.50% | 0.0s
Epoch 29 | loss train 0.0179 | loss val 0.0819 | acc val 98.00% | 0.0s
Epoch 30 | loss train 0.0172 | loss val 0.0876 | acc val 97.50% | 0.0s
Test: loss 0.0848 | accuracy 97.31%
```

Con số 97,31% này là trên 297 ảnh digits 8×8, không phải MNIST. Nó chỉ chứng tỏ code học được. Kết quả MNIST ở bước 4.

**Tự kiểm tra:**

- Loss ban đầu nằm trong 2,3–3,5. Nó cao hơn ln 10 một chút vì He init cho lớp cuối làm logits có độ lệch chuẩn cỡ √2 ≈ 1,4, chứ không bằng 0. Loss ban đầu cỡ 10 hoặc 50 là khởi tạo quá lớn.
- Loss epoch 1 nhỏ hơn hẳn loss ban đầu.
- Epoch 1 có loss train cao hơn loss val. Đó không phải lỗi: loss train là trung bình lúc trọng số còn đang học, loss val đo ở cuối epoch.

### Bước 3 — Kiểm tra gradient (`gradcheck.py`)

**Mục tiêu:** chứng minh `backward` đúng bằng sai phân hữu hạn trung tâm, như Bài giảng 2 mục 5. Dùng mạng tí hon (B = 6, D = 5, H = 4, C = 3) và float64. Mỗi phần tử cần 2 lần forward, nên không thể kiểm 101.770 tham số của mạng thật. Bias được gán khác 0 để kiểm cả db1, db2.

```python
# gradcheck.py — so gradient tự viết với sai phân hữu hạn trung tâm (float64)
import numpy as np
from mlp_numpy import khoi_tao, forward, softmax_ce, backward

rng = np.random.default_rng(0)
B, D, d_hidden, C = 6, 5, 4, 3                      # mạng tí hon: mỗi tham số cần 2 lần forward
X = rng.normal(size=(B, D))
y = rng.integers(0, C, size=B)
params = khoi_tao(D, d_hidden, C, rng, dtype=np.float64)
params[1] = rng.normal(0, 0.1, size=d_hidden)       # bias khác 0 để kiểm tra cả db1, db2
params[3] = rng.normal(0, 0.1, size=C)

def loss_of(params):
    return softmax_ce(forward(X, *params)[2], y)[0]

A1, H, Z = forward(X, *params)
loss, dZ = softmax_ce(Z, y)
grads = backward(X, A1, H, params[2], dZ)

eps, dat = 1e-6, True
for name, p, g in zip(["W1", "b1", "W2", "b2"], params, grads):
    assert g.shape == p.shape, f"{name}: shape gradient {g.shape} khác shape tham số {p.shape}"
    num = np.zeros_like(p)
    for i in np.ndindex(p.shape):                   # duyệt từng phần tử
        old = p[i]
        p[i] = old + eps; lp = loss_of(params)
        p[i] = old - eps; lm = loss_of(params)
        p[i] = old                                  # trả lại giá trị cũ
        num[i] = (lp - lm) / (2 * eps)
    sai = np.abs(num - g).max()
    rel = sai / max(1e-12, np.abs(num).max() + np.abs(g).max())
    print(f"{name:2s} {str(g.shape):7s} sai lệch tuyệt đối = {sai:.1e} | tương đối = {rel:.1e}")
    dat = dat and sai < 1e-6
print("ĐẠT" if dat else "CHƯA ĐẠT — xem lại backward")
```

**Chạy:** `python gradcheck.py`

**Kết quả đã chạy thật** (không phụ thuộc MNIST hay digits, numpy 2.5):

```text
W1 (5, 4)  sai lệch tuyệt đối = 2.9e-10 | tương đối = 2.8e-10
b1 (4,)    sai lệch tuyệt đối = 1.5e-10 | tương đối = 1.6e-10
W2 (4, 3)  sai lệch tuyệt đối = 2.2e-10 | tương đối = 2.0e-10
b2 (3,)    sai lệch tuyệt đối = 1.1e-10 | tương đối = 1.2e-10
ĐẠT
```

**Tự kiểm tra:**

- Cả bốn dòng có sai lệch cỡ 1e-9 đến 1e-11. Ngưỡng đạt là < 1e-6, giống yêu cầu cổng 1.
- Thử phá có chủ đích: xóa `/ B` trong `softmax_ce`. Chạy lại, cả bốn dòng sai, tương đối ≈ 0,71 = (6 − 1)/(6 + 1), vì gradient lớn gấp B = 6 lần. Xóa `* (A1 > 0)`: chỉ W1, b1 sai, W2, b2 vẫn đúng. Nhớ trả lại code đúng.
- Đổi `dtype=np.float64` thành float32, và thêm .astype(np.float32) cho X và hai bias: sai lệch tăng lên cỡ 1e-2 đến 1e-1 dù code đúng (đã thử: 0,025–0,13 với ε = 1e-6). Lý do: float32 chỉ có \~7 chữ số, hiệu L(θ+ε) − L(θ−ε) bị làm tròn mất.

### Bước 4 — Train Lab 2a trên MNIST

**Mục tiêu:** chạy cấu hình mặc định (H = 128, batch 128, lr 0,1, 10 epoch) trên MNIST thật, đạt ≥ 95% test. Sau đó thử thêm hai cấu hình và ghi bảng.

**Chạy:**

```bash
python mlp_numpy.py | tee results/lab2a_log.txt
python mlp_numpy.py --d_hidden 64            # cấu hình thử 1
python mlp_numpy.py --lr 0.01                # cấu hình thử 2
```

**Kết quả kỳ vọng trên máy bạn** (chưa chạy được MNIST ở máy soạn bài, nên ghi dạng khoảng):

- Dòng đầu in `Train 55000 | val 5000 | test 10000 | D = 784`.
- Loss ban đầu khoảng 2,3–3,5.
- Acc val vượt 95% sau 1–2 epoch. Test sau 10 epoch thường khoảng 97–98%. Mức tối thiểu để đạt là 95%.
- Thời gian: cỡ vài phần mười giây đến vài giây mỗi epoch, tùy CPU. Đã đo trên dữ liệu giả cùng kích thước (55.000 × 784, float32) ở máy 2 nhân: 0,34 giây/epoch phần train.
- lr 0,01 học chậm hơn rõ rệt: sau 10 epoch test thấp hơn cấu hình mặc định. H = 64 thường chỉ kém một chút.

Ghi kết quả vào bảng này trong README:

| Cấu hình | Test acc (%) | Loss val epoch cuối | Giây/epoch |
| --- | --- | --- | --- |
| H = 128, lr 0,1 (mặc định) |  |  |  |
| H = 64, lr 0,1 |  |  |  |
| H = 128, lr 0,01 |  |  |  |

**Tự kiểm tra:**

- Test ≥ 95% ở cấu hình mặc định. Dưới 90% gần như chắc chắn có lỗi (xem mục “Nếu bị kẹt”).
- Chạy lại cùng lệnh ra đúng các số cũ: mọi ngẫu nhiên đều đi qua `rng` có seed.
- Kiểm tra bộ nhớ như Bài giảng 2 mục 7: 784×128 + 128 + 128×10 + 10 = 101.770 tham số, × 4 byte ≈ 0,41 MB. File `results/mlp_numpy_mnist.npz` có kích thước cỡ đó.

### Bước 5 — Lab 2b: viết lại bằng PyTorch (`device.py`, `mlp_torch.py`, buổi 3)

**Mục tiêu:** thay từng khối numpy bằng linh kiện PyTorch tương ứng, chạy được trên `cuda` (RTX 5060), `mps` (M3) và `cpu` mà không sửa code.

| Việc | Lab 2a (numpy) | Lab 2b (PyTorch) |
| --- | --- | --- |
| Tham số | `khoi_tao`, He init | `nn.Linear` (tự khởi tạo mặc định) |
| Forward | `forward(X, W1, b1, W2, b2)` | `MLP.forward`: `fc2(act(fc1(x)))` |
| Loss | `softmax_ce` | `nn.CrossEntropyLoss()`, nhận logits |
| Backward | `backward(...)` 6 dòng | `loss.backward()` |
| Cập nhật | `p -= lr * g` | `optimizer.step()` với AdamW |
| Xáo và chia batch | `rng.permutation` | `DataLoader(..., shuffle=True)` |
| Thiết bị | chỉ CPU | `get_device()` |

`device.py` chép đúng từ Bài giảng 1 mục 3, bỏ phần thử ở cuối:

```python
# device.py — dùng lại cho mọi lab (Bài giảng 1, mục 3)
import torch

def get_device() -> torch.device:
    if torch.cuda.is_available():            # PC RTX 5060
        return torch.device("cuda")
    if torch.backends.mps.is_available():    # MacBook M3 (macOS 14+)
        return torch.device("mps")
    return torch.device("cpu")
```

Về AdamW: mặc định của PyTorch là `lr=0.001`, `betas=(0.9, 0.999)`, `weight_decay=0.01` ([tài liệu AdamW](https://docs.pytorch.org/docs/stable/generated/torch.optim.AdamW.html)). Với MLP này, giữ nguyên mặc định là đủ tốt. Khác với SGD của Lab 2a, AdamW giữ thêm m và v cho mỗi tham số (Bài giảng 1, mục 7).

Script không dừng sớm. Nó chạy đủ số epoch để bạn thấy đường val đi lên, nhưng giữ lại bản trọng số có loss val thấp nhất.

```python
# mlp_torch.py — Lab 2b: MLP bằng PyTorch, AdamW, đồ thị loss train/val
import argparse, copy, json, os, time
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
import matplotlib
matplotlib.use("Agg")                       # vẽ ra file, không cần màn hình
import matplotlib.pyplot as plt
from data import tai, chia_val
from device import get_device

class MLP(nn.Module):                       # giống hệt Bài giảng 1, mục 5
    def __init__(self, d_in=784, d_hidden=128, d_out=10):
        super().__init__()
        self.fc1 = nn.Linear(d_in, d_hidden)
        self.act = nn.ReLU()
        self.fc2 = nn.Linear(d_hidden, d_out)

    def forward(self, x):                   # x: (B, 784)
        return self.fc2(self.act(self.fc1(x)))   # logits (B, 10), KHÔNG softmax

def tao_loader(X, y, batch, shuffle):
    ds = TensorDataset(torch.from_numpy(X), torch.from_numpy(y))   # X float32, y int64
    return DataLoader(ds, batch_size=batch, shuffle=shuffle)

def train_mot_epoch(model, loader, loss_fn, optimizer, device):
    model.train()                           # bật chế độ train
    tong, n = 0.0, 0
    for xb, yb in loader:
        xb, yb = xb.to(device), yb.to(device)
        optimizer.zero_grad()               # 1. xóa gradient cũ
        logits = model(xb)                  # 2. forward
        loss = loss_fn(logits, yb)          # 3. loss
        loss.backward()                     # 4. backward
        optimizer.step()                    # 5. cập nhật
        tong += loss.item() * len(yb)       # .item(): lấy số, KHÔNG giữ đồ thị
        n += len(yb)
    return tong / n

def danh_gia(model, loader, loss_fn, device):
    model.eval()                            # công tắc 1: chế độ eval
    tong, dung, n = 0.0, 0, 0
    with torch.no_grad():                   # công tắc 2: tắt ghi đồ thị
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            logits = model(xb)
            tong += loss_fn(logits, yb).item() * len(yb)
            dung += (logits.argmax(dim=1) == yb).sum().item()
            n += len(yb)
    return tong / n, dung / n

def ve_loss(hist, best_ep, path, title):
    x = range(1, len(hist["train"]) + 1)
    plt.figure(figsize=(6, 4))
    plt.plot(x, hist["train"], marker="o", label="train")
    plt.plot(x, hist["val"], marker="o", label="val")
    plt.axvline(best_ep, linestyle="--", color="gray", label=f"val thấp nhất (epoch {best_ep})")
    plt.xlabel("epoch"); plt.ylabel("cross-entropy loss"); plt.title(title); plt.legend()
    plt.tight_layout(); plt.savefig(path, dpi=120); plt.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="mnist")          # "digits" để chạy thử nhanh
    ap.add_argument("--d_hidden", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--weight_decay", type=float, default=0.01)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--n_train", type=int, default=55000)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    torch.manual_seed(a.seed)
    device = get_device()
    print("device:", device, "| torch", torch.__version__)
    Xtr, ytr, Xte, yte = tai(a.data)
    n_val = 5000 if a.data == "mnist" else 200
    (Xtr, ytr), (Xva, yva) = chia_val(Xtr, ytr, n_val=n_val, seed=0)   # cùng cách chia với Lab 2a
    Xtr, ytr = Xtr[:a.n_train], ytr[:a.n_train]
    dl_tr = tao_loader(Xtr, ytr, a.batch, shuffle=True)
    dl_va = tao_loader(Xva, yva, 1000, shuffle=False)
    dl_te = tao_loader(Xte, yte, 1000, shuffle=False)

    model = MLP(d_in=Xtr.shape[1], d_hidden=a.d_hidden).to(device)
    loss_fn = nn.CrossEntropyLoss()                      # nhận logits
    optimizer = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.weight_decay)
    print(f"Train {len(Xtr)} | val {len(Xva)} | test {len(Xte)} | "
          f"tham số {sum(p.numel() for p in model.parameters())}")

    hist = {"train": [], "val": [], "val_acc": []}
    best_loss, best_ep, best_state = float("inf"), 0, None
    for ep in range(1, a.epochs + 1):
        t0 = time.time()
        l_tr = train_mot_epoch(model, dl_tr, loss_fn, optimizer, device)
        l_va, acc_va = danh_gia(model, dl_va, loss_fn, device)
        hist["train"].append(l_tr); hist["val"].append(l_va); hist["val_acc"].append(acc_va)
        dau = ""
        if l_va < best_loss:                             # giữ bản có loss val thấp nhất
            best_loss, best_ep = l_va, ep
            best_state = copy.deepcopy(model.state_dict())   # bản sao độc lập, không phải tham chiếu
            dau = " *"
        print(f"Epoch {ep:2d} | train {l_tr:.4f} | val {l_va:.4f} | val acc {acc_va * 100:.2f}% | "
              f"{time.time() - t0:.1f}s{dau}")

    model.load_state_dict(best_state)                    # quay về epoch tốt nhất rồi mới đo test
    l_te, acc_te = danh_gia(model, dl_te, loss_fn, device)
    print(f"Epoch tốt nhất {best_ep} | test loss {l_te:.4f} | test acc {acc_te * 100:.2f}%")

    os.makedirs("results", exist_ok=True)
    tag = f"{a.data}_n{len(Xtr)}"
    torch.save({k: v.cpu() for k, v in best_state.items()}, f"results/mlp_{tag}.pt")   # lưu ở CPU
    ve_loss(hist, best_ep, f"results/loss_curve_{tag}.png", f"MLP H={a.d_hidden}, n_train={len(Xtr)}")
    with open(f"results/metrics_{tag}.json", "w") as f:
        json.dump({"args": vars(a), "device": str(device), "best_epoch": best_ep,
                   "test_acc": acc_te, "test_loss": l_te, "history": hist}, f, indent=2)
    print(f"Đã lưu results/mlp_{tag}.pt, results/loss_curve_{tag}.png, results/metrics_{tag}.json")

if __name__ == "__main__":
    main()
```

Năm điểm cần hiểu trước khi chạy:

- **`forward` trả logits.** `nn.CrossEntropyLoss` tự làm softmax bên trong. Thêm softmax vào model là softmax hai lần.
- **Mỗi batch phải `.to(device)`.** Model đã ở `device`, dữ liệu từ `DataLoader` vẫn ở CPU.
- **Hai công tắc khi đánh giá:** `model.eval()` và `torch.no_grad()` (Bài giảng 1, mục 8). MLP này không có Dropout, nhưng giữ thói quen đúng ngay từ đầu.
- **`copy.deepcopy(model.state_dict())`.** `state_dict()` trả về tham chiếu tới tensor đang train. Không sao chép thì “bản tốt nhất” bị ghi đè ở các epoch sau.
- **Lưu ở CPU.** `v.cpu()` trước khi `torch.save`, để file `.pt` tạo trên PC mở được trên Mac và ngược lại.

**Chạy thử nhanh trước** (vài giây, không cần tải MNIST): `python mlp_torch.py --data digits --epochs 30 --batch 32`. Test trên digits nên nằm cùng vùng với bản numpy ở bước 2 (khoảng 95–98%). Nếu chạy không lỗi, chuyển sang bước 6.

**Tự kiểm tra:**

- Dòng đầu in đúng device của máy: `cuda` trên PC, `mps` trên Mac.
- Dòng thứ hai với MNIST in `tham số 101770`, khớp với số đã tính tay ở Bài giảng 1 mục 5.

### Bước 6 — Train Lab 2b trên MNIST và đọc đồ thị overfitting

**Mục tiêu:** chạy cấu hình chính trên MNIST thật, đạt ≥ 97% test. Sau đó chạy thêm một cấu hình chỉ có 5.000 ảnh train để thấy overfitting rõ hơn, rồi chỉ ra epoch bắt đầu overfitting trên cả hai đồ thị.

**Chạy:**

```bash
python mlp_torch.py                              # cấu hình chính: 55.000 ảnh train, 20 epoch
python mlp_torch.py --n_train 5000 --epochs 30   # ít dữ liệu: ép overfitting
```

Mỗi lệnh lưu ba file có tên theo cấu hình, nên hai lần chạy không ghi đè nhau: `results/loss_curve_mnist_n55000.png`, `results/metrics_mnist_n55000.json`, `results/mlp_mnist_n55000.pt` (và bộ `_n5000` tương ứng).

**Kết quả kỳ vọng** (chưa chạy được MNIST ở máy soạn bài, nên ghi dạng khoảng):

- Cấu hình chính: test thường khoảng 97–98%. Dấu `*` cuối dòng đánh dấu epoch có loss val thấp nhất tính đến lúc đó.
- Cấu hình 5.000 ảnh: loss train xuống rất gần 0, loss val có một đáy rồi đi ngang hoặc đi lên. Test thấp hơn cấu hình chính vài điểm phần trăm.

**Cách đọc đồ thị.** Điểm bắt đầu overfitting là ngay sau epoch có loss val thấp nhất, tức đường dọc nét đứt trên ảnh. Từ đó loss train vẫn giảm nhưng loss val thôi giảm. Hãy nhìn loss val, không chỉ acc val: model có thể vẫn đoán đúng thêm vài ảnh nhưng ngày càng “tự tin sai” ở các ảnh đoán trượt, nên loss val tăng trước accuracy.

MNIST khá dễ, và AdamW có `weight_decay=0.01`. Vì vậy với đủ 55.000 ảnh, đường val thường gần như nằm ngang chứ không vọt lên. Đó là lý do có lần chạy 5.000 ảnh.

**Kết quả đã chạy thật trên digits** (khi soạn bài, bằng bản numpy tương đương `mlp_torch.py`: khởi tạo kiểu `nn.Linear`, AdamW lr 0,001, weight\_decay 0,01, batch 32, giữ bản có loss val thấp nhất; chỉ 100 ảnh train, 100 epoch; bỏ bớt các epoch giữa):

```text
epoch   1 | train 2.2764 | val 2.1915 | val acc 19.00%
epoch  20 | train 0.5802 | val 0.7123 | val acc 86.50%
epoch  40 | train 0.1815 | val 0.3913 | val acc 90.00%
epoch  60 | train 0.0776 | val 0.3257 | val acc 92.00%
epoch  87 | train 0.0364 | val 0.2981 | val acc 92.00%   <- loss val thấp nhất
epoch 100 | train 0.0274 | val 0.3021 | val acc 91.50%
Epoch tốt nhất 87 | test acc 89.56%
```

Cuối cùng loss train nhỏ hơn loss val khoảng 11 lần: model đã thuộc 100 ảnh train. Sau epoch 87, loss val nhích lên trong khi loss train vẫn giảm. Đó là overfitting, dù nhẹ. Cùng code với đủ 1.300 ảnh train digits (30 epoch) cho test 97,98%.

Ghi kết quả vào bảng này trong README:

| Cấu hình | Epoch tốt nhất | Test acc (%) | Test loss | Giây/epoch |
| --- | --- | --- | --- | --- |
| 55.000 ảnh, 20 epoch |  |  |  |  |
| 5.000 ảnh, 30 epoch |  |  |  |  |

**Tự kiểm tra:**

- Test ≥ 97% ở cấu hình chính.
- `best_epoch` trong file metrics trùng với đường dọc trên ảnh và với dòng `*` cuối cùng trong log.
- Viết được một câu giải thích vì sao ít dữ liệu thì overfitting đến sớm hơn: ít ảnh hơn thì model dễ học thuộc từng ảnh hơn là học quy luật chung.

### Bước 7 — Nạp lại state\_dict và đo lại (kiem\_tra\_pt.py)

**Mục tiêu:** chứng minh file `.pt` đã lưu đủ để dùng lại. Tạo model mới cùng kiến trúc, đổ số vào, đo lại test, so với con số lúc train (Bài giảng 1, mục 9). Script dùng lại `MLP`, `tao_loader`, `danh_gia` của `mlp_torch.py`; import không chạy train vì `main()` nằm sau `if __name__ == "__main__"`.

```python
# kiem_tra_pt.py — nạp lại state_dict đã lưu, đo lại test, so với metrics lúc train
import json, sys
import torch
from torch import nn
from data import tai
from device import get_device
from mlp_torch import MLP, tao_loader, danh_gia

tag = sys.argv[1] if len(sys.argv) > 1 else "mnist_n55000"
device = get_device()
with open(f"results/metrics_{tag}.json") as f:
    m = json.load(f)
state = torch.load(f"results/mlp_{tag}.pt", map_location=device, weights_only=True)
d_hidden, d_in = state["fc1.weight"].shape          # weight của nn.Linear có shape (out, in)
model = MLP(d_in=d_in, d_hidden=d_hidden).to(device)  # cùng kiến trúc rồi mới đổ số vào
model.load_state_dict(state)

_, _, Xte, yte = tai(m["args"]["data"])
l_te, acc_te = danh_gia(model, tao_loader(Xte, yte, 1000, shuffle=False), nn.CrossEntropyLoss(), device)
print(f"Nạp lại {tag}: test loss {l_te:.4f} | test acc {acc_te * 100:.2f}%")
print(f"Lúc train      : test loss {m['test_loss']:.4f} | test acc {m['test_acc'] * 100:.2f}%")
assert abs(acc_te - m["test_acc"]) < 1e-3, "accuracy lệch quá 0,1% — kiểm lại cách lưu/nạp"
print("ĐẠT")
```

**Chạy:** `python kiem_tra_pt.py` (mặc định `mnist_n55000`), hoặc `python kiem_tra_pt.py mnist_n5000`. Sau lần chạy thử ở bước 5 thì dùng `python kiem_tra_pt.py digits_n1300`.

**Kết quả kỳ vọng:** hai dòng in cùng test acc và cùng test loss đến 4 chữ số, dòng cuối `ĐẠT`. Phần PyTorch chưa chạy được ở máy soạn bài. Khi soạn, ý tưởng này được kiểm bằng bản numpy: nạp lại `results/mlp_numpy_digits.npz` của bước 2 cho đúng test loss 0,0848 và accuracy 97,31% như lúc train.

**Tự kiểm tra:**

- File `.pt` tạo trên PC nạp được trên Mac và ngược lại, vì bước 5 đã lưu tensor ở CPU và ở đây có `map_location`.
- Cùng một máy thì accuracy trùng hẳn. Nạp trên device khác (cuda sang mps hoặc cpu), vài ảnh sát ranh giới có thể đổi nhãn do sai số làm tròn. Vì vậy assert cho lệch tối đa 0,1% (10 ảnh trên 10.000).
- Đổi `d_hidden` sai (ví dụ gõ cứng 64) thì `load_state_dict` báo `size mismatch`. Đó là bằng chứng state\_dict chỉ lưu số, không lưu kiến trúc.

### Bước 8 — README và commit

**Mục tiêu:** người khác đọc README là chạy lại được và thấy số đo thật của bạn. Đây là điều kiện thứ hai của cổng 1. `week06/README.md` cần có:

1. Máy, device, phiên bản Python và PyTorch (dòng đầu mà `mlp_torch.py` in ra).
2. Lệnh chạy từng file, theo thứ tự bước 1 → 7.
3. Bảng số đo: Lab 2a (bảng ba cấu hình ở bước 4), gradcheck (bốn dòng sai lệch ở bước 3), Lab 2b (bảng hai cấu hình ở bước 6), dòng `ĐẠT` của bước 7.
4. Hai ảnh loss, chèn bằng Markdown: `![loss 55.000 ảnh](results/loss_curve_mnist_n55000.png)`. Ảnh PNG nhỏ nên được commit; chỉ file `.pt` bị `.gitignore` loại.
5. Ba đến năm câu nhận xét: epoch bắt đầu overfitting ở mỗi cấu hình; vì sao ít dữ liệu thì overfitting sớm hơn; so numpy với PyTorch về độ chính xác và giây/epoch.

```bash
git status                     # không được thấy data/, .venv/ hay file .pt
git add week06
git commit -m "week06: Lab 2a numpy, Lab 2b PyTorch, README có số đo"
```

**Tự kiểm tra:** clone repo sang một thư mục khác, làm theo README. Nếu chạy được đến bước 7 mà không phải hỏi gì thêm thì README đủ.

### Nếu bị kẹt

Các lỗi riêng của lab, xếp theo thứ tự bước. Lỗi chung của PyTorch (device, zero\_grad, eval, dtype nhãn…) nằm ở bảng “Lỗi thường gặp” cuối phần Bài tập. Chỗ nào ghi “digits” là đã chạy thật khi soạn bài.

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Bước 1 dừng với `RuntimeError: OpenML cũng không tải được` | Cả torchvision và OpenML đều không tải được: mất mạng, hoặc mạng chặn máy chủ tải. Dòng in trước đó ghi lý do lỗi của torchvision | Thử lại khi có mạng; trong lúc chờ thì chạy mọi bước với `--data digits` |
| Accuracy khoảng 10% hoặc vượt 100%, nhưng không báo lỗi | Nhãn có shape (N, 1) thay vì (N,). `Z.argmax(axis=1) == y` bị broadcast thành ma trận (N, N). Digits: tính bằng .mean() ra 10,2% thay vì 97,3%; danh\_gia của Lab 2a (chia cho N) in 3032%. Nếu nhãn (N, 1) cả lúc train thì loss thành inf ở epoch 1 rồi nan | `y = y.reshape(-1)` ngay khi tải; thêm `assert y.ndim == 1` trong `data.py` |
| Loss train in `inf` hoặc `nan` ở epoch 1, sau đó accuracy kẹt quanh 10% | Learning rate quá lớn, logits nổ. Digits với lr 5,0: test 11,45% | Giảm lr 10 lần rồi chạy lại (xem Bài 10) |
| Loss gần như đứng yên qua các epoch ở Lab 2a | Viết `p = p - a.lr * g` (tạo biến mới, trọng số không đổi), hoặc lr quá nhỏ | Dùng `p -= a.lr * g`; thử lr 0,1 trước khi thử lr nhỏ hơn |
| Nạp “model tốt nhất” nhưng test giống hệt model epoch cuối | Lưu `best_state = model.state_dict()`: chỉ là tham chiếu, bị các epoch sau ghi đè | `copy.deepcopy(model.state_dict())` như code bước 5 |
| README báo 98,4% nhưng chạy lại theo cách khác chỉ được 98,0% | Đã chọn epoch, H hoặc lr theo test, nên con số đã “chọn đẹp” (rò rỉ test) | Chọn mọi thứ theo loss val; test chỉ đo một lần ở cuối |
| `size mismatch for fc1.weight` khi chạy bước 7 | Model mới tạo với `d_hidden` hoặc `d_in` khác lúc train | Lấy shape từ chính `state["fc1.weight"]` như `kiem_tra_pt.py`, đừng gõ cứng |

## Bài tập có lời giải

Mười hai bài, từ Dễ đến Khó. Làm trên giấy trước, rồi mới xem lời giải. Bài 7, 8, 10, 11 và 12 có thêm code NumPy, chạy trên CPU. Đoạn code PyTorch trong lời giải là để bạn tự chạy trên máy mình (Mac hoặc PC). Mọi con số đã được kiểm lại bằng Python. Quy ước: 1 GB = 10⁹ byte.

### Bài 1 (Dễ) — Shape của tensor

Cho `x = torch.arange(6).reshape(2, 3)`, tức x = \[\[0, 1, 2\], \[3, 4, 5\]\]. Không chạy code, hãy viết shape (và giá trị nếu ngắn) của: (a) `x.sum(dim=0)`; (b) `x.sum(dim=1, keepdim=True)`; (c) `x @ x.T`; (d) `x.T @ x`; (e) `x.unsqueeze(0)`; (f) `x.view(-1)`; (g) `x[:, 1]`.

**Lời giải.**

1. `dim=0` là cộng dọc theo hàng, trục 0 biến mất: \[0+3, 1+4, 2+5\] = \[3, 5, 7\], shape (3,).
2. `dim=1` cộng theo từng hàng: \[\[3\], \[12\]\]. `keepdim=True` giữ trục đã cộng với độ dài 1, nên shape (2, 1) chứ không phải (2,).
3. (2, 3) @ (3, 2) → (2, 2). Giá trị \[\[5, 14\], \[14, 50\]\], như ví dụ ở Bài giảng 1.
4. (3, 2) @ (2, 3) → (3, 3). Hai phép nhân cùng dữ liệu nhưng khác thứ tự cho shape khác nhau.
5. Thêm một trục độ dài 1 ở đầu: (1, 2, 3). Đây là cách biến một mẫu thành "batch 1 mẫu".
6. `-1` nghĩa là "tự suy ra": 2 × 3 = 6, shape (6,).
7. Lấy cột 1 của mọi hàng: \[1, 4\], shape (2,). Chỉ số đơn làm mất trục đó.

Quy tắc nhớ: phép rút gọn (sum, mean, max) theo trục nào thì trục đó biến mất, trừ khi `keepdim=True`. Nhân ma trận (a, b) @ (b, c) → (a, c), hai số trong cùng phải bằng nhau.

### Bài 2 (Dễ) — dtype và bộ nhớ

Một ma trận trọng số shape (4096, 4096), cỡ một lớp `q_proj` của model 7B. (a) Có bao nhiêu phần tử? (b) Tốn bao nhiêu byte ở float32, bfloat16, int8? (c) Dự đoán `torch.tensor(1.003, dtype=torch.bfloat16).item()` và bản float16.

**Lời giải.**

1. 4096 × 4096 = 16.777.216 phần tử.
2. float32: 16.777.216 × 4 = 67.108.864 byte ≈ 67,1 MB. bfloat16: × 2 = 33.554.432 byte ≈ 33,6 MB. int8: × 1 = 16.777.216 byte ≈ 16,8 MB. Trong PyTorch, `t.element_size()` cho số byte mỗi phần tử, `t.numel() * t.element_size()` cho tổng.
3. Gần 1,0, bf16 có bước 2⁻⁷ = 0,0078125. 0,003 / 0,0078125 = 0,384 bước, làm tròn về 0 bước, nên ra **1.0**. float16 có bước 2⁻¹⁰ = 0,0009765625. 0,003 / 0,0009765625 = 3,072 bước, làm tròn về 3 bước: 1 + 3 × 2⁻¹⁰ = **1.0029296875**.

Bài học: bf16 tiết kiệm một nửa bộ nhớ so với fp32 nhưng chỉ giữ khoảng 2–3 chữ số có nghĩa. Thay đổi nhỏ như 0,3% có thể biến mất hẳn. Đó là lý do khi train vẫn giữ bản sao trọng số fp32 (Bài giảng 2, mục 7).

### Bài 3 (Dễ) — Cộng dồn gradient và zero\_grad

Dùng lại ví dụ Bài giảng 1: L = (w·x + b − t)², w = 2, x = 3, b = 1, t = 10. (a) Gọi forward rồi `backward()` hai lần liền, không `zero_grad()`. `w.grad` và `b.grad` bằng bao nhiêu? (b) Sau đó gọi `optimizer.step()` với SGD, lr = 0,01. w mới là bao nhiêu, so với đúng ra phải là bao nhiêu?

**Lời giải.**

1. Một lần backward: dL/dw = 2(y − t) × x = 2 × (−3) × 3 = −18; dL/db = −6. `backward()` **cộng** vào `.grad`, nên sau hai lần: `w.grad` = −36, `b.grad` = −12.
2. step dùng gradient đã cộng dồn: w = 2 − 0,01 × (−36) = 2,36; b = 1 − 0,01 × (−12) = 1,12. Đúng ra (một lần backward) phải là w = 2,18, b = 1,06. Bước đi dài gấp đôi, tương đương learning rate gấp đôi. Trong vòng lặp train thật, gradient cộng dồn qua hàng trăm bước nên loss dao động hoặc nổ.

```python
import torch
w = torch.tensor(2.0, requires_grad=True)
b = torch.tensor(1.0, requires_grad=True)
for lan in range(2):
    L = (w * 3 + b - 10) ** 2       # forward lại mỗi lần
    L.backward()
    print(lan + 1, w.grad.item(), b.grad.item())
# Kết quả mong đợi:
# 1 -18.0 -6.0
# 2 -36.0 -12.0
```

Cộng dồn là cố ý, dùng cho gradient accumulation. Khi không cố ý, luôn gọi `optimizer.zero_grad()` trước mỗi `backward()`.

### Bài 4 (Vừa) — weight của nn.Linear có shape (out, in)

`lin = nn.Linear(3, 2)`. (a) Shape của `lin.weight` và `lin.bias`? (b) Gán weight = \[\[1, 0, −1\], \[2, 1, 0\]\], bias = \[0,5; −1\]. Tính `lin(x)` với x = \[\[1, 2, 3\]\]. (c) Bạn có W\_np shape (3, 2) từ bài numpy. Gán vào `lin.weight` thế nào? (d) Viết `x @ lin.weight` thì chuyện gì xảy ra?

**Lời giải.**

1. `weight` shape (2, 3) = (out, in). `bias` shape (2,).
2. nn.Linear tính y = x·Wᵀ + b. Mỗi hàng của weight cho một đầu ra. Đầu ra 1: 1×1 + 2×0 + 3×(−1) + 0,5 = −1,5. Đầu ra 2: 1×2 + 2×1 + 3×0 − 1 = 3. Vậy y = \[\[−1,5; 3\]\], shape (1, 2).
3. Chuyển vị: `lin.weight.data.copy_(torch.from_numpy(W_np.T))`. Khi so gradient cũng vậy: `lin.weight.grad.T` mới so được với dW\_np.
4. (1, 3) @ (2, 3): hai số trong cùng là 3 và 2, không khớp. PyTorch báo `RuntimeError: mat1 and mat2 shapes cannot be multiplied (1x3 and 2x3)`. Cách đúng là `lin(x)` hoặc `x @ lin.weight.T + lin.bias`.

```latex
y = x W^{\top} + b, \qquad W \in \mathbb{R}^{\text{out} \times \text{in}}
```

Lỗi nguy hiểm hơn là khi in = out (ma trận vuông). Quên chuyển vị thì không báo lỗi shape, chỉ ra số sai.

### Bài 5 (Vừa) — Đếm số tham số MLP

(a) Đếm tham số của MLP trong tutorial PyTorch: 784 → 512 → 512 → 10. (b) Bộ nhớ trọng số ở fp32? (c) Bộ nhớ train với AdamW, 16 byte/tham số? (d) So với MLP 784 → 256 → 10 của Lab 2.

**Lời giải.**

Mỗi Linear(in, out) có in × out trọng số cộng out bias. ReLU không có tham số.

| Lớp | Phép tính | Tham số |
| --- | --- | --- |
| Linear(784, 512) | 784 × 512 + 512 | 401.920 |
| Linear(512, 512) | 512 × 512 + 512 | 262.656 |
| Linear(512, 10) | 512 × 10 + 10 | 5.130 |
| Tổng |  | 669.706 |

1. Tổng 669.706 tham số.
2. fp32: 669.706 × 4 = 2.678.824 byte ≈ 2,68 MB.
3. AdamW: 669.706 × 16 = 10.715.296 byte ≈ 10,7 MB. Vẫn rất nhỏ so với 8 GB.
4. 784 → 256 → 10: 784 × 256 + 256 = 200.960; 256 × 10 + 10 = 2.570; tổng 203.530. Lớp đầu chiếm 98,7% vì đầu vào 784 chiều. Kiểm bằng code: `sum(p.numel() for p in model.parameters())`.

### Bài 6 (Vừa) — eval, no\_grad và Dropout

Một model có `nn.Dropout(p=0.2)` ngay sau ReLU. Giả sử đầu vào của Dropout là \[5, 5, 5, 5, 5\]. (a) Ở `model.train()`, mỗi phần tử ra giá trị nào, kỳ vọng bao nhiêu? (b) Ở `model.eval()`? (c) Điền bảng 4 tổ hợp: Dropout có bật không, autograd có ghi đồ thị không? (d) Đánh giá val mà quên `model.eval()` thì triệu chứng là gì?

**Lời giải.**

1. Mỗi phần tử bị đặt về 0 với xác suất 0,2. Phần còn lại nhân 1 / (1 − 0,2) = 1,25, thành 5 × 1,25 = 6,25. Kỳ vọng: 0,8 × 6,25 + 0,2 × 0 = 5, đúng bằng đầu vào. Một kết quả có thể: \[6,25; 0; 6,25; 6,25; 6,25\].
2. Dropout không làm gì: ra \[5, 5, 5, 5, 5\].
3. Hai công tắc độc lập:

| Tổ hợp | Dropout | Ghi đồ thị | Dùng khi |
| --- | --- | --- | --- |
| `train()`, không `no_grad` | Bật | Có | Train |
| `train()`, trong `no_grad` | Bật | Không | Hầu như không dùng |
| `eval()`, không `no_grad` | Tắt | Có | Cần gradient theo đầu vào khi đánh giá (hiếm) |
| `eval()`, trong `no_grad` | Tắt | Không | Đánh giá val/test, sinh văn bản |

4. Dropout vẫn tắt ngẫu nhiên nơ-ron. Accuracy val thấp hơn thật, và chạy hai lần trên cùng dữ liệu cho hai kết quả khác nhau. Nếu chỉ quên `no_grad` thì số vẫn đúng nhưng tốn bộ nhớ lưu đồ thị.

### Bài 7 (Khó) — Backward tay của softmax-CE cho một batch

Batch 2 mẫu, 3 lớp. Logits Z = \[\[1, 2, 0\], \[0, 0, 0\]\], nhãn y = \[1, 2\]. Loss là **trung bình** cross-entropy trên batch (mặc định của `F.cross_entropy`). (a) Tính P, loss từng mẫu và loss trung bình. (b) Tính dZ. (c) Kiểm dZ bằng sai phân hữu hạn.

**Lời giải.**

1. Mẫu 1: e¹ = 2,7183; e² = 7,3891; e⁰ = 1; tổng 11,1073. P₁ = \[0,2447; 0,6652; 0,0900\]. Loss = −ln 0,6652 = 0,4076. Mẫu 2: ba logit bằng nhau nên P₂ = \[1/3; 1/3; 1/3\]. Loss = ln 3 = 1,0986. Trung bình: (0,4076 + 1,0986) / 2 = 0,7531.
2. Công thức có chia B vì loss lấy trung bình:

```latex
dZ = \frac{1}{B}\left(P - Y\right), \qquad B = 2
```

Mẫu 1: (P₁ − \[0, 1, 0\]) / 2 = \[0,2447; −0,3348; 0,0900\] / 2 = \[0,1224; −0,1674; 0,0450\]. Mẫu 2: (P₂ − \[0, 0, 1\]) / 2 = \[0,1667; 0,1667; −0,3333\]. Mỗi hàng có tổng 0, dùng để tự kiểm.

3. Code kiểm:

```python
import numpy as np

Z = np.array([[1.0, 2.0, 0.0], [0.0, 0.0, 0.0]])
y = np.array([1, 2])
B = len(y)

def ce_mean(Z):                                   # log-sum-exp, ổn định số
    m = Z.max(axis=1, keepdims=True)
    lse = m[:, 0] + np.log(np.exp(Z - m).sum(axis=1))
    return (lse - Z[np.arange(B), y]).mean()

P = np.exp(Z - Z.max(axis=1, keepdims=True))
P /= P.sum(axis=1, keepdims=True)
dZ = (P - np.eye(3)[y]) / B                       # công thức
num = np.zeros_like(Z)
for i in np.ndindex(Z.shape):
    Zp, Zm = Z.copy(), Z.copy()
    Zp[i] += 1e-6; Zm[i] -= 1e-6
    num[i] = (ce_mean(Zp) - ce_mean(Zm)) / 2e-6
print("loss =", round(ce_mean(Z), 4))
print("dZ =", dZ.round(4).tolist())
print(f"sai lệch lớn nhất = {np.abs(num - dZ).max():.1e}")
```

Kết quả (đã chạy, numpy 2.x):

```text
loss = 0.7531
dZ = [[0.1224, -0.1674, 0.045], [0.1667, 0.1667, -0.3333]]
sai lệch lớn nhất = 8.7e-11
```

Quên chia B thì mọi gradient lớn gấp 2. Với batch 128, gấp 128 lần.

### Bài 8 (Khó) — Khởi tạo He

Lớp ẩn có D\_in = 256. (a) Tính độ lệch chuẩn của khởi tạo He. (b) `nn.Linear` mặc định dùng phân phối đều U(−1/√D, 1/√D). Độ lệch chuẩn là bao nhiêu? (c) Xếp 10 lớp Linear(256, 256) + ReLU, đầu vào có độ lớn 1. Dự đoán độ lớn activation ở lớp 10 với mỗi cách khởi tạo, rồi chạy thử.

**Lời giải.**

1. std = √(2 / 256) = √0,0078125 = 0,0884.
2. Phân phối đều trên \[−a, a\] có std = a / √3. Với a = 1/√256 = 0,0625: std = 0,0625 / 1,732 = 0,0361. Nhỏ hơn He khoảng 2,45 lần.
3. Qua một lớp, bình phương trung bình của activation nhân với D × Var(W) × ½ (ReLU giữ một nửa). He: 256 × (2/256) × ½ = 1, giữ nguyên. Mặc định: 256 × (1/(3 × 256)) × ½ = 1/6, nên độ lớn nhân √(1/6) = 0,408 mỗi lớp. Sau 10 lớp: 0,408¹⁰ ≈ 1,3 × 10⁻⁴.

```latex
\mathbb{E}[h_{\text{ra}}^2] = D \cdot \mathrm{Var}(W) \cdot \tfrac{1}{2} \cdot \mathbb{E}[h_{\text{vào}}^2], \qquad \text{He: } \mathrm{Var}(W) = \frac{2}{D}
```

```python
import numpy as np

rng = np.random.default_rng(0)
D, L = 256, 10
X = rng.normal(size=(1000, D))                     # 1000 mẫu, std = 1
cach = {
    "He N(0, 2/D)":      lambda: rng.normal(0, np.sqrt(2 / D), size=(D, D)),
    "U(±1/√D) mặc định": lambda: rng.uniform(-1 / np.sqrt(D), 1 / np.sqrt(D), size=(D, D)),
}
for ten, tao_W in cach.items():
    h, rms = X, []
    for _ in range(L):
        h = np.maximum(h @ tao_W(), 0)               # Linear không bias + ReLU
        rms.append(np.sqrt((h ** 2).mean()))         # độ lớn trung bình
    print(f"{ten:>18}: lớp 1 = {rms[0]:.3f}, lớp 5 = {rms[4]:.3g}, lớp 10 = {rms[9]:.3g}")
```

Kết quả (đã chạy, numpy 2.x):

```text
      He N(0, 2/D): lớp 1 = 1.006, lớp 5 = 1.02, lớp 10 = 1.08
 U(±1/√D) mặc định: lớp 1 = 0.408, lớp 5 = 0.0123, lớp 10 = 0.000144
```

Khớp dự đoán. Với MLP 2 lớp của Lab 2, cách mặc định vẫn train tốt vì tín hiệu chỉ qua một lớp ẩn. Mạng sâu thì cần He hoặc chuẩn hoá (LayerNorm, gặp ở Phần 1).

### Bài 9 (Khó) — Ngân sách 16 byte mỗi tham số

RTX 5060 có 8 GB. Giả sử chừa 2 GB cho activation và CUDA context. (a) Full fine-tune với AdamW + mixed precision (16 byte/tham số) được model tối đa bao nhiêu tham số? (b) Nếu train thuần fp32 với Adam (trọng số 4 + gradient 4 + m 4 + v 4) thì sao? (c) Model 1B, đóng băng trọng số gốc ở bf16, chỉ train 20 triệu tham số thêm vào (kiểu LoRA). Cần bao nhiêu bộ nhớ cho trạng thái model?

**Lời giải.**

1. (8 − 2) GB = 6 × 10⁹ byte. 6 × 10⁹ / 16 = 375 triệu tham số. Model 1B (cần 16 GB) không full fine-tune được trên máy này.
2. Thuần fp32 cũng 4 + 4 + 4 + 4 = 16 byte, nên giới hạn vẫn là 375 triệu. Mixed precision không giảm bộ nhớ trạng thái; lợi ích của nó là tính nhanh hơn và activation nhỏ hơn (lưu ở 2 byte).
3. Trọng số đóng băng không cần gradient, không cần m, v: 10⁹ × 2 = 2 GB. Phần train thêm: 20 × 10⁶ × 16 = 0,32 GB. Tổng 2,32 GB, còn chỗ cho activation. Đây là lý do chặng sau dùng LoRA/QLoRA.

```latex
\text{Số tham số tối đa} = \frac{\text{Bộ nhớ dành cho model (byte)}}{\text{byte mỗi tham số}} = \frac{6 \times 10^{9}}{16} = 3{,}75 \times 10^{8}
```

### Bài 10 (Vừa) — Quét learning rate

Chạy Lab 2a trên digits với lr ∈ {0,01; 0,1; 1,0; 5,0}, mỗi lr 3 epoch, batch 32: `python mlp_numpy.py --data digits --epochs 3 --batch 32 --lr 0.01` (rồi đổi lr). (a) Trước khi chạy, đoán lr nào học chậm, lr nào nổ. (b) Mô tả loss trong từng trường hợp. (c) Chọn lr nào, dựa vào số nào?

**Lời giải.** Kết quả đã chạy (numpy 2.5, seed 0):

| lr | Loss train epoch 1 | Loss val epoch 3 | Acc val epoch 3 | Test acc |
| --- | --- | --- | --- | --- |
| 0,01 | 2,2863 | 0,8677 | 79,00% | 82,83% |
| 0,1 | 0,9551 | 0,1724 | 97,00% | 95,29% |
| 1,0 | 1,5514 | 0,1497 | 96,00% | 97,31% |
| 5,0 | inf | 2,4095 | 9,50% | 11,45% |

1. lr 0,01 học đều nhưng chậm: sau 3 epoch loss val vẫn 0,87. Cho thêm epoch thì vẫn tới, chỉ tốn thời gian.
2. lr 0,1 giảm nhanh và êm ngay từ epoch 1.
3. lr 1,0 có loss epoch 1 cao hơn lr 0,1 (1,55 so với 0,96): bước đi quá dài nên loss nảy lúc đầu, rồi mới ổn. Nó đang ở sát ngưỡng nổ.
4. lr 5,0 nổ ngay: logits quá lớn, loss train ra inf, model kẹt ở mức đoán bừa (\~10%). Chương trình không dừng và không báo lỗi, chỉ in một cảnh báo RuntimeWarning (divide by zero).

Chọn theo loss val, không theo test. Sau 3 epoch, lr 1,0 nhỉnh hơn lr 0,1 một chút (0,150 so với 0,172). Nhưng epoch 1 cho thấy nó kém ổn định, nên lựa chọn an toàn là 0,1, đúng mặc định của Lab 2a. Quy tắc thực hành: quét theo bội 10, lấy lr lớn nhất mà loss vẫn giảm đều từ epoch đầu.

### Bài 11 (Khó) — Weight decay (L2) cho Lab 2a

Thêm vào loss của Lab 2a số hạng phạt (λ/2)(‖W1‖² + ‖W2‖²), trong đó ‖W‖² là tổng bình phương mọi phần tử. (a) Gradient của W1, b1, W2, b2 đổi thế nào? (b) Viết một bước SGD dưới dạng W ← (hệ số)·W − η·dW. Với η = 0,1, λ = 0,001, hệ số bằng bao nhiêu? So với AdamW mặc định của Lab 2b. (c) Gradcheck với λ = 0,1. (d) Train 100 ảnh digits, 200 epoch, so loss val với λ ∈ {0; 0,001; 0,01}.

**Lời giải.**

1. Đạo hàm của (λ/2)‖W‖² theo W là λW. Vậy dW1 cộng thêm λW1, dW2 cộng thêm λW2. Bias thường không bị phạt, nên db1, db2 giữ nguyên.
2. W − η(dW + λW) = (1 − ηλ)W − η·dW. Hệ số 1 − 0,1 × 0,001 = 0,9999: mỗi bước trọng số bị co 0,01% trước khi trừ gradient. Đó là lý do gọi là weight decay (co trọng số). AdamW của Lab 2b co trực tiếp với hệ số 1 − lr × weight\_decay = 1 − 0,001 × 0,01 = 0,99999, tách riêng khỏi gradient. Phải tách vì Adam chia gradient cho √v: nếu để λW trong gradient thì phần phạt cũng bị chia, không còn là “co đều” nữa.
3. và 4. Code:

```python
# bai11_l2.py — L2 (weight decay) cho Lab 2a: sửa gradient, gradcheck, so loss val
import numpy as np
from data import tai, chia_val
from mlp_numpy import khoi_tao, forward, softmax_ce, backward, danh_gia

def loss_va_grad(params, X, y, lam):
    A1, H, Z = forward(X, *params)
    loss, dZ = softmax_ce(Z, y)
    W1, W2 = params[0], params[2]
    loss = loss + lam / 2 * ((W1 ** 2).sum() + (W2 ** 2).sum())   # bias không bị phạt
    dW1, db1, dW2, db2 = backward(X, A1, H, W2, dZ)
    return loss, [dW1 + lam * W1, db1, dW2 + lam * W2, db2]       # chỉ cộng λW vào W

# (c) gradcheck với λ = 0,1 trên mạng tí hon, float64
rng = np.random.default_rng(0)
X = rng.normal(size=(6, 5)); y = rng.integers(0, 3, size=6)
P = khoi_tao(5, 4, 3, rng, dtype=np.float64)
P[1] = rng.normal(0, 0.1, size=4); P[3] = rng.normal(0, 0.1, size=3)
lam = 0.1
_, grads = loss_va_grad(P, X, y, lam)
for name, p, g in zip(["W1", "b1", "W2", "b2"], P, grads):
    num = np.zeros_like(p)
    for i in np.ndindex(p.shape):
        old = p[i]
        p[i] = old + 1e-6; lp = loss_va_grad(P, X, y, lam)[0]
        p[i] = old - 1e-6; lm = loss_va_grad(P, X, y, lam)[0]
        p[i] = old
        num[i] = (lp - lm) / 2e-6
    print(f"{name} sai lệch = {np.abs(num - g).max():.1e}")

# (d) ít dữ liệu train (digits, 100 ảnh), 200 epoch SGD lr 0,1, so 3 giá trị λ
Xtr, ytr, Xte, yte = tai("digits")
(Xtr, ytr), (Xva, yva) = chia_val(Xtr, ytr, n_val=200, seed=0)
Xtr, ytr = Xtr[:100], ytr[:100]
for lam in [0.0, 1e-3, 1e-2]:
    rng = np.random.default_rng(0)
    P = khoi_tao(64, 128, 10, rng)
    for ep in range(200):
        idx = rng.permutation(len(Xtr))
        for i in range(0, len(Xtr), 32):
            b = idx[i:i + 32]
            _, g = loss_va_grad(P, Xtr[b], ytr[b], lam)
            for p, gi in zip(P, g):
                p -= 0.1 * gi
    l_tr, _ = danh_gia(P, Xtr, ytr)
    l_va, acc_va = danh_gia(P, Xva, yva)
    print(f"λ = {lam:<6} | loss train {l_tr:.4f} | loss val {l_va:.4f} | acc val {acc_va * 100:.1f}% "
          f"| ‖W1‖ = {np.linalg.norm(P[0]):.2f}")
```

Kết quả (đã chạy, numpy 2.5; loss train chỉ tính phần cross-entropy):

```text
W1 sai lệch = 4.6e-10
b1 sai lệch = 4.7e-11
W2 sai lệch = 3.7e-10
b2 sai lệch = 1.1e-10
λ = 0.0    | loss train 0.0044 | loss val 0.3881 | acc val 91.0% | ‖W1‖ = 16.49
λ = 0.001  | loss train 0.0068 | loss val 0.3761 | acc val 91.0% | ‖W1‖ = 15.29
λ = 0.01   | loss train 0.0417 | loss val 0.3619 | acc val 89.5% | ‖W1‖ = 8.18
```

Gradcheck đạt (< 1e-6). λ càng lớn thì ‖W1‖ càng nhỏ, loss train tăng (model bớt thuộc bài) và loss val giảm từ 0,388 xuống 0,362. Acc val với λ = 0,01 lại thấp hơn 1,5 điểm, tức 3 ảnh trên 200, nằm trong nhiễu. Weight decay giúp ít khi dữ liệu nhỏ và không phải phép màu. LLM cũng train với AdamW có weight decay.

### Bài 12 (Khó) — Đề tự sinh để ôn trước khi thi lại

Viết `exam_random.py`: sinh ngẫu nhiên 100 đề, mỗi đề là một mạng 3 → 4 → 2 (ReLU, softmax-CE) với batch B ngẫu nhiên từ 1 đến 5. Dùng lại `forward`, `softmax_ce`, `backward` của Lab 2a, so gradient với sai phân trung tâm và assert sai lệch < 1e-6 cho cả 100 đề. Sau đó viết bản so với PyTorch.

**Lời giải.** B ngẫu nhiên là cố ý: với B = 1, code quên chia B vẫn qua, nên phải có B > 1 mới bắt được lỗi đó.

```python
# exam_random.py — đề tự sinh: 100 mạng ngẫu nhiên, so backward tự viết với sai phân trung tâm
import numpy as np
from mlp_numpy import forward, softmax_ce, backward

def mot_de(rng):
    B = int(rng.integers(1, 6))                          # batch 1..5 để kiểm cả việc chia B
    x = rng.normal(size=(B, 3))
    P = [rng.normal(size=(3, 4)), rng.normal(size=4), rng.normal(size=(4, 2)), rng.normal(size=2)]
    y = rng.integers(0, 2, size=B)
    return x, y, P

def sai_phan(x, y, P, eps=1e-6):
    num = []
    for p in P:
        g = np.zeros_like(p)
        for i in np.ndindex(p.shape):
            old = p[i]
            p[i] = old + eps; lp = softmax_ce(forward(x, *P)[2], y)[0]
            p[i] = old - eps; lm = softmax_ce(forward(x, *P)[2], y)[0]
            p[i] = old
            g[i] = (lp - lm) / (2 * eps)
        num.append(g)
    return num

rng = np.random.default_rng(0)
lon_nhat = 0.0
for lan in range(100):
    x, y, P = mot_de(rng)
    A1, H, Z = forward(x, *P)
    _, dZ = softmax_ce(Z, y)
    tay = backward(x, A1, H, P[2], dZ)
    for g_tay, g_so in zip(tay, sai_phan(x, y, P)):
        sai = np.abs(g_tay - g_so).max()
        assert sai < 1e-6, f"lần {lan}: sai lệch {sai:.1e}"
        lon_nhat = max(lon_nhat, sai)
print(f"100 đề, sai lệch lớn nhất = {lon_nhat:.1e}")
print("ĐẠT")
```

Kết quả (đã chạy, numpy 2.5):

```text
100 đề, sai lệch lớn nhất = 1.7e-09
ĐẠT
```

Thử phá: xóa `/ B` trong `softmax_ce` rồi chạy lại. Đã thử: dừng ngay ở đề đầu tiên với `AssertionError: lần 0: sai lệch 4.9e-01`.

Bản PyTorch thay `sai_phan` bằng autograd, chạy trên CPU với float64 như Phần B của đề cổng 1. Bản này chưa chạy ở máy soạn bài; nó tính cùng công thức với bản numpy đã kiểm ở trên:

```python
import torch
import torch.nn.functional as F

def bang_torch(x, y, P):
    T = [torch.tensor(p, dtype=torch.float64, requires_grad=True) for p in P]
    z = torch.relu(torch.tensor(x) @ T[0] + T[1]) @ T[2] + T[3]   # logits (B, 2)
    F.cross_entropy(z, torch.tensor(y)).backward()                # trung bình trên batch, như softmax_ce
    return [t.grad.numpy() for t in T]
```

Trong vòng lặp, gọi `bang_torch(x, y, P)` thay cho `sai_phan(x, y, P)`. Sai lệch kỳ vọng cỡ 1e-16, nhỏ hơn nhiều so với sai phân. Muốn luyện tính tay thì in một đề với B = 1, tự giải như Phần A, rồi so với máy.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `RuntimeError: Expected all tensors to be on the same device, but found at least two devices, cuda:0 and cpu!` | Đã `model.to(device)` nhưng batch dữ liệu vẫn ở CPU | Trong vòng lặp: `x, y = x.to(device), y.to(device)`; tensor mới tạo thì truyền `device=device` |
| Loss dao động, tăng dần hoặc ra `nan` sau vài chục bước | Quên `optimizer.zero_grad()`, gradient cộng dồn qua các bước (Bài 3) | Gọi `zero_grad()` mỗi bước, trước `backward()` |
| Accuracy val thấp hơn thật, chạy lại trên cùng dữ liệu ra số khác | Quên `model.eval()`, Dropout vẫn bật (Bài 6) | `model.eval()` + `torch.no_grad()` khi đánh giá; `model.train()` khi quay lại train |
| Bộ nhớ GPU tăng dần khi đánh giá hoặc sinh văn bản | Thiếu `torch.no_grad()`, autograd vẫn lưu đồ thị | Bọc phần đánh giá trong `with torch.no_grad():` |
| Loss giảm rất chậm, kẹt ở mức cao, không báo lỗi | Truyền `softmax(logits)` vào `F.cross_entropy`, softmax bị làm hai lần | Truyền logits thô; hàm tự làm log-softmax |
| `expected scalar type Long but found Float` khi tính loss | Nhãn là float hoặc one-hot | Nhãn là chỉ số lớp, `dtype=torch.long`, shape (B,) |
| `mat1 and mat2 shapes cannot be multiplied (1x3 and 2x3)` | Viết `x @ lin.weight`; weight của nn.Linear có shape (out, in) (Bài 4) | Dùng `lin(x)` hoặc `x @ lin.weight.T` |
| Số sai mà không báo lỗi khi chép trọng số numpy vào nn.Linear vuông | Quên chuyển vị W\_np (in, out) thành (out, in) | `lin.weight.data.copy_(torch.from_numpy(W_np.T))`; so gradient bằng `lin.weight.grad.T` |
| Gradient tự viết lớn gấp đúng B lần PyTorch | Quên chia B khi loss lấy trung bình (Bài 7) | `dZ = (P - Y) / B` |
| `torch.OutOfMemoryError: CUDA out of memory` | Batch quá lớn; model + optimizer không vừa 8 GB; giữ `loss` (cả đồ thị) trong list để vẽ | Tính trước 16 byte/tham số (Bài 9); giảm batch, dùng gradient accumulation; ghi log bằng `loss.item()` |
| `can't convert cuda:0 device type tensor to numpy` | Gọi `.numpy()` trên tensor ở GPU hoặc còn `requires_grad` | `t.detach().cpu().numpy()` |
| `Cannot convert a MPS Tensor to float64 dtype` trên Mac | MPS không hỗ trợ float64 | Phần so khớp gradient của bài kiểm tra chạy ở CPU, float64 |
| CUDA error: no kernel image is available for execution on the device trên PC RTX 5060 | Cài PyTorch < 2.7 hoặc bản cu126, không có kernel cho kiến trúc sm\_120 của RTX 50xx | Cài lại torch ≥ 2.11 từ PyPI (đã kèm CUDA 13.0); trên Windows lấy đúng lệnh ở pytorch.org/get-started. Kiểm: torch.cuda.get\_device\_capability(0) phải in (12, 0) |
| Sửa mảng numpy thì tensor cũng đổi theo (hoặc ngược lại), số thay đổi không rõ lý do | torch.from\_numpy(a) dùng chung bộ nhớ với a; torch.tensor(a) mới sao chép | Cần bản độc lập thì dùng torch.tensor(a) hoặc torch.from\_numpy(a).clone() |
| Lab 2b chạy trên GPU không nhanh hơn CPU bao nhiêu | Không phải lỗi: MLP quá nhỏ, phần lớn thời gian nằm ở DataLoader và việc chép từng batch sang GPU, không ở phép nhân ma trận | Bình thường với model cỡ này. Muốn thấy GPU nhanh hơn thì tăng batch, hoặc đưa cả tập lên GPU một lần (Bài giảng 1, mục 3) |

## Đề mẫu bài kiểm tra cổng 1

120 phút, 100 điểm. Đạt khi tổng ≥ 70 **và** Phần B chạy qua mọi assert (sai lệch < 1e-6). Được dùng giấy, máy tính bỏ túi và máy có Python, numpy, PyTorch. Không xem bài giảng hay đáp án. Không đạt thì ôn 2–3 ngày rồi làm lại với đề đổi số.

**Dữ kiện chung.** Mạng 2 lớp: 2 đầu vào, 2 nơ-ron ẩn ReLU, 2 lớp ra với softmax. Một mẫu x là vectơ hàng 1 × 2. W dùng quy ước numpy: shape (vào, ra).

```latex
z_1 = x W_1 + b_1, \quad h = \mathrm{ReLU}(z_1), \quad z_2 = h W_2 + b_2, \quad p = \mathrm{softmax}(z_2), \quad L = -\ln p_{y}
```

Số liệu:

```latex
x = \begin{bmatrix} 1 & 2 \end{bmatrix}, \quad W_1 = \begin{bmatrix} 1 & -1 \\ 0.5 & 0 \end{bmatrix}, \quad b_1 = \begin{bmatrix} 0 & 0.5 \end{bmatrix}

W_2 = \begin{bmatrix} 0.5 & -0.5 \\ 1 & 0.5 \end{bmatrix}, \quad b_2 = \begin{bmatrix} 0 & 0 \end{bmatrix}, \quad y = 1, \quad \eta = 0.1
```

Nhãn y = 1 là lớp thứ hai (đếm từ 0). L trùng với `F.cross_entropy(z2, y)` của PyTorch khi batch có 1 mẫu.

**Phần A — Tính tay (55 điểm, khoảng 55 phút).** Ghi từng bước và shape của mỗi đại lượng. Giữ 4 chữ số sau dấu phẩy.

- A1 (8 đ). Tính z₁ và h. Nơ-ron ẩn nào bị tắt?
- A2 (8 đ). Tính z₂, p và L.
- A3 (5 đ). Tính dL/dz₂. Kiểm tổng các phần tử.
- A4 (8 đ). Tính dL/dW₂ (shape 2 × 2) và dL/db₂.
- A5 (8 đ). Tính dL/dh và dL/dz₁. Giải thích vì sao một thành phần của dL/dz₁ bằng 0 dù thành phần tương ứng của dL/dh khác 0.
- A6 (8 đ). Tính dL/dW₁ (shape 2 × 2) và dL/db₁. Cột nào của dL/dW₁ toàn 0, vì sao?
- A7 (5 đ). Một bước gradient descent W ← W − η·dW với η = 0,1. Viết W₁, b₁, W₂, b₂ mới.
- A8 (5 đ). Forward lại với tham số mới. Loss mới bằng bao nhiêu? Giảm hay tăng?

**Phần B — Code (30 điểm, khoảng 45 phút).**

- B1 (12 đ). Viết `exam_numpy.py`: numpy float64, forward, backward dạng ma trận, một bước cập nhật như Phần A. In L, bốn gradient và loss sau bước cập nhật. Số phải trùng Phần A.
- B2 (12 đ). Viết `exam_torch.py`: PyTorch, `dtype=torch.float64`, trên CPU, `requires_grad=True` cho 4 tham số, loss bằng `F.cross_entropy` nhận logits, gọi `loss.backward()`. Với mỗi tham số, assert sai lệch tuyệt đối lớn nhất giữa gradient numpy và `.grad` nhỏ hơn 1e-6.
- B3 (6 đ). Dùng `torch.optim.SGD(lr=0.1)` làm một bước. Assert tham số sau cập nhật khớp bản numpy (sai lệch < 1e-6). In `ĐẠT` ở dòng cuối.

**Phần C — Bộ nhớ (15 điểm, khoảng 20 phút).** Ghi công thức và phép tính. Quy ước 1 GB = 10⁹ byte, 4-bit = 0,5 byte/tham số, chỉ tính trọng số.

- C1 (5 đ). Model 1B: bộ nhớ ở bf16 và 4-bit? Chạy được trên RTX 5060 8 GB không? Full fine-tune với AdamW (16 byte/tham số) trên máy đó được không?
- C2 (5 đ). Model 7B: bộ nhớ ở bf16 và 4-bit? Bản nào chạy được trên RTX 5060 8 GB, trên MacBook Air M3 16 GB?
- C3 (5 đ). Model 70B: bộ nhớ ở bf16 và 4-bit? Cần tối thiểu bao nhiêu GPU 80 GB để chứa trọng số bf16? Máy nào của bạn chứa được bản 4-bit?

**Thang chấm.** Mỗi câu đủ điểm khi đúng số và có bước trung gian. Đúng công thức nhưng sai số học: nửa số điểm. Sai do kéo theo từ câu trước: không trừ lần hai. Phần B chấm bằng cách chạy code: assert nào lỗi thì mất điểm câu đó. Phần C mỗi câu: 2 đ số đúng, 2 đ kết luận về máy đúng, 1 đ ghi công thức.

### Đáp án cổng 1

Mọi con số dưới đây đã kiểm bằng numpy float64. Phần so với PyTorch được thay bằng kiểm tra sai phân hữu hạn khi soạn bài, vì máy soạn bài không cài torch. Bản torch chạy trên máy bạn.

**Phần A — Tính tay.** Các công thức backward cần dùng (B = 1 nên không chia):

```latex
\begin{aligned}
dz_2 &= p - \mathrm{onehot}(y) \\
dW_2 &= h^{\top} dz_2, \qquad db_2 = dz_2 \\
dh &= dz_2 \, W_2^{\top} \\
dz_1 &= dh \odot [z_1 > 0] \\
dW_1 &= x^{\top} dz_1, \qquad db_1 = dz_1
\end{aligned}
```

1. **A1.** z₁ = x·W₁ + b₁. Cột 1: 1×1 + 2×0,5 + 0 = 2. Cột 2: 1×(−1) + 2×0 + 0,5 = −0,5. Vậy z₁ = \[2; −0,5\], shape 1 × 2. h = ReLU(z₁) = \[2; 0\]. Nơ-ron ẩn thứ hai bị tắt.
2. **A2.** z₂ = h·W₂ + b₂. Cột 1: 2×0,5 + 0×1 + 0 = 1. Cột 2: 2×(−0,5) + 0×0,5 + 0 = −1. Vậy z₂ = \[1; −1\]. e¹ = 2,7183; e⁻¹ = 0,3679; tổng 3,0862. p = \[0,8808; 0,1192\]. L = −ln 0,1192 = 2,1269. Loss cao vì model dồn 88% xác suất vào lớp sai.
3. **A3.** dz₂ = p − \[0, 1\] = \[0,8808; −0,8808\]. Tổng bằng 0, đúng.
4. **A4.** dW₂ = hᵀ·dz₂, shape (2 × 1)(1 × 2) = 2 × 2. Hàng 1 = 2 × dz₂ = \[1,7616; −1,7616\]. Hàng 2 = 0 × dz₂ = \[0; 0\]. db₂ = dz₂ = \[0,8808; −0,8808\].
5. **A5.** dh = dz₂·W₂ᵀ. dh₁ = 0,8808 × 0,5 + (−0,8808) × (−0,5) = 0,8808. dh₂ = 0,8808 × 1 + (−0,8808) × 0,5 = 0,4404. dz₁ = dh ⊙ \[z₁ > 0\] = \[0,8808 × 1; 0,4404 × 0\] = \[0,8808; 0\]. Thành phần thứ hai bằng 0 vì z₁ thứ hai = −0,5 < 0: ReLU phẳng ở đó, đạo hàm bằng 0, nên gradient từ trên xuống bị chặn lại dù dh₂ ≠ 0.
6. **A6.** dW₁ = xᵀ·dz₁, shape (2 × 1)(1 × 2) = 2 × 2: \[\[1 × 0,8808; 0\]; \[2 × 0,8808; 0\]\] = \[\[0,8808; 0\]; \[1,7616; 0\]\]. db₁ = \[0,8808; 0\]. Cột 2 toàn 0: trọng số đi vào nơ-ron đang tắt không được cập nhật ở mẫu này.
7. **A7.** Tham số mới = cũ − 0,1 × gradient:

| Tham số | Cũ | Gradient | Mới |
| --- | --- | --- | --- |
| W₁ | \[\[1; −1\]; \[0,5; 0\]\] | \[\[0,8808; 0\]; \[1,7616; 0\]\] | \[\[0,9119; −1\]; \[0,3238; 0\]\] |
| b₁ | \[0; 0,5\] | \[0,8808; 0\] | \[−0,0881; 0,5\] |
| W₂ | \[\[0,5; −0,5\]; \[1; 0,5\]\] | \[\[1,7616; −1,7616\]; \[0; 0\]\] | \[\[0,3238; −0,3238\]; \[1; 0,5\]\] |
| b₂ | \[0; 0\] | \[0,8808; −0,8808\] | \[−0,0881; 0,0881\] |

8. **A8.** z₁ mới: cột 1 = 0,91192 + 2 × 0,32384 − 0,08808 = 1,4715; cột 2 = −1 + 0 + 0,5 = −0,5. h = \[1,4715; 0\]. z₂ = \[1,4715 × 0,32384 − 0,08808; 1,4715 × (−0,32384) + 0,08808\] = \[0,3885; −0,3885\]. p = \[0,6850; 0,3150\]. L mới = −ln 0,3150 = 1,1552. Loss giảm từ 2,1269 xuống 1,1552. Model vẫn đoán lớp 0 nhưng bớt sai: xác suất lớp đúng tăng từ 0,1192 lên 0,3150.

**Phần B — Lời giải tham khảo.** B1, bản numpy:

```python
# exam_numpy.py — một bước gradient descent cho mạng 2-2-2 (float64)
import numpy as np

x  = np.array([[1.0, 2.0]])                  # (1, 2)
W1 = np.array([[1.0, -1.0], [0.5, 0.0]])     # (2, 2) quy ước numpy: (vào, ra)
b1 = np.array([0.0, 0.5])                    # (2,)
W2 = np.array([[0.5, -0.5], [1.0, 0.5]])     # (2, 2)
b2 = np.array([0.0, 0.0])                    # (2,)
y  = np.array([1])                           # nhãn đúng: lớp 1 (đếm từ 0)
lr = 0.1

def forward(W1, b1, W2, b2):
    z1 = x @ W1 + b1                         # (1, 2)
    h = np.maximum(z1, 0.0)                  # (1, 2)
    z2 = h @ W2 + b2                         # (1, 2) logits
    m = z2.max(axis=1, keepdims=True)
    e = np.exp(z2 - m)
    p = e / e.sum(axis=1, keepdims=True)     # softmax
    L = -np.log(p[np.arange(len(y)), y]).mean()
    return z1, h, z2, p, L

z1, h, z2, p, L = forward(W1, b1, W2, b2)
B = len(y)
dz2 = (p - np.eye(2)[y]) / B                 # (1, 2)
dW2 = h.T @ dz2                              # (2, 2)
db2 = dz2.sum(axis=0)                        # (2,)
dh  = dz2 @ W2.T                             # (1, 2)
dz1 = dh * (z1 > 0)                          # (1, 2) mặt nạ ReLU
dW1 = x.T @ dz1                              # (2, 2)
db1 = dz1.sum(axis=0)                        # (2,)
grads = {"W1": dW1, "b1": db1, "W2": dW2, "b2": db2}

print(f"L = {L:.6f}")
for k, g in grads.items():
    print(f"d{k} =", np.round(g, 6).tolist())

moi = {"W1": W1 - lr * dW1, "b1": b1 - lr * db1, "W2": W2 - lr * dW2, "b2": b2 - lr * db2}
L_moi = forward(*moi.values())[4]
print(f"L sau 1 bước = {L_moi:.6f}")
```

Kết quả (đã chạy, numpy 2.x):

```text
L = 2.126928
dW1 = [[0.880797, 0.0], [1.761594, 0.0]]
db1 = [0.880797, 0.0]
dW2 = [[1.761594, -1.761594], [0.0, 0.0]]
db2 = [0.880797, -0.880797]
L sau 1 bước = 1.155231
```

B2 và B3, so với PyTorch. Bản torch chạy trên máy bạn; đặt cùng thư mục với `exam_numpy.py`:

```python
# exam_torch.py — so gradient numpy với PyTorch (float64, CPU)
import numpy as np
import torch
import torch.nn.functional as F
from exam_numpy import x, W1, b1, W2, b2, y, lr, L, grads, moi

def T(a, grad=False):
    return torch.tensor(a, dtype=torch.float64, requires_grad=grad)

tp = {"W1": T(W1, True), "b1": T(b1, True), "W2": T(W2, True), "b2": T(b2, True)}
tx = T(x)
ty = torch.tensor(y, dtype=torch.long)                  # nhãn là chỉ số lớp
z2 = torch.relu(tx @ tp["W1"] + tp["b1"]) @ tp["W2"] + tp["b2"]   # logits, KHÔNG softmax
tL = F.cross_entropy(z2, ty)
tL.backward()
assert abs(tL.item() - L) < 1e-12

# ---- B2: so gradient ----
for k, t in tp.items():
    sai = np.abs(grads[k] - t.grad.numpy()).max()
    print(f"grad {k}: sai lệch {sai:.1e}")
    assert sai < 1e-6, k

# ---- B3: một bước SGD ----
opt = torch.optim.SGD(list(tp.values()), lr=lr)
opt.step()
for k, t in tp.items():
    sai = np.abs(moi[k] - t.detach().numpy()).max()
    print(f"param {k} sau cập nhật: sai lệch {sai:.1e}")
    assert sai < 1e-6, k
print("ĐẠT")
```

Kỳ vọng: in lại kết quả của `exam_numpy.py` (do lệnh import), tám dòng sai lệch cỡ 1e-16 hoặc bằng 0, dòng cuối `ĐẠT`. Nếu dùng `nn.Linear` thay vì tensor thường, nhớ `weight` = W₁ᵀ và so `lin.weight.grad.T` với dW₁.

Khi soạn bài, gradient numpy được kiểm bằng sai phân trung tâm thay cho torch:

```python
# exam_fd.py — kiểm gradient bằng sai phân trung tâm
import numpy as np
from exam_numpy import W1, b1, W2, b2, grads, forward

P = {"W1": W1.copy(), "b1": b1.copy(), "W2": W2.copy(), "b2": b2.copy()}
eps = 1e-6
for k, p in P.items():
    num = np.zeros_like(p)
    for i in np.ndindex(p.shape):
        old = p[i]
        p[i] = old + eps; Lp = forward(*P.values())[4]
        p[i] = old - eps; Lm = forward(*P.values())[4]
        p[i] = old
        num[i] = (Lp - Lm) / (2 * eps)
    sai = np.abs(num - grads[k]).max()
    print(f"{k}: sai lệch lớn nhất = {sai:.1e}")
    assert sai < 1e-6, k
print("ĐẠT")
```

Kết quả (đã chạy; 6 dòng đầu là output của `exam_numpy.py` khi import, bỏ qua):

```text
W1: sai lệch lớn nhất = 1.8e-10
b1: sai lệch lớn nhất = 3.8e-11
W2: sai lệch lớn nhất = 7.6e-11
b2: sai lệch lớn nhất = 1.8e-10
ĐẠT
```

Sai lệch cỡ 1e-10 là sai số của chính phép sai phân. So với PyTorch thì sai lệch còn nhỏ hơn nữa, vì cả hai bên tính cùng công thức giải tích.

**Phần C — Bộ nhớ.** Quy ước 1 GB = 10⁹ byte (không phải GiB = 2³⁰ byte).

```latex
\text{Bộ nhớ (GB)} = \frac{\text{số tham số} \times \text{byte mỗi tham số}}{10^{9}}
```

```python
# mem.py — bộ nhớ trọng số, quy ước 1 GB = 10**9 byte
GB = 10**9
BYTES = {"bf16": 2, "4-bit": 0.5, "train AdamW": 16}
models = {"1B": 1e9, "7B": 7e9, "70B": 70e9}
print(f"{'model':>5} | {'bf16 (GB)':>9} | {'4-bit (GB)':>10} | {'train AdamW (GB)':>16}")
for name, n in models.items():
    r = [n * BYTES[k] / GB for k in BYTES]
    print(f"{name:>5} | {r[0]:9.1f} | {r[1]:10.2f} | {r[2]:16.0f}")
print("70B bf16 / 80 GB =", 70e9 * 2 / GB / 80)
```

Kết quả (đã chạy):

```text
model | bf16 (GB) | 4-bit (GB) | train AdamW (GB)
   1B |       2.0 |       0.50 |               16
   7B |      14.0 |       3.50 |              112
  70B |     140.0 |      35.00 |             1120
70B bf16 / 80 GB = 1.75
```

1. **C1.** bf16: 10⁹ × 2 = 2 GB. 4-bit: 10⁹ × 0,5 = 0,5 GB. Cả hai chạy được trên RTX 5060 8 GB. Full fine-tune AdamW: 10⁹ × 16 = 16 GB, chưa tính activation, lớn hơn 8 GB, nên không được.
2. **C2.** bf16: 7 × 10⁹ × 2 = 14 GB. 4-bit: 7 × 10⁹ × 0,5 = 3,5 GB (thực tế khoảng 4–4,5 GB vì hệ số scale). RTX 5060 8 GB: bf16 không (14 > 8), 4-bit được. M3 16 GB: bf16 không, vì bộ nhớ hợp nhất còn phải chứa hệ điều hành và ứng dụng; 4-bit chạy thoải mái.
3. **C3.** bf16: 70 × 10⁹ × 2 = 140 GB. 4-bit: 70 × 10⁹ × 0,5 = 35 GB. 140 / 80 = 1,75, làm tròn lên: tối thiểu 2 GPU 80 GB chỉ để chứa trọng số. Bản 4-bit 35 GB lớn hơn 8 GB VRAM và lớn hơn cả MacBook Air M3 16 GB, nên không máy nào của bạn chứa hết trong bộ nhớ.

Lỗi hay bị trừ điểm ở Phần C: nhầm 2 byte (chạy) với 16 byte (train), và dùng GiB. Ví dụ 7B bf16 là 14 GB nhưng chỉ 13,04 GiB. Đề đã cho quy ước GB, dùng 13,04 là sai đơn vị.

## Thuật ngữ Anh – Việt

Các từ tiếng Anh trong code và tài liệu tuần này, xếp theo thứ tự gặp trong bài. Ví dụ lấy đúng số của bài giảng và lab.

| Thuật ngữ | Nghĩa | Ví dụ trong tuần này |
| --- | --- | --- |
| tensor | mảng nhiều chiều của PyTorch, mang thêm device và requires\_grad | `torch.arange(6).reshape(2, 3)` |
| dtype (data type) | kiểu số, quyết định số byte và độ mịn | float32 4 byte, bfloat16 2 byte |
| exponent / mantissa | phần mũ (phạm vi) / phần định trị (độ mịn) | bf16: 8 bit mũ, 7 bit định trị |
| device | thiết bị chứa tensor và chạy phép tính | `cuda`, `mps`, `cpu` |
| unified memory | bộ nhớ hợp nhất, CPU và GPU dùng chung (Mac) | M3 16 GB chia cho cả macOS lẫn model |
| autograd | vi phân tự động, tự áp dụng chain rule | `loss.backward()` cho dL/dw = −18 |
| computational graph | đồ thị tính toán autograd ghi lại | mul → add → sub → square ở Bài giảng 1 |
| gradient accumulation | cộng dồn gradient nhiều batch rồi mới step | 4 batch nhỏ giả lập batch lớn gấp 4 |
| logits | điểm thô trước softmax | z = \[2, 1, 0\] |
| softmax | biến logits thành xác suất có tổng 1 | \[0,6652; 0,2447; 0,0900\] |
| cross-entropy | loss = −log xác suất của nhãn đúng | −ln 0,6652 = 0,4076 |
| one-hot | vectơ toàn 0, chỉ vị trí nhãn đúng bằng 1 | nhãn 0 → \[1, 0, 0\] |
| MLP (multi-layer perceptron) | mạng nhiều lớp Linear xen hàm kích hoạt | 784 → 128 → 10, 101.770 tham số |
| activation function | hàm kích hoạt phi tuyến | ReLU(−1) = 0, GELU(−1) = −0,1587 |
| activation | giá trị trung gian cần giữ đến lúc backward; cũng chỉ phần bộ nhớ đó | A1, H của Lab 2a |
| He / Kaiming initialization | khởi tạo với độ lệch chuẩn √(2 / D\_in) | D\_in = 784 → std 0,0505 |
| gradient checking | kiểm backward bằng đạo hàm số | sai lệch < 1e-6 là đạt |
| finite difference | sai phân hữu hạn | (L(θ+ε) − L(θ−ε)) / 2ε |
| batch / mini-batch | nhóm mẫu xử lý cùng một bước | B = 128 |
| epoch | một lượt đi hết tập train | 55.000 ảnh / 128 → 430 bước |
| learning rate | độ dài bước cập nhật | SGD 0,1 ở Lab 2a; AdamW 0,001 ở Lab 2b |
| optimizer | thuật toán cập nhật trọng số | SGD, AdamW |
| weight decay | co trọng số mỗi bước để chống học thuộc | AdamW `weight_decay=0.01` |
| validation set | tập kiểm định, dùng để chọn cấu hình | 5.000 ảnh tách từ tập train |
| overfitting | quá khớp: loss train giảm, loss val ngừng giảm rồi tăng | chạy `--n_train 5000` ở bước 6 |
| early stopping | giữ hoặc dừng ở epoch có loss val thấp nhất | dòng có dấu `*` trong log Lab 2b |
| dropout | tắt ngẫu nhiên nơ-ron khi train | p = 0,5: \[1, 1, 1, 1\] → \[2, 0, 0, 2\] |
| state\_dict | dict tên tham số → tensor, chỉ lưu số | `fc1.weight` shape (128, 784) |
| mixed precision | tính bằng bf16, giữ bản fp32 để cập nhật | 16 byte/tham số với AdamW |
| quantization | lượng tử hoá, lưu trọng số bằng ít bit hơn | 7B ở 4-bit ≈ 3,5 GB |
| OOM (out of memory) | lỗi hết bộ nhớ | `torch.OutOfMemoryError: CUDA out of memory` |

## Câu hỏi tự kiểm tra

Mười hai câu, từ dễ đến khó, không trùng đề cổng 1. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Mọi con số đã kiểm lại bằng Python và NumPy (máy soạn bài không có torch). Quy ước: 1 MB = 10⁶ byte.

### Câu 1. Tập train có 55.000 ảnh, DataLoader dùng batch\_size = 128, shuffle = True. Mỗi epoch có bao nhiêu batch, batch cuối có bao nhiêu ảnh? 20 epoch là bao nhiêu bước optimizer? Đổi sang batch 256 thì sao?

**Đáp án mẫu.** 55.000 / 128 ≈ 429,7, nên mỗi epoch có 430 batch: 429 batch đủ 128 ảnh và batch cuối 55.000 − 429 × 128 = 88 ảnh. 20 epoch là 430 × 20 = 8.600 lần gọi optimizer.step(). Với batch 256, mỗi epoch còn 215 batch (batch cuối 216 ảnh), tức 4.300 bước cho 20 epoch. Lượng tính toán mỗi epoch gần như không đổi, nhưng số bước cập nhật giảm một nửa. Muốn bỏ batch lẻ thì đặt drop\_last = True.

### Câu 2. Vừa khởi tạo MLP 784 → 128 → 10, chưa train bước nào. Loss cross-entropy và accuracy nên vào khoảng bao nhiêu? Nếu in ra loss ban đầu bằng 30 thì nghi gì?

**Đáp án mẫu.** Model chưa học gì thì xác suất gần đều, mỗi lớp khoảng 1/10. Loss khi đó là −ln(1/10) = ln 10 ≈ 2,303, accuracy khoảng 10%. Lab ghi khoảng 2,3–3,5 vì khởi tạo ngẫu nhiên làm xác suất lệch đều một chút. Loss 30 nghĩa là logits rất lớn và model sai rất tự tin. Thường do quên chuẩn hoá ảnh (pixel 0–255 thay vì 0–1 hoặc z-score) hoặc khởi tạo trọng số quá lớn. Đây là phép kiểm tra rẻ nhất trước khi train bất kỳ model nào, kể cả LLM (loss ban đầu ≈ ln của kích thước từ vựng).

### Câu 3. Mục tiêu lab là test accuracy ≥ 97% trên 10.000 ảnh MNIST. Bao nhiêu ảnh được phép sai? Bạn A được 96,9%, bạn B được 97,1%. B có chắc tốt hơn A không?

**Đáp án mẫu.** 97% của 10.000 là 9.700 ảnh đúng, nên được sai tối đa 300 ảnh. Độ lệch chuẩn của accuracy đo được là √(0,97 × 0,03 / 10.000) ≈ 0,0017, tức khoảng 0,17%. Khoảng tin cậy 95% vì vậy rộng chừng ±0,33%. Chênh 0,2% giữa A và B nằm gọn trong nhiễu đó, chưa nói được ai hơn. Muốn so thật thì chạy vài seed và so trung bình.

### Câu 4. Tính 300 × 300 và 1 + 0,001 trong fp16 và bf16. Kết quả cho thấy điều gì về hai dtype?

**Đáp án mẫu.** 300 × 300 = 90.000 vượt số lớn nhất của fp16 là 65.504, nên fp16 cho inf. bf16 có cùng phạm vi với fp32, nên cho 90.112, chỉ lệch 0,12%. Ngược lại, 1 + 0,001 trong fp16 cho 1,00098 (còn giữ được thay đổi), còn bf16 cho đúng 1,0. Lý do: khoảng cách kề 1,0 của bf16 là 2⁻⁷ ≈ 0,0078, nên mọi thay đổi nhỏ hơn một nửa khoảng đó (0,0039) đều bị làm tròn mất. Tóm lại fp16 mịn hơn nhưng dễ tràn, bf16 khó tràn nhưng thô; vì vậy train bf16 vẫn cần bản sao fp32 để cộng các bước cập nhật nhỏ.

### Câu 5. Bạn lỡ thêm softmax ở cuối forward, rồi đưa kết quả vào nn.CrossEntropyLoss. Với logits z = \[2, 1, 0\] và nhãn y = 0, loss đúng và loss bị lỗi là bao nhiêu? Vì sao model train kiểu này học kém?

**Đáp án mẫu.** Loss đúng là −ln 0,6652 ≈ 0,4076 (như ví dụ Bài giảng 2). CrossEntropyLoss tự làm softmax bên trong, nên lỡ thêm softmax là làm hai lần. Xác suất thành softmax(\[0,6652; 0,2447; 0,0900\]) = \[0,4506; 0,2959; 0,2535\] và loss thành 0,7972. Vì đầu vào lần softmax thứ hai chỉ nằm trong \[0, 1\], xác suất lớp đúng không bao giờ vượt e / (e + 2). Loss vì thế không xuống dưới 0,5514 với 3 lớp, hay 1,4612 với 10 lớp, dù model đã đúng hoàn toàn. Gradient bị nén nhỏ và model học chậm, nên forward chỉ trả logits.

### Câu 6. Cho z = w·x, h = ReLU(z), L = (h − 1)², x = 4. Tính L và dL/dw khi w = 0,5 và khi w = −0,5. Kết quả thứ hai nói gì về ReLU?

**Đáp án mẫu.** Với w = 0,5: z = 2, h = 2, L = (2 − 1)² = 1. Chain rule cho dL/dw = 2(h − 1) × 1 × x = 2 × 1 × 1 × 4 = 8. Với w = −0,5: z = −2, h = 0, L = (0 − 1)² = 1, cùng loss. Nhưng đạo hàm ReLU tại z < 0 bằng 0, nên dL/dw = 0 và w không bao giờ được sửa. Đó là nơ-ron chết: nếu z âm với mọi mẫu, nơ-ron đứng im mãi. loss.backward() sẽ cho w.grad = 0 đúng như vậy.

### Câu 7. Bảng GELU ở Bài giảng 2 cho GELU(−1) = −0,1587. Tính đạo hàm GELU tại x = −1 và x = 1, so với đạo hàm ReLU. Điều đó liên quan gì đến Câu 6?

```latex
\mathrm{GELU}'(x) = \Phi(x) + x\,\varphi(x), \qquad \varphi(x) = \frac{1}{\sqrt{2\pi}} e^{-x^2/2}
```

**Đáp án mẫu.** Tại x = −1: Φ(−1) ≈ 0,1587 và φ(−1) ≈ 0,2420, nên GELU′(−1) ≈ 0,1587 − 0,2420 = −0,0833. Tại x = 1: GELU′(1) ≈ 0,8413 + 0,2420 = 1,0833. ReLU có đạo hàm 0 tại −1 và 1 tại 1. GELU vẫn cho một gradient nhỏ khi đầu vào âm (tại x = −2 là −0,0852), nên nơ-ron ít khi “chết hẳn” như Câu 6. Đổi lại, GELU tốn phép tính hơn ReLU.

### Câu 8. In model.state\_dict() của lớp MLP trong Lab 2b (fc1, act, fc2) thì thấy những khoá nào, shape gì? File .pt nặng khoảng bao nhiêu? Nếu lưu cả optimizer.state\_dict() của AdamW để train tiếp thì sao?

**Đáp án mẫu.** Có 4 khoá: fc1.weight (128, 784), fc1.bias (128,), fc2.weight (10, 128), fc2.bias (10,). Lớp act là ReLU, không có tham số nên không có khoá. Tổng 101.770 số fp32, tức 407.080 byte ≈ 0,41 MB, cộng một ít byte cho tên khoá. AdamW giữ thêm m và v cùng shape cho mỗi tham số, thêm 814.160 byte, nên checkpoint đầy đủ khoảng 1,22 MB. state\_dict chỉ chứa số, nên khi tải phải tạo lại đúng lớp MLP trước rồi mới load\_state\_dict.

### Câu 9. Một tham số w = 0,5 nhận gradient g ở bước đầu tiên. Dùng AdamW mặc định (lr = 0,001, betas = (0,9; 0,999), eps = 1e-8, weight\_decay = 0,01). Tính w mới khi g = 0,02 và khi g = 20. So với SGD lr = 0,1.

```latex
w \leftarrow w(1 - \eta\lambda), \quad \hat m = \frac{m}{1-\beta_1^t}, \quad \hat v = \frac{v}{1-\beta_2^t}, \quad w \leftarrow w - \eta \frac{\hat m}{\sqrt{\hat v} + \epsilon}
```

**Đáp án mẫu.** Bước co: 0,5 × (1 − 0,001 × 0,01) = 0,499995. Ở bước 1, m = 0,1g và v = 0,001g²; sau hiệu chỉnh bias, m̂ = g và v̂ = g². Vì vậy bước đi là 0,001 × g / |g| ≈ 0,001, bất kể độ lớn của g. Cả hai trường hợp đều cho w ≈ 0,498995. SGD lr = 0,1 thì khác hẳn: g = 0,02 cho w = 0,498, còn g = 20 cho w = −1,5, một cú nhảy lớn. Đây là lý do AdamW ít nhạy với tỷ lệ gradient và hay được dùng mặc định.

### Câu 10. Với batch B = 128 qua MLP 784 → 128 → 10 (quy ước numpy, W1 shape (784, 128)), nêu shape của X, A1, Z, dZ, dW1, db1, dW2. Forward một batch tốn khoảng bao nhiêu phép nhân-cộng? Một epoch 55.000 ảnh tốn khoảng bao nhiêu FLOP?

**Đáp án mẫu.** X (128, 784), A1 và H (128, 128), Z và dZ (128, 10). Gradient cùng shape với tham số: dW1 (784, 128), db1 (128,), dW2 (128, 10); không có chiều B vì đã cộng qua batch. Forward cần 128 × (784 × 128 + 128 × 10) = 13.008.896 ≈ 1,3 × 10⁷ phép nhân-cộng. Quy tắc thô: forward ≈ 2N FLOP mỗi mẫu, backward ≈ 4N, tổng ≈ 6N với N = 101.770. Một epoch vì vậy cần khoảng 6 × 101.770 × 55.000 ≈ 3,4 × 10¹⁰ FLOP, chưa tới một giây trên GPU. Cùng quy tắc 6N × số token dùng để ước chi phí pretrain LLM.

### Câu 11. Kiểm đạo hàm của e^x tại x = 1 (đáp án đúng là e ≈ 2,71828) bằng sai phân trung tâm với h = 1e-2, 1e-4, 1e-6, trong fp32 và fp64. Kết quả giải thích gì về cách chọn h và dtype khi gradcheck? Kiểm hết tham số MLP lab thì cần bao nhiêu lần forward?

**Đáp án mẫu.** fp64 cho sai lệch tương đối 1,7e-5, 1,7e-9 và 6,0e-11: h nhỏ hơn thì tốt hơn, đúng với sai số cắt cụt cỡ h²/6. fp32 cho 1,3e-5, 3,2e-4 và 8,7e-3: h càng nhỏ càng tệ. Lý do là sai số làm tròn cỡ eps / h, với eps fp32 ≈ 1,2e-7, lớn dần khi h nhỏ lại. Vì vậy gradcheck luôn chạy fp64 với h khoảng 1e-5 đến 1e-6, và ngưỡng 1e-6 mới có nghĩa. Kiểm cả 101.770 tham số cần 2 × 101.770 = 203.540 lần forward, nên chỉ làm trên mạng tí hon như Bước 3.

### Câu 12. Bạn khởi tạo toàn bộ W1, b1, W2, b2 bằng 0 rồi train MNIST. Tham số nào nhận gradient khác 0? Test accuracy cuối cùng khoảng bao nhiêu? Nếu chỉ W2 bằng 0, còn W1 khởi tạo He, thì sao?

**Đáp án mẫu.** W1 = 0, b1 = 0 cho A1 = 0, nên H = ReLU(0) = 0 và mặt nạ (A1 > 0) toàn 0. Khi đó dW2 = Hᵀ dZ = 0 và dW1 = Xᵀ (dH ⊙ mặt nạ) = 0. Chỉ b2 học được, nên model luôn đoán lớp xuất hiện nhiều nhất: số 1, chiếm 1.135 / 10.000 ảnh test, tức accuracy ≈ 11,35%. Kiểm bằng NumPy trên mạng tí hon cũng cho max |dW1| = max |dW2| = 0. Nếu chỉ W2 = 0 thì bước đầu dW1 = 0 nhưng dW2 = Hᵀ dZ khác 0 (đo được cỡ 0,145). Từ bước 2 W2 khác 0, gradient chảy về W1, và vì W1 ngẫu nhiên nên các nơ-ron không bị đối xứng: model vẫn học bình thường.

### Nguồn đọc thêm

- [PyTorch, Learn the Basics](https://docs.pytorch.org/tutorials/beginner/basics/intro.html): tám bài ngắn từ Tensors, Datasets & DataLoaders, Build Model, Autograd, Optimization Loop đến Save & Load, khớp Bài giảng 1.
- [PyTorch, Automatic Differentiation with torch.autograd](https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html): đồ thị tính toán, grad\_fn, torch.no\_grad, detach và việc .grad cộng dồn (Câu 6).
- [PyTorch, torch.nn.Linear](https://docs.pytorch.org/docs/stable/generated/torch.nn.Linear.html): weight shape (out\_features, in\_features), bias shape (out\_features), khởi tạo mặc định U(−√k, √k) với k = 1/in\_features.
- [PyTorch, torch.optim.AdamW](https://docs.pytorch.org/docs/stable/generated/torch.optim.AdamW.html): mặc định lr = 0,001, betas = (0,9; 0,999), eps = 1e-8, weight\_decay = 0,01 và thuật toán đầy đủ dùng ở Câu 9.
- [PyTorch, torch.nn.CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html): đầu vào là logits chưa chuẩn hoá, reduction mặc định là mean (Câu 5).
- [d2l.ai, chương 5 Multilayer Perceptrons](https://d2l.ai/chapter_multilayer-perceptrons/index.html): MLP (5.1–5.2), forward và backward trên đồ thị tính toán (5.3), ổn định số và khởi tạo (5.4), dropout (5.6).
