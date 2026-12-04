# Tuần 3 — Giải tích và autograd

## Tổng quan tuần 3 — Giải tích và autograd

Cuối tuần này bạn tự viết được một bộ tính gradient tự động khoảng 100 dòng Python (micrograd). Bộ này cho cùng con số với PyTorch và train được một mạng nơ-ron nhỏ đến loss gần 0. Đây chính là việc `loss.backward()` làm bên trong mỗi lần train Claude, Gemini hay ChatGPT, chỉ khác quy mô.

### Mục tiêu đo được

Cuối tuần, bạn tự làm được các việc sau mà không nhìn lời giải:

1. Tính tay đạo hàm của 8 hàm một biến bằng chain rule, sai số so với sai phân hữu hạn dưới 1e-6.
2. Chạy gradient descent cho f(w) = (w − 3)² với 3 learning rate và giải thích vì sao một giá trị hội tụ chậm, một giá trị hội tụ ngay, một giá trị phân kỳ.
3. Vẽ đồ thị tính toán của (a·b + c)² và điền gradient từng nút bằng tay.
4. Viết `_backward` cho các phép +, ×, pow, exp, tanh, relu trong class `Value`; 3 biểu thức kiểm tra khớp PyTorch đến 1e-9.
5. Train MLP 3 → 4 → 4 → 1 (41 tham số) trên 4 điểm dữ liệu, loss từ khoảng 6 xuống dưới 0,01 trong 100 bước.
6. Giải thích bằng lời: vì sao gradient phải cộng dồn (`+=`) và vì sao phải `zero_grad` mỗi bước.

### Kiến thức cần có

- **Tuần 1:** Python cơ bản (class, hàm lồng nhau, list comprehension), chạy script từ terminal, Git.
- **Tuần 2:** vector, tích vô hướng, nhân ma trận và shape. Tuần này chỉ dùng số vô hướng nên đại số tuyến tính mới cần nhẹ: gradient là một vector, nơ-ron là tích vô hướng w·x + b.
- Toán phổ thông: hàm số, đồ thị, lũy thừa, e^x, log. Không cần nhớ bảng đạo hàm, bài giảng 1 nhắc lại đủ dùng.

### Bản đồ khái niệm

| Khái niệm tuần này | Dùng lại ở đâu |
| --- | --- |
| Đạo hàm = độ nhạy | Đọc gradient để biết tham số nào ảnh hưởng loss nhiều nhất (tuần 5–6) |
| Đạo hàm riêng, gradient | Mọi bước train: gradient của loss theo hàng tỉ tham số |
| Chain rule | Backprop qua từng lớp Transformer (tuần 7–10) |
| Sai phân hữu hạn | Kiểm tra gradient khi tự viết layer hoặc kernel mới (tuần CUDA, Triton) |
| Gradient descent, learning rate | Optimizer SGD, Adam, lịch learning rate khi train GPT nhỏ |
| Đồ thị tính toán, forward/backward | PyTorch autograd, `torch.compile`, activation checkpointing |
| Topological sort | Thứ tự backward trong mọi framework autograd |
| Cộng dồn gradient, `zero_grad` | Gradient accumulation khi batch không vừa 8 GB VRAM của RTX 5060 |
| tanh, exp, local gradient | Hàm kích hoạt GELU/SwiGLU, softmax trong attention (tuần 4, 8) |

### Lịch 4 buổi

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Đạo hàm, chain rule, sai phân hữu hạn | 3Blue1Brown Essence of Calculus chương 1–4 + Bài giảng 1 mục 1–5 | `derivs.py`: 8 hàm, đạo hàm tay vs số | 3 |
| 2 | Gradient, gradient descent, learning rate | 3Blue1Brown Neural Networks chương 1–2 + Bài giảng 1 mục 6–7 | `gd.py`: w sau 20 bước với lr = 0,1 / 0,5 / 1,1 | 3 |
| 3 | Đồ thị tính toán, class Value, backprop tay | Karpathy micrograd video nửa đầu (đến khoảng phút 1:10) + Bài giảng 2 mục 1–5 | `engine.py` phần forward + hình vẽ đồ thị (a·b + c)² | 3 |
| 4 | Topo sort, cộng dồn, nn.py, so với PyTorch | micrograd video nửa sau + Bài giảng 2 mục 6–8 + Lab 1 | Lab 1: `test_engine.py` đạt, `train.py` loss < 0,01, README | 3 |

Nguồn chính: [Essence of Calculus](https://www.youtube.com/playlist?list=PLZHQObOWTQDMsr9K-rj53DwVRMYO3t5Yr), [Neural Networks](https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi), [Karpathy — The spelled-out intro to neural networks and backpropagation: building micrograd](https://www.youtube.com/watch?v=VMj-3S1tku0).

### Máy dùng tuần này

Toàn bộ code tuần 3 là Python thuần, chạy trên CPU, vài giây mỗi script. Dùng máy nào cũng được.

- **PC (Ubuntu/WSL2):** `python3 -m venv .venv && source .venv/bin/activate && pip install torch numpy`. Wheel PyPI mặc định của PyTorch ≥ 2.11 là bản CUDA 13.0; tuần này chỉ dùng CPU nên không cần kiểm tra GPU.
- **MacBook Air M3:** cùng lệnh, `pip install torch numpy` cài bản có backend `mps`; tuần này cũng chỉ dùng CPU.
- PyTorch chỉ cần ở buổi 4 để so gradient. Các buổi 1–3 chỉ cần Python 3.10+ và thư viện chuẩn `math`.

## Bài giảng 1 — Đạo hàm, chain rule và gradient descent

Train một mạng nơ-ron chỉ là lặp lại một câu hỏi: nếu nhích tham số này một chút, loss tăng hay giảm, và nhiều bao nhiêu? Đạo hàm trả lời đúng câu hỏi đó. Bài này đi từ đạo hàm một biến đến gradient descent, đủ để bài giảng 2 tự động hoá toàn bộ.

### 1. Đạo hàm là độ nhạy

**Vì sao cần.** Claude có hàng tỉ tham số. Muốn sửa chúng cho loss giảm, ta cần biết loss nhạy thế nào với từng tham số. Con số "độ nhạy" đó là đạo hàm.

**Trực giác.** Bạn vặn núm âm lượng 1 vạch, loa to thêm 2 decibel. Độ nhạy là 2 decibel trên vạch. Ở núm khác, vặn 1 vạch chỉ to thêm 0,1 decibel. Đạo hàm là tỉ số "đầu ra đổi bao nhiêu / đầu vào đổi bao nhiêu" khi bước đổi rất nhỏ.

**Ví dụ số.** Lấy f(x) = x² tại x = 3, nên f(3) = 9.

1. Nhích x thêm h = 0,01: f(3,01) = 9,0601.
2. Đầu ra đổi 9,0601 − 9 = 0,0601.
3. Tỉ số: 0,0601 / 0,01 = 6,01.
4. Với h = 0,001 tỉ số là 6,001. Khi h → 0, tỉ số tiến về 6.

Vậy f'(3) = 6: quanh x = 3, đầu ra đổi nhanh gấp 6 lần đầu vào. Công thức chung f'(x) = 2x cho 2 × 3 = 6, khớp.

**Công thức.**

```latex
f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h}
```

Dấu của đạo hàm cũng mang thông tin. Dương nghĩa là tăng x thì f tăng. Âm nghĩa là tăng x thì f giảm. Bằng 0 nghĩa là f đang phẳng tại đó, có thể là đáy hoặc đỉnh.

**Liên hệ LLM.** Mỗi tham số của GPT-5.5 hay Gemini 3.5 có một "đạo hàm của loss theo tham số đó" trong mỗi bước train. PyTorch lưu con số này ở `p.grad`.

### 2. Bảng đạo hàm đủ dùng

**Vì sao cần.** Mạng nơ-ron chỉ ghép từ vài phép cơ bản. Thuộc đạo hàm của chúng là đủ để backprop bất kỳ mạng nào.

| Hàm | Đạo hàm | Dùng ở đâu trong mạng |
| --- | --- | --- |
| c (hằng số) | 0 | bias cố định, hằng trong loss |
| x^n | n·x^(n−1) | loss bình phương (y − ŷ)² |
| e^x | e^x | softmax, sigmoid |
| log x | 1/x | cross-entropy (tuần 4) |
| tanh x | 1 − tanh²x | hàm kích hoạt trong micrograd |
| sin x | cos x | positional encoding (tuần 8) |
| u + v | u' + v' | cộng bias, residual connection |
| u·v | u'·v + u·v' | nhân trọng số với đầu vào |

**Ví dụ số (quy tắc tích).** f(x) = x·e^x tại x = 1. Đặt u = x, v = e^x. Khi đó u' = 1 và v' = e^x. Vậy f'(1) = 1·e + 1·e = 2e ≈ 5,4366.

Điểm đáng nhớ của tanh: đạo hàm tính được từ chính đầu ra. Nếu t = tanh(x) đã có sẵn từ forward, đạo hàm là 1 − t², không cần tính lại tanh. Micrograd dùng đúng mẹo này.

### 3. Chain rule: nhân các độ nhạy dọc đường đi

**Vì sao cần.** Mạng nơ-ron là hàm lồng hàm: loss(softmax(W₂·tanh(W₁·x))). Chain rule cho phép tính đạo hàm của cả chuỗi từ đạo hàm từng mắt xích. Backprop chỉ là chain rule áp dụng có hệ thống.

**Trực giác.** Ba bánh răng nối nhau. Bánh A quay 1 vòng làm bánh B quay 3 vòng. Bánh B quay 1 vòng làm bánh C quay 8 vòng. Vậy A quay 1 vòng làm C quay 3 × 8 = 24 vòng. Độ nhạy của chuỗi bằng tích độ nhạy từng khớp.

**Ví dụ số 1.** y = (3x + 1)² tại x = 1.

1. Tách mắt xích: u = 3x + 1, y = u².
2. Forward: u = 3·1 + 1 = 4, y = 16.
3. Độ nhạy từng khớp: du/dx = 3; dy/du = 2u = 8.
4. Nhân lại: dy/dx = 8 × 3 = 24.
5. Kiểm tra: x = 1,001 cho u = 4,003 và y = 16,024009. Tỉ số (16,024009 − 16) / 0,001 = 24,009 ≈ 24.

**Ví dụ số 2.** y = log(1 + x²) tại x = 0,5.

1. Mắt xích: u = 1 + x², y = log u.
2. Forward: u = 1,25.
3. dy/du = 1/u = 0,8; du/dx = 2x = 1.
4. dy/dx = 0,8 × 1 = 0,8.

**Công thức.**

```latex
\frac{dy}{dx} = \frac{dy}{du} \cdot \frac{du}{dx}
```

Với chuỗi dài hơn, cứ nhân tiếp:

```latex
\frac{dL}{dx} = \frac{dL}{dz} \cdot \frac{dz}{dy} \cdot \frac{dy}{dx}
```

Hãy để ý một điều sẽ quan trọng ở bài 2. Để tính dy/du = 2u ta cần giá trị u = 4 từ lúc forward. Backprop luôn cần các giá trị trung gian đã lưu khi forward. Đó là lý do train tốn bộ nhớ hơn inference nhiều.

**Liên hệ LLM.** Một Transformer có hàng trăm lớp nối tiếp. Gradient của tham số ở lớp 1 là tích hàng trăm độ nhạy. Nếu các độ nhạy đều nhỏ hơn 1, tích teo về 0 (vanishing gradient). Residual connection và LayerNorm ở tuần 8 sinh ra để chống chuyện này.

### 4. Sai phân hữu hạn trung tâm: máy kiểm tra đạo hàm

**Vì sao cần.** Đạo hàm tính tay dễ sai dấu hoặc thiếu hệ số. Ta cần một cách kiểm tra không cần suy nghĩ: tính số trực tiếp từ định nghĩa. Các lab sau dùng cách này để kiểm tra layer tự viết.

**Trực giác.** Sai phân tiến chỉ nhìn bên phải điểm x nên bị lệch khi đường cong. Sai phân trung tâm nhìn cả hai bên rồi lấy trung bình, nên các độ lệch triệt tiêu bớt.

**Ví dụ số.** f(x) = x³ tại x = 2, đạo hàm đúng là 3·2² = 12. Với h = 0,1:

1. Tiến: (2,1³ − 2³) / 0,1 = (9,261 − 8) / 0,1 = 12,61. Sai 0,61.
2. Trung tâm: (2,1³ − 1,9³) / 0,2 = (9,261 − 6,859) / 0,2 = 12,01. Sai 0,01.

Giảm h đi 10 lần thì sai số tiến giảm 10 lần, sai số trung tâm giảm 100 lần.

**Công thức.**

```latex
f'(x) \approx \frac{f(x+h) - f(x-h)}{2h}, \quad \text{sai số} \sim h^2
```

**Code.**

```python
# So sánh sai phân tiến và sai phân trung tâm cho f(x) = x^3 tại x = 2
def f(x):
    return x ** 3

x = 2.0
exact = 3 * x ** 2                       # đạo hàm đúng: 12
for h in [0.1, 0.01, 0.001]:
    fwd = (f(x + h) - f(x)) / h          # sai phân tiến
    cen = (f(x + h) - f(x - h)) / (2 * h)  # sai phân trung tâm
    print(f"h={h:<6} tien={fwd:.6f} (sai {fwd-exact:.1e})  "
          f"trung_tam={cen:.6f} (sai {cen-exact:.1e})")
```

Kết quả (đã chạy):

```
h=0.1    tien=12.610000 (sai 6.1e-01)  trung_tam=12.010000 (sai 1.0e-02)
h=0.01   tien=12.060100 (sai 6.0e-02)  trung_tam=12.000100 (sai 1.0e-04)
h=0.001  tien=12.006001 (sai 6.0e-03)  trung_tam=12.000001 (sai 1.0e-06)
```

Đừng chọn h quá nhỏ như 1e-12. Khi đó f(x + h) và f(x − h) gần như bằng nhau, phép trừ mất hết chữ số có nghĩa của float64. Với float64, h khoảng 1e-5 đến 1e-6 là an toàn.

Đoạn code sau là bài tập buổi 1 thu nhỏ: đạo hàm tay bằng chain rule so với đạo hàm số.

```python
import math

def num_deriv(f, x, h=1e-5):
    """Đạo hàm số bằng sai phân trung tâm."""
    return (f(x + h) - f(x - h)) / (2 * h)

# (tên, hàm, đạo hàm tính tay bằng chain rule)
tests = [
    ("(3x+1)^2",   lambda x: (3*x + 1)**2,       lambda x: 2*(3*x + 1) * 3),
    ("e^(2x)",     lambda x: math.exp(2*x),      lambda x: math.exp(2*x) * 2),
    ("log(1+x^2)", lambda x: math.log(1 + x**2), lambda x: (1 / (1 + x**2)) * 2*x),
]
x0 = 0.5
for name, f, df in tests:
    tay, so = df(x0), num_deriv(f, x0)
    print(f"{name:<11} tay={tay:.6f}  so={so:.6f}  lech={abs(tay - so):.1e}")
```

Kết quả (đã chạy):

```
(3x+1)^2    tay=15.000000  so=15.000000  lech=1.2e-10
e^(2x)      tay=5.436564  so=5.436564  lech=3.6e-10
log(1+x^2)  tay=0.800000  so=0.800000  lech=4.1e-11
```

Độ lệch cỡ 1e-10 nghĩa là đạo hàm tay đúng. Nếu lệch cỡ 1e-1 trở lên, đạo hàm tay sai.

**Liên hệ LLM.** Khi bạn tự viết một kernel attention bằng Triton hay CUDA (các tuần sau), bước đầu tiên luôn là so gradient với cách tính chậm nhưng chắc đúng. `torch.autograd.gradcheck` của PyTorch làm đúng việc này bằng sai phân hữu hạn.

### 5. Đạo hàm riêng và gradient

**Vì sao cần.** Loss phụ thuộc vào rất nhiều tham số cùng lúc. Ta cần độ nhạy theo từng tham số, gom lại thành một vector. Vector đó là gradient.

**Trực giác.** Bạn đứng trên sườn đồi. Đi về phía đông 1 bước thì cao thêm 8 cm, đi về phía bắc 1 bước thì cao thêm 3 cm. Hai con số này là hai đạo hàm riêng. Gộp lại thành mũi tên (8, 3) chỉ hướng dốc lên nhanh nhất.

**Ví dụ số.** f(x, y) = x² + 3xy tại (1, 2), nên f = 1 + 6 = 7.

1. Đạo hàm riêng theo x (coi y là hằng): ∂f/∂x = 2x + 3y = 2 + 6 = 8.
2. Đạo hàm riêng theo y (coi x là hằng): ∂f/∂y = 3x = 3.
3. Gradient: ∇f = (8, 3), độ dài √(64 + 9) ≈ 8,544.

Kiểm tra "hướng tăng nhanh nhất" bằng cách đi một bước dài 0,01 theo nhiều hướng:

| Hướng đi (độ dài 0,01) | f tăng thêm |
| --- | --- |
| Theo gradient (0,936; 0,351) | +0,0856 |
| Chỉ theo x | +0,0801 |
| Chỉ theo y | +0,0300 |
| Vuông góc gradient | ≈ 0 (−0,00009) |
| Ngược gradient | −0,0853 |

Đi theo gradient tăng nhiều nhất, khoảng 0,01 × 8,544. Đi ngược gradient giảm nhiều nhất. Gradient descent dựa trên dòng cuối của bảng này.

**Công thức.**

```latex
\nabla f(x, y) = \left( \frac{\partial f}{\partial x}, \frac{\partial f}{\partial y} \right)
```

**Code.**

```python
def f(x, y):
    return x**2 + 3*x*y

def num_grad(f, x, y, h=1e-5):
    """Gradient số: đổi từng biến một, giữ biến kia cố định."""
    dfdx = (f(x + h, y) - f(x - h, y)) / (2 * h)
    dfdy = (f(x, y + h) - f(x, y - h)) / (2 * h)
    return dfdx, dfdy

gx, gy = num_grad(f, 1.0, 2.0)
print(f"gradient tai (1, 2) = ({gx:.4f}, {gy:.4f})")   # tay: (2x+3y, 3x) = (8, 3)
```

Kết quả (đã chạy): `gradient tai (1, 2) = (8.0000, 3.0000)`.

Cách tính số này cần 2 lần gọi f cho mỗi tham số. Với 41 tham số là 82 lần, chấp nhận được. Với 1 tỉ tham số là 2 tỉ lần forward cho một bước train, không thể. Backprop (bài 2) cho toàn bộ gradient với chi phí chỉ khoảng 2–3 lần một forward.

**Liên hệ LLM.** Gradient của một LLM 8 tỉ tham số là một vector 8 tỉ phần tử, cùng shape với tham số. Ở bf16 nó chiếm 16 GB, gấp đôi VRAM RTX 5060 của bạn. Đó là lý do fine-tune trên máy nhà phải dùng LoRA (tuần 13–14): chỉ tính gradient cho một phần nhỏ tham số.

### 6. Gradient descent

**Vì sao cần.** Ta muốn tìm tham số làm loss nhỏ nhất. Không có công thức giải trực tiếp cho mạng nơ-ron. Cách duy nhất khả thi là bước từng bước nhỏ theo hướng loss giảm.

**Trực giác.** Bạn bị bịt mắt trên sườn núi và muốn xuống thung lũng. Bạn dò chân xem hướng nào dốc xuống nhất, bước một bước, rồi dò lại. Gradient cho biết hướng dốc lên, nên ta bước ngược nó.

**Ví dụ số.** f(w) = (w − 3)², đáy ở w = 3. Đạo hàm f'(w) = 2(w − 3). Bắt đầu w = 0, learning rate η = 0,1.

1. Bước 1: f'(0) = 2(0 − 3) = −6. w mới = 0 − 0,1 × (−6) = 0,6.
2. Bước 2: f'(0,6) = −4,8. w = 0,6 + 0,48 = 1,08.
3. Bước 3: f'(1,08) = −3,84. w = 1,08 + 0,384 = 1,464.

Khoảng cách đến đáy: 3 → 2,4 → 1,92 → 1,536. Mỗi bước còn lại 80%.

**Công thức.**

```latex
w_{t+1} = w_t - \eta \cdot \frac{\partial L}{\partial w}
```

Với tất cả tham số cùng lúc, viết gọn là θ ← θ − η·∇L(θ).

### 7. Learning rate: bước to hay nhỏ

**Vì sao cần.** Gradient cho hướng, không cho độ dài bước. Learning rate η quyết định độ dài bước. Chọn sai η là lý do phổ biến nhất khiến train hỏng.

**Trực giác.** Bước quá ngắn: xuống núi cả ngày chưa tới. Bước vừa: tới nhanh. Bước quá dài: nhảy qua thung lũng sang sườn bên kia, cao hơn chỗ cũ, rồi nhảy ngược lại, càng lúc càng xa.

**Ví dụ số.** Với f(w) = (w − 3)², gọi d = w − 3 là khoảng cách đến đáy. Một bước biến d thành d − η·2d = (1 − 2η)·d.

| η | Hệ số (1 − 2η) | 3 bước đầu từ w = 0 | w sau 20 bước | Nhận xét |
| --- | --- | --- | --- | --- |
| 0,1 | 0,8 | 0,6 → 1,08 → 1,464 | 2,9654 | hội tụ dần, còn cách đáy 3 × 0,8²⁰ ≈ 0,035 |
| 0,5 | 0 | 3 → 3 → 3 | 3,0000 | tới đáy sau đúng 1 bước |
| 1,1 | −1,2 | 6,6 → −1,32 → 8,184 | −112,0128 | dao động, phân kỳ |

**Công thức.**

```latex
w_t - 3 = (1 - 2\eta)^t \, (w_0 - 3)
```

Hội tụ khi |1 − 2η| < 1, tức 0 < η < 1. η = 0,5 "hoàn hảo" chỉ vì hàm này đơn giản. Với mạng thật không có η hoàn hảo, chỉ có khoảng an toàn tìm bằng thử nghiệm.

**Code (bài tập buổi 2).**

```python
def grad(w):
    return 2 * (w - 3)          # đạo hàm của (w - 3)^2

for lr in [0.1, 0.5, 1.1]:
    w = 0.0                     # điểm xuất phát
    for step in range(1, 21):
        w = w - lr * grad(w)    # bước gradient descent
        if step <= 3:
            print(f"lr={lr} buoc {step}: w={w:.4f}")
    print(f"lr={lr} -> w sau 20 buoc = {w:.4f}\n")
```

Kết quả (đã chạy, rút gọn): lr=0.1 cho 0.6000, 1.0800, 1.4640 rồi `w sau 20 buoc = 2.9654`. lr=0.5 cho 3.0000 ngay bước 1. lr=1.1 cho 6.6000, -1.3200, 8.1840 rồi `w sau 20 buoc = -112.0128`.

**Liên hệ LLM.** Train GPT nhỏ ở tuần 10 dùng learning rate khoảng 1e-3 đến 6e-4 với Adam, kèm warmup và giảm dần (cosine). Loss bỗng vọt lên rồi thành `nan` gần như luôn là dấu hiệu η quá lớn, đúng như dòng η = 1,1 ở trên. Các báo cáo kỹ thuật của các lab lớn đều nhắc đến việc chống "loss spike" khi train quy mô lớn.

### Hiểu lầm thường gặp

- **"Gradient chỉ hướng tới điểm tối ưu."** Không. Gradient chỉ hướng tăng nhanh nhất tại chỗ đang đứng. Bước ngược nó chỉ đảm bảo giảm nếu bước đủ nhỏ.
- **"h càng nhỏ, sai phân càng chính xác."** Chỉ đúng đến khoảng 1e-6 với float64. Nhỏ hơn nữa, sai số làm tròn lấn át và kết quả tệ đi.
- **"Learning rate lớn thì train nhanh hơn."** Chỉ đến một ngưỡng. Vượt ngưỡng, loss dao động rồi phân kỳ như η = 1,1.
- **"Đạo hàm bằng 0 nghĩa là đã tới đáy."** Có thể là đỉnh hoặc điểm yên ngựa. Với mạng nơ-ron nhiều chiều, điểm yên ngựa phổ biến hơn đáy cục bộ.

## Bài giảng 2 — Đồ thị tính toán và backpropagation

Backpropagation là chain rule chạy tự động trên một đồ thị. Mỗi phép toán chỉ cần biết đạo hàm cục bộ của chính nó. Máy ghép chúng lại theo đúng thứ tự. Cuối bài, bạn có một class `Value` khoảng 60 dòng cho cùng gradient với PyTorch.

### 1. Đồ thị tính toán

**Vì sao cần.** Một biểu thức dài như loss của mạng nơ-ron rất khó lấy đạo hàm trực tiếp. Tách nó thành các phép nhỏ nối với nhau thì mỗi phép rất dễ. Đồ thị tính toán là cách ghi lại "ai sinh ra ai".

**Trực giác.** Giống công thức nấu ăn viết thành sơ đồ: nguyên liệu ở bên trái, mỗi bước chế biến là một nút, món cuối ở bên phải. Nếu món mặn quá, ta lần ngược sơ đồ để xem nguyên liệu nào góp phần bao nhiêu.

**Ví dụ số.** L = (a·b + c)² với a = 2, b = −3, c = 10. Đặt tên các nút trung gian:

1. e = a·b = 2 × (−3) = −6
2. d = e + c = −6 + 10 = 4
3. L = d² = 16

```mermaid
flowchart LR
    a["a = 2"] --> mul(("×"))
    b["b = -3"] --> mul
    mul --> e["e = -6"]
    e --> add(("+"))
    c["c = 10"] --> add
    add --> d["d = 4"]
    d --> pw(("^2"))
    pw --> L["L = 16"]
```

Mỗi nút giá trị nhớ ba thứ: con số của nó, phép toán đã sinh ra nó, và các nút đầu vào. Đó đúng là ba trường `data`, `_op`, `_prev` của class `Value`.

**Liên hệ LLM.** PyTorch dựng đồ thị này ngầm mỗi lần bạn tính toán trên tensor có `requires_grad=True`. Thuộc tính `.grad_fn` của tensor chính là nút phép toán. Một lượt forward của GPT có hàng nghìn nút như vậy, mỗi nút là một phép trên cả tensor thay vì một số.

### 2. Forward, backward và local gradient

**Vì sao cần.** Ta muốn dL/d(mọi nút). Chain rule nói: dL/d(nút con) = dL/d(nút cha) × d(nút cha)/d(nút con). Thừa số thứ hai chỉ phụ thuộc một phép toán, gọi là **local gradient**.

**Trực giác.** Forward: số liệu chảy từ trái sang phải, tính giá trị. Backward: "độ nhạy" chảy từ phải sang trái. Mỗi nút nhận gradient từ phía sau, nhân với local gradient của mình, rồi chuyển tiếp cho các nút đầu vào.

**Ví dụ số (backward cho L = (a·b + c)²).**

1. Khởi đầu: dL/dL = 1.
2. Nút ^2: local gradient d(d²)/dd = 2d = 8. Vậy dL/dd = 1 × 8 = 8.
3. Nút +: local gradient theo e và c đều bằng 1. Vậy dL/de = 8 và dL/dc = 8.
4. Nút ×: local gradient theo a là b = −3, theo b là a = 2. Vậy dL/da = 8 × (−3) = −24 và dL/db = 8 × 2 = 16.

Kiểm tra nhanh dL/dc: c = 10,001 cho d = 4,001 và L = 16,008001. Tỉ số 0,008001 / 0,001 ≈ 8. Đúng.

**Công thức.** Với nút out = f(x):

```latex
\frac{\partial L}{\partial x} = \frac{\partial L}{\partial \text{out}} \cdot \frac{\partial \text{out}}{\partial x}
```

Trong code: `x.grad += local_grad * out.grad`. Toàn bộ backprop chỉ là dòng này lặp lại cho mọi nút.

### 3. Local gradient của 5 phép cơ bản

**Vì sao cần.** Micrograd chỉ cần 5 phép này (cộng relu) là biểu diễn được một MLP. Trừ, chia, đổi dấu được suy ra từ chúng.

| Phép | Forward | Local gradient | Mẹo nhớ | Ví dụ số |
| --- | --- | --- | --- | --- |
| Cộng | out = x + y | ∂out/∂x = 1, ∂out/∂y = 1 | "chia đều": copy gradient cho cả hai | out.grad = 8 → x.grad = 8, y.grad = 8 |
| Nhân | out = x·y | ∂out/∂x = y, ∂out/∂y = x | "đổi chéo": mỗi bên nhận giá trị bên kia | x = 2, y = −3, out.grad = 8 → x.grad = −24, y.grad = 16 |
| tanh | out = tanh(x) | 1 − out² | dùng lại đầu ra | out = 0,7071 → local = 0,5 |
| exp | out = e^x | e^x = out | đạo hàm bằng chính nó | x = 0 → out = 1, local = 1 |
| pow (k hằng) | out = x^k | k·x^(k−1) | hạ bậc | x = 2, k = 3 → local = 12 |
| relu | out = max(0, x) | 1 nếu x > 0, ngược lại 0 | cửa mở hoặc đóng | x = −1 → local = 0 |

Các phép dẫn xuất: −x = x·(−1); x − y = x + (−y); x / y = x·y^(−1). Vì chúng được ghép từ phép cơ bản, backward tự đúng mà không cần viết thêm.

**Liên hệ LLM.** Phép nhân "đổi chéo" là phép quan trọng nhất. Trong ma trận, Y = X·W cho ∂L/∂W = Xᵀ·∂L/∂Y. Đây là luật "đổi chéo" ở dạng ma trận, chiếm phần lớn thời gian GPU khi train mọi LLM.

### 4. Backprop tay toàn bộ cho một nơ-ron

**Vì sao cần.** Nơ-ron là viên gạch của MLP. Làm tay một lần với số cụ thể thì code `_backward` sẽ không còn bí ẩn.

**Trực giác.** Nơ-ron cân hai tín hiệu đầu vào theo trọng số, cộng bias, rồi ép vào khoảng (−1, 1) bằng tanh. Backward hỏi: mỗi trọng số và mỗi đầu vào đẩy đầu ra đi bao nhiêu.

**Ví dụ số** (cùng số với video Karpathy). x1 = 2, x2 = 0, w1 = −3, w2 = 1, b = 6,8813735870195432. Bias lẻ như vậy để tanh ra số đẹp.

Forward:

1. p1 = x1·w1 = −6; p2 = x2·w2 = 0.
2. s = p1 + p2 = −6.
3. n = s + b = 0,8814.
4. o = tanh(n) = 0,7071 (bằng 1/√2).

Backward:

1. do/do = 1.
2. Nút tanh: dn = 1 − o² = 1 − 0,5 = 0,5.
3. Nút + (n = s + b): ds = 0,5; db = 0,5.
4. Nút + (s = p1 + p2): dp1 = 0,5; dp2 = 0,5.
5. Nút × (p1 = x1·w1): dx1 = dp1 × w1 = 0,5 × (−3) = −1,5; dw1 = dp1 × x1 = 0,5 × 2 = 1.
6. Nút × (p2 = x2·w2): dx2 = 0,5 × 1 = 0,5; dw2 = 0,5 × 0 = 0.

Đọc kết quả: dw2 = 0 vì x2 = 0. Đầu vào bằng 0 thì trọng số của nó không ảnh hưởng đầu ra, nên không được cập nhật. dw1 = 1 dương: tăng w1 làm o tăng.

**Code: đúng các bước trên, viết tuần tự.**

```python
import math
# Backprop "bằng tay" cho nơ-ron o = tanh(x1*w1 + x2*w2 + b)
x1, x2, w1, w2, b = 2.0, 0.0, -3.0, 1.0, 6.8813735870195432
# --- forward: lưu mọi giá trị trung gian ---
p1 = x1 * w1          # -6
p2 = x2 * w2          #  0
s  = p1 + p2          # -6
n  = s + b            # 0.8814
o  = math.tanh(n)     # 0.7071
# --- backward: đi ngược, nhân local gradient ---
do = 1.0
dn = do * (1 - o**2)  # tanh' = 1 - tanh^2
ds = dn * 1.0; db = dn * 1.0          # nút + chia đều
dp1 = ds * 1.0; dp2 = ds * 1.0
dx1 = dp1 * w1; dw1 = dp1 * x1        # nút * "đổi chéo"
dx2 = dp2 * w2; dw2 = dp2 * x2
print(f"o={o:.4f} dn={dn:.4f}")
print(f"dx1={dx1:.4f} dw1={dw1:.4f} dx2={dx2:.4f} dw2={dw2:.4f} db={db:.4f}")
```

Kết quả (đã chạy):

```
o=0.7071 dn=0.5000
dx1=-1.5000 dw1=1.0000 dx2=0.5000 dw2=0.0000 db=0.5000
```

**Liên hệ LLM.** Mỗi lớp MLP trong Transformer là hàng nghìn nơ-ron như thế chạy song song, với GELU hoặc SwiGLU thay cho tanh. Backward của chúng theo đúng 6 bước trên, chỉ là trên ma trận.

### 5. Đóng gói vào class Value

**Vì sao cần.** Viết tay từng dòng backward như trên không mở rộng được. Ý tưởng của autograd: mỗi phép toán tự đính kèm một hàm `_backward` biết cách đẩy gradient về đầu vào của nó.

**Trực giác.** Mỗi nút giữ một "tờ hướng dẫn trả hàng". Khi gradient đến, nút đọc tờ đó và chia gradient cho các nút đầu vào. Hàm `_backward` được tạo lúc forward nên nó "nhớ" `self`, `other`, `out` qua closure của Python.

**Code (phiên bản rút gọn, chỉ +, ×, tanh).**

```python
import math

class Value:
    def __init__(self, data, children=(), op=''):
        self.data, self.grad = data, 0.0
        self._prev, self._op = set(children), op
        self._backward = lambda: None

    def __add__(self, other):
        out = Value(self.data + other.data, (self, other), '+')
        def _backward():
            self.grad += out.grad           # local gradient = 1
            other.grad += out.grad
        out._backward = _backward
        return out

    def __mul__(self, other):
        out = Value(self.data * other.data, (self, other), '*')
        def _backward():
            self.grad += other.data * out.grad   # đổi chéo
            other.grad += self.data * out.grad
        out._backward = _backward
        return out

    def tanh(self):
        t = math.tanh(self.data)
        out = Value(t, (self,), 'tanh')
        def _backward():
            self.grad += (1 - t**2) * out.grad
        out._backward = _backward
        return out

    def backward(self):
        topo, seen = [], set()
        def build(v):                # DFS: thêm v SAU khi thêm hết con của v
            if v not in seen:
                seen.add(v)
                for c in v._prev:
                    build(c)
                topo.append(v)
        build(self)
        self.grad = 1.0
        for v in reversed(topo):     # cha trước, con sau
            v._backward()

x1, x2 = Value(2.0), Value(0.0)
w1, w2 = Value(-3.0), Value(1.0)
b = Value(6.8813735870195432)
o = (x1*w1 + x2*w2 + b).tanh()
o.backward()
print(f"o={o.data:.4f}")
print(f"x1.grad={x1.grad:.4f} w1.grad={w1.grad:.4f} x2.grad={x2.grad:.4f} w2.grad={w2.grad:.4f} b.grad={b.grad:.4f}")
```

Kết quả (đã chạy): `o=0.7071` và `x1.grad=-1.5000 w1.grad=1.0000 x2.grad=0.5000 w2.grad=0.0000 b.grad=0.5000`. Khớp từng số với bản tay.

Bản đầy đủ trong lab thêm: tự bọc số thường thành `Value` (để viết `2 * x`), pow, exp, relu và các phép dẫn xuất.

### 6. Topological sort: ai backward trước

**Vì sao cần.** Một nút chỉ được gọi `_backward` khi gradient của nó đã đủ. Gradient đủ khi mọi nút dùng nó (các "cha") đã backward xong. Topological sort cho một thứ tự thỏa điều kiện đó.

**Trực giác.** Giống mặc quần áo: áo lót trước áo khoác. DFS thêm một nút vào danh sách chỉ sau khi đã thêm hết các nút con. Danh sách thu được có con trước cha. Đảo ngược lại là cha trước con, đúng thứ tự backward.

**Ví dụ số.** Với L = (a·b + c)², thứ tự topo là \[a, b, e, c, d, L\] (a và b, hay e và c, có thể đổi chỗ vì \_prev là set). Nếu chạy `_backward` theo thứ tự xuôi, nút e backward lúc e.grad còn bằng 0. Kết quả là a và b nhận 0 thay vì −24 và 16.

```python
from micrograd.engine import Value   # engine đầy đủ của lab

def build_topo(root):
    topo, visited = [], set()
    def build(v):
        if v not in visited:
            visited.add(v)
            for child in v._prev:   # thăm hết con trước
                build(child)
            topo.append(v)          # rồi mới thêm chính nó
    build(root)
    return topo

a = Value(2.0, label='a'); b = Value(-3.0, label='b'); c = Value(10.0, label='c')
e = a * b; e.label = 'e'
d = e + c; d.label = 'd'
L = d ** 2; L.label = 'L'
order = build_topo(L)
print("thu tu topo:", [v.label for v in order])

# Cách SAI: chạy _backward theo thứ tự topo xuôi (con trước cha)
L.grad = 1.0
for v in order:
    v._backward()
print("sai :", {v.label: v.grad for v in [a, b, c, e, d]})

# Cách ĐÚNG: xoá grad rồi chạy ngược thứ tự topo (cha trước con)
for v in order:
    v.grad = 0.0
L.grad = 1.0
for v in reversed(order):
    v._backward()
print("dung:", {v.label: v.grad for v in [a, b, c, e, d]})
```

Kết quả (đã chạy):

```
thu tu topo: ['a', 'b', 'e', 'c', 'd', 'L']
sai : {'a': 0.0, 'b': 0.0, 'c': 0.0, 'e': 0.0, 'd': 8.0}
dung: {'a': -24.0, 'b': 16.0, 'c': 8.0, 'e': 8.0, 'd': 8.0}
```

**Liên hệ LLM.** Autograd của PyTorch cũng duyệt đồ thị theo thứ tự phụ thuộc như vậy, từ loss về các tham số. Khi train phân tán, thứ tự này còn quyết định lúc nào gradient của một lớp sẵn sàng để gửi qua mạng giữa các GPU.

### 7. Vì sao gradient phải cộng dồn (+=)

**Vì sao cần.** Một giá trị có thể được dùng ở nhiều chỗ. Trọng số của lớp đầu ảnh hưởng mọi nơ-ron lớp sau. Mỗi đường đi góp một phần gradient, và tổng các phần mới là gradient đúng.

**Trực giác.** Bạn góp tiền vào hai quỹ. Mỗi quỹ lãi thêm thì tổng tài sản của bạn tăng theo cả hai. Nếu chỉ ghi lãi quỹ cuối cùng báo về (phép gán `=`), bạn đánh mất phần của quỹ kia.

**Ví dụ số 1.** b = a + a với a = 3. Đáp án đúng db/da = 2. Nút + gọi `self.grad = out.grad` rồi `other.grad = out.grad`, nhưng self và other cùng là a. Dùng `=` cho a.grad = 1, sai. Dùng `+=` cho 1 + 1 = 2, đúng.

**Ví dụ số 2.** a = −2, b = 3, d = a·b = −6, e = a + b = 1, f = d·e = −6.

1. df/dd = e = 1; df/de = d = −6.
2. a nhận từ nhánh d: 1 × b = 3. Từ nhánh e: −6 × 1 = −6. Tổng: −3.
3. b nhận từ nhánh d: 1 × a = −2. Từ nhánh e: −6. Tổng: −8.

Thử thay toàn bộ `+=` bằng `=` trong engine (đã chạy): ví dụ 1 cho a.grad = 1.0; ví dụ 2 cho a.grad = 3.0 và b.grad = −2.0 (hoặc −6.0 và −6.0, tuỳ thứ tự duyệt set) thay vì −3 và −8. Chỉ nhánh backward sau cùng được giữ lại.

**Công thức (chain rule nhiều biến).** Nếu a ảnh hưởng L qua các nút u₁, u₂, …:

```latex
\frac{\partial L}{\partial a} = \sum_i \frac{\partial L}{\partial u_i} \cdot \frac{\partial u_i}{\partial a}
```

Hệ quả: vì `_backward` cộng dồn, `.grad` phải được đưa về 0 trước mỗi lần backward mới. Nếu không, gradient của bước trước còn nằm lại và cộng vào bước sau. Đó là việc của `zero_grad`.

**Liên hệ LLM.** Cộng dồn là một tính năng, không chỉ là rủi ro. Với 8 GB VRAM, bạn không nhét được batch 64 câu. Bạn chạy 8 lần batch 8, gọi `backward` 8 lần cho gradient tự cộng dồn, rồi mới cập nhật và `zero_grad`. Kỹ thuật này gọi là gradient accumulation.

### 8. So sánh với PyTorch autograd

**Vì sao cần.** Từ tuần 6 bạn dùng PyTorch thay micrograd. Hiểu micrograd thì mỗi thuộc tính của PyTorch đều có chỗ tương ứng.

| micrograd | PyTorch | Ghi chú |
| --- | --- | --- |
| `Value(2.0)` | `torch.tensor(2.0, dtype=torch.float64, requires_grad=True)` | PyTorch chỉ theo dõi tensor có `requires_grad=True` |
| `v.data` | `t.item()` hoặc `t.detach()` | lấy giá trị, không kèm đồ thị |
| `v.grad` | `t.grad` | PyTorch chỉ giữ `.grad` cho tensor lá (leaf); nút trung gian có `.grad` là `None` |
| `v._op`, `v._prev` | `t.grad_fn`, `t.grad_fn.next_functions` | nút phép toán trong đồ thị |
| `loss.backward()` | `loss.backward()` | PyTorch giải phóng đồ thị sau backward |
| `p.grad = 0.0` | `optimizer.zero_grad()` hoặc `t.grad.zero_()` | cả hai đều cộng dồn gradient |
| `p.data -= lr * p.grad` | `optimizer.step()` trong `torch.no_grad()` | cập nhật không được ghi vào đồ thị |

Khác biệt lớn nhất: micrograd làm việc với từng số vô hướng, PyTorch với cả tensor. Thuật toán backprop giống hệt, chỉ khác đơn vị tính toán.

**Code: cùng nơ-ron, viết bằng PyTorch** (chạy trên PC hoặc Mac sau khi `pip install torch`).

```python
import torch

# float64 để khớp độ chính xác với float của Python
x1 = torch.tensor(2.0, dtype=torch.float64, requires_grad=True)
x2 = torch.tensor(0.0, dtype=torch.float64, requires_grad=True)
w1 = torch.tensor(-3.0, dtype=torch.float64, requires_grad=True)
w2 = torch.tensor(1.0, dtype=torch.float64, requires_grad=True)
b = torch.tensor(6.8813735870195432, dtype=torch.float64, requires_grad=True)

n = x1 * w1 + x2 * w2 + b
o = torch.tanh(n)
o.backward()

print(f"o={o.item():.4f}")
for name, t in [("x1", x1), ("w1", w1), ("x2", x2), ("w2", w2), ("b", b)]:
    print(f"{name}.grad={t.grad.item():.4f}")
```

Kết quả kỳ vọng: o=0.7071; x1.grad=-1.5000, w1.grad=1.0000, x2.grad=0.5000, w2.grad=0.0000, b.grad=0.5000. Giống hệt micrograd.

**Code: PyTorch cũng cộng dồn.**

```python
import torch

a = torch.tensor(3.0, requires_grad=True)
for i in range(2):
    y = a * a          # dy/da = 2a = 6
    y.backward()
    print(a.grad)      # lần 1: tensor(6.)  lần 2: tensor(12.)  <- cộng dồn!
a.grad.zero_()         # xoá thủ công; optimizer.zero_grad() làm việc này
print(a.grad)          # tensor(0.)
```

**Liên hệ LLM.** Vòng train của mọi LLM, từ GPT nhỏ bạn viết ở tuần 10 đến script fine-tune LoRA, đều có đúng 4 dòng: forward tính loss, `zero_grad`, `backward`, `step`. Bây giờ bạn biết từng dòng làm gì bên trong.

### Hiểu lầm thường gặp

- **"Backward tính lại forward."** Không. Backward dùng các giá trị đã lưu từ forward (như `t` trong tanh, `other.data` trong phép nhân). Vì phải lưu, train tốn bộ nhớ hơn inference nhiều.
- **"`+=` trong `_backward` là lỗi, phải là `=`."** Ngược lại. `=` làm mất gradient khi một giá trị được dùng nhiều lần, như `a + a`.
- **"Gọi `_backward` theo thứ tự nào cũng được."** Phải theo thứ tự topo ngược. Sai thứ tự thì nút backward khi gradient của nó chưa đủ, ra 0 hoặc thiếu.
- **"Gradient của đầu vào x là vô dụng."** Ta không cập nhật x, nhưng gradient của x chính là thứ được chuyền tiếp về lớp trước. Đầu ra của lớp này là đầu vào của lớp sau.

## Lab 1 — Tự viết micrograd từng bước

Bạn nhận một bộ khung micrograd có sẵn toàn bộ hạ tầng: forward, topo sort, lớp mạng, script kiểm tra, script train. Phần bạn tự viết là 6 hàm `_backward` (+, ×, pow, exp, tanh, relu). Khi xong, 3 biểu thức khớp PyTorch đến 1e-9 và MLP 41 tham số train đến loss khoảng 0,005 sau 100 bước.

### Cấu trúc thư mục

```
lab1-micrograd/
├── micrograd/
│   ├── __init__.py      # file rỗng, để Python coi là package
│   ├── engine.py        # class Value — BẠN VIẾT 6 _backward
│   ├── nn.py            # Neuron, Layer, MLP — có sẵn
│   └── viz.py           # in đồ thị tính toán — có sẵn
├── test_engine.py       # so gradient với sai phân và PyTorch — có sẵn
├── train.py             # train MLP trên 4 điểm — có sẵn
└── README.md            # bạn viết khi nộp
```

Mọi lệnh chạy từ thư mục `lab1-micrograd/`. Chạy trên PC hay Mac đều được, chỉ dùng CPU, mỗi script dưới 5 giây.

### Bước 0 — Môi trường

**Mục tiêu:** có Python 3.10+ và PyTorch trong một venv riêng.

```bash
# PC (Ubuntu 24.04 / WSL2) hoặc MacBook M3 — lệnh giống nhau
mkdir -p lab1-micrograd/micrograd && cd lab1-micrograd
touch micrograd/__init__.py
python3 -m venv .venv
source .venv/bin/activate
pip install torch          # PC: wheel CUDA 13.0 mặc định, Mac: có mps; lab này chỉ dùng CPU
python -c "import torch; print(torch.__version__)"
git init && git add -A && git commit -m "lab1: khung"
```

**Kết quả kỳ vọng:** dòng cuối in phiên bản 2.11 trở lên. Trên PC, wheel PyTorch có kèm thư viện CUDA nên tải khá nặng; đó là bình thường.

### Bước 1 — Tạo engine.py từ khung

**Mục tiêu:** có class `Value` chạy được forward. Chép nguyên file dưới đây vào `micrograd/engine.py`. Phần hạ tầng (hàm tạo, forward, phép dẫn xuất, `backward`) đã đầy đủ. Sáu chỗ `# TODO` là việc của bạn.

```python
import math


class Value:
    """Một số vô hướng + gradient của nó + cách nó được tạo ra."""

    def __init__(self, data, _children=(), _op='', label=''):
        self.data = float(data)
        self.grad = 0.0                    # dL/d(self), mặc định 0
        self._backward = lambda: None      # nút lá: không có gì để đẩy về
        self._prev = set(_children)        # các nút đầu vào sinh ra nút này
        self._op = _op                     # tên phép toán (để in đồ thị)
        self.label = label

    def __repr__(self):
        return f"Value(data={self.data:.4f}, grad={self.grad:.4f})"

    # ---------- 6 phép cơ bản: forward có sẵn, backward là TODO ----------

    def __add__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other.data, (self, other), '+')
        def _backward():
            # TODO: local gradient của phép cộng theo mỗi đầu vào là 1.
            # Cộng dồn (+=) vào self.grad và other.grad.
            pass
        out._backward = _backward
        return out

    def __mul__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other), '*')
        def _backward():
            # TODO: "đổi chéo" — self nhận other.data * out.grad, và ngược lại.
            pass
        out._backward = _backward
        return out

    def __pow__(self, k):
        assert isinstance(k, (int, float)), "chỉ hỗ trợ số mũ là hằng số"
        out = Value(self.data ** k, (self,), f'**{k}')
        def _backward():
            # TODO: d(x^k)/dx = k * x^(k-1)
            pass
        out._backward = _backward
        return out

    def exp(self):
        out = Value(math.exp(self.data), (self,), 'exp')
        def _backward():
            # TODO: d(e^x)/dx = e^x, đã có sẵn trong out.data
            pass
        out._backward = _backward
        return out

    def tanh(self):
        t = math.tanh(self.data)
        out = Value(t, (self,), 'tanh')
        def _backward():
            # TODO: d(tanh x)/dx = 1 - t^2
            pass
        out._backward = _backward
        return out

    def relu(self):
        out = Value(self.data if self.data > 0 else 0.0, (self,), 'relu')
        def _backward():
            # TODO: gradient đi qua nếu out.data > 0, ngược lại bằng 0
            pass
        out._backward = _backward
        return out

    # ---------- phép dẫn xuất: ghép từ phép cơ bản, KHÔNG cần sửa ----------
    def __neg__(self): return self * -1
    def __sub__(self, other): return self + (-other)
    def __rsub__(self, other): return other + (-self)
    def __radd__(self, other): return self + other      # 2 + x
    def __rmul__(self, other): return self * other      # 2 * x
    def __truediv__(self, other): return self * other ** -1
    def __rtruediv__(self, other): return other * self ** -1

    # ---------- hạ tầng backward: đã viết đầy đủ ----------
    def backward(self):
        # 1) sắp xếp topo: mọi nút con đứng trước nút cha
        topo, visited = [], set()
        def build(v):
            if v not in visited:
                visited.add(v)
                for child in v._prev:
                    build(child)
                topo.append(v)
        build(self)
        # 2) dL/dL = 1, rồi gọi _backward từ cuối về đầu
        self.grad = 1.0
        for v in reversed(topo):
            v._backward()
```

**Lệnh chạy:**

```bash
python -c "from micrograd.engine import Value; print(Value(2.0) * Value(3.0) + 1)"
```

**Kết quả kỳ vọng:** `Value(data=7.0000, grad=0.0000)`. Forward đã chạy, `+ 1` tự bọc số 1 thành `Value`.

Hai điều cần đọc kỹ trong khung. Thứ nhất, `_backward` là closure: nó "nhớ" `self`, `other`, `out` của đúng lần gọi đó. Thứ hai, `out.grad` chỉ có giá trị đúng khi `_backward` được gọi trong `backward()`, không phải lúc forward.

### Bước 2 — Viết \_backward cho + và ×

**Mục tiêu:** backprop đúng cho biểu thức chỉ có cộng và nhân. Điền hai TODO đầu tiên. Mỗi TODO chỉ cần hai dòng.

**Lệnh kiểm tra:**

```bash
python -c "
from micrograd.engine import Value
a, b, c = Value(2.0), Value(-3.0), Value(10.0)
L = a * b + c
L.backward()
print(L.data, a.grad, b.grad, c.grad)"

python -c "
from micrograd.engine import Value
a = Value(3.0); b = a + a; b.backward(); print(a.grad)"
```

**Kết quả kỳ vọng:** dòng đầu `4.0 -3.0 2.0 1.0`; dòng hai `2.0`.

**Tự kiểm tra:** tính tay trước khi chạy. dL/da = b = −3, dL/db = a = 2, dL/dc = 1. Nếu dòng hai ra `1.0`, bạn đang dùng `=` thay vì `+=`.

### Bước 3 — Viết \_backward cho pow, vẽ đồ thị (a·b + c)²

**Mục tiêu:** backprop qua lũy thừa và nhìn thấy gradient trên từng nút. Điền TODO của `__pow__`. Sau đó chép file `micrograd/viz.py`:

```python
def print_graph(root, indent=0, seen=None):
    """In đồ thị tính toán dạng cây, từ kết quả ngược về đầu vào."""
    seen = set() if seen is None else seen
    name = root.label or root._op or 'const'
    mark = " (da in)" if id(root) in seen else ""
    print("  " * indent + f"{name}: data={root.data:.4f} grad={root.grad:.4f}{mark}")
    if id(root) in seen:
        return
    seen.add(id(root))
    for child in sorted(root._prev, key=lambda v: (v.label, v.data)):
        print_graph(child, indent + 1, seen)
```

**Lệnh chạy:**

```bash
python -c "
from micrograd.engine import Value
from micrograd.viz import print_graph
a = Value(2.0, label='a'); b = Value(-3.0, label='b'); c = Value(10.0, label='c')
e = a * b; e.label = 'e'
d = e + c; d.label = 'd'
L = d ** 2; L.label = 'L'
L.backward()
print_graph(L)"
```

**Kết quả kỳ vọng (đã chạy với lời giải mẫu):**

```
L: data=16.0000 grad=1.0000
  d: data=4.0000 grad=8.0000
    c: data=10.0000 grad=8.0000
    e: data=-6.0000 grad=8.0000
      a: data=2.0000 grad=-24.0000
      b: data=-3.0000 grad=16.0000
```

**Tự kiểm tra:** các con số phải khớp bản tính tay ở Bài giảng 2 mục 2. Vẽ thêm đồ thị này ra giấy, ghi data và grad cạnh mỗi nút, chụp ảnh để nộp. Muốn hình đẹp như video, cài graphviz (`sudo apt install graphviz` trên PC, `brew install graphviz` trên Mac, rồi `pip install graphviz`) và chép hàm `draw_dot` trong notebook `trace_graph.ipynb` của repo micrograd. Phần này tuỳ chọn.

### Bước 4 — Viết \_backward cho exp, tanh, relu và chạy bộ kiểm tra

**Mục tiêu:** cả 6 phép đúng; khớp sai phân hữu hạn và PyTorch trên 3 biểu thức.

Kiểm tra nhanh từng phép trước:

```bash
python -c "
from micrograd.engine import Value
x = Value(2.0); y = x ** 3; y.backward(); print(y.data, x.grad)
x = Value(0.0); y = x.exp(); y.backward(); print(y.data, x.grad)
x = Value(-1.0); y = x.relu(); y.backward(); print(y.data, x.grad)
x = Value(0.5); y = x.tanh(); y.backward(); print(round(y.data, 4), round(x.grad, 4))"
```

**Kết quả kỳ vọng:** `8.0 12.0`, `1.0 1.0`, `0.0 0.0`, `0.4621 0.7864`.

Sau đó chép `test_engine.py`. File này viết mỗi biểu thức đúng một lần. Hàm nhận `Value`, `float` hay tensor PyTorch đều chạy được, nên ta so ba cách tính trên cùng một công thức.

```python
import math
from micrograd.engine import Value

def num_grad(f, xs, h=1e-6):
    """Gradient số bằng sai phân trung tâm cho từng biến."""
    grads = []
    for i in range(len(xs)):
        up = list(xs); up[i] += h
        dn = list(xs); dn[i] -= h
        grads.append((f(*up) - f(*dn)) / (2 * h))
    return grads

# Mỗi biểu thức viết MỘT lần, dùng được cho cả Value, float và torch
def expr1(x1, x2, w1, w2, b):           # một nơ-ron tanh
    n = x1 * w1 + x2 * w2 + b
    return n.tanh() if hasattr(n, 'tanh') else math.tanh(n)

def expr2(x):                           # có relu, cộng dồn nhiều nhánh
    z = 2 * x + 2 + x
    q = z.relu() + z * x
    h = (z * z).relu()
    return h + q + q * x

def expr3(x):                           # exp, pow, chia
    ex = x.exp() if hasattr(x, 'exp') else math.exp(x)
    return (ex + x ** 3) / (1 + x ** 2)

def expr2_num(x):                       # bản float của expr2 (float không có .relu)
    z = 2 * x + 2 + x
    q = max(0.0, z) + z * x
    h = max(0.0, z * z)
    return h + q + q * x

cases = [
    ("noron tanh", expr1, expr1, [2.0, 0.0, -3.0, 1.0, 6.8813735870195432]),
    ("relu nhieu nhanh", expr2, expr2_num, [-4.0]),
    ("exp/pow/chia", expr3, expr3, [0.5]),
]

def check_numeric():
    ok_all = True
    for name, f, fnum, xs in cases:
        vs = [Value(x) for x in xs]
        out = f(*vs); out.backward()
        mine = [v.grad for v in vs]
        ref = num_grad(fnum, xs)
        ok = all(abs(a - b) < 1e-4 for a, b in zip(mine, ref))
        ok_all &= ok
        print(f"[so]    {name:<18} {'OK ' if ok else 'SAI'} micrograd={[round(g,4) for g in mine]} so={[round(g,4) for g in ref]}")
    return ok_all

def check_torch():
    try:
        import torch
    except ImportError:
        print("[torch] chua cai torch -> chay: pip install torch")
        return False
    ok_all = True
    for name, f, _, xs in cases:
        vs = [Value(x) for x in xs]
        out = f(*vs); out.backward()
        ts = [torch.tensor(x, dtype=torch.float64, requires_grad=True) for x in xs]
        tout = f(*ts); tout.backward()
        ok = abs(out.data - tout.item()) < 1e-9 and all(
            abs(v.grad - t.grad.item()) < 1e-9 for v, t in zip(vs, ts))
        ok_all &= ok
        print(f"[torch] {name:<18} {'OK ' if ok else 'SAI'} out={out.data:.6f}/{tout.item():.6f} grad={[round(v.grad,4) for v in vs]}")
    return ok_all

if __name__ == "__main__":
    a = check_numeric()
    b = check_torch()
    print("TAT CA DAT" if a and b else "CON LOI")
```

**Lệnh chạy:** `python test_engine.py`

**Kết quả kỳ vọng khi đã điền đúng 6 TODO:**

```
[so]    noron tanh         OK  micrograd=[-1.5, 0.5, 1.0, 0.0, 0.5] so=[-1.5, 0.5, 1.0, 0.0, 0.5]
[so]    relu nhieu nhanh   OK  micrograd=[46.0] so=[46.0]
[so]    exp/pow/chia       OK  micrograd=[0.7838] so=[0.7838]
[torch] noron tanh         OK  out=0.707107/0.707107 grad=[-1.5, 0.5, 1.0, 0.0, 0.5]
[torch] relu nhieu nhanh   OK  out=-20.000000/-20.000000 grad=[46.0]
[torch] exp/pow/chia       OK  out=1.418977/1.418977 grad=[0.7838]
TAT CA DAT
```

Nếu chạy ngay khi các TODO còn `pass`, ba dòng `[so]` báo `SAI` với gradient toàn 0 và dòng cuối là `CON LOI`. Đó là điểm xuất phát đúng.

**Tự kiểm tra:** biểu thức 2 là bài kiểm tra khó nhất vì x được dùng ở rất nhiều nhánh. Nó ra 46 chỉ khi mọi `_backward` đều dùng `+=`. Nếu chỉ dòng `[torch]` sai mà dòng `[so]` đúng, xem lại bảng "Nếu bị kẹt" bên dưới.

### Bước 5 — Chép nn.py: nơ-ron, lớp, MLP

**Mục tiêu:** có một mạng nhiều lớp dựng hoàn toàn từ `Value`. File này là hạ tầng, chép nguyên vào `micrograd/nn.py` và đọc hiểu từng dòng.

```python
import random
from micrograd.engine import Value

class Module:
    def zero_grad(self):
        for p in self.parameters():
            p.grad = 0.0              # xoá gradient cũ trước mỗi backward
    def parameters(self):
        return []

class Neuron(Module):
    def __init__(self, nin):
        self.w = [Value(random.uniform(-1, 1)) for _ in range(nin)]
        self.b = Value(random.uniform(-1, 1))
    def __call__(self, x):
        # w·x + b: sum bắt đầu từ self.b thay vì 0
        act = sum((wi * xi for wi, xi in zip(self.w, x)), self.b)
        return act.tanh()
    def parameters(self):
        return self.w + [self.b]

class Layer(Module):
    def __init__(self, nin, nout):
        self.neurons = [Neuron(nin) for _ in range(nout)]
    def __call__(self, x):
        outs = [n(x) for n in self.neurons]
        return outs[0] if len(outs) == 1 else outs
    def parameters(self):
        return [p for n in self.neurons for p in n.parameters()]

class MLP(Module):
    def __init__(self, nin, nouts):
        sz = [nin] + nouts
        self.layers = [Layer(sz[i], sz[i + 1]) for i in range(len(nouts))]
    def __call__(self, x):
        for layer in self.layers:
            x = layer(x)
        return x
    def parameters(self):
        return [p for l in self.layers for p in l.parameters()]
```

**Tự kiểm tra (tính tay trước):** MLP(3, \[4, 4, 1\]) có bao nhiêu tham số? Lớp 1: 4 nơ-ron × (3 trọng số + 1 bias) = 16. Lớp 2: 4 × (4 + 1) = 20. Lớp ra: 1 × (4 + 1) = 5. Tổng 41.

### Bước 6 — Train MLP trên 4 điểm

**Mục tiêu:** vòng train đầy đủ forward → zero\_grad → backward → update, loss về gần 0. Chép vào `train.py`:

```python
import random
from micrograd.nn import MLP

random.seed(1337)                      # cố định để kết quả lặp lại được
xs = [[2.0, 3.0, -1.0],
      [3.0, -1.0, 0.5],
      [0.5, 1.0, 1.0],
      [1.0, 1.0, -1.0]]
ys = [1.0, -1.0, -1.0, 1.0]            # nhãn mong muốn

model = MLP(3, [4, 4, 1])              # 3 đầu vào -> 4 -> 4 -> 1
print("so tham so:", len(model.parameters()))

lr = 0.05
for step in range(100):
    # 1) forward
    ypred = [model(x) for x in xs]
    loss = sum((yp - yt) ** 2 for yp, yt in zip(ypred, ys))
    # 2) xoá gradient cũ, rồi backward
    model.zero_grad()
    loss.backward()
    # 3) cập nhật: đi ngược hướng gradient
    for p in model.parameters():
        p.data -= lr * p.grad
    if step % 10 == 0 or step == 99:
        print(f"buoc {step:3d}  loss = {loss.data:.6f}")

print("du doan:", [round(model(x).data, 3) for x in xs])
```

**Lệnh chạy:** `python train.py`

**Kết quả kỳ vọng (đã chạy với lời giải mẫu, Python 3.12):**

```
so tham so: 41
buoc   0  loss = 6.005403
buoc  10  loss = 0.505520
buoc  20  loss = 0.053542
buoc  30  loss = 0.025741
buoc  40  loss = 0.016607
buoc  50  loss = 0.012152
buoc  60  loss = 0.009535
buoc  70  loss = 0.007823
buoc  80  loss = 0.006619
buoc  90  loss = 0.005728
buoc  99  loss = 0.005104
du doan: [0.959, -0.992, -0.96, 0.958]
```

Với cùng seed, `random.uniform` của Python cho cùng trọng số khởi đầu trên mọi máy. Chữ số cuối có thể lệch rất nhỏ vì thứ tự duyệt `set` trong topo sort đổi thứ tự cộng số thực.

**Tự kiểm tra:** loss ở bước 0 phải bằng 6.005403 bất kể `_backward` đúng hay sai, vì nó chỉ phụ thuộc forward. Nếu loss bước 0 đúng mà các bước sau không giảm, lỗi nằm trong `_backward`. Dự đoán cuối phải cùng dấu với `ys` và cách ±1 không quá 0,05.

### Bước 7 — Ba thí nghiệm để hiểu sâu

**Mục tiêu:** phá hỏng có chủ đích để thấy vai trò của từng dòng. Làm trên bản sao, xong thì khôi phục bằng `git checkout`.

1. **Bỏ `model.zero_grad()`.** Gradient các bước cũ cộng dồn mãi. Với seed trên (đã chạy), loss rơi rất nhanh rồi nhảy loạn xạ: khoảng 0 ở bước 12–13, quanh 4 (3,99 đến 4,37) ở bước 14–19. Từ khoảng bước 48 trở đi loss kẹt ở 4.0 và báo `loss = 4.000000` ở bước 99. Gradient lớn nhất tăng từ 2,2 lên hơn 32. Ghi vào README: vì sao gradient cộng dồn lại giống một learning rate cứ tăng dần.
2. **Đổi learning rate.** Chạy với lr = 0,01 / 0,05 / 0,2 / 1,0, ghi loss ở bước 99. Kết quả đã chạy: 0,053313 / 0,005104 / 0,000066 / 0,000069. Bài toán nhỏ và tanh bão hoà nên lr = 1,0 vẫn hội tụ với seed này; đừng kết luận lr lớn luôn tốt.
3. **Đổi `+=` thành `=` trong mọi `_backward`** rồi chạy `test_engine.py`. Kết quả đã chạy: nơ-ron tanh vẫn OK (mỗi giá trị chỉ dùng một lần), nhưng biểu thức 2 và 3 sai (một lần chạy cho 0 thay vì 46 và 0,6 thay vì 0,7838; con số sai đổi giữa các lần chạy, ví dụ 32, −8 hay −20 cho biểu thức 2, vì với = kết quả phụ thuộc thứ tự duyệt set \_prev). Bài học: một bộ test chỉ gồm biểu thức dạng cây sẽ không bắt được lỗi này.

### Nếu bị kẹt

Dùng gợi ý theo thứ tự. Chỉ mở tầng sau khi đã thử tầng trước ít nhất 15 phút.

**Tầng 1 — gợi ý nhẹ.**

- Mọi `_backward` đều có cùng dạng: `dau_vao.grad += local_gradient * out.grad`. Chỉ khác nhau ở local gradient.
- Local gradient của từng phép nằm trong bảng ở Bài giảng 2 mục 3.
- Trong `__mul__`, giá trị của bên kia là `other.data`, không phải `other`. Cộng một `Value` vào `float` sẽ sinh lỗi hoặc tạo đồ thị mới.

**Tầng 2 — gợi ý vừa.**

- Cộng: local gradient là 1 cho cả hai, nên cả hai nhận nguyên `out.grad`.
- Pow: local gradient là `k * self.data ** (k - 1)`.
- Exp: local gradient là `out.data` (vì đạo hàm của e^x là chính nó).
- Tanh: biến `t` đã được tính sẵn bên ngoài `_backward`; dùng `1 - t**2`.
- Relu: local gradient là `1.0 if out.data > 0 else 0.0`.

**Tầng 3 — gợi ý mạnh (lời giải cho hai phép đầu; bốn phép còn lại tự suy theo cùng mẫu).**

```python
# trong __add__
        def _backward():
            self.grad += 1.0 * out.grad
            other.grad += 1.0 * out.grad

# trong __mul__
        def _backward():
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad
```

**Bảng triệu chứng → nguyên nhân.**

| Triệu chứng | Nguyên nhân hay gặp |
| --- | --- |
| Mọi gradient bằng 0 | Còn `pass`, hoặc quên `out._backward = _backward` |
| `a + a` cho grad 1 thay vì 2 | Dùng `=` thay vì `+=` |
| Biểu thức 3 sai, biểu thức 1 đúng | `__pow__` sai (phép chia dùng `** -1`) hoặc exp sai |
| `TypeError: unsupported operand` khi gọi `2 * x` | Thiếu `__rmul__` (khung đã có, kiểm tra bạn không xoá nhầm) |
| `[so]` OK nhưng `[torch]` SAI ở phần out | Bạn sửa forward khác đi, hoặc tạo tensor không phải float64 |
| `[torch] chua cai torch` | Chưa kích hoạt venv: `source .venv/bin/activate` |
| Loss bước 0 khác 6.005403 | Khác seed, khác thứ tự tạo tham số, hoặc sửa `nn.py` |
| Loss giảm rồi nhảy vọt lên 4.0 | Quên `zero_grad()` |

### Tiêu chí đạt

- [ ] `python test_engine.py` in `TAT CA DAT`, có đủ 3 dòng `[torch] ... OK`.
- [ ] `python train.py` cho loss ở bước 99 nhỏ hơn 0,01 và 4 dự đoán cùng dấu với `ys`.
- [ ] Ảnh chụp đồ thị (a·b + c)² vẽ tay, có data và grad tại mọi nút, khớp output của `print_graph`.
- [ ] Bảng kết quả 3 thí nghiệm ở Bước 7.
- [ ] Tự giải thích được, không nhìn tài liệu, dòng code của cả 6 `_backward`.
- [ ] Code được commit vào Git, mỗi bước một commit.

### README cần nộp

Viết `README.md` ngắn (1–2 trang) gồm đúng các mục sau:

1. **Môi trường:** máy dùng (PC hay Mac), phiên bản Python và PyTorch.
2. **Kết quả kiểm tra:** dán nguyên output của `test_engine.py`.
3. **Kết quả train:** dán output của `train.py`; ghi loss đầu và loss cuối.
4. **Đồ thị tính toán:** ảnh vẽ tay (a·b + c)² với a = 2, b = −3, c = 10.
5. **Thí nghiệm:** bảng 3 dòng (thay đổi, kết quả, giải thích một câu).
6. **Trả lời 3 câu hỏi của tuần**, mỗi câu 3–5 câu văn: chain rule trên đồ thị (dựa vào hình mục 4); vì sao `+=`; vì sao `zero_grad`.
7. **Điều khó nhất:** một đoạn ngắn về chỗ bạn bị kẹt và cách gỡ.

## Bài tập có lời giải

Mười bài, xếp từ dễ đến khó. Làm ra giấy trước, chỉ mở lời giải khi đã có đáp số. Mọi con số trong lời giải đã được kiểm tra bằng Python.

### Bài 1 — Tám đạo hàm (tính tay, buổi 1)

**Đề.** Tính tay đạo hàm tại x = 1 của: x³ − 2x; (3x + 1)²; e^(2x); log(1 + x²); 1/x; x·e^x; sin(x²); tanh(x). Sau đó viết `derivs.py` kiểm tra bằng sai phân trung tâm.

**Lời giải.**

| Hàm | Quy tắc | Đạo hàm | Giá trị tại x = 1 |
| --- | --- | --- | --- |
| x³ − 2x | lũy thừa | 3x² − 2 | 1 |
| (3x + 1)² | chain: u = 3x + 1 | 2u·3 = 6(3x + 1) | 24 |
| e^(2x) | chain: u = 2x | 2e^(2x) | 2e² ≈ 14,7781 |
| log(1 + x²) | chain: u = 1 + x² | 2x / (1 + x²) | 1 |
| 1/x | lũy thừa, x^(−1) | −1/x² | −1 |
| x·e^x | tích | (1 + x)e^x | 2e ≈ 5,4366 |
| sin(x²) | chain: u = x² | 2x·cos(x²) | 2cos 1 ≈ 1,0806 |
| tanh(x) | bảng | 1 − tanh²x | ≈ 0,4200 |

```python
import math
# 8 hàm: (tên, f, đạo hàm tính tay)
funcs = [
    ("x^3 - 2x",    lambda x: x**3 - 2*x,          lambda x: 3*x**2 - 2),
    ("(3x+1)^2",    lambda x: (3*x + 1)**2,        lambda x: 6*(3*x + 1)),
    ("e^(2x)",      lambda x: math.exp(2*x),       lambda x: 2*math.exp(2*x)),
    ("log(1+x^2)",  lambda x: math.log(1 + x**2),  lambda x: 2*x / (1 + x**2)),
    ("1/x",         lambda x: 1/x,                 lambda x: -1 / x**2),
    ("x*e^x",       lambda x: x*math.exp(x),       lambda x: (1 + x)*math.exp(x)),
    ("sin(x^2)",    lambda x: math.sin(x**2),      lambda x: 2*x*math.cos(x**2)),
    ("tanh(x)",     lambda x: math.tanh(x),        lambda x: 1 - math.tanh(x)**2),
]
def num(f, x, h=1e-5):
    return (f(x + h) - f(x - h)) / (2*h)   # sai phân trung tâm
x = 1.0
for name, f, df in funcs:
    a, b = df(x), num(f, x)
    rel = abs(a - b) / max(1e-12, abs(a) + abs(b))
    print(f"{name:<11} tay={a:10.6f}  so={b:10.6f}  sai_so_tuong_doi={rel:.1e}")
```

Kết quả (đã chạy): cả 8 dòng khớp tới 6 chữ số thập phân, sai số tương đối từ 1e-12 đến 1e-10. Ví dụ `e^(2x)      tay= 14.778112  so= 14.778112  sai_so_tuong_doi=3.4e-11`. Dùng sai số tương đối vì đạo hàm 14,8 và đạo hàm 0,42 không nên so bằng cùng một ngưỡng tuyệt đối.

### Bài 2 — Learning rate nhỏ (tính tay)

**Đề.** Với f(w) = (w − 3)², w₀ = 0. (a) Sau 20 bước với η = 0,01, w bằng bao nhiêu? (b) Với η = 0,1, cần ít nhất bao nhiêu bước để |w − 3| < 0,01?

**Lời giải.**

1. Mỗi bước, khoảng cách d = w − 3 nhân với (1 − 2η).
2. (a) Hệ số 1 − 0,02 = 0,98. Sau 20 bước: d = −3 × 0,98²⁰ = −3 × 0,6676 = −2,0028. Vậy w ≈ 0,9972. Sau 20 bước mới đi được một phần ba quãng đường.
3. (b) Cần 3 × 0,8^t < 0,01, tức 0,8^t < 1/300. Lấy log: t > ln 300 / ln 1,25 = 5,704 / 0,2231 ≈ 25,56. Vậy cần 26 bước.

### Bài 3 — Chain rule cho nơ-ron sigmoid (tính tay)

**Đề.** z = w·x + b, s = σ(z) = 1/(1 + e^(−z)), L = (s − y)². Cho x = 1, w = 2, b = −1, y = 0. Tính dL/dw và dL/db. Biết σ'(z) = σ(z)·(1 − σ(z)).

**Lời giải.**

1. Forward: z = 2 × 1 − 1 = 1. s = σ(1) = 0,7311. L = 0,7311² = 0,5344.
2. dL/ds = 2(s − y) = 1,4621.
3. ds/dz = s(1 − s) = 0,7311 × 0,2689 = 0,1966.
4. dL/dz = 1,4621 × 0,1966 = 0,2875.
5. dz/dw = x = 1, nên dL/dw = 0,2875. dz/db = 1, nên dL/db = 0,2875.

Nhận xét: σ' tối đa chỉ 0,25 (tại z = 0). Qua nhiều lớp sigmoid, gradient bị nhân với các số ≤ 0,25 và teo nhanh. Đây là một lý do mạng sâu hiện đại ít dùng sigmoid cho lớp ẩn.

### Bài 4 — Giá trị dùng hai lần (vẽ đồ thị + backprop tay)

**Đề.** f = (a + b)·(b + c) với a = 1, b = 2, c = 3. Vẽ đồ thị, tính df/da, df/db, df/dc.

**Lời giải.**

```mermaid
flowchart LR
    a["a = 1"] --> p1(("+"))
    b["b = 2"] --> p1
    b --> p2(("+"))
    c["c = 3"] --> p2
    p1 --> u["u = 3"]
    p2 --> v["v = 5"]
    u --> m(("×"))
    v --> m
    m --> f["f = 15"]
```

1. Forward: u = a + b = 3, v = b + c = 5, f = 15.
2. Nút × "đổi chéo": df/du = v = 5; df/dv = u = 3.
3. a chỉ đi qua u: df/da = 5 × 1 = 5.
4. c chỉ đi qua v: df/dc = 3 × 1 = 3.
5. b đi qua cả u và v: df/db = 5 + 3 = 8. Đây là chỗ `+=` bắt buộc.

Kiểm tra bằng micrograd (đã chạy): `15.0 5.0 8.0 3.0`. Kiểm tra bằng đại số: f = ab + ac + b² + bc, nên ∂f/∂b = a + 2b + c = 1 + 4 + 3 = 8.

### Bài 5 — Phép chia không cần \_backward riêng (giải thích + tính tay)

**Đề.** Trong engine, `x / y` được viết là `x * y**-1`. Với x = 6, y = 2, tính gradient của x và y đi qua đường này. So với công thức đạo hàm của thương.

**Lời giải.**

1. Đặt r = y^(−1) = 0,5; out = x·r = 3.
2. Nút ×: d(out)/dx = r = 0,5; d(out)/dr = x = 6.
3. Nút pow (k = −1): dr/dy = −1 × y^(−2) = −0,25. Vậy d(out)/dy = 6 × (−0,25) = −1,5.
4. Công thức trực tiếp: ∂(x/y)/∂x = 1/y = 0,5 và ∂(x/y)/∂y = −x/y² = −1,5. Khớp.

Micrograd (đã chạy) in `3.0 0.5 -1.5`. Bài học: phép nào ghép từ phép đã có backward thì tự động có backward đúng.

### Bài 6 — Đọc code tìm lỗi

**Đề.** Một bạn nộp hai hàm dưới đây. `test_engine.py` báo dòng đầu: `[so] noron tanh SAI micrograd=[0.4464, 0.0, -0.6695, 0.2232, 0.2232] so=[-1.5, 0.5, 1.0, 0.0, 0.5]`. Tìm hai lỗi và giải thích các con số sai.

```python
    def __mul__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other), '*')
        def _backward():
            self.grad += self.data * out.grad
            other.grad += other.data * out.grad
        out._backward = _backward
        return out

    def tanh(self):
        t = math.tanh(self.data)
        out = Value(t, (self,), 'tanh')
        def _backward():
            self.grad += (1 - self.data ** 2) * out.grad
        out._backward = _backward
        return out
```

**Lời giải.**

1. **Lỗi trong tanh:** dùng `self.data` (là n = 0,8814) thay vì `t` (là o = 0,7071). Local gradient thành 1 − 0,8814² = 0,2232 thay vì 0,5. Đó là lý do b.grad ra 0,2232.
2. **Lỗi trong nhân:** mỗi bên nhân với giá trị của chính mình, không "đổi chéo". x1.grad = x1 × 0,2232 = 0,4464; w1.grad = w1 × 0,2232 = −0,6695; w2.grad = 1 × 0,2232; x2.grad = 0.
3. Sửa: `(1 - t ** 2)` trong tanh; `self.grad += other.data * out.grad` và `other.grad += self.data * out.grad` trong nhân.

Đã chạy bản lỗi này: hai biểu thức còn lại cũng SAI (1122,0 thay vì 46; 3,7427 thay vì 0,7838). Một lỗi ở phép nhân lan ra mọi biểu thức.

### Bài 7 — Vòng train sai thứ tự (đọc code)

**Đề.** Ai đó viết vòng train như sau. Dự đoán loss qua các bước, rồi giải thích.

```python
for step in range(100):
    ypred = [model(x) for x in xs]
    loss = sum((yp - yt) ** 2 for yp, yt in zip(ypred, ys))
    loss.backward()
    model.zero_grad()          # <- đặt sau backward
    for p in model.parameters():
        p.data -= lr * p.grad
```

**Lời giải.** `zero_grad` xoá gradient ngay sau khi vừa tính. Mọi `p.grad` bằng 0 lúc cập nhật, nên tham số không đổi. Loss đứng yên mãi ở 6.005403 (đã chạy với seed 1337). Thứ tự đúng: `zero_grad` → `backward` → update, hoặc backward → update → `zero_grad`. Quan trọng là xoá trước backward kế tiếp và sau update hiện tại.

### Bài 8 — Thêm sigmoid vào Value (viết code)

**Đề.** Viết phương thức `sigmoid()` có `_backward` riêng. Kiểm tra bằng cách so với cách ghép `1 / (1 + (-x).exp())`.

**Lời giải.** Dùng σ' = σ(1 − σ), tính từ đầu ra như mẹo của tanh.

```python
import math
from micrograd.engine import Value

def sigmoid(self):
    s = 1 / (1 + math.exp(-self.data))
    out = Value(s, (self,), 'sigmoid')
    def _backward():
        self.grad += s * (1 - s) * out.grad    # sigma' = sigma(1 - sigma)
    out._backward = _backward
    return out
Value.sigmoid = sigmoid        # gắn thêm phương thức vào class

# Kiểm tra: so với cách ghép từ exp, cộng, chia
x1 = Value(1.0); y1 = x1.sigmoid(); y1.backward()
x2 = Value(1.0); y2 = 1 / (1 + (-x2).exp()); y2.backward()
print(f"sigmoid rieng: data={y1.data:.6f} grad={x1.grad:.6f}")
print(f"ghep tu exp  : data={y2.data:.6f} grad={x2.grad:.6f}")
```

Kết quả (đã chạy): cả hai dòng `data=0.731059 grad=0.196612`. Bản riêng tạo 1 nút thay vì 5 nút. PyTorch cũng viết backward riêng cho các hàm hay dùng vì lý do này: ít nút hơn, ít bộ nhớ hơn, ổn định số học hơn.

### Bài 9 — Vì sao không train bằng sai phân hữu hạn (giải thích)

**Đề.** Sai phân trung tâm cho gradient đúng đến \~1e-10. Vậy sao không dùng nó để train luôn? Ước lượng chi phí cho MLP 41 tham số và cho một model 8 tỉ tham số.

**Lời giải.**

1. Sai phân trung tâm cần 2 lần forward cho mỗi tham số. MLP 41 tham số: 82 forward mỗi bước. Backprop: 1 forward + 1 backward, tổng cỡ 2–3 forward.
2. Model 8 tỉ tham số: 16 tỉ forward mỗi bước. Giả sử mỗi forward mất 0,1 giây, một bước tốn 1,6 tỉ giây, khoảng 50 năm. Backprop vẫn chỉ cỡ 2–3 forward.
3. Ngoài ra float16/bf16 dùng khi train có rất ít chữ số, nên sai phân mất chính xác.
4. Kết luận: sai phân là công cụ **kiểm tra** trên vài tham số, không phải công cụ **train**.

### Bài 10 — Hai lần backward không xóa gradient (Khó)

**Đề.** Dùng engine của Lab 1. Với a = 2, b = −3, c = 10, f = −2, đặt d = a·b, e = d + c, L = e·f. Gọi `L.backward()` hai lần liên tiếp, không xóa `.grad` ở giữa. Dự đoán `a.grad` sau mỗi lần trước khi chạy. Vì sao lần hai không phải 12?

```python
from micrograd.engine import Value

a, b = Value(2.0), Value(-3.0)
c, f = Value(10.0), Value(-2.0)
d = a * b
e = d + c
L = e * f
L.backward()
print("lần 1: a.grad =", a.grad, "| d.grad =", d.grad, "| e.grad =", e.grad)
L.backward()                     # không xóa grad trước
print("lần 2: a.grad =", a.grad, "| d.grad =", d.grad, "| e.grad =", e.grad)
```

**Lời giải.**

1. Lần 1, đi ngược từ L = e·f: e.grad = f = −2. Phép cộng chuyển nguyên xuống: d.grad = −2. Phép nhân đổi chéo: a.grad = b · d.grad = (−3)(−2) = 6.
2. Lần 2, `backward()` đặt lại L.grad = 1, nhưng các nút khác vẫn giữ gradient cũ. e.grad += −2, thành −4.
3. `_backward` của phép cộng đẩy **toàn bộ** e.grad hiện tại (−4) xuống: d.grad = −2 + (−4) = −6.
4. a nhận thêm b · d.grad = (−3)(−6) = 18, cộng 6 cũ thành 24.
5. Gradient cũ không chỉ cộng thêm một lần, mà còn bị khuếch đại khi đi qua các nút trung gian. Vì vậy kết quả là 24, không phải 12.

Kết quả chạy thử (bản engine tối giản có `+`, `×` và `backward` như Lab 1):

```bash
lần 1: a.grad = 6.0 | d.grad = -2.0 | e.grad = -2.0
lần 2: a.grad = 24.0 | d.grad = -6.0 | e.grad = -4.0
```

Trong vòng train thật, đồ thị được dựng mới mỗi bước nên nút trung gian luôn bắt đầu từ 0; chỉ tham số (nút lá) bị cộng dồn. Đó là lý do `zero_grad()` chỉ cần xóa gradient của tham số. Gradient accumulation khi fine-tune cũng dựa vào đúng hành vi cộng dồn này, nhưng mỗi lần backward chạy trên một đồ thị mới của một batch nhỏ.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Gradient đúng khi mỗi biến dùng một lần, sai khi dùng nhiều lần | `=` thay vì `+=` trong `_backward` | Đổi hết thành `+=`; thêm test `a + a` |
| Mọi gradient bằng 0 | Quên `out._backward = _backward`, hoặc quên `self.grad = 1.0` trong `backward()` | Kiểm tra hai dòng đó |
| Chỉ nút cuối và các đầu vào trực tiếp của nó có gradient | Gọi `_backward` theo thứ tự topo xuôi | Duyệt `reversed(topo)` |
| Gradient tanh hơi sai (0,22 thay vì 0,5) | Dùng `self.data` thay vì `t` trong `1 - t**2` | Dùng đầu ra `t` |
| Gradient đúng dấu nhưng sai độ lớn ở phép nhân | Không "đổi chéo" | `self` nhận `other.data`, `other` nhận `self.data` |
| Loss không đổi qua các bước | `zero_grad` đặt giữa backward và update; hoặc quên cập nhật `p.data` | Đúng thứ tự zero\_grad → backward → update |
| Loss giảm rồi vọt lên, dao động | Quên `zero_grad`, hoặc learning rate quá lớn | Thêm `zero_grad`; giảm lr 3–10 lần |
| Loss thành `nan` hoặc `OverflowError` | exp của số quá lớn (e^710 tràn float64) do lr quá lớn | Giảm lr; với sigmoid/exp dùng dạng ổn định số học |
| PyTorch lệch micrograd ở chữ số thứ 7–8 | Tensor PyTorch đang là float32 | Tạo tensor với `dtype=torch.float64` |
| `t.grad` là `None` trong PyTorch | Tensor không phải lá, hoặc thiếu `requires_grad=True` | Đặt `requires_grad=True` cho tensor lá; nút trung gian cần `.retain_grad()` |
| Đạo hàm tính tay lệch đúng một hệ số so với sai phân | Quên nhân đạo hàm của hàm bên trong, ví dụ viết (e^(2x))' = e^(2x) | Đặt biến trung gian u, viết đủ dy/du · du/dx |
| Sai phân ra 0 hoặc nhảy lung tung | h quá nhỏ: trừ hai số gần bằng nhau làm mất chữ số | Sai phân trung tâm với h khoảng 1e-5, tính bằng float64 |
| Đạo hàm của log lệch hệ số khoảng 2,303 | Dùng `math.log10`, trong khi 1/x đúng cho log tự nhiên | Dùng `math.log` |
| Loss tăng đều mỗi bước dù learning rate nhỏ | Viết `w = w + lr * grad`: đang leo dốc | Đổi thành dấu trừ |
| Bài nhiều biến cho kết quả khác bạn khác dù cùng lr | Cập nhật x xong mới tính gradient theo y tại x mới | Tính toàn bộ gradient tại điểm cũ, rồi cập nhật mọi biến cùng lúc |
| `AttributeError: 'int' object has no attribute 'data'` khi viết `a + 1` | `__add__` chưa bọc số thường thành `Value` | Thêm dòng `other = other if isinstance(other, Value) else Value(other)` |
| `TypeError: unsupported operand type(s) for *: 'int' and 'Value'`, hoặc `sum(...)` báo lỗi | Số thường đứng bên trái `Value`; thiếu `__rmul__` / `__radd__` | Thêm `__rmul__` và `__radd__` gọi lại `__mul__`, `__add__` |
| `ExecutableNotFound: failed to execute 'dot'` khi vẽ đồ thị | Mới cài gói Python graphviz, chưa cài chương trình Graphviz của hệ điều hành | `sudo apt install -y graphviz` (PC) hoặc `brew install graphviz` (Mac); hoặc dùng `print_graph` |

## Câu hỏi tự kiểm tra

Mười hai câu. Trả lời bằng lời trước, với câu có số thì tính tay rồi kiểm tra bằng Python. Người hướng dẫn chấm theo ý chính trong đáp án mẫu. Các con số về sai phân và float32/float64 đã chạy thử bằng Python 3.13 và NumPy trên CPU.

### Câu 1. Đạo hàm f'(x) đo cái gì? Giải thích bằng ví dụ f(x) = x² tại x = 3.

**Đáp án mẫu.** Đạo hàm là độ nhạy: nhích x lên một lượng rất nhỏ h thì f thay đổi khoảng f'(x)·h. Với f(x) = x², f'(x) = 2x nên f'(3) = 6. Kiểm tra: f(3,001) = 9,006001, tăng 0,006001 so với 9, gần bằng 6 × 0,001. Dấu cho biết hướng: đạo hàm dương thì tăng x làm f tăng. Trong train, f là loss và x là một tham số; đạo hàm cho biết nên vặn tham số về phía nào để loss giảm.

### Câu 2. Phát biểu chain rule. Tính dy/dx với y = (3x + 1)² bằng chain rule.

**Đáp án mẫu.** Nếu y phụ thuộc u và u phụ thuộc x thì dy/dx = (dy/du)·(du/dx): độ nhạy nhân dọc theo chuỗi, như ba bánh răng truyền chuyển động. Đặt u = 3x + 1, y = u². Khi đó dy/du = 2u và du/dx = 3, nên dy/dx = 2u · 3 = 6(3x + 1). Tại x = 1: 6 × 4 = 24. Backpropagation chỉ là áp chain rule lặp lại trên đồ thị tính toán, từ loss lùi về từng tham số.

### Câu 3. Vì sao sai phân trung tâm chính xác hơn sai phân tiến? Cho số cụ thể với f(x) = x³ tại x = 2.

**Đáp án mẫu.** Sai phân tiến \[f(x + h) − f(x)\] / h có sai số tỉ lệ với h; sai phân trung tâm \[f(x + h) − f(x − h)\] / (2h) có sai số tỉ lệ với h², vì phần cong bậc hai hai bên triệt tiêu nhau. Với x³ tại x = 2, đáp án đúng là 12. h = 0,1: sai phân tiến lệch 0,61, trung tâm lệch 0,01. h = 0,01: tiến lệch 0,0601, trung tâm lệch 0,0001. Giảm h 10 lần thì sai số tiến giảm 10 lần, còn trung tâm giảm 100 lần.

### Câu 4. Nếu sai phân tính được đạo hàm, sao không dùng nó để train model luôn?

**Đáp án mẫu.** Sai phân phải nhích từng tham số một rồi chạy lại model. Model có N tham số thì mỗi bước train cần khoảng N lần forward (sai phân trung tâm cần 2N). Với một triệu tham số là một triệu lần chạy model cho một bước; với hàng tỉ tham số là không thể. Backpropagation tính đủ mọi đạo hàm với chi phí chỉ cỡ vài lần forward. Sai phân vẫn rất có ích nhưng để **kiểm tra** code backward trên vài điểm, như `test_engine.py` trong lab.

### Câu 5. Khi kiểm tra gradient bằng sai phân, vì sao nên dùng float64 và tránh điểm gãy như ReLU tại 0?

**Đáp án mẫu.** Khi h rất nhỏ, tử số là hiệu của hai số gần bằng nhau, nên sai số làm tròn bị phóng to. Với eˣ tại x = 1 (đáp án ≈ 2,71828): float32 với h = 0,01 lệch khoảng 3,6e-5, nhưng với h = 1e-7 ra 1,19, sai 1,53, vô nghĩa. Float64 với h = 1e-4 chỉ lệch khoảng 4,5e-9. Tại điểm gãy, đạo hàm không tồn tại: sai phân trung tâm của ReLU tại 0 cho 0,5 (trung bình hai bên), còn code backward cho 0 hoặc 1, nên test báo sai dù code đúng. Quy tắc: kiểm tra bằng float64, h khoảng 1e-5 đến 1e-6, chọn điểm xa chỗ gãy.

### Câu 6. Gradient của f(x, y) là gì? Vì sao bước cập nhật có dấu trừ?

**Đáp án mẫu.** Gradient là vector gom các đạo hàm riêng (∂f/∂x, ∂f/∂y): mỗi thành phần là độ nhạy theo một biến khi giữ các biến khác cố định. Gradient chỉ hướng f tăng nhanh nhất, độ dài của nó là tốc độ tăng theo hướng đó. Ta muốn loss **giảm**, nên đi ngược gradient: w ← w − lr·∇L. Với model có hàng tỉ tham số, gradient là một vector hàng tỉ số, và PyTorch lưu từng phần của nó trong `p.grad` của từng tham số.

### Câu 7. Với f(w) = (w − 3)², gradient descent với lr = 0,1; 0,5; 0,9; 1,1 cho kết quả thế nào? Vì sao?

**Đáp án mẫu.** Gradient là 2(w − 3), nên sau mỗi bước khoảng cách tới đích nhân với (1 − 2·lr). lr = 0,1: hệ số 0,8, tiến dần về 3, chậm mà chắc. lr = 0,5: hệ số 0, tới đúng 3 sau một bước (chỉ đúng với hàm bậc hai này). lr = 0,9: hệ số −0,8, nhảy qua lại hai bên đích nhưng vẫn hội tụ. lr = 1,1: hệ số −1,2, mỗi bước xa thêm 20%, phân kỳ. Hội tụ khi |1 − 2·lr| < 1, tức 0 < lr < 1. Khi train LLM, loss vọt lên hoặc thành `nan` thường là dấu hiệu lr quá lớn.

### Câu 8. Local gradient là gì? Viết local gradient của c = a + b và c = a·b, rồi viết câu lệnh cập nhật `.grad` tương ứng.

**Đáp án mẫu.** Local gradient là đạo hàm của đầu ra một nút theo từng đầu vào của chính nút đó, không cần biết phần còn lại của đồ thị. Phép cộng: ∂c/∂a = 1, ∂c/∂b = 1, nên nó chuyển nguyên gradient xuống: `a.grad += c.grad`, `b.grad += c.grad`. Phép nhân: ∂c/∂a = b, ∂c/∂b = a, nên gradient “đổi chéo”: `a.grad += b.data * c.grad`, `b.grad += a.data * c.grad`. Gradient đi vào một đầu vào bằng local gradient nhân với gradient từ trên truyền xuống; đó chính là chain rule.

### Câu 9. Vì sao `backward()` phải gọi `_backward` của các nút theo thứ tự topo đảo ngược?

**Đáp án mẫu.** Một nút chỉ được đẩy gradient xuống con khi gradient của chính nó đã đủ, tức mọi nút dùng nó phía trên đã gửi xong phần của mình. Thứ tự topo xếp mỗi nút sau mọi nút nó phụ thuộc; đảo ngược lại thì nút loss đứng đầu và mỗi nút chỉ xử lý sau tất cả nút dùng nó. Nếu duyệt xuôi, lá sẽ chạy `_backward` khi gradient phía trên còn bằng 0, và triệu chứng là chỉ nút cuối và các đầu vào trực tiếp của nó có gradient. Trước vòng lặp phải đặt `self.grad = 1.0` cho nút loss, vì dL/dL = 1.

### Câu 10. Vì sao `_backward` dùng `+=` thay vì `=`? Việc cộng dồn này dẫn tới hệ quả gì trong vòng train?

**Đáp án mẫu.** Một biến có thể được dùng ở nhiều nơi; theo chain rule nhiều biến, gradient của nó là tổng đóng góp từ mọi đường. Ví dụ b = a + a: đáp án db/da = 2, nhưng dùng `=` thì lần gán thứ hai ghi đè lần đầu và ra 1. Hệ quả là `.grad` giữ lại giá trị giữa các lần gọi `backward`, nên mỗi bước train phải xóa về 0 trước (`zero_grad`); quên thì gradient cũ cộng vào và loss dao động. PyTorch cũng cộng dồn vào `.grad` của các tensor lá y như vậy. Mặt tốt: cố ý backward nhiều batch nhỏ rồi mới update một lần là gradient accumulation, kỹ thuật sẽ dùng khi fine-tune trên card 8 GB.

### Câu 11. Backward của tanh là gì? Đạo hàm của sigmoid lớn nhất bằng bao nhiêu, và điều đó gây ra vấn đề gì cho mạng sâu?

**Đáp án mẫu.** Với t = tanh(x), dt/dx = 1 − t², nên `_backward` viết `x.grad += (1 - t**2) * out.grad`, dùng đầu ra t chứ không phải x. Với sigmoid σ, σ' = σ(1 − σ), lớn nhất bằng 0,25 tại x = 0. Qua 10 lớp sigmoid, gradient bị nhân với tối đa 0,25¹⁰ ≈ 9,5e-7, gần như biến mất; các lớp đầu không học được. Đây là hiện tượng vanishing gradient. Transformer hiện đại tránh nó bằng hàm kích hoạt kiểu GELU/SwiGLU, chuẩn hoá, và residual connection: phép cộng có local gradient bằng 1 nên gradient đi thẳng qua.

### Câu 12. Micrograd và PyTorch autograd giống và khác nhau ở đâu? Khi nào `t.grad` trong PyTorch là `None`?

**Đáp án mẫu.** Giống: cả hai ghi lại đồ thị khi forward, mỗi phép toán biết local gradient của mình, `backward()` duyệt ngược theo thứ tự topo và cộng dồn vào `.grad`. Khác: micrograd làm việc với từng số vô hướng bằng Python thuần nên rất chậm; PyTorch làm với cả tensor, chạy code C++/CUDA, có hàng trăm phép toán và chạy được trên GPU. PyTorch mặc định dùng float32, nên so với micrograd (float64) sẽ lệch ở chữ số thứ 7–8 trừ khi tạo tensor với `dtype=torch.float64`. `t.grad` là `None` khi tensor không có `requires_grad=True`, hoặc khi nó là nút trung gian (không phải lá); muốn giữ gradient của nút trung gian thì gọi `.retain_grad()` trước khi backward.

### Nguồn đọc thêm

- [3Blue1Brown — Essence of Calculus](https://www.youtube.com/playlist?list=PLZHQObOWTQDMsr9K-rj53DwVRMYO3t5Yr): đạo hàm, chain rule bằng hình.
- [3Blue1Brown — Neural Networks](https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi): gradient descent và backpropagation trên mạng nơ-ron.
- [Karpathy — The spelled-out intro to neural networks and backpropagation: building micrograd](https://www.youtube.com/watch?v=VMj-3S1tku0): video gốc của lab tuần này.
- [karpathy/micrograd trên GitHub](https://github.com/karpathy/micrograd): mã nguồn engine và notebook `trace_graph.ipynb` để vẽ đồ thị.
- [PyTorch: Automatic Differentiation with torch.autograd](https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html): `requires_grad`, `.grad` chỉ có ở nút lá, gradient cộng dồn và cách xóa về 0.
