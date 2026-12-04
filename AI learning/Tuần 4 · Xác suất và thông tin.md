# Tuần 4 — Xác suất và thông tin

## Tổng quan tuần 4 — Xác suất và thông tin

Mỗi lần Claude, Gemini hay ChatGPT sinh một token, mô hình không chọn thẳng một từ. Nó xuất ra một **phân phối xác suất** trên toàn bộ từ vựng (hàng chục nghìn đến hơn một trăm nghìn token), rồi lấy mẫu từ phân phối đó. Khi huấn luyện, mô hình bị phạt bằng **cross-entropy**: xác suất gán cho token đúng càng thấp thì phạt càng nặng. Tuần này xây đủ nền để hiểu trọn câu đó.

### Mục tiêu đo được

Cuối tuần, bạn làm được các việc sau mà không cần tra lại:

1. Tính tay kỳ vọng và phương sai của một biến ngẫu nhiên rời rạc (ví dụ xúc xắc lệch), sai số không quá 0,01.
2. Từ bảng xác suất đồng thời 2×3, tính được xác suất biên và xác suất có điều kiện.
3. Viết xác suất một câu 4 token theo quy tắc chuỗi, đổi sang tổng log, tính NLL trung bình và perplexity.
4. Giải thích bằng một ví dụ số vì sao nhân nhiều xác suất bị tràn dưới (underflow) còn cộng log thì không.
5. Viết `softmax` và `cross_entropy` ổn định số bằng NumPy; kết quả khớp `torch.nn.functional.cross_entropy` với sai lệch dưới 1e-6, kể cả khi logits cỡ hàng nghìn.
6. Đọc thuộc bảng: p = 0,9 → loss ≈ 0,105; p = 0,01 → loss ≈ 4,605 (đơn vị nats).
7. Tính entropy phân phối ký tự của văn bản tiếng Việt và tiếng Anh, giải thích vì sao hai con số khác nhau.
8. Giải thích perplexity như "số lựa chọn tương đương" và nút temperature khi gọi API làm gì với phân phối.

### Kiến thức cần có

- **Tuần 1–2**: Python, NumPy cơ bản (mảng, `sum(axis=...)`, broadcasting, `argmax`). Lab tuần này dùng lại.
- **Tuần 3**: hàm số, đạo hàm, gradient descent và ý tưởng "loss là thứ ta cực tiểu hoá". Buổi 4 ôn backprop dựa trên nền này.
- Hàm mũ và log: biết e ≈ 2,718; ln(1) = 0; ln(a × b) = ln a + ln b; log của số trong (0, 1) là số âm. Nếu chưa chắc, đọc lại phần log trong tài liệu tuần 3 trước buổi 1.

### Bản đồ khái niệm

| Khái niệm tuần này | Dùng lại ở đâu sau này |
| --- | --- |
| Biến ngẫu nhiên, phân phối | Đầu ra của mọi mô hình ngôn ngữ là phân phối trên từ vựng |
| Kỳ vọng, phương sai | Loss trung bình theo batch; khởi tạo trọng số; LayerNorm (tuần Transformer) |
| Xác suất có điều kiện, quy tắc chuỗi | Định nghĩa mô hình ngôn ngữ tự hồi quy (bigram, MLP, GPT) |
| Log-likelihood, MLE | Mục tiêu huấn luyện pretraining: cực đại log-likelihood của dữ liệu |
| Logits, softmax ổn định số | Lớp cuối của mọi LLM; attention dùng softmax (tuần Transformer) |
| Cross-entropy, NLL | Hàm loss khi train bigram, GPT nhỏ, fine-tune SFT |
| Entropy, KL divergence | Distillation, RLHF/DPO có phạt KL so với mô hình gốc |
| Perplexity | Đánh giá mô hình ngôn ngữ, so sánh checkpoint, đánh giá lượng tử hoá |
| Temperature | Lấy mẫu khi sinh văn bản (tuần sampling, chạy LLM local) |

### Lịch 4 buổi

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Biến ngẫu nhiên, phân phối, kỳ vọng, xác suất có điều kiện, quy tắc chuỗi, log-likelihood, MLE (Bài giảng 1) | [d2l.ai 2.6 Probability and Statistics](https://d2l.ai/chapter_preliminaries/probability.html) | `dice.py`: mô phỏng xúc xắc lệch 10.000 lần, ước lượng xác suất, kỳ vọng | 3 |
| 2 | Logits, softmax, ổn định số, cross-entropy, NLL (nửa đầu Bài giảng 2) | [d2l.ai 4.1 Softmax Regression](https://d2l.ai/chapter_linear-classification/softmax-regression.html), mục 4.1.1–4.1.2 | `softmax_ce.py`: softmax + cross\_entropy khớp PyTorch | 3 |
| 3 | Entropy, cross-entropy giữa hai phân phối, KL, perplexity, temperature (nửa sau Bài giảng 2) | [Chris Olah — Visual Information Theory](https://colah.github.io/posts/2015-09-Visual-Information/) | `entropy_text.py`: entropy ký tự tiếng Việt vs tiếng Anh | 3 |
| 4 | Ôn backprop, nối với gradient của cross-entropy; làm bài tập và câu hỏi tự kiểm tra | 3Blue1Brown, [What is backpropagation really doing?](https://www.3blue1brown.com/lessons/backpropagation) và [Backpropagation calculus](https://www.3blue1brown.com/lessons/backpropagation-calculus) | README lab + lời giải bài tập | 3 |

Ghi chú buổi 4: giáo án gọi hai video là "chương 3–4" theo thứ tự trên YouTube; trên website 3Blue1Brown chúng được đánh số chương 4 và 5. Cùng nội dung.

Máy dùng: toàn bộ lab tuần này chạy trên CPU, làm trên **PC hoặc MacBook Air M3** đều được. Không cần GPU.

### Bốn câu hỏi phải trả lời được cuối tuần

- Vì sao trừ max trước softmax?
- Xác suất token đúng là 0,9 thì loss bao nhiêu? Là 0,01 thì sao?
- Entropy cao nghĩa là gì?
- Perplexity liên hệ với cross-entropy thế nào?

## Bài giảng 1 — Xác suất: từ xúc xắc đến mô hình ngôn ngữ

Một mô hình ngôn ngữ chỉ là một cách gán xác suất cho chuỗi token. Bài này đi từ biến ngẫu nhiên đơn giản nhất đến công thức định nghĩa GPT, Claude, Gemini: P(x1, …, xn) = tích các P(xt | x\<t). Cuối bài là cách "học" xác suất từ dữ liệu bằng phép đếm (MLE).

Đọc kèm: [d2l.ai 2.6](https://d2l.ai/chapter_preliminaries/probability.html), mục 2.6.1–2.6.6.

### 1. Biến ngẫu nhiên rời rạc và phân phối

**Vì sao cần.** Ta cần một ngôn ngữ chính xác để nói "token tiếp theo có thể là gì, khả năng bao nhiêu". Đầu ra mỗi bước của LLM chính là một phân phối như thế.

**Trực giác.** Biến ngẫu nhiên là một "ô trống" sẽ được điền bằng kết quả của một thí nghiệm. Tung xúc xắc: ô trống X nhận một trong 6 giá trị. Phân phối là bảng ghi mỗi giá trị có khả năng bao nhiêu. Rời rạc nghĩa là tập giá trị đếm được: mặt xúc xắc, chữ cái, token.

**Ví dụ số.** Một xúc xắc bị làm lệch: mặt 6 ra với xác suất 0,5; năm mặt còn lại mỗi mặt 0,1.

| x | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| P(X = x) | 0,1 | 0,1 | 0,1 | 0,1 | 0,1 | 0,5 |

Kiểm tra: 5 × 0,1 + 0,5 = 1,0. Mọi xác suất nằm trong \[0, 1\] và tổng bằng 1. Hai điều kiện này là định nghĩa của một phân phối rời rạc. P(X ≥ 5) = 0,1 + 0,5 = 0,6.

**Công thức.**

```latex
0 \le P(X = x) \le 1, \qquad \sum_{x} P(X = x) = 1
```

**Code.** Ta không biết xác suất thật, chỉ thấy kết quả tung. Tần suất xuất hiện là ước lượng tự nhiên của xác suất. Càng tung nhiều, ước lượng càng sát.

```python
import numpy as np

rng = np.random.default_rng(0)             # seed cố định để kết quả lặp lại được
p_true = np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.5])   # xúc xắc lệch: mặt 6 có xác suất 0,5
faces = np.arange(1, 7)

for n in [10, 100, 1000, 10000]:
    rolls = rng.choice(faces, size=n, p=p_true)      # tung n lần
    counts = np.bincount(rolls, minlength=7)[1:]     # đếm số lần ra mặt 1..6
    p_hat = counts / n                               # tần suất = ước lượng xác suất
    print(f"n={n:>5}  p_hat={np.round(p_hat, 3)}  mean={rolls.mean():.3f}")

# Kỳ vọng và phương sai lý thuyết
E = (faces * p_true).sum()
Var = ((faces - E) ** 2 * p_true).sum()
print(f"E[X] lý thuyết = {E:.2f}, Var[X] = {Var:.2f}")
```

Kết quả (đã chạy, numpy 2.x, seed 0):

```
n=   10  p_hat=[0.2 0.  0.1 0.  0.  0.7]  mean=4.700
n=  100  p_hat=[0.09 0.09 0.07 0.09 0.12 0.54]  mean=4.680
n= 1000  p_hat=[0.092 0.109 0.089 0.098 0.099 0.513]  mean=4.542
n=10000  p_hat=[0.104 0.1   0.097 0.1   0.103 0.497]  mean=4.488
E[X] lý thuyết = 4.50, Var[X] = 3.25
```

Với 10 lần tung, mặt 2, 4, 5 có tần suất 0. Ước lượng "không bao giờ xảy ra" là sai, chỉ do quá ít dữ liệu. Ở 10.000 lần, sai lệch còn khoảng ±0,01.

**Liên hệ LLM.** Ở mỗi bước, mô hình xuất một vector xác suất dài bằng kích thước từ vựng (ví dụ 50.000–200.000 phần tử), tổng bằng 1. Đó là một phân phối rời rạc trên token, giống bảng xúc xắc nhưng có rất nhiều "mặt". Vấn đề "thấy 0 lần nên xác suất 0" cũng xuất hiện ở mô hình đếm n-gram, và là lý do cần làm mượt (lab bài 3).

### 2. Kỳ vọng và phương sai

**Vì sao cần.** Loss khi huấn luyện là **trung bình** trên rất nhiều token; về mặt lý thuyết đó là một kỳ vọng. Phương sai cho biết giá trị dao động quanh trung bình bao nhiêu, ví dụ loss giữa các batch nhảy mạnh hay ít.

**Trực giác.** Kỳ vọng là giá trị trung bình nếu lặp lại thí nghiệm vô số lần, mỗi giá trị được tính theo trọng số xác suất của nó. Phương sai là trung bình của bình phương khoảng cách đến kỳ vọng.

**Ví dụ số 1 — xúc xắc công bằng.** E\[X\] = (1 + 2 + 3 + 4 + 5 + 6) / 6 = 21 / 6 = 3,5. Các độ lệch (x − 3,5) là −2,5; −1,5; −0,5; 0,5; 1,5; 2,5. Bình phương: 6,25; 2,25; 0,25; 0,25; 2,25; 6,25, tổng 17,5. Var\[X\] = 17,5 / 6 ≈ 2,917.

**Ví dụ số 2 — xúc xắc lệch ở trên.**

1. E\[X\] = 0,1 × (1 + 2 + 3 + 4 + 5) + 0,5 × 6 = 0,1 × 15 + 3 = 4,5.
2. E\[X²\] = 0,1 × (1 + 4 + 9 + 16 + 25) + 0,5 × 36 = 5,5 + 18 = 23,5.
3. Var\[X\] = E\[X²\] − (E\[X\])² = 23,5 − 20,25 = 3,25.

Khớp với dòng cuối kết quả code ở mục 1. Trung bình mẫu ở n = 10.000 là 4,488, rất gần 4,5.

**Công thức.**

```latex
\mathbb{E}[X] = \sum_x x \, P(X = x), \qquad \mathrm{Var}[X] = \mathbb{E}\big[(X - \mathbb{E}[X])^2\big] = \mathbb{E}[X^2] - \mathbb{E}[X]^2
```

Kỳ vọng của một hàm f(X) tính theo cùng cách: tổng f(x) × P(X = x). Ở mục 5 ta sẽ dùng f(x) = −log q(x), và kỳ vọng đó chính là cross-entropy.

**Liên hệ LLM.** Loss pretraining được định nghĩa là kỳ vọng của −log P(token đúng | ngữ cảnh) trên phân phối dữ liệu. Ta không tính được kỳ vọng thật, nên lấy trung bình trên một batch: đúng cách "mean = 4,488 ước lượng 4,5" ở trên. Batch lớn hơn làm phương sai của ước lượng gradient nhỏ đi, nên đường loss mượt hơn.

### 3. Xác suất đồng thời, biên, có điều kiện

**Vì sao cần.** Một token không đứng riêng: xác suất của "mưa" phụ thuộc từ đứng trước. Xác suất có điều kiện là công cụ để nói "biết ngữ cảnh này rồi thì token kia khả năng bao nhiêu".

**Trực giác.** Tưởng tượng một tập dữ liệu khổng lồ gồm các cặp hai từ liên tiếp. Xác suất đồng thời P(X, Y) là tỷ lệ cặp (X, Y) trong toàn bộ. Xác suất có điều kiện P(Y | X = "trời") là: chỉ nhìn các cặp bắt đầu bằng "trời", rồi đếm tỷ lệ từ sau là gì. Ta "thu nhỏ vũ trụ" về hàng "trời" rồi chuẩn hoá lại cho tổng bằng 1.

**Ví dụ số.** X là từ trước, Y là từ sau. Bảng xác suất đồng thời (tự đặt, tổng bằng 1):

| X \\ Y | mưa | mèo | đẹp | P(X) |
| --- | --- | --- | --- | --- |
| trời | 0,20 | 0,00 | 0,30 | 0,50 |
| con | 0,05 | 0,40 | 0,05 | 0,50 |
| P(Y) | 0,25 | 0,40 | 0,35 | 1,00 |

1. Xác suất biên P(X = trời) = 0,20 + 0,00 + 0,30 = 0,50 (cộng theo hàng).
2. P(Y = mưa) = 0,20 + 0,05 = 0,25 (cộng theo cột).
3. P(mưa | trời) = P(trời, mưa) / P(trời) = 0,20 / 0,50 = 0,4. Tương tự P(đẹp | trời) = 0,6; P(mèo | con) = 0,8.
4. Bayes, đi ngược chiều: P(trời | mưa) = P(trời, mưa) / P(mưa) = 0,20 / 0,25 = 0,8.

**Công thức.**

```latex
P(Y = y \mid X = x) = \frac{P(X = x, Y = y)}{P(X = x)}, \qquad P(X = x) = \sum_y P(X = x, Y = y)
```

```latex
P(X, Y) = P(X)\, P(Y \mid X), \qquad P(X \mid Y) = \frac{P(Y \mid X)\, P(X)}{P(Y)}
```

Độc lập: X và Y độc lập khi P(X, Y) = P(X) × P(Y). Ở bảng trên P(trời, mèo) = 0 nhưng P(trời) × P(mèo) = 0,2, nên X và Y không độc lập. Ngôn ngữ thật cũng vậy: các token phụ thuộc nhau, nên mới cần mô hình ngữ cảnh.

**Code.**

```python
import numpy as np

# Bảng xác suất đồng thời P(X = từ trước, Y = từ sau)
X = ["trời", "con"]
Y = ["mưa", "mèo", "đẹp"]
joint = np.array([[0.20, 0.00, 0.30],    # hàng "trời"
                  [0.05, 0.40, 0.05]])   # hàng "con"

def show(names, values):                  # in gọn dạng {tên: số}
    return {n: round(float(v), 2) for n, v in zip(names, values)}

print("Tổng bảng =", round(float(joint.sum()), 2))   # phải bằng 1
p_x = joint.sum(axis=1)                  # biên theo X: cộng theo hàng
p_y = joint.sum(axis=0)                  # biên theo Y: cộng theo cột
print("P(X) =", show(X, p_x))
print("P(Y) =", show(Y, p_y))

cond = joint / p_x[:, None]              # P(Y | X) = P(X,Y) / P(X)
for i, x in enumerate(X):
    print(f"P(Y | X={x}) =", show(Y, cond[i]))

# Bayes: P(X=trời | Y=mưa) = P(trời, mưa) / P(mưa)
print("P(trời | mưa) =", round(float(joint[0, 0] / p_y[0]), 2))
```

Kết quả (đã chạy):

```
Tổng bảng = 1.0
P(X) = {'trời': 0.5, 'con': 0.5}
P(Y) = {'mưa': 0.25, 'mèo': 0.4, 'đẹp': 0.35}
P(Y | X=trời) = {'mưa': 0.4, 'mèo': 0.0, 'đẹp': 0.6}
P(Y | X=con) = {'mưa': 0.1, 'mèo': 0.8, 'đẹp': 0.1}
P(trời | mưa) = 0.8
```

Để ý dòng `joint / p_x[:, None]`: broadcasting (tuần 2) chia mỗi hàng cho tổng của chính hàng đó. Mỗi hàng của `cond` có tổng bằng 1.

**Liên hệ LLM.** Bảng `cond` chính là một **mô hình bigram**: với mỗi token trước, một phân phối cho token sau. Tuần sau bạn sẽ build mô hình bigram trên văn bản thật bằng đúng phép đếm và chia hàng này. Transformer làm cùng việc nhưng điều kiện trên toàn bộ ngữ cảnh, không chỉ một token.

### 4. Quy tắc chuỗi — định nghĩa của mô hình ngôn ngữ

**Vì sao cần.** Ta muốn xác suất của cả một câu, nhưng không thể lập bảng cho mọi câu có thể có. Quy tắc chuỗi tách xác suất câu thành tích các xác suất "token tiếp theo", thứ mà mạng nơ-ron học được.

**Trực giác.** Đọc câu từ trái sang phải. Mỗi bước, hỏi "biết các từ trước rồi, từ này khả năng bao nhiêu?". Xác suất cả câu là tích các câu trả lời. Áp dụng P(X, Y) = P(X) × P(Y | X) lặp lại nhiều lần.

```mermaid
flowchart LR
    A["Ngữ cảnh rỗng"] -->|"P(Hôm) = 0,02"| B["Hôm"]
    B -->|"P(nay | Hôm) = 0,6"| C["Hôm nay"]
    C -->|"P(trời | Hôm nay) = 0,1"| D["Hôm nay trời"]
    D -->|"P(đẹp | Hôm nay trời) = 0,3"| E["Hôm nay trời đẹp"]
```

**Ví dụ số.** Câu "Hôm nay trời đẹp", giả sử mỗi âm tiết là một token. Xác suất có điều kiện do mô hình gán (tự đặt):

| t | Token | P(xt \| x\<t) | Tích dồn |
| --- | --- | --- | --- |
| 1 | Hôm | 0,02 | 0,02 |
| 2 | nay | 0,60 | 0,012 |
| 3 | trời | 0,10 | 0,0012 |
| 4 | đẹp | 0,30 | 0,00036 |

P("Hôm nay trời đẹp") = 0,02 × 0,6 × 0,1 × 0,3 = 0,00036. Con số nhỏ không có nghĩa câu "tồi". Có vô số câu, và tổng xác suất mọi câu bằng 1, nên mỗi câu cụ thể đều nhỏ.

**Công thức.**

```latex
P(x_1, x_2, \ldots, x_n) = \prod_{t=1}^{n} P(x_t \mid x_1, \ldots, x_{t-1}) = \prod_{t=1}^{n} P(x_t \mid x_{<t})
```

Đây là đẳng thức toán học đúng với mọi phân phối, không phải giả định. Mô hình ngôn ngữ tự hồi quy (autoregressive) là một mạng nơ-ron nhận x\<t và xuất phân phối P(xt | x\<t). Huấn luyện là chỉnh tham số để tích này lớn trên dữ liệu thật.

**Code.**

```python
import math

# Xác suất có điều kiện do "mô hình" (tự đặt) gán cho từng token
steps = [("Hôm",  0.02),   # P(Hôm)
         ("nay",  0.60),   # P(nay | Hôm)
         ("trời", 0.10),   # P(trời | Hôm nay)
         ("đẹp",  0.30)]   # P(đẹp | Hôm nay trời)

prob, logp = 1.0, 0.0
for tok, p in steps:
    prob *= p                     # quy tắc chuỗi: nhân dần
    logp += math.log(p)           # log-likelihood: cộng dần
    print(f"{tok:>5}: p={p:.2f}  log p={math.log(p):7.3f}  tích={prob:.6f}  tổng log={logp:7.3f}")

n = len(steps)
nll = -logp / n                   # NLL trung bình mỗi token
print(f"P(câu) = {prob:.5f}, exp(tổng log) = {math.exp(logp):.5f}")
print(f"NLL trung bình/token = {nll:.3f}, perplexity = {math.exp(nll):.2f}")
```

Kết quả (đã chạy):

```
  Hôm: p=0.02  log p= -3.912  tích=0.020000  tổng log= -3.912
  nay: p=0.60  log p= -0.511  tích=0.012000  tổng log= -4.423
 trời: p=0.10  log p= -2.303  tích=0.001200  tổng log= -6.725
  đẹp: p=0.30  log p= -1.204  tích=0.000360  tổng log= -7.929
P(câu) = 0.00036, exp(tổng log) = 0.00036
NLL trung bình/token = 1.982, perplexity = 7.26
```

Hai dòng cuối giới thiệu trước Bài giảng 2. NLL trung bình 1,982 chính là loss cross-entropy của mô hình trên câu này. Perplexity 7,26 nghĩa là: tính trung bình, mô hình phân vân như thể chọn đều giữa khoảng 7 phương án.

**Liên hệ LLM.** Khi Claude sinh câu trả lời, nó chạy đúng vòng lặp trên: tính P(xt | x\<t), lấy mẫu một token, nối vào ngữ cảnh, lặp lại. "Context window" là giới hạn độ dài x\<t mà mô hình được thấy. Khi train, ta biết sẵn cả câu, nên tính được mọi P(xt | x\<t) song song trong một lượt (tuần Transformer sẽ giải thích nhờ causal mask).

### 5. Log-likelihood: vì sao luôn làm việc với log

**Vì sao cần.** Một đoạn văn 1.000 token cho ra tích 1.000 xác suất nhỏ. Máy tính không biểu diễn nổi con số đó. Log biến tích thành tổng, vừa tránh tràn số, vừa dễ lấy đạo hàm.

**Trực giác.** Log là "đếm số chữ số 0". 0,01 × 0,01 × 0,01 = 10^−6; log10 cho −2 − 2 − 2 = −6. Thay vì giữ một số cực nhỏ, ta giữ số mũ của nó, là một số âm bình thường.

**Ví dụ số.** Mỗi token được gán xác suất 0,01, câu dài 1.000 token. Tích = 0,01^1000 = 10^−2000. Số dương nhỏ nhất float64 biểu diễn được là khoảng 4,9 × 10^−324 (số dưới chuẩn); float32 khoảng 1,4 × 10^−45. Vậy tích sẽ thành 0. Ngược lại, tổng log = 1000 × ln(0,01) = 1000 × (−4,605) = −4605,17. Một số bình thường.

Tệ hơn: hai câu khác nhau đều cho tích bằng 0, nên ta không so sánh được câu nào khả dĩ hơn. Tổng log vẫn phân biệt được.

**Công thức.** Vì log đơn điệu tăng, câu có tích lớn hơn thì có tổng log lớn hơn. Cực đại cái này tương đương cực đại cái kia.

```latex
\log P(x_1, \ldots, x_n) = \sum_{t=1}^{n} \log P(x_t \mid x_{<t}), \qquad \mathrm{NLL} = -\frac{1}{n}\sum_{t=1}^{n} \log P(x_t \mid x_{<t})
```

NLL (negative log-likelihood) đổi dấu để có một số dương cần **cực tiểu**, hợp với gradient descent. Chia cho n để loss không phụ thuộc độ dài văn bản. Trong ML, log mặc định là log tự nhiên (ln), đơn vị là **nats**; dùng log2 thì đơn vị là **bits**.

**Code.**

```python
import numpy as np

# 1000 token, mỗi token mô hình gán xác suất 0,01 (một câu dài, mô hình khá kém)
p = np.full(1000, 0.01)
print("Tích trực tiếp (float64):", np.prod(p))                     # 1e-2000 → tràn dưới
print("Tích trực tiếp (float32):", np.prod(p.astype(np.float32)))
print("Tổng log:", np.sum(np.log(p)))                               # -1000 × 4.605

# Hai câu: tích đều bằng 0 → không so sánh được; tổng log vẫn so sánh được
a = np.full(1000, 0.01); b = np.full(1000, 0.02)
print("Tích:", np.prod(a), np.prod(b), "| Tổng log:", round(np.log(a).sum(), 1), round(np.log(b).sum(), 1))

# Tràn dưới xảy ra sau bao nhiêu token?
for dt in [np.float32, np.float64]:
    prod, n = dt(1.0), 0
    while prod > 0:
        prod = dt(prod * dt(0.01)); n += 1
    print(f"{dt.__name__}: tích 0,01^n về 0 tại n = {n}")
```

Kết quả (đã chạy):

```
Tích trực tiếp (float64): 0.0
Tích trực tiếp (float32): 0.0
Tổng log: -4605.17018598809
Tích: 0.0 0.0 | Tổng log: -4605.2 -3912.0
float32: tích 0,01^n về 0 tại n = 23
float64: tích 0,01^n về 0 tại n = 162
```

Với float32, chỉ 23 token là tích đã về 0. Một câu trả lời của chatbot thường dài hàng trăm token.

**Liên hệ LLM.** Không framework nào nhân xác suất thật. PyTorch có `log_softmax` và `cross_entropy` làm việc trực tiếp trong miền log. API của các nhà cung cấp, khi trả về xác suất token, cũng trả về dạng **logprob** (log xác suất), không phải xác suất.

### 6. Ước lượng hợp lý cực đại (MLE) bằng phép đếm

**Vì sao cần.** Ta có dữ liệu nhưng không biết tham số của phân phối. MLE chọn tham số làm cho dữ liệu đã thấy "khả dĩ nhất". Pretraining một LLM chính là MLE trên hàng nghìn tỷ token.

**Trực giác.** Tung đồng xu 10 lần được 7 ngửa. Giả thuyết "p = 0,5" giải thích dữ liệu kém hơn giả thuyết "p = 0,7". MLE chọn giả thuyết giải thích tốt nhất. Với phân phối rời rạc, đáp án luôn là "đếm rồi chia".

**Ví dụ số.** Dữ liệu 7 ngửa, 3 sấp. Likelihood L(p) = p^7 × (1 − p)^3.

1. p = 0,5: L = 0,5^10 = 0,000977.
2. p = 0,6: L = 0,6^7 × 0,4^3 = 0,02799 × 0,064 = 0,001792.
3. p = 0,7: L = 0,7^7 × 0,3^3 = 0,08235 × 0,027 = 0,002224.
4. p = 0,8: L = 0,8^7 × 0,2^3 = 0,2097 × 0,008 = 0,001678.

L lớn nhất tại p = 0,7 = 7/10. Đạo hàm của log L = 7 ln p + 3 ln(1 − p) bằng 0 khi 7/p = 3/(1 − p), tức p = 0,7.

Với xúc xắc, MLE của P(mặt k) là số lần ra mặt k chia tổng số lần tung. Đó chính là `p_hat` ở mục 1. Bảng `cond` ở mục 3 cũng là MLE nếu nó được tính từ số đếm cặp từ.

**Công thức.**

```latex
\hat{\theta}_{\mathrm{MLE}} = \arg\max_{\theta} \sum_{i=1}^{N} \log P_\theta(x_i), \qquad \hat{p}_k = \frac{\mathrm{count}(k)}{N}
```

**Code.** Thử mọi p trên lưới, xem p nào cho log-likelihood lớn nhất.

```python
import numpy as np

# Dữ liệu: tung đồng xu 10 lần, được 7 ngửa (1) và 3 sấp (0)
data = np.array([1, 1, 0, 1, 1, 0, 1, 1, 0, 1])
k, n = data.sum(), len(data)

# Thử mọi giá trị p trên lưới và tính log-likelihood
ps = np.linspace(0.01, 0.99, 99)
loglik = k * np.log(ps) + (n - k) * np.log(1 - ps)
best = ps[np.argmax(loglik)]
print(f"k={k}, n={n}, p tốt nhất trên lưới = {best:.2f}, k/n = {k/n:.2f}")
for p in [0.5, 0.6, 0.7, 0.8]:
    ll = k * np.log(p) + (n - k) * np.log(1 - p)
    print(f"p={p:.1f}  log-likelihood = {ll:.3f}")
```

Kết quả (đã chạy):

```
k=7, n=10, p tốt nhất trên lưới = 0.70, k/n = 0.70
p=0.5  log-likelihood = -6.931
p=0.6  log-likelihood = -6.325
p=0.7  log-likelihood = -6.109
p=0.8  log-likelihood = -6.390
```

Kiểm chứng: ln(0,002224) = −6,109, khớp với ví dụ tính tay.

**Liên hệ LLM.** Mạng nơ-ron không có công thức "đếm rồi chia" vì tham số của nó là hàng tỷ trọng số, không phải bảng xác suất. Nhưng mục tiêu vẫn y hệt: cực đại tổng log P(xt | x\<t), tức cực tiểu NLL trung bình. Gradient descent (tuần 3) là cách tìm cực đại đó khi không giải được bằng tay. MLE thuần cũng có điểm yếu: 10 lần tung có thể cho xác suất 0 cho mặt chưa thấy. Mạng nơ-ron và kỹ thuật làm mượt giảm vấn đề này.

### Hiểu lầm thường gặp

- **"Xác suất câu nhỏ nghĩa là câu sai."** Không. Mọi câu dài đều có xác suất rất nhỏ. Muốn so sánh, dùng NLL trung bình mỗi token hoặc perplexity, không dùng tích thô.
- **"Quy tắc chuỗi là một giả định đơn giản hoá."** Không. Nó đúng tuyệt đối. Giả định chỉ xuất hiện khi mô hình cắt bớt ngữ cảnh, ví dụ bigram chỉ nhìn 1 token trước.
- **"Tần suất bằng xác suất."** Tần suất chỉ là ước lượng. Với 10 lần tung, mặt 2 có tần suất 0 dù xác suất thật là 0,1.
- **"Dùng log làm thay đổi đáp án tối ưu."** Không. Log đơn điệu tăng nên điểm cực đại của likelihood và log-likelihood trùng nhau; log chỉ đổi thang đo cho dễ tính.
- "P(A | B) và P(B | A) là một." Không. Ví dụ: P(mưa) = 0,3; khi mưa 80% người mang ô, khi nắng 10% người mang ô. Vậy P(mang ô | mưa) = 0,8. Nhưng P(mang ô) = 0,3 × 0,8 + 0,7 × 0,1 = 0,31, nên P(mưa | mang ô) = 0,24 / 0,31 ≈ 0,774. Kết luận "mang ô thì 80% trời mưa" là đọc ngược chiều điều kiện. Luôn viết rõ "xác suất cái gì, biết cái gì", rồi dùng Bayes nếu cần đảo chiều.

## Bài giảng 2 — Softmax, cross-entropy và thông tin

Bài 1 nói mô hình xuất P(xt | x\<t). Bài này trả lời: mạng nơ-ron tạo ra phân phối đó thế nào (logits → softmax), bị chấm điểm ra sao (cross-entropy), và đo "độ bất ngờ" của văn bản bằng gì (entropy, KL, perplexity). Cuối bài là temperature, nút bạn thấy khi gọi API.

Đọc kèm: [d2l.ai 4.1](https://d2l.ai/chapter_linear-classification/softmax-regression.html) mục 4.1.1.2, 4.1.2 và 4.1.3; [Visual Information Theory](https://colah.github.io/posts/2015-09-Visual-Information/) các mục Codes đến Cross-Entropy.

```mermaid
flowchart LR
    A["Ngữ cảnh x<t"] --> B["Mạng nơ-ron"]
    B --> C["Logits z (số thực bất kỳ, dài V)"]
    C -->|"chia T"| D["Softmax"]
    D --> E["Phân phối p (tổng = 1)"]
    E -->|"Khi train"| F["Loss = -log p[token đúng]"]
    E -->|"Khi sinh"| G["Lấy mẫu token tiếp theo"]
```

### 1. Logits và softmax

**Vì sao cần.** Lớp cuối của mạng nơ-ron là phép nhân ma trận, cho ra số thực bất kỳ: âm, dương, tổng không bằng 1. Ta cần biến chúng thành một phân phối hợp lệ. Softmax làm việc đó, và giữ thứ tự: logit lớn hơn thì xác suất lớn hơn.

**Trực giác.** Logit là "điểm thô" mô hình cho mỗi token. Hàm mũ e^z biến điểm thành số dương và khuếch đại khoảng cách: hơn 1 điểm logit là gấp e ≈ 2,718 lần xác suất. Chia cho tổng để tổng bằng 1.

**Ví dụ số.** Ba token "mưa", "nắng", "mèo" có logits z = (2,0; 1,0; 0,1).

1. e^2,0 = 7,389; e^1,0 = 2,718; e^0,1 = 1,105.
2. Tổng = 7,389 + 2,718 + 1,105 = 11,213.
3. p = (7,389 / 11,213; 2,718 / 11,213; 1,105 / 11,213) = (0,659; 0,242; 0,099).

Tỉ lệ p(mưa) / p(nắng) = 0,659 / 0,242 = 2,72 = e^(2 − 1). Softmax chỉ quan tâm **hiệu** giữa các logit.

**Công thức.**

```latex
\mathrm{softmax}(\mathbf{z})_i = \frac{e^{z_i}}{\sum_{j=1}^{V} e^{z_j}}
```

**Liên hệ LLM.** Ở GPT, Claude, Gemini, vector ẩn cuối cùng (kích thước d) nhân với ma trận d × V để ra V logits, rồi qua softmax. Với V = 100.000, mỗi bước sinh token có một softmax trên 100.000 số. Softmax cũng nằm trong mọi lớp attention (tuần Transformer).

### 2. Ổn định số: vì sao trừ max

**Vì sao cần.** e^z tăng rất nhanh. Với float32, e^89 đã vượt giới hạn và thành `inf`; inf / inf = `nan`, và một `nan` làm hỏng cả lượt train. Logits hàng trăm không hiếm khi mô hình rất tự tin hoặc train bị lệch.

**Trực giác.** Softmax chỉ phụ thuộc hiệu giữa các logit (mục 1). Vậy cộng hay trừ cùng một số c cho mọi logit không đổi kết quả. Chọn c = max(z) thì logit lớn nhất thành 0, các logit khác âm. Mọi e^z nằm trong (0, 1\], không thể tràn trên.

**Ví dụ số.** z = (1000; 1001; 1002). Tính thẳng: e^1000 = inf, hỏng. Trừ max 1002: z' = (−2; −1; 0).

1. e^−2 = 0,135; e^−1 = 0,368; e^0 = 1.
2. Tổng = 1,503.
3. p = (0,090; 0,245; 0,665).

Chú ý: kết quả bằng softmax của (0; 1; 2), vì chỉ hiệu là quan trọng.

**Công thức.** Chứng minh một dòng: nhân cả tử và mẫu với e^(−c).

```latex
\frac{e^{z_i - c}}{\sum_j e^{z_j - c}} = \frac{e^{z_i} e^{-c}}{e^{-c}\sum_j e^{z_j}} = \mathrm{softmax}(\mathbf{z})_i, \qquad c = \max_j z_j
```

Phiên bản log, dùng cho loss, gọi là **log-sum-exp**:

```latex
\log \mathrm{softmax}(\mathbf{z})_i = z_i - c - \log \sum_j e^{z_j - c}
```

**Code.**

```python
import numpy as np

def softmax_naive(z):
    e = np.exp(z)                 # dễ tràn số khi z lớn
    return e / e.sum()

def softmax_stable(z):
    z = z - z.max()               # trừ max: kết quả toán học không đổi
    e = np.exp(z)                 # mọi số mũ ≤ 0 → e^z ∈ (0, 1]
    return e / e.sum()

z = np.array([2.0, 1.0, 0.1])
print("softmax([2, 1, 0.1])     =", softmax_stable(z).round(3))

big = np.array([1000.0, 1001.0, 1002.0])
with np.errstate(over="ignore", invalid="ignore"):
    print("naive([1000,1001,1002])  =", softmax_naive(big))
print("stable([1000,1001,1002]) =", softmax_stable(big).round(3))
with np.errstate(over="ignore"):
    print("float32: exp(88) =", np.exp(np.float32(88)), "| exp(89) =", np.exp(np.float32(89)))
```

Kết quả (đã chạy):

```
softmax([2, 1, 0.1])     = [0.659 0.242 0.099]
naive([1000,1001,1002])  = [nan nan nan]
stable([1000,1001,1002]) = [0.09  0.245 0.665]
float32: exp(88) = 1.6516363e+38 | exp(89) = inf
```

**Liên hệ LLM.** Train LLM thường dùng bfloat16 hoặc float16 cho tốc độ. float16 tràn trên ở khoảng 65.504, tức e^11,1. Vì vậy các thư viện luôn tính softmax và loss bằng mẹo trừ max, thường ở độ chính xác float32. FlashAttention cũng giữ một "max chạy" (running max) khi tính softmax từng khối; đó là cùng ý tưởng này.

### 3. Cross-entropy loss và NLL

**Vì sao cần.** Cần một con số nói mô hình đoán tốt hay tệ, và có đạo hàm để sửa. Cross-entropy loss chỉ nhìn một điều: xác suất mô hình gán cho token đúng. Đó chính là NLL của Bài 1, áp cho từng vị trí.

**Trực giác.** −log p là "mức bất ngờ" (surprisal). Mô hình nói 90% sẽ là "mưa" và đúng là mưa: ít bất ngờ, phạt nhẹ. Mô hình nói 1% mà nó xảy ra: rất bất ngờ, phạt nặng. Khi p → 0, loss → vô cùng, nên mô hình không dám gán xác suất 0 cho điều có thể xảy ra.

**Ví dụ số 1 — bảng cần thuộc.**

| p(token đúng) | −ln p (nats) | −log2 p (bits) | Ý nghĩa |
| --- | --- | --- | --- |
| 0,9 | 0,105 | 0,152 | Gần đúng, phạt rất nhẹ |
| 0,5 | 0,693 | 1,000 | Phân vân giữa 2 lựa chọn |
| 0,1 | 2,303 | 3,322 | Như đoán mò giữa 10 lựa chọn |
| 0,01 | 4,605 | 6,644 | Sai nặng, phạt gấp 44 lần so với p = 0,9 |

Giảm p đi 10 lần thì loss tăng thêm đúng ln 10 = 2,303 nats.

**Ví dụ số 2 — một mẫu.** Logits (2,0; 1,0; 0,1), token đúng là lớp 0. Từ mục 1: p0 = 0,659. Loss = −ln 0,659 = 0,417. Cách log-sum-exp: ln(11,213) = 2,417; loss = 2,417 − 2,0 = 0,417. Hai cách khớp.

**Công thức.** Với y là vector one-hot của nhãn đúng, tổng chỉ còn một số hạng:

```latex
\ell(\mathbf{z}, y) = -\sum_{j=1}^{V} y_j \log p_j = -\log p_y = \log \sum_j e^{z_j} - z_y, \qquad \mathcal{L} = \frac{1}{N}\sum_{i=1}^{N} \ell(\mathbf{z}^{(i)}, y^{(i)})
```

Gradient theo logits rất gọn (d2l.ai 4.1.2.2 có chứng minh):

```latex
\frac{\partial \ell}{\partial z_j} = p_j - y_j
```

Với mẫu trên: p − y = (0,659 − 1; 0,242; 0,099) = (−0,341; 0,242; 0,099). Gradient descent trừ gradient, nên logit đúng được đẩy lên, các logit sai bị kéo xuống. Đây là điểm bắt đầu của backprop mà buổi 4 ôn.

**Ví dụ số — một bước gradient descent.** Lấy learning rate bằng 1. z mới = (2; 1; 0,1) − (−0,341; 0,242; 0,099) = (2,341; 0,758; 0,001). Softmax mới cho lớp 0 khoảng 0,768, tăng từ 0,659. Loss giảm từ 0,417 xuống 0,264. Chỉ một bước, mô hình đã tự tin hơn vào đáp án đúng.

Ba điều đọc được từ p − y:

- Mô hình càng đoán đúng (p của lớp đúng gần 1), gradient càng nhỏ, nó học càng ít. Đoán sai nặng thì thành phần của lớp đúng gần −1, học mạnh.
- Mỗi thành phần nằm trong \[−1, 1\] và tổng bằng 0. Ở bước này gradient không thể nổ.
- Logit sai bị kéo xuống theo đúng phần xác suất nó đang chiếm. Lớp nào "cướp" nhiều thì bị phạt nhiều.

**Vì sao không tách softmax và loss thành hai bước.** Nếu tách, ta phải nhân đạo hàm của softmax (một ma trận C × C) với đạo hàm của −log p (có 1/p, rất lớn khi p nhỏ). Gộp lại, mọi thứ rút gọn thành p − y: rẻ và ổn định. Đó là lý do F.cross\_entropy nhận logits và tự làm cả hai bước bên trong.

**Code — tự viết.**

```python
import numpy as np

# Bảng -log p cho xác suất của token đúng
for p in [0.9, 0.5, 0.1, 0.01]:
    print(f"p(đúng) = {p:<5} → loss = -ln p = {-np.log(p):.3f} nats = {-np.log2(p):.3f} bits")

def log_softmax(z):
    # log softmax ổn định: z - max - log(sum(exp(z - max)))
    m = z.max(axis=-1, keepdims=True)
    return z - m - np.log(np.exp(z - m).sum(axis=-1, keepdims=True))

def cross_entropy(logits, targets):
    # logits: (N, C) chưa chuẩn hoá; targets: (N,) chỉ số lớp đúng
    lp = log_softmax(logits)
    picked = lp[np.arange(len(targets)), targets]   # log p của lớp đúng từng mẫu
    return -picked.mean()                           # trung bình như reduction='mean'

logits = np.array([[2.0, 1.0, 0.1],
                   [0.5, 2.5, 0.2],
                   [1.2, 0.3, 3.0]])
targets = np.array([0, 1, 0])
print("log_softmax:\n", log_softmax(logits).round(4))
print("CE từng mẫu:", (-log_softmax(logits)[np.arange(3), targets]).round(4))
print("CE trung bình:", round(cross_entropy(logits, targets), 4))
```

Kết quả (đã chạy):

```
p(đúng) = 0.9   → loss = -ln p = 0.105 nats = 0.152 bits
p(đúng) = 0.5   → loss = -ln p = 0.693 nats = 1.000 bits
p(đúng) = 0.1   → loss = -ln p = 2.303 nats = 3.322 bits
p(đúng) = 0.01  → loss = -ln p = 4.605 nats = 6.644 bits
log_softmax:
 [[-0.417  -1.417  -2.317 ]
 [-2.2116 -0.2116 -2.5116]
 [-2.009  -2.909  -0.209 ]]
CE từng mẫu: [0.417  0.2116 2.009 ]
CE trung bình: 0.8792
```

Mẫu thứ 3 bị phạt 2,009 vì mô hình dồn xác suất vào lớp 2 (logit 3,0) trong khi đáp án là lớp 0.

**Code — so với PyTorch.** Chạy trên PC hoặc Mac, CPU là đủ. Lưu ý `F.cross_entropy` nhận **logits**, không nhận xác suất; nó tự làm log\_softmax bên trong.

```python
import numpy as np
import torch
import torch.nn.functional as F

logits = np.array([[2.0, 1.0, 0.1],
                   [0.5, 2.5, 0.2],
                   [1.2, 0.3, 3.0]])
targets = np.array([0, 1, 0])

z = torch.tensor(logits, requires_grad=True)          # float64, giữ độ chính xác của NumPy
t = torch.tensor(targets)                             # int64, chỉ số lớp
loss = F.cross_entropy(z, t)                          # mặc định reduction='mean'
print(loss)
loss.backward()
print(z.grad[0])                                      # = (softmax - one_hot) / N cho mẫu 0
```

Kết quả kỳ vọng: `tensor(0.8792, dtype=torch.float64, grad_fn=...)` và `tensor([-0.1137,  0.0808,  0.0329], dtype=torch.float64)`. Gradient dòng 0 bằng (−0,341; 0,242; 0,099) chia N = 3, vì loss là trung bình của 3 mẫu.

**Liên hệ LLM.** Loss pretraining của GPT, Claude, Gemini là đúng hàm này, với N = số token trong batch và C = kích thước từ vựng. Trong code nanoGPT bạn sẽ thấy `F.cross_entropy(logits.view(-1, V), targets.view(-1))`. Khi fine-tune SFT, các token của prompt thường được đánh nhãn `-100` để bị bỏ qua: đó là giá trị mặc định của tham số `ignore_index` trong `F.cross_entropy`.

### 4. Entropy: độ bất định của một phân phối

**Vì sao cần.** Ta muốn biết một nguồn dữ liệu khó đoán đến mức nào. Entropy là mức bất ngờ trung bình khi biết đúng phân phối. Nó là giới hạn dưới của cross-entropy: không mô hình nào đạt loss thấp hơn entropy thật của dữ liệu.

**Trực giác.** Theo Chris Olah: entropy là số bit trung bình ít nhất cần để mã hoá mỗi kết quả, nếu dùng mã tối ưu. Biến cố hay gặp được mã ngắn, biến cố hiếm được mã dài. Đồng xu công bằng cần đúng 1 bit mỗi lần. Đồng xu luôn ra ngửa cần 0 bit: không có gì để báo.

**Ví dụ mã hoá (theo Colah).** Bob chỉ nói 4 từ và gửi chúng bằng mã nhị phân. Tần suất: dog 1/2, cat 1/4, fish 1/8, bird 1/8.

| Từ | p | Mã cố định | Mã độ dài thay đổi | Độ dài = log₂(1/p) |
| --- | --- | --- | --- | --- |
| dog | 1/2 | 00 | 0 | 1 |
| cat | 1/4 | 01 | 10 | 2 |
| fish | 1/8 | 10 | 110 | 3 |
| bird | 1/8 | 11 | 111 | 3 |

Mã cố định tốn 2 bit mỗi từ. Mã độ dài thay đổi tốn trung bình 1/2 × 1 + 1/4 × 2 + 1/8 × 3 + 1/8 × 3 = 1,75 bit. Đó đúng bằng entropy của phân phối này, và không mã nào ngắn hơn được.

**Chỗ khó trong bài Colah ("The Space of Codewords"), giải thích lại.** Mã phải có tính tiền tố: không mã nào là đoạn đầu của mã khác, để giải mã không nhập nhằng. Dùng mã "0" thì mọi mã bắt đầu bằng 0 bị cấm, tức mất 1/2 không gian mã. Một mã dài L chiếm 1/2^L không gian. Tổng ngân sách là 1. Cách chi tối ưu là cho mỗi từ phần không gian bằng đúng xác suất của nó: 1/2^L = p, tức L = log₂(1/p). Đó là lý do công thức entropy có −log₂ p.

**Ví dụ số.**

1. Xu công bằng (0,5; 0,5): H = −(0,5 × log2 0,5 + 0,5 × log2 0,5) = −(0,5 × (−1) × 2) = 1 bit.
2. Xu lệch (0,9; 0,1): log2 0,9 = −0,152; log2 0,1 = −3,322. H = 0,9 × 0,152 + 0,1 × 3,322 = 0,137 + 0,332 = 0,469 bit.
3. Xu hai mặt ngửa (1; 0): H = 0 (quy ước 0 × log 0 = 0).
4. Xúc xắc đều: H = log2 6 = 2,585 bit. Xúc xắc lệch (0,1 × 5; 0,5): H = 5 × 0,1 × 3,322 + 0,5 × 1 = 2,161 bit.

Phân phối càng "nhọn" thì entropy càng thấp. Phân phối đều trên K khả năng có entropy lớn nhất, bằng log2 K.

**Công thức.**

```latex
H(p) = -\sum_x p(x) \log p(x) = \mathbb{E}_{x \sim p}\big[-\log p(x)\big], \qquad 0 \le H(p) \le \log K
```

**Liên hệ LLM.** Sau "Thủ đô của Việt Nam là", phân phối token tiếp theo có entropy rất thấp. Sau "Tên con mèo của tôi là", entropy cao vì có hàng nghìn tên hợp lý. Ngữ cảnh làm entropy giảm: sau "q" trong tiếng Anh gần như chắc chắn là "u". Đại lượng này gọi là entropy có điều kiện H(Xₜ | Xₜ₋₁) = H(Xₜ₋₁, Xₜ) − H(Xₜ₋₁). Shannon (1951) ước lượng tiếng Anh khoảng 4 bit/ký tự khi không dùng ngữ cảnh, và khoảng 1 bit/ký tự khi người đoán được nhìn ngữ cảnh dài. Mô hình ngôn ngữ tốt khai thác chính khoảng cách này.

**Vì sao tiếng Việt có trần entropy cao hơn.** Tiếng Việt có 12 nguyên âm (a, ă, â, e, ê, i, o, ô, ơ, u, ư, y), mỗi nguyên âm có 6 thanh, cộng 17 phụ âm. Chữ thường lên tới 12 × 6 + 17 = 89 ký tự, so với 26 của tiếng Anh. Trần log₂ 89 ≈ 6,48 bit cao hơn log₂ 26 ≈ 4,70 bit. Lab bước 4 đo xem entropy thật chênh bao nhiêu.

### 5. Cross-entropy giữa hai phân phối và KL divergence

**Vì sao cần.** Dữ liệu thật theo phân phối p, mô hình tin vào phân phối q. Cross-entropy H(p, q) là mức bất ngờ trung bình khi dùng q để đoán dữ liệu từ p. KL là phần "phí phạm" do q khác p.

**Trực giác.** Bạn thiết kế mã cho đồng xu lệch 0,9/0,1 (mã ngắn cho ngửa), rồi dùng nó cho đồng xu công bằng. Bạn sẽ tốn nhiều bit hơn mức tối thiểu. Số bit tốn thêm chính là KL.

**Ví dụ số.** p = (0,5; 0,5) là xu thật; q = (0,9; 0,1) là mô hình.

1. H(p, q) = −(0,5 × log2 0,9 + 0,5 × log2 0,1) = 0,5 × 0,152 + 0,5 × 3,322 = 1,737 bit.
2. H(p) = 1 bit.
3. KL(p ‖ q) = 1,737 − 1 = 0,737 bit.
4. Đổi chiều: KL(q ‖ p) = H(q, p) − H(q) = 1 − 0,469 = 0,531 bit. KL **không đối xứng**.

**Công thức.**

```latex
H(p, q) = -\sum_x p(x) \log q(x) = H(p) + D_{\mathrm{KL}}(p \,\|\, q), \qquad D_{\mathrm{KL}}(p \,\|\, q) = \sum_x p(x) \log \frac{p(x)}{q(x)} \ge 0
```

Khi train, p là dữ liệu (cố định), q là mô hình. H(p) không phụ thuộc mô hình, nên **cực tiểu cross-entropy = cực tiểu KL = đưa q về gần p**. Loss ở mục 3 là trường hợp đặc biệt khi p là one-hot (H(p) = 0).

**Code.**

```python
import numpy as np

def entropy(p, base=2):
    p = np.asarray(p, dtype=float)
    p = p[p > 0]                          # quy ước 0·log 0 = 0
    return -(p * np.log(p)).sum() / np.log(base) + 0.0   # + 0.0 để không in ra -0.0

def cross_entropy_dist(p, q, base=2):     # H(p, q) = -Σ p log q
    p, q = np.asarray(p, float), np.asarray(q, float)
    m = p > 0
    return -(p[m] * np.log(q[m])).sum() / np.log(base)

def kl(p, q, base=2):                     # KL(p || q) = H(p, q) - H(p)
    return cross_entropy_dist(p, q, base) - entropy(p, base)

print("H(xu công bằng)   =", round(entropy([0.5, 0.5]), 3), "bit")
print("H(xu lệch 0.9)    =", round(entropy([0.9, 0.1]), 3), "bit")
print("H(xu 2 mặt ngửa)  =", round(entropy([1.0, 0.0]), 3), "bit")
print("H(xúc xắc đều)    =", round(entropy([1/6]*6), 3), "bit")
print("H(xúc xắc lệch)   =", round(entropy([.1]*5 + [.5]), 3), "bit")

p = [0.5, 0.5]; q = [0.9, 0.1]
print("H(p,q) =", round(cross_entropy_dist(p, q), 3), "| KL(p||q) =", round(kl(p, q), 3),
      "| KL(q||p) =", round(kl(q, p), 3), "bit")
```

Kết quả (đã chạy):

```
H(xu công bằng)   = 1.0 bit
H(xu lệch 0.9)    = 0.469 bit
H(xu 2 mặt ngửa)  = 0.0 bit
H(xúc xắc đều)    = 2.585 bit
H(xúc xắc lệch)   = 2.161 bit
H(p,q) = 1.737 | KL(p||q) = 0.737 | KL(q||p) = 0.531 bit
```

**Liên hệ LLM.** KL xuất hiện ở ba chỗ bạn sẽ gặp. (1) Distillation: mô hình nhỏ học theo phân phối của mô hình lớn bằng cách cực tiểu KL. (2) RLHF và DPO: có số hạng phạt KL để mô hình sau tinh chỉnh không trôi quá xa mô hình gốc. (3) Đánh giá lượng tử hoá: so phân phối token của bản 4-bit với bản gốc bằng KL.

### 6. Perplexity

**Vì sao cần.** Cross-entropy 2,3 nats khó cảm nhận. Perplexity đổi nó thành một con số có nghĩa đời thường: mô hình phân vân giữa bao nhiêu lựa chọn.

**Trực giác.** Nếu mô hình luôn chia đều xác suất cho k token, mỗi token đúng nhận 1/k, loss = ln k. Perplexity = e^loss = k. Với mô hình thật, perplexity là "số lựa chọn đều tương đương" gây ra cùng mức bất ngờ.

**Ví dụ số.**

1. CE = 0,693 nats → perplexity = e^0,693 = 2. Như tung đồng xu.
2. Câu "Hôm nay trời đẹp" ở Bài 1: NLL trung bình 1,982 → perplexity 7,26.
3. Mô hình chưa train, chia đều trên 50.000 token: CE = ln 50.000 = 10,82 → perplexity = 50.000. Đây là mốc kiểm tra quan trọng: loss bước đầu tiên khi train phải xấp xỉ ln V.

**Công thức.**

```latex
\mathrm{PPL} = \exp\Big(-\frac{1}{n}\sum_{t=1}^{n} \ln P(x_t \mid x_{<t})\Big) = e^{\mathrm{CE}_{\text{nats}}} = 2^{\mathrm{CE}_{\text{bits}}}
```

**Code.**

```python
import numpy as np

# Perplexity = exp(cross-entropy trung bình theo nats)
for ce in [0.0, 0.693, 2.0, 3.0, np.log(50000)]:
    print(f"CE = {ce:6.3f} nats → perplexity = {np.exp(ce):10.2f}")
```

Kết quả (đã chạy):

```
CE =  0.000 nats → perplexity =       1.00
CE =  0.693 nats → perplexity =       2.00
CE =  2.000 nats → perplexity =       7.39
CE =  3.000 nats → perplexity =      20.09
CE = 10.820 nats → perplexity =   50000.00
```

**Liên hệ LLM.** Perplexity trên tập kiểm tra là thước đo chuẩn của mô hình ngôn ngữ. Hai lưu ý: perplexity chỉ so sánh được giữa các mô hình dùng **cùng tokenizer** trên cùng dữ liệu, vì "mỗi token" có độ dài khác nhau. Khi chạy LLM local (llama.cpp có công cụ đo perplexity), perplexity tăng sau khi lượng tử hoá cho biết mức mô hình bị giảm chất lượng.

### 7. Temperature

**Vì sao cần.** Cùng một phân phối, đôi khi ta muốn câu trả lời ổn định (giải toán), đôi khi muốn đa dạng (viết truyện). Temperature chỉnh độ "nhọn" của phân phối trước khi lấy mẫu, không cần train lại.

**Trực giác.** Chia logits cho T. T < 1 làm khoảng cách giữa các logit lớn ra, token dẫn đầu càng áp đảo. T > 1 làm logits gần nhau, phân phối phẳng hơn. T → 0 thành luôn chọn token lớn nhất (greedy); T → vô cùng thành phân phối đều.

**Ví dụ số.** Logits (2,0; 1,0; 0,1). Với T = 0,5: z / T = (4; 2; 0,2). e^4 = 54,60; e^2 = 7,39; e^0,2 = 1,22; tổng 63,21. p = (0,864; 0,117; 0,019).

| T | p(mưa) | p(nắng) | p(mèo) | Entropy (bit) |
| --- | --- | --- | --- | --- |
| 0,5 | 0,864 | 0,117 | 0,019 | 0,655 |
| 1,0 | 0,659 | 0,242 | 0,099 | 1,222 |
| 2,0 | 0,502 | 0,304 | 0,194 | 1,481 |

Thứ tự các token không đổi. Chỉ mức chênh lệch thay đổi, nên entropy tăng theo T.

**Công thức.**

```latex
p_i(T) = \frac{e^{z_i / T}}{\sum_j e^{z_j / T}}
```

**Code.**

```python
import numpy as np

def softmax_T(z, T):
    z = np.asarray(z, float) / T          # chia logits cho nhiệt độ T
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()

def H(p):
    return -(p * np.log2(p)).sum()

z = [2.0, 1.0, 0.1]                        # logits cho 3 token "mưa", "nắng", "mèo"
for T in [0.5, 1.0, 2.0]:
    p = softmax_T(z, T)
    print(f"T={T:<3}  p={p.round(3)}  entropy={H(p):.3f} bit")

# Lấy mẫu 10.000 lần ở mỗi T để thấy độ "đa dạng"
rng = np.random.default_rng(0)
for T in [0.5, 1.0, 2.0]:
    s = rng.choice(3, size=10000, p=softmax_T(z, T))
    print(f"T={T:<3}  tần suất mẫu = {np.bincount(s, minlength=3) / 10000}")
```

Kết quả (đã chạy):

```
T=0.5  p=[0.864 0.117 0.019]  entropy=0.655 bit
T=1.0  p=[0.659 0.242 0.099]  entropy=1.222 bit
T=2.0  p=[0.502 0.304 0.194]  entropy=1.481 bit
T=0.5  tần suất mẫu = [0.8675 0.1131 0.0194]
T=1.0  tần suất mẫu = [0.6545 0.2487 0.0968]
T=2.0  tần suất mẫu = [0.5072 0.3015 0.1913]
```

**Liên hệ LLM — nút temperature trên API.** Khi tự chạy model local (Ollama, llama.cpp, mlx-lm), bạn chỉnh T thoải mái và thấy đúng hiệu ứng trên. Với API thương mại tháng 10/2026, tình hình đã khác:

| Nhà cung cấp | Tài liệu chính thức nói gì về temperature |
| --- | --- |
| Anthropic (Claude) | Tham số `temperature` (0–1, mặc định 1,0) đã bị đánh dấu deprecated. Các model ra sau Claude Opus 4.6 chỉ chấp nhận giá trị 1,0; giá trị khác bị lỗi 400. `top_k`, `top_p` cũng tương tự ([Create a Message](https://platform.claude.com/docs/en/api/messages/create)). |
| Google (Gemini 3) | Khuyến nghị mạnh giữ temperature ở mặc định 1,0; đặt thấp hơn có thể gây lặp vòng hoặc giảm chất lượng suy luận ([Gemini 3 guide](https://ai.google.dev/gemini-api/docs/gemini-3)). |
| OpenAI | Hướng dẫn chuyển đổi cho dòng model mới yêu cầu bỏ `temperature`, `top_p` khi reasoning effort khác `none` ([Latest model guide](https://developers.openai.com/api/docs/guides/latest-model)). |

Ý nghĩa: các model có suy luận (reasoning) được tinh chỉnh để hoạt động tốt nhất ở T = 1, tức lấy mẫu đúng theo phân phối mà chúng học được. Cơ chế chia logits cho T vẫn là thứ bạn phải hiểu: nó có trong mọi trình sinh văn bản local và trong distillation (chia T > 1 để làm mềm phân phối của mô hình thầy).

### Hiểu lầm thường gặp

- **"Truyền xác suất (đã softmax) vào `F.cross_entropy`."** Sai. Hàm này nhận logits và tự làm log\_softmax. Truyền xác suất vào sẽ softmax hai lần: loss vẫn chạy nhưng sai và học rất chậm.
- **"Trừ max làm thay đổi xác suất một chút."** Không. Về toán, kết quả giống hệt; chỉ khác là không bị tràn số.
- **"Entropy cao là mô hình tệ."** Không hẳn. Sau từ "tôi thích ăn" có hàng trăm món hợp lý; một mô hình tốt phải có entropy cao ở đó. Tệ là khi cross-entropy so với dữ liệu cao.
- **"Perplexity 20 của model A tốt hơn perplexity 25 của model B."** Chỉ đúng khi cùng tokenizer và cùng tập kiểm tra. Tokenizer cắt token ngắn hơn thường cho perplexity mỗi token thấp hơn.

## Lab tuần 4 — Xúc xắc, softmax và entropy tiếng Việt

Lab gồm ba phần ứng với buổi 1–3, cộng một phần mở rộng tuỳ chọn. Tất cả chạy trên CPU, dùng **PC hoặc MacBook Air M3** đều được. Tổng thời gian code khoảng 5–6 giờ, phần còn lại của mỗi buổi dành cho đọc nguồn chính.

### Cấu trúc thư mục

```
w04-xacsuat/
├── data/
│   ├── vi.txt            # văn bản tiếng Việt (bước 3)
│   └── en.txt            # văn bản tiếng Anh (bước 3)
├── dice.py               # bước 1 — buổi 1
├── softmax_ce.py         # bước 2 — buổi 2
├── get_wiki.py           # bước 3 — hạ tầng lấy dữ liệu (code đầy đủ)
├── entropy_text.py       # bước 4 — buổi 3
├── ce_text.py            # bước 5 — mở rộng tuỳ chọn
└── README.md             # bước 6
```

### Bước 0 — Môi trường

**Mục tiêu:** có Python ≥ 3.10, NumPy và PyTorch. Chạy trên PC (Ubuntu/WSL2) hoặc Mac.

```bash
mkdir -p w04-xacsuat/data && cd w04-xacsuat
python3 -m venv .venv && source .venv/bin/activate
pip install numpy torch          # PC: wheel PyPI mặc định (CUDA 13.0) vẫn chạy CPU bình thường; Mac: wheel có MPS
python -c "import numpy, torch; print(numpy.__version__, torch.__version__)"
```

**Kết quả kỳ vọng:** in ra hai số phiên bản, PyTorch ≥ 2.11 trên PC. Nếu đã có venv từ tuần trước, dùng lại.

### Bước 1 — Xúc xắc lệch (buổi 1)

**Mục tiêu:** mô phỏng 10.000 lần tung, ước lượng xác suất bằng tần suất (MLE), tính kỳ vọng, phương sai, và xem sai số giảm theo n.

```python
# dice.py
import numpy as np

P_TRUE = np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.5])   # xúc xắc lệch
FACES = np.arange(1, 7)

def simulate(n, seed=0):
    rng = np.random.default_rng(seed)
    # TODO: trả về mảng n kết quả tung, lấy từ FACES theo xác suất P_TRUE (dùng rng.choice)
    ...

def estimate_probs(rolls):
    # TODO: đếm số lần ra mỗi mặt 1..6 rồi chia cho tổng số lần tung
    # Gợi ý: np.bincount(rolls, minlength=7) trả về 7 số, phần tử 0 là mặt "0" không tồn tại
    ...

def expectation(values, probs):
    # TODO: Σ x · p(x), trả về float
    ...

def variance(values, probs):
    # TODO: Σ (x - E)^2 · p(x), trả về float
    ...

if __name__ == "__main__":
    rolls = simulate(10_000)
    p_hat = estimate_probs(rolls)
    print("p_hat        =", p_hat.round(4))
    print("sai lệch max =", round(float(np.abs(p_hat - P_TRUE).max()), 4))
    print(f"E lý thuyết = {expectation(FACES, P_TRUE):.3f} | E từ p_hat = {expectation(FACES, p_hat):.3f} | mean mẫu = {rolls.mean():.3f}")
    print(f"Var lý thuyết = {variance(FACES, P_TRUE):.3f} | Var mẫu = {rolls.var():.3f}")
    # Sai số giảm theo n như thế nào?
    for n in [100, 1_000, 10_000, 100_000]:
        err = np.abs(estimate_probs(simulate(n, seed=1)) - P_TRUE).max()
        print(f"n={n:>6}: sai lệch max = {err:.4f}")
```

**Chạy:** `python dice.py`

**Kết quả kỳ vọng** (bản lời giải chạy thật với numpy 2.x; nếu bạn dùng `rng.choice(FACES, size=n, p=P_TRUE)` sẽ ra đúng các số này):

```
p_hat        = [0.1033 0.1016 0.0959 0.0988 0.0994 0.501 ]
sai lệch max = 0.0041
E lý thuyết = 4.500 | E từ p_hat = 4.492 | mean mẫu = 4.492
Var lý thuyết = 3.250 | Var mẫu = 3.293
n=   100: sai lệch max = 0.0300
n=  1000: sai lệch max = 0.0150
n= 10000: sai lệch max = 0.0047
n=100000: sai lệch max = 0.0011
```

**Tự kiểm tra:**

- `p_hat.sum()` phải bằng 1 (sai số dấu phẩy động cỡ 1e-12 là bình thường).
- `E từ p_hat` phải bằng `mean mẫu`. Đây không phải trùng hợp: trung bình mẫu chính là kỳ vọng theo phân phối tần suất.
- Khác seed: sai lệch max ở n = 10.000 nằm khoảng 0,003–0,01. Sai số giảm khoảng √10 ≈ 3,2 lần mỗi khi n tăng 10 lần (quy luật 1/√n).

### Bước 2 — Softmax và cross-entropy ổn định số (buổi 2)

**Mục tiêu:** tự viết `softmax`, `log_softmax`, `cross_entropy` và gradient của nó bằng NumPy; kiểm tra khớp `torch.nn.functional.cross_entropy` kể cả với logits cỡ hàng nghìn.

```python
# softmax_ce.py
import numpy as np

def softmax(z):
    # TODO: softmax theo trục cuối, ổn định số (trừ max theo từng hàng, nhớ keepdims=True)
    ...

def log_softmax(z):
    # TODO: z - m - log(sum(exp(z - m))) với m là max từng hàng
    # KHÔNG được viết np.log(softmax(z)): xác suất cực nhỏ làm tròn về 0 → log(0) = -inf
    ...

def cross_entropy(logits, targets):
    # TODO: logits (N, C), targets (N,) là chỉ số lớp
    # Lấy log xác suất của lớp đúng ở từng hàng, đổi dấu, lấy trung bình, trả về float
    ...

def cross_entropy_grad(logits, targets):
    # TODO: đạo hàm của cross_entropy (trung bình) theo logits = (softmax - one_hot) / N
    ...

def main():
    rng = np.random.default_rng(0)
    logits = rng.normal(size=(8, 10)) * 3        # 8 mẫu, 10 lớp
    targets = rng.integers(0, 10, size=8)
    big = logits * 1000                          # logits cực lớn để thử ổn định số

    ours = cross_entropy(logits, targets)
    ours_big = cross_entropy(big, targets)
    print(f"CE của mình        : {ours:.6f}")
    print(f"CE của mình (×1000): {ours_big:.2f}")
    print("Tổng mỗi hàng softmax ≈ 1:", np.allclose(softmax(logits).sum(-1), 1.0))

    try:
        import torch
        import torch.nn.functional as F
    except ImportError:
        print("Chưa cài torch, bỏ qua phần so sánh.")
        return
    z = torch.tensor(logits, requires_grad=True)          # float64
    t = torch.tensor(targets)                             # int64
    ref = F.cross_entropy(z, t)
    ref.backward()
    ref_big = F.cross_entropy(torch.tensor(big), t).item()
    print(f"CE của PyTorch     : {ref.item():.6f} | chênh = {abs(ours - ref.item()):.2e}")
    print(f"CE PyTorch (×1000) : {ref_big:.2f} | chênh = {abs(ours_big - ref_big):.2e}")
    g_diff = np.abs(cross_entropy_grad(logits, targets) - z.grad.numpy()).max()
    print(f"Gradient chênh max : {g_diff:.2e}")

if __name__ == "__main__":
    main()
```

**Chạy:** `python softmax_ce.py`

**Kết quả kỳ vọng:** ba dòng đầu (phần NumPy, đã chạy thật với bản lời giải):

```
CE của mình        : 5.644306
CE của mình (×1000): 5077.58
Tổng mỗi hàng softmax ≈ 1: True
```

Ba dòng sau (so với PyTorch): `CE của PyTorch` phải là `5.644306`, `CE PyTorch (×1000)` là `5077.58`, mọi cột "chênh" nhỏ hơn 1e-6. Vì cả hai bên đều tính bằng float64, chênh lệch thường chỉ cỡ 1e-15 hoặc bằng 0. CE 5,64 lớn hơn ln 10 = 2,30 vì logits ngẫu nhiên nhân 3 rất "tự tin" và thường tự tin sai.

**Tự kiểm tra thêm (nên viết thành assert):**

- Logits toàn 0 với C lớp → CE phải bằng ln C. Với C = 10: 2,302585.
- Cộng 100 vào mọi logit → CE không đổi.
- Logits (2; 1; 0,1), nhãn 0 → CE = 0,4170 (Bài giảng 2, mục 3).
- Mỗi hàng của `cross_entropy_grad` có tổng bằng 0 (vì softmax tổng 1, one-hot tổng 1).

### Bước 3 — Lấy dữ liệu văn bản tiếng Việt và tiếng Anh

**Mục tiêu:** có `data/vi.txt` và `data/en.txt`, mỗi file ít nhất 50.000 ký tự, đã chuẩn hoá Unicode **NFC**.

**Vì sao phải chuẩn hoá NFC.** Chữ "ế" có thể lưu là 1 ký tự dựng sẵn (U+1EBF, dạng NFC) hoặc 3 ký tự: "e" + dấu mũ + dấu sắc (dạng NFD). Hai dạng hiển thị giống hệt nhưng Python coi là khác nhau. "Tiếng Việt" dài 10 ký tự ở NFC và 14 ký tự ở NFD. Văn bản copy từ nhiều nguồn (đặc biệt từ macOS hoặc PDF) có thể trộn hai dạng. Không chuẩn hoá thì phép đếm ký tự sai.

**Cách A (khuyến nghị) — tải qua Wikipedia API.** Đây là hạ tầng, code đầy đủ, không cần thư viện ngoài. Nó dùng tham số `prop=extracts&explaintext=1` của extension [TextExtracts](https://www.mediawiki.org/wiki/Extension:TextExtracts) để lấy văn bản thuần.

```python
# get_wiki.py
import json
import pathlib
import time
import unicodedata
import urllib.parse
import urllib.request

# Cùng chủ đề ở hai ngôn ngữ để so sánh công bằng hơn
TITLES = {
    "vi": ["Hà Nội", "Việt Nam", "Phở", "Sông Hồng", "Trí tuệ nhân tạo"],
    "en": ["Hanoi", "Vietnam", "Pho", "Red River (Asia)", "Artificial intelligence"],
}
HEADERS = {"User-Agent": "w04-xacsuat-lab/0.1 (bai tap ca nhan)"}  # Wikipedia yêu cầu có User-Agent

def fetch_plaintext(lang, title):
    params = {"action": "query", "prop": "extracts", "explaintext": 1,
              "titles": title, "exsectionformat": "plain", "format": "json", "formatversion": 2}
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    page = data["query"]["pages"][0]
    return page.get("extract", "")            # bài không tồn tại → chuỗi rỗng

def main():
    out = pathlib.Path("data"); out.mkdir(exist_ok=True)
    for lang, titles in TITLES.items():
        parts = []
        for t in titles:
            text = fetch_plaintext(lang, t)
            print(f"{lang} | {t}: {len(text)} ký tự")
            parts.append(text)
            time.sleep(1)                     # lịch sự với máy chủ
        text = unicodedata.normalize("NFC", "\n".join(parts))   # chuẩn hoá NFC trước khi lưu
        (out / f"{lang}.txt").write_text(text, encoding="utf-8")
        print(f"→ data/{lang}.txt: {len(text)} ký tự")

if __name__ == "__main__":
    main()
```

**Chạy:** `python get_wiki.py` (cần mạng). **Kết quả kỳ vọng:** mỗi bài in ra vài nghìn đến vài chục nghìn ký tự; mỗi file tổng từ khoảng 50.000 ký tự trở lên. Bài nào in ra 0 ký tự thì tên bài sai; mở Wikipedia, chép đúng tiêu đề vào `TITLES`.

**Cách B — thủ công.** Mở 5 bài trên vi.wikipedia.org và 5 bài cùng chủ đề trên en.wikipedia.org. Bôi đen phần thân bài, dán vào `data/vi.txt` và `data/en.txt` (lưu UTF-8). Sau đó chuẩn hoá lại cho chắc:

```bash
python -c "import unicodedata,pathlib;[pathlib.Path(p).write_text(unicodedata.normalize('NFC',pathlib.Path(p).read_text(encoding='utf-8')),encoding='utf-8') for p in ['data/vi.txt','data/en.txt']]"
```

**Tự kiểm tra:**

```bash
python -c "import unicodedata as u;t=open('data/vi.txt',encoding='utf-8').read();print(len(t), u.is_normalized('NFC',t))"
```

Phải in ra số ≥ 50000 và `True`.

### Bước 4 — Entropy phân phối ký tự (buổi 3)

**Mục tiêu:** ước lượng phân phối ký tự bằng phép đếm (MLE), tính entropy theo bit, so sánh tiếng Việt với tiếng Anh, và xem NFD làm thay đổi kết quả ra sao.

```python
# entropy_text.py
import math
import sys
import unicodedata
from collections import Counter

def load_text(path, form="NFC", lower=True):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    text = unicodedata.normalize(form, text)       # chuẩn hoá Unicode
    if lower:
        text = text.lower()
    text = " ".join(text.split())                  # gộp xuống dòng/khoảng trắng thừa thành 1 dấu cách
    return text

def char_distribution(text):
    # TODO: đếm từng ký tự (Counter), trả về dict {ký tự: tần suất}, tổng tần suất = 1
    ...

def entropy_bits(dist):
    # TODO: H = -Σ p log2 p, bỏ qua p = 0
    ...

if __name__ == "__main__":
    for path in sys.argv[1:]:
        t = load_text(path)
        d = char_distribution(t)
        H = entropy_bits(d)
        top = sorted(d.items(), key=lambda kv: -kv[1])[:8]
        print(f"{path}: {len(t)} ký tự, {len(d)} ký tự khác nhau, "
              f"H = {H:.3f} bit/ký tự, log2(số ký tự) = {math.log2(len(d)):.3f}")
        print("  top:", ", ".join(f"{c!r}:{p:.3f}" for c, p in top))
        t_nfd = load_text(path, form="NFD")
        print(f"  NFD: {len(t_nfd)} ký tự, {len(set(t_nfd))} khác nhau, "
              f"H = {entropy_bits(char_distribution(t_nfd)):.3f} bit")
```

**Chạy:** `python entropy_text.py data/vi.txt data/en.txt`

**Kết quả kỳ vọng.** Bản lời giải đã chạy thật trên hai đoạn văn mẫu ngắn (khoảng 1.600 ký tự mỗi ngôn ngữ, cùng chủ đề thủ đô/khí hậu/ẩm thực):

```
data/vi.txt: 1614 ký tự, 85 ký tự khác nhau, H = 4.829 bit/ký tự, log2(số ký tự) = 6.409
  top: ' ':0.226, 'n':0.094, 'h':0.074, 't':0.054, 'g':0.042, 'i':0.039, 'c':0.037, 'm':0.031
  NFD: 2095 ký tự, 37 khác nhau, H = 4.458 bit
data/en.txt: 1534 ký tự, 27 ký tự khác nhau, H = 4.146 bit/ký tự, log2(số ký tự) = 4.755
  top: ' ':0.169, 'e':0.099, 't':0.074, 'a':0.073, 'n':0.072, 'r':0.057, 'o':0.054, 's':0.050
  NFD: 1534 ký tự, 27 khác nhau, H = 4.146 bit
```

Với dữ liệu Wikipedia thật, số của bạn sẽ khác vì có thêm chữ số, dấu câu, tên riêng nước ngoài. Khoảng hợp lý (ước tính, không phải số đo): tiếng Anh 4,1–4,5 bit và 40–150 ký tự khác nhau; tiếng Việt 4,7–5,2 bit và 110–250 ký tự khác nhau. Điều cần thấy, bất kể số cụ thể:

- H(vi) > H(en) ở dạng NFC, chênh khoảng 0,5–0,8 bit.
- Ở tiếng Việt, NFD làm số ký tự khác nhau giảm mạnh và H mỗi ký tự giảm, nhưng văn bản dài ra khoảng 25–30%. Ở tiếng Anh, NFC và NFD gần như giống hệt.
- Dấu cách là ký tự phổ biến nhất ở cả hai. Ở tiếng Việt tỷ lệ dấu cách cao hơn vì mỗi âm tiết viết tách rời.

**Tự kiểm tra:**

- `sum(d.values())` phải bằng 1.
- 0 ≤ H ≤ log2(số ký tự khác nhau). Nếu H vượt log2, hàm entropy sai.
- Thử `entropy_bits({'a': 0.5, 'b': 0.5})` → 1,0; `entropy_bits({'a': 1.0})` → 0.

**Giải thích cần viết vào README (ít nhất 5 câu):** vì sao H(vi) cao hơn; tổng lượng thông tin mỗi **âm tiết** hay mỗi **câu** có nhất thiết cao hơn không (gợi ý: so số ký tự cần để viết cùng một ý); NFD thay đổi gì và điều đó liên quan thế nào đến việc tokenizer xử lý tiếng Việt.

### Bước 5 (mở rộng, tuỳ chọn) — Cross-entropy và perplexity của mô hình unigram ký tự

**Mục tiêu:** thấy tận mắt rằng cross-entropy trên dữ liệu mới ≥ entropy, và mô hình học từ ngôn ngữ này đoán ngôn ngữ kia rất tệ.

```python
# ce_text.py
import math, sys
from collections import Counter
from entropy_text import load_text

def unigram_ce(train, test, alpha=1.0):
    counts = Counter(train)
    total = len(train)
    V = len(set(train) | set(test))                     # bộ ký tự chung
    # TODO: với mỗi ký tự c trong test, q(c) = (counts[c] + alpha) / (total + alpha * V)  (làm mượt cộng-1)
    # TODO: trả về trung bình -log2 q(c) trên toàn bộ test
    ...

vi, en = load_text(sys.argv[1]), load_text(sys.argv[2])
cut_vi, cut_en = int(0.8 * len(vi)), int(0.8 * len(en))
for name, tr, te in [("vi→vi", vi[:cut_vi], vi[cut_vi:]),
                     ("en→en", en[:cut_en], en[cut_en:]),
                     ("en→vi", en, vi[cut_vi:])]:
    ce = unigram_ce(tr, te)
    print(f"{name}: CE = {ce:.3f} bit/ký tự, perplexity = {2**ce:.1f}")
```

**Chạy:** `python ce_text.py data/vi.txt data/en.txt`

**Kết quả kỳ vọng** (đã chạy trên văn bản mẫu ngắn; với dữ liệu Wikipedia của bạn, số sẽ khác):

```
vi→vi: CE = 4.882 bit/ký tự, perplexity = 29.5
en→en: CE = 4.149 bit/ký tự, perplexity = 17.7
en→vi: CE = 5.669 bit/ký tự, perplexity = 50.9
```

Các quan hệ cần thấy: CE(vi→vi) nhỉnh hơn H(vi) một chút; CE(en→vi) cao hơn hẳn. Chênh lệch đó chính là KL giữa phân phối hai ngôn ngữ. Perplexity 2^CE dùng cơ số 2 vì CE đang tính bằng bit.

### Nếu bị kẹt

**`dice.py`**

- Gợi ý nhẹ: `rng.choice` nhận tham số `p=` là xác suất của từng phần tử.
- Gợi ý mạnh: `return rng.choice(FACES, size=n, p=P_TRUE)`; `counts = np.bincount(rolls, minlength=7)[1:]` rồi `return counts / len(rolls)`.

**`softmax_ce.py`**

- Gợi ý nhẹ: mọi phép `max`, `sum` theo trục cuối cần `axis=-1, keepdims=True` để broadcasting đúng với mảng (N, C).
- Gợi ý vừa: lấy phần tử đúng ở mỗi hàng bằng fancy indexing `lp[np.arange(N), targets]`, không dùng vòng for.
- Gợi ý mạnh: `m = z.max(axis=-1, keepdims=True)`; `return z - m - np.log(np.exp(z - m).sum(axis=-1, keepdims=True))`. Gradient: `g = softmax(logits); g[np.arange(N), targets] -= 1; return g / N`.
- Ra `nan` với logits ×1000: bạn quên trừ max, hoặc đang làm `np.log(softmax(z))`.
- Gradient chênh đúng gấp 8 lần: quên chia N.

**`entropy_text.py`**

- Gợi ý nhẹ: `Counter(text)` đếm sẵn mọi ký tự.
- Gợi ý mạnh: `total = sum(counts.values())`; `return {c: n / total for c, n in counts.items()}`; `return -sum(p * math.log2(p) for p in dist.values() if p > 0)`.
- `UnicodeDecodeError`: file không phải UTF-8. Mở bằng trình soạn thảo, lưu lại dạng UTF-8.
- NFD cho kết quả y hệt NFC với tiếng Việt: bạn chuẩn hoá trước rồi mới đọc lại từ biến cũ, hoặc quên truyền `form="NFD"`.

**`get_wiki.py`**

- `HTTP Error 403`: thiếu User-Agent. Giữ nguyên `HEADERS`.
- Mạng chặn Wikipedia: chuyển sang Cách B (copy thủ công).

### Tiêu chí đạt

| Hạng mục | Đạt khi |
| --- | --- |
| `dice.py` | E lý thuyết = 4,500; Var = 3,250; sai lệch max ở n = 10.000 dưới 0,015 |
| `softmax_ce.py` | Khớp PyTorch dưới 1e-6 ở cả logits thường và logits ×1000; gradient khớp dưới 1e-6; có assert ln C |
| Dữ liệu | Mỗi file ≥ 50.000 ký tự, `is_normalized('NFC')` trả về True |
| `entropy_text.py` | H(vi) > H(en) ở NFC; số liệu nằm trong khoảng hợp lý hoặc có giải thích vì sao lệch |
| README | Trả lời đủ 4 câu hỏi tuần và phần giải thích entropy |

### Bước 6 — README cần nộp

`README.md` gồm các mục sau:

1. **Máy và môi trường:** PC hay Mac, phiên bản Python, NumPy, PyTorch.
2. **Xúc xắc:** dán output `dice.py`; một câu về quy luật sai số giảm theo n.
3. **Softmax/CE:** dán output `softmax_ce.py`; giải thích bằng lời của bạn vì sao bản naive ra `nan` và bản trừ max thì không.
4. **Entropy:** bảng 2 hàng (vi, en) × các cột: số ký tự, số ký tự khác nhau, H (NFC), H (NFD); đoạn giải thích ít nhất 5 câu.
5. **Trả lời 4 câu hỏi tuần:** vì sao trừ max; loss khi p = 0,9 và p = 0,01; entropy cao nghĩa là gì; perplexity liên hệ cross-entropy ra sao.
6. **(Tuỳ chọn)** Output `ce_text.py` và một câu về KL giữa hai ngôn ngữ.
7. **Chỗ còn chưa hiểu:** 1–3 gạch đầu dòng, mang đi hỏi ở buổi review.

## Bài tập có lời giải

Mười hai bài, từ dễ đến khó. Làm trên giấy trước, máy tính bỏ túi được phép. Bài 7, Bài 10 và Bài 12 có thêm phần code NumPy, chạy trên CPU (PC hoặc Mac). Chỉ xem lời giải sau khi đã có đáp số của mình. Mọi con số trong lời giải đã được kiểm lại bằng code. Log mặc định là ln (nats), trừ khi đề ghi bit.

### Bài 1 (Dễ) — Kỳ vọng và phương sai

Biến ngẫu nhiên X là số token "rác" trong một câu trả lời ngắn, nhận giá trị 0, 1, 2 với xác suất 0,2; 0,5; 0,3. (a) Bảng này có phải phân phối hợp lệ không? (b) Tính E\[X\]. (c) Tính Var\[X\] bằng công thức E\[X²\] − (E\[X\])².

**Lời giải.**

1. Mọi xác suất nằm trong \[0, 1\] và 0,2 + 0,5 + 0,3 = 1. Hợp lệ.
2. E\[X\] = 0 × 0,2 + 1 × 0,5 + 2 × 0,3 = 0 + 0,5 + 0,6 = 1,1.
3. E\[X²\] = 0 × 0,2 + 1 × 0,5 + 4 × 0,3 = 0,5 + 1,2 = 1,7. Var\[X\] = 1,7 − 1,1² = 1,7 − 1,21 = 0,49. Độ lệch chuẩn √0,49 = 0,7.

Chú ý: E\[X\] = 1,1 không phải một giá trị X nhận được. Kỳ vọng là trung bình dài hạn, không phải kết quả hay gặp nhất (giá trị hay gặp nhất là 1).

### Bài 2 (Dễ) — Xác suất biên, có điều kiện và Bayes

Bảng xác suất đồng thời của từ trước X và từ sau Y:

| X \\ Y | đi | ăn | học |
| --- | --- | --- | --- |
| tôi | 0,15 | 0,10 | 0,25 |
| bạn | 0,20 | 0,25 | 0,05 |

Tính: (a) P(X = tôi) và P(Y = học); (b) P(học | tôi); (c) P(tôi | học); (d) X và Y có độc lập không?

**Lời giải.**

1. Tổng cả bảng = 0,5 + 0,5 = 1, hợp lệ. P(tôi) = 0,15 + 0,10 + 0,25 = 0,50 (cộng hàng). P(học) = 0,25 + 0,05 = 0,30 (cộng cột).
2. P(học | tôi) = P(tôi, học) / P(tôi) = 0,25 / 0,50 = 0,5. Thu nhỏ vũ trụ về hàng "tôi" rồi chuẩn hoá lại: hàng (0,15; 0,10; 0,25) chia 0,5 thành (0,3; 0,2; 0,5), tổng bằng 1.
3. P(tôi | học) = P(tôi, học) / P(học) = 0,25 / 0,30 ≈ 0,833. Khác hẳn câu (b): đảo chiều điều kiện là một câu hỏi khác.
4. Kiểm tra một ô: P(tôi, đi) = 0,15, còn P(tôi) × P(đi) = 0,5 × 0,35 = 0,175. Khác nhau, nên không độc lập. Chỉ cần một ô sai là đủ kết luận.

### Bài 3 (Dễ) — Bảng loss cần thuộc

(a) Tính −ln p và −log₂ p với p = 0,9; 0,5; 0,01; 0,001. (b) Mô hình có loss 2,0 nats trên một token. Nó gán xác suất bao nhiêu cho token đúng?

**Lời giải.**

| p | −ln p (nats) | −log₂ p (bits) |
| --- | --- | --- |
| 0,9 | 0,105 | 0,152 |
| 0,5 | 0,693 | 1,000 |
| 0,01 | 4,605 | 6,644 |
| 0,001 | 6,908 | 9,966 |

Quy luật: giảm p đi 10 lần thì loss tăng thêm ln 10 = 2,303 nats (hay log₂ 10 = 3,322 bits). Từ 0,01 sang 0,001: 4,605 + 2,303 = 6,908.

(b) loss = −ln p nên p = e^(−loss) = e^(−2) ≈ 0,135. Đây là phép đổi ngược hay dùng khi đọc log train: loss 2,0 nghĩa là "trung bình hình học" xác suất cho token đúng khoảng 13,5%.

### Bài 4 (Vừa) — Quy tắc chuỗi, NLL và perplexity

Một mô hình gán: P(tôi) = 0,05; P(đi | tôi) = 0,2; P(học | tôi đi) = 0,3. (a) Tính P("tôi đi học"). (b) Tính tổng log-likelihood và NLL trung bình mỗi token. (c) Tính perplexity theo hai cách.

**Lời giải.**

1. P = 0,05 × 0,2 × 0,3 = 0,003.
2. ln 0,05 = −2,996; ln 0,2 = −1,609; ln 0,3 = −1,204. Tổng = −5,809. NLL trung bình = 5,809 / 3 = 1,936 nats/token.
3. Cách 1: PPL = e^1,936 ≈ 6,93. Cách 2: PPL = (1 / P)^(1/n) = (1 / 0,003)^(1/3) = 333,3^(1/3) ≈ 6,93. Hai cách khớp vì e^(trung bình −ln p) chính là nghịch đảo trung bình hình học của các xác suất.

Ý nghĩa: ở mỗi bước, mô hình phân vân như chọn đều giữa khoảng 7 từ.

### Bài 5 (Vừa) — Softmax, trừ max và gradient

Logits z = (3; 1; 0; −1), nhãn đúng là lớp 1 (logit bằng 1, đếm từ 0). (a) Tính softmax bằng cách trừ max. (b) Tính cross-entropy theo hai cách: −ln p₁ và log-sum-exp. (c) Tính gradient theo logits. (d) Nếu cộng 1000 vào mọi logit thì (a)–(c) đổi thế nào?

**Lời giải.**

1. max = 3. z − 3 = (0; −2; −3; −4). e mũ: (1; 0,1353; 0,0498; 0,0183), tổng 1,2034. p = (0,831; 0,1125; 0,0414; 0,0152).
2. −ln 0,1125 = 2,185. Cách log-sum-exp: LSE = 3 + ln 1,2034 = 3,185; loss = LSE − z₁ = 3,185 − 1 = 2,185. Khớp.
3. Gradient = p − y = (0,831; 0,1125 − 1; 0,0414; 0,0152) = (0,831; −0,8875; 0,0414; 0,0152). Tổng các phần tử bằng 0. Gradient descent trừ gradient, nên logit đúng tăng, logit 3 bị kéo xuống mạnh nhất vì nó đang "cướp" nhiều xác suất nhất.
4. Không đổi gì. Softmax chỉ phụ thuộc hiệu giữa các logit. Bản không trừ max sẽ tính e^1003 = inf và ra nan; bản trừ max vẫn ra đúng kết quả trên.

### Bài 6 (Vừa) — Entropy, cross-entropy, KL

Dữ liệu thật p = (0,5; 0,25; 0,25). Mô hình q chia đều (1/3; 1/3; 1/3). Tính theo bit: (a) H(p); (b) H(p, q); (c) KL(p ‖ q); (d) KL(q ‖ p).

**Lời giải.**

1. H(p) = 0,5 × 1 + 0,25 × 2 + 0,25 × 2 = 1,5 bit (vì −log₂ 0,5 = 1, −log₂ 0,25 = 2).
2. H(p, q) = −Σ p log₂ q = −log₂(1/3) × (0,5 + 0,25 + 0,25) = log₂ 3 = 1,585 bit.
3. KL(p ‖ q) = 1,585 − 1,5 = 0,085 bit. Đây là số bit lãng phí mỗi ký hiệu khi mã hoá dữ liệu p bằng mã thiết kế cho q.
4. H(q, p) = −(1/3)(log₂ 0,5 + 2 log₂ 0,25) = (1/3)(1 + 4) = 1,667 bit. H(q) = log₂ 3 = 1,585. KL(q ‖ p) = 1,667 − 1,585 = 0,082 bit. Gần nhưng không bằng câu (c): KL không đối xứng.

Kiểm tra nhanh: H(p, q) ≥ H(p) luôn đúng. Nếu bạn ra H(p, q) < H(p), có lỗi dấu hoặc đổi chỗ p, q.

### Bài 7 (Vừa) — MLE và vấn đề xác suất 0

Tung một xúc xắc 20 lần, số lần ra mặt 1–6 là (0, 3, 4, 2, 5, 6). (a) Viết ước lượng MLE. (b) Tung thêm 4 lần được 1, 6, 6, 3. Tính log-likelihood của 4 lần này theo MLE. (c) Sửa bằng làm mượt Laplace (Laplace smoothing): cộng 1 vào mọi ô đếm rồi chia lại. Tính lại (b).

**Lời giải.**

1. MLE = đếm chia tổng: (0; 0,15; 0,2; 0,1; 0,25; 0,3).
2. Lần tung đầu ra mặt 1, mà MLE gán P(1) = 0. ln 0 = −∞, nên cả tổng bằng −∞. Một sự kiện "chưa thấy" làm hỏng toàn bộ đánh giá.
3. Laplace: (c + 1) / (20 + 6). P(1) = 1/26 ≈ 0,0385; P(3) = 5/26 ≈ 0,1923; P(6) = 7/26 ≈ 0,2692. Log-likelihood = ln(1/26) + 2 ln(7/26) + ln(5/26) = −3,258 − 2,624 − 1,649 = −7,531.

Kiểm tra bằng code:

```python
import numpy as np

counts = np.array([0, 3, 4, 2, 5, 6])          # số lần ra mặt 1..6 trong 20 lần tung
test = np.array([1, 6, 6, 3])                  # 4 lần tung mới

p_mle = counts / counts.sum()
p_lap = (counts + 1) / (counts.sum() + 6)      # làm mượt Laplace: cộng 1 vào mọi ô

with np.errstate(divide="ignore"):             # tắt cảnh báo log(0)
    print("MLE    :", p_mle.round(4), " log-lik test =", np.log(p_mle[test - 1]).sum())
print("Laplace:", p_lap.round(4), " log-lik test =", round(np.log(p_lap[test - 1]).sum(), 3))
```

Kết quả (đã chạy, numpy 2.x):

```
MLE    : [0.   0.15 0.2  0.1  0.25 0.3 ]  log-lik test = -inf
Laplace: [0.0385 0.1538 0.1923 0.1154 0.2308 0.2692]  log-lik test = -7.531
```

Liên hệ: mô hình bigram đếm cặp từ tuần sau gặp đúng vấn đề này với cặp từ chưa thấy. Mạng nơ-ron tránh được vì softmax không bao giờ cho xác suất đúng bằng 0.

### Bài 8 (Vừa) — Temperature với hai token

Hai token có logits (1; 0). Tính xác suất của token đầu với T = 0,5; 1; 2; 10. Khi T → 0 và T → ∞ thì sao? Chứng minh softmax của hai logits (z₁; z₂) bằng sigmoid của hiệu z₁ − z₂.

**Lời giải.**

1. Với hai token, p₁ = e^(z₁/T) / (e^(z₁/T) + e^(z₂/T)). Chia cả tử và mẫu cho e^(z₁/T): p₁ = 1 / (1 + e^(−(z₁ − z₂)/T)) = σ((z₁ − z₂)/T). Đây là hàm sigmoid sẽ gặp ở tuần 5.
2. Ở đây z₁ − z₂ = 1. T = 0,5: σ(2) = 0,881. T = 1: σ(1) = 0,731. T = 2: σ(0,5) = 0,622. T = 10: σ(0,1) = 0,525.
3. T → 0: σ(+∞) = 1, luôn chọn token đầu (greedy). T → ∞: σ(0) = 0,5, chia đều.

### Bài 9 (Khó) — Kiểm tra loss ban đầu

(a) Mô hình mới khởi tạo, từ vựng V = 50.257 (GPT-2) và V = 32.000. Loss bước đầu nên xấp xỉ bao nhiêu? (b) Bạn thấy loss bước đầu là 25 với V = 50.257. Chuyện gì đang xảy ra? (c) Sau khi train, loss trên tập kiểm tra là 3,0 nats/token. Đổi ra perplexity và bit/token.

**Lời giải.**

1. Mô hình mới khởi tạo có logits gần 0, nên softmax gần đều, mỗi token nhận khoảng 1/V. Loss ≈ −ln(1/V) = ln V. Với V = 50.257: ln V ≈ 10,825. Với V = 32.000: ≈ 10,373.
2. 25 lớn hơn ln V rất nhiều. Mô hình đang "tự tin mà sai": logits ban đầu quá lớn, dồn xác suất vào vài token ngẫu nhiên. Nguyên nhân hay gặp: khởi tạo trọng số lớp cuối với độ lệch chuẩn quá lớn, hoặc truyền nhầm xác suất/one-hot sai kiểu vào hàm loss. Sửa trước khi train, vì mô hình sẽ phí nhiều bước đầu chỉ để "hạ nhiệt".
3. PPL = e^3,0 ≈ 20,09. Bit/token = 3,0 / ln 2 ≈ 4,33. Hai con số này và 3,0 nats là ba cách nói cùng một điều.

### Bài 10 (Khó) — Kiểm tra gradient p − y bằng sai phân

Viết code kiểm tra công thức gradient của cross-entropy theo logits (p − y) bằng sai phân trung tâm (tuần 3): (f(z + h) − f(z − h)) / 2h, với 5 logits ngẫu nhiên và nhãn lớp 2.

**Lời giải.** Hàm loss viết bằng log-sum-exp cho ổn định số. Sau đó nhích từng logit một lượng h, đo loss thay đổi bao nhiêu.

```python
import numpy as np

def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()

def ce(z, t):                                  # cross-entropy qua log-sum-exp
    m = z.max()
    return m + np.log(np.exp(z - m).sum()) - z[t]

rng = np.random.default_rng(0)
z, t, h = rng.normal(size=5), 2, 1e-6
g = softmax(z) - np.eye(5)[t]                  # công thức p - y
num = np.array([(ce(z + h * e, t) - ce(z - h * e, t)) / (2 * h) for e in np.eye(5)])
print("công thức :", g.round(6))
print("sai phân  :", num.round(6))
print("chênh max :", f"{np.abs(g - num).max():.1e}", "| tổng gradient:", f"{g.sum():.1e}")
```

Kết quả (đã chạy):

```
công thức : [ 0.202373  0.156379 -0.661404  0.198202  0.104451]
sai phân  : [ 0.202373  0.156379 -0.661404  0.198202  0.104451]
chênh max : 1.5e-10 | tổng gradient: 9.7e-17
```

Chênh lệch cỡ 1e-10 là sai số của chính phép sai phân, không phải lỗi công thức. Tổng gradient bằng 0 (sai số dấu phẩy động) vì p và y đều có tổng 1. Đây là kỹ thuật gradient check bạn sẽ dùng lại ngay ở tuần 5 cho logistic regression.

### Bài 11 (Khó) — So perplexity giữa hai tokenizer

Mô hình A có perplexity 20 mỗi token, tokenizer của A trung bình 4 ký tự mỗi token. Mô hình B có perplexity 8 mỗi token, trung bình 2 ký tự mỗi token. Cùng tập kiểm tra. Mô hình nào dự đoán văn bản tốt hơn?

**Lời giải.**

1. Perplexity mỗi token không so trực tiếp được vì "một token" của A dài gấp đôi của B. Phải đổi về cùng đơn vị: bit trên mỗi ký tự.
2. A: log₂ 20 = 4,32 bit/token, chia 4 ký tự = 1,08 bit/ký tự.
3. B: log₂ 8 = 3 bit/token, chia 2 ký tự = 1,5 bit/ký tự.
4. A tốt hơn: cần ít bit hơn để mã hoá cùng một đoạn văn bản, dù perplexity mỗi token cao hơn.

Bài học: khi đọc bảng so sánh mô hình, kiểm tra đơn vị trước. Các báo cáo so mô hình khác tokenizer thường dùng bit trên mỗi byte hoặc mỗi ký tự vì lý do này. Tiếng Việt càng cần chú ý, vì nhiều tokenizer cắt tiếng Việt thành token ngắn hơn tiếng Anh.

### Bài 12 (Khó) — Lặp gradient descent trên một mẫu

Logits ban đầu z = (2; 1; 0,1), nhãn đúng là lớp 0. Lặp 20 bước z ← z − 0,5 × (p − y). (a) In loss sau mỗi bước. Loss có giảm đều không, có về 0 không? (b) Giải thích bằng công thức p − y vì sao bước sau giảm ít hơn bước trước. (c) Tổng ba logit thay đổi thế nào qua các bước?

Lời giải.

```python
import numpy as np

def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()

def ce(z, y):                       # -log p[y], viết bằng log-sum-exp
    m = z.max()
    return m + np.log(np.exp(z - m).sum()) - z[y]

z = np.array([2.0, 1.0, 0.1]); y = 0; lr = 0.5
onehot = np.eye(3)[y]
print(f"bước  0: loss = {ce(z, y):.4f}  p đúng = {softmax(z)[y]:.4f}")
prev = ce(z, y)
for step in range(1, 21):
    g = softmax(z) - onehot          # gradient = p - y
    z = z - lr * g
    loss = ce(z, y)
    if step in (1, 2, 3, 5, 10, 20):
        print(f"bước {step:2d}: loss = {loss:.4f}  giảm {prev - loss:.4f}  p đúng = {softmax(z)[y]:.4f}  |g| lớn nhất = {np.abs(g).max():.4f}")
    prev = loss
print("tổng logits:", round(z.sum(), 6))
```

Kết quả (đã chạy, numpy 2.x):

```text
bước  0: loss = 0.4170  p đúng = 0.6590
bước  1: loss = 0.3328  giảm 0.0842  p đúng = 0.7169  |g| lớn nhất = 0.3410
bước  2: loss = 0.2746  giảm 0.0582  p đúng = 0.7599  |g| lớn nhất = 0.2831
bước  3: loss = 0.2326  giảm 0.0420  p đúng = 0.7925  |g| lớn nhất = 0.2401
bước  5: loss = 0.1767  giảm 0.0243  p đúng = 0.8380  |g| lớn nhất = 0.1821
bước 10: loss = 0.1089  giảm 0.0092  p đúng = 0.8968  |g| lớn nhất = 0.1114
bước 20: loss = 0.0608  giảm 0.0028  p đúng = 0.9410  |g| lớn nhất = 0.0616
tổng logits: 3.1
```

- (a) Loss giảm đơn điệu: 0,417 → 0,333 → 0,275 → … → 0,061 sau 20 bước. Nó tiến dần về 0 nhưng không bao giờ bằng 0, vì softmax không bao giờ cho p đúng bằng 1.
- (b) Thành phần gradient của lớp đúng là p₀ − 1. Khi p₀ tăng từ 0,659 lên 0,941, |g| lớn nhất giảm từ 0,341 xuống 0,062. Bước nhỏ hơn thì loss giảm ít hơn: từ 0,084 ở bước 1 còn 0,003 ở bước 20. Mô hình đoán càng đúng thì học càng chậm.
- (c) Tổng logits giữ nguyên 3,1 (= 2 + 1 + 0,1). Lý do: các thành phần của p − y luôn có tổng 0, nên mỗi bước chỉ chuyển "điểm" từ logit sai sang logit đúng.

Liên hệ: khi train LLM, token mô hình đã đoán chắc gần như không đóng góp gradient. Phần lớn việc học đến từ những token nó còn đoán sai.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `ValueError: probabilities do not sum to 1` khi gọi `rng.choice` | Mảng `p` gõ tay có tổng lệch 1 | `assert abs(p.sum() - 1) < 1e-9`; nếu là điểm số chưa chuẩn hoá thì `p = p / p.sum()` |
| Bảng tần suất lệch một cột, mặt 6 biến mất | `np.bincount` đếm từ giá trị 0 | `np.bincount(rolls, minlength=7)[1:]` |
| Phương sai ra số âm hoặc lớn vô lý | Viết `E2 - E` thay vì `E2 - E**2` | Phương sai không bao giờ âm; kiểm lại bằng định nghĩa `((x - E)**2 * p).sum()` |
| np.var và pandas .var() cho hai số khác nhau trên cùng dữ liệu | NumPy mặc định chia n (ddof=0), pandas chia n − 1 (ddof=1). Với \[1, 2, 3, 6\]: NumPy ra 3,5, pandas ra 4,667 | Ghi rõ ddof khi so sánh; với n = 10.000 khác biệt không đáng kể |
| Log-likelihood ra `-inf` | Một giá trị có ước lượng MLE bằng 0 (chưa thấy trong dữ liệu) | Làm mượt Laplace `(counts + 1) / (n + K)` (Bài 7) |
| Softmax ra `nan`, cảnh báo `overflow encountered in exp` | Không trừ max trước khi lấy mũ | `z - z.max(axis=-1, keepdims=True)` |
| Loss ra `inf` dù đã trừ max | Tính `np.log(softmax(z))`: xác suất rất nhỏ làm tròn về 0 | Dùng log-sum-exp: `z - m - log(sum(exp(z - m)))` |
| Mỗi cột softmax có tổng 1, mỗi hàng thì không | Chuẩn hoá sai trục (`axis=0`) | Trục lớp luôn là `axis=-1` (PyTorch: `dim=-1`) |
| Không lỗi nhưng số sai khi N = C (ma trận vuông) | Quên `keepdims=True`, (N,) bị broadcast theo cột | Giữ trục bằng `keepdims=True`; thử với mảng 3 × 3 |
| Loss cao bất thường, học rất chậm, không báo lỗi | Truyền xác suất đã softmax vào `F.cross_entropy` | Truyền logits thô; hàm tự làm `log_softmax` |
| `expected scalar type Long` khi gọi `F.cross_entropy` | Nhãn là float hoặc one-hot | Nhãn là chỉ số lớp, kiểu `torch.long`, shape (N,) |
| Gradient lớn đúng gấp N lần so với PyTorch | Quên chia N khi loss là trung bình | `g / N` |
| Entropy lớn hơn log₂(số ký tự khác nhau) | Quên dấu trừ, hoặc trộn log tự nhiên với log₂ | `-sum(p * log2(p))`; kiểm bằng phân phối (0,5; 0,5) phải ra 1 bit |
| Entropy tiếng Việt thấp bất ngờ, số ký tự khác nhau ít | Văn bản ở dạng NFD, dấu bị tách thành ký tự riêng | `unicodedata.normalize("NFC", text)` ngay sau khi đọc |
| So perplexity hai mô hình ra kết luận ngược | Hai mô hình dùng tokenizer khác nhau | Đổi về bit trên ký tự hoặc trên byte (Bài 11) |

## Câu hỏi tự kiểm tra

Mười hai câu, từ dễ đến khó. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Mọi con số đã kiểm lại bằng Python và NumPy. Log mặc định là ln (nats), trừ khi ghi bit.

### Câu 1. Một phân phối rời rạc hợp lệ cần hai điều kiện gì? Bảng (0,6; 0,3; 0,2) có hợp lệ không?

**Đáp án mẫu.** Biến ngẫu nhiên là một đại lượng nhận giá trị theo may rủi, ví dụ token tiếp theo. Phân phối của nó hợp lệ khi mọi xác suất nằm trong \[0, 1\] và tổng các xác suất bằng 1. Bảng (0,6; 0,3; 0,2) có tổng 1,1 nên không hợp lệ, dù từng số đều nằm trong \[0, 1\]. Nếu đó chỉ là điểm số chưa chuẩn hoá, chia mỗi số cho tổng: (0,545; 0,273; 0,182). Softmax làm đúng việc chuẩn hoá này, sau khi đã biến logits thành số dương.

### Câu 2. Kỳ vọng là gì? Vì sao loss khi train là một kỳ vọng?

**Đáp án mẫu.** Kỳ vọng là trung bình có trọng số: mỗi giá trị nhân với xác suất của nó rồi cộng lại. Ví dụ X nhận 1, 2, 3 với xác suất 0,5; 0,3; 0,2 thì E\[X\] = 0,5 + 0,6 + 0,6 = 1,7. Kỳ vọng không nhất thiết là một giá trị X nhận được; nó là trung bình dài hạn. Loss mà ta muốn giảm là kỳ vọng của −log p(token đúng) trên toàn bộ phân phối dữ liệu. Không ai tính được tổng trên mọi văn bản, nên ta lấy trung bình trên một batch làm ước lượng của kỳ vọng đó.

### Câu 3. P(A | B) và P(B | A) có bằng nhau không? Cho P(mưa) = 0,3; P(mang ô | mưa) = 0,9; P(mang ô | không mưa) = 0,2. Tính P(mưa | mang ô).

**Đáp án mẫu.** Nói chung là không bằng; đảo chiều điều kiện là hỏi một câu khác. Trước hết tính P(mang ô) bằng cách cộng hai trường hợp: 0,3 × 0,9 + 0,7 × 0,2 = 0,27 + 0,14 = 0,41. Theo Bayes, P(mưa | mang ô) = P(mưa, mang ô) / P(mang ô) = 0,27 / 0,41 ≈ 0,659. Con số này khác hẳn P(mang ô | mưa) = 0,9. Thấy một người mang ô làm khả năng mưa tăng từ 30% lên khoảng 66%, nhưng chưa chắc chắn, vì nhiều người mang ô cả ngày nắng.

```latex
P(A \mid B) = \frac{P(B \mid A)\, P(A)}{P(B)}
```

### Câu 4. Viết quy tắc chuỗi cho chuỗi 4 token. Mô hình gán 0,1; 0,5; 0,4; 0,8 cho từng token theo thứ tự. Xác suất cả chuỗi là bao nhiêu?

**Đáp án mẫu.** Quy tắc chuỗi tách xác suất đồng thời thành tích các xác suất có điều kiện, mỗi token dựa trên mọi token trước nó. Vì vậy LLM chỉ cần học một việc: đoán token tiếp theo khi biết phần đầu. Với bốn số đã cho, P = 0,1 × 0,5 × 0,4 × 0,8 = 0,016. Đây là đẳng thức đúng với mọi phân phối, không phải một giả định.

```latex
P(x_1, x_2, x_3, x_4) = P(x_1)\, P(x_2 \mid x_1)\, P(x_3 \mid x_1, x_2)\, P(x_4 \mid x_1, x_2, x_3)
```

### Câu 5. Vì sao làm việc với log-likelihood thay vì tích xác suất? Vì sao lại cực tiểu NLL chứ không cực đại?

**Đáp án mẫu.** Tích của nhiều số nhỏ hơn 1 tiến về 0 rất nhanh. Một văn bản 1.000 token, mỗi token xác suất 0,1, có tích 10^(−1000); float64 chỉ biểu diễn được tới khoảng 10^(−308), nên kết quả thành đúng 0. Lấy log biến tích thành tổng: 1.000 × ln 0,1 = −2.302,6, một số bình thường. Log đơn điệu tăng nên tham số làm cực đại likelihood cũng làm cực đại log-likelihood. Đổi dấu thành NLL để có một đại lượng dương cần cực tiểu, hợp với thói quen "giảm loss" của gradient descent.

### Câu 6. Tung đồng xu 10 lần, được 3 ngửa. Ước lượng MLE của p(ngửa) là bao nhiêu? Nếu được 0 ngửa thì có vấn đề gì?

**Đáp án mẫu.** MLE chọn tham số làm dữ liệu đã thấy có xác suất cao nhất. Với đồng xu, likelihood là p^3 (1 − p)^7, đạt cực đại tại p̂ = 3 / 10 = 0,3: đúng là đếm chia tổng. Nếu được 0 ngửa thì p̂ = 0. Khi gặp mặt ngửa ở dữ liệu mới, log 0 = −∞ làm hỏng cả phép đánh giá. Cách sửa đơn giản là làm mượt Laplace (Bài 7); mạng nơ-ron tránh được vì softmax không bao giờ ra đúng 0.

### Câu 7. Tính softmax của (1; 2; 3). Cộng 5 vào mọi logit thì sao? Nhân mọi logit với 2 thì sao?

**Đáp án mẫu.** Softmax(1; 2; 3) = (0,090; 0,245; 0,665). Cộng 5 được (6; 7; 8), kết quả giữ nguyên, vì softmax chỉ phụ thuộc hiệu giữa các logit. Nhân 2 được (2; 4; 6), hiệu giữa các logit gấp đôi, nên phân phối nhọn hơn: (0,016; 0,117; 0,867). Thứ tự không đổi trong cả ba trường hợp. Nhân 2 chính là dùng temperature T = 0,5.

### Câu 8. Vì sao phải trừ max trước khi tính softmax? Làm thử với z = (100; 98; 95) ở float32.

**Đáp án mẫu.** float32 tràn trên khi mũ vượt khoảng 88,7, nên e^100 thành inf, inf / inf = nan, và tính thẳng cho (nan; nan; nan). Trừ max 100 được (0; −2; −5), không đổi kết quả vì chỉ hiệu là quan trọng. e mũ: (1; 0,1353; 0,0067), tổng 1,1421, nên p = (0,876; 0,118; 0,006). Cho loss, dùng log-sum-exp: LSE = 100 + ln 1,1421 = 100,133. Nếu nhãn là lớp 2 thì loss = 100,133 − 95 = 5,133, không cần tính np.log(softmax(z)), vốn ra −inf khi một xác suất làm tròn về 0.

```latex
\log \sum_j e^{z_j} = m + \log \sum_j e^{z_j - m}, \qquad m = \max_j z_j
```

### Câu 9. Logits (1; 0; −1), nhãn đúng là lớp 2. Tính loss và gradient theo logits. Gradient cho biết gì?

**Đáp án mẫu.** p = softmax(1; 0; −1) = (0,665; 0,245; 0,090). Loss = −ln 0,090 = 2,408 nats, khá cao vì mô hình dồn xác suất vào lớp 0. Gradient = p − onehot = (0,665; 0,245; 0,090 − 1) = (0,665; 0,245; −0,910), tổng bằng 0. Gradient descent trừ gradient, nên logit đúng được đẩy lên mạnh, logit lớp 0 bị kéo xuống nhiều nhất vì nó "cướp" nhiều xác suất nhất. Với F.cross\_entropy, truyền logits thô (không softmax trước), nhãn kiểu long; mặc định reduction là trung bình, nên gradient mỗi mẫu bị chia cho N.

### Câu 10. Dữ liệu thật p = (0,8; 0,2), mô hình q = (0,5; 0,5). Tính theo bit H(p), H(p, q), KL(p ‖ q) và KL(q ‖ p).

**Đáp án mẫu.** H(p) = −(0,8 log₂ 0,8 + 0,2 log₂ 0,2) = 0,722 bit. H(p, q) = −(0,8 + 0,2) × log₂ 0,5 = 1 bit. KL(p ‖ q) = 1 − 0,722 = 0,278 bit: số bit phí thêm mỗi ký hiệu khi dùng mã thiết kế cho q. Đổi chiều, H(q, p) = 1,322 bit, H(q) = 1 bit, nên KL(q ‖ p) = 0,322 bit, khác 0,278: KL không đối xứng. Khi train, H(p) cố định theo dữ liệu, nên cực tiểu cross-entropy cũng chính là cực tiểu KL, tức kéo q về gần p.

```latex
\mathrm{KL}(p \,\|\, q) = H(p, q) - H(p) = \sum_x p(x) \log \frac{p(x)}{q(x)} \ge 0
```

### Câu 11. Loss trên tập kiểm tra là 2,5 nats/token. Đổi ra perplexity và bit/token. Ở bước 0, mô hình với V = 50.000 cho loss 4,0: có đáng lo không?

**Đáp án mẫu.** Perplexity = e^2,5 ≈ 12,18, nghĩa là mỗi bước mô hình phân vân như chọn đều giữa khoảng 12 token. Bit/token = 2,5 / ln 2 ≈ 3,61. Ở bước 0, logits gần 0 nên softmax gần đều, loss phải xấp xỉ ln 50.000 ≈ 10,82. Loss 4,0 ngay từ đầu là thấp đáng ngờ: mô hình chưa học gì mà đã đoán tốt, nên nhiều khả năng có lỗi dữ liệu, ví dụ quên dịch nhãn (đích trùng đầu vào) hoặc đáp án lọt vào đầu vào. Ngược lại, loss cao hơn hẳn ln V cho thấy logits khởi tạo quá lớn (Bài 9).

### Câu 12. Logits (3; 1; 0). Tính phân phối với T = 0,5; 1; 2. Temperature thay đổi gì và không thay đổi gì?

**Đáp án mẫu.** Chia logits cho T rồi softmax. T = 0,5 cho (0,980; 0,018; 0,002), entropy 0,154 bit. T = 1 cho (0,844; 0,114; 0,042), entropy 0,756 bit. T = 2 cho (0,629; 0,231; 0,140), entropy 1,307 bit. Temperature không đổi thứ tự token, nên không đổi token có xác suất lớn nhất; nó chỉ đổi độ nhọn, nên entropy tăng theo T. T → 0 thành greedy, T → ∞ thành chia đều; T = 1 là lấy mẫu đúng theo phân phối mô hình đã học, cũng là giá trị các API có suy luận hiện nay khuyến nghị giữ.

### Nguồn đọc thêm

- [d2l.ai, mục 2.6 Probability and Statistics](https://d2l.ai/chapter_preliminaries/probability.html): biến ngẫu nhiên, xác suất có điều kiện, Bayes, kỳ vọng (2.6.3 đến 2.6.6).
- [d2l.ai, mục 4.1 Softmax Regression](https://d2l.ai/chapter_linear-classification/softmax-regression.html): softmax, log-likelihood, gradient p − y (4.1.2.2), entropy và cross-entropy (4.1.3).
- [Chris Olah, Visual Information Theory](https://colah.github.io/posts/2015-09-Visual-Information/): entropy, cross-entropy và KL bằng hình, đọc các mục Codes đến Cross-Entropy.
- [3Blue1Brown, Bayes' theorem](https://www.3blue1brown.com/lessons/bayes-theorem): cách nghĩ về xác suất có điều kiện bằng diện tích, hợp với Câu 3.
- [PyTorch, torch.nn.functional.cross\_entropy](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.cross_entropy.html): đầu vào là logits chưa chuẩn hoá, nhãn là chỉ số lớp, mặc định reduction='mean' và ignore\_index=-100.
