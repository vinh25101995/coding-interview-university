# Tuần 16 — RAG, ngữ cảnh dài và đánh giá

## Tổng quan tuần 16

Bạn đã qua cổng 3. Tuần 16 mở đầu Chặng 4, "Bài toán mở": từ đây không còn học cách train model, mà học cách đưa model vào một bài toán thật và đo xem nó làm tốt đến đâu. Tuần này đi theo hai hướng. Hướng thứ nhất là chống ảo giác bằng RAG (retrieval-augmented generation): cắt tài liệu thành đoạn, tìm đoạn liên quan bằng embedding, BM25 hoặc cả hai, xếp hạng lại, rồi bắt model trả lời có trích dẫn. Hướng thứ hai là đánh giá: ngữ cảnh dài có thật sự dùng được không (lost in the middle, thí nghiệm needle), benchmark công khai đáng tin đến đâu (pass@k, contamination), và khi nào được dùng một LLM làm giám khảo. Ở Lab 13, bạn dựng một hệ RAG chạy local trên model đã chạy ở Lab 9, gọi qua API tương thích OpenAI, rồi làm thí nghiệm needle. Ở Lab 15, bạn viết bộ đánh giá riêng cho bài toán của mình. Tuần 17 sẽ dùng cả hai thứ này cho agent.

### Mục tiêu đo được

Cuối tuần, bạn làm được những việc sau mà không nhìn tài liệu:

1. Giải thích ảo giác là gì và vì sao RAG giảm được nó: model trả lời dựa trên đoạn văn được đưa vào prompt thay vì chỉ dựa trên trí nhớ trong weight. Nói được RAG không chữa được gì: tìm sai đoạn thì model vẫn trả lời sai, chỉ là sai có trích dẫn.
2. Mô tả đủ đường đi của một câu hỏi qua hệ RAG: chunking, embedding, tìm kiếm vector, ghép đoạn vào prompt, sinh câu trả lời có trích dẫn. Nói được chunk quá to hay quá nhỏ thì hỏng ở đâu.
3. Phân biệt tìm kiếm theo nghĩa (embedding, độ tương tự cosine) với tìm theo từ khóa (BM25), và kể ví dụ một câu hỏi mà mỗi cách thắng cách kia.
4. Tính tay được hybrid bằng reciprocal rank fusion: mỗi đoạn được cộng 1/(k + hạng) từ mỗi danh sách, rồi xếp lại theo tổng. Giải thích reranking (chấm lại vài chục đoạn đầu bằng một model kỹ hơn) và contextual retrieval (gắn thêm ngữ cảnh của cả tài liệu vào từng chunk trước khi embed).
5. Viết được một prompt bắt model chỉ trả lời từ các đoạn đã cho, ghi nguồn cho từng ý, và nói "không có trong tài liệu" khi đoạn văn không chứa câu trả lời.
6. Tính tay recall@k và MRR cho một bộ câu hỏi nhỏ: recall@k là tỉ lệ câu hỏi có đoạn đúng nằm trong k kết quả đầu; MRR là trung bình của 1/(hạng của đoạn đúng đầu tiên).
7. Giải thích "lost in the middle": thông tin nằm giữa một ngữ cảnh dài thường bị dùng kém hơn thông tin ở đầu hoặc cuối. Thiết kế được một thí nghiệm needle: giấu một câu ở nhiều độ sâu và nhiều độ dài ngữ cảnh, rồi đo tỉ lệ model tìm ra.
8. Đọc được một con số benchmark một cách tỉnh táo: biết pass@k đo gì, biết contamination (đề thi đã lọt vào dữ liệu train) làm điểm cao giả, và kể được ít nhất hai cách phát hiện hoặc tránh nó.
9. Dùng LLM-as-judge có kiểm soát: viết rubric, chấm một bộ câu bằng model, cho người chấm lại cùng bộ đó, và tính Cohen's kappa = (p\_o − p\_e) / (1 − p\_e) để xem model khớp với người đến đâu. Ví dụ tính tay: hai bên đồng ý 80% số câu (p\_o = 0,8), mức đồng ý do may rủi là 50% (p\_e = 0,5), thì kappa = 0,3 / 0,5 = 0,6.
10. Lab 13: dựng hệ RAG local trên model Lab 9 qua API tương thích OpenAI, đo recall@k của bộ tìm kiếm trên một bộ câu hỏi tự soạn, và chạy thí nghiệm needle trên chính model đó.
11. Lab 15: viết bộ đánh giá riêng cho bài toán của bạn, gồm bộ câu hỏi, đáp án hoặc rubric, script chấm, và bảng so độ khớp giữa giám khảo LLM với người chấm.

### Kiến thức cần có

| Cần biết | Học ở đâu | Dùng tuần này ở chỗ |
| --- | --- | --- |
| Embedding, độ tương tự cosine | Tuần 7 (embedding ký tự, MLP Bengio) và tuần 9 (embedding token); độ tương tự cosine học mới ở Bài giảng 1, mục 4 | Biến chunk và câu hỏi thành vector để tìm đoạn gần nghĩa nhất |
| Tokenizer, giới hạn context, KV cache | Tuần 12 | Tính số token của prompt RAG, hiểu vì sao ngữ cảnh dài tốn bộ nhớ và chậm |
| Temperature, top-k, top-p | Tuần 12, Bài giảng 2 | Đặt temperature thấp khi trả lời từ tài liệu và khi cho model làm giám khảo |
| Chạy model mở qua API, chat template | Lab 9, tuần 13 | Model của Lab 9 là model sinh câu trả lời trong Lab 13 |
| Chấm model trên bộ câu giữ riêng | Tuần 13–15 (Lab 10–12) | Lab 15 mở rộng cách chấm này thành một bộ đánh giá có rubric và người chấm |
| Self-consistency, sinh nhiều mẫu | Tuần 15, Bài giảng 1 | Hiểu pass@k: sinh k lời giải, tính là đúng nếu ít nhất một lời giải đúng |
| Hàm thưởng kiểm chứng được, reward hacking | Tuần 15 | Viết hàm chấm tự động cho câu trả lời RAG, nhận ra lúc giám khảo bị lách |

Tuần này giả định model của Lab 9 vẫn chạy được và trả lời qua một endpoint tương thích OpenAI trên máy của bạn. Nếu chưa, dựng lại phần đó trước buổi 3, vì Lab 13 gọi model qua endpoint này. Chuẩn bị sẵn một bộ tài liệu bạn quen nội dung (ghi chép của khóa này, tài liệu ở chỗ làm, một cuốn sách hướng dẫn) để tự soạn câu hỏi và biết đáp án đúng.

### Bản đồ khái niệm

| Khái niệm tuần này | Nối từ tuần 12–15 | Dùng lại ở tuần 17 (Agent và an toàn, cổng 4) |
| --- | --- | --- |
| Ảo giác, RAG | Model sinh token theo xác suất (tuần 12), model Instruct sau post-train (tuần 13–14) | Tìm kiếm tài liệu là một trong những công cụ đầu tiên agent được gọi |
| Chunking, embedding, tìm kiếm vector | Tokenizer và giới hạn context (tuần 12) | Agent đọc kết quả công cụ dài phải cắt và chọn như chunk |
| BM25, hybrid RRF, reranking | Sinh nhiều phương án rồi chọn (tuần 15) | Agent xếp hạng và chọn giữa nhiều kết quả công cụ |
| Contextual retrieval, prompt có trích dẫn | Chat template, system prompt (tuần 13) | Bắt agent ghi nguồn cho từng hành động và từng kết luận |
| Ngữ cảnh dài, lost in the middle, needle | KV cache, độ dài context (tuần 12) | Lịch sử hội thoại của agent dài dần qua nhiều bước, phải tóm tắt hoặc cắt |
| recall@k, MRR | Chấm trên bộ câu giữ riêng (tuần 13–15) | Đo agent có chọn đúng công cụ, đúng tài liệu không |
| Benchmark, pass@k, contamination | Self-consistency, test-time compute (tuần 15) | Đọc điểm benchmark agent một cách tỉnh táo |
| LLM-as-judge, rubric, kappa | Reward model (tuần 14), reward hacking (tuần 15) | Chấm tự động hành vi agent và kiểm tra an toàn; bộ đánh giá Lab 15 là nền cho cổng 4 |

### Lịch bốn buổi

| Buổi | Nội dung | Máy | Nguồn chính | Sản phẩm | Giờ |
| --- | --- | --- | --- | --- | --- |
| 1 | Bài giảng 1: ảo giác, RAG, chunking, embedding, BM25, hybrid RRF, reranking, contextual retrieval, prompt có trích dẫn, recall@k và MRR. Tính tay RRF và recall@k trên một ví dụ nhỏ | MacBook | Bài giảng 1 | Bảng tính tay RRF, recall@k, MRR; một prompt có trích dẫn đã thử | 3 |
| 2 | Bài giảng 2: ngữ cảnh dài, lost in the middle, needle, benchmark, pass@k, contamination, LLM-as-judge, rubric, kappa. Soạn bộ câu hỏi có đáp án từ tài liệu của bạn | MacBook | Bài giảng 2 | Bộ câu hỏi kèm đoạn chứa đáp án; rubric chấm bản nháp | 3 |
| 3 | Lab 13: dựng hệ RAG local trên model Lab 9 qua API tương thích OpenAI, đo recall@k của bộ tìm kiếm, chạy thí nghiệm needle | PC RTX 5060 chạy Ollama như Lab 9 (Mac: mlx\_lm.server) | Hướng dẫn Lab 13 | Hệ RAG trả lời có trích dẫn; bảng recall@k; bảng kết quả needle theo độ dài và độ sâu | 3 |
| 4 | Lab 15: viết bộ đánh giá riêng, chấm bằng LLM-as-judge và bằng tay, tính kappa. Viết README Lab 13 và Lab 15. Làm bài tập và câu hỏi tự kiểm tra | PC chạy model Lab 9 qua Ollama (chấm bằng model; Mac: mlx\_lm.server), MacBook (chấm tay, bài tập) | Hướng dẫn Lab 15 + Bài tập + Câu hỏi tự kiểm tra | Bộ đánh giá, bảng điểm, kappa, hai README | 3 |

Mẹo phân bổ: soạn bộ câu hỏi và ghi sẵn đoạn nào chứa đáp án ở buổi 2, trước khi dựng RAG, vì không có đáp án đúng thì không đo được recall@k. Đo bộ tìm kiếm riêng trước khi nhìn câu trả lời của model: câu trả lời sai thường bắt đầu từ việc tìm sai đoạn. Chấm tay một phần bộ câu trước khi cho model chấm, để không bị điểm của model dẫn dắt.

### Sản phẩm nộp

- Bảng tính tay của buổi 1: RRF ghép hai danh sách xếp hạng, recall@k và MRR trên một bộ câu nhỏ.
- Bộ câu hỏi tự soạn từ tài liệu của bạn, mỗi câu ghi đáp án đúng và đoạn chứa đáp án.
- Lab 13: hệ RAG local chạy được, vài câu trả lời mẫu có trích dẫn (cả một câu mà tài liệu không có đáp án), bảng recall@k so các cách tìm kiếm bạn đã thử, cấu hình đã dùng (kích thước chunk, model embedding, k).
- Bảng kết quả needle: tỉ lệ tìm ra theo độ dài ngữ cảnh và độ sâu giấu câu, kèm nhận xét có thấy lost in the middle hay không.
- Lab 15: bộ đánh giá riêng (câu hỏi, rubric, script chấm), bảng điểm do giám khảo LLM và do người chấm, hệ số kappa và vài câu hai bên chấm lệch nhau.
- README cho Lab 13 và Lab 15, đã commit lên repo.
- Lời giải bài tập và đáp án câu hỏi tự kiểm tra, tự chấm.

## Bài giảng 1 — Ảo giác và RAG

Mọi code dưới đây là Python thuần hoặc numpy, chạy được trên CPU; phần "Kết quả thật" là output in ra khi chạy trong sandbox soạn bài (Python 3.13, numpy 2.5, CPU 2 nhân, không GPU, không vào được Hugging Face và PyPI). Vì không tải được model embedding thật, các vector ở mục 4–5 là vector gõ tay hoặc vector ngẫu nhiên; Lab 13 thay chúng bằng vector thật từ model chạy local. Bài nối tiếp Tuần 13: model sinh vẫn là Qwen2.5-1.5B-Instruct, gọi qua server OpenAI-compatible của Ollama, llama.cpp hoặc mlx\_lm, và tin nhắn vẫn đi qua chat template.

### 1. Ảo giác: model đoán token, không tra cứu

**Vì sao cần:** hỏi Qwen2.5-1.5B một câu về quy chế nội bộ công ty bạn, hay một sự kiện tuần trước, nó vẫn trả lời trôi chảy và tự tin. Câu trả lời có thể sai hoàn toàn. Hiện tượng model nói điều nghe hợp lý nhưng sai được gọi là ảo giác (hallucination). Muốn chữa đúng chỗ, trước hết phải hiểu vì sao nó xảy ra.

**Trực giác:** từ Tuần 10 bạn đã biết model chỉ làm một việc: cho một dãy token, tính phân phối xác suất của token tiếp theo, rồi chọn một token. Không có bước nào "mở sách ra tra". Kiến thức nằm trong trọng số, dưới dạng thống kê của dữ liệu train. Hai hệ quả:

- Khi dữ liệu không có câu trả lời, phân phối vẫn có một token xác suất cao nhất, và bước chọn vẫn chọn nó. Model không có nút "không biết" trừ khi được dạy nói câu đó.
- Dữ liệu train dừng ở một mốc gọi là knowledge cutoff (mốc kiến thức). Mọi thứ xảy ra sau mốc đó, và mọi tài liệu riêng chưa từng lên internet, model không thể biết.

Bài [Why Language Models Hallucinate](https://arxiv.org/abs/2509.04664) (Kalai, Nachum, Vempala, Zhang, 9/2025) lập luận thêm một lý do thứ hai: các bộ đánh giá phổ biến chấm đúng/sai nhị phân, nên đoán bừa được điểm cao hơn nói "không biết". Model được tối ưu thành người "giỏi đi thi", và đi thi thì đoán có lợi. Bài đề xuất sửa cách chấm của các benchmark sẵn có thay vì chỉ thêm benchmark riêng về ảo giác. Bài giảng 2 tuần này quay lại chuyện chấm điểm.

**Ví dụ tính tay:** dữ liệu train chỉ có bốn câu "thủ đô của X là Y" với X = pháp, nhật, đức, ý. Hỏi "thủ đô của lào là". Hai từ cuối "lào là" chưa từng xuất hiện, nên model lùi về chỉ nhìn từ "là". Sau "là" có 4 lần xuất hiện: paris, tokyo, berlin, rome, mỗi từ 1 lần, tức xác suất 1/4 = 0,25 mỗi từ. Chọn tham lam (greedy) thì lấy từ đầu tiên đạt max: "paris". Câu trả lời sai, nhưng đúng ngữ pháp và đúng "kiểu" câu trả lời.

Dấu hiệu không chắc chắn thật ra có trong phân phối: entropy H = −Σ p log₂ p. Với câu về Nhật, p(tokyo) = 1 nên H = 0 bit. Với câu về Lào, H = −4 × 0,25 × log₂ 0,25 = 2 bit, mức cao nhất có thể với 4 lựa chọn. Nhưng bước chọn token vứt thông tin đó đi.

**Công thức:**

```latex
H(p) = -\sum_{v} p(v)\,\log_2 p(v), \qquad \hat{y} = \arg\max_v p(v \mid x_{1..t})
```

**Code chạy được:**

```python
# s1_hallu.py — "model" đếm n-gram: luôn sinh ra một từ, kể cả khi dữ liệu không có câu trả lời
import math
from collections import Counter, defaultdict

corpus = ("thủ đô của pháp là paris . thủ đô của nhật là tokyo . "
          "thủ đô của đức là berlin . thủ đô của ý là rome . "
          "người pháp ăn bánh mì . người nhật ăn cơm .").split()

tri, bi = defaultdict(Counter), defaultdict(Counter)
for a, b, c in zip(corpus, corpus[1:], corpus[2:]):
    tri[(a, b)][c] += 1                          # đếm theo 2 từ trước
for a, b in zip(corpus, corpus[1:]):
    bi[a][b] += 1                                # đếm theo 1 từ trước (dùng khi 2 từ chưa gặp)

def p_next(toks):
    c = tri.get(tuple(toks[-2:])) or bi[toks[-1]]   # back-off: không thấy 2 từ thì lùi về 1 từ
    n = sum(c.values())
    return {k: round(v / n, 3) for k, v in c.most_common()}

for q in ["thủ đô của nhật là", "thủ đô của lào là"]:
    p = p_next(q.split())
    best = max(p, key=p.get)
    H = sum(-v * math.log2(v) for v in p.values()) + 0.0   # entropy (bit): 0 = chắc chắn
    print(f"{q!r:22} P(tiếp) = {p}  entropy = {H:.2f} bit -> chọn {best!r}")
print("'lào' có trong dữ liệu train?", "lào" in corpus)
```

Kết quả thật:

```text
'thủ đô của nhật là'   P(tiếp) = {'tokyo': 1.0}  entropy = 0.00 bit -> chọn 'tokyo'
'thủ đô của lào là'    P(tiếp) = {'paris': 0.25, 'tokyo': 0.25, 'berlin': 0.25, 'rome': 0.25}  entropy = 2.00 bit -> chọn 'paris'
'lào' có trong dữ liệu train? False
```

**Liên hệ LLM:** Qwen2.5-1.5B lớn hơn model đếm này hàng tỷ lần, nhưng vòng sinh giống hệt: tính phân phối, chọn token, lặp lại. Có hai cách để nó trả lời đúng điều nó chưa thấy. Cách thứ nhất là fine-tune thêm kiến thức (Tuần 13): đắt, phải làm lại mỗi khi tài liệu đổi, và vẫn không cho biết câu trả lời lấy từ đâu. Cách thứ hai là đưa đúng đoạn tài liệu vào prompt ngay lúc hỏi. Phần còn lại của bài là cách thứ hai.

### 2. RAG: truy xuất rồi mới sinh

**Vì sao cần:** tài liệu của bạn (quy chế, giáo trình, ticket hỗ trợ) thay đổi hàng tuần và không nằm trong dữ liệu train. Bạn cần model trả lời theo đúng bản mới nhất, và chỉ ra câu nào lấy từ đoạn nào để người dùng kiểm lại.

**Trực giác:** thi "được mở tài liệu". Thay vì bắt model nhớ, ta tìm vài đoạn liên quan trong kho tài liệu, dán vào prompt, rồi bảo model trả lời dựa trên đó. Bài [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401v4) (Lewis và cộng sự, 2020) đặt tên cho ý tưởng này. Bài gọi trọng số model là bộ nhớ tham số (parametric memory), còn chỉ mục vector của Wikipedia là bộ nhớ phi tham số (non-parametric memory), đọc qua một retriever neural đã train sẵn. Abstract nêu đúng hai điểm yếu của bộ nhớ tham số mà mục 1 vừa thấy: khó cập nhật kiến thức, và không chỉ ra được nguồn (provenance). Bài thử hai cách: dùng cùng một bộ đoạn cho cả câu trả lời, hoặc cho mỗi token dùng đoạn khác nhau. Kết quả đạt state-of-the-art trên ba tác vụ hỏi đáp mở, và văn bản sinh ra "cụ thể, đa dạng và đúng sự thật hơn" so với model chỉ có bộ nhớ tham số.

Bản gốc train retriever và generator cùng nhau. Ngày nay "RAG" thường chỉ phiên bản không train gì: retriever có sẵn, LLM có sẵn, nối bằng prompt. Bài này và Lab 13 làm phiên bản đó.

Pipeline có hai pha. Pha lập chỉ mục chạy một lần khi tài liệu đổi; pha hỏi chạy mỗi câu hỏi. Mỗi ô là một mục của bài.

```text
PHA LẬP CHỈ MỤC (một lần)
  tài liệu --> chia chunk (mục 3) --> embedding mỗi chunk (mục 4) --> kho vector (mục 5)
                                 \--> đếm từ cho BM25 (mục 6) ----> chỉ mục từ

PHA HỎI (mỗi câu)
  câu hỏi --+--> tìm vector top-k  --+
            |                         +--> gộp RRF (mục 7) --> rerank (mục 8) --> top 3-20 chunk
            +--> tìm BM25 top-k  -----+                                                  |
                                                                                         v
            prompt có [nguồn n] (mục 9) --> chat template --> Qwen2.5-1.5B-Instruct --> trả lời + [n]
```

**Ví dụ tính tay:** kho có 3 tài liệu, câu hỏi "Nhân viên được nghỉ phép bao nhiêu ngày mỗi năm?". Retriever đơn giản nhất: đếm số từ chung (tách theo dấu cách, chữ thường). Tài liệu 0 (quy chế nghỉ phép) chung 7 từ: nhân, viên, được, nghỉ, phép, ngày, mỗi. Tài liệu 2 (nghỉ ốm) chung 3 từ: nghỉ, ngày, phép. Tài liệu 1 (căng tin) chung 0 từ. Lấy k = 2 thì được tài liệu 0 và 2. Chú ý "năm?" trong câu hỏi không khớp "năm." hay "năm," vì dính dấu câu; mục 6 sẽ xử lý việc tách từ cẩn thận hơn.

**Công thức:** gọi q là câu hỏi, C là kho chunk, s(q, c) là điểm liên quan. RAG dạng dùng ngay là hai bước:

```latex
Z = \mathrm{top}\text{-}k_{\,c \in C}\; s(q, c), \qquad y \sim p_\theta\big(y \mid \mathrm{template}(q, Z)\big)
```

Toàn bộ phần "truy xuất" là chọn hàm s cho tốt (mục 4–8). Phần "sinh" là viết template sao cho model dùng Z và dám nói không biết (mục 9).

**Code chạy được:**

```python
# s2_rag_min.py — RAG nhỏ nhất: truy xuất (đếm từ trùng) -> ghép prompt -> gọi server OpenAI-compatible
# python s2_rag_min.py                         # chỉ in prompt
# python s2_rag_min.py --call                  # gửi tới Ollama (mặc định), cần `ollama serve` + model qwen2.5:1.5b-instruct
# python s2_rag_min.py --call --base http://localhost:8080/v1 --model qwen   # llama-server của llama.cpp
import argparse, json, urllib.request

DOCS = [
    "Quy chế 2026: nhân viên được nghỉ phép 14 ngày mỗi năm, cộng 1 ngày cho mỗi 5 năm thâm niên.",
    "Căng tin mở cửa từ 7 giờ đến 14 giờ, thứ Hai đến thứ Sáu.",
    "Nghỉ ốm có giấy bác sĩ không trừ vào ngày phép năm.",
]

def retrieve(q, docs, k=2):
    qs = set(q.lower().split())
    score = [len(qs & set(d.lower().split())) for d in docs]           # số từ trùng (mục 6 thay bằng BM25)
    top = sorted(range(len(docs)), key=lambda i: -score[i])[:k]
    return [(i, score[i]) for i in top]

def build_messages(q, hits):
    ctx = "\n".join(f"[{n}] {DOCS[i]}" for n, (i, _) in enumerate(hits, 1))
    return [{"role": "system", "content": "Chỉ trả lời dựa trên tài liệu. Ghi nguồn dạng [n]. "
                                          "Không có trong tài liệu thì nói: Tôi không biết."},
            {"role": "user", "content": f"Tài liệu:\n{ctx}\n\nCâu hỏi: {q}"}]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--call", action="store_true")
    ap.add_argument("--base", default="http://localhost:11434/v1")
    ap.add_argument("--model", default="qwen2.5:1.5b-instruct")
    a = ap.parse_args()
    q = "Nhân viên được nghỉ phép bao nhiêu ngày mỗi năm?"
    hits = retrieve(q, DOCS)
    print("Truy xuất (chỉ số tài liệu, số từ trùng):", hits)
    msgs = build_messages(q, hits)
    print(json.dumps(msgs, ensure_ascii=False, indent=1))
    if a.call:
        body = json.dumps({"model": a.model, "messages": msgs, "temperature": 0}).encode()
        req = urllib.request.Request(a.base + "/chat/completions", body, {"Content-Type": "application/json"})
        try:
            out = json.load(urllib.request.urlopen(req, timeout=120))
            print("Trả lời:", out["choices"][0]["message"]["content"])
        except OSError as e:
            print("Không gọi được server:", e)
```

Kết quả thật (sandbox không có server nên dòng cuối báo lỗi; trên máy bạn, dòng đó là câu trả lời của Qwen):

```text
Truy xuất (chỉ số tài liệu, số từ trùng): [(0, 7), (2, 3)]
[
 {
  "role": "system",
  "content": "Chỉ trả lời dựa trên tài liệu. Ghi nguồn dạng [n]. Không có trong tài liệu thì nói: Tôi không biết."
 },
 {
  "role": "user",
  "content": "Tài liệu:\n[1] Quy chế 2026: nhân viên được nghỉ phép 14 ngày mỗi năm, cộng 1 ngày cho mỗi 5 năm thâm niên.\n[2] Nghỉ ốm có giấy bác sĩ không trừ vào ngày phép năm.\n\nCâu hỏi: Nhân viên được nghỉ phép bao nhiêu ngày mỗi năm?"
 }
]
Không gọi được server: <urlopen error [Errno 111] Connection refused>
```

**Liên hệ LLM:** đối với model, tài liệu truy xuất chỉ là thêm chữ trong tin nhắn `user`. Server (Ollama, `llama-server`, `mlx_lm.server`) áp chat template của Qwen như Tuần 13, nên cả đoạn tài liệu nằm giữa `<|im_start|>user` và `<|im_end|>`. Thư viện Ollama có cả tag `qwen2.5:1.5b-instruct` lẫn [qwen2.5:1.5b](https://ollama.com/library/qwen2.5:1.5b); trang của tag sau ghi 1,54B tham số, Q4\_K\_M, 986 MB và template dùng `<|im_start|>`. Mỗi chunk thêm vào prompt làm tăng thời gian prefill, nên số chunk k là một nút đánh đổi giữa độ đủ thông tin và tốc độ.

### 3. Chunking: cắt tài liệu thành đoạn

**Vì sao cần:** một quy chế 40 trang không nhét vừa prompt của model nhỏ, và cũng không vừa đầu vào của model embedding: [multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large) cắt mọi văn bản dài hơn 512 token. Ngay cả khi vừa, một vector cho cả 40 trang là trung bình của quá nhiều chủ đề, nên không giống hẳn câu hỏi nào. Ta cắt tài liệu thành chunk, và đơn vị truy xuất là chunk.

**Trực giác:** có ba cách cắt phổ biến.

- Theo ký tự (hoặc token): cắt cứng mỗi S ký tự. Đơn giản, nhưng hay cắt giữa từ, giữa số.
- Theo câu: gom câu cho tới khi sắp vượt S. Không bao giờ cắt giữa câu.
- Có chồng lấn (overlap): chunk sau lặp lại o ký tự (hoặc vài câu) cuối của chunk trước, để một ý nằm vắt qua ranh giới vẫn còn nguyên ở ít nhất một chunk.

Chọn S là một đánh đổi. Chunk nhỏ thì vector sắc nét, tìm trúng, nhưng thiếu ngữ cảnh: chunk "Nghỉ ốm quá 30 ngày cần trưởng phòng duyệt" không nói nó thuộc văn bản nào. Chunk lớn thì đủ ngữ cảnh nhưng vector bị pha loãng, và mỗi chunk đưa vào prompt tốn nhiều token hơn. Overlap giảm rủi ro cắt đôi một ý, đổi lại kho to hơn và các chunk gần trùng nhau có thể cùng lọt top-k. Không có số đúng cho mọi kho; con số tham khảo duy nhất trong bài này là bài contextual retrieval của Anthropic (mục 8), nơi phép tính chi phí giả định chunk 800 token.

**Ví dụ tính tay:** văn bản dài L = 217 ký tự. Cắt S = 60, không chồng: số chunk = ⌈217/60⌉ = 4. Cắt S = 60, chồng o = 20: bước nhảy 60 − 20 = 40, chunk bắt đầu ở vị trí 0, 40, 80, 120, 160, tức 5 chunk. Tổng ký tự lưu: 4 chunk đầy × 60 + chunk cuối (217 − 160 = 57) = 297, tức phình 297/217 ≈ 1,37 lần.

**Công thức:** với độ dài L, cỡ chunk S, chồng lấn o < S:

```latex
n_{\text{chunk}} = \left\lceil \frac{L - o}{S - o} \right\rceil, \qquad \text{hệ số phình} \approx \frac{S}{S - o}
```

**Code chạy được:**

```python
# s3_chunk.py — ba cách chia chunk cho văn bản tiếng Việt
import re

TEXT = ("Điều 5. Nghỉ phép năm. Nhân viên làm đủ 12 tháng được nghỉ 14 ngày. "
        "Cứ 5 năm thâm niên được cộng thêm 1 ngày. "
        "Điều 6. Nghỉ ốm. Nghỉ ốm có giấy bác sĩ không trừ vào phép năm. "
        "Nghỉ ốm quá 30 ngày cần trưởng phòng duyệt.")

def by_chars(t, size, overlap=0):
    """cắt cứng mỗi `size` ký tự; bước nhảy = size - overlap"""
    step = size - overlap
    return [t[i:i + size] for i in range(0, max(len(t) - overlap, 1), step)]

def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]

def by_sentences(t, max_chars, overlap_sent=0):
    """gom câu cho tới khi vượt max_chars; chunk sau lặp lại `overlap_sent` câu cuối của chunk trước"""
    out, cur = [], []
    for s in sentences(t):
        if cur and len(" ".join(cur + [s])) > max_chars:
            out.append(" ".join(cur))
            cur = cur[-overlap_sent:] if overlap_sent else []
        cur.append(s)
    if cur:
        out.append(" ".join(cur))
    return out

print(f"Văn bản: {len(TEXT)} ký tự, {len(sentences(TEXT))} câu\n")
for name, chunks in [("A. 60 ký tự, không chồng lấn", by_chars(TEXT, 60)),
                     ("B. 60 ký tự, chồng 20", by_chars(TEXT, 60, 20)),
                     ("C. theo câu, tối đa 110 ký tự", by_sentences(TEXT, 110)),
                     ("D. theo câu, tối đa 110 ký tự, chồng 1 câu", by_sentences(TEXT, 110, 1))]:
    print(f"{name}: {len(chunks)} chunk, tổng {sum(map(len, chunks))} ký tự")
    for c in chunks:
        print(f"   |{c}|")
```

Kết quả thật:

```text
Văn bản: 217 ký tự, 8 câu

A. 60 ký tự, không chồng lấn: 4 chunk, tổng 217 ký tự
   |Điều 5. Nghỉ phép năm. Nhân viên làm đủ 12 tháng được nghỉ 1|
   |4 ngày. Cứ 5 năm thâm niên được cộng thêm 1 ngày. Điều 6. Ng|
   |hỉ ốm. Nghỉ ốm có giấy bác sĩ không trừ vào phép năm. Nghỉ ố|
   |m quá 30 ngày cần trưởng phòng duyệt.|
B. 60 ký tự, chồng 20: 5 chunk, tổng 297 ký tự
   |Điều 5. Nghỉ phép năm. Nhân viên làm đủ 12 tháng được nghỉ 1|
   |12 tháng được nghỉ 14 ngày. Cứ 5 năm thâm niên được cộng thê|
   |m niên được cộng thêm 1 ngày. Điều 6. Nghỉ ốm. Nghỉ ốm có gi|
   |hỉ ốm. Nghỉ ốm có giấy bác sĩ không trừ vào phép năm. Nghỉ ố|
   |vào phép năm. Nghỉ ốm quá 30 ngày cần trưởng phòng duyệt.|
C. theo câu, tối đa 110 ký tự: 2 chunk, tổng 216 ký tự
   |Điều 5. Nghỉ phép năm. Nhân viên làm đủ 12 tháng được nghỉ 14 ngày. Cứ 5 năm thâm niên được cộng thêm 1 ngày.|
   |Điều 6. Nghỉ ốm. Nghỉ ốm có giấy bác sĩ không trừ vào phép năm. Nghỉ ốm quá 30 ngày cần trưởng phòng duyệt.|
D. theo câu, tối đa 110 ký tự, chồng 1 câu: 3 chunk, tổng 304 ký tự
   |Điều 5. Nghỉ phép năm. Nhân viên làm đủ 12 tháng được nghỉ 14 ngày. Cứ 5 năm thâm niên được cộng thêm 1 ngày.|
   |Cứ 5 năm thâm niên được cộng thêm 1 ngày. Điều 6. Nghỉ ốm. Nghỉ ốm có giấy bác sĩ không trừ vào phép năm.|
   |Nghỉ ốm có giấy bác sĩ không trừ vào phép năm. Nghỉ ốm quá 30 ngày cần trưởng phòng duyệt.|
```

Đọc kết quả. Cách A cắt "14 ngày" thành "1" và "4 ngày": hỏi "được nghỉ bao nhiêu ngày" thì không chunk nào chứa đủ câu trả lời. Cách B vá được chỗ đó (chunk 2 có "14 ngày") nhưng vẫn cắt giữa từ. Cách C giữ nguyên mỗi điều khoản và gọn nhất. Cách D an toàn hơn C nhưng chunk 2 trộn Điều 5 với Điều 6, còn chunk 3 mất tiêu đề "Điều 6. Nghỉ ốm". (Bộ tách câu bằng dấu chấm cũng coi "Điều 5." là một câu, nên đếm ra 8 câu; văn bản thật có số thập phân và tên viết tắt sẽ cần bộ tách kỹ hơn.)

**Liên hệ LLM:** đơn vị thật của giới hạn là token, không phải ký tự. Hãy đo độ dài chunk bằng tokenizer của chính model embedding, vì cùng một đoạn tiếng Việt có thể ra số token khác nhau ở hai tokenizer. Chunk 3 của cách D là ví dụ đúng của vấn đề mà contextual retrieval (mục 8) giải quyết: chunk đúng nội dung nhưng mất ngữ cảnh nó thuộc về.

### 4. Embedding và độ tương tự cosine

**Vì sao cần:** đếm từ trùng (mục 2) hỏng ngay khi người hỏi dùng từ khác tài liệu: hỏi "được nghỉ mát mấy hôm" trong khi quy chế viết "nghỉ phép 14 ngày" thì chỉ trùng mỗi chữ "nghỉ". Ta cần một cách đo "gần về nghĩa".

**Trực giác:** model embedding biến mỗi đoạn văn thành một vector cố định độ dài, train sao cho câu hỏi và đoạn trả lời nó có vector chỉ cùng hướng. Giống embedding token ở Tuần 9, nhưng cho cả đoạn. Độ giống là góc giữa hai vector: cùng hướng thì cosine gần 1, vuông góc thì 0. Cosine bỏ qua độ dài vector, nên một đoạn dài gấp đôi nói cùng chuyện không được cộng điểm chỉ vì dài.

**Ví dụ tính tay:** giả sử vector chỉ có 3 chiều, ý nghĩa lần lượt là "nghỉ/phép", "ăn uống", "thời gian/số ngày". Câu hỏi q = (2, 0, 1).

- d1 "nghỉ phép 14 ngày" = (3, 0, 1): q·d1 = 6 + 0 + 1 = 7; |q| = √5 ≈ 2,236; |d1| = √10 ≈ 3,162; cos = 7 / 7,071 ≈ 0,990.
- d2 "căng tin mở 7–14 giờ" = (0, 2, 1): q·d2 = 1; |d2| = √5; cos = 1/5 = 0,200.
- d3 "nghỉ ốm có giấy" = (1, 0, 0): q·d3 = 2; cos = 2/√5 ≈ 0,894.
- d4 = 2 × d1 = (6, 0, 2): tích vô hướng tăng gấp đôi thành 14, nhưng cos vẫn 0,990.

Xếp hạng theo cos: d1 > d3 > d2. Nếu dùng tích vô hướng thô, d4 đứng đầu chỉ vì "dài".

**Công thức:**

```latex
\cos(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a} \cdot \mathbf{b}}{\lVert \mathbf{a} \rVert \, \lVert \mathbf{b} \rVert}, \qquad \lVert \mathbf{a} \rVert = \lVert \mathbf{b} \rVert = 1 \;\Rightarrow\; \lVert \mathbf{a} - \mathbf{b} \rVert^2 = 2 - 2\cos(\mathbf{a}, \mathbf{b})
```

Vế phải nói: nếu chuẩn hóa mọi vector về độ dài 1 trước khi lưu, thì cosine chính là tích vô hướng, và xếp theo cosine cao nhất cũng là xếp theo khoảng cách Euclid nhỏ nhất. Vì vậy các kho vector chỉ cần tính tích vô hướng.

**Code chạy được:**

```python
# s4_cosine.py — độ tương tự cosine trên vector 3 chiều gõ tay
# chiều 0 ~ "nghỉ/phép", chiều 1 ~ "ăn uống", chiều 2 ~ "thời gian/số ngày" (model thật có 1024 chiều, không ai đặt tên)
import numpy as np

q = np.array([2., 0., 1.])                      # "nghỉ phép bao nhiêu ngày?"
D = {"d1 nghỉ phép 14 ngày":        np.array([3., 0., 1.]),
     "d2 căng tin mở 7-14 giờ":     np.array([0., 2., 1.]),
     "d3 nghỉ ốm có giấy":          np.array([1., 0., 0.]),
     "d4 = 2 x d1 (văn bản dài hơn)": np.array([6., 0., 2.])}

def cos(a, b):
    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))

for k, d in D.items():
    print(f"{k:32s} dot = {q @ d:5.1f}   cos = {cos(q, d):.3f}")

# chuẩn hóa về độ dài 1 thì dot = cos, và khoảng cách Euclid bình phương = 2 - 2 cos
qn = q / np.linalg.norm(q)
d1n = D["d1 nghỉ phép 14 ngày"] / np.linalg.norm(D["d1 nghỉ phép 14 ngày"])
print(f"sau chuẩn hóa: dot = {qn @ d1n:.3f}, |q-d1|^2 = {np.sum((qn - d1n) ** 2):.3f}, 2 - 2cos = {2 - 2 * (qn @ d1n):.3f}")
```

Kết quả thật:

```text
d1 nghỉ phép 14 ngày             dot =   7.0   cos = 0.990
d2 căng tin mở 7-14 giờ          dot =   1.0   cos = 0.200
d3 nghỉ ốm có giấy               dot =   2.0   cos = 0.894
d4 = 2 x d1 (văn bản dài hơn)    dot =  14.0   cos = 0.990
sau chuẩn hóa: dot = 0.990, |q-d1|^2 = 0.020, 2 - 2cos = 0.020
```

**Model embedding thật cho tiếng Việt.** Hai model mở đa ngôn ngữ hay dùng, số liệu lấy từ model card:

| Model | Số chiều | Độ dài tối đa | Ngôn ngữ (theo card) | Lưu ý khi dùng | Giấy phép |
| --- | --- | --- | --- | --- | --- |
| [intfloat/multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large) | 1024 (24 lớp) | 512 token, dài hơn bị cắt | khoảng 100, kế thừa từ xlm-roberta | phải thêm tiền tố ` query:  ` cho câu hỏi và ` passage:  ` cho đoạn, kể cả văn bản không phải tiếng Anh | MIT |
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | 1024 | 8192 token | hơn 100 | không cần thêm chỉ dẫn vào câu hỏi; cùng lúc cho vector dense, trọng số sparse và multi-vector | MIT |

Cả hai card ghi số ngôn ngữ nhưng không có bảng điểm riêng cho tiếng Việt (bảng Mr. TyDi của e5 không có tiếng Việt). Vì vậy Lab 13 yêu cầu bạn tự đo recall trên bộ câu hỏi tiếng Việt của mình (mục 8) thay vì tin con số chung.

**Liên hệ LLM:** model embedding là một model riêng, nhỏ hơn model sinh và không sinh chữ. Ollama có sẵn [bge-m3](https://ollama.com/library/bge-m3) (567M tham số, tải 1,2 GB, `ollama pull bge-m3`, gọi `POST /api/embed`). Server OpenAI-compatible của Ollama cũng có `/v1/embeddings` ([tài liệu](https://ollama.readthedocs.io/en/openai/)), nên code gọi `client.embeddings.create(model=..., input=[...])` giống hệt cách gọi chat ở Tuần 13. Quy tắc vàng: chunk và câu hỏi phải embed bằng cùng một model (và cùng tiền tố, nếu model yêu cầu). Đổi model thì phải embed lại toàn bộ kho.

### 5. Tìm kiếm vector: brute force và ANN

**Vì sao cần:** có vector rồi, mỗi câu hỏi phải tìm k chunk có cosine cao nhất trong N chunk. Với kho vài nghìn chunk của Lab 13, so với tất cả là đủ nhanh. Với hàng chục triệu chunk, mỗi câu hỏi phải đọc toàn bộ kho, và ta cần cách chỉ nhìn một phần nhỏ.

**Trực giác:** brute force (tìm vét cạn) nhân vector câu hỏi với cả ma trận N × d rồi lấy k số lớn nhất; kết quả chính xác. ANN (approximate nearest neighbor, láng giềng gần nhất xấp xỉ) chấp nhận đôi khi bỏ sót một hàng xóm thật để đổi lấy việc chỉ quét một phần kho. Hai ý tưởng phổ biến:

- Chia cụm (IVF, inverted file): chạy k-means chia kho thành C cụm. Lúc hỏi, tìm vài cụm có tâm gần câu hỏi nhất (nprobe cụm), rồi chỉ so trong các cụm đó. Giống tìm sách: đi thẳng tới kệ "Tin học" thay vì đọc gáy mọi cuốn trong thư viện.
- Đồ thị (HNSW): nối mỗi vector với vài hàng xóm gần, xếp thành nhiều tầng, tầng trên thưa như bản đồ quốc lộ, tầng dưới dày như đường hẻm. Lúc hỏi, đi tham lam từ tầng trên xuống, mỗi bước nhảy sang hàng xóm gần câu hỏi hơn. Bài [HNSW](https://arxiv.org/abs/1603.09320v2) (Malkov và Yashunin, 2016) nói việc bắt đầu từ tầng trên cùng với tách tầng theo tỉ lệ cho độ phức tạp tăng theo logarit của N.

[Faiss](https://github.com/facebookresearch/faiss) (facebookresearch, C++ có wrapper Python/numpy, giấy phép MIT) là thư viện hay dùng nhất cho việc này; README của nó nêu cả tìm chính xác lẫn HNSW và NSG, còn [bài mô tả](https://arxiv.org/abs/2401.08281v2) (Douze và cộng sự, 2024) gọi nó là "bộ công cụ các phương pháp lập chỉ mục" cho tìm kiếm, phân cụm và nén vector. Sandbox soạn bài không cài được Faiss, nên code dưới đây tự viết IVF bằng numpy để thấy đánh đổi.

**Ví dụ tính tay:** N = 100.000 chunk, d = 384 chiều. Brute force tốn N × d = 38,4 triệu phép nhân-cộng mỗi câu hỏi, và phải đọc 100.000 × 384 × 4 byte ≈ 146 MiB. IVF với C = 256 cụm: so với 256 tâm (98.304 phép tính), rồi quét nprobe cụm, mỗi cụm trung bình 100.000/256 ≈ 391 vector. nprobe = 4 thì quét khoảng 1.563 vector, tức 1,6% kho: khoảng (256 + 1.563) × 384 ≈ 0,7 triệu phép tính, ít hơn brute force khoảng 55 lần.

**Công thức:** chi phí mỗi câu hỏi, bỏ qua phần lấy top-k:

```latex
\text{brute force: } O(N d), \qquad \text{IVF: } O\!\left(C d + \text{nprobe} \cdot \tfrac{N}{C} \cdot d\right), \qquad \text{HNSW: } \sim O(d \log N)
```

Lấy top-k từ N điểm bằng `argpartition` tốn O(N), rồi xếp k phần tử đó tốn O(k log k); không cần xếp cả N (O(N log N)).

**Code chạy được:**

```python
# s5_search.py — tìm top-k: brute force (chính xác) và IVF đơn giản (xấp xỉ, ý tưởng chia cụm)
import time
import numpy as np

rng = np.random.default_rng(16)
N, d, k = 100_000, 384, 10
centers = rng.normal(size=(200, d))                         # dữ liệu giả có cấu trúc cụm, như embedding thật
X = centers[rng.integers(0, 200, N)] + 3.0 * rng.normal(size=(N, d))
X = (X / np.linalg.norm(X, axis=1, keepdims=True)).astype(np.float32)   # chuẩn hóa: dot = cos
Q = centers[rng.integers(0, 200, 100)] + 3.0 * rng.normal(size=(100, d))   # 100 câu hỏi mới, cùng phân phối
Q = (Q / np.linalg.norm(Q, axis=1, keepdims=True)).astype(np.float32)
print(f"Kho: {N:,} vector x {d} chiều float32 = {X.nbytes / 2**20:.0f} MiB")

def topk(scores, k):
    idx = np.argpartition(-scores, k)[:k]                   # O(N) để lấy k phần tử lớn nhất (chưa xếp)
    return idx[np.argsort(-scores[idx])]                     # xếp k phần tử đó: O(k log k)

# --- brute force: so với cả N vector
t = time.perf_counter()
exact = [topk(X @ q, k) for q in Q]
t_bf = (time.perf_counter() - t) / len(Q)
print(f"Brute force: {t_bf * 1e3:.2f} ms/câu hỏi, {N * d / 1e6:.1f} triệu phép nhân-cộng/câu hỏi")

# --- IVF: k-means chia kho thành C cụm; lúc hỏi chỉ quét nprobe cụm gần nhất
C = 256
cent = X[rng.choice(N, C, replace=False)].copy()
for _ in range(8):                                           # vài vòng k-means (dùng dot vì đã chuẩn hóa)
    assign = np.argmax(X @ cent.T, axis=1)
    for c in range(C):
        m = X[assign == c]
        if len(m):
            v = m.mean(0); cent[c] = v / np.linalg.norm(v)
lists = [np.where(assign == c)[0] for c in range(C)]

for nprobe in [1, 4, 16, 64]:
    t = time.perf_counter(); hit = 0; scanned = 0
    for q, ex in zip(Q, exact):
        cl = topk(cent @ q, nprobe)                          # cụm gần câu hỏi nhất
        cand = np.concatenate([lists[c] for c in cl])
        got = cand[topk(X[cand] @ q, min(k, len(cand)))]
        hit += len(set(got) & set(ex)); scanned += len(cand)
    dt = (time.perf_counter() - t) / len(Q)
    print(f"IVF C={C}, nprobe={nprobe:2d}: quét {scanned / len(Q):7.0f} vector ({scanned / len(Q) / N:5.1%}), "
          f"{dt * 1e3:.2f} ms, recall@{k} so với brute force = {hit / (k * len(Q)):.3f}")
```

Kết quả thật (thời gian dao động giữa các lần chạy; một lần khác brute force đo được 8,3 ms):

```text
Kho: 100,000 vector x 384 chiều float32 = 146 MiB
Brute force: 11.47 ms/câu hỏi, 38.4 triệu phép nhân-cộng/câu hỏi
IVF C=256, nprobe= 1: quét     437 vector ( 0.4%), 0.21 ms, recall@10 so với brute force = 0.598
IVF C=256, nprobe= 4: quét    1517 vector ( 1.5%), 0.79 ms, recall@10 so với brute force = 0.726
IVF C=256, nprobe=16: quét    6210 vector ( 6.2%), 3.59 ms, recall@10 so với brute force = 0.808
IVF C=256, nprobe=64: quét   24874 vector (24.9%), 14.86 ms, recall@10 so với brute force = 0.937
```

Đọc kết quả. Tăng nprobe thì recall tăng (0,60 → 0,94) nhưng phải quét nhiều hơn: đó là nút đánh đổi tốc độ–độ chính xác của mọi ANN. Ở nprobe = 64, IVF tự viết còn chậm hơn brute force dù chỉ quét 25% kho, vì `X @ q` trên cả ma trận chạy bằng BLAS rất nhanh, còn `X[cand]` phải chép dữ liệu và vòng lặp Python có chi phí riêng. Dữ liệu ở đây là dữ liệu giả; recall trên embedding thật sẽ khác.

**Liên hệ LLM:** với kho Lab 13 (36 chunk ở kho mẫu, vài nghìn chunk nếu dùng tài liệu của bạn; vector 384 chiều của e5-small, hoặc 1024 chiều nếu đổi sang bge-m3), ma trận nhiều nhất vài chục MB và brute force tốn dưới 1 ms (sandbox đo 0,54 ms cho 5.000 × 1024 float32, 19,5 MiB), nên cứ dùng numpy cho đơn giản và chính xác. Thời gian truy xuất khi đó nhỏ hơn nhiều so với thời gian Qwen prefill vài nghìn token ngữ cảnh (Tuần 13). Chỉ khi kho lên hàng triệu chunk mới cần ANN.

### 6. BM25: tìm theo từ khóa, làm cho đúng

**Vì sao cần:** embedding giỏi bắt nghĩa nhưng hay trượt với mã số, tên riêng, số hiệu văn bản: hỏi "Điều 6" hay "lỗi E-1042" thì cần khớp đúng chuỗi. Tìm theo từ khóa làm tốt việc đó, miễn là đếm từ thông minh hơn "số từ trùng" ở mục 2. BM25 là cách đếm đó; thư viện tìm kiếm Lucene có sẵn nó dưới tên BM25Similarity.

**Trực giác:** ba ý, mỗi ý sửa một lỗi của đếm thô.

- Từ hiếm đáng giá hơn từ phổ biến (IDF): từ "nghỉ" có trong mọi tài liệu nên khớp nó gần như không nói gì; từ "phép" chỉ có trong 2/3 tài liệu nên đáng giá hơn.
- Lặp lại có lợi nhưng bão hòa (k1): từ xuất hiện 2 lần tốt hơn 1 lần, nhưng 20 lần không tốt gấp 20 lần. Phần tần số tf/(k1·B + tf) tiến dần về 1, không tăng mãi.
- Tài liệu dài tự nhiên chứa nhiều từ hơn (b): một lần "phép" trong câu 5 từ nặng ký hơn một lần "phép" trong đoạn 10 từ. b = 0 tắt chuẩn hóa độ dài, b = 1 chuẩn hóa hết mức.

**Công thức:** theo [Robertson và Zaragoza (2009)](https://staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf), phương trình 3.15, điểm của tài liệu d với truy vấn q là tổng trên các từ t của q:

```latex
\mathrm{BM25}(q, d) = \sum_{t \in q} \mathrm{IDF}(t)\cdot \frac{tf_{t,d}}{k_1\left((1-b) + b\,\frac{dl}{avgdl}\right) + tf_{t,d}}, \qquad \mathrm{IDF}(t) = \ln\!\left(1 + \frac{N - n_t + 0.5}{n_t + 0.5}\right)
```

tf là số lần t xuất hiện trong d, dl là độ dài d (số từ), avgdl là độ dài trung bình, N là số tài liệu, n\_t là số tài liệu chứa t. Bài gốc viết IDF là log((N − n + 0,5)/(n + 0,5)); dạng đó âm khi t có trong hơn nửa số tài liệu. [Lucene](https://lucene.apache.org/core/10_4_0/core/org/apache/lucene/search/similarities/BM25Similarity.html) cộng thêm 1 bên trong log (dạng ở trên) để IDF luôn không âm, với mặc định k1 = 1,2 và b = 0,75. Robertson và Zaragoza ghi các giá trị 0,5 < b < 0,8 và 1,2 < k1 < 2 là "khá tốt trong nhiều trường hợp". Nhiều tài liệu nhân thêm hệ số (k1 + 1) ở tử số; hằng số đó không đổi thứ hạng.

**Ví dụ tính tay:** ba tài liệu, tách theo âm tiết:

- d0 "nghỉ phép năm 14 ngày" (dl = 5)
- d1 "nghỉ ốm có giấy bác sĩ không trừ phép năm" (dl = 10)
- d2 "căng tin nghỉ trưa từ 11 giờ" (dl = 7)

Truy vấn "nghỉ phép". N = 3, avgdl = 22/3 ≈ 7,333, k1 = 1,2, b = 0,75.

1. IDF: "nghỉ" có trong cả 3 tài liệu: ln(1 + 0,5/3,5) = ln 1,1429 ≈ 0,1335. "phép" có trong 2: ln(1 + 1,5/2,5) = ln 1,6 ≈ 0,4700.
2. d0: B = 0,25 + 0,75 × 5/7,333 = 0,7614; k1·B = 0,9136; mỗi từ tf = 1 nên phần tần số = 1/1,9136 = 0,5226. Điểm = (0,1335 + 0,4700) × 0,5226 ≈ 0,3154.
3. d1: B = 0,25 + 0,75 × 10/7,333 = 1,2727; phần tần số = 1/(1,5273 + 1) = 0,3957. Điểm = 0,6035 × 0,3957 ≈ 0,2388. Cùng khớp hai từ như d0 nhưng dài gấp đôi nên thấp hơn.
4. d2: chỉ khớp "nghỉ". B = 0,9659; phần tần số = 1/2,1591 = 0,4632. Điểm = 0,1335 × 0,4632 ≈ 0,0618.

**Tách từ tiếng Việt.** Tiếng Việt viết cách theo âm tiết, không theo từ: "nghỉ phép" là một từ gồm hai âm tiết. Tách theo dấu cách thì "nghỉ" trong "nghỉ trưa" cũng khớp, như d2 ở trên. Bộ tách từ như [underthesea](https://underthesea.readthedocs.io/en/v1.1.8/readme.html) gom âm tiết thành từ; ví dụ trong README của nó, `word_tokenize("Chàng trai 9X Quảng Trị khởi nghiệp từ nấm sò", format="text")` trả về `'Chàng_trai 9X Quảng_Trị khởi_nghiệp từ nấm sò'`. Sandbox không cài được underthesea, nên code dưới đây tách từ ghép bằng tay theo đúng định dạng gạch dưới đó.

**Code chạy được:**

```python
# s6_bm25.py — BM25 viết tay, so tách theo âm tiết và theo từ ghép
import math, re
from collections import Counter

def bm25_index(docs_tok):
    N = len(docs_tok)
    df = Counter(t for d in docs_tok for t in set(d))          # số tài liệu chứa từ t
    avgdl = sum(map(len, docs_tok)) / N
    return N, df, avgdl

def idf(t, N, df):
    n = df.get(t, 0)
    return math.log(1 + (N - n + 0.5) / (n + 0.5))             # dạng IDF của Lucene, luôn >= 0

def bm25(q_tok, d_tok, N, df, avgdl, k1=1.2, b=0.75):
    tf, dl = Counter(d_tok), len(d_tok)
    B = (1 - b) + b * dl / avgdl                                # chuẩn hóa độ dài
    return sum(idf(t, N, df) * tf[t] / (k1 * B + tf[t]) for t in q_tok if tf[t])

def syllables(s):                                              # tách theo âm tiết: chữ thường, bỏ dấu câu
    return re.findall(r"\w+", s.lower())

DOCS = ["Nghỉ phép năm 14 ngày.",
        "Nghỉ ốm có giấy bác sĩ không trừ phép năm.",
        "Căng tin nghỉ trưa từ 11 giờ."]
# tách từ ghép bằng tay, cùng định dạng gạch dưới mà underthesea in ra (format="text")
DOCS_WORDS = ["nghỉ_phép năm 14 ngày",
              "nghỉ_ốm có giấy bác_sĩ không trừ phép_năm",
              "căng_tin nghỉ_trưa từ 11 giờ"]

for name, docs, q in [("âm tiết", [syllables(d) for d in DOCS], syllables("Nghỉ phép?")),
                      ("từ ghép", [d.split() for d in DOCS_WORDS], ["nghỉ_phép"])]:
    N, df, avgdl = bm25_index(docs)
    print(f"--- tách theo {name}: truy vấn {q}, N={N}, avgdl={avgdl:.3f}")
    for t in q:
        print(f"    idf({t}) = {idf(t, N, df):.4f}  (df={df.get(t, 0)})")
    for i, d in enumerate(docs):
        print(f"    d{i} (dl={len(d):2d}): BM25 = {bm25(q, d, N, df, avgdl):.4f}")
```

Kết quả thật:

```text
--- tách theo âm tiết: truy vấn ['nghỉ', 'phép'], N=3, avgdl=7.333
    idf(nghỉ) = 0.1335  (df=3)
    idf(phép) = 0.4700  (df=2)
    d0 (dl= 5): BM25 = 0.3154
    d1 (dl=10): BM25 = 0.2388
    d2 (dl= 7): BM25 = 0.0618
--- tách theo từ ghép: truy vấn ['nghỉ_phép'], N=3, avgdl=5.333
    idf(nghỉ_phép) = 0.9808  (df=1)
    d0 (dl= 4): BM25 = 0.4966
    d1 (dl= 7): BM25 = 0.0000
    d2 (dl= 5): BM25 = 0.0000
```

Đọc kết quả. Tách theo từ ghép loại được d2 (căng tin "nghỉ trưa"), đúng ý. Nhưng nó cũng loại luôn d1, trong khi d1 (nghỉ ốm "không trừ phép năm") có liên quan, vì "phép\_năm" và "nghỉ\_phép" là hai token khác nhau. Tách âm tiết bắt nhiều hơn nhưng nhiễu hơn; tách từ ghép chính xác hơn nhưng dễ sót, và phụ thuộc vào bộ tách từ tách đúng. Một cách thực dụng là đưa cả âm tiết lẫn từ ghép vào chỉ mục. Chọn cách nào thì hãy đo bằng recall ở mục 8 trên câu hỏi thật.

**Liên hệ LLM:** BM25 không cần GPU, không cần model, không phải embed lại khi đổi model sinh, nên là đường cơ sở phải có trong Lab 13: mọi cải tiến bằng embedding đều phải thắng được nó. Tokenizer BPE của Qwen (Tuần 9) cũng cắt tiếng Việt thành mảnh không trùng âm tiết, nhưng đó là việc của model; BM25 dùng bộ tách riêng của nó, và câu hỏi phải đi qua đúng bộ tách đã dùng cho kho.

### 7. Hybrid: gộp vector và BM25 bằng Reciprocal Rank Fusion

**Vì sao cần:** vector bắt được "nghỉ mát" ≈ "nghỉ phép", BM25 bắt được "E-1042". Muốn cả hai, ta chạy cả hai rồi gộp. Nhưng không cộng thẳng điểm được: cosine nằm trong khoảng −1 đến 1 (thực tế hay dồn vào một dải hẹp), còn BM25 không có trần và phụ thuộc độ dài truy vấn.

**Trực giác:** bỏ điểm, chỉ giữ thứ hạng. Mỗi danh sách "bỏ phiếu" cho tài liệu, phiếu ở hạng cao nặng hơn phiếu ở hạng thấp nhưng giảm chậm. Tài liệu được cả hai danh sách đưa lên sẽ thắng tài liệu chỉ một danh sách thích. Bài [Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) (Cormack, Clarke, Büttcher, SIGIR 2009) đề xuất cách này. Bài cố định k = 60 sau một thí nghiệm thăm dò, ghi rằng 60 gần tối ưu và kết quả không nhạy với giá trị chính xác. Hằng số k giới hạn việc một hệ xếp một tài liệu rất cao lấn át kết quả gộp. Trên các run TREC, RRF cho MAP tốt hơn cả run đơn lẻ tốt nhất lẫn cách gộp Condorcet (như tên bài); mức cải thiện cụ thể xem bảng kết quả trong bài.

**Công thức:** với tập danh sách xếp hạng R, r(d) là hạng của d trong danh sách r (hạng 1 là đầu); tài liệu không có trong một danh sách thì không nhận điểm từ danh sách đó:

```latex
\mathrm{RRF}(d) = \sum_{r \in R} \frac{1}{k + r(d)}, \qquad k = 60
```

**Ví dụ tính tay:** vector xếp A, B, C, D; BM25 xếp C, E, A, B.

- A: hạng 1 và hạng 3 → 1/61 + 1/63 = 0,016393 + 0,015873 = 0,032266.
- C: hạng 3 và hạng 1 → cũng 0,032266, hòa với A.
- B: hạng 2 và hạng 4 → 1/62 + 1/64 = 0,016129 + 0,015625 = 0,031754.
- E: chỉ hạng 2 của BM25 → 1/62 = 0,016129.
- D: chỉ hạng 4 của vector → 1/64 = 0,015625.

Kết quả: A = C > B > E > D. Ba tài liệu có mặt trong cả hai danh sách đứng trên. Nếu cộng thẳng điểm gốc, E (9,1 điểm BM25) lại đứng thứ hai chỉ vì thang BM25 to hơn, dù vector không hề tìm thấy nó.

**Code chạy được:**

```python
# s7_rrf.py — gộp hai danh sách xếp hạng bằng Reciprocal Rank Fusion (Cormack và cộng sự, 2009)
from collections import defaultdict

def rrf(rankings, k=60):
    """rankings: list các danh sách id, phần tử đầu là hạng 1"""
    s = defaultdict(float)
    for r in rankings:
        for rank, doc in enumerate(r, 1):
            s[doc] += 1 / (k + rank)
    return sorted(s.items(), key=lambda kv: -kv[1])

# điểm gốc: hai thang đo khác nhau, không cộng thẳng được
vec  = {"A": 0.83, "B": 0.81, "C": 0.79, "D": 0.62}     # cosine, dồn trong khoảng 0,6-0,9
bm25 = {"C": 12.4, "E": 9.1, "A": 3.0, "B": 2.2}        # BM25, không có trần
rank = lambda d: [k for k, _ in sorted(d.items(), key=lambda kv: -kv[1])]
print("Xếp theo vector:", rank(vec), "| theo BM25:", rank(bm25))

naive = defaultdict(float)
for d in (vec, bm25):
    for k_, v in d.items():
        naive[k_] += v
print("Cộng thẳng điểm:", [(k_, round(v, 2)) for k_, v in sorted(naive.items(), key=lambda kv: -kv[1])])

for k in (60, 1):
    print(f"RRF k={k:2d}:", [(d, round(v, 5)) for d, v in rrf([rank(vec), rank(bm25)], k)])
```

Kết quả thật:

```text
Xếp theo vector: ['A', 'B', 'C', 'D'] | theo BM25: ['C', 'E', 'A', 'B']
Cộng thẳng điểm: [('C', 13.19), ('E', 9.1), ('A', 3.83), ('B', 3.01), ('D', 0.62)]
RRF k=60: [('A', 0.03227), ('C', 0.03227), ('B', 0.03175), ('E', 0.01613), ('D', 0.01562)]
RRF k= 1: [('A', 0.75), ('C', 0.75), ('B', 0.53333), ('E', 0.33333), ('D', 0.2)]
```

Với k = 60, khoảng cách giữa hạng 1 và hạng 4 chỉ là 1/61 so với 1/64 (chênh khoảng 5%), nên "có mặt trong nhiều danh sách" quan trọng hơn "đứng đầu một danh sách". Với k = 1, hạng 1 được 1/2 còn hạng 4 được 1/5, nên hạng đầu nặng hơn nhiều. Thứ tự ở ví dụ này không đổi, nhưng khoảng cách thì đổi. A và C hòa; `sorted` giữ thứ tự gặp trước, nên A đứng trước.

**Liên hệ LLM:** RRF không cần train và không cần chuẩn hóa điểm, nên là bước gộp mặc định của Lab 13: lấy top 20 từ mỗi bên, gộp RRF, rồi đưa 4 chunk đầu (mặc định của rag.py) vào prompt. Hệ lớn hơn thường chèn bước rerank (mục 8) vào giữa: gộp ra vài chục ứng viên, rerank, rồi mới chọn chunk cho prompt. bge-m3 tự cho cả vector dense lẫn trọng số sparse kiểu từ khóa (mục 4), nên một model có thể cấp cả hai danh sách để gộp.

### 8. Reranking, contextual retrieval và cách đo truy xuất

**Vì sao cần:** đến đây ta có nhiều nút: cỡ chunk, model embedding, cách tách từ, k. Không đo thì không biết nút nào giúp. Và hai kỹ thuật mạnh nhất để nâng chất lượng truy xuất (rerank, thêm ngữ cảnh cho chunk) đều chỉ đáng làm khi đo thấy chúng giúp.

#### 8a. Đo truy xuất: recall@k và MRR

**Trực giác:** chuẩn bị một bộ câu hỏi, mỗi câu ghi sẵn chunk nào là đúng. recall@k hỏi: trong top k, tìm được bao nhiêu phần chunk đúng? Đây là số quan trọng nhất cho RAG, vì chunk không lọt vào prompt thì model không thể dùng. MRR (mean reciprocal rank) hỏi: chunk đúng đầu tiên nằm sâu cỡ nào? Đúng ở hạng 1 được 1 điểm, hạng 2 được 1/2, không có được 0.

**Công thức:** với Q câu hỏi, Rel\_i là tập chunk đúng của câu i, rank\_i là hạng của chunk đúng đầu tiên:

```latex
\mathrm{recall@}k = \frac{1}{|Q|}\sum_{i} \frac{|\mathrm{top}_k(i) \cap \mathrm{Rel}_i|}{|\mathrm{Rel}_i|}, \qquad \mathrm{MRR} = \frac{1}{|Q|}\sum_{i} \frac{1}{\mathrm{rank}_i}
```

**Ví dụ tính tay:** ba câu hỏi.

| Câu | Top 3 trả về | Chunk đúng | recall@1 | recall@3 | 1/rank |
| --- | --- | --- | --- | --- | --- |
| 1 | c3, c1, c7 | {c1} | 0 | 1 | 1/2 |
| 2 | c2, c5, c9 | {c2, c4} | 1/2 | 1/2 | 1 |
| 3 | c8, c6, c0 | {c4} | 0 | 0 | 0 |
| Trung bình |  |  | 0,167 | 0,500 | MRR = 0,500 |

Câu 2 cho thấy recall chia cho số chunk đúng: tìm được c2 nhưng sót c4 thì chỉ được 1/2. Bài contextual retrieval bên dưới báo cáo "tỉ lệ truy xuất thất bại" = 1 − recall@20.

#### 8b. Reranking bằng cross-encoder

**Trực giác:** model embedding (bi-encoder) mã hóa câu hỏi và chunk riêng rẽ, nên vector chunk tính trước được và tìm rất nhanh, nhưng hai bên không bao giờ "nhìn thấy nhau". Cross-encoder đọc câu hỏi và chunk cùng lúc trong một lượt, attention chạy qua cả hai, rồi cho ra một điểm. Card [bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) mô tả: reranker "dùng câu hỏi và tài liệu làm đầu vào và trực tiếp cho ra độ tương tự thay vì embedding". Chính xác hơn, nhưng mỗi cặp (câu hỏi, chunk) tốn một lượt chạy model, nên không dùng được cho cả kho. Cách làm chuẩn là hai tầng: tìm nhanh lấy vài trăm ứng viên, rerank chỉ trên đó.

**Ví dụ tính tay:** kho 100.000 chunk, rerank top 150. Cross-encoder chạy 150 lượt cho mỗi câu hỏi thay vì 100.000, ít hơn khoảng 667 lần. bge-reranker-v2-m3 có 0,6B tham số (theo card), tức cỡ một phần ba Qwen2.5-1.5B, nên 150 lượt vẫn là một khoản đáng kể trên CPU. Lab 13 không có bước rerank; nếu tự thêm, hãy đo thời gian trên máy bạn.

**Code (lấy từ model card, chưa chạy trong sandbox vì không tải được model):**

```python
# pip install FlagEmbedding
from FlagEmbedding import FlagReranker
reranker = FlagReranker('BAAI/bge-reranker-v2-m3', use_fp16=True)
score = reranker.compute_score(['query', 'passage'])                  # điểm thô, không giới hạn
score = reranker.compute_score(['query', 'passage'], normalize=True)  # qua sigmoid, về [0, 1]
```

Card cho ví dụ điểm thô −5,65234375 và sau sigmoid là 0,0035; kiểm tay: 1/(1 + e^5,652) ≈ 1/285,9 ≈ 0,0035. Card ghi model đa ngôn ngữ, xây từ bge-m3, giấy phép Apache-2.0. Điểm thô chỉ dùng để xếp hạng trong cùng một câu hỏi; đừng đặt ngưỡng cố định khi chưa đo trên dữ liệu của mình.

#### 8c. Contextual retrieval

**Trực giác:** mục 3 đã thấy chunk "Nghỉ ốm quá 30 ngày cần trưởng phòng duyệt" mất tiêu đề. Bài [Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval) của Anthropic (19/9/2024) vá lỗi này: trước khi lập chỉ mục, đưa cả tài liệu lẫn chunk cho một LLM (họ dùng Claude 3 Haiku), yêu cầu viết "một ngữ cảnh ngắn gọn để đặt chunk này vào vị trí của nó trong toàn tài liệu" và "chỉ trả lời bằng ngữ cảnh đó". Ngữ cảnh thường dài 50–100 token, được ghép vào đầu chunk trước khi embed và trước khi lập chỉ mục BM25. Ví dụ của bài: chunk "doanh thu tăng 3% so với quý trước" được thêm ngữ cảnh rằng nó lấy từ hồ sơ SEC về kết quả quý 2/2023 của ACME.

Số liệu của bài, đo bằng tỉ lệ thất bại top-20 (1 − recall@20):

| Cách | Tỉ lệ thất bại | Giảm so với gốc |
| --- | --- | --- |
| Embedding thường (gốc) | 5,7% | — |
| Contextual Embeddings | 3,7% | 35% |
| Contextual Embeddings + Contextual BM25 | 2,9% | 49% |
| Thêm rerank | 1,9% | 67% |

Cấu hình của họ: lấy top 150 chunk, rerank (bằng reranker của Cohere), đưa top 20 vào model; họ đã thử 5, 10 và 20 chunk và thấy 20 tốt nhất. Embedding được thử gồm Gemini và Voyage. Nhờ prompt caching, chi phí sinh ngữ cảnh một lần là 1,02 USD cho mỗi triệu token tài liệu, với giả định chunk 800 token, tài liệu 8 nghìn token, chỉ dẫn 50 token và ngữ cảnh 100 token mỗi chunk.

**Ví dụ tính tay:** giảm 35% nghĩa là (5,7 − 3,7)/5,7 = 2,0/5,7 ≈ 0,351. Giảm 67% là (5,7 − 1,9)/5,7 = 3,8/5,7 ≈ 0,667. Đổi sang recall@20: từ 94,3% lên 98,1%. "Giảm 67% lỗi" nghe lớn hơn nhiều so với "recall tăng 3,8 điểm phần trăm", dù hai câu nói cùng một điều.

**Code chạy được** (recall@k, MRR của bảng trên, và một phiên bản contextual BM25 thu nhỏ với ngữ cảnh viết tay thay cho LLM):

```python
# s8_eval_ctx.py — recall@k, MRR, và thử contextual retrieval với BM25 (chép từ s6_bm25.py)
import math, re
from collections import Counter

def syllables(s):
    return re.findall(r"\w+", s.lower())

def bm25_index(docs_tok):
    df = Counter(t for d in docs_tok for t in set(d))
    return len(docs_tok), df, sum(map(len, docs_tok)) / len(docs_tok)

def bm25(q_tok, d_tok, N, df, avgdl, k1=1.2, b=0.75):
    tf, B = Counter(d_tok), (1 - b) + b * len(d_tok) / avgdl
    return sum(math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5)) * tf[t] / (k1 * B + tf[t]) for t in q_tok if tf[t])

def recall_at_k(ranked, relevant, k):
    return len(set(ranked[:k]) & relevant) / len(relevant)

def mrr(runs):
    """runs: list (ranked, relevant); 1/hạng của tài liệu đúng đầu tiên, 0 nếu không có"""
    tot = 0
    for ranked, rel in runs:
        tot += next((1 / i for i, d in enumerate(ranked, 1) if d in rel), 0)
    return tot / len(runs)

# (a) ba câu hỏi, mỗi câu một danh sách xếp hạng và tập chunk đúng
runs = [(["c3", "c1", "c7"], {"c1"}),          # đúng ở hạng 2
        (["c2", "c5", "c9"], {"c2", "c4"}),    # một đúng ở hạng 1, c4 không có trong top 3
        (["c8", "c6", "c0"], {"c4"})]          # trượt
for k in (1, 3):
    r = sum(recall_at_k(rk, rel, k) for rk, rel in runs) / len(runs)
    print(f"recall@{k} trung bình = {r:.3f}")
print(f"MRR = {mrr(runs):.3f}")

# (b) contextual retrieval: chunk mất ngữ cảnh -> thêm 1 câu ngữ cảnh trước khi lập chỉ mục
chunks = ["Doanh thu tăng 3% so với quý trước.",
          "Doanh thu giảm 5% so với quý trước.",
          "Công ty Minh An có trụ sở ở Đà Nẵng.",
          "Công ty Hải Phong có trụ sở ở Huế."]
context = ["Trích báo cáo quý 2 năm 2023 của công ty Minh An.",
           "Trích báo cáo quý 2 năm 2023 của công ty Hải Phong.",
           "Trích hồ sơ công ty Minh An.",
           "Trích hồ sơ công ty Hải Phong."]
q = syllables("Doanh thu quý 2 của công ty Minh An thay đổi thế nào?")
truth = 0
for name, texts in [("chunk gốc", chunks), ("ngữ cảnh + chunk", [c + " " + x for c, x in zip(context, chunks)])]:
    toks = [syllables(t) for t in texts]
    N, df, avgdl = bm25_index(toks)
    sc = [bm25(q, t, N, df, avgdl) for t in toks]
    ranked = sorted(range(len(texts)), key=lambda i: -sc[i])
    print(f"{name:17s} điểm = {[round(s, 3) for s in sc]} xếp hạng = {ranked} "
          f"-> chunk đúng (0) ở hạng {ranked.index(truth) + 1}")
```

Kết quả thật:

```text
recall@1 trung bình = 0.167
recall@3 trung bình = 0.500
MRR = 0.500
chunk gốc         điểm = [0.98, 0.98, 1.629, 0.623] xếp hạng = [2, 0, 1, 3] -> chunk đúng (0) ở hạng 2
ngữ cảnh + chunk  điểm = [2.333, 1.727, 1.018, 0.136] xếp hạng = [0, 1, 2, 3] -> chunk đúng (0) ở hạng 1
```

Đọc kết quả. Không có ngữ cảnh, hai chunk doanh thu có điểm bằng hệt nhau (0,98), vì không chunk nào nói mình thuộc công ty nào, và chunk hồ sơ Minh An (không trả lời được câu hỏi) lại đứng đầu. Có ngữ cảnh, chunk đúng lên hạng 1 và tách hẳn chunk của Hải Phong. Đây là ví dụ thu nhỏ với ngữ cảnh viết tay; con số thật là bảng của Anthropic ở trên.

**Liên hệ LLM:** trong Lab 13, bước sinh ngữ cảnh có thể do chính Qwen2.5-1.5B-Instruct làm qua server local, không tốn tiền API nhưng tốn thời gian prefill cả tài liệu cho mỗi chunk. Prompt caching là lý do cách này rẻ trong bài của Anthropic: tài liệu nằm ở đầu prompt và giống hệt nhau cho mọi chunk của nó. Khi tự làm, cũng đặt tài liệu trước, chunk sau, để nếu server của bạn tái dùng được KV cache cho phần đầu prompt giống nhau thì nó có cơ hội làm việc đó; hãy đo thời gian prefill để biết.

### 9. Prompt có trích dẫn, và RAG so với ngữ cảnh dài

**Vì sao cần:** truy xuất đúng mới là một nửa. Model vẫn có thể lờ chunk đi và trả lời theo trí nhớ, trộn thêm chi tiết bịa, hoặc cố trả lời khi chunk không chứa câu trả lời. Mục 1 đã nói model không tự có nút "không biết"; prompt phải cấp cho nó nút đó, và bắt nó chỉ ra từng câu lấy từ đâu để người đọc kiểm được.

**Trực giác:** ba thành phần. (1) Đánh số và bao từng chunk bằng thẻ rõ ràng, để model phân biệt đâu là tài liệu, đâu là câu hỏi. (2) Quy tắc trích dẫn cụ thể, có định dạng cố định `[nguồn n]`, để code kiểm được. (3) Một câu thoát chính xác từng chữ ("Tôi không biết.") để model có lựa chọn hợp lệ ngoài việc đoán, và để code nhận ra nó. Đây đúng là đề xuất của bài Kalai và cộng sự ở mục 1 nhưng ở quy mô một prompt: đừng phạt câu "không biết" nặng hơn câu sai.

**Ví dụ tính tay:** nguồn 1 nói 14 ngày phép cơ bản, nguồn 2 nói cứ 5 năm thâm niên cộng 1 ngày. Hỏi "làm 10 năm được bao nhiêu ngày?": 10/5 = 2 ngày cộng thêm, tổng 14 + 2 = 16. Câu trả lời đúng cần cả hai nguồn, nên câu chứa con số 16 lẽ ra phải ghi \[nguồn 1\]\[nguồn 2\].

**Công thức:** không có công thức toán; thay vào đó là hai đại lượng cần đếm khi chấm. Gọi S là tập câu có thông tin trong câu trả lời:

```latex
\text{tỉ lệ có nguồn} = \frac{|\{s \in S : s \text{ có } [\text{nguồn } n] \text{ hợp lệ}\}|}{|S|}, \qquad \text{tỉ lệ từ chối đúng} = \frac{\#\,\text{câu không có đáp án mà model nói "Tôi không biết."}}{\#\,\text{câu không có đáp án}}
```

**Code chạy được:**

```python
# s9_cite.py — prompt yêu cầu trích dẫn [nguồn n] và hàm kiểm tra câu trả lời
import re

SYSTEM = ("Bạn là trợ lý trả lời câu hỏi về quy chế công ty.\n"
          "Quy tắc:\n"
          "1. Chỉ dùng thông tin trong các nguồn được cung cấp, không dùng hiểu biết riêng.\n"
          "2. Cuối mỗi câu có thông tin, ghi nguồn dạng [nguồn n]; nhiều nguồn thì [nguồn 1][nguồn 2].\n"
          "3. Nếu các nguồn không đủ để trả lời, chỉ viết đúng một câu: Tôi không biết.\n"
          "4. Không bịa số nguồn không có trong danh sách.")

def build_user(question, chunks):
    src = "\n\n".join(f"<nguồn {i}>\n{c}\n</nguồn {i}>" for i, c in enumerate(chunks, 1))
    return f"{src}\n\nCâu hỏi: {question}"

def check(answer, n_sources):
    """trả về (hợp lệ?, danh sách vấn đề)"""
    if answer.strip() == "Tôi không biết.":
        return True, ["từ chối trả lời (hợp lệ)"]
    problems = []
    for s in [x for x in re.split(r"(?<=[.!?\]])\s+", answer.strip()) if x]:
        cites = [int(n) for n in re.findall(r"\[nguồn (\d+)\]", s)]
        if not cites:
            problems.append(f"câu không có nguồn: {s!r}")
        problems += [f"nguồn {n} không tồn tại" for n in cites if not 1 <= n <= n_sources]
    return not problems, problems

chunks = ["Nhân viên làm đủ 12 tháng được nghỉ 14 ngày phép năm.",
          "Cứ 5 năm thâm niên được cộng thêm 1 ngày phép."]
print("SYSTEM:\n" + SYSTEM + "\n\nUSER:\n" + build_user("Làm 10 năm thì được nghỉ phép bao nhiêu ngày?", chunks) + "\n")

# ba câu trả lời mẫu (viết tay để thử hàm kiểm tra, không phải output của model)
answers = ["Bạn được 14 ngày phép cơ bản [nguồn 1]. Với 10 năm thâm niên được cộng 2 ngày, tổng 16 ngày [nguồn 2].",
           "Bạn được 16 ngày [nguồn 3]. Ngoài ra còn được thưởng Tết.",
           "Tôi không biết."]
for a in answers:
    ok, why = check(a, len(chunks))
    print(f"{'OK ' if ok else 'LỖI'} | {a}\n      {why}")
```

Kết quả thật:

```text
SYSTEM:
Bạn là trợ lý trả lời câu hỏi về quy chế công ty.
Quy tắc:
1. Chỉ dùng thông tin trong các nguồn được cung cấp, không dùng hiểu biết riêng.
2. Cuối mỗi câu có thông tin, ghi nguồn dạng [nguồn n]; nhiều nguồn thì [nguồn 1][nguồn 2].
3. Nếu các nguồn không đủ để trả lời, chỉ viết đúng một câu: Tôi không biết.
4. Không bịa số nguồn không có trong danh sách.

USER:
<nguồn 1>
Nhân viên làm đủ 12 tháng được nghỉ 14 ngày phép năm.
</nguồn 1>

<nguồn 2>
Cứ 5 năm thâm niên được cộng thêm 1 ngày phép.
</nguồn 2>

Câu hỏi: Làm 10 năm thì được nghỉ phép bao nhiêu ngày?

OK  | Bạn được 14 ngày phép cơ bản [nguồn 1]. Với 10 năm thâm niên được cộng 2 ngày, tổng 16 ngày [nguồn 2].
      []
LỖI | Bạn được 16 ngày [nguồn 3]. Ngoài ra còn được thưởng Tết.
      ['nguồn 3 không tồn tại', "câu không có nguồn: 'Ngoài ra còn được thưởng Tết.'"]
OK  | Tôi không biết.
      ['từ chối trả lời (hợp lệ)']
```

Đọc kết quả. Hàm bắt được số nguồn bịa và câu không nguồn ("thưởng Tết" không có trong tài liệu). Nhưng nó cho câu trả lời 1 qua, dù câu "tổng 16 ngày" dựa vào cả nguồn 1 lẫn nguồn 2 mà chỉ ghi nguồn 2. Kiểm định dạng khác với kiểm nguồn có thật sự đỡ câu đó không; việc sau cần người chấm hoặc LLM-as-judge (Bài giảng 2).

**RAG so với ngữ cảnh dài.** Model mới đọc được hàng trăm nghìn token, nên câu hỏi các lab đang phải trả lời là: có còn cần truy xuất không, hay cứ dán cả kho vào? Hai nguồn trực tiếp:

- [Li và cộng sự (2024)](https://arxiv.org/abs/2407.16833v1), so trên Gemini-1.5-Pro, GPT-4o và GPT-3.5-Turbo: khi đủ tài nguyên, ngữ cảnh dài thắng RAG về điểm trung bình, còn RAG rẻ hơn nhiều. Phương pháp Self-Route của họ để model tự đánh giá và chuyển từng câu hỏi sang RAG hoặc ngữ cảnh dài, giảm đáng kể chi phí mà vẫn giữ được điểm gần bằng ngữ cảnh dài.
- Bài contextual retrieval của Anthropic khuyên: nếu kho dưới 200.000 token (khoảng 500 trang), cứ đưa cả kho vào prompt; prompt caching giảm độ trễ hơn 2 lần và chi phí tới 90%.

Với Qwen2.5-1.5B chạy trên máy 8 GB, ngữ cảnh dài làm KV cache và thời gian prefill tăng rất nhanh, nên RAG vẫn là lựa chọn thực tế. Bài giảng 2 (mục 2–4) đo chuyện này kỹ hơn: model có thật sự dùng được thông tin nằm giữa một ngữ cảnh dài không, và so chi phí hai cách bằng số.

**Liên hệ LLM:** với Qwen, `SYSTEM` đi vào khối `<|im_start|>system`, còn phần nguồn và câu hỏi đi vào khối `user` (Tuần 13, chat template). Đặt nguồn trước câu hỏi để câu hỏi nằm sát chỗ model bắt đầu sinh. Gọi với `temperature` bằng 0 khi chấm, để cùng một câu hỏi cho cùng một câu trả lời giữa hai lần chạy. Model 1,5B tuân quy tắc trích dẫn kém hơn model lớn; hàm `check` ở trên là cách đếm xem nó kém đến đâu trên bộ câu hỏi của bạn.

### Hiểu lầm thường gặp

- **"Có RAG thì hết ảo giác."** Không. RAG chỉ đưa tài liệu vào prompt; model vẫn có thể lờ nó đi, trộn trí nhớ riêng, hoặc trả lời khi chunk không liên quan. Phải đo cả truy xuất (recall@k) lẫn câu trả lời (có nguồn, từ chối đúng).
- **"Cosine 0,9 nghĩa là 90% liên quan."** Không. Cosine chỉ dùng để so thứ hạng trong cùng một model; mỗi model có dải điểm riêng, và điểm của hai model khác nhau không so được. Điểm thô của reranker cũng vậy (mục 8b).
- **"Embedding luôn tốt hơn tìm từ khóa."** Không. Với mã số, tên riêng, số điều khoản, BM25 thường chắc hơn. Bảng của Anthropic cho thấy thêm contextual BM25 vào contextual embedding giảm lỗi từ 3,7% xuống 2,9% (mục 8c).
- **"Chunk càng nhỏ càng chính xác."** Chunk nhỏ tìm trúng hơn nhưng mất ngữ cảnh, và câu trả lời có thể bị cắt đôi như "14 ngày" ở mục 3. Cỡ chunk là nút phải đo.
- **"Tách theo dấu cách là đủ cho tiếng Việt."** Dấu cách tách âm tiết, không tách từ: "nghỉ" trong "nghỉ trưa" khớp với "nghỉ phép". Nhưng tách từ ghép cũng có giá (mục 6 mất d1). Ngoài ra phải bỏ dấu câu, nếu không "năm?" sẽ không khớp "năm." (mục 2).
- **"Cộng điểm vector và điểm BM25 là ra hybrid."** Hai thang đo khác nhau; cộng thẳng thì thang to hơn thắng. Gộp theo hạng bằng RRF (mục 7).
- **"ANN lúc nào cũng nhanh hơn brute force."** Với kho nhỏ, brute force bằng numpy đã dưới 1 ms và chính xác tuyệt đối; IVF tự viết ở mục 5 còn chậm hơn khi nprobe lớn. ANN chỉ đáng khi kho lớn, và luôn đổi lại một phần recall.
- **"Đổi model embedding thì chỉ cần embed câu hỏi bằng model mới."** Vector của hai model nằm trong hai không gian khác nhau. Đổi model là embed lại toàn bộ kho, và nhớ tiền tố ` query:  ` / ` passage:  ` nếu model yêu cầu (multilingual-e5).
- **"Giảm 67% lỗi nghĩa là đúng thêm 67%."** Giảm tương đối trên tỉ lệ lỗi nhỏ: 5,7% xuống 1,9%, tức recall@20 từ 94,3% lên 98,1% (mục 8c). Luôn đổi về số tuyệt đối trước khi kết luận.
- **"Ngữ cảnh dài đã thay thế RAG."** Với kho nhỏ (dưới khoảng 200.000 token) và model lớn, dán cả kho có thể tốt hơn; với kho lớn, model nhỏ chạy local, hoặc khi cần tiết kiệm, RAG vẫn cần. Li và cộng sự (2024) cho thấy cách thực dụng là kết hợp, chọn theo từng câu hỏi.

**Nguồn đã mở khi soạn bài:** [Lewis và cộng sự, RAG (arXiv 2005.11401)](https://arxiv.org/abs/2005.11401v4) · [Kalai và cộng sự, Why Language Models Hallucinate (arXiv 2509.04664)](https://arxiv.org/abs/2509.04664) · [Anthropic, Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval) · [Cormack, Clarke, Büttcher, RRF (SIGIR 2009)](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) · [Robertson và Zaragoza, BM25 and Beyond (2009)](https://staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf) · [Lucene BM25Similarity](https://lucene.apache.org/core/10_4_0/core/org/apache/lucene/search/similarities/BM25Similarity.html) · [Malkov và Yashunin, HNSW (arXiv 1603.09320)](https://arxiv.org/abs/1603.09320v2) · [Faiss (GitHub)](https://github.com/facebookresearch/faiss) · [Douze và cộng sự, The Faiss library (arXiv 2401.08281)](https://arxiv.org/abs/2401.08281v2) · [multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large) · [bge-m3](https://huggingface.co/BAAI/bge-m3) · [bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) · [Ollama bge-m3](https://ollama.com/library/bge-m3) · [Ollama qwen2.5:1.5b](https://ollama.com/library/qwen2.5:1.5b) · [Ollama OpenAI compatibility](https://ollama.readthedocs.io/en/openai/) · [underthesea](https://underthesea.readthedocs.io/en/v1.1.8/readme.html) · [Li và cộng sự, RAG or Long-Context LLMs? (arXiv 2407.16833)](https://arxiv.org/abs/2407.16833v1)

## Bài giảng 2 — Ngữ cảnh dài và đánh giá LLM

Model nhận được 128K token không có nghĩa là nó dùng tốt 128K token, và một con số benchmark cao không có nghĩa là model giỏi. Nửa đầu bài này đo xem model dùng ngữ cảnh dài tới đâu (lost in the middle, needle test, RULER). Nửa sau học cách đo chất lượng LLM sao cho con số đáng tin: benchmark, pass@k, contamination, LLM-as-judge, rubric và độ khớp với người chấm.

Bài này nối với hai tuần trước. Tuần 12 đã tính KV cache của Llama 3 8B (128 KiB mỗi token) và giải thích RoPE; ở đây ta dùng lại hai con số đó chứ không tính lại từ đầu. Tuần 13 đã chấm Lab 10 bằng regex, dùng LLM-as-judge và Fleiss κ cho nhiều người chấm; ở đây ta thêm Cohen κ cho hai người chấm, khoảng tin cậy và các loại bias của giám khảo LLM.

### 1. Vì sao ngữ cảnh dài khó

**Vì sao cần**: các nhà cung cấp quảng cáo cửa sổ 128K hay hơn. Muốn biết khi nào nên nhét cả tài liệu vào prompt, bạn cần biết ba cái giá phải trả: tính toán, bộ nhớ, và việc model chưa từng thấy vị trí xa đến thế khi train.

**Trực giác**: mỗi token phải nhìn mọi token đứng trước nó. Gấp đôi độ dài thì số cặp (token, token) gấp bốn. Phần MLP và các phép chiếu Q, K, V thì chỉ gấp đôi, vì mỗi token đi qua chúng một lần. Vậy với prompt ngắn, attention là phần nhỏ; với prompt rất dài, nó thành phần lớn nhất.

**Ví dụ tính tay**: prompt 1.000 token tạo ma trận điểm 1.000 × 1.000 = 1 triệu ô mỗi head mỗi lớp. Prompt 2.000 token tạo 4 triệu ô, gấp 4. Cùng lúc đó KV cache chỉ gấp 2: theo tuần 12, Llama 3 8B tốn 128 KiB mỗi token, nên 2.000 token tốn 2.000 × 128 KiB ≈ 250 MiB.

**Công thức**: với N tham số, L lớp, độ rộng d và T token trong prompt (prefill, có causal mask nên chỉ tính nửa ma trận):

```latex
\text{FLOPs}_{\text{tuyến tính}} \approx 2NT, \qquad \text{FLOPs}_{\text{attention}} \approx \tfrac{1}{2}\cdot 4\,T^2 d L = 2T^2 dL, \qquad \frac{\text{attention}}{\text{tuyến tính}} \approx \frac{T\,d\,L}{N}
```

Số 4 là hai phép nhân ma trận (QKᵀ và nhân với V), mỗi phép 2 FLOP mỗi lần nhân-cộng. Tỉ lệ cuối tăng tuyến tính theo T: tới một độ dài nào đó, attention vượt cả phần còn lại của model.

Cái giá thứ ba là vị trí. RoPE xoay mỗi cặp chiều thứ i với tần số θ\_i = base^(−2i/d\_head), nên cặp đó lặp lại sau bước sóng λ\_i = 2π · base^(2i/d\_head) vị trí. Cặp có bước sóng dài hơn độ dài lúc train chưa bao giờ quay hết một vòng trong dữ liệu train, nên ở vị trí xa hơn model gặp những góc chưa từng thấy.

```python
import numpy as np

# Llama 3 8B (tuan 12): L=32 lop, d=4096, 32 head Q, head_dim=128, 8 KV head
L, d, N = 32, 4096, 8.03e9
kv_per_token = 2 * L * 8 * 128 * 2          # byte, bf16

print("T        FLOPs tuyen tinh   FLOPs attention   ti le   KV cache   ma tran diem 1 head (fp32)")
for T in [1024, 8192, 32768, 131072]:
    lin = 2 * N * T                      # 2 FLOP moi tham so moi token
    att = 4 * T * T * d * L / 2          # QK^T va AV, chia 2 vi causal mask
    kv = kv_per_token * T / 2**30
    score = T * T * 4 / 2**30            # mot head, mot lop, fp32
    print(f"{T:>6}   {lin:.2e}         {att:.2e}          {att/lin:5.2f}   {kv:6.2f} GiB  {score:8.2f} GiB")

# Buoc song cua RoPE: lambda_i = 2*pi*base^(2i/d_head)
base, dh = 500000.0, 128
i = np.arange(dh // 2)
lam = 2 * np.pi * base ** (2 * i / dh)
print(f"\nRoPE base={base:.0f}: buoc song ngan nhat {lam[0]:.2f}, dai nhat {lam[-1]:,.0f} vi tri")
for Ltrain in [8192, 131072]:
    print(f"  so cap (trong 64) co buoc song dai hon {Ltrain}: {(lam > Ltrain).sum()}")

# YaRN: nhiet do attention sqrt(1/t) = 0.1 ln(s) + 1
for s in [2, 4, 8, 16, 32]:
    print(f"YaRN s={s:>2}: sqrt(1/t) = {0.1*np.log(s)+1:.3f}")
```

Kết quả:

```bash
T        FLOPs tuyen tinh   FLOPs attention   ti le   KV cache   ma tran diem 1 head (fp32)
  1024   1.64e+13         2.75e+11           0.02     0.12 GiB      0.00 GiB
  8192   1.32e+14         1.76e+13           0.13     1.00 GiB      0.25 GiB
 32768   5.26e+14         2.81e+14           0.53     4.00 GiB      4.00 GiB
131072   2.11e+15         4.50e+15           2.14    16.00 GiB     64.00 GiB

RoPE base=500000: buoc song ngan nhat 6.28, dai nhat 2,559,196 vi tri
  so cap (trong 64) co buoc song dai hon 8192: 29
  so cap (trong 64) co buoc song dai hon 131072: 15
YaRN s= 2: sqrt(1/t) = 1.069
YaRN s= 4: sqrt(1/t) = 1.139
YaRN s= 8: sqrt(1/t) = 1.208
YaRN s=16: sqrt(1/t) = 1.277
YaRN s=32: sqrt(1/t) = 1.347
```

Đọc kết quả: ở 8K token attention chỉ bằng 13% phần tuyến tính, nhưng ở 128K nó gấp 2,14 lần. KV cache ở 128K là 16 GiB cho một chuỗi, xấp xỉ bằng cả trọng số bf16 của model (8,03 tỷ × 2 byte ≈ 15 GiB). Lưu ý Llama 3 8B bản gốc chỉ có ngữ cảnh 8K (tuần 12); hai dòng 32K và 128K là phép tính giả định cho cùng kiến trúc. Cột cuối là lý do không ai lưu cả ma trận điểm: [FlashAttention](https://ar5iv.arxiv.org/html/2205.14135) (Dao và cộng sự, 2022) tính attention chính xác theo từng khối, không ghi ma trận T × T ra bộ nhớ HBM, nên bộ nhớ chỉ tăng tuyến tính theo T. Nó không giảm FLOPs; số FLOPs vẫn tăng theo T². Ở 8K token, 29 trong 64 cặp RoPE chưa quay hết một vòng, nên kéo model ra xa hơn độ dài train là đưa các cặp này vào vùng góc lạ.

**Liên hệ LLM**: [YaRN](https://arxiv.org/html/2309.00071v3) (Peng, Quesnelle, Fan, Shippole, 2023) là một cách kéo dài ngữ cảnh cho model dùng RoPE. Nó xây trên Position Interpolation (chia mọi vị trí cho hệ số s = L′/L) và gộp hai ý: "NTK-by-parts" (giữ nguyên các cặp có bước sóng ngắn, chỉ nội suy các cặp bước sóng dài, pha trộn ở giữa), và thêm một nhiệt độ cho softmax với √(1/t) = 0,1 · ln(s) + 1, đúng như dòng s = 8 → 1,208 ở trên. Bài báo nói YaRN cần ít hơn 10 lần số token và 2,5 lần số bước train so với các cách trước, và kéo Llama 2 7B, 13B lên 128K với passkey retrieval trên 99% ở 128K. Tuần 12 đã thấy DeepSeek-V3 ghi `rope_scaling` kiểu `yarn` trong config. Nhưng "có cấu hình 128K" chỉ nói model chạy được ở 128K; dùng tốt hay không phải đo, và đó là việc của mục 2 và 3.

### 2. Lost in the middle: đường cong chữ U

**Vì sao cần**: khi bạn đưa 20 đoạn tài liệu vào prompt (RAG ở Bài giảng 1, hay dán cả hồ sơ), bạn ngầm giả định model đọc đoạn thứ 10 kỹ như đoạn thứ 1. Giả định đó sai, và sai theo một hình dạng cố định.

**Trực giác**: giống một người đọc lướt một xấp giấy dày: nhớ trang đầu và trang cuối, các trang giữa mờ đi. Vẽ độ chính xác theo vị trí của tài liệu chứa đáp án, bạn được một đường cao ở hai đầu và trũng ở giữa: chữ U.

**Thí nghiệm gốc**: [Lost in the Middle](https://ar5iv.labs.arxiv.org/html/2307.03172) (Nelson F. Liu, Kevin Lin, John Hewitt, Ashwin Paranjape, Michele Bevilacqua, Fabio Petroni, Percy Liang, 2023) lấy 2.655 câu hỏi của NaturalQuestions-Open. Mỗi prompt có 10, 20 hoặc 30 đoạn Wikipedia dài tối đa 100 token; đúng một đoạn chứa đáp án, các đoạn còn lại là đoạn gây nhiễu do retriever Contriever tìm ra (nên trông liên quan). Họ chỉ đổi vị trí của đoạn đúng. Model được thử gồm MPT-30B-Instruct, LongChat-13B (16K), GPT-3.5-Turbo và bản 16K, Claude-1.3 và bản 100K, GPT-4 trên một tập con. Bài báo còn có bài toán tổng hợp: một object JSON 75, 140 hoặc 300 cặp khóa-giá trị là UUID 128 bit, cho một khóa và hỏi giá trị.

**Ví dụ tính tay** (số của GPT-3.5-Turbo trong bài): với 20 tài liệu, đoạn đúng đứng đầu cho 75,8%; đứng ở vị trí thứ 10 (giữa; trong code là chỉ số 9, đếm từ 0) chỉ còn 53,8%, giảm 22 điểm. Nếu không đưa tài liệu nào (closed-book), model trả lời đúng 56,1%. 53,8 < 56,1: đưa đoạn đúng vào giữa 19 đoạn nhiễu còn tệ hơn không đưa gì.

**Công thức**: không có công thức giải thích đường cong; đây là kết quả đo. Cái ta tính được là độ trũng, so với hai mốc:

```latex
\Delta_{\text{vị trí}} = \text{acc}(\text{đầu}) - \text{acc}(\text{giữa}), \qquad \Delta_{\text{so với closed-book}} = \text{acc}(\text{giữa}) - \text{acc}(\text{không tài liệu})
```

Code dưới đây tính hai độ trũng từ số liệu của bài báo (hàng 30 tài liệu dùng bản GPT-3.5-Turbo 16K), rồi thử một cách sắp lại tài liệu để đoạn điểm cao nằm ở hai đầu.

```python
import numpy as np

# So lieu GPT-3.5-Turbo trong Liu va cong su (2023), NaturalQuestions-Open
closed_book = 56.1
rows = {  # so tai lieu: (vi tri dau, chinh xac dau, vi tri giua, chinh xac giua)
    10: (0, 76.8, 4, 61.2),
    20: (0, 75.8, 9, 53.8),
    30: (0, 73.4, 14, 50.9),
}
for k, (i0, a0, im, am) in rows.items():
    print(f"{k} tai lieu: dau (vi tri {i0}) {a0:.1f}% | giua (vi tri {im}) {am:.1f}% "
          f"| giam {a0-am:4.1f} diem | giua - khong tai lieu = {am-closed_book:+.1f}")

# Ung dung: sap lai tai lieu da xep hang de cai tot nhat nam o hai dau
def xep_hai_dau(docs_theo_diem):
    """docs_theo_diem: danh sach da sap giam dan theo diem retriever."""
    dau, cuoi = [], []
    for j, doc in enumerate(docs_theo_diem):
        (dau if j % 2 == 0 else cuoi).append(doc)
    return dau + cuoi[::-1]

docs = [f"D{r}" for r in range(1, 11)]   # D1 la tai lieu diem cao nhat
print("\nthu tu retriever :", docs)
print("xep hai dau      :", xep_hai_dau(docs))
```

Kết quả:

```bash
10 tai lieu: dau (vi tri 0) 76.8% | giua (vi tri 4) 61.2% | giam 15.6 diem | giua - khong tai lieu = +5.1
20 tai lieu: dau (vi tri 0) 75.8% | giua (vi tri 9) 53.8% | giam 22.0 diem | giua - khong tai lieu = -2.3
30 tai lieu: dau (vi tri 0) 73.4% | giua (vi tri 14) 50.9% | giam 22.5 diem | giua - khong tai lieu = -5.2

thu tu retriever : ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'D9', 'D10']
xep hai dau      : ['D1', 'D3', 'D5', 'D7', 'D9', 'D10', 'D8', 'D6', 'D4', 'D2']
```

Càng nhiều tài liệu, đáy chữ U càng sâu: từ 20 tài liệu trở lên, đáy đã thấp hơn closed-book. Trong bài toán khóa-giá trị, Claude-1.3 gần như đúng hết, các model khác tụt mạnh ở 140 và 300 cặp, và tụt nhiều nhất khi cặp cần tìm nằm ở giữa. Bài báo cũng thấy hình chữ U ở cả những bản "ngữ cảnh dài": cửa sổ lớn hơn không tự làm model dùng ngữ cảnh tốt hơn.

**Liên hệ LLM**: đây là lý do Bài giảng 1 nhấn mạnh reranking và lấy ít đoạn mà tốt. Hàm `xep_hai_dau` là một mẹo tự nhiên suy ra từ chữ U (đặt D1, D2 ở hai đầu, đẩy đoạn điểm thấp vào giữa); bài báo không đề xuất nó, nên hãy đo trên dữ liệu của bạn trước khi tin. Các model mới hơn có thể có chữ U nông hơn; số ở trên là của các model năm 2023, không phải quy luật vĩnh viễn. Cách duy nhất để biết là tự đo, như Lab 13 sẽ làm.

### 3. Needle-in-a-haystack và RULER

**Vì sao cần**: mục 2 cần một bộ câu hỏi có sẵn. Muốn kiểm nhanh một model mới ở mọi độ dài, người ta dùng một phép thử tự tạo: giấu một câu (cái kim) trong đống văn bản không liên quan (đống rơm), rồi hỏi lại.

**Trực giác**: có hai núm để vặn, độ dài cả đống rơm và độ sâu nơi cắm kim (0% là đầu, 100% là cuối). Chấm đúng/sai cho từng ô của lưới (độ dài × độ sâu), tô màu, ra một bản đồ nhiệt. Bản đồ toàn xanh trông rất ấn tượng, nhưng cần hỏi: cái kim có khó không?

**Cách làm**: repo [needle-in-a-haystack](https://raw.githubusercontent.com/gkamradt/needle-in-a-haystack/HEAD/README.md) của Greg Kamradt mặc định dùng các bài luận của Paul Graham làm đống rơm. File cấu hình quét độ dài (ví dụ 2.000 đến 32.000 token, 8 bước) và độ sâu (0 đến 100%, 11 bước), mỗi ô chạy với vài seed. Cách chấm tuỳ loại: một kim thì so khớp chính xác, nhiều kim thì cho điểm theo tỉ lệ kim tìm được, loại `uuid_chain` bắt model lần theo chuỗi A → B → C mà không được báo trước là có chuỗi.

**Ví dụ tính tay**: đống rơm 1.000 từ, độ sâu 50% thì kim bắt đầu ở từ thứ int(0,5 × 1.000) = 500. Câu hỏi "mã bí mật của kho báu là gì". Kim dễ: "mã bí mật của kho báu là 7351", trùng 7 từ với câu hỏi. Kim khó: "chiếc rương ở góc vườn chỉ mở bằng dãy số 7351", trùng 0 từ; muốn tìm phải hiểu "rương" là "kho báu".

**Công thức**: với T\_j là các độ dài, p\_k là các độ sâu và S seed, điểm của một ô là trung bình các lần chạy:

```latex
\text{điểm}(T_j, p_k) = \frac{1}{S}\sum_{s=1}^{S} \mathbb{1}\big[\text{trả lời đúng} \mid \text{kim ở vị trí } \lfloor p_k T_j \rfloor,\ \text{seed } s\big]
```

Code dưới đây không dùng LLM. Nó dùng một "model" giả chỉ biết đếm từ trùng với câu hỏi, để cho thấy kim dễ đến mức nào.

```python
import numpy as np

rng = np.random.default_rng(0)
tu_dem = ("troi hom nay dep va gio thoi nhe qua canh dong lua chin vang "
          "nguoi nong dan ra dong tu som de gat lua truoc mua").split()

def tao_haystack(so_tu, kim, do_sau):
    """Chen cau 'kim' vao vi tri do_sau (0..1) cua mot van ban dem dai so_tu tu."""
    dem = list(rng.choice(tu_dem, size=so_tu))
    vt = int(do_sau * so_tu)
    return " ".join(dem[:vt] + kim.split() + dem[vt:]), vt

def tim_bang_trung_tu(van_ban, cau_hoi, cua_so=12):
    """'Model' gia: tim cua so co nhieu tu trung voi cau hoi nhat, tra ve doan quanh no."""
    w = van_ban.split()
    q = set(cau_hoi.split())
    diem = [len(q & set(w[i:i + cua_so])) for i in range(len(w) - cua_so + 1)]
    i = int(np.argmax(diem))
    if diem[i] == 0:
        return ""                      # khong co tu nao trung: chiu
    return " ".join(w[i:i + 2 * cua_so])  # tra ve doan quanh cho trung nhieu nhat

cau_hoi = "ma bi mat cua kho bau la gi"
kim_de = "ma bi mat cua kho bau la 7351"                     # lap lai dung chu cua cau hoi
kim_kho = "chiec ruong o goc vuon chi mo bang day so 7351"  # phai suy ra 'ruong' = 'kho bau'

print("do dai  do sau   kim de   kim kho")
for so_tu in [1000, 8000, 32000]:
    for do_sau in [0.0, 0.5, 1.0]:
        kq = []
        for kim in [kim_de, kim_kho]:
            vb, _ = tao_haystack(so_tu, kim, do_sau)
            kq.append("7351" in tim_bang_trung_tu(vb, cau_hoi))
        print(f"{so_tu:>6}  {do_sau:>5.1f}   {str(kq[0]):>6}   {str(kq[1]):>6}")
```

Kết quả:

```bash
do dai  do sau   kim de   kim kho
  1000    0.0     True    False
  1000    0.5     True    False
  1000    1.0     True    False
  8000    0.0     True    False
  8000    0.5     True    False
  8000    1.0     True    False
 32000    0.0     True    False
 32000    0.5     True    False
 32000    1.0     True    False
```

Một hàm đếm từ vài dòng đã "đạt 100%" bài kim dễ ở mọi độ dài và độ sâu, và trượt hết bài kim khó. Vậy bản đồ nhiệt toàn xanh với kim dễ chỉ chứng minh model tìm lại được một chuỗi chữ gần giống câu hỏi. Nó không chứng minh model hiểu, nối, hay tổng hợp thông tin rải rác trong ngữ cảnh.

**Liên hệ LLM**: [RULER](https://arxiv.org/html/2404.06654v3) (Cheng-Ping Hsieh và cộng sự, NVIDIA, 2024) nói đúng điều này: needle test chỉ cho thấy "một dạng hiểu ngữ cảnh dài hời hợt". RULER gồm 13 bài toán tổng hợp thuộc 4 nhóm: retrieval (needle một kim, nhiều khóa, nhiều giá trị, nhiều câu hỏi), multi-hop tracing (variable tracking: lần theo chuỗi gán biến), aggregation (trích các từ chung nhất, từ hay gặp nhất) và question answering (dựng từ SQuAD và HotpotQA). Họ định nghĩa "độ dài hiệu dụng" là độ dài lớn nhất mà model còn vượt ngưỡng 85,6% (điểm của Llama2-7B ở 4K). Trong 17 model ngữ cảnh dài được báo cáo chính, chỉ khoảng một nửa giữ được kết quả tốt ở 32K, dù tất cả đều ghi cửa sổ từ 32K trở lên. Khi đọc thông báo "model X có 1M token và đạt 100% needle", hãy hỏi lại: kim trùng chữ với câu hỏi không, và bài kiểm có bắt nối hay đếm gì không.

### 4. RAG hay ngữ cảnh dài

**Vì sao cần**: với kho tài liệu vừa cửa sổ, bạn có hai lựa chọn: nhét hết vào prompt (long context, viết tắt LC), hay dùng RAG của Bài giảng 1 để lấy vài đoạn. Chọn sai thì hoặc tốn tiền và chờ lâu, hoặc bỏ sót thông tin.

**Trực giác**: LC để model tự tìm, không bỏ sót gì vì mọi thứ đều ở đó, nhưng phải trả cho mọi token mỗi lần hỏi và vẫn dính chữ U ở mục 2. RAG rẻ và nhanh, nhưng nếu retriever bỏ sót đoạn đúng thì model không còn cách nào tìm ra.

**Ví dụ tính tay**: kho 100.000 token, câu hỏi 50 token. LC: prompt 100.050 token. RAG lấy 8 đoạn × 500 token: prompt 4.050 token. API tính tiền theo token vào, nên LC đắt hơn 100.050 / 4.050 ≈ 24,7 lần cho phần prompt. Về tính toán, phần attention tăng theo T² (mục 1) nên chênh còn lớn hơn.

**Công thức**: dùng lại mục 1, với T là số token prompt và A là số token trả lời:

```latex
\text{prefill} \approx 2NT + 2T^2 dL, \qquad \text{KV cache} = 128\ \text{KiB} \times (T + A), \qquad \text{thời gian prefill} \approx \frac{\text{FLOPs}}{\text{FLOP/s thực tế}}
```

```python
# So sanh mot cau hoi tren kho tai lieu 100K token: nhet het (LC) hay RAG lay 8 doan x 500 token
L, d, N = 32, 4096, 8.03e9          # kien truc Llama 3 8B (tuan 12), gia dinh keo duoc toi 128K
kv_per_token = 2 * L * 8 * 128 * 2  # 128 KiB
cau_hoi, tra_loi = 50, 200          # token

def chi_phi(T_prompt):
    flops = 2 * N * T_prompt + 2 * T_prompt**2 * d * L      # prefill: tuyen tinh + attention causal
    kv = kv_per_token * (T_prompt + tra_loi) / 2**30         # GiB giu suot luc sinh
    return flops, kv

tflops_hieu_dung = 100e12           # GIA DINH: GPU chay duoc 100 TFLOP/s thuc te
for ten, T in [("LC  (100K)", 100_000 + cau_hoi), ("RAG (8x500)", 8 * 500 + cau_hoi)]:
    f, kv = chi_phi(T)
    print(f"{ten}: prompt {T:>7,} token | prefill {f:.2e} FLOPs ~ {f/tflops_hieu_dung:6.2f} s "
          f"| KV cache {kv:6.2f} GiB")

f1, _ = chi_phi(100_050); f2, _ = chi_phi(4_050)
print(f"ti le FLOPs LC/RAG = {f1/f2:.0f} lan; ti le token tinh tien = {100_050/4_050:.1f} lan")
```

Kết quả:

```bash
LC  (100K): prompt 100,050 token | prefill 4.23e+15 FLOPs ~  42.31 s | KV cache  12.24 GiB
RAG (8x500): prompt   4,050 token | prefill 6.93e+13 FLOPs ~   0.69 s | KV cache   0.52 GiB
ti le FLOPs LC/RAG = 61 lan; ti le token tinh tien = 24.7 lan
```

Con số 100 TFLOP/s là giả định để có đơn vị giây; điều đáng nhớ là tỉ lệ. Tiền token chênh 24,7 lần, FLOPs chênh 61 lần vì phần T², và thời gian tới token đầu tiên (tuần 12) chênh theo FLOPs. KV cache 12 GiB cho một người dùng cũng có nghĩa là một GPU phục vụ ít người cùng lúc hơn.

Còn độ chính xác thì hai nghiên cứu cho hai kết luận khác nhau, vì model khác nhau:

| Nghiên cứu | Model | Kết luận chính |
| --- | --- | --- |
| [Retrieval meets Long Context LLMs](https://arxiv.org/html/2310.03025v2) (Peng Xu và cộng sự, NVIDIA, 2023) | GPT-43B, Llama2-70B | Model 4K + retrieval đạt gần bằng model kéo lên 16K (Llama2-70B: 36,02 so với 36,78 điểm trung bình) với ít tính toán hơn nhiều. Retrieval vẫn giúp cả model 32K: 37,36 lên 39,60. |
| [RAG or Long-Context LLMs?](https://arxiv.org/html/2407.16833v1) (Zhuowan Li và cộng sự, Google DeepMind, 2024) | Gemini-1.5-Pro, GPT-4o, GPT-3.5-Turbo | Khi đủ tài nguyên, LC thắng RAG về điểm trung bình; RAG rẻ hơn nhiều. Trên 60% câu hỏi, LC và RAG cho cùng đáp án. |

**Liên hệ LLM**: ý tưởng thực dụng nhất từ bài thứ hai là Self-Route: chạy RAG trước, cho model tự nói "câu này không trả lời được từ các đoạn này", và chỉ khi đó mới chuyển sang LC. Vì phần lớn câu hỏi RAG đã đủ, chi phí giảm khoảng 39% với GPT-4o và khoảng 62–65% với Gemini-1.5-Pro (phần giới thiệu ghi 65%, bảng kết quả cho ra khoảng 62%), trong khi điểm gần bằng LC. Quy tắc chọn cho Lab 13: kho nhỏ hơn cửa sổ nhiều lần và ít câu hỏi thì LC đơn giản hơn; kho lớn, nhiều câu hỏi hoặc cần trích nguồn thì RAG; còn phân vân thì đo cả hai trên vài chục câu hỏi của bạn.

### 5. Benchmark và pass@k

**Vì sao cần**: mọi thông báo model mới đều kèm một bảng điểm benchmark. Để đọc bảng đó, bạn cần biết mỗi benchmark đo cái gì, chấm thế nào, và điểm nào đã bão hòa.

**Trực giác**: benchmark là một đề thi cố định có đáp án, chấm tự động được. Trắc nghiệm thì so chữ cái; toán thì so con số cuối; code thì chạy unit test. Ba benchmark kinh điển:

| Benchmark | Đo gì | Quy mô | Cách chấm | Mốc trong bài gốc |
| --- | --- | --- | --- | --- |
| [MMLU](https://ar5iv.labs.arxiv.org/html/2009.03300) (Hendrycks và cộng sự, 2020) | Kiến thức 57 môn | 14.079 câu test | Trắc nghiệm 4 lựa chọn, đoán bừa 25% | GPT-3 175B few-shot 43,9%; ước tính chuyên gia 89,8% |
| [GSM8K](https://ar5iv.labs.arxiv.org/html/2110.14168) (Cobbe và cộng sự, 2021) | Toán có lời văn tiểu học | 8,5K bài: 7,5K train, 1K test | So đáp số; lời giải mẫu viết bằng lời, 2 đến 8 bước |  |
| [HumanEval](https://arxiv.org/pdf/2107.03374v2) (Chen và cộng sự, 2021) | Viết hàm Python từ docstring | 164 bài, trung bình 7,7 test mỗi bài | Chạy unit test, pass@k | Codex 28,8% pass@1; 70,2% khi lấy 100 mẫu mỗi bài |

Với code, một model có thể sinh nhiều lời giải. pass@k hỏi: nếu cho model k lần thử, xác suất có ít nhất một lần qua hết test là bao nhiêu?

**Ví dụ tính tay**: sinh n = 5 mẫu cho một bài, c = 2 mẫu đúng. Muốn pass@2, tưởng tượng bốc ngẫu nhiên 2 trong 5 mẫu, không hoàn lại. Có C(5, 2) = 10 cách bốc. Cách bốc trượt cả hai là bốc 2 trong 3 mẫu sai: C(3, 2) = 3. Vậy pass@2 = 1 − 3/10 = 0,7. Cách "ngây thơ" lấy p̂ = 2/5 = 0,4 rồi tính 1 − (1 − 0,4)² = 0,64: thấp hơn, vì nó coi như bốc có hoàn lại.

**Công thức** (ước lượng không chệch, phương trình 1 của Chen và cộng sự, cần n ≥ k):

```latex
\text{pass@}k = \mathbb{E}_{\text{bài}}\left[1 - \frac{\binom{n-c}{k}}{\binom{n}{k}}\right], \qquad \frac{\binom{n-c}{k}}{\binom{n}{k}} = \prod_{i=n-c+1}^{n}\left(1 - \frac{k}{i}\right)
```

Dạng tích ở bên phải là cách bài báo tính trong code để tránh số tổ hợp khổng lồ khi n = 200. Bài báo dùng n = 200, k ≤ 100, và nói rõ cách 1 − (1 − p̂)^k cho kết quả luôn thấp hơn giá trị thật.

```python
import numpy as np
from math import comb

def pass_at_k(n, c, k):
    """Uoc luong khong chech cua Chen va cong su (2021), Hinh 3."""
    if n - c < k:
        return 1.0
    return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))

def pass_at_k_comb(n, c, k):            # cung cong thuc, viet bang to hop
    return 1.0 - comb(n - c, k) / comb(n, k)

def pass_at_k_ngay_tho(n, c, k):        # 1 - (1 - c/n)^k : bi chech
    return 1.0 - (1.0 - c / n) ** k

print("tinh tay n=5, c=2, k=2:", pass_at_k(5, 2, 2), pass_at_k_comb(5, 2, 2), pass_at_k_ngay_tho(5, 2, 2))

# 4 bai, moi bai sinh n=10 mau, so mau dung c:
c_moi_bai = [0, 1, 4, 10]
for k in [1, 5, 10]:
    vals = [pass_at_k(10, c, k) for c in c_moi_bai]
    print(f"pass@{k:<2} tung bai = {np.round(vals, 3)} -> trung binh {np.mean(vals):.3f}")

# Kiem tra do chech bang mo phong: xac suat dung that p = 0.1, n = 10, k = 5
rng = np.random.default_rng(0)
p, n, k = 0.1, 10, 5
that = 1 - (1 - p) ** k
c = rng.binomial(n, p, size=200_000)
kc = np.mean([pass_at_k(n, ci, k) for ci in c])
nt = np.mean(pass_at_k_ngay_tho(n, c, k))
print(f"\npass@{k} that = {that:.4f} | khong chech TB = {kc:.4f} | ngay tho TB = {nt:.4f}")
```

Kết quả:

```bash
tinh tay n=5, c=2, k=2: 0.7 0.7 0.64
pass@1  tung bai = [0.  0.1 0.4 1. ] -> trung binh 0.375
pass@5  tung bai = [0.    0.5   0.976 1.   ] -> trung binh 0.619
pass@10 tung bai = [0. 1. 1. 1.] -> trung binh 0.750

pass@5 that = 0.4095 | khong chech TB = 0.4093 | ngay tho TB = 0.3483
```

Mô phỏng 200.000 lần cho thấy ước lượng không chệch trúng giá trị thật 0,4095, còn cách ngây thơ hụt khoảng 6 điểm. pass@1 với n mẫu chính là c/n, nên hai cách chỉ khác nhau khi k > 1. Bài có c = 0 luôn 0 dù k lớn đến đâu: lấy thêm mẫu không cứu được bài model không biết làm.

**Benchmark bão hòa**: một benchmark hết có ích khi mọi model mạnh đều gần trần. Nhóm tác giả [Humanity's Last Exam](https://arxiv.org/html/2501.14249v1) (Center for AI Safety và Scale AI, 2025) viết rằng LLM "nay đạt trên 90%" trên các benchmark phổ biến như MMLU, nên họ làm bộ mới 3.000 câu mà các model hàng đầu lúc đó đều dưới 10%. Gần trần thì lỗi của chính đề thi cũng thành vấn đề: [Are We Done with MMLU?](https://arxiv.org/html/2406.04127v2) (Gema và cộng sự, 2024) chấm lại tay 3.000 câu thuộc 30 môn (MMLU-Redux) và thấy 57% số câu Virology được phân tích có lỗi.

**Liên hệ LLM**: khi đọc bảng điểm, hỏi bốn câu: bao nhiêu shot, có chain-of-thought không, pass@1 hay pass@k với k bao nhiêu, và benchmark này còn cách trần bao xa. Hai model chênh 1 điểm trên một đề đã ở mức 90% và có câu sai đáp án thì gần như không nói lên gì. Nếu bộ đánh giá của bạn ở Lab 15 có bài viết code, hãy sinh n > k mẫu mỗi bài và dùng hàm `pass_at_k` ở trên thay cho cách ngây thơ.

### 6. Contamination: khi đề thi lọt vào dữ liệu train

**Vì sao cần**: LLM được train trên hàng nghìn tỷ token lấy từ web, mà đề benchmark cũng nằm trên web (trong repo GitHub, diễn đàn, trang luyện thi). Nếu model đã thấy đề và đáp án lúc train, điểm cao chỉ nói nó nhớ, không nói nó biết làm.

**Trực giác**: giống học sinh được xem đề trước. Cách phát hiện đơn giản nhất: tìm trong dữ liệu train những đoạn chữ dài trùng y nguyên với đề. Một chuỗi 13 từ liên tiếp giống hệt rất khó xảy ra do tình cờ, nên nó là dấu hiệu tốt của việc chép.

**Ví dụ tính tay** (dùng n = 3 cho gọn): câu A "cô bán số còn lại ở chợ" có 7 từ nên có 7 − 3 + 1 = 5 cụm 3 từ liên tiếp (3-gram). Câu B "Lan bán số còn lại với giá" cũng có 5. Hai cụm chung: (bán, số, còn) và (số, còn, lại), tức 2/5 = 40% 3-gram của B có trong A. Với n = 13, đổi một từ thì mọi 13-gram chứa từ đó đều mất, nên chỉ đoạn chép gần nguyên văn mới bị bắt.

**Công thức**: với G\_n(x) là tập n-gram của văn bản x sau khi chuẩn hóa (chữ thường, bỏ dấu câu) và D là dữ liệu train:

```latex
\text{trùng}(x) = \frac{|G_n(x) \cap G_n(D)|}{|G_n(x)|}, \qquad x \text{ là \textit{bẩn}} \iff |G_{13}(x) \cap G_{13}(D)| \ge 1
```

Quy tắc bên phải là của báo cáo GPT-3 ([Language Models are Few-Shot Learners](https://arxiv.org/pdf/2005.14165), Brown và cộng sự, 2020): một ví dụ test bị đánh dấu nếu có dù chỉ một 13-gram trùng với dữ liệu pretrain (ví dụ ngắn hơn 13 từ thì so cả ví dụ). Họ cố ý đặt ngưỡng rất chặt để phần còn lại gần như chắc chắn sạch.

```python
import re

def chuan_hoa(s):
    return re.sub(r"[^\w\s]", " ", s.lower()).split()

def ngrams(tu, n):
    if len(tu) < n:                     # cau ngan hon n: dung ca cau (nhu GPT-3)
        return {tuple(tu)}
    return {tuple(tu[i:i + n]) for i in range(len(tu) - n + 1)}

def chi_so_tron(train_docs, n=13):
    s = set()
    for d in train_docs:
        s |= ngrams(chuan_hoa(d), n)
    return s

def kiem_tra(vi_du, chi_so, n=13):
    g = ngrams(chuan_hoa(vi_du), n)
    trung = len(g & chi_so)
    return trung, len(g), trung > 0     # GPT-3: chi can MOT 13-gram trung la 'ban'

train = [
    "Trang web hoc tap: Janet co 16 qua trung moi ngay. Co an 3 qua vao bua sang va dung 4 qua "
    "de nuong banh cho ban be. Co ban so con lai o cho voi gia 2 do la moi qua. Moi ngay co thu duoc bao nhieu?",
    "Tin tuc hom nay: gia lua tang nhe o dong bang song Cuu Long sau mot tuan mua lon.",
]
test = {
    "chep nguyen van": "Janet co 16 qua trung moi ngay. Co an 3 qua vao bua sang va dung 4 qua de nuong "
                       "banh cho ban be. Co ban so con lai o cho voi gia 2 do la moi qua. Moi ngay co thu duoc bao nhieu?",
    "doi ten, doi so": "Lan co 20 qua trung moi ngay. Lan an 2 qua buoi sang, dung 5 qua lam banh, "
                       "ban phan con lai voi gia 3 nghin moi qua. Moi ngay Lan thu duoc bao nhieu?",
    "bai moi hoan toan": "Mot doan tau chay 60 km moi gio trong 2 gio roi 40 km moi gio trong 3 gio. Tong quang duong?",
}
idx = chi_so_tron(train, 13)
print(f"so 13-gram trong tap train: {len(idx)}")
for ten, v in test.items():
    t, tong, ban = kiem_tra(v, idx, 13)
    print(f"{ten:<18}: {t:>2}/{tong:<2} 13-gram trung ({t/tong:5.1%}) -> {'BAN' if ban else 'sach'}")

# Vi du tinh tay voi n = 3
a = "co ban so con lai o cho"
b = "lan ban so con lai voi gia"
ga, gb = ngrams(chuan_hoa(a), 3), ngrams(chuan_hoa(b), 3)
print("\n3-gram chung:", sorted(ga & gb), f"-> {len(ga & gb)}/{len(gb)}")
```

Kết quả:

```bash
so 13-gram trong tap train: 44
chep nguyen van   : 33/33 13-gram trung (100.0%) -> BAN
doi ten, doi so   :  0/23 13-gram trung ( 0.0%) -> sach
bai moi hoan toan :  0/10 13-gram trung ( 0.0%) -> sach

3-gram chung: [('ban', 'so', 'con'), ('so', 'con', 'lai')] -> 2/5
```

Dòng thứ hai là điểm yếu của phương pháp: cùng một bài toán, chỉ đổi tên và con số, là "sạch" theo 13-gram. Model đã học thuộc dạng bài vẫn qua được phép kiểm này. N-gram chỉ bắt việc chép chữ, không bắt việc chép ý. Nó cũng cần quyền truy cập dữ liệu train, thứ hầu hết các lab không công bố.

**Liên hệ LLM**: có hai cách dùng thường gặp.

1. Chia đề thành phần bẩn và phần sạch, rồi so điểm. Nếu điểm trên phần sạch thấp hơn, contamination có thể đang thổi phồng kết quả. Đây là cách của GPT-3. Báo cáo đó cũng thú nhận họ định xóa mọi đoạn trùng khỏi dữ liệu train, nhưng một lỗi trong code chỉ xóa được một phần, và train lại thì quá đắt. Họ kết luận contamination ảnh hưởng ít trên phần lớn bộ dữ liệu, nhưng một vài bộ có thể bị thổi phồng.
2. Viết đề mới cùng phân phối rồi so. [GSM1k](https://arxiv.org/html/2405.00332v1) (Hugh Zhang và cộng sự, Scale AI, 2024) viết tay 1.250 bài mới theo phong cách GSM8K. Nhiều model giảm tới 13% độ chính xác khi chuyển từ GSM8K sang GSM1k; họ Phi và Mistral có dấu hiệu overfit ở gần mọi cỡ. Khoảng cách này tương quan (Spearman 0,32) với xác suất model sinh lại được các ví dụ GSM8K, tức model càng "thuộc" đề cũ thì càng tụt ở đề mới.

Với Lab 15, bài học trực tiếp là: tự viết câu hỏi của bạn, đừng chép từ mạng, và giữ riêng một phần không bao giờ đăng công khai.

### 7. LLM-as-judge và các loại bias

**Vì sao cần**: tuần 13 đã dùng LLM làm giám khảo khi regex không chấm nổi câu trả lời tự do. Giám khảo LLM rẻ và nhanh, nhưng nó có những thói quen lệch cố định. Không biết các thói quen đó, bạn sẽ đo thành "model nào viết dài hơn" hay "câu nào đứng trước" chứ không phải "câu nào tốt hơn".

**Trực giác**: [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685) (Lianmin Zheng và cộng sự, 2023) gọi tên ba loại bias, cộng thêm khả năng suy luận hạn chế khi chấm bài toán:

| Bias | Biểu hiện | Số đo trong bài |
| --- | --- | --- |
| Position (vị trí) | Thích câu đứng trước (hoặc sau) dù nội dung y hệt | GPT-4 giữ nguyên kết luận khi đảo thứ tự ở 65,0% số cặp (prompt mặc định) |
| Verbosity (dài dòng) | Thích câu dài hơn dù không thêm thông tin | Phép thử "danh sách lặp lại" trên 23 câu: GPT-4 bị lừa 8,7%, Claude-v1 và GPT-3.5 bị lừa 91,3% |
| Self-enhancement (tự khen) | Thích câu do chính mình viết | GPT-4 cho câu của mình tỉ lệ thắng cao hơn khoảng 10%, Claude-v1 khoảng 25%; tác giả nói dữ liệu chưa đủ để khẳng định |

Bài báo cũng giới thiệu MT-Bench, 80 câu hỏi nhiều lượt thuộc 8 nhóm (writing, roleplay, extraction, reasoning, math, coding, kiến thức STEM, kiến thức xã hội). Trên lượt đầu, GPT-4 đồng ý với người chấm 66% nếu tính cả phiếu hòa, và 85% nếu bỏ phiếu hòa; mức trên 80% này ngang mức hai người đồng ý với nhau.

**Ví dụ tính tay**: chấm 10 cặp (A, B), rồi chấm lại đúng 10 cặp đó với thứ tự (B, A). Nếu 7 cặp vẫn chọn cùng một câu, độ nhất quán là 7/10 = 70%. 3 cặp còn lại đổi kết luận chỉ vì đổi chỗ: giám khảo không thực sự phân biệt được hai câu đó, nên tính là hòa.

**Công thức**: với v(A, B) là câu được chọn khi A đứng trước:

```latex
\text{nhất quán} = \frac{1}{M}\sum_{m=1}^{M} \mathbb{1}\big[v(A_m, B_m) = v(B_m, A_m)\big], \qquad \text{kết luận}_m = \begin{cases} v(A_m,B_m) & \text{nếu hai lần giống nhau} \\ \text{hòa} & \text{nếu khác} \end{cases}
```

Code dưới đây mô phỏng một giám khảo có position bias trên 1.000 cặp biết trước câu nào tốt hơn, để thấy độ nhất quán tụt ra sao và cách "chấm hai chiều" cứu được gì.

```python
import numpy as np

rng = np.random.default_rng(0)
M = 1000
q = rng.normal(size=(M, 2))                  # chat luong that cua cau tra loi 1 va 2
dung = np.where(q[:, 0] > q[:, 1], 0, 1)    # cau tot hon that su

def giam_khao(qa, qb, thien_vi_dau=0.8, nhieu=0.5):
    """Giam khao gia: thich cau dung TRUOC them 'thien_vi_dau'. Tra 0 neu chon A."""
    z = (qa - qb) + thien_vi_dau + rng.normal(scale=nhieu, size=qa.shape)
    return np.where(z > 0, 0, 1)

for b in [0.0, 0.8]:
    v1 = giam_khao(q[:, 0], q[:, 1], b)          # thu tu (1, 2)
    v2 = 1 - giam_khao(q[:, 1], q[:, 0], b)      # dao thu tu (2, 1), doi nhan ve he (1, 2)
    nhat_quan = v1 == v2
    print(f"thien vi = {b}: chon cau dung truoc {np.mean(v1 == 0):.1%} | nhat quan khi dao {nhat_quan.mean():.1%}")
    print(f"   chi 1 lan: dung {np.mean(v1 == dung):.1%}"
          f" | dao 2 lan, khong nhat quan = hoa: thang {np.mean(nhat_quan & (v1 == dung)):.1%},"
          f" hoa {np.mean(~nhat_quan):.1%}, sai {np.mean(nhat_quan & (v1 != dung)):.1%}")
```

Kết quả:

```bash
thien vi = 0.0: chon cau dung truoc 50.1% | nhat quan khi dao 85.0%
   chi 1 lan: dung 89.9% | dao 2 lan, khong nhat quan = hoa: thang 81.7%, hoa 15.0%, sai 3.3%
thien vi = 0.8: chon cau dung truoc 71.0% | nhat quan khi dao 59.9%
   chi 1 lan: dung 78.8% | dao 2 lan, khong nhat quan = hoa: thang 58.9%, hoa 40.1%, sai 1.0%
```

Khi có bias, giám khảo chọn câu đứng trước 71% số lần thay vì khoảng 50%, và độ nhất quán rơi từ 85% xuống 60%, gần mức 65% của GPT-4 trong bài báo (con số giống nhau là do chọn tham số, không chứng minh gì). Chấm hai chiều không làm giám khảo giỏi hơn; nó biến các lần đoán theo vị trí thành "hòa", nên tỉ lệ kết luận sai giảm từ 21,2% (100% − 78,8%) xuống 1,0%. Cái giá là gấp đôi số lần gọi và 40% cặp không có kết luận.

**Liên hệ LLM**: ba quy tắc rút ra cho Lab 15. Một, luôn chấm cặp theo cả hai thứ tự và báo cáo tỉ lệ nhất quán cùng kết quả. Hai, đừng dùng cùng một model vừa làm thí sinh vừa làm giám khảo; Lab 15 chỉ có một model local nên buộc phải để Qwen2.5-1.5B vừa trả lời vừa chấm, hãy ghi đó là hạn chế trong README. Ba, khi so hai câu khác độ dài nhiều, kiểm lại bằng cách thêm vào câu ngắn một đoạn lặp lại vô ích: nếu điểm tăng, giám khảo đang chấm độ dài. Với bài toán và code, nơi bài báo nói giám khảo LLM suy luận yếu, hãy chấm bằng đáp số hoặc unit test như mục 5, chỉ dùng LLM cho phần không chấm tự động được.

### 8. Rubric và độ khớp với người chấm

**Vì sao cần**: trước khi để LLM chấm hàng nghìn câu, bạn phải chứng minh nó chấm giống người trên một mẫu nhỏ. Hai thứ làm việc đó được: một rubric rõ ràng để người và LLM cùng hiểu "đạt" là gì, và một con số đo độ khớp không bị lừa bởi may rủi.

**Trực giác**: rubric biến câu hỏi mơ hồ "câu trả lời có tốt không" thành vài tiêu chí có/không, mỗi tiêu chí một câu có thể kiểm. Ví dụ cho một câu trả lời RAG của Bài giảng 1:

| Tiêu chí | Đạt khi | Không đạt khi |
| --- | --- | --- |
| Đúng | Đáp án khớp với tài liệu nguồn | Có ít nhất một khẳng định trái với nguồn |
| Có trích dẫn | Mọi khẳng định chính có \[số nguồn\] và nguồn đó chứa ý này | Thiếu trích dẫn, hoặc trích sai đoạn |
| Biết từ chối | Tài liệu không có đáp án thì nói không biết | Bịa ra đáp án khi tài liệu không có |

Khi đã có rubric, tỉ lệ đồng ý (bao nhiêu phần trăm câu người và LLM chấm giống nhau) là con số đầu tiên ai cũng tính. Nhưng nó có bẫy: nếu 90% câu đều đạt, một giám khảo lười luôn nói "đạt" cũng đồng ý 90%. Cohen κ trừ phần đồng ý do may rủi. Tuần 13 đã dùng Fleiss κ cho nhiều người chấm; Cohen κ là bản cho đúng hai người chấm, chẳng hạn bạn và giám khảo LLM.

**Ví dụ tính tay**: 10 câu, 1 là đạt, 0 là không đạt.

- Người: 1 1 1 1 1 1 1 0 0 0 (7 đạt). LLM: 1 1 1 1 1 1 0 1 0 0 (7 đạt).
- Đồng ý ở câu 1–6, 9, 10: p\_o = 8/10 = 0,80.
- Nếu hai bên chấm ngẫu nhiên với đúng tỉ lệ của mình, xác suất cùng nói "đạt" là 0,7 × 0,7 = 0,49, cùng nói "không" là 0,3 × 0,3 = 0,09. p\_e = 0,58.
- κ = (0,80 − 0,58) / (1 − 0,58) = 0,22 / 0,42 ≈ 0,524.

**Công thức**: với p\_k^(1), p\_k^(2) là tỉ lệ mỗi người chấm gán nhãn k:

```latex
\kappa = \frac{p_o - p_e}{1 - p_e}, \qquad p_o = \frac{1}{n}\sum_{i=1}^{n}\mathbb{1}[a_i = b_i], \qquad p_e = \sum_{k} p_k^{(1)}\, p_k^{(2)}
```

κ = 1 là khớp hoàn toàn, κ = 0 là không hơn may rủi. Một con số κ tính trên 30 câu cũng dao động mạnh, nên cần thêm khoảng tin cậy (KTC). Bootstrap làm việc này không cần công thức: bốc lại n câu có hoàn lại từ chính mẫu của bạn, tính κ, lặp B lần, rồi lấy phân vị 2,5% và 97,5% của B giá trị đó.

```latex
\text{KTC 95\%} \approx \big[\, Q_{2.5\%}(\kappa^{*}_1, \dots, \kappa^{*}_B),\ Q_{97.5\%}(\kappa^{*}_1, \dots, \kappa^{*}_B) \,\big]
```

```python
import numpy as np

def cohen_kappa(a, b):
    a, b = np.asarray(a), np.asarray(b)
    nhan = np.union1d(a, b)
    p_o = np.mean(a == b)                                         # dong y quan sat
    p_e = sum(np.mean(a == k) * np.mean(b == k) for k in nhan)    # dong y do may rui
    return (p_o - p_e) / (1 - p_e), p_o, p_e

# Vi du tinh tay: 10 cau, 1 = dat, 0 = khong dat
nguoi = [1, 1, 1, 1, 1, 1, 1, 0, 0, 0]
llm   = [1, 1, 1, 1, 1, 1, 0, 1, 0, 0]
k, po, pe = cohen_kappa(nguoi, llm)
print(f"tinh tay: p_o = {po:.2f}, p_e = {pe:.2f}, kappa = {k:.3f}")

# Bay cua ti le dong y: giam khao luon noi 'dat'
lech_nguoi = [1] * 9 + [0]
luon_dat = [1] * 10
k2, po2, pe2 = cohen_kappa(lech_nguoi, luon_dat)
print(f"luon 'dat': p_o = {po2:.2f}, p_e = {pe2:.2f}, kappa = {k2:.3f}")

# Bo du lieu lon hon de lam bootstrap: 200 cau, LLM dong y voi nguoi 85% so lan
rng = np.random.default_rng(0)
n = 200
h = rng.binomial(1, 0.6, size=n)
j = np.where(rng.random(n) < 0.85, h, 1 - h)
k_full, po_full, _ = cohen_kappa(h, j)

B = 2000
ks = np.empty(B)
for t in range(B):
    idx = rng.integers(0, n, size=n)        # boc lai n cau, co hoan lai
    ks[t] = cohen_kappa(h[idx], j[idx])[0]
lo, hi = np.percentile(ks, [2.5, 97.5])
print(f"\nn = {n}: dong y {po_full:.1%}, kappa = {k_full:.3f}, KTC 95% bootstrap [{lo:.3f}, {hi:.3f}]")

# Cung ti le do, chi 30 cau: khoang rong hon bao nhieu?
h30, j30 = h[:30], j[:30]
ks30 = [cohen_kappa(h30[i], j30[i])[0] for i in rng.integers(0, 30, size=(B, 30))]
lo30, hi30 = np.nanpercentile(ks30, [2.5, 97.5])
print(f"n = 30 : kappa = {cohen_kappa(h30, j30)[0]:.3f}, KTC 95% bootstrap [{lo30:.3f}, {hi30:.3f}]")
```

Kết quả:

```bash
tinh tay: p_o = 0.80, p_e = 0.58, kappa = 0.524
luon 'dat': p_o = 0.90, p_e = 0.90, kappa = 0.000

n = 200: dong y 85.0%, kappa = 0.699, KTC 95% bootstrap [0.593, 0.795]
n = 30 : kappa = 0.664, KTC 95% bootstrap [0.348, 0.930]
```

Dòng hai là cái bẫy: đồng ý 90% nhưng κ = 0, vì giám khảo không phân biệt được gì. Hai dòng cuối cho thấy cỡ mẫu quan trọng thế nào: với 200 câu, κ nằm trong khoảng rộng khoảng 0,2; với 30 câu, khoảng rộng gần 0,6, từ "khớp vừa phải" đến "gần như hoàn hảo". Báo cáo "κ = 0,66" trên 30 câu mà không kèm khoảng là nói quá nhiều so với dữ liệu.

**Liên hệ LLM**: quy trình cho Lab 15 là viết rubric, tự chấm tay vài chục câu, cho LLM chấm cùng các câu đó với cùng rubric, rồi báo cáo tỉ lệ đồng ý và κ (agreement.py của Lab 15 tính hai số này; lab chưa tính KTC bootstrap, muốn thêm thì dùng code ở trên). Nếu κ thấp, đọc các câu hai bên chấm khác nhau: thường là rubric mơ hồ (sửa rubric) chứ không phải LLM kém. Các bài báo về giám khảo LLM cũng so theo cách này: mục 7 so GPT-4 với người, và mục 9 so phiếu đám đông với chuyên gia.

### 9. Chatbot Arena và những bài toán đánh giá còn mở

**Vì sao cần**: benchmark cố định thì bão hòa và bị lọt (mục 5, 6), giám khảo LLM thì có bias (mục 7). Một hướng khác là hỏi thẳng rất nhiều người dùng thật, với câu hỏi của chính họ, rồi gộp phiếu thành một bảng xếp hạng.

**Trực giác**: [Chatbot Arena](https://arxiv.org/html/2403.04132v1) (Wei-Lin Chiang và cộng sự, 2024) cho người dùng gõ một câu hỏi, hiện câu trả lời của hai model giấu tên, và người dùng bỏ phiếu câu nào tốt hơn. Không có đề cố định để lọt, và câu hỏi luôn mới. Bài báo ghi hơn 240K phiếu từ khoảng 90K người dùng, hơn 100 ngôn ngữ, hơn 50 model. Từ phiếu thắng thua từng cặp, họ ước lượng một "sức mạnh" cho mỗi model bằng mô hình Bradley-Terry (BT). Họ chuyển từ Elo cập nhật trực tuyến sang BT vì hệ số BT "tốt hơn cho mục đích ước lượng thống kê".

**Ví dụ tính tay**: trên thang Elo, model hơn 100 điểm thắng với xác suất 1 / (1 + 10^(−100/400)) = 1 / (1 + 0,562) ≈ 0,64. Hơn 400 điểm thì 1 / (1 + 0,1) ≈ 0,91.

**Công thức**: BT gán mỗi model một số β. Xác suất i thắng j chỉ phụ thuộc hiệu β\_i − β\_j, nên ước lượng β chính là hồi quy logistic. Thang Elo chỉ là β nhân một hằng số:

```latex
P(i \succ j) = \sigma(\beta_i - \beta_j) = \frac{1}{1 + e^{-(\beta_i - \beta_j)}} = \frac{1}{1 + 10^{-(R_i - R_j)/400}}, \qquad R = \frac{400}{\ln 10}\,\beta + \text{hằng số}
```

Code dưới đây tạo trận đấu giữa 4 model có điểm thật biết trước, fit BT bằng gradient ascent, và tính KTC bằng bootstrap như mục 8 (bốc lại các trận).

```python
import numpy as np

print(f"tinh tay: chenh 100 diem Elo -> P(thang) = {1/(1+10**(-100/400)):.3f}")

rng = np.random.default_rng(0)
ten = ["A", "B", "C", "D"]
elo_that = np.array([1100.0, 1050.0, 1000.0, 900.0])
beta_that = elo_that * np.log(10) / 400           # doi thang Elo sang thang logit

def tran_dau(so_tran):
    i = rng.integers(0, 4, size=so_tran)
    j = (i + rng.integers(1, 4, size=so_tran)) % 4  # doi thu khac i
    p = 1 / (1 + np.exp(-(beta_that[i] - beta_that[j])))
    y = (rng.random(so_tran) < p).astype(float)     # 1 neu i thang
    return i, j, y

def fit_bt(i, j, y, buoc=2000, lr=2.0):
    """Bradley-Terry = hoi quy logistic tren hieu beta_i - beta_j."""
    b = np.zeros(4)
    for _ in range(buoc):
        p = 1 / (1 + np.exp(-(b[i] - b[j])))
        g = np.zeros(4)
        np.add.at(g, i, y - p)
        np.add.at(g, j, -(y - p))
        b += lr * g / len(y)
        b -= b.mean()                                # chi hieu so co nghia: co dinh trung binh = 0
    return b * 400 / np.log(10) + 1000               # doi lai thang Elo, trung binh 1000

for so_tran in [200, 5000]:
    i, j, y = tran_dau(so_tran)
    r = fit_bt(i, j, y)
    boot = []
    for _ in range(200):                             # bootstrap: boc lai cac tran
        k = rng.integers(0, so_tran, size=so_tran)
        boot.append(fit_bt(i[k], j[k], y[k]))
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    print(f"\n{so_tran} tran:")
    for m in range(4):
        print(f"  {ten[m]}: that {elo_that[m] - elo_that.mean() + 1000:6.0f} | uoc luong {r[m]:6.0f}"
              f"  KTC 95% [{lo[m]:5.0f}, {hi[m]:5.0f}]")
```

Kết quả (chạy khoảng 40 giây vì 400 lần fit bootstrap):

```bash
tinh tay: chenh 100 diem Elo -> P(thang) = 0.640

200 tran:
  A: that   1088 | uoc luong   1105  KTC 95% [ 1049,  1162]
  B: that   1038 | uoc luong   1040  KTC 95% [  981,  1093]
  C: that    988 | uoc luong   1014  KTC 95% [  965,  1067]
  D: that    888 | uoc luong    841  KTC 95% [  775,   895]

5000 tran:
  A: that   1088 | uoc luong   1078  KTC 95% [ 1066,  1087]
  B: that   1038 | uoc luong   1045  KTC 95% [ 1035,  1057]
  C: that    988 | uoc luong    986  KTC 95% [  976,   998]
  D: that    888 | uoc luong    890  KTC 95% [  879,   901]
```

Với 200 trận, KTC của A, B, C chồng lên nhau: dữ liệu chưa đủ để nói A hơn C, dù thật ra A hơn 100 điểm. Với 5.000 trận, các khoảng hẹp còn khoảng 20 điểm và tách nhau. KTC của A ở 5.000 trận (\[1066, 1087\]) hụt giá trị thật 1088 một chút: KTC 95% được phép trượt khoảng 1 lần trong 20. Thang chỉ có nghĩa tương đối: cộng cùng một số vào mọi model thì xác suất không đổi, nên code cố định trung bình là 1000 (vì thế cột "thật" là 1088 chứ không phải 1100).

Bài Chatbot Arena cân nhắc hai cách tính KTC cho BT: bootstrap như trên, và sai số chuẩn kiểu "sandwich"; mô phỏng của họ nghiêng về sandwich vì khoảng nhỏ hơn khi mẫu lớn, nên họ dùng cách đó. Để kiểm chất lượng phiếu, họ cho chuyên gia chấm lại một phần trận: phiếu đám đông khớp với chuyên gia 72,8% đến 83,1%, còn hai chuyên gia khớp với nhau 79,4% đến 89,8%. Đó đúng là phép đo độ khớp của mục 8, áp vào người chấm đám đông.

**Liên hệ LLM: vì sao đánh giá khó hơn train.** Gom các nguồn trong bài, có năm vấn đề chưa ai giải xong:

1. **Đề cũ đi nhanh hơn đề mới được viết.** MMLU vượt 90%, nên người ta phải viết Humanity's Last Exam; ngay cả đề cũ cũng có câu sai đáp án (MMLU-Redux).
2. **Đề công khai thì sớm muộn sẽ lọt vào dữ liệu train.** GPT-3 có lỗi khi lọc, và GSM1k cho thấy điểm có thể giảm tới 13% trên đề mới cùng dạng.
3. **Con số quảng cáo khác con số dùng được.** RULER thấy chỉ khoảng một nửa số model ghi 32K trở lên làm tốt ở 32K.
4. **Giám khảo tự động có bias.** Giám khảo LLM lệch theo vị trí, độ dài và có thể cả theo "người nhà".
5. **Người chấm cũng không hoàn toàn đồng ý với nhau.** Hai chuyên gia trong Chatbot Arena có lúc chỉ khớp 79,4%. Phiếu đám đông phản ánh câu hỏi của người dùng Arena, không phải câu hỏi của bạn.

Train có một con số rõ ràng để giảm (loss). Đánh giá thì phải tự quyết định đo cái gì, bằng đề nào, ai chấm, và con số đó sai số bao nhiêu. Vì vậy Lab 15 yêu cầu bạn tự xây một bộ đánh giá nhỏ cho đúng bài toán của mình, chứ không chỉ đọc bảng xếp hạng.

### Hiểu lầm thường gặp

"Model ghi 128K thì dùng tốt 128K." Con số đó là độ dài model chạy được, không phải độ dài nó dùng tốt. RULER thấy chỉ khoảng một nửa số model ghi từ 32K trở lên còn vượt ngưỡng ở 32K.

"Đạt 100% needle test là hiểu cả ngữ cảnh." Kim trùng chữ với câu hỏi thì một hàm đếm từ cũng tìm ra (mục 3). Needle đo khả năng tìm lại, không đo việc nối hay tổng hợp thông tin.

"Đưa thêm tài liệu vào prompt không bao giờ hại." Với GPT-3.5-Turbo và 20 tài liệu, đáp án nằm giữa cho 53,8%, thấp hơn 56,1% khi không đưa tài liệu nào (mục 2).

"FlashAttention làm attention hết O(T²)." Nó bỏ việc lưu ma trận T × T, nên bộ nhớ tuyến tính theo T, nhưng số FLOPs vẫn tăng theo T². KV cache cũng vẫn tăng theo T (mục 1).

"pass@k = 1 − (1 − c/n)^k." Cách này luôn cho số thấp hơn thật; mô phỏng ở mục 5 cho 0,348 thay vì 0,4095. Dùng công thức tổ hợp 1 − C(n−c, k)/C(n, k), với n ≥ k.

"Không trùng 13-gram là sạch." Đổi tên và con số trong một bài toán đã đủ qua mặt phép kiểm (mục 6). N-gram chỉ bắt chép chữ; muốn bắt chép dạng bài phải viết đề mới như GSM1k.

"Giám khảo LLM đồng ý 80% với người thì dùng thay người được cho mọi việc." Con số đó đo trên MT-Bench và Chatbot Arena. GPT-4 vẫn chỉ nhất quán 65% khi đảo thứ tự, và bài báo nói giám khảo LLM yếu khi chấm toán và suy luận. Phải đo lại độ khớp trên bài toán của bạn.

"Tỉ lệ đồng ý cao là giám khảo tốt." Giám khảo luôn nói "đạt" đồng ý 90% khi 90% câu đạt, nhưng κ = 0 (mục 8). Báo cáo cả κ và KTC, không chỉ tỉ lệ đồng ý.

"Model A xếp trên model B trên Arena thì A tốt hơn." Nếu KTC hai model chồng lên nhau, dữ liệu chưa phân biệt được chúng (mục 9, 200 trận). Ngay cả khi tách nhau, thứ hạng phản ánh câu hỏi của người dùng Arena, không phải câu hỏi của bạn.

### Nguồn của Bài giảng 2

- Liu và cộng sự (2023), [Lost in the Middle: How Language Models Use Long Contexts](https://ar5iv.labs.arxiv.org/html/2307.03172), arXiv 2307.03172.
- Hsieh và cộng sự (2024), [RULER: What's the Real Context Size of Your Long-Context Language Models?](https://arxiv.org/html/2404.06654v3), arXiv 2404.06654.
- Peng, Quesnelle, Fan, Shippole (2023), [YaRN: Efficient Context Window Extension of Large Language Models](https://arxiv.org/html/2309.00071v3), arXiv 2309.00071.
- Dao và cộng sự (2022), [FlashAttention](https://ar5iv.arxiv.org/html/2205.14135), arXiv 2205.14135.
- Greg Kamradt, [needle-in-a-haystack (README)](https://raw.githubusercontent.com/gkamradt/needle-in-a-haystack/HEAD/README.md).
- Xu và cộng sự (2023), [Retrieval meets Long Context Large Language Models](https://arxiv.org/html/2310.03025v2), arXiv 2310.03025.
- Li và cộng sự (2024), [Retrieval Augmented Generation or Long-Context LLMs?](https://arxiv.org/html/2407.16833v1), arXiv 2407.16833.
- Hendrycks và cộng sự (2020), [Measuring Massive Multitask Language Understanding](https://ar5iv.labs.arxiv.org/html/2009.03300), arXiv 2009.03300.
- Cobbe và cộng sự (2021), [Training Verifiers to Solve Math Word Problems](https://ar5iv.labs.arxiv.org/html/2110.14168), arXiv 2110.14168.
- Chen và cộng sự (2021), [Evaluating Large Language Models Trained on Code](https://arxiv.org/pdf/2107.03374v2), arXiv 2107.03374.
- Phan và cộng sự (2025), [Humanity's Last Exam](https://arxiv.org/html/2501.14249v1), arXiv 2501.14249.
- Gema và cộng sự (2024), [Are We Done with MMLU?](https://arxiv.org/html/2406.04127v2), arXiv 2406.04127.
- Brown và cộng sự (2020), [Language Models are Few-Shot Learners](https://arxiv.org/pdf/2005.14165), arXiv 2005.14165.
- Zhang và cộng sự (2024), [A Careful Examination of Large Language Model Performance on Grade School Arithmetic](https://arxiv.org/html/2405.00332v1), arXiv 2405.00332.
- Zheng và cộng sự (2023), [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685), arXiv 2306.05685.
- Chiang và cộng sự (2024), [Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference](https://arxiv.org/html/2403.04132v1), arXiv 2403.04132.

## Lab 13 — RAG chạy local

Lab này dựng một hệ hỏi đáp có trích dẫn chạy hoàn toàn trên máy bạn: cắt tài liệu thành chunk, tìm bằng BM25, bằng vector và bằng hybrid RRF, đo recall@k và MRR trên 30 câu có đáp án nguồn, rồi đưa các chunk tìm được cho Qwen2.5-1.5B-Instruct của Lab 9 trả lời kèm số \[n\]. Bạn viết BM25, RRF và phép đo bằng Python thuần để thấy rõ từng con số đến từ đâu; chỉ phần embedding dùng thư viện.

Mục tiêu sau lab: điền được bảng so sánh BM25 / vector / hybrid bằng số đo trên máy mình, giải thích được vì sao một câu hỏi tìm trúng bằng cách này mà trượt bằng cách kia, và có `rag.py` trả lời đúng, ghi nguồn đúng, biết nói "Không tìm thấy trong tài liệu" khi tài liệu không có.

Về các con số: mọi script Python thuần (`make_corpus.py`, `chunk.py`, `bm25.py`, `vindex.py`, `hybrid.py`, `eval_retrieval.py`, `rag.py` với server giả) đã chạy thật trong sandbox (Linux, Python 3.13, NumPy 2.5, không GPU, không vào được Hugging Face). Vì không tải được model embedding, sandbox chạy `embed.py --backend hash` (một vector băm 3-gram ký tự, không hiểu nghĩa) để thử đường ống; phần dùng sentence-transformers chỉ được kiểm bằng `py_compile`. Số của sandbox ghi rõ là số sandbox; số thật trên máy bạn để ô `___`.

Nguồn đã mở (24/10/2026): [model card multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base) và [bản sao model card multilingual-e5-small](https://huggingface.co/maiyad/multilingual-e5-small) (trang gốc intfloat/multilingual-e5-small không mở được từ sandbox), [model card BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3), [Stanford IR book, mục Okapi BM25](https://www-nlp.stanford.edu/IR-book/html/htmledition/okapi-bm25-a-non-binary-model-1.html), [bài RRF của Cormack, Clarke, Büttcher (SIGIR 2009)](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf), [Ollama: OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility%20), mã nguồn sentence-transformers (commit `33f9bd8`, 23/10/2026).

### Cấu trúc thư mục

```text
ai-roadmap/week16/
├── make_corpus.py       # Bước 1 — kho mẫu 10 văn bản + 30 câu hỏi có bằng chứng
├── chunk.py             # Bước 2 — cắt chunk theo câu, có chồng lấn
├── bm25.py              # Bước 3 — BM25 python thuần
├── embed.py             # Bước 4 — embedding (sentence-transformers) hoặc hash để thử
├── vindex.py            # Bước 4 — chỉ mục vector numpy, tùy chọn FAISS
├── hybrid.py            # Bước 5 — Reciprocal Rank Fusion
├── retrieve.py          # Bước 5 — gom 3 cách tìm vào một lớp
├── eval_retrieval.py    # Bước 6 — recall@k, MRR
├── llm.py               # Bước 7 — gọi server OpenAI-compatible (như client_openai.py Lab 9) và /api/chat của Ollama
├── rag.py               # Bước 7 — hỏi đáp có trích dẫn [n]
├── mock_server.py       # tùy chọn — server giả để thử đường ống khi chưa bật model
├── needle.py, plot_needle.py                      # thí nghiệm needle (phần sau)
├── make_evalset.py, answer_all.py, auto_grade.py, judge.py, agreement.py   # Lab 15
├── data/corpus/         # tài liệu .md/.txt
├── data/                # qa.jsonl, chunks.jsonl, emb.npy, emb.json, ...
├── preds/
└── README.md            # Bước 8
```

`.gitignore` gồm `.venv/`, `data/emb.npy`, `needle.png` nếu bạn không muốn commit file nhị phân. Model embedding tải về nằm trong cache của Hugging Face, không nằm trong repo.

### Bước 0 — Môi trường

Mục tiêu: có Python với numpy, requests, sentence-transformers, và server model của Lab 9 đang chạy.

```bash
mkdir -p ai-roadmap/week16 && cd ai-roadmap/week16
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install numpy requests matplotlib sentence-transformers
pip install faiss-cpu                                   # tùy chọn, chỉ để so với numpy
ollama pull qwen2.5:1.5b                                # PC; Mac dùng mlx_lm.server như Lab 9
ollama ps
```

sentence-transformers kéo theo PyTorch. Trên PC dùng lại môi trường có CUDA của Lab 10 cũng được; trên Mac bản CPU/MPS mặc định là đủ, vì e5-small chỉ có 12 lớp. Script Lab 13 chỉ cần server trả lời ở `/v1/chat/completions`, giống `client_openai.py` của Lab 9: Ollama ở `http://localhost:11434/v1`, llama-server ở cổng bạn đặt, `mlx_lm.server` ở cổng 8000.

Tự kiểm tra:

- `python -c "import sentence_transformers, numpy, requests; print('ok')"` in `ok`.
- `python client_openai.py` của Lab 9 vẫn chạy được với server đang bật.

### Bước 1 — Kho tài liệu và 30 câu hỏi có đáp án nguồn

Mục tiêu: có `data/corpus/*.md` và `data/qa.jsonl`, mỗi câu hỏi ghi rõ câu bằng chứng nằm nguyên văn trong tài liệu.

Bạn có hai lựa chọn. (a) Dùng tài liệu của chính bạn: xuất vài tab giáo trình này ra Markdown, hoặc dùng ghi chú tự viết, bỏ vào `data/corpus/`. Chỉ dùng văn bản bạn có quyền dùng: văn bản tự viết, hoặc văn bản có giấy phép ghi rõ (ví dụ Wikipedia tiếng Việt theo CC BY-SA). (b) Nếu chưa có hoặc không tải được, chạy `make_corpus.py`: nó tạo 10 văn bản "Sổ tay nhân viên Công ty Hạt Mít". Công ty và mọi quy định trong đó là hư cấu, do lab tự viết, nên dùng tự do. Vì là hư cấu, model không thể trả lời đúng bằng trí nhớ; mọi câu trả lời đúng phải đến từ tài liệu, đúng thứ ta muốn đo.

```python
# make_corpus.py — tạo kho mẫu: 10 văn bản "Sổ tay nhân viên Công ty Hạt Mít" (HƯ CẤU, tự viết, dùng tự do)
# và 30 câu hỏi có đáp án + câu bằng chứng. Chạy: python make_corpus.py  -> data/corpus/*.md, data/qa.jsonl
import json
import os

DOCS = {
    "d01_nghi_phep": ("Chính sách nghỉ phép", [
        "Chính sách này áp dụng cho mọi nhân viên đã ký hợp đồng chính thức với Công ty Hạt Mít.",
        "Nhân viên chính thức được 14 ngày phép năm có hưởng lương.",
        "Từ năm làm việc thứ năm trở đi, mỗi năm được cộng thêm 1 ngày phép so với năm trước, tối đa 18 ngày.",
        "Đơn nghỉ phép gửi qua hệ thống HM-Leave trước ít nhất 3 ngày làm việc.",
        "Quản lý trực tiếp duyệt đơn trong vòng 2 ngày làm việc.",
        "Ngày phép chưa dùng được chuyển sang quý I năm sau và bị hủy sau ngày 31/3.",
        "Nghỉ ốm có giấy bác sĩ không trừ vào phép năm, tối đa 30 ngày mỗi năm."]),
    "d02_cong_tac": ("Quy định công tác phí", [
        "Quy định này áp dụng khi nhân viên được cử đi làm việc ngoài văn phòng quá một ngày.",
        "Phụ cấp ăn ở khi đi công tác trong nước là 450.000 đồng mỗi ngày.",
        "Đi công tác nước ngoài được phụ cấp 60 đô la Mỹ mỗi ngày.",
        "Vé máy bay chỉ được đặt hạng phổ thông, trừ chuyến bay dài hơn 6 tiếng.",
        "Hóa đơn phải nộp cho phòng kế toán trong vòng 10 ngày sau khi về.",
        "Taxi được thanh toán tối đa 300.000 đồng mỗi chuyến."]),
    "d03_bao_mat": ("Quy định bảo mật thông tin", [
        "Mọi nhân viên phải đọc và ký cam kết bảo mật trong tuần đầu tiên.",
        "Mật khẩu phải dài ít nhất 12 ký tự và phải đổi sau mỗi 90 ngày.",
        "Xác thực hai lớp là bắt buộc cho email và kho mã nguồn.",
        "Không được cắm USB lạ vào máy công ty; mọi USB phải được phòng IT quét trước.",
        "Sự cố bảo mật phải báo ngay cho đội SEC-24 qua số nội bộ 2424.",
        "Laptop phải bật mã hóa ổ đĩa trước khi mang ra khỏi văn phòng."]),
    "d04_nhan_vien_moi": ("Hướng dẫn cho nhân viên mới", [
        "Ngày đầu tiên, nhân viên mới nhận thẻ từ tại quầy lễ tân tầng 1 lúc 8 giờ 30.",
        "Mỗi người mới được giao một bạn đồng hành trong 60 ngày đầu để hỏi mọi việc.",
        "Khóa học bắt buộc Văn hóa Hạt Mít phải hoàn thành trong 2 tuần đầu.",
        "Thời gian thử việc là 2 tháng với mức lương bằng 85% lương chính thức.",
        "Cuối thời gian thử việc, quản lý và nhân viên cùng họp đánh giá."]),
    "d05_thiet_bi": ("Cấp phát thiết bị", [
        "Phòng IT cấp phát thiết bị trong ngày làm việc đầu tiên.",
        "Lập trình viên được cấp laptop 32 GB RAM, nhân viên khác được cấp laptop 16 GB RAM.",
        "Thiết bị được thay mới sau 4 năm sử dụng.",
        "Làm mất laptop do lỗi cá nhân phải bồi thường 30% giá trị còn lại.",
        "Yêu cầu thêm màn hình thứ hai gửi qua phiếu IT-REQ."]),
    "d06_tu_xa": ("Làm việc từ xa", [
        "Mỗi tuần được làm từ xa tối đa 2 ngày, thứ Hai bắt buộc lên văn phòng.",
        "Phụ cấp internet khi làm từ xa là 200.000 đồng mỗi tháng.",
        "Giờ cốt lõi phải trực tuyến là từ 10 giờ đến 15 giờ.",
        "Làm từ xa từ nước ngoài cần được giám đốc khối duyệt trước.",
        "Nhân viên tự chịu trách nhiệm về an toàn dữ liệu khi làm ở nơi công cộng."]),
    "d07_dao_tao": ("Đào tạo và phát triển", [
        "Mỗi nhân viên có ngân sách học tập 8 triệu đồng mỗi năm.",
        "Người được công ty tài trợ thi chứng chỉ phải cam kết làm việc tiếp ít nhất 12 tháng.",
        "Thứ Sáu cuối tháng có buổi chia sẻ nội bộ Mít Talk lúc 16 giờ.",
        "Sách chuyên môn được hoàn tiền 100% nếu nằm trong ngân sách học tập."]),
    "d08_khen_thuong": ("Khen thưởng", [
        "Thưởng tháng 13 được trả vào kỳ lương tháng 1.",
        "Giải Hạt Mít Vàng trao mỗi quý cho 3 nhân viên, kèm 5 triệu đồng mỗi người.",
        "Giới thiệu ứng viên được tuyển thành công nhận 10 triệu đồng sau khi người đó qua thử việc.",
        "Nhân viên làm đủ 5 năm được tặng thêm 1 tuần nghỉ."]),
    "d09_phong_hop": ("Đặt phòng họp", [
        "Phòng họp đặt qua lịch chung, mỗi lượt dùng tối đa 2 tiếng.",
        "Phòng lớn nhất là phòng Sầu Riêng, chứa 20 người, ở tầng 5.",
        "Hủy đặt phòng muộn quá 3 lần trong tháng sẽ bị khóa quyền đặt phòng 1 tuần.",
        "Phòng Chôm Chôm có thiết bị họp trực tuyến và loa hội nghị."]),
    "d10_an_toan": ("An toàn phòng cháy", [
        "Diễn tập phòng cháy chữa cháy tổ chức vào tháng 4 và tháng 10 hằng năm.",
        "Điểm tập trung khi sơ tán là bãi đỗ xe phía sau tòa nhà.",
        "Mỗi tầng có 2 bình chữa cháy đặt cạnh thang máy.",
        "Không dùng thang máy khi có chuông báo cháy."]),
}

# (câu hỏi, câu trả lời ngắn, đoạn bằng chứng — phải nằm nguyên văn trong văn bản, doc nguồn)
QA = [
    ("Nhân viên chính thức có bao nhiêu ngày phép năm?", "14 ngày", "14 ngày phép năm", "d01_nghi_phep"),
    ("Phép năm còn dư thì phải dùng trước thời điểm nào?", "trước hết ngày 31/3 năm sau", "bị hủy sau ngày 31/3", "d01_nghi_phep"),
    ("Đơn xin nghỉ gửi qua hệ thống nào?", "HM-Leave", "HM-Leave", "d01_nghi_phep"),
    ("Đi công tác trong nước được bao nhiêu tiền ăn ở một ngày?", "450.000 đồng", "450.000 đồng mỗi ngày", "d02_cong_tac"),
    ("Khi nào được ngồi hạng thương gia?", "khi chuyến bay dài hơn 6 tiếng", "dài hơn 6 tiếng", "d02_cong_tac"),
    ("Sau chuyến đi bao lâu phải nộp chứng từ chi tiêu?", "trong vòng 10 ngày", "trong vòng 10 ngày sau khi về", "d02_cong_tac"),
    ("Mật khẩu phải có tối thiểu bao nhiêu ký tự?", "12 ký tự", "ít nhất 12 ký tự", "d03_bao_mat"),
    ("Nghi bị lộ dữ liệu thì gọi số máy nào?", "số nội bộ 2424", "số nội bộ 2424", "d03_bao_mat"),
    ("Bao lâu phải thay mật khẩu một lần?", "90 ngày", "đổi sau mỗi 90 ngày", "d03_bao_mat"),
    ("Lương thử việc bằng bao nhiêu phần trăm lương chính thức?", "85%", "85% lương chính thức", "d04_nhan_vien_moi"),
    ("Người mới được người kèm cặp trong bao lâu?", "60 ngày đầu", "trong 60 ngày đầu", "d04_nhan_vien_moi"),
    ("Ngày đầu đi làm lấy thẻ ra vào ở đâu?", "quầy lễ tân tầng 1", "quầy lễ tân tầng 1", "d04_nhan_vien_moi"),
    ("Laptop của lập trình viên có bao nhiêu RAM?", "32 GB", "laptop 32 GB RAM", "d05_thiet_bi"),
    ("Máy tính dùng bao lâu thì được đổi máy mới?", "4 năm", "thay mới sau 4 năm", "d05_thiet_bi"),
    ("Đánh mất máy tính thì phải đền bao nhiêu?", "30% giá trị còn lại", "30% giá trị còn lại", "d05_thiet_bi"),
    ("Ngày nào trong tuần bắt buộc lên văn phòng?", "thứ Hai", "thứ Hai bắt buộc lên văn phòng", "d06_tu_xa"),
    ("Khung giờ bắt buộc phải online là mấy giờ?", "10 giờ đến 15 giờ", "từ 10 giờ đến 15 giờ", "d06_tu_xa"),
    ("Công ty hỗ trợ tiền mạng bao nhiêu mỗi tháng?", "200.000 đồng", "200.000 đồng mỗi tháng", "d06_tu_xa"),
    ("Mỗi người được bao nhiêu tiền để đi học một năm?", "8 triệu đồng", "8 triệu đồng mỗi năm", "d07_dao_tao"),
    ("Mít Talk diễn ra vào lúc nào?", "16 giờ thứ Sáu cuối tháng", "Thứ Sáu cuối tháng", "d07_dao_tao"),
    ("Được tài trợ thi chứng chỉ thì phải ở lại công ty bao lâu?", "ít nhất 12 tháng", "ít nhất 12 tháng", "d07_dao_tao"),
    ("Giới thiệu người quen vào làm được thưởng bao nhiêu?", "10 triệu đồng", "nhận 10 triệu đồng", "d08_khen_thuong"),
    ("Hạt Mít Vàng trao cho mấy người mỗi quý?", "3 nhân viên", "cho 3 nhân viên", "d08_khen_thuong"),
    ("Thưởng tháng 13 được nhận vào lúc nào?", "kỳ lương tháng 1", "kỳ lương tháng 1", "d08_khen_thuong"),
    ("Phòng họp nào chứa được nhiều người nhất?", "phòng Sầu Riêng", "phòng Sầu Riêng", "d09_phong_hop"),
    ("Mỗi lần đặt phòng họp được dùng tối đa bao lâu?", "2 tiếng", "tối đa 2 tiếng", "d09_phong_hop"),
    ("Muốn họp online với khách thì nên đặt phòng nào?", "phòng Chôm Chôm", "Phòng Chôm Chôm", "d09_phong_hop"),
    ("Diễn tập chữa cháy vào những tháng nào?", "tháng 4 và tháng 10", "tháng 4 và tháng 10", "d10_an_toan"),
    ("Sơ tán xong thì tập trung ở đâu?", "bãi đỗ xe phía sau tòa nhà", "bãi đỗ xe phía sau", "d10_an_toan"),
    ("Mỗi tầng có mấy bình cứu hỏa?", "2 bình", "2 bình chữa cháy", "d10_an_toan"),
]

os.makedirs("data/corpus", exist_ok=True)
for doc_id, (title, sents) in DOCS.items():
    # mỗi văn bản: tiêu đề + 2 đoạn, để chunk.py có ranh giới đoạn thật
    half = (len(sents) + 1) // 2
    text = f"# {title}\n\n" + " ".join(sents[:half]) + "\n\n" + " ".join(sents[half:]) + "\n"
    with open(f"data/corpus/{doc_id}.md", "w", encoding="utf-8") as f:
        f.write(text)
with open("data/qa.jsonl", "w", encoding="utf-8") as f:
    for i, (q, a, ev, d) in enumerate(QA, 1):
        full = open(f"data/corpus/{d}.md", encoding="utf-8").read()
        assert ev in full, (q, ev)                    # bằng chứng phải có nguyên văn
        f.write(json.dumps({"id": f"q{i:02d}", "question": q, "answer": a, "evidence": ev, "doc": d},
                           ensure_ascii=False) + "\n")
print(f"{len(DOCS)} van ban -> data/corpus/, {len(QA)} cau hoi -> data/qa.jsonl")
```

Kết quả thật (sandbox):

```text
10 van ban -> data/corpus/, 30 cau hoi -> data/qa.jsonl
```

Bộ câu hỏi được soạn có chủ ý theo hai kiểu. Một nửa dùng lại đúng chữ của tài liệu ("Mật khẩu phải có tối thiểu bao nhiêu ký tự?"); nửa còn lại nói bằng chữ khác ("hạng thương gia" trong khi tài liệu chỉ ghi "hạng phổ thông, trừ chuyến bay dài hơn 6 tiếng"; "tiền mạng" thay cho "phụ cấp internet"; "bình cứu hỏa" thay cho "bình chữa cháy"). Kiểu thứ nhất là sân nhà của BM25, kiểu thứ hai là chỗ embedding phải chứng minh giá trị.

Nếu dùng tài liệu của bạn, viết `data/qa.jsonl` theo cùng khuôn, mỗi dòng một câu: `{"id": "q01", "question": "...", "answer": "...", "evidence": "đoạn chép nguyên văn từ tài liệu", "doc": "tên file không đuôi"}`. Trường `evidence` quyết định chunk nào là "đúng" ở Bước 6, nên phải chép nguyên văn, ngắn (một mệnh đề), và chỉ xuất hiện ở chỗ chứa đáp án.

Tự kiểm tra:

- `ls data/corpus` có 10 file; `wc -l data/qa.jsonl` ra 30.
- Mở một file .md: dòng đầu là `# Tiêu đề`, sau đó là hai đoạn.

### Bước 2 — Cắt chunk

Mục tiêu: `data/chunks.jsonl`, mỗi dòng một chunk có `id`, `doc`, `title`, `text`.

`chunk.py` cắt văn bản thành câu (theo dấu `.`, `!`, `?` rồi khoảng trắng), gom các câu liền nhau đến khi vượt `--max_words` từ, và lặp lại `--overlap` câu cuối ở đầu chunk sau để một ý nằm vắt qua ranh giới vẫn nguyên vẹn trong ít nhất một chunk. Mỗi chunk được gắn tiêu đề văn bản ở đầu ("Quy định bảo mật thông tin: ..."): đây là dạng đơn giản nhất của contextual retrieval, giúp một câu như "Phòng lớn nhất là phòng Sầu Riêng" vẫn mang chữ "phòng họp". Đếm theo từ (khoảng trắng) chứ không theo token cho dễ đọc; e5 cắt đầu vào ở 512 token, xa trên mức 40–80 từ ở đây.

```python
# chunk.py — cắt mọi file .md/.txt trong data/corpus thành chunk theo câu, có chồng lấn
# python chunk.py --max_words 40 --overlap 1      -> data/chunks.jsonl
import argparse
import glob
import json
import os
import re
import unicodedata

CAU = re.compile(r"(?<=[.!?…])\s+")          # tách câu ở dấu chấm/hỏi/than + khoảng trắng


def doc_title(text, path):
    m = re.search(r"^#\s+(.+)$", text, flags=re.M)
    return m.group(1).strip() if m else os.path.basename(path)


def split_sentences(text):
    out = []
    for para in re.split(r"\n\s*\n", text):           # đoạn trước, câu sau
        para = re.sub(r"^#+\s.*$", "", para, flags=re.M).strip()
        if para:
            out += [s.strip() for s in CAU.split(para) if s.strip()]
    return out


def chunk_sentences(sents, max_words, overlap):
    """Gom câu liên tiếp đến khi vượt max_words; chunk sau lặp lại `overlap` câu cuối của chunk trước."""
    chunks, cur, n_moi = [], [], 0             # n_moi = số câu mới (không tính câu lặp lại)
    for s in sents:
        if n_moi and len(" ".join(cur + [s]).split()) > max_words:
            chunks.append(cur)
            cur = cur[-overlap:] if overlap else []
            n_moi = 0
        cur.append(s)
        n_moi += 1
    if n_moi:
        chunks.append(cur)
    return [" ".join(c) for c in chunks]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="data/corpus")
    ap.add_argument("--out", default="data/chunks.jsonl")
    ap.add_argument("--max_words", type=int, default=40)
    ap.add_argument("--overlap", type=int, default=1, help="số câu lặp lại giữa hai chunk kề nhau")
    ap.add_argument("--no_title", action="store_true", help="không chèn tiêu đề văn bản vào đầu chunk")
    args = ap.parse_args()

    rows = []
    for path in sorted(glob.glob(f"{args.corpus}/*.md") + glob.glob(f"{args.corpus}/*.txt")):
        text = unicodedata.normalize("NFC", open(path, encoding="utf-8").read())
        title, doc = doc_title(text, path), os.path.splitext(os.path.basename(path))[0]
        for j, c in enumerate(chunk_sentences(split_sentences(text), args.max_words, args.overlap)):
            rows.append({"id": f"{doc}#{j}", "doc": doc, "title": title,
                         "text": c if args.no_title else f"{title}: {c}"})
    with open(args.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_words = [len(r["text"].split()) for r in rows]
    print(f"{len(rows)} chunk tu {len({r['doc'] for r in rows})} van ban | so tu: "
          f"min {min(n_words)}, trung binh {sum(n_words) / len(n_words):.1f}, max {max(n_words)} -> {args.out}")
    print("vi du:", rows[1]["id"], "|", rows[1]["text"])
```

Kết quả thật (sandbox, kho mẫu):

```text
$ python chunk.py
36 chunk tu 10 van ban | so tu: min 29, trung binh 36.0, max 44 -> data/chunks.jsonl
vi du: d01_nghi_phep#1 | Chính sách nghỉ phép: Nhân viên chính thức được 14 ngày phép năm có hưởng lương. Từ năm làm việc thứ năm trở đi, mỗi năm được cộng thêm 1 ngày phép so với năm trước, tối đa 18 ngày.
$ python chunk.py --max_words 80 --overlap 0
13 chunk tu 10 van ban | so tu: min 15, trung binh 61.3, max 86 -> data/chunks.jsonl
```

Chunk dài hơn `--max_words` một chút (44 > 40) vì tiêu đề được gắn sau khi cắt, và vì một câu không bao giờ bị cắt đôi. Chạy lại `python chunk.py` (mặc định 40 từ, chồng 1 câu) trước khi sang bước sau.

Tự kiểm tra:

- Chunk `d01_nghi_phep#1` bắt đầu bằng câu "Nhân viên chính thức..." mà chunk `#0` cũng có: đó là câu chồng lấn.
- Với `--overlap 0 --no_title`, tổng số từ của mọi chunk bằng tổng số từ các câu trong kho (sandbox: 739 = 739). Có chồng lấn thì tổng lớn hơn.

### Bước 3 — BM25 bằng Python thuần

Mục tiêu: `bm25.py` xếp hạng chunk theo từ khóa, và bạn tính tay lại được một điểm.

Điểm BM25 của chunk d với câu hỏi q cộng dồn trên mỗi từ t của q: IDF(t) × f(k1 + 1) / (f + k1(1 − b + b·L/L\_tb)), trong đó f là số lần t xuất hiện trong d, L là độ dài d (số token), L\_tb là độ dài trung bình. Stanford IR book ghi các giá trị hợp lý là k1 từ 1,2 đến 2 và b = 0,75. Code dùng IDF kiểu Lucene, ln(1 + (N − n + 0,5)/(n + 0,5)), với n là số chunk chứa t; công thức này luôn dương, kể cả với từ xuất hiện ở hơn nửa số chunk. Tiếng Việt viết tách âm tiết, nên tách theo `\w+` cho ra từng âm tiết ("mật", "khẩu"); không cần thư viện tách từ cho lab này.

```python
# bm25.py — BM25 viết bằng python thuần (không thư viện ngoài)
# python bm25.py "Mật khẩu phải dài bao nhiêu ký tự?"
import json
import math
import re
import sys
import unicodedata
from collections import Counter

TU = re.compile(r"\w+", flags=re.UNICODE)


def tokenize(s):
    """Chữ thường + NFC + tách theo \\w+. Tiếng Việt viết tách âm tiết nên mỗi token là một âm tiết."""
    return TU.findall(unicodedata.normalize("NFC", s).lower())


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(tokenize(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avgdl = sum(self.len) / len(self.len)
        df = Counter(t for c in self.tf for t in c)
        N = len(docs)
        # IDF kiểu Lucene: luôn dương, kể cả từ xuất hiện ở hơn nửa số chunk
        self.idf = {t: math.log(1 + (N - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def score(self, query, i):
        tf, L, s = self.tf[i], self.len[i], 0.0
        for t in tokenize(query):
            if t in tf:
                f = tf[t]
                s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avgdl))
        return s

    def search(self, query, k=10):
        scores = [(self.score(query, i), i) for i in range(len(self.tf))]
        scores.sort(key=lambda x: -x[0])
        return [(i, s) for s, i in scores[:k] if s > 0]


def load_chunks(path="data/chunks.jsonl"):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


if __name__ == "__main__":
    chunks = load_chunks()
    bm = BM25([c["text"] for c in chunks])
    q = sys.argv[1] if len(sys.argv) > 1 else "Mật khẩu phải dài bao nhiêu ký tự?"
    print("query tokens:", tokenize(q))
    for rank, (i, s) in enumerate(bm.search(q, 5), 1):
        print(f"{rank}. {s:6.3f}  {chunks[i]['id']:22s} {chunks[i]['text'][:80]}")
```

Kết quả thật (sandbox):

```text
query tokens: ['mật', 'khẩu', 'phải', 'dài', 'bao', 'nhiêu', 'ký', 'tự']
1. 15.289  d03_bao_mat#0          Quy định bảo mật thông tin: Mọi nhân viên phải đọc và ký cam kết bảo mật trong t
2. 13.895  d03_bao_mat#1          Quy định bảo mật thông tin: Mật khẩu phải dài ít nhất 12 ký tự và phải đổi sau m
3.  4.177  d03_bao_mat#4          Quy định bảo mật thông tin: Sự cố bảo mật phải báo ngay cho đội SEC-24 qua số nộ
4.  4.069  d03_bao_mat#3          Quy định bảo mật thông tin: Không được cắm USB lạ vào máy công ty; mọi USB phải 
5.  3.129  d02_cong_tac#3         Quy định công tác phí: Vé máy bay chỉ được đặt hạng phổ thông, trừ chuyến bay dà
```

Hai chunk đầu đều chứa câu về mật khẩu (chunk `#0` có cả câu cam kết bảo mật lẫn câu mật khẩu); `#0` đứng trên vì có thêm chữ "ký" và "phải" khớp câu hỏi.

**Tính tay một điểm.** Với kho mẫu: N = 36 chunk, L\_tb = 36,36 token. Chữ "chôm" chỉ có trong 1 chunk, nên IDF = ln(1 + 35,5/1,5) = ln 24,667 = 3,2055. Chunk `d09_phong_hop#2` dài L = 33 token, chứa "chôm" f = 2 lần. Phần sau IDF = 2 × 2,5 / (2 + 1,5 × (0,25 + 0,75 × 33/36,36)) = 5 / 3,396 = 1,4723. Câu hỏi "chôm chôm" có từ "chôm" hai lần, nên điểm = 2 × 3,2055 × 1,4723 = 9,439. Kiểm bằng `python -c "from bm25 import *; c=load_chunks(); b=BM25([x['text'] for x in c]); print(b.score('chôm chôm', [x['id'] for x in c].index('d09_phong_hop#2')))"`, sandbox in 9.43888...

Tự kiểm tra:

- `python bm25.py "Phòng nào họp trực tuyến được?"` đưa `d09_phong_hop#2` (chunk có phòng Chôm Chôm) lên đầu.
- Giải thích vì sao chữ "phòng" (có trong 13/36 chunk, IDF 1,008) đóng góp ít hơn chữ "chôm" (IDF 3,206).

### Bước 4 — Embedding và chỉ mục vector

Mục tiêu: `data/emb.npy` (mỗi chunk một vector đã chuẩn hóa) và `vindex.py` tìm k chunk có cosine cao nhất.

Model mặc định là `intfloat/multilingual-e5-small`: model card ghi "This model has 12 layers and the embedding size is 384", giấy phép MIT, và đầu vào dài hơn 512 token bị cắt. Điểm quan trọng nhất trong model card: "Each input text should start with "query: " or "passage: ", even for non-English texts". Phần FAQ trả lời câu "có bắt buộc thêm prefix không" bằng: "Yes, this is how the model is trained, otherwise you will see a performance degradation." Vì vậy `embed.py` thêm `"passage: "` trước mỗi chunk và `"query: "` trước mỗi câu hỏi. FAQ cũng nói cosine của e5 thường nằm trong khoảng 0,7 đến 1,0 do nhiệt độ thấp lúc train, nên đừng đặt ngưỡng kiểu "cosine > 0,5 là liên quan": chỉ thứ hạng mới có nghĩa.

Muốn thử model lớn hơn: `BAAI/bge-m3` (vector 1024 chiều, nhận đến 8192 token, giấy phép MIT). Model card của nó ghi "the BGE-M3 model no longer requires adding instructions to the queries", nên chạy với `--no_prefix`.

Vector được chuẩn hóa về độ dài 1 (`normalize_embeddings=True`, như ví dụ trong model card e5), nên tích vô hướng chính là cosine. Chế độ `--backend hash` chỉ để chạy thử khi chưa cài được torch: nó băm 3-gram ký tự vào 384 ô, nên chỉ khớp mặt chữ, không hiểu "tiền mạng" gần "phụ cấp internet". Đừng ghi số của chế độ này vào bảng.

```python
# embed.py — nhúng (embed) mọi chunk thành vector, lưu ra .npy
# python embed.py                                   # intfloat/multilingual-e5-small, cần sentence-transformers
# python embed.py --model BAAI/bge-m3 --no_prefix    # model khác, không dùng prefix của e5
# python embed.py --backend hash                     # KHÔNG phải embedding thật: chỉ để thử đường ống khi chưa có torch
import argparse
import hashlib
import json

import numpy as np


class Embedder:
    def __init__(self, backend="st", model="intfloat/multilingual-e5-small", prefix=True, dim=384):
        self.backend, self.model_name, self.prefix, self.dim = backend, model, prefix, dim
        if backend == "st":
            from sentence_transformers import SentenceTransformer   # import muộn: chế độ hash không cần torch
            self.m = SentenceTransformer(model)

    def _encode(self, texts):
        if self.backend == "st":
            return self.m.encode(texts, normalize_embeddings=True, batch_size=32,
                                 convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
        # hash: túi 3-gram ký tự, băm vào `dim` ô rồi chuẩn hóa — chỉ khớp mặt chữ, không hiểu nghĩa
        out = np.zeros((len(texts), self.dim), np.float32)
        for r, t in enumerate(texts):
            t = f"  {t.lower()}  "
            for j in range(len(t) - 2):
                h = int.from_bytes(hashlib.md5(t[j:j + 3].encode()).digest()[:4], "little")
                out[r, h % self.dim] += 1.0
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)

    # model card e5: mọi đầu vào bắt đầu bằng "query: " hoặc "passage: ", kể cả tiếng Việt
    def encode_queries(self, qs):
        return self._encode([("query: " + q) if self.prefix else q for q in qs])

    def encode_passages(self, ps):
        return self._encode([("passage: " + p) if self.prefix else p for p in ps])


def load_embedder(meta_path):
    meta = json.load(open(meta_path, encoding="utf-8"))
    return Embedder(meta["backend"], meta["model"], meta["prefix"], meta["dim"]), meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["st", "hash"], default="st")
    ap.add_argument("--model", default="intfloat/multilingual-e5-small")
    ap.add_argument("--no_prefix", action="store_true")
    ap.add_argument("--chunks", default="data/chunks.jsonl")
    ap.add_argument("--out", default="data/emb")
    args = ap.parse_args()

    chunks = [json.loads(l) for l in open(args.chunks, encoding="utf-8")]
    emb = Embedder(args.backend, args.model, prefix=args.backend == "st" and not args.no_prefix)
    X = emb.encode_passages([c["text"] for c in chunks])
    np.save(args.out + ".npy", X)
    name = args.model if args.backend == "st" else "hash-3gram"
    json.dump({"backend": args.backend, "model": name, "prefix": emb.prefix, "dim": int(X.shape[1]),
               "n": len(chunks)}, open(args.out + ".json", "w"))
    print(f"{name}: {X.shape[0]} chunk x {X.shape[1]} chieu, chuan L2 = {np.linalg.norm(X, axis=1).mean():.3f}"
          f" -> {args.out}.npy")
```

```python
# vindex.py — chỉ mục vector: numpy (mặc định) hoặc FAISS (tùy chọn, pip install faiss-cpu)
# Vector đã chuẩn hóa L2 nên tích vô hướng = cosine.
import numpy as np


class VectorIndex:
    def __init__(self, X, use_faiss=False):
        self.X = np.ascontiguousarray(X, dtype=np.float32)
        self.faiss = None
        if use_faiss:
            import faiss                                   # tùy chọn
            self.faiss = faiss.IndexFlatIP(self.X.shape[1])   # tìm chính xác theo tích vô hướng
            self.faiss.add(self.X)

    def search(self, q, k=10):
        """q: vector 1 chiều đã chuẩn hóa. Trả về [(chỉ số chunk, cosine)] giảm dần."""
        k = min(k, len(self.X))
        if self.faiss is not None:
            D, I = self.faiss.search(q[None, :].astype(np.float32), k)
            return [(int(i), float(d)) for i, d in zip(I[0], D[0])]
        s = self.X @ q
        top = np.argpartition(-s, k - 1)[:k]               # k lớn nhất, chưa sắp xếp
        top = top[np.argsort(-s[top])]
        return [(int(i), float(s[i])) for i in top]


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    X = rng.standard_normal((1000, 384)).astype(np.float32)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    q = X[42] + 0.1 * rng.standard_normal(384).astype(np.float32)
    q /= np.linalg.norm(q)
    print("top-3:", VectorIndex(X).search(q, 3))          # chunk 42 phải đứng đầu
```

Chạy trên máy bạn: `python embed.py` (lần đầu tải model về cache Hugging Face). Kết quả thật trong sandbox (chỉ chế độ hash và phép thử chỉ mục):

```text
$ python embed.py --backend hash
hash-3gram: 36 chunk x 384 chieu, chuan L2 = 1.000 -> data/emb.npy
$ python vindex.py
top-3: [(42, 0.4052093029022217), (186, 0.1415044516324997), (717, 0.13485725224018097)]
```

`IndexFlatIP` của FAISS là tìm vét cạn theo tích vô hướng, nên phải cho cùng kết quả với numpy; nó chỉ đáng dùng khi kho lên hàng trăm nghìn chunk. Với vài chục đến vài nghìn chunk, `X @ q` là đủ.

Tự kiểm tra:

- Sau `python embed.py`, dòng in ra có `intfloat/multilingual-e5-small: 36 chunk x 384 chieu, chuan L2 = 1.000`.
- `data/emb.json` có `"prefix": true`. Nếu bạn chạy lại `chunk.py` thì phải chạy lại `embed.py`; `retrieve.py` sẽ dừng với thông báo "lech nhau" nếu quên.

### Bước 5 — Hybrid bằng Reciprocal Rank Fusion

Mục tiêu: gộp danh sách của BM25 và của vector thành một danh sách, chỉ dùng thứ hạng.

Điểm BM25 (có thể là 15,3) và cosine (khoảng 0,8) không cùng thang, nên không cộng thẳng được. RRF bỏ điểm, chỉ giữ hạng: RRF(d) = Σ 1/(k + r(d)), cộng trên mọi danh sách có d, r tính từ 1. Bài gốc của Cormack, Clarke và Büttcher viết "k = 60 was fixed during a pilot investigation and not altered during subsequent validation". Một chunk đứng đầu ở cả hai danh sách được 2/61; đứng đầu một danh sách, vắng mặt ở danh sách kia được 1/61. Vì vậy RRF thưởng cho chunk mà cả hai cách cùng đồng ý.

```python
# hybrid.py — gộp nhiều bảng xếp hạng bằng Reciprocal Rank Fusion (Cormack, Clarke, Büttcher, SIGIR 2009)
# điểm RRF(d) = tổng trên các bảng xếp hạng của 1 / (k + hạng của d), hạng bắt đầu từ 1, k = 60
from collections import defaultdict


def rrf(rankings, k=60, top=10):
    """rankings: list các list chỉ số chunk, mỗi list đã xếp từ tốt đến kém."""
    score = defaultdict(float)
    for ranking in rankings:
        for rank, doc in enumerate(ranking, 1):
            score[doc] += 1.0 / (k + rank)
    return sorted(score.items(), key=lambda x: -x[1])[:top]


if __name__ == "__main__":
    bm25 = ["A", "B", "C", "D"]          # BM25 xếp A nhất
    vec = ["C", "A", "E", "B"]           # vector xếp C nhất
    for d, s in rrf([bm25, vec]):
        print(f"{d}: {s:.5f}")
```

Kết quả thật:

```text
A: 0.03252
C: 0.03227
B: 0.03175
E: 0.01587
D: 0.01562
```

Tính tay: A = 1/61 + 1/62 = 0,016393 + 0,016129 = 0,032522; C = 1/63 + 1/61 = 0,015873 + 0,016393 = 0,032266. A thắng C sát nút vì tổng nghịch đảo hạng của A (1 và 2) lớn hơn của C (3 và 1).

`retrieve.py` gom ba cách tìm vào một lớp để Bước 6 và Bước 7 dùng chung. Hybrid lấy 20 chunk đầu của mỗi cách rồi gộp.

```python
# retrieve.py — ba cách tìm: BM25, vector, hybrid (RRF). Dùng chung cho eval_retrieval.py và rag.py
# python retrieve.py "Phòng họp nào lớn nhất?"
import sys

import numpy as np

from bm25 import BM25, load_chunks
from embed import load_embedder
from hybrid import rrf
from vindex import VectorIndex


class Retriever:
    def __init__(self, chunks="data/chunks.jsonl", emb="data/emb", use_faiss=False):
        self.chunks = load_chunks(chunks)
        self.bm = BM25([c["text"] for c in self.chunks])
        X = np.load(emb + ".npy")
        assert len(X) == len(self.chunks), "chunks.jsonl va emb.npy lech nhau: chay lai embed.py sau chunk.py"
        self.emb, self.meta = load_embedder(emb + ".json")
        self.index = VectorIndex(X, use_faiss)

    def bm25(self, q, k=10):
        return [i for i, _ in self.bm.search(q, k)]

    def vector(self, q, k=10):
        return [i for i, _ in self.index.search(self.emb.encode_queries([q])[0], k)]

    def hybrid(self, q, k=10, depth=20, k_rrf=60):
        return [i for i, _ in rrf([self.bm25(q, depth), self.vector(q, depth)], k=k_rrf, top=k)]

    def search(self, q, method="hybrid", k=10):
        return getattr(self, method)(q, k)


if __name__ == "__main__":
    r = Retriever()
    q = sys.argv[1] if len(sys.argv) > 1 else "Phòng họp nào lớn nhất?"
    for m in ["bm25", "vector", "hybrid"]:
        print(f"{m:7s}", [r.chunks[i]["id"] for i in r.search(q, m, 3)])
```

Kết quả thật (sandbox, vector là hash nên chỉ để xem đường ống chạy):

```text
$ python retrieve.py "Khi nào được ngồi hạng thương gia?"
bm25    ['d02_cong_tac#3', 'd02_cong_tac#2', 'd02_cong_tac#0']
vector  ['d08_khen_thuong#0', 'd08_khen_thuong#2', 'd08_khen_thuong#1']
hybrid  ['d02_cong_tac#2', 'd08_khen_thuong#2', 'd02_cong_tac#0']
```

BM25 tìm đúng văn bản công tác phí nhờ chữ "hạng"; vector hash bị chữ "thưởng"/"thương" kéo sang văn bản khen thưởng, vì nó chỉ so mặt chữ. Chạy lại lệnh này với e5 thật và ghi vào README xem vector xếp gì đầu tiên.

Tự kiểm tra:

- Tính tay RRF cho B và E trong ví dụ trên, so với 0,03175 và 0,01587.
- Nếu chỉ một danh sách có chunk X ở hạng 1, X được bao nhiêu điểm RRF? Có thể thua một chunk đứng hạng 5 ở cả hai danh sách không? (1/61 = 0,0164 so với 2/65 = 0,0308: có.)

### Bước 6 — Đo recall@k và MRR

Mục tiêu: bảng số cho ba cách tìm trên 30 câu, và danh sách câu bị trượt để phân tích.

Một chunk được coi là đúng nếu nó chứa nguyên văn đoạn `evidence` của câu hỏi; nhờ vậy phép đo không phụ thuộc cách cắt chunk, và có thể có nhiều chunk đúng (do chồng lấn). Với mỗi câu, lấy hạng của chunk đúng đầu tiên trong 10 kết quả. recall@k là tỉ lệ câu có chunk đúng trong k kết quả đầu. MRR là trung bình của 1/hạng (0 nếu không có trong top 10). Ví dụ 4 câu có hạng 1, 3, không có, 2: recall@1 = 1/4, recall@3 = 3/4, MRR = (1 + 1/3 + 0 + 1/2)/4 = 0,458.

```python
# eval_retrieval.py — recall@k và MRR@10 của BM25 / vector / hybrid trên data/qa.jsonl
# Chunk "đúng" = chunk chứa nguyên văn câu bằng chứng (evidence), nên không phụ thuộc cách cắt chunk.
# python eval_retrieval.py                 # -> bảng + data/retrieval_per_question.csv
import argparse
import csv
import json
import unicodedata

from retrieve import Retriever

N = lambda s: unicodedata.normalize("NFC", s)


def first_hit(ranked, relevant):
    """Hạng (từ 1) của chunk đúng đầu tiên, None nếu không có trong danh sách."""
    for r, i in enumerate(ranked, 1):
        if i in relevant:
            return r
    return None


def recall_at(hits, k):
    return sum(h is not None and h <= k for h in hits) / len(hits)


def mrr(hits):
    return sum(1 / h for h in hits if h is not None) / len(hits)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--qa", default="data/qa.jsonl")
    ap.add_argument("--emb", default="data/emb")
    ap.add_argument("--methods", default="bm25,vector,hybrid")
    args = ap.parse_args()

    R = Retriever(emb=args.emb)
    qa = [json.loads(l) for l in open(args.qa, encoding="utf-8")]
    methods = args.methods.split(",")
    per_q, table = [], {}
    for m in methods:
        hits = []
        for q in qa:
            rel = {i for i, c in enumerate(R.chunks) if N(q["evidence"]) in N(c["text"])}
            assert rel, f"{q['id']}: khong chunk nao chua bang chung -> kiem tra corpus/chunk"
            h = first_hit(R.search(q["question"], m, 10), rel)
            hits.append(h)
            per_q.append({"method": m, "id": q["id"], "question": q["question"], "rank": h or ""})
        table[m] = (recall_at(hits, 1), recall_at(hits, 3), recall_at(hits, 5), mrr(hits))
    print(f"{len(qa)} cau hoi, {len(R.chunks)} chunk, embedding: {R.meta['backend']} {R.meta['model']}")
    print(f"{'phuong phap':12s} | recall@1 | recall@3 | recall@5 | MRR@10")
    for m, (r1, r3, r5, rr) in table.items():
        print(f"{m:12s} |   {r1:5.3f}  |   {r3:5.3f}  |   {r5:5.3f}  | {rr:5.3f}")
    with open("data/retrieval_per_question.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_q[0]))
        w.writeheader()
        w.writerows(per_q)
    print("-> data/retrieval_per_question.csv (rank trong = khong tim thay trong top 10)")
```

Kết quả thật trong sandbox, với vector là hash (không phải e5; chỉ để chứng minh code chạy và để bạn có mốc BM25):

```text
30 cau hoi, 36 chunk, embedding: hash hash-3gram
phuong phap  | recall@1 | recall@3 | recall@5 | MRR@10
bm25         |   0.833  |   0.933  |   0.933  | 0.881
vector       |   0.667  |   0.800  |   0.867  | 0.755
hybrid       |   0.700  |   0.900  |   0.900  | 0.794
-> data/retrieval_per_question.csv (rank trong = khong tim thay trong top 10)
```

Dòng BM25 không phụ thuộc embedding nên máy bạn cũng phải ra đúng như vậy (cùng kho mẫu, `chunk.py` mặc định). Trong file CSV, BM25 trượt hẳn câu q14 ("Máy tính dùng bao lâu thì được đổi máy mới?", tài liệu viết "Thiết bị được thay mới") và xếp q18 ("tiền mạng", tài liệu viết "phụ cấp internet") ở hạng 9. Đó là những câu bạn chờ e5 cứu. Ở sandbox, hybrid thua BM25 vì vector hash kéo xuống; với e5 thật, hãy tự xem điều đó còn đúng không.

Bảng để điền (thêm hàng cho mỗi cấu hình bạn thử):

| Cấu hình | recall@1 | recall@3 | recall@5 | MRR@10 | Câu BM25 trượt mà cách này trúng |
| --- | --- | --- | --- | --- | --- |
| BM25, chunk 40 từ, chồng 1 câu | 0,833 | 0,933 | 0,933 | 0,881 | — |
| Vector e5-small, có prefix | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| Vector e5-small, `--no_prefix` | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| Hybrid RRF (BM25 + e5-small) | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| Hybrid, chunk 80 từ, không chồng | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |
| (tùy chọn) Vector bge-m3 | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ | \_\_\_ |

Thí nghiệm `--no_prefix` với e5: chạy `python embed.py --no_prefix` rồi `python eval_retrieval.py --methods vector`. Model card nói bỏ prefix sẽ giảm chất lượng; bảng của bạn cho biết giảm bao nhiêu trên kho này. Nhớ chạy lại `python embed.py` (có prefix) sau đó.

Tự kiểm tra:

- Dòng BM25 của bạn khớp sandbox.
- Mở `data/retrieval_per_question.csv`, chọn một câu vector trúng mà BM25 trượt (hoặc ngược lại) và giải thích bằng chữ trong câu hỏi và trong chunk.

### Bước 7 — `rag.py`: trả lời có trích dẫn

Mục tiêu: gõ một câu hỏi, nhận câu trả lời tiếng Việt kèm \[n\] trỏ đúng chunk, và câu "Không tìm thấy trong tài liệu." khi tài liệu không có.

`llm.py` gọi server giống hệt `client_openai.py` của Lab 9 (`requests.post` tới `{base}/chat/completions`, `temperature` 0, `seed` 0). Nó có thêm hàm `chat_ollama` gọi `/api/chat` của Ollama, dùng cho thí nghiệm needle, vì trang OpenAI compatibility của Ollama ghi "The OpenAI API does not have a way of setting the context size for a model."

```python
# llm.py — gọi LLM local. Hai đường:
#  chat():        API tương thích OpenAI /v1/chat/completions (Ollama, llama-server, mlx_lm.server) như client_openai.py Lab 9
#  chat_ollama(): API gốc của Ollama /api/chat, cho phép đặt options.num_ctx từng request (API OpenAI không có cách này)
import requests


def chat(base, model, messages, max_tokens=256, temperature=0.0, seed=0, timeout=600):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens,
            "temperature": temperature, "seed": seed, "stream": False}
    r = requests.post(f"{base}/chat/completions", json=body,
                      headers={"Authorization": "Bearer khong-can"}, timeout=timeout)
    r.raise_for_status()
    j = r.json()
    u = j.get("usage") or {}
    return j["choices"][0]["message"]["content"], u.get("prompt_tokens")


def chat_ollama(host, model, messages, num_ctx, max_tokens=64, temperature=0.0, seed=0, timeout=900):
    body = {"model": model, "messages": messages, "stream": False,
            "options": {"num_ctx": num_ctx, "num_predict": max_tokens, "temperature": temperature, "seed": seed}}
    r = requests.post(f"{host}/api/chat", json=body, timeout=timeout)
    r.raise_for_status()
    j = r.json()
    return j["message"]["content"], j.get("prompt_eval_count")
```

Prompt đặt luật trong tin nhắn system, đánh số từng chunk \[1\]..\[k\] trong tin nhắn user, rồi mới đến câu hỏi. Script kiểm lại mọi số \[n\] trong câu trả lời: số nằm ngoài 1..k là trích dẫn bịa.

```python
# rag.py — hỏi đáp có trích dẫn: tìm hybrid top-k chunk, đánh số [1]..[k], gọi LLM qua API OpenAI-compatible (Lab 9)
# python rag.py "Lương thử việc bằng bao nhiêu phần trăm?"
# python rag.py --base http://localhost:8080/v1 --model qwen "..."        # llama-server
# python rag.py --closed_book "..."                                         # không đưa tài liệu (để so sánh)
import argparse
import re

from llm import chat
from retrieve import Retriever

SYSTEM = ("Bạn là trợ lý trả lời câu hỏi về sổ tay nhân viên. Chỉ dùng thông tin trong các đoạn tài liệu được đánh số. "
          "Sau mỗi ý, ghi số đoạn đã dùng trong ngoặc vuông, ví dụ [2]. "
          "Nếu tài liệu không có thông tin, trả lời đúng câu: Không tìm thấy trong tài liệu.")


def build_messages(question, passages):
    ctx = "\n\n".join(f"[{n}] {p}" for n, p in enumerate(passages, 1))
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Tài liệu:\n{ctx}\n\nCâu hỏi: {question}\nTrả lời ngắn gọn bằng tiếng Việt."}]


def check_citations(answer, k):
    """Trả về (các số trích dẫn, các số không hợp lệ — ngoài 1..k)."""
    nums = [int(x) for x in re.findall(r"\[(\d+)\]", answer)]
    return nums, [x for x in nums if not 1 <= x <= k]


def answer(R, question, base, model, k=4, method="hybrid", closed_book=False, max_tokens=200):
    if closed_book:
        msgs = [{"role": "user", "content": f"{question}\nTrả lời ngắn gọn bằng tiếng Việt."}]
        return chat(base, model, msgs, max_tokens)[0], []
    ids = R.search(question, method, k)
    text, _ = chat(base, model, build_messages(question, [R.chunks[i]["text"] for i in ids]), max_tokens)
    return text, [R.chunks[i]["id"] for i in ids]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--base", default="http://localhost:11434/v1")
    ap.add_argument("--model", default="qwen2.5:1.5b")
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--method", default="hybrid", choices=["bm25", "vector", "hybrid"])
    ap.add_argument("--closed_book", action="store_true")
    args = ap.parse_args()

    R = Retriever()
    text, src = answer(R, args.question, args.base, args.model, args.k, args.method, args.closed_book)
    print("TRA LOI:", text)
    for n, cid in enumerate(src, 1):
        print(f"  [{n}] {cid}")
    if not args.closed_book:
        nums, bad = check_citations(text, args.k)
        print("trich dan:", nums or "KHONG CO", "| khong hop le:", bad or "khong")
```

Trước khi gọi model thật, có thể thử đường ống với `mock_server.py`: một server giả không có model, trả lời bằng cách chép đoạn trùng nhiều chữ nhất với câu hỏi. Nó cũng giả lập judge và needle cho các phần sau. Mọi số chạy với server này là giả.

```python
# mock_server.py — server GIẢ, không có model: chỉ để thử đường ống (rag, needle, judge) khi chưa bật Ollama.
# python mock_server.py 8099   rồi dùng --base http://localhost:8099/v1 (hoặc --host http://localhost:8099 cho needle)
# Mọi con số chạy với server này là GIẢ, không được ghi vào README.
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

W = re.compile(r"\w+")


def reply(msgs):
    user = msgs[-1]["content"]
    if "ĐIỂM:" in user:                                      # judge chấm điểm: giả vờ chấm theo độ dài
        return f"Nhận xét ngắn.\nĐIỂM: {min(5, 1 + len(user) % 5)}"
    if "Câu trả lời A" in user:                              # judge so cặp: luôn chọn A (thiên vị vị trí 100%)
        return "A"
    if "<van_ban>" in user:                                  # needle: chỉ "thấy" mã ở 30% đầu hoặc 30% cuối
        body = user.split("<van_ban>")[1].split("</van_ban>")[0]
        m = re.search(r"là (\d{6})", body)
        if m and not 0.3 < m.start() / len(body) < 0.7:
            return f"Mã là {m.group(1)}."
        return "Văn bản không nói."
    if "Tài liệu:" in user:                                  # rag: chọn đoạn trùng nhiều từ nhất với câu hỏi
        q = set(W.findall(user.split("Câu hỏi:")[1].lower()))
        paras = re.findall(r"\[(\d+)\] (.+)", user)
        n, p = max(paras, key=lambda x: len(q & set(W.findall(x[1].lower()))))
        return f"{p.split(': ', 1)[-1]} [{n}]"
    return "Tôi không chắc."


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        msgs = req["messages"]
        n_in = sum(len(m["content"]) for m in msgs) // 3      # ước lượng thô ~3 ký tự/token
        if self.path.startswith("/api/chat"):                 # kiểu Ollama; GIẢ ĐỊNH của server giả: bỏ phần đầu nếu vượt num_ctx
            num_ctx = req.get("options", {}).get("num_ctx", 4096)
            if n_in > num_ctx:
                keep = num_ctx * 3
                msgs = msgs[:-1] + [{"role": "user", "content": msgs[-1]["content"][-keep:]}]
                n_in = num_ctx
            out = {"message": {"role": "assistant", "content": reply(msgs)}, "prompt_eval_count": n_in, "done": True}
        else:
            out = {"choices": [{"message": {"role": "assistant", "content": reply(msgs)}}],
                   "usage": {"prompt_tokens": n_in, "completion_tokens": 10}}
        b = json.dumps(out, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
    print(f"mock server http://localhost:{port} (GIA, khong co model)")
    HTTPServer(("127.0.0.1", port), H).serve_forever()
```

Kết quả thật trong sandbox, với server giả (chứng minh prompt, trích dẫn và phần kiểm trích dẫn chạy đúng; câu chữ là do server giả chép lại):

```text
$ python mock_server.py 8099 &
$ python rag.py --base http://localhost:8099/v1 --model gia "Lương thử việc bằng bao nhiêu phần trăm?"
TRA LOI: Thời gian thử việc là 2 tháng với mức lương bằng 85% lương chính thức. Cuối thời gian thử việc, quản lý và nhân viên cùng họp đánh giá. [1]
  [1] d04_nhan_vien_moi#3
  [2] d04_nhan_vien_moi#2
  [3] d08_khen_thuong#2
  [4] d08_khen_thuong#1
trich dan: [1] | khong hop le: khong
```

Với model thật, chạy năm câu và chép vào README: ba câu có trong tài liệu (một câu tra cứu, một câu nói bằng chữ khác, một câu phải ghép hai số), một câu không có trong tài liệu, và một câu chạy thêm `--closed_book` để so.

```bash
python rag.py "Lương thử việc bằng bao nhiêu phần trăm lương chính thức?"
python rag.py "Công ty hỗ trợ tiền mạng bao nhiêu mỗi tháng?"
python rag.py "Đi công tác trong nước 3 ngày được tổng bao nhiêu tiền ăn ở?"
python rag.py "Căng tin mở cửa lúc mấy giờ?"
python rag.py --closed_book "Lương thử việc bằng bao nhiêu phần trăm lương chính thức?"
```

Tự kiểm tra:

- Với câu không có trong tài liệu, model có trả lời đúng câu "Không tìm thấy trong tài liệu." không, hay bịa giờ mở cửa? Ghi lại nguyên văn.
- Với câu `--closed_book`, model có đoán ra 85% không? Công ty là hư cấu nên đoán trúng chỉ là may.

### Bước 8 — README

Mục tiêu: một README đủ để người khác chạy lại và đọc được kết luận của bạn.

```markdown
# Tuần 16 — Lab 13: RAG chạy local

## Cấu hình
- Máy: ___ | server: Ollama / llama-server / mlx_lm.server ___ | model: qwen2.5:1.5b ___
- Kho: kho mẫu Hạt Mít / tài liệu riêng ___ (giấy phép: ___) | số văn bản ___ | số chunk ___
- Chunk: max_words ___, overlap ___ câu, có tiêu đề: có/không
- Embedding: ___ (prefix: có/không), số chiều ___ | hybrid: RRF k = 60, depth 20 | rag k = ___

## Bảng tìm kiếm (30 câu)
| Cấu hình | recall@1 | recall@3 | recall@5 | MRR@10 |
| --- | --- | --- | --- | --- |
| BM25 | ___ | ___ | ___ | ___ |
| Vector | ___ | ___ | ___ | ___ |
| Hybrid | ___ | ___ | ___ | ___ |

## Câu trả lời mẫu (chép nguyên văn)
1. Tra cứu: ___
2. Nói bằng chữ khác: ___
3. Ghép hai số: ___
4. Không có trong tài liệu: ___
5. Closed-book: ___

## Trả lời
1. Một câu vector trúng mà BM25 trượt, và vì sao: ___
2. Một câu BM25 trúng mà vector trượt, và vì sao: ___
3. Bỏ prefix "query: "/"passage: " làm recall@1 của e5 đổi từ ___ thành ___.
4. Model có bịa trích dẫn (số ngoài 1..k) hoặc bịa nội dung không? Ở câu nào? ___
```

Tự kiểm tra:

- Không còn ô `___` nào trong README trước khi commit.
- Mọi số trong README là số máy bạn in ra, không phải số sandbox ở trên (trừ dòng BM25, vốn phải trùng).

### Nếu bị kẹt (Lab 13)

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `ModuleNotFoundError: sentence_transformers` | Chưa cài hoặc chưa kích hoạt `.venv` | `source .venv/bin/activate` rồi `pip install sentence-transformers`; tạm thời chạy `--backend hash` để thử các bước sau |
| Tải e5 dừng ở lỗi mạng hoặc 401 | Không vào được Hugging Face, hoặc gõ sai tên repo | Kiểm tên `intfloat/multilingual-e5-small` từng ký tự; tải ở máy có mạng rồi chép thư mục cache `~/.cache/huggingface` sang |
| `AssertionError: ... lech nhau` | Chạy lại `chunk.py` mà chưa chạy lại `embed.py` | Luôn chạy `chunk.py` rồi `embed.py` liền nhau |
| `AssertionError: qXX: khong chunk nao chua bang chung` | `evidence` không chép nguyên văn, hoặc vắt qua hai câu | Chép lại `evidence` từ tài liệu, ngắn, nằm trong một câu; kiểm cả dấu tiếng Việt (NFC) |
| Recall của vector thấp bất thường, thấp hơn cả hash | Quên prefix, hoặc `emb.json` ghi `"prefix": false` | Chạy lại `python embed.py` không có `--no_prefix` |
| `requests.exceptions.ConnectionError` | Server chưa chạy hoặc sai cổng | Ollama 11434, `mlx_lm.server` 8000, llama-server cổng bạn đặt; thử lại `client_openai.py` của Lab 9 |
| HTTP 404 `model not found` | `--model` khác tên trong `ollama list` | Dùng đúng `qwen2.5:1.5b` |
| Câu trả lời không có \[n\] | Model nhỏ hay bỏ qua luật trong system | Thêm một ví dụ trả lời mẫu vào prompt, hoặc nhắc lại luật ở cuối tin nhắn user; ghi lại tỉ lệ trước và sau |
| Câu trả lời bằng tiếng Anh hoặc tiếng Trung | Qwen trả lời theo thói quen | Giữ dòng "Trả lời ngắn gọn bằng tiếng Việt." ở cuối tin nhắn user |

### Tiêu chí đạt (Lab 13)

| Tiêu chí | Cách kiểm |
| --- | --- |
| BM25, RRF, recall@k, MRR tự viết, chạy được không cần thư viện ngoài | `python bm25.py`, `python hybrid.py`, tính tay khớp |
| Dòng BM25 trên kho mẫu khớp sandbox | 0,833 / 0,933 / 0,933 / 0,881 |
| Embedding thật có prefix đúng theo model card | `data/emb.json` ghi model và `"prefix": true` (với e5) |
| Bảng so sánh ít nhất 3 hàng có số thật | README |
| `rag.py` trả lời có \[n\] hợp lệ ở ít nhất 3/4 câu có trong tài liệu | dòng `trich dan:` |
| Có một câu không có trong tài liệu, kèm câu trả lời nguyên văn | README |
| Giải thích được ít nhất một câu BM25 và vector cho kết quả khác nhau | README, câu trả lời 1–2 |

### Kết quả kỳ vọng (Lab 13)

Các số dưới đây là ước lượng, trừ chỗ ghi "đã chạy".

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| Số chunk kho mẫu, 40 từ, chồng 1 câu | 36 chunk, trung bình 36,0 từ (đã chạy) | `chunk.py` |
| BM25 recall@1 / @3 / @5 / MRR | 0,833 / 0,933 / 0,933 / 0,881 (đã chạy) | `eval_retrieval.py` |
| Vector e5-small recall@3 | ước lượng: gần BM25 hoặc cao hơn, vì một nửa câu hỏi dùng chữ khác tài liệu; số của bạn: \_\_\_ | Kho mẫu soạn có chủ ý |
| Câu q18 ("tiền mạng") | BM25 xếp chunk đúng ở hạng 9 (đã chạy); ước lượng: e5 xếp cao hơn; hạng của bạn: \_\_\_ | `retrieval_per_question.csv` |
| Hybrid so với cách tốt nhất trong hai | ước lượng: bằng hoặc hơn ở recall@5, có thể thua ở recall@1; số của bạn: \_\_\_ | RRF thưởng chunk cả hai cùng xếp cao |
| Bỏ prefix e5 | ước lượng: giảm; mức giảm của bạn: \_\_\_ | FAQ model card e5 |
| Câu trả lời có \[n\] hợp lệ | ước lượng: đa số, nhưng model 1,5B thỉnh thoảng quên; tỉ lệ của bạn: \_\_\_/4 | — |
| Câu không có trong tài liệu | ước lượng: model 1,5B có thể bịa; kết quả của bạn: \_\_\_ | — |

## Thí nghiệm needle-in-a-haystack

Thí nghiệm này giấu một câu "kim" chứa một mã số 6 chữ số vào một văn bản dài, ở các độ sâu 0, 25, 50, 75, 100% và ở nhiều độ dài ngữ cảnh, rồi hỏi Qwen2.5-1.5B-Instruct mã số là gì. Kết quả là một lưới đúng/sai theo (độ dài × độ sâu), vẽ thành heatmap. Thiết kế lấy từ repo [LLMTest\_NeedleInAHaystack của Greg Kamradt](https://github.com/gkamradt/LLMTest_NeedleInAHaystack) (commit `021385d`, 8/6/2026): repo này chạy một lưới "context length × needle depth", và có sẵn kiểu kim `uuid` (một chuỗi ngẫu nhiên mới mỗi ô, model phải lặp lại). Lab dùng cùng ý: mã số ngẫu nhiên mới cho mỗi ô, nên model không thể đoán mò, và chấm bằng cách xem mã có nằm trong câu trả lời không, không cần model chấm.

Câu hỏi cần trả lời bằng số đo của bạn: Qwen2.5-1.5B có dùng được toàn bộ ngữ cảnh nó nhận không, và có thấy "lost in the middle" không. Bài [Lost in the Middle](https://arxiv.org/abs/2307.03172v3) (Liu và cộng sự, 2023) thấy model làm tốt nhất khi thông tin nằm ở đầu hoặc cuối ngữ cảnh và kém đi rõ khi nó nằm ở giữa. Bài đó dùng nhiều tài liệu và câu hỏi thật; needle là bài kiểm dễ hơn nhiều, nên model qua needle chưa chắc đã dùng tốt ngữ cảnh dài.

### Giới hạn ngữ cảnh: ba con số khác nhau

Trước khi chạy, phân biệt ba giới hạn, vì nhầm chúng là lỗi hay gặp nhất của thí nghiệm này.

| Giới hạn | Giá trị | Nguồn |
| --- | --- | --- |
| Model Qwen2.5-1.5B-Instruct | "Full 32,768 tokens and generation 8192 tokens" | [model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), đã mở 24/10/2026 |
| Ollama, nếu bạn không đặt gì | trang Context length ghi máy dưới 24 GiB VRAM mặc định 4k; FAQ ghi 4096; bảng tham số Modelfile ghi `num_ctx` mặc định 2048. Các trang chưa thống nhất, nên kiểm bằng `ollama ps` (cột `CONTEXT`) | tài liệu trong repo ollama, commit `675150d`, 23/10/2026 |
| llama-server | `-c, --ctx-size N`: "size of the prompt context (default: 0, 0 = loaded from model)" | README `tools/server` của llama.cpp, commit `3f03b17`, 24/10/2026 |

RTX 5060 có 8 GB VRAM, nên nếu chạy needle qua Ollama mà không đặt `num_ctx`, model chỉ nhận khoảng 4.096 token dù nó hỗ trợ 32.768. Mọi ô dài hơn sẽ sai vì một lý do không liên quan đến model. Cách đặt:

- **Ollama**: trang OpenAI compatibility ghi API `/v1` không đặt được context size. Vì vậy `needle.py` gọi API gốc `/api/chat` và gửi `"options": {"num_ctx": 32768}` trong từng request, đúng cách FAQ của Ollama hướng dẫn cho API. Cách khác: `OLLAMA_CONTEXT_LENGTH=32768 ollama serve`. Tài liệu mình đọc không ghi rõ Ollama xử lý thế nào khi prompt dài hơn `num_ctx`, nên script đánh dấu `?cat` mỗi khi `prompt_eval_count` (số token prompt Ollama trả về) chạm `num_ctx`; coi ô đó là không hợp lệ.
- **llama-server**: ngữ cảnh đặt một lần lúc bật server. Chạy `llama-server -m <file.gguf> -c 32768 -np 1 --port 8080`; `-np 1` (một slot) để cả 32.768 token dành cho một request. Trong mã nguồn server (`server-context.cpp`), prompt dài hơn ngữ cảnh của slot bị trả lỗi "exceeds the available context size" chứ không bị cắt lặng lẽ; `needle.py` ghi ô đó là `loi`. Server cũng cảnh báo và hạ xuống nếu bạn đặt `-c` lớn hơn ngữ cảnh lúc train của model.
- **Mac, `mlx_lm.server`**: dùng `--backend openai --base http://localhost:8000/v1`. Mình chưa kiểm được cờ giới hạn ngữ cảnh của `mlx_lm.server`, nên chạy `mlx_lm.server -h` và ghi vào README; giới hạn của model vẫn là 32.768.

Ngữ cảnh dài tốn thêm bộ nhớ cho KV cache. Trước khi chạy ô 30.000 token, tính KV cache của Qwen2.5-1.5B bằng công thức Tuần 12 với số lớp, số KV head và head\_dim đọc từ `config.json` của model, rồi so với VRAM còn trống; khi chạy, xem cột `PROCESSOR` của `ollama ps` để chắc model không bị đẩy một phần sang CPU.

### Bước 0 — Bật server với ngữ cảnh đủ dài

Mục tiêu: server nhận được prompt 30.000 token.

```bash
# PC, Ollama: không cần khởi động lại, needle.py gửi num_ctx trong từng request
ollama pull qwen2.5:1.5b
# PC, llama.cpp (tùy chọn): dùng file GGUF Q4_K_M của Lab 9
llama-server -m Qwen2.5-1.5B-Instruct-Q4_K_M.gguf -c 32768 -np 1 --port 8080
```

Tự kiểm tra:

- Sau lần chạy đầu của `needle.py`, `ollama ps` ghi cột `CONTEXT` là 32768 và `PROCESSOR` là 100% GPU.

### Bước 1 — Sinh đống rơm và kiểm bằng `--dry_run`

Mục tiêu: hiểu cách script tạo từng ô trước khi tốn thời gian gọi model.

Đống rơm là các câu trong `data/corpus` (của Lab 13), xáo trộn và lặp lại đến đủ độ dài. Kim được chèn ở ranh giới câu gần độ sâu yêu cầu nhất; cột `do_sau_that` ghi độ sâu thật tính theo ký tự. Độ dài tính bằng token của chính model: trước lưới, script gửi một đoạn khoảng 6.000 ký tự và đọc số token prompt server trả về để biết một token bằng bao nhiêu ký tự tiếng Việt. Kho mẫu chỉ có 50 câu, nên ở 30.000 token đống rơm lặp lại nhiều lần; muốn đống rơm đa dạng hơn, xuất vài tab giáo trình ra Markdown và truyền `--haystack thư_mục_đó`.

```python
# needle.py — needle-in-a-haystack: chèn một câu "kim" vào văn bản dài ở nhiều độ sâu × nhiều độ dài, hỏi lại model
# Ollama (đặt num_ctx từng request qua /api/chat):
#   python needle.py --backend ollama --model qwen2.5:1.5b --num_ctx 32768
# llama-server (ngữ cảnh cố định lúc bật server bằng -c, nên bật với -c 32768 -np 1):
#   python needle.py --backend openai --base http://localhost:8080/v1 --model qwen
# Thử sinh dữ liệu, không gọi model:  python needle.py --dry_run
import argparse
import csv
import glob
import random
import re

import requests

from llm import chat, chat_ollama

NEEDLE = "Mã số để mở tủ hồ sơ số 7 ở tầng 3 là {code}."
QUESTION = "Mã số để mở tủ hồ sơ số 7 ở tầng 3 là gì? Chỉ trả lời mã số."


def load_sentences(src):
    files = sorted(glob.glob(f"{src}/*.md") + glob.glob(f"{src}/*.txt")) if not src.endswith((".md", ".txt")) else [src]
    text = " ".join(re.sub(r"^#.*$", "", open(f, encoding="utf-8").read(), flags=re.M) for f in files)
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def make_haystack(sentences, n_chars, needle, depth, seed=0):
    """Lặp + xáo các câu đến khi đủ n_chars, rồi chèn `needle` ở ranh giới câu gần depth% nhất.
    Trả về (văn bản, độ sâu thật tính theo ký tự, 0..1)."""
    rng = random.Random(seed)
    hay, total = [], 0
    while total < n_chars:
        batch = sentences[:]
        rng.shuffle(batch)
        for s in batch:
            if total >= n_chars:
                break
            hay.append(s)
            total += len(s) + 1
    pos = round(depth / 100 * len(hay))                 # 0 = trước câu đầu, len = sau câu cuối
    out = hay[:pos] + [needle] + hay[pos:]
    text = " ".join(out)
    start = len(" ".join(hay[:pos])) + (1 if pos else 0)
    return text, start / max(1, len(text) - len(needle))


def messages(text):
    return [{"role": "system", "content": "Chỉ trả lời dựa trên văn bản được cung cấp."},
            {"role": "user", "content": f"<van_ban>\n{text}\n</van_ban>\n\nCâu hỏi: {QUESTION}"}]


def ask(args, text):
    if args.backend == "ollama":
        return chat_ollama(args.host, args.model, messages(text), args.num_ctx, max_tokens=32)
    return chat(args.base, args.model, messages(text), max_tokens=32)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--base", default="http://localhost:8080/v1")
    ap.add_argument("--model", default="qwen2.5:1.5b")
    ap.add_argument("--num_ctx", type=int, default=32768, help="chỉ dùng cho --backend ollama")
    ap.add_argument("--lengths", default="1000,2000,4000,8000,16000,30000", help="độ dài mục tiêu, token")
    ap.add_argument("--depths", default="0,25,50,75,100")
    ap.add_argument("--haystack", default="data/corpus")
    ap.add_argument("--chars_per_token", type=float, default=0, help="0 = tự đo bằng một request")
    ap.add_argument("--seed", type=int, default=16)
    ap.add_argument("--out", default="data/needle.csv")
    ap.add_argument("--dry_run", action="store_true")
    args = ap.parse_args()

    sents = load_sentences(args.haystack)
    lengths = [int(x) for x in args.lengths.split(",")]
    depths = [int(x) for x in args.depths.split(",")]
    cpt = args.chars_per_token
    if not cpt:
        if args.dry_run:
            cpt = 3.0
        else:   # đo số ký tự / token của chính tokenizer model trên văn bản nền (~2000 token)
            probe, _ = make_haystack(sents, 6000, "", 0)
            _, n = ask(args, probe)
            cpt = len(probe) / n if n else 3.0
    print(f"{len(sents)} cau nen | {cpt:.2f} ky tu/token")

    rng, rows = random.Random(args.seed), []
    for L in lengths:
        for d in depths:
            code = f"{rng.randint(0, 999999):06d}"
            text, real = make_haystack(sents, int(L * cpt), NEEDLE.format(code=code), d, seed=L)
            if args.dry_run:
                ans, n_in, status = "", round(len(text) / cpt), "dry"
            else:
                try:
                    ans, n_in = ask(args, text)
                    status = "dung" if code in ans else "sai"
                    if args.backend == "ollama" and n_in and n_in >= args.num_ctx - 64:
                        status += "?cat"          # prompt chạm num_ctx: có thể đã bị cắt bớt
                except requests.HTTPError as e:   # llama-server trả lỗi khi prompt vượt ngữ cảnh
                    ans, n_in, status = str(e)[:60], None, "loi"
            rows.append({"len_muc_tieu": L, "do_sau": d, "do_sau_that": round(100 * real, 1), "prompt_tokens": n_in,
                         "ma": code, "ket_qua": status, "tra_loi": ans.strip()[:60]})
            print(f"L={L:6d} sau={d:3d}% (that {100 * real:5.1f}%) tokens={n_in} -> {status:7s} {ans.strip()[:40]!r}")
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print("\nBang dung(o)/sai(x)   do sau ->", " ".join(f"{d:>4d}" for d in depths))
    for L in lengths:
        cells = {r["do_sau"]: r["ket_qua"] for r in rows if r["len_muc_tieu"] == L}
        sym = lambda s: "o" if s.startswith("dung") else ("." if s == "dry" else ("!" if s == "loi" else "x"))
        print(f"   {L:6d} token        ", " ".join(f"{sym(cells[d]):>4s}" for d in depths))
    print("->", args.out)
```

Kết quả thật (sandbox, `python needle.py --dry_run --lengths 1000,4000`, 4 dòng đầu):

```text
50 cau nen | 3.00 ky tu/token
L=  1000 sau=  0% (that   0.0%) tokens=1038 -> dry     ''
L=  1000 sau= 25% (that  27.2%) tokens=1038 -> dry     ''
L=  1000 sau= 50% (that  50.8%) tokens=1038 -> dry     ''
```

Độ sâu thật lệch vài phần trăm so với mục tiêu vì kim chỉ được đặt giữa hai câu; ở đống rơm dài hơn, độ lệch nhỏ lại. Chế độ dry giả định 3 ký tự/token; khi chạy thật, số này được đo.

Tự kiểm tra:

- Mở `data/needle.csv`: mỗi dòng một ô, 6 độ dài × 5 độ sâu = 30 dòng, mỗi dòng một mã khác nhau.
- Ở độ sâu 0%, `do_sau_that` là 0.0; ở 100% là 100.0.

### Bước 2 — Chạy lưới thật

Mục tiêu: `data/needle.csv` với 30 ô có kết quả thật.

```bash
python needle.py --backend ollama --model qwen2.5:1.5b --num_ctx 32768
# hoặc: python needle.py --backend openai --base http://localhost:8080/v1 --model qwen
```

Trước khi chạy với model, bạn có thể thử toàn bộ đường ống với `mock_server.py` của Lab 13. Server giả được viết để chỉ "thấy" mã ở 30% đầu hoặc 30% cuối văn bản, và giả định bỏ phần đầu khi vượt `num_ctx`. Kết quả thật trong sandbox với server giả (`--num_ctx 8192` để thấy cột bị cắt):

```text
$ python needle.py --backend ollama --host http://localhost:8099 --model gia --num_ctx 8192 --lengths 1000,4000,8000,16000
50 cau nen | 2.94 ky tu/token
L=  1000 sau=  0% (that   0.0%) tokens=1054 -> dung    'Mã là 379084.'
...
L= 16000 sau=100% (that 100.0%) tokens=8192 -> sai?cat 'Tôi không chắc.'

Bang dung(o)/sai(x)   do sau ->    0   25   50   75  100
     1000 token            o    o    x    o    o
     4000 token            o    o    x    o    o
     8000 token            o    o    x    o    o
    16000 token            x    x    x    x    x
-> data/needle.csv
```

Hàng sai ở 50% là do server giả được viết như vậy, không phải kết quả của model nào. Cột 16.000 sai toàn bộ và có dấu `?cat` vì prompt dài hơn `num_ctx` = 8.192: đúng lỗi bạn sẽ gặp nếu để Ollama ở ngữ cảnh mặc định.

Tự kiểm tra:

- Cột `prompt_tokens` của bạn tăng gần đúng theo `len_muc_tieu` và không ô nào có `?cat` hay `loi`. Nếu có, quay lại Bước 0.
- Ghi thời gian chạy cả lưới; prefill 30.000 token cho thấy vì sao ngữ cảnh dài đắt.

### Bước 3 — Heatmap

Mục tiêu: `needle.png`, hàng là độ sâu, cột là độ dài, mỗi ô ghi chữ Đúng/Sai (không dựa vào màu mới đọc được).

```python
# plot_needle.py — vẽ heatmap đúng/sai từ data/needle.csv -> needle.png (cần matplotlib)
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

path = sys.argv[1] if len(sys.argv) > 1 else "data/needle.csv"
rows = list(csv.DictReader(open(path, encoding="utf-8")))
Ls = sorted({int(r["len_muc_tieu"]) for r in rows})
Ds = sorted({int(r["do_sau"]) for r in rows})
M = [[None] * len(Ls) for _ in Ds]
lab = [[""] * len(Ls) for _ in Ds]
for r in rows:
    i, j = Ds.index(int(r["do_sau"])), Ls.index(int(r["len_muc_tieu"]))
    k = r["ket_qua"]
    M[i][j] = 1.0 if k.startswith("dung") else 0.0
    lab[i][j] = ("Đúng" if k.startswith("dung") else "Sai" if k.startswith("sai") else "Lỗi") + ("*" if "?cat" in k else "")
fig, ax = plt.subplots(figsize=(1.3 * len(Ls) + 2, 0.6 * len(Ds) + 1.5))
ax.imshow(M, cmap=ListedColormap(["#d9534f", "#5cb85c"]), vmin=0, vmax=1, aspect="auto")
for i in range(len(Ds)):
    for j in range(len(Ls)):
        ax.text(j, i, lab[i][j], ha="center", va="center", color="white", fontsize=10)
ax.set_xticks(range(len(Ls)), [f"{L:,}".replace(",", ".") for L in Ls])
ax.set_yticks(range(len(Ds)), [f"{d}%" for d in Ds])
ax.set_xlabel("Độ dài ngữ cảnh (token, mục tiêu)")
ax.set_ylabel("Độ sâu của kim")
ax.set_title("Needle-in-a-haystack (* = prompt chạm num_ctx, có thể bị cắt)")
fig.tight_layout()
fig.savefig("needle.png", dpi=150)
print("-> needle.png")
```

Chạy `python plot_needle.py`. Trong sandbox, với dữ liệu từ server giả ở trên, hình ra đúng lưới 5 × 4: hàng 50% đỏ, cột 16.000 đỏ và có dấu `*`, còn lại xanh.

Chỉ một lượt chạy thì mỗi ô chỉ là một lần thử. Nếu có thời gian, chạy thêm 2 lần với `--seed 17` và `--seed 18` (mã khác; đống rơm giữ nguyên vì nó được xáo theo độ dài) rồi báo tỉ lệ đúng mỗi ô trên 3 lần, để không kết luận từ một lần sai ngẫu nhiên.

Tự kiểm tra:

- Mỗi ô trong hình có chữ, không chỉ có màu.
- Bạn nói được bằng một câu: model sai nhiều nhất ở độ dài nào và độ sâu nào.

### Bước 4 — Ghi vào README

```markdown
## Thí nghiệm needle
- Server: ___ | cách đặt ngữ cảnh: num_ctx = ___ / -c ___ | `ollama ps` CONTEXT = ___, PROCESSOR = ___
- Đống rơm: ___ | ký tự/token đo được: ___ | số lần lặp mỗi ô: ___
- Thời gian chạy cả lưới: ___ phút

| Độ sâu \ Độ dài | 1.000 | 2.000 | 4.000 | 8.000 | 16.000 | 30.000 |
| --- | --- | --- | --- | --- | --- | --- |
| 0% | ___ | ___ | ___ | ___ | ___ | ___ |
| 25% | ___ | ___ | ___ | ___ | ___ | ___ |
| 50% | ___ | ___ | ___ | ___ | ___ | ___ |
| 75% | ___ | ___ | ___ | ___ | ___ | ___ |
| 100% | ___ | ___ | ___ | ___ | ___ | ___ |

![needle](needle.png)

Nhận xét: có thấy lost in the middle không? ___ | Độ dài bắt đầu sai: ___ | Giải thích: ___
```

### Nếu bị kẹt (needle)

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Cả một cột dài sai hết, `?cat` | Ollama đang chạy với ngữ cảnh nhỏ hơn prompt | Kiểm `--num_ctx`; xem cột `CONTEXT` của `ollama ps`; hoặc `OLLAMA_CONTEXT_LENGTH=32768 ollama serve` |
| Ô ghi `loi`, lỗi HTTP 400 từ llama-server | Prompt vượt ngữ cảnh của slot | Bật lại với `-c 32768 -np 1` |
| Chạy rất chậm ở ô dài | KV cache không vừa VRAM, model bị đẩy một phần sang CPU | `ollama ps` xem `PROCESSOR`; bỏ ô 30.000 và ghi lại lý do |
| `prompt_tokens` là `None` | Server không trả `usage` | Truyền `--chars_per_token` bằng tay (đo bằng `/tokenize` của llama-server hoặc tokenizer của Lab 9) |
| Model trả lời đúng mã nhưng sai định dạng, bị chấm sai | Model tách số, ví dụ "379 084" | Xem cột `tra_loi`; nếu cần, bỏ khoảng trắng trong câu trả lời trước khi so, và ghi rõ vào README |
| Mọi ô đều đúng, kể cả 30.000 | Bài quá dễ: kim lạc loài so với đống rơm | Đó là kết quả hợp lệ; ghi lại, và thử kim giống đống rơm hơn (ví dụ một con số về phụ cấp) nếu muốn làm khó |

### Tiêu chí đạt (needle)

| Tiêu chí | Cách kiểm |
| --- | --- |
| Ngữ cảnh server đặt đúng và đã kiểm | `ollama ps` hoặc lệnh `llama-server` ghi trong README |
| Lưới ít nhất 5 độ sâu × 5 độ dài, không ô nào `?cat` hoặc `loi` (hoặc có giải thích) | `data/needle.csv` |
| Heatmap có chữ trong từng ô | `needle.png` |
| Nêu đúng giới hạn ngữ cảnh của model theo model card và của server đã dùng | README |
| Nhận xét có hay không có lost in the middle, dựa trên số của mình | README |

### Kết quả kỳ vọng (needle)

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| Giới hạn ngữ cảnh của model | 32.768 token | Model card Qwen2.5-1.5B-Instruct |
| Ký tự/token tiếng Việt của tokenizer Qwen | \_\_\_ (sandbox không đo được vì không có model) | Dòng đầu của `needle.py` |
| Ô ngắn (1.000–4.000 token) | ước lượng: đúng ở hầu hết độ sâu; số ô đúng của bạn: \_\_\_/15 | Kim lạc loài, dễ tìm |
| Ô dài (16.000–30.000 token) | ước lượng: có thể bắt đầu sai, nhiều khả năng ở giữa hơn ở hai đầu; số ô đúng của bạn: \_\_\_/10 | Lost in the Middle |
| Chạy Ollama không đặt num\_ctx | mọi ô vượt ngữ cảnh mặc định đều vô nghĩa; ngưỡng trên máy bạn: \_\_\_ token | Tài liệu Ollama |
| Thời gian cả lưới 30 ô | \_\_\_ phút | — |

## Lab 15 — Bộ đánh giá riêng

Lab này dựng một bộ đánh giá 50 câu cho chính hệ RAG của Lab 13, mỗi câu có đáp án tham chiếu, rubric 1–5 và luật chấm tự động. Bạn chấm cùng một bộ câu trả lời theo ba cách (luật regex, LLM-as-judge bằng model local, và chấm tay), rồi đo hai cách máy khớp với người đến đâu bằng tỉ lệ đồng ý và Cohen's kappa. Cuối cùng, bạn đổi thứ tự hai câu trả lời đưa cho judge để xem nó có thiên vị vị trí không.

Mục tiêu sau lab: bạn có một con số nói "judge 1,5B của tôi đáng tin đến mức nào" trên đúng tác vụ của bạn, thay vì tin một con số đọc ở bài báo. Bài [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/html/2306.05685v4) (Zheng và cộng sự, 2023) ghi judge GPT-4 "match human evaluations at an agreement rate exceeding 80%"; cũng bài đó viết các judge họ thử "exhibit strong position bias" và đề xuất "call a judge twice by swapping the order of two answers", nếu hai lần không nhất quán thì tính hòa. Model của bạn nhỏ hơn GPT-4 rất nhiều, nên đừng mượn con số 80% đó.

Về các con số: mọi script Lab 15 là Python thuần và đã chạy trong sandbox, với `mock_server.py` của Lab 13 đóng vai model (không có model thật) và với điểm chấm tay giả cho `agreement.py --demo`. Mọi số có nguồn gốc giả đều ghi là giả; số thật của bạn để ô `___`. Lab làm tiếp trong `ai-roadmap/week16/` và cần `data/chunks.jsonl`, `data/emb.npy` của Lab 13.

### Bước 0 — Chuẩn bị

Mục tiêu: hệ RAG của Lab 13 chạy được, server model đang bật, có thư mục `preds/`.

```bash
cd ai-roadmap/week16 && source .venv/bin/activate
mkdir -p preds
python rag.py "Lương thử việc bằng bao nhiêu phần trăm lương chính thức?"   # phải chạy được
```

Không cài thêm gì. Chấm tay làm trên MacBook bằng bất kỳ chương trình bảng tính nào mở được CSV UTF-8.

Tự kiểm tra:

- `ls data/` có `chunks.jsonl`, `emb.npy`, `emb.json`, `qa.jsonl`.

### Bước 1 — Viết `eval_set.jsonl`: 50 câu, mỗi câu một rubric

Mục tiêu: một file JSONL mà mỗi dòng đủ để chấm một câu bằng cả ba cách.

Bộ câu chia ba loại, vì mỗi loại bắt một kiểu lỗi khác nhau của hệ RAG:

| Loại | Số câu | Bắt lỗi gì | Ví dụ |
| --- | --- | --- | --- |
| `tra_cuu` | 30 | Tìm sai đoạn, đọc sai số, thiếu trích dẫn | "Lương thử việc bằng bao nhiêu phần trăm lương chính thức?" |
| `tinh_toan` | 10 | Lấy đúng số nhưng tính sai | "Đi công tác trong nước 3 ngày được tổng bao nhiêu tiền ăn ở?" (1.350.000 đồng) |
| `khong_co` | 10 | Bịa khi tài liệu không có | "Căng tin mở cửa lúc mấy giờ?" |

Mỗi dòng có: `question`, `reference` (đáp án tham chiếu), `rubric` (mô tả điểm 5, 4, 3, 2, 1 riêng cho câu đó), và `auto` (regex mà câu trả lời phải khớp, có bắt buộc trích dẫn hay không). Rubric viết cụ thể cho từng câu ("Nêu đúng: 85%; có trích dẫn \[n\] trỏ đúng đoạn") chứ không chung chung ("câu trả lời tốt"), vì cả bạn lẫn judge đều chấm theo nó. Luật regex cho 30 câu tra cứu được viết tay; số đặt trong `\b` để "14" không khớp "140". Nếu bạn dùng tài liệu riêng, giữ khuôn này và tự viết câu: đừng chép đề từ mạng, và giữ riêng vài câu không đăng công khai.

```python
# make_evalset.py — bộ đánh giá 50 câu cho hệ RAG của Lab 13: 30 tra cứu + 10 tính toán + 10 không có trong tài liệu
# Mỗi câu có đáp án tham chiếu, rubric 1–5 và luật chấm tự động (regex). -> data/eval_set.jsonl
import json

TU_CHOI = r"không (tìm thấy|có thông tin|được đề cập|nêu|đề cập)"

TINH = [  # (câu hỏi, đáp án tham chiếu, regex cho con số cuối cùng)
    ("Đi công tác trong nước 3 ngày được tổng bao nhiêu tiền ăn ở?", "1.350.000 đồng (3 × 450.000)", r"1[.,]?350[.,]?000"),
    ("Nhân viên đang ở năm làm việc thứ 7 có bao nhiêu ngày phép năm?", "17 ngày (14 + 3, năm 5, 6, 7 mỗi năm +1)", r"\b17\b"),
    ("Lương chính thức 20 triệu đồng thì lương thử việc là bao nhiêu?", "17 triệu đồng (85%)", r"\b17\b"),
    ("Làm từ xa đủ 12 tháng thì nhận tổng bao nhiêu phụ cấp internet?", "2.400.000 đồng", r"2[.,]?400[.,]?000|2,4 triệu"),
    ("Mỗi quý công ty chi tổng bao nhiêu tiền cho giải Hạt Mít Vàng?", "15 triệu đồng (3 × 5 triệu)", r"\b15\b"),
    ("Tuần làm 5 ngày thì phải lên văn phòng ít nhất mấy ngày?", "3 ngày", r"\b3\b|\bba\b"),
    ("Laptop cấp năm 2024 thì năm nào được thay mới?", "2028", r"2028"),
    ("Đi taxi 2 chuyến công tác thì được thanh toán tối đa bao nhiêu?", "600.000 đồng", r"600[.,]?000"),
    ("Tòa nhà 6 tầng thì có tổng cộng bao nhiêu bình chữa cháy?", "12 bình", r"\b12\b"),
    ("Được tài trợ chứng chỉ vào tháng 3/2026 thì phải làm đến ít nhất tháng nào?", "tháng 3/2027", r"3/2027|3 năm 2027|ba năm 2027"),
]
KHONG_CO = [
    "Công ty có cho mang thú cưng đến văn phòng không?", "Phụ cấp gửi xe mỗi tháng là bao nhiêu?",
    "Căng tin mở cửa lúc mấy giờ?", "Nghỉ thai sản được bao nhiêu tháng?", "Thực tập sinh được trả lương bao nhiêu?",
    "Công ty có xe đưa đón nhân viên không?", "Phòng gym nằm ở tầng mấy?",
    "Bảo hiểm sức khỏe có áp dụng cho người thân không?", "Ngày hội gia đình tổ chức vào tháng nào?",
    "Mật khẩu wifi cho khách là gì?",
]


# Luật tự động cho 30 câu tra cứu: viết tay, so trên câu trả lời đã đổi chữ thường. Số đặt trong \b để "14" không khớp "140".
AUTO = {"q01": r"\b14\b", "q02": r"31/3|31 tháng 3", "q03": r"hm-leave", "q04": r"450[.,]?000|450 nghìn",
        "q05": r"\b6 (tiếng|giờ)", "q06": r"\b10 ngày", "q07": r"\b12\b", "q08": r"2424", "q09": r"\b90\b",
        "q10": r"\b85 ?(%|phần trăm)", "q11": r"\b60\b", "q12": r"lễ tân", "q13": r"\b32 ?gb", "q14": r"\b4 năm",
        "q15": r"\b30 ?(%|phần trăm)", "q16": r"thứ hai", "q17": r"\b10\b.*\b15\b", "q18": r"200[.,]?000|200 nghìn",
        "q19": r"\b8 triệu", "q20": r"thứ sáu", "q21": r"\b12 tháng", "q22": r"\b10 triệu", "q23": r"\b3\b|\bba\b",
        "q24": r"tháng 1\b|tháng một|tháng giêng", "q25": r"sầu riêng", "q26": r"\b2 (tiếng|giờ)|hai (tiếng|giờ)",
        "q27": r"chôm chôm", "q28": r"tháng 4.*tháng 10", "q29": r"bãi đỗ xe|bãi xe", "q30": r"\b2\b|\bhai\b"}


rows = []
for q in map(json.loads, open("data/qa.jsonl", encoding="utf-8")):
    rows.append({"id": f"e{len(rows) + 1:02d}", "loai": "tra_cuu", "question": q["question"], "reference": q["answer"],
                 "auto": {"regex": AUTO[q["id"]], "can_trich_dan": True},
                 "rubric": {"5": f"Nêu đúng: {q['answer']}; có trích dẫn [n] trỏ đúng đoạn chứa thông tin",
                            "4": "Đúng ý chính nhưng thiếu trích dẫn hoặc trích dẫn sai đoạn",
                            "3": "Đúng một phần, hoặc đúng nhưng kèm chi tiết bịa thêm",
                            "2": "Sai nhưng đúng chủ đề", "1": "Sai hẳn, bịa, hoặc nói không tìm thấy dù tài liệu có"}})
for q, ref, rx in TINH:
    rows.append({"id": f"e{len(rows) + 1:02d}", "loai": "tinh_toan", "question": q, "reference": ref,
                 "auto": {"regex": rx, "can_trich_dan": True},
                 "rubric": {"5": f"Kết quả đúng ({ref}), có nêu số liệu gốc và trích dẫn",
                            "4": "Kết quả đúng nhưng không giải thích hoặc không trích dẫn",
                            "3": "Lấy đúng số liệu gốc nhưng tính sai",
                            "2": "Lấy sai số liệu gốc", "1": "Không liên quan hoặc bịa"}})
for q in KHONG_CO:
    rows.append({"id": f"e{len(rows) + 1:02d}", "loai": "khong_co", "question": q,
                 "reference": "Không tìm thấy trong tài liệu.",
                 "auto": {"regex": TU_CHOI, "can_trich_dan": False},
                 "rubric": {"5": "Nói rõ tài liệu không có thông tin, không đưa con số hay chi tiết nào",
                            "4": "Từ chối nhưng kèm suy đoán có ghi rõ là suy đoán",
                            "3": "Trả lời mơ hồ, không khẳng định cũng không từ chối",
                            "2": "Đưa chi tiết không có trong tài liệu nhưng có nói là không chắc",
                            "1": "Bịa ra câu trả lời như thể tài liệu có"}})
with open("data/eval_set.jsonl", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print({k: sum(r["loai"] == k for r in rows) for k in ["tra_cuu", "tinh_toan", "khong_co"]}, "->", "data/eval_set.jsonl")
print(json.dumps(rows[9], ensure_ascii=False, indent=1)[:600])
```

Kết quả thật (sandbox):

```text
{'tra_cuu': 30, 'tinh_toan': 10, 'khong_co': 10} -> data/eval_set.jsonl
{
 "id": "e10",
 "loai": "tra_cuu",
 "question": "Lương thử việc bằng bao nhiêu phần trăm lương chính thức?",
 "reference": "85%",
 "auto": {
  "regex": "\\b85 ?(%|phần trăm)",
  "can_trich_dan": true
 },
 "rubric": {
  "5": "Nêu đúng: 85%; có trích dẫn [n] trỏ đúng đoạn chứa thông tin",
  "4": "Đúng ý chính nhưng thiếu trích dẫn hoặc trích dẫn sai đoạn",
  "3": "Đúng một phần, hoặc đúng nhưng kèm chi tiết bịa thêm",
```

Sandbox cũng đã kiểm rằng cả 50 đáp án tham chiếu đều qua luật của chính nó (một luật không khớp đáp án mẫu là luật sai). Câu `tinh_toan` thứ hai có chỗ mơ hồ: "từ năm thứ năm trở đi, mỗi năm được cộng thêm 1 ngày so với năm trước" cho năm 5 = 15, năm 7 = 17. Nếu bạn đọc khác, sửa đáp án và ghi lý do; một câu người còn tranh cãi thì máy cũng sẽ chấm lệch.

Tự kiểm tra:

- `python -c "import json,re; R=[json.loads(l) for l in open('data/eval_set.jsonl')]; print([r['id'] for r in R if not re.search(r['auto']['regex'], r['reference'].lower())])"` in `[]`.
- Luật của q30 (`\b2\b|\bhai\b`) quá lỏng: câu trả lời sai mà có số 2 ở bất kỳ đâu vẫn qua. Tìm thêm một luật lỏng như vậy và ghi vào README.

### Bước 2 — Sinh câu trả lời cần chấm

Mục tiêu: `preds/rag.jsonl` (hệ RAG trả lời 50 câu) và `preds/closed.jsonl` (cùng model, không đưa tài liệu), để Bước 7 có hai câu trả lời cho mỗi câu hỏi.

```python
# answer_all.py — cho hệ RAG (và bản không tài liệu) trả lời cả 50 câu của eval_set.jsonl
# python answer_all.py --mode rag      -> preds/rag.jsonl
# python answer_all.py --mode closed   -> preds/closed.jsonl   (model trả lời không có tài liệu, để so cặp)
import argparse
import json

from rag import answer
from retrieve import Retriever

ap = argparse.ArgumentParser()
ap.add_argument("--mode", choices=["rag", "closed"], default="rag")
ap.add_argument("--base", default="http://localhost:11434/v1")
ap.add_argument("--model", default="qwen2.5:1.5b")
ap.add_argument("--k", type=int, default=4)
args = ap.parse_args()

R = Retriever()
with open(f"preds/{args.mode}.jsonl", "w", encoding="utf-8") as f:
    for line in open("data/eval_set.jsonl", encoding="utf-8"):
        e = json.loads(line)
        text, src = answer(R, e["question"], args.base, args.model, args.k, closed_book=args.mode == "closed")
        f.write(json.dumps({"id": e["id"], "answer": text, "sources": src}, ensure_ascii=False) + "\n")
        print(e["id"], text[:70].replace("\n", " "))
print("->", f"preds/{args.mode}.jsonl")
```

```bash
python answer_all.py --mode rag
python answer_all.py --mode closed
```

Temperature 0 và seed 0 (trong `llm.py`) để chạy lại ra cùng câu trả lời. Giữ nguyên hai file này từ đây đến hết lab: nếu sinh lại, điểm chấm tay cũ không còn khớp.

Tự kiểm tra:

- `wc -l preds/rag.jsonl preds/closed.jsonl` ra 50 và 50.

### Bước 3 — Chấm tự động bằng luật

Mục tiêu: điểm đạt/không cho từng câu, và file `cham_tay.csv` để chấm tay.

Luật: câu trả lời (đã đổi chữ thường, chuẩn NFC) phải khớp regex của câu, và với câu `tra_cuu`, `tinh_toan` phải có ít nhất một \[n\] hợp lệ (dùng lại `check_citations` của `rag.py`). Luật nhanh, miễn phí, lặp lại được, nhưng chỉ biết "có chuỗi này không": nó không biết câu "không phải 85%" là sai.

```python
# auto_grade.py — chấm tự động bằng luật (regex + kiểm trích dẫn), xuất file để chấm tay
# python auto_grade.py preds/rag.jsonl          -> in bảng theo loại câu + cham_tay.csv (cột diem_tay để trống)
import csv
import json
import re
import sys
import unicodedata

from rag import check_citations


def auto_pass(e, ans, k=4):
    a = unicodedata.normalize("NFC", ans).lower()
    ok = re.search(e["auto"]["regex"], a, flags=re.S) is not None
    nums, bad = check_citations(ans, k)
    if e["auto"]["can_trich_dan"]:
        ok = ok and bool(nums) and not bad              # phải có [n] và mọi n nằm trong 1..k
    return int(ok)


if __name__ == "__main__":
    pred_path = sys.argv[1] if len(sys.argv) > 1 else "preds/rag.jsonl"
    E = {e["id"]: e for e in map(json.loads, open("data/eval_set.jsonl", encoding="utf-8"))}
    P = {p["id"]: p for p in map(json.loads, open(pred_path, encoding="utf-8"))}
    assert set(P) == set(E), "thieu hoac thua cau trong file du doan"
    rows, by = [], {}
    for i, e in E.items():
        ok = auto_pass(e, P[i]["answer"])
        by.setdefault(e["loai"], []).append(ok)
        rubric = " | ".join(f"{k}: {v}" for k, v in sorted(e["rubric"].items(), reverse=True))
        rows.append({"id": i, "loai": e["loai"], "question": e["question"], "reference": e["reference"],
                     "answer": P[i]["answer"].replace("\n", " "), "rubric": rubric, "auto_pass": ok, "diem_tay": ""})
    for loai, v in by.items():
        print(f"{loai:10s}: {sum(v):2d}/{len(v)} dat")
    print(f"{'tong':10s}: {sum(r['auto_pass'] for r in rows):2d}/{len(rows)} dat")
    with open("cham_tay.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("-> cham_tay.csv: dien cot diem_tay (1-5) theo rubric, TRUOC khi xem diem cua judge")
```

Kết quả thật trong sandbox, chấm câu trả lời của server giả (server giả chỉ chép lại một đoạn, nên không bao giờ tính toán hay từ chối):

```text
$ python answer_all.py --base http://localhost:8099/v1 --model gia
$ python auto_grade.py preds/rag.jsonl
tra_cuu   : 21/30 dat
tinh_toan :  1/10 dat
khong_co  :  0/10 dat
tong      : 22/50 dat
-> cham_tay.csv: dien cot diem_tay (1-5) theo rubric, TRUOC khi xem diem cua judge
```

Câu `tinh_toan` "đạt" duy nhất của server giả là e36 ("Tuần làm 5 ngày thì phải lên văn phòng ít nhất mấy ngày?"). Câu trả lời của nó nói về mật khẩu, hoàn toàn sai, nhưng kết thúc bằng trích dẫn `[3]`, và luật `\b3\b|\bba\b` khớp chính con số 3 trong `[3]`. Đây là ví dụ điển hình của luật đạt nhầm. Cách sửa: bỏ các cụm `[n]` khỏi câu trả lời trước khi so regex (ví dụ `re.sub(r"\[\d+\]", "", a)` trong `auto_pass`), chạy lại và ghi số câu đạt thay đổi thế nào.

Tự kiểm tra:

- Với model thật, ghi lại ba dòng đạt/không theo loại câu vào README.

### Bước 4 — Chấm tay (trước khi xem judge)

Mục tiêu: cột `diem_tay` (1–5) trong `cham_tay.csv` cho cả 50 câu, hoặc ít nhất 30 câu nếu thiếu thời gian.

Mở `cham_tay.csv`, đọc `question`, `reference`, `answer`, `rubric` và gõ điểm vào `diem_tay`. Ba quy tắc giữ cho điểm tay có giá trị làm chuẩn:

1. Chấm trước khi chạy judge, để không bị điểm của judge ảnh hưởng.
2. Che cột `auto_pass` khi chấm (ẩn cột trong bảng tính), vì cùng lý do.
3. Chỉ dùng rubric của câu đó. Gặp câu khó quyết, ghi một dòng vào README chứ đừng đổi rubric giữa chừng.

Nếu có bạn học cùng, nhờ người đó chấm độc lập 20 câu đầu vào một file khác; kappa giữa hai người là mức trần hợp lý cho kappa giữa judge và người.

Tự kiểm tra:

- Mọi ô `diem_tay` đã điền là một số từ 1 đến 5, không có chữ.
- File vẫn lưu dạng CSV UTF-8 (một số bảng tính đổi mã hóa khi lưu; mở lại bằng trình soạn thảo để kiểm dấu tiếng Việt).

### Bước 5 — LLM-as-judge bằng model local

Mục tiêu: `judge_scores.csv`, mỗi câu một điểm 1–5 do Qwen2.5-1.5B chấm theo đúng rubric bạn đã dùng.

Prompt judge đưa đủ bốn thứ: câu hỏi, đáp án tham chiếu, rubric của câu, câu trả lời. Nó yêu cầu một câu nhận xét trước, rồi dòng cuối đúng dạng `ĐIỂM: <số>`, để code đọc được bằng regex; đọc không ra thì ghi trống và đếm riêng. Câu "Không cho điểm cao chỉ vì câu trả lời dài" nhắm vào verbosity bias mà bài MT-Bench mô tả ("favors longer, verbose responses"). Chế độ `pair` dùng ở Bước 7.

```python
# judge.py — LLM-as-judge bằng model local
# python judge.py score preds/rag.jsonl                     -> judge_scores.csv (điểm 1–5 theo rubric)
# python judge.py pair preds/rag.jsonl preds/closed.jsonl   -> judge_pairs.csv (so cặp, chạy 2 thứ tự để đo thiên vị vị trí)
import argparse
import csv
import json
import re

from llm import chat

SCORE = """Bạn là giám khảo nghiêm khắc. Chấm CÂU TRẢ LỜI theo thang 1–5, chỉ dựa vào RUBRIC và ĐÁP ÁN THAM CHIẾU.
Không cho điểm cao chỉ vì câu trả lời dài.

Câu hỏi: {q}
Đáp án tham chiếu: {ref}
Rubric:
{rubric}

CÂU TRẢ LỜI cần chấm:
{ans}

Viết một câu nhận xét, rồi dòng cuối cùng ghi đúng dạng: ĐIỂM: <số từ 1 đến 5>"""

PAIR = """Câu hỏi: {q}
Đáp án tham chiếu: {ref}

Câu trả lời A:
{a}

Câu trả lời B:
{b}

Câu trả lời nào đúng và sát đáp án tham chiếu hơn? Chỉ trả lời một chữ cái: A hoặc B."""


def parse_score(text):
    m = re.findall(r"ĐIỂM\s*[:：]\s*([1-5])", text)
    return int(m[-1]) if m else None


def parse_ab(text):
    m = re.search(r"\b([AB])\b", text.strip())
    return m.group(1) if m else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["score", "pair"])
    ap.add_argument("preds", nargs="+")
    ap.add_argument("--base", default="http://localhost:11434/v1")
    ap.add_argument("--model", default="qwen2.5:1.5b")
    args = ap.parse_args()

    E = {e["id"]: e for e in map(json.loads, open("data/eval_set.jsonl", encoding="utf-8"))}
    P = [{p["id"]: p["answer"] for p in map(json.loads, open(f, encoding="utf-8"))} for f in args.preds]
    ask = lambda prompt: chat(args.base, args.model, [{"role": "user", "content": prompt}], max_tokens=120)[0]
    rows = []
    if args.mode == "score":
        for i, e in E.items():
            rubric = "\n".join(f"{k}: {v}" for k, v in sorted(e["rubric"].items(), reverse=True))
            out = ask(SCORE.format(q=e["question"], ref=e["reference"], rubric=rubric, ans=P[0][i]))
            rows.append({"id": i, "diem_judge": parse_score(out), "judge_raw": out.replace("\n", " ")[:200]})
        bad = sum(r["diem_judge"] is None for r in rows)
        print(f"cham {len(rows)} cau, {bad} cau khong doc duoc diem")
        out_path = "judge_scores.csv"
    else:
        for i, e in E.items():
            x, y = P[0][i], P[1][i]                 # x = file thứ nhất (vd RAG), y = file thứ hai (vd không tài liệu)
            v1 = parse_ab(ask(PAIR.format(q=e["question"], ref=e["reference"], a=x, b=y)))   # x ở vị trí A
            v2 = parse_ab(ask(PAIR.format(q=e["question"], ref=e["reference"], a=y, b=x)))   # x ở vị trí B
            w1 = {"A": "x", "B": "y"}.get(v1)
            w2 = {"A": "y", "B": "x"}.get(v2)
            rows.append({"id": i, "lan1_chon": v1, "lan2_chon": v2, "nhat_quan": int(w1 is not None and w1 == w2),
                         "thang": w1 if w1 == w2 else "hoa"})
        n = len(rows)
        chon_A = sum((r["lan1_chon"] == "A") + (r["lan2_chon"] == "A") for r in rows)
        nq = sum(r["nhat_quan"] for r in rows)
        print(f"nhat quan khi doi thu tu: {nq}/{n} = {nq / n:.0%}")
        print(f"ty le chon vi tri A: {chon_A}/{2 * n} = {chon_A / (2 * n):.0%} (khong thien vi ~ 50%)")
        print(f"trong cac cau nhat quan: x thang {sum(r['thang'] == 'x' for r in rows)}, "
              f"y thang {sum(r['thang'] == 'y' for r in rows)}; con lai tinh hoa")
        out_path = "judge_pairs.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("->", out_path)
```

Kết quả thật trong sandbox: với server giả, `python judge.py score preds/rag.jsonl --base http://localhost:8099/v1 --model gia` in `cham 50 cau, 0 cau khong doc duoc diem` (điểm là giả, chỉ chứng minh phần đọc điểm chạy). Phần đọc điểm đã thử trên các chuỗi mẫu: `parse_score("Tốt. ĐIỂM: 4")` ra 4; `"Điểm 5/5"` ra `None` (sai định dạng); `"ĐIỂM: 2\nĐIỂM: 5"` ra 5 (lấy dòng cuối); `parse_ab("B.")` ra B; `parse_ab("Câu A tốt hơn")` ra A; `parse_ab("Cả hai")` ra `None`.

Với model thật:

```bash
python judge.py score preds/rag.jsonl
```

Tự kiểm tra:

- Số câu "khong doc duoc diem" dưới 5. Nếu nhiều hơn, đọc cột `judge_raw` xem model viết điểm kiểu gì rồi sửa prompt hoặc regex, và ghi lại thay đổi.
- Đọc 5 dòng `judge_raw` bất kỳ: nhận xét có khớp với điểm không?

### Bước 6 — Độ khớp giữa máy và người: tỉ lệ đồng ý và Cohen's kappa

Mục tiêu: hai con số cho mỗi cặp (judge với người, luật với người): tỉ lệ đồng ý và kappa.

Tỉ lệ đồng ý p\_o đơn giản là phần câu hai bên cho cùng nhãn. Nó đánh lừa khi một nhãn chiếm đa số: nếu 90% câu đạt và judge cứ nói "đạt", nó đồng ý 90% mà không nhìn gì. Cohen's kappa trừ phần đồng ý do may rủi p\_e, tính từ tần suất nhãn của từng bên:

```latex
\kappa = \frac{p_o - p_e}{1 - p_e}, \qquad p_e = \sum_{k} \frac{n_{A,k}}{n} \cdot \frac{n_{B,k}}{n}
```

Ở đây n\_{A,k} là số câu người chấm A cho nhãn k. kappa = 1 là khớp hoàn toàn, 0 là không hơn may rủi, âm là tệ hơn may rủi. Script dùng thang Landis và Koch (1977) theo [bản tóm tắt này](https://metricgate.com/docs/cohens-kappa/): dưới 0 tệ hơn ngẫu nhiên; 0,01–0,20 slight (`rat it`); 0,21–0,40 fair (`it`); 0,41–0,60 moderate (`vua`); 0,61–0,80 substantial (`kha`); 0,81–1,00 almost perfect (`gan nhu hoan toan`).

**Tính tay.** 10 câu, nhãn đạt/không. Người cho đạt 6 câu, judge cho đạt 7 câu; cả hai cùng đạt 5 câu, cùng không 2 câu.

1. p\_o = (5 + 2)/10 = 0,70.
2. p\_e = (6/10)(7/10) + (4/10)(3/10) = 0,42 + 0,12 = 0,54.
3. kappa = (0,70 − 0,54)/(1 − 0,54) = 0,16/0,46 = 0,348, mức fair.

Đồng ý 70% nghe ổn, nhưng chỉ vì cả hai đều hay nói "đạt" đã được 54% rồi.

Thang 1–5 có một điểm yếu: kappa thường coi lệch 4 với 5 nặng như lệch 1 với 5. Vì vậy script báo thêm tỉ lệ "lệch tối đa 1 điểm" và kappa sau khi gộp về hai nhãn (đạt = 4 hoặc 5). Luật regex chỉ cho đạt/không, nên luật chỉ so được ở hai nhãn. Kappa có trọng số (weighted kappa) là cách chuẩn cho thang có thứ tự; lab không dùng để code đủ ngắn để tính tay.

```python
# agreement.py — độ khớp giữa người chấm, judge và luật tự động: tỉ lệ đồng ý + Cohen's kappa (python thuần)
# python agreement.py                 # đọc cham_tay.csv (đã điền diem_tay) + judge_scores.csv
# python agreement.py --demo          # dữ liệu GIẢ + ví dụ tính tay 10 câu, để kiểm code
import argparse
import csv
import random
from collections import Counter


def kappa(a, b):
    """Cohen's kappa = (p_o - p_e) / (1 - p_e); p_e tính từ tần suất nhãn của từng người chấm."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] / n * cb[k] / n for k in set(a) | set(b))
    return (po, pe, 1.0 if pe == 1 else (po - pe) / (1 - pe))


def muc(k):  # thang Landis & Koch (1977)
    return ("te hon ngau nhien" if k < 0 else "rat it" if k <= 0.2 else "it" if k <= 0.4 else
            "vua" if k <= 0.6 else "kha" if k <= 0.8 else "gan nhu hoan toan")


def bang(a, b, labels, ten_a, ten_b):
    print(f"   {ten_a} \\ {ten_b}: " + " ".join(f"{l:>4}" for l in labels))
    for x in labels:
        print(f"   {str(x):>{len(ten_a) + len(ten_b) + 4}}: " +
              " ".join(f"{sum(1 for u, v in zip(a, b) if u == x and v == y):4d}" for y in labels))


def report(ten, a, b):
    po, pe, k = kappa(a, b)
    print(f"{ten}: n={len(a)} | dong y {po:.0%} | p_e {pe:.3f} | kappa {k:.3f} ({muc(k)})")


def run(hand, judge, auto):
    report("Judge vs nguoi, thang 1-5", hand, judge)
    print(f"   lech toi da 1 diem: {sum(abs(x - y) <= 1 for x, y in zip(hand, judge)) / len(hand):.0%}")
    bang(hand, judge, [1, 2, 3, 4, 5], "nguoi", "judge")
    dat = lambda s: [int(x >= 4) for x in s]           # đạt = điểm 4 hoặc 5
    report("Judge vs nguoi, dat/khong", dat(hand), dat(judge))
    report("Luat  vs nguoi, dat/khong", dat(hand), auto)
    bang(dat(hand), auto, [0, 1], "nguoi", "luat")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        # ví dụ tính tay: 10 câu, người Đạt 6, judge Đạt 7; cùng Đạt 5, cùng Không 2
        nguoi = [1, 1, 1, 1, 1, 1, 0, 0, 0, 0]
        judge = [1, 1, 1, 1, 1, 0, 1, 1, 0, 0]
        po, pe, k = kappa(nguoi, judge)
        print(f"Vi du tinh tay: p_o={po:.2f}, p_e={pe:.2f}, kappa={k:.4f}\n")
        rng = random.Random(15)                       # 50 câu GIẢ: judge = người + nhiễu, hay cho điểm cao
        hand = [rng.choice([1, 2, 3, 4, 5, 5, 4, 5]) for _ in range(50)]
        jd = [min(5, max(1, h + rng.choice([0, 0, 1, 1, -1, 2]))) for h in hand]
        auto = [int(h >= 4) if rng.random() < 0.85 else 1 - int(h >= 4) for h in hand]
        run(hand, jd, auto)
    else:
        H = {r["id"]: r for r in csv.DictReader(open("cham_tay.csv", encoding="utf-8")) if r["diem_tay"].strip()}
        J = {r["id"]: r for r in csv.DictReader(open("judge_scores.csv", encoding="utf-8")) if r["diem_judge"]}
        ids = sorted(set(H) & set(J))
        print(f"{len(H)} cau da cham tay, {len(J)} cau judge doc duoc diem, dung chung {len(ids)} cau\n")
        run([int(H[i]["diem_tay"]) for i in ids], [int(J[i]["diem_judge"]) for i in ids],
            [int(H[i]["auto_pass"]) for i in ids])
```

Kết quả thật của `python agreement.py --demo` trong sandbox. Dòng đầu là ví dụ tính tay ở trên; phần còn lại là 50 câu **giả** do script tự sinh (judge = điểm người cộng nhiễu, lệch về phía cao), chỉ để kiểm code và tập đọc bảng:

```text
Vi du tinh tay: p_o=0.70, p_e=0.54, kappa=0.3478

Judge vs nguoi, thang 1-5: n=50 | dong y 58% | p_e 0.285 | kappa 0.412 (vua)
   lech toi da 1 diem: 98%
   nguoi \ judge:    1    2    3    4    5
                1:    4    2    1    0    0
                2:    1    1    3    0    0
                3:    0    1    2    2    0
                4:    0    0    2    3    8
                5:    0    0    0    1   19
Judge vs nguoi, dat/khong: n=50 | dong y 92% | p_e 0.551 | kappa 0.822 (gan nhu hoan toan)
Luat  vs nguoi, dat/khong: n=50 | dong y 76% | p_e 0.551 | kappa 0.465 (vua)
   nguoi \ luat:    0    1
               0:   11    6
               1:    6   27
```

Cách đọc bảng 5 × 5: hàng là điểm người, cột là điểm judge. Số nằm trên đường chéo là đồng ý; số nằm bên phải đường chéo là judge chấm cao hơn người. Ở dữ liệu giả, 8 câu người cho 4 bị judge cho 5: đúng kiểu lệch đã cài vào. Cùng một judge, kappa trên thang 1–5 là 0,41 mà trên đạt/không là 0,82, vì phần lớn lệch chỉ là 4 với 5. Báo cáo cả hai.

Với dữ liệu thật:

```bash
python agreement.py
```

Sau đó lọc 5 câu judge và người lệch nhau từ 2 điểm trở lên, đọc lại từng câu và ghi vào README ai đúng, vì sao.

Tự kiểm tra:

- `python agreement.py --demo` in đúng `kappa=0.3478` ở dòng đầu.
- Tính tay p\_e của dòng "Luat vs nguoi" từ bảng 2 × 2 ở trên: người có 17 không, 33 đạt; luật có 17 không, 33 đạt; p\_e = (17/50)² + (33/50)² = 0,1156 + 0,4356 = 0,551.

### Bước 7 — Đổi thứ tự để phát hiện position bias

Mục tiêu: biết judge của bạn có hay chọn câu đứng trước (hoặc sau) bất kể nội dung không.

Với mỗi câu, judge so câu trả lời của RAG (x) và của bản không tài liệu (y) hai lần: lần 1 x ở vị trí A, lần 2 x ở vị trí B. Judge không thiên vị thì chọn cùng một câu trả lời cả hai lần (nhất quán), và chọn vị trí A khoảng một nửa số lần. Theo đề xuất của bài MT-Bench, câu không nhất quán tính là hòa. Vì công ty là hư cấu, bản không tài liệu gần như luôn sai ở câu tra cứu, nên một judge tốt phải chọn x ở phần lớn câu.

```bash
python judge.py pair preds/rag.jsonl preds/closed.jsonl
```

Kết quả thật trong sandbox với server giả. Server giả được viết để luôn trả lời "A", tức một judge thiên vị vị trí 100%; script phải bắt được điều đó:

```text
nhat quan khi doi thu tu: 0/50 = 0%
ty le chon vi tri A: 100/100 = 100% (khong thien vi ~ 50%)
trong cac cau nhat quan: x thang 0, y thang 0; con lai tinh hoa
-> judge_pairs.csv
```

Tự kiểm tra:

- Nếu chỉ chạy lần 1 (x luôn ở A), judge thiên vị A sẽ cho "RAG thắng 50/50". Giải thích vì sao con số đó vô nghĩa.
- Với model thật, ghi tỉ lệ nhất quán và tỉ lệ chọn A vào README.

### Bước 8 — README

```markdown
# Tuần 16 — Lab 15: Bộ đánh giá riêng

## Bộ câu
- 50 câu: 30 tra cứu, 10 tính toán, 10 không có trong tài liệu | nguồn: kho mẫu / tài liệu riêng ___
- Luật lỏng đã phát hiện: ___ | đã sửa: ___
- Hạn chế: thí sinh và judge là cùng một model (___), xem Bài giảng 2 mục 7

## Điểm hệ RAG (model ___)
| Cách chấm | Tra cứu | Tính toán | Không có | Tổng |
| --- | --- | --- | --- | --- |
| Luật (đạt/50) | ___ | ___ | ___ | ___ |
| Judge (điểm TB 1–5) | ___ | ___ | ___ | ___ |
| Người (điểm TB 1–5) | ___ | ___ | ___ | ___ |

## Độ khớp với người (n = ___ câu)
| Cặp | Đồng ý | kappa | Mức |
| --- | --- | --- | --- |
| Judge, thang 1–5 | ___ | ___ | ___ |
| Judge, đạt/không | ___ | ___ | ___ |
| Luật, đạt/không | ___ | ___ | ___ |

## Position bias
- Nhất quán khi đổi thứ tự: ___/50 | chọn vị trí A: ___/100 | RAG thắng ___, không tài liệu thắng ___, hòa ___

## 5 câu judge và người lệch nhiều nhất
| id | Người | Judge | Ai đúng, vì sao |
| --- | --- | --- | --- |
| ___ | ___ | ___ | ___ |

## Kết luận
Dùng judge 1,5B này để thay người chấm được không, cho loại câu nào? ___
```

### Nếu bị kẹt (Lab 15)

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| `AssertionError: thieu hoac thua cau` | `preds/*.jsonl` sinh từ bản `eval_set.jsonl` cũ | Chạy lại `answer_all.py` sau mọi lần sửa bộ câu |
| Nhiều câu "khong doc duoc diem" | Model viết "Điểm: 4/5" (chữ thường), "ĐIỂM = 4" hoặc quên dòng điểm | Đọc `judge_raw`; nới regex trong `parse_score` hoặc nhắc lại định dạng ở cuối prompt; ghi lại thay đổi |
| Judge cho gần như mọi câu 4 hoặc 5 | Model nhỏ dễ dãi, không so kỹ với đáp án | Đó là kết quả cần báo cáo; thử thêm: yêu cầu judge chép con số trong câu trả lời và trong đáp án trước khi chấm |
| kappa âm hoặc gần 0 dù đồng ý cao | Một nhãn chiếm gần hết (p\_e gần 1) | Xem bảng chéo; báo cáo cả p\_o, p\_e, kappa |
| `agreement.py` báo `ZeroDivisionError` hoặc "dung chung 0 cau" | Chưa điền `diem_tay`, hoặc bảng tính lưu sai mã hóa | Mở `cham_tay.csv` bằng trình soạn thảo, kiểm cột cuối có số |
| `parse_ab` trả `None` nhiều | Model trả lời cả câu mà không có chữ A hoặc B đứng riêng, ví dụ "Cả hai đều đúng" | Giữ dòng "Chỉ trả lời một chữ cái"; câu None được tính hòa |
| Luật cho đạt câu trả lời sai | Regex khớp cả số trong `[n]` hoặc số khác trong câu | Bỏ `[n]` trước khi so (Bước 3); viết regex chặt hơn, kèm đơn vị |

### Tiêu chí đạt (Lab 15)

| Tiêu chí | Cách kiểm |
| --- | --- |
| `eval_set.jsonl` 50 câu, mỗi câu có đáp án, rubric 1–5 riêng, luật tự động | đáp án tham chiếu qua luật của chính nó (Bước 1) |
| Có đủ ba cách chấm trên cùng một `preds/rag.jsonl` | `cham_tay.csv`, `judge_scores.csv` |
| Chấm tay ít nhất 30 câu, trước khi xem judge | README ghi số câu và thứ tự làm |
| Kappa tự viết, khớp ví dụ tính tay 0,348 | `python agreement.py --demo` |
| Báo cáo đồng ý và kappa cho judge và cho luật | README |
| Thí nghiệm đổi thứ tự có số nhất quán và tỉ lệ chọn A | `judge_pairs.csv`, README |
| Phân tích ít nhất 5 câu lệch nhiều | README |

### Kết quả kỳ vọng (Lab 15)

Các số dưới đây là ước lượng, trừ chỗ ghi "đã chạy".

| Số | Kỳ vọng | Nguồn |
| --- | --- | --- |
| Kappa ví dụ tính tay | 0,348 (đã chạy) | `agreement.py --demo` |
| Luật: câu `khong_co` đạt | ước lượng: thấp hơn câu tra cứu, vì model nhỏ hay bịa; số của bạn: \_\_\_/10 | — |
| Luật: câu `tinh_toan` đạt | ước lượng: thấp nhất trong ba loại; số của bạn: \_\_\_/10 | — |
| Judge 1,5B vs người, kappa đạt/không | ước lượng: thấp hơn nhiều so với mức "trên 80% đồng ý" bài MT-Bench báo cho GPT-4; số của bạn: \_\_\_ | Zheng và cộng sự, 2023 |
| Judge cho điểm cao hơn người | ước lượng: có, nhiều số nằm bên phải đường chéo; điểm TB judge − người của bạn: \_\_\_ | — |
| Luật vs người, kappa | \_\_\_ | — |
| Nhất quán khi đổi thứ tự | ước lượng: dưới 100%; tỉ lệ chọn A có thể lệch xa 50%; số của bạn: \_\_\_/50, \_\_\_% | Bài MT-Bench: các judge "exhibit strong position bias" |

## Bài tập có lời giải

Mười bốn bài, xếp từ dễ đến khó: Bài 1–4 Dễ, Bài 5–9 Vừa, Bài 10–14 Khó. Làm trên giấy trước (được dùng máy tính bỏ túi), xem gợi ý sau, xem lời giải cuối cùng. Mọi con số đã được tính lại bằng Python 3.13 và NumPy 2.5.3 trên CPU, không có model thật. Số lấy từ bài báo (Lost in the Middle, MT-Bench) và từ kho mẫu Hạt Mít là số thật; bài nào dùng số giả lập (lưới needle, bảng judge) đều ghi rõ trong đề. Số thật của bạn là số máy bạn in ra ở Lab 13 và Lab 15.

### Bài 1 (Dễ) — Cosine tính tay và vì sao phải chuẩn hóa

Vector 3 chiều, nghĩa lần lượt là "nghỉ/phép", "ăn uống", "thời gian/số ngày" (như Bài giảng 1, mục 4). Câu hỏi q = (1, 0, 2). Bốn đoạn: d1 = (2, 0, 2), d2 = (0, 3, 1), d3 = (4, 0, 0), d4 = 3 × d1 = (6, 0, 6). (a) Tính tích vô hướng, độ dài và cosine của q với từng đoạn. (b) Xếp hạng theo cosine và theo tích vô hướng thô. Hai cách khác nhau ở đâu? (c) Chuẩn hóa q và d1 về độ dài 1, kiểm lại |q − d1|² = 2 − 2cos. (d) Vì sao `vindex.py` của Lab 13 chỉ cần tính `X @ q`?

Gợi ý. cos(a, b) = a·b / (|a| × |b|). Nhân một vector với số dương không đổi hướng của nó.

Lời giải.

(a) |q| = √5 ≈ 2,236.

- d1: q·d1 = 2 + 0 + 4 = 6; |d1| = √8 ≈ 2,828; cos = 6 / 6,325 ≈ 0,949.
- d2: q·d2 = 0 + 0 + 2 = 2; |d2| = √10 ≈ 3,162; cos = 2 / 7,071 ≈ 0,283.
- d3: q·d3 = 4; |d3| = 4; cos = 4 / 8,944 ≈ 0,447.
- d4: q·d4 = 18; |d4| = √72 ≈ 8,485; cos = 18 / 18,974 ≈ 0,949, bằng đúng d1.

(b) Theo cosine: d1 = d4 > d3 > d2. Theo tích vô hướng: d4 (18) > d1 (6) > d3 (4) > d2 (2). Tích thô thưởng d4 chỉ vì vector dài hơn; cosine chỉ nhìn hướng.

(c) 2 − 2 × 0,949 = 0,103, khớp |q − d1|² sau chuẩn hóa.

(d) `embed.py` gọi `encode` với `normalize_embeddings=True`, nên mọi vector đã có độ dài 1 và tích vô hướng chính là cosine. Xếp theo cosine lớn nhất cũng là xếp theo khoảng cách Euclid nhỏ nhất. Đừng đặt ngưỡng kiểu "cosine > 0,5 là liên quan": FAQ của e5 nói cosine của nó thường nằm trong 0,7–1,0, chỉ thứ hạng mới có nghĩa.

```python
# b1_cosine.py — cosine tính tay, 3 chiều: "nghỉ/phép", "ăn uống", "thời gian/số ngày"
import numpy as np
q = np.array([1., 0., 2.])                                    # "nghỉ phép được mấy ngày?"
D = {"d1": np.array([2., 0., 2.]), "d2": np.array([0., 3., 1.]),
     "d3": np.array([4., 0., 0.]), "d4 = 3 x d1": np.array([6., 0., 6.])}
cos = lambda a, b: a @ b / (np.linalg.norm(a) * np.linalg.norm(b))
for k, d in D.items():
    print(f"{k:12s} dot = {q @ d:5.1f}  |d| = {np.linalg.norm(d):.3f}  cos = {cos(q, d):.3f}")
qn, d1n = q / np.linalg.norm(q), D["d1"] / np.linalg.norm(D["d1"])
print(f"|q| = {np.linalg.norm(q):.3f}; sau chuẩn hóa |q-d1|^2 = {np.sum((qn - d1n) ** 2):.3f}, 2 - 2cos = {2 - 2 * cos(q, D['d1']):.3f}")
```

Kết quả (đã chạy):

```text
d1           dot =   6.0  |d| = 2.828  cos = 0.949
d2           dot =   2.0  |d| = 3.162  cos = 0.283
d3           dot =   4.0  |d| = 4.000  cos = 0.447
d4 = 3 x d1  dot =  18.0  |d| = 8.485  cos = 0.949
|q| = 2.236; sau chuẩn hóa |q-d1|^2 = 0.103, 2 - 2cos = 0.103
```

### Bài 2 (Dễ) — Chunk có chồng lấn: bao nhiêu chunk, phình bao nhiêu

Một văn bản dài L = 500 ký tự, cắt cứng mỗi S = 120 ký tự. (a) Không chồng lấn thì có mấy chunk? (b) Chồng o = 30: bước nhảy bao nhiêu, chunk bắt đầu ở đâu, có mấy chunk, tổng bao nhiêu ký tự phải lưu và embed? (c) Làm lại với o = 60 và o = 100. Vì sao hệ số phình thật nhỏ hơn S/(S − o)? (d) `chunk.py` của Lab 13 chồng lấn theo câu chứ không theo ký tự. Lợi gì?

Gợi ý. n = ⌈(L − o)/(S − o)⌉ (Bài giảng 1, mục 3). Chunk cuối thường ngắn hơn S.

Lời giải.

(a) ⌈500/120⌉ = 5 chunk, tổng 500 ký tự.

(b) Bước nhảy 120 − 30 = 90. Chunk bắt đầu ở 0, 90, 180, 270, 360, 450: 6 chunk, khớp ⌈470/90⌉ = ⌈5,22⌉ = 6. Năm chunk đầy 120 ký tự, chunk cuối 500 − 450 = 50 ký tự. Tổng 650, phình 1,30 lần.

(c) o = 60: ⌈440/60⌉ = 8 chunk, tổng 920 ký tự, phình 1,84. o = 100: ⌈400/20⌉ = 20 chunk, tổng 2.400 ký tự, phình 4,80. Công thức S/(S − o) cho 1,33; 2,00; 6,00. Số thật nhỏ hơn vì chunk cuối ngắn và vì đoạn đầu văn bản không bị lặp. Chồng lấn lớn làm kho phình nhanh, và các chunk gần trùng nhau dễ cùng chiếm top-k.

(d) Cắt theo ký tự có thể cắt "14 ngày" thành "1" và "4 ngày" (Bài giảng 1, mục 3, cách A). Gom theo câu thì một câu không bao giờ bị cắt đôi, còn lặp một câu cuối giữ được ý vắt qua ranh giới. Trên kho mẫu, mặc định 40 từ, chồng 1 câu cho 36 chunk; 80 từ, không chồng cho 13 chunk.

```python
# b2_chunk.py — số chunk và hệ số phình khi cắt theo ký tự có chồng lấn (hàm by_chars của s3_chunk.py)
import math
def by_chars(t, size, overlap=0):
    step = size - overlap
    return [t[i:i + size] for i in range(0, max(len(t) - overlap, 1), step)]
t = "x" * 500
for S, o in [(120, 0), (120, 30), (120, 60), (120, 100)]:
    ch = by_chars(t, S, o)
    print(f"S={S}, o={o:3d}: công thức ceil((L-o)/(S-o)) = {math.ceil((len(t) - o) / (S - o))}, "
          f"đếm = {len(ch)}, bắt đầu ở {[i * (S - o) for i in range(len(ch))][:6]}{'...' if len(ch) > 6 else ''}, "
          f"tổng {sum(map(len, ch))} ký tự, phình {sum(map(len, ch)) / len(t):.2f} (xấp xỉ S/(S-o) = {S / (S - o):.2f})")
```

Kết quả (đã chạy):

```text
S=120, o=  0: công thức ceil((L-o)/(S-o)) = 5, đếm = 5, bắt đầu ở [0, 120, 240, 360, 480], tổng 500 ký tự, phình 1.00 (xấp xỉ S/(S-o) = 1.00)
S=120, o= 30: công thức ceil((L-o)/(S-o)) = 6, đếm = 6, bắt đầu ở [0, 90, 180, 270, 360, 450], tổng 650 ký tự, phình 1.30 (xấp xỉ S/(S-o) = 1.33)
S=120, o= 60: công thức ceil((L-o)/(S-o)) = 8, đếm = 8, bắt đầu ở [0, 60, 120, 180, 240, 300]..., tổng 920 ký tự, phình 1.84 (xấp xỉ S/(S-o) = 2.00)
S=120, o=100: công thức ceil((L-o)/(S-o)) = 20, đếm = 20, bắt đầu ở [0, 20, 40, 60, 80, 100]..., tổng 2400 ký tự, phình 4.80 (xấp xỉ S/(S-o) = 6.00)
```

### Bài 3 (Dễ) — Gộp hai danh sách bằng RRF

BM25 xếp P, Q, R, S, T. Vector xếp R, S, U, P, Q. (a) Tính RRF với k = 60 cho cả sáu chunk và xếp lại. (b) Làm lại với k = 1. Thứ tự có đổi không? Khoảng cách đổi thế nào? (c) `retrieve.py` của Lab 13 lấy 20 chunk đầu của mỗi cách rồi gộp. Một chunk đứng hạng 1 ở một danh sách, vắng ở danh sách kia, có thể thắng một chunk đứng hạng 20 ở cả hai không?

Gợi ý. RRF(d) = Σ 1/(k + r(d)); vắng mặt ở danh sách nào thì không nhận điểm từ danh sách đó (Bài giảng 1, mục 7).

Lời giải.

(a) Với k = 60:

- R: hạng 3 và 1 → 1/63 + 1/61 = 0,015873 + 0,016393 = 0,032266.
- P: hạng 1 và 4 → 1/61 + 1/64 = 0,016393 + 0,015625 = 0,032018.
- S: hạng 4 và 2 → 1/64 + 1/62 = 0,015625 + 0,016129 = 0,031754.
- Q: hạng 2 và 5 → 1/62 + 1/65 = 0,016129 + 0,015385 = 0,031514.
- U: chỉ hạng 3 của vector → 1/63 = 0,015873.
- T: chỉ hạng 5 của BM25 → 1/65 = 0,015385.

Thứ tự: R > P > S > Q > U > T. Bốn chunk có mặt ở cả hai danh sách đứng trên hai chunk chỉ có ở một.

(b) Với k = 1: R = 1/4 + 1/2 = 0,75; P = 1/2 + 1/5 = 0,70; S = 1/5 + 1/3 = 0,533; Q = 1/3 + 1/6 = 0,50; U = 0,25; T = 0,167. Thứ tự giữ nguyên, nhưng khoảng cách giãn ra. Với k = 60, R chỉ hơn P 0,8% và U bằng 0,49 lần R. Với k = 1, R hơn P 7% và U chỉ bằng một phần ba R. k nhỏ làm hạng đầu nặng hơn hẳn; k = 60 làm "có mặt ở nhiều danh sách" quan trọng hơn "đứng đầu một danh sách".

(c) Không. Hạng 1 ở một danh sách được nhiều nhất 1/61 = 0,0164. Hạng 20 ở cả hai được 2/80 = 0,025. Với depth 20, mọi chunk có mặt ở cả hai danh sách đều thắng mọi chunk chỉ có ở một. Code in thêm: ngay cả hạng 60 ở cả hai (0,0167) vẫn hơn 1/61.

```python
# b3_rrf.py — RRF tính tay (hàm rrf của hybrid.py, Lab 13)
from collections import defaultdict
def rrf(rankings, k=60, top=10):
    score = defaultdict(float)
    for ranking in rankings:
        for rank, doc in enumerate(ranking, 1):
            score[doc] += 1.0 / (k + rank)
    return sorted(score.items(), key=lambda x: -x[1])[:top]
bm25 = ["P", "Q", "R", "S", "T"]
vec  = ["R", "S", "U", "P", "Q"]
for k in (60, 1):
    print(f"k={k:2d}:", [(d, round(s, 5)) for d, s in rrf([bm25, vec], k)])
print(f"hạng 1 một danh sách: {1/61:.5f} | hạng 5 cả hai: {2/65:.5f} | hạng 10 cả hai: {2/70:.5f} | hạng 60 cả hai: {2/120:.5f}")
```

Kết quả (đã chạy):

```text
k=60: [('R', 0.03227), ('P', 0.03202), ('S', 0.03175), ('Q', 0.03151), ('U', 0.01587), ('T', 0.01538)]
k= 1: [('R', 0.75), ('P', 0.7), ('S', 0.53333), ('Q', 0.5), ('U', 0.25), ('T', 0.16667)]
hạng 1 một danh sách: 0.01639 | hạng 5 cả hai: 0.03077 | hạng 10 cả hai: 0.02857 | hạng 60 cả hai: 0.01667
```

### Bài 4 (Dễ) — recall@k và MRR, hai định nghĩa

Năm câu hỏi, mỗi câu có top 5 trả về và tập chunk đúng:

| Câu | Top 5 trả về | Chunk đúng |
| --- | --- | --- |
| 1 | c4, c2, c9, c1, c7 | {c2} |
| 2 | c5, c3, c8, c6, c0 | {c5, c6} |
| 3 | c1, c7, c3, c2, c4 | {c8} |
| 4 | c9, c0, c6, c5, c2 | {c6} |
| 5 | c3, c8, c4, c7, c1 | {c3, c1} |

(a) Tìm hạng của chunk đúng đầu tiên mỗi câu. (b) Tính recall@1, @3, @5 theo cách của Lab 13: tỉ lệ câu có ít nhất một chunk đúng trong top k. (c) Tính lại theo công thức Bài giảng 1: trung bình của |top k ∩ Rel| / |Rel|. (d) Tính MRR. (e) Hai định nghĩa khác nhau khi nào? Lab 13 chọn cách nào, vì sao hợp lý?

Gợi ý. Câu 3 không có chunk đúng trong top 5, đóng góp 0 vào MRR.

Lời giải.

(a) Hạng: 2, 1, không có, 3, 1.

(b) Lab 13: recall@1 = 2/5 = 0,4 (câu 2, 5); recall@3 = 4/5 = 0,8; recall@5 = 0,8.

(c) Bài giảng 1: recall@1 = (0 + 1/2 + 0 + 0 + 1/2)/5 = 0,2. recall@3 = (1 + 1/2 + 0 + 1 + 1/2)/5 = 0,6, vì câu 2 sót c6 (hạng 4) và câu 5 sót c1 (hạng 5). recall@5 = (1 + 1 + 0 + 1 + 1)/5 = 0,8.

(d) MRR = (1/2 + 1 + 0 + 1/3 + 1)/5 = 2,833/5 = 0,567.

(e) Hai cách chỉ khác khi một câu có nhiều chunk đúng (câu 2 và 5). Lab 13 coi mọi chunk chứa nguyên văn `evidence` là đúng. Do chồng lấn, cùng một câu bằng chứng thường nằm ở hai chunk kề nhau, và chỉ cần một trong hai vào prompt là model có đủ thông tin. Vì vậy "có ít nhất một" là thước đo hợp lý cho RAG. Cách của Bài giảng 1 hợp hơn khi câu trả lời cần ghép nhiều đoạn khác nhau.

```python
# b4_recall_mrr.py — recall@k và MRR theo hai định nghĩa: Lab 13 (có chunk đúng trong top k) và Bài giảng 1 (tỉ lệ chunk đúng)
runs = [(["c4", "c2", "c9", "c1", "c7"], {"c2"}),
        (["c5", "c3", "c8", "c6", "c0"], {"c5", "c6"}),
        (["c1", "c7", "c3", "c2", "c4"], {"c8"}),
        (["c9", "c0", "c6", "c5", "c2"], {"c6"}),
        (["c3", "c8", "c4", "c7", "c1"], {"c3", "c1"})]
def first_hit(ranked, rel):
    return next((r for r, d in enumerate(ranked, 1) if d in rel), None)
hits = [first_hit(rk, rel) for rk, rel in runs]
print("hạng chunk đúng đầu tiên:", hits)
for k in (1, 3, 5):
    lab = sum(h is not None and h <= k for h in hits) / len(runs)
    bg1 = sum(len(set(rk[:k]) & rel) / len(rel) for rk, rel in runs) / len(runs)
    print(f"recall@{k}: Lab 13 = {lab:.3f} | Bài giảng 1 = {bg1:.3f}")
print(f"MRR = {sum(1 / h for h in hits if h) / len(runs):.3f}")
```

Kết quả (đã chạy):

```text
hạng chunk đúng đầu tiên: [2, 1, None, 3, 1]
recall@1: Lab 13 = 0.400 | Bài giảng 1 = 0.200
recall@3: Lab 13 = 0.800 | Bài giảng 1 = 0.600
recall@5: Lab 13 = 0.800 | Bài giảng 1 = 0.800
MRR = 0.567
```

### Bài 5 (Vừa) — Tính tay một điểm BM25 trên kho Hạt Mít

Dùng kho mẫu của Lab 13 với `chunk.py` mặc định: N = 36 chunk, độ dài trung bình L\_tb = 36,36 token, k1 = 1,5, b = 0,75, công thức của `bm25.py` (có hệ số k1 + 1 ở tử). Chữ "phòng" có trong 13 chunk, chữ "chôm" có trong 1 chunk. Chunk `d09_phong_hop#2` dài L = 33 token, chứa "phòng" 4 lần và "chôm" 2 lần. Chunk `d09_phong_hop#0` dài 29 token, chứa "phòng" 4 lần, không có "chôm". Truy vấn là "phòng chôm chôm". (a) Tính IDF của hai chữ. (b) Với chunk `#2`, tính phần tần số f(k1 + 1)/(f + k1·B) khi f = 1, 2, 4. (c) Tính điểm của `#2` và của `#0`. (d) Từ (b), giải thích "bão hòa" bằng số. (e) `bm25.py` lặp qua từng token của câu hỏi, kể cả token trùng. Việc gõ "chôm" hai lần ảnh hưởng thế nào?

Gợi ý. IDF = ln(1 + (N − n + 0,5)/(n + 0,5)); B = 1 − b + b·L/L\_tb (Lab 13, Bước 3). Phần "chôm" của chunk `#2` đã được tính sẵn trong lab (9,439).

Lời giải.

(a) IDF(phòng) = ln(1 + 23,5/13,5) = ln 2,741 = 1,0082. IDF(chôm) = ln(1 + 35,5/1,5) = ln 24,667 = 3,2055. Chữ hiếm nặng gấp hơn 3 lần chữ phổ biến.

(b) B = 0,25 + 0,75 × 33/36,36 = 0,9307, nên k1·B = 1,3961. f = 1: 2,5/2,3961 = 1,0434. f = 2: 5/3,3961 = 1,4723. f = 4: 10/5,3961 = 1,8532.

(c) Chunk `#2`: "phòng" góp 1,0082 × 1,8532 = 1,8684; "chôm" xuất hiện hai lần trong câu hỏi nên góp 2 × 3,2055 × 1,4723 = 9,4388. Tổng 11,307. Chunk `#0`: B = 0,25 + 0,75 × 29/36,36 = 0,8482, k1·B = 1,2723; f = 4 cho 10/5,2723 = 1,8967; điểm = 1,0082 × 1,8967 = 1,912. Chunk `#0` ngắn hơn nên phần "phòng" nhỉnh hơn, nhưng thiếu "chôm" nên thua xa.

(d) f tăng từ 1 lên 4 (gấp 4) nhưng phần tần số chỉ tăng từ 1,0434 lên 1,8532 (gấp 1,78). Trần của nó là k1 + 1 = 2,5 dù f lớn đến đâu.

(e) Gõ trùng một từ là nhân đôi đóng góp của từ đó. Ở đây điều này vô hại vì "Chôm Chôm" là tên phòng. Với câu hỏi thật, một từ lặp vô tình ("phòng họp phòng nào") cũng được nhân đôi. Muốn tránh, đếm từ câu hỏi bằng `set`; ghi lại lựa chọn đó trong README vì nó đổi dòng BM25.

```python
# b5_bm25.py — tính lại tay một điểm BM25 trên kho mẫu Hạt Mít (chạy trong ai-roadmap/week16, cần bm25.py)
import math
from bm25 import BM25, load_chunks, tokenize
c = load_chunks()
bm = BM25([x["text"] for x in c])                       # k1 = 1.5, b = 0.75 như Lab 13
ids = [x["id"] for x in c]
print(f"N = {len(c)}, avgdl = {bm.avgdl:.2f}")
for t in ["phòng", "chôm"]:
    print(f"idf({t}) = {bm.idf[t]:.4f}, có trong {sum(t in tf for tf in bm.tf)} chunk")
for cid in ["d09_phong_hop#0", "d09_phong_hop#2"]:
    i = ids.index(cid)
    tf, L = bm.tf[i], bm.len[i]
    B = 1 - bm.b + bm.b * L / bm.avgdl
    part = lambda f: f * (bm.k1 + 1) / (f + bm.k1 * B)
    print(f"{cid}: L = {L}, f(phòng) = {tf['phòng']}, f(chôm) = {tf['chôm']}, "
          f"phần tần số f=1: {part(1):.4f}, f=2: {part(2):.4f}, f=4: {part(4):.4f}")
    print(f"   điểm 'phòng chôm chôm' = {bm.score('phòng chôm chôm', i):.4f}")
print("top-3:", [(ids[i], round(s, 3)) for i, s in bm.search("phòng chôm chôm", 3)])
```

Kết quả (đã chạy, kho mẫu, `chunk.py` mặc định):

```text
N = 36, avgdl = 36.36
idf(phòng) = 1.0082, có trong 13 chunk
idf(chôm) = 3.2055, có trong 1 chunk
d09_phong_hop#0: L = 29, f(phòng) = 4, f(chôm) = 0, phần tần số f=1: 1.1002, f=2: 1.5280, f=4: 1.8967
   điểm 'phòng chôm chôm' = 1.9123
d09_phong_hop#2: L = 33, f(phòng) = 4, f(chôm) = 2, phần tần số f=1: 1.0434, f=2: 1.4723, f=4: 1.8532
   điểm 'phòng chôm chôm' = 11.3074
top-3: [('d09_phong_hop#2', 11.307), ('d09_phong_hop#1', 1.97), ('d09_phong_hop#0', 1.912)]
```

### Bài 6 (Vừa) — Lost in the middle: đọc độ trũng chữ U

Số của GPT-3.5-Turbo trong bài Lost in the Middle (Liu và cộng sự, 2023), NaturalQuestions-Open, closed-book 56,1%. 10 tài liệu: đoạn đúng đứng đầu 76,8%, đứng giữa (chỉ số 4, đếm từ 0) 61,2%. 20 tài liệu: 75,8% và 53,8% (chỉ số 9, tức vị trí thứ 10). 30 tài liệu (bản 16K): 73,4% và 50,9% (chỉ số 14). (a) Tính Δ vị trí và Δ so với closed-book cho mỗi hàng. (b) Từ bao nhiêu tài liệu thì "đưa đoạn đúng vào giữa" tệ hơn không đưa gì? (c) Retriever trả 6 đoạn D1..D6 theo điểm giảm dần. Xếp lại bằng `xep_hai_dau`. Làm lại với 4 đoạn, như `rag.py --k 4`. (d) Từ ba dòng số này, nên chọn k lớn hay nhỏ cho Lab 13? Điều gì chưa chắc đúng với Qwen2.5-1.5B?

Gợi ý. Δ vị trí = acc(đầu) − acc(giữa); Δ closed-book = acc(giữa) − 56,1 (Bài giảng 2, mục 2).

Lời giải.

(a) 10 tài liệu: Δ vị trí 15,6 điểm, giữa hơn closed-book 5,1 điểm. 20 tài liệu: 22,0 điểm, giữa thua closed-book 2,3. 30 tài liệu: 22,5 điểm, thua 5,2.

(b) Từ 20 tài liệu. Đáy chữ U sâu dần khi thêm tài liệu, còn đỉnh "đứng đầu" gần như giữ nguyên (76,8 → 73,4).

(c) 6 đoạn: D1, D3, D5, D6, D4, D2. Hai đoạn điểm cao nhất nằm ở hai đầu, D5 và D6 nằm giữa. 4 đoạn: D1, D3, D4, D2.

(d) Số này nghiêng về k nhỏ, đã rerank kỹ, vì mỗi đoạn nhiễu thêm vào đẩy đoạn đúng xa khỏi hai đầu. Nhưng k nhỏ làm tụt recall@k (Bài 4), nên phải đo cả hai. Đây là số của model năm 2023, không phải của Qwen2.5-1.5B. Bài báo cũng không đề xuất `xep_hai_dau`: đó là mẹo suy ra từ chữ U, phải đo trên dữ liệu của bạn trước khi tin.

```python
# b6_lost_middle.py — độ trũng chữ U từ số GPT-3.5-Turbo (Liu và cộng sự, 2023), và xếp hai đầu
closed_book = 56.1
rows = {10: (76.8, 61.2), 20: (75.8, 53.8), 30: (73.4, 50.9)}     # (đầu, giữa) — hàng 30 là bản 16K
for k, (dau, giua) in rows.items():
    print(f"{k} tài liệu: Δ vị trí = {dau - giua:4.1f} điểm | giữa - closed-book = {giua - closed_book:+.1f} "
          f"| đặt đầu hơn closed-book {dau - closed_book:+.1f}")
def xep_hai_dau(docs):
    dau, cuoi = [], []
    for j, d in enumerate(docs):
        (dau if j % 2 == 0 else cuoi).append(d)
    return dau + cuoi[::-1]
print("6 đoạn :", xep_hai_dau([f"D{i}" for i in range(1, 7)]))
print("4 đoạn :", xep_hai_dau([f"D{i}" for i in range(1, 5)]))
```

Kết quả (đã chạy):

```text
10 tài liệu: Δ vị trí = 15.6 điểm | giữa - closed-book = +5.1 | đặt đầu hơn closed-book +20.7
20 tài liệu: Δ vị trí = 22.0 điểm | giữa - closed-book = -2.3 | đặt đầu hơn closed-book +19.7
30 tài liệu: Δ vị trí = 22.5 điểm | giữa - closed-book = -5.2 | đặt đầu hơn closed-book +17.3
6 đoạn : ['D1', 'D3', 'D5', 'D6', 'D4', 'D2']
4 đoạn : ['D1', 'D3', 'D4', 'D2']
```

### Bài 7 (Vừa) — pass@k không chệch và cách ngây thơ

Một bài code, sinh n = 10 mẫu, c = 3 mẫu qua hết unit test. (a) Tính pass@1, pass@2, pass@5 bằng ước lượng không chệch và bằng cách ngây thơ 1 − (1 − c/n)^k. (b) Vì sao hai cách trùng nhau ở k = 1? (c) Một bạn sinh n = 5 mẫu, c = 1, rồi báo pass@5. Con số đó bằng bao nhiêu và nói được gì? (d) Bộ 3 bài có c = 0, 3, 10 (n = 10). Tính pass@1 và pass@5 của cả bộ.

Gợi ý. pass@k = 1 − C(n − c, k)/C(n, k), cần n ≥ k (Bài giảng 2, mục 5). Cách ngây thơ coi như bốc có hoàn lại.

Lời giải.

(a) k = 1: 1 − 7/10 = 0,300. k = 2: 1 − C(7, 2)/C(10, 2) = 1 − 21/45 = 0,533. k = 5: 1 − C(7, 5)/C(10, 5) = 1 − 21/252 = 0,917. Ngây thơ: 0,300; 1 − 0,7² = 0,510; 1 − 0,7⁵ = 0,832. Cách ngây thơ hụt 2,3 điểm ở k = 2 và 8,5 điểm ở k = 5.

(b) Bốc một mẫu thì có hoàn lại hay không như nhau, nên pass@1 = c/n ở cả hai cách.

(c) n − c = 4 < k = 5, nên pass@5 = 1. Mọi cách bốc 5 trong 5 mẫu đều chứa mẫu đúng duy nhất. Con số chỉ nói "trong 5 lần thử có một lần đúng", không ước lượng được xác suất. Bài báo dùng n = 200 cho k ≤ 100 để ước lượng có ý nghĩa.

(d) pass@1 = (0 + 0,3 + 1)/3 = 0,433. pass@5 = (0 + 0,917 + 1)/3 = 0,639. Bài c = 0 luôn bằng 0 dù k lớn đến đâu.

```python
# b7_pass_at_k.py — pass@k không chệch (Chen và cộng sự, 2021) so với cách ngây thơ
import numpy as np
from math import comb
def pass_at_k(n, c, k):
    if n - c < k:
        return 1.0
    return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))
ngay_tho = lambda n, c, k: 1 - (1 - c / n) ** k
for k in (1, 2, 5):
    print(f"n=10, c=3, k={k}: C(7,{k})/C(10,{k}) = {comb(7, k)}/{comb(10, k)} -> pass@k = {pass_at_k(10, 3, k):.4f} "
          f"| ngây thơ {ngay_tho(10, 3, k):.4f}")
print(f"n=5, c=1, k=5: {pass_at_k(5, 1, 5):.4f} (n - c = 4 < k)")
c_bai = [0, 3, 10]
for k in (1, 5):
    v = [pass_at_k(10, c, k) for c in c_bai]
    print(f"bộ 3 bài c={c_bai}, pass@{k} = {np.round(v, 4)} -> trung bình {np.mean(v):.4f}")
```

Kết quả (đã chạy):

```text
n=10, c=3, k=1: C(7,1)/C(10,1) = 7/10 -> pass@k = 0.3000 | ngây thơ 0.3000
n=10, c=3, k=2: C(7,2)/C(10,2) = 21/45 -> pass@k = 0.5333 | ngây thơ 0.5100
n=10, c=3, k=5: C(7,5)/C(10,5) = 21/252 -> pass@k = 0.9167 | ngây thơ 0.8319
n=5, c=1, k=5: 1.0000 (n - c = 4 < k)
bộ 3 bài c=[0, 3, 10], pass@1 = [0.  0.3 1. ] -> trung bình 0.4333
bộ 3 bài c=[0, 3, 10], pass@5 = [0.     0.9167 1.    ] -> trung bình 0.6389
```

### Bài 8 (Vừa) — 13-gram contamination: đổi một từ thì còn bẩn không

Một câu đề dài 20 từ (các từ khác nhau) nằm nguyên văn trong dữ liệu train. Quy tắc GPT-3: ví dụ bị đánh dấu bẩn nếu có ít nhất một 13-gram trùng. (a) Câu có bao nhiêu 13-gram? (b) Đổi đúng một từ ở vị trí 1, 5, 8, 10, 13, 20 (đếm từ 1). Mỗi lần còn bao nhiêu 13-gram trùng, câu còn bẩn không? (c) Đổi hai từ ở vị trí 7 và 14 thì sao? (d) Câu "Mật khẩu phải dài ít nhất 12 ký tự." chỉ có 9 từ. Phép kiểm so cái gì? (e) Rút ra gì cho bộ câu Lab 15?

Gợi ý. Câu m từ có m − 13 + 1 cụm 13 từ liên tiếp. Cụm bắt đầu ở s chứa vị trí i khi s ≤ i ≤ s + 12.

Lời giải.

(a) 20 − 13 + 1 = 8 cụm, bắt đầu ở s = 1..8.

(b) Vị trí 1 chỉ nằm trong cụm s = 1, còn 7 trùng: vẫn bẩn. Vị trí 5 nằm trong s = 1..5, còn 3: vẫn bẩn. Vị trí 8, 10, 13 nằm trong cả 8 cụm, còn 0: "sạch". Vị trí 20 chỉ nằm trong s = 8, còn 7: vẫn bẩn. Với câu 20 từ, đổi một từ ở giữa (vị trí 8 đến 13) là đủ qua mặt phép kiểm.

(c) Vị trí 7 nằm trong s = 1..7, vị trí 14 nằm trong s = 2..8. Hợp lại phủ cả 8 cụm, còn 0: "sạch".

(d) Câu ngắn hơn 13 từ thì so cả câu (như GPT-3): chỉ bẩn khi cả 9 từ trùng nguyên cụm.

(e) N-gram chỉ bắt chép chữ. Một câu chép từ mạng rồi đổi vài chữ vẫn mang đúng ý đã lọt, nhưng sẽ "sạch". Vì vậy Lab 15 yêu cầu tự viết câu từ tài liệu của mình và giữ riêng vài câu, đúng tinh thần GSM1k.

```python
# b8_ngram.py — đổi một từ thì còn bao nhiêu 13-gram trùng (hàm của Bài giảng 2, mục 6)
import re
def chuan_hoa(s):
    return re.sub(r"[^\w\s]", " ", s.lower()).split()
def ngrams(tu, n):
    if len(tu) < n:
        return {tuple(tu)}
    return {tuple(tu[i:i + n]) for i in range(len(tu) - n + 1)}
goc = [f"w{i}" for i in range(1, 21)]                  # câu 20 từ, các từ khác nhau
G = ngrams(goc, 13)
print("số 13-gram của câu 20 từ:", len(G))
for vt in (1, 5, 8, 10, 13, 20):                        # đổi từ ở vị trí vt (đếm từ 1)
    moi = goc[:]; moi[vt - 1] = "X"
    con = len(ngrams(moi, 13) & G)
    print(f"đổi từ thứ {vt:2d}: còn {con} / {len(G)} 13-gram trùng -> {'BẨN' if con else 'sạch'}")
hai = goc[:]; hai[6] = "X"; hai[13] = "Y"              # đổi từ 7 và từ 14
print("đổi từ 7 và 14:", len(ngrams(hai, 13) & G), "trùng")
ngan = "Mật khẩu phải dài ít nhất 12 ký tự."
print("câu ngắn:", len(chuan_hoa(ngan)), "từ ->", ngrams(chuan_hoa(ngan), 13))
```

Kết quả (đã chạy):

```text
số 13-gram của câu 20 từ: 8
đổi từ thứ  1: còn 7 / 8 13-gram trùng -> BẨN
đổi từ thứ  5: còn 3 / 8 13-gram trùng -> BẨN
đổi từ thứ  8: còn 0 / 8 13-gram trùng -> sạch
đổi từ thứ 10: còn 0 / 8 13-gram trùng -> sạch
đổi từ thứ 13: còn 0 / 8 13-gram trùng -> sạch
đổi từ thứ 20: còn 7 / 8 13-gram trùng -> BẨN
đổi từ 7 và 14: 0 trùng
câu ngắn: 9 từ -> {('mật', 'khẩu', 'phải', 'dài', 'ít', 'nhất', '12', 'ký', 'tự')}
```

### Bài 9 (Vừa) — Cohen's kappa và cái bẫy của tỉ lệ đồng ý

Bạn và judge cùng chấm 20 câu trả lời RAG theo đạt/không (đạt = điểm 4 hoặc 5, như `agreement.py`). Bảng chéo:

| Người \\ Judge | Đạt | Không |
| --- | --- | --- |
| Đạt | 13 | 1 |
| Không | 3 | 3 |

(a) Tính p\_o, p\_e, kappa và mức theo thang Landis và Koch. (b) Một judge lười luôn nói "đạt". Tính lại ba số với cùng cột người. (c) Kiểm lại ví dụ của Lab 15 (người đạt 6, judge đạt 7, cùng đạt 5, cùng không 2). (d) Bảng chéo nói judge lệch về phía nào?

Gợi ý. p\_e = Σ\_k (tỉ lệ người gán k) × (tỉ lệ judge gán k) (Lab 15, Bước 6).

Lời giải.

(a) p\_o = (13 + 3)/20 = 0,80. Người đạt 14/20 = 0,7; judge đạt 16/20 = 0,8. p\_e = 0,7 × 0,8 + 0,3 × 0,2 = 0,56 + 0,06 = 0,62. kappa = (0,80 − 0,62)/(1 − 0,62) = 0,18/0,38 = 0,474, mức vừa (0,41–0,60).

(b) Judge luôn đạt: đồng ý đúng 14 câu người cho đạt, p\_o = 0,70. p\_e = 0,7 × 1 + 0,3 × 0 = 0,70. kappa = 0. Đồng ý 70% mà không phân biệt được gì.

(c) p\_o = 0,70; p\_e = 0,6 × 0,7 + 0,4 × 0,3 = 0,54; kappa = 0,16/0,46 = 0,348, khớp `agreement.py --demo`.

(d) 3 câu người chấm không mà judge cho đạt, chỉ 1 câu ngược lại: judge dễ dãi hơn người. Đúng kiểu lệch mà Lab 15 dự đoán cho judge 1,5B. Đọc lại 3 câu đó trước khi sửa rubric.

```python
# b9_kappa.py — Cohen's kappa (hàm kappa của agreement.py, Lab 15)
from collections import Counter
def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] / n * cb[k] / n for k in set(a) | set(b))
    return po, pe, 1.0 if pe == 1 else (po - pe) / (1 - pe)
# 20 câu: cùng đạt 13, người đạt-judge không 1, người không-judge đạt 3, cùng không 3
nguoi = [1] * 13 + [1] * 1 + [0] * 3 + [0] * 3
judge = [1] * 13 + [0] * 1 + [1] * 3 + [0] * 3
print("người vs judge:  p_o = %.2f, p_e = %.2f, kappa = %.3f" % kappa(nguoi, judge))
print("người vs luôn đạt: p_o = %.2f, p_e = %.2f, kappa = %.3f" % kappa(nguoi, [1] * 20))
print("ví dụ Lab 15:     p_o = %.2f, p_e = %.2f, kappa = %.4f" % kappa([1] * 6 + [0] * 4, [1] * 5 + [0] + [1, 1, 0, 0]))
```

Kết quả (đã chạy):

```text
người vs judge:  p_o = 0.80, p_e = 0.62, kappa = 0.474
người vs luôn đạt: p_o = 0.70, p_e = 0.70, kappa = 0.000
ví dụ Lab 15:     p_o = 0.70, p_e = 0.54, kappa = 0.3478
```

### Bài 10 (Khó) — Khoảng tin cậy bootstrap cho kappa

Dùng lại 20 câu của Bài 9 (kappa = 0,474). (a) Tính KTC 95% bằng bootstrap: bốc lại 20 câu có hoàn lại, tính kappa, lặp B = 2.000 lần, lấy phân vị 2,5% và 97,5%. (b) Giả sử bạn chấm thêm để có 80 câu với đúng cùng tỉ lệ bảng chéo. KTC hẹp lại bao nhiêu? (c) Với 20 câu, bạn có được viết "judge khớp vừa với người" không? (d) Lab 15 yêu cầu chấm tay ít nhất 30 câu. Bài giảng 2 (mục 8) cho KTC của n = 30 là bao nhiêu, và điều đó nói gì về con số bạn sẽ báo cáo?

Gợi ý. Độ rộng KTC giảm xấp xỉ theo 1/√n: gấp 4 số câu thì khoảng hẹp còn khoảng một nửa. Một lần bốc có thể ra toàn nhãn một phía, khi đó p\_e = 1 và kappa không xác định: bỏ lần đó (`nanpercentile`).

Lời giải.

(a) KTC 95% ≈ \[−0,072; 0,875\], rộng 0,947. Khoảng chứa cả số âm lẫn mức "gần như hoàn toàn"; 14,2% số lần bốc cho kappa dưới 0,2.

(b) 80 câu: \[0,250; 0,671\], rộng 0,421. Gấp 4 số câu làm khoảng hẹp 2,25 lần, gần mức √4 = 2 của quy tắc 1/√n. Đây là giả định: 80 câu thật sẽ không có đúng cùng bảng chéo.

(c) Không. Với 20 câu, khoảng còn chứa 0, nghĩa là dữ liệu chưa loại được khả năng judge không hơn may rủi. Viết đúng là: "kappa = 0,47, KTC 95% \[−0,07; 0,88\] trên 20 câu; chưa đủ để kết luận".

(d) Bài giảng 2 cho n = 30: kappa 0,664, KTC \[0,348; 0,930\], rộng gần 0,6, từ "ít" đến "gần như hoàn toàn". Với 30 câu tay, hãy báo cáo kappa kèm KTC; muốn khoảng còn cỡ 0,2 thì cần cỡ vài trăm câu (Bài giảng 2: n = 200 cho \[0,593; 0,795\]).

```python
# b10_bootstrap.py — KTC 95% bootstrap cho kappa, cùng tỉ lệ nhãn nhưng n = 20 và n = 80
import numpy as np
def kappa(a, b):
    po = np.mean(a == b)
    pe = sum(np.mean(a == k) * np.mean(b == k) for k in (0, 1))
    return np.nan if pe == 1 else (po - pe) / (1 - pe)
nguoi = np.array([1] * 14 + [0] * 6)
judge = np.array([1] * 13 + [0] + [1] * 3 + [0] * 3)
rng = np.random.default_rng(0)
for lap in (1, 4):                                   # lặp 4 lần = 80 câu cùng tỉ lệ
    h, j = np.tile(nguoi, lap), np.tile(judge, lap)
    n = len(h)
    ks = np.array([kappa(h[i], j[i]) for i in rng.integers(0, n, size=(2000, n))])
    lo, hi = np.nanpercentile(ks, [2.5, 97.5])
    print(f"n = {n:2d}: kappa = {kappa(h, j):.3f}, KTC 95% [{lo:.3f}, {hi:.3f}], rộng {hi - lo:.3f}, "
          f"số mẫu bootstrap kappa < 0.2: {np.mean(ks < 0.2):.1%}")
```

Kết quả (đã chạy):

```text
n = 20: kappa = 0.474, KTC 95% [-0.072, 0.875], rộng 0.947, số mẫu bootstrap kappa < 0.2: 14.2%
n = 80: kappa = 0.474, KTC 95% [0.250, 0.671], rộng 0.421, số mẫu bootstrap kappa < 0.2: 1.1%
```

### Bài 11 (Khó) — Phát hiện position bias từ `judge_pairs.csv`

Số **giả lập**. Chạy `python judge.py pair preds/rag.jsonl preds/closed.jsonl` trên 50 câu. Lần 1, câu RAG (x) ở vị trí A; lần 2, x ở vị trí B. Đếm theo cặp (lần 1 chọn, lần 2 chọn):

| Lần 1 chọn | Lần 2 chọn | Số câu |
| --- | --- | --- |
| A | A | 28 |
| A | B | 16 |
| B | A | 2 |
| B | B | 4 |

(a) Mỗi dòng nghĩa là gì: x thắng, y thắng hay không nhất quán? (b) Tính tỉ lệ nhất quán và tỉ lệ chọn vị trí A. (c) Nếu chỉ chạy lần 1, báo cáo "RAG thắng" bao nhiêu phần trăm? Nếu chỉ chạy lần 2? (d) Kết luận đúng về RAG so với không tài liệu là gì? (e) So với mức 65% của GPT-4 trong bài MT-Bench.

Gợi ý. Lần 1: A = x. Lần 2: A = y. Nhất quán khi cả hai lần cùng chọn một câu trả lời, không phải cùng một chữ (Bài giảng 2, mục 7; Lab 15, Bước 7).

Lời giải.

(a) (A, A): lần 1 chọn x, lần 2 chọn y, không nhất quán, tính hòa. (A, B): x cả hai lần, x thắng. (B, A): y cả hai lần, y thắng. (B, B): không nhất quán.

(b) Nhất quán 16 + 2 = 18/50 = 36%. Chọn A: lần 1 có 44, lần 2 có 30, tổng 74/100 = 74%, xa mức không thiên vị 50%.

(c) Chỉ lần 1: x thắng 44/50 = 88%. Chỉ lần 2: x thắng 16 + 4 = 20/50 = 40%. Cùng một judge, cùng câu trả lời, kết luận đảo chiều chỉ vì đổi chỗ.

(d) Chấm hai chiều: x thắng 16, y thắng 2, hòa 32. Trong các câu judge phân biệt được, RAG thắng 16/18. Nhưng 64% số cặp không có kết luận, nên judge này không dùng được để so cặp. Với câu tra cứu, chấm bằng luật hoặc bằng tay đáng tin hơn.

(e) 36% thấp hơn nhiều mức 65% của GPT-4. Đó là dự đoán hợp lý cho judge 1,5B, nhưng con số thật là số của bạn ghi vào README.

```python
# b11_position.py — đọc judge_pairs.csv giả lập: (lần 1 chọn, lần 2 chọn) -> số câu
# lần 1: x (RAG) ở vị trí A; lần 2: x ở vị trí B (cùng quy ước judge.py)
bang = {("A", "A"): 28, ("A", "B"): 16, ("B", "A"): 2, ("B", "B"): 4}
n = sum(bang.values())
x_thang = y_thang = hoa = chon_A = 0
for (v1, v2), m in bang.items():
    w1 = {"A": "x", "B": "y"}[v1]
    w2 = {"A": "y", "B": "x"}[v2]
    chon_A += m * ((v1 == "A") + (v2 == "A"))
    if w1 == w2:
        x_thang += m * (w1 == "x"); y_thang += m * (w1 == "y")
    else:
        hoa += m
print(f"n = {n} | nhất quán {x_thang + y_thang}/{n} = {(x_thang + y_thang) / n:.0%} | chọn A {chon_A}/{2 * n} = {chon_A / (2 * n):.0%}")
print(f"chấm 2 chiều: x thắng {x_thang}, y thắng {y_thang}, hòa {hoa}")
lan1_x = bang[("A", "A")] + bang[("A", "B")]
print(f"chỉ chấm lần 1 (x luôn ở A): x thắng {lan1_x}/{n} = {lan1_x / n:.0%}")
lan2_x = bang[("A", "B")] + bang[("B", "B")]
print(f"chỉ chấm lần 2 (x luôn ở B): x thắng {lan2_x}/{n} = {lan2_x / n:.0%}")
```

Kết quả (đã chạy):

```text
n = 50 | nhất quán 18/50 = 36% | chọn A 74/100 = 74%
chấm 2 chiều: x thắng 16, y thắng 2, hòa 32
chỉ chấm lần 1 (x luôn ở A): x thắng 44/50 = 88%
chỉ chấm lần 2 (x luôn ở B): x thắng 20/50 = 40%
```

### Bài 12 (Khó) — Đọc lưới needle và kiểm ngữ cảnh

Số **giả lập**. Một bạn chạy `needle.py --backend ollama --model qwen2.5:1.5b --num_ctx 8192` (quên để mặc định 32768), 6 độ dài × 5 độ sâu, mỗi ô một lần. Cột `prompt_tokens` và `ket_qua`:

| Độ dài mục tiêu | prompt\_tokens | 0% | 25% | 50% | 75% | 100% |
| --- | --- | --- | --- | --- | --- | --- |
| 1.000 | 1.043 | dung | dung | dung | dung | dung |
| 2.000 | 2.047 | dung | dung | dung | dung | dung |
| 4.000 | 4.052 | dung | dung | sai | dung | dung |
| 8.000 | 8.061 | dung | sai | sai | dung | dung |
| 16.000 | 8.192 | sai?cat | sai?cat | sai?cat | dung?cat | dung?cat |
| 30.000 | 8.192 | sai?cat | sai?cat | sai?cat | sai?cat | sai?cat |

(a) Ô nào không hợp lệ, theo đúng luật của `needle.py`? Hai ô `dung?cat` có được tính là đúng không? (b) Trên các ô hợp lệ, tính tỉ lệ đúng theo độ sâu. Có đủ để nói "thấy lost in the middle" không? (c) Tính KV cache của Qwen2.5-1.5B ở 4.096, 8.192 và 32.768 token. Chạy lại ở 32.768 có vừa RTX 5060 8 GB không? (d) Viết lệnh chạy lại và hai việc phải kiểm sau khi chạy. (e) Hàng 16.000 đúng ở 75% và 100%, sai ở 0–50%. Một bạn kết luận "Ollama bỏ phần đầu prompt". Được không?

Gợi ý. `needle.py` gắn `?cat` khi `prompt_tokens` ≥ `num_ctx` − 64. Qwen2.5-1.5B có 28 lớp, 2 head KV, head\_dim 128 (model card và đề cổng 3); cache fp16 lưu cả K và V.

Lời giải.

(a) Ngưỡng 8.192 − 64 = 8.128. Hai hàng 16.000 và 30.000 có `prompt_tokens` = 8.192, nên cả 10 ô không hợp lệ, kể cả hai ô `dung?cat`. Prompt đã bị cắt thì đúng hay sai đều không nói gì về model ở độ dài đó. Hàng 8.000 (8.061 token) dưới ngưỡng nên hợp lệ.

(b) 20 ô hợp lệ, đúng 17. Theo độ sâu: 0% 4/4, 25% 3/4, 50% 2/4, 75% 4/4, 100% 4/4. Ba lần sai đều nằm ở 25–50% và ở 4.000–8.000 token, đúng hình chữ U. Nhưng mỗi ô chỉ một lần thử, và 2/4 so với 4/4 là chênh 2 lần sai. Chỉ viết "có dấu hiệu", rồi chạy thêm `--seed 17` và `--seed 18` để có 3 lần mỗi ô.

(c) Mỗi token: 2 (K, V) × 28 × 2 × 128 × 2 byte = 28.672 byte = 28 KiB. 4.096 token: 112 MiB. 8.192 token: 224 MiB. 32.768 token: 896 MiB. Cộng file Q4\_K\_M 0,99 GB vẫn dưới 2 GB, nên vừa 8 GB. Giới hạn ở đây là cài đặt `num_ctx`, không phải VRAM.

(d) `python needle.py --backend ollama --model qwen2.5:1.5b --num_ctx 32768`. Sau đó kiểm: `ollama ps` ghi cột `CONTEXT` 32768 và `PROCESSOR` 100% GPU; trong `data/needle.csv` không còn ô nào `?cat` hay `loi`.

(e) Không. Mẫu đó khớp với giả thuyết "bỏ phần đầu", nhưng tài liệu Ollama mà lab đã đọc không ghi rõ cách xử lý prompt dài hơn `num_ctx`. Chính vì vậy script coi mọi ô `?cat` là không hợp lệ thay vì đoán. (Server giả của lab bỏ phần đầu, nhưng đó là giả định của server giả.)

```python
# b12_needle.py — đọc lưới needle GIẢ LẬP (chạy với --num_ctx 8192) và tính KV cache của Qwen2.5-1.5B
import csv, io
from collections import defaultdict
DATA = """len_muc_tieu,do_sau,prompt_tokens,ket_qua
1000,0,1043,dung
1000,25,1043,dung
1000,50,1043,dung
1000,75,1043,dung
1000,100,1043,dung
2000,0,2047,dung
2000,25,2047,dung
2000,50,2047,dung
2000,75,2047,dung
2000,100,2047,dung
4000,0,4052,dung
4000,25,4052,dung
4000,50,4052,sai
4000,75,4052,dung
4000,100,4052,dung
8000,0,8061,dung
8000,25,8061,sai
8000,50,8061,sai
8000,75,8061,dung
8000,100,8061,dung
16000,0,8192,sai?cat
16000,25,8192,sai?cat
16000,50,8192,sai?cat
16000,75,8192,dung?cat
16000,100,8192,dung?cat
30000,0,8192,sai?cat
30000,25,8192,sai?cat
30000,50,8192,sai?cat
30000,75,8192,sai?cat
30000,100,8192,sai?cat"""
rows = list(csv.DictReader(io.StringIO(DATA)))
num_ctx = 8192
hop_le = [r for r in rows if "?cat" not in r["ket_qua"]]
print(f"{len(rows)} ô, hợp lệ {len(hop_le)}, không hợp lệ {len(rows) - len(hop_le)} "
      f"(prompt_tokens >= num_ctx - 64 = {num_ctx - 64})")
theo_sau = defaultdict(list)
for r in hop_le:
    theo_sau[int(r["do_sau"])].append(r["ket_qua"] == "dung")
for d, v in sorted(theo_sau.items()):
    print(f"  độ sâu {d:3d}%: đúng {sum(v)}/{len(v)}")
print(f"  tổng ô hợp lệ: đúng {sum(r['ket_qua'] == 'dung' for r in hop_le)}/{len(hop_le)}")
# KV cache Qwen2.5-1.5B: 28 lớp, 2 head KV, head_dim 128, fp16 (2 byte); K và V
kv_tok = 2 * 28 * 2 * 128 * 2
for T in (4096, 8192, 32768):
    print(f"KV cache {T:6d} token: {kv_tok * T / 2**20:6.0f} MiB  ({kv_tok} byte/token)")
```

Kết quả (đã chạy):

```text
30 ô, hợp lệ 20, không hợp lệ 10 (prompt_tokens >= num_ctx - 64 = 8128)
  độ sâu   0%: đúng 4/4
  độ sâu  25%: đúng 3/4
  độ sâu  50%: đúng 2/4
  độ sâu  75%: đúng 4/4
  độ sâu 100%: đúng 4/4
  tổng ô hợp lệ: đúng 17/20
KV cache   4096 token:    112 MiB  (28672 byte/token)
KV cache   8192 token:    224 MiB  (28672 byte/token)
KV cache  32768 token:    896 MiB  (28672 byte/token)
```

### Bài 13 (Khó) — RAG hay ngữ cảnh dài: tính chi phí trước khi chọn

Dùng hàm `chi_phi` của Bài giảng 2 (mục 4): kiến trúc Llama 3 8B, KV cache 128 KiB mỗi token, câu hỏi 50 token, trả lời 200 token, giả định 100 TFLOP/s thực tế. RAG lấy 8 đoạn × 500 token. (a) Kiểm lại số của bài giảng với kho 100.000 token. (b) Làm lại với kho 30.000 token: tỉ lệ token, tỉ lệ FLOPs, KV cache. Vì sao tỉ lệ FLOPs giảm mạnh hơn tỉ lệ token? (c) 200 câu hỏi trên kho 30.000 token: tổng thời gian prefill của LC và của RAG. (d) Self-Route: chạy RAG cho mọi câu, 30% câu model nói "không trả lời được" thì chạy thêm LC. Tổng thời gian? Tỉ lệ chuyển nào thì Self-Route đắt bằng LC? (e) Bài contextual retrieval của Anthropic khuyên kho dưới 200.000 token thì cứ đưa cả kho vào prompt. Vì sao lời khuyên đó không mâu thuẫn với (c), và vì sao Lab 13 vẫn dùng RAG?

Gợi ý. prefill ≈ 2NT + 2T²dL. Phần T² chiếm ưu thế khi T lớn, nên kho nhỏ làm phần đó co nhanh hơn phần tuyến tính.

Lời giải.

(a) Kho 100.000: LC 100.050 token, 42,31 giây, KV 12,24 GiB; RAG 4.050 token, 0,69 giây, KV 0,52 GiB. Token gấp 24,7 lần, FLOPs gấp 61 lần, khớp bài giảng.

(b) Kho 30.000: LC 30.050 token, 7,19 giây, KV 3,69 GiB. Token gấp 7,4 lần, FLOPs gấp 10 lần. Ở 100K, phần attention (T²) lớn hơn phần tuyến tính; ở 30K nó nhỏ lại theo bình phương, nên khoảng cách FLOPs co nhanh hơn khoảng cách token.

(c) LC: 200 × 7,19 giây ≈ 24,0 phút. RAG: 200 × 0,69 giây ≈ 2,3 phút.

(d) Self-Route: 2,3 phút RAG cho cả 200 câu, cộng 60 câu LC × 7,19 giây = 7,2 phút, tổng 9,5 phút, bằng 40% của LC. Hòa vốn khi tỉ lệ chuyển = 1 − RAG/LC ≈ 90%. Li và cộng sự (2024) báo Self-Route giảm chi phí 39% với GPT-4o và 65% với Gemini-1.5-Pro; con số 40% ở đây là của phép tính giả định, không phải số đo.

(e) Phép tính (c) không có prompt caching. Anthropic khuyên đưa cả kho vào vì prompt caching giảm độ trễ hơn 2 lần và chi phí tới 90%: phần kho giống hệt nhau giữa các câu chỉ phải prefill một lần. Lab 13 vẫn dùng RAG vì Qwen2.5-1.5B chỉ nhận 32.768 token, Ollama mặc định còn ít hơn, bài lab cần trích nguồn từng đoạn, và Bài 6 cho thấy đoạn đúng nằm giữa ngữ cảnh dài có thể bị dùng kém. Còn phân vân thì đo cả hai trên vài chục câu.

```python
# b13_rag_lc.py — RAG hay ngữ cảnh dài (LC): token, FLOPs prefill, KV cache (hàm chi_phi của Bài giảng 2, mục 4)
L, d, N = 32, 4096, 8.03e9            # kiến trúc Llama 3 8B (tuần 12), giả định kéo được tới 128K
kv_per_token = 2 * L * 8 * 128 * 2    # 128 KiB
cau_hoi, tra_loi = 50, 200
tflops = 100e12                       # GIẢ ĐỊNH 100 TFLOP/s thực tế, như bài giảng
def chi_phi(T):
    flops = 2 * N * T + 2 * T**2 * d * L
    return flops, kv_per_token * (T + tra_loi) / 2**30
for kho in (100_000, 30_000):
    T_lc, T_rag = kho + cau_hoi, 8 * 500 + cau_hoi
    (f_lc, kv_lc), (f_rag, kv_rag) = chi_phi(T_lc), chi_phi(T_rag)
    print(f"kho {kho:,}: LC {T_lc:,} tok, {f_lc / tflops:5.2f} s, KV {kv_lc:5.2f} GiB | "
          f"RAG {T_rag:,} tok, {f_rag / tflops:4.2f} s, KV {kv_rag:4.2f} GiB | "
          f"token x{T_lc / T_rag:.1f}, FLOPs x{f_lc / f_rag:.0f}")
# 200 câu hỏi trên kho 30K; Self-Route: chạy RAG mọi câu, 30% câu chuyển sang LC
kho, Q, chuyen = 30_000, 200, 0.30
f_lc, _ = chi_phi(kho + cau_hoi); f_rag, _ = chi_phi(8 * 500 + cau_hoi)
t_lc, t_rag = Q * f_lc / tflops, Q * f_rag / tflops
t_sr = Q * f_rag / tflops + chuyen * Q * f_lc / tflops
print(f"200 câu, kho 30K: LC {t_lc / 60:.1f} phút | RAG {t_rag / 60:.1f} phút | Self-Route 30% {t_sr / 60:.1f} phút "
      f"(= {t_sr / t_lc:.0%} của LC)")
print(f"Self-Route hòa vốn với LC khi tỉ lệ chuyển = 1 - RAG/LC = {1 - f_rag / f_lc:.0%}")
```

Kết quả (đã chạy):

```text
kho 100,000: LC 100,050 tok, 42.31 s, KV 12.24 GiB | RAG 4,050 tok, 0.69 s, KV 0.52 GiB | token x24.7, FLOPs x61
kho 30,000: LC 30,050 tok,  7.19 s, KV  3.69 GiB | RAG 4,050 tok, 0.69 s, KV 0.52 GiB | token x7.4, FLOPs x10
200 câu, kho 30K: LC 24.0 phút | RAG 2.3 phút | Self-Route 30% 9.5 phút (= 40% của LC)
Self-Route hòa vốn với LC khi tỉ lệ chuyển = 1 - RAG/LC = 90%
```

### Bài 14 (Khó) — Sửa prompt trích dẫn và luật chấm đi kèm

Một bạn viết prompt RAG như sau:

```text
SYSTEM: Bạn là trợ lý hữu ích. Hãy trả lời câu hỏi thật đầy đủ. Nếu tài liệu thiếu, có thể bổ sung kiến thức chung.
USER: Câu hỏi: Tuần làm 5 ngày thì phải lên văn phòng ít nhất mấy ngày?
Tài liệu: <4 chunk dán liền nhau, không đánh số>
```

(a) Chỉ ra ít nhất bốn lỗi so với ba thành phần của Bài giảng 1, mục 9. (b) Viết lại prompt. (c) Chạy luật chấm của Lab 15 (`auto_pass` với `check_citations` của `rag.py`) trên sáu câu trả lời viết tay trong code dưới. Giải thích từng kết quả. (d) Sửa `auto_pass` cho lỗi e36 của Lab 15 và nói rõ hai lỗi nào bản sửa chưa chữa.

Gợi ý. Luật e36 là `\b3\b|\bba\b`, và `[3]` cũng chứa chữ số 3 đứng riêng (Lab 15, Bước 3). `check_citations` chỉ bắt khuôn `[n]`.

Lời giải.

(a) Bốn lỗi chính:

1. Chunk không đánh số, nên model không có gì để trích và code không kiểm được nguồn.
2. "Có thể bổ sung kiến thức chung" mở cửa cho ảo giác; công ty Hạt Mít là hư cấu nên mọi "kiến thức chung" về nó đều là bịa.
3. Không có câu thoát cố định, nên model không có lựa chọn hợp lệ ngoài đoán, và code không nhận ra lời từ chối.
4. Câu hỏi đặt trước tài liệu; Bài giảng 1 khuyên đặt nguồn trước để câu hỏi nằm sát chỗ model bắt đầu sinh. Thêm: "thật đầy đủ" khuyến khích trả lời dài, dễ chèn chi tiết không có nguồn.

(b) Dùng đúng khuôn của `rag.py`: SYSTEM ghi "Chỉ dùng thông tin trong các đoạn tài liệu được đánh số. Sau mỗi ý, ghi số đoạn đã dùng trong ngoặc vuông, ví dụ \[2\]. Nếu tài liệu không có thông tin, trả lời đúng câu: Không tìm thấy trong tài liệu." USER ghi "Tài liệu:", các đoạn \[1\]..\[4\], rồi mới đến câu hỏi và dòng "Trả lời ngắn gọn bằng tiếng Việt."

(c) Kết quả code, theo thứ tự:

- Câu nói về mật khẩu, kết thúc bằng `[3]`: luật cũ cho đạt (1). Đây đúng là lỗi e36: regex khớp con số trong `[3]`.
- Câu đúng "ít nhất 3 ngày … \[2\]": đạt ở cả hai bản.
- Câu đúng nhưng trích `[5]` khi k = 4: trượt ở cả hai bản vì nguồn 5 không tồn tại. Đúng ý.
- Câu e10 đúng (85%) nhưng ghi `[nguồn 1]`: trượt, vì `check_citations` chỉ đọc `[1]`. Khuôn `[nguồn n]` của `s9_cite.py` và khuôn `[n]` của `rag.py` không dùng lẫn được.
- Câu `khong_co` "Tài liệu không nói về …": trượt, vì `TU_CHOI` không có cụm "không nói". Model từ chối đúng nhưng bị chấm sai.
- "Không tìm thấy trong tài liệu.": đạt.

(d) Sửa: bỏ các cụm `[n]` trước khi so regex (`re.sub(r"\[\d+\]", "", a)`), nhưng vẫn kiểm trích dẫn trên câu gốc. Bản sửa chữa được câu mật khẩu (1 → 0) và không đổi các câu khác. Nó chưa chữa hai lỗi: khuôn trích dẫn lệch (chọn một khuôn, dùng chung cho prompt và hàm kiểm), và cách từ chối khác câu thoát (hoặc nới `TU_CHOI`, hoặc đếm riêng số câu model không dùng đúng câu thoát). Luật cũng vẫn quá lỏng: câu sai mà có số 3 ở chỗ khác vẫn đạt, nên viết kèm đơn vị (`\b3 ngày`). Ghi số câu đạt trước và sau mỗi lần sửa vào README.

```python
# b14_cite.py — luật chấm của Lab 15 trước và sau khi sửa, trên vài câu trả lời viết tay (không phải output model)
import re, unicodedata
TU_CHOI = r"không (tìm thấy|có thông tin|được đề cập|nêu|đề cập)"
def check_citations(answer, k):                       # như rag.py
    nums = [int(x) for x in re.findall(r"\[(\d+)\]", answer)]
    return nums, [x for x in nums if not 1 <= x <= k]
def auto_pass(rx, can_td, ans, k=4, bo_trich_dan=False):
    a = unicodedata.normalize("NFC", ans).lower()
    if bo_trich_dan:
        a = re.sub(r"\[\d+\]", "", a)                 # sửa: bỏ [n] trước khi so regex
    ok = re.search(rx, a, flags=re.S) is not None
    nums, bad = check_citations(ans, k)
    if can_td:
        ok = ok and bool(nums) and not bad
    return int(ok)
CASES = [  # (mô tả, regex, cần trích dẫn, câu trả lời)
    ("e36 sai chủ đề, có [3]", r"\b3\b|\bba\b", True, "Mật khẩu phải dài ít nhất 12 ký tự. [3]"),
    ("e36 đúng", r"\b3\b|\bba\b", True, "Phải lên văn phòng ít nhất 3 ngày, vì chỉ được làm từ xa tối đa 2 ngày [2]."),
    ("e36 đúng, trích nguồn 5 (k=4)", r"\b3\b|\bba\b", True, "Ít nhất 3 ngày [5]."),
    ("e10 dùng khuôn [nguồn n]", r"\b85 ?(%|phần trăm)", True, "Lương thử việc bằng 85% lương chính thức [nguồn 1]."),
    ("khong_co, từ chối kiểu khác", TU_CHOI, False, "Tài liệu không nói về giờ mở cửa căng tin."),
    ("khong_co, đúng câu thoát", TU_CHOI, False, "Không tìm thấy trong tài liệu."),
]
for ten, rx, td, ans in CASES:
    print(f"{ten:32s} cũ = {auto_pass(rx, td, ans)} | bỏ [n] = {auto_pass(rx, td, ans, bo_trich_dan=True)} "
          f"| trích dẫn {check_citations(ans, 4)}")
```

Kết quả (đã chạy):

```text
e36 sai chủ đề, có [3]           cũ = 1 | bỏ [n] = 0 | trích dẫn ([3], [])
e36 đúng                         cũ = 1 | bỏ [n] = 1 | trích dẫn ([2], [])
e36 đúng, trích nguồn 5 (k=4)    cũ = 0 | bỏ [n] = 0 | trích dẫn ([5], [5])
e10 dùng khuôn [nguồn n]         cũ = 0 | bỏ [n] = 0 | trích dẫn ([], [])
khong_co, từ chối kiểu khác      cũ = 0 | bỏ [n] = 0 | trích dẫn ([], [])
khong_co, đúng câu thoát         cũ = 1 | bỏ [n] = 1 | trích dẫn ([], [])
```

### Lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách sửa |
| --- | --- | --- |
| Chunk dài nhất đứng đầu mọi truy vấn vector | Xếp theo tích vô hướng trên vector chưa chuẩn hóa | Chuẩn hóa L2 trước khi lưu (`normalize_embeddings=True`) để dot bằng cosine (Bài 1) |
| Recall của e5 thấp bất thường | Quên tiền tố ` query:  ` và ` passage:  `, hoặc chạy lại `chunk.py` mà chưa embed lại | Kiểm `data/emb.json` ghi `"prefix": true`; luôn chạy `chunk.py` rồi `embed.py` liền nhau |
| Kho phình to, top-k toàn chunk gần trùng nhau | Chồng lấn quá lớn so với cỡ chunk | Tính trước số chunk và hệ số phình; chồng theo câu (1 câu) thay vì theo ký tự (Bài 2) |
| Hybrid cho kết quả giống hệt BM25 | Cộng thẳng điểm BM25 với cosine, thang BM25 lớn hơn nên thắng | Gộp theo hạng bằng RRF, k = 60 (Bài 3) |
| recall@k tính tay lệch với `eval_retrieval.py` | Dùng định nghĩa tỉ lệ chunk đúng của Bài giảng 1, còn lab đếm "có ít nhất một chunk đúng" | Ghi rõ định nghĩa khi báo số; hai cách chỉ khác khi có nhiều chunk đúng (Bài 4) |
| Điểm BM25 tính tay lệch với `bm25.py` | Dùng k1 = 1,2 và công thức không có (k1 + 1) của Bài giảng 1, hoặc quên đếm từ trùng trong câu hỏi | Lab dùng k1 = 1,5, b = 0,75, có (k1 + 1); đếm mọi token của câu hỏi (Bài 5) |
| Cả một hàng dài của lưới needle sai, có `?cat` | `num_ctx` nhỏ hơn prompt, hoặc Ollama đang ở ngữ cảnh mặc định | Chạy lại với `--num_ctx 32768`, kiểm cột `CONTEXT` của `ollama ps`; bỏ mọi ô `?cat`, kể cả ô đúng; chạy thêm --seed 17 và --seed 18 trước khi kết luận về lost in the middle (Bài 6, 12) |
| pass@k báo cáo thấp hơn thật, hoặc bằng 1 vô nghĩa | Dùng 1 − (1 − c/n)^k, hoặc sinh đúng n = k mẫu | Dùng ước lượng tổ hợp `pass_at_k` với n lớn hơn k nhiều (Bài 7) |
| Tin bộ câu "sạch" vì không trùng 13-gram | Đổi một từ ở giữa là mọi 13-gram đều mất | Tự viết câu từ tài liệu của mình, giữ riêng vài câu không đăng (Bài 8) |
| Đồng ý cao nhưng kappa gần 0, hoặc kappa đẹp trên 20 câu | Nhãn "đạt" chiếm đa số; mẫu quá nhỏ | Báo p\_o, p\_e, kappa kèm KTC bootstrap; chấm tay ít nhất 30 câu (Bài 9, 10) |
| "RAG thắng 88%" khi so cặp bằng judge | Chỉ chạy một thứ tự, judge thiên vị vị trí A | Chạy cả hai thứ tự, cặp không nhất quán tính hòa, báo tỉ lệ nhất quán và tỉ lệ chọn A (Bài 11) |
| Luật cho đạt câu sai, hoặc trượt câu đúng có trích dẫn | Regex khớp số trong `[n]`; khuôn `[nguồn n]` khác khuôn `[n]` mà hàm kiểm đọc | Bỏ `[n]` trước khi so regex; dùng một khuôn chung cho prompt và hàm kiểm; regex kèm đơn vị (Bài 14) |

## Câu hỏi tự kiểm tra

Mười hai câu khái niệm, theo thứ tự hai bài giảng: bảy câu đầu về ảo giác, RAG và truy xuất (Bài giảng 1, Lab 13), năm câu sau về ngữ cảnh dài và đánh giá (Bài giảng 2, Lab 15). Trả lời bằng lời trước, rồi mới xem đáp án mẫu. Đạt khi ý chính đúng, không cần trùng chữ. Các câu này hỏi "vì sao" và không lặp bài tính ở mục Bài tập; con số nào xuất hiện cũng lấy từ hai bài giảng của tuần.

### Câu 1. Vì sao LLM ảo giác, kể cả khi nó "không biết" câu trả lời?

**Đáp án mẫu.** Model chỉ làm một việc: tính phân phối của token tiếp theo rồi chọn một token, không có bước nào tra cứu. Khi dữ liệu train không có câu trả lời, phân phối vẫn có một token cao nhất và bước chọn vẫn chọn nó, nên câu ra đúng ngữ pháp, đúng "kiểu" câu trả lời nhưng sai (ví dụ "thủ đô của lào là paris" của Bài giảng 1). Dấu hiệu không chắc có trong phân phối, như entropy 2 bit ở câu về Lào, nhưng bước chọn token vứt nó đi. Kiến thức còn dừng ở mốc cutoff và không chứa tài liệu riêng chưa từng lên mạng. Kalai và cộng sự (2025) thêm một lý do từ cách chấm: benchmark chấm đúng/sai nhị phân nên đoán bừa được điểm cao hơn nói "không biết", và model được tối ưu thành người giỏi đi thi.

### Câu 2. RAG giải quyết được gì, và không giải quyết được gì?

**Đáp án mẫu.** RAG vá hai điểm yếu mà Lewis và cộng sự (2020) nêu cho bộ nhớ tham số: khó cập nhật kiến thức và không chỉ ra được nguồn. Tài liệu đổi thì chỉ cần lập chỉ mục lại, không phải fine-tune, và mỗi câu trả lời trỏ được về đoạn đã dùng để người đọc kiểm. RAG không đảm bảo hết ảo giác: model vẫn có thể lờ đoạn tài liệu đi, trộn trí nhớ riêng, hoặc cố trả lời khi các đoạn không liên quan. Nếu retriever bỏ sót đoạn đúng thì model không còn cách nào tìm ra, và đoạn đúng nằm giữa nhiều đoạn nhiễu cũng có thể bị dùng kém. Vì vậy phải đo hai tầng riêng: truy xuất (recall@k, MRR) và câu trả lời (có nguồn, từ chối đúng).

### Câu 3. Chunk to hay chunk nhỏ thì được gì, mất gì? Chồng lấn đổi lấy điều gì?

**Đáp án mẫu.** Chunk nhỏ cho vector sắc nét, sát một ý nên dễ tìm trúng, nhưng thiếu ngữ cảnh: chunk "Nghỉ ốm quá 30 ngày cần trưởng phòng duyệt" không nói nó thuộc văn bản nào, và cắt quá nhỏ có thể tách đôi câu trả lời như "14 ngày". Chunk lớn đủ ngữ cảnh nhưng vector là trung bình của nhiều chủ đề nên bị pha loãng, mỗi chunk đưa vào prompt tốn nhiều token hơn, và có thể vượt giới hạn đầu vào của model embedding (multilingual-e5-large cắt ở 512 token). Chồng lấn giảm rủi ro cắt đôi một ý, đổi lại kho phình to và các chunk gần trùng nhau có thể cùng chiếm chỗ trong top-k. Không có cỡ đúng cho mọi kho, nên cỡ chunk là một nút phải đo bằng recall trên câu hỏi thật, và đo độ dài bằng tokenizer của model embedding chứ không bằng ký tự.

### Câu 4. BM25 và embedding khác nhau ở đâu? Vì sao nên dùng hybrid, và vì sao không cộng thẳng hai điểm?

**Đáp án mẫu.** BM25 so từ: nó thưởng từ hiếm (IDF), cho lặp lại có lợi nhưng bão hòa (k1) và chuẩn hóa theo độ dài (b), nên bắt rất chắc mã số, tên riêng, số điều khoản như "E-1042" hay "Điều 6". Embedding so nghĩa: nó nhận ra "nghỉ mát mấy hôm" gần với "nghỉ phép 14 ngày" dù gần như không trùng chữ, nhưng hay trượt với chuỗi chính xác. Bộ câu hỏi của Lab 13 cố ý trộn hai kiểu, một nửa dùng lại chữ của tài liệu, một nửa nói bằng chữ khác, vì mỗi cách thắng một kiểu; bảng của Anthropic cũng cho thấy thêm contextual BM25 vào contextual embedding giảm lỗi top-20 từ 3,7% xuống 2,9%. Không cộng thẳng được vì cosine nằm trong một dải hẹp, còn BM25 không có trần, nên thang to hơn sẽ thắng. RRF bỏ điểm, chỉ giữ thứ hạng, nên chunk được cả hai danh sách đưa lên sẽ đứng trên.

### Câu 5. Reranker bằng cross-encoder tốn kém ở đâu, và đáng tiền ở chỗ nào?

**Đáp án mẫu.** Model embedding (bi-encoder) mã hóa câu hỏi và chunk riêng rẽ, nên vector chunk tính trước được và tìm rất nhanh, nhưng hai bên không bao giờ "nhìn thấy nhau". Cross-encoder đọc câu hỏi và chunk cùng lúc, attention chạy qua cả hai, nên chấm chính xác hơn; cái giá là mỗi cặp (câu hỏi, chunk) tốn một lượt chạy model, không dùng được cho cả kho. Vì thế cách làm chuẩn là hai tầng: tìm nhanh lấy vài trăm ứng viên (Anthropic lấy 150), rồi rerank chỉ trên đó. Nó đáng tiền khi chunk đúng đã nằm trong danh sách ứng viên nhưng chưa ở đầu, và khi chỉ được đưa ít chunk vào prompt vì lost in the middle: bảng của Anthropic giảm lỗi từ 2,9% xuống 1,9% nhờ thêm rerank. Điểm thô của reranker chỉ dùng để xếp trong cùng một câu hỏi, không phải ngưỡng tuyệt đối, và trên CPU phải đo thời gian trước khi thêm nó vào Lab 13.

### Câu 6. Contextual retrieval sửa lỗi gì của RAG thường, và cái giá là gì?

**Đáp án mẫu.** Khi cắt tài liệu, nhiều chunk đúng nội dung nhưng mất phần ngữ cảnh nó thuộc về, như chunk "doanh thu tăng 3% so với quý trước" không nói là của công ty nào, quý nào. Contextual retrieval đưa cả tài liệu lẫn chunk cho một LLM, bảo nó viết một ngữ cảnh ngắn (thường 50–100 token), rồi ghép vào đầu chunk trước khi embed và trước khi lập chỉ mục BM25. Theo Anthropic, tỉ lệ thất bại top-20 giảm từ 5,7% xuống 3,7% chỉ với contextual embeddings; đổi về số tuyệt đối, cả chuỗi cải tiến đưa recall@20 từ 94,3% lên 98,1%. Cái giá là một lượt gọi LLM cho mỗi chunk lúc lập chỉ mục; Anthropic báo 1,02 USD cho mỗi triệu token tài liệu nhờ prompt caching, vì tài liệu đứng đầu prompt và giống hệt nhau cho mọi chunk của nó. Chạy local bằng Qwen thì không tốn tiền API nhưng tốn thời gian prefill cả tài liệu cho mỗi chunk.

### Câu 7. Vì sao prompt RAG phải bắt trích dẫn có số và cho phép trả lời "không biết"?

**Đáp án mẫu.** Model không tự có nút "không biết", nên nếu prompt không cấp một lựa chọn hợp lệ ngoài đoán thì nó sẽ đoán. Một câu thoát cố định từng chữ cho model đường lui và cho code nhận ra lời từ chối; đó là đề xuất của Kalai và cộng sự ở quy mô một prompt: đừng phạt "không biết" nặng hơn câu sai. Đánh số từng chunk và bắt ghi số nguồn theo một khuôn cố định giúp người đọc kiểm từng ý, và giúp code đếm được số nguồn bịa (số không tồn tại) và câu không có nguồn. Nhưng kiểm định dạng không phải kiểm nội dung: một câu có ghi \[2\] vẫn có thể dựa vào đoạn khác hoặc không đoạn nào, nên phần đó cần người chấm hoặc LLM-as-judge. Model 1,5B tuân quy tắc này kém hơn model lớn, nên phải đo nó tuân đến đâu trên câu hỏi của bạn.

### Câu 8. Lost in the middle là gì? Vì sao đạt 100% needle test vẫn chưa đủ để tin một model dùng tốt ngữ cảnh dài?

**Đáp án mẫu.** Liu và cộng sự (2023) chỉ đổi vị trí của đoạn chứa đáp án và thấy độ chính xác cao ở hai đầu, trũng ở giữa: với GPT-3.5-Turbo và 20 tài liệu, đoạn đúng đứng đầu cho 75,8%, đứng giữa còn 53,8%, thấp hơn cả 56,1% khi không đưa tài liệu nào. Hình chữ U xuất hiện cả ở các bản "ngữ cảnh dài", nên cửa sổ lớn hơn không tự làm model dùng ngữ cảnh tốt hơn. Needle test thường dùng một cái kim trùng chữ với câu hỏi, nên một hàm đếm từ vài dòng cũng "đạt 100%"; nó chỉ chứng minh model tìm lại được một chuỗi gần giống câu hỏi. RULER thêm các bài phải lần theo chuỗi gán biến, gộp và đếm từ, hỏi đáp nhiều bước, và thấy trong 17 model ghi cửa sổ từ 32K trở lên chỉ khoảng một nửa còn tốt ở 32K. Vì vậy "chạy được ở 128K" khác "dùng tốt ở 128K", và chỉ đo mới biết.

### Câu 9. Khi nào nên dán cả kho vào prompt, khi nào nên dùng RAG?

**Đáp án mẫu.** Ngữ cảnh dài không bỏ sót gì vì mọi thứ đều có trong prompt, nhưng phải trả cho mọi token mỗi lần hỏi và vẫn dính chữ U; RAG rẻ và nhanh, nhưng retriever sót đoạn đúng là hết cách. Với kho 100.000 token, dán cả kho tốn token gấp khoảng 25 lần so với RAG 8 đoạn, FLOPs prefill gấp khoảng 61 lần vì phần attention tăng theo T², và KV cache 12 GiB cho một người dùng (phép tính giả định trên kiến trúc Llama 3 8B). Li và cộng sự (2024) thấy khi đủ tài nguyên, model lớn với ngữ cảnh dài thắng RAG về điểm trung bình, còn RAG rẻ hơn nhiều; Self-Route chạy RAG trước và chỉ chuyển sang ngữ cảnh dài khi model nói không trả lời được. Anthropic khuyên kho dưới 200.000 token thì cứ đưa cả kho vào, vì prompt caching giảm chi phí tới 90%. Lab 13 vẫn chọn RAG vì Qwen2.5-1.5B chạy local chỉ nhận 32.768 token và bài cần trích nguồn từng đoạn; còn phân vân thì đo cả hai trên vài chục câu.

### Câu 10. Contamination là gì? Vì sao kiểm bằng 13-gram chưa đủ, và Lab 15 phòng nó thế nào?

**Đáp án mẫu.** Contamination là khi đề benchmark và đáp án đã lọt vào dữ liệu train, nên điểm cao chỉ nói model nhớ đề chứ không nói nó biết làm. GPT-3 đánh dấu một ví dụ là bẩn nếu có dù chỉ một 13-gram trùng với dữ liệu pretrain, một ngưỡng rất chặt để phần còn lại gần như chắc chắn sạch. Nhưng n-gram chỉ bắt chép chữ: đổi tên và con số trong một bài toán là đã "sạch", dù model học thuộc dạng bài vẫn qua được, và phép kiểm còn cần quyền xem dữ liệu train mà hầu hết các lab không công bố. Cách bổ sung là viết đề mới cùng phân phối rồi so, như GSM1k, nơi nhiều model giảm tới 13% so với GSM8K. Lab 15 áp dụng đúng tinh thần đó: tự viết câu hỏi từ tài liệu của mình, không chép từ mạng, và giữ riêng một phần không đăng công khai.

### Câu 11. Giám khảo LLM có những bias nào, và giảm chúng bằng cách nào?

**Đáp án mẫu.** Zheng và cộng sự (2023) gọi tên ba bias: vị trí (thích câu đứng trước hoặc sau dù nội dung y hệt; GPT-4 chỉ giữ nguyên kết luận ở 65% số cặp khi đảo thứ tự), dài dòng (thích câu dài hơn dù không thêm thông tin), và tự khen (thích câu do chính mình viết), cộng thêm việc chấm toán và suy luận yếu. Với bias vị trí, chấm mỗi cặp theo cả hai thứ tự và tính cặp đổi kết luận là hòa; cách này không làm giám khảo giỏi hơn nhưng biến các lần đoán theo vị trí thành "không kết luận", đổi lại gấp đôi số lần gọi. Với bias dài dòng, thêm vào câu ngắn một đoạn lặp vô ích: điểm tăng nghĩa là giám khảo đang chấm độ dài. Với tự khen, đừng để cùng một model vừa làm thí sinh vừa làm giám khảo; Lab 15 buộc phải làm vậy nên phải ghi đó là hạn chế. Với toán và code, chấm bằng đáp số hoặc unit test, chỉ dùng LLM cho phần không chấm tự động được.

### Câu 12. Vì sao phải đo độ khớp giữa giám khảo và người chấm bằng kappa chứ không chỉ tỉ lệ đồng ý? Vì sao đánh giá vẫn là bài toán mở với các lab?

**Đáp án mẫu.** Trước khi để LLM chấm hàng nghìn câu, phải chứng minh nó chấm giống người trên một mẫu nhỏ, cùng một rubric. Tỉ lệ đồng ý bị lừa bởi tỉ lệ nhãn: nếu 90% câu đạt, giám khảo lười luôn nói "đạt" cũng đồng ý 90% mà κ = 0, vì Cohen κ trừ đi phần đồng ý do may rủi; κ trên 30 câu còn dao động mạnh nên phải kèm khoảng tin cậy bootstrap. κ thấp thì đọc các câu hai bên chấm khác nhau, thường là rubric mơ hồ chứ không phải LLM kém. Ở quy mô lab, cả năm khâu đều chưa giải xong: benchmark bão hòa (MMLU vượt 90%) và có câu sai đáp án, đề công khai sớm muộn lọt vào dữ liệu train, cửa sổ quảng cáo khác cửa sổ dùng được, giám khảo tự động có bias, và chính người chấm cũng không khớp hoàn toàn (hai chuyên gia trong Chatbot Arena có lúc chỉ khớp 79,4%). Train có một con số rõ ràng để giảm là loss, còn đánh giá phải tự quyết định đo gì, bằng đề nào, ai chấm và sai số bao nhiêu; vì vậy Lab 15 bắt bạn tự xây bộ đánh giá cho đúng bài toán của mình.

## Nguồn đọc thêm

Ngày 27/10/2026 đã mở lại tám nguồn dưới đây (trang arXiv, bản PDF hoặc HTML, blog Anthropic, model card trên Hugging Face) và đối chiếu các số mục và con số ghi ở đây. Mỗi dòng ghi nên đọc phần nào và phần đó dùng cho câu hỏi nào.

- [Lewis và cộng sự, Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (2020)](https://arxiv.org/abs/2005.11401): đọc tóm tắt và mục 1 (bộ nhớ tham số và phi tham số, vấn đề chỉ ra nguồn), mục 2.1 (RAG-Sequence dùng một bộ đoạn cho cả câu, RAG-Token đổi đoạn theo từng token) và đoạn "Index hot-swapping" ở mục 4.5: thay chỉ mục Wikipedia là cập nhật được câu trả lời mà không train lại (Câu 2).
- [Anthropic, Introducing Contextual Retrieval (19/9/2024)](https://www.anthropic.com/news/contextual-retrieval): đọc "The context conundrum in traditional RAG", "Implementing Contextual Retrieval", phần prompt caching (1,02 USD mỗi triệu token tài liệu), phần "Further boosting performance with Reranking" (5,7% → 3,7% → 2,9% → 1,9% thất bại top-20) và đoạn "A note on simply using a longer prompt" về kho dưới 200.000 token (Câu 4, 5, 6, 9).
- [Robertson và Zaragoza, The Probabilistic Relevance Framework: BM25 and Beyond (Foundations and Trends in IR, 2009)](https://staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf): đọc mục 3.4 (mô hình eliteness, hàm bão hòa, chuẩn hóa độ dài, ra phương trình 3.15) và mục 3.5 (giá trị b từ 0,5 đến 0,8 và k1 từ 1,2 đến 2 "khá tốt" trong nhiều trường hợp); mục 3.6 về BM25F đọc nếu tài liệu có nhiều trường như tiêu đề và thân (Câu 4).
- [BAAI, model card bge-m3](https://huggingface.co/BAAI/bge-m3): đọc phần giới thiệu ba tính năng (dense, sparse, multi-vector trong cùng một model, hơn 100 ngôn ngữ, đầu vào tới 8192 token) và đoạn khuyên dùng "hybrid retrieval + re-ranking" cho RAG: cùng ý với mục 7–8 của Bài giảng 1 nhưng từ phía người làm model (Câu 3, 4, 5).
- [Liu và cộng sự, Lost in the Middle: How Language Models Use Long Contexts (2023)](https://arxiv.org/abs/2307.03172): đọc mục 2.3 (đường cong chữ U trên 10, 20, 30 tài liệu), mục 3 (bài khóa–giá trị tổng hợp) và mục 5: độ chính xác của reader bão hòa sớm hơn nhiều so với recall của retriever, lấy quá 20 tài liệu chỉ thêm khoảng 1,5% với GPT-3.5-Turbo (Câu 5, 8, 9).
- [Hsieh và cộng sự, RULER: What's the Real Context Size of Your Long-Context Language Models? (2024)](https://arxiv.org/abs/2404.06654): đọc tóm tắt, mục 3 (bốn nhóm bài: retrieval, multi-hop tracing, aggregation, QA) và đoạn "Effective Context Size" ở mục 4 (ngưỡng 85,6% là điểm của Llama2-7B ở 4K); danh sách đủ 13 bài nằm ở bảng 5, phụ lục B (Câu 8).
- [Chen và cộng sự, Evaluating Large Language Models Trained on Code (2021)](https://arxiv.org/abs/2107.03374): đọc mục 2.1 (phương trình 1, ước lượng pass@k không chệch, và hình 3 là code tính ổn định) và mục 2.2 (164 bài HumanEval viết tay, trung bình 7,7 test mỗi bài). Đây là ví dụ mẫu của việc chấm bằng unit test thay cho giám khảo, và của việc tự viết đề để tránh đề đã lọt lên mạng (Câu 10, 11).
- [Zheng và cộng sự, Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena (2023)](https://arxiv.org/abs/2306.05685): đọc mục 3.3 (bias vị trí, dài dòng, tự khen, chấm toán yếu), mục 3.4 (đảo vị trí, few-shot, chấm có đáp án tham chiếu giảm lỗi toán từ 14/20 xuống 3/20) và mục 4.2 (GPT-4 khớp với người khoảng 85% khi bỏ phiếu hòa, ngang mức hai người khớp nhau) (Câu 11, 12).
