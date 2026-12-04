# Tuần 5 — Machine learning cơ bản

## Tổng quan tuần 5

Tuần này bạn train hai model đơn giản nhất: **hồi quy tuyến tính** và **logistic regression**. Hai model này nhỏ đến mức tính tay được. Nhưng vòng lặp train của chúng giống hệt vòng lặp train Claude, Gemini hay GPT: lấy dữ liệu → dự đoán → đo loss → tính gradient → cập nhật tham số → kiểm tra trên tập validation. Hiểu thấu vòng lặp này ở quy mô 2 tham số thì sau này nhìn model 70 tỉ tham số sẽ không còn thấy bí ẩn.

### Mục tiêu cụ thể (đo được)

Cuối tuần, bạn làm được những việc sau mà không cần nhìn tài liệu:

1. Viết từ đầu hồi quy tuyến tính bằng numpy, gradient **vector hoá** (không vòng for qua mẫu). Kết quả khớp nghiệm đóng `np.linalg.lstsq` đến 3 chữ số thập phân (kỳ vọng w ≈ 2,967; b ≈ 1,996 trên dữ liệu lab).
2. Vẽ 4 đường loss với 4 learning rate trên cùng một hình, chỉ ra đường phân kỳ và giải thích vì sao.
3. Viết logistic regression bằng numpy trên bộ breast cancer, chia train/val/test, đạt **≥ 90%** accuracy trên val (kỳ vọng khoảng 97%). Tập test chỉ chạy **một lần**.
4. Kiểm tra gradient bằng sai phân hữu hạn, sai lệch < 1e-6.
5. Tính tay accuracy, precision, recall, F1 từ một ma trận nhầm lẫn.
6. Trả lời được 3 câu hỏi cuối tuần: nhận ra overfitting từ hai đường loss; hậu quả của learning rate quá lớn/quá nhỏ; vì sao không chọn model bằng tập test.

### Kiến thức cần có

| Cần gì | Học ở đâu | Dùng tuần này vào việc gì |
| --- | --- | --- |
| numpy: broadcasting, `sum(axis=…)`, toán tử `@` | Tuần 1 | Viết loss và gradient không cần vòng for |
| Nhân ma trận, shape, chuyển vị | Tuần 2 | Gradient dạng `X.T @ err` có shape đúng bằng shape của `w` |
| Đạo hàm, chain rule, gradient descent trên f(w) = (w − 3)² | Tuần 3 | Dẫn đạo hàm của MSE và BCE theo w, b |
| Xác suất, log, cross-entropy | Tuần 4 | Binary cross-entropy là cross-entropy với 2 lớp |

Nếu còn lúng túng với chain rule, xem lại bài GD trên (w − 3)² của tuần 3 trước buổi 1. Tuần này chỉ là bài đó với nhiều tham số hơn.

### Bản đồ khái niệm

Khung **model – loss – optimizer – dữ liệu** là xương sống của cả lộ trình. Mỗi tuần sau chỉ thay một hoặc vài ô trong khung này.

| Khái niệm tuần 5 | Sẽ gặp lại ở đâu |
| --- | --- |
| Khung model – loss – optimizer – dữ liệu | Tuần 6 (MLP), tuần 7–10 (Transformer), tuần 11–15 (pretrain, fine-tune LLM) |
| MSE | Hồi quy, reward model dự đoán điểm số, loss của một số mô hình khuếch tán |
| Gradient descent vector hoá | Mọi optimizer: SGD, Adam, AdamW đều là biến thể |
| Batch / mini-batch / SGD | DataLoader của PyTorch (tuần 6); batch token khi train LLM |
| Learning rate, phân kỳ | Warmup và lịch learning rate khi train Transformer; loss bùng lên thành NaN |
| Chuẩn hoá đặc trưng | LayerNorm / RMSNorm trong mọi khối Transformer |
| Sigmoid, binary cross-entropy | Softmax + cross-entropy dự đoán token kế tiếp; cổng trong SwiGLU dùng sigmoid |
| Train / val / test | Đánh giá model trên benchmark; chống rò rỉ dữ liệu test (data contamination) |
| Overfitting, L2 (weight decay) | Weight decay trong AdamW; overfitting khi fine-tune LLM trên ít dữ liệu (tuần 13) |
| Precision / recall / F1 | Đánh giá bộ lọc an toàn, bộ phân loại nội dung, eval của các lab |

### Lịch 4 buổi

Nguồn chính là khoá 1 của [Machine Learning Specialization](https://www.coursera.org/specializations/machine-learning-introduction) (Andrew Ng): [Supervised Machine Learning: Regression and Classification](https://www.coursera.org/learn/machine-learning). Khoá có 3 tuần: Introduction to Machine Learning, Regression with multiple input variables, Classification.

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Hồi quy tuyến tính, MSE, gradient descent; Bài giảng 1 mục 1–5 | Khoá 1, tuần 1 (xem tốc độ 1,25× được) | `linreg.py`, `plots/loss.png`; w, b khớp nghiệm đóng | 3 |
| 2 | Nhiều biến, chuẩn hoá đặc trưng, chọn learning rate; Bài giảng 1 mục 6–7 | Khoá 1, tuần 2 | `lr_sweep.py`, `plots/lr_sweep.png`; chỉ ra lr phân kỳ | 3 |
| 3 | Logistic regression, overfitting, regularization; Bài giảng 2 | Khoá 1, tuần 3 | `logreg.py` đạt val ≥ 90%; gradient check | 3 |
| 4 | Thêm L2, so accuracy train và val; bài tập; tự kiểm tra | Ôn ghi chú + phần Bài tập, Câu hỏi tự kiểm tra | Bảng quét λ, `plots/logreg_curves.png`, README; commit `week05/` | 3 |

Gợi ý chia 3 giờ mỗi buổi: khoảng 1 giờ xem video, 45 phút đọc bài giảng tương ứng, 1 giờ 15 phút làm lab. Toàn bộ lab chạy trên CPU trong vài giây. Dùng PC hay MacBook đều được; tuần này không cần GPU.

**Lưu ý ký hiệu.** Coursera viết hàm chi phí là J = (1/2m) Σ (ŷ − y)², có thêm hệ số 1/2 để đạo hàm gọn. Bài giảng này dùng MSE = (1/m) Σ (ŷ − y)², đúng như `torch.nn.MSELoss`. Hai cách chỉ khác nhau một hằng số 2 trong gradient. Nó tương đương nhân đôi learning rate, nên điểm hội tụ không đổi.

## Bài giảng 1 — Hồi quy tuyến tính và gradient descent

### 1. Khung model – loss – optimizer – dữ liệu

**Vì sao cần.** Mọi bài toán học máy có giám sát đều tách được thành 4 ô. Nắm khung này thì đọc code train bất kỳ model nào, kể cả LLM, bạn biết ngay mỗi dòng thuộc ô nào.

**Trực giác.** Hình dung bạn tập ném phi tiêu. *Model* là cách bạn ném, phụ thuộc vài "núm chỉnh" (góc tay, lực). *Loss* là khoảng cách từ phi tiêu đến hồng tâm. *Optimizer* là quy tắc chỉnh núm sau mỗi lần ném. *Dữ liệu* là các lượt ném bạn được tập.

| Ô | Câu hỏi nó trả lời | Tuần 5 | LLM (tuần 11–15) |
| --- | --- | --- | --- |
| Dữ liệu | Học từ ví dụ nào? | 100 cặp (x, y) tự sinh; 569 ca breast cancer | Hàng nghìn tỉ token văn bản |
| Model | Dự đoán thế nào từ tham số? | ŷ = wx + b | Transformer, hàng tỉ tham số |
| Loss | Dự đoán sai bao nhiêu? | MSE; binary cross-entropy | Cross-entropy cho token kế tiếp |
| Optimizer | Chỉnh tham số thế nào? | Gradient descent | AdamW (biến thể của gradient descent) |

```mermaid
flowchart LR
    D["Dữ liệu: batch x, y"] --> M["Model: y_hat = w*x + b"]
    M --> L["Loss: so y_hat với y"]
    L --> G["Gradient: dL/dw, dL/db"]
    G --> O["Optimizer: w = w - lr*grad"]
    O --> M
    M --> V["Đánh giá trên tập validation"]
```

**Liên hệ LLM.** Khi đọc script pretrain của một LLM mã nguồn mở, bạn sẽ thấy đúng 4 ô này: một DataLoader, một class model, một hàm `cross_entropy`, một `optimizer.step()`. Phần còn lại chủ yếu là kỹ thuật làm 4 ô này chạy nhanh và ổn định trên nhiều GPU.

### 2. Model: hồi quy tuyến tính

**Vì sao cần.** Đây là model có tham số đơn giản nhất: dự đoán một số thực bằng tổ hợp tuyến tính của đầu vào. Mỗi lớp `nn.Linear` trong mạng nơ-ron, kể cả trong Transformer, chính là hồi quy tuyến tính nhiều đầu ra.

**Trực giác.** Giá taxi = giá mở cửa + đơn giá × số km. "Đơn giá" là trọng số w, "giá mở cửa" là hệ số tự do b. Train model là đoán ngược w và b từ nhiều hoá đơn.

**Ví dụ số.** Với w = 3, b = 2: x = 1 cho ŷ = 3 × 1 + 2 = 5; x = 2 cho ŷ = 8; x = 3 cho ŷ = 11. Với nhiều đặc trưng, ví dụ x = (100 m², 3 phòng) và w = (0,03; 0,2), b = 0,5: ŷ = 0,03 × 100 + 0,2 × 3 + 0,5 = 4,1 (tỉ đồng).

**Công thức.** Một mẫu có n đặc trưng, và cả batch m mẫu viết dạng ma trận:

```latex
\hat{y} = w_1 x_1 + w_2 x_2 + \dots + w_n x_n + b = \mathbf{w}^\top \mathbf{x} + b
\qquad
\hat{\mathbf{y}} = X\mathbf{w} + b, \quad X \in \mathbb{R}^{m \times n},\ \mathbf{w} \in \mathbb{R}^{n},\ \hat{\mathbf{y}} \in \mathbb{R}^{m}
```

Trong numpy: `y_hat = X @ w + b`. Shape (m, n) @ (n,) cho (m,); số `b` được broadcasting cộng vào mọi phần tử.

**Liên hệ LLM.** Ở lớp cuối của một LLM, vector ẩn của mỗi vị trí được nhân với một ma trận cỡ (d, V), V là số token trong từ vựng. Đó là V bài hồi quy tuyến tính chạy song song, cho ra V con số gọi là logit.

### 3. Loss: Mean Squared Error (MSE)

**Vì sao cần.** Optimizer cần một con số duy nhất nói model đang tệ đến đâu. Số đó phải trơn (đạo hàm được) để biết nên chỉnh tham số theo hướng nào.

**Trực giác.** Bình phương sai số có hai tác dụng. Sai âm và sai dương không triệt tiêu nhau. Sai lớn bị phạt nặng hơn hẳn: sai 4 đơn vị tốn gấp 16 lần sai 1 đơn vị.

**Ví dụ số tính tay.** Dữ liệu 3 điểm nằm đúng trên y = 3x + 2: (1, 5), (2, 8), (3, 11). Model khởi tạo w = 0, b = 0.

1. Dự đoán: ŷ = (0, 0, 0).
2. Sai số ŷ − y = (−5, −8, −11).
3. Bình phương: (25, 64, 121), tổng 210.
4. MSE = 210 / 3 = **70**.

**Công thức.**

```latex
J(\mathbf{w}, b) = \frac{1}{m} \sum_{i=1}^{m} \left(\hat{y}_i - y_i\right)^2 = \frac{1}{m} \lVert X\mathbf{w} + b - \mathbf{y} \rVert^2
```

**Liên hệ LLM.** LLM không dùng MSE để đoán token, vì đó là bài phân loại (Bài giảng 2 giải thích vì sao). MSE vẫn xuất hiện khi đầu ra là số thực, ví dụ value head trong một số thuật toán học tăng cường như PPO.

### 4. Đạo hàm MSE theo w và b, dẫn từng bước

**Vì sao cần.** Gradient cho biết tăng w một chút thì loss tăng hay giảm, và nhanh cỡ nào. PyTorch tính hộ bằng autograd (tuần 3). Nhưng tự dẫn một lần giúp bạn đọc và gỡ lỗi gradient về sau.

**Trực giác.** Xem J như một cái bát trên mặt phẳng (w, b). Gradient là mũi tên chỉ hướng dốc lên nhanh nhất. Đi ngược mũi tên là xuống đáy bát.

**Dẫn từng bước.** Xét một mẫu, đặt e = wx + b − y, nên loss của mẫu là e².

1. Chain rule: ∂(e²)/∂w = 2e × ∂e/∂w.
2. Vì e = wx + b − y nên ∂e/∂w = x và ∂e/∂b = 1.
3. Suy ra ∂(e²)/∂w = 2e × x và ∂(e²)/∂b = 2e.
4. Loss là trung bình của m mẫu, đạo hàm của trung bình bằng trung bình các đạo hàm.

```latex
\frac{\partial J}{\partial w} = \frac{2}{m} \sum_{i=1}^{m} (\hat{y}_i - y_i)\, x_i
\qquad
\frac{\partial J}{\partial b} = \frac{2}{m} \sum_{i=1}^{m} (\hat{y}_i - y_i)
```

Với n đặc trưng, mỗi w\_j có công thức giống hệt, chỉ thay x\_i bằng x\_ij. Gom n công thức lại thành một phép nhân ma trận:

```latex
\nabla_{\mathbf{w}} J = \frac{2}{m} X^\top (\hat{\mathbf{y}} - \mathbf{y}) \in \mathbb{R}^{n}
\qquad
\frac{\partial J}{\partial b} = \frac{2}{m} \sum_{i} (\hat{y}_i - y_i)
```

Kiểm tra shape: Xᵀ có shape (n, m), vector sai số có shape (m,), tích có shape (n,) — đúng bằng shape của w. **Quy tắc vàng:** gradient của một tham số luôn có cùng shape với tham số đó.

**Ví dụ số tính tay** (tiếp ví dụ mục 3, sai số (−5, −8, −11), x = (1, 2, 3)):

1. Σ eᵢxᵢ = −5 × 1 + (−8) × 2 + (−11) × 3 = −5 − 16 − 33 = −54.
2. ∂J/∂w = (2/3) × (−54) = **−36**.
3. Σ eᵢ = −24, nên ∂J/∂b = (2/3) × (−24) = **−16**.

Cả hai đạo hàm âm: tăng w hay b đều làm loss giảm. Hợp lý, vì model đang dự đoán thấp hơn thực tế.

**Liên hệ LLM.** `loss.backward()` trong PyTorch tự động làm đúng chuỗi bước 1–4 cho mọi tham số. Với LLM, "mọi tham số" là hàng tỉ số, nhưng mỗi số vẫn có một gradient cùng shape với nó. Vì vậy bộ nhớ cho gradient luôn bằng bộ nhớ cho tham số.

### 5. Gradient descent dạng vector hoá

**Vì sao cần.** Có gradient rồi, cần quy tắc cập nhật. Gradient descent là quy tắc đơn giản nhất và là gốc của mọi optimizer hiện đại.

**Trực giác.** Đứng trên sườn đồi trong sương mù, bạn chỉ cảm nhận được độ dốc dưới chân. Mỗi bước, bạn bước về phía dốc xuống một đoạn tỉ lệ với độ dốc. Learning rate là độ dài sải chân.

**Công thức.**

```latex
\mathbf{w} \leftarrow \mathbf{w} - \alpha \, \nabla_{\mathbf{w}} J, \qquad b \leftarrow b - \alpha \, \frac{\partial J}{\partial b}
```

Trong đó α (alpha) là learning rate. Cả w và b phải cập nhật **cùng lúc** từ gradient tính ở cùng một điểm.

**Ví dụ số tính tay** (α = 0,05, tiếp từ gradient (−36, −16)):

1. w mới = 0 − 0,05 × (−36) = 1,8.
2. b mới = 0 − 0,05 × (−16) = 0,8.
3. Dự đoán mới: 1,8 × (1, 2, 3) + 0,8 = (2,6; 4,4; 6,2).
4. Sai số mới: (−2,4; −3,6; −4,8). MSE = (5,76 + 12,96 + 23,04) / 3 = **13,92**.

Loss giảm từ 70 xuống 13,92 sau một bước. Code dưới đây in lại đúng các con số này:

```python
import numpy as np

# 3 điểm dữ liệu nằm đúng trên đường y = 3x + 2
x = np.array([1.0, 2.0, 3.0])
y = np.array([5.0, 8.0, 11.0])
w, b, lr = 0.0, 0.0, 0.05
m = len(x)

for step in range(3):
    y_hat = w * x + b                 # dự đoán
    err = y_hat - y                   # sai số từng điểm
    loss = np.mean(err ** 2)          # MSE
    dw = 2 / m * np.sum(err * x)      # dJ/dw
    db = 2 / m * np.sum(err)          # dJ/db
    print(f"bước {step}: w={w:.4f} b={b:.4f} loss={loss:.4f} dw={dw:.4f} db={db:.4f}")
    w -= lr * dw
    b -= lr * db
```

Kết quả (đã chạy thật):

```bash
bước 0: w=0.0000 b=0.0000 loss=70.0000 dw=-36.0000 db=-16.0000
bước 1: w=1.8000 b=0.8000 loss=13.9200 dw=-16.0000 db=-7.2000
bước 2: w=2.6000 b=1.1600 loss=2.7963 dw=-7.0933 db=-3.2800
```

**Bản vector hoá trên dữ liệu có nhiễu.** Đây là khung của bài lab buổi 1. Toàn bộ batch được xử lý bằng một phép `@`, không có vòng for qua mẫu. Cuối cùng so với nghiệm đóng `lstsq` để biết code đúng.

```python
import numpy as np

rng = np.random.default_rng(0)
m = 100
x = rng.uniform(0, 2, size=m)               # 100 giá trị x trong [0, 2]
y = 3 * x + 2 + rng.normal(0, 0.5, size=m)  # y = 3x + 2 + nhiễu

X = np.column_stack([x])     # ma trận đặc trưng shape (m, 1)
w = np.zeros(1)              # vector trọng số shape (1,)
b = 0.0
lr = 0.1

for step in range(501):
    y_hat = X @ w + b                    # (m,)
    err = y_hat - y                      # (m,)
    loss = np.mean(err ** 2)
    grad_w = 2 / m * X.T @ err           # (1,) — vector hoá, không vòng for
    grad_b = 2 / m * err.sum()
    if step % 100 == 0:
        print(f"step {step:3d}  loss={loss:.4f}  w={w[0]:.4f}  b={b:.4f}")
    w -= lr * grad_w                     # bước gradient descent
    b -= lr * grad_b

# so với nghiệm đóng (least squares) để kiểm tra
A = np.column_stack([x, np.ones(m)])
print("nghiệm đóng:", np.linalg.lstsq(A, y, rcond=None)[0].round(4))
```

Kết quả (đã chạy thật, numpy 2.x):

```bash
step   0  loss=31.0350  w=0.0000  b=0.0000
step 100  loss=0.2350  w=2.9607  b=2.0048
step 200  loss=0.2350  w=2.9670  b=1.9967
step 300  loss=0.2350  w=2.9673  b=1.9963
step 400  loss=0.2350  w=2.9673  b=1.9963
step 500  loss=0.2350  w=2.9673  b=1.9963
nghiệm đóng: [2.9673 1.9963]
```

Loss không về 0 mà dừng ở khoảng 0,235. Đó là mức nhiễu: nhiễu có độ lệch chuẩn 0,5 nên phương sai khoảng 0,25. Không model nào đoán được nhiễu ngẫu nhiên. w = 2,967 và b = 1,996 lệch nhẹ khỏi 3 và 2 cũng vì nhiễu.

**Liên hệ LLM.** `optimizer.step()` của SGD trong PyTorch làm đúng phép `w -= lr * grad` cho từng tensor tham số. AdamW của LLM thêm hai thứ: trung bình trượt của gradient và learning rate riêng cho từng tham số. Bạn sẽ gặp lại ở tuần 6.

### 6. Batch, mini-batch và SGD

**Vì sao cần.** Công thức gradient lấy trung bình trên **toàn bộ** m mẫu. Với 100 mẫu thì dễ. Với hàng nghìn tỉ token, tính hết rồi mới đi một bước là bất khả.

**Trực giác.** Muốn biết khẩu vị nồi canh, bạn không uống cả nồi, chỉ nếm một muỗng. Muỗng càng to thì ước lượng càng chính xác, nhưng mỗi lần nếm tốn công hơn.

| Cách | Số mẫu mỗi bước | Ưu | Nhược |
| --- | --- | --- | --- |
| Batch (full-batch) GD | Tất cả m | Gradient chính xác, đường loss mượt | Mỗi bước rất đắt; không vừa bộ nhớ khi dữ liệu lớn |
| Mini-batch GD | B (ví dụ 16–4096) | Cân bằng; tận dụng GPU tốt | Gradient có nhiễu, loss dao động |
| SGD thuần | 1 | Nhiều bước cập nhật nhất | Nhiễu lớn; không dùng được sức song song của GPU |

Một **epoch** là một lượt đi qua hết dữ liệu. Với m = 100 và B = 16, mỗi epoch có 7 bước (6 batch đủ 16 mẫu, batch cuối 4 mẫu). Trong thực tế, người ta gọi chung mini-batch GD là "SGD".

**Ví dụ số.** Cùng 50 epoch trên 100 mẫu: batch GD chỉ đi 50 bước; mini-batch 16 đi 50 × 7 = 350 bước; SGD đi 50 × 100 = 5.000 bước. Cùng chi phí tính toán, số lần cập nhật khác nhau tới 100 lần.

```python
import numpy as np

rng = np.random.default_rng(0)
m = 100
x = rng.uniform(0, 2, size=m)
y = 3 * x + 2 + rng.normal(0, 0.5, size=m)
X = x[:, None]

def train(batch_size, epochs=50, lr=0.05, seed=1):
    r = np.random.default_rng(seed)
    w, b, updates = np.zeros(1), 0.0, 0
    for epoch in range(epochs):
        idx = r.permutation(m)                    # xáo trộn mỗi epoch
        for start in range(0, m, batch_size):
            j = idx[start:start + batch_size]     # chỉ số của mini-batch
            err = X[j] @ w + b - y[j]
            w -= lr * 2 / len(j) * X[j].T @ err
            b -= lr * 2 / len(j) * err.sum()
            updates += 1
    full_loss = np.mean((X @ w + b - y) ** 2)     # loss trên toàn bộ dữ liệu
    return w[0], b, full_loss, updates

for bs, name in [(100, "batch"), (16, "mini-batch 16"), (1, "SGD")]:
    w, b, L, u = train(bs)
    print(f"{name:14s} updates={u:5d}  w={w:.3f}  b={b:.3f}  loss={L:.4f}")
```

Kết quả (đã chạy thật):

```bash
batch          updates=   50  w=2.900  b=2.083  loss=0.2368
mini-batch 16  updates=  350  w=2.987  b=1.955  loss=0.2356
SGD            updates= 5000  w=3.021  b=1.910  loss=0.2368
```

Đọc kết quả: batch GD chưa hội tụ hẳn vì mới đi 50 bước. SGD đi nhiều bước nhất nhưng dao động quanh đáy, nên w, b lệch khỏi nghiệm tối ưu (2,967; 1,996). Mini-batch cho loss thấp nhất.

**Liên hệ LLM.** Train LLM luôn dùng mini-batch, đo bằng số token. Ví dụ bài báo GPT-3 (2020) công bố batch 3,2 triệu token cho model 175B. Các lab hiện nay không công bố batch size của Claude, Gemini hay GPT-5.x. Tuần 6 bạn sẽ dùng `DataLoader(batch_size=…, shuffle=True)`, đúng vòng `permutation` + cắt lát ở trên.

### 7. Learning rate: quá nhỏ, vừa, quá lớn

**Vì sao cần.** Learning rate là siêu tham số quan trọng nhất khi train. Chọn sai thì hoặc chờ mãi không hội tụ, hoặc loss nổ thành `inf`/`nan`.

**Trực giác.** Xuống một thung lũng hẹp. Sải chân quá ngắn thì đi cả ngày. Sải chân quá dài thì nhảy qua đáy sang sườn bên kia, lần sau còn cao hơn lần trước.

**Ví dụ số tính tay.** Lấy loss J(w) = (w − 3)² như tuần 3, đạo hàm 2(w − 3). Quy tắc cập nhật viết lại theo khoảng cách đến đáy d = w − 3:

1. d mới = d − α × 2d = (1 − 2α) × d.
2. α = 0,01: hệ số 0,98. Sau mỗi bước chỉ gần đáy thêm 2% — rất chậm.
3. α = 0,4: hệ số 0,2. Khoảng cách giảm 5 lần mỗi bước — nhanh.
4. α = 1,1: hệ số −1,2. Bắt đầu từ d = 1, dãy d là 1 → −1,2 → 1,44 → −1,73… — **phân kỳ**, đổi dấu và lớn dần.

Ngưỡng phân kỳ là khi |1 − 2α| > 1, tức α > 1. Tổng quát, loss càng "cong" (thung lũng càng hẹp) thì ngưỡng α càng thấp. Ngưỡng chính xác là 2 chia cho độ cong lớn nhất của loss. Với dữ liệu lab (100 điểm, x trong \[0, 2\]), tính ra ngưỡng khoảng 0,41: α = 0,5 sẽ phân kỳ, α = 0,1 hội tụ nhanh.

**Dấu hiệu trên đường loss.**

| Learning rate | Đường loss trông thế nào |
| --- | --- |
| Quá nhỏ | Giảm đều nhưng rất chậm, hết số bước vẫn cao |
| Vừa | Giảm nhanh rồi nằm ngang ở mức nhiễu |
| Hơi lớn | Giảm nhưng răng cưa, dao động |
| Quá lớn | Tăng theo cấp số nhân, ra `inf` rồi `nan` |

**Cách chọn thực tế** (Coursera khoá 1 tuần 2 cũng gợi ý): thử theo bước nhân khoảng 3 lần, ví dụ 0,001 → 0,003 → 0,01 → 0,03 → 0,1… Chạy vài chục bước với mỗi giá trị. Chọn giá trị lớn nhất mà loss vẫn giảm đều.

**Liên hệ LLM.** Train Transformer thường dùng *warmup*: tăng dần learning rate từ gần 0 trong vài trăm đến vài nghìn bước đầu, rồi giảm dần (ví dụ theo hình cosin). Đầu quá trình train, loss rất "cong", nên learning rate lớn dễ làm phân kỳ như ví dụ α = 1,1 ở trên. Hiện tượng "loss spike" khi pretrain LLM là phiên bản quy mô lớn của điều này.

### 8. Nhiều biến và chuẩn hoá đặc trưng

**Vì sao cần.** Khi các đặc trưng có thang đo rất khác nhau, một learning rate chung không hợp cho tất cả. Đặc trưng thang lớn ép α phải rất nhỏ, khiến đặc trưng thang nhỏ học cực chậm.

**Trực giác.** Dự đoán giá nhà từ diện tích (30–150 m²) và số phòng (1–5). Loss nhìn từ trên xuống là một thung lũng dài và hẹp như ống cống. Theo hướng diện tích, thung lũng dốc đứng; theo hướng số phòng, nó gần như phẳng. Chuẩn hoá biến thung lũng thành cái bát tròn, đi thẳng xuống đáy được.

**Ví dụ số tính tay 1 — gradient lệch thang.** Một căn nhà x = (100 m², 3 phòng), sai số dự đoán e = −2. Với m = 1, gradient theo từng trọng số là 2 × e × xⱼ:

1. Theo w\_diện\_tích: 2 × (−2) × 100 = −400.
2. Theo w\_số\_phòng: 2 × (−2) × 3 = −12.
3. Với cùng α, w\_diện\_tích nhảy mạnh gấp 33 lần. Muốn nó không nhảy quá đáy thì α phải nhỏ, và w\_số\_phòng gần như đứng yên.

**Ví dụ số tính tay 2 — z-score.** Diện tích của 3 căn: 50, 100, 150.

1. Trung bình μ = 100.
2. Độ lệch chuẩn σ = √((50² + 0² + 50²) / 3) = √1666,7 ≈ 40,82.
3. z = (x − μ) / σ = (−1,22; 0; 1,22).

Sau chuẩn hoá, mọi đặc trưng có trung bình 0 và độ lệch chuẩn 1, bất kể đơn vị gốc.

**Công thức.**

```latex
z_{ij} = \frac{x_{ij} - \mu_j}{\sigma_j}, \qquad \mu_j = \frac{1}{m}\sum_{i} x_{ij}, \qquad \sigma_j = \sqrt{\frac{1}{m}\sum_{i} (x_{ij} - \mu_j)^2}
```

μ và σ **chỉ tính trên tập train**, rồi áp dụng y nguyên cho val và test. Tính trên cả bộ dữ liệu là để rò rỉ thông tin từ val/test vào train.

**Code: cùng dữ liệu, có và không có chuẩn hoá.**

```python
import numpy as np
np.seterr(all="ignore")   # tắt cảnh báo tràn số khi phân kỳ

rng = np.random.default_rng(0)
m = 200
area = rng.uniform(30, 150, size=m)          # diện tích m²: thang 30–150
rooms = rng.integers(1, 6, size=m)           # số phòng: thang 1–5
X = np.column_stack([area, rooms]).astype(float)
y = 0.03 * area + 0.2 * rooms + 0.5 + rng.normal(0, 0.2, size=m)  # giá (tỉ đồng)

def gd(X, y, lr, steps=5000):
    w, b = np.zeros(X.shape[1]), 0.0
    for t in range(steps):
        err = X @ w + b - y
        w -= lr * 2 / len(y) * X.T @ err
        b -= lr * 2 / len(y) * err.sum()
    return np.mean((X @ w + b - y) ** 2)

# nghiệm tối ưu để so
A = np.column_stack([X, np.ones(m)])
best = np.mean((A @ np.linalg.lstsq(A, y, rcond=None)[0] - y) ** 2)
print(f"loss tối ưu       : {best:.4f}")

# 1) Không chuẩn hoá: lr phải rất nhỏ vì thang 'area' lớn
for lr in [1e-4, 5e-5]:
    print(f"thô,  lr={lr:<6}  : loss sau 5000 bước = {gd(X, y, lr):.4g}")

# 2) Chuẩn hoá z-score: trừ trung bình, chia độ lệch chuẩn (tính trên train)
mu, sigma = X.mean(axis=0), X.std(axis=0)
Xn = (X - mu) / sigma
print("mu =", mu.round(2), " sigma =", sigma.round(2))
print(f"chuẩn hoá, lr=0.1 : loss sau 100 bước  = {gd(Xn, y, 0.1, steps=100):.4f}")
```

Kết quả (đã chạy thật):

```bash
loss tối ưu       : 0.0394
thô,  lr=0.0001  : loss sau 5000 bước = 4.06e+250
thô,  lr=5e-05   : loss sau 5000 bước = 0.07278
mu = [94.76  3.02]  sigma = [36.16  1.43]
chuẩn hoá, lr=0.1 : loss sau 100 bước  = 0.0394
```

Đọc kết quả: dữ liệu thô chỉ chịu được α dưới khoảng 1e-4; α = 1e-4 đã phân kỳ. Với α = 5e-5, sau 5.000 bước loss vẫn gấp đôi mức tối ưu. Dữ liệu chuẩn hoá dùng được α = 0,1 và đạt tối ưu chỉ sau 100 bước, nhanh hơn hơn 50 lần.

**Liên hệ LLM.** Mỗi khối Transformer có lớp chuẩn hoá: LayerNorm (GPT-2) hoặc RMSNorm (Llama và nhiều model mở hiện nay). Chúng làm đúng tinh thần z-score, nhưng trên vector ẩn bên trong mạng, để gradient ở các lớp có thang đo ổn định. Bạn sẽ tự cài RMSNorm ở chặng Transformer.

### Hiểu lầm thường gặp

- **"Loss về 0 mới là train tốt."** Sai. Dữ liệu có nhiễu thì loss tốt nhất bằng mức nhiễu (0,235 trong ví dụ). Loss train về 0 trên dữ liệu nhiễu thường là dấu hiệu overfitting (Bài giảng 2).
- **"Cập nhật w xong rồi mới tính gradient cho b."** Sai. Phải tính cả hai gradient tại cùng một điểm (w, b) cũ, rồi mới cập nhật cả hai.
- **"Learning rate càng lớn càng nhanh."** Chỉ đúng đến ngưỡng. Vượt ngưỡng (khoảng 0,41 trong lab), loss tăng theo cấp số nhân thay vì giảm.
- **"Chuẩn hoá bằng μ, σ của toàn bộ dữ liệu."** Sai. Chỉ dùng thống kê của tập train, và lưu lại μ, σ để áp dụng cho dữ liệu mới lúc dự đoán.

## Bài giảng 2 — Logistic regression, overfitting và đánh giá model

### 1. Phân loại nhị phân

**Vì sao cần.** Rất nhiều câu hỏi có đáp án có/không: khối u ác tính không, email có phải spam không, câu trả lời có vi phạm chính sách không. Model cần xuất ra một **xác suất** trong \[0, 1\], không phải một số thực bất kỳ.

**Trực giác.** Hồi quy tuyến tính cho ra số từ −∞ đến +∞. Nếu dùng thẳng, model có thể nói "xác suất ác tính là 1,7" hay "−0,3". Ta giữ phần tuyến tính z = wᵀx + b, rồi "ép" z vào khoảng (0, 1) bằng một hàm hình chữ S.

**Ví dụ số: một khối u quá to làm hỏng đường thẳng.** Sáu khối u cỡ 1–6 cm. Ba khối nhỏ lành tính (y = 0), ba khối lớn ác tính (y = 1). Khớp một đường thẳng bằng MSE, rồi đoán "ác tính" khi f ≥ 0,5. Ngưỡng rơi đúng giữa, tại x = 3,5. Giờ thêm một khối u 20 cm, hiển nhiên ác tính. Đường thẳng bị kéo thoải xuống, ngưỡng dời sang x = 4,31. Khối u 4 cm bị đoán thành lành tính. Một ca quá rõ ràng lại làm model tệ hơn. Đường thẳng đầu còn cho f(20) = 4,74, không thể là xác suất.

```python
import numpy as np

def fit_line(x, y):
    A = np.column_stack([x, np.ones(len(x))])
    return np.linalg.lstsq(A, y, rcond=None)[0]     # w, b của đường thẳng tốt nhất

x = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])        # kích thước khối u (cm)
y = np.array([0, 0, 0, 1, 1, 1], dtype=float)       # 0 = lành, 1 = ác

for name, xs, ys in [("6 khối u", x, y),
                     ("thêm khối u 20 cm", np.append(x, 20.0), np.append(y, 1.0))]:
    w, b = fit_line(xs, ys)
    cut = (0.5 - b) / w                               # f = 0,5 tại x = cut
    pred = (w * x + b >= 0.5).astype(int)             # đoán lại 6 khối u ban đầu
    print(f"{name:18s} w={w:.4f} b={b:+.4f}  ngưỡng x={cut:.2f}  "
          f"f(20)={w*20+b:.2f}  đoán 6 khối u: {pred}")
```

Kết quả (đã chạy thật):

```bash
6 khối u           w=0.2571 b=-0.4000  ngưỡng x=3.50  f(20)=4.74  đoán 6 khối u: [0 0 0 1 1 1]
thêm khối u 20 cm  w=0.0461 b=+0.3013  ngưỡng x=4.31  f(20)=1.22  đoán 6 khối u: [0 0 0 0 1 1]
```

Với logistic regression, khối u 20 cm có p gần 1. Khi đó p − y gần 0, nên nó gần như không kéo biên quyết định (mục 4 giải thích gradient p − y).

**Ví dụ.** Giả sử model chẩn đoán dựa vào bán kính khối u đã chuẩn hoá: z = 2 × bán\_kính − 1. Khối u có bán\_kính = 1,5 cho z = 2. Khối u có bán\_kính = 0 cho z = −1. Ta cần biến hai số này thành xác suất.

**Liên hệ LLM.** Các bộ phân loại an toàn (safety classifier) lọc đầu vào/đầu ra của chatbot thường là bài phân loại nhị phân hoặc nhiều nhãn. Reward model trong RLHF cũng được train bằng một loss dạng logistic trên cặp câu trả lời "tốt hơn / kém hơn" (tuần 14).

### 2. Hàm sigmoid

**Vì sao cần.** Sigmoid biến mọi số thực z thành một số trong (0, 1), trơn và đơn điệu. z càng lớn thì xác suất càng gần 1.

**Trực giác.** Sigmoid giống một công tắc dịu. Quanh z = 0 nó rất nhạy. Xa 0 nó gần như bão hoà: z = 10 hay z = 20 đều cho gần 1.

**Ví dụ số tính tay.** σ(z) = 1 / (1 + e⁻ᶻ).

1. z = 0: σ = 1 / (1 + 1) = **0,5**.
2. z = 2: e⁻² ≈ 0,1353, σ = 1 / 1,1353 ≈ **0,881**.
3. z = −1: e¹ ≈ 2,718, σ = 1 / 3,718 ≈ **0,269**.

Ngưỡng mặc định: p ≥ 0,5 (tức z ≥ 0) thì đoán lớp 1. Vậy khối u z = 2 bị đoán ác tính với xác suất 88%.

**Biên quyết định.** Vì p ≥ 0,5 khi và chỉ khi z ≥ 0, ranh giới giữa hai lớp là tập các điểm có z = wᵀx + b = 0. Tập đó gọi là biên quyết định (decision boundary).

**Ví dụ số.** Hai đặc trưng, w = (1, 1), b = −3. Biên là đường thẳng x₁ + x₂ = 3. Điểm (1, 1) có z = −1, p ≈ 0,269, nên đoán lớp 0. Điểm (2, 2) có z = 1, p ≈ 0,731, nên đoán lớp 1. Mọi điểm trên cùng một đường x₁ + x₂ = hằng số đều có cùng p. Với n đặc trưng, biên là một siêu phẳng. Vì vậy logistic regression là bộ phân loại tuyến tính: nó không tách được hai lớp nếu ranh giới thật là đường cong, trừ khi ta tự thêm đặc trưng như x₁².

**Công thức.**

```latex
\sigma(z) = \frac{1}{1 + e^{-z}}, \qquad p = \sigma(\mathbf{w}^\top \mathbf{x} + b), \qquad \sigma'(z) = \sigma(z)\,\bigl(1 - \sigma(z)\bigr)
```

Tính chất σ'(z) = σ(1 − σ) sẽ dùng ngay ở mục 4. Kiểm tra tại z = 0: σ' = 0,5 × 0,5 = 0,25, đây là độ dốc lớn nhất.

**Liên hệ LLM.** Softmax của tuần 4 là sigmoid tổng quát hoá cho nhiều lớp: với 2 lớp, softmax của (z, 0) chính là σ(z). Sigmoid cũng nằm trong hàm kích hoạt SiLU (x × σ(x)) của khối SwiGLU, dùng trong Llama và nhiều LLM mở.

### 3. Binary cross-entropy, và vì sao không dùng MSE

**Vì sao cần.** Cần một loss phạt thật nặng khi model **tự tin mà sai**, và vẫn cho gradient lớn trong tình huống đó để model sửa nhanh.

**Trực giác.** BCE là cross-entropy của tuần 4 với 2 lớp: loss = −log(xác suất model gán cho đáp án đúng). Gán 0,9 cho đáp án đúng thì loss nhỏ. Gán 0,01 thì loss lớn, và tiến tới vô cùng khi xác suất tiến về 0.

**Công thức.**

```latex
\mathcal{L}(p, y) = -\bigl[\, y \log p + (1 - y) \log (1 - p) \,\bigr], \qquad J = \frac{1}{m} \sum_{i=1}^{m} \mathcal{L}(p_i, y_i)
```

Với y = 1 chỉ còn −log p; với y = 0 chỉ còn −log(1 − p).

**Ví dụ số tính tay** (nhãn đúng y = 1):

1. p = 0,9: BCE = −ln 0,9 ≈ 0,105. MSE = (1 − 0,9)² = 0,01.
2. p = 0,1: BCE = −ln 0,1 ≈ 2,303. MSE = 0,81.
3. p = 0,01: BCE = −ln 0,01 ≈ 4,605. MSE = 0,98.

MSE bị chặn trên bởi 1, dù model sai thảm hại đến đâu. BCE thì không.

**Lý do quan trọng hơn: gradient.** Đạo hàm theo z (logit) của hai loss là:

- BCE: dL/dz = p − y (chứng minh ở mục 4).
- MSE (p − y)²: dL/dz = 2(p − y) × p(1 − p), theo chain rule qua sigmoid.

Với p = 0,01, y = 1: BCE cho gradient −0,99, gần tối đa. MSE cho 2 × (−0,99) × 0,01 × 0,99 ≈ −0,0196, gần bằng 0. Nghĩa là với MSE, model càng sai tự tin thì càng học chậm, vì sigmoid đã bão hoà. Ngoài ra MSE kết hợp sigmoid là hàm không lồi theo w, còn BCE thì lồi, nên gradient descent không bị kẹt ở cực tiểu cục bộ.

```python
import numpy as np

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def bce(p, y, eps=1e-12):
    p = np.clip(p, eps, 1 - eps)             # tránh log(0)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))

for z in [-1.0, 0.0, 2.0]:
    print(f"sigmoid({z:+.0f}) = {sigmoid(z):.4f}")

# Nhãn đúng y = 1, model dự đoán p khác nhau
print(" p      BCE     MSE   dBCE/dz  dMSE/dz")
for p in [0.9, 0.5, 0.1, 0.01]:
    y = 1.0
    g_bce = p - y                       # đạo hàm BCE theo z (logit)
    g_mse = 2 * (p - y) * p * (1 - p)   # đạo hàm (p - y)^2 theo z
    print(f"{p:<5} {bce(p, y):6.3f}  {(p - y)**2:6.3f}  {g_bce:7.3f}  {g_mse:7.4f}")
```

Kết quả (đã chạy thật):

```bash
sigmoid(-1) = 0.2689
sigmoid(+0) = 0.5000
sigmoid(+2) = 0.8808
 p      BCE     MSE   dBCE/dz  dMSE/dz
0.9    0.105   0.010   -0.100  -0.0180
0.5    0.693   0.250   -0.500  -0.2500
0.1    2.303   0.810   -0.900  -0.1620
0.01   4.605   0.980   -0.990  -0.0196
```

Nhìn cột cuối: gradient MSE khi sai nặng nhất (p = 0,01) chỉ ngang khi gần đúng (p = 0,9: −0,0196 so với −0,0180) và nhỏ hơn khoảng 8 lần so với p = 0,1. Đó là lý do không dùng MSE cho phân loại.

**Liên hệ LLM.** LLM được pretrain bằng cross-entropy trên token kế tiếp, chính là BCE mở rộng từ 2 lớp lên V lớp (V là kích thước từ vựng). Loss ban đầu của một LLM chưa train xấp xỉ ln V, ví dụ ln 50.257 ≈ 10,8 với từ vựng GPT-2.

### 4. Gradient gọn: (p − y) x

**Vì sao cần.** Đây là công thức bạn sẽ code trong lab. Nó cũng giải thích vì sao cặp sigmoid + BCE (và softmax + cross-entropy) được dùng chung nhiều như vậy.

**Trực giác.** Gradient = (sai lệch xác suất) × (đầu vào). Đây cùng hình dạng với gradient của hồi quy tuyến tính (ŷ − y)x, chỉ khác ŷ thay bằng p.

**Dẫn từng bước** cho một mẫu, với z = wᵀx + b và p = σ(z):

1. Đạo hàm theo p: dL/dp = −y/p + (1 − y)/(1 − p).
2. Quy đồng: dL/dp = (p − y) / (p(1 − p)).
3. Chain rule qua sigmoid: dL/dz = dL/dp × dp/dz = (p − y)/(p(1 − p)) × p(1 − p) = **p − y**.
4. Vì z = wᵀx + b: dz/dwⱼ = xⱼ và dz/db = 1.
5. Suy ra dL/dwⱼ = (p − y) xⱼ và dL/db = p − y.

Thừa số p(1 − p) gây bão hoà đã bị triệt tiêu ở bước 3. MSE không có sự triệt tiêu này.

```latex
\nabla_{\mathbf{w}} J = \frac{1}{m} X^\top (\mathbf{p} - \mathbf{y}), \qquad \frac{\partial J}{\partial b} = \frac{1}{m} \sum_{i=1}^{m} (p_i - y_i)
```

**Ví dụ số tính tay.** Hai mẫu một đặc trưng: x = (1, 2), y = (1, 0). Khởi tạo w = 0, b = 0, learning rate 1.

1. z = (0, 0) nên p = (0,5; 0,5). Loss = −ln 0,5 ≈ 0,693.
2. p − y = (−0,5; 0,5).
3. dJ/dw = \[(−0,5) × 1 + 0,5 × 2\] / 2 = 0,5 / 2 = **0,25**.
4. dJ/db = (−0,5 + 0,5) / 2 = **0**.
5. Cập nhật: w = 0 − 1 × 0,25 = −0,25; b = 0.
6. z mới = (−0,25; −0,5), p mới ≈ (0,438; 0,378).
7. Loss mới = \[−ln 0,438 − ln(1 − 0,378)\] / 2 ≈ (0,826 + 0,474) / 2 ≈ **0,650**, giảm từ 0,693.

**Code trên dữ liệu thật.** Bộ breast cancer của scikit-learn có 569 ca, 30 đặc trưng số, nhãn gốc 0 = ác tính, 1 = lành tính. Ta đảo nhãn để 1 = ác tính, lớp cần phát hiện.

```python
import numpy as np
from sklearn.datasets import load_breast_cancer

X, y = load_breast_cancer(return_X_y=True)   # (569, 30), nhãn 0 = ác tính, 1 = lành tính
y = 1 - y                                    # đảo: 1 = ác tính (lớp "dương" cần phát hiện)

# Chia 60/20/20 bằng hoán vị cố định seed
rng = np.random.default_rng(0)
idx = rng.permutation(len(y))
tr, va, te = idx[:341], idx[341:454], idx[454:]   # 341 / 113 / 115

# Chuẩn hoá: mu, sigma CHỈ tính trên train
mu, sd = X[tr].mean(0), X[tr].std(0)
Xs = (X - mu) / sd

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

w, b, lr = np.zeros(30), 0.0, 0.1
for step in range(1000):
    p = sigmoid(Xs[tr] @ w + b)
    grad_w = Xs[tr].T @ (p - y[tr]) / len(tr)   # gọn: mean((p - y) x)
    grad_b = np.mean(p - y[tr])
    w -= lr * grad_w
    b -= lr * grad_b

def acc(split):
    return np.mean((sigmoid(Xs[split] @ w + b) >= 0.5) == y[split])

print(f"train acc = {acc(tr):.4f}")
print(f"val   acc = {acc(va):.4f}")
```

Kết quả (đã chạy thật, scikit-learn 1.9):

```bash
train acc = 0.9853
val   acc = 0.9735
```

Chỉ 30 trọng số và 1.000 bước gradient descent đã đạt 97% trên val. Tập test (`te`) chưa đụng tới — xem mục 5.

**Liên hệ LLM.** Gradient của softmax + cross-entropy theo logit cũng có dạng "xác suất dự đoán trừ one-hot của đáp án đúng". Vì vậy các thư viện gộp hai bước làm một (`F.cross_entropy` nhận logit, không nhận xác suất). Cách gộp đó vừa nhanh vừa ổn định số.

### 5. Train / validation / test

**Vì sao cần.** Điểm trên dữ liệu model đã học không nói gì về dữ liệu mới. Ta cần dữ liệu model chưa thấy để đo khả năng tổng quát hoá.

**Trực giác.** Train là bài tập về nhà. Validation là đề thi thử: dùng nhiều lần để chỉnh cách học (learning rate, λ, số bước). Test là đề thi thật: chỉ làm **một lần** cuối cùng. Nếu bạn xem đề thi thật rồi ôn theo nó, điểm thi không còn phản ánh năng lực.

| Tập | Dùng để | Bao nhiêu lần | Tỉ lệ hay dùng |
| --- | --- | --- | --- |
| Train | Tính gradient, cập nhật w | Mọi bước | 60–80% |
| Validation | Chọn siêu tham số, chọn model, dừng sớm | Nhiều lần | 10–20% |
| Test | Báo cáo con số cuối cùng | Một lần | 10–20% |

**Ví dụ số: vì sao không chọn model bằng test.** Giả sử bạn thử 20 cấu hình, cấu hình nào cũng thật sự đúng 95%. Test có 115 ca, nên accuracy đo được dao động ngẫu nhiên khoảng ±2% (độ lệch chuẩn √(0,95 × 0,05 / 115) ≈ 0,02). Chọn cấu hình có điểm test cao nhất trong 20 cái thường cho khoảng 98%. Con số 98% đó là may mắn, không phải năng lực. Test đã bị "dùng để train" gián tiếp.

**Hai quy tắc kỹ thuật.** Xáo trộn trước khi chia, vì dữ liệu gốc có thể được xếp theo nhãn. Mọi thống kê (μ, σ chuẩn hoá) chỉ tính trên train.

**Liên hệ LLM.** "Data contamination" là vấn đề lớn của các lab: câu hỏi benchmark lọt vào dữ liệu pretrain lấy từ Internet, làm điểm benchmark cao giả. Cộng đồng vì vậy liên tục tạo benchmark mới, giữ đề kín, hoặc chỉ dùng câu hỏi ra đời sau ngày cắt dữ liệu của model.

### 6. Underfitting và overfitting

**Vì sao cần.** Model quá đơn giản thì không học được quy luật (underfitting). Model quá linh hoạt thì học thuộc cả nhiễu (overfitting). Cả hai đều dự đoán tệ trên dữ liệu mới.

**Trực giác.** Học sinh A chỉ nhớ "đáp án thường là C": sai cả bài tập lẫn đề thi. Học sinh B học thuộc lòng từng đáp án trong sách bài tập: đúng 100% bài tập, nhưng đề thi đổi số là sai.

**Ví dụ số: đa thức bậc cao.** Có 12 điểm train lấy từ sin(2πx) cộng nhiễu. Đa thức bậc 11 có 12 hệ số, đủ để đi qua đúng cả 12 điểm. Loss train về gần 0, nhưng giữa các điểm, đường cong dao động dữ dội. Đường thẳng (bậc 1) thì không uốn theo hình sin được.

```python
import numpy as np

rng = np.random.default_rng(1)
f = lambda x: np.sin(2 * np.pi * x)                 # hàm thật
x_tr = rng.uniform(0, 1, 12);  y_tr = f(x_tr) + rng.normal(0, 0.2, 12)
x_va = rng.uniform(0, 1, 200); y_va = f(x_va) + rng.normal(0, 0.2, 200)

def features(x, deg):
    return np.vander(x, deg + 1, increasing=True)   # [1, x, x^2, ..., x^deg]

def fit(x, y, deg, lam=0.0):
    A = features(x, deg)
    I = np.eye(deg + 1); I[0, 0] = 0                # không phạt hệ số tự do
    # nghiệm đóng của MSE + lam*||w||^2 (ridge) — chỉ để minh hoạ nhanh
    return np.linalg.solve(A.T @ A + lam * len(y) * I, A.T @ y)

def mse(x, y, w):
    return np.mean((features(x, len(w) - 1) @ w - y) ** 2)

print("deg  lam     train_MSE  val_MSE   max|w|")
for deg, lam in [(1, 0), (3, 0), (11, 0), (11, 1e-4), (11, 1e-2), (11, 1)]:
    w = fit(x_tr, y_tr, deg, lam)
    print(f"{deg:<4} {lam:<7g} {mse(x_tr, y_tr, w):9.4f}  {mse(x_va, y_va, w):8.4f}  {np.abs(w).max():8.1f}")
```

Kết quả (đã chạy thật):

```bash
deg  lam     train_MSE  val_MSE   max|w|
1    0          0.1540    0.2836       1.4
3    0          0.0131    0.0443      32.8
11   0          0.0035    2.2169  330533.6
11   0.0001     0.0237    0.0709       7.6
11   0.01       0.0829    0.1785       1.0
11   1          0.2393    0.4972       0.1
```

Đọc 3 dòng đầu (chưa có λ):

| Bậc | Train MSE | Val MSE | Chẩn đoán |
| --- | --- | --- | --- |
| 1 | 0,154 | 0,284 | Underfitting: cả hai đều cao |
| 3 | 0,013 | 0,044 | Vừa: cả hai thấp, khoảng cách nhỏ |
| 11 | 0,0035 | 2,217 | Overfitting: train thấp nhất, val cao gấp 600 lần |

Dấu hiệu phụ của overfitting: hệ số lớn bất thường (max|w| ≈ 330.000). Model phải dùng hệ số khổng lồ triệt tiêu lẫn nhau để uốn qua từng điểm nhiễu.

**Nhận ra overfitting từ hai đường loss** (theo số bước train):

```mermaid
flowchart TD
    A["Vẽ loss train và loss val theo bước"] --> B{"Loss train còn cao?"}
    B -- "Có, val cũng cao" --> U["Underfitting: tăng độ phức tạp model, train lâu hơn"]
    B -- "Không" --> C{"Loss val đang tăng trong khi train vẫn giảm?"}
    C -- "Có" --> O["Overfitting: thêm dữ liệu, thêm L2, dừng sớm tại đáy val"]
    C -- "Không, cả hai thấp và gần nhau" --> G["Khớp tốt"]
```

Hình dạng điển hình của overfitting: loss train giảm đều mãi, loss val giảm đến một đáy rồi quay đầu tăng. Khoảng cách giữa hai đường ngày càng rộng. Thời điểm val đạt đáy là nơi nên dừng (early stopping).

**Liên hệ LLM.** Pretrain LLM thường chỉ đi qua dữ liệu khoảng một lần, nên ít overfitting. Nhưng khi **fine-tune** (tuần 13) trên vài nghìn ví dụ, overfitting xuất hiện rất nhanh. Loss train tụt về gần 0 sau 2–3 epoch, loss val tăng, model lặp lại nguyên văn câu trả lời mẫu và quên bớt khả năng chung. Bạn sẽ phải vẽ đúng hai đường loss này ở tuần 13 để chọn checkpoint.

### 7. Regularization L2

**Vì sao cần.** Overfitting đi kèm trọng số lớn. Phạt trọng số lớn ngay trong loss buộc model chọn lời giải "trơn" hơn, ít bám nhiễu hơn.

**Trực giác.** Mỗi trọng số được nối với gốc 0 bằng một sợi dây thun. Dữ liệu kéo trọng số ra xa, dây thun kéo về. Trọng số chỉ lớn khi dữ liệu thật sự cần.

**Công thức.**

```latex
J_{\text{reg}}(\mathbf{w}, b) = J(\mathbf{w}, b) + \frac{\lambda}{2} \lVert \mathbf{w} \rVert^2,
\qquad
\nabla_{\mathbf{w}} J_{\text{reg}} = \nabla_{\mathbf{w}} J + \lambda \mathbf{w}
```

Không phạt b, vì b chỉ dịch toàn bộ dự đoán, không làm model uốn lượn. Coursera viết số hạng phạt là (λ/2m) Σ wⱼ², khác ta một hằng số m. Đó chỉ là cách đặt thang cho λ.

**Ví dụ số tính tay: L2 = weight decay.** Viết lại bước cập nhật: w ← w − α(∇J + λw) = (1 − αλ) w − α∇J. Lấy w = 2, λ = 0,1, α = 0,5 và giả sử ∇J = 0:

1. Hệ số co: 1 − 0,5 × 0,1 = 0,95.
2. Sau 1 bước: w = 2 × 0,95 = 1,9.
3. Sau 10 bước: w = 2 × 0,95¹⁰ ≈ 1,20.

Mỗi bước, trọng số bị "phân rã" 5% về phía 0, trừ khi dữ liệu kéo lại. Tên gọi "weight decay" đến từ đây.

**Đọc bảng đa thức ở mục 6 với λ.** Cùng bậc 11:

| λ | Train MSE | Val MSE | max\|w\| | Nhận xét |
| --- | --- | --- | --- | --- |
| 0 | 0,0035 | 2,217 | 330.534 | Overfitting nặng |
| 0,0001 | 0,024 | 0,071 | 7,6 | Val giảm 30 lần; tốt nhất trong 4 giá trị |
| 0,01 | 0,083 | 0,179 | 1,0 | Bắt đầu underfitting |
| 1 | 0,239 | 0,497 | 0,1 | Underfitting nặng: trọng số gần như bằng 0 |

λ là núm vặn giữa hai cực. Chọn λ bằng **val**, không phải bằng train (train luôn thích λ = 0) và không phải bằng test.

**Code: thêm L2 vào logistic regression** chỉ cần sửa hai dòng so với mục 4:

```python
# loss: cộng thêm phạt, KHÔNG phạt b
loss = bce + lam / 2 * np.sum(w ** 2)
# gradient: cộng lam * w
grad_w = Xs[tr].T @ (p - y[tr]) / len(tr) + lam * w
```

Phần lab chạy quét λ ∈ {0; 0,001; 0,01; 0,1; 1} trên breast cancer và cho kết quả đầy đủ.

**Liên hệ LLM.** AdamW — optimizer mặc định để train LLM — có tham số `weight_decay`, chính là bước co (1 − αλ)w ở trên. Chữ "W" trong AdamW nghĩa là weight decay được tách khỏi gradient thay vì cộng vào loss. Giá trị hay gặp trong cấu hình mã nguồn mở là khoảng 0,01–0,1.

### 8. Accuracy, precision, recall, F1 và ma trận nhầm lẫn

**Vì sao cần.** Accuracy một mình có thể đánh lừa. Với 1.000 giao dịch có 10 giao dịch gian lận, model luôn đoán "không gian lận" đạt accuracy 99% mà vô dụng. Cần thước đo tách riêng hai loại sai.

**Trực giác.** Precision: trong những lần model hô "ác tính", bao nhiêu lần đúng? Recall: trong tất cả ca ác tính thật, model bắt được bao nhiêu? Sàng lọc ung thư cần recall cao (bỏ sót rất đắt). Bộ lọc spam cần precision cao (chặn nhầm thư quan trọng rất phiền).

**Ma trận nhầm lẫn với số cụ thể.** 100 bệnh nhân, 45 ca ác tính thật (lớp dương = 1).

|  | Đoán ác tính (1) | Đoán lành tính (0) | Tổng |
| --- | --- | --- | --- |
| Thật ác tính (1) | TP = 40 | FN = 5 | 45 |
| Thật lành tính (0) | FP = 10 | TN = 45 | 55 |

Tính từng bước:

1. Accuracy = (TP + TN) / tổng = (40 + 45) / 100 = **0,85**.
2. Precision = TP / (TP + FP) = 40 / 50 = **0,80**.
3. Recall = TP / (TP + FN) = 40 / 45 ≈ **0,889**.
4. F1 = 2 × P × R / (P + R) = 2 × 0,8 × 0,889 / 1,689 ≈ **0,842**.

F1 là trung bình điều hoà của P và R. Nó bị kéo về phía số nhỏ hơn, nên không thể "ăn gian" bằng cách đẩy một chỉ số lên còn chỉ số kia bằng 0.

```latex
\text{Precision} = \frac{TP}{TP + FP}, \qquad \text{Recall} = \frac{TP}{TP + FN}, \qquad F_1 = \frac{2 \cdot \text{P} \cdot \text{R}}{\text{P} + \text{R}}
```

```python
import numpy as np

def confusion(y_true, y_pred):
    tp = np.sum((y_pred == 1) & (y_true == 1))
    fp = np.sum((y_pred == 1) & (y_true == 0))
    fn = np.sum((y_pred == 0) & (y_true == 1))
    tn = np.sum((y_pred == 0) & (y_true == 0))
    return tp, fp, fn, tn

def metrics(tp, fp, fn, tn):
    acc = (tp + tn) / (tp + fp + fn + tn)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return acc, prec, rec, f1

# Dựng lại đúng ví dụ tính tay: 100 ca, 45 ác tính
y_true = np.array([1] * 45 + [0] * 55)
y_pred = np.array([1] * 40 + [0] * 5 + [1] * 10 + [0] * 45)
tp, fp, fn, tn = confusion(y_true, y_pred)
print("TP FP FN TN =", tp, fp, fn, tn)
print("acc=%.3f prec=%.3f rec=%.3f f1=%.3f" % metrics(tp, fp, fn, tn))

# Model "lười": luôn đoán lành tính (0)
lazy = np.zeros(100, dtype=int)
print("lười: acc=%.3f prec=%.3f rec=%.3f f1=%.3f" % metrics(*confusion(y_true, lazy)))

# Đối chiếu với scikit-learn
from sklearn.metrics import precision_recall_fscore_support
print(precision_recall_fscore_support(y_true, y_pred, average="binary"))
```

Kết quả (đã chạy thật):

```bash
TP FP FN TN = 40 10 5 45
acc=0.850 prec=0.800 rec=0.889 f1=0.842
lười: acc=0.550 prec=0.000 rec=0.000 f1=0.000
(0.8, 0.8888888888888888, 0.8421052631578947, None)
```

Model lười vẫn có accuracy 55% nhưng recall bằng 0: bỏ sót toàn bộ ca ác tính. Ngưỡng 0,5 cũng không bắt buộc. Hạ ngưỡng xuống 0,3 thì model hô "ác tính" nhiều hơn: recall tăng, precision thường giảm.

**Liên hệ LLM.** Các lab báo cáo precision/recall khi đánh giá bộ lọc nội dung có hại: recall thấp là lọt nội dung nguy hiểm, precision thấp là từ chối nhầm câu hỏi vô hại (over-refusal). Cân bằng hai lỗi này chính là bài toán chọn ngưỡng bạn vừa thấy.

### Hiểu lầm thường gặp

- **"Logistic regression là thuật toán hồi quy."** Không. Tên gọi có từ "regression" vì lịch sử, nhưng nó là model **phân loại**, xuất ra xác suất.
- **"Train accuracy cao là model tốt."** Chỉ val/test mới nói được điều đó. Đa thức bậc 11 có train MSE thấp nhất nhưng val tệ nhất.
- **"Chạy test nhiều lần cũng không sao, mình có train trên test đâu."** Mỗi lần nhìn điểm test rồi sửa model là một lần test rò rỉ vào quá trình chọn model. Điểm test cuối sẽ cao giả.
- **"λ càng lớn càng chống overfitting nên càng tốt."** λ quá lớn ép trọng số về 0 và gây underfitting (λ = 1 trong bảng: cả train lẫn val đều tệ).

## Lab tuần 5 — Hồi quy, learning rate và logistic regression bằng numpy

Lab có bốn phần, khớp bốn ý chính của tuần: (a) hồi quy tuyến tính tự viết, (b) so 4 learning rate, (c) logistic regression trên bộ breast cancer đạt test accuracy ≥ 90%, (d) thêm L2 và chọn λ theo val. Chỉ cần numpy, scikit-learn (để tải dữ liệu) và matplotlib. **PC hoặc Mac** đều được, không cần GPU. Mọi con số trong "Kết quả kỳ vọng" đã chạy thật với seed cố định, numpy 2.5 và scikit-learn 1.9.

Code dưới đây là bản đầy đủ. Cách học tốt nhất: đọc phần Mục tiêu, tự viết trước, rồi mới so với code mẫu.

### Cấu trúc thư mục

```
ai-roadmap/week05/
├── linreg.py          # bước 1 — hồi quy tuyến tính, phần (a)
├── lr_compare.py      # bước 2 — so 4 learning rate, phần (b)
├── logreg.py          # bước 3 — logistic regression, phần (c)
├── logreg_l2.py       # bước 4 — thêm L2, chọn λ, phần (d)
├── loss_linreg.png    # hình sinh ra ở bước 1
├── lr_compare.png     # hình sinh ra ở bước 2
├── loss_logreg.png    # hình sinh ra ở bước 3
└── README.md          # bước 5 — bảng số đo
```

### Bước 0 — Môi trường

**Mục tiêu:** có Python ≥ 3.10 cùng numpy, scikit-learn, matplotlib.

```bash
mkdir -p ai-roadmap/week05 && cd ai-roadmap/week05
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install numpy scikit-learn matplotlib
python -c "import numpy, sklearn, matplotlib; print(numpy.__version__, sklearn.__version__, matplotlib.__version__)"
```

**Kết quả kỳ vọng:** in ra ba số phiên bản, không báo lỗi. Phiên bản khác chút vẫn được, nhưng số lẻ cuối cùng có thể lệch.

### Bước 1 — Hồi quy tuyến tính bằng numpy (phần a)

**Mục tiêu:** viết đủ bốn hàm `predict`, `loss`, `gradient`, `train` theo khung model – loss – optimizer của Bài giảng 1. Kiểm tra gradient bằng sai phân hữu hạn. Vẽ đường loss. So kết quả với nghiệm đóng `np.linalg.lstsq`.

Dữ liệu giống hệt ví dụ trong bài giảng: 100 điểm, x trong \[0, 2\], y = 3x + 2 + nhiễu (độ lệch chuẩn 0,5), seed 0. Loss là MSE, J = mean((ŷ − y)²), nên gradient có thừa số 2/m.

```python
# linreg.py — hồi quy tuyến tính bằng numpy, gradient descent
import numpy as np
import matplotlib
matplotlib.use("Agg")                  # chỉ lưu file, không mở cửa sổ
import matplotlib.pyplot as plt


def make_data(m=100, seed=0):
    # Dữ liệu tự sinh: y = 3x + 2 + nhiễu, x trong [0, 2]
    rng = np.random.default_rng(seed)
    x = rng.uniform(0, 2, size=m)
    y = 3 * x + 2 + rng.normal(0, 0.5, size=m)
    X = x.reshape(-1, 1)               # ma trận đặc trưng shape (m, 1)
    return X, y


def predict(X, w, b):
    return X @ w + b                   # y_hat, shape (m,)


def loss(X, y, w, b):
    err = predict(X, w, b) - y
    return np.mean(err ** 2)           # J(w, b) = MSE


def gradient(X, y, w, b):
    m = X.shape[0]
    err = predict(X, w, b) - y         # (m,)
    grad_w = 2 / m * X.T @ err         # (n,)
    grad_b = 2 / m * err.sum()         # số thực
    return grad_w, grad_b


def train(X, y, lr=0.1, steps=500):
    w, b = np.zeros(X.shape[1]), 0.0
    history = [loss(X, y, w, b)]       # loss trước bước đầu tiên
    for _ in range(steps):
        grad_w, grad_b = gradient(X, y, w, b)
        w = w - lr * grad_w            # cập nhật w và b cùng lúc
        b = b - lr * grad_b
        history.append(loss(X, y, w, b))
    return w, b, history


def check_gradient(X, y, w, b, h=1e-6):
    # So gradient công thức với sai phân hữu hạn
    gw, gb = gradient(X, y, w, b)
    num_w = (loss(X, y, w + h, b) - loss(X, y, w - h, b)) / (2 * h)
    num_b = (loss(X, y, w, b + h) - loss(X, y, w, b - h)) / (2 * h)
    return abs(gw[0] - num_w), abs(gb - num_b)


if __name__ == "__main__":
    X, y = make_data()
    print("shape X:", X.shape, " shape y:", y.shape)

    # 1) Kiểm tra gradient tại một điểm bất kỳ
    dw, db = check_gradient(X, y, np.array([0.5]), 0.3)
    print(f"sai khác gradient: w={dw:.2e}  b={db:.2e}")

    # 2) Train
    w, b, history = train(X, y, lr=0.1, steps=500)
    for step in [0, 10, 50, 100, 500]:
        print(f"step {step:3d}  loss={history[step]:.4f}")
    print(f"gradient descent: w={w[0]:.4f}  b={b:.4f}")

    # 3) So với nghiệm đóng của np.linalg.lstsq
    A = np.column_stack([X, np.ones(len(y))])     # thêm cột 1 cho b
    w_ls, b_ls = np.linalg.lstsq(A, y, rcond=None)[0]
    print(f"lstsq           : w={w_ls:.4f}  b={b_ls:.4f}")
    print(f"loss tối ưu     : {loss(X, y, np.array([w_ls]), b_ls):.4f}")

    # 4) Vẽ đường loss
    plt.figure(figsize=(6, 4))
    plt.plot(history)
    plt.yscale("log")
    plt.xlabel("bước")
    plt.ylabel("MSE (thang log)")
    plt.title("Loss của hồi quy tuyến tính, lr = 0.1")
    plt.tight_layout()
    plt.savefig("loss_linreg.png", dpi=120)
    print("Đã lưu loss_linreg.png")
```

**Chạy:** `python linreg.py`

**Kết quả kỳ vọng** (đã chạy thật, seed 0):

```
shape X: (100, 1)  shape y: (100,)
sai khác gradient: w=1.56e-09  b=2.01e-09
step   0  loss=31.0350
step  10  loss=0.2396
step  50  loss=0.2354
step 100  loss=0.2350
step 500  loss=0.2350
gradient descent: w=2.9673  b=1.9963
lstsq           : w=2.9673  b=1.9963
loss tối ưu     : 0.2350
Đã lưu loss_linreg.png
```

Đọc kết quả: loss rơi từ 31 xuống 0,24 chỉ trong 10 bước, rồi gần như nằm ngang. w và b khớp nghiệm đóng đến 4 chữ số. Chúng không bằng đúng 3 và 2 vì nhiễu. Loss tối ưu 0,235 gần với phương sai nhiễu 0,5² = 0,25. Đó là phần model tuyến tính không thể giải thích.

**Tự kiểm tra:**

- Sai khác gradient dưới 1e-6. Nếu lớn hơn, kiểm tra thừa số 2/m và dấu của `err`.
- w, b của gradient descent khớp `lstsq` đến 3 chữ số thập phân.
- `loss_linreg.png` có đường đi xuống rồi nằm ngang, không có đoạn đi lên.
- Đổi seed sang 1: w vẫn quanh 3, b vẫn quanh 2.

**Kiểm tra thêm: khớp với ví dụ tính tay.** Vì sao cần. Sai phân hữu hạn chỉ báo gradient khớp với loss. Nếu chính hàm loss viết sai, hai thứ vẫn khớp nhau. Ba điểm (1, 5), (2, 8), (3, 11) của Bài giảng 1 đã có đáp số tính tay: MSE 70, gradient (−36, −16), sau một bước α = 0,05 thì w = 1,8, b = 0,8, MSE 13,92. Biến các con số đó thành `assert` và chạy trước khi train.

```python
# sanity_linreg.py — so code với ví dụ tính tay của Bài giảng 1 (mục 3–5)
import numpy as np
from linreg import loss, gradient

X3 = np.array([[1.0], [2.0], [3.0]])     # 3 điểm nằm đúng trên y = 3x + 2
y3 = np.array([5.0, 8.0, 11.0])
w, b = np.zeros(1), 0.0

assert abs(loss(X3, y3, w, b) - 70.0) < 1e-9                  # MSE ban đầu = 70
gw, gb = gradient(X3, y3, w, b)
assert abs(gw[0] - (-36.0)) < 1e-9 and abs(gb - (-16.0)) < 1e-9   # gradient (−36, −16)
w, b = w - 0.05 * gw, b - 0.05 * gb
assert abs(w[0] - 1.8) < 1e-9 and abs(b - 0.8) < 1e-9          # sau 1 bước: w = 1,8; b = 0,8
assert abs(loss(X3, y3, w, b) - 13.92) < 1e-9                  # MSE mới = 13,92
print("Khớp ví dụ tính tay: OK")
```

**Chạy:** `python sanity_linreg.py`

**Kết quả kỳ vọng** (đã chạy thật):

```
Khớp ví dụ tính tay: OK
```

Thử cố ý đảo dấu `grad_w` trong `linreg.py` rồi chạy lại. Chương trình dừng với `AssertionError` đúng ở dòng gradient, nên bạn biết ngay hàm nào sai. Nhớ sửa lại. Cùng cách này dùng được cho `logreg.py` với ví dụ tính tay ở Bài 8.

### Bước 2 — So 4 learning rate (phần b)

**Mục tiêu:** chạy cùng dữ liệu với 4 giá trị lr, vẽ 4 đường loss trên một hình, chỉ ra lr nào phân kỳ. Bài giảng 1 đã tính ngưỡng phân kỳ của bộ dữ liệu này là khoảng 0,41. Vì vậy ta chọn hai giá trị kẹp sát ngưỡng: 0,4 và 0,5.

File này dùng lại `make_data` và `train` từ `linreg.py`, không chép lại code.

```python
# lr_compare.py — so 4 learning rate trên cùng dữ liệu
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from linreg import make_data, train

LRS = [0.01, 0.1, 0.4, 0.5]
STEPS = 100

if __name__ == "__main__":
    X, y = make_data()
    plt.figure(figsize=(7, 4.5))
    for lr in LRS:
        with np.errstate(over="ignore", invalid="ignore"):   # lr lớn có thể tràn số
            w, b, history = train(X, y, lr=lr, steps=STEPS)
        h = np.array(history)
        status = "phân kỳ" if not np.isfinite(h[-1]) or h[-1] > h[0] else "hội tụ"
        print(f"lr={lr:<5} loss[0]={h[0]:8.3f}  loss[10]={h[10]:12.4g}  "
              f"loss[{STEPS}]={h[-1]:12.4g}  -> {status}")
        plt.plot(h, label=f"lr = {lr}")
    plt.yscale("log")
    plt.ylim(0.1, 1e4)                 # cắt trục để 4 đường cùng đọc được
    plt.xlabel("bước")
    plt.ylabel("MSE (thang log)")
    plt.title("Cùng dữ liệu, 4 learning rate")
    plt.legend()
    plt.tight_layout()
    plt.savefig("lr_compare.png", dpi=120)
    print("Đã lưu lr_compare.png")
```

**Chạy:** `python lr_compare.py`

**Kết quả kỳ vọng** (đã chạy thật):

```
lr=0.01  loss[0]=  31.035  loss[10]=       11.67  loss[100]=      0.2411  -> hội tụ
lr=0.1   loss[0]=  31.035  loss[10]=      0.2396  loss[100]=       0.235  -> hội tụ
lr=0.4   loss[0]=  31.035  loss[10]=       8.161  loss[100]=      0.2351  -> hội tụ
lr=0.5   loss[0]=  31.035  loss[10]=   3.326e+04  loss[100]=   6.656e+31  -> phân kỳ
Đã lưu lr_compare.png
```

Đọc hình `lr_compare.png` theo bốn đường:

| lr | Hình dạng đường loss | Kết luận |
| --- | --- | --- |
| 0,01 | Đi xuống đều nhưng chậm, sau 100 bước vẫn còn 0,2411 | Quá nhỏ, tốn bước |
| 0,1 | Lao xuống, nằm ngang từ khoảng bước 6 | Tốt nhất trong 4 giá trị |
| 0,4 | Vẫn về 0,2351, nhưng sau 10 bước còn 8,16 | Sát ngưỡng, dao động qua lại đáy thung lũng |
| 0,5 | Đi lên thẳng, vượt khỏi khung hình sau 8 bước | **Phân kỳ** |

Điều đáng nhớ: lr 0,4 chậm hơn lr 0,1 dù lớn gấp 4 lần. Gần ngưỡng, mỗi bước nhảy vượt qua đáy rồi quay lại. lr lớn hơn không có nghĩa là học nhanh hơn.

**Tự kiểm tra:**

- Đúng một lr (0,5) bị đánh dấu phân kỳ.
- Thêm lr = 0,41 vào `LRS`. Loss sau 100 bước vẫn giảm nhưng rất chậm. Thêm lr = 0,42: loss tăng. Ngưỡng thật nằm giữa hai số này (tính ra 0,4136).
- Không có cảnh báo `RuntimeWarning: overflow` in ra màn hình. Nếu có, bạn quên `np.errstate`.

### Bước 3 — Logistic regression trên breast cancer (phần c)

**Mục tiêu:** tự viết logistic regression bằng numpy. Chia dữ liệu train/val/test theo tỉ lệ 60/20/20. Chuẩn hoá bằng μ, σ của **train**. Đạt test accuracy ≥ 90%. In precision, recall, F1.

Bộ dữ liệu có 569 ca, 30 đặc trưng số. Nhãn gốc 0 là ác tính. Ta đảo thành 1 = ác tính, để "lớp dương" là lớp cần phát hiện, giống Bài giảng 2. Cách chia dùng lại đúng hoán vị seed 0 của bài giảng: 341 / 113 / 115 ca. Hàm `bce` và `gradient` đã có sẵn tham số `lam` cho bước 4. Ở bước này `lam = 0`.

```python
# logreg.py — logistic regression bằng numpy trên bộ breast cancer
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import load_breast_cancer


def load_split(seed=0):
    X, y = load_breast_cancer(return_X_y=True)   # (569, 30); gốc: 0 = ác tính
    y = 1 - y                                    # đảo: 1 = ác tính, lớp cần phát hiện
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(y))
    tr, va, te = idx[:341], idx[341:454], idx[454:]   # 60/20/20 -> 341/113/115
    return X[tr], y[tr], X[va], y[va], X[te], y[te]


def standardize(X_tr, *others):
    mu, sd = X_tr.mean(axis=0), X_tr.std(axis=0)  # μ, σ CHỈ từ train
    sd = np.where(sd == 0, 1.0, sd)               # phòng cột hằng số
    return [(X - mu) / sd for X in (X_tr, *others)]


def sigmoid(z):
    z = np.clip(z, -500, 500)          # tránh tràn số ở np.exp
    return 1 / (1 + np.exp(-z))


def predict_proba(X, w, b):
    return sigmoid(X @ w + b)


def bce(X, y, w, b, lam=0.0, eps=1e-12):
    p = np.clip(predict_proba(X, w, b), eps, 1 - eps)   # tránh log(0)
    data_loss = -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    return data_loss + lam / 2 * np.sum(w ** 2)         # không phạt b


def gradient(X, y, w, b, lam=0.0):
    m = X.shape[0]
    err = predict_proba(X, w, b) - y   # p - y, shape (m,)
    grad_w = X.T @ err / m + lam * w
    grad_b = err.mean()
    return grad_w, grad_b


def train(X, y, lr=0.1, steps=1000, lam=0.0):
    w, b = np.zeros(X.shape[1]), 0.0
    history = []
    for _ in range(steps):
        grad_w, grad_b = gradient(X, y, w, b, lam)   # gradient CHỈ từ train
        w = w - lr * grad_w
        b = b - lr * grad_b
        history.append(bce(X, y, w, b, lam))
    return w, b, history


def predict(X, w, b, threshold=0.5):
    return (predict_proba(X, w, b) >= threshold).astype(int)


def metrics(y_true, y_pred):
    tp = int(np.sum((y_pred == 1) & (y_true == 1)))
    fp = int(np.sum((y_pred == 1) & (y_true == 0)))
    fn = int(np.sum((y_pred == 0) & (y_true == 1)))
    tn = int(np.sum((y_pred == 0) & (y_true == 0)))
    acc = (tp + tn) / len(y_true)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return dict(acc=acc, prec=prec, rec=rec, f1=f1, tp=tp, fp=fp, fn=fn, tn=tn)


if __name__ == "__main__":
    X_tr, y_tr, X_va, y_va, X_te, y_te = load_split()
    print("train/val/test:", len(y_tr), len(y_va), len(y_te),
          "| tỉ lệ ác tính train:", round(y_tr.mean(), 3))
    Xs_tr, Xs_va, Xs_te = standardize(X_tr, X_va, X_te)
    print("sau chuẩn hoá, train mean≈0:", np.allclose(Xs_tr.mean(0), 0),
          " std≈1:", np.allclose(Xs_tr.std(0), 1))

    w, b, history = train(Xs_tr, y_tr, lr=0.1, steps=1000)
    print(f"loss: bước 1 = {history[0]:.4f}, bước 1000 = {history[-1]:.4f}")

    print(f"baseline (luôn đoán lành tính) trên test: {np.mean(y_te == 0):.3f}")
    for name, X, y in [("train", Xs_tr, y_tr), ("val", Xs_va, y_va), ("test", Xs_te, y_te)]:
        r = metrics(y, predict(X, w, b))
        print(f"{name:5s} acc={r['acc']:.4f} precision={r['prec']:.4f} "
              f"recall={r['rec']:.4f} F1={r['f1']:.4f} "
              f"[TP={r['tp']} FP={r['fp']} FN={r['fn']} TN={r['tn']}]")

    # Đối chiếu với scikit-learn
    from sklearn.metrics import precision_recall_fscore_support
    p, r, f, _ = precision_recall_fscore_support(y_te, predict(Xs_te, w, b), average="binary")
    print(f"sklearn test: precision={p:.4f} recall={r:.4f} F1={f:.4f}")

    plt.figure(figsize=(6, 4))
    plt.plot(history)
    plt.xlabel("bước")
    plt.ylabel("BCE trên train")
    plt.title("Loss của logistic regression, lr = 0.1")
    plt.tight_layout()
    plt.savefig("loss_logreg.png", dpi=120)
    print("Đã lưu loss_logreg.png")
```

**Chạy:** `python logreg.py`

**Kết quả kỳ vọng** (đã chạy thật, seed 0):

```
train/val/test: 341 113 115 | tỉ lệ ác tính train: 0.37
sau chuẩn hoá, train mean≈0: True  std≈1: True
loss: bước 1 = 0.5277, bước 1000 = 0.0575
baseline (luôn đoán lành tính) trên test: 0.583
train acc=0.9853 precision=0.9919 recall=0.9683 F1=0.9799 [TP=122 FP=1 FN=4 TN=214]
val   acc=0.9735 precision=1.0000 recall=0.9211 F1=0.9589 [TP=35 FP=0 FN=3 TN=75]
test  acc=0.9652 precision=1.0000 recall=0.9167 F1=0.9565 [TP=44 FP=0 FN=4 TN=67]
sklearn test: precision=1.0000 recall=0.9167 F1=0.9565
Đã lưu loss_logreg.png
```

Đọc kết quả: test accuracy 96,5%, vượt mục tiêu 90% và vượt xa baseline 58,3%. Train và val khớp với số trong Bài giảng 2 (0,9853 và 0,9735). Precision trên test bằng 1: model không báo nhầm ca lành nào thành ác. Recall 0,917: bỏ sót 4 trong 48 ca ác tính. Với bài toán y tế, 4 ca bỏ sót này mới là con số đáng lo, không phải accuracy.

**Tự kiểm tra:**

- Test accuracy ≥ 0,90. Số của bạn khớp bản trên nếu dùng cùng seed và cùng cách chia.
- Precision, recall, F1 tự tính khớp `sklearn` đến 4 chữ số.
- `standardize` chỉ gọi `.mean()` và `.std()` trên `X_tr`. Tìm trong file: không có dòng nào tính μ từ `X_va` hay `X_te`.
- `loss_logreg.png` đi xuống đơn điệu từ 0,53 về khoảng 0,06.

**Thí nghiệm thêm: loss ban đầu và ngưỡng quyết định.** Hai việc nhỏ, làm ngay sau khi `logreg.py` chạy được.

1. Kiểm tra miễn phí: với w = 0, b = 0, mọi mẫu có p = 0,5, nên loss ban đầu phải bằng ln 2 ≈ 0,6931. Lệch con số này là có lỗi trước cả khi train, thường do công thức BCE sai: thiếu dấu trừ (ra −0,693), dùng log10 (ra 0,301), dùng sum thay mean (ra 236,4), hoặc thiếu số hạng (1 − y) (ra 0,256).
2. Ngưỡng 0,5 không bắt buộc. Thử 0,3; 0,5; 0,7 và xem precision, recall đổi thế nào. Ngưỡng là một siêu tham số, nên chỉ đo trên val. Test vẫn chưa đụng tới.

```python
# threshold_val.py — kiểm tra loss ban đầu và thử ngưỡng quyết định trên VAL
import numpy as np
from logreg import load_split, standardize, bce, train, predict, metrics

X_tr, y_tr, X_va, y_va, X_te, y_te = load_split()
Xs_tr, Xs_va, Xs_te = standardize(X_tr, X_va, X_te)

# 1) Phép kiểm tra miễn phí: w = 0, b = 0 thì p = 0,5 cho mọi mẫu, loss = ln 2
w0 = np.zeros(Xs_tr.shape[1])
print(f"loss ban đầu = {bce(Xs_tr, y_tr, w0, 0.0):.4f}   ln 2 = {np.log(2):.4f}")

# 2) Train như bước 3, rồi đổi ngưỡng — CHỈ đo trên val, không đụng test
w, b, _ = train(Xs_tr, y_tr, lr=0.1, steps=1000)
for t in [0.3, 0.5, 0.7]:
    r = metrics(y_va, predict(Xs_va, w, b, threshold=t))
    print(f"ngưỡng {t}: precision={r['prec']:.4f} recall={r['rec']:.4f} "
          f"[TP={r['tp']} FP={r['fp']} FN={r['fn']}]")
```

**Chạy:** `python threshold_val.py`

**Kết quả kỳ vọng** (đã chạy thật, seed 0):

```
loss ban đầu = 0.6931   ln 2 = 0.6931
ngưỡng 0.3: precision=0.9737 recall=0.9737 [TP=37 FP=1 FN=1]
ngưỡng 0.5: precision=1.0000 recall=0.9211 [TP=35 FP=0 FN=3]
ngưỡng 0.7: precision=1.0000 recall=0.9211 [TP=35 FP=0 FN=3]
```

Đọc kết quả: hạ ngưỡng từ 0,5 xuống 0,3 bắt thêm 2 ca ác tính (FN từ 3 còn 1). Cái giá là 1 ca lành bị báo nhầm (FP từ 0 lên 1). Với sàng lọc ung thư, đổi 1 báo nhầm lấy 2 ca không bị bỏ sót thường là đáng. Ngưỡng 0,7 không đổi gì vì mọi ca model đã báo ác tính đều có p trên 0,7. Nếu hạ ngưỡng mà recall giảm, hãy kiểm tra lại dòng đảo nhãn `y = 1 - y`.

### Bước 4 — Thêm L2 và chọn λ theo val (phần d)

**Mục tiêu:** train lại với 5 giá trị λ. Lập bảng accuracy train/val. Chọn λ có val accuracy cao nhất. Chỉ sau khi chọn xong mới chạy test, và chỉ chạy một lần.

Công thức giống Bài giảng 2: J\_reg = J + (λ/2)·‖w‖², gradient theo w cộng thêm λ·w, không phạt b. Hai dòng này đã nằm sẵn trong `bce` và `gradient` của `logreg.py`. File mới chỉ cần vòng lặp qua λ.

```python
# logreg_l2.py — thêm L2, chọn λ theo val
import numpy as np
from logreg import load_split, standardize, train, predict, metrics

LAMS = [0.0, 0.001, 0.01, 0.1, 1.0]

if __name__ == "__main__":
    X_tr, y_tr, X_va, y_va, X_te, y_te = load_split()
    Xs_tr, Xs_va, Xs_te = standardize(X_tr, X_va, X_te)

    print("lambda  train_acc  val_acc  ||w||")
    rows = []
    for lam in LAMS:
        w, b, _ = train(Xs_tr, y_tr, lr=0.1, steps=1000, lam=lam)
        acc_tr = metrics(y_tr, predict(Xs_tr, w, b))["acc"]
        acc_va = metrics(y_va, predict(Xs_va, w, b))["acc"]
        rows.append((lam, acc_tr, acc_va, w, b))
        print(f"{lam:<7} {acc_tr:.4f}     {acc_va:.4f}   {np.linalg.norm(w):.3f}")

    # Chọn λ có val acc cao nhất; hoà thì lấy λ lớn hơn (model đơn giản hơn)
    best = max(rows, key=lambda r: (r[2], r[0]))
    lam, _, _, w, b = best
    r = metrics(y_te, predict(Xs_te, w, b))
    print(f"chọn lambda = {lam} theo val")
    print(f"test (chỉ chạy MỘT lần): acc={r['acc']:.4f} precision={r['prec']:.4f} "
          f"recall={r['rec']:.4f} F1={r['f1']:.4f}")
```

**Chạy:** `python logreg_l2.py`

**Kết quả kỳ vọng** (đã chạy thật, seed 0):

```
lambda  train_acc  val_acc  ||w||
0.0     0.9853     0.9735   3.269
0.001   0.9853     0.9735   3.129
0.01    0.9795     0.9735   2.323
0.1     0.9677     0.9558   1.108
1.0     0.9296     0.9381   0.440
chọn lambda = 0.01 theo val
test (chỉ chạy MỘT lần): acc=0.9652 precision=1.0000 recall=0.9167 F1=0.9565
```

Đọc kết quả: λ càng lớn, ‖w‖ càng nhỏ, từ 3,27 xuống 0,44. Train accuracy giảm dần vì model bị "trói tay". Ba giá trị λ đầu hoà nhau trên val (0,9735). Quy tắc hoà chọn λ lớn nhất trong nhóm, tức 0,01, vì model đơn giản hơn thường chịu dữ liệu mới tốt hơn. Đến λ = 1, cả train lẫn val đều tụt: đó là underfitting.

Với bộ dữ liệu này, model không có L2 đã ít overfit. Khoảng cách train–val chỉ 1,2 điểm phần trăm. Vì thế L2 không làm test tăng. Đây là kết quả bình thường, không phải lỗi. Điều cần học ở bước này là quy trình: chọn bằng val, báo cáo bằng test.

**Tự kiểm tra:**

- Cột ‖w‖ giảm đơn điệu khi λ tăng.
- Trong file, `y_te` chỉ xuất hiện ở dòng tính test cuối cùng, sau khi đã chọn λ.
- Đổi `best` sang chọn theo train accuracy. Bạn sẽ luôn ra λ nhỏ nhất (0, hoặc 0,001 nếu giữ quy tắc hoà, vì hai giá trị này hoà nhau trên train). Giải thích vì sao cách chọn này sai.

### Nếu bị kẹt

**`linreg.py`**

- Sai khác gradient cỡ 0,5 hoặc gấp đôi: quên thừa số 2/m, hoặc viết `y - y_hat` thay vì `y_hat - y`.
- Lỗi shape `(100,100)`: `y` có shape `(100, 1)` thay vì `(100,)`. Kiểm tra bằng `print(y.shape)`.
- w không khớp `lstsq`: cập nhật `w` xong rồi mới tính gradient cho `b`. Phải tính cả hai gradient trước, rồi cập nhật cùng lúc.

**`lr_compare.py`**

- Cả 4 đường đều hội tụ: dữ liệu của bạn khác (x không nằm trong \[0, 2\]), nên ngưỡng khác 0,41. Thử lr = 1.
- Hình trống hoặc chỉ có một đường: quên `plt.yscale("log")` nên đường phân kỳ ép phẳng các đường còn lại.

**`logreg.py`**

- Test accuracy dưới 0,90 (bản mẫu bỏ chuẩn hoá ra 0,896) và loss nhảy qua lại giữa 2,3 và 3,0: quên chuẩn hoá. Các cột gốc có giá trị tới hàng nghìn.
- Loss ra `nan`: thiếu `np.clip` trong `bce`, nên gặp `log(0)`.
- Precision và recall đổi chỗ so với bản mẫu: quên `y = 1 - y`, nên lớp dương đang là lành tính.
- Accuracy cao bất thường trên val/test: có thể bạn tính μ, σ trên toàn bộ `X`. Đó là rò rỉ dữ liệu.

**`logreg_l2.py`**

- ‖w‖ không đổi khi λ đổi: quên truyền `lam` vào `train`, hoặc `gradient` thiếu `+ lam * w`.
- Phạt cả `b`: không sai nhiều về số, nhưng trái quy ước của bài giảng. Chỉ phạt `w`.

### Tiêu chí đạt

| Hạng mục | Đạt khi |
| --- | --- |
| `linreg.py` | Sai khác gradient < 1e-6; w, b khớp `lstsq` đến 3 chữ số (2,967 và 1,996); có `loss_linreg.png` |
| `lr_compare.py` | 4 đường trên một hình; chỉ đúng lr phân kỳ (0,5); nêu được vì sao 0,4 chậm hơn 0,1 |
| `logreg.py` | Test accuracy ≥ 0,90; μ, σ chỉ từ train; precision, recall, F1 khớp sklearn |
| `logreg_l2.py` | Bảng 5 dòng λ × train/val; λ chọn theo val; test chạy một lần sau khi chọn |
| README | Có đủ bảng số đo và câu trả lời dưới đây |

### Bước 5 — README

`README.md` gồm các mục sau:

1. **Máy và môi trường:** PC hay Mac, phiên bản Python, numpy, scikit-learn.
2. **Hồi quy (a):** w, b của gradient descent và của `lstsq`; chèn `loss_linreg.png`; một câu vì sao loss tối ưu không bằng 0.
3. **Learning rate (b):** chèn `lr_compare.png`; bảng 4 dòng lr × loss sau 10 bước, loss sau 100 bước, kết luận.
4. **Logistic (c):** bảng 3 dòng train/val/test × accuracy, precision, recall, F1; một câu so với baseline.
5. **L2 (d):** bảng 5 dòng λ × train acc, val acc, ‖w‖; λ đã chọn và lý do; kết quả test cuối.
6. **Trả lời 3 câu:** vì sao μ, σ chỉ lấy từ train; vì sao không chọn λ theo test; với bài toán ung thư, nên ưu tiên precision hay recall.
7. **Chỗ còn chưa hiểu:** 1–3 gạch đầu dòng, mang đi hỏi ở buổi review.

Mẫu bảng cho mục 4, điền bằng số của bạn (số dưới đây là bản lời giải):

```markdown
| Tập  | Accuracy | Precision | Recall | F1     |
|-------|----------|-----------|--------|--------|
| train | 0.9853   | 0.9919    | 0.9683 | 0.9799 |
| val   | 0.9735   | 1.0000    | 0.9211 | 0.9589 |
| test  | 0.9652   | 1.0000    | 0.9167 | 0.9565 |
```

## Bài tập có lời giải

Mười ba bài, từ dễ đến khó. Làm trên giấy trước, máy tính bỏ túi được phép. Bài 6, Bài 7, Bài 8, Bài 9, Bài 10, Bài 11 và Bài 13 có thêm phần code NumPy hoặc scikit-learn, chạy trên CPU. Chỉ xem lời giải sau khi đã có đáp số của mình. Mọi con số trong lời giải đã được kiểm lại bằng code. Ký hiệu giống hai bài giảng: J là loss trung bình, α là learning rate, e = ŷ − y là sai số.

### Bài 1 (Dễ) — Khung 4 ô và MSE tính tay

Dữ liệu 3 điểm: (1, 3), (2, 5), (4, 9). Model ŷ = wx + b, khởi tạo w = 1, b = 1. (a) Tính dự đoán, sai số và MSE. (b) Trong vòng lặp `for step in range(500): y_hat = X @ w + b; loss = np.mean((y_hat - y) ** 2); w -= lr * grad_w`, mỗi phần thuộc ô nào trong 4 ô dữ liệu, model, loss, optimizer?

**Lời giải.**

1. ŷ = 1 × (1, 2, 4) + 1 = (2, 3, 5).
2. Sai số e = ŷ − y = (2 − 3, 3 − 5, 5 − 9) = (−1, −2, −4).
3. Bình phương: (1, 4, 16), tổng 21. MSE = 21 / 3 = 7.
4. `X`, `y` là ô dữ liệu. `y_hat = X @ w + b` là ô model. `np.mean((y_hat - y) ** 2)` là ô loss. `w -= lr * grad_w` là ô optimizer. `range(500)` là số bước, một siêu tham số của quá trình train.

Chú ý: điểm sai 4 đơn vị đóng góp 16 trong tổng 21. MSE bị chi phối bởi điểm sai nhiều nhất.

### Bài 2 (Dễ) — Một bước gradient descent tính tay

Tiếp Bài 1. (a) Tính ∂J/∂w và ∂J/∂b. (b) Đi một bước với α = 0,05. (c) Tính MSE mới. Dữ liệu thật ra nằm trên y = 2x + 1. Bước này có đi đúng hướng không?

**Lời giải.**

1. Σ eᵢxᵢ = (−1) × 1 + (−2) × 2 + (−4) × 4 = −1 − 4 − 16 = −21. ∂J/∂w = (2/3) × (−21) = −14.
2. Σ eᵢ = −7. ∂J/∂b = (2/3) × (−7) ≈ −4,667.
3. w mới = 1 − 0,05 × (−14) = 1,7. b mới = 1 − 0,05 × (−4,667) ≈ 1,233.
4. ŷ mới = 1,7 × (1, 2, 4) + 1,233 ≈ (2,933; 4,633; 8,033). Sai số ≈ (−0,067; −0,367; −0,967).
5. Bình phương ≈ (0,0044; 0,1344; 0,9344). MSE ≈ 1,0733 / 3 ≈ 0,358.

Loss giảm từ 7 xuống 0,358 sau một bước. Cả hai gradient âm nên w và b đều tăng. w đi từ 1 lên 1,7, về phía 2. b đi từ 1 lên 1,233, tạm vượt quá 1, các bước sau sẽ kéo lại.

```latex
\frac{\partial J}{\partial w} = \frac{2}{m} \sum_{i=1}^{m} e_i x_i, \qquad \frac{\partial J}{\partial b} = \frac{2}{m} \sum_{i=1}^{m} e_i, \qquad w \leftarrow w - \alpha \frac{\partial J}{\partial w}
```

### Bài 3 (Dễ) — Đếm bước: batch, mini-batch, epoch

Tập train có m = 1.000 mẫu. Train 10 epoch. (a) Với batch size 64, mỗi epoch có bao nhiêu bước? Batch cuối có bao nhiêu mẫu? (b) Tổng số bước cập nhật với batch 64, full-batch và SGD thuần (batch 1)? (c) Vì sao đường loss của mini-batch có răng cưa còn full-batch thì mượt?

**Lời giải.**

1. 1.000 / 64 = 15,6. Có 15 batch đủ 64 mẫu (960 mẫu) và 1 batch cuối 40 mẫu. Mỗi epoch 16 bước.
2. Batch 64: 10 × 16 = 160 bước. Full-batch: 10 × 1 = 10 bước. SGD: 10 × 1.000 = 10.000 bước. Cùng số lần nhìn dữ liệu, số lần cập nhật chênh nhau 1.000 lần.
3. Mỗi mini-batch là một "muỗng nếm" khác nhau, nên gradient của nó chỉ là ước lượng có nhiễu của gradient thật. Loss đo trên từng batch cũng dao động theo batch. Full-batch dùng đúng một gradient thật mỗi bước, nên đường loss mượt.

### Bài 4 (Dễ) — Chẩn đoán underfit, overfit và vai trò của ba tập

Ba model cho MSE như sau. A: train 0,30, val 0,32. B: train 0,05, val 0,06. C: train 0,002, val 0,85. (a) Chẩn đoán từng model. (b) Bạn chọn model nào, dựa trên tập nào? (c) Bạn của bạn đề nghị "chọn model có điểm test cao nhất cho chắc". Sai ở đâu?

**Lời giải.**

1. A: cả train và val đều cao, gần nhau. Underfitting, model quá đơn giản.
2. B: cả hai thấp và gần nhau. Khớp tốt.
3. C: train gần 0 nhưng val cao gấp 425 lần (0,85 / 0,002). Overfitting, model học thuộc cả nhiễu.
4. Chọn B, dựa trên val. Train không dùng được vì C luôn thắng ở train.
5. Test chỉ dùng một lần ở cuối để báo cáo. Chọn model bằng test là biến test thành một tập val thứ hai. Con số test cuối khi đó cao giả, như ví dụ 20 cấu hình ở Bài giảng 2.

### Bài 5 (Vừa) — Chuẩn hoá z-score và rò rỉ dữ liệu

Diện tích 4 căn nhà trong tập train: 40, 60, 80, 120 m². (a) Tính μ, σ (chia cho m, như np.std mặc định) và z-score của 4 căn. (b) Một căn mới ở tập test có diện tích 100 m². z của nó là bao nhiêu? (c) Nếu tính μ, σ trên cả 5 căn thì sao?

**Lời giải.**

1. μ = (40 + 60 + 80 + 120) / 4 = 75.
2. Độ lệch: (−35, −15, 5, 45). Bình phương: (1.225, 225, 25, 2.025), tổng 3.500. σ = √(3.500 / 4) = √875 ≈ 29,58.
3. z = (x − 75) / 29,58 ≈ (−1,183; −0,507; 0,169; 1,521). Trung bình 0, độ lệch chuẩn 1.
4. Căn test dùng μ, σ của train: z = (100 − 75) / 29,58 ≈ 0,845.
5. Tính trên cả 5 căn: μ = 80, σ ≈ 28,28. Đây là rò rỉ dữ liệu: thông tin của căn test đã lọt vào bước tiền xử lý. Lúc dùng thật, bạn không biết trước dữ liệu tương lai. Vì vậy phải lưu μ = 75, σ = 29,58 từ train và áp dụng y nguyên cho mọi dữ liệu mới.

```latex
z = \frac{x - \mu_{\text{train}}}{\sigma_{\text{train}}}
```

### Bài 6 (Vừa) — Một bước gradient descent dạng vector, hai đặc trưng

Ba mẫu, hai đặc trưng. X có các hàng (1, 2), (2, 0), (0, 1); y = (4, 2, 1). Khởi tạo w = (0, 0), b = 0, α = 0,1. (a) Tính loss ban đầu. (b) Tính ∇w J bằng công thức (2/m) Xᵀe và kiểm tra shape. (c) Cập nhật và tính loss mới.

**Lời giải.**

1. ŷ = (0, 0, 0), e = (−4, −2, −1). MSE = (16 + 4 + 1) / 3 = 7.
2. Xᵀe: cột đặc trưng 1 là (1, 2, 0), nên 1 × (−4) + 2 × (−2) + 0 × (−1) = −8. Cột đặc trưng 2 là (2, 0, 1), nên 2 × (−4) + 0 + 1 × (−1) = −9.
3. ∇w J = (2/3) × (−8, −9) ≈ (−5,333; −6). Shape: Xᵀ (2, 3) nhân e (3,) ra (2,), đúng bằng shape của w. ∂J/∂b = (2/3) × (−7) ≈ −4,667.
4. w = (0, 0) − 0,1 × (−5,333; −6) ≈ (0,533; 0,6). b ≈ 0,467.
5. ŷ mới ≈ (0,533 + 1,2 + 0,467; 1,067 + 0,467; 0,6 + 0,467) = (2,2; 1,533; 1,067). Sai số ≈ (−1,8; −0,467; 0,067). MSE ≈ (3,24 + 0,218 + 0,0044) / 3 ≈ 1,154.

Kiểm tra bằng code:

```python
import numpy as np
X = np.array([[1.0, 2.0], [2.0, 0.0], [0.0, 1.0]])
y = np.array([4.0, 2.0, 1.0])
w, b, lr, m = np.zeros(2), 0.0, 0.1, len(y)

err = X @ w + b - y
grad_w = 2 / m * X.T @ err          # shape (2,) — cùng shape với w
grad_b = 2 / m * err.sum()
print("loss trước:", np.mean(err ** 2), "| grad_w:", grad_w.round(4), "| grad_b:", round(grad_b, 4))
w, b = w - lr * grad_w, b - lr * grad_b
print("w:", w.round(4), "b:", round(b, 4), "| loss sau:", round(np.mean((X @ w + b - y) ** 2), 4))
```

Kết quả (đã chạy, numpy 2.x):

```text
loss trước: 7.0 | grad_w: [-5.3333 -6.    ] | grad_b: -4.6667
w: [0.5333 0.6   ] b: 0.4667 | loss sau: 1.1541
```

### Bài 7 (Vừa) — Đọc đường loss để chẩn đoán learning rate

Train hồi quy trên đúng dữ liệu lab buổi 1 (100 điểm, x trong \[0, 2\]) bằng full-batch GD với 4 learning rate. MSE ở một số bước:

| lr | Bước 0 | 1 | 2 | 5 | 10 | 20 | 50 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0,001 | 31,04 | 30,74 | 30,44 | 29,58 | 28,19 | 25,61 | 19,21 |
| 0,1 | 31,04 | 8,454 | 2,432 | 0,2828 | 0,2396 | 0,2375 | 0,2354 |
| 0,38 | 31,04 | 21,85 | 15,4 | 5,476 | 1,127 | 0,2609 | 0,235 |
| 0,45 | 31,04 | 42,84 | 59,17 | 156,3 | 790,9 | 20.300 | 3,44 × 10⁸ |

(a) Chẩn đoán từng dòng. (b) Vì sao lr = 0,38 lớn gấp gần 4 lần 0,1 mà 10 bước đầu lại chậm hơn? (c) Bạn chọn giá trị nào?

**Lời giải.**

1. 0,001: quá nhỏ. Loss giảm đều nhưng sau 50 bước vẫn 19,2, còn xa mức nhiễu 0,235.
2. 0,1: vừa. Loss rơi nhanh, đến bước 10 đã nằm ngang gần mức nhiễu.
3. 0,38: hơi lớn, sát ngưỡng phân kỳ 0,41 của bài giảng. Loss vẫn giảm nhưng chậm lúc đầu.
4. 0,45: quá lớn. Loss tăng theo cấp số nhân, chạy thêm sẽ ra inf rồi nan.
5. Lý do của (b): loss có một hướng dốc (độ cong khoảng 4,84) và một hướng thoải (khoảng 0,30). Theo hướng dốc, mỗi bước nhân khoảng cách đến đáy với 1 − α × 4,84. Với α = 0,1 hệ số là 0,52, co nhanh. Với α = 0,38 hệ số là −0,84: tham số nhảy qua nhảy lại hai bên đáy, mỗi lần chỉ gần thêm 16%. Theo hướng thoải thì 0,38 lại nhanh hơn, nên đến bước 50 nó bắt kịp (0,2350 so với 0,2354).
6. Chọn 0,1: nhanh và an toàn. 0,38 quá sát ngưỡng. Dữ liệu thay đổi một chút là có thể phân kỳ.

Code tạo bảng:

```python
import numpy as np
np.seterr(all="ignore")

rng = np.random.default_rng(0)                 # đúng dữ liệu lab buổi 1
m = 100
x = rng.uniform(0, 2, size=m)
y = 3 * x + 2 + rng.normal(0, 0.5, size=m)

def curve(lr, steps=50):
    w, b, L = 0.0, 0.0, []
    for t in range(steps + 1):
        err = w * x + b - y
        L.append(np.mean(err ** 2))
        w, b = w - lr * 2 * np.mean(err * x), b - lr * 2 * np.mean(err)
    return L

print("lr     bước: 0      1      2      5      10     20     50")
for lr in [0.001, 0.1, 0.38, 0.45]:
    L = curve(lr)
    print(f"{lr:<6}", " ".join(f"{L[i]:<6.4g}" for i in [0, 1, 2, 5, 10, 20, 50]))
```

Kết quả (đã chạy, numpy 2.x):

```text
lr     bước: 0      1      2      5      10     20     50
0.001  31.04  30.74  30.44  29.58  28.19  25.61  19.21 
0.1    31.04  8.454  2.432  0.2828 0.2396 0.2375 0.2354
0.38   31.04  21.85  15.4   5.476  1.127  0.2609 0.235 
0.45   31.04  42.84  59.17  156.3  790.9  2.03e+04 3.438e+08
```

### Bài 8 (Vừa) — BCE và một bước gradient logistic

Ba mẫu một đặc trưng: x = (−1, 0, 2), y = (0, 1, 1). Model p = σ(wx + b), khởi tạo w = 1, b = 0. (a) Tính p và BCE trung bình. (b) Tính dJ/dw, dJ/db bằng công thức (p − y)x. (c) Đi một bước với learning rate 1, tính loss mới. (d) Kiểm tra gradient bằng sai phân.

**Lời giải.**

1. z = (−1, 0, 2). p = (σ(−1), σ(0), σ(2)) ≈ (0,2689; 0,5; 0,8808).
2. Mẫu 1 có y = 0 nên loss = −ln(1 − 0,2689) ≈ 0,3133. Mẫu 2: −ln 0,5 ≈ 0,6931. Mẫu 3: −ln 0,8808 ≈ 0,1269. J ≈ (0,3133 + 0,6931 + 0,1269) / 3 ≈ 0,3778.
3. p − y ≈ (0,2689; −0,5; −0,1192).
4. dJ/dw = \[0,2689 × (−1) + (−0,5) × 0 + (−0,1192) × 2\] / 3 = (−0,2689 − 0,2384) / 3 ≈ −0,1691.
5. dJ/db = (0,2689 − 0,5 − 0,1192) / 3 ≈ −0,1168.
6. w = 1 − (−0,1691) = 1,1691. b = 0 − (−0,1168) = 0,1168. p mới ≈ (0,2588; 0,5292; 0,9209). J mới ≈ 0,3394, giảm từ 0,3778.

Mẫu 2 (x = 0) không đóng góp gì vào dJ/dw nhưng đóng góp nhiều nhất vào dJ/db. Gradient của wⱼ luôn tỉ lệ với xⱼ.

```latex
\frac{\partial J}{\partial w_j} = \frac{1}{m} \sum_{i=1}^{m} (p_i - y_i)\, x_{ij}, \qquad \frac{\partial J}{\partial b} = \frac{1}{m} \sum_{i=1}^{m} (p_i - y_i)
```

```python
import numpy as np

sigmoid = lambda z: 1 / (1 + np.exp(-z))
x = np.array([-1.0, 0.0, 2.0])
y = np.array([0.0, 1.0, 1.0])

def J(w, b):                                   # BCE trung bình
    p = sigmoid(w * x + b)
    return np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p)))

w, b = 1.0, 0.0
p = sigmoid(w * x + b)
dw, db = np.mean((p - y) * x), np.mean(p - y)  # công thức (p - y) x
h = 1e-6                                       # sai phân trung tâm để kiểm
num_dw = (J(w + h, b) - J(w - h, b)) / (2 * h)
num_db = (J(w, b + h) - J(w, b - h)) / (2 * h)
print("p =", p.round(4), "| J =", round(J(w, b), 4))
print(f"công thức: dw={dw:.6f} db={db:.6f}")
print(f"sai phân : dw={num_dw:.6f} db={num_db:.6f}")
w, b = w - 1.0 * dw, b - 1.0 * db
print(f"sau 1 bước: w={w:.4f} b={b:.4f} J={J(w, b):.4f}")
```

Kết quả (đã chạy, numpy 2.x):

```text
p = [0.2689 0.5    0.8808] | J = 0.3778
công thức: dw=-0.169116 db=-0.116754
sai phân : dw=-0.169116 db=-0.116754
sau 1 bước: w=1.1691 b=0.1168 J=0.3394
```

### Bài 9 (Vừa) — Ma trận nhầm lẫn, precision, recall, F1

Hộp thư có 1.000 email, 100 email là spam (lớp dương). Bộ lọc A đánh dấu 120 email là spam, trong đó 90 đúng. Bộ lọc B đánh dấu 75 email, trong đó 70 đúng. (a) Lập ma trận nhầm lẫn cho từng bộ lọc. (b) Tính accuracy, precision, recall, F1. (c) Một bộ lọc "lười" không chặn gì có accuracy bao nhiêu? (d) Bạn chọn bộ lọc nào cho hộp thư công việc?

**Lời giải.**

1. A: TP = 90, FP = 120 − 90 = 30, FN = 100 − 90 = 10, TN = 900 − 30 = 870.
2. B: TP = 70, FP = 5, FN = 30, TN = 895.
3. Kết quả tính:

| Bộ lọc | Accuracy | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| A | (90 + 870) / 1.000 = 0,960 | 90 / 120 = 0,750 | 90 / 100 = 0,900 | 0,818 |
| B | (70 + 895) / 1.000 = 0,965 | 70 / 75 ≈ 0,933 | 70 / 100 = 0,700 | 0,800 |
| Lười | 900 / 1.000 = 0,900 | 0 (không chặn gì) | 0 | 0 |

4. F1 của A: 2 × 0,75 × 0,9 / (0,75 + 0,9) = 1,35 / 1,65 ≈ 0,818.
5. Bộ lọc lười đạt 90% accuracy mà vô dụng. Accuracy của A và B chỉ hơn nó 6 và 6,5 điểm phần trăm.
6. Hộp thư công việc: chặn nhầm một email thật (FP) đắt hơn để lọt một spam. Chọn B, precision 0,933: 30 email thật bị chặn nhầm của A là quá nhiều. F1 của hai bộ lọc gần nhau, nên quyết định phải dựa vào loại lỗi nào đắt hơn.

Kiểm tra bằng scikit-learn:

```python
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, accuracy_score

y_true = np.array([1] * 100 + [0] * 900)
def build(tp, fp):
    fn, tn = 100 - tp, 900 - fp
    return np.array([1] * tp + [0] * fn + [1] * fp + [0] * tn)

for name, (tp, fp) in {"A": (90, 30), "B": (70, 5), "lười": (0, 0)}.items():
    y_pred = build(tp, fp)
    tn_, fp_, fn_, tp_ = confusion_matrix(y_true, y_pred).ravel()
    p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, average="binary", zero_division=0)
    print(f"{name:4s} TP={tp_} FP={fp_} FN={fn_} TN={tn_}  acc={accuracy_score(y_true, y_pred):.3f}  P={p:.3f}  R={r:.3f}  F1={f:.3f}")
```

Kết quả (đã chạy, scikit-learn 1.9):

```text
A    TP=90 FP=30 FN=10 TN=870  acc=0.960  P=0.750  R=0.900  F1=0.818
B    TP=70 FP=5 FN=30 TN=895  acc=0.965  P=0.933  R=0.700  F1=0.800
lười TP=0 FP=0 FN=100 TN=900  acc=0.900  P=0.000  R=0.000  F1=0.000
```

Chú ý thứ tự `ravel()` của scikit-learn là TN, FP, FN, TP, ngược với cách nhiều người viết tay.

### Bài 10 (Khó) — Tính ngưỡng learning rate từ độ cong

Dữ liệu 3 điểm của bài giảng: x = (1, 2, 3), y = (5, 8, 11). MSE theo (w, b) là một cái bát. Độ cong của nó là ma trận H (Hessian, ma trận đạo hàm bậc hai). (a) Tính H. (b) Tính hai trị riêng của H và ngưỡng 2 / λ\_max. (c) Kiểm chứng bằng code với α = 0,05; 0,17; 0,19.

**Lời giải.**

1. Đạo hàm bậc hai của J theo w là (2/m) Σ xᵢ² = (2/3) × 14 ≈ 9,333. Theo b là (2/m) × m = 2. Đạo hàm chéo là (2/m) Σ xᵢ = (2/3) × 6 = 4.
2. H có hàng (9,333; 4) và (4; 2). Vết (tổng đường chéo) = 11,333. Định thức = 9,333 × 2 − 4 × 4 = 2,667.
3. Trị riêng của ma trận 2 × 2: λ = \[vết ± √(vết² − 4 × định thức)\] / 2 = \[11,333 ± √(128,44 − 10,67)\] / 2 = (11,333 ± 10,852) / 2. Ra λ\_max ≈ 11,093 và λ\_min ≈ 0,240.
4. Ngưỡng α < 2 / 11,093 ≈ 0,180. Theo hướng dốc nhất, mỗi bước nhân khoảng cách đến đáy với 1 − α × λ\_max. Hệ số này có trị tuyệt đối vượt 1 khi α vượt ngưỡng.
5. Tỉ số λ\_max / λ\_min ≈ 46: bát rất dẹt. Đây chính là thung lũng hẹp của mục chuẩn hoá. Đặc trưng x không có trung bình 0 nên w và b dính nhau.

```latex
H = \frac{2}{m} \begin{pmatrix} \sum x_i^2 & \sum x_i \\ \sum x_i & m \end{pmatrix}, \qquad \alpha < \frac{2}{\lambda_{\max}(H)}
```

```python
import numpy as np
np.seterr(all="ignore")

x = np.array([1.0, 2.0, 3.0]); y = np.array([5.0, 8.0, 11.0])
H = 2 / 3 * np.array([[np.sum(x**2), np.sum(x)], [np.sum(x), 3]])
lam = np.linalg.eigvalsh(H)
print("H =", H.round(4).tolist(), "| trị riêng:", lam.round(4), "| ngưỡng 2/λmax =", round(2 / lam.max(), 4))
for lr in [0.05, 0.17, 0.19]:
    w, b, out = 0.0, 0.0, []
    for t in range(201):
        e = w * x + b - y
        if t in (0, 1, 5, 20, 200): out.append(f"{np.mean(e**2):.3g}")
        w, b = w - lr * 2 * np.mean(e * x), b - lr * 2 * np.mean(e)
    print(f"lr={lr:<5} loss bước 0/1/5/20/200:", " ".join(out))
```

Kết quả (đã chạy, numpy 2.x):

```text
H = [[9.3333, 4.0], [4.0, 2.0]] | trị riêng: [ 0.2404 11.0929] | ngưỡng 2/λmax = 0.1803
lr=0.05  loss bước 0/1/5/20/200: 70 13.9 0.0628 0.0287 0.00037
lr=0.17  loss bước 0/1/5/20/200: 70 54.9 20.8 0.556 2.63e-09
lr=0.19  loss bước 0/1/5/20/200: 70 85.9 195 4.18e+03 4.05e+19
```

0,17 nằm dưới ngưỡng nên vẫn hội tụ, dù chậm lúc đầu. 0,19 chỉ hơn ngưỡng một chút mà đã nổ. Với dữ liệu lab buổi 1, cùng cách tính cho ngưỡng khoảng 0,41, đúng con số bài giảng nêu.

### Bài 11 (Khó) — Chọn λ theo validation, báo cáo test một lần

Dữ liệu lấy từ sin(2πx) cộng nhiễu độ lệch chuẩn 0,2: 15 điểm train, 30 điểm val, 100 điểm test. Model là đa thức bậc 9, loss là MSE + (λ/2)‖w‖², không phạt hệ số tự do. (a) Quét λ trong {0; 10⁻⁶; …; 1}, in MSE train và val. (b) Chọn λ. (c) Báo cáo MSE test. Vì sao test cao hơn val?

**Lời giải.** Để nhanh, dùng nghiệm đóng thay cho gradient descent. Đặt gradient của loss có phạt bằng 0: (2/m) Aᵀ(Aw − y) + λw = 0, suy ra (AᵀA + (λm/2) I) w = Aᵀy. Kết quả giống hệt GD chạy đủ lâu.

```python
import numpy as np

rng = np.random.default_rng(7)
f = lambda x: np.sin(2 * np.pi * x)
def make(n):
    x = rng.uniform(0, 1, n)
    return x, f(x) + rng.normal(0, 0.2, n)
(x_tr, y_tr), (x_va, y_va), (x_te, y_te) = make(15), make(30), make(100)

deg = 9
def feats(x):
    return np.vander(x, deg + 1, increasing=True)      # [1, x, ..., x^9]

def fit(x, y, lam):
    # cực tiểu MSE + (lam/2)*||w||^2, không phạt hệ số tự do (cột 0)
    A, m = feats(x), len(y)
    I = np.eye(deg + 1); I[0, 0] = 0
    return np.linalg.solve(A.T @ A + lam * m / 2 * I, A.T @ y)

def mse(x, y, w):
    return np.mean((feats(x) @ w - y) ** 2)

lams = [0, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1]
print("lam     train    val")
res = []
for lam in lams:
    w = fit(x_tr, y_tr, lam)
    res.append((mse(x_va, y_va, w), lam))
    print(f"{lam:<7g} {mse(x_tr, y_tr, w):.4f}  {mse(x_va, y_va, w):.4f}")
best = min(res)[1]
w = fit(x_tr, y_tr, best)
print("chọn lam =", best, "| test MSE (chỉ chạy 1 lần) =", round(mse(x_te, y_te, w), 4))
```

Kết quả (đã chạy, numpy 2.x):

```text
lam     train    val
0       0.0108  0.6953
1e-06   0.0126  0.0634
1e-05   0.0128  0.0623
0.0001  0.0149  0.0712
0.001   0.0282  0.0980
0.01    0.0748  0.1778
0.1     0.1145  0.2656
1       0.2581  0.3192
chọn lam = 1e-05 | test MSE (chỉ chạy 1 lần) = 0.0808
```

1. Train MSE tăng đều theo λ. Nếu chọn theo train, bạn luôn chọn λ = 0, đúng model overfit nặng nhất (val 0,695).
2. Val có hình chữ U: cao ở λ = 0 (overfit), thấp nhất ở λ = 10⁻⁵ (0,0623), rồi tăng lại khi λ lớn (underfit). Chọn λ = 10⁻⁵.
3. Test MSE = 0,0808, cao hơn val. Lý do: λ được chọn vì nó cho val thấp nhất, nên val đã hơi "may mắn" một chút. Val chỉ có 30 điểm, nên sai số ngẫu nhiên của nó không nhỏ. Test chưa từng tham gia chọn lựa, nên 0,0808 mới là con số trung thực để báo cáo. Mức sàn là phương sai nhiễu 0,2² = 0,04.

### Bài 12 (Khó) — Liên hệ LLM: số bước, weight decay và chọn checkpoint

(a) Bài báo GPT-3 (2020) train khoảng 300 tỉ token với batch 3,2 triệu token. Tổng cộng bao nhiêu bước cập nhật? Loss ở bước 0 nên xấp xỉ bao nhiêu, với từ vựng 50.257 token? (b) AdamW co trọng số mỗi bước theo hệ số (1 − α × λ\_wd). Với α = 6 × 10⁻⁴ và λ\_wd = 0,1 giữ cố định, một trọng số không được gradient kéo lại sẽ còn bao nhiêu phần sau toàn bộ số bước ở (a)? (c) Bạn fine-tune một model nhỏ trên 4.800 ví dụ, batch 16, được loss theo epoch: train 1,20 / 0,85 / 0,52 / 0,21 và val 1,25 / 1,10 / 1,14 / 1,31. Mỗi epoch bao nhiêu bước? Nên giữ checkpoint nào?

**Lời giải.**

1. Số bước = 300 × 10⁹ / 3,2 × 10⁶ = 93.750 bước. Mỗi bước vẫn là đúng một lần w ← w − α × gradient như Bài 2, chỉ với hàng tỉ tham số.
2. Loss bước 0: model mới khởi tạo đoán gần đều, nên loss ≈ ln 50.257 ≈ 10,82. Nếu thấy lệch xa con số này, kiểm tra khởi tạo và dữ liệu trước khi train tiếp.
3. Hệ số co mỗi bước = 1 − 6 × 10⁻⁴ × 0,1 = 1 − 6 × 10⁻⁵. Sau 93.750 bước: (1 − 6 × 10⁻⁵)^93.750 ≈ e^(−5,625) ≈ 0,0036. Trọng số không được dữ liệu "cần đến" gần như bị xoá về 0. Đây là L2 của Bài giảng 2 ở quy mô LLM: chỉ trọng số được gradient kéo lại thường xuyên mới giữ được độ lớn. (Thực tế α thay đổi theo lịch warmup và cosin, nên con số chính xác khác, nhưng tinh thần giữ nguyên.)
4. Fine-tune: 4.800 / 16 = 300 bước mỗi epoch.
5. Khoảng cách val − train theo epoch: 0,05; 0,25; 0,62; 1,10. Train giảm đều, val chạm đáy 1,10 ở epoch 2 rồi tăng. Đây là hình dạng overfitting điển hình. Giữ checkpoint cuối epoch 2 (bước 600), đúng quy tắc dừng sớm.

Bài học: ba khái niệm của tuần này (đếm bước, L2 và hai đường loss) là ba con số đầu tiên một kỹ sư nhìn vào khi đọc log train LLM.

### Bài 13 (Vừa) — Biên quyết định và đổi ngưỡng

Logistic regression hai đặc trưng, w = (1, 1), b = −3. Bốn điểm: A = (1, 1), B = (2, 2), C = (1; 1,5), D = (0,5; 2). (a) Tính z, p của từng điểm và đoán lớp với ngưỡng 0,5. (b) Viết phương trình biên quyết định. (c) Hạ ngưỡng xuống 0,3. Biên mới là gì, điểm nào đổi lớp? (d) Vì sao C và D luôn được đoán giống nhau? (e) Chọn ngưỡng bằng tập nào?

**Lời giải.**

1. z = x₁ + x₂ − 3. A: z = −1, p ≈ 0,269. B: z = 1, p ≈ 0,731. C và D: z = −0,5, p ≈ 0,378. Với ngưỡng 0,5, chỉ B được đoán lớp 1.
2. p ≥ 0,5 khi và chỉ khi z ≥ 0. Biên là đường thẳng x₁ + x₂ = 3.
3. Tổng quát, p ≥ t khi và chỉ khi z ≥ ln(t / (1 − t)). Với t = 0,3: ln(0,3 / 0,7) ≈ −0,847. Biên mới là x₁ + x₂ ≈ 3 − 0,847 = 2,153, song song với biên cũ và dịch về phía lớp 0.
4. C và D có x₁ + x₂ = 2,5 > 2,153, nên cả hai đổi sang lớp 1. A (tổng 2) vẫn là lớp 0, B vẫn là lớp 1.
5. C và D nằm trên cùng đường x₁ + x₂ = 2,5, song song với biên. Mọi điểm trên một đường như vậy có cùng z, nên cùng p. Đổi ngưỡng chỉ dịch biên song song, không xoay nó. Muốn xoay biên phải train lại w.
6. Ngưỡng là một siêu tham số như α và λ, nên chọn trên val. Test chỉ dùng một lần để báo cáo (xem thí nghiệm ngưỡng ở Lab bước 3).

```latex
p \ge t \iff z = \mathbf{w}^\top \mathbf{x} + b \ge \ln \frac{t}{1 - t}
```

```python
import numpy as np

sigmoid = lambda z: 1 / (1 + np.exp(-z))
w, b = np.array([1.0, 1.0]), -3.0
P = np.array([[1.0, 1.0], [2.0, 2.0], [1.0, 1.5], [0.5, 2.0]])   # A, B, C, D

z = P @ w + b
p = sigmoid(z)
print("z =", z, "| p =", p.round(4))
for t in [0.5, 0.3]:
    z_cut = np.log(t / (1 - t))                  # p >= t  <=>  z >= ln(t / (1 - t))
    print(f"ngưỡng {t}: z >= {z_cut:+.4f}  <=>  x1 + x2 >= {-b + z_cut:.4f}  | đoán: {(p >= t).astype(int)}")
```

Kết quả (đã chạy, numpy 2.x):

```text
z = [-1.   1.  -0.5 -0.5] | p = [0.2689 0.7311 0.3775 0.3775]
ngưỡng 0.5: z >= +0.0000  <=>  x1 + x2 >= 3.0000  | đoán: [0 1 0 0]
ngưỡng 0.3: z >= -0.8473  <=>  x1 + x2 >= 2.1527  | đoán: [0 1 1 1]
```

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Loss tăng vọt rồi thành `inf`, `nan` sau vài chục bước | Learning rate vượt ngưỡng 2 / λ\_max | Giảm α khoảng 3 lần mỗi lần thử (Bài 7, Bài 10); in loss mỗi bước đầu |
| Loss giảm cực chậm dù α đã lớn nhất có thể | Đặc trưng thang đo khác nhau, thung lũng loss hẹp | Chuẩn hoá z-score từng cột (Bài 5) |
| Val tốt bất thường, dùng thật thì kém | μ, σ tính trên cả bộ dữ liệu, test rò rỉ vào train | Tính μ, σ chỉ trên train, lưu lại cho mọi dữ liệu mới |
| `ValueError: matmul: Input operand 1 has a mismatch in its core dimension 0` khi tính gradient | Dùng `X @ err` thay vì `X.T @ err` | Gradient luôn cùng shape với tham số: `X.T @ err` cho shape (n,) |
| Gradient lớn gấp m lần kết quả kiểm | Quên chia m khi loss là trung bình | `2 / m * X.T @ err` (MSE), `X.T @ (p - y) / m` (BCE) |
| Loss lúc tăng lúc giảm khó hiểu, kết quả đổi khi đổi thứ tự dòng code | Cập nhật w trước rồi mới tính gradient cho b | Tính cả hai gradient tại cùng điểm cũ, rồi mới cập nhật cả hai |
| BCE ra `nan`, cảnh báo `divide by zero in log` | p bằng đúng 0 hoặc 1 vì sigmoid bão hoà | `np.clip(p, 1e-12, 1 - 1e-12)`, hoặc tính loss từ logit như `F.binary_cross_entropy_with_logits` |
| Logistic regression học rất chậm khi đoán sai tự tin | Dùng MSE làm loss cho phân loại, gradient có thừa số p(1 − p) gần 0 | Dùng BCE: gradient gọn p − y |
| Accuracy 90–99% mà model không bắt được ca dương nào | Dữ liệu lệch lớp, model đoán toàn lớp đa số | Xem ma trận nhầm lẫn, precision, recall (Bài 9) |
| Precision và recall bị đổi chỗ khi tự tách ma trận | `confusion_matrix(...).ravel()` trả về TN, FP, FN, TP | Gán đúng `tn, fp, fn, tp = ...ravel()` |
| Chọn được λ = 0 và model overfit | Chọn λ theo train MSE | Chọn λ theo val, báo cáo test đúng một lần (Bài 11) |
| Điểm test cuối cao giả, model mới kém khi triển khai | Nhìn test nhiều lần để chỉnh model | Tách val riêng; test chỉ mở ở cuối |
| Loss tăng ngay từ bước đầu, kể cả với α rất nhỏ | Sai dấu khi cập nhật: w = w + lr \* grad | Luôn là w -= lr \* grad; chạy sanity\_linreg.py (Lab bước 1) để bắt lỗi dấu trước khi train |
| BCE ban đầu khác 0,693 khi w = 0, b = 0 | Công thức loss sai: thiếu dấu trừ, dùng log10, dùng sum thay mean, thiếu số hạng (1 − y) | In loss trước bước đầu; phải bằng ln 2 (Lab bước 3, thí nghiệm thêm) |
| Loss mini-batch dao động mạnh theo chu kỳ mỗi epoch | Không xáo trộn, dữ liệu đang xếp theo nhãn hoặc theo y; mỗi batch kéo model về một phía | Gọi lại rng.permutation(m) ở đầu mỗi epoch (Bài giảng 1, mục 6) |
| Sau chuẩn hoá, trung bình từng cột không bằng 0 | Quên axis=0: X.mean() trả về một số cho cả ma trận, X.mean(axis=1) lấy theo hàng | X.mean(axis=0), X.std(axis=0); kiểm tra mu.shape == (n,) |
| Model phân loại ra dự đoán kiểu 1,37 hay −0,3 | Mã hoá lớp thành số (chó = 0, mèo = 1, chim = 2) rồi làm hồi quy MSE; model hiểu nhầm "mèo nằm giữa chó và chim" | Dùng phân loại: sigmoid + BCE cho 2 lớp, softmax + cross-entropy cho nhiều lớp (Bài giảng 2, mục 1) |

## Câu hỏi tự kiểm tra

Mười hai câu, từ dễ đến khó. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Mọi con số đã kiểm lại bằng Python và NumPy. MSE dùng quy ước (1/m) Σ (ŷ − y)² của bài giảng, không có hệ số 1/2.

### Câu 1. Bốn ô của khung train là gì? Với w = 2, b = 1 và ba điểm (1, 4), (2, 5), (3, 8), tính dự đoán và MSE.

**Đáp án mẫu.** Bốn ô là dữ liệu, model, loss và optimizer. Ở đây dữ liệu là ba cặp (x, y), model là ŷ = wx + b, loss là MSE, optimizer là gradient descent. Dự đoán ŷ = (3, 5, 7), sai số ŷ − y = (−1, 0, −1). Bình phương được (1, 0, 1), tổng 2, nên MSE = 2 / 3 ≈ 0,667. Với LLM, bốn ô vẫn vậy: văn bản, Transformer, cross-entropy, AdamW.

### Câu 2. Tiếp Câu 1: tính ∂J/∂w, ∂J/∂b rồi đi một bước gradient descent với α = 0,1. Nếu X có shape (569, 30) thì gradient theo w có shape gì?

**Đáp án mẫu.** ∂J/∂w = (2/3) × Σ eᵢxᵢ = (2/3) × (−1 − 3) ≈ −2,667. ∂J/∂b = (2/3) × (−2) ≈ −1,333. Cập nhật cùng lúc: w = 2 + 0,1 × 2,667 ≈ 2,267 và b = 1 + 0,1 × 1,333 ≈ 1,133; MSE giảm từ 0,667 xuống 0,270. Với X shape (569, 30), gradient (2/m) Xᵀ @ e có shape (30,), đúng bằng shape của w. Quy tắc vàng: gradient luôn cùng shape với tham số.

### Câu 3. Có 1.000 mẫu, batch size 32. Một epoch có bao nhiêu bước cập nhật? 10 epoch có bao nhiêu bước? Vì sao LLM không dùng full-batch?

**Đáp án mẫu.** 1.000 / 32 = 31,25, nên mỗi epoch có 32 bước: 31 batch đủ 32 mẫu và một batch cuối 8 mẫu. 10 epoch là 320 bước. Full-batch chỉ cho 10 bước trong cùng lượng tính toán. Với hàng nghìn tỉ token, tính gradient trên toàn bộ dữ liệu cho mỗi bước là bất khả, nên LLM luôn dùng mini-batch đo bằng số token.

### Câu 4. Learning rate quá lớn và quá nhỏ gây ra hậu quả gì? Kiểm chứng trên J(w) = (w − 3)², bắt đầu từ d = w − 3 = 2, với α = 0,05; 0,45; 1,5.

**Đáp án mẫu.** Mỗi bước, d mới = (1 − 2α) × d. α = 0,05 cho hệ số 0,9: d đi 2 → 1,8 → 1,62 → 1,458, hội tụ nhưng rất chậm. α = 0,45 cho hệ số 0,1: d đi 2 → 0,2 → 0,02 → 0,002, hội tụ nhanh. α = 1,5 cho hệ số −2: d đi 2 → −4 → 8 → −16, đổi dấu và lớn gấp đôi mỗi bước, tức phân kỳ. Trên đường loss: lr quá nhỏ thì giảm đều nhưng hết số bước vẫn cao; lr quá lớn thì loss tăng theo cấp số nhân, ra inf rồi nan.

### Câu 5. Diện tích 5 căn trong tập train là 40, 60, 80, 100, 120 m². Chuẩn hoá z-score một căn mới 150 m². Vì sao không tính μ, σ trên cả train lẫn test?

**Đáp án mẫu.** μ = 80. σ = √((1.600 + 400 + 0 + 400 + 1.600) / 5) = √800 ≈ 28,28. Căn mới có z = (150 − 80) / 28,28 ≈ 2,47. Nếu gộp căn 150 m² vào để tính, μ thành 91,7 và σ thành 36,7: thông tin của dữ liệu chưa thấy đã lọt vào bước tiền xử lý. Lúc dự đoán thật cũng không có test để tính, nên phải lưu μ, σ của train và dùng lại y nguyên.

### Câu 6. Logistic regression cho z = 1,5. Tính p, loss BCE khi y = 1 và khi y = 0, và dL/dz cho từng trường hợp.

**Đáp án mẫu.** p = σ(1,5) = 1 / (1 + e^(−1,5)) ≈ 0,818. Nếu y = 1, loss = −ln 0,818 ≈ 0,201 và dL/dz = p − y ≈ −0,182. Nếu y = 0, loss = −ln(1 − 0,818) ≈ 1,701 và dL/dz = p − y ≈ 0,818. Gradient âm làm z tăng, gradient dương làm z giảm, đúng hướng sửa sai. Sai càng nhiều thì |p − y| càng lớn, model sửa càng mạnh.

### Câu 7. Nhãn y = 1, model đoán p = 0,02. So loss và gradient theo z của BCE và MSE. Vì sao không dùng MSE cho phân loại?

**Đáp án mẫu.** BCE = −ln 0,02 ≈ 3,912; MSE = 0,98² ≈ 0,960, không bao giờ vượt 1. Gradient BCE theo z là p − y = −0,98, gần mức tối đa. Gradient MSE là 2(p − y) × p(1 − p) = 2 × (−0,98) × 0,02 × 0,98 ≈ −0,038, nhỏ hơn khoảng 25 lần. Thừa số p(1 − p) gần 0 vì sigmoid đã bão hoà, nên model sai tự tin lại học chậm nhất. Thêm nữa, MSE ghép sigmoid không lồi theo w, còn BCE thì lồi.

### Câu 8. Vì sao không chọn model bằng tập test? Tập test có 200 ca, 10 cấu hình đều thật sự đúng 90%; chọn cấu hình có điểm test cao nhất thì điểm báo cáo trông thế nào? Việc này giống "data contamination" ở LLM ra sao?

**Đáp án mẫu.** Với 200 ca, độ lệch chuẩn của accuracy đo được là √(0,9 × 0,1 / 200) ≈ 0,021, tức khoảng ±2%. Lấy max của 10 cấu hình ngẫu nhiên như vậy cho trung bình khoảng 93% (mô phỏng), dù cấu hình nào cũng chỉ 90%. Ba điểm chênh đó là may mắn, nên test đã bị dùng gián tiếp để chọn model. Data contamination cũng làm điểm cao giả theo cách tương tự: câu hỏi benchmark lọt vào dữ liệu pretrain, nên model "đã xem đề". Vì vậy siêu tham số chọn bằng val, còn test hay benchmark chỉ chạy một lần và giữ kín.

### Câu 9. Cho loss theo epoch khi fine-tune một model nhỏ. Có overfitting không? Nên dừng ở epoch nào, và nên làm gì tiếp?

| Epoch | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Loss train | 0,62 | 0,41 | 0,28 | 0,17 | 0,09 | 0,04 |
| Loss val | 0,65 | 0,48 | 0,42 | 0,44 | 0,51 | 0,60 |

**Đáp án mẫu.** Có overfitting từ epoch 4. Loss train vẫn giảm đều, còn loss val đạt đáy 0,42 ở epoch 3 rồi quay đầu tăng. Khoảng cách hai đường rộng dần, từ 0,14 ở epoch 3 lên 0,56 ở epoch 6. Nên giữ checkpoint epoch 3 (early stopping). Tiếp theo có thể thêm dữ liệu, tăng L2 hoặc weight decay, hay giảm số epoch; đúng cảnh fine-tune LLM trên vài nghìn ví dụ ở tuần 13.

### Câu 10. L2 liên quan thế nào tới weight\_decay của AdamW? Lấy w = 4, lr = 0,01, weight\_decay = 0,1 và giả sử gradient bằng 0: sau 1.000 bước w còn bao nhiêu? Chọn λ bằng tập nào?

**Đáp án mẫu.** Thêm (λ/2)Σw² vào loss làm bước cập nhật thành w ← (1 − αλ)w − α∇J: mỗi bước trọng số bị co về 0. AdamW làm đúng bước co (1 − lr × weight\_decay)w, nhưng tách khỏi gradient thay vì cộng vào loss. Với Adam, phần phạt cộng vào loss sẽ bị chia cho learning rate riêng của từng tham số, nên không còn là một phép co đều. Ở đây hệ số co là 1 − 0,01 × 0,1 = 0,999, sau 1.000 bước w = 4 × 0,999¹⁰⁰⁰ ≈ 1,47. λ chọn bằng val: train luôn thích λ = 0, còn test chỉ dùng một lần.

### Câu 11. Bộ lọc an toàn chấm 1.000 câu hỏi, trong đó 50 câu có hại. Nó bắt đúng 40, bỏ sót 10, chặn nhầm 20 câu vô hại. Tính accuracy, precision, recall, F1. Model lười luôn đoán "vô hại" có accuracy bao nhiêu?

**Đáp án mẫu.** TP = 40, FN = 10, FP = 20, TN = 930. Accuracy = (40 + 930) / 1.000 = 0,97. Precision = 40 / 60 ≈ 0,667, recall = 40 / 50 = 0,8, F1 = 2 × 0,667 × 0,8 / 1,467 ≈ 0,727. Model lười có accuracy 0,95 nhưng recall bằng 0: lọt toàn bộ nội dung nguy hiểm. Precision thấp nghĩa là từ chối nhầm (over-refusal); recall thấp nghĩa là lọt nội dung có hại. Hạ ngưỡng thì recall tăng, precision thường giảm.

### Câu 12. Kiểm tra gradient bằng sai phân hữu hạn cho một mẫu logistic: x = 2, y = 1, w = 0,5, b = 0. So gradient giải tích dL/dw với sai phân trung tâm, h = 1e-5. Nếu code quên nhân x thì phép kiểm tra cho thấy gì?

**Đáp án mẫu.** z = 1, p = σ(1) ≈ 0,731. Gradient giải tích là (p − y) × x = (−0,269) × 2 ≈ −0,5379. Sai phân trung tâm \[L(w + h) − L(w − h)\] / (2h) cũng cho −0,5379, sai lệch tương đối khoảng 1e-11, dưới ngưỡng 1e-6. Nếu quên nhân x, code trả −0,269, lệch gần 50% so với số sai phân, nên lỗi lộ ngay. Đây cũng là cách người ta kiểm lại một hàm backward tự viết trước khi train model lớn.

### Nguồn đọc thêm

- [Coursera, Supervised Machine Learning: Regression and Classification](https://www.coursera.org/learn/machine-learning): khoá 1 của Machine Learning Specialization (Andrew Ng), ba tuần khớp ba buổi đầu của tuần này.
- [d2l.ai, chương 3 Linear Neural Networks for Regression](https://d2l.ai/chapter_linear-regression/index.html): hồi quy tuyến tính viết từ đầu (3.4), tổng quát hoá (3.6), weight decay (3.7).
- [d2l.ai, chương 4 Linear Neural Networks for Classification](https://d2l.ai/chapter_linear-classification/index.html): softmax regression (4.1), tổng quát hoá trong phân loại (4.6), dịch chuyển phân phối (4.7).
- [scikit-learn, load\_breast\_cancer](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_breast_cancer.html): 569 mẫu, 30 đặc trưng, nhãn gốc 0 = malignant, 1 = benign; dùng `return_X_y=True` để lấy thẳng X, y.
- [Google ML Crash Course, Accuracy, recall, precision, and related metrics](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall): accuracy trên dữ liệu lệch lớp, precision, recall, F1 và cách chọn thước đo theo chi phí lỗi.
- [Loshchilov và Hutter, Decoupled Weight Decay Regularization](https://arxiv.org/abs/1711.05101): bài báo gốc của AdamW, giải thích vì sao L2 và weight decay khác nhau khi dùng Adam (Câu 10).
