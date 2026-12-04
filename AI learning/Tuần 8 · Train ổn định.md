# Tuần 8 — Train ổn định

## Tổng quan tuần 8 — Train ổn định

Tuần 7 bạn đã có MLP Lab 3: nhìn 3 ký tự trước, đoán ký tự sau trên danh sách tên người Việt. Model chạy được, loss có giảm. Tuần này trả lời câu hỏi khó hơn: **model có đang học tốt không, và nếu không thì hỏng ở đâu?** Đây là kỹ năng mà mọi người train LLM dùng hằng ngày. Một lần train GPT lớn tốn hàng triệu đô la, nên phải phát hiện sai sót trong vài trăm bước đầu, không đợi đến cuối.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau trên MLP Lab 3:

1. Tính trước loss ban đầu kỳ vọng −log(1/V) và giải thích được khi loss thật ở bước 0 lệch xa con số đó.
2. Vẽ histogram activation tanh; đưa tỉ lệ nơ-ron bão hoà (|h| > 0,97) từ trên 50% xuống dưới 10% bằng khởi tạo Kaiming.
3. Thêm BatchNorm, vẽ biểu đồ tỉ lệ update/data theo từng lớp; giữ các đường quanh 10⁻³ (log10 ≈ −3, sai lệch trong khoảng ±0,5).
4. Viết tay được bước cập nhật SGD, momentum, Adam, AdamW; tính tay 3 bước Adam khớp với code đến 4 chữ số.
5. Vẽ 4 đường loss (SGD, SGD + momentum, AdamW, AdamW + warmup + cosine) trên cùng một hình và giải thích thứ tự của chúng.
6. Nộp checklist 1 trang "khi loss không giảm" có ít nhất 10 mục, mỗi mục ghi triệu chứng → cách kiểm tra → cách sửa.

### Kiến thức cần có

| Cần có | Học ở đâu | Tự kiểm tra nhanh |
| --- | --- | --- |
| Đạo hàm, quy tắc chuỗi, backprop | Chặng 1 (micrograd) | Đạo hàm của tanh(x) là gì? (1 − tanh²(x)) |
| Phương sai, độ lệch chuẩn | Chặng 1 (toán) | Nhân một biến với 3 thì phương sai nhân mấy? (9) |
| Softmax, cross-entropy, negative log-likelihood | Tuần 7, bài giảng 1 | Xác suất đúng 0,25 thì loss bằng bao nhiêu? (ln 4 ≈ 1,386) |
| Embedding, MLP Bengio, minibatch, train/val/test | Tuần 7, bài giảng 2 và Lab 3 | Shape của đầu vào lớp ẩn khi block 3, embedding 10? (B × 30) |
| PyTorch cơ bản: tensor, `requires_grad`, `.backward()` | Tuần 7 | Vì sao phải gọi `zero_grad` trước `backward`? |

Nếu một dòng ở cột cuối còn lúng túng, đọc lại tuần tương ứng trước khi vào buổi 1.

### Bản đồ khái niệm

| Khái niệm tuần này | Dùng lại ở đâu |
| --- | --- |
| Loss ban đầu −log(1/V) | Bước kiểm tra đầu tiên của Lab 5 (GPT, tuần 10) và mọi lần pretrain sau này |
| Khởi tạo Xavier/Kaiming | Mọi lớp `nn.Linear` của PyTorch; khởi tạo std 0,02 kiểu GPT-2 ở tuần 10 |
| Bão hoà tanh, ReLU chết | Lý do MLP trong Transformer dùng GELU/SwiGLU (chặng 3) |
| Histogram, tỉ lệ update/data | Công cụ chẩn đoán cho Lab 5 và fine-tune LoRA (chặng 3) |
| BatchNorm | CNN thị giác; nền để hiểu LayerNorm |
| LayerNorm, RMSNorm | Mỗi khối Transformer (tuần 10); Llama và nhiều LLM mở dùng RMSNorm |
| Residual connection | Xương sống của mọi Transformer sâu |
| SGD, momentum, Adam, AdamW | AdamW là optimizer của Lab 5 và hầu hết LLM đã công bố |
| Warmup + cosine | Lịch learning rate của Lab 5 và các bài báo GPT-3, Llama |
| Gradient clipping | Chống loss nổ khi train GPT (tuần 10) và fine-tune |
| Bộ nhớ optimizer (m, v) | Tính VRAM khi fine-tune trên RTX 5060 8 GB (chặng 3) |

### Lịch 4 buổi

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Loss ban đầu, khởi tạo, activation bão hoà | [Karpathy — makemore Part 3](https://www.youtube.com/watch?v=P6sfmUTpUmc), khoảng 40 phút đầu (đến trước phần BatchNorm) + Bài giảng 1 mục 1–4 | `hist_truoc.png`, `hist_sau.png`, bảng loss bước 0 | 3 |
| 2 | BatchNorm, LayerNorm, RMSNorm, residual, biểu đồ chẩn đoán | makemore Part 3, từ phần BatchNorm đến hết + Bài giảng 1 mục 5–8 | `update_ratio.png`, loss val có/không BatchNorm | 3 |
| 3 | SGD, momentum, Adam, AdamW, warmup + cosine, clipping | [d2l.ai — Adam](https://d2l.ai/chapter_optimization/adam.html), đọc kèm [d2l.ai — Momentum](https://d2l.ai/chapter_optimization/momentum.html) + Bài giảng 2 | `so_sanh_optimizer.png` (4 đường), bảng loss val | 3 |
| 4 | Tổng hợp, checklist, tự kiểm tra | Không có nguồn mới; Bài tập + Câu hỏi tự kiểm tra | `CHECKLIST.md`, `README.md` của Lab 8 | 3 |

**Máy dùng:** toàn bộ tuần này chạy được trên CPU hoặc MacBook Air M3 (MLP nhỏ, mỗi lần train 10.000 bước mất cỡ vài chục giây đến vài phút tuỳ máy). PC có RTX 5060 không bắt buộc. Với MLP nhỏ như thế này, chạy trên GPU thường không nhanh hơn CPU vì chi phí khởi động kernel lớn hơn phép tính.

## Bài giảng 1 — Nhìn vào bên trong mạng: khởi tạo, bão hoà, chuẩn hoá, residual

Bài này đi cùng video makemore Part 3. Karpathy làm mọi thứ trên bộ tên tiếng Anh (V = 27). Bạn áp vào bộ tên tiếng Việt của Lab 3, nơi V lớn hơn vì có dấu. Quy ước ký hiệu: x là đầu vào một lớp, W là ma trận trọng số, h là đầu ra sau hàm kích hoạt (activation), fan\_in là số đầu vào của một nơ-ron.

### 1. Loss ban đầu: con số đầu tiên phải kiểm tra

**Vì sao cần.** Trước khi train, model chưa biết gì. Nó nên đoán đều cho mọi ký tự. Nếu loss ở bước 0 cao hơn nhiều so với mức "đoán đều", model đang *tự tin mà sai*. Vài trăm bước đầu sẽ bị phí vào việc sửa sự tự tin đó, thay vì học quy luật thật.

**Trực giác.** Một người chưa xem trận bóng nào mà cược toàn bộ tiền vào một đội sẽ thua nặng hơn người chia đều tiền. Cross-entropy phạt rất nặng sự tự tin sai.

**Ví dụ số.** Đoán đều nghĩa là mỗi ký tự có xác suất 1/V. Loss bằng −log(1/V) = log V.

- V = 27 (tên tiếng Anh trong video): log 27 = 3,2958.
- V = 90 (tên tiếng Việt có dấu, con số ví dụ): log 90 = 4,4998.
- Video ghi loss bước 0 khoảng 27 trước khi sửa. Gấp 8 lần mức đoán đều.

Ví dụ nhỏ với V = 4. Logits \[0, 0, 0, 0\] cho softmax \[0,25; 0,25; 0,25; 0,25\], loss = −ln 0,25 = 1,386. Logits \[10, 0, 0, 0\] mà đáp án là lớp thứ 2: p = e⁰ / (e¹⁰ + 3) ≈ 1/22.029 ≈ 0,0000454, loss ≈ 10,0. Chỉ cần logits lớn và ngẫu nhiên là loss vọt lên.

**Công thức.**

```latex
\mathcal{L}_0 = -\log\frac{1}{V} = \log V
```

**Code.** Đo loss ban đầu khi logits có độ lệch chuẩn s khác nhau (NumPy, chạy được trên máy nào cũng được):

```python
import numpy as np

rng = np.random.default_rng(0)
V = 27            # số lớp (ký tự) — đổi thành V của bạn
N = 10000         # số ví dụ giả
y = rng.integers(0, V, N)          # nhãn ngẫu nhiên

print(f"Kỳ vọng -log(1/V) = {np.log(V):.4f}")
for s in [0.0, 1.0, 5.0, 10.0]:
    logits = s * rng.standard_normal((N, V))   # logits có độ lệch chuẩn s
    logits -= logits.max(1, keepdims=True)    # ổn định số học
    p = np.exp(logits); p /= p.sum(1, keepdims=True)
    loss = -np.log(p[np.arange(N), y]).mean()
    print(f"std logits = {s:4.1f} -> loss ban đầu = {loss:.3f}")
```

Kết quả (đã chạy thử):

```
Kỳ vọng -log(1/V) = 3.2958
std logits =  0.0 -> loss ban đầu = 3.296
std logits =  1.0 -> loss ban đầu = 3.779
std logits =  5.0 -> loss ban đầu = 10.317
std logits = 10.0 -> loss ban đầu = 20.260
```

Cách sửa trong MLP: nhân W2 (lớp ra) với 0,01 và đặt b2 = 0. Logits gần 0, loss bước 0 gần log V. Không đặt W2 = 0 hẳn: khi đó gradient về lớp ẩn bằng 0 và các nơ-ron ẩn học chậm.

**Liên hệ LLM.** Khi pretrain một GPT với từ vựng 50.257 token, loss bước 0 nên gần ln 50.257 ≈ 10,82. Đây là dòng kiểm tra đầu tiên bạn sẽ làm trong Lab 5 (tuần 10).

### 2. Khởi tạo Xavier và Kaiming: vì sao chia cho √fan\_in

**Vì sao cần.** Mỗi lớp nhân tín hiệu với một ma trận. Nếu mỗi lần nhân làm tín hiệu to lên 2 lần, sau 10 lớp nó to 1.024 lần. Nếu nhỏ đi 2 lần, sau 10 lớp còn 1/1.024. Gradient đi ngược cũng bị nhân y như vậy. Mạng sâu chỉ train được khi tín hiệu giữ cỡ ổn định qua từng lớp.

**Trực giác.** Trò "truyền tin" qua 10 người. Mỗi người nói to hơn người trước một chút thì người cuối hét. Mỗi người nói nhỏ hơn một chút thì người cuối không nghe thấy gì. Khởi tạo tốt là dặn mỗi người nói đúng âm lượng mình nghe được.

**Ví dụ số.** Một nơ-ron tính y = w₁x₁ + … + w\_n x\_n. Giả sử x và w độc lập, trung bình 0. Phương sai của tổng bằng tổng phương sai, nên Var(y) = n × Var(w) × Var(x).

- n = fan\_in = 512, Var(x) = 1, Var(w) = 1: Var(y) = 512, std(y) = √512 ≈ 22,6. Qua 10 lớp: 22,6¹⁰ ≈ 3,5 × 10¹³.
- std(w) = 0,01: Var(y) = 512 × 0,0001 = 0,0512, std ≈ 0,226. Qua 10 lớp: 0,226¹⁰ ≈ 3,5 × 10⁻⁷.
- std(w) = 1/√512: Var(y) = 512 × (1/512) × 1 = 1. Giữ nguyên qua mọi lớp.

Đó là lý do chia cho √fan\_in: nó triệt tiêu thừa số n trong tổng.

**Công thức.** Kaiming (He et al., 2015) thêm hệ số gain bù cho việc hàm kích hoạt làm tín hiệu co lại. Xavier (Glorot, 2010) cân bằng cả chiều xuôi và chiều ngược.

```latex
\mathrm{Var}(y) = n_{\text{in}}\,\mathrm{Var}(w)\,\mathrm{Var}(x)
\qquad
\text{Kaiming: } \mathrm{std}(w) = \frac{\text{gain}}{\sqrt{n_{\text{in}}}}
\qquad
\text{Xavier: } \mathrm{Var}(w) = \frac{2}{n_{\text{in}} + n_{\text{out}}}
```

| Hàm kích hoạt | gain (theo `torch.nn.init.calculate_gain`) | Lý do |
| --- | --- | --- |
| Không có (tuyến tính) | 1 | Không có gì co lại |
| tanh | 5/3 | tanh ép giá trị lớn về ±1, cần "bơm" thêm |
| ReLU | √2 | ReLU vứt nửa số giá trị (phần âm), mất nửa năng lượng |

Với MLP Lab 3: fan\_in = 3 × 10 = 30, nên std(W1) = (5/3)/√30 ≈ 0,304.

**Code.** Đẩy 1.000 mẫu qua 10 lớp 512 chiều, in std sau mỗi lớp:

```python
import numpy as np

rng = np.random.default_rng(0)
fan_in, n_layers = 512, 10
x0 = rng.standard_normal((1000, fan_in))      # 1000 mẫu, mỗi mẫu 512 chiều, std = 1

def chay(ten, w_std, act=None):
    x = x0
    stds = []
    for _ in range(n_layers):
        W = rng.standard_normal((fan_in, fan_in)) * w_std
        x = x @ W
        if act is not None:
            x = act(x)
        stds.append(x.std())
    print(f"{ten:28s}", " ".join(f"{s:9.3g}" for s in stds))

chay("linear, std=1", 1.0)
chay("linear, std=0.01", 0.01)
chay("linear, std=1/sqrt(fan_in)", 1 / np.sqrt(fan_in))
chay("tanh,   std=1/sqrt(fan_in)", 1 / np.sqrt(fan_in), np.tanh)
chay("tanh,   std=(5/3)/sqrt(fan_in)", (5 / 3) / np.sqrt(fan_in), np.tanh)
chay("relu,   std=sqrt(2/fan_in)", np.sqrt(2 / fan_in), lambda z: np.maximum(z, 0))
```

Kết quả (đã chạy thử; cột là lớp 1 → 10):

```
linear, std=1                     22.7       515  1.16e+04  2.61e+05  5.89e+06  1.33e+08  2.99e+09  6.74e+10  1.52e+12  3.42e+13
linear, std=0.01                 0.227    0.0513    0.0117   0.00262  0.000593  0.000134  3.07e-05  6.96e-06  1.58e-06  3.59e-07
linear, std=1/sqrt(fan_in)           1         1     0.999     0.995     0.998     0.989     0.991     0.994      0.99     0.995
tanh,   std=1/sqrt(fan_in)       0.628     0.486     0.407     0.358     0.321     0.294     0.273     0.256     0.242      0.23
tanh,   std=(5/3)/sqrt(fan_in)     0.759     0.693     0.669     0.658     0.654     0.652     0.652     0.651     0.652     0.651
relu,   std=sqrt(2/fan_in)       0.828     0.847     0.885     0.881     0.875     0.864     0.863     0.903     0.893     0.889
```

Cách đọc: hai dòng đầu khớp với tính tay (22,7 và 3,4 × 10¹³; 0,227 và 3,6 × 10⁻⁷). Với tanh, gain 1 làm tín hiệu tắt dần (0,63 → 0,23). Gain 5/3 giữ ổn định quanh 0,65. Với ReLU, Kaiming giữ *trung bình bình phương* ổn định, nên std quanh 0,85–0,9 và không trôi đi.

**Liên hệ LLM.** `nn.Linear` của PyTorch mặc định khởi tạo đều trong \[−1/√fan\_in, 1/√fan\_in\], cũng là một dạng chia √fan\_in. GPT-2 dùng std cố định 0,02 cho nhiều lớp và thu nhỏ thêm các lớp chiếu ra của nhánh residual. Bạn sẽ gặp lại ở tuần 10. Claude, Gemini, GPT-5.x không công bố cách khởi tạo cụ thể.

### 3. tanh bão hoà và ReLU chết

**Vì sao cần.** Gradient đi ngược qua một hàm kích hoạt bị nhân với đạo hàm của hàm đó. Nếu đạo hàm gần 0, trọng số phía trước gần như không học.

**Trực giác.** tanh giống vòi nước đã vặn hết cỡ. Vặn thêm không đổi gì. Mạng "vặn" trọng số nhưng đầu ra không đổi, nên gradient báo "đừng vặn nữa, vô ích". ReLU chết giống vòi bị khoá hẳn: đầu vào luôn âm thì đầu ra luôn 0, gradient luôn 0, không bao giờ tự mở lại.

**Ví dụ số.** Đạo hàm tanh là 1 − tanh²(x).

| x | tanh(x) | 1 − tanh²(x) |
| --- | --- | --- |
| 0 | 0 | 1 |
| 1 | 0,7616 | 0,4200 |
| 2 | 0,9640 | 0,0707 |
| 3 | 0,9951 | 0,0099 |
| 5 | 0,9999 | 0,0002 |

Đầu vào tanh bằng 3 thì gradient đi qua bị nhân 0,0099, tức giảm 100 lần. Trong Lab 3, W1 khởi tạo `randn` (std 1) và fan\_in = 30. Tiền kích hoạt có std ≈ √30 ≈ 5,5, nên phần lớn nơ-ron rơi vào vùng |x| > 2,5.

ReLU chết: z = w·x + b với b = −10 và |w·x| luôn nhỏ hơn 10. Khi đó z < 0 với mọi mẫu, ReLU(z) = 0, đạo hàm = 0. Không có gradient nào kéo b về lại. Hay xảy ra khi learning rate quá lớn đẩy bias âm mạnh trong một bước.

**Công thức.**

```latex
\frac{\partial L}{\partial z} = \frac{\partial L}{\partial h}\,\bigl(1 - \tanh^2 z\bigr),
\qquad
\frac{\partial\,\mathrm{ReLU}(z)}{\partial z} = \begin{cases}1 & z > 0\\ 0 & z \le 0\end{cases}
```

**Cách nhìn thấy.** Trong video, Karpathy vẽ ảnh trắng-đen `abs(h) > 0.99` (hàng là mẫu, cột là nơ-ron). Cột trắng toàn bộ là nơ-ron chết với cả batch. Bạn sẽ vẽ ảnh này và histogram trong lab (bước 2).

**Liên hệ LLM.** Đây là một lý do MLP trong Transformer hiện đại dùng GELU hoặc SwiGLU thay cho tanh. Các hàm này không bão hoà phía dương và vẫn có gradient nhỏ phía âm. Llama công bố dùng SwiGLU; bạn sẽ gặp ở chặng 3.

### 4. Histogram activation và tỉ lệ update/data

**Vì sao cần.** Loss chỉ là một con số. Nó không nói lớp nào hỏng. Bốn biểu đồ của Karpathy cho bạn nhìn từng lớp.

| Biểu đồ | Nhìn gì | Khỏe | Có vấn đề |
| --- | --- | --- | --- |
| Histogram activation (forward) | Phân bố giá trị h của mỗi lớp tanh | Hình chuông trải trong (−1, 1), bão hoà < 10% | Hai cột cao dựng ở −1 và +1 |
| Histogram gradient (backward) | Phân bố dL/dh của mỗi lớp | Các lớp có độ rộng tương tự nhau | Lớp đầu rất hẹp (tắt) hoặc rất rộng (nổ) |
| Histogram gradient của trọng số | grad/data của từng W | Tỉ lệ giống nhau giữa các lớp | Một lớp lớn hơn hẳn các lớp khác |
| Tỉ lệ update/data theo bước | log10(std(lr × grad) / std(θ)) | Quanh −3 | > −2: quá mạnh; < −4: gần như không học |

**Trực giác của tỉ lệ update/data.** Mỗi bước nên sửa tham số khoảng 0,1% giá trị của nó. Sửa 10% mỗi bước giống lái xe giật tay lái liên tục. Sửa 0,001% giống không lái. Con số 10⁻³ là kinh nghiệm Karpathy nêu trong video, không phải định luật.

**Ví dụ số.** Một ma trận W có std(W) = 0,3. Gradient có std(grad) = 0,003. Với lr = 0,1: std(update) = 0,1 × 0,003 = 0,0003. Tỉ lệ = 0,0003 / 0,3 = 10⁻³, log10 = −3. Tốt. Nếu lr = 10 thì tỉ lệ 10⁻¹: mỗi bước đổi 10% trọng số, quá mạnh.

**Công thức.**

```latex
r_t = \log_{10}\frac{\mathrm{std}(\eta\, g_t)}{\mathrm{std}(\theta_t)}
```

**Code** (PyTorch, chèn vào vòng train ngay sau bước cập nhật; đầy đủ trong lab):

```python
# ud: danh sách, mỗi phần tử là list tỉ lệ của từng tham số ở một bước
with torch.no_grad():
    ud.append([((lr * p.grad).std() / p.data.std()).log10().item() for p in parameters])
```

**Liên hệ LLM.** Các đội train LLM theo dõi những thống kê tương tự: chuẩn gradient tổng, chuẩn activation từng lớp, tỉ lệ update. Lab 5 sẽ ghi chuẩn gradient mỗi 100 bước.

### 5. BatchNorm

**Vì sao cần.** Mục 2 cho thấy phải tính gain cẩn thận cho từng loại lớp. Ioffe và Szegedy (2015) hỏi: sao không *ép* tiền kích hoạt về trung bình 0, phương sai 1 ngay trong mạng? Khi đó tanh luôn nhận đầu vào "vừa phải", dù W lớn hay nhỏ.

**Trực giác.** Giáo viên chấm thi theo thang của riêng lớp: điểm mỗi bài được quy về "cao hơn trung bình lớp bao nhiêu độ lệch chuẩn". BatchNorm làm việc đó cho từng nơ-ron, với "lớp" là các mẫu trong cùng minibatch.

**Ví dụ số.** Một nơ-ron nhận 4 mẫu trong batch: \[1, 2, 3, 6\].

1. Trung bình μ = (1 + 2 + 3 + 6)/4 = 3.
2. Phương sai σ² = (4 + 1 + 0 + 9)/4 = 3,5; σ ≈ 1,8708.
3. Chuẩn hoá: (1 − 3)/1,8708 = −1,069; −0,535; 0; 1,604.
4. Co giãn và dịch: y = γ · x̂ + β. Ban đầu γ = 1, β = 0. Sau đó mạng tự học γ, β nếu muốn phân bố khác.

**Công thức** (B là số mẫu trong batch; tính riêng cho từng nơ-ron j):

```latex
\mu_j = \frac{1}{B}\sum_{i=1}^{B} x_{ij},\quad
\sigma_j^2 = \frac{1}{B}\sum_{i=1}^{B}(x_{ij}-\mu_j)^2,\quad
\hat{x}_{ij} = \frac{x_{ij}-\mu_j}{\sqrt{\sigma_j^2+\epsilon}},\quad
y_{ij} = \gamma_j\hat{x}_{ij} + \beta_j
```

**Train khác eval.** Khi train, μ và σ² lấy từ batch hiện tại. Khi dùng thật, có thể chỉ có 1 mẫu, không tính được thống kê batch. Vì vậy BatchNorm giữ thêm *running mean* và *running var*, cập nhật mỗi bước:

```latex
\mu_{\text{run}} \leftarrow (1-m)\,\mu_{\text{run}} + m\,\mu_{\text{batch}}
```

`nn.BatchNorm1d` của PyTorch dùng m = 0,1 mặc định. Video dùng 0,001 vì batch nhỏ (32) nên thống kê batch rất nhiễu. Gọi `model.eval()` để chuyển sang dùng running stats; quên gọi là lỗi rất phổ biến.

Ba hệ quả cần nhớ:

- Bias của lớp Linear ngay trước BatchNorm vô dụng: nó bị trừ đi cùng với μ. Dùng `bias=False`.
- Các mẫu trong batch bị "dính" vào nhau: đầu ra của mẫu A phụ thuộc mẫu B. Điều này có tác dụng regularize nhẹ nhưng là nguồn bug khó tìm.
- Batch càng nhỏ, thống kê càng nhiễu. Batch = 1 thì σ² = 0, PyTorch báo lỗi khi train.

**Liên hệ LLM.** LLM không dùng BatchNorm. Nó vẫn quan trọng với CNN thị giác (ResNet). Hiểu BatchNorm là bước đệm để hiểu vì sao Transformer chọn LayerNorm.

### 6. LayerNorm và RMSNorm

**Vì sao cần.** Transformer xử lý chuỗi dài ngắn khác nhau, có token đệm (padding), và khi sinh văn bản thường chạy batch = 1. Thống kê theo batch không ổn định trong các tình huống này. LayerNorm (Ba, Kiros, Hinton, 2016) chuẩn hoá theo chiều khác: trong *từng mẫu*, trên các đặc trưng.

Với mô hình ngôn ngữ còn hai lý do nữa. Thứ nhất là rò rỉ tương lai. Nếu BatchNorm lấy trung bình trên cả chiều thời gian, đầu ra ở token t phụ thuộc vào token t+1, t+2 của cùng chuỗi. Model "nhìn trộm" đáp án khi train, còn lúc sinh văn bản thì các token đó chưa có. Thứ hai, khi train trên nhiều GPU, muốn thống kê batch đúng thì phải đồng bộ trung bình và phương sai giữa các GPU, tốn thêm giao tiếp. Bài 14 đo rò rỉ này bằng số.

**Trực giác.** BatchNorm so một học sinh với cả lớp, theo từng môn. LayerNorm so các môn của *một* học sinh với nhau: môn nào trên mức trung bình của chính em đó. Không cần biết bạn cùng lớp là ai.

**Ví dụ số.** Ma trận 4 mẫu × 3 đặc trưng, hàng 0 là \[1, 10, 0\].

- LayerNorm hàng 0: μ = 11/3 ≈ 3,667. σ² = (2,667² + 6,333² + 3,667²)/3 = (7,111 + 40,111 + 13,444)/3 ≈ 20,222; σ ≈ 4,497. Kết quả: \[−0,593; 1,408; −0,815\].
- RMSNorm hàng 0: RMS = √((1 + 100 + 0)/3) = √33,667 ≈ 5,802. Kết quả: \[0,172; 1,723; 0\]. Không trừ trung bình, nên số 0 vẫn là 0.

**Công thức** (d là số đặc trưng của một mẫu/token):

```latex
\text{LayerNorm: } \mu = \frac{1}{d}\sum_{k=1}^{d} x_k,\;
\sigma^2 = \frac{1}{d}\sum_{k=1}^{d}(x_k-\mu)^2,\;
y_k = \gamma_k\frac{x_k-\mu}{\sqrt{\sigma^2+\epsilon}} + \beta_k
\\
\text{RMSNorm: } \mathrm{RMS}(x) = \sqrt{\frac{1}{d}\sum_{k=1}^{d} x_k^2 + \epsilon},\;
y_k = \gamma_k\frac{x_k}{\mathrm{RMS}(x)}
```

|  | BatchNorm | LayerNorm | RMSNorm |
| --- | --- | --- | --- |
| Chuẩn hoá theo | Mỗi đặc trưng, qua các mẫu trong batch (cột, `axis=0`) | Mỗi mẫu/token, qua các đặc trưng (hàng, `axis=-1`) | Như LayerNorm |
| Trừ trung bình | Có | Có | Không |
| Tham số học | γ, β | γ, β | Chỉ γ |
| Running stats | Có | Không | Không |
| Train và eval giống nhau | Không | Có | Có |
| Phụ thuộc cỡ batch | Có | Không | Không |
| Dùng ở đâu | CNN (ResNet) | Transformer gốc, GPT-2 | Llama và nhiều LLM mở gần đây |

**Code:**

```python
import numpy as np

# 4 mẫu (hàng) × 3 đặc trưng (cột)
X = np.array([[1., 10., 0.],
              [2., 20., 1.],
              [3., 30., 0.],
              [6., 60., 3.]])
eps = 1e-5

# BatchNorm: chuẩn hoá từng CỘT (mỗi đặc trưng, trên các mẫu trong batch)
mu_b = X.mean(axis=0); var_b = X.var(axis=0)
bn = (X - mu_b) / np.sqrt(var_b + eps)

# LayerNorm: chuẩn hoá từng HÀNG (mỗi mẫu, trên các đặc trưng)
mu_l = X.mean(axis=1, keepdims=True); var_l = X.var(axis=1, keepdims=True)
ln = (X - mu_l) / np.sqrt(var_l + eps)

# RMSNorm: chỉ chia cho căn trung bình bình phương của từng HÀNG, không trừ trung bình
rms = np.sqrt((X**2).mean(axis=1, keepdims=True) + eps)
rn = X / rms

np.set_printoptions(precision=3, suppress=True)
print("BatchNorm, cột 0:", bn[:, 0], "| mean cột =", bn.mean(0).round(3))
print("LayerNorm, hàng 0:", ln[0], "| mean hàng =", ln.mean(1).round(3))
print("RMSNorm,   hàng 0:", rn[0], "| rms hàng =", np.sqrt((rn**2).mean(1)).round(3))
```

Kết quả (đã chạy thử, khớp tính tay):

```
BatchNorm, cột 0: [-1.069 -0.535  0.     1.604] | mean cột = [-0.  0.  0.]
LayerNorm, hàng 0: [-0.593  1.408 -0.815] | mean hàng = [ 0. -0.  0.  0.]
RMSNorm,   hàng 0: [0.172 1.723 0.   ] | rms hàng = [1. 1. 1. 1.]
```

**Liên hệ LLM.** Trong Transformer, tensor có shape (batch, độ dài chuỗi, d\_model). LayerNorm/RMSNorm chuẩn hoá theo chiều cuối d\_model, riêng cho từng token. GPT-2 đặt LayerNorm *trước* mỗi khối con (pre-norm). Llama công bố dùng RMSNorm pre-norm (pre-norm để train ổn định); RMSNorm rẻ hơn LayerNorm một chút mà chất lượng tương đương. Claude, Gemini, GPT-5.x không công bố loại chuẩn hoá cụ thể.

### 7. Residual connection: đường cao tốc cho gradient

**Vì sao cần.** Chuẩn hoá giúp từng lớp ổn định. Nhưng qua 30–100 lớp, gradient vẫn bị nhân với rất nhiều đạo hàm nhỏ hơn 1. Residual (He et al., ResNet 2015) cho tín hiệu một đường đi thẳng.

**Trực giác.** Mỗi lớp không viết lại toàn bộ biểu diễn. Nó chỉ *cộng thêm* một chỉnh sửa nhỏ vào dòng chảy chính (residual stream), như nhiều người cùng ghi chú bên lề một văn bản gốc.

```mermaid
flowchart LR
    X["x (residual stream)"] --> N["LayerNorm"]
    N --> F["f: attention hoặc MLP"]
    F --> P(("+"))
    X -->|"đường tắt: gradient đi thẳng"| P
    P --> Y["y = x + f(LN(x))"]
```

**Ví dụ số.** Với y = x + f(x), đạo hàm là dy/dx = 1 + f'(x). Xét 3 lớp nối tiếp, mỗi lớp có f'(x) = 0,1.

- Không residual: gradient về đầu vào = 0,1 × 0,1 × 0,1 = 0,001.
- Có residual: (1 + 0,1)³ = 1,331.

Với 30 lớp: 0,1³⁰ = 10⁻³⁰ so với 1,1³⁰ ≈ 17,4. Số 1 trong "1 + f'" chính là đường gradient đi thẳng qua phép cộng.

**Công thức.**

```latex
x_{l+1} = x_l + f_l(x_l)
\;\Rightarrow\;
\frac{\partial L}{\partial x_l} = \frac{\partial L}{\partial x_{l+1}}\Bigl(I + \frac{\partial f_l}{\partial x_l}\Bigr)
```

**Code.** 30 lớp tanh 64 chiều, cố ý khởi tạo hơi nhỏ, backward viết tay:

```python
import numpy as np

rng = np.random.default_rng(0)
d, L = 64, 30                                   # 30 lớp, mỗi lớp 64 chiều
Ws = [rng.standard_normal((d, d)) * 0.5 / np.sqrt(d) for _ in range(L)]   # cố ý khởi tạo hơi nhỏ
x0 = rng.standard_normal(d)

def grad_norm_dau_vao(residual):
    xs, ts = [x0], []
    for W in Ws:                                # forward
        t = np.tanh(W @ xs[-1])
        ts.append(t)
        xs.append(xs[-1] + t if residual else t)
    g = np.ones(d)                              # giả sử dL/dx_L = vector toàn 1
    for W, t in zip(reversed(Ws), reversed(ts)):   # backward
        g_qua_f = W.T @ (g * (1 - t**2))        # gradient đi qua nhánh f
        g = g + g_qua_f if residual else g_qua_f
    return np.linalg.norm(g)

print(f"Không residual: |grad tại đầu vào| = {grad_norm_dau_vao(False):.3e}")
print(f"Có residual:    |grad tại đầu vào| = {grad_norm_dau_vao(True):.3e}")
print(f"(|grad tại đầu ra| = {np.linalg.norm(np.ones(d)):.3f})")
```

Kết quả (đã chạy thử):

```
Không residual: |grad tại đầu vào| = 4.473e-09
Có residual:    |grad tại đầu vào| = 3.627e+01
(|grad tại đầu ra| = 8.000)
```

Không residual, gradient tắt gần 10⁹ lần. Có residual, gradient về đến đầu vào với cỡ tương đương đầu ra (hơi lớn hơn, vì mỗi nhánh f cộng thêm một chút).

**Liên hệ LLM.** Mỗi khối Transformer có hai phép cộng residual: sau attention và sau MLP. Nhờ vậy LLM có thể sâu hàng chục đến hơn trăm lớp. Bạn sẽ viết hai phép cộng này ở tuần 10.

### Hiểu lầm thường gặp

- *"Loss bước 0 cao cũng không sao, train lâu sẽ xuống."* Nó xuống, nhưng phí bước và có thể để lại nơ-ron chết. Trong video, sửa khởi tạo làm loss val cuối cùng giảm rõ.
- *"Khởi tạo trọng số = 0 cho an toàn."* Mọi nơ-ron cùng lớp sẽ giống hệt nhau và nhận cùng gradient mãi mãi. Cần ngẫu nhiên để phá đối xứng; chỉ lớp ra có thể nhân nhỏ (0,01).
- *"BatchNorm và LayerNorm chỉ khác tên."* Chúng chuẩn hoá theo hai trục khác nhau. BatchNorm cần running stats và hành xử khác giữa train và eval; LayerNorm thì không.
- *"Tỉ lệ update/data phải đúng 10⁻³."* Đây là mốc kinh nghiệm để phát hiện lệch cỡ bậc 10 lần trở lên. Điều quan trọng là các lớp không lệch nhau quá xa.

## Bài giảng 2 — Optimizer của LLM: từ SGD đến AdamW + warmup + cosine

Bài này đi cùng d2l.ai mục 12.6 (Momentum) và 12.10 (Adam). Lưu ý ký hiệu: d2l gọi moment thứ nhất là **v** và moment thứ hai là **s**. Bài giảng này và PyTorch gọi lần lượt là **m** và **v**. Ký hiệu chung: θ là tham số, g là gradient ở bước t, η (eta) là learning rate.

### 1. SGD và vì sao chưa đủ

**Vì sao cần.** SGD (stochastic gradient descent) là cách bạn đã dùng ở Lab 3: lấy gradient của một minibatch, đi ngược hướng một đoạn η. Nó đúng nhưng chậm khi mặt loss có hình "thung lũng hẹp": dốc theo chiều này, thoải theo chiều kia.

**Trực giác.** Đi xuống một khe núi hẹp, nhắm mắt, mỗi bước theo hướng dốc nhất dưới chân. Hướng dốc nhất chỉ vào vách đối diện, không chỉ xuống cuối khe. Bạn đi zig-zag giữa hai vách, tiến rất chậm dọc khe.

**Ví dụ số** (ví dụ của d2l). f(x₁, x₂) = 0,1x₁² + 2x₂². Gradient = (0,2x₁, 4x₂). Một bước SGD nhân x₁ với (1 − 0,2η) và x₂ với (1 − 4η).

- η = 0,4: x₁ nhân 0,92 mỗi bước (chậm). x₂ nhân −0,6 (đổi dấu, dao động nhưng co lại).
- η = 0,6: x₂ nhân 1 − 2,4 = −1,4. |−1,4| > 1 nên x₂ nổ.

Chiều dốc nhất giới hạn η (η < 2/4 = 0,5). Chiều thoải thì cần η lớn. Không có η nào hợp cả hai.

**Công thức.**

```latex
\theta_t = \theta_{t-1} - \eta\, g_t
```

### 2. Momentum: quả bóng lăn

**Vì sao cần.** Cần một cách triệt tiêu phần zig-zag và cộng dồn phần đi đúng hướng.

**Trực giác.** Thay người đi bộ bằng một quả bóng nặng lăn xuống khe. Quán tính giữ vận tốc. Lực đẩy qua lại giữa hai vách triệt tiêu nhau. Lực dọc khe luôn cùng hướng nên cộng dồn, bóng chạy ngày càng nhanh dọc khe.

**Ví dụ số** (β = 0,9, v₀ = 0, công thức v = βv + g):

| Bước | Gradient luôn +1 (đúng hướng) | Gradient +1, −1 xen kẽ (zig-zag) |
| --- | --- | --- |
| 1 | v = 1 | v = 1 |
| 2 | v = 0,9 + 1 = 1,9 | v = 0,9 − 1 = −0,1 |
| 3 | v = 1,71 + 1 = 2,71 | v = −0,09 + 1 = 0,91 |
| 4 | v = 3,439 | v = 0,819 − 1 = −0,181 |
| rất lâu | tiến tới 1/(1 − 0,9) = 10 | dao động quanh ±0,5 |

Hướng đúng được khuếch đại tới 10 lần. Hướng zig-zag bị giữ nhỏ. d2l gọi 1/(1 − β) là "số gradient hiệu dụng": β = 0,9 tương đương lấy trung bình khoảng 10 gradient gần nhất.

**Công thức** (dạng của d2l và `torch.optim.SGD(momentum=β)`):

```latex
v_t = \beta\, v_{t-1} + g_t, \qquad \theta_t = \theta_{t-1} - \eta\, v_t
```

Vì v có thể lớn gấp 1/(1 − β) lần g, bước hiệu dụng là η/(1 − β). Khi chuyển từ SGD (η = 0,1) sang momentum 0,9, giảm η xuống 0,01 để so sánh công bằng.

**Code** (chạy trên hàm thung lũng hẹp, 20 bước, xuất phát từ (−5, −2)):

```python
import numpy as np

# Hàm "thung lũng hẹp": f(x1, x2) = 0.1*x1^2 + 2*x2^2  (dốc theo x2, thoải theo x1)
def grad(x):
    return np.array([0.2 * x[0], 4.0 * x[1]])

def chay(lr, beta, steps=20):
    x = np.array([-5.0, -2.0]); v = np.zeros(2)
    for t in range(steps):
        v = beta * v + grad(x)        # vận tốc = trung bình rò rỉ của gradient
        x = x - lr * v
    f = 0.1 * x[0]**2 + 2 * x[1]**2
    return x, f

for lr, beta in [(0.4, 0.0), (0.6, 0.0), (0.4, 0.5)]:
    x, f = chay(lr, beta)
    ten = "SGD" if beta == 0 else f"momentum β={beta}"
    print(f"{ten:15s} lr={lr}: sau 20 bước x = ({x[0]:8.4f}, {x[1]:10.4f}), f = {f:.5f}")
```

Kết quả (đã chạy thử):

```
SGD             lr=0.4: sau 20 bước x = ( -0.9435,    -0.0001), f = 0.08901
SGD             lr=0.6: sau 20 bước x = ( -0.3878, -1673.3651), f = 5600301.58777
momentum β=0.5  lr=0.4: sau 20 bước x = ( -0.0628,     0.0012), f = 0.00040
```

SGD với η = 0,4 còn kẹt ở x₁ ≈ −0,94. Tăng η lên 0,6 thì x₂ nổ. Momentum với cùng η = 0,4 xuống f = 0,0004, tốt hơn khoảng 200 lần.

### 3. RMSProp: mỗi tham số một learning rate

**Vì sao cần.** Trong MLP Lab 3, gradient của embedding của ký tự hiếm (ví dụ "ỵ") nhỏ hơn nhiều so với ký tự phổ biến ("n"). Một η chung sẽ quá nhỏ cho tham số này và quá lớn cho tham số kia.

**Trực giác.** Chia bước đi cho "độ ồn ào" gần đây của chính tham số đó. Tham số có gradient lớn được hãm lại. Tham số có gradient nhỏ được khuếch đại.

**Ví dụ số.** Hai tham số, gradient ổn định là 10 và 0,01. Sau nhiều bước, s ≈ g² nên √s ≈ |g|. Bước đi: η × 10/10 = η và η × 0,01/0,01 = η. Cả hai cùng đi một bước cỡ η, bất kể cỡ gradient.

**Công thức.**

```latex
s_t = \rho\, s_{t-1} + (1-\rho)\, g_t^2, \qquad
\theta_t = \theta_{t-1} - \eta\,\frac{g_t}{\sqrt{s_t} + \epsilon}
```

Điểm yếu: bước đầu quá dài. s bắt đầu từ 0, nên sau bước 1 chỉ còn s₁ = (1 − ρ) g₁² và √s₁ = √(1 − ρ) |g₁|. Với ρ = 0,99 (alpha mặc định của torch.optim.RMSprop), √s₁ = 0,1 |g₁|, nên bước 1 dài gấp 10 lần η. Ví dụ: θ₀ = 1; η = 0,1; gradient 0,5 rồi 0,3.

```python
import numpy as np

theta, lr, rho, eps = 1.0, 0.1, 0.99, 1e-8   # rho = 0.99 là alpha mặc định của torch.optim.RMSprop
s = 0.0
for t, g in enumerate([0.5, 0.3], start=1):
    s = rho * s + (1 - rho) * g * g
    step = lr * g / (np.sqrt(s) + eps)
    theta -= step
    print(f"t={t} g={g} s={s:.6f} sqrt(s)={np.sqrt(s):.4f} bước={step:.4f} θ={theta:.4f}")
```

Kết quả (đã chạy, numpy 2.x):

```text
t=1 g=0.5 s=0.002500 sqrt(s)=0.0500 bước=1.0000 θ=0.0000
t=2 g=0.3 s=0.003375 sqrt(s)=0.0581 bước=0.5164 θ=-0.5164
```

θ đi từ 1 vượt qua 0 chỉ trong 2 bước, dù η = 0,1. Mục 4 cho thấy Adam sửa đúng lỗi này bằng bước sửa lệch.

### 4. Adam = momentum + RMSProp + sửa lệch

**Vì sao cần.** Adam (Kingma & Ba, 2014) gộp hai ý: trung bình gradient (hướng, như momentum) và trung bình bình phương gradient (cỡ, như RMSProp). Đây là nền của optimizer mà hầu hết LLM đã công bố đang dùng.

**Trực giác.** m trả lời "gần đây gradient chỉ về đâu". v trả lời "gần đây gradient to cỡ nào". Bước đi = hướng chia cỡ, nên cỡ bước luôn quanh η. Khi gradient đổi hướng liên tục, m nhỏ trong khi v không nhỏ, nên bước tự co lại.

**Sửa lệch (bias correction).** m và v bắt đầu từ 0. Ở bước 1 với β₁ = 0,9: m₁ = 0,1 × g₁, chỉ bằng 10% gradient thật. Chia cho (1 − β₁ᵗ) = 0,1 đưa nó về đúng g₁. v bị lệch còn nặng hơn: v₁ = 0,001 × g₁².

**Ví dụ số: 3 bước Adam tính tay.** θ₀ = 1,0; η = 0,1; β₁ = 0,9; β₂ = 0,999; ε = 10⁻⁸. Gradient lần lượt 0,5; 0,3; −0,2.

Bước 1 (g = 0,5):

1. m = 0,9 × 0 + 0,1 × 0,5 = 0,05.
2. v = 0,999 × 0 + 0,001 × 0,25 = 0,00025.
3. m̂ = 0,05 / (1 − 0,9) = 0,5. v̂ = 0,00025 / (1 − 0,999) = 0,25.
4. Bước = 0,1 × 0,5 / √0,25 = 0,1 × 0,5 / 0,5 = 0,1. θ = 0,9.

Bước 2 (g = 0,3):

1. m = 0,9 × 0,05 + 0,1 × 0,3 = 0,075.
2. v = 0,999 × 0,00025 + 0,001 × 0,09 = 0,00033975.
3. m̂ = 0,075 / (1 − 0,81) = 0,3947. v̂ = 0,00033975 / (1 − 0,998001) = 0,1700.
4. Bước = 0,1 × 0,3947 / 0,4123 = 0,0957. θ = 0,8043.

Bước 3 (g = −0,2):

1. m = 0,9 × 0,075 + 0,1 × (−0,2) = 0,0475.
2. v = 0,999 × 0,00033975 + 0,001 × 0,04 = 0,00037941.
3. m̂ = 0,0475 / (1 − 0,729) = 0,1753. v̂ = 0,00037941 / 0,002997 = 0,1266.
4. Bước = 0,1 × 0,1753 / 0,3558 = 0,0493. θ = 0,7550.

Nhận xét: bước 1 đúng bằng η, không phụ thuộc cỡ gradient. Ở bước 3 gradient đã đổi dấu, nhưng θ vẫn đi tiếp cùng hướng cũ nhờ quán tính của m, chỉ chậm lại còn một nửa. Nếu bỏ sửa lệch, bước 1 là 0,1 × 0,05/√0,00025 = 0,316, lớn gấp 3 lần mong muốn.

**Công thức.**

```latex
m_t = \beta_1 m_{t-1} + (1-\beta_1) g_t, \qquad
v_t = \beta_2 v_{t-1} + (1-\beta_2) g_t^2
\\
\hat{m}_t = \frac{m_t}{1-\beta_1^t}, \qquad
\hat{v}_t = \frac{v_t}{1-\beta_2^t}, \qquad
\theta_t = \theta_{t-1} - \eta\,\frac{\hat{m}_t}{\sqrt{\hat{v}_t} + \epsilon}
```

**Code** (kiểm tra lại 3 bước trên):

```python
import numpy as np

theta, lr = 1.0, 0.1
b1, b2, eps = 0.9, 0.999, 1e-8
m = v = 0.0
for t, g in enumerate([0.5, 0.3, -0.2], start=1):    # 3 gradient cho trước
    m = b1 * m + (1 - b1) * g                       # trung bình gradient (moment 1)
    v = b2 * v + (1 - b2) * g * g                   # trung bình bình phương (moment 2)
    m_hat = m / (1 - b1**t)                         # sửa lệch về 0
    v_hat = v / (1 - b2**t)
    step = lr * m_hat / (np.sqrt(v_hat) + eps)
    theta -= step
    print(f"t={t} g={g:5.2f} m={m:.4f} v={v:.6f} m̂={m_hat:.4f} v̂={v_hat:.4f} bước={step:.4f} θ={theta:.4f}")
```

Kết quả (đã chạy thử, khớp tính tay):

```
t=1 g= 0.50 m=0.0500 v=0.000250 m̂=0.5000 v̂=0.2500 bước=0.1000 θ=0.9000
t=2 g= 0.30 m=0.0750 v=0.000340 m̂=0.3947 v̂=0.1700 bước=0.0957 θ=0.8043
t=3 g=-0.20 m=0.0475 v=0.000379 m̂=0.1753 v̂=0.1266 bước=0.0493 θ=0.7550
```

### 5. AdamW: weight decay tách khỏi gradient

**Vì sao cần.** Weight decay kéo trọng số về 0 một chút mỗi bước để chống overfit. Với SGD, cách làm này tương đương cộng L2 = (λ/2)‖θ‖² vào loss. Loshchilov và Hutter (2017) chỉ ra: với Adam thì *không* tương đương, và đề xuất AdamW.

**Trực giác.** Adam+L2 nhét lực kéo về 0 vào gradient, rồi chia cho √v̂. Tham số có gradient lớn (v̂ lớn) bị chia mạnh nên gần như không bị co. Tham số có gradient nhỏ bị co rất mạnh. AdamW co mọi tham số cùng một tỉ lệ, đứng ngoài phép chia.

**Ví dụ số.** η = 0,01; λ = 0,1; hai tham số cùng θ = 1. Gradient của loss: A là 10, B là 0,01. Khi gradient ổn định, √v̂ ≈ |g + λθ|.

| Tham số | √v̂ (Adam+L2) | Co mỗi bước, Adam+L2 = ηλθ/√v̂ | Co mỗi bước, AdamW = ηλθ |
| --- | --- | --- | --- |
| A (gradient 10) | 10,1 | 0,01 × 0,1 / 10,1 ≈ 0,000099 | 0,001 |
| B (gradient 0,01) | 0,11 | 0,01 × 0,1 / 0,11 ≈ 0,009091 | 0,001 |

Với Adam+L2, B bị co mạnh gấp 92 lần A. Với AdamW, cả hai bị co như nhau. (Số liệu đã kiểm tra bằng Python.)

**Công thức** (đúng thứ tự trong tài liệu `torch.optim.AdamW`: co tham số trước, rồi bước Adam; m và v chỉ dùng gradient của loss):

```latex
\theta \leftarrow \theta - \eta\,\lambda\,\theta,
\qquad
\theta \leftarrow \theta - \eta\,\frac{\hat{m}_t}{\sqrt{\hat{v}_t}+\epsilon}
```

Trong PyTorch: `torch.optim.AdamW(params, lr=0.001, betas=(0.9, 0.999), eps=1e-08, weight_decay=0.01)` là các giá trị mặc định. Thông lệ (nanoGPT của Karpathy làm vậy): chỉ áp weight decay cho tham số có từ 2 chiều trở lên (ma trận trọng số, embedding). Bias và γ, β của chuẩn hoá để weight\_decay = 0.

```python
# Chia tham số thành 2 nhóm: có và không có weight decay
decay = [p for p in parameters if p.dim() >= 2]
no_decay = [p for p in parameters if p.dim() < 2]
optimizer = torch.optim.AdamW(
    [{"params": decay, "weight_decay": 0.1},
     {"params": no_decay, "weight_decay": 0.0}],
    lr=3e-3, betas=(0.9, 0.95))
```

**Bộ nhớ.** AdamW lưu thêm **m và v** cho mỗi tham số, thường ở fp32: thêm 8 byte/tham số, gấp 2 lần bản thân trọng số fp32.

| Model | Số tham số | m + v (fp32) |
| --- | --- | --- |
| MLP Lab 3 (V = 90, emb 10, ẩn 200) | 900 + 6.000 + 200 + 18.000 + 90 = 25.190 | 25.190 × 8 ≈ 0,2 MB |
| GPT Lab 5 | \~10 triệu | 80 MB |
| Model 1B | 1 tỷ | 8 GB, đã bằng toàn bộ VRAM RTX 5060 |
| Model 7B | 7 tỷ | 56 GB |

Với mixed precision kiểu phổ biến (trọng số bf16 2 byte, gradient bf16 2 byte, bản fp32 "master" 4 byte, m 4 byte, v 4 byte), tổng khoảng 16 byte/tham số, chưa kể activation. Model 7B cần khoảng 112 GB chỉ cho phần này. Đó là lý do chặng 3 fine-tune bằng LoRA: chỉ train vài triệu tham số, nên m và v nhỏ.

### 6. Warmup + cosine decay

**Vì sao cần.** Đầu quá trình train, trọng số còn ngẫu nhiên và v̂ mới được ước lượng từ vài gradient, rất nhiễu. Bước lớn lúc này dễ làm loss nổ. Cuối quá trình, bước lớn làm tham số nảy quanh đáy thay vì nằm yên.

**Trực giác.** Lái xe ra khỏi bãi: khởi động chậm, tăng ga dần (warmup). Chạy nhanh trên đường trường. Gần tới nơi thì giảm ga êm dần để đỗ đúng chỗ (cosine decay).

**Ví dụ số.** η\_max = 0,003; warmup W = 100 bước; tổng T = 10.000 bước; η\_min = 0,1 × η\_max = 0,0003.

- Bước 49 (warmup): η = 0,003 × 50/100 = 0,0015.
- Bước 5.050 (giữa cosine): progress = (5.050 − 100)/9.900 = 0,5. cos(0,5π) = 0, hệ số = 0,5. η = 0,0003 + 0,5 × 0,0027 = 0,00165.
- Bước 9.999: progress ≈ 1, cos(π) = −1, hệ số = 0. η = 0,0003.

**Công thức** (bước t đếm từ 0):

```latex
\eta_t = \begin{cases}
\eta_{\max}\,\dfrac{t+1}{W} & t < W \\[2mm]
\eta_{\min} + \tfrac{1}{2}\,(\eta_{\max}-\eta_{\min})\Bigl(1 + \cos\bigl(\pi\,\tfrac{t-W}{T-W}\bigr)\Bigr) & W \le t < T
\end{cases}
```

**Code:**

```python
import math

def get_lr(step, max_lr=3e-3, warmup=100, total=10000, min_ratio=0.1):
    """LR tại bước `step` (đếm từ 0): warmup tuyến tính rồi cosine về min_ratio*max_lr."""
    min_lr = min_ratio * max_lr
    if step < warmup:                                  # 1) warmup tuyến tính
        return max_lr * (step + 1) / warmup
    if step >= total:                                  # 3) sau khi hết lịch: giữ min_lr
        return min_lr
    progress = (step - warmup) / (total - warmup)      # 2) cosine: progress đi từ 0 đến 1
    coeff = 0.5 * (1 + math.cos(math.pi * progress))   # đi từ 1 xuống 0
    return min_lr + coeff * (max_lr - min_lr)

for s in [0, 9, 49, 99, 100, 1000, 2575, 5050, 7525, 9000, 9999]:
    print(f"bước {s:5d}: lr = {get_lr(s):.6f}")
```

Kết quả (đã chạy thử):

| Bước | 0 | 9 | 49 | 99 | 100 | 1.000 | 2.575 | 5.050 | 7.525 | 9.000 | 9.999 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lr | 0,00003 | 0,0003 | 0,0015 | 0,003 | 0,003 | 0,002945 | 0,002605 | 0,00165 | 0,000695 | 0,000367 | 0,0003 |

Gắn vào PyTorch: đặt `for g in optimizer.param_groups: g["lr"] = get_lr(step)` trước `optimizer.step()`. Cách này dễ đọc hơn các lớp scheduler dựng sẵn và là cách nanoGPT dùng.

### 7. Gradient clipping theo chuẩn

**Vì sao cần.** Thỉnh thoảng một minibatch lạ tạo gradient rất lớn (gradient spike). Một bước như vậy có thể phá hỏng trọng số đã học hàng nghìn bước.

**Trực giác.** Giới hạn tốc độ: giữ nguyên hướng đi, chỉ cắt độ dài bước nếu vượt ngưỡng.

**Ví dụ số.** Gradient ghép của mọi tham số là (3, 4). Chuẩn = √(9 + 16) = 5. Ngưỡng max\_norm = 1. Hệ số = 1/5 = 0,2. Gradient mới = (0,6; 0,8), chuẩn 1, hướng không đổi.

**Công thức.**

```latex
g \leftarrow g\cdot\min\Bigl(1,\; \frac{c}{\lVert g\rVert_2}\Bigr)
```

**Code:**

```python
import numpy as np

def clip_theo_chuan(grads, max_norm):
    """Giống torch.nn.utils.clip_grad_norm_: co TẤT CẢ gradient theo cùng một hệ số."""
    total = np.sqrt(sum((g**2).sum() for g in grads))   # chuẩn L2 của mọi gradient ghép lại
    he_so = min(1.0, max_norm / (total + 1e-6))
    return [g * he_so for g in grads], total

grads = [np.array([3.0, 0.0]), np.array([0.0, 4.0])]    # 2 "tham số", chuẩn tổng = 5
moi, total = clip_theo_chuan(grads, max_norm=1.0)
print("chuẩn trước:", total)
print("sau khi clip:", [g.round(4) for g in moi])
print("chuẩn sau:", np.sqrt(sum((g**2).sum() for g in moi)).round(4))
```

Kết quả (đã chạy thử): `chuẩn trước: 5.0`, sau khi clip `[0.6, 0.]` và `[0., 0.8]`, `chuẩn sau: 1.0`.

Trong PyTorch: `norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)`, đặt giữa `loss.backward()` và `optimizer.step()`. Hàm trả về chuẩn *trước* khi clip; hãy ghi log con số này. Chuẩn gradient tăng vọt là dấu hiệu sớm của loss sắp nổ.

### 8. Batch size và learning rate

**Vì sao cần.** Gradient minibatch là ước lượng nhiễu của gradient thật. Batch càng lớn, ước lượng càng ít nhiễu, nên có thể đi bước lớn hơn.

**Ví dụ số.** Giả sử gradient của từng ví dụ có trung bình 1,0 và độ lệch chuẩn 4,0. Trung bình của B ví dụ có độ lệch chuẩn 4/√B. Mô phỏng 20.000 minibatch bằng NumPy cho:

| B | 1 | 4 | 16 | 64 | 256 |
| --- | --- | --- | --- | --- | --- |
| std đo được | 3,984 | 2,007 | 1,003 | 0,498 | 0,249 |
| Lý thuyết 4/√B | 4,0 | 2,0 | 1,0 | 0,5 | 0,25 |

Tăng batch 4 lần chỉ giảm nhiễu 2 lần.

**Quy tắc kinh nghiệm** (không phải định luật, luôn kiểm tra lại bằng thí nghiệm):

- SGD: nhân batch với k thì thử nhân lr với k, kèm warmup (quy tắc tuyến tính của Goyal et al., 2017).
- Adam: thường tăng lr chậm hơn, khoảng √k.
- Batch quá lớn so với dữ liệu: ít bước cập nhật hơn trong cùng số epoch, có thể học kém hơn.
- Bài báo GPT-3 (bảng 2.1) cho thấy model lớn hơn dùng batch lớn hơn và lr nhỏ hơn. Model 175B dùng batch 3,2 triệu token với lr 0,6 × 10⁻⁴.

**Liên hệ RTX 5060.** VRAM 8 GB giới hạn batch thật. Muốn batch hiệu dụng lớn hơn thì dùng *gradient accumulation*: cộng gradient của k minibatch nhỏ rồi mới `step()` một lần. Bạn sẽ dùng ở Lab 5.

### 9. Cấu hình thực tế cho LLM

Các giá trị dưới đây là **giá trị phổ biến trong các bài báo GPT/Llama**. Số cụ thể lấy từ bài báo Llama 2 (mục 2.2), bài đã công bố đầy đủ. Claude, Gemini, GPT-5.x không công bố cấu hình optimizer.

| Siêu tham số | Giá trị phổ biến | Mặc định PyTorch | Ghi chú |
| --- | --- | --- | --- |
| Optimizer | AdamW | — | Llama 2 ghi rõ AdamW |
| β₁ | 0,9 | 0,9 |  |
| β₂ | 0,95 | 0,999 | v "quên" nhanh hơn (khoảng 20 bước thay vì 1.000), phản ứng kịp với gradient spike |
| ε | 10⁻⁵ (Llama 2) đến 10⁻⁸ | 10⁻⁸ |  |
| Weight decay | 0,1 | 0,01 |  |
| Gradient clipping | 1,0 | không clip |  |
| Warmup | 2.000 bước (Llama 2) | — |  |
| Lịch lr | cosine về 10% đỉnh | — |  |
| lr đỉnh | 3 × 10⁻⁴ (Llama 2 7B, 13B); 1,5 × 10⁻⁴ (34B, 70B) | 10⁻³ | model càng lớn, lr càng nhỏ |

Với MLP nhỏ của Lab 8, bạn sẽ dùng lr đỉnh lớn hơn (cỡ 3 × 10⁻³) và weight decay nhỏ hơn (0,01). Model nhỏ chịu được lr lớn hơn; đây là lý do không chép nguyên số của bài báo.

### 10. Bảng tổng hợp các optimizer

Mỗi optimizer phía sau sửa một điểm yếu của cái trước, đổi lại bằng bộ nhớ.

| Optimizer | Lưu thêm mỗi tham số | Sửa được gì | Còn yếu ở đâu |
| --- | --- | --- | --- |
| SGD | 0 | Đơn giản, không tốn thêm bộ nhớ | Zig-zag ở thung lũng hẹp; một η chung cho mọi tham số (mục 1) |
| SGD + momentum | 1 số (v), 4 byte fp32 | Bớt zig-zag, cộng dồn hướng đúng (mục 2) | Vẫn một η chung |
| RMSProp | 1 số (s), 4 byte | Mỗi tham số một cỡ bước (mục 3) | Không sửa lệch: bước đầu dài gấp 10 lần η với ρ = 0,99 |
| Adam | 2 số (m, v), 8 byte | Gộp momentum + RMSProp + sửa lệch (mục 4) | weight\_decay của nó là L2, bị chia cho √v̂ |
| AdamW | 2 số (m, v), 8 byte | Weight decay đứng ngoài phép chia (mục 5) | Tốn bộ nhớ nhất: gấp 2 trọng số fp32 |

Với RMSProp, Adam và AdamW, η thường nhỏ hơn nhiều so với SGD: cỡ bước đã được chuẩn hoá về quanh η, nên η = 0,1 như SGD của Lab 3 là quá lớn.

### Hiểu lầm thường gặp

- *"Adam tự điều chỉnh nên không cần chọn lr."* Adam chuẩn hoá *cỡ* từng bước về quanh η, nên η càng quan trọng. Trong thí nghiệm kiểm chứng của lab, AdamW lr 3 × 10⁻³ không lịch cho loss val tệ hơn SGD.
- *"AdamW chỉ là Adam cộng L2."* Khác: L2 bị chia cho √v̂, weight decay của AdamW thì không (xem bảng mục 5).
- *"Warmup chỉ cần cho model lớn."* Ngay cả MLP nhỏ cũng có lợi khi lr đỉnh cao. Chi phí gần như bằng 0.
- *"Clip gradient làm sai hướng gradient."* Clip theo chuẩn tổng giữ nguyên hướng, chỉ rút ngắn độ dài. Clip *theo từng phần tử* (`clip_grad_value_`) mới đổi hướng.

## Lab tuần 8 — Chẩn đoán và sửa MLP của Lab 3

Lab này lấy lại MLP ký tự của Lab 3 (cửa sổ 3 ký tự, embedding 10 chiều, lớp ẩn tanh 200 nơ-ron) và cho nó train ổn định. Có sáu bước: (1) đo loss bước 0, (2) sửa khởi tạo và vẽ histogram tanh, (3) thêm BatchNorm và vẽ tỉ lệ update/data, (4) so 4 cách tối ưu, (5) viết checklist "khi loss không giảm", (6) README. Chỉ cần PyTorch ≥ 2.11 và matplotlib. Mọi bước chạy trên CPU trong vài phút, PC hay Mac đều được.

Về các con số "Kết quả kỳ vọng": chúng đến từ một bản NumPy tương đương (cùng kiến trúc, cùng khởi tạo, backward viết tay), đã chạy thật trên một bộ 4.000 tên thử với V = 66. Dữ liệu Lab 3 của bạn (V = 60) và bộ sinh số ngẫu nhiên của PyTorch khác, nên số của bạn sẽ lệch. Hãy so **xu hướng và cỡ**, không so từng chữ số.

### Cấu trúc thư mục

```
ai-roadmap/week08/
├── ten_viet.txt       # chép từ week07 (Lab 3)
├── common.py          # dữ liệu, model MLP, vòng train dùng chung
├── b1_loss0.py        # bước 1 — loss bước 0
├── b2_init.py         # bước 2 — sửa khởi tạo, histogram tanh
├── b3_batchnorm.py    # bước 3 — BatchNorm, tỉ lệ update/data
├── b4_optim.py        # bước 4 — 4 đường loss
├── checklist.md       # bước 5
├── figures/           # hình sinh ra ở bước 2–4
└── README.md          # bước 6
```

### Bước 0 — Môi trường và dữ liệu

Mục tiêu: dùng lại môi trường PyTorch của các tuần trước và file `ten_viet.txt` của Lab 3.

```bash
mkdir -p ai-roadmap/week08/figures && cd ai-roadmap/week08
cp ../week07/ten_viet.txt .
source ../week07/.venv/bin/activate   # Windows: ..\week07\.venv\Scripts\activate
python -c "import torch, matplotlib; print(torch.__version__, torch.cuda.is_available(), torch.backends.mps.is_available())"
```

Kết quả kỳ vọng: phiên bản torch từ 2.11 trở lên. PC RTX 5060 in `True False`. MacBook Air M3 in `False True`. Lab vẫn để `DEVICE = "cpu"`: với model 20 nghìn tham số, GPU không nhanh hơn.

**File dùng chung.** `common.py` viết lại MLP Lab 3 bằng `nn.Module`. Tham số `init="raw"` là bản chưa sửa như video makemore (mọi trọng số `randn`). `init="fixed"` là bản đã sửa ở bước 2, trùng khởi tạo mà Lab 3 đã dùng. Nếu Lab 3 của bạn đặt tên biến khác, chỉ cần đổi cho khớp; công thức không đổi.

```python
# common.py — dữ liệu, model MLP và vòng train dùng chung cho Lab tuần 8
import math
import random
import torch
import torch.nn as nn
import torch.nn.functional as F

DEVICE = "cpu"          # MLP nhỏ: CPU thường nhanh nhất. Muốn thử: "cuda" (PC) hoặc "mps" (Mac)
BLOCK, D, H = 3, 10, 200

# ---- Dữ liệu: giống Lab 3 (chia theo tên 80/10/10, random.seed(42)) ----
words = [w.strip() for w in open("ten_viet.txt", encoding="utf-8") if w.strip()]
chars = sorted(set("".join(words)))
stoi = {c: i + 1 for i, c in enumerate(chars)}
stoi["."] = 0
V = len(stoi)

def build_dataset(ws):
    X, Y = [], []
    for w in ws:
        ctx = [0] * BLOCK
        for ch in w + ".":
            ix = stoi[ch]
            X.append(ctx)
            Y.append(ix)
            ctx = ctx[1:] + [ix]
    return torch.tensor(X, device=DEVICE), torch.tensor(Y, device=DEVICE)

random.seed(42)
random.shuffle(words)
n1, n2 = int(0.8 * len(words)), int(0.9 * len(words))
Xtr, Ytr = build_dataset(words[:n1])
Xva, Yva = build_dataset(words[n1:n2])

# ---- Model: MLP của Lab 3, viết lại bằng nn.Module ----
class MLP(nn.Module):
    def __init__(self, init="raw", bn=False):
        super().__init__()
        self.C = nn.Embedding(V, D)                       # mặc định N(0, 1), như torch.randn
        self.lin1 = nn.Linear(BLOCK * D, H, bias=not bn)  # trước BatchNorm thì bỏ bias
        self.bn = nn.BatchNorm1d(H, momentum=0.001) if bn else None
        self.lin2 = nn.Linear(H, V)
        with torch.no_grad():
            if init == "raw":          # bản chưa sửa (như video): mọi trọng số randn
                self.lin1.weight.normal_(0, 1)
                if self.lin1.bias is not None:
                    self.lin1.bias.normal_(0, 1)
                self.lin2.weight.normal_(0, 1)
                self.lin2.bias.normal_(0, 1)
            else:                      # bản đã sửa (bước 2)
                nn.init.kaiming_normal_(self.lin1.weight, nonlinearity="tanh")  # std = (5/3)/√30
                if self.lin1.bias is not None:
                    self.lin1.bias.zero_()
                self.lin2.weight.normal_(0, 1).mul_(0.01)  # logits gần 0
                self.lin2.bias.zero_()

    def forward(self, X):
        emb = self.C(X).view(X.shape[0], -1)              # (B, 30)
        hpre = self.lin1(emb)                             # (B, 200)
        if self.bn is not None:
            hpre = self.bn(hpre)
        self.hpre = hpre                                  # giữ lại để vẽ histogram
        self.h = torch.tanh(hpre)
        return self.lin2(self.h)                          # logits (B, V)

@torch.no_grad()
def split_loss(model, X, Y):
    model.eval()                                          # BatchNorm dùng running stats
    loss = F.cross_entropy(model(X), Y).item()
    model.train()
    return loss

def get_lr(step, max_lr, total, warmup=100, min_ratio=0.1):
    min_lr = max_lr * min_ratio
    if step < warmup:                                     # 1) warmup tuyến tính
        return max_lr * (step + 1) / warmup
    if step >= total:
        return min_lr
    progress = (step - warmup) / (total - warmup)         # 2) cosine từ 1 về 0
    return min_lr + 0.5 * (1 + math.cos(math.pi * progress)) * (max_lr - min_lr)

def make_optimizer(model, name, lr, wd=0.01):
    if name == "sgd":
        return torch.optim.SGD(model.parameters(), lr=lr)
    if name == "momentum":
        return torch.optim.SGD(model.parameters(), lr=lr, momentum=0.9)
    if name == "adamw":                                   # chỉ decay ma trận và embedding
        decay = [p for p in model.parameters() if p.dim() >= 2]
        no_decay = [p for p in model.parameters() if p.dim() < 2]
        return torch.optim.AdamW([{"params": decay, "weight_decay": wd},
                                  {"params": no_decay, "weight_decay": 0.0}], lr=lr)
    raise ValueError(name)

def train(model, opt_name="sgd", lr=0.1, steps=10000, schedule=False, seed=1, log_ud=False):
    g = torch.Generator(device=DEVICE).manual_seed(seed)
    opt = make_optimizer(model, opt_name, lr)
    sched = None
    if schedule:   # LambdaLR nhân lr ban đầu với hệ số do hàm trả về
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: get_lr(s, lr, steps) / lr)
    lossi, ud = [], []
    for step in range(steps):
        ix = torch.randint(0, Xtr.shape[0], (32,), generator=g, device=DEVICE)
        loss = F.cross_entropy(model(Xtr[ix]), Ytr[ix])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        if sched is not None:
            sched.step()                                  # SAU optimizer.step()
        if log_ud:
            cur_lr = opt.param_groups[0]["lr"]
            with torch.no_grad():
                ud.append({n: ((cur_lr * p.grad).std() / p.std()).log10().item()
                           for n, p in model.named_parameters() if p.dim() == 2})
        lossi.append(loss.item())
    return lossi, ud
```

Hai chỗ đáng chú ý. `nn.init.kaiming_normal_(…, nonlinearity="tanh")` cho std = gain / √fan\_in = (5/3)/√30 ≈ 0,304, đúng con số bài giảng 1 mục 2. `LambdaLR` nhân lr ban đầu với hệ số mà hàm trả về, nên ta chia `get_lr` cho `lr` ([tài liệu LambdaLR](https://docs.pytorch.org/docs/2.14/generated/torch.optim.lr_scheduler.LambdaLR.html)).

### Bước 1 — Đo loss ở bước 0

**Liên hệ LLM.** Khi pretrain GPT với 50.257 token, dòng log đầu tiên phải gần ln 50.257 ≈ 10,82. Lệch xa là dấu hiệu khởi tạo sai, trước khi tốn một giờ GPU nào.

Mục tiêu: tính loss trên toàn tập train trước bước cập nhật đầu tiên, so với −ln(1/V) = ln V.

```python
# b1_loss0.py — đo loss ở bước 0 và so với −ln(1/V) = ln V
import math
import torch
from common import MLP, V, Xtr, Ytr, Xva, Yva, split_loss, DEVICE

print(f"V = {V}, số mẫu train = {len(Xtr)}, val = {len(Xva)}")
print(f"Loss kỳ vọng khi đoán đều: -ln(1/V) = {-math.log(1 / V):.4f}")
for init in ["raw", "fixed"]:
    torch.manual_seed(0)
    model = MLP(init=init).to(DEVICE)
    loss0 = split_loss(model, Xtr, Ytr)
    print(f"[{init:5s}] loss bước 0 = {loss0:.3f}  (gấp {loss0 / math.log(V):.1f} lần ln V)")
```

Chạy: `python b1_loss0.py`

Kết quả kỳ vọng (bản NumPy, V = 66):

```
Loss kỳ vọng khi đoán đều: -ln(1/V) = 4.1897
[raw  ] loss bước 0 = 30.214  (gấp 7.2 lần ln V)
[fixed] loss bước 0 = 4.194  (gấp 1.0 lần ln V)
```

Đọc kết quả: bản `raw` có loss gấp khoảng 7 lần mức đoán đều. Video makemore Part 3 ghi con số tương tự (27 so với 3,30). Lý do: W2 có std 1 và h có 200 thành phần, nên mỗi logit có std cỡ 13 (đo được). Logits lớn và ngẫu nhiên làm model tự tin mà sai. Bản `fixed` nhân W2 với 0,01, logits gần 0, loss sát ln V.

Tự kiểm tra:

- Bản `fixed` cho loss lệch ln V dưới 0,05.
- Đổi `0.01` thành `0` trong `common.py`: loss bước 0 bằng đúng ln V, nhưng gradient về lớp ẩn bằng 0. Đổi lại 0,01.

### Bước 2 — Sửa khởi tạo, vẽ histogram tanh trước và sau

**Liên hệ LLM.** GPT-2 khởi tạo std 0,02 và thu nhỏ thêm lớp chiếu ra của nhánh residual. Cùng một mục đích: giữ activation không bão hoà khi bắt đầu train.

Mục tiêu: đo phần trăm |h| > 0,99 với hai cách khởi tạo, vẽ histogram tiền kích hoạt `hpre` và `h`, vẽ ảnh trắng-đen như video, rồi train cả hai 10.000 bước để thấy hậu quả.

```python
# b2_init.py — histogram activation tanh trước và sau khi sửa khởi tạo
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import MLP, Xtr, Ytr, Xva, Yva, split_loss, train, DEVICE

fig, axes = plt.subplots(2, 2, figsize=(10, 6))
for row, init in enumerate(["raw", "fixed"]):
    torch.manual_seed(0)
    model = MLP(init=init).to(DEVICE)
    with torch.no_grad():
        model(Xtr[:1000])                                 # 1.000 mẫu đầu tiên
    hpre, h = model.hpre.cpu(), model.h.cpu()             # về CPU trước khi vẽ
    sat = (h.abs() > 0.99).float().mean().item()
    dead = (h.abs() > 0.99).all(dim=0).sum().item()
    print(f"[{init:5s}] std hpre = {hpre.std():.2f}, |h| > 0.99: {sat:.1%}, "
          f"nơ-ron bão hoà với cả 1.000 mẫu: {dead}")
    axes[row, 0].hist(hpre.view(-1).numpy(), bins=50)
    axes[row, 0].set_title(f"{init}: hpre (trước tanh)")
    axes[row, 1].hist(h.view(-1).numpy(), bins=50)
    axes[row, 1].set_title(f"{init}: h = tanh(hpre), bão hoà {sat:.0%}")
    if row == 0:                                          # ảnh trắng-đen của Karpathy
        fig2 = plt.figure(figsize=(10, 3))
        plt.imshow((h[:32].abs() > 0.99).numpy(), cmap="gray", interpolation="nearest")
        plt.title("raw: trắng = |h| > 0.99 (hàng: mẫu, cột: nơ-ron)")
        fig2.savefig("figures/b2_white_raw.png", dpi=120)
        plt.close(fig2)
    train(model, "sgd", lr=0.1, steps=10000)
    print(f"[{init:5s}] sau 10.000 bước SGD: train {split_loss(model, Xtr, Ytr):.4f}, "
          f"val {split_loss(model, Xva, Yva):.4f}")
fig.tight_layout()
fig.savefig("figures/b2_tanh_hist.png", dpi=120)
print("Đã lưu figures/b2_tanh_hist.png và figures/b2_white_raw.png")
```

Chạy: `python b2_init.py` (khoảng 1–2 phút trên CPU)

Kết quả kỳ vọng (bản NumPy, V = 66):

```
[raw  ] std hpre = 5.37, |h| > 0.99: 62.1%, nơ-ron bão hoà với cả 1.000 mẫu: 0
[raw  ] sau 10.000 bước SGD: train 1.0266, val 1.0733
[fixed] std hpre = 1.61, |h| > 0.99: 10.0%, nơ-ron bão hoà với cả 1.000 mẫu: 0
[fixed] sau 10.000 bước SGD: train 0.9469, val 0.9575
```

Histogram của `h` chia 10 cột đều từ −1 đến 1 (phần trăm số giá trị mỗi cột):

| Khởi tạo | Cột (−1; −0,8) | 8 cột giữa | Cột (0,8; 1) |
| --- | --- | --- | --- |
| raw | 41,8% | 16,4% | 41,8% |
| fixed | 24,4% | 51,7% | 24,0% |

Đọc kết quả: std của `hpre` khớp tính tay. `raw`: √30 ≈ 5,5. `fixed`: 5/3 ≈ 1,67, vì C vẫn có std 1. Bản `raw` có 62% giá trị dính ở ±1, nơi gradient bị nhân với gần 0. Sửa khởi tạo giảm còn 10% và hạ loss val 0,116 sau cùng số bước. Không có nơ-ron nào chết hẳn: MLP một lớp ẩn còn "cứu" được, mạng sâu hơn thì không.

Tự kiểm tra:

- `b2_tanh_hist.png`: hàng trên có hai cột cao dựng ở −1 và +1; hàng dưới trải rộng hơn.
- `b2_white_raw.png` có rất nhiều điểm trắng nhưng không có cột trắng toàn bộ.
- Loss val bản `fixed` thấp hơn bản `raw` ít nhất 0,05.

### Bước 3 — Thêm BatchNorm, vẽ tỉ lệ update/data theo lớp

**Liên hệ LLM.** LLM dùng LayerNorm hoặc RMSNorm thay cho BatchNorm, nhưng các đội train vẫn theo dõi đúng loại biểu đồ này: chuẩn activation và cỡ cập nhật của từng lớp. Một lớp lệch hẳn các lớp khác là dấu hiệu sớm của loss sắp nổ.

Mục tiêu: bật `bn=True` trong `MLP` (đã có sẵn trong `common.py`: `nn.BatchNorm1d(200)` đặt giữa `lin1` và tanh, `lin1` bỏ bias). Train 10.000 bước SGD lr 0,1, ghi log10(std(lr × grad) / std(θ)) mỗi bước cho ba ma trận C, W1, W2. So với bản không BN.

```python
# b3_batchnorm.py — thêm BatchNorm, vẽ tỉ lệ update/data theo lớp
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import MLP, Xtr, Ytr, Xva, Yva, split_loss, train, DEVICE

fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
for ax, bn in zip(axes, [False, True]):
    torch.manual_seed(0)
    model = MLP(init="fixed", bn=bn).to(DEVICE)
    with torch.no_grad():
        model(Xtr[:1000])
    sat = (model.h.abs() > 0.99).float().mean().item()
    tag = "có BN" if bn else "không BN"
    print(f"[{tag}] loss bước 0 = {split_loss(model, Xtr, Ytr):.3f}, |h| > 0.99 lúc đầu: {sat:.1%}")
    _, ud = train(model, "sgd", lr=0.1, steps=10000, log_ud=True)
    for name in ud[0]:
        series = [row[name] for row in ud]
        ax.plot(series, label=name, linewidth=0.8)
        print(f"   {name:12s} update/data: 100 bước đầu {sum(series[:100]) / 100:+.2f}, "
              f"1.000 bước cuối {sum(series[-1000:]) / 1000:+.2f}")
    ax.axhline(-3, color="k", linestyle="--")             # mốc tham chiếu 10^-3
    ax.set_title(f"{tag}: log10(std(lr·grad) / std(θ))")
    ax.set_xlabel("bước")
    ax.legend()
    print(f"[{tag}] train {split_loss(model, Xtr, Ytr):.4f}, val {split_loss(model, Xva, Yva):.4f}")
fig.tight_layout()
fig.savefig("figures/b3_update_ratio.png", dpi=120)
print("Đã lưu figures/b3_update_ratio.png")
```

Chạy: `python b3_batchnorm.py` (khoảng 2–3 phút trên CPU)

Kết quả kỳ vọng (bản NumPy, V = 66; tên tham số in theo PyTorch):

```
[không BN] loss bước 0 = 4.194, |h| > 0.99 lúc đầu: 10.0%
   C.weight     update/data: 100 bước đầu -3.18, 1.000 bước cuối -3.03
   lin1.weight  update/data: 100 bước đầu -2.96, 1.000 bước cuối -2.60
   lin2.weight  update/data: 100 bước đầu -1.17, 1.000 bước cuối -2.08
[không BN] train 0.9469, val 0.9575
[có BN] loss bước 0 = 4.193, |h| > 0.99 lúc đầu: 0.7%
   C.weight     update/data: 100 bước đầu -3.25, 1.000 bước cuối -3.06
   lin1.weight  update/data: 100 bước đầu -3.04, 1.000 bước cuối -2.55
   lin2.weight  update/data: 100 bước đầu -1.21, 1.000 bước cuối -2.14
[có BN] train 0.9448, val 0.9547
```

Đọc kết quả:

| Quan sát | Vì sao |
| --- | --- |
| BN hạ bão hoà lúc đầu từ 10% xuống 0,7% | BN ép tiền kích hoạt về std 1; tanh(2,65) ≈ 0,99 và chỉ khoảng 0,8% giá trị chuẩn vượt ±2,65 |
| C quanh −3; W1 từ −3 lên khoảng −2,6 | Gần mốc kinh nghiệm của Karpathy: mỗi bước sửa khoảng 0,1% trọng số |
| W2 lúc đầu quanh −1,2, sau đó về −2,1 | W2 bắt đầu rất nhỏ (std 0,01) nên mẫu số nhỏ, tỉ lệ cao; khi W2 lớn dần, tỉ lệ hạ xuống. Video cũng thấy lớp cuối lệch lúc đầu |
| Loss val gần như bằng nhau (0,9547 so với 0,9575) | Khởi tạo đã sửa ở bước 2. Với một lớp ẩn, BN chỉ là bảo hiểm; nó có ích rõ ở mạng sâu (bài giảng 1 mục 5) |

Tự kiểm tra:

- `b3_update_ratio.png` có hai khung, mỗi khung ba đường và một đường đứt nét ở −3.
- Sau 1.000 bước, các đường nằm trong khoảng −4 đến −2.
- Đổi lr thành 1,0 rồi chạy lại: ở những bước đầu, mọi đường dịch lên đúng 1 đơn vị (log10 của 10 lần). Quan sát loss, rồi đổi lại 0,1.
- Bỏ dòng `model.eval()` trong `split_loss`: loss val của bản có BN lệch đi một chút, vì BN dùng thống kê của chính tập val thay cho running stats. Đó là lỗi "quên eval()" của bài giảng 1 mục 5. Thêm lại.

### Bước 4 — So SGD, momentum, AdamW và AdamW + warmup + cosine

**Liên hệ LLM.** Đây là cấu hình tối ưu mà bài báo Llama 2 công bố: AdamW, warmup 2.000 bước, cosine về 10% đỉnh. Lab này dùng đúng khung đó, chỉ thu nhỏ số bước. Lab 5 (tuần 10) sẽ chép nguyên hàm `get_lr` sang GPT.

Mục tiêu: train 4 bản MLP giống hệt nhau (khởi tạo `fixed`, không BN), mỗi bản 5.000 bước với một cách tối ưu. Vẽ 4 đường loss trên một hình. In lịch lr để kiểm tra trước khi train.

| Cấu hình | lr | Vì sao chọn số này |
| --- | --- | --- |
| SGD | 0,1 | Giống Lab 3 |
| SGD + momentum 0,9 | 0,01 | Bước hiệu dụng η/(1 − β) = 0,1, so công bằng với SGD (bài giảng 2 mục 2) |
| AdamW | 3 × 10⁻³, weight decay 0,01 | Giá trị bài giảng 2 mục 9 gợi ý cho MLP nhỏ |
| AdamW + warmup 100 + cosine | đỉnh 3 × 10⁻³, đáy 3 × 10⁻⁴ | Cùng AdamW, chỉ thêm lịch |

AdamW chỉ decay tham số từ 2 chiều trở lên (C, W1, W2), đúng thông lệ nanoGPT. Chữ ký và mặc định của `torch.optim.AdamW(params, lr=0.001, betas=(0.9, 0.999), eps=1e-08, weight_decay=0.01, …)` lấy từ [tài liệu PyTorch 2.14](https://docs.pytorch.org/docs/2.14/generated/torch.optim.AdamW.html). Theo trang đó, bước co θ ← θ − γλθ chạy trước khi cập nhật m và v, nên weight decay không lọt vào m, v.

```python
# b4_optim.py — SGD, SGD + momentum, AdamW, AdamW + warmup + cosine: 4 đường loss
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import MLP, Xtr, Ytr, Xva, Yva, split_loss, train, get_lr, DEVICE

STEPS = 5000
RUNS = [  # (nhãn, optimizer, lr, có lịch không)
    ("SGD lr 0.1", "sgd", 0.1, False),
    ("SGD + momentum 0.9, lr 0.01", "momentum", 0.01, False),
    ("AdamW lr 3e-3", "adamw", 3e-3, False),
    ("AdamW 3e-3 + warmup 100 + cosine", "adamw", 3e-3, True),
]

for s in [0, 49, 99, 100, 1000, 2550, 4999]:              # kiểm tra lịch trước khi train
    print(f"bước {s:4d}: lr = {get_lr(s, 3e-3, STEPS):.6f}")

def smooth(xs, k=100):
    return [sum(xs[i:i + k]) / k for i in range(0, len(xs), k)]

plt.figure(figsize=(9, 5))
print("| Cấu hình | loss TB 100 bước đầu | TB 100 bước cuối | train | val |")
print("| --- | --- | --- | --- | --- |")
for label, opt, lr, sched in RUNS:
    torch.manual_seed(0)
    model = MLP(init="fixed").to(DEVICE)
    lossi, _ = train(model, opt, lr=lr, steps=STEPS, schedule=sched)
    sm = smooth(lossi)
    plt.plot([i * 100 for i in range(len(sm))], sm, label=label)
    print(f"| {label} | {sm[0]:.3f} | {sm[-1]:.3f} | "
          f"{split_loss(model, Xtr, Ytr):.4f} | {split_loss(model, Xva, Yva):.4f} |")
plt.ylim(0.8, 2.0)                                        # cắt điểm đầu để thấy rõ đoạn cuối
plt.xlabel("bước")
plt.ylabel("loss train (trung bình 100 bước)")
plt.legend()
plt.tight_layout()
plt.savefig("figures/b4_optim.png", dpi=120)
print("Đã lưu figures/b4_optim.png")
```

Chạy: `python b4_optim.py` (khoảng 2–4 phút trên CPU)

Kết quả kỳ vọng, phần lịch lr (không phụ thuộc dữ liệu, nên phải khớp từng chữ số):

```
bước    0: lr = 0.000030
bước   49: lr = 0.001500
bước   99: lr = 0.003000
bước  100: lr = 0.003000
bước 1000: lr = 0.002781
bước 2550: lr = 0.001650
bước 4999: lr = 0.000300
```

Bước 2.550 nằm giữa đoạn cosine: progress = (2.550 − 100)/4.900 = 0,5, hệ số 0,5, lr = 0,0003 + 0,5 × 0,0027 = 0,00165. Khớp cách tính ở bài giảng 2 mục 6.

Kết quả kỳ vọng, phần train (bản NumPy, V = 66):

| Cấu hình | loss TB 100 bước đầu | TB bước 900–1.000 | TB 100 bước cuối | train | val |
| --- | --- | --- | --- | --- | --- |
| SGD lr 0,1 | 2,752 | 1,191 | 0,974 | 0,9519 | 0,9711 |
| SGD + momentum 0,9, lr 0,01 | 2,885 | 1,189 | 0,966 | 0,9502 | 0,9691 |
| AdamW lr 3 × 10⁻³ | 2,494 | 1,079 | 1,004 | 0,9843 | 1,0081 |
| AdamW + warmup 100 + cosine | 3,259 | 1,074 | 0,915 | **0,9041** | **0,9199** |

(Cột "TB bước 900–1.000" không có trong bản in của script; đọc trên hình ở x = 900.)

Đọc kết quả theo bốn đường:

- **SGD và momentum gần như trùng nhau.** Đúng kỳ vọng: cùng bước hiệu dụng 0,1. Momentum hơn 0,002 ở val, nhỏ hơn mức nhiễu giữa hai lần chạy.
- **AdamW không lịch xuống nhanh nhất rồi chững lại.** Quanh bước 1.000 nó thấp hơn SGD 0,11. Đến cuối nó lại tệ nhất (val 1,008): bước cỡ 3 × 10⁻³ cho mọi tham số là quá lớn để "đậu" vào đáy, nên tham số nảy quanh đáy.
- **Warmup làm 100 bước đầu chậm hơn** (3,259, cao nhất). Đó là cái giá nhỏ và cố ý.
- **Cosine thắng rõ ở cuối.** Val 0,920, thấp hơn SGD 0,051 và thấp hơn AdamW không lịch 0,088. Cùng optimizer, chỉ khác lịch lr.

Chạy lại bản NumPy với seed khác cho cùng thứ tự: SGD 0,9645, AdamW 1,0212, AdamW + lịch 0,9159. Kết luận không phụ thuộc may rủi.

**Cách dùng scheduler dựng sẵn.** Nếu muốn thay `LambdaLR`, ghép `LinearLR` và `CosineAnnealingLR` bằng `SequentialLR` (chữ ký theo tài liệu [SequentialLR](https://docs.pytorch.org/docs/2.14/generated/torch.optim.lr_scheduler.SequentialLR.html), [LinearLR](https://docs.pytorch.org/docs/2.14/generated/torch.optim.lr_scheduler.LinearLR.html), [CosineAnnealingLR](https://docs.pytorch.org/docs/2.14/generated/torch.optim.lr_scheduler.CosineAnnealingLR.html)):

```python
warm = torch.optim.lr_scheduler.LinearLR(opt, start_factor=0.01, end_factor=1.0, total_iters=100)
cos = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=STEPS - 100, eta_min=3e-4)
sched = torch.optim.lr_scheduler.SequentialLR(opt, schedulers=[warm, cos], milestones=[100])
# trong vòng lặp: opt.step(); sched.step()
```

Bản này gần trùng `get_lr`. Khác biệt duy nhất nằm trong warmup: `LinearLR` tăng hệ số theo 0,01 + 0,99 × k/100, nên ở bước 99 hệ số là 0,9901 thay vì 1. Lab giữ `LambdaLR` vì một hàm Python dễ in, dễ kiểm tra hơn ba đối tượng lồng nhau.

Tự kiểm tra:

- 7 dòng lr khớp từng chữ số với bảng trên.
- `b4_optim.png` có 4 đường. Đường AdamW + lịch nằm thấp nhất ở 1.000 bước cuối.
- In `opt.param_groups[0]["lr"]` sau vòng lặp có lịch: phải ra 0,0003.
- Đổi thứ tự thành `sched.step()` trước `opt.step()`: PyTorch in cảnh báo về thứ tự gọi, và bước đầu tiên bị bỏ qua lr 3 × 10⁻⁵. Đổi lại.

### Bước 5 — Checklist "Khi loss không giảm"

**Liên hệ LLM.** Một lần pretrain hỏng tốn hàng nghìn giờ GPU. Vì vậy các đội train luôn có một danh sách kiểm tra cố định, chạy từ việc rẻ nhất đến việc đắt nhất. Lab 5 (tuần 10) sẽ dùng lại đúng danh sách này cho GPT.

Mục tiêu: chép checklist dưới đây vào `checklist.md`. Rồi tự làm hỏng model theo vài cách, để thấy mỗi lỗi hiện ra trên số đo như thế nào. Tỉ lệ update/data đã đo ở bước 3; bước này dùng lại nó làm một mục kiểm.

Thứ tự có chủ ý: mục trên rẻ hơn và bắt được nhiều lỗi hơn. Đừng chỉnh lr khi chưa qua mục 1–4.

- [ ] 1\. **Dữ liệu và nhãn.** In 5 cặp (ngữ cảnh → ký tự), dịch ngược qua `itos` = {i: c for c, i in stoi.items()}. Ngữ cảnh phải là 3 ký tự liền trước, nhãn là ký tự kế tiếp. Nhãn lệch một vị trí là lỗi hay gặp nhất.
- [ ] 2\. **Loss bước 0 gần ln V** (bước 1). Với V = 60 của Lab 3, cần khoảng ln 60 ≈ 4,09. Cao gấp nhiều lần là khởi tạo sai.
- [ ] 3\. **Overfit một batch nhỏ.** 8 mẫu có ngữ cảnh khác nhau, 2.000 bước: loss phải xuống dưới 0,01. Không xuống được thì lỗi nằm ở model, loss hoặc backward, không phải ở lr.
- [ ] 4\. **Thứ tự vòng lặp:** `zero_grad` → forward → loss → `backward` → (clip) → `opt.step()` → `sched.step()`. Quên `zero_grad` làm gradient cộng dồn qua các bước.
- [ ] 5\. **Gradient đến được mọi tham số.** Sau `backward`, không `p.grad` nào là `None` hay toàn 0. `clip_grad_norm_` trả về chuẩn gradient trước khi clip; in nó mỗi 100 bước.
- [ ] 6\. **Không có NaN hay inf.** Kiểm `torch.isfinite(loss)`. Hoặc truyền `error_if_nonfinite=True` vào `clip_grad_norm_` để dừng ngay khi chuẩn gradient không hữu hạn.
- [ ] 7\. **Activation không bão hoà** (bước 2). Phần trăm |h| > 0,99 dưới khoảng 10%. Không có nơ-ron nào bão hoà với mọi mẫu.
- [ ] 8\. **Tỉ lệ update/data quanh −3** (bước 3). Nằm trong khoảng −4 đến −2 sau vài trăm bước. Dưới −4: lr quá nhỏ. Trên −2 kéo dài: lr quá lớn.
- [ ] 9\. **Lịch lr đúng** (bước 4). In lr ở bước 0, giữa warmup, cuối warmup, giữa cosine, bước cuối. So với tính tay.
- [ ] 10\. **Chế độ train/eval đúng.** Đo loss trong `model.eval()` và `torch.no_grad()`, rồi trả về `model.train()`. Với BatchNorm, sai chỗ này làm loss val lệch.
- [ ] 11\. **So train với val.** Train giảm mà val tăng là overfit, không phải "loss không giảm". Cách chữa khác hẳn: thêm dữ liệu, weight decay, model nhỏ hơn.

**Code cho mục 3, 5, 6, 7.** Chạy trong `python` tương tác, ở thư mục `week08`. `register_forward_hook` gọi `hook(module, args, output)` mỗi lần forward xong ([tài liệu nn.Module](https://docs.pytorch.org/docs/2.14/generated/torch.nn.Module.html)). Ở đây `output` của `lin1` chính là `hpre`. Hook này giúp đo bão hoà ở mạng nhiều lớp mà không phải sửa `forward`. Chữ ký `clip_grad_norm_(parameters, max_norm, norm_type=2.0, error_if_nonfinite=False, foreach=None)` lấy từ [tài liệu clip\_grad\_norm\_](https://docs.pytorch.org/docs/2.14/generated/torch.nn.utils.clip_grad_norm_.html). Đặt `max_norm` rất lớn để chỉ đo mà không clip.

```python
# Mục 3, 5, 6, 7 của checklist: overfit 8 mẫu, theo dõi chuẩn gradient và bão hoà
import torch
import torch.nn.functional as F
from common import MLP, Xtr, Ytr, make_optimizer, DEVICE

seen, idx = set(), []                       # 8 mẫu có ngữ cảnh khác nhau
for i, row in enumerate(Xtr.tolist()):
    if tuple(row) not in seen:
        seen.add(tuple(row))
        idx.append(i)
    if len(idx) == 8:
        break
Xb, Yb = Xtr[idx], Ytr[idx]

torch.manual_seed(0)
model = MLP(init="fixed").to(DEVICE)
sat = {}
def hook(module, args, output):             # output của lin1 = hpre
    sat["lin1"] = (output.tanh().abs() > 0.99).float().mean().item()
handle = model.lin1.register_forward_hook(hook)

opt = make_optimizer(model, "sgd", 0.5)
for step in range(2000):
    loss = F.cross_entropy(model(Xb), Yb)
    opt.zero_grad(set_to_none=True)
    loss.backward()
    missing = [n for n, p in model.named_parameters() if p.grad is None]
    assert not missing, f"không có gradient: {missing}"     # mục 5
    norm = torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1e9,
                                          error_if_nonfinite=True)  # mục 6
    opt.step()
    if step in (0, 500, 1999):
        print(f"bước {step:4d}: loss {loss.item():.4f}, chuẩn grad {norm.item():.3f}, "
              f"|h| > 0.99: {sat['lin1']:.1%}")
handle.remove()                             # gỡ hook khi xong
```

Kết quả kỳ vọng: loss bước 0 gần ln V (4,09 với V = 60), bước 500 dưới 0,01, bước 1999 dưới 0,001. Chuẩn gradient giảm dần theo loss. Đây là ước lượng, số của bạn sẽ khác. Bản NumPy thu nhỏ (V = 12, xem bảng dưới) cho 2,497 → 0,001 → 0,0003.

**Làm hỏng có chủ ý.** Bảng dưới là kết quả thật của một bản NumPy thu nhỏ: V = 12, 1.200 "tên" giả sinh từ chuỗi Markov, embedding 4 chiều, lớp ẩn 32, SGD batch 32, 3.000 bước. Cỡ nhỏ để chạy trong 4 giây và kiểm logic. Số tuyệt đối không so được với MLP thật; hãy nhìn hướng thay đổi. Mức tham chiếu của bản này: ln 12 = 2,485; đoán theo tần suất ký tự cho val 2,420.

| Lỗi cố ý | Update/data W1 (TB 100 bước đầu → bước 2.000–3.000) | Loss | Mục checklist bắt được |
| --- | --- | --- | --- |
| Không lỗi, lr 0,1 | −3,09 → −2,49 | val 1,836 | (mốc so sánh) |
| lr 0,01 (nhỏ 10 lần) | −4,64 → −3,76 | val 1,999 | 8: dưới −4 lúc đầu |
| lr 1,0 (lớn 10 lần) | −1,66 → −1,65 | val 1,850 | 8: trên −2 suốt quá trình |
| lr 10 | khoảng −0,3 ngay từ đầu | loss train cuối 17,2 | 2 và 8: loss vượt xa ln V |
| Quên `zero_grad` | −1,74 → −3,30 | loss train cuối 246 | 4: update/data cao bất thường lúc đầu |
| Nhãn bị xáo trộn | (không đổi nhiều) | train 2,407, val 2,447 | 1: loss kẹt ở mức đoán theo tần suất |
| Bỏ hệ số 0,01 của W2 (raw) | không đo | loss bước 0 = 8,793 | 2 |

Cách đọc: tăng lr 10 lần đẩy đường update/data lên khoảng 1,5 đơn vị trong 100 bước đầu. Lớn hơn mức 1 đơn vị ở bước 3 vì W2 lớn nhanh hơn, kéo gradient về W1 lên theo. Quên `zero_grad` làm gradient cộng dồn, nên mỗi bước đi xa dần. Loss không nổ thành NaN mà kẹt ở số rất lớn. Nhãn xáo trộn là lỗi khó thấy nhất: không có gì nổ, loss chỉ dừng ở đúng mức "đoán theo tần suất". Vì vậy mục 1 đứng đầu danh sách.

Tự kiểm tra:

- `checklist.md` có đủ 11 ô `- [ ]` theo đúng thứ tự trên.
- Đoạn code overfit in loss bước 1999 dưới 0,001.
- Xoá dòng `opt.zero_grad(set_to_none=True)` trong `train` của `common.py`, chạy lại `b3_batchnorm.py` với `steps=1000`. Đường update/data của cả ba ma trận nhảy lên cao hơn hẳn mốc −3 ở đầu. Thêm lại dòng đó.

### Bước 6 — README

**Liên hệ LLM.** Mỗi lần train lớn đều có một trang ghi cấu hình, số đo và điều rút ra. Thiếu trang đó, ba tháng sau không ai nhớ vì sao chọn lr này.

Mục tiêu: viết `README.md` ghi lại số đo của bạn từ bước 1–5, kèm hình và ba điều rút ra. Người khác đọc xong phải chạy lại được.

README có 6 mục:

1. **Máy và phiên bản:** CPU, hệ điều hành, phiên bản torch, V, số mẫu train và val.
2. **Cách chạy:** các lệnh theo thứ tự, kèm thời gian mỗi lệnh trên máy bạn.
3. **Bảng số đo:** điền số của bạn vào mẫu bên dưới, cột "kỳ vọng" giữ nguyên để so.
4. **Hình:** chèn 4 hình trong `figures/`, mỗi hình một câu đọc.
5. **Ba điều rút ra:** mỗi điều một câu, có số.
6. **Checklist:** link tới `checklist.md`.

Mẫu README (chép rồi điền chỗ `___`):

```markdown
# Tuần 8 — Train MLP ký tự ổn định

## Máy và phiên bản
- Máy: ___ (CPU ___), hệ điều hành ___
- torch ___, DEVICE = "cpu"
- V = ___, train ___ mẫu, val ___ mẫu

## Cách chạy
| Lệnh | Thời gian trên máy tôi |
| --- | --- |
| python b1_loss0.py | ___ giây |
| python b2_init.py | ___ phút |
| python b3_batchnorm.py | ___ phút |
| python b4_optim.py | ___ phút |

## Bước 1 — Loss bước 0
| | Của tôi | Kỳ vọng (NumPy, V = 66) |
| --- | --- | --- |
| ln V | ___ | 4,190 |
| raw | ___ | 30,214 |
| fixed | ___ | 4,194 |

## Bước 2 — Khởi tạo
| | std hpre | \|h\| > 0,99 | val sau 10.000 bước |
| --- | --- | --- | --- |
| raw (của tôi) | ___ | ___ | ___ |
| fixed (của tôi) | ___ | ___ | ___ |
| raw (kỳ vọng) | 5,37 | 62,1% | 1,0733 |
| fixed (kỳ vọng) | 1,61 | 10,0% | 0,9575 |

## Bước 3 — BatchNorm và update/data (TB 1.000 bước cuối)
| | C.weight | lin1.weight | lin2.weight | val |
| --- | --- | --- | --- | --- |
| không BN (của tôi) | ___ | ___ | ___ | ___ |
| có BN (của tôi) | ___ | ___ | ___ | ___ |
| không BN (kỳ vọng) | −3,03 | −2,60 | −2,08 | 0,9575 |
| có BN (kỳ vọng) | −3,06 | −2,55 | −2,14 | 0,9547 |

## Bước 4 — Bốn cách tối ưu (5.000 bước)
| Cấu hình | TB 100 bước cuối | val của tôi | val kỳ vọng |
| --- | --- | --- | --- |
| SGD lr 0,1 | ___ | ___ | 0,9711 |
| SGD + momentum 0,9, lr 0,01 | ___ | ___ | 0,9691 |
| AdamW lr 3e-3 | ___ | ___ | 1,0081 |
| AdamW + warmup 100 + cosine | ___ | ___ | 0,9199 |

## Bước 5 — Lỗi cố ý
| Lỗi | Mục checklist bắt được | Dấu hiệu tôi thấy |
| --- | --- | --- |
| Quên zero_grad | 4 | ___ |
| lr gấp 10 lần | 8 | ___ |

## Hình
![histogram tanh](figures/b2_tanh_hist.png)
![bão hoà raw](figures/b2_white_raw.png)
![update/data](figures/b3_update_ratio.png)
![4 đường loss](figures/b4_optim.png)

## Ba điều rút ra
1. ___
2. ___
3. ___

Checklist: [checklist.md](checklist.md)
```

Thời gian chạy ghi ở các bước trước (1–4 phút mỗi script) là ước lượng, của bạn sẽ khác. Nếu thử `DEVICE = "cuda"` trên RTX 5060 hay `"mps"` trên M3, ghi thêm một dòng thời gian. Với model 20 nghìn tham số, đừng ngạc nhiên nếu GPU không nhanh hơn.

Tự kiểm tra:

- Không còn chỗ `___` nào trong `README.md`.
- Cả 4 hình hiện ra khi xem README trên GitHub hoặc trong VS Code (Ctrl+Shift+V).
- Mỗi điều rút ra có ít nhất một con số lấy từ bảng.

### Nếu bị kẹt

Tìm dòng lỗi hoặc triệu chứng giống của bạn nhất. Sửa xong thì chạy lại từ bước đang kẹt.

| Lỗi hoặc triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| `FileNotFoundError: ten_viet.txt` | Chưa chép file, hoặc chạy từ thư mục khác | `cd ai-roadmap/week08`, chạy lại lệnh `cp` ở bước 0 |
| `ModuleNotFoundError: common` | Script không nằm cùng thư mục với `common.py` | Để mọi file `b*.py` cạnh `common.py` |
| `ModuleNotFoundError: torch` | Chưa kích hoạt môi trường | Chạy lại lệnh `source` (hoặc `activate` trên Windows) ở bước 0 |
| `KeyError` trong `build_dataset` | File tên có ký tự không nằm trong `stoi` | Kiểm file có bị sửa giữa chừng không; `stoi` phải xây từ cùng danh sách `words` |
| `Expected all tensors to be on the same device` | Đổi `DEVICE` nhưng một tensor vẫn ở CPU | Thêm `.to(DEVICE)` cho model; tensor mới tạo thêm `device=DEVICE` |
| `Can't call numpy() on Tensor that requires grad` | Vẽ hình từ tensor còn trong đồ thị gradient | Bọc phần forward trong `torch.no_grad()` như bước 2, hoặc gọi `.detach()` |
| Loss bước 0 của `fixed` vẫn cỡ 30 | Gọi nhầm `MLP()` (mặc định `init="raw"`) | Truyền `init="fixed"` |
| Update/data của một lớp là `-inf` | Gradient của lớp đó toàn 0: W2 bị nhân 0, hoặc tanh bão hoà hết | Kiểm hệ số 0,01 ở `common.py`; kiểm lại lr (mục 7, 8 checklist) |
| Update/data cả ba lớp cao hơn −2 ngay từ đầu | lr quá lớn, hoặc quên `zero_grad` | Xem bảng "Làm hỏng có chủ ý" ở bước 5 |
| Cảnh báo `lr_scheduler.step()` gọi trước `optimizer.step()` | Đảo thứ tự hai lệnh | `opt.step()` trước, `sched.step()` sau |
| Loss thành `nan` | lr quá lớn, hoặc tự viết `log(softmax)` thay cho `F.cross_entropy` | Giảm lr 10 lần; dùng `F.cross_entropy`; bật `error_if_nonfinite=True` để biết bước nào hỏng |
| Loss val có BN khác hẳn kỳ vọng | Đo loss khi model còn ở chế độ train | Dùng `split_loss` (có sẵn `model.eval()`) |
| Script chạy quá 10 phút | Máy yếu, hoặc đang chạy trên GPU với model nhỏ | Giữ `DEVICE = "cpu"`; tạm hạ `steps` xuống 2.000 để thử trước |
| Số lệch xa kỳ vọng nhưng xu hướng giống | Dữ liệu và bộ sinh số ngẫu nhiên khác bản NumPy | Bình thường. Chỉ lo khi thứ tự các cấu hình đảo ngược |

### Tiêu chí đạt

Lab đạt khi cả 9 dòng dưới đều đạt. Ngưỡng tính theo số của bạn, không theo số kỳ vọng.

| # | Tiêu chí | Cách kiểm | Ngưỡng đạt |
| --- | --- | --- | --- |
| 1 | Loss bước 0 đúng | `b1_loss0.py` | `fixed` lệch ln V dưới 0,05; `raw` cao hơn ln V ít nhất 3 lần |
| 2 | Khởi tạo đã sửa | `b2_init.py` | \|h\| > 0,99 của `fixed` dưới 15%; val `fixed` thấp hơn `raw` ít nhất 0,05 |
| 3 | Có đủ hình | Thư mục `figures/` | 4 file: `b2_tanh_hist.png`, `b2_white_raw.png`, `b3_update_ratio.png`, `b4_optim.png` |
| 4 | Update/data hợp lý | `b3_batchnorm.py` | TB 1.000 bước cuối của cả ba ma trận nằm trong khoảng −4 đến −2 |
| 5 | Lịch lr đúng | 7 dòng lr của `b4_optim.py` | Khớp từng chữ số với bước 4 |
| 6 | Lịch lr có ích | Bảng in của `b4_optim.py` | Val của AdamW + warmup + cosine thấp nhất trong 4 cấu hình |
| 7 | Overfit được 8 mẫu | Đoạn code ở bước 5 | Loss bước 1999 dưới 0,01 |
| 8 | Checklist đủ | `checklist.md` | 11 ô `- [ ]`, đúng thứ tự; đã thử ít nhất 2 lỗi cố ý và ghi dấu hiệu |
| 9 | README đủ | `README.md` | Đủ 6 mục, không còn `___`, 3 điều rút ra đều có số |

Nếu dòng 6 không đạt nhưng mọi dòng khác đạt, chạy lại `b4_optim.py` với `seed=2` truyền thêm vào lời gọi `train`. Chênh lệch nhỏ hơn 0,01 có thể chỉ là nhiễu. Ghi cả hai lần vào README.

## Bài tập có lời giải

Mười bốn bài, từ dễ đến khó. Làm trên giấy trước, máy tính bỏ túi được phép. Bài 4, 5, 6, 7, 9, 10, 11, 12, 13 và 14 có thêm code NumPy chạy trên CPU. Chỉ xem lời giải sau khi đã có đáp số của mình. Mọi con số trong lời giải đã được kiểm lại bằng NumPy. Ký hiệu giống hai bài giảng: θ là tham số, g là gradient, η là learning rate, ln là logarit tự nhiên.

### Bài 1 (Dễ) — Loss mong đợi ở bước 0

Một MLP dự đoán ký tự tiếp theo với bộ ký tự V = 30. (a) Loss cross-entropy ở bước 0 nên vào khoảng bao nhiêu? (b) Bạn in ra loss bước 0 bằng 12. Xác suất trung bình model gán cho ký tự đúng là bao nhiêu? (c) Sửa thế nào?

**Lời giải.**

Model chưa học gì nên đoán đều: mỗi ký tự có xác suất 1/30. Loss = −ln(1/30) = ln 30 ≈ 3,401.

Loss 12 nghĩa là ký tự đúng nhận xác suất cỡ e⁻¹² ≈ 6,1 × 10⁻⁶, tức khoảng 1/163.000. Đoán đều cho 1/30. Model đang tự tin mà sai, vì logits ban đầu quá lớn.

Sửa: nhân W2 (lớp ra) với 0,01 và đặt b2 = 0, như Bài giảng 1 mục 1. Logits gần 0, softmax gần đều, loss bước 0 về gần 3,40. Không đặt W2 = 0 hẳn, vì khi đó gradient về lớp ẩn bằng 0.

```latex
\mathcal{L}_0 \approx -\ln\frac{1}{V} = \ln V = \ln 30 \approx 3{,}401
```

### Bài 2 (Dễ) — Bộ nhớ AdamW cho N tham số

Một model có N = 124 triệu tham số (cỡ GPT-2 small), train toàn bộ ở fp32 bằng AdamW. (a) m và v tốn bao nhiêu bộ nhớ? (b) Tính cả trọng số, gradient, m, v thì tổng là bao nhiêu? (c) Bỏ qua activation, VRAM 8 GB chứa được tối đa khoảng bao nhiêu tham số?

**Lời giải.**

fp32 tốn 4 byte một số. AdamW giữ m và v cho mỗi tham số: 8 byte/tham số. 124 × 10⁶ × 8 = 0,992 × 10⁹ byte ≈ 0,99 GB.

Trọng số 4 + gradient 4 + m 4 + v 4 = 16 byte/tham số. 124 × 10⁶ × 16 ≈ 1,98 GB. Riêng m và v đã bằng 2 lần trọng số.

8 × 10⁹ / 16 = 5 × 10⁸, khoảng 500 triệu tham số. Thực tế ít hơn nhiều, vì activation của batch và bộ nhớ của CUDA cũng chiếm chỗ. Mixed precision kiểu bài giảng (2 + 2 + 4 + 4 + 4) cũng ra 16 byte/tham số, nên không giúp gì cho phần này.

```latex
\text{Bộ nhớ} = N \times (4_{\theta} + 4_{g} + 4_{m} + 4_{v}) = 16N \ \text{byte}
```

### Bài 3 (Dễ) — std đầu ra của một lớp

Đầu vào x có 256 thành phần, độc lập, trung bình 0, std 1. Trọng số W có std 0,1, trung bình 0. (a) std của y = xW là bao nhiêu? (b) Xếp 10 lớp tuyến tính như vậy thì std cuối cỡ nào? (c) Chọn std(W) để std(y) = 1. std Kaiming cho tanh và cho ReLU là bao nhiêu?

**Lời giải.**

Var(y) = fan\_in × Var(w) × Var(x) = 256 × 0,01 × 1 = 2,56. std(y) = 1,6.

Mỗi lớp nhân std với 1,6. Sau 10 lớp: 1,6¹⁰ ≈ 110.

Muốn 256 × Var(w) = 1 thì std(w) = 1/√256 = 1/16 = 0,0625. Kaiming nhân thêm gain: tanh là (5/3)/16 ≈ 0,1042; ReLU là √2/16 ≈ 0,0884.

Kiểm tra bằng mô phỏng 10.000 mẫu: std(w) = 0,1 cho std(y) = 1,598; std(w) = 1/16 cho 1,002. Khớp tính tay.

```latex
\mathrm{Var}(y) = n_{\text{in}}\,\mathrm{Var}(w)\,\mathrm{Var}(x), \qquad \mathrm{std}(w) = \frac{\text{gain}}{\sqrt{n_{\text{in}}}}
```

### Bài 4 (Dễ) — LayerNorm trên một vector

Một token có vector đặc trưng x = \[2, 4, 6, 8\]. γ = 1, β = 0, bỏ qua ε. (a) Tính LayerNorm(x). (b) Tính LayerNorm(x + 100) và LayerNorm(10x). Nhận xét. (c) Vector \[1, 1, 1, 1\] cho kết quả gì? Vì sao cần ε?

**Lời giải.**

μ = (2 + 4 + 6 + 8)/4 = 5. Độ lệch: −3, −1, 1, 3. σ² = (9 + 1 + 1 + 9)/4 = 5, σ ≈ 2,236.

LayerNorm(x) = \[−3, −1, 1, 3\] / 2,236 ≈ \[−1,342; −0,447; 0,447; 1,342\].

Cộng 100 làm μ tăng 100, độ lệch không đổi. Nhân 10 làm cả độ lệch và σ tăng 10 lần. Cả hai trường hợp cho đúng kết quả cũ. LayerNorm bỏ qua mức chung và thang đo của từng token.

&#91;1, 1, 1, 1\] có σ = 0. Không có ε thì phép chia là 0/0. Có ε = 10⁻⁵ thì kết quả là \[0, 0, 0, 0\], không ra nan.

```python
import numpy as np

def layer_norm(x, eps=1e-5):
    mu = x.mean(axis=-1, keepdims=True)          # theo đặc trưng (axis=-1)
    var = x.var(axis=-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps)

x = np.array([2.0, 4.0, 6.0, 8.0])
print("LN(x)      :", layer_norm(x).round(4))
print("LN(x + 100):", layer_norm(x + 100).round(4))
print("LN(10x)    :", layer_norm(10 * x).round(4))
print("LN([1,1,1,1]):", layer_norm(np.ones(4)))
```

Kết quả (đã chạy, numpy 2.x):

```text
LN(x)      : [-1.3416 -0.4472  0.4472  1.3416]
LN(x + 100): [-1.3416 -0.4472  0.4472  1.3416]
LN(10x)    : [-1.3416 -0.4472  0.4472  1.3416]
LN([1,1,1,1]): [0. 0. 0. 0.]
```

### Bài 5 (Vừa) — BatchNorm và running stats

Một nơ-ron nhận batch 4 mẫu x = \[2, 4, 4, 10\]. γ = 2, β = 1, momentum m = 0,1. (a) Tính μ, σ², x̂ và y. (b) Running mean bắt đầu từ 0, running var từ 1 (mặc định PyTorch). Tính chúng sau bước này. PyTorch cập nhật running var bằng phương sai chia B − 1. (c) Ngay sau bước này, gọi eval và đưa vào x = 6. x̂ là bao nhiêu? So với x̂ của x = 6 nếu nó nằm trong batch vừa rồi.

**Lời giải.**

μ = 20/4 = 5. Độ lệch: −3, −1, −1, 5. σ² = (9 + 1 + 1 + 25)/4 = 9, σ = 3.

x̂ = \[−1; −0,333; −0,333; 1,667\]. y = 2x̂ + 1 = \[−1; 0,333; 0,333; 4,333\].

Running mean = 0,9 × 0 + 0,1 × 5 = 0,5. Phương sai chia B − 1 = 36/3 = 12. Running var = 0,9 × 1 + 0,1 × 12 = 2,1.

Eval: x̂ = (6 − 0,5)/√2,1 ≈ 3,795. Trong batch train: (6 − 5)/3 ≈ 0,333. Lệch hơn 10 lần.

Bài học: running stats cần hàng chục đến hàng trăm bước mới bắt kịp thống kê thật. Đánh giá val quá sớm, hoặc momentum quá nhỏ (0,001 như video) với ít bước, cho kết quả eval rất khác train.

```python
import numpy as np

x = np.array([2.0, 4.0, 4.0, 10.0])        # 4 mẫu, 1 nơ-ron
gamma, beta, eps, m = 2.0, 1.0, 1e-5, 0.1

mu, var = x.mean(), x.var()                 # var chia B (dùng để chuẩn hoá)
x_hat = (x - mu) / np.sqrt(var + eps)
print("mu =", mu, "var =", var, "x_hat =", x_hat.round(4), "y =", (gamma * x_hat + beta).round(4))

run_mean, run_var = 0.0, 1.0                # giá trị khởi đầu của PyTorch
run_mean = (1 - m) * run_mean + m * mu
run_var = (1 - m) * run_var + m * x.var(ddof=1)   # PyTorch dùng var chia B - 1 ở đây
print("running mean =", round(run_mean, 4), "running var =", round(run_var, 4))
print("eval, x = 6:", round((6 - run_mean) / np.sqrt(run_var + eps), 4),
      "| train, x = 6 trong batch này:", round((6 - mu) / np.sqrt(var + eps), 4))
```

Kết quả (đã chạy, numpy 2.x):

```text
mu = 5.0 var = 9.0 x_hat = [-1.     -0.3333 -0.3333  1.6667] y = [-1.      0.3333  0.3333  4.3333]
running mean = 0.5 running var = 2.1
eval, x = 6: 3.7954 | train, x = 6 trong batch này: 0.3333
```

### Bài 6 (Vừa) — BatchNorm khi batch = 1

Ở chế độ train, đưa vào BatchNorm một batch chỉ có 1 mẫu. γ = 2, β = 0,5. (a) Đầu ra là gì, với đầu vào 3, −50 hay 1.000? (b) Gradient về đầu vào bằng bao nhiêu? (c) PyTorch làm gì? Khi sinh văn bản với batch = 1 thì sao?

**Lời giải.**

B = 1 nên μ = x và σ² = 0. x̂ = (x − x)/√(0 + ε) = 0 với mọi x. Đầu ra luôn bằng β = 0,5.

Đầu ra không phụ thuộc đầu vào, nên gradient về x bằng 0. Mạng không học được gì qua lớp này.

PyTorch báo lỗi ValueError: Expected more than 1 value per channel when training. Ở chế độ eval thì không lỗi, vì BatchNorm dùng running stats chứ không dùng thống kê batch. Nhưng Transformer cần train và suy luận giống nhau với batch bất kỳ, nên dùng LayerNorm: Bài 4 chạy được với một vector đơn lẻ.

```python
import numpy as np

def bn_train(x, gamma=2.0, beta=0.5, eps=1e-5):
    mu, var = x.mean(axis=0), x.var(axis=0)      # thống kê theo batch (axis=0)
    return gamma * (x - mu) / np.sqrt(var + eps) + beta

for v in [3.0, -50.0, 1000.0]:
    print(f"batch = 1, đầu vào {v:7.1f} -> đầu ra {bn_train(np.array([[v]]))[0, 0]}")
```

Kết quả (đã chạy, numpy 2.x):

```text
batch = 1, đầu vào     3.0 -> đầu ra 0.5
batch = 1, đầu vào   -50.0 -> đầu ra 0.5
batch = 1, đầu vào  1000.0 -> đầu ra 0.5
```

### Bài 7 (Vừa) — tanh bão hoà trong MLP Lab 3

Lớp ẩn của Lab 3 nhận đầu vào 30 chiều (3 ký tự × embedding 10), std 1, rồi qua tanh. (a) W1 khởi tạo randn (std 1). std của tiền kích hoạt z là bao nhiêu? (b) Bao nhiêu phần trăm nơ-ron có |h| > 0,99? Gợi ý: |tanh z| > 0,99 khi |z| > atanh(0,99) ≈ 2,647. (c) Làm lại với Kaiming cho tanh. Trung bình 1 − tanh² đổi thế nào?

**Lời giải.**

std(z) = √30 × 1 × 1 ≈ 5,477.

z có phân phối gần chuẩn với std 5,477. |z| > 2,647 nghĩa là |z| lớn hơn 2,647/5,477 ≈ 0,483 lần std. Tra bảng phân phối chuẩn: P ≈ 62,9%. Gần hai phần ba số giá trị nằm ở vùng phẳng, gradient qua đó bị nhân dưới 0,02.

Kaiming: std(W1) = (5/3)/√30 ≈ 0,304, nên std(z) = 5/3 ≈ 1,667. Ngưỡng bằng 2,647/1,667 ≈ 1,59 lần std. P ≈ 11,2%.

Trung bình 1 − tanh² là cỡ gradient đi qua tanh. Với randn chỉ còn khoảng 0,147. Với Kaiming lên khoảng 0,43, gấp gần 3 lần. Mô phỏng dưới đây khớp tính tay trong sai số lấy mẫu.

```python
import numpy as np

rng = np.random.default_rng(0)
X = rng.standard_normal((5000, 30))               # 5.000 mẫu, fan_in = 30, std 1
W = rng.standard_normal((30, 200))                # randn: std 1
for ten, he_so in [("randn", 1.0), ("Kaiming tanh", (5 / 3) / np.sqrt(30))]:
    z = X @ (W * he_so)
    h = np.tanh(z)
    print(f"{ten:13s} std(z)={z.std():.3f}  |h|>0.99: {(np.abs(h) > 0.99).mean():.1%}"
          f"  trung bình 1-tanh^2: {(1 - h**2).mean():.3f}")
```

Kết quả (đã chạy, numpy 2.x):

```text
randn         std(z)=5.476  |h|>0.99: 62.1%  trung bình 1-tanh^2: 0.147
Kaiming tanh  std(z)=1.666  |h|>0.99: 11.1%  trung bình 1-tanh^2: 0.430
```

### Bài 8 (Vừa) — Vanishing và exploding gradient qua 50 lớp

Một mạng sâu 50 lớp. Khi đi ngược, mỗi lớp nhân cỡ gradient với một hệ số a cố định. (a) Tính cỡ gradient về lớp đầu với a = 0,9; 1,1; 0,8; 1,25. (b) Với a = 0,9, cần bao nhiêu lớp để gradient nhỏ hơn 10⁻⁶? (c) Thêm residual y = x + f(x) với f' = 0,01 mỗi lớp. Hệ số về lớp đầu là bao nhiêu?

**Lời giải.**

0,9⁵⁰ ≈ 0,0052: tắt gần 200 lần. 1,1⁵⁰ ≈ 117: nổ hơn 100 lần. 0,8⁵⁰ ≈ 1,4 × 10⁻⁵ và 1,25⁵⁰ ≈ 7,0 × 10⁴. Lệch khỏi 1 chỉ 10–25% mỗi lớp đã đủ làm hỏng mạng sâu.

0,9^L < 10⁻⁶ khi L > ln(10⁻⁶)/ln(0,9) ≈ 131,1. Cần 132 lớp.

Residual: mỗi lớp nhân với 1 + f' = 1,01. 1,01⁵⁰ ≈ 1,645. Gradient về đến lớp đầu với cỡ gần như nguyên vẹn. Đây là lý do mục 7 Bài giảng 1 gọi residual là đường cao tốc cho gradient. Lưu ý: nếu f' lớn (ví dụ 0,1) thì 1,1⁵⁰ lại nổ, nên nhánh f vẫn cần khởi tạo nhỏ và chuẩn hoá.

```latex
\frac{\partial \mathcal{L}}{\partial x_0} \sim a^{L}, \qquad
\text{residual: } \prod_{l=1}^{L}\bigl(1 + f_l'\bigr) = 1{,}01^{50} \approx 1{,}645
```

### Bài 9 (Vừa) — Lịch lr warmup + cosine ở bước t

η\_max = 6 × 10⁻⁴, warmup W = 200 bước, tổng T = 5.000 bước, η\_min = 0,1 × η\_max = 6 × 10⁻⁵. Bước t đếm từ 0, công thức như Bài giảng 2 mục 6. Tính lr ở các bước 0, 99, 199, 1.400, 2.600, 3.800, 4.999 và 6.000.

**Lời giải.**

Warmup (t < 200): η = 6 × 10⁻⁴ × (t + 1)/200. Bước 0: 3 × 10⁻⁶. Bước 99: 3 × 10⁻⁴. Bước 199: 6 × 10⁻⁴, đúng đỉnh.

Cosine: progress = (t − 200)/4.800. Bước 1.400: progress = 0,25. Hệ số = 0,5 × (1 + cos 0,25π) = 0,5 × (1 + 0,7071) ≈ 0,8536. η = 6 × 10⁻⁵ + 0,8536 × 5,4 × 10⁻⁴ ≈ 5,209 × 10⁻⁴.

Bước 2.600: progress = 0,5, hệ số 0,5. η = 6 × 10⁻⁵ + 2,7 × 10⁻⁴ = 3,3 × 10⁻⁴. Đây là trung bình cộng của đỉnh và đáy.

Bước 3.800: progress = 0,75, hệ số ≈ 0,1464. η ≈ 1,391 × 10⁻⁴. Bước 4.999: progress ≈ 1, η ≈ 6 × 10⁻⁵. Bước 6.000 vượt T, giữ η\_min = 6 × 10⁻⁵.

```python
import math

def get_lr(step, max_lr=6e-4, warmup=200, total=5000, min_ratio=0.1):
    min_lr = min_ratio * max_lr
    if step < warmup:                                   # warmup tuyến tính
        return max_lr * (step + 1) / warmup
    if step >= total:                                   # hết lịch: giữ min_lr
        return min_lr
    progress = (step - warmup) / (total - warmup)       # 0 -> 1
    coeff = 0.5 * (1 + math.cos(math.pi * progress))    # 1 -> 0
    return min_lr + coeff * (max_lr - min_lr)

for s in [0, 99, 199, 200, 1400, 2600, 3800, 4999, 6000]:
    print(f"bước {s:4d}: lr = {get_lr(s):.4e}")
```

Kết quả (đã chạy):

```text
bước    0: lr = 3.0000e-06
bước   99: lr = 3.0000e-04
bước  199: lr = 6.0000e-04
bước  200: lr = 6.0000e-04
bước 1400: lr = 5.2092e-04
bước 2600: lr = 3.3000e-04
bước 3800: lr = 1.3908e-04
bước 4999: lr = 6.0000e-05
bước 6000: lr = 6.0000e-05
```

### Bài 10 (Vừa) — Tính tay hai bước Adam

θ₀ = 2; η = 0,01; β₁ = 0,9; β₂ = 0,999; ε = 10⁻⁸; m₀ = v₀ = 0. Gradient lần lượt g₁ = −4 và g₂ = 2. (a) Tính m, v, m̂, v̂, bước đi và θ sau bước 1. (b) Làm tiếp bước 2. (c) Gradient bước 2 dương, vì sao θ vẫn tăng?

**Lời giải.**

Bước 1: m₁ = 0,1 × (−4) = −0,4. v₁ = 0,001 × 16 = 0,016. m̂₁ = −0,4/0,1 = −4. v̂₁ = 0,016/0,001 = 16, √v̂₁ = 4. Bước = 0,01 × (−4)/4 = −0,01. θ₁ = 2 − (−0,01) = 2,01. Bước đầu luôn có cỡ đúng bằng η.

Bước 2: m₂ = 0,9 × (−0,4) + 0,1 × 2 = −0,16. v₂ = 0,999 × 0,016 + 0,001 × 4 = 0,019984. m̂₂ = −0,16/(1 − 0,81) ≈ −0,8421. v̂₂ = 0,019984/(1 − 0,998001) ≈ 9,997, √v̂₂ ≈ 3,162. Bước = 0,01 × (−0,8421)/3,162 ≈ −0,002663. θ₂ ≈ 2,012663.

m vẫn âm vì nó nhớ gradient −4 của bước trước. Quán tính kéo θ đi tiếp theo hướng cũ, nhưng bước co lại còn khoảng một phần tư. Thêm vài gradient dương nữa thì m đổi dấu và θ quay đầu.

```python
import numpy as np

theta, lr = 2.0, 0.01
b1, b2, eps = 0.9, 0.999, 1e-8
m = v = 0.0
for t, g in enumerate([-4.0, 2.0], start=1):
    m = b1 * m + (1 - b1) * g
    v = b2 * v + (1 - b2) * g**2
    m_hat = m / (1 - b1**t)
    v_hat = v / (1 - b2**t)
    step = lr * m_hat / (np.sqrt(v_hat) + eps)
    theta -= step
    print(f"t={t} g={g:+.1f} m={m:+.6f} v={v:.6f} m_hat={m_hat:+.4f} "
          f"v_hat={v_hat:.4f} bước={step:+.6f} theta={theta:.6f}")
```

Kết quả (đã chạy, numpy 2.x):

```text
t=1 g=-4.0 m=-0.400000 v=0.016000 m_hat=-4.0000 v_hat=16.0000 bước=-0.010000 theta=2.010000
t=2 g=+2.0 m=-0.160000 v=0.019984 m_hat=-0.8421 v_hat=9.9970 bước=-0.002663 theta=2.012663
```

### Bài 11 (Khó) — AdamW, Adam+L2 và vai trò của sửa lệch

Một tham số θ = 1, gradient của loss g = 0,5, η = 0,01, λ = 0,1, β₁ = 0,9, β₂ = 0,999. Xét riêng bước đầu tiên (t = 1). (a) Adam+L2: cộng λθ vào gradient rồi chạy Adam. θ mới là bao nhiêu? So với Adam không có decay. (b) AdamW: co θ trước, rồi bước Adam chỉ dùng g. θ mới là bao nhiêu? (c) Nếu quên sửa lệch, bước 1 dài bao nhiêu với β₂ = 0,999? Với β₂ = 0,95 như nhiều LLM?

**Lời giải.**

Ở bước 1 có sửa lệch, m̂ = g và √v̂ = |g|. Bước đi bằng η × g/|g| = η, bất kể cỡ g.

Adam+L2: gradient mới là 0,5 + 0,1 × 1 = 0,6. Bước vẫn bằng η = 0,01. θ = 0,99, giống hệt Adam không decay. Phép chia cho √v̂ đã "nuốt" toàn bộ lực kéo về 0.

AdamW: co trước θ = 1 − 0,01 × 0,1 × 1 = 0,999. Sau đó bước Adam 0,01: θ = 0,989. Phần co 0,001 đứng ngoài phép chia nên không mất.

Bỏ sửa lệch: m₁ = (1 − β₁)g và √v₁ = √(1 − β₂) |g|. Bước = η × (1 − β₁)/√(1 − β₂). Với β₂ = 0,999: 0,1/0,0316 ≈ 3,16η, dài gấp 3 lần mong muốn. Với β₂ = 0,95: 0,1/0,2236 ≈ 0,447η, ngắn hơn một nửa. Quên sửa lệch làm cỡ các bước đầu phụ thuộc vào β, không còn quanh η.

```latex
\text{Bước 1 không sửa lệch} = \eta\,\frac{1-\beta_1}{\sqrt{1-\beta_2}}, \qquad
\text{có sửa lệch} = \eta
```

```python
import numpy as np

def adam_buoc1(g, lr=0.01, b1=0.9, b2=0.999, eps=1e-8, sua_lech=True):
    m, v = (1 - b1) * g, (1 - b2) * g**2
    if sua_lech:
        m, v = m / (1 - b1), v / (1 - b2)
    return lr * m / (np.sqrt(v) + eps)

theta, g, lr, lam = 1.0, 0.5, 0.01, 0.1
# Adam + L2: lực kéo về 0 nhét vào gradient
t_l2 = theta - adam_buoc1(g + lam * theta)
# AdamW: co tham số trước, rồi bước Adam chỉ dùng gradient của loss
t_w = theta - lr * lam * theta
t_w = t_w - adam_buoc1(g)
print(f"Adam+L2: {t_l2:.6f} | AdamW: {t_w:.6f} | Adam không decay: {theta - adam_buoc1(g):.6f}")

for b2 in [0.999, 0.95]:
    for sl in [True, False]:
        print(f"beta2={b2} sửa lệch={sl}: bước 1 = {adam_buoc1(g, b2=b2, sua_lech=sl):.6f}")
```

Kết quả (đã chạy, numpy 2.x):

```text
Adam+L2: 0.990000 | AdamW: 0.989000 | Adam không decay: 0.990000
beta2=0.999 sửa lệch=True: bước 1 = 0.010000
beta2=0.999 sửa lệch=False: bước 1 = 0.031623
beta2=0.95 sửa lệch=True: bước 1 = 0.010000
beta2=0.95 sửa lệch=False: bước 1 = 0.004472
```

### Bài 12 (Khó) — Gradient clipping: theo chuẩn tổng, theo giá trị, theo từng tensor

Model có hai tham số: ma trận W với gradient \[\[1, 2\], \[2, 0\]\] và bias b với gradient \[4\]. Ngưỡng 1. (a) Clip theo chuẩn tổng như clip\_grad\_norm\_. (b) Clip theo giá trị như clip\_grad\_value\_(…, 1.0). (c) Clip riêng từng tensor về chuẩn 1. Với mỗi cách, tính gradient mới, chuẩn mới và cos góc với gradient gốc. Cách nào giữ hướng?

**Lời giải.**

Ghép mọi gradient thành một vector (1, 2, 2, 0, 4). Chuẩn tổng = √(1 + 4 + 4 + 0 + 16) = √25 = 5.

Theo chuẩn tổng: hệ số = 1/5 = 0,2. Gradient mới (0,2; 0,4; 0,4; 0; 0,8), chuẩn 1, cos = 1. Hướng giữ nguyên.

Theo giá trị: mỗi phần tử bị cắt về \[−1, 1\], ra (1, 1, 1, 0, 1). Chuẩn 2, vẫn lớn hơn ngưỡng. cos = (1 + 2 + 2 + 0 + 4)/(5 × 2) = 0,9. Hướng lệch khoảng 26°. Thành phần lớn nhất (4) bị cắt mạnh nhất.

Theo từng tensor: chuẩn W = 3, chuẩn b = 4. W chia 3, b chia 4: (0,333; 0,667; 0,667; 0; 1). Chuẩn √2 ≈ 1,414, cos ≈ 0,990. Tỉ lệ giữa W và b bị thay đổi, nên hướng cũng lệch.

Chỉ clip theo chuẩn tổng giữ đúng hướng. Vì vậy truyền model.parameters() một lần vào clip\_grad\_norm\_, không gọi riêng cho từng lớp.

```python
import numpy as np

gW = np.array([[1.0, 2.0], [2.0, 0.0]])   # gradient của ma trận W
gb = np.array([4.0])                      # gradient của bias b
flat = lambda gs: np.concatenate([g.ravel() for g in gs])
cos = lambda a, b: a @ b / (np.linalg.norm(a) * np.linalg.norm(b))
goc = flat([gW, gb])

# (a) clip theo chuẩn tổng, như clip_grad_norm_
tong = np.linalg.norm(goc)
hs = min(1.0, 1.0 / (tong + 1e-6))
a = flat([gW * hs, gb * hs])
print(f"(a) chuẩn tổng={tong:.4f} hệ số={hs:.4f} -> {a.round(4)} chuẩn={np.linalg.norm(a):.4f} cos={cos(goc, a):.4f}")

# (b) clip theo giá trị, như clip_grad_value_(…, 1.0)
b = np.clip(goc, -1, 1)
print(f"(b) {b} chuẩn={np.linalg.norm(b):.4f} cos={cos(goc, b):.4f}")

# (c) clip riêng từng tensor về chuẩn 1
c = flat([gW / np.linalg.norm(gW), gb / np.linalg.norm(gb)])
print(f"(c) chuẩn W={np.linalg.norm(gW):.4f} chuẩn b={np.linalg.norm(gb):.4f} -> {c.round(4)} chuẩn={np.linalg.norm(c):.4f} cos={cos(goc, c):.4f}")
```

Kết quả (đã chạy, numpy 2.x):

```text
(a) chuẩn tổng=5.0000 hệ số=0.2000 -> [0.2 0.4 0.4 0.  0.8] chuẩn=1.0000 cos=1.0000
(b) [1. 1. 1. 0. 1.] chuẩn=2.0000 cos=0.9000
(c) chuẩn W=3.0000 chuẩn b=4.0000 -> [0.3333 0.6667 0.6667 0.     1.    ] chuẩn=1.4142 cos=0.9899
```

### Bài 13 (Vừa) — Gain khi bỏ tanh, và khi có chuẩn hoá

Một mạng 10 lớp tuyến tính, mỗi lớp 100 chiều, không có hàm kích hoạt. W = gain × randn / √100. Đầu vào std 1. (a) std đầu ra sau 10 lớp là bao nhiêu với gain 0,5; 1; 5/3? (b) Sau mỗi lớp thêm chuẩn hoá theo batch (γ = 1, β = 0). std cuối là bao nhiêu? (c) Vì sao gain 5/3 đúng cho tanh mà sai khi bỏ tanh?

Lời giải.

Mỗi lớp nhân std với đúng gain, vì 100 × (gain²/100) × 1 = gain². Sau 10 lớp: 0,5¹⁰ ≈ 9,8 × 10⁻⁴ (tắt); 1¹⁰ = 1 (giữ nguyên); (5/3)¹⁰ ≈ 165 (nổ).

Chuẩn hoá đưa std về 1 sau mỗi lớp, nên đầu ra có std 1 với mọi gain. Có chuẩn hoá thì chọn gain không còn quan trọng.

Gain 5/3 bù cho phần tín hiệu mà tanh ép lại. Bỏ tanh thì không còn gì co, phần bù thừa ra bị nhân dồn qua 10 lớp. Karpathy làm đúng thí nghiệm này trong makemore Part 3, đoạn bỏ hết tanh. Mô phỏng dưới đây khớp tính tay; dòng gain 1 lệch nhẹ (1,056) vì ma trận ngẫu nhiên có hạn, nên dòng 5/3 cũng lệch cùng tỉ lệ (174,6 so với 165).

```python
import numpy as np

rng = np.random.default_rng(0)
d, L = 100, 10                                    # 10 lớp tuyến tính, mỗi lớp 100 chiều
x0 = rng.standard_normal((1000, d))               # batch 1.000 mẫu, std 1
Ws = [rng.standard_normal((d, d)) / np.sqrt(d) for _ in range(L)]   # std 1/sqrt(fan_in)

def chuan_hoa(z, eps=1e-5):                       # chuẩn hoá theo batch, γ = 1, β = 0
    return (z - z.mean(0)) / np.sqrt(z.var(0) + eps)

for gain in [0.5, 1.0, 5 / 3]:
    for co_norm in [False, True]:
        x = x0
        for W in Ws:
            x = x @ (W * gain)
            if co_norm:
                x = chuan_hoa(x)
        ten = "có chuẩn hoá" if co_norm else "không chuẩn hoá"
        print(f"gain={gain:.3f} {ten:16s}: std sau 10 lớp = {x.std():.4g}")
```

Kết quả (đã chạy, numpy 2.x):

```text
gain=0.500 không chuẩn hoá : std sau 10 lớp = 0.001031
gain=0.500 có chuẩn hoá    : std sau 10 lớp = 1
gain=1.000 không chuẩn hoá : std sau 10 lớp = 1.056
gain=1.000 có chuẩn hoá    : std sau 10 lớp = 1
gain=1.667 không chuẩn hoá : std sau 10 lớp = 174.6
gain=1.667 có chuẩn hoá    : std sau 10 lớp = 1
```

### Bài 14 (Khó) — BatchNorm và LayerNorm trên tensor (B, T, C)

Tensor x có shape (B, T, C) = (32, 8, 64): 32 chuỗi, mỗi chuỗi 8 token, mỗi token 64 đặc trưng. BatchNorm lấy thống kê của mỗi kênh trên cả B và T. (a) BatchNorm, LayerNorm, RMSNorm mỗi loại tính bao nhiêu bộ thống kê, mỗi bộ trên bao nhiêu số? Mỗi loại có bao nhiêu tham số học? (b) Cộng 10 vào token t = 5 của chuỗi 0. Đầu ra ở token t = 2 của chuỗi 0 có đổi không, với BatchNorm và với LayerNorm? Vì sao điều này hỏng một mô hình ngôn ngữ?

Lời giải.

BatchNorm: 64 bộ (μ, σ²), mỗi bộ trên 32 × 8 = 256 số; γ, β có 64 + 64 = 128 tham số. LayerNorm: 32 × 8 = 256 bộ, mỗi bộ trên 64 số của một token; cũng 128 tham số. RMSNorm: 256 bộ, chỉ tính RMS; chỉ có γ, 64 tham số.

BatchNorm: token t = 5 nằm trong 256 số dùng để tính μ, σ² của mọi kênh. μ tăng 10/256 ≈ 0,039 và σ tăng khoảng 18% (√(1 + 100/256) ≈ 1,18), nên x̂ ở t = 2 co lại khoảng 15%. Với |x̂| cỡ 2–3, lệch cỡ 0,3–0,5; mô phỏng cho 0,53. LayerNorm: thống kê của t = 2 chỉ dùng 64 số của chính nó, lệch đúng bằng 0.

Với BatchNorm, đầu ra ở t = 2 "biết" token t = 5, tức biết trước tương lai. Khi train, model có thể dựa vào đó để đoán. Khi sinh văn bản, token t = 5 chưa tồn tại, nên model hỏng. LayerNorm và RMSNorm không có lỗi này (Bài giảng 1 mục 6).

```python
import numpy as np

rng = np.random.default_rng(0)
B, T, C = 32, 8, 64
x = rng.standard_normal((B, T, C))
eps = 1e-5

def batch_norm(x):                     # mỗi kênh c: thống kê trên (B, T)
    mu = x.mean(axis=(0, 1), keepdims=True)
    var = x.var(axis=(0, 1), keepdims=True)
    return (x - mu) / np.sqrt(var + eps)

def layer_norm(x):                     # mỗi token (b, t): thống kê trên C
    mu = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps)

print("số bộ thống kê: BN =", x.mean(axis=(0, 1)).size, "| LN =", x.mean(axis=-1).size)

# Sửa token TƯƠNG LAI (vị trí t = 5) của chuỗi 0, rồi xem đầu ra ở vị trí t = 2
x2 = x.copy()
x2[0, 5] += 10.0
for ten, f in [("BatchNorm", batch_norm), ("LayerNorm", layer_norm)]:
    lech = np.abs(f(x2)[0, 2] - f(x)[0, 2]).max()
    print(f"{ten}: đổi token t=5, đầu ra ở t=2 lệch tối đa {lech:.2e}")
```

Kết quả (đã chạy, numpy 2.x):

```text
số bộ thống kê: BN = 64 | LN = 256
BatchNorm: đổi token t=5, đầu ra ở t=2 lệch tối đa 5.31e-01
LayerNorm: đổi token t=5, đầu ra ở t=2 lệch tối đa 0.00e+00
```

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Loss bước 0 cao hơn ln V nhiều (ví dụ 12 với V = 30) | Logits ban đầu lớn vì W2 khởi tạo randn | Nhân W2 với 0,01, đặt b2 = 0; in loss trước bước đầu và so với ln V (Bài 1) |
| Histogram tanh có hai cột cao ở −1 và +1, lớp đầu học rất chậm | Tiền kích hoạt quá lớn do không chia √fan\_in | std(W) = gain/√fan\_in, gain 5/3 cho tanh, √2 cho ReLU (Bài 3, Bài 7) |
| W1.grad là None sau backward(), kèm cảnh báo "non-leaf Tensor" | Viết W1 = torch.randn(30, 200, requires\_grad=True) \* 0.3: phép nhân tạo tensor mới không phải lá, PyTorch không lưu .grad cho nó | Tạo và nhân hệ số trước, rồi mới gọi W1.requires\_grad\_(True) |
| Sau khi "sửa" khởi tạo, loss giảm rất chậm trong vài nghìn bước đầu | Thu nhỏ quá tay (ví dụ W1 × 0,001): h gần 0, nên gradient của W2 (tỉ lệ với h) cũng gần 0 | Dùng gain/√fan\_in thay vì đoán; kiểm tra std tiền kích hoạt nằm trong khoảng 0,5–2 (Bài 3, Bài 13) |
| Gradient lớp đầu nhỏ hơn lớp cuối hàng trăm lần, hoặc lớn vọt | Mỗi lớp nhân gradient với hệ số khác 1, dồn theo cấp số nhân | Khởi tạo đúng, thêm chuẩn hoá và residual (Bài 8) |
| Loss val khi eval khác hẳn loss train cùng dữ liệu | Quên model.eval(), hoặc running stats của BatchNorm chưa bắt kịp | Gọi model.eval() trước khi đánh giá, model.train() khi train tiếp; train đủ bước trước khi tin số eval (Bài 5) |
| ValueError: Expected more than 1 value per channel when training | Batch có 1 mẫu (thường là batch cuối) đi qua BatchNorm | drop\_last=True trong DataLoader, hoặc dùng LayerNorm (Bài 6) |
| Sau LayerNorm, từng token không có trung bình 0 | Chuẩn hoá nhầm theo axis=0 (theo batch) | mean, var theo axis=-1, keepdims=True; kiểm tra out.mean(-1) gần 0 (Bài 4) |
| Loss train của mô hình ngôn ngữ thấp bất thường, nhưng sinh văn bản từng token thì rất tệ | BatchNorm lấy thống kê trên cả chiều T: token t thấy được token tương lai | Dùng LayerNorm hoặc RMSNorm theo chiều cuối C (Bài 14) |
| Biểu đồ update/data có giá trị inf hoặc nan | Vẽ cả bias hoặc β khởi tạo bằng 0: std(θ) = 0 ở bước đầu, phép chia ra vô cùng | Chỉ vẽ tham số có p.ndim == 2, hoặc cộng 1e-12 vào mẫu số |
| Loss nổ thành nan trong vài trăm bước đầu dù lr đỉnh hợp lý | Không warmup: bước lớn khi v̂ còn nhiễu | Warmup tuyến tính vài trăm đến vài nghìn bước (Bài 9) |
| Cuối train lr tăng trở lại, loss xấu đi | Hàm lịch thiếu nhánh t ≥ T: progress vượt 1 nên cosine đi lên lại (bước 9.800 trong Bài 9 quay về đúng đỉnh 6 × 10⁻⁴) | Giữ min\_lr khi t ≥ T; in lr vài bước cuối để kiểm (Bài 9) |
| weight\_decay gần như không có tác dụng | Dùng torch.optim.Adam(weight\_decay=…): đó là L2, bị chia cho √v̂ | Dùng torch.optim.AdamW (Bài 11) |
| Adam tự viết có vài bước đầu dài gấp 3 lần lr | Quên sửa lệch, hoặc đếm t từ 0 nên chia cho 1 − β⁰ = 0 | Chia m, v cho 1 − βᵗ với t đếm từ 1; so bước đầu với η (Bài 10, Bài 11) |
| Thêm clip mà chuẩn gradient log ra vẫn vượt ngưỡng, hoặc hướng cập nhật bị lệch | Dùng clip\_grad\_value\_, clip riêng từng lớp, hoặc đặt clip sau optimizer.step() | clip\_grad\_norm\_(model.parameters(), 1.0) một lần, giữa loss.backward() và optimizer.step() (Bài 12). Giá trị clip\_grad\_norm\_ trả về là chuẩn trước khi clip, nên nó vượt ngưỡng là bình thường |
| CUDA out of memory khi đổi từ SGD sang AdamW | m và v tốn thêm 8 byte/tham số | Giảm batch và dùng gradient accumulation; với model lớn dùng LoRA (Bài 2) |

## Câu hỏi tự kiểm tra

Mười hai câu, từ dễ đến khó, không trùng với Bài tập. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Mọi con số đã kiểm lại bằng Python và NumPy. ln là logarit tự nhiên.

### Câu 1. Tokenizer của Llama 2 có V = 32.000 token. Loss bước 0 nên vào khoảng bao nhiêu? Bạn in ra 25 thì sao? Bạn in ra 1,0 thì sao?

**Đáp án mẫu.** Model chưa học gì nên đoán đều, loss ≈ ln 32.000 ≈ 10,37. Loss 25 nghĩa là token đúng nhận xác suất cỡ e⁻²⁵ ≈ 1,4 × 10⁻¹¹, thấp hơn mức đoán đều 1/32.000 hàng triệu lần: logits ban đầu quá lớn, cần thu nhỏ lớp ra. Loss 1,0 ở bước 0 còn đáng ngờ hơn: model chưa học mà đã gán xác suất e⁻¹ ≈ 0,37 cho token đúng. Đó gần như chắc chắn là bug, ví dụ nhãn bị lệch nên model "nhìn thấy" đáp án trong đầu vào. Loss quá cao hay quá thấp ở bước 0 đều phải dừng lại kiểm tra trước khi train.

### Câu 2. Một nơ-ron tanh đang cho h = 0,97 với hầu hết mẫu. Gradient đi qua nó bị nhân với bao nhiêu? So với h = 0,5. Vì sao nơ-ron này học chậm dù loss vẫn còn cao?

**Đáp án mẫu.** Đạo hàm tanh tính theo đầu ra là 1 − h². Với h = 0,97: 1 − 0,9409 = 0,0591, tức gradient bị chia khoảng 17 lần. Với h = 0,5: 1 − 0,25 = 0,75, gần như nguyên vẹn. h = 0,97 ứng với tiền kích hoạt khoảng atanh(0,97) ≈ 2,09, nằm trên phần phẳng của đường tanh. Loss cao vẫn tạo gradient lớn ở lớp ra, nhưng khi đi ngược qua nơ-ron này nó bị nhân 0,06 trước khi tới W1, nên W1 gần như đứng yên. Nếu h ≈ ±1 với mọi mẫu trong batch thì nơ-ron coi như chết.

### Câu 3. Mạng 20 lớp ReLU, mỗi lớp 512 → 512. So std khởi tạo Xavier và Kaiming. Dùng Xavier thì tín hiệu ở lớp 20 còn cỡ bao nhiêu?

**Đáp án mẫu.** Xavier: std = √(2/(fan\_in + fan\_out)) = √(2/1.024) ≈ 0,0442, tức Var(w) = 1/512. Kaiming cho ReLU: std = √2/√512 = √(2/512) = 0,0625. Với Xavier, phép nhân ma trận giữ nguyên trung bình bình phương, nhưng ReLU vứt nửa âm nên mỗi lớp nhân nó với 0,5. Sau 20 lớp: 0,5²⁰, nên căn trung bình bình phương còn 0,5¹⁰ ≈ 0,001. Mô phỏng 1.000 mẫu cho 0,00085 với Xavier và 0,83 với Kaiming. Hệ số gain √2 sinh ra chính để bù nửa bị ReLU cắt.

### Câu 4. Trong Transformer, tensor có shape (B, T, d) = (8, 1.024, 768). LayerNorm tính bao nhiêu cặp (μ, σ), mỗi cặp trên bao nhiêu số? Nếu dùng BatchNorm theo đặc trưng thì sao? Nêu ba lý do Transformer chọn LayerNorm/RMSNorm.

**Đáp án mẫu.** LayerNorm tính 8 × 1.024 = 8.192 cặp (μ, σ), mỗi cặp trên 768 số của một token. BatchNorm tính 768 cặp, mỗi cặp trên 8.192 số trộn từ mọi câu và mọi vị trí. Lý do thứ nhất: khi sinh văn bản thường chạy batch = 1, còn LayerNorm không cần batch. Thứ hai: token đệm (padding) và câu dài ngắn khác nhau sẽ làm bẩn thống kê batch. Thứ ba: LayerNorm tính giống hệt nhau khi train và khi dùng, không có running stats để lệch. Số tham số học: LayerNorm 2 × 768 = 1.536 (γ, β), RMSNorm chỉ 768 (γ).

### Câu 5. Cho x = \[1, −1, 3, −3\]. Tính LayerNorm và RMSNorm của x và của x + 2 (γ = 1, β = 0, bỏ ε). Kết quả nói gì về khác biệt giữa hai cách?

**Đáp án mẫu.** x có trung bình 0 và trung bình bình phương 5, nên cả LayerNorm lẫn RMSNorm đều cho x/√5 ≈ \[0,447; −0,447; 1,342; −1,342\]. Với x + 2 = \[3, 1, 5, −1\]: LayerNorm trừ trung bình 2 nên ra đúng kết quả cũ. RMSNorm chia cho √((9 + 1 + 25 + 1)/4) = 3, ra \[1; 0,333; 1,667; −0,333\], khác hẳn. Vậy RMSNorm không "quên" mức chung của token, chỉ chuẩn hoá độ lớn. Llama vẫn chọn RMSNorm vì bỏ một phép trừ trung bình, rẻ hơn một chút, mà trong thực nghiệm chất lượng tương đương.

### Câu 6. Bạn đổi momentum từ β = 0,9 lên 0,99 nhưng giữ nguyên η. Bước hiệu dụng thay đổi bao nhiêu? Với gradient không đổi, sau 10 bước v đạt bao nhiêu phần trăm giá trị cuối?

**Đáp án mẫu.** Bước hiệu dụng là η/(1 − β): từ 10η lên 100η, mạnh gấp 10 lần, dễ làm loss nổ. Muốn so công bằng thì phải chia η cho 10. Với gradient g = 1 không đổi, v sau k bước là (1 − βᵏ)/(1 − β). β = 0,9: sau 10 bước v = 6,51, tức 65% của mức 10. β = 0,99: sau 10 bước v = 9,56, chỉ 9,6% của mức 100. Để đạt 95% mức cuối, β = 0,9 cần 29 bước, β = 0,99 cần khoảng 299 bước: β càng lớn thì càng nhớ lâu nhưng càng chậm phản ứng.

### Câu 7. Nhân loss với 1.000 (ví dụ quên chia cho số mẫu). Bước SGD và bước Adam thay đổi thế nào? Ngược lại, nếu gradient của một tham số chỉ cỡ 10⁻⁹ thì ε = 10⁻⁸ làm gì?

**Đáp án mẫu.** Gradient cũng nhân 1.000. Bước SGD là η × g nên to gấp 1.000 lần, gần như chắc chắn nổ. Với Adam, m̂ nhân 1.000 và √v̂ cũng nhân 1.000, nên m̂/√v̂ không đổi: bước Adam gần như không bị ảnh hưởng. Đây là lý do Adam ít nhạy với thang đo của loss. Nhưng khi |g| ≈ 10⁻⁹ thì √v̂ ≈ 10⁻⁹, nhỏ hơn ε, và bước thành η × 10⁻⁹/(10⁻⁹ + 10⁻⁸) ≈ η/11: ε chặn không cho tham số gần như không có tín hiệu được đẩy đi bước đầy đủ.

### Câu 8. Nhiều LLM dùng β₂ = 0,95 thay cho 0,999. Giả sử gradient ổn định ở 1 (m = v = 1) rồi một bước nhảy vọt lên 100. Tính bước Adam ngay lúc đó với hai giá trị β₂, và cho biết bao lâu sau bước đi trở lại bình thường.

**Đáp án mẫu.** m = 0,9 × 1 + 0,1 × 100 = 10,9 ở cả hai trường hợp. β₂ = 0,999: v = 0,999 + 0,001 × 10.000 ≈ 11,0, √v ≈ 3,32, bước ≈ 3,29η, dài gấp 3 lần bình thường đúng lúc gradient bất thường. β₂ = 0,95: v = 0,95 + 0,05 × 10.000 ≈ 501, √v ≈ 22,4, bước chỉ ≈ 0,49η. Sau đó với β₂ = 0,999, v giảm chậm (nửa đời khoảng 693 bước) nên bước bị kẹt quanh 0,32η và cần khoảng 3.750 bước mới về lại 0,9η. Với β₂ = 0,95 (nửa đời khoảng 13,5 bước) chỉ cần khoảng 150 bước. Mô phỏng bằng Python khớp các số trên.

### Câu 9. Bạn muốn fine-tune toàn bộ một model 1,5 tỷ tham số trên RTX 5060 8 GB bằng AdamW, mixed precision 16 byte/tham số như bài giảng. Có vừa không? Nếu đóng băng model (bf16) và chỉ train LoRA 10 triệu tham số thì sao?

**Đáp án mẫu.** Full fine-tune cần 1,5 × 10⁹ × 16 = 24 GB, gấp 3 lần VRAM, chưa kể activation. Trong 16 byte đó, riêng m và v đã là 8 byte. Với LoRA, trọng số gốc đóng băng chỉ cần bản bf16: 1,5 × 10⁹ × 2 = 3 GB, không cần gradient, m hay v. Phần LoRA tốn 10⁷ × 16 = 0,16 GB. Tổng khoảng 3,2 GB, còn chỗ cho activation. Optimizer state tỉ lệ với số tham số được train, không phải số tham số của model.

### Câu 10. Llama 2 train 2.000 tỷ token với batch 4 triệu token, warmup 2.000 bước, cosine về 10% đỉnh, lr đỉnh 3 × 10⁻⁴ (bản 7B). Khoảng bao nhiêu bước? Warmup chiếm bao nhiêu phần trăm? Tính lr ở bước 999, giữa đoạn cosine và bước cuối.

**Đáp án mẫu.** Số bước ≈ 2 × 10¹² / 4 × 10⁶ = 500.000. Warmup chỉ chiếm 2.000/500.000 = 0,4%: ngắn nhưng đủ để v̂ của Adam có ước lượng ổn định trước khi bước lớn. Bước 999: 3 × 10⁻⁴ × 1.000/2.000 = 1,5 × 10⁻⁴. Giữa đoạn cosine (bước 251.000): trung bình đỉnh và đáy, (3 × 10⁻⁴ + 3 × 10⁻⁵)/2 = 1,65 × 10⁻⁴. Bước cuối: 3 × 10⁻⁵. Đây là đúng khung get\_lr của Lab, chỉ khác số bước.

### Câu 11. Train SGD lr = 0,1. Lớp A có std(θ) = 0,05, std(grad) = 2 × 10⁻⁴. Lớp B có std(θ) = 0,01, std(grad) = 10⁻³. Tính log10 tỉ lệ update/data từng lớp, đọc kết quả, rồi ước lượng tỉ lệ khi dùng AdamW lr 6 × 10⁻⁴ cho một lớp khởi tạo std 0,02.

**Đáp án mẫu.** Lớp A: 0,1 × 2 × 10⁻⁴ / 0,05 = 4 × 10⁻⁴, log10 ≈ −3,4, hơi chậm nhưng ổn. Lớp B: 0,1 × 10⁻³ / 0,01 = 10⁻², log10 = −2: mỗi bước đổi 1% trọng số, nhanh gấp 25 lần lớp A. Một lr chung không hợp cả hai; cần xem lại khởi tạo của B hoặc chuyển sang Adam. Với Adam, mỗi phần tử thường đi không quá cỡ η, nên tỉ lệ cỡ η/std(θ) = 6 × 10⁻⁴ / 0,02 = 0,03 ở đầu train (log10 ≈ −1,5). Con số này là giới hạn trên; gradient nhiễu làm m̂ nhỏ hơn √v̂ và tỉ lệ thật thấp hơn, còn warmup giữ nó nhỏ trong những bước đầu.

### Câu 12. Một bạn gửi cấu hình pretrain GPT nhỏ (V = 50.257, d = 768): mọi nn.Linear khởi tạo std 1; BatchNorm sau mỗi khối; torch.optim.Adam(lr=3e-4, betas=(0.9, 0.999), weight\_decay=0.1); lr không đổi, không warmup. Loss bước 0 là 74. Chỉ ra ít nhất năm chỗ cần sửa.

**Đáp án mẫu.** (1) Loss bước 0 phải gần ln 50.257 ≈ 10,82; 74 cho thấy logits quá lớn do std 1: dùng std 0,02 kiểu GPT-2 (gần 1/√768 ≈ 0,036) và thu nhỏ lớp ra. (2) BatchNorm phụ thuộc batch, hỏng khi sinh văn bản batch = 1: thay bằng LayerNorm hoặc RMSNorm pre-norm. (3) Adam với weight\_decay là L2, bị chia cho √v̂: dùng AdamW. (4) Thêm warmup vài nghìn bước rồi cosine về 10% đỉnh, thay vì lr cố định. (5) Đổi β₂ về 0,95 để chịu được gradient spike (Câu 8), và bật clip\_grad\_norm\_ 1,0. Đây đúng là những gì bài báo Llama 2 công bố, và bạn sẽ dùng lại trong Lab 5 ở tuần 10.

### Nguồn đọc thêm

- [Karpathy, Building makemore Part 3: Activations & Gradients, BatchNorm](https://www.youtube.com/watch?v=P6sfmUTpUmc): video chính của tuần; loss bước 0, bão hoà tanh, Kaiming, BatchNorm và bốn biểu đồ chẩn đoán (Câu 1–4, 11).
- [d2l.ai, mục 12.10 Adam](https://d2l.ai/chapter_optimization/adam.html): Adam viết từ đầu, sửa lệch và vai trò của ε (Câu 7, 8). Lưu ý d2l gọi m là v và v là s.
- [Kingma và Ba, Adam: A Method for Stochastic Optimization](https://arxiv.org/abs/1412.6980): bài báo gốc của Adam; Algorithm 1 là đúng công thức của bài giảng 2.
- [Loshchilov và Hutter, Decoupled Weight Decay Regularization](https://arxiv.org/abs/1711.05101): bài báo gốc của AdamW, vì sao L2 và weight decay khác nhau với Adam (Câu 12).
- [Ioffe và Szegedy, Batch Normalization](https://arxiv.org/abs/1502.03167): bài báo gốc của BatchNorm, gồm cả running stats cho lúc suy luận (Câu 4).
- [Ba, Kiros và Hinton, Layer Normalization](https://arxiv.org/abs/1607.06450): bài báo gốc của LayerNorm, so sánh trực tiếp với BatchNorm và lý do không phụ thuộc batch (Câu 4, 5).
