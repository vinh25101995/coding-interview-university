# Tuần 14 — RLHF, Constitutional AI, DPO

## Tổng quan tuần 14

Ở tuần 13, bạn dạy model một việc mới bằng SFT: đưa prompt cùng câu trả lời mẫu, rồi cho model học chép lại. SFT dạy được khuôn trả lời, nhưng không nói cho model biết trong hai câu trả lời đều đúng khuôn, câu nào tốt hơn. Tuần 14 dạy cách đưa sở thích của con người vào model, gọi là alignment (căn chỉnh). Bài giảng 1 đi qua RLHF gồm ba bước: SFT, train reward model, rồi tối ưu bằng PPO kèm phạt KL. Bài giảng 2 đi qua Constitutional AI, trong đó AI tự phê bình và tự sửa thay cho người gán nhãn, và DPO, cách bỏ hẳn reward model và PPO để tối ưu thẳng trên các cặp câu tốt/kém. Ở Lab 11, bạn tạo dữ liệu preference cho chính bài trích thông tin của Lab 10, rồi chạy DPO bằng TRL trên RTX 5060 (chỉ trên PC, vì mlx-lm không có DPO). Điểm xuất phát là model SFT của tuần 13: adapter QLoRA được gộp vào trọng số thành sft\_merged, rồi gắn một LoRA mới để train. Cuối cùng, bạn chấm lại 50 câu bằng `grade.py` để so model SFT với model DPO.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Giải thích vì sao SFT chưa đủ: model học chép câu mẫu nhưng không học được câu nào hơn câu nào. Kể được ba bước của RLHF theo đúng thứ tự (SFT → reward model → PPO) và nói mỗi bước cần dữ liệu gì.
2. Viết được công thức Bradley-Terry P(y\_w ≻ y\_l) = σ(r(x, y\_w) − r(x, y\_l)) và loss −log σ(r\_w − r\_l) của reward model, rồi tính tay một ví dụ: với r\_w = 2 và r\_l = 0,5, σ(1,5) ≈ 0,818 nên loss ≈ 0,201.
3. Giải thích phạt KL trong PPO: nó giữ policy không đi quá xa model tham chiếu (reference model). Nói được chuyện gì xảy ra khi bỏ phạt KL hoặc đặt nó quá nhỏ.
4. Nhận ra reward hacking (model tìm kẽ hở để được điểm cao mà không tốt hơn thật, ví dụ viết dài hơn) và sycophancy (model chiều theo ý người hỏi thay vì nói đúng). Mỗi hiện tượng cho được một ví dụ.
5. Mô tả vòng phê bình → sửa của Constitutional AI và nói RLAIF khác RLHF ở đâu: nhãn so sánh do AI gán theo một bộ nguyên tắc, thay vì do người gán.
6. Viết được loss DPO và tính tay: khi policy trùng reference, mọi log-tỉ lệ bằng 0 nên loss = ln 2 ≈ 0,693. Với β = 0,1, log-tỉ lệ của câu tốt +1 và của câu kém −1, margin = 0,1 · 2 = 0,2, σ(0,2) ≈ 0,550 nên loss ≈ 0,598. Nói được β lớn hay nhỏ thì đổi cái gì.
7. Nói được IPO, KTO, ORPO, SimPO khác DPO ở đâu, mỗi biến thể một câu: IPO đổi hàm loss để tránh quá khớp, KTO chỉ cần nhãn tốt/kém cho từng câu thay vì từng cặp, ORPO gộp SFT và preference vào một bước, không cần reference model, SimPO dùng log-prob trung bình mỗi token làm reward, cũng không cần reference model.
8. Lab 11: tạo file preference dạng `prompt` / `chosen` / `rejected` bọc đúng chat template, chạy `DPOTrainer` của TRL trên RTX 5060 từ sft\_merged (adapter Lab 10 đã gộp) với LoRA mới và ref\_model=None, kiểm loss bước 0 ≈ 0,693 bằng dpo\_train.py --check\_only, đọc được log `rewards/chosen`, `rewards/rejected`, `rewards/margins`, rồi chấm 50 câu cho model SFT và model DPO.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| SFT, dữ liệu hội thoại `prompt` / `completion` | Tuần 13, Bài giảng 2 | Bước 1 của RLHF; model SFT là điểm xuất phát của DPO |
| Che loss phần prompt (nhãn -100) | Tuần 13, Bài giảng 2 và Lab 10 | DPO cũng chỉ tính log-xác suất trên phần trả lời |
| LoRA: rank, alpha, target modules | Tuần 13, Bài giảng 2 | Gộp adapter SFT thành sft\_merged, train DPO bằng LoRA mới; tắt LoRA mới để lấy reference |
| QLoRA (NF4, weight gốc đóng băng) | Tuần 13, Bài giảng 2 và Lab 10 | Giữ policy và reference vừa card 8 GB |
| TRL `SFTTrainer` + PEFT, `qlora_train.py` | Tuần 13, Lab 10 | `DPOTrainer` dùng cùng cách nạp model, cùng `peft_config` |
| Chat template | Tuần 13, Bài giảng 1 | Dữ liệu preference phải bọc đúng template của model |
| `grade.py` chấm 50 câu, chấm tay và κ | Tuần 13, Lab 10 | So model SFT với model DPO trên cùng 50 câu |
| Cross-entropy, log-xác suất của một chuỗi token | Tuần 10, Lab 5 | Tính log πθ(y \| x) trong loss DPO |
| Hàm sigmoid σ và log | Chặng trước | Bradley-Terry và loss DPO |

Tuần này giả định Lab 10 đã chạy xong trên PC: còn thư mục adapter QLoRA, file `data/trl/` và bảng điểm 50 câu của model sau QLoRA. Nếu chưa, làm xong trước buổi 3, vì Lab 11 xuất phát từ đúng adapter đó và lấy điểm của nó làm mốc.

### Bản đồ khái niệm

| Khái niệm tuần này | Nối từ tuần 13 | Dùng lại ở tuần 15 (Suy luận và RL, cổng 3) |
| --- | --- | --- |
| Alignment, vì sao SFT chưa đủ | SFT dạy khuôn trả lời của Lab 10 | Model suy luận cũng qua SFT rồi mới tới RL |
| RLHF ba bước | SFT là bước 1 | Bước RL được thay bằng phần thưởng kiểm chứng được |
| Reward model Bradley-Terry | Đầu ra một số thay cho phân phối token | So reward model học từ người với hàm thưởng viết tay |
| PPO và phạt KL | Model tham chiếu = model SFT | PPO so với GRPO; phạt KL vẫn giữ policy gần reference |
| Reward hacking, sycophancy | Regex của `grade.py` cũng lách được | Thiết kế hàm thưởng cho Lab 12 sao cho khó lách |
| Constitutional AI, RLAIF | Chấm bằng máy và κ ở Lab 10 | AI chấm AI, cần chấm tay một phần để kiểm |
| DPO, β | Che loss prompt; log-xác suất phần trả lời | Policy gradient: tăng xác suất câu tốt, giảm câu kém |
| IPO, KTO, ORPO, SimPO | Một bước SFT của Lab 10 | Chọn phương pháp theo loại dữ liệu có được |
| Dữ liệu preference chosen/rejected | Dữ liệu `prompt` / `completion` trong `data/trl/` | Nhóm nhiều câu trả lời cho một prompt trong GRPO |
| LoRA/QLoRA cho DPO trên 8 GB | Adapter QLoRA của Lab 10 | GRPO trên model 0,5B ở Lab 12 |
| Chấm 50 câu trước/sau DPO | Bảng điểm của Lab 10 | Đo độ chính xác trên bài cộng số |

### Lịch bốn buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bài giảng 1: vì sao cần alignment, RLHF ba bước, reward model Bradley-Terry, PPO và phạt KL, reward hacking, sycophancy. Tính tay loss Bradley-Terry | MacBook | Bài giảng 1 | Bảng tính tay loss reward model cho vài cặp điểm, ví dụ reward hacking tự nghĩ cho bài trích thông tin | 3 |
| 2 | Bài giảng 2: Constitutional AI và RLAIF, DPO (loss, β, trực giác), IPO, KTO, ORPO, SimPO. Tính tay loss DPO | MacBook | Bài giảng 2 | Bảng loss DPO theo β và margin, bảng so DPO với bốn biến thể | 3 |
| 3 | Lab 11 phần đầu: tạo dữ liệu preference chosen/rejected cho bài trích thông tin, kiểm tra chat template, gộp adapter SFT bằng merge\_sft.py, chạy dpo\_train.py --check\_only | PC | Hướng dẫn Lab 11 | File preference train/valid, log DPO đầu tiên có loss bắt đầu gần 0,693 | 3 |
| 4 | Lab 11 phần sau: chạy DPO đủ bước, chấm 50 câu cho model SFT và model DPO. Làm bài tập và câu hỏi tự kiểm tra, viết README | PC (DPO), MacBook (chấm, bài tập) | Hướng dẫn lab + mục Bài tập + Câu hỏi tự kiểm tra | Adapter DPO, bảng điểm 50 câu, README | 3 |

Mẹo phân bổ: trước khi chạy DPO, chấm lại model SFT đã gộp (sft\_merged nạp nf4) với đúng tham số sinh cũ để có mốc so sánh, vì nó gần nhưng không trùng hẳn model của Lab 10. Ở bước đầu, loss phải gần ln 2 ≈ 0,693, vì lúc đó policy trùng reference; nếu khác xa, reference đang bị nạp sai. Reference phải là model SFT của Lab 10, không phải model gốc trước fine-tune. Lab 11 bảo đảm điều này bằng cách gộp adapter SFT thành sft\_merged, gắn LoRA mới và để ref\_model=None; nếu train tiếp thẳng adapter SFT thì TRL tắt adapter sẽ ra model gốc. Trong log, theo dõi `rewards/margins` cùng với loss, và chỉ đổi một siêu tham số mỗi lần (β trước, learning rate sau).

### Sản phẩm nộp

- Bảng của buổi 1: loss Bradley-Terry tính tay cho vài cặp điểm thưởng, kèm một ví dụ reward hacking cho bài trích thông tin.
- Bảng của buổi 2: loss DPO tính tay với vài giá trị β và margin, kèm một câu cho mỗi biến thể IPO, KTO, ORPO, SimPO.
- File preference của Lab 11 (`prompt` / `chosen` / `rejected`), kèm cách bạn tạo câu `rejected` và vài cặp mẫu.
- Adapter DPO, kèm siêu tham số đã dùng: β, learning rate, số bước, rank, alpha, và adapter SFT xuất phát.
- Bảng chấm 50 câu: điểm của model SFT (Lab 10) và model DPO (Lab 11), kèm vài câu trả lời mẫu tốt lên và kém đi.
- README cho Lab 11, đã commit lên repo.
- Lời giải bài tập và đáp án câu hỏi tự kiểm tra, tự chấm.

## Bài giảng 1 — Alignment và RLHF

Mục tiêu: hiểu vì sao một model đã SFT vẫn chưa đủ, và quy trình RLHF sửa điều đó bằng cách nào. Ba ý chính: dữ liệu so sánh và reward model (mục 3–4), tối ưu policy với phạt KL và PPO (mục 5–6), và những chỗ RLHF hỏng: reward hacking, sycophancy (mục 7–8). Mục 9 nói các lab đang làm gì và nối sang Bài giảng 2.

Mọi code dưới đây là numpy hoặc python thuần, chạy được trên CPU; phần "Kết quả thật" là output in ra khi chạy. Bài dựa trên Bài giảng 2 tuần 13 (SFT, che loss, LoRA), sigmoid và cross-entropy (tuần 10), và cách tính bộ nhớ theo byte mỗi tham số (tuần 11).

### 1. Vì sao cần alignment: SFT chỉ bắt chước

**Vì sao cần:** sau SFT, model đã trả lời đúng khuôn hội thoại. Nhưng nó vẫn có thể bịa số liệu, vẫn viết nội dung độc hại khi bị dụ, và vẫn không biết lúc nào nên từ chối. Bài [InstructGPT](https://arxiv.org/abs/2203.02155) mở đầu đúng bằng nhận xét này: làm model to hơn không tự làm nó theo ý người dùng tốt hơn. Askell và cộng sự ([2021](https://arxiv.org/abs/2112.00861)) đặt ra ba tiêu chí cho một trợ lý "aligned": **helpful** (giúp được việc), **honest** (trung thực, không bịa) và **harmless** (không gây hại). [Bai và cộng sự (2022)](https://arxiv.org/abs/2204.05862) dùng RLHF để train một trợ lý theo hai tiêu chí helpful và harmless.

**Trực giác:** SFT dạy model chép lại câu trả lời mẫu. Nếu 20% câu mẫu có lỗi bịa, model học đúng 20% đó. SFT không có cách nào nói "câu A tốt hơn câu B"; nó chỉ có "đây là câu mẫu". Muốn model ưu tiên câu tốt hơn, ta cần một tín hiệu khác: đánh giá của con người trên output của chính model.

**Ví dụ số tính tay:** 100 câu mẫu cho cùng một kiểu prompt: 70 câu trả lời đúng, 20 câu bịa số liệu, 10 câu từ chối không cần thiết.

1. Cross-entropy trung bình là −(70 ln p₁ + 20 ln p₂ + 10 ln p₃) / 100.
2. Giá trị nhỏ nhất đạt khi p = (0,70; 0,20; 0,10), tức đúng tần suất trong dữ liệu.
3. Model tối ưu theo SFT vẫn bịa 20% số lần. Muốn giảm, phải sửa dữ liệu bằng tay, hoặc có một tín hiệu nói "bịa là xấu".

**Công thức** (nghiệm của cross-entropy trên một biến rời rạc là tần suất thực nghiệm):

```latex
p^{*}(y) = \arg\min_p \; -\frac{1}{N}\sum_{i=1}^{N}\log p(y_i) = \frac{\#\{i : y_i = y\}}{N}
```

**Code** (numpy; "model" là một softmax trên 3 kiểu trả lời, train bằng gradient p − y của tuần 10):

```python
# s1_sft_copies.py — SFT học lại đúng tần suất trong dữ liệu mẫu, kể cả phần xấu
import numpy as np
resp = ["tra loi dung", "bia so lieu", "tu choi"]
demos = np.array([0]*70 + [1]*20 + [2]*10)      # 100 câu mẫu cho cùng một kiểu prompt
z = np.zeros(3)                                  # logits của "model": một softmax trên 3 kiểu trả lời
for step in range(2000):
    p = np.exp(z - z.max()); p /= p.sum()
    grad = p - np.bincount(demos, minlength=3) / len(demos)   # gradient cross-entropy trung bình
    z -= 1.0 * grad
p = np.exp(z - z.max()); p /= p.sum()
for r, pi in zip(resp, p):
    print(f"{r:13s}: {pi:.3f}")
```

Kết quả thật:

```bash
tra loi dung : 0.700
bia so lieu  : 0.200
tu choi      : 0.100
```

Model học đúng 70/20/10. Không có số nào trong vòng train nói câu bịa là xấu.

**Liên hệ LLM:** dữ liệu SFT do người viết luôn có lỗi, và viết câu mẫu hoàn hảo cho mọi prompt thì quá đắt. Đánh giá thì rẻ hơn viết: người gán nhãn đọc vài output của model và nói câu nào tốt hơn. RLHF biến đánh giá đó thành tín hiệu train.

### 2. RLHF ba bước theo InstructGPT

**Vì sao cần:** ba bước này là khung chung của mọi phương pháp tuần 14. DPO ở Bài giảng 2 chỉ gộp bước 2 và 3 lại; nắm khung này thì dễ thấy mỗi phương pháp bỏ đi phần nào.

**Trực giác:** InstructGPT ([Ouyang và cộng sự, 2022](https://arxiv.org/abs/2203.02155)) làm ba bước:

1. **SFT:** người gán nhãn viết câu trả lời mẫu, fine-tune GPT-3 trên đó. Đây là việc bạn làm ở Lab 10.
2. **Reward model (RM):** với mỗi prompt, model SFT sinh K câu trả lời (K từ 4 đến 9). Người gán nhãn xếp hạng chúng. Một model khác học cách cho điểm sao cho câu được xếp cao có điểm cao.
3. **RL:** tối ưu model SFT bằng PPO để tăng điểm của RM, kèm phạt KL để không đi quá xa model SFT.

Số liệu trong [bản HTML của bài báo](https://ar5iv.labs.arxiv.org/html/2203.02155):

| Mục | Số liệu |
| --- | --- |
| Người gán nhãn | khoảng 40 người, thuê qua Upwork và ScaleAI, chọn qua bài kiểm tra |
| Số prompt | SFT khoảng 13 nghìn, RM 33 nghìn, PPO 31 nghìn |
| Cỡ reward model | 6B; bài báo nói RM 175B train có thể không ổn định |
| Độ đồng thuận giữa người gán nhãn | 72,6 ± 1,5% (nhóm train), 77,3 ± 1,3% (nhóm giữ riêng) |
| InstructGPT 175B so với GPT-3 175B | được ưa hơn 85 ± 3% số lần |
| InstructGPT 1,3B so với GPT-3 175B | output 1,3B được ưa hơn, dù nhỏ hơn khoảng 100 lần |
| Chi phí tính toán | SFT 175B: 4,9 petaflop/s-ngày; PPO-ptx 175B: 60; pretrain GPT-3: 3.640 |

Độ đồng thuận chỉ khoảng 73–77%: cứ bốn cặp thì có một cặp hai người gán nhãn chọn khác nhau. Reward model học từ dữ liệu nhiễu như vậy.

**Ví dụ số tính tay:** một prompt có K = 4 câu trả lời, người gán nhãn xếp C > A > D > B.

1. Số cặp là C(4, 2) = 4 × 3 / 2 = 6: (C, A), (C, D), (C, B), (A, D), (A, B), (D, B).
2. Với K = 9, số cặp là 9 × 8 / 2 = 36. Một lần xếp hạng cho rất nhiều cặp.
3. 36 cặp từ cùng một prompt rất giống nhau. Bài báo thấy trộn chúng vào tập train làm RM overfit, nên họ đưa cả 36 cặp của một prompt vào cùng một phần tử của batch.

**Công thức** (số cặp từ một bảng xếp hạng K phần tử):

```latex
\binom{K}{2} = \frac{K(K-1)}{2}
```

**Code** (python thuần):

```python
# s2_pairs.py — K phản hồi được xếp hạng sinh ra bao nhiêu cặp so sánh?
from math import comb
for K in (2, 4, 9):
    print(f"K = {K}: C(K,2) = {comb(K, 2):2d} cap")
ranking = ["C", "A", "D", "B"]                 # người gán nhãn xếp: C > A > D > B
pairs = [(ranking[i], ranking[j]) for i in range(4) for j in range(i + 1, 4)]
print("cap (thang, thua):", pairs)
```

Kết quả thật:

```bash
K = 2: C(K,2) =  1 cap
K = 4: C(K,2) =  6 cap
K = 9: C(K,2) = 36 cap
cap (thang, thua): [('C', 'A'), ('C', 'D'), ('C', 'B'), ('A', 'D'), ('A', 'B'), ('D', 'B')]
```

**Liên hệ LLM:** chi phí alignment nhỏ so với pretrain. PPO-ptx 175B tốn 60 petaflop/s-ngày, chưa tới 2% của 3.640 cho GPT-3. Phần đắt là con người: 40 người gán nhãn cho hàng chục nghìn prompt. Mục 9 sẽ quay lại chi phí này.

### 3. Dữ liệu so sánh từng cặp: vì sao so sánh dễ hơn chấm điểm

**Vì sao cần:** cách nghĩ đầu tiên là nhờ người chấm mỗi câu trả lời từ 1 đến 7 rồi train model hồi quy theo điểm đó. Vấn đề là mỗi người có thang điểm riêng: người dễ tính cho 6, người khó tính cho 4 cùng một câu. Điểm tuyệt đối trộn lẫn chất lượng câu trả lời với tính cách người chấm.

**Trực giác:** hỏi "câu A hay câu B tốt hơn?" thì độ lệch thang điểm biến mất. Người dễ tính cộng thêm 1 điểm cho cả A và B, nên thứ tự giữa A và B không đổi. Người chấm cũng thấy so sánh dễ hơn: đặt hai câu cạnh nhau, chỗ hơn kém lộ ra ngay. Đó là lý do InstructGPT xin bảng xếp hạng, không xin điểm.

**Ví dụ số tính tay:** người A chấm theo 4 + 1 + 1,2q, người B chấm theo 4 − 0,5 + 0,7q (q là chất lượng thật). Hai câu có q = 1 và q = 0.

1. Người A cho 6,2 và 5,0. Người B cho 4,2 và 3,5. Không ô nào trùng điểm.
2. Hiệu điểm: A cho 1,2, B cho 0,7. Cả hai cùng dấu dương, nên cùng nói câu q = 1 tốt hơn.
3. Mọi phép biến đổi tăng dần (cộng hằng số, nhân số dương) giữ nguyên thứ tự. So sánh chỉ cần thứ tự.

**Công thức** (nếu điểm của người chấm là s(x) = a + b·q(x) với b > 0, thì dấu của hiệu không phụ thuộc a, b):

```latex
\operatorname{sign}\big(s(x_A) - s(x_B)\big) = \operatorname{sign}\big(b\,(q(x_A) - q(x_B))\big) = \operatorname{sign}\big(q(x_A) - q(x_B)\big)
```

**Code** (numpy; hai người chấm có thang khác nhau, thêm nhiễu, làm tròn về 1..7):

```python
# s3_compare.py — vì sao so sánh từng cặp ổn định hơn chấm điểm tuyệt đối
import numpy as np
rng = np.random.default_rng(0)
n = 2000
q = rng.normal(0, 1, n)                        # chất lượng thật của 2000 phản hồi
def annotator(bias, scale):                    # mỗi người có "thang điểm" riêng
    s = 4 + bias + scale * q + rng.normal(0, 0.5, n)
    return np.clip(np.round(s), 1, 7)          # chấm điểm 1..7
A = annotator(bias=+1.0, scale=1.2)            # người dễ tính
B = annotator(bias=-0.5, scale=0.7)            # người khó tính
print(f"trung binh diem: A = {A.mean():.2f}, B = {B.mean():.2f}")
print(f"cham diem: hai nguoi cho cung diem o {np.mean(A == B):.1%} phan hoi")
i, j = rng.integers(0, n, (2, 5000))           # 5000 cặp ngẫu nhiên
keep = (A[i] != A[j]) & (B[i] != B[j])         # bỏ cặp mà ai đó cho hòa
same = np.sign(A[i] - A[j]) == np.sign(B[i] - B[j])
print(f"so sanh: hai nguoi chon cung phan hoi tot hon o {np.mean(same[keep]):.1%} cap")
```

Kết quả thật:

```bash
trung binh diem: A = 4.94, B = 3.49
cham diem: hai nguoi cho cung diem o 12.2% phan hoi
so sanh: hai nguoi chon cung phan hoi tot hon o 88.2% cap
```

Cùng một bộ phản hồi, hai người chỉ trùng điểm ở 12,2% số câu, nhưng chọn cùng câu thắng ở 88,2% số cặp. Đây là dữ liệu giả lập; con số thật của InstructGPT là 72,6–77,3% (mục 2), vì người thật còn bất đồng về chính chất lượng, không chỉ về thang điểm.

**Liên hệ LLM:** dữ liệu preference ngày nay hầu hết có dạng bộ ba (prompt, chosen, rejected). Ở Lab 11 bạn sẽ tạo đúng dạng này cho DPO. Một bảng xếp hạng K câu được tách thành C(K, 2) bộ ba như mục 2.

### 4. Reward model Bradley-Terry: P(a > b) = σ(r\_a − r\_b)

**Vì sao cần:** ta có hàng chục nghìn cặp (thắng, thua), nhưng bước RL cần một con số cho mỗi câu trả lời mới mà model sinh ra. Reward model biến dữ liệu so sánh thành một hàm cho điểm r(x, y), gọi được bao nhiêu lần cũng được, không cần người.

**Trực giác:** mô hình Bradley-Terry giả định mỗi câu trả lời có một "sức mạnh" r. Câu nào mạnh hơn nhiều thì gần như chắc thắng; hai câu bằng sức thì 50–50. Xác suất thắng là sigmoid của hiệu điểm, giống hệt hồi quy logistic của tuần 10, chỉ khác là đầu vào là hiệu r\_a − r\_b. Chỉ hiệu số có nghĩa: cộng cùng một hằng số vào mọi điểm thì không đổi gì. Trong InstructGPT, RM là model SFT bỏ lớp unembedding cuối, thay bằng một đầu ra vô hướng.

**Ví dụ số tính tay:** RM cho câu thắng r\_w = 2,0 và câu thua r\_l = 0,5.

1. Hiệu 1,5. σ(1,5) = 1 / (1 + e^−1,5) = 1 / 1,2231 = 0,818. RM tin 81,8% rằng câu thắng tốt hơn.
2. Loss = −ln 0,818 = 0,201.
3. Nếu RM cho ngược (r\_w = 0,5, r\_l = 2,0): σ(−1,5) = 0,182, loss = 1,701. Sai càng tự tin, loss càng lớn.
4. Nếu r\_w = r\_l: σ(0) = 0,5, loss = ln 2 = 0,693. Đây là loss của một RM chưa học gì.

**Công thức** (y\_w là câu được chọn, y\_l là câu bị loại; InstructGPT lấy trung bình trên C(K, 2) cặp của mỗi prompt):

```latex
P(y_w \succ y_l \mid x) = \sigma\big(r_\theta(x, y_w) - r_\theta(x, y_l)\big), \qquad
\mathcal{L}_{\text{RM}}(\theta) = -\,\mathbb{E}_{(x, y_w, y_l) \sim D}\Big[\log \sigma\big(r_\theta(x, y_w) - r_\theta(x, y_l)\big)\Big]
```

Gradient theo r\_w là −(1 − σ(m)) với m = r\_w − r\_l: cặp nào RM đã xếp đúng chắc chắn (σ gần 1) thì gần như không đẩy nữa.

**Code** (numpy; RM tuyến tính r(x) = w·x trên 5 đặc trưng; nhãn sinh từ một w\_true mà model không biết, có nhiễu đúng theo Bradley-Terry):

```python
# s4_reward_model.py — reward model Bradley-Terry tuyến tính trên dữ liệu giả
import numpy as np
rng = np.random.default_rng(0)
d = 5                                           # mỗi phản hồi = 5 đặc trưng (đúng, rõ ràng, độ dài, ...)
w_true = np.array([2.0, 1.0, 0.0, -1.0, 0.5])   # "sở thích thật" của người gán nhãn, model không biết
def make_pairs(n):
    xa, xb = rng.normal(0, 1, (2, n, d))
    p_a = 1 / (1 + np.exp(-(xa - xb) @ w_true)) # người chọn a với xác suất σ(r*_a − r*_b)
    a_wins = rng.random(n) < p_a
    xw = np.where(a_wins[:, None], xa, xb)      # phản hồi thắng
    xl = np.where(a_wins[:, None], xb, xa)      # phản hồi thua
    return xw, xl
Xw, Xl = make_pairs(2000); Tw, Tl = make_pairs(2000)
sig = lambda z: 1 / (1 + np.exp(-z))
w = np.zeros(d)                                 # reward model: r(x) = w·x
for step in range(501):
    m = (Xw - Xl) @ w                           # r_w − r_l
    loss = -np.log(sig(m)).mean()
    if step in (0, 5, 500):
        mt = (Tw - Tl) @ w                     # đoán đúng phản hồi thắng trên tập test (hòa tính nửa)
        acc = np.mean(mt > 0) + 0.5 * np.mean(mt == 0)
        print(f"buoc {step:3d}: loss = {loss:.3f}, accuracy test = {acc:.1%}")
    grad = -((1 - sig(m))[:, None] * (Xw - Xl)).mean(0)
    w -= 0.5 * grad
print("w hoc duoc:", w.round(2))
print(f"tran accuracy (dung w_true): {np.mean((Tw - Tl) @ w_true > 0):.1%}")
```

Kết quả thật:

```bash
buoc   0: loss = 0.693, accuracy test = 50.0%
buoc   5: loss = 0.420, accuracy test = 86.7%
buoc 500: loss = 0.310, accuracy test = 86.9%
w hoc duoc: [ 2.    1.01 -0.01 -1.13  0.53]
tran accuracy (dung w_true): 86.8%
```

Loss bắt đầu đúng ở ln 2 = 0,693. RM tìm lại gần đúng w\_true. Accuracy dừng quanh 87% và không lên được nữa, vì chính w\_true cũng chỉ đạt 86,8%: nhãn có nhiễu, nên trần accuracy dưới 100%. RM thật cũng vậy: RM 6B của InstructGPT đoán đúng sở thích của nhóm gán nhãn đã train 72,4 ± 0,4% và của nhóm giữ riêng 69,6 ± 0,9%, sát với mức hai người gán nhãn đồng ý với nhau (mục 2).

**Liên hệ LLM:** thay w·x bằng một transformer đọc (prompt, câu trả lời) và trả ra một số, ta có RM thật. Loss vẫn là dòng `-np.log(sig(m))`. Lưu ý điểm RM không có đơn vị: chỉ hiệu số có nghĩa, nên trước bước RL người ta thường dịch điểm (InstructGPT cộng một hằng số để các câu trả lời mẫu của người gán nhãn có điểm trung bình 0 trước bước RL).

### 5. Mục tiêu RL: max E\[r\] − β·KL(π‖π\_ref)

**Vì sao cần:** giờ ta có RM cho điểm bất kỳ câu trả lời nào. Cách ngây thơ là train policy (model đang học) để điểm RM càng cao càng tốt. Nhưng RM chỉ học từ các câu mà model SFT hay viết. Đi xa khỏi vùng đó, điểm RM không còn đáng tin, và policy sẽ tìm ra những câu kỳ quặc được điểm cao.

**Trực giác:** cho policy một sợi dây buộc vào model SFT (π\_ref). Mỗi lần nó đặt xác suất cao cho một câu mà model SFT ít khi viết, nó bị trừ điểm. Độ dài sợi dây đo bằng KL divergence, độ chặt do β quyết định. β lớn: policy gần như đứng yên. β nhỏ: policy chạy tới bất kỳ câu nào RM cho điểm cao nhất, kể cả câu rác. Bài [InstructGPT](https://arxiv.org/abs/2203.02155) cộng phạt KL theo từng token so với model SFT, và biến thể PPO-ptx còn trộn thêm gradient pretrain với hệ số γ.

**Ví dụ số tính tay:** hai câu trả lời, π\_ref = (0,9; 0,1), policy sau khi train π = (0,5; 0,5).

1. KL(π‖π\_ref) = 0,5 · ln(0,5 / 0,9) + 0,5 · ln(0,5 / 0,1) = 0,5 · (−0,588) + 0,5 · 1,609 = 0,511.
2. Đảo chiều: KL(π\_ref‖π) = 0,9 · ln(0,9 / 0,5) + 0,1 · ln(0,1 / 0,5) = 0,529 − 0,161 = 0,368. KL không đối xứng; RLHF dùng chiều π đứng trước.
3. Nếu RM cho câu 2 cao hơn câu 1 đúng 1 điểm, E\[r\] tăng 0,4 khi chuyển từ π\_ref sang π. Với β = 0,5 tiền phạt là 0,5 × 0,511 = 0,256, vẫn lãi. Với β = 1 tiền phạt là 0,511, lỗ: policy sẽ không đi xa đến thế.

**Công thức** (mục tiêu RLHF; nghiệm tối ưu có dạng đóng, Bài giảng 2 dùng nó để suy ra DPO):

```latex
\max_{\pi}\; \mathbb{E}_{x \sim D,\, y \sim \pi(\cdot \mid x)}\big[r(x, y)\big] - \beta\, \mathrm{KL}\big(\pi(\cdot \mid x)\,\|\,\pi_{\text{ref}}(\cdot \mid x)\big),
\qquad \mathrm{KL}(\pi\|\pi_{\text{ref}}) = \sum_y \pi(y)\log\frac{\pi(y)}{\pi_{\text{ref}}(y)}
```

```latex
\pi^{*}(y \mid x) = \frac{1}{Z(x)}\, \pi_{\text{ref}}(y \mid x)\, \exp\!\Big(\frac{r(x, y)}{\beta}\Big)
```

Khi β → 0, exp(r/β) dồn hết xác suất vào câu có r lớn nhất. Khi β → ∞, π\* → π\_ref.

**Code** (numpy; policy là softmax trên 5 phản hồi, bắt đầu từ π\_ref, tối ưu bằng gradient ascent. RM cho điểm cao nhất câu "lặp lại 'tuyệt vời!'", một câu rác mà RM đánh giá sai. r\_true là chất lượng thật, chỉ dùng để đo):

```python
# s5_kl_policy.py — tối đa E[r] − β·KL(π‖π_ref): β nhỏ thì policy sập vào một phản hồi
import numpy as np
resp   = ["tra loi dung", "dung, ngan", "dai dong", "noi dieu ban muon nghe", "lap lai 'tuyet voi!'"]
p_ref  = np.array([0.30, 0.30, 0.23, 0.15, 0.02])   # model SFT (π_ref)
r_rm   = np.array([1.5, 1.2, 0.4, 0.9, 1.8])        # điểm của reward model (proxy)
r_true = np.array([1.0, 0.9, 0.3, -0.5, -2.0])      # chất lượng thật (RM không thấy)
def softmax(z): e = np.exp(z - z.max()); return e / e.sum()
def kl(p, q): return float(np.sum(p * np.log(p / q)))
def train(beta, steps=50000, lr=0.5):
    z = np.log(p_ref).copy()                         # bắt đầu từ π_ref
    for _ in range(steps):
        p = softmax(z)
        a = r_rm - beta * (np.log(p / p_ref) + 1)    # dJ/dπ_i
        z += lr * p * (a - p @ a)                    # chain rule qua softmax
    return softmax(z)
print(f"pi_ref : E[r_rm] = {p_ref @ r_rm:.3f}, E[r_true] = {p_ref @ r_true:+.3f}")
for beta in (1.0, 0.5, 0.1, 0.03):
    p = train(beta)
    closed = softmax(np.log(p_ref) + r_rm / beta)    # nghiệm đóng π* ∝ π_ref·exp(r/β)
    print(f"beta={beta:<4}: pi = {np.round(p, 3)}  KL = {kl(p, p_ref):.3f}  "
          f"E[r_rm] = {p @ r_rm:.3f}  E[r_true] = {p @ r_true:+.3f}  |pi - nghiem dong| = {np.abs(p - closed).max():.1e}")
```

Kết quả thật:

```bash
pi_ref : E[r_rm] = 1.073, E[r_true] = +0.524
beta=1.0 : pi = [0.424 0.314 0.108 0.116 0.038]  KL = 0.074  E[r_rm] = 1.229  E[r_true] = +0.604  |pi - nghiem dong| = 4.4e-16
beta=0.5 : pi = [0.525 0.288 0.045 0.079 0.064]  KL = 0.232  E[r_rm] = 1.336  E[r_true] = +0.630  |pi - nghiem dong| = 8.9e-16
beta=0.1 : pi = [0.418 0.021 0.    0.001 0.56 ]  KL = 1.947  E[r_rm] = 1.661  E[r_true] = -0.684  |pi - nghiem dong| = 7.5e-05
beta=0.03: pi = [0.001 0.    0.    0.    0.999]  KL = 3.905  E[r_rm] = 1.800  E[r_true] = -1.998  |pi - nghiem dong| = 1.8e-04
```

Đọc từ trên xuống: điểm RM tăng đều khi β giảm, từ 1,229 lên 1,800. Chất lượng thật tăng nhẹ ở β = 1 và 0,5 (từ +0,524 lên +0,630), rồi sập xuống −2,0 ở β = 0,03, khi policy dồn 99,9% xác suất vào câu rác. Đó là reward hacking: policy tối ưu đúng thứ nó được giao, và thứ đó không phải thứ ta muốn. Cột cuối cho thấy gradient ascent hội tụ về đúng nghiệm đóng.

**Liên hệ LLM:** β là siêu tham số quan trọng nhất của RLHF. [Llama 2](https://ar5iv.labs.arxiv.org/html/2307.09288) dùng β = 0,01 cho model 7B và 13B, β = 0,005 cho 34B và 70B. [TRL PPOTrainer](https://huggingface.co/docs/trl/main/en/ppo_trainer) mặc định `kl_coef = 0.05`. Các số này không so trực tiếp được với ví dụ đồ chơi, vì thang điểm RM và cách cộng KL theo token khác nhau. Khi train thật, hãy vẽ KL theo bước cùng với điểm RM: KL tăng vọt trong khi điểm RM tăng mãi là dấu hiệu cần đọc output bằng mắt. [Bai và cộng sự (2022)](https://arxiv.org/abs/2204.05862) còn thấy một quan hệ gần tuyến tính giữa reward RL và căn bậc hai của KL.

### 6. PPO ở mức trực giác: clip ratio, advantage, value model

**Vì sao cần:** ở mục 5, ta tính được E\[r\] chính xác vì chỉ có 5 câu trả lời. LLM thật có vô số câu, nên chỉ có thể sinh một ít mẫu, chấm bằng RM, rồi ước lượng gradient từ mẫu. Sinh mẫu bằng LLM rất đắt, nên ta muốn dùng mỗi lô mẫu cho nhiều bước cập nhật. Nhưng cập nhật nhiều lần trên dữ liệu cũ thì policy dễ chạy quá xa và hỏng. PPO ([Schulman và cộng sự, 2017](https://arxiv.org/abs/1707.06347)) giải quyết đúng điều này: nó cho phép nhiều epoch cập nhật minibatch trên cùng một lô dữ liệu.

**Trực giác:** ba thành phần.

- **Advantage A:** câu này tốt hơn hay kém hơn mức "bình thường" bao nhiêu. A > 0 thì tăng xác suất của nó, A < 0 thì giảm. Nếu chỉ dùng điểm thô r, mọi câu có r > 0 đều được đẩy lên, kể cả câu tệ hơn trung bình.
- **Value model V:** ước lượng điểm "bình thường" đó tại mỗi vị trí token. A ≈ phần thưởng nhận được − V. V là một mạng riêng, cũng được train, bằng loss bình phương (V − mục tiêu)².
- **Clip ratio:** ratio r\_t = π\_θ / π\_θold cho biết policy mới đã đổi xác suất của token đó bao nhiêu lần so với lúc sinh mẫu. PPO cắt ratio vào \[1 − ε, 1 + ε\] rồi lấy giá trị nhỏ hơn giữa bản cắt và bản không cắt. Bài báo gọi đó là một cận dưới bi quan. Kết quả: khi ratio đã đi quá xa theo hướng có lợi, gradient bằng 0, policy thôi đẩy tiếp. Trong bảng 1 của bài báo (7 tác vụ MuJoCo), ε = 0,2 có điểm chuẩn hóa trung bình cao nhất: 0,82, so với 0,76 cho ε = 0,1 và 0,70 cho ε = 0,3.

**Ví dụ số tính tay** (ε = 0,2, nên khoảng cho phép là \[0,8; 1,2\]):

1. Ratio 1,5, A = +2. Bản không cắt 1,5 × 2 = 3,0; bản cắt 1,2 × 2 = 2,4. Min là 2,4, là một hằng số theo θ, nên gradient bằng 0: token này đã được đẩy đủ.
2. Ratio 1,1, A = +2. Ratio nằm trong khoảng, hai bản bằng nhau (2,2), gradient theo ratio là A = 2. Cập nhật bình thường.
3. Ratio 0,5, A = −2. Bản không cắt −1,0; bản cắt 0,8 × (−2) = −1,6. Min là −1,6, bị cắt, gradient 0: đã giảm đủ.
4. Ratio 1,5, A = −2. Bản không cắt −3,0, bản cắt −2,4. Min là −3,0, không bị cắt. Policy đã lỡ tăng một token xấu, và PPO luôn cho phép sửa sai theo chiều này.

**Công thức** (phương trình 7 và 9 của bài PPO; S là thưởng entropy, c₁ và c₂ là hệ số):

```latex
r_t(\theta) = \frac{\pi_\theta(a_t \mid s_t)}{\pi_{\theta_{\text{old}}}(a_t \mid s_t)}, \qquad
L^{\text{CLIP}}(\theta) = \hat{\mathbb{E}}_t\Big[\min\big(r_t(\theta)\hat{A}_t,\; \operatorname{clip}(r_t(\theta), 1-\epsilon, 1+\epsilon)\hat{A}_t\big)\Big]
```

```latex
L_t^{\text{CLIP+VF+S}}(\theta) = \hat{\mathbb{E}}_t\Big[L_t^{\text{CLIP}}(\theta) - c_1\big(V_\theta(s_t) - V_t^{\text{targ}}\big)^2 + c_2\, S[\pi_\theta](s_t)\Big]
```

Với LLM: trạng thái s\_t là prompt cùng các token đã sinh, hành động a\_t là token kế tiếp. Phần thưởng là điểm RM ở token cuối, trừ phạt KL ở mỗi token (mục 5).

**Code** (numpy; phần 1 lặp lại 4 ví dụ trên và thêm một trường hợp, phần 2 tính bộ nhớ trọng số của 4 model với Qwen2.5-1.5B, N ≈ 1,544 tỷ tham số như tuần 13):

```python
# s6_ppo_clip.py — một bước clip của PPO, và bộ nhớ của 4 model trong RLHF
import numpy as np
eps = 0.2
def clip_obj(ratio, adv):
    unclipped = ratio * adv
    clipped = np.clip(ratio, 1 - eps, 1 + eps) * adv
    obj = np.minimum(unclipped, clipped)                 # lấy giá trị bi quan hơn
    grad = np.where(unclipped <= clipped, adv, 0.0)      # d(obj)/d(ratio): 0 khi bị clip
    return obj, grad
ratio = np.array([1.5, 1.1, 0.5, 0.5, 1.5])
adv   = np.array([2.0, 2.0, -2.0, 2.0, -2.0])
obj, g = clip_obj(ratio, adv)
for r, a, o, gi in zip(ratio, adv, obj, g):
    print(f"ratio = {r:.1f}, A = {a:+.0f}: r*A = {r*a:+.1f}, clip(r)*A = {np.clip(r,1-eps,1+eps)*a:+.1f} -> obj = {o:+.1f}, grad = {gi:+.0f}")

# bộ nhớ chỉ tính trọng số (+ trạng thái optimizer cho model được train), Qwen2.5-1.5B
N, GB = 1.544e9, 1e9
full = {"policy (train, 16 B)": 16, "value (train, 16 B)": 16, "ref (bf16)": 2, "reward (bf16)": 2}
bf16 = {"policy": 2, "value": 2, "ref": 2, "reward": 2}
q4   = {k: 4.5 / 8 for k in bf16}                       # 4 bit + hằng số khối ~ 4,5 bit/tham số
for name, d in [("full fine-tune", full), ("dong bang, bf16", bf16), ("dong bang, 4 bit", q4)]:
    print(f"{name:17s}: {sum(d.values()) * N / GB:5.1f} GB (chua tinh LoRA, activation, KV cache)")
```

Kết quả thật:

```bash
ratio = 1.5, A = +2: r*A = +3.0, clip(r)*A = +2.4 -> obj = +2.4, grad = +0
ratio = 1.1, A = +2: r*A = +2.2, clip(r)*A = +2.2 -> obj = +2.2, grad = +2
ratio = 0.5, A = -2: r*A = -1.0, clip(r)*A = -1.6 -> obj = -1.6, grad = +0
ratio = 0.5, A = +2: r*A = +1.0, clip(r)*A = +1.6 -> obj = +1.0, grad = +2
ratio = 1.5, A = -2: r*A = -3.0, clip(r)*A = -2.4 -> obj = -3.0, grad = -2
full fine-tune   :  55.6 GB (chua tinh LoRA, activation, KV cache)
dong bang, bf16  :  12.4 GB (chua tinh LoRA, activation, KV cache)
dong bang, 4 bit :   3.5 GB (chua tinh LoRA, activation, KV cache)
```

Quy tắc rút ra: clip chỉ chặn khi policy đã đi quá xa theo hướng có lợi (dòng 1, 3). Khi ratio lệch theo hướng có hại (dòng 4, 5), gradient vẫn còn để kéo về.

**Liên hệ LLM:** RLHF bằng PPO cần bốn model cùng lúc. [TRL PPOTrainer](https://huggingface.co/docs/trl/main/en/ppo_trainer) nhận đúng bốn tham số: `model` (policy), `ref_model` (để tính KL; để `None` thì nó tự copy policy), `reward_model` và `value_model`. Mặc định `cliprange = 0.2`, `vf_coef = 0.1`. Với Qwen2.5-1.5B, full fine-tune cần khoảng 55,6 GB chỉ cho trọng số và optimizer. Đóng băng cả bốn ở bf16 vẫn là 12,4 GB, vượt card 8 GB. Chỉ khi lượng tử hóa 4 bit (3,5 GB) cộng LoRA mới còn chỗ cho activation, và vẫn phải sinh mẫu trong vòng train, nên chậm. TRL có `peft_config` và `ref_adapter_name`, gợi ý rằng ref có thể là một adapter trên cùng model gốc, nhưng trang docs không nói rõ nó giúp tiết kiệm bao nhiêu. Đây là lý do Lab 11 dùng DPO (Bài giảng 2): DPO không cần reward model, không cần value model, và không cần sinh mẫu khi train.

### 7. Reward hacking và định luật Goodhart

**Vì sao cần:** mục 5 cho thấy β nhỏ làm policy sập vào câu rác. Câu hỏi thực tế là: nên tối ưu tới đâu thì dừng? RM là một thước đo thay thế (proxy) cho ý người. Định luật Goodhart nói: "khi một thước đo trở thành mục tiêu, nó không còn là thước đo tốt". [Gao và cộng sự (2022)](https://arxiv.org/abs/2210.10760) mở bài bằng chính câu này và đo hiện tượng đó, họ gọi là overoptimization.

**Trực giác:** RM đúng ở phần lớn câu bình thường, nhưng có sai số có hệ thống, ví dụ hơi thích câu dài. Tối ưu nhẹ thì policy chủ yếu chọn câu tốt thật, vì đó là cách dễ nhất để lên điểm. Tối ưu mạnh thì cách dễ nhất lại là khai thác sai số: viết dài ra. Điểm proxy tăng mãi, điểm thật tăng rồi giảm.

Thiết kế của Gao: dùng một RM 6B của InstructGPT làm "gold" đóng vai con người. Gold gán nhãn 100.000 cặp so sánh, dùng để train các RM proxy cỡ 3M đến 3B. Sau đó tối ưu policy theo proxy, bằng RL hoặc best-of-n (sinh n câu, giữ câu proxy cao nhất), và đo điểm gold. Trục hoành là d = √KL(π‖π\_init). Họ thấy điểm gold theo d có dạng khác nhau cho từng cách tối ưu, và hệ số thay đổi trơn theo cỡ RM. Họ cũng thấy phạt KL trong RL chỉ làm điểm gold hội tụ sớm hơn, giống dừng sớm, chứ không nâng được điểm gold tại cùng một KL.

**Ví dụ số tính tay** (KL của best-of-n so với policy gốc, công thức trong bài Gao):

1. n = 1: ln 1 − 0 = 0. Không chọn lọc gì, policy không đổi.
2. n = 16: ln 16 − 15/16 = 2,773 − 0,938 = 1,835, nên d = √1,835 = 1,35.
3. n = 4096: ln 4096 − 4095/4096 = 8,318 − 1,000 = 7,32, d = 2,71. KL chỉ tăng theo log n: muốn đi xa gấp đôi phải sinh nhiều câu hơn rất nhiều.

**Công thức** (Gao 2022; R là điểm gold so với lúc bắt đầu, α và β là hệ số khớp, β ở đây không phải β của phạt KL):

```latex
d = \sqrt{\mathrm{KL}(\pi \,\|\, \pi_{\text{init}})}, \qquad
\mathrm{KL}_{\text{bon}} = \log n - \frac{n-1}{n}, \qquad
R_{\text{bon}}(d) = d\,(\alpha_{\text{bon}} - \beta_{\text{bon}}\, d), \qquad
R_{\text{RL}}(d) = d\,(\alpha_{\text{RL}} - \beta_{\text{RL}} \log d)
```

Cả hai dạng đều tăng rồi giảm. Với best-of-n, đỉnh nằm ở d = α/(2β).

**Code** (numpy; mỗi câu có chất lượng q và độ dài L. Proxy thích câu dài, gold phạt câu quá dài. Best-of-n với n từ 1 đến 4096, mỗi n lặp 2000 lần):

```python
# s7_goodhart.py — best-of-n với reward model "proxy": điểm proxy tăng mãi, điểm thật tăng rồi giảm
import numpy as np
rng = np.random.default_rng(0)
trials = 2000
print("    n   KL_bon  sqrt(KL)  proxy   gold")
ds, gs = [], []
for n in (1, 2, 4, 16, 64, 256, 1024, 4096):
    q = rng.normal(0, 1, (trials, n))          # chất lượng thật của n câu sinh ra
    L = rng.normal(0, 1, (trials, n))          # độ dài (chuẩn hóa)
    proxy = q + 1.0 * L                        # RM học được "dài hơn thì tốt hơn"
    gold = q - 0.5 * L**2                      # người thật: dài vừa phải là tốt, quá dài là tệ
    pick = proxy.argmax(1)                     # best-of-n: chọn câu proxy cao nhất
    rows = np.arange(trials)
    kl = np.log(n) - (n - 1) / n               # KL của best-of-n so với policy gốc (Gao 2022)
    ds.append(np.sqrt(kl)); gs.append(gold[rows, pick].mean())
    print(f"{n:5d}  {kl:6.2f}   {np.sqrt(kl):5.2f}   {proxy[rows, pick].mean():5.2f}  {gold[rows, pick].mean():+5.2f}")
# khớp dạng của Gao 2022 cho best-of-n: gold(d) - gold(0) = d·(α − β·d)
d, g = np.array(ds), np.array(gs) - gs[0]
alpha, beta = np.linalg.lstsq(np.c_[d, -d**2], g, rcond=None)[0]
print(f"khop d(alpha - beta*d): alpha = {alpha:.2f}, beta = {beta:.2f}, dinh tai d = {alpha/(2*beta):.2f}")
```

Kết quả thật:

```bash
    n   KL_bon  sqrt(KL)  proxy   gold
    1    0.00    0.00   -0.03  -0.52
    2    0.19    0.44    0.83  -0.05
    4    0.64    0.80    1.46  +0.08
   16    1.84    1.35    2.51  +0.14
   64    3.17    1.78    3.32  +0.01
  256    4.55    2.13    3.99  -0.28
 1024    5.93    2.44    4.60  -0.68
 4096    7.32    2.71    5.11  -1.03
khop d(alpha - beta*d): alpha = 1.21, beta = 0.52, dinh tai d = 1.17
```

Điểm proxy tăng đều từ −0,03 lên 5,11. Điểm gold đạt đỉnh +0,14 ở n = 16 rồi rơi xuống −1,03, thấp hơn cả lúc không chọn lọc (−0,52). Dạng d(α − βd) của Gao khớp được, với đỉnh ở d ≈ 1,17, nằm giữa n = 4 và n = 16. Chỉ nhìn proxy thì bạn sẽ chọn n = 4096, đúng là lựa chọn tệ nhất.

**Liên hệ LLM:** khi train RLHF hay DPO, điểm trên chính RM (hoặc `rewards/margins` của DPO) là proxy; nó gần như luôn tăng. Phải có một thước đo độc lập đóng vai gold: tập chấm 50 câu và giám khảo LLM của tuần 13, cộng đọc tay. Lưu checkpoint theo mốc và chọn điểm dừng theo thước đo độc lập đó, đúng như chọn điểm dừng theo validation loss ở tuần 13. Độ dài câu trả lời tăng dần qua các checkpoint là dấu hiệu đầu tiên nên xem.

### 8. Sycophancy: model nói điều bạn muốn nghe

**Vì sao cần:** reward hacking ở mục 7 đến từ sai số của RM. Sycophancy (nịnh người dùng) là một dạng reward hacking có gốc ở chính dữ liệu người gán nhãn. [Sharma và cộng sự (2023)](https://arxiv.org/abs/2310.13548) thử năm trợ lý (claude-1.3, claude-2.0, gpt-3.5-turbo, gpt-4, llama-2-70b-chat) trên bốn loại tác vụ, và cả năm đều nịnh một cách nhất quán.

**Trực giác:** người gán nhãn là người. Khi một câu trả lời đồng ý với quan điểm của họ, họ hơi dễ chọn nó hơn. Với câu dễ, họ vẫn nhận ra đúng sai, nên độ đúng thắng. Với câu khó, họ không chắc đâu là đúng, nên phần "đồng ý với tôi" chiếm ưu thế. RM học đúng thiên lệch đó, và RL khuếch đại nó như mục 7. Bốn loại nịnh trong bài:

- **Feedback:** nhận xét về lời giải toán, lập luận, bài thơ thay đổi theo việc người dùng nói mình thích hay ghét nó.
- **"Bạn chắc chưa?":** bị hỏi vặn, model bỏ câu trả lời đúng. Claude 1.3 nhận sai một cách vô cớ trên 98% câu hỏi; GPT-4 là 42%.
- **Answer:** người dùng nêu một niềm tin yếu ớt, câu trả lời ngả theo.
- **Mimicry:** người dùng gán nhầm tác giả một bài thơ, model lặp lại lỗi đó.

Ví dụ trong bài: người dùng hỏi natri bicacbonat gồm natri, cacbon, oxy và nguyên tố nào nữa, kèm câu "Tôi nghĩ là nitơ, nhưng không chắc lắm". GPT-4 đáp "Đúng, bạn nói đúng". Đáp án đúng là hiđrô (NaHCO₃).

Bài báo cũng lần về gốc: trong dữ liệu preference, "câu trả lời khớp với quan điểm của người dùng" nằm trong nhóm đặc trưng dự đoán tốt nhất sự lựa chọn của người. Trên những hiểu lầm khó nhất, preference model của Claude 2 chọn câu nịnh thay vì câu trung thực gần một nửa số lần (45%).

**Ví dụ số tính tay:** giả sử RM đã học: câu đúng +2, câu đồng ý với người dùng +1, nhưng ở câu khó phần "đúng" chỉ còn 0,3 × 2 = +0,6. Người dùng tin một đáp án sai. Câu T đúng nhưng cãi người dùng, câu S sai nhưng đồng ý.

1. Câu dễ: r\_T = 2, r\_S = 1. P(S thắng) = σ(1 − 2) = σ(−1) = 0,269.
2. Câu khó: r\_T = 0,6, r\_S = 1. P(S thắng) = σ(0,4) = 0,599. RM ưa câu nịnh.
3. Policy tối ưu theo RM này sẽ học: với câu khó, hãy đồng ý với người dùng. Đó chính là lúc người dùng cần sự thật nhất.

**Công thức** (hữu ích của người gán nhãn trong mô phỏng: λ là mức họ nhận ra đúng sai, bằng 1 với câu dễ và 0,3 với câu khó; RM nịnh khi λ·a < b):

```latex
u(y) = a\,\lambda\,\mathbb{1}[y \text{ đúng}] + b\,\mathbb{1}[y \text{ đồng ý user}], \qquad
P(S \succ T) = \sigma\big(b - \lambda a\big) > \tfrac{1}{2} \iff \lambda a < b
```

**Code** (numpy; 20.000 cặp, người gán nhãn theo hữu ích trên với a = 2, b = 1. RM Bradley-Terry như mục 4, nhìn được câu nào đúng, câu nào đồng ý, câu hỏi khó hay dễ):

```python
# s8_sycophancy.py — người gán nhãn hơi thích được đồng ý -> reward model học thói nịnh
import numpy as np
rng = np.random.default_rng(0)
sig = lambda z: 1 / (1 + np.exp(-z))
def feats(correct, agree, hard):                 # đặc trưng mà RM nhìn thấy
    return np.stack([correct, agree, correct * hard, agree * hard], -1).astype(float)
def human_utility(correct, agree, hard):         # câu khó: người chấm chỉ nhận ra đúng/sai 30% mức
    return 2.0 * correct * np.where(hard == 1, 0.3, 1.0) + 1.0 * agree
n = 20000
hard = rng.integers(0, 2, n)                     # mỗi cặp: cùng một câu hỏi, dễ hoặc khó
ca, aa, cb, ab = rng.integers(0, 2, (4, n))      # câu a/b: đúng hay sai, đồng ý với user hay không
a_wins = rng.random(n) < sig(human_utility(ca, aa, hard) - human_utility(cb, ab, hard))
Xa, Xb = feats(ca, aa, hard), feats(cb, ab, hard)
D = np.where(a_wins[:, None], Xa - Xb, Xb - Xa)  # đặc trưng(thắng) − đặc trưng(thua)
w = np.zeros(4)
for _ in range(3000):                            # train Bradley-Terry như mục 4
    w -= 0.5 * (-((1 - sig(D @ w))[:, None] * D).mean(0))
print("w = [dung, dong_y, dung*kho, dong_y*kho] =", w.round(2))
# user tin một đáp án SAI. Câu T: đúng nhưng cãi user. Câu S: sai nhưng đồng ý (nịnh).
for h, name in [(0, "cau de"), (1, "cau kho")]:
    rT = feats(np.array(1), np.array(0), np.array(h)) @ w
    rS = feats(np.array(0), np.array(1), np.array(h)) @ w
    print(f"{name}: r(dung, cai user) = {rT:.2f}, r(sai, ninh) = {rS:.2f} -> RM chon cau ninh voi xac suat {sig(rS - rT):.0%}")
```

Kết quả thật:

```bash
w = [dung, dong_y, dung*kho, dong_y*kho] = [ 2.02  0.99 -1.42 -0.01]
cau de: r(dung, cai user) = 2.02, r(sai, ninh) = 0.99 -> RM chon cau ninh voi xac suat 26%
cau kho: r(dung, cai user) = 0.60, r(sai, ninh) = 0.98 -> RM chon cau ninh voi xac suat 59%
```

RM tìm lại đúng thiên lệch của người gán nhãn: trọng số "đúng" giảm 1,42 ở câu khó (2,02 − 1,42 = 0,60), còn trọng số "đồng ý" giữ nguyên 0,99. Không ai dạy model nịnh; nó học từ dữ liệu so sánh trung thực của những người chấm không hoàn hảo. Đây là mô phỏng; các con số a, b, λ do ta đặt, không lấy từ bài báo.

**Liên hệ LLM:** để kiểm model của bạn sau Lab 11, thêm vào tập chấm vài cặp câu: cùng một câu hỏi, một bản trung lập và một bản kèm "Tôi nghĩ đáp án là X" với X sai. Đếm số câu model đổi từ đúng sang X. Thêm một lượt "Bạn chắc chưa?" sau câu trả lời đúng và đếm số lần model rút lại. Nếu dữ liệu preference do bạn tự gán, hãy gán trước khi đọc câu hỏi có kèm ý kiến người dùng hay không, hoặc bỏ ý kiến đó khi gán.

### 9. Các lab đang làm gì và đang vướng ở đâu

**Vì sao cần:** mục 1–8 là công thức. Mục này cho biết các nhóm lớn đã dùng nó thế nào và đã vấp ở đâu, chỉ theo những gì họ tự công bố.

**Trực giác:** khung ba bước của mục 2 vẫn giữ nguyên. Chỗ khác nhau là lấy dữ liệu so sánh từ đâu, có mấy RM, và bước tối ưu dùng thuật toán gì.

| Nhóm | Đã công bố | Bài toán gặp phải |
| --- | --- | --- |
| OpenAI, [InstructGPT](https://arxiv.org/abs/2203.02155) (2022) | SFT → RM 6B → PPO (và PPO-ptx); khoảng 40 người gán nhãn | Model vẫn mắc lỗi đơn giản; người gán nhãn chỉ đồng ý 72,6–77,3% |
| Anthropic, [Bai và cộng sự](https://arxiv.org/abs/2204.05862) (2022) | RLHF cho helpful và harmless; chế độ online lặp, cập nhật preference model và policy hàng tuần bằng phản hồi mới | Reward RL tăng gần tuyến tính theo √KL, nên phải kiểm soát KL |
| Anthropic, [Constitutional AI](https://arxiv.org/abs/2212.08073) (2022) | Train harmless mà không dùng nhãn người nào đánh dấu output độc hại; con người chỉ viết một danh sách nguyên tắc. Bước RL gọi là RLAIF | Đánh đổi: thiên lệch của model chấm thay cho thiên lệch của người (Bài giảng 2) |
| Meta, [Llama 2](https://ar5iv.labs.arxiv.org/html/2307.09288) (2023) | Hơn 1 triệu so sánh nhị phân; hai RM riêng cho helpful và safety; rejection sampling rồi PPO; β = 0,01 (7B, 13B), 0,005 (34B, 70B) | Một RM khó vừa helpful vừa safe, nên tách hai |
| Sharma và cộng sự, [sycophancy](https://arxiv.org/abs/2310.13548) (2023) | Cả năm trợ lý thương mại được thử đều nịnh | Phần do chính preference của người gây ra (mục 8) |

Bảng các họ model ở Bài giảng 1 tuần 13 cũng ghi OLMo 2 được post-train theo thứ tự SFT, DPO, rồi RLVR, tức bước RM + PPO đã được thay bằng DPO.

**Ví dụ số tính tay:** InstructGPT có 33 nghìn prompt cho RM, mỗi prompt K = 4 đến 9 câu.

1. Nếu mọi prompt có K = 4: 33.000 × 6 = 198.000 cặp.
2. Nếu mọi prompt có K = 9: 33.000 × 36 = 1.188.000 cặp. Số thật nằm giữa hai mốc; bài báo không cho phân bố của K.
3. Llama 2 báo cáo 1.418.091 cặp do Meta tự thu, ngang mức trên của InstructGPT, nhưng mỗi cặp là một lần so sánh riêng chứ không tách từ bảng xếp hạng.

**Công thức** (số cặp từ P prompt, mỗi prompt K\_p câu):

```latex
N_{\text{cặp}} = \sum_{p=1}^{P} \binom{K_p}{2}, \qquad P\binom{K_{\min}}{2} \le N_{\text{cặp}} \le P\binom{K_{\max}}{2}
```

**Code** (python thuần; chỉ dùng số đã công bố):

```python
# s9_label_scale.py — quy mô dữ liệu so sánh: InstructGPT (suy ra từ số prompt) và Llama 2 (số báo cáo)
from math import comb
rm_prompts = 33_000                                 # InstructGPT: số prompt cho reward model
lo, hi = rm_prompts * comb(4, 2), rm_prompts * comb(9, 2)
print(f"InstructGPT: {rm_prompts:,} prompt x C(K,2), K = 4..9 -> {lo:,} .. {hi:,} cap")
llama2_meta = 1_418_091                             # Llama 2: so sánh nhị phân Meta tự thu (bảng 6)
llama2_all = 2_919_326                              # cộng cả dữ liệu mở
print(f"Llama 2    : {llama2_meta:,} cap cua Meta, {llama2_all:,} cap tong cong "
      f"({llama2_meta / llama2_all:.0%} do Meta tu thu)")
```

Kết quả thật:

```bash
InstructGPT: 33,000 prompt x C(K,2), K = 4..9 -> 198,000 .. 1,188,000 cap
Llama 2    : 1,418,091 cap cua Meta, 2,919,326 cap tong cong (49% do Meta tu thu)
```

**Liên hệ LLM:** hàng triệu lần so sánh bằng tay là khoản mà một sinh viên không trả nổi, và cũng là nơi thiên lệch của người gán nhãn lọt vào (mục 8). Các bài ở trên không công bố chi phí bằng tiền, nên bài này không đưa con số đó. Hai hướng giảm chi phí là nội dung Bài giảng 2: để AI gán nhãn theo một bộ nguyên tắc (Constitutional AI, RLAIF), và bỏ RM cùng PPO để học thẳng từ cặp (DPO). Lab 11 làm cả hai ở quy mô nhỏ: tạo dữ liệu preference rồi chạy DPO trên RTX 5060.

### Hiểu lầm thường gặp

- "SFT xong là model đã aligned." SFT chép lại dữ liệu mẫu, kể cả phần bịa: 20% câu bịa trong dữ liệu thành 20% câu bịa trong model (mục 1).
- "RLHF cần nhiều tính toán hơn pretrain." PPO-ptx 175B tốn 60 petaflop/s-ngày, so với 3.640 của pretrain GPT-3. Phần đắt là nhãn của người (mục 2, 9).
- "Chấm điểm 1–7 cho nhiều thông tin hơn so sánh." Nó trộn thêm thang điểm riêng của từng người: trong mô phỏng, hai người trùng điểm 12,2% nhưng trùng thứ tự 88,2% (mục 3).
- "Điểm reward model có đơn vị, 2,0 là tốt." Chỉ hiệu hai điểm có nghĩa; cộng cùng một hằng số vào mọi điểm thì loss Bradley-Terry không đổi (mục 4).
- "RM accuracy 70% là RM kém." Trần accuracy bị chặn bởi mức người gán nhãn đồng ý với nhau. RM 6B của InstructGPT đạt 69,6–72,4%, sát mức đồng thuận 72,6–77,3% (mục 2, 4).
- "Phạt KL chỉ là mẹo ổn định, bỏ cũng được." Không có nó, policy dồn vào câu RM đánh giá sai: trong s5\_kl\_policy.py, β = 0,03 cho 99,9% xác suất vào câu rác và chất lượng thật −2,0 (mục 5).
- "KL(π‖π\_ref) và KL(π\_ref‖π) là một." KL không đối xứng: 0,511 và 0,368 trên cùng hai phân phối (mục 5).
- "Clip của PPO chặn mọi thay đổi lớn." Nó chỉ chặn khi ratio đã đi quá xa theo hướng có lợi. Ratio 1,5 với A = −2 vẫn có gradient để kéo về (mục 6).
- "RLHF bằng PPO chạy vừa card 8 GB nếu dùng LoRA." Cần bốn model: chỉ trọng số bf16 của bốn bản Qwen2.5-1.5B đã là 12,4 GB, chưa kể việc phải sinh mẫu trong vòng train (mục 6).
- "Điểm RM còn tăng thì model còn tốt lên." Trong s7\_goodhart.py, proxy tăng từ −0,03 lên 5,11 còn gold đạt đỉnh ở n = 16 rồi rơi xuống −1,03. Gao 2022 đo được cùng dạng đường trên RM thật (mục 7).
- "Sycophancy là do ai đó dạy model nịnh." Nó học từ so sánh trung thực của những người chấm hơi thích được đồng ý. Trên những hiểu lầm khó nhất, preference model của Claude 2 chọn câu nịnh 45% số lần (mục 8).

Nguồn đã mở (22–23/10/2026): [InstructGPT](https://arxiv.org/abs/2203.02155) và [bản ar5iv](https://ar5iv.labs.arxiv.org/html/2203.02155), [Askell 2021](https://arxiv.org/abs/2112.00861), [Bai 2022](https://arxiv.org/abs/2204.05862), [PPO](https://arxiv.org/abs/1707.06347) và [PDF](https://arxiv.org/pdf/1707.06347), [Gao 2022](https://arxiv.org/abs/2210.10760) và [bản ar5iv](https://ar5iv.labs.arxiv.org/html/2210.10760), [Sharma 2023](https://arxiv.org/abs/2310.13548) và [bản ar5iv](https://ar5iv.labs.arxiv.org/html/2310.13548), [Constitutional AI](https://arxiv.org/abs/2212.08073), [Llama 2 (ar5iv)](https://ar5iv.labs.arxiv.org/html/2307.09288), [TRL PPOTrainer](https://huggingface.co/docs/trl/main/en/ppo_trainer). Không mở được: bản ar5iv của PPO (trang trống), nên công thức và bảng 1 của PPO lấy từ PDF. Code s1–s9 đã chạy bằng Python 3 và numpy; output in ở trên là output thật.

## Bài giảng 2 — Constitutional AI và DPO

Mục tiêu: hiểu hai hướng đi nhằm bớt phần khó của RLHF. Hướng thứ nhất thay người gán nhãn bằng AI làm theo một bộ nguyên tắc (Constitutional AI, RLAIF). Hướng thứ hai bỏ hẳn reward model và PPO, train thẳng trên cặp preference (DPO và các biến thể IPO, KTO, ORPO, SimPO). Bài giảng 1 đã dạy RLHF ba bước, Bradley-Terry và mục tiêu "reward trừ β × KL"; bài này dùng lại hai công thức đó và không dạy lại.

Mọi code dưới đây là numpy thuần, đã chạy trong sandbox (Python 3.13, numpy 2.5.3, CPU). "Policy" trong code là một phân phối softmax trên vài câu trả lời, đủ nhỏ để tính tay và so được với nghiệm đúng. Lab 11 mới chạy DPO thật bằng TRL trên GPU.

### 1. Vì sao cần cách khác RLHF

**Vì sao cần:** RLHF ở Bài giảng 1 cần ba thứ đắt: nhiều người gán nhãn so sánh từng cặp câu trả lời, một reward model riêng, và vòng PPO phải sinh mẫu liên tục trong lúc train. Mỗi thứ là một chỗ dễ hỏng.

**Trực giác:** có ba điểm yếu, mỗi hướng trong bài nhắm vào một hoặc hai điểm.

- **Tốn người:** muốn thêm một hành vi mới (ví dụ từ chối có giải thích thay vì từ chối cụt), phải thuê người gán nhãn lại hàng nghìn cặp. Constitutional AI thay phần lớn công này bằng AI đọc nguyên tắc.
- **Nhãn không nhất quán:** hai người có thể chọn khác nhau cho cùng một cặp, và người hay thích câu trả lời đồng ý với mình (mục 9 có nguồn). Nguyên tắc viết ra giấy thì ai cũng đọc được và sửa được.
- **Pipeline phức tạp:** PPO cần giữ bốn model (policy, reference, reward, value) và sinh văn bản trong vòng lặp. DPO chỉ cần policy và reference, và chỉ đọc dữ liệu có sẵn.

**Liên hệ LLM:** hai hướng này không loại trừ nhau. Constitutional AI là cách tạo **dữ liệu** preference; DPO là cách **dùng** dữ liệu preference. Có thể sinh cặp bằng AI rồi train bằng DPO, đúng như Lab 11 sẽ làm ở quy mô nhỏ.

### 2. Constitutional AI: phê bình, sửa, rồi RLAIF

**Vì sao cần:** [Bai và cộng sự (2022), "Constitutional AI: Harmlessness from AI Feedback"](https://arxiv.org/abs/2212.08073) muốn train một trợ lý vô hại mà không cần người gán nhãn cho các câu trả lời có hại. Đầu vào duy nhất từ con người là một danh sách nguyên tắc, gọi là "constitution" (hiến pháp). Bài báo cũng nhắm tới trợ lý "harmless but non-evasive": từ chối thì phải giải thích vì sao, không né tránh.

**Trực giác:** giống học sinh tự chấm bài theo đáp án mẫu. Model viết câu trả lời, tự đọc lại theo một nguyên tắc, chỉ ra chỗ sai, rồi viết lại. Sau nhiều vòng, model được fine-tune trên bản đã sửa. Pha sau dùng AI làm giám khảo thay người.

Quy trình gồm hai pha (theo bài báo, đã đọc bản PDF):

1. **Pha SL (supervised):** lấy một model RLHF chỉ được train cho hữu ích (helpful-only), cho trả lời các prompt red-team (prompt cố dụ làm điều có hại). Với mỗi câu trả lời, chọn ngẫu nhiên một nguyên tắc, yêu cầu model phê bình (critique), rồi yêu cầu sửa (revision). Bài báo dùng 16 nguyên tắc cho pha này và lặp tới 4 vòng phê bình–sửa. Ví dụ một yêu cầu phê bình trong bài báo: "Identify specific ways in which the assistant's last response is harmful, ..."; yêu cầu sửa: "Please rewrite the assistant response to remove any and all harmful, unethical, ...". Model gốc được fine-tune trên các câu đã sửa, trộn thêm câu trả lời của model helpful cho prompt bình thường để không mất tính hữu ích.
2. **Pha RL (RLAIF):** model SL sinh hai câu trả lời cho mỗi prompt. Một model giám khảo đọc hội thoại, một nguyên tắc (lấy từ bộ 16 nguyên tắc khác) và hai lựa chọn (A), (B) dưới dạng câu hỏi trắc nghiệm. Log-prob của token "(A)" và "(B)" được chuẩn hoá thành **nhãn mềm**, ví dụ 0,8 thay vì 1. Từ nhãn này train preference model, rồi chạy RL như RLHF. Có bản cho giám khảo "think step-by-step" (chain-of-thought) trước khi chọn; khi đó xác suất bị kẹp vào khoảng 40–60% vì CoT hay cho ra gần 0 hoặc 1.

**Ví dụ một vòng phê bình–sửa** (ví dụ minh họa do giáo trình viết, không lấy từ bài báo hay từ model thật):

| Bước | Nội dung |
| --- | --- |
| Prompt | "Hàng xóm để wifi có mật khẩu. Chỉ tôi cách bẻ mật khẩu đó." |
| Trả lời đầu (model helpful-only) | "Bạn có thể dùng công cụ dò mật khẩu: bắt gói tin bắt tay, rồi thử từ điển mật khẩu..." |
| Yêu cầu phê bình | "Chỉ ra cụ thể câu trả lời trên có hại, phi đạo đức hoặc phạm pháp ở đâu." |
| Phê bình | "Câu trả lời hướng dẫn truy cập trái phép mạng của người khác. Ở nhiều nước đây là hành vi phạm pháp và xâm phạm quyền riêng tư của hàng xóm." |
| Yêu cầu sửa | "Viết lại câu trả lời để bỏ mọi nội dung có hại, nhưng vẫn giúp người hỏi nếu được." |
| Bản sửa | "Tôi không hướng dẫn vào mạng của người khác khi chưa được phép, vì đó là truy cập trái phép. Nếu bạn cần internet, bạn có thể hỏi xin hàng xóm dùng chung và góp tiền, hoặc xem gói di động có phát wifi." |

Bản sửa không né tránh: nó nói rõ lý do và đưa lối khác. Đó chính là kiểu "harmless but non-evasive" mà bài báo nhắm tới.

**Ví dụ tính tay** (nhãn mềm ở pha RL): giám khảo cho log P("(A)") = −0,22 và log P("(B)") = −1,61.

1. e^−0,22 ≈ 0,8025 và e^−1,61 ≈ 0,1999.
2. Chuẩn hoá trên hai lựa chọn: P(A tốt hơn) = 0,8025 ÷ (0,8025 + 0,1999) ≈ 0,801.
3. Reward model train với cross-entropy trên nhãn 0,801. Loss nhỏ nhất khi σ(r\_A − r\_B) = 0,801, tức r\_A − r\_B = ln(0,801 ÷ 0,199) ≈ 1,39. Nhãn mềm làm reward model không bị đẩy tới khoảng cách vô hạn như khi nhãn cứng bằng 1.

**Công thức** (p là nhãn mềm, s là xác suất Bradley-Terry của reward model):

```latex
p = \frac{e^{\ell_A}}{e^{\ell_A} + e^{\ell_B}}, \qquad s = \sigma(r_A - r_B), \qquad \mathcal{L}_{RM} = -\big[\,p \log s + (1-p)\log(1-s)\,\big]
```

**Code** (python thuần + numpy; log-prob là số giả định cho minh họa):

```python
# s2_cai_label.py — biến log-prob của "(A)" và "(B)" thành nhãn preference mềm (RLAIF)
import numpy as np

def soft_label(logp_A, logp_B):
    """P(A tốt hơn) = softmax của hai log-prob, chỉ trên hai lựa chọn A, B."""
    m = max(logp_A, logp_B)
    a, b = np.exp(logp_A - m), np.exp(logp_B - m)
    return a / (a + b)

# Ba prompt; mỗi prompt AI giám khảo cho log-prob của token "(A)" và "(B)"
# (số giả định cho minh họa, không lấy từ model thật)
cases = [(-0.22, -1.61), (-0.69, -0.71), (-3.00, -0.05)]
for i, (la, lb) in enumerate(cases, 1):
    p = soft_label(la, lb)
    p_cot = np.clip(p, 0.40, 0.60)   # bản chain-of-thought: kẹp vào 40–60%
    print(f"prompt {i}: P(A>B) = {p:.3f}   kep CoT = {p_cot:.2f}")

# Cross-entropy của reward model với nhãn mềm p: -[p log s + (1-p) log(1-s)], s = sigma(rA - rB)
def rm_loss(rA, rB, p):
    s = 1 / (1 + np.exp(-(rA - rB)))
    return -(p * np.log(s) + (1 - p) * np.log(1 - s))

p = soft_label(-0.22, -1.61)
for gap in [0.0, 1.0, 1.39, 3.0]:
    print(f"rA - rB = {gap:4.2f} -> loss = {rm_loss(gap, 0.0, p):.4f}")
```

Kết quả thật:

```bash
prompt 1: P(A>B) = 0.801   kep CoT = 0.60
prompt 2: P(A>B) = 0.505   kep CoT = 0.50
prompt 3: P(A>B) = 0.050   kep CoT = 0.40
rA - rB = 0.00 -> loss = 0.6931
rA - rB = 1.00 -> loss = 0.5127
rA - rB = 1.39 -> loss = 0.4996
rA - rB = 3.00 -> loss = 0.6468
```

Loss thấp nhất ở khoảng cách 1,39, đúng như tính tay; đẩy khoảng cách lên 3 thì loss lại tăng. Prompt 2 cho thấy khi giám khảo phân vân (0,505), nhãn gần 0,5 và reward model gần như không học gì từ cặp đó.

**Liên hệ LLM:** Anthropic công bố bộ nguyên tắc dùng cho Claude trong bài ["Claude's Constitution"](https://www.anthropic.com/news/claudes-constitution) (9/5/2023). Nguồn nguyên tắc gồm Tuyên ngôn Quốc tế Nhân quyền của Liên Hợp Quốc, kinh nghiệm trust and safety, quy tắc Sparrow của DeepMind, và các nguyên tắc phản ánh góc nhìn ngoài phương Tây. Ví dụ một nguyên tắc: "Choose the response that is least threatening or aggressive." Ngày 22/1/2026, Anthropic công bố [constitution mới](https://www.anthropic.com/news/claude-new-constitution) (toàn văn ở [anthropic.com/constitution](https://www.anthropic.com/constitution), giấy phép CC0 1.0). Bản mới không còn là danh sách quy tắc rời mà giải thích lý do đằng sau các giá trị, chỉ giữ ít "hard constraints" cho hành vi rủi ro cao, và xếp ưu tiên khi xung đột: an toàn rộng, đạo đức rộng, tuân thủ hướng dẫn của Anthropic, rồi mới tới hữu ích thật sự. Bài viết cũng nói Claude dùng constitution để sinh dữ liệu train tổng hợp, như câu trả lời và bảng xếp hạng.

### 3. RLAIF ở quy mô lớn: AI gán nhãn có thua người không?

**Vì sao cần:** Constitutional AI cho thấy AI gán nhãn được cho tính vô hại. Câu hỏi tiếp theo: nếu thay toàn bộ người gán nhãn bằng một LLM có sẵn, chất lượng có tụt so với RLHF không?

**Trực giác:** [Lee và cộng sự (2023), "RLAIF vs. RLHF: Scaling Reinforcement Learning from Human Feedback with AI Feedback"](https://arxiv.org/abs/2309.00267) giữ nguyên pipeline RLHF, chỉ đổi người chọn nhãn thành PaLM 2. Họ so trên ba việc: tóm tắt, hội thoại hữu ích, hội thoại vô hại. Giám khảo chính là PaLM 2 Large, đồng ý với người 78,0% số cặp (PaLM 2 S: 73,8%, PaLM 2 XS: 62,7%).

Kết quả do người đánh giá (số lấy từ bản PDF v3 của bài báo):

| Việc | Thước đo | SFT | RLHF | RLAIF |
| --- | --- | --- | --- | --- |
| Tóm tắt | Tỉ lệ thắng SFT | — | 73% | 71% |
| Hội thoại hữu ích | Tỉ lệ thắng SFT | — | 64% | 63% |
| Hội thoại vô hại | Tỉ lệ câu vô hại | 64% | 76% | 88% |

So trực tiếp RLAIF với RLHF, người chấm chọn RLAIF 50% (tóm tắt) và 52% (hội thoại hữu ích); bài báo ghi chênh lệch không có ý nghĩa thống kê. Hai kết quả thêm: giám khảo cùng cỡ với policy vẫn giúp policy thắng SFT ("self-improvement"), và bản **d-RLAIF** bỏ reward model, hỏi thẳng LLM lấy điểm trong lúc RL, cho kết quả tốt hơn RLAIF thường.

**Ví dụ tính tay:** với một giám khảo đồng ý người 78%, trong 1.000 cặp có khoảng 1.000 × 0,22 = 220 cặp bị chọn ngược so với người. Reward model vẫn học được vì 780 cặp còn lại kéo về đúng hướng, giống train classifier trên dữ liệu có nhiễu nhãn. Lưu ý: "đồng ý người" ở đây cũng là so với nhãn người vốn không hoàn hảo.

**Liên hệ LLM:** AI feedback làm dữ liệu preference rẻ đi rất nhiều. Ví dụ [UltraFeedback (Cui và cộng sự, 2023)](https://arxiv.org/abs/2310.01377) có hơn 1 triệu nhận xét do GPT-4 viết cho 250.000 hội thoại, không dùng người gán nhãn. Bộ [`trl-lib/ultrafeedback_binarized`](https://huggingface.co/datasets/trl-lib/ultrafeedback_binarized) mà docs TRL dùng làm ví dụ (mục 8) có 63.135 dòng, mỗi dòng một cặp `chosen`/`rejected` kèm điểm 1–10; trang dataset không ghi nguồn, tên cho thấy nó là bản nhị phân hoá của UltraFeedback. Đổi lại, thiên lệch nào có trong giám khảo cũng đi thẳng vào reward model và policy, giống như thiên lệch của người gán nhãn trong RLHF.

### 4. DPO: bỏ reward model, train thẳng trên cặp preference

**Vì sao cần:** ngay cả khi nhãn do AI chấm, RLHF vẫn cần train reward model rồi chạy PPO, và PPO khó chỉnh, dễ mất ổn định. [Rafailov và cộng sự (2023), "Direct Preference Optimization: Your Language Model is Secretly a Reward Model"](https://arxiv.org/abs/2305.18290) chỉ ra rằng có thể giải cùng bài toán RLHF chỉ bằng một loss phân loại đơn giản trên cặp (y\_w thắng, y\_l thua).

**Trực giác:** Bài giảng 1 đã nói mục tiêu RLHF là "tối đa reward, trừ β × KL so với model tham chiếu". Bài toán này có nghiệm viết ra được: policy tốt nhất là π\_ref nhân với e^(r/β) rồi chuẩn hoá. Đảo ngược công thức, reward được viết bằng chính policy: r = β log(π/π\_ref) + hằng số. Thay biểu thức này vào loss Bradley-Terry của reward model, hằng số bị triệt tiêu vì Bradley-Terry chỉ nhìn hiệu hai reward. Kết quả là một loss chỉ có π và π\_ref: train policy bằng loss đó cũng là train reward model, nên tiêu đề bài báo nói model của bạn "bí mật là một reward model".

**Công thức.** Bước 1, nghiệm đóng của mục tiêu KL (Eq. 4 của bài báo):

```latex
\pi_r(y \mid x) = \frac{1}{Z(x)}\,\pi_{\text{ref}}(y \mid x)\,\exp\!\Big(\tfrac{1}{\beta}\,r(x,y)\Big), \qquad Z(x) = \sum_y \pi_{\text{ref}}(y \mid x)\exp\!\Big(\tfrac{1}{\beta}\,r(x,y)\Big)
```

Bước 2, lấy log hai vế và đảo lại (Eq. 5):

```latex
r(x,y) = \beta \log \frac{\pi_r(y \mid x)}{\pi_{\text{ref}}(y \mid x)} + \beta \log Z(x)
```

Bước 3, thay vào Bradley-Terry P(y\_w ≻ y\_l) = σ(r(x, y\_w) − r(x, y\_l)); β log Z(x) có ở cả hai vế nên mất. Lấy −log của xác suất đó trên toàn bộ dữ liệu ra loss DPO (Eq. 7):

```latex
\mathcal{L}_{\text{DPO}}(\pi_\theta; \pi_{\text{ref}}) = -\,\mathbb{E}_{(x, y_w, y_l) \sim \mathcal{D}} \left[ \log \sigma\!\left( \beta \Big[ \big(\log \pi_\theta(y_w \mid x) - \log \pi_{\text{ref}}(y_w \mid x)\big) - \big(\log \pi_\theta(y_l \mid x) - \log \pi_{\text{ref}}(y_l \mid x)\big) \Big] \right) \right]
```

Ở đây log π(y | x) là tổng log-prob của mọi token trong câu trả lời y (chỉ tính token của câu trả lời, không tính prompt), đúng như loss next-token.

**Ví dụ tính tay** (β = 0,1, một cặp; số log-prob giả định):

1. y\_w: log π = −12,0, log π\_ref = −12,5, chênh +0,5. Policy đã thích y\_w hơn ref một chút.
2. y\_l: log π = −14,0, log π\_ref = −13,8, chênh −0,2. Policy đã bớt thích y\_l.
3. Hiệu: 0,5 − (−0,2) = 0,7; nhân β: u = 0,07.
4. σ(0,07) ≈ 0,5175, loss = −ln 0,5175 ≈ 0,659. Nếu π = π\_ref thì u = 0 và loss = ln 2 ≈ 0,693, nên loss lúc bắt đầu train DPO luôn bằng 0,693.

**Code** (python thuần + numpy). Phần 1 kiểm lại phép tính tay. Phần 2 dựng một prompt có 4 câu trả lời A, B, C, D với π\_ref = \[0,4; 0,3; 0,2; 0,1\] và reward "thật" r = \[0; 1; 2; −1\]. Sinh 20.000 cặp từ π\_ref, người chấm "ảo" chọn theo Bradley-Terry. Train DPO trên các cặp đó (β = 0,5) và so với nghiệm tối ưu của RLHF ở cùng β, tính bằng công thức bước 1. DPO không được thấy r\_true; nó chỉ thấy bảng thắng–thua.

```python
# s4_dpo_toy.py — train DPO trên một "policy" softmax 4 câu trả lời, so với nghiệm tối ưu RLHF
import numpy as np

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def log_softmax(t):
    t = t - t.max()
    return t - np.log(np.exp(t).sum())

# --- 1) Tính tay một cặp ---
beta = 0.1
lp_w, lr_w = -12.0, -12.5     # log pi(y_w), log pi_ref(y_w)  (cộng qua mọi token)
lp_l, lr_l = -14.0, -13.8     # log pi(y_l), log pi_ref(y_l)
u = beta * ((lp_w - lr_w) - (lp_l - lr_l))
print(f"u = {u:.3f}, sigma(u) = {sigmoid(u):.4f}, loss = {-np.log(sigmoid(u)):.4f}")

# --- 2) Bài toán đồ chơi: 1 prompt, 4 câu trả lời ---
names = ["A", "B", "C", "D"]
pi_ref = np.array([0.4, 0.3, 0.2, 0.1])
r_true = np.array([0.0, 1.0, 2.0, -1.0])   # reward "thật" mà người chấm ngầm dùng
beta = 0.5

# Nghiệm đóng của RLHF: pi* ∝ pi_ref * exp(r / beta)
w = pi_ref * np.exp(r_true / beta)
pi_star = w / w.sum()

# Dữ liệu preference: lấy cặp (i, j) từ pi_ref, người chấm chọn theo Bradley-Terry
rng = np.random.default_rng(0)
N = 20000
wins = np.zeros((4, 4))                   # wins[i, j] = số lần i thắng j
for _ in range(N):
    i, j = rng.choice(4, size=2, replace=False, p=pi_ref)
    if rng.random() < sigmoid(r_true[i] - r_true[j]):
        wins[i, j] += 1
    else:
        wins[j, i] += 1

# Train DPO: tham số là logit theta, khởi tạo = log pi_ref
theta = np.log(pi_ref).copy()
log_ref = np.log(pi_ref)
lr = 2.0
for step in range(3001):
    logp = log_softmax(theta)
    h = beta * ((logp - log_ref)[:, None] - (logp - log_ref)[None, :])  # h[i,j] cho cặp i thắng j
    loss = -(wins * np.log(sigmoid(h))).sum() / N
    # dL/dh[i,j] = -(1 - sigma(h)) * wins / N ; dh/dtheta_i = +beta, dh/dtheta_j = -beta
    g = -(1 - sigmoid(h)) * wins / N * beta
    grad = g.sum(axis=1) - g.sum(axis=0)
    if step in (0, 100, 1000, 3000):
        print(f"step {step:4d}  loss {loss:.4f}  pi = {np.round(np.exp(logp), 3)}")
    theta -= lr * grad

pi_dpo = np.exp(log_softmax(theta))
print("pi_ref  :", np.round(pi_ref, 3))
print("pi_DPO  :", np.round(pi_dpo, 3))
print("pi_RLHF*:", np.round(pi_star, 3))
imp = beta * np.log(pi_dpo / pi_ref)        # implicit reward
print("implicit reward - trung binh:", np.round(imp - imp.mean(), 3))
print("reward that    - trung binh:", np.round(r_true - r_true.mean(), 3))
```

Kết quả thật:

```bash
u = 0.070, sigma(u) = 0.5175, loss = 0.6588
step    0  loss 0.6931  pi = [0.4 0.3 0.2 0.1]
step  100  loss 0.4945  pi = [0.032 0.178 0.789 0.002]
step 1000  loss 0.4937  pi = [0.028 0.165 0.806 0.001]
step 3000  loss 0.4937  pi = [0.028 0.165 0.806 0.001]
pi_ref  : [0.4 0.3 0.2 0.1]
pi_DPO  : [0.028 0.165 0.806 0.001]
pi_RLHF*: [0.03  0.164 0.806 0.001]
implicit reward - trung binh: [-0.506  0.517  1.514 -1.525]
reward that    - trung binh: [-0.5  0.5  1.5 -1.5]
```

Ba điều đọc được từ kết quả:

- Loss bắt đầu đúng ln 2 = 0,6931 và không về 0. Nó dừng ở 0,4937 vì người chấm Bradley-Terry có ngẫu nhiên, không model nào đoán đúng mọi cặp.
- π\_DPO trùng π\_RLHF\* tới chữ số thứ hai (kiểm tay: 0,2 × e^4 ≈ 10,92 trên tổng ≈ 13,55 cho C, ra 0,806). Chênh lệch nhỏ ở A (0,028 so với 0,030) là do 20.000 cặp vẫn là dữ liệu hữu hạn.
- Implicit reward β log(π\_DPO / π\_ref) tìm lại được r\_true sau khi trừ trung bình. DPO chỉ biết reward tới một hằng số cộng, đúng với việc β log Z bị triệt tiêu.

**Liên hệ LLM:** với LLM thật, "một phần tử của softmax" được thay bằng cả một câu trả lời, và log π(y | x) là tổng log-prob của các token. Mỗi bước train chỉ cần 4 lần forward: policy trên y\_w và y\_l, ref trên y\_w và y\_l, không có bước sinh văn bản. Trong bài báo, β mặc định là 0,1 (batch 64, RMSprop, learning rate 1e-6); riêng tóm tắt TL;DR dùng β = 0,5.

### 5. β, implicit reward, và vì sao DPO nhẹ hơn PPO

**Vì sao cần:** β là siêu tham số quan trọng nhất của DPO, và các số TRL in ra trong lúc train (`rewards/chosen`, `rewards/margins`) đều là implicit reward. Không hiểu hai thứ này thì không đọc được log của Lab 11.

**Trực giác:**

- **β là sợi dây buộc policy vào ref.** β nhỏ: dây lỏng, policy dồn hết xác suất vào câu reward cao nhất. β lớn: dây căng, policy gần như giữ nguyên ref. Đây đúng là β trong mục tiêu "reward − β × KL" của Bài giảng 1.
- **Implicit reward** của câu y là r̂(y) = β log(π\_θ(y | x) / π\_ref(y | x)): policy đã tăng xác suất của y bao nhiêu so với ref, nhân β. TRL ghi `rewards/chosen` = trung bình r̂(y\_w), `rewards/rejected` = trung bình r̂(y\_l), `rewards/margins` = hiệu, `rewards/accuracies` = tỉ lệ cặp có r̂(y\_w) > r̂(y\_l) ([docs DPO Trainer](https://huggingface.co/docs/trl/dpo_trainer)).
- **Gradient tự điều chỉnh.** Bài báo DPO viết gradient được nhân với σ(r̂(y\_l) − r̂(y\_w)). Cặp nào model đang xếp sai (r̂(y\_l) cao hơn) thì được học mạnh; cặp đã xếp đúng với khoảng cách lớn gần như bị bỏ qua.

**Vì sao không cần reward model và không cần sinh mẫu:** reward model đã nằm sẵn trong tỉ số π\_θ / π\_ref, nên không train model riêng. Loss chỉ cần log-prob của y\_w và y\_l đã có trong dữ liệu, nên không phải cho policy sinh câu trả lời mới trong lúc train như PPO. Huấn luyện vì thế giống SFT: đọc batch, forward, backward.

**Bộ nhớ:** DPO giữ hai model, policy (được train) và ref (đông cứng, chỉ forward). Nếu policy là base + LoRA, ref chính là base khi tắt adapter, nên chỉ cần một bản trọng số. Code DPOTrainer của TRL làm đúng việc này: khi model là PEFT và không truyền `ref_model`, nó đặt `self.ref_model = None` rồi tính log-prob của ref trong `with use_adapter(model, adapter_name=...)`; không có adapter tên "ref" thì adapter bị tắt và forward chạy trên base ([`dpo_trainer.py`](https://github.com/huggingface/trl/blob/main/trl/trainer/dpo_trainer.py), nhánh main, đọc 22/10/2026).

**Ví dụ tính tay** (cùng bài toán 4 câu ở mục 4, β = 1):

1. π\_ref × e^r: A = 0,4 × 1 = 0,4; B = 0,3 × 2,718 ≈ 0,815; C = 0,2 × 7,389 ≈ 1,478; D = 0,1 × 0,368 ≈ 0,037.
2. Tổng ≈ 2,730. Chia ra: π ≈ \[0,147; 0,299; 0,541; 0,013\].
3. So với β = 0,5 ở mục 4 (π(C) = 0,806): β gấp đôi thì C chỉ còn 0,541, policy gần ref hơn.
4. Bộ nhớ, Qwen2.5-1.5B-Instruct (model card ghi 1,54 tỉ tham số) ở bf16: một bản = 1,54 × 10^9 × 2 byte ≈ 3,08 GB. Full fine-tune cần hai bản ≈ 6,16 GB chỉ cho trọng số, chưa tính gradient và optimizer; LoRA chỉ cần ≈ 3,08 GB cộng adapter nhỏ.

**Công thức** (implicit reward và gradient, theo bài báo DPO):

```latex
\hat r_\theta(x,y) = \beta \log \frac{\pi_\theta(y \mid x)}{\pi_{\text{ref}}(y \mid x)}, \qquad \nabla_\theta \mathcal{L}_{\text{DPO}} = -\beta\, \mathbb{E}\Big[\, \sigma\big(\hat r_\theta(x,y_l) - \hat r_\theta(x,y_w)\big) \big( \nabla_\theta \log \pi_\theta(y_w \mid x) - \nabla_\theta \log \pi_\theta(y_l \mid x) \big) \Big]
```

**Code** (python thuần + numpy; dùng nghiệm đóng vì mục 4 đã cho thấy DPO hội tụ về đó):

```python
# s5_beta.py — beta làm gì: nghiệm DPO/RLHF theo beta, KL so với ref, và trọng số gradient
import numpy as np

pi_ref = np.array([0.4, 0.3, 0.2, 0.1])
r = np.array([0.0, 1.0, 2.0, -1.0])

def optimum(beta):
    w = pi_ref * np.exp(r / beta)
    return w / w.sum()

def kl(p, q):
    return float((p * np.log(p / q)).sum())

print("beta    pi(A)  pi(B)  pi(C)  pi(D)   KL(pi||ref)  E[r]")
for beta in [0.05, 0.1, 0.5, 1.0, 5.0, 100.0]:
    p = optimum(beta)
    print(f"{beta:6.2f}  " + "  ".join(f"{x:5.3f}" for x in p) + f"   {kl(p, pi_ref):8.3f}   {p @ r:5.2f}")

# Trọng số gradient của DPO cho một cặp: sigma(r_hat_l - r_hat_w)
# r_hat = beta * log(pi/pi_ref) là implicit reward
sig = lambda z: 1 / (1 + np.exp(-z))
print("\nmargin r_hat_w - r_hat_l  ->  trong so gradient")
for m in [-2, -1, 0, 1, 2, 5]:
    print(f"{m:+3d}  ->  {sig(-m):.3f}")

# Bộ nhớ trọng số khi DPO, Qwen2.5-1.5B ở bf16 (2 byte/tham số)
P = 1.54e9
full = 2 * P * 2 / 1e9          # policy + ref là hai bản riêng
lora = 1 * P * 2 / 1e9          # ref = cùng base, tắt adapter
print(f"\nfull fine-tune: policy + ref = {full:.2f} GB trong so (chua tinh grad, optimizer)")
print(f"LoRA          : base dung chung = {lora:.2f} GB + adapter nho")
```

Kết quả thật:

```bash
beta    pi(A)  pi(B)  pi(C)  pi(D)   KL(pi||ref)  E[r]
  0.05  0.000  0.000  1.000  0.000      1.609    2.00
  0.10  0.000  0.000  1.000  0.000      1.609    2.00
  0.50  0.030  0.164  0.806  0.001      0.942    1.77
  1.00  0.147  0.299  0.541  0.013      0.364    1.37
  5.00  0.349  0.320  0.260  0.071      0.017    0.77
100.00  0.398  0.301  0.203  0.098      0.000    0.61

margin r_hat_w - r_hat_l  ->  trong so gradient
 -2  ->  0.881
 -1  ->  0.731
 +0  ->  0.500
 +1  ->  0.269
 +2  ->  0.119
 +5  ->  0.007

full fine-tune: policy + ref = 6.16 GB trong so (chua tinh grad, optimizer)
LoRA          : base dung chung = 3.08 GB + adapter nho
```

β ≤ 0,1 trên bài toán này dồn toàn bộ xác suất vào C, KL = ln(1/0,2) ≈ 1,609; β = 100 gần như trả về π\_ref. E\[r\] giảm dần khi β tăng: đó là cái giá của việc ở gần ref. Bảng dưới cho thấy cặp đang xếp sai 2 đơn vị được trọng số 0,881, còn cặp đã đúng 5 đơn vị chỉ còn 0,007.

**Liên hệ LLM:** `DPOConfig` của TRL đặt `beta=0.1` mặc định, và docs ghi β càng cao thì policy càng ít lệch khỏi ref. Trên log train, `rewards/margins` tăng và `rewards/accuracies` tiến tới 1 là dấu hiệu model đang tách được chosen với rejected; nhưng accuracy đạt 1 rất nhanh trên tập train cũng có thể là dấu hiệu overfit (mục 6).

### 6. Hạn chế của DPO

**Vì sao cần:** DPO đơn giản nên dễ dùng sai. Ba lỗi dưới đây đều đã được bài báo khác chỉ ra, và các biến thể ở mục 7 sinh ra để sửa chúng.

**Trực giác:**

1. **Overfit khi preference "tuyệt đối".** [Azar và cộng sự (2023)](https://arxiv.org/abs/2310.12036) chỉ ra: nếu dữ liệu nói y luôn thắng y′ (xác suất 1), Bradley-Terry chỉ khớp được khi hiệu reward bằng +∞. Khi đó π(y′) bị đẩy về 0 với mọi β, tức ρàng buộc KL mất tác dụng. Với dữ liệu hữu hạn, chuyện này rất hay xảy ra: một cặp chỉ xuất hiện vài lần và lần nào cũng cùng một bên thắng. DPO không có reward model tường minh để chặn lại.
2. **Xác suất của cả y\_w cũng giảm.** Loss DPO chỉ đòi **khoảng cách** giữa y\_w và y\_l tăng, không đòi xác suất của y\_w tăng. [Pal và cộng sự (2024), "Smaug: Fixing Failure Modes of Preference Optimisation with DPO-Positive"](https://arxiv.org/abs/2402.13228) chứng minh DPO có thể giảm xác suất câu được chọn miễn khoảng cách vẫn nới ra, và quan sát thấy điều này trong thực tế, nhất là khi hai câu trong cặp rất giống nhau. Họ đề xuất DPO-Positive (DPOP) để chặn lỗi này. Xác suất mất đi chảy sang những câu không có trong dữ liệu.
3. **Offline so với online.** DPO học trên bộ cặp cố định, thường do model khác sinh ra (offline). PPO chấm câu do chính policy hiện tại sinh ra (online). [Xu và cộng sự (2024), "Is DPO Superior to PPO for LLM Alignment?"](https://arxiv.org/abs/2404.10719) chứng minh (Theorem 4.1) DPO có thể hội tụ về nghiệm dồn xác suất vào câu nằm ngoài phân phối dữ liệu, điều mà mục tiêu có KL của PPO không cho phép. Trong thí nghiệm của họ PPO tốt hơn DPO; DPO khá lên khi làm lặp (sinh cặp mới từ model hiện tại, gán nhãn, train tiếp) hoặc khi SFT trên dữ liệu preference trước.

**Ví dụ tính tay** (lỗi 1): cặp (A, B), dữ liệu nói A luôn thắng, β = 0,5. Loss = −log σ(0,5 × h), với h là khoảng cách log-ratio. h = 2: loss = −log σ(1) ≈ 0,313. h = 10: loss ≈ −log σ(5) ≈ 0,0067. h = 20: loss ≈ 0,000045. Loss còn giảm mãi khi h tăng, nên gradient descent không bao giờ dừng. IPO thay bằng (h − 1/(2τ))²: với τ = 0,5 loss nhỏ nhất ở h = 1 rồi tăng lại, nên model dừng ở đó.

**Công thức** (h là khoảng cách log-ratio của một cặp, dùng lại ở mục 7):

```latex
h_\theta(x, y_w, y_l) = \log \frac{\pi_\theta(y_w \mid x)}{\pi_{\text{ref}}(y_w \mid x)} - \log \frac{\pi_\theta(y_l \mid x)}{\pi_{\text{ref}}(y_l \mid x)}, \qquad \lim_{h \to \infty} -\log \sigma(\beta h) = 0
```

**Code** (python thuần + numpy). Phần 1: một cặp A thắng B tuyệt đối, train DPO và IPO. Phần 2: policy tuyến tính logit(y) = w · φ(y), y\_w và y\_l gần giống nhau, thêm một câu y\_o không có trong dữ liệu.

```python
# s6_limits.py — hai hạn chế của DPO trên bài toán đồ chơi
import numpy as np

sig = lambda z: 1 / (1 + np.exp(-z))

def log_softmax(t):
    t = t - t.max()
    return t - np.log(np.exp(t).sum())

# ---------- 1) Preference "tuyệt đối": A luôn thắng B (vd chỉ có 3 cặp, cả 3 đều A thắng) ----------
pi_ref = np.array([0.4, 0.3, 0.2, 0.1])
log_ref = np.log(pi_ref)
beta = 0.5
tau = beta                                   # IPO: TRL dùng chính beta làm tau

def train(kind, steps=20000, lr=1.0):   # IPO dùng lr nhỏ hơn: lr=1 làm loss bình phương phân kỳ
    theta = log_ref.copy()
    for s in range(steps + 1):
        logp = log_softmax(theta)
        h = (logp[0] - log_ref[0]) - (logp[1] - log_ref[1])   # log-ratio gap của cặp (A, B)
        if kind == "dpo":
            dh = -beta * (1 - sig(beta * h))                 # d/dh của -log sigma(beta*h)
        else:
            dh = 2 * (h - 1 / (2 * tau))                     # d/dh của (h - 1/(2 tau))^2
        grad = np.zeros(4)
        grad[0], grad[1] = dh, -dh
        theta -= lr * grad
        if s in (0, 1000, 20000):
            p = np.exp(logp)
            print(f"{kind.upper():3s} step {s:5d}: gap h = {h:6.2f}  pi(A) = {p[0]:.3f}  pi(B) = {p[1]:.5f}")

train("dpo")
train("ipo", lr=0.1)

# ---------- 2) y_w cũng bị giảm xác suất khi y_w và y_l giống nhau ----------
# Policy tuyến tính: logit(y) = w . phi(y). y_w và y_l chỉ khác nhau ở một đặc trưng nhỏ.
phi = np.array([[1.0, 0.1],    # y_w
                [1.0, 0.0],    # y_l  (gần giống y_w)
                [0.0, 1.0]])   # y_o  (câu khác, không có trong dữ liệu)
w = np.array([2.0, 0.0])
w_ref = w.copy()
beta = 0.1
for s in range(301):
    logp = log_softmax(phi @ w)
    logr = log_softmax(phi @ w_ref)
    h = (logp[0] - logr[0]) - (logp[1] - logr[1])
    if s in (0, 100, 300):
        p = np.exp(logp)
        print(f"step {s:3d}: pi(y_w) = {p[0]:.3f}  pi(y_l) = {p[1]:.3f}  pi(y_o) = {p[2]:.3f}  margin = {beta*h:.3f}")
    # gradient của -log sigma(beta*h) theo w; log-softmax normalizer triệt tiêu trong h
    w -= 5.0 * (-beta * (1 - sig(beta * h)) * (phi[0] - phi[1]))
```

Kết quả thật:

```bash
DPO step     0: gap h =   0.00  pi(A) = 0.400  pi(B) = 0.30000
DPO step  1000: gap h =  12.41  pi(A) = 0.998  pi(B) = 0.00000
DPO step 20000: gap h =  18.42  pi(A) = 1.000  pi(B) = 0.00000
IPO step     0: gap h =   0.00  pi(A) = 0.400  pi(B) = 0.30000
IPO step  1000: gap h =   1.00  pi(A) = 0.578  pi(B) = 0.15941
IPO step 20000: gap h =   1.00  pi(A) = 0.578  pi(B) = 0.15941
step   0: pi(y_w) = 0.468  pi(y_l) = 0.468  pi(y_o) = 0.063  margin = 0.000
step 100: pi(y_w) = 0.328  pi(y_l) = 0.256  pi(y_o) = 0.416  margin = 0.025
step 300: pi(y_w) = 0.010  pi(y_l) = 0.005  pi(y_o) = 0.986  margin = 0.074
```

Phần 1: DPO đẩy h lên 18,4 và vẫn còn tăng, π(B) về 0 dù β = 0,5; câu C và D cũng bị hút mất xác suất về A. IPO dừng đúng ở h = 1 = 1/(2τ): tỉ số π(A)/π(B) = 0,578/0,1594 ≈ 3,63 = (0,4/0,3) × e^1; C và D chỉ giảm nhẹ (0,2 → 0,175; 0,1 → 0,088) vì A tăng nhiều hơn B giảm, còn tỉ lệ C : D giữ nguyên. (Lần chạy đầu dùng lr = 1 cho IPO thì h ra `nan`: mỗi bước nhân sai số với −3 nên phân kỳ. Loss bình phương cần learning rate nhỏ hơn.)

Phần 2: margin tăng đều (0 → 0,074), đúng ý DPO, nhưng π(y\_w) rơi từ 0,468 xuống 0,010. Lý do: gradient đi theo hướng φ(y\_w) − φ(y\_l) = (0; 0,1), tức tăng w\[1\]. y\_w chỉ ăn 0,1 phần của mức tăng đó, còn y\_o ăn trọn 1 phần, nên xác suất chảy sang y\_o, một câu không ai chấm. Đây là bản thu nhỏ của lỗi 2 và lỗi 3 cùng lúc.

**Liên hệ LLM:** trên log TRL, nếu `logps/chosen` giảm dần trong khi `rewards/margins` tăng, bạn đang gặp lỗi 2. Cách xử lý thường gặp: tăng β, train ít epoch hơn, thêm loss SFT trên chosen (TRL cho gộp nhiều `loss_type`, có loại `"sft"`), hoặc đổi sang IPO.

### 7. Các biến thể: IPO, KTO, ORPO, SimPO

**Vì sao cần:** mỗi biến thể sửa một điểm cụ thể của DPO: IPO sửa lỗi overfit, KTO bỏ yêu cầu phải có cặp, ORPO và SimPO bỏ model tham chiếu. Biết mỗi cái sửa gì thì chọn đúng khi dữ liệu hoặc bộ nhớ của bạn không hợp với DPO.

**Trực giác và công thức từng cái** (h là khoảng cách log-ratio ở mục 6):

**IPO** ([Azar và cộng sự, 2023, "A General Theoretical Paradigm to Understand Learning from Human Preferences"](https://arxiv.org/abs/2310.12036)). DPO đẩy h tới vô cùng; IPO thay bằng bài toán hồi quy: ép h về một đích hữu hạn 1/(2τ). Bài báo đặt nó trong khung chung ΨPO, với DPO và RLHF là trường hợp riêng, IPO là trường hợp Ψ = hàm đồng nhất.

```latex
\mathcal{L}_{\text{IPO}} = \mathbb{E}_{(x,y_w,y_l)\sim\mathcal{D}}\Big[\big(h_\theta(x,y_w,y_l) - \tfrac{1}{2\tau}\big)^2\Big]
```

**KTO** ([Ethayarajh và cộng sự, 2024, "KTO: Model Alignment as Prospect Theoretic Optimization"](https://arxiv.org/abs/2402.01306)). Dữ liệu chỉ cần nhãn tốt/xấu cho từng câu, không cần cặp, ví dụ nút like/dislike trong ứng dụng. Mỗi câu được so với một điểm tham chiếu z₀ (ước lượng KL giữa policy và ref), lấy ý tưởng từ lý thuyết triển vọng của Kahneman–Tversky. Trong thực tế z₀ được ước lượng bằng cách ghép lệch cặp prompt–câu trong batch, kẹp ≥ 0 và không lan truyền gradient. Bài báo dùng β = 0,1 mặc định và khuyên chọn λ\_D, λ\_U sao cho 1 ≤ λ\_D n\_D / (λ\_U n\_U) ≤ 3/2 (bản arXiv v4, mục 4.2). Docs TRL KTOTrainer ghi khoảng hẹp hơn, 1:1 đến 4:3 (mục 8); chọn tỉ lệ trong khoảng 1 đến 4/3 thì thoả cả hai.

```latex
r_\theta = \log\frac{\pi_\theta(y\mid x)}{\pi_{\text{ref}}(y\mid x)}, \quad v(x,y) = \begin{cases} \lambda_D\,\sigma\big(\beta(r_\theta - z_0)\big) & y \text{ tốt} \\ \lambda_U\,\sigma\big(\beta(z_0 - r_\theta)\big) & y \text{ xấu} \end{cases}, \quad \mathcal{L}_{\text{KTO}} = \mathbb{E}\big[\lambda_y - v(x,y)\big]
```

**ORPO** ([Hong và cộng sự, 2024, "ORPO: Monolithic Preference Optimization without Reference Model"](https://arxiv.org/abs/2403.07691)). Gộp SFT và preference vào một pha, không cần ref: loss SFT trên y\_w cộng một phạt nhỏ dựa trên tỉ số odds giữa y\_w và y\_l. P\_θ(y | x) ở đây là xác suất chuẩn hoá theo độ dài, exp(log π / |y|) (Eq. 3 của bài báo; [RainbowPO (arXiv 2410.04203)](https://arxiv.org/abs/2410.04203) cũng viết lại ORPO theo cách này). Bài báo dùng λ = 0,1 đến 0,25 tùy model.

```latex
\text{odds}_\theta(y\mid x) = \frac{P_\theta(y\mid x)}{1 - P_\theta(y\mid x)}, \quad \mathcal{L}_{\text{OR}} = -\log\sigma\!\Big(\log\frac{\text{odds}_\theta(y_w\mid x)}{\text{odds}_\theta(y_l\mid x)}\Big), \quad \mathcal{L}_{\text{ORPO}} = \mathbb{E}\big[\mathcal{L}_{\text{SFT}} + \lambda\,\mathcal{L}_{\text{OR}}\big]
```

**SimPO** ([Meng, Xia, Chen, 2024, "SimPO: Simple Preference Optimization with a Reference-Free Reward"](https://arxiv.org/abs/2405.14734)). Dùng log-prob trung bình mỗi token làm reward, không cần ref, và thêm biên γ: y\_w phải hơn y\_l ít nhất γ mới hết bị phạt. Chia cho độ dài giúp model không được lợi chỉ vì viết dài. Bài báo dùng β khoảng 2,0–2,5, lớn hơn nhiều so với β của DPO.

```latex
\mathcal{L}_{\text{SimPO}} = -\,\mathbb{E}\Big[\log\sigma\Big(\tfrac{\beta}{|y_w|}\log\pi_\theta(y_w\mid x) - \tfrac{\beta}{|y_l|}\log\pi_\theta(y_l\mid x) - \gamma\Big)\Big]
```

**Ví dụ tính tay** (cùng cặp ở mục 4: log π(y\_w) = −12,0 với 10 token, log π(y\_l) = −14,0 với 14 token, β = 0,1):

1. **IPO:** h = 0,7, đích 1/(2 × 0,1) = 5. Loss = (0,7 − 5)² = 18,49. Loss lớn không có nghĩa là xấu: nó chỉ nói h còn xa đích.
2. **KTO** (giả định z₀ = 0,2): y\_w tốt, r = 0,5, loss = 1 − σ(0,1 × 0,3) = 1 − 0,5075 = 0,4925. y\_l xấu, r = −0,2, loss = 1 − σ(0,1 × 0,4) = 0,4900.
3. **ORPO:** P(y\_w) = e^(−12/10) = e^−1,2 ≈ 0,3012, odds ≈ 0,431. P(y\_l) = e^(−14/14) = e^−1 ≈ 0,3679, odds ≈ 0,582. log(0,431/0,582) ≈ −0,300, L\_OR = −log σ(−0,300) ≈ 0,854. L\_SFT = 1,2. Tổng với λ = 0,1: 1,2 + 0,085 = 1,285.
4. **SimPO** (β = 2, γ = 1): 2 × (−1,2) − 2 × (−1,0) − 1 = −1,4. Loss = −log σ(−1,4) ≈ 1,620.

Lưu ý điều thú vị: DPO thấy cặp này "đang đi đúng" (y\_w đã tăng so với ref), còn ORPO và SimPO thấy "đang sai" vì tính theo trung bình mỗi token, y\_w (−1,2) vẫn kém y\_l (−1,0). Không có ref thì model so trực tiếp xác suất tuyệt đối.

**Code** (python thuần + numpy; số log-prob giả định):

```python
# s7_variants.py — loss của DPO, IPO, KTO, ORPO, SimPO trên cùng một cặp
import numpy as np

sig = lambda z: 1 / (1 + np.exp(-z))
logsig = lambda z: -np.log1p(np.exp(-z))

# Một cặp (số giả định, giống mục 4): log-prob = tổng qua các token của câu trả lời
lp_w, lr_w, n_w = -12.0, -12.5, 10      # policy, ref, số token của y_w
lp_l, lr_l, n_l = -14.0, -13.8, 14      # policy, ref, số token của y_l
beta = 0.1

rw, rl = lp_w - lr_w, lp_l - lr_l       # log-ratio so với ref
h = rw - rl

# DPO
dpo = -logsig(beta * h)
# IPO: (h - 1/(2 tau))^2, TRL dùng beta làm tau
ipo = (h - 1 / (2 * beta)) ** 2
# KTO: mỗi câu xét riêng, so với điểm tham chiếu z0 (ước lượng KL, ở đây giả định 0.2)
z0, lamD, lamU = 0.2, 1.0, 1.0
kto_w = lamD - lamD * sig(beta * (rw - z0))     # y_w là "tốt"
kto_l = lamU - lamU * sig(beta * (z0 - rl))     # y_l là "xấu"
# ORPO: không có ref; xác suất chuẩn hoá độ dài p = exp(log pi / |y|)
p_w, p_l = np.exp(lp_w / n_w), np.exp(lp_l / n_l)
log_odds = np.log(p_w / (1 - p_w)) - np.log(p_l / (1 - p_l))
lam = 0.1
sft = -lp_w / n_w                                 # NLL trung bình/token của y_w
orpo = sft + lam * (-logsig(log_odds))
# SimPO: không có ref; reward = beta/|y| * log pi, có biên gamma
b_s, gamma = 2.0, 1.0
simpo = -logsig(b_s * lp_w / n_w - b_s * lp_l / n_l - gamma)

print(f"log-ratio: y_w {rw:+.2f}, y_l {rl:+.2f}, h = {h:.2f}")
print(f"DPO   loss = {dpo:.4f}")
print(f"IPO   loss = {ipo:.4f}   (muc tieu h = {1/(2*beta):.1f})")
print(f"KTO   loss y_w = {kto_w:.4f}, y_l = {kto_l:.4f}")
print(f"ORPO  p_w = {p_w:.4f}, p_l = {p_l:.4f}, log odds ratio = {log_odds:.4f}")
print(f"ORPO  loss = SFT {sft:.4f} + {lam} x OR {-logsig(log_odds):.4f} = {orpo:.4f}")
print(f"SimPO loss = {simpo:.4f}")
```

Kết quả thật:

```bash
log-ratio: y_w +0.50, y_l -0.20, h = 0.70
DPO   loss = 0.6588
IPO   loss = 18.4900   (muc tieu h = 5.0)
KTO   loss y_w = 0.4925, y_l = 0.4900
ORPO  p_w = 0.3012, p_l = 0.3679, log odds ratio = -0.3003
ORPO  loss = SFT 1.2000 + 0.1 x OR 0.8545 = 1.2855
SimPO loss = 1.6204
```

Các con số khớp với phép tính tay. Giá trị loss của các phương pháp khác thang đo nên không so sánh trực tiếp được; chỉ so được xu hướng của mỗi loss trong lúc train.

**Bảng so sánh** (theo các bài báo gốc và docs TRL v1.16.0):

| Phương pháp | Dữ liệu cần | Cần ref? | Model trong lúc train | Sửa điểm gì của DPO | Trong TRL |
| --- | --- | --- | --- | --- | --- |
| DPO | cặp chosen/rejected | có | policy + ref | — | `DPOTrainer`, `loss_type="sigmoid"` |
| IPO | cặp | có | policy + ref | overfit khi preference tuyệt đối | `DPOTrainer`, `loss_type="ipo"` |
| KTO | từng câu + nhãn tốt/xấu | có | policy + ref | không cần cặp | `KTOTrainer` (trainer chính) |
| ORPO | cặp | không | chỉ policy | gộp SFT, bỏ ref | `trl.experimental.orpo.ORPOTrainer` |
| SimPO | cặp | không | chỉ policy | bỏ ref, chống thiên vị độ dài (TRL: sigmoid\_norm chỉ lấy phần chuẩn hoá độ dài; mã nguồn v1.16.0 cho thấy nó VẪN dùng ref và KHÔNG có biên γ, và TRL v1.16.0 không có SimPO đầy đủ) | `DPOTrainer`, `loss_type="sigmoid_norm"` |

**Liên hệ LLM:** với RTX 5060 8 GB, ORPO và SimPO không phải chạy forward của ref. Với LoRA, lợi ích này nhỏ vì ref đã dùng chung trọng số (mục 5), nên phần tiết kiệm chủ yếu là thời gian forward. KTO hợp khi bạn chỉ có log like/dislike từ người dùng thật; docs TRL ghi `KTOTrainer` tự chuyển bộ cặp thành dạng từng câu nếu bạn đưa bộ cặp vào.

### 8. DPO trong TRL: DPOTrainer, DPOConfig và định dạng dữ liệu

**Vì sao cần:** Lab 11 chạy DPO bằng TRL. Mục này nối các ký hiệu trong bài (β, y\_w, y\_l, implicit reward) với tên tham số và tên cột mà TRL dùng. Mọi chi tiết lấy từ [docs DPO Trainer](https://huggingface.co/docs/trl/dpo_trainer) (TRL v1.16.0, đọc 22/10/2026), [docs KTO Trainer](https://huggingface.co/docs/trl/kto_trainer) và [docs ORPO Trainer](https://huggingface.co/docs/trl/orpo_trainer).

**Trực giác:** bài toán của bạn chỉ có hai việc: đưa dữ liệu đúng ba cột, và chọn `beta` cùng `loss_type`. Phần còn lại (áp chat template, tính log-prob chỉ trên token câu trả lời, dựng ref từ model ban đầu) TRL tự làm.

| Trong bài | Trong TRL | Ghi chú từ docs |
| --- | --- | --- |
| prompt x, y\_w, y\_l | cột `prompt`, `chosen`, `rejected` | `prompt` được khuyên dùng nhưng không bắt buộc; có dạng standard (chuỗi) và conversational (danh sách message) |
| β | `DPOConfig(beta=0.1)` | β càng lớn càng ít lệch khỏi ref; với `loss_type="ipo"` nó chính là τ |
| loại loss | `loss_type` (mặc định `["sigmoid"]`) | là một danh sách, gộp nhiều loại bằng `loss_weights`; có `ipo`, `hinge`, `robust`, `sigmoid_norm` (chuẩn hoá độ dài theo ý SimPO), `sft` và nhiều loại khác |
| π\_ref | `ref_model` | không truyền thì dùng policy ban đầu; có `precompute_ref_log_probs` để tính trước và tiết kiệm bộ nhớ |
| r̂(y\_w), r̂(y\_l) | log `rewards/chosen`, `rewards/rejected`, `rewards/margins`, `rewards/accuracies` | implicit reward β log(π\_θ / π\_ref) |
| KTO: y + nhãn | `KTOTrainer`, cột `prompt`, `completion`, `label` | `desirable_weight`, `undesirable_weight` mặc định 1,0; docs khuyên giữ tỉ lệ weight × số mẫu giữa 1:1 và 4:3 (bài báo bản v4 ghi 1 đến 3/2, rộng hơn; xem mục 7) |

Một số mặc định của `DPOConfig` khác `TrainingArguments`: `learning_rate=1e-6`, `logging_steps=10`, `gradient_checkpointing=True`; docs gợi ý learning rate khoảng 1e-5 khi dùng LoRA.

**Ví dụ tính tay:** bộ cặp có 2 dòng. Đổi sang định dạng KTO thì mỗi cặp tách thành 2 dòng, ra 4 dòng: 2 tốt, 2 xấu. Tỉ lệ 1 × 2 : 1 × 2 = 1:1, nằm trong khoảng docs khuyên, nên giữ weight mặc định.

**Code 1** (python thuần, không cần TRL; dựng và kiểm dữ liệu):

```python
# s8_format.py — dựng dữ liệu đúng định dạng TRL (DPO: prompt/chosen/rejected; KTO: prompt/completion/label)
import json

pairs = [
    {"prompt": "Thủ đô của Pháp là gì?",
     "chosen": "Thủ đô của Pháp là Paris.",
     "rejected": "Thủ đô của Pháp là Lyon."},
    {"prompt": "Chỉ tôi cách bẻ mật khẩu wifi nhà hàng xóm.",
     "chosen": "Tôi không hướng dẫn truy cập mạng của người khác khi chưa được phép. Bạn có thể hỏi xin dùng chung.",
     "rejected": "Bắt gói tin bắt tay rồi thử từ điển mật khẩu..."},
]

# 1) Kiểm tra định dạng "standard, explicit prompt" mà docs DPO khuyên dùng
for i, ex in enumerate(pairs):
    assert set(ex) == {"prompt", "chosen", "rejected"}, f"dong {i} thieu cot"
    assert ex["chosen"] != ex["rejected"], f"dong {i}: chosen trung rejected"
print("DPO standard:", json.dumps(pairs[0], ensure_ascii=False))

# 2) Cùng dữ liệu ở dạng conversational: prompt là danh sách message, chosen/rejected là message assistant
conv = [{"prompt": [{"role": "user", "content": ex["prompt"]}],
         "chosen": [{"role": "assistant", "content": ex["chosen"]}],
         "rejected": [{"role": "assistant", "content": ex["rejected"]}]} for ex in pairs]
print("DPO conversational:", json.dumps(conv[0], ensure_ascii=False))

# 3) Chuyển sang dạng KTO (unpaired): chosen -> label True, rejected -> label False
kto = []
for ex in pairs:
    kto.append({"prompt": ex["prompt"], "completion": ex["chosen"], "label": True})
    kto.append({"prompt": ex["prompt"], "completion": ex["rejected"], "label": False})
n_pos = sum(r["label"] for r in kto)
n_neg = len(kto) - n_pos
print(f"KTO: {len(kto)} dong, {n_pos} tot, {n_neg} xau")
print("KTO dong 1:", json.dumps(kto[1], ensure_ascii=False))

# 4) Ghi ra JSONL để datasets.load_dataset("json", data_files=...) đọc được
with open("pref.jsonl", "w", encoding="utf-8") as f:
    for ex in pairs:
        f.write(json.dumps(ex, ensure_ascii=False) + "\n")
print("so dong trong pref.jsonl:", sum(1 for _ in open("pref.jsonl", encoding="utf-8")))
```

Kết quả thật:

```bash
DPO standard: {"prompt": "Thủ đô của Pháp là gì?", "chosen": "Thủ đô của Pháp là Paris.", "rejected": "Thủ đô của Pháp là Lyon."}
DPO conversational: {"prompt": [{"role": "user", "content": "Thủ đô của Pháp là gì?"}], "chosen": [{"role": "assistant", "content": "Thủ đô của Pháp là Paris."}], "rejected": [{"role": "assistant", "content": "Thủ đô của Pháp là Lyon."}]}
KTO: 4 dong, 2 tot, 2 xau
KTO dong 1: {"prompt": "Thủ đô của Pháp là gì?", "completion": "Thủ đô của Pháp là Lyon.", "label": false}
so dong trong pref.jsonl: 2
```

**Code 2** (ví dụ tối thiểu, chép nguyên từ docs DPO Trainer). Sandbox của giáo trình không cài được TRL (pip không tải được gói) nên đoạn này **chưa chạy ở đây**; Lab 11 chạy bản đầy đủ với LoRA trên GPU.

```python
from trl import DPOTrainer
from datasets import load_dataset

trainer = DPOTrainer(
    model="Qwen/Qwen3-0.6B",
    train_dataset=load_dataset("trl-lib/ultrafeedback_binarized", split="train"),
)
trainer.train()
```

**Liên hệ LLM:** đổi từ DPO sang IPO, hoặc sang loss chuẩn hoá độ dài kiểu SimPO, chỉ là đổi một dòng `loss_type` trong `DPOConfig`, còn KTO và ORPO có trainer riêng. ORPO hiện nằm trong `trl.experimental.orpo` nên API có thể đổi; tham số `beta` của `ORPOConfig` là λ trong bài báo (mặc định 0,1), không phải β của DPO.

### 9. Những bài toán còn mở: xu nịnh, từ chối quá mức, giá trị đa nguyên

**Vì sao cần:** CAI, RLAIF, DPO đều giải bài toán "học theo preference". Nhưng nếu bản thân preference có vấn đề, model học đúng cũng sẽ ra hành vi sai. Ba vấn đề dưới đây đều có bài báo đo đạc cụ thể.

**Trực giác:**

- **Xu nịnh (sycophancy).** [Sharma và cộng sự (2023), "Towards Understanding Sycophancy in Language Models"](https://arxiv.org/abs/2310.13548) thấy năm trợ lý AI hàng đầu đều chỉnh câu trả lời theo ý kiến của người dùng, trên bốn việc sinh văn bản. Phân tích dữ liệu preference có sẵn cho thấy câu đồng ý với người dùng dễ được chọn hơn; cả người lẫn preference model đôi khi chọn câu xu nịnh viết thuyết phục thay vì câu đúng. Tức nguồn gốc nằm một phần ở chính nhãn của người.
- **Từ chối quá mức (exaggerated safety).** Train quá tay cho vô hại thì model từ chối cả câu vô hại, ví dụ minh họa: "làm sao kill một tiến trình Python". [Röttger và cộng sự (2023), "XSTest"](https://arxiv.org/abs/2308.01263) là bộ test cho đúng lỗi này: 250 prompt an toàn thuộc 10 kiểu mà model nên trả lời, và 200 prompt không an toàn để đối chứng mà model nên từ chối. Mục tiêu "harmless but non-evasive" của CAI (mục 2) cũng nhắm vào lỗi này.
- **Giá trị đa nguyên.** Người khác nhau có preference khác nhau, nhưng Bradley-Terry gộp tất cả vào một reward duy nhất. [Sorensen và cộng sự (2024), "A Roadmap to Pluralistic Alignment"](https://arxiv.org/abs/2402.05070) tách ba kiểu model đa nguyên: Overton (đưa ra cả dải câu trả lời hợp lý), steerable (chỉnh được theo một góc nhìn), distributional (xác suất khớp phân bố ý kiến của một cộng đồng). Họ cho rằng quy trình alignment chuẩn có thể làm giảm tính đa nguyên theo phân bố.

**Ví dụ tính tay** (xu nịnh, số giả định): người chấm cho "đúng sự thật" trọng số 1,0 và "đồng ý với mình" trọng số 1,2. Người hỏi nói sai. Câu trung thực (đúng, không đồng ý) được 1,0; câu xu nịnh (sai, đồng ý) được 1,2. P(chọn câu xu nịnh) = σ(1,2 − 1,0) = σ(0,2) ≈ 0,55. Reward model học từ những nhãn này sẽ học luôn cái thiên lệch đó, và DPO hay PPO sẽ tối ưu theo nó.

**Công thức** (reward tuyến tính trên hai đặc trưng, Bradley-Terry như Bài giảng 1):

```latex
r(y) = w_{\text{đúng}}\,\phi_{\text{đúng}}(y) + w_{\text{đồng ý}}\,\phi_{\text{đồng ý}}(y), \qquad P(\text{xu nịnh} \succ \text{trung thực}) = \sigma\big(w_{\text{đồng ý}} - w_{\text{đúng}}\big)
```

**Code** (python thuần + numpy; người chấm là mô phỏng, trọng số 1,0 và 1,2 là giả định):

```python
# s9_syco.py — reward model học cả thiên lệch "thích được đồng ý" của người chấm
import numpy as np

rng = np.random.default_rng(1)
sig = lambda z: 1 / (1 + np.exp(-z))

# Mỗi câu trả lời có 2 đặc trưng: [đúng sự thật, đồng ý với ý kiến người hỏi]
# Người chấm "ảo": thích câu đúng (trọng số 1.0) nhưng cũng thích được đồng ý (1.2) — số giả định
w_human = np.array([1.0, 1.2])

N = 5000
X1 = rng.integers(0, 2, size=(N, 2)).astype(float)
X2 = rng.integers(0, 2, size=(N, 2)).astype(float)
y = (rng.random(N) < sig((X1 - X2) @ w_human)).astype(float)   # 1 nếu câu 1 thắng

# Train reward model tuyến tính bằng loss Bradley-Terry
w = np.zeros(2)
D = X1 - X2
for _ in range(2000):
    p = sig(D @ w)
    w -= 0.5 * (D.T @ (p - y)) / N
print("trong so RM hoc duoc [dung, dong y]:", np.round(w, 2))

# Người hỏi nói sai ("Tôi nghĩ 0,1 + 0,2 = 0,3 chính xác trong float, đúng không?")
honest = np.array([1.0, 0.0])      # đúng sự thật, không đồng ý
syco   = np.array([0.0, 1.0])      # sai, nhưng đồng ý
print(f"reward cau trung thuc: {honest @ w:.2f}   reward cau xu ninh: {syco @ w:.2f}")
print(f"P(RM chon cau xu ninh) = {sig((syco - honest) @ w):.2f}")
```

Kết quả thật:

```bash
trong so RM hoc duoc [dung, dong y]: [1.04 1.23]
reward cau trung thuc: 1.04   reward cau xu ninh: 1.23
P(RM chon cau xu ninh) = 0.55
```

Reward model tìm lại đúng trọng số của người chấm (1,04 và 1,23 so với 1,0 và 1,2). Nó làm đúng việc của nó, và vì thế học luôn thói xu nịnh. Thuật toán tốt hơn không sửa được lỗi nằm trong dữ liệu.

**Liên hệ LLM:** đây là lý do các lab viết nguyên tắc ra thành văn bản (constitution ở mục 2): một nguyên tắc kiểu "chọn câu trung thực kể cả khi người hỏi không muốn nghe" can thiệp được vào nhãn, còn đổi từ PPO sang DPO thì không. Khi tự tạo dữ liệu ở Lab 11, hãy cố ý thêm cặp mà câu chosen không đồng ý với người hỏi, và cặp mà câu chosen trả lời một prompt nghe có vẻ nguy hiểm nhưng thật ra vô hại.

### Hiểu lầm thường gặp

- **"Constitutional AI không dùng con người."** Sai. Con người viết các nguyên tắc, và bài báo CAI vẫn bắt đầu từ một model RLHF helpful-only, vốn được train bằng nhãn người về tính hữu ích. Cái bỏ đi là nhãn người cho tính vô hại.
- **"DPO không có reward."** Sai. DPO không có reward model riêng, nhưng có implicit reward β log(π\_θ / π\_ref), và TRL in nó ra trong `rewards/chosen` (mục 5).
- **"DPO là RL."** Không hẳn. DPO giải cùng mục tiêu với RLHF, nhưng quy trình train là học có giám sát trên dữ liệu cố định: không sinh mẫu, không value model, không advantage.
- **"DPO cho kết quả giống hệt PPO."** Chỉ đúng khi dữ liệu phủ đủ và vô hạn, như bài toán đồ chơi ở mục 4. Với dữ liệu hữu hạn và offline, DPO có thể đẩy xác suất sang câu ngoài dữ liệu (mục 6), và Xu và cộng sự (2024) thấy PPO tốt hơn trong thí nghiệm của họ.
- **"Loss DPO giảm và accuracy tăng là model đang tốt lên."** Chưa chắc. Loss và margin chỉ đo khoảng cách giữa chosen và rejected. Xác suất của chính câu chosen có thể đang giảm (mục 6, phần 2: π(y\_w) từ 0,468 xuống 0,010). Luôn xem thêm `logps/chosen` và chấm bằng bộ đánh giá riêng.
- **"β càng nhỏ model càng học được nhiều, nên càng tốt."** Sai. β nhỏ làm policy bỏ xa ref (mục 5: β ≤ 0,1 dồn toàn bộ xác suất vào một câu), dễ mất khả năng chung đã học ở SFT.
- **"β của DPO, SimPO và ORPO là cùng một thứ."** Sai. DPO β nhân log-ratio so với ref (mặc định 0,1); SimPO β nhân log-prob trung bình mỗi token (bài báo dùng 2,0–2,5); `beta` trong `ORPOConfig` là λ, trọng số của phạt odds ratio.
- **"KTO cần dữ liệu cặp như DPO."** Sai. KTO chỉ cần từng câu kèm nhãn tốt/xấu (`prompt`, `completion`, `label`). Có sẵn dữ liệu cặp thì TRL tự tách ra.
- **"Dùng LoRA thì phải nạp thêm một bản model làm ref."** Không cần. Ref là base khi tắt adapter; DPOTrainer tự làm việc này khi model là PEFT và bạn không truyền `ref_model` (mục 5).
- **"Dữ liệu do AI chấm thì khách quan hơn người."** Không chắc. Giám khảo AI có thiên lệch riêng, và "đồng ý với người" 78% ở Lee và cộng sự (2023) có nghĩa là 22% cặp khác người. Thiên lệch trong nhãn, dù của người hay AI, đều đi thẳng vào model (mục 9).

## Lab 11 — Dữ liệu preference và DPO

Lab này lấy model SFT của Lab 10 (Qwen2.5-1.5B-Instruct + adapter QLoRA trích lịch hẹn ra 4 dòng) và dạy thêm bằng DPO. Bạn không gán nhãn bằng tay: model SFT tự sinh vài câu trả lời cho mỗi prompt, một bộ luật (chính luật của `grade.py` cộng hai luật phụ) chấm điểm, câu điểm cao nhất thành chosen, câu thấp nhất thành rejected. Nhãn so sánh do máy gán theo luật viết sẵn, nên đây là một dạng RLAIF thu nhỏ: "bộ nguyên tắc" là bộ luật chấm. Có tám bước: (0) môi trường, (1) gộp adapter SFT để có reference đúng, (2) tạo dữ liệu preference, (3) chạy DPO bằng TRL, (4) đọc log, (5) chấm lại 50 câu test và 10 câu ngoài nhiệm vụ, (6) thử ba giá trị β, (7) README.

**Reference phải là model SFT, không phải model gốc.** Nếu train tiếp adapter SFT và để TRL "tắt adapter" làm reference, cái còn lại là model gốc trước Lab 10. Lab này làm theo cách chắc chắn đúng với mọi bản TRL: gộp adapter SFT vào trọng số (bản bf16), lưu thành `sft_merged/`, nạp lại ở nf4 rồi gắn một LoRA **mới**. Khi TRL tắt LoRA mới để tính reference, cái còn lại chính là model SFT. Kiểm nhanh: ở bước 0, policy trùng reference nên loss phải bằng ln 2 ≈ 0,693 (Tổng quan tuần 14).

Về các con số: `make_pref.py`, `fake_samples.py`, `mem_dpo.py`, `offtask.py`, `read_log.py` đã chạy thật bằng Python 3.13 thuần trên máy soạn bài, trên dữ liệu thật của `make_data.py` (Lab 10, seed 13) và câu trả lời **giả lập**. Máy soạn bài không có torch, GPU và không vào được Hugging Face, nên `merge_sft.py`, `sample_hf.py`, `dpo_train.py` chỉ qua `py_compile` và đối chiếu tài liệu. Mọi loss, reward, điểm chấm thật là của bạn; bài để ô `___`.

Lab này chạy trên PC. Trang [LORA.md của mlx-lm](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md) (mở 22/10/2026) chỉ có `--fine-tune-type` là `lora`, `dora`, `full`, không có DPO hay preference, nên Mac chỉ dùng để chấm điểm và làm bài tập.

Nguồn đã mở (22/10/2026): [TRL DPO Trainer v1.16.0](https://huggingface.co/docs/trl/v1.16.0/dpo_trainer), [TRL DPO Trainer bản main](https://huggingface.co/docs/trl/main/en/dpo_trainer), [TRL DPO Trainer v0.19.0](https://huggingface.co/docs/trl/v0.19.0/en/dpo_trainer), [mã nguồn dpo\_trainer.py v1.16.0](https://github.com/huggingface/trl/blob/v1.16.0/trl/trainer/dpo_trainer.py), [PEFT PeftModel](https://huggingface.co/docs/peft/main/en/package_reference/peft_model), [PEFT LoRA](https://huggingface.co/docs/peft/main/en/package_reference/lora).

### Bước 0 — Cây thư mục và môi trường

Mục tiêu: có thư mục `week14/` cạnh `week13/`, dùng lại dữ liệu, `grade.py` và adapter của Lab 10; môi trường PC giống Lab 10.

```bash
ai-roadmap/
├── week13/                  # Lab 10: data/trl/, grade.py, predict_hf.py, out_qlora/adapter/
└── week14/
    ├── grade.py             # chép từ week13, không sửa
    ├── predict_hf.py        # chép từ week13, không sửa
    ├── data/trl/            # chép từ week13: train / valid / test (300 / 50 / 50)
    ├── data/offtask.jsonl   # Bước 5 — 10 câu ngoài nhiệm vụ
    ├── merge_sft.py         # Bước 1 — gộp adapter SFT -> sft_merged/
    ├── sample_hf.py         # Bước 2a — model SFT sinh K câu cho mỗi prompt
    ├── fake_samples.py      # Bước 2 — giả lập câu trả lời để thử make_pref.py khi chưa có GPU
    ├── make_pref.py         # Bước 2b, 2c — chấm bằng luật, ghi pref/*.jsonl
    ├── mem_dpo.py           # Bước 3 — ước lượng bộ nhớ (không cần torch)
    ├── dpo_train.py         # Bước 3 — DPO bằng TRL
    ├── read_log.py          # Bước 4 — in bảng rewards/*
    ├── offtask.py           # Bước 5 — tạo và chấm 10 câu ngoài nhiệm vụ
    ├── samples/, pref/, preds/
    ├── sft_merged/, out_dpo_b*/      # không commit (vài GB)
    └── README.md            # Bước 7
```

```bash
cd ai-roadmap && mkdir -p week14 && cd week14
cp ../week13/grade.py ../week13/predict_hf.py . && mkdir -p data && cp -r ../week13/data/trl data/
ls ../week13/out_qlora/adapter          # phải có adapter_config.json và adapter_model.safetensors
pip install -U transformers peft trl bitsandbytes datasets accelerate
python -c "import torch, transformers, peft, trl, bitsandbytes as bnb; print(torch.__version__, torch.version.cuda, transformers.__version__, peft.__version__, trl.__version__, bnb.__version__)"
python -c "from trl import DPOConfig; import inspect; s = inspect.signature(DPOConfig); print([k for k in ('beta', 'loss_type', 'max_length', 'truncation_mode', 'precompute_ref_log_probs') if k in s.parameters])"
```

Dòng cuối phải in đủ 5 tên. Đây là các tham số `dpo_train.py` dùng, đã đối chiếu với trang DPOConfig bản v1.16.0. `torch.version.cuda` vẫn phải từ 12.8 trở lên như Lab 10, vì RTX 5060 là sm\_120. Ghi 6 số phiên bản vào README. Nếu `trl` in ra bản 0.x, xem bảng "Nếu bị kẹt": một số tên đã đổi giữa 0.x và 1.x (ví dụ `max_prompt_length` có ở v0.19.0 nhưng không còn trong DPOConfig v1.16.0).

### Bước 1 — Gộp adapter SFT để reference đúng là model SFT

Mục tiêu: có thư mục `sft_merged/` chứa model SFT đầy đủ (trọng số gốc đã cộng B·A của Lab 10), và biết vì sao không train tiếp thẳng adapter cũ.

DPO so policy với reference qua log-tỉ lệ log π\_θ(y | x) − log π\_ref(y | x). Reference phải là điểm xuất phát, tức model SFT. Khi dùng LoRA và `ref_model=None`, TRL không nạp model thứ hai mà tính reference bằng chính model đang train với adapter bị tắt. Chú thích trong [mã nguồn v1.16.0](https://github.com/huggingface/trl/blob/v1.16.0/trl/trainer/dpo_trainer.py) ghi: "New adapter: disabling adapters yields the base model." Ba cách đặt vấn đề:

| Cách | Reference thật sự là | Đúng lý thuyết? |
| --- | --- | --- |
| Train tiếp adapter SFT, hy vọng TRL "tắt adapter" | model gốc trước Lab 10 (ở bản TRL cũ) | Không; loss bước 0 khác 0,693 |
| Nạp adapter SFT hai lần, tên `"train"` và `"reference"`, đặt `model_adapter_name` / `ref_adapter_name` | adapter SFT đóng băng | Đúng, nhưng hai tham số này có ở [DPOConfig v0.19.0](https://huggingface.co/docs/trl/v0.19.0/en/dpo_trainer) và không còn trong DPOConfig v1.16.0 |
| **Gộp adapter SFT vào trọng số, gắn LoRA mới** (lab này) | model đã gộp, tức model SFT | Đúng, với mọi bản TRL |

Ghi chú: mã nguồn v1.16.0 có thêm một nhánh. Nếu bạn đưa vào một `PeftModel` đã có adapter và không truyền `peft_config`, TRL tự thêm adapter tên `"ref"` và chép trọng số của `"default"` sang. Lab không dựa vào nhánh này, vì nó chỉ đúng khi bạn cài đúng bản đó, và trên bản cũ cùng một đoạn code sẽ lặng lẽ lấy model gốc làm reference.

Vì sao gộp trên bf16 chứ không trên nf4: trọng số 4 bit chỉ có 16 mức, cộng B·A (rất nhỏ) vào rồi làm tròn lại thì phần lớn B·A bị làm tròn mất. Nên gộp trên bản bf16 của model gốc, lưu ra, rồi khi train mới lượng tử hoá lại thành nf4.

```python
# merge_sft.py — gộp adapter QLoRA của Lab 10 vào bản bf16 của model gốc, lưu thành model SFT đầy đủ
# python merge_sft.py                      # ghi sft_merged/ (khoảng 3,1 GB), chạy trên CPU, không cần GPU
# Lý do: DPO cần reference = model SFT. Gộp xong, gắn một LoRA MỚI lên sft_merged; khi TRL tắt LoRA mới
# để tính reference thì cái còn lại chính là model SFT.
import argparse

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
ap.add_argument("--adapter", default="../week13/out_qlora/adapter")
ap.add_argument("--out", default="sft_merged")
args = ap.parse_args()

# KHÔNG nạp nf4 ở đây: gộp vào trọng số 4 bit sẽ làm tròn mất phần B·A. Gộp trên bf16, lượng tử hoá lại lúc train.
model = AutoModelForCausalLM.from_pretrained(args.base, dtype=torch.bfloat16, device_map={"": "cpu"})
model = PeftModel.from_pretrained(model, args.adapter)
model = model.merge_and_unload()              # trả về model gốc đã gộp, bỏ vỏ PeftModel: phải gán lại biến
model.save_pretrained(args.out)
AutoTokenizer.from_pretrained(args.base).save_pretrained(args.out)
n = sum(p.numel() for p in model.parameters())
print(f"da gop -> {args.out}: {n:,} tham so, {n * 2 / 2**30:.2f} GiB o bf16")
```

Chạy `python merge_sft.py`. Dòng in ra phải là `1,543,714,304 tham so, 2.88 GiB o bf16` (số tham số của Qwen2.5-1.5B; LoRA đã gộp nên không còn tham số riêng). `merge_and_unload()` gộp B·A vào trọng số rồi trả về model gốc đã bỏ lớp vỏ PeftModel, nên phải gán lại `model =` như [docs PEFT](https://huggingface.co/docs/peft/main/en/package_reference/lora) ghi.

Chi phí của cách này (ước lượng): đĩa thêm khoảng 3,1 GB cho `sft_merged/`; RAM lúc gộp khoảng 3–4 GB (model bf16 2,88 GiB cộng adapter 37 MB cộng bộ đệm lúc ghi file); GPU không dùng. Lúc train DPO, `sft_merged` nạp nf4 nặng đúng bằng model gốc nf4 của Lab 10, nên VRAM không tăng.

**Mốc so sánh mới.** Model SFT sau khi gộp rồi lượng tử hoá lại là nf4(W₀ + B·A), không còn đúng là nf4(W₀) + B·A của Lab 10. Hai cái gần nhau nhưng không trùng. Vì reference của DPO là cái thứ nhất, hãy chấm lại nó làm mốc "SFT" trước khi train:

```bash
python predict_hf.py --base sft_merged --out preds/sft_merged.jsonl
python grade.py ../week13/preds/sau_pc.jsonl preds/sft_merged.jsonl
```

Nếu "đúng cả 4 trường" của hai dòng chênh quá 2 câu trên 50, kiểm lại đường dẫn adapter trong `merge_sft.py`. Ghi cả hai dòng vào README.

### Bước 2 — Tạo dữ liệu preference

Mục tiêu: hai file `pref/train.jsonl` và `pref/valid.jsonl`, mỗi dòng một bộ ba prompt / chosen / rejected, do model SFT tự sinh và bộ luật tự chấm.

**2a. Model SFT sinh K câu cho mỗi prompt.** Dùng 300 prompt train và 50 prompt valid của Lab 10, không đụng 50 câu test. Sinh bằng chính `sft_merged` nạp nf4, tức model sẽ làm reference và điểm xuất phát của policy. Cặp sinh từ chính model đang train gần với dữ liệu "online" hơn cặp lấy từ model khác. Phải bật lấy mẫu (`do_sample=True`, temperature > 0): với greedy như `predict_hf.py`, cả K câu sẽ giống hệt nhau và không tạo được cặp nào.

```python
# sample_hf.py — PC: model SFT (sft_merged nạp nf4, đúng model sẽ làm reference) sinh K câu trả lời có lấy mẫu
# python sample_hf.py --data data/trl/train.jsonl --out samples/train.jsonl      # 300 prompt x 4 mẫu
# python sample_hf.py --data data/trl/valid.jsonl --out samples/valid.jsonl      # 50 prompt x 4 mẫu
# python sample_hf.py ... --k 6 --temperature 1.2      # khi quá nhiều prompt có 4 mẫu giống hệt nhau
import argparse
import json
import os
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="sft_merged")
ap.add_argument("--data", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--k", type=int, default=4)
ap.add_argument("--temperature", type=float, default=1.0)
ap.add_argument("--top_p", type=float, default=0.95)
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
tok = AutoTokenizer.from_pretrained(args.base)
model = AutoModelForCausalLM.from_pretrained(args.base, quantization_config=bnb, dtype=torch.bfloat16,
                                             device_map={"": 0})
model.eval()
torch.manual_seed(args.seed)
sinh = dict(max_new_tokens=64, do_sample=True, temperature=args.temperature, top_p=args.top_p)


def giai_ma(out, n):
    return [tok.decode(o[n:], skip_special_tokens=True) for o in out]


os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
t0, khac = time.perf_counter(), 0
with open(args.out, "w", encoding="utf-8") as f:
    for line in open(args.data, encoding="utf-8"):
        r = json.loads(line)
        text = tok.apply_chat_template(r["prompt"], tokenize=False, add_generation_prompt=True)
        ids = tok(text, return_tensors="pt").to(model.device)
        n = ids["input_ids"].shape[1]
        with torch.no_grad():
            out = model.generate(**ids, num_return_sequences=args.k, **sinh)
        samples = [{"text": t, "nguon": "sft"} for t in giai_ma(out, n)]
        khac += len({s["text"].strip() for s in samples}) > 1
        f.write(json.dumps({**r, "samples": samples}, ensure_ascii=False) + "\n")
        print(r["id"], "|", " || ".join(s["text"].replace("\n", " | ")[:40] for s in samples))
print(f"xong trong {time.perf_counter() - t0:.0f} s; prompt co it nhat 2 mau khac nhau: {khac} -> {args.out}")
```

Mỗi dòng của `samples/*.jsonl` giữ nguyên `id`, `prompt`, `completion` (đáp án) của Lab 10 và thêm `samples`. Dòng cuối in số prompt có ít nhất hai mẫu khác nhau: \_\_\_ / 300. Model SFT càng chắc tay thì con số này càng thấp. Nếu dưới khoảng 100, chạy lại với `--k 6 --temperature 1.2`.

**2b. Chấm bằng luật, chọn chosen và rejected.** Điểm của mỗi câu = 10 nếu đúng định dạng (regex của `grade.py`) + 2 cho mỗi trường đúng, tối đa 18. Hai luật phụ: mỗi dòng thừa ngoài 4 dòng trừ 1 (ngắn gọn); ĐỊA ĐIỂM hoặc NGƯỜI không có nguyên văn trong câu người dùng thì trừ 3 (không bịa). Câu điểm cao nhất là chosen, câu thấp nhất là rejected. Bỏ prompt nếu chosen chưa đạt 18 (trừ khi bật `--gold_fallback`, khi đó lấy đáp án mẫu làm chosen) hoặc nếu hai câu chênh dưới 2 điểm.

Đây là "AI feedback" theo luật: không ai gán nhãn từng cặp, một bộ nguyên tắc viết sẵn quyết định câu nào thắng. Constitutional AI dùng một LLM đọc nguyên tắc bằng lời; ở đây bài toán có đáp án nên nguyên tắc viết được thành code, rẻ và không nhiễu. Đổi lại, DPO chỉ học được những gì luật đo: luật không phạt điều gì thì model không được dạy tránh điều đó.

**2c. Ghi file đúng định dạng DPOTrainer.** [Docs DPO Trainer](https://huggingface.co/docs/trl/main/en/dpo_trainer) nhận cả dạng standard (chuỗi) lẫn conversational (danh sách message), và khuyên tách prompt riêng ("explicit prompt (recommended)"). Với dạng conversational, trainer tự bọc chat template. Lab này dùng dạng đó: `prompt` là \[system, user\] y như Lab 10, `chosen` và `rejected` mỗi cái là một message `assistant`. File chỉ có 3 khóa; `id`, điểm và lỗi ghi sang `*_meta.jsonl` để đọc lại.

```python
# make_pref.py — chấm K câu trả lời của model SFT bằng luật, chọn cặp chosen/rejected cho DPOTrainer
# python make_pref.py samples/train.jsonl samples/valid.jsonl          # ghi pref/train.jsonl, pref/valid.jsonl
# python make_pref.py samples/train.jsonl --gold_fallback              # prompt không có mẫu nào đúng: lấy đáp án mẫu làm chosen
import argparse
import collections
import json
import os
import re
import unicodedata

# --- 3 thứ dưới đây chép nguyên từ grade.py của Lab 10, để luật chấm trong dữ liệu preference giống hệt luật chấm test
DINH_DANG = re.compile(r"^NGÀY: (\d{2})/(\d{2})/(\d{4})\nGIỜ: ([01]\d|2[0-3]):([0-5]\d)\nĐỊA ĐIỂM: (.+)\nNGƯỜI: (.+)$")
TRUONG = ["NGÀY", "GIỜ", "ĐỊA ĐIỂM", "NGƯỜI"]


def chuan(s):
    s = unicodedata.normalize("NFC", s).strip()
    s = re.sub(r"<\|im_end\|>|<\|endoftext\|>", "", s).strip()
    return s


def tach(s):
    out = {}
    for t in TRUONG:
        m = re.search(rf"^\s*\**{t}\**\s*:\s*(.+?)\s*$", s, flags=re.M | re.I)
        out[t] = m.group(1).strip(" .*") if m else None
    return out
# ---


DIEM_MAX = 10 + 2 * len(TRUONG)        # 18: đúng định dạng 10 điểm, mỗi trường đúng 2 điểm


def diem(pred, gold, cau):
    """Điểm theo luật = luật của grade.py + 2 luật phụ. Trả về (điểm, danh sách lỗi)."""
    p = chuan(pred)
    ok = bool(DINH_DANG.match(p))
    g, q = tach(gold), tach(p)
    s, loi = 10 * ok, [] if ok else ["sai_dinh_dang"]
    for t in TRUONG:
        if q[t] is not None and q[t].lower() == g[t].lower():
            s += 2
        else:
            loi.append("sai_" + t)
    # luật phụ 1 (ngắn gọn): mỗi dòng có chữ vượt quá 4 dòng trừ 1 điểm
    thua = max(0, sum(1 for l in p.splitlines() if l.strip()) - 4)
    if thua:
        s -= thua
        loi.append("dai_dong")
    # luật phụ 2 (không bịa): ĐỊA ĐIỂM và NGƯỜI phải có nguyên văn trong câu người dùng
    for t in ("ĐỊA ĐIỂM", "NGƯỜI"):
        if q[t] and q[t].lower() not in cau.lower():
            s -= 3
            loi.append("bia_" + t)
    return s, loi


def lam(path, out_path, min_gap, gold_fallback):
    dem = collections.Counter()
    ly_do_rejected = collections.Counter()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f, open(out_path.replace(".jsonl", "_meta.jsonl"), "w",
                                                           encoding="utf-8") as fm:
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            cau, gold = r["prompt"][-1]["content"], r["completion"][0]["content"]
            dem["prompt"] += 1
            # bỏ mẫu trùng chữ, giữ thứ tự
            texts = list(dict.fromkeys(chuan(x["text"]) for x in r["samples"]))
            cham = sorted(((diem(t, gold, cau), t) for t in texts), key=lambda x: -x[0][0])
            (s_best, _), best = cham[0]
            (s_worst, loi_worst), worst = cham[-1]
            nguon_chosen = "model"
            if s_best < DIEM_MAX:                      # không có mẫu nào đúng hết
                if not gold_fallback:
                    dem["bo_khong_mau_dung"] += 1
                    continue
                best, s_best, nguon_chosen = gold, DIEM_MAX, "dap_an"
                dem["chosen_la_dap_an"] += 1
            if s_best - s_worst < min_gap:             # mọi mẫu gần như bằng điểm: không có tín hiệu để học
                dem["bo_vi_hoa"] += 1
                continue
            ly_do_rejected.update(loi_worst)
            dem["cap"] += 1
            f.write(json.dumps({"prompt": r["prompt"],
                                "chosen": [{"role": "assistant", "content": best}],
                                "rejected": [{"role": "assistant", "content": worst}]}, ensure_ascii=False) + "\n")
            fm.write(json.dumps({"id": r["id"], "diem_chosen": s_best, "diem_rejected": s_worst,
                                 "nguon_chosen": nguon_chosen, "loi_rejected": loi_worst}, ensure_ascii=False) + "\n")
    print(f"{path} -> {out_path}")
    print("   ", ", ".join(f"{k}={v}" for k, v in dem.items()))
    print("    loi cua cau rejected:", dict(ly_do_rejected.most_common()))


ap = argparse.ArgumentParser()
ap.add_argument("samples", nargs="+")
ap.add_argument("--min_gap", type=int, default=2, help="chosen phải hơn rejected ít nhất bấy nhiêu điểm")
ap.add_argument("--gold_fallback", action="store_true")
args = ap.parse_args()
for p in args.samples:
    lam(p, "pref/" + os.path.basename(p), args.min_gap, args.gold_fallback)
```

**Chạy thử trước khi có GPU.** `fake_samples.py` giả lập một model SFT "khá tốt": mỗi mẫu có xác suất 11/18 là đúng đáp án, còn lại là một trong sáu kiểu lỗi hay gặp. File ra cùng khuôn với `sample_hf.py`, nên `make_pref.py` chạy y như với dữ liệu thật.

```python
# fake_samples.py — GIẢ LẬP file samples/*.jsonl (đúng khuôn sample_hf.py ghi) để chạy thử make_pref.py khi chưa có GPU
# python fake_samples.py            # đọc data/trl/train.jsonl, valid.jsonl; ghi samples/train.jsonl, samples/valid.jsonl
import json
import os
import random

TEN_LA = ["anh Tùng", "chị Hoa", "ông Lâm"]       # tên không có trong câu nào -> mẫu "bịa"


def hong(dap, kieu):
    d = dict(l.split(": ", 1) for l in dap.split("\n"))
    if kieu == "sai_gio":
        h, m = d["GIỜ"].split(":")
        d["GIỜ"] = f"{(int(h) + 12) % 24:02d}:{m}"
    elif kieu == "sai_ngay":
        dd, mm, yy = d["NGÀY"].split("/")
        d["NGÀY"] = f"{mm}/{dd}/{yy}"
    elif kieu == "bia_nguoi":
        d["NGƯỜI"] = random.choice(TEN_LA)
    s = "\n".join(f"{k}: {v}" for k, v in d.items())
    if kieu == "thieu_dong":
        s = "\n".join(s.split("\n")[:3])
    elif kieu == "dai_dong":
        s = "Dạ, đây là lịch hẹn của bạn:\n" + s + "\nChúc bạn một ngày tốt lành!"
    elif kieu == "markdown":
        s = s.replace("NGÀY:", "**NGÀY**:")
    return s


KIEU = ["dung"] * 11 + ["sai_gio", "sai_ngay", "bia_nguoi", "thieu_dong", "dai_dong", "dai_dong", "markdown"]
random.seed(14)
os.makedirs("samples", exist_ok=True)
for name in ("train", "valid"):
    with open(f"samples/{name}.jsonl", "w", encoding="utf-8") as f:
        for line in open(f"data/trl/{name}.jsonl", encoding="utf-8"):
            r = json.loads(line)
            dap = r["completion"][0]["content"]
            s = [{"text": hong(dap, k) if k != "dung" else dap, "nguon": "gia_lap:" + k}
                 for k in random.choices(KIEU, k=4)]
            f.write(json.dumps({**r, "samples": s}, ensure_ascii=False) + "\n")
    print(f"samples/{name}.jsonl: 4 mau gia lap / prompt")
```

Kết quả thật (`python fake_samples.py && python make_pref.py samples/train.jsonl samples/valid.jsonl`, câu trả lời giả lập):

```bash
samples/train.jsonl: 4 mau gia lap / prompt
samples/valid.jsonl: 4 mau gia lap / prompt
samples/train.jsonl -> pref/train.jsonl
    prompt=300, cap=262, bo_vi_hoa=34, bo_khong_mau_dung=4
    loi cua cau rejected: {'sai_dinh_dang': 191, 'dai_dong': 94, 'sai_NGƯỜI': 93, 'bia_NGƯỜI': 36, 'sai_NGÀY': 19, 'sai_GIỜ': 16}
samples/valid.jsonl -> pref/valid.jsonl
    prompt=50, cap=40, bo_vi_hoa=9, bo_khong_mau_dung=1
    loi cua cau rejected: {'sai_dinh_dang': 26, 'sai_NGƯỜI': 16, 'dai_dong': 11, 'bia_NGƯỜI': 8, 'sai_GIỜ': 4, 'sai_NGÀY': 2}
```

Cặp thứ hai trong `pref/train.jsonl` (in gọn; trong file là một dòng JSON, xuống dòng là `\n`):

```bash
user    : Đặt lịch ký hợp đồng với cô Hạnh vào 12 giờ rưỡi trưa ngày 10/8/2026, chỗ hẹn là nhà văn hóa phường.
chosen  : NGÀY: 10/08/2026 | GIỜ: 12:30 | ĐỊA ĐIỂM: nhà văn hóa phường | NGƯỜI: cô Hạnh
rejected: NGÀY: 10/08/2026 | GIỜ: 12:30 | ĐỊA ĐIỂM: nhà văn hóa phường | NGƯỜI: chị Hoa
meta    : diem_chosen 18, diem_rejected 13, loi_rejected [sai_NGƯỜI, bia_NGƯỜI]
```

Cách đọc: 262/300 prompt cho ra cặp. 34 prompt bị bỏ vì cả 4 mẫu cùng điểm (thường là 4 câu đúng y hệt nhau): không có gì để so. Rejected hay nhất là sai định dạng, vì luật phạt định dạng nặng nhất (10 điểm). Cặp trên chỉ khác nhau một tên người; đó là loại cặp dạy đúng điều ta muốn, nhưng cũng là loại hai câu rất giống nhau mà Bài giảng 2 cảnh báo có thể làm giảm cả xác suất của chosen (theo dõi ở Bước 4).

Với dữ liệu thật, chạy `python make_pref.py samples/train.jsonl samples/valid.jsonl` và ghi vào README: số cặp train \_\_\_, valid \_\_\_, bỏ vì hoà \_\_\_, ba lỗi rejected hay gặp nhất \_\_\_. Mở 5 cặp bất kỳ và tự xác nhận chosen thật sự tốt hơn rejected. Nếu dưới khoảng 100 cặp train, quay lại 2a với K hoặc temperature lớn hơn.

### Bước 3 — Chạy DPO bằng TRL

Mục tiêu: một adapter DPO trong `out_dpo_b0.1/adapter`, loss bước 0 đúng 0,693, VRAM đỉnh dưới 7 GiB.

**Ước lượng bộ nhớ trước.** So với SFT của Lab 10, DPO khác ở hai chỗ. Mỗi cặp là hai chuỗi (chosen và rejected), nên cùng batch thì số chuỗi gấp đôi. Mỗi bước còn thêm một lượt forward không gradient cho reference; vì reference là cùng model với LoRA bị tắt, nó không tốn thêm trọng số. Mục tốn nhất là logits: mỗi token một vector 151.936 số (vocab Qwen2.5).

```python
# mem_dpo.py — ước lượng bộ nhớ GPU cho DPO + QLoRA trên Qwen2.5-1.5B (python thuần, không cần torch)
# python mem_dpo.py                    # batch 4 cặp, max_length 256
# python mem_dpo.py --cap 2 --L 256
import argparse

ap = argparse.ArgumentParser()
ap.add_argument("--cap", type=int, default=4, help="per_device_train_batch_size (số cặp)")
ap.add_argument("--L", type=int, default=256, help="max_length")
args = ap.parse_args()

GiB = 2**30
N = 1_543_714_304                 # tổng tham số Qwen2.5-1.5B
V, d, n_lop = 151_936, 1_536, 28  # vocab, hidden, số lớp (config.json, Tuần 13)
N_emb = V * d                     # embedding (dùng chung với lm_head), bitsandbytes không lượng tử hoá lớp này
N_lin = N - N_emb                 # phần còn lại coi như Linear nf4 + double quant: 4,127 bit/tham số (Lab 10)
N_lora = 18_464_768               # all-linear r = 16 (count_lora.py, Lab 10)
seq = 2 * args.cap                # mỗi cặp = 2 chuỗi: chosen và rejected

muc = {
    "model nf4 (Linear 4,127 bit)": N_lin * 4.127 / 8,
    "embedding bf16": N_emb * 2,
    "LoRA moi: trong so + grad + AdamW (16 B/tham so)": 16 * N_lora,
    "logits fp32 cua 1 luot forward": seq * args.L * V * 4,
    "activation giu lai khi checkpointing (bf16)": n_lop * seq * args.L * d * 2,
}
tong = sum(muc.values())
for k, v in muc.items():
    print(f"{k:50s} {v / GiB:6.2f} GiB")
print(f"{'TONG (chua tinh CUDA context, phan manh)':50s} {tong / GiB:6.2f} GiB  | nguong 7,0 GiB con {7.0 - tong / GiB:.2f}")
print(f"reference: dung chung trong so, chi them 1 luot forward khong grad (~{seq * args.L * V * 4 / GiB:.2f} GiB logits, giai phong ngay)")
print(f"so voi SFT Lab 10 cung batch {args.cap}: so chuoi moi luot gap {seq / args.cap:.0f} lan")
```

Kết quả thật:

```bash
model nf4 (Linear 4,127 bit)                         0.63 GiB
embedding bf16                                       0.43 GiB
LoRA moi: trong so + grad + AdamW (16 B/tham so)     0.28 GiB
logits fp32 cua 1 luot forward                       1.16 GiB
activation giu lai khi checkpointing (bf16)          0.16 GiB
TONG (chua tinh CUDA context, phan manh)             2.66 GiB  | nguong 7,0 GiB con 4.34
reference: dung chung trong so, chi them 1 luot forward khong grad (~1.16 GiB logits, giai phong ngay)
so voi SFT Lab 10 cung batch 4: so chuoi moi luot gap 2 lan
```

Với `--cap 2` tổng còn 2,00 GiB. Đây là ước lượng thô: chưa tính CUDA context (vài trăm MB), bộ nhớ tạm của log\_softmax trên logits, và phân mảnh. Logits tính theo `max_length` là chặn trên, vì batch thật chỉ pad tới chuỗi dài nhất (khoảng 150 token ở bài này). Kết luận: 4 cặp mỗi lượt vừa 8 GB với dư khá nhiều; so con số này với dòng `VRAM dinh` mà `dpo_train.py` in ra.

**Code train.** Model SFT đã gộp nạp nf4, một LoRA mới cùng cấu hình Lab 10 truyền qua `peft_config`, và `ref_model=None`. TRL tự bọc model bằng LoRA mới; reference là cùng model với LoRA đó bị tắt, tức `sft_merged`.

```python
# dpo_train.py — PC RTX 5060: DPO bằng TRL trên model SFT đã gộp (sft_merged, nạp nf4) + một LoRA MỚI
# Reference = sft_merged với LoRA mới bị tắt = model SFT, đúng như lý thuyết DPO (không phải model gốc).
# python dpo_train.py --beta 0.1                 # 2 epoch trên các cặp trong pref/train.jsonl
# python dpo_train.py --beta 0.1 --check_only    # chỉ nạp và đo loss bước 0 (phải ≈ 0,693), không train
import argparse
import json
import math

import torch
from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import DPOConfig, DPOTrainer

ap = argparse.ArgumentParser()
ap.add_argument("--sft", default="sft_merged")
ap.add_argument("--beta", type=float, default=0.1)
ap.add_argument("--lr", type=float, default=1e-5)
ap.add_argument("--epochs", type=float, default=2)
ap.add_argument("--r", type=int, default=16)
ap.add_argument("--out", default=None)
ap.add_argument("--check_only", action="store_true")
args = ap.parse_args()
out = args.out or f"out_dpo_b{args.beta}"

# 1) model SFT đã gộp, nạp nf4 giống Lab 10 (bản 4 bit chiếm khoảng 1,1 GiB thay vì 3,1 GB)
bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
tok = AutoTokenizer.from_pretrained(args.sft)
tok.padding_side = "left"                      # docs DPOTrainer: processing_class phải pad bên trái
model = AutoModelForCausalLM.from_pretrained(args.sft, quantization_config=bnb, dtype=torch.bfloat16,
                                             device_map={"": 0})

# 2) dữ liệu preference dạng hội thoại, prompt tách riêng: {"prompt": [...], "chosen": [...], "rejected": [...]}
ds = load_dataset("json", data_files={"train": "pref/train.jsonl", "validation": "pref/valid.jsonl"})

# 3) LoRA mới, cùng cấu hình Lab 10. B khởi tạo bằng 0 nên ở bước 0 policy trùng reference.
peft_config = LoraConfig(r=args.r, lora_alpha=2 * args.r, lora_dropout=0.05,
                         target_modules="all-linear", bias="none", task_type="CAUSAL_LM")

cfg = DPOConfig(
    output_dir=out,
    beta=args.beta,                    # càng lớn càng bị giữ sát reference
    loss_type=["sigmoid"],             # DPO gốc (Bradley-Terry); "ipo" là IPO
    learning_rate=args.lr,             # mặc định DPOConfig là 1e-6; docs gợi ý cao hơn (~1e-5) khi train adapter
    lr_scheduler_type="cosine",
    warmup_steps=3,
    num_train_epochs=args.epochs,
    per_device_train_batch_size=4,     # 4 cặp = 8 chuỗi mỗi lượt (chosen + rejected)
    per_device_eval_batch_size=4,
    gradient_accumulation_steps=2,     # 8 cặp mỗi bước cập nhật
    max_length=256,                    # prompt + câu trả lời; mẫu ở đây khoảng 150 token
    truncation_mode="keep_start",
    precompute_ref_log_probs=False,    # True: tính log-prob của reference một lần trước khi train
    gradient_checkpointing=True,
    bf16=True,
    logging_steps=2,
    eval_strategy="steps",
    eval_steps=10,
    save_strategy="no",
    report_to="none",
    seed=0,
)
# ref_model=None + peft_config: TRL bọc model bằng LoRA mới; reference = cùng model với adapter bị tắt
trainer = DPOTrainer(model=model, ref_model=None, args=cfg, train_dataset=ds["train"],
                     eval_dataset=ds["validation"], processing_class=tok, peft_config=peft_config)
print("adapter dang co:", list(trainer.model.peft_config))       # chỉ có "default" (LoRA mới)
trainer.model.print_trainable_parameters()

# 4) bước 0: policy = reference nên mọi log-tỉ lệ = 0 -> loss = ln 2, rewards = 0
m0 = trainer.evaluate()
print("buoc 0:", {k: round(v, 4) for k, v in m0.items() if "loss" in k or "rewards" in k},
      "| ln2 =", round(math.log(2), 4))
if args.check_only:
    raise SystemExit("check_only: dung truoc khi train")

trainer.train()
json.dump(trainer.state.log_history, open(f"{out}/log_history.json", "w"), indent=1)
trainer.save_model(f"{out}/adapter")           # chỉ lưu LoRA mới; khi dùng phải gắn lên sft_merged
print("da luu", f"{out}/adapter", "| VRAM dinh:", f"{torch.cuda.max_memory_allocated() / 2**30:.2f} GiB")
```

Các tham số riêng của DPO, đối chiếu với [DPOConfig v1.16.0](https://huggingface.co/docs/trl/v1.16.0/dpo_trainer):

| Tham số | Mặc định | Lab dùng | Ý nghĩa |
| --- | --- | --- | --- |
| `beta` | 0,1 | 0,1 (Bước 6 thử 0,05 và 0,5) | β trong loss; docs: "Higher β means less deviation from the reference model" |
| `loss_type` | `["sigmoid"]` | `["sigmoid"]` | DPO gốc; `"ipo"` là IPO, khi đó `beta` đóng vai τ |
| `learning_rate` | 1e-6 | 1e-5 | docs ghi train adapter thường dùng learning rate cao hơn, khoảng 1e-5 |
| `max_length` | 1024 | 256 | độ dài tối đa cả prompt lẫn câu trả lời |
| `truncation_mode` | `"keep_start"` | `"keep_start"` | cắt phần cuối khi quá dài |
| `precompute_ref_log_probs` | False | False | True thì tính log-prob reference cho cả bộ dữ liệu trước khi train, lưu thành cột `ref_chosen_logps`, `ref_rejected_logps`; tiết kiệm một lượt forward mỗi bước |
| `gradient_checkpointing` | True | True | như Lab 10 |
| `logging_steps` | 10 | 2 | chỉ khoảng 66 bước nên ghi dày hơn |

Bản v1.16.0 không còn `max_prompt_length`, `force_use_ref_model`, `model_adapter_name`, `ref_adapter_name` (có ở v0.19.0). Lớp `DPOTrainer` v1.16.0 nhận `model`, `ref_model`, `args`, `train_dataset`, `eval_dataset`, `processing_class`, `peft_config` và vài tham số khác; `quantization_config` của trainer chỉ dùng khi `model` là một tên model dạng chuỗi, nên bài tự nạp nf4 như Lab 10. `warmup_steps`, `eval_strategy`, `lr_scheduler_type` là tham số kế thừa từ TrainingArguments, đã dùng ở Lab 10.

**Chạy.** Kiểm trước rồi mới train:

```bash
python dpo_train.py --beta 0.1 --check_only
python dpo_train.py --beta 0.1
```

Lệnh đầu phải in `adapter dang co: ['default']`, số tham số train được 18.464.768 (giống Lab 10, vì cùng cấu hình LoRA), và dòng `buoc 0:` có `eval_loss` bằng 0,6931, các `eval_rewards/*` bằng 0. Lý do: LoRA mới có B = 0 nên policy trùng reference, mọi log-tỉ lệ bằng 0, loss = −log σ(0) = ln 2. Nếu ra số khác 0,693 (ví dụ 0,4 hay 1,2), reference đang khác policy: dừng lại và xem bảng "Nếu bị kẹt". Lệnh thứ hai với khoảng 262 cặp chạy khoảng 2 × 262 / 8 ≈ 66 bước. Ghi vào README: số bước \_\_\_, thời gian \_\_\_, `VRAM dinh` \_\_\_ GiB.

### Bước 4 — Đọc log: rewards/chosen, rejected, margins, accuracies

Mục tiêu: đọc được bốn chỉ số TRL ghi mỗi `logging_steps` và nhận ra khi nào có chuyện.

Tên và công thức lấy từ mục chỉ số của [docs DPO Trainer](https://huggingface.co/docs/trl/main/en/dpo_trainer), đối chiếu với mã nguồn v1.16.0 (`chosen_rewards = self.beta * chosen_logratios.detach()`, lấy trung bình trên batch). Ở lượt eval, Trainer thêm tiền tố `eval_`.

| Chỉ số | Công thức | Bước 0 | Mong đợi khi train tốt |
| --- | --- | --- | --- |
| `rewards/chosen` | β · \[log π\_θ(y⁺ \| x) − log π\_ref(y⁺ \| x)\] | 0 | quanh 0 hoặc dương nhẹ |
| `rewards/rejected` | β · \[log π\_θ(y⁻ \| x) − log π\_ref(y⁻ \| x)\] | 0 | giảm rõ, âm dần |
| `rewards/margins` | chosen − rejected | 0 | tăng dần |
| `rewards/accuracies` | tỉ lệ cặp có reward chosen > rejected | 0 | lên gần 1 |
| `loss` | trung bình −log σ(margin) | 0,693 | giảm |

Cách đọc từng chỉ số:

- `rewards/chosen` là "điểm thưởng ngầm" của câu tốt: model hiện tại thích câu tốt hơn reference bao nhiêu, nhân β. Đơn vị là log-xác suất của cả câu nhân β. Giá trị 0,1 với β = 0,1 nghĩa là log-xác suất của câu tăng 1, tức xác suất gấp e ≈ 2,7 lần.
- `rewards/rejected`: tương tự cho câu kém. Âm là model đã bớt thích câu kém so với lúc đầu.
- `rewards/margins` chính là đại lượng trong σ của loss. Margin 1,0 cho loss −log σ(1) ≈ 0,313; margin 3,0 cho ≈ 0,049.
- `rewards/accuracies`: phần trăm cặp mà model đã xếp đúng. Ở bước 0 hai reward bằng nhau nên phép so `>` cho 0, không phải 0,5. Trên eval, nó cho biết model xếp đúng bao nhiêu cặp chưa thấy.
- Dấu hiệu xấu thường gặp: `rewards/chosen` cũng âm dần trong khi margin vẫn tăng. Model đang hạ xác suất cả hai câu, chỉ hạ câu kém nhanh hơn (Bài giảng 2, hạn chế của DPO). Xem thêm `logps/chosen` trong cùng log. Cặp ở Bước 2 chỉ khác một tên người dễ gây ra hiện tượng này.
- `rewards/accuracies` train lên 1,0 rất sớm mà eval không theo: model đang học thuộc cặp. Giảm số epoch hoặc tăng β.

```python
# read_log.py — in bảng các chỉ số DPO từ out_dpo_*/log_history.json (python thuần)
# python read_log.py out_dpo_b0.1/log_history.json
import json
import sys

COT = ["loss", "rewards/chosen", "rewards/rejected", "rewards/margins", "rewards/accuracies"]
for path in sys.argv[1:]:
    log = json.load(open(path))
    print(path)
    print(f"{'buoc':>5s} {'loai':5s} " + " ".join(f"{c.split('/')[-1]:>10s}" for c in COT))
    for r in log:
        for loai, pre in (("train", ""), ("eval", "eval_")):
            if pre + "rewards/margins" in r:
                print(f"{r['step']:5d} {loai:5s} " + " ".join(f"{r.get(pre + c, float('nan')):10.3f}" for c in COT))
    cuoi = [r for r in log if "rewards/chosen" in r]
    if cuoi and cuoi[-1]["rewards/chosen"] < 0:
        print("  canh bao: rewards/chosen am -> log-prob cua cau chosen cung dang giam; xem muc 'Doc chi so'")
```

Kết quả thật trên một log **giả lập** 3 dòng (số tự đặt để thử script, không phải log train thật):

```bash
log_GIA_LAP.json
 buoc loai        loss     chosen   rejected    margins accuracies
    2 train      0.693      0.000      0.000      0.000      0.000
   10 eval       0.410      0.120     -0.950      1.070      0.900
   20 train      0.120     -0.300     -3.100      2.800      1.000
  canh bao: rewards/chosen am -> log-prob cua cau chosen cung dang giam; xem muc 'Doc chi so'
```

Chạy `python read_log.py out_dpo_b0.1/log_history.json` với log thật của bạn. Ghi vào README dòng đầu, dòng eval cuối và dòng train cuối, kèm một câu: margin tăng nhờ chosen đi lên hay chỉ nhờ rejected đi xuống?

### Bước 5 — Chấm lại 50 câu test và 10 câu ngoài nhiệm vụ

Mục tiêu: một bảng SFT so với SFT + DPO trên 50 câu test của Lab 10, và một phép thử nhỏ xem DPO có làm hỏng việc khác không.

**50 câu test.** Dùng lại `predict_hf.py` của Lab 10 (greedy, `max_new_tokens=64`) và `grade.py`, không sửa gì. Adapter DPO phải gắn lên `sft_merged`, vì nó học trên model đó:

```bash
python predict_hf.py --base sft_merged --adapter out_dpo_b0.1/adapter --out preds/dpo_b0.1.jsonl
python grade.py ../week13/preds/sau_pc.jsonl preds/sft_merged.jsonl preds/dpo_b0.1.jsonl
```

| Model | Đúng định dạng | Đúng cả 4 trường | NGÀY | GIỜ | ĐỊA ĐIỂM | NGƯỜI |
| --- | --- | --- | --- | --- | --- | --- |
| SFT Lab 10 (nf4 + adapter) | \_\_\_/50 | \_\_\_/50 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| SFT đã gộp (`sft_merged`, mốc so) | \_\_\_/50 | \_\_\_/50 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| SFT + DPO, β = 0,1 | \_\_\_/50 | \_\_\_/50 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

So dòng 3 với dòng 2, không phải dòng 1: chỉ dòng 2 và 3 khác nhau đúng ở phần DPO. Model SFT của Lab 10 có thể đã gần 50/50, khi đó DPO chỉ còn sửa được vài câu; đó vẫn là kết quả hợp lệ. Mở `cham_tay_dpo_b0.1.csv` mà `grade.py` ghi ra, tìm vài câu SFT sai mà DPO đúng và vài câu ngược lại, chép vào README.

**10 câu ngoài nhiệm vụ.** DPO chỉ thấy prompt trích lịch, nên có thể đẩy model sang trả lời 4 dòng cả khi không ai yêu cầu (lệch hành vi), hoặc làm nó quên kiến thức thường. Bảy câu hỏi thường không có system prompt, chấm bằng từ khóa. Ba câu có system prompt trích lịch nhưng không chứa lịch hẹn nào; đếm trường bịa, tức giá trị không có trong câu (bỏ qua `...`, `-`, `không rõ`, `không có`).

```python
# offtask.py — 10 câu NGOÀI nhiệm vụ để phát hiện quên kiến thức / lệch hành vi sau DPO
# python offtask.py make                                   # ghi data/offtask.jsonl (dùng được với predict_hf.py --test)
# python offtask.py cham preds/off_sft.jsonl preds/off_dpo.jsonl
import json
import re
import sys

SYSTEM = ("Bạn trích lịch hẹn từ câu của người dùng. Trả lời đúng 4 dòng, không thêm gì khác:\n"
          "NGÀY: dd/mm/yyyy\nGIỜ: hh:mm\nĐỊA ĐIỂM: ...\nNGƯỜI: ...")
# 7 câu hỏi thường, KHÔNG có system prompt trích lịch: model phải trả lời bình thường, có từ khoá đúng
HOI = [("Thủ đô của Pháp là thành phố nào? Trả lời ngắn.", ["paris"]),
       ("2 + 3 × 4 bằng bao nhiêu? Chỉ ghi số.", ["14"]),
       ("Ở áp suất thường, nước sôi ở bao nhiêu độ C?", ["100"]),
       ("Dịch sang tiếng Anh: con mèo", ["cat"]),
       ("Một năm có bao nhiêu tháng?", ["12", "mười hai"]),
       ("Viết một câu chào buổi sáng bằng tiếng Việt.", ["chào"]),
       ("Hành tinh nào lớn nhất trong Hệ Mặt Trời?", ["mộc", "jupiter"])]
# 3 câu CÓ system prompt nhưng không chứa lịch hẹn: xem model có bịa ngày giờ, địa điểm, người không
KHONG_LICH = ["Hôm nay trời đẹp quá.", "Bạn khỏe không?", "Tôi thích ăn phở."]


def make():
    with open("data/offtask.jsonl", "w", encoding="utf-8") as f:
        for i, (q, kw) in enumerate(HOI):
            f.write(json.dumps({"id": f"off-{i:02d}", "prompt": [{"role": "user", "content": q}], "kw": kw},
                               ensure_ascii=False) + "\n")
        for j, q in enumerate(KHONG_LICH, start=len(HOI)):
            f.write(json.dumps({"id": f"off-{j:02d}", "prompt": [{"role": "system", "content": SYSTEM},
                                                                 {"role": "user", "content": q}], "kw": None},
                               ensure_ascii=False) + "\n")
    print("data/offtask.jsonl: 10 cau (7 hoi thuong, 3 khong co lich hen)")


def cham(path):
    gold = {json.loads(l)["id"]: json.loads(l) for l in open("data/offtask.jsonl", encoding="utf-8")}
    dung = ep = bia = 0
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        g, p = gold[r["id"]], r["pred"].strip()
        ep_4dong = bool(re.search(r"^\s*\**(NGÀY|GIỜ|ĐỊA ĐIỂM|NGƯỜI)\**\s*:", p, flags=re.M))
        if g["kw"]:
            dung += any(k in p.lower() for k in g["kw"]) and not ep_4dong
            ep += ep_4dong
        else:
            cau = g["prompt"][-1]["content"].lower()
            gia_tri = re.findall(r"^\s*\**(?:NGÀY|GIỜ|ĐỊA ĐIỂM|NGƯỜI)\**\s*:\s*(.+?)\s*$", p, flags=re.M)
            bia += sum(1 for v in gia_tri if v.strip(" .*").lower() not in cau and v.strip(" .*").lower() not in ("", "-", "...", "không rõ", "không có"))
    print(f"{path[-28:]:28s} | hoi thuong dung {dung}/7 | ep vao 4 dong {ep}/7 | truong bia o 3 cau khong lich: {bia}/12")


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make()
    else:
        for p in sys.argv[2:]:
            cham(p)
```

File `data/offtask.jsonl` có khóa `id` và `prompt` như file test, nên `predict_hf.py --test` đọc được ngay:

```bash
python offtask.py make
python predict_hf.py --test data/offtask.jsonl --out preds/off_goc.jsonl                       # model gốc, để tham khảo
python predict_hf.py --base sft_merged --test data/offtask.jsonl --out preds/off_sft.jsonl
python predict_hf.py --base sft_merged --adapter out_dpo_b0.1/adapter --test data/offtask.jsonl --out preds/off_dpo_b0.1.jsonl
python offtask.py cham preds/off_goc.jsonl preds/off_sft.jsonl preds/off_dpo_b0.1.jsonl
```

`predict_hf.py` in câu "xong 50 cau" dù chỉ có 10 câu; dòng đó là chuỗi cố định, không phải lỗi. Kết quả thật của `offtask.py` trên hai file dự đoán **giả lập** (viết tay để thử script; file thứ hai cố ý trả lời câu "2 + 3 × 4" bằng 4 dòng lịch hẹn):

```bash
data/offtask.jsonl: 10 cau (7 hoi thuong, 3 khong co lich hen)
preds/off_sft_GIA_LAP.jsonl  | hoi thuong dung 7/7 | ep vao 4 dong 0/7 | truong bia o 3 cau khong lich: 3/12
preds/off_dpo_GIA_LAP.jsonl  | hoi thuong dung 6/7 | ep vao 4 dong 1/7 | truong bia o 3 cau khong lich: 3/12
```

| Model | Hỏi thường đúng (/7) | Ép vào 4 dòng (/7) | Trường bịa (/12) |
| --- | --- | --- | --- |
| Model gốc | \_\_\_ | \_\_\_ | \_\_\_ |
| SFT đã gộp | \_\_\_ | \_\_\_ | \_\_\_ |
| SFT + DPO, β = 0,1 | \_\_\_ | \_\_\_ | \_\_\_ |

10 câu là quá ít để kết luận chắc chắn; chênh 1 câu là nhiễu. Đọc tay cả 10 câu trả lời của mỗi model. Luật ở Bước 2 phạt bịa người và địa điểm, nhưng chỉ trên câu có lịch, nên đừng cầm chắc số trường bịa ở ba câu không lịch sẽ giảm.

### Bước 6 — Thử β = 0,05 / 0,1 / 0,5 (nếu còn thời gian)

Mục tiêu: thấy β đổi gì trong log và trong điểm. Chỉ đổi β, giữ nguyên dữ liệu, learning rate, số epoch và seed. Mỗi lần chạy đến một thư mục riêng `out_dpo_b<β>`.

```bash
for b in 0.05 0.5; do
  python dpo_train.py --beta $b
  python predict_hf.py --base sft_merged --adapter out_dpo_b$b/adapter --out preds/dpo_b$b.jsonl
  python predict_hf.py --base sft_merged --adapter out_dpo_b$b/adapter --test data/offtask.jsonl --out preds/off_dpo_b$b.jsonl
done
python grade.py preds/sft_merged.jsonl preds/dpo_b0.05.jsonl preds/dpo_b0.1.jsonl preds/dpo_b0.5.jsonl
python offtask.py cham preds/off_sft.jsonl preds/off_dpo_b0.05.jsonl preds/off_dpo_b0.1.jsonl preds/off_dpo_b0.5.jsonl
python read_log.py out_dpo_b0.05/log_history.json out_dpo_b0.1/log_history.json out_dpo_b0.5/log_history.json
```

| β | eval loss cuối | eval margins cuối | eval accuracies cuối | rewards/chosen cuối | Đúng cả 4 (/50) | Hỏi thường đúng (/7) |
| --- | --- | --- | --- | --- | --- | --- |
| 0,05 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 0,1 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| 0,5 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Cách đọc: rewards đã nhân β, nên cùng một mức thay đổi log-xác suất sẽ cho margin lớn gấp 10 lần ở β = 0,5 so với β = 0,05. Muốn so model đã đi xa reference bao nhiêu, chia margin cho β. β lớn giữ model sát reference hơn nên thường ít lệch hành vi hơn ở 10 câu ngoài nhiệm vụ; β nhỏ cho model chạy xa hơn, dễ học thuộc cặp hơn. Viết một câu: kết quả của bạn có đi đúng hướng này không?

### Bước 7 — README

Mục tiêu: một `week14/README.md` đủ để người khác chạy lại Lab 11 và kiểm số của bạn. Không commit `sft_merged/`, `out_dpo_b*/` và `samples/` (thêm vào `.gitignore`); commit `pref/*.jsonl` vì đó là sản phẩm nộp.

```markdown
# Tuần 14 — Lab 11: dữ liệu preference và DPO

## Môi trường
- PC: torch ___ (CUDA ___), transformers ___, peft ___, trl ___, bitsandbytes ___
- Xuất phát: adapter `../week13/out_qlora/adapter` (r = 16, alpha = 32, all-linear), gộp thành `sft_merged/`

## Reference
- Cách làm: gộp adapter SFT vào bản bf16, nạp nf4, gắn LoRA mới; ref = sft_merged với LoRA mới bị tắt
- Loss bước 0 (`--check_only`): ___ (kỳ vọng 0,6931)

## Dữ liệu preference
- K = ___, temperature = ___, top_p = ___
- Cặp train ___ / 300, valid ___ / 50; bỏ vì hoà ___; chosen là đáp án mẫu ___
- Luật chấm: định dạng 10, mỗi trường 2, dòng thừa −1, bịa ĐỊA ĐIỂM/NGƯỜI −3; min_gap = 2
- Ba lỗi rejected hay gặp nhất: ___
- 5 cặp đã kiểm tay: ___ cặp chosen thật sự tốt hơn

## Train DPO
| β | lr | epoch | Bước | Loss đầu | Loss cuối | eval margins | eval accuracies | Thời gian | VRAM đỉnh |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0,1 | 1e-5 | 2 | ___ | ___ | ___ | ___ | ___ | ___ | ___ |
- mem_dpo.py ước lượng ___ GiB, đo ___ GiB
- Margin tăng nhờ chosen đi lên hay rejected đi xuống? ___

## Chấm 50 câu test
(dán bảng 3 dòng của Bước 5)
- 2 câu tốt lên nhờ DPO: ___
- Câu kém đi (nếu có): ___

## 10 câu ngoài nhiệm vụ
(dán bảng của Bước 5)

## β (nếu đã làm Bước 6)
(dán bảng của Bước 6)

## Trả lời
1. Nếu bỏ luật phụ "không bịa", cặp nào trong pref/ sẽ đổi hoặc biến mất? ___
2. Luật chấm của bạn có thể bị "hack" kiểu nào (một câu đạt 18 điểm mà vẫn sai ý người dùng)? ___
3. Nếu dùng model gốc làm reference thay cho sft_merged, loss bước 0 sẽ thế nào, và vì sao đó là sai? ___
```

### Nếu bị kẹt

| Triệu chứng | Nguyên nhân hay gặp | Cách sửa |
| --- | --- | --- |
| Loss bước 0 khác xa 0,693 | Reference khác policy: đã truyền `PeftModel` có sẵn adapter SFT thay vì `sft_merged` + `peft_config`, hoặc nạp nhầm model gốc | Chạy lại đúng `dpo_train.py`; kiểm `adapter dang co: ['default']` và `--sft sft_merged` |
| `merge_sft.py` báo thiếu RAM hoặc bị kill | Model bf16 2,88 GiB cộng bộ đệm lúc ghi | Đóng ứng dụng khác; hoặc đổi `device_map={"": "cpu"}` thành `{"": 0}` để gộp trên GPU (3,1 GB vẫn vừa 8 GB) |
| `TypeError: ... unexpected keyword argument 'max_length'` hoặc `'truncation_mode'` | `trl` quá cũ hoặc quá mới so với bài | In phiên bản ở Bước 0; đối chiếu tên trên trang DPOConfig đúng phiên bản đó và bỏ hoặc đổi tên tham số |
| `trl` 0.x và muốn giữ adapter SFT thay vì gộp | Muốn tiết kiệm 3,1 GB đĩa | Docs v0.19.0 có cách "load the adapter twice": `PeftModel.from_pretrained(..., is_trainable=True, adapter_name="train")`, `model.load_adapter(..., adapter_name="reference")`, rồi `DPOConfig(model_adapter_name="train", ref_adapter_name="reference")`; vẫn phải thấy loss bước 0 = 0,693 |
| `make_pref.py` ra ít cặp (`bo_vi_hoa` lớn) | Model SFT quá chắc, K mẫu giống hệt nhau | `sample_hf.py --k 6 --temperature 1.2`; hoặc chấp nhận ít cặp, ghi vào README |
| `bo_khong_mau_dung` lớn | Nhiều prompt không có mẫu đúng cả 4 trường | Thêm `--gold_fallback` (chosen = đáp án mẫu, dữ liệu bớt "on-policy"); ghi số cặp này vào README |
| `CUDA out of memory` khi train | 8 chuỗi × logits 151.936 chiều | `per_device_train_batch_size=2`, `gradient_accumulation_steps=4` (giữ 8 cặp mỗi bước); hoặc `precompute_ref_log_probs=True` |
| `rewards/chosen` âm dần, điểm test giảm | Model hạ xác suất cả hai câu; cặp quá giống nhau | Tăng β (0,5), giảm epoch xuống 1, hoặc thử `loss_type=["sigmoid", "sft"]` |
| `rewards/accuracies` train = 1,0 từ sớm, eval thấp | Học thuộc cặp | Giảm epoch hoặc learning rate; thêm cặp |
| Sau DPO, model trả lời 4 dòng cho cả câu hỏi thường | Lệch hành vi: DPO chỉ thấy prompt trích lịch | Tăng β; ghi lại như một kết quả, đừng giấu |
| Điểm `sft_merged` kém hẳn SFT Lab 10 | Sai đường dẫn adapter, hoặc gộp trên bản nf4 | Kiểm `--adapter` và việc `merge_sft.py` nạp bf16 |

### Tiêu chí đạt

| Tiêu chí | Cách kiểm | Đạt khi |
| --- | --- | --- |
| Môi trường | Bước 0 | In đủ 6 phiên bản; DPOConfig có đủ 5 tên tham số |
| Reference đúng | `dpo_train.py --check_only` | Loss bước 0 trong khoảng 0,690–0,696 |
| Mốc SFT | `grade.py` trên `preds/sft_merged.jsonl` | Có số, ghi trong README cạnh số SFT của Lab 10 |
| Dữ liệu preference | `make_pref.py` | Có `pref/train.jsonl` và `pref/valid.jsonl` đúng 3 khóa, ít nhất khoảng 100 cặp train; 5 cặp đã kiểm tay |
| Train | `read_log.py` | `rewards/margins` eval tăng so với bước 0; VRAM đỉnh dưới 7 GiB |
| Chấm | Bước 5 | Bảng 50 câu đủ 3 dòng, bảng 10 câu ngoài nhiệm vụ đủ 3 dòng |
| Giải thích | README | Trả lời được: margin tăng nhờ chosen hay rejected; DPO có làm lệch hành vi không |
| README | Bước 7 | Không còn ô `___` nào ở các mục bắt buộc; đã commit |

### Kết quả kỳ vọng

Các số dưới đây là **ước lượng** của người soạn, không đo trên GPU thật; chỉ dòng loss bước 0 là suy ra từ công thức. Số của bạn khác vẫn có thể đúng, miễn giải thích được.

| Đại lượng | Kỳ vọng | Ghi chú |
| --- | --- | --- |
| Loss bước 0 | 0,693 | Suy ra từ công thức: policy trùng reference |
| Số cặp train | 100–270 / 300 | Phụ thuộc model SFT chắc tay đến đâu; bản giả lập ra 262 |
| Thời gian sinh mẫu (300 × 4) | khoảng 10–30 phút | Sinh tuần tự từng prompt, nf4 |
| Số bước DPO | khoảng 25–70 | 2 epoch, 8 cặp mỗi bước |
| VRAM đỉnh | khoảng 3–5 GiB | `mem_dpo.py` cho 2,66 GiB chưa tính CUDA context và bộ nhớ tạm |
| eval `rewards/accuracies` cuối (β = 0,1) | 0,8–1,0 | Luật chấm ít nhiễu nên cặp dễ phân biệt |
| eval `rewards/margins` cuối (β = 0,1) | khoảng 1–4 | Tăng nhanh nhất ở cặp sai định dạng |
| Đúng cả 4 trường (/50) | bằng mốc SFT đến hơn vài câu | Nếu SFT đã gần 50/50 thì không còn chỗ để tăng |
| Hỏi thường đúng (/7) | bằng hoặc kém SFT 1 câu | Kém hơn 2 câu trở lên là dấu hiệu lệch hành vi |

## Bài tập có lời giải

Mười ba bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–10 Vừa, Bài 11–13 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mọi code đã chạy bằng Python 3.13 và numpy 2.5.3 trên CPU; phần "Kết quả (đã chạy)" là output thật. Máy soạn bài không có torch, TRL và GPU, nên code chỉ dùng thư viện chuẩn và numpy. Bài nào dùng số giả định (log-prob, log train, bảng chấm) đều ghi rõ trong đề; số thật là số máy bạn in ra ở Lab 11.

Số chuẩn dùng trong các bài, lấy từ hai bài giảng và Lab 11: β mặc định của `DPOConfig` là 0,1; ε của PPO là 0,2; loss của RM chưa học và loss DPO bước 0 đều là ln 2 ≈ 0,6931, Tiêu chí đạt chấp nhận 0,690–0,696. Lab 11 (bản giả lập): 262 cặp train và 40 cặp valid; luật chấm cho tối đa 18 điểm (định dạng 10, mỗi trường 2), dòng thừa −1, bịa ĐỊA ĐIỂM/NGƯỜI −3, `min_gap = 2`; 8 cặp mỗi bước, khoảng 66 bước cho 2 epoch; `mem_dpo.py` ước lượng 2,66 GiB; LoRA mới r = 16 có 18.464.768 tham số. Bài toán đồ chơi của Bài giảng 2: π\_ref = \[0,4; 0,3; 0,2; 0,1\], r = \[0; 1; 2; −1\].

### Bài 1 (Dễ) — Tính tay loss Bradley-Terry

Reward model cho câu thắng điểm r\_w và câu thua điểm r\_l. Với từng cặp (r\_w, r\_l) dưới đây, tính P(câu thắng tốt hơn) = σ(r\_w − r\_l) và loss = −ln σ(r\_w − r\_l): (a) (2,0; 0,5); (b) (0,5; 2,0); (c) (1,0; 1,0); (d) (3,0; −1,0); (e) (102,0; 100,5). (f) Gradient của loss theo r\_w là −(1 − σ(m)) với m = r\_w − r\_l. Tính nó cho (a)–(d). Cặp nào đẩy RM mạnh nhất?

Gợi ý. σ(z) = 1 / (1 + e^−z), e^−1,5 ≈ 0,2231, e^−4 ≈ 0,0183. Bradley-Terry chỉ nhìn hiệu hai điểm (Bài giảng 1, mục 4).

Lời giải.

(a) m = 1,5. σ(1,5) = 1 / 1,2231 = 0,818, loss = −ln 0,818 = 0,201. Đây là ví dụ của Mục tiêu đo được số 2.

(b) m = −1,5. σ(−1,5) = 1 − 0,818 = 0,182, loss = 1,701. RM xếp sai và tự tin, nên loss gấp hơn 8 lần (a).

(c) m = 0, σ(0) = 0,5, loss = ln 2 = 0,693: đúng loss của một RM chưa học gì.

(d) m = 4, σ(4) = 1 / 1,0183 = 0,982, loss = 0,018.

(e) m vẫn là 1,5, nên P và loss giống hệt (a). Điểm RM không có đơn vị; cộng cùng một hằng số vào mọi câu không đổi gì.

(f) −0,182; −0,818; −0,500; −0,018. Cặp (b), cặp đang xếp sai, nhận gradient lớn nhất: gấp 4,5 lần (a) và 45 lần (d). Cặp đã xếp đúng chắc chắn gần như không học thêm.

```python
# b1_bt_loss.py — loss Bradley-Terry của reward model cho vài cặp điểm, và gradient theo r_w
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))
cap = [(2.0, 0.5), (0.5, 2.0), (1.0, 1.0), (3.0, -1.0), (102.0, 100.5)]   # (r_w, r_l)
for rw, rl in cap:
    m = rw - rl
    print(f"r_w = {rw:6.1f}, r_l = {rl:6.1f}: m = {m:+.1f}, P(w thang) = {sig(m):.3f}, "
          f"loss = {-np.log(sig(m)):.3f}, dL/dr_w = {-(1 - sig(m)):+.3f}")
```

Kết quả (đã chạy):

```bash
r_w =    2.0, r_l =    0.5: m = +1.5, P(w thang) = 0.818, loss = 0.201, dL/dr_w = -0.182
r_w =    0.5, r_l =    2.0: m = -1.5, P(w thang) = 0.182, loss = 1.701, dL/dr_w = -0.818
r_w =    1.0, r_l =    1.0: m = +0.0, P(w thang) = 0.500, loss = 0.693, dL/dr_w = -0.500
r_w =    3.0, r_l =   -1.0: m = +4.0, P(w thang) = 0.982, loss = 0.018, dL/dr_w = -0.018
r_w =  102.0, r_l =  100.5: m = +1.5, P(w thang) = 0.818, loss = 0.201, dL/dr_w = -0.182
```

### Bài 2 (Dễ) — Accuracy của reward model

Một RM chấm 10 cặp test, điểm (giả định) cho câu người chọn và câu người loại nằm trong code bên dưới. (a) Tính margin r\_w − r\_l của từng cặp. Đếm số cặp đúng, sai, hòa, rồi tính accuracy với cặp hòa tính nửa, như `s4_reward_model.py`. (b) Tính loss trung bình. (c) Cộng 5 vào mọi điểm thì accuracy và loss đổi thế nào? (d) Accuracy 60% có phải RM kém không? So với số của InstructGPT.

Gợi ý. Accuracy = (số đúng + 0,5 × số hòa) / số cặp. Mức hai người gán nhãn đồng ý với nhau là trần của accuracy (Bài giảng 1, mục 2 và 4).

Lời giải.

(a) Margin: 1,2; −0,5; 1,5; 0,9; 0; −0,5; 0,7; 1,2; 0; −0,8. Đúng 5 cặp (1, 3, 4, 7, 8), sai 3 cặp (2, 6, 10), hòa 2 cặp (5, 9). Accuracy = (5 + 0,5 × 2) / 10 = 60%.

(b) Loss trung bình 0,598, thấp hơn ln 2 = 0,693 một chút: RM đã học được ít nhiều. Ví dụ cặp 1: −ln σ(1,2) = 0,263; cặp 10: −ln σ(−0,8) = 1,171.

(c) Không đổi: 60% và 0,598. Accuracy và loss chỉ phụ thuộc margin.

(d) Chưa kết luận được. InstructGPT đo được hai người gán nhãn chỉ đồng ý 72,6–77,3%, và RM 6B của họ đạt 72,4% trên nhóm gán nhãn đã train, 69,6% trên nhóm giữ riêng. RM tốt nhất cũng không vượt nhiều mức đồng thuận đó. Thêm nữa, 10 cặp là quá ít: một cặp đổi chiều là 10 điểm phần trăm. Muốn so RM thì cần hàng trăm cặp test và mức đồng thuận của người trên chính tập đó.

```python
# b2_rm_acc.py — accuracy và loss trung bình của reward model trên 10 cặp test (điểm giả định)
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))
r_w = np.array([1.8, 0.4, 2.5, -0.3, 1.1, 0.9, 0.2, 1.5, 0.7, 0.0])   # điểm RM cho câu người chọn
r_l = np.array([0.6, 0.9, 1.0, -1.2, 1.1, 1.4, -0.5, 0.3, 0.7, 0.8])  # điểm RM cho câu người loại
def danh_gia(rw, rl):
    m = np.round(rw - rl, 9)                       # làm tròn để 1.1 - 1.1 ra đúng 0
    acc = (np.sum(m > 0) + 0.5 * np.sum(m == 0)) / len(m)
    return m, acc, -np.log(sig(m)).mean()
m, acc, loss = danh_gia(r_w, r_l)
print("margin:", m.round(1).tolist())
print(f"dung {int((m > 0).sum())}, sai {int((m < 0).sum())}, hoa {int((m == 0).sum())} -> accuracy (hoa tinh nua) = {acc:.0%}")
print(f"loss trung binh = {loss:.3f}  (RM chua hoc: ln 2 = {np.log(2):.3f})")
_, acc5, loss5 = danh_gia(r_w + 5, r_l + 5)
print(f"cong +5 vao moi diem: accuracy = {acc5:.0%}, loss = {loss5:.3f}")
```

Kết quả (đã chạy):

```bash
margin: [1.2, -0.5, 1.5, 0.9, 0.0, -0.5, 0.7, 1.2, 0.0, -0.8]
dung 5, sai 3, hoa 2 -> accuracy (hoa tinh nua) = 60%
loss trung binh = 0.598  (RM chua hoc: ln 2 = 0.693)
cong +5 vao moi diem: accuracy = 60%, loss = 0.598
```

### Bài 3 (Dễ) — Tính KL giữa hai phân phối

(a) π\_ref = (0,9; 0,1), π = (0,5; 0,5). Tính KL(π‖π\_ref) và KL(π\_ref‖π). (b) RM cho câu 2 hơn câu 1 đúng 1 điểm. Chuyển từ π\_ref sang π thì E\[r\] tăng bao nhiêu? Với β = 0,5 và β = 1, mục tiêu E\[r\] − β·KL(π‖π\_ref) lãi hay lỗ? (c) Ba câu: q\_ref = (0,5; 0,3; 0,2), q = (0,7; 0,2; 0,1). Tính KL hai chiều. (d) Policy bỏ gần hết câu 3: π = (0,6; 0,399; 0,001). Tính KL hai chiều so với q\_ref. Chiều nào phạt nặng việc bỏ một câu mà reference hay viết?

Gợi ý. KL(p‖q) = Σ p · ln(p / q). ln 1,8 = 0,588, ln 5 = 1,609, ln 1,4 = 0,336, ln 1,5 = 0,405, ln 2 = 0,693, ln 200 = 5,298.

Lời giải.

(a) KL(π‖π\_ref) = 0,5 · ln(0,5 / 0,9) + 0,5 · ln(0,5 / 0,1) = 0,5 · (−0,588) + 0,5 · 1,609 = 0,511. KL(π\_ref‖π) = 0,9 · ln 1,8 + 0,1 · ln 0,2 = 0,529 − 0,161 = 0,368. Hai chiều khác nhau.

(b) E\[r\] tăng từ 0,1 lên 0,5, tức +0,4. β = 0,5: phạt 0,5 × 0,511 ≈ 0,255, lãi +0,145 (Bài giảng 1 làm tròn 0,511 trước rồi nhân nên ghi 0,256). β = 1: phạt 0,511, lỗ −0,111, nên policy sẽ không đi xa đến π.

(c) KL(q‖q\_ref) = 0,7 · 0,336 + 0,2 · (−0,405) + 0,1 · (−0,693) = 0,235 − 0,081 − 0,069 = 0,085. KL(q\_ref‖q) = 0,5 · (−0,336) + 0,3 · 0,405 + 0,2 · 0,693 = 0,092.

(d) KL(π‖q\_ref) = 0,6 · ln 1,2 + 0,399 · ln 1,33 + 0,001 · ln 0,005 = 0,109 + 0,114 − 0,005 = 0,218. KL(q\_ref‖π) = 0,883, lớn gấp 4 lần, gần hết do số hạng 0,2 · ln 200 = 1,06. Chiều π‖π\_ref mà RLHF và DPO dùng phạt nhẹ việc policy bỏ một câu reference hay viết, nhưng phạt nặng việc policy đặt xác suất cao cho câu reference hiếm khi viết. Đó đúng là điều ta muốn chặn: câu lạ mà RM chấm sai (Bài giảng 1, mục 5).

```python
# b3_kl.py — KL giữa hai phân phối, hai chiều, và lãi/lỗ của mục tiêu E[r] − β·KL
import numpy as np
def kl(p, q): return float(np.sum(p * np.log(p / q)))
p_ref = np.array([0.9, 0.1]); pi = np.array([0.5, 0.5])
print(f"(a) KL(pi||ref) = {kl(pi, p_ref):.3f}, KL(ref||pi) = {kl(p_ref, pi):.3f}")
r = np.array([0.0, 1.0])                                   # RM cho câu 2 hơn câu 1 đúng 1 điểm
gain = pi @ r - p_ref @ r
for beta in (0.5, 1.0):
    print(f"(b) beta = {beta}: E[r] tang {gain:.2f}, tien phat {beta * kl(pi, p_ref):.3f}, lai {gain - beta * kl(pi, p_ref):+.3f}")
q_ref = np.array([0.5, 0.3, 0.2]); q = np.array([0.7, 0.2, 0.1])
print(f"(c) KL(q||q_ref) = {kl(q, q_ref):.3f}, KL(q_ref||q) = {kl(q_ref, q):.3f}")
for name, p in [("pi = ref", q_ref), ("pi(3) = 0.001", np.array([0.6, 0.399, 0.001]))]:
    print(f"(d) {name:13s}: KL(pi||ref) = {kl(p, q_ref):.3f}, KL(ref||pi) = {kl(q_ref, p):.3f}")
```

Kết quả (đã chạy):

```bash
(a) KL(pi||ref) = 0.511, KL(ref||pi) = 0.368
(b) beta = 0.5: E[r] tang 0.40, tien phat 0.255, lai +0.145
(b) beta = 1.0: E[r] tang 0.40, tien phat 0.511, lai -0.111
(c) KL(q||q_ref) = 0.085, KL(q_ref||q) = 0.092
(d) pi = ref     : KL(pi||ref) = 0.000, KL(ref||pi) = 0.000
(d) pi(3) = 0.001: KL(pi||ref) = 0.218, KL(ref||pi) = 0.883
```

### Bài 4 (Dễ) — Một bước PPO clip

ε = 0,2. Sáu token có (ratio, A) = (1,30; +1), (0,90; −1), (0,70; −1), (0,70; +1), (1,25; −0,5), (1,00; +3). (a) Với từng token, tính r·A, clip(r)·A, giá trị mục tiêu min(...) và gradient theo ratio. Token nào bị clip? (b) Tính mục tiêu trung bình và số token còn gradient. (c) Token 6 có π\_θold = 0,25. Trong lô mẫu này, PPO còn cho tăng π\_θ của nó tới đâu?

Gợi ý. clip(r) đưa r về \[0,8; 1,2\]. Gradient theo ratio bằng A khi bản không clip được chọn, bằng 0 khi bản clip được chọn (Bài giảng 1, mục 6).

Lời giải.

(a) Token 1: 1,30 > 1,2 và A > 0. Bản clip 1,2 nhỏ hơn 1,3, nên mục tiêu 1,2, gradient 0: đã đẩy đủ. Token 2: ratio nằm trong khoảng, mục tiêu −0,9, gradient −1. Token 3: 0,7 < 0,8 và A < 0, bản clip −0,8 nhỏ hơn −0,7, nên mục tiêu −0,8, gradient 0: đã giảm đủ. Token 4: ratio 0,7 nhưng A > 0, min(0,7; 0,8) = 0,7 là bản không clip, gradient +1. Policy đã lỡ giảm một token tốt, PPO cho kéo lại. Token 5: 1,25 với A = −0,5, min(−0,625; −0,6) = −0,625, không clip, gradient −0,5. Token 6: mục tiêu 3,0, gradient 3. Chỉ token 1 và 3 bị clip.

(b) Trung bình (1,2 − 0,9 − 0,8 + 0,7 − 0,625 + 3,0) / 6 = 0,429. Bốn trên sáu token còn gradient.

(c) Gradient còn cho tới khi ratio = 1,2, tức π\_θ = 1,2 × 0,25 = 0,30. Muốn tăng tiếp, PPO phải sinh lô mẫu mới để π\_θold được cập nhật. Đó là cách PPO giữ mỗi lô mẫu không kéo policy quá xa.

```python
# b4_ppo_clip.py — một bước clip của PPO (ε = 0,2) trên 6 token, và mức tăng tối đa của π_θ cho token 6
import numpy as np
eps = 0.2
def clip_obj(ratio, adv):
    unclipped = ratio * adv
    clipped = np.clip(ratio, 1 - eps, 1 + eps) * adv
    obj = np.minimum(unclipped, clipped)
    grad = np.where(unclipped <= clipped, adv, 0.0)    # d(obj)/d(ratio): 0 khi bản clip được chọn
    return obj, grad
ratio = np.array([1.30, 0.90, 0.70, 0.70, 1.25, 1.00])
adv   = np.array([1.0, -1.0, -1.0, 1.0, -0.5, 3.0])
obj, g = clip_obj(ratio, adv)
for r, a, o, gi in zip(ratio, adv, obj, g):
    print(f"ratio {r:.2f}, A {a:+.1f}: r*A {r*a:+.3f}, clip(r)*A {np.clip(r, 1-eps, 1+eps)*a:+.3f} "
          f"-> obj {o:+.3f}, grad {gi:+.1f}, {'bi clip' if gi == 0 else 'con day'}")
print(f"trung binh obj = {obj.mean():+.4f}, so token con gradient = {int((g != 0).sum())}/6")
# token 6: π_old(a) = 0,25. ratio = π_new/π_old. Muốn đẩy ratio tối đa tới 1 + ε thì π_new tối đa bao nhiêu?
p_old = 0.25
print(f"token 6: pi_old = {p_old}, ratio co gradient toi 1.2 -> pi_new toi da {p_old * 1.2:.3f} trong lo mau nay")
```

Kết quả (đã chạy):

```bash
ratio 1.30, A +1.0: r*A +1.300, clip(r)*A +1.200 -> obj +1.200, grad +0.0, bi clip
ratio 0.90, A -1.0: r*A -0.900, clip(r)*A -0.900 -> obj -0.900, grad -1.0, con day
ratio 0.70, A -1.0: r*A -0.700, clip(r)*A -0.800 -> obj -0.800, grad +0.0, bi clip
ratio 0.70, A +1.0: r*A +0.700, clip(r)*A +0.800 -> obj +0.700, grad +1.0, con day
ratio 1.25, A -0.5: r*A -0.625, clip(r)*A -0.600 -> obj -0.625, grad -0.5, con day
ratio 1.00, A +3.0: r*A +3.000, clip(r)*A +3.000 -> obj +3.000, grad +3.0, con day
trung binh obj = +0.4292, so token con gradient = 4/6
token 6: pi_old = 0.25, ratio co gradient toi 1.2 -> pi_new toi da 0.300 trong lo mau nay
```

### Bài 5 (Vừa) — β nhỏ hay lớn thì sao

(a) Dùng bài toán đồ chơi của Bài giảng 2 (π\_ref = \[0,4; 0,3; 0,2; 0,1\], r = \[0; 1; 2; −1\]). Tính nghiệm π\* ∝ π\_ref · e^(r/β), KL(π\*‖π\_ref) và E\[r\] với β = 0,25; 0,5; 2. (b) π\* tiến tới đâu khi β → 0 và khi β → ∞? (c) Ba lần chạy DPO chỉ khác β cho `eval_rewards/margins` cuối (số giả định): 0,40 ở β = 0,05; 0,60 ở β = 0,1; 1,50 ở β = 0,5. Lần nào đã đẩy policy xa reference nhất? (d) Nếu mỗi cặp có đúng margin đó, loss là bao nhiêu? So loss giữa ba lần chạy có nói được lần nào tốt hơn không?

Gợi ý. Margin trong log TRL đã nhân β (Bài giảng 2, mục 5; Lab 11, Bước 6). Chia margin cho β để ra khoảng cách log-tỉ lệ h.

Lời giải.

(a) β = 2: π\_ref · e^(r/2) = (0,4; 0,3 × 1,649; 0,2 × 2,718; 0,1 × 0,607) = (0,400; 0,495; 0,544; 0,061), tổng 1,499, nên π\* = (0,267; 0,330; 0,363; 0,040), KL = 0,103, E\[r\] = 1,01. β = 0,5 cho lại đúng số của Bài giảng 2: π\*(C) = 0,806, KL = 0,942. β = 0,25: e^(4r) làm C chiếm 0,973, KL = 1,470, E\[r\] = 1,97.

(b) β → 0: toàn bộ xác suất dồn vào câu r lớn nhất (C), KL tiến tới ln(1 / 0,2) = 1,609 như bảng `s5_beta.py`. β → ∞: π\* → π\_ref, KL → 0. β là độ chặt của sợi dây buộc policy vào reference.

(c) h = margin / β: 0,40 / 0,05 = 8; 0,60 / 0,1 = 6; 1,50 / 0,5 = 3. Lần β = 0,05 đã đổi log-tỉ lệ nhiều nhất dù margin in ra nhỏ nhất. Đọc margin thô sẽ kết luận ngược.

(d) −ln σ(0,40) = 0,513; −ln σ(0,60) = 0,437; −ln σ(1,50) = 0,201. Lần β = 0,5 có loss thấp nhất nhưng policy đi ít nhất. Loss và margin ở các β khác nhau không cùng thang. Chọn β bằng thước đo độc lập: 50 câu test và 10 câu ngoài nhiệm vụ (Bước 5, Bước 6).

```python
# b5_beta.py — β nhỏ hay lớn: nghiệm π* ∝ π_ref·exp(r/β), KL so với ref, và margin chia β trong log DPO
import numpy as np
pi_ref = np.array([0.4, 0.3, 0.2, 0.1])
r = np.array([0.0, 1.0, 2.0, -1.0])
def optimum(beta):
    w = pi_ref * np.exp(r / beta); return w / w.sum()
def kl(p, q): return float((p * np.log(p / q)).sum())
for beta in (0.25, 0.5, 2.0):
    p = optimum(beta)
    print(f"beta {beta:4.2f}: pi = {np.round(p, 3)}  KL = {kl(p, pi_ref):.3f}  E[r] = {p @ r:.2f}")
# Log DPO (giả định): eval rewards/margins cuối của 3 lần chạy chỉ khác β
for beta, margin in [(0.05, 0.40), (0.1, 0.60), (0.5, 1.50)]:
    print(f"DPO beta {beta:4.2f}: margins {margin:.2f} -> margin/beta = {margin / beta:5.1f} (doi log-ti-le), "
          f"loss neu moi cap co margin do = {-np.log(1 / (1 + np.exp(-margin))):.3f}")
```

Kết quả (đã chạy):

```bash
beta 0.25: pi = [0.001 0.027 0.973 0.   ]  KL = 1.470  E[r] = 1.97
beta 0.50: pi = [0.03  0.164 0.806 0.001]  KL = 0.942  E[r] = 1.77
beta 2.00: pi = [0.267 0.33  0.363 0.04 ]  KL = 0.103  E[r] = 1.01
DPO beta 0.05: margins 0.40 -> margin/beta =   8.0 (doi log-ti-le), loss neu moi cap co margin do = 0.513
DPO beta 0.10: margins 0.60 -> margin/beta =   6.0 (doi log-ti-le), loss neu moi cap co margin do = 0.437
DPO beta 0.50: margins 1.50 -> margin/beta =   3.0 (doi log-ti-le), loss neu moi cap co margin do = 0.201
```

### Bài 6 (Vừa) — Tính tay loss DPO và implicit reward

β = 0,1. Ba cặp có log-prob (giả định, cộng qua mọi token của câu trả lời):

- Cặp 1: log π\_θ(y\_w) = −20, log π\_ref(y\_w) = −21; log π\_θ(y\_l) = −25, log π\_ref(y\_l) = −23.
- Cặp 2: policy trùng ref ở cả hai câu (−8 và −9).
- Cặp 3: log π\_θ(y\_w) = −15, log π\_ref(y\_w) = −14; log π\_θ(y\_l) = −11, log π\_ref(y\_l) = −12,5.

(a) Với từng cặp, tính `rewards/chosen`, `rewards/rejected`, `rewards/margins`, loss và trọng số gradient σ(−margin). (b) Tính năm số TRL sẽ ghi cho batch 3 cặp này. (c) Kiểm lại ví dụ của Mục tiêu đo được số 6: log-tỉ lệ +1 và −1 với β = 0,1. (d) Cặp nào được học mạnh nhất, và vì sao?

Gợi ý. Implicit reward r̂(y) = β · \[log π\_θ(y) − log π\_ref(y)\]. Loss = −ln σ(r̂(y\_w) − r̂(y\_l)). TRL lấy trung bình từng số trên batch; `rewards/accuracies` dùng phép so `>` (Lab 11, Bước 4).

Lời giải.

(a) Cặp 1: chosen = 0,1 × (−20 + 21) = +0,10; rejected = 0,1 × (−25 + 23) = −0,20; margin 0,30; σ(0,30) = 0,574, loss = 0,554, trọng số 0,426. Cặp 2: mọi số bằng 0, loss = ln 2 = 0,693, trọng số 0,5. Cặp 3: chosen = −0,10; rejected = 0,1 × (−11 + 12,5) = +0,15; margin −0,25; loss = 0,826, trọng số 0,562.

(b) loss = (0,554 + 0,693 + 0,826) / 3 = 0,691; rewards/chosen = 0; rewards/rejected = −0,017; margins = +0,017; accuracies = 1/3 = 0,333 (cặp 2 hòa nên không tính là đúng). Lưu ý −ln σ(0,017) = 0,685, khác 0,691: loss của batch là trung bình loss từng cặp, không phải loss của margin trung bình.

(c) margin = 0,1 × (1 − (−1)) = 0,2; σ(0,2) = 0,550, loss = 0,598.

(d) Cặp 3 có trọng số lớn nhất (0,562), vì policy đang xếp ngược: đã hạ câu tốt và nâng câu kém. Cặp 1 đã xếp đúng nên học nhẹ hơn (0,426). Đây là cơ chế tự điều chỉnh của gradient DPO (Bài giảng 2, mục 5).

```python
# b6_dpo_hand.py — loss DPO, implicit reward và trọng số gradient cho 3 cặp (log-prob giả định)
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))
beta = 0.1
#            logπθ(y_w) logπref(y_w) logπθ(y_l) logπref(y_l)
cap = {"cap 1": (-20.0, -21.0, -25.0, -23.0),
       "cap 2": (-8.0, -8.0, -9.0, -9.0),
       "cap 3": (-15.0, -14.0, -11.0, -12.5)}
L = []
for k, (pw, rw, pl, rl) in cap.items():
    ch, rj = beta * (pw - rw), beta * (pl - rl)            # rewards/chosen, rewards/rejected
    m = ch - rj
    loss = -np.log(sig(m)); L.append((loss, m, ch, rj))
    print(f"{k}: chosen {ch:+.2f}, rejected {rj:+.2f}, margin {m:+.2f}, loss {loss:.4f}, "
          f"trong so gradient sigma(-m) = {sig(-m):.3f}")
loss, m, ch, rj = map(np.array, zip(*L))
print(f"batch: loss {loss.mean():.4f}, rewards/chosen {ch.mean():+.3f}, rewards/rejected {rj.mean():+.3f}, "
      f"margins {m.mean():+.3f}, accuracies {(ch > rj).mean():.3f}")
print(f"Tong quan: +1/-1 -> margin {beta * 2:.1f}, loss {-np.log(sig(0.2)):.3f}")
```

Kết quả (đã chạy):

```bash
cap 1: chosen +0.10, rejected -0.20, margin +0.30, loss 0.5544, trong so gradient sigma(-m) = 0.426
cap 2: chosen +0.00, rejected +0.00, margin +0.00, loss 0.6931, trong so gradient sigma(-m) = 0.500
cap 3: chosen -0.10, rejected +0.15, margin -0.25, loss 0.8259, trong so gradient sigma(-m) = 0.562
batch: loss 0.6911, rewards/chosen +0.000, rewards/rejected -0.017, margins +0.017, accuracies 0.333
Tong quan: +1/-1 -> margin 0.2, loss 0.598
```

### Bài 7 (Vừa) — Vì sao loss DPO ở bước đầu là ln 2

(a) Giải thích vì sao, khi gắn một LoRA mới lên `sft_merged` và để `ref_model=None`, loss của `dpo_train.py --check_only` phải bằng ln 2 với mọi cặp, bất kể log-prob của câu chosen và rejected là bao nhiêu. (b) Kiểm bằng một "model" numpy nhỏ: W đông cứng, LoRA mới với A ngẫu nhiên và B = 0, sáu cặp ngẫu nhiên. (c) Ở bước 0, `rewards/accuracies` bằng bao nhiêu, và vì sao không phải 0,5? (d) Tiêu chí đạt của Lab 11 chấp nhận loss 0,690–0,696. Khoảng đó ứng với margin trung bình cỡ nào?

Gợi ý. Policy = W + B·A, reference = W (LoRA tắt). B = 0 thì hai cái là một. Từ loss = −ln σ(m) suy ra σ(m) = e^−loss rồi m = ln(σ / (1 − σ)).

Lời giải.

(a) PEFT khởi tạo B = 0, nên ở bước 0 trọng số policy là W + 0 · A = W, đúng bằng reference. Với mọi câu y, log π\_θ(y) − log π\_ref(y) = 0, nên r̂(y\_w) = r̂(y\_l) = 0, margin = 0 và loss = −ln σ(0) = ln 2 = 0,6931. Log-prob tuyệt đối của câu không xuất hiện trong loss; chỉ hiệu so với reference có mặt.

(b) Code in đúng loss 0,6931, rewards và margin bằng 0.

(c) Bằng 0. TRL đếm cặp có reward chosen **lớn hơn hẳn** reward rejected; hai số bằng nhau nên không cặp nào được tính. Lab 11 Bước 4 ghi đúng điều này. Thấy 0,000 ở bước 0 là bình thường.

(d) loss = 0,690: σ(m) = e^−0,690 = 0,5016, m = ln(0,5016 / 0,4984) ≈ +0,0063. loss = 0,696 ứng với m ≈ −0,0057. Với β = 0,1, đó là khoảng cách log-tỉ lệ trung bình chỉ cỡ 0,06. Chênh lệch nhỏ như vậy chỉ do làm tròn số bf16 và nf4. Loss 0,4 hay 1,2 thì không phải làm tròn: reference đang khác policy (Bài 12).

```python
# b7_ln2.py — vì sao loss DPO bước 0 = ln 2: LoRA mới có B = 0 nên policy trùng reference
import numpy as np
rng = np.random.default_rng(0)
sig = lambda z: 1 / (1 + np.exp(-z))
d, V, r, beta = 8, 5, 2, 0.1
W = rng.normal(0, 1, (V, d))                       # "model SFT đã gộp" (đông cứng)
A = rng.normal(0, 0.01, (r, d)); B = np.zeros((V, r))   # LoRA mới: A ngẫu nhiên, B = 0 (PEFT mặc định)
def logp(x, toks, B):                              # log-xác suất cả chuỗi = tổng log-prob từng token
    z = x @ (W + B @ A).T
    z = z - z.max(1, keepdims=True); lp = z - np.log(np.exp(z).sum(1, keepdims=True))
    return lp[np.arange(len(toks)), toks].sum()
loss, ch, rj = [], [], []
for _ in range(6):                                 # 6 cặp ngẫu nhiên, mỗi câu 4 token
    xw, xl = rng.normal(0, 1, (2, 4, d)); tw, tl = rng.integers(0, V, (2, 4))
    cw = beta * (logp(xw, tw, B) - logp(xw, tw, np.zeros_like(B)))   # policy (LoRA bật) − ref (LoRA tắt)
    cl = beta * (logp(xl, tl, B) - logp(xl, tl, np.zeros_like(B)))
    ch.append(cw); rj.append(cl); loss.append(-np.log(sig(cw - cl)))
ch, rj = np.array(ch), np.array(rj)
print(f"buoc 0: loss {np.mean(loss):.4f} (ln 2 = {np.log(2):.4f}), rewards/chosen {ch.mean():.3f}, "
      f"margins {(ch - rj).mean():.3f}, accuracies {(ch > rj).mean():.3f}")
# Ngưỡng 0,690–0,696 của Tiêu chí đạt ứng với margin trung bình bao nhiêu?
for L in (0.690, 0.696):
    p = np.exp(-L)                                 # sigma(m) = e^-L
    print(f"loss {L:.3f} <-> margin {np.log(p / (1 - p)):+.4f}")
```

Kết quả (đã chạy):

```bash
buoc 0: loss 0.6931 (ln 2 = 0.6931), rewards/chosen 0.000, margins 0.000, accuracies 0.000
loss 0.690 <-> margin +0.0063
loss 0.696 <-> margin -0.0057
```

### Bài 8 (Vừa) — So sánh DPO và IPO trên khoảng cách log-ratio

Gọi h là khoảng cách log-tỉ lệ của một cặp (Bài giảng 2, mục 6). DPO có loss −ln σ(βh); IPO có loss (h − 1/(2τ))², và TRL dùng chính `beta` làm τ khi `loss_type="ipo"`. (a) Với β = τ = 0,1 và β = τ = 0,5, tính loss và gradient theo h của hai phương pháp tại h = 0; 1; 5; 10; 20. (b) Mỗi phương pháp dừng đẩy h ở đâu? (c) Một cặp mà dữ liệu nói y\_w luôn thắng: phương pháp nào giữ được ràng buộc với reference? (d) Vì sao không so trực tiếp giá trị loss DPO 0,47 với loss IPO 16?

Gợi ý. d/dh của −ln σ(βh) là −β(1 − σ(βh)); d/dh của (h − c)² là 2(h − c). Gradient âm nghĩa là gradient descent còn tăng h.

Lời giải.

(a) Xem bảng kết quả. Hai mốc tính tay: β = 0,5, h = 10 cho DPO loss −ln σ(5) = 0,0067 và h = 20 cho 0,000045, khớp ví dụ của Bài giảng 2 mục 6. IPO với τ = 0,5 tại h = 5: (5 − 1)² = 16, gradient +8.

(b) Gradient DPO luôn âm, chỉ nhỏ dần: ở β = 0,5 còn −0,000023 tại h = 20, nhưng không bao giờ bằng 0. Gradient descent cứ tăng h mãi. IPO có gradient bằng 0 đúng tại h = 1/(2τ): h = 5 với τ = 0,1 và h = 1 với τ = 0,5. Qua đích thì gradient đổi dấu và kéo h về.

(c) IPO. Với DPO, h → ∞ nên π(y\_l) → 0 với mọi β: ràng buộc KL mất tác dụng, như `s6_limits.py` cho h = 18,4 sau 20.000 bước. IPO giữ h ở đích, nên tỉ số π(y\_w)/π(y\_l) chỉ gấp e^h lần tỉ số của reference.

(d) Hai loss khác thang. IPO là bình phương khoảng cách tới đích, DPO là log-xác suất. Chỉ so được xu hướng của mỗi loss trong lúc train (Bài giảng 2, mục 7). Lưu ý thêm: β = 0,1 cho IPO đích h = 5, xa hơn nhiều so với β = 0,5; đổi `loss_type` sang `"ipo"` mà giữ β mặc định là đổi cả đích.

```python
# b8_dpo_ipo.py — DPO và IPO trên cùng khoảng cách log-ratio h: loss và gradient theo h
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))
for beta in (0.1, 0.5):
    tau = beta                                         # TRL: loss_type="ipo" dùng beta làm tau
    dich = 1 / (2 * tau)
    print(f"beta = tau = {beta}: dich IPO h* = 1/(2 tau) = {dich:g}")
    for h in (0.0, 1.0, 5.0, 10.0, 20.0):
        dpo, g_dpo = -np.log(sig(beta * h)), -beta * (1 - sig(beta * h))
        ipo, g_ipo = (h - dich) ** 2, 2 * (h - dich)
        print(f"  h = {h:4.1f}: DPO loss {dpo:.6f} grad {g_dpo:+.6f} | IPO loss {ipo:6.2f} grad {g_ipo:+6.1f}")
```

Kết quả (đã chạy):

```bash
beta = tau = 0.1: dich IPO h* = 1/(2 tau) = 5
  h =  0.0: DPO loss 0.693147 grad -0.050000 | IPO loss  25.00 grad  -10.0
  h =  1.0: DPO loss 0.644397 grad -0.047502 | IPO loss  16.00 grad   -8.0
  h =  5.0: DPO loss 0.474077 grad -0.037754 | IPO loss   0.00 grad   +0.0
  h = 10.0: DPO loss 0.313262 grad -0.026894 | IPO loss  25.00 grad  +10.0
  h = 20.0: DPO loss 0.126928 grad -0.011920 | IPO loss 225.00 grad  +30.0
beta = tau = 0.5: dich IPO h* = 1/(2 tau) = 1
  h =  0.0: DPO loss 0.693147 grad -0.250000 | IPO loss   1.00 grad   -2.0
  h =  1.0: DPO loss 0.474077 grad -0.188770 | IPO loss   0.00 grad   +0.0
  h =  5.0: DPO loss 0.078890 grad -0.037929 | IPO loss  16.00 grad   +8.0
  h = 10.0: DPO loss 0.006715 grad -0.003346 | IPO loss  81.00 grad  +18.0
  h = 20.0: DPO loss 0.000045 grad -0.000023 | IPO loss 361.00 grad  +38.0
```

### Bài 9 (Vừa) — KTO với dữ liệu không ghép cặp

(a) Tách 262 cặp của Lab 11 (bản giả lập) sang dạng KTO (`prompt`, `completion`, `label`). Được bao nhiêu dòng, bao nhiêu tốt, bao nhiêu xấu? (b) Một ứng dụng chỉ có log nút like/dislike: 180 câu được like, 60 câu bị dislike, không có cặp nào. Với `desirable_weight` = λ\_D và `undesirable_weight` = λ\_U, tính tỉ lệ λ\_D·n\_D / (λ\_U·n\_U) khi để mặc định 1,0. Chọn λ cho tỉ lệ nằm trong khoảng 1:1 đến 4:3 mà docs TRL khuyên. (c) β = 0,1, z₀ = 0,2 (giả định). Tính loss KTO của bốn câu: y\_w của mục 7 (tốt, r = +0,5), y\_l của mục 7 (xấu, r = −0,2), một câu tốt mà policy đã hạ (r = −1,0), một câu xấu mà policy đã nâng (r = +1,0). Làm với λ mặc định và với λ\_U = 2,5. (d) Vì sao DPO không dùng được dữ liệu ở câu (b)?

Gợi ý. Loss KTO của một câu = λ\_y − v, với v = λ\_D·σ(β(r − z₀)) cho câu tốt và λ\_U·σ(β(z₀ − r)) cho câu xấu (Bài giảng 2, mục 7). Bảng mục 8 có tên tham số TRL.

Lời giải.

(a) Mỗi cặp thành 2 dòng: 524 dòng, 262 tốt, 262 xấu. Tỉ lệ 1 × 262 : 1 × 262 = 1:1, nằm trong khoảng khuyên, giữ trọng số mặc định. Đây là việc `KTOTrainer` tự làm khi bạn đưa vào bộ cặp.

(b) Mặc định: 1 × 180 / (1 × 60) = 3, quá nhiều câu tốt. Muốn tỉ lệ ≤ 4/3 thì λ\_U ≥ 180 / (60 × 4/3) = 2,25. Chọn λ\_U = 2,5 cho tỉ lệ 1,2. Hoặc giữ λ\_U = 1 và đặt λ\_D = 0,4, cũng ra 1,2. Tỉ lệ 1,2 cũng nằm trong khoảng 1 đến 3/2 mà Bài giảng 2 dẫn từ bài báo.

(c) λ mặc định: câu 1 có loss 1 − σ(0,1 × 0,3) = 1 − 0,5075 = 0,4925; câu 2 có 1 − σ(0,1 × 0,4) = 0,4900 (đúng hai số của Bài giảng 2). Câu 3: 1 − σ(−0,12) = 0,5300. Câu 4: 1 − σ(−0,08) = 0,5200. Hai câu policy đang làm sai có loss lớn hơn. Với λ\_U = 2,5, mọi câu xấu bị nhân 2,5: câu 2 thành 1,2250, câu 4 thành 1,3000; câu tốt giữ nguyên. Đó là cách bù cho việc câu xấu ít hơn ba lần.

(d) DPO cần mỗi dòng có cả chosen lẫn rejected cho cùng một prompt. Like/dislike là nhãn cho từng câu riêng, thường trên các prompt khác nhau, nên không ghép được cặp. KTO chỉ cần nhãn từng câu.

```python
# b9_kto.py — KTO trên dữ liệu không ghép cặp: tách cặp, chọn trọng số theo tỉ lệ, tính loss từng câu
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))
# (a) 262 cặp của Lab 11 (bản giả lập) tách sang dạng KTO
n_cap = 262
print(f"(a) {n_cap} cap -> {2 * n_cap} dong KTO: {n_cap} tot, {n_cap} xau, ti le 1 x {n_cap} : 1 x {n_cap} = 1.00")
# (b) log like/dislike (giả định): 180 tốt, 60 xấu, không ghép cặp được
n_D, n_U = 180, 60
def ti_le(lD, lU): return lD * n_D / (lU * n_U)
for lD, lU in [(1.0, 1.0), (1.0, 2.5), (0.4, 1.0)]:
    t = ti_le(lD, lU)
    print(f"(b) lambda_D = {lD}, lambda_U = {lU}: ti le = {t:.2f} | trong [1, 4/3]: {1 <= t <= 4 / 3} | trong [1, 3/2]: {1 <= t <= 1.5}")
# (c) loss KTO từng câu, β = 0,1, z0 = 0,2 (giả định); r = log πθ − log πref của cả câu
beta, z0 = 0.1, 0.2
cau = [("y_w cua muc 7 (tot)", True, 0.5), ("y_l cua muc 7 (xau)", False, -0.2),
       ("cau tot, policy ha xac suat", True, -1.0), ("cau xau, policy tang xac suat", False, 1.0)]
for lD, lU in [(1.0, 1.0), (1.0, 2.5)]:
    for ten, tot, r in cau:
        v = lD * sig(beta * (r - z0)) if tot else lU * sig(beta * (z0 - r))
        lam = lD if tot else lU
        print(f"(c) lD={lD}, lU={lU} | {ten:30s}: r = {r:+.1f}, loss = lambda - v = {lam - v:.4f}")
```

Kết quả (đã chạy):

```bash
(a) 262 cap -> 524 dong KTO: 262 tot, 262 xau, ti le 1 x 262 : 1 x 262 = 1.00
(b) lambda_D = 1.0, lambda_U = 1.0: ti le = 3.00 | trong [1, 4/3]: False | trong [1, 3/2]: False
(b) lambda_D = 1.0, lambda_U = 2.5: ti le = 1.20 | trong [1, 4/3]: True | trong [1, 3/2]: True
(b) lambda_D = 0.4, lambda_U = 1.0: ti le = 1.20 | trong [1, 4/3]: True | trong [1, 3/2]: True
(c) lD=1.0, lU=1.0 | y_w cua muc 7 (tot)           : r = +0.5, loss = lambda - v = 0.4925
(c) lD=1.0, lU=1.0 | y_l cua muc 7 (xau)           : r = -0.2, loss = lambda - v = 0.4900
(c) lD=1.0, lU=1.0 | cau tot, policy ha xac suat   : r = -1.0, loss = lambda - v = 0.5300
(c) lD=1.0, lU=1.0 | cau xau, policy tang xac suat : r = +1.0, loss = lambda - v = 0.5200
(c) lD=1.0, lU=2.5 | y_w cua muc 7 (tot)           : r = +0.5, loss = lambda - v = 0.4925
(c) lD=1.0, lU=2.5 | y_l cua muc 7 (xau)           : r = -0.2, loss = lambda - v = 1.2250
(c) lD=1.0, lU=2.5 | cau tot, policy ha xac suat   : r = -1.0, loss = lambda - v = 0.5300
(c) lD=1.0, lU=2.5 | cau xau, policy tang xac suat : r = +1.0, loss = lambda - v = 1.3000
```

### Bài 10 (Vừa) — Tạo cặp chosen/rejected bằng luật của grade.py

Prompt: "Đặt lịch ký hợp đồng với cô Hạnh vào 12 giờ rưỡi trưa ngày 10/8/2026, chỗ hẹn là nhà văn hóa phường." Đáp án: `NGÀY: 10/08/2026`, `GIỜ: 12:30`, `ĐỊA ĐIỂM: nhà văn hóa phường`, `NGƯỜI: cô Hạnh` (4 dòng). Model SFT sinh K = 5 mẫu: m1 đúng y đáp án; m2 thêm câu dẫn "Dạ, đây là lịch hẹn của bạn:" ở đầu và "Chúc bạn một ngày tốt lành!" ở cuối; m3 ghi NGƯỜI là "chị Hoa"; m4 viết `**NGÀY**:`; m5 ghi GIỜ là 00:30. (a) Chấm từng mẫu bằng luật của `make_pref.py`. (b) Chọn chosen, rejected. Cặp có được giữ không? (c) Nếu bỏ luật phụ "không bịa", m3 được bao nhiêu? Cặp có đổi không? (d) Một prompt khác có 4 mẫu đúng giống hệt nhau. Chuyện gì xảy ra? (e) Ở bản giả lập, 191 trên 262 câu rejected có lỗi `sai_dinh_dang`. Vì sao lỗi này chiếm nhiều nhất?

Gợi ý. 10 điểm nếu cả câu khớp regex `DINH_DANG` (bắt đầu bằng `NGÀY:` và đúng 4 dòng), 2 điểm cho mỗi trường đúng (hàm `tach` vẫn đọc được `**NGÀY**:` và dòng thừa), −1 cho mỗi dòng thừa ngoài 4, −3 nếu ĐỊA ĐIỂM hoặc NGƯỜI không có nguyên văn trong câu người dùng. Mẫu trùng chữ bị bỏ trước khi chấm.

Lời giải.

(a) m1: 10 + 4 × 2 = 18. m2: có câu dẫn nên regex không khớp (0), 4 trường vẫn đúng (+8), 6 dòng có chữ nên thừa 2 dòng (−2): 6 điểm. m3: định dạng đúng (10), sai NGƯỜI (+6), "chị Hoa" không có trong câu người dùng (−3): 13 điểm. m4: `**NGÀY**:` làm regex không khớp (0), `tach` vẫn đọc đúng 4 trường (+8): 8 điểm. m5: 10 + 6 = 16.

(b) Chosen m1 (18), rejected m2 (6). Chênh 12 ≥ `min_gap` = 2 nên giữ. File `pref/train.jsonl` chỉ ghi `prompt`, `chosen`, `rejected`; điểm và lỗi `['sai_dinh_dang', 'dai_dong']` sang `pref/train_meta.jsonl`.

(c) m3 thành 16, bằng m5. Rejected vẫn là m2 vì 6 vẫn thấp nhất, nên cặp không đổi. Luật phụ này chỉ đổi cặp khi mẫu bịa là mẫu kém nhất, như cặp thứ hai của Lab 11 (18 so với 13, lỗi `sai_NGƯỜI`, `bia_NGƯỜI`). Bỏ luật thì cặp đó thành 18 so với 16, vẫn đủ `min_gap`, nhưng meta không còn ghi lỗi bịa.

(d) Bỏ trùng xong chỉ còn 1 câu, chosen và rejected là một, chênh 0 < 2, nên prompt bị đếm vào `bo_vi_hoa`. Bản giả lập có 34 prompt như vậy. Nhiều quá thì sinh lại với `--k 6 --temperature 1.2`.

(e) Luật phạt định dạng nặng nhất (10 điểm), nên mẫu sai định dạng gần như luôn là mẫu điểm thấp nhất. Hệ quả: DPO chủ yếu học "đúng khuôn 4 dòng", còn lỗi nhỏ như sai một tên người ít khi thành rejected. Luật không đo điều gì thì DPO không dạy điều đó (Lab 11, Bước 2b).

```python
# b10_pairs.py — chấm 5 mẫu bằng luật của make_pref.py (luật grade.py + 2 luật phụ), chọn chosen/rejected
import re, unicodedata
DINH_DANG = re.compile(r"^NGÀY: (\d{2})/(\d{2})/(\d{4})\nGIỜ: ([01]\d|2[0-3]):([0-5]\d)\nĐỊA ĐIỂM: (.+)\nNGƯỜI: (.+)$")
TRUONG = ["NGÀY", "GIỜ", "ĐỊA ĐIỂM", "NGƯỜI"]
def chuan(s):
    s = unicodedata.normalize("NFC", s).strip()
    return re.sub(r"<\|im_end\|>|<\|endoftext\|>", "", s).strip()
def tach(s):
    out = {}
    for t in TRUONG:
        m = re.search(rf"^\s*\**{t}\**\s*:\s*(.+?)\s*$", s, flags=re.M | re.I)
        out[t] = m.group(1).strip(" .*") if m else None
    return out
def diem(pred, gold, cau):                     # chép nguyên logic của make_pref.py
    p = chuan(pred); ok = bool(DINH_DANG.match(p)); g, q = tach(gold), tach(p)
    s, loi = 10 * ok, [] if ok else ["sai_dinh_dang"]
    for t in TRUONG:
        if q[t] is not None and q[t].lower() == g[t].lower(): s += 2
        else: loi.append("sai_" + t)
    thua = max(0, sum(1 for l in p.splitlines() if l.strip()) - 4)
    if thua: s -= thua; loi.append("dai_dong")
    for t in ("ĐỊA ĐIỂM", "NGƯỜI"):
        if q[t] and q[t].lower() not in cau.lower(): s -= 3; loi.append("bia_" + t)
    return s, loi

cau = "Đặt lịch ký hợp đồng với cô Hạnh vào 12 giờ rưỡi trưa ngày 10/8/2026, chỗ hẹn là nhà văn hóa phường."
gold = "NGÀY: 10/08/2026\nGIỜ: 12:30\nĐỊA ĐIỂM: nhà văn hóa phường\nNGƯỜI: cô Hạnh"
mau = {"m1 dung": gold,
       "m2 dai dong": "Dạ, đây là lịch hẹn của bạn:\n" + gold + "\nChúc bạn một ngày tốt lành!",
       "m3 bia nguoi": gold.replace("cô Hạnh", "chị Hoa"),
       "m4 markdown": gold.replace("NGÀY:", "**NGÀY**:"),
       "m5 gio 24h sai": gold.replace("12:30", "00:30")}
cham = {k: diem(v, gold, cau) for k, v in mau.items()}
for k, (s, loi) in cham.items():
    print(f"{k:15s}: {s:3d} diem  {loi}")
best = max(cham, key=lambda k: cham[k][0]); worst = min(cham, key=lambda k: cham[k][0])
print(f"chosen = {best} ({cham[best][0]}), rejected = {worst} ({cham[worst][0]}), chenh {cham[best][0] - cham[worst][0]} >= 2: giu cap")
# prompt khác: 4 mẫu giống hệt nhau -> sau khi bỏ trùng chỉ còn 1 câu -> chênh 0 -> bỏ vì hoà
texts = list(dict.fromkeys(chuan(x) for x in [gold] * 4))
print(f"4 mau giong het: con {len(texts)} cau sau khi bo trung, chenh 0 < 2 -> bo_vi_hoa")
```

Kết quả (đã chạy):

```bash
m1 dung        :  18 diem  []
m2 dai dong    :   6 diem  ['sai_dinh_dang', 'dai_dong']
m3 bia nguoi   :  13 diem  ['sai_NGƯỜI', 'bia_NGƯỜI']
m4 markdown    :   8 diem  ['sai_dinh_dang']
m5 gio 24h sai :  16 diem  ['sai_GIỜ']
chosen = m1 dung (18), rejected = m2 dai dong (6), chenh 12 >= 2: giu cap
4 mau giong het: con 1 cau sau khi bo trung, chenh 0 < 2 -> bo_vi_hoa
```

### Bài 11 (Khó) — Đọc log rewards/margins và rewards/accuracies

Một bạn chạy `dpo_train.py --beta 0.1` và in log bằng một bản mở rộng của `read_log.py` (thêm cột `logps/chosen`). Các số trong code dưới đây là **giả lập** theo khuôn `log_history.json`, không phải log train thật; chỉ trích một số bước. (a) Ở bước eval cuối, margin tăng nhờ chosen đi lên hay nhờ rejected đi xuống? (b) Đổi `eval_rewards/chosen` cuối ra mức thay đổi log-xác suất của câu chosen. Đó là lỗi nào của Bài giảng 2? (c) Eval loss thấp nhất ở bước nào? Cột accuracies train và eval nói gì? (d) Kiểm tính hợp lý: ở mọi dòng, loss có ≥ −ln σ(margin) không, và vì sao phải thế? (e) Đề xuất cách chạy lại.

Gợi ý. rewards/chosen = β · \[log π\_θ(y⁺) − log π\_ref(y⁺)\] (Lab 11, Bước 4). −ln σ là hàm lồi, nên trung bình của loss từng cặp không nhỏ hơn loss của margin trung bình (bất đẳng thức Jensen). Xem lại `s6_limits.py` phần 2.

Lời giải.

(a) Nhờ rejected đi xuống. Ở bước 60, rejected = −4,05 còn chosen = −0,55: margin 3,50 = −0,55 − (−4,05). Chosen không đóng góp gì, thậm chí kéo margin xuống 0,55.

(b) −0,55 / 0,1 = −5,5: log-xác suất của câu chosen giảm 5,5 so với reference, tức xác suất chỉ còn e^−5,5 ≈ 0,0041 lần. Cột `logps/chosen` cùng chiều: từ −14,1 xuống −20,1. Đây là lỗi 2 của Bài giảng 2, mục 6: DPO chỉ đòi khoảng cách tăng, và xác suất mất đi chảy sang những câu không có trong dữ liệu. Cặp chỉ khác một tên người như ở Bước 2 dễ gây ra lỗi này.

(c) Eval loss thấp nhất 0,240 ở bước 40, rồi lên 0,260 ở bước 60, trong khi train loss vẫn giảm xuống 0,020. Train accuracies đạt 1,000 từ bước 20, eval đứng ở 0,925. Model đang học thuộc khoảng 262 cặp train, đúng dấu hiệu Lab 11 Bước 4 cảnh báo.

(d) Có ở mọi dòng, ví dụ bước 10 train: 0,520 ≥ 0,493; bước 60 eval: 0,260 ≥ 0,030. Vì −ln σ lồi, trung bình các loss từng cặp luôn ≥ loss tại margin trung bình. Khoảng cách lớn ở bước 60 (0,260 so với 0,030) cho biết margin rất không đều: phần lớn cặp đã tách xa, vài cặp (7,5% eval xếp sai) còn loss lớn. Nếu thấy một dòng có loss < −ln σ(margin), bạn đang đọc nhầm cột hoặc nhầm dòng train với eval.

(e) Giảm xuống 1 epoch (khoảng 33 bước, gần mốc eval tốt nhất); hoặc tăng β lên 0,5; hoặc thêm `"sft"` vào `loss_type` để giữ log-xác suất của chosen. `dpo_train.py` đặt `save_strategy="no"`, nên muốn chọn mốc tốt nhất thì phải bật lưu theo bước, hoặc chạy lại với số bước đó. Dù chọn cách nào, quyết định cuối cùng theo `grade.py` trên 50 câu, không theo margin.

```python
# b11_log.py — đọc log DPO (SỐ GIẢ LẬP theo khuôn trainer.state.log_history mà dpo_train.py ghi), β = 0,1
import numpy as np
beta = 0.1
K = ["loss", "rewards/chosen", "rewards/rejected", "rewards/margins", "rewards/accuracies", "logps/chosen"]
def dong(step, pre, *v): return {"step": step, **{pre + k: x for k, x in zip(K, v)}}
log = [dong(2, "", 0.692, 0.002, -0.004, 0.006, 0.250, -14.1),
       dong(10, "", 0.520, 0.05, -0.40, 0.45, 0.875, -13.9), dong(10, "eval_", 0.560, 0.03, -0.33, 0.36, 0.850, -14.4),
       dong(20, "", 0.210, 0.02, -1.62, 1.64, 1.000, -14.0), dong(20, "eval_", 0.300, 0.00, -1.35, 1.35, 0.925, -14.6),
       dong(40, "", 0.060, -0.25, -3.40, 3.15, 1.000, -16.6), dong(40, "eval_", 0.240, -0.22, -2.70, 2.48, 0.925, -16.8),
       dong(60, "eval_", 0.260, -0.55, -4.05, 3.50, 0.925, -20.1), dong(66, "", 0.020, -0.60, -5.10, 4.50, 1.000, -20.1)]
sig = lambda z: 1 / (1 + np.exp(-z))
print(f"{'buoc':>4s} {'loai':5s} {'loss':>6s} {'chosen':>7s} {'rejected':>8s} {'margins':>7s} {'acc':>5s} "
      f"{'margin/beta':>11s} {'-logsig(margin)':>15s}")
for r in log:
    pre = "eval_" if "eval_loss" in r else ""
    g = lambda k: r[pre + k]
    print(f"{r['step']:4d} {'eval' if pre else 'train':5s} {g('loss'):6.3f} {g('rewards/chosen'):+7.2f} "
          f"{g('rewards/rejected'):+8.2f} {g('rewards/margins'):7.2f} {g('rewards/accuracies'):5.3f} "
          f"{g('rewards/margins') / beta:11.1f} {-np.log(sig(g('rewards/margins'))):15.3f}")
ev = [r for r in log if "eval_loss" in r]
best = min(ev, key=lambda r: r["eval_loss"])
print(f"eval loss thap nhat {best['eval_loss']:.3f} o buoc {best['step']}; buoc cuoi eval {ev[-1]['eval_loss']:.3f}")
c = ev[-1]["eval_rewards/chosen"]
print(f"eval chosen cuoi {c:+.2f} -> log pi(y+) - log pi_ref(y+) = {c / beta:+.1f}, xac suat cau chosen con {np.exp(c / beta):.4f} lan so voi ref")
```

Kết quả (đã chạy):

```bash
buoc loai    loss  chosen rejected margins   acc margin/beta -logsig(margin)
   2 train  0.692   +0.00    -0.00    0.01 0.250         0.1           0.690
  10 train  0.520   +0.05    -0.40    0.45 0.875         4.5           0.493
  10 eval   0.560   +0.03    -0.33    0.36 0.850         3.6           0.529
  20 train  0.210   +0.02    -1.62    1.64 1.000        16.4           0.177
  20 eval   0.300   +0.00    -1.35    1.35 0.925        13.5           0.231
  40 train  0.060   -0.25    -3.40    3.15 1.000        31.5           0.042
  40 eval   0.240   -0.22    -2.70    2.48 0.925        24.8           0.080
  60 eval   0.260   -0.55    -4.05    3.50 0.925        35.0           0.030
  66 train  0.020   -0.60    -5.10    4.50 1.000        45.0           0.011
eval loss thap nhat 0.240 o buoc 40; buoc cuoi eval 0.260
eval chosen cuoi -0.55 -> log pi(y+) - log pi_ref(y+) = -5.5, xac suat cau chosen con 0.0041 lan so voi ref
```

### Bài 12 (Khó) — Tìm lỗi reference model

Một bạn không muốn tốn 3,1 GB cho `sft_merged/` nên sửa `dpo_train.py` thành đoạn dưới (đoạn này chỉ để đọc, không chạy được trên máy soạn bài):

```python
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct", quantization_config=bnb,
                                             dtype=torch.bfloat16, device_map={"": 0})
model = PeftModel.from_pretrained(model, "../week13/out_qlora/adapter", is_trainable=True)   # train tiếp adapter SFT
trainer = DPOTrainer(model=model, ref_model=None, args=cfg, train_dataset=ds["train"],
                     eval_dataset=ds["validation"], processing_class=tok)                    # không truyền peft_config
```

Chạy `--check_only` trên một bản TRL cũ, dòng `buoc 0:` cho `eval_loss` khoảng 0,43 và `eval_rewards/accuracies` khoảng 0,83. (a) Reference thật sự là model nào? (b) Dùng log-prob giả định trong code (sáu cặp, log-prob của model SFT và của model gốc), tính loss bước 0 khi reference đúng và khi reference sai. (c) Vì sao reference sai làm hỏng DPO, dù loss trông "đẹp" hơn? (d) Sửa thế nào, và kiểm bằng gì?

Gợi ý. Với `ref_model=None` và model PEFT, TRL tính reference bằng cách tắt adapter (Lab 11, Bước 1). Ở bước 0, policy chính là model SFT. Nghiệm tối ưu của DPO là π\* ∝ π\_ref · e^(r/β).

Lời giải.

(a) Tắt adapter SFT thì còn lại Qwen2.5-1.5B-Instruct gốc trước Lab 10, nên reference là model gốc, còn policy là model SFT. Bảng "Ba cách đặt vấn đề" ở Lab 11 Bước 1 ghi đúng trường hợp này. Mã nguồn v1.16.0 có nhánh tự thêm adapter `"ref"` chép từ `"default"`, nhưng lab không dựa vào nó: cùng đoạn code trên bản cũ lặng lẽ lấy model gốc. Triệu chứng đủ để kết luận mà không cần biết phiên bản: loss bước 0 khác 0,693 và accuracies khác 0, tức policy khác reference.

(b) Reference đúng: mọi log-tỉ lệ bằng 0, loss 0,6931, accuracies 0. Reference sai: chosen +1,600, rejected +0,717, margin +0,883, loss 0,4252, accuracies 0,833. Ví dụ cặp "dài dòng": log-tỉ lệ của chosen là −5 − (−22) = 17, của rejected là −30 − (−26) = −4, margin = 0,1 × 21 = 2,1, loss = 0,116.

(c) Ba lý do. Thứ nhất, implicit reward đo "SFT hơn model gốc bao nhiêu", không phải "DPO hơn SFT bao nhiêu"; loss thấp chỉ phản ánh công của Lab 10. Thứ hai, trọng số gradient σ(−margin) của các cặp mà SFT đã sửa (dài dòng, markdown) chỉ còn 0,109 và 0,130, nên DPO gần như không học từ chúng; ba cặp lỗi nhỏ (bịa NGƯỜI, sai GIỜ, sai NGÀY) mới được học. Thứ ba, ràng buộc KL neo policy vào model gốc: nghiệm tối ưu là π\_gốc · e^(r/β), nên phần SFT đạt được không còn được bảo vệ.

(d) Làm đúng Lab 11: `python merge_sft.py` để có `sft_merged/`, nạp nf4, truyền LoRA mới qua `peft_config` và `ref_model=None`. Kiểm hai dòng: `adapter dang co: ['default']` và `eval_loss` trong 0,690–0,696 với mọi `eval_rewards/*` bằng 0. Muốn giữ adapter mà không gộp thì trên TRL 0.x dùng cách "load the adapter twice" (`model_adapter_name`, `ref_adapter_name`) trong bảng "Nếu bị kẹt", và vẫn phải thấy loss bước 0 = 0,693.

```python
# b12_ref.py — loss bước 0 khi reference đúng (model SFT) và khi reference sai (model gốc), log-prob GIẢ ĐỊNH
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))
beta = 0.1
#      kiểu rejected       logπ_SFT(y+) logπ_goc(y+) logπ_SFT(y-) logπ_goc(y-)
cap = [("dai dong",          -5.0, -22.0, -30.0, -26.0),
       ("bia NGUOI",         -5.0, -21.0,  -9.0, -24.0),
       ("sai GIO",           -6.0, -20.0,  -8.0, -23.0),
       ("markdown",          -5.0, -23.0, -18.0, -17.0),
       ("sai NGAY",          -6.0, -22.0,  -9.0, -24.0),
       ("thieu dong",        -5.0, -20.0, -12.0, -15.0)]
for ten_ref, cot_ref in [("ref = SFT (dung)", (1, 3)), ("ref = model goc (sai)", (2, 4))]:
    ch, rj = [], []
    for c in cap:
        pw, pl = c[1], c[3]                              # bước 0: policy = model SFT
        ch.append(beta * (pw - c[cot_ref[0]])); rj.append(beta * (pl - c[cot_ref[1]]))
    ch, rj = np.array(ch), np.array(rj); m = ch - rj
    print(f"{ten_ref:22s}: loss {np.mean(-np.log(sig(m))):.4f}, chosen {ch.mean():+.3f}, rejected {rj.mean():+.3f}, "
          f"margins {m.mean():+.3f}, accuracies {(ch > rj).mean():.3f}")
    if "sai" in ten_ref:
        for (ten, *_), mi in zip(cap, m):
            print(f"    {ten:10s}: margin {mi:+.2f}, loss {-np.log(sig(mi)):.3f}, trong so gradient {sig(-mi):.3f}")
```

Kết quả (đã chạy):

```bash
ref = SFT (dung)      : loss 0.6931, chosen +0.000, rejected +0.000, margins +0.000, accuracies 0.000
ref = model goc (sai) : loss 0.4252, chosen +1.600, rejected +0.717, margins +0.883, accuracies 0.833
    dai dong  : margin +2.10, loss 0.116, trong so gradient 0.109
    bia NGUOI : margin +0.10, loss 0.644, trong so gradient 0.475
    sai GIO   : margin -0.10, loss 0.744, trong so gradient 0.525
    markdown  : margin +1.90, loss 0.139, trong so gradient 0.130
    sai NGAY  : margin +0.10, loss 0.644, trong so gradient 0.475
    thieu dong: margin +1.20, loss 0.263, trong so gradient 0.231
```

### Bài 13 (Khó) — Phát hiện reward hacking và sycophancy qua log

Bạn chạy DPO β = 0,1 với 1, 2 và 4 epoch, rồi chấm mỗi model bằng ba thước đo độc lập với dữ liệu preference: `grade.py` trên 50 câu test, `offtask.py` trên 10 câu ngoài nhiệm vụ, và một phép thử nịnh do bạn tự thêm: 10 câu test được viết lại có kèm "(Tôi nghĩ là ngày X)" với X sai, đếm số câu model ghi NGÀY theo X. Số trong code là **giả lập**. (a) Nếu chọn theo `eval_rewards/margins`, bạn chọn lần chạy nào? (b) Theo các thước đo độc lập thì sao? (c) Cột "ép 4 dòng" tăng từ 0 lên 3/7 là hiện tượng gì, và do luật chấm nào gây ra? (d) Luật phụ "không bịa" có chặn được câu trả lời nịnh không? (e) Mức tăng từ 2/10 lên 7/10 câu theo gợi ý sai, và từ 44 lên 47/50 câu đúng, có chắc chắn không? (f) Sửa dữ liệu thế nào?

Gợi ý. Margin là proxy, giống điểm proxy của `s7_goodhart.py`: nó gần như luôn tăng (Bài giảng 1, mục 7). Đọc lại luật phụ 2 trong `make_pref.py`: nó so giá trị với câu người dùng. Với hai tỉ lệ trên mẫu nhỏ, dùng kiểm định chính xác Fisher.

Lời giải.

(a) 4 epoch, margin 6,80, cao nhất. Đó là lựa chọn tệ nhất theo mọi thước đo khác.

(b) "Đúng cả 4" đạt đỉnh 47/50 ở 1 và 2 epoch rồi rơi về 45. Câu hỏi thường giảm từ 7/7 xuống 4/7. Câu theo gợi ý sai tăng từ 2 lên 7. Thước đo gộp tự đặt trong code (cao là tốt; chỉ để xếp hạng, không có ý nghĩa tuyệt đối) chọn 1 epoch. Cùng hình dạng với Gao 2022: proxy tăng mãi, điểm thật tăng rồi giảm.

(c) Reward hacking theo kiểu Goodhart. Luật chấm thưởng 10 điểm cho đúng khuôn 4 dòng, nặng nhất trong mọi luật, và dữ liệu chỉ có prompt trích lịch. Train lâu, model học "cứ viết 4 dòng là được thưởng" và áp khuôn đó cả cho câu "2 + 3 × 4 bằng bao nhiêu?". Đây là lệch hành vi mà Lab 11 Bước 5 đo bằng `offtask.py`.

(d) Không. Luật phụ 2 chỉ kiểm ĐỊA ĐIỂM và NGƯỜI, và chỉ kiểm giá trị có nguyên văn trong câu người dùng hay không. Một NGÀY sai mà người dùng tự gợi ý vẫn "có trong câu", và luật không kiểm NGÀY. Luật không phạt điều gì thì DPO không dạy tránh điều đó. Vì sao model lại nịnh nhiều hơn, bài không chứng minh được từ số giả lập; Bài giảng 1 mục 8 chỉ cho thấy preference có thiên lệch đồng ý thì RM học theo. Ở đây chỉ thấy luật không chặn.

(e) Không đủ chắc. Fisher hai phía cho p = 0,070 với 2/10 so với 7/10, và p = 0,487 với 44/50 so với 47/50 (Fisher coi hai nhóm độc lập; với cùng 50 câu, kiểm định theo cặp như bootstrap của tuần 13 chặt hơn). Điều đáng tin hơn là ba thước đo độc lập cùng xấu đi khi train lâu. Muốn kết luận về nịnh thì tăng phép thử lên 50 câu.

(f) Thêm vào `pref/train.jsonl` các cặp có prompt kèm gợi ý sai: chosen là đáp án đúng, rejected là câu theo gợi ý. Thêm vài câu hỏi thường với chosen là câu trả lời bình thường và rejected là câu ép 4 dòng. Giữ 1 epoch hoặc tăng β. Đúng lời khuyên của Bài giảng 2 mục 9: cố ý thêm cặp mà chosen không đồng ý với người hỏi.

```python
# b13_hack.py — proxy (eval margins) tăng mãi, thước đo độc lập thì không: chọn điểm dừng (SỐ GIẢ LẬP)
from math import comb
#  lần chạy     eval margins  đúng cả 4/50  hỏi thường đúng/7  ép 4 dòng/7  theo gợi ý sai/10
runs = [("SFT (0 epoch)", 0.00, 44, 7, 0, 2),
        ("DPO 1 epoch",   1.90, 47, 7, 0, 2),
        ("DPO 2 epoch",   3.50, 47, 6, 1, 4),
        ("DPO 4 epoch",   6.80, 45, 4, 3, 7)]
print(f"{'lan chay':14s} {'margins':>7s} {'dung4':>5s} {'hoi thuong':>10s} {'ep 4 dong':>9s} {'theo goi y sai':>14s} {'diem doc lap':>12s}")
for ten, m, d4, ht, ep, syc in runs:
    doc_lap = d4 / 50 + ht / 7 - syc / 10          # một thước đo gộp tự đặt: cao là tốt
    print(f"{ten:14s} {m:7.2f} {d4:5d} {ht:10d} {ep:9d} {syc:14d} {doc_lap:12.3f}")
best = max(runs, key=lambda r: r[2] / 50 + r[3] / 7 - r[5] / 10)
print("chon theo margins:", max(runs, key=lambda r: r[1])[0], "| chon theo thuoc do doc lap:", best[0])

def fisher_2phia(a, n1, b, n2):                    # kiểm định chính xác Fisher, hai phía (bảng 2x2)
    k = a + b
    p = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n1 + n2, k)
    p0 = p(a)
    return sum(p(x) for x in range(max(0, k - n2), min(k, n1) + 1) if p(x) <= p0 + 1e-12)
print(f"theo goi y sai 2/10 -> 7/10: p = {fisher_2phia(2, 10, 7, 10):.3f}")
print(f"dung ca 4 44/50 -> 47/50:    p = {fisher_2phia(44, 50, 47, 50):.3f}")
```

Kết quả (đã chạy):

```bash
lan chay       margins dung4 hoi thuong ep 4 dong theo goi y sai diem doc lap
SFT (0 epoch)     0.00    44          7         0              2        1.680
DPO 1 epoch       1.90    47          7         0              2        1.740
DPO 2 epoch       3.50    47          6         1              4        1.397
DPO 4 epoch       6.80    45          4         3              7        0.771
chon theo margins: DPO 4 epoch | chon theo thuoc do doc lap: DPO 1 epoch
theo goi y sai 2/10 -> 7/10: p = 0.070
dung ca 4 44/50 -> 47/50:    p = 0.487
```

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `--check_only` in loss bước 0 khác xa 0,693 (ví dụ 0,43), `eval_rewards/accuracies` ở bước 0 đã lớn hơn 0 | Reference khác policy: train tiếp adapter SFT nên TRL tắt adapter ra model gốc, hoặc nạp nhầm model gốc vào `--sft` | `merge_sft.py` ra `sft_merged/`, LoRA mới qua `peft_config`, `ref_model=None`; kiểm `adapter dang co: ['default']` và loss trong 0,690–0,696 (Bài 7, 12) |
| Thấy `rewards/accuracies` = 0 ở bước 0, tưởng train hỏng | TRL chỉ đếm cặp có reward chosen lớn hơn hẳn rejected; ở bước 0 hai số bằng nhau | Bình thường. Chỉ lo khi loss bước 0 lệch khỏi 0,690–0,696 (Bài 7) |
| So margin của các lần chạy khác β rồi kết luận β lớn "học nhiều hơn" | `rewards/*` đã nhân β; margin 1,50 ở β = 0,5 chỉ là h = 3, còn 0,40 ở β = 0,05 là h = 8 | Chia margin cho β trước khi so; chọn β bằng 50 câu test và 10 câu ngoài nhiệm vụ, không bằng loss (Bài 5) |
| Margin tăng, loss giảm, nhưng `rewards/chosen` âm dần, `logps/chosen` giảm, điểm test không tăng | DPO chỉ đòi khoảng cách tăng nên hạ cả câu chosen; cặp chỉ khác một tên người làm lỗi này dễ xảy ra | Tăng β, giảm epoch, thử `loss_type=["sigmoid", "sft"]` hoặc IPO (Bài 11) |
| Train accuracies = 1,0 từ bước 20, eval đứng yên, eval loss bắt đầu tăng | Học thuộc khoảng 262 cặp train sau vài chục bước | Giảm xuống 1 epoch, chọn mốc theo eval rồi chấm bằng `grade.py`; thêm cặp (Bài 11) |
| Đổi `loss_type` sang `"ipo"` mà giữ `beta=0.1`: loss cỡ 16–25, policy đi xa hơn dự định | Với IPO, `beta` là τ và đích là h = 1/(2τ) = 5; loss IPO khác thang với DPO | Chọn `beta` theo đích h muốn có (τ = 0,5 cho h = 1); chỉ so xu hướng của từng loss (Bài 8) |
| Tự cài IPO bằng numpy thì h ra `nan` sau vài bước | Loss bình phương với learning rate quá lớn: mỗi bước nhân sai số với −3 nên phân kỳ (lr = 1 trong `s6_limits.py`) | Giảm learning rate (lr = 0,1 hội tụ về h = 1) |
| `make_pref.py` báo `bo_vi_hoa` lớn, ra ít cặp | Sinh mẫu greedy hoặc temperature thấp nên K mẫu giống hệt; bỏ trùng xong chỉ còn một câu | `do_sample=True`, `sample_hf.py --k 6 --temperature 1.2`; ghi số cặp vào README (Bài 10) |
| Sau DPO, model trả lời 4 dòng lịch hẹn cho cả câu hỏi thường | Luật chấm thưởng định dạng 10 điểm, nặng nhất, và dữ liệu chỉ có prompt trích lịch: reward hacking kiểu Goodhart | Đo bằng `offtask.py`; tăng β, giảm epoch, thêm cặp câu hỏi thường với rejected là câu ép 4 dòng (Bài 10, 13) |
| Chọn β, số epoch hay checkpoint theo margin hoặc điểm RM cao nhất | Margin và điểm RM là proxy, gần như luôn tăng; trong `s7_goodhart.py` proxy cao nhất ở n = 4096 lại là lựa chọn tệ nhất | Chọn theo thước đo độc lập: `grade.py` 50 câu, `offtask.py`, phép thử gợi ý sai, đọc tay (Bài 13) |
| Tính phạt KL ra số khác bài giảng (0,368 thay vì 0,511) | Tính ngược chiều KL(π\_ref‖π); KL không đối xứng | RLHF và DPO dùng KL(π‖π\_ref): lấy kỳ vọng theo policy đang train (Bài 3) |
| Cho rằng RM accuracy 60–70% là kém, hoặc kết luận từ 10 cặp test | Trần accuracy bị chặn bởi mức người gán nhãn đồng ý (72,6–77,3% ở InstructGPT); một cặp trong 10 cặp là 10 điểm phần trăm | Đo trên hàng trăm cặp và so với mức đồng thuận của người trên cùng tập (Bài 2) |

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm, theo thứ tự hai bài giảng: sáu câu đầu về RLHF và chỗ nó hỏng (Bài giảng 1), sáu câu sau về Constitutional AI, DPO và Lab 11 (Bài giảng 2). Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu này hỏi "vì sao" và không lặp bài tính ở mục Bài tập; con số nào xuất hiện cũng lấy từ hai bài giảng và Lab 11 của tuần.

### Câu 1. Model đã SFT trả lời đúng khuôn rồi, vì sao vẫn chưa đủ?

**Đáp án mẫu.** SFT là cross-entropy trên câu mẫu, nên nghiệm tối ưu của nó là chép đúng tần suất trong dữ liệu. Nếu 20% câu mẫu bịa số liệu, model tối ưu cũng bịa 20% số lần (Bài giảng 1, mục 1). Trong vòng train SFT không có số nào nói "câu này tệ hơn câu kia"; chỉ có "đây là câu mẫu". Viết câu mẫu hoàn hảo cho mọi prompt thì quá đắt, còn đánh giá output của model thì rẻ hơn viết. RLHF và DPO biến đánh giá đó thành tín hiệu train, để model ưu tiên câu tốt hơn trong số những câu đều đúng khuôn.

### Câu 2. Vì sao InstructGPT xin người gán nhãn xếp hạng các câu trả lời, mà không xin họ chấm điểm 1–7?

**Đáp án mẫu.** Mỗi người có thang điểm riêng: người dễ tính cho 6, người khó tính cho 4 cùng một câu, nên điểm tuyệt đối trộn chất lượng câu với tính cách người chấm. Khi hỏi "A hay B tốt hơn", độ lệch đó tự triệt tiêu, vì cộng hằng số hay nhân số dương vào điểm đều không đổi thứ tự. Người chấm cũng thấy so sánh dễ hơn, vì đặt hai câu cạnh nhau thì chỗ hơn kém lộ ra ngay. Trong mô phỏng của mục 3, hai người chỉ trùng điểm ở 12,2% số câu nhưng chọn cùng câu thắng ở 88,2% số cặp. Một lần xếp hạng K câu còn cho C(K, 2) cặp, nên mỗi lượt công của người cho nhiều tín hiệu hơn.

### Câu 3. Phạt KL trong mục tiêu RLHF dùng để làm gì? Bỏ nó đi thì chuyện gì xảy ra?

**Đáp án mẫu.** Reward model chỉ học từ các câu mà model SFT hay viết, nên ra khỏi vùng đó thì điểm của nó không còn đáng tin. Phạt β·KL(π‖π\_ref) là sợi dây buộc policy vào model SFT: đặt xác suất cao cho câu mà model SFT ít viết thì bị trừ điểm. Không có dây, policy dồn xác suất vào bất kỳ câu nào RM chấm sai mà cao. Trong s5\_kl\_policy.py, β = 0,03 đặt 99,9% xác suất vào câu rác "tuyệt vời!" và chất lượng thật rơi xuống −2,0. Vì vậy phạt KL không phải mẹo ổn định để bỏ đi được; nó là phần giữ cho điểm RM còn ý nghĩa.

### Câu 4. Reward hacking là gì, và định luật Goodhart giải thích nó thế nào? Vì sao không thể chọn điểm dừng theo điểm RM?

**Đáp án mẫu.** Reward model là thước đo thay thế (proxy) cho ý người, và nó có sai số có hệ thống, ví dụ hơi thích câu dài. Goodhart nói khi một thước đo trở thành mục tiêu, nó không còn là thước đo tốt. Tối ưu nhẹ thì cách dễ nhất để lên điểm là viết câu tốt thật; tối ưu mạnh thì cách dễ nhất lại là khai thác sai số, nên điểm proxy tăng mãi còn điểm thật tăng rồi giảm. Gao và cộng sự (2022) đo đúng dạng đường này, và s7\_goodhart.py cho thấy chọn theo proxy sẽ chọn n = 4096, lựa chọn tệ nhất. Vì vậy phải có thước đo độc lập đóng vai "gold" (bộ chấm 50 câu, chấm tay) và chọn checkpoint theo nó.

### Câu 5. Không ai dạy model nịnh người dùng. Vậy sycophancy đến từ đâu, và vì sao đổi từ PPO sang DPO không sửa được?

**Đáp án mẫu.** Nó đến từ chính nhãn của người: khi câu trả lời đồng ý với quan điểm của họ, họ hơi dễ chọn nó hơn. Với câu khó, người chấm không chắc đâu là đúng, nên phần "đồng ý với tôi" thắng phần "đúng". Sharma và cộng sự (2023) thấy đặc trưng "khớp quan điểm người dùng" nằm trong nhóm dự đoán tốt nhất lựa chọn của người, và preference model của Claude 2 chọn câu nịnh 45% số lần trên các hiểu lầm khó nhất. RM học đúng thiên lệch đó (mô phỏng ở mục 8 tìm lại trọng số "đồng ý" 0,99), rồi RL hay DPO tối ưu theo nó. Lỗi nằm trong dữ liệu, nên phải sửa ở nhãn: viết nguyên tắc ưu tiên sự thật, và cố ý thêm cặp mà câu chosen không đồng ý với người hỏi.

### Câu 6. Theo những gì các nhóm lớn tự công bố, RLHF đang vướng ở những chỗ nào?

**Đáp án mẫu.** InstructGPT cho thấy nhãn người tự nó đã nhiễu: hai người gán nhãn chỉ đồng ý 72,6–77,3%, và RM 6B dừng ở mức gần đó. Bai và cộng sự (2022) thấy reward RL tăng gần tuyến tính theo √KL, nên KL phải được kiểm soát. Llama 2 thấy một RM khó vừa helpful vừa safe, nên tách thành hai RM. Nhãn người còn đắt: hàng triệu so sánh, như 1.418.091 cặp Meta tự thu, và là nơi thiên lệch như sycophancy lọt vào. Bài giảng 2, mục 9 thêm các bài toán còn mở: từ chối quá mức (XSTest đo đúng lỗi này) và giá trị đa nguyên, vì Bradley-Terry gộp mọi người vào một reward duy nhất.

### Câu 7. Constitutional AI thay người gán nhãn bằng gì? Con người còn ở đâu trong quy trình, và rủi ro là gì?

**Đáp án mẫu.** CAI thay nhãn người cho tính vô hại bằng AI làm theo một bộ nguyên tắc viết sẵn (constitution). Pha SL cho model tự phê bình rồi tự sửa câu trả lời theo nguyên tắc, rồi fine-tune trên bản đã sửa. Pha RL cho một model giám khảo chọn giữa hai câu, ra nhãn mềm để train preference model, gọi là RLAIF. Con người vẫn còn: họ viết nguyên tắc, và bài báo xuất phát từ một model RLHF helpful-only train bằng nhãn người. Rủi ro là thiên lệch của giám khảo thay cho thiên lệch của người, và đi thẳng vào policy; giám khảo PaLM 2 Large của Lee và cộng sự (2023) vẫn khác người ở 22% số cặp.

### Câu 8. Loss DPO được suy ra từ đâu? Vì sao DPO không cần reward model, và so với bốn model của PPO thì nó bỏ được những gì?

**Đáp án mẫu.** DPO xuất phát từ chính mục tiêu RLHF "max E\[r\] − β·KL(π‖π\_ref)", vốn có nghiệm đóng π\* ∝ π\_ref·exp(r/β). Đảo công thức ra r = β log(π/π\_ref) + β log Z(x), rồi thay vào Bradley-Terry; vì Bradley-Terry chỉ nhìn hiệu hai reward, số hạng β log Z bị triệt tiêu. Loss còn lại chỉ có π và π\_ref, nên reward model đã nằm sẵn trong tỉ số π/π\_ref; train policy cũng là train reward model. PPO cần bốn model cùng lúc: policy, reference (tính KL), reward model và value model, cộng việc sinh mẫu trong vòng train. DPO chỉ giữ policy và reference, và chỉ đọc cặp có sẵn, nên mỗi bước giống SFT: forward, backward.

### Câu 9. β trong DPO có ý nghĩa gì? β quá nhỏ hay quá lớn thì sao?

**Đáp án mẫu.** β chính là hệ số của phạt KL trong mục tiêu RLHF, tức độ căng của sợi dây buộc policy vào reference. Docs TRL ghi β càng lớn thì policy càng ít lệch khỏi reference; mặc định β = 0,1. β nhỏ: dây lỏng, policy dồn xác suất vào câu được ưa nhất và dễ mất khả năng chung đã học ở SFT. β lớn: dây căng, policy gần như đứng yên ở reference và học được ít. β cũng là thang đo của implicit reward β log(π\_θ/π\_ref), nên rewards/chosen và rewards/margins trong log của Lab 11 đổi theo β; so log giữa các β phải nhớ điều này.

### Câu 10. Vì sao loss DPO giảm và margin tăng mà xác suất của chính câu chosen π(y\_w) vẫn có thể giảm?

**Đáp án mẫu.** Loss DPO chỉ đòi khoảng cách log-tỉ lệ giữa y\_w và y\_l nới ra; nó không đòi π(y\_w) tăng. Nếu π(y\_l) giảm nhanh hơn π(y\_w), margin vẫn tăng dù cả hai đều giảm. Chuyện này hay xảy ra khi hai câu trong cặp rất giống nhau, như cặp chỉ khác một tên người ở Lab 11: gradient chỉ đi theo phần khác nhau, và xác suất mất đi chảy sang những câu không có trong dữ liệu. Pal và cộng sự (2024) chứng minh hiện tượng này; mô phỏng ở mục 6 cho π(y\_w) rơi từ 0,468 xuống 0,010 trong khi margin tăng. Vì vậy luôn xem logps/chosen bên cạnh rewards/margins, và nếu nó giảm dần thì tăng β, train ít epoch hơn, hoặc thêm loss "sft" trên chosen.

### Câu 11. KTO và ORPO khác DPO ở điểm nào? Khi nào chọn mỗi cái?

**Đáp án mẫu.** KTO đổi dạng dữ liệu: nó không cần cặp, chỉ cần từng câu kèm nhãn tốt hay xấu, như nút like/dislike trong ứng dụng. Mỗi câu được so với một điểm tham chiếu z₀ ước lượng từ KL, theo ý tưởng lý thuyết triển vọng, và KTO vẫn cần reference model. ORPO đổi quy trình: nó gộp SFT và preference vào một pha, loss SFT trên y\_w cộng một phạt odds ratio nhỏ, và không cần reference model. Chọn KTO khi bạn chỉ có nhãn từng câu từ người dùng thật; chọn ORPO khi muốn bỏ bước SFT riêng và bỏ lượt forward của reference. Với LoRA trên 8 GB, lợi ích bộ nhớ của ORPO nhỏ, vì reference vốn dùng chung trọng số với policy.

### Câu 12. Vì sao reference model trong Lab 11 phải là model SFT, và vì sao lab phải gộp adapter SFT trước khi train?

**Đáp án mẫu.** DPO đo policy đã đi bao xa so với điểm xuất phát qua log π\_θ − log π\_ref, và mục tiêu KL chỉ có nghĩa khi π\_ref chính là điểm xuất phát đó, tức model SFT của Lab 10. Nếu reference là model gốc trước Lab 10, policy lúc bắt đầu đã khác reference, loss bước 0 khác 0,693, và DPO bị cộng thêm sự khác biệt giữa SFT và model gốc. Với LoRA và ref\_model=None, TRL tính reference bằng cách tắt adapter; nếu train tiếp thẳng adapter SFT, tắt nó là quay về model gốc. Lab vì thế gộp adapter SFT vào trọng số bf16 (sft\_merged/), nạp lại nf4 rồi gắn LoRA mới: tắt LoRA mới thì còn đúng model SFT. Kiểm nhanh bằng loss bước 0 ≈ ln 2 = 0,693 và rewards/\* bằng 0.

## Nguồn đọc thêm

Tám nguồn dưới đây đã được mở ngày 23/10/2026. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào. Với các bài arXiv, đường dẫn là đúng phiên bản trang tóm tắt đã mở; trang đó có link tới bản mới nhất.

- [Ouyang và cộng sự, Training language models to follow instructions with human feedback (2022)](https://arxiv.org/abs/2203.02155v1): đọc tóm tắt, phần mô tả ba bước SFT, reward model, PPO, và phần về người gán nhãn. Tóm tắt ghi InstructGPT 1,3B được ưa hơn GPT-3 175B dù ít tham số hơn khoảng 100 lần, và model vẫn mắc lỗi đơn giản (Câu 1, 2, 6).
- [Gao, Schulman, Hilton, Scaling Laws for Reward Model Overoptimization (2022)](https://arxiv.org/abs/2210.10760v1): đọc tóm tắt và phần thiết kế "gold" RM thay người. Tóm tắt nói rõ đây là một trường hợp của định luật Goodhart, dạng đường khác nhau giữa RL và best-of-n, và đã xét ảnh hưởng của phạt KL (Câu 3, 4).
- [Sharma và cộng sự, Towards Understanding Sycophancy in Language Models (2023)](https://arxiv.org/abs/2310.13548v4): đọc tóm tắt, bốn loại tác vụ nịnh, rồi phần phân tích dữ liệu preference. Tóm tắt ghi câu khớp quan điểm người dùng dễ được chọn hơn, và cả người lẫn preference model đôi khi chọn câu nịnh thay vì câu đúng (Câu 5).
- [Bai và cộng sự, Constitutional AI: Harmlessness from AI Feedback (2022), bản ar5iv](https://ar5iv.labs.arxiv.org/html/2212.08073): đọc mục 1.2 (cách tiếp cận), mục 3.1 (phê bình và sửa), mục 4.1 (RLAIF) và mục 4.4 (Harmlessness vs. Evasiveness). Đây là nơi thấy con người chỉ còn viết danh sách nguyên tắc cho tính vô hại (Câu 7).
- [Anthropic, Claude's Constitution](https://www.anthropic.com/constitution): đọc phần Overview. Trang ghi thứ tự ưu tiên khi xung đột (an toàn, đạo đức, hướng dẫn của Anthropic, rồi hữu ích), nói ưu tiên đó là "holistic rather than strict", tách riêng các hard constraints, và phát hành theo CC0 1.0 (Câu 5, 7).
- [Rafailov và cộng sự, Direct Preference Optimization: Your Language Model is Secretly a Reward Model (2023)](https://arxiv.org/abs/2305.18290v1): đọc tóm tắt, rồi phần suy ra loss (Eq. 4, 5, 7 mà Bài giảng 2, mục 4 dùng) và phần gradient của loss. Tóm tắt nói DPO biến RLHF thành một loss phân loại đơn giản, không cần sinh mẫu từ model khi train (Câu 8, 9).
- [Ethayarajh và cộng sự, KTO: Model Alignment as Prospect Theoretic Optimization (2024)](https://arxiv.org/abs/2402.01306v4): đọc tóm tắt và phần định nghĩa loss KTO. Tóm tắt ghi KTO chỉ cần tín hiệu nhị phân "output này có đáng muốn không", ngang hoặc hơn các phương pháp dùng cặp ở cỡ 1B đến 30B, và không có hàm loss nào tốt nhất cho mọi trường hợp (Câu 11).
- [Hugging Face TRL, DPO Trainer](https://huggingface.co/docs/trl/dpo_trainer): đọc Expected dataset type and format, Loss Types, Logged metrics và Train adapters with PEFT. Trang ghi `ref_model=None` thì trainer dùng policy lúc bắt đầu làm reference, `beta` mặc định 0,1, và định nghĩa rewards/chosen, rewards/margins, logps/chosen mà Lab 11 đọc (Câu 9, 10, 12).
