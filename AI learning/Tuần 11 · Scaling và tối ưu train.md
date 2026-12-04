# Tuần 11 — Bức tranh LLM, scaling và tối ưu train

## Tổng quan tuần 11

Tuần 10 bạn đã có một GPT nhỏ chạy được. Tuần này bạn trả lời hai câu hỏi mà mọi lab làm LLM đều phải trả lời trước khi train: với một ngân sách compute cố định, nên chọn model cỡ nào và train bao nhiêu token; và làm sao để mỗi giây GPU xử lý được nhiều token nhất. Bạn sẽ tự đo cả hai trên RTX 5060, bằng chính `model.py` và dữ liệu Wikipedia tiếng Việt của Lab 5. Model của bạn nhỏ, nhưng cách tính compute và các mẹo tăng tốc là cùng loại các lab lớn dùng.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Kể đúng ba giai đoạn pretraining → base model → trợ lý. Đưa cùng một câu hỏi cho base model và cho trợ lý, giải thích vì sao câu trả lời khác nhau.
2. Tính compute train bằng tay theo C ≈ 6·N·D. Ví dụ: N = 10⁷ tham số, D = 2·10⁸ token cho C ≈ 1,2·10¹⁶ FLOPs. Đổi C ra thời gian train khi biết token/giây.
3. Nói được Kaplan 2020 và Chinchilla 2022 khác nhau ở đâu về cách chia compute giữa N và D. Dùng quy tắc khoảng 20 token cho mỗi tham số của Chinchilla để ước lượng D cho một model.
4. Lab 6: train 4 cỡ model, vẽ val loss theo compute trên trục log, chỉ ra cỡ nào cho loss thấp nhất ở mỗi mức compute.
5. Lab 7: bật lần lượt từng tối ưu, ghi token/giây và MFU trước và sau mỗi bước vào một bảng. Giải thích được vì sao mỗi tối ưu giúp, hoặc vì sao nó không giúp trên máy của bạn.
6. Giải thích gradient accumulation và activation checkpointing đổi cái gì lấy cái gì, và khi nào cần chúng trên card 8 GB.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| GPT khoảng 10M tham số, `model.py`, `GPTConfig` | Tuần 10, Bài giảng 1 | Lab 6 đổi `n_layer`, `n_embd` để tạo 4 cỡ; Lab 7 tăng tốc chính model này |
| Đếm tham số ≈ 12·L·d² + V·d, FLOPs ≈ 6·N mỗi token | Tuần 10, Bài giảng 1 mục 9 | Tính N và C = 6·N·D cho từng cỡ |
| Tokenizer Lab4Tok, `train.bin`, `val.bin`, `meta.json` | Tuần 9 Lab 4, tuần 10 Lab 5 | Dùng lại nguyên, không tokenize lại |
| Vòng lặp train, AdamW, warmup + cosine, bf16 autocast | Tuần 8, tuần 10 Lab 5 | Giữ nguyên vòng lặp, chỉ đổi cỡ model và bật tối ưu |
| Logarit, đọc đồ thị trục log | Toán phổ thông | Đồ thị loss theo compute của Lab 6 |

Tuần này giả định bạn đã qua cổng 2. Nếu Lab 5 chưa chạy được, làm cho xong trước buổi 2, vì Lab 6 và Lab 7 đều chạy trên đúng dữ liệu và code đó.

### Bản đồ khái niệm

| Khái niệm tuần này | Nối từ tuần 10 | Dùng lại ở tuần 12 (kiến trúc hiện đại, inference) và sau |
| --- | --- | --- |
| Pretraining → base model → trợ lý | GPT của Lab 5 là một base model nhỏ | Phân biệt model base và model chat khi chạy model mở; fine-tune sau này |
| Dữ liệu pretraining | Lab 5: lọc và tokenize Wikipedia | Đọc model card: model được train bao nhiêu token, trên dữ liệu gì |
| Scaling laws (Kaplan 2020, Chinchilla 2022) | Đường loss của Lab 5 | Hiểu vì sao model nhỏ hiện nay được train trên rất nhiều token |
| C ≈ 6·N·D, ngân sách compute | 6·N FLOPs mỗi token khi train | Inference tốn khoảng 2·N FLOPs mỗi token |
| TF32, bf16, autocast | bf16 autocast trong Lab 5 | Số thực độ chính xác thấp, lượng tử hoá khi inference |
| `torch.compile` | Vòng lặp train của Lab 5 | Tăng tốc sinh văn bản |
| SDPA / FlashAttention | Nhánh `use_flash` của `CausalSelfAttention` | KV cache, GQA, ngữ cảnh dài |
| Gradient accumulation | Batch size của Lab 5 | Fine-tune trên card 8 GB |
| Activation checkpointing | VRAM khi tăng `block_size` | Fine-tune model lớn hơn trên card 8 GB |
| Token/giây, MFU | Thời gian train Lab 5 | Đo token/giây khi sinh văn bản |

### Lịch bốn buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bức tranh LLM: ba giai đoạn, dữ liệu pretraining, Kaplan và Chinchilla, C ≈ 6·N·D. Chọn 4 cỡ model cho Lab 6 và tính N, D, C cho từng cỡ | MacBook | Bài giảng 1 | Bảng 4 cỡ: cấu hình, N, D, C, thời gian dự kiến | 3 |
| 2 | Lab 6: train 4 cỡ trên cùng dữ liệu, log val loss. Vẽ loss theo compute, đọc xem cỡ nào tốt nhất ở mỗi mức compute | PC (train), MacBook (vẽ đồ thị) | Hướng dẫn lab, phần Lab 6 | Log 4 lần chạy, đồ thị loss theo compute, 3–5 câu nhận xét | 3 |
| 3 | Bài giảng 2. Lab 7 phần đầu: đo baseline token/giây và MFU, rồi bật TF32/bf16 autocast và SDPA | PC | Bài giảng 2 + Hướng dẫn lab, phần Lab 7 | Bảng tốc độ với baseline và 2 dòng đầu | 3 |
| 4 | Lab 7 phần sau: `torch.compile`, gradient accumulation, activation checkpointing. Làm bài tập và câu hỏi tự kiểm tra, viết README | PC (lab), MacBook (bài tập) | Hướng dẫn lab + mục Bài tập + Câu hỏi tự kiểm tra | Bảng tốc độ đầy đủ, README | 3 |

Mẹo phân bổ: buổi 2 nên khởi động lần chạy lớn nhất trước, vì nó lâu nhất, rồi xem log các lần nhỏ trong lúc chờ. Trước buổi 2, kiểm tra trên PC rằng `torch.cuda.get_device_capability()` trả về `(12, 0)` và PyTorch là bản ≥ 2.11 dựng với CUDA 13. Kernel cho Blackwell sm\_120 cần tối thiểu PyTorch 2.7 dựng với CUDA 12.8; bản cũ hơn không chạy được. Số đo chính của Lab 7 lấy trên PC (bản Mac ở Bước 4 chỉ để chạy thử): so sánh token/giây và MFU giữa CUDA và MPS không có ý nghĩa, vì phần cứng và kernel khác nhau.

### Sản phẩm nộp cuối tuần

- Bảng 4 cỡ model với N, D, C tính bằng tay, đặt cạnh N đếm bằng code.
- Log 4 lần chạy của Lab 6 và đồ thị val loss theo compute (trục log), kèm vài câu nhận xét.
- Bảng tốc độ của Lab 7: mỗi dòng là một tối ưu, có token/giây, MFU, VRAM đỉnh, và loss sau cùng số bước để chắc tối ưu không làm hỏng việc học.
- README cho Lab 6 và Lab 7, đã commit lên repo.
- Lời giải bài tập và đáp án câu hỏi tự kiểm tra, tự chấm.

## Bài giảng 1 — Bức tranh LLM và scaling laws

Mục tiêu: sau bài này bạn tính được một lần train tốn bao nhiêu FLOPs và bao nhiêu giờ GPU, đọc được hai bài báo scaling laws (Kaplan 2020, Chinchilla 2022), và tự trả lời câu hỏi "có C FLOPs thì nên train model bao to, trên bao nhiêu token". Ký hiệu dùng suốt bài: N = số tham số, D = số token train, C = tổng FLOPs train, L = loss (cross-entropy, đơn vị nat). Model mẫu là GPT của Lab 5 tuần 10: N = 13.884.672 (không tính embedding 10.640.640, gồm 6 Block 10.639.872 cộng ln\_f 768), train 4000 bước × 64 × 256 = 65.536.000 token.

### 1. Ba giai đoạn: pretraining → base model → trợ lý

**Vì sao cần:** GPT bạn train ở Lab 5 không trả lời câu hỏi, nó chỉ viết tiếp. ChatGPT hay Claude trả lời được vì sau pretraining còn hai bước nữa. Biết bước nào làm gì thì bạn biết tiền và dữ liệu nằm ở đâu: gần như toàn bộ FLOPs nằm ở pretraining, nên mọi phần sau của bài (6ND, scaling laws) nói về giai đoạn này.

**Trực giác:** ba giai đoạn giống đào tạo một nhân viên.

1. **Pretraining:** cho đọc gần hết thư viện (hàng nghìn tỷ token web, sách, code) với một nhiệm vụ duy nhất: đoán token tiếp theo. Kết quả là **base model**: biết rất nhiều, nhưng chỉ biết "viết tiếp cho giống văn bản trên mạng".
2. **SFT (supervised fine-tuning):** cho xem vài chục nghìn mẫu hội thoại người viết sẵn theo khuôn "câu hỏi → câu trả lời tốt". Model học **định dạng** của một trợ lý.
3. **RLHF / RL:** người (hoặc model chấm điểm) xếp hạng các câu trả lời, model được chỉnh để ra câu được ưa hơn. Kết quả là **trợ lý** (chat model).

Base model khác chatbot ở chỗ: hỏi base model "Thủ đô của Pháp là gì?", nó thường viết tiếp thêm câu hỏi khác, vì trên web câu hỏi hay đứng thành danh sách (đề thi, FAQ). Nó không "cứng đầu", nó chỉ đang làm đúng việc được train: viết tiếp văn bản có xác suất cao.

**Ví dụ số tính tay:** InstructGPT ([Ouyang và cộng sự 2022](https://arxiv.org/abs/2203.02155)) báo cáo rằng người chấm ưa câu trả lời của model InstructGPT 1,3 tỷ tham số hơn GPT-3 175 tỷ tham số. Tỉ lệ tham số là 175 / 1,3 ≈ 135 lần. Nghĩa là: với việc trò chuyện, hai bước sau pretraining quan trọng hơn cỡ model gấp hơn 100 lần. Nhưng kiến thức bên trong vẫn đến từ pretraining; SFT/RLHF chủ yếu dạy cách dùng kiến thức đó.

**Công thức:** cả ba giai đoạn đều tối thiểu hoá cùng một loại loss (cross-entropy trên token), chỉ khác dữ liệu và token nào được tính loss.

```latex
\text{Pretrain: } \mathcal{L} = -\frac{1}{D}\sum_{t=1}^{D} \log p_\theta(x_t \mid x_{<t}) \qquad \text{SFT: } \mathcal{L} = -\frac{1}{|\text{đáp}|}\sum_{t \in \text{đáp}} \log p_\theta(x_t \mid x_{<t})
```

SFT thường chỉ tính loss trên phần câu trả lời; phần câu hỏi chỉ làm ngữ cảnh. RLHF dùng mục tiêu khác (tối đa hoá điểm thưởng), sẽ học ở Chặng sau.

**Code** (python thuần, một "base model" đồ chơi kiểu bigram: đếm từ nào hay đứng sau từ nào):

```python
# base model "đồ chơi": bigram mức từ, chỉ biết đoán từ tiếp theo
from collections import Counter, defaultdict

# "dữ liệu pretraining": một trang web liệt kê câu hỏi ôn tập (không có câu trả lời)
web = ("câu 1 : thủ đô của pháp là gì ? "
       "câu 2 : thủ đô của ý là gì ? "
       "câu 3 : thủ đô của đức là gì ? ").split()

# "dữ liệu SFT": vài cặp hỏi-đáp theo khuôn <hỏi> ... <đáp> ...
sft = ("<hỏi> thủ đô của pháp là gì ? <đáp> pa-ri . <hết> "
       "<hỏi> thủ đô của ý là gì ? <đáp> rô-ma . <hết> ").split()

def train(tokens):
    nxt = defaultdict(Counter)
    for a, b in zip(tokens, tokens[1:]):
        nxt[a][b] += 1
    return nxt

def generate(model, prompt, n=8):
    out = prompt.split()
    for _ in range(n):
        if out[-1] not in model or out[-1] == "<hết>":
            break
        out.append(model[out[-1]].most_common(1)[0][0])   # greedy
    return " ".join(out)

base = train(web)              # giai đoạn 1: pretraining
chat = train(web + sft * 3)    # giai đoạn 2: thêm SFT (lặp 3 lần cho "đậm")

print("BASE :", generate(base, "thủ đô của pháp là gì ?"))
print("CHAT :", generate(chat, "<hỏi> thủ đô của pháp là gì ? <đáp>"))
```

Kết quả thật:

```bash
BASE : thủ đô của pháp là gì ? câu 1 : thủ đô của pháp là
CHAT : <hỏi> thủ đô của pháp là gì ? <đáp> pa-ri . <hết>
```

Base model viết tiếp "câu 1 : ..." vì trong dữ liệu, sau dấu "?" là một câu hỏi mới. Sau SFT, model gặp token `<đáp>` thì viết câu trả lời rồi `<hết>`. Lưu ý trung thực: bigram không "biết" Pháp; "pa-ri" thắng "rô-ma" chỉ vì hoà số đếm và `Counter` chọn cái gặp trước. Điều đồ chơi này minh hoạ là **định dạng**, không phải kiến thức.

**Liên hệ LLM:** token `<hỏi>`, `<đáp>`, `<hết>` ở trên chính là ý tưởng của chat template (`<|im_start|>`, `<|start_header_id|>`... trong file `tokenizer_config.json` của các model mở). Khi bạn tải một model trên Hugging Face, tên có đuôi `-Instruct` hoặc `-Chat` là trợ lý; không có đuôi thường là base model. Dùng base model với khuôn chat sẽ cho kết quả lộn xộn, và ngược lại.

### 2. Dữ liệu pretraining: crawl, lọc, khử trùng lặp, trộn nguồn

**Vì sao cần:** model chỉ giỏi được những gì nó đã đọc. Ở tuần 10 bạn đã làm sạch Wikipedia tiếng Việt (khoảng 15 triệu token). Các lab làm đúng việc đó nhưng trên hàng chục nghìn tỷ token, và phần lớn đến từ web. Chất lượng lọc quyết định một token dữ liệu "đáng" bao nhiêu FLOPs.

**Trực giác:** Common Crawl là một tổ chức phi lợi nhuận định kỳ tải về hàng tỷ trang web và công bố miễn phí dưới dạng các "dump" (bản chụp). Dữ liệu thô gồm HTML, menu, quảng cáo, trang trùng nhau, spam. Quy trình chung gồm năm bước:

1. **Lọc URL:** bỏ trang độc hại, người lớn theo danh sách chặn.
2. **Trích chữ:** bóc HTML lấy phần văn bản chính.
3. **Lọc ngôn ngữ và chất lượng:** giữ đúng ngôn ngữ, bỏ trang lặp từ, quá ngắn, toàn danh sách.
4. **Khử trùng lặp:** bỏ bản sao y hệt và gần giống (MinHash).
5. **Trộn nguồn:** ghép web với sách, bài báo khoa học, code, Wikipedia theo trọng số được chọn.

**Thông tin thật về ba bộ dữ liệu mở** (đã mở từng trang ngày 21/10/2026):

| Bộ dữ liệu | Cỡ | Nguồn và cách làm |
| --- | --- | --- |
| [FineWeb (Hugging Face)](https://huggingface.co/datasets/HuggingFaceFW/fineweb) | hơn 18,5 nghìn tỷ token (ban đầu 15 nghìn tỷ), đếm bằng tokenizer GPT-2 | Common Crawl, tiếng Anh; fastText giữ trang có điểm tiếng Anh ≥ 0,65; bộ lọc Gopher và C4; MinHash 5-gram, khử trùng từng dump riêng; ẩn email và IP |
| [The Pile (EleutherAI)](https://arxiv.org/abs/2101.00027) | 825 GiB văn bản tiếng Anh | trộn 22 tập con: web lọc, sách, bài báo khoa học, code, pháp lý... |
| [RedPajama-V2 (Together)](https://github.com/togethercomputer/RedPajama-Data) | khoảng 30 nghìn tỷ token sau khử trùng (phần head\_middle ước tính 30,4T) | 84 snapshot Common Crawl, 5 ngôn ngữ (Anh, Đức, Pháp, Ý, Tây Ban Nha); kèm tín hiệu chất lượng để người dùng tự lọc |

FineWeb ghi các thí nghiệm của họ thấy khử trùng từng dump riêng cho kết quả tốt hơn khử trùng gộp mọi dump. RedPajama-V2 không lọc sẵn mà gắn điểm, để mỗi nhóm tự chọn ngưỡng.

**Ví dụ số tính tay:** lọc "tỉ lệ từ khác nhau" trên câu `Click here click here click here click here`: 8 từ, chỉ 2 từ khác nhau (click, here), tỉ lệ 2 / 8 = 0,25. Ngưỡng 0,5 → loại. Câu về phở có 12 từ, 12 từ khác nhau, tỉ lệ 1,0 → giữ. Khử gần trùng: cắt mỗi văn bản thành tập các cụm 5 ký tự liên tiếp, rồi đo độ trùng Jaccard = (số cụm chung) / (số cụm của cả hai). Hai câu chỉ khác đuôi "!!! Mua ngay" có J ≈ 0,78; câu về Hà Nội và câu về phở có J = 0.

**Công thức:**

```latex
J(A, B) = \frac{|A \cap B|}{|A \cup B|} \qquad \Pr\big[\min h(A) = \min h(B)\big] = J(A, B)
```

Vế phải là mẹo của MinHash: với một hàm băm ngẫu nhiên h, xác suất hai tập có cùng giá trị băm nhỏ nhất đúng bằng J. Dùng vài chục hàm băm (FineWeb dùng 14 nhóm × 8 hàm) là ước lượng được J mà không phải so từng cặp trong hàng tỷ văn bản. Code dưới đây tính J trực tiếp vì chỉ có 5 văn bản.

**Code** (python thuần, đủ bốn bước lọc, khử trùng chính xác, khử gần trùng, trộn):

```python
import hashlib, random

docs = [
    "Hà Nội là thủ đô của Việt Nam, nằm bên bờ sông Hồng.",
    "Hà Nội là thủ đô của Việt Nam, nằm bên bờ sông Hồng.",          # trùng y hệt
    "Hà Nội là thủ đô của Việt Nam, nằm bên bờ sông Hồng!!! Mua ngay", # gần trùng
    "Click here click here click here click here",                     # rác lặp
    "Phở là món ăn truyền thống, nước dùng ninh từ xương bò.",
]

# 1) lọc chất lượng kiểu Gopher: bỏ văn bản có quá ít từ khác nhau
def pass_quality(t, min_unique_ratio=0.5):
    w = t.lower().split()
    return len(set(w)) / len(w) >= min_unique_ratio

# 2) khử trùng lặp chính xác: băm cả văn bản
def exact_key(t):
    return hashlib.md5(t.encode()).hexdigest()

# 3) khử gần trùng: Jaccard trên tập 5-gram ký tự
def shingles(t, n=5):
    t = t.lower()
    return {t[i:i + n] for i in range(len(t) - n + 1)}

def jaccard(a, b):
    return len(a & b) / len(a | b)

kept, seen = [], set()
for t in docs:
    if not pass_quality(t):
        print("loai (chat luong):", t[:30]); continue
    k = exact_key(t)
    if k in seen:
        print("loai (trung y het):", t[:30]); continue
    sims = [jaccard(shingles(t), shingles(u)) for u in kept]
    if sims and max(sims) >= 0.7:
        print(f"loai (gan trung, J={max(sims):.2f}):", t[:30]); continue
    seen.add(k); kept.append(t)
print("giu lai", len(kept), "/", len(docs))

# 4) trộn nguồn theo trọng số (web 70%, sach 20%, code 10%)
random.seed(0)
mix = {"web": 0.7, "sach": 0.2, "code": 0.1}
picks = random.choices(list(mix), weights=list(mix.values()), k=10_000)
print({k: picks.count(k) for k in mix})
```

Kết quả thật:

```bash
loai (trung y het): Hà Nội là thủ đô của Việt Nam,
loai (gan trung, J=0.78): Hà Nội là thủ đô của Việt Nam,
loai (chat luong): Click here click here click he
giu lai 2 / 5
{'web': 6998, 'sach': 2045, 'code': 957}
```

Ngưỡng là lựa chọn có hậu quả: lúc đầu mình đặt 0,8 thì câu "Mua ngay" (J = 0,78) lọt qua; hạ xuống 0,7 mới bắt được. Ngưỡng quá thấp thì xóa nhầm hai bài khác nhau cùng dùng một đoạn mở đầu. Phần trộn cho 6998 / 2045 / 957 trên 10.000, sát 70/20/10.

**Liên hệ LLM:** trọng số trộn là một trong những bí mật công nghệ mà các lab ít công bố. Bản tin Llama 3 chỉ nói dữ liệu "hơn 15T token, từ nguồn công khai" ([Meta](https://ai.meta.com/blog/meta-llama-3/)). Để ý cả FineWeb lẫn The Pile đều chỉ giữ tiếng Anh, còn RedPajama-V2 có năm thứ tiếng châu Âu; không bộ nào ở trên có tiếng Việt. Muốn model giỏi tiếng Việt thì phải tự gom và làm sạch dữ liệu tiếng Việt, đúng việc Lab 4–5 đã làm ở quy mô nhỏ.

### 3. Đếm FLOPs: C ≈ 6ND

**Vì sao cần:** FLOPs (số phép tính số thực) là "đơn vị tiền tệ" của việc train. Biết C là biết trước cần bao nhiêu giờ GPU, tốn bao nhiêu điện, mà chưa cần chạy dòng code nào. Scaling laws ở mục 4–6 cũng viết theo C.

**Trực giác:** mỗi tham số là một trọng số trong phép nhân ma trận. Với mỗi token đi qua, nó gây ra một phép nhân và một phép cộng: **2 FLOPs khi forward**. Backward phải tính hai thứ: gradient theo input (để truyền ngược về lớp trước) và gradient theo trọng số (để cập nhật). Mỗi thứ là một phép nhân ma trận cùng cỡ với forward: **4 FLOPs khi backward**. Cộng lại 2 + 4 = 6 FLOPs cho mỗi tham số, mỗi token. Kaplan và cộng sự dùng đúng ước lượng này: "C ≈ 6N FLOPs cho mỗi token train" ([arXiv 2001.08361](https://arxiv.org/abs/2001.08361), mục 2.1).

**Ví dụ số tính tay:** một lớp Linear 3 → 2 (N = 6 trọng số, không bias), batch 4 token (D = 4).

1. Forward Y = X W: Y có 4 × 2 = 8 phần tử, mỗi phần tử cần 3 nhân + 3 cộng = 6 FLOPs. Tổng 48 = 2 · 6 · 4.
2. Backward dX = dY Wᵀ: 4 × 3 = 12 phần tử × (2 nhân + 2 cộng) = 48. dW = Xᵀ dY: 3 × 2 = 6 phần tử × (4 nhân + 4 cộng) = 48. Tổng 96 = 4 · 6 · 4.
3. Cả bước: 144 = 6 · N · D.

Áp vào Lab 5: N = 13.884.672, D = 65.536.000. C = 6 × 13.884.672 × 65.536.000 ≈ 5,46 × 10¹⁵ FLOPs. Phần attention (QKᵀ và nhân với V, không có tham số nên không nằm trong 6N) thêm 12 · L · T · d · D = 12 × 6 × 256 × 384 × 65.536.000 ≈ 4,64 × 10¹⁴, khoảng 8,5%. Tổng ≈ 5,92 × 10¹⁵, đúng con số đã gặp ở bài tập tuần 10.

**RTX 5060 nhanh cỡ nào?** [Trang sản phẩm NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/) chỉ ghi 614 "AI TOPS", 3.840 CUDA core, xung boost 2,50 GHz, 8 GB GDDR7, 145 W; không ghi TFLOPS bf16. [Flopper.io](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb) ghi BF16 dense 38 TFLOPS và FP4 có sparsity 2:4 là 614 TFLOPS (khớp "614 AI TOPS"). Suy từ whitepaper Blackwell (30 SM × 512 FLOP/chu kỳ/SM như 5070 × 2,50 GHz) ra 38,4 TFLOPS, và 614 ≈ 16 × 38,4. Các số này không phải NVIDIA công bố, nên bài này coi đỉnh bf16 là **khoảng 38,4 TFLOPS dense (ước lượng)**; bảng nguồn ở Bài giảng 2 mục 9. Model thật không bao giờ chạy đạt đỉnh; tỉ lệ đạt được gọi là MFU (model FLOPs utilization), sẽ đo ở Bài giảng 2. Model 14 triệu tham số có ma trận bé, nên MFU 10–30% là giả định hợp lý để ước tính.

**Công thức:**

```latex
C \approx \underbrace{2ND}_{\text{forward}} + \underbrace{4ND}_{\text{backward}} = 6ND \qquad t = \frac{C}{\text{đỉnh FLOP/s} \times \text{MFU}}
```

**Code** (numpy, đếm FLOPs lớp Linear rồi áp cho Lab 5, GPT-3, Llama 3 8B):

```python
import numpy as np

# (a) đếm FLOPs của một lớp Linear: X (B, a) @ W (a, b)
B, a, b = 4, 3, 2
X, W = np.random.randn(B, a), np.random.randn(a, b)
Y = X @ W                      # forward: mỗi phần tử Y cần a nhân + a cộng
dY = np.ones_like(Y)           # gradient giả từ lớp sau
dX = dY @ W.T                  # backward 1: gradient theo input  (B, a)
dW = X.T @ dY                  # backward 2: gradient theo trọng số (a, b)
fwd = 2 * B * a * b
bwd = 2 * B * b * a + 2 * a * B * b
print(f"tham so={a*b}, token={B}: forward={fwd} = 2*N*D, backward={bwd} = 4*N*D, "
      f"tong={fwd+bwd} = 6*N*D")

# (b) Lab 5 tuần 10
N_all, N_body = 13_884_672, 10_640_640
D = 4000 * 64 * 256
for name, N in [("N tong", N_all), ("N than", N_body)]:
    print(f"{name}: C = 6ND = {6*N*D:.3e} FLOPs")
L, T, d = 6, 256, 384
C_att = 12 * L * T * d * D     # phần attention (QK^T và AV), không nằm trong 6N
C = 6 * N_all * D + C_att
print(f"attention them {C_att:.2e}  -> tong {C:.3e}")

# (c) thời gian trên RTX 5060: đỉnh lý thuyết x MFU
for peak, label in [(38.4e12, "38,4 TFLOPS")]:
    for mfu in (0.1, 0.3):
        sec = C / (peak * mfu)
        print(f"dinh {label}, MFU {mfu:.0%}: {sec/60:5.1f} phut")

# (d) quy mô thật: GPT-3 và Llama 3 8B
for name, N, D in [("GPT-3 175B, 300B tok", 175e9, 300e9),
                   ("Llama 3 8B, 15T tok", 8e9, 15e12)]:
    C = 6 * N * D
    gpu_years = C / (38.4e12 * 0.3) / 3600 / 24 / 365
    print(f"{name}: C = {C:.2e}; tren 1 RTX 5060 (38,4 TFLOPS, MFU 30%) ~ {gpu_years:,.0f} nam")
```

Kết quả thật:

```bash
tham so=6, token=4: forward=48 = 2*N*D, backward=96 = 4*N*D, tong=144 = 6*N*D
N tong: C = 6ND = 5.460e+15 FLOPs
N than: C = 6ND = 4.184e+15 FLOPs
attention them 4.64e+14  -> tong 5.924e+15
dinh 38,4 TFLOPS, MFU 10%:  25.7 phut
dinh 38,4 TFLOPS, MFU 30%:   8.6 phut
GPT-3 175B, 300B tok: C = 3.15e+23; tren 1 RTX 5060 (38,4 TFLOPS, MFU 30%) ~ 867 nam
Llama 3 8B, 15T tok: C = 7.20e+23; tren 1 RTX 5060 (38,4 TFLOPS, MFU 30%) ~ 1,982 nam
```

Khoảng 9–26 phút, cùng cỡ ước tính "5–25 phút" của tuần 10. Khi chạy Lab 7, lấy `tok_per_s` thật trong `train_log.csv` nhân 6N là ra FLOP/s thật, chia cho đỉnh là ra MFU của bạn. Hai số GPT-3 (175 tỷ tham số, 300 tỷ token, theo Bảng 1 bài Chinchilla) và Llama 3 8B (lấy tròn N = 8 tỷ, 15T token theo [Meta](https://ai.meta.com/blog/meta-llama-3/)) chỉ là phép nhân 6ND; thời gian quy ra RTX 5060 là ước lượng.

**Liên hệ LLM:** các lab lập ngân sách theo đúng phép tính này: chọn N và D, nhân 6, chia cho (số GPU × đỉnh × MFU). Con số "gần 2000 năm trên một card chơi game" giải thích vì sao model cỡ Llama 3 được train trên hàng nghìn GPU trung tâm dữ liệu cùng lúc. Phép tính này không tính các lần thí nghiệm hỏng, đánh giá và chạy lại, nên chi phí thật của cả dự án lớn hơn.

### 4. Scaling laws của Kaplan (2020): loss là luật lũy thừa

**Vì sao cần:** train một model lớn tốn hàng triệu đô la, không ai dám "thử cho biết". Cần một cách đoán trước loss của model lớn từ vài model nhỏ rẻ tiền. [Kaplan và cộng sự (OpenAI, 2020)](https://arxiv.org/abs/2001.08361) cho thấy điều đó làm được, vì loss đi theo một quy luật rất đều.

**Trực giác:** họ train rất nhiều Transformer, từ 768 đến 1,5 tỷ tham số (không tính embedding), trên 22 triệu đến 23 tỷ token. Khi vẽ loss theo N, D hoặc C trên trục log-log, điểm xếp thành đường thẳng. Đường thẳng trên log-log nghĩa là **luật lũy thừa**: mỗi lần nhân N lên 10, loss bị nhân với cùng một hệ số cố định, dù bạn đang ở 10 triệu hay 1 tỷ. Bài báo còn thấy chi tiết kiến trúc (sâu hay rộng) ít quan trọng trong một khoảng rộng; cỡ mới là thứ quyết định. Lưu ý: Kaplan đếm N **không tính embedding**, xấp xỉ 12 · L · d². Với Lab 5, N theo cách đếm này là 10.640.640 (6 Block cộng ln\_f).

**Ví dụ số tính tay** (hệ số ở công thức bên dưới):

1. N = 10⁷: L = (8,8 × 10¹³ / 10⁷)^0,076 = (8,8 × 10⁶)^0,076. ln(8,8 × 10⁶) ≈ 15,99; nhân 0,076 ≈ 1,215; e^1,215 ≈ 3,37 nat.
2. N = 10⁸: hệ số mỗi lần ×10 là 10^(−0,076) ≈ 0,839, nên L ≈ 3,37 × 0,839 ≈ 2,83.
3. Muốn loss giảm một nửa bằng cách tăng N: cần N tăng 2^(1/0,076) ≈ 9000 lần. Số mũ nhỏ nghĩa là lợi ích đều nhưng rất đắt.

**Công thức** (Kaplan mục 1.2 và công thức 1.5; L tính bằng nat/token trên tập WebText2 của họ, C tính bằng PF-day = 10¹⁵ × 86.400 FLOPs):

```latex
L(N) = \left(\frac{N_c}{N}\right)^{\alpha_N},\ \alpha_N \approx 0{,}076,\ N_c \approx 8{,}8\times10^{13} \qquad L(D) = \left(\frac{D_c}{D}\right)^{\alpha_D},\ \alpha_D \approx 0{,}095,\ D_c \approx 5{,}4\times10^{13}
```

```latex
L(C_{\min}) = \left(\frac{C_c^{\min}}{C_{\min}}\right)^{\alpha_C^{\min}},\ \alpha_C^{\min} \approx 0{,}050,\ C_c^{\min} \approx 3{,}1\times10^{8} \qquad L(N, D) = \left[\left(\frac{N_c}{N}\right)^{\alpha_N/\alpha_D} + \frac{D_c}{D}\right]^{\alpha_D}
```

L(N) là loss khi dữ liệu không giới hạn; L(D) là khi model đủ lớn và dừng sớm đúng lúc; L(C\_min) là khi ngân sách C được chia tối ưu. L(N, D) ghép hai cái đầu và cho biết model bị overfit bao nhiêu khi dữ liệu ít. Bài báo còn ghi giá trị số mũ C hơi khác ở chỗ khác (0,054 và 0,052): đây là số fit, không phải hằng số vật lý.

**Code** (numpy):

```python
import numpy as np

# Hệ số Kaplan et al. 2020, mục 1.2 (loss tính bằng nat/token trên WebText2)
aN, Nc = 0.076, 8.8e13      # N: tham số KHÔNG tính embedding
aD, Dc = 0.095, 5.4e13      # D: token
aC, Cc = 0.050, 3.1e8       # C: PF-day (1 PF-day = 1e15 * 86400 FLOPs)

L_N = lambda N: (Nc / N) ** aN
L_D = lambda D: (Dc / D) ** aD
L_C = lambda C_pfday: (Cc / C_pfday) ** aC
L_ND = lambda N, D: ((Nc / N) ** (aN / aD) + Dc / D) ** aD   # công thức 1.5

print("moi lan N x10, loss nhan voi", round(10 ** -aN, 3))
print("moi lan D x10, loss nhan voi", round(10 ** -aD, 3))
print("moi lan C x10, loss nhan voi", round(10 ** -aC, 3))

for N in [1e7, 1e8, 1e9, 1e10]:
    print(f"N = {N:.0e}: L(N) = {L_N(N):.3f}")

N5 = 10_640_640                 # Lab 5: phần thân
D5 = 14_800_000                 # Lab 5: CỠ tập train (L(N,D) giả định train tới hội tụ trên D)
print(f"Lab 5: L(N) = {L_N(N5):.3f}, L(N,D) = {L_ND(N5, D5):.3f}  (phat do du lieu it)")
C5 = 6 * N5 * 65_536_000 / (1e15 * 86400)   # compute: token ĐÃ THẤY (4,4 lượt)
print(f"Lab 5: C = {C5:.2e} PF-day -> L(C) = {L_C(C5):.3f}")
```

Kết quả thật:

```bash
moi lan N x10, loss nhan voi 0.839
moi lan D x10, loss nhan voi 0.804
moi lan C x10, loss nhan voi 0.891
N = 1e+07: L(N) = 3.371
N = 1e+08: L(N) = 2.830
N = 1e+09: L(N) = 2.376
N = 1e+10: L(N) = 1.994
Lab 5: L(N) = 3.355, L(N,D) = 4.237  (phat do du lieu it)
Lab 5: C = 4.84e-05 PF-day -> L(C) = 4.368
```

Cách đọc: với 14,8 triệu token, phần D\_c / D lớn hơn hẳn phần của N, nên loss dự đoán tăng từ 3,36 lên 4,24: Lab 5 bị giới hạn bởi dữ liệu, đúng kết luận của bài tập tuần 10. Đừng so trực tiếp các số này với val loss của bạn: Kaplan dùng tokenizer và dữ liệu tiếng Anh khác hẳn, nên chỉ **hình dạng** (số mũ) là đáng tin. Cũng để ý L(C) = 4,37 lại lớn hơn L(N, D) = 4,24, dù lý thuyết nói "chia tối ưu" phải tốt nhất. Ba công thức là ba đường fit riêng, với giả định khác nhau (L(N, D) cho phép train nhiều lượt tới hội tụ, tốn hơn C5), và 14,8 triệu token nằm dưới vùng 22 triệu token mà họ đo. Ở rìa vùng đo, các fit không khớp nhau hoàn toàn.

**Liên hệ LLM:** từ luật này Kaplan kết luận: khi có thêm compute, nên đổ phần lớn vào cỡ model, N\_opt ∝ C^0,73, và dừng train sớm trước khi hội tụ. GPT-3 (175 tỷ tham số, chỉ 300 tỷ token) ra đời theo tinh thần đó. Mục 5 cho thấy kết luận này bị sửa lại hai năm sau.

### 5. Chinchilla (2022): chia đều compute, khoảng 20 token cho mỗi tham số

**Vì sao cần:** nếu chia ngân sách sai, bạn trả cùng số tiền mà được model kém hơn. [Hoffmann và cộng sự (DeepMind, 2022)](https://arxiv.org/abs/2203.15556) chỉ ra các model cỡ GPT-3 và Gopher đều **quá to so với số token chúng được train**.

**Trực giác:** Kaplan cố định lịch learning rate cho mọi lần chạy, nên model nhỏ train lâu bị đánh giá thấp. Chinchilla train hơn 400 model (70 triệu đến hơn 16 tỷ tham số, 5 đến 500 tỷ token) và dùng ba cách ước lượng khác nhau. Cả ba cùng một kết luận: khi compute tăng, **N và D phải tăng cùng tốc độ**, mỗi cái khoảng C^0,5. Hệ quả dễ nhớ: model tối ưu cần khoảng 20 token cho mỗi tham số.

**Bổ sung — lịch learning rate là chỗ khác nhau then chốt.** Bài [Chinchilla](https://arxiv.org/abs/2203.15556) (mục 2) ghi rằng Kaplan dùng một số token train và một lịch learning rate cố định cho mọi model, với cosine kéo tới 130 tỷ token. Lần chạy nào ngắn hơn lịch thì bị dừng khi lr còn cao. Tính tay với lịch warmup 200 bước rồi cosine từ 1e-3 xuống 1e-4 (công thức lịch lr của Lab 5): nếu lịch đặt cho 10.000 bước mà chỉ chạy 4.000 bước, ở bước cuối lr = 1e-4 + 0,5 × 9e-4 × (1 + cos(π × 3800 / 9800)) ≈ 7,05e-4, gấp 7 lần mức 1e-4 mà một lịch đúng 4.000 bước đã hạ xuống. Model chưa kịp "đậu" vào đáy nên loss đo được cao hơn khả năng thật của nó. Chinchilla chọn chu kỳ cosine giảm 10 lần trong khoảng D token, và Hình A1 của bài cho thấy khi chu kỳ dài hơn số bước train quá 25% thì kết quả kém đi.

| Cách ước lượng | a (N\_opt ∝ C^a) | b (D\_opt ∝ C^b) |
| --- | --- | --- |
| 1. Min trên các đường train | 0,50 | 0,50 |
| 2. IsoFLOP profiles | 0,49 | 0,51 |
| 3. Fit hàm loss tham số hoá | 0,46 | 0,54 |
| Kaplan và cộng sự (2020) | 0,73 | 0,27 |

Nguồn: Bảng 2 của [bài Chinchilla](https://arxiv.org/abs/2203.15556). Dòng con số "400 model, 70M–16B, 5–500B token" lấy từ tóm tắt của bài.

**Ví dụ số tính tay: Gopher và Chinchilla.** Hai model cùng ngân sách compute (bài báo tính khoảng 5,76 × 10²³ FLOPs).

1. Gopher: N = 280 tỷ, D = 300 tỷ. D/N ≈ 1,1 token mỗi tham số. 6ND = 6 × 2,8 × 10¹¹ × 3 × 10¹¹ ≈ 5,0 × 10²³.
2. Chinchilla: N = 70 tỷ (nhỏ hơn 4 lần), D = 1.400 tỷ (nhiều hơn 4,7 lần). D/N = 20. 6ND = 6 × 7 × 10¹⁰ × 1,4 × 10¹² ≈ 5,9 × 10²³.
3. Kết quả thật: Chinchilla đạt 67,6% trên MMLU (5-shot, mục 4.2.2 và Bảng 6; tóm tắt của bài làm tròn thành 67,5%), Gopher 60,0%. Model nhỏ hơn 4 lần thắng 7,6 điểm, và còn rẻ hơn 4 lần mỗi lần sinh token.

6ND cho hai số lệch nhau khoảng 17% vì đây là xấp xỉ; bài báo đếm FLOPs chi tiết hơn và ghi rằng sai khác với 6ND "rất nhỏ, không ảnh hưởng phân tích".

**Công thức** (Approach 3; N là tổng tham số, D là token):

```latex
L(N, D) = E + \frac{A}{N^{\alpha}} + \frac{B}{D^{\beta}}, \qquad E = 1{,}69,\ A = 406{,}4,\ B = 410{,}7,\ \alpha = 0{,}34,\ \beta = 0{,}28
```

Ba số hạng có nghĩa rõ ràng. E là loss không thể giảm (entropy tự nhiên của văn bản: có những từ không ai đoán trước được). A/N^α là phần phạt vì model quá nhỏ. B/D^β là phần phạt vì đọc quá ít. Khác Kaplan, công thức này có E, nên trên log-log đường loss **cong dần** và tiệm cận E thay vì đi thẳng xuống 0.

**Code** (python thuần):

```python
# Hoffmann et al. 2022, Approach 3: L(N, D) = E + A/N^alpha + B/D^beta
E, A, B, alpha, beta = 1.69, 406.4, 410.7, 0.34, 0.28

def L(N, D):
    return E + A / N**alpha + B / D**beta

models = {"Gopher": (280e9, 300e9), "Chinchilla": (70e9, 1.4e12)}
for name, (N, D) in models.items():
    print(f"{name:10s} N={N/1e9:.0f}B D={D/1e9:.0f}B D/N={D/N:5.1f} C=6ND={6*N*D:.2e} "
          f"L={L(N, D):.4f} (phan N={A/N**alpha:.3f}, phan D={B/D**beta:.3f})")

# Bảng 3 (Approach 1) của bài báo: số token tối ưu cho từng cỡ model
table3 = [(400e6, 8.0e9), (1e9, 20.2e9), (10e9, 205.1e9), (67e9, 1.5e12),
          (175e9, 3.7e12), (280e9, 5.9e12), (1e12, 21.2e12)]
print("D/N theo Bang 3:", [round(D / N, 1) for N, D in table3])
```

Kết quả thật:

```bash
Gopher     N=280B D=300B D/N=  1.1 C=6ND=5.04e+23 L=1.9933 (phan N=0.052, phan D=0.251)
Chinchilla N=70B D=1400B D/N= 20.0 C=6ND=5.88e+23 L=1.9366 (phan N=0.083, phan D=0.163)
D/N theo Bang 3: [20.0, 20.2, 20.5, 22.4, 21.1, 21.1, 21.2]
```

Đọc phần phạt: ở Gopher, phần D (0,251) lớn gấp 5 phần N (0,052), dấu hiệu "đọc quá ít". Chinchilla chuyển bớt tiền từ N sang D, hai phần gần nhau hơn, tổng loss thấp hơn 0,057 nat. Bảng 3 của bài báo cho D/N khoảng 20–22 ở mọi cỡ, đó là nguồn gốc của quy tắc "20 token mỗi tham số".

**Liên hệ LLM:** sau Chinchilla, các lab ngừng chạy đua số tham số và chuyển sang gom thêm dữ liệu; các bộ như FineWeb, RedPajama-V2 (mục 2) ra đời trong làn sóng đó. Với Lab 5 (13,9 triệu tham số), 20N ≈ 278 triệu token, gấp khoảng 19 lần Wikipedia tiếng Việt bạn có. Lab 6 giữ D cố định cho cả bốn cỡ, nên chỉ cho thấy hướng (biên compute), chưa kiểm được con số 20.

### 6. Bài toán ngân sách: cho C, tìm N và D

**Vì sao cần:** đây là câu hỏi thật mà mỗi nhóm train model phải trả lời trước khi bắt đầu: "ta có X GPU trong Y ngày, vậy train model bao to, trên bao nhiêu token?". Lab 6 của bạn trả lời câu này ở quy mô một card RTX 5060.

**Trực giác:** ngân sách cố định C = 6ND, nên N và D đánh đổi cho nhau: model to gấp đôi thì chỉ đọc được nửa số token. Thay D = C / (6N) vào L(N, D), loss chỉ còn phụ thuộc N. Model quá nhỏ thì phần A/N^α lớn; quá to thì đọc ít, phần B/D^β lớn. Đáy chữ U ở giữa là N tối ưu. Mỗi đường chữ U như vậy (cố định C, đổi N) chính là một "IsoFLOP profile" của Approach 2.

**Lưu ý về hệ số, quan trọng:** năm 2024, [Besiroglu và cộng sự (Epoch AI)](https://arxiv.org/abs/2404.10102) làm lại Approach 3 từ dữ liệu trích từ hình của bài gốc. Họ thấy bộ hệ số gốc (E = 1,69, A = 406,4, B = 410,7, α = 0,34, β = 0,28) không khớp Approach 1 và 2, và suy ra khoảng 70 token mỗi tham số, không phải 20. Bộ hệ số họ fit lại là E = 1,8172, A = 482,01, B = 2085,43, α = 0,3478, β = 0,3658, cho khoảng 20 token mỗi tham số, khớp Chinchilla. Code dưới đây chạy cả hai bộ để bạn thấy khác biệt.

**Ví dụ số tính tay** (bộ Besiroglu, C = 10²¹ FLOPs):

1. Số mũ: a = β / (α + β) = 0,3658 / 0,7136 ≈ 0,513.
2. Hằng số: G = (αA / (βB))^(1/(α+β)) = (167,64 / 762,85)^1,401 = 0,2198^1,401 ≈ 0,120.
3. C / 6 = 1,667 × 10²⁰. (C/6)^0,513: ln(1,667 × 10²⁰) ≈ 46,56; nhân 0,513 ≈ 23,87; e^23,87 ≈ 2,32 × 10¹⁰.
4. N\* = 0,120 × 2,32 × 10¹⁰ ≈ 2,8 tỷ tham số. D\* = C / (6N\*) ≈ 1,667 × 10²⁰ / 2,78 × 10⁹ ≈ 60 tỷ token. D/N ≈ 21,6.

**Công thức** (đặt đạo hàm theo N bằng 0 sau khi thay D = C/(6N)):

```latex
N^*(C) = G\left(\frac{C}{6}\right)^{\frac{\beta}{\alpha+\beta}}, \quad D^*(C) = G^{-1}\left(\frac{C}{6}\right)^{\frac{\alpha}{\alpha+\beta}}, \quad G = \left(\frac{\alpha A}{\beta B}\right)^{\frac{1}{\alpha+\beta}}
```

Khi α ≈ β, cả hai số mũ ≈ 0,5: N và D tăng cùng tốc độ, tỉ lệ D/N gần như không đổi. Khi β < α (bộ gốc), D tăng nhanh hơn N, nên D/N cứ tăng dần theo C.

**Code** (numpy; dò lưới 4001 cỡ model để kiểm tra công thức đóng):

```python
import numpy as np

FITS = {   # L(N, D) = E + A/N^alpha + B/D^beta
    "Hoffmann 2022": dict(E=1.69, A=406.4, B=410.7, alpha=0.34, beta=0.28),
    "Besiroglu 2024": dict(E=1.8172, A=482.01, B=2085.43, alpha=0.3478, beta=0.3658),
}

def L(N, D, E, A, B, alpha, beta):
    return E + A / N**alpha + B / D**beta

def best_grid(C, p):
    N = np.logspace(5, 13, 4001)        # thử 4001 cỡ model từ 1e5 đến 1e13
    D = C / (6 * N)                     # ràng buộc: tiêu hết đúng C FLOPs
    i = np.argmin(L(N, D, **p))
    return N[i]

def best_formula(C, E, A, B, alpha, beta):
    G = (alpha * A / (beta * B)) ** (1 / (alpha + beta))
    a, b = beta / (alpha + beta), alpha / (alpha + beta)
    return G * (C / 6) ** a, (C / 6) ** b / G

for name, p in FITS.items():
    print(f"== {name}: a = {p['beta']/(p['alpha']+p['beta']):.3f}")
    for C in [5.46e15, 1e19, 1e21, 5.76e23]:
        N, D = best_formula(C, **p)
        print(f"  C={C:.2e}: N*={N:.2e} D*={D:.2e} D/N={D/N:5.1f} "
              f"L={L(N, D, **p):.3f} | luoi N={best_grid(C, p):.2e}")

# Lab 5 so với điểm tối ưu cùng compute (bộ hệ số Besiroglu)
p = FITS["Besiroglu 2024"]
N5, D5 = 13_884_672, 65_536_000
N, D = best_formula(6 * N5 * D5, **p)
print(f"Lab 5: L thuc te={L(N5, D5, **p):.3f}, L toi uu={L(N, D, **p):.3f} (N*={N:.2e})")
```

Kết quả thật:

```bash
== Hoffmann 2022: a = 0.452
  C=5.46e+15: N*=7.66e+06 D*=1.19e+08 D/N= 15.5 L=5.797 | luoi N=7.66e+06
  C=1.00e+19: N*=2.28e+08 D*=7.31e+09 D/N= 32.1 L=2.986 | luoi N=2.28e+08
  C=1.00e+21: N*=1.82e+09 D*=9.14e+10 D/N= 50.1 L=2.329 | luoi N=1.83e+09
  C=5.76e+23: N*=3.22e+10 D*=2.98e+12 D/N= 92.6 L=1.931 | luoi N=3.22e+10
== Besiroglu 2024: a = 0.513
  C=5.46e+15: N*=5.57e+06 D*=1.63e+08 D/N= 29.3 L=6.054 | luoi N=5.57e+06
  C=1.00e+19: N*=2.62e+08 D*=6.36e+09 D/N= 24.2 L=2.927 | luoi N=2.62e+08
  C=1.00e+21: N*=2.78e+09 D*=6.00e+10 D/N= 21.6 L=2.306 | luoi N=2.78e+09
  C=5.76e+23: N*=7.22e+10 D*=1.33e+12 D/N= 18.4 L=1.974 | luoi N=7.21e+10
Lab 5: L thuc te=6.282, L toi uu=6.054 (N*=5.57e+06)
```

Cách đọc:

- Công thức đóng và dò lưới cho cùng N\*, nên đạo hàm đúng.
- Ở compute của Gopher (5,76 × 10²³), bộ Besiroglu cho N\* ≈ 72 tỷ, D/N ≈ 18, rất gần Chinchilla thật (70 tỷ, 20). Bộ gốc cho 32 tỷ và D/N ≈ 93, lệch hẳn. Nếu bạn thấy ai dùng bộ hệ số gốc để lập kế hoạch, hãy nhớ lưu ý này.
- Lab 5 với cùng compute lẽ ra nên dùng model \~5,6 triệu tham số trên \~163 triệu token. Nhưng ta chỉ có 14,8 triệu token khác nhau, và công thức giả định mỗi token là mới. Các số loss 6,05–6,28 cũng là ngoại suy xa: Chinchilla đo từ 70 triệu tham số trở lên, trên dữ liệu và tokenizer của DeepMind. Chỉ tin hướng, không tin con số tuyệt đối.

**Liên hệ LLM:** các lab không chép hệ số từ bài báo. Họ train một loạt model nhỏ trên chính dữ liệu và kiến trúc của mình, fit lại E, A, B, α, β, rồi mới ngoại suy lên model lớn. Lab 6 làm bản đơn giản của việc này: fit a và alpha của L = a · N^(−alpha) trên bốn model.

### 7. Vì sao các lab train "quá Chinchilla"

**Vì sao cần:** Llama 3 8B được train trên hơn 15T token, tức khoảng 1.875 token mỗi tham số, gấp gần 100 lần quy tắc 20. Meta viết rõ rằng lượng compute tối ưu Chinchilla cho model 8B tương ứng khoảng 200B token, và cả model 8B lẫn 70B "vẫn tiếp tục cải thiện log-tuyến tính" khi train tới 15T token ([Meta](https://ai.meta.com/blog/meta-llama-3/)). Nếu Chinchilla đúng, sao họ lại "lãng phí"?

**Trực giác:** Chinchilla trả lời câu hỏi "loss thấp nhất cho một ngân sách **train**". Nhưng model được train một lần và phục vụ hàng tỷ lượt hỏi. Mỗi token sinh ra tốn khoảng 2N FLOPs (chỉ forward). Model nhỏ hơn 4 lần thì rẻ hơn 4 lần mỗi token, vừa máy nhỏ hơn, trả lời nhanh hơn. Giống mua xe: xe rẻ nhất lúc mua chưa chắc là xe rẻ nhất sau 10 năm đổ xăng. [Sardana và cộng sự (2023)](https://arxiv.org/abs/2401.00448) đưa chi phí suy luận vào scaling law và kết luận: nếu dự kiến nhu cầu lớn (khoảng 1 tỷ request), nên train model "nhỏ hơn và lâu hơn Chinchilla-optimal". Họ cũng thấy chất lượng vẫn tăng khi tỉ lệ token/tham số lên tới 10.000.

**Ví dụ số tính tay:** giả sử cần phục vụ 10¹⁴ token (con số giả định).

1. Model 8B: suy luận 2 × 8 × 10⁹ × 10¹⁴ = 1,6 × 10²⁴ FLOPs.
2. Model 34B (cùng loss, train kiểu Chinchilla, xem code): suy luận 2 × 3,4 × 10¹⁰ × 10¹⁴ ≈ 6,8 × 10²⁴ FLOPs.
3. Chênh lệch suy luận ≈ 5,2 × 10²⁴, lớn gấp 7 lần toàn bộ chi phí train Llama 3 8B (6 × 8 × 10⁹ × 15 × 10¹² = 7,2 × 10²³). "Train lãng phí" được trả lại nhiều lần lúc phục vụ.

**Công thức:** cố định mức loss mong muốn L\*, tìm N, D rẻ nhất khi tính cả T\_inf token sẽ phục vụ:

```latex
\min_{N, D}\ \underbrace{6ND}_{\text{train}} + \underbrace{2N\,T_{\text{inf}}}_{\text{suy luận}} \quad \text{với}\quad E + \frac{A}{N^{\alpha}} + \frac{B}{D^{\beta}} = L^*
```

**Code** (numpy, bộ hệ số Besiroglu 2024 ở mục 6):

```python
import numpy as np

E, A, B, al, be = 1.8172, 482.01, 2085.43, 0.3478, 0.3658   # Besiroglu 2024
L = lambda N, D: E + A / N**al + B / D**be

# Llama 3 8B: N lấy tròn 8e9, D = 15e12 (Meta)
N0, D0 = 8e9, 15e12
Lt = L(N0, D0)
print(f"Llama 3 8B: D/N = {D0/N0:.0f}, C = {6*N0*D0:.2e}, L du doan = {Lt:.4f}")

# Mọi cặp (N, D) đạt CÙNG loss Lt: giải D theo N
N = np.logspace(np.log10(3e9), np.log10(3e11), 2001)
gap = Lt - E - A / N**al
ok = gap > 0
N, D = N[ok], (B / gap[ok]) ** (1 / be)

for T_inf in [0, 1e12, 1e13, 1e14]:              # số token sẽ phục vụ người dùng
    total = 6 * N * D + 2 * N * T_inf             # train + suy luận (2N FLOPs/token)
    i = np.argmin(total)
    print(f"phuc vu {T_inf:.0e} token: N tot nhat = {N[i]/1e9:5.1f}B, "
          f"D = {D[i]/1e12:5.2f}T, D/N = {D[i]/N[i]:6.0f}, tong C = {total[i]:.2e}")
```

Kết quả thật:

```bash
Llama 3 8B: D/N = 1875, C = 7.20e+23, L du doan = 2.0221
phuc vu 0e+00 token: N tot nhat =  33.7B, D =  0.65T, D/N =     19, tong C = 1.31e+23
phuc vu 1e+12 token: N tot nhat =  23.2B, D =  1.00T, D/N =     43, tong C = 1.85e+23
phuc vu 1e+13 token: N tot nhat =  13.4B, D =  2.59T, D/N =    193, tong C = 4.76e+23
phuc vu 1e+14 token: N tot nhat =   8.7B, D =  9.89T, D/N =   1133, tong C = 2.26e+24
```

Nếu chỉ tính chi phí train (dòng đầu), cùng mức loss đó đạt được bằng model 34B với D/N = 19, rẻ hơn 5,5 lần so với 7,2 × 10²³. Càng phục vụ nhiều, model tối ưu càng nhỏ và D/N càng lớn. Ở 10¹⁴ token, đáp án là 8,7B với D/N ≈ 1.100, rất gần lựa chọn của Meta. Các số loss là ngoại suy (hệ số fit trên dữ liệu khác, D/N xa vùng đo), và Sardana lưu ý fit trên tỉ lệ thông thường sẽ **đánh giá cao** lợi ích của token thêm ở vùng D/N rất lớn. Hãy tin xu hướng, không tin chữ số thập phân.

**Compute lúc suy luận (test-time compute).** Xu hướng mới đẩy logic này xa hơn: thay vì chỉ làm model to hơn, cho model "nghĩ lâu hơn" trước khi trả lời. OpenAI viết rằng hiệu năng của o1 tăng đều khi tăng RL lúc train và khi tăng thời gian suy nghĩ lúc trả lời ([OpenAI, 12/9/2024](https://openai.com/index/learning-to-reason-with-llms/)). Anthropic cho Claude 3.7 Sonnet chế độ extended thinking, người dùng đặt được ngân sách suy nghĩ tới 128K token ([Anthropic, 24/2/2025](https://www.anthropic.com/news/claude-3-7-sonnet)). Mỗi token "suy nghĩ" cũng tốn 2N FLOPs, nên T\_inf trong công thức trên càng lớn, và động lực dùng model nhỏ train lâu càng mạnh.

**Liên hệ LLM:** khi chọn model chạy local trên RTX 5060 8 GB hoặc M3 16 GB, bạn đang đứng ở phía "suy luận" của phép tính này. Model 8B train 15T token là món quà của việc overtrain: cùng cỡ vừa máy, nhưng tốt hơn nhiều so với một model 8B train kiểu Chinchilla.

### 8. Những bài toán các lab đang gặp: dữ liệu, tiền, điện

**Vì sao cần:** scaling laws nói "thêm compute và dữ liệu thì loss giảm đều". Câu hỏi thực tế là lấy đâu ra thêm dữ liệu, tiền và điện. Phần này chỉ nêu những gì có nguồn công khai; các lab hiếm khi công bố số liệu nội bộ.

**Trực giác:** theo Chinchilla, compute tăng 100 lần thì D tăng khoảng 10 lần. Compute train đang tăng rất nhanh, nhưng lượng văn bản do con người viết trên mạng thì tăng chậm. Sớm muộn đường cầu chạm đường cung; người ta gọi đó là "bức tường dữ liệu" (data wall).

| Bài toán | Con số có nguồn |
| --- | --- |
| Thiếu dữ liệu | [Epoch AI](https://epoch.ai/blog/will-we-run-out-of-data-limits-of-llm-scaling-based-on-human-generated-data) ước kho văn bản công khai do người viết (đã tính theo chất lượng) khoảng 300T token, khoảng tin cậy 90% từ 100T đến 1.000T; kho này có thể được dùng hết trong khoảng 2026–2032 ([bài báo](https://arxiv.org/abs/2211.04325)), sớm hơn nếu các lab overtrain |
| Dữ liệu tổng hợp: hứa hẹn | [phi-1](https://arxiv.org/abs/2306.11644) (1,3 tỷ tham số) train trên khoảng 6 tỷ token web lọc "chuẩn sách giáo khoa" cộng khoảng 1 tỷ token sách và bài tập do GPT-3.5 sinh ra, đạt 50,6% pass@1 trên HumanEval |
| Dữ liệu tổng hợp: rủi ro | [Shumailov và cộng sự](https://arxiv.org/abs/2305.17493): train lặp đi lặp lại trên nội dung do model sinh ra làm mất dần "đuôi" của phân phối gốc (model collapse), quan sát được cả ở LLM |
| Chi phí train | [Epoch AI](https://epoch.ai/blog/how-much-does-it-cost-to-train-frontier-ai-models): chi phí phần cứng và điện của lần train cuối tăng khoảng 2,4 lần mỗi năm từ 2016; nếu xu hướng giữ nguyên, lần train lớn nhất sẽ tốn hơn 1 tỷ đô la vào 2027. Trong tổng chi phí phát triển, chip và phần cứng chiếm 47–67%, nhân sự 29–49%, điện chỉ 2–6% |
| Điện | [IEA](https://www.iea.org/reports/energy-and-ai/executive-summary): trung tâm dữ liệu tiêu thụ 415 TWh năm 2024, khoảng 1,5% điện thế giới; dự báo khoảng 945 TWh năm 2030, hơn gấp đôi |

Tất cả các trang trên đã được mở ngày 21/10/2026. Điện chỉ chiếm 2–6% chi phí, nhưng lại là ràng buộc vật lý: một cụm hàng chục nghìn GPU cần nguồn điện và đường truyền tải xây trong nhiều năm.

**Ví dụ số tính tay:** cho C = 10²⁷ FLOPs, theo quy tắc D = 20N.

1. C = 6 · N · 20N = 120 N², nên N = √(10²⁷ / 120) = √(8,33 × 10²⁴) ≈ 2,9 × 10¹² (2,9 nghìn tỷ tham số).
2. D = 20N ≈ 5,8 × 10¹³ = 58T token, khoảng 19% kho 300T.
3. Nếu overtrain 10 lần (D/N = 200, như mục 7): C = 1200 N² → N ≈ 9,1 × 10¹¹, D = 200N ≈ 1,8 × 10¹⁴, khoảng 61% kho. Overtrain làm bức tường đến sớm hơn.

**Công thức** (r = D/N mong muốn):

```latex
C = 6ND = 6rN^2 \ \Rightarrow\ N = \sqrt{\frac{C}{6r}},\quad D = rN = \sqrt{\frac{rC}{6}}
```

D tăng theo √C và √r: compute gấp 100 lần thì cần dữ liệu gấp 10 lần.

**Code** (numpy):

```python
import numpy as np

STOCK = 300e12      # Epoch AI: kho văn bản công khai do người viết, ~300T token (KTC 90%: 100T–1000T)

def plan(C, r):                     # r = D/N mong muốn
    N = np.sqrt(C / (6 * r))        # C = 6 N D = 6 r N^2
    return N, r * N

print("  C (FLOPs) | D/N=20: N        D        D/kho | D/N=200: D       D/kho")
for C in [1e24, 1e25, 1e26, 1e27, 1e28]:
    N, D = plan(C, 20)
    _, D2 = plan(C, 200)            # overtrain 10 lần
    print(f"  {C:.0e}   |        {N:.2e} {D:.2e} {D/STOCK:5.2f} |          "
          f"{D2:.2e} {D2/STOCK:5.2f}")

# Lab 5 tiêu bao nhiêu điện? RTX 5060: công suất đồ hoạ 145 W (NVIDIA)
for minutes in (5, 25):
    print(f"Lab 5 chay {minutes} phut o 145 W: {145 * minutes / 60 / 1000:.3f} kWh")
```

Kết quả thật:

```bash
  C (FLOPs) | D/N=20: N        D        D/kho | D/N=200: D       D/kho
  1e+24   |        9.13e+10 1.83e+12  0.01 |          5.77e+12  0.02
  1e+25   |        2.89e+11 5.77e+12  0.02 |          1.83e+13  0.06
  1e+26   |        9.13e+11 1.83e+13  0.06 |          5.77e+13  0.19
  1e+27   |        2.89e+12 5.77e+13  0.19 |          1.83e+14  0.61
  1e+28   |        9.13e+12 1.83e+14  0.61 |          5.77e+14  1.92
Lab 5 chay 5 phut o 145 W: 0.012 kWh
Lab 5 chay 25 phut o 145 W: 0.060 kWh
```

Ở 10²⁸ FLOPs với D/N = 200, model cần gần gấp đôi kho dữ liệu ước tính. Đây là phép tính minh hoạ với một giá trị giữa của kho; bản thân con số 300T có khoảng bất định rất rộng (100T–1.000T). Lab 5 của bạn tốn khoảng 0,01–0,06 kWh nếu card chạy hết 145 W (giả định, card thật thường tiêu ít hơn mức tối đa).

**Liên hệ LLM:** ba hướng giải phổ biến hiện nay đều xuất hiện trong bài này: lọc kỹ hơn để mỗi token đáng giá hơn (mục 2), sinh dữ liệu tổng hợp có kiểm soát (phi-1), và chuyển compute sang lúc suy luận (mục 7). Mỗi hướng đều có giới hạn riêng, nên khi đọc tin "AI sắp hết dữ liệu" hay "scaling đã chết", hãy hỏi: con số nào, nguồn nào, giả định nào.

### 9. Đọc đồ thị log-log và fit luật lũy thừa bằng numpy

**Vì sao cần:** mọi hình trong hai bài báo scaling đều vẽ trên trục log-log. Ở Lab 6 bạn sẽ train bốn cỡ model, vẽ loss theo N, fit một đường và ngoại suy. Phần này dạy đúng kỹ thuật đó, kèm cái bẫy hay gặp nhất.

**Trực giác:** trên trục log, mỗi vạch cách nhau một lần nhân 10 (10⁶, 10⁷, 10⁸) thay vì một lần cộng. Lấy log hai vế của L = k · N^(−α) ra log L = log k − α · log N: một đường thẳng với độ dốc −α. Vậy "fit luật lũy thừa" chỉ là hồi quy tuyến tính trên (log N, log L), việc `np.polyfit(x, y, 1)` làm sẵn. Bẫy: nếu loss có sàn E (Chinchilla, mục 5), đường trên log-log **cong**, và fit thẳng sẽ sai số mũ.

**Ví dụ số tính tay:** L = 12 · N^(−0,08).

1. N = 10⁶: log₁₀ L = log₁₀ 12 − 0,08 × 6 = 1,0792 − 0,48 = 0,5992 → L ≈ 3,97.
2. N = 10⁷: log₁₀ L = 1,0792 − 0,56 = 0,5192 → L ≈ 3,31.
3. Độ dốc = (0,5192 − 0,5992) / (7 − 6) = −0,08. Đọc ngược: α = 0,08.

**Công thức:**

```latex
L = k N^{-\alpha} \iff \log_{10} L = \log_{10} k - \alpha \log_{10} N \qquad L = E + A N^{-\alpha} \iff \log_{10}(L - E) = \log_{10} A - \alpha \log_{10} N
```

Với dạng có sàn, chỉ L − E mới thẳng trên log-log. Ta không biết E, nên thử nhiều giá trị và chọn E làm (log N, log(L − E)) thẳng nhất.

**Code** (numpy, dữ liệu giả bốn cỡ model như Lab 6, nhiễu 1%):

```python
import numpy as np

rng = np.random.default_rng(0)

# (a) Dữ liệu giả, luật lũy thừa thuần: L = 12 * N^-0.08, nhiễu 1%
N = np.array([1e6, 3e6, 1e7, 3e7])                  # 4 cỡ model như Lab 6
L = 12 * N**-0.08 * (1 + 0.01 * rng.standard_normal(4))
slope, icpt = np.polyfit(np.log10(N), np.log10(L), 1)   # đường thẳng trên log-log
print(f"(a) alpha fit = {-slope:.3f} (that 0.080), he so = {10**icpt:.2f} (that 12)")

# (b) Có loss không giảm được E: L = E + A * N^-alpha
E, A, alpha = 2.0, 200.0, 0.35
L = E + A * N**-alpha * (1 + 0.01 * rng.standard_normal(4))
print("    L =", np.round(L, 3))
s_bad, _ = np.polyfit(np.log10(N), np.log10(L), 1)
print(f"(b) fit thang tren L     : alpha = {-s_bad:.3f}  (sai, that 0.35)")

# Thử nhiều E, chọn E cho log(L - E) thẳng nhất (sai số bình phương nhỏ nhất)
best = None
for E_try in np.arange(0.0, L.min() - 0.01, 0.01):
    x, y = np.log10(N), np.log10(L - E_try)
    coef, res, *_ = np.polyfit(x, y, 1, full=True)
    err = res[0] if len(res) else 0.0
    if best is None or err < best[0]:
        best = (err, E_try, coef)
_, E_fit, (s, c) = best
print(f"    fit tren L - E       : E = {E_fit:.2f}, alpha = {-s:.3f}, A = {10**c:.0f}")

# Ngoại suy lên N = 1e8 và 1e9
s_bad, c_bad = np.polyfit(np.log10(N), np.log10(L), 1)
for Nx in (1e8, 1e9):
    true = E + A * Nx**-alpha
    with_E = E_fit + 10**c * Nx**s
    straight = 10**c_bad * Nx**s_bad
    print(f"    N={Nx:.0e}: that {true:.3f} | fit co E {with_E:.3f} | fit thang {straight:.3f}")
```

Kết quả thật:

```bash
(a) alpha fit = 0.079 (that 0.080), he so = 11.90 (that 12)
    L = [3.58  3.085 2.719 2.488]
(b) fit thang tren L     : alpha = 0.107  (sai, that 0.35)
    fit tren L - E       : E = 1.96, alpha = 0.330, A = 154
    N=1e+08: that 2.317 | fit co E 2.315 | fit thang 2.156
    N=1e+09: that 2.142 | fit co E 2.126 | fit thang 1.686
```

Cách đọc:

- (a) Dữ liệu là luật lũy thừa thuần thì `polyfit` bậc 1 trên log gần như lấy lại đúng số mũ (0,079 so với 0,080).
- (b) Có sàn E = 2 thì fit thẳng cho α = 0,107, lệch hơn 3 lần. Ngoại suy lên 10⁹ ra 1,686, dưới cả sàn 2,0: một dự đoán lạc quan không thể xảy ra.
- Fit trên L − E tìm lại E ≈ 1,96, α ≈ 0,33 và ngoại suy lệch dưới 0,02. A = 154 khác 200 khá nhiều vì A và α bù trừ nhau; với chỉ 4 điểm và 3 ẩn, fit rất nhạy với nhiễu. Đây là lý do Lab 6 yêu cầu bạn giải thích vì sao không nên ngoại suy fit thẳng của mình đi xa.

**Liên hệ LLM:** khi đọc một hình scaling, hãy hỏi ba câu. Trục có phải log không (đường thẳng trên log-log có thể là cải thiện rất chậm trên trục thường)? Đường có cong về một sàn không? Ngoại suy xa bao nhiêu bậc so với điểm đo lớn nhất? Mục 4 và 6 đã cho thấy ngay cả bài báo nổi tiếng cũng có hệ số cần sửa khi kiểm lại.

### Hiểu lầm thường gặp

- **"Base model là model kém, chưa train xong."** Không. Base model đã qua gần như toàn bộ compute; nó chỉ chưa được dạy định dạng hội thoại. Nhiều người fine-tune từ base model chính vì nó chưa bị "uốn" theo một phong cách trợ lý cụ thể.
- **"6ND là số FLOPs chính xác."** Không. Nó bỏ qua attention (12 · L · T · d mỗi token, khoảng 8,5% ở Lab 5), embedding, softmax, LayerNorm. Đủ tốt để lập ngân sách, không đủ để so hai kernel với nhau.
- **"Chinchilla nói phải train đúng 20 token mỗi tham số."** Chinchilla trả lời câu hỏi hẹp: loss thấp nhất với một ngân sách train cố định. Khi tính chi phí suy luận, train lâu hơn nhiều (Llama 3 8B: khoảng 1.875 token mỗi tham số) là lựa chọn hợp lý.
- **"Kaplan sai, Chinchilla đúng, xong."** Cả hai đều là fit thực nghiệm trên một vùng đo, với một cách đếm N và một lịch learning rate. Chính Approach 3 của Chinchilla cũng có hệ số được sửa lại năm 2024. Ngoài vùng đo, số nào cũng chỉ là ước lượng.
- **"Loss giảm đều như đường thẳng thì model sẽ giỏi mãi."** Đường thẳng trên log-log nghĩa là mỗi bước cải thiện cố định cần gấp 10 lần tài nguyên, và loss còn có sàn E. Mục 8 cho thấy dữ liệu, tiền và điện đều là giới hạn thật.
- **"Loss scaling của bài báo so được với val loss của mình."** Không. Loss phụ thuộc tokenizer và dữ liệu. Lab 5 dùng vocab 8192 trên Wikipedia tiếng Việt, nên chỉ so được **số mũ** và **hình dạng**, không so được con số tuyệt đối.

**Nguồn đã mở khi viết bài này** (21/10/2026): [Kaplan 2020](https://arxiv.org/abs/2001.08361) · [Hoffmann 2022 (Chinchilla)](https://arxiv.org/abs/2203.15556) · [Besiroglu 2024](https://arxiv.org/abs/2404.10102) · [Sardana 2023](https://arxiv.org/abs/2401.00448) · [InstructGPT](https://arxiv.org/abs/2203.02155) · [FineWeb](https://huggingface.co/datasets/HuggingFaceFW/fineweb) · [The Pile](https://arxiv.org/abs/2101.00027) · [RedPajama-Data](https://github.com/togethercomputer/RedPajama-Data) · [Meta Llama 3](https://ai.meta.com/blog/meta-llama-3/) · [NVIDIA RTX 5060](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/) · [Flopper.io RTX 5060](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb) · [Epoch: hết dữ liệu](https://epoch.ai/blog/will-we-run-out-of-data-limits-of-llm-scaling-based-on-human-generated-data) · [Villalobos 2022/2024](https://arxiv.org/abs/2211.04325) · [Epoch: chi phí train](https://epoch.ai/blog/how-much-does-it-cost-to-train-frontier-ai-models) · [IEA Energy and AI](https://www.iea.org/reports/energy-and-ai/executive-summary) · [phi-1](https://arxiv.org/abs/2306.11644) · [Model collapse](https://arxiv.org/abs/2305.17493) · [OpenAI o1](https://openai.com/index/learning-to-reason-with-llms/) · [Claude 3.7 Sonnet](https://www.anthropic.com/news/claude-3-7-sonnet)

## Bài giảng 2 — Tối ưu train trên một GPU

Mục tiêu: biết đo tốc độ train cho đúng, hiểu mỗi tối ưu làm gì bên trong, và biết khi nào nó giúp được. Bài này nối tiếp `model.py` và `train.py` của Tuần 10, không viết lại. Ta thêm một file mới là `bench.py` để bật/tắt từng tối ưu rồi đo. Ký hiệu giữ như Tuần 10: N = số tham số (13.884.672), B = batch, T = `block_size` = 256, d = `n_embd` = 384, L = `n_layer` = 6, a = `n_head` = 6, V = 8192.

Thứ tự bài: đo trước (mục 1), biết bộ nhớ đi đâu (mục 2), rồi lần lượt các tối ưu (mục 3–8), cách chấm điểm GPU bằng MFU (mục 9), các nút thắt ngoài GPU (mục 10) và bảng tổng kết (mục 11). Mọi con số tăng tốc trong bài là gợi ý; con số thật của máy bạn sẽ đo trong Lab 7.

### 1. Đo trước khi tối ưu: token/giây và thời gian mỗi bước

**Vì sao cần:** không đo thì không biết tối ưu nào có ích. Một mẹo giúp nhanh 2 lần trên A100 có thể không giúp gì trên RTX 5060, vì nút thắt mỗi máy khác nhau. Quy tắc của bài: đổi **một** thứ, đo lại, ghi lại.

**Trực giác:** GPU giống một bếp nhận order. Python chỉ là người ghi order: mỗi lệnh PyTorch được xếp vào hàng đợi rồi Python chạy tiếp ngay, không chờ bếp nấu xong. Nếu bấm giờ bằng `time.perf_counter()` ngay sau lệnh, bạn chỉ đo thời gian ghi order. `torch.cuda.synchronize()` nghĩa là "đứng chờ đến khi bếp nấu xong mọi món đã gọi". Tài liệu [CUDA semantics](https://docs.pytorch.org/docs/stable/notes/cuda.html) của PyTorch viết rõ: đo thời gian mà không đồng bộ thì không chính xác.

Vài bước đầu luôn chậm hơn hẳn: CUDA phải khởi tạo, bộ nhớ được cấp phát lần đầu, kernel được nạp; nếu dùng `torch.compile` (mục 5) thì còn thêm thời gian biên dịch. Vì vậy ta bỏ qua vài bước đầu (warmup), rồi lấy **trung vị** của nhiều bước, không lấy trung bình.

**Ví dụ số tính tay:**

1. Một bước có B × T = 64 × 256 = 16.384 token.
2. Nếu một bước mất 0,15 s thì tốc độ là 16.384 / 0,15 ≈ 109.000 token/giây. 4000 bước mất 4000 × 0,15 = 600 s = 10 phút.
3. Năm bước đo được 0,90; 0,16; 0,15; 0,15; 0,16 s. Trung bình là 1,52 / 5 = 0,304 s, gấp đôi thực tế, vì bước đầu chậm. Trung vị là 0,16 s, gần đúng với tốc độ ổn định.

**Công thức:**

```latex
\text{token/giây} = \frac{B \times T \times \text{accum}}{t_{\text{bước}}}
```

`accum` là số micro-batch mỗi bước, bằng 1 cho đến mục 7.

**Code 1 — đo đúng cách** (đã chạy bằng numpy trên CPU sandbox; trên GPU chỉ cần thêm `synchronize` sau lệnh):

```python
# s1_do.py — đo đúng cách: warmup, lặp nhiều lần, lấy trung vị
import time
import numpy as np

def benchmark(fn, warmup=3, iters=20):
    times = []
    for i in range(warmup + iters):
        t0 = time.perf_counter()
        fn()                      # trên GPU: thêm torch.cuda.synchronize() ngay sau dòng này
        dt = time.perf_counter() - t0
        if i >= warmup:
            times.append(dt)
    times.sort()
    return times[len(times) // 2]   # trung vị: ít bị ảnh hưởng bởi lần chậm bất thường

rng = np.random.default_rng(0)
B, T, d = 8, 256, 384
x = rng.standard_normal((B * T, d), dtype=np.float32)
W = rng.standard_normal((d, 4 * d), dtype=np.float32)

t = benchmark(lambda: x @ W)
flop = 2 * (B * T) * d * (4 * d)
print(f"1 phép nhân (B*T={B*T}, d={d} -> 4d): trung vị {t*1e3:.2f} ms")
print(f"token/giây của riêng phép này: {B*T/t:,.0f}")
print(f"tốc độ tính: {flop/t/1e9:.1f} GFLOPS")
```

Kết quả thật trên CPU của sandbox (máy bạn sẽ ra số khác):

```bash
1 phép nhân (B*T=2048, d=384 -> 4d): trung vị 15.46 ms
token/giây của riêng phép này: 132,492
tốc độ tính: 156.3 GFLOPS
```

Phép nhân ma trận (2048 × 384) @ (384 × 1536) tốn 2 × 2048 × 384 × 1536 ≈ 2,4 GFLOP. Chia cho 15,46 ms ra khoảng 156 GFLOPS. RTX 5060 nhanh hơn CPU này hàng trăm lần (mục 9), nên càng phải đo cẩn thận.

**Code 2 — `bench.py`**, đặt cạnh `model.py` của Tuần 10. File dùng token ngẫu nhiên tạo sẵn trên GPU, nên chỉ đo phần tính, không đo việc đọc dữ liệu (mục 10 nói về phần đó). Mỗi cờ dòng lệnh ứng với một mục của bài; cờ `--ckpt` cần sửa `model.py` ở mục 8. Đã kiểm cú pháp bằng `py_compile`; sandbox không có torch nên chưa chạy.

```python
# bench.py — đo ms/bước, token/giây, MFU của GPT trong model.py (Tuần 10), bật/tắt từng tối ưu
import argparse
import time
from contextlib import nullcontext

import torch
from model import GPT, GPTConfig

ap = argparse.ArgumentParser()
ap.add_argument("--batch_size", type=int, default=64)
ap.add_argument("--accum", type=int, default=1)            # mục 7: số micro-batch mỗi bước
ap.add_argument("--steps", type=int, default=50)
ap.add_argument("--warmup", type=int, default=10)
ap.add_argument("--tf32", action="store_true")              # mục 3
ap.add_argument("--dtype", default="fp32", choices=["fp32", "bf16", "fp16"])  # mục 4
ap.add_argument("--compile", action="store_true")           # mục 5
ap.add_argument("--no_flash", action="store_true")          # mục 6: tự tính attention T×T
ap.add_argument("--ckpt", action="store_true")              # mục 8: activation checkpointing
ap.add_argument("--peak_tflops", type=float, default=38.4)  # mục 9: ước lượng bf16 dense RTX 5060
args = ap.parse_args()

device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"


def sync():                                    # GPU chạy bất đồng bộ: chờ xong mới bấm giờ
    if device == "cuda":
        torch.cuda.synchronize()
    elif device == "mps":
        torch.mps.synchronize()


if args.tf32:
    torch.set_float32_matmul_precision("high")

torch.manual_seed(0)
cfg = GPTConfig()                              # 13,9M tham số, V=8192, T=256, d=384, L=6
model = GPT(cfg).to(device)
model.use_ckpt = args.ckpt
for blk in model.blocks:
    blk.attn.use_flash = not args.no_flash

opt = torch.optim.AdamW(model.parameters(), lr=1e-3, betas=(0.9, 0.95), fused=(device == "cuda"))
dt_map = {"bf16": torch.bfloat16, "fp16": torch.float16}
ctx = nullcontext() if args.dtype == "fp32" else torch.autocast(device_type=device, dtype=dt_map[args.dtype])
scaler = torch.amp.GradScaler(device, enabled=(args.dtype == "fp16"))
train_model = torch.compile(model) if args.compile else model


def get_batch():                               # token ngẫu nhiên ngay trên GPU: chỉ đo phần tính
    x = torch.randint(0, cfg.vocab_size, (args.batch_size, cfg.block_size), device=device)
    return x, torch.roll(x, shifts=-1, dims=1)


def train_step():
    opt.zero_grad(set_to_none=True)
    for _ in range(args.accum):
        x, y = get_batch()
        with ctx:
            _, loss = train_model(x, y)
        scaler.scale(loss / args.accum).backward()   # chia cho accum: xem mục 7
    scaler.unscale_(opt)
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    scaler.step(opt)
    scaler.update()


times = []
for i in range(args.warmup + args.steps):
    sync()
    t0 = time.perf_counter()
    train_step()
    sync()
    dt = time.perf_counter() - t0
    if i < 3:
        print(f"buoc {i}: {dt * 1e3:.0f} ms")
    if i >= args.warmup:
        times.append(dt)

times.sort()
dt = times[len(times) // 2]                    # trung vị
tok_s = args.batch_size * cfg.block_size * args.accum / dt
N = sum(p.numel() for p in model.parameters())
flops_tok = 6 * N + 12 * cfg.n_layer * cfg.block_size * cfg.n_embd
mfu = flops_tok * tok_s / (args.peak_tflops * 1e12)
vram = torch.cuda.max_memory_allocated() / 1e9 if device == "cuda" else 0.0
print(f"{device} | {dt * 1e3:.1f} ms/buoc | {tok_s / 1e3:.1f}k tok/s | MFU {mfu * 100:.1f}% | VRAM {vram:.2f} GB")
```

Chạy mốc gốc trước: `python bench.py` (FP32, không tối ưu gì). Ba dòng `buoc 0/1/2` cho thấy bước đầu chậm hơn các bước sau bao nhiêu. Dòng cuối là con số để so sánh. Ghi nó lại; mọi tối ưu sau sẽ được so với mốc này.

`GradScaler` với `enabled=False` không làm gì: `scale()` trả lại loss nguyên vẹn và `step()` chỉ gọi `optimizer.step()` ([mã nguồn grad\_scaler.py](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/amp/grad_scaler.py)). Nhờ vậy một vòng lặp dùng được cho cả FP32, bf16 và fp16.

**Liên hệ LLM:** báo cáo train model lớn luôn ghi token/giây. Bài PaLM ([arXiv 2204.02311](https://arxiv.org/abs/2204.02311)) báo cáo 238,3 nghìn token/giây trên 6144 chip TPU v4 khi train model 540 tỷ tham số. Cột `tok_per_s` trong `train_log.csv` của Tuần 10 là cùng một đại lượng, ở quy mô nhỏ hơn rất nhiều.

### 2. Bộ nhớ khi train: tham số, gradient, AdamW, activation

**Vì sao cần:** RTX 5060 chỉ có 8 GB. Khi gặp lỗi `CUDA out of memory`, bạn cần biết phần nào đang chiếm chỗ để chọn đúng cách gỡ: giảm batch, dùng gradient accumulation (mục 7) hay activation checkpointing (mục 8). Mỗi cách chỉ cắt được một phần.

**Trực giác:** bộ nhớ khi train có hai loại.

- **Loại cố định**, chỉ phụ thuộc N: trọng số, gradient, hai trạng thái m và v của AdamW. Mỗi thứ 4 byte mỗi tham số (FP32), cộng lại 16 byte. bf16 autocast không giảm phần này, vì trọng số và trạng thái Adam vẫn là FP32 (Tuần 10, mục 7).
- **Loại tỉ lệ với batch**: activation, tức các kết quả trung gian mà forward phải giữ lại để backward dùng. Gấp đôi B thì phần này gấp đôi. Với model nhỏ và vocab 8192, riêng logits (B, T, V) đã lớn ngang mọi activation cộng lại.

**Ví dụ số tính tay** (GPT 13,9M, B = 64, T = 256; 1 MB = 10⁶ byte):

1. Trọng số: 13.884.672 × 4 = 55,5 MB. Gradient cũng 55,5 MB. AdamW m và v: 13.884.672 × 8 = 111 MB. Tổng phần cố định: 222 MB, chưa tới 3% của 8 GB.
2. Activation mỗi lớp (Korthikanti 2022, có dropout, số 16-bit): 34 × B × T × d = 34 × 64 × 256 × 384 = 213.909.504 byte ≈ 214 MB. Nhân 6 lớp: 1283 MB.
3. Nếu tự tính attention (`use_flash = False`), mỗi lớp phải lưu thêm ma trận T × T cho mỗi head: 5 × a × T² × B = 5 × 6 × 65.536 × 64 ≈ 126 MB. Nhân 6 lớp: thêm 755 MB.
4. Logits: 64 × 256 × 8192 = 134 triệu số. Với 10 byte mỗi số (bf16, bản FP32 trong cross-entropy, gradient), ra 1342 MB.
5. Tổng khi dùng SDPA: 222 + 1283 + 1342 ≈ 2,85 GB, cộng vài trăm MB overhead của CUDA. Phần cố định chỉ chiếm 8%; 92% còn lại tỉ lệ với B.

**Công thức** (ký hiệu của bài Korthikanti: s = T, b = B, h = d, a = số head):

```latex
M \approx \underbrace{16N}_{\text{w, g, Adam}} + \underbrace{L \cdot sbh\left(34 + \frac{5as}{h}\right)}_{\text{activation}} + \underbrace{10\, sbV}_{\text{logits}}
```

Số hạng 5as/h là ma trận attention T × T; SDPA (mục 6) gần như bỏ được nó. Công thức activation lấy từ phương trình (1) của [Korthikanti et al. 2022, arXiv 2205.05198](https://arxiv.org/abs/2205.05198), cho trường hợp không chia model ra nhiều GPU.

**Code** (đã chạy; mở rộng hàm `estimate()` của Tuần 10, thêm cờ `ckpt` cho mục 8):

```python
# s2_mem.py — bộ nhớ khi train GPT 13,9M (tiếp nối hàm estimate() của Tuần 10)
def mem_train(N, B, T, d, L, a, V, flash=True, ckpt=False):
    MB = 1e6
    w, g, adam = 4 * N, 4 * N, 8 * N            # FP32: trọng số, gradient, Adam m + v
    if ckpt:                                    # checkpoint cả Block: chỉ giữ đầu vào mỗi lớp
        acts = 2 * B * T * d * L                # 2sbhL, Korthikanti 2022 (16-bit)
    else:
        per_layer = 34 * B * T * d              # sbh·34
        if not flash:
            per_layer += 5 * a * T * T * B      # sbh·5as/h = 5·a·s²·b: ma trận T×T
        acts = per_layer * L
    logits = B * T * V * 10                     # bf16 + FP32 trong cross-entropy + gradient
    parts = {"trong so": w, "gradient": g, "AdamW m,v": adam, "activation": acts, "logits": logits}
    for k, v in parts.items():
        print(f"  {k:11s} {v/MB:8.0f} MB")
    print(f"  {'TONG':11s} {sum(parts.values())/MB:8.0f} MB")

cfg = dict(N=13_884_672, T=256, d=384, L=6, a=6, V=8192)
print("B=64, SDPA (flash):");         mem_train(B=64, **cfg)
print("B=64, tu tinh attention:");    mem_train(B=64, flash=False, **cfg)
print("B=64, flash + checkpoint:");   mem_train(B=64, ckpt=True, **cfg)
```

Kết quả thật:

```bash
B=64, SDPA (flash):
  trong so          56 MB
  gradient          56 MB
  AdamW m,v        111 MB
  activation      1283 MB
  logits          1342 MB
  TONG            2848 MB
B=64, tu tinh attention:
  trong so          56 MB
  gradient          56 MB
  AdamW m,v        111 MB
  activation      2038 MB
  logits          1342 MB
  TONG            3603 MB
B=64, flash + checkpoint:
  trong so          56 MB
  gradient          56 MB
  AdamW m,v        111 MB
  activation        75 MB
  logits          1342 MB
  TONG            1640 MB
```

Đây là ước tính. Số thật là `torch.cuda.max_memory_allocated()` mà `bench.py` in ra ở cột `VRAM`: bộ nhớ đỉnh mà tensor thật sự chiếm. `nvidia-smi` hay Task Manager cho số lớn hơn, vì PyTorch dùng bộ cấp phát có cache: vùng nhớ đã trả lại vẫn được giữ để dùng lại và vẫn hiện là đang dùng. Phần giữ sẵn này xem bằng `torch.cuda.memory_reserved()` ([CUDA semantics](https://docs.pytorch.org/docs/stable/notes/cuda.html), mục quản lý bộ nhớ).

**Liên hệ LLM:** với model 7 tỷ tham số, riêng phần cố định đã là 7 × 10⁹ × 16 = 112 GB, chưa tính activation. Không GPU đơn nào chứa nổi. Vì vậy train LLM lớn phải chia trạng thái optimizer và gradient ra nhiều GPU, sẽ học ở phần train phân tán. Với model của ta thì ngược lại: phần cố định nhỏ, activation và logits mới là thứ cần cắt.

### 3. TF32 và bốn kiểu số: fp32, tf32, bf16, fp16

**Vì sao cần:** gần như toàn bộ FLOP của GPT nằm trong phép nhân ma trận. GPU NVIDIA có tensor core, một mạch chuyên nhân ma trận, nhưng nó chỉ nhanh với số ít bit. Chọn kiểu số là nút đầu tiên để tăng tốc.

**Trực giác:** mỗi số thực gồm ba phần: dấu, số mũ và định trị. Số mũ quyết định **tầm** (số lớn nhất, nhỏ nhất biểu diễn được). Định trị quyết định **độ mịn** (hai số cạnh nhau cách bao xa). Giống cây thước: số mũ là thước dài bao nhiêu mét, định trị là vạch chia nhỏ đến đâu.

| Kiểu | Dấu | Mũ (bit) | Định trị (bit) | Số lớn nhất | Dùng ở đâu |
| --- | --- | --- | --- | --- | --- |
| fp32 | 1 | 8 | 23 | 3,4 × 10³⁸ | trọng số, Adam, mặc định |
| tf32 | 1 | 8 | 10 | như fp32 | bên trong tensor core khi nhân số fp32 |
| bf16 | 1 | 8 | 7 | như fp32 | autocast (mục 4) |
| fp16 | 1 | 5 | 10 | 65.504 | autocast + GradScaler (mục 4) |

tf32 không phải kiểu tensor bạn tạo ra được. Tensor vẫn là fp32; chỉ lúc nhân, tensor core cắt định trị còn 10 bit rồi cộng dồn kết quả bằng fp32. tf32 và bf16 giữ nguyên 8 bit mũ của fp32 nên không bị tràn số; fp16 chỉ có 5 bit mũ nên tràn ở 65.504.

**Ví dụ số tính tay:** làm tròn 0,1.

1. 0,1 = 1,6 × 2⁻⁴. Phần lẻ của định trị là 0,6.
2. tf32 có 10 bit: 0,6 × 2¹⁰ = 614,4, làm tròn thành 614. Giá trị: (1 + 614/1024) × 2⁻⁴ = 0,09997559. Sai 0,02%.
3. bf16 có 7 bit: 0,6 × 2⁷ = 76,8, làm tròn thành 77. Giá trị: (1 + 77/128) × 2⁻⁴ = 0,10009766. Sai 0,1%.

Mỗi bit định trị bớt đi làm sai số tăng khoảng gấp đôi. Từ 10 bit xuống 7 bit là 2³ = 8 lần.

**Công thức** (p = số bit định trị, e = số mũ đã trừ độ lệch):

```latex
x = (-1)^{\text{dấu}} \times 2^{e} \times \left(1 + \frac{m}{2^{p}}\right), \qquad \frac{|\tilde{x} - x|}{|x|} \le 2^{-(p+1)}
```

Với p = 23, 10, 7 thì sai số làm tròn tối đa là 6 × 10⁻⁸, 4,9 × 10⁻⁴ và 3,9 × 10⁻³.

**Code** (đã chạy; mô phỏng tf32 và bf16 bằng cách cắt bit định trị của fp32, làm tròn về số gần nhất, hoà thì về chẵn):

```python
# s3_fmt.py — mô phỏng TF32 và bf16 bằng cách làm tròn bớt bit định trị của FP32
import numpy as np

def round_mantissa(x, keep):
    """Giữ `keep` bit định trị (FP32 có 23), làm tròn về số gần nhất, hoà thì về chẵn."""
    b = np.asarray(x, dtype=np.float32).view(np.uint32).astype(np.uint64)
    drop = 23 - keep
    lsb = (b >> drop) & 1
    b = (b + (1 << (drop - 1)) - 1 + lsb) >> drop << drop
    return b.astype(np.uint32).view(np.float32)

tf32 = lambda x: round_mantissa(x, 10)
bf16 = lambda x: round_mantissa(x, 7)

f16, f32 = np.finfo(np.float16), np.finfo(np.float32)
print(f"fp32: {f32.nexp} bit mu, {f32.nmant} bit dinh tri, max {f32.max:.2e}")
print(f"fp16: {f16.nexp} bit mu, {f16.nmant} bit dinh tri, max {float(f16.max):.0f}")
for v in [1 + 2**-8, 0.1]:
    print(f"{v:.8f} -> tf32 {tf32(v):.8f}  bf16 {bf16(v):.8f}")

rng = np.random.default_rng(0)
A = rng.standard_normal((256, 384)).astype(np.float32)
W = rng.standard_normal((384, 384)).astype(np.float32)
ref = A.astype(np.float64) @ W.astype(np.float64)
for name, f in [("fp32", lambda x: x), ("tf32", tf32), ("bf16", bf16)]:
    out = f(A) @ f(W)                     # đầu vào làm tròn, cộng dồn vẫn FP32 (như tensor core)
    err = np.abs(out - ref).max() / np.abs(ref).max()
    print(f"matmul dau vao {name}: sai so tuong doi lon nhat {err:.1e}")
```

Kết quả thật:

```bash
fp32: 8 bit mu, 23 bit dinh tri, max 3.40e+38
fp16: 5 bit mu, 10 bit dinh tri, max 65504
1.00390625 -> tf32 1.00390625  bf16 1.00000000
0.10000000 -> tf32 0.09997559  bf16 0.10009766
matmul dau vao fp32: sai so tuong doi lon nhat 7.3e-07
matmul dau vao tf32: sai so tuong doi lon nhat 2.9e-04
matmul dau vao bf16: sai so tuong doi lon nhat 2.5e-03
```

Dòng `1.00390625` khớp với Tuần 10: bf16 làm nó thành 1,0, còn tf32 vẫn giữ được vì 2⁻⁸ còn nằm trong 10 bit. Sai số của cả phép nhân ma trận khớp với công thức: tf32 cỡ 10⁻⁴, bf16 cỡ 10⁻³. Train mạng nơ-ron chịu được mức sai số này, vì bản thân gradient trên mini-batch đã nhiễu hơn thế nhiều.

**Bật TF32 trong PyTorch:** thêm một dòng ngay sau khi chọn `device` trong `train.py`, hoặc chạy `python bench.py --tf32`:

```python
torch.set_float32_matmul_precision("high")   # "highest" (mặc định) = FP32 thật; "high" = cho phép TF32
```

Theo docstring của hàm này trong [mã nguồn PyTorch](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/__init__.py): `"highest"` dùng fp32 với 23 bit định trị lưu trữ; `"high"` dùng TF32 (10 bit) khi có thuật toán nhanh; `"medium"` dùng bf16 (7 bit). Kiểu của kết quả vẫn là fp32; chỉ cách tính bên trong thay đổi. Từ PyTorch 2.9 có thêm API mới `torch.backends.cuda.matmul.fp32_precision = "tf32"`; trang [CUDA semantics](https://docs.pytorch.org/docs/stable/notes/cuda.html) khuyên dùng API mới, báo cờ cũ `allow_tf32` sẽ bị bỏ, và cấm trộn cờ cũ với cờ mới. Chọn một cách và giữ nguyên cách đó.

**Đừng kỳ vọng quá nhiều trên RTX 5060.** Theo bảng thông số trong [whitepaper RTX Blackwell của NVIDIA](https://images.nvidia.com/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf), ở cả bốn card GeForce RTX 50 có trong bảng (5090, 5080, 5070 Ti, 5070), TF32 tensor (dense) bằng đúng FP32 thường. Ví dụ RTX 5070 có 30,9 TFLOPS cả hai. Còn bf16 tensor (dense, cộng dồn FP32) gấp đôi, 61,7 TFLOPS. Như vậy trên card chơi game, lợi ích lớn nằm ở bf16 (mục 4). TF32 có thể vẫn nhanh hơn một chút, vì tensor core đạt gần đỉnh dễ hơn, nhưng cái đó phải đo. Khi đã bật bf16 autocast, phần lớn phép nhân đã chạy bf16, nên TF32 chỉ còn ảnh hưởng tới vài phép còn lại ở fp32. Trên Mac, docstring ghi cài đặt này hiện chỉ có tác dụng trên CUDA.

**Liên hệ LLM:** nhiều model mở được phát hành dưới dạng bf16. Lý do nằm ở bảng trên: bf16 có cùng tầm với fp32 nên không tràn, chỉ kém độ mịn. Ví dụ file [config.json của Qwen2.5-0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B/raw/main/config.json) ghi `"torch_dtype": "bfloat16"`.

### 4. bf16 autocast, so với fp16 + GradScaler

**Vì sao cần:** trên RTX 5060, bf16 tensor core có đỉnh gấp đôi fp32 (mục 9). Activation lưu ở 16 bit cũng chiếm nửa bộ nhớ so với 32 bit. Tuần 10 đã bật bf16 trong `train.py`; mục này giải thích autocast làm gì bên trong và vì sao không chọn fp16.

**Trực giác:** autocast là người gác cổng đứng trước từng phép tính. Phép nào chịu được số thô và được lợi nhiều nhất (nhân ma trận) thì cho đi bằng 16 bit. Phép nào nhạy với sai số (cộng dồn nhiều số, lũy thừa, log) thì ép về fp32. Trọng số gốc không đổi kiểu; mỗi lần dùng, autocast tạo bản sao 16 bit tạm.

- Theo [tài liệu torch.amp](https://docs.pytorch.org/docs/stable/amp.html), trên CUDA các phép `matmul`, `linear`, `mm`, `bmm` chạy ở kiểu 16 bit; các phép `softmax`, `layer_norm`, `log_softmax`, `cross_entropy`, `nll_loss`, `sum` chạy ở fp32.
- Với GPT của ta: `qkv`, `proj`, `fc`, `lm_head` chạy bf16; `ln1`, `ln2`, `ln_f` và `F.cross_entropy` chạy fp32.
- Backward để **ngoài** `with ctx:`. Docstring của [autocast](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/amp/autocast_mode.py) viết: "Backward passes under autocast are not recommended." Backward tự dùng cùng kiểu với phép forward tương ứng.

fp16 có 10 bit định trị, mịn hơn bf16, nhưng chỉ 5 bit mũ. Gradient của LLM thường rất nhỏ, nên dễ rơi xuống dưới số nhỏ nhất fp16 biểu diễn được và thành 0 (underflow). Cách chữa là `GradScaler`: nhân loss với một số lớn S trước backward, để mọi gradient cũng lớn lên S lần và thoát vùng underflow, rồi chia lại cho S bằng fp32 trước khi cập nhật. bf16 có 8 bit mũ như fp32, nên không cần bước này.

**Ví dụ số tính tay:**

1. Số dương nhỏ nhất của fp16 là 2⁻²⁴ ≈ 6 × 10⁻⁸. Một gradient 10⁻⁹ nằm dưới ngưỡng này, nên thành 0. Tham số đó không được học gì.
2. Với S = 2¹⁶ = 65.536 (giá trị `init_scale` mặc định), gradient trở thành 10⁻⁹ × 65.536 ≈ 6,55 × 10⁻⁵, nằm an toàn trong fp16. Chia lại cho 65.536 bằng fp32, ta được 1,0004 × 10⁻⁹.
3. Ngược lại, gradient 2,0 nhân 65.536 ra 131.072, vượt 65.504 nên thành `inf`. GradScaler thấy `inf` thì bỏ qua bước đó và giảm S một nửa. Sau hai lần giảm, S = 16.384 và 2,0 × 16.384 = 32.768 lọt lại trong fp16.

**Công thức** (mặc định của `torch.amp.GradScaler`: S₀ = 2¹⁶, giảm 0,5, tăng 2 sau mỗi 2000 bước liền không có inf):

```latex
g = \frac{1}{S}\,\nabla_{\theta}\big(S \cdot \text{loss}\big), \qquad S \leftarrow \begin{cases} 0{,}5\,S & \text{có inf/NaN: bỏ bước} \\ 2\,S & \text{sau 2000 bước tốt liên tiếp} \end{cases}
```

Các giá trị mặc định `init_scale=2.0**16`, `growth_factor=2.0`, `backoff_factor=0.5`, `growth_interval=2000` lấy từ [grad\_scaler.py](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/amp/grad_scaler.py).

**Code** (đã chạy; numpy mô phỏng ba ý trên):

```python
# s4_scaler.py — vì sao fp16 cần GradScaler còn bf16 thì không
import numpy as np
np.seterr(over="ignore")                                   # tắt cảnh báo tràn số khi ép sang fp16

g = np.array([3e-4, 2e-6, 5e-8, 1e-9], dtype=np.float32)   # gradient thật (FP32)
bf16_like = lambda x: (np.asarray(x, np.float32).view(np.uint32) & 0xFFFF0000).view(np.float32)  # cắt còn bf16

print("fp16 truc tiep:", g.astype(np.float16))
print("bf16 truc tiep:", bf16_like(g))
S = np.float32(2.0**16)                                    # init_scale mặc định của GradScaler
scaled = (g * S).astype(np.float16)                        # backward chạy trên loss*S
print("fp16 sau khi nhan 2^16:", scaled)
print("chia lai cho 2^16 (FP32):", scaled.astype(np.float32) / S)

# GradScaler tự chỉnh S: gặp inf thì bỏ bước và giảm một nửa
big = np.array([2.0], np.float32)                          # gradient lớn
for step in range(3):
    s16 = (big * S).astype(np.float16)
    if not np.isfinite(s16).all():
        print(f"buoc {step}: S={S:.0f} -> {s16[0]} => bo qua optimizer.step, S giam con {S*0.5:.0f}")
        S *= 0.5
    else:
        print(f"buoc {step}: S={S:.0f} -> {s16[0]} => cap nhat binh thuong")
```

Kết quả thật:

```bash
fp16 truc tiep: [3.e-04 2.e-06 6.e-08 0.e+00]
bf16 truc tiep: [2.9945374e-04 1.9967556e-06 4.9825758e-08 9.9680619e-10]
fp16 sau khi nhan 2^16: [1.966e+01 1.311e-01 3.277e-03 6.557e-05]
chia lai cho 2^16 (FP32): [2.9993057e-04 2.0004809e-06 5.0000381e-08 1.0004442e-09]
buoc 0: S=65536 -> inf => bo qua optimizer.step, S giam con 32768
buoc 1: S=32768 -> inf => bo qua optimizer.step, S giam con 16384
buoc 2: S=16384 -> 32768.0 => cap nhat binh thuong
```

fp16 trực tiếp làm 5 × 10⁻⁸ thành 6 × 10⁻⁸ (sai 20%) và 10⁻⁹ thành 0. bf16 giữ được cả bốn số, chỉ sai ở chữ số thứ ba. Nhân S rồi chia lại thì fp16 cũng giữ được cả bốn số.

**Trong `bench.py`**, ba kiểu chạy cùng một vòng lặp: `--dtype fp32`, `--dtype bf16`, `--dtype fp16`. Với fp16, `scaler.scale(loss).backward()` nhân S, `scaler.unscale_(opt)` chia lại trước khi cắt chuẩn gradient, `scaler.step(opt)` bỏ bước nếu có inf, `scaler.update()` chỉnh S. Phải `unscale_` trước `clip_grad_norm_`, nếu không ngưỡng 1,0 sẽ áp lên gradient đã bị nhân 65.536 lần. Trên RTX 5060 hãy dùng bf16; fp16 chỉ để so sánh trong Lab 7.

**Trên Mac M3 (MPS):** mã nguồn PyTorch có đăng ký autocast cho MPS, với danh sách phép tính 16 bit (`matmul`, `linear`, `bmm`, `scaled_dot_product_attention`...) và phép tính fp32 (`layer_norm`, `softmax`, `log_softmax`...), kiểu mặc định là float16 ([autocast\_mode.cpp](https://raw.githubusercontent.com/pytorch/pytorch/main/aten/src/ATen/autocast_mode.cpp)). [Tài liệu Apple Silicon của Hugging Face Transformers](https://huggingface.co/docs/transformers/main/perf_train_special.md) ghi MPS hỗ trợ cả bf16 và fp16, nhưng bf16 cần macOS 14.0 trở lên. Tuần 10 để Mac chạy fp32 (`nullcontext()`) cho an toàn. Muốn thử trên Mac, chạy `python bench.py --dtype bf16 --batch_size 16` và đọc kỹ cảnh báo: nếu kiểu không được hỗ trợ, autocast chỉ in cảnh báo rồi tự tắt, và bạn sẽ đo nhầm fp32 mà tưởng là bf16.

**Liên hệ LLM:** cách train "trọng số gốc fp32, tính toán 16 bit, nhân loss" ra đời từ bài [Mixed Precision Training (Micikevicius et al. 2017, arXiv 1710.03740)](https://arxiv.org/abs/1710.03740). Bài này đề xuất giữ một bản trọng số single-precision và scale loss cho fp16. Khi GPU có bf16, bước scale loss thành thừa; bản trọng số fp32 thì vẫn giữ.

### 5. torch.compile: gộp kernel, bớt đi lại với VRAM

**Vì sao cần:** ở chế độ thường (eager), mỗi dòng PyTorch là một kernel riêng. Kernel đọc tensor từ VRAM, tính, rồi ghi kết quả về VRAM để kernel sau đọc lại. Với phép tính từng phần tử (cộng, GELU, dropout, LayerNorm), thời gian chủ yếu nằm ở việc đọc ghi, không phải ở phép tính. Python cũng tốn thời gian đặt từng kernel một.

**Trực giác:** nấu ba món mà mỗi món lại đi chợ mua nguyên liệu riêng. `torch.compile` gộp chuyến đi chợ: nó đọc cả đoạn code, dựng thành một đồ thị phép tính (phần TorchDynamo), rồi sinh kernel mới gộp nhiều phép vào một (phần TorchInductor). Theo [hướng dẫn torch.compiler](https://docs.pytorch.org/docs/2.14/user_guide/torch_compiler/torch.compiler_get_started.html), "tối ưu quan trọng nhất mà inductor làm là fusion". Ví dụ của trang đó là `cos` rồi `sin`: tách riêng cần 2 lần đọc và 2 lần ghi; gộp lại còn 1 lần đọc và 1 lần ghi, số tạm nằm trong thanh ghi. Trên GPU, Inductor sinh kernel bằng **Triton**. Triton là ngôn ngữ viết kernel GPU bằng Python; ta sẽ tự viết kernel Triton ở phần CUDA của giáo trình.

**Ví dụ số tính tay:** tensor ẩn của FeedForward có shape (B, T, 4d) = (64, 256, 1536).

1. Số phần tử: 64 × 256 × 1536 = 25.165.824. Ở bf16 (2 byte), mỗi lần đọc hoặc ghi cả tensor là 50 MB.
2. Ba phép nối nhau, tách riêng: 3 kernel × (đọc 50 + ghi 50) = 302 MB. Với băng thông 448 GB/s của RTX 5060 ([flopper.io](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb)), mất khoảng 0,67 ms.
3. Gộp lại: đọc 50 + ghi 50 = 101 MB, khoảng 0,22 ms. Nhanh gấp 3 lần cho đoạn này.
4. So với phép nhân `fc` ngay trước đó: 2 × 64 × 256 × 384 × 1536 = 19,3 GFLOP, khoảng 0,50 ms ở 38,4 TFLOPS. Ba phép từng phần tử nhỏ bé lại tốn thời gian hơn cả phép nhân ma trận lớn.

**Công thức** (n = số phần tử, k = số phép nối nhau, b = byte mỗi số, BW = băng thông VRAM):

```latex
t_{\text{tách}} \approx \frac{2\,k\,n\,b}{BW}, \qquad t_{\text{gộp}} \approx \frac{2\,n\,b}{BW}, \qquad \frac{t_{\text{tách}}}{t_{\text{gộp}}} = k
```

**Code** (đã chạy; chỉ là phép đếm byte, không cần GPU):

```python
# s5_fuse.py — vì sao gộp kernel (fusion) giúp: đếm byte đọc/ghi VRAM
B, T, d = 64, 256, 384
n = B * T * 4 * d                 # tensor ẩn của FeedForward: (B, T, 4d)
byte = 2                          # bf16
bw = 448e9                        # băng thông VRAM RTX 5060: 448 GB/s

for k in [1, 2, 3]:               # k phép từng-phần-tử nối nhau, ví dụ cộng bias -> GELU -> dropout
    unfused = 2 * k * n * byte    # mỗi kernel đọc n số và ghi n số
    fused = 2 * n * byte          # gộp: đọc 1 lần, ghi 1 lần, số tạm nằm trong thanh ghi
    print(f"k={k}: tach rieng {unfused/1e6:5.0f} MB ~ {unfused/bw*1e3:.2f} ms | "
          f"gop {fused/1e6:4.0f} MB ~ {fused/bw*1e3:.2f} ms")

flop_mm = 2 * B * T * d * 4 * d   # phép nhân fc ngay trước đó
print(f"de so sanh: matmul fc {flop_mm/1e9:.1f} GFLOP ~ {flop_mm/38.4e12*1e3:.2f} ms o 38,4 TFLOPS")
```

Kết quả thật:

```bash
k=1: tach rieng   101 MB ~ 0.22 ms | gop  101 MB ~ 0.22 ms
k=2: tach rieng   201 MB ~ 0.45 ms | gop  101 MB ~ 0.22 ms
k=3: tach rieng   302 MB ~ 0.67 ms | gop  101 MB ~ 0.22 ms
de so sanh: matmul fc 19.3 GFLOP ~ 0.50 ms o 38,4 TFLOPS
```

**Bật trong `train.py`:** thêm hai dòng sau khi tạo optimizer, rồi đổi `model(x, y)` trong vòng train và `estimate_loss` thành `train_model(x, y)`:

```python
train_model = torch.compile(model) if device == "cuda" else model   # model gốc vẫn giữ để lưu checkpoint
print("dang bien dich, buoc dau se cham...")
```

Giữ riêng biến `model` gốc có hai lợi ích. Thứ nhất, `model.state_dict()` vẫn có tên khoá như cũ. Nếu lưu từ model đã compile, các khoá có thêm tiền tố `_orig_mod.`; nanoGPT phải xử lý đúng tiền tố này khi nạp lại (`unwanted_prefix = '_orig_mod.'` trong [train.py của nanoGPT](https://raw.githubusercontent.com/karpathy/nanoGPT/master/train.py)). Thứ hai, bạn vẫn đổi được `use_flash` hay `use_ckpt` trên `model` trước khi compile. Với `bench.py`, chạy `python bench.py --dtype bf16 --compile`.

**Lần gọi đầu chậm.** Biên dịch xảy ra ở lần gọi đầu tiên. Trong [tutorial torch.compile](https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial.html), lần gọi đầu của bản compile mất khoảng 0,57 s, trong khi eager chỉ mất 0,029 s; từ lần sau, bản compile nhanh hơn. Với cả một GPT, thời gian biên dịch thường tính bằng chục giây; nanoGPT in sẵn dòng "compiling the model... (takes a \~minute)". Vì vậy `bench.py` có 10 bước warmup, và dòng `buoc 0` sẽ rất lớn khi có `--compile`. Train ngắn vài trăm bước thì compile có thể không đáng công.

**Trên Windows với RTX 5060.** Inductor sinh kernel Triton cho GPU, nên máy cần có Triton. Nếu `--compile` báo thiếu Triton, dùng gói [triton-windows](https://github.com/triton-lang/triton-windows). Đây là bản fork cho Windows nằm trong tổ chức triton-lang, không phải bản chính. Trang của gói ghi Blackwell sm\_120 (RTX 50xx) cần Triton ≥ 3.3, PyTorch ≥ 2.7 và CUDA ≥ 12.8. Theo bảng của trang, PyTorch 2.11 đi với Triton 3.6, nên cài bằng `pip install -U "triton-windows<3.7"`. Nếu dùng PyTorch mới hơn, tra bảng đó để chọn đúng phiên bản. Trang cũng yêu cầu cài Visual C++ Redistributable. **Trên Mac**, bài này không bật compile vì chưa kiểm được tài liệu cho MPS; dòng code trên chỉ compile khi `device == "cuda"`.

**Liên hệ LLM:** [nanoGPT](https://raw.githubusercontent.com/karpathy/nanoGPT/master/train.py) bật `compile = True` mặc định, kèm chú thích "use PyTorch 2.0 to compile the model to be faster". Các kernel viết tay nổi tiếng cho LLM, như FlashAttention ở mục 6 hay các kernel gộp LayerNorm, cũng dựa trên cùng một ý: ít đọc ghi VRAM hơn.

### 6. SDPA và FlashAttention: attention không cần ma trận T × T

**Vì sao cần:** khi `use_flash = False`, `model.py` tính `att` có shape (B, nh, T, T), ghi nó ra VRAM, đọc lại để softmax, ghi ra, đọc lại để nhân với V, và giữ nó cho backward. Bộ nhớ và lượng đọc ghi đều tăng theo T². Với T = 256 thì còn chịu được; với ngữ cảnh dài của LLM thật thì không.

**Trực giác:** GPU có hai loại bộ nhớ. VRAM (HBM, hay GDDR7 trên RTX 5060) lớn nhưng xa. SRAM trên chip thì nhỏ nhưng rất gần. FlashAttention cắt Q, K, V thành từng khối vừa SRAM, tính attention cho từng khối, và chỉ ghi kết quả cuối cùng ra VRAM. Khó khăn duy nhất là softmax cần biết cả hàng mới chuẩn hoá được. Cách gỡ là **softmax online**: với mỗi hàng, giữ số lớn nhất m và tổng l đã gặp. Khi một khối mới có số lớn hơn, nhân phần đã cộng với e^(m cũ − m mới) để sửa lại. Giống việc tính điểm trung bình cả lớp bằng cách cộng dần từng tổ, không cần xếp cả lớp ra sân cùng lúc.

Bài gốc là [FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness (Dao, Fu, Ermon, Rudra, Ré, 2022, arXiv 2205.14135)](https://arxiv.org/abs/2205.14135). Ba ý chính của bài:

- **IO-aware:** thuật toán được thiết kế để giảm số lần đọc ghi giữa HBM và SRAM, dùng tiling (cắt khối). Attention chuẩn cần Θ(Nd + N²) lần truy cập HBM; FlashAttention cần Θ(N²d²/M), với M là kích thước SRAM (Định lý 2).
- **Exact:** kết quả bằng đúng attention thường, không xấp xỉ.
- **Bộ nhớ tuyến tính theo N:** chỉ lưu đầu ra O và hai thống kê (m, ℓ) cho backward, rồi tính lại các khối của ma trận attention từ Q, K, V khi backward. Số FLOP tăng vì phải tính lại, nhưng chạy nhanh hơn. Với GPT-2 medium, bài báo đo được 75,2 GFLOP so với 66,6, nhưng chỉ 4,4 GB đọc ghi HBM so với 40,3 GB, và 7,3 ms so với 41,7 ms. Toàn bộ quá trình train, bài báo báo cáo nhanh hơn 3 lần với GPT-2 (độ dài 1K) và 15% với BERT-large (độ dài 512).

**Ví dụ số tính tay** (B = 64, 6 head, bf16 2 byte, chỉ một lớp):

1. T = 256: 64 × 6 × 256 × 256 × 2 = 50 MB. Nhỏ.
2. T = 1024: gấp 16 lần, 0,81 GB mỗi lớp. 6 lớp là 4,8 GB, đã gần hết 8 GB.
3. T = 8192: 51,5 GB mỗi lớp. Không GPU tiêu dùng nào chứa nổi. Với FlashAttention, mỗi khối 64 × 64 chỉ có 4096 điểm số, dù T bằng bao nhiêu.

**Công thức softmax online** (S\_j là khối điểm số QKᵀ/√d của khối thứ j; m, ℓ, O khởi đầu là −∞, 0, 0):

```latex
\begin{aligned}
m^{\text{mới}} &= \max\big(m,\ \operatorname{rowmax}(S_j)\big) \\
\ell &\leftarrow e^{\,m - m^{\text{mới}}}\,\ell + \operatorname{rowsum}\big(e^{\,S_j - m^{\text{mới}}}\big) \\
O &\leftarrow e^{\,m - m^{\text{mới}}}\,O + e^{\,S_j - m^{\text{mới}}}\,V_j \\
\text{kết quả} &= O / \ell
\end{aligned}
```

**Code** (đã chạy; numpy, một head, so với cách tính của nhánh `use_flash=False`):

```python
# s6_flash.py — attention theo từng khối (ý tưởng FlashAttention), không tạo ma trận T×T
import numpy as np

rng = np.random.default_rng(0)
T, hs, Bk = 256, 64, 64                          # độ dài, head_size, kích thước khối
q, k, v = (rng.standard_normal((T, hs)) for _ in range(3))
scale = 1 / np.sqrt(hs)

# Cách 1: như use_flash=False trong model.py — tạo cả ma trận (T, T)
att = (q @ k.T) * scale
att[np.triu_indices(T, 1)] = -np.inf             # causal mask
att = np.exp(att - att.max(1, keepdims=True))
ref = (att / att.sum(1, keepdims=True)) @ v

# Cách 2: duyệt K, V theo khối; chỉ giữ max m, tổng l và kết quả o cho mỗi hàng
out = np.zeros_like(q)
for i in range(0, T, Bk):                        # khối hàng của Q
    qi = q[i:i + Bk]
    m = np.full(len(qi), -np.inf); l = np.zeros(len(qi)); o = np.zeros_like(qi)
    for j in range(0, i + Bk, Bk):               # chỉ các khối K nằm trước (causal)
        s = (qi @ k[j:j + Bk].T) * scale         # (Bk, Bk): khối nhỏ, nằm vừa SRAM
        rows, cols = np.arange(i, i + Bk)[:, None], np.arange(j, j + Bk)[None, :]
        s = np.where(cols <= rows, s, -np.inf)
        m_new = np.maximum(m, s.max(1))
        p = np.exp(s - m_new[:, None])
        corr = np.exp(m - m_new)                 # chỉnh lại phần đã cộng khi max thay đổi
        l = l * corr + p.sum(1)
        o = o * corr[:, None] + p @ v[j:j + Bk]
        m = m_new
    out[i:i + Bk] = o / l[:, None]

print("sai khac lon nhat:", np.abs(out - ref).max())
print(f"bo nho diem so: ca ma tran {T*T} so, moi khoi chi {Bk*Bk} so")
for TT in [256, 1024, 8192]:                     # B=64, 6 head, bf16, chỉ một lớp
    print(f"T={TT:5d}: ma tran attention 1 lop = {64*6*TT*TT*2/1e9:7.2f} GB")
```

Kết quả thật:

```bash
sai khac lon nhat: 7.771561172376096e-16
bo nho diem so: ca ma tran 65536 so, moi khoi chi 4096 so
T=  256: ma tran attention 1 lop =    0.05 GB
T= 1024: ma tran attention 1 lop =    0.81 GB
T= 8192: ma tran attention 1 lop =   51.54 GB
```

Sai khác 7,8 × 10⁻¹⁶ là sai số làm tròn của float64: hai cách cho cùng một kết quả. Code numpy này chỉ minh hoạ thuật toán; tốc độ thật đến từ việc kernel GPU giữ các khối trong SRAM.

**Trong PyTorch:** `model.py` đã gọi `F.scaled_dot_product_attention(q, k, v, dropout_p=..., is_causal=True)` khi `use_flash = True`. Theo [tài liệu SDPA](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html), hàm này có ba cài đặt: FlashAttention-2, Memory-Efficient Attention và một cài đặt C++ (MATH) theo đúng công thức. Trên CUDA, PyTorch tự chọn kernel gộp nếu được; trên thiết bị khác như MPS thì dùng cài đặt PyTorch thường. Không truyền cùng lúc `attn_mask` và `is_causal`, vì hàm sẽ báo lỗi. Một kernel có chạy được hay không còn tuỳ GPU, kiểu số và head\_size. Script dưới đây cho bạn biết trên RTX 5060 có những backend nào (đã kiểm cú pháp; tên enum lấy từ [torch/nn/attention/\_\_init\_\_.py](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/nn/attention/__init__.py)):

```python
# sdpa_check.py — backend nào của SDPA chạy được trên GPU của bạn?
import torch
import torch.nn.functional as F
from torch.nn.attention import SDPBackend, sdpa_kernel

q = k = v = torch.randn(64, 6, 256, 64, device="cuda", dtype=torch.bfloat16)  # (B, nh, T, hs)
for be in [SDPBackend.FLASH_ATTENTION, SDPBackend.EFFICIENT_ATTENTION,
           SDPBackend.CUDNN_ATTENTION, SDPBackend.MATH]:
    try:
        with sdpa_kernel(backends=[be]):
            F.scaled_dot_product_attention(q, k, v, is_causal=True)
        print(be.name, "OK")
    except RuntimeError as e:
        print(be.name, "khong chay:", str(e).splitlines()[0])
```

So sánh trong `bench.py`: `python bench.py --dtype bf16` và `python bench.py --dtype bf16 --no_flash`. Khác biệt sẽ nằm ở cả ms/bước lẫn cột VRAM. Lưu ý nhánh `--no_flash` còn giữ thêm `last_att` cho mỗi lớp (dùng để vẽ bản đồ attention ở Tuần 10), nên tốn bộ nhớ hơn cả ước tính ở mục 2.

**Liên hệ LLM:** ngữ cảnh dài hàng chục nghìn token của LLM sẽ không thể có nếu phải tạo ma trận T × T: phép tính ở ví dụ trên cho thấy T = 8192 đã cần 51 GB cho một lớp. Bản FlashAttention-2 mà SDPA dùng là bài tiếp theo của cùng tác giả (arXiv 2307.08691), được [tài liệu SDPA](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html) dẫn trực tiếp.

### 7. Gradient accumulation: batch lớn trên GPU nhỏ

**Vì sao cần:** đôi khi bạn muốn batch lớn hơn số VRAM cho phép. Ví dụ Lab 6 so 4 cỡ model với cùng số token mỗi bước, và model lớn nhất có thể không chạy nổi B = 64 trên 8 GB. Gradient accumulation cho ra cùng một gradient như batch lớn, chỉ đổi lại là mất nhiều lần chạy hơn.

**Trực giác:** gradient của loss trung bình trên 8 mẫu bằng trung bình của gradient trên 4 nhóm 2 mẫu. PyTorch không xoá `.grad` sau `backward()` mà **cộng dồn** vào. Vậy chỉ cần gọi `backward()` 4 lần rồi mới `step()` một lần. Điều kiện duy nhất là mỗi lần phải chia loss cho 4, để "cộng 4 lần" thành "lấy trung bình".

**Ví dụ số tính tay:** một tham số, biết gradient của từng mẫu là 2, 4, 6, 8.

1. Batch 4 mẫu: gradient = (2 + 4 + 6 + 8) / 4 = 5.
2. Hai micro-batch 2 mẫu: (2 + 4) / 2 = 3 và (6 + 8) / 2 = 7. Chia loss cho 2 rồi cộng dồn: 3/2 + 7/2 = 5. Giống hệt.
3. Quên chia: 3 + 7 = 10, lớn gấp 2 = số bước tích luỹ.

**Công thức** (K = `accum`, b = micro-batch, batch hiệu dụng B\_eff = K × b):

```latex
\nabla_\theta \frac{1}{Kb}\sum_{i=1}^{Kb} \ell_i = \sum_{k=1}^{K} \nabla_\theta \left( \frac{1}{K} \cdot \underbrace{\frac{1}{b}\sum_{i \in \text{micro } k} \ell_i}_{\text{loss của micro-batch } k} \right), \qquad B_{\text{eff}} = K \times b
```

**Code** (đã chạy; hồi quy tuyến tính, gradient tính bằng công thức):

```python
# s7_accum.py — tích luỹ gradient của 4 micro-batch = gradient của 1 batch lớn
import numpy as np

rng = np.random.default_rng(0)
X = rng.standard_normal((8, 3)); y = rng.standard_normal(8)
w = rng.standard_normal(3)

def grad(Xb, yb, w):              # loss = trung bình (Xb @ w - yb)^2  ->  gradient theo w
    return 2 * Xb.T @ (Xb @ w - yb) / len(yb)

g_big = grad(X, y, w)             # một batch 8 mẫu

accum = 4                         # 4 micro-batch, mỗi cái 2 mẫu
g_acc = np.zeros(3); g_wrong = np.zeros(3)
for i in range(accum):
    Xb, yb = X[2*i:2*i+2], y[2*i:2*i+2]
    g_acc += grad(Xb, yb, w) / accum   # = backward của (loss / accum): .grad tự cộng dồn
    g_wrong += grad(Xb, yb, w)         # quên chia

print("batch 8         :", np.round(g_big, 6))
print("4 x 2, chia 4   :", np.round(g_acc, 6), "| bang nhau:", np.allclose(g_big, g_acc))
print("4 x 2, quen chia:", np.round(g_wrong, 6), "| ti le:", np.round(g_wrong / g_big, 3))
```

Kết quả thật:

```bash
batch 8         : [-0.113863  0.633759 -0.490245]
4 x 2, chia 4   : [-0.113863  0.633759 -0.490245] | bang nhau: True
4 x 2, quen chia: [-0.455454  2.535036 -1.960979] | ti le: [4. 4. 4.]
```

**Sửa `train.py` của Tuần 10:** thêm `ap.add_argument("--accum", type=int, default=1)`, rồi thay phần thân của một bước train bằng đoạn sau (đã kiểm cú pháp trong `bench.py`, hàm `train_step`):

```python
for g in optimizer.param_groups:
    g["lr"] = get_lr(it)
optimizer.zero_grad(set_to_none=True)          # xoá MỘT lần, trước vòng micro-batch
for micro in range(args.accum):
    x, y = get_batch("train")
    with ctx:
        _, loss = model(x, y)
    (loss / args.accum).backward()             # .grad cộng dồn qua các micro-batch
torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)   # cắt trên gradient đã đủ
optimizer.step()
n_tok += x.numel() * args.accum
```

Ví dụ: `python train.py --batch_size 16 --accum 4` cho batch hiệu dụng 64, giống `--batch_size 64` về mặt toán. Activation chỉ còn khoảng 1/4. Phần cố định 222 MB thì giữ nguyên. `get_lr`, `warmup` và `max_iters` vẫn đếm theo bước optimizer, không theo micro-batch.

Hai điểm khác với batch lớn thật. Thứ nhất, dropout lấy mẫu riêng cho từng micro-batch, điều này không ảnh hưởng kỳ vọng. Thứ hai, tốc độ thường chậm hơn một chút, vì mỗi micro-batch nhỏ làm GPU làm việc kém hiệu quả hơn. Vì vậy chỉ dùng accumulation khi batch lớn không vừa VRAM. Chạy `python bench.py --dtype bf16 --batch_size 16 --accum 4` rồi so ms/bước với `--batch_size 64`.

**Quên chia vẫn có thể train được, và đó là lý do lỗi này khó phát hiện.** AdamW chia gradient cho căn của trung bình bình phương gradient, nên gradient lớn gấp 4 cho bước cập nhật gần như nhau. Nhưng `clip_grad_norm_(..., 1.0)` sẽ cắt thường xuyên hơn, `norm` in ra sai, và đổi `accum` sẽ làm hành vi train thay đổi. Cứ chia cho đúng.

**Liên hệ LLM:** [nanoGPT](https://raw.githubusercontent.com/karpathy/nanoGPT/master/train.py) khi tái tạo GPT-2 dùng `batch_size = 12` (micro-batch), `block_size = 1024` và `gradient_accumulation_steps = 5 * 8`. Mỗi bước vì thế có 12 × 1024 × 40 = 491.520 token; trên một GPU, toàn bộ con số này đến từ tích luỹ. Dòng chia loss của nó có chú thích "scale the loss to account for gradient accumulation". Khi train trên nhiều GPU, công thức `tokens_per_iter` của nanoGPT có thêm thừa số `ddp_world_size` (số GPU).

### 8. Activation checkpointing: đổi phép tính lấy bộ nhớ

**Vì sao cần:** mục 2 cho thấy activation tỉ lệ với B × T × L. Khi model sâu hơn hoặc T dài hơn, activation là thứ đầu tiên làm tràn VRAM. Gradient accumulation (mục 7) giảm B; checkpointing giảm phần activation mà không phải giảm B.

**Trực giác:** bình thường, forward ghi lại mọi kết quả trung gian bên trong mỗi Block để backward dùng. Với checkpointing, forward chỉ ghi **đầu vào** của mỗi Block rồi vứt phần còn lại. Đến lúc backward cần, nó chạy lại forward của riêng Block đó từ đầu vào đã lưu. Giống làm bài toán dài mà chỉ ghi đáp số từng bước lớn: cần kiểm lại bước nào thì tính lại bước đó. Theo docstring của [torch.utils.checkpoint](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/utils/checkpoint.py), các tensor tạo ra trong hàm được checkpoint không được giữ đến backward, và chúng được tính lại bằng cách gọi hàm một lần nữa trong backward.

**Ví dụ số tính tay** (B = 64, T = 256, d = 384, L = 6):

1. Không checkpoint: 34 × B × T × d × L = 1283 MB (mục 2).
2. Checkpoint mỗi Block: mỗi lớp chỉ giữ đầu vào (B, T, d) ở 16 bit, tức 2 × 64 × 256 × 384 = 12,6 MB. Nhân 6 lớp: 75 MB. Khi backward tính lại một Block, Block đó tạm cần thêm 214 MB. Đỉnh là khoảng 289 MB, giảm gần 1 GB.
3. Phép tính thêm: forward của 6 Block chạy hai lần. 6 Block có 10.639.872 tham số; forward tốn 2 FLOP mỗi tham số mỗi token, cộng phần attention 4 × L × T × d. Tổng cộng tăng từ 90,4 lên 114,0 MFLOP mỗi token, tức +26%.
4. Logits (1342 MB) nằm ngoài các Block nên không giảm. Với model của ta, checkpointing chỉ cắt được chưa tới một nửa tổng bộ nhớ: từ 2848 MB xuống 1640 MB theo mục 2, hay khoảng 1854 MB nếu tính cả một Block đang được tính lại (222 + 289 + 1342). Trước khi bật, hãy xem phần nào đang chiếm chỗ.

**Công thức** (Korthikanti et al. 2022: checkpoint toàn bộ đưa activation về 2sbhL):

```latex
M_{\text{act}}^{\text{ckpt}} \approx 2\,sbh\,L + 34\,sbh, \qquad \frac{\text{FLOP}^{\text{ckpt}}}{\text{FLOP}} \approx \frac{6N + 12LTd + (2N_{\text{block}} + 4LTd)}{6N + 12LTd}
```

Số hạng 34sbh là một Block đang được tính lại. Nếu N gần bằng N\_block (model lớn, embedding nhỏ so với phần còn lại), tỉ số FLOP tiến tới 8N / 6N ≈ 1,33. [Bài Korthikanti](https://arxiv.org/abs/2205.05198) ghi nhận checkpoint toàn bộ làm chậm 30–40% trong thực tế.

**Code 1** (đã chạy; đếm bộ nhớ và FLOP):

```python
# s8_ckpt.py — activation checkpointing: tiết kiệm bao nhiêu bộ nhớ, tốn thêm bao nhiêu FLOP
N, L, T, d, B = 13_884_672, 6, 256, 384, 64
n_blk = L * (12 * d * d + 10 * d)              # 6 Block: qkv 3d², proj d²+d, fc 4d²+4d, proj 4d²+d, 2 LN 4d
flops_train = 6 * N + 12 * L * T * d           # forward + backward, mỗi token (như Tuần 10)
flops_extra = 2 * n_blk + 4 * L * T * d        # forward lại các Block trong backward
print(f"tham so trong Block: {n_blk:,} / {N:,}")
print(f"FLOP moi token: {flops_train/1e6:.1f}M -> {(flops_train+flops_extra)/1e6:.1f}M "
      f"(+{flops_extra/flops_train*100:.0f}%)")
act_full = 34 * B * T * d * L                  # lưu hết
act_ckpt = 2 * B * T * d * L + 34 * B * T * d  # chỉ lưu đầu vào mỗi Block + 1 Block đang tính lại
print(f"activation: {act_full/1e6:.0f} MB -> {act_ckpt/1e6:.0f} MB (dinh, ke ca 1 Block tinh lai)")
```

Kết quả thật:

```bash
tham so trong Block: 10,639,872 / 13,884,672
FLOP moi token: 90.4M -> 114.0M (+26%)
activation: 1283 MB -> 289 MB (dinh, ke ca 1 Block tinh lai)
```

Số 10.639.872 khớp với bảng đếm tham số của Tuần 10: 13.884.672 trừ `tok_emb` 3.145.728, `pos_emb` 98.304 và `ln_f` 768.

**Code 2 — ba chỗ sửa trong `model.py`** (đã kiểm cú pháp). Thêm import, thêm cờ `use_ckpt`, và bọc mỗi Block bằng `checkpoint` khi đang train:

```python
# Ba chỗ sửa trong model.py (Tuần 10) để bật activation checkpointing
from torch.utils.checkpoint import checkpoint      # (1) thêm cạnh các dòng import


class GPT(nn.Module):
    def __init__(self, cfg: GPTConfig):
        super().__init__()
        self.cfg = cfg
        self.use_ckpt = False                       # (2) mặc định tắt
        # ... phần còn lại giữ nguyên ...

    def forward(self, idx, targets=None):
        B, T = idx.shape
        pos = torch.arange(T, device=idx.device)
        x = self.drop(self.tok_emb(idx) + self.pos_emb(pos))
        for blk in self.blocks:                     # (3) thay vòng for cũ
            if self.use_ckpt and self.training:
                x = checkpoint(blk, x, use_reentrant=False)   # không lưu activation bên trong Block
            else:
                x = blk(x)
        logits = self.lm_head(self.ln_f(x))
        # ... phần tính loss giữ nguyên ...
```

Ba điều cần biết khi dùng `checkpoint`:

- Luôn truyền `use_reentrant` một cách tường minh. Docstring viết: tham số này nên được truyền rõ, khuyên dùng `use_reentrant=False`, và cảnh báo rằng từ bản 2.9 sẽ báo lỗi nếu không truyền.
- Dropout vẫn đúng. `preserve_rng_state` mặc định là `True`: trạng thái sinh số ngẫu nhiên được lưu lại, nên lần forward thứ hai tạo đúng mặt nạ dropout của lần đầu.
- Chỉ bật khi `self.training`. Lúc `estimate_loss` hay `generate` không có backward nên không có gì để tiết kiệm.

So sánh trong `bench.py`: `python bench.py --dtype bf16` và `python bench.py --dtype bf16 --ckpt`. Cột VRAM sẽ giảm, ms/bước sẽ tăng. Theo tính toán trên, MFU cũng giảm: công thức MFU (mục 9) không tính FLOP tính lại, nên phần việc thêm này không được cộng điểm. Nếu VRAM đã đủ, checkpointing chỉ làm chậm.

**Liên hệ LLM:** train model lớn trên GPU có hạn thường phải checkpoint. Bài [Korthikanti et al. 2022](https://arxiv.org/abs/2205.05198) đề xuất chỉ tính lại những phần tốn nhiều bộ nhớ nhưng ít FLOP (chọn lọc), thay vì tính lại cả Block. Kết hợp với chia model ra nhiều GPU, cách này giảm bộ nhớ activation 5 lần và giảm hơn 90% thời gian tốn thêm do tính lại. Bài PaLM gọi việc tính lại này là rematerialization, và đó chính là chỗ khác nhau giữa MFU và HFU ở mục 9.

### 9. MFU: chấm điểm GPU đang làm được bao nhiêu

**Vì sao cần:** token/giây cho biết nhanh hay chậm, nhưng không cho biết còn bao nhiêu để cải thiện. 100 nghìn token/giây là tốt hay tệ còn tuỳ model to hay nhỏ và GPU mạnh hay yếu. MFU quy mọi thứ về một con số phần trăm so với giới hạn lý thuyết của phần cứng.

**Trực giác:** MFU (Model FLOPs Utilization) là "điểm thi" của vòng train. Tử số là số FLOP mà model **cần** cho mỗi token, nhân token/giây. Mẫu số là số FLOP mà GPU **có thể** làm mỗi giây. Bài [PaLM (Chowdhery et al. 2022, arXiv 2204.02311)](https://arxiv.org/abs/2204.02311) định nghĩa MFU là tỉ số giữa thông lượng quan sát được (token/giây) và thông lượng tối đa lý thuyết khi chạy ở đỉnh FLOPs. Tử số chỉ tính phép tính cần cho forward và backward, không tính phần tính lại (rematerialization) của mục 8. Nếu tính cả phần đó thì gọi là HFU (hardware FLOPs utilization). Vì vậy, đổi cách cài đặt không làm MFU "đẹp giả" được.

**Ví dụ số tính tay:**

1. FLOP mỗi token: 6N = 6 × 13.884.672 = 83,3 triệu. 12LTd = 12 × 6 × 256 × 384 = 7,1 triệu. Tổng 90,4 triệu, khớp với dòng `FLOPs moi token: 90 MFLOP` của Tuần 10.
2. Số hạng 12LTd là attention: mỗi lớp, mỗi token tính QKᵀ (2Td FLOP) và nhân với V (2Td), forward là 4Td. Backward gấp đôi forward, nên tổng là 12Td mỗi lớp. Số hạng 6N là mọi phép nhân với trọng số: 2N forward + 4N backward.
3. Đỉnh bf16 dense của RTX 5060 (**ước lượng**, xem dưới): 38,4 TFLOPS.
4. Giả sử `bench.py` đo được 100.000 token/giây (số giả định, không phải số đo). FLOP đạt được: 90,4 × 10⁶ × 10⁵ = 9,04 × 10¹² = 9,04 TFLOPS. MFU = 9,04 / 38,4 = 23,5%.

**Công thức** (theo PaLM Phụ lục B, dạng mà [nanoGPT](https://raw.githubusercontent.com/karpathy/nanoGPT/master/model.py) viết là `flops_per_token = 6*N + 12*L*H*Q*T`, với H × Q = số head × head\_size = d):

```latex
\mathrm{MFU} = \frac{(6N + 12\,L\,T\,d) \times \text{token/giây}}{\text{đỉnh FLOPS của GPU}}
```

Mẫu số phải cùng kiểu số với lúc chạy: train bf16 thì chia cho đỉnh bf16, train fp32 thì chia cho đỉnh fp32 (`--peak_tflops 19.2`). Và phải là đỉnh **dense**: số sparse chỉ đạt được khi trọng số có cấu trúc thưa 2:4, model của ta không có.

**Đỉnh của RTX 5060 lấy từ đâu.** NVIDIA không công bố con số bf16 TFLOPS cho RTX 5060. [Trang sản phẩm](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/) chỉ ghi 3840 CUDA core, xung boost 2,50 GHz, 8 GB GDDR7, bus 128-bit và "614 AI TOPS", không chú thích đó là kiểu số nào hay có dùng sparsity không. [Whitepaper RTX Blackwell](https://images.nvidia.com/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf) có bảng đầy đủ, nhưng chỉ cho 5090, 5080, 5070 Ti và 5070. Ta suy ra như sau:

| Card | SM | Boost (MHz) | FP32 (TFLOPS) | TF32 tensor, dense/sparse | BF16 tensor (cộng dồn FP32), dense/sparse | Nguồn |
| --- | --- | --- | --- | --- | --- | --- |
| RTX 5070 | 48 | 2512 | 30,9 | 30,9 / 61,7 | 61,7 / 123,5 | whitepaper NVIDIA |
| RTX 5060 | 30 | 2500 | 19,2 | ≈ 19,2 / 38,4 | **≈ 38,4** / 76,8 | ước lượng: cùng 512 FLOP/chu kỳ/SM như 5070 |

[flopper.io](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb) liệt kê RTX 5060 có 30 SM, BF16 dense 38 TFLOPS và FP4 sparse 2:4 là 614 TFLOPS. Con số 614 khớp "614 AI TOPS" của NVIDIA và bằng đúng 16 lần 38,4, nên ước lượng nhất quán. Dù vậy, hãy coi 38,4 TFLOPS là **ước lượng**. Xung thật khi chạy còn tuỳ nhiệt độ và công suất, nên MFU của bạn có thể lệch vài phần trăm.

**Code** (đã chạy):

```python
# s9_mfu.py — MFU: GPU đang làm được bao nhiêu phần trăm sức tối đa?
N, L, T, d = 13_884_672, 6, 256, 384
flops_tok = 6 * N + 12 * L * T * d               # PaLM, Appendix B (H·Q = d)
print(f"FLOP moi token: 6N = {6*N/1e6:.1f}M, 12LTd = {12*L*T*d/1e6:.1f}M, tong {flops_tok/1e6:.1f}M")

# Đỉnh bf16 dense của RTX 5060: ƯỚC LƯỢNG, suy ra từ whitepaper (NVIDIA không công bố số này cho 5060)
per_sm_clk = 61.7e12 / (48 * 2.512e9)            # RTX 5070: 61,7 TFLOPS, 48 SM, 2512 MHz
peak_bf16 = 30 * 2.50e9 * round(per_sm_clk)      # RTX 5060: 30 SM, 2,50 GHz
peak_fp32 = 3840 * 2 * 2.50e9                    # 3840 CUDA core × 2 FLOP (FMA) × xung
print(f"FLOP/chu ky/SM (bf16 dense): {per_sm_clk:.0f}")
print(f"RTX 5060 uoc luong: bf16 dense {peak_bf16/1e12:.1f} TFLOPS, fp32 {peak_fp32/1e12:.1f} TFLOPS")

for tok_s in [50e3, 100e3, 200e3]:               # GIẢ ĐỊNH, thay bằng số bench.py in ra
    achieved = flops_tok * tok_s
    print(f"{tok_s/1e3:4.0f}k tok/s -> {achieved/1e12:5.2f} TFLOPS -> MFU {achieved/peak_bf16*100:4.1f}%")
```

Kết quả thật:

```bash
FLOP moi token: 6N = 83.3M, 12LTd = 7.1M, tong 90.4M
FLOP/chu ky/SM (bf16 dense): 512
RTX 5060 uoc luong: bf16 dense 38.4 TFLOPS, fp32 19.2 TFLOPS
  50k tok/s ->  4.52 TFLOPS -> MFU 11.8%
 100k tok/s ->  9.04 TFLOPS -> MFU 23.5%
 200k tok/s -> 18.08 TFLOPS -> MFU 47.1%
```

Ba dòng cuối dùng token/giây giả định để bạn thấy cách đọc. Dòng cuối của `bench.py` đã tự tính MFU từ số đo thật, theo đúng công thức này. MFU của model 13,9M trên một GPU tiêu dùng thường thấp hơn nhiều so với model lớn: các phép nhân ma trận với d = 384 còn nhỏ, và phần từng-phần-tử (mục 5) cùng AdamW (mục 10) chiếm tỉ lệ lớn hơn. Đừng so MFU của bạn với số của PaLM; hãy so MFU trước và sau mỗi tối ưu trên cùng máy.

**Liên hệ LLM:** bảng 3 của PaLM so MFU của các lần train lớn: GPT-3 175B trên V100 đạt 21,3%; Gopher 280B trên TPU v3 đạt 32,5%; Megatron-Turing NLG 530B trên A100 đạt 30,2%; PaLM 540B trên 6144 chip TPU v4 đạt 46,2%. HFU của PaLM, tính cả phần tính lại, là 57,8%. Ngay cả các đội mạnh nhất cũng chỉ dùng được khoảng một nửa sức GPU. [nanoGPT](https://raw.githubusercontent.com/karpathy/nanoGPT/master/model.py) tính MFU so với `312e12`, chú thích "A100 GPU bfloat16 peak flops is 312 TFLOPS".

### 10. Các nút thắt ngoài GPU: dữ liệu, PCIe, AdamW, eval

**Vì sao cần:** nếu GPU phải chờ CPU đưa dữ liệu hoặc chờ Python, mọi tối ưu ở mục 3–8 đều vô ích. `bench.py` cố ý tạo token ngay trên GPU để loại bỏ phần này. `train.py` thật thì có đủ: đọc memmap, chép qua PCIe, chạy AdamW, chạy eval.

**Trực giác:** một dây chuyền chỉ nhanh bằng khâu chậm nhất. Cách tìm khâu chậm là đo riêng từng khâu, rồi so với thời gian một bước train (vài chục đến vài trăm ms).

**Ví dụ số tính tay:**

1. **PCIe.** RTX 5060 dùng giao tiếp PCIe 5.0 x8 ([TechSpot](https://www.techspot.com/review/2992-nvidia-geforce-rtx-5060/)). CPU Ryzen 5 4600G chỉ có PCIe 3.0 ([B&H](https://www.bhphotovideo.com/c/product/1710573-REG/amd_100_100000147box_ryzen_5_g_series_4600g.html)), nên card chạy ở 3.0 x8. Theo [bảng của Wikipedia](https://en.wikipedia.org/wiki/PCI_Express), đó là 7,877 GB/s mỗi chiều, so với 31,508 GB/s nếu là 5.0 x8: chậm hơn 4 lần. Một batch x, y kiểu int64 nặng 2 × 64 × 256 × 8 = 262 KB, chép mất 262.144 / 7,877 × 10⁹ ≈ 33 µs. Không đáng kể. PCIe 3.0 chỉ gây hại khi chép nhiều, ví dụ nạp model lớn, chép tensor lớn về CPU mỗi bước.
2. **AdamW.** Mỗi bước, với mỗi tham số, optimizer đọc w, g, m, v và ghi w, m, v: 7 × 4 byte. 13.884.672 × 28 = 389 MB, ít nhất 0,87 ms ở 448 GB/s. Bản không gộp còn chậm hơn, vì nó chạy vài kernel nhỏ cho từng tensor tham số, và GPT của ta có 70 tensor tham số.
3. **Eval.** `estimate_loss` chạy 2 tập × 50 batch forward, cứ mỗi 100 bước. Forward tốn khoảng 2N trong 6N FLOP của một bước train, tức 1/3. 100 forward ≈ 33 bước train, nên cả lần train dài thêm khoảng 33%. Cột `tok_per_s` của Tuần 10 không tính eval, nên thời gian thật sẽ dài hơn con số suy từ `tok_per_s`.

**Công thức** (thời gian một bước khi các khâu chạy nối tiếp; nếu chép dữ liệu chồng lên phần tính được thì thay tổng bằng max):

```latex
t_{\text{bước}} \approx t_{\text{batch (CPU)}} + \frac{\text{byte}_{x,y}}{BW_{\text{PCIe}}} + t_{\text{forward+backward}} + \frac{28N}{BW_{\text{VRAM}}} + t_{\text{Python}}
```

**Code** (đã chạy trên CPU sandbox; phần 1 dùng đúng hàm `get_batch` của Tuần 10 với file giả 15 triệu token):

```python
# s10_io.py — các nút thắt ngoài GPU: đọc batch, PCIe, AdamW, eval
import os, tempfile, time
import numpy as np

# 1) get_batch của Tuần 10 trên CPU (file giả 15 triệu token uint16)
path = os.path.join(tempfile.mkdtemp(), "train.bin")
np.random.default_rng(0).integers(0, 8192, 15_000_000, dtype=np.uint16).tofile(path)
data = np.memmap(path, dtype=np.uint16, mode="r")
rng = np.random.default_rng(1337)
B, T = 64, 256

def get_batch():
    ix = rng.integers(0, len(data) - T - 1, size=B)
    x = np.stack([data[i:i + T].astype(np.int64) for i in ix])
    y = np.stack([data[i + 1:i + 1 + T].astype(np.int64) for i in ix])
    return x, y

for _ in range(3):
    get_batch()
t0 = time.perf_counter()
for _ in range(100):
    x, y = get_batch()
print(f"get_batch tren CPU: {(time.perf_counter() - t0) / 100 * 1e3:.2f} ms/lan")

# 2) chép x, y sang GPU qua PCIe
nbytes = x.nbytes + y.nbytes
for name, bw in [("PCIe 3.0 x8", 7.877e9), ("PCIe 5.0 x8", 31.508e9)]:
    print(f"{name}: {nbytes/1e3:.0f} KB -> {nbytes/bw*1e6:.0f} us")

# 3) AdamW: mỗi bước đọc w, g, m, v và ghi w, m, v (FP32)
N = 13_884_672
adam_bytes = N * 4 * 7
print(f"AdamW doc+ghi {adam_bytes/1e6:.0f} MB/buoc -> it nhat {adam_bytes/448e9*1e3:.2f} ms o 448 GB/s")

# 4) estimate_loss: 2 split x 50 batch forward, mỗi 100 bước train
fwd_per_train = 2 / 6                          # forward ~2N, train ~6N FLOP mỗi token
print(f"eval ton them ~{2 * 50 * fwd_per_train / 100 * 100:.0f}% thoi gian so voi chi train")
```

Kết quả thật:

```bash
get_batch tren CPU: 0.79 ms/lan
PCIe 3.0 x8: 262 KB -> 33 us
PCIe 5.0 x8: 262 KB -> 8 us
AdamW doc+ghi 389 MB/buoc -> it nhat 0.87 ms o 448 GB/s
eval ton them ~33% thoi gian so voi chi train
```

Cách đọc và việc cần làm:

- **Dữ liệu: đã đủ nhanh.** `get_batch` mất dưới 1 ms trên CPU sandbox, nhỏ so với một bước train. `train.py` đã dùng `pin_memory()` và `non_blocking=True`. Theo [CUDA semantics](https://docs.pytorch.org/docs/stable/notes/cuda.html), chép từ RAM đã ghim (pinned) sang GPU nhanh hơn nhiều, và `non_blocking=True` cho phép việc chép chạy chồng lên phần tính. Nếu sau này dùng `torch.utils.data.DataLoader` (ví dụ dữ liệu cần tokenize ngay khi đọc), bật `pin_memory=True` và thử `num_workers` > 0 để CPU chuẩn bị batch sau trong lúc GPU tính batch trước. Trang đó cũng cảnh báo dùng pinned memory quá nhiều có thể gây vấn đề khi thiếu RAM.
- **PCIe 3.0 x8: không phải vấn đề khi train model nhỏ.** Điều cần tránh là đồng bộ không cần thiết. `loss.item()`, `print(loss)` hay `.cpu()` ở mỗi bước bắt CPU chờ GPU xong rồi mới chép về, khiến hai bên không còn chạy song song. `train.py` chỉ gọi `.item()` trong `estimate_loss`, đúng cách.
- **Fused AdamW: đã bật.** `train.py` tạo AdamW với `fused=(device == "cuda")`. Theo [docstring optimizer](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/optim/optimizer.py), bản foreach và fused thường nhanh hơn bản vòng for từng tensor; khi không chỉ định, PyTorch mặc định thử foreach trên CUDA chứ không chọn fused. Foreach tốn thêm bộ nhớ đỉnh cỡ bằng kích thước tham số. Trên Mac, [adamw.py](https://raw.githubusercontent.com/pytorch/pytorch/main/torch/optim/adamw.py) ghi có một bản thử nghiệm của Adam và AdamW cho MPS hỗ trợ float32 và float16. Tuần 10 để `fused=False` trên Mac cho an toàn.
- **Eval: giảm khi cần.** Thử nghiệm nhanh thì để `--eval_iters 20` hoặc `--eval_every 250`. Khi cần đường val loss đáng tin, ví dụ để so các cỡ model, thì giữ mặc định.

**Liên hệ LLM:** khi train trên hàng nghìn GPU, khâu chậm nhất thường là đường truyền giữa các GPU, không phải bản thân phép tính. Đó là lý do các cụm train LLM dùng NVLink và mạng InfiniBand. Cách tư duy thì giống mục này: đo từng khâu, tìm khâu chậm nhất, cho các khâu chạy chồng lên nhau.

### 11. Bảng tổng kết: mỗi tối ưu giúp được gì

Mức tăng trong bảng là con số tính được từ các mục trên hoặc lấy từ nguồn đã dẫn. Đó **không phải** số đo trên máy của bạn. Kết quả thật **tuỳ máy, tự đo trong Lab 7**: mỗi lần chỉ bật thêm một cờ, chép dòng cuối của `bench.py` vào cột cuối.

| Tối ưu | Lệnh `bench.py` | Giúp gì | Mức tăng để đối chiếu | Khi nào không giúp | Bạn đo được (Lab 7) |
| --- | --- | --- | --- | --- | --- |
| Mốc gốc | `python bench.py` | — | 1× | — |  |
| TF32 | `--tf32` | tốc độ matmul fp32 | Đỉnh TF32 dense bằng fp32 trên GeForce RTX 50 (whitepaper), nên có thể gần 1× | khi đã bật bf16; trên Mac |  |
| bf16 autocast | `--dtype bf16` | tốc độ + activation 16 bit | Đỉnh bf16 dense gấp 2 fp32 (mục 9) | model quá nhỏ, bị nghẽn ở Python |  |
| fp16 + GradScaler | `--dtype fp16` | như bf16 | Chỉ để so sánh | GPU đã có bf16 |  |
| torch.compile | `--dtype bf16 --compile` | gộp kernel, bớt Python | Phần từng-phần-tử nhanh tới k lần (mục 5); ví dụ của tutorial đạt khoảng 2,45× | train ngắn, vì biên dịch mất thời gian; thiếu Triton |  |
| SDPA / FlashAttention | so với `--no_flash` | bỏ ma trận T×T | T = 256: tiết kiệm khoảng 755 MB (mục 2); bài báo: 3× với GPT-2 ở T = 1K | T ngắn thì lợi ít |  |
| Gradient accumulation | `--batch_size 16 --accum 4` | batch lớn khi thiếu VRAM | Activation chia cho K; tốc độ ≤ 1× | khi batch lớn đã vừa VRAM |  |
| Activation checkpointing | `--dtype bf16 --ckpt` | bớt bộ nhớ | Activation 1283 → 289 MB; +26% FLOP (mục 8) | khi VRAM đã đủ; logits là phần lớn nhất |  |
| Fused AdamW | có sẵn trên CUDA | bớt kernel nhỏ | Không dưới 0,87 ms mỗi bước cho 13,9M tham số (mục 10) | — |  |

Thứ tự nên thử trên RTX 5060: mốc gốc → bf16 → bf16 + compile → so `--no_flash` để thấy SDPA đáng giá bao nhiêu. Chỉ bật `--accum` hay `--ckpt` khi cần vừa VRAM, vì cả hai đều không làm nhanh hơn. Trên Mac M3: mốc gốc với `--batch_size 16`, sau đó thử `--dtype bf16`; bỏ qua `--compile`.

### Hiểu lầm thường gặp

- **"Bật hết tối ưu là nhanh nhất."** Không. Activation checkpointing tốn thêm khoảng 26% FLOP, còn gradient accumulation làm GPU chạy micro-batch nhỏ kém hiệu quả. Hai cái này dùng để vừa bộ nhớ, không phải để nhanh hơn.
- **"Bấm giờ quanh `model(x, y)` là đủ."** GPU chạy bất đồng bộ. Không có `torch.cuda.synchronize()` thì bạn chỉ đo thời gian xếp lệnh vào hàng đợi. Cũng đừng tính bước đầu: nó gồm cả khởi tạo và, nếu có `--compile`, cả biên dịch.
- **"`set_float32_matmul_precision("high")` đổi tensor sang kiểu khác."** Không. Tensor vẫn là fp32 và kết quả vẫn là fp32; chỉ cách nhân bên trong tensor core dùng 10 bit định trị. Muốn tính bằng bf16 thì phải dùng autocast.
- **"FlashAttention là một cách xấp xỉ attention."** Không. Bài báo gọi nó là *exact attention*. `s6_flash.py` cho sai khác 7,8 × 10⁻¹⁶, đúng bằng sai số làm tròn. Nó nhanh vì ít đọc ghi VRAM hơn, không phải vì tính ít hơn; thực ra nó tính **nhiều** FLOP hơn do phải tính lại trong backward.
- **"Quên chia loss cho `accum` thì model không học được, sẽ thấy ngay."** Thường là không thấy. AdamW gần như không bị ảnh hưởng khi gradient bị nhân lên, nên loss vẫn giảm. Lỗi chỉ lộ ra qua `clip_grad_norm_` cắt quá tay và qua việc đổi `accum` làm kết quả thay đổi. Luôn viết `(loss / accum).backward()`.
- **"MFU của RTX 5060 tính theo 614 AI TOPS."** Không. Con số 614 trùng với mức FP4 có sparsity 2:4 mà [flopper.io](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb) liệt kê. Train bf16 thì chia cho đỉnh bf16 **dense**, khoảng 38,4 TFLOPS (ước lượng). Dùng 614 thì MFU nhỏ đi 16 lần và vô nghĩa.
- **"`torch.compile` làm chậm, vì bước đầu mất cả chục giây."** Đó là thời gian biên dịch, chỉ trả một lần. Hãy so trung vị của các bước sau warmup. Với lần train 4000 bước, một phút biên dịch có đáng hay không phụ thuộc vào mỗi bước nhanh hơn bao nhiêu.

## Lab 6 — Thí nghiệm scaling với 4 cỡ model

Lab này train 4 GPT cùng kiến trúc Lab 5, chỉ khác cỡ, trên cùng 65.536.000 token Wikipedia tiếng Việt. Sau đó fit một hàm lũy thừa để thấy loss giảm theo N và theo compute C = 6ND. Có bảy bước: (0) môi trường, (1) chọn 4 cấu hình và đếm N, (2) đặt ngân sách và ước lượng thời gian, (3) chạy cả 4 bằng `scaling_run.py`, (4) fit và vẽ bằng `fit_scaling.py`, (5) bản nhỏ trên Mac, (6) README.

Mục tiêu số: bốn model có N không tính embedding là 791.808, 1.777.536, 4.734.464 và 10.640.640, trải gần 13,4 lần. Model lớn nhất chính là model Lab 5. Mỗi lần chạy thấy D = 4000 × 64 × 256 = 65.536.000 token. Bạn nộp hai hình (loss theo N, loss theo C), một bảng CSV và số mũ alpha bạn tự fit được.

Lab không viết lại model hay vòng train. Nó gọi lại đúng các file Lab 5 đã tạo: `model.py` (`GPTConfig`, `GPT`), `train.py`, `check_log.py`, `plot_utils.py`, cùng `data/viwiki/train.bin`, `val.bin`, `meta.json` do `prepare.py` ghi. `vocab_size` lấy từ `meta.json`, tức là từ `Lab4Tok`; không chỗ nào để cứng 8192.

Về các con số: N, D, C và FLOPs mỗi token tính bằng công thức và đã chạy thật trong môi trường soạn bài. Của bạn phải khớp đúng nếu V = 8192. `fit_scaling.py` đã chạy thật trên dữ liệu giả. Môi trường soạn bài không có PyTorch, nên số loss, tốc độ và thời gian trên GPU đều là ước lượng, của bạn sẽ khác.

### Cấu trúc thư mục

```
ai-roadmap/week11/
├── model.py            # chép từ week10, không sửa
├── train.py            # chép từ week10, không sửa
├── check_log.py        # chép từ week10
├── plot_utils.py       # chép từ week10
├── scale_configs.py    # bước 1 — 4 cấu hình + công thức N, FLOPs (không cần torch)
├── count_scale.py      # bước 1 — đếm N bằng công thức, rồi bằng model.py
├── scaling_run.py      # bước 2–3 — chạy train.py cho 4 cỡ, ghi CSV
├── fit_scaling.py      # bước 4 — fit lũy thừa, vẽ loss theo N và theo C
├── data/viwiki/        # train.bin, val.bin, meta.json chép từ week10 (không commit)
├── data/shakespeare/   # cho bản Mac (bước 5)
├── out_scale/          # d128/ d192/ d256/ d384/: train_log.csv, minutes.txt; scaling.csv, curves.csv
├── figures/            # scaling_N.png, scaling_C.png
└── README.md           # bước 6
```

### Bước 0 — Môi trường và file chép lại

Mục tiêu: dùng lại venv và dữ liệu của Lab 5, không tokenize lại.

**PC RTX 5060 (PowerShell):**

```bash
mkdir ai-roadmap\week11; cd ai-roadmap\week11
..\week07\.venv\Scripts\activate
copy ..\week10\model.py .
copy ..\week10\train.py .
copy ..\week10\check_log.py .
copy ..\week10\plot_utils.py .
xcopy /E /I ..\week10\data\viwiki data\viwiki
python -c "import json; m = json.load(open('data/viwiki/meta.json', encoding='utf-8')); print(m['vocab_size'], m['eot'], m['n_train'], m['n_val'])"
```

**MacBook Air M3:**

```bash
mkdir -p ai-roadmap/week11 && cd ai-roadmap/week11
source ../week07/.venv/bin/activate
cp ../week10/{model.py,train.py,check_log.py,plot_utils.py} .
mkdir -p data && cp -r ../week10/data/shakespeare data/
```

Kết quả kỳ vọng: dòng `python -c` in bốn số. Hai số đầu là `vocab_size` và `eot` của `Lab4Tok` (8192 và 8191 với cấu hình mặc định của Lab 4). Hai số sau là số token train và val mà `prepare.py` của bạn in ra ở Lab 5 (ước lượng 14,8 triệu và 0,8 triệu cho 50 MB).

Tạo `.gitignore` gồm `data/`, `*.pt`, `.venv/`. Lab này ghi 4 file `ckpt.pt`, lớn nhất khoảng 170 MB, nên đừng commit chúng.

Tự kiểm tra:

- Hai số đầu khớp lệnh `python -c "from tok_lab4 import Lab4Tok; lt = Lab4Tok('models/lab5.model'); print(lt.vocab_size, lt.eot)"` chạy trong thư mục week10.
- `python check_log.py ..\week10\out\train_log.csv` vẫn in `DAT`, nghĩa là Lab 5 đã xong và `train.py` bạn vừa chép là bản chạy được.

### Bước 1 — Chọn 4 cấu hình và đếm N

Mục tiêu: có 4 model cách nhau đều trên thang log, biết trước N của từng cái, rồi để `model.py` xác nhận.

Quy tắc chọn: giữ T = 256, V và head\_size = 64 như Lab 5, chỉ đổi d và L. Mỗi cấu hình lớn hơn cấu hình trước khoảng 2,2–2,7 lần về N. Hai điểm gần nhau quá thì loss gần bằng nhau và nhiễu lấn mất xu hướng.

Lấy N **không tính embedding** (các Block cộng `ln_f`) làm trục hoành, giống bài báo Kaplan 2020. Với V = 8192, embedding chiếm 1.081.344 trên 1.873.152 tham số của model nhỏ nhất, tức hơn một nửa. Nếu tính cả phần này, điểm của model nhỏ bị đẩy sang phải và đường thẳng trên log-log bị cong.

Viết `scale_configs.py`. File này không cần torch; `scaling_run.py`, `fit_scaling.py` và `bench_all.py` của Lab 7 đều dùng chung nó.

```python
# scale_configs.py — 4 cấu hình của Lab 6 và các công thức đếm (không cần torch)
import json
import os

# (tên, n_layer L, n_head, n_embd d). head_size = d / n_head = 64 trên PC, 32 trên Mac
PRESETS = {
    "pc": {"data": "data/viwiki", "block_size": 256, "batch_size": 64, "max_iters": 4000,
           "warmup": 200, "dropout": 0.1, "eval_iters": 50, "lr": 1e-3,
           "configs": [("d128", 4, 2, 128), ("d192", 4, 3, 192), ("d256", 6, 4, 256), ("d384", 6, 6, 384)]},
    "mac": {"data": "data/shakespeare", "block_size": 64, "batch_size": 12, "max_iters": 2000,
            "warmup": 100, "dropout": 0.0, "eval_iters": 20, "lr": 1e-3,
            "configs": [("d32", 2, 1, 32), ("d64", 3, 2, 64), ("d96", 4, 3, 96), ("d128", 4, 4, 128)]},
}


def vocab_size(data_dir):
    """Lấy V từ meta.json mà prepare.py (Lab 5) ghi; không để cứng 8192."""
    with open(os.path.join(data_dir, "meta.json"), encoding="utf-8") as f:
        return json.load(f)["vocab_size"]


def n_params(V, T, L, d):
    """Giống model.py: weight tying, qkv không bias. Trả (tổng, không tính embedding)."""
    body = L * (12 * d * d + 10 * d) + 2 * d          # các Block + ln_f
    return body + V * d + T * d, body


def flops_per_token(N, L, T, d):
    return 6 * N + 12 * L * T * d                       # forward + backward, có phần attention
```

Viết `count_scale.py`. Nửa đầu chỉ dùng công thức, chạy được ở bất kỳ máy nào. Nửa sau dựng `GPT` thật từ `model.py` và so.

```python
# count_scale.py — đếm N của 4 cấu hình bằng công thức, rồi bằng model.py nếu có torch
import argparse
from scale_configs import PRESETS, vocab_size, n_params, flops_per_token

ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="pc", choices=list(PRESETS))
ap.add_argument("--V", type=int, default=None, help="chỉ dùng khi chưa có meta.json")
args = ap.parse_args()

P = PRESETS[args.preset]
T = P["block_size"]
V = args.V if args.V else vocab_size(P["data"])
D = P["max_iters"] * P["batch_size"] * T                  # cùng số token cho cả 4 lần chạy
print(f"preset {args.preset}: V = {V}, T = {T}, D = {D:,} token mỗi lần chạy")
print(f"{'ten':5s} {'L':>2s} {'d':>4s} {'h':>2s} {'N tong':>12s} {'N khong emb':>12s} "
      f"{'MFLOP/token':>11s} {'C = 6·N·D':>10s}")
for name, L, h, d in P["configs"]:
    N, N_ne = n_params(V, T, L, d)
    print(f"{name:5s} {L:2d} {d:4d} {h:2d} {N:12,} {N_ne:12,} "
          f"{flops_per_token(N, L, T, d) / 1e6:11.1f} {6 * N_ne * D:10.3e}")

try:
    import torch  # noqa: F401
    from model import GPT, GPTConfig
except ImportError:
    print("(không có torch: bỏ qua phần đếm bằng model.py)")
    raise SystemExit(0)

print("\nso voi model.py:")
for name, L, h, d in P["configs"]:
    m = GPT(GPTConfig(vocab_size=V, block_size=T, n_layer=L, n_head=h, n_embd=d))
    code = sum(p.numel() for p in m.parameters())
    N, _ = n_params(V, T, L, d)
    print(f"{name:5s} code {code:12,}  cong thuc {N:12,}  {'OK' if code == N else 'LECH'}")
```

Chạy: `python count_scale.py`. Kết quả với V = 8192 (phần công thức đã chạy thật):

```bash
preset pc: V = 8192, T = 256, D = 65,536,000 token mỗi lần chạy
ten    L    d  h       N tong  N khong emb MFLOP/token  C = 6·N·D
d128   4  128  2    1,873,152      791,808        12.8  3.114e+14
d192   4  192  3    3,399,552    1,777,536        22.8  6.990e+14
d256   6  256  4    6,897,152    4,734,464        46.1  1.862e+15
d384   6  384  6   13,884,672   10,640,640        90.4  4.184e+15
```

Trên PC, sau bảng này còn bốn dòng `so voi model.py`, mỗi dòng phải in `OK`. Model `d384` có 13.884.672 tham số, đúng số của Lab 5. Nếu `vocab_size` của bạn khác 8192, chỉ cột "N tong" đổi; cột "N khong emb" và C thì giữ nguyên.

Đọc kết quả: C cùng dùng N không tính embedding, nên C = 6 × 10.640.640 × 65.536.000 ≈ 4,18 × 10^15 cho `d384`. Cột MFLOP/token dùng N tổng cộng 12LTd, đúng công thức Lab 5 dùng để ước thời gian (90,4 MFLOP cho `d384`). Hai con số trả lời hai câu hỏi khác nhau: C để so với luật scaling, FLOPs/token để ước giờ chạy.

Tự kiểm tra:

- Tính tay `d128`: 4 × (12 × 128² + 10 × 128) = 4 × 197.888 = 791.552, cộng `ln_f` 2 × 128 = 256, ra 791.808.
- Giải thích được vì sao `d192` dùng 3 head: 192 / 64 = 3. `n_head = 4` vẫn chạy (192 chia hết cho 4) nhưng head\_size thành 48, khác ba model còn lại. Giữ 64 để chỉ có cỡ thay đổi. Số head không làm đổi N.

### Bước 2 — Đặt ngân sách: cùng số token, ước lượng thời gian

Mục tiêu: chọn cách so công bằng giữa 4 model và biết trước cả buổi chạy mất bao lâu.

Có hai cách đặt ngân sách:

| Cách | Giữ cố định | Model nhỏ | Đồ thị thu được |
| --- | --- | --- | --- |
| Cùng số token (lab này chọn) | D = 65.536.000 cho cả 4 | Chạy nhanh hơn, C nhỏ hơn | Loss giảm dần theo N; mỗi model là một đường loss theo C |
| Cùng compute | C như nhau, D = C / 6N | Thấy nhiều token hơn hẳn | Loss theo N thường có hình chữ U (đường IsoFLOP của Chinchilla), không phải một đường thẳng |

Lab chọn cách đầu vì ba lý do. Model `d384` là đúng lần chạy Lab 5, nên bạn có sẵn mốc để so. Tổng thời gian còn vừa một buổi. Và vì `train.py` ghi val mỗi 100 bước, mỗi lần chạy cho cả một đường loss theo C, đủ để vẽ biên compute ở Bước 4.

Cái giá phải trả: 65,5 triệu token là khoảng 4,4 lượt qua 14,8 triệu token train của Lab 5. Model lớn dễ học thuộc hơn khi dữ liệu lặp, nên độ dốc fit được sẽ nhỏ hơn trong bài báo. Nếu còn thời gian, chạy lại Lab 5 Bước 4–5 với `python get_wiki.py --mb 150` để còn khoảng 1,5 lượt (ước lượng theo 3,2 byte/token).

**Bổ sung — cùng một lr cho cả bốn cỡ.** `scale_configs.py` dùng lr = 1e-3 cho mọi cấu hình để chỉ có cỡ thay đổi. Các lab thật thì hạ lr khi model lớn lên: Bảng 2.1 của bài [GPT-3](https://arxiv.org/abs/2005.14165) dùng 6,0 × 10⁻⁴ cho model 125M và 0,6 × 10⁻⁴ cho model 175B, tức lr giảm 10 lần khi N tăng khoảng 1.400 lần. Bốn model của ta chỉ trải 13,4 lần nên một lr chung là chấp nhận được. Nhưng nếu một cỡ lệch hẳn khỏi đường fit, lr là nghi phạm đầu tiên (xem bảng "Nếu bị kẹt").

Viết `scaling_run.py`. Script tạo dòng lệnh `train.py` cho từng cấu hình, chạy lần lượt, bấm giờ, rồi gom các `train_log.csv` thành hai bảng. Cấu hình nào đã có log đủ 4000 bước thì bỏ qua, nên mất điện giữa chừng cứ chạy lại lệnh cũ.

```python
# scaling_run.py — chạy train.py (Lab 5) cho 4 cỡ model, cùng số token D, rồi ghi CSV
# python scaling_run.py                 # PC: 4 lần train, ghi out_scale/scaling.csv + curves.csv
# python scaling_run.py --preset mac    # Mac: bản nhỏ trên Shakespeare
# python scaling_run.py --dry           # chỉ in lệnh và ước lượng thời gian, không train
# python scaling_run.py --collect       # không train, chỉ gom lại các train_log.csv đã có
import argparse
import csv
import os
import subprocess
import sys
import time
from scale_configs import PRESETS, vocab_size, n_params, flops_per_token

ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="pc", choices=list(PRESETS))
ap.add_argument("--root", default=None, help="thư mục kết quả, mặc định out_scale (PC) / out_scale_mac")
ap.add_argument("--dry", action="store_true")
ap.add_argument("--collect", action="store_true")
ap.add_argument("--only", default=None, help="chỉ chạy một cấu hình, ví dụ --only d128")
args = ap.parse_args()

P = PRESETS[args.preset]
root = args.root or ("out_scale" if args.preset == "pc" else "out_scale_mac")
T, B, iters = P["block_size"], P["batch_size"], P["max_iters"]
V = vocab_size(P["data"])
D = iters * B * T
os.makedirs(root, exist_ok=True)


def lenh(name, L, h, d):
    return [sys.executable, "train.py", "--data", P["data"], "--out", os.path.join(root, name),
            "--n_layer", str(L), "--n_head", str(h), "--n_embd", str(d), "--block_size", str(T),
            "--batch_size", str(B), "--max_iters", str(iters), "--warmup", str(P["warmup"]),
            "--dropout", str(P["dropout"]), "--eval_iters", str(P["eval_iters"]), "--lr", str(P["lr"])]


def da_xong(log):
    if not os.path.exists(log):
        return False
    rows = list(csv.DictReader(open(log)))
    return bool(rows) and int(rows[-1]["iter"]) == iters


phut = {}
for name, L, h, d in P["configs"]:
    if args.only and name != args.only:
        continue
    N, _ = n_params(V, T, L, d)
    f_tok = flops_per_token(N, L, T, d)
    uoc = " / ".join(f"{f_tok * D / (tf * 1e12) / 60:.1f}" for tf in (5, 10, 20))
    print(f"== {name}: N = {N:,}, ước lượng {uoc} phút ở 5 / 10 / 20 TFLOPS (chưa tính eval)")
    cmd = lenh(name, L, h, d)
    log = os.path.join(root, name, "train_log.csv")
    if args.dry:
        print("   " + " ".join(cmd[1:]))
        continue
    if args.collect or da_xong(log):
        print("   bỏ qua train: đã có", log)
        continue
    t0 = time.time()
    subprocess.run(cmd, check=True)                  # lỗi ở một cỡ thì dừng hẳn, đọc thông báo
    phut[name] = (time.time() - t0) / 60
    with open(os.path.join(root, name, "minutes.txt"), "w") as f:
        f.write(f"{phut[name]:.2f}\n")

if args.dry:
    raise SystemExit(0)

# ---------- gom kết quả ----------
tong_hop, duong = [], []
for name, L, h, d in P["configs"]:
    log = os.path.join(root, name, "train_log.csv")
    if not os.path.exists(log):
        print("thiếu", log, "- chưa chạy cỡ này")
        continue
    rows = list(csv.DictReader(open(log)))
    N, N_ne = n_params(V, T, L, d)
    for r in rows:
        tok = int(r["iter"]) * B * T                  # số token đã train tới điểm log này
        duong.append({"name": name, "N_nonemb": N_ne, "iter": int(r["iter"]), "tokens": tok,
                      "C": 6 * N_ne * tok, "val_loss": float(r["val_loss"])})
    mt = os.path.join(root, name, "minutes.txt")
    tok_s = [float(r["tok_per_s"]) for r in rows if float(r["tok_per_s"]) > 0]
    tong_hop.append({"name": name, "n_layer": L, "n_head": h, "n_embd": d, "N": N, "N_nonemb": N_ne,
                     "D": int(rows[-1]["iter"]) * B * T, "C": 6 * N_ne * int(rows[-1]["iter"]) * B * T,
                     "final_val": float(rows[-1]["val_loss"]),
                     "best_val": min(float(r["val_loss"]) for r in rows),
                     "tok_per_s": round(sum(tok_s) / len(tok_s)) if tok_s else 0,
                     "minutes": open(mt).read().strip() if os.path.exists(mt) else ""})

for ten, data in [("scaling.csv", tong_hop), ("curves.csv", duong)]:
    if data:
        with open(os.path.join(root, ten), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
        print("da ghi", os.path.join(root, ten), f"({len(data)} dong)")
for r in tong_hop:
    print(f"{r['name']:5s} N_khong_emb {r['N_nonemb']:>11,}  C {r['C']:.3e}  val cuoi {r['final_val']:.4f}  "
          f"tot nhat {r['best_val']:.4f}  {r['tok_per_s'] / 1000:.0f}k tok/s  {r['minutes']} phut")
```

Chạy trước: `python scaling_run.py --dry`. Kết quả với V = 8192 (đã chạy thật; mỗi dòng `==` còn kèm một dòng lệnh `train.py`):

```bash
== d128: N = 1,873,152, ước lượng 2.8 / 1.4 / 0.7 phút ở 5 / 10 / 20 TFLOPS (chưa tính eval)
== d192: N = 3,399,552, ước lượng 5.0 / 2.5 / 1.2 phút ở 5 / 10 / 20 TFLOPS (chưa tính eval)
== d256: N = 6,897,152, ước lượng 10.1 / 5.0 / 2.5 phút ở 5 / 10 / 20 TFLOPS (chưa tính eval)
== d384: N = 13,884,672, ước lượng 19.7 / 9.9 / 4.9 phút ở 5 / 10 / 20 TFLOPS (chưa tính eval)
```

Đọc kết quả: dòng `d384` bằng đúng số 19,7 / 9,9 / 4,9 phút của Lab 5 (bài tập FLOPs ≈ 6ND), vì đây là cùng một lần train. Đánh giá mỗi 100 bước làm thời gian dài thêm khoảng 1/3. Model nhỏ có ma trận bé, GPU khó chạy đầy. Vì vậy thời gian thật của `d128` và `d192` thường dài hơn số ước ở 5 TFLOPS. Ước lượng mỗi lần chạy mất 3–30 phút, cả 4 lần mất 30–90 phút.

Tự kiểm tra:

- Tính tay C của `d256`: 6 × 4.734.464 × 65.536.000 ≈ 1,862 × 10^15, khớp bảng Bước 1.
- Bốn dòng lệnh in ra chỉ khác nhau ở `--out`, `--n_layer`, `--n_head`, `--n_embd`. Nếu khác ở chỗ khác (lr, batch, số bước) thì so sánh không còn công bằng.

### Bước 3 — Chạy 4 cấu hình

Mục tiêu: có bốn `train_log.csv` đủ 4000 bước, rồi hai bảng `out_scale/scaling.csv` và `out_scale/curves.csv`.

Trước khi để máy chạy một mình, chạy thử cỡ nhỏ nhất: `python scaling_run.py --only d128`. Khi thấy dòng `it 0`, kiểm nhanh ba điều:

- Dòng đầu in `thiet bi: cuda | so tham so: 1,873,152`.
- Loss bước 0 gần ln V (9,01 với 8192).
- Cột tok/s ở `it 100` lớn hơn tok/s của Lab 5, vì model nhỏ hơn.

Sau đó chạy cả bốn: `python scaling_run.py`. `d128` đã xong sẽ được bỏ qua. Để cửa sổ mở tới khi in bảng cuối.

Kết quả kỳ vọng. Cột N và C là số đúng. Số dòng đã chạy thật bằng log giả: `scaling.csv` có 4 dòng, `curves.csv` có 164 dòng (4 × 41 điểm log). Các cột loss, tok/s, phút là ước lượng, của bạn sẽ khác:

```bash
da ghi out_scale/scaling.csv (4 dong)
da ghi out_scale/curves.csv (164 dong)
d128  N_khong_emb     791,808  C 3.114e+14  val cuoi ____  tot nhat ____  ___k tok/s  ___ phut
d192  N_khong_emb   1,777,536  C 6.990e+14  val cuoi ____  ...
d256  N_khong_emb   4,734,464  C 1.862e+15  val cuoi ____  ...
d384  N_khong_emb  10,640,640  C 4.184e+15  val cuoi ____  ...
```

Chỗ `____` là số của bạn; bài không đưa số đo cho ba cỡ nhỏ vì môi trường soạn không có GPU. Điều cần thấy: val cuối giảm dần từ `d128` đến `d384`, và `d384` rơi vào khoảng 3,8–4,4 (ước lượng của Lab 5). Tok/s giảm khi model lớn dần, nhưng giảm chậm hơn tỉ lệ FLOPs/token, vì model nhỏ dùng GPU kém hiệu quả hơn.

Tự kiểm tra:

- `python check_log.py out_scale/d384/train_log.csv` in `DAT`. Ba cỡ còn lại có thể in `CHUA DAT` chỉ vì val cuối trên 4,5. Điều đó không sao, miễn hai dòng đầu (không NaN, trung bình trượt không tăng quá 0,1) vẫn đạt.
- `val cuoi` của `d384` lệch val cuối Lab 5 không quá khoảng 0,05. Hai lần cùng seed và cùng cấu hình vẫn có thể lệch chút ít, vì một số kernel trên GPU không tất định.
- Có 4 file `minutes.txt`. Ghi cả 4 số phút vào README.

### Bước 4 — Fit hàm lũy thừa và vẽ loss theo N, theo C

Mục tiêu: tìm a và alpha trong L = a · N^(−alpha), vẽ hai hình, rồi dùng fit để đoán loss của một model chưa train.

Lấy log hai vế, hàm lũy thừa thành đường thẳng. Vì vậy chỉ cần `np.polyfit(log N, log L, 1)`: hệ số góc là −alpha, hệ số tự do là log a.

```latex
L = a\,N^{-\alpha} \;\Longleftrightarrow\; \log L = \log a - \alpha \log N
```

Hình thứ hai dùng mọi điểm log trong `curves.csv`. Mỗi điểm có C = 6 · N · (số token đã train tới lúc đó), nên mỗi model vẽ thành một đường. **Biên compute** là các điểm có loss thấp hơn mọi điểm có C nhỏ hơn, của bất kỳ model nào. Nó trả lời câu hỏi: với ngân sách C này, model nào trong 4 cái cho loss thấp nhất. Script bỏ 10% token đầu của mỗi lần chạy, vì lúc warmup loss rơi rất nhanh và chưa theo luật nào.

**Bổ sung — điểm giữa chừng không bằng một lần train ngắn.** Mỗi điểm trên đường của một model được ghi khi lịch lr của lần chạy 4000 bước chưa hạ hết. Một model train riêng tới đúng số token đó, với lịch cosine kết thúc ở đó, sẽ có loss thấp hơn. Đây chính là điểm Chinchilla phê bình Kaplan (Bài giảng 1, mục 5). train.py của Lab 5 dùng warmup 200 bước rồi cosine từ 1e-3 (--lr) xuống 1e-4 (--min\_lr) ở bước 4000 (hàm get\_lr): ở bước 1000 lr còn khoảng 9,1e-4, ở bước 2000 còn 5,9e-4. Ở cùng một C, model nhỏ đã đi gần hết lịch còn model lớn mới đi một phần. Vì vậy biên compute thiên về model nhỏ: chỗ biên chuyển sang model lớn hơn đến muộn hơn so với khi mỗi điểm là một lần train riêng. Hãy đọc số mũ của biên C như một ước lượng thô.

```python
# fit_scaling.py — fit hàm lũy thừa L = a · X^(-alpha) bằng polyfit trên log-log, vẽ loss theo N và theo C
# python fit_scaling.py --root out_scale        # dữ liệu thật của bạn (scaling_run.py ghi ra)
# python fit_scaling.py --fake                  # dữ liệu GIẢ để kiểm code fit (không phải kết quả đo)
import argparse
import csv
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def fit_power(x, y):
    """log y = log a - alpha · log x. Trả a, alpha, R² (trên thang log)."""
    lx, ly = np.log(np.asarray(x, float)), np.log(np.asarray(y, float))
    slope, intercept = np.polyfit(lx, ly, 1)
    du = ly - (slope * lx + intercept)
    r2 = 1 - (du ** 2).sum() / ((ly - ly.mean()) ** 2).sum()
    return math.exp(intercept), -slope, r2


def bien_compute(curves, min_frac):
    """Biên dưới: điểm (C, loss) có loss thấp hơn MỌI điểm có C nhỏ hơn, của bất kỳ model nào."""
    max_tok = max(r["tokens"] for r in curves)
    pts = sorted((r["C"], r["val_loss"], r["name"]) for r in curves if r["tokens"] >= min_frac * max_tok)
    bien, tot = [], float("inf")
    for c, l, n in pts:
        if l < tot:
            bien.append((c, l, n))
            tot = l
    return bien


def doc_csv(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in r:
            if k != "name":
                r[k] = float(r[k]) if r[k] else float("nan")
    return rows


def tao_du_lieu_gia(root, seed=0):
    """Dữ liệu GIẢ theo dạng L(N, D) của Kaplan 2020 (hằng số trong bài báo) + nhiễu. Chỉ để kiểm code."""
    from scale_configs import PRESETS, n_params
    rng = np.random.default_rng(seed)
    P = PRESETS["pc"]
    T, B, V = P["block_size"], P["batch_size"], 8192
    aN, aD, Nc, Dc = 0.076, 0.095, 8.8e13, 5.4e13

    def L(N, D):
        return ((Nc / N) ** (aN / aD) + Dc / D) ** aD

    tong, duong = [], []
    for name, nl, h, d in P["configs"]:
        _, N = n_params(V, T, nl, d)
        for it in range(0, P["max_iters"] + 1, 100):
            tok = it * B * T
            loss = math.log(V) if it == 0 else L(N, tok) * math.exp(rng.normal(0, 0.005))
            duong.append({"name": name, "N_nonemb": N, "iter": it, "tokens": tok, "C": 6 * N * tok,
                          "val_loss": round(loss, 4)})
        tong.append({"name": name, "N_nonemb": N, "C": duong[-1]["C"], "final_val": duong[-1]["val_loss"]})
    os.makedirs(root, exist_ok=True)
    for ten, data in [("scaling.csv", tong), ("curves.csv", duong)]:
        with open(os.path.join(root, ten), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    # kiểm polyfit: dữ liệu lũy thừa KHÔNG nhiễu phải cho lại đúng a và alpha
    x = np.array([1e6, 3e6, 1e7, 3e7])
    a, al, r2 = fit_power(x, 20.0 * x ** -0.08)
    print(f"kiem polyfit: a = {a:.4f} (dung 20), alpha = {al:.4f} (dung 0.08), R2 = {r2:.4f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="out_scale")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--min_frac", type=float, default=0.1, help="bỏ các điểm log trước 10% số token")
    ap.add_argument("--fig", default="figures")
    args = ap.parse_args()
    if args.fake:
        args.root = "out_scale_fake"
        tao_du_lieu_gia(args.root)
        print("!!! DU LIEU GIA (Kaplan 2020 + nhieu), khong phai ket qua do !!!")

    tong = doc_csv(os.path.join(args.root, "scaling.csv"))
    curves = doc_csv(os.path.join(args.root, "curves.csv"))
    N = [r["N_nonemb"] for r in tong]
    Lf = [r["final_val"] for r in tong]
    a, alpha, r2 = fit_power(N, Lf)
    print(f"loss theo N (cung D): L = {a:.3f} * N^(-{alpha:.4f}),  R2 = {r2:.4f}")
    for n, l in zip(N, Lf):
        print(f"   N = {n:>12,.0f}  do {l:.4f}  fit {a * n ** -alpha:.4f}")
    print(f"   du doan cho N gap doi model lon nhat ({2 * max(N):,.0f}): {a * (2 * max(N)) ** -alpha:.4f}"
          f"  (moi lan gap doi N, loss nhan {2 ** -alpha:.4f})")

    bien = bien_compute(curves, args.min_frac)
    aC, alC, r2C = fit_power([c for c, _, _ in bien], [l for _, l, _ in bien])
    print(f"bien compute: {len(bien)} diem, L = {aC:.3f} * C^(-{alC:.4f}),  R2 = {r2C:.4f}")
    print("   model nam tren bien (theo thu tu C tang):", " -> ".join(dict.fromkeys(n for _, _, n in bien)))

    os.makedirs(args.fig, exist_ok=True)
    tag = "_fake" if args.fake else ""
    plt.figure(figsize=(6, 4))
    plt.loglog(N, Lf, "o", label="đo (val cuối)" if not args.fake else "dữ liệu giả")
    xs = np.geomspace(min(N) / 1.5, max(N) * 2, 50)
    plt.loglog(xs, a * xs ** -alpha, "--", label=f"fit: {a:.2f}·N^-{alpha:.3f}")
    plt.xlabel("N (tham số, không tính embedding)")
    plt.ylabel("val loss")
    plt.grid(alpha=0.3, which="both")
    plt.legend()
    plt.title("Loss theo N, cùng số token D")
    plt.tight_layout()
    plt.savefig(os.path.join(args.fig, f"scaling_N{tag}.png"), dpi=120)
    plt.close()

    plt.figure(figsize=(6, 4))
    for name in dict.fromkeys(r["name"] for r in curves):
        pts = [(r["C"], r["val_loss"]) for r in curves if r["name"] == name and r["C"] > 0]
        plt.loglog([c for c, _ in pts], [l for _, l in pts], lw=1, label=name)
    cs = np.array([c for c, _, _ in bien])
    plt.loglog(cs, aC * cs ** -alC, "k--", lw=1.5, label=f"biên: {aC:.2f}·C^-{alC:.3f}")
    plt.xlabel("C = 6·N·D (FLOPs)")
    plt.ylabel("val loss")
    plt.grid(alpha=0.3, which="both")
    plt.legend(fontsize=8)
    plt.title("Loss theo compute")
    plt.tight_layout()
    plt.savefig(os.path.join(args.fig, f"scaling_C{tag}.png"), dpi=120)
    plt.close()
    print("da luu", os.path.join(args.fig, f"scaling_N{tag}.png"), "va", os.path.join(args.fig, f"scaling_C{tag}.png"))
```

Chạy thử trên dữ liệu giả trước, để biết code fit đúng trước khi tin số của mình: `python fit_scaling.py --fake`. Dữ liệu giả sinh từ dạng L(N, D) (phương trình 1.5) và các hằng số α\_N = 0,076, N\_c = 8,8 × 10^13, α\_D = 0,095, D\_c = 5,4 × 10^13 của [Kaplan và cộng sự 2020](https://arxiv.org/abs/2001.08361), cộng nhiễu 0,5%. Đây không phải số đo. Kết quả (đã chạy thật, seed cố định nên của bạn phải giống hệt):

```bash
kiem polyfit: a = 20.0000 (dung 20), alpha = 0.0800 (dung 0.08), R2 = 1.0000
!!! DU LIEU GIA (Kaplan 2020 + nhieu), khong phai ket qua do !!!
loss theo N (cung D): L = 8.089 * N^(-0.0479),  R2 = 0.9996
   N =      791,808  do 4.2228  fit 4.2203
   N =    1,777,536  do 4.0542  fit 4.0599
   N =    4,734,464  do 3.8783  fit 3.8738
   N =   10,640,640  do 3.7250  fit 3.7264
   du doan cho N gap doi model lon nhat (21,281,280): 3.6047  (moi lan gap doi N, loss nhan 0.9673)
bien compute: 46 diem, L = 16.129 * C^(-0.0406),  R2 = 0.9823
   model nam tren bien (theo thu tu C tang): d128 -> d192 -> d256 -> d384
da luu figures/scaling_N_fake.png va figures/scaling_C_fake.png
```

Đọc kết quả giả: dòng đầu cho thấy polyfit lấy lại đúng a = 20 và alpha = 0,08 từ dữ liệu không nhiễu. Với dữ liệu Kaplan, alpha fit được là 0,048, nhỏ hơn 0,076. Lý do: 0,076 là độ dốc khi D lớn vô hạn. Ở đây D cố định 65,5 triệu token, nên số hạng D\_c / D chặn bớt lợi ích của model lớn. Data của bạn cũng sẽ bị ảnh hưởng kiểu này, cộng thêm việc lặp dữ liệu 4,4 lượt.

Trên hình `scaling_C_fake.png`, mỗi model là một đường dốc xuống. Đường của model nhỏ đi thấp trước rồi phẳng dần. Đường của model lớn bắt đầu cao hơn (cùng C thì nó mới thấy ít token) nhưng cắt xuống dưới về sau. Đường đứt nét ôm mép dưới của cả bó: đó là biên compute.

Chạy thật: `python fit_scaling.py --root out_scale`. Hình lưu ở `figures/scaling_N.png` và `figures/scaling_C.png`.

Kết quả kỳ vọng (ước lượng, của bạn sẽ khác): alpha dương và nhỏ, cùng cỡ với vài phần trăm như dữ liệu giả. R² trên thang log gần 1. Bốn điểm đo nằm sát đường fit. Biên compute đi qua lần lượt các model từ nhỏ đến lớn.

Tự kiểm tra:

- Trên `scaling_N.png`, một điểm nằm hẳn trên đường fit thì nghi lần chạy đó có vấn đề. Mở `train_log.csv` của nó, xem có bước nào loss nhảy vọt không.
- Tự tính bằng tay dự đoán cho N = 2 × 10.640.640 từ a và alpha của bạn, khớp dòng `du doan` mà script in.
- Giải thích được vì sao không nên ngoại suy fit này cho model 1 tỷ tham số: chỉ có 4 điểm trong một khoảng 13 lần, D cố định, và loss không thể giảm dưới một mức tối thiểu (entropy của chính tiếng Việt), điều mà hàm lũy thừa thuần không có.

### Bước 5 — Bản nhỏ trên Mac

Mục tiêu: lặp lại toàn bộ thí nghiệm trên MacBook Air M3 trong khoảng một giờ, với tiny Shakespeare mức ký tự của Lab 5 Bước 3. Bước này dành cho ai chưa có PC, hoặc muốn thử trước khi chạy bản PC.

Preset `mac` trong `scale_configs.py` giữ cấu hình baby GPT của Lab 5 (T = 64, B = 12, 2000 bước, dropout 0) làm model lớn nhất, rồi thêm ba model nhỏ hơn với head\_size 32. Mỗi lần chạy thấy 2000 × 12 × 64 = 1.536.000 ký tự, khoảng 1,5 lượt qua 1.003.854 ký tự train.

```bash
python count_scale.py --preset mac
python scaling_run.py --preset mac
python fit_scaling.py --root out_scale_mac --fig figures_mac
```

Kết quả của lệnh đầu (đã chạy thật, V = 65):

```bash
preset mac: V = 65, T = 64, D = 1,536,000 token mỗi lần chạy
ten    L    d  h       N tong  N khong emb MFLOP/token  C = 6·N·D
d32    2   32  1       29,408       25,280         0.2  2.330e+11
d64    3   64  2      157,760      149,504         1.1  1.378e+12
d96    4   96  3      458,784      446,400         3.0  4.114e+12
d128   4  128  4      808,320      791,808         5.2  7.297e+12
```

`d128` là đúng baby GPT 808.320 tham số của Lab 5. Bốn model trải 31 lần về N không tính embedding, rộng hơn bản PC. Với V = 65, embedding gần như không đáng kể.

Với `--dry`, script ước lượng `0.0` phút cho cả bốn: FLOPs quá nhỏ nên thời gian do chi phí gọi kernel quyết định, không do FLOPs. Ước lượng thật lấy từ Lab 5: `d128` mất 2–5 phút trên M3, ba model còn lại không lâu hơn. Cả bốn mất khoảng 5–20 phút, của bạn sẽ khác.

Kết quả kỳ vọng: val cuối của `d128` gần mức Lab 5 (README nanoGPT ghi 1,88 cho cấu hình này). Ba model nhỏ có val cao hơn, lần lượt theo cỡ. Bốn điểm trải rộng 31 lần nên thường cho đường fit rõ hơn bản PC, nhưng loss mức ký tự và loss mức BPE không so trực tiếp được với nhau.

**Bổ sung — muốn so hai kiểu tokenizer thì đổi ra bit mỗi byte.** Loss tính bằng nat cho mỗi token (hoặc mỗi ký tự). Chia cho ln 2 ≈ 0,693 ra bit mỗi token, rồi chia tiếp cho số byte UTF-8 trung bình của một token ra bit mỗi byte (bpb), một đơn vị không phụ thuộc tokenizer. Tính tay: d384 với val 4,0 nat/token và 3,2 byte/token (ước lượng ở Bước 2) cho 4,0 / 0,693 / 3,2 ≈ 1,80 bpb. Tiny Shakespeare toàn ký tự ASCII, mỗi ký tự 1 byte, nên 1,88 nat/ký tự ≈ 2,71 bpb. Hai số này vẫn không nói model nào giỏi hơn, vì văn bản khác nhau (Wikipedia tiếng Việt và kịch Shakespeare); bpb chỉ gỡ được khác biệt tokenizer khi dữ liệu giống nhau. Số byte/token thật của bạn là khóa byte\_per\_token trong meta.json, prepare.py của Lab 5 đã in ra (tổng byte UTF-8 chia cho tổng token train và val).

Tự kiểm tra:

- `out_scale_mac/curves.csv` có 84 dòng số: 4 model × 21 điểm log (bước 0, 100, …, 2000).
- Loss bước 0 của cả bốn đều gần ln 65 = 4,17.

### Bước 6 — README

Mục tiêu: người hướng dẫn đọc README là thấy đủ bốn lần chạy, số mũ bạn fit được và cách bạn đọc nó. Mỗi ô `___` là số của bạn.

```markdown
# Tuần 11 — Lab 6: thí nghiệm scaling

## Máy và dữ liệu
- Máy: ___ (RTX 5060 8 GB / MacBook Air M3), torch ___
- Dữ liệu: data/viwiki từ Lab 5, vocab_size = ___, eot = ___, n_train = ___ token
- Mỗi lần chạy: 4000 bước × 64 × 256 = 65.536.000 token (= ___ lượt qua dữ liệu)

## Bốn lần chạy (out_scale/scaling.csv)
| Tên | L | d | N tổng | N không emb | C = 6ND | Val cuối | Val tốt nhất | Tok/s | Phút |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| d128 | 4 | 128 | ___ | 791.808 | 3,114e14 | ___ | ___ | ___ | ___ |
| d192 | 4 | 192 | ___ | 1.777.536 | 6,990e14 | ___ | ___ | ___ | ___ |
| d256 | 6 | 256 | ___ | 4.734.464 | 1,862e15 | ___ | ___ | ___ | ___ |
| d384 | 6 | 384 | ___ | 10.640.640 | 4,184e15 | ___ | ___ | ___ | ___ |

## Fit
- Loss theo N: L = ___ · N^(−___), R² = ___
- Biên compute: L = ___ · C^(−___), R² = ___
- Dự đoán cho N = 21.281.280: ___ (chưa kiểm chứng)
- Fit trên dữ liệu giả (--fake): alpha = 0,0479 — khớp bài: ___

![loss theo N](figures/scaling_N.png)
![loss theo C](figures/scaling_C.png)

## Ba điều rút ra
1. ___ (so alpha của tôi với 0,076 của Kaplan, vì sao khác)
2. ___ (model nào tốt nhất ở C = 1e15, đọc trên scaling_C.png)
3. ___
```

Tự kiểm tra:

- Không còn ô `___`. Ô không đo được thì ghi lý do.
- `git status` có `out_scale/*.csv`, `out_scale/*/train_log.csv` và hai hình, không có `ckpt.pt`.

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `FileNotFoundError: data/viwiki/meta.json` | Chưa chép dữ liệu Lab 5 | Chạy lại lệnh `xcopy` (hoặc `cp -r`) ở Bước 0 |
| `count_scale.py` in `LECH` | `model.py` khác bản Lab 5 (thường là `bias` của `qkv`) | Chép lại `model.py` từ week10, không sửa |
| `scaling_run.py` dừng với `CalledProcessError` | `train.py` báo lỗi ở một cỡ | Đọc thông báo ngay phía trên; chạy tay dòng lệnh mà `--dry` in ra để thấy lỗi rõ hơn |
| `n_embd phải chia hết cho n_head` | Sửa `configs` với d không chia hết cho số head | Giữ n\_head = d / 64 (PC) hoặc d / 32 (Mac) |
| Máy tắt giữa chừng | — | Chạy lại `python scaling_run.py`: cỡ đã đủ 4000 bước được bỏ qua, cỡ đang dở train lại từ đầu |
| Val cuối không giảm đều theo cỡ (ví dụ `d256` cao hơn `d192`) | Một lần chạy có loss nhảy, hoặc lr 1e-3 không hợp với cỡ đó | `check_log.py` lần chạy đó; xem `train_log.csv`. Ghi vào README, không xóa điểm đó khỏi fit |
| `fit_scaling.py` in alpha âm hoặc R² thấp | Thường do dòng trên, hoặc có cỡ chưa xong | Mở `scaling.csv`, đủ 4 dòng và cột `D` đều là 65536000 chưa |
| `fit_scaling.py` báo `FileNotFoundError: out_scale/curves.csv` | Chưa chạy phần gom kết quả | `python scaling_run.py --collect` |
| Model lớn có train loss giảm mà val tăng lại cuối buổi | Học thuộc khi dữ liệu lặp 4,4 lượt | Không phải lỗi. `best_val` trong CSV vẫn dùng được; muốn tốt hơn thì lấy thêm MB như Bước 2 |
| Mac nóng, lần chạy sau chậm hơn lần trước | M3 không quạt, hạ xung | Chạy từng cỡ bằng `--only`, nghỉ giữa các lần. Cột phút không dùng để fit nên không ảnh hưởng kết quả |
| (Bổ sung) Một cỡ có loss đứng yên gần ln V (9,01 với V = 8192) sau vài trăm bước | Model không học: lỗi đầu vào hoặc nhãn (y không phải x dịch 1 token), hoặc lr thực tế gần 0 | So dòng lệnh của cỡ đó với bản --dry in ra; mở train.py kiểm get\_batch và lịch lr. Lab 5 chạy đúng mà Lab 6 không thì chép lại train.py từ week10 |

### Tiêu chí đạt

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Dữ liệu Lab 5 | `meta.json` có `vocab_size`, `eot` bằng `Lab4Tok` | — |
| 1 | Đếm N | Bốn dòng `OK`; `d384` = 13.884.672 với V = 8192 | Phần công thức đã chạy; phần torch chưa chạy trong môi trường soạn |
| 2 | Ngân sách | `--dry` in 4 lệnh chỉ khác kiến trúc; giải thích được vì sao chọn cùng D | 19,7 / 9,9 / 4,9 phút cho `d384` (tính) |
| 3 | Chạy 4 cỡ | `scaling.csv` 4 dòng, `curves.csv` 164 dòng; `check_log.py` in `DAT` cho `d384` | Gom CSV chạy đúng trên log giả |
| 4 | Fit | `--fake` in đúng số của bài; fit thật có alpha > 0; hai hình | alpha giả = 0,0479, R² = 0,9996 |
| 5 | Mac (nếu làm) | 84 dòng `curves.csv`, hình trong `figures_mac/` | Bảng N đã chạy |
| 6 | README | Không còn `___`; có hai hình và ba điều rút ra | — |

### Kết quả kỳ vọng

Các số có chữ "ước lượng" chưa được đo; của bạn sẽ khác.

| Số đo | Kỳ vọng | Nguồn |
| --- | --- | --- |
| N không tính embedding | 791.808 / 1.777.536 / 4.734.464 / 10.640.640 | Công thức, đã chạy |
| D mỗi lần chạy | 65.536.000 token | 4000 × 64 × 256 |
| C = 6ND | 3,11e14 / 6,99e14 / 1,86e15 / 4,18e15 FLOPs | Công thức, đã chạy |
| Thời gian mỗi lần | ước lượng 3–30 phút; cả 4 lần 30–90 phút | 6ND ở 5–20 TFLOPS + 1/3 cho eval |
| Val cuối `d384` | ước lượng 3,8–4,4 | Giống Lab 5 |
| Thứ tự val cuối | Giảm dần từ `d128` đến `d384` | Luật scaling |
| Alpha theo N | ước lượng: dương, nhỏ hơn 0,076 | D cố định và dữ liệu lặp (Bước 4) |
| Fit trên dữ liệu giả | alpha = 0,0479, biên C: 0,0406 | Đã chạy thật, seed 0 |

## Lab 7 — Tăng tốc train

Lab này đo xem mỗi kỹ thuật tối ưu làm model Lab 5 train nhanh hơn bao nhiêu trên RTX 5060. Bắt đầu từ một baseline fp32 thuần, rồi bật thêm từng thứ một: TF32, bf16 autocast, SDPA, `torch.compile`, fused AdamW. Sau đó dùng gradient accumulation để đạt batch 256 chuỗi trong 8 GB, và đo đánh đổi của activation checkpointing. Có năm bước: (0) môi trường và Triton, (1) `bench_utils.py`: MFU và ước tính bộ nhớ, (2) `bench_all.py`, (3) chạy và đọc bảng, (4) bản Mac, (5) README.

Mục tiêu số: một bảng 10 dòng do chính máy bạn đo. Mỗi dòng có ms/bước, token/giây, VRAM đỉnh và MFU. MFU tính theo công thức:

```latex
\mathrm{MFU} = \frac{(6N + 12\,L\,T\,d) \times \text{token/giây}}{\text{peak FLOPS}}
```

Với model Lab 5, tử số là 90,4 MFLOP mỗi token nhân với tốc độ.

**Peak FLOPS của RTX 5060.** [Trang sản phẩm của NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/) ghi 3.840 CUDA core, xung boost 2,50 GHz và 614 AI TOPS. Từ đó ba hằng số lab dùng (dense, không tính sparsity):

| Độ chính xác | Peak | Cách có số |
| --- | --- | --- |
| FP32 (CUDA core) | 19,2 TFLOPS | 3.840 × 2 FLOP × 2,50 GHz |
| TF32 tensor | 19,2 TFLOPS | Bằng FP32, theo quy luật của bảng RTX 5090 và 5080 trong [whitepaper RTX Blackwell](https://images.nvidia.com/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf) (5090: 104,8 và 104,8) |
| BF16 tensor, cộng dồn FP32 | 38,4 TFLOPS | Gấp đôi FP32, cùng quy luật (5090: 209,5 so với 104,8) |

Whitepaper không có bảng riêng cho RTX 5060, nên hai dòng sau là suy ra. [Trang flopper.io về RTX 5060](https://flopper.io/gpu/nvidia-geforce-rtx-5060-8gb) ghi 19 / 19 / 38 TFLOPS (đã làm tròn, khớp 19,2 / 19,2 / 38,4), kèm FP4 là 307 dense và 614 khi có sparsity. Số 614 khớp "614 AI TOPS" của NVIDIA, và 614 / 16 = 38,4. Ba hằng số này nằm trong biến `PEAK` của `bench_utils.py`. Card của bạn có xung khác (bản OC của hãng card) thì tự sửa số và ghi nguồn vào README.

Về các con số: đỉnh lý thuyết, FLOPs/token và ước tính bộ nhớ tính bằng công thức và đã chạy thật. `bench_all.py` cần PyTorch và GPU nên chưa chạy trong môi trường soạn bài. Code đã qua `py_compile`, API đã đối chiếu với docs và mã nguồn PyTorch. Bài không đưa số đo tốc độ nào; phần "Kết quả kỳ vọng" chỉ nói hướng thay đổi.

### Cấu trúc thư mục

Làm tiếp trong `ai-roadmap/week11/` của Lab 6.

```
ai-roadmap/week11/
├── model.py, scale_configs.py   # đã có từ Lab 6
├── data/viwiki/                 # đã có từ Lab 6
├── bench_utils.py               # bước 1 — MFU, ước tính bộ nhớ, in bảng (không cần torch)
├── bench_all.py                 # bước 2 — đo 10 cấu hình, ghi bench.csv (khác bench.py của Bài giảng 2)
├── bench.csv                    # bước 3 — kết quả PC
├── bench_mac.csv                # bước 4 — kết quả Mac
└── README.md                    # bước 5 — thêm mục Lab 7
```

### Bước 0 — Môi trường và Triton cho torch.compile

Mục tiêu: biết phiên bản PyTorch, kiến trúc GPU, và cài Triton để `torch.compile` chạy được trên Windows.

`torch.compile` mặc định sinh kernel GPU bằng Triton. Trên Linux, Triton đi kèm PyTorch. Trên Windows, bạn cài gói [triton-windows](https://github.com/triton-lang/triton-windows). Trang đó ghi: Blackwell (sm120, RTX 50xx) chạy với Triton ≥ 3.3, PyTorch ≥ 2.7, CUDA ≥ 12.8. Gói cần vcredist, nhưng không cần MSVC vì đã kèm TinyCC. Chọn phiên bản theo bảng của họ, ví dụ PyTorch 2.10–2.11 dùng Triton 3.6, PyTorch 2.12–2.13 dùng Triton 3.7. Khi soạn bài, bảng chưa có dòng cho PyTorch 2.14; nếu bạn đang ở bản mới hơn bảng, mở lại trang trước khi cài.

**PC RTX 5060 (PowerShell):**

```bash
cd ai-roadmap\week11
..\week07\.venv\Scripts\activate
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_capability(0))"
pip uninstall -y triton
pip install -U "triton-windows<3.8"
python -c "import triton; print(triton.__version__)"
```

Thay `<3.8` bằng mốc ứng với PyTorch của bạn: `<3.7` cho 2.10–2.11, `<3.8` cho 2.12–2.13. Thiếu vcredist thì cài từ link trong README của triton-windows.

**MacBook Air M3:** không cài gì thêm. Bản Mac ở Bước 4 bỏ TF32, bf16, `torch.compile` và fused AdamW, vì là tính năng của CUDA hoặc chưa ổn định trên `mps`.

Kết quả kỳ vọng: dòng đầu in phiên bản torch, `13.0` và `(12, 0)`, tức kiến trúc sm\_120 của RTX 50xx. Dòng cuối in phiên bản Triton.

Tự kiểm tra:

- Chạy đoạn kiểm nhỏ: `python -c "import torch; f = torch.compile(lambda x: torch.sin(x) + x); print(f(torch.ones(3, device='cuda')))"`. Lần đầu mất vài giây để compile, rồi in ba số 1,8415.
- Nếu báo lỗi Triton, ghi lại lỗi rồi vẫn làm tiếp. `bench_all.py` tự bắt lỗi này và đo các dòng sau khi không có compile.

### Bước 1 — bench\_utils.py: MFU và ước tính bộ nhớ

Mục tiêu: có sẵn phần tính toán không cần GPU, kiểm trước trên bất kỳ máy nào, để `bench_all.py` chỉ còn việc đo.

File gồm bốn thứ. `PEAK` là ba hằng số ở đầu lab. `mfu()` là công thức ở trên. `uoc_bo_nho_gib()` là công thức bộ nhớ của Lab 5: 16N cho trọng số, gradient và Adam; 34·B·T·d mỗi lớp cho activation; 10·B·T·V cho logits; thêm 5·B·h·T² mỗi lớp khi không dùng SDPA. Khi bật checkpointing, mỗi Block chỉ giữ input fp32 (4·B·T·d byte), cộng activation của một Block lúc tính lại. Bài giảng 2 mục 8 tính input này ở 16 bit (2·B·T·d) theo Korthikanti; ở đây giữ 4 byte vì với bf16 autocast, dòng residual x giữa các Block vẫn là fp32 (embedding và phép cộng residual không bị hạ xuống bf16). Hai cách chênh nhau khoảng 0,28 GiB ở B = 256. `in_bang()` in bảng dạng markdown để dán thẳng vào README.

```python
# bench_utils.py — MFU, ước tính bộ nhớ và in bảng cho bench_all.py (không cần torch)

# Đỉnh lý thuyết RTX 5060 (dense, không sparsity). Tự kiểm lại với card của bạn rồi sửa nếu cần.
# FP32 = 3840 CUDA core × 2 FLOP × 2,50 GHz (trang NVIDIA) = 19,2 TFLOPS.
# BF16 tensor (cộng dồn FP32) = 2 × FP32 trên GeForce Blackwell (bảng RTX 5090/5080 trong whitepaper),
# khớp số 38 (làm tròn) trên flopper.io. TF32 tensor = FP32 = 19,2.
PEAK = {"fp32": 19.2e12, "tf32": 19.2e12, "bf16": 38.4e12}


def flops_per_token(N, L, T, d):
    return 6 * N + 12 * L * T * d


def mfu(tok_s, N, L, T, d, peak):
    """MFU = FLOPs thực sự dùng mỗi giây / đỉnh lý thuyết."""
    return flops_per_token(N, L, T, d) * tok_s / peak


def uoc_bo_nho_gib(N, B, T, d, L, n_head, V, flash=True, ckpt=False):
    """Công thức Lab 5 (Bài giảng 2 mục 2 và 8). ckpt=True: mỗi Block chỉ giữ input fp32 (4·B·T·d byte;
    bài giảng tính 2·B·T·d vì giả định 16 bit, nhưng với autocast dòng residual vẫn là fp32),
    cộng activation của MỘT Block lúc tính lại. Chỉ là ước tính, số thật đọc từ bench_all.py."""
    per_layer = 34 * B * T * d + (0 if flash else 5 * B * n_head * T * T)
    acts = (L * 4 * B * T * d + per_layer) if ckpt else L * per_layer
    return (16 * N + acts + 10 * B * T * V) / 1024 ** 3


def in_bang(rows):
    cot = ["cau_hinh", "batch", "ms_buoc", "tok_s", "vram_gb", "peak", "mfu", "ghi_chu"]
    print("| " + " | ".join(cot) + " |")
    print("|" + "---|" * len(cot))
    for r in rows:
        o = [r["cau_hinh"], r["batch"],
             f"{r['ms_buoc']:.1f}" if r.get("ms_buoc") else "—",
             f"{r['tok_s'] / 1000:.1f}k" if r.get("tok_s") else "—",
             f"{r['vram_gb']:.2f}" if r.get("vram_gb") else "—",
             r.get("peak", "—"),
             f"{100 * r['mfu']:.1f}%" if r.get("mfu") else "—",
             r.get("ghi_chu", "")]
        print("| " + " | ".join(str(x) for x in o) + " |")


if __name__ == "__main__":
    N, L, T, d, V, h = 13_884_672, 6, 256, 384, 8192, 6      # model Lab 5
    print(f"FLOPs moi token: {flops_per_token(N, L, T, d) / 1e6:.1f} MFLOP")
    for tok_s in [50_000, 100_000, 200_000]:                 # tốc độ GIẢ ĐỊNH, không phải số đo
        print(f"  gia dinh {tok_s // 1000}k tok/s -> MFU {100 * mfu(tok_s, N, L, T, d, PEAK['bf16']):.1f}% "
              f"(bf16) | {100 * mfu(tok_s, N, L, T, d, PEAK['fp32']):.1f}% (fp32)")
    for B, flash, ck in [(64, False, False), (64, True, False), (256, True, False), (256, True, True)]:
        print(f"  uoc bo nho B={B:3d} flash={flash!s:5s} ckpt={ck!s:5s}: "
              f"{uoc_bo_nho_gib(N, B, T, d, L, h, V, flash, ck):.2f} GiB")
    in_bang([{"cau_hinh": "vi du", "batch": "64x1", "ms_buoc": 150.0, "tok_s": 109226, "vram_gb": 3.1,
              "peak": "bf16", "mfu": 0.257, "ghi_chu": "hang mau, so gia"}])
```

Chạy: `python bench_utils.py`. Kết quả (đã chạy thật; mọi tốc độ ở đây là giả định để kiểm công thức, không phải số đo):

```bash
FLOPs moi token: 90.4 MFLOP
  gia dinh 50k tok/s -> MFU 11.8% (bf16) | 23.5% (fp32)
  gia dinh 100k tok/s -> MFU 23.5% (bf16) | 47.1% (fp32)
  gia dinh 200k tok/s -> MFU 47.1% (bf16) | 94.2% (fp32)
  uoc bo nho B= 64 flash=False ckpt=False: 3.36 GiB
  uoc bo nho B= 64 flash=True  ckpt=False: 2.65 GiB
  uoc bo nho B=256 flash=True  ckpt=False: 9.99 GiB
  uoc bo nho B=256 flash=True  ckpt=True : 6.57 GiB
| cau_hinh | batch | ms_buoc | tok_s | vram_gb | peak | mfu | ghi_chu |
|---|---|---|---|---|---|---|---|
| vi du | 64x1 | 150.0 | 109.2k | 3.10 | bf16 | 25.7% | hang mau, so gia |
```

Đọc kết quả:

- 2,65 GiB trùng số tính tay của Lab 5 cho B = 64 có SDPA. Tắt SDPA thêm 0,71 GiB cho ma trận attention T × T.
- B = 256 một lần ước tính gần 10 GiB, vượt 8 GB của card. Đây là lý do cần grad accumulation (4 lần × 64).
- Checkpointing chỉ hạ xuống 6,57 GiB, vì nó không đụng tới logits. Riêng logits đã là 10 × 256 × 256 × 8192 byte = 5,0 GiB. Với model này, phần tốn bộ nhớ nhất là lớp cuối, không phải các Block.
- 200k tok/s ở fp32 cho MFU 94%, gần như không thể. Nếu bảng thật có dòng fp32 vượt quá khoảng 60–70% thì nghi đo sai (quên `synchronize`) hoặc TF32 đang bật ngầm.

**Bổ sung — đo trần thực tế của card.** 38,4 TFLOPS là đỉnh lý thuyết ước lượng. Một phép nhân ma trận bf16 lớn (4096 × 4096) là việc dễ nhất cho tensor core, nên tốc độ của nó gần với trần mà card của bạn đạt được thật. Ý tưởng lấy từ bước kiểm GPU của Tuần 10; bản dưới đây đo theo trung vị như Bài giảng 2 mục 1.

```python
# peak_matmul.py — đo trần thực tế của card bằng một phép nhân ma trận bf16 lớn
import time
import torch

n = 4096
a = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
b = torch.randn(n, n, device="cuda", dtype=torch.bfloat16)
flop = 2 * n ** 3                      # n*n phần tử, mỗi phần tử n nhân + n cộng

times = []
for i in range(3 + 20):                # 3 lần đầu là warmup (khởi động cuBLAS)
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    c = a @ b
    torch.cuda.synchronize()           # đợi GPU làm xong rồi mới đọc đồng hồ
    if i >= 3:
        times.append(time.perf_counter() - t0)
times.sort()
t = times[len(times) // 2]             # trung vị
print(f"{n}x{n} bf16: trung vi {t * 1e3:.2f} ms -> {flop / t / 1e12:.1f} TFLOPS "
      f"({100 * flop / t / 38.4e12:.0f}% cua 38,4)")
```

Code đã qua `python -m py_compile`; môi trường soạn bài không có GPU nên chưa có số đo. Tính tay: một phép nhân tốn 2 × 4096³ ≈ 1,37 × 10¹¹ FLOP; nếu chạy đúng 38,4 TFLOPS thì mất khoảng 3,58 ms. Số ms in ra nhỏ hơn hẳn 3,6 thì nghi quên `synchronize()`. Ghi số TFLOPS đo được vào README cạnh `PEAK`: MFU dòng 6 chia cho 38,4 cho biết so với lý thuyết, còn chia cho số đo này cho biết vòng train còn cách trần thực tế của chính máy bạn bao xa.

Tự kiểm tra:

- Tính tay: 90,4 × 10^6 × 100.000 / 38,4 × 10^12 = 0,235, khớp dòng 100k.
- Đổi `V` thành `vocab_size` của bạn nếu khác 8192, xem dòng B = 256 còn vượt 8 GB không.

### Bước 2 — bench\_all.py

Mục tiêu: một script đo 10 cấu hình lần lượt, mỗi cấu hình bật thêm đúng một thứ so với dòng trước. Nhờ vậy chênh lệch giữa hai dòng liền nhau là tác dụng của một kỹ thuật.

File tên là `bench_all.py` để không trùng với `bench.py` của Bài giảng 2; hai file đặt cạnh nhau được. `bench.py` đo một cấu hình mỗi lần chạy, chọn bằng cờ (`--tf32`, `--dtype`, `--compile`, `--no_flash`, `--accum`, `--ckpt`), dùng token ngẫu nhiên, luôn bật fused AdamW trên CUDA, và cần `model.py` đã sửa ở mục 8 cho `--ckpt`. `bench_all.py` chạy liền 10 cấu hình cộng dồn trên `data/viwiki/train.bin`, có dòng riêng cho fused AdamW, và tự bọc checkpoint bằng `CkptBlock` nên dùng `model.py` gốc của Lab 5. Muốn thử nhanh một kỹ thuật thì dùng `bench.py`; muốn cả bảng thì dùng `bench_all.py`.

Mỗi kỹ thuật ứng với một dòng code:

| Dòng | Bật thêm | Code trong `bench_all.py` |
| --- | --- | --- |
| 1 | Baseline: fp32, attention tự viết, AdamW thường, B = 64 | `set_float32_matmul_precision("highest")`, `use_flash = False`, `fused=False` |
| 2 | TF32 cho phép nhân ma trận fp32 | `torch.set_float32_matmul_precision("high")` |
| 3 | bf16 autocast | `torch.autocast(device_type="cuda", dtype=torch.bfloat16)` |
| 4 | SDPA | `model.blocks[l].attn.use_flash = True` → `F.scaled_dot_product_attention` |
| 5 | `torch.compile` | `run = torch.compile(model)` |
| 6 | fused AdamW | `torch.optim.AdamW(..., fused=True)` |
| 7 | Thử B = 256 một lần | `micro=256` (ước tính 10 GiB, nên có thể OOM) |
| 8 | Grad accumulation 64 × 4 | 4 lần forward/backward, `loss / 4`, rồi một lần `step()` |
| 9 | Activation checkpointing | Bọc mỗi Block bằng `checkpoint(blk, x, use_reentrant=False)` |
| 10 | Checkpointing với B = 256 một lần | `micro=256` (ước tính 6,6 GiB) |

Bốn điểm API đã đối chiếu với mã nguồn PyTorch:

- `torch.set_float32_matmul_precision` nhận `"highest"` (mặc định, fp32 đầy đủ), `"high"` (cho dùng TF32) hoặc `"medium"`. Docstring ghi hiện chỉ có tác dụng trên CUDA.
- `torch.utils.checkpoint.checkpoint`: docstring yêu cầu truyền `use_reentrant` tường minh, khuyên dùng `use_reentrant=False`. `preserve_rng_state` mặc định `True`, nên dropout lúc tính lại giống lúc đầu.
- `torch.cuda.reset_peak_memory_stats()` xóa bộ đếm đỉnh; `torch.cuda.max_memory_allocated()` trả số byte tensor chiếm cao nhất từ lần xóa đó.
- [Hướng dẫn `torch.compile`](https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial.html) ghi rằng vài lần chạy đầu chậm hơn vì phải compile. Vì vậy script chạy `--warmup` bước trước khi bấm giờ, và ghi riêng thời gian bước đầu.

Ba chi tiết đo lường: GPU chạy bất đồng bộ, nên phải `synchronize()` trước khi đọc đồng hồ. Mỗi cấu hình tạo model mới với cùng seed. Dropout mặc định 0 để chỉ đo tốc độ, chạy `--dropout 0.1` nếu muốn giống hệt Lab 5.

```python
# bench_all.py — đo token/giây, ms/bước, VRAM đỉnh và MFU khi bật lần lượt từng kỹ thuật tăng tốc
# Khác bench.py của Bài giảng 2 (một cấu hình mỗi lần, chọn bằng cờ): file này chạy cả 10 cấu hình cộng dồn.
# python bench_all.py                 # PC RTX 5060, model Lab 5 (L=6, d=384, T=256)
# python bench_all.py --preset mac    # Mac: model nhỏ, chỉ các dòng chạy được trên mps
import argparse
import csv
import gc
import json
import os
import time
from contextlib import nullcontext

import numpy as np
import torch
import torch.nn as nn
from torch.utils.checkpoint import checkpoint
from model import GPT, GPTConfig
from bench_utils import PEAK, mfu, uoc_bo_nho_gib, in_bang
from scale_configs import n_params

ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="pc", choices=["pc", "mac"])
ap.add_argument("--data", default=None)
ap.add_argument("--warmup", type=int, default=5, help="bước chạy trước khi bấm giờ (gồm cả lúc compile)")
ap.add_argument("--steps", type=int, default=20, help="số bước được bấm giờ")
ap.add_argument("--dropout", type=float, default=0.0)
ap.add_argument("--out", default="bench.csv")
args = ap.parse_args()

if args.preset == "pc":
    device, data_dir = "cuda", args.data or "data/viwiki"
    L, H, D, T = 6, 6, 384, 256                       # đúng model Lab 5
    BUOC = [  # mỗi dòng chỉ ghi thứ thay đổi so với dòng trước (cộng dồn)
        ("1 fp32 (baseline)", dict(tf32=False, bf16=False, flash=False, compile=False, fused=False,
                                    micro=64, accum=1, ckpt=False)),
        ("2 + TF32", dict(tf32=True)),
        ("3 + bf16 autocast", dict(bf16=True)),
        ("4 + SDPA (use_flash)", dict(flash=True)),
        ("5 + torch.compile", dict(compile=True)),
        ("6 + fused AdamW", dict(fused=True)),
        ("7 thử B=256 một lần", dict(micro=256)),
        ("8 grad accum 64x4", dict(micro=64, accum=4)),
        ("9 + checkpointing 64x4", dict(ckpt=True)),
        ("10 checkpointing B=256", dict(micro=256, accum=1)),
    ]
else:
    device, data_dir = "mps", args.data or "data/shakespeare"
    L, H, D, T = 4, 4, 128, 64                        # baby GPT của Lab 5 bước 3
    BUOC = [
        ("1 fp32 (baseline)", dict(tf32=False, bf16=False, flash=False, compile=False, fused=False,
                                    micro=32, accum=1, ckpt=False)),
        ("4 + SDPA (use_flash)", dict(flash=True)),
        ("8 grad accum 32x4", dict(accum=4)),
        ("9 + checkpointing 32x4", dict(ckpt=True)),
    ]

meta = json.load(open(os.path.join(data_dir, "meta.json"), encoding="utf-8"))
V = meta["vocab_size"]                                # lấy từ prepare.py, không để cứng
data = np.memmap(os.path.join(data_dir, "train.bin"), dtype=np.uint16, mode="r")
rng = np.random.default_rng(0)


def get_batch(B):
    ix = rng.integers(0, len(data) - T - 1, size=B)
    x = torch.from_numpy(np.stack([data[i:i + T].astype(np.int64) for i in ix]))
    y = torch.from_numpy(np.stack([data[i + 1:i + 1 + T].astype(np.int64) for i in ix]))
    if device == "cuda":
        return x.pin_memory().to(device, non_blocking=True), y.pin_memory().to(device, non_blocking=True)
    return x.to(device), y.to(device)


def sync():
    if device == "cuda":
        torch.cuda.synchronize()
    elif device == "mps":
        torch.mps.synchronize()


class CkptBlock(nn.Module):
    """Bọc một Block: forward không giữ activation bên trong, backward tính lại."""

    def __init__(self, blk):
        super().__init__()
        self.blk = blk

    def forward(self, x):
        return checkpoint(self.blk, x, use_reentrant=False)


def chay(c):
    torch.set_float32_matmul_precision("high" if c["tf32"] else "highest")   # "high" = cho phép TF32
    if device == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    torch.manual_seed(0)
    cfg = GPTConfig(vocab_size=V, block_size=T, n_layer=L, n_head=H, n_embd=D, dropout=args.dropout)
    model = GPT(cfg).to(device)
    N = sum(p.numel() for p in model.parameters())
    for blk in model.blocks:
        blk.attn.use_flash = c["flash"]               # False: tự tính softmax, giữ ma trận T×T
    if c["ckpt"]:
        for i in range(L):
            model.blocks[i] = CkptBlock(model.blocks[i])
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4, betas=(0.9, 0.95), weight_decay=0.1,
                            fused=c["fused"])
    run = torch.compile(model) if c["compile"] else model
    ctx = torch.autocast(device_type="cuda", dtype=torch.bfloat16) if c["bf16"] else nullcontext()

    def step():
        opt.zero_grad(set_to_none=True)
        for _ in range(c["accum"]):
            x, y = get_batch(c["micro"])
            with ctx:
                _, loss = run(x, y)
            (loss / c["accum"]).backward()            # chia để gradient là trung bình của cả batch lớn
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        return loss

    t0 = time.perf_counter()
    step()
    sync()
    t_dau = time.perf_counter() - t0                  # bước đầu: gồm thời gian compile nếu có
    for _ in range(args.warmup - 1):
        step()
    sync()
    t0 = time.perf_counter()
    for _ in range(args.steps):
        loss = step()
    sync()
    dt = (time.perf_counter() - t0) / args.steps
    tok_s = c["micro"] * c["accum"] * T / dt
    if device == "cuda":
        vram = torch.cuda.max_memory_allocated() / 1024 ** 3
    else:
        vram = torch.mps.driver_allocated_memory() / 1024 ** 3   # mps không có số đỉnh: lấy số hiện tại
    peak = "bf16" if c["bf16"] else "tf32" if c["tf32"] else "fp32"
    return {"ms_buoc": 1000 * dt, "tok_s": tok_s, "vram_gb": vram, "peak": peak,
            "mfu": mfu(tok_s, N, L, T, D, PEAK[peak]) if device == "cuda" else None,  # PEAK là của RTX 5060
            "buoc_dau_s": t_dau, "loss": loss.item(), "N": N}


rows, c = [], {}
for ten, thay_doi in BUOC:
    c = {**c, **thay_doi}
    uoc = uoc_bo_nho_gib(n_params(V, T, L, D)[0], c["micro"], T, D, L, H, V,
                         flash=c["flash"], ckpt=c["ckpt"])
    r = {"cau_hinh": ten, "batch": f"{c['micro']}x{c['accum']}"}
    try:
        r.update(chay(c))
        r["ghi_chu"] = f"buoc dau {r['buoc_dau_s']:.1f}s, loss {r['loss']:.2f}"
    except torch.cuda.OutOfMemoryError:
        r["ghi_chu"] = f"OOM (uoc tinh {uoc:.1f} GiB)"
    except Exception as e:                            # thường gặp: torch.compile thiếu Triton trên Windows
        r["ghi_chu"] = f"loi {type(e).__name__}: {(str(e).splitlines() or [''])[0][:60]}"
        if thay_doi.get("compile"):
            c["compile"] = False                      # các dòng sau chạy không compile
            r["ghi_chu"] += " -> tat compile"
    print(f"{ten:26s} {r['batch']:6s} {r.get('tok_s', 0) / 1000:7.1f}k tok/s  {r['ghi_chu']}")
    rows.append(r)
    gc.collect()
    if device == "cuda":
        torch.cuda.empty_cache()
    if c["compile"]:
        torch._dynamo.reset()                         # xoá đồ thị đã compile trước khi sang dòng sau

with open(args.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["cau_hinh", "batch", "ms_buoc", "tok_s", "vram_gb", "peak", "mfu",
                                      "buoc_dau_s", "loss", "N", "ghi_chu"])
    w.writeheader()
    w.writerows(rows)
print()
in_bang(rows)
print("\nda ghi", args.out)
```

Code này đã qua `python -m py_compile`. Phần chạy cần GPU của bạn.

Tự kiểm tra (đọc code, chưa cần chạy):

- Vì sao dòng 8 chia `loss` cho `accum`? Vì `backward()` cộng dồn gradient vào `.grad`. Không chia thì gradient lớn gấp 4 lần gradient của một batch 256 thật.
- Vì sao `use_flash` phải đặt trước khi bọc `CkptBlock` và trước `torch.compile`? Sau khi bọc, đường dẫn thành `model.blocks[l].blk.attn`. Sau khi compile, đổi cờ có thể khiến compile chạy lại.

### Bước 3 — Chạy và đọc bảng kết quả

Mục tiêu: có `bench.csv` 10 dòng và giải thích được từng chênh lệch giữa hai dòng liền nhau.

Tắt trình duyệt và các chương trình dùng GPU, cắm sạc nếu là laptop. Chạy thử nhanh trước: `python bench_all.py --warmup 2 --steps 3`. Thấy đủ 10 dòng thì chạy thật: `python bench_all.py`. Ước lượng 5–15 phút, phần lớn là thời gian compile và các dòng fp32.

Kết quả kỳ vọng: 10 dòng tiến độ, rồi một bảng markdown cùng cột với bảng mẫu ở Bước 1. Bài không đưa số đo; bảng dưới đây ghi **hướng thay đổi** nên thấy và lý do. Nếu số của bạn đi ngược, đó là một kết quả đáng ghi vào README, không phải bài sai.

| Dòng | So với dòng trước, nên thấy | Vì sao |
| --- | --- | --- |
| 1 fp32 | Mốc so. Chậm nhất, VRAM cao | fp32 trên CUDA core, ma trận attention T × T lưu lại |
| 2 TF32 | Tok/s tăng ít hoặc gần như không đổi | Trên GeForce Blackwell, đỉnh TF32 dense bằng đỉnh FP32 (19,2 và 19,2); lợi ích chỉ đến từ tensor core dùng bộ nhớ hiệu quả hơn |
| 3 bf16 | Tok/s tăng rõ, VRAM giảm. MFU có thể giảm dù nhanh hơn | Đỉnh bf16 gấp đôi, activation còn 2 byte. MFU đổi mẫu số từ 19,2 sang 38,4 |
| 4 SDPA | Tok/s tăng, VRAM giảm | Không tạo ma trận T × T; công thức Bước 1 ước giảm khoảng 0,7 GiB |
| 5 compile | `buoc dau` dài (vài giây đến vài chục giây). Tok/s tăng, mức tăng tùy máy | Gộp các phép tính từng phần tử (GELU, LayerNorm, cộng residual) thành ít kernel hơn |
| 6 fused AdamW | Tăng nhỏ | Bước optimizer cho 13,9 triệu tham số chỉ là phần nhỏ của một bước |
| 7 B=256 | Nhiều khả năng in `OOM` | Ước tính 10 GiB, card có 8 GB |
| 8 accum 64×4 | Tok/s gần dòng 6, VRAM gần dòng 6, ms/bước gần gấp 4 | Cùng micro-batch 64. Một bước giờ xử lý 65.536 token, bằng batch 256 thật |
| 9 + checkpointing | VRAM giảm, tok/s giảm | Forward chạy lại trong backward: khoảng 8N thay vì 6N FLOPs mỗi token, tức chậm hơn cỡ 1/4 nếu chỉ tính FLOPs |
| 10 checkpointing B=256 | Có thể chạy được | Ước tính 6,6 GiB, logits chiếm 5,0 GiB |

Hai điều về MFU:

- MFU chỉ đếm FLOPs của model (6N + 12LTd), không đếm phần tính lại của checkpointing. Vì vậy dòng 9 có MFU thấp hơn dù GPU bận ngang dòng 8. Đó là điều MFU muốn nói: GPU làm bao nhiêu việc có ích.
- Model 14 triệu tham số có ma trận bé (384 × 384). Kernel ngắn, chi phí gọi kernel và đọc ghi bộ nhớ chiếm phần lớn, nên MFU thấp là bình thường. Bài giảng 2 tuần 10 đã giả định 5–20 TFLOPS hiệu dụng, tức 13–52% của 38,4.

Tự kiểm tra:

- Tính lại bằng tay MFU của một dòng từ cột `tok_s`: 90,4 × 10^6 × tok\_s / 38,4 × 10^12 (hoặc / 19,2 × 10^12 cho dòng 1–2). Khớp cột `mfu`.
- `tok_s × ms_buoc / 1000` bằng số token mỗi bước: 16.384 cho batch `64x1`, 65.536 cho `64x4` và `256x1`.
- Cột `loss` ở dòng 1–10 đều thấp hơn ln V (khoảng 9,0) một chút và gần nhau, vì mỗi cấu hình chỉ train vài chục bước với lr 1e-4. Loss `nan` ở dòng nào thì kỹ thuật ở dòng đó đang dùng sai.
- Chạy lại `python bench_all.py` lần hai: tok/s mỗi dòng lệch lần đầu dưới khoảng 5%. Lệch nhiều hơn thì tăng `--steps 50` và kiểm xem có chương trình khác đang dùng GPU không.

### Bước 4 — Bản nhỏ trên Mac

Mục tiêu: thấy tác dụng của SDPA, grad accumulation và checkpointing trên `mps` với baby GPT của Lab 5 (L = 4, d = 128, T = 64).

Chạy: `python bench_all.py --preset mac --out bench_mac.csv`. Preset này chỉ có bốn dòng 1, 4, 8, 9, với micro-batch 32. Cột `mfu` để trống vì `PEAK` là của RTX 5060. Cột `vram_gb` lấy từ `torch.mps.driver_allocated_memory()`: đây là bộ nhớ driver đang giữ lúc đo, không phải đỉnh, và M3 dùng chung RAM với CPU.

Kết quả kỳ vọng (ước lượng): chạy dưới 2 phút. SDPA có thể nhanh hơn hoặc ngang, vì với T = 64 ma trận attention rất nhỏ. Grad accumulation giữ tok/s gần như cũ. Checkpointing chậm hơn.

Tự kiểm tra: `bench_mac.csv` có 4 dòng số; cột `loss` gần ln 65 = 4,17.

### Bước 5 — README

Mục tiêu: thêm mục Lab 7 vào `README.md` của tuần. Dán nguyên bảng markdown mà `bench_all.py` in ra, rồi trả lời bốn câu hỏi bằng số của bạn.

```markdown
# Tuần 11 — Lab 7: tăng tốc train

## Máy
- GPU: RTX 5060 8 GB, torch ___, CUDA ___, compute capability ___, triton ___
- Peak dùng cho MFU: fp32 ___ TFLOPS, tf32 ___, bf16 ___ (nguồn: ___)
- Lệnh: python bench_all.py --warmup ___ --steps ___

## Kết quả (bench.csv)
(dán bảng markdown mà bench_all.py in ra)

## Trả lời
1. Kỹ thuật nào tăng tok/s nhiều nhất, bao nhiêu lần so với dòng trước nó? ___
2. Tổng cộng từ dòng 1 đến dòng 6 nhanh lên ___ lần. MFU dòng 6 là ___%.
3. Dòng 7 có OOM không? VRAM dòng 8 và 9 là ___ và ___ GB; checkpointing làm chậm ___%.
4. train.py của Lab 5 đã dùng sẵn những kỹ thuật nào trong bảng? ___ Còn thiếu gì? ___

## Mac (bench_mac.csv)
(dán bảng)
```

Câu 4 có đáp án trong code Lab 5: `train.py` đã dùng bf16 autocast trên CUDA, SDPA (vì `use_flash` mặc định `True`) và `fused=(device == "cuda")`. Nó chưa dùng `torch.compile`, grad accumulation hay checkpointing. Với B = 64 và VRAM ước lượng 3–4 GB, nó cũng không cần hai thứ sau.

Tự kiểm tra:

- Không còn ô `___`. Dòng nào báo lỗi thì chép nguyên cột `ghi_chu`.
- `bench.csv` và `bench_mac.csv` (nếu có) đã commit.

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Dòng 5 ghi `loi ... -> tat compile`, lỗi nhắc tới Triton hoặc `inductor` | Chưa cài `triton-windows`, hoặc sai phiên bản so với PyTorch | Làm lại Bước 0 theo bảng phiên bản trên trang triton-windows; kiểm vcredist. Không sửa được thì ghi lỗi vào README, các dòng sau vẫn đo không compile |
| `RuntimeError: Found no NVIDIA driver` hoặc `cuda` không có | Đang chạy venv khác hoặc torch bản CPU | Kích hoạt venv week07; kiểm lại như Lab 5 Bước 0 |
| Dòng 1 OOM | Màn hình hoặc tiến trình khác giữ VRAM; fp32 cộng ma trận T × T tốn hơn số ước 16-bit | `nvidia-smi`, dừng tiến trình cũ. Vẫn OOM thì sửa `micro=64` thành 32 ở dòng 1 và ghi vào README |
| Dòng 7 KHÔNG OOM | Allocator hoặc compile tiết kiệm hơn công thức ước tính | Không phải lỗi. Ghi VRAM thật và so với 10 GiB ước tính |
| Tok/s giữa hai lần chạy lệch hơn 10% | GPU đang làm việc khác, laptop chạy pin, hoặc số bước đo quá ít | Cắm sạc, tắt ứng dụng khác, chạy `--steps 50` |
| MFU dòng 1–2 cao bất thường (trên 70%) | Đo sai, hoặc `PEAK` sai với card của bạn | Giữ `sync()` trước khi đọc đồng hồ; kiểm lại số core và xung của card |
| Dòng 3 nhanh hơn nhưng MFU thấp hơn dòng 2 | Mẫu số đổi từ 19,2 sang 38,4 TFLOPS | Đúng như thiết kế; so tok/s để biết nhanh hay chậm |
| `loss` là `nan` ở một dòng | Kỹ thuật ở dòng đó dùng sai, ví dụ quên chia `loss / accum` kèm lr lớn | So code dòng đó với Bước 2 |
| `AttributeError: 'CkptBlock' object has no attribute 'attn'` | Đổi `use_flash` sau khi đã bọc Block | Đặt `use_flash` trước vòng bọc, như trong `chay()` |
| Mac: `AttributeError` quanh `torch.mps` | PyTorch quá cũ | Cập nhật PyTorch theo Lab 5 Bước 0 (≥ 2.11) |

### Tiêu chí đạt

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Môi trường | In compute capability `(12, 0)`; đoạn `torch.compile` nhỏ chạy được, hoặc có lỗi ghi lại | — |
| 1 | `bench_utils.py` | In đúng 90,4 MFLOP, 2,65 / 9,99 / 6,57 GiB | Đã chạy thật |
| 2 | `bench_all.py` | Giải thích được hai câu tự kiểm tra | Đã qua `py_compile`; chưa chạy trên GPU |
| 3 | Bảng PC | `bench.csv` đủ 10 dòng; MFU tính tay khớp một dòng; mỗi chênh lệch có một câu giải thích | — |
| 4 | Mac (nếu làm) | `bench_mac.csv` 4 dòng | — |
| 5 | README | Không còn `___`; có nguồn của số peak | — |

### Kết quả kỳ vọng

Chỉ các số tính bằng công thức là cố định. Mọi số đo là của bạn.

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| FLOPs mỗi token (model Lab 5) | 90,4 MFLOP | 6N + 12LTd, đã chạy |
| Peak RTX 5060 | 19,2 (FP32, TF32) / 38,4 (BF16) TFLOPS | NVIDIA, whitepaper RTX Blackwell, flopper.io |
| VRAM ước tính B = 64 có / không SDPA | 2,65 / 3,36 GiB | Công thức Lab 5, đã chạy |
| VRAM ước tính B = 256, không / có checkpointing | 9,99 / 6,57 GiB | Công thức, đã chạy |
| Tok/s dòng 6 | ước lượng 55k–220k | 5–20 TFLOPS hiệu dụng, như Lab 5 |
| MFU dòng 6 | ước lượng 13–52% | Cùng giả định, chia 38,4 |
| Thứ tự tok/s | Tăng qua dòng 3, 4, 5; dòng 9 chậm hơn dòng 8 | Bảng hướng thay đổi ở Bước 3 |
| Dòng 7 | ước lượng: OOM | 9,99 GiB > 8 GB |

## Bài tập có lời giải

Mười ba bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–10 Vừa, Bài 11–13 Khó. Làm trên giấy trước, máy tính bỏ túi được phép, rồi mới xem gợi ý, cuối cùng mới xem lời giải. Mọi con số đã được tính lại bằng Python 3.13 và NumPy 2.x trên CPU; máy soạn bài không có PyTorch và GPU, nên code ở đây chỉ dùng thư viện chuẩn và NumPy. Bài nào có tốc độ (token/giây, ms/bước) thì đó là số **giả định để luyện**, ghi rõ trong đề; số thật là số bench\_all.py (Lab 7) hoặc bench.py (Bài giảng 2) in ra trên máy bạn.

Số chuẩn dùng trong mọi bài, giống hai bài giảng và hai lab: GPT Lab 5 có N = 13.884.672 tham số, trong đó phần không tính embedding (các Block cộng ln\_f) là 10.640.640; mỗi lần train thấy D = 4000 × 64 × 256 = 65.536.000 token; L = 6, d = 384, T = 256, h = 6, V = 8192; FLOP mỗi token 6N + 12LTd = 90,4 triệu; đỉnh RTX 5060 (ước lượng, dense) là 38,4 TFLOPS bf16 và 19,2 TFLOPS fp32/tf32. Bài đổi loss sang bit mỗi byte đã có ở Bài 13 Tuần 10 và Lab 6 Bước 5, nên không lặp lại ở đây.

### Bài 1 (Dễ) — Tính tay lịch warmup + cosine

Dùng đúng hàm get\_lr của train.py Lab 5, với η\_max = 1e-3, η\_min = 1e-4, warmup W = 100 bước, max\_iters T = 1000. (a) Tính lr tại t = 0, 49, 100, 550, 1000. (b) Lịch đặt cho 1000 bước nhưng bạn dừng ở bước 400. Lúc dừng lr là bao nhiêu, và điều đó ảnh hưởng gì tới loss đo được?

**Gợi ý.** Khi t < W: lr = η\_max × (t + 1) / W, có "+1" nên bước 0 không bằng 0. Khi W ≤ t < T: đặt r = (t − W) / (T − W), lr = η\_min + 0,5 × (1 + cos πr) × (η\_max − η\_min). Khi t ≥ T: giữ η\_min.

**Lời giải.**

| t | Đoạn | Tính | lr |
| --- | --- | --- | --- |
| 0 | warmup | 1e-3 × 1 / 100 | 1,0 × 10⁻⁵ |
| 49 | warmup | 1e-3 × 50 / 100 | 5,0 × 10⁻⁴ |
| 100 | cosine, r = 0 | 1e-4 + 0,5 × 2 × 9e-4 | 1,0 × 10⁻³ |
| 550 | cosine, r = 450 / 900 = 0,5 | 1e-4 + 0,5 × (1 + 0) × 9e-4 | 5,5 × 10⁻⁴ |
| 1000 | t ≥ T | giữ η\_min | 1,0 × 10⁻⁴ |

Ở t = 550, cos(π/2) = 0 nên lr nằm đúng giữa η\_max và η\_min. Đây là cách kiểm nhanh mọi lịch cosine: giữa đoạn cosine phải là trung bình cộng hai đầu.

Dừng ở t = 400: r = 300 / 900 = 1/3, cos(π/3) = 0,5, lr = 1e-4 + 0,5 × 1,5 × 9e-4 = 7,75 × 10⁻⁴, vẫn còn 77,5% η\_max. Model chưa được "hạ lr" nên còn dao động quanh đáy, loss đo được cao hơn khả năng thật của nó. Đây đúng là lỗi Chinchilla chỉ ra ở Kaplan (Bài giảng 1, mục 5): lần chạy ngắn hơn lịch bị đánh giá thấp.

```python
# b1_lr.py — lịch warmup tuyến tính + cosine, đúng hàm get_lr của Lab 5
import math

def get_lr(it, max_lr=1e-3, min_lr=1e-4, warmup=100, max_iters=1000):
    if it < warmup:                                   # warmup tuyến tính
        return max_lr * (it + 1) / warmup
    if it >= max_iters:                               # hết lịch: giữ min
        return min_lr
    ratio = (it - warmup) / (max_iters - warmup)      # cosine từ max về min
    return min_lr + 0.5 * (1 + math.cos(math.pi * ratio)) * (max_lr - min_lr)

for it in [0, 49, 99, 100, 550, 775, 999, 1000]:
    print(f"t={it:4d}  lr={get_lr(it):.4e}")
# lịch đặt cho 1000 bước nhưng dừng ở bước 400
print(f"dung som o t=400: lr={get_lr(400):.4e}")
```

Kết quả (đã chạy, Python 3.13):

```bash
t=   0  lr=1.0000e-05
t=  49  lr=5.0000e-04
t=  99  lr=1.0000e-03
t= 100  lr=1.0000e-03
t= 550  lr=5.5000e-04
t= 775  lr=2.3180e-04
t= 999  lr=1.0000e-04
t=1000  lr=1.0000e-04
dung som o t=400: lr=7.7500e-04
```

Để ý t = 99 đã chạm η\_max nhờ "+1", nên t = 100 nối liền không bị gãy.

### Bài 2 (Dễ) — Bao nhiêu epoch, và khi nào là overfit

Mỗi bước có B × T = 16.384 token, chạy 5000 bước, tập train có 10 triệu token. (a) Model thấy bao nhiêu token, tức bao nhiêu epoch (lượt qua dữ liệu)? (b) So với Lab 6 (65.536.000 token trên khoảng 14,8 triệu token train). (c) Kể hai dấu hiệu trong train\_log.csv cho thấy model đang học thuộc, và việc nên làm.

**Gợi ý.** Epoch = D / số token train. get\_batch lấy vị trí ngẫu nhiên, nên "một epoch" chỉ là trung bình: có đoạn được thấy nhiều lần, có đoạn chưa thấy lần nào.

**Lời giải.**

D = 16.384 × 5000 = 81.920.000 token. Epoch = 81.920.000 / 10.000.000 ≈ 8,2 lượt. Lab 6: 65.536.000 / 14.800.000 ≈ 4,4 lượt (đúng con số Lab 6 Bước 2 ghi). Bài này lặp dữ liệu gần gấp đôi Lab 6, nên nguy cơ học thuộc cao hơn.

Hai dấu hiệu, đọc từ hai cột train\_loss và val\_loss:

- Train loss vẫn giảm đều nhưng val loss ngừng giảm rồi đi lên. Khoảng cách val − train cứ nới rộng qua mỗi lần log.
- best\_val (checkpoint tốt nhất) nằm ở giữa lần chạy, không ở cuối. Lúc đó ckpt.pt do train.py lưu là của bước tốt nhất, không phải bước cuối.

Việc nên làm: dùng checkpoint val tốt nhất; thêm dữ liệu (Lab 5 với python get\_wiki.py --mb 150 còn khoảng 1,5 lượt); giữ dropout 0,1; hoặc chọn model nhỏ hơn. Model càng lớn càng học thuộc nhanh khi dữ liệu lặp, nên ở Lab 6 hiện tượng này thường thấy ở d384 trước.

### Bài 3 (Dễ) — C = 6ND và GPU-giờ

(a) Tính C cho lần chạy d384 của Lab 6 theo hai cách: 6 · N\_không\_emb · D (để so với luật scaling) và (6N + 12LTd) · D (để ước giờ chạy). (b) Với đỉnh bf16 38,4 TFLOPS, lần chạy mất bao nhiêu phút ở MFU 10%, 25%, 40%? (c) Llama 3 8B (N lấy tròn 8 × 10⁹, D = 15 × 10¹² token theo Meta) cần bao nhiêu GPU-giờ trên RTX 5060 ở MFU 30%? Chia cho 1000 và 10.000 card thì mất bao nhiêu ngày?

**Gợi ý.** Thời gian = C / (đỉnh × MFU). 1 GPU-giờ = một card chạy một giờ. Phép chia cho nhiều card giả định chúng chạy song song hoàn hảo, điều không bao giờ đúng hẳn.

**Lời giải.**

(a) 6 × 10.640.640 × 65.536.000 ≈ 4,184 × 10¹⁵ FLOPs, khớp bảng Lab 6 Bước 1. Còn FLOP thật mỗi token là 6 × 13.884.672 + 12 × 6 × 256 × 384 = 83,3 + 7,1 = 90,4 triệu, nhân D ra 5,924 × 10¹⁵. Hai số khác nhau 42% vì trả lời hai câu hỏi khác nhau: số đầu đặt điểm lên đồ thị scaling, số sau ước giờ chạy và MFU.

(b) Ở MFU 25%: 5,924 × 10¹⁵ / (38,4 × 10¹² × 0,25) ≈ 617 s ≈ 10,3 phút, tức 0,17 GPU-giờ. MFU 10% ra 25,7 phút, 40% ra 6,4 phút.

(c) C = 6 × 8 × 10⁹ × 15 × 10¹² = 7,2 × 10²³. Thời gian = 7,2 × 10²³ / (38,4 × 10¹² × 0,3) ≈ 6,25 × 10¹⁰ s ≈ 1,74 × 10⁷ GPU-giờ, khoảng 1.982 năm trên một card. Con số này khớp dòng Llama 3 8B ở Bài giảng 1 mục 3. Chia cho 1000 card: 723 ngày; 10.000 card: 72 ngày.

```python
# b3_compute.py — C = 6ND và đổi ra thời gian GPU
N_tong, N_ne = 13_884_672, 10_640_640        # GPT Lab 5: tổng / không tính embedding (đã gồm ln_f)
L, T, d = 6, 256, 384
D = 4000 * 64 * 256                          # 65.536.000 token
PEAK_BF16 = 38.4e12                          # ước lượng, RTX 5060, dense

C_scaling = 6 * N_ne * D                     # dùng để so với luật scaling (Lab 6)
f_tok = 6 * N_tong + 12 * L * T * d          # FLOP thật mỗi token (MFU, ước giờ chạy)
C_chay = f_tok * D
print(f"C (scaling, N khong emb) = {C_scaling:.3e} FLOPs")
print(f"FLOP/token = {f_tok/1e6:.1f}M -> C (de uoc gio) = {C_chay:.3e} FLOPs")
for mfu in (0.10, 0.25, 0.40):
    s = C_chay / (PEAK_BF16 * mfu)
    print(f"  MFU {mfu:.0%}: {s/60:5.1f} phut = {s/3600:.3f} GPU-gio")

# Llama 3 8B: N lấy tròn 8e9, D = 15e12 token (Meta)
C8 = 6 * 8e9 * 15e12
h = C8 / (PEAK_BF16 * 0.30) / 3600
print(f"Llama 3 8B: C = {C8:.2e}; 1 RTX 5060 o MFU 30%: {h:.3e} GPU-gio = {h/24/365:,.0f} nam")
for n_gpu in (1000, 10000):
    print(f"  chia cho {n_gpu} card: {h/n_gpu/24:,.0f} ngay")
```

Kết quả (đã chạy):

```bash
C (scaling, N khong emb) = 4.184e+15 FLOPs
FLOP/token = 90.4M -> C (de uoc gio) = 5.924e+15 FLOPs
  MFU 10%:  25.7 phut = 0.428 GPU-gio
  MFU 25%:  10.3 phut = 0.171 GPU-gio
  MFU 40%:   6.4 phut = 0.107 GPU-gio
Llama 3 8B: C = 7.20e+23; 1 RTX 5060 o MFU 30%: 1.736e+07 GPU-gio = 1,982 nam
  chia cho 1000 card: 723 ngay
  chia cho 10000 card: 72 ngay
```

Thời gian ở (b) chưa tính eval; train.py đánh giá mỗi 100 bước nên thời gian thật dài thêm khoảng 1/3 (Bài giảng 2, mục 10).

### Bài 4 (Dễ) — Vì sao trục hoành chỉ đếm tham số không tính embedding

(a) Với bốn cỡ của Lab 6, embedding (tok\_emb + pos\_emb) chiếm bao nhiêu phần trăm tổng tham số? Bốn model trải bao nhiêu lần theo N không tính embedding, và theo N tổng? (b) Fit L = a · N^(−α) cho bốn val cuối của fit\_scaling.py --fake (4,2228; 4,0542; 3,8783; 3,7250, dữ liệu giả) theo hai cách đếm N. Độ dốc từng đoạn nối hai điểm liền nhau thay đổi thế nào? (c) Kết luận: vì sao Kaplan và Lab 6 dùng N không tính embedding?

**Gợi ý.** Embedding là bảng tra: mỗi token chỉ đọc một dòng, gần như không có phép nhân. Phần "suy nghĩ" (6N FLOP mỗi token) nằm ở các Block. Đường thẳng trên log-log thì độ dốc từng đoạn phải gần bằng nhau.

**Lời giải.** Embedding = V · d + T · d = 8448 · d. d128: 1.081.344 / 1.873.152 = 57,7%; d384: 3.244.032 / 13.884.672 = 23,4%. Theo N không tính embedding, bốn model trải 10.640.640 / 791.808 = 13,4 lần; theo N tổng chỉ 7,4 lần, vì phần embedding "đệm" model nhỏ nhiều hơn model lớn.

```python
# b4_nonemb.py — fit luật lũy thừa theo N không tính embedding và theo N tổng
import numpy as np

V, T = 8192, 256
cfgs = [("d128", 4, 128), ("d192", 4, 192), ("d256", 6, 256), ("d384", 6, 384)]
loss = np.array([4.2228, 4.0542, 3.8783, 3.7250])   # val cuối của fit_scaling.py --fake (DỮ LIỆU GIẢ)

N_ne = np.array([L * (12 * d * d + 10 * d) + 2 * d for _, L, d in cfgs])
N_tg = N_ne + np.array([V * d + T * d for _, _, d in cfgs])
for (ten, _, _), a, b in zip(cfgs, N_ne, N_tg):
    print(f"{ten}: N khong emb {a:>11,}  N tong {b:>11,}  embedding chiem {(b - a) / b:.1%}")
print(f"khoang trai: khong emb {N_ne[-1] / N_ne[0]:.2f} lan, tong {N_tg[-1] / N_tg[0]:.2f} lan")

for ten, N in [("khong emb", N_ne), ("tong", N_tg)]:
    lx, ly = np.log(N), np.log(loss)
    k, c = np.polyfit(lx, ly, 1)
    du = ly - (k * lx + c)
    r2 = 1 - (du ** 2).sum() / ((ly - ly.mean()) ** 2).sum()
    doc = np.diff(ly) / np.diff(lx)                   # độ dốc từng đoạn nối hai điểm liền nhau
    print(f"fit theo N {ten:9s}: alpha = {-k:.4f}, R2 = {r2:.4f}, doc tung doan = {np.round(-doc, 4)}")
```

Kết quả (đã chạy, numpy 2.x):

```bash
d128: N khong emb     791,808  N tong   1,873,152  embedding chiem 57.7%
d192: N khong emb   1,777,536  N tong   3,399,552  embedding chiem 47.7%
d256: N khong emb   4,734,464  N tong   6,897,152  embedding chiem 31.4%
d384: N khong emb  10,640,640  N tong  13,884,672  embedding chiem 23.4%
khoang trai: khong emb 13.44 lan, tong 7.41 lan
fit theo N khong emb: alpha = 0.0479, R2 = 0.9996, doc tung doan = [0.0504 0.0453 0.0498]
fit theo N tong     : alpha = 0.0625, R2 = 0.9987, doc tung doan = [0.0684 0.0627 0.0576]
```

Theo N không tính embedding, ba độ dốc dao động quanh 0,048 (chỉ do nhiễu). Theo N tổng, độ dốc giảm đều từ 0,068 xuống 0,058: đường bị cong, đúng điều Lab 6 Bước 1 cảnh báo. Fit thẳng trên đường cong cho α = 0,0625, lớn hơn 30%, và ngoại suy lên model lớn (nơi embedding gần như không đáng kể) sẽ quá lạc quan. Kaplan chọn N không tính embedding vì với cách đếm này, các model khác cỡ và khác hình dạng mới nằm trên cùng một đường thẳng. Khi model lớn lên, hai cách đếm gần nhau dần: ở d384 chỉ còn lệch 23%.

### Bài 5 (Vừa) — Chia ngân sách compute theo Chinchilla

Hai ngân sách: (1) C = 4,184 × 10¹⁵ FLOPs, đúng compute của d384 trong Lab 6; (2) một RTX 5060 chạy 24 giờ ở MFU 30% trên đỉnh bf16 38,4 TFLOPS. Với mỗi ngân sách: (a) chia theo quy tắc D = 20N; (b) chia theo công thức đóng N\* = G · (C/6)^a của Bài giảng 1 mục 6, bộ hệ số Besiroglu 2024; (c) model tối ưu đó phải lặp 14,8 triệu token Wikipedia của bạn bao nhiêu lượt? Kết luận gì cho Lab 6?

**Gợi ý.** Thay D = 20N vào C = 6ND ra C = 120N². Với công thức đóng, Bài giảng 1 đã tính sẵn a = β / (α + β) ≈ 0,513 và G ≈ 0,120. Ngân sách (2) là 38,4 × 10¹² × 0,3 × 86.400 giây.

**Lời giải.**

Ngân sách (1): N = √(4,184 × 10¹⁵ / 120) = √(3,487 × 10¹³) ≈ 5,9 triệu tham số, D = 20N ≈ 118 triệu token. Cùng compute đó, d384 dùng N = 10,6 triệu và D = 65,5 triệu, tức D/N ≈ 6,2: model hơi to so với số token. Nhưng 118 triệu token là 8 lượt qua dữ liệu của bạn, trong khi Chinchilla giả định mỗi token là mới.

Ngân sách (2): C = 38,4 × 10¹² × 0,3 × 86.400 ≈ 9,95 × 10¹⁷. D = 20N cho N ≈ 91 triệu, D ≈ 1,82 tỷ token, 123 lượt qua 14,8 triệu token. Một ngày GPU đủ cho model 91 triệu tham số, nhưng dữ liệu tiếng Việt bạn có thì không đủ: với máy cá nhân, "bức tường dữ liệu" của Bài giảng 1 mục 8 đến trước bức tường compute.

```python
# b5_budget.py — chia ngân sách C giữa N và D: quy tắc D = 20N và công thức đóng (bộ Besiroglu 2024)
import math

E, A, B, al, be = 1.8172, 482.01, 2085.43, 0.3478, 0.3658      # Bài giảng 1, mục 6
G = (al * A / (be * B)) ** (1 / (al + be))
a = be / (al + be)

def chia_20(C):
    N = math.sqrt(C / 120)                  # C = 6·N·20N = 120 N²
    return N, 20 * N

def chia_dong(C):
    N = G * (C / 6) ** a
    return N, C / (6 * N)

ngan_sach = {
    "Lab 6 d384 (C = 6·N_khong_emb·D)": 6 * 10_640_640 * 65_536_000,
    "1 RTX 5060, 24 gio, MFU 30%": 38.4e12 * 0.30 * 86_400,
}
print(f"G = {G:.4f}, a = {a:.4f}")
for ten, C in ngan_sach.items():
    n1, d1 = chia_20(C)
    n2, d2 = chia_dong(C)
    print(f"{ten}: C = {C:.3e}")
    print(f"   D = 20N     : N = {n1/1e6:7.2f}M, D = {d1/1e6:8.1f}M token, {d1/14.8e6:5.1f} luot qua 14,8M token")
    print(f"   cong thuc   : N = {n2/1e6:7.2f}M, D = {d2/1e6:8.1f}M token, D/N = {d2/n2:.1f}")
```

Kết quả (đã chạy):

```bash
G = 0.1196, a = 0.5126
Lab 6 d384 (C = 6·N_khong_emb·D): C = 4.184e+15
   D = 20N     : N =    5.90M, D =    118.1M token,   8.0 luot qua 14,8M token
   cong thuc   : N =    4.86M, D =    143.4M token, D/N = 29.5
1 RTX 5060, 24 gio, MFU 30%: C = 9.953e+17
   D = 20N     : N =   91.07M, D =   1821.5M token, 123.1 luot qua 14,8M token
   cong thuc   : N =   80.34M, D =   2064.9M token, D/N = 25.7
```

Công thức đóng cho D/N khoảng 26–30 ở hai ngân sách nhỏ này, hơi cao hơn 20, vì a = 0,513 > 0,5 nên D/N giảm rất chậm khi C tăng (ở 10²¹ FLOPs Bài giảng 1 tính ra 21,6). Bài giảng 1 ra khoảng 5,6 triệu tham số cho Lab 5 vì dùng C lớn hơn, tính với N tổng; ở đây C tính theo N không tính embedding như Lab 6. Hai cách chia cho N lệch nhau 13–21%, và cả hai đều là ngoại suy xa dưới vùng đo 70 triệu tham số của Chinchilla. Điều chắc chắn hơn là hướng: với dữ liệu lặp nhiều lượt, nên nghiêng về model nhỏ hơn hoặc gom thêm dữ liệu.

### Bài 6 (Vừa) — Tính MFU từ token/giây

Bốn dòng của bảng bench\_all.py (Lab 7) với tốc độ **giả định** (không phải số đo): dòng 1 fp32 32.000 tok/s; dòng 3 bf16 70.000 tok/s; dòng 6 (bf16 + SDPA + compile + fused) 120.000 tok/s; dòng 9 (thêm checkpointing) 95.000 tok/s. (a) Tính MFU mỗi dòng, chọn đúng mẫu số. (b) Dòng 3 nhanh gấp 2,2 lần dòng 1 mà MFU chỉ nhích lên. Vì sao? (c) Tính HFU của dòng 9 (đếm cả FLOP tính lại). (d) Một bạn báo fp32 đạt 250.000 tok/s; một bạn khác chia dòng 6 cho 614 TOPS. Nhận xét.

**Gợi ý.** MFU = (6N + 12LTd) × tok/s / đỉnh, với 6N + 12LTd = 90,4 MFLOP. Train fp32 thì chia 19,2 TFLOPS, train bf16 chia 38,4. Checkpointing chạy thêm forward của các Block: 2 · N\_block + 4LTd mỗi token, với N\_block = 10.639.872 (Bài giảng 2, mục 8).

**Lời giải.**

(a) Dòng 1: 90,4 × 10⁶ × 32.000 = 2,89 TFLOPS, chia 19,2 ra 15,1%. Dòng 3: 6,33 TFLOPS, chia 38,4 ra 16,5%. Dòng 6: 10,85 / 38,4 = 28,2%. Dòng 9: 8,59 / 38,4 = 22,4%.

(b) Mẫu số đổi từ 19,2 sang 38,4. Nhanh gấp 2,19 lần nhưng trần cũng cao gấp 2 lần, nên MFU chỉ tăng 2,19 / 2 ≈ 1,09 lần. MFU đo "dùng được bao nhiêu phần sức của chế độ đang chạy", không đo nhanh hay chậm; muốn biết nhanh hơn bao nhiêu thì so tok/s.

(c) FLOP thật sự chạy mỗi token khi checkpoint là 90,4 + 2 × 10,64 + 4 × 6 × 256 × 384 / 10⁶ = 90,4 + 21,3 + 2,4 = 114,0 MFLOP. HFU = 114,0 × 10⁶ × 95.000 / 38,4 × 10¹² = 28,2%, bằng đúng MFU dòng 6. Nghĩa là GPU bận y như cũ, chỉ là khoảng 21% việc của nó (23,6 trên 114,0 MFLOP) là tính lại, không được MFU cộng điểm.

(d) 250.000 tok/s fp32 cho MFU 117,7%: vượt 100% là không thể, nên phép đo sai. Hai nghi phạm: quên synchronize() nên chỉ đo thời gian xếp lệnh, hoặc TF32/bf16 đang bật ngầm trong khi vẫn chia cho đỉnh fp32. Chia cho 614 ra 1,77%, nhỏ đi 16 lần và vô nghĩa: 614 là FP4 có sparsity 2:4, không phải bf16 dense.

```python
# b6_mfu.py — MFU từ token/giây (các tốc độ dưới đây là GIẢ ĐỊNH để luyện, không phải số đo)
N, L, T, d = 13_884_672, 6, 256, 384
PEAK = {"fp32": 19.2e12, "tf32": 19.2e12, "bf16": 38.4e12}      # ước lượng RTX 5060, dense
f_tok = 6 * N + 12 * L * T * d
n_blk = L * (12 * d * d + 10 * d)
f_ckpt = f_tok + 2 * n_blk + 4 * L * T * d                    # FLOP thật sự chạy khi checkpoint

def mfu(tok_s, peak):
    return f_tok * tok_s / PEAK[peak]

rows = [("1 fp32", 32_000, "fp32"), ("3 bf16", 70_000, "bf16"),
        ("6 bf16+SDPA+compile+fused", 120_000, "bf16"), ("9 + checkpointing", 95_000, "bf16")]
for ten, tok_s, pk in rows:
    print(f"{ten:28s} {tok_s/1e3:5.0f}k tok/s  {f_tok*tok_s/1e12:5.2f} TFLOPS  MFU {mfu(tok_s, pk):6.1%}")
print(f"dong 9: HFU (tinh ca phan tinh lai) = {f_ckpt * 95_000 / PEAK['bf16']:.1%}")
print(f"ban bao fp32 250k tok/s -> MFU {mfu(250_000, 'fp32'):.1%}")
print(f"dong 6 chia nham cho 614 TOPS -> {f_tok * 120_000 / 614e12:.2%}")
print(f"tok/s toi da ly thuyet bf16 (MFU 100%): {PEAK['bf16'] / f_tok:,.0f}")
```

Kết quả (đã chạy):

```bash
1 fp32                          32k tok/s   2.89 TFLOPS  MFU  15.1%
3 bf16                          70k tok/s   6.33 TFLOPS  MFU  16.5%
6 bf16+SDPA+compile+fused      120k tok/s  10.85 TFLOPS  MFU  28.2%
9 + checkpointing               95k tok/s   8.59 TFLOPS  MFU  22.4%
dong 9: HFU (tinh ca phan tinh lai) = 28.2%
ban bao fp32 250k tok/s -> MFU 117.7%
dong 6 chia nham cho 614 TOPS -> 1.77%
tok/s toi da ly thuyet bf16 (MFU 100%): 424,845
```

Dòng cuối là một phép kiểm nhanh có ích: với model Lab 5, RTX 5060 không thể vượt khoảng 425.000 tok/s ở bf16 (hay 212.000 ở fp32). Số nào lớn hơn là đo sai.

### Bài 7 (Vừa) — Bộ nhớ AdamW và activation

Dùng công thức Bài giảng 2 mục 2 (đơn vị GiB = 1024³ byte, có SDPA): phần cố định 16N; activation 34 · B · T · d mỗi lớp; logits 10 · B · T · V. (a) Tính ba phần cho d256 của Lab 6 (L = 6, d = 256, N = 6.897.152) và d384, cùng B = 64, T = 256. Phần nào không đổi giữa hai model, vì sao? (b) Với d384, B lớn nhất (bước 32) là bao nhiêu để ước tính không quá 7,0 GiB? (c) Bật bf16 autocast có giảm 16N không? (d) Model 7 tỷ tham số cần bao nhiêu cho riêng phần cố định?

**Gợi ý.** 16 byte mỗi tham số = 4 (trọng số) + 4 (gradient) + 8 (m và v của AdamW), đều FP32. 8 GB của card là 8 × 10⁹ byte = 7,45 GiB; chừa khoảng 0,45 GiB cho CUDA và bộ cấp phát nên lấy ngưỡng 7,0.

**Lời giải.**

| Phần | d256, B = 64 (GiB) | d384, B = 64 (GiB) | Tỉ lệ với |
| --- | --- | --- | --- |
| 16N (w, grad, AdamW) | 0,103 | 0,207 | N |
| Activation 34BTd · L | 0,797 | 1,195 | B · T · d · L |
| Logits 10BTV | 1,250 | 1,250 | B · T · V |
| Tổng | 2,15 | 2,65 |  |

Logits giống hệt vì chúng phụ thuộc V, không phụ thuộc d. Với model nhỏ và V = 8192, logits là phần lớn nhất, còn phần cố định chỉ chiếm 5–8%.

(b) Mọi phần trừ 16N tỉ lệ với B: mỗi 32 chuỗi thêm (1,195 + 1,250) / 2 = 1,22 GiB. B = 160 cho 6,32 GiB, B = 192 cho 7,54 GiB, nên B lớn nhất là 160. Muốn batch hiệu dụng lớn hơn thì dùng gradient accumulation (Bài 10, Bài 12).

(c) Không. Autocast chỉ tạo bản sao 16 bit tạm lúc tính; trọng số gốc, gradient và trạng thái AdamW vẫn FP32. Cái nó giảm là activation (công thức 34BTd đã giả định 16 bit).

(d) 16 × 7 × 10⁹ = 112 GB, chưa tính activation. Với model lớn, bố cục đảo ngược: phần cố định mới là thứ phải chia ra nhiều GPU.

```python
# b7_mem.py — bộ nhớ khi train: phần cố định 16N và phần tỉ lệ với B (công thức Bài giảng 2, mục 2)
GiB = 1024 ** 3

def bo_nho(N, B, T, d, L, h, V, flash=True):
    co_dinh = 16 * N                                   # w + grad + Adam m, v, đều FP32
    act = L * (34 * B * T * d + (0 if flash else 5 * B * h * T * T))
    logits = 10 * B * T * V
    return co_dinh, act, logits

V, T = 8192, 256
models = {"d256": (6_897_152, 6, 256, 4), "d384": (13_884_672, 6, 384, 6)}
for ten, (N, L, d, h) in models.items():
    c, a, lg = bo_nho(N, 64, T, d, L, h, V)
    print(f"{ten} B=64: co dinh {c/GiB:.3f}  activation {a/GiB:.3f}  logits {lg/GiB:.3f}  "
          f"tong {(c+a+lg)/GiB:.2f} GiB  (co dinh chiem {c/(c+a+lg):.1%})")

N, L, d, h = models["d384"]
for B in (64, 96, 128, 160, 192):
    c, a, lg = bo_nho(N, B, T, d, L, h, V)
    print(f"d384 B={B:3d}: {(c+a+lg)/GiB:5.2f} GiB {'vua' if (c+a+lg)/GiB <= 7.0 else 'KHONG vua'} (nguong 7,0 GiB)")
print(f"8 GB = {8e9/GiB:.2f} GiB")
print(f"model 7 ty tham so: 16N = {16*7e9/1e9:.0f} GB")
```

Kết quả (đã chạy):

```bash
d256 B=64: co dinh 0.103  activation 0.797  logits 1.250  tong 2.15 GiB  (co dinh chiem 4.8%)
d384 B=64: co dinh 0.207  activation 1.195  logits 1.250  tong 2.65 GiB  (co dinh chiem 7.8%)
d384 B= 64:  2.65 GiB vua (nguong 7,0 GiB)
d384 B= 96:  3.87 GiB vua (nguong 7,0 GiB)
d384 B=128:  5.10 GiB vua (nguong 7,0 GiB)
d384 B=160:  6.32 GiB vua (nguong 7,0 GiB)
d384 B=192:  7.54 GiB KHONG vua (nguong 7,0 GiB)
8 GB = 7.45 GiB
model 7 ty tham so: 16N = 112 GB
```

Số 2,65 GiB trùng dòng B = 64 của bench\_utils.py (Lab 7 Bước 1). Đây vẫn là ước tính; số thật là cột vram\_gb mà bench\_all.py đọc từ torch.cuda.max\_memory\_allocated().

### Bài 8 (Vừa) — torch.compile có đáng không?

Số **giả định**: không compile 182,0 ms/bước; có compile 136,5 ms/bước; biên dịch tốn 45 s, trả một lần ở bước đầu. B = 64, T = 256. (a) Sau bao nhiêu bước thì compile bắt đầu có lợi? (b) Với 4000 bước của Lab 5, tiết kiệm bao nhiêu? Với 300 bước thì sao? (c) Một bạn đo bằng trung bình 10 bước đầu, kể cả bước compile. Bạn ấy ghi bao nhiêu tok/s, và kết luận sai thế nào?

**Gợi ý.** Điểm hòa vốn = thời gian biên dịch / thời gian tiết kiệm mỗi bước. Coi bước đầu có compile dài 45 s, 9 bước sau 136,5 ms.

**Lời giải.**

(a) Mỗi bước tiết kiệm 182,0 − 136,5 = 45,5 ms. Hòa vốn sau 45 / 0,0455 ≈ 989 bước.

(b) 4000 bước: không compile 4000 × 0,182 = 728 s; có compile 45 + 4000 × 0,1365 = 591 s. Tiết kiệm 137 s, khoảng 19%. 300 bước: 54,6 s so với 86,0 s, compile chậm hơn. Đây là lý do Bài giảng 2 mục 5 nói "train ngắn vài trăm bước thì compile có thể không đáng công".

(c) Trung bình = (45 + 9 × 0,1365) / 10 ≈ 4,62 s/bước, tức 16.384 / 4,62 ≈ 3.500 tok/s, trong khi tốc độ ổn định là 16.384 / 0,1365 ≈ 120.000 tok/s. Số ghi được thấp hơn tốc độ thật khoảng 34 lần; đem so với 90.000 tok/s khi không compile, bạn ấy sẽ kết luận "compile chậm gấp khoảng 25 lần", ngược hẳn sự thật. Cách đúng là bỏ các bước warmup rồi mới bấm giờ, lấy trung vị như bench.py, và ghi riêng thời gian bước đầu như cột buoc\_dau\_s của bench\_all.py.

### Bài 9 (Vừa) — Đọc đường loss và chọn hành động

Bốn đoạn train\_log.csv của bốn lần chạy Lab 6 khác nhau (V = 8192, 4000 bước, log mỗi 100 bước). Với mỗi dấu hiệu, nói chuyện gì đang xảy ra và việc đầu tiên cần làm.

1. train\_loss và val\_loss đều đứng ở 9,0 từ bước 0 đến bước 500.
2. Tới bước 2500 cả hai cùng giảm. Sau đó train\_loss tiếp tục giảm, còn val\_loss đi ngang rồi tăng dần, khoảng cách val − train nới từ 0,05 lên 0,3.
3. Loss giảm đều tới 4,6 ở bước 800, bước 900 nhảy lên 7,5, bước 1000 train.py dừng với dòng "loss la NaN/inf".
4. Ở bước 4000 val\_loss vẫn giảm khoảng 0,03 mỗi 100 bước, chưa phẳng, và gần bằng train\_loss.

**Gợi ý.** Mốc đầu tiên là ln V = ln 8192 = 9,01 ("đoán mù"). Nhìn riêng hai thứ: khoảng cách val − train (học thuộc hay không) và độ dốc cuối đường (đã hội tụ chưa).

**Lời giải.**

| Dấu hiệu | Chẩn đoán | Việc đầu tiên |
| --- | --- | --- |
| 1. Đứng ở 9,0 ≈ ln V | Model không được cập nhật: lr thực tế bằng 0, quên optimizer.step(), zero\_grad() nằm giữa backward() và step(), hoặc y không phải x dịch một token | In lr và norm do clip\_grad\_norm\_ trả về; so dòng lệnh với bản --dry; kiểm get\_batch |
| 2. Val tăng khi train còn giảm | Học thuộc: dữ liệu lặp khoảng 4,4 lượt (Bài 2) | Dùng best\_val và ckpt.pt (đã lưu ở bước val tốt nhất); ghi vào README; muốn tốt hơn thì thêm dữ liệu |
| 3. Nhảy vọt rồi NaN | Bước cập nhật quá lớn: lr cao so với cỡ này, quên clip, hoặc fp16 không có GradScaler | Giữ bf16 và clip 1,0; hạ lr (ví dụ 6e-4) chỉ cho cỡ đó và ghi rõ trong README |
| 4. Còn dốc ở cuối, val ≈ train | Chưa hội tụ, còn "đói" token, chưa học thuộc | Không phải lỗi. Nếu cần loss thấp hơn thì tăng max\_iters (lịch cosine kéo dài theo); khi fit, nhớ điểm này cho loss cao hơn điểm hội tụ (Bài 11) |

Trường hợp 3 là lúc cần nhớ Lab 6 dùng chung lr = 1e-3 cho cả bốn cỡ. Nếu phải hạ lr cho một cỡ, so sánh không còn "chỉ khác cỡ", nên phải ghi lại thay vì lặng lẽ sửa. Trường hợp 4 ở model lớn nhất là bình thường khi D cố định: model lớn cần nhiều token hơn mới phẳng.

### Bài 10 (Vừa) — Gradient accumulation bằng batch lớn, kiểm tới tận bước AdamW

Model phân loại softmax nhỏ (logits = X @ W, cross-entropy trung bình), 8 mẫu, 4 lớp. (a) Chứng minh bằng numpy: 4 micro-batch × 2 mẫu, mỗi lần chia loss cho 4, cho đúng gradient của batch 8. (b) Nếu hai micro-batch có 3 và 5 mẫu, chia cho K = 2 còn đúng không? Sửa thế nào? (c) Chạy 200 bước AdamW có clip 1,0 cho ba cách: batch 8, tích luỹ đúng, quên chia. Loss cuối và trọng số khác nhau thế nào? Vì sao lỗi quên chia khó phát hiện?

**Gợi ý.** Gradient của loss trung bình trên 8 mẫu bằng trung bình cộng gradient của bốn nhóm cùng cỡ. Khi các nhóm khác cỡ, mỗi nhóm phải được cân theo số mẫu của nó. AdamW chia cho √v, nên nhân gradient với một hằng số gần như không đổi bước cập nhật; clip thì có.

**Lời giải.**

```python
# b10_accum.py — tích luỹ gradient = batch lớn, kiểm tới tận bước AdamW (numpy, không cần torch)
import numpy as np

rng = np.random.default_rng(0)
n, dim, V = 8, 5, 4                                  # 8 mẫu, 5 đặc trưng, 4 lớp (như "4 token")
X = rng.standard_normal((n, dim))
y = rng.integers(0, V, n)

def loss_grad(W, Xb, yb):
    """Cross-entropy trung bình trên batch và gradient theo W (logits = Xb @ W)."""
    z = Xb @ W
    z = z - z.max(axis=1, keepdims=True)
    p = np.exp(z) / np.exp(z).sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(len(yb)), yb]).mean()
    p[np.arange(len(yb)), yb] -= 1
    return loss, Xb.T @ p / len(yb)

def grad_accum(W, chia=True, sizes=(2, 2, 2, 2), theo_mau=False):
    g, start, K = np.zeros_like(W), 0, len(sizes)
    for s in sizes:
        _, gk = loss_grad(W, X[start:start + s], y[start:start + s])
        if theo_mau:
            g += gk * s / n                          # trọng số theo số mẫu của micro-batch
        else:
            g += gk / K if chia else gk              # (loss / accum).backward() hoặc quên chia
        start += s
    return g

def clip(g, max_norm=1.0):                           # như clip_grad_norm_
    norm = np.linalg.norm(g)
    return g * min(1.0, max_norm / (norm + 1e-6)), norm

def adamw(W, g, st, lr=1e-2, b1=0.9, b2=0.95, eps=1e-8, wd=0.1):
    st["t"] += 1
    st["m"] = b1 * st["m"] + (1 - b1) * g
    st["v"] = b2 * st["v"] + (1 - b2) * g * g
    mh, vh = st["m"] / (1 - b1 ** st["t"]), st["v"] / (1 - b2 ** st["t"])
    return W * (1 - lr * wd) - lr * mh / (np.sqrt(vh) + eps)

W0 = rng.standard_normal((dim, V)) * 0.1
_, g_big = loss_grad(W0, X, y)
print("(a) 4x2 chia 4 == batch 8 :", np.allclose(grad_accum(W0), g_big))
print("    quen chia: ti le =", np.round(grad_accum(W0, chia=False) / g_big, 3).ravel()[:4])
print("(b) micro 3+5, chia K=2   :", np.allclose(grad_accum(W0, sizes=(3, 5)), g_big))
print("    micro 3+5, nhan s/n   :", np.allclose(grad_accum(W0, sizes=(3, 5), theo_mau=True), g_big))

# (c) chạy 200 bước: batch lớn / tích luỹ đúng / quên chia
ket_qua = {}
for ten, f in [("batch 8", lambda W: loss_grad(W, X, y)[1]),
               ("4x2 chia 4", lambda W: grad_accum(W)),
               ("4x2 quen chia", lambda W: grad_accum(W, chia=False))]:
    W, st, so_lan_cat, norms = W0.copy(), {"t": 0, "m": 0 * W0, "v": 0 * W0}, 0, []
    for _ in range(200):
        g, norm = clip(f(W))
        so_lan_cat += norm > 1.0
        norms.append(norm)
        W = adamw(W, g, st)
    ket_qua[ten] = W
    print(f"(c) {ten:14s}: loss cuoi {loss_grad(W, X, y)[0]:.4f}, norm buoc 0 {norms[0]:.3f}, "
          f"bi cat {so_lan_cat}/200 buoc")
print("    chenh lech W (chia 4 vs batch 8)  :", f"{np.abs(ket_qua['4x2 chia 4'] - ket_qua['batch 8']).max():.1e}")
print("    chenh lech W (quen chia vs batch 8):", f"{np.abs(ket_qua['4x2 quen chia'] - ket_qua['batch 8']).max():.1e}")
```

Kết quả (đã chạy, numpy 2.x):

```bash
(a) 4x2 chia 4 == batch 8 : True
    quen chia: ti le = [4. 4. 4. 4.]
(b) micro 3+5, chia K=2   : False
    micro 3+5, nhan s/n   : True
(c) batch 8       : loss cuoi 0.8376, norm buoc 0 0.481, bi cat 0/200 buoc
(c) 4x2 chia 4    : loss cuoi 0.8376, norm buoc 0 0.481, bi cat 0/200 buoc
(c) 4x2 quen chia : loss cuoi 0.8348, norm buoc 0 1.922, bi cat 28/200 buoc
    chenh lech W (chia 4 vs batch 8)  : 7.8e-16
    chenh lech W (quen chia vs batch 8): 7.2e-02
```

(a) Tích luỹ đúng cho cùng gradient, và sau 200 bước AdamW trọng số chỉ lệch 7,8 × 10⁻¹⁶, tức sai số làm tròn. Quên chia làm gradient lớn gấp đúng 4 = K.

(b) Với 3 + 5 mẫu, chia cho 2 cho mỗi mẫu của nhóm 3 trọng số 1/6 và mỗi mẫu của nhóm 5 trọng số 1/10, thay vì 1/8 cho tất cả. Sửa bằng cách cân mỗi nhóm theo s / n (hay cộng loss dạng tổng rồi chia cho tổng số mẫu). Trong Lab 7 mọi micro-batch đều 64 × 256 token nên chia K là đúng; khi micro-batch có số token được tính loss khác nhau (ví dụ SFT chỉ tính loss trên phần trả lời, Bài giảng 1 mục 1), chi tiết này thành quan trọng.

(c) Quên chia vẫn train tốt, loss cuối 0,8348 so với 0,8376, nên nhìn đường loss không thấy lỗi. Lý do: AdamW chia m cho √v, nhân g với 4 thì m tăng 4 lần và √v cũng tăng 4 lần. Khác biệt 7,2 × 10⁻² trong trọng số đến từ clip: norm in ra là 1,922 thay vì 0,481, và 28 trên 200 bước bị cắt trong khi bản đúng không bị cắt lần nào. Đổi K từ 4 sang 8 sẽ đổi hành vi clip, và với SGD thuần thì lr hiệu dụng nhân K. Dấu hiệu để bắt lỗi này là norm, không phải loss.

### Bài 11 (Khó) — Fit luật lũy thừa từ 4 điểm và ngoại suy

Dùng bốn điểm (N không tính embedding, val cuối) của fit\_scaling.py --fake: (791.808; 4,2228), (1.777.536; 4,0542), (4.734.464; 3,8783), (10.640.640; 3,7250). Đây là dữ liệu giả, sinh từ hàm L(N, D) của Kaplan 2020 (α\_N = 0,076, α\_D = 0,095, N\_c = 8,8 × 10¹³, D\_c = 5,4 × 10¹³) ở D = 65.536.000 cộng nhiễu 0,5%, nên ta biết "đáp án thật". (a) Tính tay α từ hai điểm đầu và cuối. (b) Fit cả 4 điểm bằng polyfit. (c) Dùng fit để đoán loss ở N = 21.281.280, 10⁸ và 10⁹, so với hàm sinh dữ liệu. (d) Nếu lấy điểm ở bước 1000 (mới thấy 1/4 số token) thay cho điểm cuối, α fit được thay đổi thế nào?

**Gợi ý.** α = −(ln L₂ − ln L₁) / (ln N₂ − ln N₁). Khi N → ∞ mà D cố định, hàm Kaplan tiến tới sàn (D\_c / D)^α\_D; hàm lũy thừa thuần thì không có sàn.

**Lời giải.**

(a) ln 3,7250 − ln 4,2228 = 1,3151 − 1,4405 = −0,1254. ln 10.640.640 − ln 791.808 = 16,180 − 13,582 = 2,598. α ≈ 0,1254 / 2,598 ≈ 0,0483, a = 3,7250 × 10.640.640^0,0483 ≈ 8,14.

(b) polyfit trên cả 4 điểm: α = 0,0479, a = 8,089, khớp dòng Lab 6 Bước 4 in ra.

(c) Xem bảng kết quả bên dưới. Ở N gấp đôi, fit đoán 3,605 còn hàm thật là 3,723: sai 0,12 ngay khi mới ngoại suy một lần gấp đôi. Ở 10⁹, fit đoán 3,00, hàm thật 3,65, dưới cả sàn 3,648 mà D cố định cho phép. Hai lý do: hàm thật cong về sàn khi model "đói" token, và nhiễu 0,5% trên 4 điểm đã đẩy α từ 0,041 (fit trên hàm không nhiễu, dòng (d) bước 4000) lên 0,048, tức 17%.

(d) Điểm ở bước 1000 cho α = 0,018, chưa bằng một nửa. Khi mọi model mới thấy 16,4 triệu token, phần D\_c / D lấn át, model lớn chưa kịp thể hiện lợi thế. Fit trên điểm chưa hội tụ sẽ đánh giá thấp lợi ích của model lớn, cùng kiểu lỗi lịch lr của Kaplan.

```python
# b11_fit.py — fit L = a·N^(-alpha) từ 4 điểm, ngoại suy, và bẫy "điểm chưa hội tụ"
import math
import numpy as np

N = np.array([791_808, 1_777_536, 4_734_464, 10_640_640])   # N không tính embedding, Lab 6
L = np.array([4.2228, 4.0542, 3.8783, 3.7250])              # fit_scaling.py --fake (DỮ LIỆU GIẢ)

# (a) tính tay độ dốc từ hai điểm đầu và cuối
alpha_tay = -(math.log(L[-1]) - math.log(L[0])) / (math.log(N[-1]) - math.log(N[0]))
a_tay = L[-1] * N[-1] ** alpha_tay
print(f"(a) hai diem mut: alpha = {alpha_tay:.4f}, a = {a_tay:.3f}")

# (b) polyfit trên cả 4 điểm
k, c = np.polyfit(np.log(N), np.log(L), 1)
alpha, a = -k, math.exp(c)
print(f"(b) polyfit     : alpha = {alpha:.4f}, a = {a:.3f}")

# (c) ngoại suy, so với hàm Kaplan L(N, D) đã dùng để sinh dữ liệu giả (biết "đáp án thật")
aN, aD, Nc, Dc = 0.076, 0.095, 8.8e13, 5.4e13
def kaplan(N_, D_):
    return ((Nc / N_) ** (aN / aD) + Dc / D_) ** aD
D = 65_536_000
for Nx in (2 * N[-1], 1e8, 1e9):
    print(f"(c) N = {Nx:>13,.0f}: fit {a * Nx ** -alpha:.4f} | ham sinh du lieu {kaplan(Nx, D):.4f}")
print(f"    san khi N -> vo cung (D co dinh): {(Dc / D) ** aD:.4f}")

# (d) bẫy: fit trên điểm giữa chừng (bước 1000 = 16.384.000 token) thay vì điểm cuối
for buoc in (1000, 4000):
    Lb = kaplan(N, buoc * 64 * 256)
    kb, _ = np.polyfit(np.log(N), np.log(Lb), 1)
    print(f"(d) dung diem buoc {buoc}: alpha = {-kb:.4f}")
```

Kết quả (đã chạy, numpy 2.x):

```bash
(a) hai diem mut: alpha = 0.0483, a = 8.135
(b) polyfit     : alpha = 0.0479, a = 8.089
(c) N =    21,281,280: fit 3.6047 | ham sinh du lieu 3.7225
(c) N =   100,000,000: fit 3.3471 | ham sinh du lieu 3.6709
(c) N = 1,000,000,000: fit 2.9976 | ham sinh du lieu 3.6514
    san khi N -> vo cung (D co dinh): 3.6476
(d) dung diem buoc 1000: alpha = 0.0183
(d) dung diem buoc 4000: alpha = 0.0408
```

Phần (d) dùng hàm không nhiễu và coi mỗi điểm như model đã train đúng tới số token đó. Điểm giữa chừng của một lần chạy 4000 bước còn tệ hơn, vì lúc đó lr chưa hạ (Bài 1). Bài học cho README Lab 6: ghi α kèm "4 điểm, trải 13,4 lần, D cố định", và không ngoại suy quá một, hai lần gấp đôi N.

### Bài 12 (Khó) — Batch hiệu dụng 256 trên 8 GB: tích luỹ hay checkpoint?

Bạn muốn mỗi bước optimizer xử lý 256 chuỗi (65.536 token) với model Lab 5. Dùng hàm uoc\_bo\_nho\_gib của bench\_utils.py (Lab 7 Bước 1) và FLOP mỗi token của Bài giảng 2 mục 8. (a) Ước tính bộ nhớ cho năm cách: 256 × 1, 256 × 1 có checkpoint, 128 × 2, 128 × 2 có checkpoint, 64 × 4. (b) Cách nào tốn thêm FLOP, bao nhiêu? (c) Chọn cách nên thử trước và giải thích. (d) Vì sao checkpoint chỉ đưa 256 × 1 từ 9,99 về 6,57 GiB chứ không thấp hơn?

**Gợi ý.** Accumulation không thêm FLOP nhưng micro-batch nhỏ làm GPU chạy kém hiệu quả hơn một chút; checkpoint thêm khoảng 26% FLOP. Logits nằm ngoài các Block.

**Lời giải.**

```python
# b12_chon.py — batch hiệu dụng 256 trên 8 GB: tích luỹ hay checkpoint? (công thức bench_utils.py của Lab 7)
GiB = 1024 ** 3
N, L, T, d, h, V = 13_884_672, 6, 256, 384, 6, 8192

def uoc_bo_nho_gib(B, flash=True, ckpt=False):       # chép từ bench_utils.py
    per_layer = 34 * B * T * d + (0 if flash else 5 * B * h * T * T)
    acts = (L * 4 * B * T * d + per_layer) if ckpt else L * per_layer
    return (16 * N + acts + 10 * B * T * V) / GiB

f_tok = 6 * N + 12 * L * T * d
f_ckpt = f_tok + 2 * L * (12 * d * d + 10 * d) + 4 * L * T * d
print(f"8 GB = {8e9 / GiB:.2f} GiB; FLOP/token: {f_tok/1e6:.1f}M, checkpoint {f_ckpt/1e6:.1f}M (+{f_ckpt/f_tok-1:.0%})")
for micro, ck in [(256, False), (256, True), (128, False), (128, True), (64, False)]:
    K = 256 // micro
    m = uoc_bo_nho_gib(micro, ckpt=ck)
    logits = 10 * micro * T * V / GiB
    print(f"{micro:3d}x{K} ckpt={ck!s:5s}: {m:5.2f} GiB (logits {logits:.2f})  "
          f"{'vua' if m < 7.0 else 'OOM?'}  FLOP x{(f_ckpt if ck else f_tok)/f_tok:.2f}")
```

Kết quả (đã chạy):

```bash
8 GB = 7.45 GiB; FLOP/token: 90.4M, checkpoint 114.0M (+26%)
256x1 ckpt=False:  9.99 GiB (logits 5.00)  OOM?  FLOP x1.00
256x1 ckpt=True :  6.57 GiB (logits 5.00)  vua  FLOP x1.26
128x2 ckpt=False:  5.10 GiB (logits 2.50)  vua  FLOP x1.00
128x2 ckpt=True :  3.39 GiB (logits 2.50)  vua  FLOP x1.26
 64x4 ckpt=False:  2.65 GiB (logits 1.25)  vua  FLOP x1.00
```

(a)–(b) Chỉ 256 × 1 không checkpoint là vượt 7,45 GiB. Hai cách có checkpoint tốn thêm 26% FLOP (114,0 so với 90,4 MFLOP mỗi token); ba cách còn lại không tốn thêm.

(c) Thử 128 × 2 trước: vừa máy với 5,10 GiB, không thêm FLOP, và micro-batch 128 lớn hơn 64 nên GPU ít bị "đói" việc hơn. Sau đó đo 64 × 4 (dòng 8 của Lab 7) để biết micro-batch nhỏ chậm đi bao nhiêu trên máy bạn; chênh lệch này không tính được bằng công thức. Checkpoint chỉ đáng khi mọi cách không checkpoint đều không vừa, ví dụ khi tăng T lên 1024.

(d) Logits 10 × 256 × 256 × 8192 byte = 5,00 GiB nằm sau ln\_f, ngoài các Block, nên checkpoint không chạm tới. Checkpoint chỉ cắt phần activation 6 × 34BTd. Lưu ý bench\_utils.py giả định đầu vào mỗi Block lưu ở fp32 (4BTd byte), còn Bài giảng 2 mục 8 tính ở 16 bit (2BTd); hai cách lệch 6 × 2 × 256 × 256 × 384 byte ≈ 0,28 GiB với B = 256, số thật nằm ở cột vram\_gb của bench\_all.py.

### Bài 13 (Khó) — Đọc và kiểm bảng bench của Lab 7

Một bạn nộp bảng bench.csv dưới đây (sáu cột đầu trong các cột bench\_all.py ghi). Đây là **bảng giả định để luyện đọc**, không phải số đo trên RTX 5060, và có cài sẵn hai chỗ sai. (a) Kiểm từng dòng bằng phép thử tok\_s × ms\_buoc / 1000 = số token mỗi bước. Dòng nào sai, sai kiểu gì? (b) Tính MFU từng dòng. Dòng nào không thể đúng, nguyên nhân hay gặp nhất là gì? (c) Từ dòng 1 tới dòng 6 nhanh lên bao nhiêu lần, kỹ thuật nào đóng góp nhiều nhất? (d) Checkpointing (dòng 9 so với 8) chậm đi bao nhiêu, so với dự đoán +26% FLOP? (e) Dòng 8 so với bốn lần dòng 6 thì sao?

```csv
cau_hinh,batch,ms_buoc,tok_s,vram_gb,peak
1 fp32 (baseline),64x1,512.0,32000,4.10,fp32
2 + TF32,64x1,75.0,218453,4.10,tf32
3 + bf16 autocast,64x1,234.1,69987,3.30,bf16
4 + SDPA (use_flash),64x1,182.0,90022,2.60,bf16
5 + torch.compile,64x1,136.5,120029,2.40,bf16
6 + fused AdamW,64x1,133.0,123188,2.40,bf16
7 thu B=256 mot lan,256x1,,,,bf16
8 grad accum 64x4,64x4,540.0,30341,2.40,bf16
9 + checkpointing 64x4,64x4,690.0,94980,1.40,bf16
10 checkpointing B=256,256x1,650.0,100825,6.10,bf16
```

**Gợi ý.** Token mỗi bước = micro × accum × 256: 16.384 cho 64x1, 65.536 cho 64x4 và 256x1. MFU dòng fp32 và tf32 chia 19,2 TFLOPS, dòng bf16 chia 38,4. Khi so tốc độ giữa các dòng, dùng ms\_buoc cùng số token, hoặc tok/s đã tính lại; đừng dùng dòng đã biết là sai.

**Lời giải.**

```python
# b13_bang.py — kiểm một bảng bench.csv (BẢNG GIẢ ĐỊNH để luyện đọc, không phải số đo trên RTX 5060)
import csv, io

BANG = """cau_hinh,batch,ms_buoc,tok_s,vram_gb,peak
1 fp32 (baseline),64x1,512.0,32000,4.10,fp32
2 + TF32,64x1,75.0,218453,4.10,tf32
3 + bf16 autocast,64x1,234.1,69987,3.30,bf16
4 + SDPA (use_flash),64x1,182.0,90022,2.60,bf16
5 + torch.compile,64x1,136.5,120029,2.40,bf16
6 + fused AdamW,64x1,133.0,123188,2.40,bf16
7 thu B=256 mot lan,256x1,,,,bf16
8 grad accum 64x4,64x4,540.0,30341,2.40,bf16
9 + checkpointing 64x4,64x4,690.0,94980,1.40,bf16
10 checkpointing B=256,256x1,650.0,100825,6.10,bf16
"""
PEAK = {"fp32": 19.2e12, "tf32": 19.2e12, "bf16": 38.4e12}
F_TOK = 6 * 13_884_672 + 12 * 6 * 256 * 384            # 90,4 MFLOP mỗi token
T = 256

rows = list(csv.DictReader(io.StringIO(BANG)))
for r in rows:
    if not r["ms_buoc"]:
        print(f"{r['cau_hinh']:24s} khong co so (OOM)")
        continue
    micro, accum = map(int, r["batch"].split("x"))
    tok_buoc = micro * accum * T                       # token mỗi bước optimizer
    tok_s_dung = tok_buoc / (float(r["ms_buoc"]) / 1000)
    lech = float(r["tok_s"]) / tok_s_dung
    mfu = F_TOK * tok_s_dung / PEAK[r["peak"]]
    canh_bao = []
    if abs(lech - 1) > 0.01:
        canh_bao.append(f"tok_s ghi = {lech:.2f} x tok_s dung")
    if mfu > 0.7:
        canh_bao.append("MFU qua cao")
    print(f"{r['cau_hinh']:24s} {tok_buoc:6d} tok/buoc  tok_s dung {tok_s_dung:8.0f}  "
          f"MFU {mfu:6.1%}  {'; '.join(canh_bao)}")

ms = {r["cau_hinh"][:2].strip(): float(r["ms_buoc"]) for r in rows if r["ms_buoc"]}
print(f"tang toc 1 -> 6: {ms['1'] / ms['6']:.2f} lan")
for a, b in [("1", "3"), ("3", "4"), ("4", "5"), ("5", "6")]:
    print(f"  dong {a} -> {b}: {ms[a] / ms[b]:.2f} lan")
print(f"checkpoint (9 so voi 8): cham hon {ms['9'] / ms['8'] - 1:.0%}; ly thuyet FLOP +26%")
print(f"accum 64x4 so voi 4 buoc dong 6: {ms['8'] / (4 * ms['6']):.3f}")
```

Kết quả (đã chạy):

```bash
1 fp32 (baseline)         16384 tok/buoc  tok_s dung    32000  MFU  15.1%  
2 + TF32                  16384 tok/buoc  tok_s dung   218453  MFU 102.8%  MFU qua cao
3 + bf16 autocast         16384 tok/buoc  tok_s dung    69987  MFU  16.5%  
4 + SDPA (use_flash)      16384 tok/buoc  tok_s dung    90022  MFU  21.2%  
5 + torch.compile         16384 tok/buoc  tok_s dung   120029  MFU  28.3%  
6 + fused AdamW           16384 tok/buoc  tok_s dung   123188  MFU  29.0%  
7 thu B=256 mot lan      khong co so (OOM)
8 grad accum 64x4         65536 tok/buoc  tok_s dung   121363  MFU  28.6%  tok_s ghi = 0.25 x tok_s dung
9 + checkpointing 64x4    65536 tok/buoc  tok_s dung    94980  MFU  22.4%  
10 checkpointing B=256    65536 tok/buoc  tok_s dung   100825  MFU  23.7%  
tang toc 1 -> 6: 3.85 lan
  dong 1 -> 3: 2.19 lan
  dong 3 -> 4: 1.29 lan
  dong 4 -> 5: 1.33 lan
  dong 5 -> 6: 1.03 lan
checkpoint (9 so voi 8): cham hon 28%; ly thuyet FLOP +26%
accum 64x4 so voi 4 buoc dong 6: 1.015
```

(a) Dòng 8 ghi 30.341 tok/s, đúng bằng 1/4 số đúng 121.363: người viết đã tính tok\_s = micro × T / dt, quên nhân accum. bench\_all.py tính đúng là c\["micro"\] \* c\["accum"\] \* T / dt.

(b) Dòng 2 có MFU 102,8%, không thể xảy ra. 75 ms mỗi bước fp32 nhanh hơn cả dòng 6 bf16 đã bật mọi thứ. Nghi phạm số một là bấm giờ thiếu synchronize(), nên đồng hồ dừng khi GPU còn đang chạy. Theo bảng hướng thay đổi ở Lab 7 Bước 3, dòng 2 lẽ ra chỉ nhanh hơn dòng 1 một chút, vì đỉnh TF32 dense bằng FP32 trên GeForce. Các dòng khác đều dưới 30%, hợp lý với model 13,9 triệu tham số.

(c) 512,0 / 133,0 = 3,85 lần. Bỏ dòng 2 và so 1 → 3 trực tiếp: bf16 cho 2,19 lần, lớn nhất; SDPA 1,29; compile 1,33; fused AdamW chỉ 1,03, đúng dự đoán "tăng nhỏ" vì bước optimizer chỉ là phần nhỏ của một bước. Dòng 3 nhanh gấp 2,19 lần nhưng MFU chỉ từ 15,1% lên 16,5%, vì mẫu số gấp đôi (Bài 6).

(d) 690 / 540 = 1,28, chậm hơn 28%, sát mức +26% FLOP: ở bảng này, thời gian tăng gần đúng theo số FLOP phải tính lại. VRAM đổi lại giảm từ 2,40 xuống 1,40 GB.

(e) 540 / (4 × 133) = 1,015: tích luỹ 4 micro-batch chỉ tốn hơn bốn bước riêng lẻ 1,5%, vì cùng micro-batch 64 và chỉ bớt ba lần gọi optimizer. Nó không làm nhanh hơn; nó cho batch 256 mà VRAM vẫn như batch 64. Hai lỗi trong bảng này đều bắt được bằng hai phép thử trong mục Tự kiểm tra của Lab 7 Bước 3, nên chạy chúng trước khi dán bảng vào README.

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| ms/bước nhỏ bất thường, MFU trên 70% hoặc vượt 100% | Bấm giờ mà không torch.cuda.synchronize(): chỉ đo thời gian xếp lệnh vào hàng đợi | Gọi sync() trước khi đọc đồng hồ, như bench.py; kiểm tok/s không vượt 38,4 × 10¹² / 90,4 × 10⁶ ≈ 425.000 (Bài 6, Bài 13) |
| Bật --compile thì tok/s tụt hàng chục lần | Tính cả bước đầu (biên dịch mất vài chục giây) vào trung bình | Bỏ các bước warmup, lấy trung vị, ghi riêng buoc\_dau\_s; train ngắn hơn điểm hòa vốn thì tắt compile (Bài 8) |
| Bật --accum 4 thì norm in ra lớn gấp khoảng 4 và clip cắt gần như mọi bước, nhưng loss vẫn giảm | Quên chia loss cho accum; AdamW che mất lỗi vì chia cho √v | Viết (loss / accum).backward(); so norm của 64x4 với 64x1 (Bài 10) |
| Dòng grad accum có tok/s thấp đúng K lần so với dự kiến | Tính token mỗi bước bằng micro × T, quên nhân accum | tok\_s = micro × accum × T / dt; kiểm tok\_s × ms\_buoc / 1000 = 65.536 cho 64x4 (Bài 13) |
| MFU chỉ khoảng 1–2% | Chia cho 614 "AI TOPS", tức FP4 có sparsity 2:4 | Train bf16 thì chia 38,4 TFLOPS dense (ước lượng), fp32/tf32 chia 19,2 (Bài 6) |
| MFU tự tính từ tok/s thấp hơn cột mfu của bench\_all.py khoảng 29% | Dùng 6 · N\_không\_emb cho MFU, hoặc dùng 90,4 MFLOP cho trục C của đồ thị scaling | MFU và ước giờ dùng 6N + 12LTd với N tổng; trục C của Lab 6 dùng 6 · N\_không\_emb · D (Bài 3) |
| CUDA out of memory ở B = 256 dù trạng thái model chỉ 0,2 GiB; bật checkpoint vẫn sát giới hạn | Logits 10 · B · T · V = 5,0 GiB với V = 8192, nằm ngoài các Block nên checkpoint không cắt được | Gradient accumulation 128x2 hoặc 64x4; chỉ checkpoint khi activation trong Block mới là phần lớn (Bài 7, Bài 12) |
| --dtype fp16 cho loss inf hoặc NaN, hoặc một số tham số không học | fp16 chỉ có 5 bit mũ: tràn ở 65.504, gradient dưới 6 × 10⁻⁸ thành 0; thiếu GradScaler hoặc clip trước unscale\_ | Dùng bf16 trên RTX 5060; nếu buộc dùng fp16 thì scaler.scale(loss).backward(), scaler.unscale\_(opt) rồi mới clip\_grad\_norm\_ |
| Đường loss theo N trên log-log cong, α lớn hơn hẳn khi fit | Đếm N tổng, có embedding chiếm 58% model nhỏ nhất | Dùng N không tính embedding (các Block cộng ln\_f), như Kaplan và scale\_configs.py (Bài 4) |
| α fit được nhỏ bất thường, đổi nhiều khi thêm hoặc bớt một điểm | Fit trên điểm chưa hội tụ (giữa lần chạy, lr chưa hạ), hoặc 4 điểm có nhiễu vài phần nghìn | Dùng val cuối của từng lần chạy đủ 4000 bước; ghi số điểm và khoảng N cạnh α trong README (Bài 11) |
| Ngoại suy cho model lớn ra loss thấp hơn cả mức có thể | Hàm lũy thừa thuần không có sàn, trong khi loss có sàn E và D cố định còn tạo thêm sàn | Không ngoại suy quá một, hai lần gấp đôi N; nếu cần thì fit L − E (Bài giảng 1 mục 9) hoặc dạng L(N, D) (Bài 11) |
| Một lần chạy ngắn cho loss cao hơn hẳn dự kiến | max\_iters của lịch dài hơn số bước thật chạy, lúc dừng lr còn cao (ví dụ 7,75e-4 thay vì 1e-4) | Đặt max\_iters đúng bằng số bước sẽ chạy; kiểm cột lr ở dòng cuối train\_log.csv phải bằng min\_lr (Bài 1) |

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm, đi theo thứ tự hai bài giảng. Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu này không lặp bài tính toán ở mục Bài tập; con số nào xuất hiện đều lấy từ bài giảng và lab. Nếu không nói khác, model là GPT Lab 5: N = 13.884.672, T = 256, L = 6, d = 384, V = 8192; đỉnh bf16 dense của RTX 5060 là 38,4 TFLOPS (ước lượng).

### Câu 1. Hỏi "Thủ đô của Pháp là gì?" với GPT của Lab 5 và với một model có đuôi -Instruct. Vì sao hai câu trả lời khác nhau, và vì sao base model không phải là "model kém"?

**Đáp án mẫu.** Base model chỉ được train đoán token tiếp theo trên văn bản web, nơi câu hỏi thường đứng thành danh sách (đề thi, FAQ), nên nó viết tiếp thêm câu hỏi khác. Model -Instruct đã qua SFT, học định dạng hỏi → đáp với loss chỉ tính trên phần trả lời, rồi qua RLHF để ra câu được người chấm ưa hơn. Gần như toàn bộ FLOPs và kiến thức nằm ở pretraining; hai bước sau chủ yếu dạy cách dùng kiến thức đó. InstructGPT 1,3 tỷ tham số được ưa hơn GPT-3 175 tỷ cho thấy định dạng quan trọng với việc trò chuyện, không phải base model biết ít. Hệ quả thực tế: dùng chat template với base model, hoặc bỏ template với model chat, đều cho kết quả lộn xộn.

### Câu 2. Vì sao việc loss đi theo luật lũy thừa lại quan trọng với một lab sắp chi hàng triệu đô cho một lần train? Khi dùng nó để ngoại suy, phải cẩn thận điều gì?

**Đáp án mẫu.** Luật lũy thừa là một đường thẳng trên log-log: mỗi lần nhân N (hoặc D, C) lên 10 thì loss nhân với cùng một hệ số, dù đang ở 10 triệu hay 1 tỷ tham số. Nhờ vậy lab train vài model nhỏ rẻ tiền, fit độ dốc, là đoán được loss của model lớn và chọn cỡ model trước khi tiêu tiền. Luật này cũng cho biết lợi ích đều nhưng đắt: với số mũ 0,076 của Kaplan, muốn loss giảm một nửa chỉ bằng N thì N phải tăng khoảng 9000 lần. Cẩn thận thứ nhất: loss có sàn E, nên đường thật cong dần; fit thẳng khi có sàn cho số mũ sai và có thể dự đoán loss thấp hơn cả sàn (mục 9). Cẩn thận thứ hai: số mũ chỉ đúng trong vùng đã đo và với đúng dữ liệu, tokenizer đó, nên ngoại suy càng nhiều bậc càng kém tin.

### Câu 3. Kaplan 2020 và Chinchilla 2022 khác nhau ở kết luận nào về cách chia compute? Lịch learning rate giải thích khác biệt đó ra sao?

**Đáp án mẫu.** Kaplan kết luận nên đổ phần lớn compute thêm vào cỡ model (N\_opt ∝ C^0,73) và dừng train sớm; GPT-3 175 tỷ tham số chỉ train 300 tỷ token ra đời theo tinh thần đó. Chinchilla thấy N và D phải tăng cùng tốc độ, mỗi cái khoảng C^0,5, tức khoảng 20 token cho mỗi tham số. Theo mục 2 bài Chinchilla, Kaplan dùng một lịch cosine cố định kéo tới 130 tỷ token cho mọi lần chạy, nên lần chạy ngắn bị dừng khi lr còn cao và chưa kịp "đậu" vào đáy. Loss đo được của các lần train ít token vì thế cao hơn khả năng thật, và kết luận bị kéo về phía model to. Chinchilla cho chu kỳ cosine khớp với số token train; Hình A1 của bài cho thấy chu kỳ dài hơn số bước quá 25% thì kết quả kém đi.

### Câu 4. Llama 3 8B được train trên hơn 15T token, gần 100 lần quy tắc 20 token mỗi tham số. Như vậy Chinchilla sai à?

**Đáp án mẫu.** Không. Chinchilla trả lời một câu hỏi hẹp: loss thấp nhất cho một ngân sách **train** cố định. Model được train một lần nhưng phục vụ rất nhiều token, mỗi token sinh ra tốn khoảng 2N FLOPs, nên model nhỏ hơn thì rẻ hơn theo đúng tỉ lệ cho mỗi lượt sinh và vừa máy nhỏ hơn. Sardana và cộng sự đưa chi phí suy luận vào scaling law và kết luận: khi nhu cầu lớn, nên train model nhỏ hơn và lâu hơn mức Chinchilla-optimal; Meta cũng ghi model 8B vẫn cải thiện khi train tới 15T token. Test-time compute (cho model "nghĩ" lâu hơn) làm số token suy luận tăng thêm, nên động lực này càng mạnh. Cái giá là cần nhiều dữ liệu hơn, đẩy bức tường dữ liệu (Câu 5) tới sớm hơn.

### Câu 5. "Bức tường dữ liệu" là gì? Dữ liệu tổng hợp giúp được đến đâu, và model collapse là rủi ro gì?

**Đáp án mẫu.** Theo Chinchilla, compute gấp 100 lần thì D cần gấp khoảng 10 lần; compute train tăng rất nhanh còn văn bản do người viết thì tăng chậm, nên sớm muộn cầu chạm cung. Epoch AI ước kho văn bản công khai khoảng 300T token (khoảng tin cậy 100T–1.000T) và có thể dùng hết trong khoảng 2026–2032, sớm hơn nếu các lab overtrain. Dữ liệu tổng hợp có hứa hẹn: phi-1 dùng khoảng 1 tỷ token sách và bài tập do GPT-3.5 sinh, cộng web lọc kỹ. Rủi ro là model collapse: Shumailov và cộng sự cho thấy train lặp đi lặp lại trên nội dung do model sinh làm mất dần "đuôi" của phân phối gốc, tức các trường hợp hiếm biến mất và model ngày càng hẹp. Vì vậy dữ liệu tổng hợp phải được kiểm soát và trộn với dữ liệu thật, không thay hẳn dữ liệu thật.

### Câu 6. C ≈ 6ND gồm những phần nào và bỏ qua những phần nào? Vì sao Lab 6 lấy N không tính embedding làm trục hoành?

**Đáp án mẫu.** Số 6 gồm 2 FLOPs forward (một nhân, một cộng cho mỗi trọng số, mỗi token) và 4 FLOPs backward (gradient theo input và gradient theo trọng số, mỗi cái một phép nhân ma trận cùng cỡ forward). Công thức bỏ qua phần attention không có tham số (QKᵀ và nhân với V, 12·L·T·d mỗi token, khoảng 8,5% ở Lab 5), softmax, LayerNorm, các phép từng phần tử, cùng mọi lần eval, chạy hỏng và chạy lại. Kaplan đếm N không tính embedding, và Lab 6 làm theo: với V = 8192, embedding chiếm 1.081.344 trên 1.873.152 tham số của model nhỏ nhất, hơn một nửa. Nếu tính cả phần này, điểm của model nhỏ bị đẩy sang phải và đường thẳng trên log-log bị cong. Hai cách đếm trả lời hai câu khác nhau: C với N không embedding để so với luật scaling, còn FLOPs/token với N tổng cộng 12LTd (90,4 MFLOP) để ước giờ chạy.

### Câu 7. bf16 và fp16 cùng 16 bit, khác nhau ở đâu? Vì sao fp16 cần GradScaler còn bf16 thì không, và vì sao trọng số vẫn giữ fp32?

**Đáp án mẫu.** bf16 có 8 bit mũ và 7 bit định trị; fp16 có 5 bit mũ và 10 bit định trị. fp16 mịn hơn nhưng tầm hẹp: lớn nhất 65.504, số dương nhỏ nhất khoảng 6 × 10⁻⁸, nên gradient nhỏ của LLM dễ underflow thành 0. GradScaler nhân loss với S (mặc định 2¹⁶) để kéo gradient lên vùng biểu diễn được, chia lại bằng fp32 trước khi cập nhật, gặp inf thì bỏ bước và giảm S. bf16 giữ 8 bit mũ như fp32 nên có cùng tầm, không cần nhân loss; nó chỉ kém độ mịn (sai số cỡ 10⁻³), mức mà gradient mini-batch vốn đã nhiễu hơn nhiều. Trọng số và trạng thái AdamW vẫn là fp32 vì cập nhật nhỏ như 1 + 2⁻⁸ sẽ bị bf16 làm tròn mất; autocast chỉ tạo bản sao 16 bit tạm cho các phép nhân ma trận.

### Câu 8. Bạn bật `torch.set_float32_matmul_precision("high")` trên RTX 5060 và thấy token/giây gần như không đổi. Vì sao? Khi nào TF32 còn đáng bật?

**Đáp án mẫu.** TF32 không phải kiểu tensor: tensor và kết quả vẫn là fp32, chỉ bên trong tensor core định trị bị cắt còn 10 bit lúc nhân rồi cộng dồn bằng fp32. Theo whitepaper RTX Blackwell, trên card GeForce đỉnh TF32 tensor dense bằng đúng FP32 thường (RTX 5070: 30,9 TFLOPS cả hai; RTX 5060 ước lượng 19,2). Vậy lợi ích chỉ có thể đến từ việc tensor core dễ chạy gần đỉnh hơn, và cái đó phải đo mới biết. Nếu đã bật bf16 autocast thì phần lớn phép nhân đã chạy bf16, TF32 chỉ còn ảnh hưởng vài phép fp32 còn lại. Trên card chơi game, nút tăng tốc thật là bf16, với đỉnh dense gấp đôi fp32; trên Mac, cài đặt này hiện chỉ có tác dụng với CUDA.

### Câu 9. torch.compile làm gì để train nhanh hơn? Vì sao bước đầu rất chậm, và khi nào không đáng bật?

**Đáp án mẫu.** Ở chế độ eager, mỗi dòng PyTorch là một kernel riêng: đọc tensor từ VRAM, tính, ghi về VRAM; với phép từng phần tử như cộng, GELU, dropout, thời gian nằm ở đọc ghi chứ không ở phép tính. TorchDynamo dựng đoạn code thành đồ thị, TorchInductor gộp nhiều phép vào một kernel Triton (fusion), nên kết quả tạm nằm trong thanh ghi thay vì đi về VRAM, và Python bớt phải đặt từng kernel một. Ở mục 5, ba phép từng phần tử trên tensor ẩn FFN tách riêng tốn 302 MB đọc ghi, gộp lại còn 101 MB. Bước đầu chậm vì đó là lúc biên dịch (tutorial ghi 0,57 s so với 0,03 s của eager; cả một GPT thường mất chục giây), chỉ trả một lần, nên phải so trung vị sau warmup. Không đáng bật khi train ngắn vài trăm bước, hoặc khi máy chưa có Triton (Windows cần gói triton-windows).

### Câu 10. FlashAttention tính nhiều FLOP hơn attention thường mà vẫn nhanh hơn. Giải thích vì sao. Nó có xấp xỉ kết quả không?

**Đáp án mẫu.** Attention thường ghi ma trận (B, nh, T, T) ra VRAM, đọc lại để softmax, ghi ra, đọc lại để nhân với V; lượng đọc ghi tăng theo T² và GPU chủ yếu ngồi chờ bộ nhớ. FlashAttention cắt Q, K, V thành khối vừa SRAM trên chip, dùng softmax online (giữ số lớn nhất m và tổng ℓ cho mỗi hàng, sửa lại bằng e^(m cũ − m mới) khi gặp khối mới) và chỉ ghi kết quả cuối ra VRAM. Backward tính lại các khối từ Q, K, V thay vì lưu ma trận T × T, nên FLOP tăng: với GPT-2 medium là 75,2 so với 66,6 GFLOP. Nhưng đọc ghi HBM giảm từ 40,3 xuống 4,4 GB và thời gian từ 41,7 xuống 7,3 ms; nó nhanh nhờ IO, không nhờ tính ít. Kết quả là exact: `s6_flash.py` lệch 7,8 × 10⁻¹⁶, đúng bằng sai số làm tròn.

### Câu 11. Gradient accumulation và activation checkpointing mỗi cái đổi gì lấy gì? Phần bộ nhớ nào cả hai đều không giảm được?

**Đáp án mẫu.** Accumulation chạy K micro-batch nhỏ, mỗi lần `(loss / K).backward()` cộng dồn vào `.grad`, rồi mới `step()`: gradient giống batch lớn, activation còn khoảng 1/K, đổi lại GPU chạy micro-batch nhỏ kém hiệu quả nên tốc độ thường không quá 1×. Checkpointing chỉ lưu đầu vào mỗi Block và chạy lại forward của Block đó lúc backward: activation các Block từ 1283 MB xuống khoảng 289 MB, đổi lại khoảng 26% FLOP thêm ở Lab 5 (tiến tới 33% với model lớn) và MFU giảm vì phần tính lại không được tính điểm. Cả hai đều không đụng tới phần cố định 16 byte mỗi tham số, tức trọng số, gradient, m và v của AdamW ở fp32 (222 MB ở Lab 5, 112 GB với model 7 tỷ tham số). Checkpointing cũng không giảm logits (1342 MB ở B = 64) vì chúng nằm ngoài các Block. Khi VRAM đã đủ, bật cái nào cũng chỉ làm chậm: chúng dùng để vừa bộ nhớ, không phải để nhanh.

### Câu 12. `bench.py` báo MFU chỉ 8%. Bạn kiểm những gì, theo thứ tự nào?

**Đáp án mẫu.** Kiểm mẫu số trước: train bf16 thì chia cho đỉnh bf16 **dense** (ước lượng 38,4 TFLOPS), không phải 614 AI TOPS (mức FP4 có sparsity, làm MFU nhỏ đi 16 lần) và không lấy đỉnh fp32 cho lần chạy bf16. Kế đến kiểm cách đo: có `torch.cuda.synchronize()`, đã bỏ các bước warmup và biên dịch, và lấy trung vị chứ không lấy trung bình. Kiểm tử số: (6N + 12LTd) × token/giây là MFU, không cộng phần tính lại của checkpointing (cộng vào thì thành HFU), nên bật `--ckpt` luôn hạ MFU. Rồi mới tìm nút thắt: bf16 đã bật chưa, có `.item()` hay `print(loss)` mỗi bước gây đồng bộ không, sau đó thử compile; trong `train.py` thật còn phải xét eval chạy quá dày. Cuối cùng nhớ rằng ma trận với d = 384 còn nhỏ, nên MFU thấp hơn nhiều so với 46,2% của PaLM là bình thường; hãy so trước và sau mỗi tối ưu trên cùng máy.

## Nguồn đọc thêm

Tám nguồn dưới đây đã được mở ngày 21/10/2026. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào.

- [Kaplan và cộng sự, Scaling Laws for Neural Language Models (2020)](https://arxiv.org/abs/2001.08361): đọc tóm tắt, mục 1.2 (các luật lũy thừa L(N), L(D), L(C) và hệ số) và mục 2.1 (cách đếm C ≈ 6N mỗi token). Đây là gốc của kết luận "train model rất lớn trên lượng dữ liệu vừa phải, dừng sớm" mà Chinchilla sửa lại (Câu 2, 3, 6).
- [Hoffmann và cộng sự, Training Compute-Optimal Large Language Models (2022)](https://arxiv.org/abs/2203.15556): đọc mục 2 (chỗ so với Kaplan và lịch learning rate), Bảng 2 (ba cách ước lượng số mũ), Bảng 3 (số token tối ưu theo cỡ) và Hình A1 (chu kỳ cosine dài quá số bước). Tóm tắt nêu hơn 400 model, 70 triệu đến hơn 16 tỷ tham số, và kết luận N và D phải tăng cùng tốc độ (Câu 3, 4).
- [Besiroglu và cộng sự, Chinchilla Scaling: A replication attempt (2024)](https://arxiv.org/abs/2404.10102): bài ngắn, đọc hết. Nó cho thấy fit Approach 3 gốc không khớp dữ liệu và khoảng tin cậy hẹp đến vô lý, còn fit lại thì khớp Approach 1 và 2. Bài học: hệ số scaling của một bài báo nổi tiếng vẫn cần kiểm lại trước khi lập kế hoạch (Câu 2, 3).
- [Dao và cộng sự, FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness (2022)](https://arxiv.org/abs/2205.14135): đọc tóm tắt và phần thuật toán (tiling, softmax online, tính lại trong backward), rồi bảng so GFLOP, lượng đọc ghi HBM và thời gian. Tóm tắt báo cáo nhanh hơn khoảng 3 lần với GPT-2 ở độ dài 1K và 15% với BERT-large (Câu 10).
- [Chowdhery và cộng sự, PaLM: Scaling Language Modeling with Pathways (2022)](https://arxiv.org/abs/2204.02311): chỉ cần đọc mục 4.1 (Training Efficiency, định nghĩa MFU và Bảng 3 so MFU của GPT-3, Gopher, Megatron-Turing NLG, PaLM) và Phụ lục B (công thức 6N + 12LHQT). Đây là nguồn của phân biệt MFU và HFU (Câu 11, 12).
- [PyTorch, Introduction to torch.compile](https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial.html): đọc ba phần Basic Usage, Demonstrating Speedups (lần gọi đầu chậm vì biên dịch, cách đo bằng trung vị) và Graph Breaks (khi nào compile phải cắt đồ thị và mất cơ hội tối ưu) (Câu 9).
- [Hugging Face, bộ dữ liệu FineWeb](https://huggingface.co/datasets/HuggingFaceFW/fineweb): đọc mục Data processing steps (lọc URL, trích chữ, lọc ngôn ngữ và chất lượng, MinHash từng dump) và Dataset performance evaluation and ablations (cách họ chứng minh mỗi bước lọc có ích bằng model 1,8 tỷ tham số train 27 tỷ token). Giúp hiểu vì sao "lọc kỹ hơn" là một cách đối phó với bức tường dữ liệu (Câu 5).
- [karpathy/nanoGPT, README](https://github.com/karpathy/nanoGPT): đọc mục Efficiency notes (`bench.py` để đo, `torch.compile` giảm thời gian mỗi vòng từ khoảng 250 ms xuống 135 ms) và Troubleshooting (tắt compile bằng `--compile=False` khi nền tảng không hỗ trợ). README nay ghi repo đã cũ và trỏ sang nanochat, nhưng code vẫn là bản tham khảo gọn nhất cho vòng train của tuần này (Câu 9, 11, 12).
