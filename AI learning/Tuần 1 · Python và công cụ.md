# Tuần 1 — Python và công cụ

## Tổng quan tuần 1

Tuần này dựng nền móng cho cả 20 tuần. Mọi model sau này — từ hồi quy tuyến tính ở tuần 3 đến Transformer tự viết — đều là code Python thao tác trên mảng số. Nếu Python và NumPy chưa chắc tay, mỗi tuần sau sẽ mất gấp đôi thời gian chỉ để gỡ lỗi cú pháp.

### Mục tiêu đo được

Cuối tuần, bạn tự làm được (không mở lời giải):

1. Mở terminal, dùng `pwd`, `ls`, `cd`, `mkdir` để đi lại trong thư mục; tạo dự án bằng `uv init`, thêm thư viện bằng `uv add`, chạy script bằng `uv run`.
2. Viết chương trình đọc một bài báo tiếng Việt (UTF-8), đếm tần suất từ, in 20 từ nhiều nhất — dưới 40 dòng code, có hàm và type hint.
3. Viết class `Vocab` ánh xạ từ ↔ số nguyên, lưu/đọc JSON, từ chưa gặp trả về `<unk>`; vượt qua file kiểm tra `test_vocab.py`.
4. Chuẩn hoá ma trận 10.000×100 theo cột **không dùng vòng for**, chứng minh kết quả khớp với bản vòng for và nhanh hơn ít nhất 30 lần.
5. Nói được shape kết quả của `(100,3) + (3,)`, `(100,3) + (100,)`, `sum(axis=0)` và `sum(axis=1)` trên `(100,3)` mà không chạy code.
6. Có repo Git `ai-roadmap` với thư mục `week01/` và ít nhất 3 commit có thông điệp rõ ràng.

### Kiến thức cần có

Đây là tuần đầu tiên nên không cần tuần trước. Bạn chỉ cần:

- Biết dùng máy tính cơ bản: cài phần mềm, tìm file, gõ phím.
- Toán cấp 2: trung bình cộng, căn bậc hai, luỹ thừa. Độ lệch chuẩn sẽ được giải thích lại trong bài giảng 2.
- Chưa từng dùng terminal cũng không sao — phần lab giải thích từng lệnh.

### Bản đồ khái niệm

| Khái niệm tuần này | Dùng lại ở đâu sau này |
| --- | --- |
| list, dict, comprehension | Xử lý dữ liệu, gom batch, đọc config ở mọi tuần |
| `Counter`, đếm tần suất | Tokenizer BPE (đếm cặp ký tự hay gặp nhất), thống kê dataset |
| Unicode NFC, UTF-8 | Tokenizer làm việc trên byte UTF-8; tiếng Việt dễ lỗi dấu |
| Hàm có type hint, dataclass | Viết `TrainConfig`, module model PyTorch |
| Class `Vocab` (từ ↔ id) | Bước đầu của mọi LLM: văn bản → id → embedding |
| JSON | File `config.json`, `tokenizer.json` của model trên Hugging Face |
| try/except | Vòng lặp huấn luyện dài cần bắt lỗi file, lỗi dữ liệu |
| ndarray, shape, dtype | Tensor PyTorch có cùng khái niệm; float32/bfloat16 khi train |
| Broadcasting | Cộng bias, attention mask, LayerNorm |
| `axis`, `keepdims` | Softmax theo chiều cuối, mean/var trong LayerNorm |
| Vector hoá (không vòng for) | Toàn bộ deep learning; GPU chỉ nhanh khi code được vector hoá |
| Git commit | Lưu lại mọi lab, quay về phiên bản cũ khi thí nghiệm hỏng |

### Lịch 4 buổi

| Buổi | Nội dung | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- |
| 1 | Số, chuỗi, list, if/for, hàm, dict/set; cài uv, VS Code, Git, môi trường ảo | [Python Tutorial](https://docs.python.org/3/tutorial/) mục 3–5; Bài giảng 1 (mục 1–6); Lab bước 0–4 | `word_freq.py` in 20 từ nhiều nhất | 3 giờ: 1 giờ đọc, 1 giờ cài đặt, 1 giờ code |
| 2 | Module, đọc/ghi file, ngoại lệ, class, dataclass, JSON | Python Tutorial mục 6–9; Bài giảng 1 (mục 7–10); Lab bước 5 | `vocab.py` qua `test_vocab.py` | 3 giờ: 1,5 giờ đọc, 1,5 giờ code |
| 3 | NumPy: tạo mảng, reshape, cắt lát, broadcasting, sum theo trục | [NumPy: the absolute basics for beginners](https://numpy.org/doc/stable/user/absolute_beginners.html); Bài giảng 2; Lab bước 6 | `normalize.py` + số đo thời gian | 3 giờ: 1,5 giờ đọc, 1,5 giờ code |
| 4 | Git cơ bản; kết nối VS Code Remote-SSH Mac → PC; tự kiểm tra | [Pro Git chương 2](https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository); Lab bước 7–8; Bài tập; Câu hỏi tự kiểm tra | Repo `ai-roadmap` có `week01/` + README | 3 giờ: 1 giờ Git, 1 giờ bài tập, 1 giờ tự kiểm tra |

Máy dùng tuần này: cả **MacBook Air M3** và **PC Ubuntu** đều được. Không cần GPU. Khuyên làm buổi 1–3 trên máy nào tiện, buổi 4 nối Mac sang PC để quen quy trình các tuần GPU sau.

## Bài giảng 1 — Python cốt lõi cho AI

Bài này không thay Python Tutorial mà chọn ra những gì code AI dùng nhiều nhất. Đọc song song: mục 1–6 ứng với Tutorial mục 3–5 (buổi 1), mục 7–10 ứng với Tutorial mục 6–9 (buổi 2). Mọi đoạn code đã chạy thử với Python 3.13; kết quả ghi trong chú thích `# ->` hoặc ngay dưới.

Cả tuần xoay quanh một đường ống nhỏ, cũng chính là bước đầu của mọi LLM:

```mermaid
flowchart LR
    A[File bài báo UTF-8] --> B[Chuẩn hoá NFC, viết thường]
    B --> C[Tách từ: list str]
    C --> D[Đếm: dict / Counter]
    D --> E[Top 20 từ]
    C --> F[Vocab: từ sang id]
    F --> G[list int, sau này là mảng NumPy / tensor]
```

### 1. Chạy Python: script và REPL

**Vì sao cần.** Bạn sẽ chạy code theo hai cách: thử nhanh từng dòng và chạy cả file. Hiểu khác biệt giúp đọc đúng thông báo lỗi.

**Trực giác.** REPL giống máy tính bỏ túi: gõ một dòng, thấy kết quả ngay. Script giống công thức nấu ăn: viết hết vào file `.py`, Python đọc từ trên xuống và làm từng bước.

```bash
uv run python            # mở REPL, dấu nhắc là >>>, thoát bằng exit()
uv run python hello.py   # chạy cả file hello.py
```

Python là ngôn ngữ *thông dịch*: trình thông dịch (interpreter) đọc và thực thi từng lệnh khi chạy. Điều này tiện nhưng chậm khi lặp hàng triệu lần — lý do NumPy tồn tại (bài giảng 2).

### 2. Số, chuỗi và f-string

**Vì sao cần.** Huấn luyện model là tính toán số và in log kiểu `step 1500 | loss 2.346`. Chia nguyên, chia lấy dư dùng để tính số batch, vị trí token.

**Trực giác.** `/` là chia thường (luôn ra số thực). `//` là chia rồi làm tròn **xuống** (về phía âm vô cùng). `%` là phần dư sao cho `a == (a // b) * b + a % b`.

**Ví dụ tính tay.**

- 7 / 2 = 3.5.
- 7 // 2: 3.5 làm tròn xuống = 3. Phần dư 7 % 2 = 7 − 3×2 = 1.
- −7 // 2: −3.5 làm tròn xuống = **−4** (không phải −3). Kiểm tra: −7 % 2 = −7 − (−4)×2 = 1.
- 1.000 mẫu, batch 32: số batch đầy = 1000 // 32 = 31; còn thừa 1000 % 32 = 8 mẫu.

```latex
a = \left\lfloor a / b \right\rfloor \cdot b + (a \bmod b)
```

```python
print(7 / 2, 7 // 2, 7 % 2, -7 // 2, 2 ** 10)   # -> 3.5 3 1 -4 1024
print(0.1 + 0.2 == 0.3)                          # -> False (sai số dấu phẩy động)
print(abs(0.1 + 0.2 - 0.3) < 1e-9)               # -> True: so sánh số thực bằng sai số

s = "Học máy"
print(len(s), s[0], s[-3:], s.upper())           # -> 7 H máy HỌC MÁY

loss, step = 2.345678, 1500
# f-string: {biến:định_dạng}; >6 = canh phải 6 ô, .3f = 3 chữ số thập phân, .1% = phần trăm
print(f"bước {step:>6} | loss = {loss:.3f} | {step/3000:.1%}")
# -> bước   1500 | loss = 2.346 | 50.0%
```

**Liên hệ LLM.** Số thực không chính xác tuyệt đối là chuyện hằng ngày khi train: model lớn dùng float 16 bit (bfloat16), chỉ chính xác khoảng 2–3 chữ số thập phân. Vì vậy không bao giờ so sánh số thực bằng `==`; dùng sai số hoặc `np.allclose`.

### 3. Unicode, UTF-8 và tiếng Việt

**Vì sao cần.** Cùng chữ “Việt” có thể lưu theo hai cách khác nhau. Nếu không chuẩn hoá, bộ đếm sẽ coi đó là hai từ khác nhau.

**Trực giác.** Mỗi ký tự có một mã số Unicode. Chữ “ệ” có thể là *một* ký tự dựng sẵn (dạng **NFC**), hoặc “e” + dấu mũ + dấu nặng ghép lại (dạng **NFD**). Mắt thường thấy giống hệt, nhưng máy thấy khác. Khi lưu xuống file, mã số được mã hoá thành byte theo **UTF-8**: ký tự ASCII tốn 1 byte, chữ có dấu tiếng Việt thường tốn 2–3 byte.

**Ví dụ tính tay.** “Việt” dạng NFC có 4 ký tự: V, i, ệ, t. Dạng NFD có 6: V, i, e, dấu nặng, dấu mũ, t. Số byte UTF-8 của bản NFC: V (1) + i (1) + ệ (3) + t (1) = 6 byte.

```python
import unicodedata
a = "Việt"                                    # gõ từ bàn phím thường ra NFC
b = unicodedata.normalize("NFD", a)           # dạng tổ hợp, hay gặp khi copy từ PDF/macOS
print(len(a), len(b), a == b)                 # -> 4 6 False
print(unicodedata.normalize("NFC", b) == a)   # -> True: chuẩn hoá xong là bằng nhau
print(list(a.encode("utf-8")))                # -> [86, 105, 225, 187, 135, 116]
```

**Liên hệ LLM.** Tokenizer của GPT và nhiều model khác chạy thuật toán BPE trên **byte UTF-8**. Chữ “ệ” tốn 3 byte nên tiếng Việt thường ra nhiều token hơn tiếng Anh cùng độ dài — tốn tiền API và tốn ngữ cảnh hơn. Bạn sẽ tự viết BPE ở các tuần sau.

### 4. List và cắt lát (slicing)

**Vì sao cần.** Một câu sau khi tách là list các token. Cắt lát dùng để lấy cửa sổ ngữ cảnh, bỏ token cuối, tạo cặp (đầu vào, đích).

**Trực giác.** Hình dung các vạch chỉ số nằm *giữa* các phần tử. `a[i:j]` lấy từ vạch i đến vạch j, nên có j − i phần tử và **không gồm** phần tử số j. Chỉ số âm đếm từ cuối: −1 là phần tử cuối.

**Ví dụ tính tay.** Với `tokens = ["tôi", "học", "AI", "mỗi", "ngày", "tại", "nhà"]` (chỉ số 0–6):

| Biểu thức | Cách tính | Kết quả |
| --- | --- | --- |
| `tokens[1:4]` | chỉ số 1, 2, 3 (4 − 1 = 3 phần tử) | `['học', 'AI', 'mỗi']` |
| `tokens[-2:]` | từ chỉ số 7 − 2 = 5 đến hết | `['tại', 'nhà']` |
| `tokens[::2]` | chỉ số 0, 2, 4, 6 | `['tôi', 'AI', 'ngày', 'nhà']` |
| `tokens[:-1]` | bỏ phần tử cuối | 6 phần tử đầu |

```python
tokens = ["tôi", "học", "AI", "mỗi", "ngày", "tại", "nhà"]
print(tokens[1:4])               # -> ['học', 'AI', 'mỗi']
print(tokens[-2:])               # -> ['tại', 'nhà']
print(tokens[::2])               # -> ['tôi', 'AI', 'ngày', 'nhà']
print(tokens[:3] + ["<eos>"])    # -> ['tôi', 'học', 'AI', '<eos>']

ids = [5, 9, 2]
ids.append(7)                    # thêm vào cuối, sửa trực tiếp list
print(ids, len(ids), sum(ids), max(ids))   # -> [5, 9, 2, 7] 4 23 9

# CẨN THẬN: gán list là gán *tham chiếu*, không phải sao chép
a = [1, 2, 3]; b = a; b.append(4)
print(a)                         # -> [1, 2, 3, 4]  (a cũng đổi!)
c = a.copy(); c.append(5)
print(a, c)                      # -> [1, 2, 3, 4] [1, 2, 3, 4, 5]
```

**Liên hệ LLM.** Khi train model dự đoán token tiếp theo, đầu vào là `ids[:-1]` và đích là `ids[1:]` — mỗi vị trí học đoán từ kế tiếp. Bạn sẽ gặp lại đúng dòng này khi viết GPT nhỏ.

### 5. if/for, enumerate, zip và comprehension

**Vì sao cần.** Code xử lý dữ liệu AI đầy những vòng lặp “với mỗi mẫu, làm gì đó”. `enumerate`, `zip` và comprehension viết các vòng đó ngắn và ít lỗi hơn.

**Trực giác.**

- `enumerate(x)` cho cặp (số thứ tự, phần tử) — như đánh số dòng.
- `zip(a, b)` ghép hai dãy theo cặp — như kéo khoá kéo, dừng khi dãy ngắn hết.
- Comprehension `[f(x) for x in xs if điều_kiện]` là vòng for + append viết trong một dòng.

**Ví dụ tính tay.** Dự đoán `[1, 0, 1, 1]`, nhãn đúng `[1, 1, 1, 0]`. `zip` ghép thành (1,1), (0,1), (1,1), (1,0). So sánh bằng nhau: đúng, sai, đúng, sai → 2 cặp đúng. Độ chính xác = 2/4 = 0.50.

```python
vocab = ["<unk>", "tôi", "học", "AI"]
for i, w in enumerate(vocab):
    print(i, w)                               # -> 0 <unk> / 1 tôi / 2 học / 3 AI

word2id = {w: i for i, w in enumerate(vocab)}  # dict comprehension
print(word2id)              # -> {'<unk>': 0, 'tôi': 1, 'học': 2, 'AI': 3}

sentence = ["tôi", "học", "Python"]
ids = [word2id.get(w, 0) for w in sentence]    # từ lạ -> 0 (<unk>)
print(ids)                                     # -> [1, 2, 0]

lengths = [len(w) for w in vocab if not w.startswith("<")]   # có điều kiện
print(lengths)                                 # -> [3, 3, 2]

preds, labels = [1, 0, 1, 1], [1, 1, 1, 0]
correct = sum(p == y for p, y in zip(preds, labels))   # True tính là 1
print(f"accuracy = {correct}/{len(labels)} = {correct/len(labels):.2f}")
# -> accuracy = 2/4 = 0.50
```

Lưu ý: Python dùng **thụt đầu dòng** (4 dấu cách) để biết dòng nào thuộc vòng for/if. Thụt sai là lỗi `IndentationError` hoặc tệ hơn: code chạy nhưng sai logic.

**Liên hệ LLM.** Dòng `word2id.get(w, 0)` chính là bước encode của tokenizer mức từ. `zip(preds, labels)` xuất hiện trong mọi hàm đánh giá (eval).

### 6. dict, set và đếm tần suất

**Vì sao cần.** Đếm là thao tác cơ bản nhất trong NLP: tần suất từ, kích thước từ vựng, cặp ký tự hay gặp trong BPE. dict tra cứu theo khoá gần như tức thì, không phụ thuộc số phần tử.

**Trực giác.** dict là cuốn từ điển: khoá (từ) → giá trị (số lần). set là túi chỉ giữ các phần tử *không trùng*, không có thứ tự. `Counter` là dict chuyên để đếm.

**Ví dụ tính tay.** Đếm `["mèo", "chó", "mèo", "gà", "mèo", "chó"]`, bắt đầu `freq = {}`:

| Bước | Từ | `freq.get(w, 0)` | freq sau bước |
| --- | --- | --- | --- |
| 1 | mèo | 0 | {mèo: 1} |
| 2 | chó | 0 | {mèo: 1, chó: 1} |
| 3 | mèo | 1 | {mèo: 2, chó: 1} |
| 4 | gà | 0 | {mèo: 2, chó: 1, gà: 1} |
| 5 | mèo | 2 | {mèo: 3, chó: 1, gà: 1} |
| 6 | chó | 1 | {mèo: 3, chó: 2, gà: 1} |

Số từ khác nhau = `len(set(words))` = 3.

```python
words = ["mèo", "chó", "mèo", "gà", "mèo", "chó"]

freq = {}                         # cách 1: tự đếm bằng dict
for w in words:
    freq[w] = freq.get(w, 0) + 1  # get(khoá, mặc_định) tránh KeyError
print(freq)                       # -> {'mèo': 3, 'chó': 2, 'gà': 1}

from collections import Counter   # cách 2: dùng Counter
c = Counter(words)
print(c.most_common(2))           # -> [('mèo', 3), ('chó', 2)]

print(sorted(set(words)), len(set(words)))      # -> ['chó', 'gà', 'mèo'] 3
print(sorted({"mèo", "gà"} & {"gà", "vịt"}))     # giao -> ['gà']
print(sorted({"mèo"} | {"vịt"}))                 # hợp  -> ['mèo', 'vịt']
```

set không có thứ tự cố định giữa các lần chạy, nên luôn `sorted()` trước khi in hoặc so sánh. dict thì giữ đúng thứ tự thêm vào (từ Python 3.7).

**Liên hệ LLM.** Thuật toán BPE (dùng trong tokenizer GPT, Llama) lặp lại: đếm mọi cặp token liền kề bằng dict, gộp cặp nhiều nhất. Bảng tra `word2id` của tokenizer cũng là một dict với khoảng 100.000–260.000 khoá ở các model hiện nay.

### 7. Hàm và type hint

**Vì sao cần.** Hàm gom một việc thành khối có tên, dùng lại được, kiểm tra riêng được. Type hint ghi rõ hàm nhận gì, trả gì — VS Code dựa vào đó để gợi ý và báo lỗi sớm.

**Trực giác.** Hàm là máy xay: đưa nguyên liệu (tham số) vào, nhận sản phẩm (`return`) ra. Type hint là nhãn dán trên máy: “nhận `dict[str, int]`, trả `list[tuple[str, int]]`”. Python **không** kiểm tra nhãn khi chạy; nhãn dành cho người đọc và công cụ.

**Ví dụ tính tay.** `top_k({"mèo": 3, "chó": 2, "gà": 1, "vịt": 2}, k=3)`: sắp xếp theo số lần giảm dần → mèo 3, chó 2, vịt 2, gà 1. `sorted` giữ nguyên thứ tự cũ khi bằng nhau (chó đứng trước vịt). Lấy 3 cặp đầu.

```python
def top_k(freq: dict[str, int], k: int = 3) -> list[tuple[str, int]]:
    """Trả về k cặp (từ, số lần) xuất hiện nhiều nhất."""
    # key=lambda kv: kv[1]  -> sắp xếp theo phần tử thứ 2 của cặp (số lần)
    items = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
    return items[:k]

f = {"mèo": 3, "chó": 2, "gà": 1, "vịt": 2}
print(top_k(f))         # -> [('mèo', 3), ('chó', 2), ('vịt', 2)]
print(top_k(f, k=1))    # -> [('mèo', 3)]   (tham số có tên, rõ nghĩa)
```

Bẫy kinh điển: **giá trị mặc định là list**. List mặc định được tạo *một lần* khi định nghĩa hàm và dùng chung cho mọi lần gọi.

```python
def add_token(tok, seq=[]):          # SAI
    seq.append(tok)
    return seq
print(add_token("a"), add_token("b"))  # lần 2 trả ['a', 'b'] chứ không phải ['b']

def add_token_ok(tok, seq=None):     # ĐÚNG: dùng None rồi tạo mới
    if seq is None:
        seq = []
    seq.append(tok)
    return seq
```

**Liên hệ LLM.** Code model PyTorch và thư viện Hugging Face dùng type hint dày đặc. Đọc chữ ký `def forward(self, x: Tensor) -> Tensor` là biết ngay hàm làm gì với dữ liệu.

### 8. Module, đọc/ghi file UTF-8 và JSON

**Vì sao cần.** Dữ liệu nằm trong file; config và từ vựng của model được lưu bằng JSON. Đọc sai encoding là lỗi số một với dữ liệu tiếng Việt.

**Trực giác.**

- **Module** là một file `.py`. `import json` mượn code có sẵn; `from vocab import Vocab` mượn class từ file `vocab.py` của bạn. Khối `if __name__ == "__main__":` chỉ chạy khi file được chạy trực tiếp, không chạy khi bị import.
- **`with open(...)`** mở file và tự đóng khi ra khỏi khối, kể cả khi có lỗi.
- **JSON** là văn bản biểu diễn dict/list/số/chuỗi. Khoá JSON luôn là chuỗi.

**Ví dụ tính tay.** `json.dumps({1: "a"})` ra `'{"1": "a"}'`. Đọc lại ra `{'1': 'a'}`: khoá số 1 đã thành chuỗi `"1"`. Nếu lưu `id2word` dạng dict, đọc lại tra `id2word[1]` sẽ lỗi `KeyError`. Cách an toàn: lưu `id2word` dạng **list**.

```python
from pathlib import Path
import json

p = Path("demo.txt")
p.write_text("Hà Nội mùa thu\nSài Gòn mưa chiều\n", encoding="utf-8")

with open(p, encoding="utf-8") as f:        # LUÔN ghi rõ encoding="utf-8"
    for i, line in enumerate(f, start=1):   # duyệt từng dòng, không đọc hết vào RAM
        print(i, line.rstrip("\n"))
# -> 1 Hà Nội mùa thu
# -> 2 Sài Gòn mưa chiều

cfg = {"model": "tí hon", "lr": 3e-4, "layers": [64, 64]}
text = json.dumps(cfg, ensure_ascii=False, indent=2)   # giữ nguyên dấu tiếng Việt
Path("cfg.json").write_text(text, encoding="utf-8")
loaded = json.loads(Path("cfg.json").read_text(encoding="utf-8"))
print(loaded == cfg)                                   # -> True

print(json.dumps({"từ": 1}))                       # -> {"t\u1eeb": 1}  (khó đọc)
print(json.dumps({"từ": 1}, ensure_ascii=False))   # -> {"từ": 1}
print(json.loads(json.dumps({1: "a"})))             # -> {'1': 'a'}  khoá thành chuỗi!
```

**Liên hệ LLM.** Mỗi model trên Hugging Face đi kèm `config.json` (số lớp, kích thước ẩn…) và `tokenizer.json` (bảng từ vựng). Dữ liệu fine-tune thường là JSONL: mỗi dòng một đối tượng JSON — đọc bằng đúng vòng `for line in f` ở trên.

### 9. Ngoại lệ: try/except/raise

**Vì sao cần.** Một lần train chạy hàng giờ. Một file hỏng giữa chừng không nên làm sập cả tiến trình; ngược lại, tham số sai phải báo lỗi ngay từ đầu.

**Trực giác.** `try` là “thử làm”, `except LoạiLỗi` là “nếu gặp đúng loại lỗi này thì xử lý thế này”. `raise` là chủ động báo lỗi khi dữ liệu vô lý. Chỉ bắt loại lỗi bạn biết cách xử lý; đừng viết `except:` trống vì nó nuốt cả lỗi do bạn gõ sai.

```python
def parse_lr(text: str) -> float:
    try:
        lr = float(text)                  # có thể ném ValueError
    except ValueError:
        print(f"'{text}' không phải số, dùng mặc định 1e-3")
        return 1e-3
    if lr <= 0:
        raise ValueError(f"learning rate phải > 0, nhận {lr}")
    return lr

print(parse_lr("3e-4"))      # -> 0.0003
print(parse_lr("abc"))       # -> in cảnh báo, rồi 0.001
try:
    parse_lr("-1")
except ValueError as e:
    print("Lỗi:", e)        # -> Lỗi: learning rate phải > 0, nhận -1.0

try:
    open("khong_ton_tai.txt", encoding="utf-8")
except FileNotFoundError as e:
    print(type(e).__name__)  # -> FileNotFoundError
```

Đọc thông báo lỗi (traceback) từ **dưới lên**: dòng cuối nói loại lỗi và lý do, các dòng trên nói lỗi xảy ra ở file nào, dòng mấy.

**Liên hệ LLM.** Các lab sau gặp nhiều lỗi thật: `torch.OutOfMemoryError` khi hết VRAM 8 GB trên RTX 5060, `RuntimeError` khi lệch shape. Biết đọc traceback tiết kiệm hàng giờ.

### 10. Class và dataclass

**Vì sao cần.** Khi dữ liệu và các hàm thao tác trên nó luôn đi cùng nhau, gói chúng vào một class. `Vocab` (bảng từ + encode/decode/save/load) là ví dụ điển hình. Mọi model PyTorch cũng là một class.

**Trực giác.** Class là bản thiết kế; mỗi đối tượng (instance) là một ngôi nhà xây theo bản đó, có đồ đạc riêng. `self` là “chính ngôi nhà này”. `__init__` chạy khi xây nhà. Các hàm tên `__xxx__` (như `__len__`) cho phép dùng cú pháp có sẵn như `len(obj)`.

**Ví dụ tính tay.** Gọi `add` lần lượt với "a", "b", "a", "c", "a": counts đi từ {a:1} → {a:1, b:1} → {a:2, b:1} → {a:2, b:1, c:1} → {a:3, b:1, c:1}. `len(c)` gọi `__len__` → 3 khoá.

```python
class WordCounter:
    """Bộ đếm từ đơn giản."""
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}     # thuộc tính riêng của mỗi đối tượng

    def add(self, word: str) -> None:
        self.counts[word] = self.counts.get(word, 0) + 1

    def __len__(self) -> int:
        return len(self.counts)

c = WordCounter()
for w in "a b a c a".split():
    c.add(w)
print(c.counts, len(c))    # -> {'a': 3, 'b': 1, 'c': 1} 3

from dataclasses import dataclass, asdict

@dataclass                 # tự sinh __init__, __repr__, __eq__ từ danh sách trường
class TrainConfig:
    lr: float = 3e-4
    batch_size: int = 32
    epochs: int = 3

cfg = TrainConfig(batch_size=64)
print(cfg)                 # -> TrainConfig(lr=0.0003, batch_size=64, epochs=3)
print(asdict(cfg))         # -> {'lr': 0.0003, 'batch_size': 64, 'epochs': 3}  (sẵn sàng ghi JSON)
```

Dùng `@dataclass` khi class chủ yếu chứa dữ liệu (config, một mẫu dữ liệu). Dùng class thường khi có logic riêng trong `__init__`, như `Vocab` phải đếm và xây bảng.

**Liên hệ LLM.** Mỗi model trong PyTorch là class kế thừa `nn.Module`, có `__init__` (khai báo lớp) và `forward` (tính toán). Config của nanoGPT hay Llama là một dataclass giống hệt `TrainConfig` ở trên.

### Hiểu lầm thường gặp

- **“`b = a` là sao chép list.”** Sai: `b` và `a` cùng trỏ một list. Muốn sao chép dùng `a.copy()` hoặc `list(a)`.
- **“Hai chuỗi tiếng Việt trông giống nhau thì bằng nhau.”** Sai nếu một bên là NFD. Luôn `unicodedata.normalize("NFC", text)` sau khi đọc file.
- **“Type hint khiến Python kiểm tra kiểu lúc chạy.”** Sai: `top_k("abc")` vẫn chạy tới khi gặp lỗi thật. Type hint chỉ giúp người đọc và công cụ như VS Code.
- **“`except:` bắt hết cho an toàn.”** Ngược lại: nó che cả lỗi gõ nhầm tên biến và Ctrl+C. Bắt đúng loại lỗi, ví dụ `except FileNotFoundError`.

## Bài giảng 2 — NumPy và vector hoá

NumPy là thư viện mảng số của Python. PyTorch, JAX, MLX đều chép gần nguyên cách đặt tên và quy tắc của nó: `shape`, `dtype`, `axis`, broadcasting. Học kỹ NumPy tuần này là học trước 80% cách dùng tensor. Đọc song song với [NumPy: the absolute basics for beginners](https://numpy.org/doc/stable/user/absolute_beginners.html). Code đã chạy với NumPy 2.5, luôn mở đầu bằng `import numpy as np`.

### 1. Vì sao NumPy nhanh hơn list

**Vì sao cần.** Một lớp Transformer nhỏ cũng nhân ma trận hàng triệu phép mỗi bước. Làm bằng vòng for Python sẽ chậm hàng trăm lần. Hiểu *vì sao* giúp bạn biết khi nào code sẽ chậm, kể cả trên GPU.

**Trực giác.** Có ba lý do, xếp theo mức độ quan trọng:

|  | list Python | `np.ndarray` |
| --- | --- | --- |
| Cách lưu | Mảng các *con trỏ*, mỗi con trỏ chỉ tới một object int/float nằm rải rác trong bộ nhớ | Một khối byte **liên tục**, mọi phần tử cùng kiểu, nằm sát nhau |
| Mỗi phần tử tốn | 8 byte con trỏ + object int \~28 byte | 8 byte (int64/float64) hoặc 4 byte (float32) |
| Ai chạy vòng lặp | Interpreter Python: mỗi phần tử phải kiểm tra kiểu, tra phép `+`, cấp phát object mới | Vòng lặp viết sẵn bằng C, biết trước kiểu, **không qua interpreter** |
| SIMD | Không | Có: một lệnh CPU xử lý nhiều số cùng lúc |

Hình dung list là tủ hồ sơ chỉ chứa *phiếu ghi địa chỉ*; muốn cộng số phải chạy đi từng kho lấy. ndarray là một cuộn giấy ghi số liền nhau; CPU đọc một mạch, lại đọc trước được đoạn sắp dùng (cache).

**SIMD** (Single Instruction, Multiple Data): thanh ghi AVX2 trên Ryzen 5 4600G rộng 256 bit, chứa 4 số float64 hoặc 8 số float32. Một lệnh cộng xử lý cả 4 (hoặc 8) cặp. Apple M3 có NEON 128 bit (2 float64 / 4 float32 mỗi lệnh).

**Ví dụ tính tay.** 1 triệu số nguyên:

- ndarray int64: 1.000.000 × 8 byte = 8 MB.
- list: 1.000.000 × (8 + 28) byte ≈ 36 MB, gấp 4,5 lần (số nhỏ từ −5 đến 256 được Python dùng chung, không đáng kể).
- Cộng 1 triệu cặp float32 bằng AVX2: 1.000.000 / 8 = 125.000 lệnh cộng thay vì 1.000.000.

```python
import sys, time
import numpy as np

n = 1_000_000
xs = list(range(n))
arr = np.arange(n, dtype=np.int64)
print(sys.getsizeof(xs[12345]), "byte cho một int Python")      # -> 28
print(arr.itemsize, "byte/phần tử;", arr.nbytes // 10**6, "MB")  # -> 8 byte/phần tử; 8 MB

t0 = time.perf_counter()
s1 = 0
for x in xs:                    # interpreter chạy 1 triệu vòng
    s1 += x * x
t1 = time.perf_counter()
s2 = int((arr * arr).sum())     # một lệnh NumPy, vòng lặp nằm trong C
t2 = time.perf_counter()
print(s1 == s2)                 # -> True
print(f"vòng for: {(t1-t0)*1000:.1f} ms | numpy: {(t2-t1)*1000:.1f} ms")
```

Trên sandbox kiểm thử: vòng for \~130–160 ms, NumPy \~4 ms, nhanh hơn 30–40 lần. Trên Ryzen 4600G hoặc M3, con số tuyệt đối sẽ khác, nhưng tỉ lệ hàng chục lần là ổn định (ước tính, hãy tự đo).

**Liên hệ LLM.** GPU đẩy ý tưởng này lên cực đại: RTX 5060 có 3.840 lõi CUDA cùng chạy một lệnh trên dữ liệu khác nhau. Nhưng chỉ khi code được viết dạng “một phép trên cả mảng”. Vòng for Python gọi từng phần tử trên GPU còn chậm hơn CPU.

### 2. ndarray: shape, ndim, dtype và cách tạo mảng

**Vì sao cần.** 90% lỗi khi viết model là lỗi shape hoặc dtype. Thói quen sống còn: **in `x.shape` trước khi làm gì tiếp**.

**Trực giác.** `shape` là bộ kích thước theo từng chiều. Vector 5 số có shape `(5,)`. Bảng 3 hàng 4 cột có shape `(3, 4)`. Một batch 8 câu, mỗi câu 128 token, mỗi token vector 512 số có shape `(8, 128, 512)`. `ndim` là số chiều, `size` là tích các kích thước, `dtype` là kiểu chung của mọi phần tử.

**Ví dụ tính tay.** Mảng `(8, 128, 512)` float32: size = 8 × 128 × 512 = 524.288 phần tử; nbytes = 524.288 × 4 = 2.097.152 byte = 2 MiB. Cùng mảng ở float64 tốn 4 MiB.

```python
import numpy as np
rng = np.random.default_rng(0)            # bộ sinh số ngẫu nhiên có seed, kết quả lặp lại được

print(np.zeros((2, 3)))                   # 2 hàng 3 cột toàn 0.
print(np.ones(3, dtype=np.float32))       # -> [1. 1. 1.]
print(np.arange(0, 10, 3))                # -> [0 3 6 9]   (giống range)
print(np.linspace(0, 1, 5))               # -> [0.   0.25 0.5  0.75 1.  ]  (5 điểm đều, gồm 2 đầu)
print(rng.integers(0, 10, size=5))        # -> [8 6 5 2 3]
print(rng.normal(size=(2, 2)).round(3))   # phân phối chuẩn, -> [[ 0.105 -0.536] [ 0.362  1.304]]

A = np.arange(12, dtype=np.float64).reshape(3, 4)
print(A.shape, A.ndim, A.size, A.dtype)   # -> (3, 4) 2 12 float64
```

**Liên hệ LLM.** Đây là cách ước lượng bộ nhớ trước khi chạy. Model 1 tỉ tham số ở bfloat16 (2 byte) cần 2 GB chỉ để chứa trọng số — vừa trong VRAM 8 GB của RTX 5060, nhưng train thì cần thêm gradient và trạng thái optimizer.

### 3. Stride: mảng nhiều chiều nằm trong bộ nhớ thế nào

**Vì sao cần.** `reshape` và chuyển vị `.T` gần như không tốn thời gian, nhưng có lúc gây lỗi “not contiguous” trong PyTorch. Stride giải thích cả hai.

**Trực giác.** Bộ nhớ là một dãy byte thẳng hàng. Mảng 2 chiều chỉ là *cách đọc* dãy đó: hàng 0 trước, rồi hàng 1… (thứ tự C, row-major). `strides` cho biết cần nhảy bao nhiêu byte để sang phần tử kế tiếp theo từng chiều.

**Ví dụ tính tay.** `A` shape (3, 4), float64 (8 byte). Sang cột kế: nhảy 8 byte. Sang hàng kế: nhảy qua 4 phần tử = 32 byte. Vậy strides = (32, 8). Phần tử `A[1, 2]` nằm ở byte 1×32 + 2×8 = 48, tức phần tử thứ 48/8 = 6 của dãy → giá trị 6.0.

```latex
\text{offset}(i, j) = i \cdot s_0 + j \cdot s_1
```

```python
A = np.arange(12, dtype=np.float64).reshape(3, 4)
print(A.strides, A[1, 2])                # -> (32, 8) 6.0
B = A.T                                  # chuyển vị: chỉ đảo strides, KHÔNG chép dữ liệu
print(B.shape, B.strides, B.flags["C_CONTIGUOUS"])   # -> (4, 3) (8, 32) False
v = A.reshape(-1)                        # -1: "tự tính chiều này" -> (12,)
print(v.shape, np.shares_memory(v, A))   # -> (12,) True  (view, dùng chung bộ nhớ)
```

**Liên hệ LLM.** Trong multi-head attention, tensor `(batch, seq, d_model)` được reshape thành `(batch, seq, heads, d_head)` rồi đổi trục thành `(batch, heads, seq, d_head)`. Hai bước này chỉ đổi shape/stride. PyTorch đôi khi cần `.contiguous()` để chép lại cho liền mạch.

### 4. dtype: float32, float64, int và tràn số

**Vì sao cần.** dtype quyết định bộ nhớ, tốc độ và độ chính xác. Deep learning dùng float32 và 16 bit; NumPy mặc định float64.

**Trực giác.** dtype là kích thước ô chứa. Ô int8 chỉ chứa −128..127; nhét số lớn hơn thì nó “quay vòng” như đồng hồ công-tơ-mét, không báo lỗi.

**Ví dụ tính tay.** int8: 100 + 100 = 200 > 127. Quay vòng: 200 − 256 = −56. Tương tự 120 + 120 = 240 − 256 = −16.

```python
x = np.array([1, 2, 3])
print(x.dtype, (x / 2).dtype)            # -> int64 float64  (chia thường tự đổi sang float)
print(np.array([1.0, 2]).dtype)          # -> float64 (một số thực là cả mảng thành float)
y = np.array([100, 120], dtype=np.int8)
print(y + y)                             # -> [-56 -16]  tràn số âm thầm!
print(np.ones(3, dtype=np.float32).nbytes, np.ones(3).nbytes)   # -> 12 24
```

**Liên hệ LLM.** Lượng tử hoá (quantization) khi chạy LLM local trên M3 hoặc RTX 5060 lưu trọng số ở 4–8 bit để vừa bộ nhớ. Hiện tượng tràn và mất chính xác bạn thấy ở đây là lý do cần *scale* khi lượng tử hoá (học ở các tuần cuối).

### 5. Indexing: cắt lát, mặt nạ boolean, fancy indexing

**Vì sao cần.** Lấy một cột, lọc phần tử dương, tra bảng embedding theo id — đều là indexing, không cần vòng for.

**Trực giác.**

- `A[i, j]`: một phần tử. `A[i]` hoặc `A[i, :]`: cả hàng i. `A[:, j]`: cả cột j. Cắt lát theo từng chiều, phân cách bằng dấu phẩy.
- **Mặt nạ boolean** `x[x > 0]`: giữ các phần tử ứng với True.
- **Fancy indexing** `E[ids]`: lấy các hàng theo danh sách chỉ số, có thể lặp.
- Cắt lát thường trả **view** (chung bộ nhớ). Mặt nạ và fancy indexing trả **bản sao**.

**Ví dụ tính tay.** `A = [[0,1,2,3],[4,5,6,7],[8,9,10,11]]`. `A[:, 2]` lấy phần tử thứ 2 của mỗi hàng: \[2, 6, 10\]. `A[0:2, 1:3]` lấy hàng 0–1, cột 1–2: \[\[1, 2\], \[5, 6\]\]. Với `x = [3, −1, 4, −1, 5]`: mặt nạ `x > 0` = \[T, F, T, F, T\] → \[3, 4, 5\]; tổng phần âm = −1 + −1 = −2.

```python
A = np.arange(12).reshape(3, 4)
print(A[1, 2], A[:, 2], A[0:2, 1:3].tolist())   # -> 6 [ 2  6 10] [[1, 2], [5, 6]]

x = np.array([3, -1, 4, -1, 5])
print(x > 0, x[x > 0], x[x < 0].sum())  # -> [ True False  True False  True] [3 4 5] -2
print(np.where(x > 0, x, 0))            # -> [3 0 4 0 5]   đây chính là ReLU

E = np.arange(12).reshape(4, 3) * 10    # "bảng embedding": 4 từ, mỗi từ vector 3 chiều
ids = np.array([2, 0, 2])               # câu gồm từ số 2, 0, 2
print(E[ids])                           # -> [[60 70 80] [ 0 10 20] [60 70 80]]  shape (3, 3)

a = np.arange(5)
b = a[1:3]; b[0] = 99                   # b là VIEW -> sửa b là sửa a
print(a)                                # -> [ 0 99  2  3  4]
c = a[[1, 2]]; c[0] = -5                # fancy indexing -> BẢN SAO, a không đổi
print(a)                                # -> [ 0 99  2  3  4]
```

**Liên hệ LLM.** `E[ids]` chính là lớp embedding của mọi LLM: `Vocab` biến câu thành id (bài giảng 1), rồi model lấy hàng tương ứng trong ma trận `(vocab_size, d_model)`. Mặt nạ boolean xuất hiện ở causal mask, chặn token nhìn trộm tương lai.

### 6. Phép toán theo trục (axis)

**Vì sao cần.** “Trung bình mỗi cột”, “tổng mỗi hàng”, “softmax theo chiều cuối” — đều cần chỉ đúng `axis`. Sai axis thường **không báo lỗi**, chỉ cho kết quả sai.

**Trực giác.** `axis=k` nghĩa là “**ép dẹp chiều k**”: gộp mọi phần tử dọc theo chiều đó thành một, và chiều đó biến mất khỏi shape. Với ma trận (hàng, cột): `axis=0` ép theo chiều hàng → còn một giá trị cho mỗi **cột**; `axis=1` ép theo chiều cột → còn một giá trị cho mỗi **hàng**. `axis=-1` là chiều cuối. `keepdims=True` giữ chiều đó lại với kích thước 1.

**Ví dụ tính tay.** `M = [[1, 2, 3], [4, 5, 6]]`, shape (2, 3).

| Phép | Cách tính | Kết quả | Shape |
| --- | --- | --- | --- |
| `M.sum()` | 1+2+3+4+5+6 | 21 | `()` |
| `M.sum(axis=0)` | \[1+4, 2+5, 3+6\] | \[5, 7, 9\] | `(3,)` |
| `M.sum(axis=1)` | \[1+2+3, 4+5+6\] | \[6, 15\] | `(2,)` |
| `M.mean(axis=0)` | \[5/2, 7/2, 9/2\] | \[2.5, 3.5, 4.5\] | `(3,)` |
| `M.argmax(axis=1)` | vị trí max mỗi hàng | \[2, 2\] | `(2,)` |
| `M.sum(axis=1, keepdims=True)` | như trên, giữ chiều | \[\[6\], \[15\]\] | `(2, 1)` |

Quy tắc shape: trên mảng (100, 3), `sum(axis=0)` → (3,), `sum(axis=1)` → (100,).

```python
M = np.array([[1, 2, 3],
              [4, 5, 6]])
print(M.sum(), M.sum(axis=0), M.sum(axis=1))          # -> 21 [5 7 9] [ 6 15]
print(M.mean(axis=0), M.max(axis=1), M.argmax(axis=1)) # -> [2.5 3.5 4.5] [3 6] [2 2]
print(M.sum(axis=1, keepdims=True).shape)              # -> (2, 1)
X = np.ones((100, 3))
print(X.sum(axis=0).shape, X.sum(axis=1).shape)        # -> (3,) (100,)
```

**Liên hệ LLM.** Logits của LLM có shape `(batch, seq, vocab)`. Softmax lấy theo `axis=-1` (trên từ vựng); `argmax(axis=-1)` cho token được chọn khi giải mã tham lam. LayerNorm tính mean/var theo `axis=-1` với `keepdims=True`.

### 7. Broadcasting

**Vì sao cần.** Cộng một vector bias vào mọi hàng, trừ trung bình cột khỏi ma trận, áp mask lên mọi head — không cần chép dữ liệu ra nhiều bản, không cần vòng for.

**Trực giác.** Khi hai mảng khác shape, NumPy “kéo giãn” chiều có kích thước 1 cho khớp với mảng kia, như lấy một con dấu đóng lặp lại lên mọi hàng. Việc kéo giãn là ảo (stride 0), không tốn bộ nhớ.

**Quy tắc** (áp dụng y nguyên cho PyTorch):

1. Viết hai shape **canh phải**. Shape ngắn hơn được thêm số 1 vào bên trái.
2. So từng cặp chiều từ phải sang trái: hợp lệ nếu **bằng nhau** hoặc **một bên bằng 1**.
3. Shape kết quả lấy giá trị lớn hơn ở mỗi chiều. Có cặp không hợp lệ → `ValueError`.

**Ví dụ tính tay 1** — `(100, 3) + (3,)`:

|  | chiều 0 | chiều 1 |
| --- | --- | --- |
| X | 100 | 3 |
| b (đệm trái) | **1** | 3 |
| So sánh | 100 vs 1 → kéo | 3 = 3 ✓ |
| Kết quả | 100 | 3 |

→ shape (100, 3): b được cộng vào **mỗi hàng**.

**Ví dụ tính tay 2** — `(100, 3) + (100,)`:

|  | chiều 0 | chiều 1 |
| --- | --- | --- |
| X | 100 | 3 |
| v (đệm trái) | 1 | **100** |
| So sánh | 100 vs 1 ✓ | 3 vs 100 ✗ |

→ **lỗi**. Muốn cộng v\[i\] vào cả hàng i, đổi v thành cột `(100, 1)` bằng `v[:, None]` hoặc `v.reshape(100, 1)`.

**Ví dụ tính tay 3** — `(2, 1) + (1, 3)` → (2, 3), cả hai cùng kéo:

| + | 0 | 1 | 2 |
| --- | --- | --- | --- |
| **100** | 100 | 101 | 102 |
| **200** | 200 | 201 | 202 |

```python
A = np.array([[1, 2, 3],
              [4, 5, 6]])           # (2, 3)
b = np.array([10, 20, 30])          # (3,)   -> cộng vào mỗi hàng
print(A + b)                        # -> [[11 22 33] [14 25 36]]
col = np.array([[100], [200]])      # (2, 1) -> cộng vào mỗi cột
print(A + col)                      # -> [[101 102 103] [204 205 206]]
print(col + np.array([[0, 1, 2]]))  # (2,1)+(1,3) -> [[100 101 102] [200 201 202]]

X = np.zeros((100, 3))
print((X + np.ones(3)).shape)       # -> (100, 3)
try:
    X + np.ones(100)
except ValueError as e:
    print("ValueError:", e)  # -> operands could not be broadcast together with shapes (100,3) (100,)
print((X + np.ones(100)[:, None]).shape)   # -> (100, 3)  None = thêm trục kích thước 1
```

**Liên hệ LLM.** Lớp tuyến tính `x @ W + b` có `x @ W` shape `(batch, seq, d)` và `b` shape `(d,)` — broadcasting y như ví dụ 1. Attention mask `(seq, seq)` được broadcast lên scores `(batch, heads, seq, seq)`.

### 8. Ghép lại: chuẩn hoá theo cột và softmax theo hàng

**Vì sao cần.** Các cột dữ liệu có thang đo khác nhau (tuổi 20–60, lương hàng triệu) làm gradient descent học khó. Chuẩn hoá đưa mọi cột về trung bình 0, độ lệch chuẩn 1. Đây là lab buổi 3.

**Trực giác.** Trung bình μ là “điểm giữa” của cột. Độ lệch chuẩn σ là khoảng cách điển hình từ một giá trị tới điểm giữa. Trừ μ để dời tâm về 0, chia σ để đổi đơn vị thành “bao nhiêu lần σ”.

```latex
\mu_j = \frac{1}{n}\sum_{i=1}^{n} X_{ij}, \qquad \sigma_j = \sqrt{\frac{1}{n}\sum_{i=1}^{n} (X_{ij} - \mu_j)^2}, \qquad Z_{ij} = \frac{X_{ij} - \mu_j}{\sigma_j}
```

**Ví dụ tính tay.** X = \[\[1, 10\], \[2, 20\], \[3, 60\]\], shape (3, 2).

- Cột 0: μ = (1+2+3)/3 = 2. Bình phương độ lệch: 1, 0, 1 → trung bình 2/3 → σ = √0,667 ≈ 0,8165. Z = \[−1/0,8165, 0, 1/0,8165\] ≈ \[−1,2247; 0; 1,2247\].
- Cột 1: μ = 90/3 = 30. Độ lệch: −20, −10, 30 → bình phương 400, 100, 900 → trung bình 466,67 → σ ≈ 21,6025. Z ≈ \[−0,9258; −0,4629; 1,3887\].
- `mu` shape (2,), X shape (3, 2) → `X - mu` broadcasting như ví dụ 1 mục 7.

```python
X = np.array([[1.0, 10.0],
              [2.0, 20.0],
              [3.0, 60.0]])
mu = X.mean(axis=0)          # (2,)  trung bình MỖI CỘT
sigma = X.std(axis=0)        # (2,)  np.std mặc định chia n (ddof=0)
Z = (X - mu) / sigma         # (3,2) với (2,) -> broadcasting
print(mu, sigma.round(4))    # -> [ 2. 30.] [ 0.8165 21.6025]
print(Z.round(4))            # -> [[-1.2247 -0.9258] [ 0. -0.4629] [ 1.2247  1.3887]]
print(np.allclose(Z.mean(axis=0), 0), Z.std(axis=0))   # -> True [1. 1.]
```

Softmax biến một hàng điểm số (logits) thành xác suất cộng lại bằng 1. Trừ đi max của hàng trước khi lấy mũ không đổi kết quả nhưng tránh tràn số (e mũ 1000 = vô cùng).

```latex
\mathrm{softmax}(z)_k = \frac{e^{z_k - \max_j z_j}}{\sum_{i} e^{z_i - \max_j z_j}}
```

Tính tay hàng \[2, 1, 0\]: e² = 7,389; e¹ = 2,718; e⁰ = 1; tổng = 11,107. Xác suất: 7,389/11,107 = 0,6652; 0,2447; 0,0900.

```python
def softmax(logits: np.ndarray) -> np.ndarray:
    z = logits - logits.max(axis=-1, keepdims=True)   # keepdims -> (n,1), broadcast được với (n,k)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)

logits = np.array([[2.0, 1.0, 0.0],
                   [1.0, 1.0, 1.0]])
p = softmax(logits)
print(p.round(4), p.sum(axis=-1))   # -> [[0.6652 0.2447 0.09  ] [0.3333 0.3333 0.3333]] [1. 1.]
print(softmax(np.array([1000.0, 1001.0])).round(4))   # -> [0.2689 0.7311]  không tràn số
```

Thiếu `keepdims=True`, `logits.max(axis=-1)` có shape (2,) và bị broadcast theo **cột** thay vì hàng: với ma trận vuông sẽ chạy không lỗi nhưng sai.

**Liên hệ LLM.** Chuẩn hoá theo cột là họ hàng của BatchNorm. LLM dùng LayerNorm/RMSNorm: cùng công thức nhưng theo `axis=-1` (mỗi token tự chuẩn hoá). Softmax xuất hiện hai lần trong mỗi bước của Transformer: trong attention và ở đầu ra chọn token.

### Hiểu lầm thường gặp

- **“`axis=0` nghĩa là tính theo hàng.”** Ngược lại: `axis=0` ép mất chiều hàng, cho **mỗi cột** một giá trị. Luôn kiểm tra bằng shape kết quả.
- **“Broadcasting so shape từ trái sang.”** Sai: canh **phải**. Vì vậy (100, 3) + (100,) lỗi dù có số 100 ở cả hai.
- **“Cắt lát tạo bản sao như list.”** Với NumPy, cắt lát trả **view**; sửa view là sửa mảng gốc. Cần bản độc lập thì `.copy()`.
- **“NumPy nhanh vì đa luồng.”** Phần lớn phép theo phần tử chạy **một luồng**; nhanh vì bộ nhớ liên tục, không qua interpreter và SIMD. Chủ yếu các phép đại số tuyến tính như nhân ma trận (`@`) dùng thư viện BLAS đa luồng.

## Hướng dẫn lab từng bước

Lab gồm 9 bước, trải qua 4 buổi. Mỗi bước ghi rõ chạy trên **Mac**, **PC (Ubuntu)** hay cả hai. Mọi lệnh Python chạy từ **thư mục gốc `ai-roadmap`**.

| Buổi | Bước |
| --- | --- |
| 1 | 0 Terminal · 1 Git · 2 uv · 3 VS Code · 4 Tạo dự án · 5 Đếm tần suất từ |
| 2 | 6 Class Vocab |
| 3 | 7 Chuẩn hoá ma trận |
| 4 | 8 Git commit · 9 VS Code Remote-SSH từ Mac sang PC · README |

### Cấu trúc thư mục cuối cùng

```bash
ai-roadmap/                 # repo Git, dự án uv (dùng cho cả 20 tuần)
├── .git/                   # do Git quản lý, không sửa tay
├── .gitignore              # bỏ qua .venv, __pycache__
├── .python-version         # phiên bản Python của dự án
├── .venv/                  # môi trường ảo (uv tạo, KHÔNG commit)
├── pyproject.toml          # khai báo thư viện cần dùng
├── uv.lock                 # phiên bản chính xác của từng thư viện
└── week01/
    ├── README.md           # báo cáo nộp
    ├── data/
    │   ├── mau.txt         # văn bản mẫu để tự kiểm tra
    │   └── bai_bao.txt     # bài báo bạn tự chọn
    ├── word_freq.py        # buổi 1
    ├── vocab.py            # buổi 2
    ├── test_vocab.py       # buổi 2 (cho sẵn)
    └── normalize.py        # buổi 3
```

### Bước 0 — Terminal cơ bản (Mac và PC)

**Mục tiêu:** mở terminal và di chuyển giữa các thư mục bằng lệnh.

Terminal là cửa sổ gõ lệnh cho máy. Mỗi lệnh chạy *trong một thư mục hiện tại*, giống như bạn đang đứng trong một căn phòng cụ thể của ngôi nhà.

- **Mac:** nhấn Cmd+Space, gõ “Terminal”, Enter.
- **Ubuntu:** nhấn Ctrl+Alt+T.

| Lệnh | Ý nghĩa | Ví dụ |
| --- | --- | --- |
| `pwd` | In thư mục hiện tại (“tôi đang ở đâu?”) | `/Users/vinh` hoặc `/home/vinh` |
| `ls` | Liệt kê file trong thư mục; `ls -a` hiện cả file ẩn bắt đầu bằng dấu chấm | `ls week01` |
| `cd tên` | Đi vào thư mục; `cd ..` lùi ra ngoài; `cd ~` về thư mục nhà | `cd ai-roadmap` |
| `mkdir tên` | Tạo thư mục; `mkdir -p a/b` tạo lồng nhau | `mkdir -p week01/data` |
| `cat file` | In nội dung file | `cat pyproject.toml` |

Mẹo: gõ vài chữ đầu rồi nhấn **Tab** để tự hoàn thành tên. Mũi tên lên gọi lại lệnh trước. Ctrl+C dừng chương trình đang chạy. `~` là viết tắt của thư mục nhà.

```bash
pwd                 # xem đang ở đâu
cd ~                # về thư mục nhà
mkdir -p thu_nghiem # tạo thư mục thử
cd thu_nghiem
pwd                 # -> /Users/<tên>/thu_nghiem (Mac) hoặc /home/<tên>/thu_nghiem (Ubuntu)
cd ..
ls                  # thấy thu_nghiem trong danh sách
```

**Tự kiểm tra:** bạn trả lời được “tôi đang ở thư mục nào” mà không nhìn `pwd`.

### Bước 1 — Cài và cấu hình Git (Mac và PC)

**Mục tiêu:** `git --version` in ra phiên bản; Git biết tên và email của bạn.

```bash
# Mac: cài Command Line Tools của Apple (có sẵn git), bấm Install trong hộp thoại
xcode-select --install

# Ubuntu: cài git và curl (curl dùng ở bước 2)
sudo apt update && sudo apt install -y git curl

# Cả hai máy: cấu hình một lần
git config --global user.name "Tên Của Bạn"
git config --global user.email "email@cua-ban.com"
git config --global init.defaultBranch main
git --version       # -> git version 2.x.y
```

`sudo` chạy lệnh với quyền quản trị, sẽ hỏi mật khẩu máy. Khi gõ mật khẩu, màn hình không hiện gì — đó là bình thường.

### Bước 2 — Cài uv (Mac và PC)

**Mục tiêu:** có lệnh `uv` để cài Python, tạo môi trường ảo và quản lý thư viện.

*Môi trường ảo* là một thư mục `.venv` chứa Python và thư viện riêng cho từng dự án. Nhờ đó dự án A dùng NumPy bản này, dự án B dùng bản khác mà không đá nhau. uv làm việc này tự động và rất nhanh.

```bash
# Cả Mac và Ubuntu (lệnh chính thức từ docs.astral.sh/uv)
curl -LsSf https://astral.sh/uv/install.sh | sh
# Mac có Homebrew thì có thể thay bằng: brew install uv

# ĐÓNG terminal và mở terminal MỚI để PATH cập nhật, rồi:
uv --version        # -> uv 0.x.y
```

**Nếu bị kẹt:** `uv: command not found` → bạn chưa mở terminal mới. Vẫn lỗi thì chạy `source $HOME/.local/bin/env` (đường dẫn trình cài đặt in ra cuối quá trình cài).

### Bước 3 — Cài VS Code (Mac và PC)

**Mục tiêu:** mở được thư mục dự án bằng lệnh `code .` và có extension Python.

- **Mac:** tải từ [code.visualstudio.com](https://code.visualstudio.com/), kéo *Visual Studio Code.app* vào Applications. Mở VS Code, nhấn Cmd+Shift+P, gõ `Shell Command: Install 'code' command in PATH`, Enter.
- **Ubuntu:** `sudo snap install code --classic` (hoặc tải gói `.deb` từ trang chủ).
- Trong VS Code, mở tab Extensions (Ctrl+Shift+X / Cmd+Shift+X), cài **Python** (Microsoft) và **Remote - SSH** (`ms-vscode-remote.remote-ssh`, chỉ cần trên Mac).

**Tự kiểm tra:** gõ `code --version` trong terminal mới, thấy số phiên bản.

### Bước 4 — Tạo dự án ai-roadmap (máy bạn sẽ làm chính)

**Mục tiêu:** dự án uv có NumPy, chạy được `uv run`.

```bash
cd ~
uv init --no-package ai-roadmap -p 3.12   # tạo thư mục, pyproject.toml, .gitignore, README.md, main.py và cả repo Git
cd ai-roadmap
uv add numpy                 # tạo .venv, cài numpy, ghi vào pyproject.toml và uv.lock
mkdir -p week01/data
uv run python -c "import numpy, sys; print(sys.version.split()[0], numpy.__version__)"
# -> 3.12.x 2.x.y
code .                       # mở VS Code tại thư mục hiện tại (dấu chấm = “đây”)
```

`uv run <lệnh>` chạy lệnh trong môi trường ảo của dự án mà không cần “kích hoạt”. Nếu máy chưa có Python 3.12, uv tự tải. Trong VS Code, nhấn Cmd/Ctrl+Shift+P → `Python: Select Interpreter` → chọn `.venv` để VS Code hiểu đúng thư viện.

Tạo file `week01/data/mau.txt` (trong VS Code: chuột phải thư mục `data` → New File), dán đúng ba dòng sau:

```bash
Trí tuệ nhân tạo đang thay đổi cách chúng ta học và làm việc. Mô hình ngôn ngữ lớn học từ rất nhiều văn bản.
Mô hình đọc văn bản, dự đoán từ tiếp theo, rồi học từ sai số của chính mình.
Để hiểu mô hình, chúng ta cần học Python, học toán và học cách đọc mã. Mỗi tuần một ít, sau hai mươi tuần chúng ta sẽ tự huấn luyện một mô hình nhỏ.
```

Tạo thêm `week01/data/bai_bao.txt`: dán nội dung một bài báo tiếng Việt bất kỳ (nên dài 800–2.000 từ), lưu dạng UTF-8 (mặc định của VS Code).

### Bước 5 — Đếm tần suất từ (buổi 1)

**Mục tiêu:** `week01/word_freq.py` in tổng số từ và 20 từ nhiều nhất. Ở đây “từ” là một âm tiết tách theo khoảng trắng và dấu câu (“mô hình” là hai từ).

```python
"""Đếm tần suất từ trong một văn bản tiếng Việt."""
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path


def read_text(path: str) -> str:
    """Đọc file UTF-8 và chuẩn hoá Unicode về NFC."""
    # TODO: đọc file với encoding="utf-8", chuẩn hoá NFC, trả về chuỗi
    raise NotImplementedError


def tokenize(text: str) -> list[str]:
    """Tách văn bản thành danh sách từ viết thường."""
    # TODO: viết thường toàn bộ, dùng re.findall(r"\w+", ...) để lấy các cụm chữ/số
    raise NotImplementedError


def count_words(tokens: list[str]) -> Counter:
    # TODO: trả về Counter đếm số lần xuất hiện của mỗi từ
    raise NotImplementedError


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "week01/data/bai_bao.txt"
    try:
        text = read_text(path)
    except FileNotFoundError:
        print(f"Không tìm thấy file: {path}")
        sys.exit(1)
    tokens = tokenize(text)
    freq = count_words(tokens)
    print(f"Tổng số từ: {len(tokens)} | số từ khác nhau: {len(freq)}")
    for rank, (word, n) in enumerate(freq.most_common(20), start=1):
        print(f"{rank:>2}. {word:<10} {n:>4}")


if __name__ == "__main__":
    main()
```

```bash
uv run python week01/word_freq.py week01/data/mau.txt
```

**Kết quả kỳ vọng** với `mau.txt` (phải khớp chính xác; 13 dòng đầu):

```bash
Tổng số từ: 77 | số từ khác nhau: 53
 1. học           6
 2. mô            4
 3. hình          4
 4. chúng         3
 5. ta            3
 6. từ            3
 7. cách          2
 8. và            2
 9. văn           2
10. bản           2
11. đọc           2
12. tuần          2
13. một           2
```

Các từ bằng số lần giữ thứ tự xuất hiện đầu tiên (tính chất của `most_common`). Với `bai_bao.txt`, top 20 thường toàn từ chức năng như “và”, “của”, “là”, “các”, “có”, “những”, “được”. Đó là kết quả đúng (luật Zipf), không phải lỗi.

**Tự kiểm tra:** chạy với tên file sai (`.../khong_co.txt`) phải in `Không tìm thấy file` thay vì traceback.

**Nếu bị kẹt:**

- *Gợi ý nhẹ:* xem lại mục 3, 6, 8 Bài giảng 1. Mỗi TODO chỉ cần 1–2 dòng.
- *Gợi ý vừa:* `read_text` dùng `Path(path).read_text(encoding="utf-8")` rồi `unicodedata.normalize("NFC", ...)`. `count_words` chỉ là `Counter(tokens)`.
- *Gợi ý mạnh:* `tokenize` là `return re.findall(r"\w+", text.lower())`. Nếu thấy từ bị vỡ kiểu `"hi"`, `"nh"` thay vì `"hình"`, bạn quên chuẩn hoá NFC: dấu tổ hợp không khớp `\w` nên từ bị cắt đôi.

### Bước 6 — Class Vocab (buổi 2)

**Mục tiêu:** `week01/vocab.py` qua hết kiểm tra trong `test_vocab.py`.

Đặc tả bắt buộc: id 0 luôn là `<unk>`; các từ tiếp theo xếp theo tần suất giảm dần, bằng nhau thì từ xuất hiện trước đứng trước; từ có tần suất dưới `min_freq` bị bỏ (sẽ thành `<unk>`).

```python
"""Class Vocab: ánh xạ từ <-> số nguyên."""
import json
from collections import Counter
from pathlib import Path

UNK = "<unk>"


class Vocab:
    def __init__(self, tokens: list[str], min_freq: int = 1) -> None:
        counts = Counter(tokens)
        self.id2word: list[str] = [UNK]
        # TODO: duyệt counts.most_common(), thêm từ có số lần >= min_freq vào id2word
        # TODO: tạo self.word2id bằng dict comprehension + enumerate

    def __len__(self) -> int:
        return len(self.id2word)

    def encode(self, tokens: list[str]) -> list[int]:
        # TODO: từ chưa gặp -> id của <unk>; dùng dict.get
        raise NotImplementedError

    def decode(self, ids: list[int]) -> list[str]:
        # TODO
        raise NotImplementedError

    def save(self, path: str) -> None:
        # TODO: ghi {"id2word": [...]} ra JSON, ensure_ascii=False, encoding="utf-8"
        raise NotImplementedError

    @classmethod
    def load(cls, path: str) -> "Vocab":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        v = cls([])                      # tạo Vocab rỗng rồi gán lại bảng
        v.id2word = data["id2word"]
        v.word2id = {w: i for i, w in enumerate(v.id2word)}
        return v
```

File kiểm tra (cho sẵn, chép nguyên vào `week01/test_vocab.py`):

```python
"""Kiểm tra nhanh class Vocab. Chạy: uv run python week01/test_vocab.py"""
import os
import sys
import tempfile
sys.path.insert(0, os.path.dirname(__file__))   # để import được vocab.py cùng thư mục
from vocab import Vocab

tokens = "tôi học ai tôi học python tôi".split()
v = Vocab(tokens)
assert len(v) == 5, len(v)                       # <unk> + 4 từ
assert v.word2id["<unk>"] == 0
assert v.encode(["tôi", "học", "rust"]) == [1, 2, 0]
assert v.decode(v.encode(["tôi", "học"])) == ["tôi", "học"]

path = os.path.join(tempfile.mkdtemp(), "vocab.json")
v.save(path)
v2 = Vocab.load(path)
assert v2.id2word == v.id2word
assert v2.encode(["python", "java"]) == v.encode(["python", "java"])

v3 = Vocab(tokens, min_freq=2)
assert v3.id2word == ["<unk>", "tôi", "học"], v3.id2word
print("Tất cả kiểm tra Vocab đều đạt.")
```

```bash
uv run python week01/test_vocab.py
# -> Tất cả kiểm tra Vocab đều đạt.
```

Sau khi qua test, thử với bài báo thật trong REPL: xây `Vocab(tokenize(read_text(...)), min_freq=2)`, in `len(vocab)` và encode một câu tự viết. Ghi kết quả vào README.

**Nếu bị kẹt:**

- *Gợi ý nhẹ:* `AssertionError` kèm số dòng cho biết kiểm tra nào sai. In thử `v.id2word` để so với kỳ vọng `['<unk>', 'tôi', 'học', 'ai', 'python']`.
- *Gợi ý vừa:* trong `__init__`: `for w, n in counts.most_common(): if n >= min_freq: self.id2word.append(w)`. Sau vòng for mới tạo `word2id`.
- *Gợi ý mạnh:* `encode` = `[self.word2id.get(t, 0) for t in tokens]`; `decode` = `[self.id2word[i] for i in ids]`. Nếu `load` lỗi `KeyError`, kiểm tra `save` có ghi đúng khoá `"id2word"` không.

### Bước 7 — Chuẩn hoá ma trận 10.000×100 (buổi 3)

**Mục tiêu:** viết `normalize_numpy` không vòng for, kết quả khớp bản vòng for, đo tỉ lệ tốc độ. Bản vòng for và hàm `main` cho sẵn.

```python
"""Chuẩn hoá ma trận 10.000×100 theo cột: vòng for vs NumPy."""
import time
import numpy as np


def normalize_loop(X: np.ndarray) -> np.ndarray:
    n, d = X.shape
    Z = np.empty_like(X)
    for j in range(d):                       # từng cột
        s = 0.0
        for i in range(n):
            s += X[i, j]
        mean = s / n
        sq = 0.0
        for i in range(n):
            sq += (X[i, j] - mean) ** 2
        std = (sq / n) ** 0.5
        for i in range(n):
            Z[i, j] = (X[i, j] - mean) / std
    return Z


def normalize_numpy(X: np.ndarray) -> np.ndarray:
    # TODO: tính mean và std theo đúng axis, ghi shape của chúng vào chú thích
    # TODO: trả về (X - mean) / std, KHÔNG dùng vòng for
    raise NotImplementedError


def main() -> None:
    rng = np.random.default_rng(42)
    X = rng.normal(loc=5.0, scale=3.0, size=(10_000, 100))

    t0 = time.perf_counter()
    Z1 = normalize_loop(X)
    t1 = time.perf_counter()
    Z2 = normalize_numpy(X)
    t2 = time.perf_counter()

    print("Khớp nhau:", np.allclose(Z1, Z2))
    print("mean cột (max |.|):", f"{np.abs(Z2.mean(axis=0)).max():.2e}")
    print("std cột (min, max):", Z2.std(axis=0).min().round(6), Z2.std(axis=0).max().round(6))
    print(f"vòng for: {t1 - t0:.2f} s | numpy: {(t2 - t1) * 1000:.1f} ms | nhanh hơn ~{(t1 - t0) / (t2 - t1):.0f} lần")


if __name__ == "__main__":
    main()
```

```bash
uv run python week01/normalize.py
```

**Kết quả kỳ vọng.** Một lần chạy trên sandbox kiểm thử (CPU x86 đám mây) cho:

```bash
Khớp nhau: True
mean cột (max |.|): 1.26e-14
std cột (min, max): 1.0 1.0
vòng for: 0.89 s | numpy: 14.5 ms | nhanh hơn ~61 lần
```

Ba dòng đầu phải giống về bản chất: `True`, mean cỡ 1e-15 đến 1e-13 (sai số làm tròn, coi là 0), std đúng 1.0. Dòng thời gian là **ước tính**: trên Ryzen 5 4600G hoặc M3, vòng for khoảng 0,5–2 s, NumPy khoảng 5–30 ms, tỉ lệ cỡ 30–200 lần. Chạy 3 lần, ghi cả 3 số vào README.

**Tự kiểm tra:** trong `normalize_numpy` không có chữ `for`. Thêm dòng `assert Z2.shape == X.shape`. Thử đổi nhầm `axis=1`: `Khớp nhau` phải thành `False` (hoặc báo lỗi broadcasting) — nếu vẫn `True` thì bạn đang so sai thứ.

**Nếu bị kẹt:**

- *Gợi ý nhẹ:* “trung bình mỗi cột” cho ra 100 số. Chiều nào bị ép mất? Xem bảng mục 6 Bài giảng 2.
- *Gợi ý vừa:* `mean = X.mean(axis=0)` có shape (100,). `(10000, 100) - (100,)` broadcast được theo quy tắc canh phải.
- *Gợi ý mạnh:* toàn bộ thân hàm là 3 dòng ở mục 8 Bài giảng 2. Nếu `Khớp nhau: False` mà std \~1, kiểm tra bạn có dùng `ddof=1` không — bản vòng for chia n, nên phải dùng mặc định `ddof=0`.

### Bước 8 — Lưu lại bằng Git (buổi 4, đọc trước Pro Git 2.1–2.3)

**Mục tiêu:** ít nhất 3 commit; `.venv` không nằm trong repo.

Git chụp “ảnh” cả dự án mỗi lần commit. Quy trình 3 bước: sửa file → `git add` (đưa vào khu chờ, *staging area*) → `git commit` (chụp ảnh, kèm lời nhắn).

```bash
cd ~/ai-roadmap
git status                         # xem file nào mới/đã sửa (màu đỏ = chưa add)
git add .gitignore .python-version README.md main.py pyproject.toml uv.lock
git commit -m "Khởi tạo dự án uv với numpy"

git add week01/word_freq.py week01/data/
git commit -m "week01: đếm tần suất từ"

git add week01/vocab.py week01/test_vocab.py
git commit -m "week01: class Vocab lưu/đọc JSON"

git add week01/normalize.py week01/README.md
git commit -m "week01: chuẩn hoá ma trận vector hoá + README"

git log --oneline                  # -> 4 dòng, mới nhất ở trên
git status                         # -> nothing to commit, working tree clean
```

**Tự kiểm tra:** `git ls-files | grep venv` không in gì (`.gitignore` do uv tạo đã loại `.venv`). Thử sửa một dòng, `git diff` thấy thay đổi, rồi `git restore <file>` để bỏ (Pro Git 2.4).

**Nếu bị kẹt:** `Author identity unknown` → chưa chạy `git config --global user.name/user.email` ở bước 1. `not a git repository` → bạn đang ở sai thư mục, `pwd` rồi `cd ~/ai-roadmap`.

### Bước 9 — VS Code Remote-SSH từ Mac sang PC (buổi 4)

**Mục tiêu:** ngồi ở Mac, mở thư mục `ai-roadmap` nằm trên PC trong VS Code, terminal tích hợp chạy trên PC. Từ tuần có GPU, bạn sẽ làm việc theo cách này.

**Trên PC (Ubuntu):**

```bash
sudo apt install -y openssh-server    # cài máy chủ SSH
sudo systemctl enable --now ssh        # bật và tự khởi động cùng máy
whoami                                 # -> tên đăng nhập, ví dụ vinh
hostname -I                            # -> địa chỉ IP trong mạng nhà, ví dụ 192.168.1.50
```

**Trên Mac:**

```bash
ssh vinh@192.168.1.50                  # lần đầu gõ yes, rồi mật khẩu PC; vào được thì gõ exit
ssh-keygen -t ed25519                  # tạo cặp khoá, Enter qua các câu hỏi
ssh-copy-id vinh@192.168.1.50          # gửi khoá công khai sang PC, từ nay không cần mật khẩu
```

Mở (hoặc tạo) file `~/.ssh/config` trên Mac, thêm (thay IP và tên của bạn):

```bash
Host pc
    HostName 192.168.1.50
    User vinh
```

Giờ `ssh pc` là vào thẳng. Trong VS Code trên Mac: F1 (hoặc Cmd+Shift+P) → `Remote-SSH: Connect to Host...` → chọn `pc`. Góc trái dưới hiện `SSH: pc` là đã nối. File → Open Folder → `/home/vinh/ai-roadmap`. VS Code sẽ đề nghị cài extension Python “in SSH: pc” — đồng ý.

**Tự kiểm tra:** mở terminal trong VS Code (menu Terminal → New Terminal), gõ `hostname` — phải ra tên PC chứ không phải tên Mac. Chạy `uv run python week01/normalize.py` trên PC và so thời gian với Mac.

**Nếu bị kẹt:**

- *`Connection refused`:* PC chưa bật SSH. Trên PC chạy `systemctl status ssh`.
- *`Connection timed out`:* sai IP hoặc hai máy không cùng mạng Wi-Fi/LAN. Kiểm tra lại `hostname -I`. IP có thể đổi sau khi khởi động lại router; có thể đặt IP cố định cho PC trong trang quản trị router.
- *PC chạy WSL2 thay vì Ubuntu cài thẳng:* SSH vào WSL2 phức tạp hơn (WSL2 nằm sau NAT của Windows). Tuần này có thể bỏ qua bước 9 và làm thẳng trên PC; ghi chú vào README để xử lý trước tuần có GPU.

### Tiêu chí đạt

| Hạng mục | Đạt khi |
| --- | --- |
| Công cụ | `git --version`, `uv --version`, `code --version` chạy được trên máy làm chính |
| word\_freq | Khớp chính xác kết quả kỳ vọng với `mau.txt`; xử lý file không tồn tại |
| Vocab | `test_vocab.py` in dòng “đều đạt” |
| normalize | `Khớp nhau: True`, không vòng for trong bản NumPy, nhanh hơn ≥ 30 lần |
| Git | ≥ 3 commit có thông điệp rõ; không commit `.venv` |
| Remote-SSH | `hostname` trong terminal VS Code trên Mac in tên PC (hoặc ghi rõ lý do hoãn) |

### README cần nộp (`week01/README.md`)

```bash
# Tuần 1 — Python và công cụ

## Môi trường
- Máy: (Mac M3 / PC Ubuntu / cả hai), Python 3.12.x, numpy 2.x.y, uv 0.x.y

## 1. Đếm tần suất từ
- Bài báo dùng: (tiêu đề, nguồn), tổng số từ, số từ khác nhau
- Top 20 (dán output)
- Nhận xét 2–3 câu: vì sao top 20 toàn từ chức năng?

## 2. Vocab
- len(vocab) với min_freq=1 và min_freq=2
- Một câu tự viết -> encode -> decode (dán output), có từ thành <unk>

## 3. Chuẩn hoá ma trận
- 3 lần đo: thời gian vòng for, NumPy, tỉ lệ (ghi rõ máy)
- Giải thích 3–4 câu: vì sao NumPy nhanh hơn

## 4. Git + Remote-SSH
- Output `git log --oneline`
- Remote-SSH: đã nối được chưa, vướng gì

## Câu hỏi cuối tuần (trả lời ngắn)
1. list vs np.array, vì sao numpy nhanh
2. Shape của (100,3)+(3,) và (100,3)+(100,)
3. Shape của sum(axis=0) và sum(axis=1) trên (100,3)
```

## Bài tập có lời giải

Làm trên giấy trước, chỉ mở lời giải khi đã có đáp án của mình. Bài 1–6 không được chạy code; bài 7–11 viết code rồi chạy kiểm tra. Mọi đáp án dưới đây đã được chạy lại bằng Python 3.13 / NumPy 2.5.

### Bài 1 (dễ, tính tay) — Cắt lát và chia nguyên

Với `a = [10, 20, 30, 40, 50]`, cho biết giá trị của: `a[1:3]`, `a[-1]`, `a[::-1]`, `a[:-2]`, `17 // 5`, `17 % 5`, `-17 // 5`.

**Lời giải.**

1. `a[1:3]`: chỉ số 1 và 2 (không gồm 3) → `[20, 30]`.
2. `a[-1]`: phần tử cuối → `50`.
3. `a[::-1]`: bước −1, đi ngược → `[50, 40, 30, 20, 10]`.
4. `a[:-2]`: bỏ 2 phần tử cuối → `[10, 20, 30]`.
5. 17 / 5 = 3,4 → làm tròn xuống → `3`. Dư: 17 − 3×5 = `2`.
6. −17 / 5 = −3,4 → làm tròn xuống (về phía âm) → `-4`. Kiểm tra: −17 % 5 = −17 − (−4)×5 = 3.

### Bài 2 (dễ, tính tay) — dict và comprehension

```python
text = "to be or not to be"
d = {}
for w in text.split():
    d[w] = d.get(w, 0) + 1
print(d)
print({w: n for w, n in d.items() if n > 1})
print([len(w) for w in text.split()])
```

Cho biết ba dòng in ra.

**Lời giải.** `split()` cho `[to, be, or, not, to, be]`. Đếm lần lượt: to 1, be 1, or 1, not 1, to 2, be 2. dict giữ thứ tự khoá được thêm lần đầu.

```python
{'to': 2, 'be': 2, 'or': 1, 'not': 1}
{'to': 2, 'be': 2}          # chỉ giữ n > 1
[2, 2, 2, 3, 2, 2]          # độ dài từng từ, kể cả từ lặp
```

### Bài 3 (vừa, đọc code tìm lỗi) — Giá trị mặc định

Một bạn viết hàm tạo batch, gọi hai lần cho hai câu khác nhau:

```python
def add_token(tok, seq=[]):
    seq.append(tok)
    return seq

print(add_token("a"))
print(add_token("b"))
```

Bạn ấy mong đợi `['a']` rồi `['b']`. Thực tế in gì? Vì sao? Sửa thế nào?

**Lời giải.**

1. In `['a']` rồi `['a', 'b']`.
2. Biểu thức mặc định `[]` được tính **một lần** khi Python đọc dòng `def`. Mọi lần gọi không truyền `seq` đều dùng chung list đó, nên nó tích luỹ dần.
3. Sửa: mặc định `None`, tạo list mới bên trong hàm.

```python
def add_token(tok, seq=None):
    if seq is None:
        seq = []        # list mới cho mỗi lần gọi
    seq.append(tok)
    return seq
# -> ['a'] rồi ['b']
```

### Bài 4 (vừa, đọc code tìm lỗi) — Tiếng Việt bị vỡ từ

Bạn đếm từ trên một file copy từ PDF và thấy top 20 có những “từ” lạ như `hi`, `nh`, `Mo`. Code:

```python
text = open("pdf.txt").read()
tokens = re.findall(r"\w+", text)
```

Chỉ ra hai vấn đề và sửa.

**Lời giải.**

1. **Thiếu chuẩn hoá NFC.** File PDF hay chứa dạng NFD: “hình” = h, i, *dấu huyền tổ hợp*, n, h. Dấu tổ hợp không khớp `\w`, nên `\w+` cắt thành `hi` và `nh`. Chạy thử: `re.findall(r"\w+", unicodedata.normalize("NFD", "Mô hình"))` cho `['Mo', 'hi', 'nh']`.
2. **Thiếu `encoding="utf-8"`** và không đóng file. Trên Mac/Linux mặc định thường là UTF-8 nên chạy được; trên Windows có thể ra ký tự rác hoặc `UnicodeDecodeError`. Ngoài ra còn thiếu `.lower()` nên “Mô” và “mô” bị đếm riêng.

```python
text = unicodedata.normalize("NFC", Path("pdf.txt").read_text(encoding="utf-8"))
tokens = re.findall(r"\w+", text.lower())
```

### Bài 5 (vừa, tính tay) — Shape sau broadcasting

Cho biết shape kết quả hoặc “lỗi”: (a) `(4,1) + (3,)`; (b) `(2,3) + (2,)`; (c) `(8,1,5) + (3,1)`; (d) `(5,) + (5,1)`.

**Lời giải.** Canh phải, đệm 1 bên trái, so từng cặp.

| Câu | Canh phải | So từng chiều | Kết quả |
| --- | --- | --- | --- |
| a | (4,1) / (1,3) | 4 vs 1 ✓, 1 vs 3 ✓ | **(4, 3)** |
| b | (2,3) / (1,2) | 3 vs 2 ✗ | **lỗi** |
| c | (8,1,5) / (1,3,1) | 8 vs 1 ✓, 1 vs 3 ✓, 5 vs 1 ✓ | **(8, 3, 5)** |
| d | (1,5) / (5,1) | 1 vs 5 ✓, 5 vs 1 ✓ | **(5, 5)** |

Câu d là bẫy hay gặp: cộng vector (5,) với vector cột (5,1) không ra (5,) mà ra ma trận 5×5. Trong tính loss, lỗi này không báo gì mà cho số sai.

### Bài 6 (vừa, tính tay) — Giảm theo trục

`M = [[1, 0, 2], [3, 1, 0], [0, 4, 1], [2, 2, 2]]`. Tính `M.shape`, `M.sum(axis=0)`, `M.sum(axis=1)`, `M.mean(axis=0)`, `M.argmax(axis=1)`.

**Lời giải.**

1. 4 hàng, 3 cột → shape `(4, 3)`.
2. `axis=0` ép hàng, còn 3 số (mỗi cột): \[1+3+0+2, 0+1+4+2, 2+0+1+2\] = `[6, 7, 5]`.
3. `axis=1` ép cột, còn 4 số (mỗi hàng): \[3, 4, 5, 6\].
4. `mean(axis=0)` = \[6/4, 7/4, 5/4\] = `[1.5, 1.75, 1.25]`.
5. `argmax(axis=1)`: hàng 0 max là 2 ở vị trí 2; hàng 1 max 3 ở vị trí 0; hàng 2 max 4 ở vị trí 1; hàng 3 bằng nhau, lấy vị trí **đầu tiên** 0 → `[2, 0, 1, 0]`.

### Bài 7 (vừa, viết code) — One-hot không vòng for

Cho `ids = np.array([2, 0, 3])` và kích thước từ vựng 4. Tạo ma trận one-hot shape (3, 4): hàng i có số 1 ở cột `ids[i]`, còn lại 0. Không dùng vòng for.

**Lời giải.** Hai cách. Cách 1: ma trận đơn vị `np.eye(4)` có hàng k chính là one-hot của k; fancy indexing lấy các hàng theo `ids`. Cách 2: tạo ma trận 0 rồi gán 1 tại các cặp (hàng, cột) = (0, 2), (1, 0), (2, 3).

```python
import numpy as np
ids = np.array([2, 0, 3])
oh = np.eye(4, dtype=int)[ids]              # cách 1
print(oh)
# -> [[0 0 1 0]
#     [1 0 0 0]
#     [0 0 0 1]]
oh2 = np.zeros((3, 4), dtype=int)
oh2[np.arange(3), ids] = 1                  # cách 2: cặp chỉ số (0,2), (1,0), (2,3)
print((oh == oh2).all())                    # -> True
```

Liên hệ: nhân one-hot (3, 4) với ma trận embedding (4, d) cho đúng kết quả `E[ids]`. Model thật dùng `E[ids]` vì rẻ hơn nhiều.

### Bài 8 (khó, viết code) — Ma trận khoảng cách bằng broadcasting

Cho n điểm trong mặt phẳng, `P` shape (n, 2). Tính ma trận `D` shape (n, n) với `D[i, j]` là khoảng cách Euclid giữa điểm i và j, không vòng for. Kiểm tra với P = \[\[0, 0\], \[3, 4\], \[6, 8\]\].

**Lời giải.**

1. Tính tay trước: (0,0)–(3,4): √(9+16) = 5. (0,0)–(6,8): √(36+64) = 10. (3,4)–(6,8): √(9+16) = 5. Đường chéo bằng 0.
2. Cần hiệu `P[i] - P[j]` cho mọi cặp. Đặt `P[:, None, :]` shape (n, 1, 2) và `P[None, :, :]` shape (1, n, 2). Trừ nhau broadcast thành (n, n, 2).
3. Bình phương, cộng theo `axis=-1` (trục toạ độ) → (n, n), rồi căn.

```latex
D_{ij} = \sqrt{\sum_{k} (P_{ik} - P_{jk})^2}
```

```python
import numpy as np
P = np.array([[0.0, 0.0], [3.0, 4.0], [6.0, 8.0]])
diff = P[:, None, :] - P[None, :, :]        # (3,1,2) - (1,3,2) -> (3,3,2)
D = np.sqrt((diff ** 2).sum(axis=-1))       # (3,3)
print(diff.shape)   # -> (3, 3, 2)
print(D)
# -> [[ 0.  5. 10.]
#     [ 5.  0.  5.]
#     [10.  5.  0.]]
```

Liên hệ: attention tính “độ giống nhau” giữa mọi cặp token, cũng ra ma trận (seq, seq). Chỉ khác là dùng tích vô hướng thay vì khoảng cách.

### Bài 9 (khó, giải thích) — View hay bản sao?

```python
import numpy as np
x = np.arange(6)
y = x.reshape(2, 3)
y[0, 0] = 100
z = x[x > 2]
z[0] = -1
print(x)
```

Dòng cuối in gì? Giải thích từng bước.

**Lời giải.**

1. `x = [0 1 2 3 4 5]`.
2. `reshape` trả **view**: `y` dùng chung bộ nhớ với `x`, chỉ khác shape/stride. `y[0, 0]` chính là `x[0]` → x thành `[100 1 2 3 4 5]`.
3. `x > 2` = \[T, F, F, T, T, T\]. Mặt nạ boolean trả **bản sao** `z = [100 3 4 5]`. Sửa `z[0]` không ảnh hưởng `x`.
4. Kết quả: `[100   1   2   3   4   5]`.

Bài học: khi cần giữ nguyên dữ liệu gốc (ví dụ trọng số trước khi cập nhật), luôn `.copy()` rõ ràng thay vì đoán.

### Bài 10 (vừa, code) — Token bắt đầu và kết thúc câu

Mở rộng `Vocab` ở Bước 6 của lab với hai token đặc biệt `<bos>` (begin of sequence, id 1) và `<eos>` (end of sequence, id 2); `<unk>` vẫn là id 0. Thêm tham số `encode(tokens, add_special=False)`: khi `True`, kết quả bắt đầu bằng 1 và kết thúc bằng 2. Thêm `decode(ids, skip_special=False)` để bỏ hai token này khi in ra. Nếu file `vocab.json` cũ đã lưu, nó không còn khớp id; hãy dựng lại.

**Lời giải.**

1. Đưa cả ba token đặc biệt vào đầu `id2word` theo thứ tự cố định, nên id của chúng không phụ thuộc dữ liệu.
2. Khi duyệt `most_common()`, bỏ qua từ trùng tên token đặc biệt để không có hai id cho cùng một chuỗi.
3. `encode` ghép `[bos_id] + ids + [eos_id]` khi được yêu cầu. Mọi test cũ có `assert` id cụ thể của từ thường phải cộng thêm 2, vì từ đầu tiên giờ là id 3.

```python
from collections import Counter

SPECIALS = ["<unk>", "<bos>", "<eos>"]   # id 0, 1, 2


class Vocab:
    def __init__(self, tokens: list[str], min_freq: int = 1) -> None:
        counts = Counter(tokens)
        self.id2word: list[str] = list(SPECIALS)
        for w, c in counts.most_common():
            if c >= min_freq and w not in SPECIALS:
                self.id2word.append(w)
        self.word2id = {w: i for i, w in enumerate(self.id2word)}
        self.unk_id, self.bos_id, self.eos_id = 0, 1, 2

    def __len__(self) -> int:
        return len(self.id2word)

    def encode(self, tokens: list[str], add_special: bool = False) -> list[int]:
        ids = [self.word2id.get(t, self.unk_id) for t in tokens]
        if add_special:
            ids = [self.bos_id] + ids + [self.eos_id]
        return ids

    def decode(self, ids: list[int], skip_special: bool = False) -> list[str]:
        words = [self.id2word[i] for i in ids]
        if skip_special:
            words = [w for w in words if w not in ("<bos>", "<eos>")]
        return words


v = Vocab("tôi đi học tôi đi chơi".split())
print(v.id2word)
print(v.encode(["tôi", "đi", "làm"]))
print(v.encode(["tôi", "đi", "làm"], add_special=True))
print(v.decode([1, 3, 4, 0, 2]))
print(v.decode([1, 3, 4, 0, 2], skip_special=True))
```

Kết quả khi chạy:

```bash
['<unk>', '<bos>', '<eos>', 'tôi', 'đi', 'học', 'chơi']
[3, 4, 0]
[1, 3, 4, 0, 2]
['<bos>', 'tôi', 'đi', '<unk>', '<eos>']
['tôi', 'đi', '<unk>']
```

Liên hệ: khi model sinh văn bản, nó bắt đầu từ một token kiểu `<bos>` và dừng khi sinh ra token kiểu `<eos>`. Tokenizer của Llama, Qwen hay GPT đều có các token đặc biệt như vậy, ghi trong `tokenizer.json`.

### Bài 11 (khó, code) — Bag-of-words và độ giống nhau giữa văn bản

Cho ba văn bản ngắn: “mèo đuổi chuột mèo ngủ”, “chó đuổi mèo chó sủa”, “giá vàng tăng giá xăng tăng”. Dựng ma trận đếm C shape (3, số từ): hàng i, cột j là số lần từ j xuất hiện trong văn bản i. Rồi tính ma trận S shape (3, 3) với S\[i, j\] là cosine giữa hàng i và hàng j, không dùng vòng for khi tính S. Hai văn bản về động vật có giống nhau hơn không? (Cosine sẽ học kỹ ở tuần 2; ở đây chỉ cần biết: chia mỗi hàng cho độ dài của nó, rồi nhân ma trận với chuyển vị của chính nó.)

**Lời giải.**

1. Tính tay cặp (1, 2). Văn bản 1: mèo 2, đuổi 1, chuột 1, ngủ 1; độ dài √(4 + 1 + 1 + 1) = √7. Văn bản 2: chó 2, đuổi 1, mèo 1, sủa 1; độ dài cũng √7.
2. Chỉ “mèo” và “đuổi” có ở cả hai: tích vô hướng 2·1 + 1·1 = 3. Cosine = 3/7 ≈ 0,429.
3. Văn bản 3 không chung từ nào với hai bài kia, nên cosine bằng 0.
4. Code: `np.bincount` đếm id cho từng văn bản; `keepdims=True` giữ shape (3, 1) để chia theo hàng; `Cn @ Cn.T` cho mọi cặp cùng lúc.

```python
import numpy as np

docs = [
    "mèo đuổi chuột mèo ngủ",
    "chó đuổi mèo chó sủa",
    "giá vàng tăng giá xăng tăng",
]
tokens = [d.split() for d in docs]
vocab = sorted({w for t in tokens for w in t})
word2id = {w: i for i, w in enumerate(vocab)}

# Ma trận đếm C: hàng = văn bản, cột = từ
C = np.zeros((len(docs), len(vocab)))
for i, t in enumerate(tokens):
    ids = np.array([word2id[w] for w in t])
    C[i] = np.bincount(ids, minlength=len(vocab))

Cn = C / np.linalg.norm(C, axis=1, keepdims=True)   # mỗi hàng dài 1
S = Cn @ Cn.T                                         # cosine từng cặp
print("số từ:", len(vocab), "| shape C:", C.shape)
print(S.round(3))
```

Kết quả khi chạy:

```bash
số từ: 10 | shape C: (3, 10)
[[1.    0.429 0.   ]
 [0.429 1.    0.   ]
 [0.    0.    1.   ]]
```

Đường chéo luôn bằng 1 vì mỗi văn bản giống hệt chính nó. Mở rộng: chạy cùng code trên `bai_bao.txt` và hai bài báo khác bạn tự chọn, dùng chung một `Vocab`. Kết quả của bạn sẽ khác; các từ rất phổ biến như “và”, “của” thường làm mọi cặp trông khá giống nhau. Embedding học được ở các tuần sau giải quyết việc này tốt hơn nhiều so với đếm từ.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'numpy'` | Chạy `python` hệ thống thay vì môi trường ảo | Chạy qua `uv run python ...`; trong VS Code chọn interpreter `.venv` |
| `IndentationError` / code trong for chạy sai số lần | Thụt đầu dòng lệch, trộn Tab và dấu cách | Dùng 4 dấu cách; bật hiển thị khoảng trắng trong VS Code |
| `KeyError: 'xyz'` khi encode | Tra `word2id[w]` với từ chưa có | Dùng `word2id.get(w, unk_id)` |
| `KeyError: 1` sau khi đọc JSON | Khoá số đã thành chuỗi `"1"` | Lưu `id2word` dạng list, hoặc đổi khoá bằng `int(k)` khi đọc |
| Chữ Việt thành `\u1eeb` trong file JSON | `json.dumps` mặc định `ensure_ascii=True` | Thêm `ensure_ascii=False` và ghi file với `encoding="utf-8"` |
| Từ bị cắt đôi (`hi`, `nh`) | Văn bản dạng NFD | `unicodedata.normalize("NFC", text)` ngay sau khi đọc |
| `ValueError: operands could not be broadcast together` | Shape không khớp khi canh phải, ví dụ (100,3) với (100,) | Thêm trục: `v[:, None]` hoặc dùng `keepdims=True` khi giảm |
| Shape kết quả to bất thường, ví dụ (5,5) thay vì (5,) | Vô tình broadcast (5,) với (5,1) | In `.shape` mọi bước; dùng `.reshape(-1)` để làm phẳng trước khi cộng |
| Chuẩn hoá xong mean theo cột không phải 0 | Dùng nhầm `axis=1` | Theo cột là `axis=0`; kiểm tra `Z.mean(axis=0)` |
| Sửa một mảng làm mảng khác đổi theo | Cắt lát/reshape trả view | Dùng `.copy()` khi cần bản độc lập |
| `git commit` báo `nothing added to commit` | Chưa `git add` | `git status` để xem, rồi `git add <file>` |
| `UnicodeDecodeError: 'utf-8' codec can't decode byte ...` | File lưu bằng bảng mã khác (Windows-1258, UTF-16) do trình soạn thảo cũ | VS Code: bấm tên bảng mã ở thanh dưới → Save with Encoding → UTF-8 |
| `AttributeError: module 'json' has no attribute 'dump'` | Bạn có file `json.py` tự tạo trong cùng thư mục, che mất thư viện chuẩn | Đổi tên file, xoá thư mục `__pycache__` bên cạnh |
| `TypeError: ... missing 1 required positional argument` hoặc `NameError` bên trong class | Quên tham số `self` khi khai báo phương thức, hoặc viết `itos` thay vì `self.itos` | Mọi phương thức thường có `self` đầu tiên; mọi thuộc tính truy cập qua `self.` |
| `UFuncTypeError: Cannot cast ufunc 'subtract' output from dtype('float64') to dtype('int64')` | Viết `X -= X.mean(axis=0)` khi `X` là số nguyên; phép gán tại chỗ không đổi được kiểu | `X = X.astype(np.float64)` trước, hoặc `X = X - X.mean(axis=0)` |
| `RuntimeWarning: invalid value encountered in divide`, cả cột thành `nan` | Cột có mọi giá trị bằng nhau nên σ = 0, phép 0/0 ra `nan` | Thay σ = 0 bằng 1 (`np.where(std == 0, 1, std)`) hoặc cộng eps nhỏ vào mẫu số |
| Repo có hàng nghìn file trong `.venv` | Chạy `git add .` trước khi có `.gitignore` | Thêm `.venv/` vào `.gitignore`, chạy `git rm -r --cached .venv`, rồi commit lại |
| Gõ `git commit` xong bị kẹt trong màn hình lạ (Vim) | Chưa cấu hình `core.editor`, Git mở Vim mặc định | Gõ `i`, viết message, Esc, gõ `:wq` rồi Enter; sau đó `git config --global core.editor "code --wait"` |

## Câu hỏi tự kiểm tra

Mười hai câu, trả lời bằng lời trước, rồi mở REPL kiểm tra nếu câu có code. Người hướng dẫn dùng đáp án mẫu để chấm: đạt khi ý chính đúng, không cần trùng chữ. Các số trong đáp án đã chạy thử bằng Python 3 và NumPy trên CPU.

### Câu 1. Môi trường ảo là gì? Vì sao mỗi dự án nên có `.venv` riêng?

**Đáp án mẫu.** Môi trường ảo (virtual environment) là một thư mục chứa bản Python và các thư viện riêng của một dự án. Cài thư viện vào `.venv` không đụng đến Python hệ thống hay dự án khác. Hai dự án có thể cần hai phiên bản khác nhau của cùng một thư viện, ví dụ một dự án cần PyTorch cũ, dự án kia cần bản mới; nếu dùng chung một chỗ thì cài cho dự án này sẽ làm hỏng dự án kia. Có `.venv` riêng cũng giúp xoá đi làm lại dễ dàng: xoá thư mục, chạy `uv sync` là có môi trường như cũ.

### Câu 2. Lệnh `uv add numpy` tạo hoặc sửa những file nào? File nào commit, file nào không?

**Đáp án mẫu.** Lệnh này sửa ba chỗ: thêm `numpy` vào danh sách phụ thuộc trong `pyproject.toml`, cập nhật `uv.lock` (ghi phiên bản chính xác của mọi gói), và cài gói vào `.venv`. Commit `pyproject.toml` và `uv.lock`, vì hai file này đủ để máy khác dựng lại đúng môi trường. Không commit `.venv`: nó nặng hàng trăm MB, chứa file nhị phân riêng cho từng hệ điều hành (Mac khác Ubuntu), và luôn tạo lại được bằng `uv sync`. Tài liệu uv nói rõ `uv.lock` nên được đưa vào version control.

### Câu 3. NFC và NFD khác nhau thế nào? `len("Việt")` bằng bao nhiêu ở mỗi dạng?

**Đáp án mẫu.** NFC ghép mỗi chữ có dấu thành một ký tự dựng sẵn; NFD tách thành chữ gốc cộng các dấu kết hợp (combining mark). Chữ “ệ” ở NFC là 1 ký tự; ở NFD là 3 ký tự: “e”, dấu mũ, dấu nặng. Vì vậy `len("Việt")` bằng 4 ở NFC và 6 ở NFD. Số byte UTF-8 cũng khác: 6 byte ở NFC, 8 byte ở NFD. Hai chuỗi trông giống hệt nhau trên màn hình nhưng `==` trả về `False`, nên phải chuẩn hoá về một dạng trước khi đếm hay so sánh.

### Câu 4. Vì sao phải chuẩn hoá NFC trước khi tách từ bằng regex `\w+`?

**Đáp án mẫu.** Trong Python, `\w` khớp chữ cái và chữ số Unicode, nhưng không khớp dấu kết hợp. Với văn bản NFD, dấu nằm thành ký tự riêng nên regex cắt từ tại đó: `re.findall(r"\w+", "Việt Nam")` trên bản NFD cho `['Vie', 't', 'Nam']`. Sau khi chuẩn hoá NFC, mỗi chữ có dấu là một ký tự chữ cái nên “Việt” được giữ nguyên. Đây chính là lỗi “từ bị cắt đôi” trong bảng lỗi thường gặp ở trên. Quy tắc: chuẩn hoá ngay sau khi đọc file, trước mọi bước khác.

### Câu 5. Vì sao lưu bảng `id2word` vào JSON dưới dạng list thay vì dict?

**Đáp án mẫu.** Khoá của object JSON luôn là chuỗi. Ghi `{1: "a"}` rồi đọc lại sẽ được `{"1": "a"}`, nên `id2word[1]` báo `KeyError`. List không có vấn đề này: phần tử thứ i chính là từ có id i, đọc lại vẫn là list, chỉ số vẫn là số nguyên. List còn giữ được thứ tự cố định, nên `word2id` suy ra từ list luôn cho cùng id mỗi lần load. Các file `tokenizer.json` thật cũng lưu bảng từ vựng sao cho id không phụ thuộc thứ tự duyệt dict.

### Câu 6. `Vocab` trả về gì cho từ chưa gặp? Vì sao không để nó ném `KeyError`?

**Đáp án mẫu.** Nó trả về id của token đặc biệt `<unk>` (unknown), nhờ `word2id.get(w, unk_id)`. Khi chạy model, văn bản mới gần như chắc chắn có từ không có trong bảng: tên riêng, lỗi chính tả, từ mới. Nếu mỗi từ lạ làm chương trình dừng thì không xử lý nổi dữ liệu thật. Thay bằng `<unk>` mất một ít thông tin nhưng giữ được độ dài câu và cho model chạy tiếp. Tuần 9, tokenizer BPE sẽ giải quyết triệt để hơn: mọi chuỗi đều tách được thành byte, nên gần như không còn `<unk>`.

### Câu 7. List của Python và `np.array` khác nhau thế nào? Vì sao NumPy nhanh hơn vòng `for`?

**Đáp án mẫu.** List chứa các con trỏ tới đối tượng Python nằm rải rác trong bộ nhớ, mỗi phần tử có thể khác kiểu. `np.array` chứa một khối byte liền nhau, mọi phần tử cùng một `dtype`. Phép toán cũng khác nghĩa: `[1, 2] + [3, 4]` nối list thành `[1, 2, 3, 4]`, còn với mảng NumPy là cộng từng phần tử ra `[4, 6]`. NumPy nhanh vì vòng lặp chạy trong code C đã biên dịch, không phải kiểm tra kiểu từng phần tử như trình thông dịch Python, và CPU có thể dùng lệnh SIMD xử lý nhiều số một lúc trên bộ nhớ liền nhau. Chênh lệch thường là hàng chục đến hàng trăm lần; con số cụ thể tuỳ máy.

### Câu 8. Cộng mảng `(100, 3)` với vector `(3,)` thì sao? Với vector `(100,)` thì sao? Muốn cộng mỗi hàng một số khác nhau thì làm thế nào?

**Đáp án mẫu.** Broadcasting canh shape từ phải sang. `(100, 3)` với `(3,)`: chiều cuối 3 khớp 3, vector được lặp cho cả 100 hàng, kết quả `(100, 3)`; đây là cách cộng bias. `(100, 3)` với `(100,)`: chiều cuối 3 gặp 100, không bằng nhau và không có cái nào bằng 1, nên báo `ValueError: operands could not be broadcast together`. Muốn cộng mỗi hàng một số, đổi vector thành cột `(100, 1)` bằng `v[:, None]` hoặc `v.reshape(-1, 1)`; khi đó chiều 1 được kéo giãn thành 3. Cần cảnh giác trường hợp ngược: `(3, 1) + (3,)` không lỗi mà ra `(3, 3)`, nên in `.shape` sau mỗi bước.

### Câu 9. `sum(axis=0)` và `sum(axis=1)` trên mảng `(100, 3)` cho shape gì? Thêm `keepdims=True` thì sao?

**Đáp án mẫu.** `axis=k` nghĩa là ép dẹp chiều k. `sum(axis=0)` ép 100 hàng lại, còn một tổng cho mỗi cột: shape `(3,)`. `sum(axis=1)` ép 3 cột, còn một tổng cho mỗi hàng: shape `(100,)`. Thêm `keepdims=True` thì chiều bị ép vẫn còn, với độ dài 1: `(1, 3)` và `(100, 1)`. Shape `(100, 1)` broadcast thẳng được với `(100, 3)`, nên `X / X.sum(axis=1, keepdims=True)` chia mỗi hàng cho tổng của chính nó mà không cần reshape. Softmax trong LLM dùng đúng mẫu này với `axis=-1`.

### Câu 10. Cho `a = np.arange(6)`, `b = a[1:4]`, `c = a[[1, 2, 3]]`. Gán `b[0] = 0` và `c[0] = 99` thì `a` thay đổi thế nào?

**Đáp án mẫu.** Cắt lát bằng `start:stop` trả về view: `b` dùng chung bộ nhớ với `a`, nên `b[0] = 0` làm `a` thành `[0, 0, 2, 3, 4, 5]`. Chỉ số bằng list (fancy indexing) luôn tạo bản sao: `c` có bộ nhớ riêng, nên `c[0] = 99` không đụng tới `a`. Kiểm tra bằng `np.shares_memory(a, b)` ra `True`, `np.shares_memory(a, c)` ra `False`. View giúp tiết kiệm bộ nhớ và nhanh, nhưng khi cần sửa một phần mà giữ nguyên gốc thì gọi `.copy()` rõ ràng.

### Câu 11. `np.array([1, 2.5]).dtype` là gì? Ma trận 10.000 × 100 chiếm bao nhiêu byte ở float64 và float32?

**Đáp án mẫu.** NumPy chọn kiểu đủ chứa mọi phần tử, nên một số nguyên trộn với một số thực cho `float64`. Ma trận 10.000 × 100 có 1.000.000 phần tử. Ở float64 mỗi phần tử 8 byte, tổng 8.000.000 byte, khoảng 8 MB. Ở float32 mỗi phần tử 4 byte, tổng 4 MB. Cùng phép tính này áp cho model: 8 tỉ tham số ở bfloat16 (2 byte) là 16 GB, không vừa VRAM 8 GB của RTX 5060, nên ta sẽ phải lượng tử hoá hoặc dùng model nhỏ hơn.

### Câu 12. `git add` và `git commit` khác nhau thế nào? Vì sao không commit `.venv` và dữ liệu lớn, và `.gitignore` không có tác dụng với file nào?

**Đáp án mẫu.** `git add` đưa thay đổi vào khu chờ (staging area); `git commit` chụp ảnh đúng những gì đang trong khu chờ và lưu vào lịch sử kèm message. Khu chờ cho phép tách một loạt thay đổi thành nhiều commit nhỏ có ý nghĩa, ví dụ sửa hai file nhưng commit từng file. Không commit `.venv` vì nó tạo lại được và rất nặng; không commit dữ liệu lớn hay checkpoint vì Git giữ mọi phiên bản mãi mãi, repo sẽ phình lên và chậm. `.gitignore` chỉ có tác dụng với file chưa được theo dõi; file đã commit rồi thì phải `git rm --cached <file>` trước, sau đó Git mới bỏ qua nó.

### Nguồn đọc thêm

- [Python Tutorial, mục 3 An Informal Introduction](https://docs.python.org/3/tutorial/introduction.html), [mục 4 Control Flow](https://docs.python.org/3/tutorial/controlflow.html), [mục 5 Data Structures](https://docs.python.org/3/tutorial/datastructures.html): số, chuỗi, list, dict, vòng lặp.
- [Python Tutorial, mục 6 Modules](https://docs.python.org/3/tutorial/modules.html), [mục 7 Input and Output](https://docs.python.org/3/tutorial/inputoutput.html), [mục 8 Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html), [mục 9 Classes](https://docs.python.org/3/tutorial/classes.html): module, file, JSON, ngoại lệ, class.
- [uv: Working on projects](https://docs.astral.sh/uv/guides/projects/): `uv init`, `uv add`, `uv.lock` và `.venv`.
- [NumPy: the absolute basics for beginners](https://numpy.org/doc/stable/user/absolute_beginners.html) và [NumPy Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html), mục “General broadcasting rules”.
- [Pro Git, chương 2 Git Basics](https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository): đọc kỹ 2.2 Recording Changes, gồm cả Ignoring Files.
