# Tuần 7 — Mô hình ngôn ngữ đầu tiên

## Tổng quan tuần 7 — Mô hình ngôn ngữ đầu tiên (Lab 3)

Claude, Gemini và ChatGPT làm đúng một việc lặp đi lặp lại: nhìn đoạn văn đã có, đưa ra xác suất cho token kế tiếp. Tuần này bạn tự làm việc đó ở dạng nhỏ nhất: đoán **ký tự** kế tiếp của một cái tên. Bạn đi ba bước: bảng đếm → mạng nơ-ron một lớp → MLP có embedding. Bước cuối chính là kiến trúc Bengio 2003, tổ tiên trực tiếp của GPT.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Tính tay bảng bigram và NLL trung bình của một tập 5 tên; kết quả khớp code đến 4 chữ số thập phân.
2. Giải thích vì sao một xác suất 0 làm loss thành vô cùng, và sửa bằng smoothing.
3. Train bigram bằng mạng nơ-ron (one-hot × W → softmax → NLL) và chỉ ra bằng số rằng loss tiến về loss của bảng đếm.
4. Viết MLP ngữ cảnh 3 ký tự trên 4.000 tên tiếng Việt có dấu; loss validation dưới **0,90** (bigram khoảng 1,57).
5. Chạy lưới 3 cỡ embedding × 3 learning rate, ghi bảng kết quả, sinh 20 tên và nhận xét lỗi.

### Kiến thức cần có

| Cần | Học ở đâu | Dùng tuần này để |
| --- | --- | --- |
| Softmax, log, cross-entropy | Phần 0 — Xác suất và thông tin | Biến điểm số thành xác suất, tính loss |
| Autograd, `loss.backward()` | Lab 1 (micrograd) | Train mạng bigram và MLP |
| MLP, train/val, overfitting | Lab 2 (MLP MNIST) | Lớp ẩn tanh, chia dữ liệu 80/10/10 |
| Tensor, shape, indexing, broadcasting | Phần 0 — Python và numpy | Tra embedding `C[X]`, chuẩn hoá hàng |

### Bản đồ khái niệm

| Khái niệm tuần này | Xuất hiện lại ở đâu |
| --- | --- |
| Mô hình ngôn ngữ = P(token kế \| quá khứ) | Mọi LLM; tuần sau thay ký tự bằng token BPE (Lab 4) |
| Token đặc biệt bắt đầu/kết thúc `.` | `<\|endoftext\|>`, token BOS/EOS trong tokenizer thật |
| NLL trung bình (cross-entropy) | Loss pretraining của GPT; perplexity = e mũ NLL |
| Lấy mẫu `torch.multinomial` | Sinh văn bản: temperature, top-k, top-p (tuần 10) |
| One-hot × W = tra bảng | `nn.Embedding` ở mọi Transformer |
| Embedding C | Ma trận embedding token của GPT (lớp đầu tiên) |
| Cửa sổ ngữ cảnh cố định | "Context length"; Transformer mở rộng lên hàng trăm nghìn token |
| Minibatch, train/val/test | Mọi lần train từ Lab 5 trở đi |

### Lịch 4 buổi (≈ 12 giờ)

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Bigram bằng bảng đếm, lấy mẫu, NLL, smoothing | Bài giảng 1 + [makemore Part 1](https://www.youtube.com/watch?v=PaCmpygFfXo) nửa đầu (đến hết phần smoothing) | `bigram_count.py` chạy trên `names.txt`; loss ≈ 2,45 | 3 |
| 2 | Bigram bằng mạng nơ-ron: one-hot, softmax, gradient descent | Bài giảng 2 mục 1–3 + makemore Part 1 nửa sau | `gom_ten.py`, `ten_viet.txt` (4.000 tên); bảng so loss đếm vs mạng | 3 |
| 3 | MLP Bengio 2003, minibatch, chia 80/10/10 | Bài giảng 2 mục 4–7 + [makemore Part 2](https://www.youtube.com/watch?v=TCH_1BHY58I) | `mlp.py` chạy; loss val < 0,90 | 3 |
| 4 | Lưới siêu tham số, sinh 20 tên, tự kiểm tra | Hướng dẫn lab bước 6–8, Bài tập, Câu hỏi | Bảng 9 dòng, `samples.txt`, README | 3 |

**Máy dùng:** MacBook Air M3, chạy trên CPU là đủ (mô hình dưới 30.000 tham số; mỗi lần train 20.000 bước mất vài chục giây). PC với RTX 5060 cũng chạy được nhưng không cần GPU. Không có lệnh CUDA nào trong tuần này.

## Bài giảng 1 — Bigram bằng bảng đếm: xác suất, lấy mẫu, NLL

Xem kèm: [makemore Part 1](https://www.youtube.com/watch?v=PaCmpygFfXo), nửa đầu video (từ đầu đến khoảng phút 1:03, hết đoạn "model smoothing"). Mốc thời gian là xấp xỉ; xem mục chương trong phần mô tả video để nhảy đúng đoạn. Karpathy dùng `names.txt` (khoảng 32.000 tên tiếng Anh). Bài giảng này dùng 5 tên Việt để bạn tính tay được từng con số.

### 1. Mô hình ngôn ngữ là gì

**Vì sao cần.** Máy cần một cách chấm điểm "chuỗi này có hợp lý không" và một cách tạo ra chuỗi mới. Mô hình ngôn ngữ (language model) làm cả hai việc. Claude hay ChatGPT khi trả lời bạn chỉ là lặp lại: tính xác suất token kế, chọn một token, nối vào, làm tiếp.

**Trực giác.** Bạn nghe "Nguyễn Văn ..." và đoán tiếp. "An", "Bình", "Nam" rất có thể; "Thị" gần như không. Bạn đang cầm trong đầu một phân phối xác suất trên "phần kế tiếp", dựa vào "phần đã nghe". Mô hình ngôn ngữ chính là phân phối đó, viết thành số.

**Định nghĩa.** Mô hình ngôn ngữ cho biết P(token kế | các token đã có). Tuần này token là một ký tự. Xác suất cả chuỗi bằng tích các xác suất từng bước (quy tắc chuỗi, chain rule):

```latex
P(c_1, c_2, \dots, c_T) = \prod_{t=1}^{T} P(c_t \mid c_1, \dots, c_{t-1})
```

Công thức này luôn đúng, không phải xấp xỉ. Khó chỉ nằm ở chỗ: "quá khứ" có thể rất dài, không thể lập bảng cho mọi quá khứ. Mỗi loại mô hình là một cách cắt gọn quá khứ:

| Mô hình | Nhìn bao nhiêu quá khứ | Tuần |
| --- | --- | --- |
| Bigram | 1 ký tự ngay trước | 7 (bài này) |
| MLP Bengio | cửa sổ cố định, ví dụ 3 ký tự | 7 (Bài giảng 2) |
| Transformer (GPT) | toàn bộ ngữ cảnh, đến hàng trăm nghìn token | 9–10 |

**Bigram** (hai ký tự liền nhau) giả định ký tự kế chỉ phụ thuộc ký tự ngay trước nó:

```latex
P(c_t \mid c_1, \dots, c_{t-1}) \approx P(c_t \mid c_{t-1})
```

### 2. Ký tự đặc biệt bắt đầu/kết thúc

**Vì sao cần.** Mô hình phải biết hai điều: tên thường **bắt đầu** bằng chữ gì, và khi nào thì **dừng**. Không có tín hiệu dừng, lúc sinh tên nó sẽ viết mãi.

**Cách làm.** Thêm ký tự `.` vào đầu và cuối mỗi tên. Tên "an" thành `. a n .`, cho 3 cặp: (`.`,a), (a,n), (n,`.`). Cặp (`.`,a) dạy "tên hay mở đầu bằng a". Cặp (n,`.`) dạy "sau n hay kết thúc". Karpathy ban đầu dùng hai ký tự `<S>` và `<E>`, rồi gộp thành một `.` vì `<E>` không bao giờ đứng trước và `<S>` không bao giờ đứng sau. Gộp lại bảng bớt một hàng và một cột toàn số 0.

**Liên hệ LLM.** Tokenizer thật có token đặc biệt cùng vai trò, ví dụ `<|endoftext|>` của GPT-2. Trong chatbot, token kết thúc lượt nói là thứ khiến model ngừng trả lời.

### 3. Bảng đếm bigram — ví dụ tính tay

Tập dữ liệu: 5 tên `an`, `anh`, `hà`, `lan`, `nam`. Các ký tự xếp theo thứ tự Unicode: a, h, l, m, n, à (chữ `à` có mã lớn hơn nên đứng cuối). Gán số: `.`=0, a=1, h=2, l=3, m=4, n=5, à=6. Vậy từ vựng (vocabulary) có V = 7 ký tự.

Liệt kê cặp của từng tên:

- `an` → (.,a) (a,n) (n,.)
- `anh` → (.,a) (a,n) (n,h) (h,.)
- `hà` → (.,h) (h,à) (à,.)
- `lan` → (.,l) (l,a) (a,n) (n,.)
- `nam` → (.,n) (n,a) (a,m) (m,.)

Tổng cộng 18 cặp. Đếm vào bảng N, hàng là ký tự trước, cột là ký tự sau:

| trước \\ sau | . | a | h | l | m | n | à | tổng hàng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| . | 0 | 2 | 1 | 1 | 0 | 1 | 0 | 5 |
| a | 0 | 0 | 0 | 0 | 1 | 3 | 0 | 4 |
| h | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 2 |
| l | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| m | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| n | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 4 |
| à | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |

Kiểm tra nhanh: tổng các hàng = 5 + 4 + 2 + 1 + 1 + 4 + 1 = 18, đúng số cặp. Hàng `.` có tổng 5 vì có 5 tên, mỗi tên bắt đầu một lần.

### 4. Chuẩn hoá hàng: từ số đếm sang xác suất

**Vì sao cần.** Số đếm chưa phải xác suất. Ta cần mỗi hàng cộng lại bằng 1, để hàng "a" là một phân phối trên "ký tự sau a".

**Tính tay.** Chia mỗi ô cho tổng hàng của nó:

- Hàng a: m = 1/4 = 0,25; n = 3/4 = 0,75. Sau "a", ba phần tư khả năng là "n".
- Hàng `.`: a = 2/5 = 0,4; h = l = n = 1/5 = 0,2.
- Hàng n: `.` = 2/4 = 0,5; a = h = 0,25.
- Hàng h: `.` = 0,5; à = 0,5. Các hàng l, m, à có một ô bằng 1.

```latex
P(b \mid a) = \frac{N[a, b]}{\sum_{j} N[a, j]}
```

**Code.** Chạy trên Mac (CPU), PyTorch bất kỳ bản ≥ 2.0.

```python
import torch

words = ["an", "anh", "hà", "lan", "nam"]
chars = sorted(set("".join(words)))           # ['a','h','l','m','n','à']
stoi = {c: i + 1 for i, c in enumerate(chars)} # ký tự -> số, chừa số 0 cho '.'
stoi["."] = 0
itos = {i: c for c, i in stoi.items()}         # số -> ký tự
V = len(stoi)                                  # 7

N = torch.zeros((V, V), dtype=torch.int32)
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):            # duyệt từng cặp liền nhau
        N[stoi[c1], stoi[c2]] += 1
print(N)

P = N.float()
P = P / P.sum(dim=1, keepdim=True)            # chuẩn hoá từng HÀNG
print(P[stoi["a"]])
print(P.sum(dim=1))                            # mọi hàng phải bằng 1
```

Kết quả kỳ vọng:

```
tensor([[0, 2, 1, 1, 0, 1, 0],
        [0, 0, 0, 0, 1, 3, 0],
        [1, 0, 0, 0, 0, 0, 1],
        [0, 1, 0, 0, 0, 0, 0],
        [1, 0, 0, 0, 0, 0, 0],
        [2, 1, 1, 0, 0, 0, 0],
        [1, 0, 0, 0, 0, 0, 0]], dtype=torch.int32)
tensor([0.0000, 0.0000, 0.0000, 0.0000, 0.2500, 0.7500, 0.0000])
tensor([1., 1., 1., 1., 1., 1., 1.])
```

**Bẫy broadcasting.** `P.sum(dim=1, keepdim=True)` có shape (7, 1), chia sẽ được mở rộng theo cột: đúng là chia theo hàng. Quên `keepdim=True` thì tổng có shape (7,). Broadcasting coi nó là (1, 7) và chia theo **cột**. Code không báo lỗi, nhưng mô hình sai. Karpathy dành hẳn một đoạn video (quanh phút 36–50) cho lỗi này. Luôn kiểm tra `P.sum(dim=1)` toàn số 1.

**Vì sao ví dụ nhỏ hay giấu lỗi này.** Lỗi chỉ lộ ra khi các hàng có tổng khác nhau. Với N = \[\[1, 3\], \[2, 2\]\], hai hàng cùng tổng 4, nên chia đúng hay chia sai đều ra \[\[0,25; 0,75\]; \[0,5; 0,5\]\]. Đổi hàng 2 thành \[2, 6\] (tổng 8): cách đúng ra \[\[0,25; 0,75\]; \[0,25; 0,75\]\]. Cách sai chia cả cột 2 cho 8, nên hàng 1 thành (0,25; 0,375), cộng lại chỉ 0,625. Vì vậy hãy thử code trên bảng có tổng hàng khác nhau, như bảng 5 tên (5, 4, 2, 1, 1, 4, 1).

```python
import numpy as np

N = np.array([[1., 3.], [2., 6.]])          # tổng hàng 4 và 8
dung = N / N.sum(axis=1, keepdims=True)     # (2, 1): chia theo HÀNG
sai = N / N.sum(axis=1)                     # (2,) bị coi là (1, 2): chia theo CỘT
print(dung, dung.sum(axis=1))
print(sai, sai.sum(axis=1))
```

Kết quả (đã chạy, numpy 2.x):

```
[[0.25 0.75]
 [0.25 0.75]] [1. 1.]
[[0.25  0.375]
 [0.5   0.75 ]] [0.625 1.25 ]
```

### 5. Lấy mẫu: sinh tên mới

**Vì sao cần.** Mô hình ngôn ngữ không chỉ chấm điểm, mà còn **sinh** (generate). Sinh là lặp: đứng ở ký tự hiện tại, bốc ngẫu nhiên ký tự kế theo hàng xác suất, cho đến khi bốc phải `.`.

**Trực giác.** Mỗi hàng là một vòng quay may mắn. Hàng `.` chia vòng thành: a chiếm 40%, h, l, n mỗi chữ 20%. Quay một lần, dừng ở ô nào thì viết chữ đó.

**Tính tay.** Máy tạo số ngẫu nhiên u đều trong \[0, 1), rồi so với xác suất cộng dồn:

1. Hàng `.`: a ∈ \[0; 0,4), h ∈ \[0,4; 0,6), l ∈ \[0,6; 0,8), n ∈ \[0,8; 1). Bốc u = 0,67 → **l**.
2. Hàng l: a có xác suất 1. Bất kỳ u nào → **a**.
3. Hàng a: m ∈ \[0; 0,25), n ∈ \[0,25; 1). Bốc u = 0,10 → **m**.
4. Hàng m: `.` có xác suất 1 → dừng.

Kết quả: "lam". Tên này **không có** trong 5 tên gốc. Mô hình đã ghép các cặp nó từng thấy thành chuỗi mới. Xác suất sinh ra "lam" là 0,2 × 1 × 0,25 × 1 = 0,05.

```mermaid
flowchart LR
    A["ix = 0 (ký tự '.')"] --> B["p = P[ix]"]
    B --> C["ix = multinomial(p)"]
    C --> D{"ix == 0?"}
    D -- "không" --> E["ghi itos[ix]"]
    E --> B
    D -- "có" --> F["trả về tên"]
```

**Code.** `torch.multinomial(p, num_samples=1, replacement=True, generator=g)` bốc chỉ số theo phân phối `p`. `Generator` có seed cố định giúp chạy lại ra cùng kết quả — cần cho việc gỡ lỗi và so sánh.

```python
g = torch.Generator().manual_seed(2147483647)   # seed Karpathy dùng
for _ in range(5):
    ix, out = 0, []
    while True:
        p = P[ix]                                    # phân phối ký tự kế
        ix = torch.multinomial(p, num_samples=1, replacement=True,
                               generator=g).item()
        if ix == 0:                                  # gặp '.' -> dừng
            break
        out.append(itos[ix])
    print("".join(out))
```

Kết quả kỳ vọng: 5 dòng, mỗi dòng là một chuỗi chỉ gồm các cặp có trong bảng, ví dụ `an`, `lam`, `nanh`, `hà`. Chuỗi cụ thể phụ thuộc phiên bản PyTorch, nhưng chạy lại trên cùng máy phải ra y hệt. Tự kiểm tra: không bao giờ có `à` đứng giữa tên, vì hàng à chỉ dẫn tới `.`.

**Thực hành nhỏ: so với mô hình không học gì.** Muốn thấy bảng đã học được gì, cho nó thi với mô hình đoán đều: mọi ô bằng 1/7. Sinh 1.000 tên từ mỗi mô hình rồi so độ dài. Code dùng NumPy, chạy được không cần PyTorch.

```python
import numpy as np

words = ["an", "anh", "hà", "lan", "nam"]
chars = sorted(set("".join(words)))
stoi = {c: i + 1 for i, c in enumerate(chars)}
stoi["."] = 0
itos = {i: c for c, i in stoi.items()}
V = len(stoi)
N = np.zeros((V, V))
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        N[stoi[c1], stoi[c2]] += 1
P = N / N.sum(axis=1, keepdims=True)
P_deu = np.ones((V, V)) / V                 # mô hình "không học gì"

def sinh(P, n, seed=0):
    rng = np.random.default_rng(seed)
    names = []
    for _ in range(n):
        ix, out = 0, []
        while True:
            ix = rng.choice(V, p=P[ix])
            if ix == 0:
                break
            out.append(itos[ix])
        names.append("".join(out))
    return names

for ten, M in [("bảng đếm", P), ("đoán đều", P_deu)]:
    names = sinh(M, 1000)
    L = [len(s) for s in names]
    print(ten, names[:6], round(np.mean(L), 2), max(L), names.count(""))
```

Kết quả (đã chạy, numpy 2.x; ba số cuối là độ dài trung bình, độ dài lớn nhất, số tên rỗng):

```
bảng đếm ['lam', 'nhà', 'hà', 'an', 'lanan', 'am'] 2.45 9 0
đoán đều ['ma', '', 'nàmnlàn', 'à', 'naàlhh', ''] 5.61 40 141
```

Đọc kết quả: mô hình đều ra chuỗi lộn xộn như `naàlhh`, có `à` đứng giữa tên, và có tên dài tới 40 ký tự. Mỗi bước nó chỉ có 1/7 khả năng bốc trúng `.`, nên trung bình đi 7 bước mới dừng, tức 6 ký tự (đo được 5,61). Ngay bước đầu nó đã có 1/7 khả năng dừng, nên 141 trên 1.000 tên là rỗng. Bảng đếm không bao giờ ra tên rỗng vì ô (`.`, `.`) bằng 0, và độ dài trung bình 2,45 gần độ dài 2,6 của 5 tên gốc. Vậy bảng đã học hai thứ: tên dài chừng nào, và chữ nào hay đứng sau chữ nào.

**Liên hệ LLM.** ChatGPT sinh câu trả lời bằng đúng vòng lặp này, chỉ khác ở chỗ `p` do Transformer tính. Tham số "temperature" chỉ là làm nhọn hoặc làm phẳng `p` trước khi bốc (tuần 10).

### 6. Đánh giá: likelihood và NLL trung bình

**Vì sao cần.** Ta cần **một con số** nói mô hình tốt đến đâu. Con số đó vừa để so hai mô hình, vừa để làm loss khi train mạng ở Bài giảng 2.

**Trực giác.** Mô hình tốt là mô hình "không ngạc nhiên" khi đọc dữ liệu thật. Nó gán xác suất cao cho đúng những ký tự thật sự xuất hiện. **Likelihood** là tích các xác suất đó trên toàn bộ dữ liệu.

Tích của hàng nghìn số nhỏ hơn 1 sẽ tràn về 0 trên máy tính. Nên ta lấy log: tích thành tổng. Log của số trong (0, 1\] luôn ≤ 0, nên đổi dấu cho dương. Chia cho số cặp để không phụ thuộc cỡ dữ liệu. Kết quả là **NLL trung bình** (average negative log-likelihood). Thấp hơn là tốt hơn; mô hình hoàn hảo có NLL = 0.

```latex
\mathrm{NLL} = -\frac{1}{n} \sum_{i=1}^{n} \log P(y_i \mid x_i)
```

Ở đây log là log tự nhiên (cơ số e), x\_i là ký tự trước, y\_i là ký tự sau, n là số cặp.

**Tính tay cho tên "an".** Ba cặp: P(a | .) = 0,4; P(n | a) = 0,75; P(. | n) = 0,5.

1. Likelihood = 0,4 × 0,75 × 0,5 = 0,15.
2. Log-likelihood = ln 0,4 + ln 0,75 + ln 0,5 = −0,9163 − 0,2877 − 0,6931 = −1,8971.
3. NLL cả tên = 1,8971; trung bình mỗi cặp = 1,8971 / 3 = 0,6324.

Làm tương tự cho cả 5 tên:

| Tên | Xác suất từng cặp | NLL cả tên |
| --- | --- | --- |
| an | 0,4 · 0,75 · 0,5 | 1,8971 |
| anh | 0,4 · 0,75 · 0,25 · 0,5 | 3,2834 |
| hà | 0,2 · 0,5 · 1 | 2,3026 |
| lan | 0,2 · 1 · 0,75 · 0,5 | 2,5903 |
| nam | 0,2 · 0,25 · 0,25 · 1 | 4,3820 |
| **Tổng** | 18 cặp | **14,4554** |

NLL trung bình = 14,4554 / 18 = **0,8031**.

**Hai mốc để đọc con số.** Mô hình "đoán mù", gán đều 1/V cho mọi ký tự, có NLL = ln V. Với V = 7 là ln 7 = 1,9459. Với 27 ký tự của `names.txt` là ln 27 = 3,2958. Mô hình nào không thấp hơn mốc này là chưa học được gì. Trên `names.txt`, bảng bigram của Karpathy đạt khoảng 2,45.

```python
def nll(words, P):
    log_lik, n = 0.0, 0
    for w in words:
        cs = ["."] + list(w) + ["."]
        for c1, c2 in zip(cs, cs[1:]):
            log_lik += torch.log(P[stoi[c1], stoi[c2]])  # cộng log thay vì nhân
            n += 1
    return -log_lik / n, n

loss, n = nll(words, P)
print(f"{loss.item():.4f} trên {n} cặp")
```

Kết quả kỳ vọng: `0.8031 trên 18 cặp`.

**Liên hệ LLM.** Đây chính là loss cross-entropy mà mọi LLM tối thiểu hoá khi pretraining, chỉ khác token là mảnh từ. **Perplexity** = e mũ NLL, đọc là "mô hình phân vân giữa khoảng bao nhiêu lựa chọn". NLL 0,8031 → perplexity e^0,8031 ≈ 2,23 lựa chọn mỗi bước.

### 7. Smoothing: vì sao xác suất 0 làm loss vô cùng

**Vì sao cần.** Bảng đếm gán xác suất 0 cho mọi cặp chưa từng thấy. Gặp một tên mới chứa cặp đó, likelihood bằng 0. Mà ln 0 = −∞, nên NLL = +∞. Một cặp lạ làm hỏng cả phép đo.

**Tính tay.** Chấm tên "han" bằng bảng trên. Các cặp: P(h | .) = 0,2; P(a | h) = **0**; P(n | a) = 0,75; P(. | n) = 0,5. Tích bằng 0, NLL = ∞. Trong khi "han" là một âm tiếng Việt hoàn toàn bình thường.

**Cách sửa: đếm giả (add-k smoothing).** Cộng thêm k vào mọi ô trước khi chuẩn hoá:

```latex
P_k(b \mid a) = \frac{N[a, b] + k}{\sum_{j} N[a, j] + k V}
```

Với k = 1, hàng h trở thành (1+1, 0+1, 1, 1, 1, 1, 1+1) chia cho 2 + 7 = 9. Vậy P(a | h) = 1/9 = 0,1111. NLL của "han" giờ là 6,2999 — lớn nhưng hữu hạn.

**Cái giá phải trả.** Smoothing lấy bớt xác suất của cặp đã thấy để chia cho cặp chưa thấy. Trên chính 5 tên, NLL trung bình tăng từ 0,8031 lên 1,4479 khi k = 1. Trên 4.000 tên Việt của lab (60 ký tự), kết quả đo thật là:

| k | Loss train | Loss val |
| --- | --- | --- |
| 0 | 1,5664 | 1,5703 |
| 0,01 | 1,5671 | 1,5710 |
| 0,1 | 1,5734 | 1,5774 |
| 1 | 1,6278 | 1,6324 |

Tập val này tình cờ không có cặp lạ nào, nên k = 0 vẫn hữu hạn. Nhưng chỉ cần một tên chứa cặp lạ là k = 0 nổ thành ∞. Bài học: cần k > 0, và k nhỏ hợp với bảng thưa (3.388 trên 3.600 ô bằng 0). Karpathy dùng k = 1 vì bảng 27 × 27 của `names.txt` dày hơn nhiều.

```python
for k in [0, 1]:
    Pk = (N + k).float()
    Pk = Pk / Pk.sum(dim=1, keepdim=True)
    print(k, f"{nll(words, Pk)[0].item():.4f}", f"{nll(['han'], Pk)[0].item():.4f}")
```

Kết quả kỳ vọng:

```
0 0.8031 inf
1 1.4479 1.5750
```

(Cột cuối là NLL **trung bình mỗi cặp** của "han": 6,2999 / 4 = 1,5750.)

**Liên hệ LLM.** Mạng nơ-ron kết thúc bằng softmax, mà softmax không bao giờ ra đúng 0. Nên LLM không cần "đếm giả". Nhưng ý tưởng "đừng quá tự tin" vẫn sống dưới dạng regularization và label smoothing. Bài giảng 2 sẽ thấy smoothing tương đương một số hạng phạt trọng số.

### Hiểu lầm thường gặp

- **"Bigram chỉ để học chơi, LLM khác hẳn."** Sai. LLM cũng là P(token kế | quá khứ), cũng lấy mẫu từng bước, cũng tối thiểu hoá NLL. Khác biệt là cách tính P và độ dài quá khứ.
- **"NLL thấp trên train nghĩa là mô hình tốt."** Chưa chắc. Bảng 5 tên đạt 0,8031 trên chính nó nhưng cho "han" xác suất 0. Phải đo trên dữ liệu chưa thấy.
- **"Lấy mẫu là chọn ký tự có xác suất cao nhất."** Đó là greedy. Greedy trên bảng trên luôn ra cùng một tên ("an"). Lấy mẫu theo xác suất mới tạo ra tên đa dạng.
- **"`à` là a cộng dấu, nên cùng một ký tự với a."** Với mô hình, `à` là một ký tự riêng, chỉ số riêng, hàng riêng trong bảng. Nó không tự biết `à` gần `a`. Embedding ở Bài giảng 2 mới giúp học được sự gần gũi đó.

## Bài giảng 2 — Từ bảng đếm sang mạng nơ-ron, rồi MLP Bengio 2003

Xem kèm: [makemore Part 1](https://www.youtube.com/watch?v=PaCmpygFfXo) nửa sau (từ khoảng phút 1:03, "the neural network approach", đến hết) cho mục 1–4. [makemore Part 2: MLP](https://www.youtube.com/watch?v=TCH_1BHY58I) toàn bộ cho mục 5–8. Trong Part 2, đoạn đầu (khoảng 2–9 phút) đi qua bài báo Bengio 2003; đoạn khoảng 53–60 phút nói về chia train/val/test. Mốc phút là xấp xỉ.

### 1. Vì sao bỏ bảng đếm

Bảng đếm là mô hình tốt nhất có thể cho bigram. Vấn đề là nó không mở rộng được. Muốn nhìn 3 ký tự trước với 60 ký tự tiếng Việt, bảng cần 60³ = 216.000 hàng × 60 cột = 12.960.000 ô. Hầu hết sẽ bằng 0 vì dữ liệu chỉ có khoảng 47.000 cặp. Nhìn 4 ký tự thì gấp 60 lần nữa.

Mạng nơ-ron giải quyết bằng cách **tính** xác suất từ một số tham số, thay vì **tra** từng ô. Kế hoạch: đầu tiên dựng lại đúng bigram bằng mạng, kiểm tra nó ra cùng kết quả với bảng. Sau đó mới mở rộng ngữ cảnh, điều bảng không làm được.

### 2. Biến dữ liệu thành cặp (x, y)

Mạng cần đầu vào và nhãn dạng số. Mỗi cặp bigram cho một mẫu: x là chỉ số ký tự trước, y là chỉ số ký tự sau. Dùng lại 5 tên và bảng `stoi` của Bài giảng 1 (`.`=0, a=1, h=2, l=3, m=4, n=5, à=6).

```python
import torch
import torch.nn.functional as F

xs, ys = [], []
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        xs.append(stoi[c1])   # đầu vào: ký tự trước
        ys.append(stoi[c2])   # nhãn: ký tự sau
xs, ys = torch.tensor(xs), torch.tensor(ys)
print(xs)
print(ys)
```

Kết quả kỳ vọng (18 mẫu):

```
tensor([0, 1, 5, 0, 1, 5, 2, 0, 2, 6, 0, 3, 1, 5, 0, 5, 1, 4])
tensor([1, 5, 0, 1, 5, 2, 0, 2, 6, 0, 3, 1, 5, 0, 5, 1, 4, 0])
```

Đọc ba cột đầu: (0→1) là (.,a), (1→5) là (a,n), (5→0) là (n,.). Đúng tên "an".

### 3. One-hot × W chính là tra bảng

**Vì sao cần.** Không nên đưa số nguyên 5 vào mạng như một đại lượng. Mạng sẽ hiểu "n (5) lớn gấp 5 lần a (1)", một quan hệ vô nghĩa. Ta cần biểu diễn mỗi ký tự ngang hàng nhau.

**One-hot.** Vector dài V, toàn số 0 trừ một số 1 ở vị trí của ký tự. Với V = 7, chữ a (chỉ số 1) là \[0, 1, 0, 0, 0, 0, 0\].

**Tính tay với V = 3.** Cho W là ma trận 3 × 3:

```
W = [[ 0.1,  0.2,  0.3],
     [ 1.0,  2.0,  0.0],
     [-1.0,  0.5,  0.5]]
```

Nhân x = \[0, 1, 0\] với W. Phần tử cột j của kết quả là 0 × W\[0, j\] + 1 × W\[1, j\] + 0 × W\[2, j\] = W\[1, j\]. Vậy x × W = \[1.0, 2.0, 0.0\], **chính là hàng 1 của W**. Nhân one-hot với ma trận = chọn một hàng.

Nên mạng bigram một lớp có W cỡ V × V, giống hệt bảng N. Khác ở chỗ: hàng của W chứa "điểm thô" (logit), không chứa số đếm.

```python
xenc = F.one_hot(xs, num_classes=V).float()   # (18, 7); phải .float() để nhân ma trận
W = torch.randn((V, V), generator=torch.Generator().manual_seed(0))
print(torch.allclose(xenc @ W, W[xs]))          # nhân one-hot == tra hàng
```

Kết quả kỳ vọng: `True`. Trong thực tế người ta viết `W[xs]`, nhanh hơn nhiều vì không nhân với hàng trăm số 0.

### 4. Logits → softmax → NLL

**Vì sao cần.** Đầu ra của lớp tuyến tính là số thực bất kỳ, có thể âm. Xác suất phải dương và cộng lại bằng 1. Softmax làm việc chuyển đổi đó.

**Trực giác.** Coi logit là log của số đếm. Lấy mũ (exp) được "số đếm giả" luôn dương. Chuẩn hoá hàng y như Bài giảng 1. Softmax = exp rồi chuẩn hoá hàng.

```latex
p_j = \mathrm{softmax}(z)_j = \frac{e^{z_j}}{\sum_{k} e^{z_k}}, \qquad \mathrm{loss} = -\log p_y
```

**Tính tay.** Logit z = \[1, 2, 0\] (hàng vừa tra ở trên), nhãn đúng y = 1.

1. exp: e¹ = 2,7183; e² = 7,3891; e⁰ = 1. Tổng = 11,1073.
2. Chia: p = \[0,2447; 0,6652; 0,0900\]. Tổng = 1.
3. Loss = −ln 0,6652 = 0,4076.
4. Nếu nhãn đúng là y = 2 thì loss = −ln 0,0900 = 2,4076. Mô hình "tự tin sai" bị phạt nặng.

Hai tính chất cần nhớ. Cộng cùng một hằng số vào mọi logit không đổi p: z = \[6, 7, 5\] vẫn cho \[0,2447; 0,6652; 0,0900\]. Gradient của loss theo z cực gọn: p trừ one-hot của y. Ở ví dụ trên là \[0,2447; −0,3348; 0,0900\]. Gradient đẩy logit đúng lên, logit sai xuống, tỉ lệ với mức sai.

**Liên hệ LLM.** Lớp cuối của GPT ra một vector logit dài bằng từ vựng (hàng trăm nghìn token), rồi đi qua đúng softmax này. `F.cross_entropy(logits, y)` gộp softmax + log + lấy trung bình, ổn định số học hơn tự viết.

### 5. Chứng minh bằng số: mạng hội tụ về bảng đếm

Train W bằng gradient descent trên 18 mẫu. Khởi tạo W = 0 để kết quả không phụ thuộc số ngẫu nhiên. Khi W = 0, mọi logit bằng 0, softmax cho đều 1/7. Loss ban đầu phải là ln 7 = 1,9459.

```python
W = torch.zeros((V, V), requires_grad=True)
for step in range(501):
    logits = xenc @ W                                   # (18, 7)
    counts = logits.exp()                               # "số đếm giả"
    probs = counts / counts.sum(1, keepdim=True)        # softmax
    loss = -probs[torch.arange(len(ys)), ys].log().mean()  # NLL trung bình
    if step in (0, 1, 10, 50, 100, 200, 500):
        print(step, f"{loss.item():.4f}")
    W.grad = None
    loss.backward()
    W.data -= 10 * W.grad                               # learning rate 10

P_nn = F.softmax(W, dim=1)
print(P_nn[stoi["a"]])
```

Kết quả kỳ vọng (đã đối chiếu bằng bản numpy float32 cùng thuật toán; số cuối có thể lệch ±0,0001):

```
0 1.9459
1 1.4632
10 0.9063
50 0.8217
100 0.8122
200 0.8076
500 0.8049
tensor([0.0003, 0.0003, 0.0003, 0.0003, 0.2494, 0.7494, 0.0003])
```

So sánh với bảng đếm: loss 0,8049 tiến sát 0,8031. Hàng "a" là (0,2494; 0,7494) so với (0,25; 0,75). Train lâu hơn thì càng sát. Mạng không thể vượt bảng, vì bảng đếm đã là lời giải tối ưu của bài toán bigram.

**Vì sao lại trùng nhau.** Loss tối thiểu khi softmax của hàng W\[a\] bằng tỉ lệ đếm của hàng a. Tức W\[a, b\] ≈ ln N\[a, b\] + hằng số. Với hàng a: ln 1 = 0 và ln 3 = 1,0986. Ô có đếm 0 cần logit → −∞, nên chỉ tiến dần về 0,0003 mà không chạm 0.

**Trên 4.000 tên Việt (số đo thật, numpy).** Cùng code, W = 0, learning rate 50, toàn bộ 47.257 cặp train mỗi bước:

| Bước | Loss train | Loss val |
| --- | --- | --- |
| 0 | 4,0943 (= ln 60) | 4,0943 |
| 100 | 1,6625 | 1,6664 |
| 1.000 | 1,6082 | 1,6092 |
| Bảng đếm k = 0,01 | 1,5671 | 1,5710 |

Mạng tiến về bảng nhưng chậm. Lý do: hàng của ký tự hiếm (như `ỳ`, `ỗ`) nhận ít gradient vì ít xuất hiện. Đây là điểm bạn sẽ ghi vào bảng so sánh ở Lab bước 4.

**Smoothing = regularization.** Cộng vào loss một số hạng λ × trung bình(W²). Số hạng này kéo W về 0, tức kéo phân phối về đều. λ lớn giống k đếm giả lớn. Karpathy dùng λ = 0,01.

```latex
\mathrm{loss} = -\frac{1}{n}\sum_{i}\log p_{i, y_i} + \lambda \cdot \frac{1}{V^2}\sum_{a,b} W_{a,b}^2
```

### 6. MLP Bengio 2003: nhìn 3 ký tự và học embedding

**Vì sao cần.** Bigram chỉ nhìn 1 ký tự. Sau "n", nó không biết đang ở đầu "nguyễn" (sắp ra "g") hay cuối "văn" (sắp kết thúc từ). Bengio và cộng sự (2003) đề xuất: nối embedding của n token trước, đưa qua một lớp ẩn, ra xác suất token kế. Bài báo gốc làm trên từ; ta làm trên ký tự.

**Embedding là gì.** Mỗi ký tự có một vector d số thực, lưu trong ma trận **C** cỡ V × d. Tra embedding của ký tự i là lấy hàng C\[i\]. Theo mục 3, đó cũng là one-hot(i) × C. C được học bằng backprop như mọi tham số khác.

**Trực giác.** One-hot coi mọi ký tự cách nhau đều. Embedding cho phép `à`, `á`, `ạ` nằm gần nhau nếu chúng đứng ở vị trí tương tự. Học được gì về `à` sẽ lan sang `á`. Đây là khả năng **khái quát hoá** (generalization) mà bảng đếm không có.

**Kiến trúc** (cửa sổ 3 ký tự, d = 10, lớp ẩn 200, V = 60):

```mermaid
flowchart LR
    X["3 chỉ số ký tự (3,)"] --> E["tra C: (3, 10)"]
    E --> F["nối: (30,)"]
    F --> H["tanh(· W1 + b1): (200,)"]
    H --> L["· W2 + b2: logits (60,)"]
    L --> S["softmax → P(ký tự kế)"]
```

```latex
h = \tanh\big([C_{x_1}; C_{x_2}; C_{x_3}]\, W_1 + b_1\big), \qquad p = \mathrm{softmax}(h\, W_2 + b_2)
```

**Tạo dữ liệu ngữ cảnh.** Ngữ cảnh bắt đầu bằng ba dấu `.`, rồi trượt dần. Tên "an" cho 3 mẫu:

| Ngữ cảnh (x) | Nhãn (y) |
| --- | --- |
| `. . .` | a |
| `. . a` | n |
| `. a n` | `.` |

Tên "nguyễn văn an" (13 ký tự, tính cả 2 khoảng trắng) cho 14 mẫu: 13 ký tự cộng `.` kết thúc. Khoảng trắng là một ký tự bình thường trong từ vựng.

**Tính tay embedding với V = 3, d = 2.** Cho C = \[\[0, 0\], \[1, −1\], \[0,5; 2\]\]. Ngữ cảnh 2 ký tự (1, 2). Tra C\[1\] = \[1, −1\], C\[2\] = \[0,5; 2\]. Nối thành \[1, −1, 0,5, 2\], vector 4 chiều. Vector này vào lớp ẩn giống mọi MLP ở Lab 2.

**Đếm tham số (V = 60, d = 10, ngữ cảnh 3, ẩn 200):**

| Khối | Shape | Số tham số |
| --- | --- | --- |
| C | 60 × 10 | 600 |
| W1, b1 | 30 × 200, 200 | 6.200 |
| W2, b2 | 200 × 60, 60 | 12.060 |
| **Tổng** |  | **18.860** |

So với 12.960.000 ô của bảng 3 ký tự: nhỏ hơn khoảng 690 lần. Thêm một ký tự ngữ cảnh chỉ thêm 10 × 200 = 2.000 tham số, không nhân 60.

**Embedding hơn one-hot ở đâu.**

|  | One-hot làm đầu vào | Embedding học được |
| --- | --- | --- |
| Cỡ đầu vào với 3 ký tự | 3 × 60 = 180 | 3 × 10 = 30 |
| Quan hệ giữa ký tự | Mọi cặp cách đều nhau | Ký tự dùng giống nhau nằm gần nhau |
| Chia sẻ thống kê | Không | Có: học về `à` giúp `á` |
| Với từ vựng 100.000 token | Vector 100.000 chiều, lãng phí | Vài nghìn chiều |

```python
g = torch.Generator().manual_seed(42)
V, d, block, H = 60, 10, 3, 200
C  = torch.randn((V, d), generator=g)
W1 = torch.randn((block * d, H), generator=g) * (5/3) / (block * d) ** 0.5
b1 = torch.zeros(H)
W2 = torch.randn((H, V), generator=g) * 0.01   # logits ban đầu gần 0
b2 = torch.zeros(V)

X = torch.tensor([[0, 0, 0], [0, 0, 5]])        # 2 ngữ cảnh giả
emb = C[X]                                       # (2, 3, 10): tra bảng
h = torch.tanh(emb.view(-1, block * d) @ W1 + b1)  # (2, 200)
logits = h @ W2 + b2                             # (2, 60)
print(emb.shape, h.shape, logits.shape)
print(sum(p.numel() for p in [C, W1, b1, W2, b2]))
print(f"{F.cross_entropy(logits, torch.tensor([1, 2])).item():.2f}")
```

Kết quả kỳ vọng: `torch.Size([2, 3, 10]) torch.Size([2, 200]) torch.Size([2, 60])`, rồi `18860`. Dòng cuối xấp xỉ 4.09 (≈ ln 60), vì W2 nhỏ làm logits gần 0. Nhân `(5/3)/√30` giữ tanh không bão hoà; makemore Part 3 giải thích kỹ, tuần này chỉ cần dùng.

### 7. Minibatch và chia 80/10/10

**Minibatch — vì sao.** Mỗi bước tính gradient trên cả 47.257 mẫu là chính xác nhưng chậm. Lấy ngẫu nhiên 32 mẫu cho một ước lượng gradient hơi nhiễu nhưng rẻ hơn khoảng 1.500 lần. Đi nhiều bước hơi lệch tốt hơn đi ít bước thật chuẩn. Karpathy tóm lại: hướng gần đúng mà nhanh thì hơn hướng đúng mà chậm.

```python
ix = torch.randint(0, Xtr.shape[0], (32,), generator=g)  # 32 chỉ số ngẫu nhiên
Xb, Yb = Xtr[ix], Ytr[ix]                                # một minibatch
```

Hệ quả: loss trên minibatch nhảy lên xuống. Muốn biết mô hình tốt đến đâu, tính loss trên **toàn bộ** tập train/val sau khi train.

**Kiểm tra sự sống: overfit một tập tí hon.** Trước khi train trên 47.257 mẫu, cho mạng học thuộc 18 mẫu của 5 tên. Một mạng vài trăm tham số phải ép được loss trên 18 mẫu xuống sát đáy. Nếu loss đứng yên quanh ln 7 = 1,9459, code có lỗi (sai shape, sai dấu, quên xoá gradient), và train lâu hơn cũng vô ích.

Đừng chờ loss về 0. Ngữ cảnh `. . .` có 5 mẫu với 4 đáp án (a, a, h, l, n). Ngữ cảnh `. a n` có 2 đáp án: `.` (tên an) và h (tên anh). Cùng đầu vào mà khác đáp án thì không mô hình nào đoán đúng hết. Đáy là NLL của bảng đếm theo từng ngữ cảnh 3 ký tự: (−2 ln 0,4 − 3 ln 0,2 + 2 ln 2) / 18 = (1,8326 + 4,8283 + 1,3863) / 18 = 0,4471. 10 ngữ cảnh còn lại chỉ có một đáp án, đóng góp 0.

Code dưới đây viết backward bằng tay để chạy với NumPy. Trong PyTorch, cả khối backward chỉ là `loss.backward()`.

```python
import numpy as np
from collections import Counter, defaultdict

words = ["an", "anh", "hà", "lan", "nam"]
chars = sorted(set("".join(words)))
stoi = {c: i + 1 for i, c in enumerate(chars)}
stoi["."] = 0
V, block, d, H = len(stoi), 3, 2, 30

X, Y = [], []
for w in words:
    ctx = [0] * block
    for ch in w + ".":
        X.append(ctx)
        Y.append(stoi[ch])
        ctx = ctx[1:] + [stoi[ch]]
X, Y = np.array(X), np.array(Y)                    # (18, 3), (18,)
n = len(Y)

# Đáy lý thuyết: NLL của bảng đếm theo từng ngữ cảnh 3 ký tự
nhom = defaultdict(Counter)
for x, y in zip(map(tuple, X), Y):
    nhom[x][y] += 1
day = -sum(c * np.log(c / sum(cnt.values()))
           for cnt in nhom.values() for c in cnt.values()) / n
print("số mẫu:", n, "| ngữ cảnh khác nhau:", len(nhom), "| đáy:", round(day, 4))

rng = np.random.default_rng(0)
C  = rng.normal(size=(V, d))
W1 = rng.normal(size=(block * d, H)) * 0.5
b1 = np.zeros(H)
W2 = rng.normal(size=(H, V)) * 0.1
b2 = np.zeros(V)
for step in range(3001):
    emb = C[X].reshape(n, -1)                      # (18, 6)
    h = np.tanh(emb @ W1 + b1)                     # (18, 30)
    z = h @ W2 + b2                                # (18, 7)
    z = z - z.max(axis=1, keepdims=True)           # chống tràn số, p không đổi
    p = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(n), Y]).mean()
    if step in (0, 100, 300, 1000, 3000):
        print(step, round(loss, 4))
    # backward viết tay (PyTorch: loss.backward())
    dz = p.copy()
    dz[np.arange(n), Y] -= 1                       # softmax trừ one-hot
    dz /= n
    dW2, db2 = h.T @ dz, dz.sum(0)
    dh = dz @ W2.T * (1 - h ** 2)                  # đạo hàm tanh
    dW1, db1 = emb.T @ dh, dh.sum(0)
    demb = (dh @ W1.T).reshape(n, block, d)
    dC = np.zeros_like(C)
    np.add.at(dC, X, demb)                         # '.' lặp nhiều lần: phải cộng dồn
    for prm, g in ((C, dC), (W1, dW1), (b1, db1), (W2, dW2), (b2, db2)):
        prm -= 0.3 * g
```

Kết quả (đã chạy, numpy 2.x):

```
số mẫu: 18 | ngữ cảnh khác nhau: 12 | đáy: 0.4471
0 1.9118
100 0.5042
300 0.4558
1000 0.4489
3000 0.4476
```

Mạng có 14 + 180 + 30 + 210 + 7 = 441 tham số. Loss đi từ 1,9118 (gần ln 7, vì W2 nhỏ làm logits gần 0) xuống 0,4476: sát đáy 0,4471 nhưng không thấp hơn. Đó là dấu hiệu code đúng. Chú ý dòng `np.add.at`: chỉ số 0 xuất hiện nhiều lần trong X, nên gradient của hàng C\[0\] phải cộng dồn từ mọi lần xuất hiện. Viết `dC[X] += demb` thì mỗi chỉ số trùng chỉ được cộng một lần, gradient sai mà không báo lỗi.

**Chia train/val/test — vì sao.** Mô hình đủ lớn có thể thuộc lòng tập train. Loss train thấp không chứng minh nó sinh được tên mới hợp lý. Ta chia **theo tên** (không theo mẫu, để các ngữ cảnh của một tên không rơi vào hai tập):

| Tập | Tỉ lệ | Số tên | Số mẫu (ngữ cảnh 3) | Dùng để |
| --- | --- | --- | --- | --- |
| Train | 80% | 3.200 | 47.257 | Cập nhật tham số |
| Val | 10% | 400 | 5.866 | Chọn siêu tham số (d, learning rate, cỡ lớp ẩn) |
| Test | 10% | 400 | 5.953 | Báo cáo đúng **một lần** cuối cùng |

Số mẫu trên đo với `ten_viet.txt` sinh bằng script ở Lab, sau `random.seed(42); random.shuffle(words)`.

**Đọc hai đường loss.** Train ≈ val: mô hình còn nhỏ (underfit), có thể tăng cỡ. Train thấp hơn val rõ rệt và khoảng cách cứ tăng: đang thuộc lòng (overfit). Test không được xem khi còn đang chỉnh, nếu không nó thành val thứ hai.

**Kết quả đo thật (bản numpy tương đương, d = 10, learning rate 0,1, 20.000 bước, batch 32, giảm lr 10 lần ở 25% bước cuối):** train 0,784, val 0,811. So với bigram 1,57: một cửa sổ 3 ký tự giảm loss gần một nửa. Mở cửa sổ lên 8 ký tự cho val khoảng 0,73. PyTorch dùng bộ số ngẫu nhiên khác nên số của bạn lệch vài phần trăm.

### 8. Vì sao đây là tổ tiên của GPT

Xếp MLP của bạn cạnh một GPT. Khung giống hệt; chỉ hai ô bị thay.

| Thành phần | MLP tuần này | GPT (Lab 5, Claude/Gemini/ChatGPT) |
| --- | --- | --- |
| Đơn vị | Ký tự (60) | Token BPE (hàng chục đến hàng trăm nghìn) |
| Lớp đầu | Embedding C | Embedding token (+ thông tin vị trí) |
| Xử lý ngữ cảnh | Nối 3 vector → MLP | Nhiều khối Transformer (attention + MLP) |
| Độ dài ngữ cảnh | 3, cố định | Hàng nghìn đến hàng trăm nghìn token |
| Đầu ra | Logits → softmax | Logits → softmax |
| Loss | Cross-entropy | Cross-entropy |
| Sinh | multinomial từng bước | multinomial từng bước (kèm temperature, top-p) |

Điểm yếu của MLP là cửa sổ cố định. Muốn nhìn 1.000 ký tự, lớp đầu phải có 1.000 × d đầu vào, và vị trí nào cũng có trọng số riêng. Transformer giải quyết bằng attention: cùng một bộ trọng số cho mọi vị trí, tự chọn nhìn vào đâu. Lab sẽ cho bạn thấy điểm yếu đó trực tiếp: MLP 3 ký tự hay sinh tên 2 hoặc 4 chữ, vì nó không đếm được đã qua mấy khoảng trắng.

Về các model thương mại: Anthropic, Google và OpenAI đều mô tả model của họ là mô hình ngôn ngữ train bằng dự đoán token kế. Chi tiết kiến trúc của Claude Opus 5.5, Gemini 3.5 hay GPT-5.5 (số lớp, cỡ từ vựng, cỡ embedding) **không được công bố**.

### Hiểu lầm thường gặp

- **"Mạng nơ-ron bigram phải tốt hơn bảng đếm."** Không. Cùng thông tin đầu vào (1 ký tự), bảng đếm đã tối ưu. Mạng chỉ tiến về nó. Lợi ích của mạng chỉ xuất hiện khi mở rộng ngữ cảnh.
- **"Embedding là một phép biến đổi phức tạp."** Nó chỉ là tra hàng trong ma trận C, tương đương one-hot × C. Phức tạp nằm ở chỗ C được học.
- **"Loss minibatch giảm là mô hình đang tốt lên."** Loss trên 32 mẫu dao động mạnh. Chỉ tin loss tính trên toàn tập val.
- **"Dùng test để chọn learning rate cũng được."** Khi đó test thành dữ liệu chọn mô hình, con số báo cáo sẽ lạc quan. Chọn bằng val, báo test một lần.

## Lab 3 — Mô hình ngôn ngữ ký tự cho tên người Việt

Lab đi đúng ba bậc của hai bài giảng, trên 4.000 tên Việt có dấu tự sinh: (1) bigram bằng bảng đếm, (2) bigram bằng mạng một lớp, (3) MLP nhìn 3 ký tự kiểu makemore Part 2. Sau đó (4) chạy lưới 3 cỡ embedding × 3 learning rate, (5) sinh 20 tên, (6) viết README. Mục tiêu số: loss val của MLP dưới 0,90, trong khi bigram khoảng 1,57.

Cần Python ≥ 3.10, PyTorch ≥ 2.11 và matplotlib. Chạy được trên cpu, mps (MacBook Air M3) hoặc cuda (PC RTX 5060). Mô hình chỉ có khoảng 19.000 tham số và batch 32, nên **cpu thường nhanh ngang hoặc nhanh hơn GPU**: mỗi bước quá nhỏ, thời gian gửi việc sang GPU lấn át thời gian tính. Hãy chạy cpu trước, rồi thử thiết bị kia để tự thấy.

Về các con số trong "Kết quả kỳ vọng": phần dữ liệu, bảng đếm và bigram mạng không có ngẫu nhiên, nên số đã chạy thật bằng một bản numpy cùng thuật toán và bản PyTorch của bạn phải khớp đến 3–4 chữ số. Phần MLP dùng số ngẫu nhiên; số ghi "ước lượng, của bạn sẽ khác" lấy từ bản numpy, bản PyTorch thường lệch vài phần trăm.

Cách học tốt nhất: đọc Mục tiêu, tự viết trước, rồi mới so với code mẫu.

### Cấu trúc thư mục

```
ai-roadmap/week07/
├── gom_ten.py        # bước 0 — sinh ten_viet.txt
├── ten_viet.txt      # 4.000 tên, sinh ra ở bước 0
├── common.py         # bước 0 — đọc dữ liệu, từ vựng, chia 80/10/10, chọn máy
├── bigram_count.py   # bước 1 — bảng đếm, NLL, lấy mẫu
├── bigram_nn.py      # bước 2 — bigram bằng mạng một lớp
├── mlp_np.py         # bước 3 — MLP ngữ cảnh 3 ký tự, bản numpy
├── mlp.py            # bước 3 — cùng MLP, bản PyTorch (cpu/mps/cuda)
├── loss_mlp.png      # hình sinh ra ở bước 3
├── grid.py           # bước 4 — lưới 3 × 3, chọn theo val
├── grid.md           # bảng 9 dòng sinh ra ở bước 4
├── best.npz          # mô hình tốt nhất theo val
├── sample.py         # bước 5 — sinh 20 tên
├── samples.txt       # 20 tên sinh ra ở bước 5
└── README.md         # bước 6
```

### Bước 0 — Môi trường, máy chạy và dữ liệu

Mục tiêu: cài PyTorch đúng bản cho máy của bạn, biết lệnh chọn cpu/mps/cuda, và có file `ten_viet.txt` 4.000 dòng, chuẩn NFC.

**MacBook Air M3:**

```bash
mkdir -p ai-roadmap/week07 && cd ai-roadmap/week07
python3 -m venv .venv && source .venv/bin/activate
pip install torch matplotlib
python -c "import torch; print(torch.__version__, torch.backends.mps.is_available())"
```

**PC RTX 5060 (Windows, PowerShell):** card dòng RTX 50 cần bản PyTorch build cho CUDA 12.8 trở lên. Bản cài mặc định có thể không nhận card, nên lấy bản CUDA 13 từ kho của PyTorch. Nếu lệnh dưới báo lỗi, mở trang [pytorch.org/get-started](https://pytorch.org/get-started/locally/) và chép đúng lệnh mà bộ chọn ở đó đưa ra.

```bash
mkdir ai-roadmap\week07; cd ai-roadmap\week07
python -m venv .venv; .venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cu130
pip install matplotlib
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

Kết quả kỳ vọng: Mac in số phiên bản ≥ 2.11 và `True`. PC in phiên bản ≥ 2.11, `13.0`, `True` và tên card có chữ RTX 5060. Thấy `False` thì vẫn làm được cả lab bằng cpu; ghi lại vào README.

**Cách chọn máy.** Mọi script có train đều nhận tên máy ở dòng lệnh: `python mlp.py` (mặc định cpu), `python mlp.py mps` hoặc `python mlp.py cuda`. Khởi tạo tham số và chọn minibatch luôn làm trên CPU với seed cố định. Nhờ vậy ba máy dùng cùng một dãy số ngẫu nhiên; chỉ sai số làm tròn của phép tính là khác.

**Dữ liệu.** Lab không tải danh sách tên từ đâu cả. Ta tự ghép họ + tên đệm + tên từ ba danh sách cho sẵn. Đây là tên **tổng hợp**, không phải danh sách người thật. Trọng số của họ là ước lượng thô, chỉ để dữ liệu có họ phổ biến và họ hiếm.

Chuẩn hoá NFC là bắt buộc. Một chữ có dấu như ễ viết được hai cách: một ký tự duy nhất (NFC), hoặc chữ e cộng hai dấu rời (NFD). "nguyễn" dài 6 ký tự ở NFC nhưng 8 ở NFD. Gõ từ hai bàn phím khác nhau có thể ra hai dạng, và mô hình sẽ coi chúng là hai tên khác nhau, với từ vựng phình ra.

```python
# gom_ten.py — sinh danh sách họ tên tiếng Việt TỔNG HỢP (không phải người thật)
import random, unicodedata

HO = {  # họ: trọng số ước lượng thô, chỉ để dữ liệu có "họ phổ biến" và "họ hiếm"
    "nguyễn": 38, "trần": 11, "lê": 9, "phạm": 7, "hoàng": 5, "huỳnh": 4,
    "phan": 4, "vũ": 4, "võ": 3, "đặng": 2, "bùi": 2, "đỗ": 2, "hồ": 2,
    "ngô": 2, "dương": 1, "lý": 1, "đinh": 1, "trương": 1, "lương": 1, "mai": 1,
}
DEM_NAM = ["văn", "hữu", "đức", "minh", "quang", "thành", "công", "xuân",
           "anh", "quốc", "gia", "hoàng", "trọng", "đình", "ngọc"]
DEM_NU = ["thị", "ngọc", "thu", "thanh", "minh", "phương", "bảo", "hoài",
          "khánh", "mai", "diệu", "kim", "thùy", "hồng", "quỳnh"]
TEN_NAM = ["an", "bình", "cường", "dũng", "duy", "đạt", "hải", "hiếu", "hùng",
           "huy", "khang", "khoa", "kiên", "long", "lâm", "minh", "nam", "nghĩa",
           "phong", "phúc", "quân", "sơn", "tài", "thắng", "thịnh", "toàn",
           "trung", "tuấn", "tùng", "việt", "vinh", "vũ", "hưng", "đức", "khôi"]
TEN_NU = ["anh", "chi", "dung", "giang", "hà", "hạnh", "hằng", "hiền", "hoa",
          "hương", "lan", "linh", "loan", "ly", "mai", "my", "nga", "ngân",
          "nhung", "oanh", "phương", "quyên", "quỳnh", "tâm", "thảo", "thủy",
          "trang", "trinh", "uyên", "vân", "vy", "yến", "hân", "nhi", "ngọc"]

def chuan_hoa(s):
    # NFC: mỗi chữ có dấu thành 1 code point; viết thường; gộp khoảng trắng
    return " ".join(unicodedata.normalize("NFC", s).lower().split())

def sinh(n=4000, seed=42):
    rng = random.Random(seed)
    ho_list, ho_w = list(HO), list(HO.values())
    tap = set()                       # set: không có tên trùng
    while len(tap) < n:
        ho = rng.choices(ho_list, weights=ho_w)[0]
        if rng.random() < 0.5:
            dem, ten = rng.choice(DEM_NAM), rng.choice(TEN_NAM)
        else:
            dem, ten = rng.choice(DEM_NU), rng.choice(TEN_NU)
        if dem == ten:                # tránh "minh minh"
            continue
        tap.add(chuan_hoa(f"{ho} {dem} {ten}"))
    ds = sorted(tap)
    rng.shuffle(ds)
    return ds

if __name__ == "__main__":
    ds = sinh()
    with open("ten_viet.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(ds) + "\n")
    chars = sorted(set("".join(ds)))
    print("số tên:", len(ds))
    print("5 tên đầu:", ds[:5])
    print("số ký tự:", len(chars))
    print("".join(chars))
    print("dài TB:", round(sum(map(len, ds)) / len(ds), 2))
```

Chạy: `python gom_ten.py`

Kết quả kỳ vọng (đã chạy thật, Python 3.13; module `random` cho cùng dãy số trên mọi máy):

```
số tên: 4000
5 tên đầu: ['trần văn huy', 'lê quang duy', 'vũ mai loan', 'vũ khánh nhi', 'võ thị vy']
số ký tự: 59
 abcdghiklmnopqrstuvxyàáâêìôõùúýăđĩũơưạảấầắằặếềễệịọốồỗờủứữỳ
dài TB: 13.77
```

Ký tự đầu tiên của dòng thứ tư là khoảng trắng. 59 ký tự cộng dấu `.` cho V = 60, đúng con số của hai bài giảng. Trong 4.000 tên có 920 tên họ Nguyễn.

Tiếp theo, tạo `common.py`. Mọi bước sau đều import từ đây, nên chỉ có một chỗ quyết định cách chia dữ liệu.

```python
# common.py — hàm dùng chung cho mọi bước của Lab 3
import random
import sys


def to_tensor(a):
    """Có torch thì trả tensor; chưa cài torch thì trả mảng numpy (đủ cho mlp_np.py, grid.py, sample.py)."""
    try:
        import torch
    except ImportError:
        import numpy as np
        return np.array(a)
    return torch.tensor(a)


def get_device():
    """Đọc tên máy từ dòng lệnh: python mlp.py [cpu|mps|cuda]. Mặc định cpu."""
    import torch   # chỉ script PyTorch gọi hàm này
    name = sys.argv[1] if len(sys.argv) > 1 else "cpu"
    if name == "cuda" and not torch.cuda.is_available():
        raise SystemExit("Không thấy GPU CUDA. Kiểm tra lại Bước 0, hoặc chạy với cpu.")
    if name == "mps" and not torch.backends.mps.is_available():
        raise SystemExit("Không thấy MPS. Cần Mac chip M và PyTorch bản cho macOS.")
    print("máy:", name)
    return torch.device(name)


def load_words(path="ten_viet.txt"):
    return [w for w in open(path, encoding="utf-8").read().split("\n") if w]


def build_vocab(words):
    chars = sorted(set("".join(words)))             # thứ tự Unicode, khoảng trắng đứng đầu
    stoi = {c: i + 1 for i, c in enumerate(chars)}  # chừa số 0 cho '.'
    stoi["."] = 0
    itos = {i: c for c, i in stoi.items()}
    return stoi, itos


def split_words(words):
    """Chia THEO TÊN 80/10/10. Seed cố định để mọi người có cùng ba tập."""
    words = list(words)
    random.seed(42)
    random.shuffle(words)
    n1, n2 = int(0.8 * len(words)), int(0.9 * len(words))
    return words[:n1], words[n1:n2], words[n2:]


def bigram_pairs(words, stoi):
    xs, ys = [], []
    for w in words:
        cs = ["."] + list(w) + ["."]
        for c1, c2 in zip(cs, cs[1:]):
            xs.append(stoi[c1])
            ys.append(stoi[c2])
    return to_tensor(xs), to_tensor(ys)


def build_dataset(words, stoi, block=3):
    """Mỗi ký tự (và dấu '.' cuối) cho một mẫu: X = 3 ký tự trước, Y = ký tự này."""
    X, Y = [], []
    for w in words:
        ctx = [0] * block
        for ch in w + ".":
            ix = stoi[ch]
            X.append(ctx)
            Y.append(ix)
            ctx = ctx[1:] + [ix]   # trượt cửa sổ
    return to_tensor(X), to_tensor(Y)
```

Tự kiểm tra:

- `python -c "import unicodedata as u; w=open('ten_viet.txt',encoding='utf-8').read().split(); print(all(u.is_normalized('NFC',x) for x in w))"` in `True`.
- `wc -l ten_viet.txt` (Mac) ra 4000. Trên Windows: `(Get-Content ten_viet.txt).Count`.
- Đổi `seed=42` thành `seed=1` rồi chạy lại: tên đổi, nhưng số ký tự vẫn quanh 59. Nhớ đổi về 42, vì mọi số kỳ vọng phía dưới dùng seed 42.

### Bước 1 — Bigram bằng bảng đếm: bảng, lấy mẫu, NLL

Mục tiêu: dựng bảng đếm 60 × 60 trên tập train, đo NLL trên train và val, sinh 10 tên. Trước khi chạy trên 4.000 tên, code phải ra đúng đáp số tính tay 0,8031 của 5 tên trong Bài giảng 1. Bảng đếm chỉ được đếm trên train; val dùng để chấm.

Ta dùng smoothing k = 0,01. Bảng này rất thưa: hơn 94% số ô bằng 0. Không có k thì chỉ cần một cặp lạ trong val là loss thành vô cùng.

```python
# bigram_count.py — bước 1: bảng đếm, NLL, lấy mẫu
import math

import torch

from common import bigram_pairs, build_vocab, load_words, split_words


def count_table(words, stoi):
    V = len(stoi)
    N = torch.zeros((V, V), dtype=torch.int32)
    xs, ys = bigram_pairs(words, stoi)
    for x, y in zip(xs.tolist(), ys.tolist()):
        N[x, y] += 1
    return N


def to_probs(N, k):
    P = (N + k).float()
    return P / P.sum(dim=1, keepdim=True)        # keepdim=True: chia theo HÀNG


def nll(words, P, stoi):
    xs, ys = bigram_pairs(words, stoi)
    return -P[xs, ys].log().mean().item()


# 1) Kiểm tra với 5 tên của Bài giảng 1 (đáp số tính tay: 0,8031)
five = ["an", "anh", "hà", "lan", "nam"]
s5, _ = build_vocab(five)
P5 = to_probs(count_table(five, s5), k=0)
assert abs(nll(five, P5, s5) - 0.8031) < 1e-4, "Sai so với tính tay"
print("Khớp ví dụ tính tay: OK")

# 2) Dữ liệu thật
words = load_words()
stoi, itos = build_vocab(words)
V = len(stoi)
tr, va, te = split_words(words)
print("V =", V, "| số tên:", len(tr), len(va), len(te))

N = count_table(tr, stoi)                        # CHỈ đếm trên train
print("số cặp train:", N.sum().item(), "| ô bằng 0:", (N == 0).sum().item(), "/", V * V)
top = torch.topk(N[0], 5)
print("5 chữ mở đầu tên nhiều nhất:", [(itos[i], n) for n, i in zip(top.values.tolist(), top.indices.tolist())])

P = to_probs(N, k=0.01)
assert torch.allclose(P.sum(dim=1), torch.ones(V))
print(f"NLL train {nll(tr, P, stoi):.4f} | val {nll(va, P, stoi):.4f} | đoán mù ln V = {math.log(V):.4f}")

# 3) Lấy mẫu 10 tên
g = torch.Generator().manual_seed(2147483647)
for _ in range(10):
    ix, out = 0, []
    while True:
        ix = torch.multinomial(P[ix], num_samples=1, replacement=True, generator=g).item()
        if ix == 0:
            break
        out.append(itos[ix])
    print("".join(out))
```

Chạy: `python bigram_count.py` (không train, nên không cần chọn máy).

Kết quả kỳ vọng (6 dòng đầu đã chạy thật bằng bản numpy cùng thuật toán; bản PyTorch phải ra y hệt):

```
Khớp ví dụ tính tay: OK
V = 60 | số tên: 3200 400 400
số cặp train: 47257 | ô bằng 0: 3388 / 3600
5 chữ mở đầu tên nhiều nhất: [('n', 834), ('p', 440), ('h', 436), ('l', 400), ('t', 389)]
NLL train 1.5671 | val 1.5710 | đoán mù ln V = 4.0943
```

Mười tên sinh ra phụ thuộc bộ sinh số ngẫu nhiên, nên của bạn sẽ khác. Bản numpy (seed 2147483647) ra:

```
lý quy
đức ma
loà
vũ tùyễng thán dung
ng ki
h xuy
hằnguỳn lê lyễnh
lê khồ võ quânhángingimang th phùi
nhồn
ng
```

Đọc kết quả: dòng `n` 834 là vì 920 tên họ Nguyễn (và Ngô) đều mở đầu bằng n. NLL 1,57 thấp hơn nhiều so với mốc đoán mù 4,09, nên bảng đã học được thứ gì đó. Nhưng tên sinh ra rất tệ. Bảng chỉ nhìn 1 ký tự: nó biết "sau ng hay là u", nhưng không biết mình đang ở từ thứ mấy. Nên có tên 1 từ, có tên 6 từ, và có âm tiết không tồn tại như "ngimang".

Tự kiểm tra:

- Dòng đầu in `OK`. Nếu dừng ở AssertionError, so lại `to_probs` với mục 4 của Bài giảng 1.
- Số cặp train 47.257 bằng tổng số ký tự cộng số tên của tập train. Kiểm bằng `sum(len(w) + 1 for w in tr)`.
- Đổi `k=0.01` thành `k=1`: loss val phải tăng lên khoảng 1,6324 (bảng ở mục 7 Bài giảng 1).
- Không tên nào bắt đầu bằng khoảng trắng, vì trong train không có cặp (`.`, khoảng trắng). Với k = 0,01, xác suất của cặp đó chỉ khoảng 0,000003.

### Bước 2 — Bigram bằng mạng nơ-ron

Mục tiêu: train mạng một lớp (one-hot × W → softmax → NLL) trên cùng 47.257 cặp. Chỉ ra bằng số rằng loss tiến về loss của bảng đếm nhưng không vượt qua.

Code giống mục 5 Bài giảng 2, có hai điểm khác. Thứ nhất, dùng `F.cross_entropy`; nó gộp softmax, log và lấy trung bình như bạn đã tự viết, và ra cùng gradient. Thứ hai, mỗi bước dùng toàn bộ tập train (full batch). W = 0 nên không có ngẫu nhiên, và loss đầu phải đúng bằng ln 60.

```python
# bigram_nn.py — bước 2: bigram bằng mạng một lớp (one-hot × W → softmax → NLL)
import torch
import torch.nn.functional as F

from common import bigram_pairs, build_vocab, get_device, load_words, split_words

device = get_device()
words = load_words()
stoi, itos = build_vocab(words)
V = len(stoi)
tr, va, te = split_words(words)
xtr, ytr = bigram_pairs(tr, stoi)
xva, yva = bigram_pairs(va, stoi)
xenc_tr = F.one_hot(xtr, num_classes=V).float().to(device)   # (47257, 60)
xenc_va = F.one_hot(xva, num_classes=V).float().to(device)
ytr, yva = ytr.to(device), yva.to(device)

W = torch.zeros((V, V), device=device, requires_grad=True)   # W = 0: loss đầu phải là ln 60
for step in range(1001):
    logits = xenc_tr @ W
    loss = F.cross_entropy(logits, ytr)                     # softmax + NLL trung bình
    if step in (0, 10, 100, 300, 1000):
        with torch.no_grad():
            lva = F.cross_entropy(xenc_va @ W, yva)
        print(f"bước {step:4d}  train {loss.item():.4f}  val {lva.item():.4f}")
    W.grad = None
    loss.backward()
    with torch.no_grad():
        W -= 50 * W.grad                                    # full batch, lr 50

# So một hàng với bảng đếm: hàng của ký tự 'q' (gần như luôn đi với 'u')
with torch.no_grad():
    p_q = F.softmax(W[stoi["q"]], dim=0)
print("P(u | q) theo mạng:", round(p_q[stoi["u"]].item(), 4))
```

Chạy: `python bigram_nn.py` (hoặc thêm `mps` / `cuda`).

Kết quả kỳ vọng (đã chạy thật bằng bản numpy float32 cùng thuật toán; PyTorch khớp đến khoảng 3 chữ số, số cuối có thể lệch):

```
máy: cpu
bước    0  train 4.0943  val 4.0943
bước   10  train 2.2229  val 2.2346
bước  100  train 1.6625  val 1.6664
bước  300  train 1.6188  val 1.6201
bước 1000  train 1.6082  val 1.6092
P(u | q) theo mạng: 0.9978
```

Trên bảng đếm (k = 0,01), P(u | q) = 436 / (436 + 60 × 0,01) = 0,9986. Mạng ra 0,9978, rất sát. Thời gian chạy: vài giây đến vài chục giây (ước lượng). Bước này là nơi GPU có thể nhanh hơn cpu một chút, vì mỗi bước nhân ma trận 47.257 × 60.

Đọc kết quả: sau 1.000 bước, loss val 1,6092 vẫn cao hơn 1,5710 của bảng đếm. Mạng không thể thấp hơn bảng, vì bảng đã là lời giải tối ưu cho bài toán "chỉ nhìn 1 ký tự". Khoảng cách còn lại nằm ở hàng của ký tự hiếm như `ỳ`, `ỗ`: ít cặp, ít gradient, nên học chậm. Ghi nhận xét này vào bảng so sánh ở bước 4.

Tự kiểm tra:

- Dòng bước 0 đúng 4.0943. Nếu khác, bạn không khởi tạo W = 0.
- Loss train và val giảm đều, không có bước nào đi lên.
- Chạy thêm 3.000 bước: loss val tiến gần 1,571 hơn nữa, nhưng không bao giờ thấp hơn rõ rệt.
- Chạy một lần với `cpu`, một lần với `mps` hoặc `cuda`. Hai bản khớp nhau đến khoảng 3–4 chữ số. Lệch ở chữ số cuối là do làm tròn float32 trên phần cứng khác, không phải lỗi.

### Bước 3 — MLP nhìn 3 ký tự

Mục tiêu: train MLP của Bài giảng 2, mục 6–7 trên 47.257 mẫu: embedding C 60 × 10, lớp ẩn tanh 200, softmax ra 60 ký tự. Train bằng minibatch 32. Loss val phải dưới 0,90, tức thấp hơn bigram (1,5710) gần một nửa.

Bước này có hai bản cùng thuật toán. `mlp_np.py` viết bằng numpy, backward viết tay giống phần "Kiểm tra sự sống" của Bài giảng 2. Mọi số dưới đây lấy từ bản này. `mlp.py` là bản PyTorch, chạy trên cpu, mps hoặc cuda. Hãy viết bản numpy trước để hiểu từng gradient. Bản PyTorch chỉ thay cả khối backward bằng `loss.backward()`.

Siêu tham số giống hệt mục 7: d = 10, lr 0,1, 20.000 bước, batch 32, 25% bước cuối giảm lr 10 lần, seed 42. Hàm `train` và `evaluate` sẽ được Bước 4 và Bước 5 import lại.

```python
# mlp_np.py — bước 3: MLP nhìn 3 ký tự (embedding C → tanh → softmax), viết bằng numpy
import math
import time

import numpy as np

from common import build_dataset, build_vocab, load_words, split_words

BLOCK, H = 3, 200          # cửa sổ 3 ký tự, lớp ẩn 200 nơ-ron


def load_data():
    words = load_words()
    stoi, itos = build_vocab(words)
    tr, va, te = split_words(words)                  # chia THEO TÊN, giống bước 1–2
    sets = [tuple(np.asarray(a) for a in build_dataset(ws, stoi, BLOCK)) for ws in (tr, va, te)]
    return stoi, itos, sets


def init_params(V, d, seed=42):
    rng = np.random.default_rng(seed)
    C = rng.standard_normal((V, d))
    W1 = rng.standard_normal((BLOCK * d, H)) * (5 / 3) / math.sqrt(BLOCK * d)
    b1 = np.zeros(H)
    W2 = rng.standard_normal((H, V)) * 0.01           # logits ban đầu gần 0
    b2 = np.zeros(V)
    return [p.astype(np.float32) for p in (C, W1, b1, W2, b2)], rng


def forward(params, X):
    C, W1, b1, W2, b2 = params
    x = C[X].reshape(len(X), -1)                      # tra C rồi nối: (B, 3d)
    h = np.tanh(x @ W1 + b1)                          # (B, 200)
    logits = h @ W2 + b2                              # (B, V)
    return x, h, logits


def cross_entropy(logits, Y):
    z = logits - logits.max(axis=1, keepdims=True)    # trừ max cho exp không tràn
    p = np.exp(z)
    p /= p.sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(len(Y)), Y]).mean()
    return loss, p


def evaluate(params, X, Y):
    return float(cross_entropy(forward(params, X)[2], Y)[0])


def step_grad(params, Xb, Yb):
    """Lan truyền xuôi + ngược bằng tay. Trả về loss và gradient theo đúng thứ tự params."""
    C, W1, b1, W2, b2 = params
    x, h, logits = forward(params, Xb)
    loss, p = cross_entropy(logits, Yb)
    dlogits = p
    dlogits[np.arange(len(Yb)), Yb] -= 1              # gradient = p − one-hot
    dlogits /= len(Yb)
    dW2, db2 = h.T @ dlogits, dlogits.sum(0)
    dhpre = (dlogits @ W2.T) * (1 - h ** 2)           # đạo hàm tanh = 1 − h²
    dW1, db1 = x.T @ dhpre, dhpre.sum(0)
    dx = (dhpre @ W1.T).reshape(len(Xb), BLOCK, -1)
    dC = np.zeros_like(C)
    np.add.at(dC, Xb, dx)                             # cộng dồn vào đúng hàng của C
    return loss, [dC, dW1, db1, dW2, db2]


def train(Xtr, Ytr, V, d=10, lr=0.1, steps=20000, batch=32, seed=42):
    params, rng = init_params(V, d, seed)
    lossi = []
    for i in range(steps):
        ix = rng.integers(0, len(Xtr), batch)         # minibatch 32 mẫu ngẫu nhiên
        loss, grads = step_grad(params, Xtr[ix], Ytr[ix])
        cur = lr if i < 0.75 * steps else lr / 10     # 25% bước cuối: lr nhỏ 10 lần
        for p, g in zip(params, grads):
            p -= cur * g
        lossi.append(loss)
    return params, lossi


if __name__ == "__main__":
    stoi, itos, ((Xtr, Ytr), (Xva, Yva), (Xte, Yte)) = load_data()
    V = len(stoi)
    print("mẫu train/val/test:", len(Xtr), len(Xva), len(Xte))
    t0 = time.time()
    params, lossi = train(Xtr, Ytr, V)
    print("số tham số:", sum(p.size for p in params), f"| thời gian train: {time.time() - t0:.0f} giây")
    print("loss minibatch bước 0:", round(float(lossi[0]), 4), "(≈ ln 60 = 4.0943)")
    for name, X, Y in [("train", Xtr, Ytr), ("val", Xva, Yva), ("test", Xte, Yte)]:
        print(f"loss {name:5s} {evaluate(params, X, Y):.4f}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    smooth = np.array(lossi).reshape(-1, 200).mean(1)  # trung bình mỗi 200 bước cho dễ nhìn
    plt.plot(np.arange(len(smooth)) * 200, smooth)
    plt.xlabel("bước"); plt.ylabel("loss minibatch (TB 200 bước)")
    plt.savefig("loss_mlp.png", dpi=120)
    print("đã lưu loss_mlp.png")
```

Chạy: `python mlp_np.py` (numpy chỉ chạy cpu, nên không cần tên máy).

Kết quả kỳ vọng (đã chạy thật, numpy 2.5, Python 3.13; cùng seed nên bản numpy của bạn phải ra y hệt, chữ số cuối có thể lệch do thư viện nhân ma trận):

```
mẫu train/val/test: 47257 5866 5953
số tham số: 18860 | thời gian train: 4 giây
loss minibatch bước 0: 4.1619 (≈ ln 60 = 4.0943)
loss train 0.7842
loss val   0.8109
loss test  0.7909
đã lưu loss_mlp.png
```

Thời gian 4 giây là của máy soạn bài; máy bạn sẽ khác.

| Mô hình | Ngữ cảnh | Tham số | Loss train | Loss val |
| --- | --- | --- | --- | --- |
| Bigram bảng đếm (Bước 1) | 1 ký tự | 3.600 ô | 1,5671 | 1,5710 |
| Bigram mạng (Bước 2) | 1 ký tự | 3.600 | 1,6082 | 1,6092 |
| MLP (Bước 3) | 3 ký tự | 18.860 | 0,7842 | 0,8109 |

Đọc kết quả: loss val giảm từ 1,571 xuống 0,811, gần một nửa, khớp số đo ở mục 7. Val cao hơn train 0,027: khoảng cách nhỏ, chưa overfit. Loss minibatch ở bước 0 là 4,16 chứ không đúng 4,0943, vì 32 mẫu chỉ là ước lượng nhiễu và W2 nhỏ chứ không bằng 0. Mở `loss_mlp.png`: loss rơi nhanh trong 2.000 bước đầu, đi ngang quanh 0,83, rồi tụt thêm một nấc ở bước 15.000 khi lr giảm.

Về dòng test: mô hình này dùng đúng cấu hình đã chốt sẵn trong bài giảng, chưa chỉnh gì theo dữ liệu. Nên đọc test một lần ở đây vẫn hợp lệ: 0,7909. Test thấp hơn val một chút là do 400 tên test tình cờ dễ hơn; bảng đếm cũng cho test 1,5609, thấp hơn val 1,5710. Từ Bước 4, mọi lựa chọn dùng val. Test chỉ mở lại một lần cho mô hình cuối ở Bước 5.

**Bản PyTorch cho Mac/PC.** Cùng kiến trúc, cùng lịch lr. Khởi tạo và chọn minibatch trên CPU như các bước trước.

```python
# mlp.py — bước 3, bản PyTorch: cùng MLP với mlp_np.py, chạy được trên cpu / mps / cuda
import time

import torch
import torch.nn.functional as F

from common import build_dataset, build_vocab, get_device, load_words, split_words

device = get_device()
words = load_words()
stoi, itos = build_vocab(words)
V, d, BLOCK, H = len(stoi), 10, 3, 200
tr, va, te = split_words(words)
Xtr, Ytr = build_dataset(tr, stoi, BLOCK)
Xva, Yva = build_dataset(va, stoi, BLOCK)
Xte, Yte = build_dataset(te, stoi, BLOCK)
print("mẫu train/val/test:", len(Xtr), len(Xva), len(Xte))

# Khởi tạo trên CPU với seed cố định, rồi mới chuyển sang máy đã chọn
g = torch.Generator().manual_seed(42)
C = torch.randn((V, d), generator=g)
W1 = torch.randn((BLOCK * d, H), generator=g) * (5 / 3) / (BLOCK * d) ** 0.5
b1 = torch.zeros(H)
W2 = torch.randn((H, V), generator=g) * 0.01
b2 = torch.zeros(V)
params = [p.to(device) for p in (C, W1, b1, W2, b2)]
for p in params:
    p.requires_grad = True
print("số tham số:", sum(p.numel() for p in params))


def loss_of(X, Y):
    C, W1, b1, W2, b2 = params
    emb = C[X]                                        # (B, 3, d)
    h = torch.tanh(emb.view(-1, BLOCK * d) @ W1 + b1)  # nối rồi qua lớp ẩn
    return F.cross_entropy(h @ W2 + b2, Y)


steps, lr = 20000, 0.1
t0 = time.time()
for i in range(steps):
    ix = torch.randint(0, Xtr.shape[0], (32,), generator=g)   # chọn minibatch trên CPU
    loss = loss_of(Xtr[ix].to(device), Ytr[ix].to(device))
    for p in params:
        p.grad = None
    loss.backward()
    cur = lr if i < 0.75 * steps else lr / 10
    with torch.no_grad():
        for p in params:
            p -= cur * p.grad
    if i % 5000 == 0:
        print(f"bước {i:5d}  loss minibatch {loss.item():.4f}")
print(f"thời gian train: {time.time() - t0:.0f} giây")

with torch.no_grad():
    for name, X, Y in [("train", Xtr, Ytr), ("val", Xva, Yva), ("test", Xte, Yte)]:
        print(f"loss {name:5s} {loss_of(X.to(device), Y.to(device)).item():.4f}")
```

Chạy: `python mlp.py` (hoặc thêm `mps` / `cuda`).

Kết quả: bản này chưa chạy trong môi trường soạn bài, vì ở đó không cài được PyTorch. API đã đối chiếu với docs.pytorch.org: `torch.randn(*size, *, generator=None, ...)`; `torch.randint(low=0, high, size, *, generator=None, ...)` với `size` là tuple; `Tensor.view(*shape)` cho phép −1 để tự suy ra một chiều; `F.cross_entropy(input, target, ..., reduction='mean')` nhận logits thô (N, C) và chỉ số lớp (N). Kỳ vọng (ước lượng, của bạn sẽ khác): dòng số tham số đúng `18860`; loss val quanh 0,81, lệch vài phần trăm so với numpy vì `torch.randn` cho dãy số khác numpy. Trên mps hoặc cuda, mỗi bước chỉ 32 mẫu, nên cpu có thể nhanh hơn (xem phần mở đầu Lab).

Tự kiểm tra:

- Dòng `số tham số: 18860` khớp bảng đếm tham số ở mục 6.
- Bỏ lịch giảm lr (để `cur = lr` suốt 20.000 bước): val tăng lên 0,8540, train 0,8289. 5.000 bước lr nhỏ ở cuối đáng giá 0,04.
- Gọi `train(Xtr, Ytr, V, steps=5000)`: val 0,8405, vẫn dưới mục tiêu 0,90.
- Gọi `train(..., seed=1)`, rồi `seed=2`, `seed=3`: val ra 0,8072; 0,8107; 0,8136. Chỉ đổi seed đã lệch tới 0,006. Nhớ con số này khi đọc bảng Bước 4.
- Viết `p = p - cur * g` thay cho `p -= cur * g`: val kẹt ở 4,126, đúng loss lúc khởi tạo. Phép gán tạo mảng mới, còn mảng trong `params` không đổi.

### Bước 4 — Lưới 3 cỡ embedding × 3 learning rate

Mục tiêu: train 9 cấu hình, d ∈ {2, 10, 30} × lr ∈ {0,03; 0,1; 0,3}, chọn cấu hình có loss val thấp nhất và lưu nó vào `best.npz`. Ba lr cách nhau khoảng 3 lần, tức theo bội số như Bài 13. Mọi cấu hình dùng cùng seed 42, 20.000 bước và cùng lịch giảm lr, nên chỉ d và lr khác nhau. `grid.py` không đọc tập test.

```python
# grid.py — bước 4: lưới 3 cỡ embedding × 3 learning rate, chọn theo VAL
import time

import numpy as np

from mlp_np import evaluate, load_data, train

stoi, itos, ((Xtr, Ytr), (Xva, Yva), _) = load_data()   # không đụng tới test
V = len(stoi)

rows, best = [], None
for d in (2, 10, 30):
    for lr in (0.03, 0.1, 0.3):
        t0 = time.time()
        params, _ = train(Xtr, Ytr, V, d=d, lr=lr)         # cùng seed 42, 20.000 bước
        ltr, lva = evaluate(params, Xtr, Ytr), evaluate(params, Xva, Yva)
        n = sum(p.size for p in params)
        rows.append((d, lr, n, ltr, lva))
        print(f"d={d:2d} lr={lr:<4} tham số {n:6d}  train {ltr:.4f}  val {lva:.4f}  ({time.time() - t0:.0f} giây)")
        if best is None or lva < best[0]:
            best = (lva, d, lr, params)

lva, d, lr, params = best
print(f"tốt nhất theo val: d={d}, lr={lr}, val {lva:.4f}")
np.savez("best.npz", *params, d=d, lr=lr)               # lưu cả 5 ma trận tham số

with open("grid.md", "w", encoding="utf-8") as f:
    f.write("| d | lr | tham số | loss train | loss val | val − train |\n|---|---|---|---|---|---|\n")
    for d_, lr_, n, ltr, lva_ in rows:
        f.write(f"| {d_} | {lr_} | {n} | {ltr:.4f} | {lva_:.4f} | {lva_ - ltr:.4f} |\n")
print("đã ghi grid.md và best.npz")
```

Chạy: `python grid.py` (khoảng 40 giây trên máy soạn bài).

Kết quả kỳ vọng (đã chạy thật, numpy 2.5). Màn hình in 9 dòng, mỗi cấu hình một dòng, rồi kết thúc bằng:

```
tốt nhất theo val: d=30, lr=0.1, val 0.8072
đã ghi grid.md và best.npz
```

Nội dung `grid.md` (số đã chạy thật; file in dấu chấm thập phân):

| d | lr | Tham số | Loss train | Loss val | Val − train |
| --- | --- | --- | --- | --- | --- |
| 2 | 0,03 | 13.580 | 0,9182 | 0,9419 | 0,0238 |
| 2 | 0,1 | 13.580 | 0,8093 | 0,8338 | 0,0245 |
| 2 | 0,3 | 13.580 | 0,7966 | 0,8199 | 0,0232 |
| 10 | 0,03 | 18.860 | 0,8015 | 0,8261 | 0,0246 |
| 10 | 0,1 | 18.860 | 0,7842 | 0,8109 | 0,0268 |
| 10 | 0,3 | 18.860 | 0,7857 | 0,8118 | 0,0261 |
| 30 | 0,03 | 32.060 | 0,7894 | 0,8148 | 0,0253 |
| 30 | 0,1 | 32.060 | 0,7812 | **0,8072** | 0,0260 |
| 30 | 0,3 | 32.060 | 0,7830 | 0,8078 | 0,0248 |

Đọc kết quả:

- d = 2 kém nhất ở mọi lr. Hai số không đủ để phân biệt 60 ký tự. Với d = 2, lr 0,03 còn chưa tới đích sau 20.000 bước (val 0,9419); lr 0,3 kéo xuống 0,8199.
- Từ d = 10 trở lên, lr 0,1 và 0,3 gần như ngang nhau; lr 0,03 chậm hơn rõ.
- d = 30, lr 0,1 thắng với 0,8072. Nhưng nó chỉ hơn d = 10 đúng 0,0037, nhỏ hơn mức lệch 0,006 khi chỉ đổi seed ở Bước 3. Chưa thể nói d = 30 thật sự tốt hơn, trong khi nó có gấp 1,7 lần tham số. Ta vẫn chọn theo val như quy tắc, và ghi khoảng nhiễu này vào README.
- Cột val − train luôn 0,023–0,027. Không cấu hình nào overfit. Giới hạn nằm ở cửa sổ 3 ký tự, không phải ở cỡ mô hình.

Tự kiểm tra:

- `grid.md` có 9 dòng số và có file `best.npz`.
- Dòng d = 10, lr = 0,1 trùng đúng Bước 3 (0,7842 / 0,8109), vì cùng seed và cùng code.
- Thêm lr 1,0 và 3,0 cho d = 10: val 0,8133 và 1,3246. lr 3 quá lớn, mỗi bước nhảy qua đáy như Bài 13; numpy có thể in `RuntimeWarning: divide by zero encountered in log`.
- Tìm trong `grid.py`: không có `Xte` hay `Yte`. Nếu có, bạn đang chọn mô hình bằng test.

### Bước 5 — Sinh 20 tên và so với bigram

Mục tiêu: nạp `best.npz`, mở tập test đúng một lần, sinh 20 tên vào `samples.txt`. Sau đó so MLP với bigram bằng số đo trên 1.000 tên, không chỉ bằng cảm giác khi đọc 20 tên.

Cách sinh giống Bước 1: bắt đầu từ ngữ cảnh `. . .`, bốc một ký tự theo xác suất, trượt cửa sổ, dừng khi bốc ra `.`. Ba số đo:

- **Đúng 3 chữ**: mọi tên trong `ten_viet.txt` đều là họ + đệm + tên.
- **Chữ có trong train**: tách tên theo khoảng trắng, đếm bao nhiêu chữ là chữ có thật trong tập train.
- **Trùng nguyên tên train**: mô hình chép lại tên đã học, không tạo tên mới.

```python
# sample.py — bước 5: sinh 20 tên từ mô hình tốt nhất, so với bigram
from collections import Counter

import numpy as np

from common import bigram_pairs, load_words, split_words
from mlp_np import BLOCK, evaluate, forward, load_data

stoi, itos, ((Xtr, Ytr), _, (Xte, Yte)) = load_data()
V = len(stoi)
tr, _, _ = split_words(load_words())

z = np.load("best.npz")
params = [z[f"arr_{i}"] for i in range(5)]
print(f"mô hình: d={int(z['d'])}, lr={float(z['lr'])}")
print(f"loss test (mở đúng một lần): {evaluate(params, Xte, Yte):.4f}")

# Bigram bảng đếm k = 0,01 của bước 1, dựng lại bằng numpy để so
xs, ys = bigram_pairs(tr, stoi)
N = np.zeros((V, V))
np.add.at(N, (np.asarray(xs), np.asarray(ys)), 1)
P = (N + 0.01) / (N + 0.01).sum(axis=1, keepdims=True)


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


def sample_mlp(rng):
    ctx, out = [0] * BLOCK, []
    while True:
        logits = forward(params, np.array([ctx]))[2][0]
        ix = rng.choice(V, p=softmax(logits.astype(np.float64)))
        if ix == 0:
            return "".join(out)
        out.append(itos[ix])
        ctx = ctx[1:] + [ix]


def sample_bigram(rng):
    ix, out = 0, []
    while True:
        ix = rng.choice(V, p=P[ix])
        if ix == 0:
            return "".join(out)
        out.append(itos[ix])


train_names = set(tr)
train_words = set(w for name in tr for w in name.split())


def report(label, names):
    n = len(names)
    so_tu = Counter(len(x.split()) for x in names)
    tu = [w for x in names for w in x.split()]
    print(f"{label}: đúng 3 chữ {100 * so_tu[3] / n:.0f}% | phân bố số chữ {dict(sorted(so_tu.items()))}")
    print(f"   chữ có trong train {100 * sum(w in train_words for w in tu) / len(tu):.0f}%"
          f" | trùng nguyên tên train {100 * sum(x in train_names for x in names) / n:.0f}%"
          f" | tên khác nhau {len(set(names))}/{n}")


for label, fn in [("MLP", sample_mlp), ("bigram", sample_bigram)]:
    rng = np.random.default_rng(2147483647)
    names = [fn(rng) for _ in range(1000)]
    if label == "MLP":
        with open("samples.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(names[:20]) + "\n")
    print(f"--- 20 tên đầu, {label} ---")
    print("\n".join(names[:20]))
    report(f"{label} (1.000 tên)", names)
```

Chạy: `python sample.py` (chạy sau `grid.py`, vì cần `best.npz`).

Kết quả kỳ vọng (đã chạy thật, numpy 2.5; cùng seed 2147483647 nên bản numpy ra y hệt. 10 tên bigram đầu trùng 10 tên ở Bước 1, vì cùng bảng, cùng seed và cùng cách bốc):

```
mô hình: d=30, lr=0.1
loss test (mở đúng một lần): 0.7880
--- 20 tên đầu, MLP ---
lương hữu long
huỳnh tùng
trần nga
lê minh hiếu
phan hữu hân
nguyễn quân kim ngọc phương ngọc quyên
bùi đức mai khánh hoài oan
nguyễn than khanh nghĩa
phanh thành phương
võ ngọc vy
phan thùy oan
nguyễn khôi
nguyễn quang mai
lê khánh huy
vũ quỳnh bình long
dương nghĩa
nguyễn khôi
hoài mai nghĩa
trương hải
lê khánh kim nghĩa
MLP (1.000 tên): đúng 3 chữ 34% | phân bố số chữ {1: 43, 2: 371, 3: 342, 4: 142, 5: 65, 6: 20, 7: 9, 8: 7, 9: 1}
   chữ có trong train 95% | trùng nguyên tên train 8% | tên khác nhau 863/1000
--- 20 tên đầu, bigram ---
lý quy
đức ma
loà
vũ tùyễng thán dung
ng ki
h xuy
hằnguỳn lê lyễnh
lê khồ võ quânhángingimang th phùi
nhồn
ng
đìngung h li
phong
ngiệuốc
pho diệuy
lon quyễngu hoàng vũ n võ ming đỗ qu m
vănguyễn myễngọc hồ trầngunhuy
đặân
th mam t
ph lânhoànguỳng
n
bigram (1.000 tên): đúng 3 chữ 17% | phân bố số chữ {1: 322, 2: 224, 3: 167, 4: 105, 5: 68, 6: 38, 7: 22, 8: 18, 9: 11, 10: 10, 11: 3, 12: 5, 13: 3, 14: 1, 15: 1, 16: 1, 25: 1}
   chữ có trong train 16% | trùng nguyên tên train 0% | tên khác nhau 878/1000
```

| Đo trên 1.000 tên sinh ra | Bigram (Bước 1) | MLP d = 30 |
| --- | --- | --- |
| Đúng 3 chữ | 17% | 34% |
| 2 chữ | 22% | 37% |
| Từ 4 chữ trở lên | 29% | 24% |
| Chữ có trong train | 16% | 95% |
| Trùng nguyên tên train | 0% | 8% |
| Loss test | 1,5609 | 0,7880 |

Loss test của bigram đo thêm bằng bảng đếm k = 0,01 của Bước 1; `bigram_count.py` không in dòng này.

Đọc kết quả: MLP đã học được **chữ**. 95% chữ nó viết ra là chữ có thật, như "lương hữu long", "lê minh hiếu", "võ ngọc vy". Bigram chỉ được 16%, phần còn lại là chuỗi như "ngọc" dính vào "myễn". Trong 20 tên MLP chỉ có 4 chữ không có thật: "oan" (hai lần), "than", "khanh", "phanh". Chúng là âm tiết ghép gần đúng, kiểu "loan" thiếu "l", "khánh" thiếu dấu. 92% tên là tên mới, nên mô hình không chỉ chép lại train.

Nhưng MLP chưa học được **cấu trúc tên**. Chỉ 34% có đúng 3 chữ. 37% có 2 chữ ("huỳnh tùng", "trần nga"), 24% có từ 4 chữ trở lên ("nguyễn quân kim ngọc phương ngọc quyên"). "hoài mai nghĩa" bắt đầu bằng tên đệm thay vì họ. Đây đúng là điểm yếu mục 8 đã báo trước. Sau một khoảng trắng, cửa sổ 3 ký tự chỉ còn thấy vài chữ cuối của từ trước. Nó không biết đã qua mấy khoảng trắng, nên không biết mình đang ở họ, đệm hay tên. Hai mô hình có độ dài trung bình gần như nhau (13,45 và 13,50 ký tự, dữ liệu là 13,77). Khác biệt nằm ở chỗ cắt chữ, không ở độ dài.

Loss test 0,7880 gần val 0,8072, nên con số val dùng để chọn không bị lạc quan. Đây là con số báo cáo trong README.

Tự kiểm tra:

- `samples.txt` có đúng 20 dòng. Không tên nào rỗng hoặc bắt đầu bằng khoảng trắng (đã đếm trên cả 1.000 tên của hai mô hình: 0).
- Dòng đầu in `d=30, lr=0.1`, đúng cấu hình thắng ở Bước 4.
- 10 tên bigram đầu giống hệt Bước 1. Nếu khác, bạn đã đổi seed hoặc đổi k.
- Train lâu hơn không sửa được lỗi số chữ: gọi `train(..., d=30, lr=0.1, steps=60000)` thì val xuống 0,8003, nhưng tên đúng 3 chữ vẫn chỉ 34,5%. Muốn nâng, phải mở cửa sổ rộng hơn (mục 7 nói cửa sổ 8 cho val khoảng 0,73) hoặc đổi kiến trúc.

### Bước 6 — README

Mục tiêu: viết `README.md` để một người khác đọc 2 phút là biết bạn đã làm gì, đạt số nào, và chạy lại được. Mọi số trong README phải là số trên máy của bạn, chép từ màn hình, không chép từ bài này.

README có đủ 7 mục, theo thứ tự:

1. **Mục tiêu và dữ liệu.** Một đoạn: 4.000 tên tổng hợp (không phải người thật), chuẩn NFC, V = 60, chia theo tên 3.200 / 400 / 400.
2. **Máy và môi trường.** Python, numpy, PyTorch (số phiên bản); cpu, mps hay cuda; kết quả dòng kiểm tra ở Bước 0, kể cả khi ra `False`.
3. **Bảng số đo.** Theo mẫu bên dưới. Loss test chỉ ghi cho mô hình cuối.
4. **Lưới d × lr.** Dán `grid.md`, nêu cấu hình chọn và vì sao. Ghi mức lệch khi chỉ đổi seed, và cấu hình thắng có hơn mức đó hay không.
5. **20 tên sinh ra.** Dán `samples.txt`, kèm bảng so với bigram trên 1.000 tên.
6. **Nhận xét.** Ba ý, mỗi ý 1–2 câu: mô hình học được gì, sai ở đâu (số chữ, vị trí họ và tên), và một hướng cải thiện bạn sẽ thử.
7. **Cách chạy lại.** Thứ tự lệnh: `gom_ten.py`, `bigram_count.py`, `bigram_nn.py`, `mlp_np.py` (hoặc `mlp.py`), `grid.py`, `sample.py`.

Mẫu bảng số đo cho mục 3 và mục 5. Số đã điền là số thật khi soạn bài (bản numpy); hãy thay bằng số của bạn. Ô `…` là ô bạn tự đo.

```markdown
## Bảng số đo

| Mô hình | Ngữ cảnh | Tham số | Loss train | Loss val | Loss test | Máy, thời gian train |
|---|---|---|---|---|---|---|
| Bigram bảng đếm, k = 0,01 | 1 | 3.600 | 1,5671 | 1,5710 | — | không train |
| Bigram mạng, 1.000 bước | 1 | 3.600 | 1,6082 | 1,6092 | — | cpu, … giây |
| MLP d = 10, lr 0,1 (Bước 3) | 3 | 18.860 | 0,7842 | 0,8109 | — | cpu, 4 giây |
| MLP tốt nhất: d = 30, lr 0,1 | 3 | 32.060 | 0,7812 | 0,8072 | 0,7880 | cpu, 5 giây |
| MLP PyTorch d = 10, lr 0,1 | 3 | 18.860 | … | … | — | cpu / mps / cuda, … giây |

Lệch val khi chỉ đổi seed (d = 10): 0,8072–0,8136.

## So sánh tên sinh ra (1.000 tên mỗi mô hình)

| Số đo | Bigram | MLP tốt nhất |
|---|---|---|
| Đúng 3 chữ | 17% | 34% |
| Chữ có trong train | 16% | 95% |
| Trùng nguyên tên train | 0% | 8% |
```

Tự kiểm tra:

- Mỗi số trong README tìm được trên màn hình một lần chạy của bạn, hoặc trong `grid.md`.
- Cột loss test chỉ có một ô được điền.
- Người khác làm theo mục 7 trên một thư mục trống ra cùng số với bạn (bản numpy).

### Nếu bị kẹt

Bảng này chỉ gồm lỗi riêng của Lab 3. Lỗi chung về bảng đếm, softmax, lấy mẫu nằm ở bảng "Lỗi thường gặp" sau phần Bài tập. Các con số trong bảng đã đo bằng bản numpy.

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'torch'` khi chạy `bigram_count.py`, `bigram_nn.py` hoặc `mlp.py` | Chưa cài PyTorch. Ba script numpy (`mlp_np.py`, `grid.py`, `sample.py`) vẫn chạy được, vì `common.py` chỉ import torch khi cần | Cài PyTorch theo Bước 0 |
| Val kẹt ở 4,126 sau 20.000 bước, đúng loss lúc khởi tạo | Viết `p = p - cur * g`: tạo mảng mới, mảng trong `params` không đổi | Cập nhật tại chỗ: `p -= cur * g` |
| Loss minibatch bước 0 khoảng 30 thay vì khoảng 4,1; val cuối 0,8185 thay vì 0,8109 | Quên nhân W2 với 0,01, logits ban đầu quá lớn và tự tin sai | Giữ `* 0.01` cho W2 và `(5/3)/√(3d)` cho W1 (mục 6) |
| `FileNotFoundError: best.npz` | Chạy `sample.py` trước `grid.py` | Chạy `grid.py` trước |
| Chạy lại lưới, cấu hình thắng là d = 10 chứ không phải d = 30 | Đổi seed hoặc chạy bản PyTorch; d = 30 chỉ hơn d = 10 đúng 0,0037, nhỏ hơn nhiễu seed 0,006 | Không phải lỗi. Giữ cấu hình val thấp nhất của bạn, ghi khoảng nhiễu vào README |
| `RuntimeWarning: divide by zero encountered in log`, val trên 1,3 | lr quá lớn (với d = 10, lr 3 cho val 1,3246) | Giữ lr trong khoảng 0,1–0,3 |
| `mlp.py` báo lỗi tensor nằm trên hai thiết bị khác nhau | Quên `.to(device)` cho `Xtr[ix]`, `Ytr[ix]` hoặc cho X, Y lúc đo loss cuối | Chuyển mọi tensor đưa vào `loss_of` sang cùng `device` |
| `mlp.py` trên mps hoặc cuda chậm hơn cpu | Mỗi bước chỉ 32 mẫu, thời gian gửi việc sang GPU lấn át thời gian tính | Không phải lỗi. Dùng cpu, ghi số giây của cả hai máy vào README |
| Tên sinh ra có 2 hoặc 5–6 chữ | Cửa sổ 3 ký tự không đếm được đã qua mấy khoảng trắng (mục 8) | Không phải lỗi code. Train lâu hơn không giúp (Bước 5); cần cửa sổ rộng hơn |
| Val gần bằng train, nhưng test tệ hơn val rõ rệt | Tự chia lại dữ liệu theo mẫu, hoặc dùng test khi chọn d, lr | Chỉ chia bằng `split_words` trong `common.py`; `grid.py` không được chứa `Xte`, `Yte` |

### Tiêu chí đạt

Lab đạt khi mọi dòng dưới đây đạt. Cột cuối là số đã chạy thật khi soạn bài, để bạn so.

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | `ten_viet.txt` đúng chuẩn | 4.000 dòng, kiểm NFC in `True`, V = 60 | 4.000; `True`; 60 |
| 1 | Bảng đếm đúng | Dòng đầu in `OK`; loss val trong khoảng 1,57 ± 0,01 | `OK`; 1,5710 |
| 2 | Bigram mạng đúng | Bước 0 đúng 4,0943; val sau 1.000 bước không thấp hơn bảng đếm rõ rệt | 4,0943; 1,6092 |
| 3 | MLP học được ngữ cảnh | Loss val dưới 0,90; có `loss_mlp.png` | 0,8109 |
| 3 | Bản PyTorch chạy được | `mlp.py` chạy trọn trên cpu, in `18860` tham số, val dưới 0,90 | Chưa chạy trong môi trường soạn |
| 4 | Lưới chọn đúng cách | `grid.md` 9 dòng; chọn theo val; `grid.py` không dùng test | d = 30, lr 0,1, val 0,8072 |
| 5 | Test mở đúng một lần | Chênh test và val của mô hình đã chọn dưới 0,05 | 0,7880 so với 0,8072 (chênh 0,019) |
| 5 | Tên sinh ra có chữ thật | `samples.txt` 20 dòng; trên 1.000 tên, từ 90% chữ trở lên có trong train | 95% (bigram 16%) |
| 6 | README đủ mục | Đủ 7 mục ở Bước 6, bảng số đo điền bằng số của bạn | — |

## Bài tập có lời giải

Mười ba bài, từ dễ đến khó. Làm trên giấy trước, máy tính bỏ túi được phép. Bài 2, Bài 5, Bài 7, Bài 10, Bài 11, Bài 12 và Bài 13 có thêm code NumPy chạy trên CPU (không cần PyTorch). Chỉ xem lời giải sau khi đã có đáp số của mình. Mọi con số trong lời giải đã được kiểm lại bằng code. Ký hiệu giống hai bài giảng: `.` là ký tự bắt đầu/kết thúc, V là cỡ từ vựng, log là log tự nhiên, NLL là NLL trung bình mỗi cặp.

### Bài 1 (Dễ) — Dựng bảng đếm và bảng xác suất

Tập dữ liệu chỉ có 3 tên: `an`, `na`, `nan`. Gán số `.`=0, a=1, n=2, nên V = 3. (a) Liệt kê mọi cặp bigram. (b) Dựng bảng đếm N (hàng là ký tự trước, cột là ký tự sau). (c) Chuẩn hoá từng hàng thành bảng xác suất P.

**Lời giải.**

Các cặp:

- `an` → (.,a) (a,n) (n,.)
- `na` → (.,n) (n,a) (a,.)
- `nan` → (.,n) (n,a) (a,n) (n,.)

Tổng 10 cặp. Bảng đếm:

| trước \\ sau | . | a | n | tổng hàng |
| --- | --- | --- | --- | --- |
| . | 0 | 1 | 2 | 3 |
| a | 1 | 0 | 2 | 3 |
| n | 2 | 2 | 0 | 4 |

Kiểm tra: 3 + 3 + 4 = 10, đúng số cặp. Hàng `.` có tổng 3 vì có 3 tên.

Chia mỗi ô cho tổng hàng của nó:

- Hàng `.`: P(a | .) = 1/3 ≈ 0,3333; P(n | .) = 2/3 ≈ 0,6667.
- Hàng a: P(. | a) = 1/3; P(n | a) = 2/3.
- Hàng n: P(. | n) = 0,5; P(a | n) = 0,5.

Mỗi hàng cộng lại bằng 1. Ô P(. | .) = 0 là đúng: không có tên rỗng. Ô P(a | a) = 0 và P(n | n) = 0 vì dữ liệu không có "aa" hay "nn".

### Bài 2 (Dễ) — Tính NLL tay

Dùng bảng P của Bài 1. (a) Tính likelihood và NLL của từng tên. (b) Tính NLL trung bình mỗi cặp trên cả 3 tên. (c) So với mốc "đoán mù" ln V.

**Lời giải.**

Công thức của Bài giảng 1, mục 6:

```latex
\mathrm{NLL} = -\frac{1}{n}\sum_{i=1}^{n} \log P(y_i \mid x_i)
```

- `an`: 1/3 × 2/3 × 1/2 = 1/9. NLL cả tên = ln 9 ≈ 2,1972.
- `na`: P(n | .) × P(a | n) × P(. | a) = 2/3 × 1/2 × 1/3 = 1/9. NLL = 2,1972.
- `nan`: 2/3 × 1/2 × 2/3 × 1/2 = 1/9. NLL = 2,1972.

Tình cờ cả ba tên có cùng likelihood 1/9. Nhưng `nan` dài 4 cặp, nên trung bình mỗi cặp của nó thấp hơn: 2,1972 / 4 ≈ 0,5493, so với 2,1972 / 3 ≈ 0,7324 của `an`.

Tổng NLL = 3 × 2,1972 = 6,5917. Chia cho 10 cặp: NLL trung bình ≈ **0,6592**.

Mốc đoán mù: ln 3 ≈ 1,0986. Bảng đếm thấp hơn rõ, nên nó đã học được gì đó. Chú ý chia cho số cặp (10), không chia cho số tên (3).

Kiểm tra bằng code:

```python
import numpy as np

words = ["an", "na", "nan"]
stoi = {".": 0, "a": 1, "n": 2}
V = len(stoi)

N = np.zeros((V, V))
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        N[stoi[c1], stoi[c2]] += 1
P = N / N.sum(axis=1, keepdims=True)

logp = []
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        logp.append(np.log(P[stoi[c1], stoi[c2]]))
nll = -np.mean(logp)
print(N)
print(len(logp), round(nll, 4), round(np.exp(nll), 4), round(np.log(V), 4))
```

Kết quả (đã chạy, numpy 2.x):

```
[[0. 1. 2.]
 [1. 0. 2.]
 [2. 2. 0.]]
10 0.6592 1.9332 1.0986
```

Số thứ ba là perplexity e^0,6592 ≈ 1,9332. Bài 6 sẽ đọc con số này.

### Bài 3 (Dễ) — One-hot, softmax và loss một mẫu

V = 3. Cho W là ma trận 3 × 3 có hàng 2 bằng \[2, 0, −1\]. (a) Ký tự vào có chỉ số 2. Viết one-hot của nó và tính x × W. (b) Tính softmax của kết quả. (c) Tính loss nếu nhãn đúng là y = 0, rồi nếu y = 2. (d) Cộng 10 vào mọi logit thì p đổi thế nào? (e) Tính gradient của loss theo logit khi y = 0.

**Lời giải.**

One-hot của chỉ số 2: x = \[0, 0, 1\]. Nhân với W chỉ giữ lại hàng 2. Vậy logit z = \[2, 0, −1\].

Softmax:

```latex
p_j = \frac{e^{z_j}}{\sum_k e^{z_k}}
```

- exp: e² ≈ 7,3891; e⁰ = 1; e⁻¹ ≈ 0,3679. Tổng ≈ 8,7569.
- p ≈ \[0,8438; 0,1142; 0,0420\]. Tổng bằng 1.

Loss khi y = 0: −ln 0,8438 ≈ 0,1698. Khi y = 2: −ln 0,0420 ≈ 3,1698. Mô hình đặt ít xác suất nhất vào nhãn đúng thì bị phạt nặng nhất.

Cộng 10: z = \[12, 10, 9\]. Mỗi e mũ nhân thêm e¹⁰, tử và mẫu cùng nhân, nên p không đổi: vẫn \[0,8438; 0,1142; 0,0420\].

Gradient = p trừ one-hot của y = \[0,8438 − 1; 0,1142; 0,0420\] ≈ \[−0,1562; 0,1142; 0,0420\]. Logit đúng bị đẩy lên (gradient âm), hai logit sai bị kéo xuống. Tổng ba phần tử bằng 0.

### Bài 4 (Dễ) — Lấy mẫu tay và greedy

Dùng bảng P của 5 tên `an`, `anh`, `hà`, `lan`, `nam` ở Bài giảng 1, mục 4. Máy lần lượt bốc u = 0,85; 0,60; 0,90; 0,20. (a) Tên sinh ra là gì? Xác suất sinh đúng tên đó là bao nhiêu? (b) Greedy (luôn chọn ô lớn nhất) sinh ra tên gì? (c) Mô hình có thể sinh ra `hàn` không?

**Lời giải.**

Dùng xác suất cộng dồn theo thứ tự cột (`.`, a, h, l, m, n, à):

1. Hàng `.`: a ∈ \[0; 0,4), h ∈ \[0,4; 0,6), l ∈ \[0,6; 0,8), n ∈ \[0,8; 1). u = 0,85 → **n**.
2. Hàng n: `.` ∈ \[0; 0,5), a ∈ \[0,5; 0,75), h ∈ \[0,75; 1). u = 0,60 → **a**.
3. Hàng a: m ∈ \[0; 0,25), n ∈ \[0,25; 1). u = 0,90 → **n**.
4. Hàng n: u = 0,20 → **.** → dừng.

Tên sinh ra: `nan`. Nó không có trong 5 tên gốc. Xác suất = 0,2 × 0,25 × 0,75 × 0,5 = 0,01875.

Greedy: hàng `.` lớn nhất là a (0,4). Hàng a lớn nhất là n (0,75). Hàng n lớn nhất là `.` (0,5). Kết quả luôn là `an`, lần nào cũng vậy. Xác suất của `an` chỉ là 0,15, nên greedy bỏ qua 85% khả năng còn lại.

`hàn` cần cặp (à, n). Hàng à chỉ có P(. | à) = 1. Nên P(n | à) = 0 và mô hình không bao giờ sinh `hàn`. Đây là lý do cần smoothing (Bài 5) hoặc mạng nơ-ron.

### Bài 5 (Vừa) — Tác dụng của smoothing

Vẫn bảng 5 tên, V = 7. Chấm tên mới `nha`. (a) Tính NLL của `nha` khi k = 0. (b) Tính lại với k = 1 (add-one). (c) Smoothing làm NLL trên chính 5 tên train thay đổi thế nào?

**Lời giải.**

Các cặp của `nha`: (.,n), (n,h), (h,a), (a,.).

Với k = 0: P(n | .) = 0,2; P(h | n) = 0,25; P(a | h) = 0; P(. | a) = 0. Chỉ một ô bằng 0 là tích bằng 0, ln 0 = −∞, nên NLL = +∞. Ở đây có tới hai ô 0.

Với k = 1, công thức của Bài giảng 1, mục 7:

```latex
P_k(b \mid a) = \frac{N[a, b] + k}{\sum_{c} N[a, c] + kV}
```

- Hàng `.`: đếm gốc tổng 5, cộng 7 thành 12. N\[., n\] = 1 → (1 + 1) / 12 ≈ 0,1667.
- Hàng n: tổng 4 + 7 = 11. N\[n, h\] = 1 → 2 / 11 ≈ 0,1818.
- Hàng h: tổng 2 + 7 = 9. N\[h, a\] = 0 → 1 / 9 ≈ 0,1111.
- Hàng a: tổng 4 + 7 = 11. N\[a, .\] = 0 → 1 / 11 ≈ 0,0909.

NLL cả tên = 1,7918 + 1,7047 + 2,1972 + 2,3979 = 8,0916. Trung bình mỗi cặp = 8,0916 / 4 ≈ **2,0229**. Lớn, nhưng hữu hạn.

Cái giá: trên 5 tên train, NLL tăng từ 0,8031 (k = 0) lên 0,9584 (k = 0,1) và 1,4479 (k = 1). Smoothing lấy bớt xác suất của cặp đã thấy để chia cho cặp chưa thấy. Train kém đi một chút, đổi lại không bao giờ nổ vô cùng trên dữ liệu mới.

Kiểm tra bằng code:

```python
import numpy as np

words = ["an", "anh", "hà", "lan", "nam"]
chars = sorted(set("".join(words)))          # a h l m n à
stoi = {c: i + 1 for i, c in enumerate(chars)}
stoi["."] = 0
V = len(stoi)                                # 7

N = np.zeros((V, V))
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        N[stoi[c1], stoi[c2]] += 1

def avg_nll(P, ws):
    s, n = 0.0, 0
    for w in ws:
        cs = ["."] + list(w) + ["."]
        for c1, c2 in zip(cs, cs[1:]):
            s -= np.log(P[stoi[c1], stoi[c2]])
            n += 1
    return s / n

with np.errstate(divide="ignore"):
    for k in [0, 0.1, 1]:
        P = (N + k) / (N + k).sum(axis=1, keepdims=True)
        print(k, round(avg_nll(P, words), 4), round(avg_nll(P, ["nha"]), 4))
```

Kết quả (đã chạy, numpy 2.x):

```
0 0.8031 inf
0.1 0.9584 2.5608
1 1.4479 2.0229
```

Cột giữa là NLL trên 5 tên train, cột cuối là NLL trung bình của `nha`. Chọn k bao nhiêu là việc của tập val (Bài 12).

### Bài 6 (Vừa) — Perplexity

(a) Tính perplexity ứng với NLL = 0,8031 (bigram 5 tên), ln 7 (đoán mù với V = 7) và 2,45 (bigram trên `names.txt`). (b) Perplexity nhỏ nhất có thể là bao nhiêu? (c) Trên 4.000 tên Việt, val của bigram là 1,5703, của MLP 3 ký tự là 0,811. Đổi ra perplexity và diễn giải. (d) Đổi NLL 0,8031 sang đơn vị bit.

**Lời giải.**

```latex
\mathrm{PPL} = e^{\mathrm{NLL}}
```

| NLL | Perplexity | Đọc là |
| --- | --- | --- |
| 0 | 1 | Mô hình hoàn hảo, luôn chắc chắn đúng |
| 0,8031 | 2,23 | Phân vân giữa khoảng 2 lựa chọn mỗi bước |
| 0,811 (MLP, val) | 2,25 | Khoảng 2 lựa chọn |
| 1,5703 (bigram, val) | 4,81 | Khoảng 5 lựa chọn |
| ln 7 = 1,9459 | 7,00 | Đoán mù đúng bằng V |
| 2,45 | 11,59 | Khoảng 12 trong 27 ký tự |

Perplexity nhỏ nhất là 1, khi NLL = 0. Mô hình đoán mù có perplexity đúng bằng V. Nên perplexity dễ đọc hơn NLL: nó là "số lựa chọn ngang nhau" mà mô hình còn phân vân.

Trên 4.000 tên, MLP thu hẹp sự phân vân từ khoảng 4,8 xuống 2,25 lựa chọn mỗi bước, tức giảm hơn hai lần. Nhìn NLL (1,57 → 0,81) chỉ thấy "giảm gần một nửa", khó cảm nhận hơn.

Đổi sang bit: chia cho ln 2 ≈ 0,6931. 0,8031 / 0,6931 ≈ 1,1586 bit mỗi ký tự. Perplexity không đổi: 2^1,1586 ≈ 2,23. Hai cách viết cùng một đại lượng.

### Bài 7 (Vừa) — Hai bước gradient trên logit

V = 3. Logit ban đầu z = \[0, 0, 0\], nhãn đúng y = 1, learning rate 1. (a) Tính p, loss và gradient. (b) Cập nhật z một bước, tính loss mới. (c) Vì sao loss giảm chậm dần?

**Lời giải.**

z = 0 nên p = \[1/3, 1/3, 1/3\]. Loss = −ln(1/3) = ln 3 ≈ 1,0986, đúng mốc đoán mù.

Gradient = p − one-hot(1) = \[1/3, −2/3, 1/3\] ≈ \[0,3333; −0,6667; 0,3333\].

z mới = z − 1 × gradient = \[−0,3333; 0,6667; −0,3333\].

exp: e^−0,3333 ≈ 0,7165; e^0,6667 ≈ 1,9477. Tổng ≈ 0,7165 + 1,9477 + 0,7165 = 3,3807. p ≈ \[0,2119; 0,5761; 0,2119\]. Loss = −ln 0,5761 ≈ 0,5514.

Loss giảm chậm dần vì gradient = p − one-hot. Khi p\[y\] tiến về 1, phần tử đúng p\[y\] − 1 tiến về 0. Mô hình càng đúng thì càng ít bị đẩy.

Kiểm tra bằng code:

```python
import numpy as np

z = np.zeros(3)          # logits ban đầu
y = 1                    # nhãn đúng
lr = 1.0
for step in range(3):
    p = np.exp(z) / np.exp(z).sum()
    loss = -np.log(p[y])
    grad = p.copy()
    grad[y] -= 1         # p trừ one-hot của y
    print(step, np.round(z, 4), np.round(p, 4), round(loss, 4))
    z = z - lr * grad
```

Kết quả (đã chạy, numpy 2.x):

```
0 [0. 0. 0.] [0.3333 0.3333 0.3333] 1.0986
1 [-0.3333  0.6667 -0.3333] [0.2119 0.5761 0.2119] 0.5514
2 [-0.5453  1.0905 -0.5453] [0.1402 0.7196 0.1402] 0.329
```

Bước 1 giảm 0,547, bước 2 chỉ giảm 0,222. Đây cũng là lý do mạng bigram ở Bài giảng 2, mục 5 tiến về bảng đếm nhanh lúc đầu rồi chậm dần.

### Bài 8 (Vừa) — Đếm tham số của MLP

MLP kiểu Bengio: embedding C, nối block\_size vector, một lớp ẩn tanh, lớp ra logits. (a) Cấu hình của Karpathy trong makemore Part 2: V = 27, d = 2, block\_size = 3, hidden = 100. Đếm tham số từng khối. (b) Bảng đếm nhìn 3 ký tự với V = 27 cần bao nhiêu ô? (c) V = 60, d = 10, hidden = 200. Tăng block\_size từ 3 lên 8 thì thêm bao nhiêu tham số?

**Lời giải.**

Công thức tổng quát:

```latex
\#\text{tham số} = \underbrace{V d}_{C} + \underbrace{(\text{block\_size} \cdot d) H + H}_{W_1,\, b_1} + \underbrace{H V + V}_{W_2,\, b_2}
```

| Khối | Shape (V = 27, d = 2, block 3, H = 100) | Số tham số |
| --- | --- | --- |
| C | 27 × 2 | 54 |
| W1, b1 | 6 × 100, 100 | 700 |
| W2, b2 | 100 × 27, 27 | 2.727 |
| Tổng |  | 3.481 |

Đầu vào lớp ẩn có 3 × 2 = 6 số, không phải 3 hay 2. Đây là chỗ hay đếm nhầm nhất.

Bảng đếm 3 ký tự: 27³ = 19.683 hàng × 27 cột = 531.441 ô, gấp khoảng 153 lần MLP.

Với V = 60, d = 10, H = 200:

- block 3: 600 + (30 × 200 + 200) + 12.060 = 600 + 6.200 + 12.060 = 18.860 (khớp Bài giảng 2, mục 6).
- block 8: 600 + (80 × 200 + 200) + 12.060 = 600 + 16.200 + 12.060 = 28.860.

Chỉ W1 lớn lên: thêm 5 × 10 × 200 = 10.000 tham số. C và W2 không đổi. Bảng đếm 8 ký tự thì cần 60⁹ ≈ 1,0 × 10¹⁶ ô, không thể lưu nổi.

### Bài 9 (Vừa) — Dữ liệu ngữ cảnh và vì sao chia train/val/test

(a) Với block\_size = 3, liệt kê các mẫu (ngữ cảnh → nhãn) của tên `lan`. 5 tên `an`, `anh`, `hà`, `lan`, `nam` cho bao nhiêu mẫu? (b) Bạn chia 80/10/10 theo **mẫu** thay vì theo **tên**. Sai ở đâu? (c) Ba mô hình trên 4.000 tên Việt:

| Mô hình | Loss train | Loss val |
| --- | --- | --- |
| A: bigram (bảng đếm, k = 0) | 1,5664 | 1,5703 |
| B: MLP d = 10, block 3 | 0,784 | 0,811 |
| C: MLP rất lớn (giả định) | 0,35 | 0,95 |

Chẩn đoán từng mô hình. Chọn mô hình nào, dựa trên tập nào? Khi nào mới được nhìn test?

**Lời giải.**

Ngữ cảnh bắt đầu bằng ba dấu `.` rồi trượt dần:

| Ngữ cảnh (x) | Nhãn (y) |
| --- | --- |
| . . . | l |
| . . l | a |
| . l a | n |
| l a n | . |

Mỗi tên dài L cho L + 1 mẫu. 5 tên: 3 + 4 + 3 + 4 + 4 = 18 mẫu, đúng bằng 18 cặp bigram. Số mẫu không phụ thuộc block\_size; chỉ độ dài ngữ cảnh thay đổi.

Chia theo mẫu: `. l a → n` có thể rơi vào train, còn `l a n → .` rơi vào val. Mô hình đã thấy gần hết tên `lan` khi train. Loss val khi đó thấp giả, không còn đo khả năng với tên thật sự mới. Phải xáo và chia danh sách tên trước, rồi mới tạo mẫu cho từng tập.

Chẩn đoán:

- A: train ≈ val, cả hai cao. Underfit: một ký tự ngữ cảnh là quá ít.
- B: cả hai thấp, khoảng cách nhỏ (0,027). Khớp tốt.
- C: train thấp nhất nhưng val cao hơn B. Overfit: thuộc lòng tên train.

Chọn B, dựa trên val. Nếu xét train thì C luôn thắng, đúng mô hình tệ nhất khi gặp tên mới. Test chỉ mở một lần, sau khi đã chốt B và mọi siêu tham số. Dùng test để chọn thì test thành val thứ hai, con số báo cáo sẽ lạc quan.

### Bài 10 (Khó) — Temperature khi lấy mẫu

Temperature T chia logit trước softmax. Với bảng đếm, logit là ln P, nên công thức thành:

```latex
q_j = \frac{e^{z_j / T}}{\sum_k e^{z_k / T}} = \frac{p_j^{1/T}}{\sum_k p_k^{1/T}}
```

Dùng bảng 5 tên. (a) Hàng `.` là (a 0,4; h 0,2; l 0,2; n 0,2). Tính q với T = 0,5 và T = 2. (b) Khi T → 0 thì sao? (c) Tính xác suất sinh đúng tên `an` với T = 0,5; 1; 2. (d) Sinh 1.000 tên với mỗi T, đếm số lần ra `an` và số tên khác nhau.

**Lời giải.**

T = 0,5 là bình phương: (0,16; 0,04; 0,04; 0,04), tổng 0,28. q ≈ (0,5714; 0,1429; 0,1429; 0,1429). Chữ a từ 40% lên 57%: phân phối nhọn hơn.

T = 2 là căn bậc hai: (0,6325; 0,4472; 0,4472; 0,4472), tổng 1,9741. q ≈ (0,3204; 0,2265; 0,2265; 0,2265). Chữ a xuống 32%: phân phối phẳng hơn.

T → 0: số mũ 1/T rất lớn, ô lớn nhất áp đảo, q tiến về (1, 0, 0, 0). Đó là greedy của Bài 4. T → ∞ thì mọi ô khác 0 bằng nhau. Ô bằng 0 vẫn là 0 với mọi T, nên temperature không thay thế smoothing.

Xác suất sinh `an` = q(a | .) × q(n | a) × q(. | n). Làm tương tự cho hàng a (0,25; 0,75) và hàng n (0,5; 0,25; 0,25):

| T | q(a \| .) | q(n \| a) | q(. \| n) | P(`an`) |
| --- | --- | --- | --- | --- |
| 0,5 | 0,5714 | 0,9000 | 0,6667 | 0,3429 |
| 1 | 0,4 | 0,75 | 0,5 | 0,1500 |
| 2 | 0,3204 | 0,6340 | 0,4142 | 0,0841 |

T nhỏ: mô hình lặp lại tên "an toàn" nhiều hơn. T lớn: đa dạng hơn, nhưng dễ ra chuỗi lạ.

Code:

```python
import numpy as np

words = ["an", "anh", "hà", "lan", "nam"]
chars = sorted(set("".join(words)))
stoi = {c: i + 1 for i, c in enumerate(chars)}
stoi["."] = 0
itos = {i: c for c, i in stoi.items()}
V = len(stoi)
N = np.zeros((V, V))
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        N[stoi[c1], stoi[c2]] += 1
P = N / N.sum(axis=1, keepdims=True)

def temper(P, T):
    Q = P ** (1 / T)            # ô 0 vẫn là 0
    return Q / Q.sum(axis=1, keepdims=True)

for T in [0.5, 1.0, 2.0]:
    Q = temper(P, T)
    rng = np.random.default_rng(0)
    names = []
    for _ in range(1000):
        ix, out = 0, []
        while True:
            ix = rng.choice(V, p=Q[ix])
            if ix == 0:
                break
            out.append(itos[ix])
        names.append("".join(out))
    print(T, np.round(Q[0], 4), names.count("an"), len(set(names)))
```

Kết quả (đã chạy, numpy 2.x):

```
0.5 [0.     0.5714 0.1429 0.1429 0.     0.1429 0.    ] 337 34
1.0 [0.  0.4 0.2 0.2 0.  0.2 0. ] 147 37
2.0 [0.     0.3204 0.2265 0.2265 0.     0.2265 0.    ] 81 39
```

Số lần ra `an` (337, 147, 81 trên 1.000) khớp với xác suất tính tay (0,3429; 0,15; 0,0841). Số tên khác nhau tăng từ 34 lên 39 khi T tăng. Con số cụ thể phụ thuộc seed; xu hướng thì không.

### Bài 11 (Khó) — Lan truyền xuôi một MLP tí hon bằng tay

Từ vựng `.`=0, a=1, n=2 (V = 3). d = 2, block\_size = 2, lớp ẩn H = 2, b1 = 0, b2 = 0.

```
C  = [[0, 0], [1, -1], [0.5, 2]]
W1 = [[0.5, 0], [0, 0.5], [1, 0], [0, -0.5]]     # 4 x 2
W2 = [[1, 0, -1], [0, 1, 1]]                     # 2 x 3
```

Ngữ cảnh là "a n" (chỉ số 1, 2), nhãn đúng là `.` (y = 0). (a) Tra embedding và nối. (b) Tính h = tanh(x W1 + b1). (c) Tính logits, p và loss. (d) Đếm tổng số tham số.

**Lời giải.**

```latex
h = \tanh(x W_1 + b_1), \qquad z = h W_2 + b_2, \qquad p = \mathrm{softmax}(z)
```

Tra C\[1\] = \[1, −1\], C\[2\] = \[0,5; 2\]. Nối: x = \[1, −1, 0,5, 2\], vector 4 chiều = block\_size × d.

x W1, cột 0: 1 × 0,5 + (−1) × 0 + 0,5 × 1 + 2 × 0 = 1,0. Cột 1: 1 × 0 + (−1) × 0,5 + 0,5 × 0 + 2 × (−0,5) = −1,5.

h = \[tanh 1; tanh(−1,5)\] ≈ \[0,7616; −0,9051\].

z = h W2: cột 0 = 0,7616; cột 1 = −0,9051; cột 2 = −0,7616 + (−0,9051) = −1,6667.

exp ≈ (2,1417; 0,4045; 0,1889), tổng ≈ 2,7350. p ≈ \[0,7831; 0,1479; 0,0691\]. Loss = −ln 0,7831 ≈ **0,2445**.

Tham số: C 3 × 2 = 6; W1 4 × 2 = 8, b1 2; W2 2 × 3 = 6, b2 3. Tổng 6 + 10 + 9 = 25. Khớp công thức Bài 8: 3 × 2 + (2 × 2) × 2 + 2 + 2 × 3 + 3 = 25.

Kiểm tra bằng code:

```python
import numpy as np

C  = np.array([[0, 0], [1, -1], [0.5, 2]])
W1 = np.array([[0.5, 0], [0, 0.5], [1, 0], [0, -0.5]])
b1 = np.zeros(2)
W2 = np.array([[1, 0, -1], [0, 1, 1.0]])
b2 = np.zeros(3)

ctx = [1, 2]                     # "a n"
y = 0                            # ký tự kế là "."
x = C[ctx].reshape(-1)           # (4,)
h = np.tanh(x @ W1 + b1)         # (2,)
z = h @ W2 + b2                  # (3,)
p = np.exp(z) / np.exp(z).sum()
print(x, np.round(h, 4))
print(np.round(z, 4), np.round(p, 4), round(-np.log(p[y]), 4))
print(C.size + W1.size + b1.size + W2.size + b2.size)
```

Kết quả (đã chạy, numpy 2.x):

```
[ 1.  -1.   0.5  2. ] [ 0.7616 -0.9051]
[ 0.7616 -0.9051 -1.6667] [0.7831 0.1479 0.0691] 0.2445
25
```

`C[ctx].reshape(-1)` chính là `emb.view(-1, block * d)` trong code PyTorch của Bài giảng 2, chỉ khác là ở đây batch có một mẫu.

### Bài 12 (Khó) — Chọn k smoothing bằng tập val

Train là 5 tên `an`, `anh`, `hà`, `lan`, `nam`. Val là 2 tên mới `nan`, `han`. (a) Vì sao val NLL với k = 0 bằng vô cùng? (b) Quét k, ghi NLL train và val. (c) Chọn k nào? Vì sao không chọn theo train?

**Lời giải.**

`nan` chỉ gồm cặp đã thấy. `han` có cặp (h,a) chưa từng xuất hiện, nên P(a | h) = 0 khi k = 0. Một cặp là đủ làm val NLL = ∞ (Bài giảng 1, mục 7).

```python
import numpy as np

train = ["an", "anh", "hà", "lan", "nam"]
val = ["nan", "han"]
chars = sorted(set("".join(train)))
stoi = {c: i + 1 for i, c in enumerate(chars)}
stoi["."] = 0
V = len(stoi)

N = np.zeros((V, V))
for w in train:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        N[stoi[c1], stoi[c2]] += 1

def avg_nll(P, ws):
    s, n = 0.0, 0
    for w in ws:
        cs = ["."] + list(w) + ["."]
        for c1, c2 in zip(cs, cs[1:]):
            s -= np.log(P[stoi[c1], stoi[c2]])
            n += 1
    return s / n

def table(k):
    return (N + k) / (N + k).sum(axis=1, keepdims=True)

with np.errstate(divide="ignore"):
    for k in [0, 0.01, 0.1, 0.2, 0.5, 1, 2]:
        P = table(k)
        print(k, round(avg_nll(P, train), 4), round(avg_nll(P, val), 4))

ks = np.round(np.arange(0.01, 3.001, 0.01), 2)
vals = [avg_nll(table(k), val) for k in ks]
best = int(np.argmin(vals))
print("k tốt nhất:", ks[best], round(vals[best], 4))
```

Kết quả (đã chạy, numpy 2.x):

```
0 0.8031 inf
0.01 0.822 1.496
0.1 0.9584 1.3102
0.2 1.0665 1.316
0.5 1.2699 1.3998
1 1.4479 1.5134
2 1.6142 1.6416
k tốt nhất: 0.13 1.3071
```

Đọc hai cột:

- Train tăng đều theo k. Nếu chọn theo train thì luôn ra k = 0, đúng lựa chọn nổ vô cùng trên val.
- Val giảm rồi tăng. k quá nhỏ: cặp (h,a) gần 0, bị phạt nặng. k quá lớn: bảng bị kéo về đều, mất cả những gì đã học. Đáy nằm ở k ≈ 0,13, val NLL ≈ 1,3071.

Chọn k = 0,13. Đây là việc "chọn siêu tham số bằng val" của Bài giảng 2, mục 7, thu nhỏ lại. Với chỉ 2 tên val, con số này rất nhiễu. Trên 4.000 tên thật, hãy làm lại ở Lab với 400 tên val. Sau khi chốt k mới đo test một lần.

### Bài 13 (Khó) — Quét learning rate theo thang log

Mạng bigram của Bài giảng 2, mục 5 trên 5 tên, W = 0, train đúng 20 bước full batch. (a) Bạn muốn thử learning rate từ 0,01 đến 1.000 bằng 6 lần chạy. Chọn 6 giá trị thế nào? (b) Chạy và đọc bảng: chọn lr nào? Vì sao lr = 1.000 cho loss lớn hơn cả đoán mù ln 7? (c) Lưới thô chỉ cho biết đáy nằm quanh 10. Làm gì tiếp?

**Lời giải.**

Ta không biết lr đúng là 0,01 hay 50. Khác biệt giữa 0,01 và 0,1 quan trọng ngang khác biệt giữa 10 và 100. Nên chọn theo bội số, không theo hiệu số: 0,01; 0,1; 1; 10; 100; 1.000, mỗi bước nhân 10. Chia đều thang thường (`np.linspace`) thì ra 0,01; 200; 400; 600; 800; 1.000. Năm trên sáu giá trị nằm trên 100, bỏ trống cả vùng 0,01–100 nơi đáy thật nằm.

```python
import numpy as np

words = ["an", "anh", "hà", "lan", "nam"]
chars = sorted(set("".join(words)))
stoi = {c: i + 1 for i, c in enumerate(chars)}
stoi["."] = 0
V = len(stoi)
xs, ys = [], []
for w in words:
    cs = ["."] + list(w) + ["."]
    for c1, c2 in zip(cs, cs[1:]):
        xs.append(stoi[c1])
        ys.append(stoi[c2])
xs, ys = np.array(xs), np.array(ys)
n = len(ys)
xenc = np.eye(V)[xs]                               # one-hot (18, 7)

def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    return np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)

def train(lr, steps=20):
    W = np.zeros((V, V))                           # W = 0: không phụ thuộc seed
    for _ in range(steps):
        dz = softmax(xenc @ W)
        dz[np.arange(n), ys] -= 1                  # softmax trừ one-hot
        W -= lr * (xenc.T @ dz) / n
    p = softmax(xenc @ W)
    return -np.log(p[np.arange(n), ys]).mean()

print("thang log:")
for lr in 10.0 ** np.arange(-2, 4):                # 0.01, 0.1, 1, 10, 100, 1000
    print(f"{lr:>9g}  {train(lr):.4f}")
print("thang thường:")
for lr in np.linspace(0.01, 1000, 6):
    print(f"{lr:>9.2f}  {train(lr):.4f}")
print("lưới mịn quanh đáy:")
for lr in [3, 10, 20, 30, 50]:
    print(f"{lr:>9g}  {train(lr):.4f}")
```

Kết quả (đã chạy, numpy 2.x):

```
thang log:
     0.01  1.9343
      0.1  1.8360
        1  1.2965
       10  0.8519
      100  3.4899
     1000  30.8651
thang thường:
     0.01  1.9343
   200.01  8.5116
   400.01  10.2604
   600.00  22.7802
   800.00  18.7973
  1000.00  30.8651
lưới mịn quanh đáy:
        3  0.9954
       10  0.8519
       20  0.8255
       30  1.0380
       50  1.4369
```

Đọc thang log, loss đi xuống rồi vọt lên:

- lr 0,01 và 0,1: 20 bước quá ngắn, loss gần như vẫn ở mốc đoán mù 1,9459.
- lr 10: tốt nhất lưới, 0,8519, đã gần 0,8031 của bảng đếm.
- lr 100 và 1.000: mỗi bước nhảy vượt qua đáy. Mô hình dồn gần hết xác suất vào đáp án sai, và NLL không có trần, nên loss vượt xa ln 7. Số ở vùng này rất nhạy với làm tròn; máy khác có thể ra số khác, nhưng vẫn lớn hơn hẳn ln 7.

Thang thường chỉ cho một điểm dưới 100, nên không tìm ra vùng tốt.

Bước tiếp theo là quét mịn quanh đáy thô: 3; 10; 20; 30; 50. Đáy mịn ở khoảng 20 (0,8255), và 30 đã bắt đầu tệ đi. Chọn 10–20, hơi lệch về phía nhỏ vì ngay sau đáy loss vọt lên rất nhanh. Karpathy trong makemore Part 2 làm biến thể một lần chạy: tăng lr dần theo thang log qua 1.000 bước rồi vẽ loss. Cách đó nhanh hơn nhưng lẫn hai hiệu ứng (lr tăng và mô hình đã học dần), nên chỉ dùng để ước lượng thô. Khi chọn 3 learning rate cho lưới ở Lab, cũng cho chúng cách nhau theo bội số.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `P.sum(dim=1)` không toàn số 1, nhưng code không báo lỗi | Quên `keepdim=True`, broadcasting chia theo cột thay vì theo hàng | `P / P.sum(dim=1, keepdim=True)` (NumPy: `axis=1, keepdims=True`); luôn in `P.sum(dim=1)` để kiểm |
| NLL ra `inf` trên val hoặc trên một tên mới | Cặp chưa thấy có xác suất 0, ln 0 = −∞ (Bài 5) | Cộng k > 0 vào bảng đếm; chọn k bằng val (Bài 12) |
| Bảng xác suất có cả một hàng `nan` | Ký tự không xuất hiện trong train, hàng đếm toàn 0, chia 0/0 | Smoothing k > 0; hoặc dựng từ vựng từ chính tập train |
| NLL trung bình lớn gấp vài lần số kỳ vọng | Chia cho số tên thay vì số cặp | Chia cho tổng số cặp, kể cả cặp có `.` (Bài 2) |
| Loss âm, hoặc loss ban đầu khác ln V khi W = 0 | Thiếu dấu trừ, dùng log10, hoặc lấy log của logit thay vì của softmax | In loss trước bước đầu; phải bằng ln V (ln 7 = 1,9459; ln 60 = 4,0943) |
| Softmax ra `nan` khi logit lớn | `exp` tràn số với logit cỡ vài trăm | Trừ `z.max()` trước khi lấy exp (p không đổi, Bài 3); trong PyTorch dùng `F.cross_entropy` |
| Tên sinh ra luôn giống hệt nhau | Dùng `argmax` (greedy) thay vì lấy mẫu, hoặc T quá nhỏ | Bốc theo xác suất: `torch.multinomial` / `rng.choice(V, p=...)`; T quanh 1 (Bài 4, Bài 10) |
| Vòng lặp sinh chạy mãi hoặc tên bị thiếu chữ đầu | Không bắt đầu từ chỉ số 0, hoặc không dừng khi bốc ra `.` | Bắt đầu `ix = 0`; `if ix == 0: break` trước khi ghi ký tự |
| `RuntimeError: mat1 and mat2 shapes cannot be multiplied (96x10 and 30x200)` | Quên nối embedding, đưa `emb` shape (32, 3, 10) thẳng vào W1 | `emb.view(-1, block * d)` trước khi nhân W1; đầu vào W1 có block\_size × d hàng (Bài 8) |
| Đếm tham số sai so với `numel()` | Quên bias, hoặc cho W1 có d hàng thay vì block\_size × d | Dùng công thức Bài 8; kiểm bằng `sum(p.numel() for p in params)` |
| Val thấp gần bằng train, nhưng tên mới sinh ra kém | Chia train/val theo mẫu, ngữ cảnh của cùng một tên rơi vào cả hai tập | Xáo và chia danh sách tên trước, rồi mới tạo mẫu (Bài 9) |
| Số test báo cáo đẹp, dùng thật kém hơn | Dùng test để chọn k, d, learning rate | Chọn mọi siêu tham số bằng val; mở test đúng một lần cuối |
| Mười tên sinh ra giống hệt nhau, hoặc mỗi lần chạy lại chương trình ra danh sách khác | Tạo `torch.Generator().manual_seed(...)` bên trong vòng lặp, nên tên nào cũng bắt đầu từ cùng một dãy số; hoặc quên truyền `generator=g` | Tạo `g` một lần trước vòng lặp, truyền `generator=g` mỗi lần gọi `torch.multinomial` |
| Loss giảm vài bước đầu rồi nhảy loạn hoặc tăng dần | Quên `W.grad = None` (hoặc `p.grad = None`), gradient cộng dồn qua các bước | Xoá gradient trước mỗi `loss.backward()`; thử overfit 18 mẫu của 5 tên trước (Bài giảng 2, mục 7) |
| Loss kẹt trên 3,12 với V = 60, train bao lâu cũng không xuống | Đã softmax rồi mới đưa vào `F.cross_entropy` (softmax hai lần); xác suất cao nhất còn lại chỉ là e / (e + 59) ≈ 0,044 | Truyền logits thô vào `F.cross_entropy` |
| `RuntimeError` (hoặc IndexError khi tra C\[X\]) báo sai kiểu (Float/Long) khi nhân one-hot hoặc tra `C[X]` | `F.one_hot` trả số nguyên; hoặc X, Y bị tạo thành float | Thêm `.float()` sau `F.one_hot`; giữ X, Y ở int64 (`.long()`) |
| Mô hình coi "hòa" và "hoà" là hai tên khác nhau | Cả hai đều là NFC hợp lệ, chỉ khác chỗ đặt dấu (trên o hay trên a); NFC không gộp được | Chọn một kiểu đặt dấu cho cả tập và thay thế trước khi dựng từ vựng |

## Câu hỏi tự kiểm tra

Mười hai câu, từ dễ đến khó. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Mọi con số đã kiểm lại bằng Python và NumPy. Log là log tự nhiên; Câu 1–6 dùng bảng 5 tên an, anh, hà, lan, nam và chỉ số .=0, a=1, h=2, l=3, m=4, n=5, à=6 của Bài giảng 1.

### Câu 1. Tên "minh" cho bao nhiêu cặp bigram? Vì sao phải thêm ký tự `.` ở hai đầu?

**Đáp án mẫu.** Thêm `.` thì "minh" thành `. m i n h .`, cho 5 cặp: (.,m), (m,i), (i,n), (n,h), (h,.). Quy tắc chung: tên dài L ký tự cho L + 1 cặp. Cặp (.,m) dạy mô hình tên hay mở đầu bằng chữ gì. Cặp (h,.) dạy khi nào dừng. Thiếu `.` thì lúc sinh tên mô hình không bao giờ biết lúc nào kết thúc.

### Câu 2. Thêm tên "na" vào 5 tên. Hàng n và hàng a của bảng đếm đổi thế nào? P(a | n) và P(n | a) mới bằng bao nhiêu?

**Đáp án mẫu.** "na" thêm 3 cặp: (.,n), (n,a), (a,.). Hàng n từ (. 2, a 1, h 1) thành (. 2, a 2, h 1), tổng 5, nên P(a | n) = 2/5 = 0,4 (trước là 0,25). Hàng a từ (m 1, n 3) thành (. 1, m 1, n 3), tổng 5, nên P(n | a) = 3/5 = 0,6 (trước là 0,75). Một tên mới làm đổi cả những xác suất không liên quan trực tiếp, vì mỗi hàng phải cộng lại bằng 1.

### Câu 3. Bạn viết `P = N / N.sum(dim=1)` (quên `keepdim=True`). Hàng a của P thành gì? Làm sao phát hiện?

**Đáp án mẫu.** Tổng hàng là vector (5, 4, 2, 1, 1, 4, 1) shape (7,). Broadcasting coi nó là (1, 7), nên ô (i, j) bị chia cho tổng của hàng j, không phải hàng i. Hàng a = (0, 0, 0, 0, 1/1, 3/4, 0) = (0, 0, 0, 0, 1, 0,75, 0). Tổng hàng là 1,75, không phải 1. Code không báo lỗi; chỉ phát hiện được khi in `P.sum(dim=1)` và thấy số khác 1.

### Câu 4. Lấy mẫu từ bảng 5 tên với dãy số ngẫu nhiên u = 0,85; 0,60; 0,50; 0,30. Ra tên gì, xác suất bao nhiêu? Greedy ra tên gì?

**Đáp án mẫu.** Hàng .: n ∈ \[0,8; 1), u = 0,85 → n. Hàng n: . ∈ \[0; 0,5), a ∈ \[0,5; 0,75), h ∈ \[0,75; 1), u = 0,60 → a. Hàng a: n ∈ \[0,25; 1), u = 0,50 → n. Hàng n lần nữa, u = 0,30 → `.`, dừng. Tên là "nan", xác suất 0,2 × 0,25 × 0,75 × 0,5 = 0,01875. Greedy luôn chọn ô lớn nhất: . → a (0,4), a → n (0,75), n → . (0,5), nên lần nào cũng ra "an".

### Câu 5. Tính NLL cả tên, NLL trung bình mỗi cặp và perplexity của tên "lan". So với mốc đoán mù.

**Đáp án mẫu.** Bốn cặp: P(l | .) = 0,2; P(a | l) = 1; P(n | a) = 0,75; P(. | n) = 0,5. NLL cả tên = −(ln 0,2 + ln 1 + ln 0,75 + ln 0,5) = 1,6094 + 0 + 0,2877 + 0,6931 = 2,5903. Trung bình = 2,5903 / 4 = 0,6476, perplexity = e^0,6476 ≈ 1,91 lựa chọn mỗi bước. Mốc đoán mù là ln 7 = 1,9459 (perplexity đúng bằng 7). Mô hình tốt hơn hẳn mốc, nhưng nhớ đây là tên nằm trong tập train.

### Câu 6. Chấm tên "han" với k = 0,1 thay vì k = 1. P(a | h), NLL của "han" và NLL trung bình trên 5 tên thay đổi ra sao?

**Đáp án mẫu.** Hàng h đếm (1, 0, 0, 0, 0, 0, 1), cộng 0,1 mỗi ô thì tổng là 2 + 7 × 0,1 = 2,7. P(a | h) = 0,1 / 2,7 = 0,0370 (với k = 1 là 1/9 = 0,1111). NLL cả tên "han" là 6,1628, trung bình 1,5407 mỗi cặp; với k = 1 là 6,2999 và 1,5750. Trên chính 5 tên, NLL trung bình là 0,9584 với k = 0,1, so với 1,4479 với k = 1 và 0,8031 với k = 0. Cả hai k đều làm "han" hữu hạn; k nhỏ lấy ít xác suất của cặp đã thấy hơn.

### Câu 7. Mạng ra logit z = \[2, 0, −1\] cho 3 ký tự. Tính softmax, loss khi nhãn đúng là y = 0 và y = 2, và gradient theo z khi y = 0.

**Đáp án mẫu.** exp: e² = 7,3891; e⁰ = 1; e⁻¹ = 0,3679; tổng 8,7569. p = \[0,8438; 0,1142; 0,0420\]. Loss với y = 0 là −ln 0,8438 = 0,1698; với y = 2 là −ln 0,0420 = 3,1698, nặng gấp khoảng 19 lần vì mô hình tự tin sai. Gradient = p − one-hot(0) = \[−0,1562; 0,1142; 0,0420\]: đẩy logit đúng lên, hai logit sai xuống. Cộng 10 vào cả ba logit thì p không đổi.

### Câu 8. Vì sao không đưa thẳng chỉ số 5 của chữ n vào mạng? Nhân one-hot của ký tự 2 với C = \[\[0, 0\], \[1, −1\], \[0,5; 2\]\] ra gì?

**Đáp án mẫu.** Số 5 khiến mạng hiểu "n lớn gấp 5 lần a", một quan hệ vô nghĩa; one-hot đặt mọi ký tự ngang hàng. One-hot của 2 là \[0, 0, 1\], nhân với C ra \[0,5; 2\], đúng hàng C\[2\]. Vậy tra embedding `C[ix]` và one-hot × C cho cùng kết quả, nhưng tra nhanh hơn vì không nhân với các số 0. Khác biệt thật của embedding là C chỉ có d = 10 cột thay vì 60, và được học nên à, á, ạ có thể nằm gần nhau.

### Câu 9. Với cửa sổ 3 ký tự, tên "lan" cho những mẫu (x, y) nào? Cả 5 tên cho bao nhiêu mẫu?

**Đáp án mẫu.** Bốn mẫu: (. . .) → l, (. . l) → a, (. l a) → n, (l a n) → `.`. Mỗi tên dài L ký tự cho L + 1 mẫu, bất kể cửa sổ rộng bao nhiêu. Cả 5 tên cho 3 + 4 + 3 + 4 + 4 = 18 mẫu, đúng bằng số cặp bigram. Cửa sổ rộng hơn không tạo thêm mẫu; nó cho mỗi mẫu nhiều thông tin hơn.

### Câu 10. Đếm tham số của MLP khi mở cửa sổ lên 4 ký tự (V = 60, d = 10, lớp ẩn 200). So với bảng đếm 4 ký tự và với MLP dùng one-hot làm đầu vào.

**Đáp án mẫu.** C: 60 × 10 = 600. W1, b1: 40 × 200 + 200 = 8.200. W2, b2: 200 × 60 + 60 = 12.060. Tổng 20.860, chỉ hơn bản 3 ký tự (18.860) đúng 2.000. Bảng đếm 4 ký tự cần 60⁴ × 60 = 777.600.000 ô, lớn gấp khoảng 37.000 lần. Nếu bỏ C và đưa one-hot vào thẳng, đầu vào dài 4 × 60 = 240 và riêng W1, b1 đã là 240 × 200 + 200 = 48.200 tham số.

### Câu 11. Bạn chạy 3 cấu hình: A train 0,95 / val 0,96; B train 0,78 / val 0,81; C train 0,55 / val 0,92. Chọn cấu hình nào, đọc từng cái ra sao, và khi nào được xem test?

**Đáp án mẫu.** Chọn B vì val thấp nhất (0,81); khoảng cách train–val chỉ 0,03. A có train ≈ val (cách 0,01) nhưng cả hai cao: underfit, nên tăng cỡ mô hình. C có train thấp nhất nhưng val cách tới 0,37: mô hình đang thuộc lòng tên trong tập train (overfit). Chọn bằng val, không bằng train và không bằng loss minibatch. Test chỉ chạy một lần với B sau khi đã chốt; xem test sớm hơn thì nó thành val thứ hai và con số báo cáo sẽ lạc quan.

### Câu 12. GPT-2 có từ vựng 50.257 token. Loss đoán mù của nó là bao nhiêu? Một LLM đạt loss 3,3 có perplexity bao nhiêu, và so với MLP của bạn thế nào?

**Đáp án mẫu.** Đoán mù là ln 50.257 = 10,8249, cùng cách tính với ln 60 = 4,0943 của tuần này. Loss 3,3 cho perplexity e^3,3 ≈ 27,1: mô hình phân vân giữa khoảng 27 token mỗi bước thay vì 50.257. MLP của bạn với val 0,811 có perplexity e^0,811 ≈ 2,25; bigram với 1,5703 là khoảng 4,81. Hai con số không so trực tiếp được vì một token BPE chứa nhiều ký tự và bài toán khó hơn nhiều. Nhưng khung là một: P(token kế | quá khứ), softmax, cross-entropy, lấy mẫu từng bước.

### Nguồn đọc thêm

- [Karpathy, The spelled-out intro to language modeling: building makemore](https://www.youtube.com/watch?v=PaCmpygFfXo): makemore Part 1, bigram bằng bảng đếm rồi bằng mạng nơ-ron (Bài giảng 1 và Bài giảng 2 mục 1–5, Câu 1–7).
- [Karpathy, Building makemore Part 2: MLP](https://www.youtube.com/watch?v=TCH_1BHY58I): MLP Bengio trên ký tự, embedding, minibatch, chia train/val/test (Bài giảng 2 mục 6–7, Câu 8–11).
- [karpathy/makemore trên GitHub](https://github.com/karpathy/makemore): một file Python cài đặt bigram, MLP, RNN, LSTM, GRU và Transformer trên cùng bài toán sinh tên; đọc phần MLP và Bigram để đối chiếu code lab.
- [Bengio, Ducharme, Vincent và Jauvin, A Neural Probabilistic Language Model](https://www.jmlr.org/papers/v3/bengio03a.html): bài báo gốc, JMLR tập 3 (2003), tr. 1137–1155; đọc mục 1 và hình kiến trúc để thấy ý tưởng embedding nối rồi qua lớp ẩn.
- [d2l.ai, 9.3 Language Models](https://d2l.ai/chapter_recurrent-neural-networks/language-model.html): n-gram, Laplace smoothing (9.3.1.3) và perplexity (9.3.2), viết theo hướng giáo trình (Câu 5, 6, 12).
