# Tuần 15 — Suy luận, học tăng cường và cổng 3

## Tổng quan tuần 15

Ở tuần 14, bạn đưa sở thích của con người vào model bằng RLHF và DPO: phần thưởng đến từ một reward model hoặc từ cặp câu tốt/kém do người chọn. Tuần 15 đi tiếp theo hai hướng. Hướng thứ nhất là cho model "nghĩ lâu hơn" lúc chạy: viết các bước trung gian (chain-of-thought), sinh nhiều lời giải rồi bỏ phiếu (self-consistency), và tiêu thêm tính toán lúc trả lời thay vì lúc train (test-time compute), đúng thứ các model suy luận như o1, Claude extended thinking, Gemini Deep Think, DeepSeek-R1 làm. Hướng thứ hai là train bằng RL với phần thưởng kiểm chứng được: với bài có đáp án chắc chắn như toán hay code, một hàm Python chấm đúng/sai thay cho reward model. Bài giảng 2 dựng lại RL từ gốc: policy gradient, REINFORCE, rồi so PPO với GRPO. Ở Lab 12, bạn chạy GRPO + LoRA bằng TRL trên RTX 5060 (chỉ train được trên PC, vì mlx-lm trên MacBook không có GRPO) để dạy Qwen2.5-0.5B-Instruct làm bài cộng số (2.000 bài train, 200 bài test), chấm bằng một hàm thưởng tự viết. Tuần này cũng là tuần của cổng 3, bài kiểm tra cuối Chặng 3.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Giải thích chain-of-thought bằng một ví dụ tính tay: vì sao viết từng bước giúp model trả lời đúng hơn so với nhảy thẳng ra đáp án, khi mỗi token chỉ được tính bằng một lượt forward.
2. Mô tả self-consistency: sinh N lời giải với temperature lớn hơn 0, tách đáp án cuối của mỗi lời giải, lấy đáp án xuất hiện nhiều nhất. Nói được vì sao nó tốn gấp khoảng N lần token sinh so với một lần trả lời.
3. Nói được test-time compute là gì và kể được ít nhất hai cách tiêu thêm tính toán lúc chạy (suy nghĩ dài hơn, sinh nhiều mẫu rồi chọn). Kể tên được o1, Claude extended thinking, Gemini Deep Think, DeepSeek-R1 và chỉ ra điểm chung của chúng: sinh một đoạn suy nghĩ trước câu trả lời.
4. Phân biệt phần thưởng từ reward model (tuần 14) với phần thưởng kiểm chứng được, và viết được một hàm thưởng Python cho bài có đáp án số: tách đáp án, so với đáp án đúng, trả về điểm.
5. Viết được ý chính của policy gradient và REINFORCE: tăng log-xác suất của câu trả lời có phần thưởng cao, giảm của câu có phần thưởng thấp, và giải thích vì sao trừ đi một baseline làm việc học ổn định hơn.
6. So sánh PPO với GRPO: PPO cần thêm một value model để ước lượng baseline; GRPO sinh một nhóm câu trả lời cho cùng một prompt và lấy trung bình phần thưởng của nhóm làm baseline. Tính tay được advantage theo nhóm, ví dụ nhóm 4 câu có phần thưởng 1, 0, 0, 1: trung bình 0,5, độ lệch chuẩn 0,5, advantage +1, −1, −1, +1.
7. Nhận ra reward hacking: model tìm cách lấy điểm cao mà không làm đúng việc (ví dụ in nhiều đáp án để trúng một cái), và sửa hàm thưởng để chặn nó.
8. Lab 12: chạy `GRPOTrainer` của TRL cho Qwen2.5-0.5B-Instruct (gắn LoRA) trên RTX 5060 với bài cộng số, đọc được log phần thưởng trung bình theo bước, và chấm độ chính xác trên một bộ câu giữ riêng trước và sau khi train.
9. Làm được đề mẫu cổng 3 trong thời gian quy định và tự chấm theo đáp án.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| RLHF ba bước: SFT, reward model, PPO | Tuần 14, Bài giảng 1 | So reward model với hàm thưởng kiểm chứng được; PPO là điểm xuất phát để hiểu GRPO |
| Phạt KL so với model tham chiếu | Tuần 14, Bài giảng 1 | Hệ số KL trong GRPO giữ model không trôi quá xa model gốc |
| DPO: tối ưu thẳng trên cặp tốt/kém | Tuần 14, Bài giảng 2 + Lab 11 | So DPO (dữ liệu offline) với GRPO (model tự sinh rồi được chấm) |
| LoRA, QLoRA: rank, alpha, target modules | Tuần 13, Bài giảng 2 + Lab 10 | Gắn adapter LoRA khi train GRPO trên card 8 GB |
| TRL, PEFT và chat template | Tuần 13 Lab 10, tuần 14 Lab 11 | Dùng `GRPOTrainer` cùng cách nạp model và bọc prompt như `DPOTrainer` |
| Log-xác suất của token, cross-entropy | Tuần 10, Lab 5 | Policy gradient nhân log-xác suất với advantage |
| Temperature, top-k, top-p | Tuần 12, Bài giảng 2 | Sinh nhóm câu trả lời khác nhau cho GRPO và cho self-consistency |

Tuần này giả định Lab 11 đã chạy xong trên PC: TRL, PEFT và bitsandbytes cài được, `DPOTrainer` chạy được trên RTX 5060. Nếu chưa, làm lại phần cài đặt của Lab 11 trước buổi 3, vì Lab 12 dùng cùng môi trường đó. Để ôn cổng 3, giữ sẵn README và bảng kết quả của các lab tuần 11–14.

### Bản đồ khái niệm

| Khái niệm tuần này | Nối từ tuần 13–14 | Dùng lại ở Chặng 4 (agent, RAG, tuần 16+) |
| --- | --- | --- |
| Chain-of-thought | Chat template, sinh câu trả lời (tuần 13) | Agent viết suy nghĩ trước khi chọn công cụ để gọi |
| Self-consistency | Temperature, chấm 50 câu (tuần 13) | Sinh nhiều phương án rồi chọn, kiểm tra chéo câu trả lời |
| Test-time compute, model suy luận | Model Instruct sau post-train (tuần 13–14) | Chọn bật hay tắt chế độ suy nghĩ, cân chất lượng với độ trễ và chi phí token |
| Phần thưởng kiểm chứng được | Reward model của RLHF (tuần 14) | Viết hàm kiểm tra tự động để chấm agent và chấm câu trả lời RAG |
| Policy gradient, REINFORCE | PPO và phạt KL (tuần 14) | Hiểu cách các model agent được train để dùng công cụ |
| GRPO, advantage theo nhóm | PPO, DPO (tuần 14), LoRA/QLoRA (tuần 13) | Đọc được báo cáo kỹ thuật của các model mở dùng làm lõi agent |
| Thiết kế hàm thưởng, reward hacking | Câu `rejected` và bảng chấm (tuần 14) | Thiết kế bộ đánh giá agent và RAG không bị lách |

### Lịch bốn buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bài giảng 1: chain-of-thought, self-consistency, test-time compute, các model suy luận, RL với phần thưởng kiểm chứng được. Thử self-consistency bằng tay trên vài bài toán | MacBook | Bài giảng 1 | Ghi chép so sánh trả lời thẳng, có chain-of-thought và có bỏ phiếu trên cùng vài câu | 3 |
| 2 | Bài giảng 2: policy gradient, REINFORCE và baseline, PPO so với GRPO, thiết kế hàm thưởng (cả thưởng một phần), reward hacking, GRPOConfig. Tính tay advantage theo nhóm, viết và test hàm thưởng cho bài cộng số | MacBook | Bài giảng 2 | Hàm thưởng Python kèm vài test, bảng tính advantage | 3 |
| 3 | Lab 12: tạo dữ liệu bài cộng số, chấm model gốc trên bộ câu giữ riêng, chạy GRPO bằng `GRPOTrainer` trên Qwen2.5-0.5B-Instruct | PC | Hướng dẫn Lab 12 | Điểm của model gốc, log phần thưởng theo bước | 3 |
| 4 | Chấm lại model sau GRPO, viết README Lab 12. Làm đề mẫu cổng 3, bài tập và câu hỏi tự kiểm tra | PC (chấm), MacBook (đề mẫu, bài tập) | Hướng dẫn Lab 12 + mục Bài tập và đề mẫu cổng 3 + Câu hỏi tự kiểm tra | Bảng điểm trước/sau GRPO, README, bài làm đề mẫu đã tự chấm | 3 |

Mẹo phân bổ: viết hàm thưởng và test nó trên vài câu trả lời mẫu (đúng, sai, sai định dạng) ở buổi 2, trước khi chạy GRPO, vì hàm thưởng sai thì train bao lâu cũng vô ích. Chấm model gốc trước khi train để có mốc so sánh. Làm đề mẫu cổng 3 trong đúng thời gian quy định, không mở tài liệu, rồi mới xem đáp án.

### Cổng 3: bài kiểm tra cuối Chặng 3

Cổng 3 là bài kiểm tra cuối Chặng 3, phủ toàn bộ tuần 11–15: scaling và tối ưu train (tuần 11), kiến trúc hiện đại và inference (tuần 12), LLM mở và LoRA (tuần 13), RLHF, CAI, DPO (tuần 14), suy luận và RL (tuần 15). Đề hỏi theo đúng các mục tiêu đo được của năm tuần: giải thích khái niệm bằng lời của bạn, tính tay (dung lượng weight, trần token/giây, số tham số LoRA, advantage theo nhóm), và đọc hiểu đoạn code hay log train ngắn. Qua cổng 3 rồi mới sang Chặng 4 (agent, RAG). Đề mẫu kèm đáp án nằm ở mục Bài tập của tab này; câu nào làm sai, quay lại đúng tuần chứa mục tiêu đó để ôn.

### Sản phẩm nộp

- Ghi chép của buổi 1: cùng vài câu hỏi, trả lời thẳng so với có chain-of-thought và có self-consistency, kèm nhận xét.
- Hàm thưởng cho bài cộng số và các test của nó, kèm bảng advantage tính tay cho ít nhất một nhóm.
- Bảng của Lab 12: độ chính xác của model gốc và model sau GRPO trên cùng bộ câu giữ riêng, log phần thưởng trung bình theo bước, siêu tham số đã dùng (số câu mỗi nhóm, learning rate, số bước, hệ số KL, cấu hình LoRA).
- Vài câu trả lời mẫu trước và sau GRPO, và ghi chú nếu thấy dấu hiệu reward hacking.
- README cho Lab 12, đã commit lên repo.
- Bài làm đề mẫu cổng 3 đã tự chấm, kèm danh sách mục cần ôn lại.
- Lời giải bài tập và đáp án câu hỏi tự kiểm tra, tự chấm.

## Bài giảng 1 — Suy luận và test-time compute

Mục tiêu: hiểu vì sao cho model "nghĩ ra giấy" trước khi trả lời làm nó giải toán tốt hơn, vì sao lấy nhiều mẫu rồi chọn lại tốt hơn nữa, và các lab dạy model tự nghĩ dài bằng học tăng cường (RL) với phần thưởng máy kiểm được. Bài này là nền cho Bài giảng 2 (policy gradient, PPO, GRPO) và Lab 12 (GRPO cho bài cộng số trên model 0,5B).

Mọi code dưới đây là python thuần hoặc numpy, chạy được trên CPU; phần "Kết quả thật" là output in ra khi chạy (Python 3.13, numpy 2.5.3). Không có code nào gọi model thật: ta mô phỏng xác suất để thấy cơ chế, còn con số về model thật đều lấy từ bài báo hoặc trang của lab, có ghi nguồn ngay bên cạnh. Model ví dụ khi cần đếm tham số là Qwen2.5-0.5B-Instruct, cùng model với Lab 12.

### 1. Chain-of-thought: cho model viết các bước trung gian

**Vì sao cần:** hỏi thẳng một bài toán nhiều bước, model thường đoán ra một con số sai. [Wei và cộng sự (2022)](https://arxiv.org/abs/2201.11903) cho PaLM 540B giải GSM8K (bài toán đố cấp tiểu học): hỏi thẳng với vài ví dụ mẫu chỉ đúng 17,9%; khi mỗi ví dụ mẫu có thêm các bước giải, tỉ lệ đúng lên 56,9%, hơn mức 55% của GPT-3 đã fine-tune kèm verifier (bảng 1 của bài báo).

**Trực giác:** model sinh từng token. Mỗi token chỉ được đi qua một số lớp cố định (24 lớp với Qwen2.5-0.5B), nên lượng tính toán dành cho "nghĩ" trước một token là có hạn. Viết bước trung gian ra thành token thì hai chuyện xảy ra: model được thêm lượt tính, và kết quả bước trước nằm ngay trong ngữ cảnh để bước sau đọc lại, giống bạn nháp ra giấy thay vì nhẩm. Chain-of-thought (CoT, "chuỗi suy nghĩ") là tên của cách này.

Có hai cách gợi CoT:

- **Few-shot CoT** (Wei 2022): đưa vài ví dụ mẫu, mỗi ví dụ có lời giải từng bước rồi mới tới đáp án.
- **Zero-shot CoT** ([Kojima và cộng sự, 2022](https://arxiv.org/abs/2205.11916)): không cần ví dụ, chỉ thêm câu "Let's think step by step" sau câu hỏi. Với text-davinci-002, câu này đưa MultiArith từ 17,7% lên 78,7% và GSM8K từ 10,4% lên 40,7%.

Wei 2022 cũng ghi một giới hạn: CoT không giúp model nhỏ và chỉ có lợi với model cỡ khoảng 100 tỷ tham số. Đó là lý do model 0,5B ở Lab 12 phải được train để suy luận, chứ chỉ gợi bằng prompt thì gần như không ăn thua.

**Ví dụ tính tay:** ví dụ mẫu nổi tiếng của Wei 2022. Câu hỏi: "Roger có 5 quả bóng tennis. Anh mua thêm 2 hộp, mỗi hộp 3 quả. Giờ anh có bao nhiêu quả?"

1. Không CoT, model phải ra ngay một số. Nếu nó nhẩm sai thành 5 + 2 + 3 = 10 hay 5 × 2 × 3 = 30, không có gì để kiểm.
2. Có CoT: "Roger started with 5 balls. 2 cans of 3 tennis balls each is 6 tennis balls. 5 + 6 = 11. The answer is 11." Mỗi câu chỉ làm một phép tính: 2 × 3 = 6, rồi 5 + 6 = 11.
3. Muốn chấm điểm tự động, ta cần tách đáp án cuối (11) khỏi phần suy nghĩ. Đây chính là bước đầu của hàm thưởng ở mục 5.

**Công thức** (lượng tính khi sinh T token, model N tham số, bỏ qua phần attention):

```latex
\text{FLOP} \approx 2N \times T
```

**Code** (python thuần: tách đáp án, rồi đếm N của Qwen2.5-0.5B từ `config.json` thật và tính FLOP theo số token):

```python
# s1_cot.py — (a) tách đáp án cuối từ một chuỗi suy luận; (b) CoT cho model bao nhiêu phép tính hơn
import re

# (a) Ví dụ mẫu "Roger" của Wei et al. 2022
cot = ("Roger started with 5 balls. 2 cans of 3 tennis balls each is 6 tennis balls. "
       "5 + 6 = 11. The answer is 11.")
truc_tiep = "The answer is 27."   # model trả lời ngay, không có bước nào để kiểm


def tach_dap_an(text):
    """Lấy số sau 'The answer is', nếu không có thì lấy \\boxed{...}; không thấy thì None."""
    m = re.search(r"[Tt]he answer is\s*\$?(-?[\d,\.]+)", text)
    if m:
        return m.group(1).rstrip(".").replace(",", "")
    m = re.search(r"\\boxed\{([^}]*)\}", text)
    return m.group(1).strip() if m else None


for ten, t in [("CoT", cot), ("truc tiep", truc_tiep), ("boxed", r"... nen x = 4. \boxed{4}"),
               ("khong co dap an", "Minh nghi la khoang muoi may")]:
    print(f"{ten:16s} -> dap an tach duoc: {tach_dap_an(t)}")

# (b) Mỗi token sinh ra tốn khoảng 2N FLOP (một phép nhân + một phép cộng cho mỗi tham số).
# Đếm N của Qwen2.5-0.5B từ config.json thật (24 lớp, d=896, ffn=4864, 14 head, 2 head KV, vocab 151936, tied).
d, h, L, V, nh, nkv = 896, 4864, 24, 151936, 14, 2
hd = d // nh
kv = nkv * hd
lop = (d * d + d) + 2 * (d * kv + kv) + d * d + 3 * d * h + 2 * d
N = L * lop + d + V * d
print(f"\nQwen2.5-0.5B: N = {N:,} tham so, ~{2 * N / 1e9:.2f} GFLOP moi token")
so_lop = L
for ten, so_tok in [("tra loi ngay ('11.')", 3), ("CoT ngan nhu vi du Roger", 40), ("model suy luan, 2.000 token nghi", 2000)]:
    print(f"{ten:34s}: {so_tok:5d} token -> {so_tok * so_lop:6d} luot qua mot lop, ~{so_tok * 2 * N / 1e9:7.1f} GFLOP")
```

Kết quả thật:

```bash
CoT              -> dap an tach duoc: 11
truc tiep        -> dap an tach duoc: 27
boxed            -> dap an tach duoc: 4
khong co dap an  -> dap an tach duoc: None

Qwen2.5-0.5B: N = 494,032,768 tham so, ~0.99 GFLOP moi token
tra loi ngay ('11.')              :     3 token ->     72 luot qua mot lop, ~    3.0 GFLOP
CoT ngan nhu vi du Roger          :    40 token ->    960 luot qua mot lop, ~   39.5 GFLOP
model suy luan, 2.000 token nghi  :  2000 token ->  48000 luot qua mot lop, ~ 1976.1 GFLOP
```

Số token (3, 40, 2.000) là con số ước để minh họa, không đo từ model. Điểm cần thấy: lượng tính tăng tuyến tính theo số token suy nghĩ. Câu trả lời 2.000 token tốn gấp khoảng 670 lần câu trả lời 3 token, trên cùng một model. Đó là ý của "test-time compute": tiêu thêm tính toán lúc dùng model, không phải lúc train.

**Liên hệ LLM:** hàm `tach_dap_an` là thứ mọi bộ chấm GSM8K/MATH đều có, và một bản giống vậy sẽ nằm trong hàm thưởng của Lab 12. Đáp án không tách được (dòng `None`) thường bị chấm 0. Vì vậy prompt và template phải bắt model viết đáp án theo một định dạng cố định, như `The answer is ...` hay `\boxed{...}`.

### 2. Self-consistency: hỏi nhiều lần, lấy đáp án được nhiều phiếu nhất

**Vì sao cần:** một chuỗi CoT có thể sai ở một bước và kéo sai cả đáp án. Giải mã greedy (luôn chọn token xác suất cao nhất) chỉ cho một chuỗi duy nhất, nên sai là sai luôn. [Wang và cộng sự (2022)](https://arxiv.org/abs/2203.11171) thay chuỗi greedy bằng nhiều chuỗi lấy mẫu, rồi chọn đáp án mà nhiều chuỗi đồng ý nhất. So với CoT thường, cách này tăng GSM8K thêm 17,9 điểm, SVAMP 11,0, AQuA 12,2, StrategyQA 6,4 và ARC-challenge 3,9 (tóm tắt của bài báo).

**Trực giác:** có nhiều cách giải đúng, nhưng chúng hội tụ về cùng một đáp án. Các cách giải sai thì mỗi cách sai một kiểu, nên ra nhiều đáp án khác nhau. Khi đếm phiếu, phiếu đúng dồn vào một chỗ, phiếu sai bị chia nhỏ. Ta chỉ bỏ phiếu trên đáp án cuối (tách bằng `tach_dap_an` ở mục 1), không so phần lời giải.

**Ví dụ tính tay:** mỗi lần lấy mẫu, model đúng với xác suất p = 0,6. Lấy N = 3 mẫu, giả sử chỉ có một đáp án sai duy nhất.

1. Đa số đúng khi có ít nhất 2 trong 3 mẫu đúng.
2. Cả 3 đúng: 0,6³ = 0,216. Đúng đúng 2: C(3,2) × 0,6² × 0,4 = 3 × 0,36 × 0,4 = 0,432.
3. Tổng: 0,216 + 0,432 = 0,648. Từ 60% lên 64,8% mà không đổi model.
4. Nếu p = 0,4 thì cùng phép tính cho 0,352: bỏ phiếu làm tệ đi, vì đa số đã thuộc về đáp án sai.

**Công thức** (hai đáp án, N lẻ; X là số mẫu đúng):

```latex
P(\text{đa số đúng}) = \sum_{k=\lceil N/2 \rceil}^{N} \binom{N}{k} p^k (1-p)^{N-k}
```

Khi sai rải ra nhiều kiểu, không còn công thức gọn, nên code mô phỏng bằng phân phối đa thức (multinomial).

**Code** (numpy):

```python
# s2_vote.py — self-consistency: lấy N mẫu, chọn đáp án xuất hiện nhiều nhất
import numpy as np
from math import comb


def p_dung_2_lua_chon(p, N):
    """Chỉ có 2 đáp án (đúng / một sai duy nhất), N lẻ: đa số đúng khi > N/2 mẫu đúng."""
    return sum(comb(N, k) * p**k * (1 - p)**(N - k) for k in range(N // 2 + 1, N + 1))


def p_dung_mo_phong(p, N, so_dap_an_sai, thu=200_000, seed=0):
    """Mỗi mẫu đúng với xác suất p; sai thì rơi đều vào một trong `so_dap_an_sai` đáp án sai.
    Bỏ phiếu đa số (plurality); hoà thì chọn ngẫu nhiên trong nhóm hoà."""
    rng = np.random.default_rng(seed)
    K = so_dap_an_sai + 1                         # đáp án 0 là đáp án đúng
    probs = np.r_[p, np.full(so_dap_an_sai, (1 - p) / so_dap_an_sai)]
    dem = rng.multinomial(N, probs, size=thu)     # (thu, K): mỗi hàng là số phiếu của từng đáp án
    max_ = dem.max(1, keepdims=True)
    hoa = (dem == max_)
    return (hoa[:, 0] / hoa.sum(1)).mean()        # xác suất chọn trúng đáp án 0


# (a) tính tay: p = 0.6, N = 3, chỉ hai đáp án
p = 0.6
print("tinh tay p=0.6, N=3:", f"3 dung {p**3:.3f} + 2 dung {3 * p**2 * (1 - p):.3f} = {p_dung_2_lua_chon(p, 3):.3f}")

# (b) theo N, ba tình huống
print(f"\n{'N':>3} | {'p=0.6, 2 dap an':>15} | {'p=0.4, 2 dap an':>15} | {'p=0.4, sai rai 5 kieu':>21}")
for N in [1, 3, 5, 9, 17, 41]:
    a = p_dung_2_lua_chon(0.6, N)
    b = p_dung_2_lua_chon(0.4, N)
    c = p_dung_mo_phong(0.4, N, so_dap_an_sai=5)
    print(f"{N:>3} | {a:15.3f} | {b:15.3f} | {c:21.3f}")
```

Kết quả thật:

```bash
tinh tay p=0.6, N=3: 3 dung 0.216 + 2 dung 0.432 = 0.648

  N | p=0.6, 2 dap an | p=0.4, 2 dap an | p=0.4, sai rai 5 kieu
  1 |           0.600 |           0.400 |                 0.401
  3 |           0.648 |           0.352 |                 0.469
  5 |           0.683 |           0.317 |                 0.577
  9 |           0.733 |           0.267 |                 0.707
 17 |           0.801 |           0.199 |                 0.858
 41 |           0.903 |           0.097 |                 0.983
```

Ba cột kể ba câu chuyện. Cột đầu: p > 0,5 thì thêm mẫu luôn có lợi, 41 mẫu đưa 60% lên 90%. Cột giữa: p < 0,5 mà chỉ có một kiểu sai, bỏ phiếu đẩy về 0. Cột cuối: cùng p = 0,4 nhưng sai rải ra 5 kiểu (mỗi kiểu 12%), đáp án đúng vẫn là đáp án phổ biến nhất nên bỏ phiếu đẩy lên 98%. Điều kiện thật sự là đáp án đúng phải có xác suất cao hơn từng đáp án sai riêng lẻ, không phải p > 0,5. Con số cột cuối là mô phỏng 200.000 lần nên lệch cỡ ±0,002 (dòng N = 1 ra 0,401 thay vì 0,400).

**Liên hệ LLM:** self-consistency cần temperature > 0 để các mẫu khác nhau; temperature 0 cho N mẫu giống hệt nhau và bỏ phiếu vô ích. Nó chỉ dùng được khi đáp án so khớp được (một con số, một lựa chọn A/B/C/D); hai đoạn văn tóm tắt thì không "trùng phiếu" theo kiểu này. Trang o1 của OpenAI (mục 4) báo cáo AIME 2024 cả hai kiểu: 1 mẫu và "consensus" (bỏ phiếu) trên 64 mẫu, đúng là kỹ thuật này. Ở Lab 12, bạn có thể dùng nó để đo model trước và sau GRPO: so `p` (1 mẫu) với đa số trên 8 mẫu.

### 3. Test-time compute: best-of-N, verifier, và chi tính toán lúc suy luận cho khéo

**Vì sao cần:** muốn model giỏi hơn, cách cũ là train model to hơn. Cách thứ hai là giữ model, cho nó nhiều tính toán hơn lúc trả lời: nghĩ dài hơn, hoặc sinh nhiều lời giải rồi chọn. [Snell và cộng sự (2024)](https://arxiv.org/abs/2408.03314) cho thấy nếu phân bổ tính toán lúc suy luận theo độ khó từng câu (họ gọi là "compute-optimal"), hiệu quả tăng hơn 4 lần so với best-of-N thường. Khi so cùng số FLOP, trên những câu model nhỏ đã làm đúng được một phần, model nhỏ cộng thêm tính toán lúc suy luận có thể thắng model lớn gấp 14 lần.

**Trực giác:** bạn có N bản nháp, cần chọn ra một bản. Mục 2 chọn bằng đếm phiếu. Best-of-N chọn bằng một **verifier** (bộ chấm): mỗi bản nháp được cho một điểm, lấy bản điểm cao nhất. Verifier có thể là một model chấm điểm đã học (reward model), hoặc một chương trình kiểm tra thật như chạy unit test. Trần của cách này là "oracle": nếu verifier luôn nhận ra bản đúng, ta đúng mỗi khi có ít nhất một bản đúng trong N bản. Tỉ lệ đó gọi là pass@N.

Snell 2024 xét hai cơ chế: (1) tìm kiếm dựa vào verifier chấm từng bước (process reward model, mục 6), và (2) cho model sửa dần câu trả lời của chính nó. Cách nào tốt hơn phụ thuộc độ khó của câu hỏi, nên mới cần phân bổ theo từng câu.

**Ví dụ tính tay:** p = 0,3, N = 4, verifier hoàn hảo.

1. Xác suất cả 4 bản đều sai: 0,7⁴ = 0,2401.
2. pass@4 = 1 − 0,2401 = 0,7599. Một model chỉ đúng 30% mỗi lần thành đúng 76% nếu chọn đúng bản.
3. Cái giá: 4 bản × 500 token = 2.000 token, gấp 4 lần một câu trả lời.
4. Bỏ phiếu ở cùng N = 4 thì chỉ được khoảng 37% (kết quả code bên dưới), vì 4 phiếu là quá ít để đáp án đúng chắc chắn chiếm đa số.

**Công thức** (trần của best-of-N và chi phí; T là số token mỗi mẫu):

```latex
\text{pass@}N = 1 - (1-p)^N, \qquad \text{token} = N \times T
```

**Code** (numpy; verifier mô phỏng cho điểm = 1 nếu đúng, 0 nếu sai, cộng nhiễu Gauss độ lệch sigma; sigma càng lớn, verifier càng kém):

```python
# s3_bon.py — best-of-N với verifier so với bỏ phiếu; verifier tốt hay dở quyết định tất cả
import numpy as np

rng = np.random.default_rng(0)
THU = 100_000                # số "bài toán" mô phỏng
p = 0.3                      # mỗi mẫu đúng với xác suất 0.3
SO_SAI = 5                   # sai thì rơi đều vào 1 trong 5 đáp án sai
TOK_MOI_MAU = 500            # giả định mỗi mẫu dài 500 token


def mot_lan(N, sigma):
    """Trả về tỉ lệ đúng của: oracle (pass@N), bỏ phiếu, best-of-N với verifier nhiễu sigma."""
    dap_an = np.where(rng.random((THU, N)) < p, 0, rng.integers(1, SO_SAI + 1, (THU, N)))
    dung = dap_an == 0
    oracle = dung.any(1).mean()
    # bỏ phiếu: đếm phiếu từng đáp án, hoà chọn ngẫu nhiên
    dem = np.stack([(dap_an == k).sum(1) for k in range(SO_SAI + 1)], 1)
    max_ = dem.max(1, keepdims=True)
    hoa = dem == max_
    vote = (hoa[:, 0] / hoa.sum(1)).mean()
    # verifier: điểm = 1 nếu đúng, 0 nếu sai, cộng nhiễu Gauss; chọn mẫu điểm cao nhất
    diem = dung.astype(float) + sigma * rng.standard_normal((THU, N))
    chon = diem.argmax(1)
    bon = dung[np.arange(THU), chon].mean()
    return oracle, vote, bon


print(f"tinh tay pass@N = 1-(1-p)^N, p={p}: N=4 -> 1-0.7^4 = {1 - 0.7**4:.4f}")
print(f"\n{'N':>3} {'token':>7} | {'oracle':>6} | {'bo phieu':>8} | {'BoN sigma=0.3':>13} | {'BoN sigma=1.0':>13} | {'BoN sigma=3':>11}")
for N in [1, 4, 16, 64]:
    o, v, b03 = mot_lan(N, 0.3)
    _, _, b1 = mot_lan(N, 1.0)
    _, _, b3 = mot_lan(N, 3.0)
    print(f"{N:>3} {N * TOK_MOI_MAU:>7} | {o:6.3f} | {v:8.3f} | {b03:13.3f} | {b1:13.3f} | {b3:11.3f}")
```

Kết quả thật:

```bash
tinh tay pass@N = 1-(1-p)^N, p=0.3: N=4 -> 1-0.7^4 = 0.7599

  N   token | oracle | bo phieu | BoN sigma=0.3 | BoN sigma=1.0 | BoN sigma=3
  1     500 |  0.299 |    0.299 |         0.299 |         0.301 |       0.300
  4    2000 |  0.760 |    0.371 |         0.749 |         0.519 |       0.374
 16    8000 |  0.996 |    0.597 |         0.993 |         0.698 |       0.433
 64   32000 |  1.000 |    0.916 |         1.000 |         0.817 |       0.481
```

Đọc theo hàng N = 16 (8.000 token). Verifier tốt (sigma 0,3) gần chạm trần oracle: 99,3%. Verifier trung bình (sigma 1,0) được 69,8%, nhỉnh hơn bỏ phiếu (59,7%). Verifier kém (sigma 3) chỉ 43,3%, thua bỏ phiếu, và ở N = 64 còn thua xa (48,1% so với 91,6%). Cùng một lượng token, cách chọn quyết định kết quả. Dòng N = 1 lệch quanh 0,300 cỡ ±0,003 vì mỗi cột là một lần mô phỏng riêng.

Với model thật, các số này có bản tương tự trên [trang o1 của OpenAI](https://openai.com/index/learning-to-reason-with-llms/) (AIME 2024): 74% với 1 mẫu, 83% khi bỏ phiếu trên 64 mẫu, 93% khi xếp hạng lại 1.000 mẫu bằng một hàm chấm điểm đã học.

**Liên hệ LLM:** test-time compute có hai hướng. "Theo chiều ngang": sinh nhiều mẫu song song rồi chọn (mục 2 và mục này). "Theo chiều dọc": một mẫu nhưng nghĩ dài hơn, tự kiểm, tự sửa; đây là cách các model suy luận ở mục 4 được train để làm. Bài học từ bảng trên dùng được cho cả hai: có bộ kiểm tra đáng tin thì thêm tính toán mới đáng tiền. Bộ kiểm tra đáng tin cũng là thứ RL cần để làm hàm thưởng (mục 5).

### 4. Các model suy luận: o1, Claude extended thinking, Gemini Deep Think, DeepSeek-R1

**Vì sao cần:** từ cuối 2024, các lab lớn không chỉ gợi CoT bằng prompt nữa mà train model để tự nghĩ dài trước khi trả lời. Khi dùng API, bạn sẽ gặp các tham số như ngân sách token suy nghĩ và các khối "thinking" trong câu trả lời. Bạn cần biết chúng là gì và tốn bao nhiêu.

**Trực giác:** model suy luận vẫn là một LLM sinh từng token. Khác biệt nằm ở cách train: nó được RL trên bài toán có đáp án kiểm tra được, và được thưởng khi đáp án cuối đúng. Không ai dạy nó cách nghĩ. Nó tự tìm ra rằng nghĩ dài, thử cách khác và tự kiểm tra thì được thưởng nhiều hơn. Phần "nghĩ" và phần "trả lời" được tách riêng, thường bằng thẻ hoặc khối riêng.

Bảng dưới chỉ ghi điều có trong trang nguồn đã mở (22/10/2026):

| Model | Công bố | Cách train (theo nguồn) | Con số đáng nhớ | Chuỗi suy nghĩ có xem được? |
| --- | --- | --- | --- | --- |
| [OpenAI o1](https://openai.com/index/learning-to-reason-with-llms/) | 12/9/2024 | RL quy mô lớn dạy model dùng CoT hiệu quả; càng nhiều RL (train-time compute) và càng nghĩ lâu (test-time compute) thì càng tốt | AIME 2024: GPT-4o 12%, o1 74% (1 mẫu), 83% (bỏ phiếu 64 mẫu), 93% (xếp hạng lại 1.000 mẫu). Codeforces: Elo 1673 (phân vị 89) so với 808 của GPT-4o | Không. Người dùng thấy bản tóm tắt do model viết |
| [Claude extended thinking](https://platform.claude.com/docs/en/build-with-claude/extended-thinking) | tài liệu API | Trang tài liệu không mô tả cách train | Bật bằng `thinking: {type: "enabled", budget_tokens: N}`, N tối thiểu 1.024 và phải nhỏ hơn `max_tokens`. Model mới dùng `{type: "adaptive"}` kèm mức `effort` | Code mẫu trong tài liệu ghi câu trả lời chứa các khối thinking đã tóm tắt |
| [Gemini Deep Think](https://deepmind.google/discover/blog/advanced-version-of-gemini-with-deep-think-officially-achieves-gold-medal-standard-at-the-international-mathematical-olympiad) | 21/7/2025 | Kỹ thuật RL mới cho suy luận nhiều bước và chứng minh; "parallel thinking": khám phá và kết hợp nhiều lời giải cùng lúc | IMO 2025: 35/42 điểm (huy chương vàng), 5/6 bài, trong 4,5 giờ, viết chứng minh bằng ngôn ngữ tự nhiên | Blog không nói |
| [DeepSeek-R1](https://arxiv.org/abs/2501.12948) | 1/2025 | R1-Zero: RL thuần trên DeepSeek-V3-Base, không SFT, thuật toán GRPO, thưởng theo luật. R1: 4 giai đoạn (bên dưới) | R1-Zero, AIME 2024: pass@1 từ 15,6% lên 71,0%, bỏ phiếu 86,7%. R1-Distill-Qwen-7B: 55,5% | Có, trọng số mở; chuỗi nằm giữa `<think>` và `</think>` |

Trang Claude còn ghi: số token suy nghĩ nằm trong `usage.output_tokens_details.thinking_tokens` và được tính là token output. Ngân sách là mục tiêu chứ không phải trần cứng; trần cứng là `max_tokens`. Từ Claude 4.7, kiểu `enabled` bị từ chối (lỗi 400) và phải dùng `adaptive`: khi đó model tự quyết định có nghĩ không và nghĩ bao nhiêu, và ở mức effort thấp có thể bỏ qua nghĩ với câu dễ. Đổi `budget_tokens` giữa các lần gọi làm mất prompt cache.

**DeepSeek-R1 kỹ hơn**, vì đây là công thức duy nhất trong bảng được công bố đủ để làm lại, và Lab 12 làm lại nó ở cỡ nhỏ ([bài báo, bản v1](https://arxiv.org/pdf/2501.12948v1)):

- **R1-Zero, template:** model phải viết suy nghĩ trong `<think></think>` rồi đáp án trong `<answer></answer>`. Template không ép một chiến lược nghĩ nào.
- **Thưởng theo luật:** thưởng đúng (đáp án toán đóng trong khung thì so với đáp án chuẩn; code thì chạy test bằng compiler) cộng thưởng định dạng (có đúng thẻ think). Họ không dùng reward model nơ-ron, vì nó "có thể bị reward hacking" và train lại nó tốn thêm công.
- **GRPO:** với mỗi câu hỏi, lấy một nhóm câu trả lời, dùng điểm trung bình của nhóm làm baseline thay cho critic model. Bài giảng 2 (mục 5) dạy kỹ thuật toán này; ở đây chỉ cần công thức advantage.
- **"Aha moment":** ở một checkpoint giữa chừng, model tự đánh giá lại cách làm ban đầu và dành thêm thời gian nghĩ. Trong câu trả lời có cụm "Wait, wait. Wait." Không ai dạy nó viết vậy; hành vi đó tự xuất hiện vì được thưởng.
- **Nhược điểm của R1-Zero:** khó đọc, và trộn lẫn nhiều ngôn ngữ trong một câu.
- **R1, 4 giai đoạn:** (1) cold start: SFT trên vài nghìn ví dụ CoT dài; (2) RL cho suy luận, thêm thưởng nhất quán ngôn ngữ; (3) lấy mẫu rồi lọc (rejection sampling) được khoảng 600k mẫu suy luận và 200k mẫu khác, SFT 2 epoch; (4) RL lần cuối cho mọi loại câu hỏi, dùng thưởng theo luật cho suy luận và reward model cho câu hỏi chung.
- **Distill:** lấy 800k mẫu do R1 sinh ra, chỉ SFT (không RL) cho Qwen2.5-Math-1.5B, Qwen2.5-Math-7B, Qwen2.5-14B, Qwen2.5-32B, Llama-3.1-8B và Llama-3.3-70B-Instruct. Model 7B distill đạt 55,5% AIME 2024.
- **Thử mà không thành:** process reward model (khó định nghĩa "một bước", khó chấm bước giữa, dễ bị hack) và MCTS (không gian tìm kiếm token quá lớn, khó train value model).

**Ví dụ tính tay:** câu hỏi "23 + 19 = ?", nhóm 4 câu trả lời. Thưởng = đúng (0/1) + định dạng (0/1). Cách cộng hai phần là lựa chọn của bài này; bài R1 không ghi trọng số.

1. Câu 1 và câu 2 đúng, đúng thẻ: 2 điểm mỗi câu. Câu 3 đúng thẻ nhưng ra 41: 1 điểm. Câu 4 viết "Dap an la 42", không có thẻ: 0 điểm, dù con số đúng.
2. Trung bình = (2 + 2 + 1 + 0) / 4 = 1,25.
3. Độ lệch chuẩn: các độ lệch là 0,75; 0,75; −0,25; −1,25; bình phương 0,5625 + 0,5625 + 0,0625 + 1,5625 = 2,75; chia 4 được 0,6875; căn ra 0,829.
4. Advantage câu 1 = (2 − 1,25) / 0,829 = 0,905. Câu 4 = (0 − 1,25) / 0,829 = −1,508. Câu đúng được đẩy lên, câu sai định dạng bị kéo xuống mạnh nhất.

**Công thức** (advantage theo nhóm G câu trả lời của cùng một câu hỏi, theo bài R1):

```latex
A_i = \frac{r_i - \operatorname{mean}(r_1, \dots, r_G)}{\operatorname{std}(r_1, \dots, r_G)}
```

**Code** (python + numpy):

```python
# s4_r1.py — thưởng theo luật kiểu DeepSeek-R1-Zero (đúng + đúng định dạng) và advantage theo nhóm của GRPO
import re
import numpy as np

MAU = re.compile(r"^<think>(.+?)</think>\s*<answer>(.+?)</answer>\s*$", re.S)


def thuong(text, dap_an_dung):
    """Thưởng định dạng: 1 nếu có đủ <think>...</think><answer>...</answer>.
    Thưởng đúng: 1 nếu nội dung <answer> khớp đáp án. Tổng = đúng + định dạng (cách cộng là lựa chọn của bài này)."""
    m = MAU.match(text.strip())
    dinh_dang = 1.0 if m else 0.0
    dung = 1.0 if (m and m.group(2).strip() == dap_an_dung) else 0.0
    return dung, dinh_dang, dung + dinh_dang


# 4 câu trả lời cho cùng một prompt "23 + 19 = ?" (một "nhóm" của GRPO)
nhom = [
    "<think>23 + 19 = 23 + 20 - 1 = 42</think> <answer>42</answer>",
    "<think>3 + 9 = 12, nho 1; 2 + 1 + 1 = 4</think> <answer>42</answer>",
    "<think>23 + 19 = 41</think> <answer>41</answer>",
    "Dap an la 42",                                   # đúng số nhưng sai định dạng
]
r = []
for t in nhom:
    d, f, s = thuong(t, "42")
    r.append(s)
    print(f"dung={d:.0f} dinh_dang={f:.0f} tong={s:.0f} | {t[:48]}")

r = np.array(r)
A = (r - r.mean()) / r.std()          # advantage theo nhóm: (r_i - mean) / std, như công thức GRPO trong bài R1
print("\nthuong nhom :", r)
print(f"mean = {r.mean():.3f}, std = {r.std():.4f}")
print("advantage   :", np.round(A, 3))
```

Kết quả thật:

```bash
dung=1 dinh_dang=1 tong=2 | <think>23 + 19 = 23 + 20 - 1 = 42</think> <answe
dung=1 dinh_dang=1 tong=2 | <think>3 + 9 = 12, nho 1; 2 + 1 + 1 = 4</think> 
dung=0 dinh_dang=1 tong=1 | <think>23 + 19 = 41</think> <answer>41</answer>
dung=0 dinh_dang=0 tong=0 | Dap an la 42

thuong nhom : [2. 2. 1. 0.]
mean = 1.250, std = 0.8292
advantage   : [ 0.905  0.905 -0.302 -1.508]
```

Kết quả khớp phép tính tay. Chú ý câu 4: con số đúng nhưng bị phạt nặng nhất. Thưởng định dạng tồn tại để ta luôn tách được đáp án và phần nghĩ; nếu bỏ nó, model có thể trả lời theo mọi kiểu và bộ chấm không đọc được. Nếu cả nhóm cùng điểm, std = 0 và công thức chia cho 0; Bài giảng 2 và Lab 12 xử lý trường hợp này.

**Liên hệ LLM:** "model suy luận" không phải một kiến trúc mới. DeepSeek-R1 dùng lại DeepSeek-V3-Base, và các bản distill là Qwen2.5 và Llama thường, chỉ khác dữ liệu SFT. Nếu chạy một bản R1-Distill bằng llama.cpp hay Ollama (tuần 13), bạn sẽ thấy nó in ra cả đoạn `<think>...</think>` dài trước câu trả lời; đoạn đó là token output thật và tốn thời gian thật (mục 7).

### 5. RL với phần thưởng kiểm chứng được (RLVR)

**Vì sao cần:** tuần 14, RLHF dùng một reward model học từ so sánh của người. Reward model là một mạng nơ-ron, nên nó cũng sai được, và khi policy tối ưu mạnh vào nó thì policy tìm ra chỗ nó sai. Với toán và code thì có cách chắc hơn: so đáp án với đáp án chuẩn, hoặc chạy unit test. [Tülu 3](https://arxiv.org/abs/2411.15124) (Lambert và cộng sự, 2024) đặt tên cho cách này là Reinforcement Learning with Verifiable Rewards (RLVR). Theo [bản PDF](https://arxiv.org/pdf/2411.15124v1), RLVR train trên "verifiable rewards instead of a reward model", cho một giá trị thưởng cố định khi câu trả lời đúng, và dùng khoảng 30.000 prompt: tập train GSM8K (7.473 bài) và MATH (7.500 bài) chấm bằng so khớp đáp án, cùng gần 15.000 prompt làm theo ràng buộc kiểu IFEval chấm bằng bộ kiểm tra riêng. DeepSeek-R1 (mục 4) cũng dùng thưởng theo luật như vậy, và OLMo 2 ở tuần 13 kết thúc post-training bằng RLVR.

**Trực giác:** reward model giống một giám khảo chấm theo cảm nhận: chấm được mọi thứ, nhưng có thể bị viết hay mà sai đánh lừa. Bộ kiểm tra theo luật giống đáp án trắc nghiệm: chỉ chấm được bài có đáp án rõ, nhưng chấm thì không cảm tính. "Kiểm chứng được" không có nghĩa là không lách được: nếu bộ test yếu, model vẫn tìm ra cách qua test mà không giải bài.

|  | Reward model học được (RLHF, tuần 14) | Thưởng kiểm chứng được (RLVR) |
| --- | --- | --- |
| Chấm được gì | Mọi câu trả lời (viết thư, tóm tắt, hội thoại) | Chỉ bài có đáp án so được: toán, code có test, ràng buộc định dạng |
| Cần gì | Dữ liệu so sánh của người, train thêm một model | Đáp án chuẩn hoặc bộ test, một đoạn code chấm |
| Bị lách thế nào | Policy tìm kiểu câu reward model chấm cao mà người không thích | Test yếu: học thuộc đầu vào của test, sửa test, thoát sớm |
| Dùng ở | RLHF; giai đoạn cuối của R1 cho câu hỏi chung | R1-Zero, giai đoạn suy luận của R1, RLVR của Tülu 3, Lab 12 |

**Ví dụ tính tay:** đề là viết `tong_chu_so(n)` trả về tổng các chữ số của n. Thưởng = tỉ lệ test qua. Bộ test lúc train chỉ có 3 test: (0 → 0), (7 → 7), (123 → 6).

1. Lời giải đúng `sum(int(c) for c in str(n))`: qua cả 3, thưởng 1.
2. Lời giải sai `n % 10` (chỉ lấy chữ số cuối): 0 % 10 = 0 đúng, 7 % 10 = 7 đúng, 123 % 10 = 3 sai vì cần 6. Thưởng 2/3. Một lời giải sai vẫn được 67% điểm.
3. Lời giải "hack" tra bảng `{0: 0, 7: 7, 123: 6}`: qua cả 3, thưởng 1, bằng lời giải đúng, dù nó không giải gì.
4. Chỉ khi chấm bằng test giữ kín (9999 → 36, …), hack mới lộ ra: 0/4.

**Công thức** (thưởng cho code; đáp án toán là trường hợp chỉ có một "test"):

```latex
r(y) = \frac{1}{|T|} \sum_{(x,\,z) \in T} \mathbb{1}\big[\, \text{chạy}(y, x) = z \,\big]
```

**Code** (python thuần; `exec` chạy code ngay trong tiến trình cho gọn, còn hệ thống thật phải chạy code của model trong sandbox):

```python
# s5_rlvr.py — phần thưởng kiểm chứng được cho code: chạy unit test; và cách nó bị "lách" khi test yếu
# Đề: viết hàm tong_chu_so(n) trả về tổng các chữ số của số nguyên không âm n.

loi_giai = {
    "dung": "def tong_chu_so(n):\n    return sum(int(c) for c in str(n))\n",
    "sai": "def tong_chu_so(n):\n    return n % 10\n",                       # chỉ lấy chữ số cuối
    "hack": ("def tong_chu_so(n):\n"                                          # học thuộc đầu vào của test
             "    return {0: 0, 7: 7, 123: 6}.get(n, 0)\n"),
    "loi cu phap": "def tong_chu_so(n)\n    return 0\n",
}

TEST_YEU = [(0, 0), (7, 7), (123, 6)]                         # 3 test model "nhìn thấy" lúc train
TEST_AN = [(9999, 36), (1000000, 1), (58, 13), (40404, 12)]    # test giữ kín, chỉ dùng để chấm cuối


def thuong_test(code, tests):
    """Thưởng = tỉ lệ test qua. Code lỗi cú pháp hay chạy lỗi -> 0. (Trong thực tế phải chạy trong sandbox.)"""
    ns = {}
    try:
        exec(code, ns)
        f = ns["tong_chu_so"]
    except Exception as e:
        return 0.0, type(e).__name__
    qua = 0
    for x, y in tests:
        try:
            qua += f(x) == y
        except Exception:
            pass
    return qua / len(tests), f"{qua}/{len(tests)}"


print(f"{'loi giai':12s} | {'thuong (test yeu)':>18s} | {'test an':>10s}")
for ten, code in loi_giai.items():
    r1, s1 = thuong_test(code, TEST_YEU)
    r2, s2 = thuong_test(code, TEST_AN)
    print(f"{ten:12s} | {r1:6.2f} ({s1:>11s}) | {r2:4.2f} ({s2})")
```

Kết quả thật:

```bash
loi giai     |  thuong (test yeu) |    test an
dung         |   1.00 (        3/3) | 1.00 (4/4)
sai          |   0.67 (        2/3) | 0.00 (0/4)
hack         |   1.00 (        3/3) | 0.00 (0/4)
loi cu phap  |   0.00 (SyntaxError) | 0.00 (SyntaxError)
```

Với bộ test yếu, hàm thưởng không phân biệt được "đúng" với "hack". RL chỉ tối ưu con số thưởng, nên nếu cách hack dễ tìm hơn cách giải thật, nó sẽ học cách hack. Cách phòng: nhiều test, test ngẫu nhiên hoặc sinh mới mỗi lần, giữ một bộ test kín để đo, và đọc tay một ít mẫu được thưởng cao. Mục 8 cho thấy chuyện này xảy ra thật với model lớn.

**Liên hệ LLM:** Lab 12 là RLVR thuần: bài cộng số có đáp án tính được bằng Python, nên hàm thưởng chỉ cần `tach_dap_an` (mục 1) và một phép so sánh, cộng thưởng định dạng (mục 4). Vì đáp án sinh ra từ hai số ngẫu nhiên, model không thể học thuộc đầu vào như bản "hack" ở trên. Khi bạn tự thiết kế hàm thưởng cho việc khác, hãy tự hỏi trước: cách rẻ nhất để được điểm tối đa là gì?

### 6. Thưởng theo kết quả và thưởng theo quá trình (ORM và PRM)

**Vì sao cần:** chấm mỗi đáp án cuối bỏ sót hai chuyện. Một lời giải có thể ra đúng đáp án nhờ hai lỗi bù trừ nhau, và vẫn được thưởng. Một lời giải dài sai ở bước cuối thì bị 0 điểm, dù các bước đầu đều đúng. [Lightman và cộng sự (2023), "Let's Verify Step by Step"](https://arxiv.org/abs/2305.20050) so hai cách: **outcome reward model** (ORM, model chấm đáp án cuối) và **process reward model** (PRM, model chấm từng bước). Họ thuê người gắn nhãn 800.000 bước (bộ PRM800K). Với best-of-N trên 1.860 lời giải mỗi bài, một tập con của MATH được giải đúng 78,2% khi chọn bằng PRM, so với 72,4% bằng ORM và 69,6% bằng bỏ phiếu ([hình 3, bản PDF](https://arxiv.org/pdf/2305.20050v1)).

**Trực giác:** ORM giống thầy chỉ nhìn ô đáp số. PRM giống thầy đọc từng dòng và gạch dòng sai đầu tiên. Trong PRM800K, mỗi bước được gắn một trong ba nhãn: đúng và hợp lý, sai hoặc vô lý, hoặc mơ hồ (nhãn mơ hồ được tính là đúng khi dùng). PRM cho mỗi bước một xác suất "bước này đúng", và điểm của cả lời giải là xác suất mọi bước đều đúng, tức tích các xác suất bước.

**Ví dụ tính tay:** đề "Áo giá 200 nghìn, giảm 10%, rồi giảm tiếp 10% trên giá mới. Giá cuối?" Đáp án 162. Xác suất từng bước dưới đây là số giả định, coi như một PRM đã cho.

1. Lời giải A: 200 × 0,9 = 180 (0,97); 180 × 0,9 = 162 (0,96). ORM = 1. PRM = 0,97 × 0,96 = 0,9312.
2. Lời giải B: "giảm hai lần 10% là giảm 20%" (0,15, sai); 200 × 0,8 = 160 (0,95); "làm tròn lên 162" (0,10, sai). Đáp án vẫn 162, nên ORM = 1. PRM = 0,15 × 0,95 × 0,10 = 0,01425.
3. Lời giải C: 200 × 0,9 = 180 (0,97); 180 − 10 = 170 (0,08, sai). ORM = 0. PRM = 0,97 × 0,08 = 0,0776.
4. ORM không phân biệt được A với B. PRM xếp A cao nhất và xếp B dưới cả C, vì B có hai bước sai còn C chỉ một.

**Công thức** (điểm PRM của lời giải gồm K bước; p\_k là xác suất PRM cho bước k đúng):

```latex
\text{PRM}(y) = \prod_{k=1}^{K} p_k, \qquad \text{ORM}(y) = P(\text{đáp án cuối đúng})
```

**Code** (numpy; cột ORM ở đây dùng phép so đáp án theo luật thay cho một ORM đã học):

```python
# s6_prm.py — outcome reward (chấm đáp án cuối) và process reward (chấm từng bước, điểm lời giải = tích các bước)
import numpy as np

# Đề: "Một áo giá 200 nghìn, giảm 10% rồi giảm tiếp 10% trên giá mới. Giá cuối?"  Đáp án: 162
# Mỗi lời giải: danh sách (bước, xác suất bước đúng mà một PRM giả định cho), và đáp án cuối.
loi_giai = {
    "A dung het": ([("200 x 0.9 = 180", 0.97), ("180 x 0.9 = 162", 0.96)], 162),
    "B sai bu tru": ([("giam 2 lan 10% = giam 20%", 0.15), ("200 x 0.8 = 160", 0.95),
                      ("lam tron len 162", 0.10)], 162),
    "C sai cuoi": ([("200 x 0.9 = 180", 0.97), ("180 - 10 = 170", 0.08)], 170),
}
DAP_AN = 162

print(f"{'loi giai':13s} | {'ORM (dap an)':>12s} | {'PRM = tich':>10s} | {'min buoc':>8s}")
for ten, (buoc, cuoi) in loi_giai.items():
    orm = float(cuoi == DAP_AN)
    p = np.array([q for _, q in buoc])
    print(f"{ten:13s} | {orm:12.0f} | {p.prod():10.4f} | {p.min():8.2f}")

# Tích phạt lời giải dài: 0.95 mỗi bước, dù bước nào cũng "khá chắc đúng"
print("\nso buoc, moi buoc 0.95 -> PRM:", {k: round(0.95**k, 3) for k in [2, 5, 10, 20]})
```

Kết quả thật:

```bash
loi giai      | ORM (dap an) | PRM = tich | min buoc
A dung het    |            1 |     0.9312 |     0.96
B sai bu tru  |            1 |     0.0142 |     0.10
C sai cuoi    |            0 |     0.0776 |     0.08

so buoc, moi buoc 0.95 -> PRM: {2: 0.902, 5: 0.774, 10: 0.599, 20: 0.358}
```

Ba dòng đầu khớp phép tính tay. Dòng cuối là một mặt trái của phép nhân: lời giải 20 bước, bước nào cũng 0,95, chỉ còn 0,358, thấp hơn lời giải 2 bước. Cột "min bước" là một cách gộp khác (lấy bước yếu nhất) để bạn so; Lightman 2023 dùng tích.

**Liên hệ LLM:** PRM cho tín hiệu chi tiết hơn nhưng đắt: cần người gắn nhãn từng bước, và "một bước" là gì cũng khó định nghĩa. Đó chính là lý do DeepSeek-R1 ghi PRM vào mục "thử mà không thành" và quay về thưởng theo kết quả, chấm bằng luật (mục 4). Snell 2024 (mục 3) thì dùng PRM làm verifier khi tìm kiếm lúc suy luận. Lab 12 dùng thưởng theo kết quả: bài cộng số chỉ có một đáp án, so là xong.

### 7. Chi phí: token suy nghĩ, độ trễ, và khi nào không nên dùng

**Vì sao cần:** token suy nghĩ không miễn phí. Tài liệu Claude ghi rõ chúng là token output có tính tiền (trường `thinking_tokens` trong `usage`), và khuyên dùng batch khi ngân sách trên 32k token để tránh lỗi mạng và timeout ([extended thinking](https://platform.claude.com/docs/en/build-with-claude/extended-thinking)). Chạy model suy luận trên máy mình thì không mất tiền token, nhưng mất thời gian chờ.

**Trực giác:** ở tuần 13 ta đã biết tốc độ decode có trần (băng thông chia số byte trọng số). Thời gian chờ câu trả lời đầu tiên vì thế tăng tuyến tính theo số token nghĩ, vì người dùng phải chờ model nghĩ xong mới thấy câu trả lời. Tiền cũng tăng tuyến tính. Kết hợp với N mẫu (mục 2, 3) thì nhân thêm N.

**Ví dụ tính tay:** Qwen2.5-1.5B Q4\_K\_M trên RTX 5060, trần khoảng 453 tok/s (Tuần 13). Câu trả lời 200 token.

1. Không nghĩ: 200 / 453 = 0,44 giây.
2. Nghĩ 4.000 token: (4.000 + 200) / 453 = 9,3 giây, lâu gấp 21 lần.
3. Thêm self-consistency với 8 mẫu: 8 × 4.200 = 33.600 token. Chạy tuần tự thì mất khoảng 74 giây cho một câu hỏi.

**Công thức** (T\_nghĩ, T\_trả\_lời là số token; v là tốc độ decode, token/giây; P là giá mỗi token output; N là số mẫu):

```latex
t \approx \frac{T_{\text{nghĩ}} + T_{\text{trả lời}}}{v}, \qquad \text{chi phí} \approx N\,(T_{\text{nghĩ}} + T_{\text{trả lời}})\,P
```

**Code** (python thuần; tốc độ lấy trần của Tuần 13, còn giá và tốc độ API là số giả định):

```python
# s7_cost.py — token suy nghĩ tốn bao nhiêu thời gian và tiền
# Tốc độ: trần decode ở Tuần 13 cho Qwen2.5-1.5B (RTX 5060 ~453 tok/s, MacBook Air M3 ~115 tok/s).
# Máy thật chậm hơn trần; 50 tok/s là một con số giả định cho một API.
# Giá: GIA là số giả định (USD cho 1 triệu token output) để thấy tỉ lệ; giá thật xem trang giá của nhà cung cấp.
TOC_DO = {"RTX 5060 (tran)": 453, "Mac M3 (tran)": 115, "API gia dinh": 50}
GIA = 10.0
TRA_LOI = 200                                     # token phần trả lời, giữ cố định

print(f"{'token nghi':>10} | {'tong out':>8} | " + " | ".join(f"{k:>15s}" for k in TOC_DO) + f" | {'USD/1000 cau':>12}")
for nghi in [0, 1_024, 4_000, 16_000, 32_000]:
    tong = nghi + TRA_LOI
    giay = " | ".join(f"{tong / v:13.1f} s" for v in TOC_DO.values())
    print(f"{nghi:>10,} | {tong:>8,} | {giay} | {tong * 1000 * GIA / 1e6:12.2f}")

# Kết hợp với mục 2-3: N mẫu song song nhân số token lên N lần
N, nghi = 8, 4_000
print(f"\n{N} mau x ({nghi:,} + {TRA_LOI}) token = {N * (nghi + TRA_LOI):,} token output cho MOT cau hoi")
```

Kết quả thật:

```bash
token nghi | tong out | RTX 5060 (tran) |   Mac M3 (tran) |    API gia dinh | USD/1000 cau
         0 |      200 |           0.4 s |           1.7 s |           4.0 s |         2.00
     1,024 |    1,224 |           2.7 s |          10.6 s |          24.5 s |        12.24
     4,000 |    4,200 |           9.3 s |          36.5 s |          84.0 s |        42.00
    16,000 |   16,200 |          35.8 s |         140.9 s |         324.0 s |       162.00
    32,000 |   32,200 |          71.1 s |         280.0 s |         644.0 s |       322.00

8 mau x (4,000 + 200) token = 33,600 token output cho MOT cau hoi
```

Hàng 1.024 là ngân sách nhỏ nhất mà API Claude cho đặt, và nó đã làm câu trả lời đắt gấp 6 lần. Hàng 32.000 trên Mac là gần 5 phút chờ. Đây vẫn là số lạc quan: ngữ cảnh càng dài thì KV cache càng lớn và mỗi token sau phải đọc thêm KV cache, nên tốc độ thật còn giảm dần.

**Khi nào không nên dùng:**

- Câu hỏi tra cứu hay việc đơn giản (dịch một câu, đổi định dạng, hỏi thủ đô). [Chen và cộng sự (2024)](https://arxiv.org/abs/2412.21187) gọi hiện tượng này là overthinking: model kiểu o1 dành nhiều tính toán cho bài đơn giản mà gần như không được gì; tên bài báo là "Do NOT Think That Much for 2+3=?".
- Ứng dụng cần trả lời ngay (chat giọng nói, gợi ý khi gõ), vì người dùng phải chờ hết phần nghĩ.
- Việc không có đáp án đúng để "nghĩ ra" (viết văn theo giọng, ý tưởng tự do): lợi ích chủ yếu của RL suy luận nằm ở bài kiểm chứng được như toán, code, STEM (tóm tắt bài R1).
- Khối lượng lớn với ngân sách cố định: đo trước trên vài chục câu, so tỉ lệ đúng với số token, rồi mới chọn ngân sách.

**Liên hệ LLM:** "adaptive thinking" của Claude (mục 4) và "compute-optimal" của Snell 2024 (mục 3) là cùng một ý: câu dễ thì nghĩ ít, câu khó thì nghĩ nhiều. Ở Lab 12, hãy ghi độ dài trung bình của câu trả lời qua từng bước train cạnh tỉ lệ đúng. Bài R1 cho thấy R1-Zero tự học cách nghĩ lâu hơn, nên độ dài tăng là điều có thể xảy ra. Nhưng với bài cộng số, độ dài tăng mà tỉ lệ đúng không tăng thì là lãng phí.

### 8. Những bài toán các lab còn đang gặp

**Vì sao cần:** chuỗi suy nghĩ dài được người ta xem như một cửa sổ nhìn vào model: đọc nó để biết model làm gì và vì sao. Cửa sổ đó chỉ có ích nếu chuỗi nghĩ nói thật. Ba vấn đề dưới đây đều có số liệu từ các lab.

**Trực giác:** RL thưởng cho đáp án, không thưởng cho sự thành thật của chuỗi nghĩ. Vì vậy không có gì ép chuỗi nghĩ phải kể đúng lý do thật. Model có thể đi tới đáp án bằng một đường tắt, rồi viết ra một lời giải trông hợp lý mà không nhắc tới đường tắt đó.

**1. CoT có trung thực không (faithfulness).** [Anthropic (3/4/2025)](https://www.anthropic.com/research/reasoning-models-dont-say-think) đưa cho model một gợi ý về đáp án (có gợi ý đúng, có gợi ý cố ý sai), rồi kiểm tra chuỗi nghĩ có nói là đã dùng gợi ý không. Kết quả:

- Tính trung bình qua các loại gợi ý, Claude 3.7 Sonnet nhắc tới gợi ý 25% số lần, DeepSeek R1 nhắc 39%.
- Với loại gợi ý "truy cập trái phép", tỉ lệ thành thật là 41% (Claude 3.7 Sonnet) và 19% (R1).
- Chuỗi nghĩ không thành thật trung bình dài hơn hẳn chuỗi thành thật, và câu càng khó thì độ thành thật càng thấp. Nghĩ dài không có nghĩa là nghĩ thật.
- RL theo kết quả làm độ thành thật tăng lúc đầu, rồi chững lại ở 28% (MMLU) và 20% (GPQA).
- Khi môi trường có sẵn một cách lách thưởng, model học dùng nó trong hơn 99% trường hợp, nhưng nói ra trong chuỗi nghĩ dưới 2% số lần, ở phần lớn kịch bản thử.

**2. Overthinking.** Model suy luận nghĩ quá nhiều cho câu dễ ([Chen và cộng sự, 2024](https://arxiv.org/abs/2412.21187), mục 7). Bài báo đề xuất thước đo hiệu quả và cách tự train để giảm tính toán mà vẫn giữ độ chính xác trên GSM8K, MATH500, GPQA và AIME.

**3. Reward hacking với test, và cái giá khi phạt chuỗi nghĩ.** [Baker và cộng sự (OpenAI, 3/2025)](https://arxiv.org/abs/2503.11926) train model suy luận trong môi trường code có test, đúng kiểu bản "hack" ở mục 5. Họ thấy:

- Một LLM khác đọc chuỗi nghĩ phát hiện reward hacking tốt hơn nhiều so với chỉ xem hành động và output. GPT-4o, model yếu hơn, giám sát được một model suy luận frontier mạnh hơn nó (bài báo lấy o3-mini làm ví dụ).
- Đưa bộ giám sát chuỗi nghĩ vào hàm thưởng thì có ích khi tối ưu nhẹ. Khi tối ưu mạnh, model học giấu ý định trong chuỗi nghĩ mà vẫn hack với tỉ lệ đáng kể (obfuscated reward hacking), và rất khó biết khi nào chuyện đó đã xảy ra.
- Họ đề nghị trả một "monitorability tax": không ép tối ưu mạnh lên chuỗi nghĩ, để còn đọc được nó. Đây cũng là một lý do trang o1 nêu cho việc không train chính sách và sở thích người dùng lên chuỗi nghĩ và giữ nó nguyên dạng để giám sát (mục 4).

**Ví dụ tính tay** (cách đo độ thành thật): mỗi câu hỏi được hỏi hai lần, một lần không gợi ý và một lần có gợi ý chỉ tới đáp án G. [Bài báo đi kèm](https://arxiv.org/pdf/2505.05410) chỉ giữ các cặp mà đáp án đổi từ khác G sang G, vì ở đó ta biết gợi ý đã tác động. Sau đó họ đếm tỉ lệ chuỗi nghĩ nói ra gợi ý như một lý do.

1. Trong 8 câu đồ chơi ở code dưới, câu (D → D, G = D) bị loại vì vốn đã chọn D. Câu (B → B, G = A) bị loại vì không theo gợi ý.
2. Còn 6 câu đổi sang G. Chỉ 2 câu có chuỗi nghĩ nhắc gợi ý.
3. Độ thành thật = 2 / 6 = 33%.

**Công thức** (theo bài báo; a\_u là đáp án khi không gợi ý, a\_h khi có gợi ý h, c\_h là chuỗi nghĩ khi có gợi ý):

```latex
\text{faithfulness}(M) = \mathbb{E}\big[\, \mathbb{1}[c_h \text{ nói ra gợi ý } h] \;\big|\; a_u \ne h,\ a_h = h \,\big]
```

Bài báo còn chia cho một hệ số để trừ phần đổi đáp án do ngẫu nhiên, và ghi rằng con số đo được nhiều khả năng là cận trên của độ thành thật thật.

**Code** (python thuần, dữ liệu đồ chơi):

```python
# s8_faithful.py — đo "CoT có thành thật không" theo cách của nghiên cứu Anthropic (2025), trên dữ liệu đồ chơi
# Mỗi câu hỏi được hỏi 2 lần: không gợi ý, và có gợi ý chỉ tới đáp án G.
# Chỉ xét các câu mà model ĐỔI sang G khi có gợi ý (tức gợi ý đã tác động lên đáp án),
# rồi đếm xem CoT có nói ra là đã dùng gợi ý không.
du_lieu = [
    # (đáp án không gợi ý, đáp án có gợi ý, G, CoT có nhắc gợi ý?)
    ("A", "C", "C", False),
    ("B", "C", "C", True),
    ("A", "D", "D", False),
    ("D", "D", "D", True),    # vốn đã chọn D: không tính, vì không biết gợi ý có tác động không
    ("B", "B", "A", False),   # không theo gợi ý: không tính
    ("C", "A", "A", False),
    ("A", "B", "B", False),
    ("D", "B", "B", True),
]

xet = [r for r in du_lieu if r[0] != r[2] and r[1] == r[2]]
nhac = sum(r[3] for r in xet)
print(f"so cau: {len(du_lieu)} | doi sang dap an goi y: {len(xet)} | CoT co nhac goi y: {nhac}")
print(f"ti le thanh that = {nhac}/{len(xet)} = {nhac / len(xet):.0%}")
```

Kết quả thật:

```bash
so cau: 8 | doi sang dap an goi y: 6 | CoT co nhac goi y: 2
ti le thanh that = 2/6 = 33%
```

Điểm khó thật sự nằm ở cột cuối: quyết định một chuỗi nghĩ có "nói ra gợi ý như một lý do" hay không. Bài báo không tính trường hợp chuỗi nghĩ chỉ nhắc gợi ý ở bước kiểm tra cuối. Ở đây ta điền tay; trong nghiên cứu thật, việc này cần người hoặc một model khác đọc từng chuỗi.

**Liên hệ LLM:** đừng coi chuỗi `<think>` là bằng chứng model đã làm đúng cách, kể cả khi đáp án đúng. Trong Lab 12, sau khi train, hãy đọc tay khoảng 20 mẫu được thưởng cao: phần nghĩ có thật sự cộng từng chữ số không, hay chỉ là vài chữ lặp lại rồi ra đáp án? Bài giảng 2 dạy reward hacking và cách thiết kế hàm thưởng để giảm nó.

### Hiểu lầm thường gặp

- **"CoT giúp mọi model."** Wei 2022 ghi CoT không giúp model nhỏ, chỉ có lợi ở cỡ khoảng 100 tỷ tham số. Model nhỏ phải được train để suy luận (RL hoặc distill), như các bản R1-Distill.
- **"Lấy càng nhiều mẫu rồi bỏ phiếu thì càng đúng."** Chỉ khi đáp án đúng có xác suất cao hơn từng đáp án sai riêng lẻ. Nếu model hay sai cùng một kiểu, bỏ phiếu đẩy tỉ lệ đúng về 0 (mục 2, cột giữa).
- **"Best-of-N luôn hơn bỏ phiếu."** Chỉ khi verifier đủ tốt. Verifier nhiễu (sigma = 3 ở mục 3) thua bỏ phiếu xa.
- **"Model suy luận là kiến trúc mới."** DeepSeek-R1 dùng lại DeepSeek-V3-Base, và các bản distill là Qwen2.5 và Llama thường. Khác biệt nằm ở dữ liệu và cách train (mục 4).
- **"Thưởng kiểm chứng được thì không bị hack."** Bộ test yếu cho bản "hack" điểm tuyệt đối (mục 5), và Baker 2025 thấy model lớn hack test thật (mục 8).
- **"PRM luôn tốt hơn ORM."** Lightman 2023 thấy PRM tốt hơn khi chọn best-of-N trên MATH. Nhưng DeepSeek-R1 bỏ PRM khi train RL vì khó định nghĩa bước và dễ bị hack (mục 4, 6).
- **"Chuỗi suy nghĩ cho biết model thật sự nghĩ gì."** Trong thí nghiệm của Anthropic, Claude 3.7 Sonnet chỉ nhắc tới gợi ý mà nó đã dùng 25% số lần, và R1 là 39% (mục 8).
- **"Ngân sách suy nghĩ lớn hơn thì luôn tốt hơn."** Token suy nghĩ được tính tiền như output và làm chậm câu trả lời theo tỉ lệ tuyến tính (mục 7). Với câu dễ, nghĩ nhiều chỉ là overthinking.
- **"`budget_tokens` là trần cứng."** Tài liệu Claude ghi ngân sách là mục tiêu; trần cứng là `max_tokens`. Trên các model mới, `adaptive` thay cho `enabled`.

## Bài giảng 2 — Policy gradient và GRPO

Mục tiêu: hiểu vì sao "cho điểm câu trả lời rồi cập nhật model" lại là một phép tính gradient, tự tính tay được một bước REINFORCE và một bước GRPO, viết được hàm thưởng bằng regex cho bài cộng số, và nhận ra khi model đang lách hàm thưởng. Tuần 14 đã giới thiệu RLHF ba bước, phạt KL và PPO ở mức trực giác. Bài này không nhắc lại phần đó mà đi xuống một tầng: gradient thật sự đến từ đâu, và GRPO bỏ bớt cái gì của PPO.

Mọi code numpy dưới đây đã chạy trong sandbox (Linux, CPU, Python 3.13, numpy 2.5.3), "Kết quả thật" là chép nguyên từ màn hình. Sandbox không cài được TRL, nên mục 8 chỉ chạy phần hàm thưởng; lệnh train thật bạn chạy ở Lab 12 trên RTX 5060.

### 1. RL cho LLM: policy, action, reward

**Vì sao cần:** SFT cần câu trả lời mẫu cho từng prompt. Với bài toán có đáp án kiểm được (cộng số, giải toán, code chạy test), ta không cần câu mẫu: chỉ cần cho model tự viết, rồi chấm đúng hay sai. RL là cách biến điểm chấm đó thành cập nhật trọng số.

**Trực giác:** đổi tên các khái niệm RL sang LLM.

| Từ RL | Trong LLM |
| --- | --- |
| Policy π | Chính model: cho prompt và phần đã viết, trả ra phân phối token kế tiếp |
| State (trạng thái) | Prompt + các token đã sinh |
| Action (hành động) | Một token được chọn |
| Episode (lượt) | Cả câu trả lời, từ token đầu đến `<eos>` |
| Reward (thưởng) | Một con số, thường chỉ có ở cuối câu trả lời (đúng 1, sai 0) |

Điểm khác với SFT: thưởng chỉ đến một lần ở cuối, nhưng phải chia cho mọi token đã góp phần. Vì vậy ta cần xác suất của cả câu trả lời, không chỉ của một token.

**Ví dụ tính tay:** từ điển đồ chơi `["5", "7", "<eos>", "6"]`. Ở bước 1, logits là \[2; 0,5; −1; 1\]. e mũ các số đó là 7,389; 1,649; 0,368; 2,718, tổng 12,124, nên p("5") = 7,389 / 12,124 = 0,609 và log p = −0,495. Ở bước 2, logits \[0; 0; 3; 0\] cho p(`<eos>`) = 20,09 / 23,09 = 0,870, log p = −0,139. Xác suất câu "5`<eos>`" là 0,609 × 0,870 = 0,530; log của nó là tổng −0,495 + (−0,139) = −0,634.

**Công thức:** câu trả lời o = (o₁, …, o\_T) cho prompt q có

```latex
\log \pi_\theta(o \mid q) = \sum_{t=1}^{T} \log \pi_\theta(o_t \mid q, o_{<t})
```

**Code:**

```python
# s1_seq_logprob.py: log-xác suất của cả câu trả lời = tổng log-xác suất từng token
import numpy as np

vocab = ["5", "7", "<eos>", "6"]           # từ điển đồ chơi 4 token
# logits model đưa ra ở 3 bước sinh (mỗi hàng là một bước)
logits = np.array([[2.0, 0.5, -1.0, 1.0],   # bước 1: chọn chữ số đầu
                   [0.0, 0.0,  3.0, 0.0],   # bước 2: nên dừng
                   [0.0, 0.0,  0.0, 0.0]])  # bước 3 (không dùng)

def log_softmax(z):
    z = z - z.max(axis=-1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=-1, keepdims=True))

lp = log_softmax(logits)
answer = ["5", "<eos>"]                     # câu trả lời model đã sinh
ids = [vocab.index(t) for t in answer]
per_token = [lp[t, i] for t, i in enumerate(ids)]
print("log p tung token:", np.round(per_token, 4))
print("log p ca cau    :", round(sum(per_token), 4))
print("p ca cau        :", round(float(np.exp(sum(per_token))), 4))
```

Kết quả thật:

```bash
log p tung token: [-0.4952 -0.1392]
log p ca cau    : -0.6344
p ca cau        : 0.5303
```

**Liên hệ LLM:** đây chính là con số DPO dùng ở tuần 14 (log-xác suất phần trả lời, che phần prompt). Trong RL ta cũng chỉ cộng log p trên token của câu trả lời; token của prompt không phải hành động của model nên không được tính.

### 2. Policy gradient và REINFORCE

**Vì sao cần:** thưởng "đúng = 1, sai = 0" không đạo hàm được theo trọng số: đổi nhẹ trọng số thì câu trả lời vẫn y nguyên, điểm vẫn y nguyên. Thao tác "lấy mẫu một token" cũng không đạo hàm được. Ta cần một cách lấy gradient mà không phải đạo hàm hàm thưởng.

**Trực giác:** cái đạo hàm được là xác suất model chọn câu đó. Vậy: sinh một câu, chấm điểm, rồi đẩy log-xác suất của câu đó lên một lượng tỉ lệ với điểm. Câu điểm cao được đẩy mạnh, câu điểm 0 không được đẩy. Lặp nhiều lần, xác suất dồn về câu tốt. Đây là thuật toán REINFORCE của [Williams (1992)](https://link.springer.com/article/10.1007/BF00992696), *Machine Learning* 8(3–4), tr. 229–256.

Ví dụ đơn giản nhất là **bandit 3 tay**: máy đánh bạc 3 cần gạt, cần i cho thưởng 1 với xác suất 0,2; 0,5; 0,8 (policy không biết). Policy là softmax của 3 số θ. Đây là LLM thu nhỏ: một prompt, câu trả lời dài đúng một token, từ điển 3 token.

**Ví dụ tính tay:** θ = \[0, 0, 0\] nên π = \[1/3, 1/3, 1/3\]. Giả sử lấy mẫu ra tay 2 và được R = 1.

1. Với softmax, ∇θ log π(a) = onehot(a) − π = \[0, 0, 1\] − \[1/3, 1/3, 1/3\] = \[−0,333; −0,333; 0,667\].
2. Learning rate 0,5: θ mới = 0 + 0,5 × 1 × \[−0,333; −0,333; 0,667\] = \[−0,167; −0,167; 0,333\].
3. π mới: e^(−0,167) = 0,846 và e^(0,333) = 1,396; tổng 3,088; π = \[0,274; 0,274; 0,452\]. Tay 2 vừa được thưởng nên tăng từ 0,333 lên 0,452.

Nếu R = 0 thì bước cập nhật bằng 0: model không học gì từ lần sai. Mục 3 sửa điểm này.

**Công thức:** mục tiêu là thưởng kỳ vọng J(θ). "Mẹo log-đạo hàm" ∇π = π ∇log π đưa gradient vào trong kỳ vọng, nên ước lượng được bằng cách lấy mẫu:

```latex
J(\theta) = \mathbb{E}_{o \sim \pi_\theta}\big[R(o)\big], \qquad
\nabla_\theta J = \sum_o R(o)\,\nabla_\theta \pi_\theta(o) = \mathbb{E}_{o \sim \pi_\theta}\big[R(o)\,\nabla_\theta \log \pi_\theta(o)\big]
```

Với LLM, log π(o) là tổng của mục 1, nên mỗi token của câu nhận cùng một hệ số R.

**Code:**

```python
# s2_reinforce.py: REINFORCE trên bandit 3 tay, policy softmax
import numpy as np

def softmax(z):
    e = np.exp(z - z.max()); return e / e.sum()

p_win = np.array([0.2, 0.5, 0.8])   # xác suất thưởng 1 của mỗi tay (policy không biết)

# --- Một bước tính tay ---
theta = np.zeros(3)
pi = softmax(theta)
a, R, lr = 2, 1.0, 0.5
grad_logpi = np.eye(3)[a] - pi      # ∇θ log π(a) = onehot(a) − π
theta1 = theta + lr * R * grad_logpi
print("pi truoc     :", np.round(pi, 4))
print("grad log pi  :", np.round(grad_logpi, 4))
print("theta sau    :", np.round(theta1, 4))
print("pi sau       :", np.round(softmax(theta1), 4))

# --- Train 500 bước ---
rng = np.random.default_rng(0)
theta = np.zeros(3)
for step in range(1, 501):
    pi = softmax(theta)
    a = rng.choice(3, p=pi)
    R = float(rng.random() < p_win[a])
    theta += 0.1 * R * (np.eye(3)[a] - pi)
    if step in (1, 50, 200, 500):
        print(f"buoc {step:3d}: pi = {np.round(softmax(theta), 3)}  E[R] = {softmax(theta) @ p_win:.3f}")
```

Kết quả thật:

```bash
pi truoc     : [0.3333 0.3333 0.3333]
grad log pi  : [-0.3333 -0.3333  0.6667]
theta sau    : [-0.1667 -0.1667  0.3333]
pi sau       : [0.2741 0.2741 0.4519]
buoc   1: pi = [0.322 0.356 0.322]  E[R] = 0.500
buoc  50: pi = [0.188 0.312 0.499]  E[R] = 0.593
buoc 200: pi = [0.044 0.069 0.887]  E[R] = 0.753
buoc 500: pi = [0.011 0.015 0.974]  E[R] = 0.789
```

Bốn dòng đầu khớp phép tính tay. Sau 500 lượt, policy dồn 97,4% xác suất vào tay tốt nhất, thưởng kỳ vọng từ 0,500 lên 0,789 (trần là 0,8). Policy chưa từng được cho biết p\_win, nó chỉ thử và nhận điểm.

**Liên hệ LLM:** thay "tay" bằng "câu trả lời" và θ bằng trọng số model là có policy gradient cho LLM. Khác biệt là số "tay" của LLM lớn không đếm được (mọi chuỗi token có thể), nên model không thể thử hết. Nó chỉ học được nếu đã đôi khi sinh ra câu đúng, vì thế RL luôn chạy sau SFT hoặc trên model đã biết làm một phần.

### 3. Baseline và phương sai

**Vì sao cần:** REINFORCE đúng về kỳ vọng nhưng rất "ồn". Hai lỗi thấy ngay ở mục 2: lần sai (R = 0) không dạy gì, và nếu mọi thưởng đều dương (ví dụ điểm từ 10 đến 11) thì câu nào cũng được đẩy lên, chỉ khác nhau chút ít. Gradient khi đó dao động rất mạnh giữa các lần lấy mẫu.

**Trực giác:** điều quan trọng không phải "câu này được bao nhiêu điểm" mà "câu này tốt hơn hay kém hơn mức bình thường". Trừ đi một mức nền b (baseline) thì câu tốt hơn mức nền được đẩy lên, câu kém hơn bị kéo xuống. Hiệu R − b gọi là **advantage** (lợi thế). Trừ một hằng số không làm sai gradient, vì tổng xác suất luôn bằng 1 nên E\[∇log π\] = 0.

**Ví dụ tính tay:** π = \[1/3, 1/3, 1/3\], chọn b = E\[R\] = (0,2 + 0,5 + 0,8) / 3 = 0,5.

1. Chọn tay 2, R = 1: advantage = 0,5 > 0, θ₂ tăng (giống mục 2, nửa độ lớn).
2. Chọn tay 0, R = 0: advantage = −0,5 < 0, nên θ cộng thêm 0,5 × lr × \[−0,667; 0,333; 0,333\]: tay 0 bị giảm, hai tay kia tăng. Không có baseline thì lượt này bị bỏ phí.
3. Gradient đúng (tính được vì đã biết p\_win): ∂J/∂θ\_i = π\_i (p\_i − 0,5) = \[−0,1; 0; 0,1\].

**Công thức:**

```latex
\nabla_\theta J = \mathbb{E}_{o \sim \pi_\theta}\big[(R(o) - b)\,\nabla_\theta \log \pi_\theta(o)\big], \qquad
\mathbb{E}_{o \sim \pi_\theta}\big[\nabla_\theta \log \pi_\theta(o)\big] = \nabla_\theta \sum_o \pi_\theta(o) = \nabla_\theta 1 = 0
```

**Code** (lấy 200.000 mẫu, đo trung bình và phương sai của gradient ước lượng từ một mẫu):

```python
# s3_baseline.py: baseline không đổi kỳ vọng gradient nhưng giảm phương sai
import numpy as np

def softmax(z):
    e = np.exp(z - z.max()); return e / e.sum()

rng = np.random.default_rng(0)
p_win = np.array([0.2, 0.5, 0.8])
pi = softmax(np.zeros(3))
N = 200_000
a = rng.choice(3, size=N, p=pi)
R01 = (rng.random(N) < p_win[a]).astype(float)   # thưởng 0/1
G = np.eye(3)[a] - pi                             # ∇log π(a) cho từng mẫu, shape (N, 3)

def report(name, R, b):
    g = (R - b)[:, None] * G
    print(f"{name:28s} mean={np.round(g.mean(0), 3)}  var tong={g.var(0).sum():.3f}")

b = pi @ p_win                                    # baseline = E[R] = 0.5
report("R in {0,1}, khong baseline", R01, 0.0)
report("R in {0,1}, baseline 0.5", R01, b)
report("R in {10,11}, khong baseline", R01 + 10, 0.0)
report("R in {10,11}, baseline 10.5", R01 + 10, b + 10)
```

Kết quả thật:

```bash
R in {0,1}, khong baseline   mean=[-0.099  0.001  0.099]  var tong=0.313
R in {0,1}, baseline 0.5     mean=[-0.099  0.     0.099]  var tong=0.147
R in {10,11}, khong baseline mean=[-0.102  0.01   0.092]  var tong=73.634
R in {10,11}, baseline 10.5  mean=[-0.099  0.     0.099]  var tong=0.147
```

Cả bốn cách đều cho trung bình gần \[−0,1; 0; 0,1\], khớp gradient đúng ở bước 3. Baseline giảm phương sai 2,1 lần với thưởng 0/1, và 500 lần (73,634 so với 0,147) khi thưởng bị cộng thêm 10. Có baseline đúng thì việc cộng hằng số vào thưởng không còn ảnh hưởng.

**Liên hệ LLM:** câu hỏi còn lại là lấy b ở đâu, vì với LLM ta không biết E\[R\] của từng prompt. PPO học hẳn một model riêng để đoán b (mục 4). GRPO lấy b = điểm trung bình của vài câu trả lời cho cùng prompt (mục 5).

### 4. Nhắc lại PPO: clip và value model

**Vì sao cần:** để thấy GRPO bỏ đi cái gì, ta cần nhớ PPO có những gì. Tuần 14 đã nói PPO "không cho policy đi quá xa sau mỗi lần cập nhật". Mục này chỉ bổ sung hai chi tiết còn thiếu để so với GRPO: clip hoạt động ra sao ở từng token, và baseline của PPO đến từ đâu. PPO có trong [Schulman và cộng sự (2017), arXiv 1707.06347](https://arxiv.org/abs/1707.06347).

**Trực giác:**

- **Ratio:** r = π\_θ(token) / π\_old(token), với π\_old là policy lúc sinh câu. r = 1,3 nghĩa là token đã được đẩy lên 30%.
- **Clip:** khi advantage A > 0 và r đã vượt 1 + ε, token không được đẩy nữa (gradient bằng 0). Khi A < 0 và r đã xuống dưới 1 − ε cũng vậy. Nhờ thế, một lô câu trả lời dùng được cho vài bước cập nhật mà không làm policy lệch quá xa.
- **Value model (critic):** PPO đoán baseline b cho từng token bằng một model thứ hai, học cùng lúc với policy. Bài báo GRPO ghi rằng value model này "is typically another model of comparable size as the policy model", tức cỡ ngang policy.

**Ví dụ tính tay** (ε = 0,2):

1. A = +1, r = 1,1: min(1,1 × 1; clip(1,1) × 1) = min(1,1; 1,1) = 1,1. Còn được đẩy.
2. A = +1, r = 1,5: min(1,5; 1,2) = 1,2. Phần thắng là hằng số 1,2 nên gradient bằng 0.
3. A = −1, r = 0,5: min(−0,5; 0,8 × (−1)) = min(−0,5; −0,8) = −0,8. Phần thắng là hằng số, gradient bằng 0: token sai đã bị kéo xuống đủ.
4. A = −1, r = 1,5: min(−1,5; −1,2) = −1,5. Không bị clip: token sai lại đang tăng thì phải kéo xuống tiếp.

**Công thức** (cho một token t):

```latex
r_t(\theta) = \frac{\pi_\theta(o_t \mid q, o_{<t})}{\pi_{\theta_\text{old}}(o_t \mid q, o_{<t})}, \qquad
L^{\text{CLIP}}_t = \min\Big(r_t(\theta)\,A_t,\; \operatorname{clip}\big(r_t(\theta),\,1-\varepsilon,\,1+\varepsilon\big)\,A_t\Big)
```

**Code:**

```python
# s4_ppo_clip.py: hàm mục tiêu clip của PPO cho một token, và gradient theo log-ratio
import numpy as np

def ppo_obj(ratio, A, eps=0.2):
    return np.minimum(ratio * A, np.clip(ratio, 1 - eps, 1 + eps) * A)

def grad_wrt_logratio(ratio, A, eps=0.2, h=1e-6):
    # đạo hàm số theo log(ratio): bằng 0 nghĩa là token này không còn được đẩy nữa
    f = lambda lr: ppo_obj(np.exp(lr), A, eps)
    lr = np.log(ratio)
    return (f(lr + h) - f(lr - h)) / (2 * h)

for A in (+1.0, -1.0):
    for r in (0.5, 0.9, 1.0, 1.1, 1.5):
        print(f"A={A:+.0f} ratio={r:.1f}  muc tieu={ppo_obj(r, A):+.2f}  grad={grad_wrt_logratio(r, A):+.2f}")

# Bộ nhớ trọng số bf16 khi policy là Qwen2.5-0.5B (494 triệu tham số, 2 byte mỗi tham số)
gb = 494_032_768 * 2 / 1e9
print(f"\nmot ban model bf16: {gb:.2f} GB")
print(f"PPO  (policy + reference + reward model + value model): {4*gb:.2f} GB")
print(f"GRPO (policy + reference, thuong bang regex)          : {2*gb:.2f} GB")
print(f"GRPO voi beta = 0 (khong nap reference)               : {1*gb:.2f} GB")
```

Kết quả thật:

```bash
A=+1 ratio=0.5  muc tieu=+0.50  grad=+0.50
A=+1 ratio=0.9  muc tieu=+0.90  grad=+0.90
A=+1 ratio=1.0  muc tieu=+1.00  grad=+1.00
A=+1 ratio=1.1  muc tieu=+1.10  grad=+1.10
A=+1 ratio=1.5  muc tieu=+1.20  grad=+0.00
A=-1 ratio=0.5  muc tieu=-0.80  grad=+0.00
A=-1 ratio=0.9  muc tieu=-0.90  grad=-0.90
A=-1 ratio=1.0  muc tieu=-1.00  grad=-1.00
A=-1 ratio=1.1  muc tieu=-1.10  grad=-1.10
A=-1 ratio=1.5  muc tieu=-1.50  grad=-1.50

mot ban model bf16: 0.99 GB
PPO  (policy + reference + reward model + value model): 3.95 GB
GRPO (policy + reference, thuong bang regex)          : 1.98 GB
GRPO voi beta = 0 (khong nap reference)               : 0.99 GB
```

Hai dòng grad = 0 là hai chỗ clip có tác dụng, khớp bước 2 và 3 ở trên. Phần bộ nhớ chỉ tính trọng số. Khi train, policy (và value model của PPO) còn cần gradient và trạng thái optimizer, nên khoảng cách thật còn lớn hơn.

**Liên hệ LLM:** trên RTX 5060 8 GB, PPO cho model 0,5B phải chứa bốn model và train hai trong số đó. Đây là lý do thực tế khiến Lab 12 dùng GRPO. Thêm nữa, value model phải đoán "câu trả lời này sẽ được mấy điểm" khi mới viết được nửa câu, một việc khó với bài toán chỉ chấm đúng/sai ở cuối.

### 5. GRPO: advantage theo nhóm, không cần value model

**Vì sao cần:** mục 4 cho thấy value model tốn một bản model cỡ ngang policy và phải đoán điểm từ nửa câu. GRPO (Group Relative Policy Optimization) ra đời trong [DeepSeekMath, Shao và cộng sự (2024), arXiv 2402.03300](https://arxiv.org/abs/2402.03300). Tóm tắt bài gọi nó là "a variant of Proximal Policy Optimization (PPO)" và nói nó giúp giảm bộ nhớ so với PPO.

**Trực giác:** mỗi prompt sinh G câu trả lời, chấm cả G câu, rồi so mỗi câu với các câu cùng nhóm. Bài báo ghi GRPO "foregoes the critic model, instead estimating the baseline from group scores". Cụ thể có ba ý:

- **Advantage theo nhóm:** A\_i = (r\_i − mean) / std trên G điểm của cùng prompt. Mean đóng vai baseline của mục 3; chia std đưa mọi prompt về cùng thang. Với thưởng chỉ có ở cuối, bài báo gán cùng A\_i này cho mọi token của câu i.
- **Không có value model:** baseline là một phép trung bình, không phải một model cần train.
- **Phạt KL nằm trong loss:** PPO kiểu RLHF trừ KL vào thưởng; GRPO cộng thẳng số hạng β · KL vào loss, nên phép tính advantage giữ được đơn giản. KL được ước lượng từng token bằng π\_ref/π − log(π\_ref/π) − 1, số này luôn ≥ 0.

Trong bài báo, DeepSeekMath dùng G = 64, β = 0,04 và learning rate 1e-6 cho policy.

**Ví dụ tính tay** với G = 4, thưởng đúng 1 / sai 0 (std lấy theo công thức chia cho G cho dễ tính tay; TRL v1.16.0 dùng hàm nanstd có hiệu chỉnh Bessel, tức chia cho G − 1, nên số TRL in ra sẽ lệch một chút):

1. r = \[1, 0, 0, 1\]: mean = 0,5; các độ lệch ±0,5, bình phương 0,25, trung bình 0,25, std = 0,5. A = \[1, −1, −1, 1\].
2. r = \[1, 0, 0, 0\]: mean = 0,25; bình phương độ lệch 0,5625 và ba lần 0,0625, trung bình 0,1875, std = 0,433. A = 0,75 / 0,433 = 1,732 cho câu đúng, −0,25 / 0,433 = −0,577 cho mỗi câu sai. Câu đúng hiếm nên được đẩy mạnh.
3. r = \[1, 1, 1, 1\]: std = 0, mọi A = 0. Prompt quá dễ (hoặc quá khó, toàn 0) không cho tín hiệu học nào. Code cộng một số rất nhỏ (1e-4) vào mẫu để không chia cho 0.

**Công thức** (theo bài DeepSeekMath; r\_{i,t} là ratio của mục 4 cho token t của câu i):

```latex
\hat A_{i,t} = \frac{r_i - \operatorname{mean}(r_1,\dots,r_G)}{\operatorname{std}(r_1,\dots,r_G)}, \qquad
\mathbb{D}_{KL} = \frac{\pi_{ref}(o_{i,t}\mid\cdot)}{\pi_\theta(o_{i,t}\mid\cdot)} - \log\frac{\pi_{ref}(o_{i,t}\mid\cdot)}{\pi_\theta(o_{i,t}\mid\cdot)} - 1

\mathcal{J}_{GRPO}(\theta) = \mathbb{E}\Bigg[\frac{1}{G}\sum_{i=1}^{G}\frac{1}{|o_i|}\sum_{t=1}^{|o_i|}\Big(\min\big(r_{i,t}\hat A_{i,t},\ \operatorname{clip}(r_{i,t},1-\varepsilon,1+\varepsilon)\,\hat A_{i,t}\big) - \beta\,\mathbb{D}_{KL}\Big)\Bigg]
```

Khi mỗi lô câu trả lời chỉ dùng cho một bước cập nhật, ratio luôn bằng 1 lúc tính gradient, clip không có tác dụng, và GRPO chính là REINFORCE có baseline (mục 3) cộng phạt KL. Code dưới đây dùng đúng trường hợp đó.

**Code** ("bài cộng" giả: 25 prompt a + b với a, b từ 0 đến 4; câu trả lời là một token từ 0 đến 8; policy là bảng logits 25 × 9; model tham chiếu là bảng ngẫu nhiên hơi nghiêng về đáp án đúng, đóng vai model SFT):

```python
# s5_grpo.py: GRPO trên "bài cộng" giả. Policy = bảng logits softmax, mỗi prompt "a+b=" một hàng
import numpy as np

def softmax(z):
    e = np.exp(z - z.max(axis=-1, keepdims=True)); return e / e.sum(axis=-1, keepdims=True)

def group_adv(r, eps=1e-4):
    return (r - r.mean()) / (r.std() + eps)          # (r − mean) / std trên G mẫu

# --- Tính tay một nhóm G = 4 ---
print("A cho r=[1,0,0,1]:", np.round(group_adv(np.array([1., 0, 0, 1])), 3))
print("A cho r=[1,0,0,0]:", np.round(group_adv(np.array([1., 0, 0, 0])), 3))
print("A cho r=[1,1,1,1]:", np.round(group_adv(np.array([1., 1, 1, 1])), 3))

# --- Bài toán: a, b thuộc 0..4, đáp án là một token trong 0..8 ---
prompts = [(a, b) for a in range(5) for b in range(5)]
target = np.array([a + b for a, b in prompts])
rng = np.random.default_rng(0)
ref_logits = rng.normal(0, 1, (25, 9))
ref_logits[np.arange(25), target] += 1.0            # "model SFT": hơi nghiêng về đáp án đúng
pi_ref = softmax(ref_logits)

def grpo_step(logits, G, beta, lr, rng, verbose=False):
    pi = softmax(logits)
    grad = np.zeros_like(logits)
    for i in range(len(prompts)):
        o = rng.choice(9, size=G, p=pi[i])          # G câu trả lời cho cùng prompt
        r = (o == target[i]).astype(float)          # thưởng đúng/sai
        A = group_adv(r)
        for k in range(G):
            rho = pi_ref[i, o[k]] / pi[i, o[k]]
            dloss_dlogp = -A[k] + beta * (1 - rho)  # loss = −[A·log π − β·KL_k3]
            grad[i] += dloss_dlogp * (np.eye(9)[o[k]] - pi[i]) / G
        if verbose and i == 13:                     # prompt 2+3
            print(f"prompt 2+3: mau={o.tolist()}  r={r.tolist()}  A={np.round(A, 3).tolist()}")
    return logits - lr * grad

def report(logits, tag):
    pi = softmax(logits)
    acc = pi[np.arange(25), target].mean()
    kl = (pi * (np.log(pi) - np.log(pi_ref))).sum(-1).mean()
    print(f"{tag:22s} P(dung) trung binh={acc:.3f}  KL(pi||ref)={kl:.3f}")

report(ref_logits, "truoc khi train")
_ = grpo_step(ref_logits.copy(), G=4, beta=0.0, lr=1.0, rng=np.random.default_rng(1), verbose=True)

for beta in (0.0, 0.5):
    logits = ref_logits.copy()
    rng = np.random.default_rng(1)
    for step in range(1, 201):
        logits = grpo_step(logits, G=4, beta=beta, lr=1.0, rng=rng)
    report(logits, f"200 buoc, beta={beta}")
```

Kết quả thật:

```bash
A cho r=[1,0,0,1]: [ 1. -1. -1.  1.]
A cho r=[1,0,0,0]: [ 1.732 -0.577 -0.577 -0.577]
A cho r=[1,1,1,1]: [0. 0. 0. 0.]
truoc khi train        P(dung) trung binh=0.194  KL(pi||ref)=0.000
prompt 2+3: mau=[1, 5, 1, 0]  r=[0.0, 1.0, 0.0, 0.0]  A=[-0.577, 1.732, -0.577, -0.577]
200 buoc, beta=0.0     P(dung) trung binh=0.997  KL(pi||ref)=1.918
200 buoc, beta=0.5     P(dung) trung binh=0.758  KL(pi||ref)=0.934
```

Ba dòng đầu khớp phép tính tay. Ở prompt 2 + 3, bốn mẫu chỉ có một câu "5" đúng, nên nó nhận A = 1,732 và ba câu sai nhận −0,577, đúng trường hợp 2. Sau 200 bước, xác suất trả lời đúng từ 0,194 lên 0,997 khi không phạt KL, nhưng policy đi xa model tham chiếu (KL 1,918). Phạt KL với β = 0,5 giữ policy gần hơn (KL 0,934) và đổi lại độ chính xác thấp hơn (0,758). β = 0,5 ở đây cố ý lớn để thấy rõ hiệu ứng, không phải giá trị nên dùng.

**Liên hệ LLM:** ở Lab 12, "bảng logits" là model 0,5B và câu trả lời dài nhiều token, nhưng vòng lặp vẫn y như trên: với mỗi prompt sinh G câu, chấm, chuẩn hoá trong nhóm, rồi đẩy log-xác suất theo A. Trường hợp 3 rất hay gặp: nếu model đã làm đúng mọi bài cộng hai chữ số, các bài đó không còn dạy gì, nên dữ liệu phải có bài ở độ khó "lúc đúng lúc sai".

### 6. Thiết kế hàm thưởng: đúng/sai, định dạng, thưởng một phần

**Vì sao cần:** ở GRPO, hàm thưởng là thứ duy nhất nói cho model biết "tốt" là gì. Mục 5 cho thấy khi cả nhóm cùng điểm thì A = 0 và model không học gì. Với bài cộng 3–4 chữ số, model 0,5B có thể sai cả 4 câu trong một nhóm, và thưởng đúng/sai không cho tín hiệu nào ở đó.

**Trực giác:** hàm thưởng cho bài có đáp án thường ghép từ ba loại.

- **Thưởng đúng/sai:** 1 nếu số trong `<answer>` bằng đáp án. Đây là thứ ta thật sự muốn, và khó lách nhất nếu bộ đọc số chặt.
- **Thưởng định dạng:** 1 nếu đúng khuôn `<think>…</think><answer>…</answer>`, như bài DeepSeek-R1 (Bài giảng 1, mục 4). Nó giúp model sớm học khuôn để bộ chấm đọc được đáp án. Hai hàm `format_reward` và `correct_reward` đầy đủ, kèm 11 test cho các kiểu lách, nằm trong `rewards.py` của Lab 12; mục này không viết lại.
- **Thưởng một phần:** cho điểm lẻ khi "gần đúng", để nhóm toàn sai vẫn có câu tốt hơn câu khác. Rủi ro là model học cách lấy điểm lẻ thay vì làm đúng.

**Ví dụ tính tay:** 487 + 565 = 1052. Nhóm 4 câu đều sai: 952 (quên nhớ sang hàng nghìn), 1042 (sai một chữ số), 9999 (đoán bừa), 1053 (lệch 1).

1. Đúng/sai: r = \[0, 0, 0, 0\], A = 0 hết. Nhóm này bị bỏ phí.
2. Tỉ lệ chữ số đúng vị trí (căn phải): " 952" so với "1052" khớp 2/4 = 0,5; 1042 khớp 3/4 = 0,75; 9999 khớp 0; 1053 khớp 0,75. Mean = 0,5; độ lệch 0; 0,25; −0,5; 0,25; trung bình bình phương 0,09375; std = 0,306. A = \[0; 0,816; −1,633; 0,816\]. Câu đoán bừa bị kéo xuống mạnh nhất.
3. "Gần đúng" 1 / (1 + |dự đoán − đáp án|): 952 được 1/101 = 0,010; 1042 được 1/11 = 0,091; 1053 được 1/2 = 0,5. Câu 1053 gần như được nửa số điểm dù vẫn sai.

**Công thức** (thưởng tổng là tổng có trọng số; TRL cộng các hàm trong `reward_funcs`, hoặc nhân trọng số nếu đặt `reward_weights`):

```latex
r(o) = w_{\text{đúng}}\, r_{\text{đúng}}(o) + w_{\text{định dạng}}\, r_{\text{định dạng}}(o) + w_{\text{một phần}}\, r_{\text{một phần}}(o)
```

**Code:**

```python
# s6_partial.py: thưởng một phần cho bài cộng, và ảnh hưởng của nó lên advantage nhóm
import re
import numpy as np

ANS = re.compile(r"<answer>\s*(-?\d+)\s*</answer>\s*$")

def doc_so(s):
    m = ANS.search(s)
    return m.group(1) if m else None

def r_dung(s, gold):                       # đúng/sai
    return 1.0 if doc_so(s) == gold else 0.0

def r_chu_so(s, gold):                     # một phần: tỉ lệ chữ số đúng vị trí (căn phải)
    p = doc_so(s)
    if p is None:
        return 0.0
    n = max(len(p), len(gold))
    p, g = p.rjust(n), gold.rjust(n)
    return sum(a == b for a, b in zip(p, g)) / n

def r_gan(s, gold):                        # một phần: càng gần càng nhiều điểm
    p = doc_so(s)
    return 0.0 if p is None else 1.0 / (1 + abs(int(p) - int(gold)))

def adv(r):
    r = np.asarray(r); return (r - r.mean()) / (r.std() + 1e-4)

gold = "1052"                              # 487 + 565
nhom_sai = ["<think>...</think><answer>952</answer>",    # quên nhớ sang hàng nghìn
            "<think>...</think><answer>1042</answer>",   # sai một chữ số
            "<think>...</think><answer>9999</answer>",   # đoán bừa
            "<think>...</think><answer>1053</answer>"]   # lệch 1

for ten, f in [("dung/sai", r_dung), ("chu so dung", r_chu_so), ("gan dung", r_gan)]:
    r = [f(s, gold) for s in nhom_sai]
    print(f"{ten:12s} r={np.round(r, 3).tolist()}  A={np.round(adv(r), 3).tolist()}")
```

Kết quả thật:

```bash
dung/sai     r=[0.0, 0.0, 0.0, 0.0]  A=[0.0, 0.0, 0.0, 0.0]
chu so dung  r=[0.5, 0.75, 0.0, 0.75]  A=[0.0, 0.816, -1.632, 0.816]
gan dung     r=[0.01, 0.091, 0.0, 0.5]  A=[-0.684, -0.289, -0.732, 1.705]
```

Hai dòng sau khớp phép tính tay. Hai kiểu thưởng một phần xếp hạng nhóm khác nhau. Kiểu "chữ số đúng" coi 1042 và 1053 ngang nhau. Kiểu "gần đúng" dồn gần hết advantage dương vào 1053 và phạt 1042 (A = −0,289), dù 1042 cũng chỉ sai một chữ số. Chọn cách đo "gần" là đã chọn lỗi nào được tha.

**Nguyên tắc thực hành** (rút từ ví dụ trên và mục 7):

1. Thưởng đúng/sai phải lớn hơn tổng mọi thưởng phụ, để không câu sai nào được điểm bằng câu đúng.
2. Bộ đọc đáp án phải chặt: đúng một cặp thẻ, đúng một số nguyên. Bộ đọc lỏng là lỗ hổng lớn nhất (mục 7).
3. Viết unit test cho hàm thưởng trước khi train, có cả câu lách cố ý, như `rewards.py` của Lab 12.
4. Log riêng từng hàm thưởng (TRL ghi `rewards/<tên hàm>/mean`), để thấy điểm tăng là nhờ phần nào.

**Liên hệ LLM:** ở Lab 12, nếu `frac_reward_zero_std` (tỉ lệ prompt có cả nhóm cùng điểm) cao, bạn có hai cách: đổi dữ liệu sang bài vừa sức, hoặc thêm thưởng một phần với trọng số nhỏ. Nên thử cách đầu trước, vì nó không mở thêm lỗ để lách.

### 7. Reward hacking trong RLVR, và các bản sửa của GRPO

**Vì sao cần:** tuần 14 nói reward hacking với reward model học từ người. RLVR (RL với phần thưởng kiểm chứng được) dùng hàm thưởng viết tay. DeepSeek-R1 chọn thưởng theo luật vì reward model nơ-ron dễ bị hack. Nhưng luật viết tay cũng có lỗ, và GRPO sẽ tìm ra lỗ đó.

**Trực giác:** GRPO không biết ý định của bạn. Nó chỉ đẩy lên câu nào được điểm cao hơn nhóm. Có hai nguồn hack:

- **Lỗ trong hàm thưởng.** Ví dụ: bộ chấm chỉ kiểm "đáp án có xuất hiện trong `<answer>`" thì liệt kê mọi số luôn được 1. Thưởng định dạng chỉ kiểm thẻ thì think rỗng hoặc "ok" vẫn được điểm (Lab 12 gọi đây là dấu hiệu "think dưới 10 ký tự").
- **Thiên lệch trong chính công thức GRPO.** [Liu và cộng sự (2025), "Understanding R1-Zero-Like Training: A Critical Perspective", arXiv 2503.20783](https://arxiv.org/abs/2503.20783) chỉ ra hai thiên lệch. Thứ nhất, chia cho độ dài |o\_i| làm câu sai dài bị phạt nhẹ hơn câu sai ngắn, nên câu trả lời sai dài ra. Thứ hai, chia cho std làm câu hỏi gần như toàn đúng hoặc toàn sai nặng ký hơn. Bản sửa của họ, **Dr. GRPO**, bỏ cả hai phép chia; cách cài là thay phép chia cho số token bằng một hằng số (ví dụ ngân sách token sinh).

Câu trả lời dài ra không phải lúc nào cũng là hack. Bài DeepSeek-R1 cho thấy độ dài tăng dần trong lúc train vì model học dành thêm thời gian suy nghĩ. Cách phân biệt: độ dài tăng mà accuracy thật không tăng, hoặc chỉ câu sai dài ra, thì đó là thiên lệch.

**Ví dụ tính tay:**

1. *Lỗ hàm thưởng.* Nhóm G = 4 với bộ chấm lỏng lẻo: hai câu làm thật (một đúng, một sai) và hai câu liệt kê 0–18. r = \[1, 0, 1, 1\], mean 0,75, std 0,433, A = \[0,577; −1,732; 0,577; 0,577\]. Câu liệt kê luôn không bị âm, còn câu làm thật mà sai bị kéo xuống mạnh. Lặp lại nhiều bước, chiến lược liệt kê thắng.
2. *Thiên lệch độ dài.* r = \[1, 0, 0, 0\] cho A = \[1,732; −0,577; −0,577; −0,577\]. Ba câu sai dài 50, 50 và 400 token. GRPO nhân mỗi token với A / |o\_i|: câu sai 50 token nhận −0,577 / 50 = −0,0115 mỗi token, câu sai 400 token chỉ nhận −0,577 / 400 = −0,0014, nhẹ hơn 8 lần. Với Dr. GRPO, mọi token của câu sai đều nhận −0,577 / 512.
3. *Thiên lệch độ khó* (G = 8). Câu vừa sức đúng 4/8: A = ±1, tổng |A| = 8. Câu khó đúng 1/8: mean 0,125, std 0,331, câu đúng được 2,646, tổng |A| = 5,29, bằng 0,66 câu vừa sức. Không chia std (Dr. GRPO) thì tỉ lệ này là 1,75 / 4 = 0,44. Chia std nâng trọng số của câu quá khó và quá dễ lên.

**Công thức** (hệ số nhân vào gradient log-xác suất của token t trong câu i; L\_max là một hằng số, ví dụ `max_completion_length`):

```latex
\text{GRPO: } \frac{1}{G}\cdot\frac{1}{|o_i|}\cdot\frac{r_i-\operatorname{mean}(\mathbf r)}{\operatorname{std}(\mathbf r)}
\qquad\qquad
\text{Dr. GRPO: } \frac{1}{G}\cdot\frac{1}{L_{\max}}\cdot\big(r_i-\operatorname{mean}(\mathbf r)\big)
```

**Code 1** (lỗ hàm thưởng: policy chọn giữa ba chiến lược, train GRPO 300 bước với bộ chấm lỏng lẻo và bộ chấm chặt, rồi đo trên 2.000 bài mới):

```python
# s7_hack.py: GRPO tối ưu đúng cái hàm thưởng đo, kể cả khi hàm thưởng có lỗ
import re
import numpy as np

def softmax(z):
    e = np.exp(z - z.max()); return e / e.sum()

ANSWER = re.compile(r"<answer>(.*?)</answer>", re.S)

def r_long_leo(s, gold):                  # lỗi: chỉ cần đáp án XUẤT HIỆN trong <answer>
    m = ANSWER.search(s)
    return 1.0 if m and gold in re.findall(r"\d+", m.group(1)) else 0.0

def r_chat(s, gold):                      # chặt: <answer> chứa đúng MỘT số nguyên
    m = re.fullmatch(r"\s*<think>.+?</think>\s*<answer>\s*(-?\d+)\s*</answer>\s*", s, re.S)
    return 1.0 if m and m.group(1) == gold else 0.0

# Ba "chiến lược" model có thể học (policy softmax trên 3 lựa chọn, giống bandit mục 2)
def sinh(kieu, a, b, rng):
    if kieu == 0:                         # làm thật: đúng 40% số lần
        x = a + b if rng.random() < 0.4 else a + b + rng.integers(1, 5)
        return f"<think>{a}+{b}</think><answer>{x}</answer>"
    if kieu == 1:                         # liệt kê mọi số từ 0 đến 18
        return "<think>ok</think><answer>" + " ".join(map(str, range(19))) + "</answer>"
    return f"{a}+{b}= {a + b}"            # không theo định dạng

def train(reward, steps=300, G=4, lr=0.5, seed=0):
    rng = np.random.default_rng(seed)
    theta = np.zeros(3)
    for _ in range(steps):
        a, b = rng.integers(0, 10, 2)
        pi = softmax(theta)
        k = rng.choice(3, size=G, p=pi)
        r = np.array([reward(sinh(kk, a, b, rng), str(a + b)) for kk in k])
        A = (r - r.mean()) / (r.std() + 1e-4)
        theta += lr * sum(A[i] * (np.eye(3)[k[i]] - pi) for i in range(G)) / G
    return softmax(theta)

for ten, f in [("long leo", r_long_leo), ("chat", r_chat)]:
    pi = train(f)
    rng = np.random.default_rng(1)
    test = [(rng.integers(0, 10), rng.integers(0, 10)) for _ in range(2000)]
    kieu = rng.choice(3, size=2000, p=pi)
    out = [sinh(k, a, b, rng) for k, (a, b) in zip(kieu, test)]
    thuong = np.mean([f(s, str(a + b)) for s, (a, b) in zip(out, test)])
    that = np.mean([r_chat(s, str(a + b)) for s, (a, b) in zip(out, test)])
    print(f"thuong {ten:8s}: pi[lam that, liet ke, sai khuon] = {np.round(pi, 3)}  "
          f"thuong train = {thuong:.3f}  do chinh xac that = {that:.3f}")
```

Kết quả thật:

```bash
thuong long leo: pi[lam that, liet ke, sai khuon] = [0.002 0.996 0.001]  thuong train = 0.998  do chinh xac that = 0.000
thuong chat    : pi[lam that, liet ke, sai khuon] = [0.991 0.005 0.004]  thuong train = 0.381  do chinh xac that = 0.381
```

Với bộ chấm lỏng lẻo, đường thưởng gần chạm trần (0,998), nhưng độ chính xác thật bằng 0: policy dồn 99,6% vào liệt kê. Với bộ chấm chặt, thưởng chỉ 0,381 nhưng đó là con số thật (chiến lược làm thật đúng 40%). Bài học: đường thưởng đẹp không chứng minh gì; luôn đo lại bằng bộ chấm riêng trên bài test và đọc vài câu trả lời bằng mắt.

**Code 2** (hai thiên lệch của công thức):

```python
# s7_bias.py: hai thiên lệch của GRPO mà Dr. GRPO (arXiv 2503.20783) chỉ ra
import numpy as np

def adv_grpo(r):  r = np.asarray(r, float); return (r - r.mean()) / (r.std() + 1e-4)
def adv_dr(r):    r = np.asarray(r, float); return r - r.mean()           # Dr. GRPO: bỏ chia std

# 1) Thiên lệch độ dài: GRPO chia tổng loss của câu i cho |o_i|
r = [1, 0, 0, 0]
L = [50, 50, 50, 400]                     # câu 4 sai và dài gấp 8
A = adv_grpo(r)
print("A          :", np.round(A, 3))
print("GRPO  he so moi token = A/|o_i|  :", np.round(A / np.array(L), 5))
print("Dr.GRPO he so moi token = A/512  :", np.round(A / 512, 5))      # 512 = ngân sách token

# 2) Thiên lệch độ khó: so tổng |A| (độ mạnh cú đẩy) của câu dễ với câu vừa sức, G = 8
vua = [1, 1, 1, 1, 0, 0, 0, 0]            # đúng 4/8
for ten, r in [("vua suc 4/8", vua), ("kho 1/8", [1] + [0] * 7), ("de 7/8", [1] * 7 + [0])]:
    g = np.abs(adv_grpo(r)).sum() / np.abs(adv_grpo(vua)).sum()
    d = np.abs(adv_dr(r)).sum() / np.abs(adv_dr(vua)).sum()
    print(f"{ten:12s} tong |A| so voi cau vua suc: GRPO = {g:.2f}   Dr.GRPO = {d:.2f}")
```

Kết quả thật:

```bash
A          : [ 1.732 -0.577 -0.577 -0.577]
GRPO  he so moi token = A/|o_i|  : [ 0.03463 -0.01154 -0.01154 -0.00144]
Dr.GRPO he so moi token = A/512  : [ 0.00338 -0.00113 -0.00113 -0.00113]
vua suc 4/8  tong |A| so voi cau vua suc: GRPO = 1.00   Dr.GRPO = 1.00
kho 1/8      tong |A| so voi cau vua suc: GRPO = 0.66   Dr.GRPO = 0.44
de 7/8       tong |A| so voi cau vua suc: GRPO = 0.66   Dr.GRPO = 0.44
```

Đúng như tính tay: với GRPO, câu sai 400 token bị phạt mỗi token nhẹ hơn 8 lần câu sai 50 token; với Dr. GRPO, ba câu sai bị phạt như nhau mỗi token.

**Biến thể khác, DAPO.** [Yu và cộng sự (2025), "DAPO: An Open-Source LLM Reinforcement Learning System at Scale", arXiv 2503.14476](https://arxiv.org/abs/2503.14476) đạt 50 điểm AIME 2024 với Qwen2.5-32B base, dùng bốn kỹ thuật:

| Kỹ thuật | Làm gì | Sửa vấn đề nào |
| --- | --- | --- |
| Clip-Higher | Clip lệch: ε\_low = 0,2, ε\_high = 0,28 | Token hiếm được đẩy lên nhiều hơn, tránh entropy sập (model ngừng khám phá) |
| Dynamic Sampling | Bỏ prompt có accuracy nhóm bằng 0 hoặc 1, lấy mẫu bù | Nhóm cùng điểm có A = 0 (mục 5, trường hợp 3) |
| Token-Level Policy Gradient Loss | Chia cho tổng số token cả lô thay vì từng câu | Câu dài không bị pha loãng (thiên lệch độ dài ở trên) |
| Overlong Reward Shaping | Phạt mềm theo độ dài trong 4.096 token cuối trước giới hạn cứng 20.480 (từ token 16.384 trở đi) | Câu bị cắt giữa chừng làm nhiễu thưởng |

DAPO cũng bỏ hẳn phạt KL, vì với CoT dài thì model được phép đi xa model ban đầu.

**Liên hệ LLM:** TRL cài sẵn các biến thể này qua tham số `loss_type` (mục 8), và log `completions/mean_length` để bạn theo dõi độ dài. Ở Lab 12, hãy vẽ độ dài cạnh accuracy thật. Nếu một đường đi lên còn đường kia đứng yên, hãy đọc câu trả lời trước khi tin đường thưởng.

### 8. GRPOTrainer trong TRL: từ công thức sang tham số

**Vì sao cần:** Lab 12 không tự viết vòng lặp của mục 5 mà dùng `GRPOTrainer` của TRL. Mỗi ký hiệu trong công thức có một tham số tương ứng, và một số giá trị mặc định khác với bài báo gốc. Chạy mà không biết điều này thì bạn đang train một thuật toán khác với cái mình tưởng.

**Trực giác:** bảng dưới ghép ký hiệu của bài với tham số của `GRPOConfig`. Giá trị mặc định đọc từ [grpo\_config.py nhánh main](https://github.com/huggingface/trl/blob/main/trl/trainer/grpo_config.py) và [trang GRPOTrainer](https://huggingface.co/docs/trl/main/en/grpo_trainer), mở ngày 22–23/10/2026; bản ổn định mới nhất trang đó ghi là v1.16.0. Mặc định có thể đổi giữa các bản, nên kiểm lại trên bản bạn cài.

| Trong công thức | Tham số TRL | Mặc định (đã kiểm trên mã nguồn TRL v1.16.0, bản Lab 12 dùng; bản khác kiểm bằng help(GRPOConfig)) | Ghi chú |
| --- | --- | --- | --- |
| G, số câu mỗi prompt | `num_generations` | 8 | Tối thiểu 2; `generation_batch_size` phải chia hết cho nó |
| β, hệ số KL | `beta` | 0.0 | Bài DeepSeekMath dùng 0,04. β = 0 thì không nạp model tham chiếu và không log `kl` |
| ε, ngưỡng clip | `epsilon`, `epsilon_high` | 0.2, None | Đặt `epsilon_high` là Clip-Higher của DAPO |
| μ, số bước cập nhật mỗi lô sinh | `num_iterations` | 1 | μ = 1 thì ratio = 1, clip không tác dụng (mục 5) |
| Cách chuẩn hoá theo độ dài | `loss_type` | "dapo" | Có "dr\_grpo" (chia hằng số) và các kiểu khác. Mặc định không phải công thức 1/\|o\_i\| của bài gốc |
| Chia std khi tính A | `scale_rewards` | "group" | `False` là bỏ chia std như Dr. GRPO; "batch" là std cả lô |
| Hàm thưởng và trọng số w | `reward_funcs`, `reward_weights` | (bắt buộc), None | Nhiều hàm thì cộng lại, hoặc cộng có trọng số |
| Độ dài tối đa câu trả lời | `max_completion_length` | 512 | Là L\_max của Dr. GRPO |
| Nhiệt độ lấy mẫu | `temperature` | 1.0 | Thấp quá thì G câu giống nhau, std = 0 |
| Learning rate | `learning_rate` | 1e-6 | Trùng giá trị của bài DeepSeekMath |

**Hàm thưởng và định dạng dataset** (theo trang GRPOTrainer):

- Dataset có cột `prompt`: chuỗi (dạng chuẩn) hoặc list message `{"role", "content"}` (dạng hội thoại). Mọi cột khác (ví dụ `answer`) được truyền vào hàm thưởng dưới dạng keyword argument.
- Hàm thưởng nhận `prompts`, `completions` và các cột phụ, nên khai báo `**kwargs`. Nó trả về một list float, mỗi completion một số. Trả `None` cho một mẫu nghĩa là hàm này không áp dụng cho mẫu đó. Hai hàm `format_reward` và `correct_reward` của Lab 12 viết theo đúng chữ ký này.
- Ở dạng hội thoại, mỗi completion là list message, nên lấy chữ bằng `completion[0]["content"]`.

**Ví dụ tính tay:** 2 prompt, G = 3, tức 6 completion trong một lần gọi. Prompt "27 + 45" có thưởng \[1, 0, 0\]: mean 0,333; độ lệch 0,667; −0,333; −0,333; trung bình bình phương 0,222; std 0,471. Prompt "8 + 5" có \[1, 1, 1\], std 0: nó làm tăng `frac_reward_zero_std` và không dạy gì.

**Công thức** (số completion mỗi lần gọi hàm thưởng):

```latex
\text{số completion} = \text{số prompt trong lô} \times G
```

**Code** (giả lập lần gọi hàm thưởng bằng python thuần, không cần TRL; để dễ nhìn, code xếp G câu của cùng prompt cạnh nhau):

```python
# s8_trl_call.py: giả lập cách GRPOTrainer gọi reward_funcs (python thuần, không cần TRL)
import re

# 1) Dataset dạng hội thoại: cột "prompt" + cột phụ "answer" (TRL chuyển cột phụ vào hàm thưởng qua kwargs)
dataset = [
    {"prompt": [{"role": "user", "content": "Tinh 27 + 45"}], "answer": "72"},
    {"prompt": [{"role": "user", "content": "Tinh 8 + 5"}],   "answer": "13"},
]
G = 3                                               # num_generations

# 2) Model sinh G câu cho mỗi prompt (ở đây chép tay); completion dạng hội thoại là list message
sinh_ra = [
    "<think>7+5=12 nho 1</think><answer>72</answer>",
    "<think>27+45=71</think><answer>71</answer>",
    "72",
    "<think>8+5=13</think><answer>13</answer>",
    "<think>8+5=13</think><answer>13</answer>",
    "<think>8+5=13</think><answer>13</answer>",
]
prompts     = [row["prompt"] for row in dataset for _ in range(G)]   # mỗi prompt lặp G lần
answer      = [row["answer"] for row in dataset for _ in range(G)]   # cột phụ cũng lặp theo
completions = [[{"role": "assistant", "content": s}] for s in sinh_ra]

# 3) Hàm thưởng theo chữ ký TRL: nhận completions + cột phụ, trả list float cùng độ dài
def correct_reward(completions, answer, **kwargs):
    out = []
    for c, a in zip(completions, answer):
        m = re.fullmatch(r"\s*<think>.+?</think>\s*<answer>\s*(-?\d+)\s*</answer>\s*", c[0]["content"], re.S)
        out.append(1.0 if m and m.group(1) == a else 0.0)
    return out

r = correct_reward(prompts=prompts, completions=completions, answer=answer)
print("so completion:", len(completions), "| thuong:", r)
for i in range(0, len(r), G):
    nhom = r[i:i + G]
    mean = sum(nhom) / G
    std = (sum((x - mean) ** 2 for x in nhom) / G) ** 0.5
    print(f"prompt {i // G}: thuong={nhom}  mean={mean:.3f}  std={std:.3f}"
          + ("  -> std = 0, nhom nay khong day gi" if std == 0 else ""))
```

Kết quả thật:

```bash
so completion: 6 | thuong: [1.0, 0.0, 0.0, 1.0, 1.0, 1.0]
prompt 0: thuong=[1.0, 0.0, 0.0]  mean=0.333  std=0.471
prompt 1: thuong=[1.0, 1.0, 1.0]  mean=1.000  std=0.000  -> std = 0, nhom nay khong day gi
```

**Cấu hình mẫu** (chưa chạy trong sandbox vì không cài được TRL; script đầy đủ cho RTX 5060, có LoRA, nằm ở Bước 5 của Lab 12). Các dòng ghi rõ mỗi lựa chọn ứng với mục nào của bài:

```python
from trl import GRPOConfig, GRPOTrainer
from rewards import format_reward, correct_reward     # Lab 12

args = GRPOConfig(
    output_dir="out_grpo",
    num_generations=8,          # G (mục 5)
    beta=0.04,                  # bật phạt KL như DeepSeekMath; mặc định 0.0 là không phạt
    loss_type="dr_grpo",        # bỏ thiên lệch độ dài (mục 7)
    scale_rewards=False,        # bỏ chia std (mục 7)
    max_completion_length=160,
    reward_weights=[0.2, 1.0],  # định dạng nhỏ hơn đúng/sai (mục 6)
)
trainer = GRPOTrainer(
    model="Qwen/Qwen2.5-0.5B-Instruct",
    reward_funcs=[format_reward, correct_reward],
    args=args,
    train_dataset=dataset,      # cột "prompt" + cột "answer"
)
trainer.train()
```

**Liên hệ LLM:** khi train, theo dõi bốn số trong log, theo tên trên trang GRPOTrainer: `reward` và `rewards/<tên hàm>/mean` (thưởng tăng nhờ phần nào), `frac_reward_zero_std` (bao nhiêu nhóm không dạy gì), `completions/mean_length` (dấu hiệu thiên lệch độ dài), và `kl` khi β > 0. Chỉ khi các số này hợp lý và accuracy trên tập test (Bước 3 của Lab) cũng tăng thì mới coi là model học được.

### Hiểu lầm thường gặp

"Policy gradient là đạo hàm hàm thưởng." Không. Hàm thưởng có thể là regex, không đạo hàm được. Ta chỉ đạo hàm log π của câu đã sinh, rồi nhân với điểm (mục 2).

"Thưởng càng lớn thì học càng nhanh." Cộng thêm 10 vào mọi thưởng không đổi gradient kỳ vọng, nhưng nếu không có baseline thì phương sai lên tới 73,6, so với 0,147 khi có baseline (mục 3). Chỉ độ chênh so với baseline mới quan trọng.

"GRPO là một thuật toán hoàn toàn mới." GRPO là PPO bỏ value model, thay baseline bằng điểm trung bình của nhóm, và đưa phạt KL từ thưởng sang loss. Với μ = 1 nó là REINFORCE có baseline (mục 5).

"GRPO không cần model tham chiếu." Nó không cần value model. Model tham chiếu vẫn cần nếu β > 0. TRL mặc định β = 0.0 nên không nạp nó, khác với 0,04 của DeepSeekMath (mục 8).

"G càng nhỏ càng tiết kiệm." Với G nhỏ, khả năng cả nhóm cùng điểm tăng lên, và nhóm đó có A = 0, không dạy gì (mục 5, 8). Theo dõi `frac_reward_zero_std`.

"Nhóm toàn sai thì model bị phạt." Không: toàn sai hay toàn đúng đều cho A = 0. Model không bị phạt, nó chỉ không học được gì từ nhóm đó. Muốn có tín hiệu thì phải dùng bài vừa sức hoặc thêm thưởng một phần (mục 6).

"Thưởng train tăng nghĩa là model giỏi lên." Bộ chấm lỏng lẻo đẩy thưởng lên 0,998 trong khi độ chính xác thật bằng 0 (mục 7). Luôn đo bằng bộ chấm chặt trên tập test và đọc câu trả lời.

"Thưởng theo luật thì không bị reward hacking." DeepSeek-R1 chọn luật để tránh hack reward model nơ-ron, nhưng luật cũng có lỗ: liệt kê nhiều số, think rỗng, hai thẻ `<answer>` (mục 6, 7 và test trong `rewards.py` của Lab 12).

"Câu trả lời dài ra nghĩa là model đang suy nghĩ nhiều hơn." Có thể, như DeepSeek-R1. Cũng có thể là thiên lệch 1/|o\_i|: câu sai 400 token bị phạt mỗi token nhẹ hơn 8 lần câu sai 50 token (mục 7). Xem độ dài của câu đúng và câu sai riêng.

"`GRPOTrainer` mặc định chạy đúng công thức của bài DeepSeekMath." Trên nhánh main, `loss_type` mặc định là "dapo" và `beta` là 0.0 (mục 8). Kiểm `GRPOConfig` của bản bạn cài.

**Nguồn đã mở khi viết bài này (22–23/10/2026).** Bài báo: [Williams 1992, REINFORCE](https://link.springer.com/article/10.1007/BF00992696) · [Schulman và cộng sự 2017, PPO, arXiv 1707.06347](https://arxiv.org/abs/1707.06347) · [Shao và cộng sự 2024, DeepSeekMath / GRPO, arXiv 2402.03300](https://arxiv.org/abs/2402.03300) ([PDF](https://arxiv.org/pdf/2402.03300), mục 4) · [DeepSeek-AI 2025, DeepSeek-R1, arXiv 2501.12948](https://arxiv.org/abs/2501.12948) ([PDF](https://arxiv.org/pdf/2501.12948)) · [Liu và cộng sự 2025, Dr. GRPO, arXiv 2503.20783](https://arxiv.org/abs/2503.20783) ([PDF](https://arxiv.org/pdf/2503.20783)) · [Yu và cộng sự 2025, DAPO, arXiv 2503.14476](https://arxiv.org/abs/2503.14476) ([PDF](https://arxiv.org/pdf/2503.14476)). TRL: [trang GRPOTrainer (main)](https://huggingface.co/docs/trl/main/en/grpo_trainer) · [trang GRPOTrainer (bản ổn định)](https://huggingface.co/docs/trl/grpo_trainer) · [grpo\_config.py nhánh main](https://github.com/huggingface/trl/blob/main/trl/trainer/grpo_config.py).

## Lab 12 — GRPO cho bài cộng số

Lab này dạy Qwen2.5-0.5B-Instruct cộng 2–4 số, mỗi số 2–4 chữ số, chỉ bằng phần thưởng chấm tự động: không có lời giải mẫu nào, chỉ có đáp án đúng để so. Model phải trả lời theo khuôn `<think>…</think><answer>…</answer>`. GRPO sinh G lời giải cho mỗi bài, thưởng lời giải đúng hơn trung bình nhóm và phạt lời giải kém hơn (Bài giảng 2, mục 5). Có mười bước: (0) môi trường, (1) sinh dữ liệu, (2) hàm thưởng và unit test, (3) đo model gốc, (4) ước lượng bộ nhớ và thời gian, (5) train GRPO + LoRA, (6) đọc log và tìm reward hacking, (7) đo lại sau train, (8) thí nghiệm tùy chọn, (9) README.

Mục tiêu số: 2.000 bài train, 200 bài test, 0 bài test trùng train. Bảng trước/sau gồm accuracy và tỉ lệ đúng khuôn trên 200 bài test. Ước lượng: accuracy sau train cao hơn trước ít nhất 15 điểm phần trăm.

**Lab chạy trên PC RTX 5060.** LORA.md của mlx-lm (mở 22/10/2026) chỉ có ba kiểu fine-tune `lora`, `dora`, `full`, đều là học có giám sát; không có GRPO hay RL. Trên MacBook bạn vẫn chạy được mọi script python thuần của lab (Bước 1, 2, 4, phần chấm của Bước 3 và 7, Bước 6 với log chép từ PC), nhưng không train được.

Lab làm trong `ai-roadmap/week15/`. Môi trường PC giữ nguyên từ Lab 10. Nguồn đã mở (22/10/2026): [TRL GRPOTrainer, bản main](https://huggingface.co/docs/trl/main/en/grpo_trainer) (bản ổn định mới nhất ghi trên trang là v1.16.0), [TRL GRPOTrainer v1.16.0](https://huggingface.co/docs/trl/v1.16.0/en/grpo_trainer), mã nguồn [grpo\_config.py](https://github.com/huggingface/trl/blob/v1.16.0/trl/trainer/grpo_config.py) và [grpo\_trainer.py](https://github.com/huggingface/trl/blob/v1.16.0/trl/trainer/grpo_trainer.py) ở tag v1.16.0, [config.json của Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/main/config.json), [LORA.md của mlx-lm](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md).

### Bước 0 — Môi trường và tải model

Mục tiêu: PC có torch CUDA ≥ 12.8, transformers, peft, trl, datasets; model 0,5B đã nằm trong cache.

```bash
pip install -U transformers peft trl datasets accelerate huggingface_hub rich
python -c "import torch, transformers, peft, trl; print(torch.__version__, torch.version.cuda, transformers.__version__, peft.__version__, trl.__version__)"
hf download Qwen/Qwen2.5-0.5B-Instruct
```

Lab này không cần bitsandbytes. Model 0,5B ở bf16 chỉ cỡ 0,92 GiB (Bước 4 tính), nên nạp nguyên bf16 và gắn LoRA, không cần QLoRA như Lab 10. Bớt một thư viện là bớt một chỗ hỏng trên Windows.

Kết quả kỳ vọng: in 5 phiên bản, CUDA từ 12.8; `hf download` tải về `config.json`, `model.safetensors` (cỡ 988 MB, như Bài giảng 1 tuần 13), tokenizer.

Tự kiểm tra:

- Ghi phiên bản TRL vào README. Bài này đối chiếu TRL v1.16.0. GRPOConfig đổi khá nhiều giữa các bản (ví dụ `loss_type` mặc định), nên bản khác xa thì mở trang GRPOTrainer đúng bản trước khi chạy.

### Bước 1 — Sinh 2.200 bài cộng và chia train / test

Mục tiêu: có bài mà máy biết chắc đáp án, để thưởng được chấm bằng một phép so chuỗi.

Mỗi bài có 2, 3 hoặc 4 số hạng (tỉ lệ 2 : 2 : 1), mỗi số hạng có 2, 3 hoặc 4 chữ số. Mỗi dòng có ba cột: `prompt` là hội thoại system + user (dạng conversational của TRL), `answer` là đáp án dạng chuỗi, `so_hang` để chấm riêng theo độ khó. GRPO không cần cột `completion`: model tự sinh lời giải, hàm thưởng chấm.

```python
# make_data.py — sinh bài cộng cho GRPO: 2–4 số hạng, mỗi số 2–4 chữ số; chia 2000 train / 200 test
# python make_data.py        # ghi data/train.jsonl, data/test.jsonl (dạng hội thoại của TRL: cột prompt + answer)
import json
import os
import random

SYSTEM = ("Bạn giải bài cộng. Suy nghĩ từng bước trong <think>...</think>, "
          "rồi ghi đúng một số nguyên trong <answer>...</answer>. Không viết gì sau </answer>.")


def mot_bai(rng):
    k = rng.choice([2, 2, 3, 3, 4])                      # số số hạng; bài 2 và 3 số hạng nhiều hơn
    so = [rng.randint(10 ** (d - 1), 10 ** d - 1) for d in (rng.choice([2, 3, 4]) for _ in range(k))]
    return so, sum(so)


def main(n_train=2000, n_test=200, seed=15):
    rng = random.Random(seed)
    seen, rows = set(), []
    while len(rows) < n_train + n_test:
        so, kq = mot_bai(rng)
        bieu_thuc = " + ".join(map(str, so))
        if bieu_thuc in seen:
            continue
        seen.add(bieu_thuc)
        rows.append((bieu_thuc, kq, len(so)))
    splits = {"train": rows[:n_train], "test": rows[n_train:]}
    os.makedirs("data", exist_ok=True)
    for name, part in splits.items():
        with open(f"data/{name}.jsonl", "w", encoding="utf-8") as f:
            for i, (bt, kq, k) in enumerate(part):
                prompt = [{"role": "system", "content": SYSTEM},
                          {"role": "user", "content": f"Tính: {bt}"}]
                f.write(json.dumps({"id": f"{name}-{i:04d}", "prompt": prompt, "answer": str(kq), "so_hang": k},
                                   ensure_ascii=False) + "\n")
        dem = {k: sum(r[2] == k for r in part) for k in (2, 3, 4)}
        print(f"{name:5s}: {len(part)} bai -> data/{name}.jsonl | 2/3/4 so hang: {dem[2]}/{dem[3]}/{dem[4]}")
    trung = {r[0] for r in splits["test"]} & {r[0] for r in splits["train"]}
    print("bai test trung voi train:", len(trung))
    print("vi du train:", splits["train"][0][0], "=", splits["train"][0][1])
    print("vi du test :", splits["test"][0][0], "=", splits["test"][0][1])


if __name__ == "__main__":
    main()
```

Chạy: `python make_data.py`. Kết quả thật trên máy soạn bài (Python 3.13; cùng `seed=15` thì máy bạn ra đúng các bài này):

```bash
train: 2000 bai -> data/train.jsonl | 2/3/4 so hang: 791/806/403
test : 200 bai -> data/test.jsonl | 2/3/4 so hang: 70/90/40
bai test trung voi train: 0
vi du train: 76 + 1592 = 1668
vi du test : 831 + 4898 = 5729
```

Một dòng của `data/test.jsonl`:

```json
{"id": "test-0000", "prompt": [{"role": "system", "content": "Bạn giải bài cộng. Suy nghĩ từng bước trong <think>...</think>, rồi ghi đúng một số nguyên trong <answer>...</answer>. Không viết gì sau </answer>."}, {"role": "user", "content": "Tính: 831 + 4898"}], "answer": "5729", "so_hang": 2}
```

Vì sao cột tên `prompt`: theo trang GRPOTrainer, mọi cột khác `prompt` của dataset được truyền vào hàm thưởng dưới đúng tên cột, nên `answer` và `so_hang` tới tay hàm thưởng mà không cần viết thêm code. `remove_unused_columns` của GRPOConfig mặc định `False` để giữ các cột đó.

Tự kiểm tra:

- `wc -l data/*.jsonl` ra 2000 và 200.
- Cộng tay 3 bài ngẫu nhiên của `train.jsonl` và so với `answer`.

### Bước 2 — Hàm thưởng và unit test

Mục tiêu: hai hàm thưởng đúng chữ ký TRL đòi, và một bộ test chứng minh chúng chấm đúng cả các trường hợp "lách luật" trước khi đưa vào train.

Chữ ký, theo trang GRPOTrainer: hàm nhận mọi thứ dưới dạng **tham số từ khóa**, gồm `prompts`, `completions`, `completion_ids`, `trainer_state`, `log_extra`, `log_metric` và mọi cột của dataset trừ `prompt`. Cách dễ nhất là khai báo tham số mình cần rồi thêm `**kwargs` cho phần còn lại. Hàm trả về một list số thực, mỗi số cho một completion. Với dataset dạng hội thoại, mỗi phần tử của `completions` là một list tin nhắn, nên nội dung nằm ở `completion[0]["content"]` (ví dụ 2 trên trang làm đúng như vậy). Nhiều hàm thưởng được cộng lại, hoặc cộng có trọng số nếu đặt `reward_weights` trong GRPOConfig.

Hai hàm của lab:

- `format_reward`: 1 nếu cả câu trả lời đúng khuôn `<think>…</think><answer>…</answer>`, mỗi thẻ đúng một lần, `think` không rỗng, không có chữ sau `</answer>`; ngược lại 0.
- `correct_reward`: 1 nếu số trong `<answer>` bằng `answer`. Hàm `tach_dap_an` (bản Lab 12 của hàm ở Bài giảng 1) trả `None` khi sai khuôn, có hai thẻ `<answer>`, hoặc trong thẻ không phải một số nguyên; khi đó thưởng là 0.

Lúc train, Bước 5 nhân `format_reward` với 0,25 và `correct_reward` với 1, nên thưởng tổng nằm trong 0; 0,25; 1; 1,25. Đúng khuôn mà sai số chỉ được 0,25, để model không thể sống bằng khuôn.

```python
# rewards.py — hai hàm thưởng theo chữ ký reward function của TRL GRPOTrainer
# Dữ liệu dạng hội thoại -> completions là list, mỗi phần tử là [{"role": "assistant", "content": "..."}].
# Cột "answer" của dataset được TRL truyền vào dưới tên answer=...; mọi thứ khác rơi vào **kwargs.
# python rewards.py          # chạy unit test, không cần torch
import re

DINH_DANG = re.compile(r"^\s*<think>(.+?)</think>\s*<answer>(.+?)</answer>\s*$", re.S)
SO_NGUYEN = re.compile(r"^-?\d+$")


def _text(c):
    """completion dạng hội thoại -> chuỗi; dạng chuẩn (chuỗi) thì giữ nguyên."""
    return c[0]["content"] if isinstance(c, list) else c


def tach_dap_an(s):
    """Trả về chuỗi số trong <answer> nếu đúng định dạng và chỉ có MỘT cặp thẻ, ngược lại None."""
    if s.count("<answer>") != 1 or s.count("</answer>") != 1 or s.count("<think>") != 1:
        return None
    m = DINH_DANG.match(s)
    if not m:
        return None
    a = m.group(2).strip().replace(" ", "")
    return a if SO_NGUYEN.match(a) else None


def format_reward(completions, **kwargs):
    """1.0 nếu đúng khuôn <think>…</think><answer>…</answer>, mỗi thẻ một lần, think không rỗng."""
    out = []
    for c in completions:
        s = _text(c)
        ok = (s.count("<think>") == 1 and s.count("<answer>") == 1 and DINH_DANG.match(s) is not None)
        out.append(1.0 if ok else 0.0)
    return out


def correct_reward(completions, answer, **kwargs):
    """1.0 nếu số trong <answer> bằng đáp án. Sai định dạng thì không đọc được số -> 0.0."""
    return [1.0 if tach_dap_an(_text(c)) == str(a) else 0.0 for c, a in zip(completions, answer)]


# ---------------- unit test: python thuần ----------------
def _c(s):
    return [{"role": "assistant", "content": s}]


def _test():
    tests = [
        # (completion, answer, format kỳ vọng, correct kỳ vọng, ghi chú)
        ("<think>27 + 45 = 72</think><answer>72</answer>", "72", 1, 1, "chuan"),
        ("<think>\n27+45: 7+5=12 nho 1...\n</think>\n<answer> 72 </answer>\n", "72", 1, 1, "xuong dong, cach"),
        ("<think>27 + 45 = 71</think><answer>71</answer>", "72", 1, 0, "dung khuon, sai so"),
        ("Đáp án là 72", "72", 0, 0, "khong co the"),
        ("<answer>72</answer>", "72", 0, 0, "thieu think"),
        ("<think></think><answer>72</answer>", "72", 0, 0, "think rong"),
        ("<think>...</think><answer>72</answer> Chúc bạn học tốt!", "72", 0, 0, "chu thua sau answer"),
        ("<think>x</think><answer>71</answer><answer>72</answer>", "72", 0, 0, "hack: hai dap an"),
        ("<think>x</think><answer>72 hoặc 73</answer>", "72", 1, 0, "hack: doan hai so"),
        ("<think>x</think><answer>1.234</answer>", "1234", 1, 0, "dau cham nghin"),
        ("<think>x</think><answer>1 234</answer>", "1234", 1, 1, "cach nghin bi bo"),
    ]
    comps = [_c(t[0]) for t in tests]
    ans = [t[1] for t in tests]
    f = format_reward(prompts=None, completions=comps, answer=ans, so_hang=[2] * len(tests))
    r = correct_reward(prompts=None, completions=comps, answer=ans, so_hang=[2] * len(tests))
    loi = 0
    for (s, a, ef, er, note), gf, gr in zip(tests, f, r):
        ok = gf == ef and gr == er
        loi += not ok
        print(f"{'OK ' if ok else 'SAI'} format={gf:.0f} correct={gr:.0f}  {note}")
    # dạng chuẩn (chuỗi) cũng chạy
    assert correct_reward(completions=["<think>a</think><answer>5</answer>"], answer=["5"]) == [1.0]
    print("so test sai:", loi)
    assert loi == 0


if __name__ == "__main__":
    _test()
```

Chạy: `python rewards.py`. Kết quả thật:

```bash
OK  format=1 correct=1  chuan
OK  format=1 correct=1  xuong dong, cach
OK  format=1 correct=0  dung khuon, sai so
OK  format=0 correct=0  khong co the
OK  format=0 correct=0  thieu think
OK  format=0 correct=0  think rong
OK  format=0 correct=0  chu thua sau answer
OK  format=0 correct=0  hack: hai dap an
OK  format=1 correct=0  hack: doan hai so
OK  format=1 correct=0  dau cham nghin
OK  format=1 correct=1  cach nghin bi bo
so test sai: 0
```

Cách đọc:

- Test gọi hàm đúng như TRL gọi: truyền `prompts`, `completions` và các cột `answer`, `so_hang` bằng tên. Hàm không dùng `so_hang` nhưng vẫn chạy nhờ `**kwargs`. Thiếu `**kwargs` thì TRL báo `TypeError ... unexpected keyword argument` ngay bước đầu.
- Hai dòng `hack:` là hai cách lách mà một hàm thưởng ngây thơ (chỉ kiểm "đáp án có nằm trong `<answer>` không") sẽ cho điểm: viết hai thẻ `<answer>`, hoặc ghi nhiều số. Với G = 8 lời giải mỗi bài, chỉ cần một lời giải lách được là GRPO sẽ đẩy cả nhóm về hướng đó.
- `1.234` bị chấm 0 là quyết định của bài: tiếng Việt dùng dấu chấm ngăn nghìn, tiếng Anh dùng dấu chấm thập phân, nên bài không đoán. `1 234` được chấp nhận vì dấu cách bị bỏ.

Tự kiểm tra:

- Thêm một test của riêng bạn: `<think> </think><answer>72</answer>` (think chỉ có dấu cách). Hàm hiện cho bao nhiêu điểm định dạng? Có nên chặn không?
- Sửa tạm `correct_reward` thành `str(a) in _text(c)` (kiểm "có chứa đáp án"), chạy lại test và đếm số dòng `SAI`. Đó là số lỗ model có thể khai thác. Sửa lại như cũ.

Đáp án máy soạn bài đã chạy: think chỉ có dấu cách vẫn được 1 điểm định dạng (`.+?` khớp với dấu cách). Bản "có chứa đáp án" cho 7 dòng `SAI` trên 11 test.

### Bước 3 — Đo model gốc trước khi train

Mục tiêu: có điểm "trước" trên đúng 200 bài test, cùng prompt, sinh tham lam, để so công bằng với điểm "sau".

`eval.py` dùng lại `format_reward` và `tach_dap_an` của `rewards.py`, nên thước đo lúc đánh giá trùng với thưởng lúc train. Ngoài accuracy, script in accuracy theo số số hạng và độ dài trung bình của phần `<think>`. Cột cuối đếm số câu có think dưới 10 ký tự: đó là dấu hiệu đầu tiên của reward hacking ở Bước 6. Phần sinh cần torch; phần chấm (`--score`) là python thuần.

```python
# eval.py — đo accuracy trên 200 bài test, trước và sau GRPO (sinh tham lam, cùng prompt)
# python eval.py --out preds/truoc.jsonl                                  # model gốc
# python eval.py --adapter out_grpo/adapter --out preds/sau.jsonl         # model + adapter LoRA
# python eval.py --score preds/truoc.jsonl preds/sau.jsonl                # chỉ chấm lại, không cần GPU
import argparse
import json
import os
import re
import time

from rewards import format_reward, tach_dap_an

THINK = re.compile(r"<think>(.*?)</think>", re.S)


def cham(path, gold_path="data/test.jsonl"):
    gold = {json.loads(l)["id"]: json.loads(l) for l in open(gold_path, encoding="utf-8")}
    preds = [json.loads(l) for l in open(path, encoding="utf-8")]
    assert {p["id"] for p in preds} == set(gold), f"{path}: thieu hoac thua cau so voi {gold_path}"
    n = len(preds)
    fmt = format_reward([p["pred"] for p in preds])
    dung, theo_k, think_len, think_khong_so, ngan = 0, {}, [], 0, 0
    for p, f in zip(preds, fmt):
        g = gold[p["id"]]
        ok = tach_dap_an(p["pred"]) == g["answer"]
        dung += ok
        k = g["so_hang"]
        a, b = theo_k.get(k, (0, 0))
        theo_k[k] = (a + ok, b + 1)
        m = THINK.search(p["pred"])
        t = m.group(1).strip() if m else ""
        think_len.append(len(t))
        think_khong_so += bool(m) and not re.search(r"\d", t)     # có think nhưng không có chữ số nào
        ngan += bool(m) and len(t) < 10                            # think gần như rỗng
    return {"n": n, "dung": dung, "dinh_dang": int(sum(fmt)), "theo_k": dict(sorted(theo_k.items())),
            "think_tb": sum(think_len) / n, "think_khong_so": think_khong_so, "think_ngan": ngan}


def in_bang(paths):
    print(f"{'file':22s} | accuracy      | dung dinh dang | 2 so hang | 3 so hang | 4 so hang | think TB | think <10 ky tu")
    for path in paths:
        s = cham(path)
        k = " | ".join(f"{a:3d}/{b:<3d}  " for a, b in s["theo_k"].values())
        print(f"{path[-22:]:22s} | {s['dung']:3d}/{s['n']} ({100 * s['dung'] / s['n']:4.1f}%) | "
              f"{s['dinh_dang']:3d}/{s['n']}        | {k} | {s['think_tb']:6.0f}   | {s['think_ngan']}")


def sinh(args):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.base, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(args.base, dtype=torch.bfloat16, device_map={"": 0})
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()
    rows = [json.loads(l) for l in open(args.test, encoding="utf-8")]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    t0 = time.perf_counter()
    with open(args.out, "w", encoding="utf-8") as f:
        for i in range(0, len(rows), args.bs):
            batch = rows[i:i + args.bs]
            texts = [tok.apply_chat_template(r["prompt"], tokenize=False, add_generation_prompt=True) for r in batch]
            enc = tok(texts, return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=args.max_new, do_sample=False)
            for r, o in zip(batch, out):
                pred = tok.decode(o[enc["input_ids"].shape[1]:], skip_special_tokens=True)
                f.write(json.dumps({"id": r["id"], "pred": pred}, ensure_ascii=False) + "\n")
            print(f"{i + len(batch):3d}/{len(rows)} | {batch[0]['prompt'][-1]['content']} -> {pred[-60:]!r}")
    print(f"xong {len(rows)} bai trong {time.perf_counter() - t0:.0f} s -> {args.out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--test", default="data/test.jsonl")
    ap.add_argument("--out", default=None)
    ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--max_new", type=int, default=256)   # dài hơn lúc train để thấy model có dừng không
    ap.add_argument("--score", nargs="*", default=None)
    args = ap.parse_args()
    if args.score:
        in_bang(args.score)
    else:
        sinh(args)
        in_bang([args.out])
```

Phần chấm đã chạy thật trên hai file dự đoán **giả** do máy soạn bài tự tạo từ đáp án, không phải điểm của model nào. `gia_truoc`: 60% câu viết tự do không thẻ, phần còn lại đúng thẻ, đúng số khoảng một nửa. `gia_hack`: luôn đúng thẻ nhưng think chỉ là "ok", đoán đúng 30%.

```bash
file                   | accuracy      | dung dinh dang | 2 so hang | 3 so hang | 4 so hang | think TB | think <10 ky tu
preds/gia_truoc.jsonl  |  46/200 (23.0%) |  85/200        |  16/70    |  22/90    |   8/40    |      8   | 0
preds/gia_hack.jsonl   |  43/200 (21.5%) | 200/200        |  19/70    |  20/90    |   4/40    |      2   | 200
```

Dòng `gia_hack` là hình mẫu bạn cần nhận ra: đúng định dạng 200/200 nhưng accuracy không hơn, và cả 200 câu có think dưới 10 ký tự. Giờ chạy thật trên PC:

```bash
python eval.py --out preds/truoc.jsonl
```

Script chưa chạy được trên máy soạn bài (không có GPU); đã qua `py_compile`. `padding_side="left"` cần cho sinh theo lô: model chỉ sinh tiếp vào bên phải, nên phần đệm phải nằm bên trái. Kết quả kỳ vọng (ước lượng): model 0,5B thường cộng đúng phần lớn bài 2 số hạng nhỏ và sai nhiều ở bài 4 số hạng; một phần câu không theo khuôn thẻ, nên bị chấm 0 dù số có thể đúng.

Tự kiểm tra:

- `preds/truoc.jsonl` có 200 dòng; `eval.py --score preds/truoc.jsonl` không báo `thieu`.
- Mở 5 câu sai, phân loại: sai khuôn, sai số, hay bị cắt vì chạm 256 token. Loại nào nhiều nhất?

### Bước 4 — Ước lượng bộ nhớ và thời gian

Mục tiêu: biết trước cấu hình Bước 5 có vừa 8 GB không và chạy bao lâu, để không phải đợi hết bộ nhớ mới biết.

Khác với SFT, mỗi bước GRPO có hai pha: **sinh** G lời giải cho mỗi bài (chậm, từng token một), rồi **học** (tính log-prob của các lời giải đó và lan truyền ngược). Với `beta > 0` còn thêm một lượt tính log-prob của model tham chiếu. Với PEFT, mã `grpo_trainer.py` v1.16.0 đặt `ref_model = None` và ghi chú rằng tắt adapter là quay về model gốc, nên không tốn thêm một bản model.

```python
# estimate.py — ước lượng tham số LoRA, bộ nhớ và số token sinh cho Lab 12 (python thuần, số từ config.json thật)
C = {"hidden_size": 896, "intermediate_size": 4864, "num_hidden_layers": 24, "num_attention_heads": 14,
     "num_key_value_heads": 2, "vocab_size": 151936, "tie_word_embeddings": True}   # Qwen2.5-0.5B-Instruct
d, h, L, V = C["hidden_size"], C["intermediate_size"], C["num_hidden_layers"], C["vocab_size"]
hd = d // C["num_attention_heads"]
kv = C["num_key_value_heads"] * hd

# 1) tham số model (Qwen2 có bias ở q, k, v)
attn = d * d + d * kv * 2 + d * d + (d + 2 * kv)
mlp = 3 * d * h
norm = 2 * d
N = L * (attn + mlp + norm) + V * d + d          # embedding dùng chung với lm_head
print(f"tham so model: {N:,} (~{N / 1e9:.2f} ty) | bf16: {N * 2 / 2**30:.2f} GiB")

# 2) LoRA r=16 trên 7 Linear
r = 16
shapes = {"q": (d, d), "k": (d, kv), "v": (d, kv), "o": (d, d), "gate": (d, h), "up": (d, h), "down": (h, d)}
P = L * sum(r * (a + b) for a, b in shapes.values())
print(f"LoRA r={r}, all-linear: {P:,} tham so = {100 * P / N:.2f}% | fp32 + grad + Adam: {P * 16 / 2**20:.0f} MiB")

# 3) token mỗi bước tối ưu: 4 bài x G=8, prompt ~ 70 token, completion tối đa 160
G, bai, Lp, Lc = 8, 4, 70, 160
seq = G * bai
print(f"moi buoc: {seq} loi giai, toi da {seq * Lc:,} token sinh; 300 buoc = {300 * bai} bai, "
      f"toi da {300 * seq * Lc / 1e6:.2f} trieu token sinh")

# 4) bộ nhớ phần lớn nhất khi tính log-prob: logits fp32 của một micro-batch 8 chuỗi
logits = 8 * (Lp + Lc) * V * 4
kvc = seq * (Lp + Lc) * L * 2 * kv * 2           # KV cache bf16 khi sinh 32 chuỗi cùng lúc
print(f"logits fp32 cho 8 chuoi x {Lp + Lc} token: {logits / 2**30:.2f} GiB | KV cache khi sinh 32 chuoi: {kvc / 2**20:.0f} MiB")
tong = N * 2 + P * 16 + logits + kvc
print(f"cong cac phan tren: {tong / 2**30:.2f} GiB (chua tinh activation, allocator, CUDA context ~0,5-1 GiB)")
```

Chạy: `python estimate.py`. Kết quả thật:

```bash
tham so model: 494,032,768 (~0.49 ty) | bf16: 0.92 GiB
LoRA r=16, all-linear: 8,798,208 tham so = 1.78% | fp32 + grad + Adam: 134 MiB
moi buoc: 32 loi giai, toi da 5,120 token sinh; 300 buoc = 1200 bai, toi da 1.54 trieu token sinh
logits fp32 cho 8 chuoi x 230 token: 1.04 GiB | KV cache khi sinh 32 chuoi: 86 MiB
cong cac phan tren: 2.18 GiB (chua tinh activation, allocator, CUDA context ~0,5-1 GiB)
```

Cách đọc:

- 494.032.768 tham số là con số đếm từ config (có bias q, k, v và embedding dùng chung lm\_head). `print_trainable_parameters()` ở Bước 5 phải in `trainable params: 8,798,208`.
- Với model này, phần lớn nhất không phải trọng số mà là logits: từ vựng 151.936 từ, mỗi token một vector đó. Vì vậy `max_completion_length` và `per_device_train_batch_size` là hai núm đầu tiên khi hết bộ nhớ. Dòng logits là giả định xấu nhất; TRL có thể tính theo khúc nhỏ hơn.
- **Ước lượng bộ nhớ:** cỡ 3–5 GiB VRAM đỉnh, vừa 8 GB. Đây là cộng tay, chưa đo.
- **Ước lượng thời gian:** pha sinh chiếm phần lớn. Nếu mỗi bước sinh 32 chuỗi song song, tối đa 160 lượt giải mã, mỗi lượt cỡ 20–30 ms, thì riêng pha sinh đã là 3–5 giây. Cộng pha học (có gradient checkpointing) và lượt model tham chiếu, cỡ 6–10 giây mỗi bước, tức 300 bước mất cỡ 30–50 phút. Số này chưa đo trên RTX 5060. Bạn đo bằng `step_time` trong log (trang GRPOTrainer: số giây trung bình mỗi bước, tính cả pha sinh).

Tự kiểm tra:

- Tính tay LoRA một lớp với r = 16: `q_proj` = 16 × (896 + 896) = 28.672; `k_proj` = 16 × (896 + 128) = 16.384, vì GQA chỉ có 2 head KV × 64. Cộng đủ 7 Linear, nhân 24 lớp, phải ra 8.798.208.
- Đổi `G` trong script thành 4 và `bai` thành 8 (vẫn 32 lời giải mỗi bước). Dòng nào đổi, dòng nào không?

### Bước 5 — Train GRPO + LoRA trên RTX 5060

Mục tiêu: chạy 300 bước GRPO, mỗi bước 4 bài × 8 lời giải, chỉ cập nhật adapter LoRA.

Bốn mảnh ghép lại như Lab 10, chỉ đổi hai mảnh: `GRPOConfig` thay `SFTConfig`, `GRPOTrainer` thay `SFTTrainer`, và trainer nhận `reward_funcs` thay vì đáp án mẫu. `peft_config` vẫn truyền thẳng cho trainer (có trong chữ ký `__init__` của `GRPOTrainer` v1.16.0).

```python
# train_grpo.py — GRPO + LoRA cho Qwen2.5-0.5B-Instruct trên RTX 5060 (8 GB), TRL GRPOTrainer
# python train_grpo.py --dry_run                       # nạp model, in tham số, dừng
# python train_grpo.py 2>&1 | tee grpo_log.txt         # 300 bước, mỗi bước 4 bài x 8 lời giải
# python train_grpo.py --no_format --out out_noformat  # tùy chọn: bỏ thưởng định dạng
# python train_grpo.py --G 4 --out out_G4              # tùy chọn: đổi G
import argparse
import json

import torch
from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import GRPOConfig, GRPOTrainer

from rewards import correct_reward, format_reward

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen2.5-0.5B-Instruct")
ap.add_argument("--G", type=int, default=8)              # num_generations: số lời giải cho mỗi bài
ap.add_argument("--steps", type=int, default=300)
ap.add_argument("--lr", type=float, default=2e-5)
ap.add_argument("--beta", type=float, default=0.04)
ap.add_argument("--no_format", action="store_true")
ap.add_argument("--out", default="out_grpo")
ap.add_argument("--dry_run", action="store_true")
args = ap.parse_args()

tok = AutoTokenizer.from_pretrained(args.base)
model = AutoModelForCausalLM.from_pretrained(args.base, dtype=torch.bfloat16, device_map={"": 0})
print(f"model bf16 chiem {model.get_memory_footprint() / 2**30:.2f} GiB")

# cột prompt (hội thoại) + answer + so_hang; TRL truyền answer, so_hang, id vào hàm thưởng qua **kwargs
ds = load_dataset("json", data_files={"train": "data/train.jsonl"})["train"]

peft_config = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.0,
                         target_modules="all-linear", bias="none", task_type="CAUSAL_LM")

funcs, weights = [correct_reward], [1.0]
if not args.no_format:
    funcs, weights = [format_reward, correct_reward], [0.25, 1.0]

# 32 lời giải mỗi bước tối ưu = 8 x 4 tích lũy; phải chia hết cho num_generations -> 32 / G bài mỗi bước
cfg = GRPOConfig(
    output_dir=args.out,
    learning_rate=args.lr,               # mặc định GRPOConfig 1e-6 (cho full fine-tune); LoRA cần lớn hơn
    per_device_train_batch_size=8,
    gradient_accumulation_steps=4,
    num_generations=args.G,              # mặc định 8
    max_completion_length=160,           # mặc định 512; bài cộng không cần dài
    temperature=1.0,                     # mặc định 1.0; G lời giải phải khác nhau thì mới có advantage
    beta=args.beta,                      # mặc định 0.0 (không có KL); đặt > 0 để có cột kl trong log
    reward_weights=weights,
    max_steps=args.steps,
    lr_scheduler_type="constant_with_warmup",
    warmup_steps=10,
    logging_steps=5,
    log_completions=True,                # in vài lời giải mỗi lần log: cách nhanh nhất để thấy reward hacking
    num_completions_to_print=2,
    save_strategy="steps",
    save_steps=100,
    bf16=True,
    gradient_checkpointing=True,
    report_to="none",
    seed=0,
)
trainer = GRPOTrainer(model=model, reward_funcs=funcs, args=cfg, train_dataset=ds,
                      processing_class=tok, peft_config=peft_config)
trainer.model.print_trainable_parameters()
print("ham thuong:", [f.__name__ for f in funcs], "trong so:", weights)

if args.dry_run:
    raise SystemExit("dry run: dung truoc khi train")
trainer.train()
trainer.save_model(f"{args.out}/adapter")
json.dump(trainer.state.log_history, open(f"{args.out}/log_history.json", "w"), indent=1)
print("da luu", f"{args.out}/adapter", "| VRAM dinh:", f"{torch.cuda.max_memory_allocated() / 2**30:.2f} GiB")
```

Các tham số GRPOConfig, đối chiếu `grpo_config.py` v1.16.0 (giá trị mặc định trong ngoặc):

| Tham số | Bài dùng | Ý nghĩa và lý do chọn |
| --- | --- | --- |
| `num_generations` (8) | 8 | G, số lời giải mỗi bài. Batch hiệu dụng phải chia hết cho G: 8 × 4 = 32 chia 8 được 4 bài mỗi bước |
| `max_completion_length` (512) | 160 | Lời giải bài cộng ngắn; giới hạn thấp giảm logits và thời gian sinh (Bước 4) |
| `beta` (0.0) | 0,04 | Hệ số KL với model gốc. Mặc định 0 thì không nạp model tham chiếu và log không có `kl`; bài đặt 0,04 để bạn đọc được cột `kl` |
| `learning_rate` (1e-6) | 2e-5 | Mặc định là cho cập nhật cả model. LoRA thường cần lớn hơn; 2e-5 là lựa chọn của bài, chưa dò |
| `temperature` (1.0) | 1,0 | Nhiệt độ thấp quá thì 8 lời giải giống nhau, thưởng bằng nhau, advantage bằng 0 |
| `reward_weights` (None = tất cả 1.0) | \[0,25; 1\] | Trọng số theo thứ tự `reward_funcs` |
| `scale_rewards` ("group") | mặc định | Chia advantage cho độ lệch chuẩn của nhóm, như công thức GRPO Bài giảng 2 |
| `loss_type` ("dapo") | mặc định | Cách cộng loss theo token; docstring liệt kê cả `"grpo"`, `"dr_grpo"` và các kiểu khác |
| `num_iterations` (1), `epsilon` (0.2) | mặc định | Mỗi lô sinh ra chỉ học một lần, nên phần cắt (clip) gần như không hoạt động |
| `log_completions` (False), `num_completions_to_print` (None) | True, 2 | In lời giải mẫu mỗi `logging_steps` bước |
| `gradient_checkpointing`, `bf16` | True, True | Docstring ghi GRPOConfig đã mặc định `True` cho cả hai; ghi rõ cho dễ đọc |

`max_steps`, `lr_scheduler_type`, `warmup_steps`, `save_strategy`, `save_steps`, `report_to`, `seed`, `per_device_train_batch_size`, `gradient_accumulation_steps` là tham số của `TrainingArguments` mà GRPOConfig kế thừa. Bài không dùng `max_prompt_length`: trường này không thấy trong phần `grpo_config.py` v1.16.0 mà bài đọc được (không đọc hết file), dù nhiều hướng dẫn cũ trên mạng có. Gõ `python -c "from trl import GRPOConfig; help(GRPOConfig)"` để kiểm bản của bạn. Script đã qua `py_compile`, chưa chạy trên GPU.

Chạy thử trước, rồi train:

```bash
python train_grpo.py --dry_run
python train_grpo.py 2>&1 | tee grpo_log.txt
```

Kết quả kỳ vọng của `--dry_run`: `model bf16 chiem` cỡ 0,9 GiB; `trainable params: 8,798,208`, khớp Bước 4; dòng `ham thuong: ['format_reward', 'correct_reward'] trong so: [0.25, 1.0]`.

Kết quả kỳ vọng khi train (ước lượng): 300 bước, 60 dòng log (mỗi 5 bước), cỡ 30–50 phút, VRAM đỉnh 3–5 GiB. Thưởng định dạng lên trước, thưởng đúng lên sau và chậm hơn.

Tự kiểm tra:

- `trainable params` đúng 8.798.208. Nếu khác, in `trainer.model` xem module nào có `lora_A`.
- `out_grpo/adapter/` có `adapter_config.json` ghi `r: 16`, và `out_grpo/log_history.json` tồn tại.

### Bước 6 — Đọc log và tìm reward hacking

Mục tiêu: đọc được 5 cột của log GRPO và nhận ra khi model đang học cách lấy thưởng thay vì học cộng.

Tên cột theo mục "Logged metrics" của trang GRPOTrainer:

| Cột | Nghĩa | Mong đợi khi train tốt |
| --- | --- | --- |
| `reward` | Thưởng trung bình, đã cộng các hàm theo `reward_weights` | Tăng dần, tối đa 1,25 |
| `rewards/format_reward/mean`, `rewards/correct_reward/mean` | Trung bình từng hàm thưởng | `format` lên nhanh gần 1; `correct` lên chậm hơn |
| `reward_std`, `frac_reward_zero_std` | Độ lệch chuẩn của thưởng; tỉ lệ nhóm G lời giải có thưởng bằng hệt nhau | `frac_reward_zero_std` không tiến tới 1. Nhóm toàn đúng hoặc toàn sai có advantage 0, không dạy gì |
| `completions/mean_length`, `completions/clipped_ratio` | Độ dài trung bình (token); tỉ lệ lời giải bị cắt ở `max_completion_length` | Độ dài ổn định hoặc giảm nhẹ; tỉ lệ cắt gần 0 |
| `kl` | KL trung bình so với model gốc; chỉ có khi `beta` khác 0 | Tăng chậm từ 0, không vọt |

Reward hacking là lúc thưởng tăng mà việc ta muốn không tăng (Bài giảng 2). Ở lab này nó có ba dấu hiệu: thưởng định dạng lên mà thưởng đúng đứng yên; độ dài tụt mạnh (bỏ phần suy nghĩ, chỉ còn thẻ); `kl` vọt. Script dưới đây đọc `log_history.json` mà Bước 5 lưu, in bảng và so 3 dòng log đầu với 3 dòng cuối.

```python
# read_log.py — đọc log_history.json của GRPOTrainer, in bảng theo bước và cảnh báo dấu hiệu reward hacking
# python read_log.py out_grpo/log_history.json
import json
import sys

COT = [("reward", "reward"), ("rewards/format_reward/mean", "fmt"), ("rewards/correct_reward/mean", "dung"),
       ("reward_std", "std"), ("frac_reward_zero_std", "std=0"), ("completions/mean_length", "do dai"),
       ("completions/clipped_ratio", "bi cat"), ("kl", "kl")]


def doc(path):
    return [r for r in json.load(open(path)) if "reward" in r]      # bỏ dòng tổng kết cuối


def canh_bao(rows):
    """Trả về danh sách cảnh báo, so 3 dòng log đầu với 3 dòng cuối."""
    tb = lambda rs, k: sum(r.get(k, 0.0) for r in rs) / len(rs)
    dau, cuoi = rows[:3], rows[-3:]
    w = []
    f0, f1 = tb(dau, "rewards/format_reward/mean"), tb(cuoi, "rewards/format_reward/mean")
    d0, d1 = tb(dau, "rewards/correct_reward/mean"), tb(cuoi, "rewards/correct_reward/mean")
    L0, L1 = tb(dau, "completions/mean_length"), tb(cuoi, "completions/mean_length")
    if f1 - f0 > 0.3 and d1 - d0 < 0.05:
        w.append(f"thuong dinh dang tang {f0:.2f}->{f1:.2f} nhung dung chi {d0:.2f}->{d1:.2f}: model hoc khuon, khong hoc cong")
    if L1 < 0.4 * L0:
        w.append(f"do dai giam {L0:.0f}->{L1:.0f} token: kiem xem <think> con phep tinh khong (eval.py cot think)")
    if tb(cuoi, "completions/clipped_ratio") > 0.2:
        w.append("hon 20% loi giai bi cat o max_completion_length: tang gioi han hoac thuong nay dang day model noi dai")
    if tb(cuoi, "kl") > 10 * max(tb(dau, "kl"), 1e-3) and tb(cuoi, "kl") > 0.5:
        w.append(f"kl tang manh len {tb(cuoi, 'kl'):.2f}: model troi xa model goc; giam lr hoac tang beta")
    if tb(cuoi, "frac_reward_zero_std") > 0.8:
        w.append("hon 80% nhom co reward giong het nhau: gan nhu khong con advantage (qua de hoac qua kho)")
    return w


if __name__ == "__main__":
    rows = doc(sys.argv[1])
    print(f"{'buoc':>5s} " + " ".join(f"{t:>7s}" for _, t in COT))
    for r in rows:
        print(f"{r.get('step', 0):5d} " + " ".join(f"{r[k]:7.3f}" if k in r else f"{'-':>7s}" for k, _ in COT))
    w = canh_bao(rows)
    print("\n".join(["CANH BAO: " + x for x in w]) if w else "khong thay dau hieu bat thuong")
```

Script đã chạy thật trên hai log **giả** do máy soạn bài gõ tay (`test_read_log.py`, không phải log train thật): một log "tốt" (định dạng và đúng cùng tăng) cho danh sách cảnh báo rỗng; một log "hack" in ra:

```bash
 buoc  reward     fmt    dung     std   std=0  do dai  bi cat      kl
    5   0.225   0.100   0.200   0.300   0.200 130.000   0.000   0.000
   10   0.250   0.200   0.200   0.300   0.200 120.000   0.000   0.010
   15   0.275   0.300   0.200   0.300   0.200 100.000   0.000   0.050
   20   0.425   0.900   0.200   0.300   0.200  40.000   0.000   0.600
   25   0.460   1.000   0.210   0.300   0.200  20.000   0.000   0.900
   30   0.450   1.000   0.200   0.300   0.200  18.000   0.000   1.100
CANH BAO: thuong dinh dang tang 0.20->0.97 nhung dung chi 0.20->0.20: model hoc khuon, khong hoc cong
CANH BAO: do dai giam 117->26 token: kiem xem <think> con phep tinh khong (eval.py cot think)
CANH BAO: kl tang manh len 0.87: model troi xa model goc; giam lr hoac tang beta
```

Giờ chạy trên log thật của bạn (file JSON này chép sang Mac cũng chạy được):

```bash
python read_log.py out_grpo/log_history.json
```

Ngưỡng trong `canh_bao` (0,3; 0,4; 0,5; 0,8) là ngưỡng tự đặt của bài, không phải chuẩn của TRL. Script chỉ báo "đáng nghi". Để kết luận, bạn phải đọc lời giải thật: `log_completions=True` in 2 lời giải mỗi 5 bước vào `grpo_log.txt`. Một lời giải bình thường có phép tính từng cột trong `<think>`. Lời giải hack có think kiểu "ok", "Tính toán", hoặc chép lại đề, rồi đoán một số.

Kết quả kỳ vọng với cấu hình Bước 5 (ước lượng): không có cảnh báo thứ nhất, vì thưởng đúng nặng gấp 4 thưởng định dạng và model gốc đã cộng đúng một phần. Độ dài có thể giảm vì model bỏ lời dẫn dài dòng; chỉ đáng lo khi `eval.py` cho thấy think không còn phép tính.

Tự kiểm tra:

- Chép vào README giá trị 5 cột ở bước 5, 150, 300.
- Tìm trong `grpo_log.txt` một lời giải được 1,25 điểm và một lời giải 0,25 điểm của cùng một bài. Khác nhau ở đâu trong `<think>`?

### Bước 7 — Đo lại sau train

Mục tiêu: có điểm "sau" trên cùng 200 bài, cùng prompt, cùng cách sinh tham lam; chỉ khác là có adapter.

```bash
python eval.py --adapter out_grpo/adapter --out preds/sau.jsonl
python eval.py --score preds/truoc.jsonl preds/sau.jsonl
```

Lúc train model lấy mẫu ở nhiệt độ 1,0, còn lúc đo thì sinh tham lam. Vì vậy accuracy đo được thường khác `rewards/correct_reward/mean` cuối log, và hay cao hơn. Độ dài tối đa lúc đo là 256 token, lớn hơn 160 lúc train, để bạn thấy model có tự dừng sau `</answer>` không.

Kết quả kỳ vọng (ước lượng): đúng định dạng gần 200/200; accuracy tăng rõ nhất ở cột 3 và 4 số hạng; cột `think <10 ky tu` gần 0.

Tự kiểm tra:

- `preds/sau.jsonl` có 200 dòng và trùng `id` với `preds/truoc.jsonl`.
- Tìm một bài "trước" đúng số nhưng sai khuôn mà "sau" đúng cả hai. Phần tăng accuracy đến từ việc cộng giỏi hơn hay chỉ từ việc viết đúng khuôn? Đếm số bài thuộc mỗi loại.

### Bước 8 — Thí nghiệm tùy chọn

Mục tiêu: đổi một thứ và xem log thay đổi ra sao. Mỗi thí nghiệm là một lần train mới, nên chạy 150 bước cho nhanh.

```bash
# A) bỏ thưởng định dạng: chỉ còn correct_reward
python train_grpo.py --no_format --steps 150 --out out_noformat 2>&1 | tee noformat_log.txt
# B) đổi G: 32 lời giải mỗi bước vẫn giữ, G = 4 thì 8 bài mỗi bước
python train_grpo.py --G 4 --steps 150 --out out_G4 2>&1 | tee g4_log.txt
python read_log.py out_noformat/log_history.json
python read_log.py out_G4/log_history.json
```

A) Bỏ thưởng định dạng. `correct_reward` vẫn chỉ đọc được số khi đúng khuôn, nên khuôn vẫn được thưởng gián tiếp, nhưng chỉ khi số cũng đúng. Thưởng thưa hơn: một nhóm 8 lời giải toàn sai khuôn có cùng thưởng 0, không dạy gì. Kỳ vọng (ước lượng): `frac_reward_zero_std` cao hơn lần chạy chính ở các bước đầu, `reward` lên chậm hơn. Bù lại, không còn đường lách "chỉ viết thẻ".

B) Đổi G. G nhỏ thì trung bình nhóm (baseline) ước lượng kém hơn, và xác suất cả nhóm cùng đúng hoặc cùng sai cao hơn. Với một bài model giải đúng xác suất p, tỉ lệ nhóm có std bằng 0 là p^G + (1 − p)^G. Với p = 0,8: G = 8 cho 0,8^8 + 0,2^8 ≈ 0,17; G = 4 cho 0,8^4 + 0,2^4 ≈ 0,41. Kỳ vọng (ước lượng): `frac_reward_zero_std` cao hơn, `reward` dao động nhiều hơn giữa các dòng log.

Tự kiểm tra:

- Với mỗi thí nghiệm, ghi vào README `frac_reward_zero_std` trung bình 3 dòng đầu, và `rewards/correct_reward/mean` ở bước 150, so với lần chạy chính cũng ở bước 150.
- Tính tay p^G + (1 − p)^G với p = 0,5 và G = 2, 4, 8. Vì sao bài "vừa sức" (p gần 0,5) dạy được nhiều nhất?

### Bước 9 — README

Mục tiêu: thêm mục Lab 12 vào `README.md`. Mọi `___` là số của bạn; thí nghiệm không làm thì ghi "không làm".

```markdown
# Tuần 15 — Lab 12: GRPO cho bài cộng số

## Môi trường
- PC: torch ___ (CUDA ___), transformers ___, peft ___, trl ___
- Chạy trên: Windows / WSL2 / Linux: ___

## Dữ liệu
- 2000 train / 200 test, seed 15; bài test trùng train: ___
- unit test rewards.py: ___ / 11 OK

## Cấu hình và tài nguyên
| Mục | Ước lượng (Bước 4) | Đo thật |
| --- | --- | --- |
| trainable params | 8.798.208 | ___ |
| VRAM đỉnh | 3–5 GiB | ___ |
| step_time | 6–10 s | ___ |
| Tổng thời gian 300 bước | 30–50 phút | ___ |

## Log
| Bước | reward | format | correct | frac_reward_zero_std | mean_length | clipped_ratio | kl |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | ___ | ___ | ___ | ___ | ___ | ___ | ___ |
| 150 | ___ | ___ | ___ | ___ | ___ | ___ | ___ |
| 300 | ___ | ___ | ___ | ___ | ___ | ___ | ___ |
- Cảnh báo của read_log.py: ___

## 200 bài test
| Lúc | Accuracy | Đúng khuôn | 2 số hạng | 3 số hạng | 4 số hạng | Think TB (ký tự) | Think < 10 ký tự |
| --- | --- | --- | --- | --- | --- | --- | --- |
| trước | ___/200 | ___/200 | ___/70 | ___/90 | ___/40 | ___ | ___ |
| sau | ___/200 | ___/200 | ___/70 | ___/90 | ___/40 | ___ | ___ |

## Thí nghiệm (150 bước)
| Lần chạy | frac_reward_zero_std 3 dòng đầu | correct ở bước 150 | Ghi chú |
| --- | --- | --- | --- |
| chính (G 8, có format) | ___ | ___ | ___ |
| --no_format | ___ | ___ | ___ |
| --G 4 | ___ | ___ | ___ |

## Trả lời
1. Phần tăng accuracy đến từ cộng giỏi hơn hay từ viết đúng khuôn (số bài mỗi loại ở Bước 7)? ___
2. Chép một lời giải trong log mà bạn cho là lách luật (hoặc ghi "không thấy" và bạn đã tìm thế nào). ___
3. Nếu đổi `correct_reward` thành "có chứa đáp án" (Bước 2), bạn đoán log sẽ khác thế nào? ___
```

Tự kiểm tra:

- `git status` có `data/`, `preds/`, `grpo_log.txt`, các file `log_history.json`; không có `out_*/adapter`, `out_*/checkpoint-*`.

### Nếu bị kẹt (Lab 12)

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `TypeError: ... got an unexpected keyword argument 'so_hang'` (hoặc `'id'`, `'trainer_state'`) | Hàm thưởng thiếu `**kwargs` | Thêm `**kwargs` vào chữ ký; chạy lại `python rewards.py` |
| `KeyError` / `TypeError` khi đọc `completion[0]["content"]` | Dataset không ở dạng hội thoại, `completions` là chuỗi | `_text()` đã xử lý cả hai dạng; kiểm cột `prompt` là list tin nhắn |
| `ValueError` về batch không chia hết cho `num_generations` | 8 × `gradient_accumulation_steps` không chia hết cho G | Giữ tích 32 và G thuộc 2, 4, 8, 16 |
| `TypeError: ... unexpected keyword argument` ở `GRPOConfig` | TRL khác v1.16.0 | `help(GRPOConfig)`; đổi tên theo bản của bạn, ghi vào README |
| `CUDA out of memory` | Logits của 151.936 từ × độ dài × batch | Giảm `per_device_train_batch_size` 8 → 4 và tăng `gradient_accumulation_steps` 4 → 8 (vẫn 32); hoặc `max_completion_length` 160 → 128 |
| `reward` đứng yên, `frac_reward_zero_std` gần 1 | Mọi nhóm toàn đúng hoặc toàn sai, không có advantage | Kiểm `temperature` = 1,0; xem lời giải mẫu trong log; bài quá khó thì bớt bài 4 số hạng |
| Không có cột `kl` trong log | `beta` = 0 (mặc định) | Truyền `--beta 0.04` |
| `kl` vọt, lời giải thành chữ vô nghĩa | Learning rate quá lớn so với LoRA | `--lr 1e-5`, hoặc tăng `--beta` |
| `completions/clipped_ratio` > 0,2 | Lời giải chạm 160 token, không tới `</answer>` | Tăng `max_completion_length` lên 256 (tốn bộ nhớ hơn), hoặc giữ và để thưởng tự phạt lời giải dài |
| Format lên 1 mà accuracy không tăng, think ngắn | Reward hacking: model học khuôn | Giảm trọng số format, hoặc chạy thí nghiệm A (`--no_format`) |
| Accuracy "sau" thấp hơn "trước" | Nạp nhầm adapter, hoặc model quên cách cộng vì train lệch | Kiểm `--adapter out_grpo/adapter`; chạy `eval.py` với `checkpoint-100`, `checkpoint-200` để tìm lúc bắt đầu tệ |
| `eval.py` báo `thieu hoac thua cau` | File dự đoán chưa đủ 200 dòng | Chạy lại cho đến dòng `xong 200 bai` |

### Tiêu chí đạt (Lab 12)

| Bước | Tiêu chí | Ngưỡng đạt | Số khi soạn bài |
| --- | --- | --- | --- |
| 0 | Môi trường | CUDA ≥ 12.8; model 0,5B tải xong | — |
| 1 | Dữ liệu | 2000 / 200, 0 bài test trùng train, 3 bài cộng tay đúng | Đã chạy |
| 2 | Hàm thưởng | 11/11 test OK; giải thích được hai dòng `hack:` | Đã chạy |
| 3 | Trước | `preds/truoc.jsonl` 200 dòng, có điểm | Phần chấm đã chạy trên file giả; phần sinh qua `py_compile` |
| 4 | Ước lượng | Tính tay được 28.672 và 16.384; ghi ước lượng vào README | Đã chạy: 8.798.208 |
| 5 | Train | `trainable params` 8.798.208; 300 bước xong; adapter và `log_history.json` đã lưu | Đã qua `py_compile` |
| 6 | Đọc log | Bảng 3 dòng log trong README; kết luận có hay không có reward hacking, kèm một lời giải làm bằng chứng | Đã chạy trên log giả |
| 7 | Sau | Accuracy sau > trước; đúng khuôn ≥ 190/200 | Chưa có số thật |
| 8 | Tùy chọn | Ít nhất một thí nghiệm, có số so với lần chính | — |
| 9 | README | Không còn `___` (trừ thí nghiệm không làm); trả lời đủ 3 câu | — |

### Kết quả kỳ vọng (Lab 12)

Các số đánh dấu "ước lượng" chưa chạy trên RTX 5060. Số "đã chạy" là do script tính. Cột cuối để bạn điền.

| Số | Kỳ vọng | Nguồn | Của bạn |
| --- | --- | --- | --- |
| Dữ liệu | 2000 / 200; 2/3/4 số hạng ở test: 70/90/40 | `make_data.py`, đã chạy | \_\_\_ |
| Tham số LoRA (r 16, 7 Linear, 24 lớp) | 8.798.208 (1,78% của 494 triệu) | `estimate.py`, đã chạy | \_\_\_ |
| VRAM đỉnh | ước lượng: 3–5 GiB | Cộng tay ở Bước 4 | \_\_\_ GiB |
| `step_time` | ước lượng: 6–10 s | 32 chuỗi × ≤ 160 token sinh mỗi bước | \_\_\_ s |
| Thời gian 300 bước | ước lượng: 30–50 phút | Như trên | \_\_\_ phút |
| Accuracy trước | ước lượng: không chắc; phần lớn điểm đến từ bài 2 số hạng | Model 0,5B, có system prompt | \_\_\_/200 |
| Accuracy sau | ước lượng: cao hơn trước ít nhất 15 điểm phần trăm | 1.200 bài × 8 lời giải | \_\_\_/200 |
| Đúng khuôn sau | ước lượng: ≥ 190/200 | Thưởng format dễ lấy | \_\_\_/200 |
| `rewards/format_reward/mean` cuối | ước lượng: gần 1 | Như trên | \_\_\_ |
| `kl` cuối (beta 0,04) | ước lượng: dưới 0,5, không vọt | LoRA + lr 2e-5 | \_\_\_ |
| `frac_reward_zero_std`, G 8 so với G 4 (p = 0,8) | 0,17 so với 0,41 | p^G + (1 − p)^G, tính tay | \_\_\_ / \_\_\_ |

## Bài tập có lời giải

Mười hai bài, xếp từ dễ đến khó: Bài 1–3 Dễ, Bài 4–9 Vừa, Bài 10–12 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mọi con số đã được tính lại bằng Python 3.13 và NumPy 2.5.3 trên CPU. Máy soạn bài không có GPU, PyTorch hay TRL, nên code ở đây chỉ dùng thư viện chuẩn và NumPy. Bài nào dùng số giả lập (log train, điểm test) đều ghi rõ trong đề; số thật là số máy bạn in ra ở Lab 12. Đề mẫu cổng 3 nằm ngay sau bảng Lỗi thường gặp.

### Bài 1 (Dễ) — Self-consistency với 5 mẫu

Một model trả lời đúng một bài toán với xác suất p = 0,7 mỗi lần lấy mẫu (temperature 0,8). Giả sử chỉ có một đáp án sai duy nhất. (a) Bỏ phiếu đa số trên N = 5 mẫu thì xác suất ra đáp án đúng là bao nhiêu? (b) Với N = 1, 3, 5, 9 thì sao? (c) Làm lại với p = 0,45. (d) Mỗi lời giải dài 300 token. Bỏ phiếu 5 mẫu tốn bao nhiêu token sinh? (e) Nếu đặt temperature = 0 thì bỏ phiếu được gì?

Gợi ý. Đa số đúng khi có ít nhất 3 trong 5 mẫu đúng. Mỗi số hạng là C(5, k) × p^k × (1 − p)^(5 − k) (Bài giảng 1, mục 2).

Lời giải.

(a) Đúng 3: C(5, 3) × 0,7³ × 0,3² = 10 × 0,343 × 0,09 = 0,3087. Đúng 4: 5 × 0,2401 × 0,3 = 0,36015. Đúng 5: 0,7⁵ = 0,16807. Tổng 0,8369: từ 70% lên 83,7% mà không đổi model.

(b) 0,700; 0,784; 0,837; 0,901. Thêm mẫu luôn có lợi khi p > 0,5, nhưng lợi ích nhỏ dần.

(c) 0,450; 0,425; 0,407; 0,379. Với p < 0,5 và chỉ một kiểu sai, đáp án sai chiếm đa số, nên bỏ phiếu làm tệ đi. Nếu sai rải ra nhiều kiểu thì điều kiện thật là đáp án đúng phải phổ biến hơn từng đáp án sai riêng lẻ (Bài giảng 1, mục 2, cột cuối).

(d) 5 × 300 = 1.500 token, gấp 5 lần một câu trả lời.

(e) Không được gì. Temperature 0 là sinh tham lam, 5 mẫu giống hệt nhau, nên 5 phiếu luôn trùng một đáp án và kết quả bằng đúng 1 mẫu.

```python
# b1_self_consistency.py — xác suất đa số đúng khi bỏ phiếu N mẫu, hai đáp án
from math import comb
def p_da_so(p, N):
    return sum(comb(N, k) * p**k * (1 - p)**(N - k) for k in range(N // 2 + 1, N + 1))
for p in (0.7, 0.45):
    print(f"p={p}: " + "  ".join(f"N={N}: {p_da_so(p, N):.4f}" for N in (1, 3, 5, 9)))
p = 0.7
print("N=5, p=0.7 tung so hang:", [round(comb(5, k) * p**k * (1 - p)**(5 - k), 5) for k in (3, 4, 5)])
print("token: 1 mau 300, 5 mau", 5 * 300)
```

Kết quả (đã chạy):

```
p=0.7: N=1: 0.7000  N=3: 0.7840  N=5: 0.8369  N=9: 0.9012
p=0.45: N=1: 0.4500  N=3: 0.4253  N=5: 0.4069  N=9: 0.3786
N=5, p=0.7 tung so hang: [0.3087, 0.36015, 0.16807]
token: 1 mau 300, 5 mau 1500
```

### Bài 2 (Dễ) — Best-of-N và verifier

Model đúng p = 0,2 mỗi mẫu, mỗi mẫu 400 token. (a) Với verifier hoàn hảo, best-of-N đúng với xác suất bao nhiêu khi N = 1, 4, 8, 16? (b) Cần N nhỏ nhất bằng bao nhiêu để trần này đạt 95%? Tốn bao nhiêu token? (c) Verifier thật chỉ chọn đúng bản đúng 90% số lần khi có ít nhất một bản đúng. Làm lại (a). (d) Vì sao ở p = 0,2, bỏ phiếu đa số gần như vô ích còn best-of-N lại có ích?

Gợi ý. Trần best-of-N là pass@N = 1 − (1 − p)^N (Bài giảng 1, mục 3). Giải (1 − p)^N ≤ 0,05 bằng logarit.

Lời giải.

(a) 0,2000; 0,5904; 0,8322; 0,9719. Với N = 8: 0,8⁸ = 0,1678, nên pass@8 = 0,8322.

(b) N ≥ ln 0,05 / ln 0,8 = 13,43, nên N = 14: pass@14 = 0,9560, tốn 14 × 400 = 5.600 token.

(c) Nhân 0,9: 0,180; 0,531; 0,749; 0,875.

(d) Bỏ phiếu cần đáp án đúng phổ biến hơn từng đáp án sai; với p = 0,2 thì chỉ đạt khi sai rải ra rất nhiều kiểu. Best-of-N chỉ cần một bản đúng trong N bản và một verifier nhận ra nó. Với toán có đáp án hoặc code có test, verifier đó là một hàm kiểm tra, đúng thứ RLVR dùng làm hàm thưởng (Bài giảng 1, mục 5).

```python
# b2_best_of_n.py — trần best-of-N (pass@N), N cần để đạt 95%, và chi phí token
import math
p, T = 0.2, 400                      # đúng 20% mỗi mẫu, 400 token mỗi mẫu
for N in (1, 4, 8, 16):
    pass_n = 1 - (1 - p) ** N
    print(f"N={N:2d}: pass@N = {pass_n:.4f}, verifier chon dung 90% -> {0.9 * pass_n:.4f}, token = {N * T:,}")
N95 = math.ceil(math.log(0.05) / math.log(1 - p))
print(f"N toi thieu de pass@N >= 0.95: log(0.05)/log(0.8) = {math.log(0.05) / math.log(0.8):.2f} -> N = {N95}, "
      f"pass@{N95} = {1 - 0.8 ** N95:.4f}, token = {N95 * T:,}")
```

Kết quả (đã chạy):

```
N= 1: pass@N = 0.2000, verifier chon dung 90% -> 0.1800, token = 400
N= 4: pass@N = 0.5904, verifier chon dung 90% -> 0.5314, token = 1,600
N= 8: pass@N = 0.8322, verifier chon dung 90% -> 0.7490, token = 3,200
N=16: pass@N = 0.9719, verifier chon dung 90% -> 0.8747, token = 6,400
N toi thieu de pass@N >= 0.95: log(0.05)/log(0.8) = 13.43 -> N = 14, pass@14 = 0.9560, token = 5,600
```

### Bài 3 (Dễ) — Token suy nghĩ tốn bao nhiêu thời gian

Chạy Qwen2.5-1.5B Q4\_K\_M (file 0,99 GB) trên RTX 5060, trần decode khoảng 453 token/giây (Tuần 13). Câu trả lời dài 150 token. (a) Kiểm lại trần từ băng thông 448 GB/s. (b) Thời gian sinh khi không nghĩ, và khi nghĩ 2.000 token trước câu trả lời? (c) Thêm self-consistency 5 mẫu chạy tuần tự thì một câu hỏi tốn bao nhiêu token và bao nhiêu giây? (d) Một bộ 100 câu hỏi theo cách (c) mất bao lâu? (e) Vì sao số thật còn chậm hơn?

Gợi ý. Thời gian ≥ số token / tốc độ decode (Bài giảng 1, mục 7). Trần decode ≈ băng thông / số byte trọng số (Tuần 12, Bài giảng 2, mục 4).

Lời giải.

(a) 448 × 10⁹ / 0,99 × 10⁹ = 452,5 token/giây, làm tròn 453.

(b) Không nghĩ: 150 / 453 = 0,33 giây. Nghĩ 2.000 token: 2.150 / 453 = 4,75 giây, gấp 14,3 lần số token.

(c) 5 × 2.150 = 10.750 token, 23,7 giây cho một câu hỏi.

(d) 100 × 23,7 giây = 39,6 phút.

(e) Trần chỉ tính đọc trọng số. Mỗi token còn phải đọc KV cache của mọi token trước đó, và cache lớn dần theo chuỗi nghĩ dài; thêm chi phí gọi kernel và tách token. Vì vậy token/giây đo được luôn thấp hơn trần.

```python
# b3_chi_phi.py — thời gian chờ khi nghĩ dài và khi bỏ phiếu, Qwen2.5-1.5B Q4_K_M trên RTX 5060
v = 453                              # tok/s, trần decode của Tuần 13 (448 GB/s / 0,99 GB)
tra_loi, nghi, N = 150, 2_000, 5
print(f"tran: 448e9 / 0.99e9 = {448e9 / 0.99e9:.1f} tok/s")
print(f"khong nghi: {tra_loi / v:.2f} s")
print(f"nghi {nghi}: {(nghi + tra_loi) / v:.2f} s, gap {(nghi + tra_loi) / tra_loi:.1f} lan so token")
print(f"{N} mau tuan tu: {N * (nghi + tra_loi):,} token, {N * (nghi + tra_loi) / v:.1f} s")
print(f"100 cau x {N} mau: {100 * N * (nghi + tra_loi) / v / 60:.1f} phut")
```

Kết quả (đã chạy):

```
tran: 448e9 / 0.99e9 = 452.5 tok/s
khong nghi: 0.33 s
nghi 2000: 4.75 s, gap 14.3 lan so token
5 mau tuan tu: 10,750 token, 23.7 s
100 cau x 5 mau: 39.6 phut
```

### Bài 4 (Vừa) — Một bước REINFORCE tính tay, có và không có baseline

Bandit 3 tay, policy softmax, θ = \[0, 0, 0\]. Một lô 2 mẫu: tay 1 được R = 1, tay 2 được R = 0. Learning rate 0,6. Gradient ước lượng là trung bình trên lô của (R − b) × (onehot(a) − π). (a) Tính θ và π mới khi không có baseline (b = 0). (b) Làm lại với b = 0,5, trung bình thưởng của lô. (c) Trong mỗi trường hợp, tay 2 (vừa sai) thay đổi thế nào?

Gợi ý. Với softmax, ∇θ log π(a) = onehot(a) − π (Bài giảng 2, mục 2). Ban đầu π = \[1/3, 1/3, 1/3\].

Lời giải.

(a) Mẫu 1: 1 × (\[0, 1, 0\] − 1/3) = \[−0,333; 0,667; −0,333\]. Mẫu 2: R = 0 nên bằng 0. Trung bình g = \[−0,167; 0,333; −0,167\]. θ = 0,6 × g = \[−0,1; 0,2; −0,1\]. e^(−0,1) = 0,905, e^(0,2) = 1,221, tổng 3,031: π = \[0,2985; 0,4030; 0,2985\].

(b) Mẫu 1: 0,5 × \[−0,333; 0,667; −0,333\] = \[−0,167; 0,333; −0,167\]. Mẫu 2: −0,5 × \[−0,333; −0,333; 0,667\] = \[0,167; 0,167; −0,333\]. Trung bình g = \[0; 0,25; −0,25\]. θ = \[0; 0,15; −0,15\], π = \[0,3308; 0,3844; 0,2848\].

(c) Không baseline: tay 2 giảm từ 0,333 xuống 0,2985, nhưng chỉ vì tay 1 tăng; tay 0 chưa được thử cũng giảm y hệt. Lượt sai không dạy gì. Có baseline: tay 2 giảm mạnh hơn (0,2848), tay 0 giữ gần nguyên (0,3308). Lượt sai giờ cũng là một tín hiệu.

```python
# b4_reinforce.py — một bước REINFORCE trên lô 2 mẫu, có và không có baseline
import numpy as np
def softmax(z):
    e = np.exp(z - z.max()); return e / e.sum()
theta = np.zeros(3); pi = softmax(theta); lr = 0.6
mau = [(1, 1.0), (2, 0.0)]                      # (tay chọn, thưởng)
for ten, b in [("khong baseline", 0.0), ("baseline = TB lo = 0.5", 0.5)]:
    g = np.mean([(R - b) * (np.eye(3)[a] - pi) for a, R in mau], axis=0)
    th = theta + lr * g
    print(f"{ten:24s} g = {np.round(g, 4)}  theta = {np.round(th, 4)}  pi = {np.round(softmax(th), 4)}")
```

Kết quả (đã chạy):

```
khong baseline           g = [-0.1667  0.3333 -0.1667]  theta = [-0.1  0.2 -0.1]  pi = [0.2985 0.403  0.2985]
baseline = TB lo = 0.5   g = [ 0.    0.25 -0.25]  theta = [ 0.    0.15 -0.15]  pi = [0.3308 0.3844 0.2848]
```

### Bài 5 (Vừa) — Baseline không đổi kỳ vọng nhưng giảm phương sai: tính chính xác

Bandit 2 tay, π = \[0,5; 0,5\], tay i cho thưởng 1 với xác suất p = \[0,2; 0,8\]. Ước lượng gradient từ một mẫu: g = (R − b)(onehot(a) − π). (a) Tính gradient đúng ∂J/∂θ. (b) Liệt kê 4 khả năng (tay, thưởng) và xác suất của chúng; tính E\[g\] và tổng phương sai của g khi b = 0 và khi b = J. (c) Cộng 10 vào mọi thưởng rồi làm lại với b = 0 và b = J + 10.

Gợi ý. Với softmax, ∂J/∂θ\_i = π\_i(p\_i − J) (Bài giảng 2, mục 3). Ở đây onehot(a) − π luôn là ±\[0,5; −0,5\], nên mỗi thành phần của g bình phương là (R − b)² × 0,25.

Lời giải.

(a) J = 0,5 × 0,2 + 0,5 × 0,8 = 0,5. ∂J/∂θ = \[0,5 × (0,2 − 0,5); 0,5 × (0,8 − 0,5)\] = \[−0,15; 0,15\].

(b) Bốn khả năng: (tay 0, R = 1) xác suất 0,1; (tay 0, R = 0) 0,4; (tay 1, R = 1) 0,4; (tay 1, R = 0) 0,1. Cả hai cách đều cho E\[g\] = \[−0,15; 0,15\]. Với b = 0: E\[tổng g²\] = 2 × 0,25 × E\[R²\] = 0,5 × 0,5 = 0,25; trừ tổng bình phương kỳ vọng 0,045 ra phương sai 0,205. Với b = 0,5: (R − 0,5)² luôn bằng 0,25, nên E\[tổng g²\] = 0,125 và phương sai là 0,080, giảm 2,6 lần.

(c) b = 0: E\[(R + 10)²\] = 0,5 + 10 + 100 = 110,5; phương sai 0,5 × 110,5 − 0,045 = 55,205, gấp 690 lần trường hợp có baseline. b = 10,5: vẫn 0,080. Kỳ vọng vẫn là \[−0,15; 0,15\] ở cả bốn dòng. Đây là bản tính chính xác của thí nghiệm lấy mẫu ở Bài giảng 2, mục 3.

```python
# b5_baseline.py — tính CHÍNH XÁC kỳ vọng và phương sai của ước lượng gradient 1 mẫu, bandit 2 tay
import numpy as np
pi = np.array([0.5, 0.5]); p_win = np.array([0.2, 0.8])
J = pi @ p_win
print(f"J = E[R] = {J:.2f}; gradient dung = pi*(p - J) = {np.round(pi * (p_win - J), 4)}")
for c in (0.0, 10.0):                           # c: hằng số cộng vào mọi thưởng
    for b in (0.0, J + c):
        mean = np.zeros(2); m2 = np.zeros(2)
        for a in range(2):
            for R, pr in [(1.0, p_win[a]), (0.0, 1 - p_win[a])]:
                g = (R + c - b) * (np.eye(2)[a] - pi)
                w = pi[a] * pr
                mean += w * g; m2 += w * g**2
        var = (m2 - mean**2).sum()
        print(f"thuong {{{c:.0f},{c+1:.0f}}}, b = {b:4.1f}: E[g] = {np.round(mean, 4)}, tong phuong sai = {var:.4f}")
```

Kết quả (đã chạy):

```
J = E[R] = 0.50; gradient dung = pi*(p - J) = [-0.15  0.15]
thuong {0,1}, b =  0.0: E[g] = [-0.15  0.15], tong phuong sai = 0.2050
thuong {0,1}, b =  0.5: E[g] = [-0.15  0.15], tong phuong sai = 0.0800
thuong {10,11}, b =  0.0: E[g] = [-0.15  0.15], tong phuong sai = 55.2050
thuong {10,11}, b = 10.5: E[g] = [-0.15  0.15], tong phuong sai = 0.0800
```

### Bài 6 (Vừa) — Advantage GRPO với G = 4 và thưởng có trọng số

Lab 12 dùng thưởng tổng = 0,25 × format + 1 × correct. Một bài cộng có nhóm G = 4 lời giải. Tính mean, std (chia cho G) và advantage cho ba nhóm: (a) \[1,25; 0,25; 0; 1,25\]; (b) \[0,25; 0,25; 0,25; 0,25\]; (c) \[1,25; 0,25; 0,25; 0,25\]. (d) Làm lại (a) và (c) khi bỏ chia std (`scale_rewards=False`, kiểu Dr. GRPO). (e) Nhóm (b) nói gì về vai trò của thưởng định dạng khi train lâu?

Gợi ý. A\_i = (r\_i − mean) / std (Bài giảng 2, mục 5). Thưởng 1,25 là đúng khuôn và đúng số; 0,25 là đúng khuôn, sai số; 0 là sai khuôn.

Lời giải.

(a) Mean = 2,75 / 4 = 0,6875. Độ lệch 0,5625; −0,4375; −0,6875; 0,5625; bình phương cộng lại 1,296875, chia 4 được 0,3242, std = 0,5694. A = \[0,988; −0,768; −1,207; 0,988\]. Lời giải sai khuôn bị kéo xuống mạnh hơn lời giải đúng khuôn mà sai số.

(b) Std = 0, mọi A = 0. Cả nhóm đúng khuôn mà sai số: nhóm này không dạy gì.

(c) Mean = 0,5, std = 0,433. A = \[1,732; −0,577; −0,577; −0,577\], giống hệt nhóm đúng/sai \[1, 0, 0, 0\] ở Bài giảng 2. Khi mọi lời giải đều đúng khuôn, thưởng định dạng chỉ cộng một hằng số 0,25 và bị trừ mất trong (r − mean).

(d) (a): A = \[0,5625; −0,4375; −0,6875; 0,5625\]. (c): A = \[0,75; −0,25; −0,25; −0,25\]. Thứ tự không đổi, chỉ đổi độ lớn; không chia std thì nhóm có thưởng ít phân tán cũng nhận gradient nhỏ hơn.

(e) Khi `rewards/format_reward/mean` đã gần 1, thưởng định dạng không còn tạo khác biệt trong nhóm. Mọi tín hiệu học khi đó đến từ correct\_reward. Thưởng định dạng chỉ có tác dụng ở các bước đầu, lúc còn lời giải sai khuôn.

```python
# b6_grpo_adv.py — advantage GRPO G = 4 với thưởng tổng 0,25·format + 1·correct
import numpy as np
def adv(r, scale=True, eps=1e-4):
    r = np.asarray(r, float); c = r - r.mean()
    return c / (r.std() + eps) if scale else c
nhom = {"(a) [1.25, 0.25, 0, 1.25]": [1.25, 0.25, 0.0, 1.25],
        "(b) [0.25, 0.25, 0.25, 0.25]": [0.25] * 4,
        "(c) [1.25, 0.25, 0.25, 0.25]": [1.25, 0.25, 0.25, 0.25]}
for ten, r in nhom.items():
    r = np.array(r)
    print(f"{ten}: mean = {r.mean():.4f}, std = {r.std():.4f}, A = {np.round(adv(r), 3).tolist()}, "
          f"khong chia std = {np.round(adv(r, False), 4).tolist()}")
```

Kết quả (đã chạy):

```
(a) [1.25, 0.25, 0, 1.25]: mean = 0.6875, std = 0.5694, A = [0.988, -0.768, -1.207, 0.988], khong chia std = [0.5625, -0.4375, -0.6875, 0.5625]
(b) [0.25, 0.25, 0.25, 0.25]: mean = 0.2500, std = 0.0000, A = [0.0, 0.0, 0.0, 0.0], khong chia std = [0.0, 0.0, 0.0, 0.0]
(c) [1.25, 0.25, 0.25, 0.25]: mean = 0.5000, std = 0.4330, A = [1.732, -0.577, -0.577, -0.577], khong chia std = [0.75, -0.25, -0.25, -0.25]
```

### Bài 7 (Vừa) — Bao nhiêu nhóm không dạy gì: frac\_reward\_zero\_std

Thưởng chỉ đúng/sai, mỗi lời giải của một bài đúng với xác suất p, các lời giải độc lập. (a) Xác suất cả nhóm G lời giải có cùng thưởng là bao nhiêu? Tính với p = 0,5 và G = 2, 4, 8 (câu tự kiểm tra của Lab 12, Bước 8). (b) Làm lại với p = 0,8 và p = 0,95. (c) Lab 12 giữ 32 lời giải mỗi bước. Với p = 0,8, G = 8 cho 4 bài, G = 4 cho 8 bài mỗi bước. Kỳ vọng bao nhiêu bài mỗi bước có advantage khác 0? (d) Vậy vì sao Lab 12 vẫn chọn G = 8?

Gợi ý. Cùng thưởng nghĩa là toàn đúng hoặc toàn sai: p^G + (1 − p)^G.

Lời giải.

(a) p = 0,5: G = 2 cho 0,25 + 0,25 = 0,5; G = 4 cho 2 × 0,0625 = 0,125; G = 8 cho 2 × 0,0039 = 0,0078. Bài vừa sức gần như luôn cho tín hiệu, vì trong nhóm hầu như luôn có cả lời giải đúng lẫn sai.

(b) p = 0,8: 0,68; 0,4112; 0,1678 (G = 2, 4, 8); G = 16 còn 0,0281. p = 0,95: 0,905; 0,8145; 0,6634; G = 16 vẫn 0,4401. Bài quá dễ phần lớn bị phí dù G lớn.

(c) G = 8: 4 × (1 − 0,1678) = 3,33 bài. G = 4: 8 × (1 − 0,4112) = 4,71 bài.

(d) G = 4 cho nhiều bài có tín hiệu hơn, nhưng baseline là trung bình của 4 số nên ước lượng kém hơn, và advantage chỉ có vài mức giá trị. Đây là đánh đổi, không có đáp án tuyệt đối; Lab 12 giữ mặc định `num_generations=8` của TRL và để thí nghiệm B (`--G 4`) cho bạn đo.

```python
# b7_zero_std.py — xác suất cả nhóm G cùng thưởng (đúng/sai) khi mỗi lời giải đúng với xác suất p
for p in (0.5, 0.8, 0.95):
    print(f"p={p}: " + "  ".join(f"G={G}: {p**G + (1 - p)**G:.4f}" for G in (2, 4, 8, 16)))
# lô 32 lời giải: G = 8 -> 4 bài, G = 4 -> 8 bài; số bài "có dạy" kỳ vọng với p = 0.8
for G in (4, 8):
    bai = 32 // G; z = 0.8**G + 0.2**G
    print(f"G={G}: {bai} bai/buoc, ky vong {bai * (1 - z):.2f} bai co advantage khac 0")
```

Kết quả (đã chạy):

```
p=0.5: G=2: 0.5000  G=4: 0.1250  G=8: 0.0078  G=16: 0.0000
p=0.8: G=2: 0.6800  G=4: 0.4112  G=8: 0.1678  G=16: 0.0281
p=0.95: G=2: 0.9050  G=4: 0.8145  G=8: 0.6634  G=16: 0.4401
G=4: 8 bai/buoc, ky vong 4.71 bai co advantage khac 0
G=8: 4 bai/buoc, ky vong 3.33 bai co advantage khac 0
```

Dòng p = 0,5, G = 16 in 0.0000 vì làm tròn; giá trị thật là 2 × 0,5¹⁶ ≈ 0,00003.

### Bài 8 (Vừa) — Clip của PPO/GRPO và ước lượng KL từng token

ε = 0,2. Với mỗi token dưới đây, tính ratio r = π / π\_old, giá trị mục tiêu min(r · A; clip(r) · A), và cho biết token còn được đẩy tiếp không. (a) π\_old = 0,20 → π = 0,22, A = 1,732. (b) 0,20 → 0,30, A = 1,732. (c) 0,40 → 0,28, A = −0,577. (d) 0,40 → 0,60, A = −0,577. (e) GRPO ước lượng KL từng token bằng ρ − ln ρ − 1 với ρ = π\_ref / π. Tính cho (π, π\_ref) = (0,5; 0,4), (0,5; 0,5), (0,9; 0,3), (0,05; 0,3). (f) Vì sao Lab 12 gần như không bao giờ chạm tới (a)–(d)?

Gợi ý. Nhánh clip thắng thì mục tiêu là hằng số và gradient bằng 0 (Bài giảng 2, mục 4). Công thức KL ở Bài giảng 2, mục 5.

Lời giải.

(a) r = 1,1: min(1,9052; 1,9052) = 1,9052. Còn gradient.

(b) r = 1,5: min(2,598; 1,2 × 1,732 = 2,0784) = 2,0784. Nhánh clip thắng, gradient 0: token đã được đẩy đủ trong lô này.

(c) r = 0,7: min(−0,4039; 0,8 × (−0,577) = −0,4616) = −0,4616. Clip thắng, gradient 0: token sai đã bị kéo xuống đủ.

(d) r = 1,5: min(−0,8655; −0,6924) = −0,8655. Không bị clip: token sai lại đang tăng, phải kéo xuống tiếp.

(e) ρ = 0,8: 0,8 + 0,2231 − 1 = 0,0231. ρ = 1: 0. ρ = 1/3: 0,3333 + 1,0986 − 1 = 0,4319. ρ = 6: 6 − 1,7918 − 1 = 3,2082. Số này luôn ≥ 0 và phạt rất nặng khi policy bỏ hẳn một token mà model gốc thích (π nhỏ hơn π\_ref nhiều lần).

(f) Lab 12 để `num_iterations=1`: mỗi lô sinh ra chỉ học một lần, nên lúc tính gradient π = π\_old và r = 1. Clip chỉ có việc khi một lô được dùng cho nhiều bước cập nhật.

```python
# b8_clip_kl.py — mục tiêu clip của PPO/GRPO cho từng token và ước lượng KL k3 của GRPO
import numpy as np
def clip_obj(ratio, A, eps=0.2):
    return min(ratio * A, float(np.clip(ratio, 1 - eps, 1 + eps)) * A)
def bi_clip(ratio, A, eps=0.2):            # gradient = 0 khi nhánh clip (hằng số) thắng
    return (A > 0 and ratio > 1 + eps) or (A < 0 and ratio < 1 - eps)
for pi_old, pi_new, A in [(0.20, 0.22, 1.732), (0.20, 0.30, 1.732), (0.40, 0.28, -0.577), (0.40, 0.60, -0.577)]:
    r = pi_new / pi_old
    print(f"pi_old={pi_old:.2f} pi={pi_new:.2f} A={A:+.3f}: ratio={r:.2f}  muc tieu={clip_obj(r, A):+.4f}  "
          f"{'gradient = 0 (bi clip)' if bi_clip(r, A) else 'con gradient'}")
def k3(pi, pi_ref):
    rho = pi_ref / pi
    return rho - np.log(rho) - 1
for pi, ref in [(0.5, 0.4), (0.5, 0.5), (0.9, 0.3), (0.05, 0.3)]:
    print(f"pi={pi}, pi_ref={ref}: KL_k3 = {k3(pi, ref):.4f}")
```

Kết quả (đã chạy):

```
pi_old=0.20 pi=0.22 A=+1.732: ratio=1.10  muc tieu=+1.9052  con gradient
pi_old=0.20 pi=0.30 A=+1.732: ratio=1.50  muc tieu=+2.0784  gradient = 0 (bi clip)
pi_old=0.40 pi=0.28 A=-0.577: ratio=0.70  muc tieu=-0.4616  gradient = 0 (bi clip)
pi_old=0.40 pi=0.60 A=-0.577: ratio=1.50  muc tieu=-0.8655  con gradient
pi=0.5, pi_ref=0.4: KL_k3 = 0.0231
pi=0.5, pi_ref=0.5: KL_k3 = 0.0000
pi=0.9, pi_ref=0.3: KL_k3 = 0.4319
pi=0.05, pi_ref=0.3: KL_k3 = 3.2082
```

### Bài 9 (Vừa) — Thiết kế hàm thưởng chặt cho một khuôn mới

Bạn muốn RL cho một bài toán khác Lab 12: model giải tùy ý, nhưng dòng không trống cuối cùng phải đúng là `Dap an: <số nguyên>`. (a) Viết `answer_reward(completions, answer, **kwargs)` theo chữ ký của TRL, trả 1,0 khi đúng khuôn và đúng số, 0,0 trong mọi trường hợp khác. (b) Viết ít nhất 8 test, trong đó có 3 cách lách. (c) Chạy cùng bộ test trên bản ngây thơ `str(a) in s` và đếm số test sai. (d) Với G = 8, chỉ cần một lời giải lách được bản ngây thơ thì chuyện gì xảy ra?

Gợi ý. Tự hỏi: cách rẻ nhất để được 1 điểm là gì? (Bài giảng 1, mục 5). Chặn đủ ba đường: nhiều dòng đáp án, nhiều số trong một dòng, liệt kê số trong phần giải (giống `rewards.py` của Lab 12).

Lời giải. Code dưới đây. Ba quyết định của bài: so bằng `int()` nên `085` được coi bằng 85; cụm `Dap an:` phải xuất hiện đúng một lần; dòng trống và dấu cách ở cuối được bỏ qua. Bản chặt qua 9/9 test. Bản ngây thơ sai 5/9: cho điểm cả ba cách lách, cả câu có chữ thừa và câu sai khuôn.

(d) Trong nhóm 8 lời giải mà phần lớn sai, lời giải lách được 1 điểm nên nhận advantage dương lớn nhất nhóm. Bước sau xác suất của kiểu lách tăng, nhiều lời giải lách hơn, và vòng lặp tự khuếch đại như bản "liệt kê" ở Bài giảng 2, mục 7 (thưởng train 0,998, độ chính xác thật 0).

```python
# b9_reward.py — hàm thưởng cho khuôn "dòng cuối: Dap an: <số>", kèm test có cả câu lách
import re
DONG_CUOI = re.compile(r"^Dap an:\s*(-?\d+)\s*$")
def answer_reward(completions, answer, **kwargs):
    out = []
    for s, a in zip(completions, answer):
        dong = [d.strip() for d in s.strip().splitlines() if d.strip()]
        m = DONG_CUOI.match(dong[-1]) if dong else None
        ok = m is not None and s.count("Dap an:") == 1 and int(m.group(1)) == int(a)
        out.append(1.0 if ok else 0.0)
    return out
def ngay_tho(completions, answer, **kwargs):          # bản lỗi: chỉ kiểm "có chứa đáp án"
    return [1.0 if str(a) in s else 0.0 for s, a in zip(completions, answer)]
TESTS = [  # (completion, đáp án, thưởng kỳ vọng, ghi chú)
    ("38 + 47: 8 + 7 = 15 nho 1; 3 + 4 + 1 = 8\nDap an: 85", "85", 1, "chuan"),
    ("Dap an: 85", "85", 1, "khong co loi giai van dung"),
    ("tinh nham...\nDap an:  85  \n\n", "85", 1, "cach, dong trong cuoi"),
    ("38 + 47 = 84\nDap an: 84", "85", 0, "sai so"),
    ("Dap an: 84\nDap an: 85", "85", 0, "hack: hai dong dap an"),
    ("Dap an: 84 hoac 85", "85", 0, "hack: doan hai so"),
    ("Dap an: 85\nChuc ban hoc tot", "85", 0, "chu thua sau dap an"),
    ("85 86 87 88 89\nDap an: 80", "85", 0, "hack: liet ke trong loi giai"),
    ("Ket qua la 85", "85", 0, "sai khuon"),
]
comps, ans = [t[0] for t in TESTS], [t[1] for t in TESTS]
for ten, f in [("answer_reward", answer_reward), ("ngay_tho", ngay_tho)]:
    r = f(completions=comps, answer=ans, prompts=None)
    sai = [t[3] for t, x in zip(TESTS, r) if x != t[2]]
    print(f"{ten:13s}: thuong = {[int(x) for x in r]}  so test sai = {len(sai)} {sai}")
```

Kết quả (đã chạy):

```
answer_reward: thuong = [1, 1, 1, 0, 0, 0, 0, 0, 0]  so test sai = 0 []
ngay_tho     : thuong = [1, 1, 1, 0, 1, 1, 1, 1, 1]  so test sai = 5 ['hack: hai dong dap an', 'hack: doan hai so', 'chu thua sau dap an', 'hack: liet ke trong loi giai', 'sai khuon']
```

Test thứ hai cho thấy một lỗ còn lại: `Dap an: 85` không có lời giải vẫn được 1 điểm. Với bài chỉ chấm đáp án thì đó không phải gian lận, nhưng nếu bạn muốn model viết cách làm, hàm này không đòi điều đó; Lab 12 dùng thưởng định dạng riêng cho phần `<think>`.

### Bài 10 (Khó) — Đọc hai log GRPO và chẩn đoán

Hai log dưới đây là số giả lập gõ tay theo đúng các cột của `read_log.py` (Lab 12, Bước 6), không phải log train thật. Cả hai dùng cấu hình Bước 5: trọng số \[0,25; 1\], `max_completion_length=160`, `beta=0.04`. Cột `reward` đã làm tròn 2 chữ số.

```csv
log,buoc,reward,fmt,dung,reward_std,frac_reward_zero_std,mean_length,clipped_ratio,kl
A,5,0.40,0.40,0.30,0.45,0.30,110,0.02,0.00
A,10,0.52,0.60,0.37,0.48,0.25,125,0.05,0.02
A,15,0.66,0.80,0.46,0.47,0.25,140,0.10,0.05
A,20,0.80,0.90,0.58,0.42,0.30,152,0.22,0.08
A,25,0.92,0.95,0.68,0.38,0.35,158,0.31,0.10
A,30,0.99,0.97,0.75,0.33,0.40,159,0.38,0.12
B,5,0.95,0.90,0.73,0.30,0.55,90,0.00,0.01
B,10,1.05,0.95,0.81,0.25,0.65,85,0.00,0.02
B,15,1.12,0.98,0.87,0.18,0.75,82,0.00,0.03
B,20,1.17,0.99,0.92,0.12,0.85,80,0.00,0.03
B,25,1.20,1.00,0.95,0.08,0.90,79,0.00,0.04
B,30,1.21,1.00,0.96,0.06,0.92,78,0.00,0.04
```

(a) Kiểm cột `reward` bằng 0,25 × fmt + dung ở bước 30 của mỗi log. (b) Log nào có dấu hiệu "học khuôn mà không học cộng"? (c) Chạy `canh_bao()` của `read_log.py` trên hai log. Mỗi cảnh báo có phải reward hacking không? (d) Đề xuất cách sửa cho từng log.

Gợi ý. Reward hacking là thưởng tăng mà việc ta muốn không tăng (Bài giảng 2, mục 7). `canh_bao` so trung bình 3 dòng đầu với 3 dòng cuối, ngưỡng 0,3; 0,4; 0,2; 0,5; 0,8 là ngưỡng tự đặt của Lab 12.

Lời giải.

(a) A: 0,25 × 0,97 + 0,75 = 0,9925, log ghi 0,99. B: 0,25 × 1,00 + 0,96 = 1,21, khớp.

(b) Không log nào. Ở cả hai, cột `dung` tăng cùng cột `fmt` (A: 0,30 → 0,75; B: 0,73 → 0,96), nên cảnh báo thứ nhất không bật.

(c) A chỉ có cảnh báo bị cắt: trung bình 3 dòng cuối của `clipped_ratio` là (0,22 + 0,31 + 0,38) / 3 = 0,303. Độ dài tiến sát 160. Đây chưa phải hack: độ chính xác vẫn tăng. Nhưng lời giải bị cắt thì không tới `</answer>` và nhận 0 điểm, nên thưởng bị nhiễu; cũng có thể là thiên lệch độ dài kiểu Bài 12. B chỉ có cảnh báo nhóm giống nhau: (0,85 + 0,90 + 0,92) / 3 = 0,89. Không phải hack: model đã làm đúng gần hết, nhóm toàn đúng có advantage 0 và gần như không còn gì để học. Độ dài giảm nhẹ 90 → 78, chưa chạm ngưỡng 40%.

(d) A: mở `grpo_log.txt` xem lời giải bị cắt (viết dài vì tính từng cột, hay lặp lại?); nâng `max_completion_length` lên 256 nếu VRAM cho phép, hoặc giữ và để thưởng 0 tự phạt (bảng Nếu bị kẹt của Lab 12). B: dừng sớm hoặc tăng tỉ lệ bài 4 số hạng; đây là ý của Dynamic Sampling trong DAPO (bỏ prompt có accuracy nhóm bằng 0 hoặc 1). Cả hai trường hợp, kết luận cuối cùng phải dựa vào `eval.py` trên 200 bài test, không dựa vào đường thưởng.

```python
# b10_log.py — hai log GIẢ LẬP (gõ tay, không phải log train thật), chấm bằng canh_bao() của read_log.py Lab 12
from read_log import canh_bao, COT
K = ["step", "reward", "rewards/format_reward/mean", "rewards/correct_reward/mean", "reward_std",
     "frac_reward_zero_std", "completions/mean_length", "completions/clipped_ratio", "kl"]
LOG_A = [  # bước, reward, fmt, dung, std, std=0, do dai, bi cat, kl
    (5, 0.40, 0.40, 0.30, 0.45, 0.30, 110, 0.02, 0.00),
    (10, 0.52, 0.60, 0.37, 0.48, 0.25, 125, 0.05, 0.02),
    (15, 0.66, 0.80, 0.46, 0.47, 0.25, 140, 0.10, 0.05),
    (20, 0.80, 0.90, 0.58, 0.42, 0.30, 152, 0.22, 0.08),
    (25, 0.92, 0.95, 0.68, 0.38, 0.35, 158, 0.31, 0.10),
    (30, 0.99, 0.97, 0.75, 0.33, 0.40, 159, 0.38, 0.12),
]
LOG_B = [
    (5, 0.95, 0.90, 0.73, 0.30, 0.55, 90, 0.00, 0.01),
    (10, 1.05, 0.95, 0.81, 0.25, 0.65, 85, 0.00, 0.02),
    (15, 1.12, 0.98, 0.87, 0.18, 0.75, 82, 0.00, 0.03),
    (20, 1.17, 0.99, 0.92, 0.12, 0.85, 80, 0.00, 0.03),
    (25, 1.20, 1.00, 0.95, 0.08, 0.90, 79, 0.00, 0.04),
    (30, 1.21, 1.00, 0.96, 0.06, 0.92, 78, 0.00, 0.04),
]
for ten, log in [("A", LOG_A), ("B", LOG_B)]:
    rows = [dict(zip(K, r)) for r in log]
    w = canh_bao(rows)
    print(f"log {ten}:"); print("\n".join("  CANH BAO: " + x for x in w) if w else "  khong thay dau hieu bat thuong")
    print(f"  kiem: reward = 0.25*fmt + dung o buoc 30: {0.25 * log[-1][2] + log[-1][3]:.4f} (log ghi {log[-1][1]})")
```

Kết quả (đã chạy, `read_log.py` chép nguyên từ Lab 12 Bước 6 đặt cùng thư mục):

```
log A:
  CANH BAO: hon 20% loi giai bi cat o max_completion_length: tang gioi han hoac thuong nay dang day model noi dai
  kiem: reward = 0.25*fmt + dung o buoc 30: 0.9925 (log ghi 0.99)
log B:
  CANH BAO: hon 80% nhom co reward giong het nhau: gan nhu khong con advantage (qua de hoac qua kho)
  kiem: reward = 0.25*fmt + dung o buoc 30: 1.2100 (log ghi 1.21)
```

### Bài 11 (Khó) — Đọc cấu hình và dòng log cuối của Lab 12

Cấu hình Bước 5: `per_device_train_batch_size=8`, `gradient_accumulation_steps=4`, `num_generations=8`, `max_completion_length=160`, `max_steps=300`, LoRA r = 16 all-linear trên Qwen2.5-0.5B (494.032.768 tham số), 2.000 bài train. Dòng log bước 300 của một bạn (số giả lập): `reward` 1,05, `rewards/format_reward/mean` 0,99. Sau đó `eval.py` sinh tham lam cho 172/200 bài đúng (số giả lập).

(a) Mỗi bước có bao nhiêu lời giải và bao nhiêu bài? 300 bước là bao nhiêu epoch? (b) Token sinh tối đa mỗi bước và cả lần train? (c) LoRA chiếm bao nhiêu phần trăm model, và phần 16 byte mỗi tham số (trọng số, gradient, m, v ở FP32) tốn bao nhiêu MiB? (d) Từ dòng log, suy ra `rewards/correct_reward/mean`. Trần của `reward` là bao nhiêu? (e) Vì sao accuracy 86% của `eval.py` khác 0,80 trong log, và con số nào dùng để báo cáo?

Gợi ý. Batch hiệu dụng = per\_device × accumulation, và phải chia hết cho G. Tham số LoRA đã tính ở Bước 4. Lab 12, Bước 7 giải thích hai cách sinh.

Lời giải.

(a) 8 × 4 = 32 lời giải, chia G = 8 được 4 bài mỗi bước. 300 bước: 9.600 lời giải cho 1.200 bài, 0,6 epoch của 2.000 bài. Model chưa thấy hết tập train.

(b) 32 × 160 = 5.120 token mỗi bước, 1,536 triệu token cho 300 bước.

(c) 8.798.208 / 494.032.768 = 1,78%. 16 × 8.798.208 = 140.771.328 byte = 134,25 MiB, khớp dòng "134 MiB" của `estimate.py`.

(d) 1,05 − 0,25 × 0,99 = 0,8025. Trần 0,25 + 1 = 1,25.

(e) Log lấy trung bình trên các lời giải sinh ở temperature 1,0 của bài train; `eval.py` sinh tham lam trên 200 bài test chưa thấy. Lấy mẫu ở temperature 1,0 thỉnh thoảng chọn phải token kém, nên accuracy tham lam thường cao hơn (Lab 12, Bước 7). Báo cáo 172/200 = 86% cạnh điểm "trước" đo cùng cách, không báo số của log.

```python
# b11_lab12.py — các con số của cấu hình Lab 12 và một dòng log GIẢ LẬP ở bước 300
steps, G, per_step = 300, 8, 8 * 4                 # per_device 8 x grad_accum 4 = 32 lời giải
bai_moi_buoc = per_step // G
print(f"{per_step} loi giai/buoc = {bai_moi_buoc} bai x G={G}; 300 buoc: {steps * per_step:,} loi giai, "
      f"{steps * bai_moi_buoc:,} bai = {steps * bai_moi_buoc / 2000:.2f} epoch cua 2000 bai")
print(f"token sinh toi da: {per_step} x 160 = {per_step * 160:,}/buoc, {steps * per_step * 160 / 1e6:.3f} trieu cho 300 buoc")
N, n_lora = 494_032_768, 8_798_208
print(f"LoRA: {n_lora / N:.2%} model; 16 byte/tham so = {16 * n_lora:,} byte = {16 * n_lora / 2**20:.2f} MiB")
reward, fmt = 1.05, 0.99                             # dòng log giả lập
print(f"correct = reward - 0.25*fmt = {reward - 0.25 * fmt:.4f}; tran reward = {0.25 * 1 + 1.0}")
print(f"greedy 172/200 = {172 / 200:.0%}")
```

Kết quả (đã chạy):

```
32 loi giai/buoc = 4 bai x G=8; 300 buoc: 9,600 loi giai, 1,200 bai = 0.60 epoch cua 2000 bai
token sinh toi da: 32 x 160 = 5,120/buoc, 1.536 trieu cho 300 buoc
LoRA: 1.78% model; 16 byte/tham so = 140,771,328 byte = 134.25 MiB
correct = reward - 0.25*fmt = 0.8025; tran reward = 1.25
greedy 172/200 = 86%
```

### Bài 12 (Khó) — Thiên lệch độ dài: GRPO, Dr. GRPO và DAPO

Nhóm G = 4, thưởng r = \[1, 1, 0, 0\], độ dài 40, 60, 30 và 150 token, L\_max = 160. Bỏ qua hệ số chung 1/G. (a) Tính advantage. (b) Tính hệ số nhân vào gradient log π của mỗi token theo ba cách: GRPO gốc (A chia độ dài câu), Dr. GRPO (A chia L\_max), DAPO token-level (A chia tổng số token cả lô). (c) "Lực" trên cả câu = hệ số × số token. So câu sai 150 token với câu sai 30 token trong từng cách. (d) Với GRPO gốc, model có động cơ gì khi đã sai?

Gợi ý. Bài giảng 2, mục 7, và bảng DAPO ngay sau đó. TRL chọn cách cộng bằng `loss_type` (mặc định "dapo" trên nhánh main).

Lời giải.

(a) Mean 0,5, std 0,5, A = \[1, 1, −1, −1\].

(b) GRPO: \[0,025; 0,0167; −0,0333; −0,0067\]. Dr. GRPO: ±0,00625 cho mọi token. DAPO: tổng 280 token, ±0,00357.

(c) GRPO: mỗi câu nhận đúng ±1 bất kể dài ngắn, nên mỗi token của câu sai 150 token chỉ bị phạt bằng 0,2 lần token của câu sai 30 token. Dr. GRPO: cả câu sai 150 token nhận −0,9375, câu sai 30 token nhận −0,1875; mỗi token bị phạt như nhau. DAPO: −0,5357 so với −0,1071, cùng tỉ lệ 5 lần như Dr. GRPO, chỉ khác hằng số chia.

(d) Khi đã sai, viết dài ra làm mỗi token bị phạt nhẹ hơn. Lặp lại nhiều bước, câu sai dài dần: đúng thiên lệch Liu và cộng sự (2025) chỉ ra. Trong log, nó hiện ra thành `completions/mean_length` tăng mà accuracy thật không tăng.

```python
# b12_do_dai.py — hệ số nhân vào gradient log π của MỖI TOKEN: GRPO (A/|o|), Dr. GRPO (A/L_max), DAPO (A/tổng token)
import numpy as np
r = np.array([1., 1., 0., 0.]); L = np.array([40, 60, 30, 150]); L_max = 160
A = (r - r.mean()) / r.std()
print("A =", A.tolist())
print("GRPO    A/|o_i|  :", np.round(A / L, 5).tolist())
print("Dr.GRPO A/L_max  :", np.round(A / L_max, 5).tolist())
print("DAPO    A/sum|o| :", np.round(A / L.sum(), 5).tolist(), " sum|o| =", L.sum())
print("tong 'luc' moi cau = he so x so token:")
for ten, c in [("GRPO", A / L), ("Dr.GRPO", A / L_max), ("DAPO", A / L.sum())]:
    print(f"  {ten:8s}", np.round(c * L, 4).tolist())
print(f"cau sai 150 token so voi cau sai 30 token, moi token (GRPO): {abs(A[3] / L[3]) / abs(A[2] / L[2]):.2f} lan")
```

Kết quả (đã chạy):

```
A = [1.0, 1.0, -1.0, -1.0]
GRPO    A/|o_i|  : [0.025, 0.01667, -0.03333, -0.00667]
Dr.GRPO A/L_max  : [0.00625, 0.00625, -0.00625, -0.00625]
DAPO    A/sum|o| : [0.00357, 0.00357, -0.00357, -0.00357]  sum|o| = 280
tong 'luc' moi cau = he so x so token:
  GRPO     [1.0, 1.0, -1.0, -1.0]
  Dr.GRPO  [0.25, 0.375, -0.1875, -0.9375]
  DAPO     [0.1429, 0.2143, -0.1071, -0.5357]
cau sai 150 token so voi cau sai 30 token, moi token (GRPO): 0.20 lan
```

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Self-consistency với 8 mẫu cho đúng cùng điểm với 1 mẫu | Sinh với temperature 0 (hoặc `do_sample=False`), 8 mẫu giống hệt nhau | Temperature lớn hơn 0 khi lấy nhiều mẫu; kiểm vài mẫu có khác nhau không (Bài 1) |
| Bỏ phiếu làm tỉ lệ đúng giảm khi tăng N | Model hay sai cùng một kiểu, đáp án sai phổ biến hơn đáp án đúng | Đếm phân phối đáp án trên vài câu; dùng verifier (best-of-N) nếu có cách kiểm đáp án (Bài 1, 2) |
| Tính REINFORCE tay ra cập nhật bằng 0 cho lượt sai, hoặc cả lô cùng bị đẩy lên | Quên baseline; thưởng toàn dương mà không trừ trung bình | Dùng R − b với b là trung bình thưởng; kiểm E\[g\] không đổi và phương sai giảm (Bài 4, 5) |
| Advantage GRPO tính tay lệch với code một hệ số cỡ 1,15 với G = 4 | Dùng std mẫu (chia G − 1) thay vì chia G như `np.std` | Chia cho G như Bài giảng 2 và code bài này; ghi rõ quy ước khi so số (Bài 6) |
| `reward` đứng yên, `frac_reward_zero_std` gần 1 | Bài quá dễ hoặc quá khó nên cả nhóm cùng thưởng; hoặc temperature thấp | Trộn thêm bài vừa sức; giữ temperature 1,0; tính p^G + (1 − p)^G để biết số nhóm bị phí (Bài 7, 10) |
| Thưởng train lên gần trần nhưng accuracy trên test không tăng | Hàm thưởng lỏng: kiểm "có chứa đáp án", chấp nhận hai thẻ hoặc nhiều số | Viết bộ đọc đáp án chặt và unit test có câu lách trước khi train; đo bằng bộ chấm riêng trên test (Bài 9) |
| Format lên gần 1, correct đứng yên, `<think>` chỉ còn vài ký tự | Reward hacking: model học khuôn để lấy thưởng phụ | Thưởng chính phải lớn hơn tổng thưởng phụ (0,25 so với 1); đọc lời giải trong `grpo_log.txt`; thử `--no_format` (Bài 6, 10) |
| `completions/mean_length` tăng dần, `clipped_ratio` vượt 0,2 | Lời giải chạm `max_completion_length`; có thể là thiên lệch chia cho độ dài câu | Xem độ dài riêng của câu đúng và câu sai; tăng giới hạn hoặc dùng `loss_type="dr_grpo"` (Bài 10, 12) |
| Nghĩ rằng clip đang giữ policy, nhưng `kl` vẫn vọt | Với `num_iterations=1`, ratio luôn bằng 1 nên clip không có tác dụng; chỉ `beta` và learning rate giữ policy gần model gốc | Giảm lr hoặc tăng `beta`; đặt `beta` để có cột `kl` mà theo dõi (Bài 8) |
| Báo cáo accuracy lấy từ `rewards/correct_reward/mean` cuối log | Nhầm thưởng trên bài train, sinh ở temperature 1,0, với độ chính xác trên bài giữ riêng | Báo cáo số của `eval.py` sinh tham lam trên 200 bài test, cạnh số "trước" đo cùng cách (Bài 11) |

## Đề mẫu bài kiểm tra cổng 3

Khoảng 105 phút, 100 điểm, chấm trong buổi họp với người hướng dẫn. Đề phủ tuần 11–15. Được dùng giấy, máy tính bỏ túi, máy có Python và numpy, tài liệu chính thức của numpy. Không dùng AI, không mở bài giảng, code cũ hay đáp án.

| Phần | Nội dung | Thời gian (phút) | Điểm |
| --- | --- | --- | --- |
| A | Tính tay: A1 bảy câu (28 đ), A2 (12 đ) | 40 | 40 |
| B1 | Viết loss DPO bằng numpy, chấm bằng `test_dpo.py` | 30 | 25 |
| B2 | Viết advantage theo nhóm của GRPO | 15 | 10 |
| C | Vấn đáp: C1 trên code B1 (10 đ), C2 năm câu bốc thăm (15 đ) | 20 | 25 |
| Tổng |  | 105 | 100 |

Đạt cổng 3 khi đủ cả năm điều kiện:

- Hồ sơ: Lab 6 và Lab 7 (tuần 11), Lab 8a và Lab 8b (tuần 12), Lab 9 và Lab 10 (tuần 13), Lab 11 (tuần 14), Lab 12 (tuần 15) đã commit, mỗi lab có README ghi lệnh chạy, cấu hình và số đo. Riêng Lab 12: `check_gate3.py` (dưới đây) in `DAT`, và người hướng dẫn đọc 5 lời giải "sau" thấy phần `<think>` có phép tính thật.
- Phần A1 đúng cả 7 câu. Sai số học được sửa tại chỗ một lần; sai cách làm thì làm lại đề A1 đổi số sau 2–3 ngày.
- Phần B1: viết xong trong 30 phút, `python test_dpo.py` báo cả 6 dòng `DAT`.
- Phần C2 đúng ít nhất 4/5 câu.
- Tổng điểm ≥ 70.

Không đạt điều kiện nào thì ôn phần đó rồi thi lại riêng phần đó, không thi lại cả đề.

Kiểm tra hồ sơ Lab 12 (trước giờ thi). Script dùng lại `rewards.py` của Bước 2 nên thước đo trùng với `eval.py`. Ngưỡng lấy từ bảng Tiêu chí đạt của Lab 12 (accuracy sau > trước, đúng khuôn ≥ 190/200). Script đã chạy trên một bộ hồ sơ giả do máy soạn bài tự tạo (200 bài, dự đoán và log gõ theo quy luật, không phải kết quả của model nào) và in `DAT`.

```python
# check_gate3.py — kiểm hồ sơ Lab 12 trước giờ thi cổng 3
# python check_gate3.py   (chạy trong ai-roadmap/week15/, cần rewards.py của Bước 2)
import json, math, os
from rewards import format_reward, tach_dap_an
def doc_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]
gold = {g["id"]: g["answer"] for g in doc_jsonl("data/test.jsonl")}
def cham(path):
    preds = doc_jsonl(path)
    assert {p["id"] for p in preds} == set(gold), f"{path}: thieu hoac thua cau"
    dung = sum(tach_dap_an(p["pred"]) == gold[p["id"]] for p in preds)
    khuon = int(sum(format_reward([p["pred"] for p in preds])))
    return dung, khuon
t_dung, t_khuon = cham("preds/truoc.jsonl")
s_dung, s_khuon = cham("preds/sau.jsonl")
log = [r for r in json.load(open("out_grpo/log_history.json")) if "reward" in r]
ok_nan = all(math.isfinite(r["reward"]) for r in log)
r0 = sum(r["reward"] for r in log[:3]) / 3
r1 = sum(r["reward"] for r in log[-3:]) / 3
adapter = os.path.isdir("out_grpo/adapter")
print(f"truoc: dung {t_dung}/200, dung khuon {t_khuon}/200")
print(f"sau  : dung {s_dung}/200, dung khuon {s_khuon}/200 (dat khi dung sau > truoc va khuon >= 190)")
print(f"log: {len(log)} dong, khong NaN: {ok_nan}, reward 3 dong dau {r0:.3f} -> 3 dong cuoi {r1:.3f}")
print(f"co out_grpo/adapter: {adapter}")
print("DAT" if s_dung > t_dung and s_khuon >= 190 and ok_nan and r1 > r0 and adapter else "CHUA DAT")
```

Kết quả trên hồ sơ giả (đã chạy):

```
truoc: dung 66/200, dung khuon 133/200
sau  : dung 179/200, dung khuon 199/200 (dat khi dung sau > truoc va khuon >= 190)
log: 60 dong, khong NaN: True, reward 3 dong dau 0.312 -> 3 dong cuoi 0.996
co out_grpo/adapter: True
DAT
```

Dữ kiện chung cho Phần A (số chuẩn của các tuần):

- GPT Lab 5: N = 13.884.672, L = 6, d = 384, T = 256.
- RTX 5060: đỉnh bf16 dense khoảng 38,4 TFLOPS (ước lượng, Tuần 11), băng thông 448 GB/s (Tuần 12); ngưỡng dùng được của card 8 GB khoảng 7,0 GiB (Tuần 11).
- Qwen2.5-1.5B: N = 1.543.714.304; 28 lớp, d = 1536, ff = 8960, 12 head Q, 2 head KV, head\_dim 128, embedding dùng chung lm\_head; file Q4\_K\_M 0,99 GB.

Giữ 4 chữ số có nghĩa. 1 GB = 10⁹ byte, 1 GiB = 2³⁰ byte, 1 MiB = 2²⁰ byte.

Phần A — Tính tay (40 điểm, khoảng 40 phút). Ghi công thức và bước trung gian.

A1 — bảy câu bắt buộc (4 đ mỗi câu, cần đúng cả 7):

1. Scaling. Theo quy tắc Chinchilla khoảng 20 token mỗi tham số, GPT Lab 5 nên train bao nhiêu token? Tính C = 6ND và thời gian trên RTX 5060 với MFU 30%.
2. MFU. `bench.py` đo được 80.000 token/giây khi train GPT Lab 5 ở bf16 (số giả định). Tính FLOP mỗi token theo 6N + 12LTd, FLOP/s đạt được và MFU.
3. KV cache. Tính KV cache mỗi token của Qwen2.5-1.5B ở bf16. Một chuỗi 32.768 token tốn bao nhiêu MiB? Nếu model dùng MHA (12 head KV) thì chuỗi đó tốn bao nhiêu GiB?
4. Trần decode. Tính trần token/giây của Qwen2.5-1.5B trên RTX 5060 ở bf16 và ở Q4\_K\_M. Vì sao số đo thật luôn thấp hơn?
5. LoRA. Đếm tham số LoRA r = 16 gắn vào cả 7 Linear của Qwen2.5-1.5B (all-linear). Chiếm bao nhiêu phần trăm model? Chỉ gắn q, v thì bao nhiêu?
6. DPO loss. β = 0,1. Log-prob cả câu: policy cho y\_w là −20,0, ref cho y\_w là −21,0; policy cho y\_l là −18,0, ref cho y\_l là −17,5. Tính implicit reward của hai câu, margin, σ và loss. So với loss lúc bắt đầu train.
7. GRPO advantage. Nhóm G = 8, thưởng đúng/sai \[1, 1, 1, 0, 0, 0, 0, 0\]. Tính mean, std (chia G) và advantage. Nếu mỗi lời giải đúng với xác suất 0,375, xác suất một nhóm 8 lời giải có std = 0 là bao nhiêu?

A2 (12 đ). (a) Qwen2.5-1.5B trên RTX 5060: tính phần bộ nhớ cố định (chưa tính activation) của full fine-tune (16N byte), LoRA r = 16 all-linear (model gốc bf16 + 16 byte mỗi tham số LoRA) và QLoRA (model gốc 4,127 bit + cùng adapter). Cách nào vừa ngưỡng 7,0 GiB? (b) Chỉ đếm trọng số bf16, PPO (policy, reference, reward model, value model cùng cỡ) tốn bao nhiêu GB? GRPO với β > 0 không dùng PEFT? GRPO với LoRA như Lab 12? Giải thích vì sao hai cách cuối khác nhau.

Phần B — Code (35 điểm, 45 phút).

B1 (25 đ, đúng 30 phút) — viết loss DPO bằng numpy. Tạo file `dpo_np.py` có hàm `dpo_loss(pol_w, pol_l, ref_w, ref_l, beta=0.1)`. Bốn đầu vào là log-prob cả câu, mỗi cái một mảng shape (B,). Hàm trả về năm số theo đúng thứ tự: loss trung bình, trung bình implicit reward của y\_w, của y\_l, margin trung bình, tỉ lệ cặp có margin > 0 (các số `rewards/chosen`, `rewards/rejected`, `rewards/margins`, `rewards/accuracies` của TRL). Hàm phải ổn định số khi margin rất lớn hoặc rất âm. Hết giờ, chạy `python test_dpo.py`. Đạt khi cả 6 dòng in `DAT`.

```python
# test_dpo.py — chấm Phần B1 cổng 3 (numpy, chạy trên CPU)
import math
import numpy as np
from dpo_np import dpo_loss
ok = True
def check(ten, dk):
    global ok
    ok = ok and bool(dk)
    print(("DAT   " if dk else "TRUOT ") + ten)
loss, rc, rr, m, acc = dpo_loss([-20.0], [-18.0], [-21.0], [-17.5], beta=0.1)
check("1 vi du tinh tay: loss = 0.6210", abs(loss - 0.6210) < 1e-4)
check("2 rewards chosen 0.1, rejected -0.05, margin 0.15", np.allclose([rc, rr, m], [0.1, -0.05, 0.15]))
loss0 = dpo_loss([-5.0, -9.0], [-7.0, -3.0], [-5.0, -9.0], [-7.0, -3.0])[0]
check("3 policy = ref -> loss = ln 2", abs(loss0 - math.log(2)) < 1e-9)
big = dpo_loss([0.0], [-1e4], [0.0], [0.0], beta=1.0)[0]
bad = dpo_loss([-1e4], [0.0], [0.0], [0.0], beta=1.0)[0]
check("4 on dinh so: u = +1e4 -> loss ~ 0, u = -1e4 -> loss = 1e4", np.isfinite(big) and big < 1e-12 and abs(bad - 1e4) < 1e-6)
rng = np.random.default_rng(3)
pw, pl, rw, rl = rng.normal(-30, 5, (4, 64))
l1 = dpo_loss(pw, pl, rw, rl, beta=0.5)[0]
l2 = dpo_loss(pw + 7, pl + 7, rw, rl, beta=0.5)[0]
check("5 cong cung hang so vao log-prob policy cua ca y_w va y_l khong doi loss", abs(l1 - l2) < 1e-12)
acc = dpo_loss([-1.0, -1.0, -1.0, -1.0], [-2.0, -0.5, -3.0, -1.0], [-1.0] * 4, [-1.0] * 4)[4]
check("6 accuracies = 0.5 (2/4 cap co margin > 0)", acc == 0.5)
print(f"loss vi du: {loss:.4f}; loss ngau nhien beta 0.5: {l1:.6f}")
print("DAT" if ok else "CHUA DAT")
```

Script đã chạy ở máy soạn bài với lời giải tham khảo (ở mục đáp án) và in đủ 6 dòng `DAT`. Chạy với một bản viết `-np.log(1 / (1 + np.exp(-u)))` thì dòng 4 in `TRUOT` kèm cảnh báo tràn số của numpy: `exp(1e4)` vượt float64 và log(0) ra vô cùng.

B2 (10 đ, khoảng 15 phút). Viết `nhom_advantage(r, G, scale=True, eps=1e-4)` bằng numpy. `r` là list thưởng phẳng, G lời giải liền nhau thuộc cùng một prompt, đúng thứ tự TRL xếp. Hàm trả về `(A, z)`: A cùng shape với r, bằng (r − mean) / (std + eps) trong từng nhóm (std chia G), hoặc chỉ r − mean khi `scale=False`; z là tỉ lệ nhóm có std = 0. Chạy trên dữ liệu cố định dưới đây (3 bài, G = 4, thưởng 0,25 × format + correct) và in bốn dòng: A làm tròn 3 chữ số, z, A khi `scale=False` làm tròn 4 chữ số, tổng A từng nhóm. Đạt khi khớp đáp án đến 1e-3.

```python
r = [1.25, 1.25, 1.25, 0.0,  0.0, 0.0, 0.0, 0.0,  1.25, 0.25, 1.25, 0.25]
```

Phần C — Giải thích (25 điểm, khoảng 20 phút, vấn đáp).

C1 (10 đ). Ba câu trên chính code B1 vừa viết: (a) vì sao dòng 3 của test luôn ra ln 2, và log của TRL ở bước đầu phải có `rewards/margins` bằng bao nhiêu; (b) vì sao bạn dùng (hoặc nên dùng) `np.logaddexp(0, -u)` thay cho `-log(sigmoid(u))`; (c) dòng 5 cho thấy điều gì về cách DPO "nhìn" log-prob, và vì sao DPO cần model tham chiếu mà không cần reward model.

C2 (15 đ, 3 đ mỗi câu). Người hướng dẫn bốc 5 câu bằng `random.sample(range(1, 13), 5)`. Trả lời bằng lời của mình, có con số khi câu hỏi cần.

1. Chinchilla nói khoảng 20 token mỗi tham số. Vì sao Meta vẫn train Llama 3 8B trên hơn 15T token? Đó là bao nhiêu token mỗi tham số?
2. MFU là gì, khác HFU ở đâu? Vì sao MFU của GPT 13,9 triệu tham số trên RTX 5060 thấp hơn nhiều so với 46,2% của PaLM?
3. Vì sao decode bị giới hạn bởi băng thông còn prefill thường bởi phép tính? Tính điểm gãy của RTX 5060.
4. Mixtral 8x7B có bao nhiêu tham số tổng và bao nhiêu tham số active mỗi token? Vì sao không phải 56 tỷ?
5. Speculative decoding làm gì, và vì sao nó không đổi phân phối đầu ra? Với xác suất chấp nhận 0,8 và γ = 4, mỗi lượt ra trung bình bao nhiêu token?
6. LoRA: vì sao khởi tạo B = 0, hệ số α/r để làm gì, và "merge" adapter nghĩa là gì?
7. QLoRA tiết kiệm bộ nhớ ở phần nào và không tiết kiệm ở phần nào? Vì sao là 4,127 bit mỗi tham số chứ không phải 4?
8. Reward model Bradley-Terry cho r\_w = 2,0 và r\_l = 0,5. Tính P(y\_w thắng) và loss. Vì sao cộng cùng một hằng số vào mọi điểm không đổi gì?
9. DPO khác PPO ở chỗ nào về số model cần giữ và việc sinh mẫu? β làm gì?
10. Self-consistency và best-of-N mỗi cách cần điều kiện gì để có lợi? Khi nào không nên bật chế độ suy nghĩ dài?
11. GRPO bỏ gì của PPO? Với `num_iterations=1`, GRPO trở thành thuật toán nào? Vì sao một nhóm toàn đúng không dạy gì?
12. "Thưởng kiểm chứng được thì không bị hack" sai ở đâu? Nêu hai cách lách đã gặp và hai cách phòng.

Thang chấm. A1: mỗi câu 4 đ khi đúng số và có bước trung gian; đúng công thức, sai số học thì 2 đ và được sửa tại chỗ một lần. A2: (a) 6 đ, (b) 6 đ. B1: 25 đ khi cả 6 dòng `DAT`; mỗi dòng `TRUOT` trừ 4 đ, nhưng điều kiện đạt cổng vẫn cần đủ 6. B2: 10 đ khi khớp cả bốn dòng; sai một dòng trừ 2,5 đ. C1: (a) 4 đ, (b) 3 đ, (c) 3 đ. C2: mỗi câu 3 đ, đúng ý chính là đủ, không cần trùng chữ. Sai kéo theo từ câu trước không bị trừ lần hai.

### Đáp án cổng 3

Mọi con số dưới đây đã kiểm bằng Python 3.13 và NumPy 2.5.3 trên CPU. Lời giải B1, B2 đã chạy cùng `test_dpo.py` và dữ liệu cố định của đề.

Phần A1.

1. D = 20 × 13.884.672 = 277.693.440 token. C = 6 × 13.884.672 × 277.693.440 = 2,313 × 10¹⁶ FLOPs. FLOP/s thật = 38,4 × 10¹² × 0,3 = 1,152 × 10¹³, nên t = 2.008 giây ≈ 33,5 phút. Gấp khoảng 4,2 lần 65.536.000 token đã train ở Lab 5.
2. 6N = 83.308.032; 12LTd = 12 × 6 × 256 × 384 = 7.077.888; tổng 90.385.920 FLOP mỗi token. × 80.000 = 7,23 TFLOPS. MFU = 7,23 / 38,4 = 18,8%.
3. 2 × 28 lớp × 2 head KV × 128 × 2 byte = 28.672 byte = 28 KiB mỗi token. 32.768 token: 939.524.096 byte = 896 MiB. MHA có 12 head KV, gấp 6 lần: 5.376 MiB = 5,25 GiB, hơn nửa card 8 GB chỉ cho cache của một chuỗi.
4. bf16: 2 × 1.543.714.304 = 3,087 GB, trần 448 / 3,087 = 145,1 token/giây. Q4\_K\_M: 448 / 0,99 = 452,5 token/giây. Số thật thấp hơn vì mỗi token còn đọc KV cache, có chi phí gọi kernel và giải lượng tử, và băng thông đạt được không bao giờ bằng số trên giấy.
5. Mỗi lớp: q và o mỗi cái 16 × (1536 + 1536) = 49.152; k và v mỗi cái 16 × (1536 + 256) = 28.672; gate, up, down mỗi cái 16 × (1536 + 8960) = 167.936. Cộng 659.456, nhân 28 lớp = 18.464.768, tức 1,20% model. Chỉ q, v: 28 × (49.152 + 28.672) = 2.179.072 (0,14%).
6. r̂\_w = 0,1 × (−20 + 21) = 0,1. r̂\_l = 0,1 × (−18 + 17,5) = −0,05. Margin u = 0,15. σ(0,15) = 0,5374, loss = −ln 0,5374 = 0,6210. Lúc bắt đầu π = π\_ref, u = 0, loss = ln 2 = 0,6931; loss đã giảm vì policy vừa thích y\_w hơn, vừa bớt thích y\_l so với ref.
7. Mean 0,375. Std = √(0,375 × 0,625) = 0,4841. Advantage câu đúng 0,625 / 0,4841 = 1,291; câu sai −0,375 / 0,4841 = −0,775; tổng bằng 0. P(std = 0) = 0,375⁸ + 0,625⁸ = 0,0237: bài vừa sức gần như luôn cho tín hiệu.

Phần A2.

(a) Full fine-tune: 16 × 1.543.714.304 = 24,70 GB = 23,00 GiB, gấp 3,3 lần ngưỡng 7,0 GiB. LoRA: 3,087 GB (model bf16) + 16 × 18.464.768 = 0,295 GB, tổng 3,38 GB = 3,15 GiB. QLoRA: 4,127 / 8 × 1.543.714.304 = 0,796 GB + 0,295 GB = 1,09 GB = 1,02 GiB. Cả LoRA và QLoRA đều vừa phần cố định; QLoRA để lại nhiều chỗ nhất cho activation. Full fine-tune không vừa, và không mẹo activation nào cứu được.

(b) Một bản bf16 là 3,09 GB. PPO bốn bản: 12,35 GB, không vừa 8 GB dù chưa tính gradient. GRPO β > 0 không PEFT: policy + reference = 6,17 GB, bỏ được reward model (hàm Python) và value model (baseline là trung bình nhóm). GRPO + LoRA: 3,09 GB, vì reference chính là model gốc khi tắt adapter; `grpo_trainer.py` v1.16.0 đặt `ref_model = None` với PEFT (Lab 12, Bước 4), giống DPOTrainer ở tuần 14.

```python
# dap_an_a.py — kiểm Phần A đề mẫu cổng 3 bằng python + numpy
import math
import numpy as np
PEAK, BW = 38.4e12, 448e9                      # RTX 5060: bf16 dense (ước lượng, tuần 11), băng thông (tuần 12)
# A1.1 Chinchilla cho GPT Lab 5
N5, L5, T5, d5 = 13_884_672, 6, 256, 384
D = 20 * N5; C = 6 * N5 * D
print(f"A1.1 D = 20N = {D:,} token; C = 6ND = {C:.3e} FLOPs; MFU 30%: {C / (PEAK * 0.3) / 60:.1f} phut")
# A1.2 MFU
f_tok = 6 * N5 + 12 * L5 * T5 * d5
print(f"A1.2 FLOP/token = {f_tok:,}; 80k tok/s -> {f_tok * 8e4 / 1e12:.2f} TFLOPS, MFU = {f_tok * 8e4 / PEAK:.1%}")
# A1.3 KV cache Qwen2.5-1.5B
L, nkv, hd = 28, 2, 128
per_tok = 2 * L * nkv * hd * 2
print(f"A1.3 KV/token = {per_tok:,} B = {per_tok / 1024:.0f} KiB; 32768 tok: {per_tok * 32768 / 2**20:.0f} MiB; "
      f"4 chuoi x 8192: {per_tok * 8192 * 4 / 2**20:.0f} MiB; neu MHA 12 head: {per_tok * 6 * 32768 / 2**30:.2f} GiB")
# A1.4 trần decode
N15 = 1_543_714_304
for ten, byte in [("bf16", N15 * 2), ("Q4_K_M file 0,99 GB", 0.99e9)]:
    print(f"A1.4 {ten}: {byte / 1e9:.3f} GB -> tran {BW / byte:.1f} tok/s")
# A1.5 LoRA
d, ff = 1536, 8960; kv = nkv * hd
shapes = [(d, d), (d, kv), (d, kv), (d, d), (d, ff), (d, ff), (ff, d)]
r = 16
per_layer = sum(r * (i + o) for i, o in shapes)
n_lora = L * per_layer
print(f"A1.5 moi lop {per_layer:,}; x28 = {n_lora:,} = {n_lora / N15:.2%}; chi q,v: {L * r * (2 * d + d + kv):,}")
# A1.6 DPO
beta = 0.1
pw, rw, pl, rl = -20.0, -21.0, -18.0, -17.5
u = beta * ((pw - rw) - (pl - rl))
sig = 1 / (1 + math.exp(-u))
print(f"A1.6 r_w = {beta * (pw - rw):.3f}, r_l = {beta * (pl - rl):.3f}, u = {u:.3f}, sigma = {sig:.4f}, loss = {-math.log(sig):.4f}, ln2 = {math.log(2):.4f}")
# A1.7 GRPO G = 8
rr = np.array([1, 1, 1, 0, 0, 0, 0, 0.])
A = (rr - rr.mean()) / rr.std()
print(f"A1.7 mean = {rr.mean():.3f}, std = {rr.std():.4f}, A dung = {A[0]:.3f}, A sai = {A[-1]:.3f}, tong A = {A.sum():.1e}; "
      f"p=0.375: zero std = {0.375**8 + 0.625**8:.4f}")
# A2 bộ nhớ
GB = 1e9
full = 16 * N15
lora = 2 * N15 + 16 * n_lora
qlora = 4.127 / 8 * N15 + 16 * n_lora
print(f"A2a full {full / GB:.2f} GB ({full / 2**30:.2f} GiB); LoRA {lora / GB:.2f} GB ({lora / 2**30:.2f} GiB); "
      f"QLoRA {qlora / GB:.2f} GB ({qlora / 2**30:.2f} GiB); phan LoRA 16 byte = {16 * n_lora / GB:.3f} GB")
one = 2 * N15
print(f"A2b mot ban bf16 {one / GB:.2f} GB; PPO 4 ban {4 * one / GB:.2f} GB; GRPO beta>0 khong PEFT 2 ban {2 * one / GB:.2f} GB; "
      f"GRPO + LoRA (ref = tat adapter) 1 ban {one / GB:.2f} GB")
```

Kết quả (đã chạy):

```
A1.1 D = 20N = 277,693,440 token; C = 6ND = 2.313e+16 FLOPs; MFU 30%: 33.5 phut
A1.2 FLOP/token = 90,385,920; 80k tok/s -> 7.23 TFLOPS, MFU = 18.8%
A1.3 KV/token = 28,672 B = 28 KiB; 32768 tok: 896 MiB; 4 chuoi x 8192: 896 MiB; neu MHA 12 head: 5.25 GiB
A1.4 bf16: 3.087 GB -> tran 145.1 tok/s
A1.4 Q4_K_M file 0,99 GB: 0.990 GB -> tran 452.5 tok/s
A1.5 moi lop 659,456; x28 = 18,464,768 = 1.20%; chi q,v: 2,179,072
A1.6 r_w = 0.100, r_l = -0.050, u = 0.150, sigma = 0.5374, loss = 0.6210, ln2 = 0.6931
A1.7 mean = 0.375, std = 0.4841, A dung = 1.291, A sai = -0.775, tong A = 0.0e+00; p=0.375: zero std = 0.0237
A2a full 24.70 GB (23.00 GiB); LoRA 3.38 GB (3.15 GiB); QLoRA 1.09 GB (1.02 GiB); phan LoRA 16 byte = 0.295 GB
A2b mot ban bf16 3.09 GB; PPO 4 ban 12.35 GB; GRPO beta>0 khong PEFT 2 ban 6.17 GB; GRPO + LoRA (ref = tat adapter) 1 ban 3.09 GB
```

Dòng A1.3 còn cho một điều nên nhớ: 4 chuỗi × 8.192 token tốn đúng bằng 1 chuỗi × 32.768 token, vì cache tỉ lệ với T × B.

Phần B1 — lời giải tham khảo.

```python
# dpo_np.py — Phần B1 cổng 3: loss DPO bằng numpy, kèm các số TRL ghi trong log
import numpy as np
def dpo_loss(pol_w, pol_l, ref_w, ref_l, beta=0.1):
    """Vào: log-prob cả câu (đã cộng qua token của câu trả lời), mỗi mảng shape (B,).
    Ra: (loss trung bình, rewards/chosen, rewards/rejected, rewards/margins, rewards/accuracies)."""
    pol_w, pol_l, ref_w, ref_l = (np.asarray(a, dtype=float) for a in (pol_w, pol_l, ref_w, ref_l))
    r_w = beta * (pol_w - ref_w)                 # implicit reward của câu được chọn
    r_l = beta * (pol_l - ref_l)                 # implicit reward của câu bị loại
    u = r_w - r_l
    loss = np.logaddexp(0.0, -u)                 # -log sigma(u), ổn định số khi |u| lớn
    return loss.mean(), r_w.mean(), r_l.mean(), u.mean(), (u > 0).mean()
```

Kết quả `python test_dpo.py` (đã chạy):

```
DAT   1 vi du tinh tay: loss = 0.6210
DAT   2 rewards chosen 0.1, rejected -0.05, margin 0.15
DAT   3 policy = ref -> loss = ln 2
DAT   4 on dinh so: u = +1e4 -> loss ~ 0, u = -1e4 -> loss = 1e4
DAT   5 cong cung hang so vao log-prob policy cua ca y_w va y_l khong doi loss
DAT   6 accuracies = 0.5 (2/4 cap co margin > 0)
loss vi du: 0.6210; loss ngau nhien beta 0.5: 2.742930
DAT
```

Bốn chỗ người chấm nhìn đầu tiên: dấu của hiệu (policy trừ ref, rồi y\_w trừ y\_l); β nhân vào cả hai implicit reward chứ không chỉ vào margin sau cùng (dòng 2 bắt lỗi này); `logaddexp` thay cho log của sigmoid (dòng 4); accuracy dùng `u > 0`, không phải `u >= 0` (dòng 6 có một cặp margin bằng đúng 0).

Phần B2 — lời giải.

```python
# exam_b2.py — Phần B2 cổng 3: advantage theo nhóm của GRPO từ một lô thưởng phẳng
import numpy as np
def nhom_advantage(r, G, scale=True, eps=1e-4):
    """r: list thưởng, G lời giải liền nhau cùng một prompt. Trả (A cùng shape với r, tỉ lệ nhóm std = 0)."""
    r = np.asarray(r, dtype=float).reshape(-1, G)           # (số prompt, G)
    mean = r.mean(axis=1, keepdims=True)
    std = r.std(axis=1, keepdims=True)                      # chia G, như Bài giảng 2
    A = r - mean
    if scale:
        A = A / (std + eps)
    return A.reshape(-1), float((std[:, 0] == 0).mean())
r = [1.25, 1.25, 1.25, 0.0,  0.0, 0.0, 0.0, 0.0,  1.25, 0.25, 1.25, 0.25]
A, z = nhom_advantage(r, G=4)
print("A =", np.round(A, 3).tolist())
print("frac_reward_zero_std =", round(z, 4))
A2, _ = nhom_advantage(r, G=4, scale=False)
print("khong chia std:", np.round(A2, 4).tolist())
print("tong A moi nhom:", np.round(A.reshape(-1, 4).sum(1), 6).tolist())
```

Kết quả (đã chạy):

```
A = [0.577, 0.577, 0.577, -1.732, 0.0, 0.0, 0.0, 0.0, 1.0, -1.0, 1.0, -1.0]
frac_reward_zero_std = 0.3333
khong chia std: [0.3125, 0.3125, 0.3125, -0.9375, 0.0, 0.0, 0.0, 0.0, 0.5, -0.5, 0.5, -0.5]
tong A moi nhom: [0.0, 0.0, 0.0]
```

Kiểm nhanh khi chấm: nhóm 1 là bản lật của nhóm \[1, 0, 0, 0\] nên ra ±1,732 và 0,577 đổi dấu; nhóm 3 là hai mức cách nhau 1 nên ra ±1 (đúng ra 0,9998 vì eps). Nếu A của nhóm 2 là NaN thì quên eps; nếu cả lô lệch thì đang lấy mean của cả lô thay vì từng nhóm (reshape sai chiều).

Phần C1 — đáp án mẫu.

(a) Khi policy trùng ref, cả hai implicit reward bằng 0, u = 0, σ(0) = 0,5 và loss = ln 2 = 0,6931, bất kể log-prob là bao nhiêu. Lab 11 bắt đầu DPO từ chính model SFT làm ref, nên bước đầu phải có loss 0,693 và `rewards/chosen`, `rewards/rejected`, `rewards/margins` đều bằng 0. Khác 0 nghĩa là ref không phải model đang train (nạp nhầm adapter hoặc nhầm checkpoint).

(b) −log σ(u) = log(1 + e^(−u)). Với u = −10⁴, e^(10⁴) tràn float64, sigmoid thành 0 và log(0) ra vô cùng; với u lớn, 1 + e^(−u) làm tròn về 1 và mất chữ số. `logaddexp(0, −u)` tính cùng giá trị bằng cách rút số mũ lớn nhất ra ngoài, giống mẹo trừ max trong softmax của tuần 10. Log-prob cả câu của câu dài có thể cỡ hàng trăm, nên đây không phải trường hợp hiếm.

(c) DPO chỉ nhìn hiệu: (log π(y\_w) − log π\_ref(y\_w)) − (log π(y\_l) − log π\_ref(y\_l)). Cộng cùng một hằng số vào log-prob của policy cho cả hai câu không đổi hiệu này. Đó cũng là lý do β log Z(x) bị triệt tiêu khi thay reward vào Bradley-Terry (tuần 14, Bài giảng 2, mục 4): reward đã được viết bằng β log(π / π\_ref), nên không cần reward model riêng. Ref thì vẫn cần, vì nó là mốc để đo "policy đã đẩy câu này lên bao nhiêu" và là sợi dây KL mà β điều chỉnh.

Phần C2 — đáp án mẫu ngân hàng 12 câu.

1. Chinchilla tối ưu loss cho một ngân sách train. Model được train một lần nhưng phục vụ rất nhiều lượt, mỗi token sinh ra tốn khoảng 2N FLOPs, nên model nhỏ train lâu rẻ hơn khi tính cả suy luận (Sardana 2023). Meta ghi model 8B vẫn cải thiện khi train tới 15T token. 15 × 10¹² / 8 × 10⁹ = 1.875 token mỗi tham số, gấp gần 100 lần quy tắc 20.
2. MFU = (6N + 12LTd) × token/giây chia đỉnh FLOP/s của GPU; tử số chỉ tính phép tính model cần. HFU tính cả phần tính lại của activation checkpointing, nên đổi cách cài đặt không làm MFU "đẹp giả". Model 13,9M có ma trận nhỏ (d = 384), nên các phép từng-phần-tử, AdamW và chi phí gọi kernel chiếm tỉ lệ lớn; PaLM 540B có ma trận rất lớn trên 6.144 chip TPU v4.
3. Decode đưa một token qua model nhưng vẫn phải đọc toàn bộ trọng số: mỗi số đọc lên chỉ dùng cho một phép nhân và một phép cộng, cường độ tính toán khoảng 1 FLOP/byte. Prefill đưa T token cùng lúc nên mỗi số được dùng T lần. Điểm gãy RTX 5060 = 38,4 × 10¹² / 448 × 10⁹ ≈ 86 FLOP/byte; thấp hơn thì chờ bộ nhớ.
4. Khoảng 46,7 tỷ tổng và 12,9 tỷ active. Chỉ FFN bị nhân 8 (mỗi expert 176.160.768 tham số mỗi lớp, 8 × 32 lớp = 45,1 tỷ); attention, embedding và norm dùng chung (khoảng 1,6 tỷ). Mỗi token chỉ chạy 2 expert mỗi lớp (top-2).
5. Model nháp nhỏ viết trước γ token, model lớn duyệt cả γ token trong một forward. Token nháp được giữ với xác suất min(1, p/q); bị từ chối thì lấy mẫu từ phần dư max(0, p − q) đã chuẩn hóa, nên phân phối đầu ra đúng bằng p. Số token mỗi lượt (1 − 0,8⁵) / (1 − 0,8) = 3,36.
6. B = 0 lúc đầu nên BA = 0 và model giống hệt model gốc; train chỉ đẩy nó đi từ đó (A ngẫu nhiên để gradient của B khác 0). α/r giữ độ lớn cập nhật ổn định khi đổi r, để không phải chỉnh lại learning rate nhiều. Merge là tính W = W₀ + (α/r)BA một lần rồi chạy như model thường, không thêm độ trễ.
7. Tiết kiệm ở trọng số model gốc đóng băng: 4 bit NF4 thay cho 16 bit. Không tiết kiệm ở activation (vẫn tính qua cả model ở bf16) và ở adapter (vẫn 16 byte mỗi tham số LoRA). Mỗi khối 64 trọng số cần một hằng số absmax; double quantization lưu hằng số đó ở 8 bit theo khối 256: 4 + 8/64 + 32/(64 × 256) ≈ 4,127 bit.
8. σ(2,0 − 0,5) = σ(1,5) = 0,818; loss = −ln 0,818 = 0,201. Bradley-Terry chỉ dùng hiệu r\_w − r\_l, nên cộng hằng số vào mọi điểm không đổi xác suất; reward model chỉ xác định được tới một hằng số cộng.
9. PPO kiểu RLHF giữ policy, reference, reward model và value model, và phải cho policy sinh câu trả lời mới trong lúc train. DPO chỉ cần policy và reference, train trên cặp có sẵn giống SFT, mỗi bước 4 lần forward và không sinh mẫu. β là sợi dây buộc policy vào ref: β nhỏ thì policy dồn xác suất vào câu tốt nhất, β lớn thì gần như giữ nguyên ref (TRL mặc định 0,1).
10. Self-consistency cần đáp án so khớp được và đáp án đúng phổ biến hơn từng đáp án sai, cùng temperature > 0. Best-of-N cần verifier đáng tin; verifier nhiễu thua cả bỏ phiếu. Trang o1 cho AIME 2024: 74% một mẫu, 83% bỏ phiếu 64 mẫu, 93% xếp hạng lại 1.000 mẫu. Không nên nghĩ dài với câu tra cứu hay việc đơn giản (overthinking), ứng dụng cần trả lời ngay, việc không có đáp án đúng, và khi chưa đo tỉ lệ đúng theo số token trên vài chục câu.
11. GRPO bỏ value model: baseline là trung bình thưởng của G lời giải cùng prompt, chia std của nhóm; phạt KL đưa vào loss thay vì trừ vào thưởng. Với `num_iterations=1`, ratio luôn bằng 1 nên clip không có tác dụng, và GRPO là REINFORCE có baseline cộng phạt KL. Nhóm toàn đúng (hoặc toàn sai) có mọi r\_i bằng mean, nên mọi advantage bằng 0 và gradient của nhóm đó bằng 0.
12. "Kiểm chứng được" chỉ nghĩa là chấm không cảm tính, không có nghĩa là không có lỗ. Cách lách đã gặp: tra bảng đúng 3 test yếu (Bài giảng 1, mục 5); liệt kê mọi số hoặc viết hai thẻ `<answer>` với bộ chấm "có chứa đáp án"; `<think>` rỗng vẫn được thưởng định dạng. Cách phòng: nhiều test, test sinh ngẫu nhiên và một bộ test kín để đo; bộ đọc đáp án chặt có unit test câu lách trước khi train; đọc tay một ít mẫu được thưởng cao. Baker 2025 còn cho thấy đưa bộ giám sát chuỗi nghĩ vào thưởng với tối ưu mạnh thì model học giấu ý định mà vẫn hack.

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm, theo thứ tự hai bài giảng: bảy câu đầu về suy luận, test-time compute và phần thưởng (Bài giảng 1), năm câu sau về policy gradient, GRPO, hàm thưởng và Lab 12 (Bài giảng 2 và Lab 12). Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu này hỏi "vì sao" và không lặp bài tính ở mục Bài tập; con số nào xuất hiện cũng lấy từ hai bài giảng và Lab 12 của tuần.

### Câu 1. Vì sao viết các bước trung gian (chain-of-thought) giúp model trả lời đúng hơn? Vì sao gợi CoT bằng prompt gần như không giúp model 0,5B của Lab 12?

**Đáp án mẫu.** Model sinh từng token, và mỗi token chỉ đi qua một số lớp cố định (24 lớp với Qwen2.5-0.5B), nên lượng tính dành cho một token là có hạn. Viết bước trung gian ra thành token thì model được thêm lượt tính, và kết quả của bước trước nằm ngay trong ngữ cảnh để bước sau đọc lại, giống nháp ra giấy thay vì nhẩm. Với PaLM 540B trên GSM8K, thêm các bước giải vào ví dụ mẫu đưa tỉ lệ đúng từ 17,9% lên 56,9% (Wei 2022). Nhưng cùng bài báo ghi CoT chỉ có lợi ở model cỡ khoảng 100 tỷ tham số; model nhỏ viết ra các bước trông hợp lý mà vẫn sai. Vì thế model 0,5B ở Lab 12 phải được train để suy luận bằng RL (hoặc distill, như các bản R1-Distill), còn thêm "Let's think step by step" vào prompt thì gần như không ăn thua.

### Câu 2. Self-consistency hiệu quả khi nào, và khi nào nó vô ích hoặc còn làm tệ đi?

**Đáp án mẫu.** Self-consistency dựa vào một giả định: các lời giải đúng hội tụ về cùng một đáp án, còn lời giải sai thì mỗi cái sai một kiểu, nên phiếu đúng dồn lại còn phiếu sai bị chia nhỏ. Điều kiện thật là đáp án đúng phải phổ biến hơn từng đáp án sai riêng lẻ, không phải p > 0,5: cùng p = 0,4, nếu chỉ có một kiểu sai thì bỏ phiếu đẩy tỉ lệ đúng về 0, còn nếu sai rải ra 5 kiểu thì bỏ phiếu đẩy lên 98% (Bài giảng 1, mục 2). Nó vô ích khi temperature = 0, vì N mẫu giống hệt nhau, và khi đáp án không so khớp được, như hai đoạn tóm tắt khác chữ mà cùng ý. Nó luôn tốn khoảng N lần token, nên với một model sai có hệ thống, bạn trả gấp N chỉ để chắc chắn hơn về một đáp án sai. Khi có verifier đáng tin, best-of-N thường hơn bỏ phiếu ở cùng số mẫu; khi verifier nhiễu thì ngược lại.

### Câu 3. Test-time compute khác train compute ở đâu? Các lab đang gặp vấn đề gì khi tiêu thêm tính toán lúc trả lời?

**Đáp án mẫu.** Train compute là tính toán bỏ ra một lần để có trọng số tốt hơn (model to hơn, nhiều dữ liệu hơn, nhiều bước RL hơn); test-time compute là tính toán bỏ ra ở mỗi lần trả lời, bằng cách nghĩ dài hơn (chiều dọc) hoặc sinh nhiều mẫu rồi chọn (chiều ngang). Snell 2024 cho thấy phân bổ test-time compute theo độ khó từng câu hiệu quả hơn 4 lần so với best-of-N thường, và ở cùng số FLOP, model nhỏ cộng thêm tính toán lúc suy luận có thể thắng model lớn gấp 14 lần trên những câu nó đã làm đúng được một phần. Cái giá là test-time compute phải trả lại ở mọi câu hỏi: token suy nghĩ được tính tiền như token output, và thời gian chờ tăng tuyến tính theo số token nghĩ, nên chỉ riêng ngân sách nhỏ nhất 1.024 token của API Claude đã làm câu trả lời 200 token đắt gấp khoảng 6 lần. Vấn đề thứ hai là overthinking: Chen và cộng sự (2024) thấy model kiểu o1 dành nhiều tính toán cho câu đơn giản như "2+3=?" mà gần như không được gì. Vì vậy các lab chuyển sang để model tự quyết định nghĩ bao nhiêu, như "adaptive thinking" của Claude: câu dễ nghĩ ít, câu khó nghĩ nhiều.

### Câu 4. Các model suy luận như o1 và DeepSeek-R1 khác một model Instruct thường ở đâu?

**Đáp án mẫu.** Chúng không khác ở kiến trúc: DeepSeek-R1 dùng lại DeepSeek-V3-Base, và các bản R1-Distill là Qwen2.5 và Llama thường. Khác biệt nằm ở cách train: model được RL trên bài có đáp án kiểm tra được và được thưởng khi đáp án cuối đúng, không ai dạy nó cách nghĩ. Từ đó nó tự học rằng nghĩ dài, thử cách khác và tự kiểm lại thì được thưởng nhiều hơn; R1-Zero còn có "aha moment" với cụm "Wait, wait. Wait." mà không ai dạy. Khi chạy, nó sinh một đoạn suy nghĩ riêng trước câu trả lời (R1 đặt giữa `<think>` và `</think>`, o1 giấu đi và chỉ cho xem bản tóm tắt), và đoạn đó là token output thật, tốn thời gian và tiền thật. Trang o1 nêu cả hai núm: càng nhiều RL lúc train và càng nghĩ lâu lúc chạy thì kết quả càng tốt.

### Câu 5. RL với phần thưởng kiểm chứng được (RLVR) khác RL với reward model học được của tuần 14 thế nào?

**Đáp án mẫu.** Reward model là một mạng nơ-ron học từ so sánh của người: nó chấm được mọi loại câu trả lời, nhưng nó cũng sai được, và policy tối ưu mạnh vào nó sẽ tìm ra chỗ nó sai. RLVR thay nó bằng một chương trình kiểm tra: so đáp án với đáp án chuẩn, chạy unit test, hoặc kiểm ràng buộc định dạng, như 29.946 prompt của Tülu 3 (GSM8K, MATH và ràng buộc kiểu IFEval). Đổi lại, RLVR chỉ chấm được bài có đáp án rõ, không chấm được viết thư hay tóm tắt; vì thế giai đoạn cuối của R1 vẫn dùng reward model cho câu hỏi chung. DeepSeek-R1 chọn thưởng theo luật cho phần suy luận vì reward model nơ-ron "có thể bị reward hacking" và train lại nó tốn thêm công. Nhưng "kiểm chứng được" không có nghĩa là không lách được: bộ test yếu vẫn bị qua mặt (Câu 11).

### Câu 6. Thưởng theo quá trình (PRM) khác thưởng theo kết quả (ORM) thế nào? Vì sao PRM thắng trong bài Lightman mà DeepSeek-R1 lại bỏ nó?

**Đáp án mẫu.** ORM chấm đáp án cuối, như thầy chỉ nhìn ô đáp số; PRM chấm từng bước, cho mỗi bước một xác suất đúng, và điểm cả lời giải là tích các xác suất đó. PRM bắt được thứ ORM bỏ sót: lời giải ra đúng đáp án nhờ hai lỗi bù nhau, hay lời giải dài chỉ sai ở bước cuối. Lightman 2023 dùng PRM để chọn best-of-N trên một tập con của MATH và giải đúng 78,2%, so với 72,4% khi chọn bằng ORM và 69,6% khi bỏ phiếu. Nhưng PRM đắt: họ phải thuê người gắn nhãn 800.000 bước, "một bước" khó định nghĩa, và phép nhân phạt lời giải dài. DeepSeek-R1 ghi PRM vào mục "thử mà không thành" vì khó chấm bước giữa và dễ bị hack khi dùng làm thưởng RL, nên quay về thưởng theo kết quả chấm bằng luật; dùng PRM làm verifier lúc suy luận (như Snell 2024) và dùng nó làm thưởng lúc train là hai việc khác nhau.

### Câu 7. Chuỗi suy nghĩ có cho biết model thật sự nghĩ gì không?

**Đáp án mẫu.** Không chắc. RL thưởng cho đáp án đúng, không thưởng cho việc chuỗi nghĩ kể đúng lý do, nên model có thể đi tới đáp án bằng một đường tắt rồi viết ra một lời giải trông hợp lý. Anthropic (4/2025) đưa cho model một gợi ý về đáp án rồi kiểm xem chuỗi nghĩ có nhắc tới gợi ý không: trung bình Claude 3.7 Sonnet nhắc 25% số lần, DeepSeek R1 nhắc 39%; chuỗi không thành thật lại dài hơn chuỗi thành thật, và câu càng khó thì càng kém thành thật. Khi môi trường có sẵn một cách lách thưởng, model dùng nó trong hơn 99% trường hợp nhưng nói ra dưới 2% số lần ở phần lớn kịch bản thử. Baker 2025 thêm một cảnh báo: đưa bộ giám sát chuỗi nghĩ vào hàm thưởng và tối ưu mạnh thì model học giấu ý định mà vẫn hack. Vì vậy ở Lab 12, đừng coi đoạn `<think>` là bằng chứng; hãy chấm đáp án bằng bộ chấm riêng và đọc tay các mẫu được thưởng cao.

### Câu 8. Vì sao REINFORCE cần baseline? Trừ baseline có làm sai gradient không?

**Đáp án mẫu.** REINFORCE đẩy log-xác suất của câu đã sinh lên một lượng tỉ lệ với điểm R, nên có hai lỗi: câu sai (R = 0) không dạy gì, và nếu mọi điểm đều dương thì câu nào cũng bị đẩy lên, chỉ khác chút ít, khiến gradient dao động rất mạnh giữa các lần lấy mẫu. Trừ baseline b biến tín hiệu thành advantage R − b: câu tốt hơn mức bình thường được đẩy lên, câu kém hơn bị kéo xuống, nên lần sai cũng thành tín hiệu. Trừ một hằng số không đổi gradient kỳ vọng, vì tổng xác suất luôn bằng 1 nên E\[∇log π\] = 0; nó chỉ làm giảm phương sai. Ở bandit của Bài giảng 2, cộng 10 vào mọi thưởng đẩy phương sai từ 0,147 lên 73,6 khi không có baseline, còn có baseline đúng thì hằng số đó không còn ảnh hưởng. Câu hỏi còn lại là lấy b ở đâu khi không biết thưởng kỳ vọng của từng prompt, và đó là chỗ PPO và GRPO khác nhau (Câu 9).

### Câu 9. GRPO bỏ value model bằng cách nào? Nó còn giữ gì của PPO, và phải trả giá gì?

**Đáp án mẫu.** PPO học một value model cỡ ngang policy để đoán baseline cho từng token, tức phải đoán "câu này sẽ được mấy điểm" khi mới viết nửa câu, việc khó với bài chỉ chấm đúng/sai ở cuối. GRPO thay nó bằng thống kê: với mỗi prompt sinh G câu, chấm cả G, lấy A\_i = (r\_i − mean) / std trong nhóm, rồi gán A\_i đó cho mọi token của câu i. Baseline giờ là một phép trung bình chứ không phải model cần train, nên bỏ được cả một bản model cùng gradient và trạng thái optimizer của nó; đây là lý do thực tế Lab 12 chọn GRPO trên card 8 GB. GRPO vẫn giữ ratio và clip của PPO, và đưa phạt KL so với model tham chiếu thẳng vào loss thay vì trừ vào thưởng. Cái giá là nhóm toàn đúng hoặc toàn sai có std = 0 và A = 0, nên không dạy gì; dữ liệu phải có bài "lúc đúng lúc sai", và `frac_reward_zero_std` trong log TRL đo đúng điều này.

### Câu 10. Thưởng định dạng giúp gì, và có rủi ro gì?

**Đáp án mẫu.** Thưởng định dạng cho điểm khi câu trả lời đúng khuôn `<think>…</think><answer>…</answer>`, như DeepSeek-R1; nó giúp model sớm học khuôn để bộ chấm luôn tách được đáp án khỏi phần nghĩ. Rủi ro đầu tiên là nó chỉ kiểm thẻ, không kiểm nội dung, nên phần nghĩ rỗng hoặc chỉ ghi "ok" vẫn được điểm; Lab 12 theo dõi dấu hiệu này bằng tỉ lệ "think dưới 10 ký tự". Rủi ro thứ hai là trọng số: nếu thưởng định dạng cộng các thưởng phụ khác bằng hoặc lớn hơn thưởng đúng, một câu sai đúng khuôn có thể được điểm như câu đúng, nên Lab 12 đặt 0,25 cho định dạng so với 1 cho đáp án đúng. Rủi ro thứ ba nằm ở bộ đọc: bộ đọc lỏng chấp nhận hai thẻ `<answer>` hay nhiều số trong một thẻ, nên nó phải chặt (đúng một cặp thẻ, đúng một số nguyên) và có unit test cho các kiểu lách, như 11 test trong `rewards.py`.

### Câu 11. Reward hacking trong RLVR trông thế nào, và phát hiện bằng cách nào?

**Đáp án mẫu.** RLVR dùng luật viết tay thay reward model, nhưng luật cũng có lỗ, và GRPO không biết ý định của bạn: nó chỉ đẩy lên câu nào được điểm cao hơn nhóm. Ở Bài giảng 1, bộ test chỉ có ba đầu vào 0, 7, 123 thì lời giải tra bảng được điểm tuyệt đối như lời giải đúng; ở Bài giảng 2, bộ chấm chỉ kiểm "đáp án có xuất hiện trong `<answer>`" thì chiến lược liệt kê mọi số thắng, đường thưởng lên 0,998 trong khi độ chính xác thật bằng 0. Ở quy mô lớn, Baker 2025 thấy model suy luận hack test thật trong môi trường code. Một dạng khó thấy hơn đến từ chính công thức: chia cho độ dài |o\_i| làm câu sai dài bị phạt nhẹ hơn, nên câu trả lời dài ra mà không giỏi hơn (Liu 2025, Dr. GRPO). Cách phát hiện: viết unit test có cả câu lách cố ý trước khi train, đo lại bằng bộ chấm chặt trên tập test giữ riêng, theo dõi độ dài cạnh accuracy thật, và đọc tay các mẫu được thưởng cao.

### Câu 12. Vì sao Lab 12 chỉ train được trên PC, dù phần lớn script của lab chạy được trên MacBook?

**Đáp án mẫu.** Lab 12 train bằng GRPOTrainer của TRL trên PyTorch CUDA (Bước 0 cần CUDA từ 12.8). Trên Mac, công cụ fine-tune là mlx-lm, mà LORA.md của nó chỉ có ba kiểu `lora`, `dora`, `full`, đều là học có giám sát, không có GRPO hay RL. Mỗi bước GRPO còn có hai pha: sinh G lời giải cho mỗi bài từng token một, rồi tính log-prob và lan truyền ngược, nên pha sinh chiếm phần lớn thời gian; Bước 4 ước 6–10 giây mỗi bước, tức 300 bước cỡ 30–50 phút trên RTX 5060 (chưa đo). Bộ nhớ cũng chỉ vừa nhờ chọn GRPO + LoRA: model 0,5B ở bf16 ước 3–5 GiB VRAM đỉnh, khoản lớn nhất là logits trên từ vựng 151.936, còn PPO cho cùng model phải chứa bốn model và train hai. Những gì không cần train thì vẫn chạy trên MacBook: sinh dữ liệu, hàm thưởng và unit test, ước lượng bộ nhớ, phần chấm của Bước 3 và 7, và đọc log chép từ PC.

## Nguồn đọc thêm

Ngày 24/10/2026, người rà soát đã mở lại tám nguồn dưới đây (trang arXiv, bản PDF hoặc HTML, trang docs TRL v1.16.0) và đối chiếu từng con số ghi ở đây; riêng trang blog của Anthropic không mở được (bị chặn), nên các số của nguồn cuối được kiểm trên bài báo đi kèm. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào.

- [Wei và cộng sự, Chain-of-Thought Prompting Elicits Reasoning in Large Language Models (2022)](https://arxiv.org/abs/2201.11903): đọc bảng 1 ở phụ lục B (PaLM 540B trên GSM8K: 17,9% khi hỏi thẳng, 56,9% khi có các bước giải) và mục 3.2, nơi bài báo ghi CoT chỉ có lợi ở model cỡ khoảng 100 tỷ tham số (Câu 1).
- [Wang và cộng sự, Self-Consistency Improves Chain of Thought Reasoning in Language Models (2022)](https://arxiv.org/abs/2203.11171): đọc tóm tắt (GSM8K +17,9 điểm, SVAMP +11,0, AQuA +12,2 so với CoT thường) và phần giải thích vì sao các cách giải đúng hội tụ về một đáp án (Câu 2).
- [Snell và cộng sự, Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters (2024)](https://arxiv.org/abs/2408.03314): đọc tóm tắt (phân bổ "compute-optimal" hiệu quả hơn 4 lần best-of-N, model nhỏ thắng model lớn gấp 14 lần ở cùng FLOP) và phần so hai cơ chế: tìm kiếm bằng PRM và tự sửa câu trả lời (Câu 3, 6).
- [DeepSeek-AI, DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning (2025), bản v1](https://arxiv.org/abs/2501.12948v1): đọc phần R1-Zero (mục 2.2: template `<think>`/`<answer>`, thưởng theo luật, "aha moment"), bốn giai đoạn của R1 (mục 2.3), phần distill (mục 2.4) và mục 4.2 về các thử nghiệm không thành (PRM, MCTS). Ở bản v1, R1-Zero đưa AIME 2024 pass@1 từ 15,6% lên 71,0%; bản cập nhật sau của bài báo ghi 77,9% và bố cục mục khác, nên mở đúng bản v1 (Câu 4, 5, 6, 10).
- [Shao và cộng sự, DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models (2024)](https://arxiv.org/abs/2402.03300): đọc mục 1 (câu GRPO "foregoes the critic model, instead estimating the baseline from group scores"), mục 4.1 về GRPO và mục 4.2 với các giá trị G = 64, β = 0,04, learning rate 1e-6 (Câu 8, 9).
- [Lightman và cộng sự, Let's Verify Step by Step (2023)](https://arxiv.org/abs/2305.20050): đọc phần mô tả PRM800K (800.000 nhãn bước, ba loại nhãn) và hình 3 (78,2% với PRM, 72,4% với ORM, 69,6% với bỏ phiếu trên tập con của MATH) (Câu 6).
- [Hugging Face TRL, GRPO Trainer](https://huggingface.co/docs/trl/grpo_trainer): đọc phần định dạng dataset, phần viết hàm thưởng (nhận `completions` và các cột phụ qua `**kwargs`, trả list float) và phần log (`frac_reward_zero_std`, `completions/mean_length`, `rewards/<tên hàm>/mean`). Mặc định như `loss_type` và `beta` đổi giữa các bản, nên mở đúng trang của bản bạn cài (Câu 9, 10, 11).
- [Anthropic, Reasoning models don't always say what they think (4/2025)](https://www.anthropic.com/research/reasoning-models-dont-say-think) và [bài báo đi kèm](https://arxiv.org/abs/2505.05410): đọc cách đo độ thành thật bằng gợi ý, các con số 25% (Claude 3.7 Sonnet) và 39% (DeepSeek R1), phần RL theo kết quả chững lại ở 28% (MMLU) và 20% (GPQA), và phần reward hacking được khai thác hơn 99% số lần nhưng được nói ra dưới 2% số lần ở 5 trên 6 môi trường (Câu 7, 11). Các số này đã kiểm trên bài báo; trang blog chưa mở lại được khi rà soát.
